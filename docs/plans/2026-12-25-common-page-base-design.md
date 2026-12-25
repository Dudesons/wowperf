# One look and one tooltip engine for the core's pages and the lab's

**Status:** proposed on 2026-12-25, for the repository owner to read. Design only: nothing here is
built and no plan is written. It is slice 5 of `2026-12-24-mplus-opening-design.md`, which every
template of that design's other slices waits on. It reopened the owner's choice of a tooltip
engine with a measure he did not have when he made it; he took the engine proposed here on
2026-12-25, after trying both on the preview. §11 lists what is still his to decide.

**Extends:** `docs/plans/2026-12-24-mplus-opening-design.md` §7, §10 (slice 5) and §12 (questions 3,
4 and 7), `docs/plans/2026-12-23-lab-readability-design.md` §3 and §6, and
`docs/plans/2026-12-19-raid-lab-design.md` §8.

## 1. The question

The owner took the lab's look for the Mythic+ pages on 2026-12-25, and a preview of one run page
under that look as the target. He had chosen a tooltip engine that needs no script. That design left
three things to this one: how the two stylesheets become one, what each page of the core looks
like under it, shown before it is built, and which rule of the repository the engine taken needs
amended.

## 2. What was measured

On 2026-12-25, in the code at `cf42ad1e` and on real pages under `out/`. The pages of the core are
older renders: a run page of 16 October, a raid page of 28 September, a night page of 14 December,
a progression page of 23 September, a character page of 14 October. Nothing was fetched.

**Two stacks, drawn apart.**

| | The core, `adapters/render/` | The lab, `lab/pages/` |
| --- | --- | --- |
| Pages | five: run, raid, night, progression, character | two: night, boss |
| Stylesheets | `report.css.j2`, 277 lines, in all five; `night.css.j2`, 15 lines, in one | `theme.css`, 135 lines, in both; four sheets of sections in the night page; one per mechanic |
| Tokens | 29, in one `:root`: 15 of the page, 14 class colours | 23, in three `:root` lines |
| Themes | dark only | light and dark by `light-dark()`, following the system; a `data-theme` override that nothing sets |
| Scripts | `report.js.j2`, 91 lines; `night.js.j2`, 53, in the same tag | `tips.js`, 61 lines; `deaths.js`, 190, in the same tag |

- Two token names coincide, `--ink` and `--line`, with different values. `.card`, `.badge`,
  `.legend` and `.sub` exist in both with different rules.
- **The core's colours are all tokens.** `report.css.j2` holds one colour literal outside its
  `:root`, a shadow. No template holds one, and the drawings built under `domain/report/` write
  class names and token names only. Giving the core's tokens other values restyles every drawing,
  which is what the target preview did.
- **The five pages of the core share one stylesheet.** A look given to the run page is given to
  the raid, night, progression and character pages by the same file.
- **The core styles four families of tables apart**, `.attempts`, `.timeline`, `.compared-rows` and
  `.damage-grid`, with no rule in common. The lab styles the bare `table`, `th` and `td`.

**Tooltips, counted on real pages.**

| Page | Hosts | Panels in the page | Distinct | Their weight |
| --- | --- | --- | --- | --- |
| Run page | 140 | 140 copies | 100 | 75 KB of 757 |
| Raid page | 2,055 | 2,055 copies | 1,590 | 952 KB of 2,314 |
| Core night page | 743 | 743 copies | 454 | not measured |
| Progression, character | none | none | | |
| Lab night page | 5,334 | 800, one per subject | 800 | 150 KB of 2,155 |

- The core writes the whole panel inside each word that has one (`_macros.html.j2:47`), and CSS
  shows it on hover and on focus. Two copies are seldom the same: a panel states the figures of
  its own row.
- The lab writes one panel per subject at the foot of the page and ties it to as many hosts as
  name the subject, six or seven on average. Its hosts are words, and also whole rows of a table
  (42 on that page), rows of a drawing (25) and links.
- The core's drawings also carry the browser's own tooltip, an SVG `<title>`: 2,250 on the run
  page, 200 on the raid page. The lab's drawings carry none: its hover is the engine's.

**What a hover costs, per engine.** The engine the owner had chosen shows a panel by one CSS rule
per panel, `body:has([data-tip="id"]:hover) #id`. The preview that drew it for him held a dozen
panels. On real pages, with a class standing for `:hover`, one hover entering and leaving a word
cost, in the app's own Chromium:

| Page | Elements | Rules | One hover |
| --- | --- | --- | --- |
| Run page | 12,753 | 100, every panel | 15 ms |
| Lab night page | 43,520 | 100 | 72 ms |
| | | 400 | 281 ms |
| | | 800, every panel | 556 ms |
| Raid page | 46,520 | 100 | 206 ms |
| | | 400 | 667 ms |
| Any page | | none | below what the timer resolves |

The cost grows with the rules and with the page: each rule asks the whole page whether one of its
words is hovered. The raid page was not run with its 1,590 rules in this measure; it is below.

With the panel shown by the script instead, the same hover on the lab night page cost 3.3 ms,
whether the script then set the panel at the pointer or CSS set it beside the word (§6.3). That
was timed with events sent by a script, not with a hand on a mouse.

**The same, with a real pointer.** The preview of §8 holds that engine too, with every rule of the
page, and a meter: from the pointer entering a word to the frame after the next one drawn. The
browser's own pointer was moved onto one word of each page:

| Page | Rules | No script | The script shows the panel |
| --- | --- | --- | --- |
| Lab night page | 800 | 392 ms, and 625 ms on another try | 4 ms |
| Raid page | 1,590, every panel | 1,803 ms | 23 ms |

One word a page, one or two tries each: an order of size, not a distribution.

**What browsers hold**, read on the web on 2026-12-25 and not tried here but in one Chromium:

- CSS anchor positioning, which sets a panel beside its word and turns it at the window's edge:
  Chrome and Edge 125, Safari 26, Firefox 147.
- A browser-native way to show a panel on hover with no script and no rule per panel, the
  `interestfor` attribute: in Chromium only, and on links and buttons only. Firefox deferred it
  and WebKit raised concerns. The app's Chromium has it on `<a>` and `<button>` and not on
  `<span>`.

**What the tests pin.**

- Five whole pages are compared byte for byte with a golden file: four under
  `tests/adapters/render/golden/` and `tests/golden/analyze/abc123-36.html`. The stylesheet and the
  script are part of those bytes.
- A trimmed core night page must stay under 101,000 bytes
  (`test_night_html_invariants.py:1228`); it was last measured at 97,317.
- `test_the_page_hides_nothing_before_the_script_runs` (`test_html_invariants.py:728`) lets two
  bare rules hide something without the script: `.tabs` and `.tip`.
- `tests/lab/test_kit.py` reads `theme.css` and `tips.js` beside the lab's `render.py`, and pins
  the script's own strings.
- The gate opens the wheel and checks the files that sit directly in `adapters/render`,
  `lab/pages` and each mechanic's `pages` (`gate.yml:66`). A file in any other folder is packaged
  and not checked.
- `tests/test_boundaries.py` reads Python imports only. The lab already imports one class from
  `adapters/render`, `CdnIcons`; `adapters/render` may not import the lab.

## 3. Decisions

Taken by the owner, in the Mythic+ opening design:

- The lab's look, for the Mythic+ pages, before their opening is built.
- The target: one real run page, its content untouched, under a stylesheet written after the
  lab's.
- A tooltip's panel in the page's own colour, with a border and a shadow, and not inverted against
  the page as the lab's is.

Taken by the owner on this design, on 2026-12-25:

- **The lab's tooltip engine, for both stacks**: one panel per subject, shown by the script (§6),
  in place of the engine with no script he had chosen. He was shown both on the preview, on the
  same real pages, with what each hover took (§2), and what is given up (§6.5): a tooltip of the
  core no longer opens without the script.
- **The panel set at the pointer**, as the lab does today, asked apart from the engine and
  answered apart (§6.3).
- **Every page of the core takes the look in this slice**: run, raid, night, progression and
  character. They share one stylesheet (§2): leaving the raid pages as they are would have meant
  keeping a second one for them.
- **The core's pages follow the system's light or dark theme**, as the lab's do (§5.3).
- **Ours in the lab's pink and the references in the lab's blue**, on every page (§5.3).
- **A badge is the lab's pill in the colour of its level**, on every page, the lab's included
  (§5.3).
- **The panel in the page's own colour on the lab's pages too.** He had taken it for the Mythic+
  pages; one rule draws every page's panel (§5.2), so the plan of the first slice asked it by
  itself, and he took it for all.

Proposed here, each his to confirm (§11):

- **One stylesheet of tokens and common parts**, which both stacks include, and each stack's own
  sheets after it (§5).
- **The macros are not shared** (§7).

## 4. Where the base lives

A new folder, `src/wowperf/adapters/render/base/`, holds what both stacks include: `base.css` and
`tips.js`. Nothing else goes there.

- The core's environment (`adapters/render/html.py:34`) and the lab's (`lab/pages/render.py:34`)
  each gain one loader for it, under the prefix `base/`, so that a page writes
  `{% include "base/base.css" %}`. The lab's already chains loaders, for its mechanics.
- The lab reads from the core, as it does today for `CdnIcons`. The core reads nothing of the lab.
  `tests/test_boundaries.py` sees Python imports only, so a test is added that reads every
  `{% include %}` and `{% import %}` of both stacks: the core's name no file of the lab, and the
  lab's name nothing of the core but `base/`.
- `gate.yml` gains the folder in its list, or the wheel could ship without it and no test would
  say.

## 5. The stylesheet

### 5.1 Tokens

One palette, the lab's: its names, its values, its `light-dark()` pairs. It is in `base.css`.

The core keeps its own names as a second layer, declared in its own sheet from the palette. They
are roles where the lab's are hues, and a drawing that asks for `--ours` should not have to know
which hue that is this season.

| The core's role | Becomes |
| --- | --- |
| `--page`, `--card` | `--bg` |
| `--ink-dim`, `--ink-faint` | `--ink2` |
| `--ours` | `--n1`, the lab's hue for our latest night |
| `--theirs` | `--kr`, the lab's hue for the kills of other guilds |
| `--extra` | `--k4` |
| `--hit` | `--bad` |
| `--done` | `--k7` |
| `--cooldown` | a grey of its own, light and dark |
| `--badge-measured`, `--badge-derived`, `--badge-inferred` | `--good`, `--k1`, `--k4` |
| `--class-*` | as they are: the game's class colours |

The three `--badge-*` roles colour the badges' word and outline (§5.3), and the stylesheet uses
them a dozen times outside the badges, for a health reading, a heal's row, a kill's mark, a
defensive's window. Their names say less than they do; renaming them is not this slice's work.

This is the layer the target preview laid over the page, a dozen declarations, and it changed no
markup and no Python.

### 5.2 What goes in the base, and what stays

In `base.css`, taken from `theme.css`: the palette and the theme switch, the reset and the body,
the headings, `.card`, `.badge`, `.sub`, `.note`, `.legend` and its swatch, the key-figure tiles
(`.figs`, `.fig1`), the bare table rules with `.num` and the dimmed zero, the chip (`.ch`), the
dotted host of a tooltip (`.q`) and the tooltip's panel (`.tipc`).

Each stack keeps what only it draws. The lab: its bands, its timeline rows, the death classes'
hues, the boss page's charts, the nights' tones. The core: the findings grid, the tabs, the death
recap, a player's timeline, the comparison rows, the damage grid, the pace chart.

Where a name exists in both, the core's rule goes and the base's is the rule. The core's four
table families then stand on the bare table rules and keep only what differs: a verdict's weight,
a tinted cell. The plan reads each family against the bare rules before it deletes a line, since a
rule meant for the lab's tables, every other row shaded, now reaches the death recap's rows too.

### 5.3 What the look changes, beyond colours

The target preview showed four things and left them to this design.

- **A light theme**, taken by the owner on 2026-12-25. The core's pages follow the system, as the
  lab's do. The drawings follow by themselves (§2). The class swatches do not: `--class-priest` is
  white. A swatch gets a thin outline in `--rule`, in both themes. Not drawn on the preview, and
  he was told so, and that the light theme had been looked at on two tabs only (§8): the plan of
  the second slice (§9) looks at every tab of the five pages in both themes before it is done.
- **What a colour means**, taken by the owner on 2026-12-25. Ours is the lab's pink, the
  references the lab's blue, on every page of the repository. The core drew us in blue and the
  references in grey.
- **The badges**, taken by the owner on 2026-12-25 among three drawn on the preview: the lab's
  outlined pill, with its word and its outline in the colour of its level, on every page of the
  repository. The core's filled block goes; the lab's grey pill gains the colour. A run page
  holds 330 badges, 166 of them `inferred`: the level is read at a glance, without reading the
  word. What it takes:
  - the classes `badge-measured` and its two siblings stay in the core's markup, where tests read
    them, and the lab's `badge` macro (`kit.html.j2:3`) writes the same class, one line;
  - the three colours are the roles of §5.1, `--good`, `--k1` and `--k4`;
  - `--good` and `--k4`, a green and an amber, read poorly as a word on a white page: the preview
    draws a darker one of each in the light theme, `#08801c` and `#9a6700`. Chosen while drawing,
    looked at on one card, not asked;
  - `--k1`, the blue, was too pale as well, 4.1 to 1 on white where small text needs 4.5: the badge
    takes `#1a66bd` in the light theme, 5.7 to 1. Chosen by the owner on 2026-12-25, on a preview
    of both blues. `--k1` itself does not move, so what is drawn with it keeps its hue;
  - the preview draws the coloured pill on the lab's night page too, its level read from the
    badge's word: 741 badges, 413 `dérivé`, 213 `déduit`, 115 `mesuré`;
  - the lab has a fourth word, `exploratoire`, that the core has not: it stays grey, a level with
    no tested figure behind it should not be the one that draws the eye. Proposed here, not asked.
- **No structure changes.** A tab that is a wall of cards stays one. That is slices 1 to 4.

### 5.4 What it does to the tests

- The five golden pages are written again, once per plan of §9, and their diff is read: it must
  hold the `<style>` element and the tooltips' markup and nothing else.
- The core night page's budget has 3,683 bytes to spare, and the stylesheet and the tooltips both
  count in it. The plan measures the page before and after. If it passes the budget, the owner
  says whether the budget moves; it is not moved in passing.
- Some tests read the stylesheet's own text: `test_html_invariants.py:1420` (the prose measure),
  `test_html_sections.py:532`, `:552` and `:555` (the pinned curve, its dashes, a reading's fill).
  The plan lists every such test before it moves a rule. Each either still holds or is changed
  with the rule it guards named in the commit.
- The lab's tests that read `theme.css` and `tips.js` beside `render.py` follow the files. Its
  pages are rendered before and after from the real nights under `lab-data/`, offline: outside the
  `<style>` and `<script>` elements, and the class each badge gains (§5.3), the bytes are the
  same.

## 6. The tooltip engine

### 6.1 Four engines

| | Panels | Shown by | Set by | What it cannot do |
| --- | --- | --- | --- | --- |
| The core's | a copy in each word | CSS | CSS, above the word's left edge | share a panel; turn at the window's edge |
| The lab's | one per subject | the script | the script, at the pointer | work without the script |
| The owner's first choice | one per subject | CSS, one rule per panel | CSS anchor positioning | stay fast on a large page (§2) |
| The browser's own | one per subject | `interestfor` | CSS anchor positioning | work outside Chromium, or on anything but a link or a button |

### 6.2 Why not the one he had chosen

On a run page it costs 15 ms a hover, which nobody feels. On a lab night page it costs half a
second, and on a raid page of the core more. The pages that need shared panels most are the ones
it is slowest on. The measure came after his word: he chose on a page of a dozen panels. The
Mythic+ opening design records that word as a lean; he held it as settled, and said so on
2026-12-25 when this design reopened it. He asked to see both cases, tried them on the preview,
and took the engine of §6.3.

The browser's own way would cost nothing and is not a base: one engine of three has it.

### 6.3 The engine taken

The lab's, for both stacks: a panel per subject, `<div class="tipc" id="…" role="tooltip" hidden>`,
in one block at the foot of the page; a host names its panel by `data-tip`; the script shows the
panel of the innermost host under the pointer or under the keyboard's focus, and hides it on
leaving and on Escape. It is `tips.js` as it stands, moved to `base/`, with the panel drawn as the
owner asked (§3).

**Where the panel is set**: at the pointer, taken by the owner on 2026-12-25. The preview shows
both ways:

| | At the pointer, as the lab does today | Beside the word |
| --- | --- | --- |
| How | the script writes the pointer's position, and CSS keeps the panel inside the window | the script marks the word, CSS anchor positioning sets the panel |
| Browsers | any | Chrome 125, Safari 26, Firefox 147; elsewhere the panel sits at the foot of the window |
| A word | follows the pointer over it | stays above it |
| A whole row, a bar | at the pointer | at the row's left edge: 600 px from the pointer on a row of the lab night page |
| A drawing's shape | at the pointer | not tried: an SVG shape may not be a thing a panel can be tied to |
| On keyboard focus | at the foot of the window | beside the word |

This design recommended **at the pointer**, and he took it. It is one way for a word, a row and a
drawing; it asks nothing of the browser; and it is code the lab runs on every page and tests
today. What it loses is a panel that holds still while the pointer moves over a word. CSS anchor
positioning is therefore not used, and the browsers' versions of §2 bind nothing.

Neither way measures the page: the pointer's position comes with the event, and the ban on
`getBoundingClientRect`, `offsetLeft` and `getComputedStyle` (`tests/lab/page_rules.py:10`) holds
for both stacks.

### 6.4 What changes in the core

- `tip` (`_macros.html.j2:47`) writes a panel once, at the foot of the page; `ability` and the
  rows of a player's timeline name it by `data-tip`. A panel's role becomes `tooltip`.
- **A panel has an id, and two hosts that state the same thing share it.** On the real pages that
  takes 140 panels to 100, 2,055 to 1,590 and 743 to 454 (§2): the core's panels are mostly a
  row's own figures, so the gain is small. The gain that counts is the next slices': a tooltip on
  every name of a spell costs one panel, however often the page names it. Where the ids come from,
  the builder or the template, is the plan's to say; the adapter decides nothing today and should
  not start.
- The page's one script holds `report.js.j2` and `tips.js`, as the night page's already holds two.
- The SVG `<title>` of the drawings stays. Making a drawing's shape a host is possible with the
  pointer and is not in this slice.

### 6.5 What is given up

**A tooltip no longer opens without the script.** The Mythic+ opening design took the opposite as
a decision, « the core's tooltips keep working without the script », and the owner confirmed it
with that document. This design asked him to reverse it, on the measure of §2, and he did on
2026-12-25, with the cost below in front of him.

What that costs in practice: the script is inline in the page, so it runs wherever the page opens.
Without it the core's page already loses its tabs, and shows every panel one under the other; it
would then also lose its hover panels. Every figure a panel states is one the builder wrote, as
today: a panel is markup, and the script writes none.

### 6.6 What it leaves to the next slices

- **Two panels for one word**, a spell's and a hit's (Mythic+ opening design §12, 11). The engine
  shows one panel per host, the innermost's. Slice 4 says whether a hit's panel holds the spell's
  lines or the engine learns a second attribute.
- **A tooltip on every spell and monster** (§12, 7 there). The engine makes it cheap. What it would
  say on a page that holds no knowledge of an encounter is not designed here: a panel that repeats
  the name it sits on says nothing. Slices 2 and 4 give a name its panel where the page has
  figures about it.

## 7. The macros stay apart

Of the 45 macros of `lab/pages/kit.html.j2`, 22 hold French words and 13 more print some through a
macro they call. Ten are free of any language: `ask`, `value`, `only`, `icon`, `spell`, `chip`,
`tip`, `mark`, `night_label`, `line_chart`. The core needs two of those, `tip` and `ask`, each one
line, and writes them in its own `_macros.html.j2` against the same classes.

The stylesheet and the script hold the rules; a macro of one line holds none. If the language
question (#99) is settled so that the pages share their words, sharing the kit is worth asking
again.

The two stacks also address an icon in two ways, a rule per ability in the core and an address at
each use in the lab. That is not unified here.

## 8. The preview

Six throwaway pages under `out/base-preview/`, git-ignored, built from the real pages of §2 with
their content untouched: `run.html`, `raid.html`, `night.html`, `progression.html`,
`character.html` and `lab-night.html`. They hold real names and stay local.

- On a page of the core: the look, by the layer of §5.1 and the rules the owner already saw, over
  the page's own stylesheet; a switch back to the page as it is; a switch of theme; and four
  engines: the one proposed with its panel at the pointer, the same with its panel beside the
  word, the one the owner chose, with no script and a rule per panel, and the page's own. The
  shared panels are made in the browser from the page's copies.
- On the lab's page: the first three engines, and the panel in the page's colour or inverted.
- On every page, a meter beside the switches states what the last hover took.

Checked, in the app's Chromium, with events sent by a script: every page loads with no error. On
the run page's Deaths tab, its event lists opened, each of the 100 hosts shown opens its panel in
both ways, inside the window. On the lab's page, 409 hosts taken evenly from the 817 shown do the
same. A panel closes on leaving. On a wide row of the lab's page the two ways set the panel 600 px
apart. The raid, night and character pages were looked at under the look, in the dark theme.

A host inside a closed `<details>` is not shown, and CSS anchor positioning cannot tie a panel to
it: the panel then lands where it sits in the page, far below. No reader can hover such a host, so
it is no defect, but a test that hovers one by script reads it as one. The first run here did.

What the preview is not: `base.css`. It is a stylesheet laid over the old one, so it shows the
look and not the file. The light theme was looked at on two tabs, the run page's Players and the
raid page's Damage. The pages of the core
are months old, and a page rendered today may hold sections these do not.

## 9. Slices

Three plans, three pull requests, in this order.

1. **The base, and the lab on it.** `base.css` taken out of `theme.css`, `tips.js` moved, the
   loaders, the boundary test, the gate. No page of the core changes. The lab's pages are the same
   outside their `<style>` and `<script>` (§5.4).
2. **The core's pages on the base.** The role layer, the common parts, the light theme, the
   swatches' outline. The golden pages once.
3. **The core's tooltips on the engine.** The panels at the foot of the page, the script, the
   rules of §10. The golden pages once more.

Slices 1 to 4 of the Mythic+ opening design write their templates after the second.

## 10. Rules this amends

- CLAUDE.md, the table of the lab component, the row « The page's script »: the core's column
  becomes what the lab's says of tooltips, « shows, hides and positions pre-rendered tooltips,
  which start hidden », and keeps « the page hides nothing else before it runs ».
- `test_the_page_hides_nothing_before_the_script_runs`: the bare `.tip` rule goes from its list,
  and the `hidden` attribute is allowed on a tooltip's panel and nowhere else.
- `tests/lab/page_rules.py`: its note that the core's tooltips need no script goes.
- The Mythic+ opening design, §3 and §12, 4: the decision that the core's tooltips work without
  the script, and the lean to the engine without one. Both carry a note pointing here since the
  owner's answer of 2026-12-25.

Nothing else moves: one inline script, no fetch, no text written, no position measured, icons from
one host.

## 11. Waiting on the owner

1. **The engine**: answered on 2026-12-25, the lab's, one panel per subject shown by the script,
   and with it the reversal of §6.5.
2. **Where a panel is set**: answered on 2026-12-25, at the pointer, as the lab does today.
3. **Every page of the core in this slice**: answered on 2026-12-25, all five.
4. **A light theme for the core's pages**: answered on 2026-12-25, they follow the system, as the
   lab's do.
5. **Ours in pink and the references in blue**, on the core's pages as on the lab's: answered on
   2026-12-25, yes. The target preview drew it, and he had not been asked it by itself.
6. **The badges** (§5.3): answered on 2026-12-25, the lab's pill in the colour of its level, on
   the core's pages and the lab's. The target preview had drawn the grey pill; shown the three
   side by side, he took the coloured one. Still his to say: the lab's `exploratoire` badge left
   grey, and the darker green and amber of the light theme.
7. **The core night page's budget**, only if the plan's measure passes it.
8. **The lab's panel**, raised by the plan of the first slice: answered on 2026-12-25, in the
   page's own colour as on every page (§3).

## 12. Testing, and the look at real pages

- Test first, at the three levels this repository asks for. The fixtures use the sanctioned names
  only.
- No judgement is added, so no state needs its distribution. Each plan still renders real pages
  from what is already in the cache and in the lab's store, and reports per page: its weight
  before and after, its hosts, its panels.
- The engine's own tests come with it from the lab: the calls the script may not make, the strings
  that keep a panel inside the window.
- The pages are looked at, in both themes, at 1280 pixels wide and narrower, in more than one
  browser: the look and the engine have been seen in one Chromium.
- A hover is timed on the largest real page of each stack, as §2 timed it. A design that was
  chosen on a page of a dozen panels is why.

## 13. Not checked

- What `base.css` weighs against the two stylesheets of today, and whether the core night page
  stays under its budget.
- Whether the bare table rules suit each of the core's four table families (§5.2).
- The light theme beyond the two tabs of §8, and the class swatches on a light page.
- Whether a panel can be tied to an SVG shape by CSS anchor positioning.
- What the engine proposed costs on a page of the core, beyond the one hover of §2 on the raid
  page.
- A hover's cost beyond one word a page: the first two measures stand a class or a script's
  events for the pointer, and the third moved a real pointer once or twice.
- The engines on the raid and night pages of the core, beyond their loading and their counts.
- Any browser but the app's Chromium. The versions of §2 were read, not tried.
- No test was run for this design, and nothing was fetched.
