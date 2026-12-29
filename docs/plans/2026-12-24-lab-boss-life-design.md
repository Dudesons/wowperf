# The raid lab's boss life: are we where the kills were?

**Status:** the form was approved by the repository owner on 2026-12-24, on a preview of the curve
and a list of its four parts (§2), and this document the same day. Built the same day: §12 says what
came out, and a note in brackets marks each place where the page departs from the text.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout, and
`docs/plans/2026-12-22-lab-any-boss-design.md`, whose measures and verdicts it adds to.

## 1. The question

Some bosses must be brought low enough by a given moment, or the rest of the fight cannot be won. On
Mythic Ula'tek the raid leader asks it of the second phase: did the first one leave the boss where the
kills had it, and are the adds dying in time?

The night page answers neither. It gives the boss's health at the end of each wipe, and on this boss
that figure misleads: nothing damages the boss from 2:54, when P2 opens, to about 4:50. « 62,0 % », our
record of 23 December, says how much damage the first phase did, and nothing of how far into P2 the
pull went.

Warcraft Logs states no health over time in what the lab holds. The lab holds every hit we land,
though, and their sum rebuilds it (§3).

## 2. Decisions

Taken with the owner on 2026-12-24:

- **Before the live follow** (`lab provision --follow`): what this view needs is already on disk, and
  the follow can only be measured during a real night.
- **A section of the night page, « La vie du boss »**, in four parts: the curve, a table of the key
  moments, the adds that matter wave by wave, and a measure followed from night to night.
- **The range to reach comes from the kills**, never from a figure we choose.
- **Coiled Altar is out of scope.** It is dead, and the owner named it for context alone. The view must
  only recognise that it cannot read that boss, and say so (§3.2).

Taken while writing, for the owner to confirm by reading:

- **No range written by hand in a boss's file.** The proposal offered one for a boss with no reference
  kill, and Coiled Altar was its only case. In February, before the first kills are drawn, the section
  shows our own nights without a range.
- **The eggs of P2 are left out** (§7). The proposal took their last hit as their end. Measured, it
  tells nothing apart.
- **An add counts only where the pull left time to kill it** (§6.2). The first figures given to the
  owner did not do so, and overstated our delay.

## 3. The boss's life

### 3.1 The rule

- The **pool** is every actor the log types `Boss`, read as one life. On Ula'tek these are Ula'tek,
  Venomous Heart and Gore Rattle.
- The **damage dealt** at a moment is the sum of `damage_done.amount` on the pool up to it, without the
  rows marked `subtracts`, which attribute a hit a second time. `amount` holds neither the overkill nor
  what a shield absorbed: neither takes life away.
- The **full life** is read on the pulls themselves. A pull that ended with the boss at `p` % dealt
  `total / (1 - p / 100)` of it. The full life is the median of that figure over every pull the database
  holds of the boss at the same difficulty and raid size, ours and the kills', where `p` is 90 or less.
  Above that, a rounding of `p` weighs too much.
- The **life left** at a moment is `1 - dealt / full life`, in percent.

It is `dérivé`: a figure of ours over hits the log states.

### 3.2 The check

Each pull carries its own proof. At its end, the rebuilt life must equal the `boss_percentage` Warcraft
Logs states. A pull more than **one point** away is not read, and the section says how many were left
out. When more than half of the night's pulls are, the section draws nothing and says that this boss's
life does not read as one pool.

*(Built: it names both causes it cannot tell apart, a boss with no single life and a life that was not
the same on the other pulls held, because the full life is read on them all, kills included, whatever
their date. The kills
left out are counted too, and a night before whose life does not read is said.)*

The check needs other pulls to mean anything: a full life read on one pull always agrees with that
pull. Below **three** pulls to read it on, at that difficulty and raid size, nothing is drawn either, and
the section says that it lacks pulls.

Measured on every pull the lab holds:

| Boss | Pulls | Within 0.1 point | Within 1 point |
| --- | --- | --- | --- |
| Ula'tek, Mythic | 175 | 175 | 175 |
| Coiled Altar, Mythic | 25 | 1 | 1 |

On Ula'tek the full life is 1,673 M, and the estimates of single pulls run from 1,672 to 1,676 M. Coiled
Altar states its health afresh in each phase: the pulls that ended in its second one state anything from
1.4 to 100 %. The check refuses it with no knowledge of that boss, which is what it is for.

A boss that heals, or whose shield Warcraft Logs counts as life, would fail the same way. That is the
right outcome until such a boss is measured.

## 4. The curve

Time runs across, the life left runs down. It draws:

- **the kills**: the band from the lowest to the highest, and the median. They are the kills
  `kills_near` chooses, those every other figure of the page is read against;
- **each of our pulls**, thin, up to its loss, ending on a mark that opens the pull;
- **our median tonight, and that of the night before**, over the pulls not yet lost at that moment. It
  stops where fewer than three are left;
- **a line where each phase opens**.

A point every five seconds is enough. The axis ends with our longest pull, up to its loss. A tooltip
gives, at each moment, the kills' range and median, our medians, and how many pulls each stands on.

Under the curve, one sentence names each stretch where the life stands still. A stretch is thirty
seconds or more over which the kills' median loses less than half a point: « De 2:54 à 4:50, la vie du
boss ne bouge pas chez les kills. Un pull perdu là affiche la même vie, où qu'il en soit. » It is read on
the kills, over their whole length, and shown for the stretches our pulls entered. With no kills there is
no sentence.

*(Built: the band, the kills' median and the stretches stop with the shortest kill. Past it, the edges
would move because a kill ended, not because a life did.)*

A median over the pulls still going has a bias, and the method section says so: the pulls lost early
leave it, and they are not a random part of the night.

## 5. The key moments

One row per phase past the first, for every phase a kill or a pull of ours reached:

| Column | What it holds |
| --- | --- |
| Moment | the phase, as the page names it elsewhere |
| S'ouvre à | our median and the kills' |
| Nous | the median life left on the pulls not lost by then, and how many there are |
| Soirée d'avant | the same, on the night before |
| Kills | the median and the range |
| Dans la tranche | how many of our pulls stood at or below the highest kill |

Measured for the opening of P2 on Ula'tek, at 2:54 on every pull:

| Night | Pulls not lost by then | Median life | At or below the highest kill, 65.8 % |
| --- | --- | --- | --- |
| 16 December | 9 | 67.2 % | 0 |
| 17 December | 13 | 65.8 % | 6 |
| 21 December | 6 | 64.9 % | 4 |
| 23 December | 10 | 64.3 % | 9 |
| 63 kills | 63 | 62.1 %, from 56.8 to 65.8 | |

These figures use all 63 kills; the page uses the 50 nearest, so its range may be narrower.

*(Built: "in the range" is judged on the tenths the page prints, so that a row never contradicts its own
count. On the 50 nearest kills the highest stands at 65.0 %, and the counts are 0, 6, 4 and 8.)*

The intermission, at 5:19, and P3, at about 6:13, have rows too, with no figure of ours: the kills stand
at a median of 37.1 % at both. They tell the raid what comes next.

**What the range does not say.** « Dans la tranche » describes. Nine of the ten pulls of 23 December were
in it, and all ten were wipes. No kill was above it, which makes it look like a condition; nothing makes
it a guarantee. The page says so beside the table.

On a boss whose phases open at a share of its life, this column would read the same for everyone, and
« S'ouvre à » is then the one that tells. The table shows both and needs to know neither case.

## 6. The adds that matter

### 6.1 Which ones

A type is listed when at least half of the kills beside us killed one, and one arrived in a pull of ours
before its loss. No boss file names them. On 23 December that keeps the Blightscale Wretch, the
Blightscale Rawlings and the Doomscale Wardens, and leaves out the Blightscale Vipers, which 16 of 63
kills killed.

With no kills, the section lists no add, and says that it needs some.

### 6.2 What is counted

Each type's waves are those of `boss_adds`, aligned by number, as the boss page does. For each wave, ours
beside the kills':

- **Arrivés**: how many, up to the loss.
- **Temps pour les tuer**: the median, over those killed by the loss.
- **Tués à temps**: the share killed within the **time the kills take**, which is the time in which nine
  in ten of the kills' own deaths of that wave came. Only the adds whose pull lasted that long after
  their arrival are counted.
- **Vie restante à la perte**: the median life left of those still standing when our pull was lost. The
  kills have none.

*(Built: the last column is « Encore debout à la perte », a count with the median life beside it, since a
median says nothing without what it stands on. « Arrivés » is ours alone: over 50 kills, the number would
not compare with a night's. A wave that no pull of ours saw has no row.)*

« Tués à temps » is what makes the two sides comparable. Counting every add that arrived holds against
us those that came seconds before a loss. Measured on 23 December:

| Add and wave | Killed, of all that arrived | Killed in time, of those that had it | Kills, in time |
| --- | --- | --- | --- |
| Wretch, first | 25 of 30 | 25 of 25 | 89 % |
| Rawlings, first | 199 of 212 | 184 of 199 (92 %) | 90 % |
| Rawlings, second | 92 of 117 | 79 of 93 (85 %) | 90 % |
| Rawlings, third | 37 of 45 | 27 of 39 (69 %) | 90 % |
| Rawlings, fourth | 19 of 63 | 12 of 19 (63 %) | 79 % |
| Doomscale Wardens | 11 of 19 | 6 of 12 (50 %) | 90 % |

So the first phase's adds die as they do in the kills, and P2's do not. The counts are printed with the
shares: twelve wardens carry less than two hundred Rawlings.

### 6.3 The life of an add

The full life of a type is the median damage dealt to the copies with a death row, at the same
difficulty and raid size. For every type listed here but one, all of them are within 1 % of it. Thirteen
in a hundred Rawlings died having taken less from us, and none more; we do not know what took the rest.
Their life left at a loss is therefore the least exact figure of the section, and its tooltip says it.

## 7. What is left out

**The eggs of P2.** The log writes no death for a Blightscale Clutch, so the last hit is the only end it
could have. Two measurements rule it out:

- the last hit does not tell a broken egg from a hatched one: the eggs that took their full life and
  those that took less end at the same moments, around eight seconds after arriving;
- it does not separate us from the kills: the first eggs that took their full life received the last hit
  8.0 s after arriving in the kills and 8.3 s on 23 December.

The eggs of the first phase already have their own section, from a debuff that states what became of
each one. The same source is the way to P2's, in a design of its own.

**Health bars per phase**, such as Coiled Altar's. The check refuses them until a living boss needs them.

**The boss page.** Its « Les adds » and « Le tempo des phases » read the same adds and phases across
nights. The measure below carries the life left from night to night.

## 8. The measure

One per phase past the first that a pull of ours reached before its loss:

- **Key** `life.N`, `N` being the log's number for the phase, as in `phase.N.reached`.
- **Label** « Vie du boss à l'ouverture de P2 », lower is better, badge `dérivé`, read on the kills too.
- **Value** the median over the pulls not lost by then.

`Unit.PERCENT` pools a rate, which here would be a mean, and the page would then show two figures for one
thing. A unit is added, `LEVEL`: a share in percent, one per pull, pooled as a median like `CLOCK`.

Its verdict follows the rule of every measure. Tried on our nights with that rule: 16 to 17 December,
1.4 points lower, chance 3 %, `better`; 17 to 21, chance 28 %, and 21 to 23, chance 24 %, both `unclear`.
All the states but `worse` have therefore occurred; a test covers that one.

`{life.2}` works in a note, and `drafting-a-lab-note` gains the key's row. It also gains a warning on
`pull.best`: where the life stands still, a best wipe says nothing of progress.

## 9. How it is built

- **No table and no schema change.** Every row is in `damage_done`, `actors`, `fights`, `boss_adds` and
  the views over them. `lab load` need not run again. The reads tried took 0.1 s each.
- `boss_life.py`, pure: the full life, the check, the life left at a moment, the grid, the medians, the
  still stretches.
- `boss_life_rows.py`: reads the hits on the pool and on the adds listed, for the page's night, the night
  before and the kills beside them. It names no player and no other guild.
- `boss_life_model.py`: the section as a frozen view, every figure written out, as `contacts_model.py` is.
- `measures.py`: `Unit.LEVEL`. `base_measures.py`: `life.N`. Both read the same life as the section, so
  the two cannot disagree.
- `pages/boss_life.html.j2`: the section, included by `night.html.j2` after « Pourquoi on wipe ». The
  curve is an inline SVG. The page's script does not change: tooltips and links already exist.

The core is untouched, no request is made and no point is spent.

*(Since 2026-12-29 the hits are read through a view, `boss_hits`, and a second one, `phase_life`, gives the
life pull by pull to `lab query`: §13.)*

## 10. Tests

- **Unit**, on `boss_life.py`: a second attribution is not counted twice; the full life ignores a pull
  above 90 %; a pull more than a point off is left out; the section is withheld past half of the night,
  and below three pulls to read the full life on;
  a still stretch at exactly thirty seconds and at exactly half a point; a median over two pulls is not
  drawn; a pull lost at the very moment a phase opens.
- **Unit**, on the adds: one that arrived too late to be judged is counted as arrived and not as missed;
  a type half of the kills killed, and one just under half; a wave we never saw.
- **Integration**, on a database built by the loader: the section's figures, the measure's equality with
  the table, a night with no kills, a boss the check refuses, a boss that names no phase.
- **End to end**: `tests/e2e/test_lab_e2e.py` loads one pull at a time, so the section is withheld there,
  and the test says so. It also checks that its Mythic Ula'tek pull, read alone, gives a full life within
  1 % of the 1,673 M of §3.2. It makes no request of its own.
- **Live**, before it is called done: the four Ula'tek nights and the one Coiled Altar night written from
  a copy of the database, with how often each state occurred: read, left out, withheld, in the range,
  above it, killed in time, late, standing.

## 11. What is not known yet

- Whether February's bosses read as one pool. The check answers it on the first pull loaded.
- What takes the rest of the life of the Rawlings of §6.3.
- Whether being in the range matters once P2 is held: no kill of ours exists to tell.
- What the section does in the weeks after a change to a boss's health. The pulls on one side of it stop
  agreeing with the full life, and the night is withheld, with a sentence that names that cause. Reading
  the full life by period needs a boss whose life changed to be tried on.

## 12. Outcome, 2026-12-24

The section is built, and was run on a copy of the lab's database for our five nights: no report
reloaded, no point spent. The owner has not read the trial pages yet, and their own pages are as they were.

### What it says of the real nights

| Night | Pulls read | Life when P2 opens | In the kills' range | Verdict of `life.2` |
| --- | --- | --- | --- | --- |
| 16 December | 25 | 67.2 % | 0 of 9 | none: no night before |
| 17 December | 27 | 65.8 % | 6 of 13 | `better`, chance 3 % |
| 21 December | 30 | 64.9 % | 4 of 6 | `unclear`, 28 % |
| 23 December | 30 | 64.3 % | 8 of 10 | `unclear`, 23 % |
| 50 nearest kills | | 62.3 %, from 56.8 to 65.0 | | |
| 7 December, Coiled Altar | withheld | | | |

The measures file and the table give the same life on each night. The life stands still from about 2:45
to 4:45. No tooltip is missing or unused.

How often each state occurs:

| State | Times |
| --- | --- |
| A night read, and one withheld | 4 and 1 |
| A pull read, and one left out | 112 and 0 |
| In the range, and above it, when P2 opens | 18 and 20 |
| A phase that the kills alone opened | 8 |
| An add killed in time, and one killed late or not at all | 1,293 and 175 |
| An add that came too late to be judged | 371 |
| An add standing at the loss | 372 |
| A wave with none to judge | 2 |

**What no real night reaches**, and tests alone hold: a pull left out, or a kill beside us; a night before
whose life does not read; too few pulls, or too few at one raid size; no kill beside a night that reads; a
pull that ends in a reset or a kill; two phases so close that their names take two lines; an add with less
than 1 % left; the verdict `worse`. All 112 pulls were lost. On Ula'tek every pull and every kill passes
the check, so the sentences on what is left out have never been printed for real.

### What it costs

About two seconds a page, nearly all of it reading the lives, once for the measure and once for the
section. The page of 23 December takes 5 s to write and that of 16 December 10 s, most of the
rest in `contacts.py`. §9 said 0.1 s a read: that was one night, without the 50 kills.

### In a browser

By hand, on the page of 23 December and Coiled Altar's, at 1,280 and 390 pixels, light and dark: no
sideways scroll and no error. The strips and the marks give their figures under the mouse, and a mark
opens its pull's log.

### What changed on the way

- **Eight choices of the plan** are listed under "What its plans settled" below. Those that show on
  the page are noted above.
- **The check reads the life before it is cut to 0 to 100 %.** A kill that dealt too much would otherwise
  always have passed.
- **A still stretch is the longest that fits**, then what is left on each side of it. The first version
  could cut one in two.
- **A pull's outcome is in the lab's own words**, perdu, reset or kill, on the curve as on the boss page.
- **The note's skill** warns on `life.N` too, beyond §8: where a phase opens at a set share of the boss's
  life, the measure says nothing.
- **The names of two phases that open close together** take two lines, by the boss page's own rule, now in
  `night_model.py`.

### Known, and left

- **A phase can have two names** on a boss with two intermissions, when only an older night went past the
  first: « l'intermission » for the measure, « l'intermission 1 » for the table. The measures have named
  phases over the nights they compare since before this section.
- **The kills counted beside a measure** in the opening are those chosen. The section says how many of
  them it could not read.

### What waits for the owner

Their opinion of the trial pages, the thin lines above all, which are faint; a live run of the lab's
end-to-end tests, whose lab test changed and has not run since; their real pages; the push.

## 13. The life at each phase, for `lab query`, 2026-12-29

`raid-strats` follows each week how low the boss is as Stage Two opens, pull by pull, against the kills and
its own aim. The page gives a night's median alone, so the question was asked by a query that copied the rule
of §3 by hand, untested, for one boss and one phase.

**The form is a view**, `phase_life`, one row per pull and per phase it opened, ours and the kills'. Not a table:
a full life is read on every pull held, so each load would change the rows of the others. Not a command:
`lab query` is already the way in, on the base and on its shared mirror alike. No schema change, no load.

What it settles:

- **The pages' pulls are not the view's.** A page drops a phase opened at the loss or past it, and a pull
  that fails the check. The view keeps both and says so, in `lost_by_then` and `readable`: a pull is readable
  under the page's own rule, its night's included, so that a pull of a boss with no single life that agrees by
  chance is not.
- **`off_by`** is the rebuilt life at the pull's end less the one stated, before the life is cut to 0 to 100 %.
- **A kill and a reset are never lost**, so `lost_at_ms` is NULL there.
- **The rule is held twice, equal.** The view takes its constants from `boss_life.py`, and a test reads both on
  the same pulls. What takes life is said once, in `boss_hits`.

On a copy of the lab's base, 350 pulls, in half a second:

| Boss, Mythic | Side | Pulls | Phases opened | Readable | Opened once lost | Furthest from the log |
| --- | --- | --- | --- | --- | --- | --- |
| Ula'tek | ours | 199 | 253 | 253 | 13 | 0.05 point |
| Ula'tek | kills | 107 | 428 | 428 | 0 | 0.10 point |
| Kith'ix | kills | 10 | 20 | 20 | 0 | 0.01 point |
| Coiled Altar | ours | 34 | 77 | 0 | 0 | 61 points |

It gives the figures of the hand-written query on its 161 rows, and those of `read_boss_lives` on all 668
openings of Ula'tek before a loss. A life left unknown, for want of pulls, occurs in the tests alone.

**Why the page says 61.9 % where every kill says 62.1 %.** The rule is one; the kills are not. As Stage Two opens,
the 107 kills held stand at a median of 62.09 %, and the 50 nearest the item level of 23 December, which that
night's page reads, at 61.94 %. The 50 change with the night: 62.25 % beside 16 and 17 December, 62.42 % beside 21.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-boss-life` plan (pull request #98): "Conflicts found"

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **The kills' band (§4) past the end of the shortest kill.** The band would change hands there: its edges would move because a kill ended, not because a life did. The band and the kills' median stop with the shortest kill, and the method says so. The still stretches are read over the same length, where §4 says « over their whole length ».
2. **The stretch of §4, « De 2:54 à 4:50 ».** The rule of §4, on a grid of five seconds and half a point, finds 2:45 to 4:45: the life moves so little just before P2 that the stretch starts there. The page says « environ ».
3. **The waves of §6.2 that only the kills met.** A wave none of our pulls saw has no figure of ours, so it is not listed.
4. **« Pulls left out » (§3.2) are of two kinds.** A pull that does not end where the log says, and a pull at a raid size with too few pulls to read a full life on, are not the same news. They are counted apart, each with its own sentence.
5. **« Vie restante à la perte » (§6.2) needs its count.** A median says nothing without how many adds it stands on. The column is « Encore debout à la perte »: how many, and the median life left beside.
6. **A pull lost at the very moment a phase opens (§5, « not lost by then »).** It has lost, so it has no figure at that opening, and the curve's steps stop before the loss in the same way.
7. **The integration tests « on a database built by the loader » (§10).** The loader's fixture has at most two pulls of a boss, and the section needs three. The figures are tested on rows written into the lab's own tables, through the same views; the loader's database shows the section saying that it lacks pulls.
8. **The grounds of the page's sections.** They alternate, and one more section shifts those after it: the contacts and the defensives trade grounds.
