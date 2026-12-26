# The raid lab's player page, the damage block: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `wowperf lab player <name>` writes one raider's page at a boss, in French and for them to read: what other players gave them, and their damage by phase and by target, over that night and the two before it, beside the players of their specialisation in the kills near that night who received the same as they did.

**Architecture:** One view, `player_hits`, attributes a hit to a player for whoever reads hits by moment. `player_rows.py` reads the lab's database; `player_measures.py` is pure and holds the rules (the cut at the raider's moments, the band, the situation, the five footings); `player_model.py` turns both into a frozen view model in French; `pages/player.html.j2` loops over it and decides nothing; `player.py` writes the page and its measures. Two data files name what a player can receive (`data/lab/received.toml`) and the French names of the classes and specialisations (`data/lab/specs.toml`).

**Tech Stack:** Python 3.12, uv, DuckDB (lab only), pydantic, Jinja2, typer, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-25-lab-player-page-design.md`: §3, §4, §5.1, the unit and the pure function of §6, §8, and the second row of §9. The cycle, the survival, the verdicts and the note are later slices. The patches below apply to the commit that adds this plan.

**How this plan was checked:** the whole of it was built first in a throwaway copy, and the code below is extracted from it by a script, never retyped. The plan as written was then applied step by step to fresh clones of the repository: each task's tests were seen to fail on the code before it and to pass on the code after it, and the files it ends on are the trial's, line for line. On the trial's final tree the whole offline suite passes, 6,330 tests with the end-to-end tests left out, `ruff check .` says "All checks passed!" and `mypy` "no issues found in 536 source files". 51 defects of a line or two were then made one at a time in the reader, the rules, the model, the page and the writer: the tests noticed 47, four tests were hardened, and they notice all 51. The page was drawn for every raider on every night the lab holds, 100 pages, on a copy of the database, and the figures of four raiders and their peers were worked out a second way (Task 9). **The owner's own database was not opened for writing, nothing was fetched and no quota was spent.** The end-to-end test's new part was run offline, on a copy of the pull it reads.

## Global Constraints

- Test first: each task writes its tests, sees them fail, writes the code, sees them pass.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real character, guild or server name of a player anywhere, and the players of a real report are named by class, specialisation, role or index.
- The page names one raider: its own. A teammate and a peer are a class and a specialisation, on the page and in its measures file. No guild, server or report of another guild is written.
- What was received is read from the bands, never from the casts, and whatever reads the bands joins `upkeep_pulls` first.
- The page describes and does not judge: no mean, no rank, no percentile, and no verdict in this slice.
- No offline test reaches the network.
- Every new Python file starts with two `# ABOUTME: ` lines, each at most 100 characters long. Lines are at most 100 characters.
- Code, comments, what the command prints, commit messages and documents are in English; the page is in French and says "tu".
- `SCHEMA_VERSION` stays 8: no table changes. `src/wowperf/domain/` gains nothing, the core never imports the lab (`cli.py` alone may), and DuckDB stays under `src/wowperf/lab/`.
- Commits: plain ASCII, imperative mood, no `feat:` or `fix:` prefix, a body that says why, files staged by name with `/mingw64/bin/git add <paths>`, the message written first with the Write tool to the scratchpad and given with `/mingw64/bin/git commit -F <message file>` (`-F` reads the message from a file and bypasses nothing), ending with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Never `--no-verify`, never `--amend`.
- `uv` is the only toolchain. Before any `uv` command: `export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8`. Never a bare `python`.
- Opening the lab's database writes its views (`store.py`, `connect`). **No task opens the owner's own `lab-data/lab.duckdb`:** Task 9 works on a copy. The end-to-end tests spend quota and wait for the owner's yes, given in the session.

## Reading the code blocks

- A `Create` block is a whole file.
- A `Modify` block is a patch: `git apply` takes it as it is. Its context lines are the file as the previous task left it.

`apply_step.py` does both for one step, so that nothing has to be retyped. The controller saves it
once, in the scratchpad, never in the repository:

````python
"""Throwaway: apply the files and patches of one step of the plan. Run from the repository.

uv run python <scratchpad>/apply_step.py <plan or brief>.md <task> <step>
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BLOCK = re.compile(
    r"^(?P<verb>Create|Modify) `(?P<path>[^`]+)`:\n\n````\w*\n(?P<body>.*?)^````$", re.M | re.S
)


def between(text: str, start: str, stop: str) -> str:
    after = re.split(start, text, maxsplit=1, flags=re.M)[1]
    return re.split(stop, after, maxsplit=1, flags=re.M)[0]


def main() -> None:
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    task = between(text, rf"^### Task {sys.argv[2]}: .*$", r"^### Task \d+: ")
    step = between(task, rf"^- \[[ x]\] \*\*Step {sys.argv[3]}: .*$", r"^- \[[ x]\] \*\*Step \d+: ")
    for found in BLOCK.finditer(step):
        if found["verb"] == "Create":
            path = Path(found["path"])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(found["body"].encode("utf-8"))
        else:
            with tempfile.TemporaryDirectory() as directory:
                patch = Path(directory) / "step.patch"
                patch.write_bytes(found["body"].encode("utf-8"))
                subprocess.run(["git", "apply", str(patch)], check=True)
        print(found["path"])


main()
````

An implementer still reads every block: the plan is checked, not beyond doubt. If a patch does not
apply, stop and report it rather than editing around it.

## The check every task runs

The lab's tests take minutes in one process. The controller saves these two files once, in the
scratchpad, never in the repository. `shard.py`:

````python
"""Keep one test in N, so that every process gets its share of the slow ones."""
import os


def pytest_collection_modifyitems(config, items):
    part, parts = int(os.environ["PART"]), int(os.environ["PARTS"])
    config.hook.pytest_deselected(items=[i for p, i in enumerate(items) if p % parts != part])
    items[:] = [item for place, item in enumerate(items) if place % parts == part]
````

and `check.sh`, run from the worktree as `bash <scratchpad>/check.sh`, or with `all` for the whole
offline suite:

````bash
W="$(cd "$(dirname "$0")" && pwd -W)"; OUT="$W/parts"; mkdir -p "$OUT"
PY=.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8 PYTHONPYCACHEPREFIX="$W/pycache" PYTHONPATH="$W" PARTS=12
if [ "$1" = all ]; then WHERE=tests; else WHERE="tests/lab tests/test_boundaries.py tests/test_packaging.py tests/test_skills.py"; fi
$PY -c "import wowperf; print(wowperf.__file__)"
( $PY -m ruff check . > "$OUT/ruff.txt" 2>&1 ) &
( $PY -m mypy > "$OUT/mypy.txt" 2>&1 ) &
for n in 0 1 2 3 4 5 6 7 8 9 10 11; do ( PART=$n $PY -m pytest -q -p shard -p no:cacheprovider $WHERE > "$OUT/out$n.txt" 2>&1 ) & done
wait
echo "ruff: $(/usr/bin/tail -n 1 "$OUT/ruff.txt")"; echo "mypy: $(/usr/bin/tail -n 1 "$OUT/mypy.txt")"
for n in 0 1 2 3 4 5 6 7 8 9 10 11; do /usr/bin/grep -hE "^(FAILED|ERROR)" "$OUT/out$n.txt"; done
for n in 0 1 2 3 4 5 6 7 8 9 10 11; do /usr/bin/tail -n 1 "$OUT/out$n.txt"; done | $PY -c "
import re, sys
text = sys.stdin.read()
print('pytest:', {w: sum(int(n) for n in re.findall(r'(\d+) ' + w, text)) for w in ('passed', 'failed', 'error', 'skipped', 'warning')})"
````

The first line it prints is where `wowperf` comes from: it must be the worktree's own `src`. The
end-to-end tests are left out by the project's own pytest options. On the trial's final tree it
printed `ruff: All checks passed!`, `mypy: Success: no issues found in 536 source files` and
`pytest: {'passed': 2543, 'failed': 0, 'error': 0, 'skipped': 0, 'warning': 0}`.

Each task's Step 4 runs the task's own tests first, by the command it gives, then `check.sh`. Lint
and types are part of it: a task is not committed on a red `ruff` or `mypy`.

## The five footings

Damage a second is set beside the peers in the raider's own situation (design §4.3). Where it cannot
be, the page says which of these holds, and the first that does wins:

| Footing | When | What the page draws |
| --- | --- | --- |
| `no_kill` | No kill of another guild is near enough to the night, or fewer than three are | The raider's nights alone |
| `few` | Fewer than three players of the specialisation in the kills | The raider's nights alone |
| `unread` | None of the raider's pulls that night had its buffs read | The shares by target beside every peer; the rates alone |
| `uneven` | Fewer than three peers received what the raider did | The same |
| `even` | Three or more did | The rates beside those, the shares beside every peer |

## File structure

| File | Task | Change | What it is for |
| --- | --- | --- | --- |
| `src/wowperf/lab/views.py` | 1 | Modify | `player_hits`, one attribution of a hit to a player, which `player_damage` now reads. |
| `data/lab/received.toml` | 2 | Create | The buffs one player gives another that change a comparison, and the raid's haste. |
| `data/lab/specs.toml` | 2 | Create | The French names of the classes and specialisations. |
| `src/wowperf/lab/received.py`, `specs.py` | 2 | Create | Their loaders. |
| `src/wowperf/lab/measures.py` | 3 | Modify | `Unit.PER_SECOND`. |
| `src/wowperf/lab/player_measures.py` | 3 | Create | The rules, pure: cuts, damage, bands, situation, footing. |
| `src/wowperf/lab/player_rows.py` | 4 | Create | Whose page it is, and everything it is made of, from the database. |
| `src/wowperf/lab/player_model.py` | 5 | Create | The view model, in French, and the measures file. |
| `src/wowperf/lab/pages/player.html.j2` | 6 | Create | The page. |
| `src/wowperf/lab/pages/kit.html.j2`, `theme.css`, `render.py` | 6 | Modify | The one drawing every row uses, its style, and the page's renderer. |
| `src/wowperf/lab/player.py` | 7 | Create | Writes the page and its measures. |
| `src/wowperf/lab/night.py` | 7 | Modify | `read_phases` becomes public: the player page names phases as the night page does. |
| `src/wowperf/cli.py` | 7 | Modify | The command `lab player`. |
| `CLAUDE.md`, the design | 8 | Modify | The command, the page and its rules; the design's status. |
| `tests/lab/rows.py` | 4 | Modify | Builders for `buff_bands` and `upkeep_pulls`. |
| `tests/lab/player_page.py` | 5 | Create | One raider's nights and their peers as facts, for the tests of the model and the page. |
| `tests/lab/test_views.py`, `test_received.py`, `test_measures.py`, `test_player_measures.py`, `test_player_rows.py`, `test_player_model.py`, `test_player_page.py`, `test_kit.py`, `test_lab_cli.py` | 1-7 | Create or modify | Each task's own. |
| `tests/e2e/test_lab_e2e.py` | 8 | Modify | The page of one raider of fight 21, on the pull that test already fetches. |

---

### Task 1: One attribution of a hit to its player

`player_damage` already attributes damage: a pet's to its owner, and what an Augmentation Evoker's
buffs add moved from the player who hit to the Evoker. It sums over a pull, so it cannot say when.
The page cuts a kill at the raider's moments and needs the moment. The attribution moves to a view of
its own, `player_hits`, one row a hit, and `player_damage` reads that view: two copies of the rule
would drift.

**Files:**
- Modify: `src/wowperf/lab/views.py` (lines 265-269, lines 279-287, line 289)
- Test: `tests/lab/test_views.py` (after line 741)

**Interfaces:**
- Consumes: the tables `damage_done`, `actors`, as they are
- Produces: the view `player_hits(report_code, fight_id, actor_id, ts, target_id, damage)`, on every target and at every moment of the pull; `player_damage` unchanged in its columns and its figures

**What each test catches:**

| Test | The wrong implementation it would catch |
| --- | --- |
| `test_a_hit_is_credited_to_its_player_and_support_moved_whatever_the_moment` | Support damage counted twice, or left with the player who hit; a pet's hits lost; hits after the loss, or on players, left out here and so lost to a reader with rules of its own |
| the tests of `player_damage` already there | A `player_damage` whose figures move with the split |

- [ ] **Step 1: Write the failing test**

Modify `tests/lab/test_views.py`:

````diff
--- a/tests/lab/test_views.py
+++ b/tests/lab/test_views.py
@@ -739,6 +739,38 @@ def test_a_player_s_damage_takes_their_pets_and_the_support_they_give_not_what_t
     ]
 
 
+def test_a_hit_is_credited_to_its_player_and_support_moved_whatever_the_moment(
+    con: Connection,
+) -> None:
+    put(con, "fights", fight(1))
+    put(
+        con, "actors",
+        actor(1, 11, "Emberkin", "Player"), actor(1, 12, "Stonewake", "Player"),
+        actor(1, 13, "Imp", "Pet", pet_owner=11),
+    )
+    put(
+        con, "damage_done",
+        dealt(1, 0, 10_000, 11, 701, 1_000, absorbed=50, overkill=90),
+        dealt(1, 1, 20_000, 13, 701, 400),
+        # The Evoker's support on the pet's hit: theirs, and taken from the pet's owner.
+        dealt(1, 2, 30_000, 12, 701, 300, support_id=13, subtracts=True, absorbed=20),
+        # Nothing is cut here: this hit comes after the pull's end.
+        dealt(1, 3, 900_000, 11, 701, 7),
+    )
+
+    rows = con.execute(
+        "SELECT ts, target_id, actor_id, damage FROM player_hits ORDER BY ts, damage"
+    ).fetchall()
+
+    assert rows == [
+        (PULL_MS + 10_000, 701, 11, 1_050),
+        (PULL_MS + 20_000, 701, 11, 400),
+        (PULL_MS + 30_000, 701, 11, -320),
+        (PULL_MS + 30_000, 701, 12, 320),
+        (PULL_MS + 900_000, 701, 11, 7),
+    ]
+
+
 def test_a_pull_s_item_level_is_its_players_mean_with_unknown_levels_left_out(
     con: Connection,
 ) -> None:
````

- [ ] **Step 2: Run it and see it fail**

```bash
export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8
uv run pytest tests/lab/test_views.py -q -p no:cacheprovider
```

Expected: `1 failed, 35 passed`, on `Catalog Error: Table with name player_hits does not exist!`.

- [ ] **Step 3: Split the view**

Modify `src/wowperf/lab/views.py`:

````diff
--- a/src/wowperf/lab/views.py
+++ b/src/wowperf/lab/views.py
@@ -262,11 +262,11 @@ WHERE a.actor_type = 'NPC' AND p.ts <= f.start_ms + r.reach_ms
 GROUP BY p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id,
          a.game_id
 """,
-    # Each player's damage to each enemy type in each phase, over each report's pulls, each
-    # cut at its loss, as Warcraft Logs attributes it: their own hits and their pets',
-    # folded by `pet_owner`, plus the support they gave, less the support given them or
-    # their pets. A hit on a friendly target counts for no one. Keyed by name and server.
-    "player_damage": """
+    # Every hit we dealt, and whose damage it is as Warcraft Logs attributes it: a player's own
+    # and their pets', folded by `pet_owner`, plus the support they gave, less the support given
+    # them or their pets, which is a row of its own with a negative amount. Neither cut at a
+    # loss nor kept to the enemies: whatever reads it does both.
+    "player_hits": """
 WITH credited AS (
   SELECT d.report_code, d.fight_id, d.ts, d.target_id, d.source_id AS actor_id,
          coalesce(d.amount, 0) + coalesce(d.absorbed, 0) AS damage
@@ -276,17 +276,20 @@ WITH credited AS (
          -(coalesce(d.amount, 0) + coalesce(d.absorbed, 0))
   FROM damage_done d
   WHERE d.subtracts IS TRUE
-),
-owned AS (
-  SELECT c.report_code, c.fight_id, c.ts, c.target_id,
-         coalesce(o.pet_owner, c.actor_id) AS actor_id, c.damage
-  FROM credited c
-  LEFT JOIN actors o
-    ON o.report_code = c.report_code AND o.fight_id = c.fight_id AND o.actor_id = c.actor_id
-),
-phased AS (
+)
+SELECT c.report_code, c.fight_id, c.ts, c.target_id,
+       coalesce(o.pet_owner, c.actor_id) AS actor_id, c.damage
+FROM credited c
+LEFT JOIN actors o
+  ON o.report_code = c.report_code AND o.fight_id = c.fight_id AND o.actor_id = c.actor_id
+""",
+    # Each player's damage to each enemy type in each phase, over each report's pulls, each
+    # cut at its loss, as `player_hits` attributes it. A hit on a friendly target counts for no
+    # one. Keyed by name and server.
+    "player_damage": """
+WITH phased AS (
   SELECT o.report_code, o.fight_id, o.ts, o.target_id, o.actor_id, o.damage, w.phase_id
-  FROM owned o
+  FROM player_hits o
   ASOF LEFT JOIN phase_windows w
     ON w.report_code = o.report_code AND w.fight_id = o.fight_id AND o.ts >= w.start_ms
 )
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `36 passed`. Then `bash <scratchpad>/check.sh`: ruff and mypy clean, no test failed.

- [ ] **Step 5: Commit**

Write `<scratchpad>/message.txt`:

```text
Give each hit its player in one view of the raid lab

The player page needs a hit's moment, which player_damage sums away. The
rule that credits a pet's hit to its owner and moves support damage to
the Evoker is now in player_hits, and player_damage reads it, so that
the rule has one copy.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/views.py tests/lab/test_views.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 2: Say what a player can receive, and name the specialisations in French

`received.toml` holds Power Infusion, the one entry the design names (§4.2), with how long one lasts:
two bands of the kills run past 150 seconds because the log wrote one removal for two priests' buffs
(design §12), and a band counts for no more than the buff can last. The raid's haste is in the same
file, under a table of its own, because the page states it and never chooses peers by it. Its six ids
are those met in the lab's bands.

`specs.toml` holds the 13 classes and 40 specialisations as Blizzard's French site names them, read on
the day the file gives. A specialisation it lacks is written as the log writes it, never refused: a new
one must not stop a page.

**Files:**
- Create: `data/lab/received.toml`, `data/lab/specs.toml`, `src/wowperf/lab/received.py`, `src/wowperf/lab/specs.py`
- Test: `tests/lab/test_received.py`

**Interfaces:**
- Consumes: `BossDataError`, `check_verified`, `is_whole`, `milliseconds`, `read_document`, `require` of `src/wowperf/lab/boss_data.py`
- Produces: `Given(ability_id: int, name: str, lasts_ms: int)`, `RaidWide(name: str, ability_ids: frozenset[int])`, `ReceivedRules(gives: tuple[Given, ...], raid_wide: RaidWide)`, `load_received_rules(path: Path | None = None) -> ReceivedRules`; `SpecNames.label(class_name: str, spec: str, count: int = 1) -> str`, `NO_SPEC_NAMES: SpecNames`, `load_spec_names(path: Path | None = None) -> SpecNames`

**What each test catches:**

| Test | The wrong implementation it would catch |
| --- | --- |
| The tests of the shipped files | A file that does not load, a specialisation missing or misspelt against the log's own names, Power Infusion under another id or without its length |
| The tests of a malformed file | A key nothing reads, a name left blank, an id written as text or with a leading zero, a length that is not positive: each refused with the file and the place |
| The tests of a label | A plural that marks the wrong word, and an unknown class or specialisation refused instead of written as the log has it |

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_received.py`:

````python
# ABOUTME: Tests of the two data files the player page reads: buffs received, and French names.
# ABOUTME: The shipped files are read whole, and each field that cannot be applied is refused.

from pathlib import Path

import pytest

from wowperf.adapters.config.toml import load_roles
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.received import Given, load_received_rules
from wowperf.lab.specs import NO_SPEC_NAMES, load_spec_names

GOOD = """verified = "2026-12-26"
[gives.10060]
name = "Infusion de puissance"
lasts_seconds = 15
[raid_wide]
name = "Bloodlust"
ability_ids = [2825]
"""


def written(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "data.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_the_shipped_file_holds_power_infusion_alone_and_six_names_of_bloodlust() -> None:
    rules = load_received_rules()

    assert rules.gives == (
        Given(ability_id=10060, name="Infusion de puissance", lasts_ms=15_000),
    )
    assert rules.raid_wide.ability_ids == {2825, 32182, 80353, 264667, 390386, 466904}


@pytest.mark.parametrize(
    ("old", "new", "said"),
    [
        ('verified = "2026-12-26"\n', "", "has no verified"),
        ('"2026-12-26"', '"yesterday"', "verified must be a date"),
        ("[gives.10060]", "[gives.infusion]", "keyed by an ability id"),
        ("[gives.10060]", "[gives.010060]", "keyed by an ability id"),
        ("lasts_seconds = 15\n", "", "has no lasts_seconds"),
        ("lasts_seconds = 15", "lasts_seconds = 0", "positive number of seconds"),
        ('name = "Infusion de puissance"', 'name = " "', "name must be a name"),
        ("[2825]", "[]", "must be a list of ability ids"),
        ("[2825]", '["2825"]', "must be a list of ability ids"),
        ("[raid_wide]", "[talents]\n[raid_wide]", "talents is read by nothing"),
        (
            '[gives.10060]\nname = "Infusion de puissance"\nlasts_seconds = 15\n',
            "gives = { 10060 = 3 }\n",
            "must be a table",
        ),
    ],
)
def test_a_field_the_lab_cannot_apply_is_refused_by_name(
    tmp_path: Path, old: str, new: str, said: str
) -> None:
    assert old in GOOD
    path = written(tmp_path, GOOD.replace(old, new, 1))

    with pytest.raises(BossDataError, match=said) as refused:
        load_received_rules(path)
    assert str(path) in str(refused.value)


def test_a_missing_file_is_an_installation_at_fault(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_received_rules(tmp_path / "none.toml")
    with pytest.raises(FileNotFoundError):
        load_spec_names(tmp_path / "none.toml")


def test_a_player_is_named_by_class_and_specialisation_alone_or_with_others() -> None:
    names = load_spec_names()

    assert names.label("Priest", "Holy") == "Prêtre Sacré"
    assert names.label("Mage", "Arcane", 14) == "Mages Arcanes"
    assert names.label("DemonHunter", "Devourer", 2) == "Chasseurs de démons Dévoration"


def test_a_name_the_file_lacks_keeps_the_log_s_own_words() -> None:
    assert load_spec_names().label("Mage", "Chrono") == "Mage Chrono"
    assert load_spec_names().label("Tinker", "Mech", 3) == "Tinker Mech"
    assert NO_SPEC_NAMES.label("Mage", "Arcane") == "Mage Arcane"


def test_every_specialisation_the_project_gives_a_role_has_a_french_name() -> None:
    names, roles = load_spec_names(), load_roles()

    for entry in (*roles.tanks, *roles.healers):
        class_name, spec = entry.split("/")
        assert spec in names.classes[class_name].specs, entry
    assert len(names.classes) == 13
    assert sum(len(known.specs) for known in names.classes.values()) == 40


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ('[Mage]\none = "Mage"\n', "has no many, specs"),
        ('[Mage]\none = "Mage"\nmany = "Mages"\nspecs = 3\n', "specs must be a table"),
        ('[Mage]\none = "Mage"\nmany = "Mages"\nspecs = { Fire = "" }\n', "Fire must be a name"),
        ("Mage = 3\n", "must be a table"),
    ],
)
def test_a_class_that_cannot_be_named_is_refused(tmp_path: Path, text: str, said: str) -> None:
    with pytest.raises(BossDataError, match=said):
        load_spec_names(written(tmp_path, f'verified = "2026-12-26"\n{text}'))
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_received.py -q -p no:cacheprovider
```

Expected: `1 error`, on `ModuleNotFoundError: No module named 'wowperf.lab.received'`.

- [ ] **Step 3: Write the two files and their loaders**

Create `data/lab/received.toml`:

````toml
# ABOUTME: The buffs one player gives another that raise the damage of whoever holds them.
# ABOUTME: Read by src/wowperf/lab/received.py; the player page compares at an equal situation.
#
# - verified: the day the entries were last checked against the log;
# - [gives], by ability id: a buff that changes the comparison. A player who held one is read
#   beside players who held it. `name` is what the page writes, in French, and `lasts_seconds` how
#   long one press lasts: a longer band counts for that much, since the log can write one removal
#   for two givers. Read on 2026-12-26: 838 of the 925 bands of the kills last 15 seconds;
# - [raid_wide]: the haste one player gives the whole raid, under the name of each class's button.
#   Both sides have it, so the page states the time under it and it changes no comparison. The
#   ids are those the log carries for Bloodlust, Heroism, Time Warp, Primal Rage, Fury of the
#   Aspects and Harrier's Cry, read on 2026-12-26.
#
# An Augmentation Evoker's buffs need no entry: the damage they add is already the Evoker's.

verified = "2026-12-26"

[gives.10060]
name = "Infusion de puissance"
lasts_seconds = 15

[raid_wide]
name = "Bloodlust ou équivalent"
ability_ids = [2825, 32182, 80353, 264667, 390386, 466904]
````

Create `data/lab/specs.toml`:

````toml
# ABOUTME: Each class and specialisation in French, keyed as Warcraft Logs writes them.
# ABOUTME: Read by src/wowperf/lab/specs.py, for the pages that name a player by them alone.
#
# The names are those of Blizzard's own French class pages, read on the day below:
# https://worldofwarcraft.blizzard.com/fr-fr/game/classes

verified = "2026-12-26"

[DeathKnight]
one = "Chevalier de la mort"
many = "Chevaliers de la mort"
specs = { Blood = "Sang", Frost = "Givre", Unholy = "Impie" }

[DemonHunter]
one = "Chasseur de démons"
many = "Chasseurs de démons"
specs = { Devourer = "Dévoration", Havoc = "Dévastation", Vengeance = "Vengeance" }

[Druid]
one = "Druide"
many = "Druides"
specs = { Balance = "Équilibre", Feral = "Farouche", Guardian = "Gardien", Restoration = "Restauration" }

[Evoker]
one = "Évocateur"
many = "Évocateurs"
specs = { Augmentation = "Augmentation", Devastation = "Dévastation", Preservation = "Préservation" }

[Hunter]
one = "Chasseur"
many = "Chasseurs"
specs = { BeastMastery = "Maîtrise des bêtes", Marksmanship = "Précision", Survival = "Survie" }

[Mage]
one = "Mage"
many = "Mages"
specs = { Arcane = "Arcanes", Fire = "Feu", Frost = "Givre" }

[Monk]
one = "Moine"
many = "Moines"
specs = { Brewmaster = "Maître brasseur", Mistweaver = "Tisse-brume", Windwalker = "Marche-vent" }

[Paladin]
one = "Paladin"
many = "Paladins"
specs = { Holy = "Sacré", Protection = "Protection", Retribution = "Vindicte" }

[Priest]
one = "Prêtre"
many = "Prêtres"
specs = { Discipline = "Discipline", Holy = "Sacré", Shadow = "Ombre" }

[Rogue]
one = "Voleur"
many = "Voleurs"
specs = { Assassination = "Assassinat", Outlaw = "Hors-la-loi", Subtlety = "Finesse" }

[Shaman]
one = "Chaman"
many = "Chamans"
specs = { Elemental = "Élémentaire", Enhancement = "Amélioration", Restoration = "Restauration" }

[Warlock]
one = "Démoniste"
many = "Démonistes"
specs = { Affliction = "Affliction", Demonology = "Démonologie", Destruction = "Destruction" }

[Warrior]
one = "Guerrier"
many = "Guerriers"
specs = { Arms = "Armes", Fury = "Fureur", Protection = "Protection" }
````

Create `src/wowperf/lab/received.py`:

````python
# ABOUTME: Which buffs one player gives another change a comparison, from data/lab/received.toml.
# ABOUTME: And the haste a whole raid gets at once, which the player page states and never uses.

from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import (
    BossDataError,
    check_verified,
    is_whole,
    milliseconds,
    read_document,
    require,
)

RECEIVED_PATH = DATA_DIR / "lab" / "received.toml"

FIELDS = ("verified", "gives", "raid_wide")


class Given(Frozen):
    """A buff a player gives another that raises the holder's damage. `lasts_ms` is the most one
    band of it counts for."""

    ability_id: int
    name: str
    lasts_ms: int


class RaidWide(Frozen):
    """The haste a whole raid gets at once, under any of `ability_ids`."""

    name: str
    ability_ids: frozenset[int]


class ReceivedRules(Frozen):
    gives: tuple[Given, ...]
    raid_wide: RaidWide


def _named(where: str, table: dict[str, Any]) -> str:
    name = table["name"]
    if not isinstance(name, str) or not name.strip():
        raise BossDataError(f"{where}: name must be a name, not {name!r}")
    return name


def _given(where: str, key: str, table: Any) -> Given:
    if not key.isdecimal() or str(int(key)) != key:
        raise BossDataError(f"{where} must be keyed by an ability id, a whole number")
    if not isinstance(table, dict):
        raise BossDataError(f"{where} must be a table, not {table!r}")
    require(where, table, ("name", "lasts_seconds"))
    return Given(
        ability_id=int(key),
        name=_named(where, table),
        lasts_ms=milliseconds(where, table, "lasts_seconds"),
    )


def _raid_wide(where: str, table: Any) -> RaidWide:
    if not isinstance(table, dict):
        raise BossDataError(f"{where} must be a table, not {table!r}")
    require(where, table, ("name", "ability_ids"))
    ids = table["ability_ids"]
    if not isinstance(ids, list) or not ids or not all(is_whole(one) for one in ids):
        raise BossDataError(f"{where}: ability_ids must be a list of ability ids, not {ids!r}")
    return RaidWide(name=_named(where, table), ability_ids=frozenset(ids))


def load_received_rules(path: Path | None = None) -> ReceivedRules:
    """The rules `path` holds, or `RECEIVED_PATH` as it stands at the call. The lab ships that
    file, so its absence is an installation at fault."""
    source = RECEIVED_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No buffs received at {source}")
    document = read_document(source)
    require(str(source), document, FIELDS)
    check_verified(str(source), document)
    for name in document:
        if name not in FIELDS:
            raise BossDataError(
                f"{source}: {name} is read by nothing; the file holds {', '.join(FIELDS)}"
            )
    gives = document["gives"]
    if not isinstance(gives, dict):
        raise BossDataError(f"{source}: gives must be a table, not {gives!r}")
    return ReceivedRules(
        gives=tuple(
            _given(f"{source}, [gives.{key}]", key, table) for key, table in gives.items()
        ),
        raid_wide=_raid_wide(f"{source}, [raid_wide]", document["raid_wide"]),
    )
````

Create `src/wowperf/lab/specs.py`:

````python
# ABOUTME: A class and its specialisation in French, for a player the page may not name.
# ABOUTME: Read from data/lab/specs.toml; one the file lacks keeps the log's own words.

from pathlib import Path

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import BossDataError, check_verified, read_document, require

SPECS_PATH = DATA_DIR / "lab" / "specs.toml"

VERIFIED = "verified"


class ClassName(Frozen):
    """A class in French, for one player and for several, and its specialisations by the log's
    names. A specialisation is written the same for both."""

    one: str
    many: str
    specs: dict[str, str]


class SpecNames(Frozen):
    classes: dict[str, ClassName] = {}

    def label(self, class_name: str, spec: str, count: int = 1) -> str:
        """« Mage Arcanes », or « Mages Arcanes » for several."""
        known = self.classes.get(class_name)
        if known is None:
            return f"{class_name} {spec}"
        return f"{known.one if count == 1 else known.many} {known.specs.get(spec, spec)}"


NO_SPEC_NAMES = SpecNames()


def load_spec_names(path: Path | None = None) -> SpecNames:
    """The names `path` holds, or `SPECS_PATH` as it stands at the call. The lab ships that
    file, so its absence is an installation at fault."""
    source = SPECS_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No names of the specialisations at {source}")
    document = read_document(source)
    require(str(source), document, (VERIFIED,))
    check_verified(str(source), document)
    classes = {}
    for name, table in document.items():
        if name == VERIFIED:
            continue
        where = f"{source}, [{name}]"
        if not isinstance(table, dict):
            raise BossDataError(f"{where} must be a table, not {table!r}")
        require(where, table, ("one", "many", "specs"))
        specs = table["specs"]
        if not isinstance(specs, dict):
            raise BossDataError(f"{where}: specs must be a table, not {specs!r}")
        for field, text in (("one", table["one"]), ("many", table["many"]), *specs.items()):
            if not isinstance(text, str) or not text.strip():
                raise BossDataError(f"{where}: {field} must be a name, not {text!r}")
        classes[name] = ClassName(one=table["one"], many=table["many"], specs=specs)
    return SpecNames(classes=classes)
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `20 passed`. Then `check.sh`.

- [ ] **Step 5: Commit**

Write `<scratchpad>/message.txt`:

```text
Name the buffs that change a comparison, and the specialisations

A raider who received a Power Infusion is only read fairly beside
players who did, and the page has to say in French who gave it. Both are
game data, kept as the defensives are, each with the day it was checked.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add data/lab/received.toml data/lab/specs.toml src/wowperf/lab/received.py src/wowperf/lab/specs.py tests/lab/test_received.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 3: The rules, pure

`Unit.PER_SECOND` states an amount over milliseconds as an amount a second, in thousands or millions
as the page writes damage.

`player_measures.py` holds every rule the page follows and reads nothing. The cut of design §3.4 is
`kill_cut.py`'s own `Cut`, made here by how long the raider was alive in each phase. A phase counts for
a pull from ten seconds alive in it, as the boss page counts one. A peer gives one figure, never pooled
with another's, and three of them make a band.

**Files:**
- Create: `src/wowperf/lab/player_measures.py`
- Modify: `src/wowperf/lab/measures.py` (line 13, lines 34-35, after line 42, line 48, lines 108-109, after line 111)
- Test: `tests/lab/test_player_measures.py`, `tests/lab/test_measures.py` (line 66, after line 87)

**Interfaces:**
- Consumes: `Cut.share(at_ms) -> float`, `Cut.lived(ms) -> float`, `cut_at(lengths) -> Cut` of `kill_cut.py`; `ReceivedRules` of Task 2; `MIN_SAMPLE_FOR_AGGREGATE` of the core's `sample.py`
- Produces:
  - `Seat = tuple[str, int, int]`
  - `Alive(seat, reach_ms: int, alive_ms: int, phases: Mapping[int | None, int])`
  - `Dealt(seat, phase_id: int | None, in_phase_ms: int, game_id: int, damage: int)`
  - `Held(seat, ability_id: int, giver: tuple[str, str] | None, start_ms: int, end_ms: int)`
  - `PhaseDamage(lived_ms: float, total: float, by_target: dict[int, float])`
  - `PeerBand(median, low_half, high_half, low, high: float, count: int)`
  - `peer_band(values: Sequence[float]) -> PeerBand | None`
  - `phase_cuts(pulls: Iterable[Alive]) -> dict[int | None, Cut]`
  - `damage_by_seat(alive, dealt, cuts=None) -> dict[Seat, dict[int | None, PhaseDamage]]`
  - `time_under(bands: Iterable[Held], cut: Cut | None = None, lasts: Callable[[int], int | None] = ...) -> float`
  - `raider_holds(rules, received, pulls: Collection[Seat]) -> frozenset[int]`
  - `peers_hold(rules, received, peers: Iterable[Seat]) -> dict[Seat, frozenset[int]]`
  - `Footing` (`even`, `uneven`, `unread`, `few`, `no_kill`) and `footing(kills: int, peers: int, read: int, alike: int) -> Footing`
  - `MIN_PEERS = 3`, `PHASE_FLOOR_MS = 10_000`

**What each test catches:**

| Tests | The wrong implementation they would catch |
| --- | --- |
| The band | A mean for the median, quartiles by another method, a band drawn from two peers |
| The cuts and the damage | A peer's hits or time counted whole where only some of the raider's pulls were still there; a phase of a few seconds counted; a phase the raider never reached read on the peers |
| The time under a buff | Two givers at once counted twice; a band longer than the buff lasts counted whole |
| The situation | A raider said to receive what they held in fewer than half of their pulls, or refused at exactly half; a peer's own cast counted as a gift; an entry the file does not name |
| The footing | Each of the five where another holds first |

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_player_measures.py`:

````python
# ABOUTME: Unit tests of one raider's figures: damage and buffs, read beside players of their spec.
# ABOUTME: Each rule on numbers small enough to check by hand, and each reason there is no band.

import pytest

from wowperf.lab.kill_cut import cut_at
from wowperf.lab.player_measures import (
    Alive,
    Dealt,
    Footing,
    Held,
    PhaseDamage,
    Seat,
    damage_by_seat,
    footing,
    peer_band,
    peers_hold,
    phase_cuts,
    raider_holds,
    time_under,
)
from wowperf.lab.received import Given, RaidWide, ReceivedRules

INFUSION = 10060
RULES = ReceivedRules(
    gives=(Given(ability_id=INFUSION, name="Infusion", lasts_ms=15_000),),
    raid_wide=RaidWide(name="Bloodlust", ability_ids=frozenset({2825})),
)
PRIEST = ("Priest", "Holy")


def seat(fight_id: int, code: str = "ours") -> Seat:
    return (code, fight_id, 11)


def alive(at: Seat, **phases: int) -> Alive:
    """Alive for so long in each phase, as `alive(seat, p1=60_000)`."""
    spent: dict[int | None, int] = {int(name[1:]): ms for name, ms in phases.items()}
    total = sum(spent.values())
    return Alive(seat=at, reach_ms=total, alive_ms=total, phases=spent)


def held(
    at: Seat, start_ms: int, end_ms: int, ability_id: int = INFUSION,
    giver: tuple[str, str] | None = PRIEST,
) -> Held:
    return Held(seat=at, ability_id=ability_id, giver=giver, start_ms=start_ms, end_ms=end_ms)


def test_a_band_is_the_median_the_middle_half_and_the_whole_range() -> None:
    band = peer_band([90, 10, 30, 20, 40])

    assert band is not None
    assert (band.median, band.low_half, band.high_half) == (30, 20, 40)
    assert (band.low, band.high, band.count) == (10, 90, 5)


@pytest.mark.parametrize("values", [[], [1.0], [1.0, 2.0]])
def test_there_is_no_band_below_three_players(values: list[float]) -> None:
    assert peer_band(values) is None


def test_a_phase_barely_entered_does_not_count_for_the_cut() -> None:
    cuts = phase_cuts([alive(seat(1), p1=60_000, p2=9_999), alive(seat(2), p1=30_000, p3=10_000)])

    assert set(cuts) == {1, 3}
    assert (cuts[1].share(30_000), cuts[1].share(30_001)) == (1, 0.5)


def test_our_own_damage_is_whole_and_by_phase_and_target() -> None:
    ours = damage_by_seat(
        [alive(seat(1), p1=60_000, p2=9_999), alive(seat(2), p1=30_000)],
        [
            Dealt(seat(1), 1, 5_000, 701, 600), Dealt(seat(1), 1, 50_000, 702, 300),
            Dealt(seat(1), 1, 55_000, 701, 100),
            # A phase entered for too little counts neither its time nor its damage.
            Dealt(seat(1), 2, 1_000, 701, 9_000),
            Dealt(seat(2), 1, 1_000, 702, 40),
        ],
    )

    assert ours == {
        seat(1): {1: PhaseDamage(lived_ms=60_000, total=1_000, by_target={701: 700, 702: 300})},
        seat(2): {1: PhaseDamage(lived_ms=30_000, total=40, by_target={702: 40})},
    }


def test_a_kill_s_moment_counts_for_the_share_of_our_pulls_still_there() -> None:
    """One of our two pulls ended at 30 s: from then on a peer's time and damage count half,
    and nothing of theirs counts once both of ours are over."""
    peer = seat(9, "theirs")
    cuts = phase_cuts([alive(seat(1), p1=60_000), alive(seat(2), p1=30_000)])

    found = damage_by_seat(
        [alive(peer, p1=90_000, p2=40_000)],
        [
            Dealt(peer, 1, 10_000, 701, 1_000), Dealt(peer, 1, 50_000, 701, 1_000),
            Dealt(peer, 1, 80_000, 701, 1_000),
            # A phase none of our pulls reached is not read.
            Dealt(peer, 2, 1_000, 701, 1_000),
        ],
        cuts,
    )

    assert found == {
        peer: {1: PhaseDamage(lived_ms=45_000, total=1_500, by_target={701: 1_500})}
    }


def test_a_player_who_did_nothing_in_a_phase_they_lived_has_a_figure_of_zero() -> None:
    assert damage_by_seat([alive(seat(1), p1=60_000)], []) == {
        seat(1): {1: PhaseDamage(lived_ms=60_000, total=0, by_target={})}
    }


def test_two_givers_at_once_hold_a_buff_on_a_player_once() -> None:
    bands = [held(seat(1), 0, 10_000), held(seat(1), 5_000, 12_000), held(seat(1), 20_000, 21_000)]

    assert time_under(bands) == 13_000


def test_a_band_counts_for_no_more_than_its_ability_lasts() -> None:
    """The log can write one removal for two givers: the band left open then runs far past it."""
    bands = [held(seat(1), 0, 166_000), held(seat(1), 200_000, 210_000)]

    assert time_under(bands, lasts={INFUSION: 15_000}.get) == 25_000


def test_a_kill_s_buff_counts_for_the_share_of_our_pulls_still_there() -> None:
    cut = cut_at([10_000, 30_000])

    assert time_under([held(seat(1), 5_000, 20_000)], cut) == 5_000 + 5_000


@pytest.mark.parametrize(
    ("on", "pulls", "receives"),
    [((1, 2), 4, True), ((1,), 4, False), ((1, 2), 5, False), ((), 0, False)],
)
def test_the_raider_receives_what_they_held_in_half_their_pulls(
    on: tuple[int, ...], pulls: int, receives: bool
) -> None:
    received = [held(seat(fight), 0, 1_000) for fight in on for _ in range(2)]
    read = {seat(fight) for fight in range(1, pulls + 1)}

    assert raider_holds(RULES, received, read) == (
        frozenset({INFUSION}) if receives else frozenset()
    )


def test_what_the_raider_gave_themself_is_not_received_nor_an_unread_pull_counted() -> None:
    own = [held(seat(fight), 0, 1_000, giver=None) for fight in (1, 2)]

    assert raider_holds(RULES, own, {seat(1), seat(2)}) == frozenset()
    assert raider_holds(RULES, [held(seat(3), 0, 1_000)], {seat(1), seat(2)}) == frozenset()


def test_a_peer_receives_what_another_player_gave_them_even_once() -> None:
    with_it, alone, other = seat(1, "a"), seat(2, "b"), seat(3, "c")

    assert peers_hold(
        RULES,
        [
            held(with_it, 0, 1), held(alone, 0, 9_000, giver=None),
            held(other, 0, 9_000, ability_id=1459), held(seat(4, "d"), 0, 9_000),
        ],
        [with_it, alone, other],
    ) == {with_it: {INFUSION}, alone: frozenset(), other: frozenset()}


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        ((0, 0, 5, 0), Footing.NO_KILL),
        ((9, 2, 5, 2), Footing.FEW),
        ((9, 3, 0, 0), Footing.UNREAD),
        ((9, 3, 5, 2), Footing.UNEVEN),
        ((9, 3, 5, 3), Footing.EVEN),
    ],
)
def test_a_night_says_what_its_damage_can_be_set_beside(
    counts: tuple[int, int, int, int], expected: Footing
) -> None:
    assert footing(*counts) is expected
````

Modify `tests/lab/test_measures.py`:

````diff
--- a/tests/lab/test_measures.py
+++ b/tests/lab/test_measures.py
@@ -63,7 +63,10 @@ def test_one_value_a_pull_pools_as_a_median(unit: Unit) -> None:
 
 @pytest.mark.parametrize(
     ("unit", "figure"),
-    [(Unit.PERCENT, 25), (Unit.PER_HUNDRED, 25), (Unit.PER_TEN_MINUTES, 150_000)],
+    [
+        (Unit.PERCENT, 25), (Unit.PER_HUNDRED, 25), (Unit.PER_TEN_MINUTES, 150_000),
+        (Unit.PER_SECOND, 250),
+    ],
 )
 def test_amounts_pool_as_one_rate_over_all_they_are_out_of(unit: Unit, figure: float) -> None:
     """3 out of 12, and not the two pulls' own rates put together."""
@@ -85,6 +88,7 @@ def test_no_part_or_nothing_to_be_out_of_makes_no_figure(unit: Unit) -> None:
         (Unit.LEVEL, 64.27, "64,3 %"),
         (Unit.PER_HUNDRED, 2.68, "2,7"),
         (Unit.PER_TEN_MINUTES, 4.8, "4,8"),
+        (Unit.PER_SECOND, 98_412.0, "98,4 k"),
     ],
 )
 def test_a_figure_is_written_in_its_unit(unit: Unit, value: float, text: str) -> None:
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_player_measures.py tests/lab/test_measures.py -q -p no:cacheprovider
```

Expected: `2 errors`, on `ModuleNotFoundError: No module named 'wowperf.lab.player_measures'` and on `AttributeError: type object 'Unit' has no attribute 'PER_SECOND'`.

- [ ] **Step 3: Write the rules**

Modify `src/wowperf/lab/measures.py`:

````diff
--- a/src/wowperf/lab/measures.py
+++ b/src/wowperf/lab/measures.py
@@ -10,7 +10,7 @@ from statistics import median
 from typing import NamedTuple
 
 from wowperf.domain.base import Frozen
-from wowperf.lab.figures import Badge, clock, percent_text
+from wowperf.lab.figures import Badge, clock, per_second_text, percent_text
 from wowperf.lab.nights import Night
 
 PullKey = tuple[str, int]
@@ -31,8 +31,8 @@ class Unit(StrEnum):
     """What a measure's figure is, which says how its parts pool.
 
     CLOCK is a moment or a length in ms and LEVEL a share in percent, one per pull, pooled as a
-    median. The three others are an amount and what it is out of, pooled as a rate: a PERCENT,
-    a count PER_HUNDRED, or a count PER_TEN_MINUTES of so many ms.
+    median. The four others are an amount and what it is out of, pooled as a rate: a PERCENT,
+    a count PER_HUNDRED, a count PER_TEN_MINUTES of so many ms, or an amount PER_SECOND of them.
     """
 
     CLOCK = "clock"
@@ -40,12 +40,15 @@ class Unit(StrEnum):
     PERCENT = "percent"
     PER_HUNDRED = "per_hundred"
     PER_TEN_MINUTES = "per_ten_minutes"
+    PER_SECOND = "per_second"
 
 
 MEDIANS = frozenset({Unit.CLOCK, Unit.LEVEL})
 """The units whose figure is the median of the pulls', and not a rate."""
 
-SCALE = {Unit.PERCENT: 100, Unit.PER_HUNDRED: 100, Unit.PER_TEN_MINUTES: 600_000}
+SCALE = {
+    Unit.PERCENT: 100, Unit.PER_HUNDRED: 100, Unit.PER_TEN_MINUTES: 600_000, Unit.PER_SECOND: 1_000
+}
 """What a rate is multiplied by to be read in its unit."""
 
 
@@ -105,10 +108,12 @@ def _figure(unit: Unit, parts: Sequence[Part]) -> float:
 
 
 def value_text(unit: Unit, value: float) -> str:
-    """A figure as the page and a note state it: "2:41", "16,8 %", or "4,8" for a count whose
-    label says what it is out of."""
+    """A figure as the page and a note state it: "2:41", "16,8 %", "98,4 k" for an amount a
+    second, or "4,8" for a count whose label says what it is out of."""
     if unit is Unit.CLOCK:
         return clock(value)
+    if unit is Unit.PER_SECOND:
+        return per_second_text(value)
     shown = percent_text(value)
     return f"{shown} %" if unit in (Unit.PERCENT, Unit.LEVEL) else shown
 
````

Create `src/wowperf/lab/player_measures.py`:

````python
# ABOUTME: One raider's damage and buffs received, beside the players of their specialisation.
# ABOUTME: Pure: each player gives one figure, a kill's read at the moments the raider was alive.

from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median, quantiles
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.domain.comparison.sample import MIN_SAMPLE_FOR_AGGREGATE
from wowperf.lab.kill_cut import Cut, cut_at
from wowperf.lab.received import ReceivedRules

MIN_PEERS = MIN_SAMPLE_FOR_AGGREGATE
"""Below this many players no band is drawn (design `2026-12-25-lab-player-page-design.md`
section 3.3)."""

PHASE_FLOOR_MS = 10_000
"""A phase counts for a pull in which the player was alive this long in it, as the boss page
counts one."""

Seat = tuple[str, int, int]
"""One player in one pull: the report's code, the fight and the actor."""


class Alive(NamedTuple):
    """How long one player played one pull. `reach_ms` is the pull up to its loss, or its end on
    a kill; `alive_ms` ends at the player's first death where that came sooner. `phases` is
    `alive_ms` by phase, with None for what no phase covers: all of it on a boss that names
    none."""

    seat: Seat
    reach_ms: int
    alive_ms: int
    phases: Mapping[int | None, int]


class Dealt(NamedTuple):
    """What one player did to one type of enemy at one moment, while alive. `in_phase_ms` is how
    far into the phase it was, or into the pull where there is none."""

    seat: Seat
    phase_id: int | None
    in_phase_ms: int
    game_id: int
    damage: int


class Held(NamedTuple):
    """One stretch a buff sat on a player, in ms from the pull's start and within the time they
    were alive. `giver` is the class and specialisation of the player who gave it, None where
    the holder gave it to themself."""

    seat: Seat
    ability_id: int
    giver: tuple[str, str] | None
    start_ms: int
    end_ms: int


class PhaseDamage(Frozen):
    """One player's damage in one phase, over one pull or several, and the time it took. Both
    count a kill's moments for the share of the raider's pulls still there."""

    lived_ms: float
    total: float
    by_target: dict[int, float]


class PeerBand(Frozen):
    """The peers' figures: the median, the middle half, the whole range, and how many."""

    median: float
    low_half: float
    high_half: float
    low: float
    high: float
    count: int


def peer_band(values: Sequence[float]) -> PeerBand | None:
    """The band `values` make, None below `MIN_PEERS` of them."""
    if len(values) < MIN_PEERS:
        return None
    low_half, _, high_half = quantiles(values, n=4, method="inclusive")
    return PeerBand(
        median=median(values), low_half=low_half, high_half=high_half,
        low=min(values), high=max(values), count=len(values),
    )


def phase_cuts(pulls: Iterable[Alive]) -> dict[int | None, Cut]:
    """The cut the raider's pulls make in each phase, by how long they were alive in it. A pull
    in which they were there less than `PHASE_FLOOR_MS` does not count."""
    lengths: dict[int | None, list[int]] = defaultdict(list)
    for pull in pulls:
        for phase_id, ms in pull.phases.items():
            if ms >= PHASE_FLOOR_MS:
                lengths[phase_id].append(ms)
    return {phase_id: cut_at(found) for phase_id, found in lengths.items()}


def damage_by_seat(
    alive: Iterable[Alive],
    dealt: Iterable[Dealt],
    cuts: Mapping[int | None, Cut] | None = None,
) -> dict[Seat, dict[int | None, PhaseDamage]]:
    """What each player did in each phase that counts for them. With `cuts`, a moment counts for
    the share of the raider's pulls still in the phase then, and so does the time (design
    section 3.4); a phase the raider was in on no pull is left out."""
    lived: dict[tuple[Seat, int | None], float] = {}
    for pull in alive:
        for phase_id, ms in pull.phases.items():
            if ms >= PHASE_FLOOR_MS and (cuts is None or phase_id in cuts):
                counted = ms if cuts is None else cuts[phase_id].lived(ms)
                lived[pull.seat, phase_id] = counted
    targets: dict[tuple[Seat, int | None], dict[int, float]] = {
        key: defaultdict(float) for key in lived
    }
    for hit in dealt:
        found = targets.get((hit.seat, hit.phase_id))
        if found is not None:
            weight = 1.0 if cuts is None else cuts[hit.phase_id].share(hit.in_phase_ms)
            found[hit.game_id] += weight * hit.damage
    players: dict[Seat, dict[int | None, PhaseDamage]] = defaultdict(dict)
    for (seat, phase_id), lived_ms in lived.items():
        by_target = targets[seat, phase_id]
        players[seat][phase_id] = PhaseDamage(
            lived_ms=lived_ms, total=sum(by_target.values()), by_target=dict(by_target)
        )
    return dict(players)


def _covered(
    bands: Iterable[Held], lasts: Callable[[int], int | None]
) -> list[tuple[int, int]]:
    """The stretches the bands cover together, in order, none of them overlapping: two givers at
    once hold a buff on a player once. A band counts for no more than its ability lasts."""
    spans = []
    for band in bands:
        most = lasts(band.ability_id)
        end_ms = band.end_ms if most is None else min(band.end_ms, band.start_ms + most)
        spans.append((band.start_ms, end_ms))
    joined: list[tuple[int, int]] = []
    for start_ms, end_ms in sorted(spans):
        if joined and start_ms <= joined[-1][1]:
            joined[-1] = (joined[-1][0], max(joined[-1][1], end_ms))
        else:
            joined.append((start_ms, end_ms))
    return joined


def time_under(
    bands: Iterable[Held],
    cut: Cut | None = None,
    lasts: Callable[[int], int | None] = lambda _: None,
) -> float:
    """How long the bands cover, in ms. With `cut`, a moment counts for the share of the raider's
    pulls in which they were still alive then."""

    def before(at_ms: int) -> float:
        return at_ms if cut is None else cut.lived(at_ms)

    return sum(before(end_ms) - before(start_ms) for start_ms, end_ms in _covered(bands, lasts))


def raider_holds(
    rules: ReceivedRules, received: Iterable[Held], pulls: Collection[Seat]
) -> frozenset[int]:
    """The entries the raider receives on a night: those they held in at least half of `pulls`,
    their pulls whose buffs were read (design section 4.3)."""
    on: dict[int, set[Seat]] = defaultdict(set)
    for band in received:
        if band.giver is not None and band.seat in pulls:
            on[band.ability_id].add(band.seat)
    return frozenset(
        given.ability_id for given in rules.gives
        if on[given.ability_id] and 2 * len(on[given.ability_id]) >= len(pulls)
    )


def peers_hold(
    rules: ReceivedRules, received: Iterable[Held], peers: Iterable[Seat]
) -> dict[Seat, frozenset[int]]:
    """The entries each peer received: those another player gave them at all in their kill."""
    entries = {given.ability_id for given in rules.gives}
    found: dict[Seat, set[int]] = {seat: set() for seat in peers}
    for band in received:
        if band.giver is not None and band.ability_id in entries and band.seat in found:
            found[band.seat].add(band.ability_id)
    return {seat: frozenset(held) for seat, held in found.items()}


class Footing(StrEnum):
    """What the raider's damage can be set beside, or why it cannot."""

    EVEN = "even"
    """At least `MIN_PEERS` players received what the raider did."""
    UNEVEN = "uneven"
    """Fewer than that did."""
    UNREAD = "unread"
    """No pull of the raider's that night had its buffs read: their situation is not known."""
    FEW = "few"
    """Fewer than `MIN_PEERS` players of the specialisation in the kills."""
    NO_KILL = "no_kill"
    """No kill of another guild to read the night against."""


def footing(kills: int, peers: int, read: int, alike: int) -> Footing:
    """`kills` near the night, `peers` of the specialisation in them, `read` pulls of the raider's
    whose buffs were read, and `alike` peers in the raider's situation."""
    if not kills:
        return Footing.NO_KILL
    if peers < MIN_PEERS:
        return Footing.FEW
    if not read:
        return Footing.UNREAD
    return Footing.EVEN if alike >= MIN_PEERS else Footing.UNEVEN
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `62 passed`. Then `check.sh`.

- [ ] **Step 5: Commit**

Write `<scratchpad>/message.txt`:

```text
Set one raider beside the players of their specialisation, at even footing

A raider dies and our pulls end before a kill does, so a peer counts at
the moments the raider was alive. Damage a second is only fair beside
players who received the same, and where fewer than three did the rules
say which reason holds rather than drawing a band from two.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/player_measures.py src/wowperf/lab/measures.py tests/lab/test_player_measures.py tests/lab/test_measures.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 4: Read one raider and their peers

A raider is a name and a server (design §3.1). `find_raider` takes `Name` or `Name-Server`, refuses a
name two servers share with the choices, and an unknown one with the list of ours: the other guilds'
players are never looked at. The page's night is that of the raider's latest pull, of the boss and in
the report named where they are.

`read_player` reads everything in one pass. A player is read up to their first death or the pull's
loss: one brought back is not read again, which is what `Alive` says. A hit is in the phase of the
latest window opened at or before it (`phase_visits`), so a phase come back to goes on from where it
stopped. A buff is a gift when another player gave it, or another player's pet; what a monster or the
room puts on a player is not. The raid's haste is read whoever gave it.

**Files:**
- Create: `src/wowperf/lab/player_rows.py`
- Test: `tests/lab/test_player_rows.py`, `tests/lab/rows.py` (after line 146)

**Interfaces:**
- Consumes: `player_hits` of Task 1; `Seat`, `Alive`, `Dealt`, `Held` of Task 3; `kills_near(con, code, encounter, difficulty)` of `level.py`; `COMPARED` and `nights_up_to` of `night_measures.py`; `NightFacts` of `nights.py`
- Produces:
  - `Raider(name: str, server: str | None)` with `.label`; `PlayerChoice(raider, report_code, encounter_id, boss_name, difficulty)`; `OtherSpec(report_code, spec, pulls)`; `Enemy(name, is_boss)`
  - `PlayerRows(choice, class_name, spec, role, nights, absent, other_specs, kills, ours, peers, item_levels, read, dealt, held, abilities, enemies)`
  - `find_raider(con, asked: str) -> Raider`, `shares_name(con, raider) -> bool`
  - `choose_player(con, asked: str, boss: int | None, report_code: str | None) -> PlayerChoice`
  - `read_player(con, choice, raid_wide: Iterable[int]) -> PlayerRows`
  - In `tests/lab/rows.py`: `buff_band(fight_id, source, target, ability_id, start_ms, end_ms, **changes)`, `upkeep(fight_id, **changes)`

**What each test catches:**

| Tests | The wrong implementation they would catch |
| --- | --- |
| Finding the raider | Capitals that matter, a server ignored, a player of another guild found or named in a refusal |
| Choosing the night | The first pull rather than the latest, a boss or a night asked for and not followed |
| The time alive | The last death for the first, a death after the loss lengthening the reading, a teammate's death ending it, time outside every phase lost |
| The damage | Hits after the death, hits on players, a phase come back to started afresh |
| The buffs | A pet's gift lost, one's own buff counted as a gift, a band that runs past the death, the raid's haste dropped where the holder gave it, a pull never read taken for a quiet one |
| The specialisation and the nights | The wrong one of two played as much, a night on another specialisation called an absence, a third earlier night read, a night after the page's own read |
| The peers | A specialisation of the same name in another class, a peer read from fewer than three kills |

- [ ] **Step 1: Write the failing tests**

Modify `tests/lab/rows.py`:

````diff
--- a/tests/lab/rows.py
+++ b/tests/lab/rows.py
@@ -144,6 +144,25 @@ def dealt(
     }
 
 
+def buff_band(
+    fight_id: int, source: int, target: int, ability_id: int, start_ms: int, end_ms: int,
+    **changes: Any,
+) -> Row:
+    """A stretch a buff sat on a player, its times given from the pull's start and stored
+    report-relative."""
+    start = fight_id * PULL_MS
+    return {
+        "report_code": CODE, "fight_id": fight_id, "source_id": source, "target_id": target,
+        "ability_id": ability_id, "start_ms": start + start_ms, "end_ms": start + end_ms,
+        **changes,
+    }
+
+
+def upkeep(fight_id: int, **changes: Any) -> Row:
+    """A pull whose buffs, and debuffs on enemies, were read."""
+    return {"report_code": CODE, "fight_id": fight_id, "version": 1, **changes}
+
+
 def life(
     fight_id: int, actor_id: int, instance: int, arrival_ms: int, death_ms: int | None,
     wave: int = 1, state_at_loss: str = "alive", **changes: Any,
````

Create `tests/lab/test_player_rows.py`:

````python
# ABOUTME: Reading one raider's nights and the players of their spec, from rows written straight in.
# ABOUTME: Who is meant, how long they lived, what they did and what others gave them.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import (
    CODE,
    ability,
    actor,
    buff_band,
    dealt,
    death,
    fight,
    player,
    put,
    reach,
    reference,
    upkeep,
    window,
)
from wowperf.lab.database import Connection
from wowperf.lab.player_measures import Alive, Dealt, Held
from wowperf.lab.player_rows import (
    Enemy,
    OtherSpec,
    PlayerChoice,
    PlayerRows,
    Raider,
    choose_player,
    find_raider,
    read_player,
    shares_name,
)
from wowperf.lab.store import connect

LATER = "def456"
DAY = 86_400_000
INFUSION, LUST, SHOUT = 10060, 2825, 6673


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def emberkin(con: Connection, report_code: str | None = None) -> PlayerChoice:
    return choose_player(con, "Emberkin", None, report_code)


def rows_of(con: Connection) -> PlayerRows:
    return read_player(con, emberkin(con), {LUST})


def one_pull(con: Connection, reach_ms: int = 200_000) -> None:
    """One pull of Emberkin, a Frost Mage, beside Stonewake, a priest."""
    put(con, "fights", fight(1))
    put(con, "pull_reach", reach(1, "lost", reach_ms, 2))
    put(
        con, "players",
        player(1, 11, "Emberkin"),
        player(1, 12, "Stonewake", class_name="Priest", spec="Holy", role="healer"),
    )
    put(
        con, "actors",
        actor(1, 11, "Emberkin", "Player"), actor(1, 12, "Stonewake", "Player"),
        actor(1, 13, "Imp", "Pet", pet_owner=11), actor(1, 14, "Wolf", "Pet", pet_owner=12),
        actor(1, 701, "Blightscale Rawling"), actor(1, 702, "Ula'tek", sub_type="Boss"),
    )


def their_kill(con: Connection, code: str, index: int, **changes: object) -> None:
    """Another guild's kill with one Frost Mage in it, or whoever `changes` says."""
    put(
        con, "fights",
        fight(1, report_code=code, side="others", kill=True, report_start_ms=DAY * index),
    )
    put(con, "reference_kills", reference(1, report_code=code, guild_id=index))
    put(con, "players", player(1, 21, "Кириллица", report_code=code, server="Kirin Tor",
                               **changes))
    put(con, "pull_reach", reach(1, "kill", 240_000, report_code=code))


def test_a_raider_is_found_by_name_whatever_the_capitals_and_by_server(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(1, 12, "Bríala", server="Azjol-Nerub"),
    )

    assert find_raider(con, "emberkin") == Raider("Emberkin", "Hyjal")
    assert find_raider(con, "BRÍALA-azjol-nerub") == Raider("Bríala", "Azjol-Nerub")


def test_a_name_two_servers_share_is_refused_with_the_choices(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(1, 12, "Emberkin", server="Archimonde"),
        player(1, 13, "Stonewake"),
    )

    with pytest.raises(ValueError, match="Emberkin-Archimonde, Emberkin-Hyjal"):
        find_raider(con, "Emberkin")
    found = find_raider(con, "Emberkin-Hyjal")
    assert found == Raider("Emberkin", "Hyjal")
    assert shares_name(con, found)
    assert not shares_name(con, Raider("Stonewake", "Hyjal"))


def test_an_unknown_name_is_refused_with_our_raiders_and_no_one_else_s(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"))
    their_kill(con, "refA", 1)

    with pytest.raises(ValueError, match="Emberkin-Hyjal") as refused:
        find_raider(con, "Кириллица")
    assert "Kirin Tor" not in str(refused.value)


def test_the_page_is_that_of_the_latest_pull_unless_a_boss_or_a_night_is_named(
    con: Connection,
) -> None:
    put(
        con, "fights",
        fight(1), fight(2, encounter_id=3429, boss_name="The Coiled Altar"),
        fight(1, report_code=LATER, report_start_ms=DAY, difficulty=4),
        fight(2, report_code=LATER, report_start_ms=DAY),
    )
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(2, 11, "Emberkin"),
        player(1, 31, "Emberkin", report_code=LATER), player(2, 31, "Emberkin", report_code=LATER),
    )
    who = Raider("Emberkin", "Hyjal")

    # The difficulty is that of the night's first pull at the boss.
    assert choose_player(con, "Emberkin", None, None) == PlayerChoice(
        who, LATER, 3492, "Ula'tek", 4
    )
    assert choose_player(con, "Emberkin", 3429, None) == PlayerChoice(
        who, CODE, 3429, "The Coiled Altar", 5
    )
    assert choose_player(con, "Emberkin", 3492, CODE) == PlayerChoice(
        who, CODE, 3492, "Ula'tek", 5
    )
    with pytest.raises(ValueError, match=r"abc123, 3429 The Coiled Altar \(1 pull\)"):
        choose_player(con, "Emberkin", 3429, LATER)


@pytest.mark.parametrize(
    ("deaths", "alive_ms"),
    [((), 200_000), ((210_000,), 200_000), ((150_000,), 150_000), ((60_000, 90_000), 60_000)],
)
def test_a_player_is_read_up_to_their_first_death_or_the_loss(
    con: Connection, deaths: tuple[int, ...], alive_ms: int
) -> None:
    one_pull(con)
    put(
        con, "death_kinds",
        *(death(1, 11, order, at) for order, at in enumerate(deaths, start=1)),
        death(1, 12, 9, 5_000),
    )
    put(con, "phase_windows", window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 240_000))

    phases: dict[int | None, int] = {1: min(alive_ms, 100_000)}
    if alive_ms > 100_000:
        phases[2] = alive_ms - 100_000
    assert rows_of(con).ours == (Alive((CODE, 1, 11), 200_000, alive_ms, phases),)


def test_time_no_phase_covers_is_kept_apart_as_a_whole_pull_is_on_a_boss_that_names_none(
    con: Connection,
) -> None:
    one_pull(con)
    assert rows_of(con).ours[0].phases == {None: 200_000}

    put(con, "phase_windows", window(1, 0, 1, 20_000, 240_000))
    assert rows_of(con).ours[0].phases == {1: 180_000, None: 20_000}


def test_a_player_s_damage_is_theirs_and_their_pets_while_alive_on_enemies_alone(
    con: Connection,
) -> None:
    one_pull(con)
    put(con, "death_kinds", death(1, 11, 1, 150_000))
    # Stage One is come back to: a hit there is as far into it as was lived before.
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 50_000), window(1, 1, 2, 50_000, 100_000),
        window(1, 2, 1, 100_000, 240_000),
    )
    put(
        con, "damage_done",
        dealt(1, 0, 10_000, 11, 701, 1_000, absorbed=50),
        dealt(1, 1, 10_000, 13, 701, 400),
        dealt(1, 2, 120_000, 11, 702, 300),
        dealt(1, 3, 120_000, 12, 702, 9),
        dealt(1, 4, 30_000, 11, 12, 70),
        dealt(1, 5, 150_001, 11, 702, 5_000),
    )

    rows = rows_of(con)

    seat = (CODE, 1, 11)
    assert rows.dealt == [
        Dealt(seat, 1, 10_000, 900_701, 1_450), Dealt(seat, 1, 70_000, 900_702, 300),
    ]
    assert rows.enemies == {
        900_701: Enemy("Blightscale Rawling", False), 900_702: Enemy("Ula'tek", True),
    }


def test_a_buff_is_received_from_another_player_or_their_pet_within_the_time_alive(
    con: Connection,
) -> None:
    one_pull(con)
    put(con, "death_kinds", death(1, 11, 1, 100_000))
    put(con, "upkeep_pulls", upkeep(1))
    put(con, "abilities", ability(INFUSION, "Power Infusion"), ability(SHOUT, "Battle Shout"))
    put(
        con, "buff_bands",
        buff_band(1, 12, 11, INFUSION, 10_000, 25_000),
        buff_band(1, 14, 11, SHOUT, 90_000, 130_000),
        # Their own, their own pet's, and a monster's: none of them a gift.
        buff_band(1, 11, 11, SHOUT, 0, 50_000),
        buff_band(1, 13, 11, SHOUT, 0, 50_000),
        buff_band(1, 701, 11, 77, 0, 50_000),
        # The haste of the whole raid counts whoever gave it.
        buff_band(1, 11, 11, LUST, 60_000, 100_000),
        # Given once they were dead, and given to someone else.
        buff_band(1, 12, 11, INFUSION, 120_000, 135_000),
        buff_band(1, 11, 12, INFUSION, 10_000, 25_000),
    )

    rows = rows_of(con)

    seat, priest = (CODE, 1, 11), ("Priest", "Holy")
    assert rows.held == [
        Held(seat, LUST, None, 60_000, 100_000),
        Held(seat, SHOUT, priest, 90_000, 100_000),
        Held(seat, INFUSION, priest, 10_000, 25_000),
    ]
    assert rows.read == {seat}
    assert rows.abilities == {INFUSION: "Power Infusion", SHOUT: "Battle Shout"}


def test_a_pull_whose_buffs_were_not_read_is_not_among_those_read(con: Connection) -> None:
    one_pull(con)

    assert rows_of(con).read == frozenset()


def test_the_page_reads_the_specialisation_most_played_that_night_and_says_the_rest(
    con: Connection,
) -> None:
    put(
        con, "fights",
        *(fight(n) for n in (1, 2)),
        *(fight(n, report_code=LATER, report_start_ms=DAY) for n in (1, 2, 3)),
    )
    put(
        con, "players",
        player(1, 11, "Emberkin", spec="Fire"), player(2, 11, "Emberkin"),
        player(1, 31, "Emberkin", report_code=LATER, item_level=710),
        player(2, 31, "Emberkin", report_code=LATER, spec=None, role=None),
        player(3, 31, "Emberkin", report_code=LATER, item_level=None),
    )
    for code, pulls in ((CODE, (1, 2)), (LATER, (1, 2, 3))):
        put(con, "pull_reach", *(reach(n, "lost", 200_000, report_code=code) for n in pulls))

    rows = rows_of(con)

    assert (rows.class_name, rows.spec, rows.role) == ("Mage", "Frost", "damage")
    assert [each.seat for each in rows.ours] == [
        (CODE, 2, 11), (LATER, 1, 31), (LATER, 3, 31)
    ]
    assert rows.other_specs == (OtherSpec(CODE, "Fire", 1), OtherSpec(LATER, None, 1))
    assert rows.item_levels == {(CODE, 2, 11): 700, (LATER, 1, 31): 710}
    assert rows.absent == ()


def test_a_night_wholly_on_another_specialisation_is_no_absence(con: Connection) -> None:
    put(con, "fights", fight(1), fight(1, report_code=LATER, report_start_ms=DAY))
    put(
        con, "players",
        player(1, 11, "Emberkin", spec="Fire"), player(1, 31, "Emberkin", report_code=LATER),
    )
    put(
        con, "pull_reach",
        reach(1, "lost", 200_000), reach(1, "lost", 200_000, report_code=LATER),
    )

    rows = rows_of(con)

    assert [each.seat for each in rows.ours] == [(LATER, 1, 31)]
    assert (rows.absent, rows.other_specs) == ((), (OtherSpec(CODE, "Fire", 1),))


def test_of_two_specialisations_played_as_much_the_page_reads_the_later(con: Connection) -> None:
    put(con, "fights", fight(1), fight(2))
    put(con, "players", player(1, 11, "Emberkin", spec="Fire"), player(2, 11, "Emberkin"))
    put(con, "pull_reach", reach(1, "lost", 200_000), reach(2, "lost", 200_000))

    assert rows_of(con).spec == "Frost"


def test_a_raider_the_log_gives_no_specialisation_is_refused(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin", spec=None))

    with pytest.raises(ValueError, match="no specialisation on report abc123"):
        rows_of(con)


def test_the_page_reads_two_nights_before_its_own_and_none_after(con: Connection) -> None:
    codes = ("n1", "n2", "n3", "n4", "n5")
    for index, code in enumerate(codes):
        put(con, "fights", fight(1, report_code=code, report_start_ms=DAY * index))
        put(con, "pull_reach", reach(1, "lost", 200_000, report_code=code))
        name = "Stonewake" if code == "n3" else "Emberkin"
        put(con, "players", player(1, 11, name, report_code=code))

    rows = read_player(con, emberkin(con, "n4"), {LUST})

    assert [night.report_code for night in rows.nights] == ["n2", "n3", "n4"]
    assert rows.absent == ("n3",)
    assert [each.seat[0] for each in rows.ours] == ["n2", "n4"]


def test_the_peers_are_the_players_of_the_specialisation_in_the_kills_near_the_night(
    con: Connection,
) -> None:
    one_pull(con)
    their_kill(con, "refA", 1)
    their_kill(con, "refB", 2, spec="Fire")
    # Another class has a specialisation of the same name.
    their_kill(con, "refC", 3, class_name="DeathKnight")
    their_kill(con, "refD", 4, item_level=705)
    put(con, "death_kinds", death(1, 21, 1, 80_000, report_code="refD"))
    put(con, "upkeep_pulls", upkeep(1, report_code="refA"))

    rows = rows_of(con)

    assert rows.kills == 4
    assert [(each.seat, each.reach_ms, each.alive_ms) for each in rows.peers] == [
        (("refA", 1, 21), 240_000, 240_000), (("refD", 1, 21), 240_000, 80_000)
    ]
    assert rows.item_levels[("refD", 1, 21)] == 705
    assert rows.read == {("refA", 1, 21)}


def test_with_fewer_than_three_kills_near_nobody_is_read_beside_the_raider(
    con: Connection,
) -> None:
    one_pull(con)
    their_kill(con, "refA", 1)
    their_kill(con, "refB", 2)

    rows = rows_of(con)

    assert (rows.kills, rows.peers) == (0, ())
    assert len(rows.ours) == 1
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_player_rows.py -q -p no:cacheprovider
```

Expected: `1 error`, on `ModuleNotFoundError: No module named 'wowperf.lab.player_rows'`.

- [ ] **Step 3: Write the reader**

Create `src/wowperf/lab/player_rows.py`:

````python
# ABOUTME: Reads one raider's nights at a boss, and the players of their spec in the kills near.
# ABOUTME: A player of another guild is a class and a specialisation; no name of theirs is read.

from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.lab.database import Connection, records
from wowperf.lab.level import kills_near
from wowperf.lab.night_measures import COMPARED, nights_up_to
from wowperf.lab.nights import NightFacts
from wowperf.lab.player_measures import Alive, Dealt, Held, Seat


class Raider(NamedTuple):
    """One of ours. A name alone does not say who: two servers may each have one."""

    name: str
    server: str | None

    @property
    def label(self) -> str:
        return self.name if self.server is None else f"{self.name}-{self.server}"


class PlayerChoice(NamedTuple):
    """Whose page it is, and its night: the pulls of one boss at one difficulty."""

    raider: Raider
    report_code: str
    encounter_id: int
    boss_name: str
    difficulty: int


class OtherSpec(NamedTuple):
    """Pulls of one night the raider played on another specialisation than the page's."""

    report_code: str
    spec: str | None
    pulls: int


class Enemy(NamedTuple):
    name: str | None
    is_boss: bool


class PlayerRows(NamedTuple):
    """What the page is made of. `ours` holds the raider's pulls on the page's specialisation,
    on every night of `nights`, the page's own last, and `peers` the players of that
    specialisation in the `kills` kills. `read` are the seats of both whose buffs were read."""

    choice: PlayerChoice
    class_name: str
    spec: str
    role: str | None
    nights: tuple[NightFacts, ...]
    absent: tuple[str, ...]
    other_specs: tuple[OtherSpec, ...]
    kills: int
    ours: tuple[Alive, ...]
    peers: tuple[Alive, ...]
    item_levels: Mapping[Seat, int]
    read: frozenset[Seat]
    dealt: Sequence[Dealt]
    held: Sequence[Held]
    abilities: Mapping[int, str]
    enemies: Mapping[int, Enemy]


class _Played(NamedTuple):
    seat: Seat
    class_name: str
    spec: str | None
    role: str | None
    item_level: int | None


SEATS = """
seats AS (
  SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id,
         unnest(?) AS alive_ms
)"""
"""The players read, each with how long they were alive; `_seats` fills it."""


def _seats(alive: Sequence[Alive]) -> list[object]:
    return [
        [each.seat[0] for each in alive], [each.seat[1] for each in alive],
        [each.seat[2] for each in alive], [each.alive_ms for each in alive],
    ]


def find_raider(con: Connection, asked: str) -> Raider:
    """The raider of ours `asked` names, as "Name" or "Name-Server", capitals aside. A name two
    servers share is refused with both; a character's name holds no hyphen, a server's may."""
    name, _, server = asked.strip().partition("-")
    ours = [
        Raider(str(found), None if of is None else str(of))
        for found, of in con.execute(
            "SELECT DISTINCT p.name, p.server FROM players p JOIN fights f "
            "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
            "WHERE f.side = 'ours' ORDER BY p.name, p.server"
        ).fetchall()
    ]
    fits = [
        raider for raider in ours
        if raider.name.casefold() == name.casefold()
        and (not server or (raider.server or "").casefold() == server.casefold())
    ]
    if not fits:
        listing = ", ".join(raider.label for raider in ours) or "nobody yet"
        raise ValueError(f"No raider of ours is named {asked}; the lab's pulls hold: {listing}")
    if len(fits) > 1:
        listing = ", ".join(raider.label for raider in fits)
        raise ValueError(f"Several raiders of ours are named {name}; say which: {listing}")
    return fits[0]


def shares_name(con: Connection, raider: Raider) -> bool:
    """Whether another raider of ours has the same name, on another server."""
    [(count,)] = con.execute(
        "SELECT count(DISTINCT coalesce(p.server, '')) FROM players p JOIN fights f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' AND lower(p.name) = lower(?)",
        [raider.name],
    ).fetchall()
    return int(count) > 1


def choose_player(
    con: Connection, asked: str, boss: int | None, report_code: str | None
) -> PlayerChoice:
    """The raider, and the night of their latest pull: of the boss and in the report named,
    where they are. The difficulty is that of their first pull of the boss that night."""
    raider = find_raider(con, asked)
    pulls = records(
        con,
        "SELECT f.report_code, f.encounter_id, f.boss_name, f.difficulty FROM players p "
        "JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' AND p.name = ? AND p.server IS NOT DISTINCT FROM ? "
        "ORDER BY coalesce(f.report_start_ms, 0) + f.start_ms",
        [raider.name, raider.server],
    )
    fits = [
        pull for pull in pulls
        if (boss is None or pull["encounter_id"] == boss)
        and (report_code is None or pull["report_code"] == report_code)
    ]
    if not fits:
        played = Counter(
            (str(pull["report_code"]), int(pull["encounter_id"]), str(pull["boss_name"]))
            for pull in pulls
        )
        listing = "; ".join(
            f"{code}, {encounter} {name} ({count} pull{'' if count == 1 else 's'})"
            for (code, encounter, name), count in played.items()
        )
        raise ValueError(f"{raider.label} has no such pull in the lab; it holds: {listing}")
    latest = fits[-1]
    night = [
        pull for pull in fits
        if (pull["report_code"], pull["encounter_id"])
        == (latest["report_code"], latest["encounter_id"])
    ]
    return PlayerChoice(
        raider=raider, report_code=str(latest["report_code"]),
        encounter_id=int(latest["encounter_id"]), boss_name=str(latest["boss_name"]),
        difficulty=int(night[0]["difficulty"]),
    )


def _our_seats(
    con: Connection, choice: PlayerChoice, nights: Sequence[NightFacts]
) -> list[_Played]:
    rows = con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, p.role, "
        "p.item_level FROM players p "
        "JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' AND f.encounter_id = ? AND f.difficulty = ? "
        "AND f.report_code IN (SELECT unnest(?)) "
        "AND p.name = ? AND p.server IS NOT DISTINCT FROM ? "
        "ORDER BY p.report_code, f.start_ms, p.fight_id",
        [
            choice.encounter_id, choice.difficulty, [night.report_code for night in nights],
            choice.raider.name, choice.raider.server,
        ],
    ).fetchall()
    return [_Played((code, fight, actor), *rest) for code, fight, actor, *rest in rows]


def _peer_seats(
    con: Connection, kills: Collection[tuple[str, int]], class_name: str, spec: str
) -> list[_Played]:
    rows = con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, p.role, "
        "p.item_level FROM players p "
        "WHERE p.report_code || '#' || p.fight_id IN (SELECT unnest(?)) "
        "AND p.class_name = ? AND p.spec = ? "
        "ORDER BY p.report_code, p.fight_id, p.actor_id",
        [sorted(f"{code}#{fight_id}" for code, fight_id in kills), class_name, spec],
    ).fetchall()
    return [_Played((code, fight, actor), *rest) for code, fight, actor, *rest in rows]


def _alive(con: Connection, seats: Sequence[Seat]) -> tuple[Alive, ...]:
    """How long each player was alive, in the pull and in each phase, up to their first death or
    the pull's loss: a player brought back is not read again."""
    rows = con.execute(
        """
WITH seats AS (
  SELECT unnest(?) AS report_code, unnest(?) AS fight_id, unnest(?) AS actor_id
),
lived AS (
  SELECT s.report_code, s.fight_id, s.actor_id, f.start_ms, r.reach_ms,
         least(r.reach_ms, coalesce(min(d.ts) - f.start_ms, r.reach_ms)) AS alive_ms
  FROM seats s
  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  JOIN pull_reach r ON r.report_code = s.report_code AND r.fight_id = s.fight_id
  LEFT JOIN death_kinds d
    ON d.report_code = s.report_code AND d.fight_id = s.fight_id AND d.actor_id = s.actor_id
  GROUP BY s.report_code, s.fight_id, s.actor_id, f.start_ms, r.reach_ms
)
SELECT l.report_code, l.fight_id, l.actor_id, l.reach_ms, l.alive_ms, w.phase_id,
       coalesce(sum(greatest(least(w.end_ms, l.start_ms + l.alive_ms) - w.start_ms, 0)), 0)
         ::BIGINT AS spent_ms
FROM lived l
LEFT JOIN phase_windows w ON w.report_code = l.report_code AND w.fight_id = l.fight_id
GROUP BY l.report_code, l.fight_id, l.actor_id, l.reach_ms, l.alive_ms, w.phase_id
ORDER BY ALL
""",
        [
            [seat[0] for seat in seats], [seat[1] for seat in seats],
            [seat[2] for seat in seats],
        ],
    ).fetchall()
    phases: dict[Seat, dict[int | None, int]] = {}
    lengths: dict[Seat, tuple[int, int]] = {}
    for code, fight_id, actor_id, reach_ms, alive_ms, phase_id, spent_ms in rows:
        seat = (code, fight_id, actor_id)
        lengths[seat] = (reach_ms, alive_ms)
        found = phases.setdefault(seat, {})
        if phase_id is not None and spent_ms:
            found[phase_id] = spent_ms
    for seat, found in phases.items():
        outside = lengths[seat][1] - sum(found.values())
        if outside > 0:
            found[None] = outside
    return tuple(
        Alive(seat=seat, reach_ms=reach, alive_ms=alive, phases=phases[seat])
        for seat, (reach, alive) in lengths.items()
    )


def _dealt(con: Connection, alive: Sequence[Alive]) -> list[Dealt]:
    """What each player did to the enemies while alive, by moment, as `player_hits` attributes
    it. A hit is in the phase of the latest window opened at or before it."""
    rows = con.execute(
        f"""
WITH {SEATS},
hits AS (
  SELECT h.report_code, h.fight_id, h.actor_id, h.ts, f.start_ms, a.game_id, h.damage
  FROM player_hits h
  JOIN seats s
    ON s.report_code = h.report_code AND s.fight_id = h.fight_id AND s.actor_id = h.actor_id
  JOIN fights f
    ON f.report_code = h.report_code AND f.fight_id = h.fight_id
   AND h.ts <= f.start_ms + s.alive_ms
  JOIN actors a
    ON a.report_code = h.report_code AND a.fight_id = h.fight_id AND a.actor_id = h.target_id
  WHERE a.actor_type = 'NPC'
)
SELECT h.report_code, h.fight_id, h.actor_id, v.phase_id,
       coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms) AS in_phase_ms,
       h.game_id, sum(h.damage)::BIGINT AS damage
FROM hits h
ASOF LEFT JOIN phase_visits v
  ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
GROUP BY ALL
ORDER BY ALL
""",
        _seats(alive),
    ).fetchall()
    return [
        Dealt((code, fight, actor), phase, at_ms, game_id, damage)
        for code, fight, actor, phase, at_ms, game_id, damage in rows
    ]


def _held(con: Connection, alive: Sequence[Alive], raid_wide: Iterable[int]) -> list[Held]:
    """The buffs other players gave each player while alive, a pet's as its owner's, and every
    stretch of the `raid_wide` ones, whoever gave them. What a monster or the room put on a
    player is no player's gift, and is left out."""
    rows = con.execute(
        f"""
WITH {SEATS},
given AS (
  SELECT b.report_code, b.fight_id, b.target_id, b.ability_id,
         coalesce(a.pet_owner, b.source_id) AS giver_id,
         greatest(b.start_ms - f.start_ms, 0) AS start_ms,
         least(b.end_ms - f.start_ms, s.alive_ms) AS end_ms
  FROM buff_bands b
  JOIN seats s
    ON s.report_code = b.report_code AND s.fight_id = b.fight_id AND s.actor_id = b.target_id
  JOIN fights f ON f.report_code = b.report_code AND f.fight_id = b.fight_id
  LEFT JOIN actors a
    ON a.report_code = b.report_code AND a.fight_id = b.fight_id AND a.actor_id = b.source_id
)
SELECT g.report_code, g.fight_id, g.target_id, g.ability_id, p.class_name, p.spec,
       g.giver_id = g.target_id AS is_own, g.start_ms, g.end_ms
FROM given g
LEFT JOIN players p
  ON p.report_code = g.report_code AND p.fight_id = g.fight_id AND p.actor_id = g.giver_id
WHERE g.end_ms > g.start_ms
  AND (g.ability_id IN (SELECT unnest(?))
       OR (p.actor_id IS NOT NULL AND g.giver_id <> g.target_id))
ORDER BY ALL
""",
        [*_seats(alive), sorted(raid_wide)],
    ).fetchall()
    return [
        Held(
            seat=(code, fight, actor), ability_id=ability,
            giver=None if is_own or class_name is None else (class_name, spec or ""),
            start_ms=start, end_ms=end,
        )
        for code, fight, actor, ability, class_name, spec, is_own, start, end in rows
    ]


def _read_seats(con: Connection, alive: Sequence[Alive]) -> frozenset[Seat]:
    """The seats of the pulls whose buffs were read: the others say nothing of what was held."""
    rows = con.execute(
        f"WITH {SEATS} SELECT s.report_code, s.fight_id, s.actor_id FROM seats s "
        "JOIN upkeep_pulls u ON u.report_code = s.report_code AND u.fight_id = s.fight_id",
        _seats(alive),
    ).fetchall()
    return frozenset((code, fight, actor) for code, fight, actor in rows)


def _abilities(con: Connection, ability_ids: Iterable[int]) -> dict[int, str]:
    rows = con.execute(
        "SELECT ability_id, min(name) FROM abilities "
        "WHERE name IS NOT NULL AND ability_id IN (SELECT unnest(?)) GROUP BY ability_id",
        [sorted(set(ability_ids))],
    ).fetchall()
    return {int(ability_id): str(name) for ability_id, name in rows}


def _enemies(con: Connection, alive: Sequence[Alive]) -> dict[int, Enemy]:
    rows = con.execute(
        f"WITH {SEATS} SELECT a.game_id, min(a.name), "
        "coalesce(bool_or(a.sub_type = 'Boss'), false) FROM actors a "
        "WHERE a.actor_type = 'NPC' "
        "AND (a.report_code, a.fight_id) IN (SELECT (report_code, fight_id) FROM seats) "
        "GROUP BY a.game_id",
        _seats(alive),
    ).fetchall()
    return {int(game_id): Enemy(name, bool(is_boss)) for game_id, name, is_boss in rows}


def read_player(
    con: Connection, choice: PlayerChoice, raid_wide: Iterable[int]
) -> PlayerRows:
    """Everything the page draws. The page's specialisation is the one the raider played most on
    its night, the later of two played as much (design section 3.1)."""
    nights = nights_up_to(
        con, choice.report_code, choice.encounter_id, choice.difficulty
    )[-COMPARED:]
    played = _our_seats(con, choice, nights)
    tonight = [each for each in played if each.seat[0] == choice.report_code]
    counts = Counter((each.class_name, each.spec) for each in tonight if each.spec is not None)
    if not counts:
        raise ValueError(
            f"The log gives {choice.raider.label} no specialisation on report "
            f"{choice.report_code}: there is nobody to read them beside"
        )
    last = {(each.class_name, each.spec): at for at, each in enumerate(tonight)}
    class_name, spec = max(counts, key=lambda kind: (counts[kind], last[kind]))
    assert spec is not None
    own = [each for each in played if (each.class_name, each.spec) == (class_name, spec)]
    others = Counter(
        (each.seat[0], each.spec) for each in played
        if (each.class_name, each.spec) != (class_name, spec)
    )
    present = {each.seat[0] for each in played}
    kills = kills_near(con, choice.report_code, choice.encounter_id, choice.difficulty)
    peers = _peer_seats(con, kills, class_name, spec)
    ours_alive = _alive(con, [each.seat for each in own])
    peers_alive = _alive(con, [each.seat for each in peers])
    everyone = (*ours_alive, *peers_alive)
    held = _held(con, everyone, raid_wide)
    return PlayerRows(
        choice=choice, class_name=class_name, spec=spec,
        role=next(each.role for each in reversed(own)),
        nights=nights,
        absent=tuple(
            night.report_code for night in nights if night.report_code not in present
        ),
        other_specs=tuple(
            OtherSpec(night.report_code, other, count)
            for night in nights
            for (code, other), count in others.items() if code == night.report_code
        ),
        kills=len(kills), ours=ours_alive, peers=peers_alive,
        item_levels={
            each.seat: each.item_level for each in (*own, *peers) if each.item_level is not None
        },
        read=_read_seats(con, everyone),
        dealt=_dealt(con, everyone),
        held=held,
        abilities=_abilities(con, (band.ability_id for band in held)),
        enemies=_enemies(con, everyone),
    )
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `19 passed`. Then `check.sh`.

- [ ] **Step 5: Commit**

Write `<scratchpad>/message.txt`:

```text
Read one raider's nights, and their specialisation in the kills near

The page is for one raider, so the reader finds them by name and server
and reads the other guilds' players by class and specialisation alone.
Everyone is read up to their first death, on what they did and on what
others gave them, from the bands the first slice stored.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/player_rows.py tests/lab/test_player_rows.py tests/lab/rows.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 5: The view model

Every figure is a `Reading`: the raider's on each night, as marks, beside the peers' band. The drawing
starts at zero and ends at the highest of the marks and of the middle half; the range past it is
written in the tooltip and not drawn, or one peer would flatten every row.

A row is kept where either side gives it enough: 2 % of the damage for a type of enemy, 10 % of the
time alive for a buff received, tonight or in the peers' median. The other types of enemy are one row,
« le reste ». A type of enemy that takes nothing from the raider and a third of the peers' damage thus
has its row, and that row is the point of the table.

`as_json` writes each figure as the page writes it, so that a later note can only quote what the page
shows.

**Files:**
- Create: `src/wowperf/lab/player_model.py`, `tests/lab/player_page.py`
- Test: `tests/lab/test_player_model.py`

**Interfaces:**
- Consumes: everything Tasks 2 to 4 produce; `Measure`, `Part`, `pooled`, `value_text` of `measures.py`; `Night`, `name_nights` of `nights.py`; `Mob` of `spell_facts.py`
- Produces:
  - `build_player_page(rows: PlayerRows, rules: ReceivedRules, names: SpecNames, phases: Mapping[int, str], mobs: Mapping[int, Mob]) -> PlayerPage`
  - `readings_of(page) -> list[Reading]`, `as_json(page) -> str`
  - `Reading(key, label, unit, badge, marks: tuple[Mark, ...], band: Band | None, weight)`
  - The keys: `player.dead`, `player.raid_wide`, `player.received.<ability id>`, `player.damage.<phase>`, `player.share.<phase>.<game id or rest>`, `player.rate.<phase>.<game id or rest>`; the phase is left out on a boss that names none
  - In `tests/lab/player_page.py`: `facts(...) -> PlayerRows`, `page_of(rows) -> PlayerPage`, and the builders `ours`, `peer`, `lived`, `hit`, `buff`

**What each test catches:**

| Tests | The wrong implementation they would catch |
| --- | --- |
| A night's rate, the drawing | A mean of the pulls' rates; peers read whole; a scale set by the furthest peer |
| The situation, four tests | Rates read beside every peer, shares beside the few alike, a peer with a Power Infusion set beside a raider without, a kill never read counted as one without |
| Too few peers | A band from two, or the raider's own nights lost with it |
| The rows by target | No floor, a floor on one side alone, the rest dropped, two types of one name not told apart |
| The phases | One of a few seconds drawn, one of an earlier night alone drawn, a boss that names none left out |
| What was received | The deciding buff not first or left out where it is absent, the raid's haste listed as a gift, the peers' givers passed off as the raider's, a band past its length |
| The time dead | A kill's whole length read, instead of our moments |
| The healer, the nights left out, the measures file | A damage block for a healer; an absence without a word; a figure in the file that the page does not write |

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/player_page.py`:

````python
# ABOUTME: One raider's nights and their peers as facts, for the tests of the page and its model.
# ABOUTME: Each builder fills what a test leaves out; no database, and the sanctioned names only.

from collections.abc import Sequence
from typing import Any

from wowperf.lab.nights import NightFacts
from wowperf.lab.player_measures import Alive, Dealt, Held, Seat
from wowperf.lab.player_model import PlayerPage, build_player_page
from wowperf.lab.player_rows import Enemy, PlayerChoice, PlayerRows, Raider
from wowperf.lab.received import Given, RaidWide, ReceivedRules
from wowperf.lab.specs import load_spec_names

BEFORE, TONIGHT = "before", "tonight"
DAY = 86_400_000
INFUSION, LUST, SHOUT = 10060, 2825, 6673
RAWLING, BOSS, CLUTCH = 701, 702, 703
PRIEST, WARRIOR = ("Priest", "Holy"), ("Warrior", "Arms")
PHASES = {1: "P1", 2: "P2"}
RULES = ReceivedRules(
    gives=(Given(ability_id=INFUSION, name="Infusion de puissance", lasts_ms=15_000),),
    raid_wide=RaidWide(name="Bloodlust ou équivalent", ability_ids=frozenset({LUST})),
)


def ours(fight_id: int, night: str = TONIGHT) -> Seat:
    return (night, fight_id, 11)


def peer(index: int) -> Seat:
    return (f"ref{index}", 1, 21)


def lived(seat: Seat, p1: int = 100_000, p2: int = 0, reach_ms: int | None = None) -> Alive:
    phases: dict[int | None, int] = {1: p1} if not p2 else {1: p1, 2: p2}
    return Alive(seat, p1 + p2 if reach_ms is None else reach_ms, p1 + p2, phases)


def hit(seat: Seat, damage: int, target: int = BOSS, phase: int = 1, at_ms: int = 1_000) -> Dealt:
    return Dealt(seat, phase, at_ms, target, damage)


def buff(
    seat: Seat, start_ms: int, end_ms: int, ability_id: int = INFUSION,
    giver: tuple[str, str] | None = PRIEST,
) -> Held:
    return Held(seat, ability_id, giver, start_ms, end_ms)


def facts(
    mine: Sequence[Alive], peers: Sequence[Alive] = (), dealt: Sequence[Dealt] = (),
    held: Sequence[Held] = (), **changes: Any,
) -> PlayerRows:
    """A Frost Mage's nights, every pull's buffs read unless `changes` says."""
    everyone = [*mine, *peers]
    return PlayerRows(
        **{
            "choice": PlayerChoice(Raider("Emberkin", "Hyjal"), TONIGHT, 3492, "Ula'tek", 5),
            "class_name": "Mage", "spec": "Frost", "role": "damage",
            "nights": (NightFacts(report_code=BEFORE, report_start_ms=0),
                       NightFacts(report_code=TONIGHT, report_start_ms=DAY)),
            "absent": (), "other_specs": (), "kills": len(peers), "ours": tuple(mine),
            "peers": tuple(peers), "item_levels": {each.seat: 700 for each in everyone},
            "read": frozenset(each.seat for each in everyone), "dealt": dealt, "held": held,
            "abilities": {SHOUT: "Battle Shout"},
            "enemies": {RAWLING: Enemy("Blightscale Rawling", False),
                        BOSS: Enemy("Ula'tek", True), CLUTCH: Enemy(None, False)},
            **changes,
        }
    )


def page_of(rows: PlayerRows) -> PlayerPage:
    return build_player_page(rows, RULES, load_spec_names(), PHASES, {})
````

Create `tests/lab/test_player_model.py`:

````python
# ABOUTME: The view model of a raider's page: what each row states, and beside which peers.
# ABOUTME: Each reason there is no band, what the drawing shows, and what the measures file says.

import json

import pytest

from tests.lab.player_page import (
    BEFORE,
    BOSS,
    CLUTCH,
    INFUSION,
    LUST,
    PRIEST,
    RAWLING,
    SHOUT,
    TONIGHT,
    WARRIOR,
    buff,
    facts,
    hit,
    lived,
    ours,
    page_of,
    peer,
)
from wowperf.lab.nights import NightFacts
from wowperf.lab.player_measures import Footing
from wowperf.lab.player_model import DamageBlock, PlayerPage, Reading, as_json, readings_of
from wowperf.lab.player_rows import OtherSpec


def damage(page: PlayerPage) -> DamageBlock:
    assert page.damage is not None
    return page.damage


def texts(reading: Reading) -> list[str | None]:
    return [mark.text for mark in reading.marks]


def test_a_night_s_damage_is_one_rate_over_its_pulls_beside_the_peers_middle() -> None:
    page = page_of(
        facts(
            [lived(ours(1)), lived(ours(2), p1=300_000), lived(ours(1, BEFORE))],
            [lived(peer(n), p1=300_000) for n in range(1, 6)],
            [
                hit(ours(1), 10_000_000), hit(ours(2), 6_000_000), hit(ours(1, BEFORE), 2_500_000),
                *(hit(peer(n), n * 2_000_000) for n in range(1, 6)),
            ],
        )
    )

    [row] = damage(page).phases
    assert (row.phase.name, row.pulls, row.lived) == ("P1", 2, "6:40")
    # 16 million in 400 s, and not the mean of 100 k and 20 k.
    assert texts(row.rate) == ["25,0 k", "40,0 k"]
    # A peer's 300 s count for the 100 s both pulls had and half of the 200 s one had.
    assert row.rate.band is not None
    assert (row.rate.band.median, row.rate.band.count) == ("30,0 k", 5)
    assert (row.rate.band.low_half, row.rate.band.high_half) == ("20,0 k", "40,0 k")
    assert (row.rate.band.low, row.rate.band.high) == ("10,0 k", "50,0 k")


def test_a_drawing_starts_at_zero_and_ends_at_the_highest_mark_or_middle_half() -> None:
    """The fifth peer did 50 million: drawn to them, every row would be flattened."""
    page = page_of(
        facts(
            [lived(ours(1)), lived(ours(1, BEFORE))],
            [lived(peer(n)) for n in range(1, 6)],
            [
                hit(ours(1), 8_000_000), hit(ours(1, BEFORE), 2_000_000),
                *(hit(peer(n), n * 1_000_000) for n in range(1, 5)), hit(peer(5), 50_000_000),
            ],
        )
    )

    rate = damage(page).phases[0].rate
    assert [mark.left for mark in rate.marks] == [25.0, 100.0]
    assert rate.band is not None
    assert (rate.band.left, rate.band.width, rate.band.middle) == (25.0, 25.0, 37.5)


def test_damage_a_second_is_read_beside_the_peers_who_received_the_same() -> None:
    """Two peers of five had a Power Infusion, as the raider had: too few for a band. The
    shares by target keep all five."""
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(1, 6)],
            [hit(ours(1), 100), *(hit(peer(n), 100) for n in range(1, 6))],
            [buff(ours(1), 0, 15_000), buff(peer(1), 0, 15_000), buff(peer(2), 0, 15_000)],
        )
    )

    assert page.footing is Footing.UNEVEN
    assert (page.peers.count, page.peers.read, page.peers.alike) == (5, 5, 2)
    assert damage(page).phases[0].rate.band is None
    [target] = damage(page).targets[0].rows
    assert target.rate.band is None
    assert target.share.band is not None and target.share.band.count == 5


def test_a_peer_with_a_power_infusion_is_no_model_for_a_raider_without() -> None:
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(1, 5)],
            [hit(ours(1), 100), *(hit(peer(n), 1_000_000 * n) for n in range(1, 5))],
            [buff(peer(4), 0, 15_000)],
        )
    )

    assert page.footing is Footing.EVEN
    band = damage(page).phases[0].rate.band
    assert band is not None and (band.count, band.high) == (3, "30,0 k")
    assert page.peers.alike_label == "Mages Givre"


def test_pulls_whose_buffs_were_not_read_leave_the_situation_unknown() -> None:
    mine, peers = [lived(ours(1))], [lived(peer(n)) for n in range(1, 5)]
    page = page_of(
        facts(
            mine, peers, [hit(ours(1), 100), *(hit(each.seat, 100) for each in peers)],
            read=frozenset(each.seat for each in peers),
        )
    )

    assert page.footing is Footing.UNREAD
    assert page.situations[-1].received is None
    assert damage(page).phases[0].rate.band is None
    assert damage(page).targets[0].rows[0].share.band is not None


def test_a_peer_whose_kill_was_not_read_is_in_no_situation() -> None:
    peers = [lived(peer(n)) for n in range(1, 5)]
    read = frozenset({ours(1), peer(1), peer(2)})
    page = page_of(facts([lived(ours(1))], peers, [hit(ours(1), 100)], read=read))

    assert (page.footing, page.peers.read, page.peers.alike) == (Footing.UNEVEN, 2, 2)


@pytest.mark.parametrize(
    ("kills", "peers", "footing"), [(0, 0, Footing.NO_KILL), (50, 2, Footing.FEW)]
)
def test_with_too_few_peers_the_nights_still_stand_side_by_side(
    kills: int, peers: int, footing: Footing
) -> None:
    page = page_of(
        facts(
            [lived(ours(1)), lived(ours(1, BEFORE))], [lived(peer(n)) for n in range(peers)],
            [hit(ours(1), 5_000_000), hit(ours(1, BEFORE), 4_000_000)], kills=kills,
        )
    )

    assert page.footing is footing
    assert all(reading.band is None for reading in readings_of(page))
    assert texts(damage(page).phases[0].rate) == ["40,0 k", "50,0 k"]


def test_a_type_of_enemy_has_its_row_where_either_side_gives_it_enough() -> None:
    """The Rawlings take 1 % of ours and 50 % of the peers'. The nameless one takes 1 % of both,
    and is in the rest."""
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(1, 4)],
            [
                hit(ours(1), 98, BOSS), hit(ours(1), 1, RAWLING), hit(ours(1), 1, CLUTCH),
                *(hit(peer(n), 49, BOSS) for n in range(1, 4)),
                *(hit(peer(n), 50, RAWLING) for n in range(1, 4)),
                *(hit(peer(n), 1, CLUTCH) for n in range(1, 4)),
            ],
        )
    )

    [table] = damage(page).targets
    assert [
        (row.target.game_id, row.share.marks[-1].text, row.share.band and row.share.band.median)
        for row in table.rows
    ] == [(BOSS, "98,0 %", "49,0 %"), (RAWLING, "1,0 %", "50,0 %"), (None, "1,0 %", "1,0 %")]


def test_two_types_of_one_name_are_told_apart() -> None:
    rows = facts([lived(ours(1))], (), [hit(ours(1), 50, BOSS), hit(ours(1), 50, RAWLING)])
    twins = {**rows.enemies, RAWLING: rows.enemies[BOSS]}
    page = page_of(rows._replace(enemies=twins))

    assert [row.target.shares_name for row in damage(page).targets[0].rows] == [True, True]


def test_a_phase_is_drawn_where_the_raider_was_alive_in_it_ten_seconds_tonight() -> None:
    page = page_of(
        facts(
            [
                lived(ours(1), p2=9_999), lived(ours(2), p1=5_000),
                lived(ours(1, BEFORE), p2=60_000),
            ],
            (), [hit(ours(1), 100), hit(ours(1, BEFORE), 100, phase=2)],
        )
    )

    assert [(row.phase.name, row.pulls) for row in damage(page).phases] == [("P1", 1)]


def test_a_boss_that_names_no_phase_is_read_whole() -> None:
    page = page_of(
        facts([lived(ours(1))._replace(phases={None: 100_000})], (),
              [hit(ours(1), 1_000_000)._replace(phase_id=None)])
    )

    [row] = damage(page).phases
    assert row.phase.is_whole
    assert (row.rate.key, row.rate.label) == ("player.damage", "Dégâts par seconde en vie")
    assert row.rate.marks[-1].text == "10,0 k"


def test_what_others_gave_is_listed_the_deciding_ones_first_then_by_time() -> None:
    short, long = 77, 88
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(1, 4)],
            held=[
                buff(ours(1), 0, 20_000, short), buff(ours(1), 0, 9_999, 99),
                buff(ours(1), 50_000, 90_000, SHOUT, WARRIOR),
                buff(ours(1), 0, 90_000, LUST),
                *(buff(peer(n), 0, 30_000, long, WARRIOR) for n in range(1, 4)),
            ],
            abilities={
                SHOUT: "Battle Shout", LUST: "Bloodlust", short: "Regrowth", long: "Visage",
                99: "Riptide",
            },
        )
    )

    assert [
        (row.name, row.counts, row.givers, row.is_peers_own, row.time.marks[-1].text)
        for row in page.received
    ] == [
        ("Infusion de puissance", True, (), False, "0,0 %"),
        ("Battle Shout", False, ("Guerrier Armes",), False, "40,0 %"),
        ("Visage", False, ("Guerrier Armes",), True, "0,0 %"),
        ("Regrowth", False, ("Prêtre Sacré",), False, "20,0 %"),
    ]
    assert page.raid_wide.marks[-1].text == "90,0 %"


def test_a_power_infusion_counts_for_no_more_than_it_lasts_and_twice_at_once_for_one() -> None:
    page = page_of(
        facts(
            [lived(ours(1))], (),
            held=[
                buff(ours(1), 0, 90_000),
                buff(ours(1), 5_000, 20_000, giver=("Priest", "Shadow")),
            ],
        )
    )

    [row] = page.received
    assert row.time.marks[-1].text == "20,0 %"
    assert row.givers == ("Prêtre Ombre", "Prêtre Sacré")


def test_only_the_kinds_of_giver_that_gave_most_are_named() -> None:
    kinds = [("Mage", "Fire"), ("Mage", "Arcane"), ("Druid", "Feral"), ("Rogue", "Outlaw")]
    held = [
        buff(ours(1), 20_000 * at, 20_000 * at + 10_000, SHOUT, giver)
        for at, giver in enumerate([*kinds, ("Mage", "Fire")])
    ]
    page = page_of(facts([lived(ours(1))], (), held=held))

    assert page.received[1].givers == ("Mage Feu", "Druide Farouche", "Mage Arcanes")
    assert page.received[1].more == 1


def test_each_night_says_its_own_situation() -> None:
    page = page_of(
        facts(
            [lived(ours(1)), lived(ours(1, BEFORE)), lived(ours(2, BEFORE))], (),
            held=[buff(ours(1, BEFORE), 0, 15_000)],
        )
    )

    assert [(each.night.report_code, each.received) for each in page.situations] == [
        (BEFORE, ("Infusion de puissance",)), (TONIGHT, ())
    ]


def test_the_time_spent_dead_stops_at_the_loss_and_is_read_at_our_moments() -> None:
    """Both our pulls were lost at 100 s: a peer dead from 50 s on was dead for half of them,
    whatever the 300 s of their kill."""
    page = page_of(
        facts(
            [lived(ours(1), p1=80_000, reach_ms=100_000), lived(ours(2))],
            [lived(peer(n), p1=50_000, reach_ms=300_000) for n in range(1, 4)],
        )
    )

    assert page.dead.marks[-1].text == "10,0 %"
    assert page.dead.band is not None and page.dead.band.median == "50,0 %"


def test_a_healer_has_no_damage_block() -> None:
    page = page_of(facts([lived(ours(1))], (), [hit(ours(1), 100)], role="healer"))

    assert page.is_healer and page.damage is None
    assert [reading.key for reading in readings_of(page)] == [
        "player.dead", "player.raid_wide", f"player.received.{INFUSION}"
    ]


def test_a_night_without_the_raider_or_on_another_specialisation_has_no_column() -> None:
    nights = tuple(
        NightFacts(report_code=code, report_start_ms=86_400_000 * at)
        for at, code in enumerate(("gone", BEFORE, TONIGHT))
    )
    page = page_of(
        facts(
            [lived(ours(1))], (), nights=nights, absent=("gone",),
            other_specs=(OtherSpec(BEFORE, "Fire", 4), OtherSpec(TONIGHT, None, 1)),
        )
    )

    assert [night.report_code for night in page.nights] == [TONIGHT]
    assert [night.report_code for night in page.absent] == ["gone"]
    assert [(each.night.report_code, each.label, each.pulls) for each in page.other_specs] == [
        (BEFORE, "Mage Feu", 4),
        (TONIGHT, "une spécialisation que le journal ne donne pas", 1),
    ]


def test_the_measures_file_states_each_figure_as_the_page_writes_it() -> None:
    page = page_of(
        facts(
            [lived(ours(1))], [lived(peer(n)) for n in range(1, 4)],
            [hit(ours(1), 5_000_000), *(hit(peer(n), 4_000_000) for n in range(1, 4))],
            [buff(ours(1), 0, 15_000, giver=PRIEST)],
        )
    )

    written = json.loads(as_json(page))

    assert (written["player"], written["report"], written["encounter_id"]) == (
        "Emberkin", TONIGHT, 3492
    )
    assert written["footing"] == "uneven"
    assert written["nights"] == [
        {"report": TONIGHT, "label": "02/01", "received": ["Infusion de puissance"]}
    ]
    by_key = {measure["key"]: measure for measure in written["measures"]}
    assert len(by_key) == len(written["measures"]) == len(readings_of(page))
    assert all(key.startswith("player.") for key in by_key)
    assert by_key["player.damage.1"]["nights"] == ["50,0 k"]
    assert by_key["player.damage.1"]["peers"] is None
    assert by_key[f"player.share.1.{BOSS}"]["peers"] == {
        "median": "100,0 %", "low_half": "100,0 %", "high_half": "100,0 %", "low": "100,0 %",
        "high": "100,0 %", "count": 3,
    }
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_player_model.py -q -p no:cacheprovider
```

Expected: `1 error`, on `ModuleNotFoundError: No module named 'wowperf.lab.player_model'`.

- [ ] **Step 3: Write the view model**

Create `src/wowperf/lab/player_model.py`:

````python
# ABOUTME: The view model of a raider's page, in French: their situation, then their damage.
# ABOUTME: Pure. It sets a night beside the peers' median and middle half, and judges nothing.

import json
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.figures import Badge, clock
from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit, pooled, value_text
from wowperf.lab.nights import Night, name_nights
from wowperf.lab.player_measures import (
    MIN_PEERS,
    PHASE_FLOOR_MS,
    Footing,
    Held,
    PeerBand,
    PhaseDamage,
    Seat,
    damage_by_seat,
    footing,
    peer_band,
    peers_hold,
    phase_cuts,
    raider_holds,
    time_under,
)
from wowperf.lab.player_rows import Enemy, PlayerRows
from wowperf.lab.received import ReceivedRules
from wowperf.lab.specs import SpecNames
from wowperf.lab.spell_facts import Mob

SHARE_FLOOR = 2
"""A type of enemy has its row where it takes this share of the damage, in percent, tonight or
in the peers' median. The rest of them are one row together."""

RECEIVED_FLOOR = 10
"""A buff received has its row where it is on for this share of the time alive, in percent,
tonight or in the peers' median."""

NAMELESS = "PNJ sans nom"

HEALER = "healer"
"""The role whose page has no damage block, as the lab stores it."""

GIVERS = 3
"""How many kinds of giver a buff's row names, those that gave it most."""


class Mark(Frozen):
    """The raider's figure on one night, and where it stands on its row's drawing, in percent of
    the width. `text` and `left` are None on a night that has none."""

    night: Night
    text: str | None
    left: float | None


class Band(Frozen):
    """The peers' figures as the page writes them, and where they stand on the drawing."""

    median: str
    low_half: str
    high_half: str
    low: str
    high: str
    count: int
    left: float
    width: float
    middle: float


class Reading(Frozen):
    """One figure: the raider's on each night, the page's own last, beside the peers' band, None
    where too few of them have it. `weight` is the higher of tonight's figure and the peers'
    median, by which rows are kept and ordered."""

    key: str
    label: str
    unit: Unit
    badge: Badge
    marks: tuple[Mark, ...]
    band: Band | None
    weight: float


class PhaseName(Frozen):
    """A phase as the raid calls it. `phase_id` is None for what no phase covers, and `is_whole`
    says that nothing is covered: the boss names no phase."""

    phase_id: int | None
    name: str | None
    is_whole: bool


class PhaseRow(Frozen):
    """The raider's damage in one phase: over how many pulls of the night, and how long alive."""

    phase: PhaseName
    pulls: int
    lived: str
    rate: Reading


class TargetKind(Frozen):
    """A type of enemy, or with no `game_id` the rest of them together."""

    game_id: int | None
    name: str | None
    is_boss: bool = False
    shares_name: bool = False


class TargetRow(Frozen):
    target: TargetKind
    share: Reading
    rate: Reading


class PhaseTargets(Frozen):
    phase: PhaseName
    rows: tuple[TargetRow, ...]


class DamageBlock(Frozen):
    phases: tuple[PhaseRow, ...]
    targets: tuple[PhaseTargets, ...]


class ReceivedRow(Frozen):
    """A buff other players gave, and who: tonight's givers, or with `is_peers_own` the peers',
    where the raider had none. `more` counts the kinds of giver left unnamed. `counts` says it
    changes the comparison."""

    ability_id: int
    name: str
    givers: tuple[str, ...]
    more: int
    is_peers_own: bool
    counts: bool
    time: Reading


class NightSituation(Frozen):
    """What the raider received on one night, of the buffs that change the comparison, by name;
    None where none of its pulls had its buffs read."""

    night: Night
    received: tuple[str, ...] | None


class OtherSpecPulls(Frozen):
    night: Night
    label: str
    pulls: int


class PeerGroup(Frozen):
    """Who the figures are set beside. `alike` counts the peers in the raider's situation, among
    the `read` whose buffs are known; `label` names them all and `alike_label` those."""

    kills: int
    count: int
    read: int
    alike: int
    label: str
    alike_label: str


class PlayerPage(Frozen):
    name: str
    label: str
    is_healer: bool
    boss: str
    difficulty: int
    encounter_id: int
    night: Night
    nights: tuple[Night, ...]
    pulls: int
    pulls_read: int
    absent: tuple[Night, ...]
    other_specs: tuple[OtherSpecPulls, ...]
    item_level: int | None
    peers_item_level: float | None
    dead: Reading
    peers: PeerGroup
    footing: Footing
    given: tuple[str, ...]
    situations: tuple[NightSituation, ...]
    raid_wide_name: str
    raid_wide: Reading
    received: tuple[ReceivedRow, ...]
    damage: DamageBlock | None
    mobs: dict[int, Mob]
    min_peers: int = MIN_PEERS
    phase_floor: int = PHASE_FLOOR_MS // 1000
    share_floor: int = SHARE_FLOOR
    received_floor: int = RECEIVED_FLOOR


def _pull(seat: Seat) -> PullKey:
    return seat[0], seat[1]


def _place(value: float, top: float) -> float:
    return round(100 * value / top, 2) if top > 0 else 0.0


def read_beside(
    measure: Measure, nights: Sequence[Night], peers: Iterable[float]
) -> Reading:
    """A measure of the raider's on each night, beside what each peer's own figure is, in the
    measure's unit. The drawing starts at zero and ends at the highest of what it shows: the
    marks and the middle half. The range past it is written, not drawn."""
    figures = [
        pooled(
            measure.unit,
            [part for (code, _), part in measure.parts.items() if code == night.report_code],
        )
        for night in nights
    ]
    found = peer_band(list(peers))
    top = max(
        [figure for figure in figures if figure is not None]
        + ([] if found is None else [found.high_half]),
        default=0.0,
    )
    return Reading(
        key=measure.key, label=measure.label, unit=measure.unit, badge=measure.badge,
        marks=tuple(
            Mark(
                night=night,
                text=None if figure is None else value_text(measure.unit, figure),
                left=None if figure is None else max(_place(figure, top), 0.0),
            )
            for night, figure in zip(nights, figures, strict=True)
        ),
        band=None if found is None else _band(found, measure.unit, top),
        weight=max(figures[-1] or 0.0, 0.0 if found is None else found.median),
    )


def _band(found: PeerBand, unit: Unit, top: float) -> Band:
    left = max(_place(found.low_half, top), 0.0)
    return Band(
        median=value_text(unit, found.median),
        low_half=value_text(unit, found.low_half), high_half=value_text(unit, found.high_half),
        low=value_text(unit, found.low), high=value_text(unit, found.high), count=found.count,
        left=left, width=round(max(_place(found.high_half, top) - left, 0.0), 2),
        middle=max(_place(found.median, top), 0.0),
    )


def _key(*names: object) -> str:
    return ".".join(["player", *(str(name) for name in names if name is not None)])


def _measure(key: str, label: str, unit: Unit, parts: Mapping[PullKey, Part]) -> Measure:
    # No verdict is read from it yet, so which way is better is never asked of it.
    return Measure(
        key=key, label=label, unit=unit, better=Better.HIGHER, badge=Badge.DERIVED, parts=parts
    )


def _percent(part: float, whole: float) -> float | None:
    return 100 * part / whole if whole > 0 else None


def _known(values: Iterable[float | None]) -> list[float]:
    return [value for value in values if value is not None]


Amount = Callable[[PhaseDamage], float]
"""What a row counts of a player's damage in a phase: all of it, or what one type took."""


class _Phase:
    """One phase's damage: ours by pull, and the peers' at our moments. A rate is read beside
    the peers in the raider's situation, `alike`, and a share beside them all."""

    def __init__(
        self, name: PhaseName, nights: Sequence[Night], ours: Mapping[Seat, PhaseDamage],
        peers: Mapping[Seat, PhaseDamage], alike: frozenset[Seat],
    ) -> None:
        self.name, self.nights, self.ours = name, nights, ours
        self.peers = list(peers.values())
        self.alike = [found for seat, found in peers.items() if seat in alike]
        self.tonight = [
            found for seat, found in ours.items() if seat[0] == nights[-1].report_code
        ]
        self.where = "" if name.name is None else f", {name.name}"

    def rate(self, key: str, label: str, amount: Amount, *names: object) -> Reading:
        parts = {
            _pull(seat): Part(amount(found), found.lived_ms) for seat, found in self.ours.items()
        }
        return read_beside(
            _measure(
                _key(key, self.name.phase_id, *names), f"{label}{self.where}", Unit.PER_SECOND,
                parts,
            ),
            self.nights,
            [1000 * amount(found) / found.lived_ms for found in self.alike],
        )

    def share(self, key: str, label: str, amount: Amount, *names: object) -> Reading:
        parts = {
            _pull(seat): Part(amount(found), found.total) for seat, found in self.ours.items()
        }
        return read_beside(
            _measure(
                _key(key, self.name.phase_id, *names), f"{label}{self.where}", Unit.PERCENT, parts
            ),
            self.nights,
            _known(_percent(amount(found), found.total) for found in self.peers),
        )

    def target(self, target: TargetKind, name: str, amount: Amount) -> TargetRow:
        key = "rest" if target.game_id is None else target.game_id
        return TargetRow(
            target=target,
            share=self.share("share", f"Part des dégâts sur {name}", amount, key),
            rate=self.rate("rate", f"Dégâts par seconde sur {name}", amount, key),
        )

    def targets(self, enemies: Mapping[int, Enemy], shared: frozenset[str | None]) -> PhaseTargets:
        """A row for each type that takes enough of the damage, the most first, and one for the
        rest of them."""
        met = sorted({
            game_id for found in (*self.tonight, *self.peers) for game_id in found.by_target
        })

        def on(game_id: int) -> Amount:
            return lambda found: found.by_target.get(game_id, 0)

        rows = [
            self.target(
                TargetKind(
                    game_id=game_id, name=enemies[game_id].name,
                    is_boss=enemies[game_id].is_boss, shares_name=enemies[game_id].name in shared,
                ),
                enemies[game_id].name or NAMELESS, on(game_id),
            )
            for game_id in met
        ]
        kept = sorted(
            (row for row in rows if row.share.weight >= SHARE_FLOOR),
            key=lambda row: -row.share.weight,
        )
        left = [on(game_id) for game_id in met
                if game_id not in {row.target.game_id for row in kept}]
        if left:
            kept.append(
                self.target(
                    TargetKind(game_id=None, name=None), "le reste",
                    lambda found: sum(amount(found) for amount in left),
                )
            )
        return PhaseTargets(phase=self.name, rows=tuple(kept))


def _damage_block(
    rows: PlayerRows, nights: Sequence[Night], alike: frozenset[Seat],
    phases: Mapping[int, str],
) -> DamageBlock:
    """The raider's damage a second alive by phase, then by type of enemy in each."""
    cuts = phase_cuts(
        each for each in rows.ours if each.seat[0] == nights[-1].report_code
    )
    ours = damage_by_seat(rows.ours, rows.dealt)
    peers = damage_by_seat(rows.peers, rows.dealt, cuts)
    in_order = sorted(cuts, key=lambda phase_id: (phase_id is None, phase_id or 0))
    names = Counter(enemy.name for enemy in rows.enemies.values())
    shared = frozenset(name for name, count in names.items() if count > 1)
    read = [
        _Phase(
            PhaseName(
                phase_id=phase_id, name=None if phase_id is None else phases.get(phase_id),
                is_whole=in_order == [None],
            ),
            nights,
            {seat: found[phase_id] for seat, found in ours.items() if phase_id in found},
            {seat: found[phase_id] for seat, found in peers.items() if phase_id in found},
            alike,
        )
        for phase_id in in_order
    ]
    return DamageBlock(
        phases=tuple(
            PhaseRow(
                phase=phase.name, pulls=len(phase.tonight),
                lived=clock(sum(found.lived_ms for found in phase.tonight)),
                rate=phase.rate("damage", "Dégâts par seconde en vie", lambda found: found.total),
            )
            for phase in read
        ),
        targets=tuple(phase.targets(rows.enemies, shared) for phase in read),
    )


class _Buffs:
    """The time each player spent under a buff, ours whole and the peers' at our moments."""

    def __init__(self, rows: PlayerRows, rules: ReceivedRules, tonight: str) -> None:
        self.lasts = {given.ability_id: given.lasts_ms for given in rules.gives}.get
        self.ours = [each for each in rows.ours if each.seat in rows.read]
        self.peers = [each for each in rows.peers if each.seat in rows.read]
        self.cut = cut_at(
            [each.alive_ms for each in self.ours if each.seat[0] == tonight]
        )

    def read(
        self, key: str, label: str, nights: Sequence[Night],
        bands: Mapping[Seat, Sequence[Held]],
    ) -> Reading:
        return read_beside(
            _measure(
                key, label, Unit.PERCENT,
                {
                    _pull(each.seat): Part(
                        time_under(bands.get(each.seat, ()), lasts=self.lasts), each.alive_ms
                    )
                    for each in self.ours
                },
            ),
            nights,
            _known(
                _percent(
                    time_under(bands.get(each.seat, ()), self.cut, self.lasts),
                    self.cut.lived(each.alive_ms),
                )
                for each in self.peers
            ),
        )


def _by_seat(bands: Iterable[Held]) -> dict[Seat, list[Held]]:
    found: dict[Seat, list[Held]] = {}
    for band in bands:
        found.setdefault(band.seat, []).append(band)
    return found


def _received(
    rows: PlayerRows, rules: ReceivedRules, names: SpecNames, nights: Sequence[Night],
    buffs: _Buffs,
) -> tuple[ReceivedRow, ...]:
    """The buffs other players gave: those that change the comparison first, on or not, then the
    others by how long they are on. The haste of the whole raid has a line of its own."""
    tonight = nights[-1].report_code
    counting = {given.ability_id: given.name for given in rules.gives}
    by_ability: dict[int, list[Held]] = {ability_id: [] for ability_id in counting}
    for band in rows.held:
        if (
            band.giver is not None and band.seat in rows.read
            and band.ability_id not in rules.raid_wide.ability_ids
        ):
            by_ability.setdefault(band.ability_id, []).append(band)
    found = []
    for ability_id, bands in by_ability.items():
        name = counting.get(ability_id) or rows.abilities.get(ability_id)
        if name is None:
            continue
        reading = buffs.read(
            _key("received", ability_id), f"Temps en vie sous {name}", nights, _by_seat(bands)
        )
        if ability_id not in counting and reading.weight < RECEIVED_FLOOR:
            continue
        mine = [band for band in bands if band.seat[0] == tonight]
        givers = Counter(
            names.label(*band.giver) for band in (mine or bands) if band.giver is not None
        )
        ranked = [label for label, _ in sorted(givers.items(), key=lambda g: (-g[1], g[0]))]
        found.append(
            (
                (ability_id not in counting, -reading.weight, name, ability_id),
                ReceivedRow(
                    ability_id=ability_id, name=name, givers=tuple(ranked[:GIVERS]),
                    more=max(len(ranked) - GIVERS, 0), is_peers_own=bool(ranked) and not mine,
                    counts=ability_id in counting, time=reading,
                ),
            )
        )
    return tuple(row for _, row in sorted(found, key=lambda each: each[0]))


def _dead(rows: PlayerRows, nights: Sequence[Night]) -> Reading:
    """The share of each pull, up to its loss, the raider spent dead."""
    cut = cut_at(
        [each.reach_ms for each in rows.ours if each.seat[0] == nights[-1].report_code]
    )
    return read_beside(
        _measure(
            _key("dead"), "Temps passé mort avant la perte", Unit.PERCENT,
            {
                _pull(each.seat): Part(each.reach_ms - each.alive_ms, each.reach_ms)
                for each in rows.ours
            },
        ),
        nights,
        _known(
            _percent(
                cut.lived(each.reach_ms) - cut.lived(each.alive_ms), cut.lived(each.reach_ms)
            )
            for each in rows.peers
        ),
    )


def _middle(levels: Sequence[int]) -> float | None:
    band = peer_band(levels)
    return None if band is None else band.median


def build_player_page(
    rows: PlayerRows,
    rules: ReceivedRules,
    names: SpecNames,
    phases: Mapping[int, str],
    mobs: Mapping[int, Mob],
) -> PlayerPage:
    named = {night.report_code: night for night in name_nights(rows.nights)}
    # A night the raider did not play, or played on another specialisation alone, has no column.
    with_pulls = {each.seat[0] for each in rows.ours}
    nights = [night for night in named.values() if night.report_code in with_pulls]
    tonight = nights[-1].report_code
    mine = [each for each in rows.ours if each.seat[0] == tonight]
    buffs = _Buffs(rows, rules, tonight)

    holds: dict[str, frozenset[int] | None] = {}
    for night in nights:
        seats = {each.seat for each in buffs.ours if each.seat[0] == night.report_code}
        holds[night.report_code] = raider_holds(rules, rows.held, seats) if seats else None
    now = holds[tonight]
    peers = peers_hold(rules, rows.held, [each.seat for each in buffs.peers])
    alike = frozenset(seat for seat, held in peers.items() if held == now)
    read = sum(each.seat in rows.read for each in mine)
    count = len(rows.peers)

    def received(held: frozenset[int] | None) -> tuple[str, ...] | None:
        if held is None:
            return None
        return tuple(given.name for given in rules.gives if given.ability_id in held)

    levels = [rows.item_levels[each.seat] for each in mine if each.seat in rows.item_levels]
    raid_wide = [band for band in rows.held if band.ability_id in rules.raid_wide.ability_ids]
    is_healer = rows.role == HEALER
    return PlayerPage(
        name=rows.choice.raider.name,
        label=names.label(rows.class_name, rows.spec),
        is_healer=is_healer,
        boss=rows.choice.boss_name,
        difficulty=rows.choice.difficulty,
        encounter_id=rows.choice.encounter_id,
        night=nights[-1],
        nights=tuple(nights),
        pulls=len(mine),
        pulls_read=read,
        absent=tuple(named[code] for code in rows.absent),
        other_specs=tuple(
            OtherSpecPulls(
                night=named[other.report_code], pulls=other.pulls,
                label="une spécialisation que le journal ne donne pas" if other.spec is None
                else names.label(rows.class_name, other.spec),
            )
            for other in rows.other_specs
        ),
        item_level=levels[-1] if levels else None,
        peers_item_level=_middle(
            [rows.item_levels[each.seat] for each in rows.peers if each.seat in rows.item_levels]
        ),
        dead=_dead(rows, nights),
        peers=PeerGroup(
            kills=rows.kills, count=count, read=len(buffs.peers), alike=len(alike),
            label=names.label(rows.class_name, rows.spec, count),
            alike_label=names.label(rows.class_name, rows.spec, len(alike)),
        ),
        footing=footing(rows.kills, count, read, len(alike)),
        given=tuple(given.name for given in rules.gives),
        situations=tuple(
            NightSituation(night=night, received=received(holds[night.report_code]))
            for night in nights
        ),
        raid_wide_name=rules.raid_wide.name,
        raid_wide=buffs.read(
            _key("raid_wide"), f"Temps en vie sous {rules.raid_wide.name}", nights,
            _by_seat(raid_wide),
        ),
        received=_received(rows, rules, names, nights, buffs),
        damage=None if is_healer else _damage_block(rows, nights, alike, phases),
        mobs=dict(mobs),
    )


def readings_of(page: PlayerPage) -> list[Reading]:
    """Every figure of the page, in its order."""
    damage = page.damage or DamageBlock(phases=(), targets=())
    return [
        page.dead,
        page.raid_wide,
        *(row.time for row in page.received),
        *(row.rate for row in damage.phases),
        *(
            reading for table in damage.targets for row in table.rows
            for reading in (row.share, row.rate)
        ),
    ]


def as_json(page: PlayerPage) -> str:
    """The page's measures, each figure as the page writes it: the raider's on each night, in
    the order of `nights`, the page's own last, and the peers' band."""
    drawn = {"left", "width", "middle"}
    return json.dumps(
        {
            "player": page.name,
            "report": page.night.report_code,
            "encounter_id": page.encounter_id,
            "boss": page.boss,
            "difficulty": page.difficulty,
            "nights": [
                {
                    "report": each.night.report_code, "label": each.night.label,
                    "received": each.received,
                }
                for each in page.situations
            ],
            "peers": page.peers.model_dump(mode="json"),
            "footing": page.footing.value,
            "measures": [
                {
                    "key": reading.key, "label": reading.label, "badge": reading.badge.value,
                    "nights": [mark.text for mark in reading.marks],
                    "peers": None if reading.band is None
                    else reading.band.model_dump(mode="json", exclude=drawn),
                }
                for reading in readings_of(page)
            ],
        },
        ensure_ascii=False,
        indent=2,
    )
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `20 passed`. Then `check.sh`.

- [ ] **Step 5: Commit**

Write `<scratchpad>/message.txt`:

```text
Build a raider's page: what they received, and their damage

Each figure is the raider's on their nights beside the median and the
middle half of their peers. Damage a second is read beside those who
received the same alone, shares by target beside them all, and the model
says why where there is nobody to read it beside.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/player_model.py tests/lab/player_page.py tests/lab/test_player_model.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 6: The page

The page starts from the common base and the lab's theme, as the night's and the boss's do, and draws
with the kit. Two macros join the kit: `beside`, the one drawing of a reading (design §3.5), and
`beside_tip`, its tooltip with the whole range, the number of peers and each night.

**Files:**
- Create: `src/wowperf/lab/pages/player.html.j2`
- Modify: `src/wowperf/lab/pages/kit.html.j2` (after line 47), `src/wowperf/lab/pages/theme.css` (after line 91), `src/wowperf/lab/pages/render.py` (after line 19, after line 78)
- Test: `tests/lab/test_player_page.py`, `tests/lab/test_kit.py` (line 471)

**Interfaces:**
- Consumes: `PlayerPage` of Task 5; `environment()` of `render.py`; `assert_self_contained` of `tests/lab/page_rules.py`
- Produces: `render_player_page(page: PlayerPage) -> str`; the kit's macros `beside(reading)` and `beside_tip(reading, group)`

**What each test catches:**

| Tests | The wrong implementation they would catch |
| --- | --- |
| Beside whom, nine cases | A footing with no sentence, the wrong reason, a plural for one peer |
| What was received | A night read in part passed off as whole, a night never read said to have been played without, nights played alike told apart for nothing |
| The healer's page, a raider in no phase long enough | An empty block without a word |
| The drawings' tooltips | A drawing whose tooltip is missing, or without its range, its count or its nights |
| The names the log gives | One that breaks the page |
| Every one of them | A page that breaks a rule of `page_rules.py`: a remote address, a script that does more than it may |

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_player_page.py`:

````python
# ABOUTME: One raider's page as drawn: the rules of every lab page, and what each state says.
# ABOUTME: Read as text, tags aside, so that a sentence is held as the raider reads it.

import re

import pytest

from tests.lab.page_rules import assert_self_contained
from tests.lab.player_page import (
    BEFORE,
    PRIEST,
    TONIGHT,
    buff,
    facts,
    hit,
    lived,
    ours,
    page_of,
    peer,
)
from wowperf.lab.nights import NightFacts
from wowperf.lab.pages.render import render_player_page
from wowperf.lab.player_rows import OtherSpec, PlayerRows


def drawn(rows: PlayerRows) -> str:
    html = render_player_page(page_of(rows))
    assert_self_contained(html)
    return html


def read(html: str) -> str:
    body = re.sub(r"<(style|script)>.*?</\1>", " ", html, flags=re.S)
    text = " ".join(re.sub(r"<[^>]+>", " ", body).split()).replace("&#39;", "'")
    return re.sub(r" ([.,])", r"\1", text)


def beside(peers: int, given: int = 0, **changes: object) -> PlayerRows:
    """A pull of the raider without a Power Infusion, beside so many peers, `given` of whom had
    one."""
    return facts(
        [lived(ours(1))], [lived(peer(n)) for n in range(peers)],
        [hit(ours(1), 5_000_000), *(hit(peer(n), 4_000_000) for n in range(peers))],
        [buff(peer(n), 0, 15_000) for n in range(given)], **{"kills": 50, **changes},
    )


@pytest.mark.parametrize(
    ("rows", "said"),
    [
        (
            beside(5, given=1),
            "Comparé à 4 Mages Givre d'autres guildes, sans Infusion de puissance.",
        ),
        (
            beside(4, given=2),
            "seulement 2 des 4 pairs dont les améliorations sont lues ont joué comme toi, sans "
            "Infusion de puissance, et il en faut 3.",
        ),
        (
            beside(4, given=3),
            "seulement 1 des 4 pairs dont les améliorations sont lues a joué comme toi",
        ),
        (
            beside(3, given=3),
            "aucun des 3 pairs dont les améliorations sont lues a joué comme toi",
        ),
        (
            beside(4, read=frozenset(peer(n) for n in range(4))),
            "les améliorations de tes pulls n'ont pas été lues, donc la page ne sait pas quels "
            "pairs ont joué comme toi.",
        ),
        (
            beside(2),
            "Pas de comparaison : 2 joueurs de ta spécialisation dans les 50 kills les plus "
            "proches, et il en faut 3.",
        ),
        (beside(1), "Pas de comparaison : un seul joueur de ta spécialisation dans les 50 kills"),
        (beside(0), "Pas de comparaison : aucun joueur de ta spécialisation dans les 50 kills"),
        (
            beside(0, kills=0),
            "le labo n'a pas assez de kills d'autres guildes à mettre à côté de cette soirée.",
        ),
    ],
    ids=["even", "uneven", "uneven, one", "uneven, none", "unread", "few", "few, one",
         "few, none", "no kill"],
)
def test_the_page_says_beside_whom_the_damage_is_read_or_why_beside_no_one(
    rows: PlayerRows, said: str
) -> None:
    assert said in read(drawn(rows))


def test_the_page_says_what_the_raider_received_and_from_whom() -> None:
    rows = facts(
        [lived(ours(1)), lived(ours(1, BEFORE))], [lived(peer(n)) for n in range(4)],
        held=[buff(ours(1), 0, 15_000), buff(peer(1), 0, 15_000)],
    )

    text = read(drawn(rows))

    assert (
        "Cette soirée, tu as joué avec Infusion de puissance. C'est aussi le cas de 1 des 4 pairs"
        in text
    )
    assert "Le 01/01, tu jouais sans Infusion de puissance" in text
    assert "Infusion de puissance Prêtre Sacré 15,0 % 0,0 %" in text


def test_nights_played_alike_are_not_told_apart() -> None:
    rows = facts([lived(ours(1)), lived(ours(1, BEFORE))])

    assert "tu jouais" not in read(drawn(rows))


def test_an_unread_night_claims_nothing_of_what_was_received() -> None:
    text = read(drawn(beside(4, read=frozenset())))

    assert "la page ne sait pas ce que tu as reçu." in text
    assert "tu as joué" not in text and "Donné par" not in text


def test_a_night_read_in_part_says_on_how_many_pulls() -> None:
    rows = facts([lived(ours(1)), lived(ours(2))], read=frozenset({ours(1)}))

    assert "Lu sur 1 de tes 2 pulls." in read(drawn(rows))


@pytest.mark.parametrize(
    ("rows", "said"),
    [
        (beside(4), "Ta soirée à côté de 4 Mages Givre d'autres guildes"),
        (beside(2), "Emberkin Ta soirée. "),
        (facts([lived(ours(1)), lived(ours(1, BEFORE))]), "Ta soirée, et celle d'avant."),
    ],
    ids=["peers", "too few of them, one night", "two nights"],
)
def test_the_page_opens_on_what_it_sets_side_by_side(rows: PlayerRows, said: str) -> None:
    assert said in read(drawn(rows))


def test_a_healer_s_page_says_why_it_has_no_damage() -> None:
    html = drawn(beside(4, role="healer"))

    assert "Les dégâts d'un soigneur ne sont pas lus ici" in read(html)
    assert "Dégâts par seconde" not in html


def test_a_raider_alive_in_no_phase_long_enough_is_told_so() -> None:
    rows = facts([lived(ours(1), p1=9_000)])

    assert "Aucune phase où tu aies été en vie au moins 10 secondes" in read(drawn(rows))


def test_every_drawing_has_its_tooltip_with_the_range_and_the_nights() -> None:
    html = drawn(beside(5, given=1))

    asked = set(re.findall(r'data-tip="([^"]+)"', html))
    written = set(re.findall(r'class="tipc" id="([^"]+)"', html))
    assert asked and asked <= written
    [tip] = re.findall(r'id="tip-player\.damage\.1"[^>]*>(.*?)</div>', html, re.S)
    assert "02/01 : 50,0 k" in tip
    assert "Mages Givre dans ta situation : médiane 40,0 k" in tip
    assert "sur 4" in tip


def test_a_night_left_out_is_said_with_why() -> None:
    nights = tuple(
        NightFacts(report_code=code, report_start_ms=86_400_000 * at)
        for at, code in enumerate(("gone", BEFORE, TONIGHT))
    )
    rows = facts(
        [lived(ours(1))], nights=nights, absent=("gone",),
        other_specs=(OtherSpec(BEFORE, "Fire", 4),),
    )

    text = read(drawn(rows))

    assert "Soirée sans toi. 01/01." in text
    assert "Le 02/01, 4 pulls en Mage Feu, laissés de côté." in text


def test_what_a_monster_or_an_ability_is_named_cannot_break_the_page() -> None:
    rows = facts(
        [lived(ours(1))], held=[buff(ours(1), 0, 50_000, 6673, PRIEST)],
        abilities={6673: "<b>Shout</b>"},
    )

    assert "<b>Shout</b>" not in drawn(rows)
````

Modify `tests/lab/test_kit.py`:

````diff
--- a/tests/lab/test_kit.py
+++ b/tests/lab/test_kit.py
@@ -468,7 +468,7 @@ def test_a_rule_is_in_the_base_or_in_the_theme_and_never_in_both() -> None:
     assert selectors(BASE_DIR / "base.css") & selectors(PAGES_DIR / "theme.css") == {":root"}
 
 
-@pytest.mark.parametrize("page", ["night.html.j2", "boss.html.j2"])
+@pytest.mark.parametrize("page", ["night.html.j2", "boss.html.j2", "player.html.j2"])
 def test_a_page_s_style_starts_with_the_base_then_the_theme(page: str) -> None:
     """A later sheet may restate a rule of the base, and the later one must be the one kept."""
     source = (PAGES_DIR / page).read_text(encoding="utf-8")
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_player_page.py tests/lab/test_kit.py -q -p no:cacheprovider
```

Expected: `1 error`, on `ImportError: cannot import name 'render_player_page' from 'wowperf.lab.pages.render'`, which stops the run before the kit's tests.

- [ ] **Step 3: Write the page**

Create `src/wowperf/lab/pages/player.html.j2`:

````text
{% import "kit.html.j2" as kit %}
{%- macro s(count) %}{% if count > 1 %}s{% endif %}{% endmacro %}
{%- macro givers(row) %}{% if row.is_peers_own %}chez les pairs : {% endif %}{{ row.givers|join(", ") or "—" }}{% if row.more %} et {{ row.more }} autre{{ s(row.more) }}{% endif %}{% endmacro %}
{%- macro situation(received) %}{% for name in page.given %}{% if not loop.first %}, {% endif %}{{ "avec" if name in received else "sans" }} {{ name }}{% endfor %}{% endmacro %}
{%- macro phase(name) %}{% if name.is_whole %}Tout le combat{% elif name.phase_id is none %}Hors phase{% else %}{{ name.name or "phase inconnue" }}{% endif %}{% endmacro %}
{%- macro cells(reading) %}<td class="num">{{ reading.marks[-1].text or "—" }}</td><td class="num">{% if reading.band %}{{ reading.band.median }}{% else %}—{% endif %}</td><td class="bc">{{ kit.beside(reading) }}</td>{% endmacro %}
{%- set tonight = page.situations[-1] %}
{%- set all_peers = page.peers.label ~ " des kills proches" %}
{%- set even_peers = page.peers.alike_label ~ " dans ta situation" %}
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ page.name }} · {{ page.boss }} · {{ page.night.label }}</title>
<style>
{% include "base/base.css" %}
{% include "theme.css" %}
{% for mechanic in mechanics %}
{% include mechanic.name ~ "/style.css" %}
{% endfor %}
</style>
</head>
<body>
<header class="band" id="haut">
<div class="wrap top">
<div>
<p class="sub">{{ page.label }} · {{ page.boss }} · {{ kit.difficulty(page.difficulty) }} · <a href="{{ page.night.link }}">{{ page.night.label }}</a></p>
<h1>{{ page.name }}</h1>
<p class="lede">{% if page.peers.count >= page.min_peers %}Ta soirée à côté de {{ page.peers.count }} {{ page.peers.label }} d'autres guildes, pris dans les {{ page.peers.kills }} kills les plus proches de notre niveau d'objet. La page décrit, elle ne juge pas.{% elif page.nights|length > 1 %}Ta soirée, et {{ "celle" if page.nights|length == 2 else "les deux" }} d'avant.{% else %}Ta soirée.{% endif %}</p>
<p class="legend">{% for night in page.nights|reverse %}{{ kit.night_label(night) }}{% endfor %}{% if page.peers.count >= page.min_peers %}<span><i class="sw bh-k"></i>la moitié du milieu des pairs, et leur médiane</span>{% endif %}</p>
</div>
<div class="figs">
{{ kit.figure(page.pulls, "pull" ~ s(page.pulls) ~ " cette soirée", "measured") }}
{{ kit.figure(page.item_level or "—", "ton niveau d'objet", "measured", "pairs : médiane " ~ page.peers_item_level|round|int if page.peers_item_level is not none else "") }}
{{ kit.figure(page.dead.marks[-1].text or "—", kit.ask("du temps passé mort", "tip-" ~ page.dead.key), "derived", "pairs : médiane " ~ page.dead.band.median if page.dead.band else "") }}
</div>
</div>
</header>
<section class="band alt" id="situation">
<div class="wrap">
<h2>Ce que tu as reçu</h2>
{% if tonight.received is none %}
<p>Les améliorations de tes pulls de cette soirée n'ont pas été lues : la page ne sait pas ce que tu as reçu.</p>
{% else %}
<p>Cette soirée, tu as joué <b>{{ situation(tonight.received) }}</b>.{% if page.pulls_read < page.pulls %} Lu sur {{ page.pulls_read }} de tes {{ page.pulls }} pulls.{% endif %}{% if page.peers.read %} C'est aussi le cas {% if page.peers.alike %}de {{ page.peers.alike }}{% else %}d'aucun{% endif %} des {{ page.peers.read }} pairs dont les améliorations sont lues.{% endif %}</p>
{% endif %}
{% for each in page.situations[:-1] if each.received is not none and tonight.received is not none and each.received != tonight.received %}
<p class="note">Le {{ each.night.label }}, tu jouais {{ situation(each.received) }} : les dégâts de cette soirée-là ne se lisent pas à côté des mêmes pairs.</p>
{% endfor %}
{% if tonight.received is not none %}
<div class="card scroll">
<table>
<thead><tr><th>Reçu</th><th>Donné par</th><th class="num">Toi {{ kit.badge("derived") }}</th><th class="num">Pairs, médiane {{ kit.badge("derived") }}</th><th>Part de ton temps en vie</th></tr></thead>
<tbody>
<tr><td>{{ page.raid_wide_name }}</td><td>tout le raid à la fois</td>{{ cells(page.raid_wide) }}</tr>
{% for row in page.received if row.counts %}
<tr><td><b>{{ row.name }}</b></td><td>{{ givers(row) }}</td>{{ cells(row.time) }}</tr>
{% endfor %}
</tbody>
</table>
</div>
{% set rest = page.received|rejectattr("counts")|list %}
{% if rest %}
<details><summary>Le reste de ce que les autres t'ont donné, {{ rest|length }} amélioration{{ s(rest|length) }}</summary>
<p class="note">Ne change pas la comparaison. Une ligne quand l'amélioration est là au moins {{ page.received_floor }} % du temps, chez toi ou en médiane chez les pairs. Une amélioration posée avant le pull et jamais touchée pendant n'est pas dans le journal : un « 0 % » peut vouloir dire qu'elle a tenu tout le pull.</p>
<div class="card scroll">
<table>
<thead><tr><th>Reçu</th><th>Donné par</th><th class="num">Toi {{ kit.badge("derived") }}</th><th class="num">Pairs, médiane {{ kit.badge("derived") }}</th><th>Part de ton temps en vie</th></tr></thead>
<tbody>
{% for row in rest %}
<tr><td>{{ row.name }}</td><td>{{ givers(row) }}</td>{{ cells(row.time) }}</tr>
{% endfor %}
</tbody>
</table>
</div>
</details>
{% endif %}
{% endif %}
</div>
</section>
<section class="band" id="degats">
<div class="wrap">
<h2>Tes dégâts</h2>
{% if page.damage is none %}
<p>Les dégâts d'un soigneur ne sont pas lus ici : ils dépendent d'abord de ce que le raid lui laisse le temps de faire.</p>
{% else %}
{% if page.footing == "even" %}
<p>Comparé à <b>{{ page.peers.alike }} {{ page.peers.alike_label }}</b> d'autres guildes, {{ situation(tonight.received) }}.</p>
{% elif page.footing == "uneven" %}
<p>Pas de comparaison de tes dégâts par seconde : {% if page.peers.alike %}seulement {{ page.peers.alike }}{% else %}aucun{% endif %} des {{ page.peers.read }} pairs dont les améliorations sont lues {{ "ont" if page.peers.alike > 1 else "a" }} joué comme toi, {{ situation(tonight.received) }}, et il en faut {{ page.min_peers }}. Les parts par cible restent lues à côté de tous les pairs.</p>
{% elif page.footing == "unread" %}
<p>Pas de comparaison de tes dégâts par seconde : les améliorations de tes pulls n'ont pas été lues, donc la page ne sait pas quels pairs ont joué comme toi. Les parts par cible restent lues à côté de tous les pairs.</p>
{% elif page.footing == "few" %}
<p>Pas de comparaison : {{ "un seul joueur" if page.peers.count == 1 else page.peers.count ~ " joueurs" if page.peers.count else "aucun joueur" }} de ta spécialisation dans les {{ page.peers.kills }} kills les plus proches, et il en faut {{ page.min_peers }}. Tes soirées restent côte à côte.</p>
{% else %}
<p>Pas de comparaison : le labo n'a pas assez de kills d'autres guildes à mettre à côté de cette soirée. Tes soirées restent côte à côte.</p>
{% endif %}
{% if page.damage.phases %}
<div class="card scroll" id="phases">
<h3>Par seconde en vie, phase par phase</h3>
<table>
<thead><tr><th>Phase</th><th class="num">Ton temps en vie {{ kit.badge("derived") }}</th><th class="num">Toi {{ kit.badge("derived") }}</th><th class="num">Pairs, médiane {{ kit.badge("derived") }}</th><th>Dégâts par seconde</th></tr></thead>
<tbody>
{% for row in page.damage.phases %}
<tr><td>{{ phase(row.phase) }}</td><td class="num">{{ row.lived }}<br><small class="note">sur {{ row.pulls }} pull{{ s(row.pulls) }}</small></td>{{ cells(row.rate) }}</tr>
{% endfor %}
</tbody>
</table>
</div>
{% for table in page.damage.targets %}
<div class="card scroll" id="cibles-{{ loop.index }}">
<h3>Sur qui, {{ phase(table.phase) }}</h3>
<table>
<thead><tr><th rowspan="2">Cible</th><th colspan="3">Part de tes dégâts {{ kit.badge("derived") }}</th><th colspan="3">Dégâts par seconde en vie {{ kit.badge("derived") }}</th></tr>
<tr><th class="num">Toi</th><th class="num">Pairs</th><th></th><th class="num">Toi</th><th class="num">Pairs</th><th></th></tr></thead>
<tbody>
{% for row in table.rows %}
<tr><td>{% if row.target.game_id is none %}le reste{% else %}{{ kit.mob(row.target, page.mobs) }}{% endif %}</td>{{ cells(row.share) }}{{ cells(row.rate) }}</tr>
{% endfor %}
</tbody>
</table>
</div>
{% endfor %}
{% else %}
<p class="note">Aucune phase où tu aies été en vie au moins {{ page.phase_floor }} secondes : rien à lire.</p>
{% endif %}
{% endif %}
</div>
</section>
<section class="band alt" id="methode">
<div class="wrap">
<h2>Comment c'est lu</h2>
<ul class="meth">
<li><b>Les pairs.</b> Les joueurs de ta spécialisation dans les kills que la page de la soirée lit déjà : même boss, même difficulté, même taille de raid, même patch, au plus près de notre niveau d'objet. Aucun n'est nommé. Sous {{ page.min_peers }}, il n'y a pas de bande.</li>
<li><b>Les mêmes moments.</b> Nos pulls finissent plus tôt qu'un kill. Ce que fait un pair à un moment du combat compte pour la part de tes pulls de cette soirée où tu étais encore en vie à ce moment-là, phase par phase. Tu es lu jusqu'à ta première mort ou à la perte du pull, un pair jusqu'à sa première mort. Une phase compte dans un pull à partir de {{ page.phase_floor }} secondes en vie.</li>
<li><b>La même situation.</b> {{ page.given|join(", ") }} : tu la reçois si tu l'as eue dans au moins la moitié de tes pulls de la soirée, un pair s'il l'a eue une fois dans son kill. Celle qu'un prêtre se donne à lui-même ne compte pas comme reçue. Tes dégâts par seconde ne sont mis à côté que des pairs dans le même cas.</li>
<li><b>Les dégâts.</b> Ceux de tes familiers sont les tiens. Ce qu'un Évocateur Augmentation ajoute aux tiens est à lui, chez toi comme chez les pairs. Une cible a sa ligne à partir de {{ page.share_floor }} % des dégâts, chez toi ou en médiane chez les pairs ; les autres sont dans « le reste ».</li>
<li><b>La bande.</b> Chaque pair donne un chiffre. Le trait est leur médiane, la bande leur moitié du milieu ; l'étendue et leur nombre sont dans l'infobulle. Chaque dessin part de zéro et a sa propre échelle.</li>
<li><b>Ce qui n'est pas lu.</b> Les talents, l'équipement et la nourriture. Un écart peut venir de là.</li>
{% if page.absent %}
<li><b>Soirée sans toi.</b> {% for night in page.absent %}{{ night.label }}{% if not loop.last %}, {% endif %}{% endfor %}.</li>
{% endif %}
{% for other in page.other_specs %}
<li><b>Autre spécialisation.</b> Le {{ other.night.label }}, {{ other.pulls }} pull{{ s(other.pulls) }} en {{ other.label }}, laissé{{ s(other.pulls) }} de côté.</li>
{% endfor %}
</ul>
</div>
</section>
<div class="tips">
{{ kit.beside_tip(page.dead, all_peers) }}
{% if tonight.received is not none %}
{{ kit.beside_tip(page.raid_wide, all_peers) }}
{% for row in page.received %}
{{ kit.beside_tip(row.time, all_peers) }}
{% endfor %}
{% endif %}
{% if page.damage is not none %}
{% for row in page.damage.phases %}
{{ kit.beside_tip(row.rate, even_peers) }}
{% endfor %}
{% for table in page.damage.targets %}
{% for row in table.rows %}
{{ kit.beside_tip(row.share, all_peers) }}
{{ kit.beside_tip(row.rate, even_peers) }}
{% endfor %}
{% endfor %}
{% endif %}
{{ kit.mob_tips(page.mobs, "nos pulls de la soirée") }}
</div>
<script>
{% include "base/tips.js" %}
</script>
</body>
</html>
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -45,3 +45,5 @@
 {% macro spread_text(spread) %}{% if spread.low == spread.high %}{{ spread.median }}{% else %}médiane {{ spread.median }}, de {{ spread.low }} à {{ spread.high }}{% endif %}{% endmacro %}
 {% macro lane_chart(lanes) %}<div class="lanes">{% for lane in lanes %}<div class="wl lane"><span>{{ lane.pull.night.label }} · pull {{ lane.pull.rank }}</span><span class="ln" style="height:{{ lane.height }}px">{% if lane.loss_left is not none %}<span class="lx" style="left:{{ lane.loss_left }}%"></span>{% endif %}{% for bar in lane.bars %}<span class="ab nt-{{ lane.pull.night.tone }}" style="left:{{ bar.left }}%;width:{{ bar.width }}%;top:{{ bar.top }}px" data-tip="{{ bar.tip_id }}"></span>{% endfor %}</span><span class="r">{{ outcome_label(lane.pull.outcome) }} à {{ lane.pull.clock }}</span></div>{% endfor %}</div>{% endmacro %}
 {% macro multiples(panels, rules) %}<div class="sm">{% for panel in panels %}<figure class="smp"><figcaption>{{ night_label(panel.night) }}</figcaption><div class="smb">{% for rule in rules %}<span class="hr" style="bottom:{{ rule.left }}%"></span>{% endfor %}{% for point in panel.points %}<span class="mp o-{{ point.pull.outcome }} nt-{{ panel.night.tone }}" style="left:{{ point.left }}%;bottom:{{ point.bottom }}%" tabindex="0" role="img" aria-label="{{ pull_label(point.pull) }}" data-tip="{{ point.pull.tip_id }}"></span>{% endfor %}</div></figure>{% endfor %}</div>{% endmacro %}
+{% macro beside(reading) %}<span class="bs" tabindex="0" role="img" aria-label="{{ reading.label }}" data-tip="tip-{{ reading.key }}">{% if reading.band %}<span class="bh" style="left:{{ reading.band.left }}%;width:{{ reading.band.width }}%"></span><span class="bm" style="left:{{ reading.band.middle }}%"></span>{% endif %}{% for mark in reading.marks if mark.left is not none %}<span class="nd nt-{{ mark.night.tone }}" style="left:{{ mark.left }}%"></span>{% endfor %}</span>{% endmacro %}
+{% macro beside_tip(reading, group) %}{% call tip("tip-" ~ reading.key) %}<b>{{ reading.label }}</b> · {{ badge_word(reading.badge) }}{% for mark in reading.marks|reverse %}<br>{{ mark.night.label }} : {{ mark.text or "—" }}{% endfor %}{% if reading.band %}<br>{{ group }} : médiane {{ reading.band.median }}, la moitié du milieu de {{ reading.band.low_half }} à {{ reading.band.high_half }}<br>Tous : de {{ reading.band.low }} à {{ reading.band.high }}, sur {{ reading.band.count }}{% endif %}{% endcall %}{% endmacro %}
````

Modify `src/wowperf/lab/pages/theme.css`:

````diff
--- a/src/wowperf/lab/pages/theme.css
+++ b/src/wowperf/lab/pages/theme.css
@@ -89,6 +89,13 @@ details>summary{cursor:pointer;margin:12px 0 8px;font-weight:600}
 .ab{position:absolute;height:4px;min-width:2px;background:var(--c)}
 .ab::after{content:"";position:absolute;inset:-1px 0}
 .lx{position:absolute;top:0;bottom:0;width:0;border-left:2px solid var(--ink)}
+.bs{position:relative;display:block;height:22px;min-width:160px;margin:0 5px;border-bottom:1px solid var(--line)}
+.bh{position:absolute;top:4px;height:14px;min-width:2px;border-radius:3px;background:var(--kr2)}
+.bm{position:absolute;top:1px;height:20px;width:0;margin-left:-1px;border-left:2px solid var(--kr)}
+.bs .nd{top:6px}
+.bh-k{background:var(--kr2)}
+td.bc{min-width:180px}
+.bs:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
 @media(max-width:900px){.top{grid-template-columns:minmax(0,1fr)}}
 @media(max-width:600px){.axis,.row{grid-template-columns:34px minmax(0,1fr) 84px;gap:6px}.row .r b{display:none}.kr{grid-template-columns:minmax(0,1fr) 32px}.kr>:first-child{grid-column:1/-1}.stack thead{display:none}.stack tr{display:grid;padding-block:8px;border-top:1px solid var(--line)}.stack td{display:block;border:0;padding:2px 0;text-align:right}.stack td::before{content:attr(data-l);color:var(--ink2);float:left;margin-right:12px;text-align:left}}
 @media(max-width:600px){.wl{grid-template-columns:64px minmax(0,1fr)}.wl>.r:empty{display:none}.wl>.r:not(:empty){grid-column:2;white-space:normal}.wl.lane .ln{border-bottom:0}.wl.lane{border-bottom:1px solid var(--line);padding-bottom:2px}.ly,.lc{height:160px}.rls{height:auto!important}.rl{position:relative;display:block;width:max-content;top:auto!important}.ticks span:first-child{transform:none}.ticks span:nth-child(even){display:none}}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -17,6 +17,7 @@ from wowperf.lab.last_pull import LastPull
 from wowperf.lab.night_model import NightPage
 from wowperf.lab.opening_model import Opening
 from wowperf.lab.peaks_model import NO_PEAKS, PEAK_RULES, PeaksView
+from wowperf.lab.player_model import PlayerPage
 from wowperf.lab.reductions import REDUCTION_RULES
 
 PAGES_DIR = Path(__file__).parent
@@ -76,3 +77,8 @@ def render_night_page(
 def render_boss_page(page: BossPage) -> str:
     """One self-contained page, by the same rules as the night page."""
     return environment().get_template("boss.html.j2").render(page=page)
+
+
+def render_player_page(page: PlayerPage) -> str:
+    """One self-contained page, by the same rules as the night page."""
+    return environment().get_template("player.html.j2").render(page=page)
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `143 passed`. Then `check.sh`.

- [ ] **Step 5: Commit**

Write `<scratchpad>/message.txt`:

```text
Draw a raider's page

It is written for the raider and says "tu". One drawing serves every
row: the peers' middle half and median, and a mark for each of the
raider's nights, with the whole range in the tooltip. Where there is
nobody to be read beside, the page says why.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/pages/player.html.j2 src/wowperf/lab/pages/kit.html.j2 src/wowperf/lab/pages/theme.css src/wowperf/lab/pages/render.py tests/lab/test_player_page.py tests/lab/test_kit.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 7: The command

`wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` writes
`players/<name>-<encounter>.html` and `.measures.json` under `--out`. Where two of our raiders share a
name the server joins the file's, or the second page would write over the first.

**Files:**
- Create: `src/wowperf/lab/player.py`
- Modify: `src/wowperf/lab/night.py` (line 138, line 228), `src/wowperf/cli.py` (after line 139, after line 3288)
- Test: `tests/lab/test_lab_cli.py` (after line 25, line 60, after line 72, after line 801, line 887, line 893)

**Interfaces:**
- Consumes: everything above; `put_page` and `OURS` of `night.py`; `mob_tips`, `read_mobs` of `spell_facts.py`; `load_boss_rules` of `boss_rules.py`
- Produces: `PLAYERS = "players"`, `PlayerPageFile(choice, path, measures)`, `player_page(con, choice, received, names=NO_SPEC_NAMES, rules=NO_BOSS_RULES) -> PlayerPage`, `write_player_page(database: Path, asked: str, boss: int | None, report_code: str | None, out: Path) -> PlayerPageFile`; `night.read_phases`, which was `_read_phases`; the command `lab player`

**What each test catches:**

| Test | The wrong implementation it would catch |
| --- | --- |
| `test_player_writes_one_raider_s_page_without_touching_the_network` | A page or a measures file under another name, a request sent, a page that breaks the lab's rules |
| `test_player_draws_the_night_and_the_boss_it_is_given` | `--night` or `--boss` ignored, a boss never played answered with another |
| `test_player_refuses_a_name_two_servers_share_and_takes_the_one_named` | A guess between two raiders, or one's page written over the other's |
| `test_player_without_a_database_says_how_to_make_one`, `test_player_refuses_a_database_of_an_older_schema` | An empty database made by the reading, a traceback |
| `test_a_raider_s_page_names_no_other_raider_of_ours_and_no_one_of_another_guild` | Either naming rule of the design's §8 broken, on the page or in the measures file |
| `test_the_pages_refuse_a_boss_file_they_cannot_apply_and_name_the_file` | A boss's file at fault read past |

- [ ] **Step 1: Write the failing tests**

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -23,6 +23,7 @@ from tests.test_cli import plain
 from wowperf.adapters.wcl.client import RateLimitExceeded
 from wowperf.adapters.wcl.queries import KILL_BOARD_QUERY
 from wowperf.cli import app
+from wowperf.domain.slug import player_slug
 from wowperf.lab.provision import provision_report
 from wowperf.lab.raw_store import RawEntry, RawStore
 from wowperf.lab.store import connect, load_into
@@ -57,7 +58,7 @@ def fights_in(database: Path) -> list[tuple[object, ...]]:
         con.close()
 
 
-def test_the_lab_offers_provision_follow_load_night_boss_and_purge() -> None:
+def test_the_lab_offers_provision_follow_load_night_boss_player_and_purge() -> None:
     """Each command is looked for as a row of its own: provision's help says "then
     load it", so a bare "load" anywhere in the listing would be found without a
     load command at all."""
@@ -70,6 +71,7 @@ def test_the_lab_offers_provision_follow_load_night_boss_and_purge() -> None:
     assert re.search(r"^\W*load\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*night\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*boss\s{2,}", offered, re.MULTILINE), offered
+    assert re.search(r"^\W*player\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*purge\s{2,}", offered, re.MULTILINE), offered
 
 
@@ -799,6 +801,137 @@ def test_references_names_each_kill_refused_and_fails_with_none_in_hand(
         assert f"{code} fight 22 refused: Report {code} was not found" in refusals
 
 
+def test_player_writes_one_raider_s_page_without_touching_the_network(
+    lab_api: LabApi, tmp_path: Path
+) -> None:
+    two_nights_lab(tmp_path)
+    lab_api.calls.clear()
+    out = tmp_path / "pages"
+
+    result = runner.invoke(
+        app, ["lab", "player", "emberkin", "--data-dir", str(tmp_path), "--out", str(out)]
+    )
+
+    assert result.exit_code == 0, result.stderr
+    said = plain(result.stdout).replace("\n", "")
+    assert f"page written to {out / 'players' / 'emberkin-3492.html'}" in said
+    assert f"measures written to {out / 'players' / 'emberkin-3492.measures.json'}" in said
+    html = (out / "players" / "emberkin-3492.html").read_text(encoding="utf-8")
+    assert_self_contained(html)
+    assert "<h1>Emberkin</h1>" in html
+    assert "pas assez de kills d'autres guildes" in html
+    written = json.loads(
+        (out / "players" / "emberkin-3492.measures.json").read_text(encoding="utf-8")
+    )
+    # One date, two reports: the latest by code is the page's own night.
+    assert [night["report"] for night in written["nights"]] == [CODE, SECOND]
+    assert lab_api.calls == []
+
+
+def test_player_draws_the_night_and_the_boss_it_is_given(tmp_path: Path) -> None:
+    two_nights_lab(tmp_path)
+    command = ["lab", "player", "Emberkin", "--data-dir", str(tmp_path), "--out", str(tmp_path)]
+
+    drawn = runner.invoke(app, [*command, "--night", CODE, "--boss", "3492"])
+    refused = runner.invoke(app, [*command, "--boss", "1"])
+
+    assert drawn.exit_code == 0, drawn.stderr
+    assert f"report {CODE}" in plain(drawn.stdout)
+    assert refused.exit_code == 1
+    assert "Emberkin-" in refused.stderr and "3492 Ula'tek (1 pull)" in refused.stderr
+
+
+def test_player_refuses_a_name_two_servers_share_and_takes_the_one_named(tmp_path: Path) -> None:
+    two_nights_lab(tmp_path)
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        [(server,)] = con.execute(
+            "SELECT DISTINCT server FROM players WHERE name = 'Emberkin'"
+        ).fetchall()
+        con.execute("UPDATE players SET name = 'Emberkin', server = 'Archimonde' "
+                    "WHERE name = 'Stonewake'")
+    finally:
+        con.close()
+    command = ["lab", "player", "--data-dir", str(tmp_path), "--out", str(tmp_path / "out")]
+
+    refused = runner.invoke(app, [*command, "Emberkin"])
+    drawn = runner.invoke(app, [*command, f"Emberkin-{server}"])
+
+    assert refused.exit_code == 1
+    assert "Emberkin-Archimonde" in refused.stderr and f"Emberkin-{server}" in refused.stderr
+    assert drawn.exit_code == 0, drawn.stderr
+    # Two pages of one name would write over each other: the server joins the file's name.
+    written = [path.name for path in (tmp_path / "out" / "players").glob("*.html")]
+    assert written == [f"emberkin-{player_slug(server)}-3492.html"]
+
+
+def test_player_without_a_database_says_how_to_make_one(tmp_path: Path) -> None:
+    result = runner.invoke(
+        app, ["lab", "player", "Emberkin", "--data-dir", str(tmp_path), "--out", str(tmp_path)]
+    )
+
+    assert result.exit_code == 1
+    assert "wowperf lab provision" in plain(result.stderr)
+    assert not (tmp_path / "lab.duckdb").exists()
+
+
+def test_player_refuses_a_database_of_an_older_schema(tmp_path: Path) -> None:
+    two_nights_lab(tmp_path)
+    con = connect(tmp_path / "lab.duckdb")
+    con.execute("DROP TABLE lab_schema")
+    con.close()
+
+    result = runner.invoke(
+        app, ["lab", "player", "Emberkin", "--data-dir", str(tmp_path), "--out", str(tmp_path)]
+    )
+
+    assert result.exit_code == 1
+    assert "schema version 1" in plain(result.stderr)
+    assert not (tmp_path / "players").exists()
+
+
+def test_a_raider_s_page_names_no_other_raider_of_ours_and_no_one_of_another_guild(
+    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
+) -> None:
+    """The page is handed to one raider (design `2026-12-25-lab-player-page-design.md` section
+    8): it names them alone, though every other player of the pull gave or did something."""
+    loaded_lab(tmp_path)
+    codes = ("refkillA", "refkillD", "refkillE")
+    renamed = {code: {11: "Bríala"} for code in codes}
+    wire(monkeypatch, LabApi(names=renamed, realms=dict.fromkeys(codes, THEIR_REALM)))
+    drawn = runner.invoke(
+        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
+    )
+    assert drawn.exit_code == 0, drawn.stderr
+    out = tmp_path / "pages"
+
+    paged = runner.invoke(
+        app, ["lab", "player", "Emberkin", "--data-dir", str(tmp_path), "--out", str(out)]
+    )
+
+    assert paged.exit_code == 0, paged.stderr
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        teammates = {
+            str(name) for (name,) in con.execute(
+                "SELECT DISTINCT p.name FROM players p JOIN fights f "
+                "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
+                "WHERE f.side = 'ours' AND p.name <> 'Emberkin'"
+            ).fetchall()
+        }
+    finally:
+        con.close()
+    assert teammates
+    written = sorted((out / "players").iterdir())
+    assert [path.suffix for path in written] == [".html", ".json"]
+    for path in written:
+        text = path.read_text(encoding="utf-8")
+        assert "Emberkin" in text
+        for name in (*teammates, GUILD, REALM, THEIR_REALM, "Bríala", *codes):
+            assert name not in text, (path.name, name)
+    assert "3 kills" in written[0].read_text(encoding="utf-8")
+
+
 def test_no_reference_guild_realm_or_player_name_reaches_a_table_or_the_page(
     monkeypatch: pytest.MonkeyPatch, tmp_path: Path
 ) -> None:
@@ -884,13 +1017,13 @@ def test_load_refuses_a_mechanic_s_table_it_cannot_apply_and_names_the_file(
     assert fights_in(tmp_path / "lab.duckdb") == []
 
 
-@pytest.mark.parametrize("command", ["night", "boss"])
+@pytest.mark.parametrize("command", ["night", "boss", "player"])
 def test_the_pages_refuse_a_boss_file_they_cannot_apply_and_name_the_file(
     monkeypatch: pytest.MonkeyPatch, tmp_path: Path, command: str
 ) -> None:
     two_nights_lab(tmp_path)
     directory = use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)
-    target = CODE if command == "night" else "3492"
+    target = {"night": CODE, "boss": "3492", "player": "Emberkin"}[command]
 
     result = runner.invoke(
         app, ["lab", command, target, "--data-dir", str(tmp_path), "--out", str(tmp_path / "out")]
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_lab_cli.py -q -p no:cacheprovider -k "player or offers or raider or refuse_a_boss"
```

Expected: `8 failed, 10 passed, 91 deselected`: the command does not exist, so each of the eight ends on exit code 2.

- [ ] **Step 3: Write the writer and the command**

Create `src/wowperf/lab/player.py`:

````python
# ABOUTME: Writes one raider's page at a boss, in French, and its measures as JSON beside it.
# ABOUTME: Offline, from the lab's database; the names and buffs it reads by are data files.

from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.domain.slug import player_slug
from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
from wowperf.lab.database import Connection
from wowperf.lab.night import OURS, put_page, read_phases
from wowperf.lab.pages.render import render_player_page
from wowperf.lab.player_model import PlayerPage, as_json, build_player_page
from wowperf.lab.player_rows import PlayerChoice, choose_player, read_player, shares_name
from wowperf.lab.received import ReceivedRules, load_received_rules
from wowperf.lab.specs import NO_SPEC_NAMES, SpecNames, load_spec_names
from wowperf.lab.spell_facts import mob_tips, read_mobs
from wowperf.lab.store import StoreError, connect

PLAYERS = "players"
"""The directory of the raiders' pages, under the nights' and the bosses'."""


class PlayerPageFile(NamedTuple):
    choice: PlayerChoice
    path: Path
    measures: Path


def player_page(
    con: Connection,
    choice: PlayerChoice,
    received: ReceivedRules,
    names: SpecNames = NO_SPEC_NAMES,
    rules: BossRules = NO_BOSS_RULES,
) -> PlayerPage:
    """The page of one raider's night, read and built."""
    rows = read_player(con, choice, received.raid_wide.ability_ids)
    scope = [choice.report_code, choice.encounter_id, choice.difficulty]
    mobs = mob_tips(
        {game_id: enemy.name for game_id, enemy in rows.enemies.items()},
        read_mobs(con, OURS, scope),
        rules.glossary_for(choice.encounter_id),
    )
    phases = read_phases(con, choice.encounter_id, choice.difficulty)
    return build_player_page(rows, received, names, phases, mobs)


def write_player_page(
    database: Path, asked: str, boss: int | None, report_code: str | None, out: Path
) -> PlayerPageFile:
    """Read one raider's night and write its page as `players/<player>-<encounter>.html`, and
    its measures beside it as `players/<player>-<encounter>.measures.json`. The server joins the
    file's name where two of ours share theirs.

    A missing database is refused rather than created: `connect` would make an empty one.
    """
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch a report with "
            "`wowperf lab provision <report>` first"
        )
    received, names, rules = load_received_rules(), load_spec_names(), load_boss_rules()
    try:
        con = connect(database)
    except duckdb.Error as error:
        raise StoreError(f"The lab database at {database} could not be opened: {error}") from error
    try:
        choice = choose_player(con, asked, boss, report_code)
        page = player_page(con, choice, received, names, rules)
        raider = choice.raider
        slug = player_slug(raider.label if shares_name(con, raider) else raider.name)
    except duckdb.Error as error:
        raise StoreError(f"Reading {asked} from {database} failed: {error}") from error
    finally:
        con.close()
    directory = out / PLAYERS
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{slug}-{choice.encounter_id}.html"
    measures = directory / f"{slug}-{choice.encounter_id}.measures.json"
    measures.write_text(as_json(page), encoding="utf-8")
    put_page(path, render_player_page(page))
    return PlayerPageFile(choice, path, measures)
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -135,7 +135,7 @@ def _read_deaths(con: Connection, scope: Sequence[object]) -> tuple[DeathFacts,
     return tuple(DeathFacts(**row) for row in rows)
 
 
-def _read_phases(con: Connection, encounter_id: int, difficulty: int) -> dict[int, str]:
+def read_phases(con: Connection, encounter_id: int, difficulty: int) -> dict[int, str]:
     """Each phase of the boss as the raid calls it, over every pull of it the database holds."""
     rows = records(
         con,
@@ -225,7 +225,7 @@ def read_night(
         removed=read_removed(con, report_code, report_start_ms, listed),
         blows=read_fatal_blows(con, OURS, scope),
         cards=read_card_rows(con, OURS, scope),
-        phases=_read_phases(con, boss.encounter_id, difficulty),
+        phases=read_phases(con, boss.encounter_id, difficulty),
     )
 
 
````

Modify `src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -137,6 +137,7 @@ from wowperf.lab.comparable import DEFAULT_COUNT
 from wowperf.lab.follow import LOOK, follow_report
 from wowperf.lab.judge import load_catalogue
 from wowperf.lab.night import write_night_page
+from wowperf.lab.player import write_player_page
 from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
 from wowperf.lab.purge import Held, purge, read_holdings
 from wowperf.lab.raw_store import SIDES, DamagedRawFile, NotInRawStore, RawStore, Side
@@ -3286,6 +3287,43 @@ def lab_boss(
     typer.echo(f"page written to {written.path}")
 
 
+@lab_app.command("player")
+def lab_player(
+    name: str = typer.Argument(..., help="One of our raiders: Name, or Name-Server where two "
+                               "servers share the name"),
+    boss: int | None = typer.Option(
+        None, "--boss", help="Encounter id of the boss; defaults to that of their latest pull"
+    ),
+    night: str | None = typer.Option(
+        None, "--night", help="Report URL or code of the night; defaults to that of their latest "
+        "pull of the boss"
+    ),
+    data_dir: Path = typer.Option(
+        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
+    ),
+    out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
+) -> None:
+    """Write one raider's page at a boss, in French, from the lab's database, and its measures
+    as JSON beside it: what others gave them, and their damage, beside the players of their
+    specialisation in the kills near the night. Offline: spends nothing."""
+    if hasattr(sys.stdout, "reconfigure"):
+        sys.stdout.reconfigure(encoding="utf-8")
+    # A refusal lists our raiders, whose names the console's own encoding may not hold.
+    if hasattr(sys.stderr, "reconfigure"):
+        sys.stderr.reconfigure(encoding="utf-8")
+
+    try:
+        code = None if night is None else parse_report_url(night)[0]
+        written = write_player_page(data_dir / LAB_DATABASE, name, boss, code, out)
+    except (ValueError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+
+    typer.echo(f"{written.choice.boss_name}, report {written.choice.report_code}")
+    typer.echo(f"measures written to {written.measures}")
+    typer.echo(f"page written to {written.path}")
+
+
 def _span(levels: Sequence[float]) -> str:
     return f"{min(levels):.2f} to {max(levels):.2f}"
 
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `18 passed, 91 deselected`. Then `check.sh`.

- [ ] **Step 5: Commit**

Write `<scratchpad>/message.txt`:

```text
Write one raider's page with `wowperf lab player`

The page is handed to one raider, so it names them alone: no teammate,
and nobody of another guild. It is offline, and refuses a name two
servers share rather than guess whose page was asked for.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/player.py src/wowperf/lab/night.py src/wowperf/cli.py tests/lab/test_lab_cli.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 8: The end-to-end test, and the documents

The Mythic end-to-end test already fetches fight 21 of `jMB8vZQWh7N6PyD1` whole, so a raider's page
from it costs no request more. The page is that of the damage dealer with the lowest actor id. The test
prints no name: it asserts on booleans and on the measures file. Running it spends quota (Task 9,
Step 5). In the trial the same assertions were run offline on a copy of that pull from the lab's raw
store, and they held: `no_kill`, Power Infusion received, both phases with a rate, nobody else named.

**Files:**
- Modify: `tests/e2e/test_lab_e2e.py` (after line 4, after line 31, after line 406, after line 460), `CLAUDE.md` (line 412, after line 414, after line 438, line 448, lines 450-451, line 453), `docs/plans/2026-12-25-lab-player-page-design.md` (lines 5-7, line 397)

**Interfaces:**
- Consumes: `write_player_page` of Task 7
- Produces: nothing in the code

- [ ] **Step 1: Extend the end-to-end test**

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -2,6 +2,7 @@
 # ABOUTME: With the references' file, 323 points cold on 2026-12-26; pages offline. Marked e2e.
 
 import json
+import re
 from collections import Counter
 from pathlib import Path
 from statistics import median
@@ -29,6 +30,7 @@ from wowperf.lab.night_measures import read_night_measures
 from wowperf.lab.notes import NoteStatus, note_path
 from wowperf.lab.peak_rows import read_peaks
 from wowperf.lab.peaks import Readiness, peak_key
+from wowperf.lab.player import write_player_page
 from wowperf.lab.provision import fetch_pull, provision_report
 from wowperf.lab.raw_store import RawStore, ReplaySource
 from wowperf.lab.reductions import read_fatal_blows, read_removed
@@ -404,6 +406,15 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
         ).fetchall()
         left = [float(share) for (share,) in con.execute(BALANCE_QUERY).fetchall()]
         [hurt] = read_totals(con, 3492, 5)
+        # The page of the damage dealer with the lowest actor id; the test never prints them.
+        [(name, server)] = con.execute(
+            "SELECT name, server FROM players WHERE role = 'damage' ORDER BY actor_id LIMIT 1"
+        ).fetchall()
+        raiders = [
+            str(other) for (other,) in con.execute(
+                "SELECT name FROM players WHERE name <> ?", [name]
+            ).fetchall()
+        ]
         tallies = con.execute(
             "SELECT version, buff_from_before, buff_orphans, buff_closed_at_end, "
             "debuff_orphans, debuff_closed_at_end, debuff_unresolved "
@@ -458,6 +469,23 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
     # Read as booleans, so that a failure prints no page, and no name with it.
     drawn, planned = "Les œufs" in html, "Porteurs du plan" in html
     assert drawn and planned
+    # The raider's page: their buffs were read, the kills are missing, and no one else is named.
+    theirs = write_player_page(
+        tmp_path / "lab.duckdb", f"{name}-{server}", None, None, tmp_path / "out"
+    )
+    theirs_html = theirs.path.read_text(encoding="utf-8")
+    assert_self_contained(theirs_html)
+    others_named = any(re.search(rf"\b{re.escape(other)}\b", theirs_html) for other in raiders)
+    assert not others_named
+    written = json.loads(theirs.measures.read_text(encoding="utf-8"))
+    received = [night["received"] for night in written["nights"]]
+    assert written["footing"] == "no_kill"
+    assert len(received) == 1 and received[0] is not None
+    measured = {each["key"]: each for each in written["measures"]}
+    # The pull reached Stage Two: both phases are drawn, and neither rate is empty.
+    for key in ("player.damage.1", "player.damage.2"):
+        [rate] = measured[key]["nights"]
+        assert rate not in (None, "0,0 k") and measured[key]["peers"] is None
     # One pull is too short for a figure, but the live log gives what one is made of: hits with
     # a defensive up beside hits with none, and the overkill of the blows that killed.
     assert shares and all(share < 1 for share in shares)
````

- [ ] **Step 2: See that it is collected, without running it**

```bash
uv run pytest tests/e2e/test_lab_e2e.py -m e2e --collect-only -q -p no:cacheprovider
```

Expected: `3 tests collected`.

- [ ] **Step 3: Say it in the documents**

Modify `CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -409,9 +409,19 @@ pull's start, and a band still open when the stream ends takes the pull's end. A
 that was on before the pull is not rebuilt, so its removal, like any other removal with nothing
 open, is dropped and counted. A pull fetched before the lab asked for the two streams is whole
 without them and has no row there: whatever reads the bands joins `upkeep_pulls` first, so that a
-pull never read is not taken for a quiet one. No page reads them yet
+pull never read is not taken for a quiet one
 (`docs/plans/2026-12-25-lab-player-page-design.md` §7).
 
+A **raider's page** (`player.py`, `player_model.py`, `player_rows.py`) is written for one of our raiders,
+beside their **peers**: the players of their specialisation in the kills near that night. It names that
+raider alone; a teammate or a peer is a class and a specialisation. Every figure is read up to that
+player's own first death or the pull's loss, whichever came first, and a peer's at our own moments. What
+others gave comes from the bands, never from the casts. Two seats are in the same **situation** when both
+or neither received each buff `data/lab/received.toml` names under `[gives]`, such as Power Infusion:
+damage a second is read beside the peers in the raider's situation alone, shares by target beside every
+peer, and below three there is no band and the page says why. It describes: it gives no verdict yet. The
+French names of the classes and specialisations are in `data/lab/specs.toml`.
+
 ## Commands
 
 `uv` is the only Python toolchain used here — no pip, no poetry, no hand-managed virtualenv.
@@ -436,6 +446,7 @@ pull never read is not taken for a quiet one. No page reads them yet
 | `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file, and counting on each side the pulls loaded without their buffs and their debuffs on enemies; it takes minutes; offline, spends nothing |
 | `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, who had a defensive of their own up at each peak kept, a blow that strikes half the raid at once and would take most of a life, pull by pull and beside the same kills, and what each player still had at each of their deaths, one row per player; beside the same kills, the boss's life over each pull, rebuilt from our hits, what was left of it when each phase opened, and wave by wave how fast the adds that the kills kill died; behind a second tab, one card per counted death, reached from every mark, bar, player and block of "Trop touchés, ou pas assez solides ?" that counts it, and chosen by type of death, player, ability and phase; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, in French and for them to read, from the raid lab's database: what other players gave them, and their damage by phase and by target, over that night and the two before it, beside the players of their specialisation in the kills of other guilds nearest that night's item level; damage a second is read beside those who received the same as they did, Power Infusion first, and where fewer than three did the page says so instead; it names no other raider, guild, server or player; `<name>` is `Name`, or `Name-Server` where two servers share it; the boss and the night default to those of their latest pull, and a healer's page has no damage; writes `<name>-<encounter>.html` and `<name>-<encounter>.measures.json` under `--out`'s `players/` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, with its buffs and its debuffs on enemies as ours have them, and without aura tables, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, unless it lacks those two streams, which are then fetched alone, or nothing there says when it ended, and it is then fetched whole again, and no guild, server or player is named |
 | `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes and the pages already written stay; without `--yes` it only counts what would go; for good, since a kill fetched again spends quota, and a night's note that quotes the kills is then refused; offline, spends nothing |
 
@@ -445,12 +456,12 @@ the run spent from the hourly point budget, broken down by operation. `audit-dat
 the local cache and spends nothing. The raid lab's `lab provision`, `lab follow`, `lab load` and
 `lab night` also take a report URL or a bare report code; `lab boss` and `lab references` take an
 encounter id instead, and `lab boss` reads every report of ours that holds the boss, and the kills of
-other guilds `lab references` loaded for it. `lab provision`, `lab follow` and
+other guilds `lab references` loaded for it; `lab player` takes a raider's name. `lab provision`, `lab follow` and
 `lab load` file the report as one of ours, and `lab load --all` each report on the side it was
-fetched for; `lab references` files each kill it draws as another guild's; `lab night` and
-`lab boss` file nothing and read only the lab's database, and for `lab night` the notes beside it.
+fetched for; `lab references` files each kill it draws as another guild's; `lab night`, `lab boss` and
+`lab player` file nothing and read only the lab's database, and for `lab night` the notes beside it.
 `lab provision`, `lab follow` and `lab references` print their spend broken down by operation, `lab load`
-reads only the lab's raw store, and none of `lab load`, `lab night`, `lab boss` and `lab purge` spends
+reads only the lab's raw store, and none of `lab load`, `lab night`, `lab boss`, `lab player` and `lab purge` spends
 anything.
 `.github/workflows/gate.yml` runs the lint, the type check and the offline suite on every push
 and pull request, and builds the wheel to check it carries the report's templates — none of
````

Modify `docs/plans/2026-12-25-lab-player-page-design.md`:

````diff
--- a/docs/plans/2026-12-25-lab-player-page-design.md
+++ b/docs/plans/2026-12-25-lab-player-page-design.md
@@ -2,9 +2,9 @@
 
 **Status:** the page's reader, its blocks and the two streams it needs were decided with the
 repository owner on 2026-12-25, in conversation (§2). He approved this document the same day, the
-choices taken while writing among them ("Oui, passe au plan"). The first slice's code is built and
-its live run is still to come; nothing reads the bands yet. The plan of the first slice is
-`docs/plans/2026-12-25-lab-player-streams-plan.md`.
+choices taken while writing among them ("Oui, passe au plan"). The first slice is built and was run
+live on 2026-12-26 (`docs/plans/2026-12-25-lab-player-streams-plan.md`). The second, the command, the
+page, the situation and the damage block, is `docs/plans/2026-12-26-lab-player-damage-plan.md`.
 
 **Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout;
 `docs/plans/2026-12-22-lab-any-boss-design.md`, whose measures, verdicts and notes it reads one
@@ -394,7 +394,8 @@ All 137 pulls the lab holds of ours are wipes, and all 63 kills are of one boss.
   20-player pull"). It holds, but for two bands of 158 and 166 seconds on the kills' side, where two
   priests gave it to one holder and the log wrote one removal. The pairing is unchanged for two bands in
   2.2 million: the second slice, which reads the Power Infusions received, must not count a band's
-  time past what the buff can last.
+  time past what the buff can last. It does not: `data/lab/received.toml` says how long each entry
+  lasts, and a band counts for no more.
 - **Whether a filter can narrow the buff stream** to the buffs a player gave themself. The lab filters
   the players' debuffs by ability; no filter by source has been tried. It is not assumed.
 - **Talents.** Two peers of one specialisation may play two builds. The lab does not fetch a kill's
````

- [ ] **Step 4: Run the whole offline suite**

`bash <scratchpad>/check.sh all`. Expected: ruff and mypy clean, no test failed.

- [ ] **Step 5: Commit**

Write `<scratchpad>/message.txt`:

```text
Say what the player page reads, and exercise it on a live pull

The end-to-end test draws one raider's page from the Mythic pull it
already fetches, so it costs no request more. CLAUDE.md gains the
command and the rules the next slices must hold to.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add tests/e2e/test_lab_e2e.py CLAUDE.md docs/plans/2026-12-25-lab-player-page-design.md
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 9: The real run

The repository's rule: a judgement is not done until a run on real logs has exercised it, and says how
often each state occurred. Steps 1 to 4 are offline and free, on a **copy** of the lab's database.
Opening a database writes its views, and the owner's own is not opened: another session may hold it,
and the change to its views waits for the owner to run a command of this version. `$LAB` is the data
directory that holds `lab.duckdb`; ask the owner if there is any doubt which one it is.

**Files:** none, unless a figure below differs and the difference is explained in this plan's last sections.

- [ ] **Step 1: Copy the database and save the script**

```bash
mkdir -p <scratchpad>/player && cp "$LAB/lab.duckdb" <scratchpad>/player/lab.duckdb
```

The copy is refused while another program writes to the database: wait for it rather than force it.
Save this as `<scratchpad>/player_states.py`, never in the repository:

````python
"""Throwaway: every raider's page of every night, from a copy of the lab's database, and how often
each state occurred. Prints counts and class names only: no name of a player, guild or report.

uv run python player_states.py <copy of lab.duckdb> <directory for the pages>
"""
import re
import sys
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import duckdb

from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.pages.render import render_player_page
from wowperf.lab.player import player_page
from wowperf.lab.player_model import readings_of
from wowperf.lab.player_rows import choose_player
from wowperf.lab.received import load_received_rules
from wowperf.lab.specs import load_spec_names
from wowperf.lab.store import connect

NIGHTS = """
SELECT DISTINCT p.name, p.server, f.encounter_id, f.report_code
FROM players p JOIN fights f USING (report_code, fight_id) WHERE f.side = 'ours' ORDER BY ALL
"""
OTHERS = """
SELECT DISTINCT p.name FROM players p JOIN fights f USING (report_code, fight_id)
WHERE f.side = 'ours' AND f.report_code = ? AND p.name <> ?
"""


def draw(task: tuple[str, str, int, tuple[str, str, int, str]]) -> dict[str, object]:
    database, out, index, (name, server, boss, code) = task
    started = time.time()
    con = duckdb.connect(database, read_only=True)
    try:
        choice = choose_player(con, f"{name}-{server}", boss, code)
        page = player_page(
            con, choice, load_received_rules(), load_spec_names(), load_boss_rules()
        )
        others = [str(other) for (other,) in con.execute(OTHERS, [code, name]).fetchall()]
    finally:
        con.close()
    html = render_player_page(page)
    (Path(out) / f"{index:03d}.html").write_text(html, encoding="utf-8")
    received = page.situations[-1].received
    damage = page.damage
    return {
        "boss": boss,
        "footing": page.footing.value,
        "situation": "unread" if received is None else ", ".join(received) or "nothing",
        "damage block": "none, a healer" if damage is None else f"{len(damage.phases)} phases",
        "nights without the raider": len(page.absent),
        "nights on another specialisation": len(page.other_specs),
        "readings with a band": sum(each.band is not None for each in readings_of(page)),
        "readings without": sum(each.band is None for each in readings_of(page)),
        "names a teammate": any(re.search(rf"\b{re.escape(other)}\b", html) for other in others),
        "peers": page.peers.count,
        "alike": f"{page.label}: {page.peers.alike} of {page.peers.read}",
        "night": page.night.label,
        "seconds": time.time() - started,
        "bytes": len(html.encode("utf-8")),
    }


def main() -> None:
    database, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    connect(Path(database)).close()  # the copy gets this version's views
    con = duckdb.connect(database, read_only=True)
    nights = con.execute(NIGHTS).fetchall()
    con.close()
    with Pool(4) as pool:
        pages = pool.map(
            draw, [(database, str(out), at, night) for at, night in enumerate(nights)], 1
        )
    print(f"{len(pages)} pages")
    for state in ("boss", "footing", "situation", "damage block", "nights without the raider",
                  "nights on another specialisation", "names a teammate"):
        print(f"{state}: {dict(Counter(page[state] for page in pages).most_common())}")
    for figure in ("readings with a band", "readings without"):
        print(f"{figure}: {sum(int(str(page[figure])) for page in pages)}")
    print("footing by boss and night:")
    for key, count in sorted(Counter(
        (page["boss"], page["night"], page["footing"]) for page in pages
    ).items(), key=str):
        print(f"  {key}: {count}")
    for figure in ("peers", "seconds", "bytes"):
        found = sorted(float(str(page[figure])) for page in pages)
        print(f"{figure}: {found[0]:.1f} to {found[-1]:.1f}, median {found[len(found) // 2]:.1f}")
    print("the latest night's pages, peers in the raider's situation among those read:")
    for alike in sorted(str(page["alike"]) for page in pages if page["night"] == max(
        (str(each["night"]) for each in pages), key=lambda label: label.split("/")[::-1]
    )):
        print(f"  {alike}")


if __name__ == "__main__":
    main()
````

- [ ] **Step 2: Draw every raider's page of every night, and count the states**

```bash
uv run python <scratchpad>/player_states.py <scratchpad>/player/lab.duckdb <scratchpad>/player/pages
```

It takes about a minute over four processes. In the trial, on the 137 pulls and 107 kills the lab held on
2026-12-26, 50 of those kills with their bands, it drew 100 pages and printed:

| State | Pages of 100 |
| --- | --- |
| Footing `even` | 59 |
| Footing `uneven` | 21, on 16, 17 and 21 December: fewer kills near those nights hold their bands |
| Footing `no_kill` | 20, every page of Coiled Altar, which has no kill drawn |
| Footing `few`, footing `unread` | 0 and 0, see below |
| Received a Power Infusion that night | 9, against 91 who received nothing the file names |
| No damage block, a healer | 20 |
| One or two of the nights spent without the raider | 9 |
| One or two of the nights on another specialisation | 4 |
| Names a teammate | 0 |

`few` needs a specialisation with one or two players in the kills near a night: the fewest on a page
of Ula'tek is four, for the Frost Mage.
`unread` needs a night none of whose pulls had its buffs read: every pull of ours has. Both are
reached by a thinner specialisation or a pull fetched before slice 1, and only the offline tests
exercise them today. Say so again in the pull request if it still holds.

On 23 December all 20 raiders have peers in their situation. The fewest are 5, for the Frost Mage, and
8 of 21 for the Windwalker Monk, who received a Power Infusion.

- [ ] **Step 3: Check two figures another way**

Take one raider who received a Power Infusion and one who did not, and work out their Stage One damage
a second, and their peers' median, straight from `damage_done`, `actors`, `deaths` and
`phase_windows`, without `player_hits`, `player_rows` or `player_measures`. In the trial four raiders
were: the raider's figure agreed on all four, to the digit the page writes, and the peers' median and
range on three. The fourth differed by one peer, 41 against 42, because the check counted a Power
Infusion given to that peer after their first death, and the page stops reading a player there.

- [ ] **Step 4: Run the command itself, and look at the page**

```bash
uv run wowperf lab player <name> --data-dir <scratchpad>/player --out <scratchpad>/player/out
```

Open the page in the browser, in both themes: one with a Power Infusion, one `uneven`, one `no_kill`
and one healer. Look for a sentence that reads wrong, a row cut off and a tooltip out of place.

- [ ] **Step 5: Run the end-to-end file** (spends quota; waits for the owner's yes)

```bash
uv run pytest tests/e2e/test_lab_e2e.py -m e2e -q -p no:cacheprovider
```

This file and `test_lab_references_e2e.py` spent 323 points together, cold, on 2026-12-26. This slice
adds no request to either.

---

## What the trial changed

- **The design says Bloodlust needs no entry (§4.2); it has one, of another kind.** The page states the
  time under it, so it needs the ids. They are in `received.toml` under `[raid_wide]`, which chooses no
  peer.
- **A band counts for no more than the buff lasts.** The design left this open (§12). `lasts_seconds`
  says 15 for Power Infusion, which is how long 838 of the 925 bands of the kills last.
- **A player is read up to their first death.** One brought back is not read again, on either side, and
  a Power Infusion given to a peer after they died does not count as received.
- **An earlier night is a mark, not a second comparison.** The peers are cut at the moments of the
  page's own night, and chosen by its situation. Where the raider played an earlier night in another
  situation, the page says so in words, under what was received that night.
- **Every other buff received is listed too**, folded, where it was on for 10 % of the time alive or
  more. The design asks for the list (§4.1). Open, it would push the damage off the first screen: 27
  rows on one page. A buff put on before the pull and never touched is in no log, so a « 0 % » may mean
  that it held throughout, and the page says that too.
- **Four tests could not fail**, and the defects made on purpose said so: a mean passed for a median on
  evenly spaced values; the raid's haste could be listed as a gift; one far peer could flatten a
  drawing; and a night wholly on another specialisation could be called an absence. The tests above are
  the corrected ones.

## What the review changed

The eight tasks were built as written, then two reviewers who had not written them read the whole. Their
findings are fixed in a commit of their own, so the code blocks above are not the last word where this
section differs:

- **"Time spent dead" was false for a player brought back.** Our pulls of these nights hold 100
  resurrections. The page now names what it measures, the share of the pulls after the first death, and
  design §4.4 says so. The time spent dead is left to the survival block.
- **Two raiders one accent apart shared a file.** The file's name keeps accents and other alphabets.
- **Pulls of the same boss and night at another difficulty were dropped in silence.** The page and the
  command say how many.
- **Sentences that were false in some state**: the reason given when few peers had their buffs read, the
  raider's own giver of an earlier night shown as the peers', a comparison mentioned on a page that makes
  none, and an earlier night whose buffs were not read.
- **The reader's filters had no test that could fail.** They have one; 20 further defects made on
  purpose, among them the eleven the review found unnoticed, are all noticed.

Drawn again on the copy, the 100 pages keep the footings of Task 9. Four sentences occur on none of them
and are held by the offline tests alone: an earlier night in another situation, an earlier night whose
buffs were not read, figures outside a named phase, and pulls at another difficulty.

## For the owner to confirm

Each has a default, already in the code above, and is cheap to change before or after the build.

1. **The floors of the rows.** A type of enemy has its row from 2 % of the damage, and a buff received
   from 10 % of the time alive, tonight or in the peers' median. The 10 % is the core's own floor for
   upkeep; the 2 % is new.
2. **The French names of the specialisations**, from Blizzard's French site. The one least likely to be
   what the raid says is « Dévoration », for the Demon Hunter's Devourer.
3. **The 57 kills that lack their bands stay as they are.** The lab holds 107 kills, and only the 50
   nearest our 23 December hold their bands. The pages of 23 December are therefore complete, and 21
   pages of earlier nights are `uneven` for want of peers whose buffs are known. Fetching the two
   streams of the 57 would cost about 900 points, at the 16 a kill measured on 2026-12-26, and no
   command asks for them today: `lab references` completes the kills near our latest night alone. The
   recommendation is to leave them: the page is for the latest night, and the next draw brings its own.
