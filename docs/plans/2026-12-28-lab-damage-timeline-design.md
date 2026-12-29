# The raid lab's damage timeline: are the cooldowns pressed when the damage lands?

**Status:** approved by the repository owner on 2026-12-28. The form was
settled together over three rounds of a preview on the real night of 23 December, then this text,
§12's three choices as they are written there. Built: pull request #165. §14 says what its
plan settled and what our nights gave.

**Extends:** `docs/plans/2026-12-24-lab-death-cards-design.md`, called *the death cards design*
below: the night page gets a third view beside its two.

**Amends:** the death cards design's §3 and §7 (three views, and what the script may
do); `docs/plans/2026-12-26-common-death-card-design.md` §6.6 (the weight of a night page); the
row « The page's script » of the lab's table in CLAUDE.md (§9).

## 1. The question

The night page says which moments the kills answer with a raid cooldown (« Cooldowns de raid »),
who had a defensive up at a peak (« Prêts au pic ? »), and what happened in the ten seconds before
a death. Each reads one kind of moment. None shows the fight as it runs: what the raid takes, second
by second, what it comes from, and what was pressed in front of it.

On 2026-12-28 the owner asked for that: one timeline of the raid's damage and its sources, with the
cooldowns on it, filtered by player and by source, « afin de pouvoir mieux identifier quand les CD
sont utilisés et si c'est au bon moment ».

## 2. Decisions taken with the owner, 2026-12-28

On the preview, in the order they were given:

- **Filled areas, not bars.** Thin bars with gaps between them were hard to read.
- **Deaths are on the timeline**, and a click on one opens its card.
- **Colours are chosen for the dark theme**, where the first ones were hard to read.
- **One can zoom on a moment.**
- **Every spell has its tooltip.**
- **A button that was not pressed says so.** The preview greyed its row, and the owner had to ask what the
  grey meant.
- **It is the third tab of the night page**, not a page of its own. A heavier page is accepted.

## 3. What the preview showed

It is throwaway code under `out/atelier/`, which git ignores. It settled five things.

**One second is the step.** A first draft in steps of five seconds put Spectral Coils (0:43) and
Mephitic Thrash (0:48) in one peak, and led to a wrong sentence: that two healing cooldowns of ours
came after the peak, when they answer the second blow. A smoothed curve would do the same. The
areas are therefore steps of one second, drawn as they are.

**The rules hold on other nights.** The blows (§5.2) were read on our ten night pages, at three
bosses. The whole timeline was drawn on four of them. Its list of the boss's spells was written by hand
for Ula'tek, so the rule that replaces it (§5.4) was read apart, on four pages too:

| Night | Boss | Pulls | Night page today | With the timeline |
| --- | --- | --- | --- | --- |
| 23 December | Ula'tek | 30 | 5.6 MB | 20.3 MB |
| 10 December | Ula'tek | 35 | 6.8 MB | 17.9 MB |
| 7 December | Coiled Altar | 25 | 3.4 MB | 16.8 MB |
| 10 December | encounter 3379 | 5 | 1.2 MB | 4.5 MB |

The preview's generator takes 2 to 13 s a night. The page of 23 December loads in 1.3 s in the app's
browser, and its tab opens in 46 ms.

**Two things broke on those nights**, and are rules here: the two bosses with no reference kill
stopped the generator (§5), and a death ranked by its time led to another's card where two fell at
the same instant (§6.3).

**The figures are the log's.** Six values of the curve, over five scopes, match a separate query.
Every press of five raid cooldowns over the night matches the log: 189 presses, none missing and
none added. The 120 deaths each lead to their own card.

**The script needs to measure nothing.** The first zoom read the pointer's place on the page, which
`tests/lab/page_rules.py` forbids. The second asks the strip under the pointer which second it is,
and works the same (§7).

## 4. What is drawn

From top to bottom, on one time axis:

1. **The choices** (§7), which stay in sight under the tabs.
2. **« Gros coups »**: the name of each blow (§5.2), above the second it strikes.
3. **« Morts »**, in a pull: each counted death by its player's name, with a red line across every
   row below.
4. **The damage**: areas of one second, stacked by source.
5. **« Morts des N pulls »**, over the night: one dot a death, stacked where several fall within two
   seconds, hollow where it is the death that loses the pull. Under it, where each pull was lost.
6. **« Sorts du boss »**, off until asked for (§5.4).
7. **Raid cooldowns a pull**, over the night: ours, then the kills', by steps of three seconds.
8. **The defensives of the player chosen**, where one is.
9. **The raid cooldowns**, one row per player and button, those that reduce damage first.

**Two kinds of view.** « Toute la soirée » is the mean of our pulls still going at that second, drawn
while at least three are. A pull is that pull alone, up to its loss; beyond, the axis is hatched.
Pulls carry the number the page already gives them, which is not the log's: the log's skips some.

**The axis** runs from the pull to the loss of our longest pull. A kill is read no further.

## 5. Its rules

**The scope is the lab's own**: the pulls the page counts, cut where each was lost, and the kills
near us (`kills_near`). With no kill to read, our side stands alone: no line of the kills, no row of
theirs, and the page says why.

### 5.1 The damage

> **Amended 2026-12-29** by `docs/plans/2026-12-29-lab-cheat-deaths-design.md` §4: the source that deals the most counted deaths has a colour too,
> in the place of the sixth where it is not among the six heaviest.

What a player lost and what a shield took of it, `amount + absorbed`, for a second. It is what the
raid had to heal or absorb after every reduction, not what the boss sent.

It is summed over who is chosen: the raid without its tanks, which is what the page opens on, the
whole raid, one role, or one player. The tanks are left out at first because the boss's strikes on
them hide what hits everyone.

**The sources.** Seven have a colour, and every other is « Autres ». One is the raid's constant damage:
the heaviest of the seven sources that take most from the raid without its tanks and hit at nearly
every second. It is looked for among those seven alone, since a source of about 1 % that ticks all
fight is not what has to recede: without that limit, three of our ten nights would mute a source of
0.3 to 1.6 %. Its colour is muted (§6.2) and unused where there is none. The six others are those
that take most from the raid without its tanks over the night. The tanks have six of their own, by
weight, since almost all of theirs would otherwise be « Autres ». The raid's constant damage keeps
its muted colour in their view too, first. A source constant on the tanks alone, such as their
melee, is not muted: it is what one looks at there. A source both lists hold keeps its colour. A
colour never changes with what is chosen. A menu gives every source worth at least 0.2 % of the
night's damage and every source that has a colour, and two families, area hits and targeted ones,
by which of the two makes more than half of a source.

**The line of the kills**, off until asked for: their mean over the kills still going, while at least
three are. For one player, it is the mean of a player of their role in those kills, and says so; a
player whose role the log does not give has no line.

**The mean of one player** is over the pulls they were in. A night of fewer than three pulls has no
mean: its view says so, and each pull has its own.

### 5.2 A blow

A second is a blow where the raid without its tanks takes at least 2.5 times what it takes in the
median second. It is read on the kills near us, or on our own pulls where there is none: a second
that is heavy for us alone is a mistake of ours, not a moment of the fight. Blows at most 4 s apart
are one group, named after the source that takes most from us over its seconds. A group is marked
only where at least three of our pulls are still going.

**2.5 is a choice.** Read on our own pulls, it gives 7 to 41 seconds a night on the ten pages, in
groups a raider would name: Spectral Coils, Mephitic Thrash, Rage of the Shackled every four seconds,
Blight Vein; Venom Rupture and Spirit Erasure on Coiled Altar.

**It is not a peak**, and the page never calls it one. « Prêts au pic ? » asks for one ability that
strikes half the raid at once for three quarters of a life before any reduction, and keeps Blight
Vein alone on 23 December. A blow is a second where the raid as a whole takes much more than usual.
Most blows are no peak.

### 5.3 The cooldowns

> **Amended 2026-12-29** by `docs/plans/2026-12-29-lab-cheat-deaths-design.md` §5.4: every cheat death a player can take has a row among
> their defensives, triggered or not.

**The presses are read by the lab's own readers**: a raid cooldown by `cooldown_rows.py`, which knows
who holds what and counts a channelled cast once, and a player's defensive as the death cards read it. A
count by ability id alone gave too many raid cooldowns.

**A press** is drawn in a pull as two bars: how long its effect was seen, then its recharge at the
base cooldown, which the tooltip says does not know the talents. Over the night it is one mark.

**The effect** is the band or the aura of the same name, from the same player where the log names
one, that starts with the press. The log uses another id for the effect than for the press on
Rallying Cry, Anti-Magic Zone and Spirit Link Totem, and the same name on all three. Where the log
gives no effect, the bar is a mark and the tooltip says so: 77 of the 1,771 presses drawn on 23 December,
mostly heals that leave no aura, such as Impending Victory. A pull fetched before the lab asked for the
buffs has no band (`upkeep_pulls`), and its presses are all marks.

**An effect already on as the pull starts** counts as pressed at 0:00 for a player's own defensive
alone. A raid cooldown is counted only where the log holds its press: Ascendance has a short effect
that comes without one, and would be read as pressed before pulls where nobody pressed it. A press
logged while the effect held since before the pull still runs is that same press, and none is added
at 0:00: the rule of the raider's page (`cycle.with_presses_before`). A death card reads the presses
of its pull alone, so it can say « Pas touché du pull » of a defensive the timeline shows as pressed
before it, and the method says so.

**A button not pressed in the pull shown** says « pas posé sur ce pull » on its row. It says no more:
whether it was ready is the death card's to say, at the moment of a death. A player who was not in the
pull, or not in the specialisation that holds the button, is said so instead, since « pas posé » would
read as a reproach. An effect up before the pull has no length, only its end.

### 5.4 The boss's spells

The spells an enemy starts to cast, those with a cast time, that at least three of our pulls saw.
Starts of one name within 6 s are one mark. Over the night, a mark is the median time of its turn,
and its panel says « en médiane ».

The preview held a list of eleven names written by hand for Ula'tek. This rule finds the eleven, and
five or six more; on Coiled Altar and encounter 3379, where no list was written, it finds eleven and
five. No list is kept in a boss's file.

## 6. Reading it

### 6.1 Tooltips

A panel for each source, blow, spell, death, press and button, and for each second of the curve save
for a role or a player in one pull, drawn by the common engine (`tips.js`).

- **A second**: our figure, the kills', the sources that make most of it, and over the night how many
  pulls are still going, with them for one player.
- **A source, a blow, a spell**: the sentence of the boss's `[glossary]`, where it has one.
- **A button**: its sentence, whether it reduces damage or heals, how long its effect was seen, its
  base cooldown, and in how many of the pulls where its player's specialisation holds it, not of
  the night's, it was pressed.

**Sentences are missing.** Of our eleven raid cooldowns, two have one: Anti-Magic Zone and Divine
Hymn. Of the sources drawn at Ula'tek, thirteen have none. The build writes them where a source on
the current retail game says what the spell does, under the rules of `.claude/rules/lab.md`, and the
owner reviews them. Those on the boss's spells wait for that before they are on a page: their file
states one day of review for all. A name without a sentence keeps the rest of its panel.

### 6.2 Colours

The seven colours of the sources were run through the palette check on both themes. They stay apart
for colour-blind readers and stand out on the page's ground. Two departures are meant: they are
brighter in the dark theme than the check's usual band, at the owner's request, and the raid's
constant damage, the source on at nearly every second, is muted so that the blows stand out.

A source is named in the legend and in every panel, so no reading rests on a colour alone.

### 6.3 From a death to its card, and back

> **Amended 2026-12-29** by `docs/plans/2026-12-29-lab-cheat-deaths-design.md` §2: a card leads to its death on the timeline as well.

A death's name and its dot are links to its card, `#mort-<pull>-<rank>`. The key is the card's own:
the timeline takes the deaths from the view the cards are built from, and ranks nothing itself. A
player who falls after the wipe is called has no card, and no mark either.

The card's « Revenir à la soirée » reads « Revenir à la frise » where one came from there. Both links
are written, and the script shows one. The timeline is found as it was left, zoom and choices kept,
with the death one came from outlined: what a link of the night does today.

A night where nobody died before a loss has no « Les morts » and, today, no bar. It keeps the bar now,
with its two other views.

## 7. Choosing and zooming

- **Three lists**: the night or a pull; the raid, a role or a player; a source. A colour of the legend
  chooses its source too.
- **Two boxes**, both off at first: the line of the kills, and the boss's spells.
- **Zoom**: a button for the whole fight, one for each group of blows, one for each phase after the
  first that three of our pulls reached; two arrows; or a drag on the curve from one second to
  another. The time marks get finer with it.
- **« Tout remettre »** goes back to what the page opens on.

**How the zoom works.** Every row holds its marks in one band. The zoom sets two numbers on the
section, how wide the band is and how far it slides, and the style sheet does the rest. Nothing is
drawn again, and no figure changes.

**How the drag works.** The curve already has one strip a second, which carries the panel of that
second. Each also carries its number, and in every pane one layer of bare strips lies under every
curve, for the seconds that have no panel. A drag reads the number of the strip it starts on and of
the one it ends on. The script asks the browser for no position.

**A choice is not kept** when the page is closed, and the address does not hold it.

## 8. Where the code goes

| File, under `src/wowperf/lab/` | Holds |
| --- | --- |
| `timeline.py` | the rules of §5, pure: the series by scope and source, the blows, the turns of a spell |
| `timeline_rows.py` | the queries, and the presses through `cooldown_rows.py` |
| `timeline_draw.py` | the shapes, pure: an area, a line, the scale, and the names that must not overlap |
| `timeline_view.py` | the frozen shapes the template reads |
| `timeline_model.py` | what fills them: every position, every text, every panel |
| `pages/timeline.html.j2`, `timeline.css`, `timeline.js` | the section, its style, its choices and its zoom |
| `pages/views.js` | which of the views is shown |

`deaths.js` reads the address and says which view to show, the third included: a second script
listening to the same address would undo the first. A night with a timeline and no death has no
`deaths.js`, so the showing itself is in `views.js`, which both scripts use. `night.py` builds the view as it builds
the others. Nothing is stored, so the schema's version does not move and no night is loaded again.

The names of the preview's classes met nine of the page's own. The section's own names start with
`fr-`.

## 9. The page's rules it amends

- **The script** also shows one view of three, in the timeline one pull, one scope and one source of
  those drawn with the legend that fits, and when asked the kills' line and the boss's spells, and
  widens and slides its band by two numbers it works out from the seconds chosen. That is arithmetic on what is
  shown, never on a figure of the log. It still measures nothing, writes no text, reads no storage
  and fetches nothing.
- **What starts hidden.** Today a lab page hides nothing before its script runs but the tooltips. The
  timeline holds 31 views of some 25 scopes on 23 December: without the script they would all
  be on screen at once. One pull, one scope and one source of those drawn with the legend that
  fits, and the kills' line and the boss's spells until asked, and on a card the way back to it, alone
  start hidden: all but what the page opens on, so that a page without a script still shows the
  night's timeline.
- **Its weight.** The common death card design stops a plan where a night page passes 6 MB and asks
  the owner, who was asked and accepts it (§2). The heaviest of our ten nights, that of 23 December, is
  21.5 MB. No test may read a real night, so one holds what the timeline adds to a night made by
  hand, under a budget of 276,000 bytes set just above it.

## 10. Tests

Beside the ones each file of §8 gets by the project's method:

- the sum of the sources is the curve, at every second and in every scope;
- the scopes add up: the tanks and the raid without them make the raid;
- two deaths at one instant lead each to its own card, and every link of the page to a card it holds;
- a boss with no reference kill has its timeline, and says why the kills are not there;
- a pull shorter than three seconds, a player never hit and a pull with no death are drawn;
- a press with no effect in the log, and a button not pressed, say so;
- the effect is found where its id is not the press's;
- `page_rules.py` holds the page as it is written today, but for what §9 names.

**On real nights**, before it is called done: every night of the store rendered, and for each how many
blows, deaths, presses, presses without an effect and buttons not pressed it draws. A state that never
occurs is a defect. Then the look in a browser, in both themes, with a real pointer: the click on a
death and the drag share the same surface.

## 11. What it does not say

- **That a cooldown was pressed too early or too late.** It shows both, and the raid leader reads
  them. What the kills answer with a raid cooldown is « Cooldowns de raid »'s to say.
- **What the damage would have been without the cooldown.** The curve is what was taken with it.
- **That a button was ready.** The recharge drawn is the base one: a talent can bring it back sooner.
- **Healing.** The lab stores what is healed only before a death, so the timeline has no curve of it.
- **The kind of damage**, magic or physical. The owner asked to filter by type; the lab stores no
  school of a hit. The filter is by source, and by area or targeted. The school would need a field
  checked against the live schema and every night fetched again, which spends quota: not here.
- **A verdict from one night to the next.**

## 12. Three choices put to the owner

Each was approved as written here, on 2026-12-28.

1. **A night being followed has no timeline.** `lab follow` writes the page again after each pull, and
   the page reads itself again in the browser once nobody has touched it for 15 seconds. That would be
   20 MB each time, with the choices and the zoom lost. The tab comes with the last writing, when the night is over, as the verdicts do. The other choice
   is a timeline of the last pull alone.
2. **The sentences of the spells** (§6.1) are written during the build and wait for the owner's review. The
   page says so meanwhile, as it does for the other spells.
3. **Sharing the page.** The pages are shared as files. At 20 MB, some places may refuse it; packed
   with gzip, the one of 23 December is 3.1 MB. Nothing is planned for it: if it gets in the way, an
   option of the command that leaves the timeline out is a small addition.

## 13. Not in scope

- The boss page, the raider's page and the core's reports.
- A link from a card, a peak or a moment to the same second of the timeline. It is the natural next
  step once the tab is used.
- Choices kept in the page's address.
- Two nights side by side.
- A phone: scrolling is enough there for now, by the owner's word of 2026-12-25.

## 14. What its plan settled

Its plan, `lab-damage-timeline`, was built whole in a throwaway copy before it was written, then
built from its own blocks in the repository, each task reviewed and then the whole.

**Where the design was silent or wrong.** The sections above were corrected with the plan and the
build; this is what changed and why.

1. **The muted colour is a role, not a rank** (§5.1): it goes to the heaviest of the raid's seven
   first sources that hits in at least 80 % of the seconds, and to none where there is none. The tanks
   have no muted source of their own: melee is what one looks at there.
2. **Blows are joined at 4 s too** (§5.2): Rage of the Shackled strikes every four seconds.
3. **A player's mean is over the pulls they were in, and three pulls make a mean** (§5.1). A player
   whose role the log does not give has no line of the kills.
4. **Not every second has a panel, and every pane has bare strips** (§6.1, §7). The panels of each
   role and player in each pull would double the page. Over the night the drag was dead past our
   third longest pull until the strips were there too.
5. **What shows a view is in `views.js`** (§8), since a night without a death has no `deaths.js`; the
   frozen shapes and the geometry have a module each.
6. **With no kill, a sentence above the curve says so** (§5), and that the blows are read on our pulls.
7. **No test reads a real night's weight** (§9): it holds what the timeline adds to a night made by
   hand, and the real ones are below.
8. **An empty row says why** (§5.3), and « Posé dans X pulls » is over those where the player's
   specialisation holds the button (§6.1). « Pas posé » would have blamed a player who was not there.
9. **A raid cooldown is never read as pressed before the pull** (§5.3). The first build said so 32
   times on our ten nights, always of Ascendance, where « Cooldowns de raid » counted none.
10. **A boss that comes back to a phase has a button of the zoom for each time.**

**Choices the design does not make.**

- A hit or a press dated before its pull is left out of the curve and of the counts by step.
- A blow less than 15 s from another shares its button of the zoom, which reads « et suite ».
- Every pull shares the height of a group's curve, so that two pulls compare. A player's has its own.
- An effect is looked for from 0.3 s before the press to 1.5 s after it.
- The kills' two families, area and targeted, are sorted by our own sources: what we never took
  counts as targeted, 0.09 % of their damage at most.
- The keyboard reaches every control, colour, death and button, not the panels of a second, a press,
  a blow or a spell of the boss.

**The sentences.** The owner read the thirteen on Ula'tek's spells and the nine on the raid's
cooldowns on 2026-12-28, and kept them as written. Refraction, Poisonous Bite, Submerge, Hatching
Doom, Darkness and Aura Mastery have none: no source on the current game was found or looked up.

**What our ten nights gave**, at three bosses, written from a copy of the database:

| What | Count |
| --- | --- |
| Pulls, and the counted deaths, each a mark that opens its own card | 238, 928 |
| Blows named | 59, from 2 to 8 a night |
| Presses of a raid cooldown, with an effect and without | 2,258 and 31 |
| Presses of a player's own defensive, with an effect, without, and from before the pull | 9,601, 576 and 352 |
| Rows of a pull: pressed, « Pas posé », « Pas dans ce pull », « Pas sa spécialisation » | 7,863, 6,673, 39 and 2 |
| Curves drawn, « Pas dans ce pull », « Aucun dégât subi » | 6,211, 18 and 1 |
| Nights with no kill near them, pulls without a counted death | 3, 3 |
| The heaviest page, that of 23 December | 21.5 MB |

**What no real night reached**, and tests alone hold: a night of fewer than three pulls, a night
without a death, a player whose role the log does not give, a button held in one pull only, a phase
the fight comes back to, and a press made while an effect up since before the pull still runs.
