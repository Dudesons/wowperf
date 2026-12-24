# The raid lab's boss life Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the night page a section, « La vie du boss »: the boss's life over each pull beside the kills', what was left of it when each phase opened, how fast the adds that matter died, and a measure followed from night to night.

**Architecture:** `boss_life.py`, pure, rebuilds the life from the damage dealt and checks each pull against the health the log states at its end. `boss_life_rows.py` reads that damage and the adds from the lab's database. `boss_life_model.py` turns both into a frozen view, and one template draws it. The measure reads the same lives, so the two cannot disagree. No table changes, so nothing is loaded again.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, inline SVG, pytest, ruff, mypy strict. No new dependency, and the page's script does not change.

**Spec:** `docs/plans/2026-12-24-lab-boss-life-design.md`. The patches below apply to the commit that adds this plan.

**How this plan was checked:** the whole section was built first in a throwaway copy, then cut into one commit per task, and the code below is extracted from those commits. Each task's tests were seen to fail on the code before it, and lint, types and its tests to pass on the code after it. 64 one-line defects were made in turn: 63 were noticed at once, an assertion was added for the last, and all 64 are now noticed. The five real nights were written from a copy of the owner's database, and the page of 23 December was looked at in a browser at two widths. The end-to-end test was changed but not run: the full life its new assertion checks was rehearsed offline on the pull it loads, and the live run waits for the owner's yes.

## Conflicts found

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **The kills' band (§4) past the end of the shortest kill.** The band would change hands there: its edges would move because a kill ended, not because a life did. The band and the kills' median stop with the shortest kill, and the method says so. The still stretches are read over the same length, where §4 says « over their whole length ».
2. **The stretch of §4, « De 2:54 à 4:50 ».** The rule of §4, on a grid of five seconds and half a point, finds 2:45 to 4:45: the life moves so little just before P2 that the stretch starts there. The page says « environ ».
3. **The waves of §6.2 that only the kills met.** A wave none of our pulls saw has no figure of ours, so it is not listed.
4. **« Pulls left out » (§3.2) are of two kinds.** A pull that does not end where the log says, and a pull at a raid size with too few pulls to read a full life on, are not the same news. They are counted apart, each with its own sentence.
5. **« Vie restante à la perte » (§6.2) needs its count.** A median says nothing without how many adds it stands on. The column is « Encore debout à la perte »: how many, and the median life left beside.
6. **A pull lost at the very moment a phase opens (§5, « not lost by then »).** It has lost, so it has no figure at that opening, and the curve's steps stop before the loss in the same way.
7. **The integration tests « on a database built by the loader » (§10).** The loader's fixture has at most two pulls of a boss, and the section needs three. The figures are tested on rows written into the lab's own tables, through the same views; the loader's database shows the section saying that it lacks pulls.
8. **The grounds of the page's sections.** They alternate, and one more section shifts those after it: the contacts and the defensives trade grounds.

## Global Constraints

- Every new Python file starts with two `# ABOUTME: ` lines. A template (`.j2`) and a stylesheet carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code of another guild.
- No mocks except `httpx.MockTransport` (the lab fixture's `LabApi`).
- The lab's pages are in French; code, comments, commit messages and developer-facing errors are in English. Lines are at most 100 characters.
- `src/wowperf/domain/` gains nothing. DuckDB stays under `src/wowperf/lab/`. The section knows no boss: no encounter id, no monster id and no boss file in its code.
- `SCHEMA_VERSION` stays 8 and `Eggs.version` stays 1: no table changes, and no pull is judged another way.
- The range to reach comes from the kills, never from a figure we choose. « Dans la tranche » describes: the page says that being there guarantees nothing.
- A pull is cut at its loss, as everywhere on the page.
- Every card's title and the measure carry the badge `dérivé`.
- The page stays one file with one inline script, which does not change. `tests/lab/page_rules.py` does not change.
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

| File | Task | Change | What it is for |
| --- | --- | --- | --- |
| `.claude/skills/drafting-a-lab-note/SKILL.md` | 3 | Modify | The note's skill: the key `life.N`, and what `pull.best` does not say. |
| `CLAUDE.md` | 5 | Modify | What the night page holds, and how the boss's life is checked. |
| `src/wowperf/lab/base_measures.py` | 3 | Modify | The measures every boss has: the loss, its phases, its life then, and what kills. |
| `src/wowperf/lab/boss_life.py` | 1 | Create | The boss's life over a pull, rebuilt from the damage dealt to it, and checked. |
| `src/wowperf/lab/boss_life_model.py` | 4 | Create | The boss's life as the night page draws it: its curve, its key moments and its adds. |
| `src/wowperf/lab/boss_life_rows.py` | 2 | Create | Reads the damage behind the boss's life, and the adds, from the lab's database. |
| `src/wowperf/lab/measures.py` | 3 | Modify | What a measure of our pulls is: how its parts pool, how it reads, and its verdict. |
| `src/wowperf/lab/night.py` | 5 | Modify | Reads one boss's night from the lab's views, for our side only, and picks the boss. |
| `src/wowperf/lab/night_measures.py` | 3 | Modify | Reads one night's measures: the nights compared, their rows, the kills beside them. |
| `src/wowperf/lab/pages/boss_life.css` | 5 | Create | The section's styles. |
| `src/wowperf/lab/pages/boss_life.html.j2` | 5 | Create | The section, its part of the method and its tooltips. |
| `src/wowperf/lab/pages/contacts.html.j2` | 5 | Modify | The contacts' section: its ground alone changes. |
| `src/wowperf/lab/pages/night.html.j2` | 5 | Modify | The night page: the section after « Pourquoi on wipe », its method and its tooltips. |
| `src/wowperf/lab/pages/render.py` | 5 | Modify | The lab's page environment: Jinja over the base's and each mechanic's templates. |
| `tests/…` | 1 to 5 | as each task lists | The tests |
| `docs/plans/2026-12-24-lab-boss-life-design.md` | 6 | Modify | Its outcome |

---

### Task 1: Rebuild the boss's life from the damage dealt to it

Pure functions: the full life of a boss, the check on each pull, the life at each moment, the medians, the stretches
where nothing moves, and the adds that matter wave by wave. Nothing here reads a database or writes a word.

**Files:**
- Create: `src/wowperf/lab/boss_life.py`
- Test: `tests/lab/test_boss_life.py`, `tests/lab/test_boss_life_adds.py`

**Interfaces:**
- Consumes: `wowperf.lab.measures.PullKey`; `wowperf.domain.base.Frozen`
- Produces:
  - `STEP_MS`, `OFF_POINTS`, `STATED_AT_MOST`, `LEAST_PULLS`, `STILL_MS`, `STILL_POINTS`, `IN_TIME`, `MOST_KILLS`
  - `PullTotal(pull, size, dealt, stated)`, `Moment(at_ms, left)`, `PullLife(steps, end, openings)`, `LifeState`, `NightLives(state, pulls, unproven, unsized)`, `BossLives(nights, kills)`
  - `full_lives(totals) -> dict[int, float]`, `life_left(dealt, full) -> float`, `agrees(total, full) -> bool`, `night_state(totals, full) -> LifeState`, `read_pulls(totals, full) -> dict[PullKey, float]`
  - `median_line(pulls, least=LEAST_PULLS) -> list[tuple[float, int]]`, `still_stretches(kills) -> list[Still]`
  - `AddCopy`, `InTime`, `AddSide`, `AddWave`, `AddKind`, `time_limit(took) -> int | None`, `adds_that_matter(ours, kills, beside) -> tuple[AddKind, ...]`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_boss_life.py`:

````python
# ABOUTME: Unit tests of the boss's life: the full life, the check on a pull, medians, stretches.
# ABOUTME: Every rule is held on both sides of its line; no database and no page.

import pytest

from wowperf.lab.boss_life import (
    LifeState,
    Moment,
    PullLife,
    PullTotal,
    Still,
    agrees,
    full_lives,
    life_left,
    median_line,
    night_state,
    read_pulls,
    still_stretches,
)


def total(n: int, dealt: int, stated: float | None, size: int = 20) -> PullTotal:
    return PullTotal(("n", n), size, dealt, stated)


def lived(*steps: float) -> PullLife:
    """A pull read at each of `steps`, five seconds apart, and lost five seconds after them."""
    return PullLife(steps=steps, end=Moment(5_000 * len(steps), steps[-1]), openings={})


ALIKE = [total(1, 600, 40.0), total(2, 500, 50.0), total(3, 800, 20.0)]
"""Three pulls that each say the boss has 1000 of life."""


def test_the_full_life_is_the_median_of_what_each_pull_says_of_it() -> None:
    assert full_lives([total(1, 600, 40.0), total(2, 500, 50.0), total(3, 990, 10.0)]) == {
        20: pytest.approx(1000)
    }


def test_a_pull_that_barely_hurt_the_boss_says_nothing_of_its_full_life() -> None:
    two = ALIKE[:2]

    assert full_lives([*two, total(3, 100, 90.0)]) == {20: pytest.approx(1000)}
    assert full_lives([*two, total(3, 99, 90.1)]) == {}


@pytest.mark.parametrize("silent", [total(3, 600, None), total(3, 0, 40.0)])
def test_a_pull_with_no_health_stated_or_no_damage_says_nothing_either(
    silent: PullTotal,
) -> None:
    assert full_lives([*ALIKE[:2], silent]) == {}


def test_each_raid_size_has_a_full_life_of_its_own_on_three_pulls_of_it() -> None:
    larger = [total(n, 1_200, 40.0, size=25) for n in (4, 5, 6)]

    assert full_lives([*ALIKE, *larger]) == {
        20: pytest.approx(1000), 25: pytest.approx(2000)
    }
    assert set(full_lives([*ALIKE, *larger[:2]])) == {20}


def test_the_life_left_is_what_was_not_dealt_and_never_below_none() -> None:
    assert life_left(250, 1000) == 75
    assert life_left(1_001, 1000) == 0


def test_a_pull_agrees_with_the_log_up_to_one_point_away() -> None:
    assert agrees(total(1, 600, 41.0), 1000)
    assert agrees(total(1, 600, 39.0), 1000)
    assert not agrees(total(1, 600, 41.1), 1000)
    assert not agrees(total(1, 600, None), 1000)


def test_a_night_is_read_until_more_than_half_of_it_ends_elsewhere() -> None:
    right, wrong = total(1, 600, 40.0), total(2, 600, 70.0)

    assert night_state([right, wrong], {20: 1000}) is LifeState.READ
    assert night_state([right, wrong, wrong], {20: 1000}) is LifeState.NOT_ONE_LIFE


def test_a_night_with_no_full_life_known_has_too_few_pulls() -> None:
    assert night_state([total(1, 600, 40.0)], {}) is LifeState.TOO_FEW
    assert night_state([total(1, 600, 40.0)], {25: 1000}) is LifeState.TOO_FEW
    assert night_state([], {20: 1000}) is LifeState.TOO_FEW


def test_a_pull_at_a_size_no_full_life_is_known_for_does_not_weigh_on_the_night() -> None:
    odd = [total(n, 600, 40.0, size=25) for n in (3, 4)]

    assert night_state([total(1, 600, 40.0), *odd], {20: 1000}) is LifeState.READ
    assert night_state([total(1, 300, 40.0), *odd], {20: 1000}) is LifeState.NOT_ONE_LIFE


def test_the_pulls_read_are_those_that_agree_at_a_known_size() -> None:
    found = read_pulls(
        [total(1, 600, 40.0), total(2, 600, 70.0), total(3, 600, 40.0, size=25)], {20: 1000}
    )

    assert found == {("n", 1): 1000}


def test_a_median_is_over_the_pulls_still_going_and_stops_below_three() -> None:
    pulls = [lived(100, 90, 80, 70), lived(100, 80, 60), lived(100, 70, 40), lived(100, 60)]

    assert median_line(pulls) == [(100, 4), (75, 4), (60, 3)]
    assert median_line([]) == []


def falling(*steps: float) -> list[Still]:
    return still_stretches([lived(*steps)])


def test_a_life_that_stands_still_for_thirty_seconds_is_a_stretch() -> None:
    assert falling(90, 80, *[70] * 7, 60) == [Still(10_000, 40_000)]
    assert falling(90, 80, *[70] * 6, 60) == []


def test_half_a_point_lost_ends_a_stretch_and_a_hair_less_does_not() -> None:
    assert falling(*[70] * 7, 69.51) == [Still(0, 35_000)]
    assert falling(*[70] * 7, 69.5) == [Still(0, 30_000)]


def test_two_stretches_apart_are_two() -> None:
    assert falling(*[70] * 7, 50, *[30] * 7) == [Still(0, 30_000), Still(40_000, 70_000)]


def test_the_stretches_are_read_on_the_kills_median_while_every_kill_is_going() -> None:
    """The kill that ends early is the lowest: past its end the median would jump up."""
    still = [lived(*[level] * 9) for level in (60, 50)]
    short = lived(*[40] * 7)

    assert still_stretches([*still, short]) == [Still(0, 30_000)]
    assert still_stretches([]) == []
````

Create `tests/lab/test_boss_life_adds.py`:

````python
# ABOUTME: Unit tests of the adds that matter: which types, and what is counted of each wave.
# ABOUTME: An add that arrived too late to be judged is held against no one.

from typing import Any

from wowperf.lab.boss_life import AddCopy, AddKind, AddWave, InTime, adds_that_matter, time_limit


def add(n: int, arrival_s: int = 10, took_s: int | None = None, **changes: Any) -> AddCopy:
    """An add of our pull `n`, lost at 200 s, dead `took_s` after it came if it died."""
    given = {
        "pull": ("n", n), "game_id": 1, "name": "Shell Warden", "size": 20, "wave": 1,
        "arrival_ms": 1_000 * arrival_s,
        "killed_ms": None if took_s is None else 1_000 * (arrival_s + took_s),
        "reach_ms": 200_000, "dealt": 100 if took_s is not None else 0, **changes,
    }
    return AddCopy(**given)


def theirs(kill: int, took_s: int | None = 20, **changes: Any) -> AddCopy:
    return add(kill, took_s=took_s, **{"pull": ("k", kill), **changes})


KILLS = [theirs(kill, took_s=10 * kill) for kill in range(1, 11)]
"""Ten kills that each killed one, after 10 s to 100 s: nine in ten within 90 s."""


def kinds(ours: list[AddCopy], kills: list[AddCopy], beside: int = 10) -> tuple[AddKind, ...]:
    return adds_that_matter(ours, kills, beside)


def wave(ours: list[AddCopy], kills: list[AddCopy] = KILLS, beside: int = 10) -> AddWave:
    [kind] = kinds(ours, kills, beside)
    [found] = kind.waves
    return found


def test_the_time_to_judge_by_is_the_one_nine_in_ten_of_the_kills_took() -> None:
    assert time_limit([1_000 * s for s in (10, 1, 9, 2, 8, 3, 7, 4, 6, 5)]) == 9_000
    assert time_limit([5_000, 1_000, 3_000]) == 5_000
    assert time_limit([5_000, 1_000]) is None


def test_a_type_is_kept_from_half_of_the_kills_up() -> None:
    assert [kind.name for kind in kinds([add(1)], KILLS[:5])] == ["Shell Warden"]
    assert kinds([add(1)], KILLS[:4]) == ()


def test_two_killed_in_one_kill_are_one_kill() -> None:
    assert kinds([add(1)], [*KILLS[:4], theirs(4, took_s=30)]) == ()


def test_a_type_the_kills_met_and_left_alive_does_not_matter() -> None:
    assert kinds([add(1)], [theirs(kill, took_s=None) for kill in range(1, 11)]) == ()


def test_a_type_or_a_wave_we_never_met_is_not_listed() -> None:
    other = [theirs(kill, game_id=2) for kill in range(1, 11)]
    later = [theirs(kill, wave=2) for kill in range(1, 11)]

    [kind] = kinds([add(1)], [*KILLS, *other, *later])

    assert kind.game_id == 1
    assert [each.wave for each in kind.waves] == [1]


def test_types_come_in_the_order_they_arrive_and_waves_in_theirs() -> None:
    ours = [
        add(1, 90, wave=2), add(1, 40, game_id=2, name="Moult Hound"), add(1, 50),
    ]
    kills = [*KILLS, *(theirs(kill, game_id=2) for kill in range(1, 11))]

    found = kinds(ours, kills)

    assert [(kind.name, [each.wave for each in kind.waves]) for kind in found] == [
        ("Moult Hound", [1]), ("Shell Warden", [1, 2])
    ]


def test_an_add_is_judged_only_where_its_pull_left_the_time_to_kill_it() -> None:
    """Of the four, the pull lost at 200 s left the third 90 s exactly, and the fourth 89 s."""
    ours = [add(1, 10, took_s=90), add(2, 10, took_s=91), add(3, 110), add(4, 111)]

    found = wave(ours)

    assert found.limit_ms == 90_000
    assert found.ours.arrived == 4
    assert found.ours.in_time == InTime(killed=1, judged=3)


def test_an_add_killed_fast_in_a_pull_that_left_no_time_is_not_judged_either() -> None:
    assert wave([add(1, 150, took_s=5)]).ours.in_time == InTime(killed=0, judged=0)


def test_the_kills_are_judged_by_the_same_rule() -> None:
    assert wave([add(1)]).kills == (10, 55_000, InTime(killed=9, judged=10))


def test_with_too_few_deaths_in_the_kills_no_time_judges_the_wave() -> None:
    found = wave([add(1, took_s=20)], KILLS[:2], beside=2)

    assert found.limit_ms is None
    assert (found.ours.in_time, found.kills.in_time) == (None, None)
    assert found.ours.took_ms == 20_000


def test_the_time_to_kill_is_the_median_of_those_killed_alone() -> None:
    assert wave([add(1, took_s=10), add(1, took_s=40), add(1)]).ours.took_ms == 25_000
    assert wave([add(1)]).ours.took_ms is None


def test_the_life_left_at_the_loss_is_that_of_the_adds_still_standing() -> None:
    """Those killed took 100, so one that took 30 has 70 % left."""
    found = wave([add(1, took_s=10), add(1, dealt=30), add(2, dealt=50), add(3, dealt=80)])

    assert (found.standing, found.left) == (3, 50)


def test_an_add_s_life_is_read_at_its_own_raid_size() -> None:
    kills = [*KILLS, *(theirs(kill, size=25, dealt=200) for kill in range(1, 4))]

    assert wave([add(1, size=25, dealt=50)], kills).left == 75
    assert wave([add(1, size=30, dealt=50)], kills).left is None


def test_one_that_died_having_taken_nothing_says_nothing_of_its_life() -> None:
    """The copies killed took 100 each but for these: a median over all of them would be none."""
    healed = [theirs(kill, dealt=0) for kill in range(1, 21)]

    assert wave([add(1, dealt=50)], [*KILLS, *healed]).left == 50
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_boss_life.py \
  tests/lab/test_boss_life_adds.py
```

Expected, as observed file by file:

- `tests/lab/test_boss_life.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.boss_life'`
- `tests/lab/test_boss_life_adds.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.boss_life'`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/boss_life.py`:

````python
# ABOUTME: The boss's life over a pull, rebuilt from the damage dealt to it, and checked.
# ABOUTME: Pure: the full life, the check on each pull, the medians, still stretches and adds.

import math
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.measures import PullKey

STEP_MS = 5_000
"""A life is read every five seconds."""

OFF_POINTS = 1
"""How far a pull's rebuilt life may end from the health the log states, in points."""

STATED_AT_MOST = 90
"""A pull that left the boss above this health says too little of its full life: the rounding of
the health stated weighs too much on it."""

LEAST_PULLS = 3
"""How many pulls a full life is read on at least, and a median over the pulls of a night."""

STILL_MS = 30_000
STILL_POINTS = 0.5
"""A life stands still while it loses less than this over at least so long."""

IN_TIME = 0.9
"""The time an add is judged by is the one within which this share of the kills' own died."""

MOST_KILLS = 0.5
"""An add matters where at least this share of the kills killed one."""


class PullTotal(NamedTuple):
    """All the damage one pull dealt to the boss, and the health the log states at its end."""

    pull: PullKey
    size: int
    dealt: int
    stated: float | None


class Moment(NamedTuple):
    """A moment of a pull, and the life left then, in percent."""

    at_ms: int
    left: float


class PullLife(Frozen):
    """The boss's life over one pull: every `STEP_MS` while it is not lost, at its loss, and at
    the opening of each phase it reached before it."""

    steps: tuple[float, ...]
    end: Moment
    openings: Mapping[int, Moment]


class LifeState(StrEnum):
    """Whether a night's lives are drawn: TOO_FEW is a boss with too few pulls to read its full
    life on, and NOT_ONE_LIFE one whose stated health the damage does not rebuild."""

    READ = "read"
    TOO_FEW = "too_few"
    NOT_ONE_LIFE = "not_one_life"


class NightLives(Frozen):
    """A night's pulls whose life is read, and how many are left out: `unproven` do not end where
    the log says, and `unsized` are at a raid size with too few pulls to read a full life on."""

    state: LifeState
    pulls: Mapping[PullKey, PullLife] = {}
    unproven: int = 0
    unsized: int = 0


class BossLives(Frozen):
    """The boss's life on our nights, by report code, and on the kills beside them: none where
    fewer than `LEAST_PULLS` are read."""

    nights: Mapping[str, NightLives]
    kills: Mapping[PullKey, PullLife]


def full_lives(totals: Iterable[PullTotal]) -> dict[int, float]:
    """The boss's full life by raid size: the median of what each pull says of it, over at least
    `LEAST_PULLS`. A pull that left the boss at 40 % dealt 60 % of it."""
    said: dict[int, list[float]] = {}
    for total in totals:
        if total.stated is not None and total.stated <= STATED_AT_MOST and total.dealt:
            said.setdefault(total.size, []).append(total.dealt / (1 - total.stated / 100))
    return {size: median(lives) for size, lives in said.items() if len(lives) >= LEAST_PULLS}


def life_left(dealt: int, full: float) -> float:
    """The life left once `dealt` is gone, in percent, never below none."""
    return max(0.0, 100 * (1 - dealt / full))


def agrees(total: PullTotal, full: float) -> bool:
    """Whether the pull ends where the log says it does."""
    return (
        total.stated is not None
        and abs(life_left(total.dealt, full) - total.stated) <= OFF_POINTS
    )


def night_state(totals: Sequence[PullTotal], full: Mapping[int, float]) -> LifeState:
    """Whether the lives of a night's pulls can be drawn: not where more than half of those whose
    full life is known end elsewhere than the log says."""
    known = [total for total in totals if total.size in full]
    if not known:
        return LifeState.TOO_FEW
    off = sum(not agrees(total, full[total.size]) for total in known)
    return LifeState.NOT_ONE_LIFE if 2 * off > len(known) else LifeState.READ


def read_pulls(
    totals: Sequence[PullTotal], full: Mapping[int, float]
) -> dict[PullKey, float]:
    """The full life each pull is read against, for those that agree with the log."""
    return {
        total.pull: full[total.size]
        for total in totals
        if total.size in full and agrees(total, full[total.size])
    }


def median_line(pulls: Collection[PullLife], least: int = LEAST_PULLS) -> list[tuple[float, int]]:
    """The median life every `STEP_MS` over the pulls still going then, and how many they are. It
    stops where fewer than `least` are left."""
    line: list[tuple[float, int]] = []
    for step in range(max((len(pull.steps) for pull in pulls), default=0)):
        there = [pull.steps[step] for pull in pulls if step < len(pull.steps)]
        if len(there) < least:
            break
        line.append((median(there), len(there)))
    return line


class Still(NamedTuple):
    """A stretch over which the life of the kills stands still."""

    start_ms: int
    end_ms: int


def still_stretches(kills: Collection[PullLife]) -> list[Still]:
    """Where the median life of the kills loses less than `STILL_POINTS` over `STILL_MS` or more.
    It is read while every kill is going, so that a kill's end moves no median."""
    line = [left for left, _ in median_line(kills, least=max(len(kills), 1))]
    found: list[Still] = []
    start = 0
    while start < len(line):
        end = start
        while end + 1 < len(line) and line[start] - line[end + 1] < STILL_POINTS:
            end += 1
        if (end - start) * STEP_MS >= STILL_MS:
            found.append(Still(start * STEP_MS, end * STEP_MS))
            start = end
        else:
            start += 1
    return found


class AddCopy(NamedTuple):
    """One add that arrived by its pull's loss, all from the pull's start. `killed_ms` is None
    where it was not dead by then; `dealt` is the damage it had taken by the loss."""

    pull: PullKey
    game_id: int
    name: str | None
    size: int
    wave: int
    arrival_ms: int
    killed_ms: int | None
    reach_ms: int
    dealt: int

    @property
    def took_ms(self) -> int | None:
        return None if self.killed_ms is None else self.killed_ms - self.arrival_ms


class InTime(NamedTuple):
    """How many adds were killed in time, of those whose pull lasted that long after them."""

    killed: int
    judged: int


class AddSide(NamedTuple):
    """One side of a wave: the adds that arrived, the median time those killed took, and those
    killed in time, None where the kills say no time to judge by."""

    arrived: int
    took_ms: float | None
    in_time: InTime | None


class AddWave(NamedTuple):
    """One wave of a type, ours beside the kills'. `limit_ms` is the time it is judged by, and
    `left` the median life of our adds standing at the loss, in percent."""

    wave: int
    ours: AddSide
    kills: AddSide
    limit_ms: int | None
    standing: int
    left: float | None


class AddKind(NamedTuple):
    game_id: int
    name: str | None
    waves: tuple[AddWave, ...]


def time_limit(took: Sequence[int]) -> int | None:
    """The time within which `IN_TIME` of these deaths came, None below `LEAST_PULLS` of them."""
    if len(took) < LEAST_PULLS:
        return None
    return sorted(took)[math.ceil(IN_TIME * len(took)) - 1]


def _side(copies: Sequence[AddCopy], limit_ms: int | None) -> AddSide:
    took = [each.took_ms for each in copies if each.took_ms is not None]
    in_time = None
    if limit_ms is not None:
        judged = [each for each in copies if each.reach_ms - each.arrival_ms >= limit_ms]
        killed = sum(each.took_ms is not None and each.took_ms <= limit_ms for each in judged)
        in_time = InTime(killed, len(judged))
    return AddSide(len(copies), median(took) if took else None, in_time)


def _add_lives(copies: Iterable[AddCopy]) -> dict[tuple[int, int], float]:
    """The full life of each type by raid size: the median damage the copies killed had taken."""
    dealt: dict[tuple[int, int], list[int]] = {}
    for copy in copies:
        if copy.killed_ms is not None and copy.dealt:
            dealt.setdefault((copy.game_id, copy.size), []).append(copy.dealt)
    return {key: median(found) for key, found in dealt.items()}


def adds_that_matter(
    ours: Sequence[AddCopy], kills: Sequence[AddCopy], beside: int
) -> tuple[AddKind, ...]:
    """The types at least `MOST_KILLS` of the kills killed one of, among those that came in a
    pull of ours, in the order they first come; each by wave, ours beside the kills'. `beside`
    is how many kills there are, whatever came in them."""
    killers: dict[int, set[PullKey]] = {}
    for copy in kills:
        if copy.killed_ms is not None:
            killers.setdefault(copy.game_id, set()).add(copy.pull)
    kept = {
        game_id for game_id, found in killers.items() if len(found) >= MOST_KILLS * beside
    }
    lives = _add_lives([*ours, *kills])
    by_type: dict[int, list[AddCopy]] = {}
    for copy in sorted(ours, key=lambda each: (each.arrival_ms, each.game_id)):
        if copy.game_id in kept:
            by_type.setdefault(copy.game_id, []).append(copy)
    return tuple(
        AddKind(
            game_id, copies[0].name,
            tuple(
                _wave(
                    wave,
                    [each for each in copies if each.wave == wave],
                    [e for e in kills if e.game_id == game_id and e.wave == wave],
                    lives,
                )
                for wave in sorted({each.wave for each in copies})
            ),
        )
        for game_id, copies in by_type.items()
    )


def _wave(
    wave: int, ours: Sequence[AddCopy], kills: Sequence[AddCopy],
    lives: Mapping[tuple[int, int], float],
) -> AddWave:
    limit = time_limit([each.took_ms for each in kills if each.took_ms is not None])
    standing = [each for each in ours if each.killed_ms is None]
    left = [
        life_left(each.dealt, lives[each.game_id, each.size])
        for each in standing
        if (each.game_id, each.size) in lives
    ]
    return AddWave(
        wave, _side(ours, limit), _side(kills, limit), limit, len(standing),
        median(left) if left else None,
    )
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,951 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss_life.py \
  tests/lab/test_boss_life.py \
  tests/lab/test_boss_life_adds.py
```

Commit message:

```
Rebuild the boss's life from the damage dealt to it

The log states the boss's health only where a pull ends, and a boss that
cannot be hurt for two minutes makes that figure say nothing of how far
the pull went. The hits we hold rebuild it at any moment, and the health
stated at the end is their check: no boss has to be known for a life that
does not read as one bar to be refused.
```

### Task 2: Read the boss's life and the adds from the lab's database

The damage dealt to every unit the log types `Boss`, summed at each step, at each phase's opening and at the loss;
and each add with the damage it had taken. Read-only: no table, no view and no schema version changes.

**Files:**
- Create: `src/wowperf/lab/boss_life_rows.py`
- Test: `tests/lab/life_nights.py`, `tests/lab/test_boss_life_rows.py`

**Interfaces:**
- Consumes: Task 1's types and functions; the tables `damage_done`, `fights`, `actors`, and the views `pull_reach`, `phase_openings`, `boss_adds`
- Produces:
  - `read_totals(con, encounter_id, difficulty) -> list[PullTotal]`
  - `read_boss_lives(con, encounter_id, difficulty, nights, kills) -> BossLives`
  - `read_add_copies(con, encounter_id, difficulty, pulls) -> list[AddCopy]`
  - for the tests, `tests/lab/life_nights.py`: `boss_pull`, `hurt`, `steady`, `steady_night`

- [ ] **Step 1: Write the tests**

Create `tests/lab/life_nights.py`:

````python
# ABOUTME: Pulls that hurt a boss of a known life, written into a lab database for the tests.
# ABOUTME: The boss has a million of life, so that a hit of 10,000 takes one percent of it.

from collections.abc import Sequence
from typing import Any

from tests.lab.rows import CODE, actor, dealt, fight, put, reach, window
from wowperf.lab.database import Connection

PERCENT = 10_000
"""What takes one percent of the boss's life."""

BOSS, HEART, GUARD, RAIDER = 702, 703, 704, 11
"""Two units the log marks as bosses, an add that it does not, and who hits them."""

Hit = tuple[int, int]
"""When a hit lands, in seconds into the pull, and what it takes, in percent of the life."""


def hurt(con: Connection, fight_id: int, hits: Sequence[Hit], code: str = CODE) -> None:
    """Land `hits` on the boss of a pull already written."""
    put(con, "actors", actor(fight_id, BOSS, "Ula'tek", sub_type="Boss", report_code=code))
    put(
        con, "damage_done",
        *(
            dealt(fight_id, seq, 1_000 * at_s, RAIDER, BOSS, percent * PERCENT, report_code=code)
            for seq, (at_s, percent) in enumerate(hits)
        ),
    )


def boss_pull(
    con: Connection,
    fight_id: int,
    hits: Sequence[Hit],
    *,
    lost_s: int = 200,
    phases_s: Sequence[int] = (0, 100),
    code: str = CODE,
    kill: bool = False,
    stated: float | None = None,
    **changes: Any,
) -> None:
    """A pull that lands `hits` on the boss, over at `lost_s`, each phase opening at one of
    `phases_s`. The health the log states is what the hits leave, unless `stated` says."""
    left = 100 - sum(percent for _, percent in hits) if stated is None else stated
    put(
        con, "fights",
        fight(fight_id, report_code=code, kill=kill, boss_percentage=float(left), **changes),
    )
    hurt(con, fight_id, hits, code)
    put(
        con, "pull_reach",
        reach(fight_id, "kill" if kill else "lost", 1_000 * lost_s, report_code=code),
    )
    ends = [*phases_s[1:], 1_000]
    put(
        con, "phase_windows",
        *(
            window(fight_id, n, n, 1_000 * start, 1_000 * end, report_code=code)
            for n, (start, end) in enumerate(zip(phases_s, ends, strict=True), start=1)
        ),
    )


def steady(percent: int, by_s: int = 95) -> list[Hit]:
    """`percent` of the life taken in one hit at `by_s`."""
    return [(by_s, percent)]


def steady_night(con: Connection, code: str, *percents: int, **changes: Any) -> None:
    """A night of ours with one pull for each of `percents`, taken in Stage One."""
    for n, percent in enumerate(percents, start=1):
        boss_pull(con, n, steady(percent), code=code, **changes)
````

Create `tests/lab/test_boss_life_rows.py`:

````python
# ABOUTME: Reading the boss's life and the adds from a lab database: what counts, and up to when.
# ABOUTME: Rows are written straight in, on a boss of a million of life.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.life_nights import (
    BOSS,
    GUARD,
    HEART,
    PERCENT,
    RAIDER,
    boss_pull,
    steady,
    steady_night,
)
from tests.lab.rows import CODE, ENCOUNTER, actor, dealt, fight, life, put, reach
from wowperf.lab.boss_life import AddCopy, BossLives, LifeState, Moment, PullLife
from wowperf.lab.boss_life_rows import read_add_copies, read_boss_lives, read_totals
from wowperf.lab.database import Connection
from wowperf.lab.measures import PullKey
from wowperf.lab.store import connect


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def read(con: Connection, *nights: str, kills: tuple[PullKey, ...] = ()) -> BossLives:
    return read_boss_lives(con, ENCOUNTER, 5, nights or (CODE,), kills)


def life_of(con: Connection, fight_id: int = 1) -> PullLife:
    return read(con).nights[CODE].pulls[CODE, fight_id]


def two_more(con: Connection) -> None:
    """Pulls 8 and 9, which with a third are enough to read a full life on."""
    for n in (8, 9):
        boss_pull(con, n, steady(40))


def test_the_life_is_read_every_five_seconds_with_the_hits_landed_by_then(
    con: Connection,
) -> None:
    boss_pull(con, 1, [(4, 10), (5, 5), (12, 25)], lost_s=17)
    two_more(con)

    found = life_of(con)

    # At 0, 5, 10 and 15 seconds: the hit of the fifth second is in by then.
    assert found.steps == pytest.approx((100, 85, 85, 60))
    assert found.end == pytest.approx((17_000, 60))


def test_a_pull_lost_on_a_step_is_no_longer_going_at_it(con: Connection) -> None:
    boss_pull(con, 1, [(3, 40)], lost_s=15)
    two_more(con)

    assert life_of(con).steps == pytest.approx((100, 60, 60))


def test_the_life_stops_at_the_loss_and_is_checked_at_the_pull_s_end(con: Connection) -> None:
    """The raid went on hitting after its loss: the log's health counts it, the page does not."""
    boss_pull(con, 1, [(5, 30), (18, 10)], lost_s=15)
    two_more(con)

    assert life_of(con).end == pytest.approx((15_000, 70))


def test_every_unit_marked_as_a_boss_is_one_life_and_no_add_is_in_it(con: Connection) -> None:
    boss_pull(con, 1, [(5, 30)], stated=50.0)
    put(con, "actors", actor(1, HEART, "Heart", sub_type="Boss"), actor(1, GUARD, "Guard"))
    put(
        con, "damage_done",
        dealt(1, 101, 6_000, RAIDER, HEART, 20 * PERCENT),
        dealt(1, 102, 6_000, RAIDER, GUARD, 40 * PERCENT),
    )
    two_more(con)

    assert life_of(con).end.left == pytest.approx(50)


def test_a_hit_named_twice_a_shield_and_what_goes_past_a_death_take_no_life(
    con: Connection,
) -> None:
    boss_pull(con, 1, [(5, 30)])
    put(
        con, "damage_done",
        dealt(1, 101, 5_000, RAIDER, BOSS, 30 * PERCENT, subtracts=True),
        dealt(1, 102, 6_000, RAIDER, BOSS, 0, absorbed=20 * PERCENT, overkill=20 * PERCENT),
    )
    two_more(con)

    assert life_of(con).end.left == pytest.approx(70)


def test_a_phase_is_opened_before_the_loss_or_not_at_all(con: Connection) -> None:
    boss_pull(con, 1, [(95, 40), (120, 10)], lost_s=150)
    boss_pull(con, 2, steady(40), lost_s=100)
    boss_pull(con, 3, steady(40), lost_s=60)

    pulls = read(con).nights[CODE].pulls

    opened = pulls[CODE, 1].openings
    assert set(opened) == {1, 2} and opened[1] == Moment(0, 100)
    assert opened[2] == pytest.approx((100_000, 60))
    # Lost as Stage Two opens, and before it.
    assert set(pulls[CODE, 2].openings) == set(pulls[CODE, 3].openings) == {1}


def test_a_pull_that_ends_elsewhere_than_the_log_says_is_left_out(con: Connection) -> None:
    steady_night(con, CODE, 40, 40, 40)
    boss_pull(con, 4, steady(40), stated=30.0)

    night = read(con).nights[CODE]

    assert (night.state, night.unproven, night.unsized) == (LifeState.READ, 1, 0)
    assert set(night.pulls) == {(CODE, 1), (CODE, 2), (CODE, 3)}


def test_a_night_that_mostly_ends_elsewhere_has_no_life_read(con: Connection) -> None:
    """The other night is sound, and enough to know the full life by."""
    steady_night(con, "sound", 40, 40, 40, 40)
    boss_pull(con, 1, steady(40))
    boss_pull(con, 2, steady(40), stated=20.0)
    boss_pull(con, 3, steady(40), stated=90.0)

    found = read(con, "sound", CODE).nights

    assert found["sound"].state is LifeState.READ
    assert found[CODE].state is LifeState.NOT_ONE_LIFE
    assert found[CODE].pulls == {}


def test_two_pulls_are_too_few_to_know_the_full_life(con: Connection) -> None:
    steady_night(con, CODE, 40, 50)

    assert read(con).nights[CODE].state is LifeState.TOO_FEW


def test_a_pull_at_a_rare_raid_size_is_left_out_for_that(con: Connection) -> None:
    steady_night(con, CODE, 40, 40, 40)
    boss_pull(con, 4, steady(40), size=19)

    night = read(con).nights[CODE]

    assert (night.state, night.unproven, night.unsized) == (LifeState.READ, 0, 1)


def test_another_boss_or_difficulty_is_no_part_of_the_life(con: Connection) -> None:
    steady_night(con, CODE, 40, 50)
    boss_pull(con, 3, steady(40), difficulty=4)
    boss_pull(con, 4, steady(40), encounter_id=3429)

    assert [found.pull for found in read_totals(con, ENCOUNTER, 5)] == [(CODE, 1), (CODE, 2)]


def test_a_pull_that_hit_no_boss_is_read_with_all_its_life(con: Connection) -> None:
    steady_night(con, CODE, 40, 40, 40)
    put(con, "fights", fight(4, boss_percentage=100.0))
    put(con, "pull_reach", reach(4, "lost", 8_000))

    assert life_of(con, 4).steps == (100, 100)


def test_the_kills_read_are_those_asked_for_and_never_fewer_than_three(con: Connection) -> None:
    steady_night(con, CODE, 40)
    for n in range(1, 5):
        boss_pull(con, 1, steady(100), code=f"k{n}", side="others", kill=True)
    asked = (("k1", 1), ("k2", 1), ("k3", 1))

    found = read(con, kills=asked)

    # The full life is read on the four kills and on our pull, whichever are asked for.
    assert set(found.kills) == set(asked)
    assert set(found.nights) == {CODE} and set(found.nights[CODE].pulls) == {(CODE, 1)}
    assert read(con, kills=asked[:2]).kills == {}


def test_an_add_is_read_with_its_loss_its_size_and_what_it_had_taken(con: Connection) -> None:
    boss_pull(con, 1, steady(40), lost_s=60)
    put(con, "actors", actor(1, GUARD, "Doomscale Warden"))
    put(
        con, "add_lives",
        life(1, GUARD, 1, 10_000, 30_000), life(1, GUARD, 2, 20_000, 61_000, wave=2),
        life(1, GUARD, 3, 25_000, None, wave=2), life(1, GUARD, 4, 60_001, None, wave=3),
    )
    put(
        con, "damage_done",
        dealt(1, 101, 15_000, RAIDER, GUARD, 70, target_instance=1),
        dealt(1, 102, 16_000, RAIDER, GUARD, 30, target_instance=1),
        dealt(1, 103, 16_000, RAIDER, GUARD, 30, target_instance=1, subtracts=True),
        dealt(1, 104, 60_000, RAIDER, GUARD, 40, target_instance=2),
        dealt(1, 105, 60_500, RAIDER, GUARD, 60, target_instance=2),
    )

    def warden(wave: int, arrival_ms: int, killed_ms: int | None, taken: int) -> AddCopy:
        return AddCopy(
            (CODE, 1), 900_000 + GUARD, "Doomscale Warden", 20, wave, arrival_ms, killed_ms,
            60_000, taken,
        )

    # The second died after the loss, so it was standing at it; the fourth had not come.
    assert read_add_copies(con, ENCOUNTER, 5, [(CODE, 1)]) == [
        warden(1, 10_000, 30_000, 100), warden(2, 20_000, None, 40), warden(2, 25_000, None, 0),
    ]


def test_an_add_the_log_gives_no_instance_is_matched_with_its_hits(con: Connection) -> None:
    boss_pull(con, 1, steady(40))
    put(con, "actors", actor(1, GUARD, "Doomscale Warden"))
    put(con, "add_lives", life(1, GUARD, 0, 10_000, None))
    put(
        con, "damage_done",
        dealt(1, 101, 15_000, RAIDER, GUARD, 70, target_instance=None),
    )

    [found] = read_add_copies(con, ENCOUNTER, 5, [(CODE, 1)])

    assert found.dealt == 70


def test_only_the_adds_of_the_pulls_asked_for_are_read(con: Connection) -> None:
    for n in (1, 2):
        boss_pull(con, n, steady(40))
        put(con, "actors", actor(n, GUARD, "Doomscale Warden"))
        put(con, "add_lives", life(n, GUARD, 1, 10_000, None))

    assert [copy.pull for copy in read_add_copies(con, ENCOUNTER, 5, [(CODE, 2)])] == [(CODE, 2)]
    assert read_add_copies(con, ENCOUNTER, 5, []) == []
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_boss_life_rows.py
```

Expected, as observed file by file:

- `tests/lab/test_boss_life_rows.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.boss_life_rows'`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/boss_life_rows.py`:

````python
# ABOUTME: Reads the damage behind the boss's life, and the adds, from the lab's database.
# ABOUTME: Our pulls and the kills beside them, by report and fight id; it names no player.

from collections.abc import Collection, Sequence

from wowperf.lab.boss_life import (
    LEAST_PULLS,
    STEP_MS,
    AddCopy,
    BossLives,
    LifeState,
    Moment,
    NightLives,
    PullLife,
    PullTotal,
    full_lives,
    life_left,
    night_state,
    read_pulls,
)
from wowperf.lab.database import Connection
from wowperf.lab.measures import PullKey

ON_THE_BOSS = """
  SELECT d.report_code, d.fight_id, d.ts - f.start_ms AS at_ms, d.amount
  FROM damage_done d
  JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
  JOIN actors a
    ON a.report_code = d.report_code AND a.fight_id = d.fight_id AND a.actor_id = d.target_id
  WHERE a.actor_type = 'NPC' AND a.sub_type = 'Boss' AND d.subtracts IS NOT TRUE
    AND f.encounter_id = ? AND f.difficulty = ?
"""
"""Each hit on a unit the log marks as a boss, by when it landed. Those units are read as one
life. A row that `subtracts` is a hit already counted; what a shield took and what went past a
death are in columns of their own, and neither takes life."""


def _named(pulls: Collection[PullKey]) -> list[str]:
    return sorted(f"{code}#{fight_id}" for code, fight_id in pulls)


def read_totals(con: Connection, encounter_id: int, difficulty: int) -> list[PullTotal]:
    """Every pull held of the boss at the difficulty, whoever's: a full life is read on them all,
    and a kill the page leaves out adds a number to it and names nothing."""
    rows = con.execute(
        f"""
WITH hits AS ({ON_THE_BOSS}),
dealt AS (SELECT report_code, fight_id, sum(amount) AS dealt FROM hits GROUP BY ALL)
SELECT f.report_code, f.fight_id, f.size, coalesce(d.dealt, 0)::BIGINT, f.boss_percentage
FROM fights f
LEFT JOIN dealt d ON d.report_code = f.report_code AND d.fight_id = f.fight_id
WHERE f.encounter_id = ? AND f.difficulty = ?
ORDER BY f.report_code, f.fight_id
""",
        [encounter_id, difficulty, encounter_id, difficulty],
    ).fetchall()
    return [PullTotal((code, fight), size, dealt, stated)
            for code, fight, size, dealt, stated in rows]


def _read_lives(
    con: Connection, encounter_id: int, difficulty: int, full: dict[PullKey, float]
) -> dict[PullKey, PullLife]:
    """The life at each step before the pull's loss, at its loss, and at each phase's opening."""
    rows = con.execute(
        f"""
WITH hits AS ({ON_THE_BOSS}),
going AS (
  SELECT DISTINCT report_code, fight_id, at_ms,
         sum(amount) OVER (PARTITION BY report_code, fight_id ORDER BY at_ms) AS dealt
  FROM hits
),
pulls AS (
  SELECT r.report_code, r.fight_id, r.reach_ms FROM pull_reach r
  WHERE r.report_code || '#' || r.fight_id IN (SELECT unnest(?))
),
moments AS (
  SELECT report_code, fight_id, 'step' AS kind, NULL::INTEGER AS phase_id,
         unnest(range(0, reach_ms, {STEP_MS})) AS at_ms
  FROM pulls
  UNION ALL
  SELECT report_code, fight_id, 'end', NULL, reach_ms FROM pulls
  UNION ALL
  SELECT p.report_code, p.fight_id, 'opening', o.phase_id, o.opened_at_ms
  FROM pulls p
  JOIN phase_openings o ON o.report_code = p.report_code AND o.fight_id = p.fight_id
  WHERE o.opened_at_ms < p.reach_ms
)
SELECT m.report_code, m.fight_id, m.kind, m.phase_id, m.at_ms::BIGINT,
       coalesce(g.dealt, 0)::BIGINT
FROM moments m
ASOF LEFT JOIN going g
  ON g.report_code = m.report_code AND g.fight_id = m.fight_id AND m.at_ms >= g.at_ms
ORDER BY m.report_code, m.fight_id, m.kind, m.at_ms, m.phase_id
""",
        [encounter_id, difficulty, _named(full)],
    ).fetchall()
    steps: dict[PullKey, list[float]] = {pull: [] for pull in full}
    openings: dict[PullKey, dict[int, Moment]] = {pull: {} for pull in full}
    ends: dict[PullKey, Moment] = {}
    for code, fight_id, kind, phase_id, at_ms, dealt in rows:
        pull = (code, fight_id)
        left = life_left(dealt, full[pull])
        if kind == "step":
            steps[pull].append(left)
        elif kind == "end":
            ends[pull] = Moment(at_ms, left)
        else:
            openings[pull][phase_id] = Moment(at_ms, left)
    return {
        pull: PullLife(steps=tuple(steps[pull]), end=end, openings=openings[pull])
        for pull, end in ends.items()
    }


def read_boss_lives(
    con: Connection,
    encounter_id: int,
    difficulty: int,
    nights: Sequence[str],
    kills: Collection[PullKey],
) -> BossLives:
    """The boss's life on every pull of our `nights` and on the `kills` beside them, each left
    out where it does not end at the health the log states."""
    totals = read_totals(con, encounter_id, difficulty)
    full = full_lives(totals)
    ours = {night: [t for t in totals if t.pull[0] == night] for night in nights}
    states = {night: night_state(found, full) for night, found in ours.items()}
    read = {
        night: read_pulls(found, full) if states[night] is LifeState.READ else {}
        for night, found in ours.items()
    }
    theirs = read_pulls([total for total in totals if total.pull in kills], full)
    lives = _read_lives(
        con, encounter_id, difficulty,
        {pull: life for found in (*read.values(), theirs) for pull, life in found.items()},
    )
    beside = {pull: life for pull, life in lives.items() if pull in theirs}
    unsized = {night: sum(t.size not in full for t in found) for night, found in ours.items()}
    return BossLives(
        nights={
            night: NightLives(
                state=states[night],
                pulls={pull: life for pull, life in lives.items() if pull in read[night]},
                unproven=len(ours[night]) - len(read[night]) - unsized[night],
                unsized=unsized[night],
            )
            for night in nights
        },
        kills=beside if len(beside) >= LEAST_PULLS else {},
    )


def read_add_copies(
    con: Connection, encounter_id: int, difficulty: int, pulls: Collection[PullKey]
) -> list[AddCopy]:
    """Every add that arrived in `pulls` by the loss, with the damage it had taken by then."""
    rows = con.execute(
        """
WITH dealt AS (
  SELECT d.report_code, d.fight_id, d.target_id, coalesce(d.target_instance, 0) AS instance,
         sum(d.amount) AS dealt
  FROM damage_done d
  JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
  JOIN pull_reach r ON r.report_code = d.report_code AND r.fight_id = d.fight_id
  WHERE d.subtracts IS NOT TRUE AND d.ts <= f.start_ms + r.reach_ms
    AND d.report_code || '#' || d.fight_id IN (SELECT unnest(?))
  GROUP BY ALL
)
SELECT b.report_code, b.fight_id, b.game_id, b.name, f.size, b.wave, b.arrival_ms,
       CASE WHEN b.death_ms <= r.reach_ms THEN b.death_ms END, r.reach_ms,
       coalesce(d.dealt, 0)::BIGINT
FROM boss_adds b
JOIN fights f ON f.report_code = b.report_code AND f.fight_id = b.fight_id
JOIN pull_reach r ON r.report_code = b.report_code AND r.fight_id = b.fight_id
LEFT JOIN dealt d
  ON d.report_code = b.report_code AND d.fight_id = b.fight_id AND d.target_id = b.actor_id
 AND d.instance = b.instance
WHERE b.encounter_id = ? AND b.difficulty = ? AND b.arrival_ms <= r.reach_ms
  AND b.report_code || '#' || b.fight_id IN (SELECT unnest(?))
ORDER BY b.report_code, b.fight_id, b.arrival_ms, b.actor_id, b.instance
""",
        [_named(pulls), encounter_id, difficulty, _named(pulls)],
    ).fetchall()
    return [AddCopy((code, fight_id), *rest) for code, fight_id, *rest in rows]
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,967 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss_life_rows.py \
  tests/lab/life_nights.py \
  tests/lab/test_boss_life_rows.py
```

Commit message:

```
Read the boss's life and the adds from the lab's database

The full life of a boss is read on every pull held of it, whoever's,
while only our nights and the kills beside them are read moment by
moment: a pull the page leaves out still says how much life the boss has.
```

### Task 3: Measure the boss's life when each phase opens

`life.N`, the median life left when phase N opens, with a unit of its own: a share pooled as a median, where
`Unit.PERCENT` pools a rate. A note can quote it, so the skill that drafts one names it.

**Files:**
- Modify: `.claude/skills/drafting-a-lab-note/SKILL.md`, `src/wowperf/lab/base_measures.py`, `src/wowperf/lab/measures.py`, `src/wowperf/lab/night_measures.py`
- Test: `tests/lab/test_base_measures.py`, `tests/lab/test_measures.py`, `tests/lab/test_night_measures.py`, `tests/test_skills.py`

**Interfaces:**
- Consumes: `read_boss_lives`; `Measure`, `Unit`, `Part`, `phase_names`, as they are
- Produces:
  - `Unit.LEVEL` and `MEDIANS` in `measures.py`
  - `LifeFacts(report_code, fight_id, phase_id, left)` and `BaseRows.lives` in `base_measures.py`
  - the measure `life.N`, `N` the log's number for the phase

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_base_measures.py`:

````diff
--- a/tests/lab/test_base_measures.py
+++ b/tests/lab/test_base_measures.py
@@ -11,13 +11,23 @@ from wowperf.lab.base_measures import (
     ABILITY_ROWS,
     BaseRows,
     DeathFacts,
+    LifeFacts,
     PhaseFacts,
     PullFacts,
     base_measures,
     measured_abilities,
     phase_names,
 )
-from wowperf.lab.measures import Measure, MeasuredAbility, Part, PullKey, read_measure
+from wowperf.lab.figures import Badge
+from wowperf.lab.measures import (
+    Better,
+    Measure,
+    MeasuredAbility,
+    Part,
+    PullKey,
+    Verdict,
+    read_measure,
+)
 from wowperf.lab.reach import Outcome
 
 OLDER, BEFORE, NOW, KILLS = "o", "p", "q", "k"
@@ -53,6 +63,10 @@ def death(
     )
 
 
+def life(n: int, phase_id: int, left: float, night: str = NOW) -> LifeFacts:
+    return LifeFacts(report_code=night, fight_id=n, phase_id=phase_id, left=left)
+
+
 def measured(rows: BaseRows, asked: Sequence[str] = ()) -> dict[str, Measure]:
     nights: list[set[PullKey]] = [
         {(p.report_code, p.fight_id) for p in rows.pulls if p.report_code == night}
@@ -471,3 +485,52 @@ def test_an_ability_killing_in_an_intermission_says_so() -> None:
     assert measured(rows)["death.2.900"].label == (
         "Morts par Bolt 900, pour 10 min d'intermission"
     )
+
+
+def test_the_boss_s_life_is_measured_where_a_phase_past_the_first_opens() -> None:
+    rows = BaseRows(
+        pulls=(pull(1), pull(2), pull(1, KILLS, Outcome.KILL)),
+        phases=(
+            phase(1, 1, 100), phase(1, 2, 100), phase(2, 1, 100),
+            phase(1, 1, 100, KILLS), phase(1, 2, 100, KILLS), phase(1, 3, 100, KILLS, True),
+        ),
+        lives=(
+            life(1, 1, 100.0), life(2, 1, 100.0), life(1, 2, 64.3), life(1, 2, 62.1, KILLS),
+            life(1, 3, 37.0, KILLS),
+        ),
+    )
+    found = {key: each for key, each in measured(rows).items() if key.startswith("life.")}
+
+    # The intermission is one only the kill reached: nothing of ours to measure there.
+    assert set(found) == {"life.2"}
+    assert found["life.2"].label == "Vie du boss à l'ouverture de P2"
+    assert found["life.2"].parts == {(NOW, 1): Part(64.3), (KILLS, 1): Part(62.1)}
+    assert (found["life.2"].better, found["life.2"].badge) == (Better.LOWER, Badge.DERIVED)
+    assert found["life.2"].against_kills
+
+
+def test_the_boss_s_life_at_an_intermission_says_so() -> None:
+    rows = BaseRows(
+        pulls=(pull(1),),
+        phases=(phase(1, 1, 100), phase(1, 2, 100, is_intermission=True)),
+        lives=(life(1, 2, 64.3),),
+    )
+
+    assert measured(rows)["life.2"].label == "Vie du boss à l'ouverture de l'intermission"
+
+
+def test_a_boss_left_higher_than_the_night_before_is_worse() -> None:
+    before = [life(n, 2, 60 + n / 10, BEFORE) for n in range(1, 12)]
+    now = [life(n, 2, 65 + n / 10) for n in range(1, 12)]
+    pulls = [pull(n, night) for night in (BEFORE, NOW) for n in range(1, 12)]
+    rows = BaseRows(
+        pulls=tuple(pulls),
+        phases=tuple(phase(p.fight_id, n, 100, p.report_code) for p in pulls for n in (1, 2)),
+        lives=(*before, *now),
+    )
+    nights = [[(night, n) for n in range(1, 12)] for night in (BEFORE, NOW)]
+
+    read = read_measure(measured(rows)["life.2"], nights, ())
+
+    assert read.nights == ("60,6 %", "65,6 %")
+    assert read.verdict is Verdict.WORSE
````

Modify `tests/lab/test_measures.py`:

````diff
--- a/tests/lab/test_measures.py
+++ b/tests/lab/test_measures.py
@@ -9,6 +9,7 @@ from wowperf.lab.figures import Badge
 from wowperf.lab.measures import (
     CHANCE_PERCENT,
     DEALS,
+    MEDIANS,
     Better,
     Judgement,
     Measure,
@@ -55,8 +56,9 @@ def clocks(before: list[int], now: list[int]) -> dict[PullKey, Part]:
     }
 
 
-def test_one_value_a_pull_pools_as_a_median() -> None:
-    assert pooled(Unit.CLOCK, [Part(10), Part(90), Part(20)]) == 20
+@pytest.mark.parametrize("unit", [Unit.CLOCK, Unit.LEVEL])
+def test_one_value_a_pull_pools_as_a_median(unit: Unit) -> None:
+    assert pooled(unit, [Part(10), Part(90), Part(20)]) == 20
 
 
 @pytest.mark.parametrize(
@@ -71,7 +73,7 @@ def test_amounts_pool_as_one_rate_over_all_they_are_out_of(unit: Unit, figure: f
 @pytest.mark.parametrize("unit", list(Unit))
 def test_no_part_or_nothing_to_be_out_of_makes_no_figure(unit: Unit) -> None:
     assert pooled(unit, []) is None
-    if unit is not Unit.CLOCK:
+    if unit not in MEDIANS:
         assert pooled(unit, [Part(0, 0)]) is None
 
 
@@ -80,6 +82,7 @@ def test_no_part_or_nothing_to_be_out_of_makes_no_figure(unit: Unit) -> None:
     [
         (Unit.CLOCK, 160_213, "2:40"),
         (Unit.PERCENT, 16.83, "16,8 %"),
+        (Unit.LEVEL, 64.27, "64,3 %"),
         (Unit.PER_HUNDRED, 2.68, "2,7"),
         (Unit.PER_TEN_MINUTES, 4.8, "4,8"),
     ],
````

Modify `tests/lab/test_night_measures.py`:

````diff
--- a/tests/lab/test_night_measures.py
+++ b/tests/lab/test_night_measures.py
@@ -10,6 +10,7 @@ import pytest
 
 from tests.lab.contact_nights import rich_contacts
 from tests.lab.fixture import CODE, LabApi, provisioned
+from tests.lab.life_nights import boss_pull, steady, steady_night
 from tests.lab.rows import (
     ENCOUNTER,
     ability,
@@ -377,3 +378,36 @@ def test_a_boss_with_no_mechanic_has_nothing_unread(con: Connection) -> None:
     our_nights(con)
 
     assert read(con, "n4").unread == ()
+
+
+def test_the_boss_s_life_is_measured_on_our_nights_and_on_the_kills_near_us(
+    con: Connection,
+) -> None:
+    steady_night(con, "n1", 30, 32, 34, report_start_ms=DAY)
+    steady_night(con, "n2", 38, 40, 44, report_start_ms=2 * DAY)
+    for index, code in enumerate(("k1", "k2", "k3")):
+        boss_pull(con, 1, [(90, 41 + index), (150, 59 - index)], code=code, side="others",
+                  kill=True)
+        put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
+    for code, pulls in (("n1", 3), ("n2", 3), ("k1", 1), ("k2", 1), ("k3", 1)):
+        put(con, "players", *(
+            player(n, 11, "Emberkin", report_code=code) for n in range(1, pulls + 1)
+        ))
+
+    found = reading(read(con, "n2"), "life.2")
+
+    assert (found.nights, found.kills) == (("68,0 %", "60,0 %"), "58,0 %")
+
+
+def test_a_pull_lost_before_the_phase_opens_has_no_life_there(con: Connection) -> None:
+    steady_night(con, "n1", 40, 40, 40)
+    boss_pull(con, 4, steady(10, by_s=20), lost_s=50, code="n1")
+
+    assert reading(read(con, "n1"), "life.2").nights == ("60,0 %",)
+
+
+def test_a_boss_whose_life_is_not_read_has_no_measure_of_it(con: Connection) -> None:
+    """Nothing hurt the boss of these nights."""
+    our_nights(con, ("n1", "n2"))
+
+    assert not any(each.key.startswith("life.") for each in read(con, "n2").readings)
````

Modify `tests/test_skills.py`:

````diff
--- a/tests/test_skills.py
+++ b/tests/test_skills.py
@@ -9,8 +9,9 @@ import pytest
 from typer.testing import CliRunner
 
 from tests.lab.contact_nights import rich_contacts
+from tests.lab.life_nights import hurt, steady
 from tests.lab.rows import ENCOUNTER
-from tests.lab.test_night_measures import our_nights, their_kills
+from tests.lab.test_night_measures import NIGHTS, our_nights, their_kills
 from tests.test_cli import plain
 from wowperf.cli import DEFAULT_LAB_DIR, app
 from wowperf.domain.findings import Finding
@@ -212,10 +213,14 @@ def test_every_field_a_reference_carries_is_enumerated_by_the_interpretation_ski
 def night_measures(
     tmp_path: Path, asked: tuple[str, ...] = (), rules: BossRules = NO_BOSS_RULES
 ) -> NightMeasures:
-    """A lab night's measures, with two nights before it and kills near it."""
+    """A lab night's measures, with two nights before it and kills near it, on a boss hurt as
+    much as its health says: it is at 50 % on the first night, and one lower on each."""
     con = connect(tmp_path / "lab.duckdb")
     try:
         our_nights(con)
+        for index, code in enumerate(NIGHTS):
+            for fight_id in (1, 2):
+                hurt(con, fight_id, steady(50 + index), code)
         their_kills(con)
         return read_night_measures(con, "n4", ENCOUNTER, "Ula'tek", 5, asked, rules)
     finally:
@@ -266,9 +271,9 @@ def test_the_note_skill_names_every_measure_any_boss_has(tmp_path: Path) -> None
     keys = {reading.key for reading in measures.readings}
     # A boss that names no phase keys a death by its ability alone.
     keys.add(death_key(None, 900))
-    keys = {re.sub(r"\.2\.", ".N.", key).replace("900", "<ability id>") for key in keys}
+    keys = {re.sub(r"\.2\b", ".N", key).replace("900", "<ability id>") for key in keys}
 
-    assert len(keys) == 8
+    assert len(keys) == 9
     assert sorted(key for key in keys if f"| `{key}` |" not in text) == []
 
 
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_measures.py \
  tests/lab/test_base_measures.py \
  tests/lab/test_night_measures.py \
  tests/test_skills.py
```

Expected, as observed file by file:

- `tests/lab/test_measures.py`: does not import, `ImportError: cannot import name 'MEDIANS' from 'wowperf.lab.measures'`
- `tests/lab/test_base_measures.py`: does not import, `ImportError: cannot import name 'LifeFacts' from 'wowperf.lab.base_measures'`
- `tests/lab/test_night_measures.py`: 2 failed, 20 passed, first with `ValueError: not enough values to unpack (expected 1, got 0)`. Failing: `test_the_boss_s_life_is_measured_on_our_nights_and_on_the_kills_near_us`, `test_a_pull_lost_before_the_phase_opens_has_no_life_there`
- `tests/test_skills.py`: 1 failed, 19 passed, first with `AssertionError: assert 8 == 9`. Failing: `test_the_note_skill_names_every_measure_any_boss_has`

- [ ] **Step 3: Write the code**

Modify `.claude/skills/drafting-a-lab-note/SKILL.md`:

````diff
--- a/.claude/skills/drafting-a-lab-note/SKILL.md
+++ b/.claude/skills/drafting-a-lab-note/SKILL.md
@@ -65,12 +65,13 @@ never writes a note itself.
 
 | Key | What it is |
 | --- | --- |
-| `pull.best` | the boss's health at the best wipe; a record, never judged |
+| `pull.best` | the boss's health at the best wipe; a record, never judged, and no progress by itself: where the boss cannot be hurt, pulls lost minutes apart leave it the same |
 | `pull.loss` | when a pull is lost, the median |
 | `death.first` | the first death of a pull, the median |
 | `death.own_ready` | the share of deaths with a defensive ready and not pressed |
 | `phase.N.reached` | the share of pulls that reached the phase |
 | `phase.N.time` | the time held in the phase, the median, while most pulls end there |
+| `life.N` | the boss's life when the phase opens, the median of the pulls not lost by then |
 | `death.N.<ability id>` | deaths to one ability, for ten minutes of the phase; the kills' are read at the moments our pulls were still there |
 | `death.<ability id>` | the same on a boss that names no phase, for ten minutes of pull |
 
````

Modify `src/wowperf/lab/base_measures.py`:

````diff
--- a/src/wowperf/lab/base_measures.py
+++ b/src/wowperf/lab/base_measures.py
@@ -1,4 +1,4 @@
-# ABOUTME: The measures every boss has: the loss, the first death, its phases and what kills.
+# ABOUTME: The measures every boss has: the loss, its phases, its life then, and what kills.
 # ABOUTME: Pure, over rows cut at each pull's loss, ours and the kills' alike; no boss is known.
 
 from collections import Counter, defaultdict
@@ -55,15 +55,25 @@ class DeathFacts(Frozen):
     own_ready: bool
 
 
+class LifeFacts(Frozen):
+    """The boss's life left when one pull opened one phase, in percent (`boss_life.py`)."""
+
+    report_code: str
+    fight_id: int
+    phase_id: int
+    left: float
+
+
 class BaseRows(Frozen):
     """What the base measures read: the pulls of our nights and of the kills beside them."""
 
     pulls: tuple[PullFacts, ...] = ()
     phases: tuple[PhaseFacts, ...] = ()
     deaths: tuple[DeathFacts, ...] = ()
+    lives: tuple[LifeFacts, ...] = ()
 
 
-def _key(row: PullFacts | PhaseFacts | DeathFacts) -> PullKey:
+def _key(row: PullFacts | PhaseFacts | DeathFacts | LifeFacts) -> PullKey:
     return row.report_code, row.fight_id
 
 
@@ -161,6 +171,25 @@ def _phase_measures(
     return measures
 
 
+def _life_measures(rows: BaseRows, ours: Collection[PullKey]) -> list[Measure]:
+    """The boss's life when each phase past the first opened, where a pull of ours opened it."""
+    names = phase_names(rows.phases)
+    lives: dict[int, dict[PullKey, float]] = {}
+    for life in rows.lives:
+        lives.setdefault(life.phase_id, {})[_key(life)] = life.left
+    return [
+        Measure(
+            key=f"life.{phase_id}",
+            label=f"Vie du boss à l'ouverture {_opening(names[phase_id])}",
+            unit=Unit.LEVEL, better=Better.LOWER, badge=Badge.DERIVED,
+            parts={pull: Part(left) for pull, left in lives[phase_id].items()},
+            against_kills=True,
+        )
+        for phase_id in sorted(names)[1:]
+        if any(pull in ours for pull in lives.get(phase_id, ()))
+    ]
+
+
 def _placed(rows: BaseRows) -> list[DeathFacts]:
     """The deaths that came in a phase some pull lived in, or, on a boss that names no phase,
     every death. One at the very instant a phase opens is in that phase, where its pull spent no
@@ -222,6 +251,10 @@ def measured_abilities(
     )
 
 
+def _opening(phase: str) -> str:
+    return f"de {phase}" if phase.startswith("P") else f"de l'{phase}"
+
+
 def _place(phase: str | None) -> str:
     """The phase as a label counts ten minutes of it."""
     if phase is None:
@@ -284,5 +317,6 @@ def base_measures(
     return (
         *_pull_measures(rows),
         *_phase_measures(rows, ours, compared),
+        *_life_measures(rows, ours),
         *_death_measures(rows, nights, asked),
     )
````

Modify `src/wowperf/lab/measures.py`:

````diff
--- a/src/wowperf/lab/measures.py
+++ b/src/wowperf/lab/measures.py
@@ -30,17 +30,21 @@ SEED = 20_261_222
 class Unit(StrEnum):
     """What a measure's figure is, which says how its parts pool.
 
-    CLOCK is a moment or a length in ms, one per pull, pooled as a median. The three others
-    are an amount and what it is out of, pooled as a rate: a PERCENT, a count PER_HUNDRED, or
-    a count PER_TEN_MINUTES of so many ms.
+    CLOCK is a moment or a length in ms and LEVEL a share in percent, one per pull, pooled as a
+    median. The three others are an amount and what it is out of, pooled as a rate: a PERCENT,
+    a count PER_HUNDRED, or a count PER_TEN_MINUTES of so many ms.
     """
 
     CLOCK = "clock"
+    LEVEL = "level"
     PERCENT = "percent"
     PER_HUNDRED = "per_hundred"
     PER_TEN_MINUTES = "per_ten_minutes"
 
 
+MEDIANS = frozenset({Unit.CLOCK, Unit.LEVEL})
+"""The units whose figure is the median of the pulls', and not a rate."""
+
 SCALE = {Unit.PERCENT: 100, Unit.PER_HUNDRED: 100, Unit.PER_TEN_MINUTES: 600_000}
 """What a rate is multiplied by to be read in its unit."""
 
@@ -87,7 +91,7 @@ class MeasuredAbility(Frozen):
 
 def pooled(unit: Unit, parts: Sequence[Part]) -> float | None:
     """The figure `parts` make together, or None where they say nothing."""
-    if not parts or (unit is not Unit.CLOCK and not sum(part.out_of for part in parts)):
+    if not parts or (unit not in MEDIANS and not sum(part.out_of for part in parts)):
         return None
     return _figure(unit, parts)
 
@@ -95,7 +99,7 @@ def pooled(unit: Unit, parts: Sequence[Part]) -> float | None:
 def _figure(unit: Unit, parts: Sequence[Part]) -> float:
     """The figure of parts that say something: at least one, and for a rate not all out of
     nothing."""
-    if unit is Unit.CLOCK:
+    if unit in MEDIANS:
         return median(part.amount for part in parts)
     return SCALE[unit] * sum(part.amount for part in parts) / sum(part.out_of for part in parts)
 
@@ -105,7 +109,8 @@ def value_text(unit: Unit, value: float) -> str:
     label says what it is out of."""
     if unit is Unit.CLOCK:
         return clock(value)
-    return f"{percent_text(value)} %" if unit is Unit.PERCENT else percent_text(value)
+    shown = percent_text(value)
+    return f"{shown} %" if unit in (Unit.PERCENT, Unit.LEVEL) else shown
 
 
 class Verdict(StrEnum):
````

Modify `src/wowperf/lab/night_measures.py`:

````diff
--- a/src/wowperf/lab/night_measures.py
+++ b/src/wowperf/lab/night_measures.py
@@ -7,11 +7,13 @@ from collections.abc import Collection, Sequence
 from wowperf.lab.base_measures import (
     BaseRows,
     DeathFacts,
+    LifeFacts,
     PhaseFacts,
     PullFacts,
     base_measures,
     measured_abilities,
 )
+from wowperf.lab.boss_life_rows import read_boss_lives
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules
 from wowperf.lab.contacts_model import ContactRow
 from wowperf.lab.database import Connection, records
@@ -91,6 +93,8 @@ def _read_rows(
             scope,
         )
 
+    lives = read_boss_lives(con, encounter_id, difficulty, nights, kills)
+    read_on = [*(night.pulls for night in lives.nights.values()), lives.kills]
     return BaseRows.model_validate(
         {
             "pulls": read(", ".join(PullFacts.model_fields), "boss_pulls"),
@@ -98,6 +102,14 @@ def _read_rows(
                 ", ".join(PhaseFacts.model_fields), "phase_time", "phase_id IS NOT NULL"
             ),
             "deaths": read(", ".join(DeathFacts.model_fields), "phase_deaths"),
+            "lives": [
+                LifeFacts(
+                    report_code=code, fight_id=fight_id, phase_id=phase_id, left=opened.left
+                )
+                for pulls in read_on
+                for (code, fight_id), life in pulls.items()
+                for phase_id, opened in life.openings.items()
+            ],
         }
     )
 
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,976 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  .claude/skills/drafting-a-lab-note/SKILL.md \
  src/wowperf/lab/base_measures.py \
  src/wowperf/lab/measures.py \
  src/wowperf/lab/night_measures.py \
  tests/lab/test_base_measures.py \
  tests/lab/test_measures.py \
  tests/lab/test_night_measures.py \
  tests/test_skills.py
```

Commit message:

```
Measure the boss's life when each phase opens

Whether a night did better is read on where the first phase left the
boss, not on the best wipe: on Ula'tek the boss cannot be hurt for two
minutes after P2 opens, so pulls lost far apart state the same health.
```

### Task 4: Turn a night's lives into the section's view

Every figure written out and every coordinate computed, so that the template loops and decides nothing.

**Files:**
- Create: `src/wowperf/lab/boss_life_model.py`
- Test: `tests/lab/life_views.py`, `tests/lab/test_boss_life_model.py`

**Interfaces:**
- Consumes: Task 1's functions, `BossLives` and `AddCopy`; `NightPage`, `PullRow`, `at_left`, `ticks` (`night_model.py`), `spread`, `clock`, `percent_text`, `seconds_text`, `share` (`figures.py`), `mob_tips` (`spell_facts.py`)
- Produces:
  - `LifeRules` and `LIFE_RULES`
  - `LifeRows(nights, lives, adds)`
  - `BossLifeView(state, night, before, pulls, unproven, unsized, kills, curve, still, moments, adds, mobs)`
  - `build_boss_life(rows, page, phases, glossary) -> BossLifeView`
  - for the tests, `tests/lab/life_views.py`: `rich_life`, `lone_life`, `unread_life`

- [ ] **Step 1: Write the tests**

Create `tests/lab/life_views.py`:

````python
# ABOUTME: Lives of a boss built by hand, for the tests of the view and of the page.
# ABOUTME: `rich_life` reaches every branch the section words; the rest each leave a part out.

from collections.abc import Mapping, Sequence
from typing import Any

from tests.lab.test_night_model import a_night
from wowperf.lab.boss_life import (
    STEP_MS,
    AddCopy,
    BossLives,
    LifeState,
    Moment,
    NightLives,
    PullLife,
)
from wowperf.lab.boss_life_model import BossLifeView, LifeRows, build_boss_life
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.measures import PullKey
from wowperf.lab.night_model import build_night_page
from wowperf.lab.nights import NightFacts, name_nights

CODE = "abc123"
"""The night `a_night` is: pull 1 is lost, pull 2 a short wipe and pull 3 a kill."""
EARLIER = "n1"
DAY = 86_400_000
NIGHTS = name_nights([
    NightFacts(report_code=EARLIER, report_start_ms=DAY),
    NightFacts(report_code=CODE, report_start_ms=2 * DAY),
])
PHASES = {1: "P1", 2: "P2", 3: "intermission", 4: "P3"}
OPENED_S = {1: 0, 2: 100, 3: 200}
WARDEN, HOUND = 263_001, 263_002


def lived(
    per_step: float, lost_s: int, floor: float = 0, opened_s: Mapping[int, int] = OPENED_S
) -> PullLife:
    """A pull that takes `per_step` percent of the life every five seconds until `floor` is
    left, over at `lost_s`; each phase opens at its second of `opened_s`."""

    def at(ms: int) -> Moment:
        return Moment(ms, max(floor, 100 - per_step * (ms // STEP_MS)))

    lost_ms = 1_000 * lost_s
    return PullLife(
        steps=tuple(at(ms).left for ms in range(0, lost_ms, STEP_MS)),
        end=at(lost_ms),
        openings={
            phase_id: at(1_000 * second)
            for phase_id, second in opened_s.items() if second < lost_s
        },
    )


OURS = {1: lived(1.8, 150, floor=62), 2: lived(1.8, 60), 3: lived(1.9, 240, floor=60)}
BEFORE = [lived(1.5, 160), lived(1.6, 150), lived(1.7, 140), lived(1.7, 40)]
KILLS = [lived(2, 300, floor=50), lived(2.1, 290, floor=45), lived(2.2, 280, floor=40)]


def night(pulls: Mapping[int, PullLife], code: str = CODE, **changes: Any) -> NightLives:
    keyed = {(code, fight_id): pull for fight_id, pull in pulls.items()}
    return NightLives(state=LifeState.READ, pulls=keyed, **changes)


def add(
    pull: PullKey, game_id: int, wave: int, arrival_s: int, took_s: int | None = None,
    dealt: int = 100,
) -> AddCopy:
    """An add of a pull that lasts 150 s."""
    arrival_ms = 1_000 * arrival_s
    return AddCopy(
        pull, game_id, {WARDEN: "Doomscale Warden", HOUND: "Moult Hound"}[game_id], 20, wave,
        arrival_ms, None if took_s is None else arrival_ms + 1_000 * took_s, 150_000, dealt,
    )


def _adds() -> tuple[AddCopy, ...]:
    kills = [
        add((f"k{n}", 1), game_id, wave, arrival_s, took_s=20 * n + 5)
        for n in range(1, 4)
        for game_id, wave, arrival_s in ((WARDEN, 1, 10), (WARDEN, 2, 60), (HOUND, 1, 30))
    ]
    return (
        *kills,
        add((CODE, 1), WARDEN, 1, 10, took_s=34), add((CODE, 3), WARDEN, 1, 10, took_s=80),
        add((CODE, 1), WARDEN, 2, 120, dealt=25), add((CODE, 1), HOUND, 1, 30, took_s=40),
    )


def life_rows(
    ours: NightLives | None = None,
    before: NightLives | None = None,
    kills: Sequence[PullLife] = KILLS,
    adds: Sequence[AddCopy] = (),
) -> LifeRows:
    """A night, the one before it and three kills; the first of the page where `before` is
    not given."""
    return LifeRows(
        nights=NIGHTS if before is not None else NIGHTS[-1:],
        lives=BossLives(
            nights={
                CODE: ours or night(OURS),
                **({} if before is None else {EARLIER: before}),
            },
            kills={(f"k{n}", 1): kill for n, kill in enumerate(kills, start=1)},
        ),
        adds=tuple(adds),
    )


def view(
    rows: LifeRows, glossary: Glossary = NO_GLOSSARY, phases: Mapping[int, str] = PHASES
) -> BossLifeView:
    return build_boss_life(rows, build_night_page(a_night()), phases, glossary)


def rich_life() -> BossLifeView:
    """A night with the one before it, kills, pulls left out for both reasons, a stretch where
    the life stands still, a phase only the kills reach, and adds with a sentence or none."""
    return view(
        life_rows(
            night(OURS, unproven=1, unsized=2),
            before=night(dict(enumerate(BEFORE, start=1)), EARLIER),
            adds=_adds(),
        ),
        Glossary(npcs={WARDEN: "Un gardien à tuer vite."}),
    )


def lone_life() -> BossLifeView:
    """A first night, with no kill beside it."""
    return view(life_rows(night(OURS, unproven=2, unsized=1), kills=()))


def unread_life(state: LifeState) -> BossLifeView:
    return view(life_rows(NightLives(state=state)))
````

Create `tests/lab/test_boss_life_model.py`:

````python
# ABOUTME: The boss's life as a view: the curve's coordinates, the key moments and the adds.
# ABOUTME: Lives in, a frozen section out; every figure is formatted here and tested here.

import pytest

from tests.lab.life_views import (
    BEFORE,
    EARLIER,
    HOUND,
    KILLS,
    OURS,
    PHASES,
    WARDEN,
    add,
    life_rows,
    lived,
    lone_life,
    night,
    rich_life,
    unread_life,
    view,
)
from wowperf.lab.boss_life import LifeState
from wowperf.lab.boss_life_model import (
    BossLifeView,
    Curve,
    KeyMoment,
    NightAt,
    SideCell,
    StillText,
)
from wowperf.lab.figures import Spread
from wowperf.lab.nights import Tone

CODE = "abc123"


def curve_of(life: BossLifeView) -> Curve:
    assert life.curve is not None
    return life.curve


def points(line: str) -> list[tuple[float, float]]:
    found = [each.split(",") for each in line.split()]
    return [(float(left), float(top)) for left, top in found]


@pytest.mark.parametrize("state", [LifeState.TOO_FEW, LifeState.NOT_ONE_LIFE])
def test_a_life_that_cannot_be_read_is_its_state_and_nothing_drawn(state: LifeState) -> None:
    found = unread_life(state)

    assert found.state is state
    assert (found.curve, found.moments, found.adds, found.still) == (None, (), (), ())


def test_the_section_counts_what_it_is_read_on() -> None:
    found = rich_life()

    assert (found.pulls, found.unproven, found.unsized, found.kills) == (3, 1, 2, 3)
    assert found.night.tone is Tone.LATEST
    assert found.before is not None and found.before.report_code == EARLIER


def test_a_night_before_whose_life_is_not_read_is_not_named() -> None:
    before = night({}, EARLIER).model_copy(update={"state": LifeState.NOT_ONE_LIFE})

    assert view(life_rows(before=before)).before is None


def test_the_time_ends_with_our_longest_pull_and_the_life_with_a_mark_below_the_lowest() -> None:
    """The longest is 240 s; a kill is down to 40 % by then, and stands on the mark."""
    found = curve_of(rich_life())

    assert [tick.clock for tick in found.ticks] == ["0:00", "1:00", "2:00", "3:00", "4:00"]
    assert [level.percent for level in found.levels] == [100, 90, 80, 70, 60, 50, 40]
    assert (found.levels[0].top, found.levels[-1].top) == (0, 100)


def test_what_a_kill_does_past_our_longest_pull_does_not_stretch_the_scale() -> None:
    short = night({2: lived(1.8, 60)})

    # At 55 s, the lowest kill still has 75.8 %; it ends at 40 %.
    assert curve_of(view(life_rows(short))).levels[-1].percent == 70


def test_a_pull_hardly_started_still_has_a_scale() -> None:
    found = curve_of(view(life_rows(night({2: lived(0, 5)}), kills=())))

    assert [level.percent for level in found.levels] == [100, 90]


def test_each_pull_ends_on_a_mark_at_its_loss_that_opens_it() -> None:
    first, second, third = curve_of(rich_life()).pulls

    assert [(p.attempt, p.kill, p.clock, p.percent) for p in (first, second, third)] == [
        (1, False, "2:30", "62,0"), (2, False, "1:00", "78,4"), (3, True, "4:00", "60,0")
    ]
    assert first.link.endswith("abc123#fight=1")
    # 78.4 % of life is 21.6 points down a scale of 60, and 60 s a quarter of the way.
    assert (second.left, second.top) == (25, 36)
    assert points(second.points)[0] == (0, 0)
    assert points(second.points)[-1] == (25, 36)
    assert len({p.tip_id for p in (first, second, third)}) == 3


def test_the_band_runs_along_the_highest_kill_and_back_along_the_lowest() -> None:
    found = points(curve_of(rich_life()).band)
    half = len(found) // 2

    # A step in, at 98 % and 97.8 %; the last step before 240 s, at 50 % and 40 %.
    assert found[1] == (2.08, 3.33) and found[-2] == (2.08, 3.67)
    assert found[half - 1] == (97.92, 83.33) and found[half] == (97.92, 100)


def test_the_kills_are_drawn_while_every_one_of_them_is_going() -> None:
    short = [*KILLS[:2], lived(2.2, 100, floor=40)]
    found = curve_of(view(life_rows(kills=short)))

    assert points(found.kills)[-1][0] == pytest.approx(100 * 95 / 240, abs=0.01)
    assert found.strips[19].kills is not None and found.strips[20].kills is None


def test_our_medians_stop_where_fewer_than_three_pulls_are_going() -> None:
    found = curve_of(rich_life())

    # The second pull is lost at 60 s, and the third longest of the night before at 140 s.
    assert points(found.ours)[-1][0] == pytest.approx(100 * 55 / 240, abs=0.01)
    assert points(found.before)[-1][0] == pytest.approx(100 * 135 / 240, abs=0.01)


def test_a_moment_says_each_side_and_what_it_stands_on() -> None:
    strips = curve_of(rich_life()).strips

    assert strips[2].clock == "0:10"
    assert strips[2].ours == NightAt(percent="96,4", pulls=3)
    assert strips[2].before == NightAt(percent="96,7", pulls=4)
    assert strips[2].kills == Spread(median="95,8", low="95,6", high="96,0", count=3)
    assert (strips[12].ours, strips[28].before) == (None, None)


def test_the_moments_cover_the_whole_width_and_no_more() -> None:
    """The longest pull is 62 s: the last step has two seconds left of it."""
    strips = curve_of(view(life_rows(night({2: lived(1.8, 62)})))).strips

    assert len(strips) == 13
    assert strips[0].left == 0
    assert strips[-1].left + strips[-1].width == pytest.approx(100)
    assert strips[-1].width == pytest.approx(100 * 2 / 62, abs=0.02)


def test_a_line_is_drawn_where_our_pulls_opened_a_phase_past_the_start() -> None:
    late = night({1: lived(1.8, 240), 2: lived(1.8, 240, opened_s={1: 0, 2: 120})})

    # P2 opens at 100 s and at 120 s, and the intermission in the first pull alone.
    rules = curve_of(view(life_rows(late))).rules
    assert [rule.name for rule in rules] == ["P2", "intermission"]
    assert [rule.left for rule in rules] == pytest.approx([45.83, 83.33])


def test_a_stretch_is_said_where_a_pull_of_ours_entered_it() -> None:
    """The kills' median stops at 45 % by 135 s."""
    assert rich_life().still == (StillText(start="2:10", end="4:35"),)
    assert view(life_rows(night({2: lived(1.8, 130)}))).still == ()
    assert view(life_rows(night({2: lived(1.8, 131)}))).still != ()


def test_each_phase_past_the_first_that_anyone_reached_is_a_key_moment() -> None:
    second, third = rich_life().moments

    assert second == KeyMoment(
        phase="P2", ours_opening="1:40", kills_opening="1:40",
        ours=NightAt(percent="63,0", pulls=2), before=NightAt(percent="68,0", pulls=3),
        kills=Spread(median="58,0", low="56,0", high="60,0", count=3), within=0,
    )
    assert (third.phase, third.ours_opening, third.ours) == ("intermission", "3:20", NightAt(
        percent="60,0", pulls=1
    ))


def test_a_phase_only_the_kills_reached_has_no_figure_of_ours() -> None:
    [second] = view(life_rows(night({2: lived(1.8, 60)}), kills=KILLS)).moments[:1]

    assert (second.ours_opening, second.ours, second.before, second.within) == (
        None, None, None, None
    )
    assert second.kills_opening == "1:40"


def test_a_pull_level_with_the_highest_kill_is_in_the_range() -> None:
    ours = night({1: lived(2, 150), 2: lived(1.99, 150), 3: lived(2.5, 150)})

    [second] = view(life_rows(ours, kills=[lived(2, 150), lived(2.1, 150)])).moments

    assert second.kills is not None and second.kills.high == "60,0"
    assert second.within == 2


def test_a_boss_that_names_no_phase_has_no_key_moment() -> None:
    ours = night({1: lived(1.8, 150, opened_s={})})
    kills = [lived(2, 300, opened_s={})] * 3

    assert view(life_rows(ours, kills=kills), phases={}).moments == ()


def test_the_adds_are_read_type_by_type_and_wave_by_wave() -> None:
    warden, hound = rich_life().adds

    assert (warden.game_id, warden.name) == (WARDEN, "Doomscale Warden")
    assert (hound.game_id, hound.name) == (HOUND, "Moult Hound")
    first, second = warden.waves
    assert (first.wave, first.arrived, first.limit) == (1, 2, "65")
    assert first.ours == SideCell(took="57", killed=1, judged=2, percent=50)
    assert first.kills == SideCell(took="45", killed=3, judged=3, percent=100)
    assert (first.standing, first.left) == (0, None)
    # It came at 120 s in a pull lost at 150 s: nothing to hold against it.
    assert (second.ours, second.standing, second.left) == (SideCell(took=None), 1, "75")


def test_a_time_is_written_to_the_tenth_of_a_second() -> None:
    kills = [
        add((f"k{n}", 1), WARDEN, 1, 10)._replace(killed_ms=10_000 + 45_163) for n in (1, 2, 3)
    ]
    [warden] = view(life_rows(adds=[*kills, add((CODE, 1), WARDEN, 1, 10)])).adds

    assert (warden.waves[0].kills.took, warden.waves[0].limit) == ("45,2", "45,2")


def test_two_types_of_one_name_are_told_apart() -> None:
    kills = [
        add((f"k{n}", 1), game_id, 1, 10, took_s=20)._replace(name="Egg")
        for n in (1, 2, 3) for game_id in (WARDEN, HOUND)
    ]
    ours = [add((CODE, 1), game_id, 1, 10)._replace(name="Egg") for game_id in (WARDEN, HOUND)]

    assert [kind.shares_name for kind in view(life_rows(adds=[*kills, *ours])).adds] == [
        True, True
    ]
    assert [kind.shares_name for kind in rich_life().adds] == [False, False]


def test_an_add_with_a_sentence_has_its_tooltip_and_one_without_has_none() -> None:
    mobs = rich_life().mobs

    assert set(mobs) == {WARDEN}
    assert mobs[WARDEN].sentence == "Un gardien à tuer vite."


def test_the_adds_of_a_pull_left_out_are_not_counted() -> None:
    kills = [add((f"k{n}", 1), WARDEN, 1, 10, took_s=20) for n in (1, 2, 3)]
    ours = [add((CODE, 1), WARDEN, 1, 10), add((CODE, 9), WARDEN, 1, 10)]

    [warden] = view(life_rows(adds=[*kills, *ours])).adds

    assert warden.waves[0].arrived == 1


def test_without_kills_there_is_our_side_alone_and_no_add_to_judge() -> None:
    found = lone_life()
    drawn = curve_of(found)

    assert (found.kills, found.adds, found.still, found.before) == (0, (), (), None)
    assert (drawn.band, drawn.kills, drawn.before) == ("", "", "")
    assert drawn.ours != ""
    assert all(strip.kills is None for strip in drawn.strips)
    second = found.moments[0]
    assert (second.kills_opening, second.kills, second.within) == (None, None, None)


def test_the_builders_hold_what_they_are_said_to() -> None:
    """The lines the tests above are drawn between."""
    assert [pull.end.at_ms for pull in OURS.values()] == [150_000, 60_000, 240_000]
    assert sorted(pull.end.at_ms for pull in BEFORE) == [40_000, 140_000, 150_000, 160_000]
    assert 4 in PHASES and all(4 not in kill.openings for kill in KILLS)
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_boss_life_model.py
```

Expected, as observed file by file:

- `tests/lab/test_boss_life_model.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.boss_life_model'`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/boss_life_model.py`:

````python
# ABOUTME: The boss's life as the night page draws it: its curve, its key moments and its adds.
# ABOUTME: Pure: every figure written out and every coordinate computed; the template words them.

import math
from collections.abc import Mapping, Sequence
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.lab.boss_life import (
    IN_TIME,
    LEAST_PULLS,
    MOST_KILLS,
    OFF_POINTS,
    STEP_MS,
    STILL_MS,
    STILL_POINTS,
    AddCopy,
    AddKind,
    AddSide,
    AddWave,
    BossLives,
    LifeState,
    Moment,
    NightLives,
    PullLife,
    adds_that_matter,
    median_line,
    still_stretches,
)
from wowperf.lab.figures import Spread, clock, percent_text, seconds_text, share, spread
from wowperf.lab.glossary import Glossary
from wowperf.lab.night_model import NightPage, PullRow, Tick, at_left, ticks
from wowperf.lab.nights import Night
from wowperf.lab.spell_facts import Mob, mob_tips

LEVEL_POINTS = 10
"""The curve's scale is marked every so many points, and its foot stands on one of them."""


class LifeRules(Frozen):
    """The section's rules, as the page states them."""

    step_seconds: int
    off_points: int
    least_pulls: int
    still_seconds: int
    still_points: str
    in_time_percent: int
    kills_percent: int


LIFE_RULES = LifeRules(
    step_seconds=STEP_MS // 1000,
    off_points=OFF_POINTS,
    least_pulls=LEAST_PULLS,
    still_seconds=STILL_MS // 1000,
    still_points=percent_text(STILL_POINTS),
    in_time_percent=round(100 * IN_TIME),
    kills_percent=round(100 * MOST_KILLS),
)


class LifeRows(Frozen):
    """What the section reads: the boss's life on the night and the one before it, the page's
    own last, and on the kills beside them; and every add of that night and of those kills."""

    nights: tuple[Night, ...]
    lives: BossLives
    adds: tuple[AddCopy, ...] = ()


class Level(Frozen):
    top: float
    percent: int


class PullCurve(Frozen):
    """One pull's life up to its loss, and the mark it ends on."""

    attempt: int
    kill: bool
    link: str
    points: str
    left: float
    top: float
    clock: str
    percent: str
    tip_id: str


class NightAt(Frozen):
    """The median life of a night's pulls still going at a moment, and how many they are."""

    percent: str
    pulls: int


class LifeStrip(Frozen):
    """One step of the curve: its hover strip, and what its tooltip says."""

    tip_id: str
    left: float
    width: float
    clock: str
    ours: NightAt | None
    before: NightAt | None
    kills: Spread | None


class PhaseRule(Frozen):
    name: str
    left: float


class Curve(Frozen):
    """The curve, every coordinate in a 100 by 100 box. `band` runs along the highest kills and
    back along the lowest; it and `kills` are empty without kills, `before` without a night."""

    ticks: tuple[Tick, ...]
    levels: tuple[Level, ...]
    rules: tuple[PhaseRule, ...]
    band: str
    kills: str
    before: str
    ours: str
    pulls: tuple[PullCurve, ...]
    strips: tuple[LifeStrip, ...]


class StillText(Frozen):
    start: str
    end: str


class KeyMoment(Frozen):
    """The opening of a phase. `within` counts our pulls at or below the highest kill, None
    where either side has none."""

    phase: str
    ours_opening: str | None
    kills_opening: str | None
    ours: NightAt | None
    before: NightAt | None
    kills: Spread | None
    within: int | None


class SideCell(Frozen):
    """One side of a wave: `killed` in time out of those `judged`, all None where none is."""

    took: str | None
    killed: int | None = None
    judged: int | None = None
    percent: int | None = None


class WaveRow(Frozen):
    wave: int
    arrived: int
    ours: SideCell
    kills: SideCell
    limit: str | None
    standing: int
    left: str | None


class AddTable(Frozen):
    game_id: int
    name: str | None
    shares_name: bool
    waves: tuple[WaveRow, ...]


class BossLifeView(Frozen):
    """The section. Below `LifeState.READ` it has its state alone. `kills` is how many kills it
    is read against, none where they are too few."""

    state: LifeState
    night: Night
    before: Night | None = None
    pulls: int = 0
    unproven: int = 0
    unsized: int = 0
    kills: int = 0
    curve: Curve | None = None
    still: tuple[StillText, ...] = ()
    moments: tuple[KeyMoment, ...] = ()
    adds: tuple[AddTable, ...] = ()
    mobs: dict[int, Mob] = {}


def _points(line: Sequence[tuple[float, float]]) -> str:
    return " ".join(f"{left:g},{top:g}" for left, top in line)


class _Box:
    """The curve's box: time runs across to `axis_ms`, and the life down from 100 % to `foot`."""

    def __init__(self, axis_ms: int, lowest: float) -> None:
        self.axis_ms = axis_ms
        self.foot = min(LEVEL_POINTS * math.floor(lowest / LEVEL_POINTS), 100 - LEVEL_POINTS)

    def top(self, left: float) -> float:
        return round(100 * (100 - left) / (100 - self.foot), 2)

    def at(self, moment: Moment) -> tuple[float, float]:
        return at_left(moment.at_ms, self.axis_ms), self.top(moment.left)

    def line(self, lives: Sequence[float]) -> list[tuple[float, float]]:
        """A life read every step, as far as the axis runs."""
        moments = (Moment(step * STEP_MS, left) for step, left in enumerate(lives))
        return [self.at(moment) for moment in moments if moment.at_ms <= self.axis_ms]

    def levels(self) -> tuple[Level, ...]:
        return tuple(
            Level(top=self.top(percent), percent=percent)
            for percent in range(100, self.foot - 1, -LEVEL_POINTS)
        )


def _percent(left: float) -> str:
    return percent_text(left)


def _night_at(line: Sequence[tuple[float, int]], step: int) -> NightAt | None:
    if step >= len(line):
        return None
    left, pulls = line[step]
    return NightAt(percent=_percent(left), pulls=pulls)


def _pull_curve(box: _Box, row: PullRow, life: PullLife) -> PullCurve:
    left, top = box.at(life.end)
    return PullCurve(
        attempt=row.attempt, kill=row.kill, link=row.link,
        points=_points([*box.line(life.steps), (left, top)]),
        left=left, top=top, clock=clock(life.end.at_ms), percent=_percent(life.end.left),
        tip_id=f"tip-life-pull-{row.attempt}",
    )


def _curve(
    ours: Mapping[int, PullLife], before: Sequence[PullLife], kills: Sequence[PullLife],
    rows: Sequence[PullRow], phases: Mapping[int, str],
) -> Curve:
    pulls = list(ours.values())
    axis_ms = max(pull.end.at_ms for pull in pulls) or 1
    steps = math.ceil(axis_ms / STEP_MS)
    now, earlier = median_line(pulls), median_line(before)
    # Every kill is read for as long as all of them are going: past the end of the shortest, the
    # band would change hands.
    going = min((len(kill.steps) for kill in kills), default=0)
    theirs = [[kill.steps[step] for kill in kills] for step in range(min(steps, going))]
    box = _Box(
        axis_ms,
        min(
            *(pull.end.left for pull in pulls), *(left for left, _ in earlier[:steps]),
            *(min(step) for step in theirs), 100.0,
        ),
    )
    highest = box.line([max(step) for step in theirs])
    lowest = box.line([min(step) for step in theirs])
    openings: dict[int, list[int]] = {}
    for pull in pulls:
        for phase_id, opened in pull.openings.items():
            if opened.at_ms > 0 and phase_id in phases:
                openings.setdefault(phase_id, []).append(opened.at_ms)
    return Curve(
        ticks=ticks(axis_ms),
        levels=box.levels(),
        rules=tuple(
            PhaseRule(name=phases[phase_id], left=at_left(median(found), axis_ms))
            for phase_id, found in sorted(openings.items())
        ),
        band=_points([*highest, *reversed(lowest)]),
        kills=_points(box.line([median(step) for step in theirs])),
        before=_points(box.line([left for left, _ in earlier])),
        ours=_points(box.line([left for left, _ in now])),
        pulls=tuple(
            _pull_curve(box, row, ours[row.fight_id]) for row in rows if row.fight_id in ours
        ),
        strips=tuple(
            LifeStrip(
                tip_id=f"tip-life-{step}",
                left=at_left(step * STEP_MS, axis_ms),
                width=round(
                    min(at_left(STEP_MS, axis_ms), 100 - at_left(step * STEP_MS, axis_ms)), 2
                ),
                clock=clock(step * STEP_MS),
                ours=_night_at(now, step),
                before=_night_at(earlier, step),
                kills=spread(theirs[step], _percent) if step < len(theirs) else None,
            )
            for step in range(steps)
        ),
    )


def _opened(pulls: Sequence[PullLife], phase_id: int) -> list[Moment]:
    return [pull.openings[phase_id] for pull in pulls if phase_id in pull.openings]


def _over(moments: Sequence[Moment]) -> NightAt | None:
    if not moments:
        return None
    return NightAt(
        percent=_percent(median(moment.left for moment in moments)), pulls=len(moments)
    )


def _when(moments: Sequence[Moment]) -> str | None:
    return clock(median(moment.at_ms for moment in moments)) if moments else None


def _moments(
    ours: Sequence[PullLife], before: Sequence[PullLife], kills: Sequence[PullLife],
    phases: Mapping[int, str],
) -> tuple[KeyMoment, ...]:
    """A row for each phase past the first that a pull of ours or a kill reached."""
    rows = []
    for phase_id in sorted(phases)[1:]:
        mine, theirs = _opened(ours, phase_id), _opened(kills, phase_id)
        if not mine and not theirs:
            continue
        highest = max((moment.left for moment in theirs), default=None)
        rows.append(
            KeyMoment(
                phase=phases[phase_id],
                ours_opening=_when(mine), kills_opening=_when(theirs),
                ours=_over(mine), before=_over(_opened(before, phase_id)),
                kills=spread([moment.left for moment in theirs], _percent),
                within=(
                    None if highest is None or not mine
                    else sum(moment.left <= highest for moment in mine)
                ),
            )
        )
    return tuple(rows)


def _seconds(ms: float | None) -> str | None:
    return None if ms is None else seconds_text(100 * round(ms / 100))


def _side(side: AddSide) -> SideCell:
    took = _seconds(side.took_ms)
    if side.in_time is None or not side.in_time.judged:
        return SideCell(took=took)
    killed, judged = side.in_time
    return SideCell(took=took, killed=killed, judged=judged, percent=share(killed, judged))


def _wave(wave: AddWave) -> WaveRow:
    return WaveRow(
        wave=wave.wave, arrived=wave.ours.arrived, ours=_side(wave.ours),
        kills=_side(wave.kills), limit=_seconds(wave.limit_ms), standing=wave.standing,
        left=None if wave.left is None else f"{wave.left:.0f}",
    )


def _tables(kinds: Sequence[AddKind]) -> tuple[AddTable, ...]:
    names = [kind.name for kind in kinds]
    return tuple(
        AddTable(
            game_id=kind.game_id, name=kind.name,
            shares_name=kind.name is not None and names.count(kind.name) > 1,
            waves=tuple(_wave(wave) for wave in kind.waves),
        )
        for kind in kinds
    )


def build_boss_life(
    rows: LifeRows, page: NightPage, phases: Mapping[int, str], glossary: Glossary
) -> BossLifeView:
    """The section of `page`'s night. `phases` is what the raid calls each phase, by its id."""
    night, before = rows.nights[-1], rows.nights[-2] if len(rows.nights) > 1 else None
    lives: NightLives = rows.lives.nights[night.report_code]
    if lives.state is not LifeState.READ:
        return BossLifeView(state=lives.state, night=night)
    ours = {fight_id: life for (_, fight_id), life in lives.pulls.items()}
    earlier = (
        [] if before is None else list(rows.lives.nights[before.report_code].pulls.values())
    )
    kills = list(rows.lives.kills.values())
    curve = _curve(ours, earlier, kills, page.pulls, phases)
    longest = max(life.end.at_ms for life in ours.values())
    tables = _tables(
        adds_that_matter(
            [copy for copy in rows.adds if copy.pull in lives.pulls],
            [copy for copy in rows.adds if copy.pull in rows.lives.kills],
            len(kills),
        )
    )
    return BossLifeView(
        state=lives.state, night=night, before=before if earlier else None,
        pulls=len(ours), unproven=lives.unproven, unsized=lives.unsized, kills=len(kills),
        curve=curve,
        still=tuple(
            StillText(start=clock(each.start_ms), end=clock(each.end_ms))
            for each in still_stretches(kills)
            if each.start_ms < longest
        ),
        moments=_moments(list(ours.values()), earlier, kills, phases),
        adds=tables,
        mobs=mob_tips({table.game_id: table.name for table in tables}, (), glossary),
    )
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,002 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss_life_model.py \
  tests/lab/life_views.py \
  tests/lab/test_boss_life_model.py
```

Commit message:

```
Turn a night's lives into the section's view

The template loops and decides nothing: which pulls stand in the kills'
range, where a line stops for want of pulls and what each moment stands
on are judgements, so they are made and tested here.
```

### Task 5: Draw the boss's life on the night page

The section after « Pourquoi on wipe », its part of the method and its tooltips. The page's script does not change:
it already shows any tooltip and follows any link. `CLAUDE.md` says what the page now holds, and the end-to-end test
checks the full life on the one pull it loads.

**Files:**
- Create: `src/wowperf/lab/pages/boss_life.css`, `src/wowperf/lab/pages/boss_life.html.j2`
- Modify: `CLAUDE.md`, `src/wowperf/lab/night.py`, `src/wowperf/lab/pages/contacts.html.j2`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/render.py`
- Test: `tests/e2e/test_lab_e2e.py`, `tests/lab/mechanics/eggs/test_night_section.py`, `tests/lab/openings.py`, `tests/lab/test_boss_life_page.py`, `tests/lab/test_contacts_page.py`

**Interfaces:**
- Consumes: `build_boss_life`, `LifeRows`, `LIFE_RULES`; `read_boss_lives`, `read_add_copies`, `read_totals`, `kills_near`
- Produces:
  - `read_life(con, measures) -> LifeRows` in `night.py`
  - `render_night_page(page, opening, deaths, life)`

- [ ] **Step 1: Write the tests**

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -16,6 +16,8 @@ from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUE
 from wowperf.cli import build_client
 from wowperf.lab.base_measures import death_key
 from wowperf.lab.boss import write_boss_page
+from wowperf.lab.boss_life import full_lives
+from wowperf.lab.boss_life_rows import read_totals
 from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.contact_rows import read_contacts
 from wowperf.lab.falls import positions_of
@@ -391,6 +393,7 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
             "SELECT count(*) FROM death_kinds WHERE before_loss"
         ).fetchall()
         left = [float(share) for (share,) in con.execute(BALANCE_QUERY).fetchall()]
+        [hurt] = read_totals(con, 3492, 5)
     finally:
         con.close()
     source = note_path(tmp_path / "notes", MYTHIC_REPORT, 3492)
@@ -453,6 +456,12 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
     # the death. Not at every one: a maximum life that changes on the way moves the sum.
     assert html.count('<article class="mort card"') == counted > 0
     assert left and abs(median(left)) <= 0.05
+    # One pull says nothing of the boss's life, since it would be its own check: the page says that
+    # it lacks some. Counted three times over, its hits give the life every pull we hold of this
+    # boss agrees on, 1,673 million (design 2026-12-24-lab-boss-life-design.md section 3.2).
+    lacking = "Trop peu de pulls pour lire la vie du boss" in html
+    assert lacking and full_lives([hurt]) == {}
+    assert full_lives([hurt] * 3) == {20: pytest.approx(1_673_000_000, rel=0.01)}
     # The page opens on the note, its figures the eggs' own as the measures file writes them.
     assert page.note_status is NoteStatus.DRAFT
     [lost] = measures_in(page.measures)["eggs.lost.1"]["nights"]
````

Modify `tests/lab/mechanics/eggs/test_night_section.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_night_section.py
+++ b/tests/lab/mechanics/eggs/test_night_section.py
@@ -59,7 +59,7 @@ def test_the_page_with_eggs_keeps_the_page_rules_and_speaks_french() -> None:
 def test_the_section_sits_after_the_defensives_and_before_the_method() -> None:
     ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', eggs_html())
 
-    assert ids == ["ouverture", "wipes", "contacts", "defensifs", "oeufs", "methode"]
+    assert ids == ["ouverture", "wipes", "vie", "contacts", "defensifs", "oeufs", "methode"]
 
 
 def test_a_night_without_an_entry_has_no_eggs_section_and_no_eggs_method() -> None:
````

Modify `tests/lab/openings.py`:

````diff
--- a/tests/lab/openings.py
+++ b/tests/lab/openings.py
@@ -1,6 +1,8 @@
 # ABOUTME: Openings and notes the night page's tests are drawn from, built from readings alone.
 # ABOUTME: `night_html` draws a night on its first night, for the tests that ask no more of it.
 
+from wowperf.lab.boss_life import LifeState
+from wowperf.lab.boss_life_model import BossLifeView
 from wowperf.lab.cards import build_deaths
 from wowperf.lab.contacts_model import NO_CONTACTS, ContactsView
 from wowperf.lab.figures import Badge
@@ -64,8 +66,15 @@ FIRST = build_opening(
 )
 
 
+NO_LIFE = BossLifeView(state=LifeState.TOO_FEW, night=FIRST.nights[-1])
+"""The section of a night with too few pulls to read the boss's life on."""
+
+
 def night_html(
-    rows: NightRows, opening: Opening = FIRST, contacts: ContactsView = NO_CONTACTS
+    rows: NightRows,
+    opening: Opening = FIRST,
+    contacts: ContactsView = NO_CONTACTS,
+    life: BossLifeView = NO_LIFE,
 ) -> str:
     page = build_night_page(rows, contacts)
-    return render_night_page(page, opening, build_deaths(rows, page))
+    return render_night_page(page, opening, build_deaths(rows, page), life)
````

Create `tests/lab/test_boss_life_page.py`:

````python
# ABOUTME: The section on the boss's life as the night page draws it, and as the command writes it.
# ABOUTME: Its words with kills and without, with a night before and without, and when unread.

import re
from collections.abc import Iterator
from html import unescape
from pathlib import Path

import pytest

from tests.lab.fixture import CODE as LOADED
from tests.lab.fixture import LabApi, provisioned
from tests.lab.life_nights import GUARD, PERCENT, RAIDER, boss_pull, steady_night
from tests.lab.life_views import lone_life, rich_life, unread_life
from tests.lab.openings import FIRST, night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.rows import ENCOUNTER, actor, dealt, life, player, put, reference
from tests.lab.test_night_model import a_night
from tests.lab.test_night_page import ENGLISH, tip_text, visible_text
from wowperf.lab.boss_life import LifeState
from wowperf.lab.boss_life_model import BossLifeView
from wowperf.lab.database import Connection
from wowperf.lab.night import write_night_page
from wowperf.lab.store import connect, load_report


def page(drawn: BossLifeView) -> str:
    return night_html(a_night(), FIRST, life=drawn)


def section(html: str) -> str:
    found = re.search(r'<section class="band" id="vie">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def said(html: str) -> str:
    return " ".join(unescape(visible_text(html)).split())


def card(html: str, card_id: str) -> str:
    return section(html).split(f'id="{card_id}">')[1].split('<div class="card')[0]


def rows_of(table: str) -> list[list[str]]:
    body = table.split("<tbody>")[1].split("</tbody>")[0]
    return [
        [said(cell) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        for row in body.split("</tr>") if row.strip()
    ]


def methods(html: str) -> str:
    return said(html.split('id="methode"')[1].split("</section>")[0])


EVERY = [rich_life(), lone_life(), *(unread_life(state) for state in LifeState if state != "read")]


@pytest.mark.parametrize("drawn", EVERY)
def test_the_section_keeps_the_page_rules_and_speaks_french(drawn: BossLifeView) -> None:
    html = page(drawn)

    assert_self_contained(html)
    assert ENGLISH.findall(visible_text(html)) == []
    targets = set(re.findall(r'data-tip="([^"]+)"', html))
    assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))


def test_the_section_sits_between_the_wipes_and_the_contacts() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page(rich_life()))

    assert ids == ["ouverture", "wipes", "vie", "contacts", "defensifs", "methode"]


def test_two_sections_that_follow_each_other_have_not_the_same_ground() -> None:
    grounds = re.findall(r'<section class="(band[^"]*)" id="', page(rich_life()))

    assert all(one != next_one for one, next_one in zip(grounds, grounds[1:], strict=False))


def test_every_part_carries_its_badge() -> None:
    titles = re.findall(r"<h3>(.*?)</h3>", section(page(rich_life())), re.S)

    assert [said(title) for title in titles] == [
        "La vie au fil du pull dérivé", "Aux moments clés dérivé", "Les adds qui comptent dérivé"
    ]


def test_the_opening_line_says_what_was_left_out_and_why() -> None:
    rich, lone = (said(section(page(drawn))) for drawn in (rich_life(), lone_life()))

    assert (
        "Un pull est laissé de côté : la vie retrouvée n'y finit pas là où le journal le dit. "
        "2 pulls sont laissés de côté : trop peu de pulls à la même taille de raid"
    ) in rich
    assert "2 pulls sont laissés de côté : la vie retrouvée" in lone
    assert "Un pull est laissé de côté : trop peu" in lone
    assert "Les kills sont les 3 kills d'autres guildes" in rich
    assert "Aucun kill d'une autre guilde proche de notre niveau n'est chargé" in lone


@pytest.mark.parametrize(
    ("state", "words"),
    [
        (LifeState.TOO_FEW, "Trop peu de pulls pour lire la vie du boss : il en faut au moins 3"),
        (LifeState.NOT_ONE_LIFE, "La vie de ce boss ne se lit pas comme une seule barre"),
    ],
)
def test_a_life_that_is_not_read_says_why_and_draws_nothing(
    state: LifeState, words: str
) -> None:
    html = page(unread_life(state))

    assert words in said(section(html))
    assert "<svg" not in section(html) and "<table" not in section(html)
    assert "Vie du boss." not in methods(html)


def test_the_curve_draws_the_kills_the_pulls_and_both_medians() -> None:
    drawn = card(page(rich_life()), "vie-courbe")

    assert drawn.count("<polygon") == 1
    assert drawn.count('class="cv thin nt-latest"') == 3
    for line in ("cv nt-kills", "cv dash nt-previous", "cv nt-latest"):
        assert drawn.count(f'class="{line}"') == 1
    assert "la soirée d'avant est en tirets" in said(drawn)
    assert "du kill le plus bas au plus haut" in said(drawn)


def test_without_kills_nor_a_night_before_the_curve_is_ours_alone() -> None:
    drawn = card(page(lone_life()), "vie-courbe")

    assert "<polygon" not in drawn and "nt-kills" not in drawn and "nt-previous" not in drawn
    assert "tirets" not in said(drawn) and "Kills proches" not in said(drawn)


def test_a_pull_s_mark_opens_its_log_and_says_how_it_ended() -> None:
    html = page(rich_life())
    marks = re.findall(r'<a class="pe ([^"]*)" href="([^"]+)"[^>]*aria-label="([^"]+)"', html)

    assert [(kind, label) for kind, _, label in marks] == [
        ("nt-latest", "Pull 1, perdu à 2:30"), ("nt-latest", "Pull 2, perdu à 1:00"),
        ("nt-latest kill", "Pull 3, tué à 4:00"),
    ]
    assert marks[0][1].endswith("abc123#fight=1")
    assert "Vie du boss à ce moment : 62,0 %" in said(tip_text(html, "tip-life-pull-1"))


def test_a_moment_s_tooltip_gives_each_side_with_what_it_stands_on() -> None:
    html = page(rich_life())

    assert said(tip_text(html, "tip-life-2")) == (
        "0:10 03/01 : 96,4 %, sur 3 pulls 02/01 : 96,7 %, sur 4 pulls "
        "Kills proches : 95,8 %, de 95,6 à 96,0, sur 3 kills"
    )
    assert "Moins de 3 pulls encore en cours" in tip_text(page(lone_life()), "tip-life-40")


def test_the_stretch_where_nothing_moves_is_said_under_the_curve() -> None:
    assert "De 2:10 à 4:35 environ, la vie du boss ne bouge pas chez les kills" in said(
        card(page(rich_life()), "vie-courbe")
    )
    assert "ne bouge pas" not in said(card(page(lone_life()), "vie-courbe"))


def test_the_key_moments_set_us_beside_the_night_before_and_the_kills() -> None:
    assert rows_of(card(page(rich_life()), "vie-moments")) == [
        ["Ouverture de P2", "1:40", "1:40", "63,0 % (2 pulls)", "68,0 % (3 pulls)",
         "58,0 % (de 56,0 à 60,0)", "0 sur 2"],
        ["Ouverture de l'intermission", "3:20", "3:20", "60,0 % (1 pull)", "—",
         "45,0 % (de 40,0 à 50,0)", "0 sur 1"],
    ]
    assert "y être ne garantit rien" in said(card(page(rich_life()), "vie-moments"))


def test_without_kills_the_key_moments_have_our_columns_alone() -> None:
    drawn = card(page(lone_life()), "vie-moments")

    assert rows_of(drawn)[0] == ["Ouverture de P2", "1:40", "63,0 % (2 pulls)"]
    assert "Dans la tranche" not in said(drawn) and "kill" not in said(drawn)


def test_a_boss_with_no_second_phase_says_so_in_place_of_the_table() -> None:
    bare = rich_life().model_copy(update={"moments": ()})

    assert "n'a ouvert une deuxième phase" in said(card(page(bare), "vie-moments"))
    assert "ni aucun kill proche" in said(card(page(bare), "vie-moments"))


def test_an_add_is_named_once_above_its_waves() -> None:
    drawn = card(page(rich_life()), "vie-adds")

    assert rows_of(drawn) == [
        ["Doomscale Warden"],
        ["1", "2", "57", "45", "50 % (1 sur 2)", "100 % (3 sur 3) en 65 s", "0"],
        ["2", "1", "—", "45", "—", "100 % (3 sur 3) en 65 s", "1 (vie restante 75 %)"],
        ["Moult Hound"],
        ["1", "1", "40", "45", "100 % (1 sur 1)", "100 % (3 sur 3) en 65 s", "0"],
    ]
    assert drawn.count("Doomscale Warden") == 1


def test_an_add_with_a_sentence_opens_it() -> None:
    assert "Un gardien à tuer vite." in tip_text(page(rich_life()), "tip-mob-263001")


def test_the_least_sure_figure_says_so_where_it_is_read() -> None:
    assert "le moins sûr du tableau" in tip_text(page(rich_life()), "tip-h-standing")


def test_without_kills_or_without_adds_the_table_says_what_it_lacks() -> None:
    none_came = rich_life().model_copy(update={"adds": (), "mobs": {}})

    assert "Il faut des kills d'autres guildes" in said(card(page(lone_life()), "vie-adds"))
    assert "Aucun add que les kills tuent" in said(card(page(none_came), "vie-adds"))
    assert "Adds qui comptent." not in methods(page(none_came))


def test_the_method_states_the_lines_the_code_applies() -> None:
    rich, lone = methods(page(rich_life())), methods(page(lone_life()))

    for words in (
        "finit à plus de 1 point de celle du journal", "toutes les 5 secondes",
        "au moins 3 pulls encore en cours", "moins de 0,5 point en au moins 30 secondes",
        "au moins 50 % des kills proches", "90 % de ceux que les kills ont tués",
    ):
        assert words in rich
    assert "ce ne sont pas n'importe lesquels" in lone and "kills perd" not in lone


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def test_the_page_written_reads_the_life_its_measure_does(
    tmp_path: Path, con: Connection
) -> None:
    """Two nights and three kills, from the database to the page: the boss at the opening of
    P2, and a warden killed in every kill that we left standing."""
    steady_night(con, "n1", 30, 32, 34, report_start_ms=86_400_000)
    steady_night(con, "n2", 38, 40, 44, report_start_ms=2 * 86_400_000)
    pulls = [("n1", n) for n in (1, 2, 3)] + [("n2", n) for n in (1, 2, 3)]
    for index, code in enumerate(("k1", "k2", "k3")):
        boss_pull(con, 1, [(90, 41 + index), (150, 59 - index)], code=code, side="others",
                  kill=True)
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
        put(con, "actors", actor(1, GUARD, "Doomscale Warden", report_code=code))
        put(con, "add_lives", life(1, GUARD, 0, 110_000, 140_000, report_code=code))
        put(con, "damage_done",
            dealt(1, 50, 130_000, RAIDER, GUARD, 20 * PERCENT, report_code=code))
        pulls.append((code, 1))
    for code, n in pulls:
        put(con, "players", player(n, RAIDER, "Emberkin", report_code=code))
    put(con, "actors", actor(2, GUARD, "Doomscale Warden", report_code="n2"))
    put(con, "add_lives", life(2, GUARD, 0, 110_000, None, report_code="n2"))
    put(con, "damage_done",
        dealt(2, 50, 130_000, RAIDER, GUARD, 5 * PERCENT, report_code="n2"))
    con.close()

    written = write_night_page(tmp_path / "lab.duckdb", "n2", ENCOUNTER, tmp_path / "out")
    html = written.path.read_text(encoding="utf-8")

    [second] = rows_of(card(html, "vie-moments"))
    assert second == [
        "Ouverture de P2", "1:40", "1:40", "60,0 % (3 pulls)", "68,0 % (3 pulls)",
        "58,0 % (de 57,0 à 59,0)", "1 sur 3",
    ]
    # The same three figures, on the line of the measure in « Ce qui bouge ».
    [measured] = [
        " ".join(row) for row in rows_of(html.split('id="ouverture"')[1])
        if "à l'ouverture de P2" in row[0]
    ]
    assert all(figure in measured for figure in ("60,0 %", "68,0 %", "58,0 %"))
    assert rows_of(card(html, "vie-adds")) == [
        ["Doomscale Warden"],
        ["1", "1", "—", "30", "0 % (0 sur 1)", "100 % (3 sur 3) en 30 s",
         "1 (vie restante 75 %)"],
    ]


def test_a_night_loaded_with_one_pull_says_it_lacks_some(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(30,), api=LabApi())
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", LOADED)
    finally:
        con.close()

    written = write_night_page(tmp_path / "lab.duckdb", LOADED, None, tmp_path / "out")

    assert "Trop peu de pulls pour lire la vie du boss" in said(
        section(written.path.read_text(encoding="utf-8"))
    )
````

Modify `tests/lab/test_contacts_page.py`:

````diff
--- a/tests/lab/test_contacts_page.py
+++ b/tests/lab/test_contacts_page.py
@@ -55,7 +55,7 @@ def page(found: NightContacts, opening: Opening = FIRST) -> str:
 
 
 def section(html: str) -> str:
-    found = re.search(r'<section class="band" id="contacts">(.*?)</section>', html, re.S)
+    found = re.search(r'<section class="band alt" id="contacts">(.*?)</section>', html, re.S)
     assert found is not None
     return found.group(1)
 
@@ -84,10 +84,10 @@ def test_the_section_keeps_the_page_rules_and_speaks_french() -> None:
         assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))
 
 
-def test_the_section_sits_between_the_wipes_and_the_defensives() -> None:
+def test_the_section_sits_between_the_boss_s_life_and_the_defensives() -> None:
     ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page(rich_contacts()))
 
-    assert ids == ["ouverture", "wipes", "contacts", "defensifs", "methode"]
+    assert ids == ["ouverture", "wipes", "vie", "contacts", "defensifs", "methode"]
 
 
 def test_every_figure_of_the_section_carries_a_badge() -> None:
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_boss_life_page.py \
  tests/lab/test_contacts_page.py \
  tests/lab/mechanics/eggs/test_night_section.py
```

Expected, as observed file by file:

- `tests/lab/test_boss_life_page.py`: 25 failed, first with `TypeError: render_night_page() takes 3 positional arguments but 4 were given`
- `tests/lab/test_contacts_page.py`: 39 failed, first with `TypeError: render_night_page() takes 3 positional arguments but 4 were given`
- `tests/lab/mechanics/eggs/test_night_section.py`: 26 failed, 3 passed, first with `TypeError: render_night_page() takes 3 positional arguments but 4 were given`

- [ ] **Step 3: Write the code**

Modify `CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -377,6 +377,10 @@ each measured ability into how often it hits us and how often a hit kills, and s
 beside how many players it finds already hurt, and what they had taken in the ten seconds before, on any
 boss.
 
+The log states the boss's life only where a pull ends. `boss_life.py` rebuilds it from our hits, and
+that statement is its check: a pull that ends more than a point away is left out, and a boss most of whose
+pulls do, such as one that states its life afresh in each phase, has no curve and the page says why.
+
 A **death card** (`cards.py`) shows the ten seconds before one counted death: the life the log states,
 what each ability took, what the player still had, and what the others could have given. It describes
 and never judges: `ready` does not say that it would have saved them, nor that they were within reach.
@@ -402,7 +406,7 @@ and never judges: `ready` does not say that it would have saved them, nor that t
 | `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it |
 | `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover; offline, spends nothing |
 | `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file; it takes minutes; offline, spends nothing |
-| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, and what each player still had at each of their deaths, one row per player; behind a second tab, one card per counted death, reached from every mark, bar, player and block of "Trop touchés, ou pas assez solides ?" that counts it, and chosen by type of death, player, ability and phase; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, and what each player still had at each of their deaths, one row per player; beside the same kills, the boss's life over each pull, rebuilt from our hits, what was left of it when each phase opened, and wave by wave how fast the adds that the kills kill died; behind a second tab, one card per counted death, reached from every mark, bar, player and block of "Trop touchés, ou pas assez solides ?" that counts it, and chosen by type of death, player, ability and phase; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, without auras, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, and no guild, server or player is named |
 | `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes and the pages already written stay; without `--yes` it only counts what would go; for good, since a kill fetched again spends quota, and a night's note that quotes the kills is then refused; offline, spends nothing |
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -10,6 +10,8 @@ import duckdb
 from wowperf.adapters.config.toml import load_defensives, load_externals
 from wowperf.domain.season import Defensives, Externals
 from wowperf.lab.base_measures import PhaseFacts, phase_names
+from wowperf.lab.boss_life_model import LifeRows, build_boss_life
+from wowperf.lab.boss_life_rows import read_add_copies, read_boss_lives
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.card_rows import read_card_rows
 from wowperf.lab.cards import build_deaths
@@ -18,6 +20,8 @@ from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.database import Connection, records
 from wowperf.lab.defensive_tips import NO_DEFENSIVES
 from wowperf.lab.glossary import NO_GLOSSARY, Glossary, load_defensive_sentences
+from wowperf.lab.level import kills_near
+from wowperf.lab.measures import NightMeasures
 from wowperf.lab.night_measures import as_json, nights_up_to, read_night_measures
 from wowperf.lab.night_model import (
     DeathFacts,
@@ -212,6 +216,22 @@ def read_night(
     )
 
 
+def read_life(con: Connection, measures: NightMeasures) -> LifeRows:
+    """The boss's life on the last night of `measures`, on the one before it and on the kills
+    near it, and the adds of that night and of those kills."""
+    encounter_id, difficulty = measures.encounter_id, measures.difficulty
+    nights = measures.nights[-2:]
+    codes = [night.report_code for night in nights]
+    lives = read_boss_lives(
+        con, encounter_id, difficulty, codes, kills_near(con, codes[-1], encounter_id, difficulty)
+    )
+    pulls = [*lives.nights[codes[-1]].pulls, *lives.kills]
+    return LifeRows(
+        nights=nights, lives=lives,
+        adds=tuple(read_add_copies(con, encounter_id, difficulty, pulls)),
+    )
+
+
 def _followed_note(
     con: Connection, notes: Path, report_code: str, encounter_id: int, difficulty: int
 ) -> Note | None:
@@ -277,6 +297,7 @@ def write_night_page(
             con, report_code, chosen.encounter_id, chosen.boss_name, rows.difficulty, asked, rules
         )
         contacts = build_contacts(read_contacts(con, measures))
+        lives = read_life(con, measures)
         earlier = [
             read_key_figures(con, night.report_code, chosen.encounter_id, rows.difficulty)
             for night in measures.nights[:-1]
@@ -296,8 +317,9 @@ def write_night_page(
     opening = build_opening(measures, earlier, note, previous, rows.glossary)
     path = out / f"{name}.html"
     page = build_night_page(rows, contacts)
+    life = build_boss_life(lives, page, rows.phases, rows.glossary)
     path.write_text(
-        render_night_page(page, opening, build_deaths(rows, page)), encoding="utf-8"
+        render_night_page(page, opening, build_deaths(rows, page), life), encoding="utf-8"
     )
     return NightPageFile(
         path=path, measures=figures, note=source,
````

Create `src/wowperf/lab/pages/boss_life.css`:

````css
#vie .lc,#vie .ly{height:300px}
.bd{fill:var(--c);opacity:.18}
.cv.thin{stroke-width:1;opacity:.45}
.cv.dash{stroke-dasharray:5 4}
.pe{position:absolute;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;background:var(--c);box-shadow:0 0 0 2px var(--bg)}
.pe.kill{border-radius:2px}
.pe::after{content:"";position:absolute;inset:-4px}
.pe:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.bz{display:inline-block;width:16px;height:10px;border-radius:3px;margin-right:6px;background:var(--kr);opacity:.3}
@media(max-width:600px){ #vie .lc,#vie .ly{height:220px}}
````

Create `src/wowperf/lab/pages/boss_life.html.j2`:

````jinja
{#- The boss's life on a night page, its part of the method and its tooltips, in French. -#}
{% import "kit.html.j2" as kit %}
{% macro kills() %}<span class="nl nt-kills"><i class="sw"></i>Kills proches</span>{% endmacro %}
{% macro at(moment) %}{% if moment %}{{ moment.percent }} % <small>({{ moment.pulls }} pull{{ "s" if moment.pulls > 1 }})</small>{% else %}—{% endif %}{% endmacro %}
{% macro curve(life) %}
{% set drawn = life.curve %}
<div class="card chart" id="vie-courbe">
<h3>La vie au fil du pull {{ kit.badge("derived") }}</h3>
<p class="legend">{{ kit.night_label(life.night) }}{% if drawn.before %}{{ kit.night_label(life.before) }}{% endif %}{% if life.kills %}{{ kills() }}<span><i class="bz"></i>du kill le plus bas au plus haut</span>{% endif %}</p>
<p class="note">Un trait fin par pull de la soirée, jusqu'à sa perte. Les traits épais sont des médianes, sur les pulls encore en cours à ce moment{% if drawn.before %} ; la soirée d'avant est en tirets{% endif %}.</p>
<div class="wl"><span></span><div class="rls" style="height:18px">{% for rule in drawn.rules %}<span class="rl" style="left:{{ rule.left }}%;top:0">{{ rule.name }}</span>{% endfor %}</div><span class="r"></span></div>
<div class="wl"><div class="ly">{% for level in drawn.levels %}<span style="top:{{ level.top }}%">{{ level.percent }} %</span>{% endfor %}</div><div class="lc"><svg class="lcs" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{% if life.kills %}<polygon class="bd nt-kills" points="{{ drawn.band }}"/>{% endif %}{% for pull in drawn.pulls %}<polyline class="cv thin nt-latest" points="{{ pull.points }}"/>{% endfor %}{% if life.kills %}<polyline class="cv nt-kills" points="{{ drawn.kills }}"/>{% endif %}{% if drawn.before %}<polyline class="cv dash nt-previous" points="{{ drawn.before }}"/>{% endif %}{% if drawn.ours %}<polyline class="cv nt-latest" points="{{ drawn.ours }}"/>{% endif %}</svg>{% for rule in drawn.rules %}<span class="rule" style="left:{{ rule.left }}%"></span>{% endfor %}{% for strip in drawn.strips %}<span class="xh" style="left:{{ strip.left }}%;width:{{ strip.width }}%" data-tip="{{ strip.tip_id }}"></span>{% endfor %}{% for pull in drawn.pulls %}<a class="pe nt-latest{% if pull.kill %} kill{% endif %}" href="{{ pull.link }}" style="left:{{ pull.left }}%;top:{{ pull.top }}%" data-tip="{{ pull.tip_id }}" aria-label="Pull {{ pull.attempt }}, {{ "tué" if pull.kill else "perdu" }} à {{ pull.clock }}"></a>{% endfor %}</div><span class="r"></span></div>
<div class="wl tx"><span></span><div class="ticks">{% for tick in drawn.ticks %}<span style="left:{{ tick.left }}%">{{ tick.clock }}</span>{% endfor %}</div><span class="r"></span></div>
{% for each in life.still %}
<p class="note">De {{ each.start }} à {{ each.end }} environ, la vie du boss ne bouge pas chez les kills : un pull perdu là affiche la même vie, où qu'il en soit.</p>
{% endfor %}
</div>
{% endmacro %}
{% macro moments(life) %}
<div class="card scroll" id="vie-moments">
<h3>Aux moments clés {{ kit.badge("derived") }}</h3>
{% if not life.moments %}
<p class="note">Aucun pull de la soirée{{ " ni aucun kill proche" if life.kills }} n'a ouvert une deuxième phase, ou ce boss n'en nomme pas.</p>
{% else %}
<p class="note">La vie qui restait au boss quand la phase s'ouvre, sur les pulls pas encore perdus.{% if life.kills %} « Dans la tranche » compte nos pulls qui n'étaient pas au-dessus du kill le plus haut : aucun kill proche n'est passé plus haut, mais y être ne garantit rien.{% endif %}</p>
<table class="stack">
<thead><tr><th rowspan="2">Moment</th><th{% if life.kills %} colspan="2"{% endif %}>S'ouvre à</th><th colspan="{{ 1 + (1 if life.before else 0) + (1 if life.kills else 0) }}">Vie du boss, médiane</th>{% if life.kills %}<th rowspan="2" class="num">{{ kit.ask("Dans la tranche", "tip-h-range") }}</th>{% endif %}</tr>
<tr><th class="num">{{ kit.night_label(life.night) }}</th>{% if life.kills %}<th class="num">{{ kills() }}</th>{% endif %}<th class="num">{{ kit.night_label(life.night) }}</th>{% if life.before %}<th class="num">{{ kit.night_label(life.before) }}</th>{% endif %}{% if life.kills %}<th class="num">{{ kills() }}</th>{% endif %}</tr></thead>
<tbody>
{% for row in life.moments %}
<tr><td data-l="Moment">Ouverture de {% if not row.phase.startswith("P") %}l'{% endif %}{{ row.phase }}</td><td class="num" data-l="S'ouvre à, nous">{{ row.ours_opening or "—" }}</td>{% if life.kills %}<td class="num" data-l="S'ouvre à, kills">{{ row.kills_opening or "—" }}</td>{% endif %}<td class="num" data-l="Vie, nous">{{ at(row.ours) }}</td>{% if life.before %}<td class="num" data-l="Vie, soirée d'avant">{{ at(row.before) }}</td>{% endif %}{% if life.kills %}<td class="num" data-l="Vie, kills">{% if row.kills %}{{ row.kills.median }} % <small>(de {{ row.kills.low }} à {{ row.kills.high }})</small>{% else %}—{% endif %}</td><td class="num" data-l="Dans la tranche">{% if row.within is none %}—{% else %}{{ row.within }} sur {{ row.ours.pulls }}{% endif %}</td>{% endif %}</tr>
{% endfor %}
</tbody>
</table>
{% endif %}
</div>
{% endmacro %}
{% macro in_time(cell) %}{% if cell.judged %}{{ cell.percent }} % <small>({{ cell.killed }} sur {{ cell.judged }})</small>{% else %}—{% endif %}{% endmacro %}
{% macro adds(life) %}
<div class="card scroll" id="vie-adds">
<h3>Les adds qui comptent {{ kit.badge("derived") }}</h3>
{% if not life.kills %}
<p class="note">Il faut des kills d'autres guildes proches de notre niveau pour savoir quels adds comptent, et en combien de temps ils meurent.</p>
{% elif not life.adds %}
<p class="note">Aucun add que les kills tuent n'est arrivé avant la perte d'un de nos pulls.</p>
{% else %}
<p class="note">Ceux qu'au moins la moitié des kills proches tuent. « Tués à temps » ne compte que ceux dont le pull a duré assez longtemps après leur arrivée : un add arrivé juste avant la perte n'est pas compté contre nous.</p>
<table class="stack">
<thead><tr><th rowspan="2">Vague</th><th rowspan="2" class="num">Arrivés</th><th colspan="2">Temps pour les tuer, en secondes</th><th colspan="2">{{ kit.ask("Tués à temps", "tip-h-in-time") }}</th><th rowspan="2" class="num">{{ kit.ask("Encore debout à la perte", "tip-h-standing") }}</th></tr>
<tr>{% for _ in range(2) %}<th class="num">{{ kit.night_label(life.night) }}</th><th class="num">{{ kills() }}</th>{% endfor %}</tr></thead>
<tbody>
{% for kind in life.adds %}
<tr class="rg"><th colspan="7">{{ kit.mob(kind, life.mobs) }}</th></tr>
{% for wave in kind.waves %}
<tr><td data-l="Vague">{{ wave.wave }}</td><td class="num" data-l="Arrivés">{{ wave.arrived }}</td><td class="num" data-l="Temps pour les tuer, nous">{{ wave.ours.took or "—" }}</td><td class="num" data-l="Temps pour les tuer, kills">{{ wave.kills.took or "—" }}</td><td class="num" data-l="Tués à temps, nous">{{ in_time(wave.ours) }}</td><td class="num" data-l="Tués à temps, kills">{{ in_time(wave.kills) }}{% if wave.limit %} <small>en {{ wave.limit }} s</small>{% endif %}</td><td class="num" data-l="Encore debout à la perte">{{ kit.value(wave.standing) }}{% if wave.left is not none %} <small>(vie restante {{ wave.left }} %)</small>{% endif %}</td></tr>
{% endfor %}
{% endfor %}
</tbody>
</table>
{% endif %}
</div>
{% endmacro %}
{% macro left_out(pulls) %}{% if pulls == 1 %}Un pull est laissé de côté{% else %}{{ pulls }} pulls sont laissés de côté{% endif %}{% endmacro %}
{% macro section(life) %}
<section class="band" id="vie">
<div class="wrap">
<h2>La vie du boss</h2>
{% if life.state == "too_few" %}
<p class="note">Trop peu de pulls pour lire la vie du boss : il en faut au moins {{ life_rules.least_pulls }} à cette difficulté et à cette taille de raid, perdus assez loin dans le combat.</p>
{% elif life.state == "not_one_life" %}
<p class="note">La vie de ce boss ne se lit pas comme une seule barre : la somme de nos coups ne retrouve pas la vie que Warcraft Logs affiche à la fin des pulls. La section reste donc vide.</p>
{% else %}
<p class="note">Warcraft Logs ne donne la vie du boss qu'à la fin d'un pull. Elle est ici retrouvée en additionnant les coups, et vérifiée sur chaque pull.{% if life.unproven %} {{ left_out(life.unproven) }} : la vie retrouvée n'y finit pas là où le journal le dit.{% endif %}{% if life.unsized %} {{ left_out(life.unsized) }} : trop peu de pulls à la même taille de raid pour connaître la vie du boss.{% endif %}{% if life.kills %} Les kills sont les {{ life.kills }} kills d'autres guildes les plus proches de notre niveau.{% else %} Aucun kill d'une autre guilde proche de notre niveau n'est chargé : la section ne montre que nos soirées.{% endif %}</p>
{{ curve(life) }}
{{ moments(life) }}
{{ adds(life) }}
{% endif %}
</div>
</section>
{% endmacro %}
{% macro method(life) %}
{% if life.state == "read" %}
<li><b>Vie du boss.</b> Tout ce que le journal marque comme boss est lu comme une seule vie. La vie entière est la médiane de ce que chaque pull en dit : un wipe à 40 % en a pris 60. Un pull dont la vie retrouvée finit à plus de {{ life_rules.off_points }} point de celle du journal est laissé de côté, et la section reste vide si c'est le cas de plus de la moitié. La courbe est lue toutes les {{ life_rules.step_seconds }} secondes ; une médiane demande au moins {{ life_rules.least_pulls }} pulls encore en cours. Les pulls perdus tôt en sortent, et ce ne sont pas n'importe lesquels : la fin de la courbe est celle des pulls qui tiennent.{% if life.kills %} La tranche des kills s'arrête avec le plus court d'entre eux. La vie ne bouge pas quand la médiane des kills perd moins de {{ life_rules.still_points }} point en au moins {{ life_rules.still_seconds }} secondes.{% endif %}</li>
{% if life.adds %}
<li><b>Adds qui comptent.</b> Un type est listé quand au moins {{ life_rules.kills_percent }} % des kills proches en tuent un, et qu'il est arrivé dans un de nos pulls avant sa perte. Le temps qui sert à juger une vague est celui dans lequel {{ life_rules.in_time_percent }} % de ceux que les kills ont tués sont morts. La vie d'un add est la médiane des dégâts pris par ceux qui sont morts : un add peut mourir en en ayant pris moins, et sa vie restante est alors un peu trop haute.</li>
{% endif %}
{% endif %}
{% endmacro %}
{% macro line(label, moment) %}{% if moment %}<br>{{ label }} : {{ moment.percent }} %, sur {{ moment.pulls }} pull{{ "s" if moment.pulls > 1 }}{% endif %}{% endmacro %}
{% macro tips(life) %}
{% if life.curve %}
{% for strip in life.curve.strips %}
{% call kit.tip(strip.tip_id) %}<b>{{ strip.clock }}</b>{{ line(life.night.label, strip.ours) }}{% if life.before %}{{ line(life.before.label, strip.before) }}{% endif %}{% if strip.kills %}<br>Kills proches : {{ strip.kills.median }} %, de {{ strip.kills.low }} à {{ strip.kills.high }}, sur {{ strip.kills.count }} kills{% endif %}{% if not strip.ours and not strip.kills %}<br>Moins de {{ life_rules.least_pulls }} pulls encore en cours{% endif %}{% endcall %}
{% endfor %}
{% for pull in life.curve.pulls %}
{% call kit.tip(pull.tip_id) %}<b>Pull {{ pull.attempt }}</b> · {{ "tué" if pull.kill else "perdu" }} à {{ pull.clock }}<br>Vie du boss à ce moment : {{ pull.percent }} %{% endcall %}
{% endfor %}
{% if life.moments and life.kills %}
{% call kit.tip("tip-h-range") %}Nos pulls où la vie du boss était au plus celle du kill le plus haut à ce moment.{% endcall %}
{% endif %}
{% if life.adds %}
{% call kit.tip("tip-h-in-time") %}Tués dans le temps où {{ life_rules.in_time_percent }} % de ceux que les kills tuent sont morts, sur ceux dont le pull a duré au moins ce temps après leur arrivée.{% endcall %}
{% call kit.tip("tip-h-standing") %}Arrivés avant la perte et pas morts à ce moment-là, avec la médiane de la vie qui leur restait. C'est le chiffre le moins sûr du tableau : un add peut mourir en ayant pris moins de dégâts que les autres.{% endcall %}
{{ kit.mob_tips(life.mobs, "cette soirée") }}
{% endif %}
{% endif %}
{% endmacro %}
````

Modify `src/wowperf/lab/pages/contacts.html.j2`:

````diff
--- a/src/wowperf/lab/pages/contacts.html.j2
+++ b/src/wowperf/lab/pages/contacts.html.j2
@@ -112,7 +112,7 @@
 {% endif %}
 {% endmacro %}
 {% macro section(contacts, spells, opening, deaths) %}
-<section class="band" id="contacts">
+<section class="band alt" id="contacts">
 <div class="wrap">
 <h2>Trop touchés, ou pas assez solides ?</h2>
 {% if contacts.rows %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -2,6 +2,7 @@
 {% import "opening.html.j2" as start %}
 {% import "contacts.html.j2" as contact %}
 {% import "deaths.html.j2" as death %}
+{% import "boss_life.html.j2" as boss_life %}
 <!DOCTYPE html>
 <html lang="fr">
 <head>
@@ -13,6 +14,7 @@
 {% include "opening.css" %}
 {% include "contacts.css" %}
 {% include "deaths.css" %}
+{% include "boss_life.css" %}
 {% for mechanic in mechanics %}
 {% include mechanic.name ~ "/style.css" %}
 {% endfor %}
@@ -82,8 +84,9 @@
 </div>
 </div>
 </section>
+{{ boss_life.section(life) }}
 {{ contact.section(page.contacts, page.spells, opening, deaths) }}
-<section class="band alt" id="defensifs">
+<section class="band" id="defensifs">
 <div class="wrap">
 <h2>Défensifs à chaque mort</h2>
 <p class="note">Chaque mort comptée est rangée une seule fois, dans la première colonne qui lui convient en partant de la gauche. « Lesquels » nomme chaque défensif une seule fois, avec le nombre de ces morts où il était prêt, ou pas touché du pull : son infobulle dit lesquelles. Un défensif que le joueur n'utilise dans aucun des pulls où il meurt est omis : un talent non pris ressemble à un bouton jamais pressé.</p>
@@ -160,6 +163,7 @@
 {% if deaths %}
 {{ death.method(page) }}
 {% endif %}
+{{ boss_life.method(life) }}
 {% if page.contacts.rows %}
 {{ contact.method(page.contacts, opening) }}
 {% endif %}
@@ -198,6 +202,7 @@
 {{ kit.class_tips(page.classes | map(attribute="death_class")) }}
 {{ kit.spell_tips(page.spells, "cette soirée") }}
 {{ contact.tips(page.contacts) }}
+{{ boss_life.tips(life) }}
 {% if deaths %}
 {{ death.tips(deaths, page) }}
 {% endif %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -6,6 +6,7 @@ from pathlib import Path
 from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, StrictUndefined
 
 from wowperf.lab import mechanics
+from wowperf.lab.boss_life_model import LIFE_RULES, BossLifeView
 from wowperf.lab.boss_model import BossPage
 from wowperf.lab.cards import CARD_RULES, DeathsView
 from wowperf.lab.contacts_model import CONTACT_RULES
@@ -44,15 +45,19 @@ def environment() -> Environment:
     made.globals["contact_rules"] = CONTACT_RULES
     made.globals["reduction_rules"] = REDUCTION_RULES
     made.globals["card_rules"] = CARD_RULES
+    made.globals["life_rules"] = LIFE_RULES
     made.tests["zero"] = is_zero
     return made
 
 
-def render_night_page(page: NightPage, opening: Opening, deaths: DeathsView | None) -> str:
+def render_night_page(
+    page: NightPage, opening: Opening, deaths: DeathsView | None, life: BossLifeView
+) -> str:
     """One self-contained page: one inline script that only shows, hides and places what is on
-    it. `deaths` is its second view, None on a night with no death to show."""
+    it. `deaths` is its second view, None on a night with no death to show, and `life` its
+    section on the boss's life."""
     return environment().get_template("night.html.j2").render(
-        page=page, opening=opening, deaths=deaths
+        page=page, opening=opening, deaths=deaths, life=life
     )
 
 
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,027 passed, none failed.
The end-to-end test is not run: it waits for the owner's yes.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  CLAUDE.md \
  src/wowperf/lab/night.py \
  src/wowperf/lab/pages/boss_life.css \
  src/wowperf/lab/pages/boss_life.html.j2 \
  src/wowperf/lab/pages/contacts.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/render.py \
  tests/e2e/test_lab_e2e.py \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/openings.py \
  tests/lab/test_boss_life_page.py \
  tests/lab/test_contacts_page.py
```

Commit message:

```
Draw the boss's life on the night page

The raid leader asks whether the first phase leaves the boss where the
kills had it, and the page only gave the health at the end of a wipe.
The kills draw the range to reach, and the page says beside it that being
in the range guarantees nothing: most of the pulls that were are wipes.
```

### Task 6: The real nights and the outcome

The code is done. This task runs it on a copy of the owner's database and records what came out. The
controller runs it itself. `lab-data/` and `out/` are ignored by git, so they are in the main checkout
alone: give their full paths.

**Files:**
- Modify: `docs/plans/2026-12-24-lab-boss-life-design.md` (its status and its outcome)
- Scratchpad only: `life_states.py`

**Interfaces:**
- Consumes: `write_night_page`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Run the whole offline suite**

`bash <scratchpad>/check.sh all`. Expected: ruff and mypy clean, and no failure.

- [ ] **Step 2: Write the pages from a copy of the owner's database, and count their states**

A judgement is not done until a live run has exercised it. Opening the lab's database writes its views, so
this step reads a copy: `lab-data/lab.duckdb` and `lab-data/notes/` copied to a folder of the scratchpad.
Save as `life_states.py`:

````python
"""Throwaway: write our nights with the boss's life, check the section, and count each state.

python life_states.py <copy>/lab.duckdb <out> <code>:<encounter>...   from the worktree
It prints counts and medians alone: the pages hold real names.
"""
import json
import re
import sys
import time
from collections import Counter
from html import unescape
from pathlib import Path

sys.path.insert(0, ".")
from tests.lab.page_rules import assert_self_contained  # noqa: E402
from wowperf.lab.night import write_night_page  # noqa: E402


def said(html):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def rows(card):
    body = card.split("<tbody>")[1].split("</tbody>")[0] if "<tbody>" in card else ""
    return [
        [said(cell) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        for row in body.split("</tr>") if row.strip()
    ]


database, out, nights = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
seen = Counter()
for night in nights:
    code, encounter = night.split(":")
    start = time.perf_counter()
    path = write_night_page(database, code, int(encounter), out).path
    took = time.perf_counter() - start
    html = path.read_text(encoding="utf-8")
    assert_self_contained(html)
    section = re.search(r'<section class="band" id="vie">(.*?)</section>', html, re.S)[1]
    asked = set(re.findall(r'data-tip="([^"]+)"', html))
    drawn = set(re.findall(r'class="tipc" id="([^"]+)"', html))
    print(f"\n{code[:4]} {encounter}: {took:.1f} s, tips missing {len(asked - drawn)}, "
          f"unused {len(drawn - asked)}")
    measures = json.loads(path.with_suffix(".measures.json").read_text(encoding="utf-8"))
    lives = {m["key"]: m for m in measures["measures"] if m["key"].startswith("life.")}
    if "<svg" not in section:
        words = said(section)
        seen["nights withheld"] += 1
        print("  withheld:", words[len("La vie du boss "):90], "| measures", list(lives))
        continue
    seen["nights read"] += 1
    left_out = re.findall(r"(\w+) pulls? (?:est|sont) laissés? de côté", said(section))
    marks = re.findall(r'class="pe ', section)
    print(f"  pulls read {len(marks)}, left out {left_out or 'none'}, moments {section.count('class=\"xh\"')},",
          "still", re.findall(r"De (\S+) à (\S+) environ", said(section)))
    seen["pulls read"] += len(marks)
    cards = section.split('<div class="card')
    for row in rows(next(c for c in cards if 'id="vie-moments"' in c)):
        print("  ", " | ".join(row))
        inside = re.match(r"(\d+) sur (\d+)", row[-1])
        if inside:
            seen["in the range"] += int(inside[1])
            seen["above it"] += int(inside[2]) - int(inside[1])
        else:
            seen["moments of the kills alone"] += 1
    for key, measure in lives.items():
        print("  ", key, measure["nights"], measure["kills"], measure["verdict"], measure["chance"])
        seen["verdict " + str(measure.get("verdict"))] += 1
    kind = ""
    for row in rows(next(c for c in cards if 'id="vie-adds"' in c)):
        if len(row) == 1:
            kind = row[0]
            continue
        print("  ", kind, "|", " | ".join(row))
        judged = re.search(r"\((\d+) sur (\d+)\)", row[4])
        if judged:
            seen["adds killed in time"] += int(judged[1])
            seen["adds late"] += int(judged[2]) - int(judged[1])
            seen["adds come too late to judge"] += int(row[1]) - int(judged[2])
        else:
            seen["waves with none to judge"] += 1
        seen["adds standing"] += int(row[6].split()[0])
print("\n" + "\n".join(f"{count:6} {name}" for name, count in seen.items()))
````

Run from the worktree, in under a minute:

```
.venv/Scripts/python.exe <scratchpad>/life_states.py <copy>/lab.duckdb <scratchpad>/lifetry \
  QMmNFVjCrzKHLdkn:3492 znq6apbDhYkWRmJ9:3492 jMB8vZQWh7N6PyD1:3492 zNK6kt9XrGaMLpTc:3492 XYPqZwa1ArTkt76d:3429
```

Expected, as measured on 2026-12-24:

```
QMmN 3492: 5.4 s, tips missing 0, unused 0
  pulls read 30, left out none, moments 55, still [('2:45', '4:45')]
   Ouverture de P2 | 2:54 | 2:54 | 64,3 % (10 pulls) | 64,9 % (6 pulls) | 62,3 % (de 56,8 à 65,0) | 8 sur 10
   Ouverture de l'intermission | — | 5:19 | — | — | 37,5 % (de 28,5 à 41,6) | —
   Ouverture de P3 | — | 6:13 | — | — | 37,5 % (de 28,5 à 41,6) | —
   life.2 ['65,8 %', '64,9 %', '64,3 %'] 62,3 % unclear 23
   Blightscale Wretch | 1 | 30 | 64,3 | 74,4 | 100 % (25 sur 25) | 90 % (45 sur 50) en 82,7 s | 5 (vie restante 39 %)
   Blightscale Wretch | 2 | 25 | 52,9 | 78,6 | 100 % (12 sur 12) | 90 % (45 sur 50) en 83,5 s | 4 (vie restante 28 %)
   Blightscale Rawling | 1 | 212 | 18,5 | 17,8 | 92 % (184 sur 199) | 90 % (359 sur 398) en 22,6 s | 13 (vie restante 83 %)
   Blightscale Rawling | 2 | 117 | 18,4 | 16,9 | 85 % (79 sur 93) | 90 % (358 sur 397) en 21 s | 25 (vie restante 64 %)
   Blightscale Rawling | 3 | 45 | 18,4 | 17,7 | 69 % (27 sur 39) | 90 % (227 sur 252) en 21,5 s | 8 (vie restante 48 %)
   Blightscale Rawling | 4 | 63 | 22,2 | 20,1 | 65 % (13 sur 20) | 80 % (626 sur 786) en 26,4 s | 44 (vie restante 72 %)
   Blightscale Rawling | 5 | 2 | — | 23,8 | — | 89 % (209 sur 235) en 30 s | 2 (vie restante 100 %)
   Doomscale Warden | 1 | 19 | 45,1 | 41,8 | 50 % (6 sur 12) | 90 % (90 sur 100) en 45,2 s | 8 (vie restante 27 %)

znq6 3492: 10.4 s, tips missing 0, unused 0
  pulls read 30, left out none, moments 47, still [('2:45', '4:45')]
   Ouverture de P2 | 2:54 | 2:54 | 64,9 % (6 pulls) | 65,8 % (13 pulls) | 62,3 % (de 56,8 à 65,0) | 4 sur 6
   Ouverture de l'intermission | — | 5:19 | — | — | 37,5 % (de 28,5 à 41,6) | —
   Ouverture de P3 | — | 6:13 | — | — | 37,5 % (de 28,5 à 41,6) | —
   life.2 ['67,2 %', '65,8 %', '64,9 %'] 62,3 % unclear 28
   Blightscale Wretch | 1 | 30 | 62,5 | 74,4 | 100 % (25 sur 25) | 90 % (45 sur 50) en 82,7 s | 3 (vie restante 35 %)
   Blightscale Wretch | 2 | 27 | 55,9 | 78,6 | 100 % (7 sur 7) | 90 % (45 sur 50) en 83,5 s | 11 (vie restante 56 %)
   Blightscale Rawling | 1 | 225 | 17,7 | 17,8 | 94 % (198 sur 210) | 90 % (359 sur 398) en 22,6 s | 15 (vie restante 59 %)
   Blightscale Rawling | 2 | 82 | 16,4 | 16,9 | 92 % (47 sur 51) | 90 % (358 sur 397) en 21 s | 31 (vie restante 66 %)
   Blightscale Rawling | 3 | 26 | 19,3 | 17,7 | 65 % (11 sur 17) | 90 % (227 sur 252) en 21,5 s | 9 (vie restante 47 %)
   Doomscale Warden | 1 | 12 | 44,2 | 41,8 | 50 % (2 sur 4) | 90 % (90 sur 100) en 45,2 s | 7 (vie restante 40 %)

jMB8 3492: 11.4 s, tips missing 0, unused 0
  pulls read 27, left out none, moments 54, still [('2:45', '4:45')]
   Ouverture de P2 | 2:54 | 2:54 | 65,8 % (13 pulls) | 67,2 % (9 pulls) | 62,3 % (de 56,8 à 65,0) | 6 sur 13
   Ouverture de l'intermission | — | 5:19 | — | — | 37,4 % (de 28,5 à 40,9) | —
   Ouverture de P3 | — | 6:13 | — | — | 37,4 % (de 28,5 à 40,9) | —
   life.2 ['67,2 %', '65,8 %'] 62,3 % better 3
   Blightscale Wretch | 1 | 27 | 66,1 | 74,4 | 100 % (20 sur 20) | 90 % (45 sur 50) en 81,5 s | 6 (vie restante 19 %)
   Blightscale Wretch | 2 | 21 | 48,7 | 78,6 | 100 % (14 sur 14) | 90 % (45 sur 50) en 83,3 s | 3 (vie restante 15 %)
   Blightscale Rawling | 1 | 197 | 18,6 | 17,8 | 91 % (165 sur 181) | 90 % (360 sur 400) en 22,3 s | 18 (vie restante 56 %)
   Blightscale Rawling | 2 | 130 | 16,6 | 16,8 | 100 % (109 sur 109) | 90 % (357 sur 396) en 20,9 s | 21 (vie restante 86 %)
   Blightscale Rawling | 3 | 61 | 17,6 | 17,6 | 89 % (54 sur 61) | 90 % (227 sur 252) en 21 s | 0
   Blightscale Rawling | 4 | 77 | 25,9 | 20,1 | 4 % (1 sur 28) | 80 % (628 sur 786) en 26,3 s | 76 (vie restante 78 %)
   Blightscale Rawling | 5 | 1 | — | 23,8 | — | 89 % (209 sur 235) en 30 s | 1 (vie restante 100 %)
   Doomscale Warden | 1 | 24 | 42,2 | 41,9 | 77 % (17 sur 22) | 90 % (90 sur 100) en 45 s | 4 (vie restante 15 %)

zNK6 3492: 11.1 s, tips missing 0, unused 0
  pulls read 25, left out none, moments 47, still [('2:45', '4:45')]
   Ouverture de P2 | 2:54 | 2:54 | 67,2 % (9 pulls) | 62,3 % (de 56,8 à 65,0) | 0 sur 9
   Ouverture de l'intermission | — | 5:19 | — | 37,4 % (de 28,5 à 40,9) | —
   Ouverture de P3 | — | 6:13 | — | 37,4 % (de 28,5 à 40,9) | —
   life.2 ['67,2 %'] 62,3 % None None
   Blightscale Wretch | 1 | 25 | 63,8 | 74,4 | 100 % (24 sur 24) | 90 % (45 sur 50) en 81,5 s | 1 (vie restante 34 %)
   Blightscale Wretch | 2 | 24 | 49,1 | 78,6 | 100 % (9 sur 9) | 90 % (45 sur 50) en 83,3 s | 5 (vie restante 22 %)
   Blightscale Rawling | 1 | 189 | 19,5 | 17,8 | 81 % (153 sur 189) | 90 % (360 sur 400) en 22,3 s | 0
   Blightscale Rawling | 2 | 100 | 17,1 | 16,8 | 100 % (66 sur 66) | 90 % (357 sur 396) en 20,9 s | 34 (vie restante 72 %)
   Blightscale Rawling | 3 | 35 | 17,9 | 17,6 | 91 % (21 sur 23) | 90 % (227 sur 252) en 21 s | 8 (vie restante 42 %)
   Doomscale Warden | 1 | 16 | 43,7 | 41,9 | 50 % (4 sur 8) | 90 % (90 sur 100) en 45 s | 10 (vie restante 45 %)

XYPq 3429: 2.1 s, tips missing 0, unused 0
  withheld: La vie de ce boss ne se lit pas comme une seule barre : la somme de nos cou | measures []

     4 nights read
   112 pulls read
    18 in the range
    20 above it
     8 moments of the kills alone
     2 verdict unclear
  1293 adds killed in time
   175 adds late
   371 adds come too late to judge
   372 adds standing
     2 waves with none to judge
     1 verdict better
     1 verdict None
     1 nights withheld
```

A tooltip missing or unused stops the task, and so does a `life.N` of the measures file that differs from its
row of the table. The verdict `worse` occurs on no night of ours: a test covers it.

- [ ] **Step 3: Look at the pages**

Serve `out/` with the desktop app's own preview, never from Bash. On the page of 23 December and the
Coiled Altar's, at 1,280 and 390 pixels, in both themes: the band, the lines and the marks can be told apart;
hovering the curve gives each side's figure at that moment; a mark opens the pull's log; the wave tables read
as cards on a phone. Expected: no sideways scroll, nothing cut, no console error. The pages show real names:
never paste their content into a message.

- [ ] **Step 4: Record the outcome and commit**

Set the design's status line to built, and add at its end a section `## 12. Outcome, <the day's date>`
holding, from this task's own outputs and no other source: Step 2's counts; the state no real night reaches,
and why; what Step 3 saw; every departure from this plan, with why; and what still waits for the owner: their
opinion of the trial pages, the live end-to-end run, their real pages, the push.

Commit message:

```
Record what the boss's life says of the real nights

A judgement counts once a live run has reached its states: this is how
often each one occurs on our five nights, and which only the tests reach.
```
