# The common page base, slice 3: the core's tooltips on the base's engine — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the core's five pages the tooltip engine the lab's pages have: a tooltip's panel is written once at the foot of the page, the spell or the timeline row it describes names it, and the base's script shows it at the pointer.

**Architecture:** A small registry in the render adapter, `Panels`, is handed to each page's template. A host asks it for a panel's id as the template writes the host, and a partial included after `</main>` writes each named panel once. The page's one `<script>` gains the base's `tips.js`. The domain layer and the view model do not change.

**Tech Stack:** Jinja2, plain CSS, a script with no dependency, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-25-common-page-base-design.md`, §6.3, §6.4, §9 item 3 and §10. This is the third of its three plans. **It is followed on the second plan's branch, straight after it, and the two are one pull request** (`2026-12-25-common-page-base-2-plan.md`): the owner decided it on 2026-12-25, so that the night page's byte budget never moves (Conflict 3). It edits the stylesheet that slice writes and the four tests that slice amends. **The branch is pushed, and the pull request opened, once Task 3 is committed and not before**: until Task 2 the budget's test is red.

**How this plan was checked:** it was built in a throwaway copy of the repository, cut from the first slice as built (pull request #105, commit `6cf54c15`) with the second slice applied as its plan writes it. The files and the changes below are copied from that copy by a script, not retyped. Its steps were then followed in order in a second copy, with the changes read back out of this document; every count below is that copy's.

- **Every step, in order.** Each « Expected » below is what a copy printed. The second copy had the budget raised to 106,000 by the second slice, as its plan then wrote; once the owner chose to build the two slices together and leave the budget alone, the steps were followed again in a third copy, with the second slice applied as built but for the budget and the changes read out of this document as it now stands. The counts of Tasks 1 and 2 are the third copy's: they are the second's with the budget's test red until Task 2. Its files at the end are the first copy's, line for line.
- **The tests.** The page tests go from 385 to 417: the 31 of `test_panels.py` and one of the look. The whole offline suite: `5750 passed, 29 deselected`. `ruff check .` and `mypy` are clean.
- **The golden pages.** Five are written again. Each is the same outside its `<style>`, its `<script>` and its tooltips, every host says what it said, and the script gained the base's and nothing else.
- **Defects made on purpose.** 31, one at a time, in the templates, the registry and the stylesheet: a host that names no panel, a panel that is not hidden, a page that writes no panel or has no tooltip script, panels written twice or inside the page's content, every host given a panel of its own, the old rule left in the stylesheet, a card hidden before the script runs. With the golden pages' tests left out, the tests noticed thirty. The one they missed, a host with no cursor to say it has a tooltip, got its test, and they notice the 31.
- **On real pages.** Five real pages were given their panels at the foot by a script (Task 4): 140 hosts and 100 panels on a run page, 2,055 and 1,590 on a raid page, 743 and 454 on a night page, the counts the design's §6.4 gives. Every host names a panel that is there. A hover, with the page's style and layout computed and its painting left out, takes 0.5 ms at the median on the night page, of 62,415 elements, and 8.4 ms on the raid page, 15.4 at the most; the design's own measure with the real pointer was 4 and 23 ms (§2).
- **Looked at**, in the app's Chromium: a panel at the pointer on the run page's Deaths tab, in the dark theme and in the light one. Measured there and not looked at: at 375 pixels wide the panel stays inside the window with the pointer in each corner, and sits at the foot of the window on keyboard focus.
- **Not done.** No end-to-end test and no page rendered from a log: nothing was fetched, and the real pages are converted by a script, not written by the templates. One browser. The keyboard was tried by sending the page the events a key sends, not by pressing one. No screen reader was run.

## Conflicts found

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why. The first two are the owner's to confirm; he decided the third on 2026-12-25.

1. **Where a panel's id comes from (§6.4 leaves it to the plan): the adapter numbers what the template names.** `Tooltip` holds no id, and the design asks that the adapter decide nothing. Three ways were weighed. *The builder* could give every tooltip an id: it would change the view model and every test that builds a `Tooltip`, and the builder does not know what a page draws. *The adapter* could walk the view model and collect every tooltip before the page is written, as the lab does: it would write panels no host names, since a trimmed pull of a night page draws no recap, and `ledger_row` draws a tooltip only where the row's title is an ability. *The template* cannot keep a list: `{% set` is banned in the core's templates, by a test. So the adapter hands the template a registry, and a host calls `panels.id_of(tooltip)` where it is written: the registry gives the same id to the same tooltip, numbers ids in the order the page first names them, and decides nothing. The adapter already names ids for a page (`_night_scopes`). Jinja2 writes a template in document order, so the ids are stable; the golden pages hold them.
2. **A screen reader may no longer read a tooltip with its host.** Today a focused host holds its panel, shown by `:focus-within`, so what a screen reader reads of the host can include it. After this slice the panel is elsewhere in the document and nothing ties it to its host: `data-tip` is not an attribute a screen reader follows. The lab's pages are in that state today. `aria-describedby` on the host would tie the two on both stacks, at some thirty bytes a host. This is reasoning, not a test: no screen reader was run. The design does not ask for it and this plan does not add it; it is the owner's to say whether it is its own change.
3. **The night page gets lighter, and its budget never moves.** The six hosts of the pinned night page state the same thing and share one panel: the page goes from 103,523 bytes to 99,253, and read deep from 128,868 to 119,779. The owner chose on 2026-12-25 to build the second and third slices together and leave the budget at 101,000, the figure on `main`: its test is red from the second plan's Task 1 to this plan's Task 2, and green from there. Task 3 writes the page's weight as it now is in the budget's docstring, with the two per cent of room that is left, and touches nothing else of it.
4. **A page with its script blocked has no tooltip.** The owner took this on 2026-12-25 with its cost in front of him (the design's §6.5), so it is not asked again. Today a panel opens on `:hover` and on keyboard focus with no script; after this slice it starts `hidden` and the script shows it. The page still names every ability, a timeline's row still carries its `aria-label`, and nothing but a tooltip's panel starts hidden. CLAUDE.md's two sentences on the page's script are amended, in Task 3, with the words §10 gives.
5. **The panel's box is the base's (§6.3), and differs from today's.** It is at most 300 pixels wide where today's is 320, has no least width where today's has 220, and sits at the pointer, on the side with room, where today's sits above its host. Its border, its shadow, its type and its padding are the same. The pointer passes through it, so its text cannot be selected.
6. **A host says it has a tooltip by its cursor, and by nothing else.** The preview the owner took drew no dotted line under a host. `[data-tip] { cursor: help; }` is the core's, since the base does not give a host a cursor.
7. **All five pages get the foot and the script (§6.4), though two draw no tooltip today.** The progression page draws no ability with a tooltip, and the character page's fixture draws none. Each still includes the partial and the script, so that the day one of them draws a tooltip its panel has a place: a test names a panel before the page is written and finds it at the foot of each of the five. The script is 1,776 bytes; a page that draws no tooltip gains 1,422, the old panel's rules having left the stylesheet.
8. **Tests that would go on passing for the wrong reason.** The tests of a tooltip read a panel by `class="tip"` inside its host, and some assert that it is absent: with the class gone those would pass and hold nothing. Each now follows the host's `data-tip` to its panel, with a helper, `panel_of`. The run page's and the raid page's test of what a page hides read a fixture that draws no tooltip, so each also reads one that does.
9. **Sentences this slice makes false.** `tests/lab/page_rules.py` says the lab's tooltips need the script « unlike the core's »; `report.js.j2` calls itself the page's only script; a comment of the stylesheet says the script only shows and hides. Each is corrected where it stands. CLAUDE.md holds two more, corrected in Task 3: what the page's script may do, and that the core's pages take the base « in the next slices ».
10. **The golden pages (§5.4).** Five change, and each is the same outside its `<style>`, its `<script>` and its tooltips: Task 3 checks it with a script, and that each host says what it said before.

## Global Constraints

- **The domain layer and the view model do not change.** No file under `src/wowperf/domain/` is touched, and no test under `tests/domain/`.
- **The report loads its icons and nothing else**: one inline script, which now holds `report.js.j2`, the night page's `night.js.j2`, and `base/tips.js`. Nothing in it fetches, writes text or reads storage.
- **Nothing starts hidden but a tooltip's panel.** No other element carries `hidden`, and no other bare rule hides anything.
- **`{% set` stays out of the core's templates.**
- **Nothing of the lab changes** but one sentence of `tests/lab/page_rules.py`.
- **Never write under `out/lab/` or `lab-data/`.** Task 4 writes under `out/base-3-preview/`, which is ignored by git. Those pages hold real names and stay on the machine.
- **No real name** in a test, a commit or the pull request. The sanctioned names are in CLAUDE.md.
- English for code, comments, tests, commits and the pull request. Commit messages in plain ASCII, no `feat:` prefix, the body saying why.
- `uv` is the only toolchain. Never `--no-verify`.
- One pull request, shared with the second plan: its two commits, then this plan's three (Tasks 1 to 3). Task 4 commits nothing.

## File structure

| File | Change | Responsibility after |
| --- | --- | --- |
| `src/wowperf/adapters/render/html.py` | `Panels`, and `panels=Panels()` in the five renders | Numbers the tooltips a page's hosts name |
| `src/wowperf/adapters/render/_tips.html.j2` | Create | Writes each named panel once, at the foot of the page |
| `src/wowperf/adapters/render/_macros.html.j2` | `tip`, `ability` | A panel's markup; a spell that names its panel |
| `src/wowperf/adapters/render/_player_timeline.html.j2` | The row's strip | A timeline row that names its panel |
| `report.html.j2`, `raid.html.j2`, `night.html.j2`, `progression.html.j2`, `character.html.j2` | Two includes each | The foot, and the base's script in the page's one script |
| `src/wowperf/adapters/render/report.css.j2` | The tooltip's rules | A host's cursor, and the inside of a panel |
| `report.js.j2`, `night.js.j2` | One comment each | — |
| `tests/adapters/render/test_panels.py` | Create | The registry, and the pairing of hosts and panels on every page |
| `tests/adapters/render/tooltips.py` | Create | `panel_of`: from a host to the panel it names |
| `tests/adapters/render/test_html.py`, `test_html_sections.py`, `test_html_invariants.py`, `test_look.py` | Amended | The tests that read a panel |
| the four `test_*_html_invariants.py` | `test_the_page_hides_nothing_before_the_script_runs` | §10's rule |
| `tests/adapters/render/test_night_html_invariants.py` | The budget's docstring | What the page weighs; the figure stays 101,000 |
| `tests/lab/page_rules.py`, `CLAUDE.md` | Sentences | The rule as it now is |
| `tests/adapters/render/golden/*.html` (4), `tests/golden/analyze/abc123-36.html` | Written again | The pinned pages |

**How the changes are written below.** A new file is given whole. A change to a file is given as `git diff` wrote it: the lines under a `-` are in the file as it stands after the second slice, the lines under a `+` replace them. Make each with the editing tool, or save the block to a file outside the repository and run `git apply` on it. If a block does not fit the file, the file moved since this plan was written: stop and read what moved before going on.

---

### Task 1: The registry

**Files:**
- Create: `tests/adapters/render/test_panels.py`
- Modify: `src/wowperf/adapters/render/html.py`

**Interfaces:**
- Consumes: `wowperf.domain.report.model.Tooltip`, a frozen model, so hashable.
- Produces: `wowperf.adapters.render.html.Panels`, with `id_of(tooltip: Tooltip, heading: str = "", ability_id: int | None = None) -> str` and iteration over `(panel_id, tooltip, heading, ability_id)` in the order the ids were given; and the name `panels` in the context of the five page templates. Task 2's templates call both.

- [ ] **Step 1: The state before**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q`
Expected: `1 failed, 384 passed`. The one is `test_a_trimmed_night_stays_inside_its_byte_budget`, red since the second plan's Task 1 (Conflict 3); it stays red until Step 10 of Task 2.

- [ ] **Step 2: Write the registry's tests**

Create `tests/adapters/render/test_panels.py`:

```python
# ABOUTME: A tooltip on the core's pages: a host names a panel, the foot of the page writes it once.
# ABOUTME: Held on the registry by itself, and on every page of the core that draws a tooltip.

from wowperf.adapters.render.html import Panels
from wowperf.domain.report.model import Tooltip, TooltipLine

PRESSES = Tooltip(lines=(TooltipLine(label="Presses", value="2"),))
COVER = Tooltip(lines=(TooltipLine(label="Cover", value="8.0 s"),), note="clipped to the axis")


def test_two_hosts_that_state_the_same_thing_share_one_panel() -> None:
    panels = Panels()

    first = panels.id_of(PRESSES)
    second = panels.id_of(Tooltip(lines=(TooltipLine(label="Presses", value="2"),)))

    assert first == second == "tip-1"
    assert list(panels) == [("tip-1", PRESSES, "", None)]


def test_panels_are_numbered_in_the_order_the_page_first_names_them() -> None:
    panels = Panels()

    named = [panels.id_of(COVER), panels.id_of(PRESSES), panels.id_of(COVER)]

    assert named == ["tip-1", "tip-2", "tip-1"]
    assert [panel[:2] for panel in panels] == [("tip-1", COVER), ("tip-2", PRESSES)]


def test_the_same_figures_under_another_heading_are_another_panel() -> None:
    """Two rows of a timeline can hold the same counts, and each panel names its own row."""
    panels = Panels()

    named = [
        panels.id_of(PRESSES, "Ice Block", 45438),
        panels.id_of(PRESSES, "Icebound Fortitude", 48792),
        panels.id_of(PRESSES),
        panels.id_of(PRESSES, "Ice Block", 45438),
    ]

    assert named == ["tip-1", "tip-2", "tip-3", "tip-1"]
    assert list(panels) == [
        ("tip-1", PRESSES, "Ice Block", 45438),
        ("tip-2", PRESSES, "Icebound Fortitude", 48792),
        ("tip-3", PRESSES, "", None),
    ]


def test_a_page_that_names_no_panel_holds_none() -> None:
    assert list(Panels()) == []
```

- [ ] **Step 3: See them fail**

Run: `uv run pytest tests/adapters/render/test_panels.py -q`
Expected: an error at collection, `ImportError: cannot import name 'Panels'`.

- [ ] **Step 4: Write the registry and hand it to the templates**

In `src/wowperf/adapters/render/html.py`:

```diff
diff --git a/src/wowperf/adapters/render/html.py b/src/wowperf/adapters/render/html.py
--- a/src/wowperf/adapters/render/html.py
+++ b/src/wowperf/adapters/render/html.py
@@ -2,5 +2,5 @@
 # ABOUTME: The template loops and escapes; every decision was already made in report/build.py.
 
-from collections.abc import Iterable, Sequence
+from collections.abc import Iterable, Iterator, Sequence
 from pathlib import Path
 
@@ -9,5 +9,12 @@ from jinja2 import Environment, FileSystemLoader
 from wowperf.adapters.render.icons import CdnIcons
 from wowperf.domain.report.character_model import CharacterReport, all_character_ledger_rows
-from wowperf.domain.report.model import DeathCard, LedgerRow, PlayerCard, Report, all_ledger_rows
+from wowperf.domain.report.model import (
+    DeathCard,
+    LedgerRow,
+    PlayerCard,
+    Report,
+    Tooltip,
+    all_ledger_rows,
+)
 from wowperf.domain.report.night_model import NightReport, all_night_ledger_rows
 from wowperf.domain.report.progression_model import (
@@ -45,4 +52,26 @@ def _environment() -> Environment:
 
 
+class Panels:
+    """The tooltips a page's hosts named while it was written, each once.
+
+    A host asks for its panel's id as the template writes it, and the foot of
+    the page then writes one panel per id. So a panel is on the page exactly
+    when a host names it, and two hosts that state the same thing share one.
+    It numbers the panels in the order the page first names them, and decides
+    nothing: what a panel says is the `Tooltip` the builder wrote.
+    """
+
+    def __init__(self) -> None:
+        self._ids: dict[tuple[Tooltip, str, int | None], str] = {}
+
+    def id_of(self, tooltip: Tooltip, heading: str = "", ability_id: int | None = None) -> str:
+        """The id of the panel that says `tooltip` under `heading`, made on its first use."""
+        return self._ids.setdefault((tooltip, heading, ability_id), f"tip-{len(self._ids) + 1}")
+
+    def __iter__(self) -> Iterator[tuple[str, Tooltip, str, int | None]]:
+        for (tooltip, heading, ability_id), panel_id in self._ids.items():
+            yield panel_id, tooltip, heading, ability_id
+
+
 def _icon_addresses(
     deaths: Sequence[DeathCard],
@@ -154,5 +183,5 @@ def render(report: Report, icons: CdnIcons | None = None) -> str:
     )
     return _environment().get_template(TEMPLATE_NAME).render(
-        report=report, icons_by_id=addresses
+        report=report, icons_by_id=addresses, panels=Panels()
     )
 
@@ -181,5 +210,5 @@ def render_raid(report: RaidReport, icons: CdnIcons | None = None) -> str:
     )
     return _environment().get_template(RAID_TEMPLATE_NAME).render(
-        report=report, icons_by_id=addresses
+        report=report, icons_by_id=addresses, panels=Panels()
     )
 
@@ -261,4 +290,5 @@ def render_night(report: NightReport, icons: CdnIcons | None = None) -> str:
         scopes=_night_scopes(report),
         boss_scopes=_night_boss_scopes(report),
+        panels=Panels(),
     )
 
@@ -302,5 +332,5 @@ def render_progression(report: ProgressionReport, icons: CdnIcons | None = None)
     addresses = _row_icon_addresses(all_progression_ledger_rows(report), icons)
     return _environment().get_template(PROGRESSION_TEMPLATE_NAME).render(
-        report=report, icons_by_id=addresses
+        report=report, icons_by_id=addresses, panels=Panels()
     )
 
@@ -314,4 +344,4 @@ def render_character(report: CharacterReport, icons: CdnIcons | None = None) ->
     addresses = _row_icon_addresses(all_character_ledger_rows(report), icons)
     return _environment().get_template(CHARACTER_TEMPLATE_NAME).render(
-        report=report, icons_by_id=addresses
+        report=report, icons_by_id=addresses, panels=Panels()
     )
```

- [ ] **Step 5: See them pass, and nothing else move**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q`
Expected: `1 failed, 388 passed`, the one still the budget. No template reads `panels` yet, so no page changes.

Run: `uv run ruff check .` — Expected: `All checks passed!`
Run: `uv run mypy` — Expected: `Success`.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/adapters/render/html.py tests/adapters/render/test_panels.py
git commit -F <scratch>/commit-1.txt
```

with `<scratch>/commit-1.txt`, a file outside the repository:

```text
Number the tooltips a page's hosts name

A tooltip's panel is about to be written once at the foot of the page,
so a host needs an id to name it by. Tooltip holds none, and a template
cannot keep a list: the adapter hands each page a registry that gives
the same tooltip the same id, in the order the page first names it.
```

---

### Task 2: The hosts, the foot and the script

**Files:**
- Create: `tests/adapters/render/tooltips.py`, `src/wowperf/adapters/render/_tips.html.j2`
- Modify: `tests/adapters/render/test_panels.py`, `test_html.py`, `test_html_sections.py`, `test_html_invariants.py`, `test_raid_html_invariants.py`, `test_night_html_invariants.py`, `test_character_html_invariants.py`, `test_look.py`
- Modify: `src/wowperf/adapters/render/_macros.html.j2`, `_player_timeline.html.j2`, `report.html.j2`, `raid.html.j2`, `night.html.j2`, `progression.html.j2`, `character.html.j2`, `report.css.j2`, `report.js.j2`, `night.js.j2`

**Interfaces:**
- Consumes: `Panels` and the context name `panels`, from Task 1; `base/tips.js` and the base's `.tipc` rules, from the first slice.
- Produces: the markup of a tooltip on every page of the core. A host carries `tabindex="0"` and `data-tip="tip-N"`; a panel is `<div class="tipc" id="tip-N" role="tooltip" hidden>`, between `</main>` and `<script>`. The Mythic+ opening's and the death card's templates draw a tooltip by calling `ability(...)` with one, or by writing `data-tip="{{ panels.id_of(tooltip, heading, ability_id) }}"` on a focusable host.

- [ ] **Step 1: The helper that follows a host to its panel**

Create `tests/adapters/render/tooltips.py`:

```python
# ABOUTME: Finds the panel a tooltip's host names, for the tests that read a tooltip's words.
# ABOUTME: A panel sits at the foot of the page, so a test scoped to one row follows the id.

import re


def panel_of(html: str, host: str) -> str:
    """The panel that the one host inside `host` names, as the foot of `html` writes it."""
    names = re.findall(r'data-tip="([^"]+)"', host)
    assert len(names) == 1, names
    opening = f'<div class="tipc" id="{names[0]}" role="tooltip" hidden>'
    assert html.count(opening) == 1, opening
    start = html.index(opening)
    return html[start:html.index("</div>", start)]
```

- [ ] **Step 2: The tests of the pairing**

Replace the whole of `tests/adapters/render/test_panels.py` with the text below. Its first four tests are Task 1's, unchanged.

```python
# ABOUTME: A tooltip on the core's pages: a host names a panel, the foot of the page writes it once.
# ABOUTME: Held on the registry by itself, and on every page of the core that draws a tooltip.

import re
from collections.abc import Callable

import pytest

from tests.adapters.render.test_character_html_invariants import a_page as a_character_page
from tests.adapters.render.test_html_invariants import minimal_html, rich_html
from tests.adapters.render.test_night_html_invariants import golden_night_html
from tests.adapters.render.test_progression_html_invariants import a_progression_page
from tests.adapters.render.test_raid_html_invariants import golden_raid_html
from wowperf.adapters.render import html as renderer
from wowperf.adapters.render.html import Panels, _environment
from wowperf.domain.report.model import Tooltip, TooltipLine

PRESSES = Tooltip(lines=(TooltipLine(label="Presses", value="2"),))
COVER = Tooltip(lines=(TooltipLine(label="Cover", value="8.0 s"),), note="clipped to the axis")


def test_two_hosts_that_state_the_same_thing_share_one_panel() -> None:
    panels = Panels()

    first = panels.id_of(PRESSES)
    second = panels.id_of(Tooltip(lines=(TooltipLine(label="Presses", value="2"),)))

    assert first == second == "tip-1"
    assert list(panels) == [("tip-1", PRESSES, "", None)]


def test_panels_are_numbered_in_the_order_the_page_first_names_them() -> None:
    panels = Panels()

    named = [panels.id_of(COVER), panels.id_of(PRESSES), panels.id_of(COVER)]

    assert named == ["tip-1", "tip-2", "tip-1"]
    assert [panel[:2] for panel in panels] == [("tip-1", COVER), ("tip-2", PRESSES)]


def test_the_same_figures_under_another_heading_are_another_panel() -> None:
    """Two rows of a timeline can hold the same counts, and each panel names its own row."""
    panels = Panels()

    named = [
        panels.id_of(PRESSES, "Ice Block", 45438),
        panels.id_of(PRESSES, "Icebound Fortitude", 48792),
        panels.id_of(PRESSES),
        panels.id_of(PRESSES, "Ice Block", 45438),
    ]

    assert named == ["tip-1", "tip-2", "tip-3", "tip-1"]
    assert list(panels) == [
        ("tip-1", PRESSES, "Ice Block", 45438),
        ("tip-2", PRESSES, "Icebound Fortitude", 48792),
        ("tip-3", PRESSES, "", None),
    ]


def test_a_page_that_names_no_panel_holds_none() -> None:
    assert list(Panels()) == []


def hosts_of(html: str) -> list[str]:
    return re.findall(r'\sdata-tip="([^"]*)"', html.split("</style>")[1])


def panels_of(html: str) -> list[str]:
    return re.findall(r'<div class="tipc" id="([^"]*)" role="tooltip" hidden>', html)


PANELLED: dict[str, Callable[[], str]] = {
    "run": minimal_html,
    "raid": golden_raid_html,
    "night": golden_night_html,
    "night, every pull deep": lambda: golden_night_html(deep_every_pull=True),
}


@pytest.mark.parametrize("page", sorted(PANELLED))
def test_every_host_names_a_panel_and_every_panel_is_named(page: str) -> None:
    html = PANELLED[page]()

    hosts, panels = hosts_of(html), panels_of(html)

    assert hosts, "a page with no tooltip would pass every line below"
    assert len(panels) == len(set(panels))
    assert set(hosts) == set(panels)
    assert html.count('class="tipc"') == len(panels)
    assert panels == [f"tip-{number}" for number in range(1, len(panels) + 1)]


@pytest.mark.parametrize("page", sorted(PANELLED))
def test_the_panels_sit_between_the_page_s_content_and_its_script(page: str) -> None:
    """A panel inside a tab would be hidden with it, and one inside a drawing or a
    table would not be where the base's rule for it expects a block."""
    html = PANELLED[page]()

    foot = html[html.index("</main>"):html.index("<script>")]

    assert foot.count('class="tipc"') == html.count('class="tipc"')
    assert re.sub(r'<div class="tipc" id="tip-\d+" role="tooltip" hidden>.*?</div>\n', "",
                  foot, flags=re.S) == "</main>\n"


def test_a_night_s_pulls_share_the_panel_of_what_they_state_alike() -> None:
    html = golden_night_html()

    hosts = hosts_of(html)

    assert len(hosts) > len(set(hosts))


@pytest.mark.parametrize("page", [rich_html, a_progression_page, a_character_page])
def test_a_page_that_draws_no_tooltip_writes_no_panel(page: Callable[[], str]) -> None:
    html = page()

    assert hosts_of(html) == []
    assert 'class="tipc"' not in html
    assert html.split("</main>")[1].startswith("\n<script>")


ALL_PAGES = [minimal_html, golden_raid_html, golden_night_html, a_progression_page,
             a_character_page]


class NamedBeforeThePage(Panels):
    """A registry in which a host has named one panel before the page writes a line."""

    def __init__(self) -> None:
        super().__init__()
        self.id_of(PRESSES, "Named before the page")


@pytest.mark.parametrize("page", ALL_PAGES)
def test_every_page_of_the_core_writes_at_its_foot_what_was_named(
    page: Callable[[], str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two of the five draw no tooltip today. The day one does, its panel has a place."""
    monkeypatch.setattr(renderer, "Panels", NamedBeforeThePage)

    html = page()

    foot = html[html.index("</main>"):html.index("<script>")]
    assert foot.count('<div class="tipc" id="tip-1" role="tooltip" hidden>') == 1
    assert "Named before the page" in foot


@pytest.mark.parametrize("page", ALL_PAGES)
def test_the_page_s_one_script_holds_the_base_s_tooltip_script(page: Callable[[], str]) -> None:
    html = page()
    engine = _environment().get_template("base/tips.js").render()

    scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", html, flags=re.S)

    assert len(scripts) == 1
    assert scripts[0].count(engine) == 1
    assert 'closest("[data-tip]")' in engine


@pytest.mark.parametrize("page", ALL_PAGES)
def test_no_page_writes_the_panel_inside_its_host_any_more(page: Callable[[], str]) -> None:
    html = page()

    assert 'class="tip"' not in html
    assert 'role="note"' not in html
    assert not re.search(r"\.tip(?![\w-])[^{}]*\{", html[: html.index("</style>")])
```

- [ ] **Step 3: The tests that read a panel**

In `tests/adapters/render/test_html.py`:

```diff
diff --git a/tests/adapters/render/test_html.py b/tests/adapters/render/test_html.py
--- a/tests/adapters/render/test_html.py
+++ b/tests/adapters/render/test_html.py
@@ -307,6 +307,9 @@ def test_a_ledger_cards_heading_reveals_the_panel_its_row_carries() -> None:
     )
     html = render(a_report(ledger_decomposition=(row,)))
-    assert '<span class="ability" tabindex="0">' in html
-    assert '<span class="tip-label">Presses</span><span class="tip-value">2</span>' in html
+    assert '<span class="ability" tabindex="0" data-tip="tip-1">' in html
+    assert (
+        '<div class="tipc" id="tip-1" role="tooltip" hidden><span class="tip-line">'
+        '<span class="tip-label">Presses</span><span class="tip-value">2</span></span></div>'
+    ) in html
 
 
@@ -319,5 +322,6 @@ def test_a_ledger_cards_heading_without_a_panel_is_not_a_tab_stop() -> None:
     html = render(a_report(ledger_decomposition=(row,)))
     assert 'class="ability" tabindex="0"' not in html
-    assert 'class="tip"' not in html
+    assert "data-tip=" not in html
+    assert 'class="tipc"' not in html
 
 
@@ -332,3 +336,3 @@ def test_the_death_card_heading_still_carries_no_panel() -> None:
     head = html[html.index('<h2 id="deaths">'):html.index('<h2 id="interrupts">')]
     assert 'class="row-head"' in head
-    assert 'class="tip"' not in head
+    assert "data-tip=" not in head
```

In `tests/adapters/render/test_html_sections.py`:

```diff
diff --git a/tests/adapters/render/test_html_sections.py b/tests/adapters/render/test_html_sections.py
--- a/tests/adapters/render/test_html_sections.py
+++ b/tests/adapters/render/test_html_sections.py
@@ -9,4 +9,5 @@ from markupsafe import escape
 
 from tests.adapters.render.test_html import a_report, a_row
+from tests.adapters.render.tooltips import panel_of
 from tests.domain.report.test_build_frame import (
     FETCHED,
@@ -985,8 +986,12 @@ def a_drawn_body() -> str:
 def test_a_cooldown_rows_facts_reach_the_page_as_the_pages_own_panel() -> None:
     body = a_drawn_body()
-    assert '<div class="row-hit" tabindex="0" aria-label="Ice Block"' in body
-    assert 'style="top: 68.6%; height: 11.4%"' in body
-    assert '<span class="tip-head">Ice Block</span>' in body
-    assert '<span class="tip-label">Presses</span><span class="tip-value">1</span>' in body
+    strip = (
+        '<div class="row-hit" tabindex="0" aria-label="Ice Block" '
+        'style="top: 68.6%; height: 11.4%" data-tip="tip-1"></div>'
+    )
+    assert strip in body
+    panel = panel_of(body, strip)
+    assert '<span class="tip-head">Ice Block</span>' in panel
+    assert '<span class="tip-label">Presses</span><span class="tip-value">1</span>' in panel
     # The row still draws what the panel describes: the old test held this of
     # the same <g>, and the rects did not move when the title did.
@@ -1618,6 +1623,6 @@ def test_an_unresolved_icon_still_renders_the_ability_as_one_element() -> None:
 def test_an_ability_with_a_tooltip_is_a_focusable_span() -> None:
     # Spec 4.6: the icon and name become "a single hoverable, focusable unit".
-    # A bare <span> takes no keyboard focus at all, so the tooltip's
-    # `:focus-within` half can only ever fire once the span carries a tabindex.
+    # A bare <span> takes no keyboard focus at all, so the script can only
+    # show the panel on focus once the span carries a tabindex.
     tooltip = Tooltip(lines=(TooltipLine(label="Struck for", value="1"),))
     card = DeathCard(
@@ -1628,5 +1633,5 @@ def test_an_ability_with_a_tooltip_is_a_focusable_span() -> None:
     )
     html = render(a_report(deaths=(card,)))
-    assert '<span class="ability" tabindex="0">' in html
+    assert '<span class="ability" tabindex="0" data-tip="tip-1">' in html
 
 
@@ -1640,4 +1645,5 @@ def test_an_ability_with_no_tooltip_is_not_a_tab_stop() -> None:
     assert '<span class="ability">' in html
     assert 'class="ability" tabindex' not in html
+    assert "data-tip=" not in html
 
 
@@ -1645,7 +1651,7 @@ def _li(html: str, state: str) -> str:
     """The one `<li>` of this state, isolated from the rest of the page.
 
-    Task 8 already put `class="tip"` on the page for death-event tooltips, so a
-    bare substring check for it proves nothing about the availability rows this
-    task adds it to -- the check has to be scoped to this one list item.
+    The death's events already put tooltips on the page, so a bare substring
+    check for one proves nothing about the availability rows -- the check has
+    to be scoped to this one list item, and to the panel its host names.
     """
     start = html.index(f'<li class="{state}">')
@@ -1653,5 +1659,5 @@ def _li(html: str, state: str) -> str:
 
 
-def test_an_availability_row_with_a_tooltip_renders_it_inside_the_row() -> None:
+def test_an_availability_row_with_a_tooltip_names_the_panel_that_says_it() -> None:
     tooltip = Tooltip(
         lines=(TooltipLine(label="Base cooldown", value="120 s"),),
@@ -1663,8 +1669,8 @@ def test_an_availability_row_with_a_tooltip_renders_it_inside_the_row() -> None:
         )),
     ))
-    row = _li(render(a_report(deaths=(card,))), "ready")
-    assert 'class="tip"' in row
-    assert "Base cooldown" in row and "120 s" in row
-    assert "suggestive, not attributable" in row
+    html = render(a_report(deaths=(card,)))
+    panel = panel_of(html, _li(html, "ready"))
+    assert "Base cooldown" in panel and "120 s" in panel
+    assert "suggestive, not attributable" in panel
 
 
@@ -1675,6 +1681,7 @@ def test_an_availability_row_with_no_tooltip_renders_no_tooltip_element() -> Non
         )),
     ))
-    row = _li(render(a_report(deaths=(card,))), "ready")
-    assert 'class="tip"' not in row
+    html = render(a_report(deaths=(card,)))
+    assert "data-tip=" not in _li(html, "ready")
+    assert 'class="tipc"' not in html
 
 
@@ -1694,7 +1701,8 @@ def test_a_tooltip_line_with_a_tier_renders_a_badge_beside_its_label() -> None:
         )),
     ))
-    row = _li(render(a_report(deaths=(card,))), "ready")
-    assert '<span class="badge badge-inferred">inferred</span>' in row
-    assert '<a class="badge badge-inferred"' not in row
+    html = render(a_report(deaths=(card,)))
+    panel = panel_of(html, _li(html, "ready"))
+    assert '<span class="badge badge-inferred">inferred</span>' in panel
+    assert '<a class="badge badge-inferred"' not in panel
 
 
@@ -1706,6 +1714,6 @@ def test_a_tooltip_line_with_no_tier_renders_no_badge() -> None:
         )),
     ))
-    row = _li(render(a_report(deaths=(card,))), "ready")
-    assert "badge" not in row
+    html = render(a_report(deaths=(card,)))
+    assert "badge" not in panel_of(html, _li(html, "ready"))
 
 
@@ -1718,6 +1726,7 @@ def test_a_panel_can_carry_a_heading_for_a_surface_that_is_not_its_own_label() -
     macros = _environment().get_template("_macros.html.j2").module
     panel = str(macros.tip(  # type: ignore[attr-defined]
-        Tooltip(lines=(TooltipLine(label="Presses", value="4"),)), "Ice Block"
+        "tip-7", Tooltip(lines=(TooltipLine(label="Presses", value="4"),)), "Ice Block"
     ))
+    assert panel.startswith('<div class="tipc" id="tip-7" role="tooltip" hidden>')
     assert '<span class="tip-head">Ice Block</span>' in panel
     assert '<span class="tip-label">Presses</span><span class="tip-value">4</span>' in panel
@@ -1739,4 +1748,4 @@ def test_a_ledger_cards_panel_still_names_nothing_above_its_figures() -> None:
     )
     body = render(a_report(ledger_decomposition=(row,))).split("</style>")[1]
-    assert '<span class="tip" role="note"><span class="tip-line">' in body
+    assert '<div class="tipc" id="tip-1" role="tooltip" hidden><span class="tip-line">' in body
     assert "tip-head" not in body
```

In `tests/adapters/render/test_look.py`:

```diff
diff --git a/tests/adapters/render/test_look.py b/tests/adapters/render/test_look.py
--- a/tests/adapters/render/test_look.py
+++ b/tests/adapters/render/test_look.py
@@ -69,7 +69,7 @@ def test_a_role_is_a_colour_of_the_palette(role: str) -> None:
 
 
-def test_a_colour_typed_in_is_a_class_s_the_cooldown_s_grey_or_a_shadow() -> None:
+def test_a_colour_typed_in_is_a_class_s_or_the_cooldown_s_grey() -> None:
     """A colour typed into a rule does not follow the theme. The game's class colours do not
-    have to; the cooldown's grey is given for both themes; a shadow is black on either."""
+    have to, and the cooldown's grey is given for both themes."""
     rules = own_rules()
     roles = re.sub(r"--class-[a-z]+:\s*#[0-9a-f]{6};", "", rules.pop(":root"))
@@ -83,5 +83,5 @@ def test_a_colour_typed_in_is_a_class_s_the_cooldown_s_grey_or_a_shadow() -> Non
     }
 
-    assert typed == {".tip": ["rgba(0, 0, 0, 0.45)"]}
+    assert typed == {}
 
 
@@ -136,2 +136,8 @@ def test_a_legend_is_laid_out_as_its_element_is_not_as_the_base_s_row_of_swatche
     assert ".legend{display:flex" in the_base()
     assert own_rules()[".legend"].endswith("display: revert;")
+
+
+def test_a_host_says_it_has_a_tooltip_by_its_cursor() -> None:
+    """The base draws a tooltip's panel and gives its host nothing: without the cursor,
+    nothing on the page says which spell has more to say."""
+    assert own_rules()["[data-tip]"] == "cursor: help;"
```

- [ ] **Step 4: What a page hides before its script runs**

The rule of the design's §10: nothing starts `hidden` but a tooltip's panel, and the bare `.tip` rule leaves the list. In `tests/adapters/render/test_html_invariants.py`, which also holds two lines that read the panel's class:

```diff
diff --git a/tests/adapters/render/test_html_invariants.py b/tests/adapters/render/test_html_invariants.py
--- a/tests/adapters/render/test_html_invariants.py
+++ b/tests/adapters/render/test_html_invariants.py
@@ -728,19 +728,22 @@ PANEL_ORDER = [
 def test_the_page_hides_nothing_before_the_script_runs() -> None:
     # Without the script the root class is absent, so every hiding rule must be
-    # scoped under it. Two bare rules are hidden *without* the script: `.tabs`,
-    # which the script un-hides by adding the root class, and `.tip`, which
-    # needs no script at all -- a hover panel that CSS alone reveals on
-    # `:hover`/`:focus-within` and hides the rest of the time.
-    html = rich_html()
-    assert not re.search(r"<[^>]*\shidden[\s>=]", html)
-    assert not re.search(r'style="[^"]*display', html)
-    style = html[html.index("<style>"):html.index("</style>")]
-    for rule in re.finditer(r"([^{}]+)\{[^{}]*display:\s*none", style):
-        selector = rule.group(1).strip().splitlines()[-1].strip()
-        # The base's rule for a tooltip's panel hides only a panel that carries
-        # `hidden`, and the first assertion above says no element does.
-        assert selector.startswith(".js ") or selector in (
-            ".tabs", ".tip", ".tipc[hidden]"
-        ), selector
+    # scoped under it. One bare rule hides something *without* the script:
+    # `.tabs`, which the script un-hides by adding the root class. A tooltip's
+    # panel is the one element that starts `hidden`: the script shows it under
+    # the pointer or the keyboard's focus, and the base's rule for it hides
+    # nothing that does not carry the attribute. `rich_html()` draws no
+    # tooltip, so the page that draws one is read beside it.
+    panelled = minimal_html()
+    assert 'class="tipc"' in panelled
+    for html in (rich_html(), panelled):
+        for tag in re.findall(r"<[^>]*\shidden(?=[\s>=])", html):
+            assert tag.startswith('<div class="tipc" id="'), tag
+        assert not re.search(r'style="[^"]*display', html)
+        style = html[html.index("<style>"):html.index("</style>")]
+        for rule in re.finditer(r"([^{}]+)\{[^{}]*display:\s*none", style):
+            selector = rule.group(1).strip().splitlines()[-1].strip()
+            assert selector.startswith(".js ") or selector in (
+                ".tabs", ".tipc[hidden]"
+            ), selector
 
 
@@ -1449,7 +1452,8 @@ def test_a_tooltip_is_markup_the_builder_wrote_and_never_names_a_mitigation_sour
     # `minimal_html()` is the fixture whose one death actually has a hit event.
     html = minimal_html()
-    assert 'class="tip"' in html
+    assert 'class="tipc"' in html
     body = re.findall(r"<script\b[^>]*>(.*?)</script>", html, flags=re.S | re.I)[0]
-    assert 'class="tip"' not in body
+    assert 'class="tipc"' not in body
+    assert "tip-line" not in body
     assert "prevented" not in html.lower()
     assert "damage reduction" not in html.lower()
```

In `tests/adapters/render/test_raid_html_invariants.py`:

```diff
diff --git a/tests/adapters/render/test_raid_html_invariants.py b/tests/adapters/render/test_raid_html_invariants.py
--- a/tests/adapters/render/test_raid_html_invariants.py
+++ b/tests/adapters/render/test_raid_html_invariants.py
@@ -930,21 +930,24 @@ def test_a_resolved_icon_reaches_the_page_as_an_address_never_as_embedded_bytes(
 def test_the_page_hides_nothing_before_the_script_runs() -> None:
     # Without the script the root class is absent, so every hiding rule must be
-    # scoped under it. Two bare rules are hidden *without* the script: `.tabs`,
-    # which the script un-hides by adding the root class, and `.tip`, which
-    # needs no script at all -- a hover panel that CSS alone reveals on
-    # `:hover`/`:focus-within` and hides the rest of the time.
-    html = a_raid_page()
-    assert not re.search(r"<[^>]*\shidden[\s>=]", html)
-    assert not re.search(r'style="[^"]*display', html)
-    style = html[html.index("<style>"):html.index("</style>")]
-    hiding = list(re.finditer(r"([^{}]+)\{[^{}]*display:\s*none", style))
-    assert hiding, "the stylesheet hides nothing at all, so this rule went unexercised"
-    for rule in hiding:
-        selector = rule.group(1).strip().splitlines()[-1].strip()
-        # The base's rule for a tooltip's panel hides only a panel that carries
-        # `hidden`, and the first assertion above says no element does.
-        assert selector.startswith(".js ") or selector in (
-            ".tabs", ".tip", ".tipc[hidden]"
-        ), selector
+    # scoped under it. One bare rule hides something *without* the script:
+    # `.tabs`, which the script un-hides by adding the root class. A tooltip's
+    # panel is the one element that starts `hidden`: the script shows it under
+    # the pointer or the keyboard's focus, and the base's rule for it hides
+    # nothing that does not carry the attribute. `a_raid_page()` draws no
+    # tooltip, so the page that draws one is read beside it.
+    panelled = golden_raid_html()
+    assert 'class="tipc"' in panelled
+    for html in (a_raid_page(), panelled):
+        for tag in re.findall(r"<[^>]*\shidden(?=[\s>=])", html):
+            assert tag.startswith('<div class="tipc" id="'), tag
+        assert not re.search(r'style="[^"]*display', html)
+        style = html[html.index("<style>"):html.index("</style>")]
+        hiding = list(re.finditer(r"([^{}]+)\{[^{}]*display:\s*none", style))
+        assert hiding, "the stylesheet hides nothing at all, so this rule went unexercised"
+        for rule in hiding:
+            selector = rule.group(1).strip().splitlines()[-1].strip()
+            assert selector.startswith(".js ") or selector in (
+                ".tabs", ".tipc[hidden]"
+            ), selector
 
 
```

In `tests/adapters/render/test_night_html_invariants.py`:

```diff
diff --git a/tests/adapters/render/test_night_html_invariants.py b/tests/adapters/render/test_night_html_invariants.py
--- a/tests/adapters/render/test_night_html_invariants.py
+++ b/tests/adapters/render/test_night_html_invariants.py
@@ -791,8 +791,12 @@ def test_the_page_hides_nothing_before_the_script_runs() -> None:
     # page, and a reader whose browser runs no script must still see all five.
     # Every hiding rule is therefore scoped under the root class the script
-    # adds, with the same two exceptions the other pages carry: `.tabs`, which
-    # the script un-hides, and `.tip`, which CSS alone reveals on hover.
+    # adds, with the same exception the other pages carry: `.tabs`, which
+    # the script un-hides. A tooltip's panel is the one element that starts
+    # `hidden`, as on the other pages: the script shows it, and the base's rule
+    # for it hides nothing that does not carry the attribute.
     html = a_night_page()
-    assert not re.search(r"<[^>]*\shidden[\s>=]", html)
+    assert 'class="tipc"' in html
+    for tag in re.findall(r"<[^>]*\shidden(?=[\s>=])", html):
+        assert tag.startswith('<div class="tipc" id="'), tag
     assert not re.search(r'style="[^"]*display', html)
 
@@ -802,8 +806,6 @@ def test_the_page_hides_nothing_before_the_script_runs() -> None:
     for rule in hiding:
         selector = rule.group(1).strip().splitlines()[-1].strip()
-        # The base's rule for a tooltip's panel hides only a panel that carries
-        # `hidden`, and the first assertion above says no element does.
         assert selector.startswith(".js ") or selector in (
-            ".tabs", ".tip", ".tipc[hidden]"
+            ".tabs", ".tipc[hidden]"
         ), selector
 
```

In `tests/adapters/render/test_character_html_invariants.py`:

```diff
diff --git a/tests/adapters/render/test_character_html_invariants.py b/tests/adapters/render/test_character_html_invariants.py
--- a/tests/adapters/render/test_character_html_invariants.py
+++ b/tests/adapters/render/test_character_html_invariants.py
@@ -81,5 +81,7 @@ def test_the_root_class_the_script_adds_is_not_in_the_markup() -> None:
 def test_the_page_hides_nothing_before_the_script_runs() -> None:
     # Every hiding rule is scoped under the root class the script adds, except
-    # `.tabs`, which the script un-hides, and `.tip`, which CSS alone reveals.
+    # `.tabs`, which the script un-hides, and the base's rule for a tooltip's
+    # panel, which hides only a panel that carries `hidden`. This page draws no
+    # tooltip, so nothing on it carries the attribute.
     html = a_page(CdnIcons({ICON_ABILITY_ID: ICON_FILENAME}))
     assert not re.search(r"<[^>]*\shidden[\s>=]", html)
@@ -88,8 +90,6 @@ def test_the_page_hides_nothing_before_the_script_runs() -> None:
     for rule in re.finditer(r"([^{}]+)\{[^{}]*display:\s*none", style):
         selector = rule.group(1).strip().splitlines()[-1].strip()
-        # The base's rule for a tooltip's panel hides only a panel that carries
-        # `hidden`, and the first assertion above says no element does.
         assert selector.startswith(".js ") or selector in (
-            ".tabs", ".tip", ".tipc[hidden]"
+            ".tabs", ".tipc[hidden]"
         ), selector
 
```

- [ ] **Step 5: See them fail**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q`
Expected: `36 failed, 381 passed`: the budget, and 35 that fail because the pages still write a panel inside its host.

- [ ] **Step 6: The foot of the page**

Create `src/wowperf/adapters/render/_tips.html.j2`:

```jinja
{# ABOUTME: Every tooltip's panel, once, at the foot of the page: the ones its hosts named above. #}
{# ABOUTME: It starts hidden and the page's script shows it; a page that named none writes none. #}
{% from "_macros.html.j2" import tip with context %}
{% for panel_id, tooltip, heading, ability_id in panels %}
{{ tip(panel_id, tooltip, heading, ability_id) }}
{% endfor %}
```

- [ ] **Step 7: A panel's markup, and the two hosts**

In `src/wowperf/adapters/render/_macros.html.j2`:

```diff
diff --git a/src/wowperf/adapters/render/_macros.html.j2 b/src/wowperf/adapters/render/_macros.html.j2
--- a/src/wowperf/adapters/render/_macros.html.j2
+++ b/src/wowperf/adapters/render/_macros.html.j2
@@ -38,5 +38,7 @@
 {% endmacro %}
 
-{# A panel of figures, revealed by CSS alone. `heading` names the panel's
+{# A panel of figures, written once at the foot of the page and shown by the
+   script under the pointer or the keyboard's focus; a host names it by
+   `data-tip`. `heading` names the panel's
    subject for a surface that does not already show it beside the panel: a
    ledger card's panel hangs off the ability's own name and passes none, a
@@ -45,9 +47,9 @@
    reason -- the art and the word are one object to a reader -- and it is what
    finds the row again among near-identical grey bars. #}
-{%- macro tip(tooltip, heading="", ability_id=None) -%}
-<span class="tip" role="note">
+{%- macro tip(panel_id, tooltip, heading="", ability_id=None) -%}
+<div class="tipc" id="{{ panel_id }}" role="tooltip" hidden>
 {%- if heading %}<span class="tip-head">{% if ability_id in icons_by_id %}<span class="icon i-{{ ability_id }}" aria-hidden="true"></span>{% endif %}{{ heading }}</span>{% endif %}
 {%- for line in tooltip.lines %}<span class="tip-line"><span class="tip-label">{{ line.label }}{% if line.tier %} <span class="badge {{ line.tier.tint }}">{{ line.tier.label }}</span>{% endif %}</span><span class="tip-value">{{ line.value }}</span></span>{% endfor %}
-{%- if tooltip.note %}<span class="tip-note">{{ tooltip.note }}</span>{% endif %}</span>
+{%- if tooltip.note %}<span class="tip-note">{{ tooltip.note }}</span>{% endif %}</div>
 {%- endmacro %}
 
@@ -61,5 +63,4 @@
    navigation to buy nothing. #}
 {% macro ability(ability_id, name, tooltip=None) %}
-<span class="ability"{% if tooltip %} tabindex="0"{% endif %}>{% if ability_id in icons_by_id %}<span class="icon i-{{ ability_id }}" aria-hidden="true"></span>{% endif %}<span class="ability-name">{{ name }}</span>
-{%- if tooltip %}{{ tip(tooltip) }}{% endif %}</span>
+<span class="ability"{% if tooltip %} tabindex="0" data-tip="{{ panels.id_of(tooltip) }}"{% endif %}>{% if ability_id in icons_by_id %}<span class="icon i-{{ ability_id }}" aria-hidden="true"></span>{% endif %}<span class="ability-name">{{ name }}</span></span>
 {%- endmacro %}
```

In `src/wowperf/adapters/render/_player_timeline.html.j2`:

```diff
diff --git a/src/wowperf/adapters/render/_player_timeline.html.j2 b/src/wowperf/adapters/render/_player_timeline.html.j2
--- a/src/wowperf/adapters/render/_player_timeline.html.j2
+++ b/src/wowperf/adapters/render/_player_timeline.html.j2
@@ -1,5 +1,4 @@
 {# ABOUTME: One player's run as an SVG: pull bands, damage bars, and a row per cooldown. #}
 {# ABOUTME: Prints coordinates computed in the domain; no arithmetic happens here. #}
-{% from "_macros.html.j2" import tip with context %}
 {% macro player_timeline(timeline) %}
 {% if timeline and timeline.section.state.value == "withheld" %}
@@ -67,5 +66,5 @@
 </svg>
 {% for row in timeline.cooldowns %}{% if row.tooltip %}
-<div class="row-hit" tabindex="0" aria-label="{{ row.label }}" style="top: {{ row.hit_top }}%; height: {{ timeline.row_hit_height }}%">{{ tip(row.tooltip, row.label, row.ability_id) }}</div>
+<div class="row-hit" tabindex="0" aria-label="{{ row.label }}" style="top: {{ row.hit_top }}%; height: {{ timeline.row_hit_height }}%" data-tip="{{ panels.id_of(row.tooltip, row.label, row.ability_id) }}"></div>
 {% endif %}{% endfor %}
 </div>
```

- [ ] **Step 8: The five pages**

Each page includes the foot after `</main>` and the base's script at the end of its one script:

```diff
diff --git a/src/wowperf/adapters/render/character.html.j2 b/src/wowperf/adapters/render/character.html.j2
--- a/src/wowperf/adapters/render/character.html.j2
+++ b/src/wowperf/adapters/render/character.html.j2
@@ -130,6 +130,8 @@
 
 </main>
+{% include "_tips.html.j2" %}
 <script>
 {% include "report.js.j2" %}
+{% include "base/tips.js" %}
 </script>
 </body>
diff --git a/src/wowperf/adapters/render/night.html.j2 b/src/wowperf/adapters/render/night.html.j2
--- a/src/wowperf/adapters/render/night.html.j2
+++ b/src/wowperf/adapters/render/night.html.j2
@@ -76,7 +76,9 @@
 
 </main>
+{% include "_tips.html.j2" %}
 <script>
 {% include "report.js.j2" %}
 {% include "night.js.j2" %}
+{% include "base/tips.js" %}
 </script>
 </body>
diff --git a/src/wowperf/adapters/render/progression.html.j2 b/src/wowperf/adapters/render/progression.html.j2
--- a/src/wowperf/adapters/render/progression.html.j2
+++ b/src/wowperf/adapters/render/progression.html.j2
@@ -50,6 +50,8 @@
 
 </main>
+{% include "_tips.html.j2" %}
 <script>
 {% include "report.js.j2" %}
+{% include "base/tips.js" %}
 </script>
 </body>
diff --git a/src/wowperf/adapters/render/raid.html.j2 b/src/wowperf/adapters/render/raid.html.j2
--- a/src/wowperf/adapters/render/raid.html.j2
+++ b/src/wowperf/adapters/render/raid.html.j2
@@ -56,6 +56,8 @@
 
 </main>
+{% include "_tips.html.j2" %}
 <script>
 {% include "report.js.j2" %}
+{% include "base/tips.js" %}
 </script>
 </body>
diff --git a/src/wowperf/adapters/render/report.html.j2 b/src/wowperf/adapters/render/report.html.j2
--- a/src/wowperf/adapters/render/report.html.j2
+++ b/src/wowperf/adapters/render/report.html.j2
@@ -53,6 +53,8 @@
 
 </main>
+{% include "_tips.html.j2" %}
 <script>
 {% include "report.js.j2" %}
+{% include "base/tips.js" %}
 </script>
 </body>
```

- [ ] **Step 9: The stylesheet, and two comments**

In `src/wowperf/adapters/render/report.css.j2`, the panel's box and the two `:hover` rules go, since the base draws the box and the script shows it; a host gets its cursor; the rules of a panel's inside stay:

```diff
diff --git a/src/wowperf/adapters/render/report.css.j2 b/src/wowperf/adapters/render/report.css.j2
--- a/src/wowperf/adapters/render/report.css.j2
+++ b/src/wowperf/adapters/render/report.css.j2
@@ -170,6 +170,5 @@ details.events > summary { cursor: pointer; color: var(--ink-faint); font-size:
 /* The pair is one object: it wraps as one, and the name carries the page's
    full ink weight so the eye lands on the word rather than only on the art. */
-.ability { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap;
-  position: relative; }
+.ability { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
 .ability .icon { margin-right: 0; vertical-align: baseline; }
 .ability-name { color: var(--ink); font-weight: 600; }
@@ -232,11 +231,7 @@ details.events > summary { cursor: pointer; color: var(--ink-faint); font-size:
 /* Revealed by hover and by keyboard focus, and rendered into the page whether
    or not it is shown: the panel is markup the builder wrote, never text the
-   script fetches or writes. */
-.tip { position: absolute; left: 0; bottom: calc(100% + 6px); z-index: 5; display: none;
-  min-width: 220px; max-width: 320px; white-space: normal; padding: 8px 10px;
-  background: var(--panel); border: 1px solid var(--rule); border-radius: 8px;
-  font-size: 13px; line-height: 1.4; box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45); }
-.ability:hover .tip, .ability:focus-within .tip { display: block; }
-.row-hit:hover .tip, .row-hit:focus-within .tip { display: block; }
+   script fetches or writes. The panel's box is the base's, and the script
+   shows the one its host names; a host says so by its cursor. */
+[data-tip] { cursor: help; }
 .tip-line { display: flex; justify-content: space-between; gap: 12px; }
 /* Only a panel that opens away from the thing it describes names it: a row's
@@ -247,5 +242,5 @@ details.events > summary { cursor: pointer; color: var(--ink-faint); font-size:
 .tip-note { display: block; margin-top: 6px; color: var(--ink-faint); }
 /* Collapsed by default and opened by the reader: `<details>` is native, so the
-   page's one script stays the only script and still only shows and hides. */
+   page's one script stays the only script and learns nothing for it. */
 .compared { margin-top: 12px; border-top: 1px solid var(--line); padding-top: 8px; }
 .compared > summary { cursor: pointer; color: var(--ink-dim); font-size: 13px; font-weight: 600; }
```

In `src/wowperf/adapters/render/report.js.j2` and `night.js.j2`, the first line says what the file is in the page's script:

```diff
diff --git a/src/wowperf/adapters/render/night.js.j2 b/src/wowperf/adapters/render/night.js.j2
--- a/src/wowperf/adapters/render/night.js.j2
+++ b/src/wowperf/adapters/render/night.js.j2
@@ -1,3 +1,3 @@
-{# ABOUTME: The night page's half of the one script: which boss control, and which pull, is shown. #}
+{# ABOUTME: The night page's part of the one script: which boss control, and which pull, is shown. #}
 {# ABOUTME: It toggles one class on elements already in the document -- it builds nothing. #}
 (function () {
diff --git a/src/wowperf/adapters/render/report.js.j2 b/src/wowperf/adapters/render/report.js.j2
--- a/src/wowperf/adapters/render/report.js.j2
+++ b/src/wowperf/adapters/render/report.js.j2
@@ -1,3 +1,3 @@
-{# ABOUTME: The page's only script: it shows and hides panels and follows a fragment link. #}
+{# ABOUTME: The page's own part of its one script: it shows and hides panels and follows a fragment link. #}
 {# ABOUTME: No network, no library, no state beyond which panel is visible. #}
 (function () {
```

- [ ] **Step 10: See them pass**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q`
Expected: `5 failed, 412 passed`: the four golden pages and the pinned run page. They are Task 3's. The budget's test passes from here: the night page weighs less than 101,000 bytes again.

Run: `uv run ruff check .` — Expected: `All checks passed!`
Run: `uv run mypy` — Expected: `Success`.

- [ ] **Step 11: Commit**

```bash
git add src/wowperf/adapters/render/_tips.html.j2 src/wowperf/adapters/render/_macros.html.j2 src/wowperf/adapters/render/_player_timeline.html.j2 src/wowperf/adapters/render/report.html.j2 src/wowperf/adapters/render/raid.html.j2 src/wowperf/adapters/render/night.html.j2 src/wowperf/adapters/render/progression.html.j2 src/wowperf/adapters/render/character.html.j2 src/wowperf/adapters/render/report.css.j2 src/wowperf/adapters/render/report.js.j2 src/wowperf/adapters/render/night.js.j2 tests/adapters/render/tooltips.py tests/adapters/render/test_panels.py tests/adapters/render/test_html.py tests/adapters/render/test_html_sections.py tests/adapters/render/test_html_invariants.py tests/adapters/render/test_raid_html_invariants.py tests/adapters/render/test_night_html_invariants.py tests/adapters/render/test_character_html_invariants.py tests/adapters/render/test_look.py
git commit -F <scratch>/commit-2.txt
```

with `<scratch>/commit-2.txt`:

```text
Write a tooltip's panel once and show it at the pointer

The core wrote a panel inside every host and showed it by CSS alone,
above the host: what six hosts of a night page state alike was written
six times. The lab's pages write a panel once at the foot of the page
and show it at the pointer, on the side with room, with a script the
base now holds. The core's pages do the same, so that both stacks have
one tooltip.

The golden pages follow in the next commit.
```

---

### Task 3: The golden pages, the budget's words and the rule's

**Files:**
- Written again: `tests/adapters/render/golden/minimal.html`, `night.html`, `progression.html`, `raid.html`; `tests/golden/analyze/abc123-36.html`
- Modify: `tests/adapters/render/test_night_html_invariants.py` (the docstring of `TRIMMED_NIGHT_BUDGET_BYTES`), `tests/lab/page_rules.py`, `CLAUDE.md`

**Interfaces:**
- Consumes: the pages of Task 2.
- Produces: nothing a later task calls.

- [ ] **Step 1: Write the golden pages again**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q --golden-update`
Expected: `411 passed, 6 skipped`.

- [ ] **Step 2: Read what changed**

A golden page must differ in its `<style>`, in its `<script>` and in its tooltips, and nowhere else; each host must say what it said. Write this script to `<scratch>/tips_only.py`, outside the repository:

```python
# Throwaway: says whether a golden page changed anywhere but its style, its script and its tooltips.
# Usage: python tips_only.py <repository> <revision> <golden file>...
# <revision> is what the page is compared with: HEAD once the second slice is committed.
import re
import subprocess
import sys

GIT = "C:/Program Files/Git/mingw64/bin/git.exe"
OPEN = '<span class="tip" role="note">'


def end_of_span(page: str, start: int) -> int:
    """The index just past the `</span>` that closes the span opening at `start`."""
    depth = 0
    for tag in re.finditer(r"<span\b|</span>", page[start:]):
        depth += 1 if tag.group(0) != "</span>" else -1
        if depth == 0:
            return start + tag.end()
    raise AssertionError("a span that never closes")


def without(page: str, element: str) -> tuple[str, str]:
    """The page with its one `element` emptied, and what the element held."""
    start = page.index(f"<{element}>") + len(element) + 2
    end = page.index(f"</{element}>")
    return page[:start] + page[end:], page[start:end]


repository, revision, *files = sys.argv[1:]
for name in files:
    shown = subprocess.run([GIT, "-C", repository, "show", f"{revision}:{name}"],
                           capture_output=True, check=True)
    old = shown.stdout.decode("utf-8").replace("\r\n", "\n")
    with open(f"{repository}/{name}", encoding="utf-8", newline="") as handle:
        new = handle.read().replace("\r\n", "\n")
    sizes = f"{len(old.encode())} -> {len(new.encode())} bytes"

    old, _ = without(old, "style")
    new, _ = without(new, "style")
    old, old_script = without(old, "script")
    new, new_script = without(new, "script")

    # Before: a panel inside its host. Take each out, and keep what it said.
    said_before: list[str] = []
    kept: list[str] = []
    at = 0
    while (start := old.find(OPEN, at)) != -1:
        end = end_of_span(old, start)
        said_before.append(old[start + len(OPEN):end - len("</span>")])
        kept.append(old[at:start])
        at = end
    kept.append(old[at:])
    old = "".join(kept)

    # After: a host names its panel, and the panels are at the foot of the page.
    named = re.findall(r' data-tip="(tip-\d+)"', new)
    new = re.sub(r' data-tip="tip-\d+"', "", new)
    panels = dict(re.findall(
        r'<div class="tipc" id="(tip-\d+)" role="tooltip" hidden>(.*?)</div>\n', new, flags=re.S))
    new = re.sub(r'<div class="tipc" id="tip-\d+" role="tooltip" hidden>.*?</div>\n', "", new,
                 flags=re.S)

    squeeze = lambda text: re.sub(r"\s+", " ", text).strip()  # noqa: E731
    verdicts = [
        "same outside style, script and tooltips" if squeeze(old) == squeeze(new)
        else "DIFFERENT outside style, script and tooltips",
        "every host says what it said" if [squeeze(panels[i]) for i in named]
        == [squeeze(text) for text in said_before] else "A HOST SAYS SOMETHING ELSE",
        "the script only gained the base's" if new_script.startswith(old_script.rstrip("\n"))
        else "THE SCRIPT CHANGED",
    ]
    print(f"{name}: {sizes}; {len(named)} hosts, {len(panels)} panels; " + "; ".join(verdicts))
```

Run: `uv run python <scratch>/tips_only.py . HEAD tests/adapters/render/golden/minimal.html tests/adapters/render/golden/night.html tests/adapters/render/golden/progression.html tests/adapters/render/golden/raid.html tests/golden/analyze/abc123-36.html`

Expected:

```text
tests/adapters/render/golden/minimal.html: 39022 -> 40482 bytes; 1 hosts, 1 panels; same outside style, script and tooltips; every host says what it said; the script only gained the base's
tests/adapters/render/golden/night.html: 103523 -> 99253 bytes; 6 hosts, 1 panels; same outside style, script and tooltips; every host says what it said; the script only gained the base's
tests/adapters/render/golden/progression.html: 33881 -> 35303 bytes; 0 hosts, 0 panels; same outside style, script and tooltips; every host says what it said; the script only gained the base's
tests/adapters/render/golden/raid.html: 85910 -> 87522 bytes; 5 hosts, 5 panels; same outside style, script and tooltips; every host says what it said; the script only gained the base's
tests/golden/analyze/abc123-36.html: 38341 -> 39763 bytes; 0 hosts, 0 panels; same outside style, script and tooltips; every host says what it said; the script only gained the base's
```

Any other verdict is a change this slice did not mean: read the diff before going on.

- [ ] **Step 3: The budget says what the page weighs**

The figure stays `101_000` (Conflict 3); its docstring still gives the weights of 2026-10-01. In `tests/adapters/render/test_night_html_invariants.py`:

```diff
diff --git a/tests/adapters/render/test_night_html_invariants.py b/tests/adapters/render/test_night_html_invariants.py
--- a/tests/adapters/render/test_night_html_invariants.py
+++ b/tests/adapters/render/test_night_html_invariants.py
@@ -1230,8 +1232,8 @@ def test_the_rendered_night_page_matches_the_golden_file(pytestconfig: pytest.Co
 
 
 TRIMMED_NIGHT_BUDGET_BYTES = 101_000
-"""Measured 97,317 bytes from `golden_night_html()` on 2026-10-01 -- three bosses,
+"""Measured 99,253 bytes from `golden_night_html()` on 2026-12-25 -- three bosses,
 six pulls, one death apiece, all trimmed, and three boss summaries -- rounded up by
-roughly 4%. The same fixture read deep is 122,662 bytes, well past this budget: a
+roughly 2%. The same fixture read deep is 119,779 bytes, well past this budget: a
 budget with room to spare is a test that cannot fail until the damage is done, so
 this one sits close enough to the real figure that a card regaining a field it
```

To measure the two weights:

```bash
uv run python -c "from tests.adapters.render.test_night_html_invariants import golden_night_html as page; print(len(page().encode()), len(page(deep_every_pull=True).encode()))"
```

Expected: `99253 119779`.

- [ ] **Step 4: The rule's words**

In `tests/lab/page_rules.py`:

```diff
diff --git a/tests/lab/page_rules.py b/tests/lab/page_rules.py
--- a/tests/lab/page_rules.py
+++ b/tests/lab/page_rules.py
@@ -26,6 +26,6 @@ def assert_self_contained(html: str) -> None:
 
     The core's `test_the_page_hides_nothing_before_the_script_runs` is not held
-    here: the lab's tooltips start `hidden` and need the script, unlike the
-    core's.
+    here: it reads the core's own pages. A tooltip's panel starts `hidden` on a
+    lab page as on the core's.
     """
     scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", html, flags=re.S | re.I)
```

In `CLAUDE.md`, the invariant « The report loads its icons and nothing else », the lab's table, and the paragraph on the common base:

```diff
diff --git a/CLAUDE.md b/CLAUDE.md
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -318,7 +318,7 @@ lines are unreliable, so the code is the record.
 - **The report loads its icons and nothing else.** One HTML file with no stylesheet link, no
   `@import`, no remote `src`, and exactly one inline script. That script may show, hide and
-  highlight what is already on the page; it may not fetch, write text, or read storage. The
-  single exception is the icon art, addressed at `wow.zamimg.com` and fetched by the reader's
-  browser — one host, and no other.
+  highlight what is already on the page, and set a tooltip's panel at the pointer; it may not
+  fetch, write text, or read storage. The single exception is the icon art, addressed at
+  `wow.zamimg.com` and fetched by the reader's browser — one host, and no other.
   `tests/adapters/render/test_html_invariants.py` enforces both halves: the script's limits,
   and that every address the page draws points at that host. The report is therefore online:
@@ -338,5 +338,5 @@ table says otherwise:
 | Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
 | A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
-| The page's script | shows, hides and highlights; the page hides nothing before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of two views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`); `tests/lab/page_rules.py` holds the lab's pages to the rest |
+| The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of two views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`); `tests/lab/page_rules.py` holds the lab's pages to the rest |
 
 The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
@@ -344,10 +344,10 @@ outside `src/wowperf/lab/` that may, to register its commands. DuckDB is importe
 `src/wowperf/lab/` alone. `tests/test_boundaries.py` enforces both.
 
-The lab's pages start from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
+Every page starts from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
 the palette and the parts any page draws, and `tips.js`, the tooltip engine. It is the one folder
 of the core a template of the lab can name, as `base/…`, and it holds those two files only;
 `tests/lab/test_kit.py` and `tests/adapters/render/test_base.py` hold both. What only the lab draws
-stays in its own `theme.css`. The core's pages take the base in the next slices of
-`docs/plans/2026-12-25-common-page-base-design.md`.
+stays in its own `theme.css`, and what only the core draws in `report.css.j2`
+(`docs/plans/2026-12-25-common-page-base-design.md`).
 
 The lab reads any boss with no file and no code of its own. What only one boss has is a mechanic: a
```

- [ ] **Step 5: The whole suite**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q`
Expected: `417 passed`.

Run: `uv run pytest -q`
Expected: `5750 passed, 29 deselected`: the 5,718 tests of the second slice, the budget's among them and green again, and the 32 of this one. Any failure is this slice's to fix or to raise.

Run: `uv run ruff check .` — Expected: `All checks passed!`
Run: `uv run mypy` — Expected: `Success`.

- [ ] **Step 6: Commit**

```bash
git add tests/adapters/render/golden/minimal.html tests/adapters/render/golden/night.html tests/adapters/render/golden/progression.html tests/adapters/render/golden/raid.html tests/golden/analyze/abc123-36.html tests/adapters/render/test_night_html_invariants.py tests/lab/page_rules.py CLAUDE.md
git commit -F <scratch>/commit-3.txt
```

with `<scratch>/commit-3.txt`:

```text
Pin the pages with their tooltips at the foot

Each golden page differs in its style, its script and its tooltips and
nowhere else, and every host says what it said. The night page's six
hosts share one panel, so the page is back under its byte budget,
which did not move; its docstring gives the weights of today.
CLAUDE.md and the lab's page rules said the core's tooltips need no
script: they now start hidden, as the lab's do, and nothing else
does.
```

---

### Task 4: Real pages, a hover timed, the keyboard

Nothing is committed here. The design asks for both themes, a narrow screen, a hover timed on the largest real page, and more than one browser (§12).

**Files:**
- Written, outside git: `out/base-3-preview/{run,raid,night,progression,character}.html`

- [ ] **Step 1: Five real pages with their tooltips at the foot**

The second slice's Task 3 left five real pages under `out/base-2-preview/`. No log is fetched here, so the templates cannot write those pages again: this script moves each page's panels to its foot and gives it the stylesheet's change and the script, as the templates now would. It stands in for them; the golden pages are the templates' own. Write it to `<scratch>/retip.py`, outside the repository:

```python
# Throwaway: takes the five real pages of base-2-preview and writes each as the third slice would:
# every tooltip's panel once at the foot of the page, its hosts naming it, and the base's script.
# The pages hold real names: they stay on this machine. It stands in for the templates, which
# cannot be run on a real log without the network; the fixtures' pages are the templates' own.
import re
import sys
from pathlib import Path

from tests.adapters.render.test_html_invariants import minimal_html
from tests.adapters.render.test_night_html_invariants import golden_night_html

source, target = Path(sys.argv[1]), Path(sys.argv[2])
target.mkdir(parents=True, exist_ok=True)

OPEN = '<span class="tip" role="note">'
STYLE = [
    (""".ability { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap;
  position: relative; }
""", """.ability { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
"""),
    (""".tip { position: absolute; left: 0; bottom: calc(100% + 6px); z-index: 5; display: none;
  min-width: 220px; max-width: 320px; white-space: normal; padding: 8px 10px;
  background: var(--panel); border: 1px solid var(--rule); border-radius: 8px;
  font-size: 13px; line-height: 1.4; box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45); }
.ability:hover .tip, .ability:focus-within .tip { display: block; }
.row-hit:hover .tip, .row-hit:focus-within .tip { display: block; }
""", """[data-tip] { cursor: help; }
"""),
]


def script_of(page: str) -> str:
    return page[page.index("<script>"):page.index("</script>") + len("</script>")]


def end_of_span(page: str, start: int) -> int:
    """The index just past the `</span>` that closes the span opening at `start`."""
    depth = 0
    for tag in re.finditer(r"<span\b|</span>", page[start:]):
        depth += 1 if tag.group(0) != "</span>" else -1
        if depth == 0:
            return start + tag.end()
    raise AssertionError("a span that never closes")


for kind in ("run", "raid", "night", "progression", "character"):
    page = (source / f"{kind}.html").read_text(encoding="utf-8")
    before = len(page.encode("utf-8"))
    for old, new in STYLE:
        assert page.count(old) == 1, (kind, old[:40], page.count(old))
        page = page.replace(old, new)
    ids: dict[str, str] = {}
    hosts = 0
    out: list[str] = []
    at = 0
    while (start := page.find(OPEN, at)) != -1:
        end = end_of_span(page, start)
        inner = page[start + len(OPEN):end - len("</span>")]
        panel_id = ids.setdefault(inner, f"tip-{len(ids) + 1}")
        head = page[at:start]
        host = max(head.rfind('<span class="ability" tabindex="0">'), head.rfind('<div class="row-hit" '))
        assert host != -1, kind
        close = head.index(">", host)
        out.append(head[:close].rstrip("\n") + f' data-tip="{panel_id}"' + head[close:].rstrip("\n"))
        hosts += 1
        at = end
    out.append(page[at:])
    page = "".join(out)
    panels = "".join(
        f'<div class="tipc" id="{panel_id}" role="tooltip" hidden>{inner}</div>\n'
        for inner, panel_id in ids.items()
    )
    fixture = golden_night_html() if kind == "night" else minimal_html()
    old_script = script_of(page)
    assert page.count(old_script) == 1
    page = page.replace("</main>\n" + old_script, "</main>\n" + panels + script_of(fixture))
    assert page.count('class="tip"') == 0 and page.count("<script>") == 1, kind
    (target / f"{kind}.html").write_text(page, encoding="utf-8", newline="\n")
    print(f"{kind}: {before} -> {len(page.encode('utf-8'))} bytes; {hosts} hosts, {len(ids)} panels")
```

Run, from the repository's root: `PYTHONPATH=. uv run python <scratch>/retip.py out/base-2-preview out/base-3-preview`

In the copy, on 2026-12-25:

```text
run: 764145 -> 754193 bytes; 140 hosts, 100 panels
raid: 2353046 -> 2198642 bytes; 2055 hosts, 1590 panels
night: 4263836 -> 4182624 bytes; 743 hosts, 454 panels
progression: 34890 -> 36208 bytes; 0 hosts, 0 panels
character: 60803 -> 62121 bytes; 0 hosts, 0 panels
```

- [ ] **Step 2: Serve them and time a hover**

The browser pane serves a local file as a snapshot whose script is inert: serve `out/` over HTTP (the `report` entry of `.claude/launch.json`) and open `http://localhost:8766/base-3-preview/night.html`, with a query string never used before.

On the night page, choose a pull that was read deep and open its Mechanics tab, then run this in the page. It moves the pointer over every host on screen ten times, and after each move asks the browser for the panel's width, which makes it compute the page's style and layout:

```javascript
const hosts = [...document.querySelectorAll("[data-tip]")].filter((host) => host.checkVisibility());
const times = [];
let each = true;
document.body.offsetHeight;
for (let round = 0; round < 10; round++) {
  for (const host of hosts) {
    const box = host.getBoundingClientRect();
    const start = performance.now();
    host.dispatchEvent(new PointerEvent("pointermove",
      { bubbles: true, clientX: box.left + 2, clientY: box.top + 2 }));
    const shown = document.querySelectorAll(".tipc:not([hidden])");
    const width = shown.length ? shown[0].offsetWidth : 0;
    document.body.offsetHeight;
    times.push(performance.now() - start);
    each = each && shown.length === 1 && width > 0 && shown[0].id === host.getAttribute("data-tip");
  }
}
times.sort((a, b) => a - b);
JSON.stringify({
  elements: document.querySelectorAll("*").length,
  hosts: document.querySelectorAll("[data-tip]").length,
  panels: document.querySelectorAll(".tipc").length,
  hostsOnScreen: hosts.length,
  everyHostShowedItsPanel: each,
  medianMs: +times[Math.floor(times.length / 2)].toFixed(1),
  maxMs: +times[times.length - 1].toFixed(1),
});
```

In the copy, in the app's Chromium, on a page of 62,415 elements, 743 hosts and 454 panels: every host showed the panel it names, one panel at a time, in 0.5 ms at the median and 0.9 at the most. On the raid page's Deaths tab, 41,360 elements, 2,055 hosts and 1,590 panels: 8.4 ms at the median and, over three runs, 11.7 to 15.4 at the most; nearly all of it is the browser computing the page's style and layout once a panel shows, the script's own part being under a tenth of a millisecond. A first reading of 1.5 ms on that page was not found again. The figure leaves the painting out; the design's own measure, with the real pointer, was 4 ms on a lab night page and 23 ms on this raid page (§2). If a hover takes more than those 23 ms, stop and say so.

- [ ] **Step 3: Look**

On the run page's Deaths tab, the raid page's Deaths and Mechanics tabs and the night page, in the dark theme and in the light one, wide and at 375 pixels:

- a spell with a tooltip and a timeline's row show a help cursor, and nothing else marks them;
- the panel opens at the pointer, on the side with room, and never leaves the window, in a corner included;
- one panel shows at a time, and it goes when the pointer leaves its host;
- with the keyboard, Tab reaches a host, its panel opens at the foot of the window, and Escape closes it;
- a panel holds what it held: the lines, the badge, the note, and on a timeline's row the row's name and icon;
- no panel shows when the page opens, and none is left open by a change of tab.

In the copy the pointer was tried on the run page's Deaths tab, and the keyboard by sending the page the events a Tab and an Escape send, since the app's pane did not have the keyboard: a real Tab is this step's to press. One Chromium; open the pages in a second browser if the machine has one, and say in the report which, or that there was none.

- [ ] **Step 4: Report**

Push the branch and open the one pull request of the second and third slices. In its description: what the second plan's report kept (its Task 3, Step 5), the counts of this plan's Task 3, Steps 2 and 5, the hover's figures, what Step 3 looked at and what it did not, and each question still open as its own: the second plan's Conflicts 2 and 3, and this plan's Conflicts 1 and 2.

## What comes next, and is not in this plan

- **The Mythic+ opening** and **the death card** draw their tooltips with what this slice leaves: `ability(...)` with a tooltip, or `data-tip="{{ panels.id_of(...) }}"` on a focusable host.
- **A drawing's `<title>`** stays as it is (§6.4): a curve's point says its figure by the browser's own tooltip.
- **`aria-describedby`** on a host, for both stacks (Conflict 2), if the owner wants it.
