# Mythic+ runs and characters

Part of the `wcl-api` skill, whose `SKILL.md` holds the rules: every claim here carries its date.

## Mythic+ in the schema

Verified 2026-09-03 against the Warcraft Logs GraphQL schema.

A complete Mythic+ run is one `ReportFight` with `keystoneLevel != null` and `kill == true`.
It carries `keystoneAffixes`, `keystoneTime` (Blizzard's official penalty-inclusive time),
`keystoneBonus` (1, 2, or 3 chests), `rating`, `countReached`, `countRequired`, and
`npcCountMap`.

The roster comes from three index-aligned arrays on the same fight: `friendlyPlayers` (actor
IDs, joined against `masterData.actors`), `friendlySpecs`, and `friendlyItemLevels`. All
three were confirmed present on `ReportFight` by live schema introspection on 2026-09-04.

`ReportFight.friendlyPlayers` is the roster of **that fight**. `masterData.actors` lists every
actor in the **report**, across all its fights, so filtering a fight's roster from `masterData`
alone silently includes players who were never there.

Segmentation hangs off `dungeonPulls: [ReportDungeonPull]`, each with `startTime`,
`endTime`, `encounterID` (0 means trash), `enemyNPCs[].gameID`, and `x`/`y` giving the map
position of the first mob damaged.

**A pull can be listed twice, and only on an unfinished key** (measured offline 2026-10-13 over
the local cache). 21 entries of `dungeonPulls` repeat the entry just before them, with the same
`encounterID`, `startTime`, `endTime` and `enemyNPCs`: 8 boss pulls and 13 trash pulls. All 21
sit on keystone fights without `kill` (19 of 213 such fights); none of 178 completed keys and no
raid fight carries one, and no near-duplicate or overlapping copy appears. `select_keystone_fight`
refuses a fight without `kill`, so neither our run nor a reference ever loads one, and no
analyser sees a copy today. The boss windows of buff and debuff uptime still drop one through
`boss_debuffs.boss_pulls_listed_once`; any other consumer would double-count it, so a completed
key with a copy is the case to re-measure first.

`npcCountMap` maps NPC IDs to the enemy-forces count each kill awards. Joined against deaths and
divided by `countRequired`, it yields per-pull trash percentage without any external data source,
and this project reads those deaths from the API rather than from a raw combat log it never
reads: `events(dataType: Deaths)`, keeping the events whose `type` is `"death"`. Checked
2026-09-05 against `src/wowperf/adapters/wcl/queries.py` and
`src/wowperf/adapters/wcl/ingest.py`. `UNIT_DIED` is the client-side combat-log line for the same
moment; it is not in this schema and nothing here queries it.

Timestamps on fights and pulls are relative to report start. `Report.startTime` is absolute
epoch milliseconds.

## Gear and the secondary stat block

Measured 2026-09-14 against the gear report fight 1 and the canonical keystone report
fight 36, five players each. The whole probe cost roughly 15 points of the 3600-point hour.

**`Report.playerDetails` returns a `JSON` scalar** and accepts `difficulty`, `encounterID`,
`endTime`, `fightIDs`, `killType`, `startTime`, `translate` and `includeCombatantInfo`.

**The envelope wraps the roster in a `data` key.** The probe behind every number in this
section traversed exactly `response["reportData"]["report"]["playerDetails"]["data"]["playerDetails"]`
against the live API, measured 2026-09-14. `playerDetails` returns a `JSON` scalar, and like
`graph` and `table` elsewhere in this codebase, its payload sits one level down from the field
itself, under a `data` key.

**`combatantInfo` is `[]` unless `includeCombatantInfo: true` is passed** — an empty list, not an
object, which makes the field look empty on a first read. With the flag it is an object carrying
`artifact`, `factionID`, `gear`, `heartOfAzeroth`, `specIDs`, `stats`, `talentTree` and `talents`.

Each player entry carries `combatantInfo`, `guid`, `healthstoneUse`, `icon`, `id`,
`maxItemLevel`, `minItemLevel`, `name`, `potionUse`, `region`, `server`, `specs` and `type`,
grouped under `tanks`, `healers` and `dps`.

**`stats` holds ratings, not percentages**, each as `{min, max}`: `Crit`, `Haste`, `Mastery`,
`Versatility`, `Leech`, `Avoidance`, `Speed`, `Strength`, `Stamina`, `Item Level`. One player read
`Crit 904`, `Haste 865`, `Mastery 1196`, `Versatility 0`. Converting a rating to a percentage
needs a per-level coefficient that has no API source here. `min` equalled `max` for every stat of
every player observed.

**Cost: `playerDetails` with `includeCombatantInfo: true` priced at 2.00 points** from its own
`rateLimitData`.

**A full-roster analysis multiplies that call, not just its cost.** Measured 2026-09-14 on an
`analyze --all-players` run against a five-player roster: 19 `PlayerDetails` calls for 38.00
points, inside a 219.47-point total against the 3600-point hourly budget. The driver is that
each analysed player draws its own specialisation's parse sample, and each reference report
needs its own fetch. `Talents` and `Fights` issued exactly the same 19 calls on that run, so
this scaling predates the gear work rather than being introduced by it.

**`talents` is empty on both routes.** `combatantInfo.talents` and the `talents` field on a
`DamageDone` table entry both returned `[]` for all ten players. Talents come from
`talentImportCode`, or from `talentTree` below.

**`table(dataType: DamageDone, hostilityType: Friendlies, fightIDs: [N])` priced at 0.00
points** and carries the same `gear` array, so it is the cheaper route when gear is wanted
without stats. Its entries carried `abilities`, `activeTime`, `activeTimeReduced`,
`damageAbilities`, `gear`, `guid`, `icon`, `id`, `itemLevel`, `name`, `talents`, `targets`,
`total` and `type` — **not `pets`**, which the 2026-09-12 note in `damage.md` records on the same entry.
The discrepancy is unexplained and nothing depends on it. Called without `fightIDs` the query
fails: *"You must either provide fightIDs, or provide startTime and endTime."*

**Each `gear` element** carries `id`, `slot`, `quality`, `icon`, `name`, `itemLevel`,
`permanentEnchant`, `permanentEnchantName`, `bonusIDs` and `setID`, plus `gems` where the item has
any. All eighteen slots, 0 to 17, appear for every player.

**Slot indices, read off icon filenames** rather than assumed: 0 head, 1 neck, 2 shoulder,
4 chest, 5 waist, 6 legs, 7 feet, 8 wrist, 9 hands, 10 and 11 rings, **12 and 13 trinkets**,
14 back, 15 main hand, 16 off hand. Slots 3 and 17 were not identified.

**An item-sourced cast joins to its item by name.** Warcraft Logs names an on-use trinket's spell
after the item. Against the 81 items equipped by the five players of the gear report, joined to
the 2834 distinct ability names in this project's cache: 5 item names are also ability names, 4 of
them trinkets, out of 10 trinkets equipped. The other six are passive and fire no named spell.
**This shows a name match indicates an item source; it does not show every item-sourced ability
matches by name.** A non-match means unknown, never "this is a class spell".

**`setID` needs a slot rule.** The tier set is class-specific and sits in slots `{0, 2, 4, 6, 9}` —
observed 2055 Death Knight, 2060 Mage, 2062 Paladin, 2063 Priest, 2064 Rogue, 2065 Shaman, 2067
Warrior, at 4 or 5 pieces. **Set 2070 spans classes**, appearing for four different ones in slots
12 and 15, and is not tier. Counting equal `setID`s without the slot rule over-counts.

**Enchantable slots do not need hardcoding.** Across ten players, slots 0, 2, 4, 6, 7, 10, 11 and
15 were enchanted 10/10; slots 1, 3, 5, 8, 9, 12, 13, 14 and 17 were 0/10; slot 16, the off hand,
was 1/10. The sample defines the rule: a slot is enchantable when every comparable member
enchanted it.

## `talentTree` gives each player's talents by entry id

Read live on 2026-12-29 on 32 raid pulls: a list of `{id, nodeID, rank}` under `combatantInfo`, filled for
every player of every pull. `id` is the game's `TraitNodeEntry` id, not a spell id; the game's public tables
join the two, and 1,528 of the 1,548 entries of one pull were found there. `build_talents`
(`src/wowperf/adapters/wcl/loadouts.py`) reads it. 2.00 points a pull, the price of `playerDetails`, again on
the 50 kills read the same day: 100.00 points for 50 calls.

**A versatility rating can be under zero.** Read on 2026-12-29 on 80 raid pulls, 1,600 players: 246 of them have
one, down to -231, and none has another rating under zero. The four ratings of those players still add up to what the
others' do. What takes it away is not known.

## Leaderboards return report codes

Verified 2026-09-03. Both `worldData.encounter.characterRankings` and
`worldData.encounter.fightRankings` return rows containing `report { code, fightID, startTime }`.
The pipeline "find a top run, then fetch its log" works end to end.

`FightRankingMetricType` includes `speed` and `score`. `CharacterRankingMetricType` includes
`playerscore`, documented as "used by WoW Mythic dungeons".

**Unverified convention:** community code current as of August 2026 uses
`bracket = keystoneLevel - 1` and passes `className` and `specName` together. Neither
appears in the documentation. The implementation must assert this rather than assume it.

**`playerscore` returns rows for tank and healer specialisations, not only damage.** Measured
2026-09-10 against encounter 12825 at keystone level 16, one query per specialisation on a real
five-player roster: Priest/Shadow 72 rows, DeathKnight/Blood 81, Shaman/Elemental 82,
Paladin/Holy 75, Mage/Arcane 82. The tank and the healer sit inside the same range as the three
damage specialisations, so a per-player parse comparison is not silently unavailable for two of
five players. Five queries spent 5.04 points, about 1.01 each, matching the `CharacterRankings`
price recorded in `cost.md`. This settles the first of the three things
`docs/plans/2026-09-10-per-player-page-design.md` §13 records as blocking J2.

**`worldData.encounter(id:)` takes the dungeon's encounter id, not a boss pull's.** Measured
2026-09-10, same run: `Run.encounter_id` is 12825 and returns rows, while the `encounterID` of a
boss `ReportDungeonPull` on that same run is 3209 and returns `encounter: null` — which this
project surfaces as `WclError: The rankings response carried no encounter`. Both numbers are
called an encounter id and only one addresses a leaderboard. A query with the wrong one still
costs its point.

## A Mythic+ board stops at 2,000 rows, and is cut by region but not by realm

Measured 2026-12-30 by live query through `WclClient`, about 40 points, on `characterRankings(metric: playerscore)`
of zone 55 for DeathKnight/Blood, two dungeons, keystone levels 18 to 23. No player is named here.

- **A page holds 100 rows and the 20th is the last.** Page 21 answers the error "maximum page value supported by the
  API is 20". So one dungeon, level and specialisation gives 2,000 rows at most, at about 1.01 points a page. At +19 the
  20th page of the world board still scored 474.9 to 475.0, all of them timed keys.
- **`serverRegion: "EU"` cuts the board, and so reaches deeper.** On the same dungeon the 20th page scored 470.2 to
  470.5; on another it ended among the untimed keys, at 319.0. **`serverSlug` is refused**: "Zone does not support server
  rankings".
- **`bracket` is the keystone level less one**, as assumed above: the zone's brackets run from 2 to 30 under the name
  "Keystone Level", and bracket 18 returned the +19 keys.
- **Between 56 and 89 rows in 100 carry a report**, by page and level. The others cannot be read.
- **`playerscore` rates the party's key**, by its level and its time: rows with the same score had the same duration.
  It does not rate how the player played.
- **A party's key stands under one report on a board, as far as seen.** Read 2026-12-31 on 1,992 rows of `LogsOnly`
  boards, one dungeon at one level, EU, two tank and two healer specialisations:
  - 209 pairs of rows name one report and fight, with one duration each time.
  - 160 pairs of other logs start within two minutes of one another, the nearest in length 1,214 ms apart, so none is
    one key logged twice.
  - 41 pairs of other logs within 12 hours last within 200 ms of one another, hours apart.
- **A row gives no item level.** `includeCombatantInfo: true` adds `gear`, whose 18 items hold only `icon`, `id`, `name`
  and `quality`, and a `talents` list that came back empty. The item level comes from the report's own fight list.
- **`metric: dps` answers too**, and mixes in untimed keys (scores down to 319).
- **`leaderboard: LogsOnly` leaves out the rows with no public log**, read live the same day: every page came back with
  100 rows that carry a report, in the order they have on the whole board. The enum `LeaderboardRank` holds `Any` and
  `LogsOnly`. The 20th page then reaches further down: 456.45 in place of 457.33 on one dungeon at +18, 455.90 in place
  of 456.67 on another. `SCORE_BOARD_QUERY` asks for it, for `wowperf keys references` alone.
- **From 1 to 4 rows in 100 name no player**: `hidden: true`, the name `Anonymous`, no `server` key at all, and a report
  code that starts with `a:`.
- **A page past the board's end answers no row** and `hasMorePages: false`, and page 21 an error inside the JSON. A full
  20th page says `hasMorePages: true`.
- **`serverRegion` is read in either case**: `eu` and `EU` gave the same page, an unknown one the error "Invalid region
  specified". A null one is the world's board. EU, US, KR, TW and CN each answer.
- **`specName` takes the name without its space**: `BeastMastery` answers and `Beast Mastery` is refused, "Invalid class
  and spec specified".
- **Not settled: `filter`.** `"items.330.335"` answered 0 rows and `hasMorePages: true`. The string was a guess, so this
  says nothing of whether an item-level filter exists.

**A whole reference key costs 27.6 points on average** (six +19 keys, 24.4 to 33.3), with its player's auras and the
party's debuffs. The healing windows before each death are 3.8 of them. One key weighs 11.7 MB as JSON, 0.7 MB gzipped.

## A character's ranked runs (verified 2026-10-14)

Verified 2026-10-14 by live query through `WclClient`, for 5 points, against one character's
public rankings on the EU region and against a name that does not exist on the same realm. The
character is deliberately not named here.

- **Zone 55 is a Mythic+ zone with exactly one difficulty.** `worldData { zone(id: 55) { id name
  difficulties { id name } encounters { id name } } }` answered `"Mythic+ Season 2"`, difficulties
  `[{"id": 10, "name": "Dungeon"}]`, and eight encounters (the dungeons, each with an id and a
  name). A raid zone lists other ids: zone 8 listed `[5 Mythic, 4 Heroic, 3 Normal, 1 LFR]` and
  zone 5 added `2 Flex`. Zone 3 ("Challenge Modes") also lists `[{"id": 10, "name": "Dungeon"}]`,
  so difficulty 10 identifies a dungeon zone, not the current Mythic+ season: the zone id still
  comes from the caller. `worldData { zones { id name difficulties { id name } } }` lists them.
- **`characterData.character(name:, serverSlug:, serverRegion:)` answers `id` and `hidden`, and
  `encounterRankings(encounterID:)` is a JSON scalar taking one encounter**, so one alias per
  dungeon (`e<ID>: encounterRankings(encounterID: <ID>)`) asks for all of them in one query. Its
  top-level keys were `averagePerformance`, `bestAmount`, `difficulty`, `fastestKill`,
  `medianPerformance`, `metric`, `partition`, `ranks`, `totalKills` and `zone`. Warcraft Logs
  describes `encounterRankings` as "not considered frozen, and it can change without notice", so
  `build_ranked_runs` refuses a changed shape rather than reading it as an empty history: it
  raises when a dungeon's alias is absent from the character, when a block has no `ranks` key, and
  when a rank has no `report` key. A `null` block, or a `null` `ranks`, is a dungeon with no runs.
- **`ranks` lists every ranked run, not only the best one**: 16 ranks for one dungeon, several per
  keystone level. A rank carries `affixes`, `amount`, `bestSpec`, `bracketData`, `class`,
  `duration`, `faction`, `guild`, `historicalPercent`, `historicalTotalParses`, `leaderboard`,
  `lockedIn`, `medal`, `rankPercent`, `rankTotalParses`, `report`, `score`, `spec`, `startTime`,
  `todayPercent` and `todayTotalParses`.
- **`bracketData` on these ranks is the keystone level itself** (10 through 18 seen). On the
  `characterRankings` leaderboard the `bracket` argument is the level minus one, and the rows carry
  the level (`rankings.bracket_for`, confirmed 2026-09-04); the character query passes no bracket. `spec`
  is the specialisation's name, and `startTime` is the run's own start in epoch milliseconds.
- **`report` is `{code, fightID, startTime}` for a public log**, with a 16-character `code`, an
  integer `fightID` and an epoch-millisecond `startTime`. **A rank with no public log carries
  `report.code == ""`, `report.fightID == null` and `report.startTime == null`** (3 of the 16
  ranks), while the rank's own `startTime` is still present. A reader must therefore take the start
  time from the rank, never from its `report`.
- **A name that does not exist on the realm answers `character: null`**, not an error.
- **`zoneRankings` and `recentReports` are not used.** The probe never queried either, so the
  table lists them as unqueried, not as verified: probe one before putting it in `queries.py`.
- **Both queries go to the one-day cache tier**, because a character's list changes with every key
  they play: `WclCharacterRepository` caches through whatever cache it is handed, and the
  command hands it that tier.
- **The selection queries cost 9.01 points for an eight-dungeon zone** (measured 2026-10-14, cold):
  the `Zone` query 1.00 point, one call, and the `CharacterRuns` query 8.01 points, one call, for
  eight aliased `encounterRankings`. Two zones were measured, both with eight dungeons, and each
  read 1.00 plus 8.01. Whether the cost scales with a zone's dungeon count is unconfirmed: no
  zone with another count was itemised. A selection-only pre-check over every zone that lists
  difficulty 10 was run as well, but its cost per zone was not itemised and is not a measurement.
- **A whole `character` run is dominated by the per-run analyses, not the selection**: 1090.57
  points for eight dungeons read cold (2026-10-14), about 136 a dungeon, of which 9.01 was selection.
  An archived report fails its first query with "This report has been archived. Subscribing users can
  access the report content via the /user API endpoint." (a `WclError`, not a rate-limit); five
  such loads in a row cost 38.27 points in all, selection included.
