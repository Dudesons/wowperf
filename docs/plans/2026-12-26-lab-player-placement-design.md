# The raider's page: placement, read from how they move

**Status:** asked for by the repository owner on 2026-12-26, after a first reading of the positions, and
written the same day for them to review. They confirmed it that day by asking for its plan, which
amends §4 and §5 where they say so. Built: pull request #137, and the clearer block of
`2026-12-26-lab-player-moments-design.md` by #140.

**Extends:** `2026-12-25-lab-player-page-design.md`, whose rules hold throughout and whose §5.4 left this
block to a design of its own; the `lab-player-cycle` plan, pull request #125, whose silences it cuts
in two; and `2026-12-23-lab-contacts-design.md`, whose rule that a map is drawn only where places
differ it keeps.

Every figure below was measured offline on a copy of the lab's database: our five nights, 100 raider-nights
of eight pulls or more, and the 50 kills nearest each night. Coiled Altar has no kill, so what is set beside
peers rests on Mythic Ula'tek alone: 80 raider-nights, 77 of them with ten peers or more.

## 1. The question

The page says what a raider presses, what they keep up and what kills them. It does not say how they move.
A coach asks two things of placement: *are you in the right place?* and *what does getting there cost you?*

The log answers the second and not the first. It holds where everyone stands, and nothing of where the raid
leader asked them to stand.

## 2. What the positions say

**They are dense enough.** A player has a position on 97 seconds in 100, from their casts and from the hits
they take, on our side as in the kills. No request and no table is needed.

**Where a raider stands is the raid's plan.** By windows of five seconds, our raiders stand where fewer than
5 % of their peers do in 9.6 % of the windows. A peer put in their place does in 9.1 %. At the moments where
one of ours does, up to ten do at once. A page that told a raider « you are not where the others are » would
be telling them about the plan.

**How far they run in all says nothing.** Yards a minute in Stage One, against the median of the
specialisation, hardly go with silence (rank correlation 0.16 for the kills' damage dealers) and not with
damage (-0.07).

**Silence while running does.** It is the raider's own: ranked against their peers, a raider keeps their place
from even to odd pulls (0.76) and from night to night (0.80). In the kills it goes with less damage (-0.25,
917 players), a little more than silence while standing does (-0.18). That is a link and not a cause.

**A few runs set a raider apart from their peers, and they come back.** The rule of §4 finds 116 of them on 77 pages. A
window that sets a raider apart on their even pulls does so on their odd ones 62 times in 100, against 7 by
luck. On another night of the same raider, 78 of 111 are there again.

## 3. Decisions

Agreed by the owner on 2026-12-26, before this document: silences cut in two; the moments where a raider moves
unlike their peers; a small map for those and no general one; no verdict on a place.

Changed since by the measures, and confirmed by the owner:

- **Standing elsewhere does not make a moment.** The first proposal had « or stand where they do not go ». It
  is no more frequent for us than for a peer (§2), so it would fill the page with the raid's plan. The map of
  a moment still shows the place.
- **No verdict on the silence while running either.** The first proposal left that open. Time without a cast
  is already judged, and judging the same seconds twice would add chances of a lucky verdict and no
  knowledge. The two halves have no good way to move: a note that follows one reads `plus` or `moins`.

Taken while writing, and confirmed by the owner:

- **A moment says how many teammates run apart then as well**, as a count and without a name. It is what tells
  a raider's habit from the raid's plan: 42 of the 116 moments are the raider's alone, and up to
  nine teammates share one.
- **The page asks and does not blame.** A moment is followed by « Une consigne, ou une habitude ? ».

## 4. The rules

1. **A second of silence** is one inside a gap of more than 3 seconds without a cast, as the page already
   reads it (`cycle.SILENCE_MS`). It is **running** when the raider moved by 3.5 yards or more in it, half of
   the speed a character runs at, and **standing** below. With no position within 3 seconds it is
   **unplaced**, and counted so: 1 % of the time alive, a tenth of the silence. The threshold hardly matters
   to the running half: at 2, 3.5 or 5 yards its figures of §2 move by 0.04 at most.
   *Amended by the plan (its rule 3):* a night with more than a third of its silence unplaced has neither half.
2. **The three add up** to the time without a cast already on the page. They are read up to the same end, at
   the same moments for the peers, and the earlier nights at tonight's, as that figure is.
3. **A window** is five seconds, counted from the start of the phase, or of the pull on a boss that names no
   phase. A pull counts in one when the player lived all of it and has a position on three seconds of it.
4. **What a raider usually runs** in a window is the median of their pulls there, five at least.
5. **A window sets them apart** when that is beyond nine peers in ten, and at least 10 yards more than the
   peers' median, over all their pulls, over the even ones and over the odd ones, three pulls at least in
   each half. Ten peers at least must stand in the window.
   *Amended by the plan (its rule 4):* the halves are every other pull of the raider's, not the odd and the even
   fight ids, which the figures below were read with. The plan gives the table again.
6. **A moment** is a run of such windows in a row.
   *Amended 2026-12-26 by `2026-12-26-lab-player-moments-design.md` §2 (rules 1 to 3):* a second
   of 14 yards or more is a leap or a throw, no part of a run, and sets a raider apart by a rule
   of its own; a tank is read beside the tanks the same enemy strikes.

Without the halves, rule 5 keeps 218 windows and three moments on the median page; 91 of the windows do not
hold on both halves. With them:

| Moments on the page | 0 | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| Pages, of 77 | 19 | 21 | 22 | 10 | 4 | 1 |

109 of the 116 are in Stage One, since few of our pulls live long in Stage Two; 106 last one window.

Running *less* than the peers is not looked for: it is rarely a thing to work on, and it often means a
different task.

## 5. The block

« Tes déplacements », after « Ta survie ». Two parts.

**Quand tu ne lances rien.** One table, three nights and the peers' band as elsewhere: « en courant », « à
l'arrêt », and under it the share without a position. One sentence says what the raider can do with it: while
running, an instant spell or an earlier start; while standing, the time was there.

**Où tu cours plus que tes pairs.** One line for each moment:

| Column | What it holds |
| --- | --- |
| Moment | the time into the pull, as the raider reads it on their timer, and the phase |
| Tu cours | yards, on each of the three nights, over the same windows |
| Tes pairs | their median, and what nine in ten stay under |
| Sans lancer | seconds without a cast in the moment, theirs and the peers' median: a run under instant spells costs nothing |
| Le raid | how many teammates run apart then too |

Under each line, a map: the raider's usual way through the moment as a line, one point a second, and a dot for
each peer where they stand at its end. Same scale on both axes, x to the right and y up, the frame around what
is drawn, a bar of 10 yards. It draws no room, which the log does not hold.

*Amended 2026-12-26 by `2026-12-26-lab-player-moments-design.md` §2 (rules 4 to 9) and §3:* the
block is « Où tu bouges plus que tes pairs », with a second table for leaps and throws; each
moment says what is cast and whom the raider fights, and its map marks where each boss strikes.

One Blood Death Knight of ours, on 23 December, would read: at 1:45 in P1, 58 yards where the median of 58
peers is 6 and nine in ten stay under 28; 59 and 58 on the two nights before. Their silence is 8.0 % running
and 5.7 % standing, where the peers' medians are 4.4 % and 3.1 %. The question « consigne ou habitude ? » is
then theirs and the raid leader's to answer.

*Amended 2026-12-26:* that example is the tail's throw and no run; see
`2026-12-26-lab-player-moments-design.md` §1 and §5.

**What the block says when it has less:**

| Case | What is shown |
| --- | --- |
| No kill at the boss | the first table without a band; « pas de kill à côté : on ne peut pas dire où tu cours plus » |
| Three to nine peers | the first table with its band; the second says ten are needed |
| Fewer than three peers | the first table without a band, as the rest of the page does |
| No moment | « Aucun moment où tu cours nettement plus que tes pairs », a result and not a gap |
| More than a third of tonight's silence unplaced (added by the plan) | no figure for the two halves, and why |

## 6. Measures and the note

Two measures join the page's file: `player.silent.running` and `player.silent.standing`, with no good way to
move, badge `derived`. A note can name them and follow them. A moment has no key: the next night may not have it, and
what it costs is in the first of the two. A note can speak of one in words.

The skill `drafting-a-player-note` gains the two keys, and one line: never call a run a fault before the raid
leader has said whether they asked for it.

## 7. How it is built

- `placement.py`, pure: seconds, the split, windows, the rule of §4.
- `placement_rows.py`: positions of the raider, of the peers, and of the teammates and their own peers for the
  count. All of it for every raider of five nights took under three seconds on the copy.
- `placement_model.py` and `pages/placement.html.j2`: the block, which decides nothing. The page's script gains
  nothing: the maps are drawn when the page is written.
- The silences come from `cycle.silences`, not from a second reading of them.

No schema change, no reload, no request, no quota.

## 8. Tests, and what proves it

Unit tests on made-up tracks for each rule and each side of each threshold; the split adding up to the figure
it cuts; a page test for each row of §5's last table; the page's invariants and the names test extended to the
block, a teammate being a count. The lab's end-to-end test gains an assertion on the block, on the pull it
already reads.

Then all 100 real pages, with the distribution of every state, compared with §4's table. The block is done when
the owner has read theirs.

## 9. What it does not do

- **It does not say where to stand.** That would take the raid leader's plan, by boss and by raider. If they
  want it one day, it is a table in the boss's file and a design of its own.
- **It does not tell a run from a push.** A knock-back or a grip moves a player as their legs do. One that
  strikes everybody moves the peers too, and sets nobody apart.
  *Amended 2026-12-26 by `2026-12-26-lab-player-moments-design.md` §2 (rule 1):* a second of 14
  yards or more is read apart, as a leap or a throw; the log still does not tell those two apart.
- **It does not explain a silence.** A tank without a target stands silent, and rightly.
- **It has been measured on one boss.** The thresholds of §4 were chosen on Ula'tek, by looking at these same
  nights. The next boss with kills is their first real trial.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-player-placement` plan (pull request #137): "What was tried first"

Outside the repository on 2026-12-26, on a copy of the lab's database: the two modules below, eleven tests,
`ruff` and `mypy` clean, then every page of our five nights.

- **The rule keeps as many moments as the design's reading, and not quite the same ones**: 115 on Ula'tek's 80
  raider-nights, against 116.

  | Moments on the page | 0 | 1 | 2 | 3 | 4 | 5 |
  | --- | --- | --- | --- | --- | --- | --- |
  | Pages, of 80 | 22 | 23 | 19 | 11 | 4 | 1 |

  31 of the 115 are the raider's alone (the design's reading had 42), 35 are shared with one teammate, and nine
  with eight.
- **A window in six hangs on how the pulls are halved.** The design's reading halved them by odd and even fight
  ids. Halved so, this code keeps 119 of that reading's 127 windows; by every other pull, 104 of them and 21
  others. Neither way is truer: a window kept comes back on another night of the same raider 82 times in 117 by
  every other pull and 83 in 114 by fight ids, where any window at all does 798 times in 3,971. Rule 4 takes the
  one that makes even halves. A moment near the threshold can come and go, and the method says so.
- **The three parts of the silence add up** to the figure the page has, to the last bit, on all 100 pages.
- **The halves stand apart from the peers often**: of 80 pages, 44 are over the middle half while running and 41
  while standing; 34 and 37 are inside it, two and two under.
- **A silence can have no place.** This trial counted as unplaced every second without a row of its own, even
  between two near places, against the design's rule 1. Read as the design says, the share is 1 % in the middle
  and 25 % at most on Ula'tek, and 12 % and 50 % on Coiled Altar, where the raid takes few hits. Hence rule 3,
  which the design did not have.
- **It is quick**: reading how everybody moves, a whole night of ours and its 50 kills, takes 0.4 s.

### The `lab-player-placement` plan (pull request #137): "The rules"

The design's §4 holds. What it left to say:

1. **The two halves have their row whatever they are**, so that a note can follow them from one night to the
   next. Their keys are `player.silent.running` and `player.silent.standing`. Neither has a good way to move.
2. **The earlier nights are read at tonight's moments**, as the whole silence is, each half on its own.
3. **No split where more than a third of the silence has no place.** Such a night has no figure for either half,
   and such a peer is left out of the band. Where it is tonight, the page says why.
4. **A half is every other pull of the raider's**, in the night's order, and not the odd and the even fight ids:
   the log numbers the other fights of the night too.
5. **A moment's yards** are, for each player who lived all of it, those of its windows added up. The raider's is
   the median of their pulls, on each night that has five; the peers' are their median and what nine in ten
   stay under.
6. **A moment's silence** is the seconds of it without a cast: the raider's median pull, the median peer.
7. **A teammate shares a moment** when they have one of their own, beside the peers of *their* specialisation,
   that touches it, on the pulls they played that night on the specialisation they played most.
   The page gives the number and no name, no class and no specialisation.
8. **The time of a moment** is where its first window starts in the raider's pulls, the median, since a phase
   does not open at the same time in all.
9. **The map** draws the raider's usual way, their median place at each second of the moment, and each peer where
   they stand at its last second. A second fewer than three pulls place is left out of the way.

### The `lab-player-placement` plan (pull request #137): "What the page says in each case"

| Case | What it shows |
| --- | --- |
| Enough of everything | both tables, a map under each moment |
| No moment | « Aucun moment où tu cours nettement plus que tes pairs » |
| Three to nine peers | the first table with its band; the second says that ten are needed |
| Fewer than three | the first table without a band, and the page's usual sentence |
| No kill at the boss | the first table alone; no kill says where the raider runs more |
| More than a third of tonight's silence without a place | no figure for the halves, and why; the moments stay |
| No silence at all tonight | the halves at 0,0 % |
| Fewer than six pulls tonight (added by the build) | the second table says how many are needed |
| No window with six of the raider's pulls and ten peers (added by the build) | the second table says so, and not « Aucun moment » |
| Fewer than three peers whose silence has places enough (added by the build) | the first table without a band, and why |

### The `lab-player-placement` plan (pull request #137): "What the build changed"

- **The seconds between two near places are placed.** Players leave no row in every second: between two places at
  most three seconds apart, each second went at the same speed, as the design's rule 1 has it.
- **A teammate needs no eight pulls.** They are read as their own page would read them, so that the count here and
  that page never disagree.
- **Two windows are one moment only while five of the raider's pulls and ten peers went through both in one go.**
  A phase left in between ends the moment. Moments are listed by when they come in the fight.
- **« Aucun moment » is a result, so it is said only where one could have been found**: a window with six of the
  raider's pulls and ten peers.
- **Over both halves is over all the pulls.** A median beyond a figure on each half is beyond it on the whole, so
  the code tests the halves alone.
- **The raider's way ends with a dot**, since a line alone does not say which way they ran.

On all 100 raider-nights, on the copy, with the final code:

| Moments on the page | 0 | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| Pages, of the 77 on Ula'tek with ten peers | 18 | 24 | 18 | 12 | 3 | 2 |

| Teammates in one of the 118 moments | 0 | 1 | 2 | 3 | 4 | 5 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Moments | 33 | 33 | 19 | 10 | 10 | 3 | 10 |

- 107 moments are in Stage One and 11 in Stage Two; 110 last 5 seconds, seven 10 and one 15. All have a map.
- Of the 80 pages on Ula'tek, 40 are over the peers' middle half while running and 39 while standing; 39 and 39
  are inside it, one and two under. Three have too few peers for a moment.
- Coiled Altar's 20 pages have no kill beside them, and two of them more than a third of their silence unplaced.
- No page reaches « fewer than six pulls », « no such window » nor « too few peers placed »: tests alone hold
  those three.
- Every other measure of the 100 pages is what `main` gives, and no page names another raider.
- The block takes one to two seconds of a page that takes about twenty.
- Eleven maps are over 100 yards wide, the widest 220: every peer is drawn, even far off, and the bar of ten yards
  gives the scale.

### The `lab-player-placement` plan (pull request #137): "Confirmed by the owner"

**No split where more than a third of the silence has no place** (rule 3), confirmed on 2026-12-26 with the go to
build. The question said that at least half of Coiled Altar's pages would lose the split. That was the trial's
fault: two of its twenty do.

The design's own choices, its §3, were put to the owner with the document, and they asked for this plan on them.
