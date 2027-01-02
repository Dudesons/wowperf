# The lab's verdicts: judge what was asked, and say what trends

**Status:** proposed, 2026-12-27. The repository owner took its three directions in conversation
that day, on the measurements of §2: keep the rule, judge fewer measures, add a trend. He has not
read this document yet, and nothing here is built. §9 holds the one choice left to him.

**Answers:** issue #91, "Lab verdicts: three in four are unclear".

**Amends:** `docs/plans/2026-12-22-lab-any-boss-design.md` §7 (the verdict) and §8, item 5 (« Ce
qui bouge »). The build adds the inline notes there, and corrects the lab section of `CLAUDE.md`.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout: the page is
in French, a figure comes from tested code, and no player is named in this repository.

## 1. The question

A night page opens on what moved. On the real nights, most of its measures read « pas net », and
the issue asked whether another way of comparing nights would say more: blocks of nights, a
direction over the nights, or the same rule with its silence explained. It ruled out a lower
threshold.

## 2. What was measured, 2026-12-27

On the lab's database, read-only, with throwaway scripts that call the lab's own functions. The
nights are our four Mythic Ula'tek nights of 16, 17, 21 and 23 December 2026 (25, 27, 30 and 30
pulls) beside 50 kills. "By luck" is the number of verdicts the rule gives when nothing changed:
one judged measure in ten at the 10 % threshold.

### 2.1 The rule speaks little more than luck does

The verdicts the three pages carry today, each night against the one before:

| Page | Judged | Clear | By luck |
| --- | --- | --- | --- |
| 17 December | 22 | 9 | 2.2 |
| 21 December | 21 | 5 | 2.1 |
| 23 December | 20 | 0 | 2.0 |
| All three | 63 | 14 | 6.3 |

Of twenty measures a night, two come out clear by luck alone. The page cannot tell those two from
a real change, and nothing on it says how many measures were tried.

### 2.2 A clear verdict does not last

The lost eggs of the second series read 39.4 %, 16.8 %, 38.6 % and 29.6 % over the four nights:
« mieux » on 17 December at 3 % and « moins bien » on 21 December at 4 %. The deaths to Blight Vein
in Stage Two read 21.1, 6.7, 17.9 and 10.9 per ten minutes: « mieux » at 1 %, then « moins bien »
at 7 %. The rule deals pulls as if a night were a bag of interchangeable pulls. Two nights differ
by more than their pulls do, in roster and in what was tried, so a clear verdict says that a night
was different. It does not say that the raid progressed.

### 2.3 No other comparison speaks more

On the measures of the base and of the eggs, 17 of which have a value on every night:

| Way of comparing | Judged | Clear | By luck |
| --- | --- | --- | --- |
| Today's rule, each night against the one before | 51 | 12 | 5.1 |
| Today's rule, 23 against 21 December alone | 17 | 0 | 1.7 |
| The latest night against every earlier night pooled | 19 | 2 | 1.9 |
| The two latest nights against the two before them | 19 | 2 | 1.9 |
| A slope over the four nights | 17 | 1 | 1.7 |

Blocks, pooled nights and a slope each give what luck gives. The rule is honest. The nights mostly
did not move by more than luck, and the page tries too many measures at once.

### 2.4 Asking first does

Judge only what was named before the night was looked at: three outcomes of a pull (the moment of
the loss, the pulls that reached a phase, the boss's life when a phase opens) and the measures the
validated note of the night before follows. On the same three pages:

| Page | Judged | Clear | What is clear |
| --- | --- | --- | --- |
| 17 December (no note before it) | 3 | 1 | the boss's life at Stage Two, better at 3 % |
| 21 December | 6 | 3 | the loss, worse at 3 %; pulls reaching Stage Two, worse at 5 %; Blight Vein deaths, followed, worse at 7 % |
| 23 December | 6 | 0 | nothing |
| All three | 15 | 4 | by luck: 1.5 |

Four clear of fifteen where luck gives 1.5, against fourteen of sixty-three where it gives 6.3.
The page of 21 December then says one thing: that night went worse, on the outcomes and on a point
the note followed. The page of 17 December loses the two gains of §2.2, which did not last.

### 2.5 One figure trends

The slope of §2.3 is clear on one measure: the boss's life when Stage Two opens, 67.2 %, 65.8 %,
64.9 % and 64.3 %, a slope that under 1 % of the deals reach. On the six measures judged on the
page of 23 December it is the only one that stands (luck gives 0.6), and on the page of 21
December, over three nights, likewise. No night-against-night verdict of that page shows it.

### 2.6 The raider's page already asks first

It judges six of its 162 figures on the one page written, by the rule of
`2026-12-25-lab-player-page-design.md` §5.5, and one is clear. Nothing changes there.

## 3. Decisions

- The rule of §7 of the any-boss design stays: the deals, the threshold, the seed.
- A night page judges only what was asked before the night (§4). Every other measure keeps its
  figures and has no verdict.
- A judged measure also says whether it trends over every night of the boss (§5).
- « Ce qui bouge » shows the judged measures. The others sit below it, folded (§6).

## 4. Which measures are judged

A measure is **asked** when one of these holds:

- it is an outcome of a pull: `pull.loss`, `phase.N.reached` or `life.N`;
- the validated note of the night before follows it, by its key; `night_measures.py` already
  receives those keys as `asked`, to keep an ability's measure however little it killed;
- it is a phase's measure of the plan of raid cooldowns the night was held to, `plan` or
  `plan.N`. A plan is what the raid leader asked for. A line's own measure, `plan.<name>`, is
  judged only where a note follows it. No real night has a validated plan yet, so this case is
  not in the counts of §2.4.

The rule lives in one function of `lab/measures.py`, `is_asked(key, followed)`, and `read_measure`
judges a measure only where it holds. A mechanic does not add outcomes of its own: its measures
are judged when a note follows them, as the eggs' were on 21 and 23 December.

`Reading` gains `is_judged`. A judged measure with no verdict is one a night has no value for, as
today. `pull.best` stays a record, never judged.

A page written while the night is followed has no verdict, as today, and no trend.

## 5. The trend

For a judged measure with a value on at least three nights, over every night of ours the lab
holds at that boss and difficulty, up to the page's own:

- The statistic is the least-squares slope of the nights' pooled figures over the nights' rank.
- Every pull that has a value is dealt to the nights at random, each night keeping as many as it
  had, `DEALS` times with the fixed seed. The slope stands where at most `CHANCE_PERCENT` of the
  deals reach one as steep.
- A slope that stands reads « progresse » or « recule », by the measure's good way, with how many
  nights it is read on. One that does not stand reads nothing: the cell is empty, and the method
  says that an empty cell is no proof of a flat line.

`trend(measure, nights)` sits beside `judge` in `lab/measures.py` and returns a `Judgement` or
None. `Reading` gains `trend` and `trend_nights`. The measures are then built over every night and
not the three shown; the spike did so for the base and the eggs without trouble, and the plan
measures what it costs for the peaks, the cooldown moments and the plan, which the spike left out.

The trend uses the same deals of pulls, so §2.2's caveat holds for it too: it treats the nights as
bags of pulls. It is kept because it answers the question no pair of nights does, whether the
raid moves over the weeks, and because on the real nights it found the one thing that did.

## 6. The page

In the opening, items 1 to 4 of the any-boss design §8 do not change. Item 5 becomes two:

5. **« Ce qui bouge »**: the judged measures only, a row each: this night and the two before it,
   the kills' value, the verdict, and the trend under « Sur N soirées ». The groups stay, « Ce qui
   marche maintenant », « Ce qui recule », « Pas net », « Sans verdict ». A sentence above says
   which measures are judged and why so few.
6. **« Les autres mesures »**: every other measure with the same figures and no verdict, in a
   native fold shut when the page opens, as a death card's list of events is. Its sentence says
   that they are not judged, and that judged all, about two a night would come out clear by luck.

On a first night nothing changes: one table, « Les mesures de la soirée », and no verdict.

A measure's tooltip says « non jugée » where it is not, and the chance behind the trend where one
stands. The method's paragraph on the verdict names the judged set, and says that of the measures
judged about one in ten can come out by luck alone, for the verdict and again for the trend.

The measures file gains `judged` on every measure, and `trend` with its `chance` and its `nights`
where there is one. `drafting-a-lab-note` says what an unjudged measure licenses: its figures can
be quoted, and nothing can be said of its direction.

## 7. Tests, and the count on real nights

- Unit: `is_asked` on each family of key; `trend` on a rising, a falling and a flat set of nights,
  under three nights, with a night that has no value, and twice in a row for the same answer.
- Page: the two tables, a judged measure in each group, the fold, the tooltips' words.
- The measures file and the note's rules on it.
- The lab's end-to-end test reads a real night as today.

The build is done when the three real pages are rewritten and their states counted against this
table, and any difference explained:

| Page | Judged | Clear | Trends that stand |
| --- | --- | --- | --- |
| 17 December | 3 | 1 better | none: two nights |
| 21 December | 6 | 3 worse | 1, « progresse » |
| 23 December | 6 | 0 | 1, « progresse » |

« recule » as a trend occurs on none of the three. The offline tests reach it and no real night
does, and the build says so in its outcome.

## 8. Not taken

- **A lower threshold.** Ruled out by the issue. At 10 % the rule already gives what luck gives.
- **Blocks of nights, pooled nights.** §2.3: neither speaks more.
- **Telling the direction without judging it.** Arrows on twenty measures would bring back the
  10 % rule that the any-boss design §3.3 measured as mostly luck.
- **A correction for the number of measures.** Judging twenty at a threshold divided by twenty
  leaves at most one clear verdict in sixty-three. Asking first gets the same honesty and says
  more.

## 9. One choice left to the owner

An unasked measure could still be judged at a threshold ten times stricter, 1 %, as a surprise
nobody asked about. On the three real pages that keeps one verdict of forty-eight, the Blight Vein
deaths of 17 December, where luck gives 0.5. It costs a second threshold and a second sentence in
the method. This design leaves it out. It is one constant and one group to add if he wants it.

## 10. Parts and spend

One pull request: the rule and the trend in `lab/measures.py` and `lab/night_measures.py`, the
opening in `lab/opening_model.py` and `lab/pages/opening.html.j2`, the measures file, the skill,
the two inline notes and `CLAUDE.md`. No schema change and no reload: every figure is read when a
page is written. No request to Warcraft Logs, except the lab's end-to-end test, which needs the
owner's word.
