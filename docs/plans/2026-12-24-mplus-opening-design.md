# The Mythic+ pages open on what to work on, with the lab's widgets

**Status:** proposed on 2026-12-24, written for a hand-over, and confirmed as a whole by the
repository owner on 2026-12-25, after reading it. He asked for the
analysis and the design only: nothing here is built, no plan is written, and §12 lists what he has
answered and what he has still to decide. An agent taking this up starts at §10, one slice at a
time, each with its own plan.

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

### 4.4 The Deaths tab

Each death card states its **class**, by how fast the death came, in the words
`domain/analysis/death_kinds.py` already decides and only the lab prints today. Above the folded
list of events it shows **what hit**, one row per ability: hits, the largest, the share of a life
taken in the ten seconds. The aligned timeline marks each death at its moment, in its class's
colour, linked to its card. This slice is sketched and not designed: §10 says what it waits on.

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
moment on the life curve, the healers' side of a death. None is in this design.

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
4. **The Deaths tab**, §4.4. To design first, shortly: whether the core's recap gives the per-ability
   rows the lab builds in SQL (`lab/card_rows.py`), and where the class's words live so that both
   stacks read one rule. `death_kinds` is in the core and has been exercised live by the lab.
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
   built, which puts slice 5 first. Still his to say: whether the core's other pages, the raid ones
   included, are restyled in that slice or left. This design recommends that they follow, so that
   the repository does not hold three looks.
4. **One tooltip engine**: the owner leans to the third below, drawn with the first's panel (the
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
- The pages are looked at, at 1280 pixels wide and narrower. The run page already scrolls sideways
  on its Players tab at 1280; slice 2 finds out why before it adds a column.

## 14. Not checked

- Whether every judged row of a comparison table has exactly one finding (slice 2 checks first).
- Whether `tempo_measures` can give ours without a sample, or must be split (§5).
- How the core's recap and the lab's card rows differ in what they count as a hit (slice 4).
- No test was run for this design, and nothing was fetched.
