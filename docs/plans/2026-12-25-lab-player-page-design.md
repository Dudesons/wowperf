# The raid lab's player page: what one raider can work on

**Status:** the page's reader, its blocks and the two streams it needs were decided with the
repository owner on 2026-12-25, in conversation (§2). He approved this document the same day, the
choices taken while writing among them ("Oui, passe au plan"). The first slice is built and was run
live on 2026-12-26 (`docs/plans/2026-12-25-lab-player-streams-plan.md`). The second, the command, the
page, the situation and the damage block, is `docs/plans/2026-12-26-lab-player-damage-plan.md`. The third,
the cycle block, is `docs/plans/2026-12-26-lab-player-cycle-plan.md`. The fourth, the survival block, is
`docs/plans/2026-12-26-lab-player-survival-plan.md`. The four are merged. The fifth, what moved and the note, is
`docs/plans/2026-12-26-lab-player-moves-plan.md`.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout;
`docs/plans/2026-12-22-lab-any-boss-design.md`, whose measures, verdicts and notes it reads one
player at a time, which that design's §13 left out; and `docs/plans/2026-12-23-lab-contacts-design.md`,
whose reading of a kill at our own moments it reuses.

## 1. The question

A night page says what the raid should work on. The raid leader also wants to help one raider who
falls behind: where their damage, their cycle, their survival and their placement stand, "as a
coaching staff would", and with the comparison kept fair when the players compared received a Power
Infusion and ours did not.

One hand-made analysis did this once, for two Affliction warlocks on one night
(`out/atelier/coiled-altar/affli*.py`, git-ignored). It compared them with the first five rows of the
specialisation's ranking, over Stage One, from spell lists typed by hand. It read no item level, no
Power Infusion and no Bloodlust. The page designed here does for any specialisation on any boss what
that analysis did for one, and says where a comparison is not fair instead of printing it.

## 2. Decisions

Taken with the owner on 2026-12-25:

- **The page is written for the player**, and the raid leader hands it over. It compares the raider
  with players of other guilds, who are never named, and with the raider's own earlier nights. It
  names no teammate. A table of the whole roster would be a page for the raid leader, and is not
  designed here (§13).
- **Five blocks**: damage, cycle, survival, placement, and what moved since the night before.
- **The upkeep of damage over time and of buffs is part of the cycle block**, as the Mythic+
  comparison has it. It is not optional.
- **A comparison is made at an equal situation, and no figure is corrected.** A raider who received
  no Power Infusion is read against players who received none.
- **The two event streams upkeep needs are fetched for our pulls and for the kills** (§7). He allowed
  a probe of their cost, which spent 31 points.

Taken while writing, and confirmed by the owner with the document:

- **No rule of a class is written by hand.** The players of the same specialisation in the kills are
  the model. The master design refuses rotation rules (§2.6), and the raid design says "The sample is
  the cooldown database" (§6.3). Both hold here.
- **The peers are every player of the specialisation in the kills the night page already reads**, not
  a sample of five (§3.2).
- **Where fewer than three peers share the raider's situation, the damage block shows no band**
  (§4.3). The conversation offered damage read outside the windows of Power Infusion instead. That
  reading flatters us: a Power Infusion falls on a player's burst, so what is left of a peer once its
  windows are taken out is their weakest stretch.
- **The page says "tu".**
- **Healing done stays out**, as the project has left it since the healer slice.

## 3. Who is compared with whom

### 3.1 The raider

A raider is a name and a server: an actor id holds within one report only (`views.py`,
`player_pulls`). The page is for one raider, one boss and one night, with the two nights before it.

A page reads one specialisation, the one the raider played on its night. A night on which they played
another is left out of the columns, and the page says so. Six of the 29 raiders the lab holds appear
under more than one.

### 3.2 The peers

A **peer** is one player of the same class and specialisation in one kill. The kills are those
`kills_near` chooses for the night (`level.py`): the same boss, difficulty, raid size and patch, the
nearest to our item level. Every other figure of the night page is read on them, so the two pages
agree.

What the lab holds today, on Mythic Ula'tek: 63 kills and 1,260 player rows, over 38 specialisations.
Most of ours have 40 to 104 peers. Four are thin: Frost Mage 5, Devourer Demon Hunter 15, Subtlety
Rogue 19, Beast Mastery Hunter 25.

Survival and placement depend on the role more than on the specialisation. Those two blocks read the
peers of the same **role** as the lab stores it (`damage`, `healer`, `tank`). The 63 kills hold 881,
252 and 127 player rows of the three.

### 3.3 Fewer than three

Below three peers a block draws no band and says how many there were. It still shows the raider's own
nights. Three is the core's threshold for a median (`sample.py`, `MIN_SAMPLE_FOR_AGGREGATE`).

### 3.4 The same moments

Our pulls end earlier than a kill, and a raider dies before a pull ends. A rate read over the whole of
both would compare different moments of the fight.

`kill_cut.py` already answers this for the night page. Here the cut is made by the raider: in each
phase, how long they were alive in each of their pulls, up to their death or to the pull's loss. What a
peer does at a moment counts for the share of the raider's pulls in which they were still alive then.
A peer's own death ends their reading in the same way.

Our pulls are read up to their loss, as everywhere in the lab: after the fourth death or a wipe call,
nobody plays.

### 3.5 How a comparison reads

A peer gives one figure. The block draws the peers' **median**, the **middle half** of them as a band,
and the raider's figure on each night as a mark. The full range and the number of peers are in the
tooltip. There is no mean, no rank and no percentile. One drawing serves every row of every block.

The page describes and does not judge. It says that the raider casts a spell half as often as the
peers; it never says that this is a mistake.

## 4. The situation

### 4.1 What a raider received

The buff stream (§7) names who gave each buff. A buff is **received** when its source is another
player, or another player's pet. The page lists what the raider received and for what share of their
time alive, beside the peers' median. It names the giver by class and specialisation.

### 4.2 Which of them change the comparison

One data file, `data/lab/received.toml`, names the buffs one player gives another that raise the
damage of whoever holds them. It holds one entry today, Power Infusion, with the day it was checked. It
is game data, held as `data/defensives.toml` is, and not a rule of play.

Two others need no entry:

- **An Augmentation Evoker's buffs.** The lab already moves the damage they add to the Evoker, as
  Warcraft Logs does (`damage_done.support_id`, `subtracts`). A raider's damage is theirs alone on
  both sides.
- **Bloodlust.** The whole raid has it. When it falls differs, and the cut of §3.4 sets both sides at
  the same moments. The page states the share of time alive under it, ours and the peers'.

### 4.3 The rule

A raider **receives** an entry of the file on a night when they held it in at least half of their
pulls. A peer receives it when they held it at all in their kill. The damage block reads the peers in
the raider's own situation, and names the group in words: « comparé à 14 Mages Arcanes d'autres
guildes, sans Infusion de puissance ».

With fewer than three such peers the damage block draws no band and says why (§2). The blocks an entry
does not decide keep all the peers: shares by target, the mix of spells, upkeep, survival.

Measured on the lab's database, from the casts, which name their target on both sides: 349 Power
Infusions given in our 137 pulls, to Windwalker Monks, a Balance Druid and Assassination Rogues, one a
pull in 228 cases of 288. In the kills, 486 given, to Assassination Rogues, Marksmanship Hunters and
Windwalker Monks first, most often five a kill.

### 4.4 What the page states and does not use

Stated beside the peers', and used for no choice: the raider's item level, and the share of their
pulls that came after their first death.

> **Amended 2026-12-26.** This said "the time they spent dead". A player brought back is alive again,
> and the damage block reads nobody past their first death, so what it states is how much of the pulls
> it does not read, under that name. The time spent dead belongs to the survival block, which has the
> resurrections to read it from.

Not read at all: talents, hero talents and gear. The lab fetches none of them for a kill (§12).

## 5. The blocks

Every figure is a measure (§6). A row's badge is the lab's: `mesuré` for what the log states,
`dérivé` for a figure of ours over it.

### 5.1 Damage

- **Damage a second alive**, by phase. Damage is counted as the view `player_damage` counts it
  (`views.py`): pets with their owner, support damage moved.
- **By type of enemy and phase**: the share of the raider's damage, and the rate.
- **The situation**, as one line above the block (§4).

A healer's page has no damage block.

### 5.2 Cycle

- **Spells a minute alive**, one row per spell the raider cast or that at least half the peers cast.
  A spell most peers cast and the raider never did has a row that says so.
- **Throughput cooldowns**, those `data/throughput_cooldowns.toml` lists for the class: presses
  against what the cooldown allowed over the time alive, and the moment of the first press.
- **Time without a cast**: the gaps of more than three seconds between two casts, as a share of the
  time alive. A channelled spell leaves such gaps by nature, so the figure means nothing alone. It is
  shown against the peers only, who channel the same spells. `dérivé`.
- **Upkeep on enemies**: each debuff the raider or their pets put on an enemy, as the share of that
  enemy type's time alive it covered. Bosses are read by phase, adds over `add_lives`. The intervals
  come from the core's own pairing (`domain/debuffs.py`, `pair_debuffs`), which keys a target on its
  game id and instance.
- **Upkeep on oneself**: each buff the raider gave themself, as a share of their time alive.

An upkeep row is shown where the peers' median is a tenth of the time or more, or where the raider's
own figure is. That is the core's floor (`uptime.py`).

*Amended while building it (2026-12-26), each on a measure of the lab's own rows:*

- *A boss's time is read from the raid's first hit to its last in each phase. A boss that comes and goes
  inside a phase, such as Ula'tek's tail, has no life in the log, which does not always say when a debuff
  left it either.*
- *A type of add is read where the log gives the death of at least half its copies. The page names the
  others: their time alive is not known.*
- *What bears the name of a spell pressed is in the tables, and the rest, procs and trinkets for the
  most part, is folded under them: 25 of a raider's own buffs pass the floor on an average page, against
  6 that they press.*
- *Where a listed cooldown is cast under its own id, only that id counts as a press: the log writes each
  pulse of a Divine Hymn as a cast of its own.*
- *A cooldown's band is that of the peers who pressed it at all, since talents are not read.*
- *An enemy the raider did not meet that night has no row.*
- *A spell's echo under a second id, a Charge's landing or a Throw Glaive's bounce, is no press. A proc or
  an automatic effect the log writes as a cast cannot be told apart: it has a row, and it breaks a
  silence, on both sides alike, and the page says so.*
- *A buff put on before the pull and never touched has no band. A pull of ours that our aura table shows
  it in is left out rather than read as 0 %, and so is a peer never seen with it.*

### 5.3 Survival

All of it is on disk today.

- **Deaths before the loss**, a hundred pulls, and by what. The peers' deaths count at our moments.
- **What the raider still had at each death**, from `death_defensives`. The lab judges no kill, so
  this row has no band.
- **Defensives pressed**, ten minutes alive, from the casts of `data/defensives.toml`.
- **Hits taken** from each ability `contacts.py` measures, ten minutes alive, and the share that found
  the raider already hurt, by that module's rule.

A lab page may not link to another lab page (`tests/lab/page_rules.py`: a link is an anchor, a
Warcraft Logs report or an icon). Each death therefore links to its moment in the report, and the
death cards stay on the night page.

> **Amended 2026-12-26**, while planning the block
> (`2026-12-26-lab-player-survival-plan.md`), from what the database holds. The owner confirmed it
> the same day.
>
> - *The rest of the raid is read too.* The median and the middle half of the others of the raider's
>   role, in the same pulls, nobody named. Beside the kills alone, each raider would answer for what
>   the whole raid takes.
> - *The kills' players are added up, without a band.* Each is one pull of two minutes at our moments,
>   so their median is zero for a death and for most hits, whatever the rate.
> - *Defensives are read beside the specialisation*, not the role: another class does not have them.
> - *A death links to its pull*, as on the night page, with its moment written beside it. No link to a
>   moment has been checked.
> - *The time spent dead is not shown* (§4.4). Hardly any of our dead come back before the loss, so it
>   says what the share after the first death already does.

### 5.4 Placement

The last slice, with a short design of its own once the roadmap's "Where we stand" is designed. The
contacts design measured that a map only helps where our places differ from the kills'. This block
shows those places for one raider, against the peers of their role.

> **Amended 2026-12-26** by that design, `2026-12-26-lab-player-placement-design.md`, for the owner to
> review. Where a raider stands proved to be the raid's plan, and no more unlike the peers than a peer is. The
> block reads how they move instead: their silences while running and while standing, and the moments where
> they run well beyond the players of their *specialisation*, each with its map.

### 5.5 What moved

Each measure of the page over its night and the two before, with the lab's verdict against the night
before (`measures.py`, `judge`): `mieux`, `moins bien` or `flou`. One raider's pulls are noisier than
the raid's, and issue #91 already counts three verdicts in four unclear at the raid's scale. Most rows
will read `flou`, and the page says what that word means.

> **Amended 2026-12-26**, while planning the slice (`2026-12-26-lab-player-moves-plan.md`), from what the
> database holds. The owner confirmed it the same day.
>
> - *A verdict is given to the few measures with a good way to move*, eight on the middle page, and not to
>   each of about 160: luck alone would make some fifteen clear.
> - *An earlier night is read at tonight's moments.* A rate depends on when a pull ends, and a raider who
>   lives longer in P2 would read as one who does less damage.
> - *The word is `pas net`*, as on the night page, and not `flou`.
> - *A point can follow a measure with no good way to move*, which then reads `plus` or `moins`.
>
> Built, over the 53 pages with a night before: five to 21 judged rows, eight on the middle page; one
> verdict in four clear between two nights, one in ten within a single night; nine pages with none clear.
> No raider's situation differed between two nights, so the refusal of a verdict on damage has run on made-up
> nights alone.

### 5.6 The opening

The page opens on a note, as a night page does: a headline, a summary, and what to work on, in order.
The file is `notes/players/<player>-<code>-<encounter>.toml`, beside the database. The rules are the
night note's (`notes.py`): it names measures in braces, states no figure, a session drafts it and the
raid leader alone validates it. A page with no validated note opens on its measures.

The roadmap's Mythic+ opening moves the note's module to where a run page can read it. This slice
comes after that move, or makes the same one.

> **Amended 2026-12-26.** The move is done (`domain/report/note.py`). A note that names another raider of ours
> is refused, since the page is handed to one person. The owner confirmed it the same day.

## 6. Measures

`Measure` does not change. A raider's measure is an ordinary one whose parts are that raider's: one
part per pull, an amount and what it is out of (`measures.py`). `judge` and `read_measure` read it as
they read any other. Its key starts with `player.`, and the page's measures are also written to a
file, as a night's are.

One unit is added: an amount a second, for damage.

> **Amended 2026-12-26.** `Better` gains `neither`, for a measure with no good way to move, and `Verdict` gains
> `more` and `less`, which such a measure alone can be given.

The peers do not fit `Measure.parts`, which is keyed by pull: two peers of one kill would share a key,
and their figures are not pooled but set side by side. A separate pure function gives one figure per
peer, cut at the raider's moments, and the band of §3.5 from them.

## 7. Data

### 7.1 Two streams

Both are read over a pull's whole window, on our pulls and on the kills.

| Stream | Request | Rows carry |
| --- | --- | --- |
| Debuffs on enemies | `ENEMY_DEBUFFS_QUERY`, which the core already sends for Mythic+ | the source, the target and its instance, the ability, the type |
| Buffs on players | `events(dataType: Buffs, hostilityType: Friendlies)`, a new query | the same, and the source on every row |

Measured on 2026-12-25, on one Mythic Ula'tek pull of ours of 282 s and one kill of 591 s, 20 players
each:

| Stream | Our pull | The kill |
| --- | --- | --- |
| Debuffs on enemies | 13,250 rows, 2 pages | 40,861 rows, 5 pages |
| Buffs on players | 50,739 rows, 6 pages | 104,347 rows, 11 pages |

The four reads and a budget reading spent 31.07 points for 24 pages. Another session was spending at
the same time, so the cost of one stream alone is not known better than **about a point a page**.

### 7.2 Why not what is already on disk

Each hit dealt carries a `buffs` field, on both sides, at no cost. The probe set it against the
stream:

- For Power Infusion the two agree on 99 % of the seconds in which a receiver lands a hit (247 of 247,
  270 of 271 and 235 of 236 on our pull; 544 of 547 and 563 of 567 on the kill).
- For upkeep in general it cannot serve. Of the buffs a player held for a tenth of the fight or more,
  about half are never named on a hit: Battle Shout, Devotion Aura, every heal over time. Warcraft Logs
  chooses what the field holds, and states no rule for it.

The aura table the lab holds for our pulls does not serve either: it files a buff under whoever gave
it. A Power Infusion sits in the priest's table and not in the receiver's. Checked on the probed pull
against the stream: read as the bands each actor **gave**, 913 of the 916 buffs the two share agree
within a second and the stream holds none the table lacks; read as the bands each actor **held**, 801
of 873 agree and the stream holds 716 the table lacks. The comment above `AURA_TABLE_QUERY` in
`queries.py` says the table is "what the player carried"; the first slice checks every pull of ours
and then corrects it.

So the stream is the one source, for upkeep and for the situation alike.

### 7.3 Optional, as a mechanic's request is

A pull fetched before these streams existed is whole without them, by the rule the any-boss design
set for a mechanic's request (§5.1). The loader names the pulls that lack them, and each block that
reads them says on how many of the raider's pulls and of the kills it stands. Fetching again completes
a pull or a kill that lacks them and pays for nothing it already holds: `lab provision` for a report
of ours, `lab references` for the kills its draw chooses.

Writing the plan found a gap here. A kill the lab holds and the next draw does not choose is
completed by no command, so the first slice's "every kill holds its bands" (§9) is not reached by
the commands as they are. What to do about it is the owner's to decide, and is the first question
of the plan's "For the owner to confirm".

### 7.4 What is stored

Intervals, not events: the loader pairs each stream in Python and the database holds one row per band,
which is far fewer rows than the 150,000 events of one kill. The raw events stay in the raw store, so
a reload pairs them again.

- `enemy_debuff_bands`: the pull, the owner, the ability, the target's game id and instance, the start
  and the end. The core's pairing writes them: it folds a pet into its owner and keys a target on its
  game id, since one enemy can be logged under two actor ids.
- `buff_bands`: the pull, the source actor, the target actor, the ability, the start and the end. A
  pet keeps its own id as a source; a view folds it into its owner through `actors.pet_owner`, as for
  damage.
- `upkeep_pulls`: one row per pull whose two streams were read, with the version of the pairing and
  what did not pair. A pull with no row was not read.

The rule for buffs, tried on the probed pull: a band is keyed on its source, its target and its
ability. An application opens it and a removal closes it. A key whose first event is not an
application was on before the pull, and its band opens with the pull. A removal with nothing open, on
a key already seen, is counted and dropped. A band still open closes with the pull. The pull's 50,739
events gave 12,335 bands: 346 on before the pull, 208 removals dropped, 72 closed with the pull.

A buff on from before the pull and never touched during it leaves no row in the stream: food and
flasks, 139 of the 1,055 buffs of the aura table on that pull. Upkeep cannot see them, on either side.

The three tables are accurate while empty, so the schema's version stays 8 (`store.py`,
`SCHEMA_VERSION`): a database opened by this code gains them, and loading a report again fills them.

### 7.5 Cost

An estimate from one pull on each side, not a measurement:

| What | Pages each | Points |
| --- | --- | --- |
| Our 137 pulls | about 8 | about 1,100 |
| The 63 kills | about 16 | about 1,000 |
| A new night of 30 pulls | about 8 | about 250 more than today |

About 2,100 points once, which the 20 % reserve spreads over two hours. The first slice measures it
on the real store and writes the figure in the `wcl-api` skill. Each run that spends waits for the
owner's yes.

**Measured on 2026-12-26.** Our 137 pulls cost 698 points, at 4.9 pages a pull. The draw of the kills
cost 2,714: it follows the item level of our latest night, so 44 of its 50 kills were new to the lab
and were fetched whole, and 6 were completed. 57 of the 107 kills now held have no bands (§7.3).

## 8. The page and its command

`wowperf lab player <name> [--boss ID] [--night URL] [--data-dir DIR] [--out DIR]`. The night
defaults to the raider's latest at that boss. A name two servers share is refused with the choices.
It writes `players/<player>-<encounter>.html` and its measures file under `--out`. It is offline and
spends nothing.

The page is in French and holds to `tests/lab/page_rules.py`. Two rules are its own, each with a
test:

- no name of a peer, of their guild or of their server, as on the night and boss pages;
- no name of a raider of ours but the page's own. A priest who gave a Power Infusion is « un Prêtre
  Sacré ».

It is built on the lab's templates as they stand on the day. If the first slice of the common page
base (`2026-12-25-common-page-base-design.md`) has landed, it is built on that base.

## 9. Slices

One plan and one pull request each.

| Slice | Content | Done when |
| --- | --- | --- |
| 1 | The two streams, optional; the pairing; the three tables | Every pull and kill holds its bands. The Power Infusions received, read from the bands, equal those the casts give. The pairing's open and orphan intervals are counted and explained |
| 2 | The command, the page, the situation, the damage block | One real raider's page. Over our 29 raiders: how many have three peers in their situation |
| 3 | The cycle block, upkeep included | The same page, and how often each row's states occurred |
| 4 | The survival block | The same |
| 5 | What moved, the note, its skill | A page that opens on a note the owner validated |
| 6 | Placement | Its own design first: `2026-12-26-lab-player-placement-design.md` |

## 10. Tests

Test-first throughout, at the lab's three levels:

- **Unit**, pure: the cut by time alive, the peers' band, the situation's rule, the pairing of a buff
  stream, each measure on a hand-built pull.
- **Integration**, offline: the views on a small database built in the test; the page from synthetic
  raw files, with the sanctioned names only; the page's two naming rules.
- **End to end**: the two streams on fight 21 of the report the lab's other end-to-end test reads.

Each slice ends on a live run that reports how often each state it can reach occurred: a band drawn,
too few peers, no peer in the situation, a night left out for another specialisation, a pull without
the streams. A state that never occurs is a defect until it is explained.

## 11. Our pulls are wipes

All 137 pulls the lab holds of ours are wipes, and all 63 kills are of one boss. Two things follow:

- **Every comparison is at our moments** (§3.4). The page never sets a wipe's whole beside a kill's.
- **A boss with no kill drawn has no peers.** Coiled Altar is one. The page then shows the raider's
  own nights and says that it has no kill to read against.

## 12. Not known yet

- **How a Power Infusion that outlasts the buff is read.** The pairing of §7.4 was counted on 2026-12-26
  over our 137 pulls and 50 kills (`wcl-api` skill, "The buff stream and the enemy-debuff stream on a
  20-player pull"). It holds, but for two bands of 158 and 166 seconds on the kills' side, where two
  priests gave it to one holder and the log wrote one removal. The pairing is unchanged for two bands in
  2.2 million: the second slice, which reads the Power Infusions received, must not count a band's
  time past what the buff can last. It does not: `data/lab/received.toml` says how long each entry
  lasts, and a band counts for no more.
- **Whether a filter can narrow the buff stream** to the buffs a player gave themself. The lab filters
  the players' debuffs by ability; no filter by source has been tried. It is not assumed.
- **Talents.** Two peers of one specialisation may play two builds. The lab does not fetch a kill's
  talents, so the page cannot say. Its method section says so.
- ~~How many verdicts will be clear for one raider~~: one in four of those given (§5.5).
- **Whether three coarse roles are enough** for the survival peers: a melee and a ranged damage dealer
  are not hit by the same things. Measured on 2026-12-26: the widest
  gap is on Caustic Waves, of which the kills' melee players take a third more than an even share, and
  ours do not. The survival block keeps the three roles and says so.

## 13. Not in scope

- Healing done, and mana.
- A table of the whole roster, for the raid leader.
- Talents, hero talents and gear compared.
- A timeline of the opening casts, which the hand-made analysis had.
- More kills drawn for a thin specialisation.
- The buff stream in place of the twenty aura tables a pull of ours costs today. It may be a saving;
  it changes what the death cards read, and is another piece of work.
- A link from a death to its card on the night page, which the lab's page rules forbid.
