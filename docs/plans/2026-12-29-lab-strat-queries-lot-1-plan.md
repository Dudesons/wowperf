# The questions of a raid's strategies, lot 1: the plan

**Goal:** the views and macros of section 3 of the design, answered alike by the base and by its mirror.

**Spec:** [`2026-12-29-lab-strat-queries-design.md`](2026-12-29-lab-strat-queries-design.md), sections 2, 3 and 8. Read
it first, with `.claude/rules/code.md` and `.claude/rules/lab.md`.

**Shape:** SQL alone, over the tables there are. No table changes, and `SCHEMA_VERSION` stays 10.

## What binds every task

- Test first, each test seen failing for the reason it names. Names from the sanctioned set only.
- No player, guild or server name in a view: `actor_id`, `class_name`, `spec`, `role`.
- A moment is since the pull: `…_ms` in milliseconds, which the macros take, and beside it `…_s` in seconds, to read.
  A place is in yards.
- Every view and macro opens on the same facts of its pull: `side`, `encounter_id`, `boss_name`, `difficulty`, `kill`,
  and `drawn`, true where `reference_kills` holds the pull.

## Files

| File | Holds |
| --- | --- |
| `src/wowperf/lab/questions.py`, new | `QUESTION_VIEWS`, `QUESTION_NOTES`, `Macro`, `MACROS` |
| `src/wowperf/lab/listed_cooldowns.py`, new | `listed_cooldowns_view(...)`, the lists of `data/` as a view |
| `src/wowperf/lab/views.py` | `VIEWS` and `VIEW_NOTES` take the questions' in |
| `src/wowperf/lab/store.py`, `mirror.py` | one `make_views(con)`, called by both |
| `src/wowperf/lab/query.py`, `cli.py` | `macros(con)`, printed by `--schema` |
| `tests/lab/test_questions.py`, `test_listed_cooldowns.py`, new | each question on rows of `tests/lab/rows.py` |

## Task 1: `enemy_spells`, `spell_schedule`, `spell_schedule_by_phase`

`enemy_spells`: the pull's facts, `ability_id`, `ability_name`, `source_id`, `source_instance`, `caster`, `game_id`,
`occurrence`, `start_ms`, `end_ms`, `start_s`, `end_s`, `phase_id`, `phase_name`, `visit`, `phase_occurrence`,
`phase_start_s`, `phase_end_s`. A cast belongs to the phase its occurrence opened in.

`spell_schedule`: by boss, difficulty, side, `drawn`, spell and `occurrence`, over kills: `kills`, `kills_in_all`,
`casters`, and `median_`, `min_`, `max_` of `start_s` and `end_s`. An occurrence starts with its first cast and ends
with its last. `spell_schedule_by_phase` adds `phase_id`, `visit`, and is since that visit opened.

Tests: a start paired with its end; a start interrupted, then a whole cast; an instant; two copies of an add; a start
1,000 ms after the one before, and 1,001; the environment left out; a phase come back to; a boss with no phase; a kill
without the n-th occurrence; a wipe left out; `drawn` apart.

## Task 2: `player_places_at`, `spell_hits`, `spell_hit_counts`, `lowest_life`

- `player_places_at(at_ms, longest_gap_ms := 2500)`: the pull's facts, the player, `x`, `y`, `gap_ms`. A pull over by
  then has no row.
- `spell_hits`: the player, the spell, `occurrence`, `at_ms`, `at_s`, `x`, `y`, `took`, `tick`. A hit a player deals
  themself is left out, as `contact_rows.py` does. `CONTACT_GAP_MS` is the gap.
- `spell_hit_counts`: `first_ms`, `last_ms`, `first_s`, `players`, `tanks`, `healers`, `damage`, `took`.
- `lowest_life(from_ms, to_ms)`: `life`, the player, `at_ms`, `at_s`, and `deaths`. The dead are at 0, which would hide
  how low the living went: a life of 0 is left out, and the deaths of the window are counted beside.

Tests: a place halfway; one on a reading; a gap at the limit and past it; no reading after; the gap widened by name;
asked at another view's moments by `LATERAL`; hits 500 and 501 ms apart; a dodge; a hit whose place is its source's;
the lowest of two sources; the window's two ends; a killing blow; a pull over before the window.

## Task 3: `listed_cooldowns`, `cooldown_presses`

`listed_cooldowns`: `class_name`, `spec`, `ability_id`, `ability_name`, `kind`, `reduces`. `raid` wins over `external`,
and `external` over `own`; `reduces` is NULL but for a raid cooldown, the only ones a file says it of.
`cooldown_presses`: the pull's facts, the player, the cooldown, `target_id`, `at_ms`, `at_s`; a press is a `cast` row by
a player whose specialisation holds it, as `cooldown_rows.py` reads one.

Tests: the three kinds; a spell pressed by a specialisation that does not hold it; a `begincast`; a name with an
apostrophe; the view made of the real files lists every cooldown of each.

## Task 4: the door, the mirror, the documents

- `make_views(con)` in `store.py`; the mirror calls it. `macros(con)` in `query.py` gives each macro of the lab the base
  holds: name, parameters, note, columns. `--schema` prints them after the views.
- `test_mirror.py`: each macro answers on both sides alike. `test_purge.py`: they are still there after a purge.
  `test_lab_cli.py`: `lab query` answers one, and `--schema` names it.
- `.claude/rules/lab.md`, `CLAUDE.md`'s row for `lab query`, the design and its index.

## Task 5: on real kills

Every view on a copy of the real base: how often each state occurs, and how long each question takes. Then the whole
suite, a review, and the pull request, which deletes this plan.
