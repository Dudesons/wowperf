# The raid lab's damage timeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the lab's night page gets a third view, « La frise »: what the raid takes second by second and by source, over the night and pull by pull, with the deaths and the cooldowns on it, chosen by player and by source, and zoomed.

**Architecture:** `timeline.py` holds the rules, pure: the damage by scope and source, the blows, the turns of a spell, the effect of a press. `timeline_rows.py` reads one night of ours and the kills near it, and takes the presses from the lab's own readers. `timeline_draw.py` turns figures into paths and places, and `timeline_model.py` fills the frozen shapes of `timeline_view.py`, every text and position written out. The template draws all of it at once, and its script only chooses what is shown and sets two numbers for the zoom. Nothing is stored and nothing is fetched.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB (lab only), Jinja2, inline SVG and plain JavaScript, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-28-lab-damage-timeline-design.md`, approved on 2026-12-28 and corrected by the commit that brings this plan. The patches below apply to `main` as it stood at pull request #161 (`36ea514f`), and those of `docs/plans/` to this branch, which adds the design.

**Rules to read first:** `.claude/rules/code.md` and `.claude/rules/lab.md`, and `.claude/skills/testing/test-driven-development/SKILL.md`. A subagent does not load them by itself: name them in its brief.

**How this plan was checked:** the whole of it was built first in a throwaway copy, and the code below is extracted from that copy by a script, not retyped. The plan's own blocks were then applied with `apply_step.py` to a second fresh copy, task by task: each task's tests were seen to fail on the code before it, for the reason its step gives, and to pass on the code after it, with lint, types (660 files at the end) and the lab's tests clean after every task, and the second copy ended the same as the first, to the byte. On the final state the whole offline suite passes (8207 tests). 52 one-line defects were made in turn in the rules, the reader, the shapes, the view and the wiring, each in a copy of its own: 44 were noticed at once, tests were tightened for seven more, and the last changes nothing a reader could see (two names that touch exactly share a row or not). Our ten night pages were written from a copy of the database, at three bosses. In a browser, 1400 pixels wide, were looked at, on late states of the trial that Task 9 looks at again once built: the night of 23 December in both themes, one player in one pull with the line of the kills, a drag on the curve, the tooltips, and « Tout remettre »; then, on the night of 7 December, a boss with no reference kill, a click on a death to its card and « Revenir à la frise » back to the death outlined. **Nothing was run live**, no end-to-end test was run, and no page was looked at at a phone's width, which the design sets aside.

What the ten pages gave, with the build of this plan:

| Night, boss | Pulls | Kills near | Blows | Deaths | Page |
| --- | --- | --- | --- | --- | --- |
| 7 December, Coiled Altar | 25 | 0 | 8 | 70 | 17.9 MB |
| 9 December, Coiled Altar | 9 | 0 | 7 | 32 | 9.8 MB |
| 9 December, Ula'tek | 19 | 50 | 2 | 76 | 8.9 MB |
| 10 December, encounter 3379 | 5 | 0 | 7 | 30 | 5.0 MB |
| 10 December, Ula'tek | 35 | 50 | 5 | 140 | 18.8 MB |
| 14 December, Ula'tek | 33 | 50 | 6 | 132 | 18.2 MB |
| 16 December, Ula'tek | 25 | 50 | 6 | 100 | 18.3 MB |
| 17 December, Ula'tek | 27 | 50 | 6 | 108 | 20.3 MB |
| 21 December, Ula'tek | 30 | 50 | 6 | 120 | 19.3 MB |
| 23 December, Ula'tek | 30 | 50 | 6 | 120 | 21.4 MB |

| State | Times |
| --- | --- |
| A curve is drawn | 6,211 |
| A curve says « Pas dans ce pull. » | 18 |
| A curve says « Aucun dégât subi. » | 1 |
| A blow is named | 59 |
| A death leads to its card | 928 |
| A pull has no death | 3 |
| A night has no kill near it | 3 |
| A spell of the boss is marked over a night | 298 |
| A press of a raid cooldown shows its effect | 2,258 |
| The log gives no effect for one | 31 |
| One was pressed before the pull | 32 |
| A raid cooldown's row in a pull has a press | 1,836 |
| A raid cooldown's row says « pas posé sur ce pull » | 1,040 |
| A press of a player's own defensive shows its effect | 9,601 |
| The log gives no effect for one | 576 |
| One was pressed before the pull | 352 |
| A defensive's row in a pull has a press | 6,035 |
| A defensive's row says « pas posé sur ce pull » | 5,666 |

Written one after another, a page took 2 to 29 s. **Four states never occur on those nights, and tests alone reach them:**

- **A night of fewer than three pulls**, whose view of the night says that it has no mean. `test_a_night_s_mean_over_too_few_pulls_says_so` reaches it.
- **A player whose role the log does not give**, who has no line of the kills. `test_a_player_whose_role_is_unknown_has_no_line_of_the_kills` reaches it.
- **A night with no death**, whose bar holds two views. `test_timeline_page.py` holds it.
- **A night being followed**, which has no timeline. `test_a_night_that_is_over_has_its_timeline_and_one_being_followed_has_not` holds it, and the next raid, in January 2027, is the first real one.

## Conflicts found

Each is a place where the design and the code disagree, or where the design left a choice open. The plan picks one side and says why. The design is corrected in the same commit where it was silent or wrong.

1. **§5.1 gave « seven » colours to the heaviest sources.** §6.2 mutes the colour of the raid's constant damage, which is then a role and not a rank. The muted colour goes to the heaviest source that hits in at least 80 % of the seconds drawn, and to none where there is none; six others follow by weight. §5.1 now says so.
2. **§5.2 joined blows « less than 4 s apart ».** The preview, whose counts §5.2 quotes, joined those at exactly 4 s too: Rage of the Shackled strikes every four seconds. It is « at most 4 s », and §5.2 now says so.
3. **§5.1 did not say what a player's mean is taken over.** Over the pulls they were in, or a player who joined late would look spared. Nor did it say what a night of fewer than three pulls shows: a sentence, not one pull under the name of a mean. Both are in §5.1 now.
4. **§5.1 compared a player with « a player of their role ».** One whose role the log does not give has no line of the kills, rather than the whole raid's.
5. **§6.1 gave a panel to every second of the curve.** Those of each role and each player in each pull would double the page. In a pull, the raid and the raid without its tanks have theirs, and over the night every scope has. §6.1 now says so.
6. **§7's drag reads the strip under the pointer**, and conflict 5 leaves a player in a pull with none. One layer of bare strips a pull, under the curves, gives the second back. §7 now says so.
7. **§8 put the three views in `deaths.js`.** A night with a timeline and no death does not carry that script. What shows a view is in `views.js`, which both scripts use, and `deaths.js` keeps the address where it is there. §8 now says so.
8. **§8 listed one module for the view.** It would have passed a thousand lines with its shapes: `timeline_view.py` holds the frozen shapes and `timeline_draw.py` the geometry, which has its own tests. §8 now lists them.
9. **§5's page « says why » there is no kill**: a sentence above the curve does, and says that the blows are read on our own pulls.
10. **§9 asks for a budget « just above the heaviest ».** No test may read a real night, so the test holds what the timeline adds to a fixture night, and Task 9 reports the real ones. The timeline's style is written only on a page that has one; the scripts' growth moves the budget of the page without it from 99,500 to 101,000 bytes, on purpose.
11. **§6.1's sentences on the boss's spells wait for the owner before they are on a page.** The boss's file states one date of review for all its sentences, and a new one under it would claim a review nobody did. §6.1 now says so. Task 7 puts them to the owner, and commits them with the date of the answer. The players' spells have no date yet, and the page already says so.
12. **§6.1 counted thirteen sources without a sentence.** Two stay without one: Refraction, which the Warcraft Wiki does not hold, and Poisonous Bite, which it gives to another monster than our logs do. So do Submerge and Hatching Doom among the boss's spells, and Darkness among the raid's cooldowns, whose page had not been edited since 2023.

Choices of the plan that the design does not make, each small:

- **A hit dated before its pull is left out.** The 3.7 million hits of the store hold none; a fixture did.
- **A blow near another shares its button of the zoom** where less than 15 s part them, and the button reads « et suite ».
- **Every pull shares the height of a group's curve**, so that two pulls compare. A player's curve has its own.
- **An effect is looked for from 0.3 s before the press to 1.5 s after it**: the log can write the effect first.
- **« Fin des pulls »** names the row that marks where each pull was lost or ended.
- **`card_key`** leaves `_card`, in `cards.py`: the timeline and the cards write one address by one function.

## Global Constraints

- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code, in code, tests, commit messages, the pull request or its comments. The repository is public.
- No mocks: the tests build their rows and their database by hand.
- The lab's pages are in French; the code, its comments, commit messages and developer-facing errors are in English. Lines are at most 100 characters.
- `src/wowperf/domain/` gains nothing, and the core never imports the lab. DuckDB stays under `src/wowperf/lab/`. No rule knows a boss: no encounter id and no ability id in the code.
- `SCHEMA_VERSION` stays 9 in `src/wowperf/lab/store.py` and no mechanic's `version` moves: no table changes, and no `lab load` is needed. No request is made: `provision.py` and `raw_store.py` are not touched.
- The rules' figures come from their names, in `timeline.py`, never as text of their own: a step of 1 s, three pulls for a mean, 2.5 times the median second for a blow, 4 s between blows of a group, 6 s between starts of one spell, 0.2 % of the night for the menu of sources.
- The page describes. It never says that a press was late or early, nor that a button was ready, and it never calls a blow a peak.
- Our players are named, no other guild's is.
- The page's script fetches nothing, writes no text, reads no storage and measures nothing: `tests/lab/page_rules.py` is not touched, and holds the timeline as it holds the rest.
- A death is ranked by its card alone. The timeline never works out a rank.
- No sentence on a spell comes from memory, from an old article or from Classic. None holds a digit. The date in `verified` is the owner's review, never the day an agent wrote.
- No live spend, no push to `main`, and nothing written under `lab-data/` or `out/lab/`: each waits for the owner's yes, given in the session.
- Before any `uv` command on the owner's machine: `export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8`.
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
apply, stop and report it rather than editing around it: `main` has moved in that file since this
plan was written, and the change there has to be read first.

## The check every task runs

Before its commit, every task runs the three, and all three are clean:

```
uv run ruff check .
uv run mypy
uv run pytest tests/lab -n auto --dist worksteal -q
```

The last task runs the whole suite, `uv run pytest -n auto --dist worksteal -q`, which takes about a
minute and a half here. The end-to-end tests are left out by the project's own pytest options.

## File map

| File | Task | Change | What it is for |
| --- | --- | --- | --- |
| `src/wowperf/lab/timeline.py` | 1 | Create | The rules: the damage by scope and source, the blows, a spell's turns, a press's effect. |
| `src/wowperf/lab/timeline_rows.py` | 2 | Create | The queries, and the presses through the lab's own readers. |
| `src/wowperf/lab/cooldown_rows.py` | 2 | Modify | `NightCooldowns.kill_pulls`: the kills it already read. |
| `src/wowperf/lab/timeline_draw.py` | 3 | Create | Areas, lines, the scale, the rows of names. |
| `src/wowperf/lab/timeline_view.py` | 4 | Create | The frozen shapes the template reads. |
| `src/wowperf/lab/timeline_model.py` | 4 | Create | Every text, place and panel. |
| `src/wowperf/lab/cards.py` | 4 | Modify | `card_key`, the address of a death. |
| `src/wowperf/lab/pages/timeline.html.j2`, `timeline.css`, `timeline.js` | 5 | Create | The section, its style, its choices and its zoom. |
| `src/wowperf/lab/pages/views.js` | 5 | Create | Which view is on screen. |
| `src/wowperf/lab/pages/deaths.html.j2`, `deaths.js`, `night.html.j2`, `render.py` | 5 | Modify | The third tab, the way back from a card, the page's parts. |
| `src/wowperf/lab/night.py` | 6 | Modify | Reads and builds the timeline of a night that is over. |
| `data/lab/spells.toml` | 7 | Modify | Sentences on the raid's cooldowns. |
| `data/lab/bosses/ulatek.toml` | 7 | Modify | Sentences on the boss's spells, once the owner has read them. |
| `CLAUDE.md`, `.claude/rules/lab.md` | 8 | Modify | What the script may do, and what the timeline is. |
| `docs/plans/` | 9 | Modify | The outcome, the notes of the two designs amended; this plan leaves. |
| `tests/lab/test_timeline.py`, `test_timeline_rows.py`, `test_timeline_draw.py`, `test_timeline_model.py`, `test_timeline_page.py`, `timeline_nights.py` | 1 to 5 | Create | A test file for each module, and the night the last two draw. |
| `tests/lab/test_cooldown_rows.py`, `openings.py`, `test_deaths_page.py`, `test_night_opening.py`, `test_glossary.py`, `test_boss_rules.py` | 2, 5, 6, 7 | Modify | What changes in the parts already there. |

---

### Task 1: The rules of the timeline

Pure functions over hits, pulls and presses (design §5). No query, no text of the page.

**Files:**
- Create: `src/wowperf/lab/timeline.py`
- Test (create): `tests/lab/test_timeline.py`

**Interfaces:**
- Consumes: `Frozen` (`wowperf.domain.base`), `PullKey` (`wowperf.lab.measures`), a report code and a fight id
- Produces:
  - the constants `SECOND_MS`, `LEAST_PULLS`, `BLOW_TIMES`, `JOIN_SECONDS`, `CAST_APART_MS`, `TANK`
  - `Scope` (`RAID`, `NO_TANKS`, `TANKS`, `HEALERS`, `DAMAGE`), `ROLE_SCOPES`, `player_scope(player: int) -> str`
  - `Struck(pull, player, source, second, amount, area)`, `Sat(reach_ms, roles)`
  - `Series(by_source, pulls)` with `total() -> list[float]`
  - `seconds_of(reaches_ms) -> int`, `read_series(struck, pulls, seconds, *, is_alone=False) -> dict[str, Series]`
  - `Sources(listed, area, tones, tank_tones, shares)`, `read_sources(struck, pulls, no_tanks) -> Sources`
  - `Blow(seconds, source)`, `read_blows(read_on, ours) -> tuple[Blow, ...]`, `clusters(blows) -> tuple[tuple[Blow, ...], ...]`
  - `turns_of(starts_ms) -> list[int]`, `common_spells(turns) -> frozenset[str]`, `night_turns(turns) -> list[tuple[int, str]]`
  - `Band(from_ms, to_ms, ability_id, giver)`, `Shown(at_ms, lasted_ms, is_before=False)`, `effects_of(presses_ms, bands, player, ability_id) -> tuple[Shown, ...]`
  - `spent_by_step(pulls, seconds, step) -> tuple[list[float], list[int]]`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_timeline.py`:

````python
# ABOUTME: The damage timeline's rules: damage by second, source and scope, blows, spells, effects.
# ABOUTME: Small hand-made pulls in, plain figures out; every figure is worked out in the test.

import pytest

from wowperf.lab.timeline import (
    Band,
    Blow,
    Sat,
    Scope,
    Series,
    Shown,
    Struck,
    clusters,
    common_spells,
    effects_of,
    night_turns,
    player_scope,
    read_blows,
    read_series,
    read_sources,
    seconds_of,
    spent_by_step,
    turns_of,
)

TANK, HEALER, MAGE, UNKNOWN = 11, 12, 13, 14
ROLES = {TANK: "tank", HEALER: "healer", MAGE: "damage"}


def pulls(*reaches_ms: int, roles: dict[int, str | None] | None = None) -> dict[
    tuple[str, int], Sat
]:
    """Pulls 1, 2 and on, each lost at its own moment."""
    return {
        ("n1", n): Sat(reach_ms, ROLES if roles is None else roles)
        for n, reach_ms in enumerate(reaches_ms, start=1)
    }


def hit(
    pull: int, player: int, source: str, second: int, amount: int, area: int = 0
) -> Struck:
    return Struck(("n1", pull), player, source, second, amount, area)


def series(*amounts: float, source: str = "Bolt", pulls: int = 3) -> Series:
    return Series({source: amounts}, [pulls] * len(amounts))


def test_the_axis_runs_to_the_loss_of_the_longest_pull() -> None:
    assert seconds_of([2_000, 3_001]) == 4
    assert seconds_of([0]) == 1


def test_a_pull_shown_alone_is_its_own_damage_by_scope_and_source() -> None:
    found = read_series(
        [
            hit(1, TANK, "Slam", 0, 100), hit(1, HEALER, "Bolt", 1, 30),
            hit(1, MAGE, "Bolt", 1, 50), hit(1, MAGE, "Fire", 1, 5),
        ],
        pulls(2_000), seconds=3, is_alone=True,
    )

    assert found[Scope.RAID].by_source == {
        "Slam": [100, 0, 0], "Bolt": [0, 80, 0], "Fire": [0, 5, 0],
    }
    assert found[Scope.NO_TANKS].total() == [0, 85, 0]
    assert found[Scope.TANKS].total() == [100, 0, 0]
    assert found[Scope.HEALERS].total() == [0, 30, 0]
    assert found[Scope.DAMAGE].total() == [0, 55, 0]
    assert found[player_scope(MAGE)].total() == [0, 55, 0]
    assert found[Scope.RAID].pulls == [1, 1, 0]


def test_the_tanks_and_the_raid_without_them_make_the_raid_at_every_second() -> None:
    found = read_series(
        [
            hit(n, who, source, second, 7 * n + who + second)
            for n in (1, 2, 3) for who in ROLES for source in ("Bolt", "Slam")
            for second in (0, 1, 2)
        ],
        pulls(3_000, 3_000, 3_000), seconds=3,
    )

    raid = found[Scope.RAID].total()
    assert raid == pytest.approx([
        a + b for a, b in zip(
            found[Scope.TANKS].total(), found[Scope.NO_TANKS].total(), strict=True
        )
    ])
    assert raid == pytest.approx([
        sum(found[player_scope(who)].total()[second] for who in ROLES) for second in range(3)
    ])


def test_a_night_is_the_mean_of_the_pulls_still_going_while_three_are() -> None:
    found = read_series(
        [hit(1, MAGE, "Bolt", 0, 30), hit(1, MAGE, "Bolt", 1, 90), hit(2, MAGE, "Bolt", 2, 90)],
        pulls(1_000, 3_000, 3_000, 3_000), seconds=3,
    )

    # Four pulls in the first second, then three: pull 1 is over, and its later hit counts for
    # nothing.
    assert found[Scope.RAID].pulls == [4, 3, 3]
    assert found[Scope.RAID].total() == [7.5, 0, 30]


def test_a_second_cut_by_the_loss_counts_for_a_pull_alone_and_not_for_a_mean() -> None:
    hits = [hit(n, MAGE, "Bolt", 1, 60) for n in (1, 2, 3)]

    night = read_series(hits, pulls(1_500, 1_500, 1_500), seconds=2)
    alone = read_series(hits[:1], pulls(1_500), seconds=2, is_alone=True)

    assert night[Scope.RAID].pulls == [3, 0]
    assert alone[Scope.RAID].total() == [0, 60]


def test_fewer_than_three_pulls_make_no_mean_even_one() -> None:
    for reaches in ((2_000,), (2_000, 2_000)):
        found = read_series([hit(1, MAGE, "Bolt", 0, 60)], pulls(*reaches), seconds=2)

        assert found[Scope.RAID].pulls == [0, 0]
        assert found[Scope.RAID].total() == [0, 0]


def test_a_player_s_mean_is_over_the_pulls_they_were_in() -> None:
    there: dict[int, str | None] = {HEALER: "healer", MAGE: "damage"}
    held = {
        **pulls(1_000, 1_000, 1_000, roles=there),
        ("n1", 4): Sat(1_000, {HEALER: "healer"}),
    }
    found = read_series([hit(n, MAGE, "Bolt", 0, 60) for n in (1, 2, 3)], held, seconds=1)

    assert found[player_scope(MAGE)].total() == [60]
    assert found[Scope.RAID].total() == [45]


def test_a_player_whose_role_is_unknown_is_in_the_raid_and_no_tank() -> None:
    found = read_series(
        [hit(1, UNKNOWN, "Bolt", 0, 60)], pulls(1_000, roles={UNKNOWN: None}), seconds=1,
        is_alone=True,
    )

    assert set(found) == {Scope.RAID, Scope.NO_TANKS, player_scope(UNKNOWN)}
    assert found[Scope.NO_TANKS].total() == [60]


def test_the_sources_listed_are_those_worth_two_thousandths_of_the_night() -> None:
    amounts = {"Bolt": 9_979, "Drop": 20, "Speck": 1}

    found = read_sources(
        [hit(1, MAGE, name, 0, amount) for name, amount in amounts.items()], pulls(1_000), None
    )

    assert found.listed == ("Bolt", "Drop")
    assert found.shares["Drop"] == pytest.approx(0.2)


def test_a_source_is_an_area_s_when_more_than_half_of_it_is() -> None:
    found = read_sources(
        [hit(1, MAGE, "Pool", 0, 100, area=51), hit(1, MAGE, "Bolt", 0, 100, area=50)],
        pulls(1_000), None,
    )

    assert found.area == {"Pool"}


def test_the_six_heaviest_sources_have_a_colour_after_the_constant_one() -> None:
    names = ["Vapors", "Bolt", "Coil", "Slam", "Vein", "Rage", "Wave", "Late"]
    hits = [hit(1, MAGE, name, 0, 100 - at) for at, name in enumerate(names)]
    hits += [hit(1, MAGE, "Wave", second, 1) for second in range(1, 5)]
    curve = read_series(hits, pulls(5_000), seconds=5, is_alone=True)[Scope.NO_TANKS]

    found = read_sources(hits, pulls(5_000), curve)

    # Wave alone hits at every second, and it is among the seven heaviest.
    assert found.tones == ("Wave", "Vapors", "Bolt", "Coil", "Slam", "Vein", "Rage")


@pytest.mark.parametrize(("seconds", "constant"), [(8, "Vapors"), (7, "")])
def test_a_source_is_constant_from_four_seconds_in_five(seconds: int, constant: str) -> None:
    hits = [hit(1, MAGE, "Vapors", second, 1) for second in range(seconds)]
    curve = read_series(hits, pulls(10_000), seconds=10, is_alone=True)[Scope.NO_TANKS]

    assert read_sources(hits, pulls(10_000), curve).tones[0] == constant


def test_with_no_constant_source_its_colour_is_left_unused() -> None:
    hits = [hit(1, MAGE, "Bolt", 0, 100), hit(1, MAGE, "Coil", 1, 50)]
    curve = read_series(hits, pulls(2_000), seconds=2, is_alone=True)[Scope.NO_TANKS]

    assert read_sources(hits, pulls(2_000), curve).tones == ("", "Bolt", "Coil")


def test_the_tanks_have_colours_of_their_own_and_a_shared_source_keeps_its_own() -> None:
    hits = [
        hit(1, MAGE, "Bolt", 0, 100), hit(1, MAGE, "Coil", 1, 50),
        hit(1, TANK, "Melee", 0, 900), hit(1, TANK, "Coil", 1, 80), hit(1, TANK, "Bite", 1, 70),
    ]
    curve = read_series(hits, pulls(2_000), seconds=2, is_alone=True)[Scope.NO_TANKS]

    found = read_sources(hits, pulls(2_000), curve)

    assert found.tones == ("", "Bolt", "Coil")
    assert found.tank_tones == ("", "Melee", "Coil", "Bite")


def test_a_blow_is_two_and_a_half_times_the_median_second() -> None:
    calm = [100.0] * 9
    ours = series(*calm, 250, *calm)

    assert read_blows(ours, ours) == (Blow(seconds=(9,), source="Bolt"),)
    assert read_blows(series(*calm, 249, *calm), ours) == ()


def test_blows_four_seconds_apart_are_one_group_and_five_are_two() -> None:
    curve = [100.0] * 30
    for second in (3, 7, 12):
        curve[second] = 900

    found = read_blows(series(*curve), series(*curve))

    assert [each.seconds for each in found] == [(3, 7), (12,)]


def test_a_group_is_named_after_what_takes_most_from_us_over_it() -> None:
    calm = [100.0] * 8
    kills = series(*calm, 900, 900, source="Coil")
    ours = Series({"Coil": [*calm, 500, 0], "Slam": [*calm, 0, 600]}, [3] * 10)

    assert [each.source for each in read_blows(kills, ours)] == ["Slam"]


def test_a_blow_past_the_point_where_three_of_ours_still_go_is_not_marked() -> None:
    calm = [100.0] * 9
    ours = Series({"Bolt": [*calm, 0]}, [*[3] * 9, 0])

    assert read_blows(series(*calm, 900), ours) == ()
    # A group that begins while three still go keeps its seconds up to there.
    late = Series({"Bolt": [*[100.0] * 18, 900, 0]}, [*[3] * 19, 0])
    assert read_blows(series(*[100.0] * 18, 900, 900), late) == (
        Blow(seconds=(18,), source="Bolt"),
    )


def test_a_fight_with_no_damage_has_no_blow() -> None:
    silent = Series({}, [3, 3])

    assert read_blows(silent, silent) == ()
    assert read_blows(series(0, 0, pulls=0), silent) == ()


def test_blows_less_than_fifteen_seconds_apart_share_a_button_of_the_zoom() -> None:
    blows = [Blow(seconds=(at, at + 2), source="Bolt") for at in (10, 26, 43)]

    # From 12 to 26 is 14 s, and from 28 to 43 is 15.
    assert clusters(blows) == ((blows[0], blows[1]), (blows[2],))


def test_starts_of_one_spell_within_six_seconds_are_one_mark() -> None:
    assert turns_of([13_000, 0, 6_000, 19_001]) == [0, 13_000, 19_001]


def test_a_spell_is_kept_where_three_pulls_saw_it() -> None:
    seen = {1: {"Bolt": (0,), "Coil": (0,)}, 2: {"Bolt": (0,), "Coil": (0,)}, 3: {"Bolt": (0,)}}

    assert common_spells(seen) == {"Bolt"}


def test_a_mark_of_the_night_is_the_median_of_its_turn() -> None:
    seen: dict[int, dict[str, tuple[int, ...]]] = {
        1: {"Bolt": (10_000, 60_000)}, 2: {"Bolt": (12_000, 61_000)}, 3: {"Bolt": (20_000,)},
    }

    assert night_turns(seen) == [(12_000, "Bolt")]


def test_two_turns_whose_medians_fall_together_are_one_mark() -> None:
    seen = {n: {"Bolt": (10_000, 16_000)} for n in (1, 2, 3)}

    assert night_turns(seen) == [(10_000, "Bolt")]


def test_an_effect_is_the_band_that_starts_with_the_press() -> None:
    bands = [Band(5_100, 13_100, 1, MAGE), Band(40_000, 41_000, 1, MAGE)]

    assert effects_of([5_000, 60_000], bands, MAGE, 1) == (
        Shown(5_000, 8_100), Shown(60_000, None),
    )


@pytest.mark.parametrize(("from_ms", "is_its_effect"), [
    (4_699, False), (4_700, True), (6_500, True), (6_501, False),
])
def test_a_band_is_the_press_s_from_just_before_it_to_a_second_and_a_half_after(
    from_ms: int, is_its_effect: bool
) -> None:
    [shown] = effects_of([5_000], [Band(from_ms, 20_000, 1, MAGE)], MAGE, 1)

    assert (shown.lasted_ms == 15_000) is is_its_effect


def test_an_effect_of_another_id_and_the_same_name_is_the_press_s() -> None:
    bands = [Band(5_000, 15_000, 99, MAGE)]

    assert effects_of([5_000], bands, MAGE, 1) == (Shown(5_000, 10_000),)


def test_a_band_of_the_button_s_own_id_comes_before_any_other_of_its_name() -> None:
    bands = [Band(5_000, 230_000, 99, MAGE), Band(5_000, 13_000, 1, MAGE)]

    assert effects_of([5_000], bands, MAGE, 1) == (Shown(5_000, 8_000),)


def test_a_zone_gives_its_own_effect_and_another_player_does_not() -> None:
    assert effects_of([5_000], [Band(5_000, 13_000, 9, None)], MAGE, 1) == (Shown(5_000, 8_000),)
    assert effects_of([5_000], [Band(5_000, 13_000, 1, HEALER)], MAGE, 1) == (Shown(5_000, None),)


def test_an_effect_carried_on_by_a_band_that_starts_while_it_runs_lasts_to_its_end() -> None:
    bands = [
        Band(5_000, 9_000, 1, MAGE), Band(8_000, 15_000, 1, MAGE), Band(16_000, 30_000, 1, MAGE)
    ]

    assert effects_of([5_000], bands, MAGE, 1) == (Shown(5_000, 10_000),)


def test_an_effect_up_as_the_pull_starts_is_a_press_from_before() -> None:
    bands = [Band(0, 6_000, 1, MAGE)]

    assert effects_of([], bands, MAGE, 1) == (Shown(0, 6_000, is_before=True),)
    # A press at the start explains it, and a zone nobody of ours laid is not theirs.
    assert effects_of([200], bands, MAGE, 1) == (Shown(200, 5_800),)
    assert effects_of([], [Band(0, 6_000, 9, None)], MAGE, 1) == ()


def test_presses_a_pull_are_a_mean_over_the_pulls_that_saw_the_whole_step() -> None:
    held = {
        ("n1", 1): (6_000, (500, 5_000)), ("n1", 2): (6_000, (2_999,)),
        ("n1", 3): (6_000, ()), ("n1", 4): (4_000, (3_500,)),
    }

    rates, going = spent_by_step(held, seconds=6, step=3)

    assert going == [4, 3]
    assert rates == pytest.approx([2 / 4, 1 / 3])


def test_a_step_that_fewer_than_three_pulls_saw_has_no_figure() -> None:
    held = {("n1", n): (3_000 * n, (4_000,)) for n in (1, 2, 3)}

    assert spent_by_step(held, seconds=9, step=3) == ([0.0, 0.0, 0.0], [3, 0, 0])
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_timeline.py -q`
Expected: one error, `ModuleNotFoundError: No module named 'wowperf.lab.timeline'`

- [ ] **Step 3: Write the rules**

Create `src/wowperf/lab/timeline.py`:

````python
# ABOUTME: The rules of the damage timeline: damage by second and source, blows, spells, effects.
# ABOUTME: Pure: hits, bands and starts of casts in, plain figures out; nothing here is drawn.

from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from math import ceil
from statistics import median
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.measures import PullKey

SECOND_MS = 1_000
"""The step of the timeline. A longer one puts two blows a few seconds apart in one."""

LEAST_PULLS = 3
"""A mean is drawn, and a blow, a spell or a phase marked, where this many pulls are there."""

BLOW_TIMES = 2.5
"""A blow is a second at this many times the median second, tanks left out."""

JOIN_SECONDS = 4
"""Blows at most this far apart are one group."""

CLUSTER_SECONDS = 15
"""Groups less than this apart share one button of the zoom."""

CAST_APART_MS = 6_000
"""Starts of one spell at most this far apart are one mark."""

LATE_MS = 1_500
"""An effect begins at most this long after the press that gives it."""

EARLY_MS = 300
"""And at most this long before it: the log can write the effect first."""

COLOURS = 6
"""How many sources have a colour of their own, the constant one apart."""

LISTED_PERCENT = 0.2
"""A source is in the menu from this share of the night's damage."""

CONSTANT_PERCENT = 80
"""A source that hits in this share of the seconds is there all the time: the heaviest of them is
drawn first, in a muted colour."""

TANK = "tank"


class Scope(StrEnum):
    """Who the damage is summed over, a player apart: see `player_scope`."""

    NO_TANKS = "st"
    RAID = "raid"
    TANKS = "tank"
    HEALERS = "heal"
    DAMAGE = "dps"


ROLE_SCOPES = {TANK: Scope.TANKS, "healer": Scope.HEALERS, "damage": Scope.DAMAGE}


def player_scope(player: int) -> str:
    return f"p{player}"


def scopes_of(role: str | None) -> tuple[Scope, ...]:
    """The groups a player of this role counts in. One whose role the log lacks is no tank."""
    own = () if role not in ROLE_SCOPES else (ROLE_SCOPES[role],)
    return (Scope.RAID, *own) if role == TANK else (Scope.RAID, Scope.NO_TANKS, *own)


class Struck(NamedTuple):
    """What one source took from one player in one second of a pull, a shield's part included,
    and how much of it by area hits."""

    pull: PullKey
    player: int
    source: str
    second: int
    amount: int
    area: int


class Sat(NamedTuple):
    """A pull as the timeline reads it: how far it goes, and the role of each player in it."""

    reach_ms: int
    roles: Mapping[int, str | None]


class Series(NamedTuple):
    """The damage a second of one scope, by source, and how many pulls each second is read on:
    none where too few are still going."""

    by_source: Mapping[str, Sequence[float]]
    pulls: Sequence[int]

    def total(self) -> list[float]:
        return [sum(each) for each in zip(*self.by_source.values(), strict=True)] or [
            0.0 for _ in self.pulls
        ]


def seconds_of(reaches_ms: Iterable[int]) -> int:
    """How many seconds the axis holds: up to the loss of the longest pull, one at least."""
    return max(1, ceil(max(reaches_ms) / SECOND_MS))


def read_series(
    struck: Iterable[Struck], pulls: Mapping[PullKey, Sat], seconds: int, *, is_alone: bool = False
) -> dict[str, Series]:
    """The damage of each scope, a mean over the pulls still going at the end of each second and
    holding someone of it: a player's is read on the pulls they were in. With `is_alone` it is one
    pull shown for itself: no mean, and its last second is kept, which its loss cuts short."""
    lengths = {
        key: ceil(sat.reach_ms / SECOND_MS) if is_alone else sat.reach_ms // SECOND_MS
        for key, sat in pulls.items()
    }
    seen: dict[str, set[PullKey]] = defaultdict(set)
    scopes: dict[tuple[PullKey, int], tuple[str, ...]] = {}
    for key, sat in pulls.items():
        for player, role in sat.roles.items():
            scopes[key, player] = (*scopes_of(role), player_scope(player))
            for scope in scopes[key, player]:
                seen[scope].add(key)
    going = {}
    for scope, keys in seen.items():
        there = [sum(lengths[key] > second for key in keys) for second in range(seconds)]
        going[scope] = [n if is_alone or n >= LEAST_PULLS else 0 for n in there]
    found: dict[str, dict[str, list[float]]] = {scope: {} for scope in seen}
    for hit in struck:
        if hit.second >= min(lengths.get(hit.pull, 0), seconds):
            continue
        for scope in scopes.get((hit.pull, hit.player), ()):
            n = going[scope][hit.second]
            if n:
                cells = found[scope].setdefault(hit.source, [0.0] * seconds)
                cells[hit.second] += hit.amount / n
    return {scope: Series(found[scope], going[scope]) for scope in seen}


class Sources(Frozen):
    """The night's sources: those in the menu, the heaviest first, and which strike an area. The
    tones are the names that hold each colour, in its order, over the raid without its tanks and
    over the tanks: the muted colour of what is there all the time first, "" where none holds it."""

    listed: tuple[str, ...]
    area: frozenset[str]
    tones: tuple[str, ...]
    tank_tones: tuple[str, ...]
    shares: dict[str, float]


def _heaviest(amounts: Mapping[str, int]) -> list[str]:
    return sorted((each for each in amounts if amounts[each] > 0), key=lambda n: (-amounts[n], n))


def _constant(heaviest: Iterable[str], no_tanks: Series | None) -> str:
    """The first of the `heaviest` that hits in nearly every second drawn, or none, ""."""
    drawn = 0 if no_tanks is None else sum(map(bool, no_tanks.pulls))
    if no_tanks is None or not drawn:
        return ""
    return next(
        (
            name for name in heaviest
            if 100 * sum(map(bool, no_tanks.by_source.get(name, ()))) >= CONSTANT_PERCENT * drawn
        ),
        "",
    )


def read_sources(
    struck: Sequence[Struck], pulls: Mapping[PullKey, Sat], no_tanks: Series | None
) -> Sources:
    """The sources of our night. A source both families of colours show keeps its colour, and the
    tanks' own take those that are left. `no_tanks` is the night's curve without the tanks."""
    whole: dict[str, int] = defaultdict(int)
    area: dict[str, int] = defaultdict(int)
    rest: dict[str, int] = defaultdict(int)
    tanks: dict[str, int] = defaultdict(int)
    for hit in struck:
        whole[hit.source] += hit.amount
        area[hit.source] += hit.area
        is_tank = pulls[hit.pull].roles.get(hit.player) == TANK
        (tanks if is_tank else rest)[hit.source] += hit.amount
    everything = sum(whole.values()) or 1
    constant = _constant(_heaviest(rest)[:COLOURS + 1], no_tanks)
    tones = [name for name in _heaviest(rest) if name != constant][:COLOURS]
    wanted = [name for name in _heaviest(tanks) if name != constant][:COLOURS]
    own = [name for name in wanted if name not in tones]
    tank_tones = [name if name in wanted else (own.pop(0) if own else "") for name in tones]
    return Sources(
        listed=tuple(
            name for name in _heaviest(whole) if 100 * whole[name] >= LISTED_PERCENT * everything
        ),
        area=frozenset(name for name in whole if 2 * area[name] > whole[name]),
        tones=(constant, *tones), tank_tones=(constant, *tank_tones, *own),
        shares={name: 100 * whole[name] / everything for name in whole},
    )


class Blow(Frozen):
    """A group of blows: its seconds, and the source that takes most from us over them."""

    seconds: tuple[int, ...]
    source: str


def read_blows(read_on: Series, ours: Series) -> tuple[Blow, ...]:
    """The blows of the fight, read on `read_on`, the kills near us or our own pulls where there
    is none, and marked only where enough of ours are still going."""
    curve = read_on.total()
    known = [amount for amount, n in zip(curve, read_on.pulls, strict=True) if n]
    if not known or not median(known):
        return ()
    usual = median(known)
    groups: list[list[int]] = []
    for second, amount in enumerate(curve):
        if amount < BLOW_TIMES * usual or not ours.pulls[second]:
            continue
        if groups and second - groups[-1][-1] <= JOIN_SECONDS:
            groups[-1].append(second)
        else:
            groups.append([second])
    found = []
    for group in groups:
        weights = {
            name: sum(cells[second] for second in group) for name, cells in ours.by_source.items()
        }
        if any(weights.values()):
            named = min(weights, key=lambda name: (-weights[name], name))
            found.append(Blow(seconds=tuple(group), source=named))
    return tuple(found)


def clusters(blows: Sequence[Blow]) -> tuple[tuple[Blow, ...], ...]:
    """The groups of blows close enough for one button of the zoom."""
    found: list[list[Blow]] = []
    for blow in blows:
        if found and blow.seconds[0] - found[-1][-1].seconds[-1] < CLUSTER_SECONDS:
            found[-1].append(blow)
        else:
            found.append([blow])
    return tuple(tuple(each) for each in found)


def turns_of(starts_ms: Iterable[int]) -> list[int]:
    """The marks of one spell in one pull: the first of each run of starts close together."""
    found: list[int] = []
    last = None
    for at_ms in sorted(starts_ms):
        if last is None or at_ms - last > CAST_APART_MS:
            found.append(at_ms)
        last = at_ms
    return found


def common_spells(turns: Mapping[int, Mapping[str, Sequence[int]]]) -> frozenset[str]:
    """The spells that enough of our pulls saw. `turns` are each pull's marks by spell."""
    seen: dict[str, int] = defaultdict(int)
    for by_spell in turns.values():
        for name in by_spell:
            seen[name] += 1
    return frozenset(name for name, n in seen.items() if n >= LEAST_PULLS)


def night_turns(turns: Mapping[int, Mapping[str, Sequence[int]]]) -> list[tuple[int, str]]:
    """Each spell's marks over the night: the median moment of each of its turns that enough of
    our pulls saw. Two turns whose medians fall together are one mark."""
    by_turn: dict[tuple[str, int], list[int]] = defaultdict(list)
    for by_spell in turns.values():
        for name, marks in by_spell.items():
            for turn, at_ms in enumerate(marks):
                by_turn[name, turn].append(at_ms)
    found: list[tuple[int, str]] = []
    for at_ms, name in sorted(
        (round(median(each)), name) for (name, _), each in by_turn.items()
        if len(each) >= LEAST_PULLS
    ):
        if not any(other == name and at_ms - at <= CAST_APART_MS for at, other in found):
            found.append((at_ms, name))
    return found


class Band(NamedTuple):
    """A stretch an effect was up, from the pull's start. `giver` is None where the log names
    none of our players as the one who gave it: a zone on the ground gives its own effect."""

    from_ms: int
    to_ms: int
    ability_id: int
    giver: int | None


class Shown(NamedTuple):
    """A press as it is drawn, and how long its effect was seen, None where the log gives none.
    One from before the pull is at zero."""

    at_ms: int
    lasted_ms: int | None
    is_before: bool = False


def effects_of(
    presses_ms: Sequence[int], bands: Sequence[Band], player: int, ability_id: int
) -> tuple[Shown, ...]:
    """The presses of one button in one pull, each with its effect. `bands` are those of the
    button's name on anyone. A band of the button's own id is its effect; with none, any of its
    name is, since the log can give the effect another id. An effect already up as the pull
    starts, with no press to explain it, is a press from before."""
    given = [band for band in bands if band.giver in (player, None)]
    own = sorted([band for band in given if band.ability_id == ability_id] or given)

    def until(first: Sequence[Band]) -> int | None:
        """The end of what `first` opened: a band that begins while it runs carries it on."""
        end = max((band.to_ms for band in first), default=None)
        for band in own:
            if end is not None and first[0].from_ms <= band.from_ms <= end:
                end = max(end, band.to_ms)
        return end

    found = []
    before = [band for band in own if band.from_ms <= 0 and band.giver == player]
    if before and not any(at_ms <= EARLY_MS for at_ms in presses_ms):
        found.append(Shown(0, until(before), is_before=True))
    for at_ms in presses_ms:
        end = until([
            band for band in own if at_ms - EARLY_MS <= band.from_ms <= at_ms + LATE_MS
        ])
        found.append(Shown(at_ms, None if end is None or end <= at_ms else end - at_ms))
    return tuple(found)


def spent_by_step(
    pulls: Mapping[PullKey, tuple[int, Collection[int]]], seconds: int, step: int
) -> tuple[list[float], list[int]]:
    """The presses a pull in each step of `step` seconds, over the pulls still going at its end,
    and how many those are, none where too few. Each pull is its reach and its presses, in ms."""
    steps = seconds // step
    pulls_there = [
        sum(reach >= (index + 1) * step * SECOND_MS for reach, _ in pulls.values())
        for index in range(steps)
    ]
    going = [n if n >= LEAST_PULLS else 0 for n in pulls_there]
    rates = [0.0] * steps
    for reach, presses in pulls.values():
        for at_ms in presses:
            index = at_ms // (step * SECOND_MS)
            if index < steps and going[index] and reach >= (index + 1) * step * SECOND_MS:
                rates[index] += 1 / going[index]
    return rates, going
````

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_timeline.py -q`
Expected: 37 passed. Then the check every task runs.

- [ ] **Step 5: Commit**

`git add src/wowperf/lab/timeline.py tests/lab/test_timeline.py`, then commit with the subject
`Read the raid's damage by the second, and the blows in it`.

---

### Task 2: Read a night's timeline from the database

The queries (design §5 and §5.3). The presses of a raid cooldown come from `read_cooldowns`, which knows who holds
what and counts a channelled cast once: never count them by ability id here.

**Files:**
- Create: `src/wowperf/lab/timeline_rows.py`
- Modify: `src/wowperf/lab/cooldown_rows.py`
- Test (create): `tests/lab/test_timeline_rows.py`
- Test (modify): `tests/lab/test_cooldown_rows.py`

**Interfaces:**
- Consumes: Task 1's `Band`, `Sat`, `Shown`, `Struck`, `effects_of`, `turns_of`; `PULLS` and `NightCooldowns` of `cooldown_rows.py`; `compared_scope` of `night_measures.py`; `Defensives.entries` and `Defensives.for_spec`
- Produces:
  - `NightCooldowns.kill_pulls: tuple[Pull, ...] = ()`, the kills near the night, as `pulls` are ours
  - `UNNAMED`, `Member(name, server, role)`, `Button(player, ability_id, name, cooldown_seconds, is_raid, shown)`, where `shown` maps a fight id to its `Shown`
  - `TimelineRows`, with `report_code`, `ours`, `kills`, `struck`, `kills_struck`, `members`, `raid`, `own`, `our_presses`, `kill_presses`, `phases`, `casts`, `icons`, `spell_ids`
  - `read_timeline(con: Connection, measures: NightMeasures, cooldowns: NightCooldowns, defensives: Defensives) -> TimelineRows | None`, None where no pull has a length

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_timeline_rows.py`:

````python
# ABOUTME: Reading the damage timeline from a lab database: hits, presses, effects, enemy casts.
# ABOUTME: Rows are written straight in; other guilds' kills are read, and no one in them named.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import PULL_MS, ability, actor, buff_band, enemy_cast, put, taken
from tests.lab.test_cooldown_rows import (
    DOME,
    HYMN,
    MAGE,
    PRIEST,
    ROGUE,
    casts,
    measured,
    our_night,
    pull,
    read,
    their_kills,
)
from wowperf.domain.season import DefensiveAbility, Defensives
from wowperf.lab.database import Connection
from wowperf.lab.store import connect
from wowperf.lab.timeline import Shown, Struck
from wowperf.lab.timeline_rows import UNNAMED, Button, Member, TimelineRows, read_timeline

VEIL = DefensiveAbility(ability_id=5, name="Pale Veil", cooldown_seconds=60)
OWN = Defensives(entries=(("Rogue/Outlaw", (VEIL,)),))
BOLT, OTHER_BOLT, POOL = 900, 901, 902
ZONE = 801


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def timeline(con: Connection, night: str = "n1") -> TimelineRows | None:
    return read_timeline(con, measured(con, night), read(con, night), OWN)


def drawn(con: Connection, night: str = "n1") -> TimelineRows:
    found = timeline(con, night)
    assert found is not None
    return found


def named(con: Connection, *names: tuple[int, str], code: str = "n1") -> None:
    put(con, "abilities", *({**ability(each, name), "report_code": code} for each, name in names))


def worn(con: Connection, n: int, ability_id: int, name: str, from_ms: int, to_ms: int) -> None:
    put(con, "auras", {
        "report_code": "n1", "fight_id": n, "actor_id": ROGUE, "ability_id": ability_id,
        "name": name, "start_ms": n * PULL_MS + from_ms, "end_ms": n * PULL_MS + to_ms,
    })


def test_a_hit_is_what_the_player_lost_and_what_a_shield_took_by_second_and_source(
    con: Connection,
) -> None:
    our_night(con, pulls=1)
    named(con, (BOLT, "Bolt"), (OTHER_BOLT, "Bolt"), (POOL, "Pool"))
    put(
        con, "damage_taken",
        taken(1, 1, 1_000, MAGE, 100, report_code="n1", ability_id=BOLT, absorbed=20),
        taken(1, 2, 1_999, MAGE, 10, report_code="n1", ability_id=OTHER_BOLT),
        taken(1, 3, 2_000, MAGE, 7, report_code="n1", ability_id=BOLT, is_aoe=True, absorbed=1),
        taken(1, 4, 2_000, MAGE, 5, report_code="n1", ability_id=BOLT),
        taken(1, 5, 3_000, PRIEST, 9, report_code="n1", ability_id=POOL, is_aoe=True),
        taken(1, 6, 4_000, PRIEST, 3, report_code="n1", ability_id=999),
    )

    assert set(drawn(con).struck) == {
        Struck(("n1", 1), MAGE, "Bolt", 1, 130, 0),
        Struck(("n1", 1), MAGE, "Bolt", 2, 13, 8),
        Struck(("n1", 1), PRIEST, "Pool", 3, 9, 9),
        Struck(("n1", 1), PRIEST, UNNAMED, 4, 3, 0),
    }


def test_a_hit_before_the_pull_after_its_loss_or_on_no_player_is_not_read(con: Connection) -> None:
    our_night(con, pulls=1)
    named(con, (BOLT, "Bolt"))
    put(
        con, "damage_taken",
        taken(1, 1, 159_999, MAGE, 1, report_code="n1"),
        taken(1, 2, 160_000, MAGE, 2, report_code="n1"),
        taken(1, 3, 1_000, 77, 4, report_code="n1"),
        taken(1, 4, -1, MAGE, 8, report_code="n1"),
    )

    assert [hit.amount for hit in drawn(con).struck] == [1]


def test_the_kills_are_read_apart_and_no_one_in_them_is_named(con: Connection) -> None:
    our_night(con, pulls=1)
    their_kills(con, "k1", "k2", "k3")
    named(con, (BOLT, "Bolt"), code="k1")
    put(con, "damage_taken", taken(1, 1, 1_000, PRIEST, 6, report_code="k1"))

    found = drawn(con)

    assert set(found.ours) == {("n1", 1)}
    assert set(found.kills) == {("k1", 1), ("k2", 1), ("k3", 1)}
    assert found.kills["k1", 1].reach_ms == 240_000
    assert found.struck == ()
    assert found.kills_struck == (Struck(("k1", 1), PRIEST, "Bolt", 1, 6, 0),)
    assert found.kill_presses == {(code, 1): (50_000,) for code in ("k1", "k2", "k3")}
    assert "Кириллица" not in found.model_dump_json()


def test_a_player_has_the_role_of_each_pull_and_is_named_by_the_last(con: Connection) -> None:
    our_night(con, pulls=2)
    con.execute("UPDATE players SET role = 'tank' WHERE fight_id = 1 AND actor_id = ?", [MAGE])

    found = drawn(con)

    assert found.ours["n1", 1].roles[MAGE] == "tank"
    assert found.ours["n1", 2].roles[MAGE] == "damage"
    assert found.members[MAGE] == Member(name="Stonewake", server="Hyjal", role="damage")


def test_a_raid_cooldown_has_its_presses_by_pull_with_what_each_gave(con: Connection) -> None:
    """The dome's effect has another id and is given by the zone it lays down."""
    our_night(con, pulls=3)
    named(con, (HYMN.ability_id, "Long Hymn"), (DOME.ability_id, "Grand Dome"), (77, "Grand Dome"))
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 10_000)
    casts(con, "n1", 1, MAGE, DOME.ability_id, 20_000)
    casts(con, "n1", 2, MAGE, DOME.ability_id, 30_000)
    put(con, "actors", actor(1, ZONE, "Grand Dome", report_code="n1"))
    put(con, "buff_bands", buff_band(1, ZONE, ROGUE, 77, 20_100, 28_100, report_code="n1"))

    found = drawn(con)

    assert found.raid == (
        Button(
            player=PRIEST, ability_id=1, name="Long Hymn", cooldown_seconds=120, is_raid=True,
            shown={1: (Shown(10_000, None),)},
        ),
        Button(
            player=MAGE, ability_id=2, name="Grand Dome", cooldown_seconds=240, is_raid=True,
            shown={1: (Shown(20_000, 8_100),), 2: (Shown(30_000, None),)},
        ),
    )
    assert found.our_presses == {
        ("n1", 1): (10_000, 20_000), ("n1", 2): (30_000,), ("n1", 3): (),
    }


@pytest.mark.parametrize(("source", "owner", "is_the_mage_s"), [
    (MAGE, None, True), (ZONE, MAGE, True), (PRIEST, None, False), (ZONE, PRIEST, False),
])
def test_an_effect_is_its_giver_s_and_a_pet_s_its_owner_s(
    con: Connection, source: int, owner: int | None, is_the_mage_s: bool
) -> None:
    our_night(con, pulls=1)
    named(con, (DOME.ability_id, "Grand Dome"))
    casts(con, "n1", 1, MAGE, DOME.ability_id, 20_000)
    if owner is not None:
        put(con, "actors", actor(1, ZONE, "Totem", "Pet", report_code="n1", pet_owner=owner))
    put(con, "buff_bands", buff_band(1, source, ROGUE, 2, 20_000, 28_000, report_code="n1"))

    [button] = drawn(con).raid

    assert button.shown[1] == (Shown(20_000, 8_000 if is_the_mage_s else None),)


def test_a_player_s_own_defensive_has_its_presses_and_its_effect(con: Connection) -> None:
    our_night(con, pulls=3)
    casts(con, "n1", 1, ROGUE, VEIL.ability_id, 5_000, 161_000)
    casts(con, "n1", 1, ROGUE, VEIL.ability_id, 90_000, kind="begincast")
    worn(con, 1, 55, "Pale Veil", 5_000, 11_000)
    worn(con, 2, VEIL.ability_id, "Pale Veil", 0, 4_000)
    # A mage has no such button, whatever the log holds.
    casts(con, "n1", 3, MAGE, VEIL.ability_id, 5_000)

    assert drawn(con).own == (
        Button(
            player=ROGUE, ability_id=5, name="Pale Veil", cooldown_seconds=60, is_raid=False,
            shown={1: (Shown(5_000, 6_000),), 2: (Shown(0, 4_000, is_before=True),)},
        ),
    )


def test_a_boss_s_spell_is_marked_where_it_starts_in_our_pulls_up_to_the_loss(
    con: Connection,
) -> None:
    our_night(con, pulls=2)
    their_kills(con, "k1", "k2", "k3")
    for code in ("n1", "k1"):
        named(con, (BOLT, "Bolt"), code=code)
    put(
        con, "enemy_casts",
        *(
            enemy_cast(1, seq, at_ms, BOLT, report_code="n1", event_type="begincast")
            for seq, at_ms in enumerate((3_000, 5_000, 40_000, 160_000))
        ),
        enemy_cast(2, 1, 3_000, BOLT, report_code="n1"),
        enemy_cast(1, 1, 3_000, BOLT, report_code="k1", event_type="begincast"),
    )

    assert drawn(con).casts == {1: {"Bolt": (3_000, 40_000)}}


def test_a_phase_opens_where_the_pull_reached_it(con: Connection) -> None:
    our_night(con, pulls=1)
    pull(con, "n1", 2, "Emberkin", reach_ms=90_000)

    # The first phase opens the pull, so it is no opening of its own.
    assert drawn(con).phases == {1: ((2, 100_000),), 2: ()}


def test_a_name_has_its_ids_and_each_id_its_art(con: Connection) -> None:
    our_night(con, pulls=1)
    named(con, (BOLT, "Bolt"), (OTHER_BOLT, "Bolt"))
    con.execute("UPDATE abilities SET icon = NULL WHERE ability_id = ?", [BOLT])

    found = drawn(con)

    assert found.spell_ids["Bolt"] == (BOLT, OTHER_BOLT)
    assert found.icons == {OTHER_BOLT: "spell_x.jpg"}


def test_the_last_night_alone_is_drawn(con: Connection) -> None:
    our_night(con, "n1", pulls=1, day=1)
    our_night(con, "n2", pulls=2, day=2)

    found = drawn(con, "n2")

    assert found.report_code == "n2"
    assert set(found.ours) == {("n2", 1), ("n2", 2)}
    assert set(found.our_presses) == {("n2", 1), ("n2", 2)}


def test_a_night_whose_pulls_have_no_length_has_no_timeline(con: Connection) -> None:
    pull(con, "n1", 1, "Emberkin", reach_ms=0)

    assert timeline(con) is None
````

Modify `tests/lab/test_cooldown_rows.py`:

````diff
diff --git a/tests/lab/test_cooldown_rows.py b/tests/lab/test_cooldown_rows.py
index bbb5f5c2..a9c76442 100644
--- a/tests/lab/test_cooldown_rows.py
+++ b/tests/lab/test_cooldown_rows.py
@@ -206,6 +206,20 @@ def test_the_kills_near_us_give_the_moments_and_no_one_in_them_is_named(con: Con
     }
 
 
+def test_the_kills_are_kept_with_their_presses_for_what_else_is_read_on_them(
+    con: Connection,
+) -> None:
+    our_night(con)
+    their_kills(con, "k1", "k2", "k3")
+
+    found = read(con)
+
+    assert [(each.key, [press.at_ms for press in each.presses]) for each in found.kill_pulls] == [
+        (("k1", 1), [50_000]), (("k2", 1), [50_000]), (("k3", 1), [50_000]),
+    ]
+    assert [each.key for each in found.pulls] == [("n1", 1), ("n1", 2)]
+
+
 def test_what_reduces_damage_is_counted_apart_for_the_kills_and_for_us(con: Connection) -> None:
     our_night(con)
     their_kills(con, "k1", "k2", "k3")
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_timeline_rows.py tests/lab/test_cooldown_rows.py -q --continue-on-collection-errors`
Expected: one error, `ModuleNotFoundError: No module named 'wowperf.lab.timeline_rows'`, and one test failed, `AttributeError: 'NightCooldowns' object has no attribute 'kill_pulls'`

- [ ] **Step 3: Write the reader**

Create `src/wowperf/lab/timeline_rows.py`:

````python
# ABOUTME: Reads what the damage timeline draws: hits by the second, presses, effects, enemy casts.
# ABOUTME: One night of ours and the kills near it; the players and the names are our own alone.

from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility, Defensives
from wowperf.lab.cooldown_moments import Pull
from wowperf.lab.cooldown_rows import PULLS, NightCooldowns
from wowperf.lab.database import Connection
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.night_measures import compared_scope
from wowperf.lab.timeline import Band, Sat, Shown, Struck, effects_of, turns_of

UNNAMED = "Source non nommée"
"""What the page calls a hit whose ability the log does not name."""


class Member(Frozen):
    """A player of the night, by what they were in the last pull they were in."""

    name: str
    server: str | None
    role: str | None


class Button(Frozen):
    """One button of one player, a raid cooldown or a defensive of their own: its spell, and what
    each pull shows of it, by fight id."""

    player: int
    ability_id: int
    name: str
    cooldown_seconds: float
    is_raid: bool
    shown: dict[int, tuple[Shown, ...]]


class TimelineRows(Frozen):
    """What the timeline is made of. `ours` and `kills` are the pulls by key, `phases` when each
    phase of each of our pulls opened, and `casts` the marks of each spell in each of them. The
    `icons` and the `spell_ids` of a name are the report's: several ids can share one name."""

    report_code: str
    ours: dict[PullKey, Sat]
    kills: dict[PullKey, Sat]
    struck: tuple[Struck, ...]
    kills_struck: tuple[Struck, ...]
    members: dict[int, Member]
    raid: tuple[Button, ...]
    own: tuple[Button, ...]
    our_presses: dict[PullKey, tuple[int, ...]]
    kill_presses: dict[PullKey, tuple[int, ...]]
    phases: dict[int, tuple[tuple[int, int], ...]]
    casts: dict[int, dict[str, tuple[int, ...]]]
    icons: dict[int, str]
    spell_ids: dict[str, tuple[int, ...]]


def _read_sats(
    con: Connection, scope: Sequence[object]
) -> tuple[dict[PullKey, Sat], dict[PullKey, Sat]]:
    """Our pulls and the kills, each with who was in it."""
    roles: dict[PullKey, dict[int, str | None]] = defaultdict(dict)
    for code, fight_id, player, role in con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id, p.role FROM players p "
        f"JOIN ({PULLS}) f ON f.report_code = p.report_code AND f.fight_id = p.fight_id",
        scope,
    ).fetchall():
        roles[code, fight_id][player] = role
    ours: dict[PullKey, Sat] = {}
    kills: dict[PullKey, Sat] = {}
    for code, fight_id, side, reach_ms in con.execute(
        f"SELECT report_code, fight_id, side, reach_ms FROM ({PULLS}) "
        "ORDER BY report_code, start_ms",
        scope,
    ).fetchall():
        key = (code, fight_id)
        (ours if side == "ours" else kills)[key] = Sat(reach_ms, roles.get(key, {}))
    return ours, kills


def _read_struck(con: Connection, scope: Sequence[object]) -> list[tuple[bool, Struck]]:
    """What each source took from each player, second by second, from each pull's start up to its
    loss, and whether the pull is ours."""
    rows = con.execute(
        "SELECT h.report_code, h.fight_id, f.side = 'ours', h.target_id, coalesce(a.name, ?), "
        "(h.ts - f.start_ms) // 1000, CAST(sum(h.amount + coalesce(h.absorbed, 0)) AS BIGINT), "
        "CAST(sum(CASE WHEN h.is_aoe THEN h.amount + coalesce(h.absorbed, 0) ELSE 0 END) "
        f"AS BIGINT) FROM damage_taken h JOIN ({PULLS}) f "
        "ON f.report_code = h.report_code AND f.fight_id = h.fight_id "
        "AND h.ts >= f.start_ms AND h.ts < f.cut_ms "
        "JOIN players p ON p.report_code = h.report_code AND p.fight_id = h.fight_id "
        "AND p.actor_id = h.target_id "
        "LEFT JOIN abilities a ON a.report_code = h.report_code AND a.ability_id = h.ability_id "
        "WHERE h.amount IS NOT NULL GROUP BY ALL ORDER BY ALL",
        [UNNAMED, *scope],
    ).fetchall()
    return [
        (is_ours, Struck((code, fight_id), player, source, second, amount, area))
        for code, fight_id, is_ours, player, source, second, amount, area in rows
    ]


def _read_members(con: Connection, scope: Sequence[object]) -> dict[int, Member]:
    return {
        actor: Member(name=name, server=server, role=role)
        for actor, name, server, role in con.execute(
            "SELECT p.actor_id, p.name, p.server, p.role FROM players p "
            f"JOIN ({PULLS}) f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
            "WHERE f.side = 'ours' ORDER BY f.start_ms, p.actor_id",
            scope,
        ).fetchall()
    }


def _read_bands(
    con: Connection, scope: Sequence[object], names: Collection[str]
) -> dict[tuple[int, str], list[Band]]:
    """The effects of the raid cooldowns in each of our pulls, by name. A pet's is its owner's."""
    found: dict[tuple[int, str], list[Band]] = defaultdict(list)
    for fight_id, name, *band in con.execute(
        "SELECT b.fight_id, a.name, b.start_ms - f.start_ms, b.end_ms - f.start_ms, "
        "b.ability_id, CASE WHEN p.actor_id IS NOT NULL THEN p.actor_id END "
        f"FROM buff_bands b JOIN ({PULLS}) f "
        "ON f.report_code = b.report_code AND f.fight_id = b.fight_id AND f.side = 'ours' "
        "JOIN abilities a ON a.report_code = b.report_code AND a.ability_id = b.ability_id "
        "LEFT JOIN actors x ON x.report_code = b.report_code AND x.fight_id = b.fight_id "
        "AND x.actor_id = b.source_id "
        "LEFT JOIN players p ON p.report_code = b.report_code AND p.fight_id = b.fight_id "
        "AND p.actor_id = coalesce(x.pet_owner, b.source_id) "
        "WHERE a.name IN (SELECT unnest(?)) ORDER BY ALL",
        [*scope, sorted(names)],
    ).fetchall():
        found[fight_id, name].append(Band(*band))
    return found


def _read_worn(
    con: Connection, scope: Sequence[object], ids: Collection[int], names: Collection[str]
) -> dict[tuple[int, int], list[tuple[str, Band]]]:
    """The effects of the players' own defensives, by pull and player, each with its name: the
    log's own table of what a player gave, which every pull of ours has."""
    found: dict[tuple[int, int], list[tuple[str, Band]]] = defaultdict(list)
    for fight_id, player, name, from_ms, to_ms, ability_id in con.execute(
        "SELECT u.fight_id, u.actor_id, u.name, u.start_ms - f.start_ms, u.end_ms - f.start_ms, "
        f"u.ability_id FROM auras u JOIN ({PULLS}) f "
        "ON f.report_code = u.report_code AND f.fight_id = u.fight_id AND f.side = 'ours' "
        "WHERE u.ability_id IN (SELECT unnest(?)) OR u.name IN (SELECT unnest(?)) ORDER BY ALL",
        [*scope, sorted(ids), sorted(names)],
    ).fetchall():
        found[fight_id, player].append((name, Band(from_ms, to_ms, ability_id, player)))
    return found


def _raid_buttons(
    pulls: Sequence[Pull], bands: Mapping[tuple[int, str], Sequence[Band]]
) -> tuple[Button, ...]:
    """The raid cooldowns our players pressed that night, the pulls each holds nothing in left
    out of its presses."""
    abilities: dict[tuple[int, int], CooldownAbility] = {}
    shown: dict[tuple[int, int], dict[int, tuple[Shown, ...]]] = defaultdict(dict)
    for pull in pulls:
        for player, held in pull.held.items():
            for ability in held:
                presses = [
                    press.at_ms for press in pull.presses
                    if (press.player, press.ability_id) == (player, ability.ability_id)
                ]
                found = effects_of(
                    presses, bands.get((pull.key[1], ability.name), ()), player,
                    ability.ability_id,
                )
                if found:
                    abilities[player, ability.ability_id] = ability
                    shown[player, ability.ability_id][pull.key[1]] = found
    return _buttons(abilities, shown, is_raid=True)


def _buttons(
    abilities: Mapping[tuple[int, int], CooldownAbility],
    shown: Mapping[tuple[int, int], dict[int, tuple[Shown, ...]]], *, is_raid: bool,
) -> tuple[Button, ...]:
    return tuple(
        Button(
            player=player, ability_id=ability_id, name=ability.name,
            cooldown_seconds=ability.cooldown_seconds, is_raid=is_raid,
            shown=shown[player, ability_id],
        )
        for (player, ability_id), ability in abilities.items()
    )


def _read_own_buttons(
    con: Connection, scope: Sequence[object], defensives: Defensives
) -> tuple[Button, ...]:
    """The defensives of their own our players pressed that night, by what each played in each
    pull."""
    listed = {each for _, found in defensives.entries for each in found}
    worn = _read_worn(
        con, scope, {each.ability_id for each in listed}, {each.name for each in listed}
    )
    presses: dict[tuple[int, int, int], list[int]] = defaultdict(list)
    for fight_id, player, ability_id, at_ms in con.execute(
        "SELECT c.fight_id, c.source_id, c.ability_id, c.ts - f.start_ms "
        f"FROM casts c JOIN ({PULLS}) f ON f.report_code = c.report_code "
        "AND f.fight_id = c.fight_id AND f.side = 'ours' AND c.ts < f.cut_ms "
        "WHERE c.event_type = 'cast' AND c.ability_id IN (SELECT unnest(?)) "
        "ORDER BY c.fight_id, c.ts, c.seq",
        [*scope, sorted(each.ability_id for each in listed)],
    ).fetchall():
        presses[fight_id, player, ability_id].append(at_ms)
    abilities: dict[tuple[int, int], CooldownAbility] = {}
    shown: dict[tuple[int, int], dict[int, tuple[Shown, ...]]] = defaultdict(dict)
    for fight_id, player, class_name, spec in con.execute(
        "SELECT p.fight_id, p.actor_id, p.class_name, p.spec FROM players p "
        f"JOIN ({PULLS}) f ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' ORDER BY f.start_ms, p.actor_id",
        scope,
    ).fetchall():
        for ability in defensives.for_spec(class_name or "", spec or ""):
            bands = [
                band for name, band in worn.get((fight_id, player), ())
                if name == ability.name or band.ability_id == ability.ability_id
            ]
            found = effects_of(
                presses.get((fight_id, player, ability.ability_id), ()), bands, player,
                ability.ability_id,
            )
            if found:
                abilities[player, ability.ability_id] = ability
                shown[player, ability.ability_id][fight_id] = found
    return _buttons(abilities, shown, is_raid=False)


def _read_casts(
    con: Connection, scope: Sequence[object]
) -> dict[int, dict[str, tuple[int, ...]]]:
    """The marks of each spell an enemy starts to cast, in each of our pulls up to its loss."""
    starts: dict[int, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for fight_id, name, at_ms in con.execute(
        "SELECT c.fight_id, a.name, c.ts - f.start_ms "
        f"FROM enemy_casts c JOIN ({PULLS}) f ON f.report_code = c.report_code "
        "AND f.fight_id = c.fight_id AND f.side = 'ours' AND c.ts < f.cut_ms "
        "JOIN abilities a ON a.report_code = c.report_code AND a.ability_id = c.ability_id "
        "WHERE c.event_type = 'begincast' AND a.name IS NOT NULL ORDER BY c.fight_id, c.ts",
        scope,
    ).fetchall():
        starts[fight_id][name].append(at_ms)
    return {
        fight_id: {name: tuple(turns_of(each)) for name, each in by_name.items()}
        for fight_id, by_name in starts.items()
    }


def read_timeline(
    con: Connection, measures: NightMeasures, cooldowns: NightCooldowns, defensives: Defensives
) -> TimelineRows | None:
    """The last night of `measures` beside the same kills as its raid cooldowns, `cooldowns`,
    which holds the presses of both. None where no pull of ours has a length."""
    night = cooldowns.night.report_code
    scope = compared_scope(
        measures.encounter_id, measures.difficulty, [night],
        [pull.key for pull in cooldowns.kill_pulls],
    )
    ours, kills = _read_sats(con, scope)
    if not any(sat.reach_ms > 0 for sat in ours.values()):
        return None
    pulls = [pull for pull in cooldowns.pulls if pull.key[0] == night]
    struck = _read_struck(con, scope)
    icons: dict[int, str] = {}
    spell_ids: dict[str, list[int]] = defaultdict(list)
    for name, ability_id, icon in con.execute(
        "SELECT name, ability_id, icon FROM abilities "
        "WHERE report_code = ? AND name IS NOT NULL ORDER BY name, ability_id",
        [night],
    ).fetchall():
        spell_ids[name].append(ability_id)
        if icon:
            icons[ability_id] = icon
    return TimelineRows(
        report_code=night, ours=ours, kills=kills,
        struck=tuple(hit for is_ours, hit in struck if is_ours),
        kills_struck=tuple(hit for is_ours, hit in struck if not is_ours),
        members=_read_members(con, scope),
        raid=_raid_buttons(
            pulls, _read_bands(con, scope, {
                ability.name for pull in pulls for held in pull.held.values() for ability in held
            }),
        ),
        own=_read_own_buttons(con, scope, defensives),
        our_presses={pull.key: tuple(press.at_ms for press in pull.presses) for pull in pulls},
        kill_presses={
            pull.key: tuple(press.at_ms for press in pull.presses)
            for pull in cooldowns.kill_pulls
        },
        phases={
            pull.key[1]: tuple(
                (stage.phase_id, stretch.opened_ms)
                for stage, stretch in pull.stretches.items()
                if stage.phase_id is not None and stretch.opened_ms > 0
            )
            for pull in pulls
        },
        casts=_read_casts(con, scope),
        icons=icons, spell_ids={name: tuple(ids) for name, ids in spell_ids.items()},
    )
````

Modify `src/wowperf/lab/cooldown_rows.py`:

````diff
diff --git a/src/wowperf/lab/cooldown_rows.py b/src/wowperf/lab/cooldown_rows.py
index c41c6956..a3fb490a 100644
--- a/src/wowperf/lab/cooldown_rows.py
+++ b/src/wowperf/lab/cooldown_rows.py
@@ -38,9 +38,10 @@ PULLS = (
 
 class NightCooldowns(Frozen):
     """The raid's cooldowns on one night of ours. `kills` counts the kills near it, and `pulls`
-    are ours on every night compared, for what else is read on them. `names` and
-    `cooldowns` are what the project lists for each cooldown, one base cooldown for each it has in
-    the specialisations that hold it, and `icons` its art, where the log gives one."""
+    are ours on every night compared, for what else is read on them, as `kill_pulls` are the kills.
+    `names` and `cooldowns` are what the project lists for each cooldown, one base cooldown for
+    each it has in the specialisations that hold it, and `icons` its art, where the log gives
+    one."""
 
     night: Night
     kills: int
@@ -51,6 +52,7 @@ class NightCooldowns(Frozen):
     reduces: frozenset[int]
     icons: dict[int, str]
     pulls: tuple[Pull, ...]
+    kill_pulls: tuple[Pull, ...] = ()
 
 
 def _read_held(
@@ -203,6 +205,7 @@ def read_cooldowns(
         names=names,
         cooldowns={ability_id: tuple(sorted(each)) for ability_id, each in cooldowns.items()},
         reduces=listed.reduces, icons=_read_icons(con, names), pulls=tuple(ours),
+        kill_pulls=tuple(kills),
     )
 
 
````

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_timeline_rows.py tests/lab/test_cooldown_rows.py -q`
Expected: 29 passed. Then the check every task runs.

- [ ] **Step 5: Commit**

Add the four files by name, then commit with the subject `Read a night's hits, presses and effects for its timeline`.

---

### Task 3: The shapes of the timeline

Figures into SVG paths and places, pure (design §4 and §7). An area is stepped, a second wide, and never smoothed: a
smoothed one put two blows five seconds apart in one (§3).

**Files:**
- Create: `src/wowperf/lab/timeline_draw.py`
- Test (create): `tests/lab/test_timeline_draw.py`

**Interfaces:**
- Consumes: nothing of the lab
- Produces: `UNIT`, `NAME_HEIGHT`, `place(second, seconds) -> str`, `scale_of(top) -> tuple[float, tuple[int, ...]]`, `area(values, base, height) -> str`, `flat(values, height) -> str`, `line(values, pulls) -> str`, `Placed(is_flipped, row)`, `stack(moments, seconds) -> list[Placed]`, `rows_height(placed) -> int`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_timeline_draw.py`:

````python
# ABOUTME: The damage timeline's shapes: stepped areas, lines, the scale and the rows of names.
# ABOUTME: Each path is written out in the test, so that a step moved by a second shows.

import pytest

from wowperf.lab.timeline_draw import (
    NAME_HEIGHT,
    Placed,
    area,
    flat,
    line,
    place,
    rows_height,
    scale_of,
    stack,
)


def test_a_moment_is_placed_in_percent_of_the_axis() -> None:
    assert place(30, 120) == "25.000"


def test_an_area_is_a_step_a_second_standing_on_what_is_under_it() -> None:
    assert area([0, 2_000, 3_000, 0], [0, 1_000, 5_000, 0], 10_000) == (
        "M1 1V3H2V8H3V5H2V1H1z"
    )


def test_each_stretch_of_an_area_is_closed_apart() -> None:
    assert area([1_000, 0, 1_000], [0, 0, 0], 1_000) == "M0 0V1H1V0H0zM2 0V1H3V0H2z"


def test_an_area_alone_stands_on_the_ground() -> None:
    assert flat([0, 2_000, 3_000, 0, 1_000], 10_000) == "M1 0V2H2V3H3V0zM4 0V1H5V0z"


def test_what_is_under_a_pixel_tall_is_left_out() -> None:
    assert flat([999], 400_000) == area([999], [0], 400_000) == ""
    assert flat([1_000], 400_000) == area([1_000], [0], 400_000).replace("V0H0z", "V0z")


def test_a_line_stops_where_too_few_pulls_make_a_mean() -> None:
    assert line([1_000, 3_000, 9_000], [3, 3, 0]) == "M0 1H1L1 3H2"
    assert line([1_000], [0]) == ""


@pytest.mark.parametrize(("top", "steps"), [
    (0, (0,)), (30_000, (0, 10_000, 20_000, 30_000)), (180_000, (0, 50_000, 100_000, 150_000)),
    (200_000, (0, 50_000, 100_000, 150_000, 200_000)),
    (10_000_000, (0, 2_500_000, 5_000_000, 7_500_000, 10_000_000)),
    (30_000_000, (0, 10_000_000, 20_000_000, 30_000_000)),
    (90_000_000, (0, 25_000_000, 50_000_000, 75_000_000)),
])
def test_the_scale_has_four_round_lines_at_most(top: float, steps: tuple[int, ...]) -> None:
    height, found = scale_of(top)

    assert height >= top
    assert found == steps


def test_a_name_goes_on_the_first_row_where_it_fits() -> None:
    # Over 850 s, a second is a pixel wide: "Bolt" and its edges take 44 of them.
    found = stack([(0, "Bolt"), (20, "Bolt"), (45, "Bolt")], 850)

    assert found == [Placed(False, 0), Placed(False, 1), Placed(False, 0)]
    assert rows_height(found) == 2 * NAME_HEIGHT
    assert rows_height([]) == NAME_HEIGHT


def test_a_name_with_no_room_on_its_right_goes_on_its_left() -> None:
    assert stack([(840, "Bolt")], 850) == [Placed(True, 0)]
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_timeline_draw.py -q`
Expected: one error, `ModuleNotFoundError: No module named 'wowperf.lab.timeline_draw'`

- [ ] **Step 3: Write the shapes**

Create `src/wowperf/lab/timeline_draw.py`:

````python
# ABOUTME: The damage timeline's shapes: stepped areas, the kills' line, the scale, the names' rows.
# ABOUTME: Pure geometry: seconds and damage in, SVG paths and percentages out.

from collections.abc import Sequence
from itertools import count
from typing import NamedTuple

UNIT = 1_000
"""An area is drawn in thousands of damage a second, whole: finer is under a pixel."""

STEPS = (10_000, 20_000, 25_000, 50_000)
"""What one line of the scale can be worth, times any power of ten."""

LINES = 4
"""How many lines the scale has at most, the ground apart."""

HEADROOM = 1.04
"""How far the drawing goes above its highest second."""

FINEST = 400
"""A second under this part of the drawing's height is left out: it is under a pixel tall."""

LANE_PIXELS = 850
"""How wide a row's band is on a desktop screen, the whole fight shown."""

LETTER_PIXELS = 6.8
"""How wide a letter of a name is there, at most."""

EDGE_PIXELS = 16
"""And what is left on either side of a name."""

NAME_HEIGHT = 18
"""How tall a row of names is, in pixels."""


def place(second: float, seconds: int) -> str:
    """A moment, in percent of the axis."""
    return f"{100 * second / seconds:.3f}"


def scale_of(top: float) -> tuple[float, tuple[int, ...]]:
    """The height of a drawing whose highest second is `top`, and the lines of its scale."""
    step = next(
        each * 10 ** power for power in count() for each in STEPS
        if top <= each * 10 ** power * LINES
    )
    height = max(top, 1.0) * HEADROOM
    return height, tuple(range(0, int(height) + 1, step))


def area(values: Sequence[float], base: Sequence[float], height: float) -> str:
    """The stepped area of one source, a second wide each step, standing on `base`."""
    least = height / FINEST
    path = []
    start = 0
    while start < len(values):
        if values[start] < least:
            start += 1
            continue
        end = start
        while end < len(values) and values[end] >= least:
            end += 1
        grounds = [round(each / UNIT) for each in base[start:end]]
        tops = [
            round((low + each) / UNIT)
            for low, each in zip(base[start:end], values[start:end], strict=True)
        ]
        up = "".join(f"V{top}H{start + at + 1}" for at, top in enumerate(tops))
        down = "".join(f"V{grounds[at]}H{start + at}" for at in reversed(range(end - start)))
        path.append(f"M{start} {grounds[0]}{up}{down}z")
        start = end
    return "".join(path)


def flat(values: Sequence[float], height: float) -> str:
    """The stepped area of a series alone, standing on the ground, written shorter for it."""
    least = height / FINEST
    path = []
    is_down = True
    for second, value in enumerate(values):
        if value < least:
            if not is_down:
                path.append("V0z")
            is_down = True
            continue
        if is_down:
            path.append(f"M{second} 0")
        path.append(f"V{round(value / UNIT)}H{second + 1}")
        is_down = False
    return "".join(path) + ("" if is_down else "V0z")


def line(values: Sequence[float], pulls: Sequence[int]) -> str:
    """The stepped line of a mean, as far as enough pulls make one."""
    path = []
    for second, (value, there) in enumerate(zip(values, pulls, strict=True)):
        if not there:
            break
        path.append(f"{'L' if second else 'M'}{second} {round(value / UNIT)}H{second + 1}")
    return "".join(path)


class Placed(NamedTuple):
    """Where a name goes: its side of the moment, and its row."""

    is_flipped: bool
    row: int


def stack(moments: Sequence[tuple[float, str]], seconds: int) -> list[Placed]:
    """The row of each name, in the order given, which is time's: the first where it fits after
    those before it. A name with no room on the right of its moment goes on its left."""
    ends: list[float] = []
    found = []
    for at, name in moments:
        wide = (len(name) * LETTER_PIXELS + EDGE_PIXELS) * seconds / LANE_PIXELS
        is_flipped = at + wide > seconds
        low = at - wide if is_flipped else at
        row = next((index for index, end in enumerate(ends) if end <= low), len(ends))
        ends[row:row + 1] = [low + wide]
        found.append(Placed(is_flipped, row))
    return found


def rows_height(placed: Sequence[Placed]) -> int:
    return NAME_HEIGHT * (max((each.row for each in placed), default=0) + 1)
````

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_timeline_draw.py -q`
Expected: 15 passed. Then the check every task runs.

- [ ] **Step 5: Commit**

Add the two files by name, then commit with the subject `Draw a series by the second, and names that do not overlap`.

---

### Task 4: The view

Every text, place and panel of the section (design §4 to §7). The template will decide nothing.

**Files:**
- Create: `src/wowperf/lab/timeline_view.py`, `src/wowperf/lab/timeline_model.py`
- Modify: `src/wowperf/lab/cards.py`
- Test (create): `tests/lab/timeline_nights.py`, `tests/lab/test_timeline_model.py`

**Interfaces:**
- Consumes: Tasks 1 to 3; `NightPage` and `DeathFacts` of `night_model.py`; `phase_name` of `cooldown_moments.py`; `Glossary.spell(ability_id) -> str | None`; `CdnIcons.url(ability_id) -> str | None`
- Produces:
  - `card_key(attempt: int, order: int) -> str` in `cards.py`
  - the shapes of `timeline_view.py`, `TimelineView` first
  - `TIMELINE_RULES`, with `blow_times`, `join_seconds`, `cast_apart_seconds`, `least_pulls`, `spent_seconds`, `least_span`
  - `build_timeline(rows: TimelineRows | None, page: NightPage, deaths: Sequence[DeathFacts], reduces: frozenset[int], phases: Mapping[int, str], spells: Glossary = NO_GLOSSARY, buttons: Glossary = NO_GLOSSARY) -> TimelineView | None`
  - for the tests, in `timeline_nights.py`: `LISTED`, `timeline_rows()`, `only()`, `timeline_of()`, `pane()`, `chart()`, `panel()`

- [ ] **Step 1: Write the tests**

Create `tests/lab/timeline_nights.py`:

````python
# ABOUTME: Nights of a damage timeline, built by hand for the tests of its view and of its page.
# ABOUTME: Four pulls of 40 s at most, three kills, and a player for every role and for none.

from collections.abc import Mapping, Sequence
from typing import Any

from tests.lab.test_night_model import death_facts, night_rows, pull_facts
from wowperf.lab.falls import LabKind
from wowperf.lab.glossary import Glossary
from wowperf.lab.night_model import NightRows, build_night_page
from wowperf.lab.timeline import Sat, Shown, Struck
from wowperf.lab.timeline_model import build_timeline
from wowperf.lab.timeline_rows import Button, Member, TimelineRows
from wowperf.lab.timeline_view import Chart, Pane, Panel, TimelineView

TANK, HEALER, MAGE, NAMESAKE = 11, 12, 13, 14
ROLES: dict[int, str | None] = {TANK: "tank", HEALER: "healer", MAGE: "damage", NAMESAKE: None}
MEMBERS = {
    TANK: Member(name="Stonewake", server="Hyjal", role="tank"),
    HEALER: Member(name="Bríala", server="Hyjal", role="healer"),
    MAGE: Member(name="Emberkin", server="Hyjal", role="damage"),
    NAMESAKE: Member(name="Emberkin", server="Ysondre", role=None),
}
HYMN, DOME, VEIL = 3, 2, 5
REDUCES = frozenset({DOME})
PHASES = {1: "P1", 2: "P2"}
SPELLS = Glossary(reviewed="28/12/2026", spells={900: "Frappe tout le raid."})
BUTTONS = Glossary(spells={HYMN: "Tu soignes tout le raid."})

DEATHS = [
    death_facts(1, 1, 20, player="Emberkin", ability="Blast", ability_id=900),
    death_facts(1, 2, 20, player="Stonewake", ability=None),
    death_facts(1, 3, 39, LabKind.FALL, player="Bríala", ability=None, is_loss=True),
    death_facts(3, 1, 21, player="Emberkin", ability="Blast", ability_id=900),
]
"""Two of the first pull fall at one instant, and the third is lost to a fall."""

LISTED = night_rows(
    pulls=[
        pull_facts(1, start_s=1_000, length_s=45, counted=3, lost_s=40),
        pull_facts(3, start_s=2_000, length_s=40, counted=1, kill=True),
        pull_facts(4, start_s=3_000, length_s=40),
        pull_facts(5, start_s=4_000, length_s=2),
    ],
    deaths=DEATHS,
)
"""The night's own rows. The log skips pull 2, so the page's numbers are not the log's."""


def calm(key: tuple[str, int], seconds: int, blast: int) -> list[Struck]:
    """A pull where vapours burn everyone at every second, a tank is struck now and then, and a
    blast strikes the raid at 20 s and at 23 s."""
    found = [
        Struck(key, who, "Vapors", second, 10_000, 10_000)
        for second in range(seconds) for who in ROLES
    ]
    found += [Struck(key, TANK, "Melee", second, 90_000, 0) for second in range(0, seconds, 2)]
    return found + [
        Struck(key, who, "Blast", second, blast, blast)
        for second in (20, 23) if second < seconds for who in ROLES
    ]


def timeline_rows(kills: int = 3, **changes: Any) -> TimelineRows:
    ours = {
        ("n1", 1): Sat(40_000, ROLES), ("n1", 3): Sat(40_000, ROLES),
        ("n1", 4): Sat(40_000, {who: ROLES[who] for who in (TANK, HEALER, NAMESAKE)}),
        ("n1", 5): Sat(1_500, ROLES),
    }
    theirs = {
        (f"k{n}", 1): Sat(60_000, {21: "tank", 22: "healer", 23: "damage", 24: "damage"})
        for n in range(1, kills + 1)
    }
    return TimelineRows(**{
        "report_code": "n1", "ours": ours, "kills": theirs,
        "struck": tuple(
            hit for key, sat in ours.items() for hit in calm(key, sat.reach_ms // 1_000, 200_000)
            if hit.player in sat.roles
        ),
        "kills_struck": tuple(
            Struck(key, who + 10, source, second, amount, area)
            for key in theirs
            for _, who, source, second, amount, area in calm(key, 40, 100_000)
        ),
        "members": MEMBERS,
        "raid": (
            button(HEALER, HYMN, "Long Hymn", {1: [Shown(10_000, None), Shown(38_000, 8_000)]}),
            button(MAGE, DOME, "Grand Dome", {1: [Shown(5_000, 8_000)], 3: [Shown(6_000, 8_000)]}),
        ),
        "own": (
            button(MAGE, VEIL, "Pale Veil", {1: [Shown(0, 6_000, is_before=True)]}, is_raid=False),
        ),
        "our_presses": {("n1", 1): (5_000, 10_000, 38_000), ("n1", 3): (6_000,)},
        "kill_presses": {key: (21_000,) for key in theirs},
        "phases": {1: ((2, 30_000),), 3: ((2, 31_000),), 4: ((2, 32_000),), 5: ()},
        "casts": {
            1: {"Blast": (18_000,), "Rare": (1_000,)}, 3: {"Blast": (19_000,)},
            4: {"Blast": (18_000,)},
        },
        "icons": {900: "spell_x.jpg", HYMN: "spell_y.jpg"},
        "spell_ids": {"Blast": (901, 900), "Vapors": (902,), "Melee": (1,)},
        **changes,
    })


def only(rows: TimelineRows, *fights: int) -> TimelineRows:
    """The same night with these pulls alone, their hits and their presses."""
    raid = [
        each.model_copy(update={
            "shown": {pull: shown for pull, shown in each.shown.items() if pull in fights},
        })
        for each in rows.raid
    ]
    return rows.model_copy(update={
        "raid": tuple(each for each in raid if each.shown),
        "ours": {key: sat for key, sat in rows.ours.items() if key[1] in fights},
        "struck": tuple(hit for hit in rows.struck if hit.pull[1] in fights),
    })


def button(
    player: int, ability_id: int, name: str, shown: Mapping[int, Sequence[Shown]], *,
    is_raid: bool = True,
) -> Button:
    return Button(
        player=player, ability_id=ability_id, name=name, cooldown_seconds=90, is_raid=is_raid,
        shown={pull: tuple(each) for pull, each in shown.items()},
    )


def timeline_of(
    rows: TimelineRows | None = None, listed: NightRows = LISTED
) -> TimelineView:
    found = build_timeline(
        timeline_rows() if rows is None else rows, build_night_page(listed), listed.deaths,
        REDUCES, PHASES, SPELLS, BUTTONS,
    )
    assert found is not None
    return found


def pane(view: TimelineView, key: str) -> Pane:
    [found] = [each for each in view.panes if each.key == key]
    return found


def chart(view: TimelineView, key: str, scope: str) -> Chart:
    [found] = [each for each in pane(view, key).charts if each.scope == scope]
    return found


def panel(view: TimelineView, tip_id: str) -> Panel:
    [found] = [each for each in view.panels if each.tip_id == tip_id]
    return found
````

Create `tests/lab/test_timeline_model.py`:

````python
# ABOUTME: The damage timeline's view: its panes, charts, rows, choices, zooms and panels.
# ABOUTME: A night made by hand in, a frozen view out; every figure is worked out in the test.

import pytest

from tests.lab.test_night_model import death_facts, night_rows, pull_facts
from tests.lab.timeline_nights import (
    HEALER,
    HYMN,
    LISTED,
    MAGE,
    NAMESAKE,
    TANK,
    chart,
    only,
    pane,
    panel,
    timeline_of,
    timeline_rows,
)
from wowperf.lab.night_model import build_night_page
from wowperf.lab.timeline import Shown, Struck
from wowperf.lab.timeline_model import build_timeline
from wowperf.lab.timeline_view import ButtonRow, Zoom

VIEW = timeline_of()
ALONE = timeline_of(timeline_rows(kills=0))


def rows_of(key: str) -> list[ButtonRow]:
    return [*pane(VIEW, key).reducing, *pane(VIEW, key).healing]


def test_the_views_are_the_night_then_its_pulls_the_longest_first() -> None:
    assert [(each.key, each.label) for each in VIEW.choices] == [
        ("nuit", "Toute la soirée (4 pulls)"), ("f1", "Pull 1, perdu à 0:40"),
        ("f3", "Pull 2, kill à 0:40"), ("f4", "Pull 3, fini à 0:40"),
        ("f5", "Pull 4, fini à 0:02"),
    ]
    assert [each.key for each in VIEW.panes] == ["nuit", "f1", "f3", "f4", "f5"]
    assert [each.end for each in VIEW.panes] == [None, "100.000", "100.000", "100.000", "3.750"]


def test_the_players_are_listed_by_role_and_two_of_one_name_by_their_server() -> None:
    assert [
        (group.label, [(each.key, each.label) for each in group.options]) for group in VIEW.who[1:]
    ] == [
        ("Tanks", [("p11", "Stonewake")]), ("Soigneurs", [("p12", "Bríala")]),
        ("Joueurs de dégâts", [("p13", "Emberkin (Hyjal)")]),
        ("Rôle inconnu", [("p14", "Emberkin (Ysondre)")]),
    ]
    assert [each.key for each in VIEW.who[0].options] == ["raid", "st", "tank", "heal", "dps"]
    assert [
        each.key for group in VIEW.who for each in group.options if each.is_tank
    ] == ["tank", "p11"]
    assert {each.is_group for each in VIEW.who[0].options} == {True}


def test_the_sources_are_two_families_then_each_under_its_own() -> None:
    assert [
        (group.label, [each.label for each in group.options]) for group in VIEW.sources
    ] == [
        ("Familles", ["Tous les coups de zone", "Tous les coups ciblés"]),
        ("Coups de zone", ["Vapors", "Blast"]), ("Coups ciblés", ["Melee"]),
    ]


def test_the_legend_mutes_what_is_there_all_the_time_and_has_the_tanks_apart() -> None:
    assert [(each.name, each.tone, each.is_tank) for each in VIEW.chips] == [
        ("Vapors", 0, False), ("Blast", 1, False),
        ("Vapors", 0, True), ("Blast", 1, True), ("Melee", 2, True),
    ]


def test_a_source_s_panel_says_its_kind_its_share_and_its_sentence() -> None:
    [blast] = [each for each in VIEW.chips if each.name == "Blast" and not each.is_tank]
    found = panel(VIEW, blast.tip_id)

    # 22 blasts of 200 000 in all; 444 seconds of a player at 10 000; 61 strikes of 90 000.
    assert found.title == "Blast"
    assert found.lines == (
        "Coup de zone, 30,7 % des dégâts subis par le raid cette soirée", "Frappe tout le raid.",
    )
    assert found.icon is not None and found.icon.endswith("spell_x.jpg")


def test_a_plain_strike_has_the_sentence_every_boss_shares() -> None:
    [melee] = [each for each in VIEW.chips if each.name == "Melee"]

    assert panel(VIEW, melee.tip_id).lines[1:] == (
        "Les coups de base d'un monstre, au corps à corps.",
    )


def test_what_a_player_does_to_themselves_has_the_sentence_of_their_spell() -> None:
    rows = timeline_rows()
    view = timeline_of(rows.model_copy(update={"spell_ids": {**rows.spell_ids, "Vapors": (HYMN,)}}))
    [vapors] = [each for each in view.chips if each.name == "Vapors" and not each.is_tank]

    assert panel(view, vapors.tip_id).lines[1:] == ("Tu soignes tout le raid.",)


def test_a_blow_is_named_at_its_first_second_and_each_of_its_seconds_marked() -> None:
    assert [(each.text, each.side) for each in VIEW.blows.names] == [("Blast", "50.000")]
    assert VIEW.blow_marks == ("50.000", "57.500")
    assert panel(VIEW, VIEW.blows.names[0].tip_id).lines == (
        "Frappe à 0:20", "Frappe tout le raid.",
    )


def test_with_no_kill_the_blows_are_read_on_our_own_pulls() -> None:
    assert ALONE.kills == 0
    assert ALONE.blow_marks == VIEW.blow_marks
    assert ALONE.kill_lines == ()
    assert {each.kills for one in ALONE.panes for each in one.charts} == {None}
    assert [each.is_ours for each in pane(ALONE, "nuit").spent] == [True]
    assert not [each for each in ALONE.panels if any("kills" in line for line in each.lines)]


def test_the_zoom_has_the_fight_each_group_of_blows_and_each_phase_after_the_first() -> None:
    assert VIEW.zooms == (
        Zoom(from_second=0, to_second=40, label="Tout le combat"),
        Zoom(from_second=2, to_second=37, label="0:20 Blast"),
        Zoom(from_second=29, to_second=40, label="P2 en entier"),
    )


def test_a_phase_fewer_than_three_pulls_reached_has_no_button() -> None:
    view = timeline_of(timeline_rows(phases={1: ((2, 30_000),), 3: ((2, 31_000),)}))

    assert [each.label for each in view.zooms] == ["Tout le combat", "0:20 Blast"]
    assert pane(view, "nuit").openings == ()
    assert pane(view, "f1").openings == ("75.000",)


def test_two_groups_of_blows_close_together_share_a_button() -> None:
    rows = timeline_rows(kills=0)
    more = tuple(
        Struck(key, HEALER, "Coil", 30, 900_000, 0) for key in rows.ours if key != ("n1", 5)
    )
    view = timeline_of(rows.model_copy(update={"struck": (*rows.struck, *more)}))

    assert [each.text for each in view.blows.names] == ["Blast", "Coil"]
    assert view.zooms[1] == Zoom(from_second=2, to_second=40, label="0:20 Blast et suite")


def test_the_zoom_on_a_blow_near_the_pull_starts_with_it() -> None:
    rows = timeline_rows(kills=0)
    early = tuple(
        Struck(key, HEALER, "Coil", 5, 900_000, 0) for key in rows.ours if key != ("n1", 5)
    )
    view = timeline_of(rows.model_copy(update={"struck": (*rows.struck, *early)}))

    assert view.zooms[1] == Zoom(from_second=0, to_second=19, label="0:05 Coil")


def test_a_second_s_panel_says_our_mean_the_kills_and_what_makes_it() -> None:
    [strip] = [each for each in chart(VIEW, "nuit", "st").strips if each.second == 20]
    found = panel(VIEW, strip.tip_id)

    # A healer and the player with no role in three pulls, the mage in two: 8 blasts and as many
    # vapours over 3. In a kill, three players take 100 000 and 10 000 each.
    assert found.title == "0:20, Raid sans les tanks"
    assert found.lines == (
        "Nous, en moyenne : 560,0 k/s", "Kills proches : 330,0 k/s", "Blast : 533,3 k/s",
        "Vapors : 26,7 k/s", "3 pulls encore en jeu",
    )


def test_a_player_stands_beside_one_player_of_their_role_in_the_kills() -> None:
    """The kills' two damage dealers take 220 000 between them at 20 s."""
    healer = chart(VIEW, "nuit", f"p{HEALER}")
    mage = chart(VIEW, "f1", f"p{MAGE}")

    assert healer.kills is not None and mage.kills is not None
    assert (healer.kills.scope, healer.kills.scale) == ("heal", "1.00000")
    assert (mage.kills.scope, mage.kills.scale) == ("dps", "0.50000")
    [strip] = [each for each in healer.strips if each.second == 20]
    assert panel(VIEW, strip.tip_id).lines[1] == (
        "Un joueur de ce rôle, chez les kills proches : 110,0 k/s"
    )
    # Vapours alone at the first second: 20 000 for the two of them.
    first = chart(VIEW, "nuit", f"p{MAGE}").strips[0]
    assert panel(VIEW, first.tip_id).lines[1] == (
        "Un joueur de ce rôle, chez les kills proches : 10,0 k/s"
    )


def test_a_player_whose_role_is_unknown_has_no_line_of_the_kills() -> None:
    assert chart(VIEW, "f1", f"p{NAMESAKE}").kills is None


def test_a_night_s_mean_over_too_few_pulls_says_so() -> None:
    view = timeline_of(only(timeline_rows(), 1, 3, 4))

    assert chart(view, "nuit", f"p{HEALER}").said is None
    assert chart(view, "nuit", f"p{MAGE}").said == (
        "Pas de moyenne sur moins de 3 pulls : choisis un pull dans « Vue »."
    )


def test_a_player_who_was_not_in_the_pull_or_was_never_hit_says_so() -> None:
    rows = timeline_rows()
    spared = rows.model_copy(update={
        "struck": tuple(hit for hit in rows.struck if hit.player != HEALER),
    })

    assert chart(VIEW, "f4", f"p{MAGE}").said == "Pas dans ce pull."
    assert chart(VIEW, "f4", "dps").said == "Pas dans ce pull."
    assert chart(timeline_of(spared), "f1", f"p{HEALER}").said == "Aucun dégât subi."


def test_a_pull_shorter_than_a_blow_is_drawn_with_the_second_its_loss_cuts() -> None:
    short = chart(VIEW, "f5", "raid")

    assert [each.second for each in short.strips] == [0, 1]
    assert short.areas
    assert pane(VIEW, "f5").deaths is None


def test_every_pull_shares_the_height_of_a_group_and_a_player_has_their_own() -> None:
    heights = {chart(VIEW, key, "st").height for key in ("f1", "f3", "f4", "f5")}

    # The first pull at 20 s: three players at 210 000, and four percent above.
    assert heights == {655}
    assert chart(VIEW, "f1", f"p{HEALER}").height == 218


def test_a_scope_s_areas_are_its_sources_in_their_colours_then_the_others() -> None:
    rows = timeline_rows()
    small = tuple(Struck(("n1", 1), MAGE, f"Small {n}", 5, 5_000 - n, 0) for n in range(7))
    view = timeline_of(rows.model_copy(update={"struck": (*rows.struck, *small)}))

    raid = chart(view, "f1", "st")
    assert [each.tone for each in raid.areas] == [0, 1, 2, 3, 4, 5, 6, None]
    assert panel(view, raid.areas[-1].tip_id).title == "Autres sources"
    assert [each.tone for each in chart(VIEW, "f1", "st").areas] == [0, 1]
    assert [each.tone for each in chart(VIEW, "f1", f"p{TANK}").areas] == [0, 1, 2]


def test_each_source_and_each_family_is_drawn_alone_too() -> None:
    keys = {each.label: each.key for group in VIEW.sources for each in group.options}

    assert [each.key for each in chart(VIEW, "f1", "raid").alone] == [
        keys["Melee"], keys["Vapors"], keys["Blast"], "zone", "cible",
    ]
    assert {each.key for each in VIEW.kill_lines if each.key.startswith("st-")} == {
        f"st-{keys['Blast']}", f"st-{keys['Vapors']}", "st-zone",
    }


def test_the_panels_of_the_seconds_are_the_raid_s_in_a_pull_and_everyone_s_over_the_night() -> None:
    """Those of each player in each pull would double the page."""
    assert [each.scope for each in pane(VIEW, "f1").charts if each.strips] == ["raid", "st"]
    assert [each.scope for each in pane(VIEW, "nuit").charts if each.strips] == [
        "raid", "st", "tank", "heal", "dps", "p11", "p12", "p13", "p14",
    ]


def test_two_deaths_at_one_instant_lead_each_to_its_own_card() -> None:
    names = pane(VIEW, "f1").deaths
    assert names is not None

    assert [(each.text, each.href, each.scope) for each in names.names] == [
        ("Emberkin", "#mort-1-1", "p13"), ("Stonewake", "#mort-1-2", "p11"),
        ("Bríala (perte)", "#mort-1-3", "p12"),
    ]
    assert panel(VIEW, names.names[0].tip_id).lines == (
        "Mort à 0:20", "Blast", "Un clic ouvre sa fiche",
    )
    assert panel(VIEW, names.names[1].tip_id).lines[1] == "Capacité non nommée"
    assert panel(VIEW, names.names[2].tip_id).lines[1:3] == ("Chute", "Le pull est perdu ici")


def test_a_death_leads_by_the_page_s_number_of_the_pull_not_the_log_s() -> None:
    names = pane(VIEW, "f3").deaths

    assert names is not None and [each.href for each in names.names] == ["#mort-2-1"]


def test_the_night_s_deaths_are_dots_piled_by_two_seconds() -> None:
    piles = pane(VIEW, "nuit").piles
    assert piles is not None

    assert [(each.left, each.bottom, each.is_loss) for each in piles.dots] == [
        ("52.500", 3, False), ("52.500", 11, False), ("97.500", 3, True), ("52.500", 19, False),
    ]
    assert piles.dots[3].label == "Emberkin, mort à 0:21, pull 2"
    assert piles.height == 32


def test_a_death_draws_a_line_in_its_pull_and_a_mark_on_its_player_s_curve() -> None:
    assert pane(VIEW, "f1").lines == (("p13", "50.000"), ("p11", "50.000"), ("p12", "97.500"))
    assert pane(VIEW, "nuit").lines == ()
    assert [each.left for each in chart(VIEW, "f1", f"p{MAGE}").falls] == ["50.000"]
    assert chart(VIEW, "f3", f"p{TANK}").falls == ()


def test_a_death_of_a_player_the_pulls_do_not_know_keeps_its_link() -> None:
    listed = night_rows(
        pulls=[pull_facts(1, start_s=1_000, length_s=45)],
        deaths=[death_facts(1, 1, 20, player="Кириллица")],
    )
    view = timeline_of(only(timeline_rows(), 1), listed)

    names = pane(view, "f1").deaths
    assert names is not None
    assert [(each.href, each.scope) for each in names.names] == [("#mort-1-1", None)]


def test_a_night_with_no_death_has_no_pile() -> None:
    listed = LISTED.model_copy(update={"deaths": ()})

    view = timeline_of(listed=listed)

    assert pane(view, "nuit").piles is None
    assert pane(view, "f1").deaths is None


def test_a_boss_s_spell_is_drawn_where_three_pulls_saw_it() -> None:
    assert [(each.text, each.side) for each in pane(VIEW, "nuit").casts.names] == [
        ("Blast", "45.000"),
    ]
    assert [(each.text, each.side) for each in pane(VIEW, "f3").casts.names] == [
        ("Blast", "47.500"),
    ]
    assert [each.text for each in pane(VIEW, "f1").casts.names] == ["Blast"]


def test_what_reduces_comes_before_what_heals_and_a_press_has_its_effect_and_its_recharge() -> None:
    [dome, hymn] = rows_of("f1")

    assert (dome.name, dome.player) == ("Grand Dome", "Emberkin (Hyjal)")
    [press] = dome.presses
    assert (press.left, press.effect, press.recharge) == ("12.500", "20.000", "87.500")
    assert panel(VIEW, press.tip_id).lines == (
        "Posé à 0:05", "Effet vu pendant 8,0 s", "Recharge de base : 1 min 30, sans les talents",
    )
    # The first press gives no effect and recharges until the second; the second is cut by the
    # loss.
    assert [(each.effect, each.recharge) for each in hymn.presses] == [
        ("3.000", "70.000"), ("5.000", "5.000"),
    ]
    assert panel(VIEW, hymn.presses[0].tip_id).lines[1] == "Durée de l'effet absente du journal"


def test_a_button_not_pressed_in_the_pull_says_so() -> None:
    [dome, hymn] = rows_of("f3")

    assert (dome.is_unpressed, hymn.is_unpressed) == (False, True)
    assert hymn.presses == ()
    assert panel(VIEW, hymn.tip_id).lines == (
        "Tu soignes tout le raid.", "Sert à soigner le raid.",
        "Effet vu dans le journal : 8,0 s, en médiane",
        "Recharge de base : 1 min 30, sans les talents", "Posé dans 1 pull sur 4",
        "Pas posé sur ce pull",
    )


def test_over_the_night_a_button_has_a_mark_for_each_press_and_its_pull() -> None:
    [dome, _] = rows_of("nuit")

    assert not dome.is_unpressed
    assert [each.left for each in dome.marks] == ["12.500", "15.000"]
    assert panel(VIEW, dome.marks[1].tip_id).lines == ("Pull 2", "Posé à 0:06")
    assert "Sert à réduire les dégâts du raid." in panel(VIEW, dome.tip_id).lines


def test_each_player_has_the_defensives_of_their_own() -> None:
    own = {each.scope: each for each in pane(VIEW, "f1").own}

    assert set(own) == {"p11", "p12", "p13", "p14"}
    [veil] = own["p13"].rows
    assert panel(VIEW, veil.presses[0].tip_id).lines[0] == "Posé avant le pull"
    # Its length counts from the pull's start, so it is no length of the effect.
    assert panel(VIEW, veil.tip_id).lines == (
        "Recharge de base : 1 min 30, sans les talents", "Posé dans 1 pull sur 4",
    )
    assert own["p12"].rows == ()


def test_the_raid_cooldowns_a_pull_are_on_one_scale_with_the_kills() -> None:
    [ours, theirs] = pane(VIEW, "nuit").spent

    # One press in the step from 21 s in each kill is the most; our three pulls that saw them
    # each press one of three.
    assert [(each.left, each.height) for each in theirs.bars] == [("52.500", "100.0")]
    assert [(each.left, each.height) for each in ours.bars] == [
        ("7.500", "33.3"), ("15.000", "33.3"), ("22.500", "33.3"),
        ("90.000", "33.3"),
    ]
    assert panel(VIEW, theirs.bars[0].tip_id).title == "Kills proches, 0:21 à 0:24"
    assert panel(VIEW, ours.bars[0].tip_id).lines == (
        "0,33 cooldown de raid par pull, sur 3 pulls",
    )
    assert pane(VIEW, "f1").spent == ()


def test_the_axis_has_a_mark_every_five_seconds_of_three_ranks() -> None:
    assert [(each.clock, each.rank) for each in VIEW.ticks] == [
        ("0:00", 0), ("0:05", 2), ("0:10", 1), ("0:15", 2), ("0:20", 1), ("0:25", 2),
        ("0:30", 0), ("0:35", 2),
    ]


def test_a_panel_is_written_once_whatever_names_it() -> None:
    texts = [(each.title, each.icon, each.lines) for each in VIEW.panels]

    assert len(texts) == len(set(texts))


@pytest.mark.parametrize("rows", [timeline_rows(raid=(), own=(), our_presses={}), timeline_rows(
    kills=0, struck=(), casts={}, phases={}, spell_ids={}, icons={},
)], ids=["nothing pressed", "nothing hit"])
def test_a_night_with_nothing_to_draw_of_a_kind_is_built(rows: object) -> None:
    view = timeline_of(rows)  # type: ignore[arg-type]

    assert len(view.panes) == 5


def test_a_night_with_no_rows_has_no_timeline() -> None:
    assert build_timeline(
        None, build_night_page(LISTED), LISTED.deaths, frozenset(), {}
    ) is None


def test_a_press_after_the_axis_s_end_is_never_wider_than_the_pull() -> None:
    rows = timeline_rows()
    late = rows.raid[0].model_copy(update={"shown": {5: (Shown(1_400, 30_000),)}})
    view = timeline_of(rows.model_copy(update={"raid": (late,)}))

    [press] = pane(view, "f5").healing[0].presses
    assert (press.left, press.effect, press.recharge) == ("3.500", "0.250", "0.250")
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_timeline_model.py -q`
Expected: one error, `ModuleNotFoundError: No module named 'wowperf.lab.timeline_model'`

- [ ] **Step 3: Write the shapes, then what fills them**

Create `src/wowperf/lab/timeline_view.py`:

````python
# ABOUTME: What the damage timeline's template lays down: panes, charts, rows, names and panels.
# ABOUTME: Frozen shapes alone; `timeline_model.py` fills them, every place and text written out.

from typing import NamedTuple

from wowperf.domain.base import Frozen


class Panel(Frozen):
    """A tooltip: a title over its lines."""

    tip_id: str
    title: str
    icon: str | None
    lines: tuple[str, ...]


class Option(Frozen):
    """One choice of a list. `is_tank` says it is drawn with the tanks' colours, and `is_group`
    that it is no single player."""

    key: str
    label: str
    is_tank: bool = False
    is_group: bool = False


class OptionGroup(Frozen):
    label: str
    options: tuple[Option, ...]


class Chip(Frozen):
    """A source of the legend, with its colour, over the raid or over the tanks."""

    key: str
    name: str
    tone: int
    is_tank: bool
    tip_id: str


class Zoom(Frozen):
    """A button that shows a part of the fight, in seconds."""

    from_second: int
    to_second: int
    label: str


class Tick(Frozen):
    """A mark of the axis. `rank` is 0 on a half minute, 1 on ten seconds and 2 on five."""

    left: str
    clock: str
    rank: int


class Area(Frozen):
    """One source's area, in its colour, or in that of the others where `tone` is None."""

    tone: int | None
    tip_id: str
    path: str


class Alone(Frozen):
    """One source, or one family of them, drawn alone."""

    key: str
    path: str


class Level(Frozen):
    bottom: str
    text: str


class Strip(NamedTuple):
    second: int
    tip_id: str


class Mark(NamedTuple):
    left: str
    tip_id: str


class KillsLine(Frozen):
    """The kills' lines a chart borrows, `scope`'s, brought down to one player by `scale`."""

    scope: str
    scale: str
    keys: tuple[str, ...]


class Chart(Frozen):
    """The damage of one scope. `said` is what stands in its place where there is none."""

    scope: str
    height: int = 1
    areas: tuple[Area, ...] = ()
    alone: tuple[Alone, ...] = ()
    levels: tuple[Level, ...] = ()
    kills: KillsLine | None = None
    strips: tuple[Strip, ...] = ()
    falls: tuple[Mark, ...] = ()
    said: str | None = None


class Name(Frozen):
    """A name placed at its moment. `scope` and `href` are a death's: its player and its card."""

    text: str
    side: str
    is_flipped: bool
    top: int
    tip_id: str
    scope: str | None = None
    href: str | None = None


class Names(Frozen):
    height: int
    names: tuple[Name, ...]


class Dot(Frozen):
    """A death of the night."""

    left: str
    bottom: int
    label: str
    is_loss: bool
    scope: str | None
    href: str
    tip_id: str


class Dots(Frozen):
    height: int
    dots: tuple[Dot, ...]


class Press(Frozen):
    """A press in a pull: its effect, and its recharge at the base cooldown."""

    left: str
    effect: str
    recharge: str
    tip_id: str


class ButtonRow(Frozen):
    """One button. Over the night it has its marks, and in a pull its presses, or neither."""

    player: str
    name: str
    icon: str | None
    tip_id: str
    marks: tuple[Mark, ...] = ()
    presses: tuple[Press, ...] = ()
    is_unpressed: bool = False


class OwnRows(Frozen):
    """The defensives of one player."""

    scope: str
    player: str
    rows: tuple[ButtonRow, ...]


class SpentBar(Frozen):
    left: str
    width: str
    height: str
    tip_id: str


class SpentRow(Frozen):
    is_ours: bool
    bars: tuple[SpentBar, ...]


class Pane(Frozen):
    """The night, or one pull. `end` is where a pull is lost, and None on the night."""

    key: str
    end: str | None
    openings: tuple[str, ...]
    charts: tuple[Chart, ...]
    deaths: Names | None
    piles: Dots | None
    losses: tuple[Mark, ...]
    casts: Names
    spent: tuple[SpentRow, ...]
    own: tuple[OwnRows, ...]
    reducing: tuple[ButtonRow, ...]
    healing: tuple[ButtonRow, ...]
    lines: tuple[tuple[str, str], ...]


class TimelineView(Frozen):
    """The section. `kills` counts the kills near us, and `kill_lines` are their paths, by scope
    and by scope and source. `reviewed` is the day the owner last read the sentences on the
    players' spells."""

    seconds: int
    pulls: int
    kills: int
    panes: tuple[Pane, ...]
    choices: tuple[Option, ...]
    who: tuple[OptionGroup, ...]
    sources: tuple[OptionGroup, ...]
    chips: tuple[Chip, ...]
    zooms: tuple[Zoom, ...]
    ticks: tuple[Tick, ...]
    blow_marks: tuple[str, ...]
    blow_width: str
    blows: Names
    kill_lines: tuple[Alone, ...]
    panels: tuple[Panel, ...]
    reviewed: str | None
````

Create `src/wowperf/lab/timeline_model.py`:

````python
# ABOUTME: Builds the damage timeline of a night: a pane for the night and one for each pull.
# ABOUTME: Pure: the rows and the rules' answers in, every place, figure and panel written out.

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from statistics import median
from typing import NamedTuple

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.lab.cards import card_key
from wowperf.lab.cooldown_moments import phase_name
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import clock, count_text, length_text, per_second_text, percent_text
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.night_model import DeathFacts, NightPage
from wowperf.lab.timeline import (
    BLOW_TIMES,
    CAST_APART_MS,
    JOIN_SECONDS,
    LEAST_PULLS,
    ROLE_SCOPES,
    SECOND_MS,
    TANK,
    Blow,
    Scope,
    Series,
    Shown,
    Sources,
    clusters,
    common_spells,
    night_turns,
    player_scope,
    read_blows,
    read_series,
    read_sources,
    seconds_of,
    spent_by_step,
)
from wowperf.lab.timeline_draw import (
    NAME_HEIGHT,
    area,
    flat,
    line,
    place,
    rows_height,
    scale_of,
    stack,
)
from wowperf.lab.timeline_rows import Button, Member, TimelineRows
from wowperf.lab.timeline_view import (
    Alone,
    Area,
    ButtonRow,
    Chart,
    Chip,
    Dot,
    Dots,
    KillsLine,
    Level,
    Mark,
    Name,
    Names,
    Option,
    OptionGroup,
    OwnRows,
    Pane,
    Panel,
    Press,
    SpentBar,
    SpentRow,
    Strip,
    Tick,
    TimelineView,
    Zoom,
)

NIGHT = "nuit"
"""The pane the page opens on."""

SPENT_SECONDS = 3
"""The step of the raid cooldowns pressed a pull."""

PILE_SECONDS = 2
"""Deaths of the night within the same step of this length are one pile of dots."""

DOT_PIXELS = 8

NAMED = 4
"""How many sources the panel of a second names."""

BEFORE_SECONDS, AFTER_SECONDS = 18, 14
"""What a button of the zoom shows on either side of its blows."""

LEAST_SPAN = 8
"""The zoom shows this many seconds at least."""

MARK_SECONDS = 1.2
"""How wide a press is drawn where the log gives no effect."""

AREA_HITS, TARGETED = "zone", "cible"
"""The two families of the menu of sources."""

GROUPS = (
    (Scope.RAID, "Tout le raid"),
    (Scope.NO_TANKS, "Raid sans les tanks"),
    (Scope.TANKS, "Tanks"),
    (Scope.HEALERS, "Soigneurs"),
    (Scope.DAMAGE, "Joueurs de dégâts"),
)
ROLES = ((TANK, "Tanks"), ("healer", "Soigneurs"), ("damage", "Joueurs de dégâts"))


class TimelineRules(Frozen):
    """The section's rules, as the page states them."""

    blow_times: str
    join_seconds: int
    cast_apart_seconds: int
    least_pulls: int
    spent_seconds: int
    least_span: int


TIMELINE_RULES = TimelineRules(
    blow_times=count_text(BLOW_TIMES), join_seconds=JOIN_SECONDS,
    cast_apart_seconds=CAST_APART_MS // SECOND_MS, least_pulls=LEAST_PULLS,
    spent_seconds=SPENT_SECONDS, least_span=LEAST_SPAN,
)


class _Panels:
    """The panels of the section, each text written once whatever names it."""

    def __init__(self) -> None:
        self.found: dict[tuple[str, str | None, tuple[str, ...]], str] = {}

    def tip(self, title: str, *lines: str, icon: str | None = None) -> str:
        return self.found.setdefault((title, icon, lines), f"fr-t{len(self.found) + 1}")

    def written(self) -> tuple[Panel, ...]:
        return tuple(
            Panel(tip_id=tip_id, title=title, icon=icon, lines=lines)
            for (title, icon, lines), tip_id in self.found.items()
        )


class _Fell(NamedTuple):
    """A counted death: when, whose, and the card it opens."""

    at_ms: int
    scope: str | None
    player: str
    killer: str
    is_loss: bool
    attempt: int
    href: str


class _Night(NamedTuple):
    """What every part of the section is drawn from: the rows, the rules' answers, and the panels
    made on the way. `ours` and `kills` are the means, by scope, `heads` how many players of a
    role a kill has, `common` the boss's spells drawn, and `attempts` the number the page gives
    each pull."""

    rows: TimelineRows
    seconds: int
    ours: Mapping[str, Series]
    kills: Mapping[str, Series]
    heads: Mapping[str, float]
    sources: Sources
    keys: Mapping[str, str]
    blows: Sequence[Blow]
    common: frozenset[str]
    fell: Mapping[int, Sequence[_Fell]]
    attempts: Mapping[int, int]
    labels: Mapping[int, str]
    phases: Mapping[int, str]
    spells: Glossary
    buttons: Glossary
    reduces: frozenset[int]
    icons: CdnIcons
    panels: _Panels

    def left(self, ms: float) -> str:
        return place(ms / SECOND_MS, self.seconds)

    def icon(self, name: str) -> str | None:
        ids = self.rows.spell_ids.get(name, ())
        return next((found for each in ids if (found := self.icons.url(each))), None)

    def said(self, name: str) -> tuple[str, ...]:
        """What the spells of this name do, by the boss's file or by those on the players'
        spells: some of what hurts a player is their own."""
        ids = self.rows.spell_ids.get(name, ())
        found = (self.spells.spell(each) or self.buttons.spell(each) for each in ids)
        return tuple(dict.fromkeys(said for said in found if said))

    def source_tip(self, name: str) -> str:
        kind = "Coup de zone" if name in self.sources.area else "Coup ciblé"
        share = percent_text(self.sources.shares.get(name, 0))
        return self.panels.tip(
            name, f"{kind}, {share} % des dégâts subis par le raid cette soirée",
            *self.said(name), icon=self.icon(name),
        )

    def others_tip(self) -> str:
        return self.panels.tip(
            "Autres sources", "Les plus lourdes se choisissent dans la liste « Source »."
        )

    def scope_name(self, scope: str) -> str:
        groups: dict[str, str] = {str(each): name for each, name in GROUPS}
        return groups[scope] if scope in groups else self.labels[int(scope[1:])]


def _rate(amount: float) -> str:
    return f"{per_second_text(amount)}/s"


def _seconds(ms: float) -> str:
    return f"{percent_text(ms / SECOND_MS)} s"


def _times(count: int, word: str) -> str:
    return f"{count} {word}{'s' if count > 1 else ''}"


def _labels(members: Mapping[int, Member]) -> dict[int, str]:
    """Each player as the lists name them: two who share a name are told apart by their servers."""
    shared = Counter(member.name for member in members.values())
    return {
        player: f"{member.name} ({member.server or 'serveur inconnu'})"
        if shared[member.name] > 1 else member.name
        for player, member in members.items()
    }


def _alone(
    by_source: Mapping[str, Sequence[float]], night: _Night
) -> list[tuple[str, Sequence[float]]]:
    """Each source of the menu, then the two families, with its damage by the second."""
    found = [
        (night.keys[name], by_source[name]) for name in night.sources.listed if name in by_source
    ]
    for key, is_area in ((AREA_HITS, True), (TARGETED, False)):
        these = [
            cells for name, cells in by_source.items() if (name in night.sources.area) is is_area
        ]
        if these:
            found.append((key, [sum(each) for each in zip(*these, strict=True)]))
    return found


def _beside(scope: str, night: _Night) -> tuple[str, Series, float] | None:
    """What of the kills stands beside one of our scopes, and by how much its damage is divided:
    a player stands beside the mean of one player of their role, and nobody's without one."""
    theirs, share = scope, 1.0
    if scope not in set(Scope):
        role = night.rows.members[int(scope[1:])].role
        if role not in ROLE_SCOPES:
            return None
        theirs, share = ROLE_SCOPES[role], night.heads[role]
    series = night.kills.get(theirs)
    return None if series is None else (theirs, series, share)


def _areas(
    by_source: Mapping[str, Sequence[float]], total: Sequence[float], tones: Sequence[str],
    height: float, night: _Night,
) -> tuple[Area, ...]:
    found = []
    base = [0.0] * len(total)
    for tone, name in enumerate(tones):
        if name not in by_source:
            continue
        path = area(by_source[name], base, height)
        if path:
            found.append(Area(tone=tone, tip_id=night.source_tip(name), path=path))
        base = [low + more for low, more in zip(base, by_source[name], strict=True)]
    path = area([all_ - low for all_, low in zip(total, base, strict=True)], base, height)
    if path:
        found.append(Area(tone=None, tip_id=night.others_tip(), path=path))
    return tuple(found)


def _strips(
    scope: str, series: Series, total: Sequence[float], is_night: bool, night: _Night
) -> tuple[Strip, ...]:
    """The panel of each second: ours, the kills' and the sources that make most of it."""
    beside = _beside(scope, night)
    theirs = None if beside is None else beside[1].total()
    found = []
    for second, there in enumerate(series.pulls):
        if not there:
            continue
        lines = [f"{'Nous, en moyenne' if is_night else 'Dégâts subis'} : {_rate(total[second])}"]
        if beside is not None and theirs is not None and beside[1].pulls[second]:
            who = "Kills proches" if scope in set(Scope) else (
                "Un joueur de ce rôle, chez les kills proches"
            )
            lines.append(f"{who} : {_rate(theirs[second] / beside[2])}")
        first = sorted(series.by_source, key=lambda name: (-series.by_source[name][second], name))
        lines += [
            f"{name} : {_rate(series.by_source[name][second])}"
            for name in first[:NAMED] if series.by_source[name][second] > 0
        ]
        if is_night:
            lines.append(f"{there} pulls encore en jeu")
        title = f"{clock(second * SECOND_MS)}, {night.scope_name(scope)}"
        found.append(Strip(second, night.panels.tip(title, *lines)))
    return tuple(found)


def _chart(
    scope: str, series: Series | None, fight_id: int | None, floor: float, night: _Night
) -> Chart:
    """One scope's damage, in a pull or over the night. `floor` is the height every pull shares,
    so that two pulls compare."""
    is_night = fight_id is None
    if series is None:
        return Chart(
            scope=scope, said="Personne cette soirée." if is_night else "Pas dans ce pull."
        )
    if not any(series.pulls):
        return Chart(scope=scope, said=(
            f"Pas de moyenne sur moins de {LEAST_PULLS} pulls : choisis un pull dans « Vue »."
        ))
    if not series.by_source:
        return Chart(scope=scope, said="Aucun dégât subi.")
    is_tank = scope == Scope.TANKS or (
        scope not in set(Scope) and night.rows.members[int(scope[1:])].role == TANK
    )
    total = series.total()
    beside = _beside(scope, night)
    height, steps = scale_of(max(
        floor, max(total), 0 if beside is None else max(beside[1].total()) / beside[2]
    ))
    return Chart(
        scope=scope, height=round(height / 1000) or 1,
        areas=_areas(
            series.by_source, total,
            night.sources.tank_tones if is_tank else night.sources.tones, height, night,
        ),
        alone=tuple(
            Alone(key=key, path=path)
            for key, cells in _alone(series.by_source, night) if (path := flat(cells, height))
        ),
        levels=tuple(
            Level(bottom=f"{100 * each / height:.2f}", text=_rate(each) if each else "0")
            for each in steps
        ),
        kills=None if beside is None else KillsLine(
            scope=beside[0], scale=f"{1 / beside[2]:.5f}",
            keys=tuple(key for key, _ in _alone(beside[1].by_source, night)),
        ),
        strips=_strips(scope, series, total, is_night, night)
        if is_night or scope in (Scope.RAID, Scope.NO_TANKS) else (),
        falls=tuple(
            Mark(night.left(each.at_ms), night.panels.tip(clock(each.at_ms), "Mort de ce joueur"))
            for each in (() if fight_id is None else night.fell.get(fight_id, ()))
            if each.scope == scope
        ),
    )


def _names(found: Iterable[tuple[int, str, str, str | None, str | None]], night: _Night) -> Names:
    """Names at their moments, each a moment, a text, a panel, a scope and an address."""
    ordered = sorted(found, key=lambda each: each[0])
    placed = stack([(each[0] / SECOND_MS, each[1]) for each in ordered], night.seconds)
    return Names(height=rows_height(placed), names=tuple(
        Name(
            text=text, is_flipped=put.is_flipped, top=NAME_HEIGHT * put.row, tip_id=tip_id,
            side=place(night.seconds - at_ms / SECOND_MS, night.seconds) if put.is_flipped
            else night.left(at_ms),
            scope=scope, href=href,
        )
        for (at_ms, text, tip_id, scope, href), put in zip(ordered, placed, strict=True)
    ))


def _spell_names(marks: Iterable[tuple[int, str]], word: str, night: _Night) -> Names:
    return _names(
        (
            (at_ms, name, night.panels.tip(
                name, f"{word} à {clock(at_ms)}", *night.said(name), icon=night.icon(name)
            ), None, None)
            for at_ms, name in marks
        ),
        night,
    )


def _death_tip(each: _Fell, is_night: bool, night: _Night) -> str:
    where = f", pull {each.attempt}" if is_night else ""
    return night.panels.tip(
        each.player, f"Mort à {clock(each.at_ms)}{where}", each.killer,
        *(("Le pull est perdu ici",) if each.is_loss else ()), "Un clic ouvre sa fiche",
    )


def _death_names(fight_id: int, night: _Night) -> Names | None:
    fell = night.fell.get(fight_id, ())
    if not fell:
        return None
    return _names(
        (
            (
                each.at_ms, f"{each.player} (perte)" if each.is_loss else each.player,
                _death_tip(each, False, night), each.scope, each.href,
            )
            for each in fell
        ),
        night,
    )


def _dots(night: _Night) -> Dots | None:
    piles: Counter[int] = Counter()
    dots = []
    for each in (each for fell in night.fell.values() for each in fell):
        step = each.at_ms // (PILE_SECONDS * SECOND_MS)
        dots.append(Dot(
            left=place(min((step + 0.5) * PILE_SECONDS, night.seconds), night.seconds),
            bottom=3 + DOT_PIXELS * piles[step],
            label=f"{each.player}, mort à {clock(each.at_ms)}, pull {each.attempt}",
            is_loss=each.is_loss, scope=each.scope, href=each.href,
            tip_id=_death_tip(each, True, night),
        ))
        piles[step] += 1
    if not dots:
        return None
    return Dots(height=DOT_PIXELS * (max(piles.values()) + 1), dots=tuple(dots))


def _button_lines(button: Button, night: _Night) -> list[str]:
    """What a button does, and how the night used it."""
    said = night.buttons.spell(button.ability_id)
    lines = [] if said is None else [said]
    if button.is_raid:
        lines.append(
            "Sert à réduire les dégâts du raid." if button.ability_id in night.reduces
            else "Sert à soigner le raid."
        )
    lasted = [
        each.lasted_ms for shown in button.shown.values() for each in shown
        if each.lasted_ms is not None and not each.is_before
    ]
    if lasted:
        lines.append(f"Effet vu dans le journal : {_seconds(median(lasted))}, en médiane")
    return [
        *lines,
        f"Recharge de base : {length_text(button.cooldown_seconds)}, sans les talents",
        f"Posé dans {_times(len(button.shown), 'pull')} sur {len(night.rows.ours)}",
    ]


def _when(shown: Shown) -> str:
    return "Posé avant le pull" if shown.is_before else f"Posé à {clock(shown.at_ms)}"


def _night_row(button: Button, night: _Night) -> ButtonRow:
    player, icon = night.labels[button.player], night.icons.url(button.ability_id)
    return ButtonRow(
        player=player, name=button.name, icon=icon,
        tip_id=night.panels.tip(button.name, *_button_lines(button, night), icon=icon),
        marks=tuple(
            Mark(night.left(each.at_ms), night.panels.tip(
                f"{button.name}, {player}", f"Pull {night.attempts[fight_id]}", _when(each)
            ))
            for fight_id, shown in button.shown.items() for each in shown
        ),
    )


def _pull_row(button: Button, fight_id: int, reach_ms: int, night: _Night) -> ButtonRow:
    player, icon = night.labels[button.player], night.icons.url(button.ability_id)
    shown = button.shown.get(fight_id, ())
    recharge = button.cooldown_seconds * SECOND_MS
    ends = [each.at_ms for each in shown[1:]] + [reach_ms]
    return ButtonRow(
        player=player, name=button.name, icon=icon, is_unpressed=not shown,
        tip_id=night.panels.tip(
            button.name, *_button_lines(button, night),
            *(() if shown else ("Pas posé sur ce pull",)), icon=icon,
        ),
        presses=tuple(
            Press(
                left=night.left(each.at_ms),
                effect=night.left(
                    MARK_SECONDS * SECOND_MS if each.lasted_ms is None
                    else min(each.lasted_ms, max(0, reach_ms - each.at_ms))
                ),
                recharge=night.left(max(0, min(recharge, end - each.at_ms, reach_ms - each.at_ms))),
                tip_id=night.panels.tip(
                    f"{button.name}, {player}", _when(each),
                    "Durée de l'effet absente du journal" if each.lasted_ms is None
                    else f"Effet vu pendant {_seconds(each.lasted_ms)}",
                    f"Recharge de base : {length_text(button.cooldown_seconds)}, sans les talents",
                    icon=icon,
                ),
            )
            for each, end in zip(shown, ends, strict=False)
        ),
    )


def _first_press(button: Button) -> tuple[float, str, int]:
    """The order of the rows: by the median first press of the night."""
    return median(shown[0].at_ms for shown in button.shown.values()), button.name, button.player


def _button_rows(
    buttons: Iterable[Button], fight_id: int | None, night: _Night
) -> tuple[ButtonRow, ...]:
    ordered = sorted(buttons, key=_first_press)
    if fight_id is None:
        return tuple(_night_row(each, night) for each in ordered)
    reach_ms = night.rows.ours[night.rows.report_code, fight_id].reach_ms
    return tuple(_pull_row(each, fight_id, reach_ms, night) for each in ordered)


def _spent(night: _Night) -> tuple[SpentRow, ...]:
    """The raid cooldowns pressed a pull, ours and then the kills'."""
    rows = night.rows
    sides = [(True, spent_by_step(
        {key: (sat.reach_ms, rows.our_presses.get(key, ())) for key, sat in rows.ours.items()},
        night.seconds, SPENT_SECONDS,
    ))]
    if rows.kills:
        theirs = {
            key: (sat.reach_ms, rows.kill_presses.get(key, ())) for key, sat in rows.kills.items()
        }
        sides.append((False, spent_by_step(theirs, night.seconds, SPENT_SECONDS)))
    most = max((rate for _, (rates, _) in sides for rate in rates), default=0) or 1
    return tuple(
        SpentRow(is_ours=is_ours, bars=tuple(
            SpentBar(
                left=place(index * SPENT_SECONDS, night.seconds),
                width=place(SPENT_SECONDS, night.seconds), height=f"{100 * rate / most:.1f}",
                tip_id=night.panels.tip(
                    f"{'Nous' if is_ours else 'Kills proches'}, "
                    f"{clock(index * SPENT_SECONDS * SECOND_MS)} à "
                    f"{clock((index + 1) * SPENT_SECONDS * SECOND_MS)}",
                    f"{count_text(round(rate, 2))} cooldown de raid par pull, sur {there} pulls",
                ),
            )
            for index, (rate, there) in enumerate(zip(rates, going, strict=True)) if rate
        ))
        for is_ours, (rates, going) in sides
    )


def _pane(
    fight_id: int | None, series: Mapping[str, Series], floors: Mapping[str, float],
    openings: Iterable[float], night: _Night,
) -> Pane:
    rows = night.rows
    is_night = fight_id is None
    reach_ms = 0 if fight_id is None else rows.ours[rows.report_code, fight_id].reach_ms
    casts = night_turns(rows.casts) if fight_id is None else [
        (at_ms, name) for name, marks in rows.casts.get(fight_id, {}).items()
        if name in night.common for at_ms in marks
    ]
    fell = () if fight_id is None else night.fell.get(fight_id, ())
    return Pane(
        key=NIGHT if is_night else f"f{fight_id}",
        end=None if is_night else night.left(reach_ms),
        openings=tuple(night.left(at_ms) for at_ms in openings),
        charts=tuple(
            _chart(scope, series.get(scope), fight_id, floors.get(scope, 0), night)
            for scope in (*(str(each) for each, _ in GROUPS), *map(player_scope, night.labels))
        ),
        deaths=None if fight_id is None else _death_names(fight_id, night),
        piles=_dots(night) if is_night else None,
        losses=tuple(
            Mark(night.left(sat.reach_ms), night.panels.tip(
                f"Pull {night.attempts[key[1]]}", f"Lu jusqu'à {clock(sat.reach_ms)}"
            ))
            for key, sat in rows.ours.items()
        ) if is_night else (),
        casts=_spell_names(casts, "Lancé", night),
        spent=_spent(night) if is_night else (),
        own=tuple(
            OwnRows(
                scope=player_scope(player), player=label,
                rows=_button_rows(
                    (each for each in rows.own if each.player == player), fight_id, night
                ),
            )
            for player, label in night.labels.items()
        ),
        reducing=_button_rows(
            (each for each in rows.raid if each.ability_id in night.reduces), fight_id, night
        ),
        healing=_button_rows(
            (each for each in rows.raid if each.ability_id not in night.reduces), fight_id, night
        ),
        lines=tuple((each.scope or "", night.left(each.at_ms)) for each in fell),
    )


def _night_openings(rows: TimelineRows) -> list[tuple[int, int]]:
    """When each phase after the first opens, in median, where enough of our pulls reached it."""
    found: dict[tuple[int, int], list[int]] = defaultdict(list)
    for opened in rows.phases.values():
        turns: Counter[int] = Counter()
        for phase_id, at_ms in opened:
            turns[phase_id] += 1
            found[phase_id, turns[phase_id]].append(at_ms)
    return sorted(
        (round(median(each)), phase_id) for (phase_id, _), each in found.items()
        if len(each) >= LEAST_PULLS
    )


def _zooms(night: _Night) -> tuple[Zoom, ...]:
    """A button for the whole fight, for each cluster of blows and for each phase after the
    first."""
    found = [Zoom(from_second=0, to_second=night.seconds, label="Tout le combat")]
    for group in clusters(night.blows):
        first = group[0].seconds[0]
        more = " et suite" if len(group) > 1 else ""
        found.append(Zoom(
            from_second=max(0, first - BEFORE_SECONDS),
            to_second=min(night.seconds, group[-1].seconds[-1] + AFTER_SECONDS),
            label=f"{clock(first * SECOND_MS)} {group[0].source}{more}",
        ))
    opened = _night_openings(night.rows)
    closes = [at_ms for at_ms, _ in opened[1:]] + [night.seconds * SECOND_MS]
    # A boss that names no phase has an end and no opening.
    for (at_ms, phase_id), end_ms in zip(opened, closes, strict=False):
        found.append(Zoom(
            from_second=max(0, at_ms // SECOND_MS - 2),
            to_second=min(night.seconds, -(-end_ms // SECOND_MS)),
            label=f"{phase_name(phase_id, night.phases)} en entier",
        ))
    return tuple(found)


def _who(night: _Night) -> tuple[OptionGroup, ...]:
    by_role: dict[str | None, list[Option]] = defaultdict(list)
    for player, label in sorted(night.labels.items(), key=lambda each: each[1].casefold()):
        role = night.rows.members[player].role
        by_role[role].append(
            Option(key=player_scope(player), label=label, is_tank=role == TANK)
        )
    named = [(name, by_role.pop(role)) for role, name in ROLES if role in by_role]
    named += [("Rôle inconnu", each) for each in by_role.values()]
    return (
        OptionGroup(label="Groupes", options=tuple(
            Option(key=scope, label=label, is_tank=scope == Scope.TANKS, is_group=True)
            for scope, label in GROUPS
        )),
        *(OptionGroup(label=name, options=tuple(each)) for name, each in named),
    )


def _source_groups(night: _Night) -> tuple[OptionGroup, ...]:
    """The two families, then each source of the menu under its own, the heaviest first."""
    found = [OptionGroup(label="Familles", options=(
        Option(key=AREA_HITS, label="Tous les coups de zone"),
        Option(key=TARGETED, label="Tous les coups ciblés"),
    ))]
    for label, is_area in (("Coups de zone", True), ("Coups ciblés", False)):
        these = tuple(
            Option(key=night.keys[name], label=name) for name in night.sources.listed
            if (name in night.sources.area) is is_area
        )
        if these:
            found.append(OptionGroup(label=label, options=these))
    return tuple(found)


def _choices(page: NightPage, night: _Night) -> tuple[Option, ...]:
    """The night, then its pulls, the longest first."""
    found = [Option(key=NIGHT, label=f"Toute la soirée ({_times(len(night.rows.ours), 'pull')})")]
    kills = {pull.fight_id for pull in page.pulls if pull.kill}
    lost = {pull.fight_id for pull in page.pulls if pull.lost_clock}
    for (_, fight_id), sat in sorted(
        night.rows.ours.items(), key=lambda each: (-each[1].reach_ms, each[0])
    ):
        end = "kill" if fight_id in kills else "perdu" if fight_id in lost else "fini"
        found.append(Option(
            key=f"f{fight_id}",
            label=f"Pull {night.attempts[fight_id]}, {end} à {clock(sat.reach_ms)}",
        ))
    return tuple(found)


def _fallen(
    deaths: Iterable[DeathFacts], attempts: Mapping[int, int], members: Mapping[int, Member]
) -> dict[int, list[_Fell]]:
    """The counted deaths by pull, in the rank their cards have, which this reads and never
    works out: two deaths can fall at one instant."""
    actors = {(member.name, member.server): actor for actor, member in members.items()}
    found: dict[int, list[_Fell]] = defaultdict(list)
    for death in sorted(deaths, key=lambda death: (death.fight_id, death.order)):
        actor = actors.get((death.player, death.server))
        found[death.fight_id].append(_Fell(
            at_ms=death.at_ms, scope=None if actor is None else player_scope(actor),
            player=death.player,
            killer="Chute" if death.kind is LabKind.FALL
            else death.ability or "Capacité non nommée",
            is_loss=death.is_loss, attempt=attempts[death.fight_id],
            href=f"#mort-{card_key(attempts[death.fight_id], death.order)}",
        ))
    return found


def _kill_lines(night: _Night) -> tuple[Alone, ...]:
    """The lines of the kills, each written once for every chart that shows it."""
    found = []
    for scope, _ in GROUPS:
        series = night.kills.get(scope)
        if series is None:
            continue
        found.append(Alone(key=scope, path=line(series.total(), series.pulls)))
        found += [
            Alone(key=f"{scope}-{key}", path=line(cells, series.pulls))
            for key, cells in _alone(series.by_source, night)
        ]
    return tuple(found)


def _chips(night: _Night) -> tuple[Chip, ...]:
    return tuple(
        Chip(
            key=night.keys[name], name=name, tone=tone, is_tank=is_tank,
            tip_id=night.source_tip(name),
        )
        for is_tank, tones in ((False, night.sources.tones), (True, night.sources.tank_tones))
        for tone, name in enumerate(tones) if name in night.keys
    )


def _read(
    rows: TimelineRows, page: NightPage, deaths: Sequence[DeathFacts], spells: Glossary,
    buttons: Glossary, reduces: frozenset[int], phases: Mapping[int, str],
) -> _Night:
    seconds = seconds_of(sat.reach_ms for sat in rows.ours.values())
    ours = read_series(rows.struck, rows.ours, seconds)
    kills = read_series(rows.kills_struck, rows.kills, seconds) if rows.kills else {}
    curve = ours.get(Scope.NO_TANKS)
    sources = read_sources(rows.struck, rows.ours, curve)
    read_on = kills.get(Scope.NO_TANKS) if rows.kills else curve
    attempts = {pull.fight_id: pull.attempt for pull in page.pulls}
    return _Night(
        rows=rows, seconds=seconds, ours=ours, kills=kills,
        heads={
            role: sum(
                each == role for sat in rows.kills.values() for each in sat.roles.values()
            ) / max(1, len(rows.kills)) or 1.0
            for role in ROLE_SCOPES
        },
        sources=sources,
        keys={name: f"o{index}" for index, name in enumerate(sources.listed)},
        blows=() if curve is None or read_on is None else read_blows(read_on, curve),
        common=common_spells(rows.casts),
        fell=_fallen(deaths, attempts, rows.members), attempts=attempts,
        labels=_labels(rows.members), phases=phases, spells=spells, buttons=buttons,
        reduces=reduces, icons=CdnIcons(rows.icons), panels=_Panels(),
    )


def build_timeline(
    rows: TimelineRows | None, page: NightPage, deaths: Sequence[DeathFacts],
    reduces: frozenset[int], phases: Mapping[int, str],
    spells: Glossary = NO_GLOSSARY, buttons: Glossary = NO_GLOSSARY,
) -> TimelineView | None:
    """The section, beside the deaths of `page`, which numbers the pulls. `spells` are the
    sentences on the boss's spells and `buttons` those on the players'. None where no pull has a
    length."""
    if rows is None:
        return None
    night = _read(rows, page, deaths, spells, buttons, reduces, phases)
    by_fight: dict[int, list[int]] = defaultdict(list)
    for index, hit in enumerate(rows.struck):
        by_fight[hit.pull[1]].append(index)
    alone = {
        key[1]: read_series(
            (rows.struck[index] for index in by_fight.get(key[1], ())), {key: sat}, night.seconds,
            is_alone=True,
        )
        for key, sat in rows.ours.items()
    }
    floors = {
        str(scope): max(
            (max(series[scope].total()) for series in alone.values() if scope in series),
            default=0,
        )
        for scope, _ in GROUPS
    }
    opened = [at_ms for at_ms, _ in _night_openings(rows)]
    longest = sorted(alone, key=lambda fight_id: (
        -rows.ours[rows.report_code, fight_id].reach_ms, fight_id
    ))
    panes = (
        _pane(None, night.ours, {}, opened, night),
        *(
            _pane(
                fight_id, alone[fight_id], floors,
                [at_ms for _, at_ms in rows.phases.get(fight_id, ())], night,
            )
            for fight_id in longest
        ),
    )
    blows = _spell_names(
        [(each.seconds[0] * SECOND_MS, each.source) for each in night.blows], "Frappe", night
    )
    return TimelineView(
        seconds=night.seconds, pulls=len(rows.ours), kills=len(rows.kills), panes=panes,
        choices=_choices(page, night), who=_who(night), sources=_source_groups(night),
        chips=_chips(night), zooms=_zooms(night),
        ticks=tuple(
            Tick(
                left=place(second, night.seconds), clock=clock(second * SECOND_MS),
                rank=0 if second % 30 == 0 else 1 if second % 10 == 0 else 2,
            )
            for second in range(0, night.seconds, 5)
        ),
        blow_marks=tuple(
            place(second, night.seconds) for each in night.blows for second in each.seconds
        ),
        blow_width=place(1, night.seconds), blows=blows, kill_lines=_kill_lines(night),
        panels=night.panels.written(), reviewed=buttons.reviewed,
    )
````

Modify `src/wowperf/lab/cards.py`:

````diff
diff --git a/src/wowperf/lab/cards.py b/src/wowperf/lab/cards.py
index 05fb88bc..760fca7c 100644
--- a/src/wowperf/lab/cards.py
+++ b/src/wowperf/lab/cards.py
@@ -453,6 +453,11 @@ class _Night(NamedTuple):
         return SpellArt(icon=self.icons.url(ability_id), tip_id=self.raid_tips.get(ability_id))
 
 
+def card_key(attempt: int, order: int) -> str:
+    """What names a death on the page: its pull, as the page numbers it, and its rank in it."""
+    return f"{attempt}-{order}"
+
+
 def _drawn(
     night: _Night, key: str, death: DeathFacts, blow: HitFacts | None, life: int | None
 ) -> tuple[HealthCurve | None, CardEvents]:
@@ -514,7 +519,7 @@ def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
     rows, small = ((), 0) if life is None else _rows(hits, last, life)
     given, rest = _given_lines(night.externals.get(at, []), night.pressed, night.icons)
 
-    key = f"{attempt}-{death.order}"
+    key = card_key(attempt, death.order)
     curve, events = _drawn(night, key, death, blow, life)
 
     def share(part: int) -> str | None:
````

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_timeline_model.py tests/lab/test_cards.py -q`
Expected: 154 passed. Then the check every task runs.

- [ ] **Step 5: Commit**

Add the five files by name, then commit with the subject `Lay a night's damage, deaths and cooldowns on one axis`.

---

### Task 5: The third tab

The section, its style, its script, and the way to a death's card and back (design §6 and §7). `page_rules.py` is not
touched: if it refuses something, the page is wrong.

**Files:**
- Create: `src/wowperf/lab/pages/timeline.html.j2`, `src/wowperf/lab/pages/timeline.css`, `src/wowperf/lab/pages/timeline.js`, `src/wowperf/lab/pages/views.js`
- Modify: `src/wowperf/lab/pages/deaths.html.j2`, `src/wowperf/lab/pages/deaths.js`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/render.py`
- Test (create): `tests/lab/test_timeline_page.py`
- Test (modify): `tests/lab/openings.py`, `tests/lab/test_deaths_page.py`

**Interfaces:**
- Consumes: `TimelineView`, `TIMELINE_RULES`, `timeline_nights.py`
- Produces:
  - `render_night_page(..., cooldowns=NO_COOLDOWNS, timeline: TimelineView | None = None) -> str`
  - the macros `view`, `method` and `tips` of `timeline.html.j2`, each taking the view; `bar(deaths, timeline=none)` and `view(deaths, page, timeline=none)` of `deaths.html.j2`
  - `showView(id)` in `views.js`, included before the two scripts that call it

Two traps, each met while the trial was built:

- In a style sheet that Jinja includes, `{#` opens a comment: write `@media(...){ #la-frise` with its space.
- A rule through an ancestor does not reach a path drawn by `<use>`: the kills' lines are styled by their own ids.

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_timeline_page.py`:

````python
# ABOUTME: The night page's timeline: its tab, its panes, what starts hidden, its links and words.
# ABOUTME: Rendered from a night made by hand; the page's own rules hold with it and without it.

import re
from pathlib import Path

import pytest

from tests.lab.openings import LIVE, night_html
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.test_night_page import ENGLISH, visible_text
from tests.lab.timeline_nights import LISTED, only, timeline_of, timeline_rows
from wowperf.lab.glossary import Glossary
from wowperf.lab.night_model import build_night_page
from wowperf.lab.pages import render
from wowperf.lab.timeline_model import build_timeline

PAGES = Path(render.__file__).parent
SCRIPT = PAGES.joinpath("timeline.js").read_text(encoding="utf-8")
DEATHS = PAGES.joinpath("deaths.js").read_text(encoding="utf-8")
VIEWS = PAGES.joinpath("views.js").read_text(encoding="utf-8")
STYLE = PAGES.joinpath("timeline.css").read_text(encoding="utf-8")

QUIET = LISTED.model_copy(update={"deaths": ()})
PAGE = night_html(LISTED, timeline=timeline_of())
LONE = night_html(LISTED, timeline=timeline_of(timeline_rows(kills=0)))
CALM = night_html(QUIET, timeline=timeline_of(listed=QUIET))
"""A night where nobody died."""


def markup(html: str) -> str:
    """The page without its script and its style, which name the same things."""
    return re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S)


def timeline_part(html: str) -> str:
    return html[html.index('<div id="la-frise">'):html.index('<div class="tips">')]


def bar(html: str) -> list[str]:
    [found] = re.findall(r'<nav class="nav".*?</nav>', html, re.S)
    return re.findall(r'href="#([^"]+)"', found)


def pane(html: str, key: str) -> str:
    part = timeline_part(html)
    start = part.index(f'data-pane="{key}"')
    end = part.find("data-pane=", start + 1)
    return part[start:end if end > 0 else len(part)]


@pytest.mark.parametrize("html", [PAGE, LONE, CALM], ids=["kills", "no kill", "no death"])
def test_the_page_keeps_its_rules_and_every_address_leads_somewhere(html: str) -> None:
    ids = set(re.findall(r'\bid="([^"]+)"', html))

    assert_self_contained(html)
    assert_every_tooltip_is_named(html)
    assert set(re.findall(r'href="#([^"]+)"', html)) <= ids
    assert ENGLISH.findall(visible_text(html)) == []


def test_the_timeline_is_the_last_tab_and_a_page_without_it_has_none() -> None:
    assert bar(PAGE) == ["la-soiree", "les-morts", "la-frise"]
    assert bar(night_html(LISTED)) == ["la-soiree", "les-morts"]
    assert "la-frise" not in markup(night_html(LISTED))


def test_a_night_nobody_died_on_has_its_two_other_views() -> None:
    assert bar(CALM) == ["la-soiree", "la-frise"]
    assert 'id="les-morts"' not in CALM


def test_a_night_being_followed_has_no_timeline() -> None:
    html = night_html(LISTED, LIVE)

    assert_self_contained(html, followed=True)
    assert "la-frise" not in markup(html)


def test_with_no_script_the_night_s_timeline_shows_and_it_alone() -> None:
    part = timeline_part(PAGE)

    assert not re.search(r'<div id="la-frise"[^>]*hidden', PAGE)
    assert re.findall(r'<div class="fr-pane" data-pane="([^"]+)"( hidden)?>', part) == [
        ("nuit", ""), ("f1", " hidden"), ("f3", " hidden"), ("f4", " hidden"), ("f5", " hidden"),
    ]
    shown = re.findall(r'<div class="fr-chart" data-scope="([^"]+)">', part)
    assert shown == ["st"] * 5
    assert '<option value="st" selected data-group>Raid sans les tanks</option>' in part


def test_the_scripts_look_for_nothing_the_page_does_not_hold() -> None:
    """A name changed on one side alone would leave the page dead with no test to say so."""
    part = markup(PAGE)
    ids = set(re.findall(r'byId\("([a-z-]+)"\)', SCRIPT))
    attributes = set(re.findall(r" (data-[a-z-]+)[=> ]", part))
    classes = {name for value in re.findall(r' class="([^"]*)"', part) for name in value.split()}

    assert {"la-frise", "fr-plot", "fr-vue", "fr-qui", "fr-source", "fr-tout"} <= ids
    assert {each for each in ids if f'id="{each}"' not in part} == set()
    asked = set(re.findall(r'(?:get|has)Attribute\("(data-[a-z]+)"', SCRIPT))
    asked |= set(re.findall(r"\[(data-[a-z]+)\]", SCRIPT))
    assert {"data-second", "data-pane", "data-scope", "data-alone", "data-group"} <= asked
    assert asked <= attributes
    assert set(re.findall(r'"\.(fr-[a-z]+)"', SCRIPT)) <= classes
    # What the script turns on is what the style draws.
    for turned in set(re.findall(r'(?:toggle|add)\("([a-z-]+)"', SCRIPT)):
        assert f".{turned}" in STYLE


def test_what_only_some_nights_have_is_asked_for_with_care() -> None:
    """Without a kill there is no line to ask for, and without a death no view of them."""
    for left_out in ('id="fr-kills"', 'id="fr-kills-key"', "Trait des kills", "<use"):
        assert left_out in PAGE and left_out not in LONE

    assert "Aucun kill de référence" in timeline_part(LONE)
    assert "Aucun kill de référence" not in timeline_part(PAGE)
    assert 'if (!byId("les-morts"))' in SCRIPT


def test_a_tab_shows_its_view_and_hides_the_others() -> None:
    assert 'document.querySelectorAll(".nav a")' in VIEWS
    assert ".hidden = name !== id" in VIEWS
    assert 'setAttribute("aria-current", "page")' in VIEWS


def test_a_death_of_the_timeline_opens_its_card() -> None:
    cards = re.findall(r'<article class="mort card" id="(mort-[^"]+)"', PAGE)
    dots = re.findall(r'<a href="#(mort-[^"]+)" draggable="false" class="fr-dot', PAGE)
    names = re.findall(r'<a href="#(mort-[^"]+)" draggable="false" class="fr-name', PAGE)

    assert dots == names == cards == ["mort-1-1", "mort-1-2", "mort-1-3", "mort-2-1"]


def test_a_card_goes_back_to_the_view_it_was_opened_from() -> None:
    """Both links are written, and the script shows the one."""
    assert '<a href="#la-soiree" id="f-soiree">Revenir à la soirée</a>' in PAGE
    assert '<a href="#la-frise" id="f-frise" hidden>Revenir à la frise</a>' in PAGE
    assert "f-frise" not in markup(night_html(LISTED))
    assert 'byId("f-frise").hidden = !timeline.contains(from);' in DEATHS
    assert 'byId("f-soiree").hidden = timeline.contains(from);' in DEATHS
    assert 'timeline.addEventListener("click", leave);' in DEATHS
    assert "timeline.contains(named) ? timeline : night" in DEATHS


def test_the_browser_fills_back_no_choice() -> None:
    fields = re.findall(r"<(?:select|input) ([^>]*)>", timeline_part(PAGE))

    assert len(fields) == 5
    assert all('autocomplete="off"' in each for each in fields)


def test_the_kills_line_and_the_boss_s_spells_are_off_at_first() -> None:
    assert 'id="fr-plot" class="fr-no-kills fr-no-casts"' in PAGE
    assert "checked" not in timeline_part(PAGE)
    assert ".fr-no-kills .fr-kill,.fr-no-casts .fr-casts{display:none}" in STYLE


def test_every_pull_has_a_strip_a_second_under_its_curves_for_the_drag() -> None:
    """A player's curve has no panel a second in a pull, and is dragged on all the same."""
    for key in ("f1", "f4"):
        under = pane(PAGE, key)
        under = under[under.index('class="fr-plots"'):under.index('class="fr-chart"')]

        assert re.findall(r'data-second="(\d+)"', under) == [str(n) for n in range(40)]
        assert "data-tip" not in under
    assert "document.elementsFromPoint(" in SCRIPT


def test_a_drag_starts_on_the_curve_alone_and_no_link_is_dragged() -> None:
    assert 'event.target.closest(".fr-curve")' in SCRIPT
    links = re.findall(r"<a [^>]*>", timeline_part(PAGE))
    assert links and all('draggable="false"' in each for each in links)


def test_a_line_of_the_kills_is_styled_by_its_own_name() -> None:
    """A path a <use> draws is matched where it is drawn: a rule through what holds it in the page
    reaches it nowhere, and its stroke is then as wide as the drawing is stretched."""
    drawn = re.findall(r'<path id="(fr-k-[^"]+)"', PAGE)

    assert drawn and set(re.findall(r'<use[^>]* href="#([^"]+)"', PAGE)) <= set(drawn)
    [rule] = re.findall(r"^\[id\^=fr-k-\]\{(.*)\}$", STYLE, re.M)
    assert "vector-effect:non-scaling-stroke" in rule and "fill:none" in rule


def test_a_row_says_a_button_was_not_pressed_in_the_pull_shown() -> None:
    assert pane(PAGE, "f3").count("pas posé sur ce pull") == 2
    assert "pas posé" not in pane(PAGE, "nuit")


def test_the_axis_past_the_loss_is_hatched_in_a_pull_alone() -> None:
    assert '<i class="fr-end" style="left:3.750%"></i>' in pane(PAGE, "f5")
    assert "fr-end" not in pane(PAGE, "nuit")


def test_a_night_of_one_pull_says_so_in_the_singular() -> None:
    lone = LISTED.model_copy(update={
        "pulls": LISTED.pulls[:1],
        "deaths": tuple(each for each in LISTED.deaths if each.fight_id == 1),
    })
    html = night_html(lone, timeline=timeline_of(only(timeline_rows(), 1), lone))

    assert "Toute la soirée (1 pull)" in html and "<b>Morts du pull</b>" in html
    assert "Pas de moyenne sur moins de 3 pulls" in pane(html, "nuit")
    assert_self_contained(html)
    assert_every_tooltip_is_named(html)


def test_a_player_with_no_defensive_pressed_all_night_says_so() -> None:
    assert timeline_part(PAGE).count("Aucun défensif personnel posé cette soirée.") == 15


def test_the_method_states_the_rules_from_the_code_that_applies_them() -> None:
    [damage, blow, cooldowns, casts, limits] = re.findall(
        r"<li><b>(?:La frise|Ce que la frise)[^<]*</b>.*?</li>", PAGE
    )

    assert "au moins 3" in damage and "sur les 3 kills proches" in damage
    assert "2,5 fois" in blow and "à 4 s au plus" in blow and "Ce n'est pas un pic" in blow
    assert "à 6 s au plus" in casts
    assert "trop tôt ou trop tard" in limits
    assert "n'ont pas encore été relues par le raid leader" in cooldowns


def test_the_method_gives_the_day_the_sentences_were_read() -> None:
    read = build_timeline(
        timeline_rows(), build_night_page(LISTED), LISTED.deaths, frozenset(), {},
        buttons=Glossary(reviewed="28/12/2026"),
    )

    assert "est écrit à la main, et relu le 28/12/2026" in night_html(LISTED, timeline=read)


@pytest.mark.parametrize("scheme", [0, 1], ids=["light", "dark"])
def test_each_source_has_a_colour_of_its_own_in_both_themes(scheme: int) -> None:
    pairs = re.findall(r"--fr-[0-6x]:light-dark\((#\w{6}),(#\w{6})\)", STYLE)

    assert len(pairs) == 8
    assert len({pair[scheme] for pair in pairs}) == 8


TIMELINE_BUDGET_BYTES = 275_000
"""What the timeline of `PAGE` may weigh, under two percent above the 270,436 bytes measured on
2026-12-28.

It is most of a night page: 15 MB of the 21 of the heaviest real night, which the owner accepted.
No test can read a real night, so this fixture stands for it."""


def test_the_timeline_stays_inside_its_byte_budget() -> None:
    weight = len(PAGE.encode("utf-8")) - len(night_html(LISTED).encode("utf-8"))

    assert weight <= TIMELINE_BUDGET_BYTES, (
        f"The timeline weighs {weight} bytes, past its budget of {TIMELINE_BUDGET_BYTES}. Look at "
        "what grew: each pull repeats it for every player. Raise the number only on purpose."
    )
````

Modify `tests/lab/openings.py`:

````diff
diff --git a/tests/lab/openings.py b/tests/lab/openings.py
index 139670fa..1091b9ac 100644
--- a/tests/lab/openings.py
+++ b/tests/lab/openings.py
@@ -16,6 +16,7 @@ from wowperf.lab.opening_model import Opening, build_opening
 from wowperf.lab.pages.render import render_night_page
 from wowperf.lab.peaks_model import NO_PEAKS, PeaksView
 from wowperf.lab.plan_model import PullPlan
+from wowperf.lab.timeline_view import TimelineView
 
 DAY = 86_400_000
 FIRST_NIGHT = 1_765_800_000_000
@@ -97,8 +98,9 @@ def night_html(
     peaks: PeaksView = NO_PEAKS,
     cooldowns: CooldownsView = NO_COOLDOWNS,
     plan: PullPlan | None = None,
+    timeline: TimelineView | None = None,
 ) -> str:
     page = build_night_page(rows, contacts)
     deaths = build_deaths(rows, page, cooldowns)
     last = None if opening.is_over else last_pull(page, deaths, plan)
-    return render_night_page(page, opening, deaths, life, last, peaks, cooldowns)
+    return render_night_page(page, opening, deaths, life, last, peaks, cooldowns, timeline)
````

Modify `tests/lab/test_deaths_page.py`:

````diff
diff --git a/tests/lab/test_deaths_page.py b/tests/lab/test_deaths_page.py
index 38f2b022..1da38f0c 100644
--- a/tests/lab/test_deaths_page.py
+++ b/tests/lab/test_deaths_page.py
@@ -717,14 +717,15 @@ def test_a_boss_that_names_no_phase_has_no_list_of_them() -> None:
 def test_the_script_looks_for_nothing_the_page_does_not_hold() -> None:
     """A name changed on one side alone would leave the page dead with no test to say so."""
     ids = set(re.findall(r'byId\("([a-z-]+)"\)', SCRIPT))
-    # The two tabs are asked for through a condition, which the pattern above does not read.
-    tabs = {"v-soiree", "v-morts"}
+    # Those of the timeline are asked for only where it is there: `test_timeline_page.py`.
+    ids -= {"la-frise", "f-frise"}
     # The page holds the script and the style, which name the same things: only its markup counts.
     markup = re.sub(r"<(script|style)\b.*?</\1>", "", PAGE, flags=re.S)
 
-    assert {"la-soiree", "les-morts", "f-tout", "f-avant", "f-apres"} <= ids
-    assert all(f'"{each}"' in SCRIPT for each in tabs)
-    assert {each for each in ids | tabs if f'id="{each}"' not in markup} == set()
+    assert {
+        "la-soiree", "les-morts", "f-tout", "f-avant", "f-apres", "v-morts", "f-soiree"
+    } <= ids
+    assert {each for each in ids if f'id="{each}"' not in markup} == set()
     for field in ("joueur", "sort", "phase"):
         assert f'id="f-{field}"' in markup
     classes = {name for value in re.findall(r' class="([^"]*)"', markup) for name in value.split()}
@@ -799,17 +800,18 @@ def test_a_click_on_a_point_shuts_the_panels_that_would_cover_its_row() -> None:
 
 def test_a_click_that_opens_another_tab_is_left_to_the_browser() -> None:
     """On every link the script answers, and before it changes anything."""
-    links = [
+    links = [function("leave")] + [
         body
         for body in re.findall(r'addEventListener\("click", (.*?)\n  \}\);', SCRIPT, re.S)
-        if 'closest("a' in body or "forget()" in body
+        if 'closest("a' in body or "forget(" in body
     ]
 
     assert len(links) == 3
+    assert 'night.addEventListener("click", leave);' in SCRIPT
     for body in links:
         [guard] = re.findall(r"if \([^\n]*elsewhere\(event\)\) { return; }", body)
         assert "preventDefault" not in body.split(guard)[0]
-        assert "forget()" not in body.split(guard)[0]
+        assert "forget(" not in body.split(guard)[0]
 
 
 def test_a_row_under_the_pointer_or_the_focus_lights_what_it_names() -> None:
@@ -864,8 +866,8 @@ def test_the_page_keeps_its_rules_and_every_address_leads_somewhere(rows: NightR
     assert_every_tooltip_is_named(html)
 
 
-RICH_NIGHT_BUDGET_BYTES = 99_500
-"""What `PAGE` may weigh, under two percent above the 97,903 bytes measured on 2026-12-26.
+RICH_NIGHT_BUDGET_BYTES = 101_000
+"""What `PAGE` may weigh, under two percent above the 99,555 bytes measured on 2026-12-28.
 
 A card costs about 50 KB on a real night, and a night has over a hundred. No test can read a real
 night, so the fixture that reaches every branch of a card stands for it. The budget is close to the
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_timeline_page.py tests/lab/test_deaths_page.py tests/lab/test_night_page.py -q --continue-on-collection-errors`
Expected: every test that writes a night page fails, `TypeError: render_night_page() takes from 4 to 7 positional arguments but 8 were given`

- [ ] **Step 3: Write the section, its style and its scripts**

Create `src/wowperf/lab/pages/timeline.html.j2`:

````jinja
{#- The night's last view, its damage second by second: the choices, one pane a pull, the panels. -#}
{% import "kit.html.j2" as kit %}
{% macro options(groups, first="") %}{% for group in groups %}<optgroup label="{{ group.label }}">{% for each in group.options %}<option value="{{ each.key }}"{{ " selected" if each.key == first }}{{ " data-tank" if each.is_tank }}{{ " data-group" if each.is_group }}>{{ each.label }}</option>{% endfor %}</optgroup>{% endfor %}{% endmacro %}
{% macro names(title, found, kind) %}
<div class="fr-row fr-{{ kind }}"><div class="fr-label"><b>{{ title }}</b></div><div class="fr-track" style="height:{{ found.height }}px"><div class="fr-band">{% for each in found.names %}<{{ "a" if each.href else "span" }}{% if each.href %} href="{{ each.href }}" draggable="false"{% endif %} class="fr-name{{ " fr-flip" if each.is_flipped }}" style="{{ "right" if each.is_flipped else "left" }}:{{ each.side }}%;top:{{ each.top }}px" data-tip="{{ each.tip_id }}"{% if each.scope %} data-player="{{ each.scope }}"{% endif %}>{{ each.text }}</{{ "a" if each.href else "span" }}>{% endfor %}</div></div></div>
{% endmacro %}
{% macro chart(each, seconds, first) %}
<div class="fr-chart" data-scope="{{ each.scope }}"{{ " hidden" if each.scope != first }}>
{% if each.said %}
<p class="note fr-said">{{ each.said }}</p>
{% else %}
<div class="fr-scale">{% for level in each.levels %}<span style="bottom:{{ level.bottom }}%">{{ level.text }}</span>{% endfor %}</div>
<div class="fr-curve">{% for level in each.levels[1:] %}<i class="fr-level" style="bottom:{{ level.bottom }}%"></i>{% endfor %}<div class="fr-band"><svg viewBox="0 0 {{ seconds }} {{ each.height }}" preserveAspectRatio="none" aria-hidden="true"><g transform="translate(0,{{ each.height }}) scale(1,-1)"><g class="fr-stack">{% for one in each.areas %}<path class="fr-{{ "x" if one.tone is none else one.tone }}" data-tip="{{ one.tip_id }}" d="{{ one.path }}"/>{% endfor %}</g><g class="fr-alone">{% for one in each.alone %}<path data-alone="{{ one.key }}" d="{{ one.path }}" hidden/>{% endfor %}</g>{% if each.kills %}<g class="fr-kill" transform="scale(1,{{ each.kills.scale }})"><use class="fr-all" href="#fr-k-{{ each.kills.scope }}"/>{% for key in each.kills["keys"] %}<use data-alone="{{ key }}" href="#fr-k-{{ each.kills.scope }}-{{ key }}" hidden/>{% endfor %}</g>{% endif %}</g></svg>{% for strip in each.strips %}<b class="fr-s" data-second="{{ strip.second }}" style="--s:{{ strip.second }}" data-tip="{{ strip.tip_id }}"></b>{% endfor %}{% for fall in each.falls %}<i class="fr-own" style="left:{{ fall.left }}%" data-tip="{{ fall.tip_id }}"></i>{% endfor %}<i class="fr-chosen"></i></div></div>
{% endif %}
</div>
{% endmacro %}
{% macro button(row) %}
<div class="fr-row"><div class="fr-label" tabindex="0" data-tip="{{ row.tip_id }}">{{ kit.icon(row.icon) }}<span><b>{{ row.player }}</b> {{ row.name }}</span></div><div class="fr-track">{% if row.is_unpressed %}<span class="fr-none">pas posé sur ce pull</span>{% endif %}<div class="fr-band">{% for mark in row.marks %}<i class="fr-tick" style="left:{{ mark.left }}%" data-tip="{{ mark.tip_id }}"></i>{% endfor %}{% for press in row.presses %}<i class="fr-back" style="left:{{ press.left }}%;width:{{ press.recharge }}%" data-tip="{{ press.tip_id }}"></i><i class="fr-up" style="left:{{ press.left }}%;width:{{ press.effect }}%" data-tip="{{ press.tip_id }}"></i>{% endfor %}</div></div></div>
{% endmacro %}
{% macro buttons(title, rows) %}{% if rows %}
<h4>{{ title }}</h4>
{% for row in rows %}{{ button(row) }}{% endfor %}
{% endif %}{% endmacro %}
{% macro pane(each, timeline, first) %}
<div class="fr-pane" data-pane="{{ each.key }}"{{ " hidden" if each.end is not none }}>
<div class="fr-under"><div class="fr-band">{% for left in timeline.blow_marks %}<i class="fr-hit" style="left:{{ left }}%;width:{{ timeline.blow_width }}%"></i>{% endfor %}{% for tick in timeline.ticks[1:] if tick.rank < 2 %}<i class="fr-line{{ " fr-ten" if tick.rank }}" style="left:{{ tick.left }}%"></i>{% endfor %}{% for left in each.openings %}<i class="fr-phase" style="left:{{ left }}%"></i>{% endfor %}{% if each.end is not none %}<i class="fr-end" style="left:{{ each.end }}%"></i>{% endif %}</div></div>
{% if timeline.blows.names %}{{ names("Gros coups", timeline.blows, "blows") }}{% endif %}
{% if each.deaths %}{{ names("Morts", each.deaths, "deaths") }}{% endif %}
<div class="fr-plots">
{#- A player's curve in a pull has no panel a second: the strips a drag reads lie under them all. -#}
{% if each.end is not none %}<div class="fr-under"><div class="fr-band">{% for second in range(timeline.seconds) %}<b class="fr-s" data-second="{{ second }}" style="--s:{{ second }}"></b>{% endfor %}</div></div>{% endif %}
{% for one in each.charts %}{{ chart(one, timeline.seconds, first) }}{% endfor %}
</div>
<div class="fr-row fr-axis"><div class="fr-label"></div><div class="fr-track"><div class="fr-band">{% for tick in timeline.ticks %}<span{% if tick.rank %} class="{{ "fr-ten" if tick.rank == 1 else "fr-five" }}"{% endif %} style="left:{{ tick.left }}%">{{ tick.clock }}</span>{% endfor %}</div></div></div>
{% if each.piles %}
<div class="fr-row"><div class="fr-label"><b>{{ "Morts du pull" if timeline.pulls == 1 else "Morts des " ~ timeline.pulls ~ " pulls" }}</b></div><div class="fr-track" style="height:{{ each.piles.height }}px"><div class="fr-band">{% for dot in each.piles.dots %}<a href="{{ dot.href }}" draggable="false" class="fr-dot{{ " fr-lost" if dot.is_loss }}" style="left:{{ dot.left }}%;bottom:{{ dot.bottom }}px" aria-label="{{ dot.label }}" data-tip="{{ dot.tip_id }}"{% if dot.scope %} data-player="{{ dot.scope }}"{% endif %}></a>{% endfor %}</div></div></div>
{% endif %}
{% if each.losses %}
<div class="fr-row"><div class="fr-label"><b>Fin des pulls</b></div><div class="fr-track"><div class="fr-band">{% for mark in each.losses %}<i class="fr-tick" style="left:{{ mark.left }}%" data-tip="{{ mark.tip_id }}"></i>{% endfor %}</div></div></div>
{% endif %}
{% if each.casts.names %}{{ names("Sorts du boss", each.casts, "casts") }}{% endif %}
{% if each.spent %}
<h4>Cooldowns de raid posés par pull</h4>
{% for side in each.spent %}
<div class="fr-row"><div class="fr-label"><b>{{ "Nous" if side.is_ours else "Kills proches" }}</b></div><div class="fr-track fr-tall"><div class="fr-band">{% for bar in side.bars %}<i class="fr-spent{{ " fr-theirs" if not side.is_ours }}" style="left:{{ bar.left }}%;width:{{ bar.width }}%;height:{{ bar.height }}%" data-tip="{{ bar.tip_id }}"></i>{% endfor %}</div></div></div>
{% endfor %}
{% endif %}
{% for his in each.own %}
<div data-scope="{{ his.scope }}" hidden>
<h4>Défensifs de {{ his.player }}</h4>
{% for row in his.rows %}{{ button(row) }}{% else %}<p class="note">Aucun défensif personnel posé cette soirée.</p>{% endfor %}
</div>
{% endfor %}
{{ buttons("Cooldowns de raid : réduction", each.reducing) }}
{{ buttons("Cooldowns de raid : soin", each.healing) }}
{% if each.lines %}
<div class="fr-under fr-over"><div class="fr-band">{% for scope, left in each.lines %}<i{% if scope %} data-player="{{ scope }}"{% endif %} style="left:{{ left }}%"></i>{% endfor %}</div></div>
{% endif %}
</div>
{% endmacro %}
{% macro view(timeline, first="st") %}
<div id="la-frise">
<section class="band">
<div class="wrap">
<h2>Dégâts et cooldowns, seconde par seconde</h2>
<p>Ce que le raid encaisse, d'où ça vient, et ce qui est posé en face. Un clic sur une mort ouvre sa fiche.</p>
<div class="fr-controls"><label>Vue <select id="fr-vue" autocomplete="off">{% for each in timeline.choices %}<option value="{{ each.key }}">{{ each.label }}</option>{% endfor %}</select></label><label>Qui <select id="fr-qui" data-first="{{ first }}" autocomplete="off">{{ options(timeline.who, first) }}</select></label><label>Source <select id="fr-source" autocomplete="off"><option value="">Toutes les sources</option>{{ options(timeline.sources) }}</select></label>{% if timeline.kills %}<label><input type="checkbox" id="fr-kills" autocomplete="off"> Trait des kills</label>{% endif %}<label><input type="checkbox" id="fr-sorts" autocomplete="off"> Sorts du boss</label><button type="button" class="tb" id="fr-tout">Tout remettre</button></div>
<div class="fr-zooms"><span>Zoom</span>{% for each in timeline.zooms %}<button type="button" class="tb" data-from="{{ each.from_second }}" data-to="{{ each.to_second }}" aria-pressed="{{ "true" if loop.first else "false" }}">{{ each.label }}</button>{% endfor %}<button type="button" class="tb" id="fr-avant" aria-label="Plus tôt">←</button><button type="button" class="tb" id="fr-apres" aria-label="Plus tard">→</button><span>ou glisse la souris sur la courbe</span></div>
{% if not timeline.kills %}
<p><b>Aucun kill de référence : le trait des kills n'est pas là, et les gros coups sont lus sur nos propres pulls.</b></p>
{% endif %}
<div class="fr-legend">{% for chip in timeline.chips %}<button type="button" class="fr-chip" data-family="{{ "tank" if chip.is_tank else "raid" }}" data-tone="{{ chip.tone }}" data-pick="{{ chip.key }}" data-tip="{{ chip.tip_id }}" aria-pressed="false"{{ " hidden" if chip.is_tank }}><i class="sw fr-{{ chip.tone }}"></i>{{ chip.name }}</button>{% endfor %}<span class="fr-chip"><i class="sw fr-x"></i>Autres</span>{% if timeline.kills %}<span class="fr-chip" id="fr-kills-key" hidden><i class="fr-stroke"></i>Kills proches</span>{% endif %}{% if timeline.blows.names %}<span class="fr-chip"><i class="sw fr-hit"></i>Gros coup</span>{% endif %}{{ kit.badge("derived") }}</div>
<div id="fr-plot" class="fr-no-kills fr-no-casts" style="--n:{{ timeline.seconds }}" data-seconds="{{ timeline.seconds }}" data-least="{{ timeline_rules.least_span }}">
{% for each in timeline.panes %}{{ pane(each, timeline, first) }}{% endfor %}
</div>
<p class="note">Une marche dure une seconde. Un trait gris vertical ouvre une phase. Un point rouge est une mort, un point creux celle qui perd le pull. Sur un pull : la barre pleine est l'effet, la barre fine la recharge de base, sans les talents.</p>
</div>
</section>
<svg width="0" height="0" class="fr-defs" aria-hidden="true"><defs>{% for each in timeline.kill_lines %}<path id="fr-k-{{ each.key }}" d="{{ each.path }}"/>{% endfor %}</defs></svg>
</div>
{% endmacro %}
{% macro method(timeline) %}
<li><b>La frise : les dégâts.</b> Ce que les joueurs ont perdu et ce que leurs boucliers ont pris à leur place, seconde par seconde, donc après toute réduction. Sur la soirée, la courbe est la moyenne de nos pulls encore en jeu, tant qu'il y en a au moins {{ timeline_rules.least_pulls }} ; pour un joueur, des pulls où il était. {% if timeline.kills %}Le trait des kills est la même moyenne sur les {{ timeline.kills }} kills proches ; pour un joueur, celle d'un joueur de son rôle.{% endif %} Chaque pull s'arrête à sa perte.</li>
<li><b>La frise : un gros coup.</b> Une seconde où le raid, sans les tanks, prend au moins {{ timeline_rules.blow_times }} fois ce qu'il prend dans sa seconde médiane, {{ "chez les kills proches" if timeline.kills else "dans nos propres pulls" }}. Ceux qui se suivent à {{ timeline_rules.join_seconds }} s au plus font un seul groupe, qui porte le nom de la source qui nous y prend le plus. Ce n'est pas un pic : « Prêts au pic ? » demande un seul sort qui frappe la moitié du raid à la fois.</li>
<li><b>La frise : les cooldowns.</b> L'effet d'un bouton est celui de même nom que le journal montre commencer avec l'appui. Là où il n'en montre aucun, l'appui est un simple trait, et son infobulle le dit. Un effet déjà là à l'ouverture compte comme posé avant le pull. « Pas posé sur ce pull » ne dit pas que le bouton était prêt : la fiche d'une mort le dit, à cet instant. Ce que fait un bouton est écrit à la main{% if timeline.reviewed %}, et relu le {{ timeline.reviewed }}{% else %} ; hors défensifs, ces phrases n'ont pas encore été relues par le raid leader{% endif %}.</li>
<li><b>La frise : les sorts du boss.</b> Les sorts à temps d'incantation que voient au moins {{ timeline_rules.least_pulls }} de nos pulls. Deux débuts à {{ timeline_rules.cast_apart_seconds }} s au plus font une marque ; sur la soirée, elle est au moment médian de son tour.</li>
<li><b>Ce que la frise ne dit pas.</b> Que des cooldowns sont partis trop tôt ou trop tard, ce qu'auraient été les dégâts sans eux, ni les soins : le lab ne garde que ceux qui précèdent une mort.</li>
{% endmacro %}
{% macro tips(timeline) %}
{% for each in timeline.panels %}{% call kit.tip(each.tip_id) %}<b>{{ kit.icon(each.icon) }}{{ each.title }}</b>{% for line in each.lines %}<br>{{ line }}{% endfor %}{% endcall %}

{% endfor %}
{% endmacro %}
````

Create `src/wowperf/lab/pages/timeline.css`:

````css
#la-frise{--fr-0:light-dark(#a5bfdf,#3f618f);--fr-1:light-dark(#ee6420,#ff8547);--fr-2:light-dark(#00a585,#1fd6b4);--fr-3:light-dark(#e39a00,#ffc02e);--fr-4:light-dark(#e2609a,#ff78ad);--fr-5:light-dark(#008a17,#4fd05a);--fr-6:light-dark(#6a4ce2,#b7a8ff);--fr-x:light-dark(#c9ced6,#7b8492);--fr-dead:light-dark(#cc3233,#ff7b72);--fr-label:210px}
.fr-0{fill:var(--fr-0);background:var(--fr-0)}
.fr-1{fill:var(--fr-1);background:var(--fr-1)}
.fr-2{fill:var(--fr-2);background:var(--fr-2)}
.fr-3{fill:var(--fr-3);background:var(--fr-3)}
.fr-4{fill:var(--fr-4);background:var(--fr-4)}
.fr-5{fill:var(--fr-5);background:var(--fr-5)}
.fr-6{fill:var(--fr-6);background:var(--fr-6)}
.fr-x{fill:var(--fr-x);background:var(--fr-x)}
.fr-controls{position:sticky;top:46px;z-index:4;background:var(--bg);border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:8px 18px;padding:10px 0;margin-bottom:12px}
.fr-controls label{display:flex;gap:8px;align-items:center;font-size:14px;color:var(--ink2)}
.fr-controls select{font:inherit;font-size:14px;color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:5px 8px;max-width:260px}
.fr-zooms{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:12px;font-size:14px;color:var(--ink2)}
.fr-zooms .tb{font-size:13px;padding:3px 11px}
.fr-legend{display:flex;flex-wrap:wrap;gap:4px 6px;align-items:center;margin-bottom:10px}
.fr-chip{font:inherit;font-size:13px;color:var(--ink2);background:none;border:1px solid transparent;border-radius:6px;padding:2px 7px;white-space:nowrap}
button.fr-chip{cursor:pointer}
button.fr-chip:hover{border-color:var(--rule)}
button.fr-chip[aria-pressed=true]{border-color:var(--ink);color:var(--ink)}
.fr-stroke{display:inline-block;width:16px;border-top:2px solid var(--ink);margin-right:6px;vertical-align:4px}
.fr-pane{position:relative;overflow:hidden;padding-bottom:4px}
.fr-pane h4{position:relative;font-size:13px;margin:14px 0 4px}
.fr-under{position:absolute;left:var(--fr-label);right:0;top:0;bottom:0}
.fr-under i{position:absolute;top:0;bottom:0}
.fr-over{pointer-events:none}
.fr-over i{border-left:2px solid var(--fr-dead);opacity:.75}
.fr-band{position:absolute;top:0;bottom:0;left:calc(var(--o,0)*-1%);width:calc(var(--z,1)*100%)}
.fr-under,.fr-curve,.fr-track{overflow-x:clip}
.fr-hit{background:light-dark(#fdeecb,#2b2618)}
.fr-line{border-left:1px solid var(--line)}
.fr-phase{border-left:2px solid var(--ink2)}
.fr-end{right:0;background:repeating-linear-gradient(135deg,transparent 0 6px,var(--line) 6px 7px);border-left:2px solid var(--ink)}
#fr-plot .fr-ten,#fr-plot .fr-five{display:none}
#fr-plot.fr-near .fr-ten,#fr-plot.fr-close .fr-five{display:block}
.fr-plots{position:relative}
.fr-chart,.fr-row{position:relative;display:grid;grid-template-columns:var(--fr-label) minmax(0,1fr)}
.fr-said{grid-column:2;padding:24px 8px}
.fr-scale{position:relative;height:320px;font-size:12px;color:var(--ink2)}
.fr-scale span{position:absolute;right:8px;transform:translateY(50%);white-space:nowrap}
.fr-curve{position:relative;height:320px;border-bottom:1px solid var(--ink2);touch-action:pan-y}
.fr-curve svg{position:absolute;inset:0;width:100%;height:100%}
.fr-level{position:absolute;left:0;right:0;border-top:1px solid var(--line)}
.fr-s{position:absolute;top:0;bottom:0;left:calc(var(--s)*100%/var(--n));width:calc(100%/var(--n))}
.fr-s[data-tip]:hover::after{content:"";position:absolute;left:50%;top:0;height:3000px;border-left:1px solid var(--ink);pointer-events:none}
.fr-own{position:absolute;top:0;bottom:0;border-left:2px dashed var(--ink)}
.fr-defs{position:absolute}
/* A path drawn by a use is styled where it is drawn: a rule on what holds it would not reach it. */
[id^=fr-k-]{fill:none;stroke:var(--ink);stroke-width:1.25;stroke-linejoin:round;vector-effect:non-scaling-stroke}
.fr-kill{pointer-events:none}
.fr-one .fr-stack{opacity:.16}
.fr-one .fr-all{display:none}
.fr-alone path{fill:var(--tone,var(--ink2))}
.fr-no-kills .fr-kill,.fr-no-casts .fr-casts{display:none}
.fr-chosen{display:none;position:absolute;top:0;bottom:0;left:calc(var(--a)*100%/var(--n));width:calc((var(--b) - var(--a))*100%/var(--n));background:color-mix(in srgb,var(--ink) 14%,transparent);border:solid var(--ink);border-width:0 1px;pointer-events:none}
.fr-drag{cursor:col-resize;user-select:none}
.fr-drag .fr-chosen{display:block}
.fr-row{align-items:center;min-height:26px;border-top:1px solid color-mix(in srgb,var(--line) 60%,transparent)}
.fr-label{font-size:13px;color:var(--ink2);padding-right:8px;display:flex;align-items:center;overflow:hidden}
.fr-label b{color:var(--ink);font-weight:600}
.fr-label span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fr-label .ic{flex:none}
.fr-label[tabindex]{cursor:help}
.fr-label[tabindex]:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}
.fr-track{position:relative;height:26px}
.fr-tall{height:48px}
.fr-axis{border:0;min-height:22px}
.fr-axis .fr-track{height:22px;font-size:12px;color:var(--ink2)}
.fr-axis span{position:absolute;top:2px;transform:translateX(-50%)}
.fr-axis span:first-child{transform:none}
.fr-name{position:absolute;height:16px;font-size:11.5px;line-height:16px;padding-left:4px;border-left:2px solid var(--ink2);white-space:nowrap;color:var(--ink2);text-decoration:none}
.fr-flip{border-left:0;border-right:2px solid var(--ink2);padding:0 4px 0 0}
.fr-blows .fr-name{color:var(--ink);font-weight:600;border-color:light-dark(#d9a21b,#ffc02e)}
.fr-deaths .fr-name{color:var(--fr-dead);font-weight:600;border-color:var(--fr-dead)}
.fr-deaths .fr-name:hover{text-decoration:underline}
.fr-tick{position:absolute;top:4px;height:18px;width:3px;margin-left:-1px;border-radius:1px;background:var(--ink);opacity:.4}
.fr-tick:hover{opacity:1}
.fr-tick::after{content:"";position:absolute;inset:-4px -3px}
.fr-back{position:absolute;top:10px;height:6px;background:var(--fr-x);opacity:.65;border-radius:0 3px 3px 0}
.fr-up{position:absolute;top:5px;height:16px;background:var(--ink);border-radius:3px}
.fr-none{position:absolute;left:8px;font-size:12px;font-style:italic;color:var(--ink2);line-height:26px}
.fr-spent{position:absolute;bottom:0;border-right:1px solid var(--bg);border-radius:2px 2px 0 0;background:var(--ink)}
.fr-theirs{background:var(--ink2);opacity:.75}
.fr-dot{position:absolute;width:7px;height:7px;margin-left:-3.5px;border-radius:50%;background:var(--fr-dead)}
.fr-dot::after{content:"";position:absolute;inset:-1px -3px}
.fr-lost{background:var(--bg);box-shadow:inset 0 0 0 2px var(--fr-dead)}
.fr-dot:hover,.fr-dot:focus-visible,.fr-dot.vu,.fr-name.vu{outline:2px solid var(--ink);outline-offset:1px;border-radius:50%;z-index:3}
.fr-name.vu{border-radius:0}
.fr-player [data-player]:not(.fr-his){opacity:.5}
.fr-player .fr-over [data-player]:not(.fr-his){opacity:.25}
@media(max-width:700px){ #la-frise{--fr-label:120px}}
````

Create `src/wowperf/lab/pages/views.js`:

````javascript
// The views of the page, one on screen at a time. A tab of the bar names its view by its address.
// A click may leave the pointer over what is gone: its tooltip goes with it, as on Escape.
var showView = function (id) {
  [].slice.call(document.querySelectorAll(".nav a")).forEach(function (tab) {
    var name = tab.getAttribute("href").slice(1);
    document.getElementById(name).hidden = name !== id;
    if (name === id) {
      tab.setAttribute("aria-current", "page");
    } else {
      tab.removeAttribute("aria-current");
    }
  });
  document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
};
````

Create `src/wowperf/lab/pages/timeline.js`:

````javascript
(function () {
  var byId = function (id) { return document.getElementById(id); };
  var all = function (what, from) {
    return [].slice.call((from || document).querySelectorAll(what));
  };
  var timeline = byId("la-frise");
  var plot = byId("fr-plot");
  var pane = byId("fr-vue");
  var who = byId("fr-qui");
  var source = byId("fr-source");
  var kills = byId("fr-kills");
  var casts = byId("fr-sorts");
  var chips = all("[data-pick]");
  var zooms = all("[data-from]");
  var whole = +plot.getAttribute("data-seconds");
  var least = +plot.getAttribute("data-least");
  var from = 0;
  var to = whole;
  var drag = null;

  // Show one pane, one scope and one source of what is drawn, and mark what is the player's.
  function apply() {
    all(".fr-pane", plot).forEach(function (each) {
      each.hidden = each.getAttribute("data-pane") !== pane.value;
      if (each.hidden) { return; }
      all("[data-scope]", each).forEach(function (one) {
        one.hidden = one.getAttribute("data-scope") !== who.value;
      });
      all("[data-alone]", each).forEach(function (one) {
        // An SVG element has no hidden property: the attribute alone holds it.
        if (one.getAttribute("data-alone") === source.value) {
          one.removeAttribute("hidden");
        } else {
          one.setAttribute("hidden", "");
        }
      });
    });
    var chosen = who.options[who.selectedIndex];
    plot.classList.toggle("fr-one", !!source.value);
    plot.classList.toggle("fr-player", !chosen.hasAttribute("data-group"));
    all("[data-player]", plot).forEach(function (each) {
      each.classList.toggle("fr-his", each.getAttribute("data-player") === who.value);
    });
    var family = chosen.hasAttribute("data-tank") ? "tank" : "raid";
    var tone = "var(--ink2)";
    chips.forEach(function (chip) {
      chip.hidden = chip.getAttribute("data-family") !== family;
      var on = !chip.hidden && chip.getAttribute("data-pick") === source.value;
      chip.setAttribute("aria-pressed", on ? "true" : "false");
      if (on) { tone = "var(--fr-" + chip.getAttribute("data-tone") + ")"; }
    });
    plot.style.setProperty("--tone", tone);
    if (kills) {
      plot.classList.toggle("fr-no-kills", !kills.checked);
      byId("fr-kills-key").hidden = !kills.checked;
    }
    plot.classList.toggle("fr-no-casts", !casts.checked);
  }
  // Every row holds its marks in one band: the zoom widens it and slides it, by two numbers.
  function zoom(low, high) {
    var span = Math.min(whole, Math.max(least, high - low));
    from = Math.min(whole - span, Math.max(0, low));
    to = from + span;
    plot.style.setProperty("--z", whole / span);
    plot.style.setProperty("--o", 100 * from / span);
    plot.classList.toggle("fr-near", span <= 150);
    plot.classList.toggle("fr-close", span <= 60);
    zooms.forEach(function (each) {
      var on = +each.getAttribute("data-from") === from && +each.getAttribute("data-to") === to;
      each.setAttribute("aria-pressed", on ? "true" : "false");
    });
    byId("fr-avant").disabled = from <= 0;
    byId("fr-apres").disabled = to >= whole;
    // What was under the pointer has moved: its tooltip goes.
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
  }
  function slide(by) { zoom(from + by * (to - from) / 2, to + by * (to - from) / 2); }
  // The curve has a strip a second, which carries its number: the script asks for no position.
  function second(event) {
    var strip = document.elementsFromPoint(event.clientX, event.clientY).filter(function (each) {
      return each.hasAttribute("data-second");
    })[0];
    return strip ? +strip.getAttribute("data-second") : null;
  }
  function stop() {
    drag = null;
    plot.classList.remove("fr-drag");
  }

  [pane, who, source, casts].concat(kills || []).forEach(function (each) {
    each.addEventListener("change", apply);
  });
  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      var pick = chip.getAttribute("data-pick");
      source.value = source.value === pick ? "" : pick;
      apply();
    });
  });
  zooms.forEach(function (each) {
    each.addEventListener("click", function () {
      zoom(+each.getAttribute("data-from"), +each.getAttribute("data-to"));
    });
  });
  byId("fr-avant").addEventListener("click", function () { slide(-1); });
  byId("fr-apres").addEventListener("click", function () { slide(1); });
  byId("fr-tout").addEventListener("click", function () {
    pane.selectedIndex = 0;
    who.value = who.getAttribute("data-first");
    source.value = "";
    casts.checked = false;
    if (kills) { kills.checked = false; }
    apply();
    zoom(0, whole);
  });
  plot.addEventListener("pointerdown", function (event) {
    if (event.button !== 0 || !event.target.closest(".fr-curve")) { return; }
    var at = second(event);
    if (at === null) { return; }
    event.preventDefault();
    drag = { at: at, to: at };
  });
  document.addEventListener("pointermove", function (event) {
    if (!drag) { return; }
    var at = second(event);
    if (at === null || at === drag.to) { return; }
    drag.to = at;
    plot.style.setProperty("--a", Math.min(drag.at, drag.to));
    plot.style.setProperty("--b", Math.max(drag.at, drag.to) + 1);
    plot.classList.add("fr-drag");
  });
  document.addEventListener("pointerup", function () {
    if (!drag) { return; }
    var was = drag;
    stop();
    if (was.to !== was.at) { zoom(Math.min(was.at, was.to), Math.max(was.at, was.to) + 1); }
  });
  document.addEventListener("pointercancel", stop);
  apply();
  zoom(0, whole);

  // A night where nobody died has two views, and no other script to show one by the address.
  if (!byId("les-morts")) {
    var go = function () {
      var named = byId(location.hash.slice(1));
      var on = timeline.contains(named);
      if (on === timeline.hidden) { showView(on ? "la-frise" : "la-soiree"); }
      if (named && named !== timeline) { named.scrollIntoView(); }
    };
    window.addEventListener("hashchange", go);
    showView("la-soiree");
    go();
  }
})();
````

Modify `src/wowperf/lab/pages/deaths.html.j2`:

````diff
diff --git a/src/wowperf/lab/pages/deaths.html.j2 b/src/wowperf/lab/pages/deaths.html.j2
index 4824d76e..8e207de4 100644
--- a/src/wowperf/lab/pages/deaths.html.j2
+++ b/src/wowperf/lab/pages/deaths.html.j2
@@ -2,8 +2,8 @@
 {% import "kit.html.j2" as kit %}
 {% macro player_link(deaths, name, server) %}{% set key = deaths.player_keys.get((name, server)) if deaths %}{% if key %}<a {{ kit.only(player=key) }}>{{ name }}</a>{% else %}{{ name }}{% endif %}{% endmacro %}
 {% macro block_link(deaths, row) %}{% set found = deaths.measured.get(row.measure) if deaths %}{% if found %}<p class="see"><a {{ kit.only(killer=row.ability_id, phase=found.phase) }}>{% if found.deaths == 1 %}Voir cette mort{% else %}Voir ces {{ found.deaths }} morts une par une{% endif %}</a></p>{% endif %}{% endmacro %}
-{% macro bar(deaths) %}
-<nav class="nav" aria-label="Les deux vues de la page"><div><a href="#la-soiree" id="v-soiree">La soirée</a><a href="#les-morts" id="v-morts">Les morts <span class="cnt">{{ deaths.deaths }}</span></a></div></nav>
+{% macro bar(deaths, timeline=none) %}
+<nav class="nav" aria-label="Les vues de la page"><div><a href="#la-soiree" id="v-soiree">La soirée</a>{% if deaths %}<a href="#les-morts" id="v-morts">Les morts <span class="cnt">{{ deaths.deaths }}</span></a>{% endif %}{% if timeline %}<a href="#la-frise" id="v-frise">La frise</a>{% endif %}</div></nav>
 {% endmacro %}
 {% macro state_label(line, own) %}{% if line.state == "ready" %}Prêt, pas pressé{% elif line.state == "unseen" %}Pas touché du pull{% elif line.state == "held" %}Encore actif{% elif line.state == "faded" %}Terminé avant le coup{% elif line.state == "pressed" %}{{ "Pressé juste avant" if own else "Donné juste avant" }}{% elif line.state == "cooldown" %}En recharge{% else %}On ne sait pas{% endif %}{% endmacro %}
 {% macro since(state, seconds) %}{% if seconds %}{% if state == "ready" %} · depuis {{ seconds }}{% elif state == "cooldown" %} · encore {{ seconds }}{% else %} · il y a {{ seconds }}{% endif %}{% endif %}{% endmacro %}
@@ -129,7 +129,7 @@
 </article>
 {% endmacro %}
 {% macro picker(label, id, every, choices) %}<label>{{ label }} <select id="{{ id }}" autocomplete="off"><option value="">{{ every }}</option>{% for choice in choices %}<option value="{{ choice.key }}">{{ choice.label }}</option>{% endfor %}</select></label>{% endmacro %}
-{% macro view(deaths, page) %}
+{% macro view(deaths, page, timeline=none) %}
 <div id="les-morts">
 <section class="band">
 <div class="wrap">
@@ -151,7 +151,7 @@
 <p class="tot"></p>
 </nav>
 <div>
-<p class="pn"><button type="button" class="tb" id="f-avant">← Précédente</button><button type="button" class="tb" id="f-apres">Suivante →</button><a href="#la-soiree">Revenir à la soirée</a></p>
+<p class="pn"><button type="button" class="tb" id="f-avant">← Précédente</button><button type="button" class="tb" id="f-apres">Suivante →</button><a href="#la-soiree" id="f-soiree">Revenir à la soirée</a>{% if timeline %}<a href="#la-frise" id="f-frise" hidden>Revenir à la frise</a>{% endif %}</p>
 {% for pull in deaths.pulls %}
 {% for card in pull.cards %}
 {{ draw(card, pull, page) }}
````

Modify `src/wowperf/lab/pages/deaths.js`:

````diff
diff --git a/src/wowperf/lab/pages/deaths.js b/src/wowperf/lab/pages/deaths.js
index 767c79eb..e7cfb573 100644
--- a/src/wowperf/lab/pages/deaths.js
+++ b/src/wowperf/lab/pages/deaths.js
@@ -3,6 +3,8 @@
   var all = function (what) { return [].slice.call(document.querySelectorAll(what)); };
   var night = byId("la-soiree");
   var deaths = byId("les-morts");
+  // A night being followed has no timeline.
+  var timeline = byId("la-frise");
   var rows = all("[data-mort]");
   var heads = all(".pl");
   var buttons = all(".tbs button");
@@ -82,15 +84,14 @@
     only[field] = value;
     settle();
   }
-  function view(which) {
-    night.hidden = which !== night;
-    deaths.hidden = which !== deaths;
-    byId(which === night ? "v-soiree" : "v-morts").setAttribute("aria-current", "page");
-    byId(which === night ? "v-morts" : "v-soiree").removeAttribute("aria-current");
-  }
-  function forget() {
+  // The view a card was opened from is the one its link goes back to.
+  function forget(link) {
     if (from) { from.classList.remove("vu"); }
-    from = null;
+    from = link || null;
+    if (timeline) {
+      byId("f-frise").hidden = !timeline.contains(from);
+      byId("f-soiree").hidden = timeline.contains(from);
+    }
   }
   // A click with one of these keys opens another tab, and changes nothing in this one.
   function elsewhere(event) { return event.ctrlKey || event.metaKey || event.shiftKey; }
@@ -105,13 +106,15 @@
     marked.classList.add("ici");
     marked.blur();
   }
-  // The address says what is on screen: a card, a row of its events, the deaths, or the night.
+  // The address says what is on screen: a card, a row of its events, the deaths, the timeline, or
+  // the night.
   function go() {
     var id = location.hash.slice(1);
     var named = byId(id);
     var row = rows.filter(function (each) { return card(each).contains(named); })[0];
+    var home = timeline && timeline.contains(named) ? timeline : night;
     if (row || id === "les-morts") {
-      view(deaths);
+      showView("les-morts");
       if (row && row.hidden) { only = {}; apply(); }
       pick(row || open);
       if (row && named.closest("details")) {
@@ -122,14 +125,14 @@
       } else {
         window.scrollTo(0, 0);
       }
-    } else if (night.hidden) {
-      view(night);
-      if (from) {
+    } else if (home.hidden) {
+      showView(home.id);
+      if (home.contains(from)) {
         from.scrollIntoView({ block: "center" });
         from.classList.add("vu");
       } else {
-        // The address may name a part of the night, which could not be scrolled to while hidden.
-        if (named && named !== night && night.contains(named)) {
+        // The address may name a part of the view, which could not be scrolled to while hidden.
+        if (named && named !== home && home.contains(named)) {
           named.scrollIntoView();
         } else {
           window.scrollTo(0, 0);
@@ -146,11 +149,11 @@
       go();
     }
   }
-  night.addEventListener("click", function (event) {
+  // A link of the night or of the timeline that leads to the deaths.
+  function leave(event) {
     var clicked = event.target.closest("a[href='#les-morts'],a[href^='#mort-']");
     if (!clicked || elsewhere(event)) { return; }
-    forget();
-    from = clicked;
+    forget(clicked);
     if (clicked.getAttribute("href") === "#les-morts") {
       fields.forEach(function (field) {
         only[field] = clicked.getAttribute("data-only-" + field);
@@ -158,7 +161,9 @@
       pick(null);
       apply();
     }
-  });
+  }
+  night.addEventListener("click", leave);
+  if (timeline) { timeline.addEventListener("click", leave); }
   // The tab says every death, so it opens them all, and no link of the night is left from.
   byId("v-morts").addEventListener("click", function (event) {
     if (elsewhere(event)) { return; }
@@ -230,7 +235,7 @@
     if (marked) { marked.blur(); }
   });
   all(".mort").forEach(function (each) { each.hidden = true; });
-  view(night);
+  showView("la-soiree");
   apply();
   go();
 })();
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
diff --git a/src/wowperf/lab/pages/night.html.j2 b/src/wowperf/lab/pages/night.html.j2
index 84fbdf52..2802e1f5 100644
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -6,6 +6,7 @@
 {% import "deaths.html.j2" as death %}
 {% import "boss_life.html.j2" as boss_life %}
 {% import "last_pull.html.j2" as last_pull %}
+{% import "timeline.html.j2" as frise %}
 <!DOCTYPE html>
 <html lang="fr">
 <head>
@@ -21,14 +22,17 @@
 {% include "cooldowns.css" %}
 {% include "deaths.css" %}
 {% include "boss_life.css" %}
+{% if timeline %}
+{% include "timeline.css" %}
+{% endif %}
 {% for mechanic in mechanics %}
 {% include mechanic.name ~ "/style.css" %}
 {% endfor %}
 </style>
 </head>
 <body>
-{% if deaths %}
-{{ death.bar(deaths) }}
+{% if deaths or timeline %}
+{{ death.bar(deaths, timeline) }}
 {% endif %}
 <div id="la-soiree">
 <header class="band" id="haut">
@@ -180,6 +184,9 @@
 {{ peak.method(peaks) }}
 {% endif %}
 {{ raid.method(cooldowns) }}
+{% if timeline %}
+{{ frise.method(timeline) }}
+{% endif %}
 {{ kit.tooltips_method(page.reviewed, mobs=life.mobs) }}
 <li><b>Chiffres.</b> Une médiane et sa plage, sur les pulls du boss à la difficulté de son premier pull. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas. Exploratoire : requête écrite en séance, non testée.</li>
 {% for section in page.mechanics if section.view is not none %}
@@ -192,7 +199,10 @@
 <footer class="band"><div class="wrap"><p class="note">{% if last %}Page écrite par <code>wowperf lab follow</code>, qui suit le rapport en direct, depuis la base locale du lab.{% else %}Page écrite hors ligne par <code>wowperf lab night</code>, depuis la base locale du lab.{% endif %}</p></div></footer>
 </div>
 {% if deaths %}
-{{ death.view(deaths, page) }}
+{{ death.view(deaths, page, timeline) }}
+{% endif %}
+{% if timeline %}
+{{ frise.view(timeline) }}
 {% endif %}
 <div class="tips">
 {{ start.tips(opening) }}
@@ -221,6 +231,9 @@
 {% if deaths %}
 {{ death.tips(deaths, page) }}
 {% endif %}
+{% if timeline %}
+{{ frise.tips(timeline) }}
+{% endif %}
 {% macro places(deaths) %}{% for each in deaths %}<br>pull {{ each.attempt }} à {{ each.clock }}, {{ kit.ability_label(each.ability, each.death_class) }}{% if each.enough is not none %} : {% if each.enough %}aurait suffi{% else %}trop peu{% endif %}{% endif %}{% endfor %}{% endmacro %}
 {% for each in page.defensive_tips.values() %}
 {% call kit.tip(each.tip_id) %}<b>{{ each.name }}</b> · {{ kit.badge_word("inferred") }}{% if each.ready or each.untouched %}, sur cette soirée{% endif %}{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.reductions %}<br>Réduction, d'après ses coups reçus ces semaines-là : {{ each.reductions | join(" ou ") }}, talents compris{% elif each.reductions is not none %}<br>Réduction : pas assez de coups comparables pour la calculer{% endif %}{% if each.cooldowns %}<br>Recharge de base : {{ each.cooldowns | join(" ou ") }}, sans les talents{% endif %}{% if each.ready %}<br>Prêt à {{ each.ready | length }} mort{{ "s" if each.ready | length > 1 }} :{{ places(each.ready) }}{% endif %}{% if each.untouched %}<br>Pas touché du pull à {{ each.untouched | length }} mort{{ "s" if each.untouched | length > 1 }} :{{ places(each.untouched) }}{% endif %}{% if each.judged %}<br>« Aurait suffi » et « trop peu » : contre le coup fatal seul, pas contre le suivant.{% endif %}{% endcall %}
@@ -237,9 +250,15 @@
 </div>
 <script>
 {% include "base/tips.js" %}
+{% if deaths or timeline %}
+{% include "views.js" %}
+{% endif %}
 {% if deaths %}
 {% include "deaths.js" %}
 {% endif %}
+{% if timeline %}
+{% include "timeline.js" %}
+{% endif %}
 {% if last %}
 {% include "follow.js" %}
 {% endif %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
diff --git a/src/wowperf/lab/pages/render.py b/src/wowperf/lab/pages/render.py
index edd2b023..0919efd1 100644
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -28,6 +28,8 @@ from wowperf.lab.plan_model import PLAN_RULES
 from wowperf.lab.player_model import PlayerPage
 from wowperf.lab.player_moves import PlayerOpening
 from wowperf.lab.reductions import REDUCTION_RULES
+from wowperf.lab.timeline_model import TIMELINE_RULES
+from wowperf.lab.timeline_view import TimelineView
 
 PAGES_DIR = Path(__file__).parent
 
@@ -95,6 +97,7 @@ def _environment(plugged: tuple[Mechanic[Any, Any], ...]) -> Environment:
     made.globals["peak_rules"] = PEAK_RULES
     made.globals["cooldown_rules"] = COOLDOWN_RULES
     made.globals["plan_rules"] = PLAN_RULES
+    made.globals["timeline_rules"] = TIMELINE_RULES
     made.tests["zero"] = is_zero
     made.filters["icon_name"] = icon_name
     made.filters["cut_at"] = cut_at
@@ -104,17 +107,18 @@ def _environment(plugged: tuple[Mechanic[Any, Any], ...]) -> Environment:
 def render_night_page(
     page: NightPage, opening: Opening, deaths: DeathsView | None, life: BossLifeView,
     last: LastPull | None = None, peaks: PeaksView = NO_PEAKS,
-    cooldowns: CooldownsView = NO_COOLDOWNS,
+    cooldowns: CooldownsView = NO_COOLDOWNS, timeline: TimelineView | None = None,
 ) -> str:
     """One self-contained page: one inline script that only shows, hides and places what is on
     it. `deaths` is its second view, None on a night with no death to show, and `life` its
     section on the boss's life. `last` is the pull that just ended, None unless the night is
     being followed: the page then opens on it, and its script also reads the page again.
     `peaks` is its section on who was ready, drawn where the night has a peak, and `cooldowns` the
-    one on the raid's cooldowns, drawn where one was pressed or a plan asks for one."""
+    one on the raid's cooldowns, drawn where one was pressed or a plan asks for one. `timeline` is
+    the last view, None on a night being followed or with no pull to draw."""
     return with_icon_rules(environment().get_template("night.html.j2").render(
         page=page, opening=opening, deaths=deaths, life=life, last=last, peaks=peaks,
-        cooldowns=cooldowns,
+        cooldowns=cooldowns, timeline=timeline,
     ))
 
 
````

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_timeline_page.py tests/lab/test_deaths_page.py tests/lab/test_night_page.py -q`
Expected: 165 passed. Then the check every task runs.

- [ ] **Step 5: Commit**

Add the eleven files by name, then commit with the subject `Add the timeline to the night page as its third view`.

---

### Task 6: Write it with the night

`lab night` reads and builds the timeline of a night that is over (design §8 and §12, choice 1). `lab follow` hands
`is_over=False` while it follows, and its page has none.

**Files:**
- Modify: `src/wowperf/lab/night.py`
- Test (modify): `tests/lab/test_night_opening.py`

**Interfaces:**
- Consumes: `read_timeline`, `build_timeline`, `render_night_page(..., timeline)`, `load_spell_sentences`
- Produces: `write_night_page`, whose signature does not move

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_night_opening.py`:

````diff
diff --git a/tests/lab/test_night_opening.py b/tests/lab/test_night_opening.py
index 201b0134..6a5b62c9 100644
--- a/tests/lab/test_night_opening.py
+++ b/tests/lab/test_night_opening.py
@@ -12,6 +12,7 @@ import pytest
 from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.rows import (
     ENCOUNTER,
+    PULL_MS,
     death,
     fight,
     player,
@@ -198,6 +199,34 @@ def test_a_peak_nothing_keeps_has_no_section_and_no_measure(lab: Path) -> None:
     assert "la page n'a pas de bloc « Prêts au pic ? »" in " ".join(visible_text(html).split())
 
 
+def test_a_night_that_is_over_has_its_timeline_and_one_being_followed_has_not(lab: Path) -> None:
+    over = html_of(write(lab))
+    followed = html_of(
+        write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=False)
+    )
+
+    assert '<div id="la-frise">' in over and 'href="#la-frise"' in over
+    assert 'data-pane="nuit"' in over and "Trait des kills" in over
+    assert_self_contained(over)
+    assert_every_tooltip_is_named(over)
+    assert '<div id="la-frise">' not in followed
+    assert_self_contained(followed, followed=True)
+
+
+def test_a_defensive_on_the_timeline_opens_its_sentence(lab: Path) -> None:
+    con = connect(lab / "lab.duckdb")
+    put(con, "casts", {
+        "report_code": "n4", "fight_id": 1, "seq": 1, "ts": PULL_MS + 5_000,
+        "event_type": "cast", "source_id": 11, "ability_id": 11426,
+    })
+    con.close()
+
+    html = html_of(write(lab))
+
+    named = set(re.findall(r'class="fr-label"[^>]*data-tip="([^"]+)">.*? Ice Barrier<', html))
+    assert named and all("Un bouclier qui absorbe" in tip_text(html, each) for each in named)
+
+
 def test_while_a_night_is_followed_the_peaks_are_drawn_and_their_measure_not_judged(
     lab: Path,
 ) -> None:
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_night_opening.py -q`
Expected: the two new tests fail and 105 pass; it takes up to two minutes in one process

- [ ] **Step 3: Read it inside the connection, build it after**

Modify `src/wowperf/lab/night.py`:

````diff
diff --git a/src/wowperf/lab/night.py b/src/wowperf/lab/night.py
index d578c562..13b402c1 100644
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -29,7 +29,12 @@ from wowperf.lab.cooldown_rows import read_cooldowns, with_cooldowns
 from wowperf.lab.cooldowns_model import build_cooldowns
 from wowperf.lab.database import Connection, records
 from wowperf.lab.defensive_tips import NO_DEFENSIVES
-from wowperf.lab.glossary import NO_GLOSSARY, Glossary, load_defensive_sentences
+from wowperf.lab.glossary import (
+    NO_GLOSSARY,
+    Glossary,
+    load_defensive_sentences,
+    load_spell_sentences,
+)
 from wowperf.lab.last_pull import last_pull
 from wowperf.lab.level import kills_near
 from wowperf.lab.measures import NightMeasures
@@ -59,6 +64,8 @@ from wowperf.lab.reductions import read_fatal_blows, read_removed
 from wowperf.lab.sections import read_mechanics
 from wowperf.lab.spell_facts import read_spells
 from wowperf.lab.store import StoreError, connect
+from wowperf.lab.timeline_model import build_timeline
+from wowperf.lab.timeline_rows import read_timeline
 
 OURS = "report_code = ? AND side = 'ours' AND encounter_id = ? AND difficulty = ?"
 """The page's scope: one report, our side, one boss, one difficulty. No other guild's row
@@ -362,6 +369,7 @@ def write_night_page(
         contacts = build_contacts(read_contacts(con, measures), is_over=is_over)
         lives = read_life(con, measures)
         lexicon = read_lexicon(con, rows.glossary, defensive_sentences)
+        seconds = read_timeline(con, measures, cooldowns, base_defensives) if is_over else None
         earlier = [
             read_key_figures(con, night.report_code, chosen.encounter_id, rows.difficulty)
             for night in measures.nights[:-1]
@@ -395,7 +403,12 @@ def write_night_page(
         peaks, {pull.fight_id: pull.attempt for pull in page.pulls}, base_defensives,
         defensive_sentences,
     )
-    put_page(path, render_night_page(page, opening, deaths, life, last, ready, raid))
+    spells = load_spell_sentences()
+    timeline = build_timeline(
+        seconds, page, rows.deaths, raid_cooldowns.reduces, rows.phases, rows.glossary,
+        spells.model_copy(update={"spells": {**spells.spells, **defensive_sentences.spells}}),
+    )
+    put_page(path, render_night_page(page, opening, deaths, life, last, ready, raid, timeline))
     return NightPageFile(
         path=path, measures=figures, note=source,
         note_status=None if note is None else note.status, left_out=rows.left_out,
````

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_night_opening.py tests/lab/test_follow.py -q`
Expected: 107 passed. Then the check every task runs.

- [ ] **Step 5: Commit**

Add the two files by name, then commit with the subject `Write the timeline of a night that is over`.

---

### Task 7: Say what the spells do

A sentence for the raid's cooldowns and the boss's spells the timeline names (design §6.1). They come from the
Warcraft Wiki's pages on the current retail game, read on 2026-12-28, and from our own logs of the current patch; the
two say so. Do not write one of your own.

**Files:**
- Modify: `data/lab/spells.toml`, then `data/lab/bosses/ulatek.toml`
- Test (modify): `tests/lab/test_glossary.py`, `tests/lab/test_boss_rules.py`

**Interfaces:**
- Consumes: `load_spell_sentences() -> Glossary`
- Produces: nothing new in code

- [ ] **Step 1: Write the test**

Modify `tests/lab/test_glossary.py`:

````diff
diff --git a/tests/lab/test_glossary.py b/tests/lab/test_glossary.py
index 4505e4a6..a8eda58c 100644
--- a/tests/lab/test_glossary.py
+++ b/tests/lab/test_glossary.py
@@ -320,6 +320,14 @@ def test_a_missing_spells_file_is_an_installation_at_fault(tmp_path: Path) -> No
         load_spell_sentences(tmp_path / "absent.toml")
 
 
+def test_the_raid_cooldowns_our_healers_and_warriors_press_have_a_sentence() -> None:
+    """Those our own nights show, but Aura Mastery and Darkness: no page on the current game was
+    found for the second, and the first was not looked up."""
+    said = load_spell_sentences().spells
+
+    assert {740, 31884, 33891, 51052, 64843, 97462, 98008, 114052, 200183, 391528} <= set(said)
+
+
 def test_the_shipped_spells_are_sentences_and_leave_the_defensives_to_their_file() -> None:
     found = load_spell_sentences().spells
 
````

- [ ] **Step 2: Run it and see it fail**

Run: `uv run pytest tests/lab/test_glossary.py -q`
Expected: one failed, the new test, with an `AssertionError` on the set of ids, and 44 passed

- [ ] **Step 3: Write the players' sentences**

`data/lab/spells.toml` has no `verified` until the owner has read it, and every page that uses it says so.

Modify `data/lab/spells.toml`:

````diff
diff --git a/data/lab/spells.toml b/data/lab/spells.toml
index 32459c07..873ca14f 100644
--- a/data/lab/spells.toml
+++ b/data/lab/spells.toml
@@ -1,4 +1,4 @@
-# ABOUTME: What the players' own spells do, one French sentence or two, for the raider's page.
+# ABOUTME: What the players' own spells do, one French sentence or two, for the lab's pages.
 # ABOUTME: Read by src/wowperf/lab/glossary.py; the defensives have theirs in defensives.toml.
 #
 # - verified: the day the raid leader last reviewed the sentences, which the page states. It is
@@ -6,13 +6,15 @@
 # - [spells], by ability id: a sentence in our own words, with no digit, since a figure comes from
 #   tested code. It says what the spell does before a player's other talents. The page finds a
 #   spell by its name too, so one id is enough for a cast and for the effect it leaves. "Tu" is
-#   the caster in the first three lists, and whoever receives it in the last: what another
-#   specialisation can receive from the first three names its caster instead.
+#   the caster in every list but the last, and whoever receives it there: what another
+#   specialisation can receive from the others names its caster instead.
 #
 # A spell without a sentence has no tooltip. These cover the three specialisations whose page was
 # written in December 2026, and what other players give them. They were written on 2026-12-28 from
 # the spells' pages on the Warcraft Wiki, each read as it stood that day. Some of those pages were
 # last edited before patch 12.1: a review should start with what the patch changed.
+# The raid's cooldowns were written the same day, from the same source, for the night page's
+# timeline. Darkness has no sentence: its page had not been edited since 2023.
 
 [spells]
 # Evoker, Augmentation: pressed
@@ -126,6 +128,17 @@
 374557 = "Un talent : tes maladies peuvent faire prendre à la cible plus de dégâts de ta part."
 391568 = "Un talent : tes attaques automatiques ralentissent celles de la cible."
 
+# The raid's cooldowns, and what a player takes for another
+740 = "Une canalisation qui soigne tous les alliés autour de toi, moins bien quand ils sont nombreux. Des racines absorbent une part des dégâts que tu prends pendant ce temps."
+31884 = "Augmente un moment tes dégâts, tes soins et tes chances de coup critique."
+33891 = "Soigne aussitôt quelques alliés blessés, puis renforce un moment tes soins, surtout Rejuvenation, Wild Growth et Regrowth."
+114052 = "Soigne aussitôt les alliés proches, qui se partagent le soin, puis renforce un moment Chain Heal et Healing Wave."
+200183 = "Rend aussitôt tes Holy Words, puis les fait revenir bien plus vite un moment. Ne soigne pas par lui-même."
+391528 = "Une canalisation courte, qui lance très vite une suite de sorts de druide autour de toi : des soins surtout, en Restoration."
+97462 = "Donne un moment de la vie en plus au raid autour de toi, actuelle et maximale. Les dégâts ne sont pas réduits."
+98008 = "Un totem au sol : ceux qui restent tout près prennent un peu moins de dégâts, et leur vie est sans cesse répartie entre eux."
+6940 = "Prend sur toi une part des dégâts d'un allié pendant un moment."
+
 # Any class
 6262 = "Rend aussitôt une part de la vie."
 20572 = "Racial des orcs : plus de puissance pendant quelques secondes."
````

- [ ] **Step 4: Run it and see it pass, then commit**

Run: `uv run pytest tests/lab/test_glossary.py -q`
Expected: 45 passed. Then the check every task runs. Add the two files by name, and commit with the subject
`Say what the raid's cooldowns do`.

- [ ] **Step 5: Put the boss's sentences to the owner**

Show the owner the thirteen sentences below, in the session, in French as they are, and ask whether they are right and
what to change. **Without an answer, stop this task here**: the timeline names those spells without a sentence,
as it does any other, and Task 8 does not depend on it. Say in the pull request that they wait.

- [ ] **Step 6: Write them once the owner has read them**

First the test that counts them, which then fails with `assert (12, 13) == (25, 13)`, and holds each to 160 characters:

Modify `tests/lab/test_boss_rules.py`:

````diff
diff --git a/tests/lab/test_boss_rules.py b/tests/lab/test_boss_rules.py
index 0a750d4d..fe91cc75 100644
--- a/tests/lab/test_boss_rules.py
+++ b/tests/lab/test_boss_rules.py
@@ -115,11 +115,11 @@ def test_the_catalogue_carries_the_boss_files_as_they_stand_when_it_is_loaded(
 def test_the_two_bosses_we_fight_say_what_their_killers_and_their_adds_do() -> None:
     """The first set (design `2026-12-23-lab-readability-design.md` section 6.3): what killed
     at least five times over our nights, and every type of add. Ula'tek's also says what its heart
-    is, which a raider's note names."""
+    is, which a raider's note names, and what the spells of the night's timeline do."""
     rules = load_boss_rules()
     ulatek, altar = rules.glossary_for(3492), rules.glossary_for(3429)
 
-    assert (len(ulatek.spells), len(ulatek.npcs)) == (12, 13)
+    assert (len(ulatek.spells), len(ulatek.npcs)) == (25, 13)
     assert (len(altar.spells), len(altar.npcs)) == (4, 3)
     assert "vagues" in (ulatek.spell(1292403) or "").lower()
     assert "haches" in (altar.spell(1285017) or "")
````

Then the sentences:

Modify `data/lab/bosses/ulatek.toml`:

````diff
diff --git a/data/lab/bosses/ulatek.toml b/data/lab/bosses/ulatek.toml
index 99bb7459..40dc27cf 100644
--- a/data/lab/bosses/ulatek.toml
+++ b/data/lab/bosses/ulatek.toml
@@ -161,6 +161,34 @@ verified = "2026-12-23"
 1307635 = "Deux porteurs d'œufs trop proches : leurs œufs éclosent, et chacun prend un gros coup puis un poison."
 # Fester Burst
 1310763 = "La bulle du Blightscale Wretch finit par éclater et frappe ceux qui sont loin de lui : on se serre contre lui."
+# Those below are the timeline's, written on 2026-12-28 from the boss's page on the Warcraft Wiki,
+# read that day, and from what our logs of the current patch show of each: who casts it, on whom.
+# Mother's Wrath, on its target
+1298369 = "Ula'tek repousse sa cible, puis la mord plusieurs fois : chaque morsure laisse Stone Venom. Si elle est hors de portée, tout le raid est frappé à sa place."
+# Stone Venom
+1298418 = "Le poison que laisse chaque morsure de Mother's Wrath. Il dure longtemps et se cumule."
+# Toxic Incubation
+1299919 = "Frappe le joueur le plus proche sur son passage, et lui laisse Toxic Burn. Chaque impact lance aussi des Caustic Waves."
+# Toxic Burn
+1312262 = "Le poison que laisse Toxic Incubation à ceux qu'elle touche. Il se cumule."
+# Grasping Fangs
+1311612 = "Les crocs d'un Doomscale Warden : ils blessent et ralentissent un joueur tant qu'ils tiennent. En casser un lance Blight Vein."
+# Warden's Protection
+1306858 = "Autour d'un Doomscale Egg : blesse en continu ceux qui sont tout près."
+# Rattler Slam
+1299206 = "La queue frappe tout le raid tant que personne n'est au corps à corps avec elle."
+# Acidic Expulsion
+1313531 = "Le poison que crache sur tout le raid un Blightscale Rawling laissé en vie trop longtemps."
+# Acidic Burst
+1301800 = "Un crachat d'un Blightscale Viper sur un joueur, qui le blesse ensuite un moment."
+# Call of the Serpent
+1304012 = "Ula'tek rugit, et ses œufs tombent du plafond : ils blessent ceux qui sont sous leur chute."
+# Shadow Molt
+1301213 = "Le Doomscale Warden change de place : il laisse sa mue et glisse ailleurs."
+# Writhing Gestation
+1302950 = "Le Doomscale Warden fait grossir les œufs proches de lui, qui finissent par éclore."
+# Malice
+1290779 = "Canalisé par le Doomscale Warden : blesse tout le raid en continu jusqu'à ce qu'on l'interrompe."
 
 # The raid's own words for a spell or a monster, as the notes write them: each opens the sentence
 # of the game id it stands for.
````

Last, put the owner's own words where there are some, and set `verified` under `[glossary]` to the day of the answer: the
others were read on 2026-12-23, and the page states one date for all.

Run: `uv run pytest tests/lab/test_boss_rules.py tests/lab/test_boss_data.py tests/lab/test_glossary.py -q`
Expected: every test passes. Then the check every task runs. Commit the two files with the subject `Say what the boss's spells on the timeline do`.

---

### Task 8: Say it in the rules

**Files:**
- Modify: `CLAUDE.md`, `.claude/rules/lab.md`

**Interfaces:** none

- [ ] **Step 1: Amend the lab's table and its rule**

Modify `CLAUDE.md`:

````diff
diff --git a/CLAUDE.md b/CLAUDE.md
index afd07354..9a9019f7 100644
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -98,7 +98,7 @@ table says otherwise:
 | Page language | English | French |
 | Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
 | A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
-| The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of two views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`), on a death card lights the point and the bar a row names and, on a click on the curve or at a row's address, opens the folded list, scrolls to the row and marks it, a click leaving the address the card's, and on the page of a night being followed reads that page's own file again; `tests/lab/page_rules.py` holds the lab's pages to the rest |
+| The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of three views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, and in the timeline one pull and one scope of those drawn, which alone start hidden, widening and sliding its band by two numbers, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`), on a death card lights the point and the bar a row names and, on a click on the curve or at a row's address, opens the folded list, scrolls to the row and marks it, a click leaving the address the card's, and on the page of a night being followed reads that page's own file again; `tests/lab/page_rules.py` holds the lab's pages to the rest |
 
 The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
 outside `src/wowperf/lab/` that may, to register its commands. DuckDB is imported under
````

Modify `.claude/rules/lab.md`:

````diff
diff --git a/.claude/rules/lab.md b/.claude/rules/lab.md
index e82ba04e..1f5e81fb 100644
--- a/.claude/rules/lab.md
+++ b/.claude/rules/lab.md
@@ -30,7 +30,7 @@ sentence there comes from a source on the current retail game, named in the file
 The points of a note, those to work on and those of the night before, are written in names too:
 `named.py` cuts each at the names of spells and monsters it holds, as the logs write them, and each
 opens its sentence. The night page takes them from the boss's file and the defensives', the raider's
-page from the other spells' as well. `[glossary.words]` in a boss's file holds the raid's own words, such
+page from the other spells' as well, and so does the night's timeline. `[glossary.words]` in a boss's file holds the raid's own words, such
 as « Wretch », each with the game id it stands for. A name with no sentence stays plain.
 
 A night page opens on what to work on and what moved. A **measure** (`measures.py`) is one figure
@@ -75,6 +75,16 @@ least three of the night's pulls took it, and at least half of those kills, or h
 kill to ask: otherwise it is a mistake of ours, not a moment of the fight. One that the validated note of
 the night before follows is kept from its first pull on. It describes, as a death card does.
 
+The **timeline**, « La frise », is the night page's third view: what the raid takes second by second, by
+source, with the deaths and the cooldowns on it, over the night and pull by pull. `timeline.py` holds its
+rules, `timeline_rows.py` reads it, `timeline_draw.py` its shapes and `timeline_model.py` its view
+(`timeline_view.py`). A **blow** is a second at two and a half times the median one, the tanks left out, read
+on the kills near us or on our own pulls with none: it is not a peak, and most are none. A press is read by
+`cooldown_rows.py` or as a death card reads it, and its effect is the band of the same name that starts with
+it. It shows both and says neither that a press was late nor that a button was ready. A night being followed
+has none, and it is most of the page's weight, up to 21 MB in all
+(`docs/plans/2026-12-28-lab-damage-timeline-design.md`).
+
 A **moment** (`cooldown_moments.py`) is a stretch of the fight that most of the kills near us answer with a raid
 cooldown. « Cooldowns de raid » reads our pulls at each of them: who covers it, what each of our own cooldowns was
 doing there, and one measure per phase, `covered.<phase>`. The kills are read at our own losses. Which cooldowns
````

- [ ] **Step 2: Check them**

Run: `uv run pytest tests/test_claude_md.py tests/test_design_index.py -q`
Expected: every test passes; `test_claude_md.py` holds the size of `CLAUDE.md`.

- [ ] **Step 3: Commit**

Add the two files by name, then commit with the subject `Record the timeline in the lab's rules`.

---

### Task 9: Read our real nights, then close the plan

A new judgement is not done until real nights have exercised it (`CLAUDE.md`, « Invariants not to break »). This task
writes no code of the feature.

**Files:**
- Modify: `docs/plans/2026-12-28-lab-damage-timeline-design.md`, `docs/plans/2026-12-24-lab-death-cards-design.md`, `docs/plans/2026-12-26-common-death-card-design.md`, `docs/plans/README.md`
- Delete: `docs/plans/2026-12-28-lab-damage-timeline-plan.md`

- [ ] **Step 1: Write our nights from a copy of the database**

Offline, it spends nothing. Copy `lab-data/lab.duckdb`, 772 MB, to a folder of the scratchpad, and write the pages to
another: nothing is written under `lab-data/` or `out/lab/` without the owner's yes. Save this script in the
scratchpad, never in the repository, and run it in the background: it takes about four minutes. It prints figures
only, no name and no report code.

````python
# Throwaway: writes every night page of ours from a copy of the lab's database, and counts each
# state the timeline can reach. A night is its date: no report code and no name is printed.
#
# uv run python <scratchpad>/live_timeline.py <copy of lab.duckdb> <out>
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from wowperf.lab import night

database, out = Path(sys.argv[1]), Path(sys.argv[2])
con = duckdb.connect(str(database), read_only=True)
nights = con.execute(
    "SELECT report_code, encounter_id, min(report_start_ms) FROM fights WHERE side = 'ours' "
    "GROUP BY 1, 2 ORDER BY 3, 2"
).fetchall()
con.close()

seen = {}
build = night.build_timeline


def spied(rows, *rest):
    seen["rows"], seen["view"] = rows, build(rows, *rest)
    return seen["view"]


night.build_timeline = spied
every: Counter[str] = Counter()
for code, encounter, started in nights:
    begun = time.perf_counter()
    written = night.write_night_page(database, code, encounter, out)
    spent = time.perf_counter() - begun
    rows, view = seen["rows"], seen["view"]
    states: Counter[str] = Counter()
    for kind, buttons in (("raid", rows.raid), ("own", rows.own)):
        for shown in (each for button in buttons for found in button.shown.values()
                      for each in found):
            states[f"{kind}: pressed before the pull"] += shown.is_before
            states[f"{kind}: effect seen"] += not shown.is_before and shown.lasted_ms is not None
            states[f"{kind}: no effect in the log"] += shown.lasted_ms is None
    for pane in view.panes[1:]:
        own = tuple(row for each in pane.own for row in each.rows)
        for kind, lines in (("raid", (*pane.reducing, *pane.healing)), ("own", own)):
            for row in lines:
                states[f"{kind}: row {'not pressed' if row.is_unpressed else 'pressed'}"] += 1
        states["pulls with no death"] += pane.deaths is None
    for pane in view.panes:
        for chart in pane.charts:
            states[f"curve: {chart.said or 'drawn'}"] += 1
    piles = view.panes[0].piles
    states["deaths"] = 0 if piles is None else len(piles.dots)
    states["blows"] = len(view.blows.names)
    states["spells of the boss"] = len(view.panes[0].casts.names)
    states["night with no kill near it"] = not view.kills
    every.update(states)
    day = datetime.fromtimestamp(started / 1000, UTC).strftime("%d/%m")
    print(f"== {day}, boss {encounter}: {view.pulls} pulls, {view.kills} kills, "
          f"{written.path.stat().st_size / 1e6:.2f} MB in {spent:.1f} s, "
          f"{states['blows']} blows, {states['deaths']} deaths", flush=True)
print()
for state, count in sorted(every.items()):
    print(f"{count:6d}  {state}")
````

- [ ] **Step 2: Set the counts beside this plan's**

The two tables under « How this plan was checked » hold them. On the same nights the counts must be the same: one that
differs is a defect, of the build or of this plan, to be found before anything else. A night added since then adds its
own: report its states apart. If a page passes 25 MB, stop and tell the owner before going on: what was accepted is about 20.

- [ ] **Step 3: Look at one page**

Serve the pages' folder over `python -m http.server --bind 127.0.0.1`, since a file opened straight from the disk is
shown as a snapshot, and look at the latest night with a real pointer, in both themes:

- a drag on the curve zooms, over the night and on one player in one pull;
- a click on a death's dot opens its card, « Revenir à la frise » comes back with the zoom kept and the death outlined;
- a second, a source, a blow, a press and a button each open their tooltip;
- the line of the kills, the boss's spells and « Tout remettre » work.

Then a boss with no reference kill: the sentence that says so, and no line of the kills. Say in the pull request what
was looked at, and at what width.

- [ ] **Step 4: Run the whole suite**

Run: `uv run ruff check .`, `uv run mypy` and `uv run pytest -n auto --dist worksteal -q`
Expected: all three clean.

- [ ] **Step 5: Close the plan**

Modify `docs/plans/2026-12-24-lab-death-cards-design.md`:

````diff
diff --git a/docs/plans/2026-12-24-lab-death-cards-design.md b/docs/plans/2026-12-24-lab-death-cards-design.md
index 53323b1c..8954994c 100644
--- a/docs/plans/2026-12-24-lab-death-cards-design.md
+++ b/docs/plans/2026-12-24-lab-death-cards-design.md
@@ -83,9 +83,8 @@ the very mark that was left, outlined.
 
 A night where nobody died before a loss has no second view, and no bar.
 
-> **To be amended once built.** The night page gets a third view, « La frise », whose deaths open their
-> cards too, and the bar stays on a night without a death:
-> `docs/plans/2026-12-28-lab-damage-timeline-design.md`, proposed on 2026-12-28 (§6.3).
+> **Amended.** The night page has a third view, « La frise », whose deaths open their cards too, and the
+> bar stays on a night without a death: `docs/plans/2026-12-28-lab-damage-timeline-design.md` §6.3.
 
 ## 4. The card
 
@@ -215,9 +214,8 @@ The ten seconds are the core's `RUN_UP_SECONDS`, which is also how far healing i
 - **Nothing else.** One file links to itself alone, so `tests/lab/page_rules.py` holds as it is. The
   second preview passes it.
 
-> **To be amended once built.** The script would show one view of three, and choose and zoom within the
-> third, whose other pulls and players start hidden:
-> `docs/plans/2026-12-28-lab-damage-timeline-design.md` §9, proposed on 2026-12-28.
+> **Amended.** The script shows one view of three, and chooses and zooms within the third, whose other
+> pulls and players start hidden: `docs/plans/2026-12-28-lab-damage-timeline-design.md` §9.
 
 Real names are on this page, as on the night page. It stays under `out/`, which git ignores.
 
````

Modify `docs/plans/2026-12-26-common-death-card-design.md`:

````diff
diff --git a/docs/plans/2026-12-26-common-death-card-design.md b/docs/plans/2026-12-26-common-death-card-design.md
index da8f68cb..b1ae0320 100644
--- a/docs/plans/2026-12-26-common-death-card-design.md
+++ b/docs/plans/2026-12-26-common-death-card-design.md
@@ -321,8 +321,8 @@ file of their own, which he set aside on 2026-12-26.
 One lever is known and not taken here: the lab writes an icon's address on each use, where the
 core writes a class. It is taken only if the budget needs it.
 
-> **To be amended once built.** The owner was asked on 2026-12-28 and accepts a heavier page: with the
-> timeline a night passes 6 MB, up to 20 MB. `docs/plans/2026-12-28-lab-damage-timeline-design.md`
+> **Amended.** The owner was asked on 2026-12-28 and accepts a heavier page: with the
+> timeline a night passes 6 MB, up to 21 MB. `docs/plans/2026-12-28-lab-damage-timeline-design.md`
 > §9 sets its budget.
 
 ## 7. What this leaves out
````

Modify `docs/plans/README.md`:

````diff
diff --git a/docs/plans/README.md b/docs/plans/README.md
index 88e9565b..865feb38 100644
--- a/docs/plans/README.md
+++ b/docs/plans/README.md
@@ -66,7 +66,7 @@ What a plan settled against its design is in the design, under "What its plans s
 | [`retire-defensives-never`](2026-09-20-retire-defensives-never-design.md) | Retire the defensives.never finding: the death card's "not seen this run" row already says it. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) (the count of states) |
 | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) | A cooldown whose base window reaches before the log's first second reads "not judged", never ready. | `amended` | [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md), proposed and not built: §2, on a raid boss |
 | [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md) | A player is dead until their first cast, and on a raid boss a cooldown of 120 s and more is judged from the pull's first second. | `in force` | not built yet |
-| [`common-death-card`](2026-12-26-common-death-card-design.md) | One death card for both stacks: its rules live in the core, and the core's and the lab's cards read them. | `amended` | [`lab-damage-timeline`](2026-12-28-lab-damage-timeline-design.md), proposed and not built (§6.6) |
+| [`common-death-card`](2026-12-26-common-death-card-design.md) | One death card for both stacks: its rules live in the core, and the core's and the lab's cards read them. | `amended` | [`lab-damage-timeline`](2026-12-28-lab-damage-timeline-design.md) (§6.6) |
 
 ## Raid fights and wipes
 
@@ -130,7 +130,7 @@ What a plan settled against its design is in the design, under "What its plans s
 | [`lab-contacts`](2026-12-23-lab-contacts-design.md) | Split deaths per ability into how often it hits us and how often a hit kills, beside the kills near us. | `amended` | [`lab-contacts-by-role`](2026-12-27-lab-contacts-by-role-design.md) (§5's table, §6 « who », §9) |
 | [`lab-readability`](2026-12-23-lab-readability-design.md) | Lab pages that need no manual: tooltips on spells and mobs, centred tables, deaths by how fast they came. | `in force` |  |
 | [`lab-boss-life`](2026-12-24-lab-boss-life-design.md) | Rebuild the boss's life from our stored hits and set it, at key moments, beside the kills' range. | `in force` |  |
-| [`lab-death-cards`](2026-12-24-lab-death-cards-design.md) | Lab death cards: the ten seconds before each counted death, as a second view of the night page. | `amended` | [`common-death-card`](2026-12-26-common-death-card-design.md); [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md), proposed and not built (§4.5); [`lab-damage-timeline`](2026-12-28-lab-damage-timeline-design.md), proposed and not built (§3, §7) |
+| [`lab-death-cards`](2026-12-24-lab-death-cards-design.md) | Lab death cards: the ten seconds before each counted death, as a second view of the night page. | `amended` | [`common-death-card`](2026-12-26-common-death-card-design.md); [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md), proposed and not built (§4.5); [`lab-damage-timeline`](2026-12-28-lab-damage-timeline-design.md) (§3, §7) |
 | [`lab-follow`](2026-12-25-lab-follow-design.md) | `lab follow`: look at a report every 15 s during the raid and rewrite the night page after each pull. | `in force` | not done until a real night has been followed |
 | [`lab-peak`](2026-12-25-lab-peak-design.md) | At each raid-wide blow that would take most of a life, who had a defensive of their own up, beside the kills. | `in force` |  |
 | [`lab-raid-cooldowns`](2026-12-26-lab-raid-cooldowns-design.md) | The moments most kills answer with a raid cooldown, how many of our pulls cover each, and what ours did. | `in force` | [`lab-cooldown-plan`](2026-12-26-lab-cooldown-plan-design.md) adds to its section; [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md), proposed and not built, has the core take §4.3's reading |
@@ -141,7 +141,7 @@ What a plan settled against its design is in the design, under "What its plans s
 | [`lab-player-moments`](2026-12-26-lab-player-moments-design.md) | A second moved 14 yards or more is a leap or throw, not a run; each moment shows casts, targets, a boss map. | `amended` | [`lab-caster-places`](2026-12-27-lab-caster-places-design.md) (§2 rule 6, its reason) |
 | [`lab-caster-places`](2026-12-27-lab-caster-places-design.md) | Where each enemy stood as its cast ended and which way it faced: a table of its own, and a view that places casters alone. | `in force` |  |
 | [`lab-contacts-by-role`](2026-12-27-lab-contacts-by-role-design.md) | Each measured ability's contacts split by the role of the player hit, beside the same role in the kills near us. | `in force` |  |
-| [`lab-damage-timeline`](2026-12-28-lab-damage-timeline-design.md) | A third tab of the night page: the raid's damage second by second and by source, with the deaths and the cooldowns on it, filtered and zoomed. | `in force` | not built yet |
+| [`lab-damage-timeline`](2026-12-28-lab-damage-timeline-design.md) | A third tab of the night page: the raid's damage second by second and by source, with the deaths and the cooldowns on it, filtered and zoomed. | `in force` |  |
 
 ## The documents themselves
 
````

In `docs/plans/2026-12-28-lab-damage-timeline-design.md`:

- the status line says built, and names the pull request;
- « **Amends**, once built » becomes « **Amends** »;
- §9's last point gives the heaviest page of Step 2, and the budget the test holds;
- a section « 14. What its plan settled » takes the twelve conflicts and the choices listed above under « Conflicts
  found », each in a sentence or two, with the counts of Step 2 and the states that never occur.

Then delete this plan, and check that no tracked file still names it:

```
uv run python -m tests.design_index docs/plans
uv run pytest tests/test_design_index.py tests/test_claude_md.py -q
```

- [ ] **Step 6: Commit, and ask for the owner's word on the rest**

Commit the documents by name, with the subject `Close the timeline's plan`. Then ask the owner, one question at a time:
whether to push the branch and open the pull request, whether to write the real pages again under `out/lab/`, and
whether to run the lab's end-to-end tests, which this change adds no request to. The pull request's description gives
the counts of Step 2, what Step 3 looked at, and whether the boss's sentences still wait to be read.
