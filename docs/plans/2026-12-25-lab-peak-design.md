# The raid lab's peaks: were we ready for the blow that kills most?

**Status:** asked for by the repository owner on 2026-12-25, from a list of what the block would show, and
approved by them the same day. The plan, `docs/plans/2026-12-25-lab-peak-plan.md`, was written by building
the piece in a throwaway copy first. What that corrected here is in §3.2, §4.1, §5, §6, §7, §9 and §10.
Built the same day: §12 says what came out.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout,
`docs/plans/2026-12-22-lab-any-boss-design.md`, whose measures it adds to, and
`docs/plans/2026-12-23-lab-contacts-design.md`, whose abilities it reads.

## 1. The question

On Mythic Ula'tek the raid is held up in P2, on the two Doomscale Wardens. The night page said that we
kill them late. That was the wrong cause: on 23 December ours lived 45 s at the median, and the kills'
42 s. What stops us comes as they die. Their fangs break, Blight Vein climbs, and it strikes the whole
raid twice in two seconds, around 3:37.

Both sides take the same blow, and in the kills near us nobody dies at it. So the question is who was
ready, and the page does not answer it. « Défensifs à chaque mort » reads the dead alone: it cannot say that the
survivors had a defensive up, nor that the kills' players did.

## 2. Decisions

Asked for by the owner on 2026-12-25: a block « Prêts au pic ? » on the night page, pull by pull, with
who had a defensive, the raid's life as the blow lands, the shields and the deaths, beside the kills; and
a measure followed from night to night. The Doomscale eggs come after it, as a piece of their own.

Taken while writing, for the owner to confirm by reading:

- **A defensive counts by its aura on the blow, not by a press before it** (§4.1). The first figures
  given to the owner counted presses.
- **Ice Cold joins the project's list of defensives** (§7). Without it, a mage who was ready reads as one
  who was not.
- **Tanks are left out.** They take other blows, and nearly always have something up.
- **Our players are named**, as in the defensives' table. No other guild's is.
- **With no kill to compare, the block still shows** and says what it cannot tell (§3.2).

They asked for the plan the same day, with these before them.

## 3. A peak

### 3.1 The rule

It knows no boss. For each ability whose deaths « Ce qui bouge » measures, in the phase it is measured in,
up to each pull's loss:

- a **blow** is every hit of the ability within one second of the first;
- it is **raid-wide** when it strikes at least half of the pull's players;
- it is **heavy** when, before any reduction, it would take at least three quarters of a life from the
  median player struck: `unmitigated_amount` over `max_hit_points`;
- a **peak** is a run of heavy raid-wide blows at most five seconds apart. It opens on the first.

A hit that took nothing, because the player was immune, counts as striking them: they were there, and the
log gives their auras. That departs from a contact (contacts design §3), which asks what a hit did. The log
gives no life on such a hit, nor on one that a shield took whole, so the player is left out of the figures
that need one, and only of those.

### 3.2 Which abilities get a block

An ability has a block when at least three of the night's pulls peaked, and when the peak is part of the
fight and not a mistake of ours: at least half of the kills beside us that were still in the phase at its
median moment took it. A pull that took the peak counts as still in.

With no kill beside us, the same half is asked of our own pulls, and the block says: « Aucun kill de
référence : on ne sait pas si ce pic s'évite. » Where there are kills and none was still in the phase at that
moment, it asks our pulls too, and says: « Aucun kill proche n'était encore en P2 à ce moment : on ne sait pas
si ce pic s'évite. » (« encore en jeu » on a boss with no phase).

An ability whose measure a validated note follows (§6) keeps its block from its first peak, without the
three pulls and without the half: the raid was asked to work on it, so the page answers.

### 3.3 What the data says of the rule

On our five nights, each with the 50 kills nearest it:

| Night | Ability kept | Our pulls | Kills |
| --- | --- | --- | --- |
| Ula'tek, 16 December | Blight Vein, P2 | 5 | 47 of 50 |
| Ula'tek, 17 December | Blight Vein, P2 | 8 | 47 of 50 |
| Ula'tek, 21 December | Blight Vein, P2 | 4 | 47 of 50 |
| Ula'tek, 23 December | Blight Vein, P2 | 5 of 8 still in | 47 of 50 |
| Coiled Altar, 7 December | Venom Rupture, P3 | 3 | none held |

Fester Burst and Rattler Slam peak in one to four of our pulls a night and in two of the 63 kills held at
most. They kill too seldom to be measured, and the kills' half would leave them out as mistakes of ours.
The last row is why §3.2 speaks up where there is no kill.

The threshold is not a knife's edge. At 60 % and at 90 % instead of 75 %, Blight Vein's peak opens at the
same moment, and the share of players with a defensive up moves by eight points at most on a night of ours
and by one in the kills. What moves is how many pulls peak: seven on 23 December at 60 %, five at 75 %,
three at 90 %. At 60 %, Mephitic Thrash comes in too, which strikes in every pull of P1.

These thresholds were chosen after seeing one boss. The next one may show them wrong, and the page states
them in its method.

## 4. Who was ready

### 4.1 The state of each player

Read at the peak's first blow, for every player it strikes, tanks aside. The log lists the auras on the
player with each hit (`damage_taken.buffs`), for the kills as for us.

| State on the page | Rule | Our players | Of whom died |
| --- | --- | --- | --- |
| actif | an aura of one of their own listed defensives is on the blow | 292 | 20 |
| prêt | none is, and one was off cooldown | 37 | 7 |
| pas touché | none was surely ready, and one was not pressed in the pull | 17 | 7 |
| déjà utilisé | all had been pressed: over by then, or recharging | 30 | 9 |
| ? | the log does not say | 6 | 1 |

The counts are our 22 peaks of four nights. Every state occurs.

The states but the first come from the core's own rule, `recap.state_of`, asked about the blow's moment.
A defensive the player never pressed in any of the night's pulls at this boss and difficulty is left out,
since a talent not taken looks like a button not used. The order of the table is the order they are tried in. It departs from
« Défensifs à chaque mort » in one thing: that table looks for a defensive left before one that was active,
since it asks what a death could still have used. Here a player who had one up was ready, whatever else they
kept. « déjà utilisé » needs all of them pressed. One that cannot be judged, or a player who pressed none of
theirs all night, gives « ? ».

For the kills only the first state is read. Each is a single pull, which cannot tell a talent not taken
from a button not pressed.

An aura is told by its name, as in `reductions.py`: its id is not always the button's.

### 4.2 Does it matter?

On our 22 peaks, 20 of the 292 players with a defensive up died at the peak, and 24 of the 90 without.
Dealing the defensives at random among the players of each pull, no deal in 4,000 made a gap as wide. A
press after the first blow is not counted, so dying cannot decide who had pressed.

It is not the whole answer, and the page says so. In the kills, 76 players had none up and none of them
died. They came in healthier, and shields took more of the blow:

| At the peak, tanks aside | 16 Dec | 17 Dec | 21 Dec | 23 Dec | Kills |
| --- | --- | --- | --- | --- | --- |
| Players with a defensive of their own up | 70 % | 81 % | 76 % | 76 % | 91 % |
| Players already under 70 % of their life | 13 % | 4 % | 5 % | 16 % | 2 % |
| Share of the blow taken by shields | 13 % | 12 % | 12 % | 6 % | 19 % |
| Players who died | 14 | 9 | 10 | 11 | 0 |

The kills are the 50 nearest the night of 23 December. A death at the peak is one of the players the first
blow struck, from that blow to three seconds after the last one's first hit, whatever killed.

## 5. The block

A section « Prêts au pic ? », after « Trop touchés, ou pas assez solides ? », with one card per ability
kept. A night with none has no section, and the method says why. A card holds:

1. **Its title**: the ability with its icon and tooltip, the phase, the median moment.
2. **One sentence**: how many of our pulls still in the phase took the peak, and how many of the kills.
3. **A table**: the four figures of §4.2, for this night, the night before and the kills beside us, with
   the deaths split between players who had a defensive up and players who had none, each « n sur m ».
4. **« Qui, pull par pull »**: a row per player, a column per peak headed by its pull and its deaths. A
   cell is the state in a word, with « mort » where they died, linked to the death's card. The row opens
   with how many of their peaks found a defensive left, ready or not touched, and closes with which ones,
   each named once with its count and tooltip. Most left first. At most eight peaks have a column, the
   latest, because more do not fit across the page; the row's count and its list read them all, and a note
   says so.

No cell relies on colour: the word says it. A player the first blow did not strike has a dash.

The page describes. It never says that a defensive would have saved someone.

A kill's peak counts for the share of our pulls still in the phase at that moment, as everywhere on the
page (`kill_cut.py`).

A preview with the real figures of 23 December was shown to the owner with this document.

## 6. The measure

`ready.<phase>.<ability>`, or `ready.<ability>` on a boss with no phase: « Défensif actif au pic de Blight
Vein, en P2 », the phase said because an ability can peak in two. A percentage, higher is better, `dérivé`,
against the kills, judged like every other measure. A pull with no peak has no part. A note may follow it, and
then it stays measured on the next night even where the ability killed less.

On our nights the verdicts would have been: 17 December `better` than the 16th (70 to 81 %), at the very
edge of what chance allows; the 21st and the 23rd `unclear`. No night reaches the kills' 91 %.

## 7. Ice Cold

A mage's talent turns Ice Block into Ice Cold: 70 % less damage for six seconds instead of immunity
(warcraft.wiki.gg, « Ice Cold (mage talent) », read 2026-12-25). The log names it apart, under id 414658.
Our mages cast it 199 times over the nights held, and Ice Block never. On our own hits it takes off 67 % at
the median, over 131 hits.

`data/defensives.toml` lists Ice Block alone, so a mage under Ice Cold reads as unprotected, on this block
and on every page that exists today. The change adds it to the three mage specialisations, and to
`data/lab/defensives.toml` with a sentence and `"all"` among the reductions.

**Its cooldown is not stated by a source this project may read.** The wiki gives Ice Block four minutes and
says nothing of a change. The entry takes those 240 s and says so. That is too long: on our nights a Frost
mage presses it again after 84 s at the median, over 47 intervals, and an Arcane one after 194 s, over 11.
The lab then says « déjà utilisé » where it was back, for a Frost mage above all, and never « prêt » where
it was not.

What it changes elsewhere: the mages' lines in « Défensifs à chaque mort », their death cards, and the
Mythic+ and raid reports of the core. The lab stores the states at a death, so its pages show them after
`lab load --all`, about thirteen minutes, offline. The peaks need no reload: they are read from hits and
casts already stored. On the night of 23 December, loaded in a copy with and without the entry, the mages'
19 deaths before the loss gain a line: Ice Cold recharging at 7, faded at 1, not judged at 2, and not pressed
in the pull at 9. No death gains or loses a defensive that was ready.

A search of Ula'tek's raid-wide hits on us for other auras that take off 15 % or more found no other
personal defensive missing.

## 8. What it cannot say

- **Several abilities at once.** A moment that kills because three small hits land together is no peak
  here. « Juste avant » in the contacts' block shows part of it.
- **Healing.** The kills are stored without it.
- **Raid cooldowns.** On 23 December every player of ours without a defensive had one of someone else's on
  them, so it tells nobody apart on this peak. The block leaves them out.
- **Cause.** Players who press on time may also be those who play the moment better.
- **Few peaks.** Five on 23 December. The measure's verdict takes that into account, the table does not.

## 9. How it is built

| Part | Role |
| --- | --- |
| `peaks.py` | pure: blows, peaks, states, which abilities get a block, the measure |
| `peak_rows.py` | reads the hits with their auras and lives, the listed defensives' casts, the deaths |
| `peaks_model.py`, `pages/peaks.html.j2`, `pages/peaks.css` | the section, every figure written out |
| `night.py` | reads the peaks once, and puts each measure after its ability's deaths (`peak_rows.with_peaks`) |
| `opening_model.py` | the ability's sentence in the measure's tooltip, as for its deaths |
| `data/defensives.toml`, `data/lab/defensives.toml` | Ice Cold |
| `.claude/skills/drafting-a-lab-note/SKILL.md`, `CLAUDE.md` | the measure's key, and the section in the command's row |

No table and no column is added, so the schema keeps its version. No request is made.

The peaks are read once for a page: the measure and the block come from the same reading, so they cannot
disagree. During a night that is still going (`lab follow`), the block is drawn like the contacts' and the
measure has no verdict, by the rule every measure follows.

The boss page has no such block in this piece. The measure's three nights answer for the trend.

## 10. Tests

- **Unit**: a blow split over a second and over more; half the players and one fewer; three quarters of a
  life and just under; two blows five seconds apart and more; an immune player; a player with no life
  given; each state of §4.1, and their order; a death before the peak of a player brought back since, which
  is not a death at the peak; two peaks in a pull; the rule of §3.2 on both sides of half, with and without
  kills; the measure's parts.
- **Integration**: a database made in the test, through to the page: names of ours alone, the block absent
  with no peak, the sentence with no kill, the page rules.
- **End to end**: fight 21 of `jMB8vZQWh7N6PyD1`, which the lab's live test already fetches for the eggs,
  peaked at 3:37 and was lost at 4:26. The test checks that the peak is found and that a state is read for
  each player it struck. One pull is under the three a block needs, so it asks for the peak as a note does
  (§3.2).
- **Real run**, before it is called done: our five nights, with how often each state occurred, held against
  §4.1.

## 11. When

After PR #105, which changes the stylesheet and the tooltips every page of the lab uses. It was merged on
2026-12-25, and the plan starts from it.

**Not in this piece:** the Doomscale eggs of 4:25, the wall after this one, which come next; and Zephyr,
which is on no list, so that `reductions.py` takes a hit under it for a bare one. That second one deserves
an issue.

## 12. Outcome, 2026-12-25

The block is built, and was run on a copy of the lab's database for our five nights: no report reloaded, no
point spent. The owner has not read the trial pages yet, and their own pages are as they were. The live
test was run on 26 December and passes.

### What it says of the real nights

One ability is kept on each night, as in §3.3, and the states are those of §4.1 to the unit.

| Night | Peaks | Players with a defensive up | In the kills | Deaths with one up | Without | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| 7 December, Coiled Altar | 3 | 13.2 % | none held | 4 of 7 | 34 of 46 | none: no night before |
| 16 December | 5 | 69.8 % | 90.7 % | 7 of 60 | 7 of 26 | none: no night before |
| 17 December | 8 | 80.9 % | 90.7 % | 4 of 114 | 5 of 27 | `better`, chance 10 % |
| 21 December | 4 | 75.7 % | 90.9 % | 5 of 53 | 5 of 17 | `unclear`, 51 % |
| 23 December | 5 | 76.5 % | 91.0 % | 4 of 65 | 7 of 20 | `unclear`, 94 % |

The kills' share moves from night to night because each kill counts for the share of our pulls still in.

**What no real night reaches**, and tests alone hold: two abilities on one page; more than eight peaks, the
17th having eight exactly; two peaks in a pull; an ability with no name, or on a boss with no phase; kills of
which none was still in; a night with no peak at all; a peak a note follows, since no note follows one yet;
the verdict `worse`.

### What it costs

Reading the peaks takes 1 to 5 s a page, most on the 17th. The contacts beside them take 3 to 12 s. A
night being followed pays it once for each look that read a pull.

### Against the live log

The three tests of `tests/e2e/test_lab_e2e.py` pass, run on 26 December. In the Mythic pull Blight Vein strikes
18 players at 3:37: 13 with a defensive up, 1 with one ready, 3 with theirs used, 1 not known. No player there
had one left untouched all pull, a state only the nights' pages show.

This piece adds no request: the tests kept the same 174 answers as on 24 December, when they cost 196.85
points. What they cost this time is not known. The hour's counter moved by 300.51, but another session was
fetching kills with the same client at that moment.

### In a browser

By hand, on the pages of 17 and 23 December, at 1,000 and 1,179 pixels, light and dark: no sideways scroll
with eight columns, no error, every tooltip there, and every « mort » that is a link leads to its card.

### What changed on the way

- **The page's sentences.** The reviews found several that were not exactly true. The colour is said to be
  the ground's, since « mort » is red too. A dash and a death are said to be about the players the first
  blow struck, tanks aside. A player is said to count once for each peak.
- **Two labels** say more than on the preview the owner approved: « Défensif restant » for « Il lui en
  restait un », and « Morts au pic, sans défensif actif » for « Morts au pic, sans ».
- **« Cette soirée ne donne pas cette mesure. »** replaces « Ces deux soirées ne donnent pas cette mesure. »
  for every measure a note follows. On a night being followed, the old sentence would have denied the
  figure of the night before until the first peak.

### What it leaves

- **Two readings of a state.** A defensive with two charges, pressed in the ten seconds before the blow and
  over by then, reads « déjà utilisé » though a charge may be left: the core's rule asks that first. A hit
  whose auras the log does not give reads as one with none of theirs on it: 324 of the 11,851 hits of
  Blight Vein held, none of which opens a peak. The page's method says how such a hit counts.
- **A blow the loss cuts in two** keeps the hits before it, as every count of the lab stops at the loss. Of our
  49 heavy blows, none is missed and two are short of one player and of two. Both are the second blow of their
  peak, so no player, state or death changes: only the share taken by shields misses those hits.
- **The measure depends on the kills beside us.** After `lab purge` or another draw, an ability kept by the
  kills' half may fail our own. That night's own note, if it follows the peak, is then refused.
- **An ability that killed nobody** in the pulls read is not measured, even where a note follows it, and
  neither is its peak. That is older than this piece, and would show the day a wall is passed for good.
- **Ice Cold's sentence** was read and kept by the owner on 26 December. Their pages list Ice Cold at each death
  only after `lab load --all` (§7).

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-peak` plan (pull request #117): "Conflicts found"

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why. The design was corrected where it was wrong.

1. **§9 had `night_measures.py` add the measure.** That module reads what any boss has from the views, and knows neither the auras nor the project's defensives. The measure is added by `peak_rows.with_peaks`, from the same reading as the block, before the measures' file is written.
2. **§4.1 said its order was that of « Défensifs à chaque mort ».** It is not: that table looks for a defensive left before one that was active. Here « actif » is asked first. The design now says why.
3. **A peak that a note follows.** §6 keeps it measured « even where the ability killed less », while §3.2 asks three pulls and half of the kills. The note wins: its ability is read from its first peak. Its deaths must then be measured too, since a peak is read on a measured ability alone: `deaths_behind` asks for them, and the ability's deaths then stand in « Ce qui bouge » as well.
4. **Kills beside us, none of them still in at that moment.** §3.2 only spoke of no kill at all. Our own pulls are asked, and the block has a sentence of its own.
5. **§5 set no limit on the columns.** The night of 17 December has eight peaks, which just fit in a window of 1000 pixels. The eight latest are drawn, and the row's count and list read them all.
6. **What a kill's peak counts for.** Its shares are weighed by `kill_cut.py`, as §5 asks. Its deaths are counted whole, since a part of a death is nobody. The method says both.
7. **A death at the peak that came after the loss** has no card: it is counted, and its « mort » is not a link.
8. **Ice Cold's sentence is written by an agent**, on 2026-12-25. `verified` in `data/lab/defensives.toml` is the day the owner last reviewed the sentences, so it does not move until they have read this one.
9. **Two helpers lose their underscore**, `read_lived` (`contact_rows.py`) and `cooldown_text` (`defensive_tips.py`), rather than being written twice.
10. **PR #112 was merged after this plan was first written.** It gives the palette a red dark enough for words, `--bad-text`. « mort » was the one word of the lab to be written in `--bad`, which reads at 3.83 to 4.41 to 1 where small text needs 4.5. It is written in `--bad-text`, and a test of Task 4 holds it to that on the page, on a panel and on a shaded row, in both themes.
