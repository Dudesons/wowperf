# The raid lab's readability: pages that need no manual

**Status:** presented to the repository owner on 2026-12-23 with a preview on real figures, and
approved. Its plan is the `lab-readability` plan, pull request #78, which corrected §5.2 and §6.2.
Built the same day; what the real nights say is in its outcome, §11. The owner reviewed the sentences of
§6.3 that day too, and kept them all. They then asked for tooltips on the players' defensives, which
§10 had left out: §6.4, approved in conversation the same day and built in a pull request of its own.
On 2026-12-24 they asked for the damage reduction in percent, in that same pull request: §6.5.
The same day they reviewed the 34 sentences of §6.4, and kept them all.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout.

**Amends:** its §8.2, which gains the hovers of §6 below, and
`docs/plans/2026-12-22-lab-any-boss-design.md` §4, whose boss file gains a table (§6.3).

**Comes before:** `docs/plans/2026-12-23-lab-contacts-design.md`, which is then built with these
tables, tooltips and column names.

## 1. The question

The owner reads these pages the day after a raid, and shares them. Their feedback:
- a tooltip on spells and on mobs' names, to understand the report better;
- tables that are easier to read: centred values, clearer lines between rows;
- deaths that say whether they were a one-shot, took less than a second, and so on;
- a defensives table whose column names are clear, and that does not scroll sideways.

No figure, verdict or measure that a page gives today changes. The pages say the same things in a
form that needs no explanation.

## 2. Decisions taken with the owner, 2026-12-23

- « Burst » is cut in two by how long the death took. The kinds stored in the database stay as they
  are, and so does `domain/analysis/death_kinds.py`, which the core reads too.
- The defensives table has one row per player, and counts each death once.
- A spell's explanation is a sentence in the boss's file. Claude drafts it from public guides and the
  owner corrects it. A spell with no sentence keeps the rest of its tooltip.
- Spells and mobs keep the log's English names, which are the ones the raid's own logs show.
- On the boss page, the two kinds of table with four columns a night show the latest four nights.
- Whether `death.own_ready` should count a defensive the player never touched in the pull is a
  separate decision (§5.3). This pass leaves the measure alone.

## 3. Tables

**Why they scroll.** A column's badge sits beside its name, on a line that cannot wrap. Measured at
1,440 px, on the pages of 21 December: the defensives table is 24 px too wide, and 12 tables of the
boss page, « Les joueurs » and the 11 of « Les adds », are 682 or 683 px too wide. With the badge
under the name, in small text, none is: those 12 need 682 to 777 px of the 1,202 available.

**Every table of both pages, the eggs' included:**
- the badge goes under the column's name, and the name may wrap;
- figures are centred, and text is left-aligned;
- a thicker line under the header, a visible line between rows, and every other row shaded;
- a zero is dimmed, so that what happened stands out. It is still written;
- a column whose name does not say everything has a tooltip (§6).

**Four nights.** « Les joueurs » and « Les adds » give four columns to each night. Three nights need
777 px, so four need about 1,010 and five about 1,240, which no longer fits. Both show the latest
four nights and say how many they leave out. A player or a wave seen in none of the four has no row.
Every other table and chart of the page keeps every night.

**Names that change:**

| Page | Today | Becomes |
| --- | --- | --- |
| Night | Prêt | Prêt, pas utilisé |
| Night | Tenu | Encore actif |
| Night | Estompé | Terminé avant le coup |
| Night | Jamais vu | Pas touché du pull |
| Night | Pressé, Non jugé | On ne sait pas |
| Night, eggs | Hors quart | Pris hors du quart habituel |
| Boss | 1res morts | Fois mort en premier |
| Boss | Défensif prêt | Défensif prêt, pas utilisé |
| Boss, adds | Par pull | Arrivés par pull |
| Boss, adds | Arrivée | Moment d'arrivée |
| Boss, adds | Vie des tués | Temps pour les tuer |

**On a phone**, the tables that turn into cards still do, with the new names. The boss page's wide
tables still scroll there.

## 4. How a death happened

### 4.1 The classes

« Burst » covers 99 of the 120 counted deaths of 21 December. A label that nearly every death carries
teaches nothing. What tells them apart is **how long the death took**: the time over which the last
70 % of a life went, health damage and absorbs, overkill left out. That is the share and the damage
the burst rule already reads (`WINDOW_SHARE`), so the two agree.

| Stored kind | The page says | When |
| --- | --- | --- |
| scripted | Mécanique mortelle | the blow's overkill alone exceeds a whole life |
| one_shot | One-shot | the blow alone was at least 80 % of a life |
| burst | En moins d'1 s | under 1.0 s |
| burst | En 1 à 3 s | from 1.0 s |
| attrition | En plus de 3 s | |
| fall | Chute | on a boss whose file reads falls |
| unjudged | Indéterminé | |

The time is rounded to a tenth of a second first, as the page writes it, and the line is drawn on
that figure. So « 1,0 s » is never filed under « moins d'1 s ».

**What the data says of that line**, over the 474 bursts of the database, ours and the kills':
- 247 are under it and 227 above.
- Damage that lands once a second gathers deaths at one second: 7 between 0.95 and 1 s, 32 between 1
  and 1.05 s. A line at exactly 1,000 ms would cut that group in two. Rounding puts it at 950 ms,
  and no burst lies between 930 and 970 ms.
- The kinds and the times agree on every one: each of the 474 bursts took 3 s or less, and each of
  the 40 attritions more.

> **Amended 2026-12-23, as built.** The time is never read past the player's previous death: a player
> brought back and killed again died the second time of what hit them since. One of the 514 deaths
> above, on a kill of another guild, loses its time by it, and no class changes. Only a hit that took
> health or an absorb counts among the hits.

How often each class occurs before the loss:

| Night | Mécanique mortelle | One-shot | < 1 s | 1 à 3 s | > 3 s | Chute | Indéterminé |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 16 December | 0 | 8 | 36 | 49 | 7 | 0 | 0 |
| 17 December | 0 | 9 | 43 | 44 | 12 | 0 | 0 |
| 21 December | 2 | 8 | 51 | 48 | 8 | 0 | 3 |
| Coiled Altar, 7 December | 9 | 20 | 9 | 18 | 4 | 3 | 7 |

### 4.2 On the page

- **« Ce qui tue avant la perte »** draws one bar per ability, cut by class, with each segment's
  count written in it. The line of text under each bar goes.
- **« Les pulls »** says how the first death happened: « One-shot, 140 % d'une vie », or « 4 coups en
  0,3 s ». The hits are those that took the last 70 % of the life. Hits less than 0.05 s before the
  death read « au même instant ».
- **A mark's tooltip** on the timeline says the same.
- **The boss page** cuts « Les morts comptées par type » and its abilities' tooltips by the same
  classes, for our nights and for the kills alike.

### 4.3 Colours

Six hues, in both themes, checked with the palette validator: lightness, chroma, separation for
colour-blind and normal vision. Some are pale against the light background, so a count is always
written beside or inside its colour. « Indéterminé » is grey.

| Class | Light | Dark |
| --- | --- | --- |
| Mécanique mortelle | `#6a4ce2` | `#9887ef` |
| One-shot | `#f47230` | `#e76624` |
| En moins d'1 s | `#257de0` | `#4f97e8` |
| En 1 à 3 s | `#84b9f3` | `#1c63c0` |
| En plus de 3 s | `#00b894` | `#00a888` |
| Chute | `#f2a600` | `#d28e05` |

## 5. Defensives at each death

### 5.1 The table

Today it has 41 rows on 21 December, one per player and defensive, mostly zeros, and its fullest
column is « Jamais vu ». It becomes one row per player who died before a loss. Each death is counted
once, in the first column that fits from the left:

| Column | A death is here when |
| --- | --- |
| Morts | it is counted, before the loss |
| Défensif prêt, pas utilisé | at least one defensive was ready |
| Défensif pas touché du pull | at least one was never used in that pull, and the player used it in another pull they died in that night |
| Défensif actif | one was still active at the killing blow |
| Tous déjà utilisés | each one was used, and over or recharging: one only seen pressed, or not judged, is not known to be |
| On ne sait pas | none of the above can be said |

A column « Lesquels » names the defensives of the first two columns, with how many of those deaths
each one concerns; those not touched are outlined with dashes.

> **Amended 2026-12-24, after the raid leader read the pages.** The dashes were not understood: a
> defensive ready at some deaths and not touched of the pull at others stood twice in one row. Each
> is now named once, with every death it was left at, ready or not touched, and no dash. That number
> is the length of the two lists of its tooltip, which say which deaths they are, so the tooltip no
> longer counts those where another defensive was ready. A death counts for each defensive left at
> it, and the column's tooltip says that their sum can go past that of the two columns before.

Rows go from the most deaths with a defensive ready to the fewest, as today. Every column but
« Morts » is `déduit`: « prêt » supposes base cooldowns, and a death reaches a column only once those
on its left are ruled out.

**The detail per defensive stays**, folded under the table, with the names of §3. « On ne sait pas »
there adds « Pressé » and « Non jugé »: in both, the log does not say whether it covered the blow.

### 5.2 What it gives

| Night | Deaths | Prêt | Pas touché | Actif | Déjà utilisés | On ne sait pas |
| --- | --- | --- | --- | --- | --- | --- |
| 16 December | 100 | 22 | 55 | 3 | 16 | 4 |
| 17 December | 108 | 26 | 40 | 3 | 16 | 23 |
| 21 December | 120 | 38 | 54 | 4 | 18 | 6 |
| Coiled Altar, 7 December | 70 | 24 | 19 | 2 | 11 | 14 |

> **Amended 2026-12-23, with the plan.** The last two columns first counted as used a death where one
> defensive was only seen pressed, or was not judged. The rule of §5.1 says otherwise, and it stands.

### 5.3 What « pas touché du pull » does not prove

A talent not taken looks exactly like a button never pressed. That is why a defensive never used at
any of the player's deaths of the night is left out, as today. One they used in another pull was
probably available, but talents can change between pulls. The column's tooltip says so.

`death.own_ready` counts the deaths of the column « Prêt » alone, 31.7 % on 21 December, and keeps
doing so. Adding the second column would change a verdict's meaning and needs a decision of its own.

### 5.4 Consumables

One row per player here too, but **only over the deaths where the log says something**: 8, 19, 10 and
12 of the four nights' 100, 108, 120 and 70. A potion or a healthstone reaches the log only when it is
drunk. A player who drank none in the pull may have had none, and the core settled that silence is no
missed chance (`consumable_state` in `domain/analysis/recap.py`). So there is no « pas touché »
column.

The columns are « Morts jugées », « Prêt, pas bu », « Bu juste avant », « En recharge » and
« Lesquels », and a sentence says on how many deaths nothing can be said.

## 6. Tooltips

### 6.1 Where

What has a tooltip is underlined with dots, and answers the pointer and the keyboard, as today's do.
The script does not change: it already opens the innermost element that carries one.

> **Amended 2026-12-23, with §6.4.** Two faults of every tooltip showed on those of §6.4, which have a
> line per death. One taller than its side of the pointer was cut, and one near the right edge shrank to
> a column a word wide, up to 1,344 pixels high. A tooltip now keeps its width, and the script lets it
> slide back into the window. It still measures nothing: the browser works it out from the tooltip's own
> size.

| On | It says |
| --- | --- |
| A spell | its icon and name; its sentence; who casts it; what one direct hit takes of a life, the median and the ninth decile; whether it also hurts over time; the deaths it caused, by class |
| A mob | its sentence; how many came, in how many pulls; when the first wave arrives; how many were killed; its ability that killed most |
| A class of death | its rule, in one sentence |
| A column's name | what it counts, when its name does not say everything |

Everything is read up to the loss. The night page reads its night, the boss page our nights together.

A row of « Ce qui bouge » keeps its own tooltip, which gains the sentence of the ability it measures.

> **Added 2026-12-28.** The points of « À travailler, dans l'ordre » and of « Ce qu'on travaillait », on the
> night page and on the raider's page: each name of a spell or of a monster in them opens its sentence. The
> name is the logs' own, or a word of the raid's that `[glossary.words]` of the boss's file gives with the game
> id it stands for. In a row of « Ce qu'on travaillait » the name opens its sentence, and the rest of the row
> its measure.

### 6.2 When something is missing

- **No sentence**: the other lines stand. A boss with no file has tooltips on its first night.
- **No share of a life**: the line is left out. Only the rows that carry the victim's own health can
  give it: 34 of the 39 abilities that killed us before a loss have some.
- **A share at or above a whole life** (amended 2026-12-23, with the plan): « une vie entière ». One of
  Coiled Altar's abilities takes more than thirty of them in a hit.
- **Several casters**: « plusieurs monstres ». One ability in 39 is in this case, melee.
- **No icon**: the name alone.

> **Amended 2026-12-23, as built.** A tooltip's title says what it is read on and carries its badge:
> « dérivé, sur cette soirée » on the night page, « dérivé, sur nos soirées » on the boss page, where
> the same tooltip also opens beside the kills' figures. One with a sentence alone has neither. A hit
> that took nothing gives no share of a life.

### 6.3 The sentence

Neither the API nor Wowhead's French pages give one. Those name the spell in French and explain
nothing, so the page links to no outside site. The sentence lives in the boss's file, in a table that
the lab itself reads, as it reads `[wipe_call]`:

```toml
[glossary]
verified = "2026-12-23"     # the day the owner last reviewed the sentences

[glossary.spells]
1292403 = "Vagues de poison qui traversent la salle. Elles laissent un poison qui se cumule, et font éclore les œufs qu'elles touchent."
```

`[glossary.npcs]` does the same by game id. The rules, each refused with the file and the entry named:
- the key is a whole number, and the sentence is not empty;
- **no digit**, except in P1, P2 and on, as in a note: a figure comes from tested code;
- `verified` is a date, and nothing else is in the table but `[glossary.words]` (§6.1), whose every word
  stands for an id that has a sentence.

Each sentence is written in our own words, and reviewed by the owner in the pull request that adds it.
The page's method says when they were last reviewed, since a patch can change a spell.

**The first set:** the abilities that killed at least 5 times over our nights, 12 on Ula'tek and 4 on
Coiled Altar, and each add type, 12 and 3. Melee is the same on every boss, so its sentence is the
page's own.

### 6.4 The players' own defensives

> **Added 2026-12-23, after the build.** §10 had left them out, for a reader who knows their own
> buttons. The raid leader reads those of twenty players.

On the night page alone, each defensive's name in « Lesquels » and in the detail per defensive has a
tooltip, one per player and defensive:

> **Feint** · déduit, sur cette soirée
> Réduit les dégâts de zone pendant quelques secondes. Un talent l'étend aux autres dégâts.
> Recharge de base : 15 s, sans les talents
> Prêt à 5 morts :
> pull 3 à 1:48, Mephitic Thrash
> …

- **The deaths** are those the row counts, each with its pull, its clock and what killed. This is what
  the raid leader opens it for: a defensive against magic does not answer a melee blow. The deaths where
  the defensive was « pas touché du pull » follow, and the line says at how many of them another was
  ready, since the row counts those under « Prêt ».
- **« Prêt » does not mean that it would have saved them.** The method says so, and a sentence says
  where a button of the project's list reduces no damage at all.
- **The cooldown** is that of `data/defensives.toml`, for the specialisation played at each death,
  before talents, and says so where it has several charges. It is read when the page is written,
  which the method says; the states come from the load.
- **The sentence** is in a file of the lab's own, `data/lab/defensives.toml`: `verified` and
  `[spells]`, under the rules of §6.3. It is not in a boss's file, since a defensive is the same on
  every boss. One without a sentence keeps the other lines. The first set is the 34 that our four
  nights name.
- **Consumables** have none: a potion's name says what it does.

The night page now states a player's name nowhere new: a tooltip names the defensive only.

### 6.5 What a defensive takes off, measured on our own hits

> **Added 2026-12-24.** The raid leader asked for the damage reduction in percent, in the sentences or
> fetched from Wowhead. They chose this instead, in the same pull request as §6.4.

**Why our log and not a site.** Wowhead's `robots.txt` refuses AI agents, and no data API of theirs was
found. Its figure is also the base one: our druids' Barkskin takes off 30 %, and its tooltip says 20 %. The
log holds each hit before and after reduction, so it gives the figure with the player's own talents.

**The measure.** `kept` is what is left of a hit once reduced: what reached the player, what a shield
absorbed and the overkill, over the unmitigated amount.

- **The hits** are those a monster dealt to our side, on every pull of ours logged within 28 days of the
  night, at any boss. A patch can change a reduction, and the log names no patch on a wipe.
- **A pair** is one ability on one night, area hits apart from the others: the median `kept` with the
  defensive up, on 5 hits or more, against the median with none up, on 20 or more. Hits with a second
  defensive or a teammate's external up are left out, by the project's two lists, and so are those
  under an effect of the file's own list `[others]`, which reduces damage and is on neither.
- **An aura is matched by name**, since its id is not always the spell's: Blur, Divine Protection and
  Fortifying Brew each put up an aura of another id.
- **The figure** is the median over a player's pairs in one specialisation, from 3 pairs. None is given
  where the middle half of the pairs spans more than 10 points.

**Only a defensive that the file says reduces damage has one.** A button pressed beside another looks as if
it reduced: Lichborne reads 13 % on our Blood death knights, whose Dancing Rune Weapon is up with it, and
0 % on Unholy. So `data/lab/defensives.toml` gains a table `[reductions]`, each id with what it covers:

| Value | Meaning | Figures |
| --- | --- | --- |
| `all` | every hit | one |
| `part` | every hit, from a defensive that also parries, dodges or gives health | one, and never « trop peu » |
| `area` | area hits, and the others only with a talent | one for each |
| `magic` | magic alone | one, « tous coups confondus », and no verdict on a blow: the lab keeps no hit's school |

Aspect of the Turtle is not in the table: of 797 hits other than plain blows, 767 missed under it, and
the figure cannot see a hit that never landed. Its sentence says what it does.

**Against the fatal blow.** For each death the tooltip lists, the page sets what the defensive would have
taken off the blow against its overkill: « aurait suffi » where it is more, « trop peu » otherwise. It says
nothing without a figure, where the log gives the blow no overkill, or at a death the lab does not judge.
Nor does it say « trop peu » of a `part` defensive: Fortifying Brew also raises health by a fifth, which
may have covered what its figure does not. The last line says that it is about that one blow. The next may
have killed, and a defensive pressed earlier would also have reduced the hits before it: the method says
both.

> **Feint** · déduit, sur cette soirée
> Réduit les dégâts de zone pendant quelques secondes. Un talent l'étend aux autres dégâts.
> Réduction, d'après ses coups reçus ces semaines-là : 43 % des dégâts de zone, 20 % des autres, talents compris
> Recharge de base : 15 s, sans les talents
> Prêt à 5 morts :
> pull 3 à 1:48, Mephitic Thrash : aurait suffi
> …
> « Aurait suffi » et « trop peu » : contre le coup fatal seul, pas contre le suivant.

## 7. Where the code goes

| Piece | Holds |
| --- | --- |
| `lab/views.py` | a view `death_speed`: for each death, the time and the hits of §4.1 |
| `lab/death_classes.py` | the classes, from a stored kind and a time. Pure. |
| `lab/death_tools.py` | the column of §5.1 and §5.4 a death falls in. Pure. |
| `lab/glossary.py` | reads and refuses `[glossary]`, and the defensives' sentences (§6.4) |
| `lab/defensive_tips.py` | what §6.4 says of each player's defensive, for a night's deaths. Pure. |
| `lab/reductions.py` | §6.5: reads the pairs and the fatal blows, and judges both |
| `lab/spell_facts.py` | what §6.1 says of a spell and of a mob, for a set of pulls |
| `lab/pages/kit.html.j2`, `theme.css` | a column's header, a spell, a mob, a class: one macro each, used by both pages and by the mechanics' |

**No table changes.** Views are made again each time the database is opened, so there is no schema
version, no `lab load` and no point to spend. Over the whole database, the times of §4.1 take 0.06 s
and the spells' facts 0.04 s.

The measures file, the notes and the skill that drafts them do not change.

## 8. Tests

Test first, at the three levels.

- **The classes**: each kind; 0.94, 0.95 and 1.0 s; hits at the same instant; absorbs in and overkill
  out; and, on the fixture, that a burst never takes more than 3 s nor an attrition less.
- **The defensives**: each column alone, then each pair that competes for one death; a defensive used
  in another pull and one never used all night; the columns add up to the deaths on every row.
- **The consumables**: a death with none drunk is in the sentence, not in the table.
- **The glossary**: each refusal of §6.3, and a boss with no file, no table and no sentence.
- **The spells**: no share, several casters, no icon, an ability only over time.
- **The pages**: no header cell carries its badge beside its name; a fifth night leaves the two kinds
  of table and stays in the others; every `data-tip` has its tooltip, once; the lab's page rules; no
  other guild's name.
- **End to end**, against the real API, on the pulls the lab's tests already fetch. This adds no
  request. They wait for the owner's yes.
- **Live**: the four nights' pages and both boss pages. The counts of §4.1 and §5.2 must come out
  again, or the outcome says why not. In a browser at 1,440 px, no table scrolls sideways; then both
  themes, and a phone's width. A state that never occurs is a defect until it is explained.

## 9. What it does not say

- **That a longer death was survivable.** The time says how fast it went, not whether help was there.
- **That a spell can be dodged**, unless its sentence says so.
- **That a defensive would have saved the player.** §6.5 speaks of one blow, not of the next.
- **What is outside the log.** The sentences come from public guides: they can be wrong, or outdated by
  a patch. That is why the owner reviews them.

## 10. Not in scope

- The core's own reports, which have their own style and are in English.
- `death.own_ready` (§5.3).
- Wide tables of the boss page as cards on a phone.
- ~~A tooltip on a player's own defensive: they know their buttons.~~ Asked for on 2026-12-23: §6.4.
- New sections. The contacts come next, in their own pull request.

## 11. Outcome, 2026-12-23

The nine tasks are built. The pages of our four nights and of both bosses were written from the lab's
database, with no report reloaded and no point spent. The four measures files are byte for byte those of
before.

### Each state, on the real nights

The counted deaths of each night, by class (§4.1):

| Class | Ula'tek, 16 December | 17 December | 21 December | Coiled Altar, 7 December |
| --- | ---: | ---: | ---: | ---: |
| Mécanique mortelle | 0 | 0 | 2 | 9 |
| One-shot | 8 | 9 | 8 | 20 |
| En moins d'1 s | 36 | 43 | 51 | 9 |
| En 1 à 3 s | 49 | 44 | 48 | 18 |
| En plus de 3 s | 7 | 12 | 8 | 4 |
| Chute | 0 | 0 | 0 | 3 |
| Indéterminé | 0 | 0 | 3 | 7 |
| **Counted deaths** | **100** | **108** | **120** | **70** |

Only the Coiled Altar's file reads falls. What each player still had at those deaths (§5.1), and the
consumables, which have a row only where one was ready, drunk or on cooldown (§5.4):

| Column | Ula'tek, 16 December | 17 December | 21 December | Coiled Altar, 7 December |
| --- | ---: | ---: | ---: | ---: |
| Défensif prêt, pas utilisé | 22 | 26 | 38 | 24 |
| Défensif pas touché du pull | 55 | 40 | 54 | 19 |
| Défensif actif | 3 | 3 | 4 | 2 |
| Tous déjà utilisés | 16 | 16 | 18 | 11 |
| On ne sait pas | 4 | 23 | 6 | 14 |
| Consumable ready | 4 | 6 | 4 | 6 |
| Consumable drunk | 0 | 5 | 3 | 0 |
| Consumable on cooldown | 4 | 8 | 3 | 6 |

The spells and the monsters (§6):

| Page | Spells | with a sentence | with one caster | with a share of a life | Monsters | with a sentence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ula'tek, 16 December | 18 | 13 | 15 | 16 | | |
| Ula'tek, 17 December | 19 | 12 | 15 | 17 | | |
| Ula'tek, 21 December | 17 | 13 | 13 | 15 | | |
| Coiled Altar, 7 December | 16 | 4 | 16 | 13 | | |
| Ula'tek, our nights | 12 | 12 | 9 | 11 | 14 | 12 |
| Coiled Altar, our nights | 4 | 4 | 4 | 2 | 5 | 3 |

On the six pages, every name that opens a tooltip has one, no tooltip is without a name, and none is
written twice.

What no real page reaches, and why. The tests alone exercise these:

| State | Why it does not occur |
| --- | --- |
| A fifth night, left out of the two widest tables | The lab holds three of our nights on Ula'tek and one on the Coiled Altar |
| A burst with no time | Every burst's last hits since the player's previous death make up 70 % of a life |
| A spell with no icon | The log names one for every ability that killed |
| A boss with no file | Both our bosses have one |

Over the database, 514 deaths before a loss are a burst or an attrition. No burst took more than 3 s and
no attrition 3 s or less. One attrition has no time, on a kill of another guild.

### In a browser

At 1,440 and 1,024 pixels, no table of the six pages is wider than its frame. At 375 pixels none is on
the night pages, and the wide tables of the boss pages still scroll in their frame, as §10 accepts: 39 of
42 on Ula'tek's, 3 of 12 on the Coiled Altar's. The page itself never scrolls sideways. Both themes were
read, and a tooltip was opened with the keyboard alone.

### The end-to-end tests

The three tests of `tests/e2e/test_lab_e2e.py` pass against the real API, for 194.63 points on the hourly
counter, whose hour began with them. The new checks add no request: a spell explained on both pages, a
monster and a caster on the boss page.

### Where the build left the plan

- **The time a death took** stops at the player's previous death and counts only the hits that took
  something (§4.1's note). Three deaths of 514 read otherwise; no class changes.
- **A zero** is dimmed in the damage tables and in the eggs' spreads too, as §3 says of every table.
- **The sentences on defensives and consumables** were reworded: the plan's claimed more than the log
  shows. The consumables' note gained its badge.
- **A hit that took nothing** gives no share of a life, so that a hit means the same thing everywhere.
- **« Une fois sur dix »** is said from ten direct hits only: below that, none is one in ten.
- **A tooltip says what it is read on** and carries its badge (§6.2's note).
- **« Comment une mort arrive »** is one macro. The two pages had drifted apart, and the boss page now says
  what a fall is.
- **« Pas le temps de réagir »** is gone from the rule of « En moins d'1 s »: the log does not show it (§9).
- **Six sentences** were reworded, five of them from what our own logs show: a Rawling comes out of an
  egg once delivered, two carriers who touch nearly always lose both, and a big egg taken to the cauldron
  gives a weakened Doomscale.

### The defensives' tooltips (§6.4)

Built the same day, and read on the same four nights, with no point spent. The four measures files were
then byte for byte what they had been.

On 24 December `data/defensives.toml` changed: Devourer's Blur entered it, and **Mirror Image and Greater
Invisibility left it**, which reduce no damage since patch 12.0.0. The four nights were loaded again with
that list, in a trial database, and every count below and in the next section was read there. The share of
deaths with a defensive ready moves on two nights, from 34.3 to 37.1 % on 7 December and from 31.7 to
30.8 % on the 21st. The kills of other guilds were not loaded again, so what they had ready is still the
earlier list's.

| Night | Tooltips | With a death where it was ready | With one where it was not touched | With neither |
| --- | --- | --- | --- | --- |
| Coiled Altar, 7 December | 34 | 18 | 17 | 8 |
| 16 December | 37 | 14 | 21 | 9 |
| 17 December | 37 | 22 | 28 | 3 |
| 21 December | 38 | 19 | 29 | 4 |

All 146 have a sentence and a base cooldown. Each count agrees with its row, on the 166 names of
« Lesquels » and the 146 rows of the detail. The longest has 15 lines and is 343 pixels high, and stays
inside a window of 1,366 by 650 pixels, and a phone's, wherever the pointer is. Two players played two
specialisations in one night, but no defensive has another base cooldown in their second one: « 45 s ou
1 min 30 » is held by the tests alone.

Two reviews read them before the owner. The sentences' found eight to correct, among them Lichborne,
whose talent no longer reduces damage, and Vanish, to which talents add a shield or a heal. The code's
found the cut tooltip above, and tests that several mutations passed.

### What a defensive takes off (§6.5)

Built on 2026-12-24 and read on the same four nights, which are all within 28 days of one another. A page
takes under a second.

Of the 146 tooltips, 66 give a figure and 80 are of a defensive that is not measured, since it reduces
nothing. None says « pas assez de coups comparables » : four nights are enough. A single pull is not, and
its tooltips do say it (the end-to-end test's pull, 4 of 11).

| Night | Deaths with a defensive ready | One would have covered the blow | None would have | Not said |
| --- | --- | --- | --- | --- |
| Coiled Altar, 7 December | 26 | 5 | 3 | 18 |
| 16 December | 22 | 3 | 3 | 16 |
| 17 December | 26 | 7 | 4 | 15 |
| 21 December | 37 | 9 | 9 | 19 |

« Not said » is most of them: a defensive that reduces nothing, one against magic alone, no figure, or a
blow with no overkill in the log. With the defensives not touched of the pull, 75 deaths had one that
would have covered the blow, 56 had only ones that would not, and 149 are not said.

The figures agree between players: Barkskin 30 %, Obsidian Scales 30 %, Astral Shift 40 %, Survival of the
Fittest 40 and 41 %, Die by the Sword 29 and 30 %. Blur reads 25 % on Devourer and 35 % on Havoc, and a
player of both on one night has the two. Unending Resolve reads 24 % on one warlock and 38 or
39 % on the others. No defensive read 0 %, and none against area damage lacked one of its two figures: the
tests alone hold those.

A review computed all of it again from §6.5's words, before reading the code: every pair and all 152
verdicts were the same. That was before the list changed. It then tested the method on the data:

- **What it found wrong is corrected above.** Fortifying Brew was said to fall short though it adds
  health, and Die by the Sword though it parries. Defensive Stance made one warrior's Die by the Sword
  read 39 %. A demon hunter's second specialisation gave a figure to a defensive it is not listed with.
- **The thresholds hardly matter.** No figure moves by more than 2.8 points with 3 to 20 covered hits, 10 to
  100 bare ones, or 2 to 8 pairs. One boss or one night alone moves one by 3.9 at most.
- **Few verdicts are close.** There are now 133, and 3 points more or less in the figure change 11.
- **« Aurait suffi » often buys little time.** The health left would have been 7 % of a life at the median.
  In 54 of the 77 cases that is less than a living player of that moment took in the next 2 s, reduced
  alike and healing aside. This was computed by a script outside the lab, so no page states it; the
  pages say « pas contre le suivant ».
- **Not explained:** Icebound Fortitude reads 31, 36 and 42 % on three Blood death knights.
- **A defensive against magic** is measured on every hit, whatever its school, since the lab keeps none: 7 of
  its 71 pairs read under 5 %, so its figure is a little low. The tooltip says « tous coups confondus ».

A second review read the code and changed it in 109 ways: 37 passed the tests. None of the queries was
wrong on our nights, but a hit's number starts again in each pull, and no test held two pulls. The tests
that were missing are there: of the 32 changes made again, the ones that mattered and a few more, all are
caught. One night loaded from two loggers would count its pairs twice; none is.

The first wording, « n'aurait pas suffi contre ce coup » on each death, took two lines a death and made
the longest tooltip 507 pixels high. One line a death makes it 380, inside both windows of §6.4.

### The delivery of both

On 24 December the lab's own database was loaded again whole, the kills of other guilds with it, and the
pages of the four nights and the two bosses written from it. The two shares of ready defensives named
above are the only figures of the measures files that moved. The three tests of
`tests/e2e/test_lab_e2e.py`, which now look for the defensives' tooltips and for what a reduction is read
from, and the one of `tests/e2e/test_lab_references_e2e.py` pass against the real API. What they cost was
not read.

### Left open

- **Four of the 31 sentences rest on little**, as the owner was told before keeping them: Toxin Cloud
  Stalker, which no guide names; Deadly Venom and Mother's Wrath, inferred from our logs; Weakened
  Doomscale, of which the guides say little.
- A dimmed zero has a contrast of about 2.6 to 1 in the light theme.
- An attrition of 3.00 to 3.05 s reads « 3,0 s » under « En plus de 3 s ». The class is right.
- Two players of one name on two servers have two rows of the same name.
- Older assertions of `tests/e2e/test_lab_e2e.py` still look for a text in a whole page inside an `assert`.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-readability` plan (pull request #78): "Conflicts found"

Each is a place where the design and the code, or two parts of the design, disagree, or where the
design leaves a choice open. The plan picks one side and says why. Those marked † were corrected in
the design with this plan.

1. **« Tous déjà utilisés » (§5.1) vs its counts (§5.2).** † The rule says that each defensive was used,
   and over or recharging. The design's counts also took in deaths where one of them was only seen
   pressed, or not judged, and there the log does not say that it was over. The rule stands: such a
   death is in « On ne sait pas ». Between 1 and 5 deaths a night move from one column to the other,
   and no other column changes.
2. **A share of a life (§6.1) vs a hit worth thirty lives.** † Coiled Altar's Gravebound takes 3,463 %
   of a life. A share at or above 100 % reads « une vie entière ».
3. **« Whether it also hurts over time » (§6.1).** « Aussi » is true only beside a direct hit. Without a
   share to state, the tooltip says « Blesse sur la durée. ».
4. **« Used it in another pull » (§5.1) vs the deaths after a loss.** The table reads the deaths before
   each loss, so a defensive seen used only at a death after one is not known to be there. It is left
   out, like one never used.
5. **A burst with no time.** The view gives none when the hits of the last minute do not make up 70 %
   of a life. None of the 514 deaths of the base is in this case. Were there one, it would read
   « Indéterminé »: its class cannot be told, and is never guessed.
6. **The view `killing_abilities` loses its only reader.** The night page now counts from the deaths
   themselves, since a class needs each one's time. The view stays, with its tests: a session queries
   it, and nothing it says became false.
7. **Where a monster has its tooltip (§6.1).** On the boss page, in the headings of « Les adds » and in
   the damage tables. The night page names monsters only inside tooltips, which cannot hold another.
   Nor can the heading of a folded table, which is a button already.
8. **A column's tooltip vs its row's.** Some rows already have a tooltip and the keyboard's focus. A
   column repeated for each night takes the focus once, on the first night, so that the keyboard does
   not stop at the same sentence four times. The pointer opens it everywhere.
9. **No digit in a sentence (§6.3) vs a note's same rule.** One function decides for both,
   `figures.states_a_figure`, moved from `notes.py`.
10. **The day the sentences were reviewed (§6.3).** `verified` is the day the owner reads them, not the
    day they were written. The patches of Task 8 carry the day of this plan, and its Step 3 says when
    to change it.
