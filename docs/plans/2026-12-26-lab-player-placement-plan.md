# The raid lab's player page, placement: implementation plan

**Goal:** a raider's page says what they do with the time they cast nothing, running or standing, and names the
few moments where they run well beyond the players of their specialisation.

**Spec:** `docs/plans/2026-12-26-lab-player-placement-design.md`, amended with this plan where it says so. It
extends slices 2 to 5 of the raider's page, whose constraints hold: test first, the sanctioned names only, one
raider named, no network, no change of schema, and no opening of the owner's own database.

This plan records the rules and the order of work. The code is the record of the rest.

**Status:** built on 2026-12-26, on the owner's yes. What the build changed is in « What the build changed ».

## What was tried first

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

## The rules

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

## The new arithmetic

In `placement.py` and `placement_rows.py`, whose code is the record. Its tests: a silence cut at each second, on
both sides of 3.5 yards; one that ends on a second leaves no empty piece; a run beyond the peers on both halves is
a moment, and is none on either half alone, on five pulls, or less than ten yards further; exactly ten yards
further is enough; the ninth peer in ten must be passed; nine peers tell nothing; windows in a row are one moment,
and a phase or a stay that ends does end it; a moment's yards leave out who did not live all of it; a teammate's
moment that touches; the halves stay even when the night's fight ids are all odd. On the rows: a window half lived,
a phase entered twice, a boss with no phase, a place older than three seconds.

## Files

| File | Holds |
| --- | --- |
| `src/wowperf/lab/placement.py` | the split, the windows, the rule of a moment; pure |
| `src/wowperf/lab/placement_rows.py` | how players move, read from the `positions` view; who the teammates and their peers are |
| `src/wowperf/lab/placement_model.py` | the block: the two readings, the moments' lines, their maps, and the state it is in |
| `src/wowperf/lab/cycle_model.py` | lends the block the raider's silences, so that they are worked out once |
| `src/wowperf/lab/player_model.py` | `PlayerPage.placement`; `readings_of` gains the two measures |
| `src/wowperf/lab/player.py` | the block read with the page's own nights and kills |
| `src/wowperf/lab/pages/placement.html.j2`, `placement.css` | the section, after « Ta survie »; the method's paragraph joins « Comment c'est lu » |
| `.claude/skills/drafting-a-player-note/SKILL.md` | the two keys, what a moment is, and that a run is no fault before the raid leader says so |
| `CLAUDE.md` | the raider's page, and the command's row |

## What the page says in each case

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

## Tasks

Each one test first, and the lab's suite, `ruff` and `mypy` green at its end.

- [x] 1. `placement.py`, from the tests above
- [x] 2. `placement_rows.py`, on a small database: the four cases named above, and a player who died in a window
- [x] 3. The two halves as readings, rules 1 to 3; a test that they and the part without a place add up to the
      page's silence
- [x] 4. The teammates and their peers, rule 7; a test that this block holds no name, class or specialisation of
      theirs
- [x] 5. The moments' lines and their maps, rules 5 to 9; a map keeps one scale on both axes, with a way of one
      point or a place outside the peers' cloud
- [x] 6. The section, its method and its words for each case of the table above; no figure without its badge
- [x] 7. The measures file, and a note that names or follows either half
- [x] 8. The skill and the tests that hold it to the file; `CLAUDE.md`; the end-to-end test reads the block on the
      pull it already has
- [x] 9. Every raider of every night, on a copy: how often each case occurs, the tables above again, every other
      figure of the page unchanged, no other raider named, and the time a page takes
- [x] 10. A review by someone who did not write it, and its fixes
- [ ] 11. The owner reads their own page. The slice is done when they say that it tells them something true

## What the build changed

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

## Confirmed by the owner

**No split where more than a third of the silence has no place** (rule 3), confirmed on 2026-12-26 with the go to
build. The question said that at least half of Coiled Altar's pages would lose the split. That was the trial's
fault: two of its twenty do.

The design's own choices, its §3, were put to the owner with the document, and they asked for this plan on them.

## Not in scope

- Where to stand, which needs the raid leader's plan (design §9).
- Moments where a raider runs less than their peers.
- A key for a moment: a note speaks of one in words.
- The night page. Where the raid stands is the roadmap's « Where we stand ».
