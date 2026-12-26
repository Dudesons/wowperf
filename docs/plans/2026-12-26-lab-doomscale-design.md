# The raid lab's Doomscale eggs: who took them, and who stood beside them

**Status:** asked for by the repository owner on 2026-12-26, after an exploratory reading of our nights.
Written the same day with a preview of the block on real figures, `out/lab/apercu-doomscale.html`, which
stays out of git. It waits for their reading; no plan and no code before it.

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
| still on the ground | none of these before the pull ends |
| not known | a carry whose end the log does not show |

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
