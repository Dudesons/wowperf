# Reading a pull of a boss on the test server, before it has a kill board

**Status:** asked for by the owner on 2026-12-29, who approved its three parts as a list and left their shape to this
design. Every figure of section 2 was read live that day. Built the same day, offline; section 8 says what building it
settled and where it corrected this text. Run live that evening, which corrected one rule (section 8, "Seen live").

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
- **Two of the 20 were the same night logged twice**: the same three pulls under two codes, as long to 50 ms, and each
  9.7 s later by one logger's clock than by the other's.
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
- **`--max-points`** caps what the listing's pages cost at their estimate, 20 points each: 40 by default, two pages
  of twenty reports, and never under 20 (section 8).
- **`--ask`** reads the boss's name and zone alone, and says what a page costs.
- **`--difficulty`** asks the API for those pulls alone.
- **A night logged twice is listed once**: two reports whose pulls of the boss last the same, and are all later in one
  than in the other by the same few seconds, are one night, and the first code read stands for both (section 8).
- **No guild, server, owner or player is asked for**, so none can be printed.
- **Nothing is cached.** A list of other guilds' reports is read when it is needed and kept nowhere, and public tests
  add reports by the hour.

It is a command of the lab, not of the core: it lists other guilds' logs, which only the lab may hold
(`CLAUDE.md`, "The lab component").

## 4. `lab provision` for a pull that is not ours

Three options, each doing nothing when absent.

- **`--others`** files the report on the other guilds' side: the light profile, no mechanic's tables, and a place among
  what `lab purge` removes. A fight is then required, by `--fight` or in the report's address. Without it the
  command would read every boss pull of a stranger's night; with it, it reads what was asked.
- **`--ask`** says how many pulls would be read and what they would cost at the profile's measured rate, and reads
  nothing but the report's fight list.
- **`--max-points N`** leaves out a pull whose estimate would pass `N`, and goes on to the next (section 8).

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

## 8. What its plans settled

No plan file was written: the work was one sitting, test first. What the design left open, or had wrong.

**The listing**

- **`--max-points` counts pages at their estimate, and not what the run read as spent.** The lab's ceiling
  (`ceiling.py`) keeps 8 points in hand, twice the dearest request on record, because a request's cost is known only
  from the next answer. A page of the list costs 20: under that rule one page could pass any ceiling by 12. So the
  listing reads a page only while `pages × 20` stays within `--max-points`, which must be at least 20. The boss's own
  lookup and the two quota readings, about 2 points, are outside it. Section 3 said "caps what the listing spends".
- **A page is 20 reports**, the size measured. A larger one was not tried.
- **`--difficulty` is written into the request only when given.** What a null `difficulty` beside `encounterID` answers
  was not measured.
- **Two reports are one night when they hold as many pulls of the boss, each lasting the same to a second, and all of
  them later in one report than in the other by the same time, to a second and under a minute.** A pull's start is its
  report's start plus its own. The first code read stands, and a twin does not count toward `--count`. The rule first
  asked each pull to start within a second of its twin, and the first live listing printed one night twice: its two
  loggers' clocks were 9.7 s apart, on every pull, and its lengths agreed to 50 ms.
- **The newest `--count` reports of all those found are kept**, since a page is in no order of date: a page can find
  more than `--count`, and the oldest are dropped.
- **A pull's day is its own start, by UTC.** Its outcome reads "kill", "12.3% left" or, where the API gives no share,
  "wipe". Its difficulty is printed as its id: the listing asks no zone for names.
- **The line under the list is for the first kill listed**, with `--others`; where no kill is listed, the command's
  shape is given with `N` for the fight.
- **A list with no pull exits 1**, and says a higher `--max-points` reads further.
- **`--ask` sends one request**, the boss's, beside the quota readings. `--json` gives either answer to a script.
- **It takes no `--data-dir` and no `--cache-dir`**: it reads nothing here and keeps nothing.

**`lab provision`**

- **A pull read with `--others` is kept apart**, as a character's kills are (`set_apart`), unless it was here already.
  Section 4 said it is no reference kill because no page chooses it. That was not enough: the loader makes a reference
  kill of any pull a stored board page names, and a live boss's kill can be read by hand too.
- **A report the raw store holds as ours is refused with `--others`**, before any request: one code on both sides
  would load twice.
- **`lab load <url>` still loads our side alone.** `lab load --all` is what loads a pull of theirs again.
- **Under `--max-points`, a pull is left out and the run goes on**, since a later pull may be here already and ask for
  little. A pull that meets the ceiling partway keeps what arrived and is left out too. Left-out pulls are named on
  stderr; the command fails only when nothing loads.
- **A pull already here is never left out**: it is asked only for what it lacks, which is not estimated.
- **The estimate for another guild's pull is the reference kills' own**: 6 points a minute and 2 for its players'
  details (`ceiling.estimate`).
- **The estimate for a pull of ours is 70 points whatever its length** (`OUR_PULL_POINTS`). No run measured it. It is
  60.93 a pull, from a Mythic night of 30 wipes on 2026-12-23, plus 4.9 for the buffs and debuffs added since, plus
  about 1 for the casters' places, rounded up. A kill's buffs ran to three times a wipe's, so a kill may pass it.
- **`--ask` prints JSON**, as `lab references --ask` does: the pulls asked for, those here, those missing, the estimate,
  and the command. Its `--max-points` is the one given, or the estimate plus 4 for the report's lists and 8 in hand,
  to the ten above.
- **The cheat-death line is not printed for their side**, which is never asked for that stream.

**Seen live**, on 2026-12-29, with the owner's word:

- **The listing**, one page for encounter 53540: 20 reports, 12 with the boss, the five newest printed. 21.00 points
  for the page, 1.00 for the boss, 1.00 for the quota readings. `--ask` alone: 2.00.
- **It printed one night twice**, which the rule above now reads as one. The corrected rule was not run live again.
- **`lab provision --others --ask`** for a Normal kill of 6:38 at 20 players: an estimate of 42 points, for 3.01 spent.
- **The same pull read with `--others --max-points 60`**: 29.01 points, 23 responses, where the estimate said 42. It
  loaded as another guild's, with 12,218 rows in `positions` over 20 players, and no row in `reference_kills`.
- `lab enemies` was not run on it, so `enemy_positions` holds none of its rows.

**Not verified**

- `tests/e2e/test_lab_reports_e2e.py` is written and was not run.
- That `difficulty` filters the nested `fights` as the schema says: every pull listed was Normal, and none was asked
  for by difficulty.
- What a pull of ours costs whole.
