# The raid lab's death cards: what happened to this player?

**Status:** approved by the repository owner on 2026-12-24: the page and its card on a throwaway
preview of two real deaths, then how to move between the night and its deaths (§3) on a second one.
Built the same day by the `lab-death-cards` plan, pull request #87; §11 says what came out.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout, and
`docs/plans/2026-12-23-lab-readability-design.md`, whose words, tooltips and tables it reuses.

## 1. The question

The night page says what to work on, for twenty players over thirty pulls. The raid leader then
talks to one of them, about one death, and has nothing to show. The page names the ability that
landed the last blow, and that is often not what killed: on 23 December, of the 110 deaths that took
several hits, the named ability did less than half of the last damage (§4.3) in 60.

One example is pull 22's first death, named Caustic Waves. The wave took the last 15 % of a life. The
rest had gone, second after second, to an egg being carried and to one that had hatched.

A **death card** shows the ten seconds before one death. The core's Mythic+ report has one; this one
is the lab's own, in French, on a raid night, with the life the log states rather than a rebuilt one.

## 2. Decisions

Taken with the owner on 2026-12-24:

- **Apart from the night's sections**, opened from a death on the night page. A night has about 120
  cards, which would drown it.
- **In the order of the pulls, with a choice of player**, to show someone all their deaths, and a
  choice of the type of death.
- **The counted deaths alone**, those up to each pull's loss, as everywhere in the lab.
- **The card's form**: the life, what hit, the player's defensives, what the others could have given,
  and the hit-by-hit list folded.

Taken while writing, for the owner to confirm by reading:

- **One file with two views**, « La soirée » and « Les morts », and not two files. It answers « how do
  we link the pages »: a click is at once on the card, « Revenir » is at once on the death it left
  from, and a page sent to someone never has links that lead nowhere. It weighs 2.2 MB, against 0.5.
- **One card at a time**, beside the list of the deaths, and not 120 cards to scroll through.
- What each ability took is given over the ten seconds **and at the end of the life**. The preview had the
  first alone, and it misleads: damage healed since still leads the table. In 195 of 439 deaths the
  first ability of one is not the first of the other.
- A teammate's external is listed as available only while that teammate is **alive**, and as « pas
  touché du pull » only if they pressed it at some counted death of the night. The preview did neither.
- The sentence under the title names no gender: the page knows no player's pronouns.

## 3. The page, and how to move in it

`wowperf lab night` writes the same one file as today. A bar at its top names its two views, « La
soirée » and « Les morts », with their number. It spends nothing and asks nothing of the user.

### 3.1 From the night to its deaths

Every place of the night page that counts deaths opens them:

| Where | What it opens |
| --- | --- |
| A death's mark on the pulls' timeline | that death's card |
| A bar of « Ce qui tue avant la perte », or its total | the deaths to that ability, of that type |
| A block of « Trop touchés, ou pas assez solides ? » | the deaths to that ability in that phase |
| A player in the tables of defensives | that player's deaths |

Each keeps the tooltip it has today. « Revenir à la soirée », and the browser's own back, return to
the very mark that was left, outlined.

### 3.2 Among the deaths

- **The list**, on the left, has one line per death under its pull's title: the type's colour, the
  clock, the player, the ability. A click shows the card, on the right. « Précédente » and
  « Suivante », or the arrow keys, walk through the deaths the list shows.
- **The type of death** is a row of buttons in the night page's own classes and colours: one-shot, en
  moins d'1 s, en 1 à 3 s, en plus de 3 s, and the others where there are any.
- **The player, the ability and the phase** are three lists beside them. The four choices combine:
  the Caustic Waves deaths of one player that took under a second. What would leave no death cannot be
  chosen. « Tout réafficher » clears them all. A boss that names no phase has no such list.
- **How many are shown** is counted above the list. A button's own count is that of the night, and
  hides as soon as something is chosen, where it would no longer be true.
- **On a phone**, the list is a short window above the card, and the card's tables stack.
- **A card's address** is `#mort-22-1`: the pull's number on the page, then the order of the death.
  Sent to someone who has the file, it opens on that card.
- **Without the script**, both views and every card show, one after the other.

A night where nobody died before a loss has no second view, and no bar.

> **Amended.** The night page has a third view, « La frise », whose deaths open their cards too, and the
> bar stays on a night without a death: `docs/plans/2026-12-28-lab-damage-timeline-design.md` §6.3.

## 4. The card

### 4.1 Its head

The pull, the order of the death, the clock and its class (« En 1 à 3 s »), as the night page gives
them. Then the player and the ability, with its icon and tooltip: « Emberkin, mort sur Caustic Waves ».
A fall, or a death that names no ability, says so in the night page's words.

One sentence follows:

> La vie était à 100 % à 9,4 s de la mort. Le coup fatal a pris ce qui restait : 15 %. En 10
> secondes : 199 % d'une vie prise, boucliers compris. Soins reçus : 97 %, boucliers reçus : 2 %.

Badge: `dérivé`.

- The first figure is that of the first reading, at its own moment, never « dix secondes avant ».
- The fatal blow's part is written only where the last hit is the ability the death names, carries the
  player's life and leaves none. Elsewhere that part is left out.

### 4.2 The life

A curve over the ten seconds, from 0 to 100 % of the life the player had at each reading. Badge:
`mesuré`.

- A hit taken gives two points: the life before it, `hitPoints + amount`, and the life after it,
  `hitPoints`. The hit is a vertical drop, and healing the slope up to the next one. Nothing is
  computed between two readings, and a life above the maximum is drawn at the maximum.
- Only a hit whose life is the **player's own** counts (`resourceActor` 2). One hit in five states
  nobody's life or that of its source: it is in the tables, and not on the curve.
- A hit that cost at least 8 % of a life in health carries its ability's icon. What a shield took is
  in the tables: the curve draws the health alone.
- The end is shaded, « La fin : 10 coups en 2,4 s ».
- With fewer than two readings there is no line, and the card says that the log does not give enough.

> **Amended 2026-12-26** by `docs/plans/2026-12-26-common-death-card-design.md` §6.3: the line is
> the core's walk between the stated lives, heals included, stepped and `dérivé`; the readings
> are its dots and keep `mesuré`. Something is therefore computed between two readings.

### 4.3 What hit

One row per ability. Badge: `dérivé`.

| Column | What it holds |
| --- | --- |
| Sort | icon, name, tooltip |
| Coups | how many in the ten seconds |
| Le plus gros | the biggest, in percent of a life |
| Vie prise en 10 s | all of them, as a bar and a figure |
| Dont à la fin | those of them that took the last 70 % of the life |

- **The end** is the lab's own: the hits `death_speed` counts, which already class the death
  « En moins d'1 s », « En 1 à 3 s » or « En plus de 3 s ». A one-shot or a lethal mechanic has the
  fatal blow alone. A fall and an unjudged death have none, and the column is not drawn.
- **Order**: by the end, then by the ten seconds. The first row is what took
  the most of the last 70 %, which is not always the ability the death names.
- Damage counts what a shield absorbed and leaves out the overkill, as everywhere in the lab.
- Abilities that took less than 1 % of a life are counted on one last line, not listed.
- The page says « La fin » and not « la chute finale », as the previews did: « Chute » is already a type
  of death, a fall off the platform.

### 4.4 The player's defensives

> **Amended 2026-12-29** by `docs/plans/2026-12-29-lab-cheat-deaths-design.md` §5.4: under them, the player's cheat deaths.

The states of the night page, one line per state that has something: prêt, pas touché du pull, encore
actif, terminé avant le coup, en recharge, on ne sait pas. Badge: `déduit`. A defensive never pressed
in the night is left out, by the night page's own rule, so both pages say the same. A potion or a
healthstone is on the same lines where the log judges one.

### 4.5 What the others could have given

The same states, each with its owner's name. Badge: `déduit`.

- Listed: prêt, pas touché du pull, pressé sur le joueur. Those on cooldown or not judged are counted
  on one line, without names.
- **An owner who was dead is not listed as able.** Dead means: they died earlier in the pull, and the
  log shows no cast of theirs since. The line « Le reste » counts these. *Amended
  2026-12-28:* a cast within 1.2 s of the death is no return, and the other healers' rows take the same
  rule; see `2026-12-28-dead-and-ready-on-a-boss-design.md` §3.
- Distance is not known, and the method says so: ready does not mean within reach.

### 4.6 Hit by hit

Folded: every hit, with its moment before the death, its ability, what it took and the life after it.
Badge: `dérivé`.

> **Amended 2026-12-26** by `docs/plans/2026-12-26-common-death-card-design.md` §6.2 and §6.5:
> the list also holds the heals and shields, a run of them folded into one row, and the player's
> own presses; each row is a point on the curve, and a hit names its own panel and the spell's.

## 5. What is not there

- **No verdict.** Ready does not mean that it would have saved them. The card says what was there.
- **No kills beside.** What a kill's players live through before a hit is on the night page.
- **No healers' section**, unlike the core's card: who was healing whom is a question of its own.
- **No figure sent to the measures file.** A note is about the raid, and cites no single death.
- **No card for a death after the loss**: the raid had stopped playing.

> **Amended 2026-12-26** by `docs/plans/2026-12-26-common-death-card-design.md` §6.4: the card
> has the other healers, one row each.

## 6. Where it is read

Everything is in the lab's database: `death_detail`, `damage_taken`, `healing`, `death_defensives`,
`players`, `casts`, `deaths`. No request, no table, no change of schema, no night to load again.

> **Amended 2026-12-26** by `docs/plans/2026-12-26-common-death-card-design.md` §6.1: the schema
> is 9. `death_kinds` holds the speed the view `death_speed` gave, a table holds the other healers
> at each death, and every night is loaded again.

| File | What it does |
| --- | --- |
| `lab/card_rows.py` | reads the ten seconds of each counted death of one night |
| `lab/cards.py` | turns them into frozen cards: the curve, the rows, the sentence. Pure |
| `lab/pages/deaths.html.j2`, `deaths.css` | draws them, and decides nothing |
| `lab/pages/deaths.js` | shows a view, a card and the deaths chosen, in the page's one script |
| `lab/pages/night.html.j2`, `contacts.html.j2` | carry the bar, and the links of §3.1 |

`kit`, the spells' and defensives' tooltips, `used_tools` and the death classes are reused as they are.
The ten seconds are the core's `RUN_UP_SECONDS`, which is also how far healing is stored.

## 7. What it changes in the project's rules

- **The script** also shows one of two views, one card, and the deaths that fit what is chosen. It
  outlines the link one comes back to, scrolls to it or to the card, and rewrites the page's own
  address so that it names the card on screen. It writes no text, reads no storage and measures
  nothing: the count above the list is the style sheet's.
- **Nothing else.** One file links to itself alone, so `tests/lab/page_rules.py` holds as it is. The
  second preview passes it.

> **Amended.** The script shows one view of three, and chooses and zooms within the third, whose other
> pulls and players start hidden: `docs/plans/2026-12-28-lab-damage-timeline-design.md` §9.

Real names are on this page, as on the night page. It stays under `out/`, which git ignores.

## 8. Tests

- **Unit**: the curve's points, the end, the order, the 1 % floor, the sentence with and
  without the fatal blow's part, a dead owner, one come back to life, a fall, a one-shot, a death with
  one reading.
- **Page**: each link of §3.1 leads to a card that exists, and names as many deaths as it counts; the
  page's rules; two externals of the same name; every card visible with no script; a night with no
  death, and a boss with no phase.
- **In a browser**, by hand, on a real night: every link of §3.1, the four choices, the way back, and a
  phone's width, where the second preview still runs a little too wide.
- **Integration**: `lab night` writes the page with its cards from a loaded database.
- **End to end**, in the test that already loads a real pull, so for no point more: as many cards as
  counted deaths, and the balance of §9.
- **Live**, on our five nights: how often each state of each line occurs, and none that never does.

## 9. What our five nights showed

Measured on 2026-12-24 by throwaway scripts, on the 518 counted deaths of our five nights.

- **The life is stated.** 14 to 42 hits in the ten seconds before most deaths, 26 in the median, and
  the player's life on 4 of 5. No death is without a reading; 3 have only one.
- **It adds up.** The life at the first reading, plus the healing since, less the damage since, comes
  back to nought at the death: median 0.0 % of a life, within 5 % for 418 of 518. The others are to be
  explained during the build, not hidden.
- **Few abilities.** 4 in the median, at least 6 for one death in ten, 14 at most.
- **The fatal blow is known.** The last hit is the ability the death names, with the player's life at
  nought after it, for 499 of 518: the sentence keeps its middle part there.
- **Dead owners.** 29 of the 348 « prêt » externals belonged to a player who was dead.
- **Noise.** « Pas touché du pull » was said of 6 externals a death. With §2's rule, a card names 4
  that could have been given, in the median, and 9 at most.
- **Weight.** The night of 23 December with its 120 cards is 2.2 MB, against 0.5 MB without, and its
  cards are drawn in under a second.
- **Every link counts right.** On that night, 120 marks, each bar of « Ce qui tue » and each player of
  the first table of defensives opened as many deaths as they say.

## 10. Risks

- **The cards go wherever the night page goes.** Two files would let the owner share the night and
  keep the cards. The night page already names, for each player, the defensives left ready at their
  deaths, so one file reveals little more; if it matters one day, a flag can leave the cards out.
- **A card can accuse.** It puts a name beside a defensive left unused. The owner decides who sees it.
  The page says « prêt », never « aurait dû ».

## 11. Outcome, 2026-12-24

The view is built, and was run on a copy of the lab's database for our five nights: no report reloaded,
no point spent. The owner has not read the trial pages yet, and their own pages are as they were.

### What it says of the real nights

| Night | Deaths, cards and marks | Links that open deaths | Page |
| --- | --- | --- | --- |
| 23 December | 120 | 124 | 2.51 MB |
| 21 December | 120 | 120 | 2.53 MB |
| 17 December | 108 | 127 | 2.40 MB |
| 16 December | 100 | 116 | 2.18 MB |
| 7 December, Coiled Altar | 70 | 110 | 1.49 MB |

Each of the 597 links opens as many deaths as it says. No address leads nowhere, no tooltip is missing
or unused. Each page took 3 to 13 s to write, with the test suite running beside it.

How often each state has a line, over the 518 cards:

| State | Lines |
| --- | --- |
| Pas touché du pull | 803 |
| Le reste | 500 |
| Prêt, pas pressé | 409 |
| En recharge | 239 |
| Donné juste avant | 76 |
| Terminé avant le coup | 41 |
| Encore actif | 34 |
| Pressé juste avant | 27 |
| On ne sait pas | 26 |

A card has one such line for the player's own defensives and one for the others', so a state can pass 518.

| Part of a card | Cards |
| --- | --- |
| The fatal blow's part of the sentence | 499 |
| No end known: a fall, or an unjudged death | 13 |
| No defensive of the player's own | 16 |
| No curve, under two readings | 3 |

**What no real death reaches**, and tests alone hold: a card with no hit, or no life to set one against;
nothing the others could have given; a phase the log names and no pull spent time in; two players of one
name.

**The balance of §9**, counted again: the life at the first reading, plus the healing since, less the
damage since, is 0.01 % of a life in the median, and within 5 % for 416 of the 518, not 418. Of the other
102, 70 have a maximum life that changes within the ten seconds, 10 are falls or unjudged deaths, which do
not end at nought, and 22 are not explained. The method says that the sum does not always come to nought.

### Against the live API

The lab's end-to-end tests, with two assertions added on the cards, passed the same day: 3 passed in 96 s,
for 196.85 points.

### In a browser

By hand, on the real page of 23 December: the 124 links and the 120 marks, there and back, each to the
deaths it counts and home to the link it left, outlined; 110 of the 655 combinations of choices that leave
a death, each with its right count, one card and its own address; « Suivante » twice from the keyboard,
then the arrows; an address with `#mort-22-1`; one with `#les-morts`. On Coiled Altar's, its 70 cards one
after the other. At 1,380 and 375 pixels, light and dark: no sideways scroll and no error.

No test runs the script. A name it asks for that the page lacks fails a test; a mistake in its logic would
not. `node --check` in `gate.yml` would at least catch one of syntax.

### What changed on the way

- **« La fin »** and not « la chute finale » (§4.3), against the preview: « Chute » is a type of death.
- **The empty « Ses défensifs »** says « dans les pulls de ses morts comptées ». The plan said « cette
  soirée », which a player who used one in another pull would have read as false.
- **The sentence** (§4.1) is worded so that it reads well with 0, 1 and « moins de 1 ».
- **The address always names the card on screen.** The plan's script left it behind after a choice, so
  that « Suivante » or the browser's back could do nothing.
- **The tab « Les morts » clears the choices**: a link opens as many deaths as it says.
- **The choices are not kept by the browser** when one leaves the page and comes back: a list could show a
  player while every death was listed.

### Known limits

- Two abilities of one name read the same in « Mort sur », as in « Ce qui tue »: the Coiled Altar night
  has a pair.
- A page opened on `#les-morts` itself: the first press of the browser's back, after a click in the list,
  does nothing visible.
- A boss with two intermissions can have a phase named two ways on one page, once a later night reaches
  the second: the card reads the names over every pull of the database, the contacts over their own.

### What waits for the owner

- Their reading of the trial pages, then their own pages written again.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-death-cards` plan (pull request #87): "Conflicts found"

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **« La chute finale » (§4.2, §4.3) vs « Chute », a type of death.** On a card, « chute » would mean both the last of the life and a fall off the platform, and a test forbids the word on the page of a boss that has no falls. The card says **« La fin »**, and the column « Dont à la fin ». The owner approved the preview with the other words, so they are to be told.
2. **A death with no hit in its ten seconds, or no life to set the hits against (§4.3).** Neither occurs in 518 real deaths, and nor does a death whose raid could give nothing. Each still needs words, or a card would show an empty block. The first two share one sentence.
3. **An ability the page names nowhere else (§4.6).** One that took less than 1 % of a life is counted, not listed, so nothing would open its tooltip. The hit-by-hit list names every ability with its tooltip.
4. **The player's phase in « Trop touchés » (§3.1).** A block knows its measure's key and not its phase's id, and adding the id to its row would change the measures file. The view keeps the count and the phase of the deaths behind each measure, by that key.
5. **« An owner who was dead » who gave something first (§4.5).** What a teammate gave just before is said, even if they died since: it was given.
6. **The share of a life when the maximum changes (§4.3).** Each hit is set against the maximum the death states, or the highest the player's own readings state where it states none. The curve uses each reading's own maximum.
7. **A player brought back who dies again within ten seconds.** The card reads the last life alone: its hits start after the death before.
8. **A tooltip on every ability (readability design §6) vs a teammate's external.** `data/lab/defensives.toml` holds a sentence for each player's own defensives and none for the externals, so an external carries its icon and its name alone.
