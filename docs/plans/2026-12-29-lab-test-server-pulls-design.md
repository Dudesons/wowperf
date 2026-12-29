# Reading a pull of a boss on the test server, before it has a kill board

**Status:** asked for by the owner on 2026-12-29, who approved its three parts as a list and left their shape to this
design. Every figure of section 2 was read live that day.

**Amends:** nothing. `lab provision` gains options and keeps what it does without them.

## 1. What is wrong today

A raid is on the test server for weeks before it opens. Its rooms do not change after that, and the raid's strategies
are drawn on those rooms: where the boss stands, where its adds come out, how wide the room is. The lab places players
and enemies from a log, so one pull of a public test would give all three.

Nothing in the lab reaches such a pull today.

- **`lab references` reads a kill board**, and a test zone has none (section 2).
- **`lab provision` takes a report's code**, and no command says which reports hold the boss. The site's own list is
  behind a challenge a script does not pass, and is read by hand.
- **`lab provision` files whatever it reads as one of our nights.** A test report of another guild then moves "our
  latest night", which `lab references` starts from, and leaves with `lab export` as ours.
- **`lab provision` cannot say what it would spend** before it spends it, where every other command that reads other
  guilds' logs can.

Done when a boss's encounter id on the test server leads to its public pulls, and one of them can be read as another
guild's pull, at a cost stated first.

## 2. Measured on 2026-12-29

Zone 60, "The Worldcore (PTR)", and its first boss, encounter 53540.

- **`reportData.reports(zoneID: 60, limit:, page:)` answers with no guild and no user named.** Its rows are public
  reports of the zone. `total` and `last_page` are -1: only `has_more_pages` says whether to go on. The rows are not in
  the order of their dates.
- **`fights(encounterID:)` can be asked inside each row.** 20 reports with their pulls of the boss cost 20 points, a
  point a report; the same page without the pulls cost a tenth of a point. 13 of the 20 held the boss, 18 pulls in all.
- **Two of the 20 were the same night logged twice**: the same three pulls, to the second, under two codes.
- **`worldData.encounter(id: 53540).fightRankings` answers `{"error": "Invalid raid zone specified."}`.** There is no
  board to draw from, so `lab references` cannot be the door.
- **`ReportFight` has `boundingBox` (`minX`, `maxX`, `minY`, `maxY`), `maps` and `gameZone`.** Not read here: the places
  of a pull's players and enemies say more than their bounding box.

`Report.fights` takes `difficulty`, `encounterID`, `fightIDs`, `killType` and `translate`, read from the schema.

## 3. `wowperf lab reports`

`wowperf lab reports <encounter> [--difficulty N] [--count N] [--max-points N] [--ask] [--json] [--reserve F]`

It prints the public pulls of one boss, newest report first, one line a pull: the report's code, the fight's id, the
day, the difficulty, the raid's size, a kill or the share of life left, and its length. Under them, the
`lab provision` line that reads the first kill listed.

- **The zone comes from the boss**, by `worldData.encounter(id:)`, as everywhere in the lab. The boss's name and its
  zone's are printed first, since an id is typed by hand.
- **`--count`** is how many reports holding the boss to list, 5 by default. Pages are read until that many are found,
  the zone has no more, or the points are spent.
- **`--max-points`** caps what the listing spends, 40 by default: at a point a report, two pages of twenty.
- **`--ask`** reads the boss's name and zone alone, and says what a page costs.
- **`--difficulty`** asks the API for those pulls alone.
- **A night logged twice is listed once**: two reports whose pulls of the boss start at the same seconds and last the
  same are one night, and the first code read stands for both.
- **No guild, server, owner or player is asked for**, so none can be printed.
- **Nothing is cached.** A list of other guilds' reports is read when it is needed and kept nowhere, and public tests
  add reports by the hour.

It is a command of the lab, not of the core: it lists other guilds' logs, which only the lab may hold
(`CLAUDE.md`, "The lab component").

## 4. `lab provision` for a pull that is not ours

Three options, each doing nothing when absent.

- **`--others`** files the report on the other guilds' side: the light profile, no mechanic's tables, and a place among
  what `lab purge` removes. `--fight` is then required. Without it the command would read every boss pull of a
  stranger's night; with it, it reads what was asked.
- **`--ask`** says how many pulls would be read and what they would cost at the profile's measured rate, and reads
  nothing but the report's fight list.
- **`--max-points N`** stops before a pull whose estimate would pass `N`, as `lab references` does.

`provision_report` already takes `side="others"`; the command never passed it.

**What it does not do.** A pull read with `--others` is no reference kill: the pages choose kills of the same boss, and
a test server's boss has its own encounter id, 50,000 above the live one. It is there for `lab query`, and for
`lab enemies`, which takes any report already here.

## 5. RPGLogs' terms

§5d forbids building a database of other players' logs. The lab holds a sample of other guilds' kills by the owner's
decision of 2026-12-19, removed by `lab purge`. This design adds pulls to that same store, one at a time and named by
hand; the listing stores nothing. `lab purge --boss` removes them as any other.

## 6. Tests

Offline, on synthetic answers:

- the listing: pages read until `--count` reports hold the boss; a zone with no more pages; the cap of `--max-points`
  reached; `--difficulty` sent to the API; a night logged twice listed once; newest first; no field of a guild, an owner
  or a player in the query; `--ask` sending the one request; `--json`;
- `lab provision --others`: refused without `--fight` before any request; the report filed under others and loaded as
  theirs; nothing of it counted among our nights;
- `--ask`: no pull read, the estimate printed; `--max-points`: the pull that would pass it is not read.

Live, with the owner's word: the listing for 53540, then one kill of it read with `--others`, its cost, and the count
of rows `positions` and `enemy_positions` hold for it.

## 7. Not in scope

- `boundingBox`, `maps` and `gameZone`.
- A filter by raid size or by date: the list is short and read by a person.
- A test server's pulls on a page of the lab.
- Telling a test server's zone from a live one: the owner gives the encounter id, and `wowperf zones` names both.
