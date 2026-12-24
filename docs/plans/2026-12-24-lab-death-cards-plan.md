# The raid lab's death cards Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the night page a second view, « Les morts », with one card per counted death, reached from every mark, bar, block and player of the night that counts it.

**Architecture:** `card_rows.py` reads the ten seconds before each counted death from the lab's database. `cards.py`, pure, turns them into frozen cards: the life curve, what hit, the defensives, what the others could have given. A template draws every card on the same page, and one script shows a view, a card and the deaths chosen. No table changes, so nothing is loaded again.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, plain JavaScript in the page's one inline script, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-24-lab-death-cards-design.md`. The patches below apply to the commit that adds this plan.

**How this plan was checked:** the whole view was built first in a throwaway copy, then cut into one commit per task, and the code below is extracted from those commits. Each task's tests were seen to fail on the code before it, and lint, types and tests to pass on the code after it. 34 one-line defects were made in turn, beside an untouched control: 30 were noticed at once, tests were added or tightened for the other four, and all 34 are now noticed. The five real nights were written from a copy of the owner's database, and every way from the night to its deaths was followed in a browser on the night of 23 December. The end-to-end test was changed but not run: its two new assertions were rehearsed offline on the pull it loads, and the live run waits for the owner's yes.

## Conflicts found

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **« La chute finale » (§4.2, §4.3) vs « Chute », a type of death.** On a card, « chute » would mean both the last of the life and a fall off the platform, and a test forbids the word on the page of a boss that has no falls. The card says **« La fin »**, and the column « Dont à la fin ». The owner approved the preview with the other words, so they are to be told.
2. **A death with no hit in its ten seconds, or no life to set the hits against (§4.3).** Neither occurs in 518 real deaths, and nor does a death whose raid could give nothing. Each still needs words, or a card would show an empty block. The first two share one sentence.
3. **An ability the page names nowhere else (§4.6).** One that took less than 1 % of a life is counted, not listed, so nothing would open its tooltip. The hit-by-hit list names every ability with its tooltip.
4. **The player's phase in « Trop touchés » (§3.1).** A block knows its measure's key and not its phase's id, and adding the id to its row would change the measures file. The view keeps the count and the phase of the deaths behind each measure, by that key.
5. **« An owner who was dead » who gave something first (§4.5).** What a teammate gave just before is said, even if they died since: it was given.
6. **The share of a life when the maximum changes (§4.3).** Each hit is set against the maximum the death states, or the highest the player's own readings state where it states none. The curve uses each reading's own maximum.
7. **A player brought back who dies again within ten seconds.** The card reads the last life alone: its hits start after the death before.
8. **A tooltip on every ability (readability design §6) vs a teammate's external.** `data/lab/defensives.toml` holds a sentence for each player's own defensives and none for the externals, so an external carries its icon and its name alone.

## Global Constraints

- Every new Python file starts with two `# ABOUTME: ` lines. A template (`.j2`), a stylesheet and a script (`.js`) carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code of another guild.
- No mocks except `httpx.MockTransport` (the lab fixture's `LabApi`).
- The lab's pages are in French; code, comments, commit messages and developer-facing errors are in English. Lines are at most 100 characters.
- `src/wowperf/domain/` gains nothing. DuckDB stays under `src/wowperf/lab/`. The cards know no boss: no encounter id, no ability id and no boss file in their code.
- `SCHEMA_VERSION` stays 8 and `Eggs.version` stays 1: no table changes, and no pull is judged another way. The measures file does not change.
- The counted deaths alone have a card: those up to each pull's loss, on our side.
- A card describes and never judges: « prêt », never « aurait dû ». It says nothing of the kills, of the healers or of distance.
- No gender: a card never says « il », « elle » or an agreed participle of a player.
- Under each title of a card stands one badge: `mesuré` for the life, `dérivé` for what hit, `déduit` for the two lists of defensives.
- The page stays one file with one inline script. The script shows, hides and highlights; it writes no text, fetches nothing and reads no storage. Nothing but the button that clears the choices is hidden before it runs. `tests/lab/page_rules.py` does not change.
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
offline suite. It takes under a minute:

````bash
W="$(cd "$(dirname "$0")" && pwd -W)"; OUT="$W/parts"; mkdir -p "$OUT"
PY=.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$W" PARTS=12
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

The first line it prints is where `wowperf` comes from: it must be the worktree's own `src`. The end-to-end
tests are left out by the project's own pytest options.

## File map

| File | Tasks | Change | What it is for |
| --- | --- | --- | --- |
| `CLAUDE.md` | 4 | Modify | What the night page holds, what its script may do, and what a card does not say. |
| `src/wowperf/lab/card_rows.py` | 1 | Create | Reads what a death card shows, for each counted death of one night: the hits and the |
| `src/wowperf/lab/cards.py` | 2 | Create | One card for each counted death of a night: the life, what hit, what was left to press. |
| `src/wowperf/lab/death_tools.py` | 1 | Modify | What each player still had at their counted deaths: every death in one column, once. |
| `src/wowperf/lab/night.py` | 1, 3 | Modify | Reads one boss's night from the lab's views, for our side only, and picks the boss. |
| `src/wowperf/lab/night_model.py` | 1, 2, 3 | Modify | The night page's view model, and the pure builder that fills it from the lab's rows. |
| `src/wowperf/lab/pages/contacts.html.j2` | 3 | Modify | The contacts' section: each block links to its deaths. |
| `src/wowperf/lab/pages/deaths.css` | 3 | Create | The second view's styles. |
| `src/wowperf/lab/pages/deaths.html.j2` | 3 | Create | The bar, the list, the cards, the links to them and the view's part of the method. |
| `src/wowperf/lab/pages/deaths.js` | 4 | Create | Which view, card and deaths show. |
| `src/wowperf/lab/pages/kit.html.j2` | 3 | Modify | The macros every lab page shares: a mark and a bar's parts become links. |
| `src/wowperf/lab/pages/night.html.j2` | 3, 4 | Modify | The night page: the bar, the two views, the players' links. |
| `src/wowperf/lab/pages/render.py` | 3 | Modify | The lab's page environment: Jinja over the base's and each mechanic's templates. |
| `tests/lab/…`, `tests/e2e/test_lab_e2e.py` | 1 to 4 | as each task lists | The tests |
| `docs/plans/2026-12-24-lab-death-cards-design.md` | 5 | Modify | Its outcome |

---

### Task 1: Read what each death card needs

The rows behind a card come from tables the lab already has: the hits and the healing of the last ten
seconds, and what the player's teammates could give. The night's own rows gain what the cards read
beside them: the phase of a death, the seconds that go with a defensive's state, and a player's server
in the table of consumables. Nothing is drawn yet.

**Files:**
- Create: `src/wowperf/lab/card_rows.py`
- Modify: `src/wowperf/lab/death_tools.py`, `src/wowperf/lab/night.py`, `src/wowperf/lab/night_model.py`
- Test: `tests/lab/test_card_rows.py`, `tests/lab/test_death_tools.py`, `tests/lab/test_night_read.py`

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `card_rows.RUN_UP_MS = 10_000`, from the core's `RUN_UP_SECONDS`
  - `card_rows.HitFacts`: `fight_id`, `order`, `ago_ms`, `ability_id`, `ability: str | None`, `took`, `lost`, `life: int | None`, `max_life: int | None`; `HealedFacts`: `fight_id`, `order`, `healed`, `shielded`; `ExternalFacts`: `fight_id`, `order`, `ability_id: int | None`, `ability`, `state`, `seconds: float | None`, `owner`, `owner_server: str | None`, `owner_dead`
  - `card_rows.CardRows(hits, healed, externals, icons)`, `NO_CARD_ROWS`, and `read_card_rows(con: Connection, scope_sql: str, scope: Sequence[object]) -> CardRows`
  - `night_model.DeathFacts.phase_id: int | None`, `ToolFacts.seconds: float | None`, `NightRows.cards: CardRows`, `NightRows.phases: dict[int, str]`; `death_tools.ConsumableRow.server: str | None`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_card_rows.py`:

````python
# ABOUTME: What a death card reads from the database: the hits and healing of the last seconds,
# ABOUTME: and what the other players could give, told apart from what a dead one could not.

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import (
    CODE,
    ENCOUNTER,
    PULL_MS,
    Row,
    ability,
    death,
    fight,
    player,
    put,
    state,
    taken,
)
from wowperf.lab.card_rows import (
    RUN_UP_MS,
    CardRows,
    ExternalFacts,
    HealedFacts,
    HitFacts,
    read_card_rows,
)
from wowperf.lab.database import Connection
from wowperf.lab.store import connect

DIES = 60_000
OURS = "report_code = ? AND side = 'ours'"


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1))
        put(
            con, "players",
            player(1, 11, "Emberkin"), player(1, 12, "Stonewake"), player(1, 13, "Bríala"),
        )
        put(con, "abilities", ability(900, "Venom Bolt"), ability(33206, "Pain Suppression"))
        put(con, "death_kinds", death(1, 11, 1, DIES))
        yield con
    finally:
        con.close()


def read(con: Connection) -> CardRows:
    return read_card_rows(con, OURS, [CODE])


def stated(seq: int, at_ms: int, amount: int, life: int, **changes: Any) -> Row:
    """A hit on Emberkin that states their own life after it."""
    return taken(
        1, seq, at_ms, 11, amount, resource_actor=2, hit_points=life, max_hit_points=1_000,
        **changes,
    )


def healing(seq: int, at_ms: int, amount: int, event_type: str = "heal", target: int = 11) -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
        "event_type": event_type, "source_id": 12, "target_id": target, "ability_id": 139,
        "amount": amount, "soaked_ability_id": None, "attacker_id": None,
    }


def cast(seq: int, at_ms: int, source: int, event_type: str = "cast") -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
        "event_type": event_type, "source_id": source, "target_id": 11, "ability_id": 139,
    }


def died(seq: int, at_ms: int, target: int) -> Row:
    return {
        "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
        "target_id": target,
    }


def external(value: str, owner: int = 12, **changes: Any) -> Row:
    return state(
        1, 11, DIES, "Pain Suppression", value, grp="external", owner_id=owner,
        ability_id=33206, **changes,
    )


def test_a_hit_is_read_with_what_it_took_and_the_life_it_left(con: Connection) -> None:
    put(con, "damage_taken", stated(1, DIES - 500, 300, 200, absorbed=50))

    assert read(con).hits == (
        HitFacts(
            fight_id=1, order=1, ago_ms=500, ability_id=900, ability="Venom Bolt", took=350,
            lost=300, life=200, max_life=1_000,
        ),
    )


@pytest.mark.parametrize("step", [1, -1])
def test_the_hits_are_those_of_the_last_ten_seconds_the_death_included(
    con: Connection, step: int
) -> None:
    """In the order of the log, two at the same instant too, whatever order they are stored in."""
    put(con, "damage_taken", *[
        stated(1, DIES - RUN_UP_MS - 1, 10, 900), stated(2, DIES - RUN_UP_MS, 10, 890),
        stated(3, DIES, 10, 10), stated(4, DIES, 10, 0), stated(5, DIES + 1, 10, 0),
    ][::step])

    assert RUN_UP_MS == 10_000
    assert [(hit.ago_ms, hit.life) for hit in read(con).hits] == [(10_000, 890), (0, 10), (0, 0)]


def test_a_hit_that_took_nothing_and_a_hit_on_another_player_are_not_read(
    con: Connection,
) -> None:
    put(
        con, "damage_taken",
        taken(1, 1, DIES - 900, 11, 0), taken(1, 2, DIES - 800, 12, 400),
        taken(1, 3, DIES - 700, 11, 0, absorbed=70),
    )

    assert [(hit.took, hit.lost) for hit in read(con).hits] == [(70, 0)]


@pytest.mark.parametrize(
    "changes",
    [{"resource_actor": 1}, {"resource_actor": None}, {"max_hit_points": 0},
     {"hit_points": None}],
)
def test_a_life_that_is_not_the_player_s_own_is_not_read(
    con: Connection, changes: dict[str, Any]
) -> None:
    put(con, "damage_taken", {**stated(1, DIES - 500, 300, 200), **changes})
    [hit] = read(con).hits

    assert (hit.took, hit.life, hit.max_life) == (300, None, None)


def test_a_player_brought_back_is_read_over_their_last_life_alone(con: Connection) -> None:
    """The first death at 55 s takes its own hits and its own healing, even at its own instant."""
    put(con, "death_kinds", death(1, 12, 2, DIES + 1_000), death(1, 11, 3, DIES + 5_000))
    put(
        con, "damage_taken",
        stated(1, DIES, 100, 0), stated(2, DIES + 1, 40, 960), stated(3, DIES + 5_000, 960, 0),
    )
    put(con, "healing", healing(1, DIES, 70), healing(2, DIES + 2_000, 30))
    rows = read(con)

    assert [(hit.order, hit.took) for hit in rows.hits] == [(1, 100), (3, 40), (3, 960)]
    assert [(each.order, each.healed) for each in rows.healed] == [(1, 70), (3, 30)]


def test_a_death_after_the_loss_and_another_guild_s_have_no_card(con: Connection) -> None:
    put(con, "fights", fight(2, side="others"))
    put(con, "players", player(2, 11, "Кириллица"))
    put(con, "death_kinds", death(1, 12, 2, DIES, before_loss=False), death(2, 11, 1, DIES))
    put(con, "damage_taken", taken(1, 1, DIES, 12, 400), taken(2, 2, DIES, 11, 400))
    put(con, "healing", healing(1, DIES, 70, target=12))
    put(
        con, "death_defensives",
        state(1, 12, DIES, "Pain Suppression", "ready", grp="external", owner_id=13),
        state(2, 11, DIES, "Pain Suppression", "ready", grp="external", owner_id=11),
    )

    assert read(con) == CardRows()


def test_healing_is_parted_between_what_was_given_back_and_what_a_shield_took(
    con: Connection,
) -> None:
    put(
        con, "healing",
        healing(1, DIES - RUN_UP_MS - 1, 999), healing(2, DIES - 9_000, 40),
        healing(3, DIES - 100, 20), healing(4, DIES - 100, 5, "absorbed"),
        healing(5, DIES - 100, 888, target=12),
    )

    assert read(con).healed == (HealedFacts(fight_id=1, order=1, healed=60, shielded=5),)


def test_an_external_is_read_with_who_could_give_it(con: Connection) -> None:
    put(con, "death_defensives", external("cooldown", seconds=12.5), external("ready", 13))
    put(
        con, "death_defensives",
        state(1, 11, DIES, "Ice Block", "ready", owner_id=11, ability_id=45438),
    )

    assert read(con).externals == (
        ExternalFacts(
            fight_id=1, order=1, ability_id=33206, ability="Pain Suppression", state="ready",
            seconds=None, owner="Bríala", owner_server="Hyjal", owner_dead=False,
        ),
        ExternalFacts(
            fight_id=1, order=1, ability_id=33206, ability="Pain Suppression",
            state="cooldown", seconds=12.5, owner="Stonewake", owner_server="Hyjal",
            owner_dead=False,
        ),
    )


@pytest.mark.parametrize(
    ("deaths", "casts", "is_dead"),
    [
        ([died(1, DIES - 5_000, 12)], [], True),
        # Cast before they fell, begun but not cast since, or cast by another: still dead.
        ([died(1, DIES - 5_000, 12)], [cast(1, DIES - 5_000, 12)], True),
        ([died(1, DIES - 5_000, 12)], [cast(1, DIES - 1_000, 12, "begincast")], True),
        ([died(1, DIES - 5_000, 12)], [cast(1, DIES - 1_000, 13)], True),
        ([died(1, DIES - 5_000, 12)], [cast(1, DIES + 1, 12)], True),
        # Back up, then dead again.
        ([died(1, DIES - 9_000, 12), died(2, DIES - 2_000, 12)], [cast(1, DIES - 5_000, 12)], True),
        ([died(1, DIES - 5_000, 12)], [cast(1, DIES, 12)], False),
        # Falling at the same instant, or later, they could still have pressed it.
        ([died(1, DIES, 12)], [], False),
        ([died(1, DIES + 1, 12)], [], False),
        ([died(1, DIES - 5_000, 13)], [], False),
    ],
)
def test_an_owner_is_dead_who_fell_earlier_and_has_cast_nothing_since(
    con: Connection, deaths: list[Row], casts: list[Row], is_dead: bool
) -> None:
    put(con, "death_defensives", external("ready"))
    put(con, "deaths", *deaths)
    put(con, "casts", *casts)

    assert [each.owner_dead for each in read(con).externals] == [is_dead]


def test_the_defensives_the_deaths_name_come_with_their_art(con: Connection) -> None:
    put(con, "abilities", {**ability(45438, "Ice Block"), "icon": None})
    put(
        con, "death_defensives",
        external("ready"), state(1, 11, DIES, "Ice Block", "ready", ability_id=45438),
        state(1, 11, DIES, "healthstone", "ready", grp="consumable"),
    )

    assert read(con).icons == {33206: "spell_x.jpg"}


def test_the_rows_name_the_encounter_s_pulls_alone(con: Connection) -> None:
    put(con, "damage_taken", stated(1, DIES, 300, 0))

    assert len(read_card_rows(con, "encounter_id = ?", [ENCOUNTER]).hits) == 1
    assert read_card_rows(con, "encounter_id = ?", [ENCOUNTER + 1]) == CardRows()
````

Modify `tests/lab/test_death_tools.py`:

````diff
--- a/tests/lab/test_death_tools.py
+++ b/tests/lab/test_death_tools.py
@@ -153,10 +153,11 @@ def test_consumables_are_judged_only_where_the_log_shows_one_drunk() -> None:
 
     assert table.rows == (
         ConsumableRow(
-            player="Emberkin", deaths=3, ready=1, drunk=1, cooldown=1,
+            player="Emberkin", server="Hyjal", deaths=3, ready=1, drunk=1, cooldown=1,
             named=(NamedTool(ability_id=5, ability=BLOCK, deaths=1),),
         ),
     )
+    assert [row.server for row in table.rows] == ["Hyjal"]
     assert (table.deaths, table.unsaid) == (5, 2)
 
 
````

Modify `tests/lab/test_night_read.py`:

````diff
--- a/tests/lab/test_night_read.py
+++ b/tests/lab/test_night_read.py
@@ -20,6 +20,7 @@ from tests.lab.rows import (
     reach,
     state,
     taken,
+    window,
 )
 from tests.lab.test_night_page import flat, tip_text
 from wowperf.adapters.config.toml import load_defensives
@@ -70,7 +71,7 @@ def a_night(con: Connection) -> None:
     )
     put(
         con, "death_defensives",
-        state(1, 11, 30_000, "Ice Block", "ready", ability_id=45438),
+        state(1, 11, 30_000, "Ice Block", "ready", ability_id=45438, seconds=3.5),
         state(5, 11, 20_000, "Ice Block", "ready", ability_id=45438),
     )
 
@@ -120,10 +121,23 @@ def test_the_night_reads_our_pulls_of_the_boss_at_its_first_difficulty(con: Conn
     assert [(p.player, p.ability, p.ready) for p in rows.pooled] == [("Emberkin", "Ice Block", 1)]
     assert [t.model_dump() for t in rows.tools] == [
         {"fight_id": 1, "order": 1, "group": "own", "ability_id": 45438, "ability": "Ice Block",
-         "state": "ready"}
+         "state": "ready", "seconds": 3.5}
     ]
 
 
+def test_each_death_is_read_with_its_phase_and_each_phase_with_its_name(con: Connection) -> None:
+    a_night(con)
+    put(con, "pull_reach", reach(1, "lost", 41_000), reach(2, "kill", 240_000))
+    put(
+        con, "phase_windows",
+        window(1, 1, 1, 35_000, 240_000), window(2, 1, 2, 0, 240_000),
+    )
+    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))
+
+    assert [(d.fight_id, d.order, d.phase_id) for d in rows.deaths] == [(1, 1, None), (1, 2, 1)]
+    assert rows.phases == {1: "P1", 2: "P2"}
+
+
 def test_a_death_is_read_with_the_time_it_took_and_the_hits_that_took_it(
     con: Connection,
 ) -> None:
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_card_rows.py \
  tests/lab/test_death_tools.py \
  tests/lab/test_night_read.py
```

Expected, as observed file by file:

- `tests/lab/test_card_rows.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.card_rows'`
- `tests/lab/test_death_tools.py`: 1 failed, 24 passed, first with `AttributeError: 'ConsumableRow' object has no attribute 'server'`. Failing: `test_consumables_are_judged_only_where_the_log_shows_one_drunk`
- `tests/lab/test_night_read.py`: 2 failed, 19 passed, first with an assertion on what is read or drawn. Failing: `test_each_death_is_read_with_its_phase_and_each_phase_with_its_name`, `test_the_night_reads_our_pulls_of_the_boss_at_its_first_difficulty`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/card_rows.py`:

````python
# ABOUTME: Reads what a death card shows, for each counted death of one night: the hits and the
# ABOUTME: healing of its last seconds, and what the other players could give at that moment.

from collections.abc import Sequence

from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
from wowperf.domain.base import Frozen
from wowperf.lab.database import Connection, records
from wowperf.lab.views import TOOK_SOMETHING

RUN_UP_MS = round(1000 * RUN_UP_SECONDS)
"""How far back a card goes: the core's run-up, which is also how far the healing a dying player
received is stored."""


class HitFacts(Frozen):
    """A hit on a player in the last seconds before their death `order` of the pull, `ago_ms`
    before it. `took` is the health and the shields it took, and `lost` the health alone. `life`
    is what was left after it, None with `max_life` where the log does not state the player's."""

    fight_id: int
    order: int
    ago_ms: int
    ability_id: int
    ability: str | None
    took: int
    lost: int
    life: int | None
    max_life: int | None


class HealedFacts(Frozen):
    """What a player received in the last seconds before their death: health given back, and
    damage a shield took for them."""

    fight_id: int
    order: int
    healed: int
    shielded: int


class ExternalFacts(Frozen):
    """The state, at a counted death, of a defensive another player could give. `owner_dead` is
    whether that player had died earlier in the pull and had cast nothing since."""

    fight_id: int
    order: int
    ability_id: int | None
    ability: str
    state: str
    seconds: float | None
    owner: str
    owner_server: str | None
    owner_dead: bool


class CardRows(Frozen):
    """What the cards read beside the night's own rows. `icons` holds the art of each defensive
    the deaths name, by ability id."""

    hits: tuple[HitFacts, ...] = ()
    healed: tuple[HealedFacts, ...] = ()
    externals: tuple[ExternalFacts, ...] = ()
    icons: dict[int, str] = {}


NO_CARD_ROWS = CardRows()

LAST_SECONDS = f"BETWEEN greatest(d.ts - {RUN_UP_MS}, coalesce(d.previous_ts + 1, 0)) AND d.ts"
"""The moments a card of the death `d` covers: a player brought back a few seconds before dying
again is read over their last life alone, as `death_speed` reads it."""


def _counted(scope_sql: str) -> str:
    """The counted deaths of the pulls `scope_sql` keeps, each with its player's previous one."""
    return f"""
counted AS (
  SELECT * FROM (
    SELECT k.report_code, k.fight_id, k.actor_id, k.ts, k.death_order, k.before_loss,
           lag(k.ts) OVER (
             PARTITION BY k.report_code, k.fight_id, k.actor_id ORDER BY k.ts
           ) AS previous_ts
    FROM (SELECT * FROM fights WHERE {scope_sql}) f
    JOIN death_kinds k ON k.report_code = f.report_code AND k.fight_id = f.fight_id
  )
  WHERE before_loss
)"""


def _read_hits(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[HitFacts, ...]:
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)}
SELECT d.fight_id, d.death_order AS "order", d.ts - t.ts AS ago_ms, t.ability_id,
       a.name AS ability, coalesce(t.amount, 0) + coalesce(t.absorbed, 0) AS took,
       coalesce(t.amount, 0) AS lost,
       CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0 THEN t.hit_points END AS life,
       CASE WHEN t.resource_actor = 2 AND t.hit_points IS NOT NULL AND t.max_hit_points > 0
            THEN t.max_hit_points END AS max_life
FROM counted d
JOIN damage_taken t
  ON t.report_code = d.report_code AND t.fight_id = d.fight_id AND t.target_id = d.actor_id
 AND t.ts {LAST_SECONDS}
 AND {TOOK_SOMETHING}
LEFT JOIN abilities a ON a.report_code = t.report_code AND a.ability_id = t.ability_id
ORDER BY d.fight_id, d.death_order, t.ts, t.seq
""",
        scope,
    )
    return tuple(HitFacts(**row) for row in rows)


def _read_healed(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[HealedFacts, ...]:
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)}
SELECT d.fight_id, d.death_order AS "order",
       coalesce(sum(h.amount) FILTER (WHERE h.event_type = 'heal'), 0)::BIGINT AS healed,
       coalesce(sum(h.amount) FILTER (WHERE h.event_type = 'absorbed'), 0)::BIGINT AS shielded
FROM counted d
JOIN healing h
  ON h.report_code = d.report_code AND h.fight_id = d.fight_id AND h.target_id = d.actor_id
 AND h.ts {LAST_SECONDS}
GROUP BY d.fight_id, d.death_order
ORDER BY d.fight_id, d.death_order
""",
        scope,
    )
    return tuple(HealedFacts(**row) for row in rows)


def _read_externals(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[ExternalFacts, ...]:
    """`dead` holds the owners who had died earlier in the pull: `fallen` is their last death
    before the one judged, and one who has cast since was brought back."""
    rows = records(
        con,
        f"""
WITH {_counted(scope_sql)},
given AS (
  SELECT d.report_code, d.fight_id, d.death_order, d.ts, x.owner_id, x.ability_id, x.name,
         x.state, x.seconds
  FROM counted d
  JOIN death_defensives x
    ON x.report_code = d.report_code AND x.fight_id = d.fight_id
   AND x.actor_id = d.actor_id AND x.ts = d.ts
  WHERE x.grp = 'external'
),
fallen AS (
  SELECT g.report_code, g.fight_id, g.ts, g.owner_id, max(k.ts) AS died_ts
  FROM (SELECT DISTINCT report_code, fight_id, ts, owner_id FROM given) g
  JOIN deaths k
    ON k.report_code = g.report_code AND k.fight_id = g.fight_id
   AND k.target_id = g.owner_id AND k.ts < g.ts
  GROUP BY g.report_code, g.fight_id, g.ts, g.owner_id
),
dead AS (
  SELECT l.report_code, l.fight_id, l.ts, l.owner_id
  FROM fallen l
  ANTI JOIN casts c
    ON c.report_code = l.report_code AND c.fight_id = l.fight_id AND c.source_id = l.owner_id
   AND c.event_type = 'cast' AND c.ts > l.died_ts AND c.ts <= l.ts
)
SELECT g.fight_id, g.death_order AS "order", g.ability_id, g.name AS ability, g.state,
       g.seconds, p.name AS owner, p.server AS owner_server, l.ts IS NOT NULL AS owner_dead
FROM given g
JOIN players p
  ON p.report_code = g.report_code AND p.fight_id = g.fight_id AND p.actor_id = g.owner_id
LEFT JOIN dead l
  ON l.report_code = g.report_code AND l.fight_id = g.fight_id AND l.ts = g.ts
 AND l.owner_id = g.owner_id
ORDER BY g.fight_id, g.death_order, g.name, g.ability_id, p.name, p.server, g.owner_id
""",
        scope,
    )
    return tuple(ExternalFacts(**row) for row in rows)


def read_card_rows(con: Connection, scope_sql: str, scope: Sequence[object]) -> CardRows:
    """The rows of the counted deaths of the pulls `scope_sql` keeps, in the order of the deaths
    and, for the hits, of time."""
    icons = con.execute(
        f"""
SELECT DISTINCT a.ability_id, a.icon
FROM (SELECT DISTINCT report_code FROM fights WHERE {scope_sql}) f
JOIN abilities a ON a.report_code = f.report_code
WHERE a.icon IS NOT NULL AND a.ability_id IN (SELECT ability_id FROM death_defensives)
ORDER BY a.ability_id
""",
        list(scope),
    ).fetchall()
    return CardRows(
        hits=_read_hits(con, scope_sql, scope),
        healed=_read_healed(con, scope_sql, scope),
        externals=_read_externals(con, scope_sql, scope),
        icons={int(ability_id): str(icon) for ability_id, icon in icons},
    )
````

Modify `src/wowperf/lab/death_tools.py`:

````diff
--- a/src/wowperf/lab/death_tools.py
+++ b/src/wowperf/lab/death_tools.py
@@ -73,6 +73,7 @@ class ConsumableRow(Frozen):
     column. `named` are those that were ready."""
 
     player: str
+    server: str | None
     deaths: int
     ready: int
     drunk: int
@@ -172,7 +173,7 @@ def defensive_table(deaths: Sequence[DeathTools]) -> DefensiveTable:
     )
 
 
-def _consumable_row(player: str, deaths: Sequence[DeathTools]) -> ConsumableRow:
+def _consumable_row(player: Player, deaths: Sequence[DeathTools]) -> ConsumableRow:
     columns = Counter(
         next(
             state for state in (READY, PRESSED, COOLDOWN)
@@ -180,9 +181,10 @@ def _consumable_row(player: str, deaths: Sequence[DeathTools]) -> ConsumableRow:
         )
         for death in deaths
     )
+    name, server = player
     return ConsumableRow(
-        player=player, deaths=len(deaths), ready=columns[READY], drunk=columns[PRESSED],
-        cooldown=columns[COOLDOWN],
+        player=name, server=server, deaths=len(deaths), ready=columns[READY],
+        drunk=columns[PRESSED], cooldown=columns[COOLDOWN],
         named=_named(
             tool for death in deaths for tool in death.tools if tool.state == READY
         ),
@@ -198,12 +200,9 @@ def consumable_table(deaths: Sequence[DeathTools]) -> ConsumableTable:
         if any(tool.state in (READY, PRESSED, COOLDOWN) for tool in death.tools)
     ]
     rows = sorted(
-        (
-            (_consumable_row(name, found), server or "")
-            for (name, server), found in by_player(said).items()
-        ),
-        key=lambda pair: (-pair[0].ready, -pair[0].deaths, pair[0].player, pair[1]),
+        (_consumable_row(player, found) for player, found in by_player(said).items()),
+        key=lambda row: (-row.ready, -row.deaths, row.player, row.server or ""),
     )
     return ConsumableTable(
-        rows=tuple(row for row, _ in rows), deaths=len(deaths), unsaid=len(deaths) - len(said)
+        rows=tuple(rows), deaths=len(deaths), unsaid=len(deaths) - len(said)
     )
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -9,7 +9,9 @@ import duckdb
 
 from wowperf.adapters.config.toml import load_defensives, load_externals
 from wowperf.domain.season import Defensives, Externals
+from wowperf.lab.base_measures import PhaseFacts, phase_names
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
+from wowperf.lab.card_rows import read_card_rows
 from wowperf.lab.contact_rows import read_contacts
 from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.database import Connection, records
@@ -104,15 +106,28 @@ def _read_pulls(con: Connection, scope: Sequence[object]) -> tuple[PullFacts, ..
 def _read_deaths(con: Connection, scope: Sequence[object]) -> tuple[DeathFacts, ...]:
     rows = records(
         con,
-        'SELECT fight_id, death_order AS "order", at_ms, is_loss, kind, name AS player, '
+        'SELECT fight_id, death_order AS "order", d.at_ms, is_loss, kind, name AS player, '
         "server, class_name, spec, ability_name AS ability, killing_ability_id AS ability_id, "
-        "max_hit_points, killing_hit, window_damage, took_ms, hits "
-        f"FROM death_detail WHERE {OURS} AND before_loss ORDER BY fight_id, death_order",
+        "max_hit_points, killing_hit, window_damage, took_ms, hits, p.phase_id "
+        "FROM death_detail d LEFT JOIN phase_deaths p "
+        "USING (report_code, fight_id, side, encounter_id, difficulty, death_order) "
+        f"WHERE {OURS} AND before_loss ORDER BY fight_id, death_order",
         scope,
     )
     return tuple(DeathFacts(**row) for row in rows)
 
 
+def _read_phases(con: Connection, encounter_id: int, difficulty: int) -> dict[int, str]:
+    """Each phase of the boss as the raid calls it, over every pull of it the database holds."""
+    rows = records(
+        con,
+        f"SELECT {', '.join(PhaseFacts.model_fields)} FROM phase_time "
+        "WHERE encounter_id = ? AND difficulty = ? AND phase_id IS NOT NULL",
+        [encounter_id, difficulty],
+    )
+    return phase_names(PhaseFacts(**row) for row in rows)
+
+
 def read_key_figures(
     con: Connection, report_code: str, encounter_id: int, difficulty: int
 ) -> KeyFigures:
@@ -152,7 +167,7 @@ def read_night(
     tools = records(
         con,
         'SELECT fight_id, death_order AS "order", t.grp AS "group", t.ability_id, '
-        "t.name AS ability, t.state FROM death_detail d "
+        "t.name AS ability, t.state, t.seconds FROM death_detail d "
         "JOIN death_defensives t USING (report_code, fight_id, actor_id, ts) "
         f"WHERE {OURS} AND before_loss AND t.grp IN ('own', 'consumable') "
         "ORDER BY fight_id, death_order, t.grp, t.name, t.ability_id",
@@ -191,6 +206,8 @@ def read_night(
         base_defensives=base_defensives, defensive_sentences=defensive_sentences,
         removed=read_removed(con, report_code, report_start_ms, listed),
         blows=read_fatal_blows(con, OURS, scope),
+        cards=read_card_rows(con, OURS, scope),
+        phases=_read_phases(con, boss.encounter_id, difficulty),
     )
 
 
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -9,6 +9,7 @@ from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
 from wowperf.domain.base import Frozen
 from wowperf.domain.season import Defensives
 from wowperf.lab import mechanics
+from wowperf.lab.card_rows import NO_CARD_ROWS, CardRows
 from wowperf.lab.contacts_model import NO_CONTACTS, ContactsView
 from wowperf.lab.death_classes import (
     ClassCount,
@@ -67,7 +68,8 @@ class PullFacts(Frozen):
 
 
 class DeathFacts(Frozen):
-    """One death counted before its pull's loss, as the `death_detail` view reads it."""
+    """One death counted before its pull's loss, as the `death_detail` view reads it, and the
+    phase it came in, None where the log had none open."""
 
     fight_id: int
     order: int
@@ -85,6 +87,7 @@ class DeathFacts(Frozen):
     window_damage: int | None
     took_ms: int | None
     hits: int | None
+    phase_id: int | None = None
 
     @property
     def death_class(self) -> DeathClass:
@@ -93,7 +96,8 @@ class DeathFacts(Frozen):
 
 class ToolFacts(Frozen):
     """The state, at one counted death, of one of the player's own defensives, `group` "own",
-    or of one of their consumables, `group` "consumable"."""
+    or of one of their consumables, `group` "consumable". `seconds` goes with the state: since
+    when it was ready or pressed, or until it is back."""
 
     fight_id: int
     order: int
@@ -101,6 +105,7 @@ class ToolFacts(Frozen):
     ability_id: int | None
     ability: str
     state: str
+    seconds: float | None = None
 
 
 class PooledFacts(Frozen):
@@ -137,6 +142,9 @@ class NightRows(Frozen):
     `base_defensives` is the project's list, for the cooldowns the tooltips state, and
     `defensive_sentences` what the lab says of each defensive. `removed` is what our hits say
     each takes off, and `blows` the hits that killed.
+
+    `cards` is what the death cards read beside the rest, and `phases` the name of each phase the
+    boss's pulls went through, by its id.
     """
 
     report_code: str
@@ -157,6 +165,8 @@ class NightRows(Frozen):
     defensive_sentences: Glossary = NO_GLOSSARY
     removed: tuple[Removed, ...] = ()
     blows: tuple[FatalBlow, ...] = ()
+    cards: CardRows = NO_CARD_ROWS
+    phases: dict[int, str] = {}
 
 
 class Mark(Frozen):
@@ -198,7 +208,6 @@ class KillerRow(Frozen):
     width: float
     classes: tuple[ClassCount, ...]
 
-
 class Tick(Frozen):
     left: float
     clock: str
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,818 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/card_rows.py \
  src/wowperf/lab/death_tools.py \
  src/wowperf/lab/night.py \
  src/wowperf/lab/night_model.py \
  tests/lab/test_card_rows.py \
  tests/lab/test_death_tools.py \
  tests/lab/test_night_read.py
```

Commit message:

```
Read what each death card needs

A card shows the ten seconds before one death: the hits, the healing and
what the teammates could give are all in the lab's database already, so
no night is loaded again. An owner counts as dead when they fell earlier
in the pull and have cast nothing since.
```

### Task 2: Turn a night's deaths into cards

The pure half: the night's rows in, frozen cards out, with every figure written. A card's end is the
hits `death_speed` counts, so that it always agrees with the type of death the night page gives. The
view also carries what the page's links need: a key for each player, and the deaths behind each measure.

**Files:**
- Create: `src/wowperf/lab/cards.py`
- Modify: `src/wowperf/lab/night_model.py`
- Test: `tests/lab/card_nights.py`, `tests/lab/test_cards.py`

**Interfaces:**
- Consumes: Task 1's `CardRows`, `HitFacts`, `HealedFacts`, `ExternalFacts`, `NightRows.cards` and `NightRows.phases`; `night_model.build_night_page(rows, contacts) -> NightPage`, for its pulls, spells and defensives' tooltips
- Produces:
  - `night_model.killer_key(is_fall: bool, ability_id: int | None) -> str`: `"chute"`, `"sans-nom"`, or the ability's id
  - `cards.build_deaths(rows: NightRows, page: NightPage) -> DeathsView | None`, None on a night with no counted death
  - `cards.DeathsView`: `deaths`, `pulls: tuple[PullCards, ...]`, `players` and `phases: tuple[Choice, ...]`, `player_keys: dict[Player, str]`, `measured: dict[str, SameDeaths]` by the key of a `death.` measure
  - `cards.Card`, with `key` as `<pull>-<order>`, `phase_key`, `player_key`, `killer_key`, `curve`, `has_last`, `rows`, `small`, `each`, `own`, `given`, `rest`; `cards.CARD_RULES`
  - `tests/lab/card_nights.py`: `hit(...)`, `external(...)` and `RICH_CARDS`, which reaches every branch a card words

- [ ] **Step 1: Write the tests**

Create `tests/lab/card_nights.py`:

````python
# ABOUTME: Hits, healing and externals built by hand, for the tests of the death cards.
# ABOUTME: `RICH_CARDS` reaches every branch a card words, on the deaths of `rich_rows`.

from typing import Any

from wowperf.lab.card_rows import CardRows, ExternalFacts, HealedFacts, HitFacts

LIFE = 1_000_000
"""The life `death_facts` gives a player: ten thousand is a hundredth of it."""

IRONBARK = 102342


def hit(
    ago_ms: int, took: int, left: int | None, ability_id: int = 900, **changes: Any
) -> HitFacts:
    """A hit before the first death of pull 1. `took`, all of it health, and the life `left` are
    in hundredths of a life; `changes` are the fields' own units."""
    values: dict[str, Any] = {
        "fight_id": 1, "order": 1, "ago_ms": ago_ms, "ability_id": ability_id,
        "ability": f"Bolt {ability_id}", "took": took * LIFE // 100, "lost": took * LIFE // 100,
        "life": None if left is None else left * LIFE // 100,
        "max_life": None if left is None else LIFE, **changes,
    }
    return HitFacts(**values)


def external(
    state: str, owner: str = "Stonewake", *, dead: bool = False, seconds: float | None = None,
    **changes: Any,
) -> ExternalFacts:
    """An Ironbark `owner` could give at the first death of pull 1."""
    values: dict[str, Any] = {
        "fight_id": 1, "order": 1, "ability_id": IRONBARK, "ability": "Ironbark", "state": state,
        "seconds": seconds, "owner": owner, "owner_server": "Hyjal", "owner_dead": dead,
        **changes,
    }
    return ExternalFacts(**values)


SMALL = hit(5_000, 0, None, 902).model_copy(update={"took": LIFE // 200})
"""A shield took it all, and half a hundredth of a life."""

RICH_CARDS = CardRows(
    hits=(
        # A burst: a curve with an icon, its end shaded, an unnamed ability and a small one.
        hit(9_400, 20, 80, 901, ability=None), SMALL,
        hit(300, 5, 60), hit(200, 10, 50), hit(100, 20, 30), hit(0, 30, 0, ability="Venom Bolt"),
        # An attrition read once: no curve. The third death of the pull has no hit at all.
        hit(4_000, 40, None, order=2), hit(0, 60, 0, order=2),
        # A one-shot, then a lethal mechanic whose life the log never states.
        hit(1_000, 5, 95, 901, order=4), hit(0, 95, 0, order=4),
        hit(0, 100, None, fight_id=3),
        # A death that has no life to set its one hit against, and a fall that has.
        hit(0, 10, None, 901, fight_id=4), hit(2_000, 30, 70, 901, fight_id=5),
        hit(1_000, 30, 40, 901, fight_id=5),
    ),
    healed=(HealedFacts(fight_id=1, order=1, healed=50_000, shielded=310_000),),
    externals=(
        external("ready"), external("ready", "Bríala"), external("pressed", "Emberkin", seconds=2),
        external("unseen", ability="Life Cocoon", ability_id=116849),
        external("cooldown", "Bríala", seconds=20), external("ready", dead=True),
        external("unjudged"),
        external("cooldown", order=2, ability="Life Cocoon", ability_id=116849, seconds=61),
        external("ready", order=4, dead=True), external("unjudged", fight_id=3),
    ),
    icons={IRONBARK: "spell_druid_ironbark.jpg"},
)
"""Each death takes one of the three shapes of the line that counts the rest, or has none."""
````

Create `tests/lab/test_cards.py`:

````python
# ABOUTME: The night's death cards: the life curve, what took it, the end, and what was left.
# ABOUTME: Facts in, frozen cards out; every figure and every order a card shows is tested here.

from collections.abc import Sequence
from typing import Any

import pytest

from tests.lab.card_nights import LIFE, external, hit
from tests.lab.test_night_model import death_facts, night_rows, pooled, pull_facts, tool
from wowperf.lab.card_rows import CardRows, HealedFacts, HitFacts
from wowperf.lab.cards import (
    ICON_LIFT_PX,
    LISTED_PERCENT,
    MARKED_PERCENT,
    Card,
    Choice,
    CurveMark,
    DeathsView,
    HitRow,
    Rest,
    SameDeaths,
    build_deaths,
    percent,
)
from wowperf.lab.death_classes import DeathClass
from wowperf.lab.falls import LabKind
from wowperf.lab.night_model import DeathFacts, NightRows, ToolFacts, build_night_page
from wowperf.lab.spell_facts import SpellFacts

BOLT = SpellFacts(
    ability_id=900, icon="spell_x.jpg", casters=(), over_time=False, share=None, high_share=None
)


def built(rows: NightRows) -> DeathsView:
    view = build_deaths(rows, build_night_page(rows))
    assert view is not None
    return view


def card_of(
    *hits: HitFacts,
    death: DeathFacts | None = None,
    tools: Sequence[ToolFacts] = (),
    more: Sequence[DeathFacts] = (),
    **cards: Any,
) -> Card:
    """The first card of a night whose first death took `hits`."""
    rows = night_rows(deaths=[death or death_facts(1, 1, 30), *more], tools=tools)
    view = built(rows.model_copy(update={
        "cards": CardRows(hits=hits, **cards), "spells": (BOLT,), "phases": {1: "P1", 2: "P2"},
    }))
    return view.pulls[0].cards[0]


def burst(hits: int, took_ms: int = 300) -> DeathFacts:
    return death_facts(1, 1, 30, speed=(took_ms, hits))


@pytest.mark.parametrize(
    ("value", "text"),
    [(0, "0"), (0.02, "moins de 1"), (0.99, "moins de 1"), (1, "1"), (33.6, "34")],
)
def test_a_share_of_a_life_is_whole_and_a_small_one_is_not_none(value: float, text: str) -> None:
    assert percent(value) == text


def test_a_night_nobody_died_on_has_no_deaths_to_show() -> None:
    rows = night_rows(pulls=[pull_facts(1, start_s=1_000, length_s=300)])

    assert build_deaths(rows, build_night_page(rows)) is None


def test_the_cards_come_by_pull_as_the_page_numbers_them_then_by_death() -> None:
    rows = night_rows(
        pulls=[
            pull_facts(7, start_s=3_000, length_s=300, kill=True),
            pull_facts(9, start_s=1_000, length_s=240, boss=12.34),
            pull_facts(8, start_s=2_000, length_s=60),
        ],
        deaths=[death_facts(9, 2, 41), death_facts(9, 1, 30), death_facts(7, 1, 150)],
    )
    view = built(rows)

    assert view.deaths == 3
    assert [(pull.attempt, pull.duration, pull.kill, pull.boss_percent) for pull in view.pulls] == [
        (1, "4:00", False, "12,3"), (3, "5:00", True, None)
    ]
    assert [[(card.key, card.order, card.clock) for card in pull.cards] for pull in view.pulls] == [
        [("1-1", 1, "0:30"), ("1-2", 2, "0:41")], [("3-1", 1, "2:30")]
    ]


def test_the_curve_has_two_points_a_hit_what_it_found_and_what_it_left() -> None:
    curve = card_of(hit(10_000, 5, 95), hit(5_000, 40, 40), hit(0, 40, 0)).curve

    assert curve is not None
    assert curve.line == "0,0 0,5 50,20 50,60 100,60 100,100"
    assert curve.area == f"0,100 {curve.line} 100,100"


def test_the_curve_stops_at_the_last_life_the_log_states() -> None:
    curve = card_of(hit(8_000, 10, 90), hit(4_000, 10, 80), hit(0, 20, None)).curve

    assert curve is not None
    assert curve.line == "20,0 20,10 60,10 60,20"
    assert curve.area.endswith(" 60,100")


def test_a_life_above_its_maximum_is_drawn_at_the_maximum() -> None:
    curve = card_of(hit(1_000, 10, 130), hit(0, 60, 70)).curve

    assert curve is not None
    assert curve.line == "90,0 90,0 100,0 100,30"


def test_one_reading_makes_no_curve() -> None:
    assert card_of(hit(1_000, 10, None), hit(0, 60, 0)).curve is None


def test_a_heavy_hit_carries_its_icon_and_close_ones_are_lifted() -> None:
    heavy = MARKED_PERCENT
    curve = card_of(
        hit(9_000, heavy - 1, 92), hit(3_000, heavy, 80), hit(2_900, heavy, 72),
        hit(2_800, heavy, 64), hit(2_700, heavy, 56), hit(2_600, heavy, 48),
        hit(1_000, heavy, 40, ability_id=901), hit(0, 40, 0),
    ).curve

    assert curve is not None
    assert [(mark.left, mark.lift) for mark in curve.marks] == [
        (70, 0), (71, ICON_LIFT_PX), (72, 2 * ICON_LIFT_PX), (73, 3 * ICON_LIFT_PX),
        (74, 3 * ICON_LIFT_PX), (100, 0),
    ]
    assert curve.marks[-1] == CurveMark(
        left=100, top=60, lift=0, ability_id=900,
        icon="https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg",
    )


@pytest.mark.parametrize(
    ("death", "left"),
    [
        (burst(2, took_ms=2_500), 75),
        (burst(2, took_ms=14_000), 0),
        (burst(1, took_ms=0), None),
        (death_facts(1, 1, 30, LabKind.ONE_SHOT), None),
        (death_facts(1, 1, 30, LabKind.UNJUDGED), None),
    ],
)
def test_the_end_is_shaded_over_the_time_it_took(death: DeathFacts, left: float | None) -> None:
    curve = card_of(hit(4_000, 10, 90), hit(0, 90, 0), death=death).curve

    assert curve is not None
    assert curve.fall_left == left


def test_each_ability_has_a_row_the_one_that_took_the_end_first() -> None:
    card = card_of(
        hit(9_000, 50, 50, 901), hit(8_000, 30, 60, 901), hit(400, 20, 40, 902),
        hit(100, 25, 15, 900), hit(0, 15, 0, 901),
        death=burst(3),
    )

    assert card.has_last
    assert card.rows == (
        HitRow(ability="Bolt 900", ability_id=900, hits=1, biggest="25", taken="25",
               width=26.3, last="25"),
        HitRow(ability="Bolt 902", ability_id=902, hits=1, biggest="20", taken="20",
               width=21.1, last="20"),
        HitRow(ability="Bolt 901", ability_id=901, hits=3, biggest="50", taken="95",
               width=100, last="15"),
    )


def test_abilities_with_no_part_in_the_end_come_by_what_they_took() -> None:
    card = card_of(
        hit(9_000, 10, 90, 901), hit(8_000, 30, 60, 902), hit(7_000, 10, 50, 903),
        hit(0, 50, 0), death=burst(1, took_ms=0),
    )

    assert [(row.ability_id, row.last) for row in card.rows] == [
        (900, "50"), (902, None), (901, None), (903, None)
    ]


@pytest.mark.parametrize("kind", [LabKind.ONE_SHOT, LabKind.SCRIPTED])
def test_the_end_of_a_death_in_one_blow_is_its_last_blow_alone(kind: LabKind) -> None:
    card = card_of(
        hit(2_000, 30, 70), hit(500, 40, 30), hit(0, 10, 20, 901),
        death=death_facts(1, 1, 30, kind),
    )

    assert [(row.ability_id, row.last) for row in card.rows] == [(900, "40"), (901, None)]


@pytest.mark.parametrize("kind", [LabKind.FALL, LabKind.UNJUDGED])
def test_a_death_whose_end_is_not_known_has_no_such_column(kind: LabKind) -> None:
    card = card_of(hit(500, 40, 60), death=death_facts(1, 1, 30, kind, ability=None))

    assert not card.has_last
    assert [row.last for row in card.rows] == [None]


def test_a_blow_the_log_does_not_hold_leaves_the_end_unknown() -> None:
    card = card_of(hit(500, 40, 60, 901), death=death_facts(1, 1, 30, LabKind.ONE_SHOT))

    assert not card.has_last


def test_an_end_longer_than_the_card_is_all_of_its_hits() -> None:
    card = card_of(hit(9_000, 40, 60), hit(0, 60, 0, 901), death=burst(5, took_ms=12_000))

    assert [row.last for row in card.rows] == ["60", "40"]


def test_a_shield_s_share_counts_and_small_abilities_are_counted_apart() -> None:
    small = {"took": LIFE * LISTED_PERCENT // 100 - 1}
    card = card_of(
        hit(900, 1, 99, 901), hit(800, 0, 99, 902).model_copy(update=small),
        hit(700, 0, 99, 903).model_copy(update=small),
        hit(0, 30, 0).model_copy(update={"took": 500_000}),
    )

    assert [(row.ability_id, row.taken) for row in card.rows] == [(900, "50"), (901, "1")]
    assert card.small == 2


def test_a_life_the_death_does_not_carry_is_the_highest_the_hits_state() -> None:
    card = card_of(
        hit(900, 20, 80), hit(0, 80, 0, max_life=2 * LIFE),
        death=death_facts(1, 1, 30, life=None),
    )

    assert (card.taken, card.rows[0].taken) == ("50", "50")


def test_with_no_life_at_all_nothing_is_set_against_one() -> None:
    card = card_of(hit(0, 80, None), death=death_facts(1, 1, 30, life=None))

    assert (card.taken, card.healed, card.shielded) == (None, None, None)
    assert (card.rows, card.each, card.first_life, card.curve) == ((), (), None, None)


def test_the_sentence_gives_the_first_life_at_its_own_moment_and_the_balance() -> None:
    card = card_of(
        hit(9_800, 5, None), hit(9_400, 20, 60), hit(0, 65, 0),
        healed=(HealedFacts(fight_id=1, order=1, healed=52_000, shielded=310_000),),
    )

    assert (card.first_life, card.first_at) == ("80", "9,4")
    assert (card.taken, card.healed, card.shielded) == ("90", "5", "31")


def test_a_death_nothing_healed_says_none() -> None:
    card = card_of(hit(0, 65, 0))

    assert (card.healed, card.shielded) == ("0", "0")


@pytest.mark.parametrize(
    ("last", "fatal"),
    [
        (hit(0, 12, 0), "12"),
        (hit(0, 0, 0, lost=2_000), "moins de 1"),
        (hit(0, 12, 0, 901), None),
        (hit(0, 12, 3), None),
        (hit(0, 12, None), None),
    ],
)
def test_the_fatal_blow_is_said_only_where_the_log_shows_it_take_the_rest(
    last: HitFacts, fatal: str | None
) -> None:
    assert card_of(hit(500, 40, 60), last).fatal == fatal


def test_each_hit_is_listed_with_the_life_it_left() -> None:
    card = card_of(hit(1_240, 12, 88), hit(0, 3, None, 901))

    assert [(each.before, each.ability_id, each.taken, each.life) for each in card.each] == [
        ("1,2", 900, "12,0", "88"), ("0,0", 901, "3,0", None)
    ]


def test_the_player_s_defensives_come_by_state_with_their_seconds() -> None:
    card = card_of(tools=[
        tool(1, 1, "Ice Block", "cooldown").model_copy(update={"seconds": 61.0}),
        tool(1, 1, "Mirror Image", "faded").model_copy(update={"seconds": 2.5}),
        tool(1, 1, "Alter Time", "ready"),
        tool(1, 1, "healthstone", "pressed", group="consumable").model_copy(
            update={"seconds": 3.0}
        ),
    ])

    assert [
        (line.state, [(each.ability, each.seconds, each.owner) for each in line.tools])
        for line in card.own
    ] == [
        ("ready", [("Alter Time", None, None)]),
        ("faded", [("Mirror Image", "2,5 s", None)]),
        ("pressed", [("healthstone", "3,0 s", None)]),
        ("cooldown", [("Ice Block", "1 min 01", None)]),
    ]
    assert [line.tools[0].tip_id is None for line in card.own] == [False, False, True, False]


def test_a_defensive_never_seen_at_any_of_the_player_s_deaths_is_left_out() -> None:
    card = card_of(
        tools=[
            tool(1, 1, "Ice Block", "unseen"), tool(1, 2, "Ice Block", "ready"),
            tool(1, 1, "Mirror Image", "unseen"), tool(1, 2, "Mirror Image", "unseen"),
        ],
        more=[death_facts(1, 2, 90)],
    )

    assert [(line.state, [each.ability for each in line.tools]) for line in card.own] == [
        ("unseen", ["Ice Block"])
    ]


def test_what_the_others_could_give_is_named_with_its_owner_and_the_rest_counted() -> None:
    card = card_of(externals=(
        external("pressed", "Bríala", seconds=1.5), external("ready"), external("ready", "Bríala"),
        external("cooldown", seconds=30), external("unjudged"), external("unjudged", "Bríala"),
    ))

    assert [
        (line.state, [(each.ability, each.owner, each.seconds) for each in line.tools])
        for line in card.given
    ] == [
        ("ready", [("Ironbark", "Stonewake", None), ("Ironbark", "Bríala", None)]),
        ("pressed", [("Ironbark", "Bríala", "1,5 s")]),
    ]
    assert card.rest == Rest(cooldown=1, dead=0, unjudged=2)


def test_a_dead_owner_could_give_nothing_but_what_they_gave_is_said() -> None:
    card = card_of(externals=(
        external("ready", dead=True), external("cooldown", "Bríala", dead=True),
        external("pressed", "Emberkin", dead=True),
    ))

    assert [(line.state, len(line.tools)) for line in card.given] == [("pressed", 1)]
    assert card.rest == Rest(cooldown=0, dead=2, unjudged=0)


def test_an_external_its_owner_never_pressed_that_night_is_left_out() -> None:
    """One owner shares the other's name on another server, and never pressed theirs."""
    card = card_of(
        externals=(
            external("unseen"), external("unseen", owner_server="Dalaran"),
            external("unseen", "Bríala"), external("cooldown", order=2),
        ),
        more=[death_facts(1, 2, 90)],
    )

    assert [(line.state, [each.owner for each in line.tools]) for line in card.given] == [
        ("unseen", ["Stonewake"])
    ]
    assert card.rest == Rest(cooldown=0, dead=0, unjudged=0)


def test_a_death_says_its_phase_its_class_and_what_the_filters_read() -> None:
    card = card_of(death=death_facts(1, 1, 30).model_copy(update={"phase_id": 2}))

    assert (card.phase, card.phase_key, card.killer_key, card.player_key) == (
        "P2", "2", "900", "1"
    )
    assert (card.death_class, card.spec) == (DeathClass.UNDER_ONE, "Frost")


def test_the_choices_are_the_players_and_phases_of_the_deaths() -> None:
    first, second = death_facts(1, 1, 30), death_facts(1, 2, 40, player="Bríala")
    rows = night_rows(deaths=[
        first.model_copy(update={"phase_id": 2}), second.model_copy(update={"phase_id": 1}),
        first.model_copy(update={"order": 3, "server": "Dalaran", "phase_id": 1}),
    ]).model_copy(update={"phases": {1: "P1", 2: "P2", 3: "intermission"}})
    view = built(rows)

    assert view.players == (
        Choice(key="1", label="Bríala"), Choice(key="2", label="Emberkin (Dalaran)"),
        Choice(key="3", label="Emberkin (Hyjal)"),
    )
    assert view.player_keys["Emberkin", "Hyjal"] == "3"
    assert view.phases == (Choice(key="1", label="P1"), Choice(key="2", label="P2"))
    assert view.measured == {
        "death.1.900": SameDeaths(deaths=2, phase="1"),
        "death.2.900": SameDeaths(deaths=1, phase="2"),
    }


def test_on_a_boss_that_names_no_phase_there_is_none_to_choose() -> None:
    view = built(night_rows(deaths=[
        death_facts(1, 1, 30), death_facts(1, 2, 40, ability=None),
    ]))

    assert view.phases == ()
    assert view.measured == {"death.900": SameDeaths(deaths=1, phase="")}


def test_the_page_s_own_defensives_name_the_tooltip_of_a_card() -> None:
    """The card opens the night page's tooltip, never one of its own."""
    rows = night_rows(
        deaths=[death_facts(1, 1, 30)], tools=[tool(1, 1, "Ice Block", "ready")],
        pooled_rows=[pooled("Emberkin", "Ice Block", ready=1)],
    )
    page = build_night_page(rows)
    view = build_deaths(rows, page)

    assert view is not None
    [line] = view.pulls[0].cards[0].own
    assert line.tools[0].tip_id in {tip.tip_id for tip in page.defensive_tips.values()}
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_cards.py
```

Expected, as observed file by file:

- `tests/lab/test_cards.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.cards'`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/cards.py`:

````python
# ABOUTME: One card for each counted death of a night: the life, what hit, what was left to press.
# ABOUTME: Pure: the night's rows in, frozen cards out, every figure written here and tested here.

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.analysis.recap import (
    COOLDOWN,
    FADED,
    HELD,
    PRESSED,
    READY,
    UNJUDGED,
    UNSEEN,
)
from wowperf.domain.base import Frozen
from wowperf.lab.base_measures import death_key
from wowperf.lab.card_rows import RUN_UP_MS, ExternalFacts, HealedFacts, HitFacts
from wowperf.lab.death_classes import DeathClass, DeathSpeed, death_speed
from wowperf.lab.death_tools import Player
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import clock, length_text, percent_text, tenths_text
from wowperf.lab.night_model import DeathFacts, NightPage, NightRows, ToolFacts, killer_key
from wowperf.lab.spell_facts import Spell

LISTED_PERCENT = 1
"""An ability that took less of a life than this over a card's seconds is counted, not listed."""

MARKED_PERCENT = 8
"""A hit that took at least this much of a life carries its ability's icon on the curve."""

ICON_WIDTH = 2.6
"""Two icons nearer than this, in percent of the curve's width, would cover each other."""

ICON_LIFT_PX = 24
MOST_LIFTS = 3
"""The later of the two is then drawn that much higher, and at most so many times."""

OWN_STATES = (READY, UNSEEN, HELD, FADED, PRESSED, COOLDOWN, UNJUDGED)
"""The lines of the player's own defensives, in the order a card draws them."""

GIVEN_STATES = (READY, UNSEEN, PRESSED)
"""Those of what the others could give. The other states are counted, and name no one."""


class CardRules(Frozen):
    """The lines the cards are drawn at, as the page states them."""

    listed_percent: int


CARD_RULES = CardRules(listed_percent=LISTED_PERCENT)


class CurveMark(Frozen):
    """A hit's icon on the curve, `lift` pixels above the life the hit found."""

    left: float
    top: float
    lift: int
    ability_id: int
    icon: str


class LifeCurve(Frozen):
    """The life over a card's seconds, in percent of the player's own at each reading, as the
    points of an SVG a hundred by a hundred: `line`, and the `area` under it. `fall_left` is
    where the last of the life starts to go, None where a single blow took it or none is known."""

    line: str
    area: str
    marks: tuple[CurveMark, ...]
    fall_left: float | None


class HitRow(Frozen):
    """What one ability did over a card's seconds, in percent of a life. `width` is how wide its
    bar is beside the widest. `last` is what it took of the last of the life: None where it had
    no part in it."""

    ability: str | None
    ability_id: int
    hits: int
    biggest: str
    taken: str
    width: float
    last: str | None


class EachHit(Frozen):
    """One hit: how long before the death, what it took and the life left after it, None where
    the log does not state the player's."""

    before: str
    ability: str | None
    ability_id: int
    taken: str
    life: str | None


class CardTool(Frozen):
    """A defensive or a consumable at a death. `tip_id` is the night page's own tooltip of it,
    None where it has none. `owner` is who could give it, None for the player's own. `seconds`
    goes with the state: since when it was ready or pressed, or until it is back."""

    ability: str
    icon: str | None
    tip_id: str | None
    owner: str | None
    seconds: str | None


class ToolLine(Frozen):
    state: str
    tools: tuple[CardTool, ...]


class Rest(Frozen):
    """What the others could not give, or could for all the log says, counted without names."""

    cooldown: int
    dead: int
    unjudged: int


class Card(Frozen):
    """One death. `key` is its pull's number on the page then its own, and its address in it.

    `first_life` and `first_at` are the first reading of the life and how long before the death
    it was, both None where the log states none. `fatal` is what the last blow took, None unless
    it is the ability the death names and leaves the player's stated life at none. `rows` and `each`
    are empty where the log gives no hit, or no life to set one against. `has_last` is whether the
    hits that took the last of the life are known, and `small` counts the abilities left out of
    `rows`."""

    key: str
    order: int
    clock: str
    phase_key: str
    phase: str | None
    death_class: DeathClass
    speed: DeathSpeed | None
    player: str
    player_key: str
    spec: str | None
    ability: str | None
    ability_id: int | None
    killer_key: str
    first_life: str | None
    first_at: str | None
    fatal: str | None
    taken: str | None
    healed: str | None
    shielded: str | None
    curve: LifeCurve | None
    has_last: bool
    rows: tuple[HitRow, ...]
    small: int
    each: tuple[EachHit, ...]
    own: tuple[ToolLine, ...]
    given: tuple[ToolLine, ...]
    rest: Rest


class PullCards(Frozen):
    """The cards of one pull, under its title."""

    attempt: int
    duration: str
    kill: bool
    boss_percent: str | None
    cards: tuple[Card, ...]


class Choice(Frozen):
    key: str
    label: str


class SameDeaths(Frozen):
    """How many deaths one ability made in one phase, `phase` the key of its choice, empty on a
    boss that names none."""

    deaths: int
    phase: str


class DeathsView(Frozen):
    """The night's second view: every counted death, one card each. `player_keys` finds a player
    of the night page among them, and `measured` the deaths behind the measure of an ability, by
    its key."""

    deaths: int
    pulls: tuple[PullCards, ...]
    players: tuple[Choice, ...]
    phases: tuple[Choice, ...]
    player_keys: dict[Player, str]
    measured: dict[str, SameDeaths]


def percent(value: float) -> str:
    """A share of a life, whole. One under a hundredth is not written as none."""
    return "moins de 1" if 0 < value < 1 else str(round(value))


def _last_hits(death: DeathFacts, hits: Sequence[HitFacts]) -> frozenset[int] | None:
    """Which of `hits` took the last of the life, by position: those the death's class counts,
    or the killing blow of a death judged on it alone. None where neither is known. `hits` are
    the ones `death_speed` counts back from, in its order."""
    if death.hits is not None:
        return frozenset(range(max(0, len(hits) - death.hits), len(hits)))
    if death.kind in (LabKind.ONE_SHOT, LabKind.SCRIPTED):
        blows = [at for at, hit in enumerate(hits) if hit.ability_id == death.ability_id]
        return frozenset(blows[-1:]) or None
    return None


def _left(ago_ms: int) -> float:
    return round(100 * (RUN_UP_MS - min(ago_ms, RUN_UP_MS)) / RUN_UP_MS, 2)


def _curve(
    death: DeathFacts, hits: Sequence[HitFacts], spells: Mapping[int, Spell]
) -> LifeCurve | None:
    """Two points for each hit that states the player's life: what it found and what it left. A
    life above its maximum is drawn at the maximum. None with fewer than two readings."""
    points: list[tuple[float, float]] = []
    marks: list[CurveMark] = []
    readings = 0
    for hit in hits:
        if hit.life is None or hit.max_life is None:
            continue
        readings += 1
        left = _left(hit.ago_ms)
        found = min(100.0, 100 * (hit.life + hit.lost) / hit.max_life)
        after = min(100.0, 100 * hit.life / hit.max_life)
        points += [(left, round(100 - found, 2)), (left, round(100 - after, 2))]
        spell = spells.get(hit.ability_id)
        if found - after < MARKED_PERCENT or spell is None or spell.icon is None:
            continue
        near = bool(marks) and left - marks[-1].left < ICON_WIDTH
        lift = min(marks[-1].lift + ICON_LIFT_PX, MOST_LIFTS * ICON_LIFT_PX) if near else 0
        marks.append(
            CurveMark(
                left=left, top=round(100 - found, 2), lift=lift, ability_id=hit.ability_id,
                icon=spell.icon,
            )
        )
    if readings < 2:
        return None
    line = " ".join(f"{left:g},{top:g}" for left, top in points)
    return LifeCurve(
        line=line,
        area=f"{points[0][0]:g},100 {line} {points[-1][0]:g},100",
        marks=tuple(marks),
        fall_left=None if not death.took_ms else _left(death.took_ms),
    )


def _rows(
    hits: Sequence[HitFacts], last: frozenset[int] | None, life: int
) -> tuple[tuple[HitRow, ...], int]:
    """One row for each ability, the one that took the most of the last of the life first, then
    by what each took over the card's seconds; and how many took too little to be listed."""
    found: dict[int, list[tuple[int, HitFacts]]] = {}
    for at, hit in enumerate(hits):
        found.setdefault(hit.ability_id, []).append((at, hit))
    totals = {ability: sum(hit.took for _, hit in each) for ability, each in found.items()}
    lasts = {
        ability: sum(hit.took for at, hit in each if at in (last or ()))
        for ability, each in found.items()
    }
    listed = [
        ability for ability in found if 100 * totals[ability] / life >= LISTED_PERCENT
    ]
    widest = max((totals[ability] for ability in listed), default=1)
    return tuple(
        HitRow(
            ability=found[ability][0][1].ability,
            ability_id=ability,
            hits=len(found[ability]),
            biggest=percent(100 * max(hit.took for _, hit in found[ability]) / life),
            taken=percent(100 * totals[ability] / life),
            width=round(100 * totals[ability] / widest, 1),
            last=percent(100 * lasts[ability] / life) if lasts[ability] else None,
        )
        for ability in sorted(
            listed, key=lambda ability: (-lasts[ability], -totals[ability], ability)
        )
    ), len(found) - len(listed)


def _seconds(state: str, seconds: float | None) -> str | None:
    if seconds is None:
        return None
    return length_text(seconds) if state == COOLDOWN else f"{percent_text(seconds)} s"


def _own_lines(
    death: DeathFacts, tools: Sequence[ToolFacts], page: NightPage, icons: CdnIcons
) -> tuple[ToolLine, ...]:
    """The player's defensives and consumables, by state. A defensive the night page leaves out,
    never pressed at any of their deaths, is left out here too."""
    found: dict[str, list[CardTool]] = {}
    for tool in tools:
        tip = page.defensive_tips.get(
            (death.player, death.server, tool.ability_id, tool.ability)
        )
        if tool.group == "own" and tip is None:
            continue
        found.setdefault(tool.state, []).append(
            CardTool(
                ability=tool.ability,
                icon=None if tool.ability_id is None else icons.url(tool.ability_id),
                tip_id=None if tip is None else tip.tip_id,
                owner=None,
                seconds=_seconds(tool.state, tool.seconds),
            )
        )
    return tuple(
        ToolLine(state=state, tools=tuple(found[state])) for state in OWN_STATES if state in found
    )


ExternalKey = tuple[str, str | None, int | None, str]
"""A defensive a player can give: their name and server, then the ability's id and name."""


def _external_key(external: ExternalFacts) -> ExternalKey:
    return external.owner, external.owner_server, external.ability_id, external.ability


def _given_lines(
    externals: Sequence[ExternalFacts], pressed: frozenset[ExternalKey], icons: CdnIcons
) -> tuple[tuple[ToolLine, ...], Rest]:
    """What the others could give, by state, and the count of the rest. One its owner never
    pressed at any counted death of the night, so not in `pressed`, is left out: a talent not
    taken looks like a button never pressed. A dead owner could give nothing, but what they gave
    just before is said."""
    found: dict[str, list[CardTool]] = {}
    rest: Counter[str] = Counter()
    for external in externals:
        if external.state == UNSEEN and _external_key(external) not in pressed:
            continue
        if external.owner_dead and external.state != PRESSED:
            rest["dead"] += 1
        elif external.state in GIVEN_STATES:
            found.setdefault(external.state, []).append(
                CardTool(
                    ability=external.ability,
                    icon=None if external.ability_id is None else icons.url(external.ability_id),
                    tip_id=None,
                    owner=external.owner,
                    seconds=_seconds(external.state, external.seconds),
                )
            )
        else:
            rest[external.state] += 1
    return tuple(
        ToolLine(state=state, tools=tuple(found[state]))
        for state in GIVEN_STATES
        if state in found
    ), Rest(cooldown=rest[COOLDOWN], dead=rest["dead"], unjudged=rest[UNJUDGED])


def _phase_key(phase_id: int | None) -> str:
    return "" if phase_id is None else str(phase_id)


def _player_choices(deaths: Sequence[DeathFacts]) -> tuple[tuple[Choice, ...], dict[Player, str]]:
    """Each player who died, by name, with a key of their own. Two who share a name are told
    apart by their servers."""
    players = sorted(
        {(death.player, death.server) for death in deaths},
        key=lambda player: (player[0].casefold(), player[0], player[1] or ""),
    )
    shared = Counter(name for name, _ in players)
    keys = {player: str(rank) for rank, player in enumerate(players, start=1)}
    return tuple(
        Choice(key=keys[name, server], label=f"{name} ({server})" if shared[name] > 1 else name)
        for name, server in players
    ), keys


DeathKey = tuple[int, int]
"""A death by its pull's fight and its rank in it."""


def _by_death[Fact: HitFacts | ToolFacts | ExternalFacts](
    facts: Iterable[Fact],
) -> dict[DeathKey, list[Fact]]:
    found: dict[DeathKey, list[Fact]] = {}
    for fact in facts:
        found.setdefault((fact.fight_id, fact.order), []).append(fact)
    return found


class _Night(NamedTuple):
    """What every card of a night is drawn from, by death where it is a death's."""

    page: NightPage
    phases: Mapping[int, str]
    hits: Mapping[DeathKey, list[HitFacts]]
    healed: Mapping[DeathKey, HealedFacts]
    tools: Mapping[DeathKey, list[ToolFacts]]
    externals: Mapping[DeathKey, list[ExternalFacts]]
    pressed: frozenset[ExternalKey]
    icons: CdnIcons
    player_keys: Mapping[Player, str]


def _life_left(hit: HitFacts, *, before: bool = False) -> str | None:
    """The life a hit left, or found when `before`, in percent; None where the log states none."""
    if hit.life is None or hit.max_life is None:
        return None
    left = hit.life + (hit.lost if before else 0)
    return percent(min(100.0, 100 * left / hit.max_life))


def _each(hits: Sequence[HitFacts], life: int | None) -> tuple[EachHit, ...]:
    if life is None:
        return ()
    return tuple(
        EachHit(
            before=percent_text(hit.ago_ms / 1000),
            ability=hit.ability,
            ability_id=hit.ability_id,
            taken=tenths_text(100 * hit.took / life),
            life=_life_left(hit),
        )
        for hit in hits
    )


def _fatal(death: DeathFacts, hits: Sequence[HitFacts]) -> str | None:
    if not hits or hits[-1].ability_id != death.ability_id or hits[-1].life != 0:
        return None
    return _life_left(hits[-1], before=True)


def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
    at = (death.fight_id, death.order)
    hits = night.hits.get(at, [])
    healed = night.healed.get(at)
    first = next((hit for hit in hits if hit.life is not None), None)
    life = death.max_hit_points or max(
        (hit.max_life for hit in hits if hit.max_life is not None), default=None
    )
    last = _last_hits(death, hits)
    rows, small = ((), 0) if life is None else _rows(hits, last, life)
    given, rest = _given_lines(night.externals.get(at, []), night.pressed, night.icons)

    def share(part: int) -> str | None:
        return None if life is None else percent(100 * part / life)

    return Card(
        key=f"{attempt}-{death.order}",
        order=death.order,
        clock=clock(death.at_ms),
        phase_key=_phase_key(death.phase_id),
        phase=None if death.phase_id is None else night.phases[death.phase_id],
        death_class=death.death_class,
        speed=death_speed(death.took_ms, death.hits),
        player=death.player,
        player_key=night.player_keys[death.player, death.server],
        spec=death.spec or death.class_name,
        ability=death.ability,
        ability_id=death.ability_id,
        killer_key=killer_key(death.kind is LabKind.FALL, death.ability_id),
        first_life=None if first is None else _life_left(first, before=True),
        first_at=None if first is None else percent_text(first.ago_ms / 1000),
        fatal=_fatal(death, hits),
        taken=share(sum(hit.took for hit in hits)),
        healed=share(0 if healed is None else healed.healed),
        shielded=share(0 if healed is None else healed.shielded),
        curve=_curve(death, hits, night.page.spells),
        has_last=last is not None,
        rows=rows,
        small=small,
        each=_each(hits, life),
        own=_own_lines(death, night.tools.get(at, []), night.page, night.icons),
        given=given,
        rest=rest,
    )


def build_deaths(rows: NightRows, page: NightPage) -> DeathsView | None:
    """The night's deaths as `page` numbers its pulls and names its spells and defensives. None
    on a night where nobody died before a loss."""
    if not rows.deaths:
        return None
    players, player_keys = _player_choices(rows.deaths)
    night = _Night(
        page=page,
        phases=rows.phases,
        hits=_by_death(rows.cards.hits),
        healed={(each.fight_id, each.order): each for each in rows.cards.healed},
        tools=_by_death(rows.tools),
        externals=_by_death(rows.cards.externals),
        pressed=frozenset(
            _external_key(each) for each in rows.cards.externals if each.state != UNSEEN
        ),
        icons=CdnIcons(rows.cards.icons),
        player_keys=player_keys,
    )
    by_fight: dict[int, list[DeathFacts]] = {}
    for death in sorted(rows.deaths, key=lambda death: death.order):
        by_fight.setdefault(death.fight_id, []).append(death)
    phases = {death.phase_id for death in rows.deaths if death.phase_id is not None}
    same = Counter(
        (death.phase_id, death.ability_id) for death in rows.deaths
        if death.ability_id is not None
    )
    return DeathsView(
        deaths=len(rows.deaths),
        pulls=tuple(
            PullCards(
                attempt=pull.attempt, duration=pull.duration, kill=pull.kill,
                boss_percent=pull.boss_percent,
                cards=tuple(_card(night, pull.attempt, death) for death in by_fight[pull.fight_id]),
            )
            for pull in page.pulls
            if pull.fight_id in by_fight
        ),
        players=players,
        phases=tuple(
            Choice(key=_phase_key(phase_id), label=rows.phases[phase_id])
            for phase_id in sorted(phases)
        ),
        player_keys=player_keys,
        measured={
            death_key(phase_id, ability_id): SameDeaths(deaths=deaths, phase=_phase_key(phase_id))
            for (phase_id, ability_id), deaths in same.items()
        },
    )
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -200,6 +200,13 @@ class PullRow(Frozen):
     marks: tuple[Mark, ...]
 
 
+def killer_key(is_fall: bool, ability_id: int | None) -> str:
+    """What the deaths of one bar of « Ce qui tue » share, as the page's links name it."""
+    if is_fall:
+        return "chute"
+    return "sans-nom" if ability_id is None else str(ability_id)
+
+
 class KillerRow(Frozen):
     ability: str | None
     ability_id: int | None
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,863 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/cards.py \
  src/wowperf/lab/night_model.py \
  tests/lab/card_nights.py \
  tests/lab/test_cards.py
```

Commit message:

```
Turn a night's deaths into cards

The ability a death names is often not what killed. A card says what each
ability took over ten seconds and in the last of the life, what was still
ready, and what the others could have given, and it judges none of it.
```

### Task 3: Draw the deaths on the night page

The second view, and every way into it. With no script yet, both views and every card show one after the
other, as they will for a reader whose browser runs none. A death's mark becomes a link to its card. The
bars of « Ce qui tue », the blocks of « Trop touchés » and the players of the defensives' tables become
links that say, in four `data-only-` attributes, which deaths they stand for.

**Files:**
- Create: `src/wowperf/lab/pages/deaths.css`, `src/wowperf/lab/pages/deaths.html.j2`
- Modify: `src/wowperf/lab/night.py`, `src/wowperf/lab/night_model.py`, `src/wowperf/lab/pages/contacts.html.j2`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/render.py`
- Test: `tests/lab/openings.py`, `tests/lab/test_deaths_page.py`, `tests/lab/test_kit.py`, `tests/lab/test_lab_cli.py`, `tests/lab/test_night_page.py`, `tests/lab/test_night_read.py`

**Interfaces:**
- Consumes: Task 2's `build_deaths`, `DeathsView`, `CARD_RULES`, `killer_key`, and `RICH_CARDS`
- Produces:
  - `render_night_page(page: NightPage, opening: Opening, deaths: DeathsView | None) -> str`
  - `night_model.KillerRow.key`
  - in `kit.html.j2`: `only(type, player, killer, phase)`, `class_bar(counts, width, killer)`, `class_part(..., link="")`, `mark(tip_id, left, death_class, label, address, emphasis)`
  - in `deaths.html.j2`: `bar`, `view`, `player_link`, `block_link`, `method`, `tips`
  - what the script of Task 4 reads: the ids `la-soiree`, `les-morts`, `v-soiree`, `v-morts`, `f-joueur`, `f-sort`, `f-phase`, `f-tout`, `f-avant`, `f-apres` and `mort-<pull>-<order>`; `data-mort`, `data-pull`, `data-type`, `data-joueur`, `data-sort` and `data-phase` on each line of the list

- [ ] **Step 1: Write the tests**

Modify `tests/lab/openings.py`:

````diff
--- a/tests/lab/openings.py
+++ b/tests/lab/openings.py
@@ -1,6 +1,7 @@
 # ABOUTME: Openings and notes the night page's tests are drawn from, built from readings alone.
 # ABOUTME: `night_html` draws a night on its first night, for the tests that ask no more of it.
 
+from wowperf.lab.cards import build_deaths
 from wowperf.lab.contacts_model import NO_CONTACTS, ContactsView
 from wowperf.lab.figures import Badge
 from wowperf.lab.measures import Better, NightMeasures, Reading, Unread, Verdict
@@ -66,4 +67,5 @@ FIRST = build_opening(
 def night_html(
     rows: NightRows, opening: Opening = FIRST, contacts: ContactsView = NO_CONTACTS
 ) -> str:
-    return render_night_page(build_night_page(rows, contacts), opening)
+    page = build_night_page(rows, contacts)
+    return render_night_page(page, opening, build_deaths(rows, page))
````

Create `tests/lab/test_deaths_page.py`:

````python
# ABOUTME: The night's second view as drawn: the bar, the list, one card a death, the links to it.
# ABOUTME: Each link of the night names as many deaths as it opens, and a card says what it knows.

import re

import pytest

from tests.lab.card_nights import external, hit
from tests.lab.contact_nights import contacts, night
from tests.lab.openings import night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_night_model import a_night, death_facts, night_rows, pull_facts, tool
from tests.lab.test_night_page import BADGES, falls_rows, rich_rows, tip_text, visible_text
from wowperf.lab.card_rows import CardRows, ExternalFacts, HitFacts
from wowperf.lab.cards import LISTED_PERCENT
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.night_model import NightRows

FIELDS = ("type", "joueur", "sort", "phase")


def said(html: str) -> str:
    """The text of a part of the page, its tags dropped where they part no word."""
    return " ".join(re.sub(r"<[^>]+>", "", html.replace("><", "> <")).split())


def deaths_of(html: str) -> str:
    """The second view, from its first tag to the tooltips after it."""
    return html[html.index('<div id="les-morts">'):].split('<div class="tipc"')[0]


def night_of(html: str) -> str:
    return html[html.index('<div id="la-soiree">'):html.index('<div id="les-morts">')]


def listed(html: str) -> list[dict[str, str]]:
    """The deaths of the list, each with what the filters read of it."""
    return [
        dict(re.findall(r'data-(\w+)="([^"]*)"', row))
        for row in re.findall(r"<li (data-mort=[^>]*)>", html)
    ]


def opened(html: str, link: str) -> int:
    """How many deaths of the list a link of the night opens, by the four choices it makes."""
    chosen = dict(re.findall(r'data-only-(\w+)="([^"]*)"', link))
    assert set(chosen) == set(FIELDS)
    return sum(
        all(chosen[field] in ("", row[field]) for field in FIELDS) for row in listed(html)
    )


def card(html: str, key: str) -> str:
    return html[html.index(f'id="mort-{key}"'):].split("</article>")[0]


def lines(html: str) -> list[str]:
    """The lines of a card's two lists of defensives."""
    return [said(line) for line in re.findall(r'<div class="st">(.*?)</div>', html, re.S)]


def one_death(*hits: HitFacts, externals: tuple[ExternalFacts, ...] = ()) -> str:
    """The card of a night of one death."""
    rows = night_rows(deaths=[death_facts(1, 1, 30)])
    cards = CardRows(hits=hits, externals=externals)
    return card(night_html(rows.model_copy(update={"cards": cards})), "1-1")


PAGE = night_html(rich_rows())
FALLS = night_html(falls_rows())


def test_every_death_is_listed_under_its_pull_and_has_its_card() -> None:
    keys = ["1-1", "1-2", "1-3", "1-4", "3-1", "4-1", "5-1"]

    assert [row["mort"] for row in listed(FALLS)] == keys
    assert re.findall(r'<article class="mort card" id="mort-([^"]+)"', FALLS) == keys
    assert re.findall(r'<a href="#mort-([^"]+)"><i', deaths_of(FALLS)) == keys
    assert [said(head) for head in re.findall(r'<li class="pl"[^>]*>(.*?)</li>', FALLS)] == [
        "Pull 1 4:00, wipe à 12,3 %", "Pull 3 5:00, kill", "Pull 4 2:00, wipe",
        "Pull 5 3:20, wipe à 30,0 %",
    ]


def test_with_no_script_both_views_and_every_card_show() -> None:
    """The script hides them, so a page whose script does not run loses nothing."""
    hidden = re.findall(r"<(\w+)[^>]*\shidden[ >]", night_of(FALLS) + deaths_of(FALLS))

    assert hidden == ["button"]
    assert '<button type="button" class="tb" id="f-tout" hidden>' in FALLS


def test_the_bar_leads_to_both_views_and_counts_the_deaths() -> None:
    bar = FALLS[FALLS.index('<nav class="nav"'):FALLS.index("</nav>")]

    assert re.findall(r'href="#([^"]+)"', bar) == ["la-soiree", "les-morts"]
    assert said(bar).endswith("Les morts 7")


def test_each_mark_of_the_timeline_opens_the_card_of_its_death() -> None:
    marks = re.findall(
        r'<a href="#mort-([^"]+)" class="dt [^>]*aria-label="([^"]+)"', night_of(FALLS)
    )

    assert [key for key, _ in marks] == [row["mort"] for row in listed(FALLS)]
    for key, label in marks:
        player, *_, clock = label.split(", ")
        assert f" · {clock} · " in said(card(FALLS, key)) and f"<h3>{player} " in card(FALLS, key)


def test_a_mark_leads_by_the_page_s_number_of_the_pull_not_the_log_s() -> None:
    html = night_html(night_rows(
        pulls=[
            pull_facts(9, start_s=1_000, length_s=240), pull_facts(7, start_s=2_000, length_s=60),
        ],
        deaths=[death_facts(7, 1, 30), death_facts(9, 1, 40)],
    ))

    assert re.findall(r'<a href="#mort-([^"]+)" class="dt ', html) == ["1-1", "2-1"]


def test_each_bar_of_what_kills_opens_as_many_deaths_as_it_counts() -> None:
    killers = FALLS[FALLS.index('id="tueurs"'):FALLS.index('id="pulls"')]
    links = re.findall(r"<a (href=\"#les-morts\"[^>]*)>(\d+)</a>", killers)

    assert [int(count) for _, count in links] == [opened(FALLS, link) for link, _ in links]
    assert [int(count) for _, count in links] == [1, 1, 2, 1, 5, 1, 1, 1, 1]


def test_each_player_of_the_three_tables_opens_their_own_deaths() -> None:
    tables = PAGE[PAGE.index('id="defensifs"'):].split("</section>")[0]
    links = re.findall(r'<td data-l="Joueur"><a (href="#les-morts"[^>]*)>([^<]+)</a>', tables)

    assert [(name, opened(PAGE, link)) for link, name in links] == [
        ("Emberkin", 5), ("Stonewake", 1), ("Emberkin", 5), ("Emberkin", 5)
    ]


@pytest.mark.parametrize(
    ("ability_id", "phase_id", "words"),
    [(900, 1, "Voir ces 5 morts une par une"), (900, 2, None), (901, 1, None)],
)
def test_a_contact_block_opens_the_deaths_of_its_ability_in_its_phase(
    ability_id: int, phase_id: int, words: str | None
) -> None:
    html = night_html(rich_rows(), contacts=build_contacts(night(contacts(ability_id, phase_id))))
    found = re.findall(r'<p class="see"><a ([^>]*)>([^<]+)</a></p>', html)

    assert [text for _, text in found] == ([] if words is None else [words])
    assert [opened(html, link) for link, _ in found] == ([] if words is None else [5])


def test_a_contact_block_of_one_death_says_it_in_the_singular() -> None:
    rows = night_rows(deaths=[death_facts(1, 1, 30)])
    html = night_html(rows, contacts=build_contacts(night(contacts(900, None))))

    assert "Voir cette mort</a>" in html


def test_a_card_opens_on_its_pull_its_moment_its_phase_and_how_it_came() -> None:
    assert said(card(PAGE, "1-1")).split(" La vie")[0].endswith(
        "Pull 1 · 1re mort · 0:30 · P1 · En moins d'1 s, 4 coups en 0,3 s "
        "Emberkin Frost, mort sur Venom Bolt"
    )
    assert "2e mort · 0:41" in said(card(PAGE, "1-2"))


def test_a_card_with_no_phase_no_named_ability_or_a_fall_says_so() -> None:
    assert "1re mort · 0:20 · Indéterminé" in said(card(PAGE, "4-1"))
    assert "Frost, mort sur capacité non nommée" in said(card(PAGE, "4-1"))
    assert "Stonewake Frost, chute, aucun coup fatal nommé" in said(card(FALLS, "5-1"))


def test_the_sentence_balances_the_last_seconds() -> None:
    assert (
        "La vie était à 100 % à 9,4 s de la mort. Le coup fatal a pris les 30 % qui restaient. "
        "En 10 secondes : 86 % d'une vie prise, boucliers compris, 5 % rendus en soins et 31 % "
        "en boucliers."
    ) in said(card(PAGE, "1-1"))


def test_the_sentence_leaves_out_what_the_log_does_not_say() -> None:
    assert "La vie était" not in card(PAGE, "3-1") and "coup fatal a pris" not in card(PAGE, "3-1")
    assert "En 10 secondes : 100 % d'une vie prise" in said(card(PAGE, "3-1"))
    assert "En 10 secondes" not in card(PAGE, "4-1")


def test_the_curve_is_drawn_with_its_marks_and_its_end_shaded() -> None:
    drawn = card(PAGE, "1-1")

    assert '<span class="fz" style="left:97.0%"></span>' in drawn
    assert "La fin : 4 coups en 0,3 s" in said(drawn)
    assert 'class="hm" style="left:100.0%;top:calc(70.0% - ' in drawn
    assert re.findall(r'<div class="ax">(.*?)</div>', drawn) == [
        '<span style="left:0">−10 s</span><span style="left:50%">−5 s</span>'
        '<span style="left:100%">mort</span>'
    ]


def test_a_death_in_one_blow_has_a_curve_and_no_shaded_end() -> None:
    drawn = card(PAGE, "1-4")

    assert "<polyline" in drawn
    assert 'class="fz"' not in drawn and "La fin :" not in drawn


@pytest.mark.parametrize("key", ["1-2", "1-3", "3-1", "4-1"])
def test_a_life_read_once_or_never_is_not_drawn(key: str) -> None:
    drawn = card(PAGE, key)

    assert "<polyline" not in drawn
    assert "Le journal ne donne pas assez souvent sa vie pour la tracer." in drawn


def test_what_hit_is_a_row_an_ability_with_its_part_of_the_end() -> None:
    table = card(PAGE, "1-1").split("<table")[1].split("</table>")[0]
    rows = [
        [said(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        for row in table.split("<tbody>")[1].split("</tr>") if row.strip()
    ]

    assert re.findall(r'data-tip="tip-m-(\w+)"', table) == ["taken", "last"]
    assert [row for row in rows if row] == [
        ["Bolt 900", "4", "30 %", "65 %", "65 %"], ["Capacité non nommée", "1", "20 %", "20 %", "—"]
    ]
    assert f"Et 1 autre sort à moins de {LISTED_PERCENT} % d'une vie." in said(card(PAGE, "1-1"))


def test_an_ability_that_hit_and_killed_no_one_has_its_tooltip_too() -> None:
    rows = rich_rows()
    known = rows.spells[0].model_copy(update={"ability_id": 901})
    html = night_html(rows.model_copy(update={"spells": (*rows.spells, known)}))

    assert 'data-tip="tip-spell-901"' in card(html, "1-4").split("<table")[1]
    assert "Bolt 901" in tip_text(html, "tip-spell-901")


def test_several_small_abilities_are_counted_in_the_plural() -> None:
    small = [
        hit(900 - each, 0, None, 910 + each).model_copy(update={"took": 5_000}) for each in (1, 2)
    ]

    assert "Et 2 autres sorts à moins de" in said(one_death(*small, hit(0, 50, 0)))


def test_an_end_that_is_not_known_has_no_column() -> None:
    fall = card(FALLS, "5-1")

    assert "tip-m-taken" in fall and "tip-m-last" not in fall and "Dont à la fin" not in fall


@pytest.mark.parametrize("key", ["1-3", "4-1"])
def test_a_death_with_no_hit_or_no_life_says_the_log_does_not_say(key: str) -> None:
    drawn = card(PAGE, key)

    assert "<table" not in drawn
    assert (
        "Le journal n'en dit pas assez : aucun coup sur ces 10 secondes, ou pas la vie du joueur."
    ) in drawn


def test_the_defensives_are_named_by_state_with_their_tooltip_and_their_time() -> None:
    rows = night_rows(
        deaths=[death_facts(1, 1, 30)],
        tools=[
            tool(1, 1, name, state, group=group).model_copy(update={"seconds": seconds})
            for name, state, group, seconds in (
                ("Alter Time", "ready", "own", 4.2), ("healthstone", "ready", "consumable", None),
                ("Ice Block", "held", "own", 1.0), ("Mirror Image", "faded", "own", 6.0),
                ("health potion", "pressed", "consumable", 3.0),
                ("Greater Invisibility", "cooldown", "own", 61.0),
                ("Ice Barrier", "unjudged", "own", None),
            )
        ],
    )
    html = night_html(rows)

    assert lines(card(html, "1-1")) == [
        "Prêt, pas pressé Alter Time · depuis 4,2 s pierre de soins",
        "Encore actif Ice Block · il y a 1,0 s",
        "Terminé avant le coup Mirror Image · il y a 6,0 s",
        "Pressé juste avant potion de soins · il y a 3,0 s",
        "En recharge Greater Invisibility · encore 1 min 01",
        "On ne sait pas Ice Barrier",
    ]
    for tip_id in re.findall(r'data-tip="(tip-own-[^"]+)"', card(html, "1-1")):
        assert tip_text(html, tip_id)


def test_a_defensive_not_touched_all_pull_is_said_so() -> None:
    assert lines(card(PAGE, "1-2"))[:2] == [
        "Prêt, pas pressé pierre de soins", "Pas touché du pull Ice Block"
    ]


def test_what_the_others_could_give_names_each_owner_and_counts_the_rest() -> None:
    assert lines(card(PAGE, "1-1"))[2:] == [
        "Prêt, pas pressé Ironbark · Stonewake Ironbark · Bríala",
        "Pas touché du pull Life Cocoon · Stonewake",
        "Donné juste avant Ironbark · Emberkin · il y a 2,0 s",
        "Le reste 1 en recharge, 1 dont le porteur était mort, 1 dont on ne sait rien",
    ]
    assert lines(card(PAGE, "1-2"))[2:] == ["Le reste 1 en recharge"]
    assert lines(card(PAGE, "1-4")) == ["Le reste 1 dont le porteur était mort"]
    assert lines(card(PAGE, "3-1")) == ["Le reste 1 dont on ne sait rien"]


def test_a_death_with_nothing_to_press_and_nothing_to_give_says_so() -> None:
    drawn = said(card(PAGE, "4-1"))

    assert "Le journal n'en montre aucun qu'il utilise cette soirée." in drawn
    assert drawn.endswith("Ce que les autres pouvaient donner déduit Le journal n'en montre aucun.")


def test_what_one_gave_is_enough_to_say_nothing_more() -> None:
    drawn = one_death(externals=(external("pressed"),))

    assert "Le reste" not in drawn and "n'en montre aucun.</p>" not in drawn


def test_each_hit_is_folded_with_the_life_it_left() -> None:
    folded = card(PAGE, "1-1").split("<details>")[1]
    rows = [
        [said(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        for row in re.findall(r"<tr>(.*?)</tr>", folded, re.S)[1:]
    ]

    assert said(folded).startswith("Coup par coup, 6 coups")
    assert rows[:2] == [
        ["9,4 s", "Capacité non nommée", "20,0 %", "80 %"], ["5,0 s", "Bolt 902", "0,5 %", "—"]
    ]
    assert rows[-1] == ["0,0 s", "Venom Bolt", "30,0 %", "0 %"]
    assert "Coup par coup, 1 coup</summary>" in card(PAGE, "3-1")
    assert "<details>" not in card(PAGE, "4-1")


def test_every_figure_of_a_card_stands_under_a_badge() -> None:
    for key in ("1-1", "4-1"):
        titles = re.findall(r"<h4>(.*?)</h4>", card(PAGE, key))
        badges = [re.findall(r'class="badge">([^<]+)<', title) for title in titles]
        assert badges == [["mesuré"], ["dérivé"], ["déduit"], ["déduit"]]
        assert {badge for each in badges for badge in each} <= BADGES


def test_the_choices_are_what_the_night_s_deaths_hold() -> None:
    html = deaths_of(FALLS)
    buttons = re.findall(
        r'data-type="(\w+)" aria-pressed="false"[^>]*>.*?<span class="cnt">(\d+)</span></button>',
        html,
    )
    offered = {
        field: re.findall(r'<option value="([^"]*)">([^<]+)</option>', options)
        for field, options in re.findall(r'<select id="f-(\w+)">(.*?)</select>', html, re.S)
    }

    assert buttons == [
        ("scripted", "1"), ("one_shot", "1"), ("under_one", "2"), ("over_three", "1"),
        ("fall", "1"), ("unjudged", "1"),
    ]
    assert offered == {
        "joueur": [("", "Tous"), ("1", "Emberkin"), ("2", "Stonewake")],
        "sort": [
            ("", "Tout"), ("900", "Venom Bolt"), ("chute", "Chute"),
            ("sans-nom", "Capacité non nommée"),
        ],
        "phase": [("", "Toutes"), ("1", "P1")],
    }
    for row in listed(FALLS):
        for field in ("joueur", "sort", "phase"):
            assert row[field] in {key for key, _ in offered[field]}


def test_a_boss_that_names_no_phase_has_no_list_of_them() -> None:
    html = night_html(a_night())

    assert 'id="f-phase"' not in html
    assert "f-joueur" in html


def test_a_night_nobody_died_on_has_no_second_view() -> None:
    html = night_html(night_rows(pulls=[pull_facts(1, start_s=1_000, length_s=300)]))

    assert_self_contained(html)
    for left_out in ('id="les-morts"', '"#les-morts"', 'class="nav"', "Les fiches des morts"):
        assert left_out not in html


@pytest.mark.parametrize("rows", [rich_rows(), falls_rows(), a_night()])
def test_the_page_keeps_its_rules_and_every_address_leads_somewhere(rows: NightRows) -> None:
    html = night_html(rows, contacts=build_contacts(night(contacts(900, 1), contacts(901, 1))))
    ids = set(re.findall(r'\bid="([^"]+)"', html))
    targets = set(re.findall(r'data-tip="([^"]+)"', html))

    assert_self_contained(html)
    assert set(re.findall(r'href="#([^"]+)"', html)) <= ids
    assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))


def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> None:
    method = " ".join(visible_text(PAGE).split())

    for words in (
        "Une fiche lit les 10 secondes d'avant la mort",
        "les coups qui ont pris les derniers 70 % de la vie",
        "le journal ne donne pas la distance",
        "Un porteur est mort quand il l'est déjà dans le pull et n'a rien lancé depuis",
        "jamais ce qui aurait sauvé",
    ):
        assert words in method
````

Modify `tests/lab/test_kit.py`:

````diff
--- a/tests/lab/test_kit.py
+++ b/tests/lab/test_kit.py
@@ -100,11 +100,12 @@ def test_a_tooltip_is_written_hidden_around_what_the_page_gives_it() -> None:
 
 def test_a_mark_is_placed_coloured_focusable_and_names_its_tooltip() -> None:
     html = rendered(
-        '{{ kit.mark("tip-d1-1", 12.5, c, "<Emberkin>, 0:30", true) }}', c=DeathClass.ONE_SHOT
+        '{{ kit.mark("tip-d1-1", 12.5, c, "<Emberkin>, 0:30", "#mort-1-1", true) }}',
+        c=DeathClass.ONE_SHOT,
     )
     assert html == (
-        '<span class="dt k-one_shot loss" style="left:12.5%" tabindex="0" role="img" '
-        'aria-label="&lt;Emberkin&gt;, 0:30" data-tip="tip-d1-1"></span>'
+        '<a href="#mort-1-1" class="dt k-one_shot loss" style="left:12.5%" '
+        'aria-label="&lt;Emberkin&gt;, 0:30" data-tip="tip-d1-1"></a>'
     )
 
 
@@ -130,12 +131,14 @@ def test_each_class_of_death_has_its_name_and_its_rule(
 def test_a_bar_of_classes_is_cut_by_their_counts_each_written_and_named() -> None:
     counts = classes_found([DeathClass.FALL, DeathClass.UNDER_ONE, DeathClass.UNDER_ONE])
 
-    assert rendered("{{ kit.class_bar(c, 50.0) }}", c=counts) == (
+    assert rendered('{{ kit.class_bar(c, 50.0, "900") }}', c=counts) == (
         '<span class="sb" style="width:50.0%">'
-        '<span class="sg k-under_one" style="flex:2" role="img" '
-        'aria-label="En moins d\'1 s, 2" data-tip="tip-c-under_one">2</span>'
-        '<span class="sg k-fall" style="flex:1" role="img" aria-label="Chute, 1" '
-        'data-tip="tip-c-fall">1</span></span>'
+        '<a href="#les-morts" data-only-type="under_one" data-only-joueur="" data-only-sort="900" '
+        'data-only-phase="" class="sg k-under_one" style="flex:2" '
+        'aria-label="En moins d\'1 s, 2" data-tip="tip-c-under_one">2</a>'
+        '<a href="#les-morts" data-only-type="fall" data-only-joueur="" data-only-sort="900" '
+        'data-only-phase="" class="sg k-fall" style="flex:1" aria-label="Chute, 1" '
+        'data-tip="tip-c-fall">1</a></span>'
     )
 
 
````

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -302,6 +302,15 @@ def test_night_writes_the_boss_page_without_touching_the_network(
     assert "The Twin Fangs" in html
     assert "Emberkin" in html
     assert lab_api.calls == []
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        [(counted,)] = con.execute(
+            "SELECT count(*) FROM death_kinds WHERE before_loss"
+        ).fetchall()
+    finally:
+        con.close()
+    assert counted > 0
+    assert html.count('<article class="mort card"') == counted
 
 
 def write_note(tmp_path: Path, status: str, summary: str) -> Path:
````

Modify `tests/lab/test_night_page.py`:

````diff
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -8,6 +8,7 @@ from pathlib import Path
 
 import pytest
 
+from tests.lab.card_nights import RICH_CARDS
 from tests.lab.contact_nights import lone_contacts, rich_contacts
 from tests.lab.openings import night_html
 from tests.lab.page_rules import assert_self_contained
@@ -53,15 +54,17 @@ DERIVED = '<span class="badge">dérivé</span>'
 
 def rich_rows() -> NightRows:
     """A night reaching every branch the page words: both bars of the killers card, a wipe
-    with no boss health, a death read without a life (so no share in its tooltip), and both
-    consumables the kit names."""
+    with no boss health, a death read without a life (so no share in its tooltip), both
+    consumables the kit names, and every line of a death card."""
     base = a_night()
     return base.model_copy(update={
         "pulls": (*base.pulls, pull_facts(4, start_s=3_000, length_s=120, boss=None, counted=1)),
         "deaths": (
-            *base.deaths,
+            *(death.model_copy(update={"phase_id": 1}) for death in base.deaths),
             death_facts(4, 1, 20, LabKind.UNJUDGED, ability=None, life=None),
         ),
+        "cards": RICH_CARDS,
+        "phases": {1: "P1", 2: "P2"},
         "tools": (
             tool(1, 1, "Ice Block", "ready"),
             tool(1, 2, "Ice Block", "unseen"),
@@ -108,7 +111,7 @@ def falls_rows() -> NightRows:
         ),
         "deaths": (
             *base.deaths,
-            death_facts(5, 1, 150, LabKind.FALL, player="Stonewake", ability=None, life=None),
+            death_facts(5, 1, 150, LabKind.FALL, player="Stonewake", ability=None),
         ),
     })
 
@@ -195,8 +198,9 @@ def test_the_richer_night_reaches_every_branch_the_french_check_reads() -> None:
 def test_every_figure_carries_a_badge() -> None:
     html = page_html()
     figures = re.findall(r'<div class="fig1">(.*?)</div>', html, flags=re.S)
-    # The opening's tables badge each row, not a column: `test_opening_page.py` holds them.
-    under = html[html.index('id="wipes"'):]
+    # The opening's tables badge each row, not a column, and a card's its own title:
+    # `test_opening_page.py` and `test_deaths_page.py` hold them.
+    under = html[html.index('id="wipes"'):html.index('id="les-morts"')]
     headers = re.findall(r'<th class="num">(.*?)</th>', under, flags=re.S)
     charts = re.findall(r'<div class="card chart"[^>]*>\s*<h3>(.*?)</h3>', html, flags=re.S)
 
@@ -229,10 +233,9 @@ def test_every_hover_target_has_its_tooltip_and_every_tooltip_starts_hidden() ->
 
 
 def test_each_death_mark_can_be_reached_from_the_keyboard() -> None:
-    marks = re.findall(r'<span class="dt [^"]*"[^>]*>', page_html())
+    marks = re.findall(r'<a href="#mort-[^"]+" class="dt [^>]*>', page_html())
     assert len(marks) == 6
-    for mark in marks:
-        assert 'tabindex="0"' in mark and 'role="img"' in mark and 'aria-label="' in mark
+    assert all('aria-label="' in mark for mark in marks)
 
 
 def test_a_pull_s_tooltip_lists_its_counted_deaths_and_its_loss() -> None:
@@ -285,12 +288,12 @@ def test_each_killing_ability_is_one_bar_cut_by_class_with_its_counts_written()
     killers = html[html.index('id="tueurs"'):html.index('id="pulls"')]
     bars = re.findall(
         r'<div class="kr"><span>(.*?)</span><span>(<span class="sb" style="width:([\d.]+)%".*?)'
-        r"<b>(\d+)</b></div>", killers, flags=re.S,
+        r"<b><a [^>]*>(\d+)</a></b></div>", killers, flags=re.S,
     )
     drawn = [
         (
             visible_text(name).strip(),
-            re.findall(r'class="sg k-(\w+)" style="flex:(\d+)"[^>]*>(\d+)<', bar),
+            re.findall(r'class="sg k-(\w+)" style="flex:(\d+)"[^>]*>(\d+)</a>', bar),
             width, deaths,
         )
         for name, bar, width, deaths in bars
````

Modify `tests/lab/test_night_read.py`:

````diff
--- a/tests/lab/test_night_read.py
+++ b/tests/lab/test_night_read.py
@@ -360,6 +360,42 @@ def test_a_night_is_read_with_what_its_defensives_take_off_and_the_blows_that_ki
     )
 
 
+def test_the_page_written_holds_a_card_for_each_counted_death_as_the_log_tells_it(
+    tmp_path: Path,
+) -> None:
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        a_night(con)
+        put(con, "pull_reach", reach(1, "lost", 41_000), reach(2, "kill", 240_000))
+        put(
+            con, "phase_windows",
+            window(1, 1, 1, 0, 35_000), window(1, 2, 2, 35_000, 240_000),
+            window(2, 1, 1, 0, 240_000),
+        )
+        put(
+            con, "damage_taken",
+            taken(1, 1, 28_800, 11, 300_000, resource_actor=2, hit_points=400_000,
+                  max_hit_points=1_000_000),
+            taken(1, 2, 30_000, 11, 400_000, resource_actor=2, hit_points=0,
+                  max_hit_points=1_000_000),
+        )
+        put(
+            con, "death_defensives",
+            state(1, 11, 30_000, "Ironbark", "ready", grp="external", owner_id=12,
+                  ability_id=102342),
+        )
+    finally:
+        con.close()
+    written = write_night_page(tmp_path / "lab.duckdb", CODE, ENCOUNTER, tmp_path / "out")
+    html = written.path.read_text(encoding="utf-8")
+    cards = html.split('<article class="mort card" ')[1:]
+
+    assert [card[:13] for card in cards] == ['id="mort-1-1"', 'id="mort-1-2"']
+    assert "· 0:30 · P1 ·" in cards[0] and "· 0:41 · P2 ·" in cards[1]
+    assert "La vie était à 70 % à 1,2 s de la mort. Le coup fatal a pris les 40 %" in cards[0]
+    assert "Ironbark · Stonewake" in cards[0] and "Ironbark" not in cards[1]
+
+
 def test_the_page_written_measures_with_the_project_s_own_lists(tmp_path: Path) -> None:
     """Barkskin is measured, and the hits with Ironbark up are left out: neither list is given
     by hand here."""
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_deaths_page.py \
  tests/lab/test_kit.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_night_page.py \
  tests/lab/test_night_read.py
```

Expected, as observed file by file:

- `tests/lab/test_deaths_page.py`: does not import, `TypeError: render_night_page() takes 2 positional arguments but 3 were given`
- `tests/lab/test_kit.py`: 2 failed, 89 passed, first with `TypeError: macro 'mark' takes not more than 5 argument(s)`. Failing: `test_a_bar_of_classes_is_cut_by_their_counts_each_written_and_named`, `test_a_mark_is_placed_coloured_focusable_and_names_its_tooltip`
- `tests/lab/test_lab_cli.py`: 1 failed, 94 passed, first with an assertion on what is read or drawn. Failing: `test_night_writes_the_boss_page_without_touching_the_network`
- `tests/lab/test_night_page.py`: 56 failed, first with `TypeError: render_night_page() takes 2 positional arguments but 3 were given`
- `tests/lab/test_night_read.py`: 1 failed, 21 passed, first with an assertion on what is read or drawn. Failing: `test_the_page_written_holds_a_card_for_each_counted_death_as_the_log_tells_it`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -12,6 +12,7 @@ from wowperf.domain.season import Defensives, Externals
 from wowperf.lab.base_measures import PhaseFacts, phase_names
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.card_rows import read_card_rows
+from wowperf.lab.cards import build_deaths
 from wowperf.lab.contact_rows import read_contacts
 from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.database import Connection, records
@@ -295,7 +296,9 @@ def write_night_page(
     opening = build_opening(measures, earlier, note, previous, rows.glossary)
     path = out / f"{name}.html"
     page = build_night_page(rows, contacts)
-    path.write_text(render_night_page(page, opening), encoding="utf-8")
+    path.write_text(
+        render_night_page(page, opening, build_deaths(rows, page)), encoding="utf-8"
+    )
     return NightPageFile(
         path=path, measures=figures, note=source,
         note_status=None if note is None else note.status, left_out=rows.left_out,
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -215,6 +215,11 @@ class KillerRow(Frozen):
     width: float
     classes: tuple[ClassCount, ...]
 
+    @property
+    def key(self) -> str:
+        return killer_key(self.is_fall, self.ability_id)
+
+
 class Tick(Frozen):
     left: float
     clock: str
@@ -436,9 +441,13 @@ def key_figures(pulls: Sequence[PullFacts], deaths: Sequence[DeathFacts]) -> Key
     )
 
 
-def _named_spells(deaths: Sequence[DeathFacts], contacts: ContactsView) -> Mapping[int, str]:
+def _named_spells(
+    deaths: Sequence[DeathFacts], contacts: ContactsView, cards: CardRows
+) -> Mapping[int, str]:
     """Every ability the page names, by id: what killed tonight, what the contacts measure, which
-    may have killed on another night alone, and what came just before them."""
+    may have killed on another night alone, what came just before them, and what hit a player in
+    the last seconds before a death."""
+    hit = {each.ability_id: each.ability for each in cards.hits if each.ability is not None}
     before = {
         each.ability_id: each.ability
         for row in contacts.rows if row.before is not None
@@ -447,7 +456,7 @@ def _named_spells(deaths: Sequence[DeathFacts], contacts: ContactsView) -> Mappi
     measured = {
         row.ability_id: row.ability for row in contacts.rows if row.ability is not None
     }
-    return before | measured | {
+    return hit | before | measured | {
         death.ability_id: death.ability
         for death in deaths
         if death.ability_id is not None and death.ability is not None
@@ -498,7 +507,7 @@ def build_night_page(rows: NightRows, contacts: ContactsView = NO_CONTACTS) -> N
         cascade_percent=round(100 * CASCADE_ROSTER_SHARE),
         cascade_seconds=seconds_text(CASCADE_HALF_WINDOW_MS),
         spells=spell_tips(
-            _named_spells(rows.deaths, contacts), rows.spells,
+            _named_spells(rows.deaths, contacts, rows.cards), rows.spells,
             ((death.ability_id, death.death_class) for death in rows.deaths), rows.glossary,
         ),
         reviewed=rows.glossary.reviewed,
````

Modify `src/wowperf/lab/pages/contacts.html.j2`:

````diff
--- a/src/wowperf/lab/pages/contacts.html.j2
+++ b/src/wowperf/lab/pages/contacts.html.j2
@@ -1,6 +1,7 @@
 {#- The contacts' section of a night page, its part of the method and its tooltips, in French. -#}
 {% import "kit.html.j2" as kit %}
 {% import "opening.html.j2" as start %}
+{% import "deaths.html.j2" as death %}
 {% macro ability(row) %}{{ row.ability or "Capacité non nommée" }}{% endmacro %}
 {% macro phase(row) %}{{ row.phase or "tout le pull" }}{% endmacro %}
 {% macro side(name, tone) %}<span class="nl nt-{{ tone }}"><i class="sw"></i>{{ name }}</span>{% endmacro %}
@@ -110,7 +111,7 @@
 <p class="note">Pas d'écart net avec les endroits où les kills proches sont touchés.</p>
 {% endif %}
 {% endmacro %}
-{% macro section(contacts, spells, opening) %}
+{% macro section(contacts, spells, opening, deaths) %}
 <section class="band" id="contacts">
 <div class="wrap">
 <h2>Trop touchés, ou pas assez solides ?</h2>
@@ -122,6 +123,7 @@
 {{ table(contacts, spells) }}
 {% for block in contacts.blocks %}
 <details class="card ct" id="contact-{{ block.row.measure }}"{% if block.is_open %} open{% endif %}><summary>{{ kit.spell(ability(block.row), block.row.ability_id, spells) }}, {{ phase(block.row) }}</summary>
+{{ death.block_link(deaths, block.row) }}
 {{ why(block, contacts.kills) }}
 {% if block.causes %}
 {{ before(block.row, spells, contacts.kills) }}
````

Create `src/wowperf/lab/pages/deaths.css`:

````css
html{scroll-padding-top:64px}
[hidden]{display:none!important}
.nav{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:0 max(5vw,16px)}
.nav div{max-width:1240px;margin:0 auto;display:flex;gap:24px}
.nav a{padding:12px 0 10px;text-decoration:none;font-weight:600;color:var(--ink2);border-bottom:2px solid transparent}
.nav a[aria-current]{color:var(--ink);border-color:var(--ink)}
.cnt{color:var(--ink2);font-weight:400}
.see{font-size:14px;margin:0 0 10px}
a.dt,a.sg{text-decoration:none}
.vu{outline:3px solid var(--ink);outline-offset:3px;border-radius:6px}
#les-morts .band{padding-top:24px}
.fb,.tbs,.fs{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.fb{gap:12px 24px;margin:12px 0 18px}
.fs{gap:8px 16px}
.tb{font:inherit;font-size:14px;color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:999px;padding:5px 12px;cursor:pointer;white-space:nowrap}
.tb:hover{background:var(--panel)}
.tb[aria-pressed=true]{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink);font-weight:600}
.tb:disabled{opacity:.4;cursor:default}
.filtre .cnt{display:none}
.fs label{font-size:14px;color:var(--ink2)}
.fs select{font:inherit;font-size:14px;color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:5px 8px;margin-left:6px;max-width:190px}
.md{display:grid;grid-template-columns:300px minmax(0,1fr);gap:24px;align-items:start}
.side{position:sticky;top:60px;display:flex;flex-direction:column}
.li{order:2;list-style:none;margin:0;padding:0;overflow:auto;max-height:max(240px,calc(100vh - 290px));border:1px solid var(--line);border-radius:12px;counter-reset:n}
.li li+li{border-top:1px solid var(--rule)}
.li li[data-mort]{counter-increment:n}
.tot{order:1;margin:0 0 8px;font-size:14px;color:var(--ink2)}
.tot::before{content:"Morts affichées : " counter(n)}
.pl{background:var(--panel);font-size:13px;font-weight:700;padding:5px 12px}
.pl span{font-weight:400;color:var(--ink2);margin-left:6px}
.li a{display:grid;grid-template-columns:10px 36px minmax(0,1fr) minmax(0,1.1fr);gap:8px;align-items:center;padding:6px 12px;font-size:13px;text-decoration:none}
.li a .sw{margin:0}
.li .c{color:var(--ink2);font-variant-numeric:tabular-nums}
.li b,.li .s{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.li a:hover{background:var(--panel)}
.li a[aria-current]{background:var(--line)}
.pn{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 12px;max-width:none}
.pn a{margin-left:auto;font-size:14px}
.mort h3{font-size:22px;margin-bottom:8px}
.mort h3 small{font-size:15px;font-weight:400;color:var(--ink2)}
.mort h4{margin:0 0 10px;font-size:15px}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:28px;margin:18px 0}
.lf{position:relative;height:210px;margin:44px 0 0 44px}
.lf svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.lf polyline{fill:none;stroke:var(--k1);stroke-width:2;vector-effect:non-scaling-stroke;stroke-linejoin:round}
.lf polygon{fill:var(--k1);opacity:.12}
.fz{background:var(--k2);opacity:.3}
.lf .fz{position:absolute;top:0;bottom:0;right:0;opacity:.14}
.gl{position:absolute;left:0;right:0;border-top:1px solid var(--line)}
.gl i{position:absolute;right:100%;margin-right:8px;top:-9px;font:13px/18px system-ui;color:var(--ink2);white-space:nowrap}
.hm{position:absolute;width:18px;height:18px;margin-left:-9px;border-radius:4px;background-size:cover;box-shadow:0 0 0 2px var(--bg)}
.ax{position:relative;height:22px;margin:6px 0 8px 44px;font-size:13px;color:var(--ink2)}
.ax span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.vp{white-space:nowrap}
.vp>span{display:inline-block;width:45%;margin-right:8px}
.vp i{display:block;height:10px;border-radius:3px;background:var(--k1)}
.st{display:grid;grid-template-columns:140px minmax(0,1fr);gap:10px;padding:6px 0;border-top:1px solid var(--rule);font-size:14px}
.st>span:first-child{color:var(--ink2)}
.st .ch{white-space:normal}
@media(max-width:1180px){.two{grid-template-columns:minmax(0,1fr)}}
@media(max-width:860px){.md{grid-template-columns:minmax(0,1fr)}.side{position:static}.li{max-height:34vh}}
@media(max-width:600px){.st{grid-template-columns:minmax(0,1fr);gap:4px}.fs select{max-width:none}.vp>span{width:30%}}
````

Create `src/wowperf/lab/pages/deaths.html.j2`:

````jinja
{#- The night's second view, its deaths one card at a time: the bar, the list, the cards, the method. -#}
{% import "kit.html.j2" as kit %}
{% macro player_link(deaths, name, server) %}{% set key = deaths.player_keys.get((name, server)) if deaths %}{% if key %}<a {{ kit.only(player=key) }}>{{ name }}</a>{% else %}{{ name }}{% endif %}{% endmacro %}
{% macro block_link(deaths, row) %}{% set found = deaths.measured.get(row.measure) if deaths %}{% if found %}<p class="see"><a {{ kit.only(killer=row.ability_id, phase=found.phase) }}>{% if found.deaths == 1 %}Voir cette mort{% else %}Voir ces {{ found.deaths }} morts une par une{% endif %}</a></p>{% endif %}{% endmacro %}
{% macro bar(deaths) %}
<nav class="nav" aria-label="Les deux vues de la page"><div><a href="#la-soiree" id="v-soiree">La soirée</a><a href="#les-morts" id="v-morts">Les morts <span class="cnt">{{ deaths.deaths }}</span></a></div></nav>
{% endmacro %}
{% macro state_label(line, own) %}{% if line.state == "ready" %}Prêt, pas pressé{% elif line.state == "unseen" %}Pas touché du pull{% elif line.state == "held" %}Encore actif{% elif line.state == "faded" %}Terminé avant le coup{% elif line.state == "pressed" %}{{ "Pressé juste avant" if own else "Donné juste avant" }}{% elif line.state == "cooldown" %}En recharge{% else %}On ne sait pas{% endif %}{% endmacro %}
{% macro since(state, seconds) %}{% if seconds %}{% if state == "ready" %} · depuis {{ seconds }}{% elif state == "cooldown" %} · encore {{ seconds }}{% else %} · il y a {{ seconds }}{% endif %}{% endif %}{% endmacro %}
{% macro tool_line(line, own) %}
<div class="st"><span>{{ state_label(line, own) }}</span><span>{% for tool in line.tools %}{% set name = kit.consumable_label(tool.ability) %}<span class="ch">{{ kit.icon(tool.icon) }}{% if tool.tip_id %}{{ kit.ask(name, tool.tip_id) }}{% else %}{{ name }}{% endif %}{% if tool.owner %} · {{ tool.owner }}{% endif %}{{ since(line.state, tool.seconds) }}</span> {% endfor %}</span></div>
{% endmacro %}
{% macro curve(card, spells) %}
<h4>Sa vie {{ kit.badge("measured") }}</h4>
{% if card.curve %}
<div class="lf">{% if card.curve.fall_left is not none %}<span class="fz" style="left:{{ card.curve.fall_left }}%"></span>{% endif %}<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><polygon points="{{ card.curve.area }}"/><polyline points="{{ card.curve.line }}"/></svg><span class="gl" style="top:0"><i>100 %</i></span><span class="gl" style="top:50%"><i>50 %</i></span><span class="gl" style="top:100%"><i>0 %</i></span>{% for mark in card.curve.marks %}<span class="hm" style="left:{{ mark.left }}%;top:calc({{ mark.top }}% - {{ 22 + mark.lift }}px);background-image:url({{ mark.icon }})" data-tip="{{ spells[mark.ability_id].tip_id }}"></span>{% endfor %}</div>
<div class="ax"><span style="left:0">−{{ page.run_up_seconds }} s</span><span style="left:50%">−{{ page.run_up_seconds // 2 }} s</span><span style="left:100%">mort</span></div>
{% if card.speed and card.curve.fall_left is not none %}
<p class="note"><i class="sw fz"></i>La fin : {{ kit.hits(card.speed) }}</p>
{% endif %}
{% else %}
<p class="note">Le journal ne donne pas assez souvent sa vie pour la tracer.</p>
{% endif %}
{% endmacro %}
{% macro struck(card, spells) %}
<h4>Ce qui a touché {{ kit.badge("derived") }}</h4>
{% if card.rows %}
<table class="stack">
<thead><tr><th>Sort</th><th class="num">Coups</th><th class="num">Le plus gros</th><th>{{ kit.ask("Vie prise en " ~ page.run_up_seconds ~ " s", "tip-m-taken", false) }}</th>{% if card.has_last %}<th class="num">{{ kit.ask("Dont à la fin", "tip-m-last", false) }}</th>{% endif %}</tr></thead>
<tbody>
{% for row in card.rows %}
<tr><td data-l="Sort">{{ kit.spell(row.ability or "Capacité non nommée", row.ability_id, spells) }}</td><td class="num" data-l="Coups">{{ row.hits }}</td><td class="num" data-l="Le plus gros">{{ row.biggest }} %</td><td class="vp" data-l="Vie prise en {{ page.run_up_seconds }} s"><span><i style="width:{{ row.width }}%"></i></span>{{ row.taken }} %</td>{% if card.has_last %}<td class="num" data-l="Dont à la fin">{% if row.last %}<b>{{ row.last }} %</b>{% else %}—{% endif %}</td>{% endif %}</tr>
{% endfor %}
</tbody>
</table>
{% if card.small %}
<p class="note">Et {{ card.small }} autre{{ "s" if card.small > 1 }} sort{{ "s" if card.small > 1 }} à moins de {{ card_rules.listed_percent }} % d'une vie.</p>
{% endif %}
{% else %}
<p class="note">Le journal n'en dit pas assez : aucun coup sur ces {{ page.run_up_seconds }} secondes, ou pas la vie du joueur.</p>
{% endif %}
{% endmacro %}
{% macro sentence(card) %}
{% if card.first_life %}La vie était à {{ card.first_life }} % à {{ card.first_at }} s de la mort. {% endif %}{% if card.fatal %}Le coup fatal a pris les {{ card.fatal }} % qui restaient. {% endif %}{% if card.taken %}En {{ page.run_up_seconds }} secondes : {{ card.taken }} % d'une vie prise, boucliers compris, {{ card.healed }} % rendus en soins et {{ card.shielded }} % en boucliers.{% endif %}
{% endmacro %}
{% macro draw(card, pull, page) %}
<article class="mort card" id="mort-{{ card.key }}">
<p class="note"><i class="sw k-{{ card.death_class }}"></i>Pull {{ pull.attempt }} · {{ kit.ordinal(card.order) }} mort · {{ card.clock }}{% if card.phase %} · {{ card.phase }}{% endif %} · {{ kit.class_label(card.death_class) }}{% if card.speed %}, {{ kit.hits(card.speed) }}{% endif %}</p>
<h3>{{ card.player }}{% if card.spec %} <small>{{ card.spec }}</small>{% endif %}, {% if card.death_class == "fall" %}chute, aucun coup fatal nommé{% else %}mort sur {{ kit.spell(kit.ability_label(card.ability, card.death_class), card.ability_id, page.spells) }}{% endif %}</h3>
<p>{{ sentence(card) }}</p>
<div class="two">
<div>{{ curve(card, page.spells) }}</div>
<div>{{ struck(card, page.spells) }}</div>
</div>
<div class="two">
<div>
<h4>Ses défensifs {{ kit.badge("inferred") }}</h4>
{% for line in card.own %}
{{ tool_line(line, true) }}
{% else %}
<p class="note">Le journal n'en montre aucun qu'il utilise cette soirée.</p>
{% endfor %}
</div>
<div>
<h4>Ce que les autres pouvaient donner {{ kit.badge("inferred") }}</h4>
{% for line in card.given %}
{{ tool_line(line, false) }}
{% endfor %}
{% set left = card.rest %}
{% if left.cooldown or left.dead or left.unjudged %}
<div class="st"><span>Le reste</span><span>{% if left.cooldown %}{{ left.cooldown }} en recharge{% endif %}{% if left.dead %}{{ ", " if left.cooldown }}{{ left.dead }} dont le porteur était mort{% endif %}{% if left.unjudged %}{{ ", " if left.cooldown or left.dead }}{{ left.unjudged }} dont on ne sait rien{% endif %}</span></div>
{% elif not card.given %}
<p class="note">Le journal n'en montre aucun.</p>
{% endif %}
</div>
</div>
{% if card.each %}
<details><summary>Coup par coup, {{ card.each | length }} coup{{ "s" if card.each | length > 1 }}</summary>
<table>
<thead><tr><th class="num">Avant la mort</th><th>Sort</th><th class="num">Vie prise</th><th class="num">Vie après</th></tr></thead>
<tbody>
{% for hit in card.each %}
<tr><td class="num">{{ hit.before }} s</td><td>{{ kit.spell(hit.ability or "Capacité non nommée", hit.ability_id, page.spells) }}</td><td class="num">{{ hit.taken }} %</td><td class="num">{% if hit.life %}{{ hit.life }} %{% else %}—{% endif %}</td></tr>
{% endfor %}
</tbody>
</table>
</details>
{% endif %}
</article>
{% endmacro %}
{% macro picker(label, id, every, choices) %}<label>{{ label }} <select id="{{ id }}"><option value="">{{ every }}</option>{% for choice in choices %}<option value="{{ choice.key }}">{{ choice.label }}</option>{% endfor %}</select></label>{% endmacro %}
{% macro view(deaths, page) %}
<div id="les-morts">
<section class="band">
<div class="wrap">
<h2>Les morts de la soirée</h2>
<div class="fb">
<div class="tbs" role="group" aria-label="Le type de mort">{% for each in page.classes if each.count %}<button type="button" class="tb" data-type="{{ each.death_class }}" aria-pressed="false" data-tip="tip-c-{{ each.death_class }}"><i class="sw k-{{ each.death_class }}"></i>{{ kit.class_label(each.death_class) }} <span class="cnt">{{ each.count }}</span></button>{% endfor %}</div>
<div class="fs">{{ picker("Joueur", "f-joueur", "Tous", deaths.players) }}<label>Mort sur <select id="f-sort"><option value="">Tout</option>{% for killer in page.killers %}<option value="{{ killer.key }}">{% if killer.is_fall %}Chute{% else %}{{ killer.ability or "Capacité non nommée" }}{% endif %}</option>{% endfor %}</select></label>{% if deaths.phases %}{{ picker("Phase", "f-phase", "Toutes", deaths.phases) }}{% endif %}<button type="button" class="tb" id="f-tout" hidden>Tout réafficher</button></div>
</div>
<div class="md">
<nav class="side" aria-label="La liste des morts">
<ol class="li">
{% for pull in deaths.pulls %}
<li class="pl" data-pull="{{ pull.attempt }}">Pull {{ pull.attempt }} <span>{{ pull.duration }}, {% if pull.kill %}kill{% elif pull.boss_percent %}wipe à {{ pull.boss_percent }} %{% else %}wipe{% endif %}</span></li>
{% for card in pull.cards %}
<li data-mort="{{ card.key }}" data-pull="{{ pull.attempt }}" data-type="{{ card.death_class }}" data-joueur="{{ card.player_key }}" data-sort="{{ card.killer_key }}" data-phase="{{ card.phase_key }}"><a href="#mort-{{ card.key }}"><i class="sw k-{{ card.death_class }}"></i><span class="c">{{ card.clock }}</span><b>{{ card.player }}</b><span class="s">{% if card.death_class == "fall" %}Chute{% else %}{{ kit.icon(page.spells[card.ability_id].icon if card.ability_id in page.spells else none) }}{{ card.ability or "Capacité non nommée" }}{% endif %}</span></a></li>
{% endfor %}
{% endfor %}
</ol>
<p class="tot"></p>
</nav>
<div>
<p class="pn"><button type="button" class="tb" id="f-avant">← Précédente</button><button type="button" class="tb" id="f-apres">Suivante →</button><a href="#la-soiree">Revenir à la soirée</a></p>
{% for pull in deaths.pulls %}
{% for card in pull.cards %}
{{ draw(card, pull, page) }}
{% endfor %}
{% endfor %}
</div>
</div>
</div>
</section>
</div>
{% endmacro %}
{% macro method() %}
<li><b>Les fiches des morts.</b> Une fiche lit les {{ page.run_up_seconds }} secondes d'avant la mort, ou depuis la mort précédente du joueur si elle est plus proche. Sa vie est celle que le journal écrit sur les coups qu'il prend : chaque coup donne la vie qu'il trouve et celle qu'il laisse, et rien n'est calculé entre deux. Un coup dont le journal ne dit pas la vie est dans les tableaux, pas sur la courbe. La vie du début, plus les soins, moins les coups, ne tombe pas toujours à zéro : des soins arrivent avant la première vie lue, et la vie maximale change en cours de route. Une part d'une vie compte ce que les boucliers ont pris, et pas l'excès du coup fatal. La fin, ce sont les coups qui ont pris les derniers {{ class_rules.window_percent }} % de la vie, ceux qui rangent la mort par sa vitesse ; pour une mécanique mortelle ou un one-shot, c'est le coup fatal seul. La première ligne du tableau est donc ce qui a le plus compté à la fin, et pas toujours le sort que la mort nomme.</li>
<li><b>Ce que les autres pouvaient donner.</b> Un défensif d'un autre joueur est « prêt » sans dire s'il était à portée : le journal ne donne pas la distance. « Pas touché du pull » n'est écrit que si son porteur s'en sert à une autre mort comptée de la soirée. Un porteur est mort quand il l'est déjà dans le pull et n'a rien lancé depuis. Une fiche dit ce qui était là, jamais ce qui aurait sauvé.</li>
{% endmacro %}
{% macro tips(deaths) %}
{% set cards = deaths.pulls | map(attribute="cards") | sum(start=()) | selectattr("rows") | list %}
{% if cards %}
{% call kit.tip("tip-m-taken") %}Tous ses coups sur ces {{ page.run_up_seconds }} secondes, boucliers compris, en part d'une vie. Des soins ont pu en rendre entre deux coups : le total peut dépasser 100 %.{% endcall %}
{% endif %}
{% if cards | selectattr("has_last") | list %}
{% call kit.tip("tip-m-last") %}La part de ces coups dans la fin de la vie : les derniers {{ class_rules.window_percent }} %, ou le coup fatal seul pour une mort en un coup.{% endcall %}
{% endif %}
{% endmacro %}
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -8,8 +8,9 @@
 {% macro class_name(death_class) %}<i class="sw k-{{ death_class }}"></i>{{ ask(class_label(death_class), "tip-c-" ~ death_class) }}{% endmacro %}
 {% macro class_legend(counts, confidence) %}<p class="legend">{% for each in counts %}<span>{{ class_name(each.death_class) }} <b>{{ each.count }}</b></span>{% endfor %}{{ badge(confidence) }}</p>{% endmacro %}
 {% macro class_tips(classes) %}{% for each in classes %}{% call tip("tip-c-" ~ each) %}<b>{{ class_label(each) }}</b><br>{{ class_rule(each) }}{% endcall %}{% endfor %}{% endmacro %}
-{% macro class_part(death_class, count, tip_id, stop=false) %}<span class="sg k-{{ death_class }}" style="flex:{{ count }}"{% if stop %} tabindex="0"{% endif %} role="img" aria-label="{{ class_label(death_class) }}, {{ count }}" data-tip="{{ tip_id }}">{{ count }}</span>{% endmacro %}
-{% macro class_bar(counts, width) %}<span class="sb" style="width:{{ width }}%">{% for each in counts %}{{ class_part(each.death_class, each.count, "tip-c-" ~ each.death_class) }}{% endfor %}</span>{% endmacro %}
+{% macro class_part(death_class, count, tip_id, stop=false, link="") %}<{{ "a " ~ link if link else "span" }} class="sg k-{{ death_class }}" style="flex:{{ count }}"{% if stop and not link %} tabindex="0"{% endif %}{% if not link %} role="img"{% endif %} aria-label="{{ class_label(death_class) }}, {{ count }}" data-tip="{{ tip_id }}">{{ count }}</{{ "a" if link else "span" }}>{% endmacro %}
+{% macro only(type="", player="", killer="", phase="") %}href="#les-morts" data-only-type="{{ type }}" data-only-joueur="{{ player }}" data-only-sort="{{ killer }}" data-only-phase="{{ phase }}"{% endmacro %}
+{% macro class_bar(counts, width, killer) %}<span class="sb" style="width:{{ width }}%">{% for each in counts %}{{ class_part(each.death_class, each.count, "tip-c-" ~ each.death_class, link=only(type=each.death_class, killer=killer)) }}{% endfor %}</span>{% endmacro %}
 {% macro parts_bar(parts) %}<span class="sb">{% for part in parts %}{{ class_part(part.death_class, part.count, part.tip_id, true) }}{% endfor %}</span>{% endmacro %}
 {% macro class_line(counts) %}{% for each in counts %}{{ class_label(each.death_class) }} : {{ each.count }}{% if not loop.last %}<br>{% endif %}{% endfor %}{% endmacro %}
 {% macro hits(speed) %}{{ speed.hits }} coup{% if speed.hits != 1 %}s {% if speed.took %}en {{ speed.took }} s{% else %}au même instant{% endif %}{% endif %}{% endmacro %}
@@ -28,7 +29,7 @@
 {% macro figure(value, label, confidence, note="", past="") %}<div class="fig1"><b>{{ value }}</b><span>{{ label }} {{ badge(confidence) }}</span>{% if note %}<small>{{ note }}</small>{% endif %}{{ past }}</div>{% endmacro %}
 {% macro spread_figure(spread, label, confidence, empty, past="") %}{% if spread %}<div class="fig1"><b>{{ spread.median }}</b><span>{{ label }}, médiane {{ badge(confidence) }}</span><small>{% if spread.count == 1 %}sur un seul pull{% else %}de {{ spread.low }} à {{ spread.high }}, sur {{ spread.count }} pulls{% endif %}</small>{{ past }}</div>{% else %}<div class="fig1"><b>—</b><span>{{ label }} {{ badge(confidence) }}</span><small>{{ empty }}</small>{{ past }}</div>{% endif %}{% endmacro %}
 {% macro tip(id) %}<div class="tipc" id="{{ id }}" role="tooltip" hidden>{{ caller() }}</div>{% endmacro %}
-{% macro mark(tip_id, left, death_class, label, emphasis=false) %}<span class="dt k-{{ death_class }}{% if emphasis %} loss{% endif %}" style="left:{{ left }}%" tabindex="0" role="img" aria-label="{{ label }}" data-tip="{{ tip_id }}"></span>{% endmacro %}
+{% macro mark(tip_id, left, death_class, label, address, emphasis=false) %}<a href="{{ address }}" class="dt k-{{ death_class }}{% if emphasis %} loss{% endif %}" style="left:{{ left }}%" aria-label="{{ label }}" data-tip="{{ tip_id }}"></a>{% endmacro %}
 {% macro night_label(night) %}<span class="nl nt-{{ night.tone }}"><i class="sw"></i>{{ night.label }}</span>{% endmacro %}
 {% macro column_name(column) %}{% if column.night %}Nous, {{ column.night.label }}{% elif column.tone == "kills" %}Kills proches{% else %}Les plus rapides{% endif %}{% endmacro %}
 {% macro column_label(column) %}<span class="nl nt-{{ column.tone }}"><i class="sw"></i>{{ column_name(column) }}</span>{% endmacro %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -1,6 +1,7 @@
 {% import "kit.html.j2" as kit %}
 {% import "opening.html.j2" as start %}
 {% import "contacts.html.j2" as contact %}
+{% import "deaths.html.j2" as death with context %}
 <!DOCTYPE html>
 <html lang="fr">
 <head>
@@ -11,12 +12,17 @@
 {% include "theme.css" %}
 {% include "opening.css" %}
 {% include "contacts.css" %}
+{% include "deaths.css" %}
 {% for mechanic in mechanics %}
 {% include mechanic.name ~ "/style.css" %}
 {% endfor %}
 </style>
 </head>
 <body>
+{% if deaths %}
+{{ death.bar(deaths) }}
+{% endif %}
+<div id="la-soiree">
 <header class="band" id="haut">
 <div class="wrap top">
 <div>
@@ -51,14 +57,14 @@
 <div class="axis"><span></span><div class="ticks">{% for tick in page.ticks %}<span style="left:{{ tick.left }}%">{{ tick.clock }}</span>{% endfor %}</div><span></span></div>
 <div class="rows">
 {% for pull in page.pulls %}
-<div class="row" data-tip="{{ pull.tip_id }}"><span class="n">{{ pull.attempt }}</span><span class="trk"><span class="seg {{ 'kill' if pull.kill else 'wipe' }}" style="left:0;width:{{ pull.width }}%"></span>{% if pull.lost_left is not none %}<span class="lost" style="left:{{ pull.lost_left }}%"></span>{% endif %}{% for mark in pull.marks %}{{ kit.mark(mark.tip_id, mark.left, mark.death_class, mark.player ~ ", " ~ (kit.class_label(mark.death_class) | lower) ~ ", " ~ mark.clock, mark.is_loss) }}{% endfor %}</span><span class="r">{{ pull.duration }} <b>{% if pull.kill %}kill{% else %}wipe{% endif %}</b></span></div>
+<div class="row" data-tip="{{ pull.tip_id }}"><span class="n">{{ pull.attempt }}</span><span class="trk"><span class="seg {{ 'kill' if pull.kill else 'wipe' }}" style="left:0;width:{{ pull.width }}%"></span>{% if pull.lost_left is not none %}<span class="lost" style="left:{{ pull.lost_left }}%"></span>{% endif %}{% for mark in pull.marks %}{{ kit.mark(mark.tip_id, mark.left, mark.death_class, mark.player ~ ", " ~ (kit.class_label(mark.death_class) | lower) ~ ", " ~ mark.clock, "#mort-" ~ pull.attempt ~ "-" ~ mark.order, mark.is_loss) }}{% endfor %}</span><span class="r">{{ pull.duration }} <b>{% if pull.kill %}kill{% else %}wipe{% endif %}</b></span></div>
 {% endfor %}
 </div>
 </div>
 <div class="card chart" id="tueurs">
 <h3>Ce qui tue avant la perte {{ kit.badge("derived") }}</h3>
 {% for killer in page.killers %}
-<div class="kr"><span>{% if killer.is_fall %}Chute, aucun coup fatal nommé{% else %}{{ kit.spell(killer.ability or "Capacité non nommée", killer.ability_id, page.spells) }}{% endif %}</span><span>{{ kit.class_bar(killer.classes, killer.width) }}</span><b>{{ killer.deaths }}</b></div>
+<div class="kr"><span>{% if killer.is_fall %}Chute, aucun coup fatal nommé{% else %}{{ kit.spell(killer.ability or "Capacité non nommée", killer.ability_id, page.spells) }}{% endif %}</span><span>{{ kit.class_bar(killer.classes, killer.width, killer.key) }}</span><b><a {{ kit.only(killer=killer.key) }}>{{ killer.deaths }}</a></b></div>
 {% else %}
 <p class="note">Aucune mort comptée.</p>
 {% endfor %}
@@ -76,7 +82,7 @@
 </div>
 </div>
 </section>
-{{ contact.section(page.contacts, page.spells, opening) }}
+{{ contact.section(page.contacts, page.spells, opening, deaths) }}
 <section class="band alt" id="defensifs">
 <div class="wrap">
 <h2>Défensifs à chaque mort</h2>
@@ -88,7 +94,7 @@
 <thead><tr><th>Joueur</th><th class="num">Morts {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Défensif prêt, pas utilisé", "tip-h-ready") }} {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("Défensif pas touché du pull", "tip-h-untouched") }} {{ kit.badge("inferred") }}</th><th>{{ kit.ask("Lesquels", "tip-h-which") }} {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("Défensif actif", "tip-h-active") }} {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("Tous déjà utilisés", "tip-h-used") }} {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("On ne sait pas", "tip-h-unknown") }} {{ kit.badge("inferred") }}</th></tr></thead>
 <tbody>
 {% for row in page.defensives.rows %}
-<tr><td data-l="Joueur">{{ row.player }}</td>{{ tool_counts(row) }}</tr>
+<tr><td data-l="Joueur">{{ death.player_link(deaths, row.player, row.server) }}</td>{{ tool_counts(row) }}</tr>
 {% else %}
 <tr><td colspan="8">Aucune mort comptée.</td></tr>
 {% endfor %}
@@ -103,7 +109,7 @@
 <thead><tr><th>Joueur</th><th>Défensif</th><th class="num">Morts {{ kit.badge("derived") }}</th><th class="num">Prêt, pas utilisé {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("Encore actif", "tip-h-held") }} {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Terminé avant le coup", "tip-h-faded") }} {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("En recharge", "tip-h-cooldown") }} {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("On ne sait pas", "tip-h-unsure") }} {{ kit.badge("derived") }}</th><th class="num">Pas touché du pull {{ kit.badge("measured") }}</th></tr></thead>
 <tbody>
 {% for row in page.pooled %}
-<tr><td data-l="Joueur">{{ row.player }}</td><td data-l="Défensif">{{ own_tool(row, row) }}</td><td class="num" data-l="Morts">{{ row.deaths }}</td><td class="num" data-l="Prêt, pas utilisé">{{ kit.value(row.ready) }}</td><td class="num" data-l="Encore actif">{{ kit.value(row.held) }}</td><td class="num" data-l="Terminé avant le coup">{{ kit.value(row.faded) }}</td><td class="num" data-l="En recharge">{{ kit.value(row.cooldown) }}</td><td class="num" data-l="On ne sait pas">{{ kit.value(row.unknown) }}</td><td class="num" data-l="Pas touché du pull">{{ kit.value(row.unseen) }}</td></tr>
+<tr><td data-l="Joueur">{{ death.player_link(deaths, row.player, row.server) }}</td><td data-l="Défensif">{{ own_tool(row, row) }}</td><td class="num" data-l="Morts">{{ row.deaths }}</td><td class="num" data-l="Prêt, pas utilisé">{{ kit.value(row.ready) }}</td><td class="num" data-l="Encore actif">{{ kit.value(row.held) }}</td><td class="num" data-l="Terminé avant le coup">{{ kit.value(row.faded) }}</td><td class="num" data-l="En recharge">{{ kit.value(row.cooldown) }}</td><td class="num" data-l="On ne sait pas">{{ kit.value(row.unknown) }}</td><td class="num" data-l="Pas touché du pull">{{ kit.value(row.unseen) }}</td></tr>
 {% else %}
 <tr><td colspan="9">Aucun défensif vu à une mort comptée.</td></tr>
 {% endfor %}
@@ -119,7 +125,7 @@
 <thead><tr><th>Joueur</th><th class="num">{{ kit.ask("Morts jugées", "tip-h-judged") }} {{ kit.badge("derived") }}</th><th class="num">Prêt, pas bu {{ kit.badge("inferred") }}</th><th class="num">Bu juste avant {{ kit.badge("inferred") }}</th><th class="num">En recharge {{ kit.badge("inferred") }}</th><th>Lesquels étaient prêts {{ kit.badge("inferred") }}</th></tr></thead>
 <tbody>
 {% for row in drinks.rows %}
-<tr><td data-l="Joueur">{{ row.player }}</td><td class="num" data-l="Morts jugées">{{ row.deaths }}</td><td class="num" data-l="Prêt, pas bu">{{ kit.value(row.ready) }}</td><td class="num" data-l="Bu juste avant">{{ kit.value(row.drunk) }}</td><td class="num" data-l="En recharge">{{ kit.value(row.cooldown) }}</td><td data-l="Lesquels étaient prêts">{% for tool in row.named %}{{ kit.chip(tool, kit.consumable_label(tool.ability)) }}{% if not loop.last %} {% endif %}{% endfor %}</td></tr>
+<tr><td data-l="Joueur">{{ death.player_link(deaths, row.player, row.server) }}</td><td class="num" data-l="Morts jugées">{{ row.deaths }}</td><td class="num" data-l="Prêt, pas bu">{{ kit.value(row.ready) }}</td><td class="num" data-l="Bu juste avant">{{ kit.value(row.drunk) }}</td><td class="num" data-l="En recharge">{{ kit.value(row.cooldown) }}</td><td data-l="Lesquels étaient prêts">{% for tool in row.named %}{{ kit.chip(tool, kit.consumable_label(tool.ability)) }}{% if not loop.last %} {% endif %}{% endfor %}</td></tr>
 {% endfor %}
 </tbody>
 </table>
@@ -151,6 +157,9 @@
 {% endif %}
 <li><b>Défensifs.</b> Chaque défensif est jugé à la mort. Utilisé dans les {{ page.run_up_seconds }} secondes qui la précèdent, il est encore actif au coup fatal, ou terminé avant ; sinon il est prêt, ou en recharge s'il avait servi trop récemment pour être revenu. Prêt et en recharge supposent les temps de recharge de la liste du projet, sans réduction de talent. Pas touché du pull : le joueur s'en sert dans un autre pull où il meurt, donc il l'avait sans doute, mais un talent peut changer d'un pull à l'autre. On ne sait pas : pressé sans que le journal dise s'il tenait encore, ou une recharge qui remonte avant le début du pull, où un usage aurait pu la vider. Un consommable n'est jugé que s'il a été bu dans le pull, et si sa recharge y tient entière. L'infobulle d'un défensif liste les morts où il était prêt, ou pas touché du pull, avec ce qui a tué : prêt ne veut pas dire qu'il aurait sauvé. Sa recharge est celle de la liste du projet le jour où la page est écrite.{% if page.defensives_reviewed %} Les phrases sur les défensifs sont écrites à la main, et relues le {{ page.defensives_reviewed }}.{% endif %}</li>
 <li><b>Réduction d'un défensif.</b> Calculée sur les coups de monstres que le joueur a reçus dans nos pulls, à tous les boss, jusqu'à {{ reduction_rules.near_days }} jours avant ou après cette soirée : ce qui reste d'un coup une fois réduit, bouclier et overkill compris, avec ce défensif seul, contre sans aucun. Par capacité, par soirée et par spécialisation, coups de zone à part, il faut {{ reduction_rules.covered_hits }} coups avec et {{ reduction_rules.bare_hits }} sans ; puis la médiane d'au moins {{ reduction_rules.pairs }} de ces écarts, et rien si leur moitié centrale s'étale sur plus de {{ reduction_rules.spread_points }} points. Un effet hors des listes du projet, lancé en même temps, peut fausser le chiffre. Le chiffre ne compte ni les coups esquivés, parés ou déviés, ni la vie qu'un défensif ajoute : la page ne dit donc pas « trop peu » d'un défensif qui fait aussi cela. « Aurait suffi » : le défensif aurait enlevé au coup fatal plus que son overkill ; sinon, « trop peu ». C'est ce coup-là seulement : le suivant pouvait tuer, et pressé plus tôt, le défensif aurait aussi réduit ceux d'avant. L'infobulle n'en dit rien sans chiffre, sans overkill dans le journal, ou pour un défensif contre la seule magie, car la base ne garde pas l'école d'un coup.</li>
+{% if deaths %}
+{{ death.method() }}
+{% endif %}
 {% if page.contacts.rows %}
 {{ contact.method(page.contacts, opening) }}
 {% endif %}
@@ -164,6 +173,10 @@
 </div>
 </section>
 <footer class="band"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab night</code>, depuis la base locale du lab.</p></div></footer>
+</div>
+{% if deaths %}
+{{ death.view(deaths, page) }}
+{% endif %}
 <div class="tips">
 {{ start.tips(opening) }}
 {% call kit.tip("tip-h-counted") %}Les morts jusqu'à la perte du pull, la {{ kit.ordinal(page.call_deaths) }} comprise{% if page.suicide == "fall" %}, mais pas la chute qui date un appel{% endif %}. Celles d'après, quand le raid saute, ne comptent pas.{% endcall %}
@@ -185,6 +198,9 @@
 {{ kit.class_tips(page.classes | map(attribute="death_class")) }}
 {{ kit.spell_tips(page.spells, "cette soirée") }}
 {{ contact.tips(page.contacts) }}
+{% if deaths %}
+{{ death.tips(deaths) }}
+{% endif %}
 {% macro places(deaths) %}{% for each in deaths %}<br>pull {{ each.attempt }} à {{ each.clock }}, {{ kit.ability_label(each.ability, each.death_class) }}{% if each.enough is not none %} : {% if each.enough %}aurait suffi{% else %}trop peu{% endif %}{% endif %}{% endfor %}{% endmacro %}
 {% for each in page.defensive_tips.values() %}
 {% call kit.tip(each.tip_id) %}<b>{{ each.name }}</b> · {{ kit.badge_word("inferred") }}{% if each.ready or each.untouched %}, sur cette soirée{% endif %}{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.reductions %}<br>Réduction, d'après ses coups reçus ces semaines-là : {{ each.reductions | join(" ou ") }}, talents compris{% elif each.reductions is not none %}<br>Réduction : pas assez de coups comparables pour la calculer{% endif %}{% if each.cooldowns %}<br>Recharge de base : {{ each.cooldowns | join(" ou ") }}, sans les talents{% endif %}{% if each.ready %}<br>Prêt à {{ each.ready | length }} mort{{ "s" if each.ready | length > 1 }} :{{ places(each.ready) }}{% endif %}{% if each.untouched %}<br>Pas touché du pull à {{ each.untouched | length }} mort{{ "s" if each.untouched | length > 1 }} :{{ places(each.untouched) }}{% endif %}{% if each.judged %}<br>« Aurait suffi » et « trop peu » : contre le coup fatal seul, pas contre le suivant.{% endif %}{% endcall %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -7,6 +7,7 @@ from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, St
 
 from wowperf.lab import mechanics
 from wowperf.lab.boss_model import BossPage
+from wowperf.lab.cards import CARD_RULES, DeathsView
 from wowperf.lab.contacts_model import CONTACT_RULES
 from wowperf.lab.death_classes import CLASS_RULES
 from wowperf.lab.figures import is_zero
@@ -42,13 +43,17 @@ def environment() -> Environment:
     made.globals["class_rules"] = CLASS_RULES
     made.globals["contact_rules"] = CONTACT_RULES
     made.globals["reduction_rules"] = REDUCTION_RULES
+    made.globals["card_rules"] = CARD_RULES
     made.tests["zero"] = is_zero
     return made
 
 
-def render_night_page(page: NightPage, opening: Opening) -> str:
-    """One self-contained page: one inline script that only shows and places tooltips."""
-    return environment().get_template("night.html.j2").render(page=page, opening=opening)
+def render_night_page(page: NightPage, opening: Opening, deaths: DeathsView | None) -> str:
+    """One self-contained page: one inline script that only shows, hides and places what is on
+    it. `deaths` is its second view, None on a night with no death to show."""
+    return environment().get_template("night.html.j2").render(
+        page=page, opening=opening, deaths=deaths
+    )
 
 
 def render_boss_page(page: BossPage) -> str:
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,905 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/night.py \
  src/wowperf/lab/night_model.py \
  src/wowperf/lab/pages/contacts.html.j2 \
  src/wowperf/lab/pages/deaths.css \
  src/wowperf/lab/pages/deaths.html.j2 \
  src/wowperf/lab/pages/kit.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/render.py \
  tests/lab/openings.py \
  tests/lab/test_deaths_page.py \
  tests/lab/test_kit.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_night_page.py \
  tests/lab/test_night_read.py
```

Commit message:

```
Draw the deaths on the night page

The raid leader talks to one player about one death, and the page had
nothing to show for it. One file with two views keeps every link inside
the page, so it still works when someone is sent the file.
```

### Task 4: Show one death at a time, and the deaths chosen

The script: one view, one card, the deaths that fit the four choices, and the way back to the link that
was left. The address says what is on screen, so the browser's own back works, and `#mort-22-1` opens on
that card. The end-to-end test gains two assertions, and `CLAUDE.md` says what changed.

**Files:**
- Create: `src/wowperf/lab/pages/deaths.js`
- Modify: `CLAUDE.md`, `src/wowperf/lab/pages/night.html.j2`
- Test: `tests/e2e/test_lab_e2e.py`, `tests/lab/test_deaths_page.py`

**Interfaces:**
- Consumes: Task 3's ids and `data-` attributes
- Produces:
  - `pages/deaths.js`, included in the page's one script where there are deaths

- [ ] **Step 1: Write the tests**

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -4,6 +4,7 @@
 import json
 from collections import Counter
 from pathlib import Path
+from statistics import median
 from typing import Any
 
 import pytest
@@ -58,6 +59,36 @@ query DamageDoneTargetTable(
 }
 """
 
+# What is left of a life at each counted death, as a share of it: the life at the player's first
+# reading of the last ten seconds, plus the healing since, less the damage since. The product never
+# sums it: it is the check that a death card reads the hits and the healing whole.
+BALANCE_QUERY = """
+WITH own AS (
+  SELECT d.fight_id, d.death_order, d.actor_id, d.ts AS died_ts, t.ts, t.seq,
+         coalesce(t.amount, 0) AS lost, t.max_hit_points AS most,
+         CASE WHEN t.resource_actor = 2 THEN t.hit_points END AS life
+  FROM death_kinds d
+  JOIN damage_taken t
+    ON t.report_code = d.report_code AND t.fight_id = d.fight_id AND t.target_id = d.actor_id
+   AND t.ts BETWEEN d.ts - 10000 AND d.ts
+  WHERE d.before_loss
+),
+opening AS (
+  SELECT fight_id, death_order, actor_id, died_ts, min(ts) AS since,
+         arg_min(life + lost, (ts, seq)) AS life, max(most) AS most
+  FROM own WHERE life IS NOT NULL
+  GROUP BY fight_id, death_order, actor_id, died_ts
+)
+SELECT (o.life
+        + coalesce((SELECT sum(h.amount) FROM healing h
+                    WHERE h.event_type = 'heal' AND h.fight_id = o.fight_id
+                      AND h.target_id = o.actor_id AND h.ts > o.since AND h.ts <= o.died_ts), 0)
+        - (SELECT sum(w.lost) FROM own w
+           WHERE w.fight_id = o.fight_id AND w.death_order = o.death_order AND w.ts >= o.since)
+       ) / o.most
+FROM opening o
+"""
+
 
 def measures_in(path: Path) -> dict[str, dict[str, Any]]:
     """Each measure of a measures file, by its key."""
@@ -356,6 +387,10 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
             "AND p.actor_id = t.target_id "
             "WHERE t.resource_actor = 2 AND t.x IS NOT NULL AND t.y IS NOT NULL"
         ).fetchall()
+        [(counted,)] = con.execute(
+            "SELECT count(*) FROM death_kinds WHERE before_loss"
+        ).fetchall()
+        left = [float(share) for (share,) in con.execute(BALANCE_QUERY).fetchall()]
     finally:
         con.close()
     source = note_path(tmp_path / "notes", MYTHIC_REPORT, 3492)
@@ -414,6 +449,10 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
     assert contacts.kills == 0 and not any(each.is_marked for each in contacts.abilities)
     touched = "Trop touchés, ou pas assez solides ?" in html
     assert touched
+    # Each counted death has its card, and the log's life, healing and hits come back to nought at
+    # the death. Not at every one: a maximum life that changes on the way moves the sum.
+    assert html.count('<article class="mort card"') == counted > 0
+    assert left and abs(median(left)) <= 0.05
     # The page opens on the note, its figures the eggs' own as the measures file writes them.
     assert page.note_status is NoteStatus.DRAFT
     [lost] = measures_in(page.measures)["eggs.lost.1"]["nights"]
````

Modify `tests/lab/test_deaths_page.py`:

````diff
--- a/tests/lab/test_deaths_page.py
+++ b/tests/lab/test_deaths_page.py
@@ -2,6 +2,7 @@
 # ABOUTME: Each link of the night names as many deaths as it opens, and a card says what it knows.
 
 import re
+from pathlib import Path
 
 import pytest
 
@@ -15,8 +16,10 @@ from wowperf.lab.card_rows import CardRows, ExternalFacts, HitFacts
 from wowperf.lab.cards import LISTED_PERCENT
 from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.night_model import NightRows
+from wowperf.lab.pages import render
 
 FIELDS = ("type", "joueur", "sort", "phase")
+SCRIPT = Path(render.__file__).with_name("deaths.js").read_text(encoding="utf-8")
 
 
 def said(html: str) -> str:
@@ -377,11 +380,25 @@ def test_a_boss_that_names_no_phase_has_no_list_of_them() -> None:
     assert "f-joueur" in html
 
 
+def test_the_script_looks_for_nothing_the_page_does_not_hold() -> None:
+    """A name changed on one side alone would leave the page dead with no test to say so."""
+    ids = set(re.findall(r'byId\("([a-z-]+)"\)', SCRIPT))
+
+    assert {"la-soiree", "les-morts", "f-tout", "f-avant", "f-apres"} <= ids
+    assert {each for each in ids if f'id="{each}"' not in PAGE} == set()
+    for field in ("joueur", "sort", "phase"):
+        assert f'id="f-{field}"' in PAGE
+    for each in re.findall(r'all\("([^"]+)"\)', SCRIPT):
+        name = each.strip("[].").removeprefix("tbs ").removesuffix(" button")
+        assert name in PAGE
+
+
 def test_a_night_nobody_died_on_has_no_second_view() -> None:
     html = night_html(night_rows(pulls=[pull_facts(1, start_s=1_000, length_s=300)]))
 
     assert_self_contained(html)
-    for left_out in ('id="les-morts"', '"#les-morts"', 'class="nav"', "Les fiches des morts"):
+    for left_out in ('id="les-morts"', '"#les-morts"', 'class="nav"', "Les fiches des morts",
+                     "hashchange"):
         assert left_out not in html
 
 
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_deaths_page.py
```

Expected, as observed file by file:

- `tests/lab/test_deaths_page.py`: does not import, `FileNotFoundError: [Errno 2] No such file or directory`, on `deaths.js`

- [ ] **Step 3: Write the code**

Modify `CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -337,7 +337,7 @@ table says otherwise:
 | Page language | English | French |
 | Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
 | A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
-| The page's script | shows, hides and highlights; the page hides nothing before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); `tests/lab/page_rules.py` holds the lab's pages to the rest |
+| The page's script | shows, hides and highlights; the page hides nothing before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of two views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs; `tests/lab/page_rules.py` holds the lab's pages to the rest |
 
 The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
 outside `src/wowperf/lab/` that may, to register its commands. DuckDB is imported under
@@ -377,6 +377,10 @@ each measured ability into how often it hits us and how often a hit kills, and s
 beside how many players it finds already hurt, and what they had taken in the ten seconds before, on any
 boss.
 
+A **death card** (`cards.py`) shows the ten seconds before one counted death: the life the log states,
+what each ability took, what the player still had, and what the others could have given. It describes
+and never judges: `ready` does not say that it would have saved them, nor that they were within reach.
+
 ## Commands
 
 `uv` is the only Python toolchain used here — no pip, no poetry, no hand-managed virtualenv.
@@ -398,7 +402,7 @@ boss.
 | `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it |
 | `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover; offline, spends nothing |
 | `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file; it takes minutes; offline, spends nothing |
-| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, and what each player still had at each of their deaths, one row per player; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, and what each player still had at each of their deaths, one row per player; behind a second tab, one card per counted death, reached from every mark, bar and player of the night that counts it, and chosen by type of death, player, ability and phase; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, without auras, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, and no guild, server or player is named |
 | `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes and the pages already written stay; without `--yes` it only counts what would go; for good, since a kill fetched again spends quota, and a night's note that quotes the kills is then refused; offline, spends nothing |
````

Create `src/wowperf/lab/pages/deaths.js`:

````javascript
(function () {
  var byId = function (id) { return document.getElementById(id); };
  var all = function (what) { return [].slice.call(document.querySelectorAll(what)); };
  var night = byId("la-soiree");
  var deaths = byId("les-morts");
  var rows = all("[data-mort]");
  var heads = all(".pl");
  var buttons = all(".tbs button");
  var fields = ["type", "joueur", "sort", "phase"];
  // A boss that names no phase has no list of them.
  var lists = ["joueur", "sort", "phase"].filter(function (field) { return byId("f-" + field); });
  var only = {};
  var open = null;
  var from = null;

  function link(row) { return row.querySelector("a"); }
  function card(row) { return byId("mort-" + row.getAttribute("data-mort")); }
  function shown() { return rows.filter(function (row) { return !row.hidden; }); }
  function fits(row, but) {
    return fields.every(function (field) {
      return field === but || !only[field] || row.getAttribute("data-" + field) === only[field];
    });
  }
  // Whether choosing `value` for `field` would leave a death, the other choices kept.
  function leaves(field, value) {
    return rows.some(function (row) {
      return row.getAttribute("data-" + field) === value && fits(row, field);
    });
  }
  function pick(row) {
    if (open) {
      card(open).hidden = true;
      link(open).removeAttribute("aria-current");
    }
    open = row;
    if (open) {
      card(open).hidden = false;
      link(open).setAttribute("aria-current", "true");
      if (!deaths.hidden) { open.scrollIntoView({ block: "nearest" }); }
    }
    var list = shown();
    var at = list.indexOf(open);
    byId("f-avant").disabled = at < 1;
    byId("f-apres").disabled = at < 0 || at === list.length - 1;
  }
  // Show the deaths that fit what is chosen, and keep the open card where it is one of them.
  function apply() {
    rows.forEach(function (row) { row.hidden = !fits(row); });
    heads.forEach(function (head) {
      head.hidden = !shown().some(function (row) {
        return row.getAttribute("data-pull") === head.getAttribute("data-pull");
      });
    });
    buttons.forEach(function (button) {
      var type = button.getAttribute("data-type");
      button.setAttribute("aria-pressed", only.type === type ? "true" : "false");
      button.disabled = !leaves("type", type);
    });
    lists.forEach(function (field) {
      byId("f-" + field).value = only[field] || "";
      [].slice.call(byId("f-" + field).options).forEach(function (option) {
        option.disabled = !!option.value && !leaves(field, option.value);
      });
    });
    var any = fields.some(function (field) { return only[field]; });
    byId("f-tout").hidden = !any;
    deaths.classList.toggle("filtre", any);
    pick(open && !open.hidden ? open : shown()[0]);
  }
  function choose(field, value) {
    only[field] = value;
    apply();
  }
  function view(which) {
    night.hidden = which !== night;
    deaths.hidden = which !== deaths;
    byId(which === night ? "v-soiree" : "v-morts").setAttribute("aria-current", "page");
    byId(which === night ? "v-morts" : "v-soiree").removeAttribute("aria-current");
  }
  // The address says what is on screen: a card, the deaths, or the night.
  function go() {
    var id = location.hash.slice(1);
    var row = rows.filter(function (each) { return card(each).id === id; })[0];
    if (row || id === "les-morts") {
      view(deaths);
      if (row && row.hidden) { only = {}; apply(); }
      pick(row || open);
      // On a narrow screen the card is under the list, not beside it.
      if (row && window.matchMedia("(max-width:860px)").matches) {
        byId("f-avant").scrollIntoView();
      } else {
        window.scrollTo(0, 0);
      }
    } else if (night.hidden) {
      view(night);
      if (from) {
        from.scrollIntoView({ block: "center" });
        from.classList.add("vu");
      }
    }
  }
  function step(by) {
    var next = shown()[shown().indexOf(open) + by];
    if (next) { location.replace("#mort-" + next.getAttribute("data-mort")); }
  }
  night.addEventListener("click", function (event) {
    var clicked = event.target.closest("a[href='#les-morts'],a[href^='#mort-']");
    if (!clicked) { return; }
    if (from) { from.classList.remove("vu"); }
    from = clicked;
    if (clicked.getAttribute("href") === "#les-morts") {
      fields.forEach(function (field) {
        only[field] = clicked.getAttribute("data-only-" + field);
      });
      pick(null);
      apply();
    }
  });
  buttons.forEach(function (button) {
    button.addEventListener("click", function () {
      var type = button.getAttribute("data-type");
      choose("type", only.type === type ? "" : type);
    });
  });
  lists.forEach(function (field) {
    byId("f-" + field).addEventListener("change", function (event) {
      choose(field, event.target.value);
    });
  });
  byId("f-tout").addEventListener("click", function () {
    only = {};
    apply();
  });
  byId("f-avant").addEventListener("click", function () { step(-1); });
  byId("f-apres").addEventListener("click", function () { step(1); });
  document.addEventListener("keydown", function (event) {
    if (deaths.hidden || event.altKey || event.ctrlKey || event.metaKey) { return; }
    if (event.target.tagName === "SELECT") { return; }
    if (event.key === "ArrowLeft") { step(-1); }
    if (event.key === "ArrowRight") { step(1); }
  });
  window.addEventListener("hashchange", go);
  all(".mort").forEach(function (each) { each.hidden = true; });
  view(night);
  apply();
  go();
})();
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -217,6 +217,9 @@
 </div>
 <script>
 {% include "tips.js" %}
+{% if deaths %}
+{% include "deaths.js" %}
+{% endif %}
 </script>
 </body>
 </html>
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 5,496 passed, none failed.
The end-to-end test is not run: it waits for the owner's yes.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  CLAUDE.md \
  src/wowperf/lab/pages/deaths.js \
  src/wowperf/lab/pages/night.html.j2 \
  tests/e2e/test_lab_e2e.py \
  tests/lab/test_deaths_page.py
```

Commit message:

```
Show one death at a time, and the deaths chosen

A night has about 120 cards: one after the other, nobody would find the
one they came for. The script only shows and hides what is on the page,
which is the exception the lab's pages already had.
```

### Task 5: The real nights and the outcome

The code is done. This task runs it on a copy of the owner's database and records what came out. The
controller runs it itself. `lab-data/` and `out/` are ignored by git, so they are in the main checkout
alone: give their full paths.

**Files:**
- Modify: `docs/plans/2026-12-24-lab-death-cards-design.md` (its status and its outcome)
- Scratchpad only: `death_states.py`

**Interfaces:**
- Consumes: `write_night_page`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Run the whole offline suite**

`bash <scratchpad>/check.sh all`. Expected: ruff and mypy clean, and no failure.

- [ ] **Step 2: Write the pages from a copy of the owner's database, and count their states**

A judgement is not done until a live run has exercised it. Opening the lab's database writes its views, so
this step reads a copy: `lab-data/lab.duckdb` and `lab-data/notes/` copied to a folder of the scratchpad.
Save as `death_states.py`:

````python
"""Throwaway: write our nights with their deaths, check every link, and count each state.

python death_states.py <copy>/lab.duckdb <out> <code>:<encounter>...   from the worktree
It prints counts alone: the pages hold real names.
"""
import re
import sys
import time
from collections import Counter
from html import unescape
from pathlib import Path

sys.path.insert(0, ".")
from tests.lab.page_rules import assert_self_contained  # noqa: E402
from wowperf.lab.night import write_night_page  # noqa: E402

FIELDS = ("type", "joueur", "sort", "phase")
WORDS = {
    "no curve": "Le journal ne donne pas assez souvent sa vie", "fatal blow": "Le coup fatal a pris",
    "nothing hit": "Le journal n'en dit pas assez", "no defensive": "aucun qu'il utilise",
    "nothing to give": "Le journal n'en montre aucun.</p>",
}
database, out, nights = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
states, words = Counter(), Counter()
for night in nights:
    code, encounter = night.split(":")
    start = time.perf_counter()
    path = write_night_page(database, code, int(encounter), out).path
    took = time.perf_counter() - start
    html = path.read_text(encoding="utf-8")
    assert_self_contained(html)
    ids = re.findall(r'\bid="([^"]+)"', html)
    asked, drawn = (
        set(re.findall(pattern, html))
        for pattern in (r'data-tip="([^"]+)"', r'class="tipc" id="([^"]+)"')
    )
    rows = [
        dict(re.findall(r'data-(\w+)="([^"]*)"', tag))
        for tag in re.findall(r"<li (data-mort=[^>]*)>", html)
    ]
    wrong, ways = 0, 0
    for link, inside in re.findall(r'<a href="#les-morts" (data-only-[^>]*)>(.*?)</a>', html, re.S):
        only = dict(re.findall(r'data-only-(\w+)="([^"]*)"', link))
        opened = sum(all(only[each] in ("", row[each]) for each in FIELDS) for row in rows)
        text = unescape(re.sub("<[^>]+>", "", inside))
        said = None if only["joueur"] else re.search(r"\d+", text)
        ways += 1
        wrong += opened == 0 or bool(said and int(said[0]) != opened)
    states += Counter(re.findall(r'<div class="st"><span>([^<]+)</span>', html))
    words += Counter({name: html.count(text) for name, text in WORDS.items()})
    print(
        f"{encounter} {path.stat().st_size / 1e6:.2f} MB in {took:.1f} s | deaths {len(rows)}, cards",
        html.count('<article class="mort card"'), "marks", len(re.findall(r'"#mort-[^"]+" class="dt', html)),
        "| ways in", ways, "wrong", wrong, "| twice", len(ids) - len(set(ids)),
        "dead links", len(set(re.findall(r'href="#([^"]+)"', html)) - set(ids)),
        "tips missing", len(asked - drawn), "unused", len(drawn - asked),
        "| no end", html.count('<article class="mort card"') - html.count('data-tip="tip-m-last"'),
    )
print("lines", dict(states.most_common()))
print("said", dict(words))
````

Run from the worktree, in under a minute, the trial pages going to `out/lab-morts-essai`:

```
.venv/Scripts/python.exe <scratchpad>/death_states.py <copy>/lab.duckdb <main checkout>/out/lab-morts-essai \
  QMmNFVjCrzKHLdkn:3492 znq6apbDhYkWRmJ9:3492 jMB8vZQWh7N6PyD1:3492 zNK6kt9XrGaMLpTc:3492 XYPqZwa1ArTkt76d:3429
```

Expected, as measured on 2026-12-24:

```
3492 2.49 MB in 3.2 s | deaths 120, cards 120 marks 120 | ways in 124 wrong 0 | twice 0 dead links 0 tips missing 0 unused 0 | no end 0
3492 2.51 MB in 7.9 s | deaths 120, cards 120 marks 120 | ways in 120 wrong 0 | twice 0 dead links 0 tips missing 0 unused 0 | no end 3
3492 2.39 MB in 8.4 s | deaths 108, cards 108 marks 108 | ways in 127 wrong 0 | twice 0 dead links 0 tips missing 0 unused 0 | no end 0
3492 2.16 MB in 8.5 s | deaths 100, cards 100 marks 100 | ways in 116 wrong 0 | twice 0 dead links 0 tips missing 0 unused 0 | no end 0
3429 1.48 MB in 1.7 s | deaths 70, cards 70 marks 70 | ways in 110 wrong 0 | twice 0 dead links 0 tips missing 0 unused 0 | no end 10
lines {'Pas touché du pull': 803, 'Le reste': 500, 'Prêt, pas pressé': 409, 'En recharge': 239, 'Donné juste avant': 76, 'Terminé avant le coup': 41, 'Encore actif': 34, 'Pressé juste avant': 27, 'On ne sait pas': 26}
said {'no curve': 3, 'fatal blow': 499, 'no defensive': 16}
```

A `wrong`, `twice`, `dead links`, `missing` or `unused` above nought stops the task. No state of a line is
absent. `nothing hit` and `nothing to give` are conflict 2's: they occur in no real death.

- [ ] **Step 3: Look at the pages**

Serve `out/` with the desktop app's own preview, never from Bash. On the page of 23 December and the
Coiled Altar's, at 1,380 and 375 pixels, in both themes: a mark opens its card; a bar, a block and a player
open the deaths they count; « Revenir à la soirée » and the browser's back return to the link that was
left, outlined; the four choices combine; the arrows walk the list; an address with `#mort-22-1` opens that
card. Expected: no sideways scroll, nothing cut, no console error. On a phone, a card opened from the night
shows under the two buttons that walk the list. The pages show real names: never paste their content into a
message.

- [ ] **Step 4: Record the outcome and commit**

Set the design's status line to built, and add at its end a section `## 11. Outcome, <the day's date>`
holding, from this task's own outputs and no other source: Step 2's counts; the balance of §9 again and
what explains the deaths it misses; the states no real death reaches, and why; what Step 3 saw; every
departure from this plan, with why; and what still waits for the owner: their opinion of the trial pages,
the live end-to-end run, their real pages, the push.

Commit message:

```
Record what the death cards say of the real nights

A judgement counts once a live run has reached its states: this is how
often each one occurs on our five nights, and which only the tests reach.
```
