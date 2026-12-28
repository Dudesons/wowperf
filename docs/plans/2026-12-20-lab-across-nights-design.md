# The raid lab compares our nights at one boss: the wall, the players, the adds

**Status:** approved design, agreed 2026-12-20 with the repository owner in conversation, section by
section.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, slice 3 of §11 ("Across nights and by target")
and rows 2 and 3 of §5.2. That design's rule holds throughout: Python judges one pull, SQL aggregates
(§5.1), and every figure on a page carries a badge (§5.3).

## 1. The question

The night page answers "what happened tonight". The raid leader's recurring question at a progression
boss is another one: **is the wall moving?** That is, where in the fight our pulls are lost, what kills
us before the loss, who dies, and which adds we fail to kill, from one night to the next.

The first boss is Ula'tek (encounter 3492), Mythic, on two of our nights: 16 December
(`zNK6kt9XrGaMLpTc`, 25 pulls, to be provisioned) and 17 December (`jMB8vZQWh7N6PyD1`, 27 pulls,
already in the lab).

### 1.1 What the 17 December night shows

Measured 2026-12-20 by SQL over the lab database and the raw store's `Fights` payload:

- **Every pull has a loss.** 27 of 27 pulls reach their fourth roster death.
- **Ula'tek's encounter names four phases:**
  1. Stage One: Fury of the Serpent Mother;
  2. Stage Two: Children of the Doomscale;
  3. Intermission: The Shattering;
  4. Stage Three: Ula'tek's Ascension.
- **Stage Two opens at a fixed time.** On the 15 pulls that reached it, it opened between 174031 and
  174111 ms into the pull.
- **14 pulls are lost in Stage One and 13 in Stage Two.**
- **The log's `lastPhase` is not the phase of the loss.** Fights 16 and 19 read `lastPhase` 2, yet were
  lost in Stage One, at 137.5 s and 160.2 s. The pull went on dying into Stage Two after its loss.
- **The boss's percentage does not measure progress in Stage Two.** Nothing damages the boss there
  (measured 2026-12-18), and `fightPercentage` stays between 67.77 and 75.04 on the 13 pulls lost in
  Stage Two.
- **No suicide signature.** 411 deaths come after a loss, and every one of them names its killing
  ability. Ula'tek keeps the fourth-death cut, and gets no entry in `data/lab/wipe_calls.toml`.

The hand analysis of 17 and 18 December, made with session scripts and not with tested code, counted
two things that this design must find again:
- of the second wave of Blightscale Rawlings, we kill 0 to 4 of 15 per long pull;
- the two Wretches die at about 1:10 and 2:02.

## 2. Decisions taken with the owner, 2026-12-20

1. **Two parts, one design.** Part 3a compares nights over the tables the lab already holds. Part 3b
   adds two event streams, the adds and damage by target. Each part gets its own plan and its own pull
   request.
2. **The wall leads.** The page opens on how far pulls get and what kills before the loss. The players
   follow, and the adds and damage close the page.
3. **Every night, by date.** The page covers each of our nights at the boss and difficulty, in date
   order, the most recent highlighted. It is never a chosen pair.
4. **The players are named, never ranked.** The page is shared with the roster. Players are grouped by
   role and sorted by name, and each figure sits beside the same figure for the other nights. No figure
   is coloured as good or bad.
5. **Every NPC, with automatic waves.** No per-boss list of adds. A general rule cuts waves from the
   gaps between arrivals (§5.3). A per-boss file may come later, to filter or rename only.
6. **A new command.** `lab night` stays one night's anatomy. `lab boss` answers whether the wall moves.

## 3. The command and the page

```
wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]
```

- **Offline.** It reads the lab database only and spends nothing, like `lab night`.
- **Difficulty.** By default, the difficulty of our most recent pull at the boss. The command lists the
  pulls it leaves out at any other difficulty.
- **Output:** `out/lab/boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab`).
- **A night** is one of our reports (`side = 'ours'`) holding the boss at that difficulty. Nights are
  ordered by `report_start_ms`, and named by their date, `16/12`.
  - Two reports on one date are not merged. Each is named by its date followed by its report code.
- **A pull's loss** is the one the night page uses (`death_kinds.is_loss`): the fourth roster death, or
  the wipe call where it comes no later, on a boss with an entry in `data/lab/wipe_calls.toml`.
- **Three outcomes per pull:**
  - `lost`: a wipe with a loss;
  - `reset`: a wipe with no loss, abandoned before its fourth death and with no call;
  - `kill`.
  A reset is shown and counted, but enters no median of the loss. A kill counts as reaching the end and
  enters no median of the loss either.
- **Comparisons between nights are shares or rates per pull, never raw totals.** Nights hold different
  numbers of pulls: 25 on 16 December, 27 on 17 December, 33 on 14 December.
- **Medians and ranges, never means**, as on the night page.

The page, in French, holds seven sections:
1. **En-tête.** One line per night:
   - its date and its number of pulls;
   - the share of its pulls lost in each phase;
   - its best pull;
   - the median moment of the loss.
2. **Le mur** (§4.2).
3. **Ce qui tue avant la perte** (§4.3).
4. **Les joueurs** (§4.4).
5. **Les adds** (part 3b, §5.2 and §5.3).
6. **Dégâts par cible et par phase** (part 3b, §5.4).
7. **Méthode et limites.** It states every rule this design names, with the figures the code applies.

## 4. Part 3a: the wall and the players

### 4.1 Data and judgements, schema version 4

The phases and their transitions are already in each report's raw `Fights` payload. Today only
`lastPhase` reaches the `fights` table. Part 3a loads the rest and judges, in Python, at load time:

- **`phase_windows`.** One row per window of a pull: `report_code`, `fight_id`, `seq`, `phase_id`,
  `name`, `is_intermission`, `start_ms`, `end_ms`.
  - The windows come from `Encounter.phases` and `Encounter.phase_transitions`, by the core's rule in
    `domain/phase_windows.phase_at`.
  - The phase at an instant is the one the latest transition at or before it names, never the highest
    id seen. A transition list is not a ladder: one measured attempt ran 1, 2, 1, 2, 1.
  - A transition naming an id the phase list lacks gives a window with no name. The page reads it
    « phase inconnue » and keeps it.
  - A boss whose encounter names no phases gives no window, and the page shows no phase.
- **`pull_reach`.** One row per pull: `report_code`, `fight_id`, `outcome`, `reach_ms`, `phase_id`,
  `phase_name`, `since_phase_ms`.
  - `reach_ms` is the loss for a lost pull and the pull's end for a reset or a kill, in ms from the
    pull's start.
  - `phase_id` and `phase_name` are those of the phase at `reach_ms`. A loss at the very instant a
    transition opens belongs to the new phase.
  - `since_phase_ms` is the time from that phase's opening to `reach_ms`.
- **The best pull** is the lost pull whose loss comes latest, stated with its phase. The method says so.
  On a boss whose phases open on the boss's health, a later loss is not always a deeper one. That is
  recorded under §11.

**Badges.**
- The moment of the loss is `derived`, as on the night page.
- A phase and its opening come from the log, and are `measured`.
- The phase at the loss is `derived`.

### 4.2 The wall

Three charts. Colour encodes the night (§6), and the same night keeps the same colour throughout the
page.

**Phase rules.** Every chart carries a vertical rule at each phase's median opening across the pulls
that reached it, labelled with the phase's name. Its tooltip gives the range of openings. On Ula'tek
this is one sharp rule at 2:54.

1. **Pull survival.**
   - One line per night. At each second of the fight, it gives the share of the night's pulls not yet
     lost.
   - A wall shows as a steep drop.
   - Resets stay out of the curve, and the header counts them. A kill stays at the top until its end.
   - Hover is a crosshair. At the pointer's second, it gives each night's share and its count, as
     « 9 pulls sur 26 ».
2. **Where each pull is lost.**
   - One row per night, one point per pull at the moment of its loss. Clusters of points are the walls.
   - Hover on a point gives:
     - the pull's fight id;
     - the moment of the loss and its phase;
     - the losing death's kind and killing ability;
     - the deaths before the loss;
     - the boss's percentage, read from the log.
3. **Pull after pull.**
   - Small multiples, one per night. The x axis is the pull's rank in its night, and the y axis is the
     moment of its loss.
   - It shows whether a night learns or levels off.
   - Hover gives what chart 2 gives.

Under the charts, a table per night and per phase:
- the pulls lost in the phase, as a share of the night's pulls;
- the median moment of those losses, with its range.

### 4.3 What kills before the loss

The deaths counted are the night page's: up to and including the loss, without the fall that dates a
call (`death_kinds.before_loss`).

- **Death kinds by night.**
  - One 100 % bar per night, split by kind, in the night page's kind colours. « chute » appears only on
    a boss with an entry.
  - Each segment's tooltip gives its count and share.
  - Beside each bar, the median number of counted deaths per pull.
- **Killing abilities, a grid of ability × night.**
  - **Rows.** Every ability that carries at least 5 % of the counted deaths of at least one night. The
    rest are pooled in one row, « autres ».
  - **Row order.** By share on the most recent night, descending.
  - **Cells.** The share of counted deaths, with a small bar, and the rate per pull.
  - **A cell's tooltip** gives:
    - the count;
    - the split by kind;
    - how often the ability made the pull's first death;
    - the fight ids where it killed.
  - **No column of differences.** At about a hundred counted deaths a night, a gap of a few points would
    read as a trend without being one. The nights sit side by side, and the reader compares.

### 4.4 The players

- **Who a player is across nights.**
  - A player is keyed by name and server, as `pooled_defensives` already does. An actor id holds within
    one report only.
  - A renamed or transferred character counts as another player. The method says so.
- **A player's role** is the one they held on their most recent night.
- **Grouping.** Players are grouped by role (tank, healer, melee, ranged) and sorted by name within a
  role. Nothing ranks them.
- **Four columns per night:**
  1. pulls played;
  2. counted deaths, per pull played;
  3. how many times they were the pull's first death;
  4. at their counted deaths, how many times at least one of their own defensives was ready and
     unpressed (`death_defensives.state`).
- A night the player did not play reads « — ».
- **A cell's tooltip** lists the deaths behind it, one by one: the fight id, the moment, the killing
  ability and the kind.
- **No colour of judgement.** No red, no green, no arrow.

**Badges.** Death counts and first deaths are `measured`. The cut at the loss is `derived`. A
defensive's state is the death card's, judged in Python, and SQL only counts it.

## 5. Part 3b: the adds and damage by target

### 5.1 Two new streams, schema version 5

Both streams join `provision.fetch_pull`, so the loader replays them as it replays the others.

- **Damage done, as events:** `dataType: DamageDone, hostilityType: Friendlies`, over the pull's
  window.
  - Measured 2026-12-19 on `jMB8vZQWh7N6PyD1` fight 27: 96775 rows over 10 pages, for 10.03 points
    (`wcl-api` skill).
  - Rows come per source as logged. A pet's damage is folded into its owner through `petOwner`.
- **Enemy deaths:** `ENEMY_DEATHS_QUERY` (`dataType: Deaths, hostilityType: Enemies`), which
  `queries.py` already holds and the lab does not yet fetch. Priced at 1.00 a call in the Mythic+ runs.
- **Re-provisioning a night already in the lab** fetches only the new requests, because resumption is
  per request (`2026-12-19-raid-lab-design.md` §7.4).
  - Until a pull is re-provisioned, the loader names it incomplete, as it names any pull whose stream
    is missing.
  - About 300 points for a night of 27 pulls. This is extrapolated from the one measured pull, not
    measured.

### 5.2 An add's life

An add is one NPC actor and one instance. A missing `sourceInstance` or `targetInstance` reads 0, as
in the core. NPCs Warcraft Logs types `Boss` are not adds. They appear in §5.4 as targets. Nor is
an NPC that bears the name of an NPC typed `Boss` in the same report, a rule added on 2026-12-20
and explained in §13's decisions.

Judged in Python per pull, at load, into `add_lives`. Each row holds `report_code`, `fight_id`,
`actor_id`, `game_id`, `instance`, `arrival_ms`, `death_ms`, `wave` and `state_at_loss`:
- **Arrival.** The first moment the log shows the add, taking the earliest of three:
  - a hit we deal it (`damage_done`);
  - a cast it makes (`enemy_casts`);
  - a hit it deals us (`damage_taken`).

  The arrival is when the log first shows the add, not when it spawned, so it is `derived`.
- **Death.** Its row in `enemy_deaths`, `measured`. With none, the add was not killed.
- **`state_at_loss`.** One of three: killed before the loss, alive at the loss, or arrived after the
  loss. A kill or a reset uses the pull's end in place of the loss.
- **What the log cannot show.** An add that nobody hit, that cast nothing and that hit nobody is
  invisible. The method says so.

### 5.3 Waves

- **The rule.** Within one pull, the arrivals of one NPC type are sorted. A gap longer than *W*
  seconds after the previous arrival opens a new wave, and a gap of exactly *W* stays in the same wave.
- **Waves across pulls.** Wave *n* lines up with wave *n* of every other pull. A pull lost early simply
  has fewer waves.
- ***W* is chosen before any code depends on it.** It is set on 17 December, from the gaps between
  arrivals of the Blightscale Rawlings and the Wretches, in the hollow between the gaps within a wave
  and the gaps between waves.
  - It is checked against the hand analysis's two waves of Rawlings.
  - The constant, its measured hollow and its date go in the code and in this design's outcome.
- **The wave is `derived`.**

**On the page**, the section « Les adds » holds one table per NPC type and wave, one column per night:
- the adds that arrive per pull, as a median;
- the share killed before the loss;
- the median moment of arrival;
- the median life.

For 17 December, the row of the second wave of Rawlings must find the hand count again.

Each NPC type also opens a native `<details>` element, closed by default, so no script is needed. It
holds a lane chart:
- one lane per pull, one bar per add, from its arrival to its death, or to the pull's end if it
  survived;
- a bar's tooltip gives the arrival, the end, the life and the wave.

### 5.4 Damage by target and phase

Aggregated by tested SQL views over `damage_done`, `phase_windows`, `pull_reach` and the NPC actors:
- **For the raid.**
  - For each target and each phase, our damage per second spent in the phase, counted up to the loss.
    It is the median over the night's pulls that spent at least 10 s in that phase.
  - A boss made of several NPCs is shown one NPC per row. On Ula'tek, the boss, the tail and the heart
    share one health pool.
- **For the players.**
  - Named, grouped by role and sorted by name.
  - The share of each player's damage, up to the loss, that went to each add type, phase by phase.
  - It is a ratio of the night's sums, with the nights side by side.

**Badges.** Damage sums are `measured`. Cut at the loss, they are `derived`.

### 5.5 Measured before anything relies on it

Part 3b's plan opens on these measurements. Each is dated in the `wcl-api` skill, or in this design's
outcome section:

1. **The damage-done stream's size on disk.**
   - Today the raw store holds 458 MB for two nights.
   - The `damage_taken` table holds 177864 rows for all 27 pulls of 17 December. One pull's damage
     done holds 96775.
   - If one pull's file is large enough to matter, the owner decides whether the raw store compresses
     that stream.
2. **Which fields sum to Warcraft Logs' own damage-done total:** `amount` alone, or `amount` with what
   enemy shields absorbed. This is checked against one pull's total, not assumed.
3. **The pet's owner.** Check that the raw store holds `petOwner` for every pet that deals damage.
   Check also where the NPC actors' names, game ids and `subType` come from. The `wcl-api` skill
   records that `masterData.actors` accepts `type: "NPC"`, and that `ReportActor` carries `gameID`,
   `name`, `petOwner` and `subType`.
4. **Which of Ula'tek's NPCs carry `subType` `Boss`:** the boss, the tail (Gore Rattle) and the
   Venomous Heart.
5. ***W***, on 17 December (§5.3).

## 6. Colour and hover

- **What colour encodes.**
  - The most recent night takes the accent hue, the night before a second hue, and older nights a
    neutral grey.
  - Identity always comes from the date label, by direct label and legend, never from colour alone.
- **The palette** is run through the dataviz validator, in light and in dark, before it ships.
- **Hover.** The page uses the four hover kinds of `2026-12-19-raid-lab-design.md` §8.2:
  - the nearest mark under the pointer, which here drives the survival curve's crosshair and the lane
    chart;
  - a tooltip per mark, with keyboard focus;
  - a tooltip per grid cell;
  - a tooltip per row.

  Slice 2 shipped two of them. Tooltip text is rendered in Python, starts hidden, and the one script
  only shows and positions it.
- **New kit components**, each tested on its own:
  - a line chart with a crosshair;
  - a dot strip;
  - small multiples;
  - a lane chart.

## 7. Tests

Test first, at the three levels of `2026-12-19-raid-lab-design.md` §9.1. Fixtures use only the
sanctioned names.

- **Unit tests.**
  - **Phase windows.**
    - Transitions that go back (1, 2, 1, 2).
    - A phase id the list lacks.
    - A boss with no phases.
  - **`pull_reach`.**
    - Each of its three outcomes.
    - A loss at the instant a transition opens.
    - The phase at the loss differing from `lastPhase`.
  - **`add_lives`.**
    - Each of the three sources of arrival.
    - A missing instance.
    - Each `state_at_loss`.
    - A `Boss` NPC left out.
  - **Waves.**
    - A gap of exactly *W*.
    - A gap just above it.
    - A single arrival.
    - Two types in one pull.
  - **Views, on a small DuckDB built in the test.**
    - The survival points.
    - Shares per night.
    - A player missing from a night.
    - A renamed character.
    - The 5 % killer threshold and the « autres » row.
    - The 10 s floor of damage per phase.
  - **The page.**
    - French, with every figure badged.
    - Medians, never means.
    - No other guild's name.
    - Players grouped by role and sorted by name.
    - A boss with no entry shows no « chute ».
    - A page with a single night still renders.
- **Integration test.** Two synthetic nights of one boss in raw files, through `lab load`, then
  `lab boss` writes the page.
- **End-to-end tests, on the canonical report `cW38jmwdnZfbHVL4`.**
  - **Part 3a.**
    - The canonical wipe's phase windows tile its fight.
    - Its `pull_reach` reads `lost`.
    - The canonical kill's reads `kill`. The lab's end-to-end test provisions only the canonical wipe
      today, so this adds the kill's fetch to its cost.
  - **Part 3b.**
    - On one player of the canonical wipe, the damage-done rows sum to the total of §5.5 item 2.
    - Enemy deaths are present.

## 8. Live runs

A judgement is done only once a real log has reached each of its states. The count of each state is
reported, and a state never reached is a defect, not a quiet success.

- **Part 3a.**
  - Provision 16 December, then load both nights and write Ula'tek's page.
  - Count per night:
    - the outcomes;
    - the phase at the loss;
    - the pulls whose `lastPhase` differs from the phase at the loss. Fights 16 and 19 on 17 December
      are the known two.
  - `kill` is not expected on either night, and is reached by the canonical kill in the end-to-end test.
  - `reset` is not expected either. A cheap pre-check over cached logs looks for one before any full
    run. If none exists, the method and this design's outcome say so.
- **Part 3b.**
  - Re-provision both nights for the two streams.
  - Count the adds per type and wave, and each `state_at_loss`.
  - Find the hand analysis's counts again for 17 December, and explain any difference.
  - Write The Coiled Altar's page, which has one night, to check a single-night page.

## 9. Cost and delivery

- **Cost.**
  - Provisioning 16 December cold: about 1400 points. 17 December cost 1463.01 for 27 pulls, and
    7 December 1360.29 for 25. That is one night per hour of budget.
  - Part 3b: about 300 points per night already in the lab, extrapolated (§5.1).
- **Delivery.**
  - Part 3a, then part 3b, each with its own plan, pull request and schema version (4, then 5).
  - A database of an older version is refused with the offline rebuild command. The owner deletes it,
    and `lab load` rebuilds it from the raw store.
  - `CLAUDE.md` gains the `lab boss` row.
  - Row 3 of §11 of `2026-12-19-raid-lab-design.md` is amended when part 3b ships.

## 10. Not in scope

- **Comparison with other guilds.** That is slice 4.
- **Placement and positions.** That is slice 5.
- **A per-boss file of adds** (decision 5).
- **Ula'tek's wipe call** (§1.1).
- **A health-gated measure of depth.** The best pull is the latest loss (§4.1). See §11.

## 11. Open

- **Depth on a boss whose phases open on health.** On such a boss, the latest loss may not be the
  deepest pull. The boss's percentage would then measure depth better, within a phase, than time does.
  Ula'tek opens Stage Two on a timer, so this design does not need it, and the first such boss will
  decide.
- **The palette for older nights.** Grey holds for one or two older nights. Whether a long series
  needs more than grey waits for a page with several older nights.
- **The dot strip on a narrow screen.** Its lanes are set in thousandths of the axis, sized for the
  wide plot, where a gap of 1.2 % is about 10 px, a dot's width. At 375 px the same gap is under
  3 px, so dots crowd into clusters, against the plan's rule that nothing on the wall hides anything
  else. Each pull keeps its own mark in the night-by-night panels below the strip. Lanes set in
  pixels need the plot's width, which the page knows only once drawn, and the lab's script may only
  show, hide and position tooltips.

## 12. Outcome of part 3a

Measured 2026-12-20, against the live API and the lab's database, by Task 12 of
the `lab-across-nights-3a` plan, pull request #65.

### 12.1 Every state, per night

| Boss, night | Pulls | `lost` | `reset` | `kill` | Phase at the loss | `lastPhase` differs |
| --- | --- | --- | --- | --- | --- | --- |
| Ula'tek, 16/12 (`zNK6kt9XrGaMLpTc`) | 25 | 25 | 0 | 0 | Stage One 16, Stage Two 9 | fights 7, 25 |
| Ula'tek, 17/12 (`jMB8vZQWh7N6PyD1`) | 27 | 27 | 0 | 0 | Stage One 14, Stage Two 13 | fights 16, 19 |
| The Coiled Altar, 07/12 (`XYPqZwa1ArTkt76d`) | 25 | 25 | 0 | 0 | Stage One 7, Stage Two 12, Stage Three 6 | fights 4, 11, 19, 20, 23, 24 |

- **Fights 16 and 19 on 17 December** are the two §8 named: the log's last phase is not the phase
  the pull was lost in. Each night has such pulls, and The Coiled Altar has six.
- **The wall's lanes.** Each night's dot strip takes three lanes; the most dots in one lane are 17
  (16/12), 16 (17/12) and 19 (07/12). Ula'tek's one phase name takes one line. The Coiled Altar's
  three, Stage Two, the intermission and Stage Three, take two: the intermission opens too close to
  Stage Three to share a line, as the plan expected.
- **`kill`** occurs on no night, as §8 expected. The canonical kill reaches it in the end-to-end
  test, which passed.
- **`reset`** occurs on no night either. A search of the night findings files already written found
  a 67-second Mythic wipe with no death: `6jHcTvtB4XAMGZag` fight 11, Entombed Sentinels.
  Provisioned alone into a scratch data directory, it reads `reset`, reached at the pull's end, in
  Stage One, and its page draws it as an open dot counted beside the curve.
- **« sans phase »** occurs on no night of ours: every encounter here names its phases. A scan of
  every cached `Fights` payload read 713 raid boss pulls, 72 of them of three encounters with no
  phase list (3455, 3421, 3379). `6jHcTvtB4XAMGZag` fight 20, of encounter 3455, provisioned the
  same way, reads `lost` with no window and no phase, and its page reads « sans phase ».
- **« phase inconnue »** occurs nowhere. None of the 641 cached pulls with a phase list enters a
  phase its list lacks. The state is held by the unit tests alone until a log reaches it.
- **A phase transition at its pull's end**, which `reach_of` would read and the phase windows drop,
  occurs in none of the 1660 transitions the cached `Fights` payloads hold, over 957 fights with an
  encounter id. Nothing guards it: a pull reaching it would read that phase, 0:00 after its opening.

### 12.2 What looking at the pages found

The pages were read at 1280 and 375 px, light and dark. At 1280 px both pages read as designed:
16/12 green and 17/12 magenta on Ula'tek; The Coiled Altar's one night magenta; a phase name's
tooltip shown on hover and a dot's on keyboard focus. Four narrow-screen defects were fixed:

- **Phase names over one another** (fixture preview, `6413b0c`). The rule that puts two names on
  one line is in thousandths of the axis and cannot know the pixel width. Below 600 px each name now
  takes a line of its own, still centred on its rule.
- **The axis over the dots** (live pages, `f495714`). Three wall rows ended in an empty cell that the
  narrow two-column grid wrapped onto a row of its own. The time axis collapsed, and its labels rose
  over the last night's dots. The empty cells are now hidden there.
- **Crowded ticks** (live pages, `f495714`). The Coiled Altar's seven minutes on about 226 px ran
  "0:00" into "1:00". Below 600 px every other tick is hidden.
- **Figures hidden on a phone** (final review). Below 600 px every right-hand cell of the wall was
  hidden, among them the kind bars' count of deaths and median per pull, which the page states
  nowhere else. Only the empty cells are hidden now; the others wrap under their row.

The players table scrolls inside its card at 1280 px, by design. The dot strip's crowding on a phone
is still open, and §11 holds it.

### 12.3 Spend

- **Provisioning 16 December: 1345.92 points**, against the 1400 of §9. The breakdown is in
  `.claude/skills/wcl-api/SKILL.md`, "Rate limit".
- **The two end-to-end tests: 69.49 points**, read from the hour's spend just before and after,
  with the kill test cut short by an `httpx.ReadTimeout` from the API. **The kill test re-run alone:
  40.37 points**, and it passed. The wipe test alone was not measured apart.
- **The two single pulls of 12.1: 38.21 and 58.21 points.**

### 12.4 Where the page departs from this design

- **Roles** are tank, healer, DPS and unknown, not §4.4's tank, healer, melee and ranged. Nothing in
  the repository tells melee from ranged, and a hand-kept list of melee specs is the repository
  owner's call (plan decision 1).
- **The share of pulls lost in each phase** is stated once, in the wall's phase table beside the
  median moment, not also in the header where §3 lists it (plan decision 32).
- **The lane chart** of §6 draws one bar per add, so it ships with part 3b (plan decision 33).
- **Phase names.** Where two reports name one phase differently, the rules and the phase table use
  the latest night's name, and each pull's tooltip keeps its own log's. The design did not say.

## 13. Measured before part 3b

Measured 2026-12-20, the five items of §5.5, on 17 December (`jMB8vZQWh7N6PyD1`). The API facts,
with every figure, are in `.claude/skills/wcl-api/SKILL.md`, "What the damage-done stream sums to,
and where the tables fall short". The probe spent 25.69 points.

1. **Size on disk.** Fight 27's damage-done stream, 266.5 s, is 36.8 MB as the raw store writes
   it, against 10.36 MB for all of that pull's other raw files, and 1.9 MB under gzip. Scaled by
   pull time, a night is about 700 MB, or about 36 MB under gzip: 703 MB for 17 December, 634 MB
   for 16 December, 712 MB for The Coiled Altar on 7 December. The raw store holds 180 to 260 MB a
   night today. These night figures are extrapolated from one pull, not measured.
2. **Which fields sum to Warcraft Logs' total.**
   - A target's damage is `amount` plus `absorbed` over the rows without
     `subtractsFromSupportedActor`. Shields count: the Blightscale Spawns take most of their damage
     into them. Overkill stays inside `amount`.
   - A row with `subtractsFromSupportedActor` is the Augmentation Evoker's share of a hit already
     counted for the player it supported. Warcraft Logs moves it, per player, from the supported
     player to the Evoker.
   - The tables leave out the Blightscale Rawlings of Stage One, instances 1 to 15 on fight 27, and
     the stream keeps them. So the stream is the reference for damage by target, and Warcraft Logs'
     tables are not, on this boss.
   - **§7 changes accordingly.** The end-to-end test checks the stream's sum against a
     `targetID`-scoped table on the boss, which the tables count whole. A player's whole total
     would fail on any pull with a Stage One Rawling.
3. **The pet's owner.** The raw `Fights` payload carries no `type`, `gameID` or `petOwner`, so part
   3b adds one request per report, `ACTORS_QUERY`, already in `queries.py`. On fight 27 every pet
   that dealt damage, 47 of them, carries `petOwner`.
4. **The `Boss` NPCs** are Ula'tek, Gore Rattle and Venomous Heart, as §5.5 expected.
5. ***W* is 14 s.**
   - It was measured from two of the three arrival sources, the add's casts and its hits on us,
     over the 26 pulls of 17 December with a Rawling and the 27 with a Wretch.
   - Within a wave, no gap between arrivals exceeds 9.35 s (fight 9). Between waves, none is under
     18.62 s (fight 18). No gap falls between 10 and 15 s, and 14 s sits in the middle of the
     hollow.
   - On fight 27 the third source, our hits on the add, moved one arrival 7.1 s earlier and showed
     no instance the other two missed. The two sources missed none of the adds we hit, and they
     saw three instances that no one hit.
   - **The Rawling waves at 14 s** arrive at about 40 s (up to 8 a pull), 134 s (4 to 8), 190 s
     (5 or 6), 227 to 235 s (3 to 15) and, on fights 18 and 21 only, 260 to 266 s (3). The two
     Wretches arrive 60 to 90 s apart, so each is a wave of its own.
   - **The hand analysis's "second wave of 15" is wave 4 under this rule**, the second wave of Stage
     Two: it holds up to 15 Rawlings, 15 on fight 18 and 14 on fights 12, 21 and 22. The §5.3
     check against the hand count reads wave 4.
   - The live run re-measures the hollow with all three sources.

**Cost of part 3b, extrapolated.** The stream costs about one point per 10,000 rows. Scaled by pull
time, 17 December holds about 1.85 million rows, or about 190 points. With one enemy-deaths request
per pull and one actors request per report, re-provisioning a night costs about 220 points,
against the 300 of §9.

**Decisions taken with the owner, 2026-12-20, on these measurements.**

- **The raw store compresses the damage-done stream, and only it.** That request's file is written
  under gzip and read back through it: about 36 MB a night against about 700. Every other stream
  stays plain JSON, and no file already on disk is rewritten.
  *(Amended 2026-12-28: seven more streams are compressed, and `lab compress` converts the files on
  disk; [`raid-lab`](2026-12-19-raid-lab-design.md) §6.1.)*
- **A player's damage follows Warcraft Logs' attribution of support.** A row with
  `subtractsFromSupportedActor` counts for its source, the Augmentation Evoker, and is taken from
  the actor its `supportID` names, a pet's share from the pet's owner. A target's damage leaves such
  rows out, as the tables do. Each player then reads the share Warcraft Logs would show them.
  Damage to a friendly target counts nowhere, since §5.4 reads damage to enemies only.
- **An NPC that bears a boss's name is no add.** An actor typed NPC whose name equals the name of
  an actor typed `Boss` in the same report is left out of the adds, as the boss is. The report and
  not the pull, because the lab holds the report's actors once for all its pulls; the two differ
  only where an add shares its name with another encounter's boss. On 17 December four such
  actors act in every pull, measured offline from the report's actors and the lab's casts and
  hits:
  - two named Ula'tek, game id 268029, cast about fifty times each over 27 pulls;
  - one named Gore Rattle, game id 267418, casts 694 times over 27 pulls;
  - one named Ula'tek, game id 268956, hits us 52 times over 12 pulls.

  They would otherwise show as adds never killed and alive at every loss. The rule names no boss,
  so decision 5 holds. §5.4 follows it: the players' shares read only the add types the judge
  found, so such an NPC is never an add type there, and in the raid's table it heads the rows with
  the bosses, as a part of the boss. Its cost: an add named exactly after its boss, a clone for
  instance, would be hidden. The live run lists, per boss, every actor the rule leaves out. A
  per-boss filter file, which decision 5 allows, can come later for a boss where the rule hides a
  real add.

## 14. Outcome of part 3b

Measured 2026-12-21, against the live API and the lab's database, by Task 14 of
the `lab-across-nights-3b` plan, pull request #66. The three nights were re-provisioned into a
database rebuilt at schema version 5. Every figure below comes from a query over that database or
from the page model, and none names a player.

### 14.1 Every state, per night

| Boss, night | Pulls | Add lives | `killed` | `alive` | `after_loss` | Types | Waves, at most |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ula'tek, 16/12 (`zNK6kt9XrGaMLpTc`) | 25 | 1369 | 339 | 808 | 222 | 12 | 4 |
| Ula'tek, 17/12 (`jMB8vZQWh7N6PyD1`) | 27 | 1639 | 411 | 1011 | 217 | 12 | 5 |
| The Coiled Altar, 07/12 (`XYPqZwa1ArTkt76d`) | 25 | 546 | 34 | 482 | 30 | 3 | 5 |

Every state occurs on every night. The Coiled Altar's Manifestations of Dread and Axegrinders are
never killed: we never hit them.

- **The hand analysis's waves, found by their time.** On 17 December the first Stage Two wave of
  Blightscale Rawlings arrives between 189.6 and 191.4 s and is wave 3 in each of the 12 pulls that
  reach it. The second arrives between 227.0 and 234.9 s and is wave 4 in each of the 11. The third
  sighting moved no number from §13. A fifth wave arrives on fights 18 (260.5 s) and 21 (266.3 s).
- **The hand count, second Stage Two wave.** Arrivals, all and before the loss: 15 and 15 on fight
  18, 14 and 14 on each of fights 12, 21 and 22, as §13 counted. Other pulls: fight 13, 11 and 11;
  fight 7, 13 and 6; fight 25, 8 and 3; fights 4, 6, 9 and 27, 3, 9, 11 and 5, none before the
  loss. Kills before the loss: 1 on fight 12, none elsewhere. Kills in all: 4 on fight 18, 1 on
  each of fights 12 and 13, none elsewhere, within the hand analysis's 0 to 4 of 15. The
  difference between the two kill counts is the cut at the loss.
- **The page row of that wave, 17 December:** 14 per pull, from 3 to 15, over 7 pulls; 1 % killed
  before the loss, 1 of 77; arrival 3:56, from 3:47 to 4:04; one life, 0:26. 16 December has no
  wave 4 before a loss.
- **The Blightscale Wretches**, 17 December: the two waves' median death times are 1:09 (22 deaths)
  and 2:01 (19 deaths), against the hand analysis's 1:10 and 2:02. Those medians take every death,
  the cut not applied.
- **Which sighting gave each arrival.** 17 December: our hit 427, the add's cast 1087, its hit on us
  82, two at one millisecond 43, all three 0. 16 December: 337, 932, 21, 79 and 0. 7 December:
  the cast, 546 of 546. The Coiled Altar's adds cast as they appear: Manifestations of Dread and
  Axegrinders are never hit by us, and the first hit on a Spiteful Soulcoiler comes 0.06 s or more
  after its first cast. Recomputed from the stored streams, the stored arrival is the earliest
  sighting for all 3554 lives.
- **Lives that die before they arrive:** none, on any night. None dies at its arrival either.
- **W's hollow, re-measured with all three sightings on 17 December.**
  - Over §13's population, the Rawlings and the Wretches: no gap within a wave exceeds 10.76 s, and
    none between waves is under 18.62 s. The 10.76 s is fight 6's wave 3: its third and fourth
    Rawlings are first seen by our hits, at 192.46 s, and its fifth by its own cast, at 203.22 s.
    The two sources §13 measured saw the third and fourth later, so the gap was shorter. W keeps
    the fifth in its wave; 10 s would split it.
  - Over every type: the smallest gap between waves is 14.91 s, a Blightscale Viper on fight 22.
  - Four gaps fall between 10 and 15 s: that Rawling, and three Vipers, 10.12 s (fight 13), 10.26 s
    (fight 20) and 14.91 s (fight 22). The Vipers arrive at any moment from 20 s to 273 s into a
    pull, so their waves group arrivals that fall close together rather than a timed spawn.
  - `WAVE_GAP_MS` stays at 14 s. Every W from 10.77 s up to 18.61 s finds the same Rawling and
    Wretch waves, and 14 s sits inside that range.
- **Deaths of adds never sighted.** 7 December: Zul'jan (257911), typed `Boss`, 18 deaths in 18
  pulls. 17 December: Auto-Hammer (113831), typed NPC with `subType` Unknown, 1 death. 16 December:
  none. A life begins at a sighting, so these deaths open none; Zul'jan is one of the encounter's
  bosses. The enemy-death stream also holds deaths of actors typed `Pet`: 6, 5 and 3 on 16, 17 and
  7 December.
- **The actors the boss-name rule leaves out.**
  - 16 and 17 December, Ula'tek: the four §13 named, on each night, left out by the encounter's own
    boss names: two « Ula'tek » of game id 268029, casting about fifty times each, one of them also
    hitting us about 240 times; one « Gore Rattle » of game id 267418, casting about 700 times; one
    « Ula'tek » of game id 268956, hitting us about 50 times.
  - 7 December, The Coiled Altar: « Zul'jan » of game id 270093 and « Hex Lord Malacrass » of game
    id 270405, left out by that encounter's own `Boss` actors, 257911 and 259854. Neither casts, hits
    us or is hit.
  - No actor is left out by the boss of another encounter: each report holds one encounter in the
    lab. We hit none of them, so none heads a raid table. The four on Ula'tek are §13's, kept out by
    the rule the owner chose knowing them; the two on The Coiled Altar show in none of the three
    sightings.
- **Damage the damage views cannot see:** none, on any night. No hit targets an actor missing from
  its pull's actors, and none targets an actor that is neither an NPC, nor a player, nor a
  player's pet.
- **The actors decision 13 might have taken wrongly.** No add life belongs to an actor carrying
  `petOwner`. No NPC we hit before the loss is outside the add types, the `Boss` actors and the
  boss-named NPCs, so no target reads « (boss) » for the positive-id rule alone.
- **The floor.** Pulls under 10 s in a phase they entered: 7 December, 1 in Stage One and 2 in
  Stage Two; 17 and 16 December, 1 each in Stage Two. Such a pull is left out of the raid's medians
  and still counts in the players' shares, which sum the night. Every phase on each night has at
  least 6 pulls at or above the floor.
- **Shown types.** Weakened Doomscale, whose 7 lives all arrive after the loss, has no row, as
  decision 18 says. Two types are named « Blightscale Spawn », 265644 and 268121, and the page
  names both ids.
- **The end-to-end test's boss check** held on the canonical wipe, `cW38jmwdnZfbHVL4` fight 30:
  the stream equals the scoped table on every `Boss` NPC that pull hit.

### 14.2 Disk, load time and page size

- **Disk.** The gzipped damage-done files hold 30.69 MB for 16 December, 33.11 MB for 17 December
  and 19.18 MB for 7 December, against §13's 36 MB a night. `lab.duckdb` is 122171392 bytes after
  the three provisions. One `lab load` of 17 December grows it to 178270208, and a second leaves it
  at 176959488: DuckDB keeps the freed blocks and reuses them.
- **Load time.** `lab load jMB8vZQWh7N6PyD1`, 27 pulls, offline: 50.2 s and 48.7 s, against
  decision 31's estimate of about 2.5 minutes. The process's peak working set was 573 MB. No cache
  is needed.
- **Page size.** Ula'tek's page, two nights and 3008 add lives: 1327177 bytes, about 441 bytes an
  add, page included, against decision 19's 392. The Coiled Altar's page, one night and 546 add
  lives: 352160 bytes.

### 14.3 What looking at the pages found

The pages were read at 1280 and 375 px, light and dark.
- The waves tables read night beside night.
- A wave cell's tooltip shows on hover and on keyboard focus.
- The lane charts open. Ula'tek's 3001 bars in 572 lanes and The Coiled Altar's 546 in 75 cover
  none of one another.
- A surviving add's bar says the log saw it until the pull's end, and an add arriving after the
  loss says so.
- Every wide table scrolls inside its card, and no page is wider than 375 px.
- The Coiled Altar's page reads as one night.
- The 64 px lane label wraps onto two lines at 375 px and is never clipped.

Two defects were fixed, test first:

- **A shared name decided phase by phase** (`627fe92`). Plan decision 22 follows a name borne by
  two game ids on the page with the id. The raid's tables decided it within each phase, so the two
  Blightscale Spawns, 265644 in Stage One and 268121 in Stage Two, read bare there, while the adds
  section and the share tables named both ids. The tables now decide it over every phase together.
- **A loss under the next pull** (`f628145`). Below 600 px the end text of a lane row, « perdu à
  2:02 », wraps under its lane, and it fell below the line that closes the pull, so it read as the
  next pull's loss. The line now closes the whole row.

A fresh tab served a copy of The Coiled Altar's page from before part 3b, from the browser's
cache. A query string on the address bypassed it.

### 14.4 Where the page departs from this design

- **A lane bar's tooltip answers the bar under the pointer**, not the nearest mark of §6's hover
  kind 1, and a bar takes no keyboard focus: hundreds of tab stops would make the page unusable from
  the keyboard. The waves table gives the keyboard the medians (plan decision 19).
- **« Vie des tués »**: the waves table's life is the median over the adds killed before the loss,
  since a survivor's life ends where the log stops seeing it (plan decision 17).
- **A type shows only once one of its adds arrived before a loss**, and a wave only once one of its
  adds did. Adds arriving after the loss are counted in the type's heading and drawn on the lane
  chart (plan decision 18).
- **The raid's tables list the parts of the boss first**, every target that is no add type, and
  write « (boss) » after them (plan decision 20, after §13's decision on boss-named NPCs).
- **The 10 s floor and every median are applied in the model**, not in a view as §7 lists them
  (plan decision 15).
- **A phase with no hit, and a page with no phase**: the first keeps its heading with a note, the
  second builds no table of shares (plan decision 30).
- **W's hollow is no longer empty** with all three sightings: §14.1.

### 14.5 Spend

- **Re-provisioning the three nights: 622.85 points**, against §13's about 220 a night: 214.60 for
  16 December, 230.35 for 17 December and 177.90 for 7 December. The breakdown is in
  `.claude/skills/wcl-api/SKILL.md`, "Rate limit".
- **The two end-to-end tests: 126.03 points**, read from the hour's spend just before and after,
  against the seventy each the file's ABOUTME stated. Both passed.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-across-nights-3a` plan (pull request #65): "Decisions and deviations"

#### Settled in the design with the owner, 2026-12-20

1. **Two parts, one design.** This plan is part 3a: the tables the lab already holds, plus the two judgements of §4.1. Part 3b (adds, damage by target) gets its own plan.
2. **The wall leads**, then what kills, then the players.
3. **Every night, by date**, the most recent highlighted; never a chosen pair.
4. **Players are named, never ranked**, grouped by role and sorted by name.
5. **A new command**, `lab boss`. `lab night` stays one night's anatomy.

#### Interpretations and deviations, decided while writing this plan

1. **Roles are tank, healer, damage and unknown, not tank, healer, melee and ranged.**
   - Design §4.4 groups players as tank, healer, melee and ranged. Nothing in the repository knows melee from ranged: `data/roles.toml` lists tanks and healers, `Roles.role_of` answers `tank`, `healer` or `damage`, and the lab stores that, or NULL for a spec the log did not give.
   - This plan groups « Tanks », « Soigneurs », « DPS » and « Rôle inconnu ». Splitting DPS needs a hand-kept list of melee specs: that is the owner's call, raised in the plan's hand-off, not done here.
2. **`phase_windows.start_ms` and `end_ms` are report-relative**, on the same basis as `fights.start_ms` and every `ts`. `pull_reach.reach_ms` and `since_phase_ms`, and `phase_openings.opened_at_ms`, count from the pull's start, as design §4.1 says for `reach_ms`.
3. **A window of no length is dropped.** Two transitions at one instant leave the later-listed one's window, as `phase_at` reads that instant; a transition at or after the pull's end opens no window. Windows are not clipped at the pull's start: transitions tile the fight (measured 2026-09-18 on 104 fights, `phase_windows.py`).
4. **The phase at the reach is read from the transitions, not from the windows**, by `phase_at`'s rule, so that a phase id the list lacks keeps its id with no name, as the windows do. `phase_at` answers None for such an id, so the module cannot call it; a test holds the two equal on every instant of several transition lists, for the ids the list names.
5. **A kill is checked first.** A kill reaches its end whatever deaths came before it; a wipe with no loss is a reset; any other wipe is lost.
6. **The phase rules sit at phases whose median opening is after the pull's start.** The first phase opens at 0:00 on every pull, and a rule there marks nothing.
7. **The page's phases are those some pull was lost in, ordered by phase id, with « sans phase » last.** The encounter's own list orders phases by id (Ula'tek: Stage One 1, Stage Two 2, Intermission 3, Stage Three 4). A boss whose log names no phase reads « sans phase ».
8. **Survival.** At second *s*, a pull counts as lost when its loss came at or before *s* × 1000 ms: a pull lost at 3,5 s still stands at 3 s and is lost at 4 s. A reset is left out of the curve; a kill is never lost and stands at every second. A night of resets alone draws no curve, and a page with no curve has no crosshair.
9. **The page model counts the deaths**, as the night page's model counts its kinds: each tooltip lists the deaths behind its count, so the model reads the counted deaths row by row from the `counted_deaths` view. The views judge nothing.
10. **The killers grid.**
    - A row is an ability **id**, which holds across reports; a fall has a row of its own, apart from the other unnamed deaths, as on the night page.
    - The 5 % threshold is inclusive and compared in integers: `100 * count >= KILLER_PERCENT * night_total`.
    - A row is named as the most recent night that names its ability.
    - Order: the latest night's count, descending; then the count over all nights, descending; then the name; then the key. « autres » is last.
    - A cell's bar is as wide as its share of the largest share in the grid, as the night page's bars are of the largest.
    - A cell with no death has no tooltip.
11. **The wall's marks.** The dot strip shows lost pulls only, at their loss. The small multiples show every pull at its reach. Colour is the night; shape is the outcome: a filled circle lost, a ring reset, a square kill. The kill is not drawn in `--good`, because `--good` is the second night's green in dark mode.
12. **Nothing on the wall hides anything else.** Lanes are compared in integers, in thousandths of the axis: `1000 * (moment - last) >= gap * axis_ms`.
    - A dot closer than `DOT_GAP_PERMILLE` (12 thousandths of the axis) to the last dot of every lane opens a lane below them; each lane is `LANE_PX` (12 px) tall.
    - A phase name closer than `RULE_GAP_PERMILLE` (250 thousandths, a quarter of the axis) to the last name of every line takes the next line; each line is `RULE_PX` (16 px) tall. Found on the 7 December Coiled Altar night, where the intermission opens about forty seconds before Stage Three and the two names ran over each other.
    - The rules are ordered by their median opening, not by phase id, so the lanes read left to right.
13. **The crosshair is one hover strip per second of the axis, not focusable.** Four hundred tab stops would make the page unusable from the keyboard. The keyboard reaches the dots, the phase rules and the tables, which carry the same figures by pull and by phase.
14. **The survival lines are named by the legend, not at their ends.** Lines often end together at 0 %, where end labels would collide. Every tooltip and every other chart names its night.
15. **A first death is `death_order = 1` among the counted deaths**, as on the night page (wipe-call plan, decision 16): a pull lost at the call on its first death has no counted first death.
16. **A player's role is the latest one known.** `player_pulls` reads it with `arg_max(role, start_ms)`, which passes over a NULL role (measured with DuckDB 2.0.1 on 2026-12-20: `arg_max(r, t)` over `('tank', 1), (NULL, 2)` answers `'tank'`). The model takes the most recent night's known role the same way.
17. **One tooltip per player and night**, shared by that night's three death columns: it lists each counted death and marks the first deaths and the ready defensives.
18. **Shared code is made public rather than copied:** `night._records` becomes `records`, `night_model._ticks` becomes `ticks`, and `night_model._kind_counts` becomes `kind_counts`.
    - `kind_counts` takes the kinds themselves, `kind_counts(kinds: Iterable[LabKind], reads_falls)`, since the boss page counts the kinds of `CountedDeathFacts` and the night page those of `DeathFacts`.
    - `night_model.at_left` takes floats, since the wall places medians and half ranks.
19. **The palette, validated on 2026-12-20** with the dataviz skill's `validate_palette.js`, `--pairs all`:
    - the latest night is magenta, `--n1: light-dark(#ee7fac, #e24d8b)`; the night before is green, `--n2: light-dark(#008a17, #0aac23)`; older nights are `var(--ink2)`, the neutral ink;
    - light, against `#ffffff`: every pair passes (CVD ΔE 18.1, normal vision 36.1); `#ee7fac` warns on contrast at 2.54:1, a WARN the validator allows with relief, which here is the date label beside every swatch, the legend and the tables;
    - dark, against `#121417`: every pair passes (CVD ΔE 10.1, normal vision 38.2), every contrast at or above 3:1;
    - rejected: magenta with red failed the light normal-vision floor (14.3); violet with green passed, but violet is already « scripté » on the same page;
    - the kinds keep their own hues (blue, orange, aqua, yellow, violet, grey), which no night hue repeats.
20. **A pull's tooltip names its rank in its night and its fight id.** The design names the fight id; the rank is what the reader counts on the night page.
21. **The pulls left out at another difficulty are printed by the command, grouped by report**, not drawn on the page, as `lab night` does.
22. **The boss is named as our most recent pull names it.** The default difficulty is that pull's: most recent by `report_start_ms + start_ms`.
23. **« chute » is a kind of the page when any pull of the boss was read under a rule that reads falls** (`fights.wipe_call_suicide = 'fall'`).
24. **A night's label is its UTC date, `16/12`.** Two nights with one label, even a year apart, are both named with their report code; a night with no start time is named by its code.
25. **The canonical kill gets an end-to-end test of its own**, provisioning fight 2 only, as design §7 accepts: it adds the kill's fetch to the suite's cost.
26. **The night page's closing note is corrected.** It says the comparison with earlier nights is still to come; once `lab boss` ships, that sentence is false. It now points at `wowperf lab boss`; the other guilds stay to come.
27. **How long a phase had run is said only for a phase that opened after the pull began.** For the first phase it equals the reach itself, and « Stage One, 0:49 après son ouverture » beside « Perdu à 0:49 » says nothing.
28. **A range whose two ends are one moment is not written as a range.** The phase rule's tooltip reads « S'ouvre à 2:54 sur chacun des 15 pulls » rather than « de 2:54 à 2:54 »: on the 17 December night, Stage Two opened at the same second on every pull that reached it.
29. **Two players who share a name are each named with their server**, on the row and in the tooltip, since the design keys a player by name and server. A name no other player shares is written alone.
30. **The model module is ordered by section** (the nights and their heads, the wall, what kills, the players, then the page), so that Tasks 5 and 6 each insert one block before `# --- The page` rather than edit across the module.
31. **The CLI's second night is the fixture's report provisioned under a second code.** The fixture's API answers every code with the same report, so `lab boss` reads two nights through the real provision and load path, without a second fixture. The two nights share a date, which also exercises decision 24.
32. **The header's share of pulls lost in each phase is stated once, in the wall's phase table.** Design §3 lists it in the header and §4.2 asks for the same figure under the charts; the page states it under the charts, beside the median moment it needs, and the nights table keeps its pulls, losses, resets, kills, median loss and best pull. A figure stated twice is two claims to keep equal.
33. **The kit gains three of the four components design §6 names.** The lane chart draws one bar per add (§5.3) and ships with part 3b.
34. **The figures design §7 lists under the views are tested on the model.** The survival points, the shares per night, the player missing from a night and the 5 % threshold with « autres » are computed by the pure model (decision 9), so `test_boss_model.py` tests them on facts built in the test; `test_views.py` tests what the views do, join and count. A renamed character is a transferred one by the key: a player is `(name, server)`, so a change of either gives another row, and the test changes the server (decision 29).

### The `lab-across-nights-3b` plan (pull request #66): "Decisions and deviations"

The tasks cite these entries as "settled N" for the first list, and "decision N" for the second. "Design decision N" names an entry of the design's §2.

#### Settled in the design with the owner, 2026-12-20

1. **The §5.5 measurements are done** (design §13). This plan does not open on them.
2. ***W* is 14 s.** Within a wave on 17 December no gap exceeds 9.35 s; between waves none is under 18.62 s.
3. **A target's damage** is `amount` plus `absorbed`, over the rows without `subtractsFromSupportedActor`.
4. **A player's damage is Warcraft Logs' attribution:**
   - their own rows and their pets' rows, a pet folded into its owner by `petOwner`;
   - plus the support rows whose source is the player;
   - minus the support rows whose `supportID` is the player or one of their pets.

   Damage to a friendly target counts nowhere.
5. **`ACTORS_QUERY` is fetched once per report**, beside the fights and the abilities.
6. **gzip for the damage-done stream only.** The raw store writes that file compressed and reads it back. No file already on disk is rewritten to a new format.
7. **The end-to-end check** compares the stream's sum with a `targetID`-scoped damage-done table on the boss of the canonical wipe. It never compares a player's whole total: the tables leave out part of one add.
8. **On 17 December, the hand count's "second wave of 15" is wave 4 under the rule.**
9. **A database of schema version 4 is refused**, with the offline rebuild command. Until a pull is re-provisioned for the new requests, the loader names it incomplete.
10. **An NPC that bears a boss's name is no add** (design §5.2 and §13). An actor typed NPC whose name equals the name of an actor typed `Boss` in the same report is left out of the adds, as the boss is. The whole name must match, nothing looser. §5.4 follows it: the players' shares read only the add types the judge found, and in the raid's table such an NPC heads the rows with the bosses, as a part of the boss. The rule names no boss, so design decision 5 holds. Its cost: an add named exactly after its boss, a clone for instance, would be hidden; a per-boss filter file, which design decision 5 allows, is the remedy for such a boss, not a change of the rule.

#### Interpretations and deviations, decided while writing this plan

1. **The damage-done events query joins the core's `queries.py`**, as `DAMAGE_DONE_QUERY`.
   - It is the probe's text, with the operation name `DamageDone`.
   - The core had no events query for the stream: `DamageDoneGraph` and `DamageDoneTargets` are other requests.
   - The raw store files a response by operation name, so the name must be stable.
   - It is tested as the positions query is: operation, data type and hostility. The fixture answers by operation name, so a query that lost its filter would still pass every provisioning test.
2. **`write_atomically(path, content: str | bytes)`.** Bytes are written in binary mode. This is one atomic write rather than a second helper that would drift from the first.
3. **The compressed set is derived from `DAMAGE_DONE_QUERY`'s operation name.**
   - The file is `DamageDone.json.gz`, gzip at level 6, written with `mtime=0`, so the same responses write the same bytes.
   - A damaged compressed file raises `DamagedRawFile`, with the advice every damaged file gets: truncated, not gzip, a corrupt deflate stream, or JSON that does not parse.
   - `entries()` reads the file by the same rule as `stream_path`.
4. **The actors are replaced on every run**, as the fights and the abilities are, since a report logged further holds more actors.
   - `fetch_pull` asks for them too, so the loader's replay requires them: a report never re-provisioned has every pull named incomplete, with `Actors.json` in the reason.
   - A second run fetches three responses, not two.
5. **The `actors` table is keyed by pull.** The report's actor list is copied onto each of its pulls.
   - Every pull table is then deleted and replaced pull by pull, as the loader already does.
   - A report-level table would need its own delete and its own completeness rule.
   - The cost is about 400 rows per pull, 30,000 for a night: nothing beside 1.85 million damage rows.
   - The column `type` is stored as `actor_type`, `subType` as `sub_type` and `petOwner` as `pet_owner`.
6. **`damage_done` drops `buffs`.**
   - It is a long string on every one of about 1.85 million rows a night, and nothing reads it.
   - It stays in the raw store, and a later schema can load it.
   - Also left out: `type`, which is always `damage`; `fight`, which the key holds; `sourceMarker`; and `supportInstance`, which nothing reads. Every other field §13 found on a damage row is stored.
7. **`enemy_deaths` stores no killer instance.**
   - The 25 raid rows measured on 2026-12-20 carry none, though the Mythic+ key union of 2026-09-04 lists `killerInstance`.
   - Nothing in part 3b reads an add's killer.
8. **An add's times count from the pull's start**, as `reach_ms` does. `add_lives.arrival_ms` and `death_ms` are milliseconds into the pull.
9. **Only the three sightings of §5.2 give an arrival.**
   - The three are a hit we deal the add, a cast it makes, and a hit it deals us.
   - A copy whose only row is its death is not an add of the pull. The design's invisible add is not shown, and the method says so.
   - The live run counts such deaths, so the owner can see what the rule leaves out (Task 14).
10. **A row outside the pull's window is ignored.**
    - The lab asks for every stream over the pull's window, so on live data this changes nothing.
    - The fixture serves fixed timestamps to every pull, and fight 30's window would otherwise see fight 22's casts.
11. **The earliest death row of a copy is its death.** A death at the cut is a kill before the loss, and an arrival at the cut is alive at it. The cut is `start_ms + reach_ms`: the loss on a lost pull, the end on a kill or a reset.
12. **Arrivals of one type in one pull are sorted by arrival, then actor id, then instance**, so two copies arriving at one millisecond take a fixed order. A type is a game id.
13. **An add is an actor typed `NPC` whose `subType` is not `Boss`, whose name is not the whole name of an actor typed `Boss`, with a positive id and a positive game id.**
    - The log's Environment is typed NPC, as actor -1 with game id 0: `id -1`, `gameID 0`, `type NPC`, `subType NPC` on the actors of the report the lab's end-to-end test reads, measured 2026-12-20. It is the source of thousands of hits on us, and is no creature.
    - Players and pets are left out by type, since players are sources of hits on themselves.
    - The name rule is settled 10, the owner's decision recorded in design §13. On 17 December four such actors act in every pull and never die: two « Ula'tek » of game id 268029, one « Gore Rattle » of game id 267418, and one « Ula'tek » of game id 268956. Without the rule they would read as adds alive at every loss. A name that holds a boss's, or writes it in another case, stays an add's.
    - The names compared are those of every boss of the report, as design §5.2 and §13 word the rule: the lab holds the report's actors once for all its pulls (`PullStreams.actors`). A pull's own bosses would differ only where an add shares its name with another encounter's boss. Task 14 reports any actor a boss of another encounter left out.
    - The damage section follows the rule from the add lives, not from the views: decisions 20 and 21.
14. **The views.**
    - `phase_time` clips each phase window at the cut. It adds a « sans phase » row for the reach not covered by any window, when that is positive.
    - `target_damage` and `player_damage` put each hit in the phase of the latest window opening at or before it, `phase_at`'s rule, with an `ASOF LEFT JOIN`. This was checked on DuckDB 2.0.1 on 2026-12-20.
    - Both keep NPC targets only, and cut at the stored loss.
    - Their `is_boss` reads `sub_type` alone. The page no longer reads it, since a boss-named NPC is no `Boss` actor; the views keep it for SQL in a session, and the facts still carry it.
    - `player_damage` folds pets by `petOwner` in SQL. This is attribution, a join; it judges nothing.
15. **The 10 s floor and the medians are applied in the model, not in a view.**
    - Design §7 lists the floor under the view tests. Part 3a placed every median in the model, and a median needs the per-pull values.
    - The model tests the floor at 9,999 ms and at exactly 10,000 ms.
    - A pull that spent the floor in a phase but dealt a target nothing counts as 0 in that target's median.
16. **The model stays in `boss_model.py`**, in two new sections, `# --- The adds` and `# --- Damage by target and phase`, before `# --- The page`.
    - They read `_NightPulls`, `PullMark` and `_latest_names`. A separate module would import them back, both ways.
    - `_axis_ms` is drawn out of `_wall`, so the lane chart and the wall share one axis.
    - `_roster` is drawn out of `_roles`, so the players' share tables list players as the players' table does. The players' tests already cover `_roles`.
17. **The waves table.** A cell is one type, one wave and one night, over the adds that arrived before their pull's loss:
    - **per pull:** the median count over the pulls the wave reached, with the pull count in its tooltip;
    - **killed before the loss:** a share;
    - **arrival:** the median moment;
    - **life:** the median over the adds killed before the loss, under the header « Vie des tués », since a survivor's life ends where the log stops seeing it, not at a death.

    Its four columns share one tooltip, as the players' table's do.
18. **Which types the page shows.**
    - A type is shown when one of its adds arrived before its pull's loss.
    - Types run by those arrivals, most first, then by name, then by game id.
    - A wave is a row when one of its adds arrived before the loss.
    - Adds that arrived after the loss are counted in the type's heading only, and still drawn on the lane chart.
    - The heading's counts are over every night, and it says so: « 7 arrivés avant la perte sur toutes les soirées ».
19. **The lane chart.**
    - One lane per pull of every night, empty lanes included, so the lanes line up across types.
    - A lane stacks its bars on tracks of `TRACK_PX` (6 px): a bar overlapping an earlier one takes the next track, so no bar hides another.
    - A lost lane carries a solid mark at its loss.
    - A bar is a hover target with a tooltip of its own, design §6's hover kind 1. The target is the bar under the pointer, not the nearest mark: a bar is 4 px tall, padded to 6 px, and at least 2 px wide. Task 14 records this as a departure.
    - A bar is not focusable: hundreds of tab stops would make the page unusable from the keyboard. So each add's arrival, end and life reach the pointer alone, as the crosshair's per-second shares do. The waves table gives the keyboard the medians, not those figures. The chart's note says « au pointeur ».
    - A surviving add's tooltip gives its life too, as the time the log saw it until the pull's end.
    - It sits in a `<details>` inside its type's card, closed by default.
    - **Page size is a risk the live run measures.** Ula'tek's page covers two nights, 16 and 17 December, and their add count is not measured. The Rawling waves of design §13 hold about 40 a pull at most, so at most about 1,100 a night over 27 pulls, and the other types come on top. The code reviewer rendered a synthetic page at about 392 bytes per add at most, page included: 2,500 adds make about 1 MB and 5,000 about 2 MB.
20. **The raid's damage: one table per phase.**
    - The phases are those some pull spent the floor in.
    - Its rows are the targets hit in that phase. The parts of the boss come first: every target that is no add type the judge found, a `Boss` actor or an NPC bearing a boss's name (settled 10), since every NPC we hit before the loss was sighted. Then come the add types. Each group runs by damage taken over every night, then by name.
    - The add types are the game ids of the page's add lives, `BossRows.adds`, passed into the damage section. The rule is judged once, in `adds.py`, and no view repeats it.
    - The line's field is `part_of_boss`, not `is_boss`: it no longer means a `Boss` actor alone. The page writes « (boss) » after such a target.
    - Its columns are the nights. A cell is the median damage per second over the night's pulls that spent the floor in the phase, with the range and the pull count in its tooltip.
    - Rates are written short, in French: `1,23 M`, `45,3 k`, `850`.
21. **The players' shares: one `<details>` per add type, inside one card.**
    - Rows are the players, by role then name, as the players' table has them.
    - Columns are phase by night, over the same phases as the raid's tables.
    - The tables are those of the add types the judge found. A part of the boss has none, even when a player dealt it more than any add.
    - A cell is the player's damage to that type, over all their damage to NPCs, in that phase over that night's pulls: the night's sums, per design §5.4. A part of the boss counts in that whole.
    - « — » where they dealt no damage to an NPC in that phase that night.
22. **A name borne by two game ids on the page is followed by the game id.** It still happens under settled 10: the damage tables list a boss-named NPC we hit beside its boss, and two add types may share a name no boss bears.
23. **The page keeps its four `card chart` cards.**
    - The new charts are in `<details>` inside `card scroll` cards, so the badge test's count of 4 stands.
    - A new test requires a badge in every `<summary>`.
24. **The method gains « Adds », « Vagues » and « Dégâts »**, each stating the figure the code applies: 14 s from `WAVE_GAP_MS`, 10 s from `PHASE_FLOOR_MS`. « Adds » says that an add the log shows only in its death row is not counted (decision 9), and that an NPC bearing the name of one of the night's bosses is no add (settled 10, decision 13). « Dégâts » says that the killing blow's surplus is counted, since overkill stays inside `amount` (design §13). « Ce qui n'est pas ici » now names the other guilds and the positions.
25. **The fixture places its new rows from each pull's `startTime`**, so that both fixture pulls hold them.
    - The seven damage-done rows are a hit on a third copy, a pet's hit on a first copy, two hits on the boss, a support row, a hit on a friendly player, and a late hit 250 s in.
    - The hit on the third copy comes 2.5 s in. On fight 22 that copy's hit on us, 2 s in, comes first; fight 30's window leaves that hit out, so our hit is the first sight there. Each of the two sightings is then a copy's first sight on one pull.
    - The player's own hit on the boss keeps their total positive once the support row is taken off.
    - The late hit arrives after the loss on fight 30 under `FOUR_DEATHS`, and opens a second wave.
26. **The end-to-end table query is written in the test file**, not in `queries.py`. It checks the stream; the product never sends it.
27. **The canonical wipe now costs more.** The e2e file's ABOUTME says each test spends under seventy points cold. The controller replaces that figure with the one measured in Task 14.
28. **`BossRows`' four new fields default to `()`.** Part 3a's tests build `BossRows` without them, and a page built without them states no add and no damage. A reader that forgot a field would then draw an empty section rather than fail. Task 9's reader test and Task 12's command test are the guard.
29. **`is_boss` is `coalesce(bool_or(...), false)`** in `target_damage` and `player_damage`.
    - Both views reach `actors` through an inner join, so a hit on a target with no actor row is dropped, not read as NULL. Task 14 counts that damage, per night.
    - `bool_or` reads NULL only when every matched `sub_type` is NULL. The `coalesce` turns that into false, which the model's `bool` accepts.
30. **A phase with no hit, and a page with no phase.**
    - A phase some pull spent the floor in, where no NPC was hit, keeps its heading and gets the note « Aucun coup porté à un PNJ dans cette phase. », not an empty table.
    - With no phase above the floor, the model builds no table of shares: it would have no column.
    - The design did not say. Both came out of the command test over two nights, whose pull spends 76 s in Stage Two and hits nothing in it.
31. **Loading reads the compressed stream once per page it asks for.**
    - `ReplaySource.lookup` reads a stream's whole file for each page request. On the probe's 36.8 MB pull, a read cost 0.04 s to decompress and 0.14 s to parse, and the pull has 10 pages. That makes about 2 s a pull, or about 2.5 minutes a night.
    - No cache is added (YAGNI). Task 14 measures the real time, and the owner decides.
32. **Task 12's command test passes on its first run**, because Tasks 1 to 11 built what it exercises. It is shown able to fail by one stated change to `boss.py`, which is then restored.
33. **The page tests read the visible text through a helper, `flat`.** It unescapes the entities and collapses the spaces, since a tooltip's text runs across several tags.
