# Buffs and debuffs

Part of the `wcl-api` skill, whose `SKILL.md` holds the rules: every claim here carries its date.

## Aura tables

**The buff table already carries consumable buffs.** Measured 2026-09-14 offline over the 2217
aura-table rows in this project's response cache; no query was issued. 32 match a
consumable-shaped name: five distinct flasks, `Well Fed` under **six** ability ids
(451920, 1219182, 1219185, 1232490, 1232585, 1294727) plus `Hearty Well Fed` under two more,
several `Rune of …` augment runes, `Vantus Rune: …` per-boss runes, and `Potion of Recklessness`.

**A name rule cannot identify them.** `Rune Mastery` (374585) and `Rune of Sanguination` (326808)
are Death Knight abilities. Any consumable list must be curated by id, with a verified date.

**Aura uptime comes from the table endpoint, not the event stream.** Verified 2026-09-05 against
the canonical keystone report fight 36:

```
table(fightIDs: [Int], dataType: Buffs | Debuffs, targetID: Int, sourceID: Int,
      hostilityType: HostilityType, startTime: Float, endTime: Float)
```

returns `{data: {auras: [...], totalTime, useTargets, startTime, endTime, logVersion,
gameVersion}}`, where each aura carries `name`, `guid`, `type`, `abilityIcon`, `totalUptime`
in milliseconds, `totalUses`, and `bands: [{startTime, endTime}]`. `totalTime` is the queried
window in milliseconds.

Two consequences. The uptime is pre-aggregated, so no event pagination is needed. And `bands`
carry the exact intervals, so uptime over an arbitrary sub-window — boss pulls, say — is an
intersection rather than a second query. Confirmed by recomputing one aura's uptime over
fight 36's three boss pulls and matching the boss window the analyzers already derive.

**In every table measured, Mythic+ and raid alike, no band falls outside the fight it was
queried for.** The Mythic+ half was measured 2026-09-14 against every cached `AuraTable` response,
offline and at no quota cost. Method: a response's `totalTime` equals its fight's wall-clock
`endTime - startTime` exactly, so the pair `(endTime - totalTime, endTime)` identifies the
fight even where two reports share an `endTime`; 22 of the 49 cached tables join that way, and
over their 49,514 bands **none starts before its fight's `startTime` and none ends after its
`endTime`**. So a buff carried into the pull is reported clipped, and uptime summed over a
whole fight cannot exceed the fight — which is what lets
`comparison/uptime.seconds_up_over_the_fight` clip to nothing and still bound its own fraction.

Note what the response's own `startTime`/`endTime` are **not**: they read 0 and the fight end,
the query window rather than the fight, so they are no use as a bound.

Why the other 27 tables did not join, so the gap reads as an identification problem and not as
a counterexample: 12 carry an `endTime` no cached `fights` payload holds at all — a reference
run whose report query was never cached — and 15 match a cached fight's `endTime` while that
fight's span is **shorter** than the table's own `totalTime`, which is impossible for the same
fight and so an `endTime` collision between two reports. Not one of the 27 is a table joined to
its own fight and found to overhang it.

**The raid half, measured 2026-09-15: the same, and tighter.** The canonical raid report
fight 2 and the five reference kills its parse sample drew produced 5 raid `AuraTable`
responses, 2326 bands over 309 auras. Every one of the five joins a cached fight's own
`startTime`/`endTime` pair, and in each the earliest band start **equals** that fight's
`startTime` and the latest band end **equals** its `endTime` — clipped exactly to the fight, not
merely inside it. All five joins are exact to the millisecond, across five fights in five
different reports of five different lengths (316.48s, 375.04s, 212.91s, 407.09s, 276.53s), so
this is the endpoint clipping rather than five raids that happened to start and end on a buff.
`comparison/uptime.seconds_up_over_the_fight` divides band seconds by the fight's own
duration and clips neither side; this is what bounds its fraction at 100% on a raid as well as
on a key. `tests/e2e/test_raid_e2e.py::test_a_real_boss_kill_is_measured_against_the_world`
re-checks it on every live run, so a change at the endpoint fails a test rather than rendering
an uptime above 100%.

**A buff band's `startTime` coincides with the cast that applied it, closely enough to trust
`start <= press <= end`.** Measured 2026-09-11 against the cached responses for
the canonical keystone report: of 1241 band-starts paired to a cast of the same ability within five
seconds, 842 were exactly equal. The pairing is by ability id across the whole cache rather
than per actor, because a cached `AuraTable` response carries no actor id — the actor lives in
the query variables, which are not cached — so this figure is an approximation, and the 41
later and 358 earlier pairings are as likely to be mispairings as real offsets. Same cache,
same date: 1189 pairs of bands on one aura touch or overlap, which is why drawing what one
press covered clips its own band rather than reusing the merged total `clipped_bands` computes
for `uptime_seconds_in`.

**An aura row's `guid` is the id of the buff, not of the spell cast to apply it.** Measured
2026-09-11 against the cached responses for the canonical keystone report: of 139 entries in
`data/defensives.toml`, 33 matched an aura guid directly and 2 distinct abilities matched only
by name — Alter Time, cast `108978` against aura `342246`, and Greater Invisibility, cast
`110959` against aura `110960` — while 100 did not appear because they were never cast in that
run. *Corrected 2026-09-30:* `108978` was the data file's id, not a measured cast. No cached
page casts it; the log casts Alter Time as `342245` (the press) and `342247` (most likely the
early return), against the same aura `342246`. The id match fails for either cast id, since
neither is the aura's `342246`; the name fallback is what found it. See
`docs/plans/2026-09-30-cast-ids-from-the-log-design.md`.

## A name does not identify an ability, and an id does not identify a button

Measured 2026-09-11 against the cached responses under `cache/`, offline and at no quota cost.
Method: every cached page of a report joined, cast events de-duplicated on
`(sourceID, abilityGameID, timestamp)` because overlapping pages repeat them.

Of **1755 ability names** in `masterData.abilities`, **475 own more than one `gameID`**. Of the
**73 report-and-actor pairs that cast anything** (66 distinct actor ids, some recurring across
cached reports), **22 cast some name under two ids** — **28 such collisions** once every page of
a report is joined.

The tempting question is whether the two ids are one button logged twice or two real abilities,
and **the log does not answer it.** Applying the most obvious test — do casts of the two ids fall
within a second of each other — to all 28:

| Casts of the two ids pair within 1s | Collisions |
| --- | --- |
| Never | 18 |
| Always | 5 |
| Sometimes | 5 |

Five collisions sit in neither camp, and **Alter Time is one of them**: `342245`/`342247`, two
presses by one actor, one pair 159 ms apart and the other 4323 ms apart. Greater Invisibility
`110959`/`110960` pairs 3 of 3; Demonic Gateway `1214675`/`1214740` and Overwhelming Onslaught
`1243569`/`1297792` pair 0 of 4 and 0 of 6. The exemplar the reporting code was written for is
the ambiguous case, not a clean one.

**So never sum casts across ids that share a name.** Where one press does emit both ids, summing
reports two presses where the player made one, and no test tells you when that is happening.
Counting each id separately is right, because one press does emit one cast of that id. What needs
handling instead is a report printing the same sentence twice, which
`src/wowperf/domain/comparison/spells.py` does by collapsing on the rendered sentence rather than
on the name.

## The debuff half cannot be scoped to one caster

Corrected 2026-09-05 after Plan D's first run against the live API, which found this endpoint's
per-source filter does not work the way this project's original design assumed. Measured, against
the same report and fight:

| Arguments | Returns |
| --- | --- |
| `dataType: Debuffs, hostilityType: Enemies` | 42 auras — every debuff the whole group put on enemies, `Blood Plague` and `Vampiric Touch` and `Immolate` side by side |
| `dataType: Debuffs, hostilityType: Enemies, sourceID: <player>` | **0 auras** |
| `dataType: Debuffs, hostilityType: Enemies, filterExpression: "source.id = <player>"` | **0 auras** |
| `dataType: Debuffs, hostilityType: Enemies, sourceClass: "DeathKnight"` | **0 auras** |
| `dataType: Debuffs, sourceID: <player>` (no `hostilityType`) | 21 auras, but these are debuffs *on friendlies* — the default hostility — not the player's own |

So a per-player "debuffs I kept on the enemy" figure is not available from `table`. A group-wide
one is. Anything built on the per-player reading returns nothing, silently.

`AURA_TABLE_QUERY` no longer asks for the debuff table at all — removed 2026-09-11, after the
selection had shipped inert since 2026-09-05. `tests/adapters/wcl/test_ingest_auras.py` holds it
out. Removing it drops one of that query's two `table` selections, which plausibly lowers what
`AuraTable` costs; that is a prediction and nothing here has measured it.

Everything above is about `table`. The event stream gives a different answer: see the next
section.

## The debuff event stream does name the caster

First read 2026-10-02 by an ad-hoc query. Verified 2026-10-07 by re-reading those cached pages
offline and by a fresh live probe into the same cache, against the Ruby Life Pools key fight 9,
a +18 Ruby Life Pools completed in 1607.7 s.

```
events(dataType: Debuffs, hostilityType: Enemies, fightIDs: [Int],
       startTime: Float, endTime: Float, limit: 10000)
```

**The stream attributes each debuff on an enemy to the actor that applied it, which the table
above does not.** Every one of the 25,887 rows carries a `sourceID`, and every `targetID` resolves
to an NPC in `masterData.actors`. Sources resolve to 23,656 rows from players, 2,165 from pets and
66 from NPCs. Blood Plague (55078) splits by source: 1,613 rows from the Death Knight (actor 171)
and 1,469 from actor 172. `masterData.actors` gives actor 172 as `type: "Pet"`, named `Rune
Weapon`, `gameID` 27893, with `petOwner` 171. It is a second source of the same debuff, with its
own applications: 441 applies over 141 target instances, against the player's 168. A per-player
figure therefore has to decide whether to fold pets in by `petOwner`, as `graph` does for damage.
The 66 NPC-sourced rows are two abilities that enemies apply to themselves or each other.

**Shape.** Rows carry `timestamp`, `type`, `sourceID`, `targetID`, `abilityGameID` and `fight`
always. They carry `targetInstance` on 20,521, `sourceMarker` on 9,150, `targetMarker` on 5,186,
`sourceInstance` on 2,231 and `stack` on 1,538. `type` took five values: `refreshdebuff` 13,905,
`applydebuff` 5,226, `removedebuff` 5,218, `applydebuffstack` 1,263, `removedebuffstack` 275.

**Cost: about one point per 10,000-row page.** The 2026-10-02 query was reported at 3.19 points
for three pages, from that session's own reading, which is not reproducible here. The fresh
probe, into a cache that did not hold it, read 3 calls for 3.00. The pages broke at the same
timestamps, 11608833 and 12287315, and the 25,887 rows were identical, in order, to those of
2026-10-02. The actor lookup with `type` and `petOwner` cost 1.00 more. Whole probe, as the
ledger printed it: 3.00 for the stream, 1.00 for the actors, and 1.00 for the two `RateLimit`
reads.

**No row repeats across a page boundary**: each page starts at the previous page's
`nextPageTimestamp`, and the previous page ends earlier than that. Inside pages, 39 rows are
exact duplicates of another row, 30 of them refreshes. Whether those are two real events is not
established. They are not pagination overlap.

**An application without a removal is mostly one enemy logged under two actor ids, not an enemy
that died.** Pairing the Death Knight's own Blood Plague on `(targetID, targetInstance)` leaves
13 of its 168 `applydebuff` rows with no later `removedebuff`. It also leaves 14 `removedebuff`
rows with no open application. All 13 open applications sit on actors 261 and 270. None of
those 13 target instances has a row in the fight's cached enemy death stream, 185 NPC deaths, and
actor 261 has no death row at all. Each of the 13 is followed, 2 to 26 seconds later, by an orphan
removal on the
same `targetInstance` of a different actor with the same `gameID`. Actors 261 and 263 are both
`Infused Whelp` (`gameID` 189893), and 269 and 270 are both `Scorchling` (194622). The fourteenth
orphan removal closes a second application on a target that logged two applies before its
removes. These are the only two `gameID`s, of the 22 targeted on this fight, that span more than
one actor id.

Keying intervals on the target's `gameID` with `targetInstance`, instead of its actor id,
balances the Death Knight's Blood Plague completely. Across all player-sourced rows, it reduces
applications left open from 32 to 3 and orphan removals from 38 to 11. The pairing method was
`(sourceID, sourceInstance, abilityGameID, target, targetInstance)` walked in timestamp order,
with an apply opening an interval and a remove closing it. The feature's own pairing has
since dropped the source instance from that key, which the 2026-10-08 paragraph at the end of
this section measures; what is stated here is what was measured at the time.

So **closing an open interval at the last event on that target is wrong for the case that
dominates here.** The last event on actor 261's instance is the application itself, so that
rule closes each interval with no length at all, 2 to 26 seconds short. That one creature
is logged under two actor ids is inferred from the timing and the matching instance numbers.
The log does not state it. How to close the 3 intervals still open after re-keying is not
settled. `ENEMY_DEBUFFS_QUERY` in `queries.py` reads it, for the boss figure of
`docs/plans/2026-10-07-enemy-debuff-uptime-design.md`, and keys targets on game id as
recommended here.

**What boss debuff uptime cost, as the feature's own reading, 2026-10-08.** `analyze
<Ruby Life Pools key> --fight 9 --all-players` ran with its references cold and spent 298.65 points.
The command printed the composition:

- `EnemyDebuffs`: 74 calls for 74.00
- `Fights`: 20 calls for 40.20
- `Talents`: 19 calls for 38.95
- `PlayerDetails`: 19 calls for 38.00
- `AuraTable`: 25 calls for 25.00
- `Abilities`: 20 calls for 20.00
- `Casts`: 20 calls for 20.00
- `Actors`: 19 calls for 19.00
- `Deaths`: 5 calls for 5.38
- `EnemyCasts`: 5 calls for 5.06
- `CharacterRankings`: 5 calls for 5.05
- `Interrupts`: 5 calls for 5.00
- `FightRankings`: 1 call for 1.01
- `Affixes`: 1 call for 1.00
- `RateLimit`: 2 calls for 1.00, its last read unpriced

`analyze <Temple of Sethraliss key> --fight 3` compared one player and spent 107.53:

- `Fights`: 11 calls for 22.11
- `EnemyDebuffs`: 20 calls for 20.00
- `Talents`: 5 calls for 10.25
- `Abilities`: 10 calls for 10.00
- `PlayerDetails`: 5 calls for 10.00
- `Actors`: 6 calls for 6.00
- `Casts`: 6 calls for 6.00
- `EnemyCasts`: 5 calls for 5.15
- `AuraTable`: 5 calls for 5.00
- `Deaths`: 5 calls for 5.00
- `Interrupts`: 5 calls for 5.00
- `CharacterRankings`: 1 call for 1.01
- `FightRankings`: 1 call for 1.01
- `RateLimit`: 2 calls for 1.00

The stream cost one point per page. On the first command that came to 74.00 points across its
twenty reports. The design's §7 had estimated about 45 points more for `--all-players`, so the
real figure is well above it.

Each report whose stream is read pays one `Actors` call: ours, and each parse reference. A speed
reference reads no stream and pays none. On our own report, which was already cached under the
old query text, that call is the one-time re-read the new fields cost, because the query text is
part of the cache key.

Rerun warm, each command spent 1.00, all of it on its two `RateLimit` reads.

**The pairing keys on the source id without its instance number.** Measured 2026-10-08 on the
cached Temple of Sethraliss key, fight 3: a Mirror Image pet applied Frostbolt
to Galvazzt under `sourceInstance` 25 and removed it under 26, three times over. Keyed on the
instance, every removal was an orphan and the first application ran to the fight's end, which
read as 58.2 s of the pull. Keyed without it, the same rows read 15.9 s.

Across that key, the first key and the 24 cached references of the two analyses, intervals
left open added 1,869.7 s on measured bosses under the old key, all of it Mirror Image Frostbolt.
Under the new key they add 0 s.

The new key has a cost, which the same comparison measured. When two copies of one pet each keep
their own copy of a debuff on one target, the first removal closes both. That lowers Withering
Grasp (Magus of the Dead) by 51.1 s and Mind Sear (Antoran Inquisitor) by 39.5 s across those
keys. On no key does it move either debuff by more than 6.3 points of boss time.

The pairing's own tally changed with the key. Orphan removes rose from 24 to 284 on
the Ruby Life Pools key fight 9 and from 132 to 454 on the Temple of Sethraliss key fight 3. Of the 284, 281
are a second removal on an interval already closed, and of the 454, 453 are; a Rune Weapon
accounts for 271 and 368. The tally now mostly counts concurrent pet copies rather than broken
pairing, so read a high orphan count on a key with pets as that, not as a failure to pair.

The e2e assertion on this pairing fails on the old key only where a pet's application and
removal carry different instance numbers on a measured boss. The Temple of Sethraliss key, fight 3, is
that key: Mirror Image Frostbolt on Galvazzt.

**At a key's final kill the stream can omit one debuff's removal while writing every other's.**
Measured 2026-10-13 on the Ruby Life Pools key fight 9: at Kyrakka's death, about 1607.45 s, the log
wrote a `removedebuff` for every other debuff on it and none for one Flame Shock, so the pairing
closed that interval at the stream's end, 1607.72 s, 0.27 s later. The boss figure is unaffected,
because a boss's measured span stops at its death. The e2e assertion therefore skips an interval
that began during the span of a boss whose death falls within `SHARED_OVERLAP_TOLERANCE_S` of the
stream's end, and still fails on one left open on a boss killed earlier in the key.

**What a council's death times cost, as the feature's own reading, 2026-10-08.**
`WclRunRepository.debuff_log` also reads `EnemyDeaths` for the fight, for the council debuff
coverage of `docs/plans/2026-10-08-council-debuff-coverage-design.md`. It was the first run with
the feature, and every other read was already cached.

`analyze <Temple of Sethraliss key> --fight 3` spent 6.58 points:

- `EnemyDeaths`: 5 calls for 5.58
- `RateLimit`: 2 calls for 1.00

`analyze <Ruby Life Pools key> --fight 9 --all-players` spent 25.30:

- `EnemyDeaths`: 19 calls for 24.30
- `RateLimit`: 2 calls for 1.00

Each count equals the run's distinct loaded parse references: 5, and 19 of that key's 25 parse
rows. Each reference's death stream fit in one page.

**Our own side's read was a cache hit.** The query and variables are those of the full load, and
all 24 cache files the two runs wrote went under the reference cache, none under the root cache
that holds our own reports.

A warm rerun spent 1.00 per command, all of it on `RateLimit`.

**A kill's last death is stamped after the pull closes.** On all 26 cached council kills, the last
council boss's death row lands 3 to 36 ms after that pull's end, so a window that is inclusive of
the end alone misses it.

## The player-to-player debuff stream is class debuffs, measured

Measured 2026-09-16 over **every boss fight in the canonical raid report: 19 fights across 8
encounters, 26,328 rows** of `events(dataType: Debuffs, hostilityType: Friendlies)`, fully
paginated. A row counts as player-to-player when `sourceID` and `targetID` are both in
`masterData.actors(type: "Player")` and differ. **1,900 rows qualified, across 67 distinct
abilities.**

**Two facts decide it.**

**First, 1,857 of the 1,900 (97.7%) come from two fights on one encounter.** Every other fight in
the report produced between 0 and 10. A phenomenon confined to one encounter out of eight is not a
population to build a general finding on.

**Second, 64 of the 67 abilities are applied by exactly one class**, and they are named class
debuffs: `Chaos Brand` from the one Demon Hunter, `Chilled` from a Mage, `Rend` and `Thunder Clap`
from Warriors, the Death Knight's `Famine`/`Death`/`War`/`Pestilence`, Rogue poisons,
`Mystic Touch` from a Monk. Of the three exceptions, two are shared class effects —
`Resurrecting` (160029) from the two battle-resurrection classes, already documented in `events.md`, and
`Mortal Wounds` (115804) from a Monk and a Warrior. **The third, `Rune of Lingering` (1287663), is
sourced by 12 of the 13 classes present, from 18 distinct actors.** No class owns it. It is the
only ability in 1,900 applications whose source profile is not explicable as a class ability, and
the log says nothing about what it is.

**Two discriminators were tested, neither encoding any boss knowledge:**

| Discriminator | Result |
| --- | --- |
| The ability also arrives from a non-player source on the same fight | 2 of 67 — and both are class debuffs (`Mortal Wounds`, `Blood Plague`). Useless, and it produces false positives. |
| The ability is applied by more than one class | 3 of 67, of which 2 are shared class effects. Isolates one candidate, with no way to confirm what it is. |

**A positive control settles it, and the reason is stronger than the one above.** Measured
2026-09-16 against a death a raider reported as caused by another player passing them a mechanic
(the canonical raid report, fight 26, the subject is actor 21, who supplied the log). The ability
is `Gloombomb`, ids 1310881, 1310882 and 1310883.

**Every Gloombomb row in either stream is sourced to an NPC.** All 18 debuff applications and
removals, and all 22 damage rows, carry `sourceID: 238`. Not one names a player. The log records
"the boss's Gloombomb hit this player", identically for every target, so **the carrier whose bomb
reached a victim is not in the event at all.**

So the player-to-player stream was never where this mechanic lived, and the composition above —
however it had come out — could not have decided it. **Searching for a passed mechanic among
player-sourced events is searching the wrong stream.**

**What the log does carry is the spread, and it needs no boss knowledge.** Three detonations on
that fight, each preceded by the debuff on exactly three players:

| Detonation | Carried it | Took the damage | Spread past its carriers |
| --- | --- | --- | --- |
| 1 | 3 | 12 | 9 |
| 2 | 3 | 3 | **0** |
| 3 | 3 | 7 | 4 |

The second detonation is the same mechanic executed cleanly, and it is the control that makes the
other two readable. **The derivable rule is generic**: a debuff removed from N actors, followed
within about a second by damage from the *same ability id* to M actors, where M > N. It encodes no
encounter, names no carrier, and distinguishes a mechanic that was contained from one that was
not. Nothing in this project reads it yet.

**So a passed raid mechanic cannot be separated from a rogue's bleed by anything measured here.**
`docs/plans/2026-09-16-progression-analysis-design.md` §9.1 says that if it cannot, the feature is
cut rather than hedged. It is cut. Reopening it needs a **positive control**: a fight where a
passed mechanic is known to have occurred, so a candidate can be confirmed rather than guessed at.

**The 610 figure of `damage.md` was not reproduced.** No fight in this report produced it: the two large
fights read 904 and 953, and every other fight reads 10 or fewer. Either that measurement was of a
different report, or it counted by a different rule. Recorded rather than resolved.

## The players' debuffs, filtered by ability

Verified offline on 2026-12-22, on responses the raid atelier fetched for the nights of 14 to 17
December and kept in its scratch caches (`docs/plans/2026-12-22-lab-eggs-design.md` section
4.1).

- `events(dataType: Debuffs, hostilityType: Friendlies, filterExpression: "ability.id in (...)")`
  filters on the server: 85 pages fetched with a six-id filter held only those ids (12,817
  events), and 83 fetched with the hatching debuff's id alone held only that id (12,521 events),
  where 19 unfiltered pages of the same stream held 49 distinct ids.
- The events' types are `applydebuff`, `removedebuff`, `refreshdebuff` and `applydebuffstack`.
  Every event carries `timestamp`, `type`, `sourceID`, `targetID`, `abilityGameID` and `fight`;
  some carry `stack`, `sourceInstance`, `targetInstance`, `sourceMarker`, `targetMarker`, `pin`
  or `absorb`.
- On Ula'tek, the shell's 1,403 applications met 1,401 removals and no refresh.
- `filterExpression` is declared `String`, nullable, in the introspected schema committed to
  `math280h/go-wcl` (`schema/schema.graphql`, branch `main`, read 2026-12-22), described as
  "Optional. An expression in the site's query language that will be applied as a filter to the
  events." `PLAYER_DEBUFFS_QUERY` passes the filter as a variable declared `String!`, which a
  nullable `String` argument accepts.
- The lab's own request was sent live on 2026-12-22: on the canonical wipe of
  the canonical raid report (Heroic, before the egg entry stopped reading Heroic pulls) and on fight 21
  of the lab's canonical report (Mythic), every event returned carried one of the five ids the filter
  named.
- Measured on 2026-12-22: 53.08 points for the PlayerDebuffs requests of 52 Ula'tek pulls over
  two nights, 1.02 a pull.

## A talent that triggers by itself is seen by what it puts on its player

Read live on 2026-12-29 on 23 raid pulls, then on 32 of the lab's own (`data/lab/cheat_deaths.toml`). No cast
says such a talent. The players' debuff stream shows the debuff that stops it from triggering again, put by the
player on themself:

| Talent | Debuff | Seen for |
| --- | --- | --- |
| Cheat Death (Rogue) | 45181 | 360.0 s |
| Purgatory (Blood) | 123981, with 116888 for 3.0 s at the same instant | 240.0 s |
| Last Resort (Vengeance) | 209261 | its end never seen |
| Cauterize (Fire) | 87024, with 87023 for 6.0 s | its end never seen |
| Defy Fate (Augmentation) | 404369 | its end never seen |

Blood Draw's own, 374609, is never logged: its buff 454871 is, for 8.0 s.

## The buff stream and the enemy-debuff stream on a 20-player pull

Measured live on 2026-12-25 by a throwaway probe, for
`docs/plans/2026-12-25-lab-player-page-design.md`: fight 21 of the lab's canonical report, a Mythic Ula'tek
wipe of 282 s, and one kill of another guild of 591 s on the same boss, 20 players each. Both
requests were unfiltered, over the whole fight, 10,000 rows a page.

| Request | Our pull | The kill |
| --- | --- | --- |
| `events(dataType: Debuffs, hostilityType: Enemies)` | 13,250 rows, 2 pages | 40,861 rows, 5 pages |
| `events(dataType: Buffs, hostilityType: Friendlies)` | 50,739 rows, 6 pages | 104,347 rows, 11 pages |

- **Cost: a point a page** (measured 2026-12-26, live, nothing else spending). Our 137 pulls, 25 of
  Coiled Altar and 112 of Ula'tek: `PlayerBuffs` 490 calls for 490.00 points, `EnemyDebuffs` 183 for
  183.06, 4.9 pages a pull together. 50 Mythic Ula'tek kills of other guilds: 561 calls for 589.03
  and 205 for 213.10, 15.3 pages and 16.0 points a kill. In that draw a kill fetched whole cost
  about 58 points, the two streams included.
- **Every row of the buff stream carries `sourceID`**, so it names who gave a buff. Rows carry
  `timestamp`, `type`, `sourceID`, `targetID`, `abilityGameID` and `fight` always; some carry
  `stack`, `absorb`, `sourceInstance`, `targetInstance`, `sourceMarker` or `targetMarker`. `type`
  took five values: `applybuff`, `removebuff`, `refreshbuff`, `applybuffstack`, `removebuffstack`.
- The enemy-debuff rows have the shape measured on a Mythic+ key ("The debuff event stream does
  name the caster"), with the same five types.
- **The `buffs` field of a `DamageDone` event is a subset Warcraft Logs chooses.** Of the buffs a
  player held for a tenth of the fight or more by the stream, about half were never named on a hit
  that player dealt: Battle Shout, Devotion Aura and every heal over time among them. For Power
  Infusion (10060) the field agreed with the stream's bands on 247 of 247, 270 of 271 and 235 of 236
  of the seconds in which a receiver landed a hit on our pull, and on 544 of 547 and 563 of 567 on
  the kill.
- **A buff pairs on its source, its target and its ability.** Tried offline the same day on our
  pull: an application opens a band and a removal closes it; a key whose first event is not an
  application was on before the pull; a removal with nothing open on a key already seen is dropped.
  The 50,739 events gave 12,335 bands, 346 of them on before the pull, with 208 removals dropped and
  72 bands closed at the pull's end.
- **What does not pair, over 187 pulls** (measured 2026-12-26: our 137 and 50 kills, 2,402,642 buff
  bands and 582,303 debuff bands; no band outside its pull). Buffs: 51,137 bands on before the pull,
  39,893 closed at its end, 26,291 removals dropped. All of those removals but 16 name a numbered copy,
  and all but one are on an actor that is not a player: Prescience, Infernal Command and Soul Leech
  on pets above all. Debuffs on enemies: 50,820 closed at the end, 7,550 removals dropped, 78 % of
  them Blood Plague and 98 % from a numbered copy of a pet, and no target without a game id. Only
  13 of the dropped removals are the first row of their key in the pull's first 30 seconds, so a debuff
  put on before the pull hardly exists. 149 of the bands closed at the end were on a copy that had died.
- **Power Infusion (10060) is read from the bands, not from the casts.** On our 137 pulls the two
  agree one for one, 349 and 349. On the 50 kills the bands show 463 received from another player and
  the casts 444, and 8 pulls hold the whole difference: a priest who presses it on themself can give
  it to an ally too, and the log writes no cast for the ally.
- **Two priests on one holder can lose a removal.** Where the second Power Infusion lands on the first,
  the log can write one removal alone, under the other priest's id, so one giver's band stays open until
  that giver's next one ends: 2 bands of 158 and 166 seconds for a buff of 15. No other Power
  Infusion of the 187 pulls lasted past 23 seconds. Of some 2.2 million bands held by players, 137
  were applied again by their giver while still open, a sign that a removal is missing: those 2, and
  135 with no removal under another giver between, 34 of them Devotion Aura.
- **The aura table (`table(dataType: Buffs, targetID: <actor>)`) holds the buffs the actor gave,
  not those it held**, on that pull. Set against the stream's bands merged by (actor, ability): read
  by source, 916 buffs were in both and 913 agreed within a second, the largest gap 8.19 s, and the
  stream held none the table lacked; read by target, 801 of 873 agreed and the stream held 716 the
  table lacked. Checked over our 137 pulls on 2026-12-26: read by source, 111,046 in both, 110,227
  (99.3 %) within a second, and none the table lacked; read by target, 105,256 in both, 96,694 (91.9 %)
  within a second, and 83,211 the table lacked.
- **A buff on from before the pull and never touched during it leaves no row in the stream.** 139
  of the table's 1,055 (actor, ability) pairs on that pull had none: food, flasks and the like. Over
  our 137 pulls, 19,265 of 130,311.
- **Not established:** whether a `filterExpression` can narrow the stream by source. It was not
  tried.
- **`events(dataType: Buffs, hostilityType: Enemies)` gives the buffs on enemies**, measured 2026-12-29 on one
  Mythic Kith'ix kill of 283 s: 38 rows, one page, 1.22 points. They are the enemies' own (Voidweave,
  Voidswarm) or the Environment's (Commanding Presence), 19 `applybuff` and 19 `removebuff`, each row with
  `sourceID`, `targetID`, `abilityGameID`, `timestamp`, `type` and `fight`, and some with `sourceInstance` or
  `targetInstance`. One kill of one boss: no stack was seen, and none is ruled out.
