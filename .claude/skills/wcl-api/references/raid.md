# Raid fights and their boards

Part of the `wcl-api` skill, whose `SKILL.md` holds the rules: every claim here carries its date.

## `fightRankings` takes `difficulty` and `partition`, and `execution` is a deathless-kill board

Verified 2026-09-04 against the live schema (recorded in
the "Verified schema" table of the `mplus-comparison` plan, commit `ebe3ddc8`) and again 2026-09-13
against a real raid encounter (`docs/plans/2026-09-13-raid-analysis-design.md` §2.1):
`Encounter.fightRankings` and `Encounter.characterRankings` each accept `difficulty: Int` and
`partition: Int` alongside `bracket`. Mythic+ passes `bracket`; a raid boss has no keystone level
and passes `difficulty` and `partition` instead. `FightRankingMetricType` offers `default`,
`execution`, `feats`, `score`, `speed` and `progress`.

Measured 2026-09-14: querying one boss's `fightRankings` under three metrics, `default` and
`speed` return byte-identical row sets with deaths ranging 0 to 20, while `execution` is a
separate board overlapping them on 7 of 50 rows with deaths ranging 0 to 1 — the near-deathless
kills a mechanics comparison wants as its reference. `progress` carried a null `report.code` on 39
of its 50 rows; `execution` carried none, but the shape exists and `build_reference_kill_rows`
drops any row it finds.

A `fightRankings(metric: execution)` row carries `report { code, fightID }`, `size`, `duration`
and `deaths` — response keys nested inside the endpoint's opaque JSON, the same class of field
as the aura table's `totalUptime`/`totalUses`/`bands` (`auras.md`), so they are documented here rather
than as rows of the machine-checked table: nothing in `queries.py` selects them by name, because
`fightRankings(...)` returns a `JSON` scalar with no sub-selection to check against.
`ReferenceKillRow.duration_seconds` divides `duration` by 1000, exactly as `SpeedRow` does.

**Corrected 2026-09-14: `fightRankings` echoes no `difficulty` per row.** The paragraph above
used to list `difficulty` alongside `size`, `duration` and `deaths` as a field the row itself
carries, on the strength of an entry "verified... 2026-09-13 against a real raid encounter."
That entry was wrong. Measured live against the canonical raid report, both fight 2 (encounter
3470) and fight 30 (encounter 3492), 50 rows apiece: every row's keys are exactly `server`,
`duration`, `startTime`, `report`, `damageTaken`, `deaths`, `tanks`, `healers`, `melee`, `ranged`,
`guild`, `bracketData`, `size` -- `difficulty` is absent from all 100 rows checked, on two
different encounters, both requested with `difficulty: 4`. `difficulty` is a request argument to
`fightRankings` only (see the paragraph above this one); the API never echoes it back on a row,
and no field in the response substitutes for it -- `bracketData` was observed but its meaning is
not verified, and this project does not guess at what an unverified field holds. The offline
fixture exercising `build_reference_kill_rows` had hardcoded `"difficulty": 4` into its rows,
which is why this went unnoticed until a live run: the row shape under test did not occur.
`select_reference_kills` filtered on `row.difficulty == our_difficulty` for the same reason and
has had that filter removed rather than back-filled, since `reference_kills` already passes our
own difficulty as the query argument -- every row the API returns is at that difficulty already,
so the per-row check could never have failed in production.

**A row carries `size` only where the difficulty lets raid size vary. Measured 2026-09-18.**
The key set above was taken at `difficulty: 4` on both encounters, and it does not hold at
`difficulty: 5`. On the Nek'zali report, whose two raid encounters differ in little else:
encounter 3492 at difficulty 4 carried `size` on all 50 rows, and encounter 3470 at difficulty 5
carried it on none of its 50. Each board returned exactly one distinct row key set, so `size` is
absent from the Mythic board altogether rather than optional on it. The reading is consistent
with the API omitting a field that cannot vary -- Mythic raid size is fixed at 20, and every
difficulty below it is flexible -- but the mechanism is inferred and only these two difficulties
were read.

`build_reference_kill_rows` read `row["size"]` bare, so `wowperf raid` died with `KeyError` on
every Mythic boss fight ever passed to it. **The role counts are the substitute, and they are
measured rather than assumed:** on the difficulty-4 board, where both are present,
`tanks + healers + melee + ranged` equalled `size` on 50 of 50 rows with no disagreements. The
row's own `size` is still preferred wherever the board states one.

This is the second defect on this board found by a row shape that did not occur offline, and the
paragraph above names the first. Both times the fixtures were right and an argument had simply
never been passed: `difficulty: 4` hardcoded into a fixture the first time, and no live run ever
made at `difficulty: 5` the second. **The question that finds this class is which argument values
the live runs have actually taken**, not whether a live run happened.

**A row's `deaths` counts death events, not the players behind them. Measured 2026-09-18.**
Twelve rows of encounter 3492's `default` board at `difficulty: 4, partition: 1`, each joined to
its own fully paginated `events(dataType: Deaths)` stream for the report and fight the row names.
**Four of the twelve had at least one player die more than once, and those four are the only ones
that can tell the two readings apart**: on all four the row's `deaths` equalled the death-event
count and differed from the count of distinct `targetID`s -- claimed 6 against 6 events and 5
players, claimed 5 against 5 and 3, claimed 5 against 5 and 4, claimed 4 against 4 and 3. On the
remaining eight nobody died twice, so both counts agreed and neither reading is excluded by them.
Across all twelve, `claimed == events` held 12 of 12 and `claimed == distinct players` held 8 of
12. The whole probe cost 35.6 points of 3600.

So anything set beside this field has to be an event count. `attempt_shape.classify_attempt`
compared a count of distinct players against a median of it until this was measured, and
`compare_lethal_abilities` counted events correctly while wording them as players; both are
corrected.

**The board to take this reading on is not encounter 3470's.** The 2026-09-14 note above records
`default` and `speed` there "with deaths ranging 0 to 20"; measured again 2026-09-18, the same
board at the same difficulty and partition read `{0: 40, 1: 9, 2: 1}` -- a maximum of 2 over 50
rows, which cannot separate an event from a player at all. Encounter 3492's board at the same
difficulty read `{0: 7, 1: 15, 2: 9, 3: 8, 4: 6, 5: 2, 6: 3}`. Whether the 0-to-20 reading was of
a different board or the board has simply moved in four days is not established, and the older
line is left standing rather than overwritten: what is recorded here is that a range deep enough
for this measurement has to be looked for rather than assumed.

## A raid kill board is read by item-level bracket

Measured 2026-12-21 on Ula'tek (encounter 3492) at Mythic (difficulty 5), zone 53, partition 2,
while `docs/plans/2026-12-21-lab-references-design.md` §3 was written, then by that design's live
draw the same day (§13). Each claim below says which.

- **`fightRankings(bracket:)` on a raid board selects an item-level bracket** (measured 2026-12-21,
  design probes). Bracket N covers `min + (N - 1) * bucket` up to `min + N * bucket`, the zone's
  values below. Mythic+ passes `bracket` too (the section above); on a raid board it is an
  item-level bracket.
- **`Zone.brackets` reads `{min, max, bucket, type}`** (measured 2026-12-21, design probes). Zone 53
  read `272`, `344`, `3` and `"Item Level"`: 24 brackets of 3 item levels. **`Zone.partitions`
  names exactly one default.** `queries.py` reads both through `ENCOUNTER_ZONE_QUERY`.
- **A board answers 20 pages at most** (measured 2026-12-21, design probes). Page 21 answers
  `{"error": "The maximum page value supported by the API is 20."}` inside the rankings JSON, not as a
  GraphQL error. A bracket's board is therefore its 1000 fastest guilds.
- **A row's keys** (measured 2026-12-21, design probes): `bracketData`, `damageTaken`, `deaths`,
  `duration`, `guild{faction,id,name}`, `healers`, `melee`, `ranged`, `report{code,fightID,startTime}`,
  `server{id,name,region}`, `startTime`, `tanks`. A Mythic row carries no `size`, as the 2026-09-18
  note above records for difficulty 5.
- **The speed board holds one row per guild in a bracket** (measured 2026-12-21, live draw): bracket
  22's 1000 rows named 1000 distinct guild ids.
- **`bracketData` is the raid's mean item level on the kill** (measured 2026-12-21, live draw). It
  equalled the mean of the kill's own players on 50 of 50 kills, with a difference of 0.00 at both
  ends.
- **A row's `startTime` is the kill's own start**, epoch milliseconds (measured 2026-12-21, live
  draw). It equalled the report's `startTime` plus the fight's `startTime` on 50 of 50 kills, and the
  report's start on none. **A row's `duration` is the fight's own**, equal on 50 of 50.
- **A guild can hold a row in more than one bracket, and its older kill can sit in the one
  below** (measured 2026-12-21, `docs/plans/2026-12-21-lab-references-later-kills-design.md`
  §3.1, below the live draw's bracket 22). Bracket 21 answered 15 pages, 725 rows, none
  unusable, and named 420 of bracket 22's guilds; 8 of the draw's 50 chosen kills had their
  guild's older kill there. Bracket 20 answered 2 pages, 82 rows, none unusable, and named 63
  of bracket 22's guilds, holding an older kill for 2 of the chosen: at most 2 more than
  bracket 21, which was not read again with it. Reading them cost 16.15 and 3.02 points.
- **Cost** (measured 2026-12-21, live draw): **1.01 points a board page**, 20 pages for 20.20, and
  **47.39 points a reference kill** fetched on the lean profile, an average over 50 kills, before the
  profile asked for the two streams of buffs and of debuffs on enemies ("The buff stream and the
  enemy-debuff stream on a 20-player pull" has the cost since). The
  end-to-end test, provisioning one Mythic wipe and drawing one kill, cost 87.24 cold. The draw's
  breakdown is under "Every query reports its own cost".

## A character's raid kills are all in `encounterRankings`

Verified 2026-12-29 by live query, for 6 points with the schema's own answer, on one character at two bosses: two kills
on Mythic, four and seven on Heroic, each as many as the block's `totalKills`.

- **`ranks` lists every kill**, as it lists every run of a dungeon (`mythic-plus.md`), and `report` has the same shape.
- **`difficulty` and `partition` must be passed.** The schema says that without them the highest difficulty and the
  latest partition are used; `partition: -1` asks for all of them. `size`, left out, takes "the first valid raid size":
  whether that leaves out some Heroic kills was not checked.
- **`bracketData` is an item level here**, 303 to 335 seen, where a dungeon's is its keystone level. A rank's
  `duration` is the kill's length in milliseconds and its `startTime` the kill's own start.
- **One kill, one rank, whoever logged it.** The report named can be another logger's: a Mythic kill of ours came back
  under a report we do not hold, starting 0.4 s after our own log's and 0.1 s shorter.
- One point for each aliased `encounterRankings`.

## Every zone and its bosses come from `worldData.zones`

Verified 2026-12-29 by live query, through `ZONES_QUERY`: `zones { id name expansion { id name } difficulties { id name }
encounters { id name } }`.

- **It lists 44 zones, ids up to 55, and leaves out those not open yet.** `zone(id: 60)` answered "The Worldcore (PTR)",
  and `encounter(id: 3540) { zone { id name } }` zone 59, "The Worldcore"; neither is in the list. An unlisted zone is
  asked for by its id, with `ZONE_QUERY`.
- **A test server's zone has encounter ids of its own**: zone 60 lists 53540 to 53547 where zone 59 lists
  3540 to 3547, the same bosses.
- **A boss's name is not settled before its zone opens.** Zone 59 names encounter 3540 "Azerite Elemental", where
  `encounter(id: 3540)` and zone 60 say "Azhemoth", the same day. Its id is what to keep.
- **The difficulties tell a raid from the rest, and Mythic is not one of every raid.** 26 zones list 1, 3, 4 and 5, one of
  them 2 as well; two raids list no 5 (Throne of Thunder, Blackrock Depths); 15 list 10 alone, a season's dungeons;
  "Delves" lists 108 and 109, whose names are empty.
- **A zone can hold several raids under a name that spells none**: zone 46 is "VS / DR / MQD".
- **Cost: 2.65 points for the list, 1.00 for one zone** asked for with one encounter beside it.
- `zones(expansion_id: Int)` filters by expansion, as a published copy of the schema reads (`math280h/go-wcl`,
  `schema/schema.graphql`); not sent live.

## A zone's public reports are listed with their pulls of one boss

Verified 2026-12-29 by live query, on zone 60, "The Worldcore (PTR)", and its first boss, encounter 53540. The lab's
request is `zone_reports_query`, sent by `wowperf lab reports`; its own first run is still to come.

- **`reportData.reports(zoneID:, limit:, page:)` answers with no guild and no user named.** Its rows are the zone's
  public reports. We ask each row for `code` and `startTime` alone, and never for its guild, owner or players.
- **The list states neither a total nor a last page**: both are -1. Only `has_more_pages` says whether to go on, and
  `current_page` which page answered.
- **The rows are not in the order of their dates.** The newest reports are found by reading on, not by reading first.
- **`fights(encounterID:)` can be asked inside each row**, and a report without the boss then holds no pull.
  `Report.fights` takes `difficulty`, `encounterID`, `fightIDs`, `killType` and `translate`, read from the schema;
  `difficulty` beside `encounterID` is not sent live yet.
- **Cost: a point a report with its pulls, a tenth of a point a page without them.** 20 reports with their pulls of the
  boss cost 20 points; the same page without `fights` cost 0.1. 13 of the 20 held the boss, 18 pulls in all.
- **A night can be logged twice.** Two of the 20 held the same three pulls under two codes: as long to 50 ms, and each
  starting 9.7 s later by one logger's clock than by the other's.
  `same_night` (`lab/reports.py`) lists such a night once.
- **So can one kill on the rankings.** 8 pairs of the cached rankings (read 2026-12-31) start 0.15 to 35 s apart and last
  4 to 117 ms apart.
- **A test zone has no kill board.** `worldData.encounter(id: 53540).fightRankings` answered
  `{"error": "Invalid raid zone specified."}`, so `lab references` cannot reach its bosses.
- **`ReportFight` has `boundingBox` (`minX`, `maxX`, `minY`, `maxY`), `maps` and `gameZone`.** Read from the schema and
  not queried: the places of a pull's players and enemies say more than their bounding box.

## A difficulty's name lives on its zone, not on the fight or the encounter

Introspected 2026-09-15, looking for something `raid_frame.py`'s header could print instead of
`Encounter.difficulty`'s bare int. **Neither `ReportFight` nor `worldData.encounter` carries a
difficulty name.** `ReportFight`'s full field list (introspected the same day) returned 43 names
including `difficulty`. The following twenty-four are transcribed verbatim from that response,
not recalled — `averageItemLevel`, `bossPercentage`, `completeRaid`, `countReached`,
`countRequired`, `dungeonPulls`, `encounterID`, `endTime`, `fightPercentage`, `friendlyPlayers`,
`gameZone`, `hardModeLevel`, `id`, `keystoneAffixes`, `keystoneBonus`, `keystoneLevel`,
`keystoneTime`, `kill`, `layer`, `name`, `npcCountMap`, `rating`, `size`, `startTime` — the other
nineteen are not reproduced here, and none of the forty-three fields names a difficulty.
`worldData.encounter(id:)`'s type carries exactly `id, name, characterRankings, fightRankings,
zone, journalID`; no name there either.

**A name exists one hop further out, on the zone.** `worldData.zone` (and `encounter(id:).zone`)
carries `id, name, brackets, difficulties, encounters, expansion, frozen, partitions`, and
`Zone.difficulties` returns `[Difficulty]` with fields exactly `id, name, sizes`. Queried live
against `worldData.encounter(id: 3470) { zone { id name difficulties { id name sizes } } }` —
encounter 3470 is the same one this file already names "Heroic" below, from
the canonical raid report fight 2, requested with `difficulty: 4` — the zone (id 53, "The Venomous
Abyss") named its own four difficulties: id 5 "Mythic" (sizes `[20]`), id 4 "Heroic" (no size
listed), id 3 "Normal" (no size listed), id 1 "LFR" (no size listed). `difficulty: 4` naming
"Heroic" here is consistent with this file's own 2026-09-14 note below, which already described
encounter 3470 as Heroic — prior descriptive knowledge, recorded without the query that produced
it, not a second independent measurement.

**This is a real, live-verified source, and it is still not what this project reads for a raid
header.** Getting from an `Encounter` to its zone's difficulty names needs a second `worldData`
query beyond the one that already fetches the fight, threaded through the adapter and passed in
— `build_raid_header(encounter: Encounter) -> RaidHeader` in `raid_frame.py` takes a bare
`Encounter` and performs no query of its own, being domain code. Wiring that second query through
is future work, not this task's. Until then, `raid_frame.py` hand-keeps the same three names
this query returned for ids 3, 4 and 5, dated 2026-09-15 against it, and prints the bare number
for any id it does not carry.

## A report carries its own players' ranks, and their amounts

Measured 2026-09-14 against the canonical raid report fight 2 (encounter 3470, Heroic, 20
players), by schema introspection and by running the queries. The whole probe -- three
introspections and three queries -- cost 12.2 points of 3600 on a cold cache.

**`Report.rankings` takes six arguments**: `compare: RankingCompareType`, `difficulty: Int`,
`encounterID: Int`, `fightIDs: [Int]`, `playerMetric: ReportRankingMetricType`,
`timeframe: RankingTimeframeType`. **There is no `partition` argument** -- partition comes back
on the row and is never sent.

**`ReportRankingMetricType`**, the enum `playerMetric` accepts, holds `bosscdps`, `bossdps`,
`bossndps`, `bossrdps`, `default`, `dps`, `hps`, `krsi`, `playerscore`, `playerspeed`, `cdps`,
`ndps`, `rdps`, `tankhps` and `wdps`. **`CharacterRankingMetricType`** holds all of those plus
sixteen `healercombined*` and `tankcombined*` variants.

This **amends, rather than contradicts, the 2026-09-03 line under "Corrections to widespread
errors"** in `SKILL.md`, which reads "WoW has `dps`, `wdps`, `playerscore`, `hps`, `tankhps`, and
`playerspeed`". That list was taken before this project sent a raid query and is incomplete:
`bossdps` is a real World of Warcraft metric and returns 100 fully populated rows. What that
correction got right and this does not disturb is that `rdps`, `ndps` and `cdps` describe
themselves in the schema as unique to FFXIV, and `rdps` fails at the server.

**The payload is a `JSON` scalar whose top level is exactly one key, `data`**, holding a list of
rows -- one row per requested fight. A row's keys, all seventeen: `bracket`, `bracketData`,
`damageTakenExcludingTanks`, `deaths`, `difficulty`, `duration`, `encounter`, `execution`,
`fightID`, `guild`, `kill`, `partition`, `reportsBlacklistForCharacters`, `roles`, `size`,
`speed`, `zone`.

**`roles` has exactly three keys** -- `tanks`, `healers`, `dps` -- each an object holding
`characters`, a list. A character entry's keys, all thirteen: `amount`, `best`, `bracket`,
`bracketData`, `bracketPercent`, `class`, `id`, `name`, `rank`, `rankPercent`, `server`, `spec`,
`totalParses`.

**The entry carries the player's own throughput as `amount`, and the two metrics differ.** One
tank read 59991.462335693 under `playerMetric: dps` and 44818.47826087 under
`playerMetric: bossdps` -- a ratio of 0.747. `rankPercent` moved 80 to 87 and `bracketPercent`
73 to 81 for the same player. So one query returns every player's own figure and their
percentile together, for 2.00 points, whatever the roster's size.

**`rank` and `best` are strings, not integers.** They read `"~5764"` and `"~3746"` -- with a
leading tilde, which `int()` rejects. `rankPercent`, `bracketPercent` and `totalParses` are
integers.

**A wipe returns an empty list.** Recorded 2026-09-14 in
`docs/plans/2026-09-13-raid-analysis-design.md` section 14 item 7: a kill returned one row and
the wipe returned none, with no field distinguishing the cases. Code tests for emptiness.

**`id` on a character entry is a Warcraft Logs character id, not a report actor id.** One read
seven digits on a report whose actor ids are small integers. Joining a rankings entry to a
`ReportFight` roster is done on the name, never on the id.

## A raid `characterRankings` row is not a Mythic+ one

Measured 2026-09-14 against encounter 3470 at `difficulty: 4, partition: 1`, one specialisation,
under both `dps` and `bossdps`. 100 rows each, **0.0 points each**.

A row's keys, all thirteen: `amount`, `bracketData`, `class`, `duration`, `faction`, `guild`,
`hardModeLevel`, `name`, `report`, `server`, `size`, `spec`, `startTime`.

**`score`, `medal` and `affixes` are absent**, and `build_parse_rows` in
`src/wowperf/adapters/wcl/rankings.py` reads all three. It also writes `row["bracketData"]` into
a field named `keystone_level`; on a raid board `bracketData` read **319 to 325**, which is not a
keystone level. **What it does mean is not verified**, and nothing in this project reads it on
this axis rather than guessing.

**`amount` is a rate, not a total.** The first four `dps` rows read 247358.16, 240273.40,
237153.76 and 236147.44 against durations of 407086, 375044, 276534 and 321355 ms: the board
descends by `amount` while `amount x duration` swings from 65.6M to 100.7M, so the ordering is by
a per-second figure. `Report.rankings`' own `amount` is the same unit. Neither side of a
throughput comparison needs dividing by a duration, and dividing one of them would be the
count-against-rate mistake that reached a user-visible sentence on 2026-09-14.

**The two metrics' boards hold different reports.** The `bossdps` board's first four durations
were 173050, 212911, 231133 and 263277 ms against the `dps` board's 407086, 375044, 276534 and
321355 -- different rows, not a reordering. Drawing reference reports from both boards doubles
the fetch.

**Raid size varies widely on a parse board.** The `dps` board's first four rows read `size` 29,
30, 29, 30 and the `bossdps` board's 29, 24, 23, 25, against an analysed raid of 20.

**`duration` on a raid board matches the fight's own wall-clock length, for every reference
checked so far.** Measured 2026-09-15 against the same `dps` board above (encounter 3470,
difficulty 4, partition 1, Evoker/Devastation): for its first five rows, each row's own
`duration` was checked against `endTime - startTime` read from `FIGHTS_QUERY` for the report and
fight that same row names. All five agreed to the millisecond -- durations 407086, 375044,
276534, 321355 and 212911 ms, the same four leading rows the paragraph above already quotes plus
a fifth, every one with a signed difference of exactly 0 ms. The whole check -- one
`RaidCharacterRankings` board plus five `Fights` calls -- cost 13.05 points of 3600,
`RaidCharacterRankings` itself billing 2.01 this time against the 0.0 recorded above for the same
board: not reconciled, and not this measurement's question.

**This says nothing about the Mythic+ board, which does not behave this way.** A cache
measurement over 113 Mythic+ `characterRankings` references found `duration` equal to
`endTime - startTime` zero times, differing from -11s to +96s in a pattern shaped like a
keystone timer -- consistent with a Mythic+ board's `duration` counting the keystone timer rather
than the fight's wall clock, though nothing here traces the mechanism. The two boards are not
shown to measure the same quantity; they are shown, on the readings taken so far, to disagree in
one case and agree in the other.

**What this does not show:** five references, one boss, one difficulty, one partition, one
specialisation, one metric (`dps` -- the `bossdps` board above draws a different set of reports
and rows, and was not checked). Whether `duration` still matches the fight's own length on a
different encounter, a different difficulty, or under `bossdps` is unmeasured, and so is every
raid board beyond this one specialisation on this one day.

**This board omits `size` at difficulty 5 too, and offers nothing to derive one from. Measured
2026-09-18** against encounter 3470 at `difficulty: 5, partition: 1`, one specialisation, `dps`,
100 rows: none carried `size`, and none carried the role counts `fightRankings` falls back on --
so unlike the execution board, no substitute exists in the response. Three distinct key sets
appeared across the 100 rows: 87 as listed above minus `size`, 12 of those without `guild`, and
one without `guild` or `server` but carrying `hidden`. **`guild` and `server` are therefore
optional on this board**, which the thirteen-key list above does not say.

`RaidParseRow` no longer carries a size at all. Nothing read one -- the parse boards are
deliberately not filtered by raid size, for the reason the paragraph above gives -- and
`build_raid_parse_rows` read `row["size"]` bare, which crashed `wowperf raid` on every Mythic
boss fight one board further along than `build_reference_kill_rows` did.

## A boss's actor name can differ from its fight's, and a council has no boss named for it

Measured 2026-10-01 against the council report: `REFERENCE_FIGHT_QUERY` on our own
fights, and `BOSS_DAMAGE_GRAPH_QUERY` on the council fights.

**Fight-level `enemyNPCs { id gameID }` is read on our own report's fights too**, not only on a
reference's. `FIGHTS_QUERY` now carries it, so an `Encounter` holds the actors this fight fielded.

**A boss-flagged actor's name can differ from the fight's.** Fights 20, 29 and 38, named
"Vashnik the Malignant", each list one boss-flagged enemy, named "Vashnik" (id 203, gameID
259181). The exact-name rule above found no boss on every such pull.

**A single-boss fight can list boss-flagged adds.** Fight 3 ("Nek'zali the Soulcoiler") lists
three boss-flagged enemies: the boss, "Drowned Echo" and "Echo of Jawae".

**A council lists its bosses and no boss-flagged actor named after the fight.** Fights 8 and 15
("Entombed Sentinels") list "Blood of Ula'tek" (gameID 258558) and "Breath of Ula'tek" (258557).
Their two boss-scoped graphs came back on one grid: interval 952.2875 ms on fight 8 and
1657.2875 ms on fight 15, lead 0, 241 buckets each.

**Cost:** the probe spent 17 points: six `ReferenceFight` lookups at 2 points each, and four
graphs.

## Phases are named by the API, so no phase table needs writing

Introspected 2026-09-16, looking for whatever a progression report could say about how far an
attempt got. **`ReportFight` carries 43 fields and six of them are about how an attempt ended**:
`bossPercentage`, `fightPercentage`, `lastPhase`, `lastPhaseAsAbsoluteIndex`,
`lastPhaseIsIntermission` and `phaseTransitions`. The full 43 were read in one introspection; the
twenty-four transcribed under "A difficulty's name lives on its zone" remain accurate and this
section adds the phase half rather than restating them.

The phase vocabulary is three types, each read verbatim from the introspection response:

- `Report.phases` returns `[EncounterPhases]`.
- `EncounterPhases` carries exactly `encounterID`, `separatesWipes`, `phases`.
- `PhaseMetadata` carries exactly `id`, `name`, `isIntermission`.
- `PhaseTransition` carries exactly `id`, `startTime`.

**So a phase's human-readable name comes from the API.** `docs/plans/2026-09-13-raid-analysis-design.md`
§3.3 forbids encoding a phase table, and nothing needs encoding: the names are fetched. Measured
against the canonical raid report the same day, `Report.phases` returned six entries, one naming four phases
including an intermission flagged by `isIntermission`.

**`separatesWipes` varies by encounter and is the API's own opinion.** Of the three entries
inspected, two read `true` and one read `false`. Read it as Warcraft Logs stating whether phase is
a meaningful way to group that encounter's attempts, and gate any phase claim on it.

**`phaseTransitions` is not a ladder.** One encounter's transitions ran `1, 2, 1, 2, 1` and
another ran `1, 2, 1, 3, 1`, both within a single attempt. On such an encounter neither the last
phase nor the highest phase reached means progress. Two other encounters reported `lastPhase: 0`
with no transitions at all, which is a boss with no phases rather than an error.

**`wipeCalledTime` exists and was `null` on all nineteen fights of that report.** Present in the
schema, absent from the data. Do not build on it without measuring it somewhere it is populated;
`SKILL.md`'s opening warning exists because of exactly this shape of field.

## A report still being logged

**A report's `endTime` moves as the report grows, and a report can grow days after it seemed over.**
Read 2026-12-30 in 66 stored `Fights` answers of 51 reports, by comparing `endTime` with the moment
each answer was written. One report had grown between two readings: the first, 39.4 hours after its
`endTime`, held 96 fights; nine days later it held 132, its `endTime` three days further on, after a
pause of 47 hours between two fights. `endTime` is in epoch milliseconds, as `startTime` is, while a
fight's own times count from the report's start. It is at or after the last fight's end in each of the 51, by up to 33
minutes where trash was logged after it. The longest pause between two fights of one report was 69.2
hours. The core reads this in `growing_report.py`. Not seen: what `endTime` says while a log already
on disk is being uploaded in one go, which would be a past moment from the start.

`ReportFight.inProgress` is a nullable Boolean. The schema committed in `math280h/go-wcl`
(`schema/schema.graphql`, read 2026-12-25) describes it: when false, the whole fight has been
uploaded. Read live on 2026-12-25 on the canonical raid report, long over, by a query of its own:
false on each of its fights, and never null. The end-to-end test asks again
(`tests/e2e/test_lab_follow_e2e.py`).

Not seen yet, for want of a report read while it was being logged: whether a pull under way is listed
at all, whether its `endTime` can still move once `inProgress` is false, and how long after the pull
the list shows it. `wowperf lab follow` relies on none of the three: it leaves alone a pull said to be
in progress, and reads again one whose end has moved since it was read (`lab/follow.py`,
`pulls_to_read`). Whoever follows a live night first records here what it showed.

## `lastPhase` is a phase id; `lastPhaseAsAbsoluteIndex` is not

Measured 2026-09-16 across all 8 encounters of the canonical raid report, reading one fight per
encounter against that encounter's `Report.phases` entry. Costs nothing: `FIGHTS_QUERY` already
selects every field involved.

| Encounter | `separatesWipes` | `Report.phases` ids | `lastPhase` | `lastPhaseAsAbsoluteIndex` | that fight's transition ids |
| --- | --- | --- | --- | --- | --- |
| 3470 | `true` | 1, 2, 3 | 2 | 2 | 1, 2, 3 |
| 3445 | `false` | 1, 2 | 1 | 2 | 1, 2, 1 |
| 3455 | *no entry* | — | 0 | 0 | — |
| 3497 | `false` | 1, 2, 3, 4 | 1 | 4 | 1, 2, 1, 3, 1 |
| 3420 | `false` | 1, 2 | 1 | 0 | 1 |
| 3421 | *no entry* | — | 0 | 0 | — |
| 3429 | `true` | 1, 2, 3, 4 | 1 | 0 | 1 |
| 3492 | `true` | 1, 2, 3, 4 | 2 | 1 | 1, 2 |

**`lastPhase` is a `PhaseMetadata.id`.** On all 8 it is either a value in that encounter's own
phase id list, or `0` where the encounter has no phases at all. **So a phase name can be looked up
by matching `lastPhase` against `Report.phases[].phases[].id`**, and a `lastPhase` of 0 means a
boss with no phases rather than a missing reading.

**`lastPhaseAsAbsoluteIndex` is not a phase id, and reading it as one is wrong on 5 of these 8.**
On all 8 it equals the zero-based index of the *last transition in that attempt's own
`phaseTransitions` list* — 3497's five transitions end at index 4 while its last phase is 1, and
3420's single transition sits at index 0 while its last phase is 1. It counts transitions, not
phases.

**One encounter does not fit the obvious shortcut.** `lastPhase` equals the id of the last
transition on 7 of the 8, but encounter 3470 reports `lastPhase: 2` against transitions ending in
3. Unexplained, and recorded rather than guessed at: **read `lastPhase`, never
`phaseTransitions[-1].id`.**

## No boss health curve is on offer, and `separatesWipes` is not a phase gate

Measured 2026-09-18 against the Nek'zali report fight 13, a Mythic Nek'zali kill, by schema
introspection and by running each query. The whole probe spent under 5 points.

**The four enums, read verbatim from introspection.** `GraphDataType` and `TableDataType` carry
the same fourteen values: `Summary`, `Buffs`, `Casts`, `DamageDone`, `DamageTaken`, `Deaths`,
`Debuffs`, `Dispels`, `Healing`, `Interrupts`, `Resources`, `Summons`, `Survivability`, `Threat`.
They differ from `EventDataType`, recorded in `damage.md` and `events.md`, in both directions: graphs and tables add
`Summary` and `Survivability`, and lack `All` and `CombatantInfo`. `HostilityType` is exactly
`Friendlies` and `Enemies`.

**`graph(dataType: Resources, hostilityType: Enemies)` returns zero series.** One call, one fight,
`series: []` inside the usual `startTime`/`endTime` envelope. Cost 1.00 point. **So there is no
enemy health curve to read**, and a boss's health over time cannot be fetched the way a player's
resources can.

**`graph(dataType: Summary, hostilityType: Enemies)` returns three series of 42 points each** --
`Damage Done`, `Damage Taken`, `Healing Done` -- and priced at **0.00 points**. Whether those
points are per-bucket rates or running totals was not established, so nothing should read them as
a depletion curve without settling that first.

**The endpoint remains the reliable reading.** `ReportFight.fightPercentage` states the boss
health a fight ended on, is already selected by `FIGHTS_QUERY`, and costs nothing.

**`events(..., includeResources: true)` surfaced no boss-sized pool.** On a
`DamageTaken`/`Friendlies` stream, 313 of 401 events carried `hitPoints` and `maxHitPoints` across
9 distinct source ids, every maximum between 812560 and 927660 -- pools far too small for a Mythic
raid boss. Which actors those are was not identified, and is recorded as a raw reading rather than
guessed at. The 2026-09-06 note in `events.md` reached the same conclusion from a smaller window.

**`separatesWipes` is false on encounters that plainly have phases.** Read off the cache the same
day across 8 encounters carrying a `Report.phases` entry: 5 true, 3 false, and **all 8 carry 2 to
4 named phases**. Encounter 3445 reads false while naming `Stage One: Entombed Sentinels` and
`Intermission: Vitriolic Stasis`. Encounters 3497, 12813 and 12859 name bosses rather than stages,
which is what a council encounter's phases are.

So the flag answers "is phase a meaningful way to group this encounter's **attempts**", which is a
progression question. **It does not answer whether a single attempt can be sliced by phase**, and
gating an in-fight phase label on it would silently drop 3 encounters in 8 that have named phases
and transitions. Gate attempt-grouping on `separatesWipes`; gate an in-fight phase label on the
encounter having phases at all.
