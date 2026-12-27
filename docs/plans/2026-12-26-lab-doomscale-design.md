# The raid lab's Doomscale eggs: who took them, and who stood beside them

**Status:** asked for by the repository owner on 2026-12-26, after an exploratory reading of our nights.
Written the same day with a preview of the block on real figures, `out/lab/apercu-doomscale.html`, which
stays out of git. The owner asked for the plan and its building the same day; §11 says what came of it.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout, and
`docs/plans/2026-12-22-lab-any-boss-design.md`, whose mechanics it adds one to and whose contract it
widens (§7). The eggs of Stage One (`docs/plans/2026-12-22-lab-eggs-design.md`) are another mechanic, and
nothing here changes how they are read.

## 1. The question

When Mythic Ula'tek enters P2, four large eggs appear, one in each corner of the room. Left there, they
hatch together at 4:24, and the cry of what comes out, Dread Roar, kills the raid ten seconds later. An
egg carried to the cauldron on its side gives a weakened Doomscale instead.

The kills deliver all four, every time. Our best pulls end there: on 23 December the record pull saw its
four eggs hatch on the ground, with players standing beside each of them. The night page says that the
raid died to Dread Roar. It does not say that nobody took the eggs, nor who was there.

## 2. Decisions

Asked for by the owner: a block on the night page, pull by pull and corner by corner, with what became of
each egg, when it was taken and the kills beside it; and a measure followed from night to night.

Taken while writing, for the owner to confirm by reading:

- **The block goes on past the pull's loss, and says so.** Everywhere else the page stops at the loss.
  Here that would hide the end of every carry: the eleven eggs our raid had taken before a loss were all
  still in hand at it. The measures still stop at the loss (§6).
- **It names who stood beside an egg that hatched**, ours only, as the defensives' table names its players.
- **It is read when the page is written, not when a pull is loaded** (§7). Every row it needs is already in
  the database, for our pulls and for the kills. No request, no reload.
- **« Les œufs » becomes « Les œufs de la P1 »**, so that the two sections cannot be confused.

## 3. What the log says

Measured on 2026-12-26 on a copy of the database: our 112 Mythic pulls of four nights and 63 kills. The
eggs appeared in 49 of our pulls and in every kill, four each time.

| What | Read |
| --- | --- |
| The eggs appear | as P2 opens, from 2:53.9 to 2:54.2 into the pull, on both sides |
| An egg left on the ground hatches | 90.8 s later, 65 times out of 65, within 0.2 s |
| An egg in hand at that moment | does not hatch |
| Doomscale Shell strikes the carrier | every 2 s without a gap, for about a tenth of a life |
| A delivered egg gives a Weakened Doomscale | 1.0 to 3.0 s after the last strike, 259 times out of 259 |
| A carrier who dies | their egg hatches within half a second, 10 times out of 10 |

The log has no event for the pickup, and none for a try that failed. The carry is therefore read from the
shell's strikes, and its start is known to within two seconds.

## 4. The rules

### 4.1 A carry, and its corner

A carry is a run of the shell's strikes on one player, at most 2.5 s apart. Its corner is the one the
player came nearest to from five seconds before the first strike to half a second after it, within 40
yards. The position at the first strike would not do: a mage or an evoker has often leapt away by then,
up to 77 yards.

By that rule each of the 269 carries of both sides has a corner, the farthest at 15 yards, when the
corners are more than 90 yards apart. No pull has two carries from one corner. In 62 kills the four carries
took the four corners; in the last, the log shows three carries for four delivered eggs.

### 4.2 What became of an egg

| State | Rule |
| --- | --- |
| delivered | a Weakened Doomscale appears within 3.2 s of the carry's last strike |
| hatched, carrier dead | a Ravenous Doomscale appears within 0.5 s of the carrier's death |
| hatched on the ground | a Ravenous Doomscale that no carry explains |
| still on the ground | none of these, in a pull that ends before the hatch |
| not known | a carry whose end the log does not show, or an egg that nothing is said of past the hatch |

A hatched egg on the ground names no corner in the log. It takes one of the corners no carry left from.
They all share one state, so which is which does not matter, unless some hatched and some did not: the
corner is then unknown, and the page says so. That has not happened.

On the same pulls: 65 of our eggs hatched on the ground, 8 of them before the loss; 18 were carried, 8
delivered and 10 lost with their carrier; 113 were still on the ground when the pull ended. In the kills,
251 carries were delivered, and one egg was delivered without a carry the log shows. « Not known » never
occurred: it is the honest answer to a log that lacks a row, and a test reaches it.

### 4.3 Who stood beside it

For an egg hatched on the ground, each living player whose last position, no more than three seconds
old, is within 15 yards of the corner; and since when they had been within it without leaving. Fifteen
yards is where the kills' carriers are: 6 to 14 yards from their corner, at the median, over the five
seconds before the first strike. It is about two seconds' run.

This is what separates « nobody went » from « they were there and did not take it ». On 23 December every
one of the seven eggs hatched on the ground had at least one player beside it, for 2 to 12 seconds.

## 5. The block

One table, in the section « Les œufs Doomscale », drawn after the eggs of P1. The preview shows it.

- A first group, **the kills near us**: the first, second, third and fourth egg taken, each as a bar from
  its pickup to its delivery, at the medians. The tooltip gives the range. A line above says who carries:
  two healers and two damage dealers in 43 of the 50 kills near 23 December.
- Then **one group per pull**, headed by its number and the moment it was lost, with one row per corner:
  the bar of the carry or the mark of the hatch, on the same scale as the kills'; the moment it was taken;
  the carrier; what became of it, with « après la perte » under it where that is so; and how many players
  stood beside an egg that hatched on the ground, since when, their names in the tooltip.
- A dotted line marks the hatch, and a full one the loss.

A pull is drawn when one of its eggs was taken or hatched no later than its loss: two pulls on 23 December,
three on the 17th, two on the 16th and none on the 21st. A line counts the others that saw the eggs and
were lost before. A night with none keeps the kills' group and says that no pull of ours got there. With
fewer than three kills near us, their group is left out and the page says why.

On the boss page, one table, night beside night, with the kills near our latest night last: how many pulls
reached the hatch, and the two measures of §6.

The night page's method gains one item, with these rules in French.

## 6. The measures

Both read the pulls not yet lost at the hatch, out of four eggs each:

- `doomscale.taken`, « Œufs Doomscale ramassés »: the eggs that did not hatch on the ground at the hatch;
- `doomscale.delivered`, « Œufs Doomscale livrés avant la perte ».

Read together they say where it fails: not taken, or taken and lost on the way.

| | 17 December | 23 December | Kills |
| --- | --- | --- | --- |
| Pulls not lost at the hatch | 1 | 2 | 63 |
| Taken | 3 of 4 | 1 of 8 | all |
| Delivered before the loss | 0 of 4 | 0 of 8 | all |

No pull of the 16th or of the 21st got there, so those nights have no value, and the 23rd, whose night
before is the 21st, has no verdict. With one pull against two there could be none but « pas net »: chance
alone makes such a gap one time in three. The measure is for the nights to come.

Taking the pulls not lost at the hatch, and not those where an egg was taken, keeps it honest: a pull lost
at 4:20 with one egg in hand would count one taken out of one.

## 7. How it is built

`src/wowperf/lab/mechanics/doomscale/`, named after its table in `data/lab/bosses/ulatek.toml`:

```toml
[doomscale]
verified = "2026-12-26"
difficulties = [5]
egg = 268164                  # Doomscale Egg
weakened = 269200             # Weakened Doomscale: the egg was delivered
ravenous = 263900             # Ravenous Doomscale: it hatched
shell = 1300314               # Doomscale Shell, on the carrier every two seconds
hatch_after_seconds = 90.8    # from the eggs' appearing
```

with the thresholds of §4 and the four corners, each with its name and its place in yards.

**The contract widens.** Until now a mechanic judged a pull as it was loaded, kept its rows in tables of
its own, and was read on our pulls alone. This one keeps nothing:

- a mechanic without tables asks for no request and gives no row, and those two methods get a default that
  says so;
- it has nothing a load could have missed, so every pull counts as read: none is listed in
  `mechanic_pulls`, and its section is never marked incomplete;
- `read` gives it, beside our pulls, the kills near our night, on the night page, on the boss page and for
  the measures. A mechanic with tables is still read on our pulls alone.

Two other ways were left aside. Judging at the load, as the eggs of P1 are, would mean reading mechanics
on the kills too, and reloading every report, thirteen minutes, to store what the base already holds. A
block of the base, as « Prêts au pic ? » is, would put one boss's knowledge where no boss's belongs.

The judgement is a pure module over plain rows; one module reads them; one builds the sections. It adds no
script to the page, and its style names only its own classes.

## 8. What it cannot say

- **Why nobody took an egg.** Waiting for a call, a try that failed and an oversight look the same.
- **The exact pickup**: up to two seconds before the moment shown.
- **Whether taking it would have saved the pull.** A carrier may still die on the way, as on 17 December.
- **What the second wave of Rawlings does to the carriers.** It killed six of the twelve who died; the
  page already shows how fast that wave dies, in the waves of adds, and this block does not repeat it.
- **Much, yet.** Seven of our 112 pulls are drawn.

## 9. Tests

- **Unit**: each rule of §4 on rows written by hand, with the borders of every window; each state of §4.2,
  « not known » included; the leap away from the corner; the carrier who dies after the delivery; the
  measures on a pull lost just before the hatch and just after it.
- **Integration**: the section on a database of a few pulls and kills, through the page; a night with no
  pull that got there; fewer than three kills; no other guild's player on the page; a mechanic without
  tables read on both sides and never said to be unread, beside one with tables that still is.
- **End to end**: the Mythic pull the live test already fetches, `jMB8vZQWh7N6PyD1` fight 21, has three
  eggs carried and one hatched on the ground. The test checks them and asks for nothing more, so it costs
  what it costs today.
- **On the real nights**, before it is called done: how often each state occurs, against the counts of §4.2.

## 10. When

After the owner's reading: the plan, then the construction by subagents, as for « Prêts au pic ? ». Once
merged, the night pages only have to be written again.

## 11. Outcome, 2026-12-26

The block is built, and was run on a copy of the lab's database, reloaded that day: no report reloaded for it, no
point spent. The owner has said nothing of the trial pages yet, and their own pages are as they were.

The live test ran the same day on the owner's word, and passed: 48 s, and about 80 points of the hour's 3600 for the
one Mythic pull it fetches. Read afresh into an empty database, that pull gives what §9 expects of it. Two eggs were
delivered and one was lost with its carrier, all three past the loss, and the fourth hatched on the ground with one
player beside it.

### What it says of the real nights

Every pull held was read, 49 of ours and 107 kills, in 0.4 s. Our side gives §4.2's counts one for one.

| State | Ours, by the loss | Ours, after it | Kills |
| --- | --- | --- | --- |
| delivered | 0 | 8 | 428, one of them with no carry in the log |
| hatched, carrier dead | 0 | 10 | 0 |
| hatched on the ground | 8 | 57 | 0 |
| still on the ground | 113, in pulls that ended before the hatch | | 0 |
| not known | 0 | 0 | 0 |

| Night | Pulls that saw the eggs | Drawn | Not lost yet at the hatch: eggs taken, delivered by the loss |
| --- | --- | --- | --- |
| 16 December | 11 | 13, 16 | none |
| 17 December | 15 | 12, 18, 21 | pull 21: 3 and 0 of 4 |
| 21 December | 8 | none | none |
| 23 December | 15 | 5, 18 | pull 5: 0 and 0 of 4; pull 18: 1 and 0 of 4 |

No kill lost an egg. Eleven of our eggs were taken before a loss, and all were still in hand at it.

**What no real log reaches**, and tests alone hold: an end not known, a corner not known, an egg of ours delivered
with no carry in the log, and an egg of ours delivered before the loss.

### What it costs

The page of 23 December, written twice with the block and twice without, took 7.3 and 8.4 s against 7.1 and 7.4 s.

### In a browser

By hand, on the pages of 17 and 23 December and on the boss page: light and dark, wide and at 1,000 pixels. No
sideways scroll and no error. On the 17th each of the section's 19 tooltips opens, one at a time. Beside the
owner's own pages of the same nights, nothing that was there changed but the name of the P1 eggs' section and its
item of the method, and on the boss page the sentence that says why those are not compared.

### What changed on the way

- **The hatch reads 4:25**, where this document and its preview say 4:24: it comes at 4:24.8, and the lab's clock
  rounds.
- **Two rows of §4.2** are written more exactly. A pull that ends before the hatch leaves its eggs on the ground;
  past the hatch, an egg nothing is said of is not known.
- **The figures of the opening sentences carry their badge**, as those of the table do.
- **An egg delivered with no carry in the log** has no mark on its track. The code first gave it the mark of an egg
  that hatched on the ground.
- **How long a player had stood by an egg** starts at their last return from the dead, never before it.
- **A kill whose carriers the log does not show** has no say in who usually carries, and « 1er », « 2e » keep their
  number when no kill delivered the one before.
- **A pull not yet lost at the hatch always has its lines**, so that the page shows every pull the measures count.
- **Only a lost pull has the line of a loss**: a reset that saw the eggs has none.
- **The boss page names the eggs of P1** where it says that they are not set beside the kills, since the next
  sentence says that these are. The reason is now stated of the players' debuffs: since #118 the lab does fetch
  those on enemies for other guilds.

### What it leaves

- **A carrier who delivers, then dies within half a second of another egg's hatch**, reads as dead with their egg.
  The rule that would tell the two apart breaks a likelier case: four eggs are delivered within seconds of each
  other, and the delivery that fell between could be a neighbour's. No pull held shows either: none of the ten
  carriers who died with their egg saw a delivery between its last strike and their death.
- **An egg whose end the log does not show counts as taken** in the measure, which asks only that it did not
  hatch on the ground (§6). No pull held has one.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-doomscale` plan (pull request #120): "Conflicts found"

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why. Task 6 corrects the design where it was wrong.

1. **§4.2 calls « still on the ground » an egg that nothing is said of « before the pull ends ».** In a pull that goes on past the hatch, such an egg cannot be on the ground: it would have hatched. It is « not known », with no carrier, and on the ground only where the pull ends before the hatch. It has not happened in 156 pulls.
2. **§4.2 has an egg delivered without a carry**, in one kill, and names no state for it. It is delivered, with no carrier, and takes the corner left like the others.
3. **A corner that is unknown.** §5 promises one row per corner. An egg whose corner the log does not tell has its row too, last, under « coin inconnu », and nobody is said to stand beside it. It has not happened.
4. **« Not lost at the hatch », §6, on a hatch that plays within 0.2 s.** A pull counts when its loss comes 0.2 s or more after the moment the eggs are due. None of ours was lost within that; the nearest was lost 1.1 s after and 0.95 s before.
5. **§6 speaks of 63 kills**, all the database held. A page sets the 50 nearest our night beside it, as everywhere else.
6. **A night none of whose pulls got there.** §6 gives it no value. Where that is so of every night compared, the two measures are left out of « Ce qui bouge » altogether: two lines of dashes would say nothing.
7. **The kills of the boss page** are those its own section draws, and none where it draws none, so that the page never holds two groups of kills.
8. **Two checks of a boss file's table are shared**, the ids and the difficulties: the eggs of P1 already made them, in the same words. They move to `boss_data.py`, and the refusals do not change.
9. **The hatch is written 4:25 on the pages, where the design says 4:24.** Its median is 4:24.8, and the lab's clock rounds to the nearest second. The design's text stands, and its outcome says so.
10. **`CLAUDE.md` is not touched.** Its lab section and its command table would gain a sentence each. That text is the owner's to agree to: it is proposed to them when the work is done.
