# The raid lab reads our pulls against kills of our level

**Status:** approved design, agreed 2026-12-21 with the repository owner in conversation, section by
section.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, slice 4 of §11 ("Other guilds"), its §3
decisions 4 and 7, §6.4 and §7.2. The lab's rules hold throughout:
- Python judges one pull and SQL aggregates (§5.1);
- every figure on a page carries a badge (§5.3);
- other guilds and their players are never named on a page (§8.4).

## 1. The question

The boss page (`wowperf lab boss`, slice 3) shows whether the wall moves from one of our nights to the
next. It cannot say what a raid that kills the boss does differently. On Ula'tek, our pulls are lost
in Stage Two, and we kill 1 % of the second Blightscale Rawling wave before the loss
(`docs/plans/2026-12-20-lab-across-nights-design.md` §14.1). The question this slice answers is:
**what does a guild of our level that kills the boss do with the same fight?**

Done when our latest night at a boss is read, on its boss page, against kills of other guilds at our
item level, and the page names no other guild and none of its players.

## 2. Decisions taken with the owner, 2026-12-21

1. **Four parts are compared:**
   - the tempo of the phases;
   - the adds;
   - the damage by target and phase;
   - the deaths.
2. **References are kills close to us, not the top of the board.** A top guild is often far better
   geared, so its gap to us mixes skill, gear and composition, and tells the roster nothing it can act
   on.
3. **The rule that makes a kill close to us:**
   - same boss, difficulty, raid size and patch;
   - one kill per guild, its oldest;
   - the kills nearest our item level;
   - 50 by default, with an option to change it.
4. **A best reference, from the same sample.** The fastest quarter of the chosen kills is a second,
   discreet group: the margin a bigger effort buys at equal gear. It is one group chosen by one
   criterion, kill duration, never the best figure of each row, which would describe a raid that does
   not exist. It costs nothing more to fetch.
5. **Approach A.** A reference kill is a pull of side `others` in the lab's existing tables, fetched and
   judged by the same code as our pulls. A separate store would duplicate the loader and the views.
   Aggregate tables per kill would be cheaper, but would lose the add arrivals and the death kinds.
6. **Our latest night is the one read against the kills.** The nights before it are already side by
   side higher on the page.
7. **The kills have their own section** on the boss page (§8.4 of the lab design: external comparisons
   sit in their own section).
8. **A re-run tops up the sample.** Our item level climbs every week, so the nearest kills change. A
   new draw fetches the new neighbours and keeps the old ones, and the page chooses at render time.
9. **Two parts, each with its own plan and pull request:**
   - part 4a: the draw, the store, the judgement of the kills and the choice of kills;
   - part 4b: the page section.

## 3. Measured 2026-12-21

Read live. When the probes ended, the hour's counter stood at 215.30 points spent. The probes are
session scripts, not kept. They printed
counts and keys only, never a guild's or a player's name.

### 3.1 The kill board

- **`fightRankings(metric: speed)` on Ula'tek (encounter 3492), Mythic (difficulty 5), partition 2.**
  - Pages 1 to 20 each held 50 rows, and page 20 still answered `hasMorePages: true`.
  - Page 21 answered, inside the rankings JSON, `{"error": "The maximum page value supported by the
    API is 20."}`. A board therefore shows 1000 rows at most.
- **One row per guild.** The 1000 rows carry 1000 distinct `guild.id`, and no report code holds two
  rows.
- **A row's keys:** `bracketData`, `damageTaken`, `deaths`, `duration`, `guild`, `healers`, `melee`,
  `ranged`, `report`, `server`, `startTime`, `tanks`. They are the same on all 1000 rows.
  - `size` is absent, as at difficulty 5 on 2026-09-18 (`wcl-api`); the four role counts sum to 20
    on every row.
  - `guild` carries `faction`, `id` and `name`, and `server` carries `id`, `name` and `region`.
  - `report` carries `code`, `fightID` and `startTime`.
  - The block around the rows carries `count`, `hasMorePages` and `page`.
- **The rows span 2026-10-15 to 2026-12-21**, and 436 of them fall in the ISO week starting
  2026-12-14.
  - Durations run from 464.4 to 594.7 s, with a median of 582.1 s.
  - Deaths run from 0 to 19, with a median of 2.

### 3.2 Item-level brackets

- **`Zone.brackets` carries `min`, `max`, `bucket` and `type`.** For zone 53 they read 272, 344, 3 and
  `"Item Level"`.
- **`Zone.partitions` carries `id`, `name`, `compactName` and `default`.** Zone 53 has partition 1,
  `12.1`, and partition 2, `12.1.5`, the default.
- **`fightRankings(bracket: N)` keeps only the kills of one item-level bracket**, each `bucket` wide
  from `min`. Bracket N covers `min + (N − 1) × bucket` up to, but excluding, `min + N × bucket`.
  Page 1 of each of three brackets gave:

  | Bracket | `bracketData` on page 1 | `hasMorePages` |
  |---|---|---|
  | 21 | 332.65 to 334.95 | true |
  | 22 | 335.35 to 337.95 | true |
  | 23 | 338.00 to 338.40 | true |

  Brackets 1 and 2 answered `count: 0`.
- **Each bracket is a board of its own**, so its 1000-row cap applies per bracket. 845 of the 1000
  fastest kills of the whole board sit in bracket 22, so bracket 22 itself very likely holds more than
  1000 guilds. The fastest 1000 of them are the ones reachable.
- **`bracketData` is the raid's mean item level on the kill.** On both kills fetched (§3.3) it equalled,
  to the hundredth, the mean of the 20 values `friendlyItemLevels` gives. Two of two.
- **Our level.** Our pulls of 16 and 17 December read 335.45 on every pull, with players from 334 to
  337. The mean of twenty whole item levels moves in steps of 0.05, and the 1000 rows share 103
  distinct values, so many guilds land on 335.45 too. 307 of the 1000 rows sit within one item level
  of it.

### 3.3 What a kill costs

Two kills at 335.45 were provisioned with `wowperf lab provision` into a scratch data directory, never
into `lab-data/`:

| Kill | Duration | Total | Auras | Healing | `DamageDone` |
|---|---|---|---|---|---|
| A | 585 s | 82.93 | 20.00 | 1.00 | 31.81 over 22 calls |
| B | 591 s | 101.12 | 20.00 | 3.00 | 42.07 over 23 calls |

- **Without auras and healing, a kill costs 61.93 and 78.12 points.** The damage-done stream is 51 and
  54 % of that.
- **Without report rankings (4.00), talents (2.20) and the damage graph (1.02 and 1.30) as well, it
  costs 54.71 and 70.62.**
- Fifty kills on the lean list come to about 2736 to 3531 points. With the 20 % reserve, an hour
  gives 2880, so a draw of fifty is a little over an hour of provisioning in the background.
- Reading the board costs about 1.01 points a page. The hour's counter rose by 20.2 over the first
  twenty pages.

### 3.4 What the code already does with a kill

- **A kill has no loss.** `wipe_call.lost_at` returns None on a kill, and `falls.read_lab_deaths`
  reads no call on one. Every roster death of a kill is `before_loss`.
- **A kill is reached at its end** (`reach.reach_of`), so its adds are cut there.
- **The death kinds read no healing.** `death_kinds.read_deaths` reads the damage-taken stream and the
  health samples only.
- **What needs healing and auras.** The findings (`analyse_encounter`) and the defensive states
  (`defensive_rows`) read them, and so does the core's assembly, `repository.assemble_encounter`,
  which always fetches healing per death, both report rankings, the talents and the damage graph.
- **The second side is half built.**
  - `RawStore`, `provision_report`, `load_into` and `fights.side` already accept `others`.
  - `lab boss` and `lab night` read `side = 'ours'` only (`boss.py` `SCOPE`, `night.py` `OURS`).
  - The CLI passes `ours`.

## 4. The command

```
wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]
```

> **Added to on 2026-12-29** by [`lab-strat-queries`](2026-12-29-lab-strat-queries-design.md) §4: `--character` fetches
> the kills of one character, kept out of the comparisons, `--max-points` holds a run to a number of points, and `--ask` says
> what a draw would cost without making one.

- **Our reference point is our latest night at the boss**: the latest report of ours, by
  `report_start_ms`, holding the boss at the difficulty.
  - The difficulty defaults to that of our latest pull at the boss, as `lab boss` chooses it.
  - With no night of ours at the boss, the command refuses before it fetches anything, and names
    `lab provision`.

    > **Amended 2026-12-29** by `docs/plans/2026-12-29-lab-prepare-boss-design.md` §3: the
    > point is then our latest night at the difficulty, whatever its bosses, or a level given by hand.

  - **Our item level** is the median, over that night's pulls, of each pull's mean player item level.
  - **Our size** is that night's raid size.
- **The patch** is the zone's default partition, read live at each draw. Our wipes carry none, since
  Warcraft Logs gives a partition on a kill only (lab design §6.4).
- **The bracket of our item level** is `floor((ilvl − min) / bucket) + 1`, from the zone's brackets,
  clamped to the zone's first and last bracket.
- **Reading the board.**
  - The command reads the `speed` board of our bracket, page after page while `hasMorePages`, and
    never past page 20.
  - Then it reads the brackets beside it, one below and one above in turn.
  - It stops when it holds `--count` candidates whose distance to our item level is no greater than
    the distance to the nearest edge of any unread bracket, or when no bracket is left on either side.

  > **Amended 2026-12-21** by `docs/plans/2026-12-21-lab-references-later-kills-design.md` §4: once
  > that rule holds, the draw also reads the bracket just below the lowest one holding a chosen kill,
  > so a guild's older kill there is seen.

  > **Amended 2026-12-21** by `docs/plans/2026-12-21-lab-references-earlier-draws-design.md` §3: the
  > draw sifts its rows together with those of every earlier draw of the boss at the same partition,
  > each kill once, so a kill the board no longer shows stays a candidate.
- **A candidate** is a row that:
  - names a report;
  - has our raid size: the row's `size`, or the sum of its four role counts where it has none, as
    `encounter_rankings.raid_size` reads it (made public for this, so the rule has one home);
  - is not a report of ours.
- **One kill per guild:** of the rows that carry one `guild.id`, the one with the oldest `startTime`.
- **Ranking.**
  - Candidates are ranked by distance to our item level.
  - Ties go to the most recent kill.
  - Remaining ties are broken by report code, then fight id, so the order is the same on every run.
- **Fetching.**
  - The command ensures the first `--count` of that ranking are in the raw store. `--count` defaults
    to 50.
  - A kill already there costs nothing.
  - Kills drawn before and no longer ranked are kept.
- **Reserve, refusals and spend** are those of `lab provision`: the reserve is read before each kill,
  and a 429 waits for the reset once. The command ends by printing its spend by operation, as every
  lab command that touches the network does.
- **What the command prints.**
  - How many kills it fetched and how many were already there.
  - Which brackets it read.
  - The item-level span its candidates cover.
  - No guild, server or player name.

## 5. Data and judgements, schema version 6

### 5.1 The raw store

- **Board pages.** The board pages of every draw are kept under `raw/others/`. Each draw holds one file
  per bracket, with each page, its variables and its fetch time. A later draw never replaces an
  earlier one: a guild's row can change between draws, when it kills faster.
- **Reference kills.** Each chosen kill is fetched under `raw/others/<report>/<fight>/`, beside its
  report's `Fights`, `Abilities` and `Actors`, as our pulls are.

### 5.2 A reference pull fetches less

`fetch_pull` gains a profile.
- **A pull of ours** fetches exactly what it fetches today. A test pins the request list of our
  profile, query and variables, so this slice cannot change what our nights fetch.
- **A reference pull** skips:
  - the aura tables;
  - the healing per death;
  - and, inside the core's assembly, both report rankings, the talents and the damage graph.

  `assemble_encounter` therefore takes what to skip, and its default stays what the core's `raid` and
  `night` commands fetch today.

> **Amended 2026-12-25** by `docs/plans/2026-12-25-lab-player-page-design.md` §7: every pull, ours
> or a reference, is also asked for its debuffs on enemies and its buffs.

### 5.3 Tables

- **`fights`** holds a reference kill with `side = 'others'`, `kill = true`, and NULL in
  `wcl_partition`, since the report rankings are not fetched. `partition_source` reads
  `data/season.toml`, where the core's assembly falls back without them, as on a wipe of ours. The
  partition a kill is compared on is the board's, in `reference_kills`.
- **`reference_kills`**, new: one row per kill fetched into the raw store, rebuilt by every load from the
  stored draws. It holds the pull key and:
  - the encounter, the difficulty, the partition and the bracket;
  - `guild_id`, never a name;
  - the board's item level, duration and deaths;
  - `kill_start_ms`, the absolute start of the kill;
  - `first_drawn_at`, the fetch time of the earliest draw that names it.

  A kill named by several draws takes the facts of the earliest one.
- **`players`** holds a reference kill's players as it holds ours, item level included. No page reads
  their names.
- **The schema version is 6.** A database at version 5 is refused. The error names the two rebuilds:
  the offline `lab load` for each report of ours, and `lab references` for each boss whose kills were
  drawn, since `lab load` reads our side only. The second reads the board again and loads the kills
  already on disk without fetching them.

  > **Amended 2026-12-21** by `docs/plans/2026-12-21-lab-references-later-kills-design.md` §5: the
  > schema version is 7, which adds `guild_first_kills` and `partitions`.

### 5.4 Judgements

A reference pull is judged by the same functions as ours:
- **Phase windows and reach.** A kill is reached at its end.
- **Add lives.** They are cut at that end. `after_loss` cannot occur on a kill, since no event comes
  after its end. An add still alive at the end is `alive`. Rule A reads the reference report's own
  `Boss` actors.
- **Death kinds.**
  - Every roster death counts, since a kill has no loss.
  - A fall is read on a boss with an entry in `data/lab/wipe_calls.toml`.
  - The wipe call is never read on a kill.

A reference pull writes no `findings`, no `death_defensives` and no `healing` rows. All three read
the healing and the auras it does not fetch, and no page reads them for a reference.

## 6. Choosing the kills at render time

A tested view, `reference_pulls`, lists every loaded reference kill with:
- its encounter, difficulty and partition;
- `guild_id` and `kill_start_ms`;
- its duration;
- its mean player item level, computed from `players` exactly as ours is.

Python chooses from it (`lab/comparable.py`), with our latest night's item level as its point:
1. **The same boss, difficulty and size, and the partition of the latest draw.** A change of patch
   therefore drops the older kills by itself.
2. **Per guild, its oldest stored kill.**

   > **Amended 2026-12-21** by `docs/plans/2026-12-21-lab-references-later-kills-design.md` §6: a
   > loaded kill whose guild has an older kill on a stored board page is set aside first.
3. **The 50 nearest our item level.** Ties go to the most recent kill, then to the report code and the
   fight id.
4. **The fastest quarter of them**, rounded up and by fight duration, is the group « les plus rapides
   de notre niveau ».
5. **Below 3 kills, no comparison is drawn**, and the page says why, as the core does below three
   comparable members.

The item level used here is the players' mean, not `bracketData`, so that both sides are measured by
one formula. The live run checks that the two agree on every drawn kill (§9).

## 7. The page section (part 4b)

« Face aux kills de notre niveau » sits before « Méthode et limites » on the boss page.

**Header.** It states:
- how many kills it reads;
- the item-level span they cover against ours, for example « 334,90 à 336,10, pour nos 335,45 »;
- their dates;
- the patch.

> **Amended 2026-12-21.** Part 4b named the partition by its number, since the database kept no name
> (§14.7). `docs/plans/2026-12-21-lab-references-later-kills-design.md` §7 names it, « dans la
> partition 12.1.5 ».

**Columns.** Each of its four tables has three columns of figures:
- **« Nous, 17/12 »:** our latest night, in its colour on the page.
- **« Kills proches »:** the median, with its range.
- **« Les plus rapides »:** the fastest quarter's median, paler.

The kills take a hue of their own, distinct from the nights' and from the grey of older nights. It is
checked with the palette validator.

**1. The tempo of the phases.** One row per phase.
- For the kills: the moment the phase opens and the time spent in it.
- For us: the moment it opens, the share of our pulls that reach it, and the median moment of the
  loss when it falls in that phase.
- A last row gives the median kill duration.

**2. The adds.** The types and waves of « Les adds », aligned by wave number. For each wave:
- adds per pull;
- the share killed, before the loss for us and before the end for the kills;
- the life of the adds killed;
- the median arrival.

A wave our pulls never reach reads « — » in our column.

**3. The damage by target and phase.** Damage per second on each target, phase by phase, with part
3b's rules:
- the 10 s floor;
- the parts of the boss first, marked « (boss) »;
- a shared name followed by its game id.

**4. The deaths.**
- Deaths per pull: before the loss for us, over the whole fight for the kills.
- The kinds, as one 100 % bar per group.
- The killing abilities, as rates per pull, with abilities under 5 % folded into « autres ».

**Hover and narrow screens.** Every figure cell shows its range and the number of kills behind it, on
hover and on keyboard focus. Tables scroll inside their card on a narrow screen, as elsewhere on the
page.

**« Méthode et limites » gains:**
- the draw rule and the choice rule, with the item-level span covered;
- why counts differ: a kill has no loss, so its deaths and adds run to the end, where ours stop at
  the loss;
- wave alignment: waves are aligned by number, which holds for timed spawns, and the arrival times show
  where it slips;
- what is not judged: the defensives of other guilds;
- the board's limit: within a bracket the board shows only the 1000 fastest guilds;
- that no guild or player is named.

## 8. Tests

Test first, at the three levels the repository requires. Test names use only the sanctioned names:
Emberkin, Stonewake, Bríala, Кириллица.

- **Unit tests.**
  - **The draw.**
    - Bracket arithmetic from the zone's brackets, including the clamp.
    - Reading pages until `hasMorePages` is false, never past page 20, and the error shape page 21
      answers.
    - The stopping rule across brackets, on both sides and at the zone's edges.
    - One kill per guild, the oldest kept.
    - Our reports excluded, and the size filter with and without `size`.
    - The ranking and its ties.
  - **The fetch profiles.** Our profile's request list pinned, unchanged. The reference profile asks for
    no aura table, no healing, no report rankings, no talents and no damage graph.
  - **The store.**
    - `reference_kills` rebuilt from several draws, earliest facts kept.
    - A reference pull without healing or auras loads, while a pull of ours missing either is still
      named incomplete.
    - Version 5 refused.
  - **The judgement of a kill.** No loss, every death counted, an add alive at the end, and no
    findings, defensive or healing rows.
  - **The choice.** Partition of the latest draw, oldest per guild, nearest 50 and their ties, the
    fastest quarter rounded up, and nothing drawn below 3.
  - **The page section (part 4b).** Its model and its template.
- **No reference name on the page.** A fixture gives a reference kill a guild and players named from
  the sanctioned set, and the test asserts that none of those strings reaches the page. The lab
  design's §9.3 asks for this test.
- **Integration, offline.** Synthetic raw files, a draw included, through the database, the view and
  the choice, and in part 4b through the page.
- **End to end, against the API.**
  - Provision a Mythic wipe, `6jHcTvtB4XAMGZag` fight 8, into a temporary data directory. It is the
    fight CLAUDE.md names for the council's test, and for the same reason: every row of a Mythic
    board is twenty players, where a Heroic board can hold no kill of our size near an item level
    and be read bracket after bracket. The canonical Heroic wipe is not used.
  - Draw one kill with `--count 1`.
  - Check that the board reading stopped, that the kill loaded as `others`, and that the choice holds
    it.
  - About 65 points for the wipe, 55 to 71 for the kill, plus the board pages read: one for an empty
    bracket, up to 20 for a full one.

## 9. Live runs

- **Part 4a.** Draw 50 kills of Ula'tek Mythic against our 17 December night, then read the
  distribution of every state:
  - the brackets read and the pages read in each;
  - the item-level span of the 50 nearest;
  - the candidates dropped as ours, by size, or as a second kill of a guild;
  - the kills fetched and those already there;
  - add states on the kills, `killed` and `alive`;
  - death kinds on the kills;
  - phases reached;
  - whether the players' mean equals `bracketData` on every kill.

  A state that can occur and never does is a defect. `after_loss` cannot occur on a kill, by §5.4.
- **Part 4b.** The boss page read at 1280 and 375 px, in light and dark, with every figure checked
  against the database.

## 10. Cost and delivery

- **About 55 to 71 points a kill** on the lean list (§3.3), so about 2736 to 3531 for fifty, plus a few
  dozen for the board. A draw of fifty is a little over an hour of provisioning in the background.
- **The end-to-end test** costs about 65 points for the wipe it provisions and 55 to 71 for the kill,
  plus the board pages it reads.
- **Part 4a**, one plan and one pull request:
  - the command;
  - the fetch profile;
  - schema 6;
  - the loader;
  - the judgement of kills;
  - the view and the choice;
  - the live draw.
- **Part 4b**, one plan and one pull request: the page section. It can be built while part 4a's live
  draw runs.
- **In the same pull requests:**
  - `wcl-api` gains dated rows: `bracket` on `fightRankings`, `brackets` and `partitions` on `Zone`,
    the 20-page cap, a row's keys, `bracketData` as the raid's mean item level, and the cost of a
    kill;
  - `CLAUDE.md` gains the `lab references` row.

## 11. Not in scope

- `lab purge`, slice 7. Other guilds' raw files and rows stay on the machine until it exists.
- The top of the world board.
- Other guilds' defensives, healing and players.
- Reading past a bracket's 1000 fastest guilds, for example board by board per region.
- The follow loop, slice 6.

## 12. Open

- **The default of 50 kills** is the owner's to change, given its cost of about an hour of quota a
  boss.
- **A second boss in the live run**, The Coiled Altar, would double the spend. It is not planned unless
  the owner asks for it.

## 13. Outcome of part 4a

Measured live on 2026-12-21, against our 17 December night at Ula'tek Mythic (encounter 3492,
difficulty 5). The lab's database was first rebuilt at schema version 6 from the raw store: three
nights of ours, 77 pulls, none incomplete, nothing spent. Every count below reads ids, sides, kinds
and numbers. No other guild, server or player is named here.

### 13.1 The draw

- **Our point:** item level 335.45 at size 20, bracket 22 of 24, patch 12.1.5, partition 2, the
  zone's default.
- **Brackets read:** our own only, bracket 22, in 20 pages, the board's cap. The stopping rule held
  at once: the 50 nearest sat 0.10 either side of our item level, and the nearer unread edge, the
  bracket's floor at 335, was 0.45 below it.
- **Candidates:** 1000 rows from 1000 distinct guilds. None was set aside: 0 of ours, 0 at another
  size, 0 as a guild's later kill, and 0 rows left out as unusable (no report, no guild id, or a code
  outside the alphabet).
- **Item levels:** the candidates span 335.00 to 337.95, the 50 chosen 335.35 to 335.55.
- **Kills:** 50 fetched, 0 already there, 0 refused, and none loaded incomplete.

Three set-aside states never occurred, and none could on this draw. A kill at another size cannot
occur on a Mythic board, where every row is twenty players. A kill of ours cannot occur at a boss we
have not killed. A guild's later kill needs a guild seen in two brackets, and one bracket was read.
The offline suite exercises all three. A Heroic draw, or a draw reaching a second bracket, would
exercise them live.

### 13.2 States on the kills

- **Size:** 20 on all 50.
- **Add lives:** 3330 `killed` and 4162 `alive`. `after_loss` did not occur, as §5.4 requires of a
  kill.
- **Death kinds:** 183 deaths, `burst` 142, `one_shot` 36, `attrition` 4, `unjudged` 1. No death is
  marked a loss or as after one.
  - `scripted` did not occur on a kill. It occurs twice on our own pulls of the boss, so it is
    reachable, and rare.
  - `fall` cannot occur at this boss: the lab holds no room for it.
- **Phases reached:** all 50 kills reached phase 4, "Stage Three: Ula'tek's Ascension", with the
  outcome `kill`.
- **No judgement of ours:** 0 rows of `findings`, `death_defensives`, `healing` and `auras` on the
  kills.
- **The choice:** partition 2, 50 nearest, 13 fastest (a quarter of 50, rounded up), drawn.

### 13.3 What the board's fields measure

- **`bracketData` is the raid's mean item level** (§3.1). It equals the mean of the kill's players
  on all 50 kills, the difference 0.00 at both ends.
- **A row's `startTime` is the kill's own start** (plan design discrepancy 3, settled). It equals the
  report's start plus the fight's start on all 50 kills, and the report's start on none. "Oldest per
  guild" and "most recent" therefore read kill starts.
- **A row's `duration` is the pull's own:** equal on all 50 kills.
- **Plan design discrepancy 2 is not settled by this run.** The draw read one bracket, so no guild
  could be seen in two. The speed board holds one row per guild in a bracket, so "one kill per
  guild, its oldest" only acts across brackets. Whether a chosen kill's guild holds an older kill in
  bracket 21 was not measured.

### 13.4 Cost

- **The end-to-end test:** 87.24 points, cold, read as the hour's spend on either side of the test.
  That covers the Mythic wipe it provisions, one lean kill and the board pages it read, against the
  120 to 136 estimated (§10).
- **The draw of fifty:** 2391.94 points as the command printed them, the opening quota read included
  and the closing one not. It ran within one hourly cycle, about 35 minutes by the quota's reset
  clock, and never waited at the reserve.

| Operation | Calls | Points |
| --- | --- | --- |
| `DamageDone` | 946 | 1225.25 |
| `DamageTaken` | 126 | 283.69 |
| `DamageTakenPositions` | 126 | 278.85 |
| `Casts` | 100 | 131.45 |
| `Fights` | 50 | 100.50 |
| `Abilities`, `Actors`, `Deaths`, `EnemyCasts`, `EnemyDeaths`, `Interrupts`, `Resurrects` | 50 each | 50.00 each |
| `KillBoard` | 20 | 20.20 |
| `EncounterZone` | 1 | 1.00 |
| `RateLimit` | 2 | 1.00 |

- **One lean kill:** 47.39 points on average over the 50: the draw's total, less the board pages,
  the zone and the opening quota read, divided by 50. §3.3 measured 54.71 and 70.62 on two kills.
  `DamageDone` alone is 1225.25 of the 2391.94, 18.92 calls a kill.
- **A board page:** 1.01 points, 20 pages for 20.20.
- **A board error inside a bracket** stops the draw and keeps none of that bracket's pages already
  paid: at most 19 points lost, since a bracket is saved whole.

### 13.5 Where the plan departed from this design

The plan's decisions and design discrepancies, and the final review's fixes:
- **A draw's files** add a zone file, `EncounterZone.json`, beside one file per bracket (§5.1). It
  records the brackets and the partition the draw was read under.
- **A report code from the board is checked** against the alphabet `[A-Za-z0-9]+` before any use. A
  row whose code fails, or that names no report or guild, is counted and left out, and the raw store
  refuses such a code before building any path.
- **Our reports** are every report of side `ours`, whatever the boss.
- **"The partition of the latest draw"** (§6) is read as that of the loaded kill with the latest
  first draw.
- **Board pages do not wait on the reserve.** On a Heroic board short of kills at our size, a draw
  can read bracket after bracket at up to 20 points each, whatever `--reserve` says.
- **The end-to-end test** has a file of its own and reads a Mythic night, `6jHcTvtB4XAMGZag` fight 8,
  not the canonical Heroic wipe (§8).
- **`lab load` loads our side only.** After a rebuild, a reference kill returns when a later
  `lab references` chooses it again, at no cost but the board pages.
- **The version-5 refusal names both rebuilds:** `lab load` for each report of ours, and
  `lab references` for each boss whose kills were drawn.
- **`partition_source` on a reference kill** reads `data/season.toml`, not NULL (§5.3, corrected),
  and `encounter_rankings.raid_size` is public (§4, corrected).
- **A kill whose report cannot be read is refused and counted** whatever the API answers: an ingest
  refusal, a GraphQL error or an HTTP error. A spent quota still stops the draw. The final review
  widened this from ingest refusals alone, so that a private report cannot stop every later draw at
  its rank.
- **A kill the loader names incomplete** is said on the command's output.

Neither of the last two occurred in this run.

## 14. Outcome of part 4b

Measured live on 2026-12-21, against the database §13 describes: schema version 6, our 17 December
night at Ula'tek Mythic, and the 50 kills of other guilds §13 drew. Every figure below was read with
the plan's tasks and its final fix wave applied. Every count reads ids, phases, kinds and numbers. No
other guild, server or player is named here.

### 14.1 The end-to-end test

- **1 passed**, in 43 seconds, against our Mythic night `6jHcTvtB4XAMGZag`, fight 8. One kill was
  drawn, fetched and chosen. The boss page was then written offline: self-contained, reading « 1 kill
  d'autres guildes comparable à notre dernière soirée », and without the kill's report code. The state
  `too_few` is reached live here.
- **Spend:** 88.32 points, read as the hour's spend on either side of the test. §13.4 read 87.24 for
  the same test. Both runs were cold, and the board may have offered a different kill to each.

### 14.2 Every figure against the database

A script recomputed each figure of the section from the views' rows, without the page's code, and
compared it with the model the page draws. **320 figures checked, 320 equal.** The same check ran
again after the final fix wave, with the same result.

### 14.3 The states the section showed

Every count equals the plan's trial of the same day.

- **The head:**
  - 50 kills, 13 fastest, partition 2;
  - item levels 335.35 to 335.55 for our 335.45;
  - the first kill on 21/10/2026 and the last on 20/12/2026.
- **The columns:** our 27 pulls, the 50 kills and the 13 fastest.
- **The tempo:**
  - four phases, and no « phase inconnue » line;
  - ours reached phase 1 on 27 pulls (100 %), phase 2 on 13 (48 %), and phases 3 and 4 on none;
  - 14 losses in phase 1 and 13 in phase 2;
  - no kill cell empty.
- **« Durée d'un kill »:** ours empty, since the night has no kill; the kills 9:52 (8:42 to 9:56);
  the fastest 9:39 (8:42 to 9:45).
- **The adds:**
  - 11 types in the section, and 3 on the kill-only line;
  - 30 waves;
  - our cell empty on 9 waves, the kills' on 1, the fastest's on 3;
  - one type met by our night alone.
- **The damage:**
  - 4 phases, with 7, 8, 4 and 7 targets, of which 3, 2, 1 and 2 are parts of the boss;
  - our column empty in phases 3 and 4, 11 cells;
  - no kill cell empty.
- **The deaths per pull:** ours 4 (4 to 4), the kills 3 (0 to 8), the fastest 2 (0 to 6). The
  section counts a pull's deaths up to its loss, and each of our 27 pulls counted four.
- **The deaths by kind:**

  | Column | `one_shot` | `burst` | `attrition` | `unjudged` |
  | --- | --- | --- | --- | --- |
  | Ours | 9 | 87 | 12 | 0 |
  | The kills | 36 | 142 | 4 | 1 |
  | The fastest | 8 | 22 | 0 | 0 |

- **The legend:** `scripted` 0, `one_shot` 45, `burst` 229, `attrition` 16, `unjudged` 1. It counts
  our pulls and the kills once each. The fastest are among the kills, so the legend's 291 deaths are
  not the 321 of the three bars.
- **The killers:**
  - 12 rows, one of them « autres », no fall row and no unnamed row;
  - cells empty in our column 1, the kills' 3, the fastest's 4.
- **Tooltips:** 198 in the section, each `data-tip` with its tooltip.
- **Privacy:** no reference report code appears on the page.

**States reached elsewhere:**
- `no_kills` occurs live on The Coiled Altar's page (encounter 3429), which has no kill loaded.
- `too_few` occurs live in the end-to-end test (§14.1).
- `no_item_level` needs a night of ours whose players carry no item level. No night of the lab has
  one, and the offline tests reach it.

**States that cannot occur on this page:**
- « phase inconnue » needs a pull of ours lost with no phase, and the 17th has none.
- An empty kill cell in the tempo needs a phase only we saw.
- `scripted` in the section: it occurs twice on our pulls of this boss, on other nights (§13.2).
- A fall row: this boss has no fall room in the lab.

### 14.4 Size

- `out/lab/boss-3492-5.html`: 1,432,739 bytes. The section is 52,568 characters of a page of
  1,405,281.
- `out/lab/boss-3429-5.html`: 355,251 bytes.

The plan's trial read 52,565 and 1,405,242 characters. The difference is the two sentences the final
fix wave rewrote.

### 14.5 Reading the page

The page was read at 1280 and 375 pixels, light and dark:
- **Layout:** the section sits before « Méthode et limites », and the bands alternate. The page does
  not overflow at 375 pixels, and every table of the section scrolls inside its card.
- **Colours:** « Nous, 17/12 » is drawn in magenta, « Kills proches » in blue, and « Les plus
  rapides » in the dimmer blue, with dimmer figures.
- **Tooltips:** each figure cell shows its tooltip on hover and on keyboard focus. On focus it sits
  at the page's foot, where `tips.js` places every keyboard tooltip. A group with no figure shows
  none.
- **Kind bars:** one bar per column, each of its 9 parts with a tooltip.
- **Copy:** the kill-only line and the method's lines read as French.

What looking found:
1. **The colours note was false in dark mode.** It said « bleu pâle » for the fastest, but their
   dark step, `#1757ac`, is a deeper blue. It now says « bleu atténué », and its test ties each
   phrase to its tone.
2. **At 1280 pixels the wave tables are wider than their cards.** Each is 1601 pixels in a 1135-pixel
   card, and the tempo table is 1208. The fastest group stays off-screen until the card is scrolled.
   The page's own add and player tables already overflow by about 180 pixels. Nothing was changed:
   one badge per column group, instead of one per column, would fit, and the choice is the owner's.
3. **The kills' blue is the same as « burst »'s** (discrepancy 2 below). In the deaths card, the
   kind bars draw « burst » in the blue of the « Kills proches » swatch. The legend naming « burst »
   sits right above the bars, so the column swatches were kept.

### 14.6 The bracket below our draw

The plan's design discrepancy 3, left open by §13.3, measured with the owner's go-ahead. Bracket 21
was read live at partition 2, and nothing was written.

- **Bracket 21:** 15 pages, 725 rows, 0 unusable. Bracket 22, as stored: 20 pages, 1000 rows.
- **420 guilds** appear in both brackets.
- **Of the 50 chosen kills,** 8 belong to a guild with a kill in bracket 21. All 8 of those kills
  are older than the chosen one.
- **Spend:** 16.15 points, read on either side.

Had the draw read bracket 21, "one kill per guild, its oldest" would have replaced 8 of the 50
kills. So 8 of the 50 references are a guild's later kill, made at a higher item level than its
oldest. Reading one more bracket down would change part 4a's stopping rule, for about 15 to 20
points a boss. That is the owner's call, and it belongs in a plan of its own.

### 14.7 Where the plan departed from this design

- **The partition is named by number** (the first of the `lab-references-4b` plan's
  design discrepancies, under "What its plans settled" below). The head reads « dans la
  partition 2 du classement de Warcraft Logs ». The database keeps the partition's number, not its
  name, and the method's « Partition » line says why. Naming the patch would need schema version 7
  and a rebuild of the owner's database. That was ruled out of this plan, and it stays open.
- **The kills' hue is « burst »'s blue** (discrepancy 2). Against the nights' magenta and green,
  light and dark, the palette validator passed no hue but blue. The kills' blue marks only the
  column swatches; §14.5 item 3 is what it looks like.
- **The four tables** (discrepancy 4). The section draws one tempo table, one table per add type,
  one damage table per phase and one deaths card of three parts. These are the four kinds of table
  §7 lists, cut as the page's own sections are.
- **"The number of kills behind it"** (discrepancy 5). Our column's tooltips count our night's pulls
  and say « par pull ». The kills' tooltips count kills and say « par kill ».

The task reviews and the final review also left these behind:
- **Every figure the page prints from the model is pinned.** That covers the minimum of kills, the
  count drawn, the damage floor, the killer threshold, and the deaths card's legend, bar and part
  counts. Each has a test that renders the model with another value, so a copied literal fails.
- **The « Tempo » method line** says a kill's time in a phase adds up its windows. That is what
  `phase_time` sums when a phase recurs.
- **The prose of the empty cases is pinned:** no add, no death, an empty bar, an empty killer cell,
  and an unnamed ability.

### 14.8 Open

- **Reading one more bracket down** (§14.6).
- **The wave tables' width** at 1280 pixels (§14.5).
- **Schema version 7,** to name the partition's patch (§14.7).
- **The page's night sections** print the damage floor and the killer threshold with no test that
  would fail on a copied literal. The section of kills at our level has such tests.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-references-4a` plan (pull request #67): "Decisions and deviations"

The tasks cite these entries as "settled N" for the first list, and "decision N" for the second. "Design decision N" names an entry of the design's §2.

#### Settled in the design with the owner, 2026-12-21

1. **References are kills close to us, not the top of the board** (design decision 2). A kill is close when it has the same boss, difficulty, raid size and patch; one kill per guild, its oldest; the kills nearest our item level; 50 by default, `--count` to change it (design decision 3).
2. **The fastest quarter of the chosen kills is a second group**, chosen by kill duration alone (design decision 4).
3. **Approach A** (design decision 5). A reference kill is a pull of side `others` in the lab's existing tables, fetched and judged by the code that fetches and judges ours.
4. **Our latest night is the point** (design decision 6): the latest report of ours, by `report_start_ms`, holding the boss at the difficulty; our item level is the median, over its pulls, of each pull's mean player item level; our size is its raid size (design §4).
5. **A re-run tops up** (design decision 8). A new draw fetches the new neighbours and keeps the old ones; the choice is made at render time.
6. **The board as measured on 2026-12-21** (design §3): 20 pages a bracket at most, page 21 answering an error inside the rankings JSON; one row per guild; a Mythic row carries no `size`; `bracketData` is the raid's mean item level on the kill; bracket N covers `min + (N − 1) × bucket` up to `min + N × bucket`.
7. **The lean profile** (design §5.2): a reference pull skips the aura tables, the healing per death, both report rankings, the talents and the damage graph. A pull of ours fetches exactly what it fetches today, and a test pins its request list.
8. **A kill is judged by the code that judges ours** (design §5.4): it has no loss, every roster death counts, its adds are cut at its end. It writes no `findings`, no `death_defensives` and no `healing` rows.
9. **Schema version 6** (design §5.3). A database at version 5 is refused, and the error names the offline `lab load`.
10. **No other guild and none of its players is named** by the command or on a page (design §4, lab design §8.4).

#### Interpretations and deviations, decided while writing this plan

1. **The Fields-table rows land with the queries, in Task 1, not in the live run.** CLAUDE.md asks for a dated row once a field is verified and used, and `tests/test_skills.py` fails while the table says a field is queried that `queries.py` does not hold, or the reverse. The rows are `zone` on `Encounter`, `brackets` and `partitions` on `Zone`, `bucket` on `Zone.brackets`, and the raid board's `bracket` argument on `fightRankings`, all verified on 2026-12-19 or 2026-12-21. The prose the live run measures (the 20-page cap, a row's keys, `bracketData`, the cost of a kill and of a board page) goes into the skill in Task 12.
2. **`encounter_rankings._raid_size` becomes `raid_size`**, public and unchanged. The board reads a row's size by this one rule, as design §4 asks, rather than by a copy.
3. **`AssemblyPart = Literal["report_rankings", "talents", "damage_graph", "healing"]`**, and `assemble_encounter(query, report_code, fight_id, *, skip=frozenset())`. A skipped part is never asked for and reads as absent: no talents, `standing` and `boss_standing` None, so the partition falls back as on a wipe, an empty damage graph, no healing. The request order of what is asked stays the same.
4. **`PullProfile(skip, auras, fresh_report)`, with `OURS`, `REFERENCE` and `PROFILES: dict[Side, PullProfile]`.** The profile follows the side, so no caller can provision with one profile and load with another. `fetch_pull(source, report_code, fight_id, profile=OURS)`; `PullStreams` gains `profile`.
   - With healing skipped, the lab's own healing rows are skipped too: they replay the same requests.
   - `REFERENCE.fresh_report` is False: a logged kill does not change, so `provision_report` reads its report's `Fights`, `Abilities` and `Actors` only when they are not on disk. That is what makes "a kill already there costs nothing" (design §4) true. Ours are still read afresh on every run.
5. **`judge_pull` reads `pull.profile.judged`**: auras and healing both fetched. Without them it writes no findings and no defensive states, and still writes the death kinds, the phase windows, the reach and the add lives.
6. **A draw's files.** Each draw is one directory, `raw/others/boards/<encounter>-<difficulty>/<UTC start, %Y%m%dT%H%M%S%fZ>/`, holding `EncounterZone.json`, the zone it read, and one `bracket-<N>.json` per bracket read, each in the raw store's document format. A draw file is never replaced: `RawStore.save_draw` raises `FileExistsError` rather than overwrite one (design §5.1). The zone file is an addition to design §5.1's "one file per bracket": it records the brackets and the partition the draw was read under.
7. **A report code from the board is checked before any use.** `REPORT_CODE = re.compile(r"[A-Za-z0-9]+")` moves from `adapters/wcl/character_runs.py` to `src/wowperf/urls.py`, the module that already reads report codes from pasted input; `character_runs.py` imports it from there. Importing a character-rankings parser into the lab's raw store would couple the store to an unrelated module. `wowperf.urls.REPORT_PATTERN` keeps its own `{6,}` length rule for pasted input and is not touched.
   - **The board drops and counts such a row** with the rows naming no report or no guild (`Page.unusable`), rather than raising. One row of a thousand should not stop a draw that has already spent points on its pages, and the count is printed by the command and reported by the live run, where any non-zero figure is investigated.
   - **`RawStore._directory` raises `ValueError`** for a code that is not one segment of that alphabet, before any path is built, so nothing can write outside `<root>/<side>/`. `stream_path`, `lookup`, `replace`, `save`, `entries` and `fight_ids` all pass through it.
   - Every report code the code base and the tests pass to the raw store is already of that alphabet: the CLI's codes pass `REPORT_PATTERN`, and the fixtures use the codes listed under Global Constraints. The whole offline suite passed with the check in place.
8. **A row with no `startTime`, `bracketData` or `duration` raises `WclError`** naming the field, as `encounter_rankings._required` does: that is a changed board, not one odd row. A row's `deaths` defaults to 0, as the core reads it.
9. **The zone's brackets.** `Zone.last = max(1, ceil((max − min) / bucket))`; an item level below `min` is clamped to bracket 1, and one at or above `max` to the last. A zone is refused (`WclError`) when it has no zone, when its brackets are not of type `"Item Level"`, when the bucket is not positive, or when it names other than exactly one default partition.
10. **The stopping rule, exactly** (design §4). The brackets read are always one contiguous run, `lowest` to `highest`. The nearest unread edges are `item_level − floor_of(lowest)` below, when `lowest > 1`, and `floor_of(highest + 1) − item_level` above, when `highest < last`. The draw always reads our own bracket, then stops before the next bracket as soon as `count` candidates sit no farther than the nearer edge, or when no bracket is left. Distances and the edge are rounded to `TIE_DIGITS = 6` decimals: a raid's mean moves in steps of 0.05, and float noise must not split a tie.
11. **The sift's order follows design §4:** a candidate names a report, is not a report of ours, and has our raid size; then one kill per guild, its oldest by `(startTime, report code, fight id)`; then the ranking. A guild's kill set aside for size or as ours never displaces its other kill.
12. **Our reports** are every report of side `ours` in the database, whatever the boss: a report of ours drawn for another boss would still be ours.
13. **Our point is read before any request.** `references.our_point_in(database, encounter, difficulty)` refuses a missing database without creating one, and wraps `boss.choose_difficulty`'s refusal with a sentence naming `wowperf lab provision`. A night whose pulls carry no item level is refused. The latest report is ordered by `max(report_start_ms) DESC, report_code DESC`. Our size is the size most of the night's pulls had, the larger on a tie.
14. **`kill_facts`: the earliest page wins.** Board pages are stably sorted by their fetch time; the first page naming a `(report code, fight id)` gives its facts, and `first_drawn_at` is that page's fetch time, ISO seconds in UTC.
15. **`reference_pulls` reads the pull's own start and duration** from `fights`, as ours are read, and the partition and guild from `reference_kills`. A kill whose players carry no item level, a pull of ours, a pull no draw named, and a pull that is no kill are not listed. The board's own item level is kept beside the players' mean as `board_item_level`, for the live run's comparison.
16. **The choice's partition** is that of the loaded kill with the latest `first_drawn_at` (see design discrepancy 4).
17. **Drawing and fetching.** `draw_references` provisions each chosen kill alone (`fight_ids=(fight,)`, side `others`), then loads its report with `load_into`. A kill whose provisioning fetched nothing counts as already there. A kill whose report cannot be read (`IngestError`, a private or deleted report, a fight that is no boss fight) is refused and counted, never replaced by the next candidate. `RateLimitExceeded`, refused twice, and any other error stop the command, every kill loaded before staying loaded. The loader's summary is not re-checked kill by kill: a kill provisioned without error has every request `fetch_pull` makes on disk, and the loader replays exactly those requests.
18. **Quota.** The reserve is read before each kill, as `lab provision` reads it before each pull (design §4). Board pages, about one point each, go through `client.execute` directly and do not wait on the reserve. `draw_references` takes `sleep`, `say` and `now` without defaults, so it does not copy `provision.py`'s private helpers; the CLI passes all three.
19. **The command.** `--count` below 1 is refused with exit 2, as is a reserve outside `[0, 1)`: the reserve check moves out of `lab provision` into `_check_reserve`, shared, its comment kept. The command exits 1 when no kill is in hand, after printing, as `lab provision` does when it loads nothing. It prints our point, the brackets read with their pages, the candidates and what was set aside, the item-level span of the candidates and of the chosen kills, and the kills fetched, already there and refused; then the spend, as `lab provision` prints it. It prints report codes, which name no one, and no guild, server or player name.
20. **Test fixtures.** `tests/lab/boards.py` (new) builds board rows and pages as the board answered them, the fixture boss's zone (brackets 680 to 720, bucket 4; partition 2 the default), and `BOARD`, bracket 6's two pages. It imports nothing from `tests/lab/fixture.py`, which imports it. `LabApi` gains `source(asked)`, a plain payload source recording each request, and the `board` and `names` options.
21. **The end-to-end test has a file of its own,** `tests/e2e/test_lab_references_e2e.py`, so that the existing lab e2e keeps its measured cost line.
22. **Known limit: `lab load` loads our side only.** After a database rebuild, a reference kill returns when a later `lab references` chooses it again, at no cost but the board pages; a kill no draw chooses again stays out of the database. Purging and reloading the other side is slice 7's (design §11).
23. **The end-to-end test reads a Mythic night, fight 8 of the report `CLAUDE.md` names for it,** not the canonical Heroic wipe the design names (design §8). Every row of a Mythic board is twenty players, so every row is a candidate and an empty bracket costs one page. A Heroic board can hold no size-20 kill near an item level, and the draw would then read bracket after bracket of up to twenty pages: CLAUDE.md already sends the council's end-to-end test to this Mythic fight for the same reason. The canonical fights' environment variables are untouched.
24. **The version-5 refusal names both rebuilds** (design discrepancy 7): `lab load` for each report of ours, and `lab references` for each boss whose kills were drawn, which reads the board again and loads the kills already on disk without fetching them.

### The `lab-references-4a` plan (pull request #67): "Design discrepancies"

1. **`partition_source` on a reference kill.** Design §5.3 says `fights` holds NULL in both `wcl_partition` and `partition_source` for a reference kill. The code stores `wcl_partition` NULL, but `partition_source` as `"data/season.toml"`: `assemble_encounter` falls back to the season file whenever no report rankings were read (`src/wowperf/adapters/wcl/repository.py:318-319`), and the loader stores `loaded.partition_source` as it is (`src/wowperf/lab/store.py:599`). This plan keeps that: the column says where the core's figure came from, and the partition a reference is compared on is the board's, in `reference_kills`. Task 4 pins `(None, "data/season.toml")`.
   - **Ruling (controller, 2026-12-21):** kept as the plan has it, and design §5.3 corrected to say so. The column records where the core's figure came from, which is true; NULL would claim no figure was read.
2. **The stopping rule against one kill per guild.** Design §4 bounds the distance of the rows not yet read, but one kill per guild keeps a guild's oldest kill. A guild's older kill in an unread bracket would displace the kill kept for it, and could change the chosen set after the draw has stopped. The board holds one row per guild (design §3.1), which makes this rare; the live run counts the guilds seen in more than one bracket of one draw.
   - **Ruling (controller, 2026-12-21):** kept. Task 12 counts the guilds seen in more than one bracket and takes a non-zero count to the owner before the outcome is recorded.
3. **What a board row's `startTime` measures is not verified.** Design §3.1 lists the key without saying whether it is the kill's start or the report's. The draw's "oldest per guild" and "most recent" read it as the kill's start; `reference_pulls` takes the start from `fights` instead (`report_start_ms + start_ms`, the same formula as ours). The live run compares the two on every kill.
   - **Ruling (controller, 2026-12-21):** kept. Task 12 measures it, and a board start equal to the report's goes to the owner before Step 7.
4. **"The partition of the latest draw"** (design §6, rule 1). A draw is not stored as a row: each kill keeps the partition of the earliest draw naming it. This plan reads the latest draw's partition as that of the loaded kill with the latest `first_drawn_at`. The two agree whenever the latest draw named a kill no earlier draw named, which a patch change ensures, since a new partition's board holds kills no old draw saw.
   - **Ruling (controller, 2026-12-21):** kept. The case it exists for, a change of patch, is the case where the two readings agree.
5. **`encounter_rankings._raid_size`** is named private in design §4; this plan makes it public (decision 2).
   - **Ruling (controller, 2026-12-21):** kept, and design §4 corrected to name `raid_size`. One rule read from two places is better than a copy.
6. **The end-to-end cost.** Design §8 and §10 price the test at "about 55 to 71 points a run, plus the board pages". The test first provisions the canonical wipe as our night, which the design leaves out: `tests/e2e/test_lab_e2e.py:2` measured 126.03 points for the canonical wipe and kill together, cold. And the board pages are bounded only by the stopping rule. On a Heroic board short of kills near our item level, one kill could need many brackets read, at about one point a page and up to 20 pages a bracket.
   - **Ruling (controller, 2026-12-21):** the test reads a Mythic night instead (decision 23), and design §8 and §10 are corrected to count the wipe the test provisions.
7. **The rebuild named by the schema refusal.** Design §5.3 has the version-5 refusal name `lab load`, and `store.py:512-518` says to run it "for each report in the raw store". `lab load` loads our side only (`src/wowperf/cli.py:2885` passes `"ours"`), so it cannot rebuild a reference kill: `lab load refkill` would answer that the report is not in the raw store. Decision 22 records the limit.
   - **Ruling (controller, 2026-12-21):** the message names both rebuilds (decision 24, Task 8 edit 3b), and design §5.3 is corrected. A refusal that names a rebuild which cannot restore half the database would mislead the reader it is written for.

### The `lab-references-4b` plan (pull request #68): "Decisions and deviations"

The tasks cite these entries as "settled N" for the first list, and "decision N" for the second.

#### Settled in the design with the owner, 2026-12-21

1. **The section sits before « Méthode et limites »** and is titled « Face aux kills de notre niveau » (design §7).
2. **Three columns of figures:** « Nous, 17/12 », our latest night in its colour; « Kills proches », the median with its range; « Les plus rapides », the fastest quarter's median, paler (design §7).
3. **The kills take a hue of their own**, checked with the palette validator (design §7). See decision 11 and design discrepancy 2.
4. **The four parts and their rules:** the tempo, the adds, the damage by target and phase, and the deaths (design §7). Range and count show on hover and on keyboard focus, and tables scroll inside their card on a narrow screen.
5. **The choice is made at render time** (design §6): `comparable.choose`, the nearest 50, the fastest quarter rounded up, and nothing drawn below 3 kills.
6. **A kill has no loss** (design §5.4). Its deaths and its adds run to its end; ours stop at the loss.
7. **No other guild and none of its players is named** on the page (design §4, lab design §8.4 and §9.3).

#### Interpretations and deviations, decided while writing this plan

1. **`src/wowperf/lab/level.py` is new.** It holds our point and the kills' reader.
   - The boss page needs our point to read the kills chosen near it. `references.py` imports `boss.choose_difficulty`, so `boss.py` cannot import `references.py` without a cycle.
   - `our_pulls_at`, `our_reports` and `read_choice` move to `level.py` unchanged, and `references.our_point_in` calls them. The page and `lab references` find our latest night by the same query, ordered by `max(coalesce(report_start_ms, 0)) DESC, report_code DESC`.
2. **The section's model lives in `boss_model.py`.**
   - It reuses the night tables' private helpers, which Task 2 generalises over a `_Column` without changing a figure. A module of its own would have to import those helpers or copy them.
   - A refactor changes structure, not behaviour, so Task 2 adds no test. It runs the 144 tests that already pin every figure those helpers compute, before and after.
3. **Four states,** `LevelState`:
   - `no_kills`: no reference kill of the boss at the difficulty is loaded, so the choice has no partition.
   - `no_item_level`: our latest night carries no item level, so no kill can be chosen near it. It is checked first: without our point, the loaded kills cannot be counted.
   - `too_few`: fewer than `MIN_KILLS` kills chosen. The note states how many, and nothing else is read.
   - `drawn`: the section.

   `read_level` reads a kill's rows in state `drawn` only.
4. **Our column is every pull of our latest night,** resets and kills included, as « Ce qui tue » and « Les adds » count a night.
   - "Our latest night" is the report `read_level` names as our point, `LevelRows.report_code`. The model finds it among the page's nights by that code, never by position.
   - A drawn comparison whose night is not on the page, or that lacks our item level or the partition, raises `ValueError`. The reader never produces one, and the test pins the refusal.
5. **The tempo.**
   - **Its lines:** one per phase that some column opened or some pull of ours was lost in, by id, with « phase inconnue » (`phase_id` None) last. Each phase is named as our latest night names it, else as the kills do: the rule `_latest_names` already applies to the page's phases.
   - **For us:**
     - A phase is reached when it opened at or before the pull's reach, `opened_at_ms <= reach_ms`, as `phase_at` reads it. A phase opened after the loss is one the raid never fought in.
     - The opening is the median over the pulls that reached the phase. The design's "the moment it opens" is read this way, since an opening after the loss is no moment of ours.
     - The share is over every pull of the night.
     - The loss moment is the median reach of the pulls lost in that phase.
   - **For the kills:** the median opening, and the median time spent in the phase, from `phase_time`.
   - **A last line, « Durée d'un kill »:** the kills' median duration. Ours is over our night's kills, and reads « — » when the night has none.
6. **The adds.**
   - The tables are the types of « Les adds » that some column of the section met, in the order of « Les adds ». Design §7 aligns the section to « the types and waves of « Les adds » ».
   - Each type's waves are every wave some column met.
   - A type that only the kills met is named on one line under the tables, « Seuls les kills rencontrent aussi : … », and gets no table.
   - **What a wave counts:** for us, the lives that arrived before the loss; for a kill, every life. A kill's life is `killed` or `alive`, never `after_loss`.
   - **A wave's pulls are counted by report and fight.** `_wave_cell` counted them by fight id, which was sound while a group of pulls was one report's. Every kill is often fight 1 of its own report.
7. **The damage follows part 3b's rules over the section's rows:**
   - the 10 s floor;
   - the parts of the boss first, marked « (boss) »;
   - a shared name followed by its game id.

   A target is an add when some life on our latest night or on a chosen kill names its game id. Any other target is a part of the boss, as part 3b reads it. The Venom Eggs met only by the kills are therefore an add, not a part of the boss.
8. **The deaths.**
   - **Per pull:** before the loss for us (`deaths_before_loss`), and every roster death for a kill.
   - **The kinds:** one 100 % bar per column. The legend counts each death of the section once, since the fastest are among the kills.
   - **The killing abilities:**
     - rates per pull of their own column;
     - an ability under `KILLER_PERCENT` (5 %) in every column folded into « autres »;
     - the rows ordered by our column first, where the night table orders them by the latest night.
   - A tooltip names the fights for our column only. A kill's fight id says nothing without its report, and its report is never named (decision 12).
9. **The head** states:
   - the number of kills;
   - their item-level span against ours, « de 335,35 à 335,55, pour nos 335,45 », with two decimals and a decimal comma (`figures.item_level_text`);
   - the first and last kill dates, in UTC;
   - the partition, by number (design discrepancy 1);
   - how many are the fastest.

   It closes with « Aucune guilde, aucun serveur, aucun joueur n'est nommé. »
10. **Badges.**
    - The kill count is `mesuré`, the item-level span `dérivé` (a median of means), and the dates and partition `mesuré`.
    - Every figure column of the section's tables carries a badge in its header, as part 3b's tables do. The test reads every `th.num`.
11. **The kills' colours:** blue `--kr` for « Kills proches », and a paler blue `--kr2` for « Les plus rapides ».
    - The fastest's cells also take `--ink2`, so "paler" reads in the figures as well as the swatch.
    - The swatches appear in the column labels and the legend only. No bar of the section is drawn in the kills' colours: the kind bars keep the kinds' colours.
    - The verdict of the validator is under "Palette verdict" below.
12. **No reference report code and no link to a kill's report appear on the page.** The design asks for none, and a report names its guild and its players. Task 9 tests it, and Task 13 tests it through the fixture's draw.
13. **`Level.max_kills = DEFAULT_COUNT`.** The method says the page keeps « les 50 plus proches », whatever count the last draw fetched, as `read_choice` does.
14. **« Méthode et limites » gains eight lines,** and its last line becomes « Ce qui n'est pas ici. Où chacun se tenait. »:
    - **« Kills de notre niveau »:** our point, the draw rule, the choice rule, and that the head states the span covered.
    - **« Les plus rapides »:** the quarter rounded up, by fight duration.
    - **« Comptes »:** a kill has no loss, and our column counts every pull, resets and kills included.
    - **« Tempo »:** decision 5's reading of "reached" and "time spent".
    - **« Vagues alignées »:** waves aligned by number, which holds for timed arrivals; the arrival times show where it slips.
    - **« Classement »:** in a bracket the board shows only the 1000 fastest guilds, and each one's best kill. "One kill per guild, its oldest" therefore acts only across brackets, and a chosen kill may be a guild's later, faster kill. This was not measured (design §13.3; design discrepancy 3).
    - **« Partition »:** why the partition is named by number (design discrepancy 1).
    - **« Ce qui n'est pas jugé »:** the other guilds' defensives, healing and auras are neither read nor judged; no guild, server or player of theirs is named, and none of their reports is linked.
15. **The no-name test** (Task 13) extends 4a's `test_no_reference_guild_realm_or_player_name_reaches_a_table_or_the_page`.
    - **What it plants:**
      - The fixture's reference reports give their players a realm distinct from ours, `THEIR_REALM = "Kirin Tor"`, which part 4a's review asked for.
      - The player is renamed `Bríala`, and the board already names a guild and a realm.
    - **The sweep reads every `VARCHAR` column of every base table through `information_schema`,** not only the tables `store.TABLES` declares, so that a table created another way cannot keep a name unseen. `lab_schema`, outside `TABLES`, holds an integer only. The wider sweep costs nothing.
    - **Where the names may sit:** the realm is found in `players.server` and the player in `players.name` and `actors.name`, the pull's own rows, which no page reads for another guild (lab design §8.4).
    - **Two controls make the absence meaningful.** The test asserts that the page draws the kills (« 3 kills d'autres guildes »), so the section is there. And the realm's own row in `players.server` proves that the sweep reads the column a realm would sit in.
16. **`drawn` stays at the end of `tests/lab/test_store.py`.** The brief moves it to `tests/lab/boards.py` "once 4b needs it", and 4b does not.
    - The model's tests build `LevelRows` directly.
    - The reader's tests write `reference_kills` rows through `tests/lab/rows.py`'s `reference` builder.
    - Task 13 draws through the fixture's board.

    Moving a helper no new test calls is churn.
17. **The end-to-end test extends 4a's** `tests/e2e/test_lab_references_e2e.py`, rather than adding a file.
    - After the live draw of one kill, it writes the boss page offline and checks the page: it is self-contained, it shows the `too_few` note for one kill, and the kill's report code is absent.
    - The page spends nothing, so the test's cost stays as 4a measured it: 87.24 points, cold, on 2026-12-21.
18. **Tooltip ids of the section begin `tip-v`:**
    - `tip-vt{line}-n{column}` for the tempo, and `tip-vu-n{column}` for the kill duration;
    - `tip-vw{type}-{wave}-n{column}` for the waves;
    - `tip-vd{phase}-{target}-n{column}` for the damage;
    - `tip-vm-n{column}`, `tip-vb{column}-{kind}` and `tip-vk{row}-n{column}` for the deaths.

    They cannot collide with the page's other tips. An empty cell has no tooltip and no keyboard stop.

### The `lab-references-4b` plan (pull request #68): "Design discrepancies"

1. **The patch is not in the database.** Design §7's header states "the patch".
   - The database keeps the partition's number (`reference_kills.wcl_partition`), not its name. The partitions' names are in each draw's `EncounterZone.json` under `lab-data/raw/others/boards/`, and the page reads the database alone.
   - The head says « dans la partition 2 du classement de Warcraft Logs », and the method's « Partition » line says why.
   - The alternative is schema version 7, with the partition's name stored at load from the draw's zone file: a schema change and a rebuild of the owner's database, for one label. It is not in this plan, and it is the owner's call.
2. **The kills' hue is the burst's blue.** Design §7 asks for a hue of the kills' own, distinct from the nights' and from the older nights' grey.
   - The lab's palette already uses its hues for the two nights, the grey and the death kinds. The validator rejected every candidate but blue against the nights' magenta and green, light and dark (Palette verdict below). Blue is « burst »'s `--k1`.
   - The mitigation is decision 11: the kills' blue marks only the column swatches. The kind bars, where « burst » is drawn, are bars of kinds, never of columns.
   - If the owner wants a hue no other mark uses, the palette must grow a ninth hue, and the validator says none passes today.
3. **"One kill per guild, its oldest" acts only across brackets** (4a plan design discrepancy 2, design §13.3).
   - The speed board holds each guild's fastest kill within a bracket, so a chosen kill can be a guild's later, faster kill whose older kill sits in a bracket the draw never read.
   - The method states the limit, unmeasured. Task 16 measures it, gated on the owner's go-ahead.
4. **"Each of its four tables"** (design §7). The section draws:
   - one tempo table;
   - one table per add type;
   - one damage table per phase;
   - one deaths card of three parts.

   These are the four kinds of table §7 lists, each cut as part 3b cuts the page's own, so a narrow screen scrolls one table at a time.
5. **"Every figure cell shows its range and the number of kills behind it"** (design §7). Our column's tooltips count our night's pulls, not kills. The kills' tooltips count kills, and say « par kill » where ours say « par pull ».

### The `lab-references-4b` plan (pull request #68): "Palette verdict"

`dataviz/scripts/validate_palette.js`, run with `node` on 2026-12-21. The bundled script's path holds a version number and is not repeated here.

| Set | Light | Dark |
| --- | --- | --- |
| Nights and kills: magenta, green, blue | `#ee7fac,#008a17,#257de0` ALL PASS; colour-blind distance 13.1, normal 28.1; `#ee7fac` contrast warns at 2.54 | `#e24d8b,#0aac23,#338ced` ALL PASS; colour-blind 10.1, normal 28.5 |
| The same with the paler blue | `+#84b9f3` ALL PASS; colour-blind 10.4, normal 19.3; contrast warns at 2.06 | `+#1757ac` fails only the lightness band, at 0.468, as a step of one hue is meant to |
| The two blues as an ordinal pair | `#257de0,#84b9f3` ALL PASS | `#338ced,#1757ac` ALL PASS |
| With the older nights' grey | colour-blind 13.1, normal 17.5 | colour-blind 8.0, between the grey and the magenta, already the case before this plan |

Rejected hues:
- red: normal distance 14.3 against the magenta in light, colour-blind 4.7 in dark;
- violet: 14.2 against the grey in dark;
- orange, aqua and yellow: each fails against a hue the page already uses.

The contrast warnings are on swatches, which carry no text. The figures keep the page's ink.
