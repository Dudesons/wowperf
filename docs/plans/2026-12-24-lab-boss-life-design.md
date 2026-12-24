# The raid lab's boss life: are we where the kills were?

**Status:** the form was approved by the repository owner on 2026-12-24, on a preview of the curve
and a list of its four parts (§2). This document is for them to read before the plan is written.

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
