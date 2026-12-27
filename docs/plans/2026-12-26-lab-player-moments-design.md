# The raider's page: what a moment of movement is tied to

**Status:** the owner read the block « Tes déplacements » on their own page on 2026-12-26, found it hard to read
« sans voir à quoi c'est lié dans la map du boss », and approved the four changes of §2 the same day.

**Amends:** `2026-12-26-lab-player-placement-design.md`, §4 (rules 3 to 6), §5 and the second line of its §9. The
rest of it holds.

Every figure below is of our Mythic Ula'tek night of 23 December, read on a copy of the lab's database.

## 1. What was wrong

The page told a Blood Death Knight that they « ran » 58 yards at 1:45, where the median of 58 peers is 6.

- **It was no run.** The tail's sweep, Mephitic Thrash, lands at 1:45.9 on every one of the 25 pulls that get
  there, and moves them by 28 yards in one second. Nobody runs at that speed.
- **The 6 yards were of other people's jobs.** 33 of the 58 peers held the tail, as the raider did, and 25 the
  boss. The first moved by 22 yards in that window, the others by one.
- **Nothing said what was happening.** Neither the sweep, nor the tail, nor the boss was on the page.

The first design knew that it could not tell a run from a push (its §9) and trusted that a push strikes the peers
too. It does not when the peers have walked away from it.

## 2. The rules

1. **A second in which a player moves by 14 yards or more is a leap or a throw**, not a run: twice what a
   character runs in one. The log does not tell the two apart, and the page says so. Such a second is no part of
   the yards a player runs, and a window counts with three placed seconds that are none. 193 windows of the
   raid's others and their peers, of 81,562, are lost to that.
2. **A leap or a throw sets a raider apart** in a window when it comes on half of their pulls at least, on each of
   the two halves of the night, and on a quarter at most of ten peers or more. Each window stands alone. What
   moves everybody, as the first second of Stage Two does, sets nobody apart.
3. **A tank is read beside the tanks the same enemy strikes**, both for a run and for a throw: the one whose melee
   hits they took most in the ten seconds before the window, a boss before the adds that strike with it. The
   pulls and the peers struck by another are left out of that window.
4. **What is cast** in a moment is what the enemies cast in it on half at least of the raider's pulls that lived it.
   What the log files under the environment is no enemy's: our own Anti-Magic Zone is among it. A spell cast in
   more than one in five of the night's stretches of five seconds is left out: it says nothing of the moment.
   **What touches the raider** as they leap is read by the same two rules on the direct hits they take from an
   enemy, from two seconds before that second to its end, on the pulls where they leap.
5. **Whom they fight** before and after is, for a tank, the enemy that strikes them most in the ten seconds
   before and after, and for the others but the healers, the one that takes most of their damage then. Around a leap,
   the ten seconds count from its own second, on the pulls that have it. For the others than tanks they stop at the
   phase's edge, where the damage the page holds is counted from. It is said
   where half at least of the pulls agree.
6. **The map shows where each boss strikes**, since the log gives the lab no place of an enemy: the place of the
   player it hits in melee, at the nearest hit within ten seconds of the moment. Only what the log calls a boss is
   drawn, the tail being one.
   > **Amended 2026-12-27** by `docs/plans/2026-12-27-lab-caster-places-design.md`: the lab now holds where an
   > enemy stood as it cast. The map goes on marking a boss by whom it strikes.
7. **A map is drawn on the pulls where the bosses stand alike.** Ula'tek is not on the same side of the room on
   every pull, and a way that is the middle of two sides is nobody's. Each boss is drawn where it strikes most
   often, within 15 yards; the pulls and the kills where it strikes elsewhere are left out, and the page says on
   how many the map is drawn.
8. **A peer more than 20 yards beyond the way and the bosses is counted and not drawn.** Drawn, they stretched some
   maps of Stage Two over 200 yards, and left nothing to see of the way.
9. **A leap is drawn around its own second**, from two seconds before to two after, on the pulls that have it: it
   does not come at the same second of the window on every pull, and the middle of leaps that do not come together
   shows none. A run is drawn from the second before it.

## 3. The block

« Où tu cours plus que tes pairs » becomes « Où tu bouges plus que tes pairs »: the runs' table as it was, a second
table for the leaps and throws, « 23 sur 23 » beside « 3 sur 33 », and a map for each moment of both. Each moment
says under its clock what is cast and whom the raider fights before and after. On a map a leap is dashed, a ring
marks the start and a dot the end.

« Une consigne, ou une habitude ? » stays under both: a raider may stay in a sweep on purpose, to be thrown where
they want to go.

## 4. What it does not do

- It does not say that a hit threw the raider. It says that it touched them at that moment.
- It draws no room, and no place of a boss that strikes nobody in melee.
- It gives a moment no verdict and no key, as before.

## 5. What the real pages show

Every page of our five nights, a hundred, written on the copy by `main` and by this branch:

- Every measures file is the same to the byte, and so is every page outside the block and the method. No page names
  another raider.
- The twenty Coiled Altar pages have no kill to be set beside, and three of Ula'tek's too few peers. Of the 77
  others, 16 have no moment of either kind.
- 93 runs, 80 of them in Stage One: 63 name a spell cast then, 51 whom the raider fights before and after, 17 one of
  the two, and 25 neither, 19 of them healers', of whom it is never said.
- 26 leaps or throws, 22 with a spell cast then, 7 with a hit that touches the raider. The other 19 are therefore
  most likely their own.
- 118 maps: 79 with both bosses, 27 with one, 12 with none. 21 are drawn on all of the raider's pulls,
  and the least is drawn on 29 % of them.

On the raid leader's own page the 58 yards « run » at 1:45 are a throw at 1:47, on 23 pulls of 23 beside 3 peers of
33, by Mephitic Thrash, from the tail to beyond the boss. A run of their own appears at 1:05, from the Rawlings to
the tail: 40 yards, beside 20.
