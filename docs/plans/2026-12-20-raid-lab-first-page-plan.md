# Raid lab, slice 2: the first page — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `wowperf lab night <report> [--boss ID]` writes, offline, a French page for one boss of one of our raid nights. The page says why the pulls were lost, death by death up to each pull's loss, and what each player still had at each death. It replaces the hand-made night pages for these two questions.

**Architecture:**
- **Python judges one pull, SQL aggregates** (design §5.1). At load time, each pull runs three judgements, and their answers are stored beside the event rows:
  - the core's own findings, unchanged;
  - a new domain function that classifies each roster death;
  - the death card's seven-state availability rule, applied at every roster death.
- **Four tested SQL views** pool those rows: wipe summary, death detail, killing abilities, pooled defensives.
- **The page reads the views**, for our side only. A pure builder turns the rows into a frozen view model, and a Jinja template in French writes every sentence. The page carries one inline script, which only shows, hides and positions pre-rendered tooltips.

**Tech Stack:** Python 3.12, uv, Typer, pydantic, DuckDB, Jinja2, pytest, mypy strict, ruff.

**Spec:** `docs/plans/2026-12-19-raid-lab-design.md`; slice 2 is its §11 row 2. Read §5, §8, §9 and §14 before any task. The owner settled five further decisions on 2026-12-20; they are listed below under "Decisions and deviations", and they bind every task.

## Global Constraints

Every task's requirements include these.

**Toolchain**
- `uv` is the only toolchain. In Git Bash on this machine, run `export PATH="$HOME/.local/bin:$PATH"` and `export PYTHONIOENCODING=utf-8` before `uv`.
- `uv run ruff check .`, `uv run mypy` (no paths) and `uv run pytest` must all pass before every commit.
  - mypy runs `strict = true` over `src` and `tests`.
  - ruff selects `E, F, I, UP, B` with line length 100.

**Code**
- Every new `.py` file starts with two lines beginning `# ABOUTME: `, then a blank line. Empty `__init__.py` files carry none.
- Code, comments, docstrings, commit messages, CLI messages and documentation are in English. **The page's text is in French.**
- Never remove a comment unless it is provably false.

**Tests**
- Test first, every time: write the test, run it, see it fail for the expected reason, then write the code. Read `.claude/skills/testing/test-driven-development/SKILL.md` before the first test.
- The only fake allowed is `httpx.MockTransport` at the HTTP boundary. There is none in end-to-end tests. Tests may write rows straight into a lab database through `tests/lab/rows.py` (Task 4).
- Test output must be pristine.
- Character names in `tests/` are `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` only.
- The players of reports `cW38jmwdnZfbHVL4`, `6Kx1P9GbNXrcLdHa`, `6jHcTvtB4XAMGZag` and `jMB8vZQWh7N6PyD1` are real people. Refer to them by class, spec, role or index, never by name, in code, tests, commits and documents.
- For `cW38jmwdnZfbHVL4`, fight 2 is the canonical kill and fight 30 the canonical wipe.

**Boundaries**
- **The domain performs no I/O.** Nothing under `src/wowperf/domain/` imports adapters, `wowperf.lab`, `httpx`, `jinja2`, `typer` or `duckdb`. `tests/test_boundaries.py` enforces it.
- **The core never imports the lab**, except `src/wowperf/cli.py`. **`duckdb` is imported under `src/wowperf/lab/` only.** Tests take the connection type from `wowperf.lab.store.Connection` rather than importing `duckdb`.
- **A judgement that exists in Python is never rewritten in SQL** (design §5.1). The views count, join and filter what Python judged.

**The page (design §8, owner's rules)**
- The page is in French: `<html lang="fr">`, French sentences, French badges.
- Every figure carries a badge: `mesuré`, `dérivé`, `déduit`, or `exploratoire`.
- Figures are a median and a range, never a mean. The word "moyenne" never appears on the page.
- No name from another guild reaches the page: the reader filters every query on `side = 'ours'`.
- **The page passes the same self-containment rules as the core's reports, with no exemption:**
  - exactly one inline script, with none of `FORBIDDEN_IN_SCRIPT`;
  - no `<link>`, no `@import`, no remote `src`, no `data:image`;
  - every `url(` and every `href` scoped as in the core;
  - no duplicate id.

  `tests/lab/page_rules.py` (Task 5) states those rules once.
- The script only shows, hides and positions tooltips that the server already wrote. It never writes text, never fetches, and never measures the page.

**Secrets and data**
- `WCL_CLIENT_ID` and `WCL_CLIENT_SECRET` are never read, printed, committed or put on a command line. `.env` is UTF-16 and is never opened.
- Nothing under `cache/` is deleted.
- `lab-data/` and `out/` never enter git. `out/atelier/` names real players: copy no name from it.

**Git**
- Commits use the imperative mood, with no `feat:`-style prefix. The body says why.
- Commit messages are plain ASCII: a `§` or an accent is mangled. Each ends with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Stage files by name. Never use `-A`, `-u` or `.`. Never use `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`.
- State any git flag, and why, before using it. Never amend.
- If a hook refuses bare `git`, call it as `/mingw64/bin/git`.

---

## Decisions and deviations

### Settled with the owner on 2026-12-20

1. **The death-kind lines stay at 80 % for one hit and 70 % over three seconds** (design §14, item 2). They were measured on the 17 December night's 519 deaths (scratch scripts, 2026-12-20).
   - **The one-hit test reads the lethal hit whole:** health damage, absorbed and overkill. A raw `amount` on a lethal row excludes the overkill: it matched the hit points left in 261 of 329 rows with a fresh reading before the hit, and hit points plus overkill in 6.
   - **The three-second sum leaves overkill out.** Overkill is damage past zero health; counted, the lethal hit alone fills the window.
   - **Up to each pull's loss, the 108 deaths split as follows:**

     | Version | Burst | Attrition | One-shot | Scripted |
     |---|---|---|---|---|
     | New rules | 87 | 12 | 9 | 0 |
     | The 2026-12-17 extraction | 91 | 8 | 9 | 0 |

   - **The one-hit line sits in a sparse tail.** Moving it ten points either way moves 3 to 5 of the 108.
   - **The three-second line sits in a dense region.** At 60, 70 and 80 %, burst and attrition split 93/6, 87/12 and 83/16. So burst is the common case, attrition its tail, and the page says so.
2. **"Scripted" is kept.** No death before a loss reached it on 17 December. The slice is done only once a Coiled Altar night, whose report code the owner provides, has exercised it (Task 10).
3. **Defensives use the death card's seven states** (`recap.availability_at`) for the player's own defensives and survival consumables, at each roster death.
   - Deaths are flagged up to the pull's loss, the cut the owner's `ready_before_stop` script used, and pooled per player and ability across the night.
   - Every death is stored with its flag, so that SQL can still read all of them. Teammates' externals are stored too, for SQL; they are not on the page.
   - Group cooldowns at heavy moments stay off the page: the core keeps those verdicts in evidence text (`healing.spikes`). The finding is stored in `findings` for session SQL.
4. **The page.**
   - **Command:** `wowperf lab night <report> [--boss ID]`, offline, writing `out/lab/<code>-<encounter>.html`.
   - **Sections:**
     - a header with figures;
     - "Pourquoi on wipe": a timeline of each pull's counted deaths coloured by kind, the killing abilities as bars, and the pulls as a table;
     - "Défensifs à chaque mort";
     - "Méthode et limites".
   - **Style:** the atelier theme, without Google Fonts.
   - **Hover:** two of the four kinds of design §8.2 arrive here. A pull's row (timeline lane and table row) and a death's mark (pointer and keyboard focus) each open a tooltip.
5. **The rest.**
   - **Schema versioning:** a database of another schema version is refused with a message to delete it and run `wowperf lab load` again. It is never deleted for the owner, who may keep tables of his own in it.
   - **Findings on the page:** the core's findings are stored per pull, and their English titles stay off the French page.
   - **The owner's rules become tests** (Tasks 5, 8).
   - **Comparisons:** night over night is slice 3, comparisons with other guilds slice 4.

### Deviations from the design, decided while writing this plan

1. **An unnamed killing blow is unjudged, not scripted.** The 2026-12-17 extraction read a death whose killing ability the log does not name as scripted. Here, the killing blow comes from the core's one definition, `recap.lethal_hit`, which matches no hit when the id is zero. So does a blow the damage stream does not carry. Either death reads `unjudged`, the explicit unknown, and the page counts it. On 17 December no death lacked a killing ability, so the counts above are unchanged.
2. **The killing blow is `lethal_hit`'s, and the three-second window ends at the death.** The extraction took the last hit carrying overkill, else the last hit, and summed `[t − 3000, t + 50]`. Task 10 re-reads the 17 December counts with the shipped code and reports any difference from the table above.
3. **The charts are positioned HTML, as the atelier's were, not SVG** (design §8.1). Both are drawn on the server, which is what §8.1 asks for. The atelier's CSS already lays them out.
4. **Two of §8.2's four hover kinds arrive now**: the pull row, and one mark with keyboard focus. The nearest mark on a lane chart and the grid cell come with the slices whose charts need them.
5. **Of §8.3's components, slice 2 ships badge, figure, bar, mark and tooltip.** The position map is slice 5's, the comparison panel slice 4's. No death card yet: the core's raid pages draw one.
6. **One page per boss**, not one for every boss of the night. `--boss` is required when the report holds several. The page reads the boss's pulls at the difficulty of its first pull. The command names any pull it leaves out for being at another difficulty.
7. **No ability icons yet.** §8.5 allows them on Wowhead's CDN; nothing on this page needs one.
8. **The shared page rules live in `tests/lab/page_rules.py`.** The core's four test files still restate the same checks inline. Moving them onto the helper is a separate change to the core's tests, proposed as a follow-up.
9. **A tooltip opened from the keyboard shows at the foot of the window, not beside its mark.** Design §8.2 has the script show and position tooltips. The core's script test bans the calls that measure the page (`getBoundingClientRect`, `offsetLeft`, `getComputedStyle`), because every coordinate is computed in Python. A keyboard focus carries no pointer position, so placing its tooltip beside the mark would mean measuring the mark. The page keeps the ban instead: the pointer's tooltip is placed from the event's own coordinates, and the keyboard's sits at the foot of the window.

## File map

| File | Responsibility | Task |
|---|---|---|
| `src/wowperf/domain/analysis/death_kinds.py` | How each roster death happened, and whether it counts before the loss | 1 |
| `tests/domain/analysis/test_death_kinds.py` | Its behaviour, on hand-built pulls | 1 |
| `src/wowperf/lab/store.py` | Schema version (2); `Connection`; new tables; judgements and roles at load; views at connect | 2, 3, 4 |
| `tests/lab/test_store.py` | Version guard; schema assertions kept current | 2, 3, 4 |
| `tests/lab/test_lab_cli.py` | `lab load` on an old database (2); `lab night` (9) | 2, 9 |
| `src/wowperf/lab/judge.py` | Runs the core's judgements on one pull and returns their rows | 3 |
| `tests/lab/test_judge.py` | Findings, death kinds and defensive states stored for the fixture's pull | 3 |
| `src/wowperf/lab/views.py` | The four views' SQL | 4 |
| `tests/lab/rows.py` | Rows written straight into a test database | 4 |
| `tests/lab/test_views.py` | Each view on a small database built in the test | 4 |
| `tests/lab/page_rules.py`, `tests/lab/test_page_rules.py` | The self-containment rules every page keeps, and their tests | 5 |
| `src/wowperf/lab/figures.py`, `tests/lab/test_figures.py` | Badge, median and range, French number formats | 6 |
| `src/wowperf/lab/pages/__init__.py` | Package (empty) | 6 |
| `src/wowperf/lab/pages/render.py` | The Jinja environment; `render_night_page` (Task 8) | 6, 8 |
| `src/wowperf/lab/pages/theme.css`, `tips.js`, `kit.html.j2` | Theme, tooltip script, macros | 6 |
| `tests/lab/test_kit.py` | Each macro, the theme and the script | 6 |
| `.github/workflows/gate.yml` | The wheel check covers the lab's page files | 6 |
| `src/wowperf/lab/night_model.py`, `tests/lab/test_night_model.py` | Facts, view model, pure builder | 7 |
| `src/wowperf/lab/night.py`, `tests/lab/test_night_read.py` | Reads one boss's night from the views; writes the page (Task 9) | 7, 9 |
| `src/wowperf/lab/pages/night.html.j2`, `tests/lab/test_night_page.py` | The page and the owner's rules | 8 |
| `src/wowperf/cli.py` | `wowperf lab night` | 9 |
| `tests/e2e/test_lab_e2e.py` | The canonical wipe carried through to a page | 9 |
| `CLAUDE.md` | The new command | 9 |
| `docs/plans/2026-12-19-raid-lab-design.md` | §9.2 and §14 amended with the live counts | 10 |

---

### Task 1: Death kinds in the domain

**Files:**
- Create: `src/wowperf/domain/analysis/death_kinds.py`
- Test: `tests/domain/analysis/test_death_kinds.py`

**Interfaces:**
- Consumes:
  - `recap.lethal_hit(damage_taken, death) -> DamageTakenEvent | None`
  - `wipe_call.death_order`, `wipe_call.lost_at`, `wipe_call.roster_deaths_in_order`
- Produces (Tasks 3, 7, 8 rely on these exact names):
  - `ONE_HIT_SHARE = 0.8`, `WINDOW_MS = 3_000`, `WINDOW_SHARE = 0.7`
  - `class DeathKind(StrEnum)`, values `scripted`, `one_shot`, `burst`, `attrition`, `unjudged`
  - `class DeathReading(Frozen)`, fields `death: Death`, `order: int`, `before_loss: bool`, `is_loss: bool`, `kind: DeathKind`, `max_hit_points: int | None`, `killing_hit: int | None`, `window_damage: int | None`
  - `read_deaths(loaded: LoadedEncounter) -> tuple[DeathReading, ...]`

- [ ] **Step 1: Write the failing tests**

Create `tests/domain/analysis/test_death_kinds.py`:

```python
# ABOUTME: Death kinds: scripted, one-shot, burst and attrition at their lines, and the unknowns.
# ABOUTME: Each death's order, and whether it counts before the pull's loss, on hand-built pulls.

from collections.abc import Sequence

from wowperf.domain.analysis.death_kinds import (
    ONE_HIT_SHARE,
    WINDOW_MS,
    WINDOW_SHARE,
    DeathKind,
    read_deaths,
)
from wowperf.domain.encounter import Encounter, LoadedEncounter
from wowperf.domain.events import DamageTakenEvent, Death, HealthSample
from wowperf.domain.model import Player

LIFE = 1_000_000
START_MS = 10_000
DIES_AT = START_MS + 60_000
VENOM = 900

ROSTER = (
    Player(actor_id=1, name="Emberkin", class_name="Mage", spec="Frost", item_level=700),
    Player(actor_id=2, name="Stonewake", class_name="Warrior", spec="Protection", item_level=700),
    Player(actor_id=3, name="Bríala", class_name="Priest", spec="Holy", item_level=700),
    Player(actor_id=4, name="Кириллица", class_name="Rogue", spec="Subtlety", item_level=700),
)


def died(actor: int = 1, at_ms: int = DIES_AT, ability: int = VENOM) -> Death:
    return Death(
        player_name="Emberkin", actor_id=actor, timestamp_ms=at_ms,
        killing_blow="Venom Bolt", killing_blow_id=ability,
    )


def hit(
    health: int,
    *,
    at_ms: int = DIES_AT,
    absorbed: int = 0,
    overkill: int = 0,
    actor: int = 1,
    ability: int = VENOM,
) -> DamageTakenEvent:
    return DamageTakenEvent(
        actor_id=actor, ability_id=ability, ability_name="Venom Bolt",
        amount=health + absorbed, timestamp_ms=at_ms, health_damage=health,
        absorbed=absorbed, overkill=overkill,
    )


def reading(actor: int = 1, at_ms: int = START_MS, maximum: int = LIFE) -> HealthSample:
    return HealthSample(
        actor_id=actor, timestamp_ms=at_ms, hit_points=maximum, max_hit_points=maximum
    )


ONE_READING = (reading(),)


def a_pull(
    deaths: Sequence[Death],
    hits: Sequence[DamageTakenEvent] = (),
    samples: Sequence[HealthSample] = ONE_READING,
    *,
    kill: bool = True,
) -> LoadedEncounter:
    encounter = Encounter(
        report_code="abc123", fight_id=7, encounter_id=3492, boss_name="Ula'tek",
        difficulty=5, partition=1, size=20, kill=kill, start_ms=START_MS,
        end_ms=START_MS + 300_000, players=ROSTER,
    )
    return LoadedEncounter(
        encounter=encounter, deaths=tuple(deaths), damage_taken=tuple(hits),
        health_samples=tuple(samples),
    )


def kind_of_one(
    hits: Sequence[DamageTakenEvent], samples: Sequence[HealthSample] = ONE_READING
) -> DeathKind:
    (only,) = read_deaths(a_pull([died()], hits, samples))
    return only.kind


def test_the_lines_are_the_ones_the_owner_kept() -> None:
    assert ONE_HIT_SHARE == 0.8
    assert WINDOW_MS == 3_000
    assert WINDOW_SHARE == 0.7


def test_a_killing_blow_whose_overkill_is_a_whole_life_is_scripted() -> None:
    assert kind_of_one([hit(10_000, overkill=LIFE)]) == DeathKind.SCRIPTED


def test_overkill_just_short_of_a_life_is_not_scripted() -> None:
    assert kind_of_one([hit(10_000, overkill=LIFE - 1)]) == DeathKind.ONE_SHOT


def test_one_hit_of_eighty_percent_of_a_life_is_a_one_shot() -> None:
    assert kind_of_one([hit(800_000)]) == DeathKind.ONE_SHOT


def test_one_hit_just_under_eighty_percent_is_not_a_one_shot() -> None:
    assert kind_of_one([hit(799_999)]) == DeathKind.BURST


def test_a_one_shot_counts_what_was_absorbed_and_the_overkill() -> None:
    assert kind_of_one([hit(300_000, absorbed=300_000, overkill=200_000)]) == DeathKind.ONE_SHOT


def test_seventy_percent_of_a_life_in_three_seconds_is_a_burst() -> None:
    hits = [hit(400_000, at_ms=DIES_AT - 2_000), hit(300_000)]
    assert kind_of_one(hits) == DeathKind.BURST


def test_just_under_seventy_percent_in_three_seconds_is_attrition() -> None:
    hits = [hit(400_000, at_ms=DIES_AT - 2_000), hit(299_999)]
    assert kind_of_one(hits) == DeathKind.ATTRITION


def test_the_window_holds_a_hit_three_seconds_before_the_death_and_not_one_earlier() -> None:
    inside = [hit(400_000, at_ms=DIES_AT - WINDOW_MS), hit(300_000)]
    outside = [hit(400_000, at_ms=DIES_AT - WINDOW_MS - 1), hit(300_000)]
    assert kind_of_one(inside) == DeathKind.BURST
    assert kind_of_one(outside) == DeathKind.ATTRITION


def test_the_window_ends_at_the_death() -> None:
    hits = [hit(300_000), hit(500_000, at_ms=DIES_AT + 10, ability=901)]
    assert kind_of_one(hits) == DeathKind.ATTRITION


def test_the_window_counts_absorbs_but_not_overkill() -> None:
    # Counted, the overkill would make this 750,000: a burst.
    hits = [hit(300_000, at_ms=DIES_AT - 2_000), hit(350_000, overkill=100_000)]
    (only,) = read_deaths(a_pull([died()], hits))
    assert only.kind == DeathKind.ATTRITION
    assert only.window_damage == 650_000

    absorbed = [hit(300_000, at_ms=DIES_AT - 2_000), hit(250_000, absorbed=150_000)]
    assert kind_of_one(absorbed) == DeathKind.BURST


def test_hits_on_someone_else_are_not_in_the_window() -> None:
    hits = [hit(400_000, at_ms=DIES_AT - 1_000, actor=2), hit(300_000)]
    assert kind_of_one(hits) == DeathKind.ATTRITION


def test_the_reading_records_the_figures_it_judged_from() -> None:
    hits = [hit(100_000, at_ms=DIES_AT - 1_000), hit(200_000, absorbed=50_000, overkill=30_000)]
    (only,) = read_deaths(a_pull([died()], hits))
    assert (only.max_hit_points, only.killing_hit, only.window_damage) == (LIFE, 280_000, 350_000)


def test_the_life_is_the_last_reading_at_or_before_the_death() -> None:
    samples = (
        reading(at_ms=START_MS, maximum=LIFE),
        reading(at_ms=DIES_AT, maximum=2 * LIFE),
        reading(at_ms=DIES_AT + 1_000, maximum=4 * LIFE),
    )
    (only,) = read_deaths(a_pull([died()], [hit(800_000)], samples))
    assert only.max_hit_points == 2 * LIFE
    # The same hit is a one-shot against the first reading, and 40 % of this one.
    assert only.kind == DeathKind.ATTRITION


def test_a_player_read_only_after_dying_is_judged_against_their_highest_reading() -> None:
    samples = (
        reading(at_ms=DIES_AT + 1_000, maximum=LIFE),
        reading(at_ms=DIES_AT + 2_000, maximum=2 * LIFE),
    )
    (only,) = read_deaths(a_pull([died()], [hit(800_000)], samples))
    assert only.max_hit_points == 2 * LIFE


def test_a_player_whose_health_the_log_never_read_is_unjudged() -> None:
    (only,) = read_deaths(a_pull([died()], [hit(800_000)], samples=()))
    assert only.kind == DeathKind.UNJUDGED
    assert (only.max_hit_points, only.killing_hit, only.window_damage) == (None, None, None)


def test_a_death_naming_no_killing_ability_is_unjudged() -> None:
    (only,) = read_deaths(a_pull([died(ability=0)], [hit(800_000, ability=0)]))
    assert only.kind == DeathKind.UNJUDGED
    assert only.max_hit_points == LIFE


def test_a_killing_blow_the_stream_does_not_carry_is_unjudged() -> None:
    (only,) = read_deaths(a_pull([died(ability=901)], [hit(800_000)]))
    assert only.kind == DeathKind.UNJUDGED


def test_deaths_are_ordered_and_the_fourth_loses_a_wipe() -> None:
    # Listed out of order, as a stream may list them.
    deaths = [
        died(actor=actor, at_ms=START_MS + seconds * 1_000)
        for actor, seconds in ((4, 90), (1, 30), (2, 40), (1, 120), (3, 60))
    ]
    readings = read_deaths(a_pull(deaths, kill=False))
    assert [(r.death.actor_id, r.order, r.before_loss, r.is_loss) for r in readings] == [
        (1, 1, True, False),
        (2, 2, True, False),
        (3, 3, True, False),
        (4, 4, True, True),
        (1, 5, False, False),
    ]


def test_on_a_kill_every_death_counts_and_none_loses_the_pull() -> None:
    deaths = [
        died(actor=actor, at_ms=START_MS + seconds * 1_000)
        for actor, seconds in ((1, 30), (2, 40), (3, 60), (4, 90), (1, 120))
    ]
    readings = read_deaths(a_pull(deaths, kill=True))
    assert all(r.before_loss for r in readings)
    assert not any(r.is_loss for r in readings)


def test_a_wipe_short_of_the_call_counts_every_death() -> None:
    three = [
        died(actor=actor, at_ms=START_MS + seconds * 1_000)
        for actor, seconds in ((1, 30), (2, 40), (3, 60))
    ]
    readings = read_deaths(a_pull(three, kill=False))
    assert [(r.before_loss, r.is_loss) for r in readings] == [(True, False)] * 3


def test_a_death_off_the_roster_is_not_read() -> None:
    readings = read_deaths(a_pull([died(actor=99), died()], [hit(800_000)]))
    assert [r.death.actor_id for r in readings] == [1]
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/domain/analysis/test_death_kinds.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'wowperf.domain.analysis.death_kinds'`.

- [ ] **Step 3: Write the module**

Create `src/wowperf/domain/analysis/death_kinds.py`:

```python
# ABOUTME: How each roster death of a raid pull happened, read from the hits on the dying player.
# ABOUTME: Scripted, one-shot, burst or attrition, by fixed shares of one life; no boss knowledge.

from enum import StrEnum

from wowperf.domain.analysis.recap import lethal_hit
from wowperf.domain.analysis.wipe_call import death_order, lost_at, roster_deaths_in_order
from wowperf.domain.base import Frozen
from wowperf.domain.encounter import LoadedEncounter
from wowperf.domain.events import DamageTakenEvent, Death, HealthSample

ONE_HIT_SHARE = 0.8
"""One hit this large a share of a life, absorbed and overkill included, is a one-shot.

Kept from the hand extraction of 2026-12-17 (`docs/plans/2026-12-19-raid-lab-design.md`
section 10). The line sits in a sparse tail: moving it ten points either way moved 3 to 5
of that night's 108 deaths counted up to each pull's loss.
"""

WINDOW_MS = 3_000
"""How far back from the death the burst test sums what reached the player."""

WINDOW_SHARE = 0.7
"""This share of a life within `WINDOW_MS`, overkill excluded, is a burst.

The line sits in a dense region: most deaths of 2026-12-17 took about a whole life in
their last three seconds, so burst is the common case and attrition its tail. At 60, 70
and 80 % the 108 deaths counted up to each pull's loss split 93/6, 87/12 and 83/16
between the two.
"""


class DeathKind(StrEnum):
    """How a death happened. UNJUDGED is the explicit unknown, never a fifth way to die."""

    SCRIPTED = "scripted"
    ONE_SHOT = "one_shot"
    BURST = "burst"
    ATTRITION = "attrition"
    UNJUDGED = "unjudged"


class DeathReading(Frozen):
    """One roster death, its place in the pull, and how it happened.

    `order` counts roster deaths from 1 in `death_order`. `before_loss` is true
    for every death up to and including the one the pull is lost at, and for
    every death of a pull that is not lost: the deaths a raid leader reads,
    before the raid jumps. `is_loss` marks the death the pull is lost at.

    The kind is a documented rule with lines that could be wrong, so a page
    badges it derived. The three figures are None where the kind is UNJUDGED
    for want of them.
    """

    death: Death
    order: int
    before_loss: bool
    is_loss: bool
    kind: DeathKind
    max_hit_points: int | None = None
    killing_hit: int | None = None
    window_damage: int | None = None


def max_hit_points_at(
    samples: tuple[HealthSample, ...], actor_id: int, at_ms: int
) -> int | None:
    """The player's maximum health at a moment: the last reading at or before it.

    A reading comes from a cast the player made, so a player idle before dying
    may have none; their highest reading of the pull stands in. None means the
    log read their health at no point at all.
    """
    own = [sample for sample in samples if sample.actor_id == actor_id]
    before = [sample for sample in own if sample.timestamp_ms <= at_ms]
    if before:
        return max(before, key=lambda sample: sample.timestamp_ms).max_hit_points
    return max((sample.max_hit_points for sample in own), default=None)


def damage_in_window(damage_taken: tuple[DamageTakenEvent, ...], death: Death) -> int:
    """What reached the player in the `WINDOW_MS` up to the death: health damage and absorbs.

    Overkill is left out. It is damage past zero health, so counting it would
    let a lethal hit fill the window by itself and read every heavy blow as a
    burst.
    """
    start = death.timestamp_ms - WINDOW_MS
    return sum(
        hit.health_damage + hit.absorbed
        for hit in damage_taken
        if hit.actor_id == death.actor_id and start <= hit.timestamp_ms <= death.timestamp_ms
    )


def kind_of(lethal: DamageTakenEvent, window_damage: int, max_hit_points: int) -> DeathKind:
    """The four ways to die, tested in this order; the first that holds wins."""
    if lethal.overkill >= max_hit_points:
        return DeathKind.SCRIPTED
    whole_hit = lethal.health_damage + lethal.absorbed + lethal.overkill
    if whole_hit >= ONE_HIT_SHARE * max_hit_points:
        return DeathKind.ONE_SHOT
    if window_damage >= WINDOW_SHARE * max_hit_points:
        return DeathKind.BURST
    return DeathKind.ATTRITION


def read_deaths(loaded: LoadedEncounter) -> tuple[DeathReading, ...]:
    """Every roster death of the pull, in `death_order`, with its kind.

    The killing blow is `lethal_hit`'s, the one definition the death cards also
    read. Where it finds none, or the log never read the player's health, the
    death is UNJUDGED rather than guessed.
    """
    lost = lost_at(loaded)
    readings: list[DeathReading] = []
    for order, death in enumerate(roster_deaths_in_order(loaded), start=1):
        before_loss = lost is None or death_order(death) <= death_order(lost)
        is_loss = lost is not None and death_order(death) == death_order(lost)
        lethal = lethal_hit(loaded.damage_taken, death)
        maximum = max_hit_points_at(loaded.health_samples, death.actor_id, death.timestamp_ms)
        if lethal is None or maximum is None:
            readings.append(
                DeathReading(
                    death=death, order=order, before_loss=before_loss, is_loss=is_loss,
                    kind=DeathKind.UNJUDGED, max_hit_points=maximum,
                )
            )
            continue
        window = damage_in_window(loaded.damage_taken, death)
        readings.append(
            DeathReading(
                death=death, order=order, before_loss=before_loss, is_loss=is_loss,
                kind=kind_of(lethal, window, maximum), max_hit_points=maximum,
                killing_hit=lethal.health_damage + lethal.absorbed + lethal.overkill,
                window_damage=window,
            )
        )
    return tuple(readings)
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/domain/analysis/test_death_kinds.py tests/test_boundaries.py -q`
Expected: all pass. The boundary tests confirm that the new domain module imports nothing outside the domain.

- [ ] **Step 5: Run the gate and commit**

Run `uv run ruff check .`, `uv run mypy`, `uv run pytest`; all green.

```bash
git add src/wowperf/domain/analysis/death_kinds.py tests/domain/analysis/test_death_kinds.py
git commit -m "Classify how each roster death of a raid pull happened" -m "The raid lab's night page asks why pulls are lost. Nothing in the core classified a death, so the 2026-12-17 page did it by hand. The kinds move into the domain with the lines the owner kept: 80 percent of a life in one hit, overkill included, and 70 percent in the last three seconds, overkill excluded. A death the stream cannot judge reads unjudged rather than guessed." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: A schema version for the lab database

**Files:**
- Modify: `src/wowperf/lab/store.py`
- Modify: `tests/lab/test_store.py`
- Modify: `tests/lab/test_lab_cli.py`

**Interfaces:**
- Produces:
  - `Connection = duckdb.DuckDBPyConnection`, the type tests use without importing `duckdb`;
  - `SCHEMA_VERSION = 2`;
  - `class SchemaOutdated(StoreError)`;
  - a `lab_schema (version INTEGER)` table holding one row.
- `connect(path) -> Connection` refuses a database of another version and closes its connection before raising. A database holding `fights` but no `lab_schema` is version 1, made by slice 1.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_store.py`:
- Add `SCHEMA_VERSION` and `SchemaOutdated` to the import from `wowperf.lab.store`.
- In `test_connecting_creates_every_table_and_the_positions_view`, replace the base-table assertion with this one:

```python
    assert {name for name, kind in kinds.items() if kind == "BASE TABLE"} == {
        *TABLES, "lab_schema"
    }
```

- In `test_connecting_twice_keeps_the_schema_and_what_was_loaded`, replace `assert {name for (name,) in tables} == set(TABLES)` with:

```python
    assert {name for (name,) in tables} == {*TABLES, "lab_schema"}
```

- Then add these tests after `test_connecting_twice_keeps_the_schema_and_what_was_loaded`:

```python
def test_a_new_database_records_the_schema_version_it_was_made_under(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        version = con.execute("SELECT version FROM lab_schema").fetchall()
    finally:
        con.close()

    assert version == [(SCHEMA_VERSION,)]


def test_a_database_from_before_versions_existed_is_refused_and_left_on_disk(
    tmp_path: Path,
) -> None:
    """Slice 1 wrote no version: a database holding its tables and no version table is
    version 1. The refusal says how to rebuild, deletes nothing, and lets go of the file."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("DROP TABLE lab_schema")
    con.close()

    with pytest.raises(SchemaOutdated, match="schema version 1") as refused:
        connect(database)
    probe = subprocess.run(
        [sys.executable, "-c", LOCK_PROBE, str(database)],
        capture_output=True, timeout=120, check=False,
    )

    assert "wowperf lab load" in str(refused.value)
    assert database.exists()
    assert probe.returncode == 0


def test_a_database_of_another_version_is_refused(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = ?", [SCHEMA_VERSION + 1])
    con.close()

    with pytest.raises(SchemaOutdated, match=f"schema version {SCHEMA_VERSION + 1}"):
        connect(database)


def test_an_outdated_database_is_a_store_error(tmp_path: Path) -> None:
    """The commands catch `StoreError`; an outdated database must reach them as one."""
    assert issubclass(SchemaOutdated, StoreError)
```

In `tests/lab/test_lab_cli.py`, add after the existing `lab load` tests:

```python
def test_load_refuses_a_database_of_an_older_schema_and_says_how_to_rebuild_it(
    tmp_path: Path,
) -> None:
    provisioned(tmp_path / "raw")
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DROP TABLE lab_schema")
    con.close()

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    refusal = plain(result.stderr)
    assert "schema version 1" in refusal
    assert "wowperf lab load" in refusal
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_store.py tests/lab/test_lab_cli.py -q`
Expected: an `ImportError` on `SCHEMA_VERSION`.

- [ ] **Step 3: Add the version to the store**

In `src/wowperf/lab/store.py`:

1. Below `Row = dict[str, Any]`, add:

```python
Connection = duckdb.DuckDBPyConnection
"""The database connection, named here so that tests need not import DuckDB."""
```

2. Below `POSITIONS_VIEW`, add:

```python
SCHEMA_VERSION = 2
"""Raised whenever a table changes shape. A database of another version is refused,
not migrated: the raw store keeps every response, so rebuilding it spends nothing.
Version 1 is slice 1's, which recorded no version."""
```

3. Below `class StoreError`, add:

```python
class SchemaOutdated(StoreError):
    """The database was made under another schema version than this code reads."""
```

4. Replace `connect` with these two functions:

```python
def _schema_version(con: Connection) -> int | None:
    """The version the database was made under, or None for a new database."""
    tables = {
        name
        for (name,) in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' AND table_type = 'BASE TABLE'"
        ).fetchall()
    }
    if "lab_schema" in tables:
        row = con.execute("SELECT max(version) FROM lab_schema").fetchone()
        return None if row is None or row[0] is None else int(row[0])
    # Slice 1 made its tables and recorded no version.
    return 1 if "fights" in tables else None


def connect(path: Path) -> Connection:
    """Open the lab database, creating its tables and views where they are missing.

    A database made under another schema version is refused with how to rebuild
    it. It is never deleted here: the owner may keep tables of his own in it.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    try:
        found = _schema_version(con)
        if found is not None and found != SCHEMA_VERSION:
            raise SchemaOutdated(
                f"The lab database at {path} holds schema version {found}, and this wowperf "
                f"reads version {SCHEMA_VERSION}. Delete {path}, then run `wowperf lab load "
                "<report>` for each report in the raw store: the database is rebuilt offline "
                "and nothing is fetched again. It is not deleted for you, because it may hold "
                "tables of your own."
            )
        for table, columns in TABLES.items():
            declared = ", ".join(f"{name} {kind}" for name, kind in columns)
            con.execute(f"CREATE TABLE IF NOT EXISTS {table} ({declared})")
        if found is None:
            con.execute("CREATE TABLE lab_schema (version INTEGER)")
            con.execute("INSERT INTO lab_schema VALUES (?)", [SCHEMA_VERSION])
        con.execute(POSITIONS_VIEW)
    except BaseException:
        # An open connection holds the file's lock: one left behind by a failed
        # setup would lock every other process out for as long as it lived.
        con.close()
        raise
    return con
```

`load_into` already catches only `duckdb.Error` around `connect`, so a `SchemaOutdated` reaches the commands unchanged. Both commands already catch `StoreError`.

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q`
Expected: all pass.

- [ ] **Step 5: Run the gate and commit**

```bash
git add src/wowperf/lab/store.py tests/lab/test_store.py tests/lab/test_lab_cli.py
git commit -m "Refuse a lab database made under another schema version" -m "Slice 2 adds tables and a column. CREATE TABLE IF NOT EXISTS would leave an old database's tables as they were, and the first load would fail on a missing column, or a view on a missing table. The database is refused with how to rebuild it from the raw store, offline. It is never deleted for the owner, who may keep tables of his own in it." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Store the core's judgements of each pull

**Files:**
- Create: `src/wowperf/lab/judge.py`
- Modify: `src/wowperf/lab/store.py`
- Create: `tests/lab/test_judge.py`
- Modify: `tests/lab/test_store.py` (one existing test)

**Interfaces:**
- Consumes:
  - Task 1's `read_deaths`;
  - `analyse_encounter`, `answers_for`, `availability_at`, `killing_blow_ms`;
  - the six loaders in `wowperf.adapters.config.toml`;
  - `PullStreams` from `wowperf.lab.provision`.
- Produces:
  - `class Catalogue(NamedTuple)`, fields `defensives`, `externals`, `consumables`, `roles`, `self_resurrections`, `throughput`;
  - `load_catalogue() -> Catalogue`;
  - `judge_pull(pull: PullStreams, catalogue: Catalogue, key: dict[str, Any]) -> dict[str, list[dict[str, Any]]]`, keyed `findings`, `death_kinds`, `death_defensives`.
- New columns and tables (Tasks 4 and 7 read these exact names):
  - `players.role VARCHAR`, which is NULL where the spec is unknown;
  - `findings`: the pull key, then `seq`, `finding_id`, `title`, `detail`, `confidence`, `seconds_lost`, `evidence` (JSON text), `facts` (JSON text), `pull_index`, `ability_id`, `ability_name`, `quantifier`, `player_slug`;
  - `death_kinds`: the pull key, then `actor_id`, `ts`, `death_order`, `before_loss`, `is_loss`, `kind`, `max_hit_points`, `killing_hit`, `window_damage`, `killing_ability_id`;
  - `death_defensives`: the pull key, then `actor_id`, `ts`, `grp` (`own`, `consumable` or `external`), `owner_id`, `ability_id`, `name`, `state`, `seconds`.

The fixture's pull 22 was probed through the core on 2026-12-20, and the expected values below are what the core returns:
- one death: the Arcane mage, actor 11, at 5000 ms, to ability 900;
- one health reading: 1,000,000 maximum at 2000 ms;
- one hit on the mage in the plain damage stream: 500 at 3000 ms;
- findings, in order: `deaths.total` (measured), `deaths.single.0` (measured), `consumables.never.Emberkin` (inferred), `healing.spikes` (derived).

Every consumable window reaches before the pull's start, so none is judged. The mage's five Arcane defensives and the warrior's Rallying Cry were never pressed, so they read `unseen`.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_judge.py`:

```python
# ABOUTME: The judgements a load stores beside each pull: the core's findings, kinds and defensives.
# ABOUTME: Run on the lab fixture's pull: one death, the Arcane mage's, and nothing pressed.

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tests.lab.fixture import CODE, provisioned
from tests.lab.test_store import loaded_rows, rewrite
from wowperf.lab.store import connect, load_report

Change = Callable[[dict[str, Any]], None]


def events_of(document: dict[str, Any]) -> list[dict[str, Any]]:
    """The event rows of a stored stream's single page."""
    report = document["responses"][0]["payload"]["reportData"]["report"]
    rows: list[dict[str, Any]] = report["events"]["data"]
    return rows


def loaded_after(tmp_path: Path, stream: str, change: Change, sql: str) -> list[tuple[object, ...]]:
    """Load the fixture's pull 22 after editing one of its stored streams."""
    store = provisioned(tmp_path / "raw")
    rewrite(tmp_path / "raw" / "ours" / CODE / "22" / f"{stream}.json", change)
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_a_pull_s_findings_are_stored_in_the_order_the_core_returns_them(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path, "SELECT fight_id, seq, finding_id, confidence FROM findings ORDER BY seq"
    )

    assert rows == [
        (22, 0, "deaths.total", "measured"),
        (22, 1, "deaths.single.0", "measured"),
        (22, 2, "consumables.never.Emberkin", "inferred"),
        (22, 3, "healing.spikes", "derived"),
    ]


def test_a_finding_keeps_its_text_and_its_lists_as_json(tmp_path: Path) -> None:
    ((title, evidence, facts, slug),) = loaded_rows(
        tmp_path,
        "SELECT title, evidence, facts, player_slug FROM findings "
        "WHERE finding_id = 'deaths.single.0'",
    )

    assert title == "Emberkin died to Venom Bolt"
    assert isinstance(json.loads(str(evidence)), list)
    assert isinstance(json.loads(str(facts)), list)
    # The core's "" for a finding about nobody in particular is absent, not a value.
    assert slug is None


def test_each_roster_death_is_stored_with_its_kind_and_what_it_was_judged_from(
    tmp_path: Path,
) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT fight_id, actor_id, ts, death_order, before_loss, is_loss, kind, "
        "max_hit_points, killing_hit, window_damage, killing_ability_id FROM death_kinds",
    )

    assert rows == [(22, 11, 5_000, 1, True, False, "attrition", 1_000_000, 500, 500, 900)]


def test_a_killing_blow_of_most_of_a_life_is_stored_as_a_one_shot(tmp_path: Path) -> None:
    def hit_harder(document: dict[str, Any]) -> None:
        events_of(document)[0]["amount"] = 900_000

    rows = loaded_after(
        tmp_path, "DamageTaken", hit_harder, "SELECT kind, killing_hit FROM death_kinds"
    )

    assert rows == [("one_shot", 900_000)]


def test_at_each_death_every_own_defensive_and_every_teammate_s_external_is_stored(
    tmp_path: Path,
) -> None:
    """No consumable row: each category's window reaches before the pull's start, and
    the death card leaves such a category off rather than judging it."""
    rows = loaded_rows(
        tmp_path,
        "SELECT actor_id, ts, grp, owner_id, ability_id, name, state, seconds "
        "FROM death_defensives ORDER BY grp, ability_id",
    )

    assert rows == [
        (11, 5_000, "external", 12, 97462, "Rallying Cry", "unseen", None),
        (11, 5_000, "own", None, 45438, "Ice Block", "unseen", None),
        (11, 5_000, "own", None, 55342, "Mirror Image", "unseen", None),
        (11, 5_000, "own", None, 110959, "Greater Invisibility", "unseen", None),
        (11, 5_000, "own", None, 235450, "Prismatic Barrier", "unseen", None),
        (11, 5_000, "own", None, 342245, "Alter Time", "unseen", None),
    ]


def test_a_teammate_s_external_pressed_in_the_run_up_is_stored_with_how_long_before(
    tmp_path: Path,
) -> None:
    def rally(document: dict[str, Any]) -> None:
        events_of(document).append(
            {"type": "cast", "sourceID": 12, "targetID": -1, "abilityGameID": 97462,
             "timestamp": 4_000}
        )

    rows = loaded_after(
        tmp_path, "Casts", rally,
        "SELECT state, seconds FROM death_defensives WHERE grp = 'external'",
    )

    assert rows == [("pressed", 1.0)]


def test_players_carry_the_role_their_spec_plays(tmp_path: Path) -> None:
    rows = loaded_rows(tmp_path, "SELECT actor_id, role FROM players ORDER BY actor_id")

    assert rows == [(11, "damage"), (12, "tank")]


def test_loading_a_report_again_replaces_its_judgements(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        load_report(con, store, "ours", CODE)
        counts = [
            con.execute(f"SELECT count(*) FROM {table}").fetchall()
            for table in ("findings", "death_kinds", "death_defensives")
        ]
    finally:
        con.close()

    assert counts == [[(4,)], [(1,)], [(6,)]]
```

In `tests/lab/test_store.py`, change `test_a_spec_and_an_item_level_the_log_does_not_give_are_stored_as_null`:
- its SQL becomes `"SELECT actor_id, spec, item_level, role FROM players ORDER BY actor_id"`;
- its assertion becomes `assert rows == [(11, "Arcane", 700, "damage"), (12, None, None, None)]`;
- its docstring gains one sentence: "A role is read off the spec, so an unknown spec has no role."

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_judge.py tests/lab/test_store.py -q`
Expected: failures on `Catalog Error: Table with name findings does not exist` and on the missing `role` column.

- [ ] **Step 3: Write the judge**

Create `src/wowperf/lab/judge.py`:

```python
# ABOUTME: The lab's judgements of one pull: the core's findings, death kinds and defensive states.
# ABOUTME: Each runs the core's own tested Python; this module only turns their answers into rows.

import json
from typing import Any, NamedTuple

from wowperf.adapters.config.toml import (
    load_consumables,
    load_defensives,
    load_externals,
    load_roles,
    load_self_resurrections,
    load_throughput_cooldowns,
)
from wowperf.adapters.wcl.ingest import build_player_auras
from wowperf.domain.analysis.death_kinds import DeathReading, read_deaths
from wowperf.domain.analysis.encounter_service import analyse_encounter
from wowperf.domain.analysis.recap import AbilityState, availability_at, killing_blow_ms
from wowperf.domain.analysis.spikes import answers_for
from wowperf.domain.encounter import LoadedEncounter
from wowperf.domain.findings import Finding
from wowperf.domain.season import (
    Consumables,
    Defensives,
    Externals,
    Roles,
    SelfResurrections,
    ThroughputCooldowns,
)
from wowperf.lab.provision import PullStreams

Row = dict[str, Any]


class Catalogue(NamedTuple):
    """The hand-maintained class data every judgement reads, loaded once per report."""

    defensives: Defensives
    externals: Externals
    consumables: Consumables
    roles: Roles
    self_resurrections: SelfResurrections
    throughput: ThroughputCooldowns


def load_catalogue() -> Catalogue:
    return Catalogue(
        defensives=load_defensives(),
        externals=load_externals(),
        consumables=load_consumables(),
        roles=load_roles(),
        self_resurrections=load_self_resurrections(),
        throughput=load_throughput_cooldowns(),
    )


def with_auras(pull: PullStreams) -> LoadedEncounter:
    """The pull as `wowperf raid` reads it: the players' own buff bands attached.

    The bands are what refine a pressed defensive to held or faded.
    """
    auras = tuple(build_player_auras(table, actor_id) for actor_id, table in pull.auras.items())
    return pull.loaded.model_copy(update={"auras": auras})


def finding_rows(findings: list[Finding], key: Row) -> list[Row]:
    """One row per finding, in the order the core returned them.

    The core writes "" for a finding about no ability, no aggregate or no one
    player; absent is stored NULL, as everywhere in the lab, so it never reads
    as a value.
    """
    rows: list[Row] = []
    for seq, finding in enumerate(findings):
        dumped = finding.model_dump(mode="json")
        rows.append(
            {
                **key,
                "seq": seq,
                "finding_id": finding.id,
                "title": finding.title,
                "detail": finding.detail,
                "confidence": finding.confidence.value,
                "seconds_lost": finding.seconds_lost,
                "evidence": json.dumps(dumped["evidence"]),
                "facts": json.dumps(dumped["facts"]),
                "pull_index": finding.pull_index,
                "ability_id": finding.ability_id,
                "ability_name": finding.ability_name or None,
                "quantifier": finding.quantifier or None,
                "player_slug": finding.player_slug or None,
            }
        )
    return rows


def death_kind_rows(readings: tuple[DeathReading, ...], key: Row) -> list[Row]:
    return [
        {
            **key,
            "actor_id": reading.death.actor_id,
            "ts": reading.death.timestamp_ms,
            "death_order": reading.order,
            "before_loss": reading.before_loss,
            "is_loss": reading.is_loss,
            "kind": reading.kind.value,
            "max_hit_points": reading.max_hit_points,
            "killing_hit": reading.killing_hit,
            "window_damage": reading.window_damage,
            # Zero is the log naming no ability: absent, not an id.
            "killing_ability_id": reading.death.killing_blow_id or None,
        }
        for reading in readings
    ]


def defensive_rows(
    loaded: LoadedEncounter,
    readings: tuple[DeathReading, ...],
    catalogue: Catalogue,
    key: Row,
) -> list[Row]:
    """Every saving tool at every roster death, judged exactly as the death card judges it.

    The arguments are the ones `domain/report/deaths.py` passes: visible from
    the fight's start, the dying player's own bands, and the killing blow's
    moment rather than the death's.
    """
    rows: list[Row] = []
    for reading in readings:
        death = reading.death
        at = availability_at(
            loaded.players, loaded.casts, death,
            catalogue.defensives, catalogue.consumables, catalogue.externals,
            visible_from_ms=loaded.window_ms[0],
            auras=loaded.auras_by_actor.get(death.actor_id),
            window=loaded.window_ms,
            blow_ms=killing_blow_ms(loaded.damage_taken, death),
        )
        groups: tuple[tuple[str, tuple[AbilityState, ...]], ...] = (
            ("own", at.own or ()),
            ("consumable", at.consumables or ()),
            ("external", at.externals),
        )
        for group, states in groups:
            for state in states:
                rows.append(
                    {
                        **key,
                        "actor_id": death.actor_id,
                        "ts": death.timestamp_ms,
                        "grp": group,
                        "owner_id": state.owner_id,
                        "ability_id": state.ability_id,
                        "name": state.name,
                        "state": state.state,
                        "seconds": state.seconds,
                    }
                )
    return rows


def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, list[Row]]:
    """The rows of every judgement the lab stores for one pull.

    The findings are those `wowperf night` computes for a pull with no reference
    sample: the lab reads offline and draws none.
    """
    loaded = with_auras(pull)
    findings = analyse_encounter(
        loaded,
        catalogue.defensives,
        catalogue.consumables,
        roles=catalogue.roles,
        self_resurrections=catalogue.self_resurrections,
        answers=answers_for(
            loaded.players, catalogue.throughput, catalogue.externals, catalogue.roles
        ),
    )
    readings = read_deaths(loaded)
    return {
        "findings": finding_rows(findings, key),
        "death_kinds": death_kind_rows(readings, key),
        "death_defensives": defensive_rows(loaded, readings, catalogue, key),
    }
```

- [ ] **Step 4: Store the judgements**

In `src/wowperf/lab/store.py`:

1. Replace the ABOUTME's second line with:

```python
# ABOUTME: Rows keep what ingestion drops; beside them, the core's judgements of each pull.
```

2. Add `from wowperf.lab.judge import Catalogue, judge_pull, load_catalogue` to the imports, in ruff's sorted order.

3. In `TABLES["players"]`, add `("role", "VARCHAR"),` after `("item_level", "INTEGER"),`.

4. Add these three entries at the end of `TABLES`, after `"auras"`:

```python
    # One row per finding the core returns for the pull, in its order. Evidence and
    # facts are kept as JSON text: SQL reads them with `CAST(evidence AS JSON)`.
    "findings": (
        *PULL_KEY,
        ("seq", "INTEGER"),
        ("finding_id", "VARCHAR"),
        ("title", "VARCHAR"),
        ("detail", "VARCHAR"),
        ("confidence", "VARCHAR"),
        ("seconds_lost", "DOUBLE"),
        ("evidence", "VARCHAR"),
        ("facts", "VARCHAR"),
        ("pull_index", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("ability_name", "VARCHAR"),
        ("quantifier", "VARCHAR"),
        ("player_slug", "VARCHAR"),
    ),
    # Every roster death, with how it happened (`domain/analysis/death_kinds.py`).
    # `before_loss` is the cut the night page counts up to; every death is kept.
    "death_kinds": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ts", "BIGINT"),
        ("death_order", "INTEGER"),
        ("before_loss", "BOOLEAN"),
        ("is_loss", "BOOLEAN"),
        ("kind", "VARCHAR"),
        ("max_hit_points", "BIGINT"),
        ("killing_hit", "BIGINT"),
        ("window_damage", "BIGINT"),
        ("killing_ability_id", "BIGINT"),
    ),
    # At each roster death, every saving tool in the death card's seven states.
    # `grp` is own, consumable or external; a death is (pull, actor_id, ts).
    "death_defensives": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ts", "BIGINT"),
        ("grp", "VARCHAR"),
        ("owner_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("state", "VARCHAR"),
        ("seconds", "DOUBLE"),
    ),
```

`PULL_TABLES` lists every table but `abilities`, so a reload clears the three new tables too.

5. Give `_pull_rows` a last parameter `catalogue: Catalogue`. In its `players` rows, add after `"item_level"`:

```python
                # Read off the spec: an unknown spec has no role, not "damage".
                "role": (
                    catalogue.roles.role_of(player.class_name, player.spec)
                    if player.spec
                    else None
                ),
```

and just before `return rows` at its end, add:

```python
    rows.update(judge_pull(pull, catalogue, key))
```

6. In `load_report`, add `catalogue = load_catalogue()` on the line after `icon_of = dict(icons)`. Pass it as the last argument of the `_pull_rows` call: `_pull_rows(side, source, report, report_code, fight_id, catalogue)`. Append this paragraph to `load_report`'s docstring: "Each pull loaded is also judged (`judge.py`): the class data those judgements read is loaded once for the report."

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q`
Expected: all pass. If an expected value in `test_judge.py` differs from the actual one, the probe of 2026-12-20 is wrong: stop and report the difference. Do not change the assertion to match.

- [ ] **Step 6: Run the gate and commit**

```bash
git add src/wowperf/lab/judge.py src/wowperf/lab/store.py tests/lab/test_judge.py tests/lab/test_store.py
git commit -m "Store the core's judgements of each pull beside its events" -m "Design section 5.1: Python judges one pull, SQL aggregates. A load now runs the core's findings, the death kinds and the death card's seven-state availability rule on every pull, and keeps their answers as rows, so that the views and session SQL never re-derive a judgement. Players gain their role, read off the spec." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: Views for wipe causes and pooled defensives

**Files:**
- Create: `src/wowperf/lab/views.py`
- Modify: `src/wowperf/lab/store.py`
- Create: `tests/lab/rows.py`
- Create: `tests/lab/test_views.py`
- Modify: `tests/lab/test_store.py` (two existing tests)

**Interfaces:**
- Produces `VIEWS: dict[str, str]`, the name of each view against its `SELECT`. `connect` creates every view. Tasks 7 and 9 read these exact columns:
  - `wipe_summary`: `report_code, fight_id, side, encounter_id, boss_name, difficulty, kill, boss_percentage, start_ms, end_ms, duration_ms, roster_deaths, deaths_before_loss, lost_at_ms`. `lost_at_ms` is the loss's moment into the pull, NULL where there is none.
  - `death_detail`: `report_code, fight_id, side, encounter_id, difficulty, actor_id, name, server, class_name, role, death_order, ts, at_ms, before_loss, is_loss, kind, killing_ability_id, ability_name, max_hit_points, killing_hit, window_damage`
  - `killing_abilities`: `report_code, side, encounter_id, difficulty, killing_ability_id, ability_name, deaths, scripted, one_shot, burst, attrition, unjudged`. It counts deaths before the loss only.
  - `pooled_defensives`: `report_code, side, encounter_id, difficulty, name, server, grp, ability_id, ability_name, deaths, ready, held, faded, pressed, cooldown, unjudged, unseen`. It counts deaths before the loss only, keyed by the dying player's name and server.
- `tests/lab/rows.py` produces `CODE`, `ENCOUNTER`, `PULL_MS`, `put`, `fight`, `player`, `ability`, `death` and `state`. Tasks 7 and 8 use them.

DuckDB binds a view's columns when the view is created. A test that breaks the `fights` table before `connect` would now fail at connect rather than at load. So `test_a_load_the_database_refuses_is_a_store_error` breaks `interrupts` instead, which no view reads. The test's subject, a load the database refuses, is unchanged.

- [ ] **Step 1: Write the test rows module**

Create `tests/lab/rows.py`:

```python
# ABOUTME: Rows written straight into a lab database, for the tests of its views and readers.
# ABOUTME: Each builder fills the columns a test leaves out, with the sanctioned names only.

from typing import Any

from wowperf.lab.store import TABLES, Connection

CODE = "abc123"
ENCOUNTER = 3492
PULL_MS = 1_000_000
"""Pull `n` starts at `n * PULL_MS`, so that a moment into a pull is easy to place."""

Row = dict[str, Any]


def put(con: Connection, table: str, *rows: Row) -> None:
    """Insert each row with every column of the table named; a column left out is NULL."""
    names = [name for name, _ in TABLES[table]]
    for row in rows:
        unknown = sorted(set(row) - set(names))
        assert not unknown, f"{table} has no column {unknown}"
        con.execute(
            f"INSERT INTO {table} ({', '.join(names)}) "
            f"VALUES ({', '.join('?' for _ in names)})",
            [row.get(name) for name in names],
        )


def fight(fight_id: int, **changes: Any) -> Row:
    start = fight_id * PULL_MS
    return {
        "report_code": CODE, "fight_id": fight_id, "side": "ours", "encounter_id": ENCOUNTER,
        "boss_name": "Ula'tek", "difficulty": 5, "size": 20, "kill": False,
        "fight_percentage": 40.0, "boss_percentage": 30.0, "last_phase": 1,
        "start_ms": start, "end_ms": start + 240_000, "report_start_ms": 0,
        "wcl_partition": None, "partition_source": "report rankings", **changes,
    }


def player(fight_id: int, actor_id: int, name: str, **changes: Any) -> Row:
    return {
        "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id, "name": name,
        "server": "Hyjal", "class_name": "Mage", "spec": "Frost", "item_level": 700,
        "role": "damage", **changes,
    }


def ability(ability_id: int, name: str) -> Row:
    return {"report_code": CODE, "ability_id": ability_id, "name": name, "icon": "spell_x.jpg"}


def death(
    fight_id: int, actor_id: int, order: int, at_ms: int, kind: str = "burst", **changes: Any
) -> Row:
    return {
        "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id,
        "ts": fight_id * PULL_MS + at_ms, "death_order": order, "before_loss": True,
        "is_loss": False, "kind": kind, "max_hit_points": 1_000_000, "killing_hit": 400_000,
        "window_damage": 800_000, "killing_ability_id": 900, **changes,
    }


def state(
    fight_id: int, actor_id: int, at_ms: int, name: str, value: str, **changes: Any
) -> Row:
    return {
        "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id,
        "ts": fight_id * PULL_MS + at_ms, "grp": "own", "owner_id": None, "ability_id": None,
        "name": name, "state": value, "seconds": None, **changes,
    }
```

- [ ] **Step 2: Write the failing view tests**

Create `tests/lab/test_views.py`:

```python
# ABOUTME: The lab's views, each on a small database built inside the test.
# ABOUTME: Wipe summary, death detail, killing abilities and pooled defensives, cut at the loss.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import ability, death, fight, player, put, state
from wowperf.lab.store import Connection, connect
from wowperf.lab.views import VIEWS


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def test_connecting_creates_every_view(con: Connection) -> None:
    views = con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_type = 'VIEW'"
    ).fetchall()

    assert {name for (name,) in views} == {"positions", *VIEWS}


def test_a_lost_wipe_counts_its_deaths_up_to_the_loss_and_says_when_it_was_lost(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000), death(1, 12, 2, 41_000), death(1, 13, 3, 52_000),
        death(1, 14, 4, 63_000, is_loss=True), death(1, 11, 5, 70_000, before_loss=False),
    )

    rows = con.execute(
        "SELECT fight_id, duration_ms, roster_deaths, deaths_before_loss, lost_at_ms "
        "FROM wipe_summary"
    ).fetchall()

    assert rows == [(1, 240_000, 5, 4, 63_000)]


def test_a_pull_without_a_death_is_summarised_with_no_loss(con: Connection) -> None:
    put(con, "fights", fight(2, kill=True))

    rows = con.execute(
        "SELECT fight_id, kill, roster_deaths, deaths_before_loss, lost_at_ms FROM wipe_summary"
    ).fetchall()

    assert rows == [(2, True, 0, 0, None)]


def test_a_death_reads_with_its_player_its_ability_and_its_moment_into_the_pull(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"))
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(con, "death_kinds", death(1, 11, 1, 30_000, "one_shot"))

    rows = con.execute(
        "SELECT name, server, at_ms, kind, ability_name, encounter_id, side FROM death_detail"
    ).fetchall()

    assert rows == [("Emberkin", "Hyjal", 30_000, "one_shot", "Venom Bolt", 3492, "ours")]


def test_a_killing_ability_the_report_does_not_name_reads_as_null(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"))
    put(con, "death_kinds", death(1, 11, 1, 30_000, killing_ability_id=None))

    assert con.execute("SELECT ability_name FROM death_detail").fetchall() == [(None,)]


def test_killing_abilities_count_deaths_before_the_loss_by_kind_on_each_side(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(2), fight(3, side="others"))
    put(con, "abilities", ability(900, "Venom Bolt"), ability(901, "Acidic Expulsion"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000, "burst"),
        death(1, 12, 2, 40_000, "burst"),
        death(1, 13, 3, 50_000, "one_shot", killing_ability_id=901),
        death(1, 14, 4, 60_000, "attrition", is_loss=True),
        death(1, 11, 5, 70_000, "scripted", before_loss=False),
        death(2, 12, 1, 20_000, "burst"),
        death(3, 31, 1, 20_000, "burst"),
    )

    rows = con.execute(
        "SELECT ability_name, deaths, scripted, one_shot, burst, attrition, unjudged "
        "FROM killing_abilities WHERE side = 'ours' ORDER BY deaths DESC"
    ).fetchall()
    others = con.execute(
        "SELECT ability_name, deaths FROM killing_abilities WHERE side = 'others'"
    ).fetchall()

    assert rows == [
        ("Venom Bolt", 4, 0, 0, 3, 1, 0),
        ("Acidic Expulsion", 1, 0, 1, 0, 0, 0),
    ]
    assert others == [("Venom Bolt", 1)]


def test_defensive_states_are_pooled_per_player_and_ability_up_to_each_loss(
    con: Connection,
) -> None:
    """Pooled by the dying player's name and server, not by actor id: the same player
    can carry another id in another pull, as across reports."""
    put(con, "fights", fight(1), fight(2))
    put(con, "players", player(1, 11, "Emberkin"), player(2, 21, "Emberkin"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000), death(1, 11, 5, 70_000, before_loss=False),
        death(2, 21, 1, 20_000),
    )
    put(
        con, "death_defensives",
        state(1, 11, 30_000, "Ice Block", "ready", ability_id=45438),
        state(1, 11, 70_000, "Ice Block", "ready", ability_id=45438),
        state(2, 21, 20_000, "Ice Block", "cooldown", ability_id=45438, seconds=40.0),
        state(1, 11, 30_000, "healthstone", "pressed", grp="consumable", seconds=2.0),
    )

    rows = con.execute(
        "SELECT name, server, grp, ability_name, deaths, ready, held, faded, pressed, "
        "cooldown, unjudged, unseen FROM pooled_defensives ORDER BY grp, ability_name"
    ).fetchall()

    assert rows == [
        ("Emberkin", "Hyjal", "consumable", "healthstone", 1, 0, 0, 0, 1, 0, 0, 0),
        ("Emberkin", "Hyjal", "own", "Ice Block", 2, 1, 0, 0, 0, 1, 0, 0),
    ]
```

In `tests/lab/test_store.py`:
- In `test_connecting_creates_every_table_and_the_positions_view`, replace `assert {name for name, kind in kinds.items() if kind == "VIEW"} == {"positions"}` with `assert {name for name, kind in kinds.items() if kind == "VIEW"} == {"positions", *VIEWS}`, and add `from wowperf.lab.views import VIEWS` to the imports.
- In `test_a_load_the_database_refuses_is_a_store_error`, replace the two statements that break `fights` with:

```python
    # Broken in a table no view reads: a view binds its columns when connect creates it.
    con.execute("DROP TABLE interrupts")
    con.execute("CREATE TABLE interrupts (report_code VARCHAR)")
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_views.py tests/lab/test_store.py -q`
Expected: `ModuleNotFoundError: No module named 'wowperf.lab.views'`.

- [ ] **Step 4: Write the views**

Create `src/wowperf/lab/views.py`:

```python
# ABOUTME: The lab's tested views: the stored judgements counted and joined, never re-judged.
# ABOUTME: Wipe summary, death detail, killing abilities and defensive states pooled up to the loss.

VIEWS: dict[str, str] = {
    # One row per pull: its length, its roster deaths, those counted before the
    # loss, and the loss's moment into the pull where it was lost.
    "wipe_summary": """
SELECT f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty, f.kill,
       f.boss_percentage, f.start_ms, f.end_ms, f.end_ms - f.start_ms AS duration_ms,
       count(d.actor_id) AS roster_deaths,
       count(d.actor_id) FILTER (WHERE d.before_loss) AS deaths_before_loss,
       max(d.ts) FILTER (WHERE d.is_loss) - f.start_ms AS lost_at_ms
FROM fights f
LEFT JOIN death_kinds d ON d.report_code = f.report_code AND d.fight_id = f.fight_id
GROUP BY f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty,
         f.kill, f.boss_percentage, f.start_ms, f.end_ms
""",
    # Every roster death with its player, its killing ability's name and its moment.
    "death_detail": """
SELECT d.report_code, d.fight_id, f.side, f.encounter_id, f.difficulty, d.actor_id,
       p.name, p.server, p.class_name, p.role, d.death_order, d.ts, d.ts - f.start_ms AS at_ms,
       d.before_loss, d.is_loss, d.kind, d.killing_ability_id, a.name AS ability_name,
       d.max_hit_points, d.killing_hit, d.window_damage
FROM death_kinds d
JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
LEFT JOIN players p
  ON p.report_code = d.report_code AND p.fight_id = d.fight_id AND p.actor_id = d.actor_id
LEFT JOIN abilities a
  ON a.report_code = d.report_code AND a.ability_id = d.killing_ability_id
""",
    # What killed, before each pull's loss, by kind.
    "killing_abilities": """
SELECT report_code, side, encounter_id, difficulty, killing_ability_id, ability_name,
       count(*) AS deaths,
       count(*) FILTER (WHERE kind = 'scripted') AS scripted,
       count(*) FILTER (WHERE kind = 'one_shot') AS one_shot,
       count(*) FILTER (WHERE kind = 'burst') AS burst,
       count(*) FILTER (WHERE kind = 'attrition') AS attrition,
       count(*) FILTER (WHERE kind = 'unjudged') AS unjudged
FROM death_detail
WHERE before_loss
GROUP BY report_code, side, encounter_id, difficulty, killing_ability_id, ability_name
""",
    # Each saving tool's states over the deaths before each loss, keyed by the dying
    # player's name and server: an actor id holds within one report only.
    "pooled_defensives": """
SELECT x.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server, x.grp,
       x.ability_id, x.name AS ability_name,
       count(*) AS deaths,
       count(*) FILTER (WHERE x.state = 'ready') AS ready,
       count(*) FILTER (WHERE x.state = 'held') AS held,
       count(*) FILTER (WHERE x.state = 'faded') AS faded,
       count(*) FILTER (WHERE x.state = 'pressed') AS pressed,
       count(*) FILTER (WHERE x.state = 'cooldown') AS cooldown,
       count(*) FILTER (WHERE x.state = 'unjudged') AS unjudged,
       count(*) FILTER (WHERE x.state = 'unseen') AS unseen
FROM death_defensives x
JOIN death_kinds d
  ON d.report_code = x.report_code AND d.fight_id = x.fight_id
 AND d.actor_id = x.actor_id AND d.ts = x.ts
JOIN fights f ON f.report_code = x.report_code AND f.fight_id = x.fight_id
LEFT JOIN players p
  ON p.report_code = x.report_code AND p.fight_id = x.fight_id AND p.actor_id = x.actor_id
WHERE d.before_loss
GROUP BY x.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server, x.grp,
         x.ability_id, x.name
""",
}
```

In `src/wowperf/lab/store.py`, import `from wowperf.lab.views import VIEWS`. In `connect`, directly after `con.execute(POSITIONS_VIEW)`, add:

```python
        for name, body in VIEWS.items():
            con.execute(f"CREATE OR REPLACE VIEW {name} AS {body}")
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q`
Expected: all pass.

- [ ] **Step 6: Run the gate and commit**

```bash
git add src/wowperf/lab/views.py src/wowperf/lab/store.py tests/lab/rows.py tests/lab/test_views.py tests/lab/test_store.py
git commit -m "Add tested views for wipe causes and pooled defensives" -m "The night page and session SQL read the same four views: each pull's summary, each death with its player and ability, what killed before each loss by kind, and each player's defensive states pooled up to each loss. Players are pooled by name and server, which is what will hold across reports." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: The page rules, stated once

**Files:**
- Create: `tests/lab/page_rules.py`
- Create: `tests/lab/test_page_rules.py`

**Interfaces:**
- Produces `assert_self_contained(html: str) -> None`. It raises `AssertionError` naming the first rule the page breaks. Tasks 6, 8 and 9 call it.
- Produces `MEASURING`, the three calls the core's script test bans because they measure the page. Task 6's script test reads it.
- It consumes `FORBIDDEN_IN_SCRIPT` and `ICON_HOST` from `tests/adapters/render/test_html_invariants.py`, imported rather than copied, so that the two can never drift apart.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_page_rules.py`:

```python
# ABOUTME: The page rules helper accepts a page that keeps every rule and refuses each breach.
# ABOUTME: One breach per case, so that each rule is shown to be enforced on its own.

import pytest

from tests.lab.page_rules import assert_self_contained

VALID = (
    '<!DOCTYPE html><html lang="fr"><head><style>.a{color:red}</style></head><body>'
    '<div id="a"><a href="#a">x</a>'
    '<a href="https://www.warcraftlogs.com/reports/abc123#fight=1">y</a></div>'
    '<script>document.getElementById("a").hidden = false;</script></body></html>'
)


def test_a_page_keeping_every_rule_passes() -> None:
    assert_self_contained(VALID)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("</body>", "<script>var b = 1;</script></body>"),
        ("<script>", '<script src="https://example.com/a.js">'),
        ('.hidden = false', '.innerHTML = "x"'),
        ('.hidden = false', '.textContent = "x"'),
        ('document.getElementById("a")', 'fetch("https://example.com")'),
        ('.hidden = false', '.style.left = this.getBoundingClientRect().left + "px"'),
        ('getElementById("a")', 'querySelector("#a")'),
        (".a{color:red}", "@import 'x.css';"),
        ("<style>", '<link rel="stylesheet" href="https://fonts.example.com/x.css"><style>'),
        ('<div id="a">', '<div id="a"><img src="https://example.com/x.png">'),
        (".a{color:red}", ".a{background:url(https://example.com/x.png)}"),
        ('<div id="a">', '<div id="a"><img src="data:image/png;base64,AAAA">'),
        ('href="#a"', 'href="https://example.com/"'),
        ('<div id="a">', '<div id="a"><span id="a"></span>'),
    ],
    ids=[
        "a second script", "a script with a source", "innerHTML", "textContent", "fetch",
        "a measurement", "no getElementById", "an import", "a stylesheet link", "a remote image",
        "a url off the icon host", "embedded image bytes", "a foreign link", "a duplicate id",
    ],
)
def test_each_breach_is_refused(old: str, new: str) -> None:
    assert old in VALID
    with pytest.raises(AssertionError):
        assert_self_contained(VALID.replace(old, new, 1))
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/lab/test_page_rules.py -q`
Expected: `ModuleNotFoundError: No module named 'tests.lab.page_rules'`.

- [ ] **Step 3: Write the helper**

Create `tests/lab/page_rules.py`:

```python
# ABOUTME: The rules every lab page keeps with the core's reports, as one assertion helper.
# ABOUTME: One inline script that cannot fetch or write, nothing loaded but icons, unique ids.

import re

from tests.adapters.render.test_html_invariants import FORBIDDEN_IN_SCRIPT, ICON_HOST

REPORT_HOST = "https://www.warcraftlogs.com/reports/"

MEASURING = ("getBoundingClientRect", "offsetLeft", "getComputedStyle")
"""The calls a script would need to compute a position by measuring the page.

The core bans them in its own script's test
(`test_the_script_resolves_a_marker_by_id_suffix_and_computes_no_position`):
every coordinate is computed in Python, and a script that measured the page
would be doing arithmetic outside the tested layer."""


def assert_self_contained(html: str) -> None:
    """Every rule `tests/adapters/render/test_html_invariants.py` holds the core's pages to.

    The script may show, hide and place what is already on the page, without
    measuring it. The only addresses a page may draw are the icon host's, and
    the only links it may carry point into itself, at a Warcraft Logs report,
    or at the icon host.
    """
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", html, flags=re.S | re.I)
    assert len(scripts) == 1, f"{len(scripts)} scripts, not one"
    attributes, body = scripts[0]
    assert "src=" not in attributes.lower(), attributes
    for forbidden in (*FORBIDDEN_IN_SCRIPT, *MEASURING):
        assert forbidden not in body, forbidden
    # Finding ids carry dots, which querySelector would read as classes.
    assert "getElementById" in body
    lowered = html.lower()
    assert "@import" not in lowered
    assert "<link" not in lowered
    for src in re.findall(r'src="([^"]*)"', html, flags=re.I):
        assert not src.startswith(("http://", "https://", "//")), src
    for address in re.findall(r"url\(([^)]*)\)", html):
        assert address.startswith(ICON_HOST), address
    assert "data:image" not in html
    for href in re.findall(r'href="([^"]*)"', html):
        assert href.startswith(("#", REPORT_HOST, ICON_HOST)), href
    ids = re.findall(r'\sid="([^"]+)"', html)
    assert ids, "a page with no element ids would pass the uniqueness rule vacuously"
    duplicates = sorted({value for value in ids if ids.count(value) > 1})
    assert duplicates == [], duplicates
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_page_rules.py -q`
Expected: 15 passed.

- [ ] **Step 5: Run the gate and commit**

```bash
git add tests/lab/page_rules.py tests/lab/test_page_rules.py
git commit -m "State the self-contained page rules once for the lab's pages" -m "The lab's pages keep the rules the core's reports keep, with no exemption. The core's tests restate those checks inline in four files; the lab's tests call one helper that imports the core's forbidden list and icon host, so the two cannot drift apart." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: The page kit

**Files:**
- Create: `src/wowperf/lab/figures.py`, `tests/lab/test_figures.py`
- Create: `src/wowperf/lab/pages/__init__.py` (empty)
- Create: `src/wowperf/lab/pages/render.py`
- Create: `src/wowperf/lab/pages/theme.css`, `src/wowperf/lab/pages/tips.js`, `src/wowperf/lab/pages/kit.html.j2`
- Create: `tests/lab/test_kit.py`
- Modify: `.github/workflows/gate.yml`

**Interfaces:**
- `figures.py`:
  - `class Badge(StrEnum)`: `measured`, `derived`, `inferred`, `exploratory`;
  - `class Spread(Frozen)`: `median: str`, `low: str`, `high: str`, `count: int`;
  - `spread(values: Sequence[float], show: Callable[[float], str]) -> Spread | None`;
  - `clock(ms: float) -> str`, `percent_text(value: float) -> str`, `share(part: int | None, whole: int | None) -> int | None`.
- `pages/render.py`: `PAGES_DIR`, and `environment() -> jinja2.Environment` (autoescape on, `StrictUndefined`).
- `kit.html.j2` macros, all French:
  - `badge(confidence)`, `kind_label(kind)`, `ordinal(n)`, `difficulty(n)`, `consumable_label(name)`;
  - `figure(value, label, confidence, note="")`, `spread_figure(spread, label, confidence, empty)`;
  - `tip(id)`, used with `{% call %}`; `mark(tip_id, left, kind, label, emphasis=false)`; `bar(label, width, value)`.

The theme is the atelier's (`out/atelier/ulatek/css_base.txt`, read 2026-12-20), with these changes:
- the Google font is gone;
- unused rules are dropped;
- death marks are dots coloured by kind;
- tooltips are `.tipc` elements toggled by `hidden`.

That file holds CSS only, no name; copy nothing else from `out/atelier/`.

- [ ] **Step 1: Write the failing figure tests**

Create `tests/lab/test_figures.py`:

```python
# ABOUTME: How the lab states a figure: a median and its range, French numbers, shares of a life.
# ABOUTME: Pure formatting, checked on its edges: one value, an even count, none at all.

from wowperf.lab.figures import Badge, Spread, clock, percent_text, share, spread


def test_a_spread_is_the_median_and_the_range_as_shown() -> None:
    assert spread([60_000, 300_000, 120_000], clock) == Spread(
        median="2:00", low="1:00", high="5:00", count=3
    )


def test_the_median_of_an_even_count_sits_between_the_middle_two() -> None:
    assert spread([60_000, 120_000], clock) == Spread(
        median="1:30", low="1:00", high="2:00", count=2
    )


def test_a_spread_of_one_value_says_so_and_of_none_is_none() -> None:
    one = spread([42_000], clock)
    assert one is not None and one.count == 1
    assert spread([], clock) is None


def test_a_percentage_takes_the_french_decimal_comma() -> None:
    assert percent_text(12.34) == "12,3"
    assert percent_text(0.0) == "0,0"


def test_a_share_is_a_whole_percentage_or_nothing() -> None:
    assert share(400_000, 1_000_000) == 40
    assert share(None, 1_000_000) is None
    assert share(400_000, None) is None
    assert share(400_000, 0) is None


def test_the_badges_are_the_core_s_three_and_the_lab_s_exploratory() -> None:
    assert [badge.value for badge in Badge] == [
        "measured", "derived", "inferred", "exploratory"
    ]
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/lab/test_figures.py -q`
Expected: `ModuleNotFoundError: No module named 'wowperf.lab.figures'`.

- [ ] **Step 3: Write `figures.py`**

Create `src/wowperf/lab/figures.py`:

```python
# ABOUTME: How the lab's pages state a figure: a badge for its confidence, a median and a range.
# ABOUTME: Pure formatting, in French: a decimal comma, and clocks as minutes and seconds.

from collections.abc import Callable, Sequence
from enum import StrEnum
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.domain.comparison.pace import clock_text


class Badge(StrEnum):
    """How far a figure can be trusted: the core's three confidences and one of the lab's.

    EXPLORATORY marks a figure from SQL written during a session rather than from
    tested code (design section 5.3).
    """

    MEASURED = "measured"
    DERIVED = "derived"
    INFERRED = "inferred"
    EXPLORATORY = "exploratory"


class Spread(Frozen):
    """A median and the observed range over `count` values, never a mean."""

    median: str
    low: str
    high: str
    count: int


def spread(values: Sequence[float], show: Callable[[float], str]) -> Spread | None:
    """The median and the range of `values` as `show` writes them, or None when there are none."""
    if not values:
        return None
    return Spread(
        median=show(median(values)), low=show(min(values)), high=show(max(values)),
        count=len(values),
    )


def clock(ms: float) -> str:
    """Milliseconds as the page's clock, "2:41"."""
    return clock_text(ms / 1000)


def percent_text(value: float) -> str:
    """A percentage to one decimal, with the French decimal comma: "12,3"."""
    return f"{value:.1f}".replace(".", ",")


def share(part: int | None, whole: int | None) -> int | None:
    """`part` as a whole percentage of `whole`, or None when either is missing."""
    if part is None or not whole:
        return None
    return round(100 * part / whole)
```

Run: `uv run pytest tests/lab/test_figures.py -q` → 6 passed.

- [ ] **Step 4: Write the failing kit tests**

Create `tests/lab/test_kit.py`:

```python
# ABOUTME: The lab's page kit: each macro in French, the theme without a font link, the script.
# ABOUTME: A minimal page built from the kit keeps every rule the core's reports keep.

from pathlib import Path

import pytest

from tests.adapters.render.test_html_invariants import FORBIDDEN_IN_SCRIPT
from tests.lab.page_rules import MEASURING, assert_self_contained
from wowperf.domain.analysis.death_kinds import DeathKind
from wowperf.lab.figures import Badge, Spread
from wowperf.lab.pages.render import PAGES_DIR, environment


def rendered(source: str, **context: object) -> str:
    return environment().from_string('{% import "kit.html.j2" as kit %}' + source).render(
        **context
    )


@pytest.mark.parametrize(
    ("badge", "word"),
    [
        (Badge.MEASURED, "mesuré"),
        (Badge.DERIVED, "dérivé"),
        (Badge.INFERRED, "déduit"),
        (Badge.EXPLORATORY, "exploratoire"),
    ],
)
def test_each_badge_names_its_confidence_in_french(badge: Badge, word: str) -> None:
    assert rendered("{{ kit.badge(b) }}", b=badge) == f'<span class="badge">{word}</span>'


@pytest.mark.parametrize(
    ("kind", "word"),
    [
        (DeathKind.SCRIPTED, "scripté"),
        (DeathKind.ONE_SHOT, "one-shot"),
        (DeathKind.BURST, "burst"),
        (DeathKind.ATTRITION, "usure"),
        (DeathKind.UNJUDGED, "non jugé"),
    ],
)
def test_each_death_kind_has_its_french_name(kind: DeathKind, word: str) -> None:
    assert rendered("{{ kit.kind_label(k) }}", k=kind) == word


def test_ordinals_and_difficulties_are_written_in_french() -> None:
    assert rendered("{{ kit.ordinal(1) }} {{ kit.ordinal(4) }}") == "1re 4e"
    assert rendered(
        "{{ kit.difficulty(3) }}/{{ kit.difficulty(4) }}/{{ kit.difficulty(5) }}"
        "/{{ kit.difficulty(7) }}"
    ) == "Normal/Héroïque/Mythique/difficulté 7"


def test_the_two_survival_consumables_are_named_in_french_and_others_kept() -> None:
    assert rendered(
        "{{ kit.consumable_label('health potion') }}/{{ kit.consumable_label('healthstone') }}"
        "/{{ kit.consumable_label('Elixir') }}"
    ) == "potion de soins/pierre de soins/Elixir"


def test_a_figure_carries_its_value_its_label_and_its_badge() -> None:
    html = rendered('{{ kit.figure(12, "pulls", "measured") }}')
    assert '<div class="fig1"><b>12</b><span>pulls <span class="badge">mesuré</span></span>' in html


def test_a_spread_figure_states_the_median_and_the_range_or_one_pull_or_nothing() -> None:
    many = Spread(median="2:00", low="1:00", high="5:00", count=3)
    one = Spread(median="2:00", low="2:00", high="2:00", count=1)
    template = '{{ kit.spread_figure(s, "durée", "measured", "aucun pull") }}'

    assert "<b>2:00</b><span>durée, médiane" in rendered(template, s=many)
    assert "de 1:00 à 5:00, sur 3 pulls" in rendered(template, s=many)
    assert "sur un seul pull" in rendered(template, s=one)
    assert "aucun pull" in rendered(template, s=None)
    assert 'class="badge"' in rendered(template, s=None)


def test_a_tooltip_is_written_hidden_around_what_the_page_gives_it() -> None:
    html = rendered('{% call kit.tip("tip-a") %}<b>x</b>{% endcall %}')
    assert html == '<div class="tipc" id="tip-a" role="tooltip" hidden><b>x</b></div>'


def test_a_mark_is_placed_coloured_focusable_and_names_its_tooltip() -> None:
    html = rendered(
        '{{ kit.mark("tip-d1-1", 12.5, k, "<Emberkin>, 0:30", true) }}', k=DeathKind.ONE_SHOT
    )
    assert html == (
        '<span class="dt k-one_shot loss" style="left:12.5%" tabindex="0" role="img" '
        'aria-label="&lt;Emberkin&gt;, 0:30" data-tip="tip-d1-1"></span>'
    )


def test_a_bar_is_as_wide_as_its_share_of_the_largest() -> None:
    html = rendered('{{ kit.bar("Venom Bolt", 50.0, 3) }}')
    assert '<span class="b" style="width:50.0%"></span>' in html
    assert '<span class="v">3</span>' in html


def test_the_theme_loads_no_font_and_colours_every_kind() -> None:
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
    assert "Figtree" not in theme
    assert "url(" not in theme
    for kind in DeathKind:
        assert f".k-{kind.value}{{" in theme


def test_the_script_only_shows_hides_and_places() -> None:
    script = (PAGES_DIR / "tips.js").read_text(encoding="utf-8")
    for forbidden in (*FORBIDDEN_IN_SCRIPT, *MEASURING):
        assert forbidden not in script, forbidden
    assert ".hidden = false" in script
    assert ".hidden = true" in script
    assert "style.left" in script and "style.top" in script


def test_a_page_built_from_the_kit_keeps_every_rule() -> None:
    page = environment().from_string(
        '<!DOCTYPE html><html lang="fr"><head><style>{% include "theme.css" %}</style></head>'
        '<body><div id="x"></div><script>{% include "tips.js" %}</script></body></html>'
    ).render()
    assert_self_contained(page)


def test_every_page_file_ships_beside_the_renderer() -> None:
    names = {path.name for path in Path(PAGES_DIR).iterdir()}
    assert {"theme.css", "tips.js", "kit.html.j2"} <= names
```

- [ ] **Step 5: Run them to see them fail**

Run: `uv run pytest tests/lab/test_kit.py -q`
Expected: `ModuleNotFoundError: No module named 'wowperf.lab.pages'`.

- [ ] **Step 6: Write the kit**

Create an empty `src/wowperf/lab/pages/__init__.py`.

Create `src/wowperf/lab/pages/render.py`:

```python
# ABOUTME: The lab's page environment: Jinja over the templates beside this file, escaping on.
# ABOUTME: One theme, one script that shows and places tooltips, and the kit's French macros.

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

PAGES_DIR = Path(__file__).parent


def environment() -> Environment:
    """Autoescaping on, as in the core: names and ability names come from an external API.

    Undefined is strict, so that a template naming a field the view model does not
    have fails the render rather than printing nothing.
    """
    return Environment(
        loader=FileSystemLoader(PAGES_DIR),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        undefined=StrictUndefined,
    )
```

Create `src/wowperf/lab/pages/theme.css`. It is CSS that Jinja includes, so it must never contain `{{`, `{%` or `{#`. Each rule sits on its own line:

```css
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#121417);--panel:light-dark(#f6f7f9,#1a1d21);--ink:light-dark(#15181d,#eceef1);--ink2:light-dark(#5b6370,#a0a7b2);--line:light-dark(#e4e7ec,#2b3036);--bar:light-dark(#4a5260,#b8bec8);--k1:light-dark(#257de0,#338ced);--k2:light-dark(#f47230,#e76624);--k3:light-dark(#00b894,#00a888);--k5:light-dark(#ee7fac,#e24d8b);--good:#0aac23}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,"Segoe UI",sans-serif;overflow-x:clip}
a{color:inherit}
.band{padding-block:clamp(24px,3.5vw,48px);padding-left:max(5vw,16px);padding-right:max(5vw,16px)}
.alt{background:var(--panel)}
.wrap{max-width:1240px;margin:0 auto}
h1{font-weight:800;font-size:clamp(32px,4.4vw,50px);line-height:1.05;letter-spacing:-.02em;margin:0 0 10px}
h2{font-weight:800;font-size:clamp(24px,2.6vw,32px);line-height:1.1;letter-spacing:-.015em;margin:0 0 8px;text-wrap:balance}
h3{font-weight:700;font-size:18px;line-height:1.25;margin:0 0 6px}
p{margin:0 0 12px;max-width:72ch}
.sub,.note{color:var(--ink2)}
.note{font-size:14px}
.lede{font-size:18px;max-width:64ch}
.top{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:28px;align-items:end}
.figs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.fig1{background:var(--bg);padding:12px 14px}
.fig1 b{display:block;font-size:28px;font-weight:800;line-height:1.1;white-space:nowrap}
.fig1 span{display:block;font-size:14px;line-height:1.3}
.fig1 small{display:block;font-size:13px;color:var(--ink2);margin-top:4px}
.card{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0 0 20px}
.badge{display:inline-block;font-size:13px;font-weight:600;color:var(--ink2);border:1px solid var(--line);border-radius:999px;padding:0 8px;margin-left:6px;vertical-align:2px;white-space:nowrap}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;color:var(--ink2);font-size:14px;margin:0 0 10px}
.sw{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:0}
.axis,.row{display:grid;grid-template-columns:44px minmax(0,1fr) 120px;gap:10px;align-items:center}
.axis{font-size:13px;color:var(--ink2);height:22px}
.ticks{position:relative;height:100%}
.ticks span{position:absolute;transform:translateX(-50%);bottom:2px;white-space:nowrap}
.row{height:30px;border-radius:6px;position:relative}
.row:hover{background:var(--panel)}
.row .n{font-weight:700;font-size:14px;padding-left:6px;font-variant-numeric:tabular-nums}
.row .r{font-size:13px;color:var(--ink2);white-space:nowrap;font-variant-numeric:tabular-nums}
.row .r b{color:var(--ink);font-weight:600}
.trk{position:relative;height:100%}
.seg{position:absolute;top:13px;height:4px;border-radius:2px}
.seg.wipe{background:var(--line)}
.seg.kill{background:var(--good)}
.dt{position:absolute;top:10px;width:10px;height:10px;margin-left:-5px;border-radius:50%;box-shadow:0 0 0 2px var(--bg)}
.dt::after{content:"";position:absolute;inset:-6px}
.dt.loss{box-shadow:0 0 0 2px var(--bg),0 0 0 4px var(--ink)}
.dt:focus-visible{outline:2px solid var(--ink);outline-offset:3px}
.lost{position:absolute;top:0;margin-left:-5px;width:0;height:0;border-left:5px solid transparent;border-right:5px solid transparent;border-top:6px solid var(--ink)}
.k-scripted{background:var(--k5)}
.k-one_shot{background:var(--k2)}
.k-burst{background:var(--k1)}
.k-attrition{background:var(--k3)}
.k-unjudged{background:var(--ink2)}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:6px 8px;border-top:1px solid var(--line);vertical-align:top}
th{color:var(--ink2);font-weight:600;border-top:0;vertical-align:bottom}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tbody tr[data-tip]:hover td{background:var(--panel)}
.hb{display:grid;grid-template-columns:minmax(0,200px) minmax(0,1fr) 60px;gap:10px;align-items:center;font-size:14px;padding:4px 0 0}
.hb .lab{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hb .v{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.hb .trk2{position:relative;height:12px}
.hb .b{position:absolute;left:0;top:1px;height:10px;border-radius:0 4px 4px 0;background:var(--bar)}
.kinds{margin:0 0 4px;padding-left:210px;font-size:13px}
.meth li{margin-bottom:8px}
.tipc{position:fixed;left:0;top:0;pointer-events:none;z-index:9;background:var(--ink);color:var(--bg);font-size:13px;line-height:1.4;padding:8px 10px;border-radius:8px;max-width:300px}
.tipc[hidden]{display:none}
.tipc.foot{left:50%;top:auto;bottom:16px;transform:translateX(-50%)}
@media(max-width:900px){.top{grid-template-columns:minmax(0,1fr)}}
@media(max-width:600px){.figs{grid-template-columns:repeat(2,minmax(0,1fr))}.fig1 b{font-size:24px}.axis,.row{grid-template-columns:34px minmax(0,1fr) 84px;gap:6px}.row .r b{display:none}.hb{grid-template-columns:minmax(0,110px) minmax(0,1fr) 44px}.kinds{padding-left:0}table{font-size:13px}th,td{padding:6px 4px}.stack thead{display:none}.stack tr{display:grid;padding-block:8px;border-top:1px solid var(--line)}.stack td{display:block;border:0;padding:2px 0;text-align:right}.stack td::before{content:attr(data-l);color:var(--ink2);float:left;margin-right:12px;text-align:left}}
```

Create `src/wowperf/lab/pages/tips.js`. It must contain none of `FORBIDDEN_IN_SCRIPT`, none of the core's measurement calls (`getBoundingClientRect`, `offsetLeft`, `getComputedStyle`), and no `{{`, `{%` or `{#`.

It measures nothing on the page:
- **Under the pointer**, a tooltip sits beside the pointer, read from the event. It opens towards the middle of the window, so it stays on screen without its size being read.
- **On keyboard focus**, a tooltip shows at the foot of the window, through the `foot` class. Placing it beside the mark would mean measuring the mark.

```js
(function () {
  var shown = null;
  function hide() {
    if (shown) {
      shown.hidden = true;
      shown = null;
    }
  }
  function show(host) {
    var tip = host ? document.getElementById(host.getAttribute("data-tip")) : null;
    if (tip !== shown) {
      hide();
      if (tip) {
        tip.hidden = false;
        shown = tip;
      }
    }
    return tip;
  }
  function hostOf(target) {
    return target && target.closest ? target.closest("[data-tip]") : null;
  }
  document.addEventListener("pointermove", function (event) {
    var tip = show(hostOf(event.target));
    if (!tip) {
      return;
    }
    var leftward = event.clientX > window.innerWidth / 2;
    var upward = event.clientY > window.innerHeight / 2;
    tip.classList.remove("foot");
    tip.style.left = event.clientX + (leftward ? -14 : 14) + "px";
    tip.style.top = event.clientY + (upward ? -14 : 14) + "px";
    tip.style.transform =
      "translate(" + (leftward ? "-100%" : "0") + "," + (upward ? "-100%" : "0") + ")";
  });
  document.addEventListener("focusin", function (event) {
    var tip = show(hostOf(event.target));
    if (!tip) {
      return;
    }
    tip.style.left = "";
    tip.style.top = "";
    tip.style.transform = "";
    tip.classList.add("foot");
  });
  document.addEventListener("focusout", hide);
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      hide();
    }
  });
})();
```

Create `src/wowperf/lab/pages/kit.html.j2`:

```jinja
{#- The lab's page kit, in French: badges, labels, figures, tooltips, marks and bars. -#}
{% macro badge(confidence) %}<span class="badge">{% if confidence == "measured" %}mesuré{% elif confidence == "derived" %}dérivé{% elif confidence == "inferred" %}déduit{% elif confidence == "exploratory" %}exploratoire{% endif %}</span>{% endmacro %}
{% macro kind_label(kind) %}{% if kind == "scripted" %}scripté{% elif kind == "one_shot" %}one-shot{% elif kind == "burst" %}burst{% elif kind == "attrition" %}usure{% elif kind == "unjudged" %}non jugé{% endif %}{% endmacro %}
{% macro ordinal(n) %}{{ "1re" if n == 1 else n ~ "e" }}{% endmacro %}
{% macro difficulty(n) %}{% if n == 3 %}Normal{% elif n == 4 %}Héroïque{% elif n == 5 %}Mythique{% else %}difficulté {{ n }}{% endif %}{% endmacro %}
{% macro consumable_label(name) %}{% if name == "health potion" %}potion de soins{% elif name == "healthstone" %}pierre de soins{% else %}{{ name }}{% endif %}{% endmacro %}
{% macro figure(value, label, confidence, note="") %}<div class="fig1"><b>{{ value }}</b><span>{{ label }} {{ badge(confidence) }}</span>{% if note %}<small>{{ note }}</small>{% endif %}</div>{% endmacro %}
{% macro spread_figure(spread, label, confidence, empty) %}{% if spread %}<div class="fig1"><b>{{ spread.median }}</b><span>{{ label }}, médiane {{ badge(confidence) }}</span><small>{% if spread.count == 1 %}sur un seul pull{% else %}de {{ spread.low }} à {{ spread.high }}, sur {{ spread.count }} pulls{% endif %}</small></div>{% else %}<div class="fig1"><b>—</b><span>{{ label }} {{ badge(confidence) }}</span><small>{{ empty }}</small></div>{% endif %}{% endmacro %}
{% macro tip(id) %}<div class="tipc" id="{{ id }}" role="tooltip" hidden>{{ caller() }}</div>{% endmacro %}
{% macro mark(tip_id, left, kind, label, emphasis=false) %}<span class="dt k-{{ kind }}{% if emphasis %} loss{% endif %}" style="left:{{ left }}%" tabindex="0" role="img" aria-label="{{ label }}" data-tip="{{ tip_id }}"></span>{% endmacro %}
{% macro bar(label, width, value) %}<div class="hb"><span class="lab">{{ label }}</span><span class="trk2"><span class="b" style="width:{{ width }}%"></span></span><span class="v">{{ value }}</span></div>{% endmacro %}
```

In `.github/workflows/gate.yml`, replace the four lines from `render = pathlib.Path('src/wowperf/adapters/render')` through `sys.exit(f'no templates found under {render}')` with these lines, at the same indentation:

```python
          assets = []
          for render in (
              pathlib.Path('src/wowperf/adapters/render'),
              pathlib.Path('src/wowperf/lab/pages'),
          ):
              found = [p for p in sorted(render.iterdir()) if p.is_file() and p.suffix != '.py']
              if not found:
                  sys.exit(f'no templates found under {render}')
              assets += found
```

Leave the `missing` check and the closing `print` unchanged. Also replace the step's comment line `# compared against the render directory rather than a list kept by hand.` with `# compared against the template directories rather than a list kept by hand.`

- [ ] **Step 7: Run the tests and the wheel check**

Run: `uv run pytest tests/lab/test_kit.py tests/lab/test_figures.py -q` → all pass.

Then run the gate's wheel check locally with the new loop, exactly as `gate.yml` now states it (`uv build --wheel --out-dir <scratch dir>`, then the Python check against that directory). Expected: `... carries all N template files`. N is the core's count plus three.

- [ ] **Step 8: Run the gate and commit**

```bash
git add src/wowperf/lab/figures.py src/wowperf/lab/pages/__init__.py src/wowperf/lab/pages/render.py src/wowperf/lab/pages/theme.css src/wowperf/lab/pages/tips.js src/wowperf/lab/pages/kit.html.j2 tests/lab/test_figures.py tests/lab/test_kit.py .github/workflows/gate.yml
git commit -m "Add the lab's page kit: theme, tooltip script and French macros" -m "Design section 8: the atelier's look becomes the component's theme, without the Google font the core's rules forbid, and every chart ships its hover layer as tooltips written on the server, which the one script only shows, hides and places. The wheel check now covers the lab's page files, which no test running from the source tree would miss." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: The night page's model, builder and reader

**Files:**
- Create: `src/wowperf/lab/night_model.py`, `tests/lab/test_night_model.py`
- Create: `src/wowperf/lab/night.py`, `tests/lab/test_night_read.py`

**Interfaces:**
- `night_model.py` (pure, no I/O):
  - facts read from the views: `PullFacts`, `DeathFacts`, `KillerFacts`, `PooledFacts`, `NightRows`;
  - the page: `Mark`, `PullRow`, `KindCount`, `KillerRow`, `Tick`, `NightPage`;
  - `build_night_page(rows: NightRows) -> NightPage`.

  The fields are exactly those in the code below.
- `night.py`:
  - `class BossPulls(NamedTuple)`: `encounter_id`, `boss_name`, `pulls`;
  - `bosses_in(con, report_code) -> tuple[BossPulls, ...]`;
  - `choose_boss(report_code, bosses, boss: int | None) -> BossPulls`, which raises `ValueError` naming the choices;
  - `read_night(con, report_code, boss: BossPulls) -> NightRows`.

  Every query filters `side = 'ours'`.

- [ ] **Step 1: Write the failing builder tests**

Create `tests/lab/test_night_model.py`:

```python
# ABOUTME: The night page's builder: pulls, marks, figures, kinds, killers and defensives.
# ABOUTME: Facts in, a frozen page out; every figure formatted here and tested here.

from collections.abc import Sequence
from datetime import UTC, datetime

from wowperf.domain.analysis.death_kinds import DeathKind
from wowperf.lab.figures import Spread
from wowperf.lab.night_model import (
    DeathFacts,
    KillerFacts,
    KindCount,
    NightRows,
    PooledFacts,
    PullFacts,
    build_night_page,
)

NIGHT_MS = int(datetime(2026, 12, 17, 19, 30, tzinfo=UTC).timestamp() * 1000)


def pull_facts(
    fight_id: int,
    *,
    start_s: int,
    length_s: int,
    kill: bool = False,
    boss: float | None = 30.0,
    counted: int = 0,
    lost_s: int | None = None,
) -> PullFacts:
    return PullFacts(
        fight_id=fight_id, kill=kill, boss_percentage=None if kill else boss,
        start_ms=start_s * 1000, end_ms=(start_s + length_s) * 1000,
        deaths_before_loss=counted, lost_at_ms=None if lost_s is None else lost_s * 1000,
    )


def death_facts(
    fight_id: int,
    order: int,
    at_s: int,
    kind: DeathKind = DeathKind.BURST,
    *,
    player: str = "Emberkin",
    ability: str | None = "Venom Bolt",
    is_loss: bool = False,
    life: int | None = 1_000_000,
) -> DeathFacts:
    return DeathFacts(
        fight_id=fight_id, order=order, at_ms=at_s * 1000, is_loss=is_loss, kind=kind,
        player=player, ability=ability, max_hit_points=life,
        killing_hit=None if life is None else 400_000,
        window_damage=None if life is None else 800_000,
    )


def pooled(
    player: str, ability: str, *, group: str = "own", deaths: int = 1, **states: int
) -> PooledFacts:
    counts = {"ready": 0, "held": 0, "faded": 0, "pressed": 0, "cooldown": 0,
              "unjudged": 0, "unseen": 0, **states}
    return PooledFacts(group=group, player=player, ability=ability, deaths=deaths, **counts)


def night_rows(
    pulls: Sequence[PullFacts] = (),
    deaths: Sequence[DeathFacts] = (),
    killers: Sequence[KillerFacts] = (),
    pooled_rows: Sequence[PooledFacts] = (),
    report_start_ms: int | None = NIGHT_MS,
) -> NightRows:
    return NightRows(
        report_code="abc123", boss="Ula'tek", difficulty=5, report_start_ms=report_start_ms,
        pulls=tuple(pulls), deaths=tuple(deaths), killers=tuple(killers),
        pooled=tuple(pooled_rows), left_out=(),
    )


def a_night() -> NightRows:
    """A lost wipe, a kill and a short wipe, the longest pull 300 s."""
    return night_rows(
        pulls=[
            pull_facts(3, start_s=2_000, length_s=300, kill=True, counted=1),
            pull_facts(1, start_s=1_000, length_s=240, boss=12.34, counted=4, lost_s=63),
            pull_facts(2, start_s=1_500, length_s=60, boss=55.0),
        ],
        deaths=[
            death_facts(1, 1, 30), death_facts(1, 2, 41, DeathKind.ATTRITION),
            death_facts(1, 3, 52), death_facts(1, 4, 63, DeathKind.ONE_SHOT, is_loss=True),
            death_facts(3, 1, 150, DeathKind.SCRIPTED, player="Stonewake"),
        ],
    )


def test_pulls_are_numbered_in_the_order_they_were_pulled() -> None:
    page = build_night_page(a_night())
    assert [(row.fight_id, row.attempt) for row in page.pulls] == [(1, 1), (2, 2), (3, 3)]


def test_a_lost_wipe_states_its_length_its_boss_health_and_where_it_was_lost() -> None:
    lost = build_night_page(a_night()).pulls[0]
    assert (lost.duration, lost.boss_percent, lost.lost_clock) == ("4:00", "12,3", "1:03")
    assert (lost.width, lost.lost_left) == (80.0, 21.0)
    assert lost.tip_id == "tip-p1"
    assert lost.link == "https://www.warcraftlogs.com/reports/abc123#fight=1"
    assert lost.deaths_before_loss == 4


def test_a_kill_has_no_boss_health_and_no_loss() -> None:
    kill = build_night_page(a_night()).pulls[2]
    assert (kill.kill, kill.boss_percent, kill.lost_clock, kill.lost_left) == (
        True, None, None, None
    )


def test_each_counted_death_is_a_mark_at_its_moment_with_its_shares_of_a_life() -> None:
    first = build_night_page(a_night()).pulls[0].marks[0]
    assert (first.tip_id, first.left, first.clock, first.order) == ("tip-d1-1", 10.0, "0:30", 1)
    assert (first.hit_share, first.window_share) == (40, 80)
    assert [mark.is_loss for mark in build_night_page(a_night()).pulls[0].marks] == [
        False, False, False, True
    ]


def test_a_death_whose_life_was_never_read_has_no_shares() -> None:
    rows = night_rows(
        pulls=[pull_facts(1, start_s=0, length_s=100)],
        deaths=[death_facts(1, 1, 10, DeathKind.UNJUDGED, life=None)],
    )
    mark = build_night_page(rows).pulls[0].marks[0]
    assert (mark.hit_share, mark.window_share) == (None, None)


def test_the_header_figures_are_medians_and_ranges() -> None:
    page = build_night_page(a_night())
    assert page.duration == Spread(median="4:00", low="1:00", high="5:00", count=3)
    assert page.first_death == Spread(median="1:30", low="0:30", high="2:30", count=2)
    assert page.lost_at == Spread(median="1:03", low="1:03", high="1:03", count=1)
    assert (page.kills, page.best_wipe) == (1, "12,3")


def test_a_night_with_no_death_and_no_wipe_has_no_such_figures() -> None:
    page = build_night_page(night_rows(pulls=[pull_facts(1, start_s=0, length_s=100, kill=True)]))
    assert (page.first_death, page.lost_at, page.best_wipe) == (None, None, None)


def test_kinds_are_counted_in_a_fixed_order_and_the_unknown_only_when_it_occurs() -> None:
    page = build_night_page(a_night())
    assert page.kind_counts == (
        KindCount(kind=DeathKind.SCRIPTED, count=1),
        KindCount(kind=DeathKind.ONE_SHOT, count=1),
        KindCount(kind=DeathKind.BURST, count=2),
        KindCount(kind=DeathKind.ATTRITION, count=1),
    )
    with_unknown = night_rows(deaths=[death_facts(1, 1, 10, DeathKind.UNJUDGED, life=None)])
    assert build_night_page(with_unknown).kind_counts[-1] == KindCount(
        kind=DeathKind.UNJUDGED, count=1
    )


def test_killing_abilities_come_largest_first_with_their_kinds() -> None:
    killers = [
        KillerFacts(ability="Acidic Expulsion", scripted=0, one_shot=1, burst=0, attrition=0,
                    unjudged=0),
        KillerFacts(ability="Venom Bolt", scripted=0, one_shot=0, burst=3, attrition=1,
                    unjudged=0),
    ]
    rows = build_night_page(night_rows(killers=killers)).killers
    assert [(row.ability, row.deaths, row.width) for row in rows] == [
        ("Venom Bolt", 4, 100.0), ("Acidic Expulsion", 1, 25.0)
    ]
    assert rows[0].kinds == (
        KindCount(kind=DeathKind.BURST, count=3), KindCount(kind=DeathKind.ATTRITION, count=1)
    )


def test_defensives_come_readiest_first_and_one_never_seen_is_left_out() -> None:
    rows = night_rows(pooled_rows=[
        pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=2),
        pooled("Stonewake", "Shield Wall", deaths=2, ready=2),
        pooled("Emberkin", "Mirror Image", deaths=3, unseen=3),
        pooled("Emberkin", "healthstone", group="consumable", deaths=2, pressed=1, ready=1),
    ])
    page = build_night_page(rows)
    assert [(row.player, row.ability) for row in page.defensives] == [
        ("Stonewake", "Shield Wall"), ("Emberkin", "Ice Block")
    ]
    assert [(row.player, row.ability) for row in page.consumables] == [
        ("Emberkin", "healthstone")
    ]


def test_the_axis_ticks_every_minute_up_to_the_longest_pull() -> None:
    ticks = build_night_page(a_night()).ticks
    assert [(tick.left, tick.clock) for tick in ticks] == [
        (0.0, "0:00"), (20.0, "1:00"), (40.0, "2:00"), (60.0, "3:00"), (80.0, "4:00"),
        (100.0, "5:00"),
    ]


def test_the_date_is_the_report_s_start_read_in_utc() -> None:
    assert build_night_page(a_night()).date == "17/12/2026"
    assert build_night_page(night_rows(report_start_ms=None)).date is None


def test_the_rules_the_page_states_come_from_the_code_that_applies_them() -> None:
    page = build_night_page(a_night())
    assert (page.call_deaths, page.one_hit_percent, page.window_percent, page.window_seconds) == (
        4, 80, 70, 3
    )
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/lab/test_night_model.py -q`
Expected: `ModuleNotFoundError: No module named 'wowperf.lab.night_model'`.

- [ ] **Step 3: Write the model and builder**

Create `src/wowperf/lab/night_model.py`:

```python
# ABOUTME: The night page's view model, and the pure builder that fills it from the lab's rows.
# ABOUTME: Python computes and formats every figure; the template writes every sentence, in French.

from collections.abc import Sequence
from datetime import UTC, datetime

from wowperf.domain.analysis.death_kinds import ONE_HIT_SHARE, WINDOW_MS, WINDOW_SHARE, DeathKind
from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
from wowperf.domain.base import Frozen
from wowperf.lab.figures import Spread, clock, percent_text, share, spread

REPORT_URL = "https://www.warcraftlogs.com/reports/"
KIND_ORDER = (
    DeathKind.SCRIPTED, DeathKind.ONE_SHOT, DeathKind.BURST, DeathKind.ATTRITION,
    DeathKind.UNJUDGED,
)
TICK_MS = 60_000


class PullFacts(Frozen):
    """One pull, as the `wipe_summary` view reads it."""

    fight_id: int
    kill: bool
    boss_percentage: float | None
    start_ms: int
    end_ms: int
    deaths_before_loss: int
    lost_at_ms: int | None


class DeathFacts(Frozen):
    """One death counted before its pull's loss, as the `death_detail` view reads it."""

    fight_id: int
    order: int
    at_ms: int
    is_loss: bool
    kind: DeathKind
    player: str
    ability: str | None
    max_hit_points: int | None
    killing_hit: int | None
    window_damage: int | None


class KillerFacts(Frozen):
    """One killing ability's deaths before the loss, by kind, from `killing_abilities`."""

    ability: str | None
    scripted: int
    one_shot: int
    burst: int
    attrition: int
    unjudged: int


class PooledFacts(Frozen):
    """One player's defensive or consumable, its states pooled over the night's deaths."""

    group: str
    player: str
    ability: str
    deaths: int
    ready: int
    held: int
    faded: int
    pressed: int
    cooldown: int
    unjudged: int
    unseen: int


class NightRows(Frozen):
    """Everything the page reads for one boss on one night, our side only.

    `left_out` names the boss's pulls at another difficulty than its first
    pull's: the page leaves them out, and the command says so.
    """

    report_code: str
    boss: str
    difficulty: int
    report_start_ms: int | None
    pulls: tuple[PullFacts, ...]
    deaths: tuple[DeathFacts, ...]
    killers: tuple[KillerFacts, ...]
    pooled: tuple[PooledFacts, ...]
    left_out: tuple[int, ...]


class Mark(Frozen):
    tip_id: str
    left: float
    kind: DeathKind
    order: int
    clock: str
    player: str
    ability: str | None
    is_loss: bool
    hit_share: int | None
    window_share: int | None


class PullRow(Frozen):
    fight_id: int
    attempt: int
    tip_id: str
    link: str
    duration: str
    width: float
    kill: bool
    boss_percent: str | None
    deaths_before_loss: int
    lost_clock: str | None
    lost_left: float | None
    marks: tuple[Mark, ...]


class KindCount(Frozen):
    kind: DeathKind
    count: int


class KillerRow(Frozen):
    ability: str | None
    deaths: int
    width: float
    kinds: tuple[KindCount, ...]


class Tick(Frozen):
    left: float
    clock: str


class NightPage(Frozen):
    """The page, every figure formatted; its stated rules come from the code applying them."""

    report_code: str
    report_link: str
    boss: str
    difficulty: int
    date: str | None
    pulls: tuple[PullRow, ...]
    kills: int
    best_wipe: str | None
    duration: Spread | None
    first_death: Spread | None
    lost_at: Spread | None
    kind_counts: tuple[KindCount, ...]
    killers: tuple[KillerRow, ...]
    defensives: tuple[PooledFacts, ...]
    consumables: tuple[PooledFacts, ...]
    ticks: tuple[Tick, ...]
    call_deaths: int
    one_hit_percent: int
    window_percent: int
    window_seconds: int


def at_left(ms: int, axis_ms: int) -> float:
    """Where a moment, or a length, sits along an axis, as a percentage of its width."""
    return round(100 * ms / axis_ms, 2)


def _marks(pull: PullFacts, deaths: Sequence[DeathFacts], axis_ms: int) -> tuple[Mark, ...]:
    return tuple(
        Mark(
            tip_id=f"tip-d{pull.fight_id}-{death.order}",
            left=at_left(death.at_ms, axis_ms),
            kind=death.kind,
            order=death.order,
            clock=clock(death.at_ms),
            player=death.player,
            ability=death.ability,
            is_loss=death.is_loss,
            hit_share=share(death.killing_hit, death.max_hit_points),
            window_share=share(death.window_damage, death.max_hit_points),
        )
        for death in sorted(deaths, key=lambda death: death.order)
    )


def _pull_row(
    attempt: int,
    pull: PullFacts,
    deaths: Sequence[DeathFacts],
    report_code: str,
    axis_ms: int,
) -> PullRow:
    length = pull.end_ms - pull.start_ms
    lost = pull.lost_at_ms
    return PullRow(
        fight_id=pull.fight_id,
        attempt=attempt,
        tip_id=f"tip-p{pull.fight_id}",
        link=f"{REPORT_URL}{report_code}#fight={pull.fight_id}",
        duration=clock(length),
        width=at_left(length, axis_ms),
        kill=pull.kill,
        boss_percent=(
            None if pull.kill or pull.boss_percentage is None
            else percent_text(pull.boss_percentage)
        ),
        deaths_before_loss=pull.deaths_before_loss,
        lost_clock=None if lost is None else clock(lost),
        lost_left=None if lost is None else at_left(lost, axis_ms),
        marks=_marks(pull, deaths, axis_ms),
    )


def _kind_counts(deaths: Sequence[DeathFacts]) -> tuple[KindCount, ...]:
    """Every kind with its count; the unknown only when some death reads as it."""
    counts = tuple(
        KindCount(kind=kind, count=sum(1 for death in deaths if death.kind is kind))
        for kind in KIND_ORDER
    )
    return tuple(c for c in counts if c.kind is not DeathKind.UNJUDGED or c.count)


def _kinds_of(killer: KillerFacts) -> tuple[KindCount, ...]:
    found = {
        DeathKind.SCRIPTED: killer.scripted,
        DeathKind.ONE_SHOT: killer.one_shot,
        DeathKind.BURST: killer.burst,
        DeathKind.ATTRITION: killer.attrition,
        DeathKind.UNJUDGED: killer.unjudged,
    }
    return tuple(KindCount(kind=kind, count=found[kind]) for kind in KIND_ORDER if found[kind])


def _killer_rows(killers: Sequence[KillerFacts]) -> tuple[KillerRow, ...]:
    """Largest first, each bar as wide as its share of the largest."""
    totals = [(sum(count.count for count in _kinds_of(k)), k) for k in killers]
    largest = max((total for total, _ in totals), default=0)
    ordered = sorted(totals, key=lambda pair: (-pair[0], pair[1].ability or ""))
    return tuple(
        KillerRow(
            ability=killer.ability, deaths=total, width=at_left(total, largest),
            kinds=_kinds_of(killer),
        )
        for total, killer in ordered
    )


def _pooled(pooled: Sequence[PooledFacts], group: str) -> tuple[PooledFacts, ...]:
    """One group's rows, readiest first. A tool never seen at any of its deaths is left out:
    a talent not taken looks exactly like a button never pressed."""
    rows = [row for row in pooled if row.group == group and row.unseen < row.deaths]
    return tuple(sorted(rows, key=lambda row: (-row.ready, -row.deaths, row.player, row.ability)))


def _ticks(axis_ms: int) -> tuple[Tick, ...]:
    return tuple(
        Tick(left=at_left(ms, axis_ms), clock=clock(ms)) for ms in range(0, axis_ms + 1, TICK_MS)
    )


def _date(report_start_ms: int | None) -> str | None:
    """The night's date, read in UTC: a European raid logs its start the same day there."""
    if report_start_ms is None:
        return None
    return datetime.fromtimestamp(report_start_ms / 1000, tz=UTC).strftime("%d/%m/%Y")


def build_night_page(rows: NightRows) -> NightPage:
    pulls = sorted(rows.pulls, key=lambda pull: pull.start_ms)
    axis_ms = max((pull.end_ms - pull.start_ms for pull in pulls), default=0) or 1
    by_fight: dict[int, list[DeathFacts]] = {}
    for death in rows.deaths:
        by_fight.setdefault(death.fight_id, []).append(death)
    wipes = [
        percent
        for pull in pulls
        if not pull.kill and (percent := pull.boss_percentage) is not None
    ]
    losses = [lost for pull in pulls if (lost := pull.lost_at_ms) is not None]
    return NightPage(
        report_code=rows.report_code,
        report_link=f"{REPORT_URL}{rows.report_code}",
        boss=rows.boss,
        difficulty=rows.difficulty,
        date=_date(rows.report_start_ms),
        pulls=tuple(
            _pull_row(attempt, pull, by_fight.get(pull.fight_id, []), rows.report_code, axis_ms)
            for attempt, pull in enumerate(pulls, start=1)
        ),
        kills=sum(1 for pull in pulls if pull.kill),
        best_wipe=percent_text(min(wipes)) if wipes else None,
        duration=spread([pull.end_ms - pull.start_ms for pull in pulls], clock),
        first_death=spread([death.at_ms for death in rows.deaths if death.order == 1], clock),
        lost_at=spread(losses, clock),
        kind_counts=_kind_counts(rows.deaths),
        killers=_killer_rows(rows.killers),
        defensives=_pooled(rows.pooled, "own"),
        consumables=_pooled(rows.pooled, "consumable"),
        ticks=_ticks(axis_ms),
        call_deaths=WIPE_CALL_DEATHS,
        one_hit_percent=round(100 * ONE_HIT_SHARE),
        window_percent=round(100 * WINDOW_SHARE),
        window_seconds=WINDOW_MS // 1000,
    )
```

Run: `uv run pytest tests/lab/test_night_model.py -q` → all pass.

- [ ] **Step 4: Write the failing reader tests**

Create `tests/lab/test_night_read.py`:

```python
# ABOUTME: Reading one boss's night from the lab's views: our side only, one difficulty.
# ABOUTME: Choosing the boss: alone it is taken, among several it must be named.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import CODE, ENCOUNTER, ability, death, fight, player, put, state
from wowperf.domain.analysis.death_kinds import DeathKind
from wowperf.lab.night import BossPulls, bosses_in, choose_boss, read_night
from wowperf.lab.store import Connection, connect

OTHER_BOSS = 3421


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def a_night(con: Connection) -> None:
    """Two Mythic pulls of one boss, one Heroic pull of it, one pull of another boss,
    and another guild's pull of the same boss."""
    put(
        con, "fights",
        fight(1, report_start_ms=1_000), fight(2, kill=True), fight(3, difficulty=4),
        fight(4, encounter_id=OTHER_BOSS, boss_name="The Twin Fangs"),
        fight(5, side="others"),
    )
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(1, 12, "Stonewake"), player(2, 11, "Emberkin"),
        player(5, 11, "Кириллица"),
    )
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000), death(1, 12, 2, 41_000, "one_shot"),
        death(1, 11, 3, 70_000, before_loss=False), death(5, 11, 1, 20_000),
    )
    put(
        con, "death_defensives",
        state(1, 11, 30_000, "Ice Block", "ready", ability_id=45438),
        state(5, 11, 20_000, "Ice Block", "ready", ability_id=45438),
    )


def test_the_bosses_of_our_side_are_listed_in_the_order_first_pulled(con: Connection) -> None:
    a_night(con)
    assert bosses_in(con, CODE) == (
        BossPulls(ENCOUNTER, "Ula'tek", 3), BossPulls(OTHER_BOSS, "The Twin Fangs", 1)
    )


def test_a_report_s_only_boss_is_taken_without_being_named() -> None:
    only = BossPulls(ENCOUNTER, "Ula'tek", 3)
    assert choose_boss(CODE, (only,), None) == only


def test_among_several_bosses_one_must_be_named_and_the_choices_are_listed() -> None:
    bosses = (BossPulls(ENCOUNTER, "Ula'tek", 3), BossPulls(OTHER_BOSS, "The Twin Fangs", 1))
    with pytest.raises(ValueError, match="--boss") as refused:
        choose_boss(CODE, bosses, None)
    assert "3492 Ula'tek (3 pulls)" in str(refused.value)
    assert "3421 The Twin Fangs (1 pull)" in str(refused.value)
    assert choose_boss(CODE, bosses, OTHER_BOSS) == bosses[1]


def test_a_boss_the_report_does_not_hold_is_refused_with_the_ones_it_does() -> None:
    with pytest.raises(ValueError, match="no boss 9999.*3492 Ula'tek"):
        choose_boss(CODE, (BossPulls(ENCOUNTER, "Ula'tek", 3),), 9999)


def test_a_report_the_database_does_not_hold_says_how_to_load_it() -> None:
    with pytest.raises(ValueError, match="wowperf lab provision"):
        choose_boss(CODE, (), None)


def test_the_night_reads_our_pulls_of_the_boss_at_its_first_difficulty(con: Connection) -> None:
    a_night(con)
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))

    assert (rows.boss, rows.difficulty, rows.report_start_ms) == ("Ula'tek", 5, 1_000)
    assert [pull.fight_id for pull in rows.pulls] == [1, 2]
    assert rows.left_out == (3,)
    assert [(d.fight_id, d.order, d.player, d.kind) for d in rows.deaths] == [
        (1, 1, "Emberkin", DeathKind.BURST), (1, 2, "Stonewake", DeathKind.ONE_SHOT)
    ]
    assert [(k.ability, k.burst, k.one_shot) for k in rows.killers] == [("Venom Bolt", 1, 1)]
    assert [(p.player, p.ability, p.ready) for p in rows.pooled] == [("Emberkin", "Ice Block", 1)]


def test_no_name_from_another_guild_is_read(con: Connection) -> None:
    a_night(con)
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))

    assert "Кириллица" not in rows.model_dump_json()
```

- [ ] **Step 5: Run them to see them fail**

Run: `uv run pytest tests/lab/test_night_read.py -q`
Expected: `ModuleNotFoundError: No module named 'wowperf.lab.night'`.

- [ ] **Step 6: Write the reader**

Create `src/wowperf/lab/night.py`:

```python
# ABOUTME: Reads one boss's night from the lab's views, for our side only, and picks the boss.
# ABOUTME: The page's facts come from tested views; nothing here judges or computes a figure.

from collections.abc import Sequence
from typing import Any, NamedTuple

from wowperf.lab.night_model import (
    DeathFacts,
    KillerFacts,
    NightRows,
    PooledFacts,
    PullFacts,
)
from wowperf.lab.store import Connection

OURS = "report_code = ? AND side = 'ours' AND encounter_id = ? AND difficulty = ?"
"""The page's scope: one report, our side, one boss, one difficulty. No other guild's row
passes it, which is how no name of theirs reaches the page."""


class BossPulls(NamedTuple):
    encounter_id: int
    boss_name: str
    pulls: int


def bosses_in(con: Connection, report_code: str) -> tuple[BossPulls, ...]:
    """Our bosses in the report, in the order each was first pulled, with their pull counts."""
    rows = con.execute(
        "SELECT encounter_id, any_value(boss_name), count(*) FROM fights "
        "WHERE report_code = ? AND side = 'ours' "
        "GROUP BY encounter_id ORDER BY min(start_ms)",
        [report_code],
    ).fetchall()
    return tuple(
        BossPulls(int(encounter), str(name), int(pulls)) for encounter, name, pulls in rows
    )


def choose_boss(report_code: str, bosses: Sequence[BossPulls], boss: int | None) -> BossPulls:
    """The boss the page is drawn for: the one named, or the report's only one."""
    if not bosses:
        raise ValueError(
            f"Report {report_code} is not in the lab database; fetch it with "
            f"`wowperf lab provision {report_code}`, or rebuild it from the raw store with "
            f"`wowperf lab load {report_code}`"
        )
    listing = "; ".join(
        f"{b.encounter_id} {b.boss_name} ({b.pulls} pull{'' if b.pulls == 1 else 's'})"
        for b in bosses
    )
    if boss is None:
        if len(bosses) == 1:
            return bosses[0]
        raise ValueError(
            f"Report {report_code} holds several bosses; name one with --boss: {listing}"
        )
    for candidate in bosses:
        if candidate.encounter_id == boss:
            return candidate
    raise ValueError(f"Report {report_code} holds no boss {boss}; it holds: {listing}")


def read_night(con: Connection, report_code: str, boss: BossPulls) -> NightRows:
    """Everything the page draws for `boss`, at the difficulty of its first pull."""
    first = con.execute(
        "SELECT difficulty, report_start_ms FROM fights WHERE report_code = ? AND side = 'ours' "
        "AND encounter_id = ? ORDER BY start_ms LIMIT 1",
        [report_code, boss.encounter_id],
    ).fetchone()
    if first is None:
        raise ValueError(f"Report {report_code} holds no pull of boss {boss.encounter_id}")
    difficulty, report_start_ms = int(first[0]), first[1]
    scope = [report_code, boss.encounter_id, difficulty]

    # Each query names its columns after the fields of the facts it fills.
    pulls = _records(
        con,
        "SELECT fight_id, kill, boss_percentage, start_ms, end_ms, deaths_before_loss, "
        f"lost_at_ms FROM wipe_summary WHERE {OURS} ORDER BY start_ms",
        scope,
    )
    deaths = _records(
        con,
        'SELECT fight_id, death_order AS "order", at_ms, is_loss, kind, name AS player, '
        "ability_name AS ability, max_hit_points, killing_hit, window_damage "
        f"FROM death_detail WHERE {OURS} AND before_loss ORDER BY fight_id, death_order",
        scope,
    )
    killers = _records(
        con,
        "SELECT ability_name AS ability, scripted, one_shot, burst, attrition, unjudged "
        f"FROM killing_abilities WHERE {OURS}",
        scope,
    )
    pooled = _records(
        con,
        'SELECT grp AS "group", name AS player, ability_name AS ability, deaths, ready, held, '
        f"faded, pressed, cooldown, unjudged, unseen FROM pooled_defensives WHERE {OURS} "
        "AND grp IN ('own', 'consumable')",
        scope,
    )
    left_out = _records(
        con,
        "SELECT fight_id FROM fights WHERE report_code = ? AND side = 'ours' "
        "AND encounter_id = ? AND difficulty <> ? ORDER BY start_ms",
        scope,
    )
    return NightRows(
        report_code=report_code, boss=boss.boss_name, difficulty=difficulty,
        report_start_ms=report_start_ms,
        pulls=tuple(PullFacts(**row) for row in pulls),
        deaths=tuple(DeathFacts(**row) for row in deaths),
        killers=tuple(KillerFacts(**row) for row in killers),
        pooled=tuple(PooledFacts(**row) for row in pooled),
        left_out=tuple(int(row["fight_id"]) for row in left_out),
    )


def _records(con: Connection, sql: str, params: Sequence[object]) -> list[dict[str, Any]]:
    """Each row of a query as a dict keyed by its column names."""
    cursor = con.execute(sql, list(params))
    names = [column[0] for column in cursor.description or ()]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
```

`DeathFacts.kind` is a `DeathKind`; pydantic turns the stored text into the enum, and refuses a value outside it.

- [ ] **Step 7: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_night_model.py tests/lab/test_night_read.py -q` → all pass.

- [ ] **Step 8: Run the gate and commit**

```bash
git add src/wowperf/lab/night_model.py src/wowperf/lab/night.py tests/lab/test_night_model.py tests/lab/test_night_read.py
git commit -m "Build the night page's model from the lab's views" -m "The reader takes one boss's pulls at the difficulty of its first pull, for our side only, which is how no other guild's name can reach the page. The pure builder formats every figure, medians and ranges rather than means, and draws the rules the page states from the constants that apply them." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: The night page, and the owner's rules as tests

**Files:**
- Create: `src/wowperf/lab/pages/night.html.j2`
- Modify: `src/wowperf/lab/pages/render.py`
- Create: `tests/lab/test_night_page.py`

**Interfaces:**
- Produces `render_night_page(page: NightPage) -> str` in `wowperf.lab.pages.render`.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_night_page.py`:

```python
# ABOUTME: The night page as drawn: the core's page rules, and the owner's as tests.
# ABOUTME: French, a badge on every figure, medians never means, no other guild's name.

import re
from pathlib import Path

from tests.lab.page_rules import assert_self_contained
from tests.lab.rows import CODE, ability, death, fight, player, put, state
from tests.lab.test_night_model import a_night, night_rows, pooled
from wowperf.lab.night import bosses_in, read_night
from wowperf.lab.night_model import build_night_page
from wowperf.lab.pages.render import render_night_page
from wowperf.lab.store import connect

ENGLISH = re.compile(
    r"\b(the|and|with|died|deaths|ready|cooldown|pressed|held|faded|unseen|unjudged"
    r"|attrition|scripted|one_shot|median|mean|average)\b",
    re.IGNORECASE,
)


def page_html() -> str:
    rows = a_night().model_copy(update={"pooled": (
        pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=2),
        pooled("Emberkin", "healthstone", group="consumable", deaths=2, pressed=1, ready=1),
    )})
    return render_night_page(build_night_page(rows))


def visible_text(html: str) -> str:
    without = re.sub(r"<(style|script)\b.*?</\1>", " ", html, flags=re.S | re.I)
    return re.sub(r"<[^>]+>", " ", without)


def test_the_page_keeps_every_rule_the_core_s_reports_keep() -> None:
    assert_self_contained(page_html())


def test_the_page_is_in_french() -> None:
    html = page_html()
    assert '<html lang="fr">' in html
    assert ENGLISH.findall(visible_text(html)) == []
    assert "Pourquoi on wipe" in html


def test_every_figure_carries_a_badge() -> None:
    html = page_html()
    figures = re.findall(r'<div class="fig1">(.*?)</div>', html, flags=re.S)
    headers = re.findall(r'<th class="num">(.*?)</th>', html, flags=re.S)
    charts = re.findall(r'<div class="card chart"[^>]*>\s*<h3>(.*?)</h3>', html, flags=re.S)

    assert len(figures) == 6
    assert all('class="badge"' in figure for figure in figures)
    assert headers and all('class="badge"' in header for header in headers)
    assert len(charts) == 2
    assert all('class="badge"' in chart for chart in charts)


def test_figures_are_medians_and_ranges_never_means() -> None:
    text = visible_text(page_html()).lower()
    assert "moyenne" not in text
    assert "médiane" in text
    assert "de 1:00 à 5:00, sur 3 pulls" in text


def test_every_hover_target_has_its_tooltip_and_every_tooltip_starts_hidden() -> None:
    html = page_html()
    targets = set(re.findall(r'data-tip="([^"]+)"', html))
    tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)

    assert targets
    assert targets == set(tips)
    assert html.count('class="tipc"') == len(tips)


def test_each_death_mark_can_be_reached_from_the_keyboard() -> None:
    marks = re.findall(r'<span class="dt [^"]*"[^>]*>', page_html())
    assert len(marks) == 5
    for mark in marks:
        assert 'tabindex="0"' in mark and 'role="img"' in mark and 'aria-label="' in mark


def test_a_pull_s_tooltip_lists_its_counted_deaths_and_its_loss() -> None:
    html = page_html()
    tip = re.search(r'<div class="tipc" id="tip-p1"[^>]*>(.*?)</div>', html, flags=re.S)
    assert tip is not None
    assert "Perdu à 1:03" in tip.group(1)
    assert "1:03 Emberkin : Venom Bolt (one-shot)" in tip.group(1)


def test_the_method_states_the_lines_the_code_applies() -> None:
    text = visible_text(page_html())
    assert "80 % d'une vie" in text
    assert "70 % d'une vie encaissés dans les 3 dernières secondes" in text
    assert "4e mort" in text


def test_a_night_with_nothing_to_count_still_renders() -> None:
    html = render_night_page(build_night_page(night_rows()))
    assert_self_contained(html)
    assert "Aucune mort comptée." in html
    assert "Aucun défensif vu à une mort comptée." in html


def test_a_name_from_another_guild_never_reaches_the_page(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1), fight(2, side="others"))
        put(con, "players", player(1, 11, "Emberkin"), player(2, 11, "Кириллица"))
        put(con, "abilities", ability(900, "Venom Bolt"))
        put(con, "death_kinds", death(1, 11, 1, 30_000), death(2, 11, 1, 20_000))
        put(
            con, "death_defensives",
            state(1, 11, 30_000, "Ice Block", "ready"),
            state(2, 11, 20_000, "Ice Block", "ready"),
        )
        (boss,) = bosses_in(con, CODE)
        html = render_night_page(build_night_page(read_night(con, CODE, boss)))
    finally:
        con.close()

    assert "Emberkin" in html
    assert "Кириллица" not in html
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/lab/test_night_page.py -q`
Expected: `ImportError: cannot import name 'render_night_page'`.

- [ ] **Step 3: Write the renderer and the template**

Append to `src/wowperf/lab/pages/render.py` (import `NightPage` from `wowperf.lab.night_model` at the top):

```python
def render_night_page(page: NightPage) -> str:
    """One self-contained page: one inline script that only shows and places tooltips."""
    return environment().get_template("night.html.j2").render(page=page)
```

Create `src/wowperf/lab/pages/night.html.j2`:

```jinja
{% import "kit.html.j2" as kit %}
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ page.boss }} · {{ kit.difficulty(page.difficulty) }}{% if page.date %} · {{ page.date }}{% endif %}</title>
<style>
{% include "theme.css" %}
</style>
</head>
<body>
<header class="band" id="haut">
<div class="wrap top">
<div>
<p class="sub">{{ kit.difficulty(page.difficulty) }}{% if page.date %} · soirée du {{ page.date }}{% endif %} · <a href="{{ page.report_link }}">rapport Warcraft Logs</a></p>
<h1>{{ page.boss }}</h1>
<p class="lede">Pourquoi les pulls sont perdus, et ce qu'il restait à chaque mort, jusqu'à la perte de chaque pull.</p>
</div>
<div class="figs">
{{ kit.figure(page.pulls|length, "pulls" if page.pulls|length > 1 else "pull", "measured") }}
{{ kit.figure(page.kills, "kills" if page.kills > 1 else "kill", "measured") }}
{% if page.best_wipe %}
{{ kit.figure(page.best_wipe ~ " %", "vie du boss au meilleur wipe", "measured") }}
{% else %}
{{ kit.figure("—", "vie du boss au meilleur wipe", "measured", "aucun wipe") }}
{% endif %}
{{ kit.spread_figure(page.duration, "durée d'un pull", "measured", "aucun pull") }}
{{ kit.spread_figure(page.first_death, "première mort", "measured", "aucune mort") }}
{{ kit.spread_figure(page.lost_at, "moment de la perte", "derived", "aucun pull perdu") }}
</div>
</div>
</header>
<section class="band alt" id="wipes">
<div class="wrap">
<h2>Pourquoi on wipe</h2>
<p class="note">Une mort compte jusqu'à la perte du pull, à la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur ; sur un kill, et sur un wipe qui n'y arrive pas, toutes les morts comptent. Celles d'après, quand le raid saute, ne comptent pas.</p>
<p class="legend">{% for count in page.kind_counts %}<span><i class="sw k-{{ count.kind }}"></i>{{ kit.kind_label(count.kind) }} {{ count.count }}</span>{% endfor %}{{ kit.badge("derived") }}</p>
<div class="card chart" id="chronologie">
<h3>Chaque pull et ses morts comptées {{ kit.badge("derived") }}</h3>
<div class="axis"><span></span><div class="ticks">{% for tick in page.ticks %}<span style="left:{{ tick.left }}%">{{ tick.clock }}</span>{% endfor %}</div><span></span></div>
<div class="rows">
{% for pull in page.pulls %}
<div class="row" data-tip="{{ pull.tip_id }}"><span class="n">{{ pull.attempt }}</span><span class="trk"><span class="seg {{ 'kill' if pull.kill else 'wipe' }}" style="left:0;width:{{ pull.width }}%"></span>{% if pull.lost_left is not none %}<span class="lost" style="left:{{ pull.lost_left }}%"></span>{% endif %}{% for mark in pull.marks %}{{ kit.mark(mark.tip_id, mark.left, mark.kind, mark.player ~ ", " ~ kit.kind_label(mark.kind) ~ ", " ~ mark.clock, mark.is_loss) }}{% endfor %}</span><span class="r">{{ pull.duration }} <b>{% if pull.kill %}kill{% else %}wipe{% endif %}</b></span></div>
{% endfor %}
</div>
</div>
<div class="card chart" id="tueurs">
<h3>Ce qui tue avant la perte {{ kit.badge("derived") }}</h3>
{% for killer in page.killers %}
{{ kit.bar(killer.ability or "capacité non nommée", killer.width, killer.deaths) }}
<p class="kinds note">{% for count in killer.kinds %}{{ kit.kind_label(count.kind) }} {{ count.count }}{% if not loop.last %} · {% endif %}{% endfor %}</p>
{% else %}
<p class="note">Aucune mort comptée.</p>
{% endfor %}
</div>
<div class="card scroll" id="pulls">
<h3>Les pulls</h3>
<table class="stack">
<thead><tr><th>Pull</th><th class="num">Durée {{ kit.badge("measured") }}</th><th>Issue {{ kit.badge("measured") }}</th><th class="num">Morts comptées {{ kit.badge("derived") }}</th><th class="num">Perdu à {{ kit.badge("derived") }}</th><th>Première mort {{ kit.badge("derived") }}</th></tr></thead>
<tbody>
{% for pull in page.pulls %}
<tr data-tip="{{ pull.tip_id }}"><td data-l="Pull"><a href="{{ pull.link }}">{{ pull.attempt }}</a></td><td class="num" data-l="Durée">{{ pull.duration }}</td><td data-l="Issue">{% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}</td><td class="num" data-l="Morts comptées">{{ pull.deaths_before_loss }}</td><td class="num" data-l="Perdu à">{{ pull.lost_clock or "—" }}</td><td data-l="Première mort">{% if pull.marks %}{{ pull.marks[0].clock }} {{ pull.marks[0].player }}, {{ pull.marks[0].ability or "capacité non nommée" }} ({{ kit.kind_label(pull.marks[0].kind) }}){% else %}—{% endif %}</td></tr>
{% endfor %}
</tbody>
</table>
</div>
</div>
</section>
<section class="band" id="defensifs">
<div class="wrap">
<h2>Défensifs à chaque mort</h2>
<p class="note">À chaque mort comptée, l'état de chaque défensif du joueur au coup fatal, cumulé sur la soirée, le plus souvent prêt en tête. Un défensif jamais vu à aucune de ses morts est omis : un talent non pris ressemble à un bouton jamais pressé.</p>
<div class="card scroll">
<table class="stack">
<thead><tr><th>Joueur</th><th>Défensif</th><th class="num">Morts {{ kit.badge("derived") }}</th><th class="num">Prêt {{ kit.badge("inferred") }}</th><th class="num">Tenu {{ kit.badge("derived") }}</th><th class="num">Estompé {{ kit.badge("derived") }}</th><th class="num">Pressé {{ kit.badge("measured") }}</th><th class="num">En recharge {{ kit.badge("inferred") }}</th><th class="num">Non jugé {{ kit.badge("derived") }}</th><th class="num">Jamais vu {{ kit.badge("measured") }}</th></tr></thead>
<tbody>
{% for row in page.defensives %}
<tr><td data-l="Joueur">{{ row.player }}</td><td data-l="Défensif">{{ row.ability }}</td><td class="num" data-l="Morts">{{ row.deaths }}</td><td class="num" data-l="Prêt">{{ row.ready }}</td><td class="num" data-l="Tenu">{{ row.held }}</td><td class="num" data-l="Estompé">{{ row.faded }}</td><td class="num" data-l="Pressé">{{ row.pressed }}</td><td class="num" data-l="En recharge">{{ row.cooldown }}</td><td class="num" data-l="Non jugé">{{ row.unjudged }}</td><td class="num" data-l="Jamais vu">{{ row.unseen }}</td></tr>
{% else %}
<tr><td colspan="10">Aucun défensif vu à une mort comptée.</td></tr>
{% endfor %}
</tbody>
</table>
</div>
<h3>Consommables de survie</h3>
<div class="card scroll">
<table class="stack">
<thead><tr><th>Joueur</th><th>Consommable</th><th class="num">Morts {{ kit.badge("derived") }}</th><th class="num">Prêt {{ kit.badge("inferred") }}</th><th class="num">Bu {{ kit.badge("measured") }}</th><th class="num">En recharge {{ kit.badge("inferred") }}</th><th class="num">Non jugé {{ kit.badge("derived") }}</th></tr></thead>
<tbody>
{% for row in page.consumables %}
<tr><td data-l="Joueur">{{ row.player }}</td><td data-l="Consommable">{{ kit.consumable_label(row.ability) }}</td><td class="num" data-l="Morts">{{ row.deaths }}</td><td class="num" data-l="Prêt">{{ row.ready }}</td><td class="num" data-l="Bu">{{ row.pressed }}</td><td class="num" data-l="En recharge">{{ row.cooldown }}</td><td class="num" data-l="Non jugé">{{ row.unjudged }}</td></tr>
{% else %}
<tr><td colspan="7">Aucun consommable jugé à une mort comptée.</td></tr>
{% endfor %}
</tbody>
</table>
</div>
</div>
</section>
<section class="band alt" id="methode">
<div class="wrap">
<h2>Méthode et limites</h2>
<ul class="meth">
<li><b>Type de mort.</b> Lu sur les coups reçus par le joueur, rapportés à sa vie maximale. Scripté : l'excès de dégâts du coup fatal dépasse à lui seul une vie entière. One-shot : un seul coup, absorbé et excès compris, fait au moins {{ page.one_hit_percent }} % d'une vie. Burst : au moins {{ page.window_percent }} % d'une vie encaissés dans les {{ page.window_seconds }} dernières secondes, absorbé compris, excès non compris. Usure : tout le reste. Le burst est le cas courant et l'usure sa traîne : la plupart des morts encaissent une vie entière dans leurs dernières secondes.</li>
<li><b>Non jugé.</b> Le journal ne porte pas le coup fatal que la mort nomme, ou n'a jamais lu la vie du joueur : la page le dit plutôt que de deviner.</li>
<li><b>Vie maximale.</b> La dernière lecture portée par un sort du joueur avant sa mort, sinon la plus haute de son pull.</li>
<li><b>Perte d'un pull.</b> À la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, comptée dans l'ordre du temps ; un joueur relevé qui meurt de nouveau compte deux fois. C'est une règle fixe, mesurée sur des pulls à vingt, et elle peut se tromper : un raid peut s'en relever.</li>
<li><b>Défensifs.</b> Prêt et en recharge supposent les temps de recharge de la liste du projet, sans réduction de talent. Tenu : pressé et encore actif au coup fatal. Estompé : pressé, mais fini avant. Pressé : sans qu'on puisse le dire. Non jugé : la recharge remonte avant le début du pull, où un usage aurait pu la vider. Un consommable n'est jugé que si sa recharge tient entière dans le pull.</li>
<li><b>Chiffres.</b> Une médiane et sa plage, sur les pulls du boss à la difficulté de son premier pull. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas. Exploratoire : requête écrite en séance, non testée.</li>
<li><b>Ce qui n'est pas ici.</b> Les recharges de groupe aux moments les plus lourds, et la comparaison aux soirées précédentes comme aux autres guildes, viendront avec les prochaines étapes du lab.</li>
</ul>
</div>
</section>
<footer class="band"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab night</code>, depuis la base locale du lab.</p></div></footer>
<div class="tips">
{% for pull in page.pulls %}
{% call kit.tip(pull.tip_id) %}<b>Pull {{ pull.attempt }}</b> · {{ pull.duration }} · {% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}{% if pull.lost_clock %}<br>Perdu à {{ pull.lost_clock }}{% endif %}{% for mark in pull.marks %}<br>{{ mark.clock }} {{ mark.player }} : {{ mark.ability or "capacité non nommée" }} ({{ kit.kind_label(mark.kind) }}){% else %}<br>Aucune mort comptée{% endfor %}{% endcall %}
{% for mark in pull.marks %}
{% call kit.tip(mark.tip_id) %}<b>{{ mark.player }}</b> · {{ kit.ordinal(mark.order) }} mort à {{ mark.clock }}<br>{{ mark.ability or "capacité non nommée" }} · {{ kit.kind_label(mark.kind) }}{% if mark.hit_share is not none %}<br>Coup fatal : {{ mark.hit_share }} % d'une vie{% endif %}{% if mark.window_share is not none %}<br>{{ page.window_seconds }} dernières secondes : {{ mark.window_share }} % d'une vie{% endif %}{% endcall %}
{% endfor %}
{% endfor %}
</div>
<script>
{% include "tips.js" %}
</script>
</body>
</html>
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_night_page.py tests/lab/test_kit.py -q` → all pass.

If `test_the_page_is_in_french` names a word, fix the template's sentence. Never shorten the word list. A pull row's tooltip and the table row share one `data-tip`: ids stay unique, and only the references repeat.

- [ ] **Step 5: Run the gate and commit**

```bash
git add src/wowperf/lab/pages/night.html.j2 src/wowperf/lab/pages/render.py tests/lab/test_night_page.py
git commit -m "Draw the night page in French, with the owner's rules as tests" -m "The page answers why the pulls were lost and what each player had at each death, up to each pull's loss, in the atelier's style. Its rules are tested rather than remembered: the core's self-contained page rules, French text, a badge on every figure, medians and ranges never means, and no name from another guild." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: `wowperf lab night`

**Files:**
- Modify: `src/wowperf/lab/night.py` (adds `write_night_page`)
- Modify: `src/wowperf/cli.py`
- Modify: `tests/lab/test_lab_cli.py`
- Modify: `tests/e2e/test_lab_e2e.py`
- Modify: `CLAUDE.md`

**Interfaces:**
- Produces:
  - `class NightPageFile(NamedTuple)`: `path: Path`, `left_out: tuple[int, ...]`;
  - `write_night_page(database: Path, report_code: str, boss: int | None, out: Path) -> NightPageFile`;
  - the command `wowperf lab night <report> [--boss ID] [--data-dir DIR] [--out DIR]`, with default `--out` `out/lab`.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_lab_cli.py`:
- Import `assert_self_contained` from `tests.lab.page_rules` and `load_into` from `wowperf.lab.store`.
- Rename `test_the_lab_offers_provision_and_load` to `test_the_lab_offers_provision_load_and_night`. Add this assertion to it: `assert re.search(r"^\W*night\s{2,}", offered, re.MULTILINE), offered`.
- Then add:

```python
def loaded_lab(tmp_path: Path, fight_ids: tuple[int, ...] = (22,)) -> None:
    """A lab database holding the fixture's pulls, loaded the way the commands load them."""
    store = provisioned(tmp_path / "raw", fight_ids=fight_ids)
    load_into(tmp_path / "lab.duckdb", store, "ours", CODE)


def test_night_writes_the_boss_page_without_touching_the_network(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert result.exit_code == 0, result.stderr
    page = out / f"{CODE}-3421.html"
    assert page.name in result.stdout
    html = page.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "The Twin Fangs" in html
    assert "Emberkin" in html
    assert lab_api.calls == []


def test_night_asks_for_a_boss_when_the_report_holds_several(tmp_path: Path) -> None:
    loaded_lab(tmp_path, (22, 30))

    result = runner.invoke(app, ["lab", "night", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    refusal = plain(result.stderr)
    assert "--boss" in refusal
    assert "3421 The Twin Fangs (1 pull)" in refusal
    assert "3492 Ula'tek (1 pull)" in refusal


def test_night_refuses_a_boss_the_report_does_not_hold(tmp_path: Path) -> None:
    loaded_lab(tmp_path)

    result = runner.invoke(
        app, ["lab", "night", CODE, "--boss", "9999", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "no boss 9999" in plain(result.stderr)


def test_night_without_a_database_says_how_to_make_one(tmp_path: Path) -> None:
    result = runner.invoke(app, ["lab", "night", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "wowperf lab provision" in plain(result.stderr)
    assert not (tmp_path / "lab.duckdb").exists()


def test_night_refuses_a_database_of_an_older_schema(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DROP TABLE lab_schema")
    con.close()

    result = runner.invoke(app, ["lab", "night", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "schema version 1" in plain(result.stderr)
```

In `tests/e2e/test_lab_e2e.py`:
- Replace the second ABOUTME line with `# ABOUTME: Spends about sixty points cold, as measured; the page is drawn offline. Marked e2e.`
- Import `assert_self_contained` from `tests.lab.page_rules` and `write_night_page` from `wowperf.lab.night`.
- Rename the test to `test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline`.
- Inside its `try` block, after `aura_players = …`, add:

```python
        judged = con.execute("SELECT count(*) FROM death_kinds").fetchall()
        roster_deaths = con.execute(
            "SELECT count(*) FROM deaths d JOIN players p ON p.report_code = d.report_code "
            "AND p.fight_id = d.fight_id AND p.actor_id = d.target_id"
        ).fetchall()
        losses = con.execute("SELECT count(*) FROM death_kinds WHERE is_loss").fetchall()
        findings = con.execute("SELECT count(*) FROM findings").fetchall()
```

- After the `finally` block, add `page = write_night_page(tmp_path / "lab.duckdb", REPORT, None, tmp_path / "out")`.
- At the end of the test, add:

```python
    # Every roster death the log lists is judged, and the canonical wipe, with its
    # twenty-odd deaths, is lost at exactly one of them.
    assert judged == roster_deaths
    assert losses == [(1,)]
    assert findings[0][0] > 0
    html = page.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "Pourquoi on wipe" in html
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/lab/test_lab_cli.py -q`
Expected: the `--help` test and the five `night` tests fail. Typer reports `No such command 'night'`.

- [ ] **Step 3: Write `write_night_page`**

In `src/wowperf/lab/night.py`:
- add `from pathlib import Path` and `import duckdb`;
- import `build_night_page` from `wowperf.lab.night_model`, `render_night_page` from `wowperf.lab.pages.render`, and `StoreError` and `connect` from `wowperf.lab.store`;
- append:

```python
class NightPageFile(NamedTuple):
    path: Path
    left_out: tuple[int, ...]


def write_night_page(
    database: Path, report_code: str, boss: int | None, out: Path
) -> NightPageFile:
    """Read one boss's night from the database and write its page as `<code>-<encounter>.html`.

    Offline. A missing database is refused rather than created: `connect` would
    make an empty one, and the page would then report a report never loaded.
    """
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch the report with "
            f"`wowperf lab provision {report_code}` first"
        )
    try:
        con = connect(database)
    except duckdb.Error as error:
        raise StoreError(f"The lab database at {database} could not be opened: {error}") from error
    try:
        chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
        rows = read_night(con, report_code, chosen)
    except duckdb.Error as error:
        raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
    finally:
        con.close()
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{report_code}-{chosen.encounter_id}.html"
    path.write_text(render_night_page(build_night_page(rows)), encoding="utf-8")
    return NightPageFile(path, rows.left_out)
```

- [ ] **Step 4: Register the command**

In `src/wowperf/cli.py`:
- add `from wowperf.lab.night import write_night_page` to the lab imports;
- after `LAB_DATABASE = "lab.duckdb"`, add `DEFAULT_LAB_OUT = Path("out") / "lab"`;
- after `lab_load`, add:

```python
@lab_app.command("night")
def lab_night(
    report: str = typer.Argument(..., help="Report URL or code"),
    boss: int | None = typer.Option(
        None, "--boss", help="Encounter id of the boss to draw; required when the report holds "
        "several"
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
    out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
) -> None:
    """Write one boss's night page, in French, from the lab's database. Offline: spends nothing."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        code, _ = parse_report_url(report)
        written = write_night_page(data_dir / LAB_DATABASE, code, boss, out)
    except (ValueError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    if written.left_out:
        fights = ", ".join(str(fight_id) for fight_id in written.left_out)
        typer.secho(
            f"fights {fights} left out: at another difficulty than the boss's first pull",
            err=True, fg="yellow",
        )
    typer.echo(f"page written to {written.path}")
```

- [ ] **Step 5: Document the command**

In `CLAUDE.md`, add this row to the commands table, directly after the `lab load` row:

```markdown
| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by kind, what killed, and each player's defensives at each death; writes `<code>-<encounter>.html` under `--out` (default `out/lab/`); offline, spends nothing |
```

In the paragraph under the table, replace the sentence that begins `The raid lab's two commands, \`lab provision\` and` and ends `reads only the lab's` / `raw store and spends nothing.` with:

```markdown
The raid lab's three commands, `lab provision`, `lab load` and `lab night`, also take a report
URL or a bare report code, and file the report as one of ours: `lab provision` prints its spend
broken down by operation, `lab load` reads only the lab's raw store, and `lab night` only its
database; neither of the two spends anything.
```

- [ ] **Step 6: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q` → all pass. Run `uv run pytest tests/test_skills.py -q` too: it checks the flags the skills name, and it must stay green.

- [ ] **Step 7: Run the end-to-end test once**

It spends about sixty points cold. Run it once, in the background:

`uv run pytest -m e2e tests/e2e/test_lab_e2e.py -q`

Expected: pass. If `losses` is not `[(1,)]`, or `judged` differs from `roster_deaths`, stop and report the actual values. Do not loosen the assertion.

- [ ] **Step 8: Run the gate and commit**

```bash
git add src/wowperf/lab/night.py src/wowperf/cli.py tests/lab/test_lab_cli.py tests/e2e/test_lab_e2e.py CLAUDE.md
git commit -m "Add wowperf lab night: one boss's night page, offline" -m "The command reads the lab's database and writes the French night page for one boss, which replaces the hand-made pages for why pulls were lost and what each player had left. It refuses rather than guesses: no database, no such boss, several bosses unnamed, or a database of an older schema each say what to do." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 10: Live runs, and the design amended

The controller session runs this task with the owner. It is not dispatched to a subagent: it needs the owner's answers and his hands.

**What "done" means** (CLAUDE.md, "A new judgement is not done until a live run has exercised it"):
- Each state the new judgements can reach has been counted on real nights.
- A state that never occurs has been explained or reported as a defect.

The states are the five death kinds, and the seven defensive states at counted deaths.

- [ ] **Step 1: The 17 December night, under the new schema**

1. Run `uv run wowperf lab load jMB8vZQWh7N6PyD1`. Expected: exit 1, with the schema-version message. This is the guard's first live run; record its output.
2. Ask the owner to delete the old database himself. `rm` is denied in this session, and it is not done another way. The command to give him, in PowerShell from the repository root: `Remove-Item lab-data\lab.duckdb`.
3. Run `uv run wowperf lab load jMB8vZQWh7N6PyD1`. It is offline and spends nothing.
4. Run `uv run wowperf lab night jMB8vZQWh7N6PyD1`. It lists the bosses. Then run it again with `--boss` set to the boss the night holds.

- [ ] **Step 2: Count every state, from SQL**

Run these two queries with a scratch script under the session scratchpad. Report their output verbatim; the counts are SQL's, not computed by hand:

```sql
SELECT kind, count(*) FILTER (WHERE before_loss) AS counted, count(*) AS every_death
FROM death_kinds GROUP BY kind ORDER BY kind;

SELECT x.grp, x.state, count(*) AS rows
FROM death_defensives x
JOIN death_kinds d ON d.report_code = x.report_code AND d.fight_id = x.fight_id
 AND d.actor_id = x.actor_id AND d.ts = x.ts
WHERE d.before_loss GROUP BY x.grp, x.state ORDER BY x.grp, x.state;
```

Compare the death kinds with the table under "Decisions", item 1 (87 / 12 / 9 / 0 up to the loss). Explain any difference by deviation 2. If it cannot be explained, stop and report it.

A defensive state at zero among `held`, `faded`, `ready`, `cooldown` or `pressed` is a defect to investigate before going on. `unjudged` and `unseen` at zero are possible, but say so.

- [ ] **Step 3: The Coiled Altar night, for "scripted"**

1. Ask the owner for the report code, if he has not given it yet.
2. Read the hour's remaining budget from the last command's quota line. A cold night was estimated at about 1500 points. `lab provision` keeps its 20 % reserve and pauses for the reset rather than overspending.
3. Run `uv run wowperf lab provision <code>` in the background. Its spend breakdown is a new measurement: record it, dated, in `.claude/skills/wcl-api/SKILL.md`, next to the slice 1 lab provisioning reading.
4. Run `lab night` for the Coiled Altar boss, then the two queries of Step 2.
5. **If `scripted` is still zero**, stop. Report to the owner with the night's deaths that came closest: the five highest `killing_hit / max_hit_points` among the counted deaths, from SQL. The line, or the kind, is his call; it is not changed silently.

- [ ] **Step 4: Look at the page**

1. Serve the output directory with Python's `http.server`, started in the background. The browser pane renders `file://` pages as inert snapshots.
2. Open the page in a new tab. Check four things:
   - a pull row shows its tooltip under the pointer;
   - Tab reaches a death mark and shows its tooltip at the foot of the window;
   - Escape hides it;
   - the narrow layout stacks the tables.
3. Take one screenshot in each colour scheme.
4. Run the dataviz skill's palette validator on the four kind colours, light and dark:
   - light: `#ee7fac,#f47230,#257de0,#00b894`, against `#ffffff`;
   - dark: `#e24d8b,#e76624,#338ced,#00a888`, against `#121417`.

   A FAIL is fixed in `theme.css` before the slice is called done. Its test runs again after the fix.
5. Stop the server you started, by its own task id.

- [ ] **Step 5: Amend the design**

In `docs/plans/2026-12-19-raid-lab-design.md`:
- **§14, the death-kind item:** replace it with an amendment note. The lines stand, with the reasons and the 2026-12-20 measurements under "Decisions" item 1 of this plan. Add both live distributions from Steps 2 and 3, dated.
- **§9.2:** add an amendment note giving the 17 December counts re-read with the cut, and Coiled Altar's.
- **§11, row 2:** add an amendment note pointing at this plan's "Decisions and deviations".

Commit:

```bash
git add docs/plans/2026-12-19-raid-lab-design.md .claude/skills/wcl-api/SKILL.md
git commit -m "Record slice 2's live runs and settle the death-kind lines" -m "Two real nights exercised every death kind and every defensive state the lab now judges, and the distributions are recorded in the design with the reasons the lines stand. The Coiled Altar night's provisioning cost is a new dated measurement." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## After the plan

- **Proposed follow-up:** have the core's four HTML invariant tests call `tests/lab/page_rules.py`, or a helper moved next to them, instead of restating the checks inline. This changes the core's tests only.
- **Slice 3** (design §11): night over night, damage by target and phase, add lifetimes.
