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
