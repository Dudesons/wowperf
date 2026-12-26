---
name: wcl-api
description: Use when writing or changing any code that queries the Warcraft Logs API — the verified field names, the terms of service, and the rate-limit budget
---

# The Warcraft Logs API, as verified

This is the live reference. `docs/plans/2026-09-03-mplus-postmortem-design.md` §2 points here.

**Every claim carries how it was verified and when.** A field name with no date is a defect, not
a shortcut. This project shipped a half-feature that does nothing because a line said "verified"
and had never been run — see the debuff section below.

**Never invent a field name.** Verify it against the live schema before using it, then record it
here with the date: as a row in the table when the table covers it, in the prose section that
covers it otherwise.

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

`tests/test_skills.py` holds this table against `src/wowperf/adapters/wcl/queries.py`. When it
rejects a row, correct the row rather than the test: the table is a claim about the code, and the
code wins.

**The table is the machine-checked subset, not the whole vocabulary.** It holds the fields a test
can assert by name in both directions, which is why it stays short. The sections below name more —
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

## Rate limit

Points per hour, per client, on fixed one-hour cycles. Live introspection on 2026-09-04 read
`limitPerHour: 3600` for the unsubscribed tier, confirming the figure that was previously known
only from an archived page. Still read the real value from
`rateLimitData { limitPerHour pointsSpentThisHour pointsResetIn }` at runtime rather than
hardcoding it, because it is per-client and can change.

**The point cost formula is undocumented.** No published table, no response headers. The
`pointsSpentThisHour` field is a Float, implying fractional per-query costs. We measure rather
than predict.

**When the budget runs out** (researched 2026-09-28; the official API docs sit behind a
Cloudflare challenge and could not be read, so each row says what stands behind it):

| Claim | Status | Source |
| --- | --- | --- |
| A spent budget answers HTTP 429 | what `WclClient` has always handled | this repository |
| `pointsResetIn` is "The number of seconds remaining until the points reset." | confirmed | live schema, as introspected and committed in `math280h/go-wcl` `schema/schema.graphql` |
| A 429 carries `Retry-After` | unconfirmed | `go-wcl`'s `transport.go` reads it on a 429, falling back to backoff when absent |
| `X-RateLimit-*` style headers are trustworthy | no: reported reading "798/800 remaining" while limited | `Erilla/SlashWho` pull request 281, a developer's own account |
| `rateLimitData` still answers once the budget is spent | unconfirmed | no source |
| A shorter burst limit exists besides the hourly one | unconfirmed | one unanswered forum report of 429s under the hourly cap |

`WclClient.execute` therefore waits out a 429 rather than stopping. It honours `Retry-After` when
one is present and readable, and otherwise counts from its last quota reading. If that reading
said the budget was spent, it waits `pointsResetIn` less the time since the reading, on the
fixed hourly cycle, plus five seconds. If points remained, it backs off 30 seconds first. It
never waits longer than one cycle, waits at most twice per request, and then raises
`RateLimitExceeded`. None of this has been seen against a real 429. The first one will show
whether a header arrives; record what it carried here.

**A request can also go unanswered.** The HTTP client gives up after 60 seconds (`build_client` in
`src/wowperf/cli.py`). Three timeouts were seen, all on one request: `ReportRankings` for fight 2 of
report `cW38jmwdnZfbHVL4`, the canonical kill, sent by the kill test of `tests/e2e/test_lab_e2e.py`.

| Date | What followed | Recorded in |
| --- | --- | --- |
| 2026-12-20 | `httpx.ReadTimeout`; run again alone, the test passed | `docs/plans/2026-12-20-lab-across-nights-design.md` section 12.3 |
| 2026-12-22 | `httpx.ReadTimeout`; run again alone, the test passed | `docs/plans/2026-12-22-lab-any-boss-design.md`, outcome of part A |
| 2026-12-23 | not run again when this was written | here |

How long passed before the two runs that succeeded was not noted, and why this request is slow is
not known.

**Or it can be answered with a passing server error.** On 2026-12-24 `wowperf lab provision` of a
30-pull night stopped at pull 17 on `Server error '520'` from the client endpoint; run again by hand
right after, the same command fetched the rest. A 520 is Cloudflare's own status, not HTTP's: the
site's server gave it an empty or unreadable answer. The operation it struck was not noted.

| Status | Asked again | Why |
| --- | --- | --- |
| 502, 503, 504 | yes | a gateway without a proper answer from the server, or a server unavailable for now |
| 520 to 524 | yes | Cloudflare could not read the server's answer, reach it, or wait for it |
| 500 | no | the server's own answer to this query, which asking again may only repeat |
| 525, 526, 530 | no | a certificate or a host name to put right, which a pause does not |

The 520 to 530 are as Cloudflare's 5xx documentation describes them, read 2026-12-24. Of the whole
table, only the 520 has been seen here.

`WclClient.execute` therefore asks again after a timeout or a passing server error, twice by default
for the two together, after a pause of 30 seconds and then 60, and raises httpx's own error after the
last try. `WOWPERF_TIMEOUT_RETRIES` (0 to 5) and `WOWPERF_TIMEOUT_PAUSE_SECONDS` (0 to 3600, doubled
at each retry) change that, from the environment or `.env`. 429s are counted apart. The retry has not
been seen against a real timeout (2026-12-23) nor a real server error (2026-12-24).

**Whether a request that timed out or met a server error is charged is unconfirmed**, which is why
the retries are few. The first real retry can show it: the lost try carries no reading, so if it is
charged, its points fall on the row of the query answered before it, or on the retry's own when they
are billed only after the retry's reading. Compare both rows of "Where they went" with the prices
below, 2.00 a call for `ReportRankings`, and record here what they read.

One approximation and three measurements:

- A full compared analysis costs roughly **28 points of 3600** — an order of magnitude observed
  across this project's own compared runs, not a controlled measurement. No single reading stands
  behind it and its composition is not recorded. It predates sampling and describes one reference
  per axis, not five. It is the reason not to loop, not a number to budget against.
- A roster query, four aura tables and a `rateLimitData` read together spent **12.02 points of
  3600** (2026-09-05).
- A full sampled compared analysis — five speed references and five parse references, both
  leaderboards, and an aura fetch for every parse member — spent **83.39 points of 3600**
  (2026-09-08). Conditions: one cold run, one dungeon, one keystone level; all ten candidates
  loaded, none excluded and none retried. `docs/plans/2026-09-08-sampling-design.md` projects ~111
  for that shape, so the reading came in about a quarter under.
- **`AuraTable` costs about 1.06 points a call, not the 2.00 recorded above** (2026-09-11).
  Thirty calls on one `--all-players` run spent 31.70 together. Every earlier reading of that
  operation — 2.00 a call on 2026-09-05 and again on 2026-09-08 — was taken while the query still
  selected a second, enemy-side table alongside the player's own buffs. `ee23732` removed that
  selection, and the operation kept its name, so a reading from before that commit prices a query
  that no longer exists. Treat the 2.00 rows below as historical.
- The same analysis widened to the whole roster with `--all-players` — one speed sample for the
  run and a parse sample for each of five players — spent **190.90 points of 3600** (2026-09-11),
  against the 83.39 above for the same report and fight with one player. Conditions: one cold run,
  report `6Kx1P9GbNXrcLdHa` fight 36, five players in five distinct specialisations and none
  skipped for want of one; all thirty candidates loaded, none excluded and none retried.
  **Eleven of the twenty-five parse candidates were served from another player's sample** — the
  parse rows carrying `from_cache` whose report and fight another player's sample also names,
  which is what `tests/e2e/test_report_e2e.py` counts. Twenty-five candidates stand on fourteen
  distinct runs: the fourteen first parse loads are not among the eleven, and each of the eleven
  repeats found its run already on disk. Those fourteen were not all paid for in full — five of
  them had already been read on the speed axis, so their first parse load paid only for `Talents`
  and `Casts`, the queries a speed profile leaves unfetched. Both halves of that definition carry
  weight — drop `from_cache` and the count is at least fourteen, because the first fetch of every
  shared run sits in a multi-player group too.
  `docs/plans/2026-09-10-per-player-parse-comparison-design.md` §7.1 derived about 250 for this
  shape, so this too came in about a quarter under. One reading, of one report, against one day's
  leaderboards: how much a roster shares depends on how much its specialisations' leaderboards
  overlap, and that is not a rate this measures.
- **The same `--all-players` shape re-run against a warm cache spent 78.21 points of 3600**
  (2026-09-11, report `6Kx1P9GbNXrcLdHa` fight 36, the first such report read by a person rather
  than by a test). Composition as the command printed it: `AuraTable` 30 calls for 31.70,
  `Talents` 9 for 18.45, `Fights` 6 for 12.06, `Casts` 9 for 9.00, `Abilities` 6 for 6.00,
  `RateLimit` 2 for 1.00. **This prices a re-run, not a cold one, and the composition says so:**
  no `CharacterRankings` or `FightRankings` call at all — both leaderboards came from the
  24-hour reference cache — and no `Deaths`, `DamageTaken`, `Healing`, `Interrupts`,
  `EnemyCasts`, `EnemyDeaths`, `Resurrects` or `Actors` call, all served from our own run's
  permanent cache. The cold figure for this shape is the 190.90 above, and that reading predates
  `ee23732`, so it over-prices every `AuraTable` in it by roughly half.
- **`wowperf raid` with the parse axis, one subject, cold cache: 62.69 points of 3600**
  (2026-09-15, report `cW38jmwdnZfbHVL4` fight 2, a 20-player Heroic kill, one specialisation
  compared). Composed as the command printed it: `Talents` 6 calls for 13.62, `Fights` 5 for
  10.04, `Casts` 7 for 7.00, `Abilities` 6 for 6.00, `AuraTable` 5 for 5.00,
  `DamageDoneTargets` 5 for 5.00, `ReportRankings` 2 for 4.00, `RaidCharacterRankings` 2 for
  2.02, and the internal frame's own streams for the rest. **Both leaderboard pages together
  cost 2.02**, which is the free-board reading below holding at a second boss.
- **The same fight with `--all-players`, cold cache: 877.74 points of 3600** (2026-09-15, same
  report and fight). Twenty players held **nineteen distinct class-and-specialisation pairs**,
  so 38 `RaidCharacterRankings` calls for 38.38 and 95 reference kills drawn, over 92 distinct
  reference reports — three reports served two specialisations each and cost nothing the second
  time. Composed as the command printed it: `Talents` 94 calls for 212.77, `Fights` 93 for
  186.86, `Casts` 116 for 116.00, `DamageDoneTargets` 107 for 109.72, `AuraTable` 107 for
  107.00, `Abilities` 93 for 93.00, `RaidCharacterRankings` 38 for 38.38.
  `docs/plans/2026-09-13-raid-analysis-design.md` §14 item 6 **projected** roughly 730 for this
  shape from a 7.29-point-per-reference reading; the measurement is about 20% above that
  projection, and the difference is `Talents` and `Fights` at about 2 points each rather than
  one. One reading, of one report, against one day's leaderboards.
- **`wowperf raid` on an attempt that did not kill costs nothing for this axis at all**
  (2026-09-15, same report, fight 30, 45.25 points in total). No `RaidCharacterRankings`, no
  `AuraTable` and no `DamageDoneTargets` call appears in the breakdown: `Report.rankings`
  returns no row for a wipe, every family of the parse axis reads that row or a sample drawn to
  stand beside it, and `cli._parse_samples` therefore draws nothing. The 45.25 is the internal
  frame, of which 21.00 is one `Healing` query per death.
- **The one-subject raid shape re-run against a warm cache spent 1.00 point** — the two
  `RateLimit` reads and nothing else, within the reference cache's 24 hours.
- **This plan's own live run, cache warm from work done earlier the same day: the kill and the
  roster both re-priced to 1.00 point each** (2026-09-15, report `cW38jmwdnZfbHVL4`, fight 2, one
  subject and then `--all-players` naming all 20 raiders). Both spent only the two `RateLimit`
  reads the quota check itself makes, extending the one-subject warm reading above to the full
  twenty-player shape: once every class-and-specialisation pair's parse sample already sits on
  disk, naming all twenty costs no more than naming one. **The wipe re-priced close to cold**,
  because no fetch in this session's cache had ever touched fight 30 (`Ula'tek`, a different boss
  from fight 2's `Nek'zali the Soulcoiler`, found by listing the report's boss fights and reading
  its own already-cached `Fights` table for name and kill status, at no cost beyond the quota
  check): a `--no-compare` probe of it spent 36.20, and the recorded wipe run added 7.39 once the
  comparison axis ran, 43.59 together against the 45.25 recorded above for the same fixture. That
  1.66-point gap between two nominally-cold readings of the same fixture is unexplained: the API
  documents no per-query cost, and nothing recorded about either run points to a cause, so it is
  left as a gap rather than a guess. Total spent across every command this measurement ran, cold
  and warm together: 50.59 points of 3600, leaving 2672.33.
- **`wowperf progression` on an eight-attempt night, cold cache: 3.01 points of 3600**
  (2026-09-16, report `cW38jmwdnZfbHVL4`, encounter 3492, `Ula'tek` -- the same boss fight 30's
  wipe above names). One `Fights` query for the whole report, 2.01 points, plus the command's own
  opening `RateLimit` read; the closing read stays unpriced, as always. This is the design's own
  §7.1 cost claim -- one query answers a whole night -- measured rather than assumed: no attempt
  was deepened, so this reading is not comparable to the design's 40-to-60-point *projection* for
  a *deepened* night, which this plan's Layer 1 never approaches. **Re-run against the same,
  now-warm cache: 1.00 point** -- the two `RateLimit` reads and nothing else, no `Fights` line at
  all. `tests/e2e/test_progression_e2e.py` runs the equivalent query directly, without its own
  `RateLimit` calls, so its own marginal network cost is the `Fights` line alone: 2.01 points
  cold, every run, since it uses a fresh `tmp_path` cache each time.
- **`wowperf raid` on the canonical wipe, cache warm for everything the fixture already had:
  5.18 points of 3600** (2026-09-19, report `cW38jmwdnZfbHVL4`, fight 30, live verification of
  `docs/plans/2026-09-19-wipe-analysis-layer-2-design.md`). Composed as the command printed it:
  `AbilityTakenTable` 2 calls for 3.17, `EncounterKillRankings` 1 call for 1.01, `RateLimit` 2
  calls for 1.00. `AbilityTakenTable` (§3.1's `damage_matrix`, feeding the grid) and
  `EncounterKillRankings` (the mechanics comparison's execution leaderboard) were the only two
  operations this cache had never priced: `Fights`, `Actors`, `Deaths`, `DamageTaken`,
  `Resurrects` and the rest of the wipe's own data were already on disk from earlier work in this
  worktree. This reading therefore prices what Layer 2 adds on top of an otherwise-warm cache, not
  a cold run of the whole command -- the 45.25-point wipe reading above, from before `damage_matrix`
  existed, remains the figure for a genuinely cold fetch of this shape.
- **`wowperf raid` on the canonical wipe with the roster aura fetch, one subject, cache warm for
  the fight's own data and cold for everything the 24-hour tier had let expire: 56.66 points of
  3600** (2026-09-20, report `cW38jmwdnZfbHVL4`, fight 30, live verification of
  `docs/plans/2026-09-20-defensives-at-a-hit-design.md`). Composed as the command printed it:
  `Healing` 21 calls for 21.00, `AuraTable` 20 calls for 20.00, `ReportRankings` 2 calls for 4.00,
  `AbilityTakenTable` 2 calls for 2.45, `Talents` 1 call for 2.20, `EncounterKillRankings` 1 call
  for 1.01, then `Casts`, `DamageDoneGraph`, `EnemyCasts`, `Interrupts` and `Resurrects` at 1.00
  each, and `RateLimit` 2 calls for 1.00. **The `AuraTable` line is what this design adds: one
  table per roster player, twenty players, 1.00 point each** -- the plan had estimated 1.06 each,
  so the measured cost is slightly below the estimate and about 20 points for a twenty-player
  fight. The other lines are not this design's doing: the 2026-09-19 reading above priced the same
  fight at 5.18 with the same fixture, and the difference is the day-tier entries expiring
  overnight, not new work. **Re-run immediately against the now-warm cache: 1.00 point** -- the
  two `RateLimit` reads and nothing else, which is the warm one-subject raid figure already
  recorded above, unchanged by the twenty extra tables now on disk.
- **The same command six hours later, cache fully warm, after the held-or-faded answer moved from
  the death event to the killing blow: 1.00 point of 3600** (2026-09-20, report
  `cW38jmwdnZfbHVL4`, fight 30, the re-measurement in
  `docs/plans/2026-09-20-defensives-at-a-hit-design.md` §8.2). `RateLimit` 2 calls for 1.00 and no
  other line at all. This is the warm counterpart to the 56.66-point cold reading directly above,
  and it carries two readings rather than one. **Nothing had expired**: the 24-hour tier entries
  fetched at 02:14 were still inside their day at 08:15, so a same-day re-run of a twenty-player
  raid fight costs the quota read and nothing more, twenty aura tables included. **And reading the
  killing blow is free**: the blow's moment comes from `DamageTaken`, which
  `load_encounter` already fetches for every friendly across the whole fight, so moving the
  instant added no query to the shape priced above. A design change that reads a stream already on
  disk does not show up in this budget at all.
- **A second and third fight of an already-fetched raid report, `--no-compare`, cache warm for the
  report and cold for each fight's own streams: 48.20 and 53.20 points of 3600** (2026-09-20,
  report `cW38jmwdnZfbHVL4`, fights 26 and 8, the widened measurement in
  `docs/plans/2026-09-20-defensives-at-a-hit-design.md` §8.3). Composed as the commands printed
  them: `AuraTable` 20 calls for 20.00 on each, `Healing` 16 and 20 calls for 16.00 and 20.00,
  `ReportRankings` 2 calls for 4.00, `Talents` 1 call for 2.20, then `Casts`, `DamageDoneGraph`,
  `EnemyCasts`, `Interrupts`, `Resurrects` and, on fight 8 only, `Deaths`, at 1.00 each, and
  `RateLimit` 2 calls for 1.00. **A warm report does not make a new fight of it warm**: every
  event stream is keyed by the fight's own window, so each additional fight pays its own aura
  tables and its own streams. About 50 points a fight is the figure to plan with.
- **A cold twenty-player raid fight on an unfetched report, `--no-compare`: 61.22 points of 3600**
  (2026-09-20, report `DJfap6RcYKhPGHXZ`, fight 7, same measurement). `Healing` 23 calls for
  23.00, `AuraTable` 20 calls for 20.00, `ReportRankings` 2 calls for 4.00, `DamageTaken` 3 calls
  for 3.02, `Talents` 1 call for 2.20, `Casts` 2 calls for 2.00, then `Abilities`,
  `DamageDoneGraph`, `Deaths`, `EnemyCasts`, `Interrupts` and `Resurrects` at 1.00 each, and
  `RateLimit` 2 calls for 1.00. The 9-minute pull paginated `DamageTaken` into 3 calls and `Casts`
  into 2; the 45.25-point cold reading further above was a shorter fight that paginated neither.
- **`wowperf analyze` re-run on a Mythic+ report analysed on an earlier day, `--no-compare`: 3.01
  or 5.01 points of 3600** (2026-09-20, seven reports, same measurement). 3.01 where only `Fights`
  (2.01) and `RateLimit` (1.00) ran, 5.01 where `PlayerDetails` (2.00) had also expired out of the
  24-hour tier. **Everything the held-or-faded split reads was already on disk**, aura tables
  included: `load_run_with_auras` has fetched one table per roster player since before that
  feature existed, so measuring the keystone path across seven runs cost 32.07 points in total.
- **A command that fails on its subject still spends**: `analyze` on a report whose owner is not in
  the fight's roster spent **6.01 points** before printing the roster and exiting (2026-09-20, two
  such runs). The `Fights` and `PlayerDetails` queries that establish the roster run before the
  name is checked, so an aborted run is not a free run.
- **A cold compared keystone analysis, one player: 94.69 points of 3600** (2026-09-23, report
  `nd6Rz47Gj1ZPxFfm` fight 3, a +18 Temple of Sethraliss finished in time, one specialisation
  compared, five speed references and five parse references loaded). Composed as the command
  printed it: `Fights` 7 calls for 14.07, `Talents` 6 for 12.30, `PlayerDetails` 6 for 12.00,
  `AuraTable` 10 for 10.00, `Abilities` 7 for 7.00, then `Casts`, `Deaths`, `EnemyCasts` and
  `Interrupts` at 6 calls and 6.00 each, `Healing` 4 for 4.00, `DamageTaken` 1 for 3.30,
  `CharacterRankings` and `FightRankings` 1 each for 1.01, `Actors`, `Affixes`,
  `DamageDoneGraph`, `EnemyDeaths` and `Resurrects` 1.00 each, `RateLimit` 2 for 1.00. **This
  widens the recorded spread for one shape to 66 through 94.69** across 2026-09-08, 2026-09-13
  and today, against the same five-reference sample design. The spread is the API's own pricing
  under load; none of the three is a budget. **Re-run against the now-warm cache to add the
  page's prose, the flag `--note` has since replaced: 1.00 point**, the two `RateLimit` reads
  and nothing else.
- **`wowperf progression` on a night whose attempts are all deepened: 26.30, 8.59 and 13.85
  points of 3600** (2026-09-23, report `Kw1fCtq4VJ7W8rQA`, a Mythic 20-player night holding
  three bosses across 20 fights -- encounter 3445 with 12 attempts and no kill, 3470 with 2, and
  3497 with 5 and one discarded as too short). Each run reported `attempts_deepened` equal to
  `attempts_counted`, so **these are the first measured readings of a deepened night**, against
  the 40-to-60-point *projection* the design offered for that shape and the 3.01 recorded above
  for an undeepened one. The first run carries the report-wide `Fights` query the other two then
  read from cache. Dividing each total by its attempt count gives roughly 2 points an attempt;
  that is arithmetic over three totals, not a measured marginal cost, because these readings were
  taken from the summary line rather than the per-operation breakdown.
- **`wowperf raid --all-players` on a Mythic 20-player wipe, with the report already deepened by
  `progression`: 65.19 points of 3600** (2026-09-23, report `Kw1fCtq4VJ7W8rQA` fight 26, the
  deepest of 12 attempts at `Entombed Sentinels`, 269s, 22 deaths, live verification of
  `docs/plans/2026-09-22-raid-defensive-ceiling-design.md`). Composed as the command printed it:
  `Healing` 22 calls for 22.00 -- one per death, the per-death pattern already recorded above --
  `AuraTable` 20 for 20.00, one per roster player, `AbilityTakenTable` 6 for 9.98, being ours and
  five mechanics references, `ReportRankings` 2 for 4.00, `Talents` 1 for 2.20,
  `EncounterKillRankings` 1 for 1.01, then `Casts`, `DamageDoneGraph`, `EnemyCasts`,
  `Interrupts` and `Resurrects` at 1.00 each and `RateLimit` 2 for 1.00.

  Two things this reading establishes. **`--all-players` costs a wipe nothing**: the findings
  file recorded `sample_size.parse` as 0 for every one of the twenty and drew a
  `compare.parse.unavailable.<slug>` for each, so the per-player reference sample that makes the
  877.74 kill reading expensive was never drawn at all. That is the mechanism the 45.25-point
  wipe reading above describes, now seen at full roster width -- though no one-subject reading of
  this same fight was taken, so the claim rests on the sample counts rather than on a measured
  comparison. **And a deepened `progression` pass pays forward into `raid`**: no `Fights`,
  `Actors`, `Deaths`, `DamageTaken`, `PlayerDetails` or `Abilities` line appears in this
  breakdown, because deepening fetched them for every attempt in the report. What deepening does
  *not* cover is the per-death `Healing` query and the per-player `AuraTable`, which together are
  42 of this run's 65.19 points. Reading a night with `progression` and then analysing the
  attempt it names is therefore markedly cheaper than going straight to `raid` on a cold report.
- **A refusal that has to read the report first still spends.** `raid` on a report holding
  several boss fights, and `progression` on one holding several bosses, each print the ids and
  exit without a rate-limit line of their own; the two together accounted for the difference
  between the 209.62 the commands printed and the 219.63 the hourly counter actually moved over
  this session. Enumerating a report's fights is cheap, but it is not free.
- **Reading the cache back through the domain is free.** Eleven fights re-loaded through
  `load_encounter` / `load` plus `load_*_with_auras`, several times each, spent nothing beyond the
  `RateLimit` read taken to confirm it: the hour's total closed at 219.72 points of 3600 against
  218.72 accounted for by the commands. An analysis script that walks cached fights costs no quota.
- **The same eleven fights re-run the next hour against a fully warm cache: 1.00 point each as the
  command prices it, 2.00 each as the hour counts it, 22.00 of 3600 for all eleven** (2026-09-20,
  reports `cW38jmwdnZfbHVL4` fights 30, 26 and 8, `DJfap6RcYKhPGHXZ` fight 7, and the seven
  keystone runs, the confirmation run in
  `docs/plans/2026-09-20-defensives-at-a-hit-design.md` section 8.4). Every run printed
  `RateLimit` 2 calls for 1.00 and **no other line at all** -- four raid commands and seven
  `analyze` commands alike, all `--no-compare`. **The two figures differ because the closing quota
  read is unpriced**: a query's cost is known only once the next one runs, so each command reports
  its opening read and not its closing one, while the remaining balance fell by exactly 2.00 per
  run (3600 to 3578 across the eleven). Quote the 2.00 when planning an hour and the 1.00 when
  reading a command's own output. Nothing had expired: the 24-hour tier entries fetched earlier the
  same day were still inside their day, so a same-day re-run of a twenty-player raid fight still
  costs the quota reads and nothing more, twenty aura tables included.
- **`wowperf lab provision` on a whole raid night, cold: 1463.01 points of 3600** (2026-12-19,
  report `jMB8vZQWh7N6PyD1`, 27 pulls of encounter 3492, every one a Mythic 20-player wipe; the
  raid lab's slice-1 done-criterion, Task 8 of
  `docs/plans/2026-12-19-raid-lab-foundations-plan.md`). No reserve wait printed, and the hour did
  not reset: 2009.28 remained at the close. Composed as the command printed it: `AuraTable` 540
  calls for 540.00, one per player per pull; `Healing` 519 calls for 519.00, against the night's
  519 roster deaths; `ReportRankings` 54 calls for 108.00, two a pull; `Talents` 27 for 59.40;
  `DamageTaken` 30 for 35.61 and `DamageTakenPositions` 30 for 34.99, three pulls running to two
  pages each; `Casts`, `DamageDoneGraph`, `Deaths`, `EnemyCasts`, `Interrupts` and `Resurrects` 27
  calls for 27.00 each; `Fights` 1 for 2.01, `Abilities` 1 for 1.00 and `RateLimit` 2 for 1.00.
  **Aura tables and per-death healing are 1059.00 of the 1463.01, about 72%.** The flagged
  damage-taken stream cost 0.62 less than the plain one for the same 177864 rows over the same 30
  pages, so across a whole night too the resource flag cost nothing this reading can see, as
  "Positions, and what the resource flag adds" found on one of its pulls. The 1362 pull-level
  responses on disk were fetched between 20:40:14 and 20:48:18 UTC. The plan had estimated 1400 to
  1800 by per-operation arithmetic over this file's costs; the reading sits at the low end.
  **About 54.19 points a pull is the total divided by 27: arithmetic over a total, not a measured
  marginal cost**, and the report-level `Fights`, `Abilities` and opening `RateLimit` read are
  inside it. **Re-run against the now-warm raw store: 4.01 points** -- `Fights` 1 call for 2.01,
  `Abilities` 1 for 1.00 and `RateLimit` 2 for 1.00, every pull printing `0 responses fetched` --
  because the fight list and the ability names are read afresh on every run and every other stream
  is replayed from disk. The balance fell 5.01 between the two runs' closing reads, from 2009.28 to
  2004.27: the re-run's 4.01 and the cold run's unpriced closing read. Quote about 5 for a warm
  re-run when planning an hour, as the eleven-fight reading above does for its 2.00.
- **The same command on a second night, cold: 1360.29 points of 3600** (2026-12-20, report
  `XYPqZwa1ArTkt76d`, 25 pulls of encounter 3429, The Coiled Altar, every one a Mythic wipe, one
  pull of 15 players and the rest of 20; the raid lab's slice-2 live run, Task 10 of
  `docs/plans/2026-12-20-raid-lab-first-page-plan.md`). No reserve wait printed; 2178.01 remained at
  the close. Composed as the command printed it: `AuraTable` 495 calls for 495.00, one per player per
  pull; `Healing` 470 calls for 470.00, against the night's 470 roster deaths; `ReportRankings` 50
  for 100.00, two a pull; `Talents` 25 for 54.95; `DamageTakenPositions` 43 for 43.31 and
  `DamageTaken` 43 for 43.02, 43 pages over 25 pulls; `Casts`, `DamageDoneGraph`,
  `Deaths`, `EnemyCasts`, `Interrupts` and `Resurrects` 25 calls for 25.00 each; `Fights` 1 for 2.01,
  `Abilities` 1 for 1.00 and `RateLimit` 2 for 1.00. **Aura tables and per-death healing are 965.00
  of the 1360.29, about 71%**, the same shape as the first night's 72%: the price of a night follows
  its pulls and its deaths. 54.41 points a pull is the total divided by 25, arithmetic over a total
  like the 54.19 above, not a measured marginal cost. The plan had estimated about 1500 by analogy
  with the first night.
- **The same command on a third night, cold: 1345.92 points of 3600** (2026-12-20, report
  `zNK6kt9XrGaMLpTc`, 25 pulls of encounter 3492, Ula'tek, every one a Mythic 20-player wipe; the
  raid lab's part-3a live run, Task 12 of `docs/plans/2026-12-20-lab-across-nights-3a-plan.md`).
  The hour had 1.00 spent when it started; no reserve wait printed; 2252.08 remained at the close.
  Composed as the command printed it: `AuraTable` 500 calls for 500.00, one per player per pull;
  `Healing` 480 calls for 480.00, against the night's 480 roster deaths; `ReportRankings` 50 for
  100.00, two a pull; `Talents` 25 for 55.00; `DamageTaken` 25 for 29.31 and `DamageTakenPositions`
  25 for 27.60, one page a pull; `Casts`, `DamageDoneGraph`, `Deaths`, `EnemyCasts`, `Interrupts`
  and `Resurrects` 25 calls for 25.00 each; `Fights` 1 for 2.01, `Abilities` 1 for 1.00 and
  `RateLimit` 2 for 1.00. **Aura tables and per-death healing are 980.00 of the 1345.92, about
  73%**, the shape of the two nights above. 53.84 points a pull is the total divided by 25,
  arithmetic over a total, not a measured marginal cost. The design had projected about 1400.
  **One pull provisioned alone with `--fight` pays the report-level reads again**: a 67-second
  Mythic wipe with no death spent 38.21, of which `Fights` 2.01, `Abilities` 1.00 and `RateLimit`
  1.00, and `AuraTable` 20 calls for 20.00; a second pull of the same report, provisioned the same
  way into the same directory, spent 58.21 (report `6jHcTvtB4XAMGZag`, fights 11 and 20, the same
  day, its breakdown not recorded).
- **The same command on a fourth night, cold: 1828.00 points of 3600** (2026-12-23, report
  `znq6apbDhYkWRmJ9`, 30 pulls of encounter 3492, Ula'tek, every one a Mythic wipe). No reserve wait
  printed; 1555.64 remained at the close, and it took 10 min 21 s. Composed as the command printed it:
  `AuraTable` 589 calls for 589.00; `Healing` 557 for 557.00; `DamageDone` 187 for 187.41;
  `ReportRankings` 60 for 120.00; `Talents` 30 for 65.89; `DamageTaken` 30 for 32.53 and
  `DamageTakenPositions` 30 for 31.16; `Casts`, `DamageDoneGraph`, `Deaths`, `EnemyCasts`,
  `EnemyDeaths`, `Interrupts`, `PlayerDebuffs` and `Resurrects` 30 calls for 30.00 each; `Fights` 1 for
  2.01, `Abilities` 1 for 1.00, `Actors` 1 for 1.00 and `RateLimit` 2 for 1.00. 60.93 points a pull is
  the total divided by 30, arithmetic over a total. **It is more a pull than the three nights above
  because the command asks for more**: `DamageDone`, `EnemyDeaths` and `PlayerDebuffs` were added since,
  and make 247.41 of it. Plan a night at about 61 points a pull, not 54; this one had been announced
  at 1400.
- **The same command after part 3b, on the three nights above, their earlier streams already in
  the raw store: 214.60, 230.35 and 177.90 points of 3600** (2026-12-21, reports
  `zNK6kt9XrGaMLpTc` with 25 pulls, `jMB8vZQWh7N6PyD1` with 27 and `XYPqZwa1ArTkt76d` with 25, one
  after the other in one hour; Task 14 of `docs/plans/2026-12-20-lab-across-nights-3b-plan.md`).
  Every earlier stream was replayed from disk; only part 3b's two pull streams and the report's
  reads were fetched. Composed as the command printed it: `DamageDone` 181 calls for 184.59, 193
  for 198.34 and 117 for 147.89; `EnemyDeaths` one call a pull, 25.00, 27.00 and 25.00; and on each
  night `Fights` 1 for 2.01, `Abilities` 1 for 1.00, `Actors` 1 for 1.00 and `RateLimit` 2 for
  1.00. 2973.15 remained at the close of the third. A pull fetched 2 to 12 responses in all. Design
  §13 of `docs/plans/2026-12-20-lab-across-nights-design.md` had extrapolated about 190 points for
  17 December's damage-done stream and about 220 for re-provisioning a night; 17 December read
  198.34 and 230.35. **The damage-done stream is 83 to 86% of a night's re-provisioning**, and
  part 3b's three requests together are what a cold night now costs beyond the figures above.

## Every query reports its own cost

Measured 2026-09-08. `rateLimitData` is a top-level `Query` field, so it can be selected
alongside the real work in one round trip, and `with_rate_limit` in
`src/wowperf/adapters/wcl/queries.py` now splices it into every named operation the project
sends.

**The block is free.** Two real queries cost **3.01 points with it and 3.01 without** — a plain
`Fights` at 2.01 and a plain `Affixes` at 1.00, then the same pair aliased. Instrumenting every
query therefore costs nothing, which is the only reason to do it at all.

**A reading reports the spend before its own query is billed.** So a query's cost is the *next*
reading minus its own, and the last query of a sequence stays unpriced until something follows
it. A probe's whole sequence reconciled to the hundredth under that reading and under no other:
an aliased `Fights` reported 8.01, exactly what the queries before it had left behind.
Attributing a reading to the query that carried it would shift every figure onto its neighbour
and still look entirely plausible.

This holds only while requests are sequential. They are — the loaders are plain loops — but
nothing enforces it, and concurrent fetches would interleave the readings and misattribute every
cost after the first.

**A full sampled compared analysis, cold cache, same report and fight, 2026-09-08: 83.39 points
of 3600**, composed as the command prints it.

| Operation | Calls | Points | Mean |
| --- | --- | --- | --- |
| `Fights` | 7 | 14.07 | 2.01 |
| `Talents` | 6 | 12.30 | 2.05 |
| `AuraTable` | 6 | 12.00 | 2.00 |
| `Abilities` | 7 | 7.00 | 1.00 |
| `Casts` | 7 | 7.00 | 1.00 |
| `Deaths` | 6 | 6.00 | 1.00 |
| `EnemyCasts` | 6 | 6.00 | 1.00 |
| `Interrupts` | 6 | 6.00 | 1.00 |
| `Healing` | 4 | 4.00 | 1.00 |
| `Affixes` | 2 | 2.00 | 1.00 |
| `CharacterRankings` | 1 | 1.01 | 1.01 |
| `FightRankings` | 1 | 1.01 | 1.01 |
| `Actors`, `DamageTaken`, `EnemyDeaths`, `Resurrects` | 1 each | 1.00 each | 1.00 |
| `RateLimit` | 2 | 1.00 | — |

`RateLimit` shows two calls against one point because the closing read has nothing after it to
price it. The mean is the column to distrust elsewhere too: only the totals were measured, and a
second cold run of the same shape came to **84.23**, differing from this one in exactly two rows
— `Deaths` at 6.39 rather than 6.00, and `DamageTaken` at 1.45 rather than 1.00. So a handful of
queries carry fractions that move between runs, and a mean is a rate rather than a price.

**That 83.39 is the same figure this file already recorded for the same shape before any
instrumentation existed.** Selecting the block is therefore free at the scale of a whole run, not
only across the two queries the controlled probe compared.

**Most queries cost 1.00 and nothing costs much above 2.** What the table adds is the
composition, not the total: the ~111 the sampling design projects can now be checked against real
per-query prices rather than argued about.

**A contradiction for a human to settle.** `CASTS_QUERY` always sends `includeResources: true`,
and all seven cast pages here cost 7.00 points together — 1.00 each, since any variation would
have to cancel exactly. The 2026-09-07 note below records 2.59 points for two such pages, about
1.30 each, against 2.00 for the same window without the flag. Both readings cannot be right.
Nothing in this project depends on which is, so it is recorded rather than resolved.

The off-by-one is **not** the explanation, so do not reach for it. The older method read the
quota before and after and subtracted the read's own 1.00, and under the reading described above
that arithmetic yields the query's true cost: the opening read's point falls inside the
difference and the closing read's does not.

**The same analysis with `--all-players`, cold cache, same report and fight, 2026-09-11: 190.90
points of 3600**, five players compared instead of one, composed as the command prints it.

| Operation | Calls | Points |
| --- | --- | --- |
| `AuraTable` | 30 | 60.08 |
| `Talents` | 15 | 30.75 |
| `Fights` | 15 | 30.15 |
| `Casts` | 16 | 16.00 |
| `Abilities` | 15 | 15.00 |
| `EnemyCasts` | 6 | 9.44 |
| `Deaths` | 6 | 6.00 |
| `Interrupts` | 6 | 6.00 |
| `CharacterRankings` | 5 | 5.05 |
| `Healing` | 4 | 4.00 |
| `Affixes` | 2 | 2.00 |
| `DamageTaken` | 1 | 1.42 |
| `FightRankings` | 1 | 1.01 |
| `Actors`, `EnemyDeaths`, `Resurrects` | 1 each | 1.00 each |
| `RateLimit` | 2 | 1.00 |

No mean column, for the reason the table above gives: only the totals were measured. Two rows
read higher here than the identical call counts did on 2026-09-08 — `EnemyCasts` at 9.44 against
6.00 over six calls, `DamageTaken` at 1.42 against 1.00 over one. `DamageTaken` is squarely the
drift the table above describes, which put that same row at 1.45 on a second cold run of the
single-player shape. `EnemyCasts` is consistent with that drift but larger than either row the
drift was measured on: 3.44 points over six calls, 57% above the 2026-09-08 figure, where the
recorded drift moved a row by under half a point. There is a second account the call count does
not distinguish it from — the five speed references were drawn from a different day's
leaderboard, so those five calls were made against a sample re-drawn three days later, not
necessarily the same fights. Neither row is a difference `--all-players` made. Which account
holds for `EnemyCasts` needs another reading to settle, and none has been taken.

**Five times the players is not five times the price, and the reason is in the call counts.**
Thirty candidates were weighed — five speed references, and five parse references for each of the
five players — and fourteen distinct runs stand behind them: eleven parse candidates were served
from another player's sample, and all five speed references were themselves top parses, so their
reports were read on both axes and fetched once. Hence `Fights` and `Abilities` at 15, which is
fourteen references plus our own run rather than thirty-one; `Talents` at 15, one per
parse-profile load and ours; `Casts` at 16, one page per parse reference plus the two our own
longer fight takes, which is what the 2026-09-07 probe below counted for this fight's friendly
cast stream with `includeResources: true` — 10716 rows over 2 pages. `EnemyCasts`, `Deaths` and
`Interrupts` stay at 6 — the speed axis is drawn once however many players are compared.

**The rows do not all count the same population, and that is what makes the two tables
comparable.** Read off `src/wowperf/adapters/wcl/repository.py` on 2026-09-11: `Fights` and
`Abilities` are fetched on every profile, so they count references on both axes, while `Casts`
and `Talents` are fetched on the parse profile and on our own run and nowhere else — a speed
reference fetches neither. So the divisor for a `Casts` count is `Talents`, never `Fights`.
`Fights` and `Abilities` are keyed on the report code alone where `Casts` and `Talents` are keyed
on report and fight, so strictly the first two count distinct reports, which in both these
samples is the same as distinct runs. On 2026-09-08, `Talents` at 6 is five parse references and
ours, and `Casts` at 7 is those five single pages plus our two. Here, `Talents` at 15 is fourteen
parse references and ours, and `Casts` at 16 is those fourteen plus our two. Both readings
therefore put our own fight at the same two pages, and neither leaves a page unaccounted for.

**The one row that scales with players rather than with references is `AuraTable`**, at 30 calls
and 60.08 points, a third of the run: one for each of the five subjects' own uptime, and one for
each of the twenty-five sample memberships. A reference shared between two samples is a different
character in each, so nothing there is shared, and nothing about it improves with a warmer cache.

The `Casts` row also speaks to the price contradiction above: sixteen pages with
`includeResources: true` for 16.00 points, 1.00 each, agreeing with the 2026-09-08 reading and not
with the 2026-09-07 one. Still recorded rather than resolved, since nothing here depends on it.

**A whole report at the default tier, 2026-09-24: 300.34 points of 3600.** `wowperf night
cW38jmwdnZfbHVL4`, no flags: 8 bosses, 19 boss fights of which 16 clear the attempt floor, 20
raiders, a trimmed death card per death and no `--deep`. Composed as the command prints it.

| Operation | Calls | Points |
| --- | --- | --- |
| `AuraTable` | 239 | 239.00 |
| `Casts` | 11 | 11.34 |
| `DamageDoneGraph` | 11 | 11.00 |
| `EnemyCasts` | 11 | 11.00 |
| `Interrupts` | 11 | 11.00 |
| `Resurrects` | 11 | 11.00 |
| `Deaths` | 5 | 5.00 |
| `RateLimit` | 2 | 1.00 |

**This reading was not taken against a cold cache, and its own call counts are how you can tell.**
Sixteen pulls need sixteen of each per-pull stream and one aura table per raider per pull, which
is 320; this run made 239 aura calls, 11 of most streams, 5 `Deaths`, and no `Fights` or
`DamageTaken` call at all. The remainder was served from a cache that earlier `raid` runs on
individual fights of this report, and a `progression` pass over one boss's attempts, had already
filled. So 300.34 is a floor for this command on this report rather than its cold price, and how
much higher a genuinely cold run lands has not been measured.

**The same report with `--no-deaths`, cold, the same day: 118.17 and 106.01 points**, two runs of
`tests/e2e/test_night_e2e.py` minutes apart, each against a fresh cache directory. 6.6 to 7.4
points a pull over 16 pulls, for the six streams every tier fetches -- deaths, damage taken,
enemy casts, interrupts, resurrections and the damage graph -- plus the report's own `Fights`
query. The 12-point spread between two runs of identical shape is the same per-query drift this
section already records for `Deaths` and `DamageTaken`, at a larger call count.

**What the two tiers say together: the death cards are the command's whole price, and
`AuraTable` is the death cards' whole price.** 239 aura calls against a cheap tier that makes
none is the entire distance between 106 and 300, and it is one call per raider per pull,
proportional to nothing else. The refinement those tables buy is real -- `held` and `faded`
against a bare `pressed` -- and it is what a reader is paying for; see
`docs/plans/2026-09-22-raid-defensive-ceiling-design.md`.

**A draw of fifty reference kills, cold, 2026-12-21: 2391.94 points of 3600.** `wowperf lab
references 3492 --difficulty 5`: Ula'tek Mythic, one bracket of the kill board read in 20 pages,
fifty kills of other guilds fetched on the lean reference profile, none refused. Composed as the
command printed it.

| Operation | Calls | Points |
| --- | --- | --- |
| `DamageDone` | 946 | 1225.25 |
| `DamageTaken` | 126 | 283.69 |
| `DamageTakenPositions` | 126 | 278.85 |
| `Casts` | 100 | 131.45 |
| `Fights` | 50 | 100.50 |
| `Abilities`, `Actors`, `Deaths`, `EnemyCasts`, `EnemyDeaths`, `Interrupts`, `Resurrects` | 50 each | 50.00 each |
| `KillBoard` | 20 | 20.20 |
| `EncounterZone` | 1 | 1.00 |
| `RateLimit` | 2 | 1.00 |

Without the board pages, the zone and the opening quota read, that is **47.39 points a kill**, an
average over fifty. The two kills priced while the slice was designed cost 54.71 and 70.62
(`docs/plans/2026-12-21-lab-references-design.md` §3.3). `DamageDone` is half the price, at 18.92
calls a kill. The whole draw ran in one hourly cycle, about 35 minutes by the quota's reset clock.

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

## Event streams `ingest.py` reads

Four rows here — enemy casts, interrupts, enemy deaths, damage taken — were verified
2026-09-04 against report `6Kx1P9GbNXrcLdHa` fight 36 by live query, first recorded in Plan B's
implementation plan (`docs/plans/2026-09-04-mplus-analysers-plan.md:34-46`) and carried here on
2026-09-06 because this file is the authority. The player-deaths row comes from the design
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
  `DamageTaken` responses for report `6Kx1P9GbNXrcLdHa` fight 36 — 11,368 damage events. Key
  frequencies: `timestamp`, `type`, `sourceID`, `targetID`, `abilityGameID`, `fight`,
  `hitType`, `amount`, `unmitigatedAmount` and `isAoE` on all 11,368; `mitigated` on 10,177;
  `buffs` on 10,138; `sourceInstance` on 5,930; `absorbed` on 5,785; `tick` on 3,766;
  `sourceMarker` on 1,335; `overkill` on 18; `blocked` on 2. An absent key means the log said
  nothing, so each reads as zero or false. `buffs` looks like `"391395.391398.391571."` — ids
  separated *and* terminated by a period. **`hitType` is an integer (1, 2 and 4 observed) and
  nothing here documents what those integers mean**, so no code may translate one.

## The event stream, probed for a death recap

Verified 2026-09-06 against report `6Kx1P9GbNXrcLdHa` fight 36, by schema introspection and by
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
  on 2026-09-08; see "Every query reports its own cost" above. 9259 of the rows carry both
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
  own cost" above. About thirty-five of those points predate the recap. The rest is one healing
  window per death, one resurrections query for the fight, and the resource flag on the casts.

## Positions, and what the resource flag adds

Measured 2026-12-19 against report `jMB8vZQWh7N6PyD1` fight 27, one of our own pulls: encounter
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
report `VMjt1LRAqaKpd2Gz` (raid lab design §6.3); this probe counted `x` and `y` only.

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

**Enemy casts with the flag carry a position on some rows.** `dataType: Casts, hostilityType:
Enemies, includeResources: true` returned 187 rows in one page for 1.00 point: 102 with
`resourceActor: 1`, 2 with `resourceActor: 2` and 83 without a `resourceActor`. `x` and `y`
appeared on 104 of the 187, which is the number of rows carrying a `resourceActor`; the probe
did not cross the two counts row by row. Whose position a row holds was not checked against a
distance, as it was for hits; by the convention friendly casts follow, a `resourceActor: 1` row
places the casting enemy. The core's `ENEMY_CASTS_QUERY` does not send the flag.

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
pre-aggregated, and its points are a rate" below measures the `graph` half. A player's damage by
target read from this stream therefore leaves out their pets until they are folded in by
`petOwner` (verified 2026-09-12).

**A partition names its patch, on this zone.** `Zone` carries `brackets`, `difficulties`,
`encounters`, `expansion`, `frozen`, `id`, `name` and `partitions`, the same list the
2026-09-15 introspection below recorded. `Zone.partitions` leads to the type `Partition`, whose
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

## Aura tables

**The buff table already carries consumable buffs.** Measured 2026-09-14 offline over the 2217
aura-table rows in this project's response cache; no query was issued. 32 match a
consumable-shaped name: five distinct flasks, `Well Fed` under **six** ability ids
(451920, 1219182, 1219185, 1232490, 1232585, 1294727) plus `Hearty Well Fed` under two more,
several `Rune of …` augment runes, `Vantus Rune: …` per-boss runes, and `Potion of Recklessness`.

**A name rule cannot identify them.** `Rune Mastery` (374585) and `Rune of Sanguination` (326808)
are Death Knight abilities. Any consumable list must be curated by id, with a verified date.

**Aura uptime comes from the table endpoint, not the event stream.** Verified 2026-09-05 against
report `6Kx1P9GbNXrcLdHa` fight 36:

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

**The raid half, measured 2026-09-15: the same, and tighter.** Report `cW38jmwdnZfbHVL4`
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
`start <= press <= end`.** Measured 2026-09-11 against the cached responses for report
`6Kx1P9GbNXrcLdHa`: of 1241 band-starts paired to a cast of the same ability within five
seconds, 842 were exactly equal. The pairing is by ability id across the whole cache rather
than per actor, because a cached `AuraTable` response carries no actor id — the actor lives in
the query variables, which are not cached — so this figure is an approximation, and the 41
later and 358 earlier pairings are as likely to be mispairings as real offsets. Same cache,
same date: 1189 pairs of bands on one aura touch or overlap, which is why drawing what one
press covered clips its own band rather than reusing the merged total `clipped_bands` computes
for `uptime_seconds_in`.

**An aura row's `guid` is the id of the buff, not of the spell cast to apply it.** Measured
2026-09-11 against the cached responses for report `6Kx1P9GbNXrcLdHa`: of 139 entries in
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

## The damage graph is pre-aggregated, and its points are a rate

Verified 2026-09-12 against report `G7MBJZfNakrcPvAx` fight 3, by schema introspection and by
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
offline and by a fresh live probe into the same cache, against report `LyKXYvVZm192TDr6` fight 9,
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
LyKXYvVZm192TDr6 --fight 9 --all-players` ran with its references cold and spent 298.65 points.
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

`analyze nd6Rz47Gj1ZPxFfm --fight 3` compared one player and spent 107.53:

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
cached Temple of Sethraliss key `nd6Rz47Gj1ZPxFfm` fight 3: a Mirror Image pet applied Frostbolt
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
`LyKXYvVZm192TDr6` fight 9 and from 132 to 454 on `nd6Rz47Gj1ZPxFfm` fight 3. Of the 284, 281
are a second removal on an interval already closed, and of the 454, 453 are; a Rune Weapon
accounts for 271 and 368. The tally now mostly counts concurrent pet copies rather than broken
pairing, so read a high orphan count on a key with pets as that, not as a failure to pair.

The e2e assertion on this pairing fails on the old key only where a pet's application and
removal carry different instance numbers on a measured boss. `nd6Rz47Gj1ZPxFfm` fight 3 is
that key: Mirror Image Frostbolt on Galvazzt.

**At a key's final kill the stream can omit one debuff's removal while writing every other's.**
Measured 2026-10-13 on `LyKXYvVZm192TDr6` fight 9: at Kyrakka's death, about 1607.45 s, the log
wrote a `removedebuff` for every other debuff on it and none for one Flame Shock, so the pairing
closed that interval at the stream's end, 1607.72 s, 0.27 s later. The boss figure is unaffected,
because a boss's measured span stops at its death. The e2e assertion therefore skips an interval
that began during the span of a boss whose death falls within `SHARED_OVERLAP_TOLERANCE_S` of the
stream's end, and still fails on one left open on a boss killed earlier in the key.

**What a council's death times cost, as the feature's own reading, 2026-10-08.**
`WclRunRepository.debuff_log` also reads `EnemyDeaths` for the fight, for the council debuff
coverage of `docs/plans/2026-10-08-council-debuff-coverage-design.md`. It was the first run with
the feature, and every other read was already cached.

`analyze nd6Rz47Gj1ZPxFfm --fight 3` spent 6.58 points:

- `EnemyDeaths`: 5 calls for 5.58
- `RateLimit`: 2 calls for 1.00

`analyze LyKXYvVZm192TDr6 --fight 9 --all-players` spent 25.30:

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

## A damage-taken table's row counts landings, not just hits

Measured 2026-09-14 against `table(dataType: DamageTaken, viewBy: Ability)` for a real raid kill.
Each entry carries `hitCount`, `tickCount`, `missCount`, `tickMissCount` and `sources` — these are
response keys inside the table's opaque JSON, the same class of field as the aura table's
`totalUptime`/`totalUses`/`bands` above, so they are documented here rather than as rows of the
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

## Gear and the secondary stat block

Measured 2026-09-14 against report `VCGkLQtPwNRA8HhD` fight 1 and report `6Kx1P9GbNXrcLdHa`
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
`talentImportCode` and nowhere else.

**`table(dataType: DamageDone, hostilityType: Friendlies, fightIDs: [N])` priced at 0.00
points** and carries the same `gear` array, so it is the cheaper route when gear is wanted
without stats. Its entries carried `abilities`, `activeTime`, `activeTimeReduced`,
`damageAbilities`, `gear`, `guid`, `icon`, `id`, `itemLevel`, `name`, `talents`, `targets`,
`total` and `type` — **not `pets`**, which the 2026-09-12 note above records on the same entry.
The discrepancy is unexplained and nothing depends on it. Called without `fightIDs` the query
fails: *"You must either provide fightIDs, or provide startTime and endTime."*

**Each `gear` element** carries `id`, `slot`, `quality`, `icon`, `name`, `itemLevel`,
`permanentEnchant`, `permanentEnchantName`, `bonusIDs` and `setID`, plus `gems` where the item has
any. All eighteen slots, 0 to 17, appear for every player.

**Slot indices, read off icon filenames** rather than assumed: 0 head, 1 neck, 2 shoulder,
4 chest, 5 waist, 6 legs, 7 feet, 8 wrist, 9 hands, 10 and 11 rings, **12 and 13 trinkets**,
14 back, 15 main hand, 16 off hand. Slots 3 and 17 were not identified.

**An item-sourced cast joins to its item by name.** Warcraft Logs names an on-use trinket's spell
after the item. Against the 81 items equipped by the five players of `VCGkLQtPwNRA8HhD`, joined to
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
price recorded above. This settles the first of the three things
`docs/plans/2026-09-10-per-player-page-design.md` §13 records as blocking J2.

**`worldData.encounter(id:)` takes the dungeon's encounter id, not a boss pull's.** Measured
2026-09-10, same run: `Run.encounter_id` is 12825 and returns rows, while the `encounterID` of a
boss `ReportDungeonPull` on that same run is 3209 and returns `encounter: null` — which this
project surfaces as `WclError: The rankings response carried no encounter`. Both numbers are
called an encounter id and only one addresses a leaderboard. A query with the wrong one still
costs its point.

## `fightRankings` takes `difficulty` and `partition`, and `execution` is a deathless-kill board

Verified 2026-09-04 against the live schema (recorded in
`docs/plans/2026-09-04-mplus-comparison-plan.md`'s "Verified schema" table) and again 2026-09-13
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
as the aura table's `totalUptime`/`totalUses`/`bands` above, so they are documented here rather
than as rows of the machine-checked table: nothing in `queries.py` selects them by name, because
`fightRankings(...)` returns a `JSON` scalar with no sub-selection to check against.
`ReferenceKillRow.duration_seconds` divides `duration` by 1000, exactly as `SpeedRow` does.

**Corrected 2026-09-14: `fightRankings` echoes no `difficulty` per row.** The paragraph above
used to list `difficulty` alongside `size`, `duration` and `deaths` as a field the row itself
carries, on the strength of an entry "verified... 2026-09-13 against a real raid encounter."
That entry was wrong. Measured live against report `cW38jmwdnZfbHVL4`, both fight 2 (encounter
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
`difficulty: 5`. On report `DJfap6RcYKhPGHXZ`, whose two raid encounters differ in little else:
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
encounter 3470 is the same one this file already names "Heroic" below, from report
`cW38jmwdnZfbHVL4` fight 2, requested with `difficulty: 4` — the zone (id 53, "The Venomous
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

Measured 2026-09-14 against report `cW38jmwdnZfbHVL4` fight 2 (encounter 3470, Heroic, 20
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
errors"** below, which reads "WoW has `dps`, `wdps`, `playerscore`, `hps`, `tankhps`, and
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
`sourceID`-scoped tables a live parse sample fetched for report `cW38jmwdnZfbHVL4` fight 2 —
our own subject's and four references' — each of which returned three entries with exactly one
`type: 'Boss'` among them. The boss row's position varies (first, second and third all
occurred), so nothing may assume an index. `comparison/targets._boss_share` reads the first
`Boss` row and folds any others into "everything else"; on seven tables across two encounters
there has never been another, so the behaviour is unobserved rather than known to be safe. A
two-boss encounter — a council fight — is the shape that would test it, and none has been read.

## A damage graph can be scoped to the boss, and the boss is found by `subType` and name

Introspected and measured 2026-09-27 against report `cW38jmwdnZfbHVL4`.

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

Measured 2026-12-20 against report `jMB8vZQWh7N6PyD1` fight 27, a 266.5 s Mythic wipe at Ula'tek,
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

## A boss's actor name can differ from its fight's, and a council has no boss named for it

Measured 2026-10-01 against report `6jHcTvtB4XAMGZag`: `REFERENCE_FIGHT_QUERY` on our own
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

## A night compared on every pull costs about 130 points more, measured cold

Measured 2026-10-01 against report `6jHcTvtB4XAMGZag` (Mythic, 3 bosses, 21 pulls, twenty
players), `wowperf night` at the default tier with a fresh `--cache-dir`: **705.41 points**,
against **575.80** for the same command on the same report earlier that day, before every pull
drew the mechanics sample and pace (+129.61). The operations the comparison added: `BossDamageGraph`
48 calls for 48.00 (two per council pull on each side), `AbilityTakenTable` 36 for 42.94 (21 of
our own, one per pull, plus each reference kill's), `ReferenceFight` 15 for 30.00, and one more
`EncounterKillRankings` (3 for 3.03, against 2 for 2.02). The other ~7.7 points are drift across
the streams both runs fetched (`AuraTable` 420 calls read 423.21 against 420.00). **`Fights` cost
2.01 for its one call both times**, so the fight-level `enemyNPCs` selection it now carries costs
nothing measurable. The design estimated about 100 points (`2026-10-01-raid-leader-night-design.md`
section 7).

The same day, `wowperf night cW38jmwdnZfbHVL4 --no-deaths` (Heroic, 8 bosses, 16 pulls) spent
186.09 points cold, and its comparison half alone 83.08 (`tests/e2e/test_night_e2e.py` records
the breakdown). Heroic boards offered no reference kill at size 20 for five of its eight bosses,
so most of its pulls withheld pace with no reference kill rather than reading one.

## A reference kill's roster costs one point more, read in the same lookup

Measured 2026-09-28 against the four reference kills the mechanics comparison drew for fight 30 of
`cW38jmwdnZfbHVL4` (Heroic, size 20), about 15 points.

**`friendlySpecs` names the specialisation only**, never the class: "Arcane", "Havoc", "Holy",
"Devastation". "Frost" or "Holy" alone is ambiguous, so the class comes from
`masterData(translate: true) { actors(type: "Player") { id subType } }`, whose `subType` is the class.
All four references carried 20 of 20 `friendlyPlayers` with a non-null spec, and every one resolved
against the report's player actors.

**The report's player actors are not the fight's roster.** The four reports held 370, 26, 29 and 21
player actors for 20-player fights: one report spanned a raid team's many nights. Read the roster
from `friendlyPlayers`, and the actors only as an id-to-class lookup.

**The boss-only damage graph's per-player series join on those ids.** On three references the
integer series ids equalled `friendlyPlayers` exactly; the fourth carried 21 series for 20 players,
one id with no roster entry, not identified. No series had a non-integer id other than `Total`.

**Cost:** the reference-fight lookup with `friendlyPlayers`, `friendlySpecs` and the player actors
folded in priced at 2.00 points, against 1.00 without them; the roster read on its own, as a
separate query, also priced at 2.00. Folding it in costs one point per reference.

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

## Terms of service

Read 2026-09-03 from the RPGLogs API Terms of Service. §5d prohibits scraping, building
databases, and creating permanent copies of content. §2c prohibits using multiple credentials to
multiply quota. On-demand fetching with local caching is normal use; a crawler that builds a
standing corpus of other players' logs is not.

Consequence: we never accumulate a dataset. Every reference run is fetched for one comparison and
cached only as long as it stays useful locally.

**Scoped 2026-12-19.** The consequence above binds the core commands. `wowperf lab` keeps our own
raid nights and a sample of other guilds' kills in a local store that never leaves the machine,
by the repository owner's decision of 2026-12-19. `wowperf lab purge` removes what is other guilds'
(`docs/plans/2026-12-19-raid-lab-design.md` §7.6). §2c binds both: one API client, never
several credentials.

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
against report `cW38jmwdnZfbHVL4` the same day, `Report.phases` returned six entries, one naming four phases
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
this file's opening warning exists because of exactly this shape of field.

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

## Damage-taken events name their source, and some of it is friendly

Measured 2026-09-16 on one 20-player wipe (report `cW38jmwdnZfbHVL4` fight 30), both pages of the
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
the shape of defect this file's opening warning exists for — a claim about our own code, written
without running it.

`EventDataType` offers exactly fourteen values, transcribed from the same introspection: `All`,
`Buffs`, `Casts`, `CombatantInfo`, `DamageDone`, `DamageTaken`, `Deaths`, `Debuffs`, `Dispels`,
`Healing`, `Interrupts`, `Resources`, `Summons`, `Threat`.

**The `Debuffs` stream carries player-to-player applications, and its composition is unmeasured.**
A *different* fight -- the one the section above measures death attribution on, not the one this
section's damage figures come from -- returned 610 events whose source and target were two
different friendly players,
split `applydebuff` 308, `removedebuff` 217, `refreshdebuff` 51, `applydebuffstack` 34. Several of
the most frequent ability ids resemble ordinary class debuffs rather than a passed raid mechanic,
so **this count is not yet evidence that a passed mechanic can be isolated**. Treat 610 as an
upper bound on the signal and nothing more until the composition is measured.

**Measured 2026-09-16. It is composed of ordinary class debuffs.** See the section below.

## The player-to-player debuff stream is class debuffs, measured

Measured 2026-09-16 over **every boss fight in report `cW38jmwdnZfbHVL4`: 19 fights across 8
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
`Resurrecting` (160029) from the two battle-resurrection classes, already documented above, and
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
(report `cW38jmwdnZfbHVL4`, fight 26, the subject is actor 21, who supplied the log). The ability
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

**The 610 figure above was not reproduced.** No fight in this report produced it: the two large
fights read 904 and 953, and every other fight reads 10 or fewer. Either that measurement was of a
different report, or it counted by a different rule. Recorded rather than resolved.

## A report still being logged

`ReportFight.inProgress` is a nullable Boolean. The schema committed in `math280h/go-wcl`
(`schema/schema.graphql`, read 2026-12-25) describes it: when false, the whole fight has been
uploaded. Read live on 2026-12-25 on report `cW38jmwdnZfbHVL4`, long over, by a query of its own:
false on each of its fights, and never null. The end-to-end test asks again
(`tests/e2e/test_lab_follow_e2e.py`).

Not seen yet, for want of a report read while it was being logged: whether a pull under way is listed
at all, whether its `endTime` can still move once `inProgress` is false, and how long after the pull
the list shows it. `wowperf lab follow` relies on none of the three: it leaves alone a pull said to be
in progress, and reads again one whose end has moved since it was read (`lab/follow.py`,
`pulls_to_read`). Whoever follows a live night first records here what it showed.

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
  `cW38jmwdnZfbHVL4` (Heroic, before the egg entry stopped reading Heroic pulls) and on fight 21
  of `jMB8vZQWh7N6PyD1` (Mythic), every event returned carried one of the five ids the filter
  named.
- Measured on 2026-12-22: 53.08 points for the PlayerDebuffs requests of 52 Ula'tek pulls over
  two nights, 1.02 a pull.

## The buff stream and the enemy-debuff stream on a 20-player pull

Measured live on 2026-12-25 by a throwaway probe, for
`docs/plans/2026-12-25-lab-player-page-design.md`: fight 21 of `jMB8vZQWh7N6PyD1`, a Mythic Ula'tek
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

## Ground markers

Checked 2026-12-22. Warcraft Logs' own scripting documentation for World of Warcraft lists a
`WorldMarkerPlacedEvent`, `type` `"worldmarkerplaced"`, with `icon`, `mapId`, `x` and `y` (read in
a browser; the page refuses automated fetches). The game's own advanced combat log carries the
same thing: `WORLD_MARKER_PLACED,<map>,<index 0-7>,<a>,<b>` and `WORLD_MARKER_REMOVED,<index>`,
seen in the owner's raw log of the night behind report `znq6apbDhYkWRmJ9`, where `(-b, a)` is
the marker's position in the frame of the API's `x` and `y`, within a yard of a replay-frame
calibration. That log holds 9 `WORLD_MARKER_PLACED` lines and 9 `WORLD_MARKER_REMOVED` lines,
each of the latter with nothing after the index (counted 2026-12-22).

The GraphQL API did not return one. `events(dataType: All, filterExpression: "type in
('worldmarkerplaced', 'worldmarkerremoved')")` over the whole of report `zNK6kt9XrGaMLpTc`,
185.9 minutes from its first event to its last, returned no row and cost 18.36 points: a type
filter is not cheap over a long raid report. Whether that night's log held any marker is not
known, so this does not yet show that the API withholds them; a query over the window where the
`znq6apbDhYkWRmJ9` log placed its markers would.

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
debuff finding above, and every ability in them is an ordinary class damage ability from the class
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

## `lastPhase` is a phase id; `lastPhaseAsAbsoluteIndex` is not

Measured 2026-09-16 across all 8 encounters of report `cW38jmwdnZfbHVL4`, reading one fight per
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

Measured 2026-09-18 against report `DJfap6RcYKhPGHXZ` fight 13, a Mythic Nek'zali kill, by schema
introspection and by running each query. The whole probe spent under 5 points.

**The four enums, read verbatim from introspection.** `GraphDataType` and `TableDataType` carry
the same fourteen values: `Summary`, `Buffs`, `Casts`, `DamageDone`, `DamageTaken`, `Deaths`,
`Debuffs`, `Dispels`, `Healing`, `Interrupts`, `Resources`, `Summons`, `Survivability`, `Threat`.
They differ from `EventDataType`, recorded above, in both directions: graphs and tables add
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
guessed at. The 2026-09-06 note above reached the same conclusion from a smaller window.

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

## What a whole day of this investigation cost

**14.04 points of 3600** (2026-09-16), covering four schema introspections, a report-wide `fights`
listing, and two fully paginated event streams on a 20-player fight. Introspection is cheap: the
first probe, which read all 43 `ReportFight` fields and every type name in the schema, moved the
counter by 1.00.

**An event stream is about 1.00 points a fight, whatever its size.** Measured 2026-09-16: the
`Debuffs` sweep of all 19 boss fights spent **14.00 points**, of which `Debuffs` was 13 calls for
13.00 — one call each, 1.00 each, on fights from 15.8s to 480.0s and from 2 rows to 5,254. The
six earlier fights cost 6.03 for 6 calls. The report-wide `DamageTaken` sweep of the same 19
fights spent **18.76**, higher only because the larger fights paginate: 26,606 rows on one fight
is three pages, and a page is a call.

**So deepening a whole night is projected to be cheap — this has not itself been measured.** Two
streams a fight at ~1.00 point each projects an eight-attempt night to about 20 points of 3600,
against the design's estimate of 40 to 60 for three streams. Lower only because it drops the
debuff stream that estimate priced in, not because the estimate was wrong. The one figure actually
measured for `load_progression_attempts` is a warm-cache re-run at 8.00 points: 7 `Deaths` calls
for 7.00 and 2 `RateLimit` calls for 1.00, with `Fights`, `Abilities` and `DamageTaken` all served
from cache — a re-run price, not a cold one.
