---
name: wcl-api
description: Use when writing or changing any code that queries the Warcraft Logs API — the verified field names, the terms of service, and the rate-limit budget
---

# The Warcraft Logs API, as verified

This is the live reference. `docs/plans/2026-09-03-mplus-postmortem-design.md` §2 points here.

**Every claim carries how it was verified and when.** A field name with no date is a defect, not
a shortcut. This project shipped a half-feature that does nothing because a line said "verified"
and had never been run — see "The debuff half cannot be scoped to one caster" in
`references/auras.md`.

**Never invent a field name.** Verify it against the live schema before using it, then record it
here with the date: as a row in the table when the table covers it, in the prose section that
covers it otherwise. A section you add to a reference file gets its row in the index below.

## Where the rest is

The sections below are in `references/`, one file a subject. A comment in the code that cites this
skill and a title sends you here: find the title, open its file. A phrase in quotes that is no
title opens a paragraph: search `references/` for it.

| File | Holds |
| --- | --- |
| `cost.md` | the budget, how a query's cost is read, and what each command cost, `lab provision` included |
| `mythic-plus.md` | a key's fields, its leaderboards, a character's runs and gear |
| `raid.md` | kill boards, difficulties, bosses, phases, and a report still being logged |
| `events.md` | each stream's arguments and fields, a death's events, positions and markers |
| `auras.md` | aura tables, ability ids, and who cast a debuff |
| `damage.md` | tables, graphs and streams of damage, and what each leaves out |

| Section | File |
| --- | --- |
| Rate limit | `references/cost.md` |
| Every query reports its own cost | `references/cost.md` |
| A night compared on every pull costs about 130 points more, measured cold | `references/cost.md` |
| A reference kill's roster costs one point more, read in the same lookup | `references/cost.md` |
| What a whole day of this investigation cost | `references/cost.md` |
| Mythic+ in the schema | `references/mythic-plus.md` |
| Gear and the secondary stat block | `references/mythic-plus.md` |
| `talentTree` gives each player's talents by entry id | `references/mythic-plus.md` |
| Leaderboards return report codes | `references/mythic-plus.md` |
| A Mythic+ board stops at 2,000 rows, and is cut by region but not by realm | `references/mythic-plus.md` |
| A character's ranked runs (verified 2026-10-14) | `references/mythic-plus.md` |
| `fightRankings` takes `difficulty` and `partition`, and `execution` is a deathless-kill board | `references/raid.md` |
| A raid kill board is read by item-level bracket | `references/raid.md` |
| A character's raid kills are all in `encounterRankings` | `references/raid.md` |
| Every zone and its bosses come from `worldData.zones` | `references/raid.md` |
| A zone's public reports are listed with their pulls of one boss | `references/raid.md` |
| A difficulty's name lives on its zone, not on the fight or the encounter | `references/raid.md` |
| A report carries its own players' ranks, and their amounts | `references/raid.md` |
| A raid `characterRankings` row is not a Mythic+ one | `references/raid.md` |
| A boss's actor name can differ from its fight's, and a council has no boss named for it | `references/raid.md` |
| Phases are named by the API, so no phase table needs writing | `references/raid.md` |
| A report still being logged | `references/raid.md` |
| `lastPhase` is a phase id; `lastPhaseAsAbsoluteIndex` is not | `references/raid.md` |
| No boss health curve is on offer, and `separatesWipes` is not a phase gate | `references/raid.md` |
| Event streams `ingest.py` reads | `references/events.md` |
| The event stream, probed for a death recap | `references/events.md` |
| Positions, and what the resource flag adds | `references/events.md` |
| Warcraft Logs does not attribute a death to another player | `references/events.md` |
| Ground markers | `references/events.md` |
| Aura tables | `references/auras.md` |
| A name does not identify an ability, and an id does not identify a button | `references/auras.md` |
| The debuff half cannot be scoped to one caster | `references/auras.md` |
| The debuff event stream does name the caster | `references/auras.md` |
| The player-to-player debuff stream is class debuffs, measured | `references/auras.md` |
| The players' debuffs, filtered by ability | `references/auras.md` |
| A talent that triggers by itself is seen by what it puts on its player | `references/auras.md` |
| The buff stream and the enemy-debuff stream on a 20-player pull | `references/auras.md` |
| The damage graph is pre-aggregated, and its points are a rate | `references/damage.md` |
| A damage-taken table's row counts landings, not just hits | `references/damage.md` |
| `hostilityType` does not exclude friendly sources | `references/damage.md` |
| A damage-taken table's damage is mitigated | `references/damage.md` |
| A damage-done table split by target names the boss itself | `references/damage.md` |
| A party's damage by ability comes from one table | `references/damage.md` |
| A damage graph can be scoped to the boss, and the boss is found by `subType` and name | `references/damage.md` |
| What the damage-done stream sums to, and where the tables fall short | `references/damage.md` |
| Damage-taken events name their source, and some of it is friendly | `references/damage.md` |
| Friendly-sourced damage is 90% self-damage, and the rest is one encounter | `references/damage.md` |

## The reports measured

This repository is public, so a section names a report by what it is.

| Name | What it is |
| --- | --- |
| the canonical keystone report, the canonical raid report, the council report, the lab's canonical report | the four reports of `CLAUDE.md`'s "Test data", in its order |
| the Temple of Sethraliss key, the Ruby Life Pools key | two +18 keys finished in time |
| the Nek'zali report | a raid report whose fight 13 is a Mythic Nek'zali kill |
| the three-boss Mythic report | a Mythic night of 20 fights over three bosses |
| the Coiled Altar report, the lab's second and third Ula'tek reports | three more of the lab's own nights |
| the damage-graph report, the gear report, the facing report | each read for the one probe of that name |

To measure one again you need its code. The file as it was before the reports were renamed has them:
`git show a210698d:.claude/skills/wcl-api/SKILL.md`, and search for the sentence.

## Fields

| Field | Appears on | Verified | In queries.py |
| --- | --- | --- | --- |
| `keystoneLevel` | `ReportFight` | 2026-09-03 | yes |
| `keystoneAffixes` | `ReportFight` | 2026-09-03 | yes |
| `keystoneTime` | `ReportFight` | 2026-09-03 | yes |
| `keystoneBonus` | `ReportFight` | 2026-09-03 | yes |
| `countReached` | `ReportFight` | 2026-09-03 | yes |
| `countRequired` | `ReportFight` | 2026-09-03 | yes |
| `npcCountMap` | `ReportFight` | 2026-09-03 | yes |
| `rating` | `ReportFight` | 2026-09-03 | no |
| `difficulty` | `ReportFight` | 2026-09-14 | yes |
| `size` | `ReportFight` | 2026-09-14 | yes |
| `fightPercentage` | `ReportFight` | 2026-09-14 | yes |
| `friendlyPlayers` | `ReportFight` | 2026-09-04 | yes |
| `friendlySpecs` | `ReportFight` | 2026-09-04 | yes |
| `friendlyItemLevels` | `ReportFight` | 2026-09-04 | yes |
| `dungeonPulls` | `ReportFight` | 2026-09-03 | yes |
| `encounterID` | `ReportDungeonPull` | 2026-09-03 | yes |
| `enemyNPCs` | `ReportDungeonPull` | 2026-09-03 | yes |
| `gameID` | `ReportDungeonPull.enemyNPCs` | 2026-09-03 | yes |
| `masterData` | `Report` | 2026-09-03 | yes |
| `icon` | `ReportAbility` | 2026-09-09 | yes |
| `allowUnlisted` | `reportData.report` argument | 2026-09-03 | yes |
| `rateLimitData` | `Query` | 2026-09-04 | yes |
| `limitPerHour` | `RateLimitData` | 2026-09-04 | yes |
| `pointsSpentThisHour` | `RateLimitData` | 2026-09-04 | yes |
| `pointsResetIn` | `RateLimitData` | 2026-09-04 | yes |
| `gameData` | `Query` | 2026-09-06 | yes |
| `affixes` | `GameData` | 2026-09-06 | yes |
| `characterRankings` | `worldData.encounter` | 2026-09-03 | yes |
| `fightRankings` | `worldData.encounter` | 2026-09-03 | yes |
| `fightIDs` | `table` argument | 2026-09-05 | yes |
| `hostilityType` | `table` argument | 2026-09-05 | yes |
| `sourceID` | `table` argument | 2026-09-05 | yes |
| `targetID` | `table` argument | 2026-09-05 | yes |
| `targetID` | `events` argument | 2026-09-07 | yes |
| `includeResources` | `events` argument | 2026-09-07 | yes |
| `filterExpression` | `events` argument | 2026-09-07 | yes |
| `graph` | `Report` | 2026-09-12 | yes |
| `viewBy` | `graph` and `table` argument | 2026-09-12 | yes |
| `petOwner` | `ReportActor` | 2026-09-12 | yes |
| `playerDetails` | `Report` | 2026-09-14 | yes |
| `includeCombatantInfo` | `playerDetails` argument | 2026-09-14 | yes |
| `bossPercentage` | `ReportFight` | 2026-09-16 | yes |
| `lastPhase` | `ReportFight` | 2026-09-16 | yes |
| `lastPhaseAsAbsoluteIndex` | `ReportFight` | 2026-09-16 | yes |
| `lastPhaseIsIntermission` | `ReportFight` | 2026-09-16 | yes |
| `phaseTransitions` | `ReportFight` | 2026-09-16 | yes |
| `wipeCalledTime` | `ReportFight` | 2026-09-16 | no |
| `inProgress` | `ReportFight` | 2026-12-25 | yes |
| `phases` | `Report` | 2026-09-16 | yes |
| `separatesWipes` | `EncounterPhases` | 2026-09-16 | yes |
| `killerID` | `Deaths event` | 2026-09-16 | no |
| `characterData` | `Query` | 2026-10-14 | yes |
| `serverSlug` | `characterData.character` argument | 2026-10-14 | yes |
| `serverRegion` | `characterData.character` argument | 2026-10-14 | yes |
| `hidden` | `Character` | 2026-10-14 | yes |
| `encounterRankings` | `Character` | 2026-10-14 | yes |
| `zoneRankings` | `Character` | 2026-10-14 | no |
| `recentReports` | `Character` | 2026-10-14 | no |
| `difficulties` | `Zone` | 2026-10-14 | yes |
| `encounters` | `Zone` | 2026-10-14 | yes |
| `zone` | `Encounter` | 2026-12-19 | yes |
| `brackets` | `Zone` | 2026-12-21 | yes |
| `bucket` | `Zone.brackets` | 2026-12-21 | yes |
| `partitions` | `Zone` | 2026-12-19 | yes |
| `bracket` | `fightRankings` argument, a raid board's item-level bracket | 2026-12-21 | yes |
| `zoneID` | `reportData.reports` argument | 2026-12-29 | yes |
| `has_more_pages` | `ReportPagination` | 2026-12-29 | yes |
| `current_page` | `ReportPagination` | 2026-12-29 | yes |
| `last_page` | `ReportPagination`, -1 in a zone's list | 2026-12-29 | no |
| `boundingBox` | `ReportFight` | 2026-12-29 | no |
| `gameZone` | `ReportFight` | 2026-12-29 | no |

`tests/test_skills.py` holds this table against `src/wowperf/adapters/wcl/queries.py`. When it
rejects a row, correct the row rather than the test: the table is a claim about the code, and the
code wins.

**The table is the machine-checked subset, not the whole vocabulary.** It holds the fields a test
can assert by name in both directions, which is why it stays short. The prose names more, here and in `references/` —
arguments, nested fields and response keys such as `kill`, `startTime`, `endTime`, `x`/`y`,
`actors`, `bands`, `totalUptime`, `totalUses` and `totalTime` — each under its own verification
date, and those dates bind exactly as the table's do. A field documented in prose is documented.
`queries.py` also uses fields this reference names nowhere: `talentImportCode`,
`abilities`, `subType`, `nextPageTimestamp` and `owner` (surveyed 2026-09-05 against `queries.py`;
in use, but not verified against the live schema here).

## The endpoint and auth

Verified 2026-09-03 against the Warcraft Logs GraphQL schema and the official OAuth
documentation.

- **Endpoint:** `https://www.warcraftlogs.com/api/v2/client` (single POST GraphQL).
- **Auth:** OAuth2 client credentials. Token URI `https://www.warcraftlogs.com/oauth/token`,
  HTTP Basic with `client_id` as user and `client_secret` as password. Clients are created
  at `https://www.warcraftlogs.com/api/clients/`.
- **Client credentials read public reports only.** Unlisted reports work through
  `reportData.report(code:, allowUnlisted: true)` when the code is known. Private reports
  require the authorization-code flow, which this project does not implement.

## Terms of service

Read 2026-09-03 from the RPGLogs API Terms of Service. §5d prohibits scraping, building
databases, and creating permanent copies of content. §2c prohibits using multiple credentials to
multiply quota. On-demand fetching with local caching is normal use; a crawler that builds a
standing corpus of other players' logs is not.

Consequence: we never accumulate a dataset. Every reference run is fetched for one comparison and
cached only as long as it stays useful locally.

**Scoped 2026-12-19.** The consequence above binds the core commands. `wowperf lab` keeps our own
raid nights and a sample of other guilds' kills in a local store, by the repository owner's decision
of 2026-12-19. `wowperf lab purge` removes what is other guilds' from it
(`docs/plans/2026-12-19-raid-lab-design.md` §7.6). By their decision of 2026-12-28 `wowperf lab export`
shares them with the raid's officers alone, in a private bucket, and the purge takes them back from
it (`docs/plans/2026-12-28-lab-shared-base-design.md` §6). By that of 2026-12-30 the officers may send
theirs there too (`docs/plans/2026-12-30-lab-several-exporters-design.md`). `wowperf keys` keeps a
player's own keys, a guest's, and those of the players a character is compared with, on the machine
alone, by their decision of the same day, and `wowperf keys purge` removes a guest or those players
(`docs/plans/2026-12-30-mplus-keys-base-design.md` §9). §2c binds all: each person
fetches with one API client, their own, never several credentials.

## Corrections to widespread errors

Two mistakes appear in current blog posts and would corrupt the design if inherited. Both
corrected 2026-09-03 against the schema.

- **rDPS, aDPS, nDPS and cDPS do not exist in World of Warcraft.** The schema annotates them
  as unique to Final Fantasy XIV. WoW has `dps`, `wdps`, `playerscore`, `hps`, `tankhps`, and
  `playerspeed`.
- **Warcraft Logs computes "Activity" from damage events, not cast events.** Damage-over-time
  ticks therefore mask real downtime. Honest cast-based uptime has to be counted from successful
  casts instead, and this project counts them from the API's own cast events rather than from a
  raw combat log it never reads: `events(dataType: Casts)`, keeping the events whose `type` is
  `"cast"`. Checked 2026-09-05 against `src/wowperf/adapters/wcl/queries.py` and
  `src/wowperf/adapters/wcl/ingest.py`. Whether those correspond exactly to the client's
  `SPELL_CAST_SUCCESS` lines is the community reading, unverified here; nothing in this project
  depends on it.
