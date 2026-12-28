# The raid lab's raid cooldowns: when the kills press theirs, and when we press ours

**Status:** asked for by the repository owner on 2026-12-26, after an exploratory reading of our nights.
Written the same day with a preview of the block on real figures, `out/lab/apercu-cooldowns.html`, which
stays out of git. The owner asked for its plan the same day,
the `lab-raid-cooldowns` plan, pull request #129, first built whole in a throwaway copy, then built
in the repository on the same day. The sections below say what the code does, and §12 what our
nights gave.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout and whose §3 lists
"group cooldowns at the moments that kill", the one part of that line never built;
`docs/plans/2026-12-22-lab-any-boss-design.md`, whose measures it adds to; and
`docs/plans/2026-12-25-lab-peak-design.md`, which looks at each player's own defensives and leaves the
raid's out.

## 1. The question

The second series of Caustic Waves on Mythic Ula'tek comes between 2:00 and 2:40. Of the 82 pulls of our
four nights still going at 1:58, 40 were lost before 2:35. The raid takes the same damage there as the
kills near us. The night page shows what killed, who was hit and who had a defensive of their own. It does
not show that the kills answer that moment with the raid's cooldowns, and that we have none left but four
we never press.

The core judges this on one pull: `spikes.py` takes the heaviest five seconds and says whether a group
cooldown answered. It knows nothing of the kills, and nothing is pooled over a night.

## 2. Decisions

Asked for by the owner: a block on the night page, for any boss, with our cooldowns and the kills' on one
time line, the moments they cover and we do not, and what we still had.

Taken while writing, for the owner to confirm by reading:

- **The kills say which moments matter**, not a list of ours and not the damage (§4.1). A moment is where
  they press.
- **A kill is read only as far as our own pulls went** (§4.2). A pull lost in the middle of a moment had less
  time to press. The first figure given to the owner, 88 % of the kills against 4 % of our pulls, did not
  allow for that and used a window picked by hand. By the rules below it is 69 % against none of 21.
- **Four cooldowns join the list, in the lab's own file** (§3.2). They do not join the core's lists, since
  that would also change every death card and the Mythic+ and raid reports. (Amended the same day, once
  that change was measured and the owner took it: they are in the core's `data/externals.toml`, and the
  lab's file no longer lists them. What this document says of them elsewhere holds, but for the file they
  are in. The block reads the same list and does not change. Two other parts of the night page do: its
  death cards list the four among what the others had, for the pulls loaded since, so our nights need
  `lab load`; and the measure of what each defensive takes off leaves out the hits that landed under one
  of the four, which moved at most three figures of a page, by one point each, on our four Ula'tek nights.)
- **Zephyr stays out.** It covers five players, not the raid (§3.2).
- **The block describes.** A moment is marked « peu couvert », never « à couvrir »: the raid may have kept its
  cooldowns on purpose.
- **Our players are named**, as in the other blocks. No other guild's is.

## 3. What counts as a raid cooldown

### 3.1 The core's list

Those the core already marks `group = true`, in `data/externals.toml` and `data/throughput_cooldowns.toml`,
held by class and specialisation through `spikes.answers_for`: Rallying Cry, Spirit Link Totem, Power Word:
Barrier, and the healers' own such as Divine Hymn, Tranquility, Convoke the Spirits, Ascendance or
Apotheosis. Avenging Wrath stays a group answer, as the owner decided for the core.

### 3.2 Four more

They are on no list of the project's, and the kills lean on them. Each was found cast in the logs held,
under the id given, by the specialisations given.

| Cooldown | Id | Pressed by | Base cooldown | Shortest gap seen between two presses |
| --- | --- | --- | --- | --- |
| Anti-Magic Zone | 51052 | Death Knights of the three specialisations | 4 min | 181 s, of 225 |
| Darkness | 196718 | Demon Hunters of the three specialisations | 5 min | 180 s, of 105 |
| Aura Mastery | 31821 | Holy Paladins | 3 min | 180 s, of 140 |
| Vampiric Embrace | 15286 | Shadow Priests | 2 min | 121 s, of 248 |

The base cooldowns are the Warcraft Wiki's (warcraft.wiki.gg, read 2026-12-26). They are taken as they are,
as everywhere in the project: a talent that shortens one makes the block say « en recharge » where the
button was back, and never « prêt » where it was not. The gaps say that such talents are in use for the
first two.

They go in `data/lab/raid_cooldowns.toml`, with a verified date. The same file says of every cooldown,
the core's included, whether it reduces damage or heals, which no list says today. Adding the four to the
core is worth an issue of its own.

**Zephyr** (374227) is left out: over 313 presses it covered five players at the median, and at eight
presses in ten at least. Anti-Magic Zone and Rallying Cry covered 13, Spirit Link Totem 16, Divine Hymn 20.

## 4. The rules

### 4.1 A moment

Read on the kills beside us, in each phase, from its opening. A phase a pull comes back to counts afresh, each
visit from its own opening, and a boss that names no phase is one stretch from the pull's start. Half of the
kills at least must have reached the phase.

- a second is **answered** when at least 40 % of the kills still in the phase press a raid cooldown within
  five seconds of it;
- answered seconds at most eight seconds apart make one **moment**;
- it is kept when at least half of the kills that reached the phase press one in it, five seconds either
  side included, and while at least half of them are still in the phase.

The block shows the moments at least one of our pulls reached, and says how many none of them did.

On our nights, each with the 50 kills nearest it, the rule finds the same moments every time:

| Night | P1, first | P1, second | P1, third | P2, first | P2, second |
| --- | --- | --- | --- | --- | --- |
| 16 December | 0:05-0:53 | 1:40-1:53 | 2:09-2:31 | 3:14-3:41 | 4:50-4:59, not reached |
| 17 December | 0:05-0:53 | 1:40-1:53 | 2:09-2:31 | 3:14-3:41 | 4:50-4:59, not reached |
| 21 December | 0:05-0:53 | 1:40-1:53 | 2:08-2:31 | 3:14-3:41 | 4:50-4:59, not reached |
| 23 December | 0:04-0:54 | 1:40-1:51 | 2:08-2:31 | 3:15-3:41 | 4:49-4:59, not reached |

The first two nights are read beside the same 50 kills, but 23 December shares only four with them: another
set of kills gives the same moments. At 33 % instead of 40 %, the same five moments come
out, a second or two wider. At 50 %, the first one splits in two on the last two nights; the third stays.
Without Vampiric Embrace on the list, the third ends by 2:19 and 62 to 70 % of the kills press in it, instead
of 86 to 90 %.

These thresholds were chosen on one boss. The page states them in its method.

### 4.2 Covered

A pull **covers** a moment when one raid cooldown at least is pressed in it, five seconds either side
included, before the pull's loss. A pull counts for a moment when it was still in the moment's phase as the moment
opened: one gone to the next phase early is still going, and does not count.

For the kills, each of our pulls that counts asks the question again: how many of them had pressed by the
instant at which that pull was lost? The figure is the average over our pulls. It is what the kills would
show had they died when we did.

A moment is **« peu couvert »** when at least five of our pulls reached it and the share that covered it is
under half of the kills'. While a night is being followed there is no such mark, a mark being a verdict.

### 4.3 What each of our cooldowns was doing

For each pull that reached a moment, and each cooldown its holder pressed at least once in the night's pulls
at this boss and difficulty:

| State on the page | Rule | On our four nights |
| --- | --- | --- |
| posé | pressed in the moment | 1,060 |
| prêt | not pressed, and either not yet pressed in the pull, or its base cooldown was over | 1,799 |
| en recharge | pressed earlier in the pull, less than its base cooldown before | 1,042 |
| mort | its holder was dead as the moment opened, with no cast later than 1.2 s after the death | 18 |

They are tried in this order: posé, mort, prêt, en recharge. A cooldown its holder never pressed all night is
left out, since a talent not taken looks like a button not used.

The 1.2 s are there because the log writes some casts after their caster's death: on our nights the latest of
those comes at 1,023 ms, and the first true return at 1,390 ms.

**« prêt » from the first second** rests on the game giving these cooldowns back between two pulls. The core
does not assume it (`2026-09-29-healing-cooldowns-design.md` §5), and found no sign of it on another
raid's night. On ours there is one: from a pull to the next, Spirit Link Totem was pressed again under its
180 s in 22 of 100 cases, after 99 s at the shortest, and never within a pull. The lab therefore reads a
cooldown not yet pressed in the pull as ready, and the method says so.

*Proposed 2026-12-28, not built:* the core takes this reading on a raid boss, for a cooldown of
120 s and more, and the lab's death cards with it; the sign above is measured there on every listed
ability, against each player's own shortest gap. See `2026-12-28-dead-and-ready-on-a-boss-design.md`
§4.

« prêt » is a fact, not a fault. In the first moment, which we cover, most of ours are ready and unpressed:
nobody presses everything at once.

## 5. The block

A section « Cooldowns de raid », after « Prêts au pic ? », since one asks about each player's own button and
the other about the raid's. It holds:

1. **One sentence**: the moment where the gap is widest, among those marked, with the kills' share said for what
   it is: what they had pressed there by the instants our pulls were lost, not what a whole kill presses. On 23
   December those are 69 % and 43 of 50. With none marked, it says that none is. It does not say that our pulls
   cover them: with fewer than five pulls there, no moment can be marked, whatever they did. While a night is
   being followed the page says that it gives no mark yet.
2. **« Quand ils partent »**: one time line per phase, five seconds a bar, the kills above and ours below, in
   cooldowns pressed for each pull still in the phase. The moments lie behind, marked ones in red. A bar's tooltip
   names every cooldown pressed in it and says out of how many pulls. A bar needs three pulls still there.
3. **« Moment par moment »**: a row per moment, with the share of the kills that cover it, how many of ours
   do, how many cooldowns a pull spends there on each side and how many of them reduce damage, then the five
   the kills press most. One that none of us pressed says « pas posé cette soirée », which is true of a
   specialisation we lack and of a button we kept. Its tooltip says what that leaves out: a press after the loss,
   and a healing cooldown pressed by a damage dealer.
4. **« Nos cooldowns, un par un »**: a row per cooldown under its holder's name, given once, and a column per
   moment, with how many pulls found it in each state. In a marked moment « prêt » is on red. Those left ready
   most often in the marked moments come first.

On 23 December the third table says it in four rows. Between 2:08 and 2:31, the two Rallying Cries and the two
Anti-Magic Zones were ready 83 times out of 84, and the last holder was dead. Every other cooldown was
recharging, or its holder dead.

No cell relies on colour: the word says it.

**With no kill to compare**, as on Coiled Altar on 7 December, there is no moment. The block shows our own time
line and says: « Aucun kill de référence : on ne sait pas quels moments ils couvrent. »

**With no raid cooldown pressed all night**, there is no section, and the method says why.

The preview's figures are the real ones of 23 December.

## 6. What it says of our nights

| Night | Moment | Kills that cover it | Ours | Cooldowns a pull, kills / ours |
| --- | --- | --- | --- | --- |
| 16 December | 2:09-2:31 | 78 % | 4 of 18 | 1.4 / 0.3 |
| 17 December | 2:09-2:31 | 85 % | 1 of 18 | 1.6 / 0.1 |
| 21 December | 2:08-2:31 | 75 % | 0 of 15 | 1.4 / 0.0 |
| 23 December | 2:08-2:31 | 69 % | 0 of 21 | 1.4 / 0.0 |

It is the only moment marked, on each of the four nights. The three others are covered by 83 % of our pulls at
least. In the second, 1:40 to 1:53, we spend more than the kills do: 3.4 to 4.4 a pull against 2.3 to 2.8.

At the peak of Blight Vein, 3:15 to 3:41, both sides spend as much: 6.6 against 7.1 on 23 December. So the kills
cover the third moment without arriving at the fourth with less.

Part of the gap is the raid's make-up: Vampiric Embrace is what the kills press most in the third moment, and we
have no Shadow Priest. Rallying Cry comes next, and we have two.

## 7. The measure

`covered.<phase>`, or `covered` on a boss with no phase: « Moments couverts en P1 ». A percentage, higher is
better, `derived`, against the kills. A pull gives the moments it covered, out of those it reached; one that
reached none has no part. Both nights are read with this night's moments, so the verdict compares like with
like.

It is given for each phase that has a moment one of our pulls reached. It counts moments and not presses, so
spending more in one already covered does not raise it.

| Night | P1, ours | P1, kills | Verdict | P2, ours | P2, kills |
| --- | --- | --- | --- | --- | --- |
| 16 December | 76 % (50 of 66) | 93 % | none: no night before | 7 of 7 | 96 % |
| 17 December | 71 % (46 of 65) | 96 % | `unclear`, chance 27 % | 12 of 12 | 100 % |
| 21 December | 73 % (49 of 67) | 93 % | `unclear`, 88 % | 5 of 6 | 85 % |
| 23 December | 72 % (55 of 76) | 91 % | `unclear`, 85 % | 9 of 9 | 100 % |

These are `measures.judge`'s own verdicts, by the code of the plan. One moment never covered costs about a quarter
of the figure, which is what a note would follow.

## 8. How it is built

| Part | Role |
| --- | --- |
| `data/lab/raid_cooldowns.toml`, `raid_cooldowns.py` | the four more, and which cooldowns reduce damage; read as `received.py` reads its file |
| `cooldown_moments.py` | pure: moments, what a pull covers, the kills at our own losses, the states, the measure |
| `cooldown_rows.py` | reads the presses, the phases, the losses, the rosters and the deaths, on both sides |
| `cooldowns_model.py`, `pages/cooldowns.html.j2`, `pages/cooldowns.css` | the section, every figure written out |
| `night_measures.py` | reads a measure made apart from the base's, for the peaks and for this one |
| `night.py`, `pages/render.py` | read the cooldowns once, add the measure after the peaks', and draw the section |
| `opening_model.py` | the measure's tooltip |
| `.claude/skills/drafting-a-lab-note/SKILL.md`, `CLAUDE.md` | the measure's key, and the section in the command's row |

Every press is already in the `casts` table, ours and the kills', so no table or column is added, no report is
loaded again and no request is made. The moments and the measure come from one reading and cannot disagree.

One night's reading takes about a tenth of a second, the 50 kills included.

The boss page has no such block in this piece. The measure's three nights answer for the trend.

## 9. What it cannot say

- **Cause.** The kills press there and we do not, and we die there. That does not say that a press would have
  saved a pull. The kills also find half as many players already hurt at a wave.
- **The plan.** The log does not say what the raid had agreed to keep, nor for when.
- **Reach.** A Rallying Cry pressed far from the raid counts as one pressed on it.
- **Strength.** Avenging Wrath and Divine Hymn count for one each. That is why the table says how many reduce
  damage, and which the kills press.
- **A boss whose phases follow its health.** There the kills press at different times, fewer moments come out,
  and a phase may have none. The block then says less, not something false.
- **A single raid leader's habit.** The moments are what half the kills do near our item level. A plan of ours
  that works otherwise would be marked all the same.

## 10. Tests

- **Unit**: a second answered at 40 % and just under; two answered stretches eight seconds apart and more; a
  moment kept at half the kills and just under; the phase's end, with half of the kills left and fewer; a
  press five seconds before a moment and earlier, and one after the loss; a pull lost as a moment opens; the
  kills read at each of several losses; the mark on both sides of half, at five pulls and at four; each state
  of §4.3 and their order; a holder brought back; a cooldown never pressed all night; the measure's parts.
- **The data file**: each id once and none on a core list, a holder for each of the four, a kind for every
  cooldown of the core's group list, so that a new one there fails a test here.
- **Integration**: a database made in the test, through to the page: names of ours alone, no kill, no press,
  no phase, a night being followed, the page rules.
- **End to end**: fight 21 of `jMB8vZQWh7N6PyD1`, which the lab's live test already fetches. Up to its loss it
  holds presses of nine raid cooldowns, two Anti-Magic Zones and one Darkness among them, so it checks two of
  the ids of §3.2 against the live log. It asks for the states at a moment given by the test, since one
  report has no kill beside it. No request is added.
- **Real run**, before it is called done: our four Ula'tek nights and Coiled Altar's, with how often each state
  occurred, held against §4.3 and §6.

## 11. When

It depends on nothing in progress. The raider's page and the Mythic+ opening, built in other sessions, touch
none of these files but `CLAUDE.md`.

**Not in this piece:** the four cooldowns in the core's lists; the healing done under a cooldown, which the
kills are stored without; a proposed rotation, which is the raid leader's to write.

## 12. Outcome

Built on 2026-12-26 on the branch `lab-raid-cooldowns`, one task at a time, each read by a reviewer before the next.

**Our five nights**, read on a copy of the database, give the counts of §4.3, §6 and §7 one for one: 1,799 prêt, 1,060
posé, 1,042 en recharge and 18 mort. Each of the four states occurs. The same moment is the only one marked on each of
the four nights at Ula'tek, and Coiled Altar, with no kill beside it, shows our own time lines and no moment. No press
within five seconds of a moment falls on the other side of a phase change, on either side.

**In the browser**, at 1180 pixels: 23 December in the light theme, Coiled Altar in the dark one, and 23 December as
while it is followed, in the dark one. Nothing scrolls sideways, the console is empty, and the followed page marks
nothing and says why. The longest tooltip of a bar names 13 cooldowns and fits on the screen.

**What the reviews changed**, beyond the plan:

- *The mark is computed in whole numbers.* Rounded shares marked some moments at exactly half of the kills' share,
  where §4.2 says under half.
- *A cast up to 1.2 s after a death is not a return* (§4.3). The plan had 0.5 s, and a Demon Hunter's Shattered Souls
  comes later than that.
- *A bar names every cooldown it holds.* The plan cut the list at five without saying so.
- *Three sentences of the page were untrue on our nights*, and the plan had written them: the kills' share said of
  whole kills, « jamais posé chez nous » of what one night shows, and « encore en jeu » of pulls still in the phase. §5
  says what they became. A fourth had the mark's threshold typed in words; it now comes from the rule's constant.

- *The method says whose clock the page shows*, and that the kills' share of a measure is read at our own losses; the
  measure's tooltip says that the nights before are read at this night's moments. So one night may give two figures on
  two pages: 21 December's P2 reads 83.3 % on its own page and 100 % on 23 December's.
- *A pull whose phases all open after its loss counts for no moment.* It would have stopped the whole page. None of the
  pulls held is in that case.
- *Five rules had tests that a wrong rule passed*: the 40 % itself, the half of the kills that reached the phase, how many
  cooldowns reduce damage, a phase the pull comes back to, and the widest gap. Each is now held.

`CLAUDE.md` holds the text at the end of the plan, on the owner's yes.

**The end-to-end test of §10** was run on 2026-12-26 on the owner's yes, once the branch held `main`: it passed, in 37 s
and for 79.66 points of the hourly 3600. The pull read afresh from the API gives the presses of nine raid cooldowns and
the states the test expects.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-raid-cooldowns` plan (pull request #129): "Conflicts found"

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why. The design was corrected in the commit that adds this plan wherever it says otherwise.

1. **With no moment marked, §5 had the page say that our pulls cover the kills' moments.** Under five pulls no moment can be marked, so it would have been false. The page says that none is marked.
2. **« Personne chez nous », §5,** reads as « we have no such player ». We may have one who kept the button all night. The page says « jamais posé chez nous », which is true of both.
3. **A phase the pull comes back to** is a stage of its own, timed from its own opening, and a boss that names no phase is one stage. §4.1 said « in each phase, from its opening » and no more. Ula'tek has no such phase; the tests reach it.
4. **« Under half » is strict, §4.2.** The page says « plus de deux fois moins souvent », not « au moins ».
5. **The French check of the night page bans the word « cooldown »,** as English left behind. The raid says « un cooldown de raid », and the owner does. `ENGLISH` in `tests/lab/test_night_page.py` now allows it in those three words and nowhere else.
6. **The page promised this block**: its method ended with « Les recharges de groupe aux moments les plus lourds viendront avec les prochaines étapes du lab ». That sentence goes.
7. **`peak_rows.with_peaks` already split a measure's pulls between our nights and the kills.** This measure needs the same, so it moves to `night_measures.read_apart`, and the peaks use it. Their figures do not change: their own tests are not touched.
8. **What the measure counts does not fit in its label.** « Moments couverts en P1 » says neither what a moment is nor who covers it, so its tooltip in « Ce qui bouge » carries a sentence of its own, with no figure in it.
9. **The log's echoes.** The raider's page drops the second row of a press the log writes twice (`cycle.py`, `ECHO_MS`). Measured on 2026-12-26 over the 5,714 presses of these cooldowns the database holds: none is written twice within 50 ms, and the pulses of Divine Hymn and Tranquility are logged under ids of their own, which no list names. So nothing is dropped here.
10. **A cooldown the core comes to mark `group = true`** is refused by `load_raid_cooldowns` until `data/lab/raid_cooldowns.toml` says whether it reduces damage or heals. Every night page would then refuse to be written, which is why a test loads the shipped files: it fails first, in CI.
11. **`CLAUDE.md` is not touched.** Its lab section and its command table would gain a few lines. That text is the owner's to agree to: it stands at the end of this plan.
