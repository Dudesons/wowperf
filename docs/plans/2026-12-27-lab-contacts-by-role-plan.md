# The raid lab's contacts by role Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** in the night page's section « Trop touchés, ou pas assez solides ? », each ability's block says which role takes its hits, ours beside the same role in the kills near us, and the section's table names beside an ability the roles that stand apart from the rest of the raid.

**Architecture:** `contacts.py` holds the rule, pure: it shares an ability's contacts and deaths among the roles of the players hit, marks a role by the ability's own rule read on that role's contacts alone, and says whether a marked role stands apart from the others together. `contact_rows.py` hands it the role the lab already stores for every player of every pull, ours and the kills'. `contacts_model.py` writes every figure out on each line, which the measures file dumps as it is, and `pages/contacts.html.j2` draws them. No table changes and nothing is fetched.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB (lab only), Jinja2, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-27-lab-contacts-by-role-design.md`, as the pull request that brings this plan amends it. The patches below apply to `main` as it stood at pull request #157 (`e68b6c4f`).

**Rules to read first:** `.claude/rules/code.md` and `.claude/rules/lab.md`, and `.claude/skills/testing/test-driven-development/SKILL.md`. A subagent does not load them by itself: name them in its brief.

**How this plan was checked:** the whole of it was built first in a throwaway copy cut from `main`, one commit per task, and the code below is extracted from those commits by a script, not retyped. The plan's own blocks were then applied with `apply_step.py` to a second fresh copy, task by task: each task's tests were seen to fail on the code before it, for the reason its step gives, and to pass on the code after it, with lint and types clean after every task. On the final state the whole offline suite passes (8031 tests), and `ruff` and `mypy` (645 files) are clean. 38 one-line defects were made in turn in the rule, the reader, the model and the template, each run compiled afresh: 36 were noticed at once, a test was tightened for each of the two others (a role given the kills' figures where no kill is near us, and a role standing apart with no mark), and all 38 are noticed now. **An independent review of the trial's code** then found five points, each checked and corrected in the trial, test first where a test can hold it, before this plan was cut from it: two sentences of the page said more than the rule does, every marked role stood apart on an ability the kills never take, a fourth row could be drawn that held nothing, and the reader asked the database for names it did not keep (« Conflicts found », 8 to 10). Our seven Mythic nights at one boss were written from a copy of the database, each beside 50 kills: the built pages give the design's §7 again, to the figure; every measures file is `main`'s but for `roles`; and every line by which a page differs from `main`'s was sorted by what it is, with nothing left over (the table below). The page of the latest night was looked at in a browser, in a window 1009 pixels wide: the roles' table, the mention beside two abilities and a dot's tooltip. It was not looked at at a phone's width, where a test alone holds the labels. **Nothing was run live** and no end-to-end test was run.

What the seven nights gave, over their 47 lines (an ability in a phase that one of the night's pulls reached), with the build of this plan:

| State | Times |
| --- | --- |
| The ability is marked, and a role stands apart | 8 |
| The ability is marked, its three roles are too, none apart | 7 |
| The ability is marked, fewer than three roles are, none apart | 0 |
| The ability is not marked, and a role stands apart | 8 |
| The ability is not marked, a role is, none apart | 2 |
| The ability is not marked, and no role is | 22 |

| Role | Rows | Marked | Apart | Our deaths for a hundred withheld | The kills' withheld |
| --- | --- | --- | --- | --- | --- |
| Tanks | 47 | 11 | 0 | 1 | 1 |
| Soigneurs | 47 | 18 | 7 | 5 | 9 |
| DPS | 47 | 21 | 14 | 0 | 0 |
| Rôle inconnu | 0 | | | | |

Five blocks are open that `main`'s pages leave folded, and none the other way; the three other abilities with a role apart and no mark were open already, a map being drawn. Sixteen rows of the section's table name a role. Written once each, the seven pages took 107.0 s with the roles and 104.9 s without, 2 % more: that is within what a second run moves, so the three more chance tests for each ability cost nothing a reader would notice.

**Five states never occur on those nights, and tests alone reach them:**

- **A tank apart.** Tanks are marked on 11 rows and never stand apart: where they take more than the kills' tanks, the rest of the raid does too. `test_a_marked_role_stands_apart_from_half_as_much_again_as_the_others` reaches it for each of the three roles.
- **The fourth row.** Every specialisation in these logs is one the lab knows, so no player is without a role, ours or the kills'.
- **An ability the kills never take while our roles are marked on it.** The kills take every measured ability of these nights at our moments. The seven nights give the same figures and the same counts with and without the rule of conflict 8.
- **No kill near us**, and **a night that is not over.** Each of the seven nights is over and has its 50 kills. The page of a night being followed is the one place the second occurs, and the next raid is in January 2027.

## Conflicts found

Each is a place where the design and the code disagree, or where the design left a choice open. The plan picks one side and says why. The design is corrected in the same pull request where it was silent or wrong.

1. **§10 left a floor on a role's mark to the owner.** He chose none, on 2026-12-27: a role hit fewer than 20 times in the night can be marked and stand apart. §2 now holds the decision and §10 no longer asks. `test_a_role_hit_a_few_times_in_the_night_is_marked_all_the_same` holds it.
2. **§4 did not say what a role that takes the ability alone is.** The rest then holds no contact on either side, both products are nothing, and `0 ≥ 0` holds: the role stands apart once marked. An ability one role alone takes is that role's. §4 now says so.
3. **§3 drew the fourth row « only where it holds a contact ».** A player with no role who dies of the ability's lasting damage with no contact of their own would then be counted nowhere, and the rows' deaths would not add up. It is drawn where it holds a contact or a death. §3 now says so.
4. **§5 did not speak of a night that is not over.** The ability's own mark is withheld on the page of a night being followed, since its figures still move. A role's mark, its chance and its standing apart are withheld the same way, and the table's mention with them. §5 now says so.
5. **§5 gave the roles' table the badge `dérivé`.** It is on each column's header, as on the section's table. The heading « Sur qui » keeps none: the players under it were never badged apart.
6. **§8 said the three more chance tests would be timed by the build.** They were, above: nothing a reader would notice.
7. **§9 asks that the measures file name no player and that the same page come out twice.** Both are held already, by `test_the_file_holds_each_line_of_the_contacts_table_and_no_player` (`tests/lab/test_night_measures.py`), which Task 3 extends with the roles, and by `test_the_same_night_reads_the_same_twice` (`tests/lab/test_contact_rows.py`), whose reading now carries them. No test is added for either.
8. **§4's product names every role on an ability the kills never take.** Where no role of the kills takes a contact, both sides of `ours(role) × kills(rest) ≥ 1.5 × ours(rest) × kills(role)` are nothing for every role: all three stood apart, and the table read « trop sur : tanks, soigneurs, DPS » where the method says that three roles above the kills in the same way name nobody. No role stands apart there: the product must be more than nothing, unless the rest of our raid takes none of it either (conflict 2). This one is a choice of rule, where the other reading names the three: the owner confirmed it on 2026-12-27. §2 and §4 now say so, and `test_no_role_stands_apart_on_an_ability_the_kills_never_take` holds it.
9. **§3's fourth row could hold nothing.** A kill's contact after our last pull was over counts for nothing at our moments, yet it drew the row of a player with no role, « 0,0 » on both sides. The row is drawn where its contacts or deaths count for something. `test_a_kill_s_contact_that_counts_for_nothing_draws_no_row_for_a_player_with_no_role` holds it.
10. **Two sentences said more than the rule.** The tooltip of a role that is marked and not apart said that the other roles were « presque autant au-dessus des kills », which the rule does not show: the rest can sit at the kills' level, or far above. « Sur qui » said that a role is named « quand il l'est aussi nettement plus que les autres rôles ensemble », which reads as hit more than the others, where our healers are named on Melee with a sixtieth of the tanks' contacts. Both now state the rule: the role's ratio to the kills against that of the other roles together. §6's line for the note, « is hit as the others are », is corrected the same way.

Choices of the plan that the design does not make, each small:

- **`_read_players` reads every compared pull**, ours and the kills', in the one query it already ran for ours alone. It asks the database for a name only where the pull is ours: a role is all that is read of another guild's player. No test can hold that, since nothing shows it: do not simplify the query back.
- **Task 1 leaves the reader handing no role**, `roles={}`, so that every task ends green: until Task 2 every contact falls in the fourth row, and no page reads the rows before Task 3.
- **A tally's count is `times`**, not `count`: `_Tally` is a named tuple, and `count` is a tuple's own method.
- **A tooltip's id** is `tip-hot-<measure>-<role>`, `unknown` for the fourth row, and the mention's is `tip-h-role-apart`, written only where a role stands apart.
- **One rule of style**, `.ct table+.note{margin-top:16px}`: the sentence above the players touched the roles' table.

## Global Constraints

- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code, in code, tests, commit messages, the pull request or its comments. The repository is public.
- No mocks: the tests build their rows and their database by hand.
- The lab's pages are in French; the code, its comments, commit messages and developer-facing errors are in English. Lines are at most 100 characters.
- `src/wowperf/domain/` gains nothing, and the core never imports the lab. DuckDB stays under `src/wowperf/lab/`. The rule knows no boss: no encounter id and no ability id in its code.
- `SCHEMA_VERSION` stays 9 in `src/wowperf/lab/store.py` and no mechanic's `version` moves: no table changes, and no `lab load` is needed. No request is made: `provision.py` and `raw_store.py` are not touched.
- The rule's figures come from their names, never as text of their own: a role's deaths for a hundred ask 20 contacts of the side (`LEAST_CONTACTS`), a role stands apart from half as much again (`ROLE_APART_PERCENT`, written « 1,5 » on the page from that name), and the mark is the ability's own (`_where_we_take_more`, `_at_shared_moments`), unchanged.
- A role's mark asks no floor of contacts. Do not add one.
- Our players are named, no other guild's is. The measures file names no player.
- The page describes. It never says that a role is at fault, and a role's deaths carry no mark.
- No cell relies on colour alone: a marked role has the dot, bold figures and a tooltip, as the ability's row has.
- Every figure carries a badge: `dérivé` on each column of the roles' table.
- The page's script is not touched: the tooltips are pre-rendered and start hidden, as the others are.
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

The lab's tests take about two and a half minutes over six cores. The last task runs the whole
suite, `uv run pytest -n auto --dist worksteal -q`. The end-to-end tests are left out by the
project's own pytest options.

## File map

| File | Task | Change | What it is for |
| --- | --- | --- | --- |
| `src/wowperf/lab/contacts.py` | 1 | Modify | A role's contacts, its rates on each side, its mark and whether it stands apart. |
| `src/wowperf/lab/contact_rows.py` | 1, 2 | Modify | The role of every player of every compared pull, handed to the rule. |
| `src/wowperf/lab/contacts_model.py` | 3, 4 | Modify | The roles on each line, every figure written out; a block open where one stands apart; the rule's « 1,5 ». |
| `src/wowperf/lab/pages/contacts.html.j2` | 4 | Modify | The roles' table in « Sur qui », the mention in the section's table, the tooltips, the method's line. |
| `src/wowperf/lab/pages/contacts.css` | 4 | Modify | The space between the roles' table and the sentence under it. |
| `tests/lab/test_contact_roles.py` | 1 | Create | The rule by role. |
| `tests/lab/test_contacts.py` | 1 | Modify | Its helpers hand the roles. |
| `tests/lab/contact_nights.py` | 1, 3 | Modify | The nights the model's and the page's tests draw, with their roles. |
| `tests/lab/test_contact_rows.py` | 2 | Modify | The role read from the database. |
| `tests/lab/test_contacts_model.py`, `tests/lab/test_night_measures.py` | 3 | Modify | A role's line, the open block, the measures file. |
| `tests/lab/test_contacts_page.py` | 4 | Modify | The page. |
| `.claude/skills/drafting-a-lab-note/SKILL.md`, `.claude/rules/lab.md` | 5 | Modify | What a note may say of a role, and the rule's clause. |
| `docs/plans/2026-12-27-lab-contacts-by-role-design.md`, `docs/plans/README.md` | 6 | Modify | The design's outcome; this plan leaves. |

---

### Task 1: Split an ability's contacts by the role of the player hit

The rule, pure (design §3 and §4). `AbilityRows` gains the role of each player in each pull, and `read_ability` gives
each role its contacts for ten minutes and its deaths for a hundred on each side, its mark and whether it stands apart.

**Files:**
- Modify: `src/wowperf/lab/contacts.py`, `src/wowperf/lab/contact_rows.py`
- Test (create): `tests/lab/test_contact_roles.py`
- Test (modify): `tests/lab/test_contacts.py`, `tests/lab/contact_nights.py`

**Interfaces:**
- Consumes: `AbilityRows`, `read_ability`, `_where_we_take_more`, `_at_shared_moments`, `pooled`, `is_enough`, `Rates`, `LEAST_CONTACTS`, and `Cut` of `kill_cut.py`, as they are
- Produces:
  - `ROLES = ("tank", "healer", "damage")`, the order the page draws them in, and `ROLE_APART_PERCENT = 50`
  - `AbilityRows.roles: Mapping[tuple[PullKey, int], str | None]`, the role of a player in a pull; a player missing from it has none
  - `RoleContacts(role: str | None, ours: Rates, kills: Rates | None, chance: int | None, is_apart: bool)`, with the property `is_marked`
  - `AbilityContacts.roles: tuple[RoleContacts, ...]`, empty where no pull of ours reached the phase

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_contact_roles.py`:

````python
# ABOUTME: Unit tests of the contacts by role: what a role takes, when it is marked, when apart.
# ABOUTME: Each rule is held on both sides of its line, on one role while the others are even.

from collections.abc import Mapping, Sequence

import pytest

from tests.lab.test_contacts import KILLS, MINUTE, NOW, OURS, died, hit, pulls, raid_wide, read
from wowperf.lab.contacts import (
    EDGE_MS,
    LEAST_CONTACTS,
    ROLES,
    AbilityContacts,
    AbilityDeath,
    Hit,
    Rates,
    RoleContacts,
)
from wowperf.lab.measures import PullKey

TANK, HEALER, DAMAGE, STRANGER = 1, 2, 3, 4
"""A player of each role, and one the log gives no role."""

PLAYED = {TANK: "tank", HEALER: "healer", DAMAGE: "damage"}
EVEN = {TANK: 10, HEALER: 10, DAMAGE: 10}


def cast(
    lived: Mapping[PullKey, int], played: Mapping[int, str] = PLAYED
) -> dict[tuple[PullKey, int], str | None]:
    """The same players in the same roles in every pull."""
    return {(pull, player): role for pull in lived for player, role in played.items()}


def alike(
    night: str, count: int, each: Mapping[int, int]
) -> tuple[dict[PullKey, int], list[Hit]]:
    """`count` pulls of ten minutes, where each player of `each` takes that many contacts in the
    first minute."""
    return (
        pulls(night, *[10 * MINUTE] * count),
        [
            hit(n, 1_000 * k, player, night)
            for n in range(1, count + 1)
            for player, times in each.items()
            for k in range(times)
        ],
    )


def beside(
    ours: Mapping[int, int],
    kills: Mapping[int, int] | None = None,
    deaths: Sequence[AbilityDeath] = (),
    *,
    our_pulls: int = 20,
    their_pulls: int = 20,
) -> AbilityContacts:
    """Our pulls beside the kills', all alike on each side: twenty a side leave chance no gap to
    explain. No kill is near us where `kills` is None."""
    lived, contacts = alike(NOW, our_pulls, ours)
    if kills is not None:
        their_lived, their = alike(KILLS, their_pulls, kills)
        lived, contacts = {**lived, **their_lived}, [*contacts, *their]
    return read(lived, contacts, deaths, roles=cast(lived))


def often(found: AbilityContacts) -> list[tuple[str | None, float | None, float | None]]:
    """Each role with its contacts for ten minutes, ours and the kills'."""
    return [
        (each.role, each.ours.contacts, None if each.kills is None else each.kills.contacts)
        for each in found.roles
    ]


def marks(found: AbilityContacts) -> list[bool]:
    return [each.is_marked for each in found.roles]


def apart(found: AbilityContacts) -> list[bool]:
    return [each.is_apart for each in found.roles]


def of(found: AbilityContacts, role: str | None) -> RoleContacts:
    [row] = [each for each in found.roles if each.role == role]
    return row


def test_each_role_has_the_contacts_of_its_players_in_the_order_the_pages_name_them() -> None:
    found = beside({DAMAGE: 5, TANK: 2, HEALER: 3}, {HEALER: 3, DAMAGE: 4, TANK: 2})

    assert often(found) == [("tank", 2, 2), ("healer", 3, 3), ("damage", 5, 4)]
    assert tuple(each.role for each in found.roles) == ROLES


def everyone() -> AbilityContacts:
    """An ability that hits everyone at set moments, over three pulls of ours all lost before a
    kill's 300 s: players 0 and 1 are tanks, 2 to 5 healers, and the fourteen others deal damage.
    A damage dealer of ours dies of it, and two of the kills' tanks, one once our pulls are over."""
    lived = {**pulls(NOW, *OURS), **pulls(KILLS, 300_000, 300_000, 300_000)}
    played = {
        player: "tank" if player < 2 else "healer" if player < 6 else "damage"
        for player in range(20)
    }
    contacts = [
        found for (night, n), spent in lived.items() for found in raid_wide(night, n, spent)
    ]
    deaths = [died(3, 120_000, 7), died(1, 50_000, 0, KILLS), died(2, 200_000, 1, KILLS)]
    return read(lived, contacts, deaths, roles=cast(lived, played))


def totals(side: Sequence[Rates | None]) -> tuple[float, float]:
    """The contacts of a side's rows together, and their deaths: the deaths for a hundred
    contacts, times the contacts."""
    contacts = deaths = 0.0
    for rates in side:
        assert rates is not None and rates.contacts is not None and rates.deaths is not None
        contacts += rates.contacts
        deaths += rates.contacts * rates.deaths
    return contacts, deaths


def test_the_roles_add_up_to_the_ability_s_own_row_on_both_sides() -> None:
    found = everyone()

    assert totals([each.ours for each in found.roles]) == pytest.approx(totals([found.ours]))
    assert totals([each.kills for each in found.roles]) == pytest.approx(totals([found.kills]))
    assert all(deaths for _, deaths in (totals([found.ours]), totals([found.kills])))


def test_a_role_s_kills_are_read_at_the_moments_of_the_raid_s_pulls() -> None:
    """The damage dealers are only hit from 100 s on, where one of our three pulls still is: read
    over the kills' own five minutes, theirs would come out far above ours."""
    found = everyone()

    for each in found.roles:
        assert each.kills is not None
        assert each.ours.contacts == pytest.approx(each.kills.contacts)
        assert not each.is_marked


@pytest.mark.parametrize(
    ("ours", "is_marked"), [(25, True), (24, False)], ids=["a quarter more", "just under"]
)
def test_a_role_is_marked_from_a_quarter_more_than_the_same_role_in_the_kills(
    ours: int, is_marked: bool
) -> None:
    """The two other roles take what the kills' take, and the ability with them is not marked."""
    found = beside({TANK: 20, HEALER: 20, DAMAGE: ours}, {TANK: 20, HEALER: 20, DAMAGE: 20})

    assert marks(found) == [False, False, is_marked]
    assert (of(found, "damage").chance is not None) is is_marked
    assert not found.is_marked


@pytest.mark.parametrize(("our_pulls", "is_marked"), [(1, False), (3, True)])
def test_a_role_s_gap_that_chance_makes_is_not_marked_however_wide(
    our_pulls: int, is_marked: bool
) -> None:
    """Five times the kills' damage dealers. One pull of ours is dealt back to us once in eight;
    three, far less often. A role that is not marked does not stand apart, whatever its ratio."""
    found = beside({**EVEN, DAMAGE: 50}, EVEN, our_pulls=our_pulls, their_pulls=7)

    assert marks(found) == apart(found) == [False, False, is_marked]


@pytest.mark.parametrize(
    ("after", "is_marked"), [(EDGE_MS - 1, False), (EDGE_MS, True)],
    ids=["on that hit", "later"],
)
def test_a_role_is_read_a_second_time_on_its_own_contacts(after: int, is_marked: bool) -> None:
    """Our damage dealer takes the hit at 30 s, and the pull is lost on it or a while after; half
    the kills' take it a second before, the others once ours are gone. Our tank takes three hits
    early where the kills' takes one, which marks the tanks and the ability at both readings."""
    lost = 30_000 + after
    lived = {**pulls(NOW, *[lost] * 10), **pulls(KILLS, *[10 * MINUTE] * 10)}
    contacts = [
        *(hit(n, 30_000, DAMAGE) for n in range(1, 11)),
        *(hit(n, 29_000 if n % 2 else lost + 1_000, DAMAGE, KILLS) for n in range(1, 11)),
        *(hit(n, at, TANK) for n in range(1, 11) for at in (10_000, 11_000, 12_000)),
        *(hit(n, 10_000, TANK, KILLS) for n in range(1, 11)),
    ]

    found = read(lived, contacts, roles=cast(lived))

    assert found.is_marked
    assert marks(found) == [True, False, is_marked]


@pytest.mark.parametrize("player", [TANK, HEALER, DAMAGE])
@pytest.mark.parametrize(
    ("ours", "is_apart"), [(15, True), (14, False)], ids=["half as much again", "just under"]
)
def test_a_marked_role_stands_apart_from_half_as_much_again_as_the_others(
    player: int, ours: int, is_apart: bool
) -> None:
    """The two other roles take what the kills' take: the role's own ratio is the whole gap."""
    found = beside({**EVEN, player: ours}, EVEN)

    here = [each == PLAYED[player] for each in ROLES]
    assert marks(found) == here
    assert apart(found) == [is_there and is_apart for is_there in here]


def test_three_roles_marked_alike_stand_apart_from_nothing() -> None:
    found = beside({TANK: 30, HEALER: 30, DAMAGE: 30}, EVEN)

    assert found.is_marked
    assert marks(found) == [True, True, True]
    assert apart(found) == [False, False, False]


def test_a_role_stands_apart_on_an_ability_that_is_not_marked() -> None:
    """The tanks take nearly all of it, as the kills' do: the damage dealers' excess is lost in
    the ability's own row."""
    found = beside({TANK: 100, HEALER: 2, DAMAGE: 6}, {TANK: 100, HEALER: 2, DAMAGE: 2})

    assert not found.is_marked
    assert (marks(found), apart(found)) == ([False, False, True], [False, False, True])


def test_a_role_the_kills_never_take_a_hit_on_stands_apart_once_marked() -> None:
    found = beside({**EVEN, HEALER: 2}, {**EVEN, HEALER: 0})

    assert often(found)[1] == ("healer", 2, 0)
    assert (marks(found), apart(found)) == ([False, True, False], [False, True, False])


def test_a_role_that_takes_the_ability_alone_stands_apart_once_marked() -> None:
    """Nothing is left of the raid to set it beside, and all of the excess is its own."""
    found = beside({TANK: 15}, {TANK: 10})

    assert found.is_marked
    assert (marks(found), apart(found)) == ([True, False, False], [True, False, False])


def test_no_role_stands_apart_on_an_ability_the_kills_never_take() -> None:
    """Every role of ours is above theirs in the same way, and nothing is left to set one role's
    ratio against the others' by: naming the three would name nobody."""
    found = beside(EVEN, {})

    assert found.is_marked
    assert often(found) == [("tank", 10, 0), ("healer", 10, 0), ("damage", 10, 0)]
    assert marks(found) == [True, True, True]
    assert apart(found) == [False, False, False]


def test_a_role_hit_a_few_times_in_the_night_is_marked_all_the_same() -> None:
    """Our healer is hit once in every second pull, ten times in the night; the kills' twice.
    Nothing asks a role for a count to be marked, where its deaths for a hundred need twenty."""
    lived = {**pulls(NOW, *[10 * MINUTE] * 20), **pulls(KILLS, *[10 * MINUTE] * 20)}
    contacts = [
        *(hit(n, 1_000, HEALER) for n in range(1, 21, 2)),
        *(hit(n, 1_000, HEALER, KILLS) for n in (1, 2)),
        *(hit(n, 2_000, TANK, night) for night in (NOW, KILLS) for n in range(1, 21)),
    ]

    healers = of(read(lived, contacts, [died(1, 9_000, HEALER)], roles=cast(lived)), "healer")

    assert (healers.is_marked, healers.is_apart) == (True, True)
    assert healers.ours == Rates(contacts=0.5, deaths=None)


@pytest.mark.parametrize(
    ("count", "deaths"), [(LEAST_CONTACTS, 5), (LEAST_CONTACTS - 1, None)],
    ids=["twenty contacts", "one fewer"],
)
def test_a_role_s_deaths_for_a_hundred_need_twenty_of_its_contacts(
    count: int, deaths: float | None
) -> None:
    """One damage dealer dies of it. The ability's own row says its deaths however few."""
    found = beside({DAMAGE: count, HEALER: 30}, deaths=[died(1, 59_000, DAMAGE)], our_pulls=1)

    assert of(found, "damage").ours.deaths == deaths
    assert of(found, "healer").ours.deaths == 0
    assert found.ours.deaths == pytest.approx(100 / (count + 30))


@pytest.mark.parametrize(
    ("count", "deaths"), [(2 * LEAST_CONTACTS, 2.5), (2 * LEAST_CONTACTS - 1, None)],
    ids=["worth twenty", "worth a half less"],
)
def test_the_kills_contacts_on_a_role_are_enough_or_not_by_what_they_count_for(
    count: int, deaths: float | None
) -> None:
    """Our pulls end at 40 and 100 s, so a kill's contact at 50 s counts for a half, and so does
    the death of its damage dealer then."""
    lived = {**pulls(NOW, 40_000, 100_000), **pulls(KILLS, 60_000)}
    contacts = [hit(1, 50_000, DAMAGE, KILLS) for _ in range(count)]

    found = read(lived, contacts, [died(1, 50_000, DAMAGE, KILLS)], roles=cast(lived))

    theirs = of(found, "damage").kills
    assert theirs is not None and found.kills is not None
    assert theirs.deaths == deaths
    assert found.kills.deaths == pytest.approx(100 / count)


def test_a_player_counts_under_the_role_of_each_pull() -> None:
    """The same player deals damage in the first pull and heals in the second."""
    lived = pulls(NOW, 10 * MINUTE, 10 * MINUTE)
    contacts = [*(hit(1, at, DAMAGE) for at in range(2)), *(hit(2, at, DAMAGE) for at in range(3))]
    roles: dict[tuple[PullKey, int], str | None] = {
        ((NOW, 1), DAMAGE): "damage", ((NOW, 2), DAMAGE): "healer",
    }

    assert often(read(lived, contacts, roles=roles)) == [
        ("tank", 0, None), ("healer", 1.5, None), ("damage", 1, None)
    ]


@pytest.mark.parametrize(
    ("taken", "deaths", "last"),
    [
        ({TANK: 1}, [], ("damage", 0)),
        ({TANK: 1, STRANGER: 2}, [], (None, 2)),
        ({TANK: 1}, [died(1, 5_000, STRANGER)], (None, 0)),
    ],
    ids=["every player has a role", "one without is hit", "one without dies of it"],
)
def test_a_player_with_no_role_has_a_row_only_where_the_ability_reached_one(
    taken: Mapping[int, int], deaths: Sequence[AbilityDeath], last: tuple[str | None, float]
) -> None:
    found = beside(taken, deaths=deaths, our_pulls=1)

    assert often(found)[:3] == [("tank", 1, None), ("healer", 0, None), ("damage", 0, None)]
    assert often(found)[-1] == (*last, None)
    assert len(found.roles) == (3 if last[0] else 4)


def test_a_kill_s_contact_that_counts_for_nothing_draws_no_row_for_a_player_with_no_role() -> None:
    """The kill's player with no role is hit and dies once our one pull is over: at our moments
    the row would hold nothing on either side."""
    lived = {**pulls(NOW, MINUTE), **pulls(KILLS, 10 * MINUTE)}
    contacts = [hit(1, 1_000, TANK), hit(1, 5 * MINUTE, STRANGER, KILLS)]
    deaths = [died(1, 5 * MINUTE, STRANGER, KILLS)]

    found = read(lived, contacts, deaths, roles=cast(lived))

    assert [each.role for each in found.roles] == list(ROLES)


def test_with_no_kill_near_us_a_role_says_ours_alone_and_nothing_is_marked() -> None:
    found = beside({TANK: 2, DAMAGE: 30})

    assert often(found) == [("tank", 2, None), ("healer", 0, None), ("damage", 30, None)]
    assert [each.kills for each in found.roles] == [None, None, None]
    assert marks(found) == apart(found) == [False, False, False]


def test_a_phase_none_of_our_pulls_reached_has_no_role_to_read() -> None:
    lived = pulls(KILLS, 60_000, 60_000)

    assert read(lived, [hit(1, 1_000, TANK, KILLS)], roles=cast(lived)).roles == ()
````

Modify `tests/lab/test_contacts.py`:

````diff
--- a/tests/lab/test_contacts.py
+++ b/tests/lab/test_contacts.py
@@ -78,11 +78,12 @@ def read(
     contacts: Iterable[Hit] = (),
     deaths: Sequence[AbilityDeath] = (),
     players: Mapping[PullKey, Sequence[int]] | None = None,
+    roles: Mapping[tuple[PullKey, int], str | None] | None = None,
 ) -> AbilityContacts:
     """The ability over `lived`, each hit of `contacts` a contact of its own. Our pulls were
-    played by player 11 alone unless told."""
+    played by player 11 alone unless told, and nobody has a role unless told."""
     alone = [found for hit in contacts for found in contacts_of([hit], False)]
-    return measure(lived, alone, deaths, players)
+    return measure(lived, alone, deaths, players, roles=roles)
 
 
 def measure(
@@ -93,12 +94,13 @@ def measure(
     *,
     on_ticks: bool = False,
     blows: Mapping[tuple[PullKey, int], Sequence[Blows]] | None = None,
+    roles: Mapping[tuple[PullKey, int], str | None] | None = None,
 ) -> AbilityContacts:
     kills = {pull for pull in lived if pull[0] == KILLS}
     return read_ability(
         AbilityRows(
             ability=BOLT, on_ticks=on_ticks, lived=lived, contacts=contacts, deaths=deaths,
-            blows=blows or {},
+            blows=blows or {}, roles=roles or {},
         ),
         kills,
         players or {pull: [11] for pull in lived if pull not in kills},
````

Modify `tests/lab/contact_nights.py`:

````diff
--- a/tests/lab/contact_nights.py
+++ b/tests/lab/contact_nights.py
@@ -106,7 +106,7 @@ def contacts(ability_id: int = 900, phase_id: int | None = 1, **changes: Any) ->
         ),
         "on_ticks": False, "pulls": 4, "ours": Rates(contacts=50, deaths=2),
         "kills": Rates(contacts=48, deaths=0), "chance": None, "touches": 1_255,
-        "tolls": TOGETHER, "before": JUST_BEFORE, "bars": BARS, "most_hit": (),
+        "tolls": TOGETHER, "before": JUST_BEFORE, "bars": BARS, "roles": (), "most_hit": (),
         "compared": True, "places": None, **changes,
     }
     return AbilityContacts(**values)
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_contact_roles.py tests/lab/test_contacts.py -q`

Expected: one error while collecting `tests/lab/test_contact_roles.py`, `ImportError: cannot import name 'ROLES' from 'wowperf.lab.contacts'`: the rule's names do not exist yet.

- [ ] **Step 3: Write the rule**

Modify `src/wowperf/lab/contacts.py`:

````diff
--- a/src/wowperf/lab/contacts.py
+++ b/src/wowperf/lab/contacts.py
@@ -12,7 +12,7 @@ from typing import NamedTuple
 
 from wowperf.domain.base import Frozen
 from wowperf.lab.figures import Badge
-from wowperf.lab.kill_cut import cut_at
+from wowperf.lab.kill_cut import Cut, cut_at
 from wowperf.lab.measures import (
     DEALS,
     SEED,
@@ -79,6 +79,14 @@ LEAST_BEFORE_PERCENT = 1
 """How many of the abilities that came just before the page lists, and how much of a life one took
 on at least one side to be among them."""
 
+ROLES = ("tank", "healer", "damage")
+"""The roles the lab stores for a player, in the order the pages name them."""
+
+ROLE_APART_PERCENT = 50
+"""A marked role stands apart where its contacts are to the kills' at least this much more than
+those of the other roles together are to theirs (design
+`2026-12-27-lab-contacts-by-role-design.md` section 4)."""
+
 
 class Hit(NamedTuple):
     """One hit of an ability on a player, `at_ms` into the pull and `in_phase_ms` into the phase
@@ -142,7 +150,9 @@ class AbilityRows(NamedTuple):
     """One measured ability in its phase, over the pulls of our night and the kills near it.
     `lived` is how long each pull that reached the phase spent in it. `contacts` are
     `contacts_of` its hits, read on its ticks where `on_ticks`, and landed in the phase. `blows`
-    are those of every ability of the fight, by the pull and the player they landed on."""
+    are those of every ability of the fight, by the pull and the player they landed on. `roles`
+    gives the role of each player of each pull, ours and the kills': a player it does not hold,
+    or holds with none, has no role."""
 
     ability: MeasuredAbility
     on_ticks: bool
@@ -150,6 +160,7 @@ class AbilityRows(NamedTuple):
     contacts: Sequence[Contact]
     deaths: Sequence[AbilityDeath]
     blows: Mapping[tuple[PullKey, int], Sequence[Blows]]
+    roles: Mapping[tuple[PullKey, int], str | None]
 
 
 class Rates(Frozen):
@@ -228,6 +239,26 @@ class HitPlayer(Frozen):
     deaths: int
 
 
+class RoleContacts(Frozen):
+    """One role's part of an ability's contacts, ours beside the same role in the kills: the
+    contacts of its players together, so that the roles add up to the ability's own, and their
+    deaths for a hundred of them, None where the side took under `LEAST_CONTACTS` on the role.
+
+    `role` is None for the players the log gives none. `kills` is None where no kill is near us.
+    `chance` is the mark's, read on the role's contacts alone, None where the role is not marked.
+    `is_apart` where the role is marked and stands apart from the other roles together."""
+
+    role: str | None
+    ours: Rates
+    kills: Rates | None
+    chance: int | None
+    is_apart: bool
+
+    @property
+    def is_marked(self) -> bool:
+        return self.chance is not None
+
+
 class Cell(Frozen):
     """A square of the map, counted in cells from the log's own origin, and its share of the
     contacts that have a place."""
@@ -264,7 +295,9 @@ class AbilityContacts(Frozen):
     a gap as large as the one our contacts are marked for, None where they are not marked.
     `touches` counts our contacts, and `tolls` says what they did: all of them together, or
     those of one hit and of several apart; it is empty where nobody was touched. `before` says
-    what came just before them all, None where no contact can tell. `most_hit` is empty where the
+    what came just before them all, None where no contact can tell. `roles` shares the contacts
+    among the roles of the players hit, in the order of `ROLES` and then those with no role where
+    there are any; it is empty where no pull reached the phase. `most_hit` is empty where the
     contacts are spread evenly enough. `places` is None where the two sides are hit at the same
     places, and where they could not be compared, which `compared` tells apart.
     """
@@ -279,6 +312,7 @@ class AbilityContacts(Frozen):
     tolls: tuple[TollPair, ...]
     before: Before | None
     bars: tuple[Bar, ...]
+    roles: tuple[RoleContacts, ...]
     most_hit: tuple[HitPlayer, ...]
     compared: bool
     places: Places | None
@@ -664,6 +698,119 @@ def _spots(ended: Iterable[_Ended]) -> tuple[Spot, ...]:
     )
 
 
+class _Tally(NamedTuple):
+    """Some of an ability's contacts and deaths, pull by pull, a kill's counted by its cut: how
+    many times it was `taken`, how many deaths it `lost`, and how `often` it came over the
+    pull's time in the phase."""
+
+    taken: Mapping[PullKey, float]
+    lost: Mapping[PullKey, float]
+    often: Mapping[PullKey, Part]
+
+    @property
+    def is_empty(self) -> bool:
+        """Nothing in it counts: no contact and no death of ours, and none of a kill at a
+        moment one of our pulls was still there."""
+        return not any(self.taken.values()) and not any(self.lost.values())
+
+    def times(self, pulls: Sequence[PullKey]) -> float:
+        return sum(self.taken[pull] for pull in pulls)
+
+    def rates(self, pulls: Sequence[PullKey], least: int = 0) -> Rates:
+        """What `pulls` make of it, their deaths left unsaid under `least` contacts."""
+        return Rates(
+            contacts=pooled(Unit.PER_TEN_MINUTES, [self.often[pull] for pull in pulls]),
+            deaths=(
+                pooled(Unit.PER_HUNDRED, [Part(self.lost[p], self.taken[p]) for p in pulls])
+                if is_enough(self.times(pulls), least) else None
+            ),
+        )
+
+
+def _tally(
+    rows: AbilityRows,
+    kills: Collection[PullKey],
+    cut: Cut,
+    contacts: Iterable[Contact],
+    deaths: Iterable[AbilityDeath],
+) -> _Tally:
+    taken: dict[PullKey, float] = defaultdict(float)
+    for contact in contacts:
+        taken[contact.pull] += cut.share(contact.in_phase_ms) if contact.pull in kills else 1
+    lost: dict[PullKey, float] = defaultdict(float)
+    for death in deaths:
+        lost[death.pull] += cut.share(death.in_phase_ms) if death.pull in kills else 1
+    often = {
+        pull: Part(taken[pull], cut.lived(ms) if pull in kills else ms)
+        for pull, ms in rows.lived.items()
+    }
+    return _Tally(taken, lost, often)
+
+
+def _mark(
+    rows: AbilityRows,
+    kills: Collection[PullKey],
+    often: Mapping[PullKey, Part],
+    near: Sequence[PullKey],
+    ours: Sequence[PullKey],
+) -> Judgement | None:
+    """The mark of the contacts of `rows`, counted `often`: it must hold as the table reads them,
+    and again at the moments both sides shared."""
+    mark = _where_we_take_more(often, near, ours)
+    if mark is not None and not _where_we_take_more(_at_shared_moments(rows, kills), near, ours):
+        return None
+    return mark
+
+
+def _is_apart(ours: float, kills: float, rest_ours: float, rest_kills: float) -> bool:
+    """Whether a role's contacts are to the kills' at least `ROLE_APART_PERCENT` more than the
+    rest's are to theirs. Written as a product, it needs no division: a role the kills never
+    take a hit on stands apart, and so does one that takes the ability alone. Where the kills
+    take none of it at all, every role of ours is above theirs alike, and none stands apart."""
+    role, rest = 100 * ours * rest_kills, (100 + ROLE_APART_PERCENT) * rest_ours * kills
+    return role >= rest and (role > 0 or rest_ours == 0)
+
+
+def _roles(
+    rows: AbilityRows,
+    kills: Collection[PullKey],
+    cut: Cut,
+    near: Sequence[PullKey],
+    ours: Sequence[PullKey],
+) -> tuple[RoleContacts, ...]:
+    """The ability's contacts and deaths shared among the roles of the players they fell on.
+    The cut and the time in the phase are the raid's: no role has pulls of its own."""
+    contacts: dict[str | None, list[Contact]] = defaultdict(list)
+    deaths: dict[str | None, list[AbilityDeath]] = defaultdict(list)
+    for contact in rows.contacts:
+        contacts[rows.roles.get((contact.pull, contact.player))].append(contact)
+    for death in rows.deaths:
+        deaths[rows.roles.get((death.pull, death.player))].append(death)
+    tallies = {
+        role: _tally(rows, kills, cut, contacts[role], deaths[role]) for role in (*ROLES, None)
+    }
+    if tallies[None].is_empty:
+        del tallies[None]
+    found = []
+    for role, tally in tallies.items():
+        mark = _mark(rows._replace(contacts=contacts[role]), kills, tally.often, near, ours)
+        others = [other for name, other in tallies.items() if name != role]
+        rest_ours = sum(other.times(ours) for other in others)
+        rest_kills = sum(other.times(near) for other in others)
+        found.append(
+            RoleContacts(
+                role=role,
+                ours=tally.rates(ours, LEAST_CONTACTS),
+                kills=tally.rates(near, LEAST_CONTACTS) if kills else None,
+                chance=None if mark is None else mark.chance,
+                is_apart=mark is not None and _is_apart(
+                    tally.times(ours), tally.times(near), rest_ours, rest_kills
+                ),
+            )
+        )
+    return tuple(found)
+
+
 def read_ability(
     rows: AbilityRows,
     kills: Collection[PullKey],
@@ -690,28 +837,9 @@ def read_ability(
     our_ends = [end for death, end in ends if death.pull not in kills]
     their_ends = [end for death, end in ends if death.pull in kills]
 
-    taken: dict[PullKey, float] = defaultdict(float)
-    taken.update(Counter(contact.pull for contact in own))
-    for contact, weight in their:
-        taken[contact.pull] += weight
-    lost: dict[PullKey, float] = defaultdict(float)
-    for death, end in ends:
-        lost[death.pull] += end.weight
-    often = {
-        pull: Part(taken[pull], cut.lived(ms) if pull in kills else ms)
-        for pull, ms in rows.lived.items()
-    }
-
-    def rates(pulls: Sequence[PullKey]) -> Rates:
-        return Rates(
-            contacts=pooled(Unit.PER_TEN_MINUTES, [often[pull] for pull in pulls]),
-            deaths=pooled(Unit.PER_HUNDRED, [Part(lost[p], taken[p]) for p in pulls]),
-        )
-
-    we, they = rates(ours), rates(near)
-    mark = _where_we_take_more(often, near, ours)
-    if mark is not None and not _where_we_take_more(_at_shared_moments(rows, kills), near, ours):
-        mark = None
+    tally = _tally(rows, kills, cut, rows.contacts, rows.deaths)
+    we, they = tally.rates(ours), tally.rates(near)
+    mark = _mark(rows, kills, tally.often, near, ours)
     whole = [(contact, 1.0) for contact in own]
     our_cells, their_cells = _judged_pulls(whole), _judged_pulls(their)
     compared = bool(our_cells and their_cells)
@@ -736,6 +864,7 @@ def read_ability(
             _bar_rates(own, [rows.lived[pull] for pull in ours]),
             _bar_rates((contact for contact, _ in their), [rows.lived[pull] for pull in near]),
         ),
+        roles=_roles(rows, kills, cut, near, ours) if ours else (),
         most_hit=_most_hit(own, died, {pull: rosters[pull] for pull in ours}),
         compared=compared,
         places=(
````

Modify `src/wowperf/lab/contact_rows.py`:

````diff
--- a/src/wowperf/lab/contact_rows.py
+++ b/src/wowperf/lab/contact_rows.py
@@ -214,6 +214,7 @@ def read_contacts(con: Connection, measures: NightMeasures) -> NightContacts:
                     contacts=contacts[ability.phase_id, ability.ability_id],
                     deaths=deaths[ability.phase_id, ability.ability_id],
                     blows=blows,
+                    roles={},
                 ),
                 kills, rosters,
             )
````

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_contact_roles.py tests/lab/test_contacts.py tests/lab/test_contact_rows.py tests/lab/test_contacts_model.py tests/lab/test_contacts_page.py tests/lab/test_night_measures.py -q`

Expected: 221 passed.

- [ ] **Step 5: Run the check, then commit**

The check of « The check every task runs ». Then commit the five files by name, with this message and the `Co-Authored-By:` line:

```
Split an ability's contacts by the role of the player hit

The contacts' section says how often an ability hits the raid beside the
kills near us, and not whom it hits. A role is the one grouping both sides
have: read by role, an excess is the whole raid's or one role's, and a total
that is not marked can hide a role hit far more.

A role is marked by the ability's own rule on its contacts alone, and stands
apart where its ratio to the kills is half as large again as the other roles'
together. Until the reader hands the roles, every contact has none, and no
page reads the rows yet.
```

---

### Task 2: Read each player's role with the night's contacts

The reader (design §8). `_read_players` already reads the players of our pulls; it now reads those of the kills too,
and keeps the role the `players` table gives each one in each pull.

**Files:**
- Modify: `src/wowperf/lab/contact_rows.py`
- Test (modify): `tests/lab/test_contact_rows.py`

**Interfaces:**
- Consumes: `AbilityRows.roles` of Task 1; the `players` table's `role`, already stored: `tank`, `healer`, `damage`, or NULL where the lab does not know the specialisation
- Produces: `read_contacts` hands the rule the role of every player of every compared pull, ours and the kills'; `_read_players` returns `(rosters, names, roles)`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_contact_rows.py`:

````diff
--- a/tests/lab/test_contact_rows.py
+++ b/tests/lab/test_contact_rows.py
@@ -457,6 +457,43 @@ def test_how_an_ability_kills_is_read_on_the_kills_deaths_too(con: Connection) -
     assert not found.on_ticks
 
 
+def by_role(found: AbilityContacts) -> list[tuple[str | None, float | None, float | None]]:
+    """Each role with its contacts for ten minutes of the phase, ours and the kills'."""
+    return [
+        (each.role, each.ours.contacts, None if each.kills is None else each.kills.contacts)
+        for each in found.roles
+    ]
+
+
+def test_a_contact_counts_for_the_role_its_player_has_in_that_pull(
+    beside_the_kills: Connection,
+) -> None:
+    """Our first player tanks, and heals in the fourth pull alone; the kills' player heals."""
+    con = beside_the_kills
+    con.execute("UPDATE players SET role = 'tank' WHERE report_code = 'n1' AND actor_id = 11")
+    con.execute(
+        "UPDATE players SET role = 'healer' "
+        "WHERE report_code LIKE 'k%' OR (actor_id = 11 AND fight_id = 4)"
+    )
+
+    found = only(read(con, "n1", "death.1.900"))
+
+    # Four contacts to a pull on the first player and one on the second, in 100 s of Stage One.
+    assert by_role(found) == [("tank", 18, 0), ("healer", 6, 18), ("damage", 6, 0)]
+    assert found.ours.contacts == 30
+
+
+def test_a_player_whose_specialisation_the_lab_does_not_know_has_no_role(
+    beside_the_kills: Connection,
+) -> None:
+    con = beside_the_kills
+    con.execute("UPDATE players SET role = NULL WHERE report_code = 'n1' AND actor_id = 12")
+
+    found = only(read(con, "n1", "death.1.900"))
+
+    assert by_role(found) == [("tank", 0, 0), ("healer", 0, 0), ("damage", 24, 18), (None, 6, 0)]
+
+
 def test_a_night_with_no_measured_ability_has_no_contact(con: Connection) -> None:
     our_pulls(con)
     hits(con, "n1", 1, 11, 10_000)
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_contact_rows.py -q`

Expected: 2 failed, 21 passed. `test_a_contact_counts_for_the_role_its_player_has_in_that_pull` and `test_a_player_whose_specialisation_the_lab_does_not_know_has_no_role` fail on their figures: the reader hands no role, so no contact is the tanks', the healers' or the damage dealers'.

- [ ] **Step 3: Read the roles**

Modify `src/wowperf/lab/contact_rows.py`:

````diff
--- a/src/wowperf/lab/contact_rows.py
+++ b/src/wowperf/lab/contact_rows.py
@@ -168,22 +168,28 @@ def read_lived(
 
 def _read_players(
     con: Connection, scope: Sequence[object]
-) -> tuple[dict[PullKey, list[int]], dict[int, str]]:
+) -> tuple[dict[PullKey, list[int]], dict[int, str], dict[tuple[PullKey, int], str | None]]:
     """The players of each of our pulls, and each one's name: an actor id holds over the whole
-    of a report, which a night is."""
+    of a report, which a night is. Then the role of every player in each pull, ours and the
+    kills': a role is all that is read of another guild's player."""
     rosters: dict[PullKey, list[int]] = defaultdict(list)
     names: dict[int, str] = {}
+    roles: dict[tuple[PullKey, int], str | None] = {}
     for row in records(
         con,
-        "SELECT p.report_code, p.fight_id, p.actor_id, p.name FROM players p "
+        "SELECT p.report_code, p.fight_id, p.actor_id, p.role, f.side, "
+        "CASE WHEN f.side = 'ours' THEN p.name END AS name FROM players p "
         f"JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
         "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
-        "WHERE f.side = 'ours' ORDER BY p.report_code, p.fight_id, p.actor_id",
+        "ORDER BY p.report_code, p.fight_id, p.actor_id",
         scope,
     ):
-        rosters[row["report_code"], row["fight_id"]].append(row["actor_id"])
-        names[row["actor_id"]] = row["name"]
-    return rosters, names
+        pull = row["report_code"], row["fight_id"]
+        roles[pull, row["actor_id"]] = row["role"]
+        if row["side"] == "ours":
+            rosters[pull].append(row["actor_id"])
+            names[row["actor_id"]] = row["name"]
+    return rosters, names, roles
 
 
 def read_contacts(con: Connection, measures: NightMeasures) -> NightContacts:
@@ -202,7 +208,7 @@ def read_contacts(con: Connection, measures: NightMeasures) -> NightContacts:
     contacts = read_ability_contacts(con, scope, ids, on_ticks)
     lived, deaths = read_lived(con, scope), _read_deaths(con, scope)
     blows = _read_blows(con, scope)
-    rosters, names = _read_players(con, scope)
+    rosters, names, roles = _read_players(con, scope)
     return NightContacts(
         kills=len(kills),
         abilities=tuple(
@@ -214,7 +220,7 @@ def read_contacts(con: Connection, measures: NightMeasures) -> NightContacts:
                     contacts=contacts[ability.phase_id, ability.ability_id],
                     deaths=deaths[ability.phase_id, ability.ability_id],
                     blows=blows,
-                    roles={},
+                    roles=roles,
                 ),
                 kills, rosters,
             )
````

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_contact_rows.py -q`

Expected: 23 passed.

- [ ] **Step 5: Run the check, then commit**

The check of « The check every task runs ». Then commit the two files by name, with this message and the `Co-Authored-By:` line:

```
Read each player's role with the night's contacts

The rule that splits an ability's contacts by role had no role to read: the
reader handed it none. It now reads the role the lab stored for every player
of our pulls and of the kills near them, pull by pull, so that a player who
changes specialisation counts under each pull's own role. A role is all that
is read of another guild's player: no name of theirs leaves the database.
```

---

### Task 3: Carry the roles on each line of the contacts' section

The view (design §5 and §6). Each line of the section carries its roles with every figure written out; the measures
file dumps the line as it is, so `roles` reaches it with no change to `night_measures.py`. A block opens where a role
stands apart.

**Files:**
- Modify: `src/wowperf/lab/contacts_model.py`
- Test (modify): `tests/lab/contact_nights.py`, `tests/lab/test_contacts_model.py`, `tests/lab/test_night_measures.py`

**Interfaces:**
- Consumes: `AbilityContacts.roles` and `RoleContacts` of Task 1
- Produces:
  - `RoleRow(role: str | None, contacts: str | None, kills_contacts: str | None, deaths: str | None, kills_deaths: str | None, marked: bool, chance: int | None, apart: bool)`, the figures as the page writes them
  - `ContactRow.roles: tuple[RoleRow, ...]`, which the measures file writes under each entry of `contacts`
  - a block's `is_open` where the line is marked, a map is drawn, or a role is apart
  - in `tests/lab/contact_nights.py`: `role(name, ours, kills, deaths=None, **changes)`, `ROLES`, `UNEVEN_ROLES`, `UNMET_ROLES`, `LONE_ROLES`, which Task 4's tests read

- [ ] **Step 1: Write the tests**

Modify `tests/lab/contact_nights.py`:

````diff
--- a/tests/lab/contact_nights.py
+++ b/tests/lab/contact_nights.py
@@ -14,6 +14,7 @@ from wowperf.lab.contacts import (
     NightContacts,
     Places,
     Rates,
+    RoleContacts,
     Spot,
     Toll,
     TollPair,
@@ -92,6 +93,45 @@ OURS_BEFORE = Before(
 """The same where the kills took too few contacts, or where none is near us."""
 
 
+def role(
+    name: str | None, ours: float, kills: float | None, deaths: tuple[float, float] | None = None,
+    **changes: Any,
+) -> RoleContacts:
+    """A role's contacts for ten minutes on each side, with too few of them to say its deaths
+    for a hundred unless `deaths` gives ours and the kills'. `kills` is None where no kill ever
+    had the phase."""
+    ours_deaths, kills_deaths = deaths or (None, None)
+    values: dict[str, Any] = {
+        "role": name, "ours": Rates(contacts=ours, deaths=ours_deaths),
+        "kills": Rates(contacts=kills, deaths=kills_deaths), "chance": None, "is_apart": False,
+        **changes,
+    }
+    return RoleContacts(**values)
+
+
+ROLES = (role("tank", 20, 20), role("healer", 10, 9), role("damage", 20, 19))
+"""The three roles hit about as often as the kills', and adding up to the ability's fifty."""
+
+UNEVEN_ROLES = (
+    role("tank", 20, 20),
+    role("healer", 12, 9, chance=8),
+    role("damage", 48, 19, (3.21, 0.04), chance=0, is_apart=True),
+)
+"""The healers marked and no more, and the damage dealers apart: eighty contacts together."""
+
+UNMET_ROLES = tuple(
+    each.model_copy(update={"kills": Rates(contacts=None, deaths=None)}) for each in ROLES
+)
+"""The same beside kills that never had the phase."""
+
+LONE_ROLES = tuple(
+    each.model_copy(update={"kills": None})
+    for each in (role("tank", 20, 0), role("healer", 10, 0), role("damage", 18, 0),
+                 role(None, 2, 0))
+)
+"""Our side alone, where no kill is near us, with a player the log gives no role."""
+
+
 def without_kills(tolls: tuple[TollPair, ...]) -> tuple[TollPair, ...]:
     return tuple(pair.model_copy(update={"kills": None}) for pair in tolls)
 
@@ -106,7 +146,7 @@ def contacts(ability_id: int = 900, phase_id: int | None = 1, **changes: Any) ->
         ),
         "on_ticks": False, "pulls": 4, "ours": Rates(contacts=50, deaths=2),
         "kills": Rates(contacts=48, deaths=0), "chance": None, "touches": 1_255,
-        "tolls": TOGETHER, "before": JUST_BEFORE, "bars": BARS, "roles": (), "most_hit": (),
+        "tolls": TOGETHER, "before": JUST_BEFORE, "bars": BARS, "roles": ROLES, "most_hit": (),
         "compared": True, "places": None, **changes,
     }
     return AbilityContacts(**values)
@@ -117,22 +157,25 @@ def night(*abilities: AbilityContacts, kills: int = 50) -> NightContacts:
 
 
 def rich_contacts() -> NightContacts:
-    """A marked ability with its players and its two kinds of contact, one with a map, one read
-    on its ticks that the kills' phase never had, and one whose phase two pulls reached, where
-    the log gave no player's life."""
+    """A marked ability with its players, its two kinds of contact and a role that stands apart,
+    one with a map, one read on its ticks that the kills' phase never had, and one whose phase
+    two pulls reached, where the log gave no player's life."""
     return night(
         contacts(900, chance=3, ours=Rates(contacts=80, deaths=2), most_hit=MOST_HIT,
-                 tolls=APART),
+                 tolls=APART, roles=UNEVEN_ROLES),
         contacts(901, places=PLACES),
         contacts(902, phase_id=2, on_ticks=True, compared=False, bars=OWN_BARS,
-                 kills=Rates(contacts=None, deaths=None), tolls=UNMET, before=OURS_BEFORE),
+                 kills=Rates(contacts=None, deaths=None), tolls=UNMET, before=OURS_BEFORE,
+                 roles=UNMET_ROLES),
         contacts(903, phase_id=3, pulls=2, bars=(), before=None),
     )
 
 
 def lone_contacts() -> NightContacts:
     """The same without a kill beside us, on a boss that names no phase: nothing is marked."""
-    alone: dict[str, Any] = {"kills": None, "compared": False, "before": OURS_BEFORE}
+    alone: dict[str, Any] = {
+        "kills": None, "compared": False, "before": OURS_BEFORE, "roles": LONE_ROLES,
+    }
     return night(
         contacts(900, None, bars=OWN_BARS, most_hit=MOST_HIT, tolls=without_kills(APART), **alone),
         contacts(903, None, bars=(), pulls=2, tolls=without_kills(TOGETHER), **alone),
````

Modify `tests/lab/test_contacts_model.py`:

````diff
--- a/tests/lab/test_contacts_model.py
+++ b/tests/lab/test_contacts_model.py
@@ -6,9 +6,13 @@ import pytest
 from tests.lab.contact_nights import (
     APART,
     BARS,
+    LONE_ROLES,
     MOST_HIT,
     OURS_BEFORE,
     PLACES,
+    ROLES,
+    UNEVEN_ROLES,
+    UNMET_ROLES,
     contacts,
     lone_contacts,
     night,
@@ -25,6 +29,7 @@ from wowperf.lab.contacts_model import (
     JustBefore,
     MapPair,
     PlayerRow,
+    RoleRow,
     Square,
     build_contacts,
 )
@@ -67,12 +72,63 @@ def test_a_line_says_whether_the_players_and_the_places_stand_out() -> None:
     assert [row.places_differ for row in rows] == [True, False, None]
 
 
-def test_a_block_is_open_where_a_line_is_marked_or_a_map_drawn() -> None:
-    blocks = build_contacts(
-        night(contacts(chance=1), contacts(901, places=PLACES), contacts(902, most_hit=MOST_HIT))
-    ).blocks
+def test_a_role_s_line_writes_its_figures_out() -> None:
+    [row] = build_contacts(night(contacts(roles=UNEVEN_ROLES))).rows
 
-    assert [block.is_open for block in blocks] == [True, True, False]
+    nothing = {"deaths": None, "kills_deaths": None}
+    assert row.roles == (
+        RoleRow(
+            role="tank", contacts="20,0", kills_contacts="20,0", marked=False, chance=None,
+            apart=False, **nothing,
+        ),
+        RoleRow(
+            role="healer", contacts="12,0", kills_contacts="9,0", marked=True, chance=8,
+            apart=False, **nothing,
+        ),
+        RoleRow(
+            role="damage", contacts="48,0", kills_contacts="19,0", deaths="3,2",
+            kills_deaths="moins de 0,1", marked=True, chance=0, apart=True,
+        ),
+    )
+
+
+def test_a_role_says_nothing_of_kills_that_are_not_there() -> None:
+    """A phase the kills left before our pulls came, then a night with no kill near it."""
+    unmet, lone = build_contacts(
+        night(contacts(roles=UNMET_ROLES), contacts(901, roles=LONE_ROLES))
+    ).rows
+
+    assert [each.contacts for each in unmet.roles] == ["20,0", "10,0", "20,0"]
+    assert [(each.role, each.contacts) for each in lone.roles] == [
+        ("tank", "20,0"), ("healer", "10,0"), ("damage", "18,0"), (None, "2,0")
+    ]
+    for each in (*unmet.roles, *lone.roles):
+        assert (each.kills_contacts, each.kills_deaths, each.marked) == (None, None, False)
+
+
+def test_a_night_that_is_not_over_marks_no_role_and_keeps_its_figures() -> None:
+    [row] = build_contacts(night(contacts(roles=UNEVEN_ROLES)), is_over=False).rows
+
+    assert [each.contacts for each in row.roles] == ["20,0", "12,0", "48,0"]
+    assert [(each.marked, each.chance, each.apart) for each in row.roles] == [
+        (False, None, False)
+    ] * 3
+
+
+def test_a_block_is_open_where_a_line_is_marked_a_map_drawn_or_a_role_apart() -> None:
+    """A role that is marked and no more opens nothing."""
+    marked = (*UNEVEN_ROLES[:2], ROLES[2])
+    night_ = night(
+        contacts(chance=1), contacts(901, places=PLACES), contacts(902, most_hit=MOST_HIT),
+        contacts(903, roles=UNEVEN_ROLES), contacts(904, roles=marked),
+    )
+
+    assert [block.is_open for block in build_contacts(night_).blocks] == [
+        True, True, False, True, False
+    ]
+    assert [block.is_open for block in build_contacts(night_, is_over=False).blocks] == [
+        False, True, False, False, False
+    ]
 
 
 def test_an_ability_none_of_our_pulls_met_has_a_line_and_no_block() -> None:
````

Modify `tests/lab/test_night_measures.py`:

````diff
--- a/tests/lab/test_night_measures.py
+++ b/tests/lab/test_night_measures.py
@@ -337,6 +337,20 @@ def test_the_file_holds_each_line_of_the_contacts_table_and_no_player(con: Conne
         "measure": "death.1.900", "ability": "Bolt 900", "ability_id": 900, "on_ticks": False,
         "phase": "P1", "pulls": 4, "contacts": "80,0", "kills_contacts": "48,0",
         "deaths": "2,0", "kills_deaths": "0", "marked": True, "chance": 3,
+        "roles": [
+            {
+                "role": "tank", "contacts": "20,0", "kills_contacts": "20,0", "deaths": None,
+                "kills_deaths": None, "marked": False, "chance": None, "apart": False,
+            },
+            {
+                "role": "healer", "contacts": "12,0", "kills_contacts": "9,0", "deaths": None,
+                "kills_deaths": None, "marked": True, "chance": 8, "apart": False,
+            },
+            {
+                "role": "damage", "contacts": "48,0", "kills_contacts": "19,0", "deaths": "3,2",
+                "kills_deaths": "moins de 0,1", "marked": True, "chance": 0, "apart": True,
+            },
+        ],
         "players_uneven": True, "places_differ": False,
         "before": {
             "ours": "140,7", "kills": "117,5",
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_contacts_model.py tests/lab/test_night_measures.py -q`

Expected: one error while collecting `tests/lab/test_contacts_model.py`, `ImportError: cannot import name 'RoleRow' from 'wowperf.lab.contacts_model'`: the line has no roles yet.

- [ ] **Step 3: Write the roles on the line**

Modify `src/wowperf/lab/contacts_model.py`:

````diff
--- a/src/wowperf/lab/contacts_model.py
+++ b/src/wowperf/lab/contacts_model.py
@@ -30,6 +30,7 @@ from wowperf.lab.contacts import (
     Kind,
     NightContacts,
     Places,
+    RoleContacts,
     TollPair,
 )
 from wowperf.lab.figures import (
@@ -123,11 +124,29 @@ class JustBefore(Frozen):
     abilities: tuple[BeforeRow, ...]
 
 
+class RoleRow(Frozen):
+    """One role's part of a line: the contacts of its players together, and their deaths for a
+    hundred of them. `role` is None for the players the log gives no role. A figure is None
+    where there is nothing to count over, and a side's deaths where it took too few contacts on
+    the role. `chance` goes with a mark, and `apart` with a marked role that stands apart from
+    the others together."""
+
+    role: str | None
+    contacts: str | None
+    kills_contacts: str | None
+    deaths: str | None
+    kills_deaths: str | None
+    marked: bool
+    chance: int | None
+    apart: bool
+
+
 class ContactRow(Frozen):
     """One line of the table. `measure` is the key of the ability's deaths in « Ce qui bouge ».
     `phase` is None on a boss that names none. A figure is None where there is nothing to count
-    over. `chance` goes with a mark. `places_differ` is None where the two sides could not be
-    compared. `before` is None where no contact can tell what came before it."""
+    over. `chance` goes with a mark. `roles` shares the line among the roles of the players hit,
+    and is empty where no pull reached the phase. `places_differ` is None where the two sides
+    could not be compared. `before` is None where no contact can tell what came before it."""
 
     measure: str
     ability: str | None
@@ -141,6 +160,7 @@ class ContactRow(Frozen):
     kills_deaths: str | None
     marked: bool
     chance: int | None
+    roles: tuple[RoleRow, ...]
     players_uneven: bool
     places_differ: bool | None
     before: JustBefore | None
@@ -259,6 +279,20 @@ def _just_before(before: Before) -> JustBefore:
     )
 
 
+def _role_row(found: RoleContacts, is_over: bool) -> RoleRow:
+    kills = found.kills
+    return RoleRow(
+        role=found.role,
+        contacts=_figure(found.ours.contacts),
+        kills_contacts=None if kills is None else _figure(kills.contacts),
+        deaths=_figure(found.ours.deaths),
+        kills_deaths=None if kills is None else _figure(kills.deaths),
+        marked=is_over and found.is_marked,
+        chance=found.chance if is_over else None,
+        apart=is_over and found.is_apart,
+    )
+
+
 def _row(found: AbilityContacts, is_over: bool) -> ContactRow:
     kills = found.kills
     return ContactRow(
@@ -274,6 +308,7 @@ def _row(found: AbilityContacts, is_over: bool) -> ContactRow:
         kills_deaths=None if kills is None else _figure(kills.deaths),
         marked=is_over and found.is_marked,
         chance=found.chance if is_over else None,
+        roles=tuple(_role_row(each, is_over) for each in found.roles),
         players_uneven=bool(found.most_hit),
         places_differ=found.places is not None if found.compared else None,
         before=None if found.before is None else _just_before(found.before),
@@ -381,7 +416,10 @@ def build_contacts(night: NightContacts, *, is_over: bool = True) -> ContactsVie
         blocks.append(
             ContactBlock(
                 row=row,
-                is_open=row.marked or bool(row.places_differ),
+                is_open=(
+                    row.marked or bool(row.places_differ)
+                    or any(each.apart for each in row.roles)
+                ),
                 touches=thousands_text(found.touches),
                 is_split=len(found.tolls) > 1,
                 causes=_causes(found.tolls),
````

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_contacts_model.py tests/lab/test_night_measures.py tests/lab/test_contacts_page.py -q`

Expected: 91 passed.

- [ ] **Step 5: Run the check, then commit**

The check of « The check every task runs ». Then commit the four files by name, with this message and the `Co-Authored-By:` line:

```
Carry the roles on each line of the contacts' section

The page and the measures file read the view, not the rule. Each line now
carries its roles with every figure written out, so that the template words
them and the measures file gives a note's author what the page shows. A
block opens where a role stands apart, since an ability that is not marked
can hide one. A night that is not over marks no role, for the reason it marks
no ability.
```

---

### Task 4: Draw the roles in the contacts' section of the night page

The page (design §5). « Sur qui » opens every block on the table of roles, then names the players as today. The
section's table names beside an ability the roles that stand apart. A marked role has the dot and a tooltip of its own,
and the method gains its line.

**Files:**
- Modify: `src/wowperf/lab/contacts_model.py`, `src/wowperf/lab/pages/contacts.html.j2`, `src/wowperf/lab/pages/contacts.css`
- Test (modify): `tests/lab/test_contacts_page.py`

**Interfaces:**
- Consumes: `ContactRow.roles` and `RoleRow` of Task 3; `ROLE_APART_PERCENT` of Task 1; `kit.ask` and `kit.value` of the lab's kit, as they are
- Produces:
  - `ContactRules.role_apart_times: str`, « 1,5 », written from `ROLE_APART_PERCENT`
  - the roles' table, one row per role, named Tanks, Soigneurs, DPS and Rôle inconnu
  - the mention « · trop sur : DPS » beside an ability, with the tooltip `tip-h-role-apart`
  - one tooltip per marked role, `tip-hot-<measure>-<role>`, `unknown` for a player with no role
  - the method's line « Par rôle. »

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_contacts_page.py`:

````diff
--- a/tests/lab/test_contacts_page.py
+++ b/tests/lab/test_contacts_page.py
@@ -7,10 +7,12 @@ from tests.lab.contact_nights import (
     JUST_BEFORE,
     MOST_HIT,
     PLACES,
+    UNEVEN_ROLES,
     contacts,
     lone_contacts,
     night,
     rich_contacts,
+    role,
 )
 from tests.lab.openings import FIRST, LIVE, measures, night_html, reading
 from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
@@ -30,6 +32,7 @@ from wowperf.lab.contacts import (
     LEAST_CONTACTS,
     MORE_PERCENT,
     MOST_BEFORE,
+    ROLE_APART_PERCENT,
     NightContacts,
     Rates,
 )
@@ -95,8 +98,8 @@ def test_every_figure_of_the_section_carries_a_badge() -> None:
 
     headers = re.findall(r'<th[^>]*class="num"[^>]*>(.*?)</th>', html, re.S)
     # The table, one kind of contact beside another then three alone, what came before three of
-    # them, and the players.
-    assert len(headers) == 5 + 4 + 3 * 2 + 3 * 2 + 3
+    # them, the roles of each of the four, and the players.
+    assert len(headers) == 5 + 4 + 3 * 2 + 3 * 2 + 4 * 4 + 3
     assert all('<span class="badge badge-derived">' in header for header in headers)
     for title in re.findall(r"<h3>(.*?)</h3>", html, re.S):
         assert title == "Sur qui" or '<span class="badge badge-derived">' in title
@@ -108,7 +111,7 @@ def test_a_line_sets_our_two_figures_beside_the_kills() -> None:
     rows = table_rows(page(rich_contacts()))
 
     assert rows == [
-        "Bolt 900 P1 4 80,0 48,0 2,0 0",
+        "Bolt 900 · trop sur : DPS P1 4 80,0 48,0 2,0 0",
         "Bolt 901 P1 4 50,0 48,0 2,0 0",
         "Bolt 902 ( tic par tic ) P2 4 50,0 — 2,0 —",
         "Bolt 903 P3 2 50,0 48,0 2,0 0",
@@ -118,7 +121,7 @@ def test_a_line_sets_our_two_figures_beside_the_kills() -> None:
 def test_a_mark_says_the_gap_and_how_often_chance_makes_it() -> None:
     html = page(rich_contacts())
 
-    assert section(html).count('class="hot"') == 1
+    assert section(html).split("<details")[0].count('class="hot"') == 1
     tip = said(tip_text(html, "tip-hot-death.1.900"))
     assert tip == (
         "Bolt 900, P1 · dérivé Nous : 80,0 · kills proches : 48,0, pour 10 min "
@@ -447,6 +450,119 @@ def test_the_players_hit_most_are_described_and_not_judged() -> None:
     assert "Aucun groupe de joueurs n'est nettement plus touché" in said(found["Bolt 901, P1"])
 
 
+def on_whom(block: str) -> str:
+    """What a block says of whom its ability hits, up to its next title."""
+    return said(block.split("<h3>Sur qui</h3>")[1].split("<h3>")[0])
+
+
+def test_on_whom_opens_on_the_roles_beside_the_kills() -> None:
+    found = blocks(page(rich_contacts()))
+
+    shown = on_whom(found["Bolt 900, P1"])
+    assert shown.startswith(
+        "Les mêmes fois touchés, selon le rôle du joueur touché : ces lignes font ensemble la "
+        "ligne du tableau du haut. Un point : ce rôle est nettement plus touché que le même rôle "
+        "dans les kills proches, par la règle du point du tableau du haut. Il y est nommé quand "
+        "son rapport aux kills fait au moins 1,5 fois celui des autres rôles ensemble. "
+        "Le tableau décrit, il ne juge pas : un tank est là où le boss frappe. "
+        f"Sous {LEAST_CONTACTS} fois touchés, les morts pour 100 ne sont pas données."
+    )
+    assert (
+        "Tanks 20,0 20,0 — — Soigneurs 12,0 9,0 — — DPS 48,0 19,0 3,2 moins de 0,1 "
+        "Les 2 joueurs les plus touchés"
+    ) in shown
+    assert "DPS 20,0 19,0 — — Aucun groupe de joueurs" in on_whom(found["Bolt 901, P1"])
+    # A phase the kills never had: their columns stay, with nothing in them.
+    assert "Tanks 20,0 — — — Soigneurs" in on_whom(found["Bolt 902, P2"])
+
+
+def test_a_marked_role_has_the_dot_and_says_why_in_its_own_tooltip() -> None:
+    html = page(rich_contacts())
+    block = blocks(html)["Bolt 900, P1"]
+
+    assert re.findall(r'class="hot" tabindex="0" data-tip="(tip-hot-[^"]+)">([^<]+)', block) == [
+        ("tip-hot-death.1.900-healer", "12,0"), ("tip-hot-death.1.900-damage", "48,0")
+    ]
+    assert said(tip_text(html, "tip-hot-death.1.900-healer")) == (
+        "Soigneurs · Bolt 900, P1 · dérivé Nous : 12,0 · kills proches : 9,0, pour 10 min "
+        "Un écart aussi grand sort dans 8 % des tirages au hasard "
+        "Son rapport aux kills ne fait pas 1,5 fois celui des autres rôles ensemble : ce rôle "
+        "n'est pas nommé dans le tableau du haut"
+    )
+    assert said(tip_text(html, "tip-hot-death.1.900-damage")) == (
+        "DPS · Bolt 900, P1 · dérivé Nous : 48,0 · kills proches : 19,0, pour 10 min "
+        "Aucun tirage au hasard ne fait un écart aussi grand "
+        "À part : son rapport aux kills fait au moins 1,5 fois celui des autres rôles ensemble"
+    )
+    assert 'class="hot"' not in blocks(html)["Bolt 901, P1"]
+
+
+def test_the_table_names_beside_an_ability_the_roles_that_stand_apart() -> None:
+    """A role that is marked and no more is not named, and neither is one of a line that names
+    none."""
+    both = (role("tank", 9, 2, chance=1, is_apart=True), *UNEVEN_ROLES[1:])
+    html = page(night(contacts(900, roles=both), contacts(901)))
+
+    first, second = table_rows(html)
+    assert first.startswith("Bolt 900 · trop sur : tanks, DPS P1")
+    assert second.startswith("Bolt 901 P1")
+    assert said(tip_text(html, "tip-h-role-apart")) == (
+        "Un rôle nommé ici est nettement plus touché que le même rôle dans les kills proches, "
+        "et son rapport aux kills fait au moins 1,5 fois celui des autres rôles ensemble. "
+        "Le détail est dans « Sur qui », sous le sort."
+    )
+    assert "tip-h-role-apart" not in page(night(contacts(901)))
+
+
+def test_a_role_that_stands_apart_opens_the_block_of_an_ability_that_is_not_marked() -> None:
+    html = section(page(night(contacts(900, roles=UNEVEN_ROLES), contacts(901))))
+
+    assert 'class="hot"' not in html.split("<details")[0]
+    assert re.findall(r'<details class="card ct" id="contact-([^"]+)"( open)?>', html) == [
+        ("death.1.900", " open"), ("death.1.901", "")
+    ]
+
+
+def test_without_a_kill_near_us_the_roles_are_ours_alone() -> None:
+    shown = on_whom(blocks(page(lone_contacts()))["Bolt 900, tout le pull"])
+
+    assert shown.startswith(
+        "Les mêmes fois touchés, selon le rôle du joueur touché : ces lignes font ensemble la "
+        "ligne du tableau du haut. Le tableau décrit, il ne juge pas"
+    )
+    assert "Tanks 20,0 — Soigneurs 10,0 — DPS 18,0 — Rôle inconnu 2,0 —" in shown
+
+
+def test_a_phone_says_of_each_role_s_figure_what_it_counts_and_whose_it_is() -> None:
+    block = blocks(page(rich_contacts()))["Bolt 901, P1"]
+
+    roles = block.split("<h3>Sur qui</h3>")[1].split("</table>")[0]
+    assert roles.count('data-l="Rôle"') == 3
+    for label in ("Fois touchés pour 10 min", "Morts pour 100 fois"):
+        for side in ("nous", "kills proches"):
+            assert roles.count(f'data-l="{label}, {side}"') == 3
+
+
+def test_the_method_states_how_the_roles_are_read() -> None:
+    method = said(page(rich_contacts()).split('id="methode"')[1])
+    alone = said(page(lone_contacts()).split('id="methode"')[1])
+    live = night_html(rich_rows(), LIVE, contacts=build_contacts(rich_contacts(), is_over=False))
+    followed = said(live.split('id="methode"')[1])
+    times = f"{1 + ROLE_APART_PERCENT // 100},{ROLE_APART_PERCENT % 100 // 10}"
+
+    for text in (method, alone, followed):
+        assert "Par rôle. Le rôle est celui de la spécialisation du joueur dans ce pull" in text
+        assert f"demandent {LEAST_CONTACTS} fois touchés de ce côté" in text
+    read_as_ours = "Les rôles des kills sont lus à nos moments, comme le reste."
+    assert read_as_ours in method and read_as_ours in followed and read_as_ours not in alone
+    rule = (
+        f"son rapport aux kills fait au moins {times} fois celui des autres rôles ensemble : "
+        "trois rôles au-dessus des kills de la même façon ne désignent personne. "
+        f"Le {times} est un choix, pas une mesure."
+    )
+    assert rule in method and rule not in followed and rule not in alone
+
+
 def test_a_player_hit_alone_is_named_in_the_singular() -> None:
     alone = night(contacts(900, most_hit=MOST_HIT[:1]))
 
@@ -567,9 +683,13 @@ def test_a_followed_night_marks_nothing_and_keeps_every_figure() -> None:
     over = page(rich_contacts())
     html = night_html(rich_rows(), LIVE, contacts=build_contacts(rich_contacts(), is_over=False))
 
-    for gone in ('class="hot"', 'data-tip="tip-hot-', 'id="tip-hot-', "Un écart aussi grand sort"):
+    for gone in (
+        'class="hot"', 'data-tip="tip-hot-', 'id="tip-hot-', "Un écart aussi grand sort",
+        "trop sur", "tip-h-role-apart", "Un point : ce rôle",
+    ):
         assert gone in over and gone not in html, gone
-    assert table_rows(html) == table_rows(over)
+    assert table_rows(html) == [row.replace(" · trop sur : DPS", "") for row in table_rows(over)]
+    assert "Soigneurs 12,0 9,0 — — DPS 48,0 19,0 3,2 moins de 0,1" in said(section(html))
     assert_self_contained(html, followed=True)
     assert_every_tooltip_is_named(html)
     # A map shows where, and judges nothing.
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_contacts_page.py -q`

Expected: 9 failed, 41 passed. The nine are the tests of the roles' table, of a marked role's dot and tooltip, of the mention, of the page with no kill, of the phone's labels, of the method's line and of the followed night, with the two that count the section's badges and read the table's first row. `test_a_role_that_stands_apart_opens_the_block_of_an_ability_that_is_not_marked` passes already: Task 3 opens the block, and this test holds it on the page.

- [ ] **Step 3: Draw the roles**

Modify `src/wowperf/lab/contacts_model.py`:

````diff
--- a/src/wowperf/lab/contacts_model.py
+++ b/src/wowperf/lab/contacts_model.py
@@ -22,6 +22,7 @@ from wowperf.lab.contacts import (
     MORE_PERCENT,
     MOST_BEFORE,
     MOST_HIT,
+    ROLE_APART_PERCENT,
     AbilityContacts,
     Bar,
     Before,
@@ -78,6 +79,7 @@ class ContactRules(Frozen):
     drawn_yards: int
     drawn_percent: str
     apart_percent: int
+    role_apart_times: str
     deals: int
     chance_percent: int
 
@@ -100,6 +102,7 @@ CONTACT_RULES = ContactRules(
     drawn_yards=DRAWN_YARDS,
     drawn_percent=percent_text(100 * DRAWN_SHARE),
     apart_percent=APART_PERCENT,
+    role_apart_times=tenths_text((100 + ROLE_APART_PERCENT) / 100),
     deals=DEALS,
     chance_percent=CHANCE_PERCENT,
 )
````

Modify `src/wowperf/lab/pages/contacts.html.j2`:

````diff
--- a/src/wowperf/lab/pages/contacts.html.j2
+++ b/src/wowperf/lab/pages/contacts.html.j2
@@ -7,6 +7,8 @@
 {% macro side(name, tone) %}<span class="nl nt-{{ tone }}"><i class="sw"></i>{{ name }}</span>{% endmacro %}
 {% macro ours() %}{{ side("Nous", "latest") }}{% endmacro %}
 {% macro kills() %}{{ side("Kills proches", "kills") }}{% endmacro %}
+{% macro role_name(role) %}{% if role == "tank" %}tanks{% elif role == "healer" %}soigneurs{% elif role == "damage" %}DPS{% else %}rôle inconnu{% endif %}{% endmacro %}
+{% macro apart(row) %}{% set named = row.roles | selectattr("apart") | list %}{% if named %} <small>· {% set words %}trop sur : {% for each in named %}{{ role_name(each.role) }}{% if not loop.last %}, {% endif %}{% endfor %}{% endset %}{{ kit.ask(words, "tip-h-role-apart") }}</small>{% endif %}{% endmacro %}
 {% macro ours_of(row) %}{% if row.marked %}<span class="hot" tabindex="0" data-tip="tip-hot-{{ row.measure }}">{{ row.contacts }}</span>{% else %}{{ kit.value(row.contacts or "—") }}{% endif %}{% endmacro %}
 {% macro table(contacts, spells) %}
 <div class="card scroll">
@@ -15,7 +17,7 @@
 <tr>{% for _ in range(2) %}<th class="num">{{ ours() }} {{ kit.badge("derived") }}</th>{% if contacts.kills %}<th class="num">{{ kills() }} {{ kit.badge("derived") }}</th>{% endif %}{% endfor %}</tr></thead>
 <tbody>
 {% for row in contacts.rows %}
-<tr><td data-l="Sort">{{ kit.spell(ability(row), row.ability_id, spells) }}{% if row.on_ticks %} <small>({{ kit.ask("tic par tic", "tip-h-ticks") }})</small>{% endif %}</td><td data-l="Phase">{{ phase(row) }}</td><td class="num" data-l="Pulls">{{ kit.value(row.pulls) }}</td><td class="num" data-l="Fois touchés pour 10 min, nous">{{ ours_of(row) }}</td>{% if contacts.kills %}<td class="num" data-l="Fois touchés pour 10 min, kills proches">{{ kit.value(row.kills_contacts or "—") }}</td>{% endif %}<td class="num" data-l="Morts pour 100 fois, nous">{{ kit.value(row.deaths or "—") }}</td>{% if contacts.kills %}<td class="num" data-l="Morts pour 100 fois, kills proches">{{ kit.value(row.kills_deaths or "—") }}</td>{% endif %}</tr>
+<tr><td data-l="Sort">{{ kit.spell(ability(row), row.ability_id, spells) }}{% if row.on_ticks %} <small>({{ kit.ask("tic par tic", "tip-h-ticks") }})</small>{% endif %}{{ apart(row) }}</td><td data-l="Phase">{{ phase(row) }}</td><td class="num" data-l="Pulls">{{ kit.value(row.pulls) }}</td><td class="num" data-l="Fois touchés pour 10 min, nous">{{ ours_of(row) }}</td>{% if contacts.kills %}<td class="num" data-l="Fois touchés pour 10 min, kills proches">{{ kit.value(row.kills_contacts or "—") }}</td>{% endif %}<td class="num" data-l="Morts pour 100 fois, nous">{{ kit.value(row.deaths or "—") }}</td>{% if contacts.kills %}<td class="num" data-l="Morts pour 100 fois, kills proches">{{ kit.value(row.kills_deaths or "—") }}</td>{% endif %}</tr>
 {% endfor %}
 </tbody>
 </table>
@@ -80,8 +82,21 @@
 <div class="cx">{% for bar in block.bars %}<span>{{ bar.label or "" }}</span>{% endfor %}</div>
 {% endif %}
 {% endmacro %}
-{% macro players(block) %}
+{% macro role_row(row, role, with_kills) %}
+<tr><td data-l="Rôle">{{ kit.role_label(role.role) }}</td><td class="num" data-l="Fois touchés pour 10 min, nous">{% if role.marked %}<span class="hot" tabindex="0" data-tip="tip-hot-{{ row.measure }}-{{ role.role or "unknown" }}">{{ role.contacts }}</span>{% else %}{{ kit.value(role.contacts or "—") }}{% endif %}</td>{% if with_kills %}<td class="num" data-l="Fois touchés pour 10 min, kills proches">{{ kit.value(role.kills_contacts or "—") }}</td>{% endif %}<td class="num" data-l="Morts pour 100 fois, nous">{{ kit.value(role.deaths or "—") }}</td>{% if with_kills %}<td class="num" data-l="Morts pour 100 fois, kills proches">{{ kit.value(role.kills_deaths or "—") }}</td>{% endif %}</tr>
+{% endmacro %}
+{% macro players(block, with_kills, is_over) %}
 <h3>Sur qui</h3>
+<p class="note">Les mêmes fois touchés, selon le rôle du joueur touché : ces lignes font ensemble la ligne du tableau du haut. {% if with_kills and is_over %}Un point : ce rôle est nettement plus touché que le même rôle dans les kills proches, par la règle du point du tableau du haut. Il y est nommé quand son rapport aux kills fait au moins {{ contact_rules.role_apart_times }} fois celui des autres rôles ensemble. {% endif %}Le tableau décrit, il ne juge pas : un tank est là où le boss frappe. Sous {{ contact_rules.least_contacts }} fois touchés, les morts pour 100 ne sont pas données.</p>
+<table class="stack why">
+<thead><tr><th rowspan="2">Rôle</th><th{% if with_kills %} colspan="2"{% endif %}>Fois touchés, pour 10 min</th><th{% if with_kills %} colspan="2"{% endif %}>Morts pour 100 fois touchés</th></tr>
+<tr>{% for _ in range(2) %}<th class="num">{{ ours() }} {{ kit.badge("derived") }}</th>{% if with_kills %}<th class="num">{{ kills() }} {{ kit.badge("derived") }}</th>{% endif %}{% endfor %}</tr></thead>
+<tbody>
+{% for role in block.row.roles %}
+{{ role_row(block.row, role, with_kills) }}
+{% endfor %}
+</tbody>
+</table>
 {% set played = "Pulls joués dans la phase" if block.row.phase else "Pulls joués" %}
 {% if block.players %}
 <p class="note">{% if block.players | length == 1 %}Le joueur le plus touché.{% else %}Les {{ block.players | length }} joueurs les plus touchés.{% endif %} Un joueur dont c'est le rôle d'être là est touché plus que les autres : le tableau décrit, il ne juge pas.</p>
@@ -130,7 +145,7 @@
 {{ before(block.row, spells, contacts.kills) }}
 {% endif %}
 {{ bars(block, contacts.kills) }}
-{{ players(block) }}
+{{ players(block, contacts.kills, opening.is_over) }}
 {% if block.row.places_differ is not none %}
 {{ places(block) }}
 {% endif %}
@@ -155,6 +170,7 @@
 <li><b>Pourquoi on en meurt.</b> « Plusieurs à la fois » : au moins deux coups du sort sur le même joueur, chacun {{ contact_rules.gap_seconds }} s au plus après le précédent. Ces fois-là ont leur colonne quand la soirée compte au moins {{ contact_rules.least_contacts }} de chaque sorte ; sinon tout est lu ensemble, comme pour un sort compté tic par tic. Vie enlevée : ce que prennent ensemble les coups d'une même fois, boucliers et dégâts en trop compris, en % de la vie maximale ; c'est une médiane, et elle peut dépasser 100 %. Les dégâts sur la durée d'un sort compté sur ses coups directs n'y sont pas, alors qu'une mort par eux compte. Déjà blessé : le joueur avait moins de {{ contact_rules.hurt_percent }} % de sa vie juste avant le premier coup. Un coup que les boucliers prennent en entier n'a pas de lecture de vie dans le journal, et peut donc manquer à ces deux lignes. Une mort compte pour la dernière fois où ce joueur a été touché avant elle.{% if contacts.kills %} Sous {{ contact_rules.least_contacts }} fois touchés côté kills, comptées à nos moments, une colonne ne donne que leur part, ou que leurs morts quand tout est lu ensemble.{% endif %} Les {{ contact_rules.hurt_percent }} % et les {{ contact_rules.least_contacts }} fois sont des choix, pas des mesures.</li>
 <li><b>Juste avant.</b> Tout ce que le joueur a pris dans les {{ contact_rules.before_seconds }} s avant d'être touché par le sort, tics et boucliers compris, de n'importe quel sort, celui-ci compris ; en moyenne, blessé ou non, sur toutes les fois où le journal donne sa vie maximale. Ce qu'un joueur s'inflige lui-même n'y est pas : un défensif qui étale un coup dans le temps le ferait compter deux fois. Au plus {{ contact_rules.most_before }} sorts, {% if contacts.kills %}ceux dont l'écart est le plus large, s'ils prennent au moins {{ contact_rules.least_before_percent }} % d'une vie d'un côté ou de l'autre.{% else %}ceux qui prennent le plus, s'ils prennent au moins {{ contact_rules.least_before_percent }} % d'une vie.{% endif %}{% if contacts.kills %} Sous {{ contact_rules.least_contacts }} fois touchés côté kills, les kills ne sont pas lus. Ils sont enregistrés sans leurs soins : la page ne dit pas si nous sommes moins bien soignés qu'eux.{% endif %} Les dégâts sont lus après réduction : moins de défensifs se lit comme plus de dégâts. Les {{ contact_rules.before_seconds }} s, les {{ contact_rules.most_before }} sorts et le {{ contact_rules.least_before_percent }} % sont des choix, pas des mesures.</li>
 <li><b>Quand et sur qui.</b> Une barre fait {{ contact_rules.bar_seconds }} s, et demande au moins {{ contact_rules.bar_pulls }} pulls qui y sont arrivés et {{ contact_rules.bar_least_seconds }} s passées dedans à eux tous. Les {{ contact_rules.most_hit }} joueurs les plus touchés sont montrés quand ils le sont au moins {{ contact_rules.more_percent }} % de plus qu'à parts égales, et que redistribuer {{ contact_rules.deals }} fois les fois touchés de chaque pull entre ses joueurs ne donne un partage aussi inégal que dans {{ contact_rules.chance_percent }} % des tirages au plus.</li>
+<li><b>Par rôle.</b> Le rôle est celui de la spécialisation du joueur dans ce pull : tank, soigneur ou DPS. Les fois touchés d'un rôle sont celles de tous ses joueurs ensemble, et les rôles font à eux tous la ligne du sort. {% if contacts.kills %}Les rôles des kills sont lus à nos moments, comme le reste. {% if opening.is_over %}Un rôle a un point par la règle du point, lue sur ses seules fois touchés. Il est nommé à côté du sort, « trop sur », quand il a un point et que son rapport aux kills fait au moins {{ contact_rules.role_apart_times }} fois celui des autres rôles ensemble : trois rôles au-dessus des kills de la même façon ne désignent personne. Le {{ contact_rules.role_apart_times }} est un choix, pas une mesure. {% endif %}{% endif %}Les morts pour 100 fois touchés d'un rôle demandent {{ contact_rules.least_contacts }} fois touchés de ce côté. Un kill qui joue plus de joueurs d'un rôle a plus de joueurs à toucher : le total d'un rôle ne corrige pas cela.</li>
 {% endmacro %}
 {% macro tips(contacts) %}
 {% if contacts.rows %}
@@ -175,6 +191,14 @@
 {% for row in contacts.rows if row.marked %}
 {% call kit.tip("tip-hot-" ~ row.measure) %}<b>{{ ability(row) }}, {{ phase(row) }}</b> · {{ kit.badge_word("derived") }}<br>Nous : {{ row.contacts }} · kills proches : {{ row.kills_contacts }}, pour 10 min<br>{% if row.chance %}Un écart aussi grand sort dans {{ row.chance }} % des tirages au hasard{% else %}Aucun tirage au hasard ne fait un écart aussi grand{% endif %}{% endcall %}
 {% endfor %}
+{% if contacts.rows | map(attribute="roles") | sum(start=()) | selectattr("apart") | list %}
+{% call kit.tip("tip-h-role-apart") %}Un rôle nommé ici est nettement plus touché que le même rôle dans les kills proches, et son rapport aux kills fait au moins {{ contact_rules.role_apart_times }} fois celui des autres rôles ensemble. Le détail est dans « Sur qui », sous le sort.{% endcall %}
+{% endif %}
+{% for block in contacts.blocks %}
+{% for role in block.row.roles if role.marked %}
+{% call kit.tip("tip-hot-" ~ block.row.measure ~ "-" ~ (role.role or "unknown")) %}<b>{{ kit.role_label(role.role) }} · {{ ability(block.row) }}, {{ phase(block.row) }}</b> · {{ kit.badge_word("derived") }}<br>Nous : {{ role.contacts }} · kills proches : {{ role.kills_contacts }}, pour 10 min<br>{% if role.chance %}Un écart aussi grand sort dans {{ role.chance }} % des tirages au hasard{% else %}Aucun tirage au hasard ne fait un écart aussi grand{% endif %}<br>{% if role.apart %}À part : son rapport aux kills fait au moins {{ contact_rules.role_apart_times }} fois celui des autres rôles ensemble{% else %}Son rapport aux kills ne fait pas {{ contact_rules.role_apart_times }} fois celui des autres rôles ensemble : ce rôle n'est pas nommé dans le tableau du haut{% endif %}{% endcall %}
+{% endfor %}
+{% endfor %}
 {% for block in contacts.blocks %}
 {% for bar in block.bars %}
 {% call kit.tip(bar.tip_id) %}<b>De {{ bar.start }} à {{ bar.end }}</b> · {{ kit.badge_word("derived") }}<br>Nous : {{ bar.ours }} par minute{% if contacts.kills %}<br>Kills proches : {% if bar.kills %}{{ bar.kills }} par minute{% else %}trop peu de pulls, ou de temps{% endif %}{% endif %}{% endcall %}
````

Modify `src/wowperf/lab/pages/contacts.css`:

````diff
--- a/src/wowperf/lab/pages/contacts.css
+++ b/src/wowperf/lab/pages/contacts.css
@@ -3,6 +3,7 @@
 .hot:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
 .ct>summary{margin:0;font-size:18px;font-weight:700}
 .ct h3{margin-top:20px}
+.ct table+.note{margin-top:16px}
 .cb{display:flex;height:150px;border-bottom:1px solid var(--line)}
 .cp{flex:1;display:flex;align-items:flex-end;gap:2px;padding:0 3px}
 .cp:hover{background:var(--panel)}
````

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_contacts_page.py tests/lab/test_night_page.py -q`

Expected: 106 passed.

- [ ] **Step 5: Run the check, then commit**

The check of « The check every task runs ». Then commit the four files by name, with this message and the `Co-Authored-By:` line:

```
Draw the roles in the contacts' section of the night page

"Sur qui" named up to six players, and only where they stood out: six names
do not say "the damage dealers", and the kills have no names to set beside
them. It now opens on a table of the roles, ours beside the kills', and the
section's table names beside an ability the roles that stand apart, so that
an excess reads at once as the whole raid's or as one role's.

A marked role has the dot of the ability's row and a tooltip of its own, and
the method states the two rules.
```

---

### Task 5: Tell a note's author what the roles of a contact say

The words (design §6). The measures file now gives each ability's contacts by role, and the skill that drafts a
night's note must say how to read them: a role is worth naming only where it stands apart, and never as a fault.

No test reads this prose, so none is written first: `tests/test_skills.py` checks the flags a skill names against the
commands, and this text names none. Run it all the same, since it reads the file.

**Files:**
- Modify: `.claude/skills/drafting-a-lab-note/SKILL.md`, `.claude/rules/lab.md`

**Interfaces:**
- Consumes: the keys of `roles` in the measures file, as Task 3 writes them: `role`, `contacts`, `kills_contacts`, `deaths`, `kills_deaths`, `marked`, `chance`, `apart`
- Produces: prose only

- [ ] **Step 1: Write the two texts**

Modify `.claude/skills/drafting-a-lab-note/SKILL.md`:

````diff
--- a/.claude/skills/drafting-a-lab-note/SKILL.md
+++ b/.claude/skills/drafting-a-lab-note/SKILL.md
@@ -113,6 +113,13 @@ are one contact, and a hit that took nothing is none.
   and still are without the last seconds of each of our stays in the phase and the time few kills
   lived; its `chance` is the share of the draws that do as much. A wide gap with no mark may come
   from those moments alone.
+- `roles` shares the entry among the roles of the players hit: `tank`, `healer`, `damage`, then `null`
+  where a player the log gives no role was hit. Each has the `contacts` of all its players together
+  and their `deaths` for a hundred of them, beside `kills_contacts` and `kills_deaths`, so the roles'
+  contacts add up to the entry's own. A side's `deaths` is `null` under twenty contacts on the role.
+  `marked` and `chance` are the entry's rule, read on the role's contacts alone. `apart` says that
+  the role is marked and that its ratio to the kills is at least half as large again as that of the
+  other roles together; no role is `apart` on an ability the kills never take.
 - `players_uneven`: a few players, six at most, take clearly more than the others. The page names
   them; the file does not.
 - `places_differ`: we are not hit where the kills are. `null` where nothing could be compared.
@@ -133,6 +140,12 @@ where few die, so ours is usually the higher: only a wide gap, on an ability tha
 the point is about surviving the hit, by health, defensives and healing. Where the gap is small or the
 kills have no figure, the file does not say which it is, and neither does the note.
 
+**On whom.** Say which role takes the hit, « surtout les DPS », only where that role is `apart`. A
+role that is `marked` and not `apart` does not stand out from the others: say nothing of it. Where
+a role stands apart on an ability that is not marked, the point is that role's and not the raid's.
+Never call it a fault: a role of two players is close to naming them, and one of them may stand
+there on purpose. Ask the raid leader before you write that a role should take it less.
+
 `before` says what the players hit had just taken, hurt or not. The file does not say how many were
 already hurt when the hit landed; the page does, and that makes a hit deadlier. An ability that takes
 far more from us than from the kills just before is the place to look first, and may deserve the point
````

Modify `.claude/rules/lab.md`:

````diff
--- a/.claude/rules/lab.md
+++ b/.claude/rules/lab.md
@@ -41,7 +41,10 @@ the share of our pulls still in that phase at that moment (`kill_cut.py`); the b
 whole, and a night page's bars set both sides at the same moment. `contacts.py` splits the deaths to
 each measured ability into how often it hits us and how often a hit kills, and sets how much a hit takes
 beside how many players it finds already hurt, and what they had taken in the ten seconds before, on any
-boss.
+boss. It also shares each ability's contacts among the roles of the players hit, ours beside the same
+role in the kills: a role is marked by the ability's own rule read on its contacts alone, and the page
+names it beside the ability only where it stands apart from the other roles together
+(`docs/plans/2026-12-27-lab-contacts-by-role-design.md`).
 
 The log states the boss's life only where a pull ends. `boss_life.py` rebuilds it from our hits, and
 that statement is its check: a pull that ends more than a point away is left out, and a night most of whose
````

- [ ] **Step 2: Run the tests that read them**

Run: `uv run pytest tests/test_skills.py tests/test_claude_md.py tests/test_design_index.py -q`

Expected: 97 passed.

- [ ] **Step 3: Run the whole suite, then commit**

Run `uv run ruff check .`, `uv run mypy` and `uv run pytest -n auto --dist worksteal -q`: the suite counted 8031 tests when this plan was written. Then commit the two files by name, with this message and the `Co-Authored-By:` line:

```
Tell a note's author what the roles of a contact say

The measures file now gives each ability's contacts by role, and nothing told
whoever drafts a note how to read them. Without it a marked role would be
named in a note where the page itself names none: a role is worth saying only
where it stands apart, and never as a fault, since a role of two players is
close to naming them.

The lab's rule gains the clause that the contacts are shared among roles.
```

---

### Task 6: Read our real nights, then close the plan

A new judgement is not done until real nights have exercised it (`CLAUDE.md`, « Invariants not to break »). This task
writes no code of the feature: it reads, compares, and moves what the build settled into the design.

**Files:**
- Modify: `docs/plans/2026-12-27-lab-contacts-by-role-design.md`, `docs/plans/README.md`
- Delete: `docs/plans/2026-12-27-lab-contacts-by-role-plan.md`

- [ ] **Step 1: Write our nights from a copy of the database**

Offline, it spends nothing. Other sessions may hold `lab-data/lab.duckdb`, and nothing is written under `lab-data/` or
`out/lab/` without the owner's yes: copy `lab-data/lab.duckdb`, `lab-data/notes/` and `lab-data/plans/` to the
scratchpad, and write the pages there. Save this script in the scratchpad, never in the repository. It prints figures
by role and by day only: no name and no report code.

````python
# Throwaway: writes each of our nights at one boss and difficulty with the command-line tool
# given, from a copy of the lab's database, and reads the roles back from the measures files.
#
# uv run python <scratchpad>/live_roles.py <.venv>/Scripts/wowperf.exe <copy of lab-data> <out>
import json
import subprocess
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import duckdb

ENCOUNTER, DIFFICULTY = 3492, 5
tool, data_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])

con = duckdb.connect(str(data_dir / "lab.duckdb"), read_only=True)
nights = con.execute(
    "SELECT report_code, min(report_start_ms) FROM fights "
    "WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? GROUP BY 1 ORDER BY 2",
    [ENCOUNTER, DIFFICULTY],
).fetchall()
con.close()

states: Counter[str] = Counter()
for code, started in nights:
    day = datetime.fromtimestamp(started / 1000, UTC).strftime("%d/%m")
    begun = time.perf_counter()
    done = subprocess.run(
        [str(tool), "lab", "night", code, "--boss", str(ENCOUNTER),
         "--data-dir", str(data_dir), "--out", str(out_dir)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    spent = time.perf_counter() - begun
    if done.returncode:
        print(f"== {day}: failed in {spent:.1f} s:", done.stderr.strip().splitlines()[-1:])
        continue
    measures = json.loads(
        (out_dir / f"{code}-{ENCOUNTER}.measures.json").read_text(encoding="utf-8")
    )
    print(f"== {day}: written in {spent:.1f} s, {measures['kills']} kills")
    for line in measures["contacts"]:
        roles = line["roles"]
        shown = " | ".join(
            f"{each['role']}: {each['contacts']} / {each['kills_contacts']}"
            f" d {each['deaths']} / {each['kills_deaths']}"
            f"{' MARKED ' + str(each['chance']) + '%' if each['marked'] else ''}"
            f"{' APART' if each['apart'] else ''}"
            for each in roles
        )
        print(f"   {line['ability']}, {line['phase']} [{line['pulls']} pulls, "
              f"{line['contacts']} / {line['kills_contacts']}"
              f"{', MARKED' if line['marked'] else ''}]: {shown}")
        if not line["pulls"]:
            states["line no pull reached"] += 1
            continue
        states["lines"] += 1
        marked = [each["role"] for each in roles if each["marked"]]
        apart = [each["role"] for each in roles if each["apart"]]
        for each in roles:
            states[f"rows of {each['role']}"] += 1
            states[f"marked {each['role']}"] += each["marked"]
            states[f"apart {each['role']}"] += each["apart"]
            states[f"no deaths for a hundred, ours, {each['role']}"] += each["deaths"] is None
            states[f"no deaths for a hundred, kills, {each['role']}"] += (
                each["kills_deaths"] is None
            )
        states["lines with four rows"] += len(roles) == 4
        if line["marked"]:
            states["ability marked, a role apart"] += bool(apart)
            states["ability marked, three roles marked, none apart"] += (
                len(marked) == 3 and not apart
            )
            states["ability marked, other"] += not apart and len(marked) != 3
        else:
            states["ability not marked, a role apart"] += bool(apart)
            states["ability not marked, a role marked, none apart"] += bool(marked) and not apart
            states["ability not marked, no role marked"] += not marked

print()
for state, count in sorted(states.items()):
    print(f"{count:4d}  {state}")
````

3492 is the encounter the lab holds most of our nights at, and 5 is Mythic. Where the lab holds a night at another
boss by then, run it there too: the rule knows no boss, and a second one is the first check of that.

- [ ] **Step 2: Set the counts beside this plan's**

The seven nights this plan read give the two tables under « How this plan was checked », and the design's §7 holds
their figures night by night. On the same nights the counts must be the same: a count that differs is a defect, of the
build or of this plan, to be found before anything else. A night added since then adds its lines: report its states
apart.

Report in the pull request how often each state occurred, and say again which never do. Name no player and no report
code there: a night is its date.

- [ ] **Step 3: Look at one page**

Serve the scratchpad's output folder over `python -m http.server`, since a file opened straight from the disk is shown
as a snapshot, and look at the latest night: the roles' table under « Sur qui », the mention beside an ability in the
section's table, and the tooltip of a marked role. Say in the pull request what was looked at, and at what width.

- [ ] **Step 4: Ask for the owner's word on the rest**

Three things wait for it, and none is done without it: writing the real pages again under `out/lab/`, the lab's
end-to-end tests (the section adds no request, so nothing to their price), and a second look at a phone's width, which
the owner set aside for now.

- [ ] **Step 5: Close the plan**

In `docs/plans/2026-12-27-lab-contacts-by-role-design.md`:

- the status line says built, and names the pull request where it named this plan;
- a section « What its plans settled » at the end takes the ten conflicts and the five choices listed above under
  « Conflicts found », each in a sentence or two, with the counts of Step 2 and the states that never occur;
- §8's sentence on what the build reports gives the time measured.

In `docs/plans/README.md`, the design's row loses « not built yet ». Then delete this plan, and check that no tracked
file still names it:

```
uv run python -m tests.design_index docs/plans
uv run pytest tests/test_design_index.py tests/test_claude_md.py -q
```

- [ ] **Step 6: Commit, and open the pull request**

Commit the documents by name. The pull request's description gives the counts of Step 2, what Step 3 looked at, and
what still waits for the owner's word.
