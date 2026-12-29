# The raid lab's player page: what one raider can work on

**Status:** the page's reader, its blocks and the two streams it needs were decided with the
repository owner on 2026-12-25, in conversation (§2). He approved this document the same day, the
choices taken while writing among them ("Oui, passe au plan"). The first slice is built and was run
live on 2026-12-26 (the `lab-player-streams` plan, pull request #118). The second, the command, the
page, the situation and the damage block, is the `lab-player-damage` plan, pull request #123. The
third, the cycle block, is the `lab-player-cycle` plan, pull request #125. The fourth, the survival
block, is the `lab-player-survival` plan, pull request #128. The four are merged. The fifth, what
moved and the note, is the `lab-player-moves` plan, pull request #135.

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

> **Amended 2026-12-29.** Talents, hero trees and the four ratings are read on both sides, in a block of their own
> (`2026-12-29-lab-builds-design.md` §5). They do not enter the situation: a damage figure is still compared by what was
> received alone. Gear is still not read.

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
- *A damage cooldown pressed before the pull has no row in the log. Since 2026-12-28 the effect of its
  name, on as the pull starts, counts as a press at 0:00, for the raider and the peers. A press logged
  while that effect is still on is the same one: The Hunt's row comes when the leap lands. A cooldown
  whose effect bears another name, or that leaves none, stays unseen. Some effects also come
  without a press, by a talent: one gone by the time those usually last is no press, since nothing tells
  the two apart. A Restoration Shaman's Ascendance was read as pressed before the pull 35 times in the
  pulls held, each one gone within 6 s, the length of the free effect, where a press gives 18. A Blood
  Death Knight's Dancing Rune Weapon still on after its free 8 s is a press: 8 of the 11 held are.*
- *A player's spell the page names has a tooltip saying what it does (2026-12-28, the owner's request),
  where `data/lab/spells.toml` or `defensives.toml` has a sentence on it. The other names have none.*
- *How many pulls were started with a combat potion on opens the block (2026-12-29), beside the peers added
  up: `2026-12-29-lab-builds-design.md` section 4.*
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
> (the `lab-player-survival` plan, pull request #128), from what the database holds. The owner
> confirmed it the same day.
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

> **Amended 2026-12-26**, while planning the slice (the `lab-player-moves` plan, pull request #135),
> from what the database holds. The owner confirmed it the same day.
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
of the plan's "For the owner to confirm", now under "What its plans settled" below.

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
  talents, so the page cannot say. Its method section says so. (Since 2026-12-29 it does, and the page
  shows them: `2026-12-29-lab-builds-design.md` §5.)
- ~~How many verdicts will be clear for one raider~~: one in four of those given (§5.5).
- **Whether three coarse roles are enough** for the survival peers: a melee and a ranged damage dealer
  are not hit by the same things. Measured on 2026-12-26: the widest
  gap is on Caustic Waves, of which the kills' melee players take a third more than an even share, and
  ours do not. The survival block keeps the three roles and says so.

## 13. Not in scope

- Healing done, and mana.
- A table of the whole roster, for the raid leader.
- Gear compared. Talents and hero talents were here too, until `2026-12-29-lab-builds-design.md`.
- A timeline of the opening casts, which the hand-made analysis had.
- More kills drawn for a thin specialisation.
- The buff stream in place of the twenty aura tables a pull of ours costs today. It may be a saving;
  it changes what the death cards read, and is another piece of work.
- A link from a death to its card on the night page, which the lab's page rules forbid.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-player-streams` plan (pull request #118): "What the trial changed"

Each line is something the plan would have had wrong without the build.

1. **The fake API had to answer the two operations before any other test could run.** Every pull the fixture serves is asked for them, so Task 4 changes `tests/lab/fixture.py` first, and `GrowingNight` must not shift rows the fixture already places from the window asked for.
2. **Four existing tests pin what a pull asks for or stores**: the exact list of requests of a pull of ours, the reference profile's list of operations, and two that name the compressed files of a pull. They change in Task 4, and a fifth, end to end, in Task 7.
3. **The streams are asked for right after the core streams**, before the mechanics, the healing and the aura tables. Anywhere later and the tests that pin what a second run fetches of an unfinished pull would have moved.
4. **Only `NotInRawStore` means "not held".** The brief modelled the fetch on a mechanic's request; the trial pinned, with a refused answer and then with a defect made on purpose, that nothing else is caught: a quota refusal swallowed there would leave a whole night without bands and call the run done.
5. **A stream with a first page on disk and no second is not held.** The brief asked that one stream alone count as neither; the trial found the same hole one level down, between two pages of one stream.
6. **The default rows cannot tell two tallies of one stream apart** (1, 1, 1, 2, 1, 2), so `LabApi` gained two parameters and one test a pull whose six counts all differ.
7. **`lab references` reaches its line in one way only**: a chosen kill's report holds another boss's kill fetched earlier. The test is built on that, and the count is a set so that a report loaded twice counts once.
8. **`lab provision --fight N` loads the whole report**, so its line counts pulls it did not fetch. The test follows the line's own advice and checks that it goes away.
9. **`lab references` does not complete the kills it does not draw.** Found while pinning what a second draw fetches. It is the first question below.
10. **Three docstrings and one row of `CLAUDE.md` said that a pull or a kill already on disk costs nothing.** The docstrings, two of which are the commands' own help, are corrected in Task 6, and the row in Task 8.
11. **A parametrised test over query texts printed the whole query as its id**; it has `ids`.
12. **Three `ABOUTME` lines were over 100 characters** and failed `ruff`; the ones in the plan are the shortened ones.
13. **One defect in fourteen made in the loader changes nothing**, because a load deletes a pull's rows before writing them. Task 5 says so, so that nobody looks for the missing test.
14. **The lab's tests took 17 minutes in one process here**, not five, with another session working. The plan runs them in twelve processes, as the follow's plan does: 2 minutes 9 seconds on the final tree, lint and types included.
15. **The live run's count of Power Infusions first compared every band with the casts.** A band carried into the pull has no cast behind it, so the script of Task 9 sets those aside before it compares pull by pull. Its two queries that are not plain counts were checked on rows whose answer was worked out by hand, and the whole script was run on a database built from the fixture.

### The `lab-player-streams` plan (pull request #118): "For the owner to confirm"

Questions first, then the places where the plan departs from the brief or the design.

1. **The kills already held that the next draw does not choose stay without bands.** Design §7.3 says fetching again completes a kill, and §9 is done when every kill holds its bands. `lab references` provisions the kills it chooses, and it chooses by our latest night's item level: a kill drawn for an earlier night and not chosen again is given nothing, and `--count 63` would not help, since it would choose 63 kills that need not be the 63 held, and fetch each new one whole. Three ways out: (a) leave them, and have each block say on how many kills it stands, as §7.3 already asks; (b) a throwaway script that provisions each held kill once, which fixes the store and not the command; (c) a flag on `lab references` that provisions every kill held of a boss in place of drawing. I recommend waiting for Task 9's count, then (c) as one more task of this slice if any kill lacks its bands: the same gap will open each time the lab asks one more stream of a kill. (c) is not in this plan and was not built or tried.
2. **The comment above `AURA_TABLE_QUERY`** (design §7.2) is not corrected by any task before the live run, and by Task 9 only on your word. The core's Mythic+ buff comparison reads that table as what a player carried; if the table holds what a player gave, that is a finding about the core and an issue of its own.
3. **A debuff that was on an enemy before the pull is not rebuilt**, unlike a buff: the core's pairing counts its removal as an orphan, and this slice uses that pairing unchanged. Task 9 says how many there are. Rebuilding them means changing or forking the core's rule.
4. **The line's wording, and that it is a count.** It is yellow, on stderr, and does not change the exit code. `lab load --all` prints one line per report of ours and one for all the kills together.
5. **`UPKEEP_VERSION` is written and nothing reads it yet.** No page says "N pulls were paired under an earlier version", as the mechanics' pages do: there is no page, and no earlier version. The first change of rule will need that reader.
6. **A refresh or a stack change on a buff with nothing open, on a key already seen, is neither written nor counted.** The probed pull has none in 50,739 rows. A fourth tally would count them; I left it out.
7. **Band times are the log's own milliseconds**, as `ts` and `fights.start_ms` are, not milliseconds into the pull.
8. **The end-to-end test pins 12,335, 346, 208 and 72 exactly.** A change of the buff rule has to change them, with `UPKEEP_VERSION`.
9. **`lab follow` fetches the two streams too**, with no way to opt out: about 8 more pages a pull by the design's estimate. Its tests pass; how much later the page comes after a pull is not measured.
10. **The lab now depends on the text of a core query**, `ENEMY_DEBUFFS_QUERY`: a character changed there and every stored pull lacks the stream until fetched again. The line of Task 6 would say so at the next load.
11. **Beyond the brief's A to H:** the wrapper `pair_enemy_debuffs`, so that the loader calls one module for both pairings; `ReferencesOutcome.without_upkeep`; a third value returned by `_pull_rows`; `enemy_debuff_rows`, `buff_rows` and two parameters of `LabApi` in the fixture; the three docstrings that said a pull or a kill already on disk costs nothing.

### The `lab-player-cycle` plan (pull request #125): "What was measured first"

On a copy of the lab's database, over the latest Ula'tek night and the kills:

- **One press can be several rows.** Mutilate is written three times, under two ids, within 50 ms.
  Nothing else on a row tells an echo from a press.
- **An empowered spell has its `cast` row** beside its start and its end, so `cast` rows alone count
  presses on every class.
- **A proc can be written as a cast** (an Assassination Rogue's Fatebound Coin). No field tells it
  apart. Both sides are written alike, so the comparison holds, and the page says it.
- **A buff list is long and mostly not a choice.** 30 to 45 of a raider's own buffs pass a tenth of
  the time: procs, trinkets, runes. Those that bear the name of a spell the specialisation casts are
  few, and are what a player keeps up.
- **Not every add's death is in the log.** Of 17 types, 6 die in the log most of the time. The others
  leave without a death row, and their time alive is not known.
- **One name can be two ids** (Kingsbane, Crippling Poison), up at the same time.

### The `lab-player-cycle` plan (pull request #125): "The rules"

1. **Beside whom.** Every figure of the block is read beside all the peers, whatever they received
   (design §4.3), at the raider's own moments (`kill_cut.py`).
2. **A press** is a `cast` row, while alive. Rows of one name within 50 ms of the one before
   are one press. A spell is its name, so two ids of one name are one spell. An id four fifths of whose
   rows come within a second of a row of another id of its name is its echo, and no press.
3. **A spell has its row** where the raider pressed it tonight, or at least half the peers did. One
   pressed a minute or more, on either side, is in the table; the others are folded under it.
4. **A cooldown** is an entry of `data/throughput_cooldowns.toml` for the specialisation, under rule
   3, and has its row in that table alone. What a pull allowed is its charges, plus one for each whole
   base cooldown within the time alive. The figure is presses over that. Talents shorten cooldowns, so
   it can pass 100 %, on both sides alike.
5. **The first press** of a cooldown is a moment, the median of the pulls in which it was pressed. A
   peer's counts where at least one of our pulls was still going then.
6. **Time without a cast**: the gaps of more than three seconds between two rows of any kind, starts
   of casts included, as a share of the time alive. The pull's start and the end of what is read bound
   a gap too.
7. **Upkeep is the time covered**, the bands of one name joined. A row is there from a tenth of the
   time, for the raider tonight or in the peers' median.
8. **On a boss** upkeep is read by phase, in the phases the damage block reads. **On an add type** it is
   read over the lives of its copies, one that did not die living to the end of what is read. A type is
   read only where the log gives the death of at least half its copies, over everything read.
9. **What a player keeps up is what they press.** A debuff or a buff that bears the name of a spell
   of rule 3 is in the table. The others are folded under it.
10. **A buff from before the pull** that nothing touched has no band. A pull of ours whose aura table
    lists it all the same is left out, and so is a peer never seen with it, whose kill has no such
    table. The band is that of the peers who have it.
11. **A pull without its bands** says nothing of upkeep (`upkeep_pulls`), and the block says so.

### The `lab-player-cycle` plan (pull request #125): "For the owner to confirm"

1. The upkeep table shows what bears the name of a spell pressed. Everything else, procs and trinkets
   included, is folded under it, not dropped.
2. Add types whose death the log does not give are left out of the upkeep.
3. A cooldown's allowance uses the base cooldown, as everywhere else in the tool.

### The `lab-player-damage` plan (pull request #123): "The five footings"

Damage a second is set beside the peers in the raider's own situation (design §4.3). Where it cannot
be, the page says which of these holds, and the first that does wins:

| Footing | When | What the page draws |
| --- | --- | --- |
| `no_kill` | No kill of another guild is near enough to the night, or fewer than three are | The raider's nights alone |
| `few` | Fewer than three players of the specialisation in the kills | The raider's nights alone |
| `unread` | None of the raider's pulls that night had its buffs read | The shares by target beside every peer; the rates alone |
| `uneven` | Fewer than three peers received what the raider did | The same |
| `even` | Three or more did | The rates beside those, the shares beside every peer |

### The `lab-player-damage` plan (pull request #123): "What the trial changed"

- **The design says Bloodlust needs no entry (§4.2); it has one, of another kind.** The page states the
  time under it, so it needs the ids. They are in `received.toml` under `[raid_wide]`, which chooses no
  peer.
- **A band counts for no more than the buff lasts.** The design left this open (§12). `lasts_seconds`
  says 15 for Power Infusion, which is how long 838 of the 925 bands of the kills last.
- **A player is read up to their first death.** One brought back is not read again, on either side, and
  a Power Infusion given to a peer after they died does not count as received.
- **An earlier night is a mark, not a second comparison.** The peers are cut at the moments of the
  page's own night, and chosen by its situation. Where the raider played an earlier night in another
  situation, the page says so in words, under what was received that night.
- **Every other buff received is listed too**, folded, where it was on for 10 % of the time alive or
  more. The design asks for the list (§4.1). Open, it would push the damage off the first screen: 27
  rows on one page. A buff put on before the pull and never touched is in no log, so a « 0 % » may mean
  that it held throughout, and the page says that too.
- **Four tests could not fail**, and the defects made on purpose said so: a mean passed for a median on
  evenly spaced values; the raid's haste could be listed as a gift; one far peer could flatten a
  drawing; and a night wholly on another specialisation could be called an absence. The tests above are
  the corrected ones.

### The `lab-player-damage` plan (pull request #123): "What the review changed"

The eight tasks were built as written, then two reviewers who had not written them read the whole. Their
findings are fixed in a commit of their own, so the code blocks above are not the last word where this
section differs:

- **"Time spent dead" was false for a player brought back.** Our pulls of these nights hold 100
  resurrections. The page now names what it measures, the share of the pulls after the first death, and
  design §4.4 says so. The time spent dead is left to the survival block.
- **Two raiders one accent apart shared a file.** The file's name keeps accents and other alphabets.
- **Pulls of the same boss and night at another difficulty were dropped in silence.** The page and the
  command say how many.
- **Sentences that were false in some state**: the reason given when few peers had their buffs read, the
  raider's own giver of an earlier night shown as the peers', a comparison mentioned on a page that makes
  none, and an earlier night whose buffs were not read.
- **The reader's filters had no test that could fail.** They have one; 20 further defects made on
  purpose, among them the eleven the review found unnoticed, are all noticed.

Drawn again on the copy, the 100 pages keep the footings of Task 9. Four sentences occur on none of them
and are held by the offline tests alone: an earlier night in another situation, an earlier night whose
buffs were not read, figures outside a named phase, and pulls at another difficulty.

### The `lab-player-damage` plan (pull request #123): "For the owner to confirm"

Each has a default, already in the code above, and is cheap to change before or after the build.

1. **The floors of the rows.** A type of enemy has its row from 2 % of the damage, and a buff received
   from 10 % of the time alive, tonight or in the peers' median. The 10 % is the core's own floor for
   upkeep; the 2 % is new.
2. **The French names of the specialisations**, from Blizzard's French site. The one least likely to be
   what the raid says is « Dévoration », for the Demon Hunter's Devourer.
3. **The 57 kills that lack their bands stay as they are.** The lab holds 107 kills, and only the 50
   nearest our 23 December hold their bands. The pages of 23 December are therefore complete, and 21
   pages of earlier nights are `uneven` for want of peers whose buffs are known. Fetching the two
   streams of the 57 would cost about 900 points, at the 16 a kill measured on 2026-12-26, and no
   command asks for them today: `lab references` completes the kills near our latest night alone. The
   recommendation is to leave them: the page is for the latest night, and the next draw brings its own.

### The `lab-player-moves` plan (pull request #135): "What was measured first"

On a copy of the lab's database, over the 53 pages, all of Ula'tek, that have a night before theirs. The
verdict is the lab's own (`measures.py`, `judge`).

- **A page holds about 160 measures** (median; 186 at most), and the rule lets one in ten out by luck. Judged
  all, 25 % come out clear between two nights, and 9 to 11 % between two halves of one night: some fifteen
  verdicts a page would be luck, and nothing would tell them from the others.
- **A rate depends on when a pull ends, and our nights do not end alike.** In P2 the raider's shorter pulls
  do 21 % more damage a second than the longer ones, since they hold the burst and little else; in P1, 9 %
  less. From one night to the next the time alive in P2 went up by 43 % (median). Read as it is, a raider
  who lives longer reads as one who does less. The time without a cast goes the other way: it is a third
  lower in the shorter pulls.
- **Read at the same moments (rule 1), the verdict changes** for 28 of 82 phase rates, 26 of 53 silences,
  175 of 960 spells, 43 of 143 defensives, 73 of 373 hits, 110 of 421 rates by target and 5 of 53 deaths.
  The gap changes sign on 22 of the 82 phase rates.
- **What is a share of a time that is itself read moves little**: upkeep and cooldown use are the same in
  short and long pulls (median ratios of 1.00 and 1.02).
- **Not every upkeep is something to keep up.** Of the 559 rows for what a raider presses, 348 have a peers'
  median under 50 %: windows of a cooldown, potions, a sprint. Above it stand Rupture, Moonfire, Sunfire,
  Rejuvenation, Battle Shout.
- **The list of rule 3 has 8 rows on the middle page**, 3 to 21, the 39 upkeep rows with no band left out of
  the count. 23 % are clear between two nights, 10 % between the odd and the even pulls of one, as luck alone
  would have it. 10 of the 53 pages have none clear.
- **No raider's situation differed** between their two last nights: 48 without Power Infusion on both, 5
  with it on both. The state of rule 4 is real and has not occurred.
- **A measure can leave the page from one night to the next**: 64 of 933 spells, 42 of 1,328 debuffs, 88 of
  1,651 own buffs, 53 of 362 hits. Followed by a note, those rows are the ones that matter most: a spell no
  longer cast is the point.

### The `lab-player-moves` plan (pull request #135): "The rules"

1. **Every night is read at tonight's moments.** A rate over time alive counts a pull's time for what the
   raider's pulls, those of the nights shown together, usually give in the moments it lived; the scale leaves
   tonight's figure as it is. An earlier night then reads as what it would have given over tonight's moments.
   It holds for damage a second, by phase and by target, spells, defensives and hits by the minute, silences
   and deaths. It does not touch shares, upkeep, cooldown use, first presses, nor the peers, who are cut
   already.
2. **One figure a night, everywhere.** The earlier nights' marks and tooltips, the measures file, the verdict
   and the note all read rule 1's figure. The figures of an earlier night already on the page therefore
   change, and its method says so.
3. **What is judged**, against the raider's night before on the same specialisation:

   | Measure | Better |
   | --- | --- |
   | Damage a second alive, by phase | higher |
   | Time alive without a cast | lower |
   | Deaths before the loss | lower |
   | Each damage cooldown's presses against what it allowed | higher |
   | Each effect the raider presses and keeps up, where the peers' median is half the time or more; with no band, where the raider's figure is on either night | higher |

   Everything else has no good way to move, and says so: spells, shares, rates by target, hits, defensives,
   first presses, what others gave.
4. **No verdict on damage where the situation differs** between the two nights, or is not known on one: the
   page says which entry was there on one night and not the other.
5. **A point of the note can follow any measure of the page.** One without a good way to move reads `plus`,
   `moins` or `pas net`, by the same rule of chance, and never `mieux`.
6. **What was worked on.** The points of the validated note of the raider's night before, that same one rule
   3 judges against, each with its measure on both nights. A draft asked nothing of anyone. The measures it
   follows keep their row tonight, under a floor or at zero; one that has none left says so.
7. **The note** is `notes/players/<player>-<code>-<encounter>.toml`, `<player>` as the page's own file has it.
   The rules are the core's (`domain/report/note.py`): no figure of its own, a measure in braces. Its sides
   are `before`, `peers`, `raid` and `kills`, each refused where the measure has none. A session drafts it,
   the raid leader alone validates it, and the lab writes none. It says « tu ».
8. **A note that names another raider of ours is refused**, by the names of the nights shown, whole and with
   their capitals: the page is handed to one person.
9. **The page opens** on the note's headline and summary, the points, what was worked on, then the judged
   measures, those that moved first. With no note it opens as today, then on the measures. A draft says that
   it is one. The first night at a boss has no verdict.
10. **It says what a verdict is**, in words: luck makes about one in ten, `pas net` does not say that nothing
    changed, and the raid's own progress moves a raider's figures too.

### The `lab-player-moves` plan (pull request #135): "What the review found"

By an agent that had not written it, on 2026-12-26. Each is fixed, with a test that fails without the fix.

- **An effect or a cooldown given up left the page**, under the floor of a row, while the same change the
  other way read as `mieux`. What the raider kept up half the time or more the night before, and a damage
  cooldown they pressed then, keep their row and are judged.
- **Two verdicts were firm and wrong where nothing is usual**: an earlier night's deaths past tonight's last
  moment counted, and an earlier night over before anything ever happens read as a zero. The first now counts
  for nothing, and the second has no figure.
- **A spell's key can change**: it is the lowest id any report lists for the name, and a report read since can
  lower it. A note's keys are read as they stand today.
- **The note of the night before is held to the names in its titles alone**, the only words of it drawn.

One thing is said and not fixed. Rule 1 leaves the deaths' verdict less fair where the pulls of one night last
two or three times those of the other: simulated, 12 to 16 % come out clear by luck, against 4 to 7 % on
pulls that last alike. The page and the skill say so. Without rule 1 it is worse.

One is left as it is. The day two of our raiders share a name, the server joins their files' names, and the
notes written before are no longer found.

### The `lab-player-moves` plan (pull request #135): "Confirmed by the owner"

All five on 2026-12-26.

1. **Eight judged figures and not 160.** The design gave a verdict to every measure of the page. That would
   print some fifteen lucky verdicts on each.
2. **The earlier nights' figures change on the page**, read at tonight's moments. Without it, living longer in
   P2 reads as doing less damage.
3. **No good or bad for hits, spells and defensives**: `plus` or `moins` where a point follows one. Taking a hit
   may be the raider's job, and pressing a spell more is not always better.
4. **A note that names another of our raiders is refused**, not only advised against.
5. **A skill of its own**, beside the night note's: the file, the reader and what to put first all differ.

### The `lab-player-survival` plan (pull request #128): "What was measured first"

On a copy of the lab's database, every figure over our latest Ula'tek night and the 50 kills near it
unless it says otherwise:

- **A peer's own figure is nearly always zero.** A kill's player dies once in a hundred pulls at our
  moments; ours die 0 to 43 times. A peer is one pull of two minutes, so a median over peers reads 0
  for any rare thing, even where the rates are equal. Peers must be added up, not set side by side.
- **The kills alone would blame a raider for the raid.** Each of our 14 damage dealers took 29 to 39
  Putrid Membranes in ten minutes of P1, where at least three kill players in four took none. That gap
  is ours together, and no one's own.
- **The rest of the raid can be read at the same moments.** It took the same pulls. Over all our nights,
  5 of them on 2 bosses, 90 of the 100 raider-nights have at least three others of their role; the 10
  others are tanks. Coiled Altar has no kill at all, and the raid is then the only thing to read
  against.
- **It tells raiders apart.** Among those 90, 22 die more than the middle half of the others, 46 within
  it and 22 less. For the hits: 171 more, 241 within, 164 less.
- **A role is not one way of being hit.** In the kills, melee specialisations take 87 Caustic Waves
  where an even share is 64, and ranged ones 79 for 102, beyond chance. On our night they do not
  differ on it, and no other of the six shows a wider gap. Three roles stay enough, and the page
  says that a melee and a ranged player may differ.
- **Few hits each.** Of 576 raider and ability pairs, 402 have 20 hits or more, 148 fewer and 26 none.
- **Defensives are pressed on both sides**, but rarely: of the 71 a night's raiders could press, 13 are
  pressed by nobody, and 25, those 13 included, count fewer than ten presses of the peers at our moments.
- **Hardly anybody comes back.** Of 561 deaths of ours that night, those after the losses included, 21
  were followed by a return. The time spent dead is 0 to 3 % of our pulls, and says little more than
  the share after the first death, which the page already gives.
- **Every counted death has its tools judged**, all 518 of ours, and 10 name no killing ability.

### The `lab-player-survival` plan (pull request #128): "The rules"

1. **What is read.** Deaths are read over the whole pull up to its loss, a player brought back
   included. Everything else is read while alive, up to the first death, as in the other blocks.
2. **Beside the raid.** The others of the raider's role, in the raider's own pulls of that night, those
   who played at least half of them. Each gives one figure. From three of them on, the page draws their
   median and their middle half. It gives no range and names nobody. A phase counts for each from ten
   seconds alive in it.
3. **Beside the kills.** The peers of the role, all added up: what happened to them at the raider's
   moments (`kill_cut.py`) over the time or the pulls it is counted in. One figure, from three peers on,
   with how many they are. No band: rule 2's reason. For deaths the moments are those of the pulls up to
   their loss, not up to the raider's death, which is what is being counted.
4. **Deaths before the loss**, for a hundred pulls, beside both. The page says that a kill is a pull in
   which few die, so its figure is what a kill looks like and not an average.
5. **Of what.** The raider's deaths by killing ability, counted on each night, the most frequent first.
   Those without one are a row of their own.
6. **Each death of the night** has a row: the pull, linked to its report as on the night page, the
   moment, the phase, the ability, how fast it came (`death_classes.py`), and which of the raider's own
   defensives and consumables were ready, by the states the lab stored. A defensive never pressed at any
   of those deaths' pulls is left out, by the rule of `death_tools.used_tools`. No band: the lab judges
   no kill.
7. **Defensives pressed**, for ten minutes alive: each entry of `data/defensives.toml` for the
   specialisation that the raider pressed that night, or at least half the peers did. A press is read as
   in the cycle block. A defensive belongs to a class, so it is read beside the peers of the
   **specialisation**, added up as in rule 3, and not beside the raid. It leaves the cycle's table of
   spells: a spell has one row on the page.
8. **Hits taken**, for ten minutes of the phase alive: the abilities the night page measures
   (`measured_abilities`), each in its phase, a hit being a contact of `contacts.py`. Beside both.
9. **Already hurt**: how many of those hits found the raider under 70 % of their life
   (`HURT_PERCENT`), written as a count of a count. It has its percentage from 20 hits on
   (`LEAST_CONTACTS`), the raid's others and the kills added up under the same floor.
10. **It describes.** No verdict, no colour for more or less. Being hit may be the raider's job, as a
    tank's is, and the page says so.

### The `lab-player-survival` plan (pull request #128): "Confirmed by the owner, 2026-12-26"

1. **The rest of the raid is on the page**, as a median and a middle half of the raider's role, naming
   nobody. The design read the raider beside other guilds and beside their own nights alone. Without it
   the block would blame each raider for what the whole raid takes.
2. The time spent dead, which the design promised to this block, is left out: it says what the page
   already gives.
3. Defensives move from the table of spells to this block.
4. The hits are those of the abilities the night page measures, five to eight of them on our nights,
   and not of every ability.
