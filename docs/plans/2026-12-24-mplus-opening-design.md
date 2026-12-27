# The Mythic+ pages open on what to work on, with the lab's widgets

**Status:** proposed on 2026-12-24, written for a hand-over, and confirmed as a whole by the
repository owner on 2026-12-25, after reading it. Built one slice at a time: the note and the
opening by pull requests #113, #114 and #116, the Players tab by #122, the character page by #127,
the death card by #133, #138 and #144, and the page base by #105 and #111. §12 lists what he
answered.

**Extends:** `docs/plans/2026-09-03-mplus-postmortem-design.md` (the run report),
`docs/plans/2026-09-05-mplus-inference-layer-design.md` (the narrative, which §6 replaces),
`docs/plans/2026-10-14-character-command-design.md` (the character page), and borrows from
`docs/plans/2026-12-22-lab-any-boss-design.md` §7 and §8 (measures, the note, the opening) and
`docs/plans/2026-12-23-lab-readability-design.md` (tables, badges, tooltips).

## 1. The question

The raid lab's night page opens on a headline, six key figures with the nights before beside them,
and « À travailler, dans l'ordre ». The Mythic+ pages do not. A run's page opens on prose that may
state no figure, then on cards; the character page is a list of cards of equal weight. The owner
reads the lab's pages as the more advanced ones, and asked what the Mythic+ side can take from them.

Two things, in this design: **the opening** (what to work on, in order, with its figures), and **the
widgets** that make a page readable at a glance (tiles, a table before its cards, a strip that sets
us inside the sample's range, a death's class). What needs a store of our own keys, such as a
verdict from one week to the next, is left to a later design (§9).

## 2. What was measured

On 2026-12-24, on the pages under `out/` and in the code at `1c79a753`:

- **A run's ranking leaves most of its findings out.** One +18 key of the owner's holds 41 findings;
  34 carry no `seconds_lost`. `rank_findings` (`domain/findings.py:118`) orders by seconds, so only
  the 7 others can be ranked, and « Biggest losses » lists at most five of those. Every comparison of
  the subject's own play with the top parses is among the 34.
- **The narrative cannot say how much.** `analyze --narrative` refuses any digit
  (`domain/report/narrative.py`), so the one place that says what to work on states no figure, and
  renders as three long paragraphs.
- **The character page lists, and repeats.** 22 cards on its Summary, each with the same paragraph
  of method. One fact is stated twice, by two rules: « You cast X less often than top parses on
  trash, in every one of 8 runs » under one heading and « Top parses cast X more often than you on
  trash, in 8 of 8 runs » under the next. Two rows carry one name, « Boiling Point was up more of the
  key » and « was up less », for two aura ids the page gives no way to tell apart.
- **The table exists, closed, under its cards.** The Players tab draws one card per judged ability,
  then the same figures as a table inside a closed `<details>` (`adapters/render/_players.html.j2:50`).
- **The figures a note would name are already numbers.** `TempoMeasures`
  (`domain/comparison/tempo.py:68`) holds the group's time, deaths, downtime and kick share beside
  the fast runs' medians. `PlayerMeasures` (`domain/comparison/measures.py:193`) holds each ability's
  rate, each aura's uptime, the sample's own values and a `Verdict`. Nothing has to be parsed back
  from a title.
- **The lab's note does what the narrative cannot.** `lab/notes.py` reads a headline, a summary and
  ordered points, each naming a measure. Prose names a figure in braces, `{pull.loss}`, the code
  writes the figure, and a digit typed by hand is refused. The guardrail is the same as the
  narrative's, and the sentence can still say how much.

## 3. Decisions

Taken by the owner on 2026-12-24:

- The Mythic+ pages get the lab's opening. The widgets are in scope with it.
- Analysis and design only, for now.
- **The opening's shape**, chosen the same day on a throwaway preview of three variants drawn from
  one real key and one real character page. Taken: the shape of §4. The tiles sit beside the
  headline, each with its range written under the median; the points are numbered cards, each
  closing on the figure that follows it and on the strip of §4.2. Not taken: a page with no tiles
  where one table holds every figure. The preview had no tooltips and no Deaths tab, so it settles
  neither. **It does not settle the look either.** Two of the variants had that shape, one in the
  core's look and one in the lab's, and an earlier state of this document read his choice between
  them as a choice of the core's look. He corrected it on 2026-12-25: he finds the lab's look the
  more modern of the two, and took it the same day (below).

Taken by the owner on 2026-12-25:

- **The Mythic+ pages take the lab's look, before the opening is added to them.** An opening in one
  look above tabs in the other would be two pages in one, so the whole page changes, and the common
  base of slice 5 comes before any template of slices 1 to 4 (§10, §12).
- **The look's target**, on a throwaway preview: one real run page, its content untouched, under a
  stylesheet written after the lab's, with the opening of §4.1 above it. He took it as what slice 5
  aims at. What the preview showed is under slice 5 (§10).

- **A note replaces the narrative** on `analyze` and `character`. One format, the lab's, and one
  implementation of its grammar. `--narrative` goes, `--note` comes.
- **A run's note is a draft until its reader validates it**, as a night's is (§6).

Taken while writing, and confirmed by the owner with the whole document on 2026-12-25:

- **Python is shared, markup is not, for now.** The note's grammar and the types it reads move to
  the core, where the lab imports them. The tiles and tables are written in the core's own
  templates, after the lab's. §7 says why, and what the look taken above changes to it.
- **No new judgement.** Every figure and every verdict on the new widgets is one the comparison
  already computes. The page orders nothing by itself: the note's author orders the points, and the
  code checks that each figure exists.
- **The pages stay in English, in these slices.** Every finding's title is written in English by the
  analyser that made it; French pages would mean translating the domain, which is a design of its
  own. The owner reopened the question on 2026-12-25, with the game's own names, which are English
  even on the lab's French pages. It is not designed here: §12, and issue #99.
- **The core's tooltips keep working without the script.** The lab's tooltip engine is the better one
  to read with, and it needs a rule of this repository amended. The owner asked to see a common base
  on a preview, and leans to a third engine that needs no script: §12.
  *Amended on 2026-12-25 by `2026-12-25-common-page-base-design.md` §6: measured on real pages,
  that third engine takes half a second a hover and more, and the owner took the lab's engine for
  both stacks in its place. The core's tooltips therefore need the script, as the lab's do.*

## 4. What the reader sees

### 4.1 A run's Summary tab

```
Ruby Life Pools +18 · timed in 25:24 · affixes          ┌──────────┬──────────┐
                                                        │ 25:24    │ 2        │
The time was lost inside the pulls,                     │ key time │ deaths   │
not on the route                          (headline)    │ fast: …  │ fast: …  │
                                                        ├──────────┼──────────┤
The key took 25:24, against 21:25 for the fast runs.    │ 0:57     │ … %      │
(summary: prose, each figure written by the code)       │ between  │ casts    │
                                                        │ packs    │ kicked   │
                                                        └──────────┴──────────┘
Work on, in order
 1  Cast Marrowrend more often on bosses
    why, in prose, its figures written by the code
    Marrowrend, casts a minute on bosses [derived]  1.4 · top parses 2.6 · range 1.9 to 3.7
 2  …

Where the time went        (as today)
Biggest losses             (as today)
Aligned timeline           (as today)
```

- **The tiles** are the four figures `TempoMeasures` holds, each with its badge, the fast runs'
  median under it and their range under that. They are on the page with or without a note.
- **The headline, the summary and the points** come from the note. Without one the page opens on the
  dungeon's name and the tiles, as a lab page without a note opens on its boss. A page invents no
  priority.
- **A point** shows its title, why, and the figure that follows it: ours, the sample's median, the
  sample's range, the comparison's own verdict word where it made one, and the strip of §4.2 beside
  them. A figure with no reference, a cost, shows alone and says so. Where the figure belongs to a
  finding, the point links to that finding's place on the page, as a « Biggest losses » line does.
- A draft note is marked as a draft, as `lab/pages/night.html.j2:31` marks one.

### 4.2 The Players tab

Each comparison table is open and comes **before** what remains of the cards. A row the comparison
judged is the finding: it carries the finding's id as its anchor, a mark, and the verdict's word.
The paragraph of method every card repeated is the table's caption, once. What a card's evidence
lines said goes to the row's tooltip, which `domain/report/finding_tooltip.py` already builds from
`Finding.facts`.

Each row with figures also draws a **range strip**: a band from the sample's lowest value to its
highest, a tick at its median, a dot at ours. It answers at a glance what three columns of numbers
answer slowly: are we inside what the references do, or outside it. Every coordinate is computed in
Python, as `test_the_script_resolves_a_marker_by_id_suffix_and_computes_no_position` requires of the
page.

The cards that are not rows of a table stay cards: talents, gear, stats, potions, damage taken.

### 4.3 The character page

- **The opening**, as on a run: tiles (runs read, runs timed, dungeons left out), then the note.
- **One table per family, run by run**, in place of the 22 cards: casts on bosses, casts on trash,
  buffs, debuffs. A row is one ability; a column is one run, named by its dungeon and level; a cell
  is ours against that run's median, marked where that run's own analysis judged it. The last columns
  say what the two rules of today say: on the same side in how many runs, judged in how many, and the
  median gap. A direction and a repeated judgement about one ability over one stretch are **one
  row**.
- Two rows that share a name each state their ability id beside it.
- The group's ledger, the runs and the provenance stay as they are.

### 4.4 The Deaths tab: one death card for both stacks

On 2026-12-25 the owner asked whether a death should be one card on a run page and on a lab night
page, each stack taking what the other does better. Two throwaway pages drew it on real deaths: the
two of a run page, and the hundred counted deaths of one of our Mythic nights. He took that card as
the target and asked for two changes, both below: the curve as a solid line on both pages, and a
hit's own figures inside the lab's spell tooltip. The same day he took « What hit » for the run
pages too, one row per run of heals for both pages, and the other healers for the lab's card.
What is still open is how a hit's figures reach the lab's tooltip: §12, 11.

The two cards already share their judgement. The lab reads the state of a defensive from the
core's `availability_at` and the kind of a death from the core's `death_kinds` (`lab/judge.py`),
and splits a burst by its speed on the core's own thresholds (`lab/death_classes.py`,
`lab/views.py`). What differs is the rows each one reads and the drawing.

**The card, top to bottom.**

| Part | Comes from | On a run page | On a lab night page |
| --- | --- | --- | --- |
| Header: when, the death's class in its colour, « N hits in X s », the player, the killing ability | the lab | gains the class and the speed | as it is |
| One sentence: the first life the log states and when, what the killing blow took, the life taken in the run-up with shields, the healing and the shields received | the lab | new | as it is |
| The life curve, pinned while the events scroll | the core, with the lab's marks | gains the marks, the hover and the click | rebuilt between the readings; gains the pin, the hover and the click |
| What hit, one row per ability: hits, the largest, life taken in the run-up, of which at the end | the lab | new | as it is |
| Event by event: hits, heals, shields and presses, each with the life after it | the core | gains a hit's share of a life | gains heals, shields, presses and the life after each |
| Their defensives, and what the others could give | one judgement already; the lab's drawing | chips grouped by state, the detail kept (« at most N s left ») | as it is |
| The other healers at this death | the core | as it is | new, stored at load: §12, 12 |
| How the player came back | the core | as it is | new |

**The curve.** A dot is a life the log states, and keeps its `measured` badge. The line between two
dots is arithmetic, each hit taken off and each heal added, and is `derived`. It is a solid line on
both pages: the owner's choice of 2026-12-25, in place of the core's dashes. The dots are then what
tells stated from computed, and the legend says so. From the lab it takes an icon on a hit that
took a fair part of a life (`MARKED_PERCENT`, `lab/cards.py`) and the shaded zone of the last hits.
From the core it keeps the window an own defensive's aura covered, drawn as a bar under the curve.
The curve stays pinned under the tabs from the first row of the events to the last: a first cut of
the preview lost that, and the owner noticed it at once.

**Hovering and clicking the curve.** A moment of the curve that holds an event shows a panel: how
long before the death, the life after it, each hit with what it struck for, what was mitigated,
absorbed and taken from health, the healing and the shields of that moment, the presses. A click
goes to that moment's rows in the list, opened if it was folded, and marks them. The other way
stays the core's: a row lights its moment on the curve, and a press lights its window.

**The events.** Columns: before the death, the event, the share of a life, a short detail, the
life after. A hit's tooltip states the blow: struck for, mitigated, absorbed, to health, overkill,
area, periodic. On a lab page those lines sit in the spell's own tooltip, under its name and above
the sentence on what the spell does: the owner asked for both in one panel. A run of heals and
shields between two hits or presses is one row on both pages, naming its three largest heals; a
run of one stays that heal's own row. A heal that healed nothing is not listed and is counted in a
line under the list.

**The other healers, on a lab card.** A table across the card's width, under « What hit » and the
two blocks of defensives and above the events: one row per other healer. Its columns are the
healer with their specialisation, alive or dead at the death, the casts of the run-up, those aimed
at the dying player with how long before the death the last one was, where the others were aimed,
and the healer's group healing cooldowns. A cooldown read ready or pressed is a chip of its own; one
within its base cooldown, one whose holder was dead and one not judged are counted in a line, as
« Le reste » counts them beside it. The owner took both on 2026-12-25, on the preview: the table
rather than lines in the right-hand column, and those two states rather than every cooldown. On
that night 547 of the 606 cooldowns read were neither ready nor pressed. A note under the table
says what the block does not: a cast is counted where it was aimed and not by whom it healed, and
« ready » says neither that the healer was within reach nor that the cooldown would have saved the
player. The casts keep the core's `measured` badge and the cooldowns its `derived`. The core's own
card lists each cooldown today; whether it counts the rest too was not asked.

**What stays one stack's own.** The lab keeps the sentence on what a spell does, a defensive's
measured reduction, « Le reste », the two views, the filters and the walk from one death to the
next. The core keeps the death-cost findings under its cards, and its aligned timeline marks each
death at its moment, in its class's colour, linked to its card.

**What the previews measured.**

- For our nights the lab's database already holds what the card adds: each hit with its raw
  amount, what was mitigated, absorbed and overkilled, each heal and each shield that landed on the
  dying player in the run-up, the presses and the auras. The preview fetched nothing.
- On that night a death holds 107 events in its ten seconds at the median, from 59 to 227: 2,719
  hits, 7,578 heals of which 952 healed nothing, 786 shields, a dozen presses. The healing stream
  holds 216 rows more, a buff or a debuff removed, which the card does not list. A list of one row
  per event is not read. One row per run of heals between two hits or presses took one card from
  97 rows to 47.
- On the run page a death holds 40 and 56 events, 19 and 15 of them heals of nothing. One row per
  run of heals takes what is left from 21 rows to 16 and from 41 to 26.
- 2,237 of the 2,719 hits state the player's life, and every one of the hundred cards had a curve.
  25 deaths had an own defensive's aura in the run-up, 16 players were brought back.
- The run page titles its first death by the ability of the last blow, which took almost nothing.
  What hit shows that one earlier blow took about half a life, by the preview's own sum. That is
  the reading the core's card does not give today.
- On that same card the core's curve stands well above nothing after the killing blow. Not looked
  into: §14.

**How it is built.** Python builds every row, panel and figure; the previews did their sums in the
browser, on rounded figures, and prove a drawing, not a number. The hover panels are on the page
from the start, one per moment, shown by CSS. The click is a link to the row. Opening a folded list
and marking rows is showing and highlighting, which both page scripts may do; neither writes text.
The rules on what hit and on a burst's speed are the lab's today, the first in Python
(`lab/cards.py`), the second an SQL view (`lab/views.py`). The core has neither. This design
recommends one function of each in the core's domain, which the lab calls as it calls
`availability_at`; the lab's speed being SQL today, the slice's own design says whether that view
goes or stays beside it. The lab's method note says that nothing is computed between two readings;
it is rewritten, and its curve's badge becomes `dérivé` with `mesuré` dots.

## 5. Figures: what a note may name

A **figure** is one named value of a run: its key, its label, ours, the sample's median, the sample's
range, the sample's size, its badge, the comparison's verdict where there is one, and the finding it
belongs to where there is one. Every value is a string the builder formatted, as `ComparisonRow`'s
are. A new pure module under `domain/report/` builds a run's figures from what the analysis already
holds:

| Key | Ours and the median, from |
| --- | --- |
| `key.time`, `key.deaths`, `key.downtime`, `key.kicks` | `TempoMeasures`, against the fast runs |
| `cost.<finding id>` | that finding's `seconds_lost`, for each finding that has one; no median |
| `cast.boss.<ability id>`, `cast.trash.<ability id>` | the subject's `AbilityRate`, against the top parses |
| `buff.<ability id>`, `debuff.<ability id>` | the subject's `AuraRow.uptime` and `DebuffRow.uptime` |

- The player figures are the **subject's**: the first player named, or the report's owner
  (`cli.py:558`). `--all-players` widens who is compared and leaves the subject alone, so it adds no
  figure.
- A key holds an ability's id, never a rank or a player's slug, so that the same key names the same
  thing in another run. The later store of our own keys (§9) follows figures by these keys.
- Where `tempo_measures` returns None, below the sample's floor or with `--no-compare`, `key.time`
  and `key.deaths` keep ours, read as the page's header reads them, and have no median;
  `key.downtime` and `key.kicks` are absent. One function computes each figure, whichever path it
  comes by.
- The findings file gains `"figures"`, the list written out. A session drafting a note reads its keys
  there, as it reads the lab's `<code>-<encounter>.measures.json`; it never reads the page.

The character page has figures too, one per row of §4.3's tables under the same key: its value is
the count of runs, « 8 of 8 runs », and its `gap` is the median gap.

## 6. The note

The file is the lab's, unchanged (`lab/notes.py`): `status`, `headline`, `summary`, and `[[work]]`
points of `title`, `why` and `measure`.

```toml
status = "draft"
headline = "The time was lost inside the pulls, not on the route"
summary = "The key took {key.time}, against {key.time:median} for the fast runs."

[[work]]
title = "Cast Marrowrend more often on bosses"
why = "{cast.boss.195182} a minute, where the top parses cast it {cast.boss.195182:median}."
measure = "cast.boss.195182"
```

- **Sides.** `{key}` is ours. After a colon comes a side the caller declares: `median` on a run,
  `gap` on a character page, `before` and `kills` in the lab.
- **Refused before anything is fetched:** a digit outside braces, braces that hold no key, a headline
  or a title that names a figure, an unknown field. This is the check `--narrative` makes today, at
  the same moment.
- **Refused after the analysis, before any file is written:** a key the run does not have, a side
  that has no value. The command fails and says which, as `check_figures` does for a night.
- **Who writes it.** A session drafts it, by the `analyzing-a-run` skill, from the findings file. It
  sets `draft`. The reader alone sets `validated`, as the raid leader does for a night.
- `--note FILE` on `analyze` and on `character`. `--narrative` is removed in the same change, with
  the skill's text and `tests/test_skills.py`, which checks every flag a skill names against the
  command's own help.

**The move.** `Note`, `WorkPoint`, `Piece`, the placeholder grammar, the refusals, `check_figures`
and `pieces` go to a module under `domain/report/`, taking from their caller the sides, the lookup
of a figure, the words that may hold a digit (the lab's phase names) and the wording that names a
side in a refusal. `lab/notes.py` keeps `note_path` and its lookup over `Reading`. This is a
refactoring: the lab's tests pass unchanged, and the pages `lab night` writes are the same bytes
before and after, which is checked on the real ones under `out/lab/`, offline and for nothing.

## 7. Why the templates are not shared yet

One kit of templates for both stacks was considered and set aside:

- `.card`, `.badge`, `.legend` and `.sub` exist in both stylesheets with different rules, and only two
  token names coincide, with different values (`adapters/render/report.css.j2:3`,
  `lab/pages/theme.css:1`). A shared macro would draw two different things.
- Of the 45 macros in `lab/pages/kit.html.j2`, most hold French words. The core's pages are English.
- The two pages' scripts are held to different rules (CLAUDE.md, « The page's script »): the core's
  page hides nothing before its script runs, and the lab's tooltips start hidden.

A macro here is one line. Giving it its words, its classes and its badge as arguments would make the
call longer than the macro. So the core writes its own tile, work list, strip and verdict word, in
its own templates and against its own tokens, shaped after the lab's. What is shared is what holds a
rule: the note's grammar, the figure's type, and, in slice 4, the death classes.

Two things would change this, and both are the owner's to decide (§12): one look for both stacks,
and one tooltip engine. With those, a shared kit costs little. The first is answered: the lab's
look, for both. The first objection above then falls, since the two stylesheets become one in
slice 5. The second stands: the lab's macros hold French words. Whether the macros are shared, or
only the stylesheet and the engine, is for slice 5's own design to say. On the second he leans to an
engine that needs no script, which would remove the third objection too (§12).

## 8. The lab's widgets, one by one

| Widget | In the lab | For Mythic+ | Slice |
| --- | --- | --- | --- |
| Key-figure tiles | `opening.html.j2:13`, `kit.figure` | run and character openings | 1, 3 |
| « À travailler, dans l'ordre » | `opening.html.j2:32`, `Point` | both openings, from the note | 1, 3 |
| Figures in prose, each with its tooltip | `opening.html.j2:4`, `pieces` | the note's summary and points | 1 |
| A table with the reference beside us and a verdict word | `opening.html.j2:78` | Players tab, character tables | 2, 3 |
| Badge under the column's name, zeros dimmed but written | readability design §3 | the same tables | 2, 3 |
| Bars beside the kills | `contacts.html.j2:73`, `BarPair` | the range strip, §4.2 | 2 |
| Death class, death marks on a lane | `night.html.j2:55`, `death_classes.py` | death cards, aligned timeline | 4 |
| « Ce qui a touché », per ability | `deaths.html.j2:25`, `HitRow` | death cards | 4 |
| Tooltip that follows the pointer, one body per id | `tips.js`, `kit.tip` | every tooltip | 5 |
| A sentence on what a spell does | `glossary.py`, the boss's file | none: §9 | — |
| Defensives left ready, one row per player | `death_tools.defensive_table` | none yet: §9 | — |
| Two views and filters on deaths | `deaths.js` | none: a key has few deaths | — |
| Contacts, maps, a spell's facts from the store | `contacts.py`, `spell_facts.py` | none: they need a store | — |

The core is ahead in places, and the lab could take them back: tooltips that work without a script,
one icon rule per ability id where the lab writes an address at each use, the row that lights its
moment on the life curve, the healers' side of a death. The last two are in this design since
2026-12-25, with the rest of the common death card (§4.4): the life curve rebuilt between its
readings, the heals and the shields among the events, a hit's own figures, how the player came
back. The first two are not.

## 9. What this design leaves out

- **A verdict over time**, « since last week ». It needs our own keys kept, which the lab refuses
  today: `boss_fights` drops any fight with a keystone level (`adapters/wcl/ingest.py:63`) and the
  `fights` table has no column for one. The figures' keys of §5 are chosen so that it can follow.
- **References near our level** in place of the world's first page (`cli.py:647`).
- **Class resources.** The casts' pages in the cache already hold them; the ingest keeps none.
- **A sentence per dungeon spell.** The core holds no knowledge of an encounter, by rule.
- **Defensives across runs, per player.** The defensive findings do not name their player in a form
  a count can read (`domain/character/patterns.py:28`), so nothing can count them per player yet.
- **French pages**, and the raid pages of the core.

## 10. Slices

Each is one plan and one pull request, in this order, but for slice 5: since the owner took the
lab's look for the Mythic+ pages, it comes before part (c) of slice 1 and before slices 2 to 4.

1. **The note and the figures.** (a) The move of §6, the lab's pages byte for byte the same. (b) The
   figures of §5 and their place in the findings file. (c) `--note`, the opening of §4.1, the tiles.
   (d) The `analyzing-a-run` and `mplus-analysis` skills, and CLAUDE.md's two sentences on the
   narrative (§11). Part (a) is a refactoring and lands alone, first.
2. **The Players tab**, §4.2. Before any card is cut, the plan reads `comparison/spells.py`,
   `comparison/uptime.py` and `comparison/tables.py` and states which rows are a finding and which
   are not: a row the comparison found level has no finding of its own. `placed_finding_ids`
   (`domain/report/ledger.py:233`) counts the tables' rows, so that no finding is drawn twice or lost.
3. **The character page**, §4.3, and `character --note`.
4. **The common death card**, §4.4, on both stacks. To design first, shortly: whether the core's
   recap gives the per-ability rows the lab builds from SQL (`lab/card_rows.py`, `lab/cards.py`),
   where the class's words and a burst's speed live so that both stacks read one rule, and what a
   lab night page weighs with the card. `death_kinds` is in the core and has been exercised live by
   the lab, on raid pulls only. Two plans: (a) the rules in the core's domain and the card on a run
   page; (b) the card on a lab night page, which reads the rows its database already holds and
   fetches nothing. The other healers' lines are the one thing (b) adds to the database: a table
   filled at load, and every night loaded again, offline. The aligned timeline's death marks, in
   each class's colour and linked to its card, go with (a).
5. **A common base**: the lab's look for both stacks, taken on 2026-12-25, and one tooltip engine,
   once question 4 of §12 is confirmed. It comes before any template of slices 1 to 4 is written: a
   tile or a table written in the core's look would be written twice. Parts (a) and (b) of slice 1
   touch no template and wait on nothing. It is designed first, shortly: how the two stylesheets
   become one, what each page of the core looks like under it, shown on a preview before it is
   built, and which rule of §11 the engine taken needs amended, if any.

   The preview the owner took as the target (2026-12-25) changed no markup. It laid one stylesheet
   over the core's own, giving the core's token names the lab's values, and restyled the cards, the
   badges, the tabs and the tables. Four things it showed, for that design to settle:
   - A light theme comes nearly free: the core's drawings read their colours from tokens, so they
     follow. The class swatches keep fixed colours, and a white one would not show on a light page.
   - The colours change their meaning. The lab draws us in the hue of our latest night and the
     references in the hue of the kills; the core draws us in blue and the references in grey.
   - The badges become the lab's outlined pill: the word stays, the tint that told `measured` from
     `derived` from `inferred` goes.
   - A look changes no structure. A tab that is a wall of cards of equal weight stays one.

## 11. Rules this amends

- CLAUDE.md, « The LLM never computes a number »: the narrative that « states no numbers at all »
  becomes a note that states no figure of its own and names figures in braces; `analyze --note`
  refuses a digit before it fetches anything.
- CLAUDE.md, the Commands table and the overview's paragraph on the inference layer.
- `.claude/skills/analyzing-a-run/SKILL.md` and `.claude/skills/mplus-analysis/SKILL.md`.
- The core's page rules are **not** amended before slice 5, and only if the engine taken needs it:
  one inline script, nothing hidden before it runs, no position measured.

## 12. Waiting on the owner

Parts (a) and (b) of slice 1, the note's move and the figures, wait on nothing below. Every part
that writes a template waits on slice 5, and slice 5 on question 4.

1. **`--note` in place of `--narrative`**: answered on 2026-12-25, in place. Two ways to say what a
   run means would be two things to keep true.
2. **`draft` and `validated` on a run's note**: answered on 2026-12-25, kept, the same file as the
   lab's, so that a later follow-up reads only what its reader agreed to.
3. **One look for both stacks**: answered on 2026-12-25, the lab's, and before the opening is
   built, which puts slice 5 first. Whether the core's other pages, the raid ones included, are
   restyled in that slice or left: answered on 2026-12-25, all of them, in
   `2026-12-25-common-page-base-design.md` §3. This design recommended that they follow, so that
   the repository does not hold three looks.
4. **One tooltip engine**: answered on 2026-12-25 in `2026-12-25-common-page-base-design.md` §6,
   the second below, the lab's, drawn with the first's panel. The third was measured on real pages
   and found too slow on the large ones. What follows is the question as it stood before that.
   The owner leans to the third below, drawn with the first's panel (the
   card's colour, a border and a shadow, where the lab's panel is inverted against the page). He
   said so on 2026-12-25 as a preference, before seeing the two together; the preview shows them
   together since. He then confirmed this document as a whole, this question as it is written
   here, without singling the engine out. Slice 5's design takes the lean as its working choice
   and shows it again on its own preview. A throwaway page of 2026-12-25 sets three engines on
   the same content:
   - the core's: a copy of the panel inside each word, shown by CSS alone, cut off by a frame that
     scrolls;
   - the lab's: one panel per subject, written once, shown and set at the pointer by the script;
   - a third: the lab's one panel per subject, shown and set by CSS alone, tied to its word by CSS
     anchor positioning, which turns it at the window's edge. No script, and so no rule of §11 to
     amend as far as this design read them. It needs a browser that has anchor positioning: checked
     in one Chromium and nowhere else. Elsewhere the panel falls back to the foot of the window.
5. **The words for a death's class in English** (slice 4).
6. **The pages' language**, raised on 2026-12-25: English or French by the author, and the game's
   own names in the page's language. Not part of these slices. Issue #99 holds what is known and the
   leads, none of them checked.
7. **A tooltip on every spell and every monster**, raised on 2026-12-25 on the look's preview: the
   owner saw names with none and asked whether that was meant. It is the page as it is. Counted on
   that run page: of 242 ability names, 117 carry a tooltip and 125 do not, 105 of them in the
   Players tab's comparison tables and 20 on the Deaths tab, in the cards' titles and in the lines
   of what a player still had. No monster's name carries one, and the core has no macro for one
   (`adapters/render/_macros.html.j2` holds `ability` and `tip` alone). A pull's name on a drawing
   has only the browser's own title. What a tooltip says differs too: the core's states the figures
   of its row or its finding, never what the spell is; the lab's says what the spell does, from the
   boss's file, then what the log holds about it. To design with slice 5: what a spell's or a
   monster's tooltip says on a page that holds no knowledge of an encounter (§9). Not designed here.
8. **The Players tab's readability**, raised the same day, for later: the owner pointed at a
   player's timeline. What he finds hard to read there is not yet said, and is to be asked before
   anything is drawn. Slice 2 reorders that tab's tables and cards and does not touch the drawing.

The common death card (§4.4) was taken as a whole on 2026-12-25, on two previews. Each preview had
a switch for the questions below, and taking the card did not answer them:

9. **« What hit » on a run page**: answered on 2026-12-25, shown there too. He had first said it
   could stay the raid's, then saw it on the key with a switch to hide it. It is what told, on the
   first real card, that the blow the card is titled by took almost nothing. His answer was to
   whether it appears, not to when: this design recommends leaving it off a card where one ability
   alone hit, since the table would then repeat the title, and that is for slice 4's own design.
10. **Heals in the list.** On a raid night one row per heal is not read (§4.4), and the lab preview
    opens on one row per run of heals between two hits or presses, naming its three largest, with a
    switch to one row per heal. A heal of nothing is listed on neither page. The owner answered on
    2026-12-25 that the rule holds on both pages, on this design's word that a run on a key is
    rarely more than one heal. That word was not measured and was wrong. On the two real cards,
    heals of nothing left out, the runs hold 3, 2, 3, 1, 1 and 2, 5, 2, 5, 2, 1, 5 heals and
    shields, and the rule takes the lists from 21 rows to 16 and from 41 to 26. A row for a run no
    longer says who cast each heal, which a row per heal does. The run page's preview then showed
    both, with a switch, and the question was put to him again with the measure: answered the same
    day, one row per run on both pages. It is his second answer that counts. Not asked, and not on
    either preview: this design recommends that the row's tooltip lists each heal of the run with
    its caster, so that grouping loses nothing a row per heal says. The two previews differ on a
    run of one: the lab's drew it as a run, the run page's as the heal itself, which this design
    keeps.
11. **A hit's figures in the lab's tooltip**: asked for on 2026-12-25 and shown. How it is built is
    open. The preview gives each hit a panel of its own that repeats the spell's sentence, 2,719
    panels on that night. This design recommends one panel per spell, as today, and one small panel
    per hit shown with it; it has not measured what either weighs.
12. **The other healers on a lab card.** Checked on 2026-12-25: it can be done, with nothing
    fetched. `judge_pull` (`lab/judge.py`) already holds what the core's `healer_side` reads, the
    pull's players, casts, deaths and resurrections, the roles and the throughput cooldowns, and
    calls `availability_at` at the same place. Run from the raw store on that night's 25 pulls, the
    rule gave 392 healer lines for the 100 counted deaths, three or four other healers at each, and
    every state it can show occurred: within its cooldown 506 times, pressed 40, not judged 33,
    ready 19, dead 8. 11 lines were of a healer read dead, 8 of one with no cast in the run-up, 82
    held a cast aimed at the dying player; 38 healers had a cooldown listed and none shown, each
    never pressed in the pull. What it costs: the page reads the database alone, so the lines are
    stored at load as `death_defensives` is, which adds a table and has every night loaded again,
    offline. The lines are the core's English sentences (`domain/report/deaths.py`); the lab's are
    written in French, in its own templates. Asked with those figures and that cost, the owner
    answered the same day: the group goes on the lab's card too. The preview then drew it on the
    hundred cards, with a switch for its place and one for the cooldowns shown, and he took the
    table across the card with the ready and pressed cooldowns alone (§4.4). Two things the
    preview showed and did not settle: that night's page holds no tooltip panel for any of those
    healing cooldowns, and why was not looked into; and a specialisation is written in English, as
    the log gives it, which is the language question (#99).

Question 5, the English words for a death's class, now also names the speed: the previews wrote
« In under 1 s », « In 1 to 3 s », « In over 3 s », « One-shot », « Scripted mechanic » and « Not
judged », as placeholders.

## 13. Testing, and the live run

- Test first, at the three levels this repository asks for. The fixtures use the sanctioned names
  only.
- The note's refusals each have a test that fails for the right reason: a digit, a key the run does
  not have, a side with no value, a figure in a title.
- Every finding still reaches the page exactly once after slice 2: the partition
  `build_observations` already guards is the test.
- No new judgement is added, so no new state needs its distribution. The slices are still run live
  before they are called done, on keys already in the cache, which costs one point each: how many
  figures a run gives, how many tiles have a median, how many rows of each verdict a table draws,
  and one note written and read back on a real page.
- The death's class and speed are new on a run page, and `death_kinds` has only met raid pulls
  live. Slice 4 is run on keys already in the cache and reports how often each class occurs; a
  class that never does is a defect.
- The curve's pin is checked on a page, not assumed: from the first row of a card's events to the
  last, the curve is on screen. So are the hover, the click, and a row lighting its moment.
- The pages are looked at, at 1280 pixels wide and narrower. The run page already scrolls sideways
  on its Players tab at 1280; slice 2 finds out why before it adds a column.

## 14. Not checked

- Whether every judged row of a comparison table has exactly one finding (slice 2 checks first).
- Whether `tempo_measures` can give ours without a sample, or must be split (§5).
- How the core's recap and the lab's card rows differ in what they count as a hit (slice 4).
- Why the core's rebuilt curve stands well above nothing after the killing blow on one real card:
  an earlier blow had already taken the rebuilt life to nothing, a heal followed, and the last blow
  took far less than the heal gave. Seen on the page, not traced in `recap.py` (slice 4).
- The healers' side of a death was run on one night of one boss (§12, 12): no other boss, no
  other night, and nothing was drawn from it.
- What a lab night page weighs with the common card. The events of a hundred deaths, as compact
  JSON, weighed about 1.1 MB beside a page of 2.2 MB; no page was rendered from Python.
- Whether a link to a row inside a folded list opens the list by itself in the browsers we read
  with. The previews opened it by script.
- The previews of the common card were looked at in one Chromium, the app's own pane.
- No test was run for this design, and nothing was fetched.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `mplus-opening-1a-note-move` plan (pull request #113): "Conflicts found"

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **« `lab/notes.py` keeps `note_path` and its lookup over `Reading` » (§6).** It keeps `read_note` too. Reading a file is I/O, which nothing under `domain/` does; the core's function takes the file's text and the name to call it by in a refusal.
2. **« The lab's tests pass unchanged » (§6).** They import nine names from `wowperf.lab.notes`. For the file to stay as it is, `lab/notes.py` names the core's types in its `__all__` and keeps `check_figures` and `pieces` under their signatures, as wrappers of three lines. `lab/night.py` and `lab/opening_model.py` keep their imports and are not touched.
3. **« The wording that names a side in a refusal » (§6)** is not all a refusal says that is the lab's. Two refusals also say « this night », and one shows a lab key as its example, `{pull.loss:before}`. The grammar carries those two as well, `scope` and `example`. The word « measure » stays in every refusal on both stacks: it is the name of the note's own field.
4. **« The words that may hold a digit » (§6)** are given as a compiled pattern, `spared`, and the lab hands its `PHASE_NAME`. `lab/figures.py` keeps `states_a_figure`, which the glossary still uses; both read the one `lines_with_digits` and the one `PHASE_NAME`.
5. **The module's `PLACEHOLDER` constant goes.** The pattern is built from the grammar's sides at each use. Nothing outside `lab/notes.py` read it.
6. **A key's alphabet stays `[a-z0-9_.]`.** Slice 1b keeps its keys inside it, and says so in its own plan.
7. **« Checked on the real ones under `out/lab/` » (§6).** Nothing is written under `out/lab/` or `lab-data/` without the owner's yes. Task 3 writes the pages to a scratch folder, from a copy of the database.
8. **One test of the lab is added, none is changed.** It pins that a night's note has the night before and the kills and no other side, which the move turns from a pattern into data (Task 1).

### The `mplus-opening-1b-figures` plan (pull request #114): "Conflicts found"

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why. The first three are the owner's to confirm.

1. **`cost.<finding id>` « for each finding that has one » against « a key holds an ability's id, never a rank or a player's slug » (§5).** Thirteen places in the code give a finding its seconds. Five have an id that names the same thing in every run: `compare.duration`, `deaths.total`, `time.residual`, `compare.downtime`, `trash.overage`. The others hold a rank (`time.gap.0`, `deaths.chain.1`, `compare.route.skipped.0`) or a player's display name (`deaths.repeat.<name>`), which a key's alphabet cannot even write when the name has an accent. The plan makes the five a figure and leaves the rest in their findings. Adding one later is one line; taking one back would break a note that names it.
2. **A debuff the subject shares with a teammate is no figure.** The page keeps its row, labelled, and does not judge it: the number is the player's share of one slot. A figure has no place for that caveat, and a note quoting it would state it as theirs. The design does not speak of it.
3. **A live run.** The figures beside a full sample have been exercised by unit tests, and by the one pinned mock run, whose sample is below the floor. The findings files on disk exercise the casts, buffs, debuffs and costs (Task 4), not the key's four figures: a file does not hold the sample. One `analyze` of a real key would, and spends quota: it is the owner's to allow, and is not in this plan.
4. **`TempoMeasures` holds no range.** Each tempo finding computes its own from the sample's members. For « one function computes each figure », the measures gain the range of each median and the count of members the time is drawn from, and the four findings read them there (Task 1). The findings' text does not change.
5. **« Where `tempo_measures` returns None » (§5)** covers two cases: the run was not compared, and its sample is below the floor. In the second the tempo findings compare with one reference. The two figures then name those findings and still state no median: one run is no sample.
6. **How a duration is written.** `key.time` is written « as the page's header reads it », by `format_seconds`: `31:04`. Every other duration is written the same way, though a finding's title says `1864s`. A median of death counts is written as its finding writes it, to the unit.
7. **« The finding it belongs to »** is found by its family, its ability and the subject's slug. A row the comparison judged below or above has one, unless it fell beyond the number of findings a family reports: on the files on disk, 60 of 64 such trash rates have one.
8. **The badge.** A figure beside a sample is `derived`, as every finding of the comparison is. The time and the deaths standing alone are `measured`. A cost has its finding's.
9. **No two figures share a key, and nothing checks it at run time.** Each family has its own prefix, and each table is built from a mapping keyed by ability. A check would be a line with no observable consequence. Task 4 counts on real files instead.
10. **The character page's figures (§5, last paragraph)** are one per row of tables that slice 3 builds. They are not in this plan.
11. **A finding that states it lost no time has a cost of `0:00`**, and one that states no seconds has none. « Nothing was lost to extra trash » is a statement a note may make; the pinned mock run has one.
12. **The `mplus-analysis` and `analyzing-a-run` skills** describe the findings file. They change in slice 1d, with `--note`. A findings file written by an older version has no `"figures"`; nothing reads the list yet.

### The `mplus-opening-1c-note-and-opening` plan (pull request #116): "Conflicts found"

Each is a place where the design and the code disagree, where the design disagrees with itself, or where it leaves a choice open. The plan picks one side and says why. The owner confirmed the first three on 2026-12-25.

1. **The skills move with the flag, here and not in slice 1d.** Design §6 removes `--narrative` « in the same change, with the skill's text and `tests/test_skills.py` »; §10 puts the skills in 1d. The code settles it: `tests/test_skills.py` holds the `analyzing-a-run` skill to each command's real `--help`, both ways, so a flag cannot go while the skill still names it. This plan therefore carries what names the flag: the skill's `analyze` workflow and its section on the note, the sentences of `mplus-analysis`, `README.md` and `CLAUDE.md` that name `--narrative`. What is left for 1d is guidance, not mechanics: how to choose the points and read a figure honestly, and a word on `figures` where `mplus-analysis` describes the findings file. It can be folded into slice 2 or dropped if this proves enough.
2. **No range strip and no verdict mark yet.** Design §4.1 gives a point « the strip of §4.2 », and §4.2 belongs to slice 2, which defines the strip and the mark for the Players tables. A point's line here writes the same facts in words: ours, the sample's median, its range, the comparison's verdict. Slice 2 adds the strip to this line when it has one to add.
3. **The verdict's word can stand beside a figure outside the range.** The comparison judges a rate by its distance from the median (`RATE_GAP_MULTIPLE`), not by the range. On the real key above, a cast rate of 13.7 a minute beside a range of 16.4 to 19.1 is `level`. The line writes both as the comparison gave them and judges nothing itself (design §3: no new judgement). The Players tab shows the same pair today, in two columns. If it reads badly side by side, the answer is slice 2's mark, not a second rule here.
4. **`character` keeps `--narrative` until slice 3**, where design §10 puts `character --note`. So `narrative.py`, `_read_narrative`, `CharacterReport.narrative` and the `.narrative` rule stay, and `CLAUDE.md` names both for now. A character's run pages are written by the same function as `analyze`'s: they open on their tiles, and on no note.
5. **The tiles are on every run page**, compared or not, note or not (§4.1). A run that was not compared, or whose sample is below the floor, has two: its time and its deaths, each alone. The other two exist only beside a sample (slice 1b).
6. **The opening's rules are a sheet of their own**, `opening.css.j2`, which `report.html.j2` alone includes (and `character.html.j2` in slice 3). Put in `report.css.j2` or in the base, every core page would carry them, and the night page has 1.4 % of its byte budget left. The tiles and the cards are the base's, unchanged.
7. **Whose sample a median is** is read from the key: a `key.` figure is set beside « fast runs », every other beside « top parses », one of each in the singular. `Figure` does not hold the words, and its two families are the only two samples a run has.
8. **`--narrative` goes outright from `analyze`**, with no alias: typer answers `No such option` and exit code 2 before anything is fetched. A `*.narrative.md` left under `out/` by an earlier run is not read and not removed.
9. **Where the two checks sit.** What the file alone shows is refused by `_read_note`, before the repository is built. What needs the run is refused by `check_note` right after the analysis, inside the same `try` as the fetch, so the command exits with the reason and writes neither the findings file nor the page: a findings file beside no page would say the run was reported.
10. **A point's figure links to its finding** as `#finding-<id>`. Every finding is drawn exactly once on a run page, as a card under that id, so the link always lands; a test builds a page from findings and holds it. A figure no finding states writes no link.
11. **The panel of a figure in prose** carries the tier's badge on its first line unless the figure is `measured`, as the page's other panels do; the tile and the point's line always carry the badge.
12. **`.claude/skills/wcl-api/SKILL.md` keeps one mention of `--narrative`**: a dated measurement, of 2026-09-23, of what the second run cost. It states what was measured, with the flag of its day, and is not rewritten.
13. **The live run** of design §13 is Task 4. It spends quota and is the owner's to allow. Slice 1b's live check read the figures of two real keys in their findings files; nothing has drawn them on a page yet.

### The `mplus-opening-2-players-tab` plan (pull request #122): "Conflicts found"

Each is a place where the design and the code disagree, where the design leaves a choice open, or where the real page showed something the design did not foresee. The plan picks one side and says why. The first three were the owner's to confirm before the build, and he confirmed all three on 2026-12-26, told what each costs on the real key: the tables stay before the cards, the strip is drawn as measured beside the verdict's word, and a stat's finding stays a card.

1. **The tables first puts the cards that are left far down.** Design §4.2 sets each table « open and before what remains of the cards ». On the real key the six open tables are 6,900 px tall, so the five cards left (the talents among them) start 7,400 px down the page, where they used to follow the timeline. The plan keeps the design's order. The other order is one block's place in `_players.html.j2` and one test (`test_a_card_s_tables_follow_its_timeline_and_precede_its_cards`).
2. **The strip shows what the verdict's word does not say.** A cast rate is judged by its distance from the median (`RATE_GAP_MULTIPLE`), an uptime by its gap to it (`UPTIME_GAP_FRACTION`), never by the range. On the real key 26 of the 88 rows that read `Level` have their dot outside the band, and one of the 8 that read `Below` or `Above` has it inside. Slice 1c left this to this slice (its Conflict 3). The plan draws both as the comparison gave them, marks only `Below` and `Above`, and says once per card, in the sentence that explains the strip, that the verdict is not read off it. No rule is added (design §3: no new judgement).
3. **A stat's finding stays a card, though the stat is a row.** Design §4.2 lists the stats among the cards that stay, and a stat's finding names no ability to join on. So the stat table's rows carry no finding: on the real key two of them read `Above` and `Below`, with their mark, beside one card. Joining them by stat is a later change if it reads badly.
4. **Which rows are findings.** A finding's id holds a rank (`compare.spells.rate.0.<slug>`), so a row is joined to its finding by family, ability id and player slug, never by id. A boss row takes a finding of `compare.spells.` that is not of `compare.spells.trash.`; a trash row one of `compare.spells.trash.`; a buff row one of `compare.uptime.self.`; a debuff row one of `compare.uptime.debuff.`, unless the debuff was shared with a teammate, whose row judges nothing. Reach rows and stat rows carry none. The comparison writes a finding for the five widest gaps of a family only, and one for two abilities whose sentences are the same: a sixth row, and the second of such a pair, read `Below` or `Above` with their mark and carry no finding, as they had no card before.
5. **A finding its row carries has no title on the page.** The row says the ability, the figures and the verdict's word; the finding's sentence said the same. The tests that held « every finding reaches the page exactly once » by its card's heading now hold it by the heading or the row's anchor, never both and never neither. The two skills that told a reader to find a finding by its title say so (Task 2).
6. **The evidence lines go to the panel's note.** Design §4.2 builds the row's tooltip from `Finding.facts`. A card's evidence holds more than the facts: the ability's id, the seconds the rate was measured over, how many references had no data, a twin ability's line. They are joined by ` · ` as the panel's note, so nothing a card said is lost.
7. **The method is said once per paragraph, under its verdict.** Design §4.2 makes the card's method paragraph « the table's caption once ». The findings of one table do not all say the same: a rate that reads `Above` says that it « states a difference and no verdict ». So the table states each distinct paragraph once under its caption, led by the verdict's word of the first row that gave it. A table none of whose rows carries a finding states none.
8. **The badge stands beside the heading.** Each caption ended on « Derived. »; the table now carries the badge, as a tile does, and no caption says it. Design §8's « badge under the column's name, zeros dimmed » is the lab's table, where columns differ in tier: here every figure of a table is a division, so one badge says it.
9. **Why the tab scrolled sideways, and what is done.** Measured at 1280 px on the real key's page, whose card is 1,099 px wide inside: folded, no table overflowed; opened, `Debuff coverage` was 1,362 px wide (ten columns, each cell a phrase that cannot break, since the base sets `td.num` to `nowrap`) and `Buff uptime` 1,162 px (one ability's name of 61 characters). In `compared.css.j2` the cells and the names of these tables wrap, and the first column is 230 px wide: all six tables are then 1,099 px with the strip's column, at the cost of rows two or three lines tall in the two uptime tables.
10. **An evidence line that cannot break.** With eight cards gone, the talents card of the real key stands in the third column of its grid, and its evidence holds a talent string of 110 characters and a report's address: the line ran 500 px past the card and the page scrolled sideways for it. On `main` the same line overflows its card too, in the first column, where it does not make the page scroll. Task 4 lets an evidence line break anywhere, in `report.css.j2`, where `.evidence` is ruled.
11. **The pinned raid, night and progression pages move, by their style block only.** `report.css.j2` loses the rule of a `summary` no table has any more, its comment is written again (Task 2), and it gains Task 4's rule. The night page goes from 100,488 to 100,562 bytes against its budget of 101,000, which does not move.
12. **The strip's scale runs from zero** to the larger of our figure and the sample's highest value, on every table. A scale that started at the sample's lowest would stretch a narrow range across the strip and make a small gap look wide.
13. **A figure's strip is the page's and stays out of the findings file.** `Figure.strip` is left out of the figure's dump, so `figures` in the findings file is what slice 1b wrote. `tests/test_skills.py` held the skill to every field of `Figure`; it now holds it to every field a dump writes.
14. **The order of the rows does not change.** The cast tables lead with the widest difference in casts a minute, the uptime tables with our highest uptime. In neither do the rows that carry a finding stand together at the top: on the real key the boss table's four are its first, fifth, sixth and ninth rows, and the two buffs' stand mid-table. The mark is what a reader's eye finds, and the opening's link what lands on one. Design §12 question 8 leaves the tab's reading order to a later slice.
15. **An anchored row answers the pointer.** `report.css.j2` shades any `tr[id]` under the pointer, for a death's events. A row that carries a finding has an id, so it is shaded too, and no other row of the table is. It is left as it is: the rows that answer are the rows that have a panel.
16. **The live run** of design §13 is Task 5. It spends quota and is the owner's to allow.

### The `mplus-opening-3-character-page` plan (pull request #127): "Conflicts found"

Each is a place where the design and the code disagree, where the design leaves a choice open, or where the real page showed something the design did not foresee. The plan picks one side and says why. The first three were the owner's to confirm before the build, and he confirmed all three on 2026-12-26, told what each costs on the real page: a row for each ability a finding names and for no other, a cell marked by the run's own verdict, and a note's figures checked before the character's two files and after the runs' own.

1. **Which abilities have a row.** Design §4.3 says « a row is one ability » and does not say which. The plan gives a row to each ability a cross-run finding names in one of the four families, and to no other: on the real page that is 16 rows, where a row for every ability the eight runs measured would be 113, nearly all of them a run of `Level` cells that no finding is about. The other reading is one filter in `rows.measure_rows`.
2. **A cell is marked by the run's own verdict, and `Marked` counts those.** A repeated judgement counts the findings a run wrote, and a run writes one for the five widest gaps of a family only; a run's page marks every row its comparison judged below or above (slice 2). The cell follows the run's page, so that the two pages agree on one run. A row's `Marked` can therefore be higher than the count its repeat's title gave. On the real page the six rows that carry a repeat have the same count both ways.
3. **The note's figures are checked after the runs' own files are written.** Design §6 has a note checked « before any file is written ». The command writes each run's findings file and page as it reads the run, before anything across the runs exists to check a note against. The plan leaves the loop as it is: a digit of the note's own is refused before any request, and a figure the runs do not have is refused before `character.json` and `character.html`, neither of which is then written. The runs' files stay; they carry no note. Checking before any file would mean holding every run's analysis in memory until the last is read, and writing nothing of a night's quota if the last one fails.
4. **What stays a card.** A stat's direction (a stat names no ability), the finding that says the directions are withheld, the repeats about gear, potions, enchants, stat ratings, consumable buffs, the route and trash overage. `compare.spells.missing` too: it is about a spell we never cast, and a rate of zero has no row in a run's measures (`comparison/spells.py`, `rate_measures`), so there is no cell to write. And a finding of a table's family whose ability no run holds a reading for, which the real page did not meet.
5. **A direction and a repeat about one ability are one row, anchored once each.** The row's `<tr>` takes the first finding's id, and each further one an empty `<span>` in the first cell, so every finding still has exactly one anchor and a link to either lands on the row. The evidence lines of the two cards are not drawn: the cells are the per-run figures, and the three closing columns the counts.
6. **The row's side, where the runs do not agree.** A direction's row is unanimous by the rule that made it. A repeat alone is not: its row sits on the side most of the runs that count sat on, below where as many sat on each, and `Same side`, `Marked` and `Median gap` are all read on that side. The real page has one such row: above in 5 of 8, marked in 4.
7. **A figure holds more than the design's two values.** Design §5 gives a row's figure its count (« 8 of 8 runs ») and its `gap`. The plan adds `side`, which side of the top parses the row sits on, and `marked`, since the panel of a figure in a note's prose and the line under a point say both; the label says the side too. A row's key is the key a run gives the same ability (`cast.boss.<id>`, `cast.trash.<id>`, `buff.<id>`, `debuff.<id>`), minted by one function for both files; the figure is not the same one, a count of runs where a run's is a rate or a share, and the skill says so.
8. **The method is said once, above the tables.** Each card repeated one of two paragraphs. They are stated once each under the section's heading, and only where some row carries a finding of that kind.
9. **A heading over the cards that are left must stay true.** « Every run, the same side » and « Judged again and again » are drawn where they have a card. With none, each is drawn only to say that nothing of its kind was found, which is false once a row carries one: it is then left out.
10. **`--narrative` goes outright**, as design §6 says: the option, its reader, the model's field and the one rule of `report.css.j2` only it used. The five pinned pages move by that rule alone; the night page goes from 100,562 to 100,460 bytes against its budget of 101,000, which does not move. `narrative.py` keeps `lines_with_digits`, which the note's rules and the lab read.
11. **The width, measured.** At 1280 px a table of eight runs is 1,137 px wide with its twelve columns and the page does not scroll sideways; a run's heading, a dungeon and a level, wraps on up to three lines. The command reads one run per dungeon and those eight left no dungeon out, so the table does not grow past that.
12. **What the real page found.** An ability whose name wraps squashed its icon from 18 to 16 px, as on a run's tables before their own rule (the lesson of slice 2, met again); and the three tiles sat in a row cut for a run's four, beside an empty cell. `character.css.j2` rules both, and a test holds each.
13. **States the real page did not reach.** No cell is dimmed: the runs hold 28 unjudged rows, none of them on an ability a row carries. No debuff was shared with a teammate, no finding of a table's family lacked a reading, no row had as many runs on each side. Each is held by unit and page tests only, and Task 4 counts them on a live page.
14. **`Marked` reads 0 on every buff and debuff row of the real page.** That is what a direction is: the same small gap in every run, under what one run alone would call. The column is kept, and the skill says how to read a row whose `Marked` is well under its count.
15. **A point's line.** Under a point that follows a row: the label, the badge, « 8 of 8 runs », « median gap 62% », the side's word with the tables' mark, and the link to the row. The count of marked runs is in the figure's panel, not on the line. `Followed.verdict` carries the row's side there, though no single comparison gave it. Under a point that follows a count of the runs: the count and « no median gap ».
16. **The live run** of design §13 is Task 4. It spends quota and is the owner's to allow.

Out of scope and left as found: `docs/how-it-works.md` still describes `analyze --narrative`, which slice 1c removed.
