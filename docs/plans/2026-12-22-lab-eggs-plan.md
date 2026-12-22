# Raid lab part 5a: Ula'tek's eggs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Read each egg our raid carries in Ula'tek's first Stage One from a filtered debuff stream, judge where it was picked up, what became of it and why, and show it on the lab's night and boss pages in French.

**Architecture:** One hand-maintained data file (`data/lab/eggs.toml`) names the boss's abilities, windows, room and plan. `fetch_pull` asks for one more stream on our pulls at a boss with an entry, filtered on the server; the loader stores it raw (`debuffs`) and judges each egg at load (`eggs`, schema 8) in a pure module (`lab/eggs.py`). A pure page module (`lab/egg_model.py`) reads the stored eggs through two views and builds the night and boss sections; the templates loop.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, pytest, ruff, mypy strict.

**Spec:** `docs/plans/2026-12-22-lab-eggs-design.md`

## Conflicts found

Each is a place where the design and the code, or two parts of the design, disagree. The plan
picks one side and says why; none is settled silently.

1. **`debuffs.type` (design §4.2) vs the store's convention.** Every event table names the
   event's type `event_type` (`store.py`, `casts`, `deaths`, …), and `type` is a word the SQL of
   every view would have to quote. The plan names the column `event_type`, and the table carries
   `seq` and `ts` from `EVENT_KEY` like every other event table.
2. **"The table by pull has 11 columns" (§7.1, §7.3) vs five outcomes.** The design lists eleven
   columns (pull, série, portés, livrés, five causes, au sol, hors quart) but five outcomes.
   Eleven columns hold only if an egg lost with its carrier counts among the losses under its
   cause. The plan does that and heads the five « Perdus, par cause »; the map tells the two
   apart (a hollow mark for « porteur mort »). An egg still in hand at the loss follows §6.1: it
   is a carry and a pickup. It keeps its mark on its map, in a tone of its own (Conflict 9), its
   place in the habit, in the carriers' table and their pickups, in the plan
   comparison, in « portés » and in the boss page's carries a pull. Only the outcome columns leave
   it out, « livrés » and « perdus »; the boss page's share delivered is read over the carries
   whose outcome was read. The line under its map says how many eggs were in hand at the loss
   (« en main à la perte »), beside the ground eggs and the unplaced pickups the design names
   there.
3. **"It reuses the kit's `tip` and `mark` macros, with a vertical coordinate added" (§7.1).**
   `mark` draws a death on a timeline: class `dt k-<kind>`, a fixed `top`, one axis. An egg needs
   two axes, a shape, a hollow and a ring. The plan keeps `tip`, leaves `mark` unchanged, and
   adds a sibling macro `egg_mark` placed with `left` and `bottom`, as the points of the kit's
   `multiples` macro already are.
4. **The quarters' names.** The design's refusals (§5) check four distinct names 90° apart. The
   map turns the room by the names (`haut` up, `droite` right), so the loader also requires the
   names to be exactly `haut`, `droite`, `bas`, `gauche`, with `bas` opposite `haut`. Left and
   right may swap (calibration may mirror the room).
5. **"`cause` and `cause_read`, nulls elsewhere" vs `also_quarters`.** The plan stores
   `also_quarters` as `VARCHAR[]`, an empty list when there is no neighbouring quarter or no
   pickup, never NULL: the page reads "on the line" as a non-empty list.
6. **Plan order (§10) has nine steps; this plan has eleven tasks.** Step 4 (`eggs.py`) is two
   tasks (4 and 5): one module of about 400 lines and 109 tests is too much for one review gate,
   and its two halves can be rejected apart. Step 9 is two tasks (10 and 11): the end-to-end
   test and the live run spend separately, and each waits for its own yes from the owner.
7. **A broken `eggs.toml` and the draw of other guilds' kills.** The design says the loader
   refuses an incomplete entry; it does not say who is stopped. `lab provision`, `lab load`,
   `lab night` and `lab boss` refuse it before reading or writing anything. `lab references` asks
   for no debuff on another guild's kill, but it loads each kill it fetches, and the load reads
   the whole catalogue, the eggs included: a broken file would be refused there, after the draw
   had read the board and spent its points on the kills. So `draw_references` reads the
   catalogue (`load_catalogue()`) before it reads the board, and a broken file refuses the draw
   before any request (Task 1).
8. **The reference kills after the schema 8 rebuild.** The design has the owner move the old
   database aside; `lab load` rebuilds only our reports, so the 63 Ula'tek kills of other guilds
   come back only through `lab references`, which reads the kill board again and spends. Task 11
   asks the owner before running it.
9. **"The colour is the outcome: six hues, delivered in a neutral one, then one per cause"
   (§7.1) vs the palette validator.** On a map any two marks can sit side by side, so the
   `dataviz` script's every-pair check applies (`--pairs all`), and it fails the cause hues: in
   light, violet against blue falls below the normal-vision floor (ΔE 12.4, a hard fail no second
   encoding excuses) and magenta against aqua below the colour-blind floor (ΔE 4.4, deutan). The
   script's rule for such a chart is to cut series. So, by the coordinator's ruling, a mark's
   colour is its egg's fate, in three tones: « livré » the neutral secondary ink, « perdu » orange
   for an egg hatched or lost with its carrier whatever the cause, « en main à la perte » blue.
   The hollow, the ring and the series' shapes stay. The cause leaves the mark's colour only: it
   stays in the table's « Perdus, par cause » columns, the carriers' table, each mark's tooltip
   and its label.

## Global Constraints

- Every new code file starts with two `# ABOUTME: ` lines; the new TOML file too, as `wipe_calls.toml` does.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player, guild or server name anywhere.
- No mocks except `httpx.MockTransport` (the lab fixture's `LabApi`).
- The lab's pages are in French; code, comments, commit messages and developer-facing errors are in English.
- `src/wowperf/domain/` gains nothing; DuckDB stays under `src/wowperf/lab/`.
- A figure comes from tested code and carries a badge: pickups and the vipers' line **mesuré**; delivered, hatches, causes, the quarter and the habitual quarter **dérivé** (design §6.9). On the boss page, the carries a pull are **mesuré**, the rest **dérivé**.
- Times in the data file are seconds; the model holds milliseconds. Times in `eggs` are ms from the pull's start, as `reach_ms` is.
- The `debuffs` stream is asked for only on a pull of ours at a boss with an entry in `eggs.toml`; never for another guild's kill.
- `SCHEMA_VERSION` moves from 7 to 8. A version 7 database is refused, not migrated.
- The page's script is unchanged: it shows, hides and positions pre-rendered tooltips; every tooltip starts hidden.
- Each live spend waits for the owner's yes: the re-provision of the two nights (Task 11), the end-to-end test (Task 10).
- Before any `uv` command: `export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8`.
- Commit with `/mingw64/bin/git add <paths>` by name and `/mingw64/bin/git commit -F <message file>`, the message written first to `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\`, plain ASCII, an imperative subject with no prefix, a body saying why, ending with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never `--no-verify`.
- Write a commit message file with the Write tool, not a heredoc: heredocs here have mangled backslashes.

## File map

| File | Task | Role |
| --- | --- | --- |
| `src/wowperf/lab/boss_data.py` | 1 | Create: reads a `[[boss]]` data file, names an entry, checks a date; shared by the two loaders |
| `src/wowperf/lab/wipe_calls.py` | 1 | Modify: reads its file through `boss_data.py` |
| `data/lab/eggs.toml` | 1 | Create: Ula'tek's entry |
| `src/wowperf/lab/egg_rules.py` | 1, 7 | Create: `EggRule`, `EggRules`, `load_egg_rules`, `egg_filter`; Task 7 adds `NO_EGGS` |
| `src/wowperf/lab/judge.py` | 1, 5 | Modify: `Catalogue.eggs`; Task 5 adds `egg_rows` |
| `src/wowperf/lab/references.py` | 1 | Modify: a draw reads the catalogue before the board |
| `src/wowperf/adapters/wcl/queries.py` | 2 | Modify: `PLAYER_DEBUFFS_QUERY` |
| `src/wowperf/lab/provision.py` | 2 | Modify: `PullProfile.debuffs`, `debuff_request`, `fetch_pull(..., eggs=)` |
| `src/wowperf/lab/store.py` | 2, 3 | Modify: passes the rules; Task 3 adds `debuffs`, `eggs`, version 8 |
| `.claude/skills/wcl-api/SKILL.md` | 2, 10, 11 | Modify: the dated record of §4.1; then what the live runs measured |
| `src/wowperf/lab/eggs.py` | 4, 5 | Create: the judgement |
| `src/wowperf/lab/views.py` | 6 | Modify: `egg_detail`, `stage_one_arrivals` |
| `src/wowperf/lab/egg_model.py` | 6, 7, 8 | Create: facts and habits; the night section; the boss section |
| `src/wowperf/lab/night.py` | 6, 7 | Modify: `read_eggs`; the night reads and writes its eggs |
| `src/wowperf/lab/night_model.py` | 7 | Modify: `NightRows.eggs`, `NightPage.eggs` |
| `src/wowperf/lab/pages/kit.html.j2`, `theme.css`, `night.html.j2` | 7 | Modify: macros, styles, section |
| `src/wowperf/lab/boss.py`, `boss_model.py`, `pages/boss.html.j2` | 8 | Modify: the boss section |
| `tests/lab/…` | every task | the tests named in each task |
| `tests/e2e/test_lab_e2e.py` | 2, 10 | Modify: the replay passes the rules; then the eggs of the canonical wipe |
| `CLAUDE.md`, `docs/plans/2026-12-22-lab-eggs-design.md` | 11 | Modify: the command rows; the outcome section |

---

### Task 1: The data file and its loader

**Files:**
- Create: `src/wowperf/lab/boss_data.py`
- Modify: `src/wowperf/lab/wipe_calls.py` (the reading of the file and the two private helpers)
- Create: `data/lab/eggs.toml`
- Create: `src/wowperf/lab/egg_rules.py`
- Modify: `src/wowperf/lab/judge.py` (`Catalogue`, `load_catalogue`)
- Modify: `src/wowperf/lab/references.py` (`draw_references` reads the catalogue first)
- Test: `tests/lab/test_egg_rules.py` (create), `tests/lab/test_lab_cli.py`, `tests/lab/test_references.py`; `tests/lab/test_wipe_calls.py` stays unchanged and must stay green

**Interfaces:**
- Consumes: `wowperf.adapters.config.toml.DATA_DIR`, `wowperf.domain.base.Frozen`.
- Produces:
  - `boss_data.boss_entries(path: Path, refusal: type[ValueError]) -> list[dict[str, Any]]`, `boss_data.entry_place(path: Path, number: int, entry: dict[str, Any]) -> str`, `boss_data.is_date(text: str) -> bool`.
  - `egg_rules.EGGS_PATH: Path`; `Quarter(name: str, toward_deg: float, planned: int)`; `EggRule` with fields `encounter_id, shell, hatch, contact, wave, venom, viper: int`, `hatch_group_ms, hatch_min_players, hatch_match_ms, death_near_ms, dead_carrier_ms, cause_before_ms, cause_after_ms, hit_before_ms, hit_after_ms, pickup_within_ms, series_gap_ms: int`, `centre_x, centre_y, band_yards: float`, `calibrated: str`, `quarters: tuple[Quarter, ...]`, `plan_difficulty: int`, property `causes -> tuple[int, int, int]` (contact, wave, venom) and method `quarter(name: str) -> Quarter`.
  - `EggRules(rules: tuple[EggRule, ...] = ())` with `rule_for(encounter_id: int) -> EggRule | None`; `EggRulesError(ValueError)`; `load_egg_rules(path: Path | None = None) -> EggRules`, which reads `EGGS_PATH` as it stands at the call when no path is given, so that a test points the module's `EGGS_PATH` at a broken file and runs the real load; `egg_filter(rule: EggRule) -> str`.
  - `judge.Catalogue.eggs: EggRules`, filled by `load_catalogue()`.
  - `references.draw_references` calls `load_catalogue()` before it reads the board.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_egg_rules.py`:

```python
# ABOUTME: The lab's boss knowledge of the eggs: the shipped file, its entries and refusals.
# ABOUTME: Each refusal names the file and the entry, so that the owner finds what to fix.

from pathlib import Path

import pytest

from wowperf.lab.egg_rules import (
    EGGS_PATH,
    EggRules,
    EggRulesError,
    Quarter,
    egg_filter,
    load_egg_rules,
)
from wowperf.lab.judge import load_catalogue

TOP = """[[boss]]
encounter_id = 3492
verified = "2026-12-22"
shell = 1307612
hatch = 1301268
contact = 1307635
wave = 1292403
venom = 1297338
viper = 261915
hatch_group_seconds = 0.03
hatch_min_players = 2
hatch_match_seconds = 0.12
death_near_seconds = 0.3
dead_carrier_seconds = 1.6
cause_before_seconds = 0.6
cause_after_seconds = 0.06
hit_before_seconds = 0.35
hit_after_seconds = 0.25
pickup_within_seconds = 1.5
series_gap_seconds = 35
"""

ROOM = """
[boss.room]
centre = [-0.1, 1552.9]
band_yards = 3
calibrated = "by the percentiles"
"""

QUARTERS = (("haut", "90"), ("droite", "0"), ("bas", "270"), ("gauche", "180"))

CARRIERS = """
[boss.plan.carriers]
haut = 2
droite = 1
bas = 4
gauche = 1
"""

PLAN = """
[boss.plan]
difficulty = 5
""" + CARRIERS


def quarters_text(quarters: tuple[tuple[str, str], ...]) -> str:
    return "".join(
        f'\n[[boss.room.quarters]]\nname = "{name}"\ntoward_deg = {toward}\n'
        for name, toward in quarters
    )


def entry(
    top: str = TOP,
    room: str = ROOM,
    quarters: tuple[tuple[str, str], ...] = QUARTERS,
    plan: str = PLAN,
) -> str:
    """One [[boss]] entry as TOML source, valid unless a part is given otherwise."""
    return top + room + quarters_text(quarters) + plan


def edited(text: str, old: str, new: str) -> str:
    """`text` with `old`, which it must hold, replaced by `new`."""
    assert old in text, old
    return text.replace(old, new)


def written(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "eggs.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_the_shipped_file_reads_ula_tek_s_eggs_in_milliseconds_and_yards() -> None:
    rule = load_egg_rules().rule_for(3492)

    assert rule is not None
    assert (rule.shell, rule.hatch, rule.causes, rule.viper) == (
        1307612, 1301268, (1307635, 1292403, 1297338), 261915
    )
    assert (
        rule.hatch_group_ms, rule.hatch_min_players, rule.hatch_match_ms, rule.death_near_ms,
        rule.dead_carrier_ms, rule.cause_before_ms, rule.cause_after_ms, rule.hit_before_ms,
        rule.hit_after_ms, rule.pickup_within_ms, rule.series_gap_ms,
    ) == (30, 2, 120, 300, 1_600, 600, 60, 350, 250, 1_500, 35_000)
    assert (rule.centre_x, rule.centre_y, rule.band_yards) == (-0.1, 1552.9, 3.0)
    assert rule.quarters == (
        Quarter(name="haut", toward_deg=90, planned=2),
        Quarter(name="droite", toward_deg=0, planned=1),
        Quarter(name="bas", toward_deg=270, planned=4),
        Quarter(name="gauche", toward_deg=180, planned=1),
    )
    assert rule.plan_difficulty == 5
    assert "replay screenshot" in rule.calibrated


def test_the_shipped_file_names_no_other_boss() -> None:
    assert load_egg_rules().rule_for(3429) is None
    assert EGGS_PATH.name == "eggs.toml"


def test_the_filter_names_the_shell_the_hatch_and_the_three_causes_in_order() -> None:
    rule = load_egg_rules().rule_for(3492)

    assert rule is not None
    assert egg_filter(rule) == "ability.id in (1307612, 1301268, 1307635, 1292403, 1297338)"


def test_the_filter_reads_the_ids_of_the_entry_it_is_given(tmp_path: Path) -> None:
    text = edited(entry(), "shell = 1307612", "shell = 11")
    rule = load_egg_rules(written(tmp_path, text)).rule_for(3492)

    assert rule is not None
    assert egg_filter(rule) == "ability.id in (11, 1301268, 1307635, 1292403, 1297338)"


def test_a_window_may_be_a_decimal_and_reads_in_milliseconds(tmp_path: Path) -> None:
    text = edited(entry(), "series_gap_seconds = 35", "series_gap_seconds = 20.5")
    rule = load_egg_rules(written(tmp_path, text)).rule_for(3492)

    assert rule is not None
    assert rule.series_gap_ms == 20_500


def test_the_quarters_may_turn_and_left_and_right_may_swap(tmp_path: Path) -> None:
    """Calibration may turn the room, and may find the plan's droite on the log's -x side."""
    turned = (("haut", "100"), ("droite", "190"), ("bas", "280"), ("gauche", "10"))
    rule = load_egg_rules(written(tmp_path, entry(quarters=turned))).rule_for(3492)

    assert rule is not None
    assert [(quarter.name, quarter.toward_deg) for quarter in rule.quarters] == [
        ("haut", 100), ("droite", 190), ("bas", 280), ("gauche", 10)
    ]


def test_a_file_with_no_entry_holds_no_rule(tmp_path: Path) -> None:
    assert load_egg_rules(written(tmp_path, "# no boss yet\n")) == EggRules(rules=())


def test_a_missing_file_is_named(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="No data file at"):
        load_egg_rules(tmp_path / "absent.toml")


def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
    assert issubclass(EggRulesError, ValueError)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        (edited(entry(), "encounter_id = 3492\n", ""), "entry 1 has no encounter_id"),
        (edited(entry(), "shell = 1307612\n", ""), "has no shell"),
        (edited(entry(), "viper = 261915\n", ""), "has no viper"),
        (edited(entry(), "hatch_min_players = 2\n", ""), "has no hatch_min_players"),
        (edited(entry(), "series_gap_seconds = 35\n", ""), "has no series_gap_seconds"),
        (edited(entry(), 'verified = "2026-12-22"\n', ""), "has no verified"),
        (TOP + PLAN, "has no room"),
        (entry(plan=""), "has no plan"),
        (edited(entry(), "centre = [-0.1, 1552.9]\n", ""), "has no room.centre"),
        (edited(entry(), "band_yards = 3\n", ""), "has no room.band_yards"),
        (edited(entry(), 'calibrated = "by the percentiles"\n', ""), "has no room.calibrated"),
        (TOP + ROOM + PLAN, "has no room.quarters"),
        (edited(entry(), "difficulty = 5\n", ""), "has no plan.difficulty"),
        (edited(entry(), CARRIERS, ""), "has no plan.carriers"),
        (edited(entry(), "encounter_id = 3492", 'encounter_id = "3492"'),
         "encounter_id must be a whole number"),
        (edited(entry(), 'verified = "2026-12-22"', 'verified = "yesterday"'),
         'verified must be a date written "YYYY-MM-DD"'),
        (edited(entry(), "shell = 1307612", "shell = 0"),
         "shell must be a positive whole number, not 0"),
        (edited(entry(), "hatch = 1301268", 'hatch = "1301268"'),
         "hatch must be a positive whole number, not '1301268'"),
        (edited(entry(), "venom = 1297338", "venom = true"),
         "venom must be a positive whole number, not True"),
        (edited(entry(), "series_gap_seconds = 35", "series_gap_seconds = 0"),
         "series_gap_seconds must be a positive number of seconds, not 0"),
        (edited(entry(), "hatch_match_seconds = 0.12", "hatch_match_seconds = -0.12"),
         "hatch_match_seconds must be a positive number of seconds, not -0.12"),
        (edited(entry(), "cause_after_seconds = 0.06", 'cause_after_seconds = "0.06"'),
         "cause_after_seconds must be a positive number of seconds, not '0.06'"),
        (edited(entry(), "hit_after_seconds = 0.25", "hit_after_seconds = true"),
         "hit_after_seconds must be a positive number of seconds, not True"),
        (edited(entry(), "death_near_seconds = 0.3", "death_near_seconds = inf"),
         "death_near_seconds must be a positive number of seconds, not inf"),
        (edited(entry(), "hatch_group_seconds = 0.03", "hatch_group_seconds = 0.0004"),
         "hatch_group_seconds must be a positive number of seconds, not 0.0004"),
        (edited(entry(), "hatch_min_players = 2", "hatch_min_players = 0"),
         "hatch_min_players must be a whole number of players, one or more, not 0"),
        (edited(entry(), "centre = [-0.1, 1552.9]", "centre = [-0.1]"),
         "room.centre must be two numbers of yards, x and y, not [-0.1]"),
        (edited(entry(), "centre = [-0.1, 1552.9]", 'centre = ["west", 1552.9]'),
         "room.centre must be two numbers of yards"),
        (edited(entry(), "band_yards = 3", "band_yards = 0"),
         "room.band_yards must be a positive number of yards, not 0"),
        (edited(entry(), 'calibrated = "by the percentiles"', 'calibrated = " "'),
         "room.calibrated must say how the room was calibrated"),
        (TOP + "room = 3\n" + PLAN, "room must be a table, not 3"),
        (edited(entry(), "difficulty = 5", 'difficulty = "mythic"'),
         "plan.difficulty must be a whole number, not 'mythic'"),
        (entry(quarters=QUARTERS[:3]),
         "room.quarters must be four tables, each with a name and a toward_deg"),
        (edited(entry(), "toward_deg = 270\n", ""),
         "room.quarters must be four tables, each with a name and a toward_deg"),
        (entry(quarters=(("haut", "90"), ("droite", "0"), ("milieu", "270"), ("gauche", "180"))),
         "room.quarters must be named haut, droite, bas and gauche, each once, "
         "not haut, droite, milieu, gauche"),
        (entry(quarters=(("haut", "90"), ("haut", "0"), ("bas", "270"), ("gauche", "180"))),
         "must be named haut, droite, bas and gauche, each once"),
        (entry(quarters=(("haut", "90"), ("droite", "10"), ("bas", "270"), ("gauche", "180"))),
         "room.quarters must face four directions 90 degrees apart, "
         "not haut 90, droite 10, bas 270, gauche 180"),
        (entry(quarters=(("haut", "90"), ("droite", "270"), ("bas", "0"), ("gauche", "180"))),
         "room.quarters must put bas opposite haut"),
        (edited(entry(), "gauche = 1\n", "gauche = 1\nmilieu = 2\n"),
         "plan.carriers names milieu, which room.quarters does not"),
        (edited(entry(), "gauche = 1\n", ""), "has no plan.carriers.gauche"),
        (edited(entry(), "bas = 4", "bas = -1"),
         "plan.carriers.bas must be a whole number of carriers, zero or more, not -1"),
        (edited(entry(), "bas = 4", 'bas = "four"'),
         "plan.carriers.bas must be a whole number of carriers, zero or more, not 'four'"),
        (edited(entry(), CARRIERS, "carriers = 8\n"), "plan.carriers must be a table, not 8"),
        (entry() + entry(), "entry 2 (encounter 3492) repeats encounter 3492"),
        ("boss = 3\n", "`boss` must be a list of [[boss]] tables"),
        ("[[boss]\n", "is not valid TOML"),
    ],
)
def test_what_the_lab_cannot_apply_is_refused_naming_the_file(
    tmp_path: Path, text: str, said: str
) -> None:
    path = written(tmp_path, text)

    with pytest.raises(EggRulesError) as refused:
        load_egg_rules(path)

    assert str(path) in str(refused.value)
    assert said in str(refused.value)


def test_a_refusal_names_the_entry_and_its_boss(tmp_path: Path) -> None:
    second = edited(
        edited(entry(), "encounter_id = 3492", "encounter_id = 3429"),
        "band_yards = 3",
        "band_yards = 0",
    )

    with pytest.raises(EggRulesError, match=r"entry 2 \(encounter 3429\): room.band_yards"):
        load_egg_rules(written(tmp_path, entry() + second))


def test_the_catalogue_carries_the_shipped_egg_rules() -> None:
    assert load_catalogue().eggs == load_egg_rules()
```

In `tests/lab/test_lab_cli.py`, append:

```python


BROKEN_EGGS = '[[boss]]\nencounter_id = 3492\nverified = "2026-12-22"\n'
"""An egg entry the lab cannot apply: it names none of the ids, windows, room or plan."""


def test_load_refuses_an_egg_entry_it_cannot_apply_and_names_the_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Refused before anything is written: a night read under a broken entry would hold eggs
    judged by the wrong rule."""
    provisioned(tmp_path / "raw")
    broken = tmp_path / "eggs.toml"
    broken.write_text(BROKEN_EGGS, encoding="utf-8")
    monkeypatch.setattr("wowperf.lab.egg_rules.EGGS_PATH", broken)

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    refusal = plain(result.stderr)
    assert str(broken) in refusal
    assert "has no shell" in refusal
    assert fights_in(tmp_path / "lab.duckdb") == []
```

In `tests/lab/test_references.py`, add `from wowperf.lab.egg_rules import EggRulesError` after
`from wowperf.lab.comparable import OurPoint`, and add before
`test_a_second_draw_finds_its_kills_already_there_and_asks_only_the_board`:

```python
def test_an_egg_entry_the_lab_cannot_apply_refuses_the_draw_before_any_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every kill a draw fetches is loaded under the lab's data files: a file the lab cannot
    apply is refused before the board is read, not after the draw has spent (design
    `2026-12-22-lab-eggs-design.md` section 5)."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    broken = tmp_path / "eggs.toml"
    broken.write_text('[[boss]]\nencounter_id = 3492\nverified = "2026-12-22"\n', encoding="utf-8")
    monkeypatch.setattr("wowperf.lab.egg_rules.EGGS_PATH", broken)
    api = LabApi()

    with pytest.raises(EggRulesError, match="has no shell"):
        draw(api, store, database, point, ours)

    assert api.calls == []
    assert not (tmp_path / "raw" / "others").exists()
```

Both tests point the loader's `EGGS_PATH` at a broken file and run the real load: neither
replaces the loader. `LabApi` records every GraphQL request it answers, so `api.calls == []`
says that the draw asked nothing.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_egg_rules.py tests/lab/test_references.py -q`
Expected: collection errors, `ModuleNotFoundError: No module named 'wowperf.lab.egg_rules'`. Once the loader exists (Step 5), `uv run pytest tests/lab/test_lab_cli.py tests/lab/test_references.py -q -k egg_entry` fails twice until Step 6, since the catalogue does not read the file yet: `lab load` succeeds (`assert 0 == 1` on the exit code) and the draw raises nothing (`Failed: DID NOT RAISE EggRulesError`).

- [ ] **Step 3: Extract the shared reader from `wipe_calls.py`**

Create `src/wowperf/lab/boss_data.py`:

```python
# ABOUTME: Reads one of the raid lab's boss data files: its [[boss]] entries, and how to name one.
# ABOUTME: Shared by wipe_calls.py and egg_rules.py, which each judge their own entries.

import tomllib
from datetime import date
from pathlib import Path
from typing import Any


def boss_entries(path: Path, refusal: type[ValueError]) -> list[dict[str, Any]]:
    """Every [[boss]] table of the file at `path`, in file order. A file that is missing is a
    `FileNotFoundError`; one that is not TOML, or whose `boss` is not a list of tables, is
    refused with `refusal`, naming the file."""
    if not path.is_file():
        raise FileNotFoundError(f"No data file at {path}")
    try:
        with path.open("rb") as handle:
            document = tomllib.load(handle)
    except tomllib.TOMLDecodeError as error:
        raise refusal(f"{path} is not valid TOML: {error}") from error
    entries = document.get("boss", [])
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise refusal(f"{path}: `boss` must be a list of [[boss]] tables")
    return entries


def entry_place(path: Path, number: int, entry: dict[str, Any]) -> str:
    """How a refusal names an entry: the file, the entry's place in it, and its boss when known."""
    encounter = entry.get("encounter_id")
    if isinstance(encounter, int) and not isinstance(encounter, bool):
        return f"{path}, entry {number} (encounter {encounter})"
    return f"{path}, entry {number}"


def is_date(text: str) -> bool:
    """Whether `text` is a date written as the data files write one, "2026-12-20"."""
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True
```

In `src/wowperf/lab/wipe_calls.py`:

1. Replace the imports

```python
import math
import tomllib
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
```

with

```python
import math
from enum import StrEnum
from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import boss_entries, entry_place, is_date
```

2. In `load_wipe_calls`, replace

```python
    if not path.is_file():
        raise FileNotFoundError(f"No data file at {path}")
    try:
        with path.open("rb") as handle:
            document = tomllib.load(handle)
    except tomllib.TOMLDecodeError as error:
        raise WipeCallsError(f"{path} is not valid TOML: {error}") from error
    entries = document.get("boss", [])
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise WipeCallsError(f"{path}: `boss` must be a list of [[boss]] tables")
    rules: list[WipeCallRule] = []
```

with

```python
    entries = boss_entries(path, WipeCallsError)
    rules: list[WipeCallRule] = []
```

and `f"{_place(path, number, entry)} repeats encounter {rule.encounter_id}: "` with `f"{entry_place(path, number, entry)} repeats encounter {rule.encounter_id}: "`.

3. Delete the functions `_place` and `_is_date` (now `entry_place` and `is_date` in `boss_data.py`).

4. In `_rule`, replace `where = _place(path, number, entry)` with `where = entry_place(path, number, entry)` and `not _is_date(verified)` with `not is_date(verified)`.

Run: `uv run pytest tests/lab/test_wipe_calls.py -q`
Expected: every test passes, unchanged: the refactor changes no message.

- [ ] **Step 4: Write the data file**

Create `data/lab/eggs.toml`:

```toml
# ABOUTME: The raid lab's boss knowledge of the eggs a raid carries: ids, windows, room and plan.
# ABOUTME: Read by src/wowperf/lab/egg_rules.py; a boss with no entry has no eggs on its pages.
#
# One [[boss]] entry per boss whose eggs the lab reads
# (docs/plans/2026-12-22-lab-eggs-design.md, sections 5 and 6):
# - encounter_id: the boss, as Warcraft Logs numbers it;
# - verified: the day the entry was checked against a real night;
# - shell: the debuff a carrier holds; hatch: the debuff the raid takes when an egg hatches;
# - contact, wave, venom: the causes' debuffs, in the order a cause is read;
# - viper: the game id of the add a hatched egg releases, for the cross-check;
# - the *_seconds windows and hatch_min_players: the judgements' thresholds, design section 6;
# - [boss.room]: the centre in yards in the log's frame, the band either side of an arm of the
#   plan's X, how the room was calibrated, and the four quarters, each facing a direction in
#   degrees counter-clockwise from the log's +x; haut is the boss's side, and the page's map
#   draws haut up and droite right;
# - [boss.plan]: the difficulty the raid plan is for, and its carriers in each quarter. The
#   ids, windows and room hold at every difficulty.

[[boss]]
encounter_id = 3492             # Ula'tek
verified = "2026-12-22"
shell = 1307612                 # Noxious Shell, on the carrier
hatch = 1301268                 # Putrid Membrane, on the raid when an egg hatches
contact = 1307635               # Noxious Splash
wave = 1292403                  # Caustic Waves, the tail's wave
venom = 1297338                 # Deadly Venom, the room's edge
viper = 261915                  # Blightscale Viper, read from our nights' NPC rows
hatch_group_seconds = 0.03      # a hatch's events within this of its first are one hatch
hatch_min_players = 2           # a hatch opens where at least this many players take it at once
hatch_match_seconds = 0.12      # a carry takes a hatch this close to its end
death_near_seconds = 0.3        # a carrier this close to the end died with the egg
dead_carrier_seconds = 1.6      # a dead carrier's egg takes a hatch up to this after the end
cause_before_seconds = 0.6      # a cause's debuff from this before the end...
cause_after_seconds = 0.06      # ...to this after it
hit_before_seconds = 0.35       # a cause's hit from this before the end...
hit_after_seconds = 0.25        # ...to this after it
pickup_within_seconds = 1.5     # a pickup's position is the carrier's first within this
series_gap_seconds = 35         # a shell this long after the last one held opens a series

[boss.room]
centre = [-0.1, 1552.9]
band_yards = 3
calibrated = """Centre from the 0.1 to 99.9 percentile extents of our Stage One positions \
on 16 and 17 December 2026; the boss's side +y from where the tanks stand; the arms at 45 and \
135 degrees, where both series keep their quarters best. Left and right not yet checked \
against a replay screenshot."""

[[boss.room.quarters]]
name = "haut"
toward_deg = 90

[[boss.room.quarters]]
name = "droite"
toward_deg = 0

[[boss.room.quarters]]
name = "bas"
toward_deg = 270

[[boss.room.quarters]]
name = "gauche"
toward_deg = 180

[boss.plan]
difficulty = 5

[boss.plan.carriers]
haut = 2
droite = 1
bas = 4
gauche = 1
```

The room's `centre`, `band_yards` and `calibrated`, and the quarters' directions, are the
atelier's percentile reading; Task 9 replaces them from the owner's replay screenshot.

- [ ] **Step 5: Write the loader**

Create `src/wowperf/lab/egg_rules.py`:

```python
# ABOUTME: The raid lab's boss knowledge of the eggs a raid carries: ids, windows, room and plan.
# ABOUTME: Read from data/lab/eggs.toml; an entry the lab cannot apply refuses the load.

import math
from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import boss_entries, entry_place, is_date

EGGS_PATH = DATA_DIR / "lab" / "eggs.toml"
IDS = ("shell", "hatch", "contact", "wave", "venom", "viper")
WINDOWS = (
    "hatch_group_seconds", "hatch_match_seconds", "death_near_seconds", "dead_carrier_seconds",
    "cause_before_seconds", "cause_after_seconds", "hit_before_seconds", "hit_after_seconds",
    "pickup_within_seconds", "series_gap_seconds",
)
FIELDS = ("encounter_id", "verified", *IDS, *WINDOWS, "hatch_min_players", "room", "plan")
ROOM_FIELDS = ("centre", "band_yards", "calibrated", "quarters")
PLAN_FIELDS = ("difficulty", "carriers")
QUARTER_NAMES = ("haut", "droite", "bas", "gauche")
"""The plan's quarters, named for where the page's map draws them: haut on the boss's side,
droite to its right. The map turns the room by these names, so an entry uses all four."""


class Quarter(Frozen):
    """One quarter of the room: the direction it faces from the centre, in degrees
    counter-clockwise from the log's +x, and the carriers the plan puts in it."""

    name: str
    toward_deg: float
    planned: int


class EggRule(Frozen):
    """One boss's entry, its windows in milliseconds and its room in yards."""

    encounter_id: int
    shell: int
    hatch: int
    contact: int
    wave: int
    venom: int
    viper: int
    hatch_group_ms: int
    hatch_min_players: int
    hatch_match_ms: int
    death_near_ms: int
    dead_carrier_ms: int
    cause_before_ms: int
    cause_after_ms: int
    hit_before_ms: int
    hit_after_ms: int
    pickup_within_ms: int
    series_gap_ms: int
    centre_x: float
    centre_y: float
    band_yards: float
    calibrated: str
    quarters: tuple[Quarter, ...]
    plan_difficulty: int

    @property
    def causes(self) -> tuple[int, int, int]:
        """The causes' ids in the order a cause is read: contact, wave, venom."""
        return (self.contact, self.wave, self.venom)

    def quarter(self, name: str) -> Quarter:
        return next(quarter for quarter in self.quarters if quarter.name == name)


class EggRules(Frozen):
    """Every boss whose eggs the lab reads. A boss without an entry has no eggs."""

    rules: tuple[EggRule, ...] = ()

    def rule_for(self, encounter_id: int) -> EggRule | None:
        return next((rule for rule in self.rules if rule.encounter_id == encounter_id), None)


class EggRulesError(ValueError):
    """The data file holds what the lab cannot apply. The message names the file and the entry."""


def egg_filter(rule: EggRule) -> str:
    """The server-side filter of the players' debuff stream: the shell, the hatch and the
    three causes, in that order (design `2026-12-22-lab-eggs-design.md` section 4.1)."""
    ids = (rule.shell, rule.hatch, *rule.causes)
    return f"ability.id in ({', '.join(str(ability) for ability in ids)})"


def load_egg_rules(path: Path | None = None) -> EggRules:
    """Read every boss's entry from `path`, or from `EGGS_PATH` as it stands at the call.
    The first entry the lab cannot apply refuses the whole file: a load read under a broken
    entry would store eggs judged by the wrong rule."""
    source = EGGS_PATH if path is None else path
    rules: list[EggRule] = []
    for number, entry in enumerate(boss_entries(source, EggRulesError), start=1):
        rule = _rule(source, number, entry)
        if any(known.encounter_id == rule.encounter_id for known in rules):
            raise EggRulesError(
                f"{entry_place(source, number, entry)} repeats encounter {rule.encounter_id}: "
                "one entry per boss"
            )
        rules.append(rule)
    return EggRules(rules=tuple(rules))


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require(where: str, table: dict[str, Any], fields: tuple[str, ...], prefix: str) -> None:
    missing = [f"{prefix}{field}" for field in fields if field not in table]
    if missing:
        raise EggRulesError(f"{where} has no {', '.join(missing)}")


def _table(where: str, entry: dict[str, Any], name: str) -> dict[str, Any]:
    table = entry[name]
    if not isinstance(table, dict):
        raise EggRulesError(f"{where}: {name} must be a table, not {table!r}")
    return table


def _milliseconds(where: str, entry: dict[str, Any], field: str) -> int:
    seconds = entry[field]
    if not _is_number(seconds) or round(float(seconds) * 1000) <= 0:
        raise EggRulesError(
            f"{where}: {field} must be a positive number of seconds, not {seconds!r}"
        )
    return round(float(seconds) * 1000)


def _turn(a: float, b: float) -> float:
    """The angle from `b` to `a`, in degrees, folded into [-180, 180)."""
    return (a - b + 180) % 360 - 180


def _quarters(where: str, room: dict[str, Any], plan: dict[str, Any]) -> tuple[Quarter, ...]:
    listed = room["quarters"]
    if (
        not isinstance(listed, list)
        or len(listed) != len(QUARTER_NAMES)
        or not all(
            isinstance(quarter, dict)
            and isinstance(quarter.get("name"), str)
            and _is_number(quarter.get("toward_deg"))
            for quarter in listed
        )
    ):
        raise EggRulesError(
            f"{where}: room.quarters must be four tables, each with a name and a toward_deg"
        )
    names = [quarter["name"] for quarter in listed]
    if sorted(names) != sorted(QUARTER_NAMES):
        raise EggRulesError(
            f"{where}: room.quarters must be named haut, droite, bas and gauche, each once, "
            f"not {', '.join(names)}"
        )
    toward = {quarter["name"]: float(quarter["toward_deg"]) for quarter in listed}
    faced = sorted(direction % 360 for direction in toward.values())
    gaps = [
        later - earlier
        for earlier, later in zip(faced, [*faced[1:], faced[0] + 360], strict=True)
    ]
    if not all(math.isclose(gap, 90) for gap in gaps):
        raise EggRulesError(
            f"{where}: room.quarters must face four directions 90 degrees apart, not "
            f"{', '.join(f'{name} {toward[name]:g}' for name in names)}"
        )
    if not math.isclose(abs(_turn(toward["bas"], toward["haut"])), 180):
        raise EggRulesError(f"{where}: room.quarters must put bas opposite haut")
    carriers = plan["carriers"]
    if not isinstance(carriers, dict):
        raise EggRulesError(f"{where}: plan.carriers must be a table, not {carriers!r}")
    unknown = [name for name in carriers if name not in toward]
    if unknown:
        raise EggRulesError(
            f"{where}: plan.carriers names {', '.join(unknown)}, which room.quarters does not"
        )
    missing = [name for name in names if name not in carriers]
    if missing:
        raise EggRulesError(f"{where} has no plan.carriers.{', plan.carriers.'.join(missing)}")
    for name in names:
        planned = carriers[name]
        if not _is_whole(planned) or planned < 0:
            raise EggRulesError(
                f"{where}: plan.carriers.{name} must be a whole number of carriers, zero or "
                f"more, not {planned!r}"
            )
    return tuple(
        Quarter(name=name, toward_deg=toward[name], planned=carriers[name]) for name in names
    )


def _rule(path: Path, number: int, entry: dict[str, Any]) -> EggRule:
    where = entry_place(path, number, entry)
    _require(where, entry, FIELDS, "")
    encounter = entry["encounter_id"]
    if not _is_whole(encounter):
        raise EggRulesError(f"{where}: encounter_id must be a whole number, not {encounter!r}")
    verified = entry["verified"]
    if not isinstance(verified, str) or not is_date(verified):
        raise EggRulesError(
            f'{where}: verified must be a date written "YYYY-MM-DD", not {verified!r}'
        )
    for field in IDS:
        if not _is_whole(entry[field]) or entry[field] <= 0:
            raise EggRulesError(
                f"{where}: {field} must be a positive whole number, not {entry[field]!r}"
            )
    windows = {field: _milliseconds(where, entry, field) for field in WINDOWS}
    minimum = entry["hatch_min_players"]
    if not _is_whole(minimum) or minimum < 1:
        raise EggRulesError(
            f"{where}: hatch_min_players must be a whole number of players, one or more, "
            f"not {minimum!r}"
        )
    room = _table(where, entry, "room")
    _require(where, room, ROOM_FIELDS, "room.")
    centre = room["centre"]
    if not isinstance(centre, list) or len(centre) != 2 or not all(map(_is_number, centre)):
        raise EggRulesError(
            f"{where}: room.centre must be two numbers of yards, x and y, not {centre!r}"
        )
    band = room["band_yards"]
    if not _is_number(band) or band <= 0:
        raise EggRulesError(
            f"{where}: room.band_yards must be a positive number of yards, not {band!r}"
        )
    calibrated = room["calibrated"]
    if not isinstance(calibrated, str) or not calibrated.strip():
        raise EggRulesError(f"{where}: room.calibrated must say how the room was calibrated")
    plan = _table(where, entry, "plan")
    _require(where, plan, PLAN_FIELDS, "plan.")
    difficulty = plan["difficulty"]
    if not _is_whole(difficulty):
        raise EggRulesError(
            f"{where}: plan.difficulty must be a whole number, not {difficulty!r}"
        )
    return EggRule(
        encounter_id=encounter,
        shell=entry["shell"],
        hatch=entry["hatch"],
        contact=entry["contact"],
        wave=entry["wave"],
        venom=entry["venom"],
        viper=entry["viper"],
        hatch_group_ms=windows["hatch_group_seconds"],
        hatch_min_players=minimum,
        hatch_match_ms=windows["hatch_match_seconds"],
        death_near_ms=windows["death_near_seconds"],
        dead_carrier_ms=windows["dead_carrier_seconds"],
        cause_before_ms=windows["cause_before_seconds"],
        cause_after_ms=windows["cause_after_seconds"],
        hit_before_ms=windows["hit_before_seconds"],
        hit_after_ms=windows["hit_after_seconds"],
        pickup_within_ms=windows["pickup_within_seconds"],
        series_gap_ms=windows["series_gap_seconds"],
        centre_x=float(centre[0]),
        centre_y=float(centre[1]),
        band_yards=float(band),
        calibrated=calibrated,
        quarters=_quarters(where, room, plan),
        plan_difficulty=difficulty,
    )
```

- [ ] **Step 6: Give the catalogue the rules, and read them before a draw**

In `src/wowperf/lab/judge.py`, add the import `from wowperf.lab.egg_rules import EggRules, load_egg_rules` after `from wowperf.lab.adds import add_lives`, then:

```python
class Catalogue(NamedTuple):
    """The hand-maintained data every judgement reads, loaded once per report: the class
    data, and the lab's own boss knowledge of the wipe call and of the eggs."""

    defensives: Defensives
    externals: Externals
    consumables: Consumables
    roles: Roles
    self_resurrections: SelfResurrections
    throughput: ThroughputCooldowns
    wipe_calls: WipeCalls
    eggs: EggRules


def load_catalogue() -> Catalogue:
    return Catalogue(
        defensives=load_defensives(),
        externals=load_externals(),
        consumables=load_consumables(),
        roles=load_roles(),
        self_resurrections=load_self_resurrections(),
        throughput=load_throughput_cooldowns(),
        wipe_calls=load_wipe_calls(),
        eggs=load_egg_rules(),
    )
```

Run: `uv run pytest tests/lab/test_lab_cli.py tests/lab/test_references.py -q -k egg_entry`
Expected: the load test passes; the draw test fails on `assert api.calls == []`, its left side
the requests of the board and of the kills, the first `('EncounterZone', {'encounterId': 3421})`:
the draw reads the board and fetches the kills, and only their load refuses the file.

In `src/wowperf/lab/references.py`, add `from wowperf.lab.judge import load_catalogue` after
`from wowperf.lab.comparable import DEFAULT_COUNT, OurPoint, our_point`. In `draw_references`,
the docstring gains a last paragraph and the body a first line:

```python
    The lab's data files are read before the board is drawn: every kill is loaded under
    them, so a file the lab cannot apply refuses the draw before it spends anything.
    """
    load_catalogue()
```

- [ ] **Step 7: Run green, lint, type-check**

Run: `uv run pytest tests/lab/test_egg_rules.py tests/lab/test_wipe_calls.py tests/lab/test_lab_cli.py tests/lab/test_references.py -q`
Expected: all pass (57 in `test_egg_rules.py`); `lab load` under a broken entry is refused before anything is written, naming the file, and a draw before any request.
Run: `uv run ruff check .` then `uv run mypy`
Expected: `All checks passed!` and `Success: no issues found`.

- [ ] **Step 8: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task1.txt`:

```
Read Ula'tek's eggs from a lab data file

The egg judgement needs boss knowledge the log does not give: which
debuffs carry and break an egg, the windows that pair them, the room's
quarters and the raid's plan. It lives in data/lab/eggs.toml, read by a
loader that refuses any entry it cannot apply, naming the file and the
entry, so that a night is never judged under a broken rule.

The reading of a [[boss]] file moves out of wipe_calls.py into
boss_data.py, so that the two loaders share it.

A draw of other guilds' kills reads the catalogue before the board: it
loads every kill under these files, and a broken file found only at the
load would refuse it after the draw had spent its points.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/boss_data.py src/wowperf/lab/wipe_calls.py data/lab/eggs.toml src/wowperf/lab/egg_rules.py src/wowperf/lab/judge.py src/wowperf/lab/references.py tests/lab/test_egg_rules.py tests/lab/test_lab_cli.py tests/lab/test_references.py
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task1.txt
```

---
### Task 2: The players' debuffs, asked for and kept raw on disk

**Files:**
- Modify: `src/wowperf/adapters/wcl/queries.py` (after `ENEMY_DEBUFFS_QUERY`)
- Modify: `src/wowperf/lab/provision.py` (`PullProfile`, `OURS`, `REFERENCE`, `fetch_pull`, `provision_report`)
- Modify: `src/wowperf/lab/store.py` (`_pull_rows`: the one call of `fetch_pull`)
- Modify: `.claude/skills/wcl-api/SKILL.md` (a dated section)
- Test: `tests/lab/fixture.py` (`LabApi` answers `PlayerDebuffs`), `tests/lab/test_provision.py`, `tests/lab/test_falls.py`, `tests/adapters/wcl/test_queries.py`, `tests/e2e/test_lab_e2e.py` (the replay call only)

**Interfaces:**
- Consumes: `EggRules`, `EggRules.rule_for`, `egg_filter`, `load_egg_rules`, `EggRulesError` (Task 1); `Catalogue.eggs` (Task 1).
- Produces:
  - `queries.PLAYER_DEBUFFS_QUERY: str`, operation `PlayerDebuffs`, variables `code, fightId, startTime, endTime, filter`.
  - `PullProfile.debuffs: bool` (a fourth field), `OURS.debuffs is True`, `REFERENCE.debuffs is False`.
  - `provision.debuff_request(report_code: str, fight: dict[str, Any], profile: PullProfile, eggs: EggRules) -> dict[str, Any] | None`.
  - `provision.fetch_pull(source, report_code, fight_id, profile=OURS, *, eggs: EggRules) -> PullStreams`; `pull.events[PLAYER_DEBUFFS_QUERY]` is always present, `[]` when no request was made.
  - `tests.lab.fixture.LabApi(..., debuffs: list[dict[str, Any]] | None = None)` answers `PlayerDebuffs` with them.

The fixture's fight 22 is The Twin Fangs (3421), which has no entry: its requests, pinned in
`OUR_PULL`, do not change. Fight 30 is Ula'tek (3492) and asks for the debuffs.

- [ ] **Step 1: Teach the fixture the new operation**

In `tests/lab/fixture.py`, `LabApi`: add to the class docstring, after the sentence ending "the one list that carries a server.", the sentence `` `debuffs` is the players' debuff stream it answers, none when not given. ``; add the parameter `debuffs: list[dict[str, Any]] | None = None,` after `realms`; add `self.debuffs = [] if debuffs is None else debuffs` after `self.realms = …`; and in `_answer`, after the `Casts` branch:

```python
        if name == "PlayerDebuffs":
            return raid_events(self.debuffs)
```

- [ ] **Step 2: Write the failing tests**

In `tests/adapters/wcl/test_queries.py`, add `PLAYER_DEBUFFS_QUERY` to the import from `wowperf.adapters.wcl.queries`, and before `test_the_damage_done_query_asks_for_every_hit_we_deal_as_events`:

```python
def test_the_player_debuffs_query_asks_for_our_debuffs_filtered_on_the_server() -> None:
    # The raid lab's offline fixture answers by operation name, so a query that lost its
    # filter or its side would still pass every provisioning test. Verified offline on
    # 2026-12-22; see the wcl-api skill, "The players' debuffs, filtered by ability".
    assert operation_name(PLAYER_DEBUFFS_QUERY) == "PlayerDebuffs"
    assert "dataType: Debuffs" in PLAYER_DEBUFFS_QUERY
    assert "hostilityType: Friendlies" in PLAYER_DEBUFFS_QUERY
    assert "$filter: String!" in PLAYER_DEBUFFS_QUERY
    assert "filterExpression: $filter" in PLAYER_DEBUFFS_QUERY
    assert "limit: 10000" in PLAYER_DEBUFFS_QUERY
```

In `tests/lab/test_provision.py`:

1. Add `PLAYER_DEBUFFS_QUERY,` to the import from `wowperf.adapters.wcl.queries`, after `INTERRUPTS_QUERY,`.
2. Add `from wowperf.lab.egg_rules import EggRules, EggRulesError, egg_filter, load_egg_rules` before the import from `wowperf.lab.provision`, and add `debuff_request,` to that import, after `REFERENCE,`.
3. In `test_a_pull_of_ours_asks_for_exactly_what_it_asked_for_before_references`, the call becomes `pull = fetch_pull(LabApi().source(asked), CODE, 22, eggs=load_egg_rules())`; `OUR_PULL` does not change.
4. In `test_a_reference_pull_asks_for_no_aura_healing_ranking_talent_or_damage_graph`, the call becomes `pull = fetch_pull(LabApi().source(asked), CODE, 22, REFERENCE, eggs=load_egg_rules())`.
5. Append:

```python


ULATEK = 30
"""The fixture's Ula'tek pull, the boss whose eggs `data/lab/eggs.toml` names; fight 22 is
The Twin Fangs, which has no entry."""

ULATEK_WINDOW: dict[str, Any] = {
    "code": CODE, "fightId": ULATEK, "startTime": 400_000.0, "endTime": 700_000.0
}

EGG_FILTER = "ability.id in (1307612, 1301268, 1307635, 1292403, 1297338)"
"""The shipped entry's filter, spelled out: the shell, the hatching, contact, the wave and
the venom."""

ULATEK_FIGHT: dict[str, Any] = {
    "id": ULATEK, "encounterID": 3492, "startTime": 400_000, "endTime": 700_000
}

SHELL: dict[str, Any] = {
    "timestamp": 410_000, "type": "applydebuff", "sourceID": 701, "targetID": 11,
    "abilityGameID": 1307612, "fight": ULATEK,
}


def test_the_debuff_request_filters_on_the_entry_s_abilities_over_the_pull_s_window() -> None:
    assert debuff_request(CODE, ULATEK_FIGHT, OURS, load_egg_rules()) == {
        **ULATEK_WINDOW, "filter": EGG_FILTER
    }


def test_the_debuff_request_s_filter_is_the_entry_s() -> None:
    rules = load_egg_rules()
    rule = rules.rule_for(3492)
    assert rule is not None
    moved = EggRules(rules=(rule.model_copy(update={"shell": 11}),))

    request = debuff_request(CODE, ULATEK_FIGHT, OURS, moved)

    assert request is not None
    assert request["filter"] == egg_filter(moved.rules[0])
    assert request["filter"] != EGG_FILTER


def test_no_debuff_is_asked_for_without_an_entry_or_for_another_guild() -> None:
    eggs = load_egg_rules()

    assert debuff_request(CODE, {**ULATEK_FIGHT, "encounterID": 3421}, OURS, eggs) is None
    assert debuff_request(CODE, ULATEK_FIGHT, OURS, EggRules()) is None
    assert debuff_request(CODE, ULATEK_FIGHT, REFERENCE, eggs) is None


def test_our_pull_at_a_boss_with_an_entry_asks_for_its_debuffs_once_and_keeps_them() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []

    pull = fetch_pull(LabApi(debuffs=[SHELL]).source(asked), CODE, ULATEK, eggs=load_egg_rules())

    assert [variables for query, variables in asked if query == PLAYER_DEBUFFS_QUERY] == [
        {**ULATEK_WINDOW, "filter": EGG_FILTER}
    ]
    assert pull.events[PLAYER_DEBUFFS_QUERY] == [SHELL]


def test_a_pull_without_an_entry_and_a_kill_of_another_guild_hold_no_debuff() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []
    api = LabApi(debuffs=[SHELL])

    unnamed = fetch_pull(api.source(asked), CODE, ULATEK, eggs=EggRules())
    other = fetch_pull(api.source(asked), CODE, ULATEK, REFERENCE, eggs=load_egg_rules())

    assert PLAYER_DEBUFFS_QUERY not in {query for query, _ in asked}
    assert unnamed.events[PLAYER_DEBUFFS_QUERY] == []
    assert other.events[PLAYER_DEBUFFS_QUERY] == []


def test_the_debuffs_are_stored_for_our_pull_and_not_for_another_guild_s(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)

    provision_report(LabApi().client(), store, CODE, fight_ids=(ULATEK,), sleep=nothing)
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(ULATEK,), side="others", sleep=nothing
    )

    assert (tmp_path / "ours" / CODE / "30" / "PlayerDebuffs.json").is_file()
    assert not (tmp_path / "others" / CODE / "30" / "PlayerDebuffs.json").exists()


def test_a_broken_egg_entry_refuses_our_night_before_anything_is_fetched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    broken = tmp_path / "eggs.toml"
    broken.write_text("[[boss]]\nencounter_id = 3492\n", encoding="utf-8")
    monkeypatch.setattr("wowperf.lab.egg_rules.EGGS_PATH", broken)
    api = LabApi()

    with pytest.raises(EggRulesError, match="has no verified"):
        provision_report(api.client(), RawStore(tmp_path / "raw"), CODE, sleep=nothing)

    assert api.calls == []


def test_a_pull_provisioned_before_the_eggs_is_incomplete_until_provisioned_again(
    tmp_path: Path,
) -> None:
    """Design section 4.1: a pull of ours at Ula'tek provisioned before this part lacks one
    answer, the debuffs; the next provision fetches that answer alone."""
    store = RawStore(tmp_path / "raw")
    provision_report(LabApi().client(), store, CODE, fight_ids=(22, ULATEK), sleep=nothing)
    (tmp_path / "raw" / "ours" / CODE / "30" / "PlayerDebuffs.json").unlink()

    summary = load(tmp_path, store)

    assert summary.loaded == (22,)
    assert [fight_id for fight_id, reason in summary.incomplete if "PlayerDebuffs" in reason] == [
        ULATEK
    ]

    api = LabApi()
    provision_report(api.client(), store, CODE, fight_ids=(22, ULATEK), sleep=nothing)

    assert api.operations() == ["Fights", "Abilities", "Actors", "PlayerDebuffs"]
    assert load(tmp_path, store).loaded == (22, ULATEK)
```

In `tests/lab/test_falls.py`, add `from wowperf.lab.egg_rules import load_egg_rules` after `from wowperf.domain.model import Player`, and the call in the positions test becomes `pull = fetch_pull(source, CODE, fight_id, eggs=load_egg_rules())`.

In `tests/e2e/test_lab_e2e.py`, add `from wowperf.lab.egg_rules import load_egg_rules` after `from wowperf.lab.boss import write_boss_page`, and the replay becomes `pull = fetch_pull(ReplaySource(store, "ours"), REPORT, WIPE, eggs=load_egg_rules())`.

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest tests/adapters/wcl/test_queries.py tests/lab/test_provision.py -q`
Expected: collection errors, `ImportError: cannot import name 'PLAYER_DEBUFFS_QUERY'` and `cannot import name 'debuff_request'`.

- [ ] **Step 4: Write the query**

In `src/wowperf/adapters/wcl/queries.py`, before `INTERRUPTS_QUERY = """`:

```python
# The debuffs the players took, of the abilities `$filter` names: a raid lab stream, asked
# for on a boss whose `data/lab/eggs.toml` entry says which abilities carry and break an
# egg. The filter is the API's own `filterExpression`, so a pull pays for the few events it
# names rather than every debuff the raid took (wcl-api skill, "The players' debuffs,
# filtered by ability"). As a variable, the filter is part of the raw store's key.
PLAYER_DEBUFFS_QUERY = """
query PlayerDebuffs(
  $code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!, $filter: String!
) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Debuffs
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        filterExpression: $filter
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""
```

- [ ] **Step 5: Ask for it from `fetch_pull`**

In `src/wowperf/lab/provision.py`:

1. Add `PLAYER_DEBUFFS_QUERY,` to the import from `wowperf.adapters.wcl.queries`, after `INTERRUPTS_QUERY,`, and `from wowperf.lab.egg_rules import EggRules, egg_filter, load_egg_rules` before the import from `wowperf.lab.raw_store`.

2. `PullProfile`'s docstring and fields become (its two properties below them stay as they are):

```python
class PullProfile(NamedTuple):
    """What one pull fetches beyond the streams every pull needs (design
    `2026-12-21-lab-references-design.md` section 5.2).

    `skip` names the parts of the core's assembly left out; a skipped `healing`
    leaves out the lab's own healing rows too, which replay the same requests.
    `auras` asks for one aura table per player. `fresh_report` reads the
    report's fight list, abilities and actors again on every run. `debuffs` asks
    for the players' debuffs an egg is read from, on a boss whose entry in
    `data/lab/eggs.toml` names them (design `2026-12-22-lab-eggs-design.md`
    section 4.1).
    """

    skip: frozenset[AssemblyPart]
    auras: bool
    fresh_report: bool
    debuffs: bool
```

3. `OURS` and `REFERENCE` become:

```python
OURS = PullProfile(skip=frozenset(), auras=True, fresh_report=True, debuffs=True)
"""A pull of ours: everything, as before the references existed, and the eggs' debuffs. A
night of ours can be logged further, so its report is read afresh on every run."""

REFERENCE = PullProfile(
    skip=frozenset({"report_rankings", "talents", "damage_graph", "healing"}),
    auras=False,
    fresh_report=False,
    debuffs=False,
)
"""A kill of another guild: no aura table, no healing, no report rankings, no talents, no
damage graph and no debuffs, which only the findings, the defensive states and the eggs of
our own players read. A logged kill does not change, so its report is read once."""
```

4. Before `fetch_pull`, add `debuff_request`, and replace `fetch_pull`'s signature and docstring:

```python
def debuff_request(
    report_code: str, fight: dict[str, Any], profile: PullProfile, eggs: EggRules
) -> dict[str, Any] | None:
    """The variables of the one debuff request a pull makes, or None for a pull that makes
    none: another guild's, or one on a boss `eggs` holds no entry for.

    The one place that decides it, so that the provisioner and the loader, which both
    fetch through `fetch_pull`, ask for the same request and find the same answer.
    """
    if not profile.debuffs:
        return None
    rule = eggs.rule_for(int(fight["encounterID"]))
    if rule is None:
        return None
    return {**event_variables(report_code, fight), "filter": egg_filter(rule)}


def fetch_pull(
    source: Execute,
    report_code: str,
    fight_id: int,
    profile: PullProfile = OURS,
    *,
    eggs: EggRules,
) -> PullStreams:
    """Ask `source` for everything one pull needs: the core's streams, then the lab's own.

    The one definition of a whole pull. The provisioner fetches through it and
    the loader replays it from the raw store, so a pull is complete exactly when
    every request it makes, by query text and variables, has its answer on disk.
    The core's streams are asked for twice, once by the assembly and once for
    the lab's rows; the provisioner's recording answers the second from what the
    first fetched, so the network is asked once. `profile` leaves parts out.
    `eggs` names the abilities the debuff request filters on; with no entry for the
    pull's boss, or on a profile without debuffs, it is not made, and the pull's
    debuff stream is empty.
    """
```

5. In `fetch_pull`'s body, after `events = {query: fetch_all_events(source, query, window) for query in WINDOW_QUERIES}`:

```python
    debuffs = debuff_request(report_code, fight, profile, eggs)
    events[PLAYER_DEBUFFS_QUERY] = (
        [] if debuffs is None else fetch_all_events(source, PLAYER_DEBUFFS_QUERY, debuffs)
    )
```

6. In `provision_report`, after `profile = PROFILES[side]`:

```python
    # Read before anything is fetched, so that a broken entry costs nothing. Another
    # guild's kill asks for no debuff, so its provision does not read the file; the draw
    # that fetches it reads the whole catalogue before the board (`draw_references`).
    eggs = load_egg_rules() if profile.debuffs else EggRules()
```

and both calls `fetch_pull(source, report_code, fight_id, profile)` become `fetch_pull(source, report_code, fight_id, profile, eggs=eggs)`.

7. In `src/wowperf/lab/store.py`, `_pull_rows`: `pull = fetch_pull(source, report_code, fight_id, PROFILES[side])` becomes `pull = fetch_pull(source, report_code, fight_id, PROFILES[side], eggs=catalogue.eggs)`. The loader replays with the rules it judges with, so a pull provisioned under other ids is named incomplete rather than read under the wrong filter.

- [ ] **Step 6: Run green**

Run: `uv run pytest tests/adapters/wcl/test_queries.py tests/lab/test_provision.py tests/lab/test_falls.py tests/lab/test_store.py tests/lab/test_judge.py -q`
Expected: all pass.

- [ ] **Step 7: Record what §4.1 verified in the `wcl-api` skill**

In `.claude/skills/wcl-api/SKILL.md`, before the heading `## Friendly-sourced damage is 90% self-damage, and the rest is one encounter`, insert:

```markdown
## The players' debuffs, filtered by ability

Verified offline on 2026-12-22, on responses the raid atelier fetched for the nights of 14 to 17
December and kept in its scratch caches (`docs/plans/2026-12-22-lab-eggs-design.md` section
4.1). The raid lab's own request has not yet been sent live.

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
- Not measured: the cost of one filtered request. About one point a pull is an estimate.
```

Run: `uv run pytest tests/test_skills.py -q`
Expected: all pass (the section names no command-line flag).

- [ ] **Step 8: Lint, type-check, the whole suite**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: clean, clean, all pass.

- [ ] **Step 9: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task2.txt`:

```
Ask for our players' egg debuffs on a boss with an entry

The eggs are read from the debuffs the raid takes, filtered on the
server by the abilities the boss's entry names. Only our pulls at such a
boss ask for them; another guild's kill and every other boss cost
nothing more. fetch_pull makes the request, so a pull provisioned before
it is named incomplete and the next provision fetches that answer alone.

The rules are a required argument of fetch_pull, so the provisioner and
the loader always replay the same request. The skill records what the
offline check of the filter found, the argument's type in the committed
schema, and what is still to measure.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/adapters/wcl/queries.py src/wowperf/lab/provision.py src/wowperf/lab/store.py .claude/skills/wcl-api/SKILL.md tests/lab/fixture.py tests/lab/test_provision.py tests/lab/test_falls.py tests/adapters/wcl/test_queries.py tests/e2e/test_lab_e2e.py
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task2.txt
```

---
### Task 3: Schema 8, the `debuffs` and `eggs` tables

**Files:**
- Modify: `src/wowperf/lab/store.py` (`TABLES`, `SCHEMA_VERSION`, `_debuff_row`, `EVENT_STREAMS`, the queries import)
- Test: `tests/lab/test_store.py`; `tests/lab/test_eggs_stored.py` (create)

**Interfaces:**
- Consumes: `PLAYER_DEBUFFS_QUERY`, `LabApi(debuffs=…)` (Task 2).
- Produces:
  - Table `debuffs`: `report_code VARCHAR, fight_id INTEGER, seq INTEGER, ts BIGINT, event_type VARCHAR, ability_id BIGINT, source_id INTEGER, source_instance INTEGER, target_id INTEGER, target_instance INTEGER, stack INTEGER`, filled from `pull.events[PLAYER_DEBUFFS_QUERY]`; a missing instance is stored as 0.
  - Table `eggs`: `report_code VARCHAR, fight_id INTEGER, series INTEGER, carrier_id INTEGER, applied_ms BIGINT, pickup_ms BIGINT, pickup_x DOUBLE, pickup_y DOUBLE, quarter VARCHAR, also_quarters VARCHAR[], end_ms BIGINT, outcome VARCHAR, cause VARCHAR, cause_read VARCHAR`; empty until Task 5 fills it from `judge_pull`'s `"eggs"` rows.
  - `store.SCHEMA_VERSION == 8`.
  - `tests.lab.test_eggs_stored.EGG_DEBUFFS: list[dict[str, Any]]` and `debuff(ability, target, at, kind="applydebuff")`, reused by Tasks 5 and 7.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_store.py`, before `test_the_refusal_names_the_draw_per_boss_and_difficulty_and_says_it_spends_quota`:

```python
def test_a_database_of_schema_version_7_is_refused_and_says_how_to_rebuild_it(
    tmp_path: Path,
) -> None:
    """Version 7 kept no debuff and no egg. Rebuilt, not migrated: a pull of ours at a boss
    with an egg entry provisioned before version 8 lacks its debuffs, so the rebuild names it
    incomplete until `lab provision` fetches that answer (design
    `2026-12-22-lab-eggs-design.md` section 4)."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = 7")
    con.close()

    with pytest.raises(SchemaOutdated, match="schema version 7") as refused:
        connect(database)

    assert "wowperf lab load" in str(refused.value)
    assert database.exists()


def test_the_egg_tables_hold_the_declared_types(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        types = dict(
            con.execute(
                "SELECT table_name || '.' || column_name, data_type "
                "FROM information_schema.columns WHERE table_name IN ('debuffs', 'eggs')"
            ).fetchall()
        )
    finally:
        con.close()

    assert SCHEMA_VERSION == 8
    assert types["debuffs.event_type"] == "VARCHAR"
    assert types["debuffs.ts"] == "BIGINT"
    assert types["eggs.also_quarters"] == "VARCHAR[]"
    assert types["eggs.pickup_x"] == "DOUBLE"
    assert types["eggs.end_ms"] == "BIGINT"
```

Create `tests/lab/test_eggs_stored.py`:

```python
# ABOUTME: The eggs as the load stores them: our debuffs raw, and each egg judged at load.
# ABOUTME: The fixture's Ula'tek pull carries three eggs and drops one, read back from DuckDB.

from pathlib import Path
from typing import Any

from tests.lab.fixture import CODE, LabApi, provisioned
from wowperf.lab.store import connect, load_report

SHELL, HATCH, CONTACT = 1307612, 1301268, 1307635
# The fixture's Ula'tek pull, fight 30, starts at 400 000; its first Stage One runs to 574 000.


def debuff(ability: int, target: int, at: int, kind: str = "applydebuff") -> dict[str, Any]:
    return {"timestamp": at, "type": kind, "sourceID": 701, "targetID": target,
            "abilityGameID": ability, "fight": 30}


EGG_DEBUFFS: list[dict[str, Any]] = [
    # Emberkin's first egg, hatched by contact on its delivery.
    debuff(SHELL, 11, 410_000),
    debuff(CONTACT, 11, 419_800),
    debuff(SHELL, 11, 420_000, "removedebuff"),
    debuff(HATCH, 11, 420_050),
    debuff(HATCH, 12, 420_050),
    # Stonewake's egg, delivered.
    debuff(SHELL, 12, 415_000),
    debuff(SHELL, 12, 430_000, "removedebuff"),
    # An egg left on the ground: a hatch no carry ends near.
    debuff(HATCH, 11, 440_000),
    debuff(HATCH, 12, 440_000, "refreshdebuff"),
    # Emberkin's second egg, 75 s after the last shell of the first series ended.
    debuff(SHELL, 11, 500_000),
    {**debuff(SHELL, 11, 505_000, "removedebuff"), "sourceInstance": 3, "stack": 2},
]


def stored(tmp_path: Path, sql: str, api: LabApi | None = None) -> list[tuple[object, ...]]:
    """Run `sql` over the fixture's two pulls, provisioned from `api` and loaded."""
    store = provisioned(
        tmp_path / "raw", fight_ids=(22, 30), api=api or LabApi(debuffs=EGG_DEBUFFS)
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_the_debuffs_are_stored_raw_in_their_order(tmp_path: Path) -> None:
    rows = stored(
        tmp_path,
        "SELECT fight_id, seq, ts, event_type, ability_id, source_id, source_instance, "
        "target_id, target_instance, stack FROM debuffs ORDER BY fight_id, seq",
    )

    assert len(rows) == len(EGG_DEBUFFS)
    assert rows[0] == (30, 0, 410_000, "applydebuff", SHELL, 701, 0, 11, 0, None)
    assert rows[-1] == (30, 10, 505_000, "removedebuff", SHELL, 701, 3, 11, 0, 2)


def test_a_pull_at_a_boss_without_an_entry_stores_no_debuff_and_no_egg(tmp_path: Path) -> None:
    assert stored(
        tmp_path,
        "SELECT (SELECT count(*) FROM debuffs WHERE fight_id = 22), "
        "(SELECT count(*) FROM eggs WHERE fight_id = 22)",
    ) == [(0, 0)]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_store.py tests/lab/test_eggs_stored.py -q`
Expected: `test_the_egg_tables_hold_the_declared_types` fails on `assert SCHEMA_VERSION == 8`; the version 7 test fails (`DID NOT RAISE`: 7 is still this code's version); the two stored tests fail with `duckdb.CatalogException` (no table `debuffs`).

- [ ] **Step 3: Add the tables and raise the version**

In `src/wowperf/lab/store.py`:

1. Add `PLAYER_DEBUFFS_QUERY,` to the import from `wowperf.adapters.wcl.queries`, after `INTERRUPTS_QUERY,`.

2. In `TABLES`, after the `"enemy_deaths"` table:

```python
    # The debuffs our players took of the abilities `data/lab/eggs.toml` names for the
    # pull's boss: an egg's shell, its hatching, and what breaks one. Empty on a boss with
    # no entry, and on another guild's kill, which asks for none.
    "debuffs": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("ability_id", "BIGINT"),
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("stack", "INTEGER"),
    ),
```

3. In `TABLES`, after the `"add_lives"` table:

```python
    # Each egg of the pull's first Stage One (`lab/eggs.py`), in ms from the pull's start
    # as `reach_ms` is: a carried egg from its shell's application, an egg on the ground
    # from its hatching alone, with no carrier, pickup or cause. The pickup is in yards.
    # `also_quarters` lists the quarters a pickup on the line also borders, empty when
    # none does. `cause` and `cause_read` are NULL on an egg delivered, on the ground or
    # carried past the loss.
    "eggs": (
        *PULL_KEY,
        ("series", "INTEGER"),
        ("carrier_id", "INTEGER"),
        ("applied_ms", "BIGINT"),
        ("pickup_ms", "BIGINT"),
        ("pickup_x", "DOUBLE"),
        ("pickup_y", "DOUBLE"),
        ("quarter", "VARCHAR"),
        ("also_quarters", "VARCHAR[]"),
        ("end_ms", "BIGINT"),
        ("outcome", "VARCHAR"),
        ("cause", "VARCHAR"),
        ("cause_read", "VARCHAR"),
    ),
```

4. `SCHEMA_VERSION = 7` and its docstring become the following. The rebuild spends nothing only
   when the raw store holds every answer the load replays: a pull of ours at Ula'tek provisioned
   before this part lacks its debuffs, and the docstring says so.

```python
SCHEMA_VERSION = 8
"""Raised whenever a table changes shape. A database of another version is refused,
not migrated: the raw store keeps every response, so rebuilding it spends nothing, except
for a pull of ours provisioned before a request it now makes existed, such as version 8's
players' debuffs; `lab load` names such a pull incomplete, and the next `lab provision`
fetches that answer alone.
Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
reason and the wipe-call rule each pull was read under. Version 4 added each pull's phase
windows and how far it got. Version 5 added the report's actors, the hits we dealt, the
enemies' deaths and each add's life. Version 6 added the kills of other guilds a board
draw named. Version 7 added each guild's oldest kill on the board and each partition's
name. Version 8 added our players' debuffs and each egg of Stage One."""
```

5. Before `def _actor_row`:

```python
def _debuff_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "ability_id": event.get("abilityGameID"),
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "stack": event.get("stack"),
    }
```

6. `EVENT_STREAMS` gains its last row: `("debuffs", PLAYER_DEBUFFS_QUERY, _debuff_row),`.

- [ ] **Step 4: Run green**

Run: `uv run pytest tests/lab/test_store.py tests/lab/test_eggs_stored.py tests/lab/test_views.py -q`
Expected: all pass; `test_connecting_creates_every_table_and_the_positions_view` reads `TABLES`, so the two tables are found.

- [ ] **Step 5: Lint, type-check, the whole suite**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: clean, clean, all pass.

- [ ] **Step 6: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task3.txt`:

```
Store our players' egg debuffs and declare the eggs table

The debuffs are kept raw, one row per event, as every other stream is,
so that a judgement can be read again without fetching. The eggs table
is declared now and filled by the judge in the next part. Schema 8: a
version 7 database is refused and rebuilt, never migrated; the rebuild
spends nothing except on a pull of ours provisioned before the debuffs,
which lab load names incomplete.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/store.py tests/lab/test_store.py tests/lab/test_eggs_stored.py
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task3.txt
```

---

### Task 4: The judgement, part one: carries, series, pickups and quarters

**Files:**
- Create: `src/wowperf/lab/eggs.py`
- Test: `tests/lab/test_eggs.py` (create)

**Interfaces:**
- Consumes: `EggRule`, `Quarter` (Task 1); `wowperf.lab.falls.Position(actor_id, ts, x, y)` in hundredths of a yard; `wowperf.lab.reach.PhaseWindow(phase_id, name, is_intermission, start_ms, end_ms)`, report-relative.
- Produces (all in `wowperf.lab.eggs`):
  - `Event = Mapping[str, Any]`; `STAGE_ONE = 1`; `REMOVAL = "removedebuff"`.
  - `Carry(carrier_id: int, applied_ms: int, end_ms: int)`; `Pickup(ms: int, x: float, y: float, quarter: str, also: tuple[str, ...])`, x and y in yards.
  - `stage_one(windows: Sequence[PhaseWindow]) -> PhaseWindow | None`: the first window of phase 1 that is no intermission.
  - `carries(rule, debuffs: Iterable[Event], stage: PhaseWindow, end_ms: int, cut_ms: int) -> tuple[Carry, ...]`: an `applydebuff` of the shell to its `removedebuff`, a second application while held ignored, a shell never removed held to `end_ms`; kept when applied in `[stage.start_ms, stage.end_ms)` and at or before `cut_ms`; in application order.
  - `series_of(counted: Sequence[Carry], gap_ms: int) -> tuple[int, ...]`: a carry applied more than `gap_ms` after the latest end of every carry before it opens a series.
  - `quarter_of(rule, x: float, y: float) -> tuple[str, tuple[str, ...]]`: the quarter whose direction is nearest; within `band_yards` of the centre every other quarter is on the line; otherwise each adjacent quarter whose shared arm is nearer than `band_yards`.
  - `pickup_of(rule, carry: Carry, positions: Sequence[Position]) -> Pickup | None`: the carrier's earliest position from the application to `pickup_within_ms` after it, inclusive.

The unit tests build their own rule: the room centred on the origin, its quarters facing the
diagonals, so that the X's arms lie on the axes and every distance to an arm is exact.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_eggs.py`:

```python
# ABOUTME: One pull's eggs judged from events built by hand: carries, series, pickups, quarters.
# ABOUTME: Then hatches, the matching, every outcome and cause, each threshold below, at, above.

from typing import Any

import pytest

from wowperf.lab.egg_rules import EggRule, Quarter
from wowperf.lab.eggs import (
    Carry,
    Pickup,
    carries,
    pickup_of,
    quarter_of,
    series_of,
    stage_one,
)
from wowperf.lab.falls import Position
from wowperf.lab.reach import PhaseWindow

SHELL, HATCH, CONTACT, WAVE, VENOM = 1307612, 1301268, 1307635, 1292403, 1297338

RULE = EggRule(
    encounter_id=3492, shell=SHELL, hatch=HATCH, contact=CONTACT, wave=WAVE, venom=VENOM,
    viper=261915, hatch_group_ms=30, hatch_min_players=2, hatch_match_ms=120,
    death_near_ms=300, dead_carrier_ms=1_600, cause_before_ms=600, cause_after_ms=60,
    hit_before_ms=350, hit_after_ms=250, pickup_within_ms=1_500, series_gap_ms=35_000,
    centre_x=0.0, centre_y=0.0, band_yards=3.0, calibrated="by hand",
    quarters=(
        Quarter(name="haut", toward_deg=45, planned=2),
        Quarter(name="gauche", toward_deg=135, planned=1),
        Quarter(name="bas", toward_deg=225, planned=4),
        Quarter(name="droite", toward_deg=315, planned=1),
    ),
    plan_difficulty=5,
)
"""A room centred on the origin whose quarters face the diagonals, so that the X's arms lie
on the axes and a distance to an arm is exact: the arm between haut and droite is +x."""

STAGE = PhaseWindow(
    phase_id=1, name="Stage One", is_intermission=False, start_ms=100_000, end_ms=300_000
)
WINDOWS = (
    STAGE,
    PhaseWindow(phase_id=2, name="Stage Two", is_intermission=False, start_ms=300_000,
                end_ms=350_000),
    PhaseWindow(phase_id=1, name="Stage One", is_intermission=False, start_ms=350_000,
                end_ms=400_000),
)
END = 400_000
"""The pull's end, report-relative."""

Event = dict[str, Any]


def debuff(ability: int, target: int, at: int, kind: str = "applydebuff") -> Event:
    return {"timestamp": at, "type": kind, "sourceID": 701, "targetID": target,
            "abilityGameID": ability, "fight": 30}


def shell(target: int, applied: int, removed: int | None) -> list[Event]:
    """A carry: the shell applied on `target`, and removed unless `removed` is None."""
    events = [debuff(SHELL, target, applied)]
    if removed is not None:
        events.append(debuff(SHELL, target, removed, "removedebuff"))
    return events


# --- Part one: the carry, the series, the pickup, the quarter


def test_stage_one_is_the_pull_s_first_window_in_the_first_phase() -> None:
    assert stage_one(WINDOWS) == STAGE
    assert stage_one(WINDOWS[1:2]) is None
    assert stage_one(()) is None


def test_an_intermission_numbered_one_is_not_stage_one() -> None:
    pause = STAGE.model_copy(update={"is_intermission": True})

    assert stage_one((pause, *WINDOWS[1:])) == WINDOWS[2]


def test_a_carry_runs_from_the_shell_s_application_to_its_removal() -> None:
    found = carries(RULE, shell(11, 110_000, 120_000), STAGE, END, END)

    assert found == (Carry(carrier_id=11, applied_ms=110_000, end_ms=120_000),)


def test_a_shell_never_removed_is_held_to_the_pull_s_end() -> None:
    found = carries(RULE, shell(11, 110_000, None), STAGE, END, END)

    assert found == (Carry(carrier_id=11, applied_ms=110_000, end_ms=END),)


def test_a_second_application_on_a_carrier_opens_no_second_carry() -> None:
    events = [*shell(11, 110_000, 120_000), debuff(SHELL, 11, 115_000)]

    assert carries(RULE, events, STAGE, END, END) == (
        Carry(carrier_id=11, applied_ms=110_000, end_ms=120_000),
    )


def test_a_refresh_or_a_stack_of_the_shell_is_no_carry() -> None:
    events = [
        *shell(11, 110_000, 120_000),
        debuff(SHELL, 12, 112_000, "refreshdebuff"),
        debuff(SHELL, 12, 113_000, "applydebuffstack"),
    ]

    assert [carry.carrier_id for carry in carries(RULE, events, STAGE, END, END)] == [11]


@pytest.mark.parametrize(
    ("applied", "counts"),
    [(99_999, False), (100_000, True), (299_999, True), (300_000, False), (360_000, False)],
    ids=["before stage one", "at its opening", "just before its close", "at its close",
         "in stage one again"],
)
def test_a_carry_counts_when_applied_inside_the_first_stage_one(
    applied: int, counts: bool
) -> None:
    found = carries(RULE, shell(11, applied, applied + 5_000), STAGE, END, END)

    assert bool(found) is counts


@pytest.mark.parametrize(
    ("cut", "counts"), [(149_999, False), (150_000, True), (150_001, True)],
    ids=["loss just before", "loss at the application", "loss just after"],
)
def test_a_carry_counts_when_applied_no_later_than_the_loss(cut: int, counts: bool) -> None:
    found = carries(RULE, shell(11, 150_000, 155_000), STAGE, END, cut)

    assert bool(found) is counts


def test_carries_are_listed_in_the_order_applied() -> None:
    events = [*shell(12, 130_000, 140_000), *shell(11, 110_000, 150_000)]

    assert [carry.carrier_id for carry in carries(RULE, events, STAGE, END, END)] == [11, 12]


def carry(applied: int, end: int, carrier: int = 11) -> Carry:
    return Carry(carrier_id=carrier, applied_ms=applied, end_ms=end)


@pytest.mark.parametrize(
    ("second", "series"),
    [(154_999, 1), (155_000, 1), (155_001, 2)],
    ids=["gap under 35 s", "gap of exactly 35 s", "gap over 35 s"],
)
def test_a_shell_more_than_the_gap_after_the_last_one_held_opens_a_series(
    second: int, series: int
) -> None:
    assert series_of((carry(110_000, 120_000), carry(second, second + 5_000)), 35_000) == (
        1, series,
    )


def test_the_gap_runs_from_the_latest_end_of_any_shell_before() -> None:
    """The second carry ends after the third, so the fourth's gap is read from the second's
    end: 36 s after the third's end, but 34 s after the second's."""
    counted = (
        carry(110_000, 115_000), carry(112_000, 140_000, 12), carry(113_000, 138_000, 13),
        carry(174_000, 180_000),
    )

    assert series_of(counted, 35_000) == (1, 1, 1, 1)


def test_a_shell_applied_while_another_is_held_is_in_its_series() -> None:
    assert series_of((carry(110_000, 200_000), carry(190_000, 195_000, 12)), 35_000) == (1, 1)


def test_a_third_series_opens_after_a_second_gap() -> None:
    counted = (carry(110_000, 120_000), carry(160_000, 170_000), carry(210_000, 220_000))

    assert series_of(counted, 35_000) == (1, 2, 3)


def place(actor: int, at: int, x_yards: float, y_yards: float) -> Position:
    return Position(actor_id=actor, ts=at, x=round(x_yards * 100), y=round(y_yards * 100))


@pytest.mark.parametrize(
    ("at", "found"),
    [(109_999, False), (110_000, True), (111_500, True), (111_501, False)],
    ids=["before the application", "at it", "at the window's close", "after it"],
)
def test_a_pickup_is_the_carrier_s_first_position_within_the_window(at: int, found: bool) -> None:
    pickup = pickup_of(RULE, carry(110_000, 120_000), (place(11, at, 10, 2),))

    assert (pickup is not None) is found


def test_a_pickup_reads_the_earliest_position_of_the_carrier_alone() -> None:
    positions = (
        place(12, 110_100, -10, -10), place(11, 110_900, 10, -10), place(11, 110_400, 10, 10),
    )

    assert pickup_of(RULE, carry(110_000, 120_000), positions) == Pickup(
        ms=110_400, x=10.0, y=10.0, quarter="haut", also=()
    )


def test_a_pickup_s_position_is_read_in_yards() -> None:
    pickup = pickup_of(RULE, carry(110_000, 120_000), (Position(actor_id=11, ts=110_000,
                                                                x=-1_234, y=567),))

    assert pickup is not None
    assert (pickup.x, pickup.y) == (-12.34, 5.67)


@pytest.mark.parametrize(
    ("x", "y", "quarter"),
    [(10, 10, "haut"), (-10, 10, "gauche"), (-10, -10, "bas"), (10, -10, "droite")],
)
def test_a_pickup_falls_in_the_quarter_its_angle_faces(x: float, y: float, quarter: str) -> None:
    assert quarter_of(RULE, x, y) == (quarter, ())


@pytest.mark.parametrize(
    ("y", "also"),
    [(2.99, ("droite",)), (3.0, ()), (3.01, ())],
    ids=["inside the band", "at the band", "outside it"],
)
def test_a_pickup_within_the_band_of_an_arm_is_on_the_line_with_the_next_quarter(
    y: float, also: tuple[str, ...]
) -> None:
    assert quarter_of(RULE, 20, y) == ("haut", also)


def test_a_pickup_beside_an_arm_on_the_other_side_is_on_the_line_with_this_one() -> None:
    assert quarter_of(RULE, 20, -2.99) == ("droite", ("haut",))


@pytest.mark.parametrize(
    ("x", "also"),
    [(2.99, ("gauche", "bas", "droite")), (3.0, ("droite",))],
    ids=["inside the band of the centre", "at it"],
)
def test_a_pickup_at_the_centre_is_on_the_line_with_every_other_quarter(
    x: float, also: tuple[str, ...]
) -> None:
    """At (3, 0) the point is no longer at the centre but lies on the arm between haut and
    droite: the quarter listed first takes it, and the other is on the line."""
    assert quarter_of(RULE, x, 0) == ("haut", also)


def test_the_quarters_are_read_around_the_room_s_centre() -> None:
    moved = RULE.model_copy(update={"centre_x": -0.1, "centre_y": 1552.9})

    assert quarter_of(moved, -10.1, 1542.9) == ("bas", ())
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_eggs.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'wowperf.lab.eggs'`.

- [ ] **Step 3: Write the module's first part**

Create `src/wowperf/lab/eggs.py`:

```python
# ABOUTME: A boss's eggs in one pull: each carry of the shell, its series, pickup and quarter,
# ABOUTME: each hatch matched to a carry or left on the ground, and the cause of each egg lost.

import math
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab.egg_rules import EggRule
from wowperf.lab.falls import Position
from wowperf.lab.reach import PhaseWindow

Event = Mapping[str, Any]

STAGE_ONE = 1
"""The phase the eggs are read in, by its id in the log: the first (design
`2026-12-22-lab-eggs-design.md` section 6.1). The `stage_one_arrivals` view reads the same."""

REMOVAL = "removedebuff"


class Carry(Frozen):
    """One application of the shell on one player, to its removal, report-relative. A shell
    the log never removes is held to the pull's end."""

    carrier_id: int
    applied_ms: int
    end_ms: int


class Pickup(Frozen):
    """Where a carry began: the carrier's position, in yards in the log's frame, its quarter,
    and the neighbouring quarters it is on the line with (design section 6.4)."""

    ms: int
    x: float
    y: float
    quarter: str
    also: tuple[str, ...]


def _at(event: Event) -> int:
    return int(event["timestamp"])


def _of(debuffs: Iterable[Event], ability: int) -> list[Event]:
    """The events of one ability, in time order; events at one instant keep their order."""
    return sorted((event for event in debuffs if event.get("abilityGameID") == ability), key=_at)


def stage_one(windows: Sequence[PhaseWindow]) -> PhaseWindow | None:
    """The pull's first window in the first phase, or None where the log names none. A wipe the
    log sends back to Stage One opens it again later; only the first window counts."""
    return next(
        (
            window
            for window in windows
            if window.phase_id == STAGE_ONE and not window.is_intermission
        ),
        None,
    )


def carries(
    rule: EggRule, debuffs: Iterable[Event], stage: PhaseWindow, end_ms: int, cut_ms: int
) -> tuple[Carry, ...]:
    """Every carry that counts, in the order applied: the shell applied on a player inside
    Stage One and no later than `cut_ms`, the pull's loss, held to its removal or to
    `end_ms`. A second application on a player already holding the shell opens nothing."""
    held: dict[int, int] = {}
    found: list[Carry] = []
    for event in _of(debuffs, rule.shell):
        target = int(event["targetID"])
        if event.get("type") == "applydebuff" and target not in held:
            held[target] = _at(event)
        elif event.get("type") == REMOVAL and target in held:
            found.append(Carry(carrier_id=target, applied_ms=held.pop(target), end_ms=_at(event)))
    found += [
        Carry(carrier_id=target, applied_ms=applied, end_ms=end_ms)
        for target, applied in held.items()
    ]
    return tuple(
        sorted(
            (
                carry
                for carry in found
                if stage.start_ms <= carry.applied_ms < stage.end_ms
                and carry.applied_ms <= cut_ms
            ),
            key=lambda carry: (carry.applied_ms, carry.carrier_id),
        )
    )


def series_of(counted: Sequence[Carry], gap_ms: int) -> tuple[int, ...]:
    """Each carry's series, the carries in the order applied: the first opens series 1, and a
    shell applied more than `gap_ms` after the last moment any shell was held opens the next."""
    numbers: list[int] = []
    held_until: int | None = None
    for carry in counted:
        if held_until is None:
            numbers.append(1)
        elif carry.applied_ms - held_until > gap_ms:
            numbers.append(numbers[-1] + 1)
        else:
            numbers.append(numbers[-1])
        held_until = carry.end_ms if held_until is None else max(held_until, carry.end_ms)
    return tuple(numbers)


def _turn(a: float, b: float) -> float:
    """The angle from `b` to `a`, in degrees, folded into [-180, 180)."""
    return (a - b + 180) % 360 - 180


def quarter_of(rule: EggRule, x: float, y: float) -> tuple[str, tuple[str, ...]]:
    """The quarter a point in yards falls in, by its angle around the centre, and the
    neighbouring quarters it is on the line with: within the band of the arm of the X between
    them, or of the centre, where it is on the line with all three others. A point exactly on
    an arm falls in the quarter listed first in the file."""
    dx, dy = x - rule.centre_x, y - rule.centre_y
    angle = math.degrees(math.atan2(dy, dx))
    home = min(rule.quarters, key=lambda quarter: abs(_turn(angle, quarter.toward_deg)))
    others = [quarter for quarter in rule.quarters if quarter is not home]
    if math.hypot(dx, dy) < rule.band_yards:
        return home.name, tuple(quarter.name for quarter in others)
    also: list[str] = []
    for quarter in others:
        turn = _turn(quarter.toward_deg, home.toward_deg)
        if not math.isclose(abs(turn), 90):
            continue
        arm = math.radians(home.toward_deg + turn / 2)
        if abs(dx * math.sin(arm) - dy * math.cos(arm)) < rule.band_yards:
            also.append(quarter.name)
    return home.name, tuple(also)


def pickup_of(rule: EggRule, carry: Carry, positions: Sequence[Position]) -> Pickup | None:
    """The carrier's first position at or after the application, within the rule's window,
    with its quarter; None where the log places them nowhere in it."""
    found = min(
        (
            position
            for position in positions
            if position.actor_id == carry.carrier_id
            and 0 <= position.ts - carry.applied_ms <= rule.pickup_within_ms
        ),
        key=lambda position: position.ts,
        default=None,
    )
    if found is None:
        return None
    x, y = found.x / 100, found.y / 100
    quarter, also = quarter_of(rule, x, y)
    return Pickup(ms=found.ts, x=x, y=y, quarter=quarter, also=also)
```

- [ ] **Step 4: Run green**

Run: `uv run pytest tests/lab/test_eggs.py -q`
Expected: every test passes.

- [ ] **Step 5: Lint, type-check**

Run: `uv run ruff check .` then `uv run mypy`
Expected: clean. (`_of` and `REMOVAL` are used by `carries`; nothing is left unused.)

- [ ] **Step 6: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task4.txt`:

```
Read each carry of an egg, its series, pickup and quarter

A carry is one application of the shell on one player, read in the
pull's first Stage One up to its loss. Series split where a shell comes
more than the entry's gap after every earlier one ended. The pickup is
the carrier's first position after the shell, placed in the quarter the
room's X gives it, or on the line with its neighbour.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/eggs.py tests/lab/test_eggs.py
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task4.txt
```

---
### Task 5: The judgement, part two: hatches, outcomes, causes, ground eggs, and the load

**Files:**
- Modify: `src/wowperf/lab/eggs.py`
- Modify: `src/wowperf/lab/judge.py` (imports, `egg_rows`, `judge_pull`)
- Test: `tests/lab/test_eggs.py`; `tests/lab/fixture.py` (`LabApi(casts=…, hits=…)`); `tests/lab/test_eggs_stored.py`

**Interfaces:**
- Consumes: Task 4's names; `positions_of`, `phase_windows`; `pull.events[PLAYER_DEBUFFS_QUERY]`, `[DAMAGE_TAKEN_POSITIONS_QUERY]`, `[DEATHS_QUERY]`, `[CASTS_QUERY]`; the `eggs` table (Task 3).
- Produces (in `wowperf.lab.eggs`):
  - `EggOutcome(StrEnum)`: `DELIVERED = "delivered"`, `HATCHED = "hatched"`, `CARRIER_DIED = "carrier_died"`, `AFTER_LOSS = "after_loss"`, `GROUND = "ground"`.
  - `EggCause(StrEnum)`: `CONTACT = "contact"`, `WAVE = "wave"`, `VENOM = "venom"`, `DEATH = "death"`, `UNKNOWN = "unknown"`.
  - `CauseRead(StrEnum)`: `DEBUFF = "debuff"`, `KILLING_BLOW = "killing_blow"`, `HIT = "hit"`.
  - `Egg(series: int, carrier_id: int | None, applied_ms: int | None, pickup: Pickup | None, end_ms: int, outcome: EggOutcome, cause: EggCause | None, cause_read: CauseRead | None)`.
  - `hatches(rule, debuffs: Iterable[Event], stage: PhaseWindow) -> tuple[int, ...]`.
  - `judge_eggs(rule, debuffs, hits, deaths, positions, windows, end_ms, cut_ms) -> tuple[Egg, ...]`: the carries in application order, then the ground eggs in time order.
  - `judge.egg_rows(pull: PullStreams, rule: EggRule | None, cut_ms: int, key: Row) -> list[Row]`; `judge_pull(...)["eggs"]`.
  - `tests.lab.fixture.LabApi(..., casts: list[dict[str, Any]] | None = None, hits: list[dict[str, Any]] | None = None)`; `tests.lab.test_eggs_stored.EGG_CASTS`.

The matching, in the order of the carries' ends (design §6.5): a free hatch within
`hatch_match_ms` of the end, the nearest; failing that, for a carrier dead within `death_near_ms`
of the end, the first free hatch after the end up to `dead_carrier_ms`; failing that, for a carry
with a cause's debuff in its window, the nearest hatch within `hatch_match_ms` already taken. The
outcome: a carry ending after the loss is `after_loss` and is judged no further; else `hatched`
with a hatch, `carrier_died` with a death near its end, `delivered` otherwise. The cause, for a
hatched or carrier-died egg: a cause's debuff on the carrier from `cause_before_ms` before the end
to `cause_after_ms` after (contact, then wave, then venom); else the carrier's killing blow within
`death_near_ms` when it is a cause's; else a cause's hit from `hit_before_ms` before the end to
`hit_after_ms` after; else `death` when the carrier died near the end; else `unknown`. A hatch no
carry took, at or before the loss, is an egg on the ground, in the series of the latest carry
applied at or before it, or series 1.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_eggs.py`, replace the import block (from `from typing import Any` to `from wowperf.lab.reach import PhaseWindow`) with:

```python
from typing import Any

import pytest

from wowperf.lab.egg_rules import EggRule, Quarter
from wowperf.lab.eggs import (
    Carry,
    CauseRead,
    Egg,
    EggCause,
    EggOutcome,
    Pickup,
    carries,
    hatches,
    judge_eggs,
    pickup_of,
    quarter_of,
    series_of,
    stage_one,
)
from wowperf.lab.falls import Position
from wowperf.lab.reach import PhaseWindow
```

and append:

```python


# --- Part two: the hatch, the matching, the outcome, the cause, the ground egg


def hatch(at: int, *targets: int) -> list[Event]:
    """An egg hatching: the membrane applied on each of `targets` at one instant."""
    return [debuff(HATCH, target, at) for target in targets]


def death(target: int, at: int, blow: int = 900) -> Event:
    return {"timestamp": at, "type": "death", "sourceID": -1, "targetID": target,
            "killingAbilityGameID": blow}


def hit(ability: int, target: int, at: int) -> Event:
    return {"timestamp": at, "type": "damage", "sourceID": 701, "targetID": target,
            "abilityGameID": ability, "amount": 1_000}


def judged(
    events: list[Event],
    *,
    hits: list[Event] | None = None,
    deaths: list[Event] | None = None,
    positions: tuple[Position, ...] = (),
    cut: int = END,
) -> tuple[Egg, ...]:
    return judge_eggs(RULE, events, hits or [], deaths or [], positions, WINDOWS, END, cut)


def outcomes(eggs: tuple[Egg, ...]) -> list[tuple[int | None, EggOutcome, EggCause | None,
                                                  CauseRead | None]]:
    return [(egg.carrier_id, egg.outcome, egg.cause, egg.cause_read) for egg in eggs]


def test_a_pull_whose_log_names_no_phase_has_no_eggs() -> None:
    events = shell(11, 110_000, 120_000)

    assert judge_eggs(RULE, events, [], [], (), (), END, END) == ()


def test_a_hatch_is_an_instant_two_players_take_the_membrane_at() -> None:
    assert hatches(RULE, hatch(150_000, 11, 12), STAGE) == (150_000,)


def test_one_player_taking_the_membrane_alone_opens_no_hatch() -> None:
    assert hatches(RULE, hatch(150_000, 11), STAGE) == ()


def test_one_player_taking_the_membrane_twice_at_one_instant_opens_no_hatch() -> None:
    assert hatches(RULE, hatch(150_000, 11, 11), STAGE) == ()


@pytest.mark.parametrize(
    ("later", "found"),
    [(150_029, (150_000,)), (150_030, (150_000,)), (150_031, (150_000, 150_031))],
    ids=["within the grouping", "at it", "beyond it"],
)
def test_events_within_the_grouping_of_a_hatch_s_first_are_the_same_hatch(
    later: int, found: tuple[int, ...]
) -> None:
    events = [*hatch(150_000, 11, 12), *hatch(later, 13, 14)]

    assert hatches(RULE, events, STAGE) == found


def test_a_group_s_window_runs_from_its_first_event_not_its_latest() -> None:
    events = [*hatch(150_000, 11, 12), *hatch(150_020, 13), *hatch(150_040, 14, 15)]

    assert hatches(RULE, events, STAGE) == (150_000, 150_040)


def test_a_lone_membrane_beyond_a_group_joins_nothing_and_opens_nothing() -> None:
    events = [*hatch(150_000, 11, 12), *hatch(150_050, 13), *hatch(150_070, 14, 15)]

    assert hatches(RULE, events, STAGE) == (150_000, 150_070)


def test_a_removal_of_the_membrane_is_no_hatch_and_a_refresh_or_stack_is() -> None:
    events = [
        debuff(HATCH, 11, 150_000, "removedebuff"), debuff(HATCH, 12, 150_000, "removedebuff"),
        debuff(HATCH, 11, 160_000, "refreshdebuff"), debuff(HATCH, 12, 160_000, "applydebuffstack"),
    ]

    assert hatches(RULE, events, STAGE) == (160_000,)


def test_a_hatch_outside_the_first_stage_one_is_not_read() -> None:
    events = [*hatch(99_000, 11, 12), *hatch(300_000, 11, 12), *hatch(360_000, 11, 12)]

    assert hatches(RULE, events, STAGE) == ()


def test_a_shell_removed_with_no_hatch_and_no_death_is_delivered() -> None:
    assert outcomes(judged(shell(11, 110_000, 120_000))) == [
        (11, EggOutcome.DELIVERED, None, None)
    ]


@pytest.mark.parametrize(
    ("at", "outcome"),
    [
        (119_880, EggOutcome.HATCHED), (119_879, EggOutcome.DELIVERED),
        (120_120, EggOutcome.HATCHED), (120_121, EggOutcome.DELIVERED),
    ],
    ids=["0.12 s before", "just over it before", "0.12 s after", "just over it after"],
)
def test_a_carry_takes_a_hatch_within_the_matching_window_of_its_end(
    at: int, outcome: EggOutcome
) -> None:
    eggs = judged([*shell(11, 110_000, 120_000), *hatch(at, 12, 13)])

    assert eggs[0].outcome is outcome


def test_a_carry_takes_the_nearest_free_hatch() -> None:
    events = [*shell(11, 110_000, 120_000), *hatch(119_950, 12, 13), *hatch(120_010, 12, 13)]
    eggs = judged(events)

    assert [(egg.outcome, egg.end_ms) for egg in eggs] == [
        (EggOutcome.HATCHED, 120_000), (EggOutcome.GROUND, 119_950)
    ]


def test_carries_are_matched_in_the_order_of_their_ends() -> None:
    """Both ends are near the one hatch: the carry that ended first takes it, and the other,
    with no cause's debuff, is delivered."""
    events = [
        *shell(11, 110_000, 120_100), *shell(12, 105_000, 120_050), *hatch(120_080, 13, 14),
    ]

    assert outcomes(judged(events)) == [
        (12, EggOutcome.HATCHED, EggCause.UNKNOWN, None),
        (11, EggOutcome.DELIVERED, None, None),
    ]


@pytest.mark.parametrize(
    ("died", "matched"),
    [(119_700, True), (119_699, False), (120_300, True), (120_301, False)],
    ids=["0.3 s before the end", "just over it before", "0.3 s after", "just over it after"],
)
def test_a_carrier_dead_near_the_end_takes_a_later_free_hatch(died: int, matched: bool) -> None:
    eggs = judged([*shell(11, 110_000, 120_000), *hatch(121_000, 12, 13)],
                  deaths=[death(11, died)])

    assert (eggs[0].outcome is EggOutcome.HATCHED) is matched


@pytest.mark.parametrize(
    ("at", "matched"),
    [(119_879, False), (120_121, True), (121_600, True), (121_601, False)],
    ids=["before the end", "just past the matching window", "1.6 s after", "just over it"],
)
def test_a_dead_carrier_s_hatch_is_read_up_to_the_window_after_the_end(
    at: int, matched: bool
) -> None:
    """Each hatch lies beyond the 0.12 s the first rule reads, so the dead carrier's rule
    alone can take it: after the end, up to 1.6 s after."""
    eggs = judged([*shell(11, 110_000, 120_000), *hatch(at, 12, 13)],
                  deaths=[death(11, 120_100)])

    assert (eggs[0].outcome is EggOutcome.HATCHED) is matched


def test_a_carrier_dead_near_the_end_with_no_hatch_is_carrier_died() -> None:
    eggs = judged(shell(11, 110_000, 120_000), deaths=[death(11, 120_000)])

    assert outcomes(eggs) == [(11, EggOutcome.CARRIER_DIED, EggCause.DEATH, None)]


def test_a_carrier_dead_far_from_the_end_with_no_hatch_is_delivered() -> None:
    eggs = judged(shell(11, 110_000, 120_000), deaths=[death(11, 125_000)])

    assert outcomes(eggs) == [(11, EggOutcome.DELIVERED, None, None)]


def test_another_player_s_death_is_not_the_carrier_s() -> None:
    eggs = judged(shell(11, 110_000, 120_000), deaths=[death(12, 120_000)])

    assert outcomes(eggs) == [(11, EggOutcome.DELIVERED, None, None)]


def test_two_eggs_broken_together_share_one_hatch_when_a_cause_landed_on_each() -> None:
    events = [
        *shell(11, 110_000, 120_000), *shell(12, 111_000, 120_010), *hatch(120_050, 13, 14),
        debuff(WAVE, 11, 119_990), debuff(WAVE, 12, 120_000),
    ]

    assert outcomes(judged(events)) == [
        (11, EggOutcome.HATCHED, EggCause.WAVE, CauseRead.DEBUFF),
        (12, EggOutcome.HATCHED, EggCause.WAVE, CauseRead.DEBUFF),
    ]


def test_without_a_cause_s_debuff_a_hatch_already_taken_is_not_shared() -> None:
    events = [
        *shell(11, 110_000, 120_000), *shell(12, 111_000, 120_010), *hatch(120_050, 13, 14),
        debuff(WAVE, 11, 119_990),
    ]

    assert outcomes(judged(events)) == [
        (11, EggOutcome.HATCHED, EggCause.WAVE, CauseRead.DEBUFF),
        (12, EggOutcome.DELIVERED, None, None),
    ]


def test_a_hatch_no_carry_took_is_an_egg_on_the_ground_in_the_series_of_its_time() -> None:
    events = [
        *shell(11, 110_000, 120_000), *shell(11, 170_000, 175_000), *hatch(140_000, 12, 13),
        *hatch(180_000, 12, 13), *hatch(105_000, 12, 13),
    ]
    ground = [(egg.series, egg.end_ms) for egg in judged(events) if egg.carrier_id is None]

    assert ground == [(1, 105_000), (1, 140_000), (2, 180_000)]


def test_a_ground_egg_has_no_carrier_no_pickup_and_no_cause() -> None:
    (egg,) = judged(hatch(140_000, 12, 13))

    assert egg == Egg(
        series=1, carrier_id=None, applied_ms=None, pickup=None, end_ms=140_000,
        outcome=EggOutcome.GROUND, cause=None, cause_read=None,
    )


@pytest.mark.parametrize(
    ("cut", "ground"), [(139_999, 0), (140_000, 1)],
    ids=["loss just before the hatch", "loss at it"],
)
def test_an_egg_on_the_ground_counts_up_to_the_loss(cut: int, ground: int) -> None:
    assert len(judged(hatch(140_000, 12, 13), cut=cut)) == ground


@pytest.mark.parametrize(
    ("cut", "outcome"),
    [(119_999, EggOutcome.AFTER_LOSS), (120_000, EggOutcome.HATCHED)],
    ids=["ended after the loss", "ended at it"],
)
def test_a_carry_ending_after_the_loss_is_judged_no_further(
    cut: int, outcome: EggOutcome
) -> None:
    eggs = judged([*shell(11, 110_000, 120_000), *hatch(120_000, 12, 13)], cut=cut)

    assert eggs[0].outcome is outcome
    assert [egg.outcome for egg in eggs[1:]] == []


def test_a_carry_after_the_loss_takes_no_hatch_and_has_no_cause() -> None:
    events = [*shell(11, 110_000, 120_000), *hatch(119_000, 12, 13), debuff(CONTACT, 11, 119_900)]

    assert outcomes(judged(events, cut=119_500)) == [
        (11, EggOutcome.AFTER_LOSS, None, None), (None, EggOutcome.GROUND, None, None)
    ]


def test_a_shell_never_removed_on_a_lost_pull_is_after_the_loss() -> None:
    assert outcomes(judged(shell(11, 110_000, None), cut=200_000)) == [
        (11, EggOutcome.AFTER_LOSS, None, None)
    ]


def test_a_shell_never_removed_on_a_pull_that_was_not_lost_is_judged_at_its_end() -> None:
    assert outcomes(judged(shell(11, 110_000, None))) == [(11, EggOutcome.DELIVERED, None, None)]


def lost(*extra: Event, deaths: list[Event] | None = None,
         hits: list[Event] | None = None) -> tuple[EggCause | None, CauseRead | None]:
    """The cause of one egg hatched at its carry's end, 120 000, with `extra` events."""
    eggs = judged([*shell(11, 110_000, 120_000), *hatch(120_000, 12, 13), *extra],
                  deaths=deaths, hits=hits)
    return eggs[0].cause, eggs[0].cause_read


@pytest.mark.parametrize(
    ("ability", "cause"),
    [(CONTACT, EggCause.CONTACT), (WAVE, EggCause.WAVE), (VENOM, EggCause.VENOM)],
)
def test_a_cause_s_debuff_on_the_carrier_names_the_cause(ability: int, cause: EggCause) -> None:
    assert lost(debuff(ability, 11, 119_800)) == (cause, CauseRead.DEBUFF)


PRECEDENCE = [
    (WAVE, VENOM, EggCause.WAVE),
    (CONTACT, WAVE, EggCause.CONTACT),
    (CONTACT, VENOM, EggCause.CONTACT),
]
PRECEDENCE_IDS = ["wave before venom", "contact before wave", "contact before venom"]


@pytest.mark.parametrize(("higher", "lower", "cause"), PRECEDENCE, ids=PRECEDENCE_IDS)
def test_a_cause_s_debuff_outranks_a_lower_one_landing_later_and_nearer_the_end(
    higher: int, lower: int, cause: EggCause
) -> None:
    """The higher cause lands 0.5 s before the end, the lower one 0.05 s after it: the order
    of the causes names the egg's, not which landed last or nearest the end."""
    assert lost(debuff(higher, 11, 119_500), debuff(lower, 11, 120_050)) == (
        cause, CauseRead.DEBUFF
    )


@pytest.mark.parametrize(
    ("at", "read"),
    [(119_399, False), (119_400, True), (120_060, True), (120_061, False)],
    ids=["over 0.6 s before", "0.6 s before", "0.06 s after", "over 0.06 s after"],
)
def test_a_cause_s_debuff_is_read_from_before_to_just_after_the_end(at: int, read: bool) -> None:
    assert lost(debuff(CONTACT, 11, at)) == (
        (EggCause.CONTACT, CauseRead.DEBUFF) if read else (EggCause.UNKNOWN, None)
    )


def test_a_cause_s_removal_or_its_landing_on_another_player_names_no_cause() -> None:
    assert lost(debuff(CONTACT, 11, 119_800, "removedebuff"), debuff(CONTACT, 12, 119_800)) == (
        EggCause.UNKNOWN, None
    )


def test_a_refreshed_cause_s_debuff_names_the_cause() -> None:
    assert lost(debuff(VENOM, 11, 119_800, "refreshdebuff")) == (EggCause.VENOM, CauseRead.DEBUFF)


@pytest.mark.parametrize(
    ("blow", "cause"),
    [(CONTACT, EggCause.CONTACT), (WAVE, EggCause.WAVE), (VENOM, EggCause.VENOM)],
)
def test_failing_a_debuff_the_carrier_s_killing_blow_names_the_cause(
    blow: int, cause: EggCause
) -> None:
    assert lost(deaths=[death(11, 120_100, blow)]) == (cause, CauseRead.KILLING_BLOW)


def test_a_debuff_comes_before_the_killing_blow() -> None:
    assert lost(debuff(VENOM, 11, 119_800), deaths=[death(11, 120_100, WAVE)]) == (
        EggCause.VENOM, CauseRead.DEBUFF
    )


@pytest.mark.parametrize(
    ("ability", "cause"),
    [(CONTACT, EggCause.CONTACT), (WAVE, EggCause.WAVE), (VENOM, EggCause.VENOM)],
)
def test_failing_both_a_hit_of_a_cause_names_it(ability: int, cause: EggCause) -> None:
    assert lost(hits=[hit(ability, 11, 119_900)]) == (cause, CauseRead.HIT)


@pytest.mark.parametrize(("higher", "lower", "cause"), PRECEDENCE, ids=PRECEDENCE_IDS)
def test_a_cause_s_hit_outranks_a_lower_one_landing_later_and_nearer_the_end(
    higher: int, lower: int, cause: EggCause
) -> None:
    """The higher cause strikes 0.3 s before the end, the lower one 0.2 s after it."""
    assert lost(hits=[hit(higher, 11, 119_700), hit(lower, 11, 120_200)]) == (
        cause, CauseRead.HIT
    )


@pytest.mark.parametrize(
    ("at", "read"),
    [(119_649, False), (119_650, True), (120_250, True), (120_251, False)],
    ids=["over 0.35 s before", "0.35 s before", "0.25 s after", "over 0.25 s after"],
)
def test_a_hit_is_read_from_before_to_after_the_end(at: int, read: bool) -> None:
    assert lost(hits=[hit(WAVE, 11, at)]) == (
        (EggCause.WAVE, CauseRead.HIT) if read else (EggCause.UNKNOWN, None)
    )


def test_a_killing_blow_comes_before_a_hit_landing_later_and_nearer_the_end() -> None:
    """The killing blow lands 0.2 s before the end, a hit of another cause 0.2 s after it."""
    assert lost(deaths=[death(11, 119_800, CONTACT)], hits=[hit(WAVE, 11, 120_200)]) == (
        EggCause.CONTACT, CauseRead.KILLING_BLOW
    )


def test_a_killing_blow_of_another_ability_falls_through_to_the_hits_then_the_death() -> None:
    assert lost(deaths=[death(11, 120_100)], hits=[hit(VENOM, 11, 119_900)]) == (
        EggCause.VENOM, CauseRead.HIT
    )
    assert lost(deaths=[death(11, 120_100)]) == (EggCause.DEATH, None)


def test_a_killing_blow_far_from_the_end_is_not_read() -> None:
    assert lost(deaths=[death(11, 120_301, CONTACT)]) == (EggCause.UNKNOWN, None)


def test_a_dead_carrier_s_egg_reads_the_same_chain() -> None:
    eggs = judged([*shell(11, 110_000, 120_000), debuff(VENOM, 11, 119_900)],
                  deaths=[death(11, 120_000)])

    assert outcomes(eggs) == [(11, EggOutcome.CARRIER_DIED, EggCause.VENOM, CauseRead.DEBUFF)]


def test_an_egg_keeps_its_series_its_application_and_its_pickup() -> None:
    eggs = judged(
        [*shell(11, 110_000, 120_000), *shell(12, 160_000, 170_000)],
        positions=(place(11, 110_200, -10, 10),),
    )

    assert [(egg.series, egg.carrier_id, egg.applied_ms, egg.pickup) for egg in eggs] == [
        (1, 11, 110_000, Pickup(ms=110_200, x=-10.0, y=10.0, quarter="gauche", also=())),
        (2, 12, 160_000, None),
    ]
```

In `tests/lab/fixture.py`, `LabApi`: the docstring sentence added in Task 2 becomes `` `debuffs` is the players' debuff stream it answers, none when not given; `casts` and `hits` replace the casts and the hits it logs. ``; add the parameters `casts: list[dict[str, Any]] | None = None,` and `hits: list[dict[str, Any]] | None = None,` after `debuffs`; add `self.casts = CAST_ROWS if casts is None else casts` and `self.hits = HIT_ROWS if hits is None else hits` after `self.debuffs = …`; the `Casts` branch of `_answer` returns `raid_events(self.casts)`, and the `DamageTakenPositions` branch `raid_events(self.hits)`.

In `tests/lab/test_eggs_stored.py`, the imports from `tests` and `wowperf` become:

```python
from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned
from wowperf.lab.egg_rules import load_egg_rules
from wowperf.lab.judge import egg_rows
from wowperf.lab.provision import fetch_pull
from wowperf.lab.store import connect, load_report
```

and append:

```python


# --- The eggs judged at load


EGG_CASTS: list[dict[str, Any]] = [
    *CAST_ROWS,
    # Emberkin, half a second after taking the first shell: 9.9 yd east of the room's
    # centre and 20 yd north of it, in the quarter the shipped entry calls haut.
    {
        "type": "cast", "sourceID": 11, "targetID": -1, "abilityGameID": 900,
        "timestamp": 410_500, "resourceActor": 1, "hitPoints": 700_000,
        "maxHitPoints": 1_000_000, "x": 990, "y": 157_290,
    },
]


def test_each_egg_of_stage_one_is_stored_in_ms_from_the_pull_s_start(tmp_path: Path) -> None:
    rows = stored(
        tmp_path,
        "SELECT series, carrier_id, applied_ms, pickup_ms, pickup_x, pickup_y, quarter, "
        "also_quarters, end_ms, outcome, cause, cause_read FROM eggs WHERE fight_id = 30 "
        "ORDER BY series, end_ms",
        LabApi(debuffs=EGG_DEBUFFS, casts=EGG_CASTS),
    )

    assert rows == [
        (1, 11, 10_000, 10_500, 9.9, 1572.9, "haut", [], 20_000, "hatched", "contact",
         "debuff"),
        (1, 12, 15_000, None, None, None, None, [], 30_000, "delivered", None, None),
        (1, None, None, None, None, None, None, [], 40_000, "ground", None, None),
        (2, 11, 100_000, None, None, None, None, [], 105_000, "delivered", None, None),
    ]


WAVE, VENOM = 1292403, 1297338

COLUMNS = (
    "series", "carrier_id", "applied_ms", "pickup_ms", "pickup_x", "pickup_y", "quarter",
    "also_quarters", "end_ms", "outcome", "cause", "cause_read",
)


def test_egg_rows_store_the_line_the_killing_blow_the_hit_and_the_loss() -> None:
    """Each egg's row, field by field, for the states the fixture's own pull does not reach:
    a pickup on the line keeps the quarter it borders, a lost egg says where its cause was
    read, and an egg still in hand at the loss keeps its carrier with no outcome read."""
    api = LabApi(
        debuffs=[
            # Emberkin's egg, picked up 1.7 yd from the arm between haut and droite: delivered.
            debuff(SHELL, 11, 410_000),
            debuff(SHELL, 11, 420_000, "removedebuff"),
            # Stonewake's egg, its carrier killed by the venom 0.1 s after it ended.
            debuff(SHELL, 12, 430_000),
            debuff(SHELL, 12, 440_000, "removedebuff"),
            # Emberkin's egg, hatched as the tail's wave struck them, the debuff unread.
            debuff(SHELL, 11, 450_000),
            debuff(SHELL, 11, 460_000, "removedebuff"),
            debuff(HATCH, 11, 460_050),
            debuff(HATCH, 12, 460_050),
            # Stonewake's egg, still in hand when the pull is lost at 480 000.
            debuff(SHELL, 12, 470_000),
            debuff(SHELL, 12, 490_000, "removedebuff"),
        ],
        casts=[
            {
                "type": "cast", "sourceID": 11, "targetID": -1, "abilityGameID": 900,
                "timestamp": 410_500, "resourceActor": 1, "hitPoints": 700_000,
                "maxHitPoints": 1_000_000, "x": 1_276, "y": 156_822,
            },
        ],
        deaths=[
            {
                "type": "death", "sourceID": -1, "targetID": 12, "timestamp": 440_100,
                "killerID": 701, "killerInstance": 2, "killingAbilityGameID": VENOM,
            },
        ],
        hits=[
            {
                "type": "damage", "sourceID": 701, "targetID": 11, "abilityGameID": WAVE,
                "amount": 300, "unmitigatedAmount": 300, "absorbed": 0, "hitType": 1,
                "isAoE": False, "timestamp": 460_100,
            },
        ],
    )
    pull = fetch_pull(api.source([]), CODE, 30, eggs=load_egg_rules())

    rows = egg_rows(
        pull, load_egg_rules().rule_for(3492), 480_000, {"report_code": CODE, "fight_id": 30}
    )

    assert [(row["report_code"], row["fight_id"]) for row in rows] == [(CODE, 30)] * 4
    assert [tuple(row[column] for column in COLUMNS) for row in rows] == [
        (1, 11, 10_000, 10_500, 12.76, 1568.22, "haut", ["droite"], 20_000, "delivered",
         None, None),
        (1, 12, 30_000, None, None, None, None, [], 40_000, "carrier_died", "venom",
         "killing_blow"),
        (1, 11, 50_000, None, None, None, None, [], 60_000, "hatched", "wave", "hit"),
        (1, 12, 70_000, None, None, None, None, [], 90_000, "after_loss", None, None),
    ]


def test_a_load_judges_the_eggs_again_from_the_raw_store(tmp_path: Path) -> None:
    store = provisioned(
        tmp_path / "raw", fight_ids=(30,), api=LabApi(debuffs=EGG_DEBUFFS, casts=EGG_CASTS)
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        load_report(con, store, "ours", CODE)
        count = con.execute("SELECT count(*) FROM eggs").fetchall()
    finally:
        con.close()

    assert count == [(4,)]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_eggs.py tests/lab/test_eggs_stored.py -q`
Expected: collection errors, `ImportError: cannot import name 'CauseRead' from 'wowperf.lab.eggs'` on `test_eggs.py` and `ImportError: cannot import name 'egg_rows' from 'wowperf.lab.judge'` on `test_eggs_stored.py`. The second stays until Step 4.

- [ ] **Step 3: Write the module's second part**

In `src/wowperf/lab/eggs.py`:

1. Add `from enum import StrEnum` after `from collections.abc import Iterable, Mapping, Sequence`.

2. Before `class Carry(Frozen):`, insert:

```python
class EggOutcome(StrEnum):
    """How an egg ended (design section 4.2)."""

    DELIVERED = "delivered"
    HATCHED = "hatched"
    CARRIER_DIED = "carrier_died"
    AFTER_LOSS = "after_loss"
    GROUND = "ground"


class EggCause(StrEnum):
    """Why an egg was lost, hatched or with its carrier dead (design section 6.6)."""

    CONTACT = "contact"
    WAVE = "wave"
    VENOM = "venom"
    DEATH = "death"
    UNKNOWN = "unknown"


class CauseRead(StrEnum):
    """What a cause was read from: a debuff, the carrier's killing blow, or a hit."""

    DEBUFF = "debuff"
    KILLING_BLOW = "killing_blow"
    HIT = "hit"
```

3. After the `Pickup` class, insert:

```python


class Egg(Frozen):
    """One carry, or one egg hatched on the ground, judged. A ground egg has no carrier, no
    application and no pickup, and ends at its hatch."""

    series: int
    carrier_id: int | None
    applied_ms: int | None
    pickup: Pickup | None
    end_ms: int
    outcome: EggOutcome
    cause: EggCause | None
    cause_read: CauseRead | None
```

4. Append to the end of the file:

```python


def hatches(rule: EggRule, debuffs: Iterable[Event], stage: PhaseWindow) -> tuple[int, ...]:
    """Each hatch's moment, in order: the hatch's events but its removal, inside Stage One,
    grouped while within the rule's window of the group's first; a group opens only at an
    instant where at least `hatch_min_players` players take it."""
    takers: dict[int, set[int]] = {}
    for event in _of(debuffs, rule.hatch):
        if event.get("type") != REMOVAL and stage.start_ms <= _at(event) < stage.end_ms:
            takers.setdefault(_at(event), set()).add(int(event["targetID"]))
    groups: list[int] = []
    for instant in sorted(takers):
        if groups and instant - groups[-1] <= rule.hatch_group_ms:
            continue
        if len(takers[instant]) >= rule.hatch_min_players:
            groups.append(instant)
    return tuple(groups)


def _death_near(rule: EggRule, deaths: Iterable[Event], carry: Carry) -> Event | None:
    """The carrier's death nearest the carry's end, within the rule's window either side."""
    near = [
        death
        for death in deaths
        if death.get("targetID") == carry.carrier_id
        and abs(_at(death) - carry.end_ms) <= rule.death_near_ms
    ]
    return min(near, key=lambda death: (abs(_at(death) - carry.end_ms), _at(death)), default=None)


def _cause_debuffs(rule: EggRule, debuffs: Iterable[Event], carry: Carry) -> set[int]:
    """The causes' debuffs on the carrier, any event but a removal, in the cause window."""
    return {
        int(event["abilityGameID"])
        for event in debuffs
        if event.get("abilityGameID") in rule.causes
        and event.get("targetID") == carry.carrier_id
        and event.get("type") != REMOVAL
        and -rule.cause_after_ms <= carry.end_ms - _at(event) <= rule.cause_before_ms
    }


def _causes(rule: EggRule) -> tuple[tuple[int, EggCause], ...]:
    return (
        (rule.contact, EggCause.CONTACT),
        (rule.wave, EggCause.WAVE),
        (rule.venom, EggCause.VENOM),
    )


def _cause(
    rule: EggRule,
    debuffs: Sequence[Event],
    hits: Sequence[Event],
    carry: Carry,
    died: Event | None,
) -> tuple[EggCause, CauseRead | None]:
    """Why a lost egg was lost, and what that was read from (design section 6.6)."""
    named = _cause_debuffs(rule, debuffs, carry)
    for ability, cause in _causes(rule):
        if ability in named:
            return cause, CauseRead.DEBUFF
    if died is not None:
        for ability, cause in _causes(rule):
            if died.get("killingAbilityGameID") == ability:
                return cause, CauseRead.KILLING_BLOW
    struck = {
        int(hit["abilityGameID"])
        for hit in hits
        if hit.get("abilityGameID") in rule.causes
        and hit.get("targetID") == carry.carrier_id
        and -rule.hit_after_ms <= carry.end_ms - _at(hit) <= rule.hit_before_ms
    }
    for ability, cause in _causes(rule):
        if ability in struck:
            return cause, CauseRead.HIT
    if died is not None:
        return EggCause.DEATH, None
    return EggCause.UNKNOWN, None


def _closest(
    groups: Sequence[int], taken: Sequence[bool], at: int, within: int, *, free: bool
) -> int | None:
    """The hatch nearest `at` within `within` either side, free or already taken as asked;
    of two as near, the earlier."""
    found = [
        index
        for index, moment in enumerate(groups)
        if taken[index] != free and abs(moment - at) <= within
    ]
    return min(found, key=lambda index: (abs(groups[index] - at), groups[index]), default=None)


def _first_after(groups: Sequence[int], taken: Sequence[bool], at: int, within: int) -> int | None:
    """The first free hatch from `at` to `within` after it."""
    return next(
        (
            index
            for index, moment in enumerate(groups)
            if not taken[index] and 0 <= moment - at <= within
        ),
        None,
    )


def _series_at(counted: Sequence[Carry], numbers: Sequence[int], moment: int) -> int:
    """The series of the latest carry applied at or before `moment`, or the first."""
    return next(
        (
            number
            for carry, number in zip(reversed(counted), reversed(numbers), strict=True)
            if carry.applied_ms <= moment
        ),
        1,
    )


def judge_eggs(
    rule: EggRule,
    debuffs: Sequence[Event],
    hits: Sequence[Event],
    deaths: Sequence[Event],
    positions: Sequence[Position],
    windows: Sequence[PhaseWindow],
    end_ms: int,
    cut_ms: int,
) -> tuple[Egg, ...]:
    """Every carry of the pull's Stage One, in the order applied, then every egg that hatched
    on the ground before the loss, in time order. `cut_ms` is the pull's loss, or its end on
    a kill or a reset, report-relative as the events are; `end_ms` is the pull's end.

    Carries are matched in the order of their ends (design section 6.5): a free hatch within
    the matching window of the end; failing that, for a carrier dead near the end, a free hatch
    up to the dead carrier's window after it; failing that, for a carry with a cause's debuff
    in its window, a hatch another carry already took. A carry ending after the loss is judged
    no further."""
    stage = stage_one(windows)
    if stage is None:
        return ()
    counted = carries(rule, debuffs, stage, end_ms, cut_ms)
    numbers = series_of(counted, rule.series_gap_ms)
    groups = hatches(rule, debuffs, stage)
    taken = [False] * len(groups)
    judged: dict[int, tuple[EggOutcome, EggCause | None, CauseRead | None]] = {}
    for index in sorted(range(len(counted)), key=lambda at: (counted[at].end_ms, at)):
        carry = counted[index]
        if carry.end_ms > cut_ms:
            judged[index] = (EggOutcome.AFTER_LOSS, None, None)
            continue
        died = _death_near(rule, deaths, carry)
        found = _closest(groups, taken, carry.end_ms, rule.hatch_match_ms, free=True)
        if found is None and died is not None:
            found = _first_after(groups, taken, carry.end_ms, rule.dead_carrier_ms)
        if found is None and _cause_debuffs(rule, debuffs, carry):
            found = _closest(groups, taken, carry.end_ms, rule.hatch_match_ms, free=False)
        if found is not None:
            taken[found] = True
            outcome = EggOutcome.HATCHED
        elif died is not None:
            outcome = EggOutcome.CARRIER_DIED
        else:
            judged[index] = (EggOutcome.DELIVERED, None, None)
            continue
        cause, read = _cause(rule, debuffs, hits, carry, died)
        judged[index] = (outcome, cause, read)
    eggs = [
        Egg(
            series=number,
            carrier_id=carry.carrier_id,
            applied_ms=carry.applied_ms,
            pickup=pickup_of(rule, carry, positions),
            end_ms=carry.end_ms,
            outcome=judged[index][0],
            cause=judged[index][1],
            cause_read=judged[index][2],
        )
        for index, (carry, number) in enumerate(zip(counted, numbers, strict=True))
    ]
    eggs += [
        Egg(
            series=_series_at(counted, numbers, moment),
            carrier_id=None,
            applied_ms=None,
            pickup=None,
            end_ms=moment,
            outcome=EggOutcome.GROUND,
            cause=None,
            cause_read=None,
        )
        for moment, was_taken in zip(groups, taken, strict=True)
        if not was_taken and moment <= cut_ms
    ]
    return tuple(eggs)
```

Run: `uv run pytest tests/lab/test_eggs.py -q`
Expected: every test passes.

- [ ] **Step 4: Judge the eggs at load**

In `src/wowperf/lab/judge.py`:

1. Add `DEATHS_QUERY,` after `DAMAGE_TAKEN_POSITIONS_QUERY,` and `PLAYER_DEBUFFS_QUERY,` after `ENEMY_DEATHS_QUERY,` in the import from `wowperf.adapters.wcl.queries`; the egg rules import becomes `from wowperf.lab.egg_rules import EggRule, EggRules, load_egg_rules`, followed by `from wowperf.lab.eggs import judge_eggs`.

2. Before `def judge_pull`:

```python
def egg_rows(pull: PullStreams, rule: EggRule | None, cut_ms: int, key: Row) -> list[Row]:
    """Each egg of the pull's first Stage One (`eggs.py`), judged up to `cut_ms`, the
    report-relative moment the pull is reached at, its times in ms from the pull's start.
    No row on a boss with no entry in `data/lab/eggs.toml`."""
    if rule is None:
        return []
    encounter = pull.loaded.encounter
    start = encounter.start_ms
    eggs = judge_eggs(
        rule,
        pull.events[PLAYER_DEBUFFS_QUERY],
        pull.events[DAMAGE_TAKEN_POSITIONS_QUERY],
        pull.events[DEATHS_QUERY],
        positions_of(pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]),
        phase_windows(encounter.phases, encounter.phase_transitions, encounter.end_ms),
        encounter.end_ms,
        cut_ms,
    )
    return [
        {
            **key,
            "series": egg.series,
            "carrier_id": egg.carrier_id,
            "applied_ms": None if egg.applied_ms is None else egg.applied_ms - start,
            "pickup_ms": None if egg.pickup is None else egg.pickup.ms - start,
            "pickup_x": None if egg.pickup is None else egg.pickup.x,
            "pickup_y": None if egg.pickup is None else egg.pickup.y,
            "quarter": None if egg.pickup is None else egg.pickup.quarter,
            "also_quarters": [] if egg.pickup is None else list(egg.pickup.also),
            "end_ms": egg.end_ms - start,
            "outcome": egg.outcome.value,
            "cause": None if egg.cause is None else egg.cause.value,
            "cause_read": None if egg.cause_read is None else egg.cause_read.value,
        }
        for egg in eggs
    ]
```

3. In `judge_pull`'s docstring, after the paragraph on the add lives:

```python
    The eggs are the lab's (`eggs.py`), on a boss with an entry in `data/lab/eggs.toml`,
    each judged up to that same reach.
```

4. The end of `judge_pull`, from `reach = reach_row(loaded.encounter, loss_ms, key)`, becomes:

```python
    reach = reach_row(loaded.encounter, loss_ms, key)
    cut_ms = loaded.encounter.start_ms + int(reach["reach_ms"])
    return {
        "findings": finding_rows(findings, key),
        "death_kinds": death_kind_rows(deaths, key),
        "death_defensives": (
            defensive_rows(loaded, tuple(death.reading for death in deaths), catalogue, key)
            if pull.profile.judged
            else []
        ),
        "phase_windows": window_rows(loaded.encounter, key),
        "pull_reach": [reach],
        "add_lives": add_life_rows(pull, cut_ms, key),
        "eggs": egg_rows(
            pull, catalogue.eggs.rule_for(loaded.encounter.encounter_id), cut_ms, key
        ),
    }
```

- [ ] **Step 5: Run green**

Run: `uv run pytest tests/lab/test_eggs.py tests/lab/test_eggs_stored.py tests/lab/test_judge.py tests/lab/test_store.py -q`
Expected: all pass. The stored eggs are, in ms from fight 30's start: Emberkin's first egg hatched by contact, read from a debuff, picked up at (9.9, 1572.9) in `haut`; Stonewake's delivered with no position; one egg on the ground at 40 s; Emberkin's second egg, series 2, delivered. `egg_rows`, called on a pull built for it, writes the states that pull does not reach field by field: a pickup on the line with `["droite"]`, an egg whose carrier the venom killed read from the `killing_blow`, one hatched by the wave read from a `hit`, and one still in hand at the loss, `after_loss`, its carrier kept and no cause read.

- [ ] **Step 6: Lint, type-check, the whole suite**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: clean, clean, all pass.

- [ ] **Step 7: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task5.txt`:

```
Judge each egg's fate and cause at load

A hatch is an instant at least two players take the hatching debuff.
Each carry is matched to one by the end of its shell, its outcome
follows (delivered, hatched, its carrier dead with it, or carried past
the pull's loss), and a lost egg's cause is read from the carrier's
debuff, killing blow or hit at that moment, in that order. A hatch no
carry explains is an egg left on the ground.

The loader stores each egg beside the pull's other judgements, read up
to the same reach as its deaths and adds.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/eggs.py src/wowperf/lab/judge.py tests/lab/test_eggs.py tests/lab/fixture.py tests/lab/test_eggs_stored.py
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task5.txt
```

---
### Task 6: The habitual quarter, and the eggs and vipers read back

**Files:**
- Modify: `src/wowperf/lab/views.py` (two views)
- Create: `src/wowperf/lab/egg_model.py` (its first part)
- Modify: `src/wowperf/lab/night.py` (`read_eggs`)
- Test: `tests/lab/rows.py` (`stored_egg`), `tests/lab/test_egg_model.py` (create), `tests/lab/test_egg_read.py` (create)

**Interfaces:**
- Consumes: the `eggs`, `fights`, `players`, `phase_windows`, `pull_reach` and `add_lives` tables; `EggOutcome`, `EggCause` (Task 5); `EggRule` (Task 1); `night.records`, `night.OURS`.
- Produces:
  - View `egg_detail`: `report_code, fight_id, side, encounter_id, difficulty, series, carrier, applied_ms, pickup_ms, pickup_x, pickup_y, quarter, also_quarters, end_ms, outcome, cause`.
  - View `stage_one_arrivals`: `report_code, fight_id, side, encounter_id, difficulty, game_id, arrived`.
  - In `wowperf.lab.egg_model`: `HABIT_MIN = 4`; `EggFacts(report_code, fight_id, series, carrier: str | None, applied_ms, pickup_ms: int | None, pickup_x, pickup_y: float | None, quarter: str | None, also_quarters: tuple[str, ...], end_ms: int, outcome: EggOutcome, cause: EggCause | None)`; `ViperFacts(report_code, fight_id, arrived: int)`; `EggRows(rule: EggRule, eggs: tuple[EggFacts, ...] = (), vipers: tuple[ViperFacts, ...] = ())`; `HabitState` (`SET`, `TIE`, `FEW`); `Habit(state, quarter: str | None, pickups: int)`; `is_carried(egg) -> bool`, true for any egg someone took, one still in hand at the loss included (design §6.1); `habits(eggs) -> dict[str, Habit]`; `in_habit(egg, habit: Habit | None) -> bool | None`.
  - `night.read_eggs(con, rule: EggRule | None, scope_sql: str, scope: Sequence[object]) -> EggRows | None`.
  - `tests.lab.rows.stored_egg(fight_id, series, carrier_id, end_ms, outcome, **changes) -> Row`; `tests.lab.test_egg_model.RULE`, `egg(...)`, `NIGHT` (Task 7 adds `NIGHT`).

- [ ] **Step 1: Write the failing tests**

Append to `tests/lab/rows.py`:

```python


def stored_egg(
    fight_id: int, series: int, carrier_id: int | None, end_ms: int, outcome: str,
    **changes: Any,
) -> Row:
    """One stored egg, its times from the pull's start: carried for ten seconds unless
    `changes` says, or on the ground when it has no carrier."""
    return {
        "report_code": CODE, "fight_id": fight_id, "series": series, "carrier_id": carrier_id,
        "applied_ms": None if carrier_id is None else end_ms - 10_000, "pickup_ms": None,
        "pickup_x": None, "pickup_y": None, "quarter": None, "also_quarters": [],
        "end_ms": end_ms, "outcome": outcome, "cause": None, "cause_read": None, **changes,
    }
```

Create `tests/lab/test_egg_model.py`:

```python
# ABOUTME: The eggs' page models built from hand-made facts: the habitual quarter, the map's frame,
# ABOUTME: the night's table, maps, plan and carriers, and the boss page's columns per night.

from typing import Any

import pytest

from wowperf.lab.egg_model import HABIT_MIN, EggFacts, Habit, HabitState, habits, in_habit
from wowperf.lab.egg_rules import EggRule, load_egg_rules
from wowperf.lab.eggs import EggCause, EggOutcome

CODE = "abc123"
OTHER = "def456"


def shipped() -> EggRule:
    rule = load_egg_rules().rule_for(3492)
    assert rule is not None
    return rule


RULE = shipped()
CENTRE_X, CENTRE_Y = RULE.centre_x, RULE.centre_y
TOWARD = {"haut": (0.0, 20.0), "droite": (20.0, 0.0), "bas": (0.0, -20.0), "gauche": (-20.0, 0.0)}
"""A pickup 20 yards from the centre in each quarter, under the shipped entry's directions."""


def egg(
    fight_id: int,
    series: int,
    carrier: str | None,
    quarter: str | None,
    outcome: EggOutcome = EggOutcome.DELIVERED,
    cause: EggCause | None = None,
    **changes: Any,
) -> EggFacts:
    """One egg; a carried one is placed 20 yards into its quarter unless `changes` says."""
    across, along = TOWARD[quarter] if quarter is not None else (0.0, 0.0)
    fields: dict[str, Any] = {
        "report_code": CODE, "fight_id": fight_id, "series": series, "carrier": carrier,
        "applied_ms": None if carrier is None else 10_000,
        "pickup_ms": None if quarter is None else 10_400,
        "pickup_x": None if quarter is None else CENTRE_X + across,
        "pickup_y": None if quarter is None else CENTRE_Y + along,
        "quarter": quarter, "also_quarters": (), "end_ms": 20_000, "outcome": outcome,
        "cause": cause,
    }
    return EggFacts(**{**fields, **changes})


def test_a_carrier_s_habit_is_the_quarter_holding_most_of_four_located_pickups() -> None:
    eggs = [egg(1, 1, "Emberkin", "haut"), egg(2, 1, "Emberkin", "haut"),
            egg(3, 2, "Emberkin", "haut"), egg(4, 2, "Emberkin", "bas")]

    assert habits(eggs) == {
        "Emberkin": Habit(state=HabitState.SET, quarter="haut", pickups=4)
    }


def test_fewer_than_four_located_pickups_read_no_habit() -> None:
    eggs = [egg(1, 1, "Emberkin", "haut"), egg(2, 1, "Emberkin", "haut"),
            egg(3, 1, "Emberkin", "haut"), egg(4, 1, "Emberkin", None)]

    assert HABIT_MIN == 4
    assert habits(eggs)["Emberkin"] == Habit(state=HabitState.FEW, quarter=None, pickups=3)


def test_a_tie_between_quarters_reads_no_habit() -> None:
    eggs = [egg(n, 1, "Emberkin", quarter) for n, quarter in
            enumerate(("haut", "haut", "bas", "bas"), start=1)]

    assert habits(eggs)["Emberkin"] == Habit(state=HabitState.TIE, quarter=None, pickups=4)


def test_an_egg_still_in_hand_at_the_loss_counts_for_the_habit_and_a_ground_egg_does_not() -> None:
    eggs = [
        *(egg(n, 1, "Emberkin", "haut") for n in range(1, 4)),
        egg(4, 1, "Emberkin", "haut", EggOutcome.AFTER_LOSS),
        egg(5, 1, None, None, EggOutcome.GROUND),
    ]

    assert habits(eggs) == {"Emberkin": Habit(state=HabitState.SET, quarter="haut", pickups=4)}


SET = Habit(state=HabitState.SET, quarter="haut", pickups=4)


@pytest.mark.parametrize(
    ("quarter", "also", "habit", "expected"),
    [
        ("haut", (), SET, True),
        ("droite", ("haut",), SET, True),
        ("droite", (), SET, False),
        ("droite", ("bas",), SET, False),
        (None, (), SET, None),
        ("haut", (), Habit(state=HabitState.TIE, quarter=None, pickups=4), None),
        ("haut", (), Habit(state=HabitState.FEW, quarter=None, pickups=1), None),
        ("haut", (), None, None),
    ],
    ids=["in it", "on the line with it", "out of it", "on the line with another",
         "no position", "a tie", "too few pickups", "no carrier habit"],
)
def test_a_pickup_is_out_of_the_habit_when_neither_its_quarter_nor_its_neighbour_is_it(
    quarter: str | None, also: tuple[str, ...], habit: Habit | None, expected: bool | None
) -> None:
    assert in_habit(egg(1, 1, "Emberkin", quarter, also_quarters=also), habit) is expected
```

Create `tests/lab/test_egg_read.py`:

```python
# ABOUTME: Reading the stored eggs and the vipers through the views, for our pulls of one boss
# ABOUTME: and one difficulty; the vipers counted in the first Stage One up to each pull's loss.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import (
    CODE,
    ENCOUNTER,
    fight,
    life,
    player,
    put,
    reach,
    stored_egg,
    window,
)
from wowperf.lab.egg_model import EggFacts, ViperFacts
from wowperf.lab.egg_rules import load_egg_rules
from wowperf.lab.eggs import EggCause, EggOutcome
from wowperf.lab.night import OURS, read_eggs
from wowperf.lab.store import Connection, connect

VIPER = 261_915


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1), fight(2), fight(3, side="others"), fight(4, difficulty=4))
        put(con, "players", player(1, 11, "Emberkin"), player(2, 12, "Stonewake"),
            player(3, 11, "Bríala"), player(4, 11, "Кириллица"))
        put(
            con, "eggs",
            stored_egg(1, 1, 11, 20_000, "hatched", cause="wave", cause_read="debuff",
                       pickup_ms=10_400, pickup_x=9.9, pickup_y=1572.9, quarter="haut",
                       also_quarters=["droite"]),
            stored_egg(1, 1, None, 25_000, "ground"),
            stored_egg(2, 2, 12, 90_000, "delivered"),
            stored_egg(3, 1, 11, 20_000, "delivered"),
            stored_egg(4, 1, 11, 20_000, "delivered"),
        )
        # Pull 1: Stage One to 100 s, Stage Two to 150 s, Stage One again; lost at 200 s.
        # Pull 2: an intermission numbered 1 for its first 10 s; lost at 30 s.
        put(
            con, "phase_windows",
            window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 150_000),
            window(1, 2, 1, 150_000, 240_000),
            window(2, 0, 1, 0, 10_000, is_intermission=True), window(2, 1, 1, 10_000, 240_000),
        )
        put(con, "pull_reach", reach(1, "lost", 200_000), reach(2, "lost", 30_000))
        put(
            con, "add_lives",
            *(life(1, 61_000 + n, 1, at, None, game_id=VIPER)
              for n, at in enumerate((0, 99_999, 100_000, 160_000))),
            life(1, 62_000, 1, 50_000, None),
            *(life(2, 63_000 + n, 1, at, None, game_id=VIPER)
              for n, at in enumerate((5_000, 10_000, 30_000, 30_001))),
        )
        yield con
    finally:
        con.close()


def test_the_eggs_of_our_pulls_at_one_difficulty_are_read_with_their_carriers(
    con: Connection,
) -> None:
    rule = load_egg_rules().rule_for(ENCOUNTER)
    assert rule is not None

    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])

    assert rows is not None
    assert rows.rule == rule
    assert rows.eggs == (
        EggFacts(
            report_code=CODE, fight_id=1, series=1, carrier="Emberkin", applied_ms=10_000,
            pickup_ms=10_400, pickup_x=9.9, pickup_y=1572.9, quarter="haut",
            also_quarters=("droite",), end_ms=20_000, outcome=EggOutcome.HATCHED,
            cause=EggCause.WAVE,
        ),
        EggFacts(
            report_code=CODE, fight_id=1, series=1, carrier=None, applied_ms=None,
            pickup_ms=None, pickup_x=None, pickup_y=None, quarter=None, also_quarters=(),
            end_ms=25_000, outcome=EggOutcome.GROUND, cause=None,
        ),
        EggFacts(
            report_code=CODE, fight_id=2, series=2, carrier="Stonewake", applied_ms=80_000,
            pickup_ms=None, pickup_x=None, pickup_y=None, quarter=None, also_quarters=(),
            end_ms=90_000, outcome=EggOutcome.DELIVERED, cause=None,
        ),
    )


def test_the_vipers_are_those_arrived_in_the_first_stage_one_by_the_loss(
    con: Connection,
) -> None:
    """Pull 1 counts its arrivals at 0 and 99.999 s, not those of Stage Two or of its second
    Stage One; pull 2 counts those at 10 and 30 s, not the one in its intermission or the
    one after its loss. The other add type is not a viper."""
    rule = load_egg_rules().rule_for(ENCOUNTER)
    assert rule is not None

    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])

    assert rows is not None
    assert rows.vipers == (
        ViperFacts(report_code=CODE, fight_id=1, arrived=2),
        ViperFacts(report_code=CODE, fight_id=2, arrived=2),
    )


def test_a_boss_without_an_entry_reads_no_eggs(con: Connection) -> None:
    assert read_eggs(con, None, OURS, [CODE, ENCOUNTER, 5]) is None
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_egg_model.py tests/lab/test_egg_read.py -q`
Expected: collection errors, `ModuleNotFoundError: No module named 'wowperf.lab.egg_model'`.

- [ ] **Step 3: Write the views**

In `src/wowperf/lab/views.py`, the second `ABOUTME` line becomes `# ABOUTME: Deaths, killers, defensives, adds, damage and eggs at the loss; reach, phases, players.`, and at the end of `VIEWS`, after `"reference_pulls"`:

```python
    # Each stored egg with its pull's side, boss and difficulty, and its carrier's name,
    # NULL for an egg on the ground.
    "egg_detail": """
SELECT e.report_code, e.fight_id, f.side, f.encounter_id, f.difficulty, e.series,
       p.name AS carrier, e.applied_ms, e.pickup_ms, e.pickup_x, e.pickup_y, e.quarter,
       e.also_quarters, e.end_ms, e.outcome, e.cause
FROM eggs e
JOIN fights f ON f.report_code = e.report_code AND f.fight_id = e.fight_id
LEFT JOIN players p
  ON p.report_code = e.report_code AND p.fight_id = e.fight_id AND p.actor_id = e.carrier_id
""",
    # The adds of each type that arrived in each pull's first Stage One, the window the eggs
    # are read in, by its loss: phase 1 opens it, an intermission never does, and the first
    # such window of the pull is the one read (`lab/eggs.py`, `stage_one`).
    "stage_one_arrivals": """
WITH first_stage AS (
  SELECT report_code, fight_id, arg_min(start_ms, seq) AS start_ms,
         arg_min(end_ms, seq) AS end_ms
  FROM phase_windows
  WHERE phase_id = 1 AND NOT is_intermission
  GROUP BY report_code, fight_id
)
SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id,
       count(*) AS arrived
FROM add_lives l
JOIN fights f ON f.report_code = l.report_code AND f.fight_id = l.fight_id
JOIN first_stage s ON s.report_code = l.report_code AND s.fight_id = l.fight_id
JOIN pull_reach r ON r.report_code = l.report_code AND r.fight_id = l.fight_id
WHERE f.start_ms + l.arrival_ms >= s.start_ms AND f.start_ms + l.arrival_ms < s.end_ms
  AND l.arrival_ms <= r.reach_ms
GROUP BY l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id
""",
```

- [ ] **Step 4: Write the model's first part**

Create `src/wowperf/lab/egg_model.py`:

```python
# ABOUTME: The eggs' sections of the night and boss pages: the facts read, and the pure builders.
# ABOUTME: Python counts, places and formats every figure; the templates write every sentence.

from collections import Counter
from collections.abc import Iterable
from enum import StrEnum

from wowperf.domain.base import Frozen
from wowperf.lab.egg_rules import EggRule
from wowperf.lab.eggs import EggCause, EggOutcome

HABIT_MIN = 4
"""The located pickups a carrier needs over the night before a quarter is called theirs
(design `2026-12-22-lab-eggs-design.md` section 6.7)."""

class EggFacts(Frozen):
    """One stored egg, its carrier named, its times in ms from its pull's start."""

    report_code: str
    fight_id: int
    series: int
    carrier: str | None
    applied_ms: int | None
    pickup_ms: int | None
    pickup_x: float | None
    pickup_y: float | None
    quarter: str | None
    also_quarters: tuple[str, ...]
    end_ms: int
    outcome: EggOutcome
    cause: EggCause | None


class ViperFacts(Frozen):
    """The adds of the boss's viper id that arrived in one pull's first Stage One, by the
    loss."""

    report_code: str
    fight_id: int
    arrived: int


class EggRows(Frozen):
    """Everything a page's eggs section reads: the boss's entry, its eggs and its vipers."""

    rule: EggRule
    eggs: tuple[EggFacts, ...] = ()
    vipers: tuple[ViperFacts, ...] = ()


class HabitState(StrEnum):
    SET = "set"
    TIE = "tie"
    FEW = "few"


class Habit(Frozen):
    """A carrier's habitual quarter over one night: set, tied between quarters, or not
    read from fewer than `HABIT_MIN` located pickups."""

    state: HabitState
    quarter: str | None
    pickups: int


def is_carried(egg: EggFacts) -> bool:
    """Whether someone took the egg. A carry still in hand at the loss is a carry and a
    pickup: only the outcomes leave it out, since none was read (design section 6.1)."""
    return egg.carrier is not None


def habits(eggs: Iterable[EggFacts]) -> dict[str, Habit]:
    """Each carrier's habit over `eggs`, one night's, both series together."""
    located: dict[str, Counter[str]] = {}
    for egg in eggs:
        if not is_carried(egg) or egg.carrier is None:
            continue
        counts = located.setdefault(egg.carrier, Counter())
        if egg.quarter is not None:
            counts[egg.quarter] += 1
    found: dict[str, Habit] = {}
    for carrier, counts in located.items():
        pickups = sum(counts.values())
        ranked = counts.most_common()
        if pickups < HABIT_MIN:
            found[carrier] = Habit(state=HabitState.FEW, quarter=None, pickups=pickups)
        elif len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
            found[carrier] = Habit(state=HabitState.TIE, quarter=None, pickups=pickups)
        else:
            found[carrier] = Habit(state=HabitState.SET, quarter=ranked[0][0], pickups=pickups)
    return found


def in_habit(egg: EggFacts, habit: Habit | None) -> bool | None:
    """Whether a pickup is in its carrier's habitual quarter, or on the line with it. None
    for a pickup with no position, or a carrier with no habitual quarter."""
    if egg.quarter is None or habit is None or habit.state is not HabitState.SET:
        return None
    return habit.quarter == egg.quarter or habit.quarter in egg.also_quarters
```

- [ ] **Step 5: Read them back**

In `src/wowperf/lab/night.py`, add `from wowperf.lab.egg_model import EggFacts, EggRows, ViperFacts` and `from wowperf.lab.egg_rules import EggRule` before the import from `wowperf.lab.night_model`, and before `def read_night`:

```python
def read_eggs(
    con: Connection, rule: EggRule | None, scope_sql: str, scope: Sequence[object]
) -> EggRows | None:
    """The eggs and the vipers of the pulls `scope_sql` keeps, under the boss's entry; None
    on a boss with no entry, whose page has no eggs section."""
    if rule is None:
        return None
    eggs = records(
        con,
        "SELECT report_code, fight_id, series, carrier, applied_ms, pickup_ms, pickup_x, "
        "pickup_y, quarter, also_quarters, end_ms, outcome, cause FROM egg_detail "
        f"WHERE {scope_sql} ORDER BY report_code, fight_id, coalesce(applied_ms, end_ms), "
        "carrier",
        scope,
    )
    vipers = records(
        con,
        "SELECT report_code, fight_id, arrived FROM stage_one_arrivals "
        f"WHERE {scope_sql} AND game_id = ? ORDER BY report_code, fight_id",
        [*scope, rule.viper],
    )
    return EggRows(
        rule=rule,
        eggs=tuple(EggFacts(**row) for row in eggs),
        vipers=tuple(ViperFacts(**row) for row in vipers),
    )
```

- [ ] **Step 6: Run green**

Run: `uv run pytest tests/lab/test_egg_model.py tests/lab/test_egg_read.py tests/lab/test_views.py -q`
Expected: all pass.

- [ ] **Step 7: Lint, type-check, the whole suite**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: clean, clean, all pass.

- [ ] **Step 8: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task6.txt`:

```
Read the stored eggs back with each carrier's habitual quarter

A carrier's habitual quarter is the one holding most of their located
pickups over a night, from four, an egg still in hand at the loss
among them; a tie gives none. A pickup is out of it
when neither its quarter nor the one it is on the line with is the
habit. Two views read the eggs with their carriers' names, and the
vipers that arrived in the same Stage One by the loss, the cross-check
against the hatches.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/views.py src/wowperf/lab/egg_model.py src/wowperf/lab/night.py tests/lab/rows.py tests/lab/test_egg_model.py tests/lab/test_egg_read.py
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task6.txt
```

---

### Task 7: The night page's « Les œufs »

**Files:**
- Modify: `src/wowperf/lab/egg_rules.py` (`NO_EGGS`)
- Modify: `src/wowperf/lab/egg_model.py` (the night section)
- Modify: `src/wowperf/lab/night.py` (`read_night`, `write_night_page`)
- Modify: `src/wowperf/lab/night_model.py` (`NightRows.eggs`, `NightPage.eggs`, `build_night_page`)
- Modify: `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/theme.css`, `src/wowperf/lab/pages/night.html.j2`
- Test: `tests/lab/test_egg_model.py`, `tests/lab/test_egg_read.py`, `tests/lab/test_night_eggs.py` (create), `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: Task 6's facts, habits and reader; `figures.clock`, `count_text`, `seconds_text`, `share`, `spread`, `Spread`.
- Produces:
  - `egg_rules.NO_EGGS: EggRules`, the empty rules a reader is given by default.
  - In `egg_model`: `MAP_HALF_YARDS = 46.0`, `ROOM_APOTHEM_YARDS = 43.0`, `CAUSE_ORDER`, `LOST`, `map_point(rule, x, y) -> tuple[float, float]` (left %, bottom %), `ROOM_OUTLINE: str`, `ROOM_ARMS: str`, `SeriesRow`, `EggMark`, `EggMap`, `PlanRow`, `CarrierRow`, `NightEggs`, `TONES = ("delivered", "lost", "after_loss")`, `tone_of(egg) -> str` (the egg's fate, never its cause: Conflict 9), `build_night_eggs(rows: EggRows, attempts: Mapping[int, int], difficulty: int) -> NightEggs`.
  - `night.read_night(con, report_code, boss, eggs: EggRules = NO_EGGS) -> NightRows`; `write_night_page` reads `load_egg_rules()` before it opens the database.
  - `NightRows.eggs: EggRows | None = None`; `NightPage.eggs: NightEggs | None = None`.
  - Kit macros `egg_cause(cause)`, `egg_tone(tone)`, `egg_fate(mark)`, `egg_mark(mark)`; CSS tokens `--eg0` (`--ink2`'s values), `--eg1` (orange), `--eg2` (blue) and classes `em`, `e1`, `e2`, `hollow`, `ring`, `t-delivered`, `t-lost`, `t-after_loss`, `eb`, `room`.
  - `tests.lab.test_egg_model.NIGHT: list[EggFacts]`.

The map is drawn in the plan's frame: `haut` up, `droite` right, ±46 yd around the centre on every
pull. The octagon (walls 43 yd from the centre, facing the quarters) and its X are a schematic,
measured by nothing; the method says so.

An egg still in hand at the loss is a carry and a pickup (Conflict 2): it has its mark, in its own
tone, and counts in « portés », in the habit, the plan and the carriers' pickups; only « livrés »
and « perdus » leave it out, and the line under its map counts it. A mark's colour is its egg's
fate, in three tones, never its cause (Conflict 9): the cause is in the table, the tooltip and the
label.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_egg_model.py`, the import block becomes:

```python
import math
from typing import Any

import pytest

from wowperf.lab.egg_model import (
    CAUSE_ORDER,
    HABIT_MIN,
    EggFacts,
    EggRows,
    Habit,
    HabitState,
    ViperFacts,
    build_night_eggs,
    habits,
    in_habit,
    map_point,
)
from wowperf.lab.egg_rules import EggRule, Quarter, load_egg_rules
from wowperf.lab.eggs import EggCause, EggOutcome
from wowperf.lab.figures import Spread
```

and append:

```python


# --- The night page


@pytest.mark.parametrize(
    ("across", "along", "left", "bottom"),
    [(0, 0, 50.0, 50.0), (23, 0, 75.0, 50.0), (0, 23, 50.0, 75.0), (-46, -46, 0.0, 0.0),
     (60, 0, 100.0, 50.0)],
    ids=["the centre", "toward droite", "toward haut", "a corner", "beyond the edge"],
)
def test_the_map_puts_haut_up_and_droite_right_at_one_scale(
    across: float, along: float, left: float, bottom: float
) -> None:
    assert map_point(RULE, CENTRE_X + across, CENTRE_Y + along) == (left, bottom)


def test_the_map_turns_and_mirrors_the_room_as_its_entry_says() -> None:
    """haut faces 100 degrees and droite 190, the log's -x side: a pickup toward each still
    sits up and right on the map."""
    turned = RULE.model_copy(
        update={
            "centre_x": 0.0, "centre_y": 0.0,
            "quarters": (
                Quarter(name="haut", toward_deg=100, planned=2),
                Quarter(name="droite", toward_deg=190, planned=1),
                Quarter(name="bas", toward_deg=280, planned=4),
                Quarter(name="gauche", toward_deg=10, planned=1),
            ),
        }
    )
    up = (23 * math.cos(math.radians(100)), 23 * math.sin(math.radians(100)))
    right = (23 * math.cos(math.radians(190)), 23 * math.sin(math.radians(190)))

    assert map_point(turned, *up) == (50.0, 75.0)
    assert map_point(turned, *right) == (75.0, 50.0)


NIGHT = [
    egg(30, 1, "Emberkin", "haut"),
    egg(30, 1, "Stonewake", "bas", EggOutcome.HATCHED, EggCause.WAVE),
    egg(30, 1, None, None, EggOutcome.GROUND, end_ms=31_000),
    egg(30, 2, "Emberkin", None, applied_ms=90_000),
    egg(30, 2, "Stonewake", "gauche", EggOutcome.CARRIER_DIED, EggCause.DEATH, applied_ms=91_000),
    egg(30, 2, "Bríala", "droite", EggOutcome.AFTER_LOSS, applied_ms=92_000),
    egg(22, 1, "Emberkin", "haut"),
    egg(22, 1, "Stonewake", "droite", EggOutcome.HATCHED, EggCause.CONTACT),
    egg(22, 1, "Emberkin", "gauche", applied_ms=12_000),
    egg(22, 1, "Emberkin", "droite", also_quarters=("haut",), applied_ms=14_000),
]
"""Two pulls of one night: pull 22 is its first attempt, pull 30 its second. Emberkin has
four located pickups, two in haut: haut is theirs, the one in gauche is out of it and the one
on the line with haut is not. Stonewake's second egg is lost with them; Bríala's is still in
hand at the loss."""


def night(difficulty: int = 5, vipers: tuple[ViperFacts, ...] = ()) -> Any:
    return build_night_eggs(
        EggRows(rule=RULE, eggs=tuple(NIGHT), vipers=vipers), {22: 1, 30: 2}, difficulty
    )


def test_the_table_has_a_row_per_pull_and_series_in_attempt_order() -> None:
    rows = [(row.attempt, row.series, row.carried, row.delivered, row.lost, row.ground,
             row.out_of_habit) for row in night().rows]

    assert CAUSE_ORDER == (EggCause.CONTACT, EggCause.WAVE, EggCause.VENOM, EggCause.DEATH,
                           EggCause.UNKNOWN)
    assert rows == [
        (1, 1, 4, 3, (1, 0, 0, 0, 0), 0, 1),
        (2, 1, 2, 1, (0, 1, 0, 0, 0), 1, 0),
        (2, 2, 3, 1, (0, 0, 0, 1, 0), 0, 0),
    ]


def test_a_row_links_to_its_pull_s_map() -> None:
    page = night()

    assert [row.anchor for row in page.rows] == ["oeufs-p22", "oeufs-p30", "oeufs-p30"]
    assert [m.anchor for m in page.maps] == ["oeufs-p22", "oeufs-p30"]


def test_each_map_marks_its_located_carried_pickups_and_counts_the_rest_under_it() -> None:
    first, second = night().maps

    assert len(first.marks) == 4
    assert (second.ground, second.unplaced, second.after_loss) == (1, 1, 1)
    assert [(m.carrier, m.diamond, m.tone, m.hollow, m.cause) for m in second.marks] == [
        ("Emberkin", False, "delivered", False, None),
        ("Stonewake", False, "lost", False, EggCause.WAVE),
        ("Stonewake", True, "lost", True, EggCause.DEATH),
        ("Bríala", True, "after_loss", False, None),
    ]


def test_a_mark_is_coloured_by_its_egg_s_fate_and_never_by_its_cause() -> None:
    """Design section 7.1 asked for a hue per cause; on a map any two marks can sit side by
    side, and no six hues pass the palette validator's every-pair check. Three fates do."""
    assert night().tones == ("delivered", "lost", "after_loss")
    assert {
        (m.outcome, m.cause, m.tone) for page_map in night().maps for m in page_map.marks
    } == {
        (EggOutcome.DELIVERED, None, "delivered"),
        (EggOutcome.HATCHED, EggCause.CONTACT, "lost"),
        (EggOutcome.HATCHED, EggCause.WAVE, "lost"),
        (EggOutcome.CARRIER_DIED, EggCause.DEATH, "lost"),
        (EggOutcome.AFTER_LOSS, None, "after_loss"),
    }


def test_a_mark_out_of_its_carrier_s_habit_is_ringed_and_names_the_habit() -> None:
    marks = night().maps[0].marks

    assert [(m.quarter, m.also, m.ring, m.habit) for m in marks] == [
        ("haut", (), False, None),
        ("droite", (), False, None),
        ("gauche", (), True, "haut"),
        ("droite", ("haut",), False, None),
    ]


def test_an_egg_lost_with_its_carrier_is_hollow_in_the_colour_of_the_lost() -> None:
    lost = egg(30, 1, "Emberkin", "haut", EggOutcome.CARRIER_DIED, EggCause.VENOM)
    page = build_night_eggs(EggRows(rule=RULE, eggs=(lost,)), {30: 1}, 5)

    assert [(m.tone, m.hollow, m.cause) for m in page.maps[0].marks] == [
        ("lost", True, EggCause.VENOM)
    ]


def test_the_plan_is_compared_at_its_difficulty_alone() -> None:
    assert night(5).plan_shown is True
    assert night(4).plan_shown is False
    assert night(4).plan_difficulty == 5


def test_the_plan_lists_each_quarter_s_carriers_beside_its_pickups_a_pull() -> None:
    plan = [(row.series, row.quarter, row.planned, row.pickups) for row in night().plan]

    assert plan == [
        (1, "haut", 2, Spread(median="1", low="1", high="1", count=2)),
        (1, "droite", 1, Spread(median="1", low="0", high="2", count=2)),
        (1, "bas", 4, Spread(median="0,5", low="0", high="1", count=2)),
        (1, "gauche", 1, Spread(median="0,5", low="0", high="1", count=2)),
        (2, "haut", 2, Spread(median="0", low="0", high="0", count=1)),
        (2, "droite", 1, Spread(median="1", low="1", high="1", count=1)),
        (2, "bas", 4, Spread(median="0", low="0", high="0", count=1)),
        (2, "gauche", 1, Spread(median="1", low="1", high="1", count=1)),
    ]


def test_each_carrier_is_read_over_the_night() -> None:
    carriers = {row.carrier: row for row in night().carriers}

    assert list(carriers) == ["Bríala", "Emberkin", "Stonewake"]
    assert carriers["Emberkin"].pickups == (4, 1)
    assert carriers["Emberkin"].habit == Habit(state=HabitState.SET, quarter="haut", pickups=4)
    assert carriers["Emberkin"].in_habit == 75
    assert carriers["Stonewake"].habit.state is HabitState.FEW
    assert carriers["Stonewake"].in_habit is None
    assert carriers["Stonewake"].lost == (1, 1, 0, 1, 0)
    # Bríala's one egg, still in hand at the loss: a pickup, and no outcome.
    assert carriers["Bríala"].pickups == (0, 1)
    assert carriers["Bríala"].habit.state is HabitState.FEW
    assert carriers["Bríala"].lost == (0, 0, 0, 0, 0)


def test_the_cross_check_sets_the_hatches_read_beside_the_vipers_arrived() -> None:
    page = night(vipers=(ViperFacts(report_code=CODE, fight_id=30, arrived=2),
                         ViperFacts(report_code=CODE, fight_id=31, arrived=9)))

    assert (page.hatched, page.vipers) == (3, 2)


def test_the_method_s_thresholds_come_from_the_entry() -> None:
    page = night()

    assert (page.series_gap, page.pickup_within, page.band_yards, page.hatch_match,
            page.habit_min) == ("35", "1,5", "3", "0,12", 4)
```

In `tests/lab/test_egg_read.py`, the imports gain `from wowperf.lab.egg_rules import NO_EGGS, load_egg_rules` (replacing the plain `load_egg_rules` import) and `from wowperf.lab.night import OURS, BossPulls, read_eggs, read_night`; append:

```python


def test_the_night_reads_its_eggs_under_the_entry_it_is_given(con: Connection) -> None:
    boss = BossPulls(ENCOUNTER, "Ula'tek", 2)

    with_eggs = read_night(con, CODE, boss, load_egg_rules())
    without = read_night(con, CODE, boss, NO_EGGS)

    assert with_eggs.eggs is not None and len(with_eggs.eggs.eggs) == 3
    assert without.eggs is None
```

Create `tests/lab/test_night_eggs.py`:

```python
# ABOUTME: The night page's eggs section: its place, its table, its maps and tooltips, the plan,
# ABOUTME: the carriers and the cross-check, drawn under the page rules from the stored eggs.

import re
from pathlib import Path

from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_egg_model import NIGHT, RULE, egg
from tests.lab.test_eggs_stored import EGG_CASTS, EGG_DEBUFFS
from tests.lab.test_night_page import BADGES, ENGLISH, rich_rows, visible_text
from wowperf.lab.egg_model import EggFacts, EggRows, ViperFacts
from wowperf.lab.night import write_night_page
from wowperf.lab.night_model import NightRows, build_night_page
from wowperf.lab.pages.render import PAGES_DIR, render_night_page
from wowperf.lab.store import load_into

PULLS = {22: 1, 30: 2}
"""The model test's night, its pulls renumbered onto the rich night's first two."""


EGGS = tuple(egg.model_copy(update={"fight_id": PULLS[egg.fight_id]}) for egg in NIGHT)


def eggs_rows(difficulty: int = 5, eggs: tuple[EggFacts, ...] = EGGS) -> NightRows:
    return rich_rows().model_copy(
        update={
            "difficulty": difficulty,
            "eggs": EggRows(
                rule=RULE, eggs=eggs,
                vipers=(ViperFacts(report_code="abc123", fight_id=2, arrived=2),),
            ),
        }
    )


def eggs_html(difficulty: int = 5) -> str:
    return render_night_page(build_night_page(eggs_rows(difficulty)))


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="oeufs">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def test_the_page_with_eggs_keeps_the_page_rules_and_speaks_french() -> None:
    for html in (eggs_html(5), eggs_html(4)):
        assert_self_contained(html)
        assert ENGLISH.findall(visible_text(html)) == []


def test_the_section_sits_after_the_defensives_and_before_the_method() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', eggs_html())

    assert ids == ["wipes", "defensifs", "oeufs", "methode"]


def test_a_night_without_an_entry_has_no_eggs_section_and_no_eggs_method() -> None:
    html = render_night_page(build_night_page(rich_rows()))

    assert 'id="oeufs"' not in html
    assert "<b>Œufs.</b>" not in html


def test_a_night_whose_pulls_hold_no_egg_says_so() -> None:
    rows = rich_rows().model_copy(update={"eggs": EggRows(rule=RULE)})
    html = section(render_night_page(build_night_page(rows)))

    assert "Aucun œuf lu sur ces pulls" in html
    assert "<table" not in html


def test_the_table_has_eleven_columns_and_links_each_pull_to_its_map() -> None:
    html = section(eggs_html())
    table = html.split("</table>")[0]
    rows = re.findall(r"<tr><td.*?</tr>", table, flags=re.S)

    assert len(rows) == 3
    assert all(row.count("<td") == 11 for row in rows)
    assert re.findall(r'<a href="#(oeufs-p\d+)">', table) == ["oeufs-p1", "oeufs-p2", "oeufs-p2"]
    assert re.findall(r'<figure class="smp" id="(oeufs-p\d+)">', html) == ["oeufs-p1", "oeufs-p2"]


def test_every_figure_of_the_section_carries_a_badge() -> None:
    html = section(eggs_html())
    headers = re.findall(r'<th[^>]*class="num"[^>]*>(.*?)</th>', html, flags=re.S)

    # The table's four counts and five causes, the plan's pickups, and the carriers' two
    # series, share in the habit and five causes.
    assert len(headers) == 4 + 5 + 1 + 2 + 1 + 5
    assert all('class="badge"' in header for header in headers)
    assert set(re.findall(r'<span class="badge">(.*?)</span>', html)) <= BADGES
    assert "vipères arrivées" in html


def test_each_badge_says_whether_its_figure_is_measured_or_derived() -> None:
    """Design section 6.9: the carries, the pickups and the vipers' line are measured; the
    deliveries, the losses, the ground, the quarters and the habit are derived."""
    html = section(eggs_html())
    headers = re.findall(r'<th[^>]*>([^<]*?) <span class="badge">([^<]*)</span></th>', html)
    derived = "dérivé"
    causes = ["contact", "vague", "venin", "mort du porteur", "inconnue"]

    assert headers == [
        ("Portés", "mesuré"), ("Livrés", derived), ("Au sol", derived),
        ("Hors quart", derived),
        *((cause, derived) for cause in causes),
        ("Prises par pull", derived),
        ("Prises, série 1", "mesuré"), ("Prises, série 2", "mesuré"),
        ("Quart habituel", derived), ("Dans ce quart", derived),
        *((f"Perdus, {cause}", derived) for cause in causes),
    ]
    assert re.search(r'<p class="legend">.*<span class="badge">dérivé</span></p>', html)
    assert re.search(r'avant la perte\. <span class="badge">mesuré</span></p>', html)


def test_every_egg_mark_has_its_tooltip_and_a_keyboard_stop() -> None:
    html = eggs_html()
    marks = re.findall(r'<span class="em [^"]*"[^>]*>', html)
    tips = set(re.findall(r'<div class="tipc" id="(tip-o[^"]+)" role="tooltip" hidden>', html))

    assert len(marks) == 8
    assert set(re.findall(r'data-tip="(tip-o[^"]+)"', html)) == tips
    for mark in marks:
        assert 'tabindex="0"' in mark and 'role="img"' in mark and 'aria-label="' in mark


def test_a_mark_s_shape_colour_and_ring_say_its_series_its_fate_and_its_habit() -> None:
    marks = re.findall(r'<span class="em ([^"]*)"', section(eggs_html()))

    assert marks == [
        "e1 t-delivered", "e1 t-lost", "e1 t-delivered ring", "e1 t-delivered",
        "e1 t-delivered", "e1 t-lost", "e2 t-lost hollow", "e2 t-after_loss",
    ]


def test_a_lost_mark_names_its_cause_in_its_label_since_its_colour_does_not() -> None:
    labels = re.findall(r'<span class="em [^"]*t-lost[^"]*"[^>]*aria-label="([^"]*)"', eggs_html())

    assert [label.split(", ")[-2:] for label in labels] == [
        ["éclos", "contact"], ["éclos", "vague"], ["porteur mort", "mort du porteur"],
    ]


def test_the_marks_are_coloured_by_fate_as_the_palette_validator_passed_them() -> None:
    """Orange for an egg lost, whatever its cause, and blue for one still in hand at the loss,
    validated light and dark on every pair on 2026-12-22; one delivered takes the secondary
    ink. No other egg colour is left in the theme."""
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert re.findall(r"--eg\d:light-dark\([^)]*\)", theme) == [
        "--eg0:light-dark(#5b6370,#a0a7b2)",
        "--eg1:light-dark(#f47230,#e76624)",
        "--eg2:light-dark(#257de0,#338ced)",
    ]
    assert re.findall(r"\.t-[a-z_]+\{[^}]*\}", theme) == [
        ".t-delivered{--tone:var(--eg0)}",
        ".t-lost{--tone:var(--eg1)}",
        ".t-after_loss{--tone:var(--eg2)}",
    ]


def test_the_legend_names_the_three_fates_the_lost_carrier_the_series_and_the_ring() -> None:
    legend = re.search(r'<p class="legend">(.*?)</p>', section(eggs_html()), flags=re.S)

    assert legend is not None
    assert re.findall(r'<i class="em ([^"]*)"></i>([^<]*)</span>', legend.group(1)) == [
        ("e1 t-delivered", "livré"),
        ("e1 t-lost", "perdu"),
        ("e1 t-after_loss", "en main à la perte"),
        ("e1 t-lost hollow", "porteur mort"),
        ("e2 t-delivered", "série 2"),
        ("e1 t-delivered ring", "hors du quart habituel"),
    ]


def test_a_tooltip_names_the_carrier_the_line_the_fate_and_the_habit() -> None:
    html = eggs_html()
    tips = dict(re.findall(r'<div class="tipc" id="(tip-o[^"]+)"[^>]*>(.*?)</div>', html, re.S))

    assert "<b>Emberkin</b> · série 1, pris à 0:10" in tips["tip-o1-3"]
    assert "Hors de son quart habituel, haut" in tips["tip-o1-3"]
    assert "Quart droite, sur la ligne avec haut" in tips["tip-o1-4"]
    assert "éclos, contact" in tips["tip-o1-2"]
    # Pull 2's third carry has no position, so its marks are numbered 1, 2, 4 and 5.
    assert "porteur mort, mort du porteur" in tips["tip-o2-4"]
    assert "en main à la perte" in tips["tip-o2-5"]


def test_the_line_under_a_map_counts_the_ground_the_unplaced_and_the_eggs_past_the_loss() -> None:
    notes = re.findall(r'</div><p class="note">(.*?)</p></figure>', section(eggs_html()))

    assert notes == [
        "0 au sol · 0 sans position",
        "1 au sol · 1 sans position · 1 en main à la perte",
    ]


def test_the_plan_is_compared_at_its_difficulty_and_said_not_to_be_elsewhere() -> None:
    mythic = section(eggs_html(5))
    heroic = section(eggs_html(4))

    assert "Porteurs du plan" in mythic
    assert "Porteurs du plan" not in heroic
    assert "écrit pour le mode Mythique ; cette soirée est en Héroïque" in heroic


def test_the_carriers_table_names_the_habit_a_tie_or_too_few_pickups() -> None:
    tied = tuple(egg(1, 1, "Bríala", quarter) for quarter in ("haut", "haut", "bas", "bas"))
    html = section(render_night_page(build_night_page(eggs_rows(eggs=(*EGGS, *tied)))))

    assert '<td data-l="Quart habituel">haut</td>' in html
    assert '<td data-l="Quart habituel">égalité</td>' in html
    assert '<td data-l="Quart habituel">moins de 4 prises</td>' in html


def test_the_method_states_the_egg_thresholds_the_code_applies() -> None:
    text = visible_text(eggs_html())

    assert "plus de 35 secondes après la fin" in text
    assert "dans les 1,5 secondes qui suivent" in text
    assert "à moins de 3 yards d'un bras du X" in text
    assert "à 0,12 seconde au plus" in text
    assert "à partir de 4 ;" in text


def test_an_egg_still_in_hand_at_the_loss_is_carried_but_in_no_outcome_column() -> None:
    """Design section 6.1: a carry ending after the loss is a carry and a pickup. It is on its
    map in a tone of its own, in « portés » and among its carrier's pickups; only « livrés »
    and « perdus » leave it out."""
    html = section(eggs_html())
    table = html.split("</table>")[0]
    second = re.findall(r"<tr><td.*?</tr>", table, flags=re.S)[2]
    cells = re.findall(r'<td class="num" data-l="([^"]*)">(\d+)</td>', second)

    # Bríala's one egg is pull 2's series 2's third carry, beside one delivered and one lost
    # with its carrier.
    assert cells[:3] == [("Portés", "3"), ("Livrés", "1"), ("Perdus, contact", "0")]
    assert sum(int(count) for label, count in cells if label.startswith("Perdus")) == 1
    assert '<td data-l="Porteur">Bríala</td>' in html
    assert "e2 t-after_loss" in html


def test_the_page_writes_from_the_loaded_eggs(tmp_path: Path) -> None:
    store = provisioned(
        tmp_path / "raw", fight_ids=(22, 30), api=LabApi(debuffs=EGG_DEBUFFS, casts=EGG_CASTS)
    )
    load_into(tmp_path / "lab.duckdb", store, "ours", CODE)

    ulatek = write_night_page(tmp_path / "lab.duckdb", CODE, 3492, tmp_path / "out").path
    fangs = write_night_page(tmp_path / "lab.duckdb", CODE, 3421, tmp_path / "out").path

    html = ulatek.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert len(re.findall(r'<span class="em [^"]*"[^>]*>', html)) == 1
    assert "écrit pour le mode Mythique ; cette soirée est en Héroïque" in html
    assert 'id="oeufs"' not in fangs.read_text(encoding="utf-8")
```

In `tests/lab/test_lab_cli.py`, append:

```python


@pytest.mark.parametrize("command", ["night"])
def test_the_pages_refuse_an_egg_entry_they_cannot_apply_and_name_the_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, command: str
) -> None:
    two_nights_lab(tmp_path)
    broken = tmp_path / "eggs.toml"
    broken.write_text(BROKEN_EGGS, encoding="utf-8")
    monkeypatch.setattr("wowperf.lab.egg_rules.EGGS_PATH", broken)
    target = CODE if command == "night" else "3492"

    result = runner.invoke(
        app, ["lab", command, target, "--data-dir", str(tmp_path), "--out", str(tmp_path / "out")]
    )

    assert result.exit_code == 1
    assert str(broken) in plain(result.stderr)
    assert not (tmp_path / "out").exists()
```

Task 8 widens that parametrization to `["night", "boss"]`.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_egg_model.py tests/lab/test_egg_read.py tests/lab/test_night_eggs.py tests/lab/test_lab_cli.py -q`
Expected: collection errors, `ImportError: cannot import name 'CAUSE_ORDER' from 'wowperf.lab.egg_model'` and `cannot import name 'NO_EGGS'`; `test_the_pages_refuse_an_egg_entry_they_cannot_apply_and_name_the_file[night]` fails on its exit code (`assert 0 == 1`: the page is written, since `write_night_page` does not read the file) until Step 4.

- [ ] **Step 3: The model's night section**

In `src/wowperf/lab/egg_rules.py`, before `class EggRulesError`:

```python
NO_EGGS = EggRules()
"""No boss's entry: what a page reader is given when it is to draw no eggs section."""
```

In `src/wowperf/lab/egg_model.py`, the import block becomes:

```python
import math
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from enum import StrEnum

from wowperf.domain.base import Frozen
from wowperf.lab.egg_rules import EggRule
from wowperf.lab.eggs import EggCause, EggOutcome
from wowperf.lab.figures import Spread, clock, count_text, seconds_text, share, spread
```

and append:

```python


# --- The night page


MAP_HALF_YARDS = 46.0
"""Every map's reach from the room's centre, the same on every pull (design section 7.1)."""

ROOM_APOTHEM_YARDS = 43.0
"""The drawn octagon's distance from its centre to a wall: a schematic of the room, its walls
facing the four quarters, drawn under the pickups and measured by nothing."""

CAUSE_ORDER = (
    EggCause.CONTACT, EggCause.WAVE, EggCause.VENOM, EggCause.DEATH, EggCause.UNKNOWN
)
"""The causes in the order every table and legend lists them."""

LOST = (EggOutcome.HATCHED, EggOutcome.CARRIER_DIED)
"""The outcomes of a carried egg that was lost: it hatched, or its carrier died with it."""


def map_point(rule: EggRule, x: float, y: float) -> tuple[float, float]:
    """Where a pickup sits on a map, as percentages from its left and its bottom: the room
    turned so that haut is up and droite is right, clamped to the map's edge."""
    up = math.radians(rule.quarter("haut").toward_deg)
    right = math.radians(rule.quarter("droite").toward_deg)
    dx, dy = x - rule.centre_x, y - rule.centre_y
    across = dx * math.cos(right) + dy * math.sin(right)
    along = dx * math.cos(up) + dy * math.sin(up)
    return _on_map(across), _on_map(along)


def _on_map(yards: float) -> float:
    return round(min(max(50 + 50 * yards / MAP_HALF_YARDS, 0.0), 100.0), 2)


def _svg(across: float, along: float) -> str:
    return f"{_on_map(across):g} {100 - _on_map(along):g}"


ROOM_OUTLINE = " ".join(
    _svg(radius * math.cos(angle), radius * math.sin(angle))
    for radius in [ROOM_APOTHEM_YARDS / math.cos(math.pi / 8)]
    for angle in (math.pi / 8 + k * math.pi / 4 for k in range(8))
)
"""The octagon's corners in the map's SVG frame, y down: its walls face the quarters."""

ROOM_ARMS = " ".join(
    f"M50 50 L{_svg(ROOM_APOTHEM_YARDS * math.cos(angle), ROOM_APOTHEM_YARDS * math.sin(angle))}"
    for angle in (math.pi / 4 + k * math.pi / 2 for k in range(4))
)
"""The X between the quarters, from the centre to the octagon's diagonal walls."""


class SeriesRow(Frozen):
    """One row of the night's table: one pull's eggs of one series."""

    fight_id: int
    attempt: int
    anchor: str
    series: int
    carried: int
    delivered: int
    lost: tuple[int, ...]
    ground: int
    out_of_habit: int


class EggMark(Frozen):
    """One located pickup on a pull's map."""

    tip_id: str
    left: float
    bottom: float
    diamond: bool
    tone: str
    hollow: bool
    ring: bool
    carrier: str
    series: int
    clock: str
    quarter: str
    also: tuple[str, ...]
    outcome: EggOutcome
    cause: EggCause | None
    habit: str | None


class EggMap(Frozen):
    """One pull's map, and the line under it."""

    fight_id: int
    attempt: int
    anchor: str
    marks: tuple[EggMark, ...]
    ground: int
    unplaced: int
    after_loss: int


class PlanRow(Frozen):
    """One quarter of one series: the plan's carriers beside the pickups a pull."""

    series: int
    quarter: str
    planned: int
    pickups: Spread | None


class CarrierRow(Frozen):
    """One carrier over the night."""

    carrier: str
    pickups: tuple[int, ...]
    habit: Habit
    in_habit: int | None
    lost: tuple[int, ...]


class NightEggs(Frozen):
    """The night page's « Les œufs » section."""

    series: tuple[int, ...]
    causes: tuple[EggCause, ...]
    tones: tuple[str, ...]
    rows: tuple[SeriesRow, ...]
    maps: tuple[EggMap, ...]
    outline: str
    arms: str
    plan_shown: bool
    plan_difficulty: int
    plan: tuple[PlanRow, ...]
    carriers: tuple[CarrierRow, ...]
    hatched: int
    vipers: int
    habit_min: int
    series_gap: str
    pickup_within: str
    band_yards: str
    hatch_match: str


TONES = ("delivered", "lost", "after_loss")
"""A mark's colours, one per fate: a hue per cause would put six on a map, where any two
marks can sit side by side, and no six pass the palette validator's every-pair check. The
cause is in the table, the tooltip and the label."""


def tone_of(egg: EggFacts) -> str:
    """The colour a mark takes, its egg's fate: neutral for one delivered, one hue for one
    lost, whatever its cause, another for one still in hand at the loss."""
    if egg.outcome is EggOutcome.AFTER_LOSS:
        return "after_loss"
    return "lost" if egg.outcome in LOST else "delivered"


def _lost_by_cause(eggs: Iterable[EggFacts]) -> tuple[int, ...]:
    counts = Counter(egg.cause for egg in eggs if egg.outcome in LOST)
    return tuple(counts[cause] for cause in CAUSE_ORDER)


def _row(
    fight_id: int, attempt: int, series: int, eggs: Sequence[EggFacts],
    habit_of: Mapping[str, Habit],
) -> SeriesRow:
    carried = [egg for egg in eggs if is_carried(egg)]
    return SeriesRow(
        fight_id=fight_id,
        attempt=attempt,
        anchor=f"oeufs-p{fight_id}",
        series=series,
        carried=len(carried),
        delivered=sum(1 for egg in carried if egg.outcome is EggOutcome.DELIVERED),
        lost=_lost_by_cause(carried),
        ground=sum(1 for egg in eggs if egg.outcome is EggOutcome.GROUND),
        out_of_habit=sum(
            1 for egg in carried
            if egg.carrier is not None and in_habit(egg, habit_of.get(egg.carrier)) is False
        ),
    )


def _mark(rule: EggRule, egg: EggFacts, number: int, habit: Habit | None) -> EggMark | None:
    if egg.carrier is None or egg.pickup_x is None or egg.pickup_y is None:
        return None
    if egg.quarter is None or egg.pickup_ms is None:
        return None
    left, bottom = map_point(rule, egg.pickup_x, egg.pickup_y)
    out = in_habit(egg, habit) is False
    return EggMark(
        tip_id=f"tip-o{egg.fight_id}-{number}",
        left=left,
        bottom=bottom,
        diamond=egg.series > 1,
        tone=tone_of(egg),
        hollow=egg.outcome is EggOutcome.CARRIER_DIED,
        ring=out,
        carrier=egg.carrier,
        series=egg.series,
        clock=clock(egg.pickup_ms),
        quarter=egg.quarter,
        also=egg.also_quarters,
        outcome=egg.outcome,
        cause=egg.cause,
        habit=habit.quarter if out and habit is not None else None,
    )


def _map(
    rule: EggRule, fight_id: int, attempt: int, eggs: Sequence[EggFacts],
    habit_of: Mapping[str, Habit],
) -> EggMap:
    carried = [egg for egg in eggs if is_carried(egg)]
    marks = [
        mark
        for number, egg in enumerate(carried, start=1)
        if (mark := _mark(rule, egg, number, habit_of.get(egg.carrier or ""))) is not None
    ]
    return EggMap(
        fight_id=fight_id,
        attempt=attempt,
        anchor=f"oeufs-p{fight_id}",
        marks=tuple(marks),
        ground=sum(1 for egg in eggs if egg.outcome is EggOutcome.GROUND),
        unplaced=len(carried) - len(marks),
        after_loss=sum(1 for egg in eggs if egg.outcome is EggOutcome.AFTER_LOSS),
    )


def _plan(
    rule: EggRule, by_pull: Mapping[int, Sequence[EggFacts]], series: Sequence[int]
) -> tuple[PlanRow, ...]:
    rows: list[PlanRow] = []
    for number in series:
        holding = [
            [egg for egg in eggs if egg.series == number and is_carried(egg)]
            for eggs in by_pull.values()
            if any(egg.series == number for egg in eggs)
        ]
        rows.extend(
            PlanRow(
                series=number,
                quarter=quarter.name,
                planned=quarter.planned,
                pickups=spread(
                    [sum(1 for egg in eggs if egg.quarter == quarter.name) for eggs in holding],
                    count_text,
                ),
            )
            for quarter in rule.quarters
        )
    return tuple(rows)


def _carriers(
    eggs: Sequence[EggFacts], series: Sequence[int], habit_of: Mapping[str, Habit]
) -> tuple[CarrierRow, ...]:
    carried = [egg for egg in eggs if is_carried(egg)]
    names = sorted({egg.carrier for egg in carried if egg.carrier is not None})
    rows: list[CarrierRow] = []
    for name in names:
        own = [egg for egg in carried if egg.carrier == name]
        habit = habit_of[name]
        judged = [state for egg in own if (state := in_habit(egg, habit)) is not None]
        rows.append(
            CarrierRow(
                carrier=name,
                pickups=tuple(sum(1 for egg in own if egg.series == number) for number in series),
                habit=habit,
                in_habit=share(sum(judged), len(judged)) if judged else None,
                lost=_lost_by_cause(own),
            )
        )
    return tuple(rows)


def build_night_eggs(
    rows: EggRows, attempts: Mapping[int, int], difficulty: int
) -> NightEggs:
    """The night's eggs section. `attempts` numbers each pull of the night, by fight id, as
    the page's pull table does; a pull it does not number is left out."""
    rule = rows.rule
    by_pull: dict[int, list[EggFacts]] = {}
    for egg in rows.eggs:
        if egg.fight_id in attempts:
            by_pull.setdefault(egg.fight_id, []).append(egg)
    ordered = sorted(by_pull, key=lambda fight_id: attempts[fight_id])
    every = [egg for fight_id in ordered for egg in by_pull[fight_id]]
    habit_of = habits(every)
    series = tuple(sorted({egg.series for egg in every}))
    return NightEggs(
        series=series,
        causes=CAUSE_ORDER,
        tones=TONES,
        rows=tuple(
            _row(
                fight_id, attempts[fight_id], number,
                [egg for egg in by_pull[fight_id] if egg.series == number], habit_of,
            )
            for fight_id in ordered
            for number in sorted({egg.series for egg in by_pull[fight_id]})
        ),
        maps=tuple(
            _map(rule, fight_id, attempts[fight_id], by_pull[fight_id], habit_of)
            for fight_id in ordered
        ),
        outline=ROOM_OUTLINE,
        arms=ROOM_ARMS,
        plan_shown=difficulty == rule.plan_difficulty,
        plan_difficulty=rule.plan_difficulty,
        plan=_plan(rule, {fight_id: by_pull[fight_id] for fight_id in ordered}, series),
        carriers=_carriers(every, series, habit_of),
        hatched=sum(
            1 for egg in every if egg.outcome in (EggOutcome.HATCHED, EggOutcome.GROUND)
        ),
        vipers=sum(viper.arrived for viper in rows.vipers if viper.fight_id in attempts),
        habit_min=HABIT_MIN,
        series_gap=seconds_text(rule.series_gap_ms),
        pickup_within=seconds_text(rule.pickup_within_ms),
        band_yards=count_text(rule.band_yards),
        hatch_match=seconds_text(rule.hatch_match_ms),
    )
```

Run: `uv run pytest tests/lab/test_egg_model.py -q`
Expected: all pass.

- [ ] **Step 4: Read the eggs into the night's rows and page**

In `src/wowperf/lab/night.py`, the egg rules import becomes `from wowperf.lab.egg_rules import NO_EGGS, EggRule, EggRules, load_egg_rules`, and `read_night`'s signature and docstring become:

```python
def read_night(
    con: Connection, report_code: str, boss: BossPulls, eggs: EggRules = NO_EGGS
) -> NightRows:
    """Everything the page draws for `boss`, at the difficulty of its first pull.

    The wipe-call rule is read from that first pull too: one load reads a whole
    report under one data file, so every pull of the boss carries the same rule.
    The eggs are read under the boss's entry in `eggs`, the data file as it is now.
    """
```

Its `return NightRows(...)` gains, after `suicide=suicide, lead_ms=lead_ms,`:

```python
        eggs=read_eggs(con, eggs.rule_for(boss.encounter_id), OURS, scope),
```

In `write_night_page`, add `eggs = load_egg_rules()` just before `try:\n        con = connect(database)`, and `rows = read_night(con, report_code, chosen)` becomes `rows = read_night(con, report_code, chosen, eggs)`. The file is read before the database opens, so a broken entry refuses the page before anything is read or written.

In `src/wowperf/lab/night_model.py`, add `from wowperf.lab.egg_model import EggRows, NightEggs, build_night_eggs` after `from wowperf.domain.base import Frozen`; `NightRows` gains a last field `eggs: EggRows | None = None`; `NightPage` gains a last field `eggs: NightEggs | None = None`; and `build_night_page`'s `NightPage(...)` gains, after `cascade_seconds=seconds_text(CASCADE_HALF_WINDOW_MS),`:

```python
        eggs=(
            None
            if rows.eggs is None
            else build_night_eggs(
                rows.eggs,
                {pull.fight_id: attempt for attempt, pull in enumerate(pulls, start=1)},
                rows.difficulty,
            )
        ),
```

`pulls` there is the list already sorted by start, so an egg's pull carries the number the page's
pull table gives it.

- [ ] **Step 5: The kit, the theme and the template**

In `src/wowperf/lab/pages/kit.html.j2`, before the `bar` macro:

```jinja
{% macro egg_cause(cause) %}{% if cause == "contact" %}contact{% elif cause == "wave" %}vague{% elif cause == "venom" %}venin{% elif cause == "death" %}mort du porteur{% elif cause == "unknown" %}inconnue{% endif %}{% endmacro %}
{% macro egg_tone(tone) %}{% if tone == "delivered" %}livré{% elif tone == "lost" %}perdu{% elif tone == "after_loss" %}en main à la perte{% endif %}{% endmacro %}
{% macro egg_fate(mark) %}{% if mark.outcome == "delivered" %}livré{% elif mark.outcome == "hatched" %}éclos, {{ egg_cause(mark.cause) }}{% elif mark.outcome == "after_loss" %}en main à la perte{% else %}porteur mort, {{ egg_cause(mark.cause) }}{% endif %}{% endmacro %}
{% macro egg_mark(mark) %}<span class="em {{ "e2" if mark.diamond else "e1" }} t-{{ mark.tone }}{% if mark.hollow %} hollow{% endif %}{% if mark.ring %} ring{% endif %}" style="left:{{ mark.left }}%;bottom:{{ mark.bottom }}%" tabindex="0" role="img" aria-label="{{ mark.carrier }}, série {{ mark.series }}, pris à {{ mark.clock }}, quart {{ mark.quarter }}, {{ egg_fate(mark) }}" data-tip="{{ mark.tip_id }}"></span>{% endmacro %}
```

In `src/wowperf/lab/pages/theme.css`, before the line `:root[data-theme=light]{color-scheme:light}`:

```css
:root{--eg0:light-dark(#5b6370,#a0a7b2);--eg1:light-dark(#f47230,#e76624);--eg2:light-dark(#257de0,#338ced)}
```

and at the end of the file:

```css
.alt+.alt{border-top:1px solid var(--line)}
.eb{position:relative;aspect-ratio:1;border:1px solid var(--line);border-radius:6px;background:var(--bg)}
.room{position:absolute;inset:0;width:100%;height:100%}
.room polygon{fill:none;stroke:var(--ink2);stroke-width:.6}
.room path{fill:none;stroke:var(--ink2);stroke-width:.4;stroke-dasharray:1.5 1.5}
.em{position:absolute;width:10px;height:10px;margin:0 0 -5px -5px;border-radius:50%;background:var(--tone);box-shadow:0 0 0 1.5px var(--bg)}
.em.e2{border-radius:1px;transform:rotate(45deg)}
.em.hollow{background:var(--bg);box-shadow:inset 0 0 0 2.5px var(--tone),0 0 0 1.5px var(--bg)}
.em.ring{box-shadow:0 0 0 1.5px var(--bg),0 0 0 3.5px var(--ink)}
.em.hollow.ring{box-shadow:inset 0 0 0 2.5px var(--tone),0 0 0 1.5px var(--bg),0 0 0 3.5px var(--ink)}
.em::after{content:"";position:absolute;inset:-5px}
.em:focus-visible{outline:2px solid var(--ink);outline-offset:3px}
.legend .em{position:relative;display:inline-block;margin:0 6px 0 0;vertical-align:-1px}
.t-delivered{--tone:var(--eg0)}
.t-lost{--tone:var(--eg1)}
.t-after_loss{--tone:var(--eg2)}
```

`.alt+.alt` draws a rule between two shaded bands: the eggs band is shaded and sits beside the
shaded method band here, and beside the shaded level band on the boss page.

In `src/wowperf/lab/pages/night.html.j2`, before `<section class="band alt" id="methode">`:

```jinja
{% if page.eggs %}
{% set eggs = page.eggs %}
<section class="band alt" id="oeufs">
<div class="wrap">
<h2>Les œufs</h2>
<p class="note">Chaque œuf de la première phase 1, pull par pull et série par série, jusqu'à la perte du pull. Porté : une coquille posée sur un joueur, finie avant la perte ou encore en main à la perte. Livré : la coquille retirée sans éclosion ni mort du porteur lue à sa fin. Perdu : une éclosion lue à la fin de la coquille, ou le porteur mort avec elle, par cause. Un œuf encore en main à la perte n'est ni livré ni perdu. Au sol : une éclosion qu'aucune coquille n'explique. Hors quart : une prise hors du quart habituel de son porteur.</p>
{% if eggs.rows %}
<div class="card scroll">
<table class="stack">
<thead><tr><th rowspan="2">Pull</th><th rowspan="2">Série</th><th rowspan="2" class="num">Portés {{ kit.badge("measured") }}</th><th rowspan="2" class="num">Livrés {{ kit.badge("derived") }}</th><th colspan="{{ eggs.causes|length }}">Perdus, par cause</th><th rowspan="2" class="num">Au sol {{ kit.badge("derived") }}</th><th rowspan="2" class="num">Hors quart {{ kit.badge("derived") }}</th></tr>
<tr>{% for cause in eggs.causes %}<th class="num">{{ kit.egg_cause(cause) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for row in eggs.rows %}
<tr><td data-l="Pull"><a href="#{{ row.anchor }}">{{ row.attempt }}</a></td><td data-l="Série">{{ row.series }}</td><td class="num" data-l="Portés">{{ row.carried }}</td><td class="num" data-l="Livrés">{{ row.delivered }}</td>{% for count in row.lost %}<td class="num" data-l="Perdus, {{ kit.egg_cause(eggs.causes[loop.index0]) }}">{{ count }}</td>{% endfor %}<td class="num" data-l="Au sol">{{ row.ground }}</td><td class="num" data-l="Hors quart">{{ row.out_of_habit }}</td></tr>
{% endfor %}
</tbody>
</table>
</div>
<h3>Où chaque œuf a été pris</h3>
<p class="note">Une carte par pull, toutes à la même échelle, le côté du boss en haut. Rond : série 1 ; losange : séries suivantes. La couleur dit ce que l'œuf est devenu : livré, perdu, ou encore en main à la perte ; la cause d'un œuf perdu est dans son infobulle et dans le tableau. Un contour seul, que son porteur est mort avec lui ; un anneau, une prise hors du quart habituel de son porteur. La salle est dessinée, pas mesurée.</p>
<p class="legend">{% for tone in eggs.tones %}<span><i class="em e1 t-{{ tone }}"></i>{{ kit.egg_tone(tone) }}</span>{% endfor %}<span><i class="em e1 t-lost hollow"></i>porteur mort</span><span><i class="em e2 t-delivered"></i>série 2</span><span><i class="em e1 t-delivered ring"></i>hors du quart habituel</span>{{ kit.badge("derived") }}</p>
<div class="sm">
{% for map in eggs.maps %}
<figure class="smp" id="{{ map.anchor }}"><figcaption>Pull {{ map.attempt }}</figcaption><div class="eb"><svg class="room" viewBox="0 0 100 100" aria-hidden="true" focusable="false"><polygon points="{{ eggs.outline }}"/><path d="{{ eggs.arms }}"/></svg>{% for mark in map.marks %}{{ kit.egg_mark(mark) }}{% endfor %}</div><p class="note">{{ map.ground }} au sol · {{ map.unplaced }} sans position{% if map.after_loss %} · {{ map.after_loss }} en main à la perte{% endif %}</p></figure>
{% endfor %}
</div>
<h3>Les quarts contre le plan</h3>
{% if eggs.plan_shown %}
<p class="note">Pour chaque série, les porteurs que le plan met dans chaque quart, et les prises qu'on y a lues par pull, sur les pulls qui ont vu la série.</p>
<div class="card scroll">
<table class="stack">
<thead><tr><th>Série</th><th>Quart</th><th>Porteurs du plan</th><th class="num">Prises par pull {{ kit.badge("derived") }}</th></tr></thead>
<tbody>
{% for row in eggs.plan %}
<tr><td data-l="Série">{{ row.series }}</td><td data-l="Quart">{{ row.quarter }}</td><td data-l="Porteurs du plan">{{ row.planned }}</td><td class="num" data-l="Prises par pull">{% if row.pickups %}{{ kit.spread_text(row.pickups) }}{% else %}—{% endif %}</td></tr>
{% endfor %}
</tbody>
</table>
</div>
{% else %}
<p class="note">Le plan des porteurs est écrit pour le mode {{ kit.difficulty(eggs.plan_difficulty) }} ; cette soirée est en {{ kit.difficulty(page.difficulty) }}, il ne lui est pas comparé.</p>
{% endif %}
<h3>Les porteurs sur la soirée</h3>
<div class="card scroll">
<table class="stack">
<thead><tr><th>Porteur</th>{% for number in eggs.series %}<th class="num">Prises, série {{ number }} {{ kit.badge("measured") }}</th>{% endfor %}<th>Quart habituel {{ kit.badge("derived") }}</th><th class="num">Dans ce quart {{ kit.badge("derived") }}</th>{% for cause in eggs.causes %}<th class="num">Perdus, {{ kit.egg_cause(cause) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for row in eggs.carriers %}
<tr><td data-l="Porteur">{{ row.carrier }}</td>{% for count in row.pickups %}<td class="num" data-l="Prises, série {{ eggs.series[loop.index0] }}">{{ count }}</td>{% endfor %}<td data-l="Quart habituel">{% if row.habit.state == "set" %}{{ row.habit.quarter }}{% elif row.habit.state == "tie" %}égalité{% else %}moins de {{ eggs.habit_min }} prises{% endif %}</td><td class="num" data-l="Dans ce quart">{% if row.in_habit is not none %}{{ row.in_habit }} %{% else %}—{% endif %}</td>{% for count in row.lost %}<td class="num" data-l="Perdus, {{ kit.egg_cause(eggs.causes[loop.index0]) }}">{{ count }}</td>{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
</div>
<p class="note">Contrôle : {{ eggs.hatched }} éclosions lues, en coquille ou au sol, pour {{ eggs.vipers }} vipères arrivées dans la même phase avant la perte. {{ kit.badge("measured") }}</p>
{% else %}
<p class="note">Aucun œuf lu sur ces pulls : aucune coquille posée dans leur première phase 1 avant la perte, ou des pulls chargés sans le flux des débuffs.</p>
{% endif %}
</div>
</section>
{% endif %}
```

in the method list, before `<li><b>Ce qui n'est pas ici.</b>`:

```jinja
{% if page.eggs %}
<li><b>Œufs.</b> Lus dans la première phase 1 de chaque pull, jusqu'à sa perte. Une série commence quand une coquille est posée plus de {{ page.eggs.series_gap }} secondes après la fin de toutes celles d'avant. La prise est la première position du porteur dans les {{ page.eggs.pickup_within }} secondes qui suivent sa coquille ; son quart est celui que le X de la salle lui donne, et elle est sur la ligne à moins de {{ page.eggs.band_yards }} yards d'un bras du X. Une éclosion est lue à {{ page.eggs.hatch_match }} seconde au plus de la fin d'une coquille ; sa cause est le débuff, le coup fatal ou le coup reçu du porteur à cet instant, sinon sa mort, sinon inconnue. Le quart habituel d'un porteur est celui de la plupart de ses prises situées sur la soirée, à partir de {{ page.eggs.habit_min }} ; une égalité n'en donne pas. La salle, ses quarts et le plan viennent de <code>data/lab/eggs.toml</code>.</li>
{% endif %}
```

and in the tooltips, after the pulls' outer `{% endfor %}` and before the closing `</div>` of
`<div class="tips">`:

```jinja
{% if page.eggs %}
{% for map in page.eggs.maps %}
{% for mark in map.marks %}
{% call kit.tip(mark.tip_id) %}<b>{{ mark.carrier }}</b> · série {{ mark.series }}, pris à {{ mark.clock }}<br>Quart {{ mark.quarter }}{% if mark.also %}, sur la ligne avec {{ mark.also|join(", ") }}{% endif %}<br>{{ kit.egg_fate(mark) }}{% if mark.habit %}<br>Hors de son quart habituel, {{ mark.habit }}{% endif %}{% endcall %}
{% endfor %}
{% endfor %}
{% endif %}
```

- [ ] **Step 6: Run green**

Run: `uv run pytest tests/lab/test_egg_model.py tests/lab/test_egg_read.py tests/lab/test_night_eggs.py tests/lab/test_lab_cli.py tests/lab/test_night_page.py tests/lab/test_night_read.py tests/lab/test_kit.py -q`
Expected: all pass. The night page tests without eggs are unchanged: their rows carry no eggs.

- [ ] **Step 7: Validate the palette**

Invoke the `dataviz` skill with the Skill tool and run the palette validator it ships, with the
arguments its own instructions give and `--pairs all` (a map's marks can sit side by side), on
the two hues in their order (perdu, en main à la perte): light `#f47230 #257de0` on `#ffffff`, then
dark `#e76624 #338ced` on `#121417`. Both are the kit's (`--k2`, `--k1`) and the default palette's
first two slots, which that palette validates on every pair. The neutral « livré » (`--eg0`, the
kit's `--ink2`) stays out of the list: the script fails a gray on its chroma floor and says that a
gray meant as a neutral does not go in a categorical list.

Expected, as run on 2026-12-22:
- light, no check fails: CVD separation ΔE 26.6 (protan), normal-vision ΔE 35.2; the contrast
  check warns that the orange sits at 2.88:1 on white, which obliges visible labels or a table
  view, and the page gives both, the table by pull and each mark's tooltip and label;
- dark, every check passes: CVD separation ΔE 27.5 (protan), normal-vision ΔE 33.3, both hues
  above 3:1.

If a check fails, change only the failing `--egN` value in `theme.css`, run the script again, and
keep both runs' verdicts for the commit body.

- [ ] **Step 8: Look at the page at 1280 px and on a phone**

Design §7.3: the table by pull has eleven columns and stays inside the section's width. Write the
integration test's page where it is kept:

Run: `uv run pytest tests/lab/test_night_eggs.py::test_the_page_writes_from_the_loaded_eggs -q --basetemp=C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/eggs-page`

Find the written `cW38jmwdnZfbHVL4-3492.html` (the fixture files its raid under the canonical
report's code) under that directory with the Glob tool (pattern
`**/out/*3492*.html`), then serve its directory in the background with
`uv run python -m http.server 8765 --directory <that out directory>` (run it with
`run_in_background`) and open `http://localhost:8765/<file name>?v=1` in the browser pane: a
query string never used before, because the pane can serve an old snapshot. Resize the pane
to 1280 by 800, then run in the page:

```javascript
[document.documentElement.scrollWidth <= document.documentElement.clientWidth,
 [...document.querySelectorAll('#oeufs .card')].every(c => c.scrollWidth <= c.clientWidth + 1)]
```

Expected: `[true, true]`. Then look at the bands below the wipes: the plain defensives band, then
the eggs band and the method band, both shaded, which `.alt+.alt` parts with a rule. Take a screenshot across that boundary and check that the rule is
visible in light and in dark (`resize_window` with `colorScheme`), that it is the only line between
the two, and that the two bands still read as two sections, not one. Then the `mobile` preset
(375 px), reload, and the first value again: `true`, with the tables stacked by the lab's
`table.stack` rule. Hover one mark and focus another with the keyboard: each shows its tooltip.
Reset the pane with the `desktop` preset and stop the server by its task id. If a check fails, fix
the CSS in `theme.css` and run Steps 6 and 8 again. The boss page's eggs band, beside its shaded
level band, is written in Task 8, which looks at it the same way.

- [ ] **Step 9: Lint, type-check, the whole suite**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: clean, clean, all pass.

- [ ] **Step 10: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task7.txt` (add the
palette script's verdicts, light and dark, as a last paragraph before the trailer):

```
Show each night's eggs on its lab page

The section counts each pull's eggs by series: carried, delivered, lost
by cause, left on the ground and picked up out of habit, each linked to
the pull's map. The maps share one scale with the boss's side up; a
mark's shape is its series, its colour its egg's fate (delivered, lost,
or still in hand at the loss), a hollow mark an egg lost with its
carrier, a ring a pickup out of the carrier's habitual quarter. A hue
per cause failed the palette validator on every pair, which a map
meets, so the cause is named in each mark's tooltip and label and in
the table instead. An egg still in hand at the loss is a carry, in no
outcome column. The raid's plan is compared at
its own difficulty only, then each carrier is read over the night, and
the hatches are set beside the vipers that came out of them.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/egg_rules.py src/wowperf/lab/egg_model.py src/wowperf/lab/night.py src/wowperf/lab/night_model.py src/wowperf/lab/pages/kit.html.j2 src/wowperf/lab/pages/theme.css src/wowperf/lab/pages/night.html.j2 tests/lab/test_egg_model.py tests/lab/test_egg_read.py tests/lab/test_night_eggs.py tests/lab/test_lab_cli.py
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task7.txt
```

---
### Task 8: The boss page's « Les œufs »

**Files:**
- Modify: `src/wowperf/lab/egg_model.py` (the boss section)
- Modify: `src/wowperf/lab/boss.py` (`read_boss`, `write_boss_page`)
- Modify: `src/wowperf/lab/boss_model.py` (`BossRows.eggs`, `BossPage.eggs`, `build_boss_page`)
- Modify: `src/wowperf/lab/pages/boss.html.j2`
- Test: `tests/lab/test_egg_model.py`, `tests/lab/test_egg_read.py`, `tests/lab/test_boss_eggs.py` (create), `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: `EggRows`, `habits`, `in_habit`, `is_carried`, `CAUSE_ORDER`, `LOST` (Tasks 6, 7); `read_eggs`, `NO_EGGS` (Tasks 6, 7); `figures.rate_text`, `spread`; the boss page's `nights` (its `NightColumn`s, in order).
- Produces:
  - In `egg_model`: `BossEggSeries(series: int, carried: tuple[Spread | None, ...], delivered: tuple[int | None, ...], lost: tuple[tuple[str | None, ...], ...], in_habit: tuple[int | None, ...])`, one value per night; `BossEggs(causes: tuple[EggCause, ...], series: tuple[BossEggSeries, ...])`; `build_boss_eggs(rows: EggRows, nights: Sequence[str]) -> BossEggs`, `nights` the report codes in the page's order. The carries a pull count an egg still in hand at the loss; the share delivered is read over the carries whose outcome was read, so it leaves that egg out.
  - `boss.read_boss(con, choice, eggs: EggRules = NO_EGGS) -> BossRows`; `write_boss_page` reads `load_egg_rules()` before it opens the database.
  - `BossRows.eggs: EggRows | None = None`; `BossPage.eggs: BossEggs | None = None`.

The habitual quarter is a night's (design §6.7): each night's share of pickups in it is computed
over that night's eggs alone. A night's column holds figures of both kinds, so each row's label
carries its badge: the carries a pull **mesuré**, the rest **dérivé** (design §6.9).

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_egg_model.py`, add `build_boss_eggs,` to the import from `wowperf.lab.egg_model`, after `ViperFacts,`, and append:

```python


# --- The boss page


def test_the_boss_page_reads_each_series_night_by_night() -> None:
    later = [e.model_copy(update={"report_code": OTHER}) for e in NIGHT if e.fight_id == 22]
    rows = EggRows(rule=RULE, eggs=(*NIGHT, *later))

    section = build_boss_eggs(rows, [CODE, OTHER])

    first, second = section.series
    assert first.series == 1
    assert first.carried == (
        Spread(median="3", low="2", high="4", count=2),
        Spread(median="4", low="4", high="4", count=1),
    )
    assert first.delivered == (67, 75)
    assert first.lost[0] == ("0,50", "1,00")
    assert first.lost[1] == ("0,50", "0,00")
    # The first night's series 1 holds four of Emberkin's pickups, three in haut or on its
    # line; the second night holds three, too few for a habit.
    assert first.in_habit == (75, None)
    # Series 2's three carries hold one still in hand at the loss: it is carried, and the
    # share delivered is read over the two whose outcome was read.
    assert second.carried == (Spread(median="3", low="3", high="3", count=1), None)
    assert second.delivered == (50, None)
    assert second.lost[3] == ("1,00", None)
```

In `tests/lab/test_egg_read.py`, add `from wowperf.lab.boss import BossChoice, read_boss` before `from wowperf.lab.egg_model import EggFacts, ViperFacts`, and append:

```python


def test_the_boss_reads_the_eggs_of_every_night_of_ours_at_its_difficulty(
    con: Connection,
) -> None:
    choice = BossChoice(ENCOUNTER, "Ula'tek", 5)

    with_eggs = read_boss(con, choice, load_egg_rules())

    assert with_eggs.eggs is not None
    assert [(egg.fight_id, egg.carrier) for egg in with_eggs.eggs.eggs] == [
        (1, "Emberkin"), (1, None), (2, "Stonewake")
    ]
    assert read_boss(con, choice).eggs is None
```

Create `tests/lab/test_boss_eggs.py`:

```python
# ABOUTME: The boss page's eggs section: one column per night of ours, each series' carries,
# ABOUTME: deliveries, losses by cause and habit, and the sentence on why no guild is compared.

import re
from pathlib import Path

from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_boss_page import level_rows
from tests.lab.test_egg_model import NIGHT, RULE
from tests.lab.test_eggs_stored import EGG_CASTS, EGG_DEBUFFS
from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
from wowperf.lab.boss import write_boss_page
from wowperf.lab.boss_model import BossRows, build_boss_page
from wowperf.lab.egg_model import EggRows
from wowperf.lab.pages.render import render_boss_page
from wowperf.lab.store import load_into

NIGHTS = {22: "a16", 30: "b17"}
"""The model test's two pulls, filed under the boss page fixture's two nights."""


def eggs_rows(eggs: EggRows | None = None) -> BossRows:
    filed = tuple(egg.model_copy(update={"report_code": NIGHTS[egg.fight_id]}) for egg in NIGHT)
    return level_rows().model_copy(
        update={"eggs": EggRows(rule=RULE, eggs=filed) if eggs is None else eggs}
    )


def eggs_html(eggs: EggRows | None = None) -> str:
    return render_boss_page(build_boss_page(eggs_rows(eggs)))


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="oeufs">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def table(html: str) -> dict[tuple[str, int], tuple[str, list[str]]]:
    """Each row of the section's table, by its label and its place: its badge and its cells."""
    rows = re.findall(
        r'<tr><td[^>]*>([^<]*?) <span class="badge">([^<]*)</span></td>(.*?)</tr>',
        section(html), flags=re.S,
    )
    return {
        (label, index): (badge, re.findall(r'<td class="num"[^>]*>(.*?)</td>', values))
        for index, (label, badge, values) in enumerate(rows)
    }


def test_the_page_with_eggs_keeps_the_page_rules_and_speaks_french() -> None:
    html = eggs_html()

    assert_self_contained(html)
    assert ENGLISH.findall(visible_text(html)) == []
    assert set(re.findall(r'<span class="badge">(.*?)</span>', html)) <= BADGES


def test_the_section_sits_between_our_damage_and_the_kills_of_our_level() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', eggs_html())

    assert ids == [
        "soirees", "mur", "tueurs", "joueurs", "adds", "degats", "oeufs", "niveau", "methode"
    ]


def test_each_night_has_a_column_and_each_row_the_badge_of_its_kind() -> None:
    """Design section 6.9: the carries a pull are measured, the rest derived. The badge sits
    on each row's label, since a night's column holds both kinds."""
    html = eggs_html()
    headers = re.findall(r'<th class="num">(.*?)</th>', section(html), flags=re.S)
    rows = table(html)

    assert len(headers) == 2
    assert not any('class="badge"' in header for header in headers)
    assert [(label, badge) for (label, _), (badge, _) in rows.items()][:8] == [
        ("Portés par pull", "mesuré"), ("Livrés", "dérivé"),
        ("Perdus par pull, contact", "dérivé"), ("Perdus par pull, vague", "dérivé"),
        ("Perdus par pull, venin", "dérivé"), ("Perdus par pull, mort du porteur", "dérivé"),
        ("Perdus par pull, inconnue", "dérivé"), ("Dans le quart habituel", "dérivé"),
    ]


def test_each_series_reads_its_carries_deliveries_losses_and_habit_night_by_night() -> None:
    rows = table(eggs_html())
    cells = {key: values for key, (_, values) in rows.items()}

    assert [label for label, _ in rows] == [
        "Portés par pull", "Livrés", "Perdus par pull, contact", "Perdus par pull, vague",
        "Perdus par pull, venin", "Perdus par pull, mort du porteur",
        "Perdus par pull, inconnue", "Dans le quart habituel",
    ] * 2
    assert cells[("Portés par pull", 0)] == ["4", "2"]
    assert cells[("Livrés", 1)] == ["75 %", "50 %"]
    assert cells[("Perdus par pull, contact", 2)] == ["1,00", "0,00"]
    assert cells[("Dans le quart habituel", 7)] == ["—", "—"]
    # The second night's series 2: three carries, one still in hand at the loss, so one
    # delivered of the two whose outcome was read.
    assert cells[("Portés par pull", 8)] == ["—", "3"]
    assert cells[("Livrés", 9)] == ["—", "50 %"]
    assert cells[("Perdus par pull, mort du porteur", 13)] == ["—", "1,00"]


def test_the_kills_of_our_level_say_why_they_hold_no_eggs() -> None:
    html = eggs_html()
    level = re.search(r'id="niveau">(.*?)</section>', html, flags=re.S)

    assert level is not None
    assert "le flux des débuffs des autres guildes n'est pas téléchargé" in level.group(1)
    assert "<b>Œufs.</b>" in html


def test_a_boss_without_an_entry_has_no_eggs_section_and_no_sentence() -> None:
    html = render_boss_page(build_boss_page(level_rows()))

    assert 'id="oeufs"' not in html
    assert "débuffs des autres guildes" not in html
    assert "<b>Œufs.</b>" not in html


def test_a_boss_whose_pulls_hold_no_egg_says_so() -> None:
    html = section(eggs_html(EggRows(rule=RULE)))

    assert "Aucun œuf lu sur nos pulls de ce boss à cette difficulté." in html
    assert "<table" not in html


def test_the_page_writes_from_the_loaded_eggs(tmp_path: Path) -> None:
    store = provisioned(
        tmp_path / "raw", fight_ids=(22, 30), api=LabApi(debuffs=EGG_DEBUFFS, casts=EGG_CASTS)
    )
    load_into(tmp_path / "lab.duckdb", store, "ours", CODE)

    html = write_boss_page(tmp_path / "lab.duckdb", 3492, None, tmp_path / "out").path.read_text(
        encoding="utf-8"
    )

    assert_self_contained(html)
    cells = {key: values for key, (_, values) in table(html).items()}
    # The loaded pull's series 1: two carries, one delivered, one hatched by contact; its
    # series 2: one carry, delivered. One located pickup reads no habit.
    assert cells[("Portés par pull", 0)] == ["2"]
    assert cells[("Livrés", 1)] == ["50 %"]
    assert cells[("Perdus par pull, contact", 2)] == ["1,00"]
    assert cells[("Dans le quart habituel", 7)] == ["—"]
    assert cells[("Portés par pull", 8)] == ["1"]
    assert cells[("Livrés", 9)] == ["100 %"]
```

In `tests/lab/test_lab_cli.py`, the parametrization of `test_the_pages_refuse_an_egg_entry_they_cannot_apply_and_name_the_file` becomes `@pytest.mark.parametrize("command", ["night", "boss"])`.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_egg_model.py tests/lab/test_egg_read.py tests/lab/test_boss_eggs.py tests/lab/test_lab_cli.py -q`
Expected: collection errors, `ImportError: cannot import name 'build_boss_eggs' from 'wowperf.lab.egg_model'`; once it exists, `test_the_boss_reads_the_eggs_of_every_night_of_ours_at_its_difficulty` fails with `TypeError` (`read_boss` takes no `eggs`), the page tests fail (`BossRows` has no field `eggs`; the loaded-store test finds no `id="oeufs"` section), and `test_the_pages_refuse_an_egg_entry_they_cannot_apply_and_name_the_file[boss]` fails on its exit code (`assert 0 == 1`: the page is written, since `write_boss_page` does not read the file).

- [ ] **Step 3: The model's boss section**

In `src/wowperf/lab/egg_model.py`, the figures import becomes `from wowperf.lab.figures import Spread, clock, count_text, rate_text, seconds_text, share, spread`, and append:

```python


# --- The boss page


class BossEggSeries(Frozen):
    """One series across our nights, one value per night column."""

    series: int
    carried: tuple[Spread | None, ...]
    delivered: tuple[int | None, ...]
    lost: tuple[tuple[str | None, ...], ...]
    in_habit: tuple[int | None, ...]


class BossEggs(Frozen):
    """The boss page's « Les œufs » section."""

    causes: tuple[EggCause, ...]
    series: tuple[BossEggSeries, ...]


def _night_series(eggs: Sequence[EggFacts], number: int) -> tuple[
    Spread | None, int | None, tuple[str | None, ...], int | None
]:
    habit_of = habits(eggs)
    by_pull: dict[int, list[EggFacts]] = {}
    for egg in eggs:
        if egg.series == number:
            by_pull.setdefault(egg.fight_id, []).append(egg)
    carried = [egg for pull in by_pull.values() for egg in pull if is_carried(egg)]
    ended = [egg for egg in carried if egg.outcome is not EggOutcome.AFTER_LOSS]
    judged = [
        state
        for egg in carried
        if egg.carrier is not None
        and (state := in_habit(egg, habit_of.get(egg.carrier))) is not None
    ]
    lost = _lost_by_cause(carried)
    pulls = len(by_pull)
    return (
        spread([sum(1 for egg in pull if is_carried(egg)) for pull in by_pull.values()],
               count_text),
        share(sum(1 for egg in ended if egg.outcome is EggOutcome.DELIVERED), len(ended)),
        tuple(rate_text(count, pulls) if pulls else None for count in lost),
        share(sum(judged), len(judged)) if judged else None,
    )


def build_boss_eggs(rows: EggRows, nights: Sequence[str]) -> BossEggs:
    """The boss page's eggs section: each series, one column per night in `nights`, report
    codes in the page's order. A night's habits are read over that night alone."""
    by_night: dict[str, list[EggFacts]] = {code: [] for code in nights}
    for egg in rows.eggs:
        if egg.report_code in by_night:
            by_night[egg.report_code].append(egg)
    numbers = sorted({egg.series for eggs in by_night.values() for egg in eggs})
    series: list[BossEggSeries] = []
    for number in numbers:
        columns = [_night_series(by_night[code], number) for code in nights]
        series.append(
            BossEggSeries(
                series=number,
                carried=tuple(column[0] for column in columns),
                delivered=tuple(column[1] for column in columns),
                lost=tuple(
                    tuple(column[2][index] for column in columns)
                    for index in range(len(CAUSE_ORDER))
                ),
                in_habit=tuple(column[3] for column in columns),
            )
        )
    return BossEggs(causes=CAUSE_ORDER, series=tuple(series))
```

Run: `uv run pytest tests/lab/test_egg_model.py -q`
Expected: all pass.

- [ ] **Step 4: Read the eggs into the boss's rows and page**

In `src/wowperf/lab/boss.py`:

1. After the import from `wowperf.lab.boss_model`, add `from wowperf.lab.egg_rules import NO_EGGS, EggRules, load_egg_rules`, and `from wowperf.lab.night import records` becomes `from wowperf.lab.night import read_eggs, records`.

2. `read_boss`'s signature and docstring become:

```python
def read_boss(con: Connection, choice: BossChoice, eggs: EggRules = NO_EGGS) -> BossRows:
    """Everything the page draws for the boss at the chosen difficulty, over every report.
    The eggs are read under the boss's entry in `eggs`, the data file as it is now."""
```

3. Its `return BossRows(...)` gains, after `level=read_level(con, choice.encounter_id, choice.difficulty),`:

```python
        eggs=read_eggs(con, eggs.rule_for(choice.encounter_id), SCOPE, scope),
```

4. In `write_boss_page`, add `eggs = load_egg_rules()` just before `try:\n        con = connect(database)`, and `rows = read_boss(con, choice)` becomes `rows = read_boss(con, choice, eggs)`.

In `src/wowperf/lab/boss_model.py`:

1. Add `from wowperf.lab.egg_model import BossEggs, EggRows, build_boss_eggs` after `from wowperf.lab.comparable import DEFAULT_COUNT, MIN_KILLS`.
2. `BossRows` gains a last field, after `level: LevelRows = LevelRows()`: `eggs: EggRows | None = None`.
3. `BossPage` gains a last field, after `level: Level`: `eggs: BossEggs | None = None`.
4. In `build_boss_page`, the `BossPage(...)` call gains, after `level=_level(rows, nights, adds.types),`:

```python
        eggs=(
            None
            if rows.eggs is None
            else build_boss_eggs(rows.eggs, [night.report_code for night in nights])
        ),
```

- [ ] **Step 5: The template**

In `src/wowperf/lab/pages/boss.html.j2`, before `<section class="band alt" id="niveau">`:

```jinja
{% if page.eggs %}
<section class="band alt" id="oeufs">
<div class="wrap">
<h2>Les œufs</h2>
<p class="note">Les œufs de la première phase 1, soirée par soirée et série par série, jusqu'à la perte de chaque pull. Les cartes, les quarts et les porteurs de chaque pull sont sur la page de la soirée.</p>
{% if page.eggs.series %}
<div class="card scroll">
<table class="stack">
<thead><tr><th>Série</th>{% for night in page.nights %}<th class="num">{{ kit.night_label(night) }}</th>{% endfor %}</tr></thead>
<tbody>
{% for series in page.eggs.series %}
<tr class="rg"><th colspan="{{ 1 + page.nights|length }}">Série {{ series.series }}</th></tr>
<tr><td data-l="Série">Portés par pull {{ kit.badge("measured") }}</td>{% for cell in series.carried %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if cell %}{{ kit.spread_text(cell) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
<tr><td data-l="Série">Livrés {{ kit.badge("derived") }}</td>{% for value in series.delivered %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }} %{% else %}—{% endif %}</td>{% endfor %}</tr>
{% for cause in page.eggs.causes %}
{% set values = series.lost[loop.index0] %}
<tr><td data-l="Série">Perdus par pull, {{ kit.egg_cause(cause) }} {{ kit.badge("derived") }}</td>{% for value in values %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }}{% else %}—{% endif %}</td>{% endfor %}</tr>
{% endfor %}
<tr><td data-l="Série">Dans le quart habituel {{ kit.badge("derived") }}</td>{% for value in series.in_habit %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }} %{% else %}—{% endif %}</td>{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
</div>
{% else %}
<p class="note">Aucun œuf lu sur nos pulls de ce boss à cette difficulté.</p>
{% endif %}
</div>
</section>
{% endif %}
```

In the same section, after `<h2>Face aux kills de notre niveau</h2>`:

```jinja
{% if page.eggs %}
<p class="note">Les œufs n'y sont pas comparés : le flux des débuffs des autres guildes n'est pas téléchargé.</p>
{% endif %}
```

In the method list, before `<li><b>Ce qui n'est pas ici.</b> Où chacun se tenait.</li>`:

```jinja
{% if page.eggs %}
<li><b>Œufs.</b> Les comptes de la page de soirée, par série : les œufs portés par pull, en médiane et sa plage, sur les pulls qui ont vu la série, ceux encore en main à la perte compris ; la part livrée, sur les œufs portés dont la coquille a fini avant la perte ; les perdus par pull, par cause ; la part des prises situées dans le quart habituel de leur porteur, lu sur la soirée. Les règles sont celles de la page de soirée.</li>
{% endif %}
```

- [ ] **Step 6: Run green**

Run: `uv run pytest tests/lab/test_egg_model.py tests/lab/test_egg_read.py tests/lab/test_boss_eggs.py tests/lab/test_lab_cli.py tests/lab/test_boss_page.py tests/lab/test_boss_read.py -q`
Expected: all pass.

- [ ] **Step 7: Look at the page at 1280 px and on a phone**

As Task 7 Step 8, with the boss page the loaded-store test writes:

Run: `uv run pytest tests/lab/test_boss_eggs.py::test_the_page_writes_from_the_loaded_eggs -q --basetemp=C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/boss-page`

Find `boss-3492-4.html` under that directory with the Glob tool (pattern `**/out/boss-3492-*.html`),
serve its directory in the background with `uv run python -m http.server 8766 --directory <that
out directory>` (`run_in_background`), and open `http://localhost:8766/<file name>?v=1` in the
browser pane. At 1280 by 800 run:

```javascript
[document.documentElement.scrollWidth <= document.documentElement.clientWidth,
 [...document.querySelectorAll('#oeufs .card')].every(c => c.scrollWidth <= c.clientWidth + 1)]
```

Expected: `[true, true]`. Then look at the bands from our damage to the method: the plain damage
band, then the eggs band and the level band, both shaded, which `.alt+.alt` parts with a rule, then
the plain method band. Take a screenshot across the eggs and level bands, in light and in dark:
the rule is visible, it is the only line between them, and they read as two sections. Then the
`mobile` preset, reload, and the first value again: `true`. Reset the pane with the `desktop`
preset and stop the server by its task id. If a check fails, fix the CSS in `theme.css` and run
Steps 6 and 7 again, then Task 7 Step 8, since both pages share the theme.

- [ ] **Step 8: Lint, type-check, the whole suite**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: clean, clean, all pass.

- [ ] **Step 9: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task8.txt`:

```
Set each night's eggs beside the others on the boss page

The boss page reads the same stored eggs as the night page, one column
per night of ours: each series' carries a pull, an egg still in hand at
the loss among them, the share delivered of those whose outcome was
read, the losses a pull by cause, and the share of pickups in their
carrier's habitual quarter of that night. Each row's label carries its
badge, since a night's column holds measured and derived figures. The part comparing us with other guilds
says in one sentence why it holds no eggs: their debuffs are not
fetched.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/egg_model.py src/wowperf/lab/boss.py src/wowperf/lab/boss_model.py src/wowperf/lab/pages/boss.html.j2 tests/lab/test_egg_model.py tests/lab/test_egg_read.py tests/lab/test_boss_eggs.py tests/lab/test_lab_cli.py
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task8.txt
```

---
### Task 9: Left, right and the rotation from the owner's replay screenshot

**Files:**
- Modify: `data/lab/eggs.toml` (`verified`, the four `toward_deg`, `calibrated`)
- Test: `tests/lab/test_egg_rules.py` (the shipped file's test); `tests/lab/test_eggs_stored.py` and `tests/lab/test_night_eggs.py` only if Step 7 says so
- Scratch (not committed): `calib_frame.py`, `calib_map.py`, `calib.json` under `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\`

**Interfaces:**
- Consumes: the shipped `EggRule` (Task 1); the `positions` view, `players` and `fights` of the lab's current database, opened read-only.
- Produces: the shipped entry's `quarters`, each `toward_deg` a whole number of degrees, 90 apart, `bas` opposite `haut`; `calibrated` naming the frame it came from.

Design §5.2: the data fix the centre and the boss's side (+y); only a replay frame fixes which
side of the log is the plan's `droite`, and the rotation within ±15°. The procedure is raid lab
design §6.3's, used on Coiled Altar. The Warcraft Logs site shows the browser pane a bot check,
so **the owner takes the screenshot**. This task needs, from the owner, through the coordinator:

1. one replay screenshot of an Ula'tek pull of ours in Stage One, at a moment where the four
   ground markers and a few players show, saved under the scratchpad above;
2. the report code, the fight id and the replay's clock (`m:ss` into the pull) of that frame;
3. which ground marker the raid's plan calls `haut`, `droite`, `bas` and `gauche`.

Run it before Task 11: it reads the database the lab holds today, which Task 11 moves aside.

- [ ] **Step 1: Write the two helpers into the scratchpad**

`calib_frame.py`:

```python
# Prints each player's position nearest one instant of one pull, in yards, from the lab's
# database opened read-only: the anchors that map a replay screenshot onto the log's frame.
import sys

import duckdb

database, code, fight, clock = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
minutes, seconds = clock.split(":")
con = duckdb.connect(database, read_only=True)
try:
    found = con.execute(
        "SELECT start_ms FROM fights WHERE report_code = ? AND fight_id = ?", [code, fight]
    ).fetchone()
    assert found is not None, f"no fight {fight} of {code} in {database}"
    at = found[0] + round((int(minutes) * 60 + float(seconds)) * 1000)
    rows = con.execute(
        "SELECT p.actor_id, p.role, p.class_name, p.spec, "
        "arg_min(q.x, abs(q.ts - ?)) / 100, arg_min(q.y, abs(q.ts - ?)) / 100, "
        "min(abs(q.ts - ?)) / 1000 "
        "FROM players p JOIN positions q ON q.report_code = p.report_code "
        "AND q.fight_id = p.fight_id AND q.actor_id = p.actor_id "
        "WHERE p.report_code = ? AND p.fight_id = ? GROUP BY ALL ORDER BY p.role, p.actor_id",
        [at, at, at, code, fight],
    ).fetchall()
finally:
    con.close()
for actor, role, class_name, spec, x, y, away in rows:
    print(f"{actor:>4} {role!s:<8} {class_name} {spec}: ({x:.1f}, {y:.1f}) yd, {away:.2f} s away")
```

`calib_map.py`:

```python
# Maps a replay screenshot's pixels onto the log's yards through two players seen in both,
# then prints each quarter's marker, the plan's handedness, and the four toward_deg values.
import json
import math
import sys

ORDER = ("haut", "droite", "bas", "gauche")


def turn(to: float, start: float) -> float:
    """The signed smallest turn, in degrees, from `start` to `to`; positive is
    counterclockwise."""
    return (to - start + 180.0) % 360.0 - 180.0


with open(sys.argv[1], encoding="utf-8") as handle:
    spec = json.load(handle)
(a_px, a_yd), (b_px, b_yd) = spec["anchors"]
sx = (b_yd[0] - a_yd[0]) / (b_px[0] - a_px[0])
sy = (b_yd[1] - a_yd[1]) / (b_px[1] - a_px[1])
print(f"yards per pixel: x {sx:.4f}, y {sy:.4f} (expect y negative and |x| near |y|)")
cx, cy = spec["centre"]
toward: dict[str, float] = {}
for name in ORDER:
    px, py = spec["markers"][name]
    x = a_yd[0] + (px - a_px[0]) * sx
    y = a_yd[1] + (py - a_px[1]) * sy
    toward[name] = math.degrees(math.atan2(y - cy, x - cx)) % 360.0
    print(f"{name}: marker at ({x:.1f}, {y:.1f}) yd, {toward[name]:.1f} deg from the centre")
clockwise = turn(toward["droite"], toward["haut"]) < 0
nominal = {
    "haut": 90.0,
    "droite": 0.0 if clockwise else 180.0,
    "bas": 270.0,
    "gauche": 180.0 if clockwise else 0.0,
}
offsets = [math.radians(turn(toward[name], nominal[name])) for name in ORDER]
rotation = round(
    math.degrees(math.atan2(sum(map(math.sin, offsets)), sum(map(math.cos, offsets))))
)
print(f"droite lies {'clockwise' if clockwise else 'counterclockwise'} of haut")
print(f"rotation {rotation} deg")
for name in ORDER:
    chosen = (nominal[name] + rotation) % 360
    print(f"{name}: toward_deg = {chosen:g} (marker {turn(toward[name], chosen):+.1f} deg off)")
```

- [ ] **Step 2: Read the frame's players**

Run (from the repository's root): `uv run python C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/calib_frame.py lab-data/lab.duckdb <report> <fight> <m:ss>`

It opens the database read-only (`connect` would refuse it: it is schema 7) and prints, for each
player, the role, class and specification and the position nearest the instant. Choose two
players who stand on the screenshot and in the printout at most 0.5 s away, at least 10 yd apart
on both axes (a tank at the boss and a player at the room's edge serve well), and read each one's
pixel on the screenshot (open it with the Read tool, and zoom on the region).

- [ ] **Step 3: Map the markers**

Write `calib.json` beside the helpers, with the centre of the data file, the two anchors as
`[[pixel x, pixel y], [yards x, yards y]]`, and each quarter's marker pixel under the plan's name
for it:

```json
{"centre": [-0.1, 1552.9],
 "anchors": [[[<px>, <py>], [<x>, <y>]], [[<px>, <py>], [<x>, <y>]]],
 "markers": {"haut": [<px>, <py>], "droite": [<px>, <py>], "bas": [<px>, <py>], "gauche": [<px>, <py>]}}
```

Run: `uv run python C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/calib_map.py C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/calib.json`

Check its output before using it: the y scale negative and the two scales within a tenth of each
other (the replay draws x right and y up, as on Coiled Altar; if not, the anchors are misread or
the replay is mirrored: stop and report it), `haut` within 30° of 90 (the tanks stand at 78°), and
every marker within 20° of the `toward_deg` printed for it. A check that fails goes back to the
owner with the printout, rather than into the file.

- [ ] **Step 4: Write the failing test**

In `tests/lab/test_egg_rules.py`, `test_the_shipped_file_reads_ula_tek_s_eggs_in_milliseconds_and_yards`:
the four `Quarter(...)` lines take the `toward_deg` values Step 3 printed, in the order haut,
droite, bas, gauche, each with its `planned` unchanged (2, 1, 4, 1); and
`assert "replay screenshot" in rule.calibrated` becomes the two lines:

```python
    assert "replay frame" in rule.calibrated
    assert "not yet checked" not in rule.calibrated
```

Step 6 writes `calibrated` naming "one replay frame"; the shipped text names "a replay
screenshot", not yet checked.

- [ ] **Step 5: Run it and see it fail**

Run: `uv run pytest tests/lab/test_egg_rules.py -q -k shipped_file_reads`
Expected: FAIL, on the `quarters` tuple when a value moved, otherwise on `"replay frame"`: the shipped text does not name one.

- [ ] **Step 6: Write the file**

In `data/lab/eggs.toml`: `verified` becomes the day of this step; each `[[boss.room.quarters]]`
takes its `toward_deg` from Step 3; and `calibrated` becomes, with the frame's own values:

```toml
calibrated = """Centre from the 0.1 to 99.9 percentile extents of our Stage One positions \
on 16 and 17 December 2026; the boss's side +y from where the tanks stand. Left and right and \
the rotation from the four ground markers of one replay frame (report <report>, fight <fight>, \
<m:ss>), mapped onto the log's frame through two players' positions, on <YYYY-MM-DD>."""
```

Run: `uv run pytest tests/lab/test_egg_rules.py -q`
Expected: all pass.

- [ ] **Step 7: The whole suite**

Run: `uv run pytest -q`
Expected: all pass. `tests/lab/test_egg_model.py` reads the shipped directions, so it follows
them. Two fixtures do not: the pickup the fixture's cast places, at 10 yd east and 20 yd north
of the centre (`EGG_CASTS` in `tests/lab/test_eggs_stored.py`, read again by
`tests/lab/test_night_eggs.py`), is expected in `haut` and on no line. If a rotation moved an arm
within 3 yd of it, both tests fail on that row; then move the cast, not the expectation: put it
22 yd from the centre along `haut`'s new direction θ, at `x = round((-0.1 + 22·cos θ)·100)` and
`y = round((1552.9 + 22·sin θ)·100)` hundredths, and set the expected `pickup_x` and `pickup_y`
to those values over 100.

- [ ] **Step 8: Lint, type-check**

Run: `uv run ruff check .` then `uv run mypy`
Expected: clean.

- [ ] **Step 9: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task9.txt`:

```
Turn Ula'tek's quarters to the raid plan's markers

The positions fix the room's centre and the boss's side, but not which
side of the log the plan calls right, nor the rotation closer than
fifteen degrees. One replay frame, mapped onto the log through two
players' positions, fixes both from the ground markers the plan names.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add data/lab/eggs.toml tests/lab/test_egg_rules.py
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task9.txt
```

Add `tests/lab/test_eggs_stored.py tests/lab/test_night_eggs.py` to the `git add` only if Step 7
changed them.

---

### Task 10: The end-to-end test reads the eggs of the canonical wipe

**Files:**
- Modify: `tests/e2e/test_lab_e2e.py` (the canonical wipe's test, and the file's second `ABOUTME` line)
- Modify: `.claude/skills/wcl-api/SKILL.md` (the section Task 2 added)

**Interfaces:**
- Consumes: everything above; `WclClient.rate_limit() -> RateLimit(limit_per_hour, points_spent_this_hour, points_reset_in)`.
- Produces: a live check that the filtered stream comes back and that `eggs` fills.

Design §8: `cW38jmwdnZfbHVL4` fight 30, the canonical wipe, is Ula'tek in Heroic. The local cache
holds shell ticks on a fight 30, most likely this one, and the first live run settles it. **If
it holds no shell, stop: the owner is asked before another report is chosen.** The canonical
fights do not move (`CLAUDE.md`, Test Data). The canonical kill, fight 2, is Nek'zali, a boss with
no entry in `eggs.toml`: its test asks for no debuff stream, and its requests and assertions do
not change.

- [ ] **Step 1: Write the assertions**

In `test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline`, inside the `try:` block,
after the `states = {...}` statement:

```python
        debuff_abilities = {
            int(ability)
            for (ability,) in con.execute("SELECT DISTINCT ability_id FROM debuffs").fetchall()
        }
        eggs = con.execute(
            "SELECT count(*) FILTER (WHERE carrier_id IS NOT NULL), "
            "count(*) FILTER (WHERE outcome <> 'ground' AND carrier_id IS NULL) FROM eggs"
        ).fetchall()
```

and at the end of the test:

```python
    # Only the abilities the egg entry names come back: the filter works on the server. The
    # canonical wipe's first Stage One holds carried eggs, each with its carrier
    # (`docs/plans/2026-12-22-lab-eggs-design.md` section 8).
    egg_rule = load_egg_rules().rule_for(3492)
    assert egg_rule is not None
    assert debuff_abilities
    assert debuff_abilities <= {egg_rule.shell, egg_rule.hatch, *egg_rule.causes}
    assert eggs[0][0] > 0
    assert eggs[0][1] == 0
    assert "Les œufs" in html
```

- [ ] **Step 2: Check that it collects, and that the offline suite leaves it out**

Run: `uv run pytest tests/e2e/test_lab_e2e.py -q`
Expected: `2 deselected` (the default `-m 'not e2e'`). Run `uv run ruff check .` and `uv run mypy`: clean.

- [ ] **Step 3: Ask the owner**

Through the coordinator: the run spends about 126 points (measured cold on 2026-12-21) plus the
debuff stream of fight 30, of an hourly budget of 3600. Wait for a yes.

- [ ] **Step 4: Read the hour's spend, run, read it again**

Run: `uv run python -c "from wowperf.cli import build_client; print(build_client().rate_limit())"`
Note `points_spent_this_hour` and `points_reset_in`; if the reset is less than ten minutes away,
wait for it, or the difference below means nothing.

Run: `uv run pytest -m e2e tests/e2e/test_lab_e2e.py -q`
Expected: `2 passed`.

Run the rate-limit line again. The difference is the two tests' cost.

If a test fails, read why before anything else:
- a `WclError` raised by the provision is a GraphQL error the API returned for the request: its
  message names what it refused (a field, an argument, the variable), and the query is fixed
  against the live schema, recorded in the skill with its date, before the run is repeated;
- `debuff_abilities` empty means the request returned nothing: the query, or a fight with no shell;
- `debuff_abilities` holding the shell but no carried egg means the judgement, the phase windows, or
  a pull lost before its first shell: compare the loss in `pull_reach` with the first
  `applydebuff` of the shell in `debuffs`; a loss that comes first leaves nothing to read before
  it, and that is the owner's to decide, as a fight with no shell is (above).

- [ ] **Step 5: Record what the run measured**

The second `ABOUTME` line of `tests/e2e/test_lab_e2e.py` becomes, with the measured figure and
the day: `# ABOUTME: Both spent <points> points cold on <YYYY-MM-DD>; the pages are drawn offline. Marked e2e.`

In `.claude/skills/wcl-api/SKILL.md`, section "The players' debuffs, filtered by ability", the
first paragraph's last sentence, `The raid lab's own request has not yet been sent live.`, is
removed, and after the bullet beginning `` `filterExpression` is declared `String` `` add:

```markdown
- The lab's own request was sent live on <YYYY-MM-DD>, on the canonical wipe of
  `cW38jmwdnZfbHVL4`: every event returned carried one of the five ids the filter named.
```

Run: `uv run pytest tests/test_skills.py -q`
Expected: all pass.

- [ ] **Step 6: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task10.txt`
(with the measured figure in place of `<points>`):

```
Check the eggs of the canonical wipe against the live API

The offline fixture answers by operation name, so only a live request
shows that the filter is taken and that the server returns the named
abilities alone. The canonical wipe's first Stage One holds eggs, and
the test reads them stored. Both tests spent <points> points cold.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add tests/e2e/test_lab_e2e.py .claude/skills/wcl-api/SKILL.md
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task10.txt
```

---

### Task 11: The live run, the state counts, and the record

**Files:**
- Modify: `CLAUDE.md` (the `lab night` and `lab boss` rows of the command table)
- Modify: `docs/plans/2026-12-22-lab-eggs-design.md` (an outcome section at the end)
- Modify: `.claude/skills/wcl-api/SKILL.md` (the stream's measured cost)
- Scratch (not committed): `egg_states.py` under `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\`

**Interfaces:**
- Consumes: everything above.
- Produces: the lab's database at schema 8 with our two Ula'tek nights; the counts of every state; the record.

`CLAUDE.md`'s invariant: a new judgement is not done until a live run has exercised it, and a
state that never occurs is a defect until it is explained.

- [ ] **Step 1: Ask the owner, and let them move the old database**

Through the coordinator: re-provisioning the two nights spends about 60 points (an estimate:
one filtered request per Ula'tek pull, 52 pulls, plus each report's fight list, abilities and
actors read afresh). Schema 8 refuses the database the lab holds, and nothing here deletes it:
**the owner moves `lab-data/lab.duckdb` aside** (for example to `lab-data/lab-schema7.duckdb`).
Before they do, list what it holds, read-only, so that every report can be brought back:

Run: `uv run python -c "import duckdb; c = duckdb.connect('lab-data/lab.duckdb', read_only=True); print(c.execute('SELECT side, report_code, any_value(boss_name), count(*) FROM fights GROUP BY ALL ORDER BY ALL').fetchall())"`

Wait for the owner's yes and for the file to be moved.

- [ ] **Step 2: Provision the two nights**

Run: `uv run wowperf lab provision zNK6kt9XrGaMLpTc` (16 December)
Run: `uv run wowperf lab provision jMB8vZQWh7N6PyD1` (17 December)
Expected: `25 pulls of zNK6kt9XrGaMLpTc loaded into lab-data/lab.duckdb` and `27 pulls of
jMB8vZQWh7N6PyD1 loaded …`, no pull named incomplete, and a spend breakdown naming
`PlayerDebuffs`. Keep both printouts: Step 6 records them.

Every other report of ours Step 1 listed comes back offline with `uv run wowperf lab load <code>`,
unless it holds Ula'tek pulls, which `load` names incomplete: those need `lab provision`, and a
yes of their own. Another guild's kills come back only through
`uv run wowperf lab references 3492 --difficulty 5`, which reads the kill board again (its
kills already in the raw store cost nothing): ask the owner before running it, and until then
the boss page shows no comparison with other guilds.

- [ ] **Step 3: Count every state**

Write `egg_states.py`:

```python
# Counts every state the eggs can reach, night by night, from the lab's database: what the
# load stored, and what the night page judges from it. Run from the repository's root.
import sys
from collections import Counter
from pathlib import Path

from wowperf.lab.egg_model import habits, in_habit, is_carried
from wowperf.lab.egg_rules import load_egg_rules
from wowperf.lab.night import OURS, read_eggs
from wowperf.lab.store import connect

ULATEK = 3492
database = Path(sys.argv[1])
difficulty = int(sys.argv[2])
rule = load_egg_rules().rule_for(ULATEK)
assert rule is not None
con = connect(database)
try:
    for code in sys.argv[3:]:
        scope = [code, ULATEK, difficulty]
        print(code)
        stored = con.execute(
            "SELECT outcome, coalesce(cause, '-'), coalesce(cause_read, '-'), count(*) "
            f"FROM eggs JOIN fights USING (report_code, fight_id) WHERE {OURS} "
            "GROUP BY ALL ORDER BY ALL",
            scope,
        ).fetchall()
        for outcome, cause, read, count in stored:
            print(f"  {outcome:<13} {cause:<8} {read:<13} {count}")
        crowded = con.execute(
            "SELECT fight_id, series, count(*) FROM eggs JOIN fights USING (report_code, fight_id) "
            f"WHERE {OURS} AND carrier_id IS NOT NULL GROUP BY ALL HAVING count(*) > 8 "
            "ORDER BY ALL",
            scope,
        ).fetchall()
        print(f"  series with more than 8 carries: {len(crowded)} {crowded}")
        rows = read_eggs(con, rule, OURS, scope)
        assert rows is not None
        carried = [egg for egg in rows.eggs if is_carried(egg)]
        habit = habits(rows.eggs)
        print("  series", dict(Counter(egg.series for egg in rows.eggs)))
        print("  pickup", dict(Counter(
            "no position" if egg.quarter is None
            else "on the line" if egg.also_quarters
            else "in one quarter"
            for egg in carried
        )))
        print("  quarter", dict(Counter(egg.quarter for egg in carried)))
        print("  habit", dict(Counter(str(found.state) for found in habit.values())))
        print("  in the habit", dict(Counter(
            str(in_habit(egg, habit.get(egg.carrier or ""))) for egg in carried
        )))
        hatches = sum(
            1 for egg in rows.eggs if egg.outcome.value in ("hatched", "ground")
        )
        print(f"  hatches read {hatches}, vipers {sum(v.arrived for v in rows.vipers)}")
finally:
    con.close()
```

Run: `uv run python C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/egg_states.py lab-data/lab.duckdb 5 zNK6kt9XrGaMLpTc jMB8vZQWh7N6PyD1`

It prints, per night: each stored outcome with its cause and where the cause was read; how many
series hold more than 8 carries, and which; the pickups in one quarter, on the line, or with no position; each
quarter; each habit state; the pickups in, out of, or not judged against their habit; and the
hatches read beside the vipers.

- [ ] **Step 4: Read them against the atelier**

On 16 December (`zNK6kt9XrGaMLpTc`) the atelier counted (design §3.4): 24 eggs lost to the wave,
21 to contact, 11 to the venom, 24 to another death, 2 unknown, 3 on the ground; 89 hatches for
95 vipers. Its 14 December counts (36, 48, 19, 42, 5, 10; 190 for 185) belong to a night the lab
does not hold, and are not compared. The lab's counts to set beside them: for each cause, the
eggs `hatched` or `carrier_died` with that cause; on the ground, the `ground` rows; the hatches
read, `hatched` plus `ground`. They differ from the atelier's by construction where:
- the lab reads up to each pull's loss (the fourth death), the atelier to the pull's end;
- the lab counts carries from the shell's applications, the atelier from its ticks;
- the lab reads a dead carrier's egg through the whole cause chain (design §6.6, the departure
  from `hatch_truth.py`).

Every difference is explained in the outcome section, with the pull it comes from. Then the
states:
- every outcome, cause and `cause_read` the design names occurs on at least one of the two
  nights, or the outcome section says why it cannot on these nights;
- **a series with more than 8 carries** (design §6.1) is a finding. Report their count, as
  Step 3 printed it, to the owner through the coordinator before any pull request, zero included.
  A series over 8 stops the merge until it is explained: read its pull's shells in the `debuffs`
  table (an egg taken twice, a substitute, a re-application) and give the owner the reason;
- the pickups with no position are few, or the reason is found (`pickup_within_seconds`, or a
  carrier who neither casts nor is hit);
- each habit state occurs, or the outcome section says why not.

- [ ] **Step 5: Write the two pages and look at them**

Run: `uv run wowperf lab night zNK6kt9XrGaMLpTc --boss 3492`, then `uv run wowperf lab night jMB8vZQWh7N6PyD1 --boss 3492`, then `uv run wowperf lab boss 3492`
Expected: three `page written to out/lab/…` lines. Serve `out/lab/` in the background with
`uv run python -m http.server 8765 --directory out/lab` (`run_in_background`), open each page in
the browser pane with a query string never used before, and check at 1280 px that the eggs
section holds its width (Task 7, Step 8's check), that a map's marks sit inside the octagon, and
that the cross-check's line, the plan's table and the carriers' table read sensibly against the
counts of Step 3. Stop the server by its task id. Nothing under `out/` is committed.

- [ ] **Step 6: Record the cost and the outcome**

In `.claude/skills/wcl-api/SKILL.md`, section "The players' debuffs, filtered by ability", the
bullet `- Not measured: the cost of one filtered request. About one point a pull is an estimate.`
becomes, from Step 2's breakdowns:
`- Measured on <YYYY-MM-DD>: <points> points for the PlayerDebuffs requests of 52 Ula'tek pulls over two nights, <points per pull> a pull.`

In `CLAUDE.md`, in the command table:
- in the `lab night` row, `and each player's defensives at each death; the loss is` becomes
  `and each player's defensives at each death; on a boss with an entry in `data/lab/eggs.toml`,
  each egg of the first Stage One up to the loss: where it was picked up, what became of it and
  why, against the raid's plan; the loss is`;
- in the `lab boss` row, `with each player's share on each add type, night beside night; then our
  latest night` becomes `with each player's share on each add type, and on a boss with an entry in
  `data/lab/eggs.toml` each series' eggs, night beside night; then our latest night`.

At the end of `docs/plans/2026-12-22-lab-eggs-design.md`, add `## Outcome, <YYYY-MM-DD>`: the
spend of Tasks 10 and 11; Step 3's counts per night; the comparison with the atelier's 16 December
counts and every difference's explanation; each state that did not occur and why; the
calibration's frame and values (Task 9); and what the owner decided on the reference kills.

Run: `uv run pytest tests/test_skills.py -q` (it checks every flag the skills name against the
real `--help`). Expected: all pass.

- [ ] **Step 7: The whole suite, lint, type-check**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: clean, clean, all pass.

- [ ] **Step 8: Commit**

Write `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan5\task11.txt`:

```
Record the eggs' first live run

Two nights of Ula'tek were provisioned again with the players' debuffs
and every state of the egg judgement counted, night by night, against
the atelier's counts for the same night. The design's outcome section
explains each difference and each state that did not occur, the skill
records what the stream cost, and the command table says what the lab
pages now show.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add CLAUDE.md docs/plans/2026-12-22-lab-eggs-design.md .claude/skills/wcl-api/SKILL.md
/mingw64/bin/git commit -F C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan5/task11.txt
```

Before any pull request: the count of series with more than 8 carries is with the owner (Step 4),
and every series over 8 is explained. Until then, the branch is not merged.
