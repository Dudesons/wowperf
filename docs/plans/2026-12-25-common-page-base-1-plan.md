# The common page base, slice 1: the base and the lab on it — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put the stylesheet and the tooltip script every page of the repository will share in one folder, and stand the raid lab's two pages on it, with the tooltip's panel and the badges drawn as the owner took them.

**Architecture:** `src/wowperf/adapters/render/base/` holds two files, `base.css` and `tips.js`. `base.css` is cut out of the lab's `theme.css`, rule for rule; `tips.js` is the lab's script, moved. The lab's page environment gains one loader, so that a lab page includes `base/base.css` before its own `theme.css`. No page of the core changes in this slice.

**Tech Stack:** Python 3.12, uv, Jinja2, plain CSS (`light-dark()`), pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-25-common-page-base-design.md`, §4, §5 and §9 item 1. This is the first of its three plans; the second puts the core's five pages on the base, the third moves the core's tooltips to the engine. The line numbers below are those of the commit that adds this plan.

**How this plan was checked:** the three tasks were built in a throwaway copy of the repository, and the first task alone in a second one; the code below is taken from those copies.

- Before any test was touched, the change made 39 of the lab's tests fail, in 8 files: every one of them reads the stylesheet, the script or a badge's markup.
- With the first task alone: the lab's tests, the core's new ones and the boundaries pass, 2,070 tests; the lint and the types are clean; the wheel carries 53 template files.
- With all three: the whole offline suite passed, 5,676 tests, and the seven written after that run passed in their own files, which makes the 5,683 of Task 4; the lint and the types are clean; no golden page changed.
- The cut loses nothing: `theme.css` held 155 rules; `base.css` holds 44 of them and `theme.css` keeps 111, none in both, none changed (the script of Task 1, step 6).
- 21 one-line defects were made in turn, in the two stylesheets, the two loaders, the two pages, the badge's macro and the script: a rule left in both sheets, the theme included before the base, a badge left grey, the panel inverted again, the lab's loader opened on the whole of the core's folder. The tests of Tasks 1 to 3 noticed all 21.
- Two real pages were written before and after from a copy of the owner's database, offline: the night of 16 December and the boss page of Ula'tek. Outside their `<style>` element and the class each badge gains, the bytes are the same; the script is the same, byte for byte. The night page goes from 2,213,417 to 2,224,433 bytes and the boss page from 2,777,045 to 2,782,851: the badges' class, 15 bytes a badge on 741 and 391 badges.
- On the night page, in the app's Chromium, 7,807 elements taken one in five were read for twenty computed properties, the tooltips' panels and the badges left out: the same before and after, at 1,669 pixels wide and at 375. A spell's tooltip was opened in the dark theme and in the light one.
- A hover was timed on that page, from the pointer's entry to the second frame after it: the same four hovers took 13, 11, 12 and 150 ms before and 12, 12, 12 and 127 ms after. The meter is rough: the tab was in the background, and a later hover of the same series read a full second, which was not traced.
- Not done: no page was looked at in a second browser, and the end-to-end tests were not run, since they spend quota.

## Conflicts found

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **« Each environment gains one loader » (§4).** The core's needs none: `base/` sits inside the folder its loader already serves, so `{% include "base/base.css" %}` resolves today. Only the lab's gains one.
2. **« A test that reads every `{% include %}` and `{% import %}` » (§4).** A page names some of its includes by computing them, `mechanic.name ~ "/style.css"`, and a reader of the text cannot see those. The tests ask the two environments instead what they can load: a lab page can name `base/…` and nothing else of the core's folder, and a page of the core can name nothing of the lab.
3. **The word « base ».** The lab already calls its own part that is no mechanic « the base » (`mechanics/base.py`, CLAUDE.md). The folder is `base/`, as the design says; in comments and in CLAUDE.md the new thing is « the common base ». The owner's to rename if two bases are one too many.
4. **The eggs' three hues** are declared in the lab's `theme.css` and not in the mechanic's own sheet, and a test pins them there (`tests/lab/mechanics/eggs/test_night_section.py:182`). They stay: moving them is not this slice's work. So `:root` is the one selector both sheets hold.
5. **What §5.2 does not list** stays in the lab's `theme.css`: `.lede`, `.top`, `.scroll`, `.ic`, `.stack`. The second plan moves one when a page of the core needs it.
6. **The panel « in the page's own colour » (§3)** was taken for the Mythic+ pages. With one `.tipc` rule for every page it changes on the lab's pages too. The owner saw it on the lab's page of the preview and was not asked it by itself. It is Task 2, a commit of its own: if he keeps the lab's inverted panel, that task is dropped and the third plan restates the rule in the core's sheet.
7. **Two things §11 leaves to the owner are built as the preview drew them**, in Task 3, each in one line: the darker green and amber of the light theme (`#08801c`, `#9a6700`), and the lab's `exploratoire` badge left grey.
8. **« The lab's pages are the same outside their `<style>` and `<script>` » (§9).** After Task 1 that holds to the byte. After Task 3 each badge also carries its level's class, as §5.4 says.

## Global Constraints

- Every new Python file starts with two `# ABOUTME: ` lines. A stylesheet, a script and a template carry none, as today.
- No real player, guild or server name anywhere: in code, in tests, in commit messages, in the pull request. Test data uses `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` only.
- Code, comments, commit messages and CLAUDE.md are in English; the lab's pages stay in French. Lines are at most 100 characters; a stylesheet's lines are not held to it, as today.
- No page of the core changes: the five golden pages (`tests/adapters/render/golden/`, `tests/golden/analyze/`) are not written again in this slice. A diff in one of them is a defect.
- The lab's script does not change by one byte. It only shows, hides and places; it measures nothing (`tests/lab/page_rules.py:10`).
- `src/wowperf/adapters/render/base/` holds `base.css` and `tips.js` and nothing else.
- The core never imports the lab. The lab imports `BASE_DIR` from `wowperf.adapters.render.html`, as it already imports `CdnIcons` from `wowperf.adapters.render.icons`.
- `SCHEMA_VERSION` and every mechanic's `version` stay as they are: no table changes and no pull is judged another way.
- No live spend, no push, and nothing written under `lab-data/` or `out/lab/`: each waits for the owner's yes, given in the session. The real pages of Task 4 are written from a copy of the database, outside the repository.
- Never `--no-verify`. Stage files by name. A commit message is plain ASCII.
- `uv` is the only toolchain: `uv run pytest`, `uv run ruff check .`, `uv run mypy`.

## File structure

| File | Task | What it is after this plan |
| --- | --- | --- |
| `src/wowperf/adapters/render/base/base.css` | 1, 2, 3 | new: the palette, the theme switch, the reset, the headings, the card, the badge, the legend, the key-figure tiles, the bare table, the chip, a tooltip's host and its panel |
| `src/wowperf/adapters/render/base/tips.js` | 1 | the lab's `tips.js`, moved, not changed |
| `src/wowperf/adapters/render/html.py` | 1 | gains `BASE_DIR` |
| `src/wowperf/lab/pages/theme.css` | 1 | what only the lab draws: 95 lines of 135 |
| `src/wowperf/lab/pages/render.py` | 1 | its environment loads `base/…` from `BASE_DIR` |
| `src/wowperf/lab/pages/night.html.j2`, `boss.html.j2` | 1 | include `base/base.css` before `theme.css`, and `base/tips.js` |
| `src/wowperf/lab/pages/kit.html.j2` | 3 | `badge` writes its level's class |
| `.github/workflows/gate.yml` | 1 | the wheel check reads the new folder |
| `CLAUDE.md` | 1 | one paragraph on the common base |
| `tests/adapters/render/test_base.py` | 1 | new: what a page of the core can name |
| `tests/lab/test_kit.py` | 1, 2, 3 | follows the files; the loader; the panel; the badge |
| `tests/lab/test_opening_page.py` | 1, 3 | reads the palette in `base.css`; the badge |
| six more test files under `tests/lab/` | 3 | read a badge with its level's class |

---

### Task 1: Cut the common base out of the lab's theme

A refactoring: the lab's pages draw the same after it. Its tests exist and pass today; they are made to follow the files first.

**Files:**
- Create: `src/wowperf/adapters/render/base/base.css`, `tests/adapters/render/test_base.py`
- Move: `src/wowperf/lab/pages/tips.js` → `src/wowperf/adapters/render/base/tips.js`
- Modify: `src/wowperf/adapters/render/html.py:19`, `src/wowperf/lab/pages/theme.css`, `src/wowperf/lab/pages/render.py:6-36`, `src/wowperf/lab/pages/night.html.j2:13,224`, `src/wowperf/lab/pages/boss.html.j2:9,503`, `.github/workflows/gate.yml:66-70`, `CLAUDE.md`
- Test: `tests/lab/test_kit.py`, `tests/lab/test_opening_page.py:218-222`

**Interfaces:**
- Produces: `wowperf.adapters.render.html.BASE_DIR: Path`, the folder of the common base. The template names `base/base.css` and `base/tips.js`, in the lab's environment and in the core's.

- [ ] **Step 1: See the lab's tests pass, and keep two real pages as they are today**

Run: `uv run pytest tests/lab tests/test_boundaries.py -q`
Expected: `2054 passed`, in about six minutes.

Then copy the owner's database and its notes outside the repository, and write one night page and one boss page from the copy. `<scratch>` is any folder outside the repository; `<code>` is the report code of one of our nights, read from the names under `out/lab/`; `<encounter>` is the number after it in the same name.

```bash
mkdir -p <scratch>/lab-data-copy
cp lab-data/lab.duckdb <scratch>/lab-data-copy/lab.duckdb
cp -r lab-data/notes <scratch>/lab-data-copy/notes
uv run wowperf lab night <code> --data-dir <scratch>/lab-data-copy --out <scratch>/pages-before
uv run wowperf lab boss <encounter> --data-dir <scratch>/lab-data-copy --out <scratch>/pages-before
```

Expected: `page written to …` twice. These pages hold real names: they stay in `<scratch>`.

- [ ] **Step 2: Make the tests follow the files**

Create `tests/adapters/render/test_base.py`:

```python
# ABOUTME: The common base's folder as the core's pages reach it, and what they cannot reach.
# ABOUTME: The lab's templates stay out of the core's loader; the lab's tests hold its own side.

import pytest
from jinja2 import TemplateNotFound

from wowperf.adapters.render.html import BASE_DIR, TEMPLATE_DIR, _environment


def test_the_common_base_is_a_folder_of_the_core_s_templates_holding_two_files() -> None:
    assert BASE_DIR.parent == TEMPLATE_DIR
    assert {path.name for path in BASE_DIR.iterdir()} == {"base.css", "tips.js"}
    for name in ("base/base.css", "base/tips.js"):
        assert _environment().get_template(name)


@pytest.mark.parametrize("name", ["theme.css", "kit.html.j2", "deaths.css", "eggs/style.css"])
def test_a_page_of_the_core_can_name_nothing_of_the_lab(name: str) -> None:
    with pytest.raises(TemplateNotFound):
        _environment().get_template(name)
```

In `tests/lab/test_kit.py`, add two imports:

```python
import pytest
from jinja2 import TemplateNotFound

from tests.adapters.render.test_html_invariants import FORBIDDEN_IN_SCRIPT
from tests.lab.page_rules import MEASURING, assert_self_contained
from tests.lab.test_boss_model import LIVES, two_nights
from wowperf.adapters.render.html import BASE_DIR
```

Replace `styles()` (line 168) and `test_the_theme_loads_no_font` (line 198):

```python
def styles() -> list[tuple[str, str]]:
    """Every rule of the base, of the theme and of each mechanic's style, as its selector and
    its body, in the order a page includes them."""
    sheets = [
        BASE_DIR / "base.css",
        PAGES_DIR / "theme.css",
        *(m.pages / "style.css" for m in MECHANICS),
    ]
    text = "".join(sheet.read_text(encoding="utf-8") for sheet in sheets)
    return re.findall(r"([^{}]+)\{([^{}]*)\}", text)
```

```python
@pytest.mark.parametrize("sheet", [BASE_DIR / "base.css", PAGES_DIR / "theme.css"])
def test_neither_the_base_nor_the_theme_loads_a_font(sheet: Path) -> None:
    text = sheet.read_text(encoding="utf-8")
    assert "Figtree" not in text
    assert "url(" not in text
```

In the three tests that read a hue's declaration, read it in the palette. Each gains one line before `theme = …`, and its `--…:light-dark(…)` assertions say `in palette`; its `.k-…` and `.nt-…` assertions keep `in theme`:

```python
def test_the_classes_are_coloured_as_the_palette_validator_passed_them() -> None:
    palette = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert set(CLASS_COLOURS) == set(DeathClass)
    for death_class, (name, light, dark) in CLASS_COLOURS.items():
        assert f"{name}:light-dark({light},{dark})" in palette
        assert f".k-{death_class.value}{{background:var({name})}}" in theme
```

```python
    palette = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert "--n1:light-dark(#ee7fac,#e24d8b)" in palette
    assert "--n2:light-dark(#008a17,#0aac23)" in palette
    for tone, colour in (("latest", "--n1"), ("previous", "--n2"), ("older", "--ink2")):
        assert f".nt-{tone}{{--c:var({colour})}}" in theme
```

```python
    palette = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert "--kr:light-dark(#257de0,#338ced)" in palette
    assert "--kr2:light-dark(#84b9f3,#1757ac)" in palette
    for tone, colour in (("kills", "--kr"), ("fastest", "--kr2")):
        assert f".nt-{tone}{{--c:var({colour})}}" in theme
```

In `test_the_script_only_shows_hides_and_places` and in `test_a_tooltip_too_big_for_its_side_of_the_pointer_slides_back_into_the_window`, the script is read where it now is:

```python
    script = (BASE_DIR / "tips.js").read_text(encoding="utf-8")
```

Replace everything from `test_a_tooltip_keeps_its_width_beside_the_window_s_edge` to `test_every_page_file_ships_beside_the_renderer`, both included (lines 394 to 413), by:

```python
def test_a_tooltip_keeps_its_width_beside_the_window_s_edge() -> None:
    """A fixed box left to itself shrinks to the room on its right: at the right edge, a column
    one word wide and taller than the window."""
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    [tip] = re.findall(r"^\.tipc\{(.*?)\}", base, flags=re.M)

    assert {"width:max-content", "max-width:300px"} <= set(tip.split(";"))


def test_a_rule_is_in_the_base_or_in_the_theme_and_never_in_both() -> None:
    """But for `:root`: the theme declares there the hues only the lab draws with."""

    def selectors(sheet: Path) -> set[str]:
        text = re.sub(r"@media[^{]*\{", "", sheet.read_text(encoding="utf-8"))
        return {selector.strip() for selector, _ in re.findall(r"([^{}]+)\{([^{}]*)\}", text)}

    assert selectors(BASE_DIR / "base.css") & selectors(PAGES_DIR / "theme.css") == {":root"}


@pytest.mark.parametrize("page", ["night.html.j2", "boss.html.j2"])
def test_a_page_s_style_starts_with_the_base_then_the_theme(page: str) -> None:
    """A later sheet may restate a rule of the base, and the later one must be the one kept."""
    source = (PAGES_DIR / page).read_text(encoding="utf-8")
    style = source[source.index("<style>"):source.index("</style>")]

    assert re.findall(r'{% include "([^"]+)" %}', style)[:2] == ["base/base.css", "theme.css"]


def test_no_mechanic_is_named_as_the_base_s_folder() -> None:
    """A mechanic's templates are named after it, `eggs/style.css`, and its folder is asked
    first: one named `base` would hide the stylesheet every page starts with."""
    assert "base" not in {mechanic.name for mechanic in MECHANICS}


def test_a_page_built_from_the_kit_keeps_every_rule() -> None:
    page = environment().from_string(
        '<!DOCTYPE html><html lang="fr"><head><style>{% include "base/base.css" %}'
        '{% include "theme.css" %}</style></head>'
        '<body><div id="x"></div><script>{% include "base/tips.js" %}</script></body></html>'
    ).render()
    assert_self_contained(page)


def test_every_page_file_ships_beside_the_renderer() -> None:
    names = {path.name for path in Path(PAGES_DIR).iterdir()}
    assert {"theme.css", "kit.html.j2"} <= names


@pytest.mark.parametrize(
    "name",
    [
        "report.css.j2",
        "report.js.j2",
        "_macros.html.j2",
        "base/../report.css.j2",
        "tips.js",
        "base.css",
    ],
)
def test_a_lab_page_can_name_the_base_and_nothing_else_of_the_core(name: str) -> None:
    """The base is the one folder the two stacks share, and it is named in full: a page of
    the lab that included a template of the core would tie the two together unseen, since
    the import boundaries read Python only."""
    lab = environment()

    assert lab.get_template("base/base.css") and lab.get_template("base/tips.js")
    with pytest.raises(TemplateNotFound):
        lab.get_template(name)
```

In `tests/lab/test_opening_page.py`, add the import after the one of `tests.lab.test_night_page`:

```python
from wowperf.adapters.render.html import BASE_DIR
```

and in `test_each_verdict_has_a_colour_and_a_shape_of_its_own` read the two hues in the palette:

```python
    palette = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    opening = (PAGES_DIR / "opening.css").read_text(encoding="utf-8")
    contacts = (PAGES_DIR / "contacts.css").read_text(encoding="utf-8")

    assert "--good:#0aac23" in palette and "--bad:#dc3c3d" in palette
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/adapters/render/test_base.py tests/lab/test_kit.py tests/lab/test_opening_page.py -q`
Expected: three errors at collection, `ImportError: cannot import name 'BASE_DIR' from 'wowperf.adapters.render.html'`.

- [ ] **Step 4: Name the folder, and write `base.css`**

In `src/wowperf/adapters/render/html.py`, after `TEMPLATE_DIR`:

```python
TEMPLATE_DIR = Path(__file__).parent
# The stylesheet and the tooltip script every page of the repository includes, the lab's too.
BASE_DIR = TEMPLATE_DIR / "base"
```

Create `src/wowperf/adapters/render/base/base.css` with exactly these 41 lines. Each is a line of the lab's `theme.css`, not changed by a character; the last is the common half of its narrow-screen rule.

```css
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#121417);--panel:light-dark(#f6f7f9,#1a1d21);--ink:light-dark(#15181d,#eceef1);--ink2:light-dark(#5b6370,#a0a7b2);--line:light-dark(#e4e7ec,#2b3036);--bar:light-dark(#4a5260,#b8bec8);--k1:light-dark(#257de0,#4f97e8);--k2:light-dark(#f47230,#e76624);--k3:light-dark(#00b894,#00a888);--k4:light-dark(#f2a600,#d28e05);--k5:light-dark(#84b9f3,#1c63c0);--k7:light-dark(#6a4ce2,#9887ef);--good:#0aac23;--bad:#dc3c3d;--rule:light-dark(#cfd5de,#3a414a);--zebra:light-dark(#f4f6f9,#191d22)}
:root{--n1:light-dark(#ee7fac,#e24d8b);--n2:light-dark(#008a17,#0aac23);--kr:light-dark(#257de0,#338ced);--kr2:light-dark(#84b9f3,#1757ac)}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,"Segoe UI",sans-serif;overflow-x:clip}
a{color:inherit}
h1{font-weight:800;font-size:clamp(32px,4.4vw,50px);line-height:1.05;letter-spacing:-.02em;margin:0 0 10px}
h2{font-weight:800;font-size:clamp(24px,2.6vw,32px);line-height:1.1;letter-spacing:-.015em;margin:0 0 8px;text-wrap:balance}
h3{font-weight:700;font-size:18px;line-height:1.25;margin:0 0 6px}
p{margin:0 0 12px;max-width:72ch}
.sub,.note{color:var(--ink2)}
.note{font-size:14px}
.figs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.fig1{background:var(--bg);padding:12px 14px}
.fig1 b{display:block;font-size:28px;font-weight:800;line-height:1.1;white-space:nowrap}
.fig1>span{display:block;font-size:14px;line-height:1.3}
.fig1 small{display:block;font-size:13px;color:var(--ink2);margin-top:4px}
.card{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0 0 20px}
.badge{display:inline-block;font-size:13px;font-weight:600;color:var(--ink2);border:1px solid var(--line);border-radius:999px;padding:0 8px;margin-left:6px;vertical-align:2px;white-space:nowrap}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;color:var(--ink2);font-size:14px;margin:0 0 10px}
.sw{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:0}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:8px;border-top:1px solid var(--rule);vertical-align:middle}
th{color:var(--ink);font-weight:600;border-top:0;vertical-align:bottom;line-height:1.3}
th .badge{display:block;margin:2px 0 0;padding:0;border:0;font-size:12px;font-weight:400}
thead{border-bottom:2px solid var(--ink2)}
thead th[colspan]{text-align:center}
tbody tr:nth-child(even){background:var(--zebra)}
td.num,th.num{text-align:center;font-variant-numeric:tabular-nums}
td.num{white-space:nowrap}
.z{color:var(--ink2);opacity:.6}
.q{border-bottom:1px dotted var(--ink2);cursor:help}
.q:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
tbody tr[data-tip]:hover td{background:var(--line)}
.ch{display:inline-block;border:1px solid var(--rule);border-radius:6px;padding:1px 8px;margin:2px 2px 2px 0;font-size:13px;white-space:nowrap}
tfoot{border-top:2px solid var(--ink2);font-weight:700}
.tipc{position:fixed;left:0;top:0;pointer-events:none;z-index:9;background:var(--ink);color:var(--bg);font-size:13px;line-height:1.4;padding:8px 10px;border-radius:8px;width:max-content;max-width:300px}
.tipc[hidden]{display:none}
.tipc.foot{left:50%;top:auto;bottom:16px;transform:translateX(-50%)}
@media(max-width:600px){.figs{grid-template-columns:repeat(2,minmax(0,1fr))}.fig1 b{font-size:24px}table{font-size:13px}th,td{padding:6px 4px}}
```

- [ ] **Step 5: Take those lines out of `theme.css`, move the script, and include both**

In `src/wowperf/lab/pages/theme.css`, delete the forty lines `base.css` now holds: lines 1, 2, 4 to 8, 12 to 17, 20 to 28, 55 to 66, 68, 76, 77 and 79 to 81. Line 3, the eggs' hues, stays and becomes the file's first line. Replace line 133, the first of the two narrow-screen rules, by its lab half:

```css
@media(max-width:600px){.axis,.row{grid-template-columns:34px minmax(0,1fr) 84px;gap:6px}.row .r b{display:none}.kr{grid-template-columns:minmax(0,1fr) 32px}.kr>:first-child{grid-column:1/-1}.stack thead{display:none}.stack tr{display:grid;padding-block:8px;border-top:1px solid var(--line)}.stack td{display:block;border:0;padding:2px 0;text-align:right}.stack td::before{content:attr(data-l);color:var(--ink2);float:left;margin-right:12px;text-align:left}}
```

The file is then 95 lines long.

Move the script, with git so that its history follows:

```bash
git mv src/wowperf/lab/pages/tips.js src/wowperf/adapters/render/base/tips.js
```

In `src/wowperf/lab/pages/render.py`, import the folder and give the environment a third loader:

```python
from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, StrictUndefined

from wowperf.adapters.render.html import BASE_DIR
from wowperf.lab import mechanics
```

```python
    The base's templates are beside this file; each mechanic's are in its own folder and
    named after it, `eggs/night_section.html.j2`. The stylesheet and the tooltip script the
    core's pages share are in the core's folder and named `base/base.css` and `base/tips.js`:
    the one folder of the core a page of the lab can name.
    """
    own = {
        mechanic.name: FileSystemLoader(mechanic.pages) for mechanic in mechanics.MECHANICS
    }
    shared = {"base": FileSystemLoader(BASE_DIR)}
    made = Environment(
        loader=ChoiceLoader(
            [FileSystemLoader(PAGES_DIR), PrefixLoader(own), PrefixLoader(shared)]
        ),
```

In `src/wowperf/lab/pages/night.html.j2` (line 13) and `boss.html.j2` (line 9), the style opens on the base:

```jinja
<style>
{% include "base/base.css" %}
{% include "theme.css" %}
```

and in both (lines 224 and 503) the script is read from the base:

```jinja
<script>
{% include "base/tips.js" %}
```

- [ ] **Step 6: Check that the cut lost nothing**

Save this as `<scratch>/check_split.py`. It is run once and not committed: it compares the sheet as the last commit holds it with the two files of the working tree, so it only says something before Step 9.

```python
# Every rule of the lab's theme.css before the cut is in base.css or in theme.css after it.
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

root = Path(sys.argv[1])
git = sys.argv[2]
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")


def rules(text: str) -> Counter[tuple[str, str]]:
    """Each rule as its selector and its body; a media query's rules carry its condition."""
    found: Counter[tuple[str, str]] = Counter()
    for line in text.splitlines():
        scope = ""
        if line.startswith("@media"):
            scope, line = line[: line.index("{")] + " ", line[line.index("{") + 1 : -1]
        for selector, body in RULE.findall(line):
            found[(scope + selector.strip(), body)] += 1
    return found


before = rules(
    subprocess.run(
        [git, "-C", str(root), "show", "HEAD:src/wowperf/lab/pages/theme.css"],
        capture_output=True, check=True, encoding="utf-8",
    ).stdout
)
base = rules((root / "src/wowperf/adapters/render/base/base.css").read_text(encoding="utf-8"))
theme = rules((root / "src/wowperf/lab/pages/theme.css").read_text(encoding="utf-8"))
after = base + theme

print(sum(before.values()), "rules before;", sum(base.values()), "in base.css,",
      sum(theme.values()), "in theme.css")
print("in both files:", sorted(set(base) & set(theme)))
print("gone:")
for selector, body in sorted(before - after):
    print("  ", selector, "{", body, "}")
print("added:")
for selector, body in sorted(after - before):
    print("  ", selector, "{", body, "}")
```

Run, giving it the repository and the path of the `git` program:

```bash
uv run python <scratch>/check_split.py . "C:/Program Files/Git/mingw64/bin/git.exe"
```

Expected, to the line:

```
155 rules before; 44 in base.css, 111 in theme.css
in both files: []
gone:
added:
```

A rule under `gone:` or `added:` is a line cut wrong: fix the two files, not the script.

- [ ] **Step 7: Have the gate read the new folder, and say in CLAUDE.md where the base is**

In `.github/workflows/gate.yml`, the wheel check lists the folders whose files it looks for; a folder left out is packaged and never checked:

```yaml
          for render in (
              pathlib.Path('src/wowperf/adapters/render'),
              pathlib.Path('src/wowperf/adapters/render/base'),
              pathlib.Path('src/wowperf/lab/pages'),
              *mechanics,
          ):
```

In `CLAUDE.md`, under « The lab component », after the paragraph that begins « The core never imports the lab. », add:

```markdown
The lab's pages start from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
the palette and the parts any page draws, and `tips.js`, the tooltip engine. It is the one folder
of the core a template of the lab can name, as `base/…`, and it holds those two files only;
`tests/lab/test_kit.py` and `tests/adapters/render/test_base.py` hold both. What only the lab draws
stays in its own `theme.css`. The core's pages take the base in the next slices of
`docs/plans/2026-12-25-common-page-base-design.md`.
```

- [ ] **Step 8: Run the tests, the lint, the types and the wheel check**

Run: `uv run pytest tests/adapters/render/test_base.py tests/lab tests/test_boundaries.py -q`
Expected: `2070 passed`: the 2054 of Step 1 and sixteen new ones. No test of the lab reads a badge differently yet: its markup has not changed.

Run: `uv run ruff check .` — expected `All checks passed!`
Run: `uv run mypy` — expected `Success: no issues found`

Run the gate's own check, copied from `.github/workflows/gate.yml:57-79`:

```bash
uv build --wheel --out-dir dist
```

then the `uv run python -c "…"` of the same step, as the workflow file now has it. Expected: `dist/… carries all 53 template files`, one more than the 52 of today: `base.css` is new, and `tips.js` is counted in its new folder. Take the base's line out of the list and the check still passes, on 51 files: that is why the line is there.

- [ ] **Step 9: Commit**

```bash
git add src/wowperf/adapters/render/base/base.css src/wowperf/adapters/render/base/tips.js src/wowperf/adapters/render/html.py src/wowperf/lab/pages/theme.css src/wowperf/lab/pages/render.py src/wowperf/lab/pages/night.html.j2 src/wowperf/lab/pages/boss.html.j2 .github/workflows/gate.yml CLAUDE.md tests/adapters/render/test_base.py tests/lab/test_kit.py tests/lab/test_opening_page.py
git commit -F <scratch>/commit-1.txt
```

with, in `<scratch>/commit-1.txt`:

```
Cut the stylesheet and the tooltip script every page will share out of the lab

The core's pages are to take the lab's look and its tooltip engine. Both
were files of the lab, which the core may not read. They move to a folder
of the core's templates that the lab's page environment loads under one
prefix, so that the lab reads from the core as it already does for the
icons, and the core reads nothing of the lab.

The lab's pages draw the same: every rule of its theme is in one of the
two sheets, none in both, and the script is not changed.
```

---

### Task 2: A tooltip's panel in the page's own colour

**Files:**
- Modify: `src/wowperf/adapters/render/base/base.css:38`
- Test: `tests/lab/test_kit.py`

**Interfaces:**
- Consumes: `BASE_DIR` (Task 1).

- [ ] **Step 1: Write the failing test**

In `tests/lab/test_kit.py`, after `test_a_tooltip_keeps_its_width_beside_the_window_s_edge`:

```python
def test_a_tooltip_is_a_panel_of_the_page_s_colour_with_a_border_and_a_shadow() -> None:
    """Not the page's colours inverted: the panel the owner took on 2026-12-25, for every
    page (design `2026-12-25-common-page-base-design.md` section 3)."""
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    [tip] = re.findall(r"^\.tipc\{(.*?)\}", base, flags=re.M)

    assert {
        "background:var(--panel)",
        "color:var(--ink)",
        "border:1px solid var(--rule)",
        "box-shadow:0 6px 20px rgba(0,0,0,.45)",
    } <= set(tip.split(";"))
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/lab/test_kit.py -q -k panel_of_the_page`
Expected: FAIL, the set on the left is not within the rule's declarations.

- [ ] **Step 3: Draw the panel**

In `src/wowperf/adapters/render/base/base.css`, in the `.tipc` rule, replace `background:var(--ink);color:var(--bg);` by:

```css
background:var(--panel);color:var(--ink);border:1px solid var(--rule);box-shadow:0 6px 20px rgba(0,0,0,.45);
```

The line is then:

```css
.tipc{position:fixed;left:0;top:0;pointer-events:none;z-index:9;background:var(--panel);color:var(--ink);border:1px solid var(--rule);box-shadow:0 6px 20px rgba(0,0,0,.45);font-size:13px;line-height:1.4;padding:8px 10px;border-radius:8px;width:max-content;max-width:300px}
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/lab/test_kit.py -q`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/adapters/render/base/base.css tests/lab/test_kit.py
git commit -F <scratch>/commit-2.txt
```

```
Draw a tooltip's panel in the page's own colour, with a border and a shadow

The owner took this panel for the Mythic+ pages, in place of the lab's,
which inverts the page's colours. One rule now draws the panel of every
page, so the lab's pages take it too.
```

---

### Task 3: A badge in the colour of its level

**Files:**
- Modify: `src/wowperf/lab/pages/kit.html.j2:3`, `src/wowperf/adapters/render/base/base.css:20`
- Test: `tests/lab/test_kit.py`, `tests/lab/test_night_page.py`, `tests/lab/test_boss_page.py`, `tests/lab/test_contacts_page.py`, `tests/lab/test_deaths_page.py`, `tests/lab/test_opening_page.py`, `tests/lab/mechanics/eggs/test_night_section.py`, `tests/lab/mechanics/eggs/test_boss_section.py`

**Interfaces:**
- Consumes: `styles()` of `tests/lab/test_kit.py` as Task 1 left it.
- Produces: a badge's markup, `<span class="badge badge-LEVEL">WORD</span>`, with LEVEL one of `measured`, `derived`, `inferred`, `exploratory`. The second plan gives the core's badges the same rules.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_kit.py`, three assertions name the level's class:

```python
def test_each_badge_names_its_confidence_in_french(badge: Badge, word: str) -> None:
    assert rendered("{{ kit.badge(b) }}", b=badge) == (
        f'<span class="badge badge-{badge.value}">{word}</span>'
    )
```

```python
def test_a_figure_carries_its_value_its_label_and_its_badge() -> None:
    html = rendered('{{ kit.figure(12, "pulls", "measured") }}')
    assert (
        '<div class="fig1"><b>12</b><span>pulls '
        '<span class="badge badge-measured">mesuré</span></span>'
    ) in html
```

and, as the last line of `test_a_spread_figure_states_the_median_and_the_range_or_one_pull_or_nothing`:

```python
    assert 'class="badge badge-measured"' in rendered(template, s=None)
```

After the panel's test of Task 2, add:

```python
def test_a_badge_is_a_pill_in_the_colour_of_its_level_and_an_exploratory_one_stays_grey() -> None:
    """The word and the outline take the level's colour, so a level is read without reading the
    word. Green and amber are too pale for a word on a white page: each has a darker one there."""
    found = {selector.strip(): body for selector, body in styles()}

    assert "color:var(--ink2);border:1px solid var(--line);border-radius:999px" in found[".badge"]
    assert found[".badge-measured"] == (
        "color:light-dark(#08801c,var(--good));border-color:currentColor"
    )
    assert found[".badge-derived"] == "color:var(--k1);border-color:currentColor"
    assert found[".badge-inferred"] == (
        "color:light-dark(#9a6700,var(--k4));border-color:currentColor"
    )
    assert ".badge-exploratory" not in found
```

The lab's other tests find a badge by its markup. Apply this table; « times » is how often the text on the left occurs in the file, and every occurrence is replaced. Apply a file's rows from top to bottom: an earlier row takes the occurrences a later one would also match.

| File | Replace | By | Times |
| --- | --- | --- | --- |
| `tests/lab/test_boss_page.py` | `'class="badge"'` | `'class="badge '` | 7 |
| | `<span class="badge">` | `<span class="badge badge-[a-z]+">` | 2 |
| `tests/lab/test_night_page.py` | `'class="badge"'` | `'class="badge '` | 3 |
| | `<span class="badge">dérivé` | `<span class="badge badge-derived">dérivé` | 1 |
| | `<span class="badge">` | `<span class="badge badge-[a-z]+">` | 1 |
| | `<span class="badge"'` | `<span class="badge '` | 1 |
| `tests/lab/test_contacts_page.py` | `'<span class="badge">' in` | `'<span class="badge badge-derived">' in` | 2 |
| | `<span class="badge">` | `<span class="badge badge-[a-z]+">` | 1 |
| `tests/lab/test_deaths_page.py` | `class="badge">` | `class="badge badge-[a-z]+">` | 1 |
| `tests/lab/test_opening_page.py` | `<span class="badge">` | `<span class="badge badge-[a-z]+">` | 1 |
| `tests/lab/mechanics/eggs/test_boss_section.py` | `'class="badge"'` | `'class="badge '` | 1 |
| | `<span class="badge">` | `<span class="badge badge-[a-z]+">` | 2 |
| `tests/lab/mechanics/eggs/test_night_section.py` | `'class="badge"'` | `'class="badge '` | 1 |
| | `<span class="badge">dérivé` | `<span class="badge badge-derived">dérivé` | 2 |
| | `<span class="badge">mesuré` | `<span class="badge badge-measured">mesuré` | 1 |
| | `<span class="badge">` | `<span class="badge badge-[a-z]+">` | 2 |

The first row's replacement, `'class="badge '`, ends on a space inside the quotes: a test that asked whether a text holds a badge now asks whether it holds one with a level.

Five lines are then longer than a hundred characters. Wrap them so:

`tests/lab/mechanics/eggs/test_night_section.py`, in `test_each_badge_says_whether_its_figure_is_measured_or_derived`:

```python
    assert re.search(
        r'<p class="legend">.*<span class="badge badge-derived">dérivé</span></p>', html
    )
    [check] = re.findall(r'<p class="note">Contrôle : (.*?)</p>', html)
    assert re.fullmatch(
        r'\d+ éclosions lues <span class="badge badge-derived">dérivé</span>, en coquille ou au '
        r'sol, pour \d+ vipères arrivées <span class="badge badge-measured">mesuré</span> dans '
        r"la même phase avant la perte\.",
        check,
    ), check
```

`tests/lab/test_boss_page.py`, the last line of the helper that names a section's columns:

```python
    return [
        flat(re.sub(r'<span class="badge badge-[a-z]+">.*?</span>', "", header))
        for header in headers
    ]
```

`tests/lab/test_contacts_page.py`, the last line of `test_every_figure_of_the_section_carries_a_badge`:

```python
    badges = set(re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', html))
    assert badges == {"dérivé"} <= BADGES
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/lab/test_kit.py tests/lab/test_contacts_page.py tests/lab/test_deaths_page.py tests/lab/test_opening_page.py tests/lab/mechanics -q`
Expected: failures in every file named, each on a badge that is still `<span class="badge">`, and a `KeyError: '.badge-measured'` in the new test.

- [ ] **Step 3: Give the badge its level's class and its colour**

In `src/wowperf/lab/pages/kit.html.j2`, line 3:

```jinja
{% macro badge(confidence) %}<span class="badge badge-{{ confidence }}">{{ badge_word(confidence) }}</span>{% endmacro %}
```

In `src/wowperf/adapters/render/base/base.css`, after the `.badge` rule (line 20), three lines:

```css
.badge-measured{color:light-dark(#08801c,var(--good));border-color:currentColor}
.badge-derived{color:var(--k1);border-color:currentColor}
.badge-inferred{color:light-dark(#9a6700,var(--k4));border-color:currentColor}
```

No rule is written for `.badge-exploratory`: it keeps the grey of `.badge`. A badge in a table's header has no outline (`th .badge`, `border:0`), and takes the colour on its word alone.

- [ ] **Step 4: Run the lab's tests, the lint and the types**

Run: `uv run pytest tests/lab tests/adapters/render/test_base.py tests/test_boundaries.py -q`
Expected: `2072 passed`.

Run: `uv run ruff check .` — expected `All checks passed!`
Run: `uv run mypy` — expected `Success: no issues found`

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/lab/pages/kit.html.j2 src/wowperf/adapters/render/base/base.css tests/lab/test_kit.py tests/lab/test_night_page.py tests/lab/test_boss_page.py tests/lab/test_contacts_page.py tests/lab/test_deaths_page.py tests/lab/test_opening_page.py tests/lab/mechanics/eggs/test_night_section.py tests/lab/mechanics/eggs/test_boss_section.py
git commit -F <scratch>/commit-3.txt
```

```
Colour a badge by its level: measured, derived, inferred

The lab's badge was a grey pill for every level, and the owner could not
find one on a page. Shown the grey pill, the same pill in its level's
colour and the core's filled block, he took the coloured pill for every
page. A page of the lab holds hundreds of badges: the level is now read
without reading the word.

Green and amber are too pale for a word on a white page, so the light
theme has a darker one of each. An exploratory badge stays grey: a level
with no tested figure behind it should not be the one that draws the eye.
```

---

### Task 4: The real pages, compared and looked at

Nothing is committed here. The task ends on figures for the pull request and on what the owner is asked.

**Files:** none in the repository. `<scratch>/compare_pages.py`, run once.

- [ ] **Step 1: Run the whole offline suite**

Run: `uv run pytest -q`
Expected: `5683 passed, 29 deselected`, in about six minutes; the 29 are the end-to-end tests, which are not run. The five golden pages are not touched: `git diff --stat main -- tests/` names the test files of Tasks 1 to 3 and nothing under a `golden` folder.

- [ ] **Step 2: Write the same two pages with the new code**

```bash
uv run wowperf lab night <code> --data-dir <scratch>/lab-data-copy --out <scratch>/pages-after
uv run wowperf lab boss <encounter> --data-dir <scratch>/lab-data-copy --out <scratch>/pages-after
```

- [ ] **Step 3: Compare them with the pages of Task 1, step 1**

Save as `<scratch>/compare_pages.py`:

```python
# Two renders of one lab page differ only by their style and by the class each badge gained.
import re
import sys
from pathlib import Path

before_dir, after_dir = Path(sys.argv[1]), Path(sys.argv[2])
BLOCK = re.compile(r"<(style|script)\b[^>]*>.*?</\1>", flags=re.S)
LEVEL = re.compile(r'class="badge badge-(measured|derived|inferred|exploratory)"')


def body(html: str) -> str:
    return BLOCK.sub(r"<\1></\1>", html)


def script(html: str) -> str:
    return re.search(r"<script\b[^>]*>(.*?)</script>", html, flags=re.S).group(1)


for before in sorted(before_dir.glob("*.html")):
    old = before.read_text(encoding="utf-8")
    new = (after_dir / before.name).read_text(encoding="utf-8")
    levels = LEVEL.findall(new)
    print(before.name)
    print("  bytes:", len(old.encode()), "->", len(new.encode()))
    print("  same outside style, script and the badges' class:",
          body(old) == LEVEL.sub('class="badge"', body(new)))
    print("  script the same:", script(old) == script(new))
    print("  badges:", old.count('class="badge"'), "->",
          {level: levels.count(level) for level in sorted(set(levels))},
          "left bare:", new.count('class="badge"'))
    print("  hosts:", len(re.findall(r'data-tip="', new)), "panels:", new.count('class="tipc"'))
```

Run: `uv run python <scratch>/compare_pages.py <scratch>/pages-before <scratch>/pages-after`

Expected for each page: `same outside style, script and the badges' class: True`, `script the same: True`, `left bare: 0`, and as many badges after as before. On the night of 16 December the trial read 741 badges, 413 `derived`, 213 `inferred` and 115 `measured`, 5,334 hosts and 800 panels. A `False` is a defect of Tasks 1 to 3, not of the script.

- [ ] **Step 4: Look at the pages**

Serve `<scratch>/pages-after` over HTTP (`uv run python -m http.server 8799 --directory <scratch>/pages-after`; a page opened as a file is shown as a frozen copy by the app's browser) and open both pages. In the dark theme and in the light one, at 1280 pixels wide and at 375:

- the page looks as the page of `<scratch>/pages-before` does, but for the badges and the tooltips;
- a `mesuré` badge is green, a `dérivé` one blue, a `déduit` one amber, on a card's title and in a table's header; an `exploratoire` one, if the page has any, is grey;
- a tooltip opens on a spell's name, on a bar and on a mark of the timeline, inside the window, in the page's colour with a border; it closes on leaving and on Escape; the Tab key reaches a name and opens its tooltip at the foot of the window;
- the browser's console shows no error.

The theme follows the system. To see the other one without changing the system's, set `data-theme` on the root element from the browser's console: `document.documentElement.dataset.theme = "light"`.

Do this in a second browser too. The trial looked in one Chromium only.

- [ ] **Step 5: Time a hover, before and after**

On the night page of `<scratch>/pages-before`, then on the one of `<scratch>/pages-after`, served the same way and with the tab in front, paste this in the browser's console. It is a debugging aid and goes in no page:

```js
window.__hovers = [];
document.addEventListener("pointerover", function (event) {
  if (!event.target.closest || !event.target.closest("[data-tip]")) return;
  var start = performance.now();
  requestAnimationFrame(function () {
    requestAnimationFrame(function () {
      window.__hovers.push(Math.round(performance.now() - start));
    });
  });
}, true);
```

Move the pointer over the same ten names and bars of the section « Ce qui tue » on each page, then read `window.__hovers`. Expected: a dozen milliseconds a hover on both, as the trial read on its first three. A hover that takes a hundred milliseconds or more on one page and not on the other is a defect to trace before the pull request.

- [ ] **Step 6: Report**

In the pull request's description: the weight of each page before and after, its hosts and its panels, the result of Step 3, which browsers and widths were looked at, and what was not checked. Then ask the owner, each as its own question:

1. whether the lab's panel in the page's colour stays (Conflict 6);
2. whether the darker green and amber of the light theme are the ones (Conflict 7);
3. whether the real pages under `out/lab/` are written again, which is his yes to give.
