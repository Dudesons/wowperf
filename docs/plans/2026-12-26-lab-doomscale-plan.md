# The raid lab's Doomscale eggs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the night page gains a section « Les œufs Doomscale »: pull by pull and corner by corner, who took each of the four eggs of Mythic Ula'tek's P2, what became of it, and who stood beside one that hatched, under the kills near us; the boss page gains its table, night beside night; and two measures are followed from night to night.

**Architecture:** a mechanic of its own, `mechanics/doomscale/`, that stores nothing: it is judged when a page is written, from rows the base already holds. The mechanics' contract widens for that: one without tables asks for no request, is never said to be unread, and is read on the kills near our night beside our own pulls. `judge.py` holds the rules, pure; `read.py` reads the rows; `model.py` writes the figures out; the templates word them.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-26-lab-doomscale-design.md`. The patches below apply to the commit that adds this plan.

**How this plan was checked:** the whole of it was built first in a throwaway copy, then cut into one commit per task, and the code below is extracted from those commits. Each task's tests were seen to fail on the code before it, but for two files of Task 5 which only ask for the eggs by name, and lint, types and tests to pass on the code after it. Eighty one-line defects were made in turn in the modules and the templates: 72 were noticed at once, and tests were added for the other eight, which are noticed since. The database was read from a copy, reloaded that day: our 49 pulls that saw the eggs give the design's counts of §4.2 one for one, and the 107 kills it now holds deliver every egg. The pages of 17 and 23 December and the boss page were looked at in a browser, in the dark theme and the light. **Nothing was run live**: what the end-to-end test gains was rehearsed on its one pull, loaded from the raw store into a database of its own.

## Conflicts found

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why. Task 6 corrects the design where it was wrong.

1. **§4.2 calls « still on the ground » an egg that nothing is said of « before the pull ends ».** In a pull that goes on past the hatch, such an egg cannot be on the ground: it would have hatched. It is « not known », with no carrier, and on the ground only where the pull ends before the hatch. It has not happened in 156 pulls.
2. **§4.2 has an egg delivered without a carry**, in one kill, and names no state for it. It is delivered, with no carrier, and takes the corner left like the others.
3. **A corner that is unknown.** §5 promises one row per corner. An egg whose corner the log does not tell has its row too, last, under « coin inconnu », and nobody is said to stand beside it. It has not happened.
4. **« Not lost at the hatch », §6, on a hatch that plays within 0.2 s.** A pull counts when its loss comes 0.2 s or more after the moment the eggs are due. None of ours was lost within that; the nearest was lost 1.1 s after and 0.95 s before.
5. **§6 speaks of 63 kills**, all the database held. A page sets the 50 nearest our night beside it, as everywhere else.
6. **A night none of whose pulls got there.** §6 gives it no value. Where that is so of every night compared, the two measures are left out of « Ce qui bouge » altogether: two lines of dashes would say nothing.
7. **The kills of the boss page** are those its own section draws, and none where it draws none, so that the page never holds two groups of kills.
8. **Two checks of a boss file's table are shared**, the ids and the difficulties: the eggs of P1 already made them, in the same words. They move to `boss_data.py`, and the refusals do not change.
9. **The hatch is written 4:25 on the pages, where the design says 4:24.** Its median is 4:24.8, and the lab's clock rounds to the nearest second. The design's text stands, and its outcome says so.
10. **`CLAUDE.md` is not touched.** Its lab section and its command table would gain a sentence each. That text is the owner's to agree to: it is proposed to them when the work is done.

## Global Constraints

- Every new Python file starts with two `# ABOUTME: ` lines, but for an empty `__init__.py`. A template (`.j2`) and a stylesheet carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code of another guild.
- No mocks: the tests build their rows and their database by hand.
- The lab's pages are in French; the code, its comments, commit messages and developer-facing errors are in English. Lines are at most 100 characters in Python.
- `src/wowperf/domain/` gains nothing, and the core never imports the lab. DuckDB stays under `src/wowperf/lab/`. Only `mechanics/__init__.py` imports a mechanic's folder, and a mechanic never imports another.
- Boss knowledge stays in `data/lab/bosses/ulatek.toml` and in `mechanics/doomscale/`. Every threshold is in the file, and the page states it from there, never as text of its own.
- `SCHEMA_VERSION` stays 8, the eggs' `version` stays 1: no table changes, no request is made, no query is added to `queries.py`, and no report needs loading again.
- Our players are named, no other guild's is: the reader never holds one.
- The page describes. It never says why nobody took an egg, nor that taking it would have saved the pull.
- The section goes on past the pull's loss, and says so where it does. The measures stop at the loss.
- Every figure carries a badge, `dérivé` throughout. No cell relies on colour alone: the words say the state.
- The section adds no script. Its style names only its own classes, `dm-…`.
- `verified` in `[doomscale]` is the day the table was checked against real nights, 2026-12-26.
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

The lab's tests take about three minutes in one process. The controller saves these two files once,
in the scratchpad, never in the repository. `shard.py`:

````python
"""Keep one test in N, so that every process gets its share of the slow ones."""
import os


def pytest_collection_modifyitems(config, items):
    part, parts = int(os.environ["PART"]), int(os.environ["PARTS"])
    config.hook.pytest_deselected(items=[i for p, i in enumerate(items) if p % parts != part])
    items[:] = [item for place, item in enumerate(items) if place % parts == part]
````

and `check.sh`, run from the worktree as `bash <scratchpad>/check.sh`, or with `all` for the whole
offline suite. It takes about a minute:

````bash
W="$(cd "$(dirname "$0")" && pwd -W)"; OUT="$W/parts"; mkdir -p "$OUT"
PY=.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$W" PARTS=12
if [ "$1" = all ]; then WHERE=tests; else WHERE="tests/lab tests/test_boundaries.py tests/test_packaging.py tests/test_skills.py tests/adapters/config"; fi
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

The first line it prints is where `wowperf` comes from: it must be the worktree's own `src`. The end-to-end
tests are left out by the project's own pytest options.

## File map

| File | Task | Change | What it is for |
| --- | --- | --- | --- |
| `data/lab/bosses/ulatek.toml` | 5 | Modify | `[doomscale]`: the ids, the windows, the thresholds and the four corners. |
| `src/wowperf/lab/boss.py` | 1 | Modify | Gives the mechanics the kills its own section draws, or none. |
| `src/wowperf/lab/boss_data.py` | 2 | Modify | `check_ids` and `difficulties_of`, for every table that has them. |
| `src/wowperf/lab/mechanics/__init__.py` | 5 | Modify | The mechanic joins the list, after the eggs of P1. |
| `src/wowperf/lab/mechanics/base.py` | 1 | Modify | A mechanic without tables: what it may leave out, and what it is given. |
| `src/wowperf/lab/mechanics/doomscale/__init__.py` | 2 | Create | Empty: the folder is a package. |
| `src/wowperf/lab/mechanics/doomscale/facts.py` | 3 | Create | The Doomscale eggs a page holds, pull by pull, and what is counted on each pull. |
| `src/wowperf/lab/mechanics/doomscale/judge.py` | 2 | Create | What became of each Doomscale egg of one pull: who took it, from where, and how it ended. |
| `src/wowperf/lab/mechanics/doomscale/measures.py` | 3 | Create | What the Doomscale eggs add to a night's measures: those taken, and those delivered. |
| `src/wowperf/lab/mechanics/doomscale/mechanic.py` | 5 | Create | The Doomscale eggs as the lab's base sees them: read when a page is written. |
| `src/wowperf/lab/mechanics/doomscale/model.py` | 4 | Create | The Doomscale eggs' sections of the night and boss pages, from the eggs judged. |
| `src/wowperf/lab/mechanics/doomscale/pages/boss_level.html.j2` | 5 | Create | Sends from the kills' section to this one. |
| `src/wowperf/lab/mechanics/doomscale/pages/boss_method.html.j2` | 5 | Create | What the boss page counts, in its method. |
| `src/wowperf/lab/mechanics/doomscale/pages/boss_section.html.j2` | 5 | Create | The boss page's table. |
| `src/wowperf/lab/mechanics/doomscale/pages/kit.html.j2` | 5 | Create | The states, the roles, the tracks and their bars, in words and marks. |
| `src/wowperf/lab/mechanics/doomscale/pages/night_method.html.j2` | 5 | Create | Its rules, in the page's method. |
| `src/wowperf/lab/mechanics/doomscale/pages/night_section.html.j2` | 5 | Create | The night page's section. |
| `src/wowperf/lab/mechanics/doomscale/pages/night_tips.html.j2` | 5 | Create | Its tooltips. |
| `src/wowperf/lab/mechanics/doomscale/pages/style.css` | 5 | Create | The tracks, the bars and the marks. |
| `src/wowperf/lab/mechanics/doomscale/read.py` | 3 | Create | Reads the Doomscale eggs of our pulls and of the kills near them, and judges each. |
| `src/wowperf/lab/mechanics/doomscale/rules.py` | 2 | Create | The raid lab's boss knowledge of the Doomscale eggs: ids, windows, reaches, corners. |
| `src/wowperf/lab/mechanics/eggs/mechanic.py` | 5 | Modify | Its title says P1. |
| `src/wowperf/lab/mechanics/eggs/rules.py` | 2 | Modify | Uses `check_ids` and `difficulties_of`. |
| `src/wowperf/lab/night.py` | 1 | Modify | Gives the mechanics the kills near the night. |
| `src/wowperf/lab/night_measures.py` | 1 | Modify | Gives the mechanics' measures the same kills. |
| `src/wowperf/lab/provision.py` | 1 | Modify | Asks nothing for a mechanic without tables. |
| `src/wowperf/lab/sections.py` | 1 | Modify | Reads a mechanic without tables on every pull, and on the kills it is given. |
| `tests/…` | 1 to 5 | as each task lists | The tests |
| `docs/plans/2026-12-26-lab-doomscale-design.md` | 6 | Modify | Its corrections and its outcome |

---

### Task 1: Let a mechanic store nothing

Until now a mechanic judged a pull as it was loaded, kept its rows in tables of its own, and was read on our pulls
alone (design §7). One without tables is judged when a page is written. The tests bring one of their own, the tallies,
which lists the pulls it is given.

**Files:**
- Modify: `src/wowperf/lab/boss.py`, `src/wowperf/lab/mechanics/base.py`, `src/wowperf/lab/night.py`, `src/wowperf/lab/night_measures.py`, `src/wowperf/lab/provision.py`, `src/wowperf/lab/sections.py`
- Test (create): `tests/lab/mechanics/tallies.py`, `tests/lab/mechanics/test_tallies.py`

**Interfaces:**
- Consumes: `kills_near(con, report_code, encounter_id, difficulty) -> frozenset[PullKey]` (`level.py`), `read_level`, `LevelState`, as they are
- Produces:
  - `Mechanic.tables` and `Mechanic.views`, empty unless given; `requests` and `rows`, no longer abstract
  - `read_mechanics(con, rules, encounter_id, difficulty, scope_sql, scope, kills=()) -> tuple[MechanicFacts, ...]`
  - a mechanic without tables given our pulls in scope and those kills, told apart by `side`

- [ ] **Step 1: Write the tests**

Create `tests/lab/mechanics/tallies.py`:

````python
# ABOUTME: A mechanic of the tests alone that stores nothing: it is read when a page is written.
# ABOUTME: It lists the pulls it is given, so that a test can see which ones the base gave it.

from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

import pytest

from wowperf.domain.base import Frozen
from wowperf.lab import mechanics
from wowperf.lab.database import Connection
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, Unit
from wowperf.lab.mechanics.base import Mechanic

TALLIES_TABLE = "[tallies]\ndifficulties = [5]\n"


class TallyRule(Frozen):
    difficulties: tuple[int, ...]


class Given(NamedTuple):
    """One pull the base gave the mechanic."""

    report_code: str
    fight_id: int
    side: str


class Tallies(Mechanic[TallyRule, tuple[Given, ...]]):
    name = "tallies"
    version = 1
    title = "Les comptes"
    anchor = "comptes"

    def rule_of(self, where: str, table: dict[str, Any]) -> TallyRule:
        return TallyRule(difficulties=tuple(table["difficulties"]))

    def read(
        self, con: Connection, rule: TallyRule, scope_sql: str, scope: Sequence[object]
    ) -> tuple[Given, ...]:
        rows = con.execute(
            f"SELECT report_code, fight_id, side FROM fights WHERE {scope_sql} "
            "ORDER BY report_code, fight_id",
            list(scope),
        ).fetchall()
        return tuple(Given(*row) for row in rows)

    def measures(self, facts: tuple[Given, ...]) -> tuple[Measure, ...]:
        """How many of a hundred pulls are kills of another guild: none of ours, all of theirs."""
        return (
            Measure(
                key="tallies.others", label="Pulls des autres", unit=Unit.PERCENT,
                better=Better.LOWER, badge=Badge.MEASURED, against_kills=True,
                parts={
                    (pull.report_code, pull.fight_id): Part(pull.side == "others", 1)
                    for pull in facts
                },
            ),
        )

    def night_view(
        self, facts: tuple[Given, ...], attempts: Mapping[int, int], difficulty: int
    ) -> Frozen:
        raise AssertionError("no test draws the tallies")

    def boss_view(self, facts: tuple[Given, ...], nights: Sequence[str]) -> Frozen:
        raise AssertionError("no test draws the tallies")


TALLIES = Tallies()


def plug_tallies(monkeypatch: pytest.MonkeyPatch) -> None:
    """The tallies read after the mechanics the lab ships, for one test."""
    monkeypatch.setattr("wowperf.lab.mechanics.MECHANICS", (*mechanics.MECHANICS, TALLIES))
````

Create `tests/lab/mechanics/test_tallies.py`:

````python
# ABOUTME: A mechanic without tables: which pulls the base gives it, and that none is unread.
# ABOUTME: Beside the eggs, which store theirs and are still read on our pulls alone.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.boss_files import use_boss_files
from tests.lab.fixture import CODE as FIXTURE
from tests.lab.fixture import LabApi, provisioned
from tests.lab.mechanics.tallies import TALLIES_TABLE, Given, plug_tallies
from tests.lab.rows import (
    ENCOUNTER,
    fight,
    mechanic_pull,
    player,
    put,
    reach,
    reference,
    stored_egg,
)
from tests.lab.test_night_measures import DAY
from wowperf.lab.boss import BossChoice, read_boss
from wowperf.lab.boss_data import BOSSES_DIR
from wowperf.lab.boss_rules import BossRules, load_boss_rules
from wowperf.lab.database import Connection
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.night import OURS, BossPulls, read_night
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.provision import fetch_pull
from wowperf.lab.sections import MechanicFacts, read_mechanics, unread_pulls
from wowperf.lab.store import connect, load_into

OUR_NIGHT = ["n1", ENCOUNTER, 5]
KILLS = ("k1", "k2", "k3")
ULATEK = 30
"""The fixture's Ula'tek pull."""


@pytest.fixture
def rules(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> BossRules:
    """Ula'tek's own file, its eggs read, with the tallies' table beside them."""
    keys, table, tables = (
        (BOSSES_DIR / "ulatek.toml").read_text(encoding="utf-8").partition("\n[eggs]")
    )
    assert table
    plug_tallies(monkeypatch)
    use_boss_files(
        monkeypatch, tmp_path / "bosses", ulatek=f"{keys}\n{TALLIES_TABLE}{table}{tables}"
    )
    return load_boss_rules()


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    """Two pulls of ours, the eggs read on the first alone, and four kills of other guilds, one
    of them at another difficulty."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        for n in (1, 2):
            put(con, "fights", fight(n, report_code="n1", report_start_ms=DAY))
            put(con, "players", player(n, 11, "Emberkin", report_code="n1"))
            put(con, "pull_reach", reach(n, "lost", 160_000, report_code="n1"))
        for code in (*KILLS, "k4"):
            put(con, "fights", fight(
                1, report_code=code, side="others", kill=True, report_start_ms=DAY,
                difficulty=4 if code == "k4" else 5,
            ))
            put(con, "players", player(1, 11, "Кириллица", report_code=code))
            put(con, "pull_reach", reach(1, "kill", 160_000, report_code=code))
        for index, code in enumerate(KILLS):
            put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
        for code in ("n1", "k1"):
            put(con, "eggs", stored_egg(1, 1, 11, 20_000, "delivered", report_code=code))
            put(con, "mechanic_pulls",
                mechanic_pull(1, "eggs", EGGS.version, report_code=code))
        yield con
    finally:
        con.close()


def named(found: tuple[MechanicFacts, ...], name: str) -> MechanicFacts:
    [facts] = [each for each in found if each.mechanic == name]
    return facts


def pulls(facts: MechanicFacts) -> list[tuple[str, int, str]]:
    return [tuple(pull) for pull in facts.facts]


def test_it_reads_every_pull_of_ours_and_the_kills_it_is_given(
    con: Connection, rules: BossRules
) -> None:
    """The fourth kill is at another difficulty, and `k3` was not asked for."""
    found = read_mechanics(
        con, rules, ENCOUNTER, 5, OURS, OUR_NIGHT, [("k1", 1), ("k2", 1), ("k4", 1)]
    )
    facts = named(found, "tallies")

    assert pulls(facts) == [
        ("k1", 1, "others"), ("k2", 1, "others"), ("n1", 1, "ours"), ("n1", 2, "ours")
    ]
    # Counted on our pulls alone, and none could have been missed by a load.
    assert (facts.read, facts.other_version, facts.never) == (2, 0, 0)


def test_with_no_kill_it_reads_our_pulls_alone(con: Connection, rules: BossRules) -> None:
    facts = named(read_mechanics(con, rules, ENCOUNTER, 5, OURS, OUR_NIGHT), "tallies")

    assert pulls(facts) == [("n1", 1, "ours"), ("n1", 2, "ours")]


def test_a_mechanic_with_tables_is_still_read_on_our_pulls_alone(
    con: Connection, rules: BossRules
) -> None:
    """The kill has an egg and is marked as read, which no load does."""
    found = read_mechanics(con, rules, ENCOUNTER, 5, OURS, OUR_NIGHT, [("k1", 1)])
    eggs = named(found, "eggs")

    assert (eggs.read, eggs.other_version, eggs.never) == (1, 0, 1)
    assert [(egg.report_code, egg.fight_id) for egg in eggs.facts.eggs] == [("n1", 1)]


def test_where_we_have_no_pull_it_reads_nothing_whatever_the_kills(
    con: Connection, rules: BossRules
) -> None:
    found = read_mechanics(
        con, rules, ENCOUNTER, 5, OURS, ["n9", ENCOUNTER, 5], [("k1", 1)]
    )

    assert named(found, "tallies") == MechanicFacts(
        mechanic="tallies", read=0, other_version=0, never=0, facts=None
    )


def test_none_of_its_pulls_is_ever_unread(con: Connection, rules: BossRules) -> None:
    nights = name_nights([NightFacts(report_code="n1", report_start_ms=DAY)])

    found = unread_pulls(con, rules, ENCOUNTER, 5, OURS, OUR_NIGHT, nights)

    assert [(each.title, each.pulls) for each in found] == [(EGGS.title, 1)]


def test_a_pull_is_fetched_and_loaded_as_if_it_were_not_there(
    rules: BossRules, tmp_path: Path
) -> None:
    api = LabApi(ulatek_difficulty=5)

    fetched = fetch_pull(api.source([]), FIXTURE, ULATEK, rules=rules)
    store = provisioned(tmp_path / "raw", fight_ids=(ULATEK,), api=api)
    load_into(tmp_path / "loaded.duckdb", store, "ours", FIXTURE)
    con = connect(tmp_path / "loaded.duckdb")
    try:
        read = con.execute("SELECT mechanic FROM mechanic_pulls").fetchall()
    finally:
        con.close()

    assert (set(fetched.answers), fetched.unanswered) == ({"eggs"}, {})
    assert read == [("eggs",)]


THEIRS = [Given(code, 1, "others") for code in KILLS]


def test_each_page_and_the_measures_give_it_the_kills_near_our_night(
    con: Connection, rules: BossRules
) -> None:
    boss = BossPulls(ENCOUNTER, "Ula'tek", 2)

    night = named(read_night(con, "n1", boss, rules).mechanics, "tallies")
    across = named(
        read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), rules).mechanics, "tallies"
    )
    measures = read_night_measures(con, "n1", ENCOUNTER, "Ula'tek", 5, rules=rules)

    for facts in (night, across):
        assert [pull for pull in facts.facts if pull.side == "others"] == THEIRS
    [reading] = [each for each in measures.readings if each.key == "tallies.others"]
    assert (reading.nights, reading.kills) == (("0,0 %",), "100,0 %")


def test_with_too_few_kills_near_us_no_page_gives_it_any(
    con: Connection, rules: BossRules
) -> None:
    con.execute("DELETE FROM reference_kills WHERE report_code = 'k3'")
    boss = BossPulls(ENCOUNTER, "Ula'tek", 2)

    night = named(read_night(con, "n1", boss, rules).mechanics, "tallies")
    across = named(
        read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), rules).mechanics, "tallies"
    )

    for facts in (night, across):
        assert {pull.side for pull in facts.facts} == {"ours"}
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/mechanics/test_tallies.py` | 1 error | `TypeError: Can't instantiate abstract class Tallies without an implementation for abstract methods 'requests', 'rows'` |

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/boss.py`:

````diff
--- a/src/wowperf/lab/boss.py
+++ b/src/wowperf/lab/boss.py
@@ -11,6 +11,7 @@ from wowperf.lab.boss_model import (
     AddLifeFacts,
     BossRows,
     CountedDeathFacts,
+    LevelState,
     OpeningFacts,
     PhaseTimeFacts,
     PlayerDamageFacts,
@@ -155,6 +156,12 @@ def read_boss(
         f"SELECT count(*) FROM fights WHERE {SCOPE} AND wipe_call_suicide = ?",
         [*scope, Suicide.FALL.value],
     ).fetchone()
+    level = read_level(con, choice.encounter_id, choice.difficulty)
+    kills = (
+        [(kill.report_code, kill.fight_id) for kill in level.kills]
+        if level.state is LevelState.DRAWN
+        else []
+    )
     return BossRows(
         encounter_id=choice.encounter_id,
         boss=choice.boss_name,
@@ -169,9 +176,9 @@ def read_boss(
         phase_time=tuple(PhaseTimeFacts(**row) for row in spent),
         targets=tuple(TargetDamageFacts(**row) for row in targets),
         player_damage=tuple(PlayerDamageFacts(**row) for row in damage),
-        level=read_level(con, choice.encounter_id, choice.difficulty),
+        level=level,
         mechanics=read_mechanics(
-            con, rules, choice.encounter_id, choice.difficulty, SCOPE, scope
+            con, rules, choice.encounter_id, choice.difficulty, SCOPE, scope, kills
         ),
         spells=read_spells(con, SCOPE, scope),
         mobs=read_mobs(con, SCOPE, scope),
````

Modify `src/wowperf/lab/mechanics/base.py`:

````diff
--- a/src/wowperf/lab/mechanics/base.py
+++ b/src/wowperf/lab/mechanics/base.py
@@ -38,7 +38,10 @@ class Mechanic[Rule: MechanicRule, Facts](ABC):
     reads them again. `title` and `anchor` head its section.
 
     `tables` types its columns as DuckDB names them, `INTEGER` and not `INT`, since a load
-    compares them with the database's.
+    compares them with the database's. A mechanic without tables is judged when a page is
+    written, from what the base already holds (design `2026-12-26-lab-doomscale-design.md`
+    section 7): it asks for nothing, stores nothing, and has no pull a load could have missed,
+    so its `version` tells no pull from another.
 
     `pages` is the folder of six templates and a style, all required: `night_section`,
     `night_method`, `night_tips`, `boss_section`, `boss_method` and `boss_level`
@@ -55,25 +58,27 @@ class Mechanic[Rule: MechanicRule, Facts](ABC):
     title: str
     anchor: str
     pages: Path
-    tables: Tables
-    views: Mapping[str, str]
+    tables: Tables = {}
+    views: Mapping[str, str] = {}
 
     @abstractmethod
     def rule_of(self, where: str, table: dict[str, Any]) -> Rule:
         """The rule a boss file's table holds, or a `BossDataError` naming it by `where`."""
 
-    @abstractmethod
     def requests(self, rule: Rule, report_code: str, fight: dict[str, Any]) -> tuple[Request, ...]:
         """The event streams to ask for on one pull, beyond those every pull asks for. The
         provisioner fetches them and the loader replays them, so their text and variables are
-        how the raw store finds the answers again: a change to either is a new request."""
+        how the raw store finds the answers again: a change to either is a new request. Never
+        called on a mechanic without tables, which would have nowhere to keep the answers."""
+        return ()
 
-    @abstractmethod
     def rows(
         self, rule: Rule, pull: PullStreams, answers: dict[str, list[Event]], cut_ms: int, key: Row
     ) -> dict[str, list[Row]]:
         """The rows of its tables for one pull, judged up to `cut_ms`, the report-relative
-        moment the pull is reached at. `answers` holds its requests' events by their names."""
+        moment the pull is reached at. `answers` holds its requests' events by their names.
+        Never called on a mechanic without tables."""
+        return {}
 
     @abstractmethod
     def read(
@@ -81,14 +86,18 @@ class Mechanic[Rule: MechanicRule, Facts](ABC):
     ) -> Facts:
         """What its sections read, for the pulls `scope_sql` keeps: only pulls it read, at
         this version. `scope_sql` names `report_code`, `fight_id`, `side`, `encounter_id` and
-        `difficulty` without a prefix, so the view it filters must carry all five."""
+        `difficulty` without a prefix, so the view it filters must carry all five.
+
+        A mechanic without tables is given the kills of other guilds near our night beside our
+        pulls, told apart by `side`. It never reads the name of a player of theirs."""
 
     @abstractmethod
     def measures(self, facts: Facts) -> tuple[Measure, ...]:
-        """What it adds to the measures every boss has, over the pulls `facts` was read from,
-        ours on the nights compared. Empty where it has none. A key starts with the mechanic's
-        name and a point, so that no two mechanics share one, and holds lower-case letters,
-        digits, points and underscores alone, since a note names a measure by it."""
+        """What it adds to the measures every boss has, over the pulls `facts` was read from:
+        ours on the nights compared, and the kills where it was given them. Empty where it has
+        none. A key starts with the mechanic's name and a point, so that no two mechanics share
+        one, and holds lower-case letters, digits, points and underscores alone, since a note
+        names a measure by it."""
 
     @abstractmethod
     def night_view(self, facts: Facts, attempts: Mapping[int, int], difficulty: int) -> Frozen:
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -218,7 +218,10 @@ def read_night(
         pooled=tuple(PooledFacts(**row) for row in pooled),
         left_out=tuple(int(row["fight_id"]) for row in left_out),
         suicide=suicide, lead_ms=lead_ms,
-        mechanics=read_mechanics(con, rules, boss.encounter_id, difficulty, OURS, scope),
+        mechanics=read_mechanics(
+            con, rules, boss.encounter_id, difficulty, OURS, scope,
+            kills_near(con, report_code, boss.encounter_id, difficulty),
+        ),
         spells=read_spells(con, OURS, scope),
         glossary=rules.glossary_for(boss.encounter_id),
         base_defensives=base_defensives, defensive_sentences=defensive_sentences,
````

Modify `src/wowperf/lab/night_measures.py`:

````diff
--- a/src/wowperf/lab/night_measures.py
+++ b/src/wowperf/lab/night_measures.py
@@ -177,7 +177,7 @@ def read_night_measures(
     measures = (
         *base_measures(rows, pulls, asked),
         *measures_of(
-            read_mechanics(con, rules, encounter_id, difficulty, OURS_ON, compared)
+            read_mechanics(con, rules, encounter_id, difficulty, OURS_ON, compared, kills)
         ),
     )
     return NightMeasures(
````

Modify `src/wowperf/lab/provision.py`:

````diff
--- a/src/wowperf/lab/provision.py
+++ b/src/wowperf/lab/provision.py
@@ -130,13 +130,15 @@ def report_actors(source: Execute, report_code: str) -> list[dict[str, Any]]:
 def _mechanic_answers(
     source: Execute, report_code: str, fight: dict[str, Any], rules: BossRules
 ) -> tuple[dict[str, dict[str, list[Event]]], dict[str, str]]:
-    """What each mechanic reading the pull asked for, by its name; and, for each one the raw
-    store cannot answer, why. A pull fetched before a mechanic existed holds no answer to it,
-    and is whole without it (design `2026-12-22-lab-any-boss-design.md` section 5.1). The
+    """What each mechanic that stores rows of the pull asked for, by its name; and, for each one
+    the raw store cannot answer, why. A pull fetched before a mechanic existed holds no answer
+    to it, and is whole without it (design `2026-12-22-lab-any-boss-design.md` section 5.1). The
     provisioner's source fetches what the store lacks, so it leaves none unanswered."""
     answers: dict[str, dict[str, list[Event]]] = {}
     unanswered: dict[str, str] = {}
     for mechanic, rule in rules.readings_for(int(fight["encounterID"]), int(fight["difficulty"])):
+        if not mechanic.tables:
+            continue
         try:
             answers[mechanic.name] = {
                 request.name: fetch_all_events(source, request.query, request.variables)
````

Modify `src/wowperf/lab/sections.py`:

````diff
--- a/src/wowperf/lab/sections.py
+++ b/src/wowperf/lab/sections.py
@@ -1,21 +1,21 @@
 # ABOUTME: Each mechanic's section of a page: which pulls it read, and what its section draws.
 # ABOUTME: The base counts the pulls a mechanic did not read, so that unread never reads as none.
 
-from collections.abc import Sequence
+from collections.abc import Collection, Sequence
 from typing import Any
 
 from wowperf.domain.base import Frozen
 from wowperf.lab import mechanics
 from wowperf.lab.boss_rules import BossRules
 from wowperf.lab.database import Connection, records
-from wowperf.lab.measures import Measure, Unread
+from wowperf.lab.measures import Measure, PullKey, Unread
 from wowperf.lab.nights import Night
 
 
 class MechanicFacts(Frozen):
     """What a page reads of one mechanic, over its pulls: how many this version of the
     mechanic read, how many another version did, how many none did; and what it reads of the
-    first, None where there is no such pull."""
+    first, None where there is no such pull. A mechanic without tables reads every pull."""
 
     mechanic: str
     read: int
@@ -36,6 +36,13 @@ class MechanicSection(Frozen):
     view: Any
 
 
+OR_KILLS = (
+    "(({scope}) OR (side = 'others' AND encounter_id = ? AND difficulty = ? "
+    "AND report_code || '#' || fight_id IN (SELECT unnest(?))))"
+)
+"""A page's own pulls, and the kills of other guilds it is read beside."""
+
+
 def read_mechanics(
     con: Connection,
     rules: BossRules,
@@ -43,12 +50,31 @@ def read_mechanics(
     difficulty: int,
     scope_sql: str,
     scope: Sequence[object],
+    kills: Collection[PullKey] = (),
 ) -> tuple[MechanicFacts, ...]:
     """Each mechanic that reads this boss at this difficulty, over the pulls `scope_sql`
     keeps, under the boss's file as it is now. A mechanic reads its own tables only where
-    this version of it read a pull: made by another version, they may lack its columns."""
+    this version of it read a pull: made by another version, they may lack its columns.
+
+    One without tables reads every pull of ours, and `kills` beside them: no row of its own
+    could be missing. Those with tables are loaded on our pulls alone, and read on them alone."""
     found: list[MechanicFacts] = []
     for mechanic, rule in rules.readings_for(encounter_id, difficulty):
+        if not mechanic.tables:
+            [[pulls]] = con.execute(
+                f"SELECT count(*) FROM fights WHERE {scope_sql}", list(scope)
+            ).fetchall()
+            named = [f"{code}#{fight_id}" for code, fight_id in kills]
+            facts = mechanic.read(
+                con, rule, OR_KILLS.format(scope=scope_sql),
+                [*scope, encounter_id, difficulty, named],
+            ) if pulls else None
+            found.append(
+                MechanicFacts(
+                    mechanic=mechanic.name, read=pulls, other_version=0, never=0, facts=facts
+                )
+            )
+            continue
         [counted] = records(
             con,
             "SELECT count(*) FILTER (WHERE m.version = ?) AS read, "
@@ -84,9 +110,11 @@ def unread_pulls(
     """The pulls `scope_sql` keeps that the current version of a mechanic did not read, never
     read or read by another, counted for each mechanic reading this boss at this difficulty on
     each of `nights`. By mechanic, then in the nights' order; a night wholly read has no
-    count."""
+    count, and neither has a mechanic without tables, which reads every pull."""
     found: list[Unread] = []
     for mechanic, _ in rules.readings_for(encounter_id, difficulty):
+        if not mechanic.tables:
+            continue
         counted = {
             row["report_code"]: row["pulls"]
             for row in records(
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,438 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss.py \
  src/wowperf/lab/mechanics/base.py \
  src/wowperf/lab/night.py \
  src/wowperf/lab/night_measures.py \
  src/wowperf/lab/provision.py \
  src/wowperf/lab/sections.py \
  tests/lab/mechanics/tallies.py \
  tests/lab/mechanics/test_tallies.py
```

Commit message:

```
Let a mechanic of the lab store nothing

The next one reads only what every load already keeps, for our pulls and
for the kills. Judging it at the load would mean reading every report
again to store the same rows twice, and would leave the kills out.
```

### Task 2: Tell what became of each Doomscale egg

The rules of design §4, pure: moments and places in, one line per egg out. The table's two checks that the eggs of P1
already made move to `boss_data.py`. No boss file has the table yet.

**Files:**
- Create: `src/wowperf/lab/mechanics/doomscale/__init__.py`, `src/wowperf/lab/mechanics/doomscale/judge.py`, `src/wowperf/lab/mechanics/doomscale/rules.py`
- Modify: `src/wowperf/lab/boss_data.py`, `src/wowperf/lab/mechanics/eggs/rules.py`
- Test (create): `tests/lab/mechanics/doomscale/__init__.py`, `tests/lab/mechanics/doomscale/table.py`, `tests/lab/mechanics/doomscale/test_judge.py`, `tests/lab/mechanics/doomscale/test_rules.py`

**Interfaces:**
- Consumes: `require`, `check_verified`, `milliseconds`, `positive`, `BossDataError` (`boss_data.py`)
- Produces:
  - `check_ids(where, table, fields)` and `difficulties_of(where, table) -> tuple[int, ...]` (`boss_data.py`)
  - `Corner(name, x, y)`, `DoomscaleRule`, `doomscale_rule(where, table) -> DoomscaleRule`
  - `Fate`, `Standing(at_ms, x, y)`, `PullLog`, `Bystander(player, yards, stood_ms)`, `Egg`
  - `hatch_of(rule, eggs) -> int` and `judge_eggs(rule, log) -> tuple[Egg, ...]`
  - for the tests, `RULE`, `APPEARED`, `HATCH` and the ids in `table.py`

- [ ] **Step 1: Write the tests**

Create `tests/lab/mechanics/doomscale/__init__.py`:

````python
````

Create `tests/lab/mechanics/doomscale/table.py`:

````python
# ABOUTME: A [doomscale] table for the tests, with a square room whose corners are easy to place.
# ABOUTME: Its ids and windows are the shipped ones, so that a moment here is a moment there.

import tomllib

from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule, doomscale_rule

WHERE = "boss.toml, [doomscale]"

TABLE = """[doomscale]
verified = "2026-12-26"
difficulties = [5]
egg = 268164
weakened = 269200
ravenous = 263900
shell = 1300314
hatch_after_seconds = 90.8
hatch_within_seconds = 0.2
strikes_apart_seconds = 2.5
delivered_within_seconds = 3.2
dead_carrier_seconds = 0.5
corner_before_seconds = 5
corner_after_seconds = 0.5
corner_yards = 40
near_yards = 15
position_seconds = 3

[[doomscale.corners]]
name = "haut gauche"
at = [-100, 100]

[[doomscale.corners]]
name = "haut droite"
at = [100, 100]

[[doomscale.corners]]
name = "bas gauche"
at = [-100, -100]

[[doomscale.corners]]
name = "bas droite"
at = [100, -100]
"""


def read(text: str) -> DoomscaleRule:
    return doomscale_rule(WHERE, tomllib.loads(text)["doomscale"])


RULE = read(TABLE)

EGG, WEAKENED, RAVENOUS, SHELL = RULE.egg, RULE.weakened, RULE.ravenous, RULE.shell

APPEARED = 174_000
"""When the eggs of these tests appear, from the pull's start."""
HATCH = APPEARED + 90_800
"""When those left on the ground hatch."""
````

Create `tests/lab/mechanics/doomscale/test_judge.py`:

````python
# ABOUTME: What became of each Doomscale egg, over moments and places written by hand.
# ABOUTME: Each rule at both sides of its border, each state reached, and who stood beside.

from collections.abc import Mapping, Sequence
from typing import Any

import pytest

from tests.lab.mechanics.doomscale.table import APPEARED, HATCH, RULE
from wowperf.lab.mechanics.doomscale.judge import (
    Bystander,
    Egg,
    Fate,
    PullLog,
    Standing,
    hatch_of,
    judge_eggs,
)

EMBERKIN, STONEWAKE, BRIALA, KIRILLITSA = 11, 12, 13, 14
"""Four players, by actor id."""
PLACES = {
    EMBERKIN: (-100, 100), STONEWAKE: (100, 100), BRIALA: (-100, -100), KIRILLITSA: (100, -100)
}
"""The corner each of them takes an egg from: high left, high right, low left, low right."""
CORNERS = ("haut gauche", "haut droite", "bas gauche", "bas droite")
TAKEN = 260_000
"""When an egg of these tests is taken: the shell's first strike."""


def log(**changes: Any) -> PullLog:
    """A pull with four eggs that goes on after their hatch."""
    return PullLog(**{"end_ms": HATCH + 20_000, "eggs": [APPEARED] * 4, **changes})


def strikes(first_ms: int = TAKEN, times: int = 6) -> list[int]:
    return [first_ms + 2_000 * n for n in range(times)]


LAST = strikes()[-1]


def at_corner(*players: int, at_ms: int = TAKEN) -> dict[int, list[Standing]]:
    return {player: [Standing(at_ms, *PLACES[player])] for player in players}


def carried(*players: int, **changes: Any) -> PullLog:
    """A pull whose eggs are taken from these players' corners, one a tenth of a second after
    the other."""
    return log(**{
        "strikes": {p: strikes(TAKEN + 100 * n) for n, p in enumerate(players)},
        "pickups": at_corner(*players), **changes,
    })


def first(found: PullLog) -> Egg:
    return judge_eggs(RULE, found)[0]


def test_an_egg_carried_from_its_corner_and_delivered() -> None:
    [egg, *others] = judge_eggs(RULE, carried(EMBERKIN, weakened=[LAST + 1_500]))

    assert egg == Egg(
        corner="haut gauche", fate=Fate.DELIVERED, player=EMBERKIN, taken_ms=TAKEN, last_ms=LAST,
        ended_ms=LAST + 1_500,
    )
    assert len(others) == 3


@pytest.mark.parametrize(("apart", "carries"), [(2_500, 1), (2_501, 2)])
def test_a_carry_is_a_run_of_strikes_no_further_apart_than_the_rule(
    apart: int, carries: int
) -> None:
    found = judge_eggs(RULE, log(strikes={EMBERKIN: [TAKEN + apart, TAKEN]}))

    assert [egg.taken_ms for egg in found if egg.player == EMBERKIN] == [TAKEN, TAKEN + apart][
        :carries
    ]


@pytest.mark.parametrize(
    ("at_ms", "corner"),
    [(-5_001, None), (-5_000, "haut droite"), (500, "haut droite"), (501, None)],
)
def test_the_corner_is_read_around_the_first_strike_alone(
    at_ms: int, corner: str | None
) -> None:
    places = at_corner(STONEWAKE, at_ms=TAKEN + at_ms)

    egg = first(log(strikes={STONEWAKE: strikes()}, pickups=places))

    assert egg.corner == corner


def test_a_carrier_who_leapt_away_took_the_egg_of_the_corner_they_came_nearest_to() -> None:
    """By the first strike they are nearer the high left corner than the one they left."""
    places = [
        Standing(TAKEN - 3_000, 95, 95), Standing(TAKEN - 1_000, 20, 100),
        Standing(TAKEN, -70, 100),
    ]

    egg = first(log(strikes={STONEWAKE: strikes()}, pickups={STONEWAKE: places}))

    assert egg.corner == "haut droite"


@pytest.mark.parametrize(("yards", "corner"), [(40, "bas droite"), (41, None)])
def test_a_carry_out_of_reach_of_every_corner_names_none(
    yards: int, corner: str | None
) -> None:
    places = {KIRILLITSA: [Standing(TAKEN, 100 - yards, -100)]}

    assert first(log(strikes={KIRILLITSA: strikes()}, pickups=places)).corner == corner


@pytest.mark.parametrize(
    ("after_ms", "fate"),
    [(-1, Fate.UNKNOWN), (0, Fate.DELIVERED), (3_200, Fate.DELIVERED), (3_201, Fate.UNKNOWN)],
)
def test_a_delivery_follows_the_last_strike_within_its_window(
    after_ms: int, fate: Fate
) -> None:
    egg = first(carried(EMBERKIN, weakened=[LAST + after_ms]))

    assert (egg.fate, egg.ended_ms) == (
        fate, LAST + after_ms if fate is Fate.DELIVERED else None
    )


def test_the_carries_come_in_the_order_the_eggs_were_taken() -> None:
    found = judge_eggs(RULE, log(strikes={STONEWAKE: strikes(TAKEN + 100), EMBERKIN: strikes()}))

    assert [egg.player for egg in found] == [EMBERKIN, STONEWAKE, None, None]


def test_deliveries_are_dealt_in_the_order_they_came_whatever_order_they_are_given_in() -> None:
    """Either carry could have been either delivery's."""
    found = judge_eggs(RULE, log(
        strikes={EMBERKIN: strikes(), STONEWAKE: strikes(TAKEN + 1_000)},
        weakened=[LAST + 2_500, LAST + 1_500],
    ))

    assert [(egg.player, egg.ended_ms) for egg in found[:2]] == [
        (EMBERKIN, LAST + 1_500), (STONEWAKE, LAST + 2_500)
    ]


def test_a_delivery_goes_to_the_carry_that_ended_the_longest_ago() -> None:
    """Both carries ended in time for the first delivery; Stonewake's ended first."""
    found = judge_eggs(RULE, log(
        strikes={EMBERKIN: strikes(TAKEN, 7), STONEWAKE: strikes(TAKEN + 1_000, 6)},
        weakened=[LAST + 3_000, LAST + 4_500], pickups=at_corner(EMBERKIN, STONEWAKE),
    ))

    assert {egg.player: egg.ended_ms for egg in found if egg.player} == {
        STONEWAKE: LAST + 3_000, EMBERKIN: LAST + 4_500
    }


@pytest.mark.parametrize(
    ("apart", "fate"),
    [(-501, Fate.UNKNOWN), (-500, Fate.CARRIER_DIED), (500, Fate.CARRIER_DIED),
     (501, Fate.UNKNOWN)],
)
def test_a_dead_carrier_s_egg_hatches_around_the_death(apart: int, fate: Fate) -> None:
    died = LAST + 1_000

    egg = first(carried(EMBERKIN, deaths={EMBERKIN: [died]}, ravenous=[died + apart]))

    assert (egg.fate, egg.ended_ms) == (
        fate, died + apart if fate is Fate.CARRIER_DIED else None
    )


@pytest.mark.parametrize(
    ("died", "fate"),
    [(TAKEN - 1, Fate.UNKNOWN), (TAKEN, Fate.CARRIER_DIED), (LAST + 3_200, Fate.CARRIER_DIED),
     (LAST + 3_201, Fate.UNKNOWN)],
)
def test_only_a_death_during_the_carry_or_just_after_it_loses_the_egg(
    died: int, fate: Fate
) -> None:
    assert first(carried(EMBERKIN, deaths={EMBERKIN: [died]}, ravenous=[died])).fate is fate


def test_a_carrier_who_dies_once_the_egg_is_delivered_has_lost_nothing() -> None:
    found = judge_eggs(RULE, carried(
        EMBERKIN, weakened=[LAST + 1_000], deaths={EMBERKIN: [LAST + 2_000]},
    ))

    assert found[0].fate is Fate.DELIVERED


def test_a_hatch_goes_to_the_carrier_whose_death_is_the_nearest() -> None:
    died = LAST + 1_000

    found = judge_eggs(RULE, carried(
        EMBERKIN, STONEWAKE, deaths={EMBERKIN: [died], STONEWAKE: [died + 400]},
        ravenous=[died + 350],
    ))

    assert [egg.fate for egg in found[:2]] == [Fate.UNKNOWN, Fate.CARRIER_DIED]


def test_a_dead_carrier_loses_one_egg_and_no_more() -> None:
    died = LAST + 1_000

    found = judge_eggs(RULE, carried(
        EMBERKIN, deaths={EMBERKIN: [died]}, ravenous=[died + 100, died],
    ))

    assert [(egg.fate, egg.ended_ms) for egg in found[:2]] == [
        (Fate.CARRIER_DIED, died), (Fate.HATCHED, died + 100)
    ]


def test_a_dead_carrier_delivers_nothing() -> None:
    """Emberkin's carry ended first, so the delivery would be theirs had they not died with
    their egg."""
    found = judge_eggs(RULE, log(
        strikes={EMBERKIN: strikes(TAKEN, 5), STONEWAKE: strikes()},
        pickups=at_corner(EMBERKIN, STONEWAKE),
        deaths={EMBERKIN: [LAST - 1_000]}, ravenous=[LAST - 900], weakened=[LAST + 500],
    ))

    assert {egg.player: egg.fate for egg in found if egg.player} == {
        EMBERKIN: Fate.CARRIER_DIED, STONEWAKE: Fate.DELIVERED
    }


def test_eggs_nobody_takes_hatch_on_the_ground_each_in_its_corner() -> None:
    found = judge_eggs(RULE, log(ravenous=[HATCH] * 4))

    assert [(egg.corner, egg.fate, egg.player, egg.ended_ms) for egg in found] == [
        (corner, Fate.HATCHED, None, HATCH) for corner in CORNERS
    ]


def test_the_hatch_is_counted_from_the_first_egg_to_appear() -> None:
    assert hatch_of(RULE, [APPEARED + 240, APPEARED, APPEARED + 80]) == HATCH


def test_an_egg_hatched_on_the_ground_takes_a_corner_no_carry_left_from() -> None:
    found = judge_eggs(RULE, carried(
        STONEWAKE, BRIALA, ravenous=[HATCH, HATCH + 200], weakened=[LAST + 1_000, LAST + 1_100],
    ))

    assert [(egg.corner, egg.fate) for egg in found] == [
        ("haut droite", Fate.DELIVERED), ("bas gauche", Fate.DELIVERED),
        ("haut gauche", Fate.HATCHED), ("bas droite", Fate.HATCHED),
    ]


@pytest.mark.parametrize(
    ("ravenous", "end_ms"),
    [([HATCH, HATCH], HATCH + 20_000), ([HATCH, HATCH, HATCH + 201, HATCH], HATCH + 20_000)],
    ids=["some hatched and some did not", "one hatched apart"],
)
def test_where_which_egg_is_which_would_matter_the_corner_is_unknown(
    ravenous: list[int], end_ms: int
) -> None:
    found = judge_eggs(RULE, log(ravenous=ravenous, end_ms=end_ms))

    assert [egg.corner for egg in found] == [None] * 4
    assert [egg.beside for egg in found] == [None] * 4


def test_a_carry_from_an_unknown_corner_leaves_the_others_eggs_without_one() -> None:
    """Three eggs are left for four corners, any of which may be the one that was taken."""
    found = judge_eggs(RULE, log(
        strikes={EMBERKIN: strikes()}, weakened=[LAST + 1_000], ravenous=[HATCH] * 3,
    ))

    assert [(egg.corner, egg.fate) for egg in found] == [
        (None, Fate.DELIVERED), *[(None, Fate.HATCHED)] * 3
    ]


@pytest.mark.parametrize(
    ("end_ms", "fate"), [(HATCH + 199, Fate.GROUND), (HATCH + 200, Fate.UNKNOWN)]
)
def test_an_egg_the_log_says_nothing_of_was_on_the_ground_until_the_hatch_was_due(
    end_ms: int, fate: Fate
) -> None:
    """Past the hatch it did not hatch, so somebody took it and the log does not show who."""
    found = judge_eggs(RULE, log(end_ms=end_ms))

    assert [(egg.corner, egg.fate) for egg in found] == [(corner, fate) for corner in CORNERS]


def test_an_egg_delivered_without_a_carry_the_log_shows() -> None:
    """One kill of the real ones: three carries for four delivered eggs."""
    found = judge_eggs(RULE, carried(
        EMBERKIN, STONEWAKE, BRIALA,
        weakened=[LAST + 1_000, LAST + 1_100, LAST + 1_200, LAST + 9_000],
    ))

    assert [(egg.corner, egg.fate, egg.player) for egg in found] == [
        ("haut gauche", Fate.DELIVERED, EMBERKIN), ("haut droite", Fate.DELIVERED, STONEWAKE),
        ("bas gauche", Fate.DELIVERED, BRIALA), ("bas droite", Fate.DELIVERED, None),
    ]
    assert found[-1].ended_ms == LAST + 9_000


def hatched_with(
    roster: Mapping[int, Sequence[Standing]], deaths: Mapping[int, Sequence[int]] | None = None
) -> dict[str | None, tuple[Bystander, ...] | None]:
    """Who stood beside each egg, by corner, of a pull whose four eggs hatch together."""
    found = judge_eggs(
        RULE, log(ravenous=[HATCH] * 4, roster=roster, deaths=deaths or {})
    )
    return {egg.corner: egg.beside for egg in found}


def near(away: float, *before_ms: int) -> list[Standing]:
    """Places `away` yards from the high left corner, each this long before the hatch."""
    return [Standing(HATCH - before, -100 + away, 100) for before in before_ms]


def test_those_beside_an_egg_are_named_the_nearest_first_with_how_long_they_stood() -> None:
    found = hatched_with({
        EMBERKIN: near(12, 6_000, 3_500, 500), STONEWAKE: near(3, 1_000), BRIALA: near(150, 1_000),
    })

    assert found == {
        "haut gauche": (
            Bystander(player=STONEWAKE, yards=3, stood_ms=1_000),
            Bystander(player=EMBERKIN, yards=12, stood_ms=6_000),
        ),
        "haut droite": (), "bas gauche": (), "bas droite": (),
    }


@pytest.mark.parametrize(
    ("places", "is_there"),
    [(near(15, 0), True), (near(16, 0), False), (near(0, 3_000), True), (near(0, 3_001), False)],
    ids=["at the reach", "past it", "a position old enough to trust", "one too old"],
)
def test_beside_is_a_recent_position_within_reach(
    places: list[Standing], is_there: bool
) -> None:
    assert bool(hatched_with({EMBERKIN: places})["haut gauche"]) is is_there


def test_a_position_after_the_hatch_says_nothing_of_it() -> None:
    assert hatched_with({EMBERKIN: near(0, -1)})["haut gauche"] == ()


def test_the_dead_are_beside_nothing_and_those_brought_back_are() -> None:
    dead = hatched_with({EMBERKIN: near(2, 1_000)}, {EMBERKIN: [HATCH - 500]})
    back = hatched_with({EMBERKIN: near(2, 1_000)}, {EMBERKIN: [HATCH - 1_500]})

    assert dead["haut gauche"] == ()
    assert back["haut gauche"] == (Bystander(player=EMBERKIN, yards=2, stood_ms=1_000),)


@pytest.mark.parametrize(
    ("earlier", "stood_ms"),
    [(near(20, 3_000), 2_000), (near(2, 5_001), 2_000), (near(2, 5_000), 5_000)],
    ids=["came from outside", "too long without a position", "never lost sight of"],
)
def test_they_stood_there_since_they_last_came_within_reach(
    earlier: list[Standing], stood_ms: int
) -> None:
    found = hatched_with({EMBERKIN: [*near(2, 9_000), *earlier, *near(2, 2_000, 1_000)]})

    beside = found["haut gauche"]
    assert beside is not None
    assert [each.stood_ms for each in beside] == [stood_ms]


def test_where_no_position_was_read_nobody_is_said_to_be_absent() -> None:
    """A kill of another guild: who stood beside its eggs is not read."""
    assert set(hatched_with({}).values()) == {None}
````

Create `tests/lab/mechanics/doomscale/test_rules.py`:

````python
# ABOUTME: The Doomscale eggs a boss file's [doomscale] describes: its values and its refusals.
# ABOUTME: Each refusal says where the table is, so that the owner finds what to fix.

import pytest

from tests.lab.mechanics.doomscale.table import RULE, TABLE, WHERE, read
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.mechanics.doomscale.rules import FIELDS, Corner


def edited(old: str, new: str) -> str:
    """The table with `old`, which it holds once, replaced by `new`."""
    assert TABLE.count(old) == 1, old
    return TABLE.replace(old, new)


def test_a_table_is_read_in_milliseconds_and_yards_its_corners_in_their_order() -> None:
    assert RULE.difficulties == (5,)
    assert (RULE.egg, RULE.weakened, RULE.ravenous, RULE.shell) == (
        268164, 269200, 263900, 1300314
    )
    assert (
        RULE.hatch_after_ms, RULE.hatch_within_ms, RULE.strikes_apart_ms,
        RULE.delivered_within_ms, RULE.dead_carrier_ms, RULE.corner_before_ms,
        RULE.corner_after_ms, RULE.position_ms,
    ) == (90_800, 200, 2_500, 3_200, 500, 5_000, 500, 3_000)
    assert (RULE.corner_yards, RULE.near_yards) == (40, 15)
    assert RULE.corners == (
        Corner(name="haut gauche", x=-100, y=100), Corner(name="haut droite", x=100, y=100),
        Corner(name="bas gauche", x=-100, y=-100), Corner(name="bas droite", x=100, y=-100),
    )


@pytest.mark.parametrize("field", [name for name in FIELDS if name != "corners"])
def test_a_table_without_one_of_its_fields_is_refused(field: str) -> None:
    lines = [line for line in TABLE.splitlines() if not line.startswith(f"{field} =")]

    with pytest.raises(BossDataError, match=field) as refused:
        read("\n".join(lines))

    assert WHERE in str(refused.value)


@pytest.mark.parametrize(
    ("old", "new", "says"),
    [
        ("egg = 268164", 'egg = "268164"', "egg must be a positive whole number"),
        ("shell = 1300314", "shell = 0", "shell must be a positive whole number"),
        ("difficulties = [5]", "difficulties = []", "difficulties must be a list"),
        ("difficulties = [5]", "difficulties = [5, 5]", "difficulties must be a list"),
        ("near_yards = 15", "near_yards = 0", "near_yards must be a positive number of yards"),
        ("corner_yards = 40", 'corner_yards = "40"', "corner_yards must be a positive number"),
        ("position_seconds = 3", "position_seconds = -3", "position_seconds"),
        ("at = [100, 100]", "at = [100]", "corners must be tables"),
        ("at = [100, 100]", 'at = [100, "100"]', "corners must be tables"),
        ('name = "bas droite"', "", "corners must be tables"),
        ('name = "bas droite"', 'name = "bas gauche"', "a name of their own"),
        ('name = "bas droite"', 'name = " "', "a name of their own"),
    ],
)
def test_a_value_the_lab_cannot_apply_is_refused_by_its_name(
    old: str, new: str, says: str
) -> None:
    with pytest.raises(BossDataError, match=says) as refused:
        read(edited(old, new))

    assert WHERE in str(refused.value)


def test_a_table_with_no_corner_is_refused() -> None:
    without = TABLE.split("[[doomscale.corners]]")[0]

    with pytest.raises(BossDataError, match="corners"):
        read(without)
    with pytest.raises(BossDataError, match="corners must be tables"):
        read(without + "corners = []\n")
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/mechanics/doomscale/test_rules.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.mechanics.doomscale'` |
| `tests/lab/mechanics/doomscale/test_judge.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.mechanics.doomscale'` |

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/boss_data.py`:

````diff
--- a/src/wowperf/lab/boss_data.py
+++ b/src/wowperf/lab/boss_data.py
@@ -109,6 +109,31 @@ def check_verified(where: str, table: dict[str, Any]) -> None:
         )
 
 
+def check_ids(where: str, table: dict[str, Any], fields: tuple[str, ...]) -> None:
+    """Refuse a table one of whose `fields` is not an id of the game."""
+    for field in fields:
+        if not is_whole(table[field]) or table[field] <= 0:
+            raise BossDataError(
+                f"{where}: {field} must be a positive whole number, not {table[field]!r}"
+            )
+
+
+def difficulties_of(where: str, table: dict[str, Any]) -> tuple[int, ...]:
+    """The difficulties whose logs the table was checked against."""
+    difficulties = table["difficulties"]
+    if (
+        not isinstance(difficulties, list)
+        or not difficulties
+        or not all(map(is_whole, difficulties))
+        or len(set(difficulties)) != len(difficulties)
+    ):
+        raise BossDataError(
+            f"{where}: difficulties must be a list of one or more whole numbers, each once, "
+            f"not {difficulties!r}"
+        )
+    return tuple(difficulties)
+
+
 def milliseconds(where: str, table: dict[str, Any], field: str) -> int:
     """`field`'s positive number of seconds, in milliseconds."""
     seconds = table[field]
````

Create `src/wowperf/lab/mechanics/doomscale/__init__.py`:

````python
````

Create `src/wowperf/lab/mechanics/doomscale/judge.py`:

````python
# ABOUTME: What became of each Doomscale egg of one pull: who took it, from where, and how it ended.
# ABOUTME: Pure, over moments and positions already read; the boss file's rule holds every figure.

import math
from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.mechanics.doomscale.rules import Corner, DoomscaleRule


class Fate(StrEnum):
    """What became of an egg (design `2026-12-26-lab-doomscale-design.md` section 4.2).

    HATCHED is an egg no one carried, GROUND one still there when the pull ended before its
    hatch. UNKNOWN is what the log does not show: how a carry ended, or an egg gone from the
    ground with nobody seen to take it.
    """

    DELIVERED = "delivered"
    CARRIER_DIED = "carrier_died"
    HATCHED = "hatched"
    GROUND = "ground"
    UNKNOWN = "unknown"


class Standing(NamedTuple):
    """Where a player was, in yards, `at_ms` into the pull."""

    at_ms: int
    x: float
    y: float


class PullLog(NamedTuple):
    """What the log says of one pull, each moment in ms from its start: when each kind of add
    appeared, when the shell struck each player and when they died, and where the players
    were: those struck, around their first strike, in `pickups`, and everyone in `roster`, each
    player's places in time order."""

    end_ms: int
    eggs: Sequence[int]
    weakened: Sequence[int] = ()
    ravenous: Sequence[int] = ()
    strikes: Mapping[int, Sequence[int]] = {}
    deaths: Mapping[int, Sequence[int]] = {}
    pickups: Mapping[int, Sequence[Standing]] = {}
    roster: Mapping[int, Sequence[Standing]] = {}


class Bystander(Frozen):
    """A player beside an egg as it hatched: how far, and how long they had been there."""

    player: int
    yards: float
    stood_ms: int


class Egg(Frozen):
    """One egg. `corner` is None where the log does not tell which it was. `player` carried it,
    between the shell's first strike and its last, and `ended_ms` is when it was delivered or
    hatched. `beside` is None where who stood there was not read: only an egg hatched on the
    ground of a known corner has it."""

    corner: str | None
    fate: Fate
    player: int | None = None
    taken_ms: int | None = None
    last_ms: int | None = None
    ended_ms: int | None = None
    beside: tuple[Bystander, ...] | None = None


class _Carry(NamedTuple):
    first_ms: int
    last_ms: int
    player: int


def _carries(rule: DoomscaleRule, strikes: Mapping[int, Sequence[int]]) -> list[_Carry]:
    """Each run of the shell's strikes on one player, the earliest first."""
    found: list[_Carry] = []
    for player, moments in strikes.items():
        runs: list[list[int]] = []
        for at_ms in sorted(moments):
            if runs and at_ms - runs[-1][-1] <= rule.strikes_apart_ms:
                runs[-1].append(at_ms)
            else:
                runs.append([at_ms])
        found.extend(_Carry(run[0], run[-1], player) for run in runs)
    return sorted(found)


def _yards(standing: Standing, corner: Corner) -> float:
    return math.dist((standing.x, standing.y), (corner.x, corner.y))


def _corner(rule: DoomscaleRule, first_ms: int, standings: Sequence[Standing]) -> str | None:
    """The corner the carrier came nearest to around the pickup: by the first strike a mage or
    an evoker has often leapt away from it."""
    reached = [
        (_yards(standing, corner), corner.name)
        for standing in standings
        if -rule.corner_before_ms <= standing.at_ms - first_ms <= rule.corner_after_ms
        for corner in rule.corners
    ]
    yards, name = min(reached, default=(math.inf, ""))
    return name if yards <= rule.corner_yards else None


class _Ends(NamedTuple):
    """How each carry ended, by its place in the list, and the eggs no carry explains."""

    carried: dict[int, tuple[Fate, int]]
    hatched: list[int]
    delivered: list[int]


def _ends(rule: DoomscaleRule, carries: Sequence[_Carry], log: PullLog) -> _Ends:
    """A hatch goes first to the carrier who died with it, and only then a delivery to the
    carry that ended the longest ago: a dead carrier delivers nothing."""
    ends = _Ends({}, [], [])
    for at_ms in sorted(log.ravenous):
        died = [
            (abs(death_ms - at_ms), index)
            for index, carry in enumerate(carries)
            if index not in ends.carried
            for death_ms in log.deaths.get(carry.player, ())
            if carry.first_ms <= death_ms <= carry.last_ms + rule.delivered_within_ms
            and abs(death_ms - at_ms) <= rule.dead_carrier_ms
        ]
        if died:
            ends.carried[min(died)[1]] = (Fate.CARRIER_DIED, at_ms)
        else:
            ends.hatched.append(at_ms)
    for at_ms in sorted(log.weakened):
        ended = [
            (carry.last_ms, index)
            for index, carry in enumerate(carries)
            if index not in ends.carried
            and 0 <= at_ms - carry.last_ms <= rule.delivered_within_ms
        ]
        if ended:
            ends.carried[min(ended)[1]] = (Fate.DELIVERED, at_ms)
        else:
            ends.delivered.append(at_ms)
    return ends


def _beside(rule: DoomscaleRule, corner: Corner, at_ms: int, log: PullLog) -> list[Bystander]:
    """The living players within reach of the corner at `at_ms`, the nearest first, each since
    they last came within it. A position older than the rule allows says nothing of now."""
    found = []
    for player, standings in log.roster.items():
        seen = [
            (standing.at_ms, _yards(standing, corner))
            for standing in standings
            if standing.at_ms <= at_ms
        ]
        if not seen:
            continue
        last_ms, yards = seen[-1]
        if at_ms - last_ms > rule.position_ms or yards > rule.near_yards:
            continue
        if any(last_ms <= death_ms <= at_ms for death_ms in log.deaths.get(player, ())):
            continue
        since_ms = last_ms
        for moment_ms, away in reversed(seen):
            if away > rule.near_yards or since_ms - moment_ms > rule.position_ms:
                break
            since_ms = moment_ms
        found.append(Bystander(player=player, yards=yards, stood_ms=at_ms - since_ms))
    return sorted(found, key=lambda each: (each.yards, each.player))


def hatch_of(rule: DoomscaleRule, eggs: Sequence[int]) -> int:
    """When the eggs left on the ground hatch, `eggs` being when each appeared."""
    return min(eggs) + rule.hatch_after_ms


def _never_carried(
    rule: DoomscaleRule, ends: _Ends, count: int, log: PullLog, corners: Sequence[Corner]
) -> list[Egg]:
    """The eggs with no carry: `count` of them, or more where the log shows more end. The log
    ties none to a corner. They take `corners`, those no carry left from, where there is one for
    each and which is which makes no difference."""
    ended = [
        *((Fate.HATCHED, at_ms) for at_ms in ends.hatched),
        *((Fate.DELIVERED, at_ms) for at_ms in ends.delivered),
    ]
    is_over = log.end_ms >= hatch_of(rule, log.eggs) + rule.hatch_within_ms
    silent = Fate.UNKNOWN if is_over else Fate.GROUND
    fates: list[tuple[Fate, int | None]] = [
        *ended, *((silent, None) for _ in range(count - len(ended)))
    ]
    moments = [at_ms for _, at_ms in ended]
    are_alike = len({fate for fate, _ in fates}) == 1 and (
        not moments or max(moments) - min(moments) <= rule.hatch_within_ms
    )
    placed: Sequence[Corner | None] = (
        corners if are_alike and len(corners) == len(fates) else [None] * len(fates)
    )
    return [
        Egg(
            corner=None if corner is None else corner.name, fate=fate, ended_ms=at_ms,
            beside=(
                tuple(_beside(rule, corner, at_ms, log))
                if corner is not None and fate is Fate.HATCHED and at_ms is not None
                and log.roster else None
            ),
        )
        for corner, (fate, at_ms) in zip(placed, fates, strict=True)
    ]


def judge_eggs(rule: DoomscaleRule, log: PullLog) -> tuple[Egg, ...]:
    """Every egg of a pull that saw them: those carried, the first taken first, then the
    others."""
    carries = _carries(rule, log.strikes)
    ends = _ends(rule, carries, log)
    carried = []
    for index, carry in enumerate(carries):
        fate, ended_ms = ends.carried.get(index, (Fate.UNKNOWN, None))
        carried.append(
            Egg(
                corner=_corner(rule, carry.first_ms, log.pickups.get(carry.player, ())),
                fate=fate, player=carry.player, taken_ms=carry.first_ms, last_ms=carry.last_ms,
                ended_ms=ended_ms,
            )
        )
    left_from = {egg.corner for egg in carried}
    corners = [corner for corner in rule.corners if corner.name not in left_from]
    return (*carried, *_never_carried(rule, ends, len(log.eggs) - len(carries), log, corners))
````

Create `src/wowperf/lab/mechanics/doomscale/rules.py`:

````python
# ABOUTME: The raid lab's boss knowledge of the Doomscale eggs: ids, windows, reaches, corners.
# ABOUTME: Read from a boss file's [doomscale]; a table the lab cannot apply refuses the load.

from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import (
    BossDataError,
    check_ids,
    check_verified,
    difficulties_of,
    is_number,
    milliseconds,
    require,
)

IDS = ("egg", "weakened", "ravenous", "shell")
WINDOWS = (
    "hatch_after_seconds", "hatch_within_seconds", "strikes_apart_seconds",
    "delivered_within_seconds", "dead_carrier_seconds", "corner_before_seconds",
    "corner_after_seconds", "position_seconds",
)
REACHES = ("corner_yards", "near_yards")
FIELDS = ("verified", "difficulties", *IDS, *WINDOWS, *REACHES, "corners")


class Corner(Frozen):
    """Where an egg appears, as the page names it, in yards in the log's frame."""

    name: str
    x: float
    y: float


class DoomscaleRule(Frozen):
    """One boss's table, its windows in milliseconds and its reaches in yards."""

    difficulties: tuple[int, ...]
    egg: int
    weakened: int
    ravenous: int
    shell: int
    hatch_after_ms: int
    hatch_within_ms: int
    strikes_apart_ms: int
    delivered_within_ms: int
    dead_carrier_ms: int
    corner_before_ms: int
    corner_after_ms: int
    position_ms: int
    corner_yards: float
    near_yards: float
    corners: tuple[Corner, ...]


def _yards(where: str, table: dict[str, Any], field: str) -> float:
    yards = table[field]
    if not is_number(yards) or yards <= 0:
        raise BossDataError(
            f"{where}: {field} must be a positive number of yards, not {yards!r}"
        )
    return float(yards)


def _corners(where: str, table: dict[str, Any]) -> tuple[Corner, ...]:
    listed = table["corners"]
    if not isinstance(listed, list) or not listed or not all(
        isinstance(corner, dict)
        and isinstance(corner.get("name"), str)
        and isinstance(corner.get("at"), list)
        and len(corner["at"]) == 2
        and all(map(is_number, corner["at"]))
        for corner in listed
    ):
        raise BossDataError(
            f"{where}: corners must be tables, each with a name and an at of two numbers of "
            "yards, x and y"
        )
    names = [corner["name"] for corner in listed]
    if len(set(names)) != len(names) or not all(name.strip() for name in names):
        raise BossDataError(f"{where}: corners must each have a name of their own")
    return tuple(
        Corner(name=corner["name"], x=float(corner["at"][0]), y=float(corner["at"][1]))
        for corner in listed
    )


def doomscale_rule(where: str, table: dict[str, Any]) -> DoomscaleRule:
    """The rule a boss file's [doomscale] holds, `where` naming it in a refusal."""
    require(where, table, FIELDS)
    check_verified(where, table)
    difficulties = difficulties_of(where, table)
    check_ids(where, table, IDS)
    windows = {field: milliseconds(where, table, field) for field in WINDOWS}
    return DoomscaleRule(
        difficulties=difficulties,
        egg=table["egg"],
        weakened=table["weakened"],
        ravenous=table["ravenous"],
        shell=table["shell"],
        hatch_after_ms=windows["hatch_after_seconds"],
        hatch_within_ms=windows["hatch_within_seconds"],
        strikes_apart_ms=windows["strikes_apart_seconds"],
        delivered_within_ms=windows["delivered_within_seconds"],
        dead_carrier_ms=windows["dead_carrier_seconds"],
        corner_before_ms=windows["corner_before_seconds"],
        corner_after_ms=windows["corner_after_seconds"],
        position_ms=windows["position_seconds"],
        corner_yards=_yards(where, table, "corner_yards"),
        near_yards=_yards(where, table, "near_yards"),
        corners=_corners(where, table),
    )
````

Modify `src/wowperf/lab/mechanics/eggs/rules.py`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/rules.py
+++ b/src/wowperf/lab/mechanics/eggs/rules.py
@@ -7,7 +7,9 @@ from typing import Any
 from wowperf.domain.base import Frozen
 from wowperf.lab.boss_data import (
     BossDataError,
+    check_ids,
     check_verified,
+    difficulties_of,
     is_number,
     is_whole,
     milliseconds,
@@ -155,22 +157,8 @@ def egg_rule(where: str, table: dict[str, Any]) -> EggRule:
     a broken one would store eggs judged by the wrong rule."""
     require(where, table, FIELDS)
     check_verified(where, table)
-    difficulties = table["difficulties"]
-    if (
-        not isinstance(difficulties, list)
-        or not difficulties
-        or not all(map(is_whole, difficulties))
-        or len(set(difficulties)) != len(difficulties)
-    ):
-        raise BossDataError(
-            f"{where}: difficulties must be a list of one or more whole numbers, each once, "
-            f"not {difficulties!r}"
-        )
-    for field in IDS:
-        if not is_whole(table[field]) or table[field] <= 0:
-            raise BossDataError(
-                f"{where}: {field} must be a positive whole number, not {table[field]!r}"
-            )
+    difficulties = difficulties_of(where, table)
+    check_ids(where, table, IDS)
     windows = {field: milliseconds(where, table, field) for field in WINDOWS}
     minimum = table["hatch_min_players"]
     if not is_whole(minimum) or minimum < 1:
@@ -207,7 +195,7 @@ def egg_rule(where: str, table: dict[str, Any]) -> EggRule:
             f"not {difficulty}"
         )
     return EggRule(
-        difficulties=tuple(difficulties),
+        difficulties=difficulties,
         shell=table["shell"],
         hatch=table["hatch"],
         contact=table["contact"],
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,517 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss_data.py \
  src/wowperf/lab/mechanics/doomscale/__init__.py \
  src/wowperf/lab/mechanics/doomscale/judge.py \
  src/wowperf/lab/mechanics/doomscale/rules.py \
  src/wowperf/lab/mechanics/eggs/rules.py \
  tests/lab/mechanics/doomscale/__init__.py \
  tests/lab/mechanics/doomscale/table.py \
  tests/lab/mechanics/doomscale/test_judge.py \
  tests/lab/mechanics/doomscale/test_rules.py
```

Commit message:

```
Tell what became of each Doomscale egg

The log has no event for an egg picked up, and none for a try that
failed. What it has is the shell's strikes on whoever carries one, and
the add that comes out of it, so a carry and its end are read from
those, and an egg nothing explains is said to be unknown.
```

### Task 3: Read the eggs from the database, and measure them

The rows each rule asks for, for our pulls and the kills alike, in one reading. Positions are read around a carry and,
in our pulls, while the eggs are there. No name of another guild's player is read.

**Files:**
- Create: `src/wowperf/lab/mechanics/doomscale/facts.py`, `src/wowperf/lab/mechanics/doomscale/measures.py`, `src/wowperf/lab/mechanics/doomscale/read.py`
- Test (create): `tests/lab/mechanics/doomscale/pulls.py`, `tests/lab/mechanics/doomscale/test_measures.py`, `tests/lab/mechanics/doomscale/test_read.py`

**Interfaces:**
- Consumes:
  - Task 2
  - `records` (`database.py`), `Measure`, `Part`, `PullKey` (`measures.py`)
- Produces:
  - `DoomscalePull` with `key`, `taken`, `delivered` and `is_by_the_loss(at_ms)`
  - `DoomscaleRows(rule, pulls)` with `ours`, `kills` and `saw_the_hatch(pull)`
  - `read_doomscale(con, rule, scope_sql, scope) -> DoomscaleRows`
  - `doomscale_measures(facts) -> tuple[Measure, ...]`: `doomscale.taken`, `doomscale.delivered`
  - for the tests, `judged`, `carried`, `hatched`, `kill`, `KILLS`, `rows_of`, `put_pull`, `put_kills` and their like in `pulls.py`

- [ ] **Step 1: Write the tests**

Create `tests/lab/mechanics/doomscale/pulls.py`:

````python
# ABOUTME: Pulls that saw the Doomscale eggs, for the tests: judged ones, and rows of a database.
# ABOUTME: The square room of `table.py`, and the sanctioned names alone.

from itertools import count
from typing import Any

from tests.lab.mechanics.doomscale.table import (
    APPEARED,
    EGG,
    HATCH,
    RULE,
    SHELL,
    WEAKENED,
)
from tests.lab.rows import PULL_MS, fight, life, player, put, reach, reference, taken
from tests.lab.test_night_measures import DAY
from wowperf.lab.database import Connection
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull, DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import Bystander, Egg, Fate

CODE = "n1"
EMBERKIN, STONEWAKE, BRIALA, KIRILLITSA = 11, 12, 13, 14
"""The four players of these pulls, by actor id."""
NAMES = {EMBERKIN: "Emberkin", STONEWAKE: "Stonewake", BRIALA: "Bríala", KIRILLITSA: "Кириллица"}
ROLES: dict[int, str | None] = {
    EMBERKIN: "healer", STONEWAKE: "healer", BRIALA: "damage", KIRILLITSA: "damage"
}
SEQ = count()


# --- Judged pulls, for the measures and the sections


def carried(
    corner: str | None, player_id: int, taken_ms: int, ended_ms: int | None,
    fate: Fate = Fate.DELIVERED, last_ms: int | None = None,
) -> Egg:
    """An egg taken at `taken_ms`, the shell's last strike a second before its end."""
    last = last_ms if last_ms is not None else (ended_ms or taken_ms + 11_000) - 1_000
    return Egg(
        corner=corner, fate=fate, player=player_id, taken_ms=taken_ms, last_ms=last,
        ended_ms=ended_ms,
    )


def hatched(corner: str | None, *beside: Bystander, at_ms: int = HATCH) -> Egg:
    return Egg(
        corner=corner, fate=Fate.HATCHED, ended_ms=at_ms,
        beside=None if corner is None else beside,
    )


def on_the_ground(corner: str) -> Egg:
    return Egg(corner=corner, fate=Fate.GROUND)


def judged(
    fight_id: int, *eggs: Egg, reach_ms: int = HATCH + 10_000, code: str = CODE, **changes: Any
) -> DoomscalePull:
    """A pull of ours, lost ten seconds after the hatch unless `reach_ms` says."""
    return DoomscalePull(**{
        "report_code": code, "fight_id": fight_id, "is_ours": True, "outcome": "lost",
        "reach_ms": reach_ms, "hatch_ms": HATCH, "eggs": eggs, "roles": ROLES, "names": NAMES,
        **changes,
    })


def kill(code: str, *starts: int, roles: dict[int, str | None] = ROLES) -> DoomscalePull:
    """A kill of another guild, whose eggs are taken at `starts` and delivered 10 s later."""
    return judged(
        1,
        *(
            carried(corner.name, player_id, start, start + 10_000)
            for corner, player_id, start in zip(RULE.corners, ROLES, starts, strict=False)
        ),
        reach_ms=580_000, code=code, is_ours=False, outcome="kill", names={}, roles=roles,
    )


KILLS = (
    kill("k1", 258_000, 259_000, 260_000, 262_000), kill("k2", 257_000, 260_000, 261_000, 263_000),
    kill("k3", 259_000, 261_000, 263_000, 264_000),
)
"""The second egg is taken at 4:20 in the middle one of them, and each is delivered 10 s later."""


def rows_of(*pulls: DoomscalePull) -> DoomscaleRows:
    return DoomscaleRows(rule=RULE, pulls=pulls)


# --- Rows of a database


def put_pull(
    con: Connection, fight_id: int, *, code: str = CODE, side: str = "ours",
    reach_ms: int = HATCH + 10_000, end_ms: int = HATCH + 40_000, day: int = 1, eggs: int = 4,
    **changes: Any,
) -> None:
    """A pull of the four players in which the eggs appear. A kill of another guild where
    `side` says so, drawn from its board."""
    is_kill = side == "others"
    put(con, "fights", fight(
        fight_id, report_code=code, side=side, kill=is_kill, report_start_ms=DAY * day,
        end_ms=fight_id * PULL_MS + end_ms, **changes,
    ))
    put(con, "pull_reach", reach(
        fight_id, "kill" if is_kill else "lost", reach_ms, 2, report_code=code
    ))
    put(con, "players", *(
        player(fight_id, actor_id, name, role=ROLES[actor_id], report_code=code)
        for actor_id, name in NAMES.items()
    ))
    adds(con, fight_id, EGG, *([APPEARED] * eggs), code=code)
    if is_kill:
        put(con, "reference_kills", reference(
            fight_id, report_code=code, guild_id=sum(map(ord, code))
        ))


def adds(
    con: Connection, fight_id: int, game_id: int, *arrivals: int, code: str = CODE
) -> None:
    put(con, "add_lives", *(
        life(fight_id, 700, next(SEQ), at_ms, None, game_id=game_id, report_code=code)
        for at_ms in arrivals
    ))


def stands(
    con: Connection, fight_id: int, actor_id: int, at_ms: int, x: float, y: float,
    code: str = CODE,
) -> None:
    """A cast that places its caster, in yards."""
    put(con, "casts", {
        "report_code": code, "fight_id": fight_id, "seq": next(SEQ),
        "ts": fight_id * PULL_MS + at_ms, "event_type": "cast", "source_id": actor_id,
        "ability_id": 1, "resource_actor": 1, "x": round(100 * x), "y": round(100 * y),
    })


def dies(
    con: Connection, fight_id: int, actor_id: int, at_ms: int, code: str = CODE
) -> None:
    put(con, "deaths", {
        "report_code": code, "fight_id": fight_id, "seq": next(SEQ),
        "ts": fight_id * PULL_MS + at_ms, "target_id": actor_id,
    })


def carries(
    con: Connection, fight_id: int, actor_id: int, corner: int, taken_ms: int, *,
    strikes: int = 5, code: str = CODE,
) -> int:
    """A player takes the egg of the rule's `corner`-th corner. The shell's last strike."""
    place = RULE.corners[corner]
    stands(con, fight_id, actor_id, taken_ms - 1_000, place.x, place.y, code)
    moments = [taken_ms + 2_000 * n for n in range(strikes)]
    put(con, "damage_taken", *(
        taken(fight_id, next(SEQ), at_ms, actor_id, 90, ability_id=SHELL, report_code=code)
        for at_ms in moments
    ))
    return moments[-1]


def delivers(
    con: Connection, fight_id: int, actor_id: int, corner: int, taken_ms: int, code: str = CODE
) -> None:
    last_ms = carries(con, fight_id, actor_id, corner, taken_ms, code=code)
    adds(con, fight_id, WEAKENED, last_ms + 1_000, code=code)


def put_kills(con: Connection, *codes: str, day: int = 1) -> None:
    """Kills of other guilds, each of their four eggs delivered."""
    for code in codes:
        put_pull(con, 1, code=code, side="others", reach_ms=580_000, end_ms=580_000, day=day)
        for corner, actor_id in enumerate(NAMES):
            delivers(con, 1, actor_id, corner, 258_000 + 1_000 * corner, code)
````

Create `tests/lab/mechanics/doomscale/test_measures.py`:

````python
# ABOUTME: What the Doomscale eggs add to a night's measures, over pulls made by hand.
# ABOUTME: Which pulls count, at both sides of the hatch, and what each counts out of its eggs.

import pytest

from tests.lab.mechanics.doomscale.pulls import (
    BRIALA,
    CODE,
    EMBERKIN,
    KILLS,
    STONEWAKE,
    carried,
    hatched,
    judged,
    rows_of,
)
from tests.lab.mechanics.doomscale.table import HATCH
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, Unit
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull
from wowperf.lab.mechanics.doomscale.judge import Fate
from wowperf.lab.mechanics.doomscale.measures import doomscale_measures


def measured(*pulls: DoomscalePull) -> dict[str, Measure]:
    return {measure.key: measure for measure in doomscale_measures(rows_of(*pulls))}


THREE_TAKEN = (
    carried("haut gauche", EMBERKIN, 258_000, 268_000),
    carried("haut droite", STONEWAKE, 259_000, 270_000, Fate.CARRIER_DIED),
    carried("bas gauche", BRIALA, 262_000, 276_000),
    hatched("bas droite"),
)
"""One delivered at 4:28, one lost with its carrier, one delivered at 4:36, one never taken."""


def test_each_pull_counts_its_eggs_taken_and_those_delivered_before_its_loss() -> None:
    found = measured(judged(1, *THREE_TAKEN, reach_ms=268_000))

    assert found["doomscale.taken"].parts == {(CODE, 1): Part(3, 4)}
    assert found["doomscale.delivered"].parts == {(CODE, 1): Part(1, 4)}


@pytest.mark.parametrize(("after_ms", "counts"), [(199, False), (200, True)])
def test_only_a_pull_not_yet_lost_at_the_hatch_counts(after_ms: int, counts: bool) -> None:
    found = measured(
        judged(1, *THREE_TAKEN), judged(2, *THREE_TAKEN, reach_ms=HATCH + after_ms)
    )

    assert ((CODE, 2) in found["doomscale.taken"].parts) is counts
    assert ((CODE, 2) in found["doomscale.delivered"].parts) is counts


def test_the_kills_are_measured_beside_us() -> None:
    found = measured(judged(1, *THREE_TAKEN), *KILLS)

    for measure in found.values():
        assert measure.against_kills
        assert {key: part for key, part in measure.parts.items() if key != (CODE, 1)} == {
            ("k1", 1): Part(4, 4), ("k2", 1): Part(4, 4), ("k3", 1): Part(4, 4)
        }


def test_a_night_none_of_whose_pulls_got_there_adds_no_measure() -> None:
    assert measured(*KILLS) == {}
    assert measured(judged(1, *THREE_TAKEN, reach_ms=HATCH - 1), *KILLS) == {}


def test_both_are_shares_of_the_eggs_the_higher_the_better() -> None:
    found = measured(judged(1, *THREE_TAKEN))

    assert list(found) == ["doomscale.taken", "doomscale.delivered"]
    assert {(m.unit, m.better, m.badge) for m in found.values()} == {
        (Unit.PERCENT, Better.HIGHER, Badge.DERIVED)
    }
````

Create `tests/lab/mechanics/doomscale/test_read.py`:

````python
# ABOUTME: Reading the Doomscale eggs from a lab database: ours and the kills', each judged.
# ABOUTME: Rows are written straight in; other guilds' players are read, and none of them named.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.mechanics.doomscale.pulls import (
    BRIALA,
    CODE,
    EMBERKIN,
    KIRILLITSA,
    NAMES,
    ROLES,
    SEQ,
    STONEWAKE,
    adds,
    carries,
    delivers,
    dies,
    put_kills,
    put_pull,
    stands,
)
from tests.lab.mechanics.doomscale.table import APPEARED, HATCH, RAVENOUS, RULE, SHELL
from tests.lab.rows import ENCOUNTER, put, taken
from wowperf.lab.database import Connection
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull, DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import Bystander, Fate
from wowperf.lab.mechanics.doomscale.read import read_doomscale
from wowperf.lab.store import connect

ALL = "encounter_id = ? AND difficulty = ?"
HIGH_LEFT = RULE.corners[0]


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def read(con: Connection, scope: str = ALL) -> DoomscaleRows:
    return read_doomscale(con, RULE, scope, [ENCOUNTER, 5])


def only(con: Connection) -> DoomscalePull:
    [pull] = read(con).pulls
    return pull


def test_a_pull_of_ours_is_read_from_its_start_with_its_players_named(con: Connection) -> None:
    put_pull(con, 3)
    delivers(con, 3, EMBERKIN, 0, 258_000)
    last_ms = carries(con, 3, KIRILLITSA, 3, 262_000)
    dies(con, 3, KIRILLITSA, last_ms + 500)
    adds(con, 3, RAVENOUS, HATCH, HATCH, last_ms + 600)
    # What another ability does to a player says nothing of an egg.
    put(con, "damage_taken", *(
        taken(3, next(SEQ), 255_000, BRIALA, 90, ability_id=other, report_code=CODE)
        for other in (SHELL - 1, SHELL + 1)
    ))

    pull = only(con)

    assert (pull.key, pull.is_ours, pull.outcome) == ((CODE, 3), True, "lost")
    assert (pull.reach_ms, pull.hatch_ms) == (HATCH + 10_000, HATCH)
    assert (pull.names, pull.roles) == (NAMES, ROLES)
    assert [(egg.corner, egg.player, egg.fate, egg.taken_ms, egg.ended_ms)
            for egg in pull.eggs] == [
        ("haut gauche", EMBERKIN, Fate.DELIVERED, 258_000, 267_000),
        ("bas droite", KIRILLITSA, Fate.CARRIER_DIED, 262_000, 270_600),
        ("haut droite", None, Fate.HATCHED, None, HATCH),
        ("bas gauche", None, Fate.HATCHED, None, HATCH),
    ]


def test_a_kill_of_another_guild_is_read_and_no_one_in_it_named(con: Connection) -> None:
    put_kills(con, "k1")

    pull = only(con)

    assert (pull.key, pull.is_ours, pull.outcome) == (("k1", 1), False, "kill")
    assert [(egg.corner, egg.player, egg.fate) for egg in pull.eggs] == [
        (corner.name, player, Fate.DELIVERED)
        for corner, player in zip(RULE.corners, NAMES, strict=True)
    ]
    assert (pull.names, pull.roles) == ({}, ROLES)


def test_a_pull_lost_before_the_eggs_appear_is_not_one_that_saw_them(con: Connection) -> None:
    put_pull(con, 1, eggs=0)
    put_pull(con, 2)

    found = read(con)

    assert [pull.fight_id for pull in found.pulls] == [2]
    assert [egg.fate for egg in found.pulls[0].eggs] == [Fate.UNKNOWN] * 4


def test_the_scope_alone_says_which_pulls_are_read(con: Connection) -> None:
    put_pull(con, 1)
    put_pull(con, 2, encounter_id=3000)
    put_pull(con, 3, difficulty=4)
    put_kills(con, "k1")

    ours = read(con, f"side = 'ours' AND {ALL}")

    assert [pull.key for pull in ours.pulls] == [(CODE, 1)]
    assert [pull.key for pull in read(con).kills] == [("k1", 1)]


def beside(pull: DoomscalePull) -> dict[str | None, tuple[Bystander, ...] | None]:
    return {egg.corner: egg.beside for egg in pull.eggs}


def test_who_stood_beside_is_read_from_casts_and_from_hits_taken(con: Connection) -> None:
    put_pull(con, 1)
    adds(con, 1, RAVENOUS, *[HATCH] * 4)
    stands(con, 1, EMBERKIN, HATCH - 2_000, HIGH_LEFT.x + 3, HIGH_LEFT.y)
    put(con, "damage_taken", taken(
        1, next(SEQ), HATCH - 1_000, BRIALA, 90, report_code=CODE, resource_actor=2,
        x=round(100 * HIGH_LEFT.x), y=round(100 * (HIGH_LEFT.y + 4)),
    ))
    # Neither an add nor a player who has not moved for long is beside anything.
    stands(con, 1, 701, HATCH - 1_000, HIGH_LEFT.x, HIGH_LEFT.y)
    stands(con, 1, STONEWAKE, HATCH - 4_000, HIGH_LEFT.x, HIGH_LEFT.y)

    found = beside(only(con))

    assert found == {
        "haut gauche": (
            Bystander(player=EMBERKIN, yards=3, stood_ms=2_000),
            Bystander(player=BRIALA, yards=4, stood_ms=1_000),
        ),
        "haut droite": (), "bas gauche": (), "bas droite": (),
    }


def test_nobody_waits_beside_an_egg_that_is_not_there_yet(con: Connection) -> None:
    """A position every two seconds, from ten seconds before the eggs appear to the hatch."""
    put_pull(con, 1)
    adds(con, 1, RAVENOUS, *[HATCH] * 4)
    for at_ms in range(APPEARED - 10_000, HATCH, 2_000):
        stands(con, 1, EMBERKIN, at_ms, HIGH_LEFT.x, HIGH_LEFT.y)

    [stood] = beside(only(con))["haut gauche"] or ()

    assert stood.stood_ms == HATCH - APPEARED


def test_who_stood_beside_an_egg_of_a_kill_is_not_read(con: Connection) -> None:
    """No kill has let one hatch: this one did, for the test."""
    put_pull(con, 1, code="k1", side="others")
    adds(con, 1, RAVENOUS, *[HATCH] * 4, code="k1")
    stands(con, 1, EMBERKIN, HATCH - 1_000, HIGH_LEFT.x, HIGH_LEFT.y, code="k1")

    assert set(beside(only(con)).values()) == {None}
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/mechanics/doomscale/test_read.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.mechanics.doomscale.facts'` |
| `tests/lab/mechanics/doomscale/test_measures.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.mechanics.doomscale.facts'` |

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/mechanics/doomscale/facts.py`:

````python
# ABOUTME: The Doomscale eggs a page holds, pull by pull, and what is counted on each pull.
# ABOUTME: Shared by the measures and the sections, so that both count one way.

from wowperf.domain.base import Frozen
from wowperf.lab.measures import PullKey
from wowperf.lab.mechanics.doomscale.judge import Egg, Fate
from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule


class DoomscalePull(Frozen):
    """The eggs of one pull that saw them. `hatch_ms` is when those left on the ground hatch,
    from the pull's start as `reach_ms` is. `roles` and `names` are by actor id, and a kill of
    another guild has no names."""

    report_code: str
    fight_id: int
    is_ours: bool
    outcome: str
    reach_ms: int
    hatch_ms: int
    eggs: tuple[Egg, ...]
    roles: dict[int, str | None]
    names: dict[int, str]

    @property
    def key(self) -> PullKey:
        return self.report_code, self.fight_id

    @property
    def taken(self) -> int:
        """The eggs that did not hatch on the ground."""
        return sum(egg.fate is not Fate.HATCHED for egg in self.eggs)

    @property
    def delivered(self) -> int:
        """The eggs delivered no later than the pull's loss."""
        return sum(
            egg.fate is Fate.DELIVERED and self.is_by_the_loss(egg.ended_ms) for egg in self.eggs
        )

    def is_by_the_loss(self, at_ms: int | None) -> bool:
        return at_ms is not None and at_ms <= self.reach_ms


class DoomscaleRows(Frozen):
    """The pulls of a page that saw the eggs, ours and the kills beside them."""

    rule: DoomscaleRule
    pulls: tuple[DoomscalePull, ...] = ()

    @property
    def ours(self) -> tuple[DoomscalePull, ...]:
        return tuple(pull for pull in self.pulls if pull.is_ours)

    @property
    def kills(self) -> tuple[DoomscalePull, ...]:
        return tuple(pull for pull in self.pulls if not pull.is_ours)

    def saw_the_hatch(self, pull: DoomscalePull) -> bool:
        """Whether the pull was not yet lost when its eggs hatched. One lost just before would
        count one egg taken out of one, so it counts for nothing (design section 6)."""
        return pull.reach_ms >= pull.hatch_ms + self.rule.hatch_within_ms
````

Create `src/wowperf/lab/mechanics/doomscale/measures.py`:

````python
# ABOUTME: What the Doomscale eggs add to a night's measures: those taken, and those delivered.
# ABOUTME: Pure, over the pulls not yet lost when the eggs hatch, each out of its own eggs.

from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, Unit
from wowperf.lab.mechanics.doomscale.facts import DoomscaleRows


def doomscale_measures(facts: DoomscaleRows) -> tuple[Measure, ...]:
    """Both measures, over the pulls of both sides that saw the hatch; none where no pull of
    ours did, on any of the nights compared."""
    counted = [pull for pull in facts.pulls if facts.saw_the_hatch(pull)]
    if not any(pull.is_ours for pull in counted):
        return ()
    found = (
        ("doomscale.taken", "Œufs Doomscale ramassés",
         {pull.key: Part(pull.taken, len(pull.eggs)) for pull in counted}),
        ("doomscale.delivered", "Œufs Doomscale livrés avant la perte",
         {pull.key: Part(pull.delivered, len(pull.eggs)) for pull in counted}),
    )
    return tuple(
        Measure(
            key=key, label=label, unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED,
            parts=parts, against_kills=True,
        )
        for key, label, parts in found
    )
````

Create `src/wowperf/lab/mechanics/doomscale/read.py`:

````python
# ABOUTME: Reads the Doomscale eggs of our pulls and of the kills near them, and judges each.
# ABOUTME: Everything comes from the lab's own tables; no player of another guild is named.

from collections import defaultdict
from collections.abc import Sequence
from typing import Any

from wowperf.lab.database import Connection, records
from wowperf.lab.measures import PullKey
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull, DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import PullLog, Standing, hatch_of, judge_eggs
from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule

ByPull = dict[PullKey, dict[int, list[Any]]]
"""What each pull holds under an id: moments, or places."""


def _by_pull(rows: Sequence[dict[str, Any]], value: str) -> ByPull:
    found: ByPull = defaultdict(lambda: defaultdict(list))
    for row in rows:
        found[row["report_code"], row["fight_id"]][row["id"]].append(row[value])
    return found


def _standings(rows: Sequence[dict[str, Any]]) -> ByPull:
    found: ByPull = defaultdict(lambda: defaultdict(list))
    for row in rows:
        found[row["report_code"], row["fight_id"]][row["id"]].append(
            Standing(row["at_ms"], row["x"], row["y"])
        )
    return found


def read_doomscale(
    con: Connection, rule: DoomscaleRule, scope_sql: str, scope: Sequence[object]
) -> DoomscaleRows:
    """The eggs of every pull `scope_sql` keeps, each judged. Positions are read only where a
    rule asks for them: the struck players' around their carry, and everyone's in our pulls
    where an egg hatched, while the eggs were there."""
    seen = (
        "seen AS (SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.end_ms, "
        "min(a.arrival_ms) AS appeared_ms "
        f"FROM (SELECT * FROM fights WHERE {scope_sql}) f "
        "JOIN add_lives a USING (report_code, fight_id) WHERE a.game_id = ? GROUP BY ALL)"
    )
    asked = [*scope, rule.egg]
    pulls = records(
        con,
        f"WITH {seen} SELECT s.*, r.outcome, r.reach_ms FROM seen s "
        "JOIN pull_reach r USING (report_code, fight_id) ORDER BY s.report_code, s.start_ms",
        asked,
    )
    adds = _by_pull(records(
        con,
        f"WITH {seen} SELECT report_code, fight_id, a.game_id AS id, a.arrival_ms AS at_ms "
        "FROM seen JOIN add_lives a USING (report_code, fight_id) "
        "WHERE a.game_id IN (?, ?, ?)",
        [*asked, rule.egg, rule.weakened, rule.ravenous],
    ), "at_ms")
    strikes = _by_pull(records(
        con,
        f"WITH {seen} SELECT report_code, fight_id, d.target_id AS id, "
        "d.ts - s.start_ms AS at_ms FROM seen s "
        "JOIN damage_taken d USING (report_code, fight_id) WHERE d.ability_id = ?",
        [*asked, rule.shell],
    ), "at_ms")
    deaths = _by_pull(records(
        con,
        f"WITH {seen} SELECT report_code, fight_id, d.target_id AS id, "
        "d.ts - s.start_ms AS at_ms FROM seen s JOIN deaths d USING (report_code, fight_id)",
        asked,
    ), "at_ms")
    pickups = _standings(records(
        con,
        f"""
WITH {seen}, struck AS (
  SELECT report_code, fight_id, d.target_id AS actor_id, s.start_ms,
         min(d.ts) - ? AS from_ts, max(d.ts) + ? AS to_ts
  FROM seen s JOIN damage_taken d USING (report_code, fight_id)
  WHERE d.ability_id = ? GROUP BY ALL
)
SELECT report_code, fight_id, p.actor_id AS id, p.ts - s.start_ms AS at_ms,
       p.x / 100.0 AS x, p.y / 100.0 AS y
FROM struck s JOIN positions p USING (report_code, fight_id, actor_id)
WHERE p.ts BETWEEN s.from_ts AND s.to_ts ORDER BY p.ts, x, y
""",
        [*asked, rule.corner_before_ms, rule.corner_after_ms, rule.shell],
    ))
    roster = _standings(records(
        con,
        f"""
WITH {seen}, hatched AS (
  SELECT report_code, fight_id, s.start_ms, s.appeared_ms, max(a.arrival_ms) AS last_ms
  FROM seen s JOIN add_lives a USING (report_code, fight_id)
  WHERE s.side = 'ours' AND a.game_id = ? GROUP BY ALL
)
SELECT report_code, fight_id, p.actor_id AS id, p.ts - h.start_ms AS at_ms,
       p.x / 100.0 AS x, p.y / 100.0 AS y
FROM hatched h JOIN players w USING (report_code, fight_id)
JOIN positions p USING (report_code, fight_id, actor_id)
WHERE p.ts - h.start_ms BETWEEN h.appeared_ms AND h.last_ms ORDER BY p.ts, x, y
""",
        [*asked, rule.ravenous],
    ))
    # A name is read on our side alone: the page never names another guild's player, and this
    # reader never holds one.
    players: dict[PullKey, list[dict[str, Any]]] = defaultdict(list)
    for row in records(
        con,
        f"WITH {seen} SELECT report_code, fight_id, w.actor_id, w.role, "
        "CASE WHEN s.side = 'ours' THEN w.name END AS name "
        "FROM seen s JOIN players w USING (report_code, fight_id)",
        asked,
    ):
        players[row["report_code"], row["fight_id"]].append(row)
    found = []
    for pull in pulls:
        key = (pull["report_code"], pull["fight_id"])
        appeared = adds[key][rule.egg]
        log = PullLog(
            end_ms=pull["end_ms"] - pull["start_ms"], eggs=appeared,
            weakened=adds[key][rule.weakened], ravenous=adds[key][rule.ravenous],
            strikes=strikes[key], deaths=deaths[key], pickups=pickups[key], roster=roster[key],
        )
        found.append(
            DoomscalePull(
                report_code=key[0], fight_id=key[1], is_ours=pull["side"] == "ours",
                outcome=pull["outcome"], reach_ms=pull["reach_ms"],
                hatch_ms=hatch_of(rule, appeared), eggs=judge_eggs(rule, log),
                roles={row["actor_id"]: row["role"] for row in players[key]},
                names={
                    row["actor_id"]: row["name"] for row in players[key] if row["name"]
                },
            )
        )
    return DoomscaleRows(rule=rule, pulls=tuple(found))
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,530 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/mechanics/doomscale/facts.py \
  src/wowperf/lab/mechanics/doomscale/measures.py \
  src/wowperf/lab/mechanics/doomscale/read.py \
  tests/lab/mechanics/doomscale/pulls.py \
  tests/lab/mechanics/doomscale/test_measures.py \
  tests/lab/mechanics/doomscale/test_read.py
```

Commit message:

```
Read the Doomscale eggs from the database, and measure them

A pull lost at 4:20 with one egg in hand would count one taken out of
one, so only the pulls not yet lost when the eggs hatch are counted. A
night none of whose pulls got that far has no value, not a zero.
```

### Task 4: Set the eggs beside the kills'

The views of both pages: which pulls are drawn, where each moment falls on the tracks, every figure written out.

**Files:**
- Create: `src/wowperf/lab/mechanics/doomscale/model.py`
- Test (create): `tests/lab/mechanics/doomscale/nights.py`, `tests/lab/mechanics/doomscale/test_model.py`

**Interfaces:**
- Consumes:
  - Task 3
  - `spread`, `clock`, `count_text`, `seconds_text` (`figures.py`), `MIN_KILLS` (`comparable.py`)
- Produces:
  - `NightDoomscale` and `build_night_doomscale(rows, attempts)`
  - `BossDoomscale` and `build_boss_doomscale(rows, nights)`
  - `is_drawn(pull) -> bool`
  - for the tests, `NIGHT`, `ATTEMPTS`, its four pulls and `every_pull_read` in `nights.py`

- [ ] **Step 1: Write the tests**

Create `tests/lab/mechanics/doomscale/nights.py`:

````python
# ABOUTME: A night that reaches every state of a Doomscale egg, for the tests of the sections.
# ABOUTME: Three pulls drawn, one lost too early to be, and three kills beside them.

from tests.lab.mechanics.doomscale.pulls import (
    BRIALA,
    EMBERKIN,
    KILLS,
    KIRILLITSA,
    STONEWAKE,
    carried,
    hatched,
    judged,
    on_the_ground,
    rows_of,
)
from tests.lab.mechanics.doomscale.table import HATCH
from wowperf.lab.mechanics.doomscale.facts import DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import Bystander, Fate
from wowperf.lab.sections import MechanicFacts

LOST_WITH_AN_EGG = judged(
    3,
    carried("bas droite", KIRILLITSA, 258_000, 270_600, Fate.CARRIER_DIED, last_ms=270_000),
    carried("haut gauche", EMBERKIN, 260_000, 272_000, last_ms=271_000),
    hatched(
        "bas gauche",
        Bystander(player=BRIALA, yards=3.4, stood_ms=6_200),
        Bystander(player=STONEWAKE, yards=0.6, stood_ms=11_400),
    ),
    hatched("haut droite"),
    reach_ms=271_000,
)
"""Lost at 4:31: one egg hatched just before with its carrier, one delivered at 4:32, after
the loss, and two that nobody took, with two players beside one of them and nobody by the other."""

LOST_EARLIER = judged(
    1,
    carried("haut droite", STONEWAKE, 256_000, None, Fate.UNKNOWN, last_ms=262_000),
    on_the_ground("haut gauche"), on_the_ground("bas gauche"), on_the_ground("bas droite"),
    reach_ms=257_000,
)
"""Lost at 4:17, a second after its only egg was taken, and over before the others hatch."""

CORNERS_UNKNOWN = judged(
    2,
    carried(None, EMBERKIN, 261_000, 270_000),
    hatched(None), hatched(None), hatched(None, at_ms=HATCH + 200),
)
"""An egg taken out of reach of every corner, so that nothing says where the others were."""

TOO_EARLY = judged(
    4, *(on_the_ground(name) for name in ("haut gauche", "haut droite")), reach_ms=200_000
)
"""Lost before any of its eggs was taken or hatched."""

ATTEMPTS = {1: 5, 2: 6, 3: 2, 4: 3}
"""The pull numbers of the night, by fight id: fight 3 was pulled first."""

NIGHT = rows_of(LOST_EARLIER, CORNERS_UNKNOWN, LOST_WITH_AN_EGG, TOO_EARLY, *KILLS)


def every_pull_read(rows: DoomscaleRows) -> tuple[MechanicFacts, ...]:
    """What a page reads of the eggs, which are read when it is written: none is left out."""
    return (
        MechanicFacts(
            mechanic="doomscale", read=len(rows.ours), other_version=0, never=0, facts=rows
        ),
    )
````

Create `tests/lab/mechanics/doomscale/test_model.py`:

````python
# ABOUTME: The Doomscale eggs' view models: which pulls are drawn, where, and what is counted.
# ABOUTME: Figures, places and counts alone; the sentences are the sections' tests.

import pytest

from tests.lab.mechanics.doomscale.nights import (
    ATTEMPTS,
    CORNERS_UNKNOWN,
    LOST_EARLIER,
    LOST_WITH_AN_EGG,
    NIGHT,
    TOO_EARLY,
)
from tests.lab.mechanics.doomscale.pulls import (
    BRIALA,
    EMBERKIN,
    KILLS,
    KIRILLITSA,
    STONEWAKE,
    carried,
    hatched,
    judged,
    kill,
    on_the_ground,
    rows_of,
)
from tests.lab.mechanics.doomscale.table import HATCH
from wowperf.lab.figures import Spread
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull
from wowperf.lab.mechanics.doomscale.judge import Fate
from wowperf.lab.mechanics.doomscale.model import (
    Beside,
    BossColumn,
    NightDoomscale,
    PullGroup,
    build_boss_doomscale,
    build_night_doomscale,
    is_drawn,
)


def night(*pulls: DoomscalePull) -> NightDoomscale:
    return build_night_doomscale(rows_of(*pulls), ATTEMPTS)


def group(pull: DoomscalePull, *others: DoomscalePull) -> PullGroup:
    """The pull's lines, drawn beside the others."""
    [found] = [
        each for each in night(pull, *others).pulls if each.attempt == ATTEMPTS[pull.fight_id]
    ]
    return found


def test_the_pulls_are_drawn_in_the_night_s_order_and_the_early_ones_counted() -> None:
    view = build_night_doomscale(NIGHT, ATTEMPTS)

    assert [(pull.attempt, pull.outcome, pull.clock) for pull in view.pulls] == [
        (2, "lost", "4:31"), (5, "lost", "4:17"), (6, "lost", "4:35")
    ]
    assert view.others == 1


@pytest.mark.parametrize(
    ("pull", "drawn"),
    [
        (judged(1, carried("bas droite", EMBERKIN, 260_000, 270_000), reach_ms=260_000), True),
        (judged(1, carried("bas droite", EMBERKIN, 260_000, 270_000), reach_ms=259_999), False),
        (judged(1, hatched("bas droite"), reach_ms=HATCH), True),
        (judged(1, hatched("bas droite"), reach_ms=HATCH - 1), False),
        (judged(1, on_the_ground("bas droite"), reach_ms=260_000), False),
    ],
    ids=["taken at the loss", "taken after it", "hatched at it", "hatched after it", "neither"],
)
def test_a_pull_is_drawn_when_an_egg_was_taken_or_hatched_by_its_loss(
    pull: DoomscalePull, drawn: bool
) -> None:
    assert is_drawn(pull) is drawn


def test_the_eggs_are_in_the_corners_order_and_say_what_became_of_them() -> None:
    rows = group(LOST_WITH_AN_EGG).rows

    assert [(row.corner, row.fate, row.carrier, row.taken, row.last, row.ended,
             row.is_after_loss) for row in rows] == [
        ("haut gauche", Fate.DELIVERED, "Emberkin", "4:20", "4:31", "4:32", True),
        ("haut droite", Fate.HATCHED, None, None, None, "4:25", False),
        ("bas gauche", Fate.HATCHED, None, None, None, "4:25", False),
        ("bas droite", Fate.CARRIER_DIED, "Кириллица", "4:18", "4:30", "4:31", False),
    ]
    assert [row.tip_id for row in rows] == [f"tip-dm-3-{place}" for place in (1, 2, 3, 4)]


def test_an_egg_of_an_unknown_corner_comes_last() -> None:
    known = judged(1, carried(None, EMBERKIN, 260_000, 270_000), hatched("bas droite"))

    assert [row.corner for row in group(known).rows] == ["bas droite", None]


def test_an_egg_whose_end_the_log_does_not_tell_is_drawn_to_its_last_strike() -> None:
    [unread, *_] = [row for row in group(LOST_EARLIER, CORNERS_UNKNOWN).rows if row.bar]
    whole = group(CORNERS_UNKNOWN, LOST_EARLIER).rows

    assert (unread.last, unread.ended, unread.is_after_loss) == ("4:22", None, False)
    assert unread.bar is not None
    # From 4:16 to 4:22, on tracks from two seconds before 4:16 to two after 4:30.
    assert (unread.bar.left, unread.bar.width) == (11.11, 33.33)
    assert [row.bar is None for row in whole] == [False, True, True, True]


def test_those_beside_are_rounded_and_the_longest_wait_is_said_apart() -> None:
    [_, nobody, some, taken] = group(LOST_WITH_AN_EGG).rows

    assert some.beside == (
        Beside(player="Bríala", yards="3", stood="6"),
        Beside(player="Stonewake", yards="1", stood="11"),
    )
    assert some.longest == "11"
    assert (nobody.beside, nobody.longest) == ((), None)
    assert (taken.beside, taken.longest) == (None, None)


def test_a_moment_falls_where_its_track_says() -> None:
    """The tracks run from two seconds before 4:18 to two after 4:32: eighteen seconds."""
    pull = group(LOST_WITH_AN_EGG)
    [delivered, hatched_alone, _, died] = pull.rows

    assert pull.hatch_left == hatched_alone.mark_left == round(100 * 8_800 / 18_000, 2)
    assert pull.loss_left == round(100 * 15_000 / 18_000, 2)
    assert died.bar is not None and delivered.bar is not None
    assert (died.bar.left, died.bar.width) == (11.11, 70.0)
    assert (delivered.bar.left, delivered.mark_left) == (22.22, None)


def test_a_loss_far_after_the_eggs_is_not_on_their_tracks() -> None:
    late = LOST_WITH_AN_EGG.model_copy(update={"reach_ms": 274_001})

    assert group(late).loss_left is None
    assert group(late).clock == "4:34"
    assert group(late.model_copy(update={"reach_ms": 274_000})).loss_left == 100


def test_the_clock_s_marks_are_few_and_whole() -> None:
    ticks = build_night_doomscale(NIGHT, ATTEMPTS).ticks

    assert [tick.clock for tick in ticks] == ["4:15", "4:20", "4:25", "4:30", "4:35"]
    # From two seconds before 4:16 to two after 4:33.
    assert (ticks[0].left, ticks[-1].left) == (round(100 * 1_000 / 21_000, 2), 100)


def test_the_kills_eggs_are_lined_up_in_the_order_each_kill_took_them() -> None:
    kills = night(*KILLS).kills

    assert kills is not None and kills.kills == 3
    assert [(row.rank, row.taken, row.delivered) for row in kills.rows] == [
        (1, Spread(median="4:18", low="4:17", high="4:19", count=3),
         Spread(median="4:28", low="4:27", high="4:29", count=3)),
        (2, Spread(median="4:20", low="4:19", high="4:21", count=3),
         Spread(median="4:30", low="4:29", high="4:31", count=3)),
        (3, Spread(median="4:21", low="4:20", high="4:23", count=3),
         Spread(median="4:31", low="4:30", high="4:33", count=3)),
        (4, Spread(median="4:23", low="4:22", high="4:24", count=3),
         Spread(median="4:33", low="4:32", high="4:34", count=3)),
    ]
    # From two seconds before 4:18 to two after 4:33.
    assert (kills.rows[0].bar.left, kills.rows[0].bar.width) == (10.53, 52.63)
    assert kills.hatch_left == round(100 * 8_800 / 19_000, 2)
    assert [row.tip_id for row in kills.rows] == [f"tip-dm-k{rank}" for rank in (1, 2, 3, 4)]


def test_a_kill_that_took_fewer_eggs_counts_on_the_lines_it_has() -> None:
    kills = night(*KILLS, kill("k4", 250_000)).kills

    assert kills is not None
    assert [(row.rank, row.taken.count) for row in kills.rows] == [(1, 4), (2, 3), (3, 3), (4, 3)]


def test_an_egg_a_kill_lost_with_its_carrier_is_taken_and_not_delivered() -> None:
    first, *others = KILLS[0].eggs
    lost = KILLS[0].model_copy(update={
        "eggs": (first.model_copy(update={"fate": Fate.CARRIER_DIED}), *others)
    })
    kills = night(lost, *KILLS[1:]).kills

    assert kills is not None
    assert (kills.rows[0].taken.count, kills.rows[0].delivered.count) == (3, 2)


def test_the_carriers_are_the_roles_that_carry_in_the_most_kills() -> None:
    tank = {EMBERKIN: "tank", STONEWAKE: "healer", BRIALA: "damage", KIRILLITSA: None}
    starts = (258_000, 259_000, 260_000, 262_000)
    usual = night(*KILLS, kill("k4", *starts, roles=tank)).kills
    tied = night(KILLS[0], kill("k4", *starts, roles=tank)).kills

    assert usual is not None and usual.carriers is not None
    assert (usual.carriers.roles, usual.carriers.kills) == ((("healer", 2), ("damage", 2)), 3)
    assert tied is not None and tied.carriers is not None
    assert tied.carriers.roles == (("healer", 2), ("damage", 2))


def test_kills_whose_carriers_the_log_does_not_show_name_no_role() -> None:
    kills = night(kill("k1"), LOST_WITH_AN_EGG).kills

    assert kills is not None
    assert (kills.carriers, kills.rows) == (None, ())


def test_a_night_that_saw_no_egg_has_no_track() -> None:
    view = night()

    assert (view.kills, view.pulls, view.others, view.ticks, view.hatch) == (None, (), 0, (), None)


def test_a_night_lost_too_early_still_has_the_kills_beside_it() -> None:
    alone, beside = night(TOO_EARLY), night(TOO_EARLY, *KILLS)

    assert (alone.pulls, alone.others, alone.ticks, alone.hatch) == ((), 1, (), "4:25")
    assert beside.kills is not None
    assert (beside.pulls, beside.others) == ((), 1)


def test_the_legend_lists_the_states_drawn_alone() -> None:
    assert build_night_doomscale(NIGHT, ATTEMPTS).fates == (
        Fate.DELIVERED, Fate.CARRIER_DIED, Fate.UNKNOWN, Fate.HATCHED, Fate.GROUND
    )
    assert night(CORNERS_UNKNOWN, TOO_EARLY).fates == (Fate.DELIVERED, Fate.HATCHED)


def test_the_rules_figures_are_written_as_the_sentences_state_them() -> None:
    view = night()

    assert (view.hatch_after, view.hatch_within, view.strikes_apart, view.delivered_within) == (
        "90,8", "0,2", "2,5", "3,2"
    )
    assert (view.dead_carrier, view.corner_before, view.corner_after, view.position) == (
        "0,5", "5", "0,5", "3"
    )
    assert (view.corner_yards, view.near_yards, view.least_kills) == ("40", "15", 3)


def test_the_boss_page_counts_each_night_s_eggs_and_the_kills_beside() -> None:
    """Fights 2 and 3 reached the hatch: five eggs of eight hatched on the ground, and one of
    the two delivered was, a second after the loss."""
    other = LOST_EARLIER.model_copy(update={"report_code": "n0"})
    rows = rows_of(*(pull for pull in NIGHT.pulls if pull.fight_id != 1 or not pull.is_ours), other)

    view = build_boss_doomscale(rows, ["n0", "n1", "n9"])

    assert view.nights == (
        BossColumn(saw=1, hatched=0, eggs=0, taken=0, delivered=0),
        BossColumn(saw=3, hatched=2, eggs=8, taken=3, delivered=1),
        BossColumn(saw=0, hatched=0, eggs=0, taken=0, delivered=0),
    )
    assert view.kills == BossColumn(saw=3, hatched=3, eggs=12, taken=12, delivered=12)
    assert build_boss_doomscale(rows_of(other), ["n0"]).kills is None
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/mechanics/doomscale/test_model.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.mechanics.doomscale.model'` |

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/mechanics/doomscale/model.py`:

````python
# ABOUTME: The Doomscale eggs' sections of the night and boss pages, from the eggs judged.
# ABOUTME: Python counts, places and formats every figure; the templates write every sentence.

from collections import Counter
from collections.abc import Mapping, Sequence
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.lab.comparable import MIN_KILLS
from wowperf.lab.figures import Spread, clock, count_text, seconds_text, spread
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull, DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import Bystander, Egg, Fate

MARGIN_MS = 2_000
"""What the tracks show before the first moment drawn and after the last."""

TICK_STEPS_MS = (1_000, 2_000, 5_000, 10_000, 30_000, 60_000)
MOST_TICKS = 6

FATES = (
    Fate.DELIVERED, Fate.CARRIER_DIED, Fate.UNKNOWN, Fate.HATCHED, Fate.GROUND,
)
"""The states in the order the legend lists them."""


class Bar(Frozen):
    """A stretch of a track, as percentages of its width."""

    left: float
    width: float


class Tick(Frozen):
    left: float
    clock: str


class Carriers(Frozen):
    """The roles that most often carry the eggs of a kill, each with how many of them do, and
    in how many kills."""

    roles: tuple[tuple[str, int], ...]
    kills: int


class KillRow(Frozen):
    """The kills' `rank`-th egg taken: when it was, and when it was delivered."""

    rank: int
    bar: Bar
    taken: Spread
    delivered: Spread
    tip_id: str


class KillGroup(Frozen):
    kills: int
    hatch_left: float
    carriers: Carriers | None
    rows: tuple[KillRow, ...]


class Beside(Frozen):
    """A player of ours beside an egg as it hatched."""

    player: str
    yards: str
    stood: str


class EggRow(Frozen):
    """One egg of a pull drawn. `corner` is None where the log does not tell it. `mark_left`
    is where it hatched on the ground. `ended` is when it was delivered or hatched, and
    `is_after_loss` says that this came after the pull's loss. `beside` is None where who
    stood there was not read, and `longest` is how long the first to come had been there."""

    corner: str | None
    fate: Fate
    bar: Bar | None = None
    mark_left: float | None = None
    carrier: str | None = None
    taken: str | None = None
    last: str | None = None
    ended: str | None = None
    is_after_loss: bool = False
    beside: tuple[Beside, ...] | None = None
    longest: str | None = None
    tip_id: str


class PullGroup(Frozen):
    attempt: int
    outcome: str
    clock: str
    hatch_left: float
    loss_left: float | None
    rows: tuple[EggRow, ...]


class NightDoomscale(Frozen):
    """The night page's section. `others` counts the pulls that saw the eggs and were lost
    before one was taken or hatched. The last fields are the rules' own figures, for the
    sentences to state."""

    kills: KillGroup | None
    pulls: tuple[PullGroup, ...]
    others: int
    least_kills: int
    hatch: str | None
    ticks: tuple[Tick, ...]
    fates: tuple[Fate, ...]
    hatch_after: str
    hatch_within: str
    strikes_apart: str
    delivered_within: str
    dead_carrier: str
    corner_before: str
    corner_after: str
    corner_yards: str
    near_yards: str
    position: str


class BossColumn(Frozen):
    """One night of ours, or the kills: how many pulls saw the eggs hatch, out of those that
    saw them, and of these eggs how many were taken and delivered."""

    saw: int
    hatched: int
    eggs: int
    taken: int
    delivered: int


class BossDoomscale(Frozen):
    nights: tuple[BossColumn, ...]
    kills: BossColumn | None
    least_kills: int = MIN_KILLS


class _Scale:
    """Where a moment falls on the tracks: from just before the first moment drawn to just
    after the last."""

    def __init__(self, moments: Sequence[float]) -> None:
        self.start = min(moments) - MARGIN_MS
        self.end = max(moments) + MARGIN_MS

    def left(self, at_ms: float) -> float:
        return round(100 * (at_ms - self.start) / (self.end - self.start), 2)

    def bar(self, from_ms: float, to_ms: float) -> Bar:
        left = self.left(from_ms)
        return Bar(left=left, width=round(self.left(to_ms) - left, 2))

    def shows(self, at_ms: float) -> bool:
        return self.start <= at_ms <= self.end

    def ticks(self) -> tuple[Tick, ...]:
        for step in TICK_STEPS_MS:
            first = -int(-self.start // step)
            moments = range(first * step, int(self.end) + 1, step)
            if len(moments) <= MOST_TICKS:
                break
        return tuple(Tick(left=self.left(at_ms), clock=clock(at_ms)) for at_ms in moments)


def is_drawn(pull: DoomscalePull) -> bool:
    """Whether one of the pull's eggs was taken or hatched no later than its loss."""
    return any(
        pull.is_by_the_loss(egg.ended_ms if egg.taken_ms is None else egg.taken_ms)
        for egg in pull.eggs
    )


def _carried(pull: DoomscalePull) -> list[Egg]:
    return [egg for egg in pull.eggs if egg.player is not None]


def _by_rank(kills: Sequence[DoomscalePull]) -> list[tuple[list[int], list[int]]]:
    """When the kills' first, second, third and later eggs were taken, and were delivered."""
    ranks: list[tuple[list[int], list[int]]] = []
    for kill in kills:
        for rank, egg in enumerate(_carried(kill)):
            if rank == len(ranks):
                ranks.append(([], []))
            if egg.taken_ms is not None:
                ranks[rank][0].append(egg.taken_ms)
            if egg.fate is Fate.DELIVERED and egg.ended_ms is not None:
                ranks[rank][1].append(egg.ended_ms)
    return [(taken, delivered) for taken, delivered in ranks if delivered]


def _carriers(kills: Sequence[DoomscalePull]) -> Carriers | None:
    """The roles that carry in the most kills; of two as common, the first by name."""
    counted = Counter(
        tuple(sorted(Counter(
            pull.roles.get(egg.player) or "" for egg in _carried(pull) if egg.player is not None
        ).items(), reverse=True))
        for pull in kills
    )
    if not counted:
        return None
    roles, times = min(counted.items(), key=lambda each: (-each[1], each[0]))
    return Carriers(roles=roles, kills=times) if roles else None


def _kill_group(kills: Sequence[DoomscalePull], scale: _Scale) -> KillGroup:
    rows = []
    for rank, (taken, delivered) in enumerate(_by_rank(kills), start=1):
        when, until = spread(taken, clock), spread(delivered, clock)
        assert when is not None and until is not None
        rows.append(
            KillRow(
                rank=rank, bar=scale.bar(median(taken), median(delivered)), taken=when,
                delivered=until, tip_id=f"tip-dm-k{rank}",
            )
        )
    return KillGroup(
        kills=len(kills), hatch_left=scale.left(median(kill.hatch_ms for kill in kills)),
        carriers=_carriers(kills), rows=tuple(rows),
    )


def _beside(pull: DoomscalePull, found: Sequence[Bystander]) -> tuple[Beside, ...]:
    return tuple(
        Beside(
            player=pull.names.get(each.player, "?"), yards=count_text(round(each.yards)),
            stood=count_text(round(each.stood_ms / 1000)),
        )
        for each in found
    )


def _egg_row(pull: DoomscalePull, egg: Egg, scale: _Scale, tip_id: str) -> EggRow:
    is_carried = egg.player is not None
    until = egg.last_ms if egg.ended_ms is None else egg.ended_ms
    return EggRow(
        corner=egg.corner, fate=egg.fate, tip_id=tip_id,
        bar=(
            scale.bar(egg.taken_ms, until)
            if egg.taken_ms is not None and until is not None else None
        ),
        mark_left=(
            scale.left(egg.ended_ms) if not is_carried and egg.ended_ms is not None else None
        ),
        carrier=None if egg.player is None else pull.names.get(egg.player, "?"),
        taken=None if egg.taken_ms is None else clock(egg.taken_ms),
        last=None if egg.last_ms is None else clock(egg.last_ms),
        ended=None if egg.ended_ms is None else clock(egg.ended_ms),
        is_after_loss=egg.ended_ms is not None and not pull.is_by_the_loss(egg.ended_ms),
        beside=None if egg.beside is None else _beside(pull, egg.beside),
        longest=(
            count_text(round(max(each.stood_ms for each in egg.beside) / 1000))
            if egg.beside else None
        ),
    )


def _pull_group(
    rows: DoomscaleRows, pull: DoomscalePull, attempt: int, scale: _Scale
) -> PullGroup:
    """The pull's eggs in the corners' order, those of an unknown corner last."""
    order = {corner.name: place for place, corner in enumerate(rows.rule.corners)}
    eggs = sorted(
        pull.eggs,
        key=lambda egg: len(order) if egg.corner is None else order[egg.corner],
    )
    return PullGroup(
        attempt=attempt, outcome=pull.outcome, clock=clock(pull.reach_ms),
        hatch_left=scale.left(pull.hatch_ms),
        loss_left=scale.left(pull.reach_ms) if scale.shows(pull.reach_ms) else None,
        rows=tuple(
            _egg_row(pull, egg, scale, f"tip-dm-{pull.fight_id}-{place}")
            for place, egg in enumerate(eggs, start=1)
        ),
    )


def _moments(kills: Sequence[DoomscalePull], drawn: Sequence[DoomscalePull]) -> list[float]:
    """Every moment the tracks draw but the losses, which may lie far after the eggs."""
    return [
        *(pull.hatch_ms for pull in (*kills, *drawn)),
        *(median(moments) for rank in _by_rank(kills) for moments in rank),
        *(
            at_ms for pull in drawn for egg in pull.eggs
            for at_ms in (egg.taken_ms, egg.last_ms, egg.ended_ms) if at_ms is not None
        ),
    ]


def build_night_doomscale(rows: DoomscaleRows, attempts: Mapping[int, int]) -> NightDoomscale:
    """The night page's section: the kills near us, then each pull whose eggs were taken or
    hatched no later than its loss, in the night's order."""
    ours = sorted(rows.ours, key=lambda pull: attempts[pull.fight_id])
    drawn = [pull for pull in ours if is_drawn(pull)]
    kills = rows.kills
    moments = _moments(kills, drawn)
    scale = _Scale(moments) if moments else None
    shown = {egg.fate for pull in drawn for egg in pull.eggs}
    rule = rows.rule
    return NightDoomscale(
        kills=_kill_group(kills, scale) if kills and scale is not None else None,
        pulls=() if scale is None else tuple(
            _pull_group(rows, pull, attempts[pull.fight_id], scale) for pull in drawn
        ),
        others=len(ours) - len(drawn),
        least_kills=MIN_KILLS,
        hatch=clock(median(pull.hatch_ms for pull in rows.pulls)) if rows.pulls else None,
        ticks=() if scale is None else scale.ticks(),
        fates=tuple(fate for fate in FATES if fate in shown),
        hatch_after=seconds_text(rule.hatch_after_ms),
        hatch_within=seconds_text(rule.hatch_within_ms),
        strikes_apart=seconds_text(rule.strikes_apart_ms),
        delivered_within=seconds_text(rule.delivered_within_ms),
        dead_carrier=seconds_text(rule.dead_carrier_ms),
        corner_before=seconds_text(rule.corner_before_ms),
        corner_after=seconds_text(rule.corner_after_ms),
        corner_yards=count_text(rule.corner_yards),
        near_yards=count_text(rule.near_yards),
        position=seconds_text(rule.position_ms),
    )


def _column(rows: DoomscaleRows, pulls: Sequence[DoomscalePull]) -> BossColumn:
    counted = [pull for pull in pulls if rows.saw_the_hatch(pull)]
    return BossColumn(
        saw=len(pulls), hatched=len(counted), eggs=sum(len(pull.eggs) for pull in counted),
        taken=sum(pull.taken for pull in counted),
        delivered=sum(pull.delivered for pull in counted),
    )


def build_boss_doomscale(rows: DoomscaleRows, nights: Sequence[str]) -> BossDoomscale:
    """The boss page's section: one column per night of `nights`, report codes in the page's
    order, and one for the kills near the latest."""
    return BossDoomscale(
        nights=tuple(
            _column(rows, [pull for pull in rows.ours if pull.report_code == code])
            for code in nights
        ),
        kills=_column(rows, rows.kills) if rows.kills else None,
    )
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,553 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/mechanics/doomscale/model.py \
  tests/lab/mechanics/doomscale/nights.py \
  tests/lab/mechanics/doomscale/test_model.py
```

Commit message:

```
Set our Doomscale eggs beside the kills'

Eleven of the eggs our raid took before a loss were still in hand at it,
so the tracks go on past the loss, which every other table stops at, and
each moment that comes after it is told as such.
```

### Task 5: Draw the Doomscale eggs on both pages

The mechanic, its table in Ula'tek's file and its section of each page. « Les œufs » becomes « Les œufs de la P1 ». The
tests that took the eggs for the only mechanic of the boss now ask for them by name, and the live test gains its part:
**it is written here, not run**.

**Files:**
- Create: `src/wowperf/lab/mechanics/doomscale/mechanic.py`, `src/wowperf/lab/mechanics/doomscale/pages/boss_level.html.j2`, `src/wowperf/lab/mechanics/doomscale/pages/boss_method.html.j2`, `src/wowperf/lab/mechanics/doomscale/pages/boss_section.html.j2`, `src/wowperf/lab/mechanics/doomscale/pages/kit.html.j2`, `src/wowperf/lab/mechanics/doomscale/pages/night_method.html.j2`, `src/wowperf/lab/mechanics/doomscale/pages/night_section.html.j2`, `src/wowperf/lab/mechanics/doomscale/pages/night_tips.html.j2`, `src/wowperf/lab/mechanics/doomscale/pages/style.css`
- Modify: `data/lab/bosses/ulatek.toml`, `src/wowperf/lab/mechanics/__init__.py`, `src/wowperf/lab/mechanics/eggs/mechanic.py`
- Test (create): `tests/lab/mechanics/doomscale/test_boss_section.py`, `tests/lab/mechanics/doomscale/test_night_section.py`, `tests/lab/mechanics/doomscale/test_pages.py`
- Test (modify): `tests/e2e/test_lab_e2e.py`, `tests/lab/mechanics/eggs/shipped.py`, `tests/lab/mechanics/eggs/test_read.py`, `tests/lab/mechanics/test_plugged.py`, `tests/lab/test_boss_rules.py`, `tests/lab/test_sections.py`

**Interfaces:**
- Consumes:
  - Tasks 1 to 4
  - `kit.html.j2`, as it is
- Produces:
  - `DOOMSCALE`, second in `MECHANICS`
  - the section `doomscale` on the night page and the boss page, and both measures wherever a measure is read
  - for the tests, `eggs_of(found) -> MechanicFacts` in `eggs/shipped.py`

- [ ] **Step 1: Write the tests**

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -21,9 +21,12 @@ from wowperf.lab.boss_life_rows import read_totals
 from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.contact_rows import read_contacts
 from wowperf.lab.falls import positions_of
+from wowperf.lab.mechanics.doomscale.judge import Fate
+from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
 from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
+from wowperf.lab.mechanics.eggs.mechanic import EGGS
 from wowperf.lab.mechanics.eggs.rules import EggRule
-from wowperf.lab.night import write_night_page
+from wowperf.lab.night import BossPulls, read_night, write_night_page
 from wowperf.lab.night_measures import read_night_measures
 from wowperf.lab.notes import NoteStatus, note_path
 from wowperf.lab.peak_rows import read_peaks
@@ -290,7 +293,7 @@ def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Pa
     assert page.note_status is None
     measures = measures_in(page.measures)
     assert {"pull.best", "pull.loss", "death.first", "death.own_ready"} <= measures.keys()
-    assert [key for key in measures if key.startswith("eggs.")] == []
+    assert [key for key in measures if key.startswith(("eggs.", "doomscale."))] == []
     assert None not in measures["pull.loss"]["nights"] + measures["death.first"]["nights"]
     assert {measure["verdict"] for measure in measures.values()} == {None}
     first = "Les mesures de la soirée" in html
@@ -389,6 +392,10 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
         peaks = read_peaks(
             con, measures, load_defensives(), [peak_key(each) for each in measures.abilities]
         )
+        read = read_night(
+            con, MYTHIC_REPORT, BossPulls(3492, "Ula'tek", 1), load_boss_rules()
+        ).mechanics
+        [doomscale] = [each.facts for each in read if each.mechanic == DOOMSCALE.name]
         [(placed,)] = con.execute(
             "SELECT count(*) FROM damage_taken t JOIN players p "
             "ON p.report_code = t.report_code AND p.fight_id = t.fight_id "
@@ -415,8 +422,11 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
     assert summary.loaded == (MYTHIC_PULL,)
     assert fight == [(3492, 5)]
     # Only the abilities the eggs' table names come back: the filter works on the server.
-    [reading] = load_boss_rules().readings_for(3492, 5)
-    egg_rule = reading.rule
+    [egg_rule] = [
+        reading.rule
+        for reading in load_boss_rules().readings_for(3492, 5)
+        if reading.mechanic is EGGS
+    ]
     assert isinstance(egg_rule, EggRule)
     assert debuff_abilities <= {egg_rule.shell, egg_rule.hatch, *egg_rule.causes}
     assert {egg_rule.shell, egg_rule.hatch} <= debuff_abilities
@@ -441,6 +451,19 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
     assert 210_000 < peak.at_ms < 225_000
     assert len(states) >= 10 and {Readiness.ACTIVE, Readiness.READY, Readiness.USED} <= set(states)
     assert vein.night.shields is not None and vein.night.hurt is not None
+    # Four Doomscale eggs, one per corner: three were taken before those left on the ground
+    # hatched, and the fourth hatched with one player beside it. The pull was lost a second later,
+    # before any was delivered.
+    [saw] = doomscale.pulls
+    assert Counter(egg.fate for egg in saw.eggs) == {
+        Fate.DELIVERED: 2, Fate.CARRIER_DIED: 1, Fate.HATCHED: 1
+    }
+    assert {egg.corner for egg in saw.eggs} == {corner.name for corner in doomscale.rule.corners}
+    assert [len(egg.beside or ()) for egg in saw.eggs if egg.fate is Fate.HATCHED] == [1]
+    assert all(egg.player in saw.names for egg in saw.eggs if egg.player is not None)
+    assert (saw.taken, saw.delivered, doomscale.saw_the_hatch(saw)) == (3, 0, True)
+    section, ended_late = 'id="doomscale"' in html, html.count("après la perte</small>")
+    assert section and ended_late == 3
     # Each ability that killed has hit before, in its phase, and hits on players carry the place
     # the maps are drawn from. No kill of another guild is loaded here, so nothing is marked.
     unhit = [
````

Create `tests/lab/mechanics/doomscale/test_boss_section.py`:

````python
# ABOUTME: The Doomscale eggs' section of the boss page, as drawn: one column per night of ours.
# ABOUTME: Beside the kills or without them, and what the kills' own section says of it.

import re
from html import unescape

from tests.lab.mechanics.doomscale.nights import (
    CORNERS_UNKNOWN,
    LOST_EARLIER,
    LOST_WITH_AN_EGG,
    every_pull_read,
)
from tests.lab.mechanics.doomscale.pulls import KILLS, rows_of
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_boss_page import level_rows
from tests.lab.test_night_page import ENGLISH, visible_text
from wowperf.lab.boss_model import BossPage, build_boss_page
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull
from wowperf.lab.pages.render import render_boss_page

ONE, OTHER = "a16", "b17"
"""The two nights of the boss page's own fixture."""


def filed(pull: DoomscalePull, code: str) -> DoomscalePull:
    return pull.model_copy(update={"report_code": code})


OURS = (
    filed(LOST_EARLIER, ONE), filed(LOST_WITH_AN_EGG, OTHER), filed(CORNERS_UNKNOWN, OTHER)
)


def built(*pulls: DoomscalePull) -> BossPage:
    return build_boss_page(
        level_rows().model_copy(update={"mechanics": every_pull_read(rows_of(*pulls))})
    )


def page(*pulls: DoomscalePull) -> str:
    return render_boss_page(built(*pulls))


def said(html: str) -> str:
    return " ".join(unescape(visible_text(html)).split())


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="doomscale">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def lines(html: str) -> dict[str, list[str]]:
    """Each row of the section's table, by its label: the text of its cells."""
    return {
        said(label): [said(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", cells, re.S)]
        for label, cells in re.findall(
            r'<tr><th scope="row">(.*?)</th>(.*?)</tr>', section(html), re.S
        )
    }


def test_the_section_keeps_the_page_s_rules_and_speaks_french() -> None:
    html = page(*OURS, *KILLS)

    assert_self_contained(html)
    assert ENGLISH.findall(visible_text(section(html))) == []
    assert "<h2>Les œufs Doomscale</h2>" in section(html)
    assert set(re.findall(r'data-tip="(tip-dm-[^"]+)"', html)) == set()


def test_each_night_says_how_many_of_its_eggs_were_taken_and_delivered() -> None:
    """The first night's pull was lost before the hatch, so none of its eggs is counted."""
    assert lines(page(*OURS, *KILLS)) == {
        "Pulls encore en jeu à l'éclosion, sur ceux qui ont vu les œufs dérivé": [
            "0 sur 1", "2 sur 2", "3 sur 3"
        ],
        "Œufs ramassés dérivé": ["—", "3 sur 8", "12 sur 12"],
        "Œufs livrés avant la perte dérivé": ["—", "1 sur 8", "12 sur 12"],
    }


def test_each_column_is_headed_and_labelled_by_its_own_night() -> None:
    whole = built(*OURS, *KILLS)
    drawn = section(render_boss_page(whole))
    expected = [*(night.label for night in whole.nights), "Kills proches"]

    headers = re.findall(r'<th class="num">.*?<i class="sw"></i>(.*?)</span></th>', drawn)
    rows = re.findall(r'<tr><th scope="row">.*?</tr>', drawn, re.S)

    assert headers == expected
    assert len(rows) == 3
    for row in rows:
        assert re.findall(r'<td class="num" data-l="([^"]*)"', row) == expected


def test_a_night_with_no_pull_that_saw_the_eggs_counts_none() -> None:
    cells = lines(page(OURS[1], *KILLS))

    assert [values[0] for values in cells.values()] == ["—", "—", "—"]


def test_without_a_kill_beside_there_is_no_column_for_them_and_the_section_says_why() -> None:
    html = page(*OURS)

    assert all(len(cells) == 2 for cells in lines(html).values())
    assert "Aucun kill de référence à côté : il en faut au moins 3" in said(section(html))
    assert "Aucun kill de référence" not in said(section(page(*OURS, *KILLS)))


def test_the_kills_section_sends_to_this_one_and_the_method_says_what_is_counted() -> None:
    html = page(*OURS, *KILLS)
    level = html.split('id="niveau"')[1].split("</section>")[0]

    assert '<a href="#doomscale">' in level
    assert "sont comparés aux kills dans leur propre section" in said(level)
    assert "Ramassé : l'œuf n'a pas éclos au sol." in said(html.split('id="methode"')[1])
````

Create `tests/lab/mechanics/doomscale/test_night_section.py`:

````python
# ABOUTME: The Doomscale eggs' section of the night page, as drawn: its lines, its words, its tips.
# ABOUTME: What it says with and without kills beside, and on a night with nothing to draw.

import re

import pytest

from tests.contrast import READS_AT, contrast, drawn
from tests.lab.mechanics.doomscale.nights import (
    CORNERS_UNKNOWN,
    LOST_EARLIER,
    LOST_WITH_AN_EGG,
    TOO_EARLY,
    every_pull_read,
)
from tests.lab.mechanics.doomscale.pulls import KILLS, kill, rows_of
from tests.lab.openings import night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_night_page import ENGLISH, rich_rows, tip_text, visible_text
from wowperf.adapters.render.html import BASE_DIR
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull, DoomscaleRows
from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE

STYLE = DOOMSCALE.pages / "style.css"


def renumbered(pull: DoomscalePull) -> DoomscalePull:
    """The pull under a fight the page's own night holds: it has three."""
    return pull.model_copy(update={"fight_id": {4: 1}.get(pull.fight_id, pull.fight_id)})


def page(*pulls: DoomscalePull) -> str:
    rows: DoomscaleRows = rows_of(*map(renumbered, pulls))
    return night_html(rich_rows().model_copy(update={"mechanics": every_pull_read(rows)}))


def whole() -> str:
    return page(LOST_EARLIER, CORNERS_UNKNOWN, LOST_WITH_AN_EGG, *KILLS)


def said(html: str) -> str:
    return " ".join(visible_text(html).split())


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="doomscale">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def lines(html: str) -> list[list[str]]:
    """Each row of the section's table, by the text of its cells, the track left out."""
    return [
        [said(cell) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", section(html), re.S)[1:]
    ]


def tip(html: str, tip_id: str) -> str:
    return said(tip_text(html, tip_id))


def test_the_section_keeps_the_page_s_rules_and_speaks_french() -> None:
    html = whole()

    assert_self_contained(html)
    assert ENGLISH.findall(visible_text(section(html))) == []
    assert "<h2>Les œufs Doomscale</h2>" in section(html)
    assert "Cette section est incomplète" not in html


def test_the_opening_sentence_says_when_they_hatch_and_who_carries_them() -> None:
    words = said(section(whole()))

    assert "éclosent ensemble vers 4:25 s'ils sont encore au sol" in words
    assert (
        "Dans les kills proches, le plus souvent, 2 soigneurs et 2 DPS les portent "
        "(3 kills sur 3)."
    ) in words
    assert "va au-delà de la perte du pull, et le dit" in words


def test_the_kills_come_first_one_line_per_egg_taken() -> None:
    html = whole()

    assert lines(html)[:5] == [
        ["Les 3 kills proches, en médiane"],
        ["1er œuf pris", "", "4:18", "", "livré à 4:28", ""],
        ["2e œuf pris", "", "4:20", "", "livré à 4:30", ""],
        ["3e œuf pris", "", "4:21", "", "livré à 4:31", ""],
        ["4e œuf pris", "", "4:23", "", "livré à 4:33", ""],
    ]
    assert tip(html, "tip-dm-k1") == (
        "1er œuf pris, kills proches Pris : médiane 4:18, de 4:17 à 4:19 "
        "Livré : médiane 4:28, de 4:27 à 4:29"
    )
    assert 'aria-label="Pris à 4:18, livré à 4:28"' in section(html)


def test_each_pull_says_what_became_of_its_eggs_and_who_was_beside() -> None:
    found = lines(whole())
    start = found.index(["Pull 3, perdu à 4:31"])

    assert found[start + 1:start + 5] == [
        ["haut gauche", "", "4:20", "Emberkin", "livré à 4:32 après la perte", ""],
        ["haut droite", "", "—", "—", "éclos au sol à 4:25", "personne"],
        ["bas gauche", "", "—", "—", "éclos au sol à 4:25",
         "2 joueurs , le premier depuis 11 s"],
        ["bas droite", "", "4:18", "Кириллица", "éclos à 4:31 , porteur mort", ""],
    ]


def test_an_egg_never_taken_or_never_ended_is_said_to_be() -> None:
    found = lines(whole())
    start = found.index(["Pull 1, perdu à 4:17"])

    assert found[start + 1:start + 5] == [
        ["haut gauche", "", "—", "—", "encore au sol à la fin du pull", ""],
        ["haut droite", "", "4:16", "Stonewake", "le journal ne le dit pas", ""],
        ["bas gauche", "", "—", "—", "encore au sol à la fin du pull", ""],
        ["bas droite", "", "—", "—", "encore au sol à la fin du pull", ""],
    ]


def test_an_egg_whose_corner_is_unknown_says_so_and_nothing_of_who_was_beside() -> None:
    found = lines(whole())
    start = found.index(["Pull 2, perdu à 4:35"])

    assert found[start + 1:start + 5] == [
        ["coin inconnu", "", "4:21", "Emberkin", "livré à 4:30", ""],
        *[["coin inconnu", "", "—", "—", "éclos au sol à 4:25", ""]] * 3,
    ]


def test_a_bar_s_tooltip_names_its_carrier_and_its_moments() -> None:
    html = whole()

    assert tip(html, "tip-dm-3-1") == (
        "Emberkin Premier coup de la coquille à 4:20, dernier à 4:31 "
        "Porté et livré, à 4:32, après la perte"
    )
    assert tip(html, "tip-dm-3-4").endswith("Porté, porteur mort, à 4:31")
    assert tip(html, "tip-dm-1-2").endswith("dernier à 4:22 Fin non lue")
    assert 'aria-label="Pris vers 4:20, porté et livré"' in section(html)
    # An egg nobody took has a mark, and no moment of a carry to tell.
    assert 'id="tip-dm-3-2"' not in html
    assert section(html).count('class="dm-mark"') == 5


def test_those_beside_are_named_in_a_tooltip_with_how_far_and_how_long() -> None:
    html = whole()

    assert tip(html, "tip-dm-3-3-b") == (
        "À côté quand il éclot Bríala : 3 yards, là depuis 6 s "
        "Stonewake : 1 yard, là depuis 11 s"
    )
    assert html.count('data-tip="tip-dm-3-3-b"') == 1


def test_every_tooltip_named_is_on_the_page_and_every_one_written_is_named() -> None:
    html = whole()
    named = set(re.findall(r'data-tip="(tip-dm-[^"]+)"', html))
    written = set(re.findall(r'id="(tip-dm-[^"]+)"', html))

    assert named == written
    assert {"tip-dm-taken", "tip-dm-fate", "tip-dm-beside"} <= named


def test_the_legend_shows_the_marks_the_table_draws() -> None:
    legend = re.search(r'<p class="legend">(.*?)</p>', section(whole()), re.S)
    bare = re.search(r'<p class="legend">(.*?)</p>', section(page(CORNERS_UNKNOWN)), re.S)

    assert legend is not None and bare is not None
    assert [said(each) for each in re.findall(r"<span>(.*?)</span>", legend.group(1))] == [
        "kills proches", "porté et livré", "porté, porteur mort", "fin non lue",
        "éclos au sol", "éclosion des œufs au sol", "perte du pull",
    ]
    assert [said(each) for each in re.findall(r"<span>(.*?)</span>", bare.group(1))] == [
        "porté et livré", "éclos au sol", "éclosion des œufs au sol", "perte du pull",
    ]


@pytest.mark.parametrize(
    ("pulls", "says"),
    [
        ((TOO_EARLY,), "1 pull de la soirée a vu les œufs, mais était perdu ou arrêté avant"),
        ((LOST_WITH_AN_EGG, TOO_EARLY),
         "1 autre pull de la soirée a vu les œufs, mais était perdu ou arrêté avant"),
        ((TOO_EARLY, TOO_EARLY.model_copy(update={"fight_id": 2})),
         "2 pulls de la soirée ont vu les œufs, mais étaient perdus ou arrêtés avant"),
        ((LOST_WITH_AN_EGG, TOO_EARLY, TOO_EARLY.model_copy(update={"fight_id": 2})),
         "2 autres pulls de la soirée ont vu les œufs, mais étaient perdus ou arrêtés avant"),
        ((), "Aucun pull de la soirée n'a vu ces œufs."),
    ],
    ids=["one", "one more", "some", "some more", "none"],
)
def test_the_pulls_with_no_line_are_counted_in_words(
    pulls: tuple[DoomscalePull, ...], says: str
) -> None:
    assert says in said(section(page(*pulls)))


def test_a_night_with_nothing_to_draw_has_no_table_and_no_tooltip() -> None:
    for html in (page(), page(TOO_EARLY)):
        assert "<table" not in section(html)
        assert "tip-dm-" not in html


def test_without_a_kill_beside_the_section_says_why() -> None:
    html = page(LOST_WITH_AN_EGG)

    assert "Aucun kill de référence à côté : il en faut au moins 3" in said(section(html))
    assert "kills proches" not in said(section(html))
    assert "Aucun kill de référence" not in said(section(whole()))
    # A night with no egg to show still shows how the kills carry theirs.
    assert len(lines(page(*KILLS))) == 5


@pytest.mark.parametrize(
    ("role", "words"),
    [("tank", "4 tanks les portent"), (None, "4 joueurs de rôle inconnu les portent"),
     ("healer", "4 soigneurs les portent")],
)
def test_the_carriers_roles_are_named_as_the_raid_names_them(
    role: str | None, words: str
) -> None:
    starts = (258_000, 259_000, 260_000, 262_000)
    kills = [
        kill(code, *starts, roles={player: role for player in (11, 12, 13, 14)})
        for code in ("k1", "k2", "k3")
    ]

    assert words in said(section(page(*kills)))


def test_the_method_states_the_rules_with_the_file_s_own_figures() -> None:
    html = said(whole().split('id="methode"')[1])

    for sentence in (
        "deux coups à 2,5 s au plus : il a donc été pris jusqu'à 2,5 s avant",
        "de 5 s avant le premier coup à 0,5 s après, à 40 yards au plus",
        "paraît 3,2 s au plus après le dernier coup",
        "paraît à 0,5 s au plus de la mort du porteur",
        "éclosent 90,8 s après leur apparition, à 0,2 s près",
        "vieille de 3 s au plus, est à 15 yards au plus du coin",
    ):
        assert sentence in html


@pytest.mark.parametrize("ground", ["--bg", "--panel", "--zebra"])
@pytest.mark.parametrize("theme_index", [0, 1], ids=["light", "dark"])
def test_the_words_that_tell_a_loss_can_be_read(theme_index: int, ground: str) -> None:
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    colour = re.search(r"\.dm-bad{color:([^;}]+)", STYLE.read_text(encoding="utf-8"))
    assert colour is not None

    ink = drawn(colour.group(1), base, theme_index)

    assert contrast(ink, drawn(f"var({ground})", base, theme_index)) >= READS_AT
````

Create `tests/lab/mechanics/doomscale/test_pages.py`:

````python
# ABOUTME: The Doomscale eggs from a lab database to both pages and the measures file, as shipped.
# ABOUTME: Ula'tek's own boss file reads them; no player of a kill reaches a page.

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.mechanics.doomscale.pulls import (
    CODE,
    EMBERKIN,
    NAMES,
    adds,
    carries,
    delivers,
    put_kills,
    put_pull,
)
from tests.lab.mechanics.doomscale.table import HATCH, RAVENOUS
from tests.lab.mechanics.doomscale.test_night_section import lines, said, section
from tests.lab.page_rules import assert_self_contained
from tests.lab.rows import ENCOUNTER
from wowperf.lab.boss import write_boss_page
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule
from wowperf.lab.night import write_night_page
from wowperf.lab.store import connect

BEFORE = "n0"
"""Our night of the day before."""
STRANGER = "Fremdling"
"""Who plays in the kills: a name no page may hold."""


def shipped_rule() -> DoomscaleRule:
    [rule] = [
        reading.rule for reading in load_boss_rules().readings_for(ENCOUNTER, 5)
        if reading.mechanic is DOOMSCALE
    ]
    assert isinstance(rule, DoomscaleRule)
    return rule


def test_the_shipped_table_holds_what_was_measured_on_our_nights() -> None:
    """Design section 4.1: the ids, the room's corners in yards, the lower ones nearer."""
    rule = shipped_rule()

    assert rule.difficulties == (5,)
    assert (rule.egg, rule.weakened, rule.ravenous, rule.shell) == (
        268164, 269200, 263900, 1300314
    )
    assert [(corner.name, corner.x, corner.y) for corner in rule.corners] == [
        ("haut gauche", -66, 1631), ("haut droite", 67, 1630),
        ("bas gauche", -65, 1474), ("bas droite", 67, 1477),
    ]


@pytest.fixture
def database(tmp_path: Path) -> Iterator[Path]:
    """Two nights of ours: one pull that takes one egg of four, then one that takes three and
    delivers two before its loss; and three kills of other guilds, every egg delivered."""
    path = tmp_path / "lab.duckdb"
    con = connect(path)
    try:
        put_pull(con, 1, code=BEFORE)
        delivers(con, 1, EMBERKIN, 0, 258_000, code=BEFORE)
        adds(con, 1, RAVENOUS, HATCH, HATCH, HATCH, code=BEFORE)
        put_pull(con, 1, day=2)
        for corner, actor_id in list(enumerate(NAMES))[:2]:
            delivers(con, 1, actor_id, corner, 258_000 + 1_000 * corner)
        carries(con, 1, 13, 2, 262_000, strikes=10)
        adds(con, 1, RAVENOUS, HATCH)
        put_kills(con, "k1", "k2", "k3", day=2)
        con.execute("UPDATE players SET name = ? WHERE report_code LIKE 'k%'", [STRANGER])
    finally:
        con.close()
    yield path


def test_the_night_page_draws_the_eggs_beside_the_kills_and_measures_them(
    database: Path, tmp_path: Path
) -> None:
    written = write_night_page(database, CODE, None, tmp_path / "out")
    html = written.path.read_text(encoding="utf-8")
    held = json.loads(written.measures.read_text(encoding="utf-8"))["measures"]
    by_key = {measure["key"]: measure for measure in held}

    assert_self_contained(html)
    assert STRANGER not in html
    assert lines(html)[0] == ["Les 3 kills proches, en médiane"]
    assert lines(html)[5] == ["Pull 1, perdu à 4:35"]
    assert "2 soigneurs et 2 DPS les portent (3 kills sur 3)" in said(section(html))
    assert (by_key["doomscale.taken"]["nights"], by_key["doomscale.taken"]["kills"]) == (
        ["25,0 %", "75,0 %"], "100,0 %"
    )
    assert by_key["doomscale.delivered"]["nights"] == ["25,0 %", "50,0 %"]
    assert "Œufs Doomscale ramassés" in html.split('id="doomscale"')[0]


def test_the_boss_page_sets_our_nights_beside_the_kills(database: Path, tmp_path: Path) -> None:
    written = write_boss_page(database, ENCOUNTER, None, tmp_path / "out")
    html = written.path.read_text(encoding="utf-8")
    drawn = said(section(html))

    assert_self_contained(html)
    assert STRANGER not in html
    assert "1 sur 1 1 sur 1 3 sur 3" in drawn
    assert "1 sur 4 3 sur 4 12 sur 12" in drawn
    assert "1 sur 4 2 sur 4 12 sur 12" in drawn


def test_a_heroic_night_has_no_section_for_them(database: Path, tmp_path: Path) -> None:
    con = connect(database)
    try:
        con.execute("UPDATE fights SET difficulty = 4")
    finally:
        con.close()

    written = write_night_page(database, CODE, None, tmp_path / "out")

    assert 'id="doomscale"' not in written.path.read_text(encoding="utf-8")
    assert "doomscale." not in written.measures.read_text(encoding="utf-8")
````

Modify `tests/lab/mechanics/eggs/shipped.py`:

````diff
--- a/tests/lab/mechanics/eggs/shipped.py
+++ b/tests/lab/mechanics/eggs/shipped.py
@@ -18,6 +18,12 @@ def ulatek_eggs() -> EggRule:
     return rule
 
 
+def eggs_of(found: tuple[MechanicFacts, ...]) -> MechanicFacts:
+    """What a page read of the eggs, among every mechanic of its boss."""
+    [facts] = [each for each in found if each.mechanic == EGGS.name]
+    return facts
+
+
 def every_pull_read(rows: EggRows) -> tuple[MechanicFacts, ...]:
     """What a page reads of the eggs when this version of them read each of its pulls."""
     return (MechanicFacts(mechanic="eggs", read=2, other_version=0, never=0, facts=rows),)
````

Modify `tests/lab/mechanics/eggs/test_read.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_read.py
+++ b/tests/lab/mechanics/eggs/test_read.py
@@ -6,7 +6,7 @@ from pathlib import Path
 
 import pytest
 
-from tests.lab.mechanics.eggs.shipped import ulatek_eggs
+from tests.lab.mechanics.eggs.shipped import eggs_of, ulatek_eggs
 from tests.lab.rows import (
     CODE,
     ENCOUNTER,
@@ -154,7 +154,9 @@ def test_an_egg_hatched_after_stage_one_is_read_as_such_on_its_report_alone(
         {"report_code": CODE, "fight_id": 1, "carrier_id": 11, "applied_ms": 10_000},
     )
 
-    [read] = read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), load_boss_rules()).mechanics
+    read = eggs_of(
+        read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), load_boss_rules()).mechanics
+    )
 
     assert [
         (egg.report_code, egg.fight_id, egg.carrier)
@@ -219,7 +221,7 @@ def test_a_pull_opening_in_another_phase_counts_its_vipers_from_stage_one(
 def test_the_night_reads_its_eggs_under_the_boss_file_it_is_given(con: Connection) -> None:
     boss = BossPulls(ENCOUNTER, "Ula'tek", 2)
 
-    [read] = read_night(con, CODE, boss, load_boss_rules()).mechanics
+    read = eggs_of(read_night(con, CODE, boss, load_boss_rules()).mechanics)
 
     assert (read.mechanic, read.read, read.other_version, read.never) == ("eggs", 2, 0, 0)
     assert len(read.facts.eggs) == 3
@@ -231,7 +233,7 @@ def test_the_boss_reads_the_eggs_of_every_night_of_ours_at_its_difficulty(
 ) -> None:
     choice = BossChoice(ENCOUNTER, "Ula'tek", 5)
 
-    [read] = read_boss(con, choice, load_boss_rules()).mechanics
+    read = eggs_of(read_boss(con, choice, load_boss_rules()).mechanics)
 
     assert (read.read, read.other_version, read.never) == (3, 0, 0)
     assert [(egg.report_code, egg.fight_id, egg.carrier) for egg in read.facts.eggs] == [
````

Modify `tests/lab/mechanics/test_plugged.py`:

````diff
--- a/tests/lab/mechanics/test_plugged.py
+++ b/tests/lab/mechanics/test_plugged.py
@@ -200,7 +200,9 @@ def test_each_mechanic_adds_its_measures_to_the_night_s_under_its_own_name(
 
     keys = {facts.mechanic: [m.key for m in measures_of([facts])] for facts in found}
 
-    assert set(keys) == {"eggs", "marks"}
+    assert list(keys) == ["eggs", "doomscale", "marks"]
+    # The fixture's pull is lost before the Doomscale eggs appear, so they measure nothing.
+    assert keys.pop("doomscale") == []
     for name, own in keys.items():
         assert own and all(re.fullmatch(rf"{name}(\.[a-z0-9_]+)+", key) for key in own)
     assert list(measured(tmp_path)) == [*keys["eggs"], *keys["marks"]]
@@ -208,7 +210,7 @@ def test_each_mechanic_adds_its_measures_to_the_night_s_under_its_own_name(
     assert measured(tmp_path)["marks.taken"] == (f"{100 * len(DEBUFFS)},0",)
 
 
-def test_each_page_draws_both_mechanics_in_the_list_s_order_and_keeps_its_rules(
+def test_each_page_draws_every_mechanic_in_the_list_s_order_and_keeps_its_rules(
     monkeypatch: pytest.MonkeyPatch, tmp_path: Path
 ) -> None:
     read_marks(monkeypatch, tmp_path)
@@ -222,7 +224,8 @@ def test_each_page_draws_both_mechanics_in_the_list_s_order_and_keeps_its_rules(
         assert "Cette section est incomplète" not in html
     for html, after in ((by_night, 'id="methode"'), (by_boss, 'id="niveau"')):
         assert ENGLISH.findall(visible_text(html)) == []
-        assert html.index('id="oeufs"') < html.index('id="marques"') < html.index(after)
+        places = [html.index(f'id="{anchor}"') for anchor in ("oeufs", "doomscale", "marques")]
+        assert places == sorted(places) and places[-1] < html.index(after)
     assert f"pull 1 : {len(DEBUFFS)}" in part(by_night, "marques")
     assert f"soirée 1 : {len(DEBUFFS)}" in part(by_boss, "marques")
     assert "Comptées pull par pull" in by_night and "Une marque" in by_night
````

Modify `tests/lab/test_boss_rules.py`:

````diff
--- a/tests/lab/test_boss_rules.py
+++ b/tests/lab/test_boss_rules.py
@@ -10,6 +10,8 @@ from wowperf.lab.boss_data import BossDataError
 from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
 from wowperf.lab.glossary import NO_GLOSSARY
 from wowperf.lab.judge import load_catalogue
+from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
+from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule
 from wowperf.lab.mechanics.eggs.mechanic import EGGS
 from wowperf.lab.mechanics.eggs.rules import EggRule
 from wowperf.lab.wipe_calls import Suicide, WipeCallRule
@@ -17,14 +19,15 @@ from wowperf.lab.wipe_calls import Suicide, WipeCallRule
 WIPE_CALL = '[wipe_call]\nsuicide = "fall"\nlead_seconds = 15\nverified = "2026-12-20"\n'
 
 
-def test_the_shipped_files_read_falls_at_the_coiled_altar_and_eggs_at_ula_tek() -> None:
+def test_the_shipped_files_read_falls_at_the_coiled_altar_and_both_eggs_at_ula_tek() -> None:
     rules = load_boss_rules()
 
     assert rules.wipe_call_for(3429) == WipeCallRule(suicide=Suicide.FALL, lead_ms=15_000)
     assert rules.wipe_call_for(3492) is None
-    [eggs] = rules.readings_for(3492, 5)
-    assert eggs.mechanic is EGGS
+    [eggs, doomscale] = rules.readings_for(3492, 5)
+    assert (eggs.mechanic, doomscale.mechanic) == (EGGS, DOOMSCALE)
     assert isinstance(eggs.rule, EggRule)
+    assert isinstance(doomscale.rule, DoomscaleRule)
     assert rules.readings_for(3429, 5) == ()
 
 
````

Modify `tests/lab/test_sections.py`:

````diff
--- a/tests/lab/test_sections.py
+++ b/tests/lab/test_sections.py
@@ -6,7 +6,7 @@ from pathlib import Path
 
 import pytest
 
-from tests.lab.mechanics.eggs.shipped import every_pull_read
+from tests.lab.mechanics.eggs.shipped import eggs_of, every_pull_read
 from tests.lab.mechanics.eggs.test_model import NIGHT, RULE
 from tests.lab.openings import night_html
 from tests.lab.rows import CODE, ENCOUNTER, fight, mechanic_pull, player, put, stored_egg
@@ -42,8 +42,8 @@ def con(tmp_path: Path) -> Iterator[Connection]:
 
 
 def read(con: Connection) -> MechanicFacts:
-    [facts] = read_mechanics(con, load_boss_rules(), ENCOUNTER, 5, OURS, NIGHT_OF_OURS)
-    return facts
+    found = read_mechanics(con, load_boss_rules(), ENCOUNTER, 5, OURS, NIGHT_OF_OURS)
+    return eggs_of(found)
 
 
 def test_the_pulls_are_counted_by_who_read_them_and_only_this_version_s_are_drawn(
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/mechanics/doomscale/test_night_section.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.mechanics.doomscale.mechanic'` |
| `tests/lab/mechanics/doomscale/test_pages.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.mechanics.doomscale.mechanic'` |
| `tests/lab/mechanics/doomscale/test_boss_section.py` | 6 failed | `StopIteration`: the boss page has no such section |
| `tests/lab/mechanics/test_plugged.py` | 2 failed, 8 passed | the list holds the eggs and the marks alone |
| `tests/lab/test_boss_rules.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.mechanics.doomscale.mechanic'` |
| `tests/lab/mechanics/eggs/test_read.py` | 9 passed | it only asks for the eggs by name now, so it passes on both sides of the change |
| `tests/lab/test_sections.py` | 6 passed | the same |

The end-to-end test is not among them: it spends points and waits for the owner's yes. Lint and types read it like any
other file.

- [ ] **Step 3: Write the code**

Modify `data/lab/bosses/ulatek.toml`:

````diff
--- a/data/lab/bosses/ulatek.toml
+++ b/data/lab/bosses/ulatek.toml
@@ -1,4 +1,4 @@
-# ABOUTME: The raid lab's knowledge of Ula'tek: its eggs, their room and plan, and its glossary.
+# ABOUTME: The raid lab's knowledge of Ula'tek: the eggs of both its phases, and its glossary.
 # ABOUTME: Read by src/wowperf/lab/boss_rules.py, one file per boss and one table per thing known.
 #
 # encounter_id is the boss, as Warcraft Logs numbers it.
@@ -20,6 +20,18 @@
 # - [eggs.plan]: the difficulty the raid plan is for, and its carriers in each quarter. Its
 #   difficulty is one of the table's difficulties.
 #
+# [doomscale] is what the four eggs of Stage Two are read by
+# (docs/plans/2026-12-26-lab-doomscale-design.md, sections 3 and 4);
+# src/wowperf/lab/mechanics/doomscale/ reads it, and keeps nothing in the database:
+# - verified and difficulties: as in [eggs];
+# - egg, weakened, ravenous: the game ids of the egg and of what comes out of it, delivered or
+#   hatched; shell: the ability that strikes the carrier;
+# - hatch_after_seconds: how long after the eggs appear those left on the ground hatch, and
+#   hatch_within_seconds how close to it they do;
+# - the other *_seconds windows and the *_yards reaches: the judgements' thresholds;
+# - [[doomscale.corners]]: where each egg appears, as the page names it, in yards in the log's
+#   frame, in the order the page lists them; haut is the boss's side, as in [eggs.room].
+#
 # [glossary] says in French what an ability or an add does, for the tooltips of the lab's pages
 # (docs/plans/2026-12-23-lab-readability-design.md, section 6.3); a boss without this table keeps
 # its tooltips' other lines, read from the log:
@@ -87,6 +99,40 @@ droite = 1
 bas = 4
 gauche = 1
 
+[doomscale]
+verified = "2026-12-26"
+difficulties = [5]
+egg = 268164                    # Doomscale Egg
+weakened = 269200               # Weakened Doomscale: the egg was delivered
+ravenous = 263900               # Ravenous Doomscale: it hatched
+shell = 1300314                 # Doomscale Shell, on the carrier every two seconds
+hatch_after_seconds = 90.8      # from the eggs' appearing, 65 times out of 65...
+hatch_within_seconds = 0.2      # ...within this
+strikes_apart_seconds = 2.5     # two strikes this close are one carry
+delivered_within_seconds = 3.2  # a delivered egg's Doomscale appears this soon after the last strike
+dead_carrier_seconds = 0.5      # a dead carrier's egg hatches this close to the death
+corner_before_seconds = 5       # a carry's corner is the nearest approached from this before...
+corner_after_seconds = 0.5      # ...to this after the first strike
+corner_yards = 40               # farther than this from every corner, a carry names none
+near_yards = 15                 # beside an egg: the kills' carriers wait 6 to 14 yards away
+position_seconds = 3            # a position older than this says nothing of now
+
+[[doomscale.corners]]
+name = "haut gauche"
+at = [-66, 1631]
+
+[[doomscale.corners]]
+name = "haut droite"
+at = [67, 1630]
+
+[[doomscale.corners]]
+name = "bas gauche"
+at = [-65, 1474]
+
+[[doomscale.corners]]
+name = "bas droite"
+at = [67, 1477]
+
 [glossary]
 verified = "2026-12-23"
 
````

Modify `src/wowperf/lab/mechanics/__init__.py`:

````diff
--- a/src/wowperf/lab/mechanics/__init__.py
+++ b/src/wowperf/lab/mechanics/__init__.py
@@ -4,9 +4,10 @@
 from typing import Any
 
 from wowperf.lab.mechanics.base import Mechanic
+from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
 from wowperf.lab.mechanics.eggs.mechanic import EGGS
 
-MECHANICS: tuple[Mechanic[Any, Any], ...] = (EGGS,)
+MECHANICS: tuple[Mechanic[Any, Any], ...] = (EGGS, DOOMSCALE)
 """Read as `mechanics.MECHANICS` at each use, so that a test can plug one more in."""
 
 
````

Create `src/wowperf/lab/mechanics/doomscale/mechanic.py`:

````python
# ABOUTME: The Doomscale eggs as the lab's base sees them: read when a page is written.
# ABOUTME: Joins the folder's modules and decides nothing: the rules, judgement and views do.

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from wowperf.lab.database import Connection
from wowperf.lab.measures import Measure
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.mechanics.doomscale.facts import DoomscaleRows
from wowperf.lab.mechanics.doomscale.measures import doomscale_measures
from wowperf.lab.mechanics.doomscale.model import (
    BossDoomscale,
    NightDoomscale,
    build_boss_doomscale,
    build_night_doomscale,
)
from wowperf.lab.mechanics.doomscale.read import read_doomscale
from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule, doomscale_rule


class Doomscale(Mechanic[DoomscaleRule, DoomscaleRows]):
    """The four eggs of Mythic Ula'tek's Stage Two, which hatch together unless each is carried
    to a cauldron (design `2026-12-26-lab-doomscale-design.md`). It has no tables: the base
    already stores every row it reads, for our pulls and for the kills."""

    name = "doomscale"
    version = 1
    title = "Les œufs Doomscale"
    anchor = "doomscale"
    pages = Path(__file__).parent / "pages"

    def rule_of(self, where: str, table: dict[str, Any]) -> DoomscaleRule:
        return doomscale_rule(where, table)

    def read(
        self, con: Connection, rule: DoomscaleRule, scope_sql: str, scope: Sequence[object]
    ) -> DoomscaleRows:
        return read_doomscale(con, rule, scope_sql, scope)

    def measures(self, facts: DoomscaleRows) -> tuple[Measure, ...]:
        return doomscale_measures(facts)

    def night_view(
        self, facts: DoomscaleRows, attempts: Mapping[int, int], difficulty: int
    ) -> NightDoomscale:
        return build_night_doomscale(facts, attempts)

    def boss_view(self, facts: DoomscaleRows, nights: Sequence[str]) -> BossDoomscale:
        return build_boss_doomscale(facts, nights)


DOOMSCALE = Doomscale()
````

Create `src/wowperf/lab/mechanics/doomscale/pages/boss_level.html.j2`:

````jinja
{#- Where the Doomscale eggs are set beside the other guilds' kills. -#}
<p class="note">Les <a href="#doomscale">œufs Doomscale</a> sont comparés aux kills dans leur propre section.</p>
````

Create `src/wowperf/lab/mechanics/doomscale/pages/boss_method.html.j2`:

````jinja
{#- What the boss page counts of the Doomscale eggs, one item of its method. -#}
<li><b>Œufs Doomscale.</b> Ramassé : l'œuf n'a pas éclos au sol. Livré : un Doomscale affaibli en est sorti avant la perte du pull. Un pull perdu avant l'éclosion des œufs restés au sol n'est compté que sur la première ligne. Les règles sont sur la page de chaque soirée.</li>
````

Create `src/wowperf/lab/mechanics/doomscale/pages/boss_section.html.j2`:

````jinja
{#- The Doomscale eggs' section of the boss page, under the title the base draws. -#}
{% set eggs = section.view %}
{% macro out_of(count, whole) %}{% if whole %}{{ kit.value(count) }} <small>sur {{ whole }}</small>{% else %}—{% endif %}{% endmacro %}
{% macro line(name, count, whole) %}
<tr><th scope="row">{{ name }} {{ kit.badge("derived") }}</th>{% for night in eggs.nights %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{{ out_of(night[count], night[whole]) }}</td>{% endfor %}{% if eggs.kills %}<td class="num" data-l="Kills proches">{{ out_of(eggs.kills[count], eggs.kills[whole]) }}</td>{% endif %}</tr>
{% endmacro %}
<p class="note">Les gros œufs de la phase 2, soirée par soirée, sur les pulls pas encore perdus quand ceux restés au sol éclosent. Qui a pris chaque œuf, et qui était à côté, est sur la page de la soirée.{% if not eggs.kills %} <b>Aucun kill de référence à côté</b> : il en faut au moins {{ eggs.least_kills }}, près de notre niveau d'objet.{% endif %}</p>
<div class="card scroll">
<table class="stack">
<thead><tr><th></th>{% for night in page.nights %}<th class="num">{{ kit.night_label(night) }}</th>{% endfor %}{% if eggs.kills %}<th class="num"><span class="nl nt-kills"><i class="sw"></i>Kills proches</span></th>{% endif %}</tr></thead>
<tbody>
{{ line("Pulls encore en jeu à l'éclosion, sur ceux qui ont vu les œufs", "hatched", "saw") }}
{{ line("Œufs ramassés", "taken", "eggs") }}
{{ line("Œufs livrés avant la perte", "delivered", "eggs") }}
</tbody>
</table>
</div>
````

Create `src/wowperf/lab/mechanics/doomscale/pages/kit.html.j2`:

````jinja
{#- What the Doomscale eggs are called, in French: their states, their carriers and their marks. -#}
{% macro fate(name) %}{% if name == "delivered" %}porté et livré{% elif name == "carrier_died" %}porté, porteur mort{% elif name == "unknown" %}fin non lue{% elif name == "hatched" %}éclos au sol{% else %}encore au sol à la fin du pull{% endif %}{% endmacro %}
{% macro became(row) %}{% if row.fate == "delivered" %}livré à {{ row.ended }}{% elif row.fate == "carrier_died" %}<b class="dm-bad">éclos à {{ row.ended }}</b>, porteur mort{% elif row.fate == "hatched" %}<b class="dm-bad">éclos au sol à {{ row.ended }}</b>{% elif row.fate == "ground" %}encore au sol à la fin du pull{% else %}le journal ne le dit pas{% endif %}{% if row.is_after_loss %}<small>après la perte</small>{% endif %}{% endmacro %}
{% macro role_count(role, count) %}{{ count }} {% if role == "tank" %}tank{{ "s" if count > 1 }}{% elif role == "healer" %}soigneur{{ "s" if count > 1 }}{% elif role == "damage" %}DPS{% else %}joueur{{ "s" if count > 1 }} de rôle inconnu{% endif %}{% endmacro %}
{% macro track(hatch_left, loss_left=none) %}<span class="dm-track"><span class="dm-hatch" style="left:{{ hatch_left }}%"></span>{{ caller() }}{% if loss_left is not none %}<span class="dm-loss" style="left:{{ loss_left }}%"></span>{% endif %}</span>{% endmacro %}
{% macro bar(at, tone, tip_id, label) %}<span class="dm-bar dm-{{ tone }}" style="left:{{ at.left }}%;width:{{ at.width }}%" tabindex="0" role="img" aria-label="{{ label }}" data-tip="{{ tip_id }}"></span>{% endmacro %}
{% macro beside(row) %}{% if row.beside %}<span class="q" tabindex="0" data-tip="{{ row.tip_id }}-b">{{ row.beside | length }} joueur{{ "s" if row.beside | length > 1 }}</span>, {{ "le premier " if row.beside | length > 1 }}depuis {{ row.longest }} s{% elif row.beside is not none %}personne{% endif %}{% endmacro %}
````

Create `src/wowperf/lab/mechanics/doomscale/pages/night_method.html.j2`:

````jinja
{#- By which rules the Doomscale eggs are read, one item of the night page's method. -#}
{% set eggs = section.view %}
<li><b>Œufs Doomscale.</b> Le journal n'écrit ni la prise d'un œuf ni un essai manqué. Un œuf est porté tant que la coquille frappe le même joueur, deux coups à {{ eggs.strikes_apart }} s au plus : il a donc été pris jusqu'à {{ eggs.strikes_apart }} s avant l'heure écrite. Son coin est celui dont le porteur s'est le plus approché, de {{ eggs.corner_before }} s avant le premier coup à {{ eggs.corner_after }} s après, à {{ eggs.corner_yards }} yards au plus. Livré : un Doomscale affaibli paraît {{ eggs.delivered_within }} s au plus après le dernier coup. Éclos, porteur mort : un Doomscale vorace paraît à {{ eggs.dead_carrier }} s au plus de la mort du porteur. Éclos au sol : un Doomscale vorace qu'aucun portage n'explique ; ceux-là éclosent {{ eggs.hatch_after }} s après leur apparition, à {{ eggs.hatch_within }} s près. Le journal ne dit pas de quel coin vient un œuf éclos au sol : il prend un des coins d'où personne n'en a pris, et le coin est dit inconnu quand ce choix changerait quelque chose. À côté : un joueur vivant dont la dernière position, vieille de {{ eggs.position }} s au plus, est à {{ eggs.near_yards }} yards au plus du coin à l'éclosion, et depuis quand il y était sans en sortir. Rien ne dit s'il attendait un ordre, s'il a essayé, ou s'il ne l'a pas vu. Un pull a ses lignes quand un de ses œufs a été pris, ou a éclos, au plus tard à sa perte.</li>
<li><b>Mesures des œufs Doomscale.</b> Lues sur les seuls pulls pas encore perdus à l'éclosion, sur tous leurs œufs : ramassés, ceux qui n'ont pas éclos au sol ; livrés, ceux qui l'ont été avant la perte. Une soirée sans un tel pull n'a pas de valeur.</li>
````

Create `src/wowperf/lab/mechanics/doomscale/pages/night_section.html.j2`:

````jinja
{#- The Doomscale eggs' section of the night page, under the title the base draws. -#}
{% import "doomscale/kit.html.j2" as egg_kit %}
{% set eggs = section.view %}
<p class="note">Les gros œufs de la phase 2, un par coin de la salle, éclosent ensemble{% if eggs.hatch %} vers {{ eggs.hatch }}{% endif %} s'ils sont encore au sol. Un œuf porté au chaudron de son côté donne un Doomscale affaibli. D'un œuf éclos sort un Doomscale dont le cri tue le raid.{% if eggs.kills and eggs.kills.carriers %} Dans les kills proches, le plus souvent, {% for role, count in eggs.kills.carriers.roles %}{{ egg_kit.role_count(role, count) }}{% if not loop.last %} et {% endif %}{% endfor %} les portent ({{ eggs.kills.carriers.kills }} kill{{ "s" if eggs.kills.carriers.kills > 1 }} sur {{ eggs.kills.kills }}).{% endif %} Ce tableau va au-delà de la perte du pull, et le dit : sinon un œuf en main à la perte n'aurait pas de fin.</p>
{% if not eggs.kills %}
<p class="note"><b>Aucun kill de référence à côté</b> : il en faut au moins {{ eggs.least_kills }}, près de notre niveau d'objet.</p>
{% endif %}
{% if eggs.kills or eggs.pulls %}
<p class="legend">{% if eggs.kills %}<span><i class="dm-key dm-kills"></i>kills proches</span>{% endif %}{% for fate in eggs.fates %}{% if fate == "hatched" %}<span><i class="dm-key dm-mark"></i>{{ egg_kit.fate(fate) }}</span>{% elif fate != "ground" %}<span><i class="dm-key dm-{{ fate }}"></i>{{ egg_kit.fate(fate) }}</span>{% endif %}{% endfor %}<span><i class="dm-line dm-hatch"></i>éclosion des œufs au sol</span>{% if eggs.pulls %}<span><i class="dm-line dm-loss"></i>perte du pull</span>{% endif %}</p>
<div class="card scroll">
<table class="dm-table">
<thead><tr><th>Œuf</th><th class="dm-axis"><span>{% for tick in eggs.ticks %}<span style="left:{{ tick.left }}%">{{ tick.clock }}</span>{% endfor %}</span></th><th class="num">{{ kit.ask("Pris vers", "tip-dm-taken") }} {{ kit.badge("derived") }}</th><th>Porteur</th><th>{{ kit.ask("Ce qu'il devient", "tip-dm-fate") }} {{ kit.badge("derived") }}</th><th>{{ kit.ask("À côté quand il éclot", "tip-dm-beside") }} {{ kit.badge("derived") }}</th></tr></thead>
<tbody>
{% if eggs.kills %}
<tr class="rg"><th colspan="6">Les {{ eggs.kills.kills }} kills proches, en médiane</th></tr>
{% for row in eggs.kills.rows %}
<tr><td>{{ row.rank }}{{ "er" if row.rank == 1 else "e" }} œuf pris</td><td>{% call egg_kit.track(eggs.kills.hatch_left) %}{{ egg_kit.bar(row.bar, "kills", row.tip_id, "Pris à " ~ row.taken.median ~ ", livré à " ~ row.delivered.median) }}{% endcall %}</td><td class="num">{{ row.taken.median }}</td><td></td><td>livré à {{ row.delivered.median }}</td><td></td></tr>
{% endfor %}
{% endif %}
{% for pull in eggs.pulls %}
<tr class="rg"><th colspan="6">Pull {{ pull.attempt }}, {{ kit.outcome_label(pull.outcome) }} à {{ pull.clock }}</th></tr>
{% for row in pull.rows %}
<tr><td>{{ row.corner or "coin inconnu" }}</td><td>{% call egg_kit.track(pull.hatch_left, pull.loss_left) %}{% if row.bar %}{{ egg_kit.bar(row.bar, row.fate, row.tip_id, "Pris vers " ~ row.taken ~ ", " ~ egg_kit.fate(row.fate)) }}{% elif row.mark_left is not none %}<span class="dm-mark" style="left:{{ row.mark_left }}%" role="img" aria-label="{{ egg_kit.fate(row.fate) }}"></span>{% endif %}{% endcall %}</td><td class="num">{{ row.taken or "—" }}</td><td>{{ row.carrier or "—" }}</td><td>{{ egg_kit.became(row) }}</td><td>{{ egg_kit.beside(row) }}</td></tr>
{% endfor %}
{% endfor %}
</tbody>
</table>
</div>
{% endif %}
{% if eggs.others %}
<p class="note">{{ eggs.others }} {{ "autre " if eggs.pulls and eggs.others == 1 }}{{ "autres " if eggs.pulls and eggs.others > 1 }}pull{{ "s" if eggs.others > 1 }} de la soirée {% if eggs.others > 1 %}ont vu les œufs, mais étaient perdus ou arrêtés{% else %}a vu les œufs, mais était perdu ou arrêté{% endif %} avant qu'on en prenne un ou qu'ils éclosent.</p>
{% elif not eggs.pulls %}
<p class="note">Aucun pull de la soirée n'a vu ces œufs.</p>
{% endif %}
````

Create `src/wowperf/lab/mechanics/doomscale/pages/night_tips.html.j2`:

````jinja
{#- The tooltips of the Doomscale eggs' section: its columns, each bar, and who stood beside. -#}
{% import "doomscale/kit.html.j2" as egg_kit %}
{% set eggs = section.view %}
{% if eggs.kills or eggs.pulls %}
{% call kit.tip("tip-dm-taken") %}Le premier coup de la coquille sur le porteur. L'œuf a pu être pris jusqu'à {{ eggs.strikes_apart }} s plus tôt.{% endcall %}
{% call kit.tip("tip-dm-fate") %}Lu sur ce qui sort de l'œuf : un Doomscale affaibli quand il est livré, un Doomscale vorace quand il éclot.{% endcall %}
{% call kit.tip("tip-dm-beside") %}Les joueurs vivants à {{ eggs.near_yards }} yards au plus d'un œuf qui éclot au sol. Rien ne dit s'ils ont essayé de le prendre.{% endcall %}
{% endif %}
{% if eggs.kills %}
{% for row in eggs.kills.rows %}
{% call kit.tip(row.tip_id) %}<b>{{ row.rank }}{{ "er" if row.rank == 1 else "e" }} œuf pris, kills proches</b><br>Pris : {{ kit.spread_text(row.taken) }}<br>Livré : {{ kit.spread_text(row.delivered) }}{% endcall %}
{% endfor %}
{% endif %}
{% for pull in eggs.pulls %}
{% for row in pull.rows %}
{% if row.bar %}
{% call kit.tip(row.tip_id) %}<b>{{ row.carrier }}</b><br>Premier coup de la coquille à {{ row.taken }}, dernier à {{ row.last }}<br>{{ egg_kit.fate(row.fate) | capitalize }}{% if row.ended %}, à {{ row.ended }}{% endif %}{% if row.is_after_loss %}, après la perte{% endif %}{% endcall %}
{% endif %}
{% if row.beside %}
{% call kit.tip(row.tip_id ~ "-b") %}<b>À côté quand il éclot</b>{% for each in row.beside %}<br>{{ each.player }} : {{ each.yards }} yard{{ "s" if each.yards not in ("0", "1") }}, là depuis {{ each.stood }} s{% endfor %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
````

Create `src/wowperf/lab/mechanics/doomscale/pages/style.css`:

````css
.dm-table{width:100%}
.dm-axis{width:38%;min-width:300px}
.dm-axis>span{position:relative;display:block;height:18px;font-weight:400}
.dm-axis>span span{position:absolute;transform:translateX(-50%)}
.dm-table small{display:block;color:var(--ink2)}
.dm-track{position:relative;display:block;height:16px}
.dm-bar{position:absolute;top:4px;height:8px;min-width:6px;border-radius:4px;background:var(--tone)}
.dm-bar::after{content:"";position:absolute;inset:-4px}
.dm-bar:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.dm-kills{--tone:var(--kr)}
.dm-delivered{--tone:var(--eg0)}
.dm-carrier_died{--tone:var(--eg1)}
.dm-unknown{--tone:var(--line)}
.dm-mark{position:absolute;top:3px;width:10px;height:10px;margin-left:-5px;transform:rotate(45deg);border:2.5px solid var(--eg1);border-radius:1px;background:var(--bg);box-sizing:border-box}
.dm-hatch,.dm-loss{position:absolute;top:-6px;bottom:-6px}
.dm-hatch{border-left:2px dotted var(--eg1)}
.dm-loss{border-left:2px solid var(--ink)}
.dm-key{display:inline-block;width:18px;height:8px;margin-right:6px;border-radius:4px;background:var(--tone)}
.dm-key.dm-mark{position:relative;top:1px;width:10px;height:10px;margin:0 8px 0 2px;border-radius:1px;background:var(--bg)}
.dm-line{display:inline-block;position:static;height:14px;margin:0 8px 0 4px;vertical-align:-2px}
.dm-bad{color:var(--bad-text)}
````

Modify `src/wowperf/lab/mechanics/eggs/mechanic.py`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/mechanic.py
+++ b/src/wowperf/lab/mechanics/eggs/mechanic.py
@@ -48,7 +48,7 @@ class Eggs(Mechanic[EggRule, EggRows]):
 
     name = "eggs"
     version = 1
-    title = "Les œufs"
+    title = "Les œufs de la P1"
     anchor = "oeufs"
     pages = Path(__file__).parent / "pages"
     tables = TABLES
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh all`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 6,307 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  data/lab/bosses/ulatek.toml \
  src/wowperf/lab/mechanics/__init__.py \
  src/wowperf/lab/mechanics/doomscale/mechanic.py \
  src/wowperf/lab/mechanics/doomscale/pages/boss_level.html.j2 \
  src/wowperf/lab/mechanics/doomscale/pages/boss_method.html.j2 \
  src/wowperf/lab/mechanics/doomscale/pages/boss_section.html.j2 \
  src/wowperf/lab/mechanics/doomscale/pages/kit.html.j2 \
  src/wowperf/lab/mechanics/doomscale/pages/night_method.html.j2 \
  src/wowperf/lab/mechanics/doomscale/pages/night_section.html.j2 \
  src/wowperf/lab/mechanics/doomscale/pages/night_tips.html.j2 \
  src/wowperf/lab/mechanics/doomscale/pages/style.css \
  src/wowperf/lab/mechanics/eggs/mechanic.py \
  tests/e2e/test_lab_e2e.py \
  tests/lab/mechanics/doomscale/test_boss_section.py \
  tests/lab/mechanics/doomscale/test_night_section.py \
  tests/lab/mechanics/doomscale/test_pages.py \
  tests/lab/mechanics/eggs/shipped.py \
  tests/lab/mechanics/eggs/test_read.py \
  tests/lab/mechanics/test_plugged.py \
  tests/lab/test_boss_rules.py \
  tests/lab/test_sections.py
```

Commit message:

```
Draw the Doomscale eggs on both pages

On our best pulls the raid dies to what comes out of these eggs, and the
page only said what killed. It now says that nobody took them, and who
stood there. Why they did not is not in the log, and the page says so.
```

### Task 6: The real nights and the outcome

The code is done. A judgement is not done until real nights have exercised it: this task reads every pull the
database holds and records how often each state occurred. The controller runs it itself. `lab-data/` and `out/` are
ignored by git, so they are in the main checkout alone: give their full paths.

**Files:**
- Modify: `docs/plans/2026-12-26-lab-doomscale-design.md` (its status, its corrections and its outcome)
- Scratchpad only: `states.py`, `pages.py`, a copy of the database

**Interfaces:**
- Consumes: `DOOMSCALE`, `is_drawn`, `write_night_page`, `write_boss_page`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Count each state on every pull**

Every row is already stored, so nothing is loaded again. Save as `states.py`:

````python
"""Throwaway: how often each state of a Doomscale egg occurred, on a database opened read-only.

states.py <lab.duckdb> <our report>...    Prints counts and pull numbers, and no name.
"""
import sys
import time
from collections import Counter

import duckdb

from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
from wowperf.lab.mechanics.doomscale.model import is_drawn

con = duckdb.connect(sys.argv[1], read_only=True)
[rule] = [
    each.rule for each in load_boss_rules().readings_for(3492, 5) if each.mechanic is DOOMSCALE
]
began = time.perf_counter()
rows = DOOMSCALE.read(con, rule, "encounter_id = ? AND difficulty = ?", [3492, 5])
print(f"read in {time.perf_counter() - began:.1f} s")
for side, pulls in (("ours", rows.ours), ("kills", rows.kills)):
    print(f"{side}: {len(pulls)} pulls, {sum(len(pull.eggs) for pull in pulls)} eggs")
    states = Counter(
        (
            egg.fate.value, "carried" if egg.player is not None else "no carrier",
            "corner known" if egg.corner else "corner unknown",
            "" if egg.ended_ms is None
            else "by the loss" if pull.is_by_the_loss(egg.ended_ms) else "after the loss",
        )
        for pull in pulls for egg in pull.eggs
    )
    for state, times in sorted(states.items()):
        print(f"  {times:>4}  {', '.join(filter(None, state))}")
numbers = {
    (code, fight_id): number
    for code, fight_id, number in con.execute(
        "SELECT report_code, fight_id, row_number() OVER (PARTITION BY report_code "
        "ORDER BY start_ms) FROM fights WHERE side = 'ours' AND encounter_id = 3492"
    ).fetchall()
}
for code in sys.argv[2:]:
    ours = [pull for pull in rows.ours if pull.report_code == code]
    beside = [
        len(egg.beside) for pull in ours if is_drawn(pull) for egg in pull.eggs
        if egg.beside is not None and pull.is_by_the_loss(egg.ended_ms)
    ]
    print(
        f"{code}: {len(ours)} saw them, drawn {[numbers[p.key] for p in ours if is_drawn(p)]}, "
        f"not lost at the hatch (pull, taken, delivered) "
        f"{[(numbers[p.key], p.taken, p.delivered) for p in ours if rows.saw_the_hatch(p)]}, "
        f"beside each egg hatched by the loss {beside}"
    )
````

Run it on a copy of the owner's database, `cp`'d with the `notes/` folder beside it into an empty directory of the
scratchpad:

```
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -B <scratchpad>/states.py <the copy> \
  zNK6kt9XrGaMLpTc jMB8vZQWh7N6PyD1 znq6apbDhYkWRmJ9 QMmNFVjCrzKHLdkn
```

Expected, as the throwaway copy gave it on 2026-12-26:

```
read in 0.4 s
ours: 49 pulls, 196 eggs
    10  carrier_died, carried, corner known, after the loss
     8  delivered, carried, corner known, after the loss
   113  ground, no carrier, corner known
    57  hatched, no carrier, corner known, after the loss
     8  hatched, no carrier, corner known, by the loss
kills: 107 pulls, 428 eggs
   427  delivered, carried, corner known, by the loss
     1  delivered, no carrier, corner known, by the loss
zNK6kt9XrGaMLpTc: 11 saw them, drawn [13, 16], not lost at the hatch (pull, taken, delivered) [], beside each egg hatched by the loss []
jMB8vZQWh7N6PyD1: 15 saw them, drawn [12, 18, 21], not lost at the hatch (pull, taken, delivered) [(21, 3, 0)], beside each egg hatched by the loss [1]
znq6apbDhYkWRmJ9: 8 saw them, drawn [], not lost at the hatch (pull, taken, delivered) [], beside each egg hatched by the loss []
QMmNFVjCrzKHLdkn: 15 saw them, drawn [5, 18], not lost at the hatch (pull, taken, delivered) [(5, 0, 0), (18, 1, 0)], beside each egg hatched by the loss [1, 1, 6, 4, 1, 1, 5]
```

Our side is the design's §4.2, state by state. A count that differs while the database is the same is a defect to
explain before anything else. A night loaded since then adds its own lines. « Not known » and an unknown corner do
not occur on real logs, as the design says of both: the tests reach them.

- [ ] **Step 2: Write the pages from the copy**

`write_night_page` opens the database to write, hence the copy. Save as `pages.py`:

````python
"""Throwaway: the pages of a COPY of the database, timed, with what their section holds.

pages.py <copy of lab.duckdb> <output directory> <our report>...
"""
import re
import sys
import time
from pathlib import Path

from wowperf.lab.boss import write_boss_page
from wowperf.lab.night import write_night_page

database, out = Path(sys.argv[1]), Path(sys.argv[2])
for code in [*sys.argv[3:], "boss"]:
    began = time.perf_counter()
    if code == "boss":
        path = write_boss_page(database, 3492, 5, out).path
    else:
        path = write_night_page(database, code, 3492, out).path
    took = time.perf_counter() - began
    html = path.read_text(encoding="utf-8")
    [section] = re.findall(r'<section class="band alt" id="doomscale">(.*?)</section>', html, re.S)
    missing = set(re.findall(r'data-tip="(tip-dm-[^"]+)"', html)) - set(
        re.findall(r'id="(tip-dm-[^"]+)"', html)
    )
    print(
        f"{code}: {took:.1f} s, {section.count('<tr')} rows, "
        f"incomplete {'incomplète' in section}, missing {sorted(missing)}"
    )
````

```
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -B <scratchpad>/pages.py <the copy> <an empty directory> \
  zNK6kt9XrGaMLpTc jMB8vZQWh7N6PyD1 znq6apbDhYkWRmJ9 QMmNFVjCrzKHLdkn
```

Expected: a section on every page, `incomplete False` and `missing []` everywhere. The times moved from 7 to 34 s with
what else the machine was doing. Run back to back, the page of 23 December took 7.3 and 8.4 s with the block, and 7.1
and 7.4 s without it:

```
zNK6kt9XrGaMLpTc: 16 rows, incomplete False, missing []
jMB8vZQWh7N6PyD1: 21 rows, incomplete False, missing []
znq6apbDhYkWRmJ9: 6 rows, incomplete False, missing []
QMmNFVjCrzKHLdkn: 16 rows, incomplete False, missing []
boss: 4 rows, incomplete False, missing []
```

- [ ] **Step 3: Look at three of them**

17 December, which has the most rows, 23 December and the boss page. Copy them to the main checkout's
`out/lab-essai/`, open them through the preview server with a query string never used before, and check, in a wide
window and at 1000 pixels, in both themes:

- the section comes right after « Les œufs de la P1 », and its table does not scroll sideways at 1000 pixels;
- each bar, each dotted word and each « joueurs » opens its tooltip;
- the hatch's dotted line falls on the diamonds, and the loss's full line where the pull's heading says;
- the browser's console is empty.

These pages name real players: blur the carriers' column and the tooltips before any screenshot, and repeat no name.

- [ ] **Step 4: The end-to-end test, on the owner's yes alone**

It spends points, and no more than before this plan: the block asks for nothing. The three tests of its file spent
194.39 together on 2026-12-22, read cold; this runs one of them.

```
uv run pytest -m e2e tests/e2e/test_lab_e2e.py::test_a_mythic_pull_of_ours_carries_its_eggs_live
```

Without that yes, the outcome says that it was not run.

- [ ] **Step 5: Correct the design, record the outcome and commit**

In §4.2, the row « still on the ground » reads « none of these, in a pull that ends before the hatch », and « not
known » reads « a carry whose end the log does not show, or an egg that nothing is said of past the hatch ». Add
« ## 11. Outcome »: the counts of Step 1 beside §4.2, the times of Step 2, what Step 3 showed, whether Step 4 was run
and what it spent, and every decision taken on the way. Change its status. Commit that file alone, with this message:

```
Record what the Doomscale eggs said of our nights

Our side gives the design's counts one for one, and no kill lost an egg.
Two states never occurred on a real log: they are the answer to one that
lacks a row, and the design said so before the code did.
```

If Step 1 said otherwise, the message says that instead.

## After the merge, on the owner's yes

1. **`CLAUDE.md`**: the sentences proposed when the work was handed over, if they did not go in with it.
2. **`uv run wowperf lab night <report>`** for each night whose page is to be read again in `out/lab/`, and
   **`uv run wowperf lab boss 3492`**. No `lab load`: the block reads what is already stored.

Not in this plan: whether the carriers waited for a call on 23 December, which the owner alone can say, and the second
wave of Rawlings on their way, which the waves of adds already show.
