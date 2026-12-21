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

- **Our reference point is our latest night at the boss**: the latest report of ours, by
  `report_start_ms`, holding the boss at the difficulty.
  - The difficulty defaults to that of our latest pull at the boss, as `lab boss` chooses it.
  - With no night of ours at the boss, the command refuses before it fetches anything, and names
    `lab provision`.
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
