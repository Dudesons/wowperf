# The raid lab's raid cooldowns Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the night page gains a section « Cooldowns de raid »: when the kills near us press theirs and when we press ours, on one time line per phase; at each moment most of the kills answer, how many of our pulls answer it too and what each side spends; what each of our own cooldowns was doing there; and one measure per phase, followed from night to night.

**Architecture:** nothing is stored and nothing is fetched. `raid_cooldowns.py` says which cooldowns answer for a raid, from the core's lists and a data file of the lab's; `cooldown_moments.py` holds the rules, pure; `cooldown_rows.py` reads the presses, the phases, the losses, the rosters and the deaths already in the database, on both sides; `cooldowns_model.py` writes every figure out, and a template words them. The moments, the marks and the measure come from one reading and cannot disagree.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-26-lab-raid-cooldowns-design.md`. The patches below apply to the commit that adds this plan.

**How this plan was checked:** the whole of it was built first in a throwaway copy, then cut into one commit per task, and the code below is extracted from those commits. Each task's tests were seen to fail on the code before it, and lint, types and tests to pass on the code after it. Sixty-six one-line defects were made in turn in the rules, the reader, the view and the template: 53 were noticed at once, and tests were added or sharpened for the other 13, which are noticed since. On a copy of the database, our four Ula'tek nights give the design's §4.3 and §6 figure for figure, and Coiled Altar's its section with no kill. The pages of 23 and 7 December were looked at in a browser, in the dark theme and the light, and that of 23 December once more as while a night is followed. **Nothing was run live**: what the end-to-end test gains was read on its one pull, from the same copy.

## Conflicts found

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why. The design was corrected in the commit that adds this plan wherever it says otherwise.

1. **With no moment marked, §5 had the page say that our pulls cover the kills' moments.** Under five pulls no moment can be marked, so it would have been false. The page says that none is marked.
2. **« Personne chez nous », §5,** reads as « we have no such player ». We may have one who kept the button all night. The page says « jamais posé chez nous », which is true of both.
3. **A phase the pull comes back to** is a stage of its own, timed from its own opening, and a boss that names no phase is one stage. §4.1 said « in each phase, from its opening » and no more. Ula'tek has no such phase; the tests reach it.
4. **« Under half » is strict, §4.2.** The page says « plus de deux fois moins souvent », not « au moins ».
5. **The French check of the night page bans the word « cooldown »,** as English left behind. The raid says « un cooldown de raid », and the owner does. `ENGLISH` in `tests/lab/test_night_page.py` now allows it in those three words and nowhere else.
6. **The page promised this block**: its method ended with « Les recharges de groupe aux moments les plus lourds viendront avec les prochaines étapes du lab ». That sentence goes.
7. **`peak_rows.with_peaks` already split a measure's pulls between our nights and the kills.** This measure needs the same, so it moves to `night_measures.read_apart`, and the peaks use it. Their figures do not change: their own tests are not touched.
8. **What the measure counts does not fit in its label.** « Moments couverts en P1 » says neither what a moment is nor who covers it, so its tooltip in « Ce qui bouge » carries a sentence of its own, with no figure in it.
9. **The log's echoes.** The raider's page drops the second row of a press the log writes twice (`cycle.py`, `ECHO_MS`). Measured on 2026-12-26 over the 5,714 presses of these cooldowns the database holds: none is written twice within 50 ms, and the pulses of Divine Hymn and Tranquility are logged under ids of their own, which no list names. So nothing is dropped here.
10. **A cooldown the core comes to mark `group = true`** is refused by `load_raid_cooldowns` until `data/lab/raid_cooldowns.toml` says whether it reduces damage or heals. Every night page would then refuse to be written, which is why a test loads the shipped files: it fails first, in CI.
11. **`CLAUDE.md` is not touched.** Its lab section and its command table would gain a few lines. That text is the owner's to agree to: it stands at the end of this plan.

## Global Constraints

- Every new Python file and every new data file starts with two `# ABOUTME: ` lines. A template (`.j2`) and a stylesheet carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code of another guild.
- No mocks: the tests build their rows and their database by hand.
- The lab's pages are in French; the code, its comments, commit messages and developer-facing errors are in English. Lines are at most 100 characters in Python.
- `src/wowperf/domain/` gains nothing, and the core never imports the lab. DuckDB stays under `src/wowperf/lab/`.
- The four cooldowns of design §3.2 go in the lab's file alone, never in `data/externals.toml` nor `data/throughput_cooldowns.toml`: that would change every death card and the core's reports.
- No boss knowledge: the moments come from the kills. Every threshold is a constant of `cooldown_moments.py`, and the page states it from there, never as text of its own.
- `SCHEMA_VERSION` stays 8: no table changes, no request is made, no query is added to `queries.py`, and no report needs loading again.
- Our players are named, no other guild's is: the reader keeps nobody of a kill's roster.
- The page describes. A moment is « peu couvert », never « à couvrir »; « prêt » never says that the button should have been pressed. While a night is being followed there is no mark, a mark being a verdict.
- Every figure carries a badge: `measured` for the time line, `derived` for the moments and the measure, `inferred` for what each of our cooldowns was doing. No cell relies on colour alone: the words say the state.
- The section adds no script. Its style names only its own classes, `cd…`, and its own ids.
- `verified` in `data/lab/raid_cooldowns.toml` is the day the ids and the cooldowns were read, 2026-12-26.
- No live spend, no push, and nothing written under `lab-data/` or `out/lab/`: each waits for the owner's yes, given in the session.
- Before any `uv` command: `export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8`.
- Commit with `/mingw64/bin/git add <paths>` by name and `/mingw64/bin/git commit -F <message file>`, the message written first with the Write tool to the session's scratchpad, plain ASCII, ending with a `Co-Authored-By:` line naming the model that did the work. Never `--no-verify`, never `--amend`.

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

The controller saves this file once, in the scratchpad, never in the repository, as `check.sh`. It is run from the
worktree as `bash <scratchpad>/check.sh`, or with `all` for the whole offline suite. It takes one to two minutes:

````bash
OUT="$(cd "$(dirname "$0")" && pwd -W)"
PY=.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PYTEST_XDIST_AUTO_NUM_WORKERS=12
if [ "$1" = all ]; then WHERE=tests; else WHERE="tests/lab tests/test_boundaries.py tests/test_packaging.py tests/test_skills.py tests/adapters/config"; fi
$PY -c "import wowperf; print(wowperf.__file__)"
( $PY -m ruff check . > "$OUT/ruff.txt" 2>&1 ) &
( $PY -m mypy > "$OUT/mypy.txt" 2>&1 ) &
$PY -m pytest -q -p no:cacheprovider -n auto --dist worksteal --tb=short $WHERE > "$OUT/pytest.txt" 2>&1
wait
/usr/bin/grep -hE "^(FAILED|ERROR)" "$OUT/pytest.txt"
for name in ruff mypy pytest; do echo "$name: $(/usr/bin/tail -n 1 "$OUT/$name.txt")"; done
````

The first line it prints is where `wowperf` comes from: it must be the worktree's own `src`. The end-to-end
tests are left out by the project's own pytest options.

## File map

| File | Task | Change | What it is for |
| --- | --- | --- | --- |
| `.claude/skills/drafting-a-lab-note/SKILL.md` | 5 | Modify | The measure's keys, and what a point on one may say. |
| `data/lab/raid_cooldowns.toml` | 1 | Create | The four cooldowns the core's lists leave out, and what every raid cooldown does. |
| `src/wowperf/lab/cooldown_moments.py` | 2 | Create | The moments the kills answer with a raid cooldown, and what our pulls do at each of them. |
| `src/wowperf/lab/cooldown_rows.py` | 3 | Create | Reads a night's raid cooldowns: presses, phases, losses, rosters and deaths. |
| `src/wowperf/lab/cooldowns_model.py` | 4 | Create | The raid cooldowns' section as the night page draws it: when they go, and what is left. |
| `src/wowperf/lab/night.py` | 5 | Modify | Reads the cooldowns once, and adds the measure after the peaks'. |
| `src/wowperf/lab/night_measures.py` | 3 | Modify | `read_apart`: a measure made apart from the base's, read night by night. |
| `src/wowperf/lab/opening_model.py` | 5 | Modify | What a moment covered is, in the measure's tooltip. |
| `src/wowperf/lab/pages/cooldowns.css` | 5 | Create | The time line, the moments behind it and the marks. |
| `src/wowperf/lab/pages/cooldowns.html.j2` | 5 | Create | The section, its part of the method and its tooltips, in French. |
| `src/wowperf/lab/pages/night.html.j2` | 5 | Modify | Draws the section after « Prêts au pic ? », and no longer promises it. |
| `src/wowperf/lab/pages/render.py` | 5 | Modify | Gives the page the section and its rules. |
| `src/wowperf/lab/peak_rows.py` | 3 | Modify | Uses `read_apart`. |
| `src/wowperf/lab/raid_cooldowns.py` | 1 | Create | The cooldowns that answer for a whole raid, by specialisation, and which reduce damage. |
| `tests/…` | 1 to 5 | as each task lists | The tests |
| `docs/plans/2026-12-26-lab-raid-cooldowns-design.md` | 6 | Modify | Its outcome |

---

### Task 1: Say which cooldowns answer for a raid

Design §3. The core knows most of them: those it marks as a group answer, held by the rule the heavy moments of a
report already read. The lab adds four, and says of every one whether it reduces damage or heals.

**Files:**
- Create: `data/lab/raid_cooldowns.toml`, `src/wowperf/lab/raid_cooldowns.py`
- Test (create): `tests/lab/test_raid_cooldowns.py`

**Interfaces:**
- Consumes:
  - `answers_for(players, throughput, externals, roles)` (`domain/analysis/spikes.py`), `CooldownAbility`, `Externals`, `ThroughputCooldowns`, `Roles` (`domain/season.py`), as they are
  - `BossDataError`, `check_verified`, `is_whole`, `milliseconds`, `read_document`, `require` (`lab/boss_data.py`), as they are
- Produces:
  - `RaidCooldowns(entries, reduces)`: `entries` are `("Class/Spec", (CooldownAbility, ...))`, `reduces` a `frozenset[int]`
  - `RaidCooldowns.for_spec(class_name, spec) -> tuple[CooldownAbility, ...]`
  - `load_raid_cooldowns(externals, throughput, roles, path=None) -> RaidCooldowns`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_raid_cooldowns.py`:

````python
# ABOUTME: Tests of the raid cooldowns' data file, read beside the core's own lists.
# ABOUTME: The shipped file is read whole, and each field that cannot be applied is refused.

from pathlib import Path

import pytest

from wowperf.adapters.config.toml import load_externals, load_roles, load_throughput_cooldowns
from wowperf.domain.season import (
    CooldownAbility,
    ExternalAbility,
    Externals,
    Roles,
    ThroughputCooldowns,
)
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.raid_cooldowns import RaidCooldowns, load_raid_cooldowns

HYMN = CooldownAbility(ability_id=2, name="Long Hymn", cooldown_seconds=180, group=True)
WINGS = CooldownAbility(ability_id=3, name="Wings", cooldown_seconds=120, group=True)
CRY = ExternalAbility(ability_id=4, name="War Cry", cooldown_seconds=180, group=True)
ALONE = ExternalAbility(ability_id=5, name="Pain Shield", cooldown_seconds=180)
THROUGHPUT = ThroughputCooldowns(entries=(
    ("Paladin/Holy", (WINGS,)), ("Paladin/Retribution", (WINGS,)), ("Priest/Holy", (HYMN,)),
))
EXTERNALS = Externals(entries=(("Priest/Holy", (ALONE,)), ("Warrior/Fury", (CRY,))))
ROLES = Roles(tanks=(), healers=("Paladin/Holy", "Priest/Holy"))

DOME = """[more.1]
name = "Grand Dome"
cooldown_seconds = 240
held_by = ["Mage/Fire", "Priest/Holy"]
"""
GOOD = f"""verified = "2026-12-26"
reduces = [1, 4]
heals = [2, 3]
{DOME}"""


def load(tmp_path: Path, text: str = GOOD) -> RaidCooldowns:
    path = tmp_path / "raid.toml"
    path.write_text(text, encoding="utf-8")
    return load_raid_cooldowns(EXTERNALS, THROUGHPUT, ROLES, path)


def shipped() -> RaidCooldowns:
    return load_raid_cooldowns(load_externals(), load_throughput_cooldowns(), load_roles())


def test_a_specialisation_has_the_core_s_group_cooldowns_and_the_lab_s(tmp_path: Path) -> None:
    found = load(tmp_path)

    dome = CooldownAbility(ability_id=1, name="Grand Dome", cooldown_seconds=240, group=True)
    assert found.for_spec("Priest", "Holy") == (HYMN, dome)
    assert found.for_spec("Mage", "Fire") == (dome,)
    assert found.for_spec("Warrior", "Fury") == (CRY,)
    # Wings answer for the group on a healer alone, and no one else has any.
    assert found.for_spec("Paladin", "Holy") == (WINGS,)
    assert found.for_spec("Paladin", "Retribution") == found.for_spec("Rogue", "Outlaw") == ()
    assert found.reduces == {1, 4}


def test_the_shipped_file_adds_four_cooldowns_that_are_on_no_list_of_the_core() -> None:
    core = {
        ability.ability_id
        for _, abilities in (*load_externals().entries, *load_throughput_cooldowns().entries)
        for ability in abilities if ability.group
    }
    added = {
        (ability.ability_id, ability.name, ability.cooldown_seconds, spec)
        for spec, abilities in shipped().entries for ability in abilities
        if ability.ability_id not in core
    }

    assert added == {
        *((51052, "Anti-Magic Zone", 240, f"DeathKnight/{spec}")
          for spec in ("Blood", "Frost", "Unholy")),
        *((196718, "Darkness", 300, f"DemonHunter/{spec}")
          for spec in ("Devourer", "Havoc", "Vengeance")),
        (31821, "Aura Mastery", 180, "Paladin/Holy"),
        (15286, "Vampiric Embrace", 120, "Priest/Shadow"),
    }


def test_the_shipped_file_says_what_every_raid_cooldown_does() -> None:
    """The loader refuses one it does not: a group cooldown the core comes to list fails here."""
    found = shipped()

    names = {
        ability.ability_id: ability.name for _, abilities in found.entries for ability in abilities
    }
    assert {names[ability_id] for ability_id in found.reduces} == {
        "Anti-Magic Zone", "Aura Mastery", "Darkness", "Power Word: Barrier", "Rallying Cry",
        "Spirit Link Totem",
    }
    assert len(names) == 22


@pytest.mark.parametrize(
    ("old", "new", "said"),
    [
        ('verified = "2026-12-26"\n', "", "has no verified"),
        ('"2026-12-26"', '"yesterday"', "verified must be a date"),
        ("heals = [2, 3]\n", "", "has no heals"),
        ("heals = [2, 3]", 'heals = [2, "3"]', "heals must be a list of ability ids, each once"),
        ("heals = [2, 3]", "heals = [2, 3, 3]", "heals must be a list of ability ids, each once"),
        ("heals = [2, 3]", "heals = [2, 3, 4]", r"War Cry \(4\) must be in reduces or in heals"),
        ("heals = [2, 3]", "heals = [2]", r"Wings \(3\) must be in reduces or in heals"),
        ("heals = [2, 3]", "heals = [2, 3, 7]", "no specialisation holds 7"),
        ("[more.1]", "[talents]\n[more.1]", "talents is read by nothing"),
        ("[more.1]", "[more.dome]", "keyed by an ability id"),
        ("[more.1]", "[more.01]", "keyed by an ability id"),
        ("[more.1]", "[more.2]", "the core lists Long Hymn already"),
        (DOME, "more = 3\n", "more must be a table"),
        (DOME, "[more]\n1 = 3\n", "must be a table"),
        ('name = "Grand Dome"\n', "", "has no name"),
        ('"Grand Dome"', '" "', "name must be a name"),
        ("cooldown_seconds = 240", "cooldown_seconds = 0", "positive number of seconds"),
        ('["Mage/Fire", "Priest/Holy"]', "[]", "held_by must be a list"),
        ('["Mage/Fire", "Priest/Holy"]', '["Mage"]', "held_by must be a list"),
        ('["Mage/Fire", "Priest/Holy"]', '["Mage/Fire", "Mage/Fire"]', "each once"),
    ],
)
def test_a_field_the_lab_cannot_apply_is_refused_by_name(
    tmp_path: Path, old: str, new: str, said: str
) -> None:
    assert old in GOOD

    with pytest.raises(BossDataError, match=said) as refused:
        load(tmp_path, GOOD.replace(old, new, 1))
    assert str(tmp_path / "raid.toml") in str(refused.value)


def test_a_missing_file_is_an_installation_at_fault(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_raid_cooldowns(EXTERNALS, THROUGHPUT, ROLES, tmp_path / "none.toml")
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_raid_cooldowns.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.raid_cooldowns'` |

- [ ] **Step 3: Write the code**

Create `data/lab/raid_cooldowns.toml`:

````toml
# ABOUTME: The raid's cooldowns the core's lists leave out, and what every cooldown of a raid does.
# ABOUTME: Read by src/wowperf/lab/raid_cooldowns.py, for the night page's « Cooldowns de raid ».
#
# - verified: the day the entries were last checked;
# - reduces and heals: each raid cooldown is in one of the two, the core's own included: those
#   data/externals.toml and data/throughput_cooldowns.toml mark `group = true`. The page says how
#   many of the cooldowns pressed at a moment reduce damage;
# - [more], by ability id: a raid cooldown on no list of the core's. `held_by` are the
#   specialisations seen casting it, as "Class/Spec", and `cooldown_seconds` its base cooldown,
#   without talents: one that shortens it makes the page say « en recharge » where it was back, and
#   never « prêt » where it was not.
#
# The ids are those the logs held cast, and the cooldowns the Warcraft Wiki's, both read on
# 2026-12-26 (docs/plans/2026-12-26-lab-raid-cooldowns-design.md, section 3.2). The shortest gaps
# seen between two presses: Anti-Magic Zone 181 s, Darkness 180 s, Aura Mastery 180 s, Vampiric
# Embrace 121 s.
#
# Zephyr (374227) is left out: it covered five players at the median of 313 presses, not the raid.

verified = "2026-12-26"

reduces = [
    31821,   # Aura Mastery
    51052,   # Anti-Magic Zone
    62618,   # Power Word: Barrier
    97462,   # Rallying Cry
    98008,   # Spirit Link Totem
    196718,  # Darkness
]
heals = [
    740,     # Tranquility
    15286,   # Vampiric Embrace
    31884,   # Avenging Wrath
    33891,   # Incarnation: Tree of Life
    64843,   # Divine Hymn
    108280,  # Healing Tide Totem
    114052,  # Ascendance
    115310,  # Revival
    200183,  # Apotheosis
    322118,  # Invoke Yu'lon, the Jade Serpent
    325197,  # Invoke Chi-Ji, the Red Crane
    363534,  # Rewind
    370960,  # Emerald Communion
    388615,  # Restoral
    391528,  # Convoke the Spirits
    472433,  # Evangelism
]

[more.51052]
name = "Anti-Magic Zone"
cooldown_seconds = 240
held_by = ["DeathKnight/Blood", "DeathKnight/Frost", "DeathKnight/Unholy"]

[more.196718]
name = "Darkness"
cooldown_seconds = 300
held_by = ["DemonHunter/Devourer", "DemonHunter/Havoc", "DemonHunter/Vengeance"]

[more.31821]
name = "Aura Mastery"
cooldown_seconds = 180
held_by = ["Paladin/Holy"]

[more.15286]
name = "Vampiric Embrace"
cooldown_seconds = 120
held_by = ["Priest/Shadow"]
````

Create `src/wowperf/lab/raid_cooldowns.py`:

````python
# ABOUTME: The cooldowns that answer for a whole raid, by specialisation, and which reduce damage.
# ABOUTME: The core's own list and data/lab/raid_cooldowns.toml's, which says what each one does.

from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.analysis.spikes import answers_for
from wowperf.domain.base import Frozen
from wowperf.domain.model import Player
from wowperf.domain.season import CooldownAbility, Externals, Roles, ThroughputCooldowns
from wowperf.lab.boss_data import (
    BossDataError,
    check_verified,
    is_whole,
    milliseconds,
    read_document,
    require,
)

RAID_COOLDOWNS_PATH = DATA_DIR / "lab" / "raid_cooldowns.toml"

FIELDS = ("verified", "reduces", "heals", "more")

Held = tuple[tuple[str, tuple[CooldownAbility, ...]], ...]
"""The raid cooldowns of each "Class/Spec" that has some."""


class RaidCooldowns(Frozen):
    """Every raid cooldown, by specialisation. `reduces` are those that reduce damage; the others
    heal."""

    entries: Held = ()
    reduces: frozenset[int] = frozenset()

    def for_spec(self, class_name: str, spec: str) -> tuple[CooldownAbility, ...]:
        """The raid cooldowns a specialisation has, or `()` where it has none."""
        return dict(self.entries).get(f"{class_name}/{spec}", ())


def _core_list(externals: Externals, throughput: ThroughputCooldowns, roles: Roles) -> Held:
    """The core's group cooldowns, held by the rule the heavy moments of a report read."""
    found = []
    for key in sorted({name for name, _ in (*externals.entries, *throughput.entries)}):
        class_name, spec = key.split("/")
        holder = Player(actor_id=0, name="", class_name=class_name, spec=spec, item_level=0)
        held = tuple(
            answer.ability for answer in answers_for([holder], throughput, externals, roles)
        )
        if held:
            found.append((key, held))
    return tuple(found)


def _ids(source: Path, document: dict[str, Any], field: str) -> frozenset[int]:
    ids = document[field]
    if not isinstance(ids, list) or not all(map(is_whole, ids)) or len(set(ids)) != len(ids):
        raise BossDataError(
            f"{source}: {field} must be a list of ability ids, each once, not {ids!r}"
        )
    return frozenset(ids)


def _more(where: str, key: str, table: Any) -> tuple[CooldownAbility, tuple[str, ...]]:
    """One cooldown the core has not, and the specialisations that hold it."""
    if not key.isdecimal() or str(int(key)) != key:
        raise BossDataError(f"{where} must be keyed by an ability id, a whole number")
    if not isinstance(table, dict):
        raise BossDataError(f"{where} must be a table, not {table!r}")
    require(where, table, ("name", "cooldown_seconds", "held_by"))
    name, held_by = table["name"], table["held_by"]
    if not isinstance(name, str) or not name.strip():
        raise BossDataError(f"{where}: name must be a name, not {name!r}")
    if (
        not isinstance(held_by, list)
        or not held_by
        or not all(isinstance(each, str) and len(each.split("/")) == 2 for each in held_by)
        or len(set(held_by)) != len(held_by)
    ):
        raise BossDataError(
            f'{where}: held_by must be a list of "Class/Spec", each once, not {held_by!r}'
        )
    ability = CooldownAbility(
        ability_id=int(key), name=name,
        cooldown_seconds=milliseconds(where, table, "cooldown_seconds") / 1000, group=True,
    )
    return ability, tuple(held_by)


def load_raid_cooldowns(
    externals: Externals, throughput: ThroughputCooldowns, roles: Roles, path: Path | None = None
) -> RaidCooldowns:
    """The core's group cooldowns and those of `path`, or of `RAID_COOLDOWNS_PATH` as it stands at
    the call. The lab ships that file, so its absence is an installation at fault.

    Every cooldown must be said to reduce damage or to heal, so that one the core comes to list
    is refused here until the file says which."""
    source = RAID_COOLDOWNS_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No raid cooldowns at {source}")
    document = read_document(source)
    require(str(source), document, FIELDS)
    check_verified(str(source), document)
    for name in document:
        if name not in FIELDS:
            raise BossDataError(
                f"{source}: {name} is read by nothing; the file holds {', '.join(FIELDS)}"
            )
    more = document["more"]
    if not isinstance(more, dict):
        raise BossDataError(f"{source}: more must be a table, not {more!r}")
    held = dict(_core_list(externals, throughput, roles))
    core = {ability.ability_id: ability.name for each in held.values() for ability in each}
    for key, table in more.items():
        where = f"{source}, [more.{key}]"
        ability, holders = _more(where, key, table)
        if ability.ability_id in core:
            raise BossDataError(f"{where}: the core lists {core[ability.ability_id]} already")
        for holder in holders:
            held[holder] = (*held.get(holder, ()), ability)
    named = {ability.ability_id: ability.name for each in held.values() for ability in each}
    reduces, heals = (_ids(source, document, field) for field in ("reduces", "heals"))
    for ability_id, name in named.items():
        if (ability_id in reduces) == (ability_id in heals):
            raise BossDataError(
                f"{source}: {name} ({ability_id}) must be in reduces or in heals, and in one alone"
            )
    unheld = sorted((reduces | heals) - set(named))
    if unheld:
        raise BossDataError(f"{source}: no specialisation holds {', '.join(map(str, unheld))}")
    return RaidCooldowns(entries=tuple(sorted(held.items())), reduces=reduces)
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,935 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  data/lab/raid_cooldowns.toml \
  src/wowperf/lab/raid_cooldowns.py \
  tests/lab/test_raid_cooldowns.py
```

Commit message:

```
Say which cooldowns answer for a whole raid

The core marks most of them, but leaves out Anti-Magic Zone, Darkness,
Aura Mastery and Vampiric Embrace, which the kills lean on. Adding them
there would change every death card and every report of the core, so
they go in a file of the lab's, which also says what each one does.
```

### Task 2: Find the moments the kills answer, and what we do there

The rules of design §4 and §7, pure: pulls in, one reading out. `read_cooldowns_of` is the only door the next tasks use,
with the few types they draw.

**Files:**
- Create: `src/wowperf/lab/cooldown_moments.py`
- Test (create): `tests/lab/test_cooldown_moments.py`

**Interfaces:**
- Consumes:
  - `CooldownAbility` (`domain/season.py`)
  - `Measure`, `Part`, `PullKey`, `Unit`, `Better` (`lab/measures.py`), `Badge` (`lab/figures.py`)
- Produces:
  - the thresholds `NEAR_MS`, `ANSWERED_PERCENT`, `JOIN_MS`, `MOST_PERCENT`, `LEAST_PULLS`, `BARE_PERCENT`, `BAR_MS`, `BAR_PULLS`, and `COVERED`, the measure's name
  - `Stage(phase_id, turn=1)`, `Press(at_ms, player, ability_id)`, `Absence(from_ms, until_ms)`, `Moment(stage, from_ms, to_ms)`, `State`
  - `Pull(key, reach_ms, stretches, presses, held={}, absences={})`, and `stretches_of(openings, reach_ms, presses) -> dict[Stage, Stretch]`
  - `state_of(pull, moment, player, ability) -> State` and `covered_key(phase_id) -> str`
  - `read_cooldowns_of(ours, night, kills, reduces, phases) -> Reading`, with `moments`, `later`, `charts`, `pressed` and `measures`
  - `MomentReading`, `Spent`, `Bar` and `Chart`, which the view draws

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_cooldown_moments.py`:

````python
# ABOUTME: Tests of the raid cooldowns' rules: moments, who covers them, states and the measure.
# ABOUTME: Pulls are made by hand, in seconds; every edge a threshold draws is tried on both sides.

from collections.abc import Mapping, Sequence

import pytest

from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import (
    BAR_PULLS,
    LEAST_PULLS,
    Absence,
    Bar,
    Moment,
    MomentReading,
    Press,
    Pull,
    Reading,
    Spent,
    Stage,
    State,
    Stretch,
    moments_of,
    presses_in,
    reached,
    read_cooldowns_of,
    state_of,
    stretches_of,
)
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Part, Unit

HYMN = CooldownAbility(ability_id=1, name="Long Hymn", cooldown_seconds=120)
DOME = CooldownAbility(ability_id=2, name="Grand Dome", cooldown_seconds=60, charges=2)
HOLDER, OTHER = 11, 12
ONE = Stage(1)

At = tuple[float, int, int]
"""A press: when, in seconds, by whom, and of what."""


def pull(
    n: int,
    lost_s: float,
    *pressed: float | At,
    code: str = "n1",
    opens: Sequence[tuple[int, float]] = ((1, 0),),
    held: Mapping[int, tuple[CooldownAbility, ...]] | None = None,
    absences: Mapping[int, tuple[Absence, ...]] | None = None,
) -> Pull:
    """A pull lost at `lost_s`, in phase 1 all along unless `opens` says. A press given by its
    moment alone is the holder's, of the first cooldown."""
    presses = tuple(
        Press(round(1_000 * at), who, what) for at, who, what in (
            each if isinstance(each, tuple) else (each, HOLDER, 1) for each in pressed
        )
    )
    reach_ms = round(1_000 * lost_s)
    return Pull(
        key=(code, n), reach_ms=reach_ms, presses=presses,
        stretches=stretches_of(
            [(phase, round(1_000 * at)) for phase, at in opens], reach_ms, presses
        ),
        held=held or {}, absences=absences or {},
    )


def kills(*pressed: Sequence[float], lasts: float = 300) -> list[Pull]:
    """A kill for each of these lists of moments."""
    return [pull(n, lasts, *each, code=f"k{n}") for n, each in enumerate(pressed)]


def seconds(moments: Sequence[Moment]) -> list[tuple[float, float]]:
    return [(each.from_ms / 1_000, each.to_ms / 1_000) for each in moments]


def read(
    ours: Sequence[Pull], theirs: Sequence[Pull], reduces: frozenset[int] = frozenset()
) -> Reading:
    return read_cooldowns_of(ours, "n1", theirs, reduces, {1: "P1", 2: "P2"})


def only(reading: Reading) -> MomentReading:
    [moment] = reading.moments
    return moment


def test_a_second_is_answered_from_two_kills_in_five() -> None:
    # Ten kills: four press at 100 s, one more at 107 s. Then three, and two more.
    four, three = [[100.0]] * 4 + [[107.0]], [[100.0]] * 3 + [[107.0]] * 2
    none: list[list[float]] = [[]] * 5

    assert seconds(moments_of(kills(*four, *none))) == [(95, 105)]
    # Three in ten is short: only the seconds both reach have five.
    assert seconds(moments_of(kills(*three, *none))) == [(102, 105)]


def test_a_moment_is_kept_where_half_of_the_kills_press_in_it() -> None:
    four = [[100.0]] * 4

    assert seconds(moments_of(kills(*four, [110.0], *[[]] * 5))) == [(95, 105)]
    # A tenth of a second later, the fifth is out of the moment, and four in ten do not make one.
    assert moments_of(kills(*four, [110.1], *[[]] * 5)) == []
    # Nor do forty-nine in ninety-nine, which one more of them would make.
    assert moments_of(kills(*[[10.0]] * 49, *[[]] * 50, lasts=20)) == []
    assert len(moments_of(kills(*[[10.0]] * 50, *[[]] * 49, lasts=20))) == 1


@pytest.mark.parametrize(
    ("second", "found"),
    [(118.0, [(95, 123)]), (119.0, [(95, 105), (114, 124)])],
    ids=["eight seconds apart", "nine"],
)
def test_answered_seconds_close_to_each_other_are_one_moment(
    second: float, found: list[tuple[float, float]]
) -> None:
    assert seconds(moments_of(kills([100.0, second], [100.0, second]))) == found


def test_a_moment_ends_where_fewer_than_half_of_the_kills_are_still_in_the_phase() -> None:
    def leaving(count: int) -> list[Pull]:
        """Four kills that press at 150 s, `count` of them in their second phase since 100 s."""
        return [
            pull(n, 300, 150, code=f"k{n}", opens=((1, 0), (2, 100 if n < count else 250)))
            for n in range(4)
        ]

    assert Moment(ONE, 145_000, 155_000) in moments_of(leaving(2))
    assert [each for each in moments_of(leaving(3)) if each.stage == ONE] == []


def test_a_second_is_asked_of_the_kills_still_in_the_phase_alone() -> None:
    """All ten press at 100 s. Four leave at 104 s, and three of the six left press again: half
    of those still there, and less than a third of them all."""
    theirs = [
        pull(n, 300, 100, *([112] if n >= 7 else []), code=f"k{n}",
             opens=((1, 0), (2, 104)) if n < 4 else ((1, 0),))
        for n in range(10)
    ]

    assert seconds(moments_of(theirs)) == [(95, 117)]


def test_a_phase_that_few_kills_reach_has_no_moment() -> None:
    def reaching(count: int) -> list[Pull]:
        return [
            pull(n, 300, 150, code=f"k{n}", opens=((1, 0), (2, 100)) if n < count else ((1, 0),))
            for n in range(4)
        ]

    assert Stage(2) in {each.stage for each in moments_of(reaching(2))}
    assert Stage(2) not in {each.stage for each in moments_of(reaching(1))}


def test_each_visit_to_a_phase_is_a_stage_of_its_own_with_its_own_clock() -> None:
    presses = [Press(at, HOLDER, 1) for at in (99_999, 100_000, 160_000, 200_000)]

    assert stretches_of([(1, 0), (2, 100_000), (1, 150_000), (2, 200_000)], 200_000, presses) == {
        Stage(1): Stretch(0, 100_000, (Press(99_999, HOLDER, 1),)),
        Stage(2): Stretch(100_000, 150_000, (Press(0, HOLDER, 1),)),
        # The last opened as the pull was lost: it is no stage, nor is a press then read.
        Stage(1, 2): Stretch(150_000, 200_000, (Press(10_000, HOLDER, 1),)),
    }


def test_a_pull_with_no_phase_is_one_stage() -> None:
    press = Press(5_000, HOLDER, 1)

    assert stretches_of([], 10_000, [press]) == {Stage(None): Stretch(0, 10_000, (press,))}


@pytest.mark.parametrize(
    ("at", "is_in"), [(94.9, False), (95.0, True), (125.0, True), (125.1, False)]
)
def test_a_press_is_in_a_moment_from_five_seconds_before_to_five_after(
    at: float, is_in: bool
) -> None:
    stretch = pull(1, 300, at).stretches[ONE]

    assert bool(presses_in(stretch, Moment(ONE, 100_000, 120_000))) is is_in


def test_a_pull_counts_for_a_moment_when_it_is_still_going_as_it_opens() -> None:
    moment = Moment(ONE, 100_000, 120_000)

    assert not reached(pull(1, 100), moment)
    assert reached(pull(1, 100.001), moment)
    # Nor does one that left the phase before, or never was in it.
    assert not reached(pull(1, 300, opens=((1, 0), (2, 90))), moment)
    assert not reached(pull(1, 300, opens=((2, 0),)), moment)


def test_the_kills_are_read_at_the_moment_each_of_our_pulls_was_lost() -> None:
    theirs = kills([100.0], [100.0], [100.0], [100.0, 104.0])
    found = only(read([pull(1, 100), pull(2, 102, 97), pull(3, 200, 101)], theirs))

    assert found.moment == Moment(ONE, 95_000, 105_000)
    assert (found.pulls, found.covered) == (3, 2)
    # Before 100 s none had pressed; at 102 s all four had, once; by 200 s one had twice.
    assert found.kills_share == pytest.approx(100 * 8 / 12)
    assert found.kills_spent.presses == pytest.approx(9 / 12)
    # That one kill pressed the same cooldown twice counts it once.
    assert found.kills_press == {1: pytest.approx(100 * 8 / 12)}


def test_a_pull_gone_to_the_next_phase_asks_what_the_kills_had_pressed_by_its_loss() -> None:
    """It left the phase at 98 s, before the kills press, and was lost long after."""
    left = pull(1, 200, opens=((1, 0), (2, 98)))

    assert only(read([left], kills([100.0], [100.0], [100.0]))).kills_share == 100


def test_a_kill_that_left_the_phase_before_a_moment_does_not_cover_it() -> None:
    early = pull(9, 300, code="k9", opens=((1, 0), (2, 90)))

    found = only(read([pull(1, 200)], [early, *kills([100.0], [100.0], [100.0])]))

    assert found.kills_share == 75


def test_what_reduces_damage_is_counted_apart() -> None:
    theirs = [
        pull(n, 300, 100, (101, OTHER, 2), 102, code=f"k{n}") for n in range(3)
    ]
    ours = [pull(1, 200, (100, OTHER, 2), 100), pull(2, 200, 100)]

    found = only(read(ours, theirs, frozenset({2})))

    assert found.spent == Spent(presses=1.5, reducing=0.5)
    assert found.kills_spent == Spent(presses=3, reducing=1)


@pytest.mark.parametrize(
    ("covering", "pulls", "is_bare"),
    [(4, 10, True), (5, 10, False), (0, LEAST_PULLS, True), (0, LEAST_PULLS - 1, False)],
)
def test_a_moment_is_marked_under_half_of_the_kills_share_and_from_five_pulls(
    covering: int, pulls: int, is_bare: bool
) -> None:
    ours = [pull(n, 200, *([100] if n < covering else [])) for n in range(pulls)]

    found = only(read(ours, kills([100.0], [100.0], [100.0])))

    assert (found.kills_share, found.covered, found.is_bare) == (100, covering, is_bare)


MOMENT = Moment(ONE, 200_000, 220_000)


@pytest.mark.parametrize(
    ("ability", "pressed", "absences", "state"),
    [
        (HYMN, (), (), State.READY),
        # Its base cooldown over as the moment opens, and a millisecond short of it.
        (HYMN, (80.0,), (), State.READY),
        (HYMN, (80.001,), (), State.RECHARGING),
        # The second charge is there until it is pressed too.
        (DOME, (150.0,), (), State.READY),
        (DOME, (150.0, 160.0), (), State.RECHARGING),
        (HYMN, (195.0,), (), State.PRESSED),
        (HYMN, (225.0,), (), State.PRESSED),
        # Pressed later in the pull: it was there all the moment through.
        (HYMN, (225.001,), (), State.READY),
        (HYMN, (), (Absence(200_000, None),), State.DEAD),
        (HYMN, (), (Absence(150_000, 200_001),), State.DEAD),
        # Back as it opens, or dead only later.
        (HYMN, (), (Absence(150_000, 200_000),), State.READY),
        (HYMN, (), (Absence(200_001, None),), State.READY),
        # What was pressed counts before a death, and a death before what was left.
        (HYMN, (196.0,), (Absence(198_000, None),), State.PRESSED),
        (HYMN, (150.0,), (Absence(160_000, None),), State.DEAD),
    ],
)
def test_a_cooldown_is_in_one_state_at_a_moment(
    ability: CooldownAbility, pressed: tuple[float, ...], absences: tuple[Absence, ...],
    state: State,
) -> None:
    mine = pull(
        1, 300, *((at, HOLDER, ability.ability_id) for at in pressed), (199, OTHER, 1),
        (199, OTHER, 2), absences={HOLDER: absences},
    )

    assert state_of(mine, MOMENT, HOLDER, ability) == state


def test_a_state_is_read_from_the_pull_s_start_in_a_later_phase_too() -> None:
    """The moment opens 20 s into the second phase, 120 s into the pull."""
    mine = pull(1, 300, 1, opens=((1, 0), (2, 100)))

    assert state_of(mine, Moment(Stage(2), 20_000, 30_000), HOLDER, HYMN) == State.RECHARGING
    assert state_of(mine, Moment(Stage(2), 21_000, 30_000), HOLDER, HYMN) == State.READY


def test_only_the_cooldowns_pressed_that_night_have_states() -> None:
    held = {HOLDER: (HYMN, DOME), OTHER: (HYMN,)}
    ours = [
        pull(1, 200, 100, held=held), pull(2, 200, held=held), pull(3, 90, 10, held=held),
        # The night before, the other player pressed theirs, and the holder their second.
        pull(1, 200, (100, OTHER, 1), (100, HOLDER, 2), code="n0", held=held),
    ]

    found = read(ours, kills([100.0], [100.0], [100.0]))

    assert only(found).states == {(HOLDER, 1): {State.PRESSED: 1, State.READY: 1}}
    assert found.pressed == {(HOLDER, 1): 2}


def test_the_measure_counts_the_moments_covered_out_of_those_reached() -> None:
    theirs = kills([100.0, 150.0], [100.0, 150.0], [100.0])
    ours = [
        pull(1, 200, 100, 150), pull(2, 200, 100), pull(3, 120), pull(4, 50, 10),
        pull(1, 120, 100, code="n0"),
    ]

    [measure] = read(ours, theirs).measures

    assert (measure.key, measure.label) == ("covered.1", "Moments couverts en P1")
    assert (measure.unit, measure.better, measure.badge, measure.against_kills) == (
        Unit.PERCENT, Better.HIGHER, Badge.DERIVED, True
    )
    assert measure.parts == {
        ("n1", 1): Part(2, 2), ("n1", 2): Part(1, 2), ("n1", 3): Part(0, 1),
        # The night before is read at this night's moments. The fourth pull reached none.
        ("n0", 1): Part(1, 1),
        # Three of our pulls ask for the first moment and two for the second.
        ("k0", 0): Part(5, 5), ("k1", 1): Part(5, 5), ("k2", 2): Part(3, 5),
    }


def test_each_phase_with_a_moment_we_reached_has_its_measure() -> None:
    opens = ((1, 0), (2, 100))
    theirs = [pull(n, 300, 50, 150, 290, code=f"k{n}", opens=opens) for n in range(3)]

    found = read([pull(1, 160, 50, opens=opens)], theirs)

    assert [each.key for each in found.measures] == ["covered.1", "covered.2"]
    assert [each.label for each in found.measures] == [
        "Moments couverts en P1", "Moments couverts en P2"
    ]
    assert [each.parts["n1", 1] for each in found.measures] == [Part(1, 1), Part(0, 1)]
    # The third, at 290 s, is one that no pull of ours has seen yet.
    assert (len(found.moments), found.later) == (2, 1)


def test_a_boss_that_names_no_phase_has_one_measure_for_the_pull() -> None:
    theirs = [pull(n, 300, 100, code=f"k{n}", opens=()) for n in range(3)]

    [measure] = read([pull(1, 200, opens=())], theirs).measures

    assert (measure.key, measure.label) == ("covered", "Moments couverts")


def test_a_phase_opens_at_the_median_moment_it_does_in_the_kills() -> None:
    theirs = [
        pull(n, 300, at + 20, code=f"k{n}", opens=((1, 0), (2, at)))
        for n, at in enumerate((90, 100, 120))
    ]

    found = read([pull(1, 200, opens=((1, 0), (2, 150)))], theirs)

    assert [(each.stage, each.opens_ms) for each in found.charts] == [(Stage(2), 100_000)]
    assert only(found).opens_ms == 100_000


def test_with_no_kill_there_are_our_bars_and_no_moment() -> None:
    found = read([pull(n, 12, 3, 7, held={HOLDER: (HYMN,)}) for n in range(3)], [])

    assert (found.moments, found.later, found.measures) == ((), 0, ())
    [chart] = found.charts
    assert (chart.opens_ms, chart.length_ms, chart.kills) == (0, 15_000, ())
    assert chart.ours == (Bar(0, 3, {1: 3}), Bar(5_000, 3, {1: 3}), Bar(10_000, 3, {}))
    assert found.pressed == {(HOLDER, 1): 6}


def test_a_bar_needs_three_pulls_still_going_as_it_opens() -> None:
    long = [pull(n, 11, 4.999, 5) for n in range(BAR_PULLS - 1)]

    [chart] = read([*long, pull(9, 10)], []).charts

    # The third is lost as the third bar would open.
    assert chart.ours == (Bar(0, 3, {1: 2}), Bar(5_000, 3, {1: 2}))
    assert read([*long, pull(9, 5)], []).charts[0].length_ms == 5_000
    assert read(long, []).charts == ()


def test_a_time_line_goes_to_the_last_moment_we_reached_and_the_kills_stop_there() -> None:
    """One pull of ours is still there at the moment: too few for a bar, enough for the line."""
    found = read([pull(1, 101)], kills([100.0], [100.0], [100.0]))

    [chart] = found.charts
    # The moment ends at 105 s, and a press five seconds after it is still in it.
    assert (chart.length_ms, chart.ours) == (110_000, ())
    assert chart.kills[-1].from_ms == 105_000
    assert [bar.from_ms for bar in chart.kills if bar.pressed] == [100_000]
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_cooldown_moments.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.cooldown_moments'` |

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/cooldown_moments.py`:

````python
# ABOUTME: The moments the kills answer with a raid cooldown, and what our pulls do at each of them.
# ABOUTME: Pure: where a moment is, who covers it, what each of ours was doing, and the measure.

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit

SECOND_MS = 1_000

NEAR_MS = 5_000
"""A press this close to a second answers it, and this close to a moment is in it (design
`2026-12-26-lab-raid-cooldowns-design.md` section 4.1)."""

ANSWERED_PERCENT = 40
"""A second is answered when this share of the kills still in the phase press near it."""

JOIN_MS = 8_000
"""Answered seconds at most this far apart are one moment."""

MOST_PERCENT = 50
"""A moment is one most kills share: at least this share of those near us reached its phase, of
those as many are still in it, and as many press in the moment."""

LEAST_PULLS = 5
"""A moment is marked where at least this many of our pulls reached it."""

BARE_PERCENT = 50
"""And where the share of them that covers it is under this share of the kills'."""

BAR_MS = 5_000
"""How long one bar of the time line lasts."""

BAR_PULLS = 3
"""A bar needs this many pulls still in the phase as it opens."""

COVERED = "covered"
"""The key of the measure, followed by its phase: `covered.1`."""


class Stage(NamedTuple):
    """A phase, and the how many-th time the pull is in it: a pull may come back to one, and its
    clock starts afresh. A boss that names no phase has one stage, the whole pull."""

    phase_id: int | None
    turn: int = 1


class Press(NamedTuple):
    """One raid cooldown pressed."""

    at_ms: int
    player: int
    ability_id: int


class Stretch(NamedTuple):
    """A pull's time in one stage, up to its loss, from the pull's start. The `presses` in it are
    timed from its opening."""

    opened_ms: int
    closed_ms: int
    presses: tuple[Press, ...]

    @property
    def lasted_ms(self) -> int:
        return self.closed_ms - self.opened_ms


class Absence(NamedTuple):
    """A time a player was dead: until their first cast after it, or None where there is none."""

    from_ms: int
    until_ms: int | None


class Pull(Frozen):
    """One pull, ours or a kill, up to its loss. `presses` are in time order from the pull's
    start. `held` and `absences` are read for our own players alone."""

    key: PullKey
    reach_ms: int
    stretches: Mapping[Stage, Stretch]
    presses: tuple[Press, ...]
    held: Mapping[int, tuple[CooldownAbility, ...]] = {}
    absences: Mapping[int, tuple[Absence, ...]] = {}


class Moment(NamedTuple):
    """Where most kills press, from the opening of its stage."""

    stage: Stage
    from_ms: int
    to_ms: int


class State(StrEnum):
    """What one cooldown was doing at a moment, in the order the states are tried."""

    PRESSED = "pressed"
    DEAD = "dead"
    READY = "ready"
    RECHARGING = "recharging"


class Spent(NamedTuple):
    """What a pull spends at a moment, on average: every cooldown, and those that reduce damage."""

    presses: float
    reducing: float


class Bar(NamedTuple):
    """What was pressed in a few seconds of a stage: how often each cooldown was, over the pulls
    still in it."""

    from_ms: int
    pulls: int
    pressed: Mapping[int, int]


class Chart(Frozen):
    """One stage's time line, `length_ms` long. `opens_ms` is the median moment it opens, over the
    kills near us, or over our own pulls where no kill reached it."""

    stage: Stage
    opens_ms: int
    length_ms: int
    kills: tuple[Bar, ...]
    ours: tuple[Bar, ...]


class MomentReading(Frozen):
    """One moment on one night of ours. `covered` of the `pulls` that reached it pressed in it.
    Every figure of the kills is read at the moments those pulls were lost: `kills_share` and
    `kills_press`, by cooldown, are in percent of the kills. `states` counts the pulls each of our
    cooldowns was in each state at, by player and ability."""

    moment: Moment
    opens_ms: int
    pulls: int
    covered: int
    spent: Spent
    kills_share: float
    kills_spent: Spent
    kills_press: Mapping[int, float]
    is_bare: bool
    states: Mapping[tuple[int, int], Mapping[State, int]]


class Reading(Frozen):
    """The raid's cooldowns on one night. `later` counts the moments of the kills that none of its
    pulls reached, and `pressed` how often each of our cooldowns was pressed all night."""

    moments: tuple[MomentReading, ...]
    later: int
    charts: tuple[Chart, ...]
    pressed: Mapping[tuple[int, int], int]
    measures: tuple[Measure, ...]


def stretches_of(
    openings: Sequence[tuple[int, int]], reach_ms: int, presses: Sequence[Press]
) -> dict[Stage, Stretch]:
    """A pull cut at its phases' `openings`, each a phase and when it opened, in time order. One
    that opened no earlier than the loss is none. A pull with no phase is one stretch."""
    opened: list[tuple[Stage, int]] = []
    turns: Counter[int] = Counter()
    for phase_id, at_ms in openings:
        if at_ms < reach_ms:
            turns[phase_id] += 1
            opened.append((Stage(phase_id, turns[phase_id]), at_ms))
    if not openings:
        opened = [(Stage(None), 0)]
    closings = [at_ms for _, at_ms in opened[1:]] + [reach_ms]
    return {
        stage: Stretch(
            opened_ms, closed_ms,
            tuple(
                press._replace(at_ms=press.at_ms - opened_ms)
                for press in presses if opened_ms <= press.at_ms < closed_ms
            ),
        )
        for (stage, opened_ms), closed_ms in zip(opened, closings, strict=True)
    }


def _in_order(pulls: Iterable[Pull]) -> dict[Stage, list[Pull]]:
    """The pulls that reached each stage, the stages by the median moment they open."""
    found: dict[Stage, list[Pull]] = defaultdict(list)
    for pull in pulls:
        for stage in pull.stretches:
            found[stage].append(pull)
    return dict(sorted(found.items(), key=lambda each: (_opens(each[1], each[0]), str(each[0]))))


def _opens(pulls: Sequence[Pull], stage: Stage) -> int:
    return round(median(pull.stretches[stage].opened_ms for pull in pulls))


def _is_most(part: int, whole: int) -> bool:
    return 100 * part >= MOST_PERCENT * whole


def _answered(kills: Sequence[Stretch]) -> list[int]:
    """The moments of a stage, a second apart, that enough of the kills still in it press near."""
    found = []
    for at_ms in range(0, max(kill.lasted_ms for kill in kills) + 1, SECOND_MS):
        still = [kill for kill in kills if kill.lasted_ms >= at_ms]
        if not _is_most(len(still), len(kills)):
            break
        near = sum(
            any(abs(press.at_ms - at_ms) <= NEAR_MS for press in kill.presses) for kill in still
        )
        if 100 * near >= ANSWERED_PERCENT * len(still):
            found.append(at_ms)
    return found


def presses_in(stretch: Stretch, moment: Moment, until_ms: int | None = None) -> list[Press]:
    """What was pressed in a moment, a few seconds either side of it included, before `until_ms`
    into its stage."""
    return [
        press for press in stretch.presses
        if moment.from_ms - NEAR_MS <= press.at_ms <= moment.to_ms + NEAR_MS
        and (until_ms is None or press.at_ms < until_ms)
    ]


def moments_of(kills: Sequence[Pull]) -> list[Moment]:
    """The moments most of the kills answer with a raid cooldown, in the order of the fight."""
    found = []
    for stage, reached in _in_order(kills).items():
        if not _is_most(len(reached), len(kills)):
            continue
        stretches = [kill.stretches[stage] for kill in reached]
        runs: list[list[int]] = []
        for at_ms in _answered(stretches):
            if runs and at_ms - runs[-1][-1] <= JOIN_MS:
                runs[-1].append(at_ms)
            else:
                runs.append([at_ms])
        for run in runs:
            moment = Moment(stage, run[0], run[-1])
            if _is_most(sum(bool(presses_in(each, moment)) for each in stretches), len(stretches)):
                found.append(moment)
    return found


def reached(pull: Pull, moment: Moment) -> bool:
    """Whether a pull was still going, in the moment's stage, as the moment opened."""
    stretch = pull.stretches.get(moment.stage)
    return stretch is not None and stretch.lasted_ms > moment.from_ms


def lost_after(pull: Pull, moment: Moment) -> int:
    """How long after its stage opened a pull was lost, which may be in a later one."""
    return pull.reach_ms - pull.stretches[moment.stage].opened_ms


def state_of(pull: Pull, moment: Moment, player: int, ability: CooldownAbility) -> State:
    """What a player's cooldown was doing at a moment. One not pressed yet in the pull is ready:
    the game gives these cooldowns back between two pulls (design section 4.3)."""
    stretch = pull.stretches[moment.stage]
    if any(
        (press.player, press.ability_id) == (player, ability.ability_id)
        for press in presses_in(stretch, moment)
    ):
        return State.PRESSED
    opens_ms = stretch.opened_ms + moment.from_ms
    if any(
        out.from_ms <= opens_ms and (out.until_ms is None or out.until_ms > opens_ms)
        for out in pull.absences.get(player, ())
    ):
        return State.DEAD
    recent = [
        press for press in pull.presses
        if (press.player, press.ability_id) == (player, ability.ability_id)
        and opens_ms - 1_000 * ability.cooldown_seconds < press.at_ms <= opens_ms
    ]
    return State.READY if len(recent) < ability.charges else State.RECHARGING


def _spent(pressed: Collection[Sequence[Press]], reduces: Collection[int]) -> Spent:
    return Spent(
        presses=sum(map(len, pressed)) / len(pressed),
        reducing=sum(
            press.ability_id in reduces for each in pressed for press in each
        ) / len(pressed),
    )


class _AtOurLosses(NamedTuple):
    """What each kill that reached a moment's stage had pressed in it as each of our pulls was
    lost, those of our pulls that reached the moment."""

    by_kill: Mapping[PullKey, Sequence[Sequence[Press]]]

    @property
    def every(self) -> list[Sequence[Press]]:
        return [pressed for each in self.by_kill.values() for pressed in each]


def _at_our_losses(
    moment: Moment, ours: Sequence[Pull], kills: Sequence[Pull]
) -> _AtOurLosses:
    losses = [lost_after(pull, moment) for pull in ours]
    return _AtOurLosses({
        kill.key: [presses_in(kill.stretches[moment.stage], moment, loss) for loss in losses]
        for kill in kills if moment.stage in kill.stretches
    })


def _read_moment(
    moment: Moment, ours: Sequence[Pull], theirs: _AtOurLosses, opens_ms: int,
    owned: Collection[tuple[int, int]], reduces: Collection[int],
) -> MomentReading:
    """`ours` are the night's pulls that reached the moment, at least one."""
    pressed = [presses_in(pull.stretches[moment.stage], moment) for pull in ours]
    covered = sum(map(bool, pressed))
    every = theirs.every
    share = 100 * sum(map(bool, every)) / len(every)
    favourites = Counter(
        ability_id for each in every for ability_id in {press.ability_id for press in each}
    )
    states: dict[tuple[int, int], Counter[State]] = defaultdict(Counter)
    for pull in ours:
        for player, abilities in pull.held.items():
            for ability in abilities:
                if (player, ability.ability_id) in owned:
                    states[player, ability.ability_id][
                        state_of(pull, moment, player, ability)
                    ] += 1
    return MomentReading(
        moment=moment, opens_ms=opens_ms, pulls=len(ours), covered=covered,
        spent=_spent(pressed, reduces),
        kills_share=share, kills_spent=_spent(every, reduces),
        kills_press={
            ability_id: 100 * times / len(every) for ability_id, times in favourites.items()
        },
        is_bare=(
            len(ours) >= LEAST_PULLS and 100 * covered / len(ours) < BARE_PERCENT * share / 100
        ),
        states=states,
    )


def _bars(pulls: Sequence[Pull], stage: Stage) -> list[Bar]:
    """A stage's bars, up to the last with enough pulls still in it."""
    stretches = [pull.stretches[stage] for pull in pulls if stage in pull.stretches]
    found = []
    for from_ms in range(0, max((each.lasted_ms for each in stretches), default=0), BAR_MS):
        still = [each for each in stretches if each.lasted_ms > from_ms]
        if len(still) < BAR_PULLS:
            break
        found.append(
            Bar(
                from_ms, len(still),
                Counter(
                    press.ability_id for each in still for press in each.presses
                    if from_ms <= press.at_ms < from_ms + BAR_MS
                ),
            )
        )
    return found


def _charts(
    tonight: Sequence[Pull], kills: Sequence[Pull], moments: Sequence[Moment]
) -> list[Chart]:
    """A time line for each stage enough of our pulls reached, or one of them reached a moment of.
    It ends with our own bars, or with the last of those moments."""
    theirs = _in_order(kills)
    found = []
    for stage, pulls in _in_order(tonight).items():
        ours = _bars(tonight, stage)
        ends = [
            *(bar.from_ms + BAR_MS for bar in ours),
            *(moment.to_ms + NEAR_MS for moment in moments if moment.stage == stage),
        ]
        if not ends:
            continue
        length_ms = -(-max(ends) // BAR_MS) * BAR_MS
        found.append(
            Chart(
                stage=stage, opens_ms=_opens(theirs.get(stage, pulls), stage),
                length_ms=length_ms,
                kills=tuple(bar for bar in _bars(kills, stage) if bar.from_ms < length_ms),
                ours=tuple(ours),
            )
        )
    return found


def covered_key(phase_id: int | None) -> str:
    """The key of a phase's measure: `covered.1`, or `covered` on a boss that names no phase."""
    return COVERED if phase_id is None else f"{COVERED}.{phase_id}"


def _measure(
    phase_id: int | None, name: str | None, moments: Sequence[Moment], ours: Sequence[Pull],
    theirs: Mapping[Moment, _AtOurLosses],
) -> Measure:
    """The share of a phase's moments that our pulls cover, of those each reached, on every night
    compared; the kills are asked as many times as tonight's pulls were."""
    parts: dict[PullKey, Part] = {}
    for pull in ours:
        met = [moment for moment in moments if reached(pull, moment)]
        if met:
            parts[pull.key] = Part(
                sum(bool(presses_in(pull.stretches[each.stage], each)) for each in met), len(met)
            )
    asked: dict[PullKey, list[Sequence[Press]]] = defaultdict(list)
    for moment in moments:
        for key, pressed in theirs[moment].by_kill.items():
            asked[key] += pressed
    parts |= {key: Part(sum(map(bool, pressed)), len(pressed)) for key, pressed in asked.items()}
    return Measure(
        key=covered_key(phase_id),
        label="Moments couverts" if phase_id is None else f"Moments couverts en {name}",
        unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED, parts=parts,
        against_kills=True,
    )


def read_cooldowns_of(
    ours: Sequence[Pull], night: str, kills: Sequence[Pull], reduces: Collection[int],
    phases: Mapping[int, str],
) -> Reading:
    """The raid's cooldowns on `night`, one of our reports, beside the kills near it. `ours` are
    the pulls of every night compared, `reduces` the cooldowns that reduce damage, and `phases`
    what the raid calls each phase. Every night is read at the moments found beside this one."""
    tonight = [pull for pull in ours if pull.key[0] == night]
    pressed = Counter(
        (press.player, press.ability_id) for pull in tonight for press in pull.presses
    )
    every = moments_of(kills)
    moments = [each for each in every if any(reached(pull, each) for pull in tonight)]
    there = {each: [pull for pull in tonight if reached(pull, each)] for each in moments}
    theirs = {each: _at_our_losses(each, there[each], kills) for each in moments}
    by_stage = _in_order(kills)
    phase_ids = dict.fromkeys(each.stage.phase_id for each in moments)
    return Reading(
        moments=tuple(
            _read_moment(
                each, there[each], theirs[each], _opens(by_stage[each.stage], each.stage),
                pressed, reduces,
            )
            for each in moments
        ),
        later=len(every) - len(moments),
        charts=tuple(_charts(tonight, kills, moments)),
        pressed=pressed,
        measures=tuple(
            _measure(
                phase_id, None if phase_id is None else phases.get(phase_id, "phase inconnue"),
                [each for each in moments if each.stage.phase_id == phase_id], ours, theirs,
            )
            for phase_id in phase_ids
        ),
    )
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,980 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/cooldown_moments.py \
  tests/lab/test_cooldown_moments.py
```

Commit message:

```
Find the moments the kills answer with a raid cooldown

A kill lasts longer than our pulls, and a pull lost in the middle of a
moment had less time to press. So the kills are asked, for each of our
pulls, what they had pressed by the instant at which it was lost: a
first count without that gave 88 % where this gives 69.
```

### Task 3: Read a night's raid cooldowns

Every row it needs is already stored, for our pulls and the kills alike. A press counts when its player has that
cooldown in what they played: Avenging Wrath answers for the raid when a healer presses it, and for nobody otherwise.
Splitting a measure's pulls between our nights and the kills was the peaks' alone: it moves to `night_measures.py`.

**Files:**
- Create: `src/wowperf/lab/cooldown_rows.py`
- Modify: `src/wowperf/lab/night_measures.py`, `src/wowperf/lab/peak_rows.py`
- Test (create): `tests/lab/test_cooldown_rows.py`

**Interfaces:**
- Consumes:
  - Task 1's `RaidCooldowns`, and Task 2
  - `kills_near` (`level.py`), `COMPARED_PULLS`, `compared_scope` (`night_measures.py`), `Player` (`death_tools.py`), as they are
- Produces:
  - `read_apart(measure, nights) -> Reading` (`night_measures.py`)
  - `read_pulls(con, measures, near, listed) -> tuple[list[Pull], list[Pull]]`, ours then the kills
  - `read_cooldowns(con, measures, listed, phases) -> NightCooldowns`, with `night`, `kills`, `reading`, `players`, `names`, `cooldowns`, `reduces` and `icons`
  - `with_cooldowns(measures, cooldowns) -> NightMeasures`: the measure of each phase, last

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_cooldown_rows.py`:

````python
# ABOUTME: Reading a night's raid cooldowns from a lab database: presses, phases, deaths, players.
# ABOUTME: Rows are written straight in; other guilds' kills are read, and no one in them named.

from collections.abc import Iterator
from itertools import count
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import (
    ENCOUNTER,
    PULL_MS,
    ability,
    fight,
    player,
    put,
    reach,
    reference,
    window,
)
from tests.lab.test_night_measures import DAY, reading
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import Absence, Moment, Press, Pull, Stage, State
from wowperf.lab.cooldown_rows import NightCooldowns, read_cooldowns, read_pulls, with_cooldowns
from wowperf.lab.database import Connection
from wowperf.lab.measures import NightMeasures
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.raid_cooldowns import RaidCooldowns
from wowperf.lab.store import connect

HYMN = CooldownAbility(ability_id=1, name="Long Hymn", cooldown_seconds=120, group=True)
QUICK_HYMN = HYMN.model_copy(update={"cooldown_seconds": 90})
DOME = CooldownAbility(ability_id=2, name="Grand Dome", cooldown_seconds=240, group=True)
LISTED = RaidCooldowns(
    entries=(
        ("Mage/Frost", (DOME,)), ("Priest/Discipline", (QUICK_HYMN,)), ("Priest/Holy", (HYMN,)),
    ),
    reduces=frozenset({2}),
)
PRIEST, MAGE, ROGUE = 11, 12, 13
SEQ = count()


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def pull(
    con: Connection, code: str, n: int, *names: str, day: int = 1, reach_ms: int = 160_000,
    phased: bool = True, **changes: Any,
) -> None:
    """A pull lost at 160 s, in Stage Two since 100 s, of a priest, a mage and a rogue."""
    put(con, "fights", fight(n, report_code=code, report_start_ms=DAY * day, **changes))
    put(con, "pull_reach", reach(n, "lost", reach_ms, 2, report_code=code))
    if phased:
        put(
            con, "phase_windows",
            window(n, 0, 1, 0, 100_000, report_code=code),
            window(n, 1, 2, 100_000, 240_000, report_code=code),
        )
    specs = (("Priest", "Holy"), ("Mage", "Frost"), ("Rogue", "Outlaw"))
    put(con, "players", *(
        player(n, 11 + at, name, report_code=code, class_name=specs[at][0], spec=specs[at][1])
        for at, name in enumerate(names)
    ))


def our_night(con: Connection, code: str = "n1", pulls: int = 2, day: int = 1) -> None:
    for n in range(1, pulls + 1):
        pull(con, code, n, "Emberkin", "Stonewake", "Bríala", day=day)


def their_kills(con: Connection, *codes: str) -> None:
    """Kills that all press their hymn 50 s in."""
    for index, code in enumerate(codes):
        pull(con, code, 1, "Кириллица", side="others", kill=True, reach_ms=240_000)
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
        casts(con, code, 1, PRIEST, HYMN.ability_id, 50_000)


def casts(
    con: Connection, code: str, n: int, who: int, what: int, *at_ms: int, kind: str = "cast"
) -> None:
    put(con, "casts", *(
        {
            "report_code": code, "fight_id": n, "seq": next(SEQ), "ts": n * PULL_MS + at,
            "event_type": kind, "source_id": who, "ability_id": what,
        }
        for at in at_ms
    ))


def dies(con: Connection, code: str, n: int, who: int, at_ms: int) -> None:
    put(con, "deaths", {
        "report_code": code, "fight_id": n, "seq": next(SEQ), "ts": n * PULL_MS + at_ms,
        "target_id": who,
    })


def measured(con: Connection, night: str) -> NightMeasures:
    return read_night_measures(con, night, ENCOUNTER, "Ula'tek", 5)


def read(con: Connection, night: str = "n1") -> NightCooldowns:
    return read_cooldowns(con, measured(con, night), LISTED, {1: "P1", 2: "P2"})


def pulls(con: Connection, night: str = "n1") -> list[Pull]:
    ours, _ = read_pulls(con, measured(con, night), (), LISTED)
    return ours


def test_a_press_is_read_in_time_order_up_to_the_loss_from_a_player_who_has_it(
    con: Connection,
) -> None:
    our_night(con, pulls=1)
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 120_000, 30_000, 159_999, 160_000)
    # The start of a cast, one the mage has not, one of no list, and one by no player.
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 40_000, kind="begincast")
    casts(con, "n1", 1, MAGE, HYMN.ability_id, 41_000)
    casts(con, "n1", 1, PRIEST, 77, 42_000)
    casts(con, "n1", 1, 701, HYMN.ability_id, 43_000)

    [mine] = pulls(con)

    assert mine.presses == tuple(
        Press(at, PRIEST, HYMN.ability_id) for at in (30_000, 120_000, 159_999)
    )
    assert mine.held == {PRIEST: (HYMN,), MAGE: (DOME,)}
    assert [(stage, each.opened_ms, each.closed_ms) for stage, each in mine.stretches.items()] == [
        (Stage(1), 0, 100_000), (Stage(2), 100_000, 160_000)
    ]


def test_a_player_who_changes_specialisation_has_what_they_play_in_each_pull(
    con: Connection,
) -> None:
    our_night(con, pulls=1)
    pull(con, "n1", 2)
    put(con, "players", player(2, PRIEST, "Emberkin", report_code="n1", class_name="Priest",
                               spec="Shadow"))
    for n in (1, 2):
        casts(con, "n1", n, PRIEST, HYMN.ability_id, 30_000)

    first, second = pulls(con)

    assert (first.held[PRIEST], second.held) == ((HYMN,), {})
    assert (len(first.presses), second.presses) == (1, ())


def test_a_player_is_back_at_their_first_cast_after_a_death(con: Connection) -> None:
    our_night(con, pulls=1)
    dies(con, "n1", 1, PRIEST, 50_000)
    # Half a second after the death, a cast was on its way.
    casts(con, "n1", 1, PRIEST, 77, 49_000, 50_500, 80_000, 61_000)
    casts(con, "n1", 1, PRIEST, 77, 55_000, kind="begincast")
    dies(con, "n1", 1, MAGE, 60_000)

    [mine] = pulls(con)

    assert mine.absences == {
        PRIEST: (Absence(50_000, 61_000),), MAGE: (Absence(60_000, None),)
    }


def test_the_kills_near_us_give_the_moments_and_no_one_in_them_is_named(con: Connection) -> None:
    our_night(con)
    their_kills(con, "k1", "k2", "k3")
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 52_000)

    found = read(con)

    [moment] = found.reading.moments
    assert (found.kills, moment.moment) == (3, Moment(Stage(1), 45_000, 55_000))
    assert (moment.pulls, moment.covered, moment.kills_share) == (2, 1, 100)
    assert moment.states == {(PRIEST, 1): {State.PRESSED: 1, State.READY: 1}}
    assert found.players == {
        PRIEST: ("Emberkin", "Hyjal"), MAGE: ("Stonewake", "Hyjal"), ROGUE: ("Bríala", "Hyjal")
    }


def test_nothing_is_kept_of_the_players_of_a_kill(con: Connection) -> None:
    our_night(con)
    their_kills(con, "k1", "k2", "k3")
    dies(con, "k1", 1, PRIEST, 60_000)

    _, kills = read_pulls(con, measured(con, "n1"), (("k1", 1), ("k2", 1)), LISTED)

    assert [each.key for each in kills] == [("k1", 1), ("k2", 1)]
    assert [(each.held, each.absences) for each in kills] == [({}, {}), ({}, {})]


def test_the_last_night_alone_names_its_players(con: Connection) -> None:
    pull(con, "n0", 1, day=1)
    put(con, "players", player(1, 14, "Кириллица", report_code="n0"))
    our_night(con, "n1", day=2)

    assert set(read(con).players) == {PRIEST, MAGE, ROGUE}


def test_each_cooldown_has_its_name_its_base_cooldowns_and_the_log_s_art(con: Connection) -> None:
    our_night(con)
    put(con, "abilities", {**ability(1, "Long Hymn"), "report_code": "n1"})

    found = read(con)

    assert found.names == {1: "Long Hymn", 2: "Grand Dome"}
    assert found.cooldowns == {1: (90, 120), 2: (240,)}
    assert found.icons == {1: "spell_x.jpg"}
    assert found.reduces == {2}


def test_a_boss_that_names_no_phase_is_read_from_the_pull_s_start(con: Connection) -> None:
    pull(con, "n1", 1, "Emberkin", phased=False)
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 30_000)

    [mine] = pulls(con)

    assert list(mine.stretches) == [Stage(None)]


def test_the_measure_stands_last_over_the_same_nights(con: Connection) -> None:
    for day, code in enumerate(("n1", "n2"), 1):
        our_night(con, code, day=day)
    their_kills(con, "k1", "k2", "k3")
    casts(con, "n2", 1, PRIEST, HYMN.ability_id, 50_000)
    before = measured(con, "n2")

    measures = with_cooldowns(before, read(con, "n2"))

    assert measures.readings[:-1] == before.readings
    found = reading(measures, "covered.1")
    assert found == measures.readings[-1]
    assert (found.nights, found.kills) == (("0,0 %", "50,0 %"), "100,0 %")
    assert found.verdict is not None


def test_a_night_with_no_kill_keeps_its_measures_as_they_were(con: Connection) -> None:
    our_night(con)
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 50_000)
    before = measured(con, "n1")

    assert with_cooldowns(before, read(con)) == before
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_cooldown_rows.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.cooldown_rows'` |

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/cooldown_rows.py`:

````python
# ABOUTME: Reads a night's raid cooldowns: presses, phases, losses, rosters and deaths.
# ABOUTME: Our nights and the kills near the last; the players it names are our own.

from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import (
    Absence,
    Press,
    Pull,
    Reading,
    read_cooldowns_of,
    stretches_of,
)
from wowperf.lab.database import Connection
from wowperf.lab.death_tools import Player
from wowperf.lab.level import kills_near
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.night_measures import COMPARED_PULLS, compared_scope, read_apart
from wowperf.lab.nights import Night
from wowperf.lab.raid_cooldowns import RaidCooldowns

BACK_MS = 500
"""A cast this close after a death was on its way: it does not say that the player is back."""

PULLS = (
    "SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, "
    f"r.reach_ms FROM (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
    "JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id"
)
"""Each pull compared, up to its loss."""


class NightCooldowns(Frozen):
    """The raid's cooldowns on one night of ours. `kills` counts the kills near it. `names` and
    `cooldowns` are what the project lists for each cooldown, one base cooldown for each it has in
    the specialisations that hold it, and `icons` its art, where the log gives one."""

    night: Night
    kills: int
    reading: Reading
    players: dict[int, Player]
    names: dict[int, str]
    cooldowns: dict[int, tuple[float, ...]]
    reduces: frozenset[int]
    icons: dict[int, str]


def _read_held(
    con: Connection, scope: Sequence[object], listed: RaidCooldowns
) -> dict[PullKey, dict[int, tuple[CooldownAbility, ...]]]:
    """The raid cooldowns each player of each pull has, by what they played in it."""
    held: dict[PullKey, dict[int, tuple[CooldownAbility, ...]]] = defaultdict(dict)
    for code, fight_id, player, class_name, spec in con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec FROM players p "
        f"JOIN ({PULLS}) f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "ORDER BY p.report_code, p.fight_id, p.actor_id",
        scope,
    ).fetchall():
        abilities = listed.for_spec(class_name or "", spec or "")
        if abilities:
            held[code, fight_id][player] = abilities
    return held


def _read_presses(
    con: Connection, scope: Sequence[object],
    held: Mapping[PullKey, Mapping[int, tuple[CooldownAbility, ...]]],
) -> dict[PullKey, list[Press]]:
    """Every raid cooldown pressed before each pull's loss by a player who has it, in time order:
    Avenging Wrath answers for the raid when a healer presses it, and for nobody otherwise."""
    ids = {
        each.ability_id
        for by_player in held.values() for abilities in by_player.values() for each in abilities
    }
    found: dict[PullKey, list[Press]] = defaultdict(list)
    for code, fight_id, player, ability_id, at_ms in con.execute(
        "SELECT c.report_code, c.fight_id, c.source_id, c.ability_id, c.ts - f.start_ms "
        f"FROM casts c JOIN ({PULLS}) f "
        "ON f.report_code = c.report_code AND f.fight_id = c.fight_id AND c.ts < f.cut_ms "
        "WHERE c.event_type = 'cast' AND c.ability_id IN (SELECT unnest(?)) "
        "ORDER BY c.report_code, c.fight_id, c.ts, c.seq",
        [*scope, sorted(ids)],
    ).fetchall():
        key = (code, fight_id)
        if any(each.ability_id == ability_id for each in held.get(key, {}).get(player, ())):
            found[key].append(Press(at_ms, player, ability_id))
    return found


def _read_openings(
    con: Connection, scope: Sequence[object]
) -> dict[PullKey, list[tuple[int, int]]]:
    """When each phase of each pull opened, in time order, one the pull came back to included."""
    found: dict[PullKey, list[tuple[int, int]]] = defaultdict(list)
    for code, fight_id, phase_id, at_ms in con.execute(
        "SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms "
        f"FROM phase_windows w JOIN ({PULLS}) f "
        "ON f.report_code = w.report_code AND f.fight_id = w.fight_id "
        "ORDER BY w.report_code, w.fight_id, w.seq",
        scope,
    ).fetchall():
        found[code, fight_id].append((phase_id, at_ms))
    return found


def _read_absences(
    con: Connection, scope: Sequence[object]
) -> dict[PullKey, dict[int, list[Absence]]]:
    """Each death of our players, and their first cast after it, which says that they are back."""
    found: dict[PullKey, dict[int, list[Absence]]] = defaultdict(lambda: defaultdict(list))
    for code, fight_id, player, from_ms, until_ms in con.execute(
        "SELECT d.report_code, d.fight_id, d.target_id, d.ts - f.start_ms, "
        "min(c.ts) - f.start_ms "
        f"FROM deaths d JOIN ({PULLS}) f "
        "ON f.report_code = d.report_code AND f.fight_id = d.fight_id AND f.side = 'ours' "
        "LEFT JOIN casts c ON c.report_code = d.report_code AND c.fight_id = d.fight_id "
        "AND c.source_id = d.target_id AND c.event_type = 'cast' AND c.ts > d.ts + ? "
        "GROUP BY d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms "
        "ORDER BY d.report_code, d.fight_id, d.ts, d.target_id",
        [*scope, BACK_MS],
    ).fetchall():
        found[code, fight_id][player].append(Absence(from_ms, until_ms))
    return found


def _read_players(con: Connection, night: str) -> dict[int, Player]:
    """The players of one of our reports by actor id, which holds over the whole of it."""
    return {
        actor: (name, server) for actor, name, server in con.execute(
            "SELECT DISTINCT actor_id, name, server FROM players WHERE report_code = ?", [night]
        ).fetchall()
    }


def _read_icons(con: Connection, ids: Collection[int]) -> dict[int, str]:
    """The art of each cooldown, from any log that casts it: an ability is no one's name."""
    return {
        int(ability_id): str(icon) for ability_id, icon in con.execute(
            "SELECT ability_id, min(icon) FROM abilities "
            "WHERE icon IS NOT NULL AND ability_id IN (SELECT unnest(?)) GROUP BY ability_id",
            [sorted(ids)],
        ).fetchall()
    }


def read_pulls(
    con: Connection, measures: NightMeasures, near: Collection[PullKey], listed: RaidCooldowns
) -> tuple[list[Pull], list[Pull]]:
    """Each pull of the nights of `measures`, and each of the kills `near` the last."""
    scope = compared_scope(
        measures.encounter_id, measures.difficulty,
        [night.report_code for night in measures.nights], near,
    )
    held = _read_held(con, scope, listed)
    presses = _read_presses(con, scope, held)
    openings, absences = _read_openings(con, scope), _read_absences(con, scope)
    ours: list[Pull] = []
    kills: list[Pull] = []
    for code, fight_id, side, reach_ms in con.execute(
        f"SELECT report_code, fight_id, side, reach_ms FROM ({PULLS}) "
        "ORDER BY report_code, fight_id",
        scope,
    ).fetchall():
        key = (code, fight_id)
        pressed = tuple(presses.get(key, ()))
        is_ours = side == "ours"
        pull = Pull(
            key=key, reach_ms=reach_ms, presses=pressed,
            stretches=stretches_of(openings.get(key, ()), reach_ms, pressed),
            held=held.get(key, {}) if is_ours else {},
            absences={player: tuple(each) for player, each in absences.get(key, {}).items()},
        )
        (ours if is_ours else kills).append(pull)
    return ours, kills


def read_cooldowns(
    con: Connection, measures: NightMeasures, listed: RaidCooldowns, phases: Mapping[int, str]
) -> NightCooldowns:
    """The raid's cooldowns over the nights of `measures`, and the same kills near the last.
    `listed` is every raid cooldown there is, and `phases` what the raid calls each phase."""
    night = measures.nights[-1]
    near = kills_near(con, night.report_code, measures.encounter_id, measures.difficulty)
    ours, kills = read_pulls(con, measures, near, listed)
    names: dict[int, str] = {}
    cooldowns: dict[int, set[float]] = defaultdict(set)
    for _, abilities in listed.entries:
        for each in abilities:
            names[each.ability_id] = each.name
            cooldowns[each.ability_id].add(each.cooldown_seconds)
    return NightCooldowns(
        night=night, kills=len(near),
        reading=read_cooldowns_of(ours, night.report_code, kills, listed.reduces, phases),
        players=_read_players(con, night.report_code),
        names=names,
        cooldowns={ability_id: tuple(sorted(each)) for ability_id, each in cooldowns.items()},
        reduces=listed.reduces, icons=_read_icons(con, names),
    )


def with_cooldowns(measures: NightMeasures, cooldowns: NightCooldowns) -> NightMeasures:
    """The night's measures with the share of the kills' moments our pulls cover, last."""
    added = tuple(read_apart(each, measures.nights) for each in cooldowns.reading.measures)
    return measures.model_copy(update={"readings": (*measures.readings, *added)})
````

Modify `src/wowperf/lab/night_measures.py`:

````diff
--- a/src/wowperf/lab/night_measures.py
+++ b/src/wowperf/lab/night_measures.py
@@ -22,12 +22,13 @@ from wowperf.lab.level import kills_near
 from wowperf.lab.measures import (
     BEST,
     Better,
+    Measure,
     NightMeasures,
     PullKey,
     Reading,
     read_measure,
 )
-from wowperf.lab.nights import NightFacts, in_order, name_nights
+from wowperf.lab.nights import Night, NightFacts, in_order, name_nights
 from wowperf.lab.sections import measures_of, read_mechanics, unread_pulls
 
 COMPARED = 3
@@ -56,6 +57,15 @@ def compared_scope(
     return [encounter_id, difficulty, list(nights), chosen]
 
 
+def read_apart(measure: Measure, nights: Sequence[Night]) -> Reading:
+    """A measure made apart from the base's and the mechanics', over the pulls it was found on:
+    ours night by night, and every other as a kill near us."""
+    pulls = sorted(measure.parts)
+    ours = [[pull for pull in pulls if pull[0] == night.report_code] for night in nights]
+    own = {pull for night in ours for pull in night}
+    return read_measure(measure, ours, [pull for pull in pulls if pull not in own])
+
+
 def nights_up_to(
     con: Connection, report_code: str, encounter_id: int, difficulty: int
 ) -> tuple[NightFacts, ...]:
````

Modify `src/wowperf/lab/peak_rows.py`:

````diff
--- a/src/wowperf/lab/peak_rows.py
+++ b/src/wowperf/lab/peak_rows.py
@@ -10,8 +10,8 @@ from wowperf.lab.contact_rows import read_lived
 from wowperf.lab.database import Connection, records
 from wowperf.lab.death_tools import Player
 from wowperf.lab.level import kills_near
-from wowperf.lab.measures import NightMeasures, PullKey, read_measure
-from wowperf.lab.night_measures import COMPARED_PULLS, compared_scope
+from wowperf.lab.measures import NightMeasures, PullKey
+from wowperf.lab.night_measures import COMPARED_PULLS, compared_scope, read_apart
 from wowperf.lab.nights import Night
 from wowperf.lab.peaks import (
     AbilityPeaks,
@@ -213,16 +213,9 @@ def read_peaks(
 def with_peaks(measures: NightMeasures, peaks: NightPeaks) -> NightMeasures:
     """The night's measures with each peak's own after the deaths of its ability, read over the
     pulls the peaks were found on: the section and « Ce qui bouge » state one figure."""
-    added = {}
-    for each in peaks.abilities:
-        pulls = sorted(each.measure.parts)
-        nights = [
-            [pull for pull in pulls if pull[0] == night.report_code] for night in measures.nights
-        ]
-        own = {pull for night in nights for pull in night}
-        added[each.ability.key] = read_measure(
-            each.measure, nights, [pull for pull in pulls if pull not in own]
-        )
+    added = {
+        each.ability.key: read_apart(each.measure, measures.nights) for each in peaks.abilities
+    }
     readings = []
     for reading in measures.readings:
         readings.append(reading)
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,990 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/cooldown_rows.py \
  src/wowperf/lab/night_measures.py \
  src/wowperf/lab/peak_rows.py \
  tests/lab/test_cooldown_rows.py
```

Commit message:

```
Read a night's raid cooldowns beside the kills'

Every press is in the database already, on both sides, so no report is
read again. The kills' rosters are looked at for what each player had to
press and then forgotten: the reading holds no one of another guild.
```

### Task 4: Write the raid cooldowns' figures out

The view of design §5: every figure and every place on the time line written out, so that the template only words them.
`cooldown_nights.py` holds the nights built by hand that this task and the next draw.

**Files:**
- Create: `src/wowperf/lab/cooldowns_model.py`
- Test (create): `tests/lab/cooldown_nights.py`, `tests/lab/test_cooldowns_model.py`

**Interfaces:**
- Consumes:
  - Task 3's `NightCooldowns`, and Task 2's types
  - `clock`, `length_text`, `tenths_text` (`figures.py`), `CdnIcons` (`adapters/render/icons.py`)
- Produces:
  - `COOLDOWN_RULES` and `NAMED`
  - `CooldownsView`, with `is_drawn`, and `NO_COOLDOWNS`
  - `build_cooldowns(night, phases, *, is_over=True) -> CooldownsView`
  - for the tests, `rich_cooldowns`, `covered_cooldowns`, `lone_cooldowns`, `silent_cooldowns` and `cooldowns_of` in `cooldown_nights.py`

- [ ] **Step 1: Write the tests**

Create `tests/lab/cooldown_nights.py`:

````python
# ABOUTME: Nights of raid cooldowns built by hand, for the tests of the view and of the page.
# ABOUTME: `rich_cooldowns` has a marked moment beside kills, `lone_cooldowns` our bars alone.

from typing import Any

from wowperf.lab.cooldown_moments import (
    Bar,
    Chart,
    Moment,
    MomentReading,
    Reading,
    Spent,
    Stage,
    State,
)
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.nights import NightFacts, name_nights

HYMN, DOME, WINGS = 1, 2, 3
"""Two that heal, on either side of one that reduces damage. Nobody of ours has the last."""

EMBERKIN, BRIALA, NAMESAKE = 11, 12, 13

NIGHT = name_nights([NightFacts(report_code="n1", report_start_ms=1_765_800_000_000)])[0]

COVERED = MomentReading(
    moment=Moment(Stage(1), 5_000, 25_000), opens_ms=0, pulls=8, covered=8,
    spent=Spent(1.25, 0), kills_share=100, kills_spent=Spent(3, 0.04),
    kills_press={WINGS: 62.4, HYMN: 62.4}, is_bare=False,
    states={
        (EMBERKIN, HYMN): {State.PRESSED: 7, State.READY: 1},
        (EMBERKIN, DOME): {State.READY: 8},
        (BRIALA, DOME): {State.PRESSED: 3, State.READY: 5},
        (NAMESAKE, HYMN): {State.READY: 8},
    },
)
BARE = MomentReading(
    moment=Moment(Stage(2), 10_000, 20_000), opens_ms=95_000, pulls=6, covered=1,
    spent=Spent(0.2, 0.2), kills_share=68.9, kills_spent=Spent(1.4, 0.5),
    kills_press={DOME: 40, WINGS: 20.4}, is_bare=True,
    states={
        (EMBERKIN, HYMN): {State.RECHARGING: 6},
        (EMBERKIN, DOME): {State.READY: 3, State.RECHARGING: 2, State.DEAD: 1},
        (BRIALA, DOME): {State.PRESSED: 1, State.READY: 3, State.RECHARGING: 2},
        (NAMESAKE, HYMN): {State.READY: 5, State.RECHARGING: 1},
    },
)
CHARTS = (
    Chart(
        stage=Stage(1), opens_ms=0, length_ms=40_000,
        kills=(Bar(0, 50, {}), Bar(5_000, 50, {WINGS: 100, HYMN: 50})),
        ours=(Bar(0, 8, {HYMN: 6}), Bar(5_000, 8, {DOME: 16})),
    ),
    Chart(
        stage=Stage(2), opens_ms=95_000, length_ms=25_000,
        kills=(Bar(10_000, 48, {DOME: 24}),), ours=(Bar(0, 6, {}),),
    ),
)
READING = Reading(
    moments=(COVERED, BARE), later=2, charts=CHARTS,
    pressed={
        (EMBERKIN, HYMN): 7, (EMBERKIN, DOME): 2, (BRIALA, DOME): 4, (NAMESAKE, HYMN): 1,
    },
    measures=(),
)
PHASES = {1: "P1", 2: "P2"}


def cooldowns_of(kills: int = 50, **changes: Any) -> NightCooldowns:
    """The night with its reading changed; two of its three players share a name."""
    return NightCooldowns(
        night=NIGHT, kills=kills, reading=READING.model_copy(update=changes),
        players={
            EMBERKIN: ("Emberkin", "Hyjal"), BRIALA: ("Bríala", None),
            NAMESAKE: ("Emberkin", "Ysondre"),
        },
        names={HYMN: "Long Hymn", DOME: "Grand Dome", WINGS: "Wings"},
        cooldowns={HYMN: (90, 120), DOME: (240,), WINGS: (120,)},
        reduces=frozenset({DOME}), icons={HYMN: "spell_x.jpg"},
    )


def rich_cooldowns() -> NightCooldowns:
    return cooldowns_of()


def covered_cooldowns() -> NightCooldowns:
    """The same night with its first moment alone, which nothing marks."""
    return cooldowns_of(moments=(COVERED,), later=1)


def lone_cooldowns() -> NightCooldowns:
    """The same with no kill beside us."""
    return cooldowns_of(
        kills=0, moments=(), later=0,
        charts=tuple(chart.model_copy(update={"kills": ()}) for chart in CHARTS),
    )


def silent_cooldowns() -> NightCooldowns:
    """A night where nobody pressed a raid cooldown, beside kills that did."""
    return cooldowns_of(pressed={})
````

Create `tests/lab/test_cooldowns_model.py`:

````python
# ABOUTME: The view of the raid cooldowns: every figure written out, every row in its place.
# ABOUTME: Facts in, a frozen section out; the template only words it.

from tests.lab.cooldown_nights import (
    BARE,
    COVERED,
    NIGHT,
    PHASES,
    cooldowns_of,
    covered_cooldowns,
    lone_cooldowns,
    rich_cooldowns,
    silent_cooldowns,
)
from wowperf.lab.cooldown_moments import Bar, Chart, Moment, Stage, State
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.cooldowns_model import (
    NAMED,
    NO_COOLDOWNS,
    CooldownsView,
    PressedSpell,
    StateCount,
    Tick,
    Zone,
    build_cooldowns,
)


def view(night: NightCooldowns, *, is_over: bool = True) -> CooldownsView:
    return build_cooldowns(night, PHASES, is_over=is_over)


def test_a_moment_writes_its_figures_out_on_the_pull_s_clock() -> None:
    first, second = view(rich_cooldowns()).moments

    assert (first.phase, first.start, first.end) == ("P1", "0:05", "0:25")
    # The second phase opens at 1:35.
    assert (second.phase, second.start, second.end) == ("P2", "1:45", "1:55")
    assert (second.covered, second.pulls, second.kills_share) == (1, 6, "69 %")
    assert (second.presses, second.reducing) == ("0,2", "0,2")
    assert (second.kills_presses, second.kills_reducing) == ("1,4", "0,5")
    assert [each.is_bare for each in (first, second)] == [False, True]


def test_the_kills_favourites_come_most_pressed_first_then_by_name() -> None:
    first, second = view(rich_cooldowns()).moments

    assert [(each.spell.name, each.share, each.is_ours) for each in first.favourites] == [
        ("Long Hymn", "62 %", True), ("Wings", "62 %", False)
    ]
    assert [each.spell.name for each in second.favourites] == ["Grand Dome", "Wings"]


def test_no_more_than_five_favourites_are_named() -> None:
    names = {n: f"Song {n}" for n in range(10, 17)}
    many = COVERED.model_copy(update={"kills_press": {n: 10.0 for n in names}})
    night = cooldowns_of(moments=(many,))
    night = night.model_copy(update={
        "names": {**night.names, **names},
        "cooldowns": {**night.cooldowns, **{n: (60,) for n in names}},
    })

    found = view(night)

    assert [each.spell.name for each in found.moments[0].favourites] == [
        f"Song {n}" for n in range(10, 10 + NAMED)
    ]
    # A tooltip for each name drawn, and for no other.
    assert {tip.spell.name for tip in found.tips} == {
        "Grand Dome", "Long Hymn", *(f"Song {n}" for n in range(10, 10 + NAMED))
    }


def test_the_sentence_is_the_marked_moment_with_the_widest_gap() -> None:
    wider = BARE.model_copy(update={
        "moment": Moment(Stage(2), 30_000, 40_000), "covered": 0, "kills_share": 60,
    })
    # 100 % against none, but nothing marks it: the leader is among the marked alone.
    unmarked = COVERED.model_copy(update={"covered": 0})

    found = view(cooldowns_of(moments=(unmarked, BARE, wider)))

    assert found.widest == found.moments[2]
    assert view(covered_cooldowns()).widest is None


def test_a_night_that_is_not_over_has_no_mark() -> None:
    found = view(rich_cooldowns(), is_over=False)

    assert (found.is_over, found.widest) == (False, None)
    assert not any(row.is_bare for row in found.moments)
    assert not any(zone.is_bare for chart in found.charts for zone in chart.zones)
    # Nor an order that would tell which moment it is: the players come by name.
    assert [(holder.player, holder.server) for holder in found.holders] == [
        ("Bríala", None), ("Emberkin", "Hyjal"), ("Emberkin", "Ysondre")
    ]


def test_a_bar_is_placed_on_its_line_and_measured_against_the_tallest() -> None:
    first, second = view(rich_cooldowns()).charts

    # Three a pull for the kills, three quarters then two for ours: empty bars are not drawn.
    [kill] = first.kills
    assert (first.width, kill.left, kill.height) == ("12.50", "12.50", "100.0")
    assert (kill.start, kill.end, kill.rate, kill.pulls) == ("0:05", "0:10", "3,0", 50)
    assert kill.pressed == (
        PressedSpell(name="Wings", times=100), PressedSpell(name="Long Hymn", times=50)
    )
    assert [(bar.left, bar.height) for bar in first.ours] == [("0.00", "25.0"), ("12.50", "66.7")]
    # The scale is the same in both phases, and the clock the pull's.
    assert [(bar.height, bar.start) for bar in second.kills] == [("16.7", "1:45")]
    assert second.ours == ()
    ids = [bar.tip_id for chart in (first, second) for bar in (*chart.kills, *chart.ours)]
    assert len(set(ids)) == len(ids) == 4


def test_a_line_has_the_moments_behind_it_and_a_tick_at_each_half_minute() -> None:
    first, second = view(rich_cooldowns()).charts

    assert first.zones == (Zone(left="12.50", width="50.00", is_bare=False),)
    assert second.zones == (Zone(left="40.00", width="40.00", is_bare=True),)
    assert first.ticks == (Tick(left="0.00", clock="0:00"), Tick(left="75.00", clock="0:30"))
    # From 1:35 to 2:00, which is the end of the line and has no room for its word.
    assert second.ticks == ()


def test_a_line_where_nothing_was_pressed_has_no_bar() -> None:
    empty = Chart(stage=Stage(1), opens_ms=0, length_ms=5_000, kills=(), ours=(Bar(0, 3, {}),))

    [chart] = view(cooldowns_of(charts=(empty,), moments=())).charts

    assert (chart.kills, chart.ours) == ((), ())


def test_the_players_left_with_one_ready_at_a_marked_moment_come_first() -> None:
    found = view(rich_cooldowns())

    # Five times, then three for each of two: those come by name.
    assert [(holder.player, holder.server) for holder in found.holders] == [
        ("Emberkin", "Ysondre"), ("Bríala", None), ("Emberkin", "Hyjal")
    ]
    emberkin = found.holders[2]
    assert [(row.spell.name, row.times) for row in emberkin.cooldowns] == [
        ("Grand Dome", 2), ("Long Hymn", 7)
    ]


def test_a_cell_counts_the_pulls_by_state_in_the_order_the_note_gives() -> None:
    dome, hymn = view(rich_cooldowns()).holders[2].cooldowns

    assert dome.cells == (
        (StateCount(state=State.READY, pulls=8),),
        (
            StateCount(state=State.READY, pulls=3), StateCount(state=State.RECHARGING, pulls=2),
            StateCount(state=State.DEAD, pulls=1),
        ),
    )
    assert hymn.cells[0] == (
        StateCount(state=State.PRESSED, pulls=7), StateCount(state=State.READY, pulls=1)
    )


def test_a_cooldown_that_reached_no_pull_of_a_moment_has_an_empty_cell() -> None:
    """Its holder left the raid before a pull got that far."""
    gone = BARE.model_copy(update={"states": {}})

    found = view(cooldowns_of(moments=(COVERED, gone)))

    assert all(row.cells[1] == () for holder in found.holders for row in holder.cooldowns)


def test_each_cooldown_named_has_one_tooltip_with_what_it_does() -> None:
    dome, hymn, wings = view(rich_cooldowns()).tips

    assert (dome.spell.name, dome.reduces, dome.cooldowns) == ("Grand Dome", True, ("4 min",))
    # Two specialisations have it on cooldowns of their own.
    assert (hymn.spell.name, hymn.reduces, hymn.cooldowns) == (
        "Long Hymn", False, ("1 min 30", "2 min")
    )
    assert wings.spell.name == "Wings"
    assert hymn.spell.icon is not None and hymn.spell.icon.endswith("spell_x.jpg")
    assert wings.spell.icon is None


def test_a_phase_the_raid_has_no_name_for_and_a_boss_with_none() -> None:
    unknown = BARE.model_copy(update={"moment": Moment(Stage(7, 2), 0, 1_000)})
    unphased = BARE.model_copy(update={"moment": Moment(Stage(None), 0, 1_000)})

    first, second = view(cooldowns_of(moments=(unknown, unphased))).moments

    assert (first.phase, first.turn) == ("phase inconnue", 2)
    assert (second.phase, second.turn) == (None, 1)


def test_with_no_kill_there_are_our_lines_and_nothing_to_set_them_against() -> None:
    found = view(lone_cooldowns())

    assert (found.night, found.kills, found.is_drawn) == (NIGHT, 0, True)
    assert (found.moments, found.holders, found.tips) == ((), (), ())
    # Our own tallest bar fills the line.
    assert [bar.height for bar in found.charts[0].ours] == ["37.5", "100.0"]


def test_a_night_where_none_was_pressed_has_no_section() -> None:
    assert view(silent_cooldowns()) == NO_COOLDOWNS
    assert not NO_COOLDOWNS.is_drawn
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_cooldowns_model.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.cooldowns_model'` |

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/cooldowns_model.py`:

````python
# ABOUTME: The raid cooldowns' section as the night page draws it: when they go, and what is left.
# ABOUTME: Pure: every figure written out; the template words them, in French.

from collections.abc import Mapping, Sequence
from typing import NamedTuple

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.lab.cooldown_moments import (
    ANSWERED_PERCENT,
    BAR_MS,
    BAR_PULLS,
    BARE_PERCENT,
    JOIN_MS,
    LEAST_PULLS,
    MOST_PERCENT,
    NEAR_MS,
    Bar,
    Chart,
    MomentReading,
    Stage,
    State,
)
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.figures import clock, length_text, tenths_text
from wowperf.lab.nights import Night

NAMED = 5
"""How many of the cooldowns the kills press in a moment are named, and how many a bar names."""

TICK_MS = 30_000
"""The time line is marked at each half minute of the pull's clock."""


class CooldownRules(Frozen):
    """The section's rules, as the page states them."""

    near_seconds: int
    answered_percent: int
    join_seconds: int
    most_percent: int
    least_pulls: int
    bare_percent: int
    bar_seconds: int
    bar_pulls: int
    named: int


COOLDOWN_RULES = CooldownRules(
    near_seconds=NEAR_MS // 1000,
    answered_percent=ANSWERED_PERCENT,
    join_seconds=JOIN_MS // 1000,
    most_percent=MOST_PERCENT,
    least_pulls=LEAST_PULLS,
    bare_percent=BARE_PERCENT,
    bar_seconds=BAR_MS // 1000,
    bar_pulls=BAR_PULLS,
    named=NAMED,
)


class Spell(Frozen):
    """A raid cooldown as the page names it, over its tooltip."""

    ability_id: int
    name: str
    icon: str | None
    tip_id: str


class SpellTip(Frozen):
    """What a raid cooldown does to the raid, and its base cooldowns: one for each it has in the
    specialisations that hold it."""

    spell: Spell
    reduces: bool
    cooldowns: tuple[str, ...]


class PressedSpell(Frozen):
    """One cooldown of a bar, and how many times it was pressed there."""

    name: str
    times: int


class BarView(Frozen):
    """One bar, placed in percent of the time line, its height in percent of the tallest."""

    left: str
    height: str
    tip_id: str
    start: str
    end: str
    rate: str
    pulls: int
    pressed: tuple[PressedSpell, ...]


class Zone(Frozen):
    """A moment behind the bars."""

    left: str
    width: str
    is_bare: bool


class Tick(Frozen):
    left: str
    clock: str


class ChartView(Frozen):
    """One stage's time line. `phase` is None on a boss that names none, and `turn` is above one
    where the pull came back to the phase. A bar is `width` percent wide."""

    phase: str | None
    turn: int
    width: str
    kills: tuple[BarView, ...]
    ours: tuple[BarView, ...]
    zones: tuple[Zone, ...]
    ticks: tuple[Tick, ...]


class Favourite(Frozen):
    """A cooldown the kills press in a moment, and the share of them that do. `is_ours` says one
    of our players pressed theirs at least once that night."""

    spell: Spell
    share: str
    is_ours: bool


class MomentRow(Frozen):
    """One moment of the kills: when, and what each side spends there."""

    phase: str | None
    turn: int
    start: str
    end: str
    pulls: int
    covered: int
    presses: str
    reducing: str
    kills_share: str
    kills_presses: str
    kills_reducing: str
    favourites: tuple[Favourite, ...]
    is_bare: bool


class StateCount(Frozen):
    state: State
    pulls: int


class CooldownRow(Frozen):
    """One of our cooldowns: at each moment, how many pulls it was in each state in, and how
    often it was pressed all night."""

    spell: Spell
    cells: tuple[tuple[StateCount, ...], ...]
    times: int


class Holder(Frozen):
    """A player of ours and their raid cooldowns, those most often left ready first."""

    player: str
    server: str | None
    cooldowns: tuple[CooldownRow, ...]


class CooldownsView(Frozen):
    """The section. `kills` counts the kills near us. `widest` is the marked moment where the gap
    is widest, None where none is marked. `later` counts the kills' moments after our longest
    pull. A night that is not over has no mark."""

    night: Night | None
    kills: int
    is_over: bool
    widest: MomentRow | None
    charts: tuple[ChartView, ...]
    moments: tuple[MomentRow, ...]
    later: int
    holders: tuple[Holder, ...]
    tips: tuple[SpellTip, ...]

    @property
    def is_drawn(self) -> bool:
        """Whether the page has the section: one of our raid cooldowns was pressed that night."""
        return self.night is not None


NO_COOLDOWNS = CooldownsView(
    night=None, kills=0, is_over=True, widest=None, charts=(), moments=(), later=0, holders=(),
    tips=(),
)
"""The section of a night where nobody pressed a raid cooldown: the page then has none."""


def _percent(share: float) -> str:
    return f"{round(share)} %"


class _Words(NamedTuple):
    """What the section's figures are written with: the night's names, what the raid calls each
    phase, and the cooldowns' art."""

    night: NightCooldowns
    phases: Mapping[int, str]
    icons: CdnIcons

    def spell(self, ability_id: int) -> Spell:
        return Spell(
            ability_id=ability_id, name=self.night.names[ability_id],
            icon=self.icons.url(ability_id), tip_id=f"tip-raid-{ability_id}",
        )

    def phase(self, stage: Stage) -> str | None:
        if stage.phase_id is None:
            return None
        return self.phases.get(stage.phase_id, "phase inconnue")

    def most_first(self, by_ability: Mapping[int, float]) -> list[tuple[int, float]]:
        """The cooldowns with the highest figure first, then by name, as many as are named."""
        return sorted(
            by_ability.items(), key=lambda each: (-each[1], self.night.names[each[0]])
        )[:NAMED]


def _moment(found: MomentReading, words: _Words, is_over: bool) -> MomentRow:
    owned = {ability_id for _, ability_id in words.night.reading.pressed}
    return MomentRow(
        phase=words.phase(found.moment.stage), turn=found.moment.stage.turn,
        start=clock(found.opens_ms + found.moment.from_ms),
        end=clock(found.opens_ms + found.moment.to_ms),
        pulls=found.pulls, covered=found.covered,
        presses=tenths_text(found.spent.presses), reducing=tenths_text(found.spent.reducing),
        kills_share=_percent(found.kills_share),
        kills_presses=tenths_text(found.kills_spent.presses),
        kills_reducing=tenths_text(found.kills_spent.reducing),
        favourites=tuple(
            Favourite(
                spell=words.spell(ability_id), share=_percent(share), is_ours=ability_id in owned
            )
            for ability_id, share in words.most_first(found.kills_press)
        ),
        is_bare=is_over and found.is_bare,
    )


def _bars(
    bars: Sequence[Bar], chart: Chart, tallest: float, name: str, words: _Words
) -> tuple[BarView, ...]:
    """The bars that hold a press: an empty one is the line itself."""
    drawn = []
    for index, bar in enumerate(bars):
        times = sum(bar.pressed.values())
        if not times:
            continue
        opens_ms = chart.opens_ms + bar.from_ms
        drawn.append(
            BarView(
                left=f"{100 * bar.from_ms / chart.length_ms:.2f}",
                height=f"{100 * times / bar.pulls / tallest:.1f}",
                tip_id=f"tip-{name}-{index}",
                start=clock(opens_ms), end=clock(opens_ms + BAR_MS),
                rate=tenths_text(times / bar.pulls), pulls=bar.pulls,
                pressed=tuple(
                    PressedSpell(name=words.night.names[ability_id], times=bar.pressed[ability_id])
                    for ability_id, _ in words.most_first(bar.pressed)
                ),
            )
        )
    return tuple(drawn)


def _chart(
    index: int, chart: Chart, moments: Sequence[MomentReading], tallest: float, words: _Words,
    is_over: bool,
) -> ChartView:
    def place(ms: int) -> str:
        return f"{100 * ms / chart.length_ms:.2f}"

    first = -chart.opens_ms % TICK_MS
    return ChartView(
        phase=words.phase(chart.stage), turn=chart.stage.turn,
        width=place(BAR_MS),
        kills=_bars(chart.kills, chart, tallest, f"kills-{index}", words),
        ours=_bars(chart.ours, chart, tallest, f"ours-{index}", words),
        zones=tuple(
            Zone(
                left=place(each.moment.from_ms),
                width=place(each.moment.to_ms - each.moment.from_ms),
                is_bare=is_over and each.is_bare,
            )
            for each in moments if each.moment.stage == chart.stage
        ),
        ticks=tuple(
            Tick(left=place(ms), clock=clock(chart.opens_ms + ms))
            for ms in range(first, chart.length_ms, TICK_MS)
        ),
    )


def _holders(night: NightCooldowns, words: _Words, is_over: bool) -> tuple[Holder, ...]:
    """Our players and their cooldowns, those most often ready at a marked moment first."""
    moments = night.reading.moments

    def left(key: tuple[int, int]) -> int:
        return sum(
            each.states.get(key, {}).get(State.READY, 0)
            for each in moments if is_over and each.is_bare
        )

    def in_order(key: tuple[int, int]) -> tuple[int, str]:
        return -left(key), night.names[key[1]]

    by_player: dict[int, list[tuple[int, int]]] = {}
    for key in sorted(night.reading.pressed, key=in_order):
        by_player.setdefault(key[0], []).append(key)
    ordered = sorted(
        by_player.items(),
        key=lambda each: (-left(each[1][0]), night.players[each[0]][0], each[0]),
    )
    return tuple(
        Holder(
            player=night.players[player][0], server=night.players[player][1],
            cooldowns=tuple(
                CooldownRow(
                    spell=words.spell(key[1]),
                    cells=tuple(
                        tuple(
                            StateCount(state=state, pulls=count)
                            for state in (State.PRESSED, State.READY, State.RECHARGING, State.DEAD)
                            if (count := each.states.get(key, {}).get(state, 0))
                        )
                        for each in moments
                    ),
                    times=night.reading.pressed[key],
                )
                for key in keys
            ),
        )
        for player, keys in ordered
    )


def _tips(
    moments: Sequence[MomentRow], holders: Sequence[Holder], night: NightCooldowns
) -> tuple[SpellTip, ...]:
    """A tooltip for each cooldown the two tables name, by its name."""
    drawn = {
        spell.ability_id: spell for spell in (
            *(each.spell for row in moments for each in row.favourites),
            *(each.spell for holder in holders for each in holder.cooldowns),
        )
    }
    return tuple(
        SpellTip(
            spell=spell, reduces=ability_id in night.reduces,
            cooldowns=tuple(length_text(each) for each in night.cooldowns[ability_id]),
        )
        for ability_id, spell in sorted(drawn.items(), key=lambda each: (each[1].name, each[0]))
    )


def build_cooldowns(
    night: NightCooldowns, phases: Mapping[int, str], *, is_over: bool = True
) -> CooldownsView:
    """The section of a night's raid cooldowns. `phases` is what the raid calls each phase. A
    night that is not over gives no mark, a mark being a verdict."""
    reading = night.reading
    if not reading.pressed:
        return NO_COOLDOWNS
    words = _Words(night, phases, CdnIcons(night.icons))
    moments = tuple(_moment(each, words, is_over) for each in reading.moments)
    marked = [
        (each.kills_share - 100 * each.covered / each.pulls, row)
        for each, row in zip(reading.moments, moments, strict=True) if row.is_bare
    ]
    tallest = max(
        (
            sum(bar.pressed.values()) / bar.pulls
            for chart in reading.charts for bar in (*chart.kills, *chart.ours)
        ),
        default=0,
    ) or 1
    holders = _holders(night, words, is_over) if moments else ()
    return CooldownsView(
        night=night.night, kills=night.kills, is_over=is_over,
        widest=max(marked, key=lambda each: each[0])[1] if marked else None,
        charts=tuple(
            _chart(index, chart, reading.moments, tallest, words, is_over)
            for index, chart in enumerate(reading.charts)
        ),
        moments=moments, later=reading.later,
        holders=holders, tips=_tips(moments, holders, night),
    )
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 3,005 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/cooldowns_model.py \
  tests/lab/cooldown_nights.py \
  tests/lab/test_cooldowns_model.py
```

Commit message:

```
Write the raid cooldowns' figures out

Our players come in the order of what they still had at the moments we
leave open, since that is the question the table answers. A night not
over gives no mark: looked at after each pull, a gap always ends up
looking wide.
```

### Task 5: Draw the raid's cooldowns on the night page

The section, its measure in « Ce qui bouge », in the measures file and in a note, and the note's guide. The live test
gains its part: **it is written here, not run**.

**Files:**
- Create: `src/wowperf/lab/pages/cooldowns.css`, `src/wowperf/lab/pages/cooldowns.html.j2`
- Modify: `.claude/skills/drafting-a-lab-note/SKILL.md`, `src/wowperf/lab/night.py`, `src/wowperf/lab/opening_model.py`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/render.py`
- Test (create): `tests/lab/test_cooldowns_page.py`
- Test (modify): `tests/e2e/test_lab_e2e.py`, `tests/lab/openings.py`, `tests/lab/test_night_opening.py`, `tests/lab/test_night_page.py`, `tests/lab/test_opening_model.py`, `tests/test_skills.py`

**Interfaces:**
- Consumes:
  - Tasks 1 to 4
  - `kit.html.j2` and `deaths.html.j2`, as they are
- Produces:
  - the section `cooldowns-raid`, with the cards `raid-lignes`, `raid-moments` and `raid-joueurs`
  - `render_night_page(..., cooldowns=NO_COOLDOWNS)`
  - `COVERED_SENTENCE` (`opening_model.py`)
  - `covered.<phase>`, or `covered`, wherever a night's measure is read

- [ ] **Step 1: Write the tests**

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -11,7 +11,12 @@ from typing import Any
 import pytest
 
 from tests.lab.page_rules import assert_self_contained
-from wowperf.adapters.config.toml import load_defensives
+from wowperf.adapters.config.toml import (
+    load_defensives,
+    load_externals,
+    load_roles,
+    load_throughput_cooldowns,
+)
 from wowperf.adapters.wcl.client import WclClient
 from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
 from wowperf.cli import build_client
@@ -22,6 +27,8 @@ from wowperf.lab.boss_life import full_lives
 from wowperf.lab.boss_life_rows import read_totals
 from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.contact_rows import read_contacts
+from wowperf.lab.cooldown_moments import Moment, Stage, State, state_of
+from wowperf.lab.cooldown_rows import read_pulls
 from wowperf.lab.falls import positions_of
 from wowperf.lab.mechanics.doomscale.judge import Fate
 from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
@@ -35,6 +42,7 @@ from wowperf.lab.peak_rows import read_peaks
 from wowperf.lab.peaks import Readiness, peak_key
 from wowperf.lab.player import write_player_page
 from wowperf.lab.provision import fetch_pull, provision_report
+from wowperf.lab.raid_cooldowns import load_raid_cooldowns
 from wowperf.lab.raw_store import RawStore, ReplaySource
 from wowperf.lab.reductions import read_fatal_blows, read_removed
 from wowperf.lab.store import connect, load_report
@@ -398,6 +406,10 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
         peaks = read_peaks(
             con, measures, load_defensives(), [peak_key(each) for each in measures.abilities]
         )
+        raid_cooldowns = load_raid_cooldowns(
+            load_externals(), load_throughput_cooldowns(), load_roles()
+        )
+        [[raid], _] = read_pulls(con, measures, (), raid_cooldowns)
         read = read_night(
             con, MYTHIC_REPORT, BossPulls(3492, "Ula'tek", 1), load_boss_rules()
         ).mechanics
@@ -515,6 +527,28 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
     assert 210_000 < peak.at_ms < 225_000
     assert len(states) >= 10 and {Readiness.ACTIVE, Readiness.READY, Readiness.USED} <= set(states)
     assert vein.night.shields is not None and vein.night.hurt is not None
+    # Its raid cooldowns up to the loss: two of the ids the core does not list are cast.
+    named = {
+        ability.ability_id: ability.name
+        for _, abilities in raid_cooldowns.entries for ability in abilities
+    }
+    assert Counter(named[press.ability_id] for press in raid.presses) == {
+        "Anti-Magic Zone": 2, "Apotheosis": 3, "Ascendance": 1, "Convoke the Spirits": 3,
+        "Darkness": 1, "Divine Hymn": 3, "Rallying Cry": 2, "Spirit Link Totem": 2,
+        "Tranquility": 1,
+    }
+    # One report has no kill beside it, so the moment is the test's own: from 3:14 to 3:41, where
+    # the kills near us answer Blight Vein's peak.
+    pressed = {(press.player, press.ability_id) for press in raid.presses}
+    assert Counter(
+        state_of(raid, Moment(Stage(2), 20_000, 47_000), player, ability)
+        for player, abilities in raid.held.items() for ability in abilities
+        if (player, ability.ability_id) in pressed
+    ) == {State.PRESSED: 9, State.RECHARGING: 3, State.READY: 1}
+    asked_of = html.split('id="cooldowns-raid"')[1].split("</section>")[0]
+    assert "Aucun kill de référence" in asked_of
+    assert [key for key in measures_in(page.measures) if key.startswith("covered")] == []
+
     # Four Doomscale eggs, one per corner: three were taken before those left on the ground
     # hatched, and the fourth hatched with one player beside it. The pull was lost a second later,
     # before any was delivered.
````

Modify `tests/lab/openings.py`:

````diff
--- a/tests/lab/openings.py
+++ b/tests/lab/openings.py
@@ -5,6 +5,7 @@ from wowperf.lab.boss_life import LifeState
 from wowperf.lab.boss_life_model import BossLifeView
 from wowperf.lab.cards import build_deaths
 from wowperf.lab.contacts_model import NO_CONTACTS, ContactsView
+from wowperf.lab.cooldowns_model import NO_COOLDOWNS, CooldownsView
 from wowperf.lab.figures import Badge
 from wowperf.lab.last_pull import last_pull
 from wowperf.lab.measures import Better, NightMeasures, Reading, Unread, Verdict
@@ -93,8 +94,9 @@ def night_html(
     contacts: ContactsView = NO_CONTACTS,
     life: BossLifeView = NO_LIFE,
     peaks: PeaksView = NO_PEAKS,
+    cooldowns: CooldownsView = NO_COOLDOWNS,
 ) -> str:
     page = build_night_page(rows, contacts)
     deaths = build_deaths(rows, page)
     last = None if opening.is_over else last_pull(page, deaths)
-    return render_night_page(page, opening, deaths, life, last, peaks)
+    return render_night_page(page, opening, deaths, life, last, peaks, cooldowns)
````

Create `tests/lab/test_cooldowns_page.py`:

````python
# ABOUTME: The raid cooldowns' section of the night page as drawn: its sentence, lines and tables.
# ABOUTME: What it says beside kills, with no mark, with no kill, and where nobody pressed one.

import re

import pytest

from tests.lab.contact_nights import rich_contacts
from tests.lab.cooldown_nights import (
    BARE,
    PHASES,
    cooldowns_of,
    covered_cooldowns,
    lone_cooldowns,
    rich_cooldowns,
    silent_cooldowns,
)
from tests.lab.openings import FIRST, LIVE, night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.peak_nights import LISTED, rich_peaks
from tests.lab.test_night_page import ENGLISH, rich_rows, tip_text, visible_text
from tests.lab.test_peaks_model import ATTEMPTS, WORDS
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.cooldown_moments import (
    ANSWERED_PERCENT,
    BAR_MS,
    BAR_PULLS,
    BARE_PERCENT,
    JOIN_MS,
    LEAST_PULLS,
    MOST_PERCENT,
    NEAR_MS,
    Moment,
    Stage,
)
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.cooldowns_model import NAMED, build_cooldowns
from wowperf.lab.peaks_model import build_peaks

EVERY_NIGHT = (rich_cooldowns(), covered_cooldowns(), lone_cooldowns(), silent_cooldowns())


def page(night: NightCooldowns, *, is_over: bool = True) -> str:
    return night_html(
        rich_rows(), FIRST if is_over else LIVE, contacts=build_contacts(rich_contacts()),
        peaks=build_peaks(rich_peaks(), ATTEMPTS, LISTED, WORDS),
        cooldowns=build_cooldowns(night, PHASES, is_over=is_over),
    )


def said(html: str) -> str:
    text = " ".join(visible_text(html).split())
    return re.sub(r" ([,.])", r"\1", text)


def section(html: str) -> str:
    found = re.search(
        r'<section class="band alt" id="cooldowns-raid">(.*?)</section>', html, re.S
    )
    assert found is not None
    return found.group(1)


def rows(html: str, card: str) -> list[list[str]]:
    """The rows of one card's table, with the text of each cell."""
    table = section(html).split(f'id="{card}"')[1].split("</table>")[0]
    return [
        [said(cell) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        for row in table.split("<tbody>")[1].split("</tr>") if "<tr" in row
    ]


def method(html: str) -> str:
    return said(html.split('id="methode"')[1])


@pytest.mark.parametrize("is_over", [True, False], ids=["over", "followed"])
@pytest.mark.parametrize("night", EVERY_NIGHT, ids=["marked", "covered", "alone", "silent"])
def test_the_section_keeps_the_page_rules_and_speaks_french(
    night: NightCooldowns, is_over: bool
) -> None:
    html = page(night, is_over=is_over)

    assert_self_contained(html, followed=not is_over)
    assert ENGLISH.findall(visible_text(html)) == []
    targets = set(re.findall(r'data-tip="([^"]+)"', html))
    assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))


def test_the_section_follows_the_peaks() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page(rich_cooldowns()))

    assert ids[ids.index("pics") + 1] == "cooldowns-raid"


def test_it_opens_on_the_moment_left_barest() -> None:
    text = said(section(page(rich_cooldowns())))

    assert (
        "De 1:45 à 1:55, en P2, 69 % des kills proches posent un cooldown de raid. "
        "Nous : 1 pull sur 6. dérivé"
    ) in text
    assert "« Peu couvert » : nous le couvrons plus de deux fois moins souvent qu'eux." in text
    assert "Ce n'est pas forcément une faute" in text


def test_a_moment_s_phase_is_named_with_its_turn_and_left_out_where_there_is_none() -> None:
    again = BARE.model_copy(update={"moment": Moment(Stage(2, 2), 10_000, 20_000), "covered": 3})
    unphased = BARE.model_copy(update={"moment": Moment(Stage(None), 10_000, 20_000)})

    assert "De 1:45 à 1:55, en P2, 2e passage, 69 %" in said(
        section(page(cooldowns_of(moments=(again,))))
    )
    text = said(section(page(cooldowns_of(moments=(unphased,)))))
    assert "De 1:45 à 1:55, 69 % des kills" in text
    assert "3 pulls sur 6" in said(section(page(cooldowns_of(moments=(again,)))))


def test_with_no_moment_marked_it_says_so_and_claims_no_more() -> None:
    html = page(covered_cooldowns())

    assert "Aucun de ces moments n'est marqué « peu couvert »." in said(section(html))
    assert "peu couvert par nous" not in said(section(html))
    assert "Sur fond rouge" not in said(section(html))


def test_while_a_night_is_followed_there_is_no_mark_and_the_page_says_why() -> None:
    html = page(rich_cooldowns(), is_over=False)
    text = said(section(html))

    assert "Pas de marque avant la fin de la soirée" in text
    assert "peu couvert" not in text.lower()
    assert 'pk-ready' not in section(html) and 'cdz bare' not in section(html)
    assert "Un moment est peu couvert quand" not in method(html)


def test_with_no_kill_it_shows_our_lines_and_says_what_is_missing() -> None:
    html = page(lone_cooldowns())
    text = said(section(html))

    assert "Aucun kill de référence : on ne sait pas quels moments ils couvrent." in text
    assert "Kills" not in text.replace("Aucun kill", "")
    assert 'id="raid-lignes"' in html
    assert 'id="raid-moments"' not in html and 'id="raid-joueurs"' not in html
    assert section(html).count('class="cdc lone"') == 2
    assert "Cooldowns de raid : les moments." not in method(html)
    assert "Cooldowns de raid : où en étaient les nôtres." not in method(html)


@pytest.mark.parametrize(
    ("later", "words"),
    [
        (0, None),
        (1, "Les kills en ont un autre plus loin, qu'aucun de nos pulls n'a atteint"),
        (2, "Les kills en ont 2 autres plus loin, qu'aucun de nos pulls n'a atteints"),
    ],
)
def test_the_moments_further_than_our_pulls_are_counted(later: int, words: str | None) -> None:
    reaching = said(section(page(cooldowns_of(later=later))))
    short = said(section(page(cooldowns_of(moments=(), later=later))))

    assert "Nos pulls n'ont atteint aucun moment que la plupart des kills proches" in short
    for text in (reaching, short):
        assert (words in text) if words else ("plus loin" not in text)


def test_the_lines_draw_a_bar_a_side_with_what_was_pressed_in_its_tooltip() -> None:
    html = page(rich_cooldowns())

    assert section(html).count('<span class="cdb up"') == 2
    assert section(html).count('<span class="cdb down"') == 2
    assert said(tip_text(html, "tip-kills-0-1")) == (
        "Kills proches, 0:05 à 0:10 Cooldowns par pull : 3,0, sur 50 pulls encore en jeu "
        "Wings : 100 Long Hymn : 50"
    )
    assert said(tip_text(html, "tip-ours-0-0")).startswith("Nous, 15/12, 0:00 à 0:05")
    assert '<h4>P1</h4>' in section(html) and '<h4>P2</h4>' in section(html)


def test_the_moments_are_set_beside_the_kills() -> None:
    html = page(rich_cooldowns())

    assert rows(html, "raid-moments") == [
        [
            "P1, 0:05 à 0:25", "100 %", "8 sur 8", "3,0 dont moins de 0,1 de réduction",
            "1,2 dont 0 de réduction", "62 % Long Hymn 62 % Wings (jamais posé chez nous)",
        ],
        [
            "P2, 1:45 à 1:55 peu couvert", "69 %", "1 sur 6", "1,4 dont 0,5 de réduction",
            "0,2 dont 0,2 de réduction", "40 % Grand Dome 20 % Wings (jamais posé chez nous)",
        ],
    ]


def test_each_player_is_named_once_over_all_their_cooldowns() -> None:
    html = page(rich_cooldowns())

    assert rows(html, "raid-joueurs") == [
        ["Emberkin", "Long Hymn", "prêt 8×", "prêt 5× en recharge 1×", "1"],
        ["Bríala", "Grand Dome", "posé 3× prêt 5×", "posé 1× prêt 3× en recharge 2×", "4"],
        ["Emberkin", "Grand Dome", "prêt 8×", "prêt 3× en recharge 2× mort 1×", "2"],
        ["Long Hymn", "posé 7× prêt 1×", "en recharge 6×", "7"],
    ]
    # Left ready is on red in the marked moment alone.
    assert section(html).count('<span class="pk pk-ready">prêt') == 3
    assert "Sur fond rouge, il était prêt à un moment peu couvert." in said(section(html))


def test_a_cooldown_that_reached_no_pull_of_a_moment_has_a_dash() -> None:
    gone = BARE.model_copy(update={"states": {}})

    table = rows(page(cooldowns_of(moments=(gone,))), "raid-joueurs")

    assert [row[-2] for row in table] == ["—"] * 4


def test_a_cooldown_s_name_opens_what_it_does_and_its_base_cooldown() -> None:
    html = page(rich_cooldowns())

    assert said(tip_text(html, "tip-raid-1")) == (
        "Long Hymn Sert à soigner le raid. Recharge de base : 1 min 30 ou 2 min, sans les talents"
    )
    assert said(tip_text(html, "tip-raid-2")) == (
        "Grand Dome Sert à réduire les dégâts du raid. Recharge de base : 4 min, sans les talents"
    )


def test_the_method_states_the_rule_with_the_lines_the_code_applies() -> None:
    text = method(page(rich_cooldowns()))

    for line in (
        f"au moins {ANSWERED_PERCENT} % des kills encore dans la phase posent un cooldown de "
        f"raid à {NEAR_MS // 1000} s près",
        f"à {JOIN_MS // 1000} s au plus les unes des autres font un moment",
        f"au moins {MOST_PERCENT} % des kills passés par la phase en posent un dedans, à "
        f"{NEAR_MS // 1000} s près, et tant qu'au moins {MOST_PERCENT} % d'entre eux y sont encore",
        f"Une phase que moins de {MOST_PERCENT} % des kills proches atteignent n'en a pas.",
        "Ces seuils ont été choisis sur un seul boss.",
        "combien en avaient posé un à l'instant où ce pull a été perdu ?",
        f"au moins {LEAST_PULLS} de nos pulls l'ont atteint et que la part qui le couvre fait "
        f"moins de {BARE_PERCENT} % de celle des kills",
        "c'est supposé, le journal ne le dit pas",
        "un talent pas pris ressemble à un bouton jamais pressé",
        "le journal ne dit pas qui en a profité",
    ):
        assert line in text, line
    drawn = said(section(page(rich_cooldowns())))
    assert f"par tranche de {BAR_MS // 1000} s." in drawn
    assert f"Une barre demande au moins {BAR_PULLS} pulls encore là." in drawn
    assert f"Les {NAMED} cooldowns que le plus de kills posent" in said(
        tip_text(page(rich_cooldowns()), "tip-h-raid-favourites")
    )


def test_a_night_where_none_was_pressed_has_no_section_and_the_method_says_why() -> None:
    html = page(silent_cooldowns())

    assert 'id="cooldowns-raid"' not in html
    assert "la page n'a pas de bloc « Cooldowns de raid »" in method(html)
    assert "Cooldowns de raid : lesquels." not in method(html)


def test_the_section_never_says_a_cooldown_should_have_been_pressed() -> None:
    for night in (rich_cooldowns(), covered_cooldowns()):
        html = page(night)
        lines = re.findall(r"<li><b>Cooldowns de raid.*?</li>", html, re.S)
        tips = re.findall(r'id="(tip-(?:h-raid|raid|kills|ours)-[^"]+)"', html)
        text = said(" ".join([section(html), *lines, *(tip_text(html, each) for each in tips)]))

        assert "Prêt ne veut pas dire qu'il fallait le poser." in text
        # The one word of a duty is the disclaimer's.
        assert re.findall(r"sauv\w+|aurait\w*|fallait|devait|évit\w+", text, re.I) == ["fallait"]
````

Modify `tests/lab/test_night_opening.py`:

````diff
--- a/tests/lab/test_night_opening.py
+++ b/tests/lab/test_night_opening.py
@@ -242,6 +242,79 @@ def test_tonight_s_own_note_may_name_a_peak_that_enough_pulls_took(lab: Path) ->
     assert "Défensif actif au pic de Venom Bolt, en P2" in visible_text(work)
 
 
+HYMN = 64843
+"""Divine Hymn, which the core lists for a Holy Priest."""
+
+
+def a_healer_and_their_hymn(lab: Path, reports: tuple[str, ...]) -> None:
+    """The kills all press a hymn 50 s in. Ours is pressed in the first pull of each report
+    named, and the second leaves it."""
+    con = connect(lab / "lab.duckdb")
+    try:
+        con.execute("UPDATE players SET class_name = 'Priest', spec = 'Holy', role = 'healer'")
+        put(con, "casts", *(
+            {
+                "report_code": code, "fight_id": 1, "seq": 900, "ts": 1_050_000,
+                "event_type": "cast", "source_id": who, "ability_id": HYMN,
+            }
+            for code, who in (*((code, 11) for code in reports), ("k1", 21), ("k2", 21), ("k3", 21))
+        ))
+    finally:
+        con.close()
+
+
+HOLD = '''
+[[work]]
+title = "Couvrir la P1"
+why = "On y arrive à {covered.1}, les kills à {covered.1:kills}."
+measure = "covered.1"
+'''
+
+
+def test_the_raid_s_cooldowns_are_on_the_page_in_the_file_and_in_the_note(lab: Path) -> None:
+    a_healer_and_their_hymn(lab, ("n3", "n4"))
+    write_note(lab, "n4", work=HOLD)
+
+    written = write(lab)
+
+    found = json.loads(written.measures.read_text(encoding="utf-8"))
+    line = found["measures"][-1]
+    assert (line["key"], line["label"], line["nights"], line["kills"]) == (
+        "covered.1", "Moments couverts en P1", ["0,0 %", "50,0 %", "50,0 %"], "100,0 %"
+    )
+    assert (line["better"], line["badge"]) == ("higher", "derived")
+    html = html_of(written)
+    assert_self_contained(html)
+    section = html.split('id="cooldowns-raid"')[1].split("</section>")[0]
+    assert "Divine Hymn" in section and "Emberkin" in section
+    assert "posé 1×" in section and "prêt 1×" in section
+    assert "Кириллица" not in html
+    [work] = re.findall(r'<ol class="work">(.*?)</ol>', html, re.S)
+    assert re.search(r"On y arrive à\s+50,0 %\s*, les kills à\s+100,0 %", visible_text(work))
+    tip = visible_text(tip_text(html, "tip-m-covered-1"))
+    assert "Un moment est un passage que la plupart des kills proches couvrent" in tip
+
+
+def test_while_a_night_is_followed_its_cooldowns_are_drawn_and_not_judged(lab: Path) -> None:
+    a_healer_and_their_hymn(lab, ("n4",))
+
+    html = html_of(
+        write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=False)
+    )
+
+    assert_self_contained(html, followed=True)
+    section = html.split('id="cooldowns-raid"')[1].split("</section>")[0]
+    assert "Pas de marque avant la fin de la soirée" in section
+    assert "tirage" not in visible_text(tip_text(html, "tip-m-covered-1"))
+
+
+def test_a_night_with_no_raid_cooldown_pressed_has_no_section(lab: Path) -> None:
+    html = html_of(write(lab))
+
+    assert 'id="cooldowns-raid"' not in html
+    assert "la page n'a pas de bloc « Cooldowns de raid »" in " ".join(visible_text(html).split())
+
+
 def test_a_night_s_page_is_the_same_once_over_whether_it_was_followed_or_not(lab: Path) -> None:
     never_followed = html_of(write(lab))
 
````

Modify `tests/lab/test_night_page.py`:

````diff
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -42,10 +42,11 @@ from wowperf.lab.store import connect
 from wowperf.lab.wipe_calls import Suicide
 
 ENGLISH = re.compile(
-    r"\b(the|and|with|died|deaths|ready|cooldown|pressed|held|faded|unseen|unjudged"
+    r"\b(the|and|with|died|deaths|ready|cooldown(?! de raid)|pressed|held|faded|unseen|unjudged"
     r"|attrition|scripted|one_shot|median|mean|average)\b",
     re.IGNORECASE,
 )
+"""English left on a page. The raid says « un cooldown de raid », and that alone."""
 
 
 BADGES = {"mesuré", "dérivé", "déduit", "exploratoire"}
````

Modify `tests/lab/test_opening_model.py`:

````diff
--- a/tests/lab/test_opening_model.py
+++ b/tests/lab/test_opening_model.py
@@ -8,7 +8,7 @@ from wowperf.lab.figures import Spread
 from wowperf.lab.measures import Verdict
 from wowperf.lab.night_model import KeyFigures
 from wowperf.lab.notes import NoteStatus, Piece, WorkPoint
-from wowperf.lab.opening_model import build_opening
+from wowperf.lab.opening_model import COVERED_SENTENCE, build_opening
 
 BEST = reading("pull.best", "50,0 %", "40,0 %", "30,0 %")
 LOSS = reading("pull.loss", "2:00", "2:10", "2:20", verdict=Verdict.UNCLEAR, chance=40)
@@ -156,6 +156,18 @@ def test_a_followed_time_the_raid_now_passes_is_told_from_a_missing_one(
     assert point.is_passed is is_passed
 
 
+def test_what_a_moment_is_opens_on_its_measure_whatever_the_phase() -> None:
+    """Its label cannot say it, and no other measure has the words."""
+    covered = (reading("covered.1", "70,0 %"), reading("covered", "70,0 %"))
+    opening = build_opening(
+        measures(*covered, reading("pull.loss", "2:20"), reading("eggs.lost.1", "3,0 %")),
+        (), None, None,
+    )
+
+    assert opening.sentences == {"covered.1": COVERED_SENTENCE, "covered": COVERED_SENTENCE}
+    assert not any(letter.isdigit() for letter in COVERED_SENTENCE)
+
+
 def test_the_best_wipe_has_a_tooltip_only_where_a_note_names_it() -> None:
     named = (
         build_opening(NIGHT, EARLIER, note(summary="{pull.best}"), None),
````

Modify `tests/test_skills.py`:

````diff
--- a/tests/test_skills.py
+++ b/tests/test_skills.py
@@ -21,6 +21,7 @@ from wowperf.domain.report.opening import parse_run_note
 from wowperf.lab.base_measures import death_key
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.contacts_model import build_contacts
+from wowperf.lab.cooldown_moments import covered_key
 from wowperf.lab.measures import MeasuredAbility, NightMeasures
 from wowperf.lab.night import NOTES
 from wowperf.lab.night_measures import as_json, read_night_measures
@@ -327,9 +328,11 @@ def test_the_note_skill_names_every_measure_any_boss_has(tmp_path: Path) -> None
         key=death_key(None, 900), ability_id=900, name=None, phase_id=None, phase=None
     )
     keys |= {unphased.key, *(peak_key(each) for each in (*measures.abilities, unphased))}
+    # Nobody here has a raid cooldown to press.
+    keys |= {covered_key(2), covered_key(None)}
     keys = {re.sub(r"\.2\b", ".N", key).replace("900", "<ability id>") for key in keys}
 
-    assert len(keys) == 11
+    assert len(keys) == 13
     assert sorted(key for key in keys if f"| `{key}` |" not in text) == []
 
 
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_cooldowns_page.py` | 25 failed | `TypeError: render_night_page() takes from 4 to 6 positional arguments but 7 were given` |
| `tests/lab/test_night_opening.py` | 3 failed, 24 passed | the page has no such section, its method says nothing of it, and a note that follows `covered.1` is refused |
| `tests/lab/test_night_page.py` | 56 failed | the same `TypeError`: `openings.py`, which they share, gives the page one thing more |
| `tests/lab/test_opening_model.py` | 1 error | `ImportError: cannot import name 'COVERED_SENTENCE'` |
| `tests/test_skills.py` | 1 failed, 22 passed | `AssertionError`: the note's guide names neither `covered` nor `covered.N` |

The end-to-end test is not among them: it spends points and waits for the owner's yes. Lint and types read it like any
other file.

- [ ] **Step 3: Write the code**

Modify `.claude/skills/drafting-a-lab-note/SKILL.md`:

````diff
--- a/.claude/skills/drafting-a-lab-note/SKILL.md
+++ b/.claude/skills/drafting-a-lab-note/SKILL.md
@@ -77,6 +77,8 @@ never writes a note itself.
 | `death.<ability id>` | the same on a boss that names no phase, for ten minutes of pull |
 | `ready.N.<ability id>` | at the ability's peak, the blow on half the raid or more that would take most of a life: the share of the players it struck, tanks aside, who had a defensive of their own up; the kills' are read at the moments our pulls were still there; measured where at least three of our pulls took the peak and at least half of the kills still in the phase took it too, or half of our own pulls where no kill was; where a validated note of the night before follows it, from tonight's first peak on, so one pull of tonight must still take it |
 | `ready.<ability id>` | the same on a boss that names no phase |
+| `covered.N` | of the moments of the phase that most of the kills near us answer with a raid cooldown, the share our pulls answer too, before their loss; a pull counts for the moments it reached, the kills' are read at the moments our pulls were lost, and the nights before at this night's moments; measured where one of our pulls reached such a moment |
+| `covered` | the same on a boss that names no phase |
 
 `N` is the log's own number for a phase, not always the raid's: the `label` says whether it is P1,
 P2 or an intermission, and the note says what the label says. A mechanic adds its own measures,
@@ -154,6 +156,11 @@ well above ours, a point can be about having a defensive for that moment, follow
 It says who was covered, not that it would have saved them, and the page names the players and what
 each had left; the file does not.
 
+A `covered.` measure well under the kills' says that we leave one of their moments with no raid cooldown.
+The page says which, and who had one ready; the file does not. A point can ask for one there, followed by
+that measure. Nothing shows that it would have saved a pull, and keeping them for later can be the plan:
+ask the raid leader before you write it.
+
 Three points are usually enough, and five are too many to work on in one night. Give each point
 **one** `measure`: the one that would show next week whether it worked. A point that no measure
 follows is allowed, leaves `measure` out, and is marked `exploratoire`.
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -9,7 +9,12 @@ from typing import NamedTuple
 import duckdb
 
 from wowperf.adapters.cache.disk import write_atomically
-from wowperf.adapters.config.toml import load_defensives, load_externals
+from wowperf.adapters.config.toml import (
+    load_defensives,
+    load_externals,
+    load_roles,
+    load_throughput_cooldowns,
+)
 from wowperf.domain.season import Defensives, Externals
 from wowperf.lab.base_measures import PhaseFacts, phase_names
 from wowperf.lab.boss_life_model import LifeRows, build_boss_life
@@ -19,6 +24,8 @@ from wowperf.lab.card_rows import read_card_rows
 from wowperf.lab.cards import build_deaths
 from wowperf.lab.contact_rows import read_contacts
 from wowperf.lab.contacts_model import build_contacts
+from wowperf.lab.cooldown_rows import read_cooldowns, with_cooldowns
+from wowperf.lab.cooldowns_model import build_cooldowns
 from wowperf.lab.database import Connection, records
 from wowperf.lab.defensive_tips import NO_DEFENSIVES
 from wowperf.lab.glossary import NO_GLOSSARY, Glossary, load_defensive_sentences
@@ -42,6 +49,7 @@ from wowperf.lab.pages.render import render_night_page
 from wowperf.lab.peak_rows import read_peaks, with_peaks
 from wowperf.lab.peaks import deaths_behind
 from wowperf.lab.peaks_model import build_peaks
+from wowperf.lab.raid_cooldowns import load_raid_cooldowns
 from wowperf.lab.reductions import read_fatal_blows, read_removed
 from wowperf.lab.sections import read_mechanics
 from wowperf.lab.spell_facts import read_spells
@@ -312,6 +320,7 @@ def write_night_page(
     rules = load_boss_rules()
     base_defensives, externals = load_defensives(), load_externals()
     defensive_sentences = load_defensive_sentences()
+    raid_cooldowns = load_raid_cooldowns(externals, load_throughput_cooldowns(), load_roles())
     notes = database.parent / NOTES
     try:
         con = connect(database)
@@ -334,6 +343,8 @@ def write_night_page(
         )
         peaks = read_peaks(con, measures, base_defensives, asked)
         measures = with_peaks(measures, peaks)
+        cooldowns = read_cooldowns(con, measures, raid_cooldowns, rows.phases)
+        measures = with_cooldowns(measures, cooldowns)
         contacts = build_contacts(read_contacts(con, measures), is_over=is_over)
         lives = read_life(con, measures)
         earlier = [
@@ -364,7 +375,8 @@ def write_night_page(
         peaks, {pull.fight_id: pull.attempt for pull in page.pulls}, base_defensives,
         defensive_sentences,
     )
-    put_page(path, render_night_page(page, opening, deaths, life, last, ready))
+    raid = build_cooldowns(cooldowns, rows.phases, is_over=is_over)
+    put_page(path, render_night_page(page, opening, deaths, life, last, ready, raid))
     return NightPageFile(
         path=path, measures=figures, note=source,
         note_status=None if note is None else note.status, left_out=rows.left_out,
````

Modify `src/wowperf/lab/opening_model.py`:

````diff
--- a/src/wowperf/lab/opening_model.py
+++ b/src/wowperf/lab/opening_model.py
@@ -6,6 +6,7 @@ from collections.abc import Mapping, Sequence
 
 from wowperf.domain.base import Frozen
 from wowperf.lab.base_measures import ABILITY_DEATHS, ABILITY_ROWS
+from wowperf.lab.cooldown_moments import COVERED
 from wowperf.lab.figures import Spread
 from wowperf.lab.glossary import NO_GLOSSARY, Glossary
 from wowperf.lab.measures import (
@@ -31,6 +32,12 @@ KEYED_ABILITY = re.compile(r"(?:death|ready)\.(?:\d+\.)?(\d+)")
 """The key of one ability's deaths, in a phase or none, as `lab/base_measures.py` writes it, or
 of who was ready at its peak, as `lab/peaks.py` does."""
 
+COVERED_SENTENCE = (
+    "Un moment est un passage que la plupart des kills proches couvrent avec un cooldown de raid. "
+    "Sur ceux que nos pulls ont atteints, la part où nous en posons un aussi, avant la perte."
+)
+"""What the measure of `lab/cooldown_moments.py` counts, which its label cannot say."""
+
 
 class Earlier(Frozen):
     """A night before the page's, and its value of each of the header's figures."""
@@ -80,8 +87,9 @@ class Opening(Frozen):
     Without a note, `status` and `headline` are None and the page opens on the boss's name.
     `unread` counts the pulls of `nights` that a mechanic's measures leave out.
     `tips` is every measure drawn, each with one tooltip however often it is named, and
-    `sentences` says what the ability does that a measure is about, by the measure's
-    key. The four last fields are the rules' own figures, for the method to state."""
+    `sentences` says what the ability does that a measure is about, or what the measure counts
+    where its label cannot, by the measure's key. The four last fields are the rules' own
+    figures, for the method to state."""
 
     nights: tuple[Night, ...]
     kills: int
@@ -113,9 +121,12 @@ def _is_passed(measure: str | None, readings: Mapping[str, Reading]) -> bool:
 
 
 def _sentences(readings: Sequence[Reading], glossary: Glossary) -> dict[str, str]:
-    """What the ability does that a measure is about, where the glossary says it."""
+    """What the ability does that a measure is about, where the glossary says it, and what a
+    moment covered is."""
     found = {}
     for reading in readings:
+        if reading.key.split(".")[0] == COVERED:
+            found[reading.key] = COVERED_SENTENCE
         keyed = KEYED_ABILITY.fullmatch(reading.key)
         sentence = None if keyed is None else glossary.spell(int(keyed[1]))
         if sentence is not None:
````

Create `src/wowperf/lab/pages/cooldowns.css`:

````css
.cdl{display:grid;grid-template-columns:52px minmax(0,1fr);gap:0 8px;font-size:13px;color:var(--ink2);margin-bottom:14px}
.cds{display:flex;flex-direction:column;justify-content:space-evenly;font-weight:600}
.cdc{position:relative;height:150px;border-left:1px solid var(--line)}
.cdc::after{content:"";position:absolute;left:0;right:0;top:50%;border-top:1px solid var(--ink2)}
.cdb{position:absolute;height:50%;padding:0 1px;display:flex}
.cdb i{display:block;width:100%}
.cdb.up{top:0;align-items:flex-end}
.cdb.up i{background:var(--kr);border-radius:3px 3px 0 0}
.cdb.down{top:50%;align-items:flex-start}
.cdb.down i{background:var(--n1);border-radius:0 0 3px 3px}
.cdb:hover i{opacity:.75}
.cdc.lone{height:75px}
.cdc.lone::after{top:0}
.cdc.lone .cdb.down{top:0;height:100%}
.cdz{position:absolute;top:0;bottom:0;background:var(--line);opacity:.7}
.cdz.bare{background:color-mix(in srgb,var(--bad) 20%,transparent);opacity:1}
.cdx{position:relative;height:20px;grid-column:2}
.cdx span{position:absolute;top:2px;transform:translateX(-50%);white-space:nowrap}
.cdk{display:inline-block;width:16px;height:10px;border-radius:3px;margin-right:6px;background:var(--line)}
.cdk.bare{background:color-mix(in srgb,var(--bad) 20%,transparent)}
.cdw{white-space:nowrap}
#raid-joueurs tbody th{vertical-align:middle;border-top:1px solid var(--rule)}
````

Create `src/wowperf/lab/pages/cooldowns.html.j2`:

````jinja
{#- The raid cooldowns' section of a night page, its part of the method and its tooltips, in French. -#}
{% import "kit.html.j2" as kit %}
{% import "deaths.html.j2" as death %}
{% macro kills() %}<span class="nl nt-kills"><i class="sw"></i>Kills proches</span>{% endmacro %}
{% macro where(each) %}{% if each.phase %}{{ each.phase }}{% if each.turn > 1 %}, {{ kit.ordinal(each.turn) }} passage{% endif %}{% endif %}{% endmacro %}
{% macro spell(each) %}<span class="q" tabindex="0" data-tip="{{ each.tip_id }}">{{ kit.icon(each.icon) }}{{ each.name }}</span>{% endmacro %}
{% macro state_word(state) %}{% if state == "pressed" %}posé{% elif state == "ready" %}prêt{% elif state == "recharging" %}en recharge{% else %}mort{% endif %}{% endmacro %}
{% macro state_class(state, is_bare) %}{% if state == "pressed" %}pk-used{% elif state == "ready" and is_bare %}pk-ready{% else %}pk-active{% endif %}{% endmacro %}
{% macro later(cooldowns) %}{% if cooldowns.later == 1 %}Les kills en ont un autre plus loin, qu'aucun de nos pulls n'a atteint cette soirée.{% elif cooldowns.later %}Les kills en ont {{ cooldowns.later }} autres plus loin, qu'aucun de nos pulls n'a atteints cette soirée.{% endif %}{% endmacro %}
{% macro lead(cooldowns) %}
{% set gap = cooldowns.widest %}
{% if not cooldowns.kills %}
<p><b>Aucun kill de référence : on ne sait pas quels moments ils couvrent.</b></p>
{% elif not cooldowns.moments %}
<p><b>Nos pulls n'ont atteint aucun moment que la plupart des kills proches couvrent.</b> {{ later(cooldowns) }}</p>
{% elif gap %}
<p class="lede">De {{ gap.start }} à {{ gap.end }}{% if gap.phase %}, en {{ where(gap) }}{% endif %}, {{ gap.kills_share }} des kills proches posent un cooldown de raid. Nous : {{ gap.covered }} pull{{ "s" if gap.covered > 1 }} sur {{ gap.pulls }}. {{ kit.badge("derived") }}</p>
{% elif cooldowns.is_over %}
<p><b>Aucun de ces moments n'est marqué « peu couvert ».</b></p>
{% endif %}
{% if cooldowns.moments %}
<p class="note">Un moment est un passage du combat que la plupart des kills proches couvrent avec un cooldown de raid, de soin ou de réduction. {% if cooldowns.is_over %}« Peu couvert » : nous le couvrons plus de deux fois moins souvent qu'eux. Ce n'est pas forcément une faute : les garder pour plus tard est parfois le plan.{% else %}Pas de marque avant la fin de la soirée : regardé après chaque pull, un écart finit toujours par paraître large.{% endif %}</p>
{% endif %}
{% endmacro %}
{% macro side(bars, name, direction, width) %}{% for bar in bars %}<span class="cdb {{ direction }}" style="left:{{ bar.left }}%;width:{{ width }}%" data-tip="{{ bar.tip_id }}"><i style="height:{{ bar.height }}%"></i></span>{% endfor %}{% endmacro %}
{% macro charts(cooldowns) %}
<div class="card chart" id="raid-lignes">
<h3>Quand ils partent {{ kit.badge("measured") }}</h3>
<p class="legend">{% if cooldowns.kills %}{{ kills() }}{% endif %}{{ kit.night_label(cooldowns.night) }}{% if cooldowns.moments %}<span><i class="cdk"></i>moment des kills</span>{% if cooldowns.widest %}<span><i class="cdk bare"></i>peu couvert par nous</span>{% endif %}{% endif %}</p>
<p class="note">Cooldowns de raid posés par pull encore en jeu, par tranche de {{ cooldown_rules.bar_seconds }} s.{% if cooldowns.kills %} Les kills au-dessus, nous en dessous.{% endif %} Une barre demande au moins {{ cooldown_rules.bar_pulls }} pulls encore là.</p>
{% for chart in cooldowns.charts %}
{% if chart.phase %}
<h4>{{ where(chart) }}</h4>
{% endif %}
<div class="cdl"><span class="cds">{% if cooldowns.kills %}<span>Kills</span>{% endif %}<span>Nous</span></span><div class="cdc{{ ' lone' if not cooldowns.kills }}">{% for zone in chart.zones %}<span class="cdz{{ ' bare' if zone.is_bare }}" style="left:{{ zone.left }}%;width:{{ zone.width }}%"></span>{% endfor %}{{ side(chart.kills, "kills", "up", chart.width) }}{{ side(chart.ours, "ours", "down", chart.width) }}</div><div class="cdx">{% for tick in chart.ticks %}<span style="left:{{ tick.left }}%">{{ tick.clock }}</span>{% endfor %}</div></div>
{% endfor %}
</div>
{% endmacro %}
{% macro spent(presses, reducing) %}{{ kit.value(presses) }}<br><small>dont {{ reducing }} de réduction</small>{% endmacro %}
{% macro moments(cooldowns) %}
<div class="card scroll" id="raid-moments">
<h3>Moment par moment {{ kit.badge("derived") }}</h3>
<p class="note">Les kills sont lus aux instants où nos pulls étaient encore en jeu : un pull perdu au milieu d'un moment n'est comparé qu'à ce qu'ils avaient posé jusque-là.</p>
<table class="stack">
<thead><tr><th rowspan="2">Moment</th><th colspan="2">{{ kit.ask("En posent au moins un", "tip-h-raid-covered") }}</th><th colspan="2">{{ kit.ask("Cooldowns par pull", "tip-h-raid-spent") }}</th><th rowspan="2">{{ kit.ask("Ce que les kills posent", "tip-h-raid-favourites") }}</th></tr>
<tr>{% for _ in range(2) %}<th class="num">{{ kills() }}</th><th class="num">{{ kit.night_label(cooldowns.night) }}</th>{% endfor %}</tr></thead>
<tbody>
{% for row in cooldowns.moments %}
<tr><td data-l="Moment">{% if row.phase %}{{ where(row) }}, {% endif %}<b class="cdw">{{ row.start }} à {{ row.end }}</b>{% if row.is_bare %}<br><span class="pk pk-ready cdw">peu couvert</span>{% endif %}</td><td class="num" data-l="Kills qui en posent un">{{ kit.value(row.kills_share) }}</td><td class="num" data-l="Nos pulls qui en posent un">{{ kit.value(row.covered) }} <small>sur {{ row.pulls }}</small></td><td class="num" data-l="Cooldowns par pull, kills">{{ spent(row.kills_presses, row.kills_reducing) }}</td><td class="num" data-l="Cooldowns par pull, nous">{{ spent(row.presses, row.reducing) }}</td><td data-l="Ce que les kills posent">{% for each in row.favourites %}<span class="ch"><b>{{ each.share }}</b> {{ spell(each.spell) }}{% if not each.is_ours %} <small>(jamais posé chez nous)</small>{% endif %}</span>{% if not loop.last %} {% endif %}{% endfor %}</td></tr>
{% endfor %}
</tbody>
</table>
{% if cooldowns.later %}
<p class="note">{{ later(cooldowns) }}</p>
{% endif %}
</div>
{% endmacro %}
{% macro holders(cooldowns, deaths) %}
<div class="card scroll" id="raid-joueurs">
<h3>Nos cooldowns, un par un {{ kit.badge("inferred") }}</h3>
<p class="note">Une ligne par cooldown de raid. Pour chaque moment : dans combien de pulls il a été posé, et sinon où il en était quand le moment s'ouvre.{% if cooldowns.widest %} Sur fond rouge, il était prêt à un moment peu couvert.{% endif %} Prêt ne veut pas dire qu'il fallait le poser.</p>
<table class="stack pm">
<thead><tr><th>Joueur</th><th>Cooldown de raid</th>{% for row in cooldowns.moments %}<th class="num">{% if row.phase %}{{ where(row) }}<br>{% endif %}<small class="cdw">{{ row.start }} à {{ row.end }}</small></th>{% endfor %}<th class="num">{{ kit.ask("Fois posé", "tip-h-raid-times") }}</th></tr></thead>
<tbody>
{% for holder in cooldowns.holders %}
{% for row in holder.cooldowns %}
<tr>{% if loop.first %}<th scope="row" rowspan="{{ holder.cooldowns | length }}">{{ death.player_link(deaths, holder.player, holder.server) }}</th>{% endif %}<td data-l="Cooldown de raid">{{ spell(row.spell) }}</td>{% for cell in row.cells %}{% set moment = cooldowns.moments[loop.index0] %}<td class="num" data-l="{{ moment.start }} à {{ moment.end }}">{% for each in cell %}<span class="pk {{ state_class(each.state, moment.is_bare) }}">{{ state_word(each.state) }} {{ each.pulls }}×</span>{% if not loop.last %}<br>{% endif %}{% else %}<span class="z">—</span>{% endfor %}</td>{% endfor %}<td class="num" data-l="Fois posé">{{ row.times }}</td></tr>
{% endfor %}
{% endfor %}
</tbody>
</table>
</div>
{% endmacro %}
{% macro section(cooldowns, deaths) %}
{% if cooldowns.is_drawn %}
<section class="band alt" id="cooldowns-raid">
<div class="wrap">
<h2>Cooldowns de raid</h2>
{{ lead(cooldowns) }}
{% if cooldowns.charts %}
{{ charts(cooldowns) }}
{% endif %}
{% if cooldowns.moments %}
{{ moments(cooldowns) }}
{{ holders(cooldowns, deaths) }}
{% endif %}
</div>
</section>
{% endif %}
{% endmacro %}
{% macro method(cooldowns) %}
{% if not cooldowns.is_drawn %}
<li><b>Cooldowns de raid.</b> Personne n'en a posé avant la perte d'un pull de cette soirée : la page n'a pas de bloc « Cooldowns de raid ».</li>
{% else %}
<li><b>Cooldowns de raid : lesquels.</b> Ceux que le projet liste comme une réponse pour tout le groupe, et ceux que le lab y ajoute pour un raid. Ceux de soin ne comptent que chez un soigneur, sauf quand la liste dit autrement. Chacun compte pour un, quelle que soit sa force, et où qu'il soit posé : le journal ne dit pas qui en a profité.</li>
{% if cooldowns.kills %}
<li><b>Cooldowns de raid : les moments.</b> Lus sur les kills proches, dans chaque phase, depuis son ouverture. Une seconde est couverte quand au moins {{ cooldown_rules.answered_percent }} % des kills encore dans la phase posent un cooldown de raid à {{ cooldown_rules.near_seconds }} s près. Des secondes couvertes à {{ cooldown_rules.join_seconds }} s au plus les unes des autres font un moment. Il est gardé quand au moins {{ cooldown_rules.most_percent }} % des kills passés par la phase en posent un dedans, à {{ cooldown_rules.near_seconds }} s près, et tant qu'au moins {{ cooldown_rules.most_percent }} % d'entre eux y sont encore. Une phase que moins de {{ cooldown_rules.most_percent }} % des kills proches atteignent n'en a pas. Ces seuils ont été choisis sur un seul boss.</li>
<li><b>Cooldowns de raid : couvrir un moment.</b> Un pull le couvre s'il pose un cooldown de raid dedans, à {{ cooldown_rules.near_seconds }} s près, avant sa perte ; il compte s'il était encore en jeu quand le moment s'ouvre. Pour les kills, chacun de ces pulls repose la question : combien en avaient posé un à l'instant où ce pull a été perdu ? La part est la moyenne de ces réponses.{% if cooldowns.is_over %} Un moment est peu couvert quand au moins {{ cooldown_rules.least_pulls }} de nos pulls l'ont atteint et que la part qui le couvre fait moins de {{ cooldown_rules.bare_percent }} % de celle des kills.{% endif %}</li>
{% endif %}
{% if cooldowns.moments %}
<li><b>Cooldowns de raid : où en étaient les nôtres.</b> Posé : pressé dans le moment. Sinon, quand le moment s'ouvre : mort, si le joueur l'était et n'a rien lancé depuis ; prêt, si le bouton n'avait pas encore servi dans le pull, ou si son temps de recharge de base était passé ; en recharge dans les autres cas. Avec un talent qui raccourcit la recharge, la page peut donc dire « en recharge » d'un bouton revenu, jamais l'inverse. Pas encore servi vaut prêt parce que le jeu rend ces cooldowns entre deux pulls : c'est supposé, le journal ne le dit pas. Un cooldown de raid que son joueur n'a pas pressé de la soirée n'est pas dans le tableau : un talent pas pris ressemble à un bouton jamais pressé.</li>
{% endif %}
{% endif %}
{% endmacro %}
{% macro bar_tips(bars, name) %}
{% for bar in bars %}
{% call kit.tip(bar.tip_id) %}<b>{{ name }}, {{ bar.start }} à {{ bar.end }}</b><br>Cooldowns par pull : {{ bar.rate }}, sur {{ bar.pulls }} pulls encore en jeu{% for each in bar.pressed %}<br>{{ each.name }} : {{ each.times }}{% endfor %}{% endcall %}
{% endfor %}
{% endmacro %}
{% macro tips(cooldowns) %}
{% if cooldowns.moments %}
{% call kit.tip("tip-h-raid-covered") %}Kills : la part qui pose au moins un cooldown de raid dans le moment, lue aux instants où nos pulls ont été perdus. Nous : les pulls qui en posent un avant leur perte, sur ceux encore en jeu quand le moment s'ouvre.{% endcall %}
{% call kit.tip("tip-h-raid-spent") %}Tous les cooldowns de raid posés dans le moment, en moyenne. Dessous, ceux qui réduisent les dégâts ; les autres soignent.{% endcall %}
{% call kit.tip("tip-h-raid-favourites") %}Les {{ cooldown_rules.named }} cooldowns que le plus de kills posent dans le moment, lus aux mêmes instants, et la part des kills qui les posent.{% endcall %}
{% call kit.tip("tip-h-raid-times") %}Sur toute la soirée, avant la perte de chaque pull.{% endcall %}
{% endif %}
{% for each in cooldowns.tips %}
{% call kit.tip(each.spell.tip_id) %}<b>{{ kit.icon(each.spell.icon) }}{{ each.spell.name }}</b><br>{% if each.reduces %}Sert à réduire les dégâts du raid.{% else %}Sert à soigner le raid.{% endif %}<br>Recharge de base : {{ each.cooldowns | join(" ou ") }}, sans les talents{% endcall %}
{% endfor %}
{% for chart in cooldowns.charts %}
{{ bar_tips(chart.kills, "Kills proches") }}
{{ bar_tips(chart.ours, "Nous, " ~ cooldowns.night.label) }}
{% endfor %}
{% endmacro %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -2,6 +2,7 @@
 {% import "opening.html.j2" as start %}
 {% import "contacts.html.j2" as contact %}
 {% import "peaks.html.j2" as peak %}
+{% import "cooldowns.html.j2" as raid %}
 {% import "deaths.html.j2" as death %}
 {% import "boss_life.html.j2" as boss_life %}
 {% import "last_pull.html.j2" as last_pull %}
@@ -17,6 +18,7 @@
 {% include "opening.css" %}
 {% include "contacts.css" %}
 {% include "peaks.css" %}
+{% include "cooldowns.css" %}
 {% include "deaths.css" %}
 {% include "boss_life.css" %}
 {% for mechanic in mechanics %}
@@ -94,6 +96,7 @@
 {{ boss_life.section(life) }}
 {{ contact.section(page.contacts, page.spells, opening, deaths) }}
 {{ peak.section(peaks, page.spells, deaths) }}
+{{ raid.section(cooldowns, deaths) }}
 <section class="band" id="defensifs">
 <div class="wrap">
 <h2>Défensifs à chaque mort</h2>
@@ -176,12 +179,13 @@
 {{ contact.method(page.contacts, opening) }}
 {{ peak.method(peaks) }}
 {% endif %}
+{{ raid.method(cooldowns) }}
 {{ kit.tooltips_method(page.reviewed, mobs=life.mobs) }}
 <li><b>Chiffres.</b> Une médiane et sa plage, sur les pulls du boss à la difficulté de son premier pull. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas. Exploratoire : requête écrite en séance, non testée.</li>
 {% for section in page.mechanics if section.view is not none %}
 {% include section.name ~ "/night_method.html.j2" %}
 {% endfor %}
-<li><b>Ce qui n'est pas ici.</b> Toutes nos soirées côte à côte, et leur détail face aux kills d'autres guildes, sont sur la page du boss, que <code>wowperf lab boss</code> écrit. Les recharges de groupe aux moments les plus lourds viendront avec les prochaines étapes du lab.</li>
+<li><b>Ce qui n'est pas ici.</b> Toutes nos soirées côte à côte, et leur détail face aux kills d'autres guildes, sont sur la page du boss, que <code>wowperf lab boss</code> écrit.</li>
 </ul>
 </div>
 </section>
@@ -212,6 +216,7 @@
 {{ kit.spell_tips(page.spells, "cette soirée") }}
 {{ contact.tips(page.contacts) }}
 {{ peak.tips(peaks) }}
+{{ raid.tips(cooldowns) }}
 {{ boss_life.tips(life) }}
 {% if deaths %}
 {{ death.tips(deaths, page) }}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -13,6 +13,7 @@ from wowperf.lab.boss_life_model import LIFE_RULES, BossLifeView
 from wowperf.lab.boss_model import BossPage
 from wowperf.lab.cards import CARD_RULES, DeathsView
 from wowperf.lab.contacts_model import CONTACT_RULES
+from wowperf.lab.cooldowns_model import COOLDOWN_RULES, NO_COOLDOWNS, CooldownsView
 from wowperf.lab.death_classes import CLASS_RULES
 from wowperf.lab.figures import is_zero
 from wowperf.lab.last_pull import LastPull
@@ -65,6 +66,7 @@ def _environment(plugged: tuple[Mechanic[Any, Any], ...]) -> Environment:
     made.globals["card_rules"] = CARD_RULES
     made.globals["life_rules"] = LIFE_RULES
     made.globals["peak_rules"] = PEAK_RULES
+    made.globals["cooldown_rules"] = COOLDOWN_RULES
     made.tests["zero"] = is_zero
     return made
 
@@ -72,14 +74,17 @@ def _environment(plugged: tuple[Mechanic[Any, Any], ...]) -> Environment:
 def render_night_page(
     page: NightPage, opening: Opening, deaths: DeathsView | None, life: BossLifeView,
     last: LastPull | None = None, peaks: PeaksView = NO_PEAKS,
+    cooldowns: CooldownsView = NO_COOLDOWNS,
 ) -> str:
     """One self-contained page: one inline script that only shows, hides and places what is on
     it. `deaths` is its second view, None on a night with no death to show, and `life` its
     section on the boss's life. `last` is the pull that just ended, None unless the night is
     being followed: the page then opens on it, and its script also reads the page again.
-    `peaks` is its section on who was ready, drawn where the night has a peak."""
+    `peaks` is its section on who was ready, drawn where the night has a peak, and `cooldowns` the
+    one on the raid's cooldowns, drawn where one was pressed."""
     return environment().get_template("night.html.j2").render(
-        page=page, opening=opening, deaths=deaths, life=life, last=last, peaks=peaks
+        page=page, opening=opening, deaths=deaths, life=life, last=last, peaks=peaks,
+        cooldowns=cooldowns,
     )
 
 
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh all`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 6,823 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  .claude/skills/drafting-a-lab-note/SKILL.md \
  src/wowperf/lab/night.py \
  src/wowperf/lab/opening_model.py \
  src/wowperf/lab/pages/cooldowns.css \
  src/wowperf/lab/pages/cooldowns.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/render.py \
  tests/e2e/test_lab_e2e.py \
  tests/lab/openings.py \
  tests/lab/test_cooldowns_page.py \
  tests/lab/test_night_opening.py \
  tests/lab/test_night_page.py \
  tests/lab/test_opening_model.py \
  tests/test_skills.py
```

Commit message:

```
Draw the raid's cooldowns on the night page

The second series of waves costs us as much as the kills near us, and
seven in ten of them answer it with a raid cooldown. None of our 21
pulls of 23 December did, with four of them ready. The page said what
killed and who was covered, and nothing of that.
```

### Task 6: The real nights and the outcome

The code is done. A judgement is not done until real nights have exercised it: this task reads our five nights and
records how often each state occurred. The controller runs it itself. `lab-data/` and `out/` are ignored by git, so
they are in the main checkout alone: give their full paths.

**Files:**
- Modify: `docs/plans/2026-12-26-lab-raid-cooldowns-design.md` (its status and its outcome)
- Scratchpad only: `states.py`, `pages.py`, a copy of the database

**Interfaces:**
- Consumes: `read_cooldowns`, `with_cooldowns`, `load_raid_cooldowns`, `write_night_page`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Count each state on every night**

Every row is already stored, so nothing is loaded again. Save as `states.py`:

````python
"""Throwaway: what the raid cooldowns' block holds of each night, on a database opened read-only.

states.py <lab.duckdb> <our report>:<encounter>...    Prints counts, and no player's name.
"""
import sys
import time
from collections import Counter

import duckdb

from wowperf.adapters.config.toml import load_externals, load_roles, load_throughput_cooldowns
from wowperf.lab.cooldown_rows import read_cooldowns, with_cooldowns
from wowperf.lab.figures import clock
from wowperf.lab.night import read_phases
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.raid_cooldowns import load_raid_cooldowns

MYTHIC = 5
con = duckdb.connect(sys.argv[1], read_only=True)
listed = load_raid_cooldowns(load_externals(), load_throughput_cooldowns(), load_roles())
total: Counter[str] = Counter()
for each in sys.argv[2:]:
    code, encounter = each.split(":")
    measures = read_night_measures(con, code, int(encounter), "the boss", MYTHIC, ())
    began = time.perf_counter()
    night = read_cooldowns(con, measures, listed, read_phases(con, int(encounter), MYTHIC))
    took = time.perf_counter() - began
    reading = night.reading
    print(
        f"{code}: {took:.2f} s, {night.kills} kills, {len(reading.charts)} time lines, "
        f"{len(reading.moments)} moments and {reading.later} later, "
        f"{len(reading.pressed)} cooldowns of ours"
    )
    for found in reading.moments:
        states: Counter[str] = Counter()
        for row in found.states.values():
            states.update({state.value: pulls for state, pulls in row.items()})
        total.update(states)
        print(
            f"  {clock(found.opens_ms + found.moment.from_ms)}-"
            f"{clock(found.opens_ms + found.moment.to_ms)}: kills {found.kills_share:.0f} %, "
            f"ours {found.covered} of {found.pulls}, a pull {found.kills_spent.presses:.1f} / "
            f"{found.spent.presses:.1f}, {dict(sorted(states.items()))}"
            f"{', marked' if found.is_bare else ''}"
        )
    for line in with_cooldowns(measures, night).readings:
        if line.key.startswith("covered"):
            verdict = "none" if line.verdict is None else f"{line.verdict.value}, {line.chance} %"
            print(f"  {line.key}: {line.nights[-1]}, kills {line.kills}, verdict {verdict}")
print(f"every state: {dict(sorted(total.items()))}")
````

Run it on a copy of the owner's database, `cp`'d with the `notes/` folder beside it into an empty directory of the
scratchpad:

```
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -B <scratchpad>/states.py <the copy> \
  zNK6kt9XrGaMLpTc:3492 jMB8vZQWh7N6PyD1:3492 znq6apbDhYkWRmJ9:3492 QMmNFVjCrzKHLdkn:3492 \
  XYPqZwa1ArTkt76d:3429
```

Expected, as the throwaway copy gave it on 2026-12-26, the times aside:

```
zNK6kt9XrGaMLpTc: 0.15 s, 50 kills, 2 time lines, 4 moments and 6 later, 13 cooldowns of ours
  0:05-0:53: kills 100 %, ours 24 of 25, a pull 5.0 / 4.3, {'pressed': 107, 'ready': 218}
  1:40-1:53: kills 96 %, ours 22 of 23, a pull 2.6 / 4.4, {'pressed': 101, 'ready': 117, 'recharging': 81}
  2:09-2:31: kills 78 %, ours 4 of 18, a pull 1.4 / 0.3, {'dead': 2, 'pressed': 5, 'ready': 82, 'recharging': 145}, marked
  3:14-3:41: kills 96 %, ours 7 of 7, a pull 5.8 / 5.6, {'dead': 1, 'pressed': 39, 'ready': 11, 'recharging': 40}
  covered.1: 75,8 %, kills 92,5 %, verdict none
  covered.2: 100,0 %, kills 96,3 %, verdict none
jMB8vZQWh7N6PyD1: 0.13 s, 50 kills, 2 time lines, 4 moments and 6 later, 13 cooldowns of ours
  0:05-0:53: kills 100 %, ours 25 of 27, a pull 4.9 / 3.9, {'pressed': 104, 'ready': 247}
  1:40-1:53: kills 100 %, ours 20 of 20, a pull 2.8 / 4.3, {'pressed': 86, 'ready': 107, 'recharging': 67}
  2:09-2:31: kills 85 %, ours 1 of 18, a pull 1.6 / 0.1, {'pressed': 1, 'ready': 95, 'recharging': 138}, marked
  3:14-3:41: kills 100 %, ours 12 of 12, a pull 7.3 / 7.8, {'dead': 1, 'pressed': 94, 'ready': 17, 'recharging': 44}
  covered.1: 70,8 %, kills 95,6 %, verdict unclear, 27 %
  covered.2: 100,0 %, kills 100,0 %, verdict unclear, 100 %
znq6apbDhYkWRmJ9: 0.08 s, 50 kills, 2 time lines, 4 moments and 6 later, 13 cooldowns of ours
  0:05-0:53: kills 99 %, ours 29 of 30, a pull 4.9 / 4.5, {'pressed': 136, 'ready': 254}
  1:40-1:53: kills 98 %, ours 20 of 22, a pull 2.5 / 3.4, {'dead': 1, 'pressed': 74, 'ready': 121, 'recharging': 90}
  2:08-2:31: kills 75 %, ours 0 of 15, a pull 1.4 / 0.0, {'dead': 3, 'ready': 76, 'recharging': 116}, marked
  3:14-3:41: kills 85 %, ours 5 of 6, a pull 5.2 / 4.7, {'dead': 3, 'pressed': 28, 'ready': 22, 'recharging': 25}
  covered.1: 73,1 %, kills 93,4 %, verdict unclear, 88 %
  covered.2: 83,3 %, kills 84,7 %, verdict unclear, 35 %
QMmNFVjCrzKHLdkn: 0.09 s, 50 kills, 2 time lines, 4 moments and 6 later, 12 cooldowns of ours
  0:04-0:54: kills 100 %, ours 30 of 30, a pull 5.4 / 4.4, {'pressed': 132, 'ready': 228}
  1:40-1:51: kills 98 %, ours 25 of 25, a pull 2.3 / 3.8, {'pressed': 94, 'ready': 104, 'recharging': 102}
  2:08-2:31: kills 69 %, ours 0 of 21, a pull 1.4 / 0.0, {'dead': 5, 'ready': 83, 'recharging': 164}, marked
  3:15-3:41: kills 100 %, ours 9 of 9, a pull 7.1 / 6.6, {'dead': 2, 'pressed': 59, 'ready': 17, 'recharging': 30}
  covered.1: 72,4 %, kills 90,9 %, verdict unclear, 85 %
  covered.2: 100,0 %, kills 99,8 %, verdict unclear, 100 %
XYPqZwa1ArTkt76d: 0.05 s, 0 kills, 4 time lines, 0 moments and 0 later, 12 cooldowns of ours
every state: {'dead': 18, 'pressed': 1060, 'ready': 1799, 'recharging': 1042}
```

These are the design's §4.3, §6 and §7, and each of the four states occurs. A count that differs while the database is
the same is a defect to explain before anything else. A kill loaded since then may move the moments a little, and
every figure with them.

- [ ] **Step 2: Write the pages from the copy**

`write_night_page` opens the database to write, hence the copy. Save as `pages.py`:

````python
"""Throwaway: the night pages of a COPY of the database, timed, with what their block holds.

pages.py <copy of lab.duckdb> <output directory> <our report>...
"""
import re
import sys
import time
from pathlib import Path

from wowperf.lab.night import write_night_page

database, out = Path(sys.argv[1]), Path(sys.argv[2])
for code in sys.argv[3:]:
    began = time.perf_counter()
    path = write_night_page(database, code, None, out).path
    took = time.perf_counter() - began
    html = path.read_text(encoding="utf-8")
    [block] = re.findall(r'id="cooldowns-raid">(.*?)</section>', html, re.S)
    asked = set(re.findall(r'data-tip="([^"]+)"', block))
    given = set(re.findall(r'id="(tip-[^"]+)"', html))
    print(
        f"{code}: {took:.1f} s, {block.count('<h4>')} time lines, {block.count('<tr')} rows, "
        f"{block.count('peu couvert</span>')} marked, missing {sorted(asked - given)}"
    )
````

```
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -B <scratchpad>/pages.py <the copy> <an empty directory> \
  zNK6kt9XrGaMLpTc jMB8vZQWh7N6PyD1 znq6apbDhYkWRmJ9 QMmNFVjCrzKHLdkn XYPqZwa1ArTkt76d
```

It takes about a minute on a quiet machine; two halves can run side by side, each on a copy of its own. Expected, the
times aside:

```
zNK6kt9XrGaMLpTc: 23.6 s, 2 time lines, 20 rows, 1 marked, missing []
jMB8vZQWh7N6PyD1: 24.3 s, 2 time lines, 20 rows, 1 marked, missing []
znq6apbDhYkWRmJ9: 28.3 s, 2 time lines, 20 rows, 1 marked, missing []
QMmNFVjCrzKHLdkn: 12.7 s, 2 time lines, 19 rows, 1 marked, missing []
XYPqZwa1ArTkt76d: 3.8 s, 4 time lines, 0 rows, 0 marked, missing []
```

- [ ] **Step 3: Look at three of them**

23 December, which has a marked moment, Coiled Altar on 7 December, which has no kill, and 23 December written once
more with `is_over=False`, as while it is followed. Copy them to the main checkout's `out/lab-essai/`, open them
through the preview server with a query string never used before, and check, in a window 1180 pixels wide, in both
themes:

- the section comes right after « Prêts au pic ? », and neither the page nor its cards scroll sideways;
- the bars, the moments behind them and the half minutes fall where the second table says;
- each bar, each cooldown and each dotted column name opens its tooltip;
- with no kill, our bars hang from the line and nothing is left empty above it;
- on the followed page, no moment is marked, and the page says why;
- the browser's console is empty.

These pages name real players: blur the names' column and the tables below the section before any screenshot, and
repeat no name.

- [ ] **Step 4: The end-to-end test, on the owner's yes alone**

It spends points, and no more than before this plan: the block asks for nothing. The last run of this one test spent
about 80 points, on 2026-12-26.

```
uv run pytest -m e2e tests/e2e/test_lab_e2e.py::test_a_mythic_pull_of_ours_carries_its_eggs_live
```

Without that yes, the outcome says that it was not run.

- [ ] **Step 5: Record the outcome and commit**

Add « ## 12. Outcome » to the design: the counts of Step 1 beside §4.3, §6 and §7, what Step 3 showed, whether Step 4
was run and what it spent, and every decision taken on the way. Change its status. Commit that file alone, with this
message:

```
Record what the raid cooldowns said of our nights

The five nights give the design's counts one for one, and each of the
four states occurs. The same moment is the only one marked on each of
the four nights at Ula'tek.
```

If Step 1 said otherwise, the message says that instead.

## `CLAUDE.md`, on the owner's yes

Its lab section, after the paragraph on the peaks:

> A **moment** (`cooldown_moments.py`) is a stretch of the fight that most of the kills near us answer with a raid
> cooldown. « Cooldowns de raid » reads our pulls at each of them: who covers it, what each of our own cooldowns was
> doing there, and one measure per phase, `covered.<phase>`. The kills are read at our own losses. Which cooldowns
> answer for a raid is the core's list and `data/lab/raid_cooldowns.toml`'s, and that file also says of each whether it
> reduces damage or heals: one the core comes to mark as a group answer stops the night pages until it does. It
> describes: « prêt » does not say that the button should have been pressed, since keeping it can be the plan.

Its command table, in the row of `lab night`, after « pull by pull and beside the same kills, »:

> when the raid's cooldowns go, how many of our pulls answer each moment most of the same kills answer with one, and
> what each of ours was doing there;

## After the merge, on the owner's yes

**`uv run wowperf lab night <report>`** for each night whose page is to be read again in `out/lab/`. No `lab load`: the
block reads what is already stored.

Not in this plan: the four cooldowns in the core's lists, worth an issue of its own, and the same block on the boss
page, where the measure's three nights already answer for the trend.
