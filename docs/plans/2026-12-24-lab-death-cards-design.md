# The raid lab's death cards: what happened to this player?

**Status:** the page and its card approved by the repository owner on 2026-12-24, on a throwaway
preview of two real deaths. This text adds what every death of our five nights then showed (§9),
and waits for their reading. Nothing is built.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout, and
`docs/plans/2026-12-23-lab-readability-design.md`, whose words, tooltips and tables it reuses.

## 1. The question

The night page says what to work on, for twenty players over thirty pulls. The raid leader then
talks to one of them, about one death, and has nothing to show. The page names the ability that
landed the last blow, and that is often not what killed: on 23 December, of the 110 deaths that took
several hits, the named ability did less than half of the final fall (§4.3) in 60.

One example is pull 22's first death, named Caustic Waves. The wave took the last 15 % of a life. The
rest had gone, second after second, to an egg being carried and to one that had hatched.

A **death card** shows the ten seconds before one death. The core's Mythic+ report has one; this one
is the lab's own, in French, on a raid night, with the life the log states rather than a rebuilt one.

## 2. Decisions

Taken with the owner on 2026-12-24:

- **A page of its own**, one per night and boss, opened from a death on the night page. A night has
  about 120 cards, which would drown the night page.
- **In the order of the pulls, with a choice of player**, to show someone all their deaths.
- **The counted deaths alone**, those up to each pull's loss, as everywhere in the lab.
- **The card's form**: the life, what hit, the player's defensives, what the others could have given,
  and the hit-by-hit list folded.

Taken while writing, for the owner to confirm by reading:

- What each ability took is given over the ten seconds **and in the final fall**. The preview had the
  first alone, and it misleads: damage healed since still leads the table. In 195 of 439 deaths the
  first ability of one is not the first of the other.
- A teammate's external is listed as available only while that teammate is **alive**, and as « pas
  touché du pull » only if they pressed it at some counted death of the night. The preview did neither.
- The sentence under the title names no gender: the page knows no player's pronouns.

## 3. The page

`wowperf lab night` writes one more file beside the night page, `<code>-<encounter>.deaths.html`. It
spends nothing and asks nothing of the user.

- **From the night page**, each death's mark on the pulls' timeline becomes a link to its card, with
  the tooltip it has today. The method says that the cards are in a second file, to be shared with the
  first.
- **At the top**: the boss, the difficulty and the date, a link back to the night page, and a list to
  choose a player, « Tous les joueurs » first. Choosing one hides the cards of the others and the
  pulls left without a card. Before the script runs, and without it, every card shows.
- **Then a title per pull**, with its number, its duration and how it ended, and its cards in order.
- **A card's address** is `#pull-22-1`: the pull's number on the page, then the order of the death.

A night where nobody died before a loss has no such file: its page has no mark to link from.

## 4. The card

### 4.1 Its head

The pull, the order of the death, the clock and its class (« En 1 à 3 s »), as the night page gives
them. Then the player and the ability, with its icon and tooltip: « Emberkin, mort sur Caustic Waves ».
A fall, or a death that names no ability, says so in the night page's words.

One sentence follows:

> La vie était à 100 % à 9,4 s de la mort. Le coup fatal a pris les 15 % qui restaient. En dix
> secondes : 196 % d'une vie prise, boucliers compris, 95 % rendus en soins et 2 % en boucliers.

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
- A hit that took at least 8 % of a life carries its ability's icon.
- The final fall is shaded, « les 10 derniers coups, en 2,4 s ».
- With fewer than two readings there is no line, and the card says that the log does not give enough.

### 4.3 What hit

One row per ability. Badge: `dérivé`.

| Column | What it holds |
| --- | --- |
| Sort | icon, name, tooltip |
| Coups | how many in the ten seconds |
| Le plus gros | the biggest, in percent of a life |
| Vie prise en 10 s | all of them, as a bar and a figure |
| Dont la chute finale | those of them that took the last 70 % of the life |

- **The final fall** is the lab's own: the hits `death_speed` counts, which already class the death
  « En moins d'1 s », « En 1 à 3 s » or « En plus de 3 s ». A one-shot or a lethal mechanic has the
  fatal blow alone. A fall and an unjudged death have none, and the column is not drawn.
- **Order**: by the final fall, then by the ten seconds. The first row is what took
  the most of the last 70 %, which is not always the ability the death names.
- Damage counts what a shield absorbed and leaves out the overkill, as everywhere in the lab.
- Abilities that took less than 1 % of a life are counted on one last line, not listed.

### 4.4 The player's defensives

The states of the night page, one line per state that has something: prêt, pas touché du pull, encore
actif, terminé avant le coup, en recharge, on ne sait pas. Badge: `déduit`. A defensive never pressed
in the night is left out, by the night page's own rule, so both pages say the same. A potion or a
healthstone is on the same lines where the log judges one.

### 4.5 What the others could have given

The same states, each with its owner's name. Badge: `déduit`.

- Listed: prêt, pas touché du pull, pressé sur le joueur. Those on cooldown or not judged are counted
  on one line, without names.
- **An owner who was dead is not listed as able.** Dead means: they died earlier in the pull, and the
  log shows no cast of theirs since. The line « Porteur mort » counts these.
- Distance is not known, and the method says so: ready does not mean within reach.

### 4.6 Hit by hit

Folded: every hit, with its moment before the death, its ability, what it took and the life after it.

## 5. What is not there

- **No verdict.** Ready does not mean that it would have saved them. The card says what was there.
- **No kills beside.** What a kill's players live through before a hit is on the night page.
- **No healers' section**, unlike the core's card: who was healing whom is a question of its own.
- **No figure sent to the measures file.** A note is about the raid, and cites no single death.
- **No card for a death after the loss**: the raid had stopped playing.

## 6. Where it is read

Everything is in the lab's database: `death_detail`, `damage_taken`, `healing`, `death_defensives`,
`players`, `casts`, `deaths`. No request, no table, no change of schema, no night to load again.

| File | What it does |
| --- | --- |
| `lab/card_rows.py` | reads the ten seconds of each counted death of one night |
| `lab/cards.py` | turns them into frozen cards: the curve, the rows, the sentence. Pure |
| `lab/pages/deaths.html.j2`, `deaths.css` | draws them, and decides nothing |
| `lab/pages/players.js` | shows the cards of the chosen player, in the page's one script |

`kit`, the spells' and defensives' tooltips, `used_tools` and the death classes are reused as they are.
The ten seconds are the core's `RUN_UP_SECONDS`, which is also how far healing is stored.

## 7. What it changes in the project's rules

- **The script** of this page also hides the cards of the players not chosen. It writes nothing, reads
  no storage and measures nothing. `CLAUDE.md`'s table of the lab's exceptions says so.
- **Links between the two pages.** `tests/lab/page_rules.py` refuses any address that is not in the
  page, at Warcraft Logs or at the icon host. It takes the one sibling file a page may name, and no
  other.

Real names are on this page, as on the night page. It stays under `out/`, which git ignores.

## 8. Tests

- **Unit**: the curve's points, the final fall, the order, the 1 % floor, the sentence with and
  without the fatal blow's part, a dead owner, one come back to life, a fall, a one-shot, a death with
  one reading.
- **Page**: each mark leads to a card that exists; the page's rules; two externals of the same name;
  every card visible with no script.
- **Integration**: `lab night` writes both files from a loaded database.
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
- **Weight.** 120 cards make 1.8 MB, the night page being 0.5 MB, and are drawn in one second.

## 10. Risks

- **Two files to share.** A night page sent alone has marks that lead nowhere. The method says so. One
  file holding both was the other choice, at 2.3 MB for every reader, most of whom open no card.
- **A card can accuse.** It puts a name beside a defensive left unused. The owner decides who sees it.
  The page says « prêt », never « aurait dû ».
