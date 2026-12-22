# Ula'tek's eggs against the raid plan: the raid lab's first placement question

**Status:** approved design, agreed 2026-12-22 with the repository owner in conversation.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md` §6.3 (positions), §6.5 (placement views),
§8.2 and §8.3 (hover and the map component) and §11 row 5 (slice 5, placement). Its rules hold
throughout: the page is in French, boss knowledge lives under `data/lab/`, a figure on the page
comes from tested code or carries the badge `exploratoire`, and no player is named in this
repository.

This is part 5a of slice 5: Ula'tek's eggs, one plan and one pull request. The tail waves, the
other placement question the atelier answered for Ula'tek, are a later part.

## 1. The question

In Stage One of Ula'tek (encounter 3492), the raid carries eggs in two series. The raid plan
cuts the room into four quarters along its two diagonals and puts a number of carriers in each.
The raid leader wants to know, night after night:
- how many eggs were carried, how many delivered, and how many hatched, and why;
- where each egg was picked up, against the plan's quarters;
- whether each carrier keeps to their own quarter.

Slice 5's done-when (raid lab design §11) is "a placement question from Coiled Altar or Ula'tek
answered by the views". This is that question.

## 2. Decisions taken with the owner, 2026-12-22

- **Eggs first.** The tail waves (an expanding ring) come in a later part.
- **The plan's spots, with no names.** The comparison reads a tracked file under `data/lab/`.
  There is no list of which player is assigned where: that would put real names in the repository.
- **The zones are the plan's four diagonal quarters, for both Stage One series.** The pickup
  plan the raid uses (the atelier's `plan_2`) draws an X from corner to corner of the octagonal
  room: two carriers in the quarter on the boss's side, one on each side, four opposite.
- **Both pages.** The night page carries the detail pull by pull; the boss page carries one
  column per night, so the effect of a change to the raid note shows from one night to the next.
- **The debuff stream**, not damage alone (§4). The atelier's damage-only reading missed the
  venom entirely and split carries; its debuff reading gave each hatch its exact cause.

## 3. What the log shows

### 3.1 Pickups do not repeat in place (measured 2026-12-22)

Read-only probes over `lab-data/lab.duckdb`, our 52 Mythic pulls of Ula'tek from two reports
(`zNK6kt9XrGaMLpTc`, 16 December; `jMB8vZQWh7N6PyD1`, 17 December). A pickup here is the
carrier's position at the first Noxious Shell tick (1307617) after a silence of more than 3 s,
the atelier's older rule.

- The 52 pulls' position centres sit a median 6.7 yd from their common median, 12.9 at most.
- 54913 shell ticks carry a position; they give 1200 pickups.
- **Before 80 s:** 537 pickups, 9 to 12 a pull, mostly 10 or 11, against 8 carriers in the plan.
  A median 21.7 yd from the centre (1.3 to 41.1). They fall in 158 cells of 4 yd, and the 8
  fullest cells hold 17 % of them.
- **From 80 to 180 s:** 442 pickups over 44 pulls, a median 19.1 yd from the centre; 156 cells,
  the 8 fullest holding 14 %.
- **From 180 s (Stage Two):** 221 pickups over 17 pulls, a median 99.2 yd from the Stage One
  centre: another area.
- **No quarter turn explains them.** Over the first 45 s, for each of the 1326 pairs of pulls,
  the turn of 0°, 90°, 180° or 270° that best laid one pull's pickups on the other's was 0° for
  662 pairs, 90° for 235, 180° for 184 and 270° for 245. The median miss was 7.5 yd with no turn
  and 6.5 yd with the best one.

So eggs do not appear at eight fixed places, and comparing a pickup with fixed spots would
measure where the egg fell rather than what the carrier did. The owner confirmed the mechanic:
each carrier covers a zone.

### 3.2 The room (measured 2026-12-22)

Over the 358208 positions read inside the 52 pulls' Stage One windows (`phase_windows`, phase 1,
a median 172.49 s long):
- the centre of the 0.1 to 99.9 percentile extents is **(-0.1, 1552.9) yd**, with half extents
  of 43.0 yd on x and 43.9 on y;
- the reach of the 99.9th percentile projection varies only from 41.3 to 44.1 yd by direction,
  so the octagon's walls do not fix its rotation;
- the tanks stand a median (0.9, 4.6) yd from the centre, direction 78°: the boss's side is +y.

### 3.3 Carriers keep to a quarter, loosely (measured 2026-12-22)

For every angle of the quarters' first border from 0° to 85° by 5°, the share of each carrier's
pickups that fall in the quarter holding most of them, over carriers with at least 4 pickups:
- **from 0 to 75 s** (8 carriers a night, 523 pickups): 49 % at 0°, rising to 59 % at 55-60°,
  58 % at 45°;
- **from 75 to 150 s** (8 and 9 carriers, 431 pickups): 37 % to 43 %, 43 % at 45°.

Borders at 45° and 135°, an X drawn from corner to corner of a room square to the log's axes,
sit on both plateaus. The data fix the angle only within about ±15°. The atelier found 67 % and
43 % for the two series on 16 December alone.

### 3.4 The mechanic, as the atelier established it

From `out/atelier/ulatek/` (git-ignored), chiefly `hatch_truth.py`, the most recent method:
- **A carry** is the debuff Noxious Shell (1307612) on a player, applied then removed. Its damage
  ticks (1307617) land about once a second and carry the carrier's position.
- **A normal end** is the shell dropping with no hatch and no death: "delivered", inferred from
  the absence of a hatch. Rancid Yolk (1312150) also lands on a delivery and proves nothing.
- **A hatch** is Putrid Membrane (1301268) on the raid: every event of it but its removal
  (applied, refreshed, or a stack added), grouped while within 0.03 s of the group's first
  event, a group opening only where at least two players take it at one instant. A carry
  takes a hatch still free within 0.12 s of its end; failing that, a carrier who died within
  0.3 s of the end takes a free one up to 1.6 s after; failing that, a carry with a cause's
  debuff in its window takes a hatch another carry already took within 0.12 s. Two eggs
  breaking together share one mark and count as two.
- **The cause** is the debuff on the carrier from 0.6 s before to 0.06 s after the shell drops,
  in this priority: Noxious Splash (1307635, contact), Caustic Waves (1292403, the tail's wave),
  Deadly Venom (1297338, the room's edge, from about 37 yd); then the carrier's death; then
  unknown. Failing a debuff, a hit of the same ability from 0.35 s before to 0.25 s after the end
  stands in: Aspect of the Turtle hides the wave's debuff. The atelier's handoff note says
  "< 0.15 s"; the code says 0.6 s, and the code is what produced its counts.
- **A hatch matched to no carry** is an egg that hatched on the ground.
- **A hatched egg releases a Blightscale Viper**, first seen 2 to 8 s after the carry ends.
- **Counts on 16 December:** 24 hatches to the wave, 21 to contact, 11 to the venom, 24 to
  another death, 2 unknown, 3 on the ground; 89 hatches for 95 vipers. On 14 December: 36, 48,
  19, 42, 5 and 10; 190 hatches for 185 vipers.
- **Not established:** how many eggs a series holds, and why the tick rule finds 9 to 12
  pickups a series. The debuff stream counts carries exactly; §6.1 says what is done if it still
  finds more than 8.

## 4. The stream and the tables

### 4.1 The stream

One request more per pull: the players' debuffs, filtered on the server.

```
events(dataType: Debuffs, hostilityType: Friendlies, fightIDs: [$fightId],
       startTime: $startTime, endTime: $endTime, limit: 10000,
       filterExpression: "ability.id in (…)")
```

- The ids are those of the boss's entry in `data/lab/eggs.toml` (§5): the shell, the hatch and
  the three causes.
- `PullProfile` gains `debuffs: bool`, true for `OURS` and false for `REFERENCE`. The request is
  made only for a pull of ours at a boss with an entry. Other bosses and other guilds' kills
  cost nothing more.
- `fetch_pull` makes the request, so the raw store's rule holds: a pull is complete when every
  request it makes has its answer on disk. A pull of ours at Ula'tek provisioned before this part
  lacks one answer; `lab load` names it incomplete, and the next `lab provision` fetches that
  answer alone.
- **Verified offline, 2026-12-22, on the responses the atelier fetched for 14 to 17 December
  and kept in its scratch caches.** The filter works on the server: 85 pages fetched with the
  six-id filter of `egg_auras.py` held only those ids (12817 events), and 83 fetched with
  Membrane alone held only 1301268 (12521 events), where 19 unfiltered pages of the same
  stream held 49 distinct ids. The events' types are `applydebuff`, `removedebuff`,
  `refreshdebuff` and `applydebuffstack`. Every event carries `timestamp`, `type`, `sourceID`,
  `targetID`, `abilityGameID` and `fight`; some carry `stack`, `sourceInstance`,
  `targetInstance`, `sourceMarker`, `targetMarker`, `pin` or `absorb`. The shell's 1403
  applications met 1401 removals and no refresh. The provisioning task records this in the
  `wcl-api` skill with its date.
- **Not verified: the cost.** About one point a pull is an estimate, so about 60 points for both
  nights with their report lists. The re-provision prints the real figure by operation.

### 4.2 The tables

`SCHEMA_VERSION` moves from 7 to 8. The lab refuses a version 7 file and says to delete it and
run `lab load` again, as before; the owner moves the old file.

- **`debuffs`**, raw: report_code, fight_id, ts, type, ability_id, source_id,
  source_instance, target_id, target_instance, stack: the keys §4.1 saw, less the markers,
  `pin` and `absorb`, which nothing reads.
- **`eggs`**, written by the judge at load as `death_kinds` and `add_lives` are
  (`judge.py`). One row per carry, one application of Noxious Shell on one player, and one row
  per egg that hatched on the ground:
  - series;
  - carrier, none for a ground egg;
  - pickup instant, x and y, quarter and neighbouring quarter (§6.4), none for a ground egg or a
    pickup without a position;
  - end instant;
  - outcome: delivered, hatched, carrier died (the carrier died within 0.3 s of the end and no
    hatch matched), after the loss, or, for a ground egg, ground;
  - cause of a lost egg, hatched or with its carrier dead: contact, wave, venom, carrier's
    death, unknown; and what it was read from: a debuff, the killing blow, or a hit.
- **`eggs_hatched_after_stage_one`**, written beside `eggs`: report_code, fight_id, carrier and
  application instant of each carried egg whose hatch was read past Stage One's end (§6.5).
  *(Amended 2026-12-22, after the live run: the table came with the matching past Stage One's
  end, so that the cross-check with the vipers can leave those hatches out. It changes no other
  table, so `SCHEMA_VERSION` stays 8.)*

## 5. The eggs file and its calibration

### 5.1 `data/lab/eggs.toml`

One entry per boss, naming no one, with the date it was verified:
- **ids:** the shell (1307612), the hatch (1301268), the causes in priority order (contact
  1307635, wave 1292403, venom 1297338), and the Blightscale Viper's game id for the cross-check,
  261915 (read 2026-12-22 from the lab's NPC rows of our two nights: 250 lives over 49 pulls);
- **windows:** hatch grouping 0.03 s and at least 2 targets; matching 0.12 s, or 1.6 s with a
  carrier's death within 0.3 s; cause by debuff from 0.6 s before to 0.06 s after; cause by
  damage from 0.35 s before to 0.25 s after; a pickup's position within 1.5 s of the
  application;
- **series:** a shell applied more than 35 s after the previous one opens the next series; only
  the Stage One window counts; *(Amended 2026-12-22, after the live run: the gap ran from the
  last moment any shell was held. On 16 December, fights 5 and 23 each read one series of 16
  carries, a long carry having bridged the gap between the two. The owner approved the change.)*
- **the room:** the centre in yards, the angle of the X's arms, the tolerance band (3 yd), and a
  line saying how it was calibrated;
- **the plan, for one difficulty:** `difficulty = 5`, and for each quarter its name (haut, bas,
  gauche, droite), its direction and its planned carriers (2, 4, 1, 1). The entry also lists the
  difficulties whose logs its ids were checked against,
  `difficulties = [5]`; a pull at another difficulty is read as on a boss with no entry: no
  debuff request, no eggs, no section. *(Amended 2026-12-22: this design first held the ids at
  every difficulty. The canonical Heroic wipe, `cW38jmwdnZfbHVL4` fight 30, carries the hatch but
  no Noxious Shell, and shell auras our Mythic nights never show.)* A difficulty listed beside the
  plan's would show its eggs without the comparison to the plan.

The loader refuses an entry missing any of these, naming what is missing, as
`wipe_calls.toml`'s does.

### 5.2 The calibration, in two steps

**From the data (§3.2, §3.3):** the centre (-0.1, 1552.9) yd; the boss's side +y; the arms at
45° and 135°, which is both the plan's geometry and where both series keep their quarters best.

**From one replay screenshot:**
- **Left and right.** The plan is symmetric: one carrier on each side, a tail on each side.
  Nothing in the positions says whether +x is the plan's left or its right. Got wrong, the page
  would put each side's carrier on the other side.
- **The exact rotation**, which the data fix only within about ±15°.

The procedure is raid lab design §6.3's, already used on Coiled Altar: a frame of the replay at
a moment where the ground markers (cross, square, skull, moon) and a few players show, mapped
onto the log's frame. The Warcraft Logs site shows the in-app browser a bot check, so the owner
takes the screenshot.

### 5.3 The tolerance band

A pickup within 3 yd of an arm of the X belongs to both neighbouring quarters; at the centre,
to all four. It is then never out of its quarter. 3 yd is about the accuracy of a calibration
from a screenshot (2 to 3 yd on Coiled Altar), so no pickup is held against a carrier for a
degree of calibration.

## 6. The judgements

Each is tested Python, in a module of its own, `src/wowperf/lab/eggs.py`, called by the judge at
load. Every threshold comes from the file.

### 6.1 The carry

From the application of Noxious Shell on a player to its removal. It counts only when it starts
in the Stage One window and before the pull's loss (`reach_ms`: the fourth death, or the wipe
call when it comes earlier, as everywhere in the lab). Ending after the loss, its outcome is
"after the loss" and it counts among no hatch.

**The first load counts the shell applications per series.** If more than 8 a series remain,
the reason is found (an egg taken twice, a substitute, a re-application) before the page calls
them eggs rather than carries.

### 6.2 The series

The first shell of Stage One opens series 1. A shell applied more than 35 s after the previous
one opens the next. How long any shell was held plays no part. *(Amended 2026-12-22, after the
live run: the gap ran from the last moment any shell was held. On 16 December, fights 5 and 23
each read one series of 16 carries, a long carry having bridged the gap between the two; on
fight 23 one shell was held from 15.6 s to 134.4 s. The owner approved the change.)*

Measured 2026-12-22 on the atelier's 86 distinct cached pages holding the shell: of the 89
stretches from the moment no shell is held to the next application, 11 last under 15 s, one 20
to 25 s, one 30 to 35 s, and 76 at least 40 s. The 20 s first proposed would have cut a series
in two.

### 6.3 The pickup

The carrier's first position at or after the application, within 1.5 s, from the `positions`
view (their casts and the hits they take, the shell's ticks among them). Without one, the pickup
counts, has no quarter, and the page says so.

### 6.4 The quarter

From the pickup's angle around the centre. Within 3 yd of an arm, the neighbouring quarter too;
at the centre, all four.

### 6.5 The hatch and the ground egg

Every Putrid Membrane event but a removal, in Stage One: grouped while within 0.03 s of the
group's first event, a group opening only where at least 2 players take it at one instant. The
atelier also opened a group when 2 players or fewer were alive; before the loss, the fourth
death, a raid of 20 never is, so that clause is left out.

A carry judged before the loss is matched against the hatches up to its end plus the widest
matching window (1.6 s), even past Stage One's end. Such a hatch is never a ground egg, and the
cross-check with the vipers (§6.8), counted in Stage One, leaves it out. *(Amended 2026-12-22,
after the live run: hatches were read in Stage One only. On 17 December, fight 7 holds a carry
from 92.8 s to 184.5 s while Stage One ends at 174.0 s, and it was called delivered without the
hatches after 174.0 s being read. The owner approved the change.)*

Carries are matched in the order of their ends, as `hatch_truth.py` does:
1. a hatch no carry has taken, within 0.12 s of the end;
2. failing that, when the carrier died within 0.3 s of the end, a free hatch from 0 to 1.6 s
   after it;
3. failing that, when a cause's debuff landed in the carry's window (§6.6), a hatch another
   carry already took, within 0.12 s: two eggs broken together share one mark and are two
   hatches.

A carry matched is **hatched**. Unmatched, it is **carrier died** when its carrier died within
0.3 s of the end, and **delivered** otherwise. A hatch no carry took is a ground egg when it
falls inside Stage One and at or before the loss.

### 6.6 The cause

For a lost egg, hatched or with its carrier dead, tried in this order:
1. the causes' debuffs on the carrier (any event but a removal) from 0.6 s before to 0.06 s
   after the end: contact if one is Noxious Splash, else wave, else venom;
2. failing one, the carrier's killing blow, when they died within 0.3 s of the end and it was
   one of the three abilities;
3. failing that, a hit of the three on the carrier from 0.35 s before to 0.25 s after the end,
   in the order contact, wave, venom (Aspect of the Turtle hides the wave's debuff);
4. failing that, the carrier's death, when they died within 0.3 s of the end;
5. otherwise, unknown.

The row records whether the cause came from a debuff, the killing blow or a hit. One departure
from `hatch_truth.py`: for a carrier dead with no hatch it skipped step 1; here every lost egg
reads the same chain.

### 6.7 The habitual quarter

Computed when the page is built, not at load: the quarter holding most of a carrier's located
pickups over the night, both series together, from 4 pickups. A tie gives no habitual quarter,
and the page says so. A pickup is out of its quarter when neither its quarter nor its
neighbouring one is the habitual quarter.

### 6.8 The vipers

`add_lives` already holds a row for every NPC. The cross-check counts the Blightscale Viper's
rows arriving in Stage One before the loss, beside the hatches.

### 6.9 Badges

- Pickups, and the vipers' line: **measured**.
- Delivered, a shell removed with no matched hatch: **derived**, an inference from an absence.
- Hatches, their causes, the quarter and the habitual quarter: **derived**.

## 7. The pages

The section shows only for a boss with an entry in `eggs.toml`. The page models
(`night_model.py`, `boss_model.py`) make every decision; the template loops. The page's script
is today's: it shows, hides and positions pre-rendered tooltips, hidden at first, and nothing
more.

### 7.1 The night page, « Les œufs »

1. **A table by pull and series**, 52 rows for a 26-pull night: pull, série, portés, livrés,
   éclos by cause (contact, vague, venin, mort du porteur, inconnue), au sol, hors quart. The
   pull's number links to its map.
2. **A small map per pull, in a grid**, all at one scale (±46 yd around the centre), the boss's
   side up, left and right as the screenshot fixed them:
   - the octagon and its X as the background;
   - one mark per pickup, round for series 1, a diamond for series 2;
   - **the colour is the outcome**: six hues, delivered in a neutral one, then one per cause, in a
     fixed order, the palette validated with the `dataviz` skill's script in light and dark mode;
   - **a ring marks a pickup out of the habitual quarter**: a second encoding, not colour alone;
   - under the map, one line counting the ground eggs and the pickups without a position;
   - each mark's tooltip: the carrier, the instant, the quarter (and « sur la ligne »), the
     outcome and cause, and the habitual quarter when the pickup is out of it;
   - one legend above the grid.

   It reuses the kit's `tip` and `mark` macros, with a vertical coordinate added.
3. **The quarters against the plan**, by series: for each quarter, the plan's carriers beside
   the pickups a pull (median, low and high, with the kit's `spread_text`).
4. **The carriers over the night:** pickups in series 1 and 2; habitual quarter, or « égalité »,
   or « moins de 4 prises »; the share of pickups in it; hatches by cause.
5. **The cross-check:** hatches counted against vipers arrived, with its badge.

### 7.2 The boss page

An « Les œufs » section in the part about our nights, one column per night as the other
sections have. For each series: carries a pull (median, low and high), the share delivered,
hatches by cause, the share of pickups in the habitual quarter.

The part comparing us with other guilds' kills has no eggs section, and one sentence says why:
their debuff stream is not fetched.

### 7.3 Width

The lab's tables already overflow at 1280 px (« Les adds », « Les joueurs »). The table by pull
has 11 columns; it is held inside the section's width and checked in the browser at 1280 px.

## 8. Tests

**Unit, on events built by hand.** Every threshold is tested just below, at and just above:
the series at 35 s, the pickup at 1.5 s, the band at 3 yd, the grouping at 0.03 s and 2 targets,
the matching at 0.12 s, 0.3 s and 1.6 s, the cause windows. Every state is reached:
- delivered, hatched, carrier died, ground egg, after the loss;
- the five causes, read from a debuff, the killing blow and a hit;
- in the quarter, on the line, out of it, no position;
- habitual quarter, tie, fewer than 4 pickups.

**The file and the provisioner.** The loader refuses an incomplete entry. The stream is asked for
our pulls at a boss with an entry only, never for a reference. The filter carries the file's ids.

**Integration.** A test raw store runs through the load (schema 8, `debuffs` and `eggs`) and both
pages, under the lab's page rules (`tests/lab/page_rules.py`). Test names are the sanctioned
ones.

**End to end.** `tests/e2e/test_lab_e2e.py` gains the debuff stream on the canonical wipe
(`cW38jmwdnZfbHVL4` fight 30, Ula'tek, Heroic) and checks that `eggs` fills. The local cache
holds 464 shell ticks on a fight 30, most likely this one; the test's first live run settles it.
If that fight holds no shell, the owner is asked before another report is chosen.

*(Amended 2026-12-22: the first live run found no shell on that fight, a Heroic pull, and the
egg entry now lists only the difficulties its ids were checked on (section 5). The canonical
wipe checks that a Heroic pull is not read for eggs, and a third test reads the eggs of one
Mythic pull of ours, `jMB8vZQWh7N6PyD1` fight 21, which `CLAUDE.md`, Test Data, names.)*

## 9. Live run

After the re-provision of 16 and 17 December, the frequency of every reachable state, night by
night, read against the atelier's counts for 16 December (§3.4). Every difference is explained.
A state that never occurs is a defect until it is explained.

## 10. Plan order and spend

1. `eggs.toml` and its loader.
2. The provisioner: the request, `PullProfile.debuffs`, and the dated record in `wcl-api` of
   what §4.1 verified offline.
3. Schema 8: `debuffs` and `eggs`.
4. `eggs.py`: series, carry, pickup, quarter, hatch, cause, ground egg.
5. The habitual quarter and the aggregates.
6. The night page's section, with the map and the validated palette.
7. The boss page's section.
8. Left, right and the rotation from the owner's replay screenshot.
9. The end-to-end test, the live run, `CLAUDE.md`, and this design's outcome section.

Each live spend waits for the owner's yes: the re-provision of two nights, about 60 points
estimated; the end-to-end test, 126.03 points measured cold on 2026-12-21, plus the stream. The owner moves the old database before the schema 8 load.

## Departures from the raid lab design

- **No `zones` table yet.** §6.2 planned one, loaded from a data file, with circles, rectangles
  and polygons. The quarters are none of those, and one question does not make a general table:
  they live in `eggs.toml`. A zones table waits for a second question that needs one.
- **Judged in Python at load, not in SQL views.** §6.5 listed placement views. Whether a pickup
  is in its quarter is a judgement on one pull, so it follows §5.1's rule: Python judges one pull,
  SQL aggregates.

## Not in scope

- Stage Two's shells.
- Other guilds' eggs.
- The tail waves: the next part of slice 5.
- A list of who is assigned where.
- Coiled Altar's placement questions.
- A geometry library.

## Outcome, 2026-12-22

The live run of section 9, on the database rebuilt at schema 8. Every figure here was printed by
the commands themselves or by a scratch script reading `lab-data/lab.duckdb` read-only.

### The spend

| Step | Points |
| --- | --- |
| Task 9, the ground-marker probe over `zNK6kt9XrGaMLpTc` | 18.36 |
| Task 9, the replay frame's read | 3.06 |
| Task 10, the end-to-end tests' first live run (0 passed, 2 failed) | 86.86 |
| Task 10, their second live run (3 passed) | 194.39 |
| Task 11, `lab provision zNK6kt9XrGaMLpTc` | 30.56 |
| Task 11, `lab provision jMB8vZQWh7N6PyD1` | 32.54 |

Together 365.77. Each provision fetched one response a pull, its players' debuffs, and read the
report's fight list (2.01), abilities (1.00) and actors (1.00) afresh, with two quota reads
(1.00, the closing one unpriced). The stream itself, 25 and 27 `PlayerDebuffs` calls for 25.55
and 27.53 points, cost 53.08 points for 52 pulls, 1.02 a pull, against the one a pull §4.1
estimated; the `wcl-api` skill records it. The hourly counter, read before and after each
provision, moved by 32.56 and 34.54: the provision's closing quota read and the reading's own are
not in its breakdown. `XYPqZwa1ArTkt76d`, the Coiled Altar night the schema 7 database also held,
came back offline with `lab load`, 25 pulls, spending nothing.

### The counts, night by night

| | 16 December, `zNK6kt9XrGaMLpTc` | 17 December, `jMB8vZQWh7N6PyD1` |
| --- | --- | --- |
| delivered | 287 | 326 |
| hatched, contact, from a debuff | 21 | 16 |
| hatched, contact, from the killing blow | 0 | 1 |
| hatched, wave, from a debuff | 23 | 9 |
| hatched, venom, from a debuff | 8 | 3 |
| hatched, the carrier's death | 7 | 6 |
| hatched, unknown | 2 | 0 |
| carrier died, the carrier's death | 11 | 2 |
| carrier died, wave, from the killing blow | 0 | 1 |
| after the loss | 28 | 11 |
| on the ground | 3 | 0 |
| eggs in series 1 and 2, ground eggs included | 217 and 173 | 215 and 160 |
| pickups in one quarter, on the line, with no position | 286, 96, 5 | 276, 99, 0 |
| pickups in haut, droite, bas, gauche | 88, 86, 90, 118 | 91, 92, 82, 110 |
| carriers with a habit, a tie, fewer than 4 pickups | 10, 0, 7 | 7, 3, 2 |
| pickups in the habit, out of it, not judged | 219, 153, 15 | 161, 116, 98 |
| hatches read, vipers arrived | 64, 53 | 35, 31 |

The night pages' cross-check lines read the same: 64 hatches for 53 vipers, and 35 for 31.

**How many eggs a series holds** (§3.4's open question): 8. On 16 December 44 series hold 8
carries, one 3 and two 16; on 17 December 46 hold 8 and one 7. The two short series end with
their pull: fight 22 of 16 December was lost at 94.5 s, its third carry of series 2 applied at
92.8 s; fight 5 of 17 December was lost at 28.0 s, its seventh carry applied at 23.8 s. The two
series of 16 are the first gated count below.

### Against the atelier's 16 December

| | Atelier (§3.4) | Lab, to the loss | Lab, Stage One to the pull's end |
| --- | --- | --- | --- |
| contact | 21 | 21 | 25 |
| wave | 24 | 23 | 26 |
| venom | 11 | 8 | 14 |
| the carrier's death | 24 | 18 | 32 |
| unknown | 2 | 2 | 2 |
| on the ground | 3 | 3 | 3 |
| hatches read | 89 | 64 | 89 |
| vipers arrived in Stage One | 95 | 53 | 96 |

The lab's causes count the eggs hatched or with their carrier dead, as Task 11 set them beside
the atelier's. The third column is `judge_eggs` as committed, re-run by a scratch script from the
database's own rows with the pull's end in place of its loss; with the loss, the same rebuild
reproduces the stored eggs of all 52 pulls exactly. 17 December has no atelier count in this
design and is not compared.

- **The loss.** The lab reads each pull to its fourth death or its wipe call, the atelier to its
  end. Read to the end, the hatches come to the atelier's 89 and the vipers to 96 against 95. The
  figures move on 12 pulls: fight 2 (venom 0 to 1, death 1 to 3, hatches 4 to 7, vipers 4 to 7),
  4 (vipers 1 to 8), 5 (wave 1 to 3, death 0 to 1, hatches 6 to 9, vipers 5 to 9), 9 (venom 0 to
  1, death 2 to 3, hatches 6 to 8, vipers 3 to 8), 15 (death 0 to 1, hatches 2 to 3, vipers 2 to
  3), 18 (death 0 to 1, vipers 4 to 7), 19 (vipers 3 to 4), 20 (contact 2 to 4, venom 0 to 3,
  death 0 to 1, hatches 2 to 8, vipers 2 to 8), 21 (wave 1 to 2, venom 1 to 2, death 0 to 2,
  hatches 4 to 8, vipers 3 to 8), 22 (death 1 to 4, hatches 4 to 6, vipers 3 to 6), 23 (contact
  0 to 2, death 0 to 1, hatches 2 to 5, vipers 2 to 5) and 24 (death 0 to 1, hatches 5 to 6,
  vipers 4 to 6). A viper arrives 2 to 8 s after its hatch, so a hatch shortly before the loss
  counts without its viper: hence 64 hatches for 53 vipers.
- **The split by cause, which reading to the end does not close:** contact 4 more than the
  atelier, wave 2, venom 3, the carrier's death 8. It is not traced to pulls: the atelier's
  per-pull rows are under `out/atelier/`, which holds real names and was not read. What the lab's
  side shows:
  - the atelier's five causes sum to 82 against its 86 carried hatches, its 89 less its 3 on the
    ground, so its split leaves four of its own hatches out; the lab's 86 hatched eggs, read to
    the end, sum to 86 by cause;
  - the lab's causes also count 13 eggs whose carrier died with no hatch matched, every one the
    carrier's death; whether the atelier's « another death » holds such eggs is not known here;
  - of the 86 hatched eggs, those whose carrier died within 0.3 s of the end read 19 as the
    carrier's death, 4 as contact and 3 as wave from a debuff, and 2 as wave from the killing
    blow: a chain reading the death first for them would move the last three groups to the
    carrier's death;
  - 6 hatched eggs share a hatch with another (§6.5, step 3) and count as two, as the atelier's do.
- **The cause chain's departure (§6.6)** changes no figure on 16 December: every egg whose
  carrier died with no hatch matched reads the carrier's death there, 11 to the loss and 13 to the
  end, so skipping the debuff for them reads the same. On 17 December it reads one, fight 10's
  egg, as wave from the killing blow.
- **Carries from the shell's applications.** §3.4 describes `hatch_truth.py`'s carry as the shell
  applied then removed; the plan's Task 11 says the atelier counted carries from the shell's ticks.
  Which produced the 16 December counts is not settled here. The hatches and vipers agree once
  read to the end either way.

### Every state

- **Outcomes.** Delivered, hatched, carrier died and after the loss occur on both nights; on the
  ground on 16 December only (3, fight 22). 17 December has none before the loss; read to the
  end it has 12, on fights 8, 11 and 14, all after the loss.
- **Causes.** Contact, wave, venom and the carrier's death occur on both nights; unknown on 16
  December only (2, fights 3 and 19).
- **What a cause was read from.** A debuff on both nights; the killing blow on 17 December only
  (fight 5, a hatched egg, contact; fight 10, a carrier dead, wave). **A hit, never before the
  loss.** It is step 3, reached only for a lost egg with no cause's debuff in its window and no
  cause's killing blow. On 16 December, 44 lost eggs had a cause's hit in the hit window, every
  one with the debuff too; on 17 December, 26 had both, and 2 more the hit with the killing blow.
  The 20 and 8 lost eggs read from nothing had no cause's hit within 5 s of their end. So no lost
  egg before a loss had a hit without its debuff or killing blow, the case the step was written
  for (Aspect of the Turtle hiding the wave's debuff). The stream the step reads holds the three
  ids (16 December: wave 2780 hits, venom 1099, contact 205), and the step is reachable on live
  data: read to the pull's end, fight 23 of 16 December has one hatched egg, contact, read from a
  hit, after the loss.
- **Pickups.** In one quarter and on the line on both nights. With no position, 5 on 16
  December (fights 3, 9, 14, 16 and 23) and none on 17 December: each carrier's first position
  came 1542 to 3049 ms after the application, past `pickup_within_seconds`' 1.5 s, and each had
  one 1 to 954 ms before it.
- **Habits.** Set and fewer than 4 pickups on both nights; a tie on 17 December only, 3 carriers.
  Pickups in the habit, out of it and not judged occur on both nights.

### The gated counts

| | 16 December | 17 December |
| --- | --- | --- |
| series with more than 8 carries | 2 | 0 |
| carried eggs whose carrier `egg_detail` does not name | 0 | 0 |
| names held by two or more carriers in one night | 0 | 0 |
| carries ending after their pull's first Stage One window | 0 | 1 |
| hatches in the 2 s after that window | 0 | 0 |

The window is `eggs.stage_one` over the stored `phase_windows`; the hatches are `eggs.hatches`,
run on past the window so that a group opened inside it keeps its events, counting the groups
that open in (end, end + 2 s]. Each non-zero count stops the merge until the owner decides:
- **Two series of 16 carries, 16 December fights 5 and 23, series 1.** Each holds both of its
  pull's series: no egg was taken twice by two players, and nothing was re-applied.
  - Fight 5: seven shells were applied from 15.5 s to 31.0 s and dropped by 43.4 s; one carrier
    who had delivered at 43.4 s took another at 49.9 s, held it to 65.9 s, and it hatched (wave).
    The next series' first shell came at 87.4 s, 21.5 s after that end, inside the 35 s of
    `series_gap_seconds`.
  - Fight 23: one carrier held the shell from 15.6 s to 134.4 s, its damage ticks landing in
    every 5 s from 16.6 s to 133.6 s, so a shell was held throughout, and the next series'
    applications from 91.6 s opened nothing.
  - Measured, not applied: a series opened by an application more than 35 s after the last
    application, rather than after the last moment a shell was held, cuts exactly these two pulls
    differently, each into 8 and 8, and leaves every other series of both nights as stored.
  - Outcomes and causes are not affected; on both pages, these two pulls' second series count in
    their first.
- **One carry past Stage One, 17 December fight 7.** A carry of series 2 applied at 92.8 s was
  held through Stage One's end at 174.0 s, its ticks unbroken, and removed at 184.5 s, 10495 ms
  into Stage Two. No hatch event of the pull falls between 170 s and 238.9 s, so reading hatches
  in Stage One alone missed none at its end, and `delivered` stands.

### The calibration (Task 9)

The frame is report `znq6apbDhYkWRmJ9`, fight 24, 0.579 s into the pull, mapped onto the log's
frame through two players' positions. The centre stays (-0.1, 1552.9) yd and the band 3 yd; haut
faces 90°, droite 0°, bas 270° and gauche 180°, the X's arms at 45° and 135°. Droite is the
skull and moon side, as the raid's plan names it. `data/lab/eggs.toml` records it.

### The ground markers

Section 5 expected four. The room had eight, two to a quarter, each pair centred within a degree
of its quarter's direction, their own centre 0.3 yd from the room's. The owner's raw combat log of
21 December, report `znq6apbDhYkWRmJ9`, carries them as `WORLD_MARKER_PLACED` lines, each within
0.7 yd of the replay-frame calibration. The filtered GraphQL query over `zNK6kt9XrGaMLpTc`
returned no marker row for 18.36 points. The `wcl-api` skill's « Ground markers » section holds
the details.

### Heroic pulls (Task 10a)

The canonical Heroic wipe, `cW38jmwdnZfbHVL4` fight 30, carries the hatch (1301268) and no
Noxious Shell (1307612). Its report's abilities list Malignant Shell (1295360, 1297213), which
our Mythic nights never show. So the entry lists `difficulties = [5]`, and a Heroic pull is not
read for eggs.

### The reference kills

Not drawn again. The schema 7 database, moved aside by the owner to
`lab-data/lab-schema7.duckdb`, held 63 Ula'tek Mythic kills of other guilds; bringing them back
takes `lab references 3492 --difficulty 5`, which reads the kill board again and waits on the
owner's own yes. Until then the boss page shows no comparison with other guilds.

### Waiting on the owner

- The two series of 16 carries, and whether the series rule changes.
- The carry held past Stage One on 17 December.
- The reference kills.
