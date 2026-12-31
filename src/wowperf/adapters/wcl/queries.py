# ABOUTME: GraphQL query text for the Warcraft Logs v2 client API, and the quota-block splice.
# ABOUTME: Every field here is verified against the published schema; do not add unverified ones.

import re
from collections.abc import Sequence

RATE_LIMIT_QUERY = """
query RateLimit {
  rateLimitData {
    limitPerHour
    pointsSpentThisHour
    pointsResetIn
  }
}
"""

QUOTA_BLOCK = "rateLimitData { limitPerHour pointsSpentThisHour pointsResetIn }"

# A named operation, with or without a variable list, up to the brace opening its
# top-level selection set. Every query here is named; an anonymous one is left
# alone rather than guessed at. The header must open its own line, so that a
# comment reading `# query Foo {` is not mistaken for the operation itself.
_OPERATION_HEADER = re.compile(r"^[ \t]*query\s+(\w+)\s*(?:\([^)]*\))?\s*\{", re.MULTILINE)


def operation_name(query: str) -> str | None:
    """The name of the operation, or None where this is not a shape we recognise.

    One pattern names the operation and finds where the quota block goes, so a
    recorded cost can never be filed under a different name from the one whose
    query carried the block.
    """
    header = _OPERATION_HEADER.search(query)
    return header.group(1) if header else None


def with_rate_limit(query: str) -> str:
    """The same query, selecting the quota block first, so it reports its own cost.

    `rateLimitData` is a top-level `Query` field, and asking for it alongside the
    real work is free: two queries cost 3.01 points with the block and 3.01
    without, measured 2026-09-08. A query that already selects it, or whose shape
    this does not recognise, goes out unchanged — instrumentation must never be
    the reason a query stops working.
    """
    if "rateLimitData" in query:
        return query
    header = _OPERATION_HEADER.search(query)
    if header is None:
        return query
    return f"{query[: header.end()]}\n  {QUOTA_BLOCK}{query[header.end() :]}"


# Argument-free and game-wide, so one cached response serves every run.
AFFIXES_QUERY = """
query Affixes {
  gameData {
    affixes { id name }
  }
}
"""

FIGHTS_QUERY = """
query Fights($code: String!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      code
      title
      startTime
      endTime
      owner { name }
      phases { encounterID separatesWipes phases { id name isIntermission } }
      fights(translate: true) {
        id
        name
        encounterID
        startTime
        endTime
        kill
        difficulty
        size
        fightPercentage
        bossPercentage
        lastPhase
        lastPhaseAsAbsoluteIndex
        lastPhaseIsIntermission
        phaseTransitions { id startTime }
        keystoneLevel
        keystoneAffixes
        keystoneTime
        keystoneBonus
        countReached
        countRequired
        npcCountMap
        friendlyPlayers
        friendlySpecs
        friendlyItemLevels
        enemyNPCs { id gameID }
        dungeonPulls {
          id
          name
          encounterID
          startTime
          endTime
          kill
          x
          y
          enemyNPCs { id gameID }
        }
      }
      masterData(translate: true) {
        actors(type: "Player") { id name subType server }
      }
    }
  }
}
"""

DEATHS_QUERY = """
query Deaths($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Deaths
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# `includeResources` attaches the caster's own hitPoints and maxHitPoints to most
# casts, not all: 9259 of 10716 rows of one Mythic+ run carried both and 1457
# neither (2026-09-07). It is a health reading checked as the player's own and the
# one every health sample is built from; the hits they take, asked for with the
# same flag, carried both on all 7000 `resourceActor: 2` rows of one raid pull
# (2026-12-19) against 1 of 22 hits on a Mythic+ run (2026-09-06), and whether
# that health is the victim's was not checked. See the wcl-api skill, "The event
# stream, probed for a death recap", and "Positions, and what the resource flag
# adds".
CASTS_QUERY = """
query Casts($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Casts
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        includeResources: true
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

ABILITIES_QUERY = """
query Abilities($code: String!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      masterData(translate: true) {
        abilities { gameID name icon }
      }
    }
  }
}
"""

ENEMY_CASTS_QUERY = """
query EnemyCasts($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Casts
        hostilityType: Enemies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# The same stream with the resource flag: the raid lab reads it for where each enemy
# stood as its cast ended, and which way it faced, on the rows whose `resourceActor` is
# 1. A query of its own, since the lab finds an answer on disk by its query's text: the
# flag added above would lose every enemy cast already read. `.claude/skills/wcl-api/
# references/events.md`, "Positions, and what the resource flag adds", records the
# measurement.
ENEMY_CAST_POSITIONS_QUERY = """
query EnemyCastPositions($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Casts
        hostilityType: Enemies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        includeResources: true
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# Every debuff the group put on enemies, each row naming its caster. The table
# endpoint cannot be scoped to one caster; this stream can (wcl-api skill, "The
# debuff event stream does name the caster", verified 2026-10-07). About one
# point per 10,000-row page.
ENEMY_DEBUFFS_QUERY = """
query EnemyDebuffs($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Debuffs
        hostilityType: Enemies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# Every buff on our side, each row naming who gave it and who holds it: a raid lab stream,
# read beside `ENEMY_DEBUFFS_QUERY` over each pull's whole window, on our pulls and on the
# kills of other guilds. Unfiltered: whether a filter can narrow it by source was not tried.
# The text of both is part of the raw store's key: a change to either is a new request for
# every pull. One Mythic pull of 282 s held 50,739 rows in 6 pages, and one kill of 591 s
# 104,347 in 11 (wcl-api skill, "The buff stream and the enemy-debuff stream on a 20-player
# pull", measured 2026-12-25).
PLAYER_BUFFS_QUERY = """
query PlayerBuffs($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Buffs
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# Every buff on the enemies, a shield or an enrage: a raid lab stream, fetched on demand by
# `lab enemies` alone. A page of 38 rows on one kill (wcl-api skill, "The buff stream and the
# enemy-debuff stream on a 20-player pull", measured 2026-12-29).
ENEMY_BUFFS_QUERY = """
query EnemyBuffs($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Buffs
        hostilityType: Enemies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# The debuffs the players took, of the abilities `$filter` names: a raid lab stream, asked
# for by the mechanics that name abilities to follow (`src/wowperf/lab/mechanics/`). The
# text is part of the raw store's key: a change to it is a new request for every pull.
# The filter is the API's own `filterExpression`, so a pull pays for the few events it
# names rather than every debuff the raid took (wcl-api skill, "The players' debuffs,
# filtered by ability"). As a variable, the filter is part of the raw store's key.
PLAYER_DEBUFFS_QUERY = """
query PlayerDebuffs(
  $code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!, $filter: String!
) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Debuffs
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        filterExpression: $filter
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

INTERRUPTS_QUERY = """
query Interrupts($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Interrupts
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

ENEMY_DEATHS_QUERY = """
query EnemyDeaths($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Deaths
        hostilityType: Enemies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# Every hit our side dealt in a window, as events: the raid lab reads each add's first hit,
# and the damage by target and phase, from it. A target's damage is `amount` plus `absorbed`
# over the rows without `subtractsFromSupportedActor`. `.claude/skills/wcl-api/SKILL.md`,
# "What the damage-done stream sums to, and where the tables fall short", records the
# measurement.
DAMAGE_DONE_QUERY = """
query DamageDone($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: DamageDone
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# The same stream with the resource flag, which places the target of each hit: the raid lab
# asks a pull it fetches whole for this one, and reads the one above where a pull fetched
# before holds it. The flag changes no row and costs nothing more, measured on one kill on
# 2026-12-29. A query of its own, since the lab finds an answer on disk by its query's text.
# `.claude/skills/wcl-api/references/events.md`, "Positions, and what the resource flag adds",
# records the measurement.
DAMAGE_DONE_PLACES_QUERY = """
query DamageDonePlaces($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: DamageDone
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        includeResources: true
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

DAMAGE_TAKEN_QUERY = """
query DamageTaken($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: DamageTaken
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# The same stream with the resource flag: the raid lab reads it for where each
# victim stood, on the rows whose `resourceActor` is 2. `.claude/skills/wcl-api/
# SKILL.md`, "Positions, and what the resource flag adds", records the measurement.
DAMAGE_TAKEN_POSITIONS_QUERY = """
query DamageTakenPositions($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: DamageTaken
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        includeResources: true
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# Pre-aggregated, so this is one call rather than an unknown number of event
# pages: `events(dataType: DamageDone)` returns at most 10000 rows a page and
# this fight alone logs 8804 damage-taken events. `graph` also folds a pet's
# damage into its owner, which `events` does not -- see the wcl-api skill,
# measured 2026-09-12. Its numbers are a rate; `build_damage_done` converts.
DAMAGE_DONE_GRAPH_QUERY = """
query DamageDoneGraph($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      graph(
        dataType: DamageDone
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
      )
    }
  }
}
"""

# Every enemy actor of a report, with the flag that tells a boss from an add:
# `subType` reads "Boss", "NPC" or "Unknown". `translate: true` is required
# because `find_bosses` compares an actor's `name` against
# `Encounter.boss_name`, which comes from `fights(translate: true)` -- see the
# wcl-api skill, "A damage graph can be scoped to the boss...", 2026-09-27.
NPC_ACTORS_QUERY = """
query NpcActors($code: String!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      masterData(translate: true) {
        actors(type: "NPC") { id gameID name subType }
      }
    }
  }
}
"""

# One reference kill's own fight window, enemy roster and player roster, so
# its boss actor can be found by game id rather than assumed to share ours,
# and its per-player boss damage can be split by class and spec.
#
# The roster rides in this lookup for the per-player comparison, priced 2.00
# points against 1.00 without it (wcl-api skill, "A reference kill's roster
# costs one point more, read in the same lookup", 2026-09-28). `friendlySpecs`
# names the spec only, so the class comes from the player actors' `subType`,
# which span the whole report and are a lookup, never the roster.
REFERENCE_FIGHT_QUERY = """
query ReferenceFight($code: String!, $fightId: Int!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      fights(fightIDs: [$fightId]) {
        id
        startTime
        endTime
        enemyNPCs { id gameID }
        friendlyPlayers
        friendlySpecs
      }
      masterData(translate: true) {
        actors(type: "Player") { id subType }
      }
    }
  }
}
"""

# The damage-done graph scoped to one enemy actor with `targetID`, so the
# curve is the boss's own rather than the whole fight's. See the wcl-api
# skill, "A damage graph can be scoped to the boss...", 2026-09-27.
BOSS_DAMAGE_GRAPH_QUERY = """
query BossDamageGraph(
  $code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!, $targetId: Int!
) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      graph(
        dataType: DamageDone
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        targetID: $targetId
      )
    }
  }
}
"""

# Issued once per death, bounded to one actor and a few seconds, so it returns
# a handful of rows. Scoping by `targetID` is what keeps a ten-death run from
# paying for ten full streams; the healing stream honours that scoping.
HEALING_QUERY = """
query Healing(
  $code: String!, $fightId: Int!, $actorId: Int!, $startTime: Float!, $endTime: Float!
) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Healing
        fightIDs: [$fightId]
        targetID: $actorId
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# `resurrect` events live only in the All stream: there is no Resurrects data
# type. That stream ignores `targetID`, so it is narrowed by a server-side
# filter on the event type instead, and asked once for the whole fight rather
# than once per death.
RESURRECTS_QUERY = """
query Resurrects(
  $code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!
) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: All
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        filterExpression: "type = 'resurrect'"
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

# The fight list the raid lab looks at every few seconds while a report is being logged: which
# pulls there are, over which window, and whether each is still being uploaded. A query of its
# own, because the lab's raw store serves an answer only to its exact text: a field added to
# `FIGHTS_QUERY` would have every stored report asked for again.
LIVE_FIGHTS_QUERY = """
query LiveFights($code: String!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      fights {
        id
        encounterID
        keystoneLevel
        startTime
        endTime
        inProgress
      }
    }
  }
}
"""

# Every actor in the report, untyped, so a pet or a mechanic modelled as a
# hostile pet resolves too. `name`, `type` and `subType` let `find_bosses` read
# a boss off a key's own pulls, and `petOwner` folds a pet's debuffs into its
# owner's (wcl-api skill, "The debuff event stream does name the caster",
# 2026-10-07). `translate: true` for the reason `NPC_ACTORS_QUERY` gives.
ACTORS_QUERY = """
query Actors($code: String!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      masterData(translate: true) {
        actors { id gameID name type subType petOwner }
      }
    }
  }
}
"""

# Rankings take `bracket`, not a keystone level: bracket 15 returns +16 runs.
# `size` is the group size and not a page size — only 5 is valid for a dungeon,
# and omitting it returns the same rows — so neither query passes it.
FIGHT_RANKINGS_QUERY = """
query FightRankings($encounterId: Int!, $bracket: Int!, $page: Int!) {
  worldData {
    encounter(id: $encounterId) {
      id
      name
      fightRankings(metric: speed, bracket: $bracket, page: $page)
    }
  }
}
"""

CHARACTER_RANKINGS_QUERY = """
query CharacterRankings(
  $encounterId: Int!, $bracket: Int!, $page: Int!, $className: String!, $specName: String!
) {
  worldData {
    encounter(id: $encounterId) {
      id
      name
      characterRankings(
        metric: playerscore
        bracket: $bracket
        page: $page
        className: $className
        specName: $specName
      )
    }
  }
}
"""

# The score board the base of keys draws its samples from, in one region or, with a null
# `serverRegion`, in the world. `LogsOnly` leaves out the rows with no public log, which are 11 to
# 44 in 100: the 20 pages a board answers then reach further down. Measured 2026-12-30.
SCORE_BOARD_QUERY = """
query ScoreBoard(
  $encounterId: Int!, $bracket: Int!, $page: Int!, $className: String!, $specName: String!,
  $serverRegion: String
) {
  worldData {
    encounter(id: $encounterId) {
      id
      name
      characterRankings(
        metric: playerscore
        leaderboard: LogsOnly
        bracket: $bracket
        page: $page
        className: $className
        specName: $specName
        serverRegion: $serverRegion
      )
    }
  }
}
"""

# `execution` rather than `speed`. Measured 2026-09-14: `default` and `speed`
# return byte-identical row sets with deaths ranging 0 to 20, while `execution`
# is a separate board overlapping them on 7 of 50 rows with deaths ranging 0 to
# 1. A near-deathless kill is the better reference for what a raid handling the
# boss cleanly actually took. Its durations run 60 to 100 seconds longer, which
# a per-minute rate normalises away.
ENCOUNTER_KILL_RANKINGS_QUERY = """
query EncounterKillRankings(
  $encounterId: Int!, $difficulty: Int!, $partition: Int!, $page: Int!
) {
  worldData {
    encounter(id: $encounterId) {
      id
      name
      fightRankings(
        metric: execution
        difficulty: $difficulty
        partition: $partition
        page: $page
      )
    }
  }
}
"""

# The raid lab's kill board: the `speed` board of one item-level `bracket`, at one
# difficulty and partition. Measured 2026-12-21 (design
# `2026-12-21-lab-references-design.md` section 3): a board answers 20 pages at most, page 21
# answering an error inside the rankings JSON; a Mythic row carries no `size`; and
# `bracketData` is the raid's mean item level on the kill.
KILL_BOARD_QUERY = """
query KillBoard(
  $encounterId: Int!, $difficulty: Int!, $partition: Int!, $bracket: Int!, $page: Int!
) {
  worldData {
    encounter(id: $encounterId) {
      id
      name
      fightRankings(
        metric: speed
        difficulty: $difficulty
        partition: $partition
        bracket: $bracket
        page: $page
      )
    }
  }
}
"""

# `metric` is a variable because this plan draws both `dps` and `bossdps`. The
# boards are not a reordering of each other -- measured 2026-09-14, their top
# rows are different reports entirely -- so both are drawn and the reference
# reports are fetched from the `dps` board alone. 100 rows, 0.0 points.
RAID_CHARACTER_RANKINGS_QUERY = """
query RaidCharacterRankings(
  $encounterId: Int!, $difficulty: Int!, $partition: Int!, $page: Int!,
  $className: String!, $specName: String!, $metric: CharacterRankingMetricType!
) {
  worldData {
    encounter(id: $encounterId) {
      id
      name
      characterRankings(
        metric: $metric
        difficulty: $difficulty
        partition: $partition
        page: $page
        className: $className
        specName: $specName
      )
    }
  }
}
"""

# `playerMetric` is a variable rather than a literal because this plan reports
# `dps` and `bossdps` side by side: measured 2026-09-14, the same tank read
# 59991.46 under one and 44818.48 under the other, and a reader given one figure
# cannot tell which. Costs 2.00 points, whatever the roster's size.
REPORT_RANKINGS_QUERY = """
query ReportRankings($code: String!, $fightId: Int!, $metric: ReportRankingMetricType!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      rankings(fightIDs: [$fightId], playerMetric: $metric)
    }
  }
}
"""


# `Buffs` with targetID is what the player carried. The matching enemy-debuff
# table is not asked for: nothing narrows it to one caster, so every row it returns
# belongs to the whole group — see `.claude/skills/wcl-api/SKILL.md`, "The debuff
# half cannot be scoped to one caster", for the arguments measured. What a player
# kept up on enemies comes from `ENEMY_DEBUFFS_QUERY` above instead. The selection
# is aliased even though it is now the only one, because
# `ingest.build_player_auras` reads it by that name and says so when it is missing.
AURA_TABLE_QUERY = """
query AuraTable($code: String!, $fightId: Int!, $actorId: Int!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      onSelf: table(fightIDs: [$fightId], dataType: Buffs, targetID: $actorId)
    }
  }
}
"""

# Gear and the secondary stat block for every player in one fight.
#
# `includeCombatantInfo` defaults to false, and a query without it returns
# `combatantInfo: []` — an empty list, not an error — so omitting the flag fails
# silently. Measured 2026-09-14 at 2.00 points; see `.claude/skills/wcl-api/SKILL.md`.
PLAYER_DETAILS_QUERY = """
query PlayerDetails($code: String!, $fightId: Int!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      playerDetails(fightIDs: [$fightId], includeCombatantInfo: true)
    }
  }
}
"""


# `viewBy: Ability` breaks this table down one row per ability rather than one
# row per player. A row's landings are hitCount + tickCount; its damage
# figures are mitigated and are read nowhere -- see `mechanics.AbilityTakenRow`
# and its docstring for why.
#
# `hostilityType` is omitted deliberately. Measured 2026-09-14: omitting it and
# passing `Friendlies` return byte-identical JSON, and `Enemies` returns the
# other side of the fight rather than a filtered version of this one. There is
# no value of it that excludes friendly-sourced abilities; `sources[].type`
# does that, client-side, in `domain/comparison/mechanics.py`.
ABILITY_TAKEN_TABLE_QUERY = """
query AbilityTakenTable($code: String!, $fightId: Int!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      taken: table(fightIDs: [$fightId], dataType: DamageTaken, viewBy: Ability)
    }
  }
}
"""

# `sourceID` scopes a damage-taken table to the victim. Measured 2026-09-14:
# `targetID` selects who dealt the damage instead and returned no rows for a
# player who had taken 26 million. The two are inverted from the reading in
# design 2.5, which its amendment records.
#
# Defined and not yet wired into any adapter or caller: a per-player mechanics
# comparison needs a per-player reference side too, and the sample plan 2
# builds (`MechanicsSample`, from `execution` leaderboard kills) carries each
# reference kill's raid-wide table only, not one per reference player. Scoping
# only our own side would compare one player's landings against a whole
# reference raid's, which is not the same comparison.
ABILITY_TAKEN_TABLE_BY_VICTIM_QUERY = """
query AbilityTakenTableByVictim($code: String!, $fightId: Int!, $actorId: Int!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      taken: table(
        fightIDs: [$fightId]
        dataType: DamageTaken
        viewBy: Ability
        sourceID: $actorId
      )
    }
  }
}
"""


# `sourceID` scopes a damage-done table to one subject, and `viewBy: Target` breaks it into one
# row per target rather than one row per source or per ability. Measured 2026-09-13: this
# sourceID-scoped table cost 0.94 points -- see `.claude/skills/wcl-api/SKILL.md`, "A damage-done
# table split by target names the boss itself". One query per subject, not one unscoped call for
# the whole roster: a Target-viewed table's nested arrays cap at five rows (design's raid-analysis
# amendment, §14 item 6), which is why a twenty-player roster cannot be served by one unscoped call.
DAMAGE_DONE_TARGETS_QUERY = """
query DamageDoneTargets($code: String!, $fightId: Int!, $sourceId: Int!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      targets: table(
        fightIDs: [$fightId]
        dataType: DamageDone
        viewBy: Target
        sourceID: $sourceId
      )
    }
  }
}
"""


# A whole Mythic+ party's damage by ability, in one table: each row's `sources` name who dealt it,
# by name and class, their pets' share included. They stop at five, and a party is five: on a raid
# they would leave players out. Measured 2026-12-30 at 2.17 points, against 1 to 2 for each player
# asked for alone, with the same figures -- see `.claude/skills/wcl-api/references/damage.md`.
DAMAGE_BY_ABILITY_QUERY = """
query DamageByAbility($code: String!, $fightId: Int!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      byAbility: table(fightIDs: [$fightId], dataType: DamageDone, viewBy: Ability)
    }
  }
}
"""


def talents_query(actor_ids: Sequence[int]) -> str:
    """One aliased `talentImportCode` per player.

    `ReportFight.talentImportCode(actorID: Int!)` takes a single actor, so a
    roster needs an alias each. One of two generated queries here, with
    `character_runs_query`; the ids are coerced to `int` so nothing but a
    number ever reaches the string, and sorted so the document is
    byte-identical for a given set of ids regardless of the order the caller
    happened to hold them in — the cache key is
    derived from the query text, so an unstable order would miss the cache.
    """
    fields = "\n".join(
        f"        a{actor_id}: talentImportCode(actorID: {actor_id})"
        for actor_id in sorted(int(actor_id) for actor_id in actor_ids)
    )
    return f"""
query Talents($code: String!, $fightId: Int!) {{
  reportData {{
    report(code: $code, allowUnlisted: true) {{
      fights(fightIDs: [$fightId]) {{
        id
{fields}
      }}
    }}
  }}
}}
"""


# `worldData.zone` names a zone's dungeons and the difficulties it is ranked at.
# A Mythic+ zone lists exactly one, id 10 "Dungeon" (wcl-api skill, "A
# character's ranked runs", 2026-10-14), which is how the character command
# refuses a raid zone before it reads anything else.
ZONE_QUERY = """
query Zone($zoneId: Int!) {
  worldData {
    zone(id: $zoneId) {
      id
      name
      expansion { id name }
      difficulties { id name }
      encounters { id name }
    }
  }
}
"""

# Every zone the site lists, each with its bosses. It leaves out those not open yet, which
# `zone(id:)` answers (wcl-api skill, "Every zone and its bosses come from `worldData.zones`").
ZONES_QUERY = """
query Zones {
  worldData {
    zones {
      id
      name
      expansion { id name }
      difficulties { id name }
      encounters { id name }
    }
  }
}
"""

# A boss's zone, as the raid lab's kill board reads it: its item-level brackets, measured
# 2026-12-21 (zone 53 read min 272, max 344, bucket 3, type "Item Level"), and its
# partitions, one of them the default, measured 2026-12-19 (wcl-api skill, "A partition
# names its patch, on this zone").
ENCOUNTER_ZONE_QUERY = """
query EncounterZone($encounterId: Int!) {
  worldData {
    encounter(id: $encounterId) {
      id
      zone {
        id
        brackets { min max bucket type }
        partitions { id name default }
      }
    }
  }
}
"""


# A boss's name and its zone's, for a command that is given an encounter id typed by hand
# (wcl-api skill, "A zone's public reports are listed with their pulls of one boss").
ENCOUNTER_NAME_QUERY = """
query EncounterName($encounterId: Int!) {
  worldData {
    encounter(id: $encounterId) {
      id
      name
      zone { id name }
    }
  }
}
"""


def zone_reports_query(*, difficulty: bool) -> str:
    """One page of a zone's public reports, each with its pulls of one boss, at one difficulty
    where `difficulty` says so.

    Nothing here names who logged a report or who played in it: no guild, no owner, no server
    and no player is asked for, so none can be kept or printed. The difficulty is an argument
    of the text itself rather than a variable left null, since what the API makes of a null
    one was not measured (wcl-api skill, "A zone's public reports are listed with their pulls
    of one boss").
    """
    declared = ", $difficulty: Int!" if difficulty else ""
    passed = ", difficulty: $difficulty" if difficulty else ""
    return f"""
query ZoneReports($zoneId: Int!, $encounterId: Int!, $limit: Int!, $page: Int!{declared}) {{
  reportData {{
    reports(zoneID: $zoneId, limit: $limit, page: $page) {{
      data {{
        code
        startTime
        fights(encounterID: $encounterId{passed}) {{
          id
          difficulty
          kill
          size
          startTime
          endTime
          fightPercentage
        }}
      }}
      has_more_pages
      current_page
    }}
  }}
}}
"""


CHARACTER_KILLS_QUERY = """
query CharacterKills(
  $name: String!, $serverSlug: String!, $serverRegion: String!,
  $encounterId: Int!, $difficulty: Int!
) {
  worldData {
    encounter(id: $encounterId) {
      id
      name
    }
  }
  characterData {
    character(name: $name, serverSlug: $serverSlug, serverRegion: $serverRegion) {
      id
      hidden
      kills: encounterRankings(
        encounterID: $encounterId, difficulty: $difficulty, partition: -1
      )
    }
  }
}
"""
"""Every kill of one raid boss ranked for a character. Left out, the difficulty would be the
highest one they have and the partition the latest, so a kill of an earlier patch would be missing
without a word: -1 asks for every partition (wcl-api skill, "A character's raid kills are all in
`encounterRankings`")."""


def character_runs_query(encounter_ids: Sequence[int]) -> str:
    """One aliased `encounterRankings` per dungeon, for one character.

    `Character.encounterRankings(encounterID:)` takes one encounter, so a zone's
    dungeons need an alias each, as `talents_query` gives each roster member
    one. The ids are coerced to `int` and sorted for the reason
    `talents_query` gives: the cache key is the query text.
    """
    fields = "\n".join(
        f"      e{encounter_id}: encounterRankings(encounterID: {encounter_id})"
        for encounter_id in sorted(int(encounter_id) for encounter_id in encounter_ids)
    )
    return f"""
query CharacterRuns($name: String!, $serverSlug: String!, $serverRegion: String!) {{
  characterData {{
    character(name: $name, serverSlug: $serverSlug, serverRegion: $serverRegion) {{
      id
      hidden
{fields}
    }}
  }}
}}
"""
