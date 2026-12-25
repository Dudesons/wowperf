# The common page base, slice 2: the core's pages on the base — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stand the core's five pages on the common base, so that a run, a raid fight, a night, a progression and a character page are drawn in the lab's look, follow the system's light or dark theme, and give a colour the meaning it has on the lab's pages.

**Architecture:** The five pages share one stylesheet, `report.css.j2`, and the night page adds `night.css.j2`. `report.css.j2` now opens by including `base/base.css` whole, declares the core's colour names as roles over the base's palette, and keeps only the rules the base does not have. No template, no script and no Python changes: every page is the same outside its `<style>` element.

**Tech Stack:** Jinja2, plain CSS (`light-dark()`, `revert`), pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-25-common-page-base-design.md`, §5 and §9 item 2. This is the second of its three plans. **It starts once the first is merged** (`2026-12-25-common-page-base-1-plan.md`): it includes `base/base.css`, which that slice creates. The third moves the core's tooltips to the engine.

**Built with the third, as one pull request.** The owner decided it on 2026-12-25 (Conflict 1, way (c)): this plan and the third's (`2026-12-25-common-page-base-3-plan.md`) are followed one after the other on one branch, and the night page's byte budget is not moved. So one test is red from this plan's Task 1 to the third plan's Task 2, `test_a_trimmed_night_stays_inside_its_byte_budget`, and the counts below say so. **The branch is not pushed before the third plan's Task 3 is committed**: the gate runs on every push, and a red run is fixed, never passed over.

**How this plan was checked:** it was built in a throwaway copy of the repository, and the stylesheet and the tests below are copied from that copy by a script, not retyped. Its steps were then followed in order in a second copy, cut from the first slice as built (pull request #105, commit `6cf54c15`); every count below is that copy's. If the first slice is merged with a different `base.css`, the byte counts move with it; compare by difference.

- **Every step, in order.** Each « Expected » below is what the second copy printed, but for the three the budget changes (Task 2's Steps 3 and 4, Task 3's Step 1), which are a third copy's: the first slice as built, this slice's changes as built without the budget's.
- **The tests.** The page tests go from 352 to 385, the 33 of `test_look.py`. In the second copy the budget followed the page, as this plan first wrote, and the whole offline suite gave `5718 passed, 29 deselected`. With the budget left alone, as the owner then chose, a third copy gave `1 failed, 384 passed` on the page tests and `1 failed, 5717 passed, 29 deselected` on the whole suite, the one being the budget's test; the third plan was then followed in that copy to `5750 passed, 29 deselected`. `ruff check .` and `mypy` are clean.
- **The golden pages.** Five are written again and each is the same outside its `<style>` element. Each gains 4,624 bytes, the night page 4,609: the base's 3,937, and the roles and comments of the core's own sheet.
- **Defects made on purpose.** 28, one at a time, in the two stylesheets and in `base.css`: a role given another colour, a colour typed in, a rule of the base drawn again, a shaded row, a swatch with no ring, a tab bar that does not stick, a page past its budget, a rule that hides without the script. With the golden pages' tests left out, a test noticed each of the 28.
- **Against the preview the owner took.** Five real pages were written again with this stylesheet and compared, element by element, with the preview's: 122,703 elements, 26 computed properties each, in the dark theme and in the light one. What differs is listed in Task 3, Step 3, and in Conflict 5; nothing else does.
- **Looked at**, in the app's Chromium: the run page's Summary and Players tabs in the light theme, its Deaths tab in the dark one with the page scrolled, its Summary and Provenance at 375 pixels wide.
- **Not done.** No end-to-end test and no page rendered from a log: nothing was fetched. One browser. Most tabs were compared by the script and not looked at. The five real pages are the preview's with the stylesheet swapped, not pages the templates rendered.

## Conflicts found

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why. The owner decided the first on 2026-12-25; the second and the third are his to confirm.

1. **The night page passes its byte budget (§5.4).** The pinned night page weighs 98,914 bytes on `main` against a budget of 101,000, so 2,086 to spare, not the 3,683 the design read. On the base it weighs 103,523: the base is 3,937 bytes, and the page's `<style>` goes from 18,232 to 22,841. The design says the budget is not moved in passing and the owner decides. Three ways were put to him: **(a)** the budget follows the page, 106,000, the same two per cent of room, until the third slice sets it back; **(b)** the budget stays, and the stylesheet's comments, 8,068 bytes of every page, are written as template comments, which a page does not carry; **(c)** the budget stays, and the second and third slices are merged together, at the price of one larger pull request. The third slice writes a tooltip's panel once at the foot of the page, and the six hosts of that page share one: in its trial the same page weighs 99,253 bytes, under the budget of today. **The owner took (c) on 2026-12-25.** The budget's figure is not touched by either plan; the third's Task 3 writes the page's new weight in its docstring. Between this plan's Task 1 and the third plan's Task 2 the budget's test is red, and it is the only one.
2. **A rule of the base hides an element (§5.2).** `base.css` holds `.tipc[hidden]{display:none}`, for the tooltip engine the third slice gives the core. Four tests of the core say that a page hides nothing before its script runs, and name the two rules allowed to. The rule hides only an element that carries `hidden`, and the same tests assert first that no element of the page does. They gain that one selector, with the reason written beside it; the design's §10 allows `hidden` on a tooltip's panel and nowhere else, and the third slice then takes the bare `.tip` rule out of the same list. CLAUDE.md's rule on the page's script stays true as written: the page hides nothing.
3. **The tab bar sticks, as on the preview the owner took, but not on a narrow screen.** At 375 pixels wide the six tabs of a run page wrap onto two rows and the bar keeps 123 pixels of the screen. Under 760 pixels the bar scrolls away with the page and the pinned health curve goes back to the top of the screen. The preview was looked at on a wide screen only.
4. **« Where a name exists in both, the core's rule goes » (§5.2)** is applied to a paragraph's margins too. The core set its own on six kinds of paragraph (`.detail`, `.nests`, `.stats`, `.state-key`, `.avail-title`, `.group-note`); the preview's layer overrode them without meaning to, and that is what the owner looked at. They go, and a paragraph's margins are the base's everywhere.
5. **Where the result differs from the preview, on purpose.** Each is the base's own rule taking over, or something the design asks that the preview did not draw:
   - a card's heading is 18 pixels, the base's, where the preview drew 17;
   - a badge is an inline block and a table's head has the base's line height;
   - a tooltip's border is `--rule`, as the base's tooltip panel, where the preview drew `--line`;
   - a class's swatch has a ring (§5.3), drawn outside the square so that the square keeps its size;
   - a table's foot is ruled and bold, the base's: it reaches the character page's last row;
   - the night page's two dropdowns sit in a box with a card's corners;
   - the page ends 64 pixels under its last line, where the preview left room for its own buttons.
6. **A comparison row's tint changes its meaning with the colours (§5.3).** A figure under the sample's median is tinted `--theirs` and one above it `--ours`. Those were grey and blue; they are the references' blue and our pink. The word in the Verdict column says the branch, as before. Two comments of the stylesheet said what the old colours were and are corrected.
7. **`h1` to `h3`, `p`, `a`, `.card` and the reset leave the core's sheet**; `h2`, `.sub`, `.badge`, `.legend` and `body` stay with only what differs. A legend in the core is a sentence, sometimes inside another: it is laid out as its element is (`display: revert`), not as the base's row of swatches.
8. **The tests that read the stylesheet's text (§5.4).** Besides the four of Conflict 2 and the budget, none fails: `test_every_verdict_a_row_can_carry_is_tinted_by_the_stylesheet`, `test_every_state_the_key_names_is_a_class_the_track_actually_paints`, `test_a_row_label_is_drawn_in_the_gutter_and_on_its_own_rows_middle`, and those of the prose measure and the pinned curve still hold, and the rules they guard are where they were.
9. **The golden pages.** Five, not the design's five of another count: four under `tests/adapters/render/golden/` and the pinned run page under `tests/golden/analyze/`. The character page has none.

## The four table families against the bare rules

The design asks for this reading before a line is deleted (§5.2). The base gives a table its width, its collapsed borders, a head ruled underneath, cells ruled above in `--rule`, every other row shaded, `.num` centred with tabular figures, and a foot ruled and bold.

| Family | Where | Keeps | Loses to the base |
| --- | --- | --- | --- |
| `.attempts` | the progression page's pulls | its margins, its cells' dimmed ink and tabular figures, the best pull's weight | its width, its borders, its head, its cells' padding, its 13 pixels (14 now) |
| `.timeline` | a death's events | 13 pixels, tighter cells in dimmed ink set at the top, **and no shaded row**: a row there is tinted by what it is, a hit, an absorb, a heal, and a shade under every other one reads as a state | its width, its borders, its head |
| `.compared-rows` | the comparisons of a player | its top margin, the verdict's tint and weight | its head, its cells, its 12 pixels (14 now), and `.num` set right (centred now) |
| `.damage-grid` | the raid page's damage by phase | tabular figures, a row's name at the left | its width, its borders, its cells' padding, its figures set right (centred now) |

Each of those is what the preview the owner took drew: Task 3's Step 3 compares every cell with it.

The character page's table has a foot, the one table of the core that does: the base rules it and sets it bold (Conflict 5).

## Global Constraints

- **No markup changes.** Every page is the same outside its `<style>` element; Task 2 checks it on the five golden pages.
- **The report loads its icons and nothing else**: the base is included in the page's one `<style>`, never linked.
- **A colour is a token.** Outside the class colours, the cooldown's grey and one shadow, no rule of the core types a colour in: a typed colour does not follow the theme.
- **The classes `badge-measured`, `badge-derived` and `badge-inferred` stay in the markup**, where tests read them.
- **Nothing of the lab changes**: its pages and its tests are not touched.
- **Never write under `out/lab/` or `lab-data/`.** Task 3 writes under `out/base-2-preview/`, which is ignored by git. Those pages hold real names and stay on the machine.
- **No real name** in a test, a commit or the pull request.
- English for code, comments, tests, commits and the pull request. Commit messages in plain ASCII, no `feat:` prefix, the body saying why.
- `uv` is the only toolchain. Never `--no-verify`.
- Two commits (Tasks 1 and 2). Task 3 commits nothing. The pull request is the third plan's to open, with its own three commits after these two.

## File structure

| File | Change | Responsibility after |
| --- | --- | --- |
| `src/wowperf/adapters/render/report.css.j2` | Rewrite | The base, then the core's roles and the rules only the core draws |
| `src/wowperf/adapters/render/night.css.j2` | Two declarations | The night page's own rules |
| `tests/adapters/render/test_look.py` | Create | What the core's sheet leaves to the base and what it keeps |
| `tests/adapters/render/test_html_invariants.py`, `test_raid_html_invariants.py`, `test_night_html_invariants.py`, `test_character_html_invariants.py` | One assertion each | A rule that asks for `hidden` hides nothing |
| `tests/adapters/render/golden/*.html` (4), `tests/golden/analyze/abc123-36.html` | Written again | The pinned pages |

---

### Task 1: The core's stylesheet on the base

**Files:**
- Create: `tests/adapters/render/test_look.py`
- Rewrite: `src/wowperf/adapters/render/report.css.j2`
- Modify: `src/wowperf/adapters/render/night.css.j2`
- Modify: the four `test_*_html_invariants.py` named above (`test_the_page_hides_nothing_before_the_script_runs`)

**Interfaces:**
- Consumes: `base/base.css` and the core's loader for it, from the first slice; `wowperf.adapters.render.html._environment()`.
- Produces: the role names the core's templates and drawings already read (`--page`, `--card`, `--ink-dim`, `--ink-faint`, `--ours`, `--theirs`, `--extra`, `--hit`, `--cooldown`, `--done`, `--badge-measured`, `--badge-derived`, `--badge-inferred`, `--class-*`), now declared over the base's palette. The third slice and the Mythic+ opening's templates write their rules after these.

- [ ] **Step 1: The state before**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q`
Expected: `352 passed`.

- [ ] **Step 2: Write the tests of the look**

Create `tests/adapters/render/test_look.py`:

```python
# ABOUTME: The core's stylesheet on the common base: what it leaves to the base and what it keeps.
# ABOUTME: Read from the sheet as a page gets it, so a rule moved or a colour typed in is seen.

import re

import pytest

from wowperf.adapters.render.html import _environment


def the_sheet() -> str:
    return _environment().get_template("report.css.j2").render(icons_by_id={1: "icon"})


def the_base() -> str:
    return _environment().get_template("base/base.css").render()


def own_rules() -> dict[str, str]:
    """The core's own rules outside any `@media`, selector to declarations, comments left out.
    A selector written twice keeps both bodies, so a test reads everything said about it."""
    own = re.sub(r"/\*.*?\*/", "", the_sheet()[len(the_base()):], flags=re.S)
    own = re.sub(r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", own)
    rules: dict[str, str] = {}
    for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", own):
        for selector in selectors.split(","):
            name = " ".join(selector.split())
            rules[name] = (rules.get(name, "") + " " + " ".join(body.split())).strip()
    return rules


def test_the_core_s_sheet_opens_on_the_base_whole() -> None:
    assert the_sheet().startswith(the_base())
    assert the_base().startswith(":root{color-scheme:light dark;")


def test_the_core_declares_no_colour_of_the_palette() -> None:
    palette = set(re.findall(r"(--[a-z0-9-]+):", the_base()))
    assert {"--bg", "--ink", "--line", "--n1", "--kr"} <= palette

    declared = set(re.findall(r"(--[a-z0-9-]+):", own_rules()[":root"]))

    assert declared & palette == set()


ROLES = {
    "--page": "var(--bg)",
    "--card": "var(--bg)",
    "--ink-dim": "var(--ink2)",
    "--ink-faint": "var(--ink2)",
    "--ours": "var(--n1)",
    "--theirs": "var(--kr)",
    "--extra": "var(--k4)",
    "--hit": "var(--bad)",
    "--done": "var(--k7)",
    "--badge-measured": "var(--good)",
    "--badge-derived": "var(--k1)",
    "--badge-inferred": "var(--k4)",
}


@pytest.mark.parametrize("role", sorted(ROLES))
def test_a_role_is_a_colour_of_the_palette(role: str) -> None:
    """Ours is the hue the lab gives our latest night and theirs the one it gives the kills,
    so that a colour means one thing on every page of the repository."""
    declared = dict(re.findall(r"(--[a-z0-9-]+):\s*([^;]+);", own_rules()[":root"]))

    assert declared[role] == ROLES[role]


def test_a_colour_typed_in_is_a_class_s_the_cooldown_s_grey_or_a_shadow() -> None:
    """A colour typed into a rule does not follow the theme. The game's class colours do not
    have to; the cooldown's grey is given for both themes; a shadow is black on either."""
    rules = own_rules()
    roles = re.sub(r"--class-[a-z]+:\s*#[0-9a-f]{6};", "", rules.pop(":root"))
    assert re.findall(r"#[0-9a-fA-F]{3,8}\b", roles) == ["#9aa1ac", "#5b6370"]
    assert "--cooldown: light-dark(#9aa1ac, #5b6370);" in roles

    typed = {
        selector: found
        for selector, body in rules.items()
        if (found := re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", body))
    }

    assert typed == {".tip": ["rgba(0, 0, 0, 0.45)"]}


@pytest.mark.parametrize(
    "selector", ["*", "a", "h1", "h3", "p", ".card", "table", "th", "td", "thead", ".q", ".tipc"]
)
def test_what_the_base_draws_the_core_does_not_draw_again(selector: str) -> None:
    assert selector in {" ".join(one.split()) for one in re.findall(r"([^{},]+)[{,]", the_base())}
    assert selector not in own_rules()


def test_a_badge_keeps_the_base_s_pill_and_its_level_s_colour() -> None:
    rules = own_rules()

    assert rules[".badge"] == "margin-left: 0; text-decoration: none;"
    assert not [selector for selector in rules if selector.startswith(".badge-")]


def test_a_death_s_events_are_the_one_table_no_row_of_which_is_shaded() -> None:
    unshaded = [
        selector for selector, body in own_rules().items()
        if "nth-child(even)" in selector and "background: none" in body
    ]

    assert unshaded == [".timeline tbody tr:nth-child(even)"]


def test_a_class_s_swatch_is_ringed_so_that_a_white_one_shows_on_a_white_page() -> None:
    assert "box-shadow: 0 0 0 1px var(--rule);" in own_rules()[".swatch"]


def test_the_tab_bar_sticks_and_the_pinned_curve_sits_under_it() -> None:
    rules = own_rules()

    assert "position: sticky; top: 0;" in rules[".js .tabs"]
    assert "background: var(--page);" in rules[".js .tabs"]
    assert "position: static;" in rules[".js .tabs.subtabs"]
    assert "position: sticky; top: 50px;" in rules[".hp-pinned"]


def test_on_a_narrow_screen_the_tab_bar_scrolls_away_and_the_curve_pins_to_the_top() -> None:
    sheet = re.sub(r"/\*.*?\*/", "", the_sheet(), flags=re.S)
    narrow = re.search(r"@media \(max-width: 760px\) \{(.*?)\n\}", sheet, flags=re.S)

    assert narrow is not None
    assert " ".join(narrow.group(1).split()) == (
        ".js .tabs { position: static; } .hp-pinned { top: 0; }"
    )


def test_a_legend_is_laid_out_as_its_element_is_not_as_the_base_s_row_of_swatches() -> None:
    assert ".legend{display:flex" in the_base()
    assert own_rules()[".legend"].endswith("display: revert;")
```

- [ ] **Step 3: See them fail**

Run: `uv run pytest tests/adapters/render/test_look.py -q`
Expected: `21 failed, 12 passed`. The sheet does not open on the base, declares its own colours and fills its badges. The twelve that pass are `test_what_the_base_draws_the_core_does_not_draw_again`: it reads the sheet after the base's length, and the old sheet has no base to skip. It can fail only once the base is there, and three of the defects made in the copy made it fail then.

- [ ] **Step 4: Rewrite the stylesheet**

Replace the whole of `src/wowperf/adapters/render/report.css.j2` with the text below. Read it against the file it replaces: every comment of the old file is here, on the rule it describes, but those of rules that went to the base, and three that said what a colour was and are corrected (Conflict 6, and the pinned curve's, since the body now clips its overflow).

```css
{# ABOUTME: The rules only the core's pages need, after the base every page of the repository shares. #}
{# ABOUTME: Colours are named once, as roles over the base's palette, so a tint changes in one place. #}
{% include "base/base.css" %}
/* A role says what a colour is for, where the base's palette names a hue: a
   drawing asks for `--ours` and need not know which hue that is. Ours is the
   hue the lab gives our latest night, theirs the one it gives the kills of
   other guilds, so a colour means one thing on every page. */
:root {
  --page: var(--bg); --card: var(--bg); --ink-dim: var(--ink2); --ink-faint: var(--ink2);
  --ours: var(--n1); --theirs: var(--kr); --extra: var(--k4); --hit: var(--bad);
  --cooldown: light-dark(#9aa1ac, #5b6370); --done: var(--k7);
  --badge-measured: var(--good); --badge-derived: var(--k1); --badge-inferred: var(--k4);
  --class-deathknight: #c41f3b; --class-demonhunter: #a330c9; --class-druid: #ff7d0a;
  --class-evoker: #33937f; --class-hunter: #abd473; --class-mage: #69ccf0;
  --class-monk: #00ff96; --class-paladin: #f58cba; --class-priest: #ffffff;
  --class-rogue: #fff569; --class-shaman: #0070de; --class-warlock: #9482c9;
  --class-warrior: #c79c6e; --class-unknown: #a8a29b;
}
body { padding: 0 0 64px; }
/* The page takes the screen; running prose does not. A paragraph read at the
   width of a monitor is harder to follow than one read in a narrow column, so
   the measure moves off the page and onto the text, and the dense content --
   cards, tables, drawings -- keeps the whole width. */
main { box-sizing: content-box; max-width: 1240px; margin: 0 auto;
  padding: clamp(20px, 3vw, 40px) max(5vw, 16px) 0; }
.detail, .sub, .legend, .nests, .group-note, .narrative, .withheld { max-width: 68ch; }
.findings { display: grid; grid-template-columns: repeat(auto-fit, minmax(330px, 1fr));
  gap: 16px; align-items: start; }
.findings .card { margin: 0; }
/* A tab's first heading sits under the tab bar; every later one opens a section. */
h2 { margin-top: 48px; }
.panel > h2:first-child { margin-top: 28px; }
.sub { font-size: 14px; }
.row-head { display: flex; align-items: baseline; gap: 10px; }
.row-head h3 { flex: 1; }
.cost { font-variant-numeric: tabular-nums; font-size: 18px; font-weight: 800; white-space: nowrap; }
/* The base's pill. A badge here is a link to the legend that explains its word,
   and it sits in a row that already spaces its parts. */
.badge { margin-left: 0; text-decoration: none; }
/* A paragraph's margins are the base's, whatever the paragraph is. */
.detail { color: var(--ink-dim); font-size: 14px; }
/* `.findings` is a grid and this note is one of its direct children, so
   without a span it would take one card's own column instead of reading as
   an introduction to the run of cards after it. */
.group-note { color: var(--ink-dim); font-size: 14px; padding-left: 10px;
  border-left: 2px solid var(--rule); grid-column: 1 / -1; }
.evidence { margin: 6px 0 0; padding: 0; list-style: none; color: var(--ink-faint); font-size: 13px; }
.evidence li::before { content: "· "; }
.nests { color: var(--ink-faint); font-size: 13px; }
.pointer { display: flex; align-items: baseline; gap: 10px; padding: 10px 16px; margin: 0 0 8px;
  background: var(--card); border: 1px solid var(--line); border-radius: 10px;
  color: var(--ink); text-decoration: none; }
.pointer:hover { background: var(--panel); }
.pointer-title { flex: 1; }
.withheld { color: var(--ink-dim); font-style: italic; }
.narrative { font-size: 18px; max-width: 64ch; white-space: pre-wrap; margin: 0 0 10px; }
/* The page's tabs stay in reach while a tab is read: the bar sticks to the top,
   on the page's own colour so that what scrolls under it does not show through. */
.tabs { display: none; }
.js .tabs { display: flex; flex-wrap: wrap; gap: 0 24px; margin: 14px 0 0;
  border-bottom: 1px solid var(--line); position: sticky; top: 0; z-index: 6;
  background: var(--page); }
.tab { background: none; border: 0; border-bottom: 2px solid transparent; color: var(--ink-dim);
  font: inherit; font-weight: 600; padding: 12px 0 10px; cursor: pointer; }
.tab.active { color: var(--ink); border-bottom-color: var(--ink); }
.js .panel:not(.active) { display: none; }
/* A player's tab is a pill, and scrolls away with the tab it belongs to. */
.js .tabs.subtabs { position: static; gap: 8px; margin: 12px 0 16px; border: 0; }
.subtabs .tab { font-size: 14px; font-weight: 400; color: var(--ink);
  border: 1px solid var(--line); border-radius: 999px; padding: 5px 12px; }
.subtabs .tab:hover { background: var(--panel); }
.subtabs .tab.active { border-color: var(--ink); box-shadow: inset 0 0 0 1px var(--ink);
  font-weight: 600; }
.js .card[data-tab-panel]:not(.active) { display: none; }
/* A legend here is a sentence, in a paragraph or inside one, not the base's row
   of swatches: it is laid out as its element is. */
.legend { display: revert; }
.track-label { fill: var(--ink-dim); font-size: 12px; }
.tick { stroke: var(--ink-faint); stroke-width: 1; }
.tick-label { fill: var(--ink-faint); font-size: 11px; }
.block { fill: var(--ours); }
.block-theirs { fill: var(--theirs); }
.block-boss { stroke: var(--ink); stroke-width: 1; }
.block-extra { fill: var(--extra); stroke: var(--ink); stroke-width: 2; }
.block-skipped { fill: none; stroke: var(--ink-dim); stroke-width: 1; stroke-dasharray: 3 2; }
.attempt-bar { fill: var(--ours); }
.attempt-best { stroke: var(--ink); stroke-width: 2; }
.attempt-kill { fill: var(--badge-measured); }
/* Every table stands on the base's: a ruled head, a line between rows, every
   other row shaded. Each family below keeps only what it draws differently. */
.attempts { margin: 12px 0 8px; }
.attempts td { color: var(--ink-dim); font-variant-numeric: tabular-nums; }
.attempts tr.best td { color: var(--ink); font-weight: 600; }
.death-when { color: var(--ink-dim); font-size: 13px; }
.recap { display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); gap: 14px;
  margin: 8px 0 0; }
@media (max-width: 640px) { .recap { grid-template-columns: 1fr; } }
/* A death's events are read down a column of times, not across: the rows are
   closer than a table's and none is shaded, so that the tint of a hit or a heal
   is the only colour a row carries. */
.timeline { font-size: 13px; }
.timeline td { padding: 4px 8px; color: var(--ink-dim); vertical-align: top; }
.timeline tbody tr:nth-child(even) { background: none; }
.timeline tr.hit td:nth-child(2) { color: var(--hit); }
.timeline tr.absorb td:nth-child(2) { color: var(--ours); }
.timeline tr.heal td:nth-child(2) { color: var(--badge-measured); }
.timeline tr.cast td { color: var(--ink-faint); }
.hp { position: relative; width: 84px; text-align: right; font-variant-numeric: tabular-nums; }
.hp-bar { position: absolute; left: 0; bottom: 4px; height: 3px; background: var(--badge-measured); }
/* The curve outlives the table's scroll. A row's hover lights a marker on the
   curve and a press lights the window its buff covered; both were invisible
   while the card stood 2007px tall and the curve left the screen at 300.
   No script: this asks the page's one inline script for nothing.
   Safe because nothing in this card's ancestry scrolls: the body's `overflow`
   is `clip`, which makes no scrolling box for the curve to stick to instead of
   the screen. It pins under the tab bar, which is that tall. */
.hp-pinned { position: sticky; top: 50px; z-index: 4; background: var(--card); }
/* On a narrow screen the tabs wrap onto several rows, and a bar that tall would
   keep a good part of the screen: there it scrolls away with the page, and the
   curve pins to the top of the screen, where the bar no longer is. */
@media (max-width: 760px) {
  .js .tabs { position: static; }
  .hp-pinned { top: 0; }
}
.hp-curve { display: block; margin: 10px 0 2px; }
.hp-guide { stroke: var(--line); stroke-width: 1; }
.hp-axis { fill: var(--ink-faint); font-size: 11px; }
.hp-health { text-anchor: end; dominant-baseline: middle; }
.hp-time { text-anchor: middle; }
/* The line takes the derived tint and a dashed stroke, because it is
   arithmetic between readings rather than anything the log stated. The
   readings take the measured tint and a ring against the page colour, so a
   stated figure reads as a mark on the drawing rather than as a kink in the
   line it happens to sit on. */
.hp-line { fill: none; stroke: var(--badge-derived); stroke-width: 1.5;
  stroke-linejoin: round; stroke-dasharray: 5 3; }
.hp-reading { fill: var(--badge-measured); stroke: var(--page); stroke-width: 1.5; }
/* Placed by the builder, hidden until the row it belongs to is hovered or
   focused. Hidden by opacity rather than by display so the browser has no
   layout to recompute when it appears. */
.hp-marker { stroke: var(--extra); stroke-width: 1.5; opacity: 0; }
.hp-marker.lit { opacity: 1; }
/* Behind the line, not over it: the window is context for the curve, and a
   filled band drawn on top would hide the shape a reader came for. Measured
   tint, not derived: the window is the aura table's own band, the same claim
   the run timeline's `.cover` rule paints in the same colour. */
.hp-cover { fill: var(--badge-measured); opacity: 0; }
.hp-cover.lit { opacity: 0.18; }
tr[id]:hover td { background: var(--line); }
details.events > summary { cursor: pointer; color: var(--ink-faint); font-size: 13px;
  font-weight: 600; padding: 2px 0; }
.avail-title { font-size: 14px; font-weight: 700; }
.avail ul { list-style: none; margin: 0 0 10px; padding: 0; font-size: 13px; }
.avail li { display: flex; justify-content: space-between; gap: 8px; padding: 2px 0;
  border-top: 1px solid var(--rule); }
.avail li.pressed .avail-detail { color: var(--badge-measured); }
.avail li.held .avail-detail { color: var(--badge-measured); }
.avail li.faded .avail-detail { color: var(--extra); }
.avail li.cooldown .avail-detail { color: var(--extra); }
.avail li.unseen { color: var(--ink-faint); }
.owner { color: var(--ink-faint); font-size: 12px; }
{% if icons_by_id %}
.icon { display: inline-block; width: 18px; height: 18px; margin-right: 5px;
  vertical-align: -3px; border-radius: 3px; background-size: cover; }
/* Hiding an SVG sprite container by removing it from the box tree breaks
   <use> resolution in some browsers, so this is hidden by position and size
   instead. */
.icon-defs { position: absolute; width: 0; height: 0; overflow: hidden; }
{% endif %}
/* The pair is one object: it wraps as one, and the name carries the page's
   full ink weight so the eye lands on the word rather than only on the art. */
.ability { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap;
  position: relative; }
.ability .icon { margin-right: 0; vertical-align: baseline; }
.ability-name { color: var(--ink); font-weight: 600; }
.player-head { display: flex; align-items: baseline; gap: 8px; }
/* A class's colour is the game's and does not follow the theme: a priest's is
   white. The ring is what shows the swatch on a white page, and it is drawn
   outside the square so that the square keeps its size. */
.swatch { width: 10px; height: 10px; border-radius: 3px; display: inline-block;
  box-shadow: 0 0 0 1px var(--rule); }
.stats { color: var(--ink-dim); font-size: 14px; }
/* The chart's own box, so a row's hover strip can be placed against it. A
   percentage top resolves against this height, so the margin lives here and
   not on the svg: a margin inside the wrapper would offset every strip by its
   own height. */
.timeline-wrap { position: relative; margin: 10px 0 2px; }
.player-timeline { display: block; width: 100%; margin: 0; }
/* A transparent strip over each row, carrying the row's panel. It is what
   makes a whole row hoverable: the row paints only where something happened,
   and across the rest the pull band behind it is what a pointer finds, so
   without this most of most rows answer with the pull's name. */
.row-hit { position: absolute; left: 0; right: 0; }
/* Every row is named, and the name is right-aligned into the gutter left of the
   track so it never crosses the row it labels. Its own size, smaller than the
   run timeline's captions, is what lets the longest ability name in the data
   files fit that gutter. */
.row-label { text-anchor: end; dominant-baseline: middle; font-size: 8.5px; }
/* Behind every track, so a press reads as landing inside a pull. Faint enough
   that forty of them do not become the drawing. */
.pull-band { fill: var(--line); opacity: 0.55; }
.damage-bar { fill: var(--hit); }
/* The other direction, in a hue of its own: red is what hit this player,
   pink is a press, green is the buff up and grey is a cooldown, so the
   output track takes the one part of the wheel the drawing has left. */
.damage-done-bar { fill: var(--done); }
/* Opaque and lighter than the band behind it: this is the layer the inferred
   badge grades, and a state marker fainter than the background it sits on is
   a state a screenshot loses. */
.on-cooldown { fill: var(--cooldown); }
.not-judged { fill: none; stroke: var(--ink-faint); stroke-width: 1; stroke-dasharray: 3 2; }
/* The share of each cycle the ability was doing anything, at true scale. A
   green head on a grey bar. */
.cover { fill: var(--badge-measured); }
.press { fill: var(--ours); }
/* An open tick, not a filled mark: a press is something the player did and a
   comeback is something that merely became true, and the two must not read as
   the same event. */
.ready-again { fill: none; stroke: var(--ours); stroke-width: 1; }
/* A swatch takes the same fill as the rectangle it stands for, so the key
   cannot drift from the track. `.not-judged` is a stroke and no fill, so the
   swatch shows its dash the way the track does. */
.state-key { color: var(--ink-dim); font-size: 14px; }
.state-swatch { display: inline-block; width: 10px; height: 10px; margin-right: 4px;
  vertical-align: -1px; border-radius: 2px; }
.state-swatch.press { background: var(--ours); }
.state-swatch.cover { background: var(--badge-measured); }
.state-swatch.on-cooldown { background: var(--cooldown); }
.state-swatch.not-judged { border: 1px dashed var(--ink-faint); }
.damage-axis { stroke: var(--line); stroke-width: 1; }
.pull-name { fill: var(--ink-dim); font-size: 8px; }
/* Revealed by hover and by keyboard focus, and rendered into the page whether
   or not it is shown: the panel is markup the builder wrote, never text the
   script fetches or writes. */
.tip { position: absolute; left: 0; bottom: calc(100% + 6px); z-index: 5; display: none;
  min-width: 220px; max-width: 320px; white-space: normal; padding: 8px 10px;
  background: var(--panel); border: 1px solid var(--rule); border-radius: 8px;
  font-size: 13px; line-height: 1.4; box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45); }
.ability:hover .tip, .ability:focus-within .tip { display: block; }
.row-hit:hover .tip, .row-hit:focus-within .tip { display: block; }
.tip-line { display: flex; justify-content: space-between; gap: 12px; }
/* Only a panel that opens away from the thing it describes names it: a row's
   strip is laid over a drawing, so the panel says which row it belongs to. */
.tip-head { display: block; font-weight: 500; margin-bottom: 4px; color: var(--ink); }
.tip-label { color: var(--ink-dim); }
.tip-value { font-variant-numeric: tabular-nums; }
.tip-note { display: block; margin-top: 6px; color: var(--ink-faint); }
/* Collapsed by default and opened by the reader: `<details>` is native, so the
   page's one script stays the only script and still only shows and hides. */
.compared { margin-top: 12px; border-top: 1px solid var(--line); padding-top: 8px; }
.compared > summary { cursor: pointer; color: var(--ink-dim); font-size: 13px; font-weight: 600; }
.compared-rows { margin-top: 6px; }
/* The verdict is a word in its own column and a tint here, never a colour alone:
   a reader who cannot separate the tints, or who printed the page, still has
   the column. Three of the four land on the second cell. On the cast and stat
   tables that is our own figure, the one the verdict is about. On the judged
   uptime tables, which draw no figure columns and state Overall in a cell after
   the verdict, it is the Verdict word itself, which says the same branch. Either
   way they say two different things. Hue says
   which side our figure landed on: --theirs, the references' own hue, where we
   sit under the sample's median, --ours where we sit over it, --ink-dim where
   the two are level. Weight says whether the comparison found a
   difference at all, so below and above carry it and level does not. Without
   both readings the row a reader can act on is the quietest in the table, and
   a level row left to inherit would keep the body's ink, the brightest on the
   page. An unjudged row is greyed whole, because none of its figures was read
   as a shortfall, and so is a row kept only for its boss figure. */
.compared-rows tr.v-below td:nth-child(2) { color: var(--theirs); font-weight: 500; }
.compared-rows tr.v-above td:nth-child(2) { color: var(--ours); font-weight: 500; }
.compared-rows tr.v-level td:nth-child(2) { color: var(--ink-dim); }
.compared-rows tr.v-unjudged td, .compared-rows tr.v-bosses_only td {
  color: var(--ink-faint); }
.damage-grid { font-variant-numeric: tabular-nums; }
.damage-grid th, .damage-grid td { text-align: center; }
.damage-grid th[scope="row"] { text-align: left; }
/* The tint reuses `--hit`, the colour this report already gives damage a
   player took (`.damage-bar`, and `.timeline tr.hit` for the hit that mattered
   toward a death), because a tint here states that same fact and not a new one.
   It marks the figure rather than filling the cell, matching how the timeline
   uses this colour: a filled block among a hundred plain numbers reads as an
   alert, and design 7.3 is explicit that a tint is not a mistake -- taking a
   tankbuster is correct, and soaking is doing the job. One signal is enough to
   tie the cell to the card that explains it. */
.damage-grid .cell.tinted { color: var(--hit); font-weight: 600; }
.damage-grid .multiple { opacity: 0.7; margin-left: 6px; }
.alive-chart .alive-line { stroke: var(--ours); stroke-width: 2; }
.pace-chart .pace-band { fill: var(--theirs); fill-opacity: 0.2; stroke: none; }
.pace-chart .pace-median { stroke: var(--theirs); stroke-width: 1; }
.pace-chart .pace-ours { stroke: var(--ours); stroke-width: 2; }
.pace-chart .pace-mark { stroke: var(--hit); stroke-width: 1; stroke-dasharray: 4 3; }
.pace-chart .pace-cut { stroke: var(--ink-faint); stroke-width: 1; stroke-dasharray: 1 3; }
```

- [ ] **Step 5: The night page's own rules**

In `src/wowperf/adapters/render/night.css.j2`, the first two rules' last lines change. Replace:

```css
  border: 1px solid var(--line); border-radius: 6px; }
```

with:

```css
  border: 1px solid var(--line); border-radius: 12px; }
```

and replace:

```css
  border-radius: 4px; font: inherit; font-size: 14px; padding: 5px 8px; max-width: 100%; }
```

with:

```css
  border-radius: 8px; font: inherit; padding: 5px 10px; max-width: 100%; }
```

- [ ] **Step 6: See the tests of the look pass**

Run: `uv run pytest tests/adapters/render/test_look.py -q`
Expected: `33 passed`.

- [ ] **Step 7: A rule that asks for `hidden` hides nothing**

Run: `uv run pytest tests/adapters/render -q -k hides_nothing`
Expected: four failures, each naming `.tipc[hidden]`.

In each of `test_html_invariants.py`, `test_raid_html_invariants.py`, `test_night_html_invariants.py` and `test_character_html_invariants.py`, in `test_the_page_hides_nothing_before_the_script_runs`, replace:

```python
        assert selector.startswith(".js ") or selector in (".tabs", ".tip"), selector
```

with:

```python
        # The base's rule for a tooltip's panel hides only a panel that carries
        # `hidden`, and the first assertion above says no element does.
        assert selector.startswith(".js ") or selector in (
            ".tabs", ".tip", ".tipc[hidden]"
        ), selector
```

Run the same command again.
Expected: four passed.

- [ ] **Step 8: What is left failing**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q`
Expected: `6 failed, 379 passed`: the four golden pages, the pinned run page, and `test_a_trimmed_night_stays_inside_its_byte_budget`. The five pages are Task 2's; the budget is the third plan's Task 2 (Conflict 1).

Run: `uv run ruff check .` — Expected: `All checks passed!`
Run: `uv run mypy` — Expected: `Success`.

- [ ] **Step 9: Commit**

```bash
git add src/wowperf/adapters/render/report.css.j2 src/wowperf/adapters/render/night.css.j2 tests/adapters/render/test_look.py tests/adapters/render/test_html_invariants.py tests/adapters/render/test_raid_html_invariants.py tests/adapters/render/test_night_html_invariants.py tests/adapters/render/test_character_html_invariants.py
git commit -F <a file holding the message below>
```

```
Stand the core's pages on the common base

The owner took the lab's look for every page of the repository. The
core's stylesheet now opens on the base, names its colours as roles
over the base's palette, and keeps only what the base does not draw.
The pages follow the system's theme, ours is the lab's pink and the
references its blue, and a badge is the base's pill.

No markup changes. The golden pages follow in the next commit, so
that their diff is read on its own. The night page passes its byte
budget by the base's weight until its tooltips move to the foot of
the page, later on this branch: the owner chose that over moving the
budget.
```

---

### Task 2: The golden pages

**Files:**
- Written again: `tests/adapters/render/golden/minimal.html`, `night.html`, `progression.html`, `raid.html`; `tests/golden/analyze/abc123-36.html`

**Interfaces:**
- Consumes: the stylesheet of Task 1.
- Produces: nothing a later task calls.

- [ ] **Step 1: Write the golden pages again**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q --golden-update`
Expected: `1 failed, 378 passed, 6 skipped`. The one is the budget.

- [ ] **Step 2: Read what changed**

A golden page must differ inside its `<style>` element and nowhere else. Write this script to `<scratch>/style_only.py`, outside the repository:

```python
# Throwaway: says whether two pages differ outside their <style> element, and by how many bytes.
import re
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
for name in sys.argv[2:]:
    before = subprocess.run(
        ["C:/Program Files/Git/mingw64/bin/git.exe", "show", f"HEAD:{name}"], cwd=root,
        capture_output=True, check=True,
    ).stdout.decode("utf-8").replace("\r\n", "\n")
    after = (root / name).read_text(encoding="utf-8")
    strip = lambda page: re.sub(r"<style>.*?</style>", "<style></style>", page, flags=re.S)
    same = strip(before) == strip(after)
    print(f"{name}: {'same' if same else 'DIFFERENT'} outside <style>; "
          f"{len(before.encode())} -> {len(after.encode())} bytes")
```

Run: `uv run python <scratch>/style_only.py . tests/adapters/render/golden/minimal.html tests/adapters/render/golden/night.html tests/adapters/render/golden/progression.html tests/adapters/render/golden/raid.html tests/golden/analyze/abc123-36.html`

Expected, with the first slice's `base.css` as built:

```
tests/adapters/render/golden/minimal.html: same outside <style>; 34398 -> 39022 bytes
tests/adapters/render/golden/night.html: same outside <style>; 98914 -> 103523 bytes
tests/adapters/render/golden/progression.html: same outside <style>; 29257 -> 33881 bytes
tests/adapters/render/golden/raid.html: same outside <style>; 81286 -> 85910 bytes
tests/golden/analyze/abc123-36.html: same outside <style>; 33717 -> 38341 bytes
```

A page that is `DIFFERENT` outside its `<style>` is a defect: this slice changes no markup. The script reads `git` at the path Git for Windows installs it; change the path on another machine.

- [ ] **Step 3: The night page's budget is left alone**

Conflict 1. `TRIMMED_NIGHT_BUDGET_BYTES` stays `101_000` and its docstring is not touched here: the third plan's Task 3 writes the page's weight in it once the tooltips have moved. To see what the page weighs meanwhile:

```bash
uv run python -c "from tests.adapters.render.test_night_html_invariants import golden_night_html as page; print(len(page().encode()), len(page(deep_every_pull=True).encode()))"
```

Expected: `103523 128868`.

- [ ] **Step 4: See everything pass but the budget**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q`
Expected: `1 failed, 384 passed`: the 352 of Task 1's Step 1 and the 33 of the look, and the one that fails is `test_a_trimmed_night_stays_inside_its_byte_budget`. Any other failure is this slice's.

- [ ] **Step 5: Commit**

```bash
git add tests/adapters/render/golden/minimal.html tests/adapters/render/golden/night.html tests/adapters/render/golden/progression.html tests/adapters/render/golden/raid.html tests/golden/analyze/abc123-36.html
git commit -F <a file holding the message below>
```

```
Write the golden pages again on the common base

Each differs inside its style element and nowhere else: the look
changed no markup.
```

Do not push: the budget's test is red (Conflict 1).

---

### Task 3: The whole suite, and the real pages

Nothing is committed in this task.

- [ ] **Step 1: The whole offline suite**

Run: `uv run pytest -q`
Expected: `1 failed, 5717 passed, 29 deselected`: the 5,685 of the first slice as built and the 33 of the look, and the one that fails is `test_a_trimmed_night_stays_inside_its_byte_budget` (Conflict 1). Any other failure is this slice's to fix or to raise.

- [ ] **Step 2: Five real pages under the new stylesheet**

`out/base-preview/` holds the five real pages of the preview the owner took on 2026-12-25: a run, a raid fight, a night, a progression and a character page, each with the preview's layer over its own stylesheet. Write this script to `<scratch>/restyle.py`; it writes each page again with the repository's stylesheet in place of that, and the preview's buttons taken out:

```python
# Throwaway: takes the five real pages of the preview the owner took and writes each again with
# the stylesheet of the copy in place of its own and the preview's furniture taken out.
# The pages hold real names: they stay on this machine.
import re
import sys
from pathlib import Path

from wowperf.adapters.render.html import _environment

source, target = Path(sys.argv[1]), Path(sys.argv[2])
target.mkdir(parents=True, exist_ok=True)
env = _environment()
sheet = env.get_template("report.css.j2").render(icons_by_id={1: "x"})
night = env.get_template("night.css.j2").render()
for kind in ("run", "raid", "night", "progression", "character"):
    page = (source / f"{kind}.html").read_text(encoding="utf-8")
    style = sheet + (night if kind == "night" else "")
    page, styles = re.subn(r"<style>.*?</style>", lambda _: f"<style>\n{style}</style>", page,
                           count=1, flags=re.S)
    page, banners = re.subn(r'<div class="proto-banner">.*?</div>\n?', "", page, count=1, flags=re.S)
    page, switches = re.subn(r'\n<div class="proto-switch">.*?</script>\n(?=</body>)', "", page,
                             count=1, flags=re.S)
    page, roots = re.subn(r'(<html[^>]*?) data-kind=[^>]*>', r"\1>", page, count=1)
    page = page.replace("<title>PROTOTYPE · ", "<title>")
    assert (styles, banners, switches, roots) == (1, 1, 1, 1), (kind, styles, banners, switches, roots)
    (target / f"{kind}.html").write_text(page, encoding="utf-8", newline="\n")
    print(kind, len(page.encode("utf-8")), "bytes")
```

Run: `uv run python <scratch>/restyle.py out/base-preview out/base-2-preview`
Expected: five lines, one per page. If `out/base-preview/` is gone, any five pages under `out/` do for Step 4, with the three furniture patterns taken out of the script; Step 3 then has nothing to compare with.

- [ ] **Step 3: The same as the preview the owner took**

Serve `out/` (`.claude/launch.json` has the server) and open `base-2-preview/run.html`. Copy this script beside the pages as `out/base-2-preview/compare.js`; it loads the preview's page in a frame and compares every element under `<main>` with the same element there, on 26 computed properties:

```js
// Throwaway: run in a page of base-2-preview; compares every element of <main> with the same
// element of the preview the owner took, property by property, and counts what differs.
(async (kind, skip) => {
  const f = document.createElement('iframe');
  f.src = '/base-preview/' + kind + '.html?v=' + Date.now();
  f.style.cssText = 'position:fixed;left:-99999px;top:0;border:0;width:' + innerWidth + 'px;height:' + innerHeight + 'px';
  document.body.append(f);
  await new Promise(r => f.onload = r);
  await new Promise(r => setTimeout(r, 400));
  const d2 = f.contentDocument;
  if (document.documentElement.dataset.cmpTheme === 'light') { d2.documentElement.dataset.theme = 'light'; }
  const P = ['color','background-color','font-size','font-weight','border-top-color','border-top-width','border-bottom-color','border-bottom-width','border-left-width','border-top-left-radius','padding-top','padding-left','margin-top','margin-bottom','fill','stroke','display','position','line-height','top','gap','box-shadow','text-decoration-line','text-transform','opacity','width'];
  const a = [...document.querySelectorAll('main, main *')], b = [...d2.querySelectorAll('main, main *')];
  const diff = {}; let tags = 0;
  if (a.length === b.length) {
    for (let i = 0; i < a.length; i++) {
      const x = a[i], y = b[i];
      if (x.tagName !== y.tagName) { tags++; continue; }
      const cx = getComputedStyle(x), cy = getComputedStyle(y);
      const name = x.tagName.toLowerCase() + (x.classList.length ? '.' + [...x.classList].filter(c => !/^i-\d+$/.test(c)).join('.') : '');
      for (const p of P) {
        const u = cx.getPropertyValue(p), v = cy.getPropertyValue(p);
        if (u !== v) { const k = name + ' | ' + p + ' | ' + u + ' <- ' + v; diff[k] = (diff[k] || 0) + 1; }
      }
    }
  }
  f.remove();
  const keep = Object.entries(diff).filter(([k]) => !skip.some(s => k.includes(s)));
  return JSON.stringify({ mine: a.length, theirs: b.length, tags, kinds: Object.keys(diff).length, shown: keep.length,
    top: keep.sort((m, n) => n[1] - m[1]).slice(0, 60).map(([k, n]) => n + ' x ' + k) }, null, 1);
})
```

In the page's console, for each of `run`, `raid`, `night`, `progression`, `character`, on its own page:

```js
const compare = eval(await (await fetch('/base-2-preview/compare.js')).text());
await compare('run', ['text-align', 'h3 |', 'h3.', 'span.ability | ', 'span.ability-name | ',
  '| display | inline-block <- inline', 'th | line-height', 'th.num | line-height',
  'span.tip | border', 'span.icon | ', 'span.state-swatch', 'span.swatch | box-shadow',
  '.legend | gap', '.legend | margin-bottom', '| width |']);
```

For the light theme, set the system's theme to light, then `document.documentElement.dataset.cmpTheme = 'light'` before the call.

Expected: the same count of elements on both sides and no tag that differs. The second argument leaves out the differences of Conflict 5 that are the base's own; its last entry leaves out every width, and the one width that differs is a badge's, a number where the preview's inline badge had none. What is left, in the copy, on 122,703 elements across the five pages, in each theme:

- `nav.tabs | gap | 0px 24px <- 24px`, Conflict 3;
- `div.hp-pinned | top | 50px <- 48px`, on the run and the raid fight: the tab bar is 49.8 pixels tall, and the preview let the curve sit under its last two;
- `div.night-pick | border-top-left-radius | 12px <- 6px`, on the night page;
- the character page's table foot, ruled and bold, and its last row's cells.

Anything else is a rule this plan lost or changed without saying so.

- [ ] **Step 4: Every tab, both themes, a wide screen and a phone**

The design asks for it (§5.3): the light theme had been looked at on two tabs. On each of the five pages, each tab, in light and in dark, at a desktop width and at 375 pixels:

- no text the colour of its background, no drawing that kept a dark fill on a white page;
- the class swatches show, the lightest ones included, by their ring;
- the tab bar sticks on the wide screen and the health curve of a death pins under it, not behind it; on the phone the bar scrolls away;
- a death's events are not shaded; the comparison tables, the damage grid and the attempts are;
- nothing is wider than the screen at 375 pixels, the Players tab aside (issue #107, below).

The design also asks for more than one browser (§12): the look has been seen in one Chromium. Open the five pages in a second browser if the machine has one, and say in the report which, or that there was none.

In the copy this was looked at, in the app's Chromium only, on the run page's Summary and Players tabs in the light theme, its Deaths tab in the dark one with the page scrolled, and at 375 pixels on its Summary and Provenance tabs. The rest was compared by Step 3 and not looked at. At 375 pixels every tab of the run page is as wide as the screen but Players, which is 911 pixels wide: it is 901 today, a comparison table inside a closed `<details>` being wider than the screen. That defect is not this slice's: it is issue #107.

- [ ] **Step 5: Report**

This plan opens no pull request (Conflict 1). Keep for the third plan's report, which opens the one both share: the counts of Steps 1 and 3, what Step 4 looked at and what it did not, the sizes of Task 2's Step 2, and Conflicts 2 and 3 each as its own question to the owner. Then go on, on the same branch, to `2026-12-25-common-page-base-3-plan.md`.

## What comes next, and is not in this plan

- **Slice 3**, next on the same branch and in the same pull request: the core's tooltips on the base's engine. `.tip` and its `:hover` rules go, the four tests of Conflict 2 are amended with the rule the design's §10 gives, and the night page is back under its budget.
- **The Mythic+ opening, slice 1c** and the templates of its slices 2 to 4 can be written once this is merged: a tile is the base's `.figs`.
