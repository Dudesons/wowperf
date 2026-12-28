# One death card for both stacks: its rules, the core's card, the lab's card

Date: 2026-12-26. Status: the six choices of §3 were confirmed by the owner on 2026-12-26. Built:
pull requests #133 (the rules), #138 (the core's card) and #144 (the lab's card).

This is slice 4 of `2026-12-24-mplus-opening-design.md`, which asked for it to be designed
first (§10, item 4). That design's §4.4 says what the card holds and stays the authority on
it. This one says how it is built, and settles what §4.4, §12 (items 5, 9, 10 and 11) and §14
left open. Where the two differ, this one is the later.

It also amends `2026-12-24-lab-death-cards-design.md` (the lab's curve and its method note)
and `2026-09-07-death-recap-design.md` (the core's dashed line).

## 1. The question

The card is decided. Three things were not:

- whether the core can give the rows the lab builds, and where the rules live so that both
  stacks read one;
- what the core's curve is made of, and why it once ended well above nothing;
- what the card costs a lab night page, in bytes and in tooltips.

## 2. What was read and measured

All of it on 2026-12-26, offline. Nothing was fetched.

### 2.1 The two cards today

| Part | The core (`domain/analysis/recap.py`, `domain/report/deaths.py`) | The lab (`lab/cards.py`, `lab/card_rows.py`) |
| --- | --- | --- |
| The window | the ten seconds before the death (`RUN_UP_SECONDS`, `domain/analysis/defensives.py`) | the same ten seconds, cut at the player's previous death |
| A death's kind | not on any page; `read_deaths` takes a raid pull only | stored at load from the core's `read_deaths`, plus the lab's own fall |
| A burst's speed | none | an SQL view, `death_speed` (`lab/views.py`) |
| What hit, by ability | none | `_rows`, pure Python over the card's hits |
| The life the log states | at the player's own casts | on each hit taken, after the hit |
| Between two readings | arithmetic: a hit taken off, a heal added | nothing: the line joins the readings |
| The line | dashed, stepped, with ringed dots at the readings | solid, sloped, no dots |
| Events listed | hits, shield soaks, heals, and a press of an own defensive whose aura the log shows | hits only |
| A hit's own figures | in the row's tooltip (`domain/report/tooltip.py`, `hit_tooltip`) | not shown |
| A row and the curve | hovering a row lights its moment and a press's window, by script | none |
| The curve pinned | yes, while its card's events scroll | no |
| A link to one card | none: `DeathCard.slug` is not written as an id | yes, `#mort-<key>` |

`death_kinds.py` holds the lines the kinds are drawn at (`ONE_HIT_SHARE`, `WINDOW_MS`,
`WINDOW_SHARE`) and `kind_of`, which needs a killing hit, the damage of the last three seconds
and a maximum life. `read_deaths` wraps them for a `LoadedEncounter` and reads the wipe call, so
a key cannot go through it. The line at one second is the lab's alone (`FAST_TENTHS`,
`lab/death_classes.py`).

### 2.2 Whose life a hit states, and when

The core's damage-taken request does not ask for the players' resources; the lab's does
(`DAMAGE_TAKEN_POSITIONS_QUERY`). So no hit the core reads states a life: 224,915 hits on
players over the 32 keys in the cache, none with one.

The `wcl-api` skill records that a hit's stated life was never checked to be the victim's. It
was checked here, on our own 137 raid pulls in the lab's raw store, read-only:

- Every hit that took something states a life: 824,846 of 824,846.
- Beside the same player's own cast within 100 ms and no other hit between, the maximum life is
  the same in 90,812 of 91,404 pairs, and never the same as another player's nearest reading.
- It is the life after the hit. Of 11,767 pairs of consecutive hits with the healing stored and
  none between, 11,186 fit that reading alone and 15 the other.
- 2,193 of the 2,222 hits that state an overkill state a life of nothing.

What that leaves for a curve, in the ten seconds before a death:

| | Deaths | Readings from own casts, median | Deaths with at least two | Deaths with none |
| --- | --- | --- | --- | --- |
| Keys, in the cache | 111 | 9 | 110 | 1 |
| Our raid pulls, in the lab | 2,587 | 6 | 2,054 | 366 |
| Our raid pulls, from the hits | 2,587 | 23 | 2,578 | 1 |

On a key the player's own casts feed the curve. On a raid pull they leave one death in seven
with no reading, and the hits fill it.

Whether a key's hits state a life when asked was not measured: no such answer is on disk, and
the skill's reading of 2026-09-06 (21 of 22 hits without one) is not reconciled with the raid's.

### 2.3 Why the core's curve ended above nothing

`with_health` (`recap.py`) lets the running life go below nothing and takes no account of the
death. An earlier blow takes it under zero, a heal is added from there up, the last blow takes
less than the heal gave, and the line is carried to the right edge at that value. Read in the
code, and the same sequence the opening design saw on a real card (its §14).

### 2.4 What the card weighs on a lab night page

Estimated, not rendered: the hundred counted deaths of the preview's night, with typical markup
for each row, panel and moment.

- 4,846 rows once heals are grouped: 47 a death at the median, 22 to 80.
- Rows about 1.2 MB, one panel a row about 0.9 MB, one hover point a row about 0.3 MB.
- So about 2.5 MB more on a page of 1.5 to 2.8 MB today.

A first cut gave each distinct instant its own panel, 8,670 of them, and came to 3.5 MB: the
moments of the curve are the rows, not the instants.

### 2.5 One host, several panels

A throwaway page tried it: a host names several panels, the script shows them in the order
named, inside one fixed box that it places as it places one panel today. The box stayed inside
the window at its four corners, and at the foot of the window under the keyboard. Nothing is
measured and no text is written.

## 3. Decisions

The owner's, 2026-12-26, each put to him with what it changes:

1. **The death is a reading.** The line ends at nothing, and never goes under it.
2. **No life read from the hits on the core's pages, in this slice.** It would change the
   core's request, so the damage taken of every run already analysed would be fetched again,
   and it needs a paid probe on a key first. A key's curve does not need it (§2.2). The core's
   raid pages do without it, as today.
3. **One host may name several panels.** A hit's figures above, what the spell does below. The
   same panels serve the row and the curve.
4. **The lab's night page stays one file**, about twice its weight, under a budget measured when
   it is built and held by a test.
5. **« What hit » is left off a card where one ability alone hit**, on the core's pages; and the
   tooltip of a run of heals lists each heal with who cast it.
6. **The English words**: « Lethal mechanic », « One-shot », « In under 1 s », « In 1 to 3 s »,
   « In over 3 s », « Not judged »; a speed reads « 4 hits in 1.2 s ».

What follows without a choice:

- **Three pull requests**, taken by the owner the same day: the rules (§4), the core's card
  (§5), the lab's card (§6). The opening design had two.
- **The trimmed card of the core's night page is untouched.** Its budget is 101,000 bytes and
  the golden page weighs 100,274. The common card is the full card: a key, a raid pull, and a
  night's pull read with `--deep`.
- **The fall stays the lab's.** It reads positions the core does not fetch. On a core page a
  death with no killing blow is « Not judged ».
- **The templates stay two**, as the opening design's §7 says. What is shared is every rule and
  every number.

## 4. The rules, in the core's domain

The first pull request. Nothing a reader sees changes: the lab's pages are the same byte for
byte, and its database is not touched.

### 4.1 Judging one death

`read_deaths` judges each death inside its loop. That body becomes a function of its own, which
takes the hits on the players, the health readings and one death, and gives the kind, the
maximum life, the killing hit and the damage of the last three seconds. `read_deaths` calls it,
and so does the core's card for a key, which has no wipe call to read.

### 4.2 The speed, and the class

One function gives how long the last of a life took and in how many hits. It is the lab's view,
rule for rule:

- it reads the hits on the player back from the death, at most sixty seconds and never past the
  player's previous death;
- a hit counts if it took health or a shield;
- it stops at the first hit that brings the sum, shields included and overkill left out, to
  `WINDOW_SHARE` of the maximum life;
- the time is from that hit to the death; where the sum is never reached there is no speed;
- only a burst or an attrition has one.

The class of a death is then the lab's `death_class`: a burst is under a second or one to three
by its time rounded to a tenth, an attrition is over three. The line at a second and that
rounding move to the core. The lab keeps its mapping of its own kinds, the fall among them, and
its French words.

### 4.3 What hit

The lab's `_rows` becomes a core function that returns numbers and no words: for each ability,
how many hits, the largest, what they took over the window, and what they took among the last
hits, each as a share of the maximum life; the abilities under one hundredth of a life are
counted and not listed. The order is the lab's: what took most of the end first, then what took
most. Which hits are « the end » is the lab's `_last_hits`, moved with it: the hits the speed
counts, or the killing blow alone for a lethal mechanic and a one-shot.

### 4.4 What the lab does in this pull request

`lab/cards.py` calls the core for the rows and writes them in French as today.
`lab/death_classes.py` reads the line at a second from the core. The SQL view stays until the
third pull request, since replacing it changes a table (§6.1). Until then the rule exists
twice, and a test holds the two equal on the lab's test nights: the same time and the same
count for every death the view has a row for, and no speed where it has none.

## 5. The card on the core's pages

The second pull request: `_deaths.html.j2`, which a key's page, a raid pull's page and a
night's deep pull all draw. The trimmed card keeps its own branch of the template.

### 5.1 The header and the sentence

The header gains the class in its colour and the speed, in the words of §3. The sentence under
it is the lab's, in English: the first life the log states and when, what the killing blow took,
the life taken over the window with shields, the healing and the shields received.

### 5.2 The curve

- **Readings.** The player's own casts, as today. Each is a dot and keeps its `measured` badge.
- **The walk between them.** A hit takes what reached health and a heal adds what landed, as
  today, with two changes: the life never goes under nothing, and the death is a reading. From
  the killing blow on, the life is nothing, whatever heal is logged between the blow and the
  death. Where the killing blow states an overkill, what it took from health is the life that
  was left, and the line is set to it at the blow.
- **A reading after a hit.** The walk also takes a life stated after a hit, which replaces the
  arithmetic for that hit. The core has none to give it (§3, 2); the lab does (§6.3). It is one
  walk for both.
- **The line** is solid, stepped, and `derived`. The dots tell stated from computed, and the
  legend says so.
- **From the lab**: an icon on a hit that took a fair share of a life (`MARKED_PERCENT`), and
  the shaded zone of the last hits, those the speed counts.
- **Kept from the core**: the bar under the curve for the window an own defensive's aura
  covered, and the pin, from the first row of the events to the last.

### 5.3 What hit

The table of §4.3, under the curve: the ability, its hits, the largest, the life taken over the
window, and of which at the end. Left off where one ability alone hit.

### 5.4 The events

One row per hit and per press, and one row per run of heals and shield soaks between two of
those, naming its three largest; a run of one is that heal's own row. A heal that healed nothing
is not listed and is counted under the list. A press is listed as today: an own defensive whose
aura the log shows.

Each row has one panel:

| Row | Its panel |
| --- | --- |
| A hit | how long before the death and the life after it; struck for, mitigated, absorbed, reached health, overkill, area, periodic, as `hit_tooltip` gives them today |
| A run of heals | each heal and each soak, with its amount and who cast it |
| A press | as today |

### 5.5 Hovering and clicking

- Each row has a point on the curve at its moment. Hovering the point shows the row's panel;
  rows of the same instant share a point that names each of their panels.
- A click on the point is a link to the row. The script opens the folded list if it is closed
  and marks the row: showing and highlighting, which it may do.
- The other way stays: a row lights its point, and a press its window.

### 5.6 The tooltip engine

`base/tips.js` and `base.css`, so every page of both stacks:

- every panel of a page sits in one box; the box is what the script places, and a panel is in
  the flow inside it;
- `data-tip` names one panel or several, separated by a space; the script shows them in that
  order;
- nothing else changes: the pointer, the keyboard, Escape.

The lab's pages change by that box alone in this pull request. Its test that the names and the
panels are the same two sets becomes: every name is a panel, and every panel is named.

### 5.7 The rest of the card

As the opening design's §4.4 has it: the defensives as chips grouped by state with their detail
kept, the other healers, how the player came back, and the death-cost findings under the cards.

### 5.8 The deaths on the aligned timeline

A key's Summary draws its pulls on the aligned timeline. Each death of the run gains a mark on
the run's own track at its moment, in its class's colour, linked to its card: the card's `slug` becomes its id, and the link opens the
Deaths tab as any link to a finding does. The model of the timeline has no mark today, and the
builder reads no death.

## 6. The card on a lab night page

The third pull request. It fetches nothing.

### 6.1 What is stored

- `death_kinds` gains the speed's two columns, written at load by the core's function. The view
  `death_speed` goes, and `death_detail` reads the columns. Its readers are unchanged.
- A table for the other healers at each death, filled at load from the core's `healer_side`,
  which `judge_pull` already holds every input of.

A table changes shape, so `SCHEMA_VERSION` goes from 8 to 9. The lab refuses a database of
another version and does not migrate it: the file is deleted and `lab load --all` rebuilds it
from the raw store, offline. The last such reload took 26 minutes. Deleting the file is the
owner's to do or to allow.

### 6.2 The rows a card reads

- Hits: as today, with what each struck for, what was mitigated, absorbed and overkilled, and
  its two flags, which `damage_taken` already holds.
- Heals and soaks: the `healing` rows of the window on the dying player, in the order of their
  time and then their sequence. The rows that only say a buff ended are left out.
- Presses: the player's own defensives among `casts`.

The kills of other guilds have no healing stored and no card, as today.

### 6.3 The curve

The lab passes the core's walk each hit's stated life as a reading after that hit. The dots are
those readings and keep `mesuré`; the line between them is the walk, heals included, stepped,
and `dérivé`. The method note's sentence that nothing is computed between two readings is
rewritten to say what is: each hit taken off and each heal added, and the stated life winning
wherever there is one.

The curve is pinned, hovered and clicked as the core's is (§5.5). The lab's own script gains the
opening of the list and the marking of the row.

### 6.4 The other healers

The table of the opening design's §4.4, in French: one row per other healer, alive or dead, the
casts of the window, those aimed at the dying player and how long before the death the last one
was, where the others were aimed, and the group healing cooldowns read ready or pressed as
chips, the rest counted.

### 6.5 A hit's figures

A hit's row names two panels: its own, then the spell's (§5.6). The spell's panel is written
once, as today.

### 6.6 The weight

The plan renders one real night before it fixes anything and reports the page's bytes. The test
then holds a budget set just above the heaviest of our nights, as the core's night page has one.
If a night passes 6 MB, the plan stops and the owner is asked: the other way is the deaths in a
file of their own, which he set aside on 2026-12-26.

One lever is known and not taken here: the lab writes an icon's address on each use, where the
core writes a class. It is taken only if the budget needs it.

> **To be amended once built.** The owner was asked on 2026-12-28 and accepts a heavier page: with the
> timeline a night passes 6 MB, up to 20 MB. `docs/plans/2026-12-28-lab-damage-timeline-design.md`
> §9 sets its budget.

## 7. What this leaves out

- The life read from the hits on the core's pages (§3, 2). A probe on one key would say whether
  the log gives it there; it spends quota and is the owner's to allow.
- A tooltip on every spell of a core page that says what the spell does (the opening design's
  §12, 7).
- The pages' language (issue 99). A specialisation on the healers' table is written as the log
  gives it.
- The lab's « What hit » on a card where one ability alone hit: it stays as it is.

## 8. Rules this amends

- `tests/adapters/render/test_html_sections.py` pins the dashed line and its ringed dots: it
  pins the solid line and the dots instead.
- The lab's test on the set of tooltip names (§5.6).
- `lab/pages/deaths.html.j2`, the method note (§6.3), and the tests that read its words.
- `SCHEMA_VERSION`'s own note, for version 9.
- `.claude/skills/wcl-api/SKILL.md`: a dated row for §2.2, that a hit's stated life is the
  victim's, after the hit, on raid pulls.
- CLAUDE.md, where it describes a death card on each stack.

No rule on what a page's script may do is amended: it shows, hides, highlights and places.

## 9. Testing, and the live runs

- Test first, at the three levels. The fixtures use the sanctioned names only.
- **The rules** (§4): each line of the speed has a test that fails for its own reason: the
  sixty seconds, the previous death, a hit that took nothing, the share never reached. The
  equivalence test of §4.4 runs on the lab's test nights. The real pages of our nights, written
  again to a scratch folder, are compared byte for byte with those in place.
- **The core's card** (§5): the walk has a test for each of its two changes and for a reading
  after a hit. It is then run on keys already in the cache, a point each, and on one raid pull
  in the cache. The report says how often each class occurred on keys, where `death_kinds` has
  never been run; a class that never occurs is a defect. It also says how many cards drew
  « What hit », how many rows a card lists, and how many deaths ended with the line at nothing
  before the killing blow.
- **The lab's card** (§6): after the reload, the report says how often each state of the
  healers' table occurred, and each night page's bytes against the budget.
- The pin, the hover, the click and a row lighting its point are checked on a page, at 1280
  pixels, dark and light.

## 10. Waiting on the owner

- His reading of this document.
- Deleting the lab's database and reloading it, when the third pull request is built (§6.1).
- Nothing else: every choice of §3 is his and is made.

## 11. Not checked

- How the core's ten seconds and the lab's, cut at the previous death, differ on a real card.
- Whether the core's stepped line and the lab's readings agree: the walk has not been run on a
  lab death. Where a stated life and the arithmetic differ by much, the plan reports how often.
- What the lab's night page weighs once rendered (§2.4 is an estimate).
- Whether a link to a row inside a folded list opens it by itself in the browsers we read with.
  The script opens it.
- Where the classes' colours live today, and whether the core's stylesheet can name them.
- The speed's view counts a death's hits over sixty seconds and a card shows ten: the shaded
  zone is cut at the card's edge today, and stays so.
- The reading of the core's templates, script and tests in §2.1 is an agent's, re-read here
  only where this design quotes a rule. The plan reads them again.
- The trial of §2.5 was looked at in one Chromium, the app's own pane.
- No test was run for this design.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `common-death-card-1-rules` plan (pull request #133): "Conflicts found"

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why. None changes what a page shows.

1. **Amounts, not shares.** Design §4.3 has the core's rows « each as a share of the maximum life ». The plan returns what each ability took, in health and shields, and leaves the division to the page: the lab divides as it does today, `percent(100 * total / life)`, so its figures are the same to the last bit, which is what keeps its pages byte for byte. The life is still an argument, since the line under which an ability is not listed is a share of it.
2. **`last_of_life` has no caller under `src/` in this pull request.** The view stays (design §4.4), so the lab does not call it yet, and the core's card is the second pull request. Its callers here are its own tests and the lab's equality tests. It is in this pull request because the design puts the rules first and holds them equal to the view before anything is drawn from them.
3. **The previous death is an argument.** The function is given one death, so it cannot know the player's earlier ones. The caller passes the time of the player's previous death in the same fight, of any kind and counted or not, which is what the view's `lag(ts)` reads. On a key, the second pull request passes it from the run's deaths.
4. **Two hits at one instant.** The view orders them by `seq`, the stream's own order. A core event has no `seq`: the function sorts by time alone, which keeps the order it was given among hits at one instant, and reads from the end. The caller must pass the hits in the stream's order, which is how every loader holds them.
5. **Two enumerations of the class**, as there are two of the kind (`DeathKind`, `LabKind`): the core's has six, the lab's has the fall as well and keeps its French. The lab's `death_class` answers the fall itself and asks the core for every other kind, by value. `BY_KIND` goes, since the core's function is that mapping.
6. **Where the equality is held.** Design §4.4 says « on the lab's test nights ». The lab has one loaded test pull, with one death. The plan holds the equality in two places: inside the helper every test of the view's speed reads through, so each of its eight tests, nine cases in all, is read by both rules and fails where they differ; and on the loaded fixture pull, at the window's edge on both sides. A helper of its own, `tests/lab/speeds.py`, reads both, and hands the function every hit of the pull, on any player and with its overkill, so that what the function must leave out is there to be left out.
7. **`LISTED_PERCENT` moves to the core** with the rule that reads it. `lab/cards.py` imports it for its own `CARD_RULES`; the two lab tests that name it import it from the core, since mypy refuses a name a module does not export itself.
8. **The raider's page is not written the same twice, today.** Found by the comparison: with unchanged code, eleven writes of one raider's page gave ten different files. They hold the same 180 tooltip panels and the same page around them; only the order of the panels changes from a write to the next, a fixed hash seed or not. It is older than this work and is not fixed here: it is issue #131. Task 4 compares that page with its panels sorted, and every other page byte for byte.
9. **Nothing is said in CLAUDE.md or a skill.** No command, page or rule they describe changes. The card's description moves with the second and third pull requests (design §8).

### The `common-death-card-2-core-card` plan (pull request #138): "Conflicts found"

Each is a place where the design, the brief of the trial and the code disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **The lab already writes one box.** `night.html.j2`, `boss.html.j2` and `player.html.j2` of the lab hold their panels in one `<div class="tips">` today; only the core's `_tips.html.j2` does not. No source file of the lab changes. Its tests change: the rule that the names and the panels are the same two sets becomes `assert_every_tooltip_is_named` in `tests/lab/page_rules.py`, which reads each word of every `data-tip` (design §5.6).
2. **No pinned page drew a health curve or a full card.** `minimal.html` has no reading, `raid.html` had no event in its window and `night.html` is trimmed. Task 5 gives the fixture behind `raid.html` one death with a whole run-up, so the page pins a card with every part it can have. That page moves elsewhere too, because its fight now holds more hits: Task 5's step says where.
3. **Two new files, not `report.css.j2`.** CLAUDE.md says what only the core draws is in `report.css.j2`. Every core page inlines that sheet, the trimmed night included, which has 211 bytes left. The full card's rules and its script are in `deaths.css.j2` and `deaths.js.j2`; `report.html.j2` and `raid.html.j2` include them always, and `night.html.j2` only where `NightReport.draws_full_cards` says a pull draws a full card. Task 7 says so in CLAUDE.md.
4. **The dash leaves the shared sheet.** The owner chose a whole line on both stacks. A trimmed card draws no curve, so `.hp-line` is read by full cards alone and the rule loses its dash where it is, in `report.css.j2`: no override, and the night page loses 46 bytes.
5. **The overkill is not read.** Design §5.2 sets the line, at a killing blow that states an overkill, to the life that was left. From the killing blow on the life is nothing whatever the blow states, which draws the same line with one rule in place of two. The sentence reads what the blow took from health.

   > **Amended 2026-12-26**, on the owner's word: this was wrong, and the design's rule is built, in the walk. The two are not the same line: where the arithmetic has drifted from what the blow took, the line held one life and the sentence beside it stated another.
6. **The sentence and « What hit » stop at the player's previous death; the events and the curve do not.** A player brought back and killed again within ten seconds has, in their second card's window, the hits that killed them the first time. The lab counts only what came after (pull request 1's `last_of_life` does too), so the sentence and the table do, and the sentence says « In the 4.0 seconds since the previous death ». The rows and the line keep the whole window: they describe, and the earlier death is on them.
7. **The class's method is left off a trimmed pull.** `DEATH_CLASS_METHOD` is added to a page's provenance where a card carries a class badge and is drawn in full. A trimmed card computes its class, since the timeline's mark and a later page may read it, and draws none of it. `night_build.py` adds no method itself: its pulls are built by `build_raid_report`.
8. **`MARKED_PERCENT` moves to the core**, to `domain/analysis/what_hit.py`, with the other lines of a card. `lab/cards.py` imports it, and the lab's pages are the same.
9. **A run of one is that heal's own row**, as the design has it: only several heals or soaks between two listed rows fold.
10. **`test_the_report_carries_no_total_row` allows more names.** That test refuses a numeric field of the view model whose name it does not know, to keep a sum off the page. Tasks 3, 5 and 6 each add the names of the figures they introduce (a width, a coordinate, a count of hits), none of which adds findings up.
11. **No pinned page draws a death's mark on the timeline.** The minimal page's timeline is withheld and the analysed mock run has no death. Task 6 holds the marks by tests that go through the real `build_report` and the real `render`.
12. **A comment that became false is amended.** The raid fixture's docstring said every hit of the killing ability falls before the second transition; the killing blow now does not, and the sentence says so.
13. **A link from outside to a card of a night's pull that is not shown does not open that pull.** It never did: the night page's script switches pulls from its two controls and from an attempt's row alone. A point on a curve is inside the pull that is shown, so its link works. Not changed here.

### The `common-death-card-3-lab-card` plan (pull request #144): "Conflicts found"

Each is a place where the design, the brief of the trial and the code disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **Two tables for the healers, not one.** Design §6.1 says « a new table ». One healer has several cooldowns, so it is `death_healers`, one row per death and other healer, and `death_healer_cooldowns`, one row per death, healer and cooldown read. Both store the healer's id and never a name: `tests/lab/test_lab_cli.py` sweeps every text column for other guilds' names. They are filled for every roster death of a pull of ours, as `death_defensives` is, and not for a kill of another guild, whose casts are not judged.
2. **A speed is stored only for a death before the loss**, as the view gave one to those alone, and for our pulls and the kills alike, since `level.py` reads the kills' speeds. The core's `last_of_life` knows nothing of the loss: `judge.py` asks it only for those deaths.
3. **The speed is computed on one copy of the hits and the card reads the other.** The load computes the speed on the events the core's ingest hands it (`loaded.damage_taken`), and a card reads the lab's own table `damage_taken`, to whose rows it applies the stored count of hits. The removed view read that table: on the 2,995 deaths of the scratch database the stored speed is the view's on every one, so the two copies agree.
4. **The lab draws with the core's geometry.** A card's `curve` is the core's `HealthCurve`, made by `build_health_curve` from the walked events, and its points are the core's `with_rows`. The lab's own percent geometry (`LifeCurve`, `CurveMark`, the absolutely placed icons, the area under the line) goes. The core's legends and tooltips are English: the lab prints none of them and writes its own French from the figures.
5. **Three rules of the core become public, and its pages do not move by a byte.** `latest_blow` (which hit of an ability is the killing blow), `lands_nothing` and `listed_events` (the fold of heals into runs) leave their private places for `domain/analysis/recap.py`; `lethal_hit` and the core's `_listed` call them. The five pinned-page tests pass, unchanged, after every task.
6. **Every press of an own defensive is a row**, with a window or without. The core's card lists a press only where its buff has a window. The lab reads the presses of the player's defensives alone, and one whose buff the log does not show is still a press: its row says « le journal ne montre pas son effet ». Nine of the 96 presses on our nights have no window.
7. **A hit that left the player alive is not the blow.** The core marks the latest hit of the ability the death names, and from it the walk holds the life at nothing. Where that hit itself states a life above nothing, the lab marks no blow: the line follows the stated lives to the death, and no part of the life is said to be the end of a one-shot. On our nights 2 of 508 named blows state such a life, and on one card a later hit states one too.
8. **« Encore actif à la mort » follows the state the load judged.** The log stamps the strip of a buff some tens of milliseconds before the death (`_press_state` in `recap.py` says how), so a window's own end would say « Terminé 0,0 s avant la mort » beside a « Ses défensifs » that says « Encore actif ». The last window of a defensive whose stored state is `held` reads « Encore actif »; so does any window that reaches the death.
9. **`last_blows` loses two parameters.** Both of its callers now read the marked blow for a death judged on one, so the flag and the ability it took select a branch nobody reaches. They go with the one test of that branch.
10. **The healers' cooldowns are read as the ten seconds open**, which is how `healer_side` reads them, so a healer who died in those seconds can stand beside a cooldown « prêt ». The note under the table gains one sentence beyond the words the owner approved on the preview: « Les cooldowns sont lus au début de ces 10 secondes, avant que les dégâts ne commencent. » And « Aucun autre soigneur dans le groupe. » becomes « Le journal ne montre aucun autre soigneur dans le groupe. »: a player with no specialisation in the log is read as damage, so the page cannot assert the absence.
11. **A click on a point does not follow its address.** The night page's script reads any address that is not a card's as a part of the night and leaves the deaths' view. The script therefore opens the list, scrolls to the row and marks it, and the address stays the card's. A click with Ctrl, Cmd or Shift is left to the browser, as on the file's other links. With no script every card shows and a point is a plain link to its row. Only a text search of the script tests that handler: the browser check of Task 8 is what holds it.
12. **An icon is a class, by the owner's decision of 2026-12-26.** `kit.icon` wrote the address on each use: 5,432 uses of 75 icons on the heaviest night, 0.69 MB, against 0.31 MB as classes with their 75 rules. It now writes `i-<the icon's file name>`, and `with_icon_rules` reads the classes off the finished page and adds one rule per icon before the first `</style>`. Read from the page and not from the models, since a page's sections come from many models and a list kept beside them could miss an icon or name one nobody draws. The curve's icons are a `<foreignObject>` holding the same element, so that the address is not written a second time in a `<symbol>`. Every page the lab writes changes by this, the boss's and the raider's too.
13. **The budget is held on a fixture night.** Design §6.6 asks for a test that holds a budget set just above the heaviest of our nights. No test may read a real night, so the test holds the bytes of the fixture night that reaches every branch of a card, and Task 8 reports the real nights.
14. **« How the player came back » is not on the lab's card.** The opening design's table lists it for both stacks; this design's §6 does not, and the lab stores no row for it at a death. Left out, and said below.
15. **The sums of the sentence come from the events.** `HealedFacts` and its query go: what a card says was healed and soaked is the sum of the heals and soaks it lists.
16. **The curve's icons are no longer hosts.** The point under an icon shows the hit's panel and the spell's; an icon that also opened the spell's would cover the point.
17. **A card's first figures do not move.** « Ce qui a touché », « Ses défensifs » and « Ce que les autres pouvaient donner » are drawn as they were, and « What hit » with one ability alone stays as it is (design §7).
