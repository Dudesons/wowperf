# What a query costs

Part of the `wcl-api` skill, whose `SKILL.md` holds the rules: every claim here carries its date.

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
the canonical raid report, the canonical kill, sent by the kill test of `tests/e2e/test_lab_e2e.py`.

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
  the canonical keystone report fight 36, five players in five distinct specialisations and none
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
  (2026-09-11, the canonical keystone report fight 36, the first such report read by a person rather
  than by a test). Composition as the command printed it: `AuraTable` 30 calls for 31.70,
  `Talents` 9 for 18.45, `Fights` 6 for 12.06, `Casts` 9 for 9.00, `Abilities` 6 for 6.00,
  `RateLimit` 2 for 1.00. **This prices a re-run, not a cold one, and the composition says so:**
  no `CharacterRankings` or `FightRankings` call at all — both leaderboards came from the
  24-hour reference cache — and no `Deaths`, `DamageTaken`, `Healing`, `Interrupts`,
  `EnemyCasts`, `EnemyDeaths`, `Resurrects` or `Actors` call, all served from our own run's
  permanent cache. The cold figure for this shape is the 190.90 above, and that reading predates
  `ee23732`, so it over-prices every `AuraTable` in it by roughly half.
- **`wowperf raid` with the parse axis, one subject, cold cache: 62.69 points of 3600**
  (2026-09-15, the canonical raid report fight 2, a 20-player Heroic kill, one specialisation
  compared). Composed as the command printed it: `Talents` 6 calls for 13.62, `Fights` 5 for
  10.04, `Casts` 7 for 7.00, `Abilities` 6 for 6.00, `AuraTable` 5 for 5.00,
  `DamageDoneTargets` 5 for 5.00, `ReportRankings` 2 for 4.00, `RaidCharacterRankings` 2 for
  2.02, and the internal frame's own streams for the rest. **Both leaderboard pages together
  cost 2.02**, which is the free-board reading of `raid.md` holding at a second boss.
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
  roster both re-priced to 1.00 point each** (2026-09-15, the canonical raid report, fight 2, one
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
  (2026-09-16, the canonical raid report, encounter 3492, `Ula'tek` -- the same boss fight 30's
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
  5.18 points of 3600** (2026-09-19, the canonical raid report, fight 30, live verification of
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
  3600** (2026-09-20, the canonical raid report, fight 30, live verification of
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
  the death event to the killing blow: 1.00 point of 3600** (2026-09-20,
  the canonical raid report, fight 30, the re-measurement in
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
  the canonical raid report, fights 26 and 8, the widened measurement in
  `docs/plans/2026-09-20-defensives-at-a-hit-design.md` §8.3). Composed as the commands printed
  them: `AuraTable` 20 calls for 20.00 on each, `Healing` 16 and 20 calls for 16.00 and 20.00,
  `ReportRankings` 2 calls for 4.00, `Talents` 1 call for 2.20, then `Casts`, `DamageDoneGraph`,
  `EnemyCasts`, `Interrupts`, `Resurrects` and, on fight 8 only, `Deaths`, at 1.00 each, and
  `RateLimit` 2 calls for 1.00. **A warm report does not make a new fight of it warm**: every
  event stream is keyed by the fight's own window, so each additional fight pays its own aura
  tables and its own streams. About 50 points a fight is the figure to plan with.
- **A cold twenty-player raid fight on an unfetched report, `--no-compare`: 61.22 points of 3600**
  (2026-09-20, the Nek'zali report, fight 7, same measurement). `Healing` 23 calls for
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
- **A cold compared keystone analysis, one player: 94.69 points of 3600** (2026-09-23,
  the Temple of Sethraliss key fight 3, a +18 Temple of Sethraliss finished in time, one specialisation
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
  points of 3600** (2026-09-23, the three-boss Mythic report, a Mythic 20-player night holding
  three bosses across 20 fights -- encounter 3445 with 12 attempts and no kill, 3470 with 2, and
  3497 with 5 and one discarded as too short). Each run reported `attempts_deepened` equal to
  `attempts_counted`, so **these are the first measured readings of a deepened night**, against
  the 40-to-60-point *projection* the design offered for that shape and the 3.01 recorded above
  for an undeepened one. The first run carries the report-wide `Fights` query the other two then
  read from cache. Dividing each total by its attempt count gives roughly 2 points an attempt;
  that is arithmetic over three totals, not a measured marginal cost, because these readings were
  taken from the summary line rather than the per-operation breakdown.
- **`wowperf raid --all-players` on a Mythic 20-player wipe, with the report already deepened by
  `progression`: 65.19 points of 3600** (2026-09-23, the three-boss Mythic report fight 26, the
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
  the canonical raid report fights 30, 26 and 8, the Nek'zali report fight 7, and the seven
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
  the lab's canonical report, 27 pulls of encounter 3492, every one a Mythic 20-player wipe; the
  raid lab's slice-1 done-criterion, Task 8 of
  the `raid-lab-foundations` plan, pull request #60). No reserve wait printed, and the hour did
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
- **The same command on a second night, cold: 1360.29 points of 3600** (2026-12-20,
  the Coiled Altar report, 25 pulls of encounter 3429, The Coiled Altar, every one a Mythic wipe, one
  pull of 15 players and the rest of 20; the raid lab's slice-2 live run, Task 10 of
  the `raid-lab-first-page` plan, pull request #63). No reserve wait printed; 2178.01 remained at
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
- **The same command on a third night, cold: 1345.92 points of 3600** (2026-12-20,
  the lab's second Ula'tek report, 25 pulls of encounter 3492, Ula'tek, every one a Mythic 20-player wipe; the
  raid lab's part-3a live run, Task 12 of the `lab-across-nights-3a` plan, pull request #65).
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
  way into the same directory, spent 58.21 (the council report, fights 11 and 20, the same
  day, its breakdown not recorded).
- **The same command on a fourth night, cold: 1828.00 points of 3600** (2026-12-23,
  the lab's third Ula'tek report, 30 pulls of encounter 3492, Ula'tek, every one a Mythic wipe). No reserve wait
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
  the raw store: 214.60, 230.35 and 177.90 points of 3600** (2026-12-21,
  the lab's second Ula'tek report with 25 pulls, the lab's canonical report with 27 and the Coiled Altar report with 25, one
  after the other in one hour; Task 14 of the `lab-across-nights-3b` plan, pull request #66).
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
have to cancel exactly. The 2026-09-07 note in `events.md` records 2.59 points for two such pages, about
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
longer fight takes, which is what the 2026-09-07 probe of `events.md` counted for this fight's friendly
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
<canonical raid report>`, no flags: 8 bosses, 19 boss fights of which 16 clear the attempt floor, 20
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

## A night compared on every pull costs about 130 points more, measured cold

Measured 2026-10-01 against the council report (Mythic, 3 bosses, 21 pulls, twenty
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

The same day, `wowperf night <canonical raid report> --no-deaths` (Heroic, 8 bosses, 16 pulls) spent
186.09 points cold, and its comparison half alone 83.08 (`tests/e2e/test_night_e2e.py` records
the breakdown). Heroic boards offered no reference kill at size 20 for five of its eight bosses,
so most of its pulls withheld pace with no reference kill rather than reading one.

## A reference kill's roster costs one point more, read in the same lookup

Measured 2026-09-28 against the four reference kills the mechanics comparison drew for fight 30 of
the canonical raid report (Heroic, size 20), about 15 points.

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
