# Event streams

Part of the `wcl-api` skill, whose `SKILL.md` holds the rules: every claim here carries its date.

## Event streams `ingest.py` reads

Four rows here — enemy casts, interrupts, enemy deaths, damage taken — were verified
2026-09-04 against the canonical keystone report fight 36 by live query, first recorded in Plan B's
implementation plan (lines 34-46 of the `mplus-analysers` plan, commit `9bd47fbf`) and carried here
on 2026-09-06 because this file is the authority. The player-deaths row comes from the design
document, `docs/plans/2026-09-03-mplus-postmortem-design.md` §11, verified 2026-09-04 against a
real death event on the same report and fight. The player-casts row was verified separately, on
2026-09-06, against the cached `dataType: Casts, hostilityType: Friendlies` stream of the same
report and fight — see the row's own date below. The design's §5.3 prose uses combat-log names
(`SPELL_CAST_START`, `extraSpellId`, `sourceInstanceID`) that do **not** exist in the API; the
table below supersedes them.

| Stream | Verified | Query arguments | `type` values | Fields |
| --- | --- | --- | --- | --- |
| Player casts | 2026-09-06 | `dataType: Casts, hostilityType: Friendlies` | `begincast`, `cast` | `cast`: `abilityGameID`, `fight`, `sourceID`, `targetID`, `targetInstance`, `targetMarker`, `timestamp`, `type`. `begincast`: `abilityGameID`, `fight`, `sourceID`, `targetID`, `timestamp`, `type` (no `targetInstance`, no `targetMarker`). `targetID` is `-1` for a cast with no target. No `sourceInstance` was observed on a player cast. |
| Enemy casts | 2026-09-04 | `dataType: Casts, hostilityType: Enemies` | `begincast`, `cast` | `abilityGameID`, `fight`, `sourceID`, `sourceInstance`, `sourceMarker`, `targetID`, `timestamp`, `type` |
| Interrupts | 2026-09-04 | `dataType: Interrupts, hostilityType: Friendlies` | `interrupt`, `applydebuff` | `abilityGameID`, `extraAbilityGameID`, `fight`, `sourceID`, `sourceInstance`, `targetID`, `targetInstance`, `targetMarker`, `timestamp`, `type` |
| Player deaths | 2026-09-04 | `dataType: Deaths` (default hostility) | `death` | `abilityGameID` (always 0), `fight`, `killerID`, `killerInstance`, `killingAbilityGameID`, `sourceID` (always -1), `targetID`, `timestamp`, `type` |
| Enemy deaths | 2026-09-04 | `dataType: Deaths, hostilityType: Enemies` | `death` | `abilityGameID`, `fight`, `killerID`, `killerInstance`, `killingAbilityGameID`, `sourceID`, `targetID`, `targetInstance`, `targetMarker`, `timestamp`, `type` |
| Damage taken | 2026-09-04 | `dataType: DamageTaken, hostilityType: Friendlies` | `damage` | `abilityGameID`, `absorbed`, `amount`, `blocked`, `buffs`, `fight`, `hitType`, `isAoE`, `mitigated`, `sourceID`, `sourceInstance`, `sourceMarker`, `targetID`, `tick`, `timestamp`, `type`, `unmitigatedAmount` |
| Healing received | 2026-09-07 | `dataType: Healing, targetID: <actor>`, per death over the run-up | `heal`, `absorbed`, `removebuff` | `heal`: `abilityGameID`, `amount`, `sourceID`, `targetID`, `timestamp`. `absorbed`: as `heal`, plus `extraAbilityGameID` (the hit that was soaked) and `attackerID`. `removebuff` is dropped. |
| Resurrections | 2026-09-07 | `dataType: All, filterExpression: "type = 'resurrect'"`, once for the whole fight | `resurrect` only | `abilityGameID` (the spell), `sourceID` (the caster), `targetID` (the revived player), `timestamp`. |

- `sourceInstance` is absent when the instance is the first one; treat a missing value as `0`
  on both sides of any comparison. Two copies of one NPC are `(sourceID, sourceInstance)`.
- On an `interrupt` event, `abilityGameID` is the kick and `extraAbilityGameID` the spell
  interrupted; `targetID`/`targetInstance` is the enemy, `sourceID` the player.
- On a damage event `amount` excludes what was absorbed — a real row read `amount: 0,
  absorbed: 123570` — so "how hard did this hit" is `unmitigatedAmount`.
- `npcCountMap` keys are strings holding NPC game IDs; the join is enemy death `targetID` →
  `masterData.actors` → `gameID` → `npcCountMap[str(gameID)]`. `masterData.actors` accepts
  `type: "NPC"`, and `ReportActor` carries `gameID, icon, id, name, petOwner, server, subType,
  type`.
- **`ReportAbility` carries exactly `gameID`, `icon`, `name` and `type`** — introspected
  against the live schema 2026-09-09. There is no description, no cooldown and no tooltip
  text on it. `icon` is a bare lower-case file name ending `.jpg`, e.g.
  `spell_holy_magicalsentry.jpg`; all 2511 rows of one report carried one, and three carried
  a literal `?cachebust` suffix naming a file the other rows also named.
- **On a damage event, `overkill` appears only on a lethal blow, and `buffs` is a
  dot-terminated list of ability game ids.** Measured 2026-09-11 against the cached
  `DamageTaken` responses for the canonical keystone report fight 36 — 11,368 damage events. Key
  frequencies: `timestamp`, `type`, `sourceID`, `targetID`, `abilityGameID`, `fight`,
  `hitType`, `amount`, `unmitigatedAmount` and `isAoE` on all 11,368; `mitigated` on 10,177;
  `buffs` on 10,138; `sourceInstance` on 5,930; `absorbed` on 5,785; `tick` on 3,766;
  `sourceMarker` on 1,335; `overkill` on 18; `blocked` on 2. An absent key means the log said
  nothing, so each reads as zero or false. `buffs` looks like `"391395.391398.391571."` — ids
  separated *and* terminated by a period. **`hitType` is an integer (1, 2 and 4 observed) and
  nothing here documents what those integers mean**, so no code may translate one.

## The event stream, probed for a death recap

Verified 2026-09-06 against the canonical keystone report fight 36, by schema introspection and by
running the queries. The whole probe — two introspections, three event queries, one table —
spent 9.45 points. Nothing in `queries.py` uses these yet; they are recorded so the death-recap
work can start from facts.

- **`EventDataType` has no `Resurrects` value.** Its values are `All`, `Buffs`, `Casts`,
  `CombatantInfo`, `DamageDone`, `DamageTaken`, `Deaths`, `Debuffs`, `Dispels`, `Healing`,
  `Interrupts`, `Resources`, `Summons`, `Threat`. A resurrection has to be read from the
  resurrecting spell's own `cast` event, or from the `All` stream.
- **`events` accepts `includeResources: Boolean`.** With it, an event carries `hitPoints` and
  `maxHitPoints` for the event's **source** actor. On a player's `DamageTaken` stream that means
  almost nothing: 21 of 22 hits in a twelve-second window carried no hit points, and the one that
  did was a hit the player dealt to themselves. A dying player's health curve therefore comes from
  the events they are the source of — their `cast` and `resourcechange` events, which did carry
  `hitPoints` — not from the hits they took. A raid pull read on 2026-12-19 found `hitPoints` on
  all 7000 of its 9057 hits taken that carried `resourceActor: 2`; see "Positions, and what the
  resource flag adds" below.
- **`dataType: Healing` scoped by `targetID`** returns `heal` events, `absorbed` events (a shield
  soaking a hit) and `removebuff` events. Observed keys: `abilityGameID`, `amount`, `attackerID`,
  `buffs`, `extraAbilityGameID`, `fight`, `sourceID`, `targetID`, `timestamp`, `type`. No
  `overheal` key appeared. **On an `absorbed` row, `abilityGameID` is the shield and
  `extraAbilityGameID` is the hit it soaked** — corrected 2026-09-07 against 43 rows over four
  deaths, where `abilityGameID` resolved to Prismatic Barrier, Refractive Images, Soulcoil Barrier
  and Beacon of the Savior while `extraAbilityGameID` resolved to Searing Magma, Frozen Tempest,
  Primal Echo and Seriously Sharp Seashell. The 2026-09-06 note here had the two the other way
  round.
- **`table(dataType: Deaths, fightIDs: [Int])`** returns `{entries: [...]}`, one entry per death,
  with `name`, `id`, `guid`, `type`, `icon`, `timestamp`, `fight`, `deathWindow`, `overkill`,
  `killingBlow {name, guid, type, abilityIcon}`, `damage {total, totalReduced, activeTime,
  activeTimeReduced, overheal, abilities, damageAbilities, sources}`, `healing`, and `events`.
  Each event carries `ability {name, guid, type, abilityIcon}`, `amount`, `mitigated`,
  `unmitigatedAmount`, `overkill`, `hitType`, `isAoE`, `tick`, `sourceIsFriendly`,
  `targetIsFriendly`. The `events` list is short — three events on the first entry — so it is a
  death recap, not a run-up; the run-up still comes from the `DamageTaken` stream.
- **A resurrection is a `resurrect` event in the `All` stream**, carrying the resurrecting
  spell as `abilityGameID`, the caster as `sourceID` and the dead player as `targetID` (observed:
  `Raise Ally`, with a `Resurrecting` debuff applied on the cast and removed when accepted). A
  self-resurrection is an ordinary `cast` by the dead player (observed: `Reincarnation`). **A
  player who releases and respawns produces no event at all**: on fight 36 two players were
  casting again 3 and 6 seconds after their death, at about 80% health and with their raid
  buffs gone, then dealt no damage for a further 20 seconds. Their first casts were self-only
  movement and shield spells with `targetID: -1`. "Playing again" therefore means a cast aimed at
  another actor, never merely the next cast.
- **A `resurrect` row dates the spell, not the player standing up, and casts trail a death**
  (measured 2026-12-27 on five Mythic nights of one raid). Of 100 resurrections, 13 are followed by
  no cast of the player brought back until the pull ends; for the others the first cast comes
  3.2 s after the row in median. The log also still writes casts for a player who has just died,
  up to 1,023 ms after the death, and no true return came before 1,390 ms (measured 2026-12-26,
  on the same raid's pulls). A player is therefore
  read dead until their first cast later than 1.2 s after the death
  (`domain/analysis/cooldown_reading.py`, `dead_at` and `DEATH_ECHO_MS`), whatever that cast's
  target: the question here is whether the player could press a button, where the bullet above asks
  when they were playing again.
- **`gameData.affixes` returns `[GameAffix {id, name, icon}]`**, 51 rows and no arguments, in
  one query (`gameData.affix(id:)` also exists). Verified 2026-09-06: ids 9, 10 and 147 resolved
  to Tyrannical, Fortified and Xal'atath's Guile.
- **`ReportDungeonPullNPC` has no `instanceCount` and no `groupCount`** (both rejected by the
  schema on 2026-09-06). `dungeonPulls[].enemyNPCs` lists NPC *types*, so multiplying a pull's
  types by `npcCountMap` under-prices a pack with several copies of one mob. Forces a pull
  actually awarded come from the enemy death events in its window, which is what
  `analysis/trash.py` already does.

**Measured 2026-09-07 for the recap**, same report and fight, into a fresh cache. Every figure is
net of the `rateLimitData` query used to read it, which costs 1.00 point of its own.

- **Casts with `includeResources: true`, whole fight, `hostilityType: Friendlies`:** 2.59 points
  over 2 pages and 10716 rows, against 2.00 points for the same window without it. The flag costs
  about 0.30 a page. **Disputed** — per-query instrumentation priced seven such pages at 1.00 each
  on 2026-09-08; see "Every query reports its own cost" in `cost.md`. 9259 of the rows carry both
  `hitPoints` and `maxHitPoints`; 1457 carry
  neither. A carrying row also holds `absorb`, `itemLevel`, `classResources` and the player's
  secondary stats.
- **`dataType: Healing` scoped by `targetID`, one ten-second window:** 1.00 point, 7 to 46 rows
  per death, never paginated. **The scoping works**: across all four deaths, no returned row
  targeted another actor.
- **`dataType: All` scoped by `targetID` does *not* filter.** A sixty-second window asked for one
  player returned 7087 rows, of which 428 targeted them and 6355 touched neither them nor their
  target. It is the whole group's stream with the argument ignored, and it paginates.
- **`filterExpression: "type = 'resurrect'"` on `dataType: All` does filter**, server-side and
  cheaply: over the whole 31-minute fight it returned the one `resurrect` row for 1.00 point and
  no next page. Unfiltered, the same stream costs 29 points over 29 pages. One filtered query per
  fight replaces a scoped query per death.
- **A self-resurrection, on this run.** Player 694 died at 1121.0 s into the fight and returned
  1.5 s later. The stream shows `225080` applied as a debuff at the moment of death and removed
  1.5 s after, and at that same moment a `cast` of `21169` by player 694 with `targetID: -1` —
  no `resurrect` row accompanies any of it. The report's ability table names both `225080` and
  `21169` and never `20608`, the spell database's Shaman ability. A self-resurrection is
  therefore recognised from the cast of a listed spell, not from a `resurrect` row with
  `sourceID == targetID`.
- **A whole compared analysis with the recap costs 44.29 points of 3600**, measured 2026-09-07
  on a cold cache for this report and fight, the figure as the command reports it and so
  including one of the two quota reads it makes itself, never both — see "Every query reports its
  own cost" in `cost.md`. About thirty-five of those points predate the recap. The rest is one healing
  window per death, one resurrections query for the fight, and the resource flag on the casts.

## Positions, and what the resource flag adds

Measured 2026-12-19 against the lab's canonical report fight 27, one of our own pulls: encounter
3492, a Mythic 20-player wipe of 266.5 s. A throwaway probe ran the queries below and printed
counts and costs only, for the raid lab design (`docs/plans/2026-12-19-raid-lab-design.md` §6.3
and §12). Checked against `src/wowperf/adapters/wcl/queries.py` the same day, the probe's five
event queries stand to the code as follows. Two are its own queries, sent unchanged:
`CASTS_QUERY` (friendly casts, with the flag) and `DAMAGE_TAKEN_QUERY` (damage taken, without
it). Two read a stream it already sends as `events`, but with a flag it does not send: no query
there asks for damage taken with `includeResources`, and `ENEMY_CASTS_QUERY` asks for enemy
casts without it. The fifth reads `DamageDone` as `events`, which nothing there sends:
`DamageDone` goes out only as a `graph` (`DAMAGE_DONE_GRAPH_QUERY`, `BOSS_DAMAGE_GRAPH_QUERY`)
and as a `sourceID`-scoped `table` viewed by target (`DAMAGE_DONE_TARGETS_QUERY`). No query there
selects `Zone.partitions`; `ZONE_QUERY` selects `id`, `name`, `difficulties` and `encounters`.
The probe also sent `FIGHTS_QUERY` unchanged, to find the pull's window.

**Friendly casts carry the caster's position on `resourceActor: 1` rows.** `CASTS_QUERY`, which
always sends `includeResources: true`, returned 5463 rows in one page: 4618 with
`resourceActor: 1` and 845 without a `resourceActor`. All 4618 carried `x` and `y`. The units
are hundredths of a yard, and the same rows carry `facing` and `mapID`, measured 2026-12-03 on
the facing report (raid lab design §6.3); this probe counted `x` and `y` only.

**Damage taken with `includeResources: true` returns the same events as without it.** 9057 rows
either way, one page each, agreeing row for row and in order on `timestamp`, `type`, `sourceID`,
`sourceInstance`, `targetID`, `abilityGameID`, `amount`, `unmitigatedAmount` and `absorbed`.
With the flag, 7000 rows carry `resourceActor: 2`, 942 carry `resourceActor: 1` and 1115 carry
none. All 7000 `resourceActor: 2` rows held `x` and `y`, and so did all 942
`resourceActor: 1` rows. **The position on a `resourceActor: 2` row is the victim's:** 6381 of
those hits had a positioned cast by their victim within 1.5 s, and that cast's position sat a
median of 0.1 yd and a 90th percentile of 3.8 yd from the hit's. One stream therefore
gives both the damage and a position track for anyone being hit. What the 942
`resourceActor: 1` rows locate was not checked; by the convention friendly casts follow, it
would be the hit's source. The keys seen across the `resourceActor: 2` rows were exactly
`abilityGameID`, `absorb`, `absorbed`, `amount`, `armor`, `attackPower`, `avoidance`, `buffs`,
`classResources`, `facing`, `fight`, `hitPoints`, `hitType`, `isAoE`, `itemLevel`, `mapID`,
`maxHitPoints`, `mitigated`, `overkill`, `resourceActor`, `sourceID`, `sourceInstance`,
`spellPower`, `subtractsFromSupportedActor`, `supportID`, `targetID`, `targetMarker`, `tick`,
`timestamp`, `type`, `unmitigatedAmount`, `versatility`, `x` and `y`: a union over the rows,
not a list every row carries.

**Every `resourceActor: 2` row carries `hitPoints` and `maxHitPoints`: 7000 of 7000**, and so
does every `resourceActor: 1` row, 942 of 942. This reads against the 2026-09-06 note in "The
event stream, probed for a death recap" above, where 21 of 22 hits in a twelve-second window of
a Mythic+ run carried no hit points. Both readings are recorded; nothing here reconciles them.
That the health on a `resourceActor: 2` row is the victim's is what the field and the matched
positions implied that day; the next paragraph checks it against the victim's own casts.

**On a raid pull, the health on a `resourceActor: 2` hit is the victim's, read after the hit.**
Measured 2026-12-26, offline, on the 137 pulls of our own the raid lab's raw store held
(`docs/plans/2026-12-26-common-death-card-design.md` §2.2). Every hit that took something states
a life: 824,846 of 824,846. Beside the same player's own cast within 100 ms, with no other hit
between, `maxHitPoints` is the same in 90,812 of 91,404 pairs. Of 11,767 pairs of consecutive
hits with the healing stored and none between, 11,186 fit a life read after the hit alone, and 15
one read before it. Of the 2,222 hits that state an `overkill`, 2,193 state a `hitPoints` of
zero. A raid pull's health curve can therefore take a sample at every hit taken, not only at
every cast. Whether a Mythic+ key's hits state a life was not measured.

**The flag cost nothing this reading can see on damage taken.** `ProbeDamageTakenResources`,
with the flag, cost 1.35 points for its one page. `DamageTaken`, the core's query without it,
cost 2.25 for the same 9057 rows, and ran first. One reading of each: the flagged page coming in
0.90 cheaper says whatever moves a page's price between calls outweighs whatever the flag adds,
and the 2.25 sits inside the 1.00 to 3.30 this file already records for one `DamageTaken`
page. This sides with the 2026-09-08 instrumentation (no surcharge on casts) over the
2026-09-07 note of about 0.30 a page, without settling that dispute: it is a different stream.

**Enemy casts with the flag place every completed cast of an enemy, and its caster.** Measured
2026-12-27 on `dataType: Casts, hostilityType: Enemies, includeResources: true`, over the 244 Mythic
pulls the raid lab holds: 219 of Ula'tek (encounter 3492; 112 of ours, 107 kills of other guilds) and 25
of ours of The Coiled Altar (3429). 61,507 rows, one page a pull, 486 rows on the largest.

| Rows | `resourceActor` | `x`, `y`, `facing` |
| --- | --- | --- |
| 34,981 `cast`, all but the zone below | 1 | the caster's |
| 747 `cast` of a player's Anti-Magic Zone, logged under the Environment | 2 | **the target's**, a player |
| 7,019 `cast` of that same zone | absent | none |
| 18,760 `begincast` | absent | none |

- **A `resourceActor: 1` row places the caster.** On one pull, 46 such casts had a hit of ours on the
  same enemy, from `DamageDone` with the flag, within half a second: 45 sit where that hit found it, 0.0
  yd away at the median, and the last is an add that leaps as its cast ends. The target stood 15.3 yd
  away at the median (103 casts, 24 pulls).
- **A `resourceActor: 2` row places the target**: 0.0 yd from that player's own position at the median,
  1.5 at the 90th percentile. Read without `resourceActor`, it puts a player's place under an enemy.
- **`x` and `y` are hundredths of a yard**, in the frame of the friendly casts and the hits taken.
- **`facing` is hundredths of a radian, and the direction is `-facing / 100`**: 0 towards +x, counted
  towards +y. Enemies walking between two of our hits face where they go: 0 degrees off at the median
  over 407 steps of one add type, where the opposite sign is 107 off. Many casts are not aimed at their
  target, so the target is no check of it. The raw value is not kept within one turn: -786 to -158.
- **The flag changes no row**: on the 244 pulls the answer is `ENEMY_CASTS_QUERY`'s, row for row and in
  the same order.
- **It costs about a point a page on our pulls**: 137.00 points for 137 calls, by the commands' own
  breakdown. The 107 kills moved the hourly counter by 179.64, one quota read included: 1.68 a kill, not
  broken down, so what another command spent meanwhile would be in it.

This explains the pull of 2026-12-19, whose 187 rows held 104 placed, 102 with `resourceActor: 1` and 2
with 2: the others start a cast, or are that zone. `ENEMY_CASTS_QUERY` does not send the flag;
`ENEMY_CAST_POSITIONS_QUERY` does, for the raid lab alone, which finds a stored answer by its query's
text. Not measured: a boss other than these two, and Mythic+.

**The damage-done stream, whole pull: 96775 rows over 10 pages for 10.03 points**, on the
266.5 s pull, so about one point per 10,000-row page. The query was `dataType: DamageDone,
hostilityType: Friendlies`, without the flag. The keys seen across its rows were `abilityGameID`,
`absorbed`, `amount`, `buffs`, `fight`, `hitType`, `isAoE`, `mitigated`, `overkill`, `sourceID`,
`sourceInstance`, `sourceMarker`, `subtractsFromSupportedActor`, `supportID`, `supportInstance`,
`targetID`, `targetInstance`, `tick`, `timestamp`, `type` and `unmitigatedAmount`, a union over
the rows; how many rows carry each key was not counted. With `targetID` and `targetInstance`
among them, the stream can be grouped by source and target, but only per source as logged:
`events` does not fold a pet's damage into its owner, where `graph` does. The comment over
`DAMAGE_DONE_GRAPH_QUERY` records both halves, dated 2026-09-12, and "The damage graph is
pre-aggregated, and its points are a rate" in `damage.md` measures the `graph` half. A player's damage by
target read from this stream therefore leaves out their pets until they are folded in by
`petOwner` (verified 2026-09-12).

**Damage done with `includeResources: true` returns the same events, and places their target.**
Measured 2026-12-29 on a Mythic Kith'ix kill (encounter 3513) of 283 s, another guild's: 38,037 rows over 4
pages either way, agreeing row for row and in order on every key the flagless answer has. 37,784 rows carry
`resourceActor: 2`, `x`, `y`, `hitPoints` and `maxHitPoints`; the other 253 carry none of them. The place is
the target's: on 27 enemy casts within half a second of a hit on the same copy, it sits 0.0 yd from the
caster's. It cost 4.28 points for the 4 pages, where the flagless stream costs about 1.1 a page. An enemy
nobody hits has no place.

**A hit at `x` 0 and `y` 0 places nobody.** Measured 2026-12-29 on 38,851 readings kept, one a fifth of a second
and a copy at most, of 13 of our own pulls at two bosses, read earlier: 2 are at the origin, each the last one of
an enemy that had stood still some 1,170 to 1,190 yd away until about 220 ms before. One coordinate alone at 0 is a
place: 43 readings.

**A partition names its patch, on this zone.** `Zone` carries `brackets`, `difficulties`,
`encounters`, `expansion`, `frozen`, `id`, `name` and `partitions`, the same list the
2026-09-15 introspection in `raid.md` recorded. `Zone.partitions` leads to the type `Partition`, whose
fields are exactly `id` (`Int`), `name` (`String`), `compactName` (`String`) and `default`
(`Boolean`). Queried live as `worldData { encounter(id: 3492) { zone { id name partitions { id
name compactName default } } } }`, zone 53 ("The Venomous Abyss") returned two: id 1, named and
compact-named `12.1`, `default: false`; and id 2, named and compact-named `12.1.5`,
`default: true`. The patch can therefore be shown by name for this zone; whether every zone
names its partitions by patch was not measured. `data/season.toml` still reads `partition = 1`,
verified 2026-09-14, and this zone's default on 2026-12-19 is 2.

**What the probe cost: 21.64 points of 3600**, as the client priced it. `ProbeDamageDone` 10
calls for 10.03, `ProbeType` (three introspections) 3 for 3.00, `DamageTaken` 1 for 2.25,
`Fights` 1 for 2.01, `ProbeDamageTakenResources` 1 for 1.35, `Casts` 1 for 1.00,
`ProbeEnemyCastsResources` 1 for 1.00, `ProbePartitions` 1 for 1.00, and the closing `RateLimit`
read unpriced. A second script then sent one more `Fights` query to read the pull's length; its
own run left it unpriced, and the probe's identical query cost 2.01.

## Warcraft Logs does not attribute a death to another player

Measured 2026-09-16 against a fight chosen because a raider who was there reported a death caused
by another player passing a mechanic to them. **Across all 15 deaths, `killerID` was never a
friendly player.** Where it is set it names an enemy actor; it is `null` on 7 of the 15. The
killing blow on the death in question is credited to the boss.

A death event carries exactly `abilityGameID`, `fight`, `killerID`, `killingAbilityGameID`,
`sourceID`, `targetID`, `timestamp`, `type`. `sourceID` read `-1` on every one of the 15.

**So "player A killed player B" is not a fact this API reports.** It can only be reconstructed
from a player-to-player application followed by damage credited to the encounter, and every link
in that chain is an inference. `docs/plans/2026-09-16-progression-analysis-design.md` §9.1 carries
the measurement that must come before anything is built on it.

## Ground markers

Checked 2026-12-22. Warcraft Logs' own scripting documentation for World of Warcraft lists a
`WorldMarkerPlacedEvent`, `type` `"worldmarkerplaced"`, with `icon`, `mapId`, `x` and `y` (read in
a browser; the page refuses automated fetches). The game's own advanced combat log carries the
same thing: `WORLD_MARKER_PLACED,<map>,<index 0-7>,<a>,<b>` and `WORLD_MARKER_REMOVED,<index>`,
seen in the owner's raw log of the night behind the lab's third Ula'tek report, where `(-b, a)` is
the marker's position in the frame of the API's `x` and `y`, within a yard of a replay-frame
calibration. That log holds 9 `WORLD_MARKER_PLACED` lines and 9 `WORLD_MARKER_REMOVED` lines,
each of the latter with nothing after the index (counted 2026-12-22).

The GraphQL API did not return one. `events(dataType: All, filterExpression: "type in
('worldmarkerplaced', 'worldmarkerremoved')")` over the whole of the lab's second Ula'tek report,
185.9 minutes from its first event to its last, returned no row and cost 18.36 points: a type
filter is not cheap over a long raid report. Whether that night's log held any marker is not
known, so this does not yet show that the API withholds them; a query over the window where the
log behind the lab's third Ula'tek report placed its markers would.
