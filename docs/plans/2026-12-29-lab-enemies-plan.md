# The enemies on chosen pulls: implementation plan

**Goal:** lot 3 of `2026-12-29-lab-strat-queries-design.md`, section 5: where enemies stand, and the buffs on them.

**Architecture:** a pull fetched from now on asks its damage stream with the resource flag, under a query of its own. A
pull already here keeps the flagless one. `lab enemies` fetches what is on demand: the enemies' buffs of any pull, and
the flagged stream of the older ones. The loader reads whatever is on disk.

Built inline, test first. Every test command is `uv run pytest <path>`.

**Constraints:** no request is paid for twice; no name of another raid in a page, a test, a commit or a line printed;
the schema version stays 11, the tables being accurate while empty; no live request without the owner's word.

## Task 1: the places, with every pull fetched from now on

- `queries.py`: `DAMAGE_DONE_PLACES_QUERY`, `DAMAGE_DONE_QUERY` with `includeResources: true`, operation
  `DamageDonePlaces`, compressed in the raw store.
- `raw_store.py`: `RecordingSource(..., unless: Mapping[str, str | None])`. A query named there is `NotInRawStore`, never
  fetched, where the store answers the query it is paired with, or always where it is paired with None. An answer that
  `afresh` sets aside does not count.
- `provision.py`: `fetch_pull` asks for the flagged stream, and for the flagless one where that is `NotInRawStore`. The
  provisioner passes `unless`: the flagged one unless the flagless one is stored, and the enemies' buffs never.
- `enemies_seen.py` (pure): `read_places(events, actors)`, one reading per 200 ms and per copy of an NPC.
- `store.py`: table `enemy_positions`. `questions.py`: views `enemy_track` (hits and casts) and `add_places` (first and
  last known place beside arrival and death), macro `enemy_places_at(at_ms, longest_gap_ms := 5000)`.

Tests: a new pull asks one damage request; an older one is asked nothing more, and loads the same rows; one fetched
before it ended is asked for the flagged one; a gap just under and just over the limit; an enemy never hit; two copies.

## Task 2: the buffs on enemies

- `queries.py`: `ENEMY_BUFFS_QUERY`, `PLAYER_BUFFS_QUERY` turned to the enemies.
- `bands.py`: `pair_enemy_buffs`, by the rules of `pair_buffs`, each copy apart; one pairing under both.
- `store.py`: tables `enemy_buff_bands` and `enemy_buff_pulls`, a row per pull asked. `questions.py`: view `enemy_buffs`.

Tests: two copies with one buff; one on before the pull; one never removed; a pull asked with none, told from one never
asked.

## Task 3: `lab enemies`

- `enemies.py`: `fetch_enemies(client, store, database, report_code, fight_ids, *, reserve, sleep, say, now)`. It finds
  each pull's side, refuses one that is not here or was fetched before it ended before any request, says the cost, keeps
  to the ceiling, and loads the pulls again. The estimate counts the pages of the stored damage stream.
- `cli.py`: `wowperf lab enemies <url> --fight N... [--max-points N] [--reserve F] [--data-dir DIR]`.

Tests: ours and another guild's; asked twice, paid once; the ceiling; a pull that is not here; no report named.

## Task 4: the documents, the live test, the review

`CLAUDE.md`, `.claude/rules/lab.md`, the design, the index; the live test extended, not run; a review by a fresh reader;
the whole suite. This plan is deleted, and what it settled goes in the design.
