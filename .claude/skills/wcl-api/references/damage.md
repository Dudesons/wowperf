# Damage done and taken

Part of the `wcl-api` skill, whose `SKILL.md` holds the rules: every claim here carries its date.

## The damage graph is pre-aggregated, and its points are a rate

Verified 2026-09-12 against the damage-graph report fight 3, by schema introspection and by
running the queries. `Report` carries **`graph`** beside `events` and `table`: it takes the same
arguments as `table` plus `viewBy`, and returns `JSON`.

```
graph(dataType: DamageDone, hostilityType: Friendlies, fightIDs: [Int],
      startTime: Float, endTime: Float)
```

returns `{data: {series: [...], startTime, endTime}}`, where each series carries `name`, `id` (the
actor id), `guid`, `type` (the class), `pointStart`, `pointInterval`, `total`, and `data` — a plain
list of numbers whose times are implied by `pointStart + i * pointInterval`. **One call, no
pagination.** On this fight it returned six series for five players: one each, plus one whose `id`
is the string `"Total"` and whose `guid` and `total` are null.

- **The numbers in `data` are damage per second, not damage in the bucket.** Verified on all five
  series independently: `sum(points) * pointInterval/1000` reproduces that series' own `total` to
  within 0.3% to 0.7%. Reading them as amounts understates every bucket by `pointInterval` in
  seconds, which was 6.4 here. The residual's cause is not established -- see the reconciliation
  note below, which corrects an earlier claim recorded here.
- **The interval is the API's choice and there is no argument to set it.** 241 points across the
  window on this fight, so it appears to target about 240 buckets.
- **The five player series sum to the `Total` series** — largest gap at any bucket, 0.2.
- **`graph` folds a pet's damage into its owner.** The Death Knight's series total of 213,303,506
  equals that actor's `table(dataType: DamageDone)` entry total **with** its three pets, and not
  the 173,621,604 without them. 39,681,902 of that player's damage — 18.6% — came from pets. Four
  of the five players owned pets; only the Paladin owned none.
- **`table(dataType: DamageDone, hostilityType: Friendlies, fightIDs: [Int])`** returns
  `{data: {entries: [...]}}`, one entry per player, carrying `abilities`, `activeTime`,
  `activeTimeReduced`, `damageAbilities`, `gear`, `guid`, `icon`, `id`, `itemLevel`, `name`,
  `pets`, `talents`, `targets`, `total`, `totalReduced` and `type`. Each `pets` element carries its
  own `total`, and the entry's `total` already includes them.
- **`petOwner` on `masterData.actors` returns the owning actor's id**, and is absent on an actor
  that is not a pet. 39 of this report's 221 actors carried one.
- **`events(dataType: DamageDone)` is the wrong endpoint for a time series.** `queries.py` asks for
  `limit: 10000` and gets it: measured offline across 31 cached event pages, exactly one came back
  at 10000 rows carrying a `nextPageTimestamp` and every other came back short with none. This
  fight logs 8804 damage-taken events and 8423 friendly casts in one page each, so the damage
  **done** stream is a multiple of that and paginates. `graph` replaces those pages with one call.

The whole probe — one introspection and six queries — was taken inside one quota window that read
`pointsSpentThisHour: 8.44` at the end, so it cost at most that, of 3600.

**`DamageDoneGraph` costs 1.00 point**, measured 2026-09-12 on the first run that issued it from
`repository.py`: an otherwise warm-cache `--all-players` analysis of the same report and fight
spent 2.00 in total, composed as the command printed it — `DamageDoneGraph` 1 call for 1.00, and
`RateLimit` 2 calls for 1.00 with its last read unpriced. So one call at the same price as most of
this API's queries serves a whole roster, however many players are analysed.

**The rebuilt amounts reconcile with the API's own `total` to within 0.66%**, measured the same
day across all five series of that fight: −0.26%, −0.26%, −0.34%, −0.35% and −0.66%, every one of
them short rather than over.

**The cause of that shortfall is not established, and the explanation recorded here until
2026-09-12 was wrong.** It said the residual was the last bucket overhanging the fight: 241 buckets
of 6411.679 ms span 1545.2 s of a 1538.8 s window, 0.4% more than the window holds. That mechanism
predicts the wrong sign. Summing `rate x interval` over a stream that spans *more* time than the
window can only come out equal, if the extra bucket is empty, or **long** if it is not — never
short, and all five readings are short. Per-bucket rounding cannot account for it either: 0.26% of
a series totalling in the hundreds of millions is hundreds of thousands of damage, and rounding to
the nearest whole number over 241 buckets is bounded by a few hundred.

So the figures above stand as measurements and the mechanism does not. Re-measuring costs one
`DamageDoneGraph` call. What the reading is still good for is the diagnostic it was taken for: a
gap near a factor of 6.4 means the rate conversion was dropped somewhere after ingest, and a gap
under a percent means it was not.

**That reading was taken by summing the rendered page's bar hovers, and since 2026-09-12 it can no
longer be reproduced that way.** The figures above are about what `ingest.py` rebuilds, which is
unchanged and still every bucket the response carried. The player timeline now draws only the
buckets starting inside its own axis — first pull to last — and `graph` covers the whole fight, so
the page omits the bucket or two before the first pull, which on that report held over a million
damage for one player. Sum the ingested series to check this claim, never the hovers: the hovers
are now short by whatever fell outside the drawn window, and reading a shortfall there as a broken
conversion is the false alarm this note exists to prevent.

## A damage-taken table's row counts landings, not just hits

Measured 2026-09-14 against `table(dataType: DamageTaken, viewBy: Ability)` for a real raid kill.
Each entry carries `hitCount`, `tickCount`, `missCount`, `tickMissCount` and `sources` — these are
response keys inside the table's opaque JSON, the same class of field as the aura table's
`totalUptime`/`totalUses`/`bands` (`auras.md`), so they are documented here rather than as rows of the
machine-checked table: nothing in `queries.py` selects them by name, because `table(...)` returns
a `JSON` scalar with no sub-selection to check against.

Landings are `hitCount + tickCount`: summed together with `missCount` and `tickMissCount` over
the kill's 26 rows, all four totalled 11,456 — the event count for the same fight, exactly,
difference zero. `missCount` and `tickMissCount` count attempts that did not land and must never
be added to the other two. `mechanics.AbilityTakenRow.landings` reads exactly
`hit_count + tick_count`.

## `hostilityType` does not exclude friendly sources

Measured 2026-09-14 against `table(dataType: DamageTaken, viewBy: Ability)` for a real raid kill.

`HostilityType` has two values, `Friendlies` and `Enemies`. Omitting `hostilityType` and passing
`Friendlies` explicitly return byte-identical JSON — `Friendlies` is this table's default.
`Enemies` is not a filtered view of the same table: it returns the other side of the fight, 223
rows against this table's 26.

The argument selects whose damage-taken is tabulated, not which sources may appear in it.
**Friendly-sourced rows survive**: 8 of this kill's 26 rows were sourced entirely by players —
1.97% of the fight's damage-taken, Blessing of Sacrifice among them. Each entry's `sources` is a
list of `{name, type}`, one per source, and a row's `sources[].type` reads `"Boss"`, `"NPC"` or
`"Pet"` for a hostile source and a class name for a player; every row measured had homogeneous
sources. It is `sources[].type` — not `hostilityType` — that separates a mechanic from a
self-inflicted or ally-sourced hit, and `AbilityTakenRow.source_types` carries it for the domain
to judge, in `src/wowperf/domain/comparison/mechanics.py`.

## A damage-taken table's damage is mitigated

Measured 2026-09-14, same table and kill. Each entry's `total` equals the event stream's health
damage plus absorbs, and `totalReduced` equals health damage alone — both are **mitigated**
figures. The unmitigated figure that a per-player damage ranking is built on is not exposed by
this table and is not reconstructible from what is: the gap between the two reached 4.61x on one
fight. `AbilityTakenRow` stores neither `total` nor `totalReduced` for this reason — see its
docstring in `src/wowperf/domain/comparison/mechanics.py`.

## A damage-done table split by target names the boss itself

Measured 2026-09-14, same report and fight. `table(dataType: DamageDone, fightIDs: [N],
viewBy: Target)` returned three entries whose `type` read `'NPC'`, `'Boss'` and `'NPC'`, with
`total` 144629000, 498963668 and 111365043. Entry keys: `abilities`, `activeTime`,
`activeTimeReduced`, `damageAbilities`, `given`, `guid`, `icon`, `id`, `name`, `sources`,
`taken`, `total`, `totalRDPSGiven`, `totalRDPSTaken`, `totalReduced`, `type`.

So separating a boss from its adds needs no per-encounter rule and no boss table: the row's own
`type` does it. This call was unscoped; the `sourceID`-scoped version was measured at 0.94 points
on 2026-09-13, and 1.03 over 107 calls on 2026-09-15.

**No table measured has carried more than one `Boss` row.** Measured 2026-09-15 over the five
`sourceID`-scoped tables a live parse sample fetched for the canonical raid report fight 2 —
our own subject's and four references' — each of which returned three entries with exactly one
`type: 'Boss'` among them. The boss row's position varies (first, second and third all
occurred), so nothing may assume an index. `comparison/targets._boss_share` reads the first
`Boss` row and folds any others into "everything else"; on seven tables across two encounters
there has never been another, so the behaviour is unobserved rather than known to be safe. A
two-boss encounter — a council fight — is the shape that would test it, and none has been read.

## A party's damage by ability comes from one table

Verified 2026-12-30 on report `6Kx1P9GbNXrcLdHa` fight 36, a party of five. `table(dataType: DamageDone, viewBy: Ability,
fightIDs: [Int])` answers `{data: {entries: [...]}}` with one row per ability (76 there), each with `guid`, `name`,
`total` and **`sources`**: who dealt it, by `name` and `type` (the class), with `total`, `totalReduced` and `icon`, and
**no actor id**.

- **`sources` stops at five**, as the lists of the tables by target do. A party is five, so nobody is missing; on a raid
  players would be.
- **A pet's damage is its owner's**, folded into the owner's own row.
- **The sources of a row sum to its `total`**, and each player's rows equal, to the point, the same table asked for with
  that player's `sourceID`, rows of zero damage aside.
- Each player's sum stands 0.1 to 0.5% above the total rebuilt from the damage graph.
- **It costs 2.17 points**, against 1 to 2 for each player asked for alone.

`DAMAGE_BY_ABILITY_QUERY` asks for it, for `wowperf keys` alone.

## A damage graph can be scoped to the boss, and the boss is found by `subType` and name

Introspected and measured 2026-09-27 against the canonical raid report.

**`graph` takes `targetID: Int`**, and its whole argument list is `table`'s, argument for
argument (28 arguments). `graph(dataType: DamageDone, hostilityType: Friendlies, fightIDs: [N],
startTime, endTime, targetID: <boss actor id>)` on fight 2, a 20-player Heroic kill with three add
types, returned the unscoped call's grid exactly -- same series count (21, `Total` included),
`pointStart`, `pointInterval` and point count -- with each series reduced to damage to that one
actor. Rebuilt totals: 493,479,037 scoped against 749,473,080 unscoped (34% lower, the adds).
`table(dataType: DamageDone, targetID: <boss>)` summed to 498,963,668, within 1.10% of the scoped
graph -- the per-series rate shortfall recorded above, over twenty players.

**The grid, over sixteen boss-only graphs on nine wipes and four kills:** `pointStart` equals the
fight's `startTime` on every one; `pointInterval` is about duration / 240, since every graph holds
about 241 points; the grid overhangs the fight's end by one bucket, twice by two. `Total` summed
equals the per-player series summed to 1e-8. A leaderboard row's `duration` equals the fight's
`endTime - startTime` to the millisecond. **Cost:** 1.00 point on the fight 2 probe, but 21.96 over
those sixteen calls, 1.37 each, so budget on the higher figure.

**Nothing on `enemyNPCs` marks the boss.** `ReportFightNPC` is `{ gameID id instanceCount
groupCount petOwner }`, and `encounterID` is not an NPC `gameID` (3492 against 257758 on Ula'tek).
`masterData.actors(type: "NPC")` carries `subType`, reading `Boss`, `NPC` or `Unknown` (17, 81
and 12 actors on this report). `subType: Boss` alone over-selects: on Ula'tek it also marks Gore
Rattle and Venomous Heart, adds with a boss frame, while a second actor named Ula'tek carries
`subType: NPC` and took no player damage. **`subType == "Boss"` and `name` equal to the fight's
`name` together picked exactly one actor on every single-boss fight read.** *(Superseded 2026-10-01 by the section below: on another report the exact
name found no boss where the actor's name is shorter than the fight's, and the lookup now reads
the fight's own `enemyNPCs`.)* The two council
encounters on this report (Entombed Sentinels, The Coiled Altar) each field two `Boss` actors,
neither named after the fight. A reference fight's boss is found by our boss's `gameID` in that
fight's `enemyNPCs`, 1.00 point each, and was found on all four references read.

## What the damage-done stream sums to, and where the tables fall short

Measured 2026-12-20 against the lab's canonical report fight 27, a 266.5 s Mythic wipe at Ula'tek,
for `docs/plans/2026-12-20-lab-across-nights-design.md` §5.5. Fetched: the whole
`events(dataType: DamageDone, hostilityType: Friendlies)` stream, 96775 rows over 10 pages; the
unscoped `table(dataType: DamageDone, hostilityType: Friendlies)`; the same table scoped by
`targetID` to each of the ten NPC actors the stream hit; `ACTORS_QUERY`; and `ENEMY_DEATHS_QUERY`.

- **Every row is `type: "damage"`.** Rows carrying each key, of 96775: `abilityGameID`, `amount`,
  `buffs`, `fight`, `hitType`, `isAoE`, `sourceID`, `targetID`, `timestamp` and `type` on all;
  `unmitigatedAmount` on 96212; `targetInstance` on 68422; `subtractsFromSupportedActor` and
  `supportID` on 42937; `tick` on 14697; `absorbed` on 12208; `mitigated` on 11057;
  `sourceInstance` on 7320; `supportInstance` on 6792; `sourceMarker` on 4225; `overkill` on 1026.
- **A target's damage, as the tables count it, is `amount` plus `absorbed` over the rows without
  `subtractsFromSupportedActor`.** It matched to the unit on nine of the ten `targetID`-scoped
  tables. Two of them show that `absorbed` counts: both Blightscale Spawn actors take most of their
  damage into shields, 75961342 absorbed against 6606225 in `amount` on one, and their tables equal
  the sum. Several of the nine carry `overkill` and match with it left inside `amount`, so the
  tables do not subtract it.
- **A `subtractsFromSupportedActor` row is a second attribution, not more damage.** All 42937 have
  one Augmentation Evoker as `sourceID`, and `supportID` names the actor supported: a player on
  33418 rows, a pet on 9519. They sum to 50861134 in `amount`. A target's total leaves them out. A
  player's entry in the unscoped table moves them instead: it adds each to the Evoker and takes it
  from the supported actor, a pet's folded into its owner by `petOwner`. Under that rule every
  player's entry matched to the unit but three, whose differences, -2228, -1884 and -2319, sum to
  6431: exactly the support rows whose target was a friendly player, which the table credits to
  the Evoker without taking from the player supported.
- **The tables leave out part of one add, and the stream does not.** Blightscale Rawling's
  `targetID`-scoped table summed 57350138 against 224664638 in the stream. The stream names 22
  instances, and each one killed took exactly 11154300. The table equals instances 16 to 23
  exactly and leaves out instances 1 to 15, the two Stage One waves. The unscoped table's player
  totals leave them out too, and its per-player `targets` lists sum to 870241714 against the
  entries' 1073840348. A check that the stream agrees with Warcraft Logs is therefore made on a
  target the tables count whole, such as the boss, and never on a player's whole total.
- **`ACTORS_QUERY` carries what the lab's `Fights` request does not.** The lab's raw `Fights`
  payload holds `id`, `name`, `server` and `subType` for each actor, and no `type`, `gameID` or
  `petOwner`. `ACTORS_QUERY` returned 403 actors: 239 players, 133 pets of which 90 carry
  `petOwner`, and 31 NPCs. All 47 pets that dealt damage in the pull carry `petOwner`. Three NPCs
  read `subType: "Boss"`: Ula'tek (257758), Gore Rattle (259555) and Venomous Heart (267460).
  **The environment is an actor too**: `id: -1`, `name: "Environment"`, `gameID: 0`, `type: "NPC"`,
  `subType: "NPC"` and `petOwner: null`, the one actor with an id below 1 in the report's
  `ACTORS_QUERY` response (measured 2026-12-20, re-read 2026-12-21 from the lab's raw store of the
  same report). So an actor typed NPC need not be a creature: a rule that reads every NPC as an
  enemy unit has to require a positive id and game id to leave it out.
- **Enemy deaths: 25 rows**, keyed `abilityGameID`, `fight`, `killerID`, `killingAbilityGameID`,
  `sourceID`, `targetID`, `targetInstance`, `timestamp` and `type`: 20 Blightscale Rawlings, 2
  Blightscale Wretches, 2 Doomscale Wardens and 1 Blightscale Viper.
- **Size on disk: 36801762 bytes** for the stream written as the lab's raw store writes a request,
  `json.dumps` of its operation, query and responses, against 10.36 MB for every other raw file of
  the same pull. Compressed by gzip at level 6: 1903860 bytes.
- **Cost: 14.41 points** for the stream, the unscoped table, the actors and the enemy deaths, read
  from the hour's spend before and after, and **11.28** for the ten scoped tables.

## Damage-taken events name their source, and some of it is friendly

Measured 2026-09-16 on one 20-player wipe (the canonical raid report fight 30), both pages of the
stream. **Every one of 2009 damage-taken rows carried `sourceID`**, and **357 of them (17.8%) had a friendly player as the
source, across 6 distinct abilities**.

A damage-taken event carries `timestamp`, `type`, `sourceID`, `targetID`, `abilityGameID`,
`fight`, `hitType`, `amount` and `isAoE` on every row, and `unmitigatedAmount`, `buffs`,
`mitigated`, `absorbed`, `tick`, `targetMarker`, `sourceInstance`, `sourceMarker` and `blocked` on
some.

**Corrected 2026-09-16.** This paragraph ended "`DamageTakenEvent` in
`src/wowperf/domain/events.py` keeps none of the source fields today", and that was already false
when it was written. `source_id: int | None` has been a field on `DamageTakenEvent`, populated by
`build_damage_taken` from `sourceID`, since `fd90170` on 2026-09-11. The source fields the ingest
really drops are `sourceInstance` and `sourceMarker`. The same claim reached
`docs/plans/2026-09-16-progression-analysis-design.md` §2.6 and is corrected there too. This is
the shape of defect `SKILL.md`'s opening warning exists for — a claim about our own code, written
without running it.

`EventDataType` offers exactly fourteen values, transcribed from the same introspection: `All`,
`Buffs`, `Casts`, `CombatantInfo`, `DamageDone`, `DamageTaken`, `Deaths`, `Debuffs`, `Dispels`,
`Healing`, `Interrupts`, `Resources`, `Summons`, `Threat`.

**The `Debuffs` stream carries player-to-player applications, and its composition is unmeasured.**
A *different* fight -- the one `events.md` measures death attribution on, not the one this
section's damage figures come from -- returned 610 events whose source and target were two
different friendly players,
split `applydebuff` 308, `removedebuff` 217, `refreshdebuff` 51, `applydebuffstack` 34. Several of
the most frequent ability ids resemble ordinary class debuffs rather than a passed raid mechanic,
so **this count is not yet evidence that a passed mechanic can be isolated**. Treat 610 as an
upper bound on the signal and nothing more until the composition is measured.

**Measured 2026-09-16. It is composed of ordinary class debuffs.** See "The
player-to-player debuff stream is class debuffs, measured" in `auras.md`.

## Friendly-sourced damage is 90% self-damage, and the rest is one encounter

Measured 2026-09-16 over the same 19 fights, **139,891 rows** of
`events(dataType: DamageTaken, hostilityType: Friendlies)`, fully paginated, counting only rows of
`type: "damage"`.

| Population | Rows | Share |
| --- | --- | --- |
| All damage rows | 139,891 | — |
| `sourceID` is a friendly player | 22,989 | 16.4% |
| …of which `sourceID == targetID` (self-damage) | 20,663 | **89.9% of the friendly-sourced** |
| …of which one player to a *different* player | 2,326 | **1.66% of all rows** |

**This corrects the reading in the section above.** That section reports "357 of them (17.8%) had
a friendly player as the source" for fight 30 and treats it as the evidence for a player-sourced
finding. At whole-fight scope fight 30 reads **15,798 damage rows, 2,371 friendly-sourced
(15.0%), and only 34 player-to-a-different-player** — the friendly-sourced figure is dominated by
self-damage, which the design that cites it excludes by its own rule. The 17.8% and 15.0% shares
agree; the conclusion drawn from the 17.8% does not survive splitting self-damage out. The 2009
row count was not reproduced either and is consistent with a per-player scope rather than a
whole-fight one.

**2,227 of the 2,326 (95.7%) come from the same two fights on the same one encounter** as the
debuff finding of `auras.md`, and every ability in them is an ordinary class damage ability from the class
that owns it — `Virulent Plague`, `Rend`, `Immolation Aura`, `Frozen Orb`, `Rupture`, `Moonfire`,
`Starfall`. The shape is a raid damaging a raid member the encounter turned hostile.

**Outside that encounter the whole report yields 99 hits across 17 fights.** The design's own
eight-attempt fixture night (encounter 3492) yields **34 hits of one ability across 7 qualifying
attempts**, and that ability is `Blessing of Sacrifice` (6940) — a Paladin cooldown that redirects
damage *away* from an ally. Its recorded source classes across the report are DeathKnight, Evoker,
Rogue and Warrior, so **the "source" of that damage is the protected player, not the Paladin**.
The one ability that appears across five encounters is therefore one where "player-sourced" names
the wrong player and the correct play.

**So `source_id` on `DamageTakenEvent` earns its place by exclusion, not by attribution**: it is
how an analyser keeps a rogue's Rupture out of a list of what repeatedly hits the raid.
