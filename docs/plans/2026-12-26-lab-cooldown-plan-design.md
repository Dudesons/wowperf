# The raid lab's plan of raid cooldowns: what the raid leader asked for, and what our pulls did

**Status:** asked for by the repository owner on 2026-12-26, after an exploratory reading of our nights. Written the
same day with a preview on real figures, `out/lab/apercu-plan.html`, which stays out of git. Planned in
the `lab-cooldown-plan` plan, pull request #143, whose « Conflicts found », now under "What its
plans settled" below, says what the plan changed here. Built the same day; §12 is its outcome.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout;
`docs/plans/2026-12-26-lab-raid-cooldowns-design.md`, whose section it adds to and whose §9 says that the log does not
hold the plan; `docs/plans/2026-12-22-lab-any-boss-design.md`, for the note and the measures; and
`docs/plans/2026-12-25-lab-follow-design.md`, for the page of a night being followed.

## 1. The question

The night page shows when our raid cooldowns go, beside the kills near us. It cannot say whether a button left ready
was forgotten or kept. On 23 December the two Rallying Cries and the two Anti-Magic Zones were ready 83 times out of
84 between 2:08 and 2:31, and all four are drawn on red. The kills keep their Anti-Magic Zones there too: over the
107 Mythic kills held, 0.04 a kill go between 2:03 and 2:36, and about two at the peak of Blight Vein.

Nor does any verdict of 23 December tell that night from the one before: deaths and losses vary too much from pull to
pull (issue #91). Whether a button left at the moment asked is a yes or a no on every pull, so it answers sooner.

So the raid leader writes the plan, and the lab says what became of each line of it.

## 2. Decisions

Agreed with the owner: a small file beside the notes, out of git, since it names the raid's players; drafted for them,
corrected and validated by them; each line read on every pull, on the night page and while a night is followed; a
measure that carries from night to night; any boss.

Decided here, for the owner to refuse:

- a plan is named after the night it is written from, as a note is, and asks from the next night on (§3.2);
- a line is held to within five seconds (§4.1);
- a phase's measure gets a verdict only between two nights held to the same plan, and a line has a measure of its
  own only when the raid leader asks for one (§6);
- `lab plan` drafts a first plan from our own habits, and says where the kills press and we do not, so that no time
  in it is read off a page (§7).

## 3. The plan

### 3.1 The file

`plans/<report>-<encounter>.toml`, beside the database:

```toml
status = "draft"

[[line]]
phase = 1            # P1
at = "2:10"
player = "Emberkin"
cooldown = "Rallying Cry"
measure = "rallying"
```

| Field | What it is |
| --- | --- |
| `status` | `draft` or `validated`, as a note's |
| `phase` | the log's number for the phase, as in the measures' keys; left out on a boss that names none |
| `visit` | which time the pull is in that phase, 1 unless told |
| `at` | minutes and seconds from the opening of that phase |
| `player` | `Name`, or `Name-Server` where two servers share it, as `lab player` takes it |
| `cooldown` | a raid cooldown, by the name the pages give it |
| `measure` | optional: gives the line a measure of its own, `plan.rallying` (§6) |

The phase is a number because the name the pages give it can change: a lone intermission is « intermission » until a
second one is seen, then « intermission 1 ». The draft writes the name beside it, and the page shows the name.

The time counts from the phase's opening because that holds on any boss. Ula'tek opens its second phase at the same
instant on every pull of ours, 174.0 s, but a boss whose phases follow its health opens them anywhere.

A plan's times are what the raid leader asks for, not figures the lab states. The rule that a figure comes from tested
code is not touched by them.

**Refused**, with the file, the line and the reason, before anything is written: a file that is not TOML, a field
that does not exist, a time that is not minutes and seconds, a cooldown that is not a raid cooldown, two identical
lines, a measure's name that is not lower-case letters and underscores or that comes twice. All of it can be told
from the file and the project's own lists, so a plan that was accepted once stays so whatever the database comes to
hold, in the middle of a raid night included. The database keeps no plan: the file is read each time.

**Said, not refused**, by `lab night` and on the line itself: a player seen in none of our pulls at this boss; a phase
that no pull held has reached at this difficulty, or none given where the boss names some; a name that two players of
one pull share. A recruit, or the third phase of a boss just out, looks like a typing error. `lab follow` leaves it to
the page, which it writes after every pull.

Taking either of two players who share a name would be a guess: the line then says nothing of that pull, takes no
press from another line, and keeps no button.

**Not seen**: the same player asked for the same thing twice, once with their server and once without. Only a pull's
roster tells that the two are one, and the second line then reads « en recharge » wherever the first went on time.

### 3.2 Which plan a night is held to

The plan in force on a night is the validated one named after the latest of our earlier nights at the boss that has
one. So a plan stays in force until another is written, and the page of an older night keeps the plan it was played
with.

A plan belongs to the difficulty its night's page is written for, that of the night's first pull at the boss, and is
in force at that difficulty alone.

A draft asks nothing of anyone. It is never in force, and an earlier validated plan stays so beside it.

A plan named after the night itself is the next one, draft or validated. Its page shows it apart (§5.2).

**Two plans that ask for the same are one plan.** The raid leader changes a plan by copying it under a later night's
name (§7), and often adds nothing but a `measure`. Where the copy asks the same players for the same cooldowns at the
same moments, the nights held to the plan it copies are held to it too, and its figures go on. A line moved, added or
taken away makes another plan, whose figures start afresh.

## 4. The rules

They read what « Cooldowns de raid » already reads: our presses, phases and deaths up to each pull's loss.

### 4.1 What became of a line

**A pull counts for a line** when all three are true:

- it was still in the line's phase at the moment asked;
- it was lost more than five seconds after it. One lost sooner did not leave the time to see the button go, and
  counting it only when it did would favour the plan;
- the player was in it, in a specialisation that has the button.

Then, in this order:

| State on the page | Rule | On our four nights |
| --- | --- | --- |
| à l'heure | pressed within five seconds, either side | 741 |
| plus tôt, plus tard | pressed within thirty seconds, by how much | 11 and 81 |
| mort | the player was dead at that moment, with no cast since | 2 |
| prêt, pas posé | the button was ready at that moment | 126 |
| en recharge | pressed earlier, less than its base cooldown before | 16 |

The pulls that fail the third condition alone are counted apart, as « absent » or « dans une autre spécialisation »:
15 and none on our nights. They are in no share, no mark and no measure.

« mort », « prêt » and « en recharge » are read as `2026-12-26-lab-raid-cooldowns-design.md` §4.3 reads them.

**A button never pressed all night** by its player reads « pas posé de la soirée », not « prêt », and its tooltip
says that a talent not taken reads the same: the log's rows we keep do not hold talents. On each of our four nights
two raid cooldowns are in that case. The pulls still count, since the plan did ask for it.

**A press belongs to one line**, the nearest of those that ask that player for that button, and the earlier of two at
equal distance. A line asks in a phase the pull opened, and had not left for the next by that moment: on a boss whose
phases follow its health, the second phase may open well before a line of the first comes, and its press is not that
line's. A line the pull was lost too soon for still takes its press.

The counts are those of an example plan of sixteen lines: our own habits of 23 December, with one of the two
Rallying Cries of the second phase moved to 2:10. It is the plan of the preview. No night was ever asked to follow
it.

**Five seconds** is also the reach of a moment in the block. Our raid holds it: of the 1,052 presses of those four
nights that come in groups of four or more, 92 % fall within five seconds of the median of their group, 84 % within
three.

**Thirty seconds** is where the presses part. Of the 151 nearest presses farther than five seconds from their line,
92 are within thirty, one lies between thirty and forty, and the other 58 are farther: another use of the button.

### 4.2 Rarement à l'heure

A line is marked when at least five pulls count for it and under half of them pressed on time. The word holds for a
button that does not go and for one that goes late, and the row says which. On 23 December the example has one such
line, the Rallying Cry of 2:10: 0 of 16, and ready 16 times. On 16 December the Apotheosis of 0:19 is marked too,
pressed in 24 pulls of 25 but some thirteen seconds late.

While a night is followed there is no mark, a mark being a verdict.

### 4.3 Gardé

In « Nos cooldowns, un par un », a button found ready reads « gardé » instead, with the time it is kept for, when
the plan in force has a line for it that:

- comes more than five seconds after the moment ends, on the clock the page shows, which is each phase's median
  opening;
- comes before its base cooldown, counted from the end of the moment, would have given it back;

and has none in the moment itself, five seconds either side as a press is read. It is then never on red, and the
order of the rows counts only what is left ready.

With the example plan the marked moment keeps one red cell of four: the Rallying Cry the plan asks for there.

It says what the plan wants of the button, not what the pull did later: many of these pulls were lost before that
time, and one that missed an earlier line reads « gardé » for the next. On a boss whose phases follow its health,
the time shown is indicative. A talent that shortens the cooldown can leave « gardé » on a button that could have
served twice.

## 5. The pages

### 5.1 The plan in force

A card in « Cooldowns de raid », before « Quand ils partent »:

1. one sentence: how many of the plan's cooldowns went on time, and the same share on the night before when it was
   held to the same plan;
2. one row per line, in the order of the fight: the moment on the page's clock, with the time from its phase's
   opening beneath it from the second phase on; the cooldown; the player; how many of the pulls that count pressed
   it on time, `derived`; what the others did, `inferred` as those states are in the block today; and the count of
   the night before. A line in a phase that no kill and no pull of ours has reached shows its phase, and the time from
   its opening alone;
3. one sentence naming the moments the kills cover, among those our pulls reached, where the plan has no line, or
   saying that there is none. It is what the raid leader looks at to change the plan, so each also gives its time from
   its phase's opening, which is what `at` counts from.

The night before is read with tonight's plan, which it may never have had. The page says so, and where the plan was
written after that very night, that a line drawn from what it did well is at its advantage there (§6).

With a plan, in force or for the next night, the section is drawn even where nobody pressed a raid cooldown, and then
without a time line where no kill gives it one. Without a plan the page is what it is today.

### 5.2 The next plan

A second card, « Plan de la prochaine soirée », after the first, when a plan is named after the night itself. It has
the same rows, read on this night alone, and the same third sentence. It has no share, no mark and no night before: the
night was not held to it, though many of its lines may come from the plan that was in force. A draft carries «
Proposition, à valider », as a note does. The card says whether the night was held to a plan, that of the card
above, or to none.

It answers what the raid leader needs in order to validate: was this button free at that moment, and was its player
there?

### 5.3 A night being followed

« Le dernier pull » gains one card: of the lines that pull counts for, how many went on time, then the others, each
with its player, its time and what happened. The time is on that pull's own clock, not on the page's, since the card
speaks of that pull alone. It states facts about one pull and gives no verdict.

A plan that is refused stops the page, as a note does: the follow tries again at each look and says why once.

The pages name our players and those of the plan, no other guild's, and no cell relies on colour.

## 6. The measures

**A phase's**, `plan.<phase>`, or `plan` on a boss that names no phase: « Cooldowns posés à l'heure en P1 ». A
percentage, higher is better, `derived`, with no figure from the kills. A pull gives the lines pressed on time, out
of those it counts for.

An earlier night has a figure only when the same plan was in force on it. So the first night of a plan has no
verdict on this measure, and the second can have one.

A plan would otherwise be judged on nights that never had it, and the draft of §7 makes that worse: it keeps what a
night did well, so the next night starts from a figure that flatters the one before. Each night's own draft, read on
that night and on the next:

| Draft of | Read on | P1 | P2 |
| --- | --- | --- | --- |
| 16 December | 17 December | 94.6 to 73.9 %, `worse` | 66.7 to 54.2 %, `unclear` |
| 17 December | 21 December | 87.7 to 79.8 %, `worse` | 85.1 to 71.4 %, `worse` |
| 21 December | 23 December | 89.8 to 89.4 %, `unclear` | no line |

**One line's**, `plan.<name>`, where the line asks for it: « Rallying Cry à 2:10 en P1 », without the player's name,
since the measures file holds none. In the plan in force, it is read on every night compared, whatever plan they had: the raid
leader names a line to see it change, and the night before is where it changes from. A line chosen because it never goes
can only rise, so a `better` on it says that the raid now does it, not that it plays better.

It is asked for by name because a measure for each of sixteen lines would have some come out clear by luck. Nine
lines of the example share the first phase, so one of them moves the phase's figure little. Were 23 December played
again with nothing changed but the 2:10 line, a clear verdict would take 9 of its 16 pulls on the phase's figure,
and 4 on the line's own.

On the page of the night a plan is named after, its named lines are measured too, on that night alone, unless the
plan in force has a line of that name which the night's pulls reached. So the note written the same evening can follow
one, and says where it starts from. It has no verdict there: nobody was asked for it, and a line drawn from that
night's habits would read better than the night before by construction. The next night's page then finds the same name
in the plan in force.

Both kinds are read by `measures.judge`, unchanged. One to which no pull of the night gives a part, such as that of a
phase none reached, is left out of the page and of the measures file.

## 7. Drafting one

`wowperf lab plan <url> [--boss ID] [--data-dir DIR]` writes a draft named after the night, offline, from what the
night's own pulls did. It is a night's habits, not a recommendation.

- For each player, raid cooldown and visit to a phase, presses at most twenty seconds apart are one group, and its
  median second is a line.
- The line is kept when at least five pulls count for it and at least half of them pressed it on time.
- A group that is not kept is written as a comment, with what it lacked.
- Each line carries, as a comment, its phase's name and how many of the pulls that count pressed it on time.
- Each moment of the kills with none of these lines is written as a comment: when it opens and closes, the share of
  the kills that cover it and ours, and which of our buttons were ready there, with their players.

| Night | Lines kept | Groups left as comments |
| --- | --- | --- |
| 16 December | 10 | 15 |
| 17 December | 17 | 5 |
| 21 December | 9 | 12 |
| 23 December | 16 | 6 |

At ten, fifteen, twenty-five, thirty and forty seconds instead of twenty, each night keeps the same lines, three of
them a second apart.

A habit that falls on either side of a phase's opening, from one pull to the next, comes out as two lines, each on
time in the pulls that were in its phase. Read back as a plan, each misses the pulls of the other: the raid leader
keeps one. No line kept on our five nights is in that case.

The comments are in French, as the pages are: the raid leader reads and corrects this file.

The command writes over no file. Where a plan is already in force it writes nothing and says which: the raid leader
changes a copy of that one, not a fresh reading of habits. The copy goes back to `draft` until they agree to it.

The skill `drafting-a-lab-note` gains the step. An agent may propose to add or move a line, at a moment the draft's
comments give or at a time the raid leader gave, and says why. It never sets `validated`: only the raid leader's
words do.

## 8. How it is built

| Part | Role |
| --- | --- |
| `cooldown_plan.py` | the file: where it is, what is refused, which one is in force |
| `plan_lines.py` | pure: what became of each line, the measures, what a button is kept for |
| `plan_rows.py` | reads what the rules need beside the pulls: the nights before, the rosters, our raiders at the boss |
| `plan_draft.py` | pure: a night's habits as lines, and the draft's text |
| `plan.py` | what `lab plan` calls: when it may write, and where |
| `raid_words.py` | the names, the phases and the art the section is written with, taken out of `cooldowns_model.py` |
| `plan_model.py`, `pages/plan.html.j2` | the card, every figure written out; both cards and the last pull use it |
| `cooldown_rows.py` | hands on the pulls it already reads |
| `cooldown_moments.py` | the state of a button at an instant, taken out of `state_of` so that both read it alike; when each phase opens |
| `raid_cooldowns.py`, `player_rows.py` | the names a line may ask for; whom a name calls, as `lab player` tells it |
| `cooldowns_model.py`, `pages/cooldowns.html.j2` | « gardé », and where the cards go |
| `last_pull.py`, `pages/last_pull.html.j2` | the last pull's card |
| `night.py`, `opening_model.py` | read the plans, add the measures after `covered`, and their tooltips |
| `cli.py` | `lab plan` |
| `.claude/skills/drafting-a-lab-note/SKILL.md`, `CLAUDE.md` | the step, the measures' keys, the command's row |

No table or column is added, no report is loaded again, no request is made. `lab purge` leaves the plans, which are
ours.

The kills are not read against the plan. The boss page and the raiders' pages are not touched.

## 9. What it cannot say

- **Whether the plan is good.** It says what was asked and what was done. The kills' moments are beside it for that.
- **Whether it can be played.** A button asked for twice within its cooldown is not refused, since a talent may
  shorten it. The first night shows it « en recharge ».
- **A change of plan during the night.** A swap called out after a death reads as a line missed.
- **Reach and effect**, as in the block it joins.
- **A talent.** A button its player does not have reads like one nobody pressed. The raid leader knows which it is.
- **Other buttons.** Power Infusion, a personal defensive or a bloodlust is no raid cooldown, and a line cannot ask
  for it.

## 10. Tests

- **Unit**: each condition of a pull that counts; each state of §4.1 and their order; five and thirty seconds, each
  side, at the limit and just past it; a pull lost at the end of the five seconds and just after; one that left the
  phase before the moment; two lines asking for one button, a press between them and one half-way; a line in a phase
  the pull never opened, and in one it had left; a second visit to a phase; a boss with no phase; a button never
  pressed all night; the mark at five pulls and four, and at half; « gardé » at each of its limits; the measures'
  parts, and which nights have one; the draft's groups, its limits and its comments.
- **The file**: each refusal, with its line; each thing said and not refused; the plan in force across several
  nights, past a draft, past a night with none and past another difficulty.
- **Integration**: a database made in the test, through to the page: both cards, one, none; a draft; a followed
  night; a note that follows a line of the plan written the same evening, then the next night's page; the page
  rules; `lab plan` refusing to write over a file; a drafted file read back without a change.
- **End to end**: fight 21 of `jMB8vZQWh7N6PyD1`, which the lab's live test already fetches. The test writes a plan
  named after that night from the pull's own roster, so that no name is in the repository, and reads the card of
  §5.2: one report has no earlier night, so no plan can be in force on it. No request is added.
- **Real run**, before it is called done: our four Ula'tek nights and Coiled Altar's, on a copy of the database,
  with how often each state occurred, held against §4.1 and §6. No pull of ours visits a phase twice, and none has a
  player in another specialisation: those two stay proven by tests alone, and the outcome says so.

## 11. Not in this piece

- **Reading the raid's own note**, the one its addon shows in game, instead of a second file. It would save writing
  the plan twice. Its format has not been checked, and the owner has not said that their cooldowns are in it.
- **A raider's own lines** on their page.
- **Presses the plan does not ask for.** The time lines already show them.
- **A plan proposed by the lab** from what the kills do. It is the raid leader's to write.

## 12. Outcome

Built on 2026-12-26 on the branch `lab-cooldown-plan`, and run the same day on a copy of the database: our four Mythic
Ula'tek nights, and Coiled Altar's.

**Every state occurred, but one.** The example plan of §4.1 gives its counts again on the built code: 741 on time, 11
early, 81 late, 126 ready, 16 on cooldown, 2 dead, 15 absent. Another specialisation never occurs on our nights, nor
does a second visit to a phase: tests alone hold those two. Coiled Altar's own habits, 26 lines, read 287 on time, 23
early, 16 late, 16 ready and 6 on cooldown.

**23 December, held to the example plan:** 235 cooldowns of 267 on time, 88.0 %; one line marked, the Rallying Cry of
2:10, 0 of 16; 16 cells read « gardé ». Followed, its last pull reads 2 of 2, and nothing is marked.

**The same night held to a plan written after 17 December:** 75.4 %, against 78.7 % on 21 December. With that plan
copied under 21 December and one `measure` added, the figures and the verdict stay the same. With one second changed in
the copy, 21 December is no longer said to have had it, and the phases have no verdict.

The last review, of the whole branch, is what brought that rule (§3.2). It also took away the verdict a line had on
the very night its plan was written, and added the sentence on the night a plan was drawn from, and the time from the
phase's opening beside a moment the plan leaves bare.

**The live test** passed the same day, for 80.99 points of the hourly 3,600. It writes a plan from the presses of fight
21 of `jMB8vZQWh7N6PyD1`, 18 lines, nine in each phase, and the page reads all 18 back on time. It reads one night, so
no plan is in force on it.

**Not shown yet.** No night was ever asked to follow a plan: these are plans made for the check, on nights that never
had them. The first real one is the next Ula'tek night after the raid leader validates a draft.

**Left to the owner.** A plan in which one line changes is another plan for every phase, so the first phase loses its
verdict where only the second changed. Comparing phase by phase would keep it.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-cooldown-plan` plan (pull request #143): "Conflicts found"

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why. The design was corrected in the commit that adds this plan wherever it said otherwise.

1. **Three modules were missing from §8.** `plan_rows.py` reads the database for the rules, `plan.py` is what `lab plan` calls, and `raid_words.py` holds the names, the phases and the art of the section, which `cooldowns_model.py` kept to itself and the plan needs too.
2. **What looks written wrong is said by `lab night` and on the line itself, not by `lab follow`.** The follow writes the page after every pull: the same sentence each time would bury what it says of the night. The page it writes has it on the line.
3. **A name two players of one pull share says nothing for that pull.** §3.1 had it said and not refused, and no more. Taking either player would be a guess, so the pull is in no count, the line takes no press from another, and it keeps no button.
4. **The section is drawn when only the next plan exists.** §5.1 drew it for a plan in force alone: a draft for a night where nobody pressed anything would have had no page.
5. **No time line is drawn where nobody pressed and there is no kill**, which that opens the way to: it would be an empty frame.
6. **A line in a phase nobody has reached has no time on the page's clock.** Its row shows its phase and how long after its opening it asks.
7. **A measure to which no pull of the night gives a part is left out**, of the page and of the measures file. A plan in force whose second phase no pull reached would otherwise have a row with no figure.
8. **A button asked for in the moment itself, and later as well, is not « gardé »** at that moment, even where it went to the later line. §4.3 says so, and the tests hold it.
9. **The draft's comments are in French**, as the pages are: the raid leader reads that file and corrects it. What the command prints is in English, as every command's.
10. **`find_raider` names the raider it hesitates over by the log's spelling**, no longer by what was typed. The rule it used moves to `Raider.is_called`, which the plan's lines share.
11. **A line whose phase the pull had left by then takes no press.** §4.1 gave a press to the nearest line of any phase the pull had opened. On a boss whose phases follow its health, a line of the first phase could then take the press of the second, whose own line read « en recharge » because of it.
12. **The last pull's card is on that pull's own clock**, where every other time of the page is on the median one.
13. **The next plan is one the night « was not held to »**, not one « nobody had been asked for », as §5.2 had it: a plan is usually changed from a copy of the one in force, so most of its lines had been.
14. **Two limits are accepted and written down**: a habit that straddles a phase's opening makes two lines in the draft (§7), and the same player written once with their server and once without passes as two players (§3.1).
15. **`CLAUDE.md` is not touched.** Its lab section and its command table would gain a few lines. That text is the owner's to agree to: it stands at the end of this plan.
