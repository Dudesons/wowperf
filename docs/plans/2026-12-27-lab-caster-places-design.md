# The lab keeps where an enemy stood when it cast, and which way it faced

**Status:** approved by the owner on 2026-12-27, and built the same day.

**Amends:** `2026-12-26-lab-player-moments-design.md`, the reason its rule 6 of §2 gives, not the rule.

Every figure below but those of the live check in section 2 was measured offline, on answers earlier sessions had
kept on disk.

## 1. The question the base must answer

For this spell, at this moment, where was the caster and which way did it face? `enemy_casts` holds the moment
and the caster, never the place. The project `raid-strats` draws boss maps from `lab.duckdb`, read-only, and had
to ask Warcraft Logs again for twelve pulls to learn where Ula'tek's waves start.

## 2. What the log gives, measured

On 24 pulls of Mythic Ula'tek, 12 of ours (first 185 s) and 12 kills of other guilds (6:35 to 10:12), asked with
`dataType: Casts, hostilityType: Enemies, includeResources: true`: 3,077 rows.

| Rows | `resourceActor` | Place and `facing` |
| --- | --- | --- |
| 1,552 `cast`, every completed cast of a real enemy | 1 | the caster's |
| 27 `cast`, our Anti-Magic Zone, which the log files under the environment | 2 | **the target's**, a player of ours |
| 491 `cast`, the same Anti-Magic Zone | absent | none |
| 1,007 `begincast` | absent | none |

This explains the 104 rows of 187 the skill recorded: what lacks a place is the start of a cast, or no enemy's.

- **`resourceActor` 1 is the caster.** Ula'tek on its pedestals, the tail and the hearts cast within 0.5 yd of
  where our own hits found them on three other pulls, a separate stream. That covers the first two stages: those
  pulls never saw the last one. The place is not the target's: that player stands 15.3 yd away at the median (103
  casts).
- **`resourceActor` 2 is the target.** 0.0 yd from that player's own place at the median, 1.5 at the 90th
  percentile. Read without `resourceActor`, these rows would put a player's place under an enemy's name.
- **`x` and `y` are hundredths of a yard**, in the frame `positions` already uses.
- **The direction is `-facing / 100` radians**, 0 towards +x, counter-clockwise. Over 93 casts at a player more than
  3 yd away, it misses that player by 3.2 degrees at the median; the other sign, or a quarter turn, misses by 88 to
  90. Some casts are not aimed at their target (90th percentile: 51 degrees). Over two whole nights, the 882 wave
  casts all point into the room, within 40 degrees of its centre. The raw value is not kept within one turn: -786 to
  -158 here.
- **The flag changes no row.** On 24 pulls of 24 the answer matches `enemy_casts` row for row, in the same order.
- **It is small:** 486 rows on the largest pull of the base, so one page, and about 280 bytes a row.

**Checked again live before the build**, 2026-12-27, on two more pulls of ours, a page each, for about 2 points. On
fight 18 of 23 December, 46 casts had a hit of ours on the same enemy within half a second: 45 sit exactly where that
hit found it, hearts, tail, tentacles and the adds of the last stage included, and the last is an add that leaps as
its cast ends. Enemies walking between two hits face where they go (0 degrees off at the median, 407 steps of one add
type). On a pull of The Coiled Altar, encounter 3429, 486 rows: the same four kinds of row, and no other.

Not measured: a third boss.

## 3. The shape: a table of its own

| | A. A table of its own (recommended) | B. Columns on `enemy_casts` |
| --- | --- | --- |
| `SCHEMA_VERSION` | stays 9: a table accurate while empty raises none, and `connect()` adds it | 10: the database is refused, deleted by hand and rebuilt whole |
| `raid-strats` meanwhile | keeps working | has no database until the rebuild ends |
| "The log gives none" against "never asked" | told apart: a pull never asked has rows in `enemy_casts`, as all 244 do, and none here | both NULL, unless a marker is added |
| Two answers to one question | never mixed | the rows of one request filled from another |
| Price | the identity columns are stored twice, some 21,000 rows on our side and 41,000 on theirs | none |

**Table `enemy_cast_positions`**, the log's rows as they are, like `casts`: the event key, `event_type`,
`source_id`, `source_instance`, `target_id`, `ability_id`, `resource_actor`, `x`, `y`, `facing`. A field the log
leaves out is NULL, never 0; `source_instance` alone keeps the lab's rule that a missing one is the first copy.

**View `caster_places`**, what a reader asks. One row per row of the table, the same identity, then `x`, `y` in
hundredths of a yard and `direction` in radians, from 0 up to a full turn. The three are NULL unless
`resource_actor` is 1, so a target's place never passes for a caster's, and an unknown place stays visible.

```sql
SELECT p.ts - f.start_ms AS at_ms, p.x / 100.0 AS x, p.y / 100.0 AS y, degrees(p.direction)
FROM caster_places p JOIN fights f USING (report_code, fight_id)
WHERE f.encounter_id = 3492 AND p.ability_id = 1319282 AND p.event_type = 'cast'
```

A place is where the caster stood as the cast **ended**: a `begincast` has none, and the view does not lend it the
later one. No existing column changes its name or its meaning.

## 4. The request

- `ENEMY_CAST_POSITIONS_QUERY`, operation `EnemyCastPositions`, beside `ENEMY_CASTS_QUERY`, which stays as it is
  for the core and for every answer already on disk.
- Asked for on our pulls and on other guilds' kills, over the pull's window. It is optional, as `UPKEEP_QUERIES`
  are, but apart from them: a pull lacking one still loads the other. `PullStreams` gains `enemy_places`, None where
  the raw store has no answer.
- A pull without it loads whole. `LoadSummary` names it, and the commands count such pulls in one line with the
  command that fetches the stream, as they do for the buffs. A malformed answer leaves the pull out and names its
  file, as for every other stream.
- No page reads the table yet. The raider's map goes on marking a boss by whom it strikes.

## 5. The past

**Recommended: replay all 244 pulls.** The need is on pulls already read, and the kills alone show Ula'tek's last
stage. The database is not deleted; `lab load --all` then fills the table offline, in some minutes.

| Step | Points, about |
| --- | --- |
| The 137 of ours, by `lab provision` on the five nights | 160 |
| The 107 kills | 107 |
| The lab's live tests, both files, cold | 323, as measured on 2026-12-26 |

That is some 270 points for the replay and 600 with the live tests, of 3,600 an hour, at 1.00 a page as the skill measured. Nothing is asked for
without the owner's yes on that step.

No command replays exactly the kills held: `lab references` draws the board again and may fetch other kills, at
some 58 points each. They are replayed once by a throwaway script that asks for this stream alone, over the kills of the
raw store (section 7), and nothing is added to the command line for it.

From then on a pull costs one point more: about 61 becomes 62 for ours, 58 becomes 59 for a kill.

## 6. How it is checked

Test first, each test seen failing before its code:

- **Unit:** the row keeps an absent `x`, `y` or `facing` as NULL and a real 0 as 0; the view gives a direction for
  `resource_actor` 1, NULL for 2 and for none, and turns a `facing` beyond one turn into the same direction.
- **Integration:** a pull provisioned, stored, loaded and read through the view; a pull without the stream loads,
  is named, and keeps its bands; one without bands keeps its places; the stream alone is fetched for a pull already
  on disk; loading twice leaves no double; a purge removes the kills' rows; a database of version 9 made before the
  table opens and gains it.
- **End to end:** the two live tests of the lab expect the stream, and rows with a place.
- **On a real pull:** fight 18 of 23 December, because the places of its enemies, from our own hits, are already on
  disk. Same pull, same seconds: the boss, the tail, the tentacles and the adds must be where our hits put them. Then, over every pull replayed, how often
  each case occurs (caster, target, none), Coiled Altar apart.

The `wcl-api` skill gains section 2, dated, in place of "Whose position a row holds was not checked".
`.claude/rules/lab.md` says the lab now holds an enemy's place when it casts.

## 7. What its plan settled

- **Fight 18 needed no replay to be checked.** The live answer of section 2 was put beside that pull's own files in a
  scratch copy of the raw store, then loaded and read through `caster_places`: 107 of its 176 rows are placed, and
  45 of the 46 that can be compared sit 0.0 yd from our hits, the leaping add apart. The Coiled Altar pull went the
  same way: 381 placed of 486.
- **The past was replayed the same day**, on the owner's yes: the 244 pulls, none left out. Over 61,507 rows,
  `enemy_cast_positions` matches `enemy_casts` with none apart, and no cast is placed in part.

  | Rows | Ours, Ula'tek (112) | Ours, The Coiled Altar (25) | Kills, Ula'tek (107) |
  | --- | --- | --- | --- |
  | the caster's place | 8,784 | 4,726 | 21,471 |
  | the target's, all Anti-Magic Zone | 86 | 71 | 590 |
  | a completed cast with none, all Anti-Magic Zone | 616 | 581 | 5,822 |
  | the start of a cast | 5,166 | 606 | 12,988 |

  Nine of the tentacles' ten busiest spots are the same on both sides. Of the 5,842 wave casts, all point within 40 degrees of the
  room's centre but 30 of the kills', at most 53 degrees off, all cast at 9:55.
- **The replay cost 342 points, not 270**: 162 for ours, as foreseen, and 180 for the kills, by the hourly counter,
  where 107 were.
- **The kills were asked for this stream alone.** 57 of the 107 also lack their buffs and debuffs, which
  `provision_report` would have fetched with it, at a price nobody had agreed to. They still lack them.
- **Two lines, not one.** A pull can lack its buffs and hold its places, or the reverse, so the commands count the two
  apart.
- **The lab's live tests passed the same day**, on the owner's yes: the four of both files, cold, for 326.59 points by
  the hourly counter.

## 8. Limits

- Between two casts the log says nothing here: this is no track of an enemy's movement.
- The shape of an area, its width or its gaps, is not in the log.
- The place is checked against our hits on one boss. A boss that moves while it casts has its place at the end of the cast alone.
