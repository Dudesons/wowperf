# The raid lab's readability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the lab's two pages readable without a manual: tables that fit and separate their rows, deaths that say how fast they came, one row per player for the defensives, and a tooltip on every spell, monster and column that needs one.

**Architecture:** Two pure modules turn what the database already holds into what the pages say: a death's class from its stored kind and a new view's time, and the one column each death takes in the defensives table. The boss's file gains `[glossary]`, a sentence per spell and per monster, and `spell_facts.py` adds what the log says. Macros of the page kit draw all of it, for both pages and for the mechanics' sections. No table changes, so nothing is loaded again.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-23-lab-readability-design.md`. The patches below apply to the commit that adds this plan.

**How this plan was checked:** every task was built first in a throwaway copy, one commit per task, and the code below is extracted from those commits. The tasks were then replayed one after the other on a fresh clone of this repository: each task's tests were seen to fail on the code before it, and lint, types and the lab's tests to pass on the code after it. 79 one-line defects were then made in turn. A test noticed 70 of them; five tests were added, one tightened and a guard that changed nothing removed, and the other nine are now noticed too. The six real pages were written from a copy of the owner's database, counted by Task 9's script, and read in a browser at 1,440, 1,024 and 375 pixels, in both themes. The end-to-end tests were changed but not run: they spend points and wait for the owner's yes.

## Conflicts found

Each is a place where the design and the code, or two parts of the design, disagree, or where the
design leaves a choice open. The plan picks one side and says why. Those marked † were corrected in
the design with this plan.

1. **« Tous déjà utilisés » (§5.1) vs its counts (§5.2).** † The rule says that each defensive was used,
   and over or recharging. The design's counts also took in deaths where one of them was only seen
   pressed, or not judged, and there the log does not say that it was over. The rule stands: such a
   death is in « On ne sait pas ». Between 1 and 5 deaths a night move from one column to the other,
   and no other column changes.
2. **A share of a life (§6.1) vs a hit worth thirty lives.** † Coiled Altar's Gravebound takes 3,463 %
   of a life. A share at or above 100 % reads « une vie entière ».
3. **« Whether it also hurts over time » (§6.1).** « Aussi » is true only beside a direct hit. Without a
   share to state, the tooltip says « Blesse sur la durée. ».
4. **« Used it in another pull » (§5.1) vs the deaths after a loss.** The table reads the deaths before
   each loss, so a defensive seen used only at a death after one is not known to be there. It is left
   out, like one never used.
5. **A burst with no time.** The view gives none when the hits of the last minute do not make up 70 %
   of a life. None of the 514 deaths of the base is in this case. Were there one, it would read
   « Indéterminé »: its class cannot be told, and is never guessed.
6. **The view `killing_abilities` loses its only reader.** The night page now counts from the deaths
   themselves, since a class needs each one's time. The view stays, with its tests: a session queries
   it, and nothing it says became false.
7. **Where a monster has its tooltip (§6.1).** On the boss page, in the headings of « Les adds » and in
   the damage tables. The night page names monsters only inside tooltips, which cannot hold another.
   Nor can the heading of a folded table, which is a button already.
8. **A column's tooltip vs its row's.** Some rows already have a tooltip and the keyboard's focus. A
   column repeated for each night takes the focus once, on the first night, so that the keyboard does
   not stop at the same sentence four times. The pointer opens it everywhere.
9. **No digit in a sentence (§6.3) vs a note's same rule.** One function decides for both,
   `figures.states_a_figure`, moved from `notes.py`.
10. **The day the sentences were reviewed (§6.3).** `verified` is the day the owner reads them, not the
    day they were written. The patches of Task 8 carry the day of this plan, and its Step 3 says when
    to change it.

## Global Constraints

- Every new code file starts with two `# ABOUTME: ` lines. A template (`.j2`) and a stylesheet carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, no server beyond those the fixtures already use, and no report code of another guild.
- No mocks except `httpx.MockTransport` (the lab fixture's `LabApi`).
- The lab's pages and the sentences are in French; code, comments, commit messages and developer-facing errors are in English.
- `src/wowperf/domain/` gains nothing: `death_kinds.py` keeps its kinds, and the core reads it too. DuckDB stays under `src/wowperf/lab/`. Only `mechanics/__init__.py` imports a mechanic's folder.
- `SCHEMA_VERSION` stays 8 and `Eggs.version` stays 1: no table changes, and no pull is judged another way.
- No figure, verdict or measure a page gives today changes, and the measures file does not either. `death.own_ready` keeps its rule (design §5.3).
- No figure on the page without its badge. No digit in a sentence, except in P1, P2 and on.
- The page's script does not change. A page keeps to `tests/lab/page_rules.py`: one host, for the icons alone.
- No live spend: nothing in this plan calls the API but the end-to-end tests, and those wait for the owner's yes (206.76 points at their last run). This plan adds no request to them.
- Never write under `lab-data/` before Task 9, and there only after the owner's yes. Never touch `lab-data/lab-schema7.duckdb` or `lab-data/lab-v6.duckdb`.
- Before any `uv` command: `export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8`.
- Commit with `/mingw64/bin/git add <paths>` by name and `/mingw64/bin/git commit -F <message file>`, the message written first with the Write tool to the session's scratchpad, plain ASCII, ending with a `Co-Authored-By:` line naming the model that did the work. Never `--no-verify`.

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

The lab's tests take about three minutes in one process. Run the parts at the same time, each in its
own background call, and read all of them:

```
uv run ruff check .
uv run mypy
uv run pytest tests/lab/test_lab_cli.py -q
uv run pytest tests/lab/test_[a-k]*.py tests/lab/test_level*.py -q
uv run pytest tests/lab/test_[m-z]*.py -q
uv run pytest tests/lab/mechanics -q
uv run pytest tests/test_boundaries.py tests/test_packaging.py tests/test_skills.py -q
```

Task 9 runs the whole suite.

## File map

| File | Tasks | Change | What it is for |
| --- | --- | --- | --- |
| `CLAUDE.md` | 9 | Modify | What the pages and a boss's file now hold. |
| `data/lab/bosses/coiled-altar.toml` | 8 | Modify | The raid lab's knowledge of The Coiled Altar: the raid's suicide at the call, its glossary. |
| `data/lab/bosses/ulatek.toml` | 8 | Modify | The raid lab's knowledge of Ula'tek: its eggs, their room and plan, and its glossary. |
| `src/wowperf/lab/boss.py` | 4, 7 | Modify | Reads one boss across our nights from the lab's views, and writes its page. |
| `src/wowperf/lab/boss_model.py` | 1, 4, 7 | Modify | The boss page's view model, and the pure builder that fills it from the lab's rows. |
| `src/wowperf/lab/boss_rules.py` | 6 | Modify | What the lab knows of each boss, from data/lab/bosses/: wipe call, sentences, mechanics. |
| `src/wowperf/lab/death_classes.py` | 2 | Create | How a death came, as the lab's pages say it: a deadly mechanic, one shot, or how fast. |
| `src/wowperf/lab/death_tools.py` | 5 | Create | What each player still had at their counted deaths: every death in one column, once. |
| `src/wowperf/lab/figures.py` | 1, 6 | Modify | How the lab's pages state a figure: a badge for its confidence, a median and a range. |
| `src/wowperf/lab/glossary.py` | 6 | Create | What a boss's spells and monsters do, one French sentence each, from its [glossary]. |
| `src/wowperf/lab/level.py` | 4 | Modify | Reads a night of ours as a point at a boss, and other guilds' kills chosen near it. |
| `src/wowperf/lab/mechanics/eggs/pages/boss_section.html.j2` | 1 | Modify | The eggs' section of the boss page, under the title the base draws: series by series. |
| `src/wowperf/lab/mechanics/eggs/pages/night_section.html.j2` | 1 | Modify | The eggs' section of the night page, under the title the base draws. |
| `src/wowperf/lab/mechanics/eggs/pages/night_tips.html.j2` | 1 | Modify | One tooltip per egg drawn on the night page's maps. |
| `src/wowperf/lab/mechanics/eggs/pages/style.css` | 1 | Modify | The eggs' styles, included after the theme's. |
| `src/wowperf/lab/night.py` | 3, 5, 7 | Modify | Reads one boss's night from the lab's views, for our side only, and picks the boss. |
| `src/wowperf/lab/night_model.py` | 3, 4, 5, 7 | Modify | The night page's view model, and the pure builder that fills it from the lab's rows. |
| `src/wowperf/lab/notes.py` | 6 | Modify | A night's note: the headline, the summary and the points to work on, from a TOML file. |
| `src/wowperf/lab/opening_model.py` | 7 | Modify | The night page's opening: what the note says, what it asked for, and what moves. |
| `src/wowperf/lab/pages/boss.html.j2` | 1, 4, 7 | Modify | The boss page. |
| `src/wowperf/lab/pages/kit.html.j2` | 1, 3, 4, 5, 7 | Modify | The lab's page kit, in French: badges, labels, figures, tooltips, marks and bars. |
| `src/wowperf/lab/pages/night.html.j2` | 1, 3, 5, 7 | Modify | The night page. |
| `src/wowperf/lab/pages/opening.html.j2` | 1, 7 | Modify | The night page's opening, under its header: what to work on, what was, and what moves. |
| `src/wowperf/lab/pages/render.py` | 1, 3 | Modify | The lab's page environment: Jinja over the base's and each mechanic's templates. |
| `src/wowperf/lab/pages/theme.css` | 1, 3, 4, 5, 7 | Modify | The pages' own styles: the tables, the classes' colours, the tooltips' marks. |
| `src/wowperf/lab/spell_facts.py` | 7 | Create | What a page's tooltips say of a spell and of a monster, over its pulls up to each loss. |
| `src/wowperf/lab/views.py` | 2 | Modify | The lab's tested views: the stored judgements counted and joined, never re-judged. |
| `tests/lab/…`, `tests/e2e/test_lab_e2e.py` | 1 to 8 | as each task lists | The tests |
| `docs/plans/2026-12-23-lab-readability-design.md` | 9 | Modify | Its outcome |

---

### Task 1: Tables that fit and that separate their rows

A column's badge goes under its name, which may wrap, so no table is wider than the page any more.
Figures are centred, every other row is shaded, a zero is dimmed and still written, and a column whose
name does not say everything has a tooltip. The two tables with four columns a night show the latest
four nights and say how many they leave out. The columns take the names of the design's §3, but for the
defensives', which change with their table in Task 5.

**Files:**
- Modify: `src/wowperf/lab/boss_model.py`, `src/wowperf/lab/figures.py`, `src/wowperf/lab/mechanics/eggs/pages/boss_section.html.j2`, `src/wowperf/lab/mechanics/eggs/pages/night_section.html.j2`, `src/wowperf/lab/mechanics/eggs/pages/night_tips.html.j2`, `src/wowperf/lab/mechanics/eggs/pages/style.css`, `src/wowperf/lab/pages/boss.html.j2`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/opening.html.j2`, `src/wowperf/lab/pages/render.py`, `src/wowperf/lab/pages/theme.css`
- Test: `tests/lab/mechanics/eggs/test_boss_section.py`, `tests/lab/mechanics/eggs/test_night_section.py`, `tests/lab/mechanics/test_plugged.py`, `tests/lab/test_boss_model.py`, `tests/lab/test_boss_page.py`, `tests/lab/test_figures.py`, `tests/lab/test_kit.py`, `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `figures.is_zero(figure: object) -> bool`, and in a template the test `is zero`
  - kit macros `ask(name, tip_id, stop=true)`, a name with a tooltip, `stop` giving it the keyboard's
      focus, and `value(figure, unit="")`, a figure dimmed when it is zero
  - `boss_model.WIDE_NIGHTS = 4`, `BossPage.wide_nights: tuple[Night, ...]`, `BossPage.left_out: int`
  - the theme's `--rule` and `--zebra`, and its classes `z` (a dimmed zero) and `q` (dots under a name)
  - the ids `tip-h-…` for a column's tooltip, `tip-oh-…` for one of the eggs' tables

- [ ] **Step 1: Write the tests**

Modify `tests/lab/mechanics/eggs/test_boss_section.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_boss_section.py
+++ b/tests/lab/mechanics/eggs/test_boss_section.py
@@ -102,7 +102,7 @@ def test_each_series_reads_its_carries_deliveries_losses_and_habit_night_by_nigh
     ] * 2
     assert cells[("Portés par pull", 0)] == ["4", "2"]
     assert cells[("Livrés", 1)] == ["75 %", "50 %"]
-    assert cells[("Perdus par pull, contact", 2)] == ["1,00", "0,00"]
+    assert cells[("Perdus par pull, contact", 2)] == ["1,00", '<span class="z">0,00</span>']
     assert cells[("Dans le quart habituel", 7)] == ["—", "—"]
     # The second night's series 2: three carries, one still in hand at the loss, so one
     # delivered of the two whose outcome was read.
@@ -144,8 +144,8 @@ def test_a_share_of_zero_reads_zero_and_not_a_dash() -> None:
 
     cells = {key: values for key, (_, values) in table(eggs_html(rows)).items()}
 
-    assert cells[("Livrés", 9)] == ["0 %", "—"]
-    assert cells[("Dans le quart habituel", 15)] == ["0 %", "—"]
+    assert cells[("Livrés", 9)] == ['<span class="z">0 %</span>', "—"]
+    assert cells[("Dans le quart habituel", 15)] == ['<span class="z">0 %</span>', "—"]
 
 
 def test_the_kills_of_our_level_say_why_they_hold_no_eggs() -> None:
````

Modify `tests/lab/mechanics/eggs/test_night_section.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_night_section.py
+++ b/tests/lab/mechanics/eggs/test_night_section.py
@@ -2,6 +2,7 @@
 # ABOUTME: the carriers and the cross-check, drawn under the page rules from the stored eggs.
 
 import re
+from html import unescape
 from pathlib import Path
 
 from tests.lab.fixture import CODE
@@ -106,13 +107,17 @@ def test_each_badge_says_whether_its_figure_is_measured_or_derived() -> None:
     """Design section 6.9: the carries, the pickups and the vipers' line are measured; the
     deliveries, the losses, the ground, the quarters and the habit are derived."""
     html = section(eggs_html())
-    headers = re.findall(r'<th[^>]*>([^<]*?) <span class="badge">([^<]*)</span></th>', html)
+    headers = re.findall(
+        r'<th[^>]*>(?:<span class="q"[^>]*>)?([^<]*?)(?:</span>)? '
+        r'<span class="badge">([^<]*)</span></th>',
+        html,
+    )
     derived = "dérivé"
     causes = ["contact", "vague", "venin", "mort du porteur", "inconnue"]
 
     assert headers == [
         ("Portés", "mesuré"), ("Livrés", derived), ("Au sol", derived),
-        ("Hors quart", derived),
+        ("Pris hors du quart habituel", derived),
         *((cause, derived) for cause in causes),
         ("Prises par pull", derived),
         ("Prises, série 1", "mesuré"), ("Prises, série 2", "mesuré"),
@@ -129,6 +134,19 @@ def test_each_badge_says_whether_its_figure_is_measured_or_derived() -> None:
     ), check
 
 
+def test_a_column_s_tooltip_says_what_its_name_cannot() -> None:
+    html = eggs_html()
+
+    for column, said in (
+        ("carried", "encore en main à la perte"), ("delivered", "sans éclosion"),
+        ("ground", "qu'aucune coquille n'explique"), ("habit", "la plupart de ses prises"),
+        ("out", "hors du quart habituel de son porteur"),
+    ):
+        tip = re.search(rf'<div class="tipc" id="tip-oh-{column}"[^>]*>(.*?)</div>', html, re.S)
+        assert tip is not None, column
+        assert said in unescape(tip.group(1)), column
+
+
 def test_every_egg_mark_has_its_tooltip_and_a_keyboard_stop() -> None:
     html = eggs_html()
     marks = re.findall(r'<span class="em [^"]*"[^>]*>', html)
@@ -253,7 +271,7 @@ def test_an_egg_still_in_hand_at_the_loss_is_carried_but_in_no_outcome_column()
     html = section(eggs_html())
     table = html.split("</table>")[0]
     second = re.findall(r"<tr><td.*?</tr>", table, flags=re.S)[2]
-    cells = re.findall(r'<td class="num" data-l="([^"]*)">(\d+)</td>', second)
+    cells = re.findall(r'<td class="num" data-l="([^"]*)">(?:<span class="z">)?(\d+)', second)
 
     # Bríala's one egg is pull 2's series 2's third carry, beside one delivered and one lost
     # with its carrier.
@@ -320,7 +338,7 @@ def test_a_carrier_s_pickups_render_each_under_its_series() -> None:
     carriers = section(eggs_html()).split("</table>")[2]
 
     # Bríala, Emberkin then Stonewake, each with series 1 then series 2.
-    assert re.findall(r'data-l="Prises, série (\d)">(\d+)</td>', carriers) == [
+    assert re.findall(r'data-l="Prises, série (\d)">(?:<span class="z">)?(\d+)', carriers) == [
         ("1", "0"), ("2", "1"), ("1", "4"), ("2", "1"), ("1", "2"), ("2", "1")
     ]
 
````

Modify `tests/lab/mechanics/test_plugged.py`:

````diff
--- a/tests/lab/mechanics/test_plugged.py
+++ b/tests/lab/mechanics/test_plugged.py
@@ -218,7 +218,7 @@ def test_each_page_draws_both_mechanics_in_the_list_s_order_and_keeps_its_rules(
 
     for html in (by_night, by_boss, other):
         assert_self_contained(html)
-        assert "#marques li" in html and "#oeufs th.num" in html
+        assert "#marques li" in html and "#oeufs figcaption" in html
         assert "Cette section est incomplète" not in html
     for html, after in ((by_night, 'id="methode"'), (by_boss, 'id="niveau"')):
         assert ENGLISH.findall(visible_text(html)) == []
````

Modify `tests/lab/test_boss_model.py`:

````diff
--- a/tests/lab/test_boss_model.py
+++ b/tests/lab/test_boss_model.py
@@ -736,6 +736,48 @@ def test_a_night_a_player_did_not_play_states_nothing_for_them() -> None:
     assert (other.nights[1].per_pull, other.nights[1].deaths) == (None, 0)
 
 
+def five_nights(**changes: Any) -> BossRows:
+    """One lost pull a night over five nights, oldest first: `n1` to `n5`."""
+    values: dict[str, Any] = {
+        "nights": tuple(
+            night(f"n{day}", NIGHT_14 + (day - 1) * 86_400_000) for day in range(1, 6)
+        ),
+        "pulls": tuple(pull(f"n{day}", day, reach_ms=200_000) for day in range(1, 6)),
+    }
+    return boss_rows(**{**values, **changes})
+
+
+def test_the_widest_tables_show_the_four_latest_nights_and_count_the_others() -> None:
+    """Design `2026-12-23-lab-readability-design.md` section 3: at four columns a night, a
+    fifth night no longer fits."""
+    five, two = build_boss_page(five_nights()), build_boss_page(two_nights())
+
+    assert [night.report_code for night in five.wide_nights] == ["n2", "n3", "n4", "n5"]
+    assert five.left_out == 1
+    # Every other table and chart keeps them all.
+    assert len(five.nights) == len(five.heads) == len(five.wall.dots) == 5
+    assert (two.wide_nights, two.left_out) == (two.nights, 0)
+
+
+def test_a_player_of_none_of_the_four_latest_nights_has_no_row() -> None:
+    page = build_boss_page(five_nights(
+        players=(
+            played("n1", "Emberkin", 1), played("n1", "Stonewake", 1, role="tank"),
+            played("n5", "Stonewake", 1, role=None),
+        ),
+        deaths=(died("n1", 1, "Stonewake", 1, 30_000), died("n5", 5, "Stonewake", 1, 40_000)),
+    ))
+
+    [tanks] = page.roles
+    [stonewake] = tanks.players
+    # The role is still that of the latest night to give one, shown or not.
+    assert (tanks.role, stonewake.name) == ("tank", "Stonewake")
+    assert [(night.pulls, night.deaths) for night in stonewake.nights] == [
+        (None, 0), (None, 0), (None, 0), (1, 1),
+    ]
+    assert [night.tip_id for night in stonewake.nights] == [None, None, None, "tip-j1-n3"]
+
+
 # --- The adds
 
 RAWLINGS, WRETCHES = 900_001, 900_002
@@ -822,6 +864,25 @@ def test_a_wave_a_night_saw_none_of_before_its_losses_is_empty_and_has_no_toolti
     assert wretch.arrival == Spread(median="1:10", low="1:10", high="1:10", count=1)
 
 
+def test_a_wave_of_none_of_the_four_latest_nights_has_no_row_and_keeps_its_lanes() -> None:
+    page = build_boss_page(five_nights(adds=(
+        lived("n1", 1, 0, 40_000, 52_000, 1, KILLED),
+        lived("n1", 1, 1, 90_000, 95_000, 2, KILLED),
+        lived("n5", 5, 0, 41_000, 60_000, 1, KILLED),
+        lived("n1", 1, 0, 70_000, None, 1, ALIVE, actor_id=702, game_id=WRETCHES,
+              name="Blightscale Wretch"),
+    )))
+    rawlings, wretches = page.adds.types
+
+    assert [(line.wave, [cell.arrived for cell in line.cells]) for line in rawlings.waves] == [
+        (1, [0, 0, 0, 1]),
+    ]
+    assert rawlings.arrived == 3
+    assert len(rawlings.lanes) == len(wretches.lanes) == 5
+    # Seen on the oldest night alone: no wave to show, and its lane still says where it was.
+    assert (wretches.arrived, wretches.waves) == (1, ())
+
+
 def test_every_pull_has_a_lane_overlaps_take_tracks_and_a_loss_is_marked() -> None:
     page = build_boss_page(two_nights(adds=LIVES))
     lanes = page.adds.types[0].lanes
````

Modify `tests/lab/test_boss_page.py`:

````diff
--- a/tests/lab/test_boss_page.py
+++ b/tests/lab/test_boss_page.py
@@ -9,14 +9,20 @@ from pathlib import Path
 from tests.lab.page_rules import assert_self_contained
 from tests.lab.rows import actor, dealt, death, fight, life, player, put, reach
 from tests.lab.test_boss_model import (
+    ALIVE,
     DEALT,
+    KILLED,
     LIVES,
     SPENT,
     TARGETS,
+    WRETCHES,
     boss_rows,
     died,
+    five_nights,
+    lived,
     night,
     opening,
+    played,
     players_rows,
     pull,
     spent,
@@ -193,6 +199,36 @@ def test_every_hover_target_has_its_tooltip_and_every_tooltip_starts_hidden() ->
         assert html.count('class="tipc"') == len(tips)
 
 
+def test_a_fifth_night_leaves_the_two_widest_tables_and_no_other() -> None:
+    html = render_boss_page(build_boss_page(five_nights(
+        players=tuple(played(f"n{day}", "Emberkin", 1) for day in range(1, 6)),
+        deaths=tuple(died(f"n{day}", day, "Emberkin", 1, 30_000) for day in range(1, 6)),
+        adds=(
+            lived("n1", 1, 0, 40_000, 52_000, 1, KILLED),
+            lived("n5", 5, 0, 41_000, 60_000, 1, KILLED),
+            lived("n1", 1, 0, 70_000, None, 1, ALIVE, actor_id=702, game_id=WRETCHES,
+                  name="Blightscale Wretch"),
+        ),
+    )))
+    head = {
+        name: re.findall(r"<thead>(.*?)</thead>", html[html.index(f'id="{name}"'):], re.S)[0]
+        for name in ("joueurs", "add-0", "soirees", "capacites")
+    }
+    said = "les 4 dernières soirées ; 1 plus ancienne n'y est pas"
+
+    assert "14/12" not in head["joueurs"] and "14/12" not in head["add-0"]
+    assert "15/12" in head["joueurs"] and "15/12" in head["add-0"]
+    assert "14/12" in html[html.index('id="soirees"'):html.index('id="mur"')]
+    assert "14/12" in head["capacites"]
+    for name in ("joueurs", "adds"):
+        assert said in flat(html[html.index(f'id="{name}"'):].split("</section>")[0])
+    assert said not in flat(page_html())
+    # The Wretch came on the oldest night alone.
+    wretch = html[html.index('id="add-1"'):].split("</section>")[0]
+    assert "Aucune vague sur ces soirées." in flat(wretch)
+    assert "<thead>" not in wretch
+
+
 def test_every_mark_can_be_reached_from_the_keyboard() -> None:
     html = page_html()
     marks = re.findall(r'<span class="(?:nd|mp|kp) [^"]*"[^>]*>', html)
@@ -340,6 +376,31 @@ def tip_text(html: str, tip_id: str) -> str:
     return flat(tip.group(1))
 
 
+def column_names(html: str, section_id: str) -> list[str]:
+    """The name of each column of figures of a section, in order, its badge left out."""
+    part = html[html.index(f'id="{section_id}"'):].split("</section>")[0]
+    headers = re.findall(r'<th class="num">(.*?)</th>', part, flags=re.S)
+    return [flat(re.sub(r'<span class="badge">.*?</span>', "", header)) for header in headers]
+
+
+def test_a_player_s_columns_say_what_they_count_without_the_method() -> None:
+    html = page_html()
+
+    assert column_names(html, "joueurs")[:4] == [
+        "Pulls", "Morts par pull", "Fois mort en premier", "Défensif prêt, pas utilisé",
+    ]
+    assert "la première mort du pull" in tip_text(html, "tip-h-first")
+    assert "Suppose les temps de recharge" in tip_text(html, "tip-h-ready")
+
+
+def test_a_night_s_columns_that_need_a_rule_carry_it_in_a_tooltip() -> None:
+    html = page_html()
+
+    assert "la 4e mort d'un joueur" in tip_text(html, "tip-h-lost")
+    assert "abandonné avant sa perte" in tip_text(html, "tip-h-reset")
+    assert "dont la perte vient le plus tard" in tip_text(html, "tip-h-best")
+
+
 def test_each_add_type_states_its_waves_night_beside_night() -> None:
     html = page_html()
     text = flat(html)
@@ -350,8 +411,11 @@ def test_each_add_type_states_its_waves_night_beside_night() -> None:
         "et 1 après elle"
     ) in text
     assert "Blightscale Wretch · 1 arrivé avant la perte sur toutes les soirées dérivé" in text
-    # The life is that of the killed alone, and the header says so.
-    assert '<th class="num">Vie des tués <span class="badge">dérivé</span></th>' in html
+    # The time is that of the killed alone, and the header's tooltip says so.
+    assert column_names(html, "adds")[-4:] == [
+        "Arrivés par pull", "Tués avant la perte", "Moment d'arrivée", "Temps pour les tuer",
+    ]
+    assert "Sur les adds tués avant la perte" in tip_text(html, "tip-h-life")
     # The 16th's first wave: per pull, killed before the loss, arrival, life.
     assert (
         '<td class="num" tabindex="0" data-tip="tip-w0-1-n0">2,5</td>'
@@ -363,7 +427,7 @@ def test_each_add_type_states_its_waves_night_beside_night() -> None:
     assert tip_text(html, "tip-w0-1-n0") == (
         "Blightscale Rawling · vague 1 · 16/12 Arrivée sur 2 pulls sur 4 ; par pull : "
         "médiane 2,5, de 2 à 3 5 arrivés avant la perte, dont 80 % tués avant elle "
-        "Arrivée : médiane 0:41, de 0:40 à 0:43 Vie des tués : médiane 0:15, de 0:07 à 0:27"
+        "Arrivée : médiane 0:41, de 0:40 à 0:43 Temps pour les tuer : médiane 0:15, de 0:07 à 0:27"
     )
 
 
@@ -371,7 +435,7 @@ def test_the_second_night_s_wave_tooltip_names_that_night_and_that_wave() -> Non
     assert tip_text(page_html(), "tip-w0-2-n1") == (
         "Blightscale Rawling · vague 2 · 17/12 Arrivée sur 1 pull sur 3 ; par pull : 1 "
         "1 arrivé avant la perte, dont 100 % tué avant elle "
-        "Arrivée : 2:14 Vie des tués : 0:16"
+        "Arrivée : 2:14 Temps pour les tuer : 0:16"
     )
 
 
@@ -436,7 +500,7 @@ def test_each_player_s_share_of_an_add_type_reads_phase_by_phase_and_night_by_ni
         ["75 %", "—", "—", "—"],
         ["—", "—", "—", "—"],
         ["—", "—", "—", "—"],
-        ["40 %", "10 %", "0 %", "—"],
+        ["40 %", "10 %", '<span class="z">0 %</span>', "—"],
         ["—", "—", "—", "—"],
     ]
 
@@ -609,11 +673,12 @@ def test_each_add_type_s_waves_read_us_beside_the_kills() -> None:
     assert tip_text(html, "tip-vw0-1-n1") == (
         "Blightscale Rawling · vague 1 · Kills proches Arrivée sur 5 kills sur 5 ; par kill : "
         "médiane 2, de 2 à 3 11 arrivés avant la fin, dont 100 % tués avant elle "
-        "Arrivée : médiane 0:41, de 0:40 à 0:42 Vie des tués : médiane 0:14, de 0:10 à 0:18"
+        "Arrivée : médiane 0:41, de 0:40 à 0:42 Temps pour les tuer : médiane 0:14, de 0:10 à 0:18"
     )
     assert tip_text(html, "tip-vw0-1-n0") == (
         "Blightscale Rawling · vague 1 · Nous, 17/12 Arrivée sur 1 pull sur 3 ; par pull : 1 "
-        "1 arrivé avant la perte, dont 100 % tué avant elle Arrivée : 0:39 Vie des tués : 0:11"
+        "1 arrivé avant la perte, dont 100 % tué avant elle Arrivée : 0:39 "
+        "Temps pour les tuer : 0:11"
     )
 
 
@@ -624,7 +689,7 @@ def test_a_wave_our_pulls_never_reached_reads_a_dash_in_our_column() -> None:
         "<tr><td>3</td>"
         '<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>'
         '<td class="num" tabindex="0" data-tip="tip-vw0-3-n1">1</td>'
-        '<td class="num" data-tip="tip-vw0-3-n1">0 %</td>'
+        '<td class="num" data-tip="tip-vw0-3-n1"><span class="z">0 %</span></td>'
         '<td class="num" data-tip="tip-vw0-3-n1">5:00</td>'
         '<td class="num" data-tip="tip-vw0-3-n1">—</td>'
     ) in html
````

Modify `tests/lab/test_figures.py`:

````diff
--- a/tests/lab/test_figures.py
+++ b/tests/lab/test_figures.py
@@ -6,6 +6,7 @@ from wowperf.lab.figures import (
     Spread,
     clock,
     count_text,
+    is_zero,
     item_level_text,
     per_second_text,
     percent_text,
@@ -82,3 +83,8 @@ def test_the_unit_of_a_rate_is_chosen_from_the_figure_as_it_is_shown() -> None:
     assert [per_second_text(value) for value in (999, 999.6, 1_000, 999_999, 1_000_000)] == [
         "999", "1,0 k", "1,0 k", "1,00 M", "1,00 M",
     ]
+
+
+def test_a_figure_is_zero_when_it_reads_as_nothing_at_all() -> None:
+    assert all(is_zero(figure) for figure in (0, "0", "0,0", "0,00", "0,0 %"))
+    assert not any(is_zero(figure) for figure in (1, 10, "10", "0,41", "100 %", "0:00", "—"))
````

Modify `tests/lab/test_kit.py`:

````diff
--- a/tests/lab/test_kit.py
+++ b/tests/lab/test_kit.py
@@ -18,6 +18,7 @@ from wowperf.lab.boss_model import (
 )
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import Badge, Spread
+from wowperf.lab.mechanics import MECHANICS
 from wowperf.lab.nights import Night, Tone
 from wowperf.lab.pages.render import PAGES_DIR, environment
 from wowperf.lab.reach import Outcome
@@ -125,6 +126,59 @@ def test_a_bar_is_as_wide_as_its_share_of_the_largest() -> None:
     assert '<span class="v">3</span>' in html
 
 
+@pytest.mark.parametrize(
+    ("figure", "unit", "html"),
+    [
+        (0, "", '<span class="z">0</span>'),
+        ("0,00", "", '<span class="z">0,00</span>'),
+        (0, " %", '<span class="z">0 %</span>'),
+        (10, "", "10"),
+        ("0,41", "", "0,41"),
+        (100, " %", "100 %"),
+    ],
+)
+def test_a_figure_of_zero_is_dimmed_and_still_written(
+    figure: object, unit: str, html: str
+) -> None:
+    assert rendered("{{ kit.value(f, u) }}", f=figure, u=unit) == html
+
+
+def test_a_name_with_a_tooltip_is_marked_and_reached_from_the_keyboard() -> None:
+    assert rendered('{{ kit.ask("<Perdus>", "tip-h-lost") }}') == (
+        '<span class="q" tabindex="0" data-tip="tip-h-lost">&lt;Perdus&gt;</span>'
+    )
+
+
+def styles() -> list[tuple[str, str]]:
+    """Every rule of the theme and of each mechanic's style, as its selector and its body."""
+    sheets = [PAGES_DIR / "theme.css", *(m.pages / "style.css" for m in MECHANICS)]
+    text = "".join(sheet.read_text(encoding="utf-8") for sheet in sheets)
+    return re.findall(r"([^{}]+)\{([^{}]*)\}", text)
+
+
+def test_a_header_puts_its_badge_under_its_name_which_may_wrap() -> None:
+    """What made the pages' widest tables scroll sideways was a name and its badge on one line
+    that could not wrap (design `2026-12-23-lab-readability-design.md` section 3)."""
+    header = re.compile(r"\bth\b")
+    found = [(selector.strip(), body) for selector, body in styles()]
+
+    assert ("th .badge", "display:block;margin:2px 0 0;padding:0;border:0;font-size:12px;"
+            "font-weight:400") in found
+    assert not [s for s, body in found if header.search(s) and "white-space" in body]
+
+
+def test_figures_are_centred_text_is_not_and_every_row_is_told_from_the_next() -> None:
+    # A phone's rules come after a wide screen's, so the first body a selector has is the latter's.
+    found = {selector.strip(): body for selector, body in reversed(styles())}
+
+    assert found["td.num,th.num"] == "text-align:center;font-variant-numeric:tabular-nums"
+    assert "text-align:left" in found["th,td"]
+    assert "border-top:1px solid var(--rule)" in found["th,td"]
+    assert found["thead"] == "border-bottom:2px solid var(--ink2)"
+    assert found["tbody tr:nth-child(even)"] == "background:var(--zebra)"
+    assert found["tbody tr[data-tip]:hover td"] == "background:var(--line)"
+
+
 def test_the_theme_loads_no_font_and_colours_every_kind() -> None:
     theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
     assert "Figtree" not in theme
````

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -557,11 +557,11 @@ def test_boss_states_the_adds_and_our_damage_from_the_streams_it_loaded(
     assert "Aucun coup porté à un PNJ dans cette phase." in html
     assert "<tbody>\n</tbody>" not in html
     shares = (
-        '<td class="num">{0} %</td><td class="num">{0} %</td>'
+        '<td class="num">{0}</td><td class="num">{0}</td>'
         '<td class="num">—</td><td class="num">—</td></tr>'
     )
-    assert "<td>Emberkin</td>" + shares.format(58) in html
-    assert "<td>Stonewake</td>" + shares.format(0) in html
+    assert "<td>Emberkin</td>" + shares.format("58 %") in html
+    assert "<td>Stonewake</td>" + shares.format('<span class="z">0 %</span>') in html
     assert lab_api.calls == []
 
 
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/mechanics/eggs/test_boss_section.py \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/mechanics/test_plugged.py \
  tests/lab/test_boss_model.py \
  tests/lab/test_boss_page.py \
  tests/lab/test_figures.py \
  tests/lab/test_kit.py \
  tests/lab/test_lab_cli.py
```

Expected, as observed file by file:

- `tests/lab/mechanics/eggs/test_boss_section.py`: 2 failed, 10 passed, first with an assertion on what the page draws. Failing: `test_a_share_of_zero_reads_zero_and_not_a_dash`, `test_each_series_reads_its_carries_deliveries_losses_and_habit_night_by_night`
- `tests/lab/mechanics/eggs/test_night_section.py`: 2 failed, 26 passed, first with `AssertionError: assert [('Portés', '...dérivé'), ...] == [('Portés', '...dérivé'), ...]`. Failing: `test_a_column_s_tooltip_says_what_its_name_cannot`, `test_each_badge_says_whether_its_figure_is_measured_or_derived`
- `tests/lab/mechanics/test_plugged.py`: 1 failed, 8 passed, first with an assertion on what the page draws. Failing: `test_each_page_draws_both_mechanics_in_the_list_s_order_and_keeps_its_rules`
- `tests/lab/test_boss_model.py`: 3 failed, 55 passed, first with `AttributeError: 'BossPage' object has no attribute 'wide_nights'`. Failing: `test_a_player_of_none_of_the_four_latest_nights_has_no_row`, `test_a_wave_of_none_of_the_four_latest_nights_has_no_row_and_keeps_its_lanes`, `test_the_widest_tables_show_the_four_latest_nights_and_count_the_others`
- `tests/lab/test_boss_page.py`: 8 failed, 42 passed, first with an assertion on what the page draws. Failing: `test_a_fifth_night_leaves_the_two_widest_tables_and_no_other`, `test_a_night_s_columns_that_need_a_rule_carry_it_in_a_tooltip`, `test_a_player_s_columns_say_what_they_count_without_the_method`, `test_a_wave_our_pulls_never_reached_reads_a_dash_in_our_column`, `test_each_add_type_s_waves_read_us_beside_the_kills`, `test_each_add_type_states_its_waves_night_beside_night`, `test_each_player_s_share_of_an_add_type_reads_phase_by_phase_and_night_by_night`, `test_the_second_night_s_wave_tooltip_names_that_night_and_that_wave`
- `tests/lab/test_figures.py`: does not import, `ImportError: cannot import name 'is_zero' from 'wowperf.lab.figures'`
- `tests/lab/test_kit.py`: 9 failed, 58 passed, first with `jinja2.exceptions.UndefinedError: 'jinja2.environment.TemplateModule object' has no attribute 'value'`. Failing: `test_a_figure_of_zero_is_dimmed_and_still_written`, `test_a_header_puts_its_badge_under_its_name_which_may_wrap`, `test_a_name_with_a_tooltip_is_marked_and_reached_from_the_keyboard`, `test_figures_are_centred_text_is_not_and_every_row_is_told_from_the_next`
- `tests/lab/test_lab_cli.py`: 1 failed, 87 passed, first with an assertion on what the page draws. Failing: `test_boss_states_the_adds_and_our_damage_from_the_streams_it_loaded`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/boss_model.py`:

````diff
--- a/src/wowperf/lab/boss_model.py
+++ b/src/wowperf/lab/boss_model.py
@@ -332,6 +332,11 @@ def _head(group: _NightPulls) -> NightHead:
     )
 
 
+WIDE_NIGHTS = 4
+"""The nights the two tables of four columns a night show, the latest. A fifth would no longer
+fit on a 1,440 px screen (design `2026-12-23-lab-readability-design.md` section 3)."""
+
+
 class _Keyed(Protocol):
     """A row of one pull: the report and the fight it belongs to."""
 
@@ -1021,9 +1026,11 @@ def _roles(
     players: Sequence[PlayerPullsFacts],
     deaths: Sequence[CountedDeathFacts],
 ) -> tuple[RoleGroup, ...]:
-    """Every player by role, then by name. A player is a name and a server: one renamed or
-    moved is another player. The role is their latest night's known one."""
+    """Every player of the `WIDE_NIGHTS` latest nights by role, then by name, with a night's
+    figures for each of those nights. A player is a name and a server: one renamed or moved is
+    another player. The role is their latest known one, of every night."""
     codes = [group.night.report_code for group in groups]
+    shown = codes[-WIDE_NIGHTS:]
     ranks = {
         (pull.report_code, pull.fight_id): mark.rank
         for group in groups
@@ -1033,6 +1040,8 @@ def _roles(
     for member in _roster(codes, players):
         key = (member.name, member.server)
         own = [p for p in players if (p.name, p.server) == key]
+        if not any(p.report_code in shown for p in own):
+            continue
         nights = tuple(
             _player_night(
                 next((p for p in own if p.report_code == code), None),
@@ -1043,7 +1052,7 @@ def _roles(
                 ranks,
                 f"tip-j{member.place}-n{night_index}",
             )
-            for night_index, code in enumerate(codes)
+            for night_index, code in enumerate(shown)
         )
         line = PlayerLine(
             name=member.name,
@@ -1235,7 +1244,8 @@ def _lane(
 
 def _adds(groups: Sequence[_NightPulls], lives: Sequence[AddLifeFacts], axis_ms: int) -> Adds:
     """Every NPC type of which some add arrived before its pull's loss, the most arrivals
-    first, named as the latest night that names it does."""
+    first, named as the latest night that names it does. Its waves are those of the
+    `WIDE_NIGHTS` latest nights, and its lanes every pull's."""
     names = _latest_names(
         ((life.report_code, life.game_id, life.name) for life in lives),
         [group.night for group in groups],
@@ -1251,7 +1261,8 @@ def _adds(groups: Sequence[_NightPulls], lives: Sequence[AddLifeFacts], axis_ms:
         key=lambda game_id: (-arrived[game_id], names.get(game_id) or "", game_id),
     )
     shared = _shared([names.get(game_id) for game_id in shown])
-    columns = [_column(group.pulls) for group in groups]
+    columns = [_column(group.pulls) for group in groups[-WIDE_NIGHTS:]]
+    recent = frozenset(key for column in columns for key in column.keys)
     return Adds(
         types=tuple(
             AddType(
@@ -1260,7 +1271,7 @@ def _adds(groups: Sequence[_NightPulls], lives: Sequence[AddLifeFacts], axis_ms:
                 shares_name=shared[type_index],
                 arrived=arrived[game_id],
                 after_loss=len(by_type[game_id]) - arrived[game_id],
-                waves=_waves(columns, by_type[game_id], type_index),
+                waves=_waves(columns, _within(by_type[game_id], recent), type_index),
                 lanes=tuple(
                     _lane(night_index, pull, mark, by_type[game_id], type_index, axis_ms)
                     for night_index, group in enumerate(groups)
@@ -1924,10 +1935,15 @@ def _level(rows: BossRows, nights: Sequence[Night], types: Sequence[AddType]) ->
 
 
 class BossPage(Frozen):
+    """The page. `wide_nights` are the nights « Les joueurs » and « Les adds » show, the
+    latest, and `left_out` counts the others; everything else shows every one of `nights`."""
+
     encounter_id: int
     boss: str
     difficulty: int
     nights: tuple[Night, ...]
+    wide_nights: tuple[Night, ...]
+    left_out: int
     heads: tuple[NightHead, ...]
     pulls: int
     kills: int
@@ -1967,6 +1983,8 @@ def build_boss_page(rows: BossRows) -> BossPage:
         boss=rows.boss,
         difficulty=rows.difficulty,
         nights=nights,
+        wide_nights=nights[-WIDE_NIGHTS:],
+        left_out=len(nights[:-WIDE_NIGHTS]),
         heads=tuple(_head(group) for group in groups),
         pulls=sum(len(group.pulls) for group in groups),
         kills=sum(_count(group, Outcome.KILL) for group in groups),
````

Modify `src/wowperf/lab/figures.py`:

````diff
--- a/src/wowperf/lab/figures.py
+++ b/src/wowperf/lab/figures.py
@@ -83,6 +83,12 @@ def per_second_text(value: float) -> str:
     return f"{value:.0f}"
 
 
+def is_zero(figure: object) -> bool:
+    """Whether a figure reads as nothing at all, with its `%` or without: "0", "0,00", "0 %".
+    The pages dim it and still write it."""
+    return not str(figure).strip("0, %")
+
+
 def share(part: int | None, whole: int | None) -> int | None:
     """`part` as a whole percentage of `whole`, or None when either is missing."""
     if part is None or not whole:
````

Modify `src/wowperf/lab/mechanics/eggs/pages/boss_section.html.j2`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/pages/boss_section.html.j2
+++ b/src/wowperf/lab/mechanics/eggs/pages/boss_section.html.j2
@@ -9,12 +9,12 @@
 {% for series in section.view.series %}
 <tr class="rg"><th colspan="{{ 1 + page.nights|length }}">Série {{ series.series }}</th></tr>
 <tr><td data-l="Série">Portés par pull {{ kit.badge("measured") }}</td>{% for cell in series.carried %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if cell %}{{ kit.spread_text(cell) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
-<tr><td data-l="Série">Livrés {{ kit.badge("derived") }}</td>{% for value in series.delivered %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }} %{% else %}—{% endif %}</td>{% endfor %}</tr>
+<tr><td data-l="Série">Livrés {{ kit.badge("derived") }}</td>{% for value in series.delivered %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ kit.value(value, " %") }}{% else %}—{% endif %}</td>{% endfor %}</tr>
 {% for cause in section.view.causes %}
 {% set values = series.lost[loop.index0] %}
-<tr><td data-l="Série">Perdus par pull, {{ egg_kit.cause(cause) }} {{ kit.badge("derived") }}</td>{% for value in values %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }}{% else %}—{% endif %}</td>{% endfor %}</tr>
+<tr><td data-l="Série">Perdus par pull, {{ egg_kit.cause(cause) }} {{ kit.badge("derived") }}</td>{% for value in values %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ kit.value(value) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
 {% endfor %}
-<tr><td data-l="Série">Dans le quart habituel {{ kit.badge("derived") }}</td>{% for value in series.in_habit %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }} %{% else %}—{% endif %}</td>{% endfor %}</tr>
+<tr><td data-l="Série">Dans le quart habituel {{ kit.badge("derived") }}</td>{% for value in series.in_habit %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ kit.value(value, " %") }}{% else %}—{% endif %}</td>{% endfor %}</tr>
 {% endfor %}
 </tbody>
 </table>
````

Modify `src/wowperf/lab/mechanics/eggs/pages/night_section.html.j2`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/pages/night_section.html.j2
+++ b/src/wowperf/lab/mechanics/eggs/pages/night_section.html.j2
@@ -1,15 +1,15 @@
 {#- The eggs' section of the night page, under the title the base draws. -#}
 {% import "eggs/kit.html.j2" as egg_kit %}
 {% set eggs = section.view %}
-<p class="note">Chaque œuf de la première phase 1, pull par pull et série par série, jusqu'à la perte du pull. Porté : une coquille posée sur un joueur, finie avant la perte ou encore en main à la perte. Livré : la coquille retirée sans éclosion ni mort du porteur lue à sa fin. Perdu : une éclosion lue à la fin de la coquille, ou le porteur mort avec elle, par cause. Un œuf encore en main à la perte n'est ni livré ni perdu. Au sol : une éclosion qu'aucune coquille n'explique. Hors quart : une prise hors du quart habituel de son porteur.</p>
+<p class="note">Chaque œuf de la première phase 1, pull par pull et série par série, jusqu'à la perte du pull. Porté : une coquille posée sur un joueur, finie avant la perte ou encore en main à la perte. Livré : la coquille retirée sans éclosion ni mort du porteur lue à sa fin. Perdu : une éclosion lue à la fin de la coquille, ou le porteur mort avec elle, par cause. Un œuf encore en main à la perte n'est ni livré ni perdu. Au sol : une éclosion qu'aucune coquille n'explique.</p>
 {% if eggs.rows %}
 <div class="card scroll">
 <table class="stack">
-<thead><tr><th rowspan="2">Pull</th><th rowspan="2">Série</th><th rowspan="2" class="num">Portés {{ kit.badge("measured") }}</th><th rowspan="2" class="num">Livrés {{ kit.badge("derived") }}</th><th colspan="{{ eggs.causes|length }}">Perdus, par cause</th><th rowspan="2" class="num">Au sol {{ kit.badge("derived") }}</th><th rowspan="2" class="num">Hors quart {{ kit.badge("derived") }}</th></tr>
+<thead><tr><th rowspan="2">Pull</th><th rowspan="2">Série</th><th rowspan="2" class="num">{{ kit.ask("Portés", "tip-oh-carried") }} {{ kit.badge("measured") }}</th><th rowspan="2" class="num">{{ kit.ask("Livrés", "tip-oh-delivered") }} {{ kit.badge("derived") }}</th><th colspan="{{ eggs.causes|length }}">Perdus, par cause</th><th rowspan="2" class="num">{{ kit.ask("Au sol", "tip-oh-ground") }} {{ kit.badge("derived") }}</th><th rowspan="2" class="num">{{ kit.ask("Pris hors du quart habituel", "tip-oh-out") }} {{ kit.badge("derived") }}</th></tr>
 <tr>{% for cause in eggs.causes %}<th class="num">{{ egg_kit.cause(cause) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for row in eggs.rows %}
-<tr><td data-l="Pull"><a href="#{{ row.anchor }}">{{ row.attempt }}</a></td><td data-l="Série">{{ row.series }}</td><td class="num" data-l="Portés">{{ row.carried }}</td><td class="num" data-l="Livrés">{{ row.delivered }}</td>{% for count in row.lost %}<td class="num" data-l="Perdus, {{ egg_kit.cause(eggs.causes[loop.index0]) }}">{{ count }}</td>{% endfor %}<td class="num" data-l="Au sol">{{ row.ground }}</td><td class="num" data-l="Hors quart">{{ row.out_of_habit }}</td></tr>
+<tr><td data-l="Pull"><a href="#{{ row.anchor }}">{{ row.attempt }}</a></td><td data-l="Série">{{ row.series }}</td><td class="num" data-l="Portés">{{ kit.value(row.carried) }}</td><td class="num" data-l="Livrés">{{ kit.value(row.delivered) }}</td>{% for count in row.lost %}<td class="num" data-l="Perdus, {{ egg_kit.cause(eggs.causes[loop.index0]) }}">{{ kit.value(count) }}</td>{% endfor %}<td class="num" data-l="Au sol">{{ kit.value(row.ground) }}</td><td class="num" data-l="Pris hors du quart habituel">{{ kit.value(row.out_of_habit) }}</td></tr>
 {% endfor %}
 </tbody>
 </table>
@@ -41,10 +41,10 @@
 <h3>Les porteurs sur la soirée</h3>
 <div class="card scroll">
 <table class="stack">
-<thead><tr><th>Porteur</th>{% for number in eggs.series %}<th class="num">Prises, série {{ number }} {{ kit.badge("measured") }}</th>{% endfor %}<th>Quart habituel {{ kit.badge("derived") }}</th><th class="num">Dans ce quart {{ kit.badge("derived") }}</th>{% for cause in eggs.causes %}<th class="num">Perdus, {{ egg_kit.cause(cause) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
+<thead><tr><th>Porteur</th>{% for number in eggs.series %}<th class="num">Prises, série {{ number }} {{ kit.badge("measured") }}</th>{% endfor %}<th>{{ kit.ask("Quart habituel", "tip-oh-habit") }} {{ kit.badge("derived") }}</th><th class="num">Dans ce quart {{ kit.badge("derived") }}</th>{% for cause in eggs.causes %}<th class="num">Perdus, {{ egg_kit.cause(cause) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for row in eggs.carriers %}
-<tr><td data-l="Porteur">{{ row.carrier }}</td>{% for count in row.pickups %}<td class="num" data-l="Prises, série {{ eggs.series[loop.index0] }}">{{ count }}</td>{% endfor %}<td data-l="Quart habituel">{% if row.habit.state == "set" %}{{ row.habit.quarter }}{% elif row.habit.state == "tie" %}égalité{% else %}moins de {{ eggs.habit_min }} prises situées{% endif %}</td><td class="num" data-l="Dans ce quart">{% if row.in_habit is not none %}{{ row.in_habit }} %{% else %}—{% endif %}</td>{% for count in row.lost %}<td class="num" data-l="Perdus, {{ egg_kit.cause(eggs.causes[loop.index0]) }}">{{ count }}</td>{% endfor %}</tr>
+<tr><td data-l="Porteur">{{ row.carrier }}</td>{% for count in row.pickups %}<td class="num" data-l="Prises, série {{ eggs.series[loop.index0] }}">{{ kit.value(count) }}</td>{% endfor %}<td data-l="Quart habituel">{% if row.habit.state == "set" %}{{ row.habit.quarter }}{% elif row.habit.state == "tie" %}égalité{% else %}moins de {{ eggs.habit_min }} prises situées{% endif %}</td><td class="num" data-l="Dans ce quart">{% if row.in_habit is not none %}{{ kit.value(row.in_habit, " %") }}{% else %}—{% endif %}</td>{% for count in row.lost %}<td class="num" data-l="Perdus, {{ egg_kit.cause(eggs.causes[loop.index0]) }}">{{ kit.value(count) }}</td>{% endfor %}</tr>
 {% endfor %}
 </tbody>
 </table>
````

Modify `src/wowperf/lab/mechanics/eggs/pages/night_tips.html.j2`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/pages/night_tips.html.j2
+++ b/src/wowperf/lab/mechanics/eggs/pages/night_tips.html.j2
@@ -1,5 +1,12 @@
 {#- One tooltip per egg drawn on the night page's maps. -#}
 {% import "eggs/kit.html.j2" as egg_kit %}
+{% if section.view.rows %}
+{% call kit.tip("tip-oh-carried") %}Les coquilles posées sur un joueur, celles encore en main à la perte comprises.{% endcall %}
+{% call kit.tip("tip-oh-delivered") %}Les coquilles retirées avant la perte sans éclosion ni mort du porteur.{% endcall %}
+{% call kit.tip("tip-oh-ground") %}Les éclosions qu'aucune coquille n'explique : des œufs que personne ne portait.{% endcall %}
+{% call kit.tip("tip-oh-out") %}Les œufs pris hors du quart habituel de son porteur.{% endcall %}
+{% call kit.tip("tip-oh-habit") %}Le quart où le porteur a fait la plupart de ses prises de la soirée.{% endcall %}
+{% endif %}
 {% for map in section.view.maps %}
 {% for mark in map.marks %}
 {% call kit.tip(mark.tip_id) %}<b>{{ mark.carrier }}</b> · série {{ mark.series }}, pris à {{ mark.clock }}<br>Quart {{ mark.quarter }}{% if mark.also %}, sur la ligne avec {{ mark.also|join(", ") }}{% endif %}<br>{{ egg_kit.fate(mark) }}{% if mark.habit %}<br>Hors de son quart habituel, {{ mark.habit }}{% endif %}{% endcall %}
````

Modify `src/wowperf/lab/mechanics/eggs/pages/style.css`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/pages/style.css
+++ b/src/wowperf/lab/mechanics/eggs/pages/style.css
@@ -1,4 +1,4 @@
-#oeufs th.num{white-space:normal}
+#oeufs figcaption{font-weight:600}
 .eb{position:relative;aspect-ratio:1;border:1px solid var(--line);border-radius:6px;background:var(--bg)}
 .room{position:absolute;inset:0;width:100%;height:100%}
 .room polygon{fill:none;stroke:var(--ink2);stroke-width:.6}
````

Modify `src/wowperf/lab/pages/boss.html.j2`:

````diff
--- a/src/wowperf/lab/pages/boss.html.j2
+++ b/src/wowperf/lab/pages/boss.html.j2
@@ -33,10 +33,10 @@
 <p class="note">Une soirée est un de nos rapports, nommée par sa date ; la plus récente en magenta, la précédente en vert, les plus anciennes en gris. Un pull est perdu à la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, ou à l'appel du wipe sur un boss qui le lit ; un wipe qui n'y arrive pas est un reset.</p>
 <div class="card scroll">
 <table>
-<thead><tr><th>Soirée</th><th class="num">Pulls {{ kit.badge("measured") }}</th><th class="num">Perdus {{ kit.badge("derived") }}</th><th class="num">Resets {{ kit.badge("derived") }}</th><th class="num">Kills {{ kit.badge("measured") }}</th><th class="num">Moment de la perte {{ kit.badge("derived") }}</th><th>Meilleur pull perdu {{ kit.badge("derived") }}</th></tr></thead>
+<thead><tr><th>Soirée</th><th class="num">Pulls {{ kit.badge("measured") }}</th><th class="num">{{ kit.ask("Perdus", "tip-h-lost") }} {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Resets", "tip-h-reset") }} {{ kit.badge("derived") }}</th><th class="num">Kills {{ kit.badge("measured") }}</th><th class="num">Moment de la perte {{ kit.badge("derived") }}</th><th>{{ kit.ask("Meilleur pull perdu", "tip-h-best") }} {{ kit.badge("derived") }}</th></tr></thead>
 <tbody>
 {% for head in page.heads %}
-<tr><td><a href="{{ head.night.link }}">{{ kit.night_label(head.night) }}</a></td><td class="num">{{ head.pulls }}</td><td class="num">{{ head.lost }}</td><td class="num">{{ head.resets }}</td><td class="num">{{ head.kills }}</td><td class="num">{% if head.lost_at %}médiane {{ head.lost_at.median }}{% if head.lost_at.low != head.lost_at.high %}, de {{ head.lost_at.low }} à {{ head.lost_at.high }}{% endif %}{% else %}—{% endif %}</td><td>{% if head.best %}<a href="{{ head.best.link }}">pull {{ head.best.rank }}</a>, à {{ head.best.clock }}, {{ kit.phase_label(head.best.phase) }}{% else %}—{% endif %}</td></tr>
+<tr><td><a href="{{ head.night.link }}">{{ kit.night_label(head.night) }}</a></td><td class="num">{{ head.pulls }}</td><td class="num">{{ kit.value(head.lost) }}</td><td class="num">{{ kit.value(head.resets) }}</td><td class="num">{{ kit.value(head.kills) }}</td><td class="num">{% if head.lost_at %}médiane {{ head.lost_at.median }}{% if head.lost_at.low != head.lost_at.high %}, de {{ head.lost_at.low }} à {{ head.lost_at.high }}{% endif %}{% else %}—{% endif %}</td><td>{% if head.best %}<a href="{{ head.best.link }}">pull {{ head.best.rank }}</a>, à {{ head.best.clock }}, {{ kit.phase_label(head.best.phase) }}{% else %}—{% endif %}</td></tr>
 {% endfor %}
 </tbody>
 </table>
@@ -81,7 +81,7 @@
 <thead><tr><th>Soirée</th>{% for phase in page.wall.phases %}<th class="num">{{ kit.phase_label(phase) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for row in page.wall.phase_rows %}
-<tr><td>{{ kit.night_label(row.night) }}</td>{% for cell in row.cells %}<td class="num">{{ cell.lost }} ({{ cell.percent }} %){% if cell.moment %}<br><small class="note">médiane {{ cell.moment.median }}{% if cell.moment.low != cell.moment.high %}, de {{ cell.moment.low }} à {{ cell.moment.high }}{% endif %}</small>{% endif %}</td>{% endfor %}</tr>
+<tr><td>{{ kit.night_label(row.night) }}</td>{% for cell in row.cells %}<td class="num">{{ kit.value(cell.lost, " (" ~ cell.percent ~ " %)") }}{% if cell.moment %}<br><small class="note">médiane {{ cell.moment.median }}{% if cell.moment.low != cell.moment.high %}, de {{ cell.moment.low }} à {{ cell.moment.high }}{% endif %}</small>{% endif %}</td>{% endfor %}</tr>
 {% endfor %}
 </tbody>
 </table>
@@ -109,7 +109,7 @@
 <thead><tr><th>Capacité</th>{% for night in page.nights %}<th class="num">{{ kit.night_label(night) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for killer in page.killing.killers %}
-<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</td>{% for cell in killer.cells %}<td class="num"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ cell.percent }} %<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par pull</small>{% endif %}</td>{% endfor %}</tr>
+<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</td>{% for cell in killer.cells %}<td class="num"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }}<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par pull</small>{% endif %}</td>{% endfor %}</tr>
 {% else %}
 <tr><td colspan="{{ 1 + page.nights|length }}">Aucune mort comptée.</td></tr>
 {% endfor %}
@@ -121,21 +121,22 @@
 <section class="band" id="joueurs">
 <div class="wrap">
 <h2>Les joueurs</h2>
-<p class="note">Un joueur est un nom et un serveur : renommé ou transféré, il compte pour un autre. Son rôle est celui de sa dernière soirée qui le donne. Les joueurs sont rangés par rôle puis par nom, jamais classés. « — » : absent de la soirée.</p>
+{% macro left_out() %}{% if page.left_out %} Le tableau montre les {{ page.wide_nights|length }} dernières soirées ; {{ page.left_out }} plus ancienne{{ "s n'y sont pas" if page.left_out > 1 else " n'y est pas" }}.{% endif %}{% endmacro %}
+<p class="note">Un joueur est un nom et un serveur : renommé ou transféré, il compte pour un autre. Son rôle est celui de sa dernière soirée qui le donne. Les joueurs sont rangés par rôle puis par nom, jamais classés. « — » : absent de la soirée.{{ left_out() }}</p>
 <div class="card scroll">
 <table>
 <thead>
-<tr><th rowspan="2">Joueur</th>{% for night in page.nights %}<th colspan="4">{{ kit.night_label(night) }}</th>{% endfor %}</tr>
-<tr>{% for night in page.nights %}<th class="num">Pulls {{ kit.badge("measured") }}</th><th class="num">Morts par pull {{ kit.badge("derived") }}</th><th class="num">1res morts {{ kit.badge("derived") }}</th><th class="num">Défensif prêt {{ kit.badge("inferred") }}</th>{% endfor %}</tr>
+<tr><th rowspan="2">Joueur</th>{% for night in page.wide_nights %}<th colspan="4">{{ kit.night_label(night) }}</th>{% endfor %}</tr>
+<tr>{% for night in page.wide_nights %}<th class="num">Pulls {{ kit.badge("measured") }}</th><th class="num">Morts par pull {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Fois mort en premier", "tip-h-first", loop.first) }} {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Défensif prêt, pas utilisé", "tip-h-ready", loop.first) }} {{ kit.badge("inferred") }}</th>{% endfor %}</tr>
 </thead>
 <tbody>
 {% for group in page.roles %}
-<tr class="rg"><th colspan="{{ 1 + 4 * page.nights|length }}">{{ kit.role_label(group.role) }}</th></tr>
+<tr class="rg"><th colspan="{{ 1 + 4 * page.wide_nights|length }}">{{ kit.role_label(group.role) }}</th></tr>
 {% for player in group.players %}
-<tr><td>{{ player.name }}{% if player.shares_name %} <small class="note">({{ player.server or "serveur inconnu" }})</small>{% endif %}</td>{% for night in player.nights %}{% if night.pulls is none %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% else %}<td class="num">{{ night.pulls }}</td><td class="num"{% if night.tip_id %} tabindex="0" data-tip="{{ night.tip_id }}"{% endif %}>{{ night.per_pull }}</td><td class="num"{% if night.tip_id %} data-tip="{{ night.tip_id }}"{% endif %}>{{ night.first }}</td><td class="num"{% if night.tip_id %} data-tip="{{ night.tip_id }}"{% endif %}>{{ night.ready }}</td>{% endif %}{% endfor %}</tr>
+<tr><td>{{ player.name }}{% if player.shares_name %} <small class="note">({{ player.server or "serveur inconnu" }})</small>{% endif %}</td>{% for night in player.nights %}{% if night.pulls is none %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% else %}<td class="num">{{ night.pulls }}</td><td class="num"{% if night.tip_id %} tabindex="0" data-tip="{{ night.tip_id }}"{% endif %}>{{ kit.value(night.per_pull) }}</td><td class="num"{% if night.tip_id %} data-tip="{{ night.tip_id }}"{% endif %}>{{ kit.value(night.first) }}</td><td class="num"{% if night.tip_id %} data-tip="{{ night.tip_id }}"{% endif %}>{{ kit.value(night.ready) }}</td>{% endif %}{% endfor %}</tr>
 {% endfor %}
 {% else %}
-<tr><td colspan="{{ 1 + 4 * page.nights|length }}">Aucun joueur.</td></tr>
+<tr><td colspan="{{ 1 + 4 * page.wide_nights|length }}">Aucun joueur.</td></tr>
 {% endfor %}
 </tbody>
 </table>
@@ -145,21 +146,26 @@
 <section class="band alt" id="adds">
 <div class="wrap">
 <h2>Les adds</h2>
-<p class="note">Chaque PNJ que le journal ne marque pas comme boss, par type et par vague, compté jusqu'à la perte de son pull ; sur un kill et sur un reset, jusqu'à sa fin. Une vague s'ouvre après plus de {{ page.adds.wave_gap }} secondes sans arrivée de son type.</p>
+<p class="note">Chaque PNJ que le journal ne marque pas comme boss, par type et par vague, compté jusqu'à la perte de son pull ; sur un kill et sur un reset, jusqu'à sa fin. Une vague s'ouvre après plus de {{ page.adds.wave_gap }} secondes sans arrivée de son type.{{ left_out() }}</p>
+{% macro wave_heads(unit, stop, confidence) %}{% set shown = " " ~ kit.badge(confidence) if confidence else "" %}<th class="num">{{ kit.ask("Arrivés par " ~ unit, "tip-h-arrived", stop) }}{{ shown }}</th><th class="num">{{ kit.ask("Tués avant la " ~ ("perte" if unit == "pull" else "fin"), "tip-h-killed", stop) }}{{ shown }}</th><th class="num">{{ kit.ask("Moment d'arrivée", "tip-h-arrival", stop) }}{{ shown }}</th><th class="num">{{ kit.ask("Temps pour les tuer", "tip-h-life", stop) }}{{ shown }}</th>{% endmacro %}
 {% for kind in page.adds.types %}
 <div class="card scroll" id="add-{{ loop.index0 }}">
 <h3>{{ kit.add_label(kind) }} · {{ kind.arrived }} arrivé{{ "s" if kind.arrived > 1 else "" }} avant la perte sur toutes les soirées {{ kit.badge("derived") }}{% if kind.after_loss %} <small class="note">et {{ kind.after_loss }} après elle, hors du tableau</small>{% endif %}</h3>
+{% if kind.waves %}
 <table>
 <thead>
-<tr><th rowspan="2">Vague</th>{% for night in page.nights %}<th colspan="4">{{ kit.night_label(night) }}</th>{% endfor %}</tr>
-<tr>{% for night in page.nights %}<th class="num">Par pull {{ kit.badge("derived") }}</th><th class="num">Tués avant la perte {{ kit.badge("derived") }}</th><th class="num">Arrivée {{ kit.badge("derived") }}</th><th class="num">Vie des tués {{ kit.badge("derived") }}</th>{% endfor %}</tr>
+<tr><th rowspan="2">Vague</th>{% for night in page.wide_nights %}<th colspan="4">{{ kit.night_label(night) }}</th>{% endfor %}</tr>
+<tr>{% for night in page.wide_nights %}{{ wave_heads("pull", loop.first, "derived") }}{% endfor %}</tr>
 </thead>
 <tbody>
 {% for line in kind.waves %}
-<tr><td>{{ line.wave }}</td>{% for cell in line.cells %}{% if cell.tip_id %}<td class="num" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.per_pull.median }}</td><td class="num" data-tip="{{ cell.tip_id }}">{{ cell.killed }} %</td><td class="num" data-tip="{{ cell.tip_id }}">{{ cell.arrival.median }}</td><td class="num" data-tip="{{ cell.tip_id }}">{{ cell.life.median if cell.life else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
+<tr><td>{{ line.wave }}</td>{% for cell in line.cells %}{% if cell.tip_id %}<td class="num" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.per_pull.median }}</td><td class="num" data-tip="{{ cell.tip_id }}">{{ kit.value(cell.killed, " %") }}</td><td class="num" data-tip="{{ cell.tip_id }}">{{ cell.arrival.median }}</td><td class="num" data-tip="{{ cell.tip_id }}">{{ cell.life.median if cell.life else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
 {% endfor %}
 </tbody>
 </table>
+{% else %}
+<p class="note">Aucune vague sur ces soirées.</p>
+{% endif %}
 <details><summary>Chaque add, pull par pull {{ kit.badge("derived") }}</summary>
 <p class="note">Une ligne par pull, une barre par add, de son arrivée à sa mort, ou à la fin du pull quand le journal ne le voit pas mourir ; le trait plein marque la perte. Le détail d'une barre se lit au pointeur.</p>
 {{ kit.lane_chart(kind.lanes) }}
@@ -208,7 +214,7 @@
 {% for group in kind.groups %}
 <tr class="rg"><th colspan="{{ 1 + page.damage.phases|length * page.nights|length }}">{{ kit.role_label(group.role) }}</th></tr>
 {% for player in group.players %}
-<tr><td>{{ player.name }}{% if player.shares_name %} <small class="note">({{ player.server or "serveur inconnu" }})</small>{% endif %}</td>{% for cell in player.cells %}<td class="num">{{ "—" if cell is none else cell ~ " %" }}</td>{% endfor %}</tr>
+<tr><td>{{ player.name }}{% if player.shares_name %} <small class="note">({{ player.server or "serveur inconnu" }})</small>{% endif %}</td>{% for cell in player.cells %}<td class="num">{% if cell is none %}—{% else %}{{ kit.value(cell, " %") }}{% endif %}</td>{% endfor %}</tr>
 {% endfor %}
 {% endfor %}
 </tbody>
@@ -247,7 +253,7 @@
 <tbody>
 {% for line in level.tempo %}
 {% set ours = line.ours %}
-<tr><td>{{ kit.phase_label(line.phase) }}</td><td class="num" tabindex="0" data-tip="{{ ours.tip_id }}">{{ ours.opening.median if ours.opening else "—" }}</td><td class="num" data-tip="{{ ours.tip_id }}">{% if ours.reached is none %}—{% else %}{{ ours.reached }} ({{ ours.percent }} %){% endif %}</td><td class="num" data-tip="{{ ours.tip_id }}">{{ ours.lost.median if ours.lost else "—" }}</td>{% for cell in line.kills %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.opening.median if cell.opening else "—" }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.spent.median if cell.spent else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
+<tr><td>{{ kit.phase_label(line.phase) }}</td><td class="num" tabindex="0" data-tip="{{ ours.tip_id }}">{{ ours.opening.median if ours.opening else "—" }}</td><td class="num" data-tip="{{ ours.tip_id }}">{% if ours.reached is none %}—{% else %}{{ kit.value(ours.reached, " (" ~ ours.percent ~ " %)") }}{% endif %}</td><td class="num" data-tip="{{ ours.tip_id }}">{{ ours.lost.median if ours.lost else "—" }}</td>{% for cell in line.kills %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.opening.median if cell.opening else "—" }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.spent.median if cell.spent else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
 {% endfor %}
 <tr><td>Durée d'un kill</td>{% for cell in level.durations %}<td class="num{{ " fa" if loop.last else "" }}" colspan="{{ 3 if loop.first else 2 }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{{ cell.spread.median if cell.spread else "—" }}</td>{% endfor %}</tr>
 </tbody>
@@ -260,11 +266,11 @@
 <table>
 <thead>
 <tr><th rowspan="2">Vague</th>{% for column in level.columns %}<th colspan="4">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr>
-<tr>{% for column in level.columns %}<th class="num">Par {{ "pull" if column.night else "kill" }}</th><th class="num">Tués</th><th class="num">Arrivée</th><th class="num">Vie des tués</th>{% endfor %}</tr>
+<tr>{% for column in level.columns %}{{ wave_heads("pull" if column.night else "kill", loop.first, none) }}{% endfor %}</tr>
 </thead>
 <tbody>
 {% for line in kind.waves %}
-<tr><td>{{ line.wave }}</td>{% for cell in line.cells %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.per_pull.median }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.killed }} %</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.arrival.median }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.life.median if cell.life else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
+<tr><td>{{ line.wave }}</td>{% for cell in line.cells %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.per_pull.median }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ kit.value(cell.killed, " %") }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.arrival.median }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.life.median if cell.life else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
 {% endfor %}
 </tbody>
 </table>
@@ -303,7 +309,7 @@
 <table>
 <thead><tr><th>Mesure</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
-<tr><td>Morts par pull</td>{% for cell in deaths.per_pull %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{{ cell.spread.median if cell.spread else "—" }}</td>{% endfor %}</tr>
+<tr><td>Morts par pull</td>{% for cell in deaths.per_pull %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.spread %}{{ kit.value(cell.spread.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
 <tr><td>Par type</td>{% for bar in deaths.bars %}<td class="kc">{% if bar.deaths %}<span class="kb">{% for part in bar.parts %}<span class="kp k-{{ part.kind }}" style="flex-grow:{{ part.count }}" tabindex="0" role="img" aria-label="{{ kit.kind_label(part.kind) }}, {{ part.count }}" data-tip="{{ part.tip_id }}"></span>{% endfor %}</span><small class="note">{{ bar.deaths }} mort{{ "s" if bar.deaths > 1 else "" }}</small>{% else %}—{% endif %}</td>{% endfor %}</tr>
 </tbody>
 </table>
@@ -313,7 +319,7 @@
 <thead><tr><th>Capacité</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for killer in deaths.killers %}
-<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</td>{% for cell in killer.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ cell.percent }} %<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par {{ "pull" if level.columns[loop.index0].night else "kill" }}</small>{% endif %}</td>{% endfor %}</tr>
+<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</td>{% for cell in killer.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }}<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par {{ "pull" if level.columns[loop.index0].night else "kill" }}</small>{% endif %}</td>{% endfor %}</tr>
 {% else %}
 <tr><td colspan="{{ 1 + level.columns|length }}">Aucune mort.</td></tr>
 {% endfor %}
@@ -339,10 +345,10 @@
 <li><b>Phase.</b> Celle que nomment les transitions du journal au moment de la perte, pas la dernière atteinte : un pull peut mourir en phase un puis glisser en phase deux. Un trait de phase est à l'ouverture médiane de la phase sur les pulls qui l'ont atteinte ; la première phase n'en a pas. « Sans phase » : le journal n'en nomme aucune à ce moment ; « phase inconnue » : il en nomme une que la liste du boss ignore.</li>
 <li><b>Courbe.</b> À chaque seconde, la part des pulls perdus ou gagnés d'une soirée encore debout ; un pull perdu à 3,5 secondes est encore debout à 3 et tombé à 4. Un kill reste debout jusqu'au bout.</li>
 <li><b>Ce qui tue.</b> Les morts comptées de chaque soirée par capacité, une capacité étant reconnue par son identifiant d'un rapport à l'autre. Sa ligne apparaît dès qu'elle fait {{ page.killing.killer_percent }} % des morts comptées d'une soirée.</li>
-<li><b>Joueurs.</b> Morts par pull : les morts comptées sur les pulls joués. Première mort : la première mort du pull, quand elle compte. Défensif prêt : un défensif du joueur prêt et non pressé à sa mort, en supposant les temps de recharge de la liste du projet.</li>
+<li><b>Joueurs.</b> Morts par pull : les morts comptées sur les pulls joués. Fois mort en premier : les pulls dont sa mort est la première, quand elle compte. Défensif prêt, pas utilisé : un défensif du joueur prêt et non pressé à sa mort, en supposant les temps de recharge de la liste du projet.</li>
 <li><b>Chiffres.</b> Un moment, ou un compte d'un pull : une médiane et sa plage. Pour comparer des soirées de tailles différentes : une part, ou un taux par pull, le total divisé par les pulls joués. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas.</li>
 <li><b>Adds.</b> Tout PNJ que le journal ne marque pas comme boss. Un PNJ qui porte le nom d'un boss de la soirée n'est pas un add non plus. Un add arrive au premier signe qu'en donne le journal : un coup qu'on lui porte, un sort qu'il lance, un coup qu'il nous porte ; il meurt à sa mort dans le journal. Un add qui ne fait ni ne subit rien n'apparaît pas, et un add que le journal ne montre qu'à sa mort n'est pas compté. Tué avant la perte : mort au plus tard à la perte de son pull, ou à sa fin sur un kill et sur un reset.</li>
-<li><b>Vagues.</b> Les arrivées d'un type dans un pull, dans l'ordre : une arrivée plus de {{ page.adds.wave_gap }} secondes après la précédente ouvre la vague suivante. La vague 2 d'un pull se lit à côté de la vague 2 des autres. Par pull : sur les pulls où la vague est arrivée avant la perte. Vie : sur les adds tués avant la perte.</li>
+<li><b>Vagues.</b> Les arrivées d'un type dans un pull, dans l'ordre : une arrivée plus de {{ page.adds.wave_gap }} secondes après la précédente ouvre la vague suivante. La vague 2 d'un pull se lit à côté de la vague 2 des autres. Arrivés par pull : sur les pulls où la vague est arrivée avant la perte. Temps pour les tuer : de l'arrivée à la mort, sur les adds tués avant la perte.</li>
 <li><b>Dégâts.</b> Ceux d'une cible : ce qu'elle a encaissé, boucliers compris, le surplus du coup fatal compris, l'aide d'un joueur à un autre n'étant comptée qu'une fois. Ceux d'un joueur : les siens et ceux de ses familiers, plus l'aide qu'il apporte, moins celle qu'il reçoit, comme Warcraft Logs les attribue. Les dégâts sur un allié ne comptent nulle part. Par seconde : sur le temps passé dans la phase jusqu'à la perte, en médiane sur les pulls qui y ont passé au moins {{ page.damage.floor }} secondes ; un pull qui n'a pas touché la cible compte pour zéro.</li>
 <li><b>Kills de notre niveau.</b> Notre point est notre dernière soirée sur ce boss à cette difficulté : la médiane, sur ses pulls, du niveau d'objet moyen de leurs joueurs, et sa taille de raid. <code>wowperf lab references</code> lit le classement de vitesse de Warcraft Logs dans la tranche de niveau d'objet de ce point, puis dans les tranches voisines, et en tire des kills d'autres guildes. La page en retient ceux de notre taille et de la partition du dernier tirage ; de chaque guilde, son kill le plus ancien ; puis les {{ page.level.max_kills }} plus proches de notre niveau d'objet, mesuré sur leurs joueurs comme sur les nôtres. L'en-tête de la section dit l'écart de niveau qu'ils couvrent. En dessous de {{ page.level.min_kills }} kills, aucune comparaison n'est tirée.</li>
 <li><b>Les plus rapides.</b> Le quart le plus rapide des kills retenus, arrondi au-dessus, par durée du combat.</li>
@@ -361,6 +367,17 @@
 </section>
 <footer class="band alt"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab boss</code>, depuis la base locale du lab.</p></div></footer>
 <div class="tips">
+{% call kit.tip("tip-h-lost") %}Les pulls arrivés à leur perte : la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, ou l'appel du wipe sur un boss qui le lit.{% endcall %}
+{% call kit.tip("tip-h-reset") %}Un wipe abandonné avant sa perte, compté à part.{% endcall %}
+{% call kit.tip("tip-h-best") %}Le pull perdu dont la perte vient le plus tard dans la soirée.{% endcall %}
+{% call kit.tip("tip-h-first") %}Combien de fois sa mort est la première mort du pull.{% endcall %}
+{% call kit.tip("tip-h-ready") %}Ses morts où au moins un de ses défensifs était prêt. Suppose les temps de recharge de base.{% endcall %}
+{% if page.adds.types %}
+{% call kit.tip("tip-h-arrived") %}La médiane, sur les pulls ou les kills qui ont vu la vague.{% endcall %}
+{% call kit.tip("tip-h-killed") %}La part des adds arrivés que le raid a tués avant la perte de son pull, ou avant la fin d'un kill.{% endcall %}
+{% call kit.tip("tip-h-arrival") %}La médiane, depuis le début du pull.{% endcall %}
+{% call kit.tip("tip-h-life") %}De l'arrivée à la mort, en médiane. Sur les adds tués avant la perte seulement : un add resté en vie n'y compte pas.{% endcall %}
+{% endif %}
 {% for rule in page.wall.rules %}
 {% call kit.tip(rule.tip_id) %}<b>{{ kit.phase_label(rule.phase) }}</b><br>{% if rule.opening.count == 1 %}S'ouvre à {{ rule.opening.median }}, sur un seul pull{% elif rule.opening.low == rule.opening.high %}S'ouvre à {{ rule.opening.median }} sur chacun des {{ rule.opening.count }} pulls{% else %}S'ouvre à {{ rule.opening.median }} en médiane, de {{ rule.opening.low }} à {{ rule.opening.high }}, sur {{ rule.opening.count }} pulls{% endif %}{% endcall %}
 {% endfor %}
@@ -389,7 +406,7 @@
 {% for player in group.players %}
 {% for night in player.nights %}
 {% if night.tip_id %}
-{% call kit.tip(night.tip_id) %}<b>{{ player.name }}{% if player.shares_name %} ({{ player.server or "serveur inconnu" }}){% endif %}</b> · {{ page.nights[loop.index0].label }}{% for line in night.lines %}<br>Pull {{ line.rank }} · combat {{ line.fight_id }}, {{ line.clock }} : {{ kit.ability_label(line.ability, line.kind) }} ({{ kit.kind_label(line.kind) }}){% if line.first %}, première mort{% endif %}{% if line.ready %}, défensif prêt{% endif %}{% endfor %}{% endcall %}
+{% call kit.tip(night.tip_id) %}<b>{{ player.name }}{% if player.shares_name %} ({{ player.server or "serveur inconnu" }}){% endif %}</b> · {{ page.wide_nights[loop.index0].label }}{% for line in night.lines %}<br>Pull {{ line.rank }} · combat {{ line.fight_id }}, {{ line.clock }} : {{ kit.ability_label(line.ability, line.kind) }} ({{ kit.kind_label(line.kind) }}){% if line.first %}, première mort{% endif %}{% if line.ready %}, défensif prêt{% endif %}{% endfor %}{% endcall %}
 {% endif %}
 {% endfor %}
 {% endfor %}
@@ -398,7 +415,7 @@
 {% for line in kind.waves %}
 {% for cell in line.cells %}
 {% if cell.tip_id %}
-{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(kind) }} · vague {{ line.wave }}</b> · {{ page.nights[loop.index0].label }}<br>Arrivée sur {{ cell.pulls }} pull{{ "s" if cell.pulls > 1 else "" }} sur {{ cell.night_pulls }} ; par pull : {{ kit.spread_text(cell.per_pull) }}<br>{{ cell.arrived }} arrivé{{ "s" if cell.arrived > 1 else "" }} avant la perte, dont {{ cell.killed }} % tué{{ "s" if cell.arrived > 1 else "" }} avant elle<br>Arrivée : {{ kit.spread_text(cell.arrival) }}{% if cell.life %}<br>Vie des tués : {{ kit.spread_text(cell.life) }}{% endif %}{% endcall %}
+{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(kind) }} · vague {{ line.wave }}</b> · {{ page.wide_nights[loop.index0].label }}<br>Arrivée sur {{ cell.pulls }} pull{{ "s" if cell.pulls > 1 else "" }} sur {{ cell.night_pulls }} ; par pull : {{ kit.spread_text(cell.per_pull) }}<br>{{ cell.arrived }} arrivé{{ "s" if cell.arrived > 1 else "" }} avant la perte, dont {{ cell.killed }} % tué{{ "s" if cell.arrived > 1 else "" }} avant elle<br>Arrivée : {{ kit.spread_text(cell.arrival) }}{% if cell.life %}<br>Temps pour les tuer : {{ kit.spread_text(cell.life) }}{% endif %}{% endcall %}
 {% endif %}
 {% endfor %}
 {% endfor %}
@@ -440,7 +457,7 @@
 {% for cell in line.cells %}
 {% if cell.tip_id %}
 {% set column = level.columns[loop.index0] %}
-{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(kind) }} · vague {{ line.wave }}</b> · {{ kit.column_name(column) }}<br>Arrivée sur {{ of(column, cell.pulls) }} sur {{ cell.night_pulls }} ; par {{ "pull" if column.night else "kill" }} : {{ kit.spread_text(cell.per_pull) }}<br>{{ cell.arrived }} arrivé{{ "s" if cell.arrived > 1 else "" }} {{ "avant la perte" if column.night else "avant la fin" }}, dont {{ cell.killed }} % tué{{ "s" if cell.arrived > 1 else "" }} avant elle<br>Arrivée : {{ kit.spread_text(cell.arrival) }}{% if cell.life %}<br>Vie des tués : {{ kit.spread_text(cell.life) }}{% endif %}{% endcall %}
+{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(kind) }} · vague {{ line.wave }}</b> · {{ kit.column_name(column) }}<br>Arrivée sur {{ of(column, cell.pulls) }} sur {{ cell.night_pulls }} ; par {{ "pull" if column.night else "kill" }} : {{ kit.spread_text(cell.per_pull) }}<br>{{ cell.arrived }} arrivé{{ "s" if cell.arrived > 1 else "" }} {{ "avant la perte" if column.night else "avant la fin" }}, dont {{ cell.killed }} % tué{{ "s" if cell.arrived > 1 else "" }} avant elle<br>Arrivée : {{ kit.spread_text(cell.arrival) }}{% if cell.life %}<br>Temps pour les tuer : {{ kit.spread_text(cell.life) }}{% endif %}{% endcall %}
 {% endif %}
 {% endfor %}
 {% endfor %}
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -1,6 +1,8 @@
 {#- The lab's page kit, in French: badges, labels, figures, tooltips, marks and bars. -#}
 {% macro badge_word(confidence) %}{% if confidence == "measured" %}mesuré{% elif confidence == "derived" %}dérivé{% elif confidence == "inferred" %}déduit{% elif confidence == "exploratory" %}exploratoire{% endif %}{% endmacro %}
 {% macro badge(confidence) %}<span class="badge">{{ badge_word(confidence) }}</span>{% endmacro %}
+{% macro ask(name, tip_id, stop=true) %}<span class="q"{% if stop %} tabindex="0"{% endif %} data-tip="{{ tip_id }}">{{ name }}</span>{% endmacro %}
+{% macro value(figure, unit="") %}{% if figure is zero %}<span class="z">{{ figure }}{{ unit }}</span>{% else %}{{ figure }}{{ unit }}{% endif %}{% endmacro %}
 {% macro kind_label(kind) %}{% if kind == "scripted" %}scripté{% elif kind == "one_shot" %}one-shot{% elif kind == "burst" %}burst{% elif kind == "attrition" %}usure{% elif kind == "fall" %}chute{% elif kind == "unjudged" %}non jugé{% endif %}{% endmacro %}
 {% macro ability_label(ability, kind) %}{% if ability %}{{ ability }}{% elif kind == "fall" %}aucun coup fatal nommé{% else %}capacité non nommée{% endif %}{% endmacro %}
 {% macro ordinal(n) %}{{ "1re" if n == 1 else n ~ "e" }}{% endmacro %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -65,10 +65,10 @@
 <div class="card scroll" id="pulls">
 <h3>Les pulls</h3>
 <table class="stack">
-<thead><tr><th>Pull</th><th class="num">Durée {{ kit.badge("measured") }}</th><th>Issue {{ kit.badge("measured") }}</th><th class="num">Morts comptées {{ kit.badge("derived") }}</th><th class="num">Perdu à {{ kit.badge("derived") }}</th><th>Première mort {{ kit.badge("derived") }}</th></tr></thead>
+<thead><tr><th>Pull</th><th class="num">Durée {{ kit.badge("measured") }}</th><th>Issue {{ kit.badge("measured") }}</th><th class="num">{{ kit.ask("Morts comptées", "tip-h-counted") }} {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Perdu à", "tip-h-lost") }} {{ kit.badge("derived") }}</th><th>Première mort {{ kit.badge("derived") }}</th></tr></thead>
 <tbody>
 {% for pull in page.pulls %}
-<tr data-tip="{{ pull.tip_id }}"><td data-l="Pull"><a href="{{ pull.link }}">{{ pull.attempt }}</a></td><td class="num" data-l="Durée">{{ pull.duration }}</td><td data-l="Issue">{% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}</td><td class="num" data-l="Morts comptées">{{ pull.deaths_before_loss }}</td><td class="num" data-l="Perdu à">{% if pull.lost_clock %}{{ pull.lost_clock }}{% if pull.loss_reason == "wipe_call" %} (appel){% elif pull.loss_reason == "fourth_death" %} ({{ kit.ordinal(page.call_deaths) }} mort){% endif %}{% else %}—{% endif %}</td><td data-l="Première mort">{% if pull.marks %}{{ pull.marks[0].clock }} {{ pull.marks[0].player }}, {{ kit.ability_label(pull.marks[0].ability, pull.marks[0].kind) }} ({{ kit.kind_label(pull.marks[0].kind) }}){% else %}—{% endif %}</td></tr>
+<tr data-tip="{{ pull.tip_id }}"><td data-l="Pull"><a href="{{ pull.link }}">{{ pull.attempt }}</a></td><td class="num" data-l="Durée">{{ pull.duration }}</td><td data-l="Issue">{% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}</td><td class="num" data-l="Morts comptées">{{ kit.value(pull.deaths_before_loss) }}</td><td class="num" data-l="Perdu à">{% if pull.lost_clock %}{{ pull.lost_clock }}{% if pull.loss_reason == "wipe_call" %} (appel){% elif pull.loss_reason == "fourth_death" %} ({{ kit.ordinal(page.call_deaths) }} mort){% endif %}{% else %}—{% endif %}</td><td data-l="Première mort">{% if pull.marks %}{{ pull.marks[0].clock }} {{ pull.marks[0].player }}, {{ kit.ability_label(pull.marks[0].ability, pull.marks[0].kind) }} ({{ kit.kind_label(pull.marks[0].kind) }}){% else %}—{% endif %}</td></tr>
 {% endfor %}
 </tbody>
 </table>
@@ -136,6 +136,8 @@
 <footer class="band"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab night</code>, depuis la base locale du lab.</p></div></footer>
 <div class="tips">
 {{ start.tips(opening) }}
+{% call kit.tip("tip-h-counted") %}Les morts jusqu'à la perte du pull, elle comprise quand c'est une mort. Celles d'après, quand le raid saute, ne comptent pas.{% endcall %}
+{% call kit.tip("tip-h-lost") %}{% if page.suicide == "fall" %}L'appel du wipe ou la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, le premier des deux.{% else %}La {{ kit.ordinal(page.call_deaths) }} mort d'un joueur.{% endif %} Un wipe qui n'y arrive pas n'a pas d'heure.{% endcall %}
 {% for pull in page.pulls %}
 {% call kit.tip(pull.tip_id) %}<b>Pull {{ pull.attempt }}</b> · {{ pull.duration }} · {% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}{% if pull.lost_clock %}<br>{% if pull.loss_reason == "wipe_call" %}Wipe appelé à{% else %}Perdu à{% endif %} {{ pull.lost_clock }}{% endif %}{% for mark in pull.marks %}<br>{{ mark.clock }} {{ mark.player }} : {{ kit.ability_label(mark.ability, mark.kind) }} ({{ kit.kind_label(mark.kind) }}){% else %}<br>Aucune mort comptée{% endfor %}{% endcall %}
 {% for mark in pull.marks %}
````

Modify `src/wowperf/lab/pages/opening.html.j2`:

````diff
--- a/src/wowperf/lab/pages/opening.html.j2
+++ b/src/wowperf/lab/pages/opening.html.j2
@@ -49,7 +49,7 @@
 <tbody>
 {% for point in opening.followed %}
 {% if point.reading %}
-<tr data-tip="{{ tip_id(point.reading.key) }}"><td data-l="Point">{{ point.title }}</td><td data-l="Mesure">{{ point.reading.label }}{{ kit.badge(point.reading.badge) }}</td><td class="num" data-l="{{ before.label }}">{{ point.reading.before or "—" }}</td><td class="num" data-l="{{ own.label }}">{{ point.reading.now or "—" }}</td><td data-l="Verdict, {{ kit.badge_word("derived") }}">{{ verdict(point.reading.verdict) }}</td></tr>
+<tr data-tip="{{ tip_id(point.reading.key) }}"><td data-l="Point">{{ point.title }}</td><td data-l="Mesure">{{ point.reading.label }}{{ kit.badge(point.reading.badge) }}</td><td class="num" data-l="{{ before.label }}">{{ kit.value(point.reading.before or "—") }}</td><td class="num" data-l="{{ own.label }}">{{ kit.value(point.reading.now or "—") }}</td><td data-l="Verdict, {{ kit.badge_word("derived") }}">{{ verdict(point.reading.verdict) }}</td></tr>
 {% else %}
 <tr><td data-l="Point">{{ point.title }}</td><td colspan="4" data-l="Mesure">{% if point.is_passed %}Sur ces deux soirées, au moins la moitié des pulls arrivés dans cette phase en sortent : le temps tenu ne la mesure plus.{% elif point.is_measured %}Ces deux soirées ne donnent pas cette mesure.{% else %}Aucune mesure ne suivait ce point.{% endif %}</td></tr>
 {% endif %}
@@ -74,7 +74,7 @@
 <tr class="rg"><th colspan="{{ opening.nights|length + 2 + (1 if opening.kills else 0) }}">{{ group_name(group.verdict) }}</th></tr>
 {% endif %}
 {% for reading in group.readings %}
-<tr data-tip="{{ tip_id(reading.key) }}"><td data-l="Mesure">{{ reading.label }}{{ kit.badge(reading.badge) }}</td>{% for value in reading.nights %}<td class="num{% if loop.last %} now{% endif %}" data-l="{{ opening.nights[loop.index0].label }}">{{ value or "—" }}</td>{% endfor %}{% if opening.kills %}<td class="num" data-l="Kills proches">{{ reading.kills or "—" }}</td>{% endif %}{% if before %}<td data-l="Verdict, {{ kit.badge_word("derived") }}">{{ verdict(reading.verdict) }}</td>{% endif %}</tr>
+<tr data-tip="{{ tip_id(reading.key) }}"><td data-l="Mesure">{{ reading.label }}{{ kit.badge(reading.badge) }}</td>{% for value in reading.nights %}<td class="num{% if loop.last %} now{% endif %}" data-l="{{ opening.nights[loop.index0].label }}">{{ kit.value(value or "—") }}</td>{% endfor %}{% if opening.kills %}<td class="num" data-l="Kills proches">{{ kit.value(reading.kills or "—") }}</td>{% endif %}{% if before %}<td data-l="Verdict, {{ kit.badge_word("derived") }}">{{ verdict(reading.verdict) }}</td>{% endif %}</tr>
 {% endfor %}
 </tbody>
 {% endfor %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -7,6 +7,7 @@ from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, St
 
 from wowperf.lab import mechanics
 from wowperf.lab.boss_model import BossPage
+from wowperf.lab.figures import is_zero
 from wowperf.lab.night_model import NightPage
 from wowperf.lab.opening_model import Opening
 
@@ -35,6 +36,7 @@ def environment() -> Environment:
     )
     # Every page carries every mechanic's style: a page's theme does not depend on its boss.
     made.globals["mechanics"] = mechanics.MECHANICS
+    made.tests["zero"] = is_zero
     return made
 
 
````

Modify `src/wowperf/lab/pages/theme.css`:

````diff
--- a/src/wowperf/lab/pages/theme.css
+++ b/src/wowperf/lab/pages/theme.css
@@ -1,4 +1,4 @@
-:root{color-scheme:light dark;--bg:light-dark(#ffffff,#121417);--panel:light-dark(#f6f7f9,#1a1d21);--ink:light-dark(#15181d,#eceef1);--ink2:light-dark(#5b6370,#a0a7b2);--line:light-dark(#e4e7ec,#2b3036);--bar:light-dark(#4a5260,#b8bec8);--k1:light-dark(#257de0,#338ced);--k2:light-dark(#f47230,#e76624);--k3:light-dark(#00b894,#00a888);--k4:light-dark(#f2a600,#d28e05);--k7:light-dark(#6a4ce2,#9887ef);--good:#0aac23}
+:root{color-scheme:light dark;--bg:light-dark(#ffffff,#121417);--panel:light-dark(#f6f7f9,#1a1d21);--ink:light-dark(#15181d,#eceef1);--ink2:light-dark(#5b6370,#a0a7b2);--line:light-dark(#e4e7ec,#2b3036);--bar:light-dark(#4a5260,#b8bec8);--k1:light-dark(#257de0,#338ced);--k2:light-dark(#f47230,#e76624);--k3:light-dark(#00b894,#00a888);--k4:light-dark(#f2a600,#d28e05);--k7:light-dark(#6a4ce2,#9887ef);--good:#0aac23;--rule:light-dark(#cfd5de,#3a414a);--zebra:light-dark(#f4f6f9,#191d22)}
 :root{--n1:light-dark(#ee7fac,#e24d8b);--n2:light-dark(#008a17,#0aac23);--kr:light-dark(#257de0,#338ced);--kr2:light-dark(#84b9f3,#1757ac)}
 :root{--eg0:light-dark(#5b6370,#a0a7b2);--eg1:light-dark(#f47230,#e76624);--eg2:light-dark(#257de0,#338ced)}
 :root[data-theme=light]{color-scheme:light}
@@ -52,10 +52,18 @@ p{margin:0 0 12px;max-width:72ch}
 .k-unjudged{background:var(--ink2)}
 .scroll{overflow-x:auto}
 table{border-collapse:collapse;width:100%;font-size:14px}
-th,td{text-align:left;padding:6px 8px;border-top:1px solid var(--line);vertical-align:top}
-th{color:var(--ink2);font-weight:600;border-top:0;vertical-align:bottom}
-td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
-tbody tr[data-tip]:hover td{background:var(--panel)}
+th,td{text-align:left;padding:8px;border-top:1px solid var(--rule);vertical-align:middle}
+th{color:var(--ink);font-weight:600;border-top:0;vertical-align:bottom;line-height:1.3}
+th .badge{display:block;margin:2px 0 0;padding:0;border:0;font-size:12px;font-weight:400}
+thead{border-bottom:2px solid var(--ink2)}
+thead th[colspan]{text-align:center}
+tbody tr:nth-child(even){background:var(--zebra)}
+td.num,th.num{text-align:center;font-variant-numeric:tabular-nums}
+td.num{white-space:nowrap}
+.z{color:var(--ink2);opacity:.6}
+.q{border-bottom:1px dotted var(--ink2);cursor:help}
+.q:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
+tbody tr[data-tip]:hover td{background:var(--line)}
 .hb{display:grid;grid-template-columns:minmax(0,200px) minmax(0,1fr) 60px;gap:10px;align-items:center;font-size:14px;padding:4px 0 0}
 .hb .lab{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
 .hb .v{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
````

- [ ] **Step 4: Run the check**

The commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,329 passed over the pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss_model.py \
  src/wowperf/lab/figures.py \
  src/wowperf/lab/mechanics/eggs/pages/boss_section.html.j2 \
  src/wowperf/lab/mechanics/eggs/pages/night_section.html.j2 \
  src/wowperf/lab/mechanics/eggs/pages/night_tips.html.j2 \
  src/wowperf/lab/mechanics/eggs/pages/style.css \
  src/wowperf/lab/pages/boss.html.j2 \
  src/wowperf/lab/pages/kit.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/opening.html.j2 \
  src/wowperf/lab/pages/render.py \
  src/wowperf/lab/pages/theme.css \
  tests/lab/mechanics/eggs/test_boss_section.py \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/mechanics/test_plugged.py \
  tests/lab/test_boss_model.py \
  tests/lab/test_boss_page.py \
  tests/lab/test_figures.py \
  tests/lab/test_kit.py \
  tests/lab/test_lab_cli.py
```

Commit message:

```
Make the lab's tables fit the page and separate their rows

A badge beside its column's name held the header on one line, so
thirteen tables were wider than the page and scrolled. It now sits under
a name that may wrap. A zero is dimmed, so that what happened stands
out.
```

### Task 2: How long each death took, and its class

« Burst » covers 99 of the 120 counted deaths of 21 December. What tells them apart is how long the last
70 % of the life took to go. A view gives that time, and the hits that took it, from the damage the
burst rule already reads. A pure module turns a stored kind and a time into one of seven classes. No page
changes yet.

**Files:**
- Create: `src/wowperf/lab/death_classes.py`
- Modify: `src/wowperf/lab/views.py`
- Test: `tests/lab/rows.py`, `tests/lab/test_death_classes.py`, `tests/lab/test_judge.py`, `tests/lab/test_views.py`

**Interfaces:**
- Consumes: `WINDOW_SHARE`, `WINDOW_MS` and `ONE_HIT_SHARE` of `domain/analysis/death_kinds.py`, unchanged.
- Produces:
  - the view `death_speed(report_code, fight_id, actor_id, ts, took_ms, hits)`; `took_ms` and `hits` on
      `death_detail` and `counted_deaths`; `loss_took_ms` on `boss_pulls`
  - `views.SPEED_LOOK_BACK_MS = 60_000`
  - `lab/death_classes.py`, which reads no database:
    - `DeathClass`: `SCRIPTED`, `ONE_SHOT`, `UNDER_ONE`, `ONE_TO_THREE`, `OVER_THREE`, `FALL`, `UNJUDGED`;
        `CLASS_ORDER`
    - `death_class(kind: LabKind, took_ms: int | None) -> DeathClass`
    - `DeathSpeed(hits: int, took: str | None)`, and
        `death_speed(took_ms: int | None, hits: int | None) -> DeathSpeed | None`
    - `ClassCount(death_class, count)`, `class_counts(classes, reads_falls) -> tuple[ClassCount, ...]`,
        `classes_found(classes) -> tuple[ClassCount, ...]`
    - `CLASS_RULES: ClassRules(one_hit_percent, window_percent, fast_seconds, window_seconds)`
  - `tests/lab/rows.py::taken`, a row of `damage_taken`

- [ ] **Step 1: Write the tests**

The line at one second is drawn on the tenth the page writes, so 949 ms is under it and 950 ms is not
(design §4.1).

Modify `tests/lab/rows.py`:

````diff
--- a/tests/lab/rows.py
+++ b/tests/lab/rows.py
@@ -69,6 +69,20 @@ def death(
     }
 
 
+def taken(
+    fight_id: int, seq: int, at_ms: int, target: int, amount: int, **changes: Any
+) -> Row:
+    """A hit a player took, `at_ms` into the pull, dealt by actor 701."""
+    return {
+        "report_code": CODE, "fight_id": fight_id, "seq": seq,
+        "ts": fight_id * PULL_MS + at_ms, "source_id": 701, "source_instance": 0,
+        "target_id": target, "ability_id": 900, "amount": amount,
+        "unmitigated_amount": None, "absorbed": None, "mitigated": None, "overkill": None,
+        "hit_type": 1, "tick": False, "is_aoe": False, "buffs": None, "resource_actor": None,
+        "hit_points": None, "max_hit_points": None, "x": None, "y": None, **changes,
+    }
+
+
 def state(
     fight_id: int, actor_id: int, at_ms: int, name: str, value: str, **changes: Any
 ) -> Row:
````

Create `tests/lab/test_death_classes.py`:

````python
# ABOUTME: How fast a death came: the class a page gives it, and the time and the hits it states.
# ABOUTME: Pure rules on their edges: the tenth of a second, the same instant, no time at all.

import pytest

from wowperf.lab.death_classes import (
    CLASS_ORDER,
    CLASS_RULES,
    ClassCount,
    ClassRules,
    DeathClass,
    DeathSpeed,
    class_counts,
    classes_found,
    death_class,
    death_speed,
)
from wowperf.lab.falls import LabKind


@pytest.mark.parametrize(
    ("kind", "took_ms", "expected"),
    [
        (LabKind.SCRIPTED, None, DeathClass.SCRIPTED),
        (LabKind.ONE_SHOT, None, DeathClass.ONE_SHOT),
        (LabKind.BURST, 0, DeathClass.UNDER_ONE),
        (LabKind.BURST, 3_000, DeathClass.ONE_TO_THREE),
        (LabKind.ATTRITION, 3_001, DeathClass.OVER_THREE),
        (LabKind.ATTRITION, None, DeathClass.OVER_THREE),
        (LabKind.FALL, None, DeathClass.FALL),
        (LabKind.UNJUDGED, None, DeathClass.UNJUDGED),
    ],
)
def test_each_stored_kind_has_its_class(
    kind: LabKind, took_ms: int | None, expected: DeathClass
) -> None:
    assert death_class(kind, took_ms) is expected


@pytest.mark.parametrize(
    ("took_ms", "expected", "text"),
    [
        (940, DeathClass.UNDER_ONE, "0,9"),
        (949, DeathClass.UNDER_ONE, "0,9"),
        (950, DeathClass.ONE_TO_THREE, "1,0"),
        (1_000, DeathClass.ONE_TO_THREE, "1,0"),
    ],
)
def test_a_burst_is_cut_at_one_second_on_the_figure_the_page_writes(
    took_ms: int, expected: DeathClass, text: str
) -> None:
    """« 1,0 s » is never filed under « moins d'1 s »."""
    assert death_class(LabKind.BURST, took_ms) is expected
    assert death_speed(took_ms, 4) == DeathSpeed(hits=4, took=text)


def test_hits_less_than_half_a_tenth_apart_landed_at_the_same_instant() -> None:
    times = [death_speed(ms, 2) for ms in (0, 49, 50, 3_250)]

    assert [speed.took for speed in times if speed] == [None, None, "0,1", "3,3"]


def test_a_death_judged_on_its_killing_blow_alone_has_no_speed() -> None:
    assert death_speed(None, None) is None


def test_a_burst_whose_time_is_not_known_is_not_guessed_at() -> None:
    assert death_class(LabKind.BURST, None) is DeathClass.UNJUDGED


def test_the_classes_run_from_the_fastest_to_the_slowest_with_the_unknown_last() -> None:
    assert CLASS_ORDER == (
        DeathClass.SCRIPTED, DeathClass.ONE_SHOT, DeathClass.UNDER_ONE,
        DeathClass.ONE_TO_THREE, DeathClass.OVER_THREE, DeathClass.FALL, DeathClass.UNJUDGED,
    )
    assert set(CLASS_ORDER) == set(DeathClass)


def test_every_class_is_counted_the_unknown_and_the_fall_only_where_they_can_occur() -> None:
    found = [DeathClass.UNDER_ONE, DeathClass.ONE_SHOT, DeathClass.UNDER_ONE]
    counted = [(c.death_class.value, c.count) for c in class_counts(found, reads_falls=False)]

    assert counted == [
        ("scripted", 0), ("one_shot", 1), ("under_one", 2), ("one_to_three", 0),
        ("over_three", 0),
    ]
    with_falls = class_counts(found, reads_falls=True)
    assert with_falls[-1] == ClassCount(death_class=DeathClass.FALL, count=0)
    unknown = class_counts([DeathClass.UNJUDGED], reads_falls=False)
    assert unknown[-1] == ClassCount(death_class=DeathClass.UNJUDGED, count=1)


def test_only_the_classes_some_death_is_in_make_a_bar() -> None:
    found = [DeathClass.FALL, DeathClass.UNDER_ONE, DeathClass.FALL]

    assert classes_found(found) == (
        ClassCount(death_class=DeathClass.UNDER_ONE, count=1),
        ClassCount(death_class=DeathClass.FALL, count=2),
    )
    assert classes_found([]) == ()


def test_the_lines_the_pages_state_are_those_the_code_applies() -> None:
    """The classes are named after them: « En moins d'1 s », « En 1 à 3 s »."""
    assert CLASS_RULES == ClassRules(
        one_hit_percent=80, window_percent=70, fast_seconds=1, window_seconds=3
    )
````

Modify `tests/lab/test_judge.py`:

````diff
--- a/tests/lab/test_judge.py
+++ b/tests/lab/test_judge.py
@@ -123,6 +123,33 @@ def test_each_roster_death_is_stored_with_its_kind_and_what_it_was_judged_from(
     assert rows == [(22, 11, 5_000, 1, True, False, "attrition", 1_000_000, 500, 500, 900)]
 
 
+@pytest.mark.parametrize(
+    ("hit_at_ms", "expected"), [(2_000, ("burst", 3_000)), (1_999, ("attrition", 3_001))]
+)
+def test_the_time_a_death_took_agrees_with_its_stored_kind_at_the_window_s_edge(
+    tmp_path: Path, hit_at_ms: int, expected: tuple[str, int]
+) -> None:
+    """The load judges a burst over its own window and the view times the same damage after
+    it: a burst timed past that window, or an attrition within it, would be two rules."""
+
+    def most_of_a_life(document: dict[str, Any]) -> None:
+        rows = events_of(document)
+        rows.insert(0, {**rows[0], "timestamp": hit_at_ms, "amount": 700_000, "absorbed": 0})
+
+    store = provisioned(tmp_path / "raw")
+    # The judgement reads one copy of the stream, and the table is filled from the other.
+    for stream in ("DamageTaken", "DamageTakenPositions"):
+        rewrite(tmp_path / "raw" / "ours" / CODE / "22" / f"{stream}.json", most_of_a_life)
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        load_report(con, store, "ours", CODE)
+        rows = con.execute("SELECT kind, took_ms FROM death_detail").fetchall()
+    finally:
+        con.close()
+
+    assert rows == [expected]
+
+
 def test_a_killing_blow_of_most_of_a_life_is_stored_as_a_one_shot(tmp_path: Path) -> None:
     def hit_harder(document: dict[str, Any]) -> None:
         events_of(document)[0]["amount"] = 900_000
````

Modify `tests/lab/test_views.py`:

````diff
--- a/tests/lab/test_views.py
+++ b/tests/lab/test_views.py
@@ -1,5 +1,5 @@
 # ABOUTME: The lab's views, each on a small database built inside the test.
-# ABOUTME: Covers wipe_summary, death_detail, killing_abilities, pooled_defensives, boss_pulls,
+# ABOUTME: Covers wipe_summary, death_speed, death_detail, killers, defensives, boss_pulls,
 # ABOUTME: phase_openings, counted_deaths, phase_deaths, player_pulls, and what stops at the loss.
 
 from collections.abc import Iterator
@@ -22,6 +22,7 @@ from tests.lab.rows import (
     reach,
     reference,
     state,
+    taken,
     window,
 )
 from wowperf.lab import mechanics
@@ -182,6 +183,107 @@ def test_falls_before_the_loss_are_counted_apart_in_the_row_that_names_no_abilit
     assert rows == [(None, 2, 1, 1, 0), ("Venom Bolt", 1, 0, 0, 1)]
 
 
+def speeds(con: Connection) -> list[tuple[object, ...]]:
+    return con.execute(
+        "SELECT actor_id, took_ms, hits FROM death_speed ORDER BY actor_id"
+    ).fetchall()
+
+
+def test_a_death_took_as_long_as_the_last_seventy_percent_of_its_life_did(
+    con: Connection,
+) -> None:
+    """Design `2026-12-23-lab-readability-design.md` section 4.1, on a life of a million: read
+    back from the death, the hits are those it takes to reach 700 000, the first left out."""
+    put(con, "fights", fight(1))
+    put(con, "death_kinds", death(1, 11, 1, 30_000))
+    put(
+        con, "damage_taken",
+        taken(1, 1, 20_000, 11, 900_000),
+        taken(1, 2, 28_800, 11, 300_000),
+        taken(1, 3, 29_500, 11, 200_000),
+        taken(1, 4, 30_000, 11, 200_000),
+        # After the death, on another player, and in another pull: none of them counts.
+        taken(1, 5, 30_001, 11, 900_000),
+        taken(1, 6, 29_900, 12, 900_000),
+        taken(2, 1, 29_900 - PULL_MS, 11, 900_000),
+    )
+
+    assert speeds(con) == [(11, 1_200, 3)]
+
+
+def test_an_absorb_counts_in_the_life_taken_and_overkill_does_not(con: Connection) -> None:
+    put(con, "fights", fight(1))
+    put(con, "death_kinds", death(1, 11, 1, 30_000), death(1, 12, 2, 40_000))
+    put(
+        con, "damage_taken",
+        taken(1, 1, 29_000, 11, 0, absorbed=500_000), taken(1, 2, 30_000, 11, 200_000),
+        taken(1, 3, 37_000, 12, 600_000),
+        taken(1, 4, 40_000, 12, 100_000, overkill=900_000),
+    )
+
+    assert speeds(con) == [(11, 1_000, 2), (12, 3_000, 2)]
+
+
+def test_of_two_hits_at_one_instant_the_later_of_the_stream_is_the_nearer_the_death(
+    con: Connection,
+) -> None:
+    put(con, "fights", fight(1))
+    put(con, "death_kinds", death(1, 11, 1, 30_000))
+    put(con, "damage_taken", taken(1, 1, 30_000, 11, 100_000), taken(1, 2, 30_000, 11, 800_000))
+
+    assert speeds(con) == [(11, 0, 1)]
+
+
+def test_a_death_has_no_time_when_too_little_was_taken_in_the_minute_before_it(
+    con: Connection,
+) -> None:
+    put(con, "fights", fight(1))
+    put(
+        con, "death_kinds",
+        death(1, 11, 1, 90_000, "attrition"), death(1, 12, 2, 91_000, "attrition"),
+    )
+    put(
+        con, "damage_taken",
+        taken(1, 1, 29_999, 11, 600_000), taken(1, 2, 90_000, 11, 100_000),
+        taken(1, 3, 31_000, 12, 600_000), taken(1, 4, 91_000, 12, 100_000),
+    )
+
+    assert speeds(con) == [(12, 60_000, 2)]
+
+
+def test_only_a_death_counted_before_the_loss_and_judged_by_its_window_has_a_time(
+    con: Connection,
+) -> None:
+    """A single blow says how it killed by itself, and a fall or an unjudged death has no
+    blow to read."""
+    kinds = ("scripted", "one_shot", "fall", "unjudged", "burst")
+    put(con, "fights", fight(1))
+    put(
+        con, "death_kinds",
+        *(death(1, 11 + place, place + 1, 30_000, kind) for place, kind in enumerate(kinds)),
+        death(1, 16, 6, 30_000, before_loss=False),
+    )
+    put(
+        con, "damage_taken",
+        *(taken(1, place, 30_000, 11 + place, 900_000) for place in range(6)),
+    )
+
+    assert speeds(con) == [(15, 0, 1)]
+
+
+def test_a_death_s_detail_and_a_pull_s_loss_carry_the_time_it_took(con: Connection) -> None:
+    put(con, "fights", fight(1))
+    put(con, "death_kinds", death(1, 11, 1, 30_000), death(1, 12, 2, 40_000, is_loss=True))
+    put(con, "pull_reach", reach(1, "lost", 40_000))
+    put(con, "damage_taken", taken(1, 1, 39_600, 12, 800_000), taken(1, 2, 40_000, 12, 1))
+
+    for view in ("death_detail", "counted_deaths"):
+        assert con.execute(
+            f"SELECT death_order, took_ms, hits FROM {view} ORDER BY death_order"
+        ).fetchall() == [(1, None, None), (2, 400, 2)]
+    assert con.execute("SELECT loss_took_ms FROM boss_pulls").fetchall() == [(400,)]
+
+
 def test_defensive_states_are_pooled_per_player_and_ability_up_to_each_loss(
     con: Connection,
 ) -> None:
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_death_classes.py \
  tests/lab/test_judge.py \
  tests/lab/test_views.py
```

Expected, as observed file by file:

- `tests/lab/test_death_classes.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.death_classes'`
- `tests/lab/test_judge.py`: 2 failed, 22 passed, first with `_duckdb.BinderException: Binder Error: Referenced column "took_ms" not found in FROM clause!`. Failing: `test_the_time_a_death_took_agrees_with_its_stored_kind_at_the_window_s_edge`, in each of its cases
- `tests/lab/test_views.py`: 6 failed, 24 passed, first with `_duckdb.CatalogException: Catalog Error: Table with name death_speed does not exist!`. Failing: `test_a_death_has_no_time_when_too_little_was_taken_in_the_minute_before_it`, `test_a_death_s_detail_and_a_pull_s_loss_carry_the_time_it_took`, `test_a_death_took_as_long_as_the_last_seventy_percent_of_its_life_did`, `test_an_absorb_counts_in_the_life_taken_and_overkill_does_not`, `test_of_two_hits_at_one_instant_the_later_of_the_stream_is_the_nearer_the_death`, `test_only_a_death_counted_before_the_loss_and_judged_by_its_window_has_a_time`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/death_classes.py`:

````python
# ABOUTME: How a death came, as the lab's pages say it: a deadly mechanic, one shot, or how fast.
# ABOUTME: Pure: a stored kind and the time the last of the life took in, one class out.

from collections.abc import Iterable
from enum import StrEnum

from wowperf.domain.analysis.death_kinds import ONE_HIT_SHARE, WINDOW_MS, WINDOW_SHARE
from wowperf.domain.base import Frozen
from wowperf.lab.falls import LabKind

FAST_TENTHS = 10
"""A burst is under a second when its time, as the page writes it, is under this many tenths.
Damage that lands once a second gathers deaths at one second, which a line at 1 000 ms would
cut in two (design `2026-12-23-lab-readability-design.md` section 4.1)."""


class DeathClass(StrEnum):
    """What the pages say of a death. A burst is one of two classes, by its time."""

    SCRIPTED = "scripted"
    ONE_SHOT = "one_shot"
    UNDER_ONE = "under_one"
    ONE_TO_THREE = "one_to_three"
    OVER_THREE = "over_three"
    FALL = "fall"
    UNJUDGED = "unjudged"


CLASS_ORDER = tuple(DeathClass)
"""The order the pages draw the classes in: from what leaves no time to what leaves the most,
then the fall, then the unknown."""

BY_KIND = {
    LabKind.SCRIPTED: DeathClass.SCRIPTED,
    LabKind.ONE_SHOT: DeathClass.ONE_SHOT,
    LabKind.ATTRITION: DeathClass.OVER_THREE,
    LabKind.FALL: DeathClass.FALL,
    LabKind.UNJUDGED: DeathClass.UNJUDGED,
}


def _tenths(took_ms: int) -> int:
    """A time in tenths of a second, a half rounded up."""
    return (took_ms + 50) // 100


class DeathSpeed(Frozen):
    """How the last of a life went: in how many hits, and over how many seconds, to a tenth.
    `took` is None where those hits landed at the same instant."""

    hits: int
    took: str | None


def death_speed(took_ms: int | None, hits: int | None) -> DeathSpeed | None:
    """The speed of a death as the page writes it; None for a death with no time, as one judged
    on its killing blow alone."""
    if took_ms is None or hits is None:
        return None
    whole, tenth = divmod(_tenths(took_ms), 10)
    return DeathSpeed(hits=hits, took=f"{whole},{tenth}" if whole or tenth else None)


def death_class(kind: LabKind, took_ms: int | None) -> DeathClass:
    """The class of a death of the stored `kind` that took `took_ms`. The line at a second is
    drawn on the figure the page writes. A burst with no time is unknown, never guessed."""
    if kind is not LabKind.BURST:
        return BY_KIND[kind]
    if took_ms is None:
        return DeathClass.UNJUDGED
    return DeathClass.UNDER_ONE if _tenths(took_ms) < FAST_TENTHS else DeathClass.ONE_TO_THREE


class ClassCount(Frozen):
    death_class: DeathClass
    count: int


def class_counts(classes: Iterable[DeathClass], reads_falls: bool) -> tuple[ClassCount, ...]:
    """Every class with its count. The unknown only when some death is in it, and the fall
    only on a boss whose `[wipe_call]` reads falls."""
    found = list(classes)
    counts = tuple(ClassCount(death_class=each, count=found.count(each)) for each in CLASS_ORDER)
    hidden_at_zero = {DeathClass.UNJUDGED}
    if not reads_falls:
        hidden_at_zero.add(DeathClass.FALL)
    return tuple(c for c in counts if c.count or c.death_class not in hidden_at_zero)


def classes_found(classes: Iterable[DeathClass]) -> tuple[ClassCount, ...]:
    """The classes some death is in, each with its count: the parts of a bar, or a line."""
    return tuple(c for c in class_counts(classes, reads_falls=True) if c.count)


class ClassRules(Frozen):
    """The lines the classes are drawn at, as the pages state them."""

    one_hit_percent: int
    window_percent: int
    fast_seconds: int
    window_seconds: int


CLASS_RULES = ClassRules(
    one_hit_percent=round(100 * ONE_HIT_SHARE),
    window_percent=round(100 * WINDOW_SHARE),
    fast_seconds=FAST_TENTHS // 10,
    window_seconds=WINDOW_MS // 1000,
)
````

Modify `src/wowperf/lab/views.py`:

````diff
--- a/src/wowperf/lab/views.py
+++ b/src/wowperf/lab/views.py
@@ -1,6 +1,12 @@
 # ABOUTME: The lab's tested views: the stored judgements counted and joined, never re-judged.
 # ABOUTME: Deaths, killers, defensives, adds and damage at the loss; reach, phases, players.
 
+from wowperf.domain.analysis.death_kinds import WINDOW_SHARE
+
+SPEED_LOOK_BACK_MS = 60_000
+"""How long before a death the hits that took its life are looked for. Ten seconds misses a few
+slow deaths of the base (read 2026-12-23, over every counted death of it)."""
+
 VIEWS: dict[str, str] = {
     # One row per pull: its length, its roster deaths, those counted before the
     # loss, the loss's moment into the pull where it was lost, and why it was lost
@@ -17,14 +23,42 @@ LEFT JOIN death_kinds d ON d.report_code = f.report_code AND d.fight_id = f.figh
 GROUP BY f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty,
          f.kill, f.boss_percentage, f.start_ms, f.end_ms
 """,
-    # Every roster death with its player, its killing ability's name and its moment.
+    # How long a counted death took: the time over which the last of its life went, by the
+    # share and the damage the burst rule reads (`domain/analysis/death_kinds.py`), and how
+    # many hits took it. Read back from the death, the hits run to the one that makes the
+    # share. A death judged on its killing blow alone has no row, nor one whose last minute
+    # does not make the share.
+    "death_speed": f"""
+WITH taken AS (
+  SELECT d.report_code, d.fight_id, d.actor_id, d.ts, d.max_hit_points, d.ts - t.ts AS ago_ms,
+         row_number() OVER latest AS hits,
+         sum(coalesce(t.amount, 0) + coalesce(t.absorbed, 0)) OVER latest AS lost
+  FROM death_kinds d
+  JOIN damage_taken t
+    ON t.report_code = d.report_code AND t.fight_id = d.fight_id AND t.target_id = d.actor_id
+   AND t.ts BETWEEN d.ts - {SPEED_LOOK_BACK_MS} AND d.ts
+  WHERE d.before_loss AND d.kind IN ('burst', 'attrition')
+  WINDOW latest AS (
+    PARTITION BY d.report_code, d.fight_id, d.actor_id, d.ts ORDER BY t.ts DESC, t.seq DESC
+  )
+)
+SELECT report_code, fight_id, actor_id, ts, min(ago_ms) AS took_ms, min(hits) AS hits
+FROM taken
+WHERE lost >= {WINDOW_SHARE}::DOUBLE * max_hit_points
+GROUP BY report_code, fight_id, actor_id, ts
+""",
+    # Every roster death with its player, its killing ability's name and its moment, and how
+    # long it took.
     "death_detail": """
 SELECT d.report_code, d.fight_id, f.side, f.encounter_id, f.difficulty, d.actor_id,
        p.name, p.server, p.class_name, p.role, d.death_order, d.ts, d.ts - f.start_ms AS at_ms,
        d.before_loss, d.is_loss, d.kind, d.killing_ability_id, a.name AS ability_name,
-       d.max_hit_points, d.killing_hit, d.window_damage
+       d.max_hit_points, d.killing_hit, d.window_damage, s.took_ms, s.hits
 FROM death_kinds d
 JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
+LEFT JOIN death_speed s
+  ON s.report_code = d.report_code AND s.fight_id = d.fight_id
+ AND s.actor_id = d.actor_id AND s.ts = d.ts
 LEFT JOIN players p
   ON p.report_code = d.report_code AND p.fight_id = d.fight_id AND p.actor_id = d.actor_id
 LEFT JOIN abilities a
@@ -77,7 +111,8 @@ GROUP BY x.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server,
 SELECT w.report_code, w.fight_id, w.side, w.encounter_id, w.boss_name, w.difficulty, w.kill,
        w.boss_percentage, w.start_ms, w.end_ms, w.deaths_before_loss, w.loss_reason,
        f.report_start_ms, f.last_phase, r.outcome, r.reach_ms, r.phase_id, r.phase_name,
-       r.since_phase_ms, l.kind AS loss_kind, l.ability_name AS loss_ability
+       r.since_phase_ms, l.kind AS loss_kind, l.took_ms AS loss_took_ms,
+       l.ability_name AS loss_ability
 FROM wipe_summary w
 JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
 JOIN pull_reach r ON r.report_code = w.report_code AND r.fight_id = w.fight_id
@@ -99,7 +134,8 @@ GROUP BY w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phas
     # unpressed at it: the death card's state, judged at load and only read here.
     "counted_deaths": """
 SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.actor_id, d.name,
-       d.server, d.role, d.death_order, d.at_ms, d.kind, d.killing_ability_id, d.ability_name,
+       d.server, d.role, d.death_order, d.at_ms, d.kind, d.took_ms, d.hits,
+       d.killing_ability_id, d.ability_name,
        EXISTS (
          SELECT 1 FROM death_defensives x
          WHERE x.report_code = d.report_code AND x.fight_id = d.fight_id
````

- [ ] **Step 4: Run the check**

The commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,356 passed over the pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/death_classes.py \
  src/wowperf/lab/views.py \
  tests/lab/rows.py \
  tests/lab/test_death_classes.py \
  tests/lab/test_judge.py \
  tests/lab/test_views.py
```

Commit message:

```
Tell how long each death took, and class deaths by it

The burst rule files nearly every death under one name, which teaches
nothing. The time the last of the life took is already in the damage the
rule reads: a view gives it, and the stored kinds stay as they are.
```

### Task 3: The night page says how each death came

« Ce qui tue avant la perte » draws one bar per ability, cut by class, with each count written in its
segment. « Les pulls » says how the first death came, « One-shot, 140 % d'une vie » or « 4 coups en
0,3 s », and a mark's tooltip says the same. Each class of the legend states its rule.

**Files:**
- Modify: `src/wowperf/lab/night.py`, `src/wowperf/lab/night_model.py`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/render.py`, `src/wowperf/lab/pages/theme.css`
- Test: `tests/lab/test_kit.py`, `tests/lab/test_night_model.py`, `tests/lab/test_night_page.py`, `tests/lab/test_night_read.py`

**Interfaces:**
- Consumes: `death_class`, `death_speed`, `class_counts`, `classes_found`, `CLASS_RULES`, and
  `took_ms` and `hits` of `death_detail` (Task 2); `ask` and `value` (Task 1).
- Produces:
  - `DeathFacts` gains `ability_id`, `took_ms`, `hits` and the property `death_class`; `Mark` holds
      `death_class` and `speed` in place of `kind`; `KillerRow.classes`; `NightPage.classes`
  - `KillerFacts` and `NightRows.killers` go: the bars are counted from the deaths
  - kit macros `class_label`, `class_rule`, `class_name`, `class_legend`, `class_tips(classes)`,
      `class_part`, `class_bar(counts, width)`, `class_line(counts)`, `hits(speed)`, `how(mark)`, and
      `mark(tip_id, left, death_class, label, emphasis)`; the template global `class_rules`
  - the theme's colours `k-<class>`, and the ids `tip-c-<class>`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_kit.py`:

````diff
--- a/tests/lab/test_kit.py
+++ b/tests/lab/test_kit.py
@@ -16,6 +16,7 @@ from wowperf.lab.boss_model import (
     TargetLine,
     build_boss_page,
 )
+from wowperf.lab.death_classes import DeathClass, classes_found
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import Badge, Spread
 from wowperf.lab.mechanics import MECHANICS
@@ -112,7 +113,7 @@ def test_a_tooltip_is_written_hidden_around_what_the_page_gives_it() -> None:
 
 def test_a_mark_is_placed_coloured_focusable_and_names_its_tooltip() -> None:
     html = rendered(
-        '{{ kit.mark("tip-d1-1", 12.5, k, "<Emberkin>, 0:30", true) }}', k=LabKind.ONE_SHOT
+        '{{ kit.mark("tip-d1-1", 12.5, c, "<Emberkin>, 0:30", true) }}', c=DeathClass.ONE_SHOT
     )
     assert html == (
         '<span class="dt k-one_shot loss" style="left:12.5%" tabindex="0" role="img" '
@@ -120,10 +121,35 @@ def test_a_mark_is_placed_coloured_focusable_and_names_its_tooltip() -> None:
     )
 
 
-def test_a_bar_is_as_wide_as_its_share_of_the_largest() -> None:
-    html = rendered('{{ kit.bar("Venom Bolt", 50.0, 3) }}')
-    assert '<span class="b" style="width:50.0%"></span>' in html
-    assert '<span class="v">3</span>' in html
+@pytest.mark.parametrize(
+    ("death_class", "name"),
+    [
+        (DeathClass.SCRIPTED, "Mécanique mortelle"),
+        (DeathClass.ONE_SHOT, "One-shot"),
+        (DeathClass.UNDER_ONE, "En moins d'1 s"),
+        (DeathClass.ONE_TO_THREE, "En 1 à 3 s"),
+        (DeathClass.OVER_THREE, "En plus de 3 s"),
+        (DeathClass.FALL, "Chute"),
+        (DeathClass.UNJUDGED, "Indéterminé"),
+    ],
+)
+def test_each_class_of_death_has_its_name_and_its_rule(
+    death_class: DeathClass, name: str
+) -> None:
+    assert rendered("{{ kit.class_label(c) }}", c=death_class) == name
+    assert rendered("{{ kit.class_rule(c) }}", c=death_class).endswith(".")
+
+
+def test_a_bar_of_classes_is_cut_by_their_counts_each_written_and_named() -> None:
+    counts = classes_found([DeathClass.FALL, DeathClass.UNDER_ONE, DeathClass.UNDER_ONE])
+
+    assert rendered("{{ kit.class_bar(c, 50.0) }}", c=counts) == (
+        '<span class="sb" style="width:50.0%">'
+        '<span class="sg k-under_one" style="flex:2" role="img" '
+        'aria-label="En moins d\'1 s, 2" data-tip="tip-c-under_one">2</span>'
+        '<span class="sg k-fall" style="flex:1" role="img" aria-label="Chute, 1" '
+        'data-tip="tip-c-fall">1</span></span>'
+    )
 
 
 @pytest.mark.parametrize(
@@ -179,21 +205,64 @@ def test_figures_are_centred_text_is_not_and_every_row_is_told_from_the_next() -
     assert found["tbody tr[data-tip]:hover td"] == "background:var(--line)"
 
 
-def test_the_theme_loads_no_font_and_colours_every_kind() -> None:
+def test_the_theme_loads_no_font() -> None:
     theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
     assert "Figtree" not in theme
     assert "url(" not in theme
-    for kind in LabKind:
-        assert f".k-{kind.value}{{" in theme
 
 
-def test_the_fall_is_coloured_as_the_palette_validator_passed_it() -> None:
-    """Slot 4 of the reference palette, validated light and dark against the four coloured
-    kinds on 2026-12-20. Another colour is validated again before it replaces this one."""
+CLASS_COLOURS = {
+    DeathClass.SCRIPTED: ("--k7", "#6a4ce2", "#9887ef"),
+    DeathClass.ONE_SHOT: ("--k2", "#f47230", "#e76624"),
+    DeathClass.UNDER_ONE: ("--k1", "#257de0", "#4f97e8"),
+    DeathClass.ONE_TO_THREE: ("--k5", "#84b9f3", "#1c63c0"),
+    DeathClass.OVER_THREE: ("--k3", "#00b894", "#00a888"),
+    DeathClass.FALL: ("--k4", "#f2a600", "#d28e05"),
+    DeathClass.UNJUDGED: ("--ink2", "#5b6370", "#a0a7b2"),
+}
+"""Each class's colour, light and dark, the unknown's being the secondary ink. The six hues were
+validated against one another in both themes on 2026-12-23; another is validated again before it
+replaces one of these."""
+
+
+def test_the_classes_are_coloured_as_the_palette_validator_passed_them() -> None:
     theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
 
-    assert "--k4:light-dark(#f2a600,#d28e05)" in theme
-    assert ".k-fall{background:var(--k4)}" in theme
+    assert set(CLASS_COLOURS) == set(DeathClass)
+    for death_class, (name, light, dark) in CLASS_COLOURS.items():
+        assert f"{name}:light-dark({light},{dark})" in theme
+        assert f".k-{death_class.value}{{background:var({name})}}" in theme
+
+
+def luminance(colour: str) -> float:
+    """The relative luminance of a colour, as WCAG 2 defines it."""
+    parts = [int(colour[at:at + 2], 16) / 255 for at in (1, 3, 5)]
+    red, green, blue = (
+        part / 12.92 if part <= 0.03928 else ((part + 0.055) / 1.055) ** 2.4 for part in parts
+    )
+    return 0.2126 * red + 0.7152 * green + 0.0722 * blue
+
+
+@pytest.mark.parametrize("death_class", list(DeathClass))
+@pytest.mark.parametrize("theme_index", [0, 1])
+def test_a_count_reads_on_the_colour_of_its_class(
+    death_class: DeathClass, theme_index: int
+) -> None:
+    """At least 4.5 to 1, what small text needs: the ink a segment sets for its class, or the
+    one every segment shares."""
+    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
+    own = re.search(
+        rf"\.sg\.k-{death_class.value}\b[^{{]*{{color:light-dark\((#\w+),(#\w+)\)}}", theme
+    )
+    shared = re.search(r"\.sg{[^}]*color:(#\w+)", theme)
+    assert shared is not None
+    ink = own.group(theme_index + 1) if own else shared.group(1)
+    ink = "#ffffff" if ink == "#fff" else ink
+    levels = sorted(
+        (luminance(ink), luminance(CLASS_COLOURS[death_class][theme_index + 1])), reverse=True
+    )
+
+    assert (levels[0] + 0.05) / (levels[1] + 0.05) >= 4.5
 
 
 def test_the_nights_are_coloured_as_the_palette_validator_passed_them() -> None:
@@ -211,7 +280,7 @@ def test_the_nights_are_coloured_as_the_palette_validator_passed_them() -> None:
 def test_the_kills_are_coloured_as_the_palette_validator_passed_them() -> None:
     """Blue for the kills nearest our level, a paler blue for the fastest of them, validated
     light and dark against the nights' magenta and green and against each other on
-    2026-12-21. The blue is the burst's: no other hue of the palette passed."""
+    2026-12-21. No other hue of the palette passed."""
     theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
 
     assert "--kr:light-dark(#257de0,#338ced)" in theme
````

Modify `tests/lab/test_night_model.py`:

````diff
--- a/tests/lab/test_night_model.py
+++ b/tests/lab/test_night_model.py
@@ -6,12 +6,11 @@ from datetime import UTC, datetime
 
 import pytest
 
+from wowperf.lab.death_classes import ClassCount, DeathClass, DeathSpeed
 from wowperf.lab.falls import LabKind, LossReason
 from wowperf.lab.figures import Spread
 from wowperf.lab.night_model import (
     DeathFacts,
-    KillerFacts,
-    KindCount,
     NightRows,
     PooledFacts,
     PullFacts,
@@ -49,14 +48,21 @@ def death_facts(
     *,
     player: str = "Emberkin",
     ability: str | None = "Venom Bolt",
+    ability_id: int | None = 900,
     is_loss: bool = False,
     life: int | None = 1_000_000,
+    speed: tuple[int, int] | None = None,
 ) -> DeathFacts:
+    """A death of `kind`; a burst or an attrition took `speed`, its milliseconds and its hits,
+    by default one that its kind allows."""
+    if speed is None and kind in (LabKind.BURST, LabKind.ATTRITION):
+        speed = (300, 4) if kind is LabKind.BURST else (4_200, 6)
+    took_ms, hits = speed or (None, None)
     return DeathFacts(
         fight_id=fight_id, order=order, at_ms=at_s * 1000, is_loss=is_loss, kind=kind,
-        player=player, ability=ability, max_hit_points=life,
-        killing_hit=None if life is None else 400_000,
-        window_damage=None if life is None else 800_000,
+        player=player, ability=ability, ability_id=None if ability is None else ability_id,
+        max_hit_points=life, killing_hit=None if life is None else 400_000,
+        window_damage=None if life is None else 800_000, took_ms=took_ms, hits=hits,
     )
 
 
@@ -71,7 +77,6 @@ def pooled(
 def night_rows(
     pulls: Sequence[PullFacts] = (),
     deaths: Sequence[DeathFacts] = (),
-    killers: Sequence[KillerFacts] = (),
     pooled_rows: Sequence[PooledFacts] = (),
     report_start_ms: int | None = NIGHT_MS,
     suicide: Suicide | None = None,
@@ -79,8 +84,8 @@ def night_rows(
 ) -> NightRows:
     return NightRows(
         report_code="abc123", boss="Ula'tek", difficulty=5, report_start_ms=report_start_ms,
-        pulls=tuple(pulls), deaths=tuple(deaths), killers=tuple(killers),
-        pooled=tuple(pooled_rows), left_out=(), suicide=suicide, lead_ms=lead_ms,
+        pulls=tuple(pulls), deaths=tuple(deaths), pooled=tuple(pooled_rows), left_out=(),
+        suicide=suicide, lead_ms=lead_ms,
     )
 
 
@@ -130,6 +135,17 @@ def test_each_counted_death_is_a_mark_at_its_moment_with_its_shares_of_a_life()
     ]
 
 
+def test_a_mark_says_how_its_death_came() -> None:
+    marks = build_night_page(a_night()).pulls[0].marks
+
+    assert [(mark.death_class, mark.speed) for mark in marks] == [
+        (DeathClass.UNDER_ONE, DeathSpeed(hits=4, took="0,3")),
+        (DeathClass.OVER_THREE, DeathSpeed(hits=6, took="4,2")),
+        (DeathClass.UNDER_ONE, DeathSpeed(hits=4, took="0,3")),
+        (DeathClass.ONE_SHOT, None),
+    ]
+
+
 def test_a_death_whose_life_was_never_read_has_no_shares() -> None:
     rows = night_rows(
         pulls=[pull_facts(1, start_s=0, length_s=100)],
@@ -153,52 +169,44 @@ def test_a_night_with_no_death_and_no_wipe_has_no_such_figures() -> None:
     assert (figures.first_death, figures.lost_at, figures.best_wipe) == (None, None, None)
 
 
-def test_kinds_are_counted_in_a_fixed_order_and_the_unknown_only_when_it_occurs() -> None:
-    page = build_night_page(a_night())
-    assert page.kind_counts == (
-        KindCount(kind=LabKind.SCRIPTED, count=1),
-        KindCount(kind=LabKind.ONE_SHOT, count=1),
-        KindCount(kind=LabKind.BURST, count=2),
-        KindCount(kind=LabKind.ATTRITION, count=1),
-    )
-    with_unknown = night_rows(deaths=[death_facts(1, 1, 10, LabKind.UNJUDGED, life=None)])
-    assert build_night_page(with_unknown).kind_counts[-1] == KindCount(
-        kind=LabKind.UNJUDGED, count=1
+def test_the_night_s_deaths_are_counted_by_class() -> None:
+    assert build_night_page(a_night()).classes == (
+        ClassCount(death_class=DeathClass.SCRIPTED, count=1),
+        ClassCount(death_class=DeathClass.ONE_SHOT, count=1),
+        ClassCount(death_class=DeathClass.UNDER_ONE, count=2),
+        ClassCount(death_class=DeathClass.ONE_TO_THREE, count=0),
+        ClassCount(death_class=DeathClass.OVER_THREE, count=1),
     )
 
 
-def test_killing_abilities_come_largest_first_with_their_kinds() -> None:
-    killers = [
-        KillerFacts(ability="Acidic Expulsion", scripted=0, one_shot=1, burst=0, attrition=0,
-                    fall=0, unjudged=0),
-        KillerFacts(ability="Venom Bolt", scripted=0, one_shot=0, burst=3, attrition=1,
-                    fall=0, unjudged=0),
+def test_killing_abilities_come_largest_first_with_their_classes() -> None:
+    deaths = [
+        death_facts(1, 1, 10, LabKind.ONE_SHOT, ability="Acidic Expulsion", ability_id=901),
+        *(death_facts(2, order, 10 * order) for order in (1, 2, 3)),
+        death_facts(2, 4, 40, LabKind.BURST, speed=(1_800, 5)),
     ]
-    rows = build_night_page(night_rows(killers=killers)).killers
+    rows = build_night_page(night_rows(deaths=deaths)).killers
+
     assert [(row.ability, row.deaths, row.width) for row in rows] == [
         ("Venom Bolt", 4, 100.0), ("Acidic Expulsion", 1, 25.0)
     ]
-    assert rows[0].kinds == (
-        KindCount(kind=LabKind.BURST, count=3), KindCount(kind=LabKind.ATTRITION, count=1)
+    assert rows[0].classes == (
+        ClassCount(death_class=DeathClass.UNDER_ONE, count=3),
+        ClassCount(death_class=DeathClass.ONE_TO_THREE, count=1),
     )
 
 
 @pytest.mark.parametrize("reverse", [False, True])
-def test_killers_alike_in_count_and_label_come_in_the_order_of_their_ids_null_first(
-    reverse: bool,
-) -> None:
-    # Each killer has one death of its own kind, so the page shows which row is which.
-    killers = [
-        KillerFacts(ability="capacité non nommée", ability_id=None, scripted=1, one_shot=0,
-                    burst=0, attrition=0, fall=0, unjudged=0),
-        KillerFacts(ability="capacité non nommée", ability_id=5, scripted=0, one_shot=1,
-                    burst=0, attrition=0, fall=0, unjudged=0),
-        KillerFacts(ability="capacité non nommée", ability_id=9, scripted=0, one_shot=0,
-                    burst=1, attrition=0, fall=0, unjudged=0),
+def test_killers_alike_in_count_and_label_come_in_the_order_of_their_ids(reverse: bool) -> None:
+    # Each ability has one death of its own class, so the page shows which row is which.
+    deaths = [
+        death_facts(1, 1, 10, LabKind.SCRIPTED, ability_id=5),
+        death_facts(1, 2, 20, LabKind.ONE_SHOT, ability_id=9),
     ]
-    rows = build_night_page(night_rows(killers=killers[::-1] if reverse else killers)).killers
-    assert [row.kinds[0].kind for row in rows] == [
-        LabKind.SCRIPTED, LabKind.ONE_SHOT, LabKind.BURST
+    rows = build_night_page(night_rows(deaths=deaths[::-1] if reverse else deaths)).killers
+
+    assert [row.classes[0].death_class for row in rows] == [
+        DeathClass.SCRIPTED, DeathClass.ONE_SHOT
     ]
 
 
@@ -261,67 +269,46 @@ def test_a_pull_states_why_it_was_lost() -> None:
     ]
 
 
-def test_falls_are_counted_after_attrition_on_a_boss_whose_entry_reads_them() -> None:
-    rows = night_rows(
-        deaths=[death_facts(1, 1, 10), death_facts(1, 2, 20, LabKind.FALL, ability=None)],
-        suicide=Suicide.FALL, lead_ms=15_000,
-    )
-
-    assert build_night_page(rows).kind_counts == (
-        KindCount(kind=LabKind.SCRIPTED, count=0),
-        KindCount(kind=LabKind.ONE_SHOT, count=0),
-        KindCount(kind=LabKind.BURST, count=1),
-        KindCount(kind=LabKind.ATTRITION, count=0),
-        KindCount(kind=LabKind.FALL, count=1),
-    )
-
-
 def test_a_boss_whose_entry_reads_falls_shows_the_fall_even_at_zero() -> None:
-    rows = night_rows(deaths=[death_facts(1, 1, 10)], suicide=Suicide.FALL, lead_ms=15_000)
+    fell = death_facts(1, 2, 20, LabKind.FALL, ability=None)
+    for deaths, count in (([death_facts(1, 1, 10)], 0), ([death_facts(1, 1, 10), fell], 1)):
+        rows = night_rows(deaths=deaths, suicide=Suicide.FALL, lead_ms=15_000)
 
-    assert KindCount(kind=LabKind.FALL, count=0) in build_night_page(rows).kind_counts
+        assert build_night_page(rows).classes[-1] == ClassCount(
+            death_class=DeathClass.FALL, count=count
+        )
 
 
 def test_a_boss_without_an_entry_shows_no_fall() -> None:
-    kinds = [count.kind for count in build_night_page(a_night()).kind_counts]
+    classes = [count.death_class for count in build_night_page(a_night()).classes]
 
-    assert LabKind.FALL not in kinds
+    assert DeathClass.FALL not in classes
 
 
 def test_falls_get_a_bar_of_their_own_apart_from_the_unnamed_abilities() -> None:
-    killers = [
-        KillerFacts(ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=3,
-                    unjudged=1),
-        KillerFacts(ability="Venom Bolt", scripted=0, one_shot=0, burst=2, attrition=0,
-                    fall=0, unjudged=0),
+    fell = [death_facts(1, order, order, LabKind.FALL, ability=None) for order in (1, 2, 3)]
+    deaths = [
+        *fell,
+        death_facts(2, 1, 10), death_facts(2, 2, 20),
+        death_facts(3, 1, 10, LabKind.UNJUDGED, ability=None, life=None),
     ]
-    rows = build_night_page(night_rows(killers=killers)).killers
+    rows = build_night_page(night_rows(deaths=deaths)).killers
 
     assert [(row.ability, row.is_fall, row.deaths, row.width) for row in rows] == [
         (None, True, 3, 100.0), ("Venom Bolt", False, 2, 66.67), (None, False, 1, 33.33)
     ]
-    assert rows[0].kinds == (KindCount(kind=LabKind.FALL, count=3),)
-    assert rows[2].kinds == (KindCount(kind=LabKind.UNJUDGED, count=1),)
-
-
-def test_a_killer_row_holding_only_falls_gives_the_falls_bar_and_no_empty_unnamed_one() -> None:
-    killers = [
-        KillerFacts(ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=3,
-                    unjudged=0),
-    ]
-    rows = build_night_page(night_rows(killers=killers)).killers
-
-    assert [(row.ability, row.is_fall, row.deaths) for row in rows] == [(None, True, 3)]
+    assert rows[0].classes == (ClassCount(death_class=DeathClass.FALL, count=3),)
+    assert rows[2].classes == (ClassCount(death_class=DeathClass.UNJUDGED, count=1),)
 
 
 def test_a_falls_bar_comes_before_an_unnamed_bar_of_the_same_count() -> None:
-    killers = [
-        KillerFacts(ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=2,
-                    unjudged=2),
+    deaths = [
+        death_facts(1, 1, 10, LabKind.UNJUDGED, ability=None, life=None),
+        death_facts(1, 2, 20, LabKind.FALL, ability=None),
     ]
-    rows = build_night_page(night_rows(killers=killers)).killers
+    rows = build_night_page(night_rows(deaths=deaths)).killers
 
-    assert [(row.is_fall, row.deaths) for row in rows] == [(True, 2), (False, 2)]
+    assert [(row.is_fall, row.deaths) for row in rows] == [(True, 1), (False, 1)]
 
 
 def test_the_fall_and_call_lines_the_page_states_come_from_the_code_that_applies_them() -> None:
````

Modify `tests/lab/test_night_page.py`:

````diff
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -12,7 +12,7 @@ from tests.lab.test_night_model import a_night, death_facts, night_rows, pooled,
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.lab.falls import LabKind, LossReason
 from wowperf.lab.night import bosses_in, read_night
-from wowperf.lab.night_model import KillerFacts, NightRows, build_night_page
+from wowperf.lab.night_model import NightRows, build_night_page
 from wowperf.lab.store import connect
 from wowperf.lab.wipe_calls import Suicide
 
@@ -37,15 +37,6 @@ def rich_rows() -> NightRows:
             *base.deaths,
             death_facts(4, 1, 20, LabKind.UNJUDGED, ability=None, life=None),
         ),
-        "killers": (
-            KillerFacts(
-                ability="Venom Bolt", scripted=1, one_shot=1, burst=2, attrition=1, fall=0,
-                unjudged=0
-            ),
-            KillerFacts(
-                ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=0, unjudged=1
-            ),
-        ),
         "pooled": (
             pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=2),
             pooled("Emberkin", "healthstone", group="consumable", deaths=2, pressed=1, ready=1),
@@ -56,8 +47,8 @@ def rich_rows() -> NightRows:
 
 def falls_rows() -> NightRows:
     """The richer night on a boss whose entry reads falls: a fifth pull lost at the call
-    after a fall counted as a cause, and the night's unnamed deaths in one killer row,
-    one fall and one unjudged, as the view gives them."""
+    after a fall counted as a cause, and two deaths that name no ability, that fall and one
+    the log cannot judge."""
     base = rich_rows()
     return base.model_copy(update={
         "suicide": Suicide.FALL,
@@ -73,12 +64,6 @@ def falls_rows() -> NightRows:
             *base.deaths,
             death_facts(5, 1, 150, LabKind.FALL, player="Stonewake", ability=None, life=None),
         ),
-        "killers": (
-            base.killers[0],
-            KillerFacts(
-                ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=1, unjudged=1
-            ),
-        ),
     })
 
 
@@ -143,8 +128,11 @@ def test_the_page_is_in_french() -> None:
 def test_the_richer_night_reaches_every_branch_the_french_check_reads() -> None:
     html = page_html()
     text = visible_text(html)
-    assert "capacité non nommée" in text
-    for label in ("scripté", "one-shot", "burst", "usure", "non jugé"):
+    assert "capacité non nommée" in text and "Capacité non nommée" in text
+    for label in (
+        "Mécanique mortelle", "One-shot", "En moins d'1 s", "En 1 à 3 s", "En plus de 3 s",
+        "Indéterminé",
+    ):
         assert label in text
     assert "potion de soins" in text and "pierre de soins" in text
     assert "wipe</b>" in html and "boss à" in text
@@ -203,12 +191,75 @@ def test_a_pull_s_tooltip_lists_its_counted_deaths_and_its_loss() -> None:
     assert tip is not None
     assert "Perdu à 1:03" in tip.group(1)
     assert "1:03 Emberkin : Venom Bolt (one-shot)" in tip.group(1)
+    assert "0:30 Emberkin : Venom Bolt (en moins d'1 s)" in tip.group(1)
+
+
+def test_a_mark_s_tooltip_says_how_the_death_came() -> None:
+    html = page_html()
+
+    assert "Venom Bolt · en moins d'1 s<br>4 coups en 0,3 s<br>Coup fatal : 40 % d'une vie" in (
+        tip_text(html, "tip-d1-1")
+    )
+    # A one-shot is told by its blow alone: no count of hits, no time.
+    assert "Venom Bolt · one-shot<br>Coup fatal : 40 % d'une vie" in tip_text(html, "tip-d1-4")
+
+
+def first_deaths(html: str) -> list[str]:
+    """What « Les pulls » writes under « Comment », row by row."""
+    cells = re.findall(r'<td data-l="Comment">(.*?)</td>', html, flags=re.S)
+    return [re.sub(r"<[^>]+>", "", cell) for cell in cells]
+
+
+def test_the_pulls_say_how_their_first_death_came() -> None:
+    """The first pull's took time, the second has none, the third is a deadly mechanic, the
+    fourth cannot be judged."""
+    assert first_deaths(page_html()) == [
+        "4 coups en 0,3 s", "—", "Mécanique mortelle, 40 % d'une vie", "Indéterminé"
+    ]
+    assert first_deaths(falls_html())[-1] == "Chute"
+
+
+def test_a_first_death_of_several_hits_at_once_or_of_one_has_no_time_to_state() -> None:
+    pulls = [pull_facts(number, start_s=number * 500, length_s=100) for number in (1, 2)]
+    deaths = [
+        death_facts(1, 1, 10, speed=(0, 3)), death_facts(2, 1, 10, speed=(120, 1)),
+    ]
+
+    assert first_deaths(night_html(night_rows(pulls=pulls, deaths=deaths))) == [
+        "3 coups au même instant", "1 coup"
+    ]
+
+
+def test_each_killing_ability_is_one_bar_cut_by_class_with_its_counts_written() -> None:
+    html = page_html()
+    killers = html[html.index('id="tueurs"'):html.index('id="pulls"')]
+    bars = re.findall(r'<div class="kr"><span>(.*?)</span>(.*?)</div>', killers, flags=re.S)
+    drawn = [
+        (name, re.findall(r'class="sg k-(\w+)" style="flex:(\d+)"[^>]*>(\d+)<', bar))
+        for name, bar in bars
+    ]
+
+    assert drawn == [
+        ("Venom Bolt", [("scripted", "1", "1"), ("one_shot", "1", "1"), ("under_one", "2", "2"),
+                        ("over_three", "1", "1")]),
+        ("Capacité non nommée", [("unjudged", "1", "1")]),
+    ]
+    assert 'aria-label="En moins d\'1 s, 2"' in killers
+
+
+def test_each_class_of_the_legend_states_its_rule() -> None:
+    html = page_html()
+
+    assert "Un seul coup d'au moins 80 % d'une vie." in tip_text(html, "tip-c-one_shot")
+    assert "70 % d'une vie partis en 1 à 3 s." in tip_text(html, "tip-c-one_to_three")
+    # A longer death is not said to have been survivable (design section 9).
+    assert "Le temps seul ne dit pas" in tip_text(html, "tip-c-one_to_three")
 
 
 def test_the_method_states_the_lines_the_code_applies() -> None:
     text = visible_text(page_html())
     assert "80 % d'une vie" in text
-    assert "70 % d'une vie encaissés dans les 3 dernières secondes" in text
+    assert "les derniers 70 % d'une vie, absorbé compris, excès non compris" in text
     assert "4e mort" in text
 
 
@@ -229,17 +280,19 @@ def test_the_method_says_the_killing_blow_alone_makes_a_one_shot() -> None:
     assert "un seul coup" not in text
 
 
-def test_the_method_names_each_reason_a_death_is_unjudged() -> None:
+def test_the_method_does_not_say_a_slower_death_could_be_avoided() -> None:
     text = visible_text(page_html())
     assert (
-        "La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui "
-        "qu'elle nomme, ou il n'a jamais lu la vie du joueur" in text
+        "Ce temps dit à quelle vitesse la mort est venue, pas si elle pouvait être évitée." in text
     )
 
 
-def test_the_method_dates_the_burst_observation_to_the_night_it_was_measured_on() -> None:
+def test_the_method_names_each_reason_a_death_is_unknown() -> None:
     text = visible_text(page_html())
-    assert "Sur la soirée du 17 décembre, le burst était le cas courant" in text
+    assert (
+        "La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui "
+        "qu'elle nomme, ou il n'a jamais lu la vie du joueur" in text
+    )
 
 
 def test_a_night_with_nothing_to_count_still_renders() -> None:
@@ -273,15 +326,16 @@ def test_the_legend_names_the_fall_on_a_boss_whose_entry_reads_falls() -> None:
     legend = re.search(r'<p class="legend">(.*?)</p>', falls_html(), flags=re.S)
 
     assert legend is not None
-    assert '<i class="sw k-fall"></i>chute 1' in legend.group(1)
+    assert '<i class="sw k-fall"></i>' in legend.group(1)
+    assert 'data-tip="tip-c-fall">Chute</span> <b>1</b>' in legend.group(1)
 
 
 def test_falls_have_a_bar_of_their_own_naming_no_killing_blow() -> None:
     html = falls_html()
     killers = html[html.index('id="tueurs"'):html.index('id="pulls"')]
 
-    assert "chute, aucun coup fatal nommé" in killers
-    assert "capacité non nommée" in killers
+    assert "Chute, aucun coup fatal nommé" in killers
+    assert "Capacité non nommée" in killers
 
 
 def test_a_fall_names_no_killing_blow_wherever_its_death_is_listed() -> None:
@@ -289,7 +343,9 @@ def test_a_fall_names_no_killing_blow_wherever_its_death_is_listed() -> None:
 
     assert "aucun coup fatal nommé · chute" in tip_text(html, "tip-d5-1")
     assert "2:30 Stonewake : aucun coup fatal nommé (chute)" in tip_text(html, "tip-p5")
-    assert "2:30 Stonewake, aucun coup fatal nommé (chute)" in visible_text(html)
+    row = html[html.index('<tr data-tip="tip-p5">'):]
+    assert '<td data-l="Première mort">2:30 Stonewake</td>' in row
+    assert '<td data-l="Tué par">aucun coup fatal nommé</td>' in row
 
 
 def test_the_note_states_the_call_on_a_boss_whose_entry_reads_falls() -> None:
@@ -320,7 +376,7 @@ def test_the_method_reads_the_lead_from_the_boss_s_entry() -> None:
     assert "de 15 secondes au plus" not in text
 
 
-def test_the_unjudged_item_keeps_its_wording_on_a_boss_whose_entry_reads_falls() -> None:
+def test_the_unknown_item_keeps_its_wording_on_a_boss_whose_entry_reads_falls() -> None:
     assert (
         "La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui "
         "qu'elle nomme, ou il n'a jamais lu la vie du joueur" in visible_text(falls_html())
@@ -330,7 +386,7 @@ def test_the_unjudged_item_keeps_its_wording_on_a_boss_whose_entry_reads_falls()
 def test_a_boss_without_an_entry_has_no_fall_and_no_call_on_its_page() -> None:
     text = visible_text(page_html())
 
-    assert "chute" not in text
+    assert "chute" not in text.lower()
     assert "Appel du wipe" not in text
     assert "appel" not in text
 
````

Modify `tests/lab/test_night_read.py`:

````diff
--- a/tests/lab/test_night_read.py
+++ b/tests/lab/test_night_read.py
@@ -6,8 +6,9 @@ from pathlib import Path
 
 import pytest
 
-from tests.lab.rows import CODE, ENCOUNTER, ability, death, fight, player, put, state
+from tests.lab.rows import CODE, ENCOUNTER, ability, death, fight, player, put, state, taken
 from wowperf.lab.database import Connection
+from wowperf.lab.death_classes import DeathClass
 from wowperf.lab.falls import LabKind, LossReason
 from wowperf.lab.night import BossPulls, bosses_in, choose_boss, read_night
 from wowperf.lab.night_model import build_night_page
@@ -94,28 +95,46 @@ def test_the_night_reads_our_pulls_of_the_boss_at_its_first_difficulty(con: Conn
     assert [(d.fight_id, d.order, d.player, d.kind) for d in rows.deaths] == [
         (1, 1, "Emberkin", LabKind.BURST), (1, 2, "Stonewake", LabKind.ONE_SHOT)
     ]
-    assert [(k.ability, k.burst, k.one_shot) for k in rows.killers] == [("Venom Bolt", 1, 1)]
+    assert {(d.ability, d.ability_id) for d in rows.deaths} == {("Venom Bolt", 900)}
     assert [(p.player, p.ability, p.ready) for p in rows.pooled] == [("Emberkin", "Ice Block", 1)]
 
 
+def test_a_death_is_read_with_the_time_it_took_and_the_hits_that_took_it(
+    con: Connection,
+) -> None:
+    a_night(con)
+    put(
+        con, "damage_taken",
+        taken(1, 1, 28_800, 11, 400_000), taken(1, 2, 30_000, 11, 400_000),
+        taken(1, 3, 41_000, 12, 900_000),
+    )
+    burst, one_shot = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3)).deaths
+
+    assert (burst.took_ms, burst.hits, burst.death_class) == (1_200, 2, DeathClass.ONE_TO_THREE)
+    assert (one_shot.took_ms, one_shot.hits, one_shot.death_class) == (
+        None, None, DeathClass.ONE_SHOT
+    )
+
+
 @pytest.mark.parametrize("burst_first", [True, False])
 def test_two_killers_alike_in_count_and_name_keep_the_order_of_their_ids(
     con: Connection, burst_first: bool
 ) -> None:
-    # Two abilities named alike, each with one death: id 901 by burst, id 902 by attrition.
+    # Two abilities named alike, each with one death: id 901 at once, id 902 by one blow.
     put(con, "fights", fight(1))
     put(con, "players", player(1, 11, "Emberkin"), player(1, 12, "Stonewake"))
     put(con, "abilities", ability(901, "Venom Bolt"), ability(902, "Venom Bolt"))
     by_burst = death(1, 11, 1, 30_000, "burst", killing_ability_id=901)
-    by_attrition = death(1, 12, 2, 41_000, "attrition", killing_ability_id=902)
-    deaths = (by_burst, by_attrition) if burst_first else (by_attrition, by_burst)
+    by_one_shot = death(1, 12, 2, 41_000, "one_shot", killing_ability_id=902)
+    deaths = (by_burst, by_one_shot) if burst_first else (by_one_shot, by_burst)
     put(con, "death_kinds", *deaths)
+    put(con, "damage_taken", taken(1, 1, 30_000, 11, 900_000))
     rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 1))
     page = build_night_page(rows)
 
-    assert sorted(killer.ability_id for killer in rows.killers if killer.ability_id) == [901, 902]
-    assert [[count.kind for count in row.kinds] for row in page.killers] == [
-        [LabKind.BURST], [LabKind.ATTRITION]
+    assert sorted(death.ability_id for death in rows.deaths if death.ability_id) == [901, 902]
+    assert [[count.death_class for count in row.classes] for row in page.killers] == [
+        [DeathClass.UNDER_ONE], [DeathClass.ONE_SHOT]
     ]
 
 
@@ -168,9 +187,6 @@ def test_the_night_reads_each_loss_s_reason_the_falls_and_the_rule_applied(
     assert [(d.fight_id, d.kind, d.ability) for d in rows.deaths] == [
         (1, LabKind.FALL, None), (2, LabKind.BURST, "Venom Bolt")
     ]
-    assert sorted((k.ability or "", k.fall, k.burst) for k in rows.killers) == [
-        ("", 1, 0), ("Venom Bolt", 0, 1)
-    ]
     assert (rows.suicide, rows.lead_ms) == (Suicide.FALL, 15_000)
 
 
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_kit.py \
  tests/lab/test_night_model.py \
  tests/lab/test_night_page.py \
  tests/lab/test_night_read.py
```

Expected, as observed file by file:

- `tests/lab/test_kit.py`: 23 failed, 65 passed, first with `jinja2.exceptions.UndefinedError: 'jinja2.environment.TemplateModule object' has no attribute 'class_label'`. Failing: `test_a_bar_of_classes_is_cut_by_their_counts_each_written_and_named`, `test_a_count_reads_on_the_colour_of_its_class`, `test_each_class_of_death_has_its_name_and_its_rule`, `test_the_classes_are_coloured_as_the_palette_validator_passed_them`
- `tests/lab/test_night_model.py`: 24 failed, first with `ValidationError: 1 validation error for NightRows`. Failing: 22 tests, whose rows or macros do not exist yet
- `tests/lab/test_night_page.py`: 30 failed, 1 passed, first with `ValidationError: 1 validation error for NightRows`. Failing: 30 tests, whose rows or macros do not exist yet
- `tests/lab/test_night_read.py`: 4 failed, 10 passed, first with `AttributeError: 'DeathFacts' object has no attribute 'ability_id'. Did you mean: 'ability'?`. Failing: `test_a_death_is_read_with_the_time_it_took_and_the_hits_that_took_it`, `test_the_night_reads_our_pulls_of_the_boss_at_its_first_difficulty`, `test_two_killers_alike_in_count_and_name_keep_the_order_of_their_ids`

- [ ] **Step 3: Write the code**

The boss page still speaks of kinds until Task 4, so `kind_counts`, `kind_label` and the colours of the
two kinds stay for now.

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -13,7 +13,6 @@ from wowperf.lab.night_measures import as_json, nights_up_to, read_night_measure
 from wowperf.lab.night_model import (
     DeathFacts,
     KeyFigures,
-    KillerFacts,
     NightRows,
     PooledFacts,
     PullFacts,
@@ -95,7 +94,8 @@ def _read_deaths(con: Connection, scope: Sequence[object]) -> tuple[DeathFacts,
     rows = records(
         con,
         'SELECT fight_id, death_order AS "order", at_ms, is_loss, kind, name AS player, '
-        "ability_name AS ability, max_hit_points, killing_hit, window_damage "
+        "ability_name AS ability, killing_ability_id AS ability_id, max_hit_points, "
+        "killing_hit, window_damage, took_ms, hits "
         f"FROM death_detail WHERE {OURS} AND before_loss ORDER BY fight_id, death_order",
         scope,
     )
@@ -129,13 +129,6 @@ def read_night(
     difficulty, report_start_ms, suicide, lead_ms = int(first[0]), first[1], first[2], first[3]
     scope = [report_code, boss.encounter_id, difficulty]
 
-    killers = records(
-        con,
-        "SELECT ability_name AS ability, killing_ability_id AS ability_id, scripted, one_shot, "
-        "burst, attrition, fall, unjudged "
-        f"FROM killing_abilities WHERE {OURS}",
-        scope,
-    )
     pooled = records(
         con,
         'SELECT grp AS "group", name AS player, ability_name AS ability, ability_id, deaths, '
@@ -155,7 +148,6 @@ def read_night(
         report_start_ms=report_start_ms,
         pulls=_read_pulls(con, scope),
         deaths=_read_deaths(con, scope),
-        killers=tuple(KillerFacts(**row) for row in killers),
         pooled=tuple(PooledFacts(**row) for row in pooled),
         left_out=tuple(int(row["fight_id"]) for row in left_out),
         suicide=suicide, lead_ms=lead_ms,
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -9,6 +9,15 @@ from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
 from wowperf.domain.base import Frozen
 from wowperf.lab import mechanics
+from wowperf.lab.death_classes import (
+    ClassCount,
+    DeathClass,
+    DeathSpeed,
+    class_counts,
+    classes_found,
+    death_class,
+    death_speed,
+)
 from wowperf.lab.falls import (
     CASCADE_HALF_WINDOW_MS,
     CASCADE_ROSTER_SHARE,
@@ -52,23 +61,16 @@ class DeathFacts(Frozen):
     kind: LabKind
     player: str
     ability: str | None
+    ability_id: int | None
     max_hit_points: int | None
     killing_hit: int | None
     window_damage: int | None
+    took_ms: int | None
+    hits: int | None
 
-
-class KillerFacts(Frozen):
-    """One killing ability's deaths before the loss, by kind, from `killing_abilities`.
-    A fall names no ability, so falls sit in the row whose ability is None."""
-
-    ability: str | None
-    ability_id: int | None = None
-    scripted: int
-    one_shot: int
-    burst: int
-    attrition: int
-    fall: int
-    unjudged: int
+    @property
+    def death_class(self) -> DeathClass:
+        return death_class(self.kind, self.took_ms)
 
 
 class PooledFacts(Frozen):
@@ -104,7 +106,6 @@ class NightRows(Frozen):
     report_start_ms: int | None
     pulls: tuple[PullFacts, ...]
     deaths: tuple[DeathFacts, ...]
-    killers: tuple[KillerFacts, ...]
     pooled: tuple[PooledFacts, ...]
     left_out: tuple[int, ...]
     suicide: Suicide | None
@@ -115,7 +116,7 @@ class NightRows(Frozen):
 class Mark(Frozen):
     tip_id: str
     left: float
-    kind: LabKind
+    death_class: DeathClass
     order: int
     clock: str
     player: str
@@ -123,6 +124,7 @@ class Mark(Frozen):
     is_loss: bool
     hit_share: int | None
     window_share: int | None
+    speed: DeathSpeed | None
 
 
 class PullRow(Frozen):
@@ -151,7 +153,7 @@ class KillerRow(Frozen):
     is_fall: bool
     deaths: int
     width: float
-    kinds: tuple[KindCount, ...]
+    classes: tuple[ClassCount, ...]
 
 
 class Tick(Frozen):
@@ -181,7 +183,7 @@ class NightPage(Frozen):
     date: str | None
     pulls: tuple[PullRow, ...]
     figures: KeyFigures
-    kind_counts: tuple[KindCount, ...]
+    classes: tuple[ClassCount, ...]
     killers: tuple[KillerRow, ...]
     defensives: tuple[PooledFacts, ...]
     consumables: tuple[PooledFacts, ...]
@@ -210,7 +212,7 @@ def _marks(pull: PullFacts, deaths: Sequence[DeathFacts], axis_ms: int) -> tuple
         Mark(
             tip_id=f"tip-d{pull.fight_id}-{death.order}",
             left=at_left(death.at_ms, axis_ms),
-            kind=death.kind,
+            death_class=death.death_class,
             order=death.order,
             clock=clock(death.at_ms),
             player=death.player,
@@ -218,6 +220,7 @@ def _marks(pull: PullFacts, deaths: Sequence[DeathFacts], axis_ms: int) -> tuple
             is_loss=death.is_loss,
             hit_share=share(death.killing_hit, death.max_hit_points),
             window_share=share(death.window_damage, death.max_hit_points),
+            speed=death_speed(death.took_ms, death.hits),
         )
         for death in sorted(deaths, key=lambda death: death.order)
     )
@@ -261,54 +264,32 @@ def kind_counts(kinds: Iterable[LabKind], reads_falls: bool) -> tuple[KindCount,
     return tuple(c for c in counts if c.count or c.kind not in hidden_at_zero)
 
 
-def _kinds_of(killer: KillerFacts) -> tuple[KindCount, ...]:
-    found = {
-        LabKind.SCRIPTED: killer.scripted,
-        LabKind.ONE_SHOT: killer.one_shot,
-        LabKind.BURST: killer.burst,
-        LabKind.ATTRITION: killer.attrition,
-        LabKind.FALL: killer.fall,
-        LabKind.UNJUDGED: killer.unjudged,
-    }
-    return tuple(KindCount(kind=kind, count=found[kind]) for kind in KIND_ORDER if found[kind])
-
-
 def _id_key(ability_id: int | None) -> tuple[bool, int]:
     """An ability id as a sort key that makes no id a tie: a missing one sorts first."""
     return (ability_id is not None, ability_id or 0)
 
 
-def _split_falls(killer: KillerFacts) -> tuple[KillerFacts, ...]:
-    """A killer's falls as a row of their own: a fall names no ability, and is not an
-    unnamed one. The rest stays, unless nothing is left of it."""
-    if not killer.fall:
-        return (killer,)
-    falls = KillerFacts(
-        ability=None, ability_id=None, scripted=0, one_shot=0, burst=0, attrition=0,
-        fall=killer.fall, unjudged=0,
-    )
-    rest = killer.model_copy(update={"fall": 0})
-    return (falls, rest) if _kinds_of(rest) else (falls,)
-
-
-def _killer_rows(killers: Sequence[KillerFacts]) -> tuple[KillerRow, ...]:
-    """Largest first, each bar as wide as its share of the largest; falls on a bar of their
+def _killer_rows(deaths: Sequence[DeathFacts]) -> tuple[KillerRow, ...]:
+    """One bar for each killing ability, the largest first, each as wide as its share of the
+    largest. A fall names no ability, and is not an unnamed one: falls have a bar of their
     own, before an unnamed bar of the same count."""
-    split = [part for killer in killers for part in _split_falls(killer)]
-    totals = [(sum(count.count for count in _kinds_of(k)), k) for k in split]
-    largest = max((total for total, _ in totals), default=0)
+    killers: dict[tuple[bool, int | None], list[DeathFacts]] = {}
+    for death in deaths:
+        killers.setdefault((death.kind is LabKind.FALL, death.ability_id), []).append(death)
+    largest = max((len(killed) for killed in killers.values()), default=0)
     ordered = sorted(
-        totals,
+        killers.items(),
         key=lambda pair: (
-            -pair[0], pair[1].ability or "", _id_key(pair[1].ability_id), not pair[1].fall
+            -len(pair[1]), pair[1][0].ability or "", _id_key(pair[0][1]), not pair[0][0]
         ),
     )
     return tuple(
         KillerRow(
-            ability=killer.ability, is_fall=bool(killer.fall), deaths=total,
-            width=at_left(total, largest), kinds=_kinds_of(killer),
+            ability=killed[0].ability, is_fall=is_fall, deaths=len(killed),
+            width=at_left(len(killed), largest),
+            classes=classes_found(death.death_class for death in killed),
         )
-        for total, killer in ordered
+        for (is_fall, _), killed in ordered
     )
 
 
@@ -388,10 +369,11 @@ def build_night_page(rows: NightRows) -> NightPage:
             for attempt, pull in enumerate(pulls, start=1)
         ),
         figures=key_figures(pulls, rows.deaths),
-        kind_counts=kind_counts(
-            (death.kind for death in rows.deaths), reads_falls=rows.suicide is Suicide.FALL
+        classes=class_counts(
+            (death.death_class for death in rows.deaths),
+            reads_falls=rows.suicide is Suicide.FALL,
         ),
-        killers=_killer_rows(rows.killers),
+        killers=_killer_rows(rows.deaths),
         defensives=_pooled(rows.pooled, "own"),
         consumables=_pooled(rows.pooled, "consumable"),
         ticks=ticks(axis_ms),
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -4,6 +4,14 @@
 {% macro ask(name, tip_id, stop=true) %}<span class="q"{% if stop %} tabindex="0"{% endif %} data-tip="{{ tip_id }}">{{ name }}</span>{% endmacro %}
 {% macro value(figure, unit="") %}{% if figure is zero %}<span class="z">{{ figure }}{{ unit }}</span>{% else %}{{ figure }}{{ unit }}{% endif %}{% endmacro %}
 {% macro kind_label(kind) %}{% if kind == "scripted" %}scripté{% elif kind == "one_shot" %}one-shot{% elif kind == "burst" %}burst{% elif kind == "attrition" %}usure{% elif kind == "fall" %}chute{% elif kind == "unjudged" %}non jugé{% endif %}{% endmacro %}
+{% macro class_label(death_class) %}{% if death_class == "scripted" %}Mécanique mortelle{% elif death_class == "one_shot" %}One-shot{% elif death_class == "under_one" %}En moins d'{{ class_rules.fast_seconds }} s{% elif death_class == "one_to_three" %}En {{ class_rules.fast_seconds }} à {{ class_rules.window_seconds }} s{% elif death_class == "over_three" %}En plus de {{ class_rules.window_seconds }} s{% elif death_class == "fall" %}Chute{% elif death_class == "unjudged" %}Indéterminé{% endif %}{% endmacro %}
+{% macro class_rule(death_class) %}{% if death_class == "scripted" %}Un coup qui dépasse d'une vie entière ce qu'il fallait pour tuer.{% elif death_class == "one_shot" %}Un seul coup d'au moins {{ class_rules.one_hit_percent }} % d'une vie.{% elif death_class == "under_one" %}{{ class_rules.window_percent }} % d'une vie partis en moins d'{{ class_rules.fast_seconds }} s : pas le temps de réagir.{% elif death_class == "one_to_three" %}{{ class_rules.window_percent }} % d'une vie partis en {{ class_rules.fast_seconds }} à {{ class_rules.window_seconds }} s. Le temps seul ne dit pas si un soin ou un défensif pouvait encore tomber.{% elif death_class == "over_three" %}Une mort lente : {{ class_rules.window_percent }} % d'une vie partis en plus de {{ class_rules.window_seconds }} s.{% elif death_class == "fall" %}Aucun coup fatal nommé, et une dernière position au bord du terrain. C'est une règle écrite, qui peut se tromper.{% elif death_class == "unjudged" %}Le journal ne donne pas de quoi juger.{% endif %}{% endmacro %}
+{% macro class_name(death_class) %}<i class="sw k-{{ death_class }}"></i>{{ ask(class_label(death_class), "tip-c-" ~ death_class) }}{% endmacro %}
+{% macro class_legend(counts, confidence) %}<p class="legend">{% for each in counts %}<span>{{ class_name(each.death_class) }} <b>{{ each.count }}</b></span>{% endfor %}{{ badge(confidence) }}</p>{% endmacro %}
+{% macro class_tips(classes) %}{% for each in classes %}{% call tip("tip-c-" ~ each) %}<b>{{ class_label(each) }}</b><br>{{ class_rule(each) }}{% endcall %}{% endfor %}{% endmacro %}
+{% macro class_bar(counts, width) %}<span class="sb" style="width:{{ width }}%">{% for each in counts %}<span class="sg k-{{ each.death_class }}" style="flex:{{ each.count }}" role="img" aria-label="{{ class_label(each.death_class) }}, {{ each.count }}" data-tip="tip-c-{{ each.death_class }}">{{ each.count }}</span>{% endfor %}</span>{% endmacro %}
+{% macro hits(speed) %}{{ speed.hits }} coup{% if speed.hits != 1 %}s {% if speed.took %}en {{ speed.took }} s{% else %}au même instant{% endif %}{% endif %}{% endmacro %}
+{% macro how(mark) %}{% if mark.speed %}{{ hits(mark.speed) }}{% else %}{{ class_label(mark.death_class) }}{% if mark.death_class in ("scripted", "one_shot") and mark.hit_share is not none %}, {{ mark.hit_share }} % d'une vie{% endif %}{% endif %}{% endmacro %}
 {% macro ability_label(ability, kind) %}{% if ability %}{{ ability }}{% elif kind == "fall" %}aucun coup fatal nommé{% else %}capacité non nommée{% endif %}{% endmacro %}
 {% macro ordinal(n) %}{{ "1re" if n == 1 else n ~ "e" }}{% endmacro %}
 {% macro difficulty(n) %}{% if n == 3 %}Normal{% elif n == 4 %}Héroïque{% elif n == 5 %}Mythique{% else %}difficulté {{ n }}{% endif %}{% endmacro %}
@@ -11,8 +19,7 @@
 {% macro figure(value, label, confidence, note="", past="") %}<div class="fig1"><b>{{ value }}</b><span>{{ label }} {{ badge(confidence) }}</span>{% if note %}<small>{{ note }}</small>{% endif %}{{ past }}</div>{% endmacro %}
 {% macro spread_figure(spread, label, confidence, empty, past="") %}{% if spread %}<div class="fig1"><b>{{ spread.median }}</b><span>{{ label }}, médiane {{ badge(confidence) }}</span><small>{% if spread.count == 1 %}sur un seul pull{% else %}de {{ spread.low }} à {{ spread.high }}, sur {{ spread.count }} pulls{% endif %}</small>{{ past }}</div>{% else %}<div class="fig1"><b>—</b><span>{{ label }} {{ badge(confidence) }}</span><small>{{ empty }}</small>{{ past }}</div>{% endif %}{% endmacro %}
 {% macro tip(id) %}<div class="tipc" id="{{ id }}" role="tooltip" hidden>{{ caller() }}</div>{% endmacro %}
-{% macro mark(tip_id, left, kind, label, emphasis=false) %}<span class="dt k-{{ kind }}{% if emphasis %} loss{% endif %}" style="left:{{ left }}%" tabindex="0" role="img" aria-label="{{ label }}" data-tip="{{ tip_id }}"></span>{% endmacro %}
-{% macro bar(label, width, value) %}<div class="hb"><span class="lab">{{ label }}</span><span class="trk2"><span class="b" style="width:{{ width }}%"></span></span><span class="v">{{ value }}</span></div>{% endmacro %}
+{% macro mark(tip_id, left, death_class, label, emphasis=false) %}<span class="dt k-{{ death_class }}{% if emphasis %} loss{% endif %}" style="left:{{ left }}%" tabindex="0" role="img" aria-label="{{ label }}" data-tip="{{ tip_id }}"></span>{% endmacro %}
 {% macro night_label(night) %}<span class="nl nt-{{ night.tone }}"><i class="sw"></i>{{ night.label }}</span>{% endmacro %}
 {% macro column_name(column) %}{% if column.night %}Nous, {{ column.night.label }}{% elif column.tone == "kills" %}Kills proches{% else %}Les plus rapides{% endif %}{% endmacro %}
 {% macro column_label(column) %}<span class="nl nt-{{ column.tone }}"><i class="sw"></i>{{ column_name(column) }}</span>{% endmacro %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -43,21 +43,20 @@
 {% else %}
 <p class="note">Une mort compte jusqu'à la perte du pull, à la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur ; sur un kill, et sur un wipe qui n'y arrive pas, toutes les morts comptent. Celles d'après, quand le raid saute, ne comptent pas.</p>
 {% endif %}
-<p class="legend">{% for count in page.kind_counts %}<span><i class="sw k-{{ count.kind }}"></i>{{ kit.kind_label(count.kind) }} {{ count.count }}</span>{% endfor %}{{ kit.badge("derived") }}</p>
+{{ kit.class_legend(page.classes, "derived") }}
 <div class="card chart" id="chronologie">
 <h3>Chaque pull et ses morts comptées {{ kit.badge("derived") }}</h3>
 <div class="axis"><span></span><div class="ticks">{% for tick in page.ticks %}<span style="left:{{ tick.left }}%">{{ tick.clock }}</span>{% endfor %}</div><span></span></div>
 <div class="rows">
 {% for pull in page.pulls %}
-<div class="row" data-tip="{{ pull.tip_id }}"><span class="n">{{ pull.attempt }}</span><span class="trk"><span class="seg {{ 'kill' if pull.kill else 'wipe' }}" style="left:0;width:{{ pull.width }}%"></span>{% if pull.lost_left is not none %}<span class="lost" style="left:{{ pull.lost_left }}%"></span>{% endif %}{% for mark in pull.marks %}{{ kit.mark(mark.tip_id, mark.left, mark.kind, mark.player ~ ", " ~ kit.kind_label(mark.kind) ~ ", " ~ mark.clock, mark.is_loss) }}{% endfor %}</span><span class="r">{{ pull.duration }} <b>{% if pull.kill %}kill{% else %}wipe{% endif %}</b></span></div>
+<div class="row" data-tip="{{ pull.tip_id }}"><span class="n">{{ pull.attempt }}</span><span class="trk"><span class="seg {{ 'kill' if pull.kill else 'wipe' }}" style="left:0;width:{{ pull.width }}%"></span>{% if pull.lost_left is not none %}<span class="lost" style="left:{{ pull.lost_left }}%"></span>{% endif %}{% for mark in pull.marks %}{{ kit.mark(mark.tip_id, mark.left, mark.death_class, mark.player ~ ", " ~ (kit.class_label(mark.death_class) | lower) ~ ", " ~ mark.clock, mark.is_loss) }}{% endfor %}</span><span class="r">{{ pull.duration }} <b>{% if pull.kill %}kill{% else %}wipe{% endif %}</b></span></div>
 {% endfor %}
 </div>
 </div>
 <div class="card chart" id="tueurs">
 <h3>Ce qui tue avant la perte {{ kit.badge("derived") }}</h3>
 {% for killer in page.killers %}
-{{ kit.bar("chute, aucun coup fatal nommé" if killer.is_fall else (killer.ability or "capacité non nommée"), killer.width, killer.deaths) }}
-<p class="kinds note">{% for count in killer.kinds %}{{ kit.kind_label(count.kind) }} {{ count.count }}{% if not loop.last %} · {% endif %}{% endfor %}</p>
+<div class="kr"><span>{% if killer.is_fall %}Chute, aucun coup fatal nommé{% else %}{{ killer.ability or "Capacité non nommée" }}{% endif %}</span><span>{{ kit.class_bar(killer.classes, killer.width) }}</span><b>{{ killer.deaths }}</b></div>
 {% else %}
 <p class="note">Aucune mort comptée.</p>
 {% endfor %}
@@ -65,10 +64,10 @@
 <div class="card scroll" id="pulls">
 <h3>Les pulls</h3>
 <table class="stack">
-<thead><tr><th>Pull</th><th class="num">Durée {{ kit.badge("measured") }}</th><th>Issue {{ kit.badge("measured") }}</th><th class="num">{{ kit.ask("Morts comptées", "tip-h-counted") }} {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Perdu à", "tip-h-lost") }} {{ kit.badge("derived") }}</th><th>Première mort {{ kit.badge("derived") }}</th></tr></thead>
+<thead><tr><th>Pull</th><th class="num">Durée {{ kit.badge("measured") }}</th><th>Issue {{ kit.badge("measured") }}</th><th class="num">{{ kit.ask("Morts comptées", "tip-h-counted") }} {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Perdu à", "tip-h-lost") }} {{ kit.badge("derived") }}</th><th>Première mort {{ kit.badge("measured") }}</th><th>Tué par {{ kit.badge("measured") }}</th><th>{{ kit.ask("Comment", "tip-h-how") }} {{ kit.badge("derived") }}</th></tr></thead>
 <tbody>
 {% for pull in page.pulls %}
-<tr data-tip="{{ pull.tip_id }}"><td data-l="Pull"><a href="{{ pull.link }}">{{ pull.attempt }}</a></td><td class="num" data-l="Durée">{{ pull.duration }}</td><td data-l="Issue">{% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}</td><td class="num" data-l="Morts comptées">{{ kit.value(pull.deaths_before_loss) }}</td><td class="num" data-l="Perdu à">{% if pull.lost_clock %}{{ pull.lost_clock }}{% if pull.loss_reason == "wipe_call" %} (appel){% elif pull.loss_reason == "fourth_death" %} ({{ kit.ordinal(page.call_deaths) }} mort){% endif %}{% else %}—{% endif %}</td><td data-l="Première mort">{% if pull.marks %}{{ pull.marks[0].clock }} {{ pull.marks[0].player }}, {{ kit.ability_label(pull.marks[0].ability, pull.marks[0].kind) }} ({{ kit.kind_label(pull.marks[0].kind) }}){% else %}—{% endif %}</td></tr>
+<tr data-tip="{{ pull.tip_id }}"><td data-l="Pull"><a href="{{ pull.link }}">{{ pull.attempt }}</a></td><td class="num" data-l="Durée">{{ pull.duration }}</td><td data-l="Issue">{% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}</td><td class="num" data-l="Morts comptées">{{ kit.value(pull.deaths_before_loss) }}</td><td class="num" data-l="Perdu à">{% if pull.lost_clock %}{{ pull.lost_clock }}{% if pull.loss_reason == "wipe_call" %} (appel){% elif pull.loss_reason == "fourth_death" %} ({{ kit.ordinal(page.call_deaths) }} mort){% endif %}{% else %}—{% endif %}</td>{% if pull.marks %}{% set first = pull.marks[0] %}<td data-l="Première mort">{{ first.clock }} {{ first.player }}</td><td data-l="Tué par">{{ kit.ability_label(first.ability, first.death_class) }}</td><td data-l="Comment"><i class="sw k-{{ first.death_class }}"></i>{{ kit.how(first) }}</td>{% else %}<td data-l="Première mort">—</td><td data-l="Tué par">—</td><td data-l="Comment">—</td>{% endif %}</tr>
 {% endfor %}
 </tbody>
 </table>
@@ -114,10 +113,10 @@
 <h2>Méthode et limites</h2>
 <ul class="meth">
 {{ start.method(opening) }}
-<li><b>Type de mort.</b> Lu sur les coups reçus par le joueur, rapportés à sa vie maximale. Scripté : l'excès de dégâts du coup fatal dépasse à lui seul une vie entière. One-shot : le coup fatal à lui seul, absorbé et excès compris, fait au moins {{ page.one_hit_percent }} % d'une vie. Burst : au moins {{ page.window_percent }} % d'une vie encaissés dans les {{ page.window_seconds }} dernières secondes, absorbé compris, excès non compris. Usure : tout le reste. Sur la soirée du 17 décembre, le burst était le cas courant et l'usure sa traîne : la plupart des morts encaissaient une vie entière dans leurs dernières secondes.</li>
-<li><b>Non jugé.</b> La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui qu'elle nomme, ou il n'a jamais lu la vie du joueur : la page le dit plutôt que de deviner.</li>
+<li><b>Comment une mort arrive.</b> Lu sur les coups reçus par le joueur, rapportés à sa vie maximale. Mécanique mortelle : l'excès de dégâts du coup fatal dépasse à lui seul une vie entière. One-shot : le coup fatal à lui seul, absorbé et excès compris, fait au moins {{ page.one_hit_percent }} % d'une vie. Les autres morts sont rangées selon le temps qu'ont mis à partir les derniers {{ page.window_percent }} % d'une vie, absorbé compris, excès non compris, arrondi au dixième de seconde ; les coups comptés sont ceux qui les ont pris. Ce temps dit à quelle vitesse la mort est venue, pas si elle pouvait être évitée.</li>
+<li><b>Indéterminé.</b> La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui qu'elle nomme, ou il n'a jamais lu la vie du joueur : la page le dit plutôt que de deviner.</li>
 {% if page.suicide == "fall" %}
-<li><b>Chute.</b> Une mort qui ne nomme aucun coup fatal est une chute quand la dernière position du joueur, dans les {{ page.look_back_seconds }} secondes qui la précèdent, est au {{ page.edge_percentile }}e centile des distances du pull à son centre ou au-delà ; le centre est la médiane des positions du pull. Le journal ne nomme pas la chute : c'est une règle écrite, qui peut se tromper. Une mort sans coup fatal nommé qui échoue à ce test, ou sans position, reste non jugée.</li>
+<li><b>Chute.</b> Une mort qui ne nomme aucun coup fatal est une chute quand la dernière position du joueur, dans les {{ page.look_back_seconds }} secondes qui la précèdent, est au {{ page.edge_percentile }}e centile des distances du pull à son centre ou au-delà ; le centre est la médiane des positions du pull. Le journal ne nomme pas la chute : c'est une règle écrite, qui peut se tromper. Une mort sans coup fatal nommé qui échoue à ce test, ou sans position, reste indéterminée.</li>
 {% endif %}
 <li><b>Vie maximale.</b> La dernière lecture portée par un sort du joueur avant sa mort, sinon la plus haute de son pull.</li>
 <li><b>Perte d'un pull.</b> À la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, comptée dans l'ordre du temps ; un joueur relevé qui meurt de nouveau compte deux fois. C'est une règle fixe, mesurée sur des pulls à vingt, et elle peut se tromper : un raid peut s'en relever.</li>
@@ -138,10 +137,12 @@
 {{ start.tips(opening) }}
 {% call kit.tip("tip-h-counted") %}Les morts jusqu'à la perte du pull, elle comprise quand c'est une mort. Celles d'après, quand le raid saute, ne comptent pas.{% endcall %}
 {% call kit.tip("tip-h-lost") %}{% if page.suicide == "fall" %}L'appel du wipe ou la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, le premier des deux.{% else %}La {{ kit.ordinal(page.call_deaths) }} mort d'un joueur.{% endif %} Un wipe qui n'y arrive pas n'a pas d'heure.{% endcall %}
+{% call kit.tip("tip-h-how") %}Un coup qui tue seul : ce qu'il prend d'une vie. Sinon, les coups qui ont pris les derniers {{ page.window_percent }} % de la vie, et le temps qu'ils ont mis.{% endcall %}
+{{ kit.class_tips(page.classes | map(attribute="death_class")) }}
 {% for pull in page.pulls %}
-{% call kit.tip(pull.tip_id) %}<b>Pull {{ pull.attempt }}</b> · {{ pull.duration }} · {% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}{% if pull.lost_clock %}<br>{% if pull.loss_reason == "wipe_call" %}Wipe appelé à{% else %}Perdu à{% endif %} {{ pull.lost_clock }}{% endif %}{% for mark in pull.marks %}<br>{{ mark.clock }} {{ mark.player }} : {{ kit.ability_label(mark.ability, mark.kind) }} ({{ kit.kind_label(mark.kind) }}){% else %}<br>Aucune mort comptée{% endfor %}{% endcall %}
+{% call kit.tip(pull.tip_id) %}<b>Pull {{ pull.attempt }}</b> · {{ pull.duration }} · {% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}{% if pull.lost_clock %}<br>{% if pull.loss_reason == "wipe_call" %}Wipe appelé à{% else %}Perdu à{% endif %} {{ pull.lost_clock }}{% endif %}{% for mark in pull.marks %}<br>{{ mark.clock }} {{ mark.player }} : {{ kit.ability_label(mark.ability, mark.death_class) }} ({{ kit.class_label(mark.death_class) | lower }}){% else %}<br>Aucune mort comptée{% endfor %}{% endcall %}
 {% for mark in pull.marks %}
-{% call kit.tip(mark.tip_id) %}<b>{{ mark.player }}</b> · {{ kit.ordinal(mark.order) }} mort à {{ mark.clock }}<br>{{ kit.ability_label(mark.ability, mark.kind) }} · {{ kit.kind_label(mark.kind) }}{% if mark.hit_share is not none %}<br>Coup fatal : {{ mark.hit_share }} % d'une vie{% endif %}{% if mark.window_share is not none %}<br>{{ page.window_seconds }} dernières secondes : {{ mark.window_share }} % d'une vie{% endif %}{% endcall %}
+{% call kit.tip(mark.tip_id) %}<b>{{ mark.player }}</b> · {{ kit.ordinal(mark.order) }} mort à {{ mark.clock }}<br>{{ kit.ability_label(mark.ability, mark.death_class) }} · {{ kit.class_label(mark.death_class) | lower }}{% if mark.speed %}<br>{{ kit.hits(mark.speed) }}{% endif %}{% if mark.hit_share is not none %}<br>Coup fatal : {{ mark.hit_share }} % d'une vie{% endif %}{% if mark.window_share is not none %}<br>{{ page.window_seconds }} dernières secondes : {{ mark.window_share }} % d'une vie{% endif %}{% endcall %}
 {% endfor %}
 {% endfor %}
 {% for section in page.mechanics if section.view is not none %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -7,6 +7,7 @@ from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, St
 
 from wowperf.lab import mechanics
 from wowperf.lab.boss_model import BossPage
+from wowperf.lab.death_classes import CLASS_RULES
 from wowperf.lab.figures import is_zero
 from wowperf.lab.night_model import NightPage
 from wowperf.lab.opening_model import Opening
@@ -36,6 +37,7 @@ def environment() -> Environment:
     )
     # Every page carries every mechanic's style: a page's theme does not depend on its boss.
     made.globals["mechanics"] = mechanics.MECHANICS
+    made.globals["class_rules"] = CLASS_RULES
     made.tests["zero"] = is_zero
     return made
 
````

Modify `src/wowperf/lab/pages/theme.css`:

````diff
--- a/src/wowperf/lab/pages/theme.css
+++ b/src/wowperf/lab/pages/theme.css
@@ -1,4 +1,4 @@
-:root{color-scheme:light dark;--bg:light-dark(#ffffff,#121417);--panel:light-dark(#f6f7f9,#1a1d21);--ink:light-dark(#15181d,#eceef1);--ink2:light-dark(#5b6370,#a0a7b2);--line:light-dark(#e4e7ec,#2b3036);--bar:light-dark(#4a5260,#b8bec8);--k1:light-dark(#257de0,#338ced);--k2:light-dark(#f47230,#e76624);--k3:light-dark(#00b894,#00a888);--k4:light-dark(#f2a600,#d28e05);--k7:light-dark(#6a4ce2,#9887ef);--good:#0aac23;--rule:light-dark(#cfd5de,#3a414a);--zebra:light-dark(#f4f6f9,#191d22)}
+:root{color-scheme:light dark;--bg:light-dark(#ffffff,#121417);--panel:light-dark(#f6f7f9,#1a1d21);--ink:light-dark(#15181d,#eceef1);--ink2:light-dark(#5b6370,#a0a7b2);--line:light-dark(#e4e7ec,#2b3036);--bar:light-dark(#4a5260,#b8bec8);--k1:light-dark(#257de0,#4f97e8);--k2:light-dark(#f47230,#e76624);--k3:light-dark(#00b894,#00a888);--k4:light-dark(#f2a600,#d28e05);--k5:light-dark(#84b9f3,#1c63c0);--k7:light-dark(#6a4ce2,#9887ef);--good:#0aac23;--rule:light-dark(#cfd5de,#3a414a);--zebra:light-dark(#f4f6f9,#191d22)}
 :root{--n1:light-dark(#ee7fac,#e24d8b);--n2:light-dark(#008a17,#0aac23);--kr:light-dark(#257de0,#338ced);--kr2:light-dark(#84b9f3,#1757ac)}
 :root{--eg0:light-dark(#5b6370,#a0a7b2);--eg1:light-dark(#f47230,#e76624);--eg2:light-dark(#257de0,#338ced)}
 :root[data-theme=light]{color-scheme:light}
@@ -48,6 +48,9 @@ p{margin:0 0 12px;max-width:72ch}
 .k-one_shot{background:var(--k2)}
 .k-burst{background:var(--k1)}
 .k-attrition{background:var(--k3)}
+.k-under_one{background:var(--k1)}
+.k-one_to_three{background:var(--k5)}
+.k-over_three{background:var(--k3)}
 .k-fall{background:var(--k4)}
 .k-unjudged{background:var(--ink2)}
 .scroll{overflow-x:auto}
@@ -64,12 +67,13 @@ td.num{white-space:nowrap}
 .q{border-bottom:1px dotted var(--ink2);cursor:help}
 .q:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
 tbody tr[data-tip]:hover td{background:var(--line)}
-.hb{display:grid;grid-template-columns:minmax(0,200px) minmax(0,1fr) 60px;gap:10px;align-items:center;font-size:14px;padding:4px 0 0}
-.hb .lab{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
-.hb .v{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
-.hb .trk2{position:relative;height:12px}
-.hb .b{position:absolute;left:0;top:1px;height:10px;border-radius:0 4px 4px 0;background:var(--bar)}
-.kinds{margin:0 0 4px;padding-left:210px;font-size:13px}
+.kr{display:grid;grid-template-columns:minmax(0,230px) minmax(0,1fr) 40px;gap:12px;align-items:center;padding:6px 0;border-top:1px solid var(--rule);font-size:14px}
+h3+.kr{border-top:0}
+.kr>b{text-align:center;font-variant-numeric:tabular-nums}
+.sb{display:flex;gap:2px;height:22px}
+.sg{min-width:18px;border-radius:4px;color:#0d1117;font-size:12px;font-weight:700;line-height:22px;text-align:center}
+.sg.k-scripted,.sg.k-unjudged{color:light-dark(#fff,#0d1117)}
+.sg.k-one_to_three{color:light-dark(#0d1117,#fff)}
 .meth li{margin-bottom:8px}
 .tipc{position:fixed;left:0;top:0;pointer-events:none;z-index:9;background:var(--ink);color:var(--bg);font-size:13px;line-height:1.4;padding:8px 10px;border-radius:8px;max-width:300px}
 .tipc[hidden]{display:none}
@@ -126,6 +130,6 @@ details>summary{cursor:pointer;margin:12px 0 8px;font-weight:600}
 .ab::after{content:"";position:absolute;inset:-1px 0}
 .lx{position:absolute;top:0;bottom:0;width:0;border-left:2px solid var(--ink)}
 @media(max-width:900px){.top{grid-template-columns:minmax(0,1fr)}}
-@media(max-width:600px){.figs{grid-template-columns:repeat(2,minmax(0,1fr))}.fig1 b{font-size:24px}.axis,.row{grid-template-columns:34px minmax(0,1fr) 84px;gap:6px}.row .r b{display:none}.hb{grid-template-columns:minmax(0,110px) minmax(0,1fr) 44px}.kinds{padding-left:0}table{font-size:13px}th,td{padding:6px 4px}.stack thead{display:none}.stack tr{display:grid;padding-block:8px;border-top:1px solid var(--line)}.stack td{display:block;border:0;padding:2px 0;text-align:right}.stack td::before{content:attr(data-l);color:var(--ink2);float:left;margin-right:12px;text-align:left}}
+@media(max-width:600px){.figs{grid-template-columns:repeat(2,minmax(0,1fr))}.fig1 b{font-size:24px}.axis,.row{grid-template-columns:34px minmax(0,1fr) 84px;gap:6px}.row .r b{display:none}.kr{grid-template-columns:minmax(0,1fr) 32px}.kr>:first-child{grid-column:1/-1}table{font-size:13px}th,td{padding:6px 4px}.stack thead{display:none}.stack tr{display:grid;padding-block:8px;border-top:1px solid var(--line)}.stack td{display:block;border:0;padding:2px 0;text-align:right}.stack td::before{content:attr(data-l);color:var(--ink2);float:left;margin-right:12px;text-align:left}}
 @media(max-width:600px){.wl{grid-template-columns:64px minmax(0,1fr)}.wl>.r:empty{display:none}.wl>.r:not(:empty){grid-column:2;white-space:normal}.wl.lane .ln{border-bottom:0}.wl.lane{border-bottom:1px solid var(--line);padding-bottom:2px}.ly,.lc{height:160px}.rls{height:auto!important}.rl{position:relative;display:block;width:max-content;top:auto!important}.ticks span:first-child{transform:none}.ticks span:nth-child(even){display:none}}
 .alt+.alt{border-top:1px solid var(--line)}
````

- [ ] **Step 4: Run the check**

The commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,382 passed over the pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/night.py \
  src/wowperf/lab/night_model.py \
  src/wowperf/lab/pages/kit.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/render.py \
  src/wowperf/lab/pages/theme.css \
  tests/lab/test_kit.py \
  tests/lab/test_night_model.py \
  tests/lab/test_night_page.py \
  tests/lab/test_night_read.py
```

Commit message:

```
Say on the night page how each death came

A reader learns more from "four hits in 0,3 s" than from "burst". The
bars are counted from the deaths themselves, since a class needs each
one's time, and the text under each bar goes: its counts are inside.
```

### Task 4: The boss page cuts its deaths by the same classes

The same seven classes, colours and rules on the boss page: « Les morts comptées par type », the abilities'
tooltips, the pulls of the wall, and the section that sets us beside the kills. With their last reader
gone, the kinds' own macros, colours and counts go too.

**Files:**
- Modify: `src/wowperf/lab/boss.py`, `src/wowperf/lab/boss_model.py`, `src/wowperf/lab/level.py`, `src/wowperf/lab/night_model.py`, `src/wowperf/lab/pages/boss.html.j2`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/theme.css`
- Test: `tests/lab/test_boss_model.py`, `tests/lab/test_boss_page.py`, `tests/lab/test_boss_read.py`, `tests/lab/test_kit.py`, `tests/lab/test_level_model.py`

**Interfaces:**
- Consumes: Tasks 2 and 3: the classes, `took_ms` and `loss_took_ms`, and the kit's `class_…` macros.
- Produces:
  - `ReachFacts.loss_took_ms`, `CountedDeathFacts.took_ms` and its property `death_class`
  - `PullMark.loss_class`, `ClassPart(death_class, count, percent, tip_id)`, `ClassBar`, `LevelClassBar`,
      `KillerCell.classes`, `DeathLine.death_class`
  - `BossPage.classes`: each class a legend of the page shows, so that it is explained once
  - kit macro `parts_bar(parts)`
  - gone from `night_model.py`: `KIND_ORDER`, `KindCount`, `kind_counts`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_boss_model.py`:

````diff
--- a/tests/lab/test_boss_model.py
+++ b/tests/lab/test_boss_model.py
@@ -22,9 +22,9 @@ from wowperf.lab.boss_model import (
     TargetDamageFacts,
     build_boss_page,
 )
+from wowperf.lab.death_classes import ClassCount, DeathClass
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import Spread
-from wowperf.lab.night_model import KindCount
 from wowperf.lab.nights import NightFacts, Tone
 from wowperf.lab.reach import Outcome
 
@@ -44,7 +44,8 @@ def pull(
     phase_id: int | None = 1,
     **changes: Any,
 ) -> ReachFacts:
-    """A pull of 300 s starting at `fight_id` million ms, lost to a burst unless it says."""
+    """A pull of 300 s starting at `fight_id` million ms, lost to a burst of 0.3 s unless it
+    says."""
     start = fight_id * 1_000_000
     lost = outcome is Outcome.LOST
     values: dict[str, Any] = {
@@ -53,7 +54,7 @@ def pull(
         "reach_ms": reach_ms, "phase_id": phase_id,
         "phase_name": None if phase_id is None else PHASES.get(phase_id),
         "since_phase_ms": None if phase_id is None else reach_ms,
-        "loss_kind": LabKind.BURST if lost else None,
+        "loss_kind": LabKind.BURST if lost else None, "loss_took_ms": 300 if lost else None,
         "loss_ability": "Venom Bolt" if lost else None,
     }
     return ReachFacts(**{**values, **changes})
@@ -75,10 +76,12 @@ def died(
     kind: LabKind = LabKind.BURST,
     **changes: Any,
 ) -> CountedDeathFacts:
+    """A counted death; a burst took 0.3 s and an attrition 4.2 s, unless it says."""
+    usual = {LabKind.BURST: 300, LabKind.ATTRITION: 4_200}
     values: dict[str, Any] = {
         "report_code": code, "fight_id": fight_id, "name": name, "server": "Hyjal",
-        "death_order": order, "at_ms": at_ms, "kind": kind, "killing_ability_id": 900,
-        "ability_name": "Venom Bolt", "own_ready": False,
+        "death_order": order, "at_ms": at_ms, "kind": kind, "took_ms": usual.get(kind),
+        "killing_ability_id": 900, "ability_name": "Venom Bolt", "own_ready": False,
     }
     return CountedDeathFacts(**{**values, **changes})
 
@@ -206,8 +209,8 @@ def test_a_pull_s_mark_names_its_night_its_rank_its_reach_its_phase_and_its_loss
     assert lost.phase == PhaseTag(phase_id=2, name="Stage Two")
     # The first phase opens with the pull: how long it had run is the reach itself.
     assert page.heads[0].best is not None and page.heads[0].best.since_clock is None
-    assert (lost.loss_kind, lost.loss_ability, lost.deaths_before_loss) == (
-        LabKind.BURST, "Venom Bolt", 4,
+    assert (lost.loss_class, lost.loss_ability, lost.deaths_before_loss) == (
+        DeathClass.UNDER_ONE, "Venom Bolt", 4,
     )
     assert lost.boss_percent == "40,0"
 
@@ -219,7 +222,7 @@ def test_a_kill_s_mark_states_no_boss_life() -> None:
     page = build_boss_page(two_nights())
     kill = page.wall.panels[1].points[1].pull
 
-    assert (kill.outcome, kill.boss_percent, kill.loss_kind) == (Outcome.KILL, None, None)
+    assert (kill.outcome, kill.boss_percent, kill.loss_class) == (Outcome.KILL, None, None)
 
 
 def test_the_time_axis_runs_to_the_longest_pull_rounded_up_to_a_whole_second() -> None:
@@ -495,21 +498,23 @@ def test_two_phase_names_exactly_a_quarter_of_the_axis_apart_share_a_line() -> N
 # --- What kills before the loss
 
 
-def test_each_night_has_one_bar_of_its_counted_deaths_by_kind() -> None:
+def test_each_night_has_one_bar_of_its_counted_deaths_by_class() -> None:
     page = build_boss_page(
         two_nights(
             deaths=(
                 died("a16", 1, "Emberkin", 1, 30_000, LabKind.ONE_SHOT),
                 died("a16", 1, "Stonewake", 2, 40_000),
                 died("a16", 3, "Emberkin", 1, 50_000),
-                died("a16", 3, "Bríala", 2, 60_000),
+                died("a16", 3, "Bríala", 2, 60_000, took_ms=1_400),
             ),
         )
     )
     sixteenth, seventeenth = page.killing.bars
 
-    assert [(p.kind, p.count, p.percent, p.tip_id) for p in sixteenth.parts] == [
-        (LabKind.ONE_SHOT, 1, 25, "tip-b0-one_shot"), (LabKind.BURST, 3, 75, "tip-b0-burst"),
+    assert [(p.death_class, p.count, p.percent, p.tip_id) for p in sixteenth.parts] == [
+        (DeathClass.ONE_SHOT, 1, 25, "tip-b0-one_shot"),
+        (DeathClass.UNDER_ONE, 2, 50, "tip-b0-under_one"),
+        (DeathClass.ONE_TO_THREE, 1, 25, "tip-b0-one_to_three"),
     ]
     assert sixteenth.deaths == 4
     # Each pull of the fixture counts four deaths before its loss, kill and reset included.
@@ -528,15 +533,15 @@ def test_the_median_of_counted_deaths_per_pull_reads_with_a_decimal_comma() -> N
     assert page.killing.bars[0].per_pull == Spread(median="2,5", low="2", high="3", count=2)
 
 
-def test_the_fall_is_a_kind_of_the_legend_only_on_a_boss_read_for_falls() -> None:
+def test_the_fall_is_a_class_of_the_legend_only_on_a_boss_read_for_falls() -> None:
     deaths = (died("a", 1, "Emberkin", 1, 30_000),)
     plain = build_boss_page(boss_rows(nights=(night("a"),), pulls=(pull("a", 1),), deaths=deaths))
     falls = build_boss_page(
         boss_rows(nights=(night("a"),), pulls=(pull("a", 1),), deaths=deaths, reads_falls=True)
     )
 
-    assert LabKind.FALL not in [count.kind for count in plain.killing.legend]
-    assert KindCount(kind=LabKind.FALL, count=0) in falls.killing.legend
+    assert DeathClass.FALL not in [count.death_class for count in plain.killing.legend]
+    assert ClassCount(death_class=DeathClass.FALL, count=0) in falls.killing.legend
 
 
 def test_an_ability_keeps_its_row_from_five_percent_of_one_night_and_the_rest_fold() -> None:
@@ -633,8 +638,9 @@ def test_a_killer_s_cell_states_its_share_its_rate_and_what_its_tooltip_lists()
     sixteenth, seventeenth = bolt.cells
     assert (sixteenth.count, sixteenth.percent, sixteenth.rate) == (2, 50, "0,67")
     assert sixteenth.width == 100.0
-    assert sixteenth.kinds == (
-        KindCount(kind=LabKind.ONE_SHOT, count=1), KindCount(kind=LabKind.BURST, count=1),
+    assert sixteenth.classes == (
+        ClassCount(death_class=DeathClass.ONE_SHOT, count=1),
+        ClassCount(death_class=DeathClass.UNDER_ONE, count=1),
     )
     assert (sixteenth.first, sixteenth.fights, sixteenth.tip_id) == (1, (1, 3), "tip-k1-n0")
     # The 17th counted no death: no share, an empty bar, and no tooltip.
````

Modify `tests/lab/test_boss_page.py`:

````diff
--- a/tests/lab/test_boss_page.py
+++ b/tests/lab/test_boss_page.py
@@ -160,8 +160,8 @@ def test_the_richer_boss_reaches_every_branch_the_french_check_reads() -> None:
     text = visible_text(page_html())
     for label in (
         "sans phase", "phase inconnue", "capacité non nommée", "autres", "Tanks", "Soigneurs",
-        "DPS", "Rôle inconnu", "(Dalaran)", "perdu", "reset", "kill", "usure", "burst",
-        "après son ouverture",
+        "DPS", "Rôle inconnu", "(Dalaran)", "perdu", "reset", "kill", "après son ouverture",
+        "En plus de 3 s", "En moins d'1 s",
     ):
         assert label in text, label
 
@@ -231,10 +231,10 @@ def test_a_fifth_night_leaves_the_two_widest_tables_and_no_other() -> None:
 
 def test_every_mark_can_be_reached_from_the_keyboard() -> None:
     html = page_html()
-    marks = re.findall(r'<span class="(?:nd|mp|kp) [^"]*"[^>]*>', html)
+    marks = re.findall(r'<span class="(?:nd|mp|sg) [^"]*"[^>]*>', html)
 
     # Five lost pulls drawn twice, as a dot and in their night's panel; a reset and a kill in
-    # the panels alone; a part for each kind a night's bar holds, two on the 16th and one on
+    # the panels alone; a part for each class a night's bar holds, two on the 16th and one on
     # the 17th.
     assert len(marks) == 5 * 2 + 2 + 3
     for mark in marks:
@@ -252,7 +252,7 @@ def test_a_pull_s_tooltip_names_its_night_its_rank_its_phase_and_its_loss() -> N
     text = visible_text(tip.group(1))
     assert "17/12 · pull 1" in text and "combat 4" in text
     assert "Perdu à 3:30, Stage Two, 0:36 après son ouverture" in text
-    assert "Venom Bolt (burst)" in text and "Boss à 40,0 %" in text
+    assert "Venom Bolt (en moins d'1 s)" in text and "Boss à 40,0 %" in text
 
 
 def test_a_boss_with_nothing_lost_or_killed_still_renders() -> None:
@@ -719,7 +719,7 @@ def test_the_damage_reads_each_target_phase_by_phase_for_us_and_for_the_kills()
     ) in html
 
 
-def test_the_deaths_read_per_pull_by_kind_and_by_killing_ability() -> None:
+def test_the_deaths_read_per_pull_by_class_and_by_killing_ability() -> None:
     html = level_html()
 
     assert (
@@ -731,30 +731,34 @@ def test_the_deaths_read_per_pull_by_kind_and_by_killing_ability() -> None:
     assert tip_text(html, "tip-vm-n1") == (
         "Morts par pull · Kills proches médiane 3, de 1 à 6, sur 5 kills"
     )
-    assert tip_text(html, "tip-vb1-burst") == (
-        "Kills proches burst : 11 morts, 65 % des morts de la colonne"
+    assert tip_text(html, "tip-vb1-one_to_three") == (
+        "Kills proches En 1 à 3 s : 11 morts, 65 % des morts de la colonne"
     )
     # The 17th's deaths to Venom Bolt: 18 of its 21, over 3 pulls; the kills' 11 of 17.
     assert tip_text(html, "tip-vk0-n0") == (
-        "Venom Bolt · Nous, 17/12 18 morts, 86 % de la colonne, 6,00 par pull burst 18 "
-        "Premières morts : 2 Combats : 4, 7"
+        "Venom Bolt · Nous, 17/12 18 morts, 86 % de la colonne, 6,00 par pull "
+        "En moins d'1 s : 18 Premières morts : 2 Combats : 4, 7"
     )
     assert tip_text(html, "tip-vk0-n1") == (
-        "Venom Bolt · Kills proches 11 morts, 65 % de la colonne, 2,20 par kill burst 11 "
-        "Premières morts : 5"
+        "Venom Bolt · Kills proches 11 morts, 65 % de la colonne, 2,20 par kill "
+        "En 1 à 3 s : 11 Premières morts : 5"
     )
-    # The counts the card prints: the legend's total of each kind across the columns, each
-    # column's bar note, and the count each part names to a reader who cannot see its width.
+    # The counts the card prints: the legend's total of each class across the columns, each
+    # column's bar note, and the count written in each part, named to who cannot see its colour.
     card = html[html.index('id="niveau-morts"'):]
     legend = re.search(r'<p class="legend">(.*?)</p>', card, flags=re.S)
     assert legend is not None
-    assert flat(legend.group(1)) == "scripté 0 one-shot 4 burst 32 usure 2 dérivé"
+    assert flat(legend.group(1)) == (
+        "Mécanique mortelle 0 One-shot 4 En moins d'1 s 21 En 1 à 3 s 11 En plus de 3 s 2 dérivé"
+    )
     bars = card.split("<h3>Ce qui tue")[0]
     assert re.findall(r'<small class="note">(\d+ morts?)</small>', bars) == [
         "21 morts", "17 morts", "9 morts",
     ]
-    assert re.findall(r'aria-label="([^"]+)"', card) == [
-        "burst, 21", "one-shot, 4", "burst, 11", "usure, 2", "one-shot, 2", "burst, 5", "usure, 2",
+    assert re.findall(r'aria-label="([^"]+)" data-tip="[^"]+">(\d+)<', card) == [
+        ("En moins d'1 s, 21", "21"),
+        ("One-shot, 4", "4"), ("En 1 à 3 s, 11", "11"), ("En plus de 3 s, 2", "2"),
+        ("One-shot, 2", "2"), ("En 1 à 3 s, 5", "5"), ("En plus de 3 s, 2", "2"),
     ]
     # The cells the reader sees: the rate's unit is pull for us, kill for each column of kills.
     cells = re.findall(
@@ -787,7 +791,7 @@ def test_a_section_with_no_add_and_a_fastest_quarter_with_no_death_says_so_in_ea
     first, *others = deaths.killers
     # A killer whose ability the log never named, and no death of the fastest to it.
     deathless = first.cells[-1].model_copy(update={
-        "count": 0, "percent": None, "width": 0.0, "tip_id": None, "kinds": (), "first": 0,
+        "count": 0, "percent": None, "width": 0.0, "tip_id": None, "classes": (), "first": 0,
         "fights": (),
     })
     unnamed = first.model_copy(update={"ability": None, "cells": (*first.cells[:-1], deathless)})
@@ -848,10 +852,10 @@ def test_every_figure_of_the_section_carries_a_badge_and_every_mark_a_keyboard_s
         for rows in header_rows(html) if len(rows) == 1
         for header in re.findall(r'<th class="num">(.*?)</th>', rows[0], flags=re.S)
     ]
-    marks = re.findall(r'<span class="kp [^"]*"[^>]*>', html)
+    marks = re.findall(r'<span class="sg [^"]*"[^>]*>', html)
 
     assert headers and all('class="badge"' in header for header in headers)
-    # A part for each kind a column's bar holds: one for us, three for each group of kills.
+    # A part for each class a column's bar holds: one for us, three for each group of kills.
     assert len(marks) == 1 + 3 + 3
     for mark in marks:
         assert 'tabindex="0"' in mark and 'role="img"' in mark and 'aria-label="' in mark
````

Modify `tests/lab/test_boss_read.py`:

````diff
--- a/tests/lab/test_boss_read.py
+++ b/tests/lab/test_boss_read.py
@@ -17,6 +17,7 @@ from tests.lab.rows import (
     put,
     reach,
     state,
+    taken,
     window,
 )
 from wowperf.lab.adds import AddState
@@ -110,6 +111,11 @@ def test_the_boss_is_read_over_every_report_of_ours_at_one_difficulty(con: Conne
         death(3, 11, 1, 30_000, report_code=OTHER), death(4, 11, 1, 20_000),
     )
     put(con, "death_defensives", state(3, 11, 30_000, "Ice Block", "ready", report_code=OTHER))
+    put(
+        con, "damage_taken",
+        taken(3, 1, 28_600, 11, 500_000, report_code=OTHER),
+        taken(3, 2, 30_000, 11, 500_000, report_code=OTHER),
+    )
 
     rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))
 
@@ -121,8 +127,8 @@ def test_the_boss_is_read_over_every_report_of_ours_at_one_difficulty(con: Conne
     ]
     assert rows.pulls[1].phase_name == "Stage Two"
     assert [(o.fight_id, o.phase_id, o.opened_at_ms) for o in rows.openings] == [(3, 1, 0)]
-    assert [(d.name, d.kind, d.own_ready) for d in rows.deaths] == [
-        ("Emberkin", LabKind.BURST, True),
+    assert [(d.name, d.kind, d.took_ms, d.own_ready) for d in rows.deaths] == [
+        ("Emberkin", LabKind.BURST, 1_400, True),
     ]
     assert sorted((p.report_code, p.name, p.pulls) for p in rows.players) == [
         (CODE, "Emberkin", 1), (OTHER, "Emberkin", 1),
````

Modify `tests/lab/test_kit.py`:

````diff
--- a/tests/lab/test_kit.py
+++ b/tests/lab/test_kit.py
@@ -44,21 +44,6 @@ def test_each_badge_names_its_confidence_in_french(badge: Badge, word: str) -> N
     assert rendered("{{ kit.badge(b) }}", b=badge) == f'<span class="badge">{word}</span>'
 
 
-@pytest.mark.parametrize(
-    ("kind", "word"),
-    [
-        (LabKind.SCRIPTED, "scripté"),
-        (LabKind.ONE_SHOT, "one-shot"),
-        (LabKind.BURST, "burst"),
-        (LabKind.ATTRITION, "usure"),
-        (LabKind.FALL, "chute"),
-        (LabKind.UNJUDGED, "non jugé"),
-    ],
-)
-def test_each_death_kind_has_its_french_name(kind: LabKind, word: str) -> None:
-    assert rendered("{{ kit.kind_label(k) }}", k=kind) == word
-
-
 @pytest.mark.parametrize(
     ("ability", "kind", "label"),
     [
````

Modify `tests/lab/test_level_model.py`:

````diff
--- a/tests/lab/test_level_model.py
+++ b/tests/lab/test_level_model.py
@@ -38,9 +38,9 @@ from wowperf.lab.boss_model import (
     TargetDamageFacts,
     build_boss_page,
 )
+from wowperf.lab.death_classes import ClassCount, DeathClass
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import Spread
-from wowperf.lab.night_model import KindCount
 from wowperf.lab.reach import Outcome
 
 
@@ -438,6 +438,7 @@ def test_a_target_s_rate_reads_our_latest_night_then_the_kills_then_the_fastest(
 BOLT, LASH, BLIGHT = 900, 901, 902
 ABILITIES = {BOLT: "Venom Bolt", LASH: "Tail Lash", BLIGHT: "Blight"}
 KINDS = {BOLT: LabKind.BURST, LASH: LabKind.ONE_SHOT, BLIGHT: LabKind.ATTRITION}
+TOOK = {BOLT: 1_400, LASH: None, BLIGHT: 4_200}
 
 # Each kill's deaths, by killing ability: 17 in all, the fastest 9.
 KILL_DEATHS = {
@@ -454,8 +455,8 @@ def kill_deaths() -> tuple[CountedDeathFacts, ...]:
     return tuple(
         CountedDeathFacts(
             report_code=code, fight_id=1, name=None, server=None, death_order=order,
-            at_ms=order * 10_000, kind=KINDS[ability], killing_ability_id=ability,
-            ability_name=ABILITIES[ability], own_ready=False,
+            at_ms=order * 10_000, kind=KINDS[ability], took_ms=TOOK[ability],
+            killing_ability_id=ability, ability_name=ABILITIES[ability], own_ready=False,
         )
         for code, abilities in KILL_DEATHS.items()
         for order, ability in enumerate(abilities, start=1)
@@ -498,26 +499,44 @@ def test_deaths_per_pull_run_to_the_loss_for_us_and_to_the_kill_for_the_kills()
     assert [cell.tip_id for cell in deaths.per_pull] == ["tip-vm-n0", "tip-vm-n1", "tip-vm-n2"]
 
 
-def test_each_column_s_deaths_make_one_bar_of_their_kinds() -> None:
+def test_each_column_s_deaths_make_one_bar_of_their_classes() -> None:
     deaths = build_boss_page(death_rows()).level.deaths
 
     assert deaths is not None
     assert [
-        [(part.kind, part.count, part.percent) for part in bar.parts] for bar in deaths.bars
+        [(part.death_class.value, part.count, part.percent) for part in bar.parts]
+        for bar in deaths.bars
     ] == [
-        [(LabKind.BURST, 1, 33), (LabKind.ATTRITION, 2, 67)],
-        [(LabKind.ONE_SHOT, 4, 24), (LabKind.BURST, 11, 65), (LabKind.ATTRITION, 2, 12)],
-        [(LabKind.ONE_SHOT, 2, 22), (LabKind.BURST, 5, 56), (LabKind.ATTRITION, 2, 22)],
+        [("under_one", 1, 33), ("over_three", 2, 67)],
+        [("one_shot", 4, 24), ("one_to_three", 11, 65), ("over_three", 2, 12)],
+        [("one_shot", 2, 22), ("one_to_three", 5, 56), ("over_three", 2, 22)],
     ]
     assert [bar.deaths for bar in deaths.bars] == [3, 17, 9]
-    assert deaths.bars[1].parts[1].tip_id == "tip-vb1-burst"
+    assert deaths.bars[1].parts[1].tip_id == "tip-vb1-one_to_three"
     # The legend counts each death of the section once: the fastest are among the kills.
     assert deaths.legend == (
-        KindCount(kind=LabKind.SCRIPTED, count=0), KindCount(kind=LabKind.ONE_SHOT, count=4),
-        KindCount(kind=LabKind.BURST, count=12), KindCount(kind=LabKind.ATTRITION, count=4),
+        ClassCount(death_class=DeathClass.SCRIPTED, count=0),
+        ClassCount(death_class=DeathClass.ONE_SHOT, count=4),
+        ClassCount(death_class=DeathClass.UNDER_ONE, count=1),
+        ClassCount(death_class=DeathClass.ONE_TO_THREE, count=11),
+        ClassCount(death_class=DeathClass.OVER_THREE, count=4),
     )
 
 
+def test_the_page_explains_each_class_either_legend_shows_once() -> None:
+    """The unknown is in the kills' legend alone, and only where the kills are drawn."""
+    base = death_rows()
+    unread = kill_deaths()[0].model_copy(update={"kind": LabKind.UNJUDGED, "took_ms": None})
+    level = base.level.model_copy(update={"deaths": (unread, *kill_deaths()[1:])})
+    shown = build_boss_page(base.model_copy(update={"level": level})).classes
+
+    assert shown == (
+        DeathClass.SCRIPTED, DeathClass.ONE_SHOT, DeathClass.UNDER_ONE, DeathClass.ONE_TO_THREE,
+        DeathClass.OVER_THREE, DeathClass.UNJUDGED,
+    )
+    assert build_boss_page(two_nights()).classes == shown[:-1]
+
+
 def test_the_killers_run_by_our_night_first_each_a_rate_per_pull_of_its_column() -> None:
     deaths = build_boss_page(death_rows()).level.deaths
 
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_boss_model.py \
  tests/lab/test_boss_page.py \
  tests/lab/test_boss_read.py \
  tests/lab/test_kit.py \
  tests/lab/test_level_model.py
```

Expected, as observed file by file:

- `tests/lab/test_boss_model.py`: 5 failed, 53 passed, first with `AttributeError: 'PullMark' object has no attribute 'loss_class'`. Failing: `test_a_kill_s_mark_states_no_boss_life`, `test_a_killer_s_cell_states_its_share_its_rate_and_what_its_tooltip_lists`, `test_a_pull_s_mark_names_its_night_its_rank_its_reach_its_phase_and_its_loss`, `test_each_night_has_one_bar_of_its_counted_deaths_by_class`, `test_the_fall_is_a_class_of_the_legend_only_on_a_boss_read_for_falls`
- `tests/lab/test_boss_page.py`: 5 failed, 45 passed, first with `AssertionError: En plus de 3 s`. Failing: `test_a_pull_s_tooltip_names_its_night_its_rank_its_phase_and_its_loss`, `test_every_figure_of_the_section_carries_a_badge_and_every_mark_a_keyboard_stop`, `test_every_mark_can_be_reached_from_the_keyboard`, `test_the_deaths_read_per_pull_by_class_and_by_killing_ability`, `test_the_richer_boss_reaches_every_branch_the_french_check_reads`
- `tests/lab/test_boss_read.py`: 1 failed, 7 passed, first with `AttributeError: 'CountedDeathFacts' object has no attribute 'took_ms'`. Failing: `test_the_boss_is_read_over_every_report_of_ours_at_one_difficulty`
- `tests/lab/test_kit.py`: 82 passed. Its change only takes out the test of a macro this task removes
- `tests/lab/test_level_model.py`: 2 failed, 22 passed, first with `AttributeError: 'KindPart' object has no attribute 'death_class'`. Failing: `test_each_column_s_deaths_make_one_bar_of_their_classes`, `test_the_page_explains_each_class_either_legend_shows_once`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/boss.py`:

````diff
--- a/src/wowperf/lab/boss.py
+++ b/src/wowperf/lab/boss.py
@@ -103,7 +103,8 @@ def read_boss(
     pulls = records(
         con,
         "SELECT report_code, fight_id, start_ms, end_ms, boss_percentage, deaths_before_loss, "
-        "outcome, reach_ms, phase_id, phase_name, since_phase_ms, loss_kind, loss_ability "
+        "outcome, reach_ms, phase_id, phase_name, since_phase_ms, loss_kind, "
+        "loss_took_ms, loss_ability "
         f"FROM boss_pulls WHERE {SCOPE} ORDER BY report_code, start_ms",
         scope,
     )
@@ -115,7 +116,7 @@ def read_boss(
     )
     deaths = records(
         con,
-        "SELECT report_code, fight_id, name, server, death_order, at_ms, kind, "
+        "SELECT report_code, fight_id, name, server, death_order, at_ms, kind, took_ms, "
         f"killing_ability_id, ability_name, own_ready FROM counted_deaths WHERE {SCOPE}",
         scope,
     )
````

Modify `src/wowperf/lab/boss_model.py`:

````diff
--- a/src/wowperf/lab/boss_model.py
+++ b/src/wowperf/lab/boss_model.py
@@ -13,6 +13,14 @@ from wowperf.domain.base import Frozen
 from wowperf.lab import mechanics
 from wowperf.lab.adds import WAVE_GAP_MS, AddState
 from wowperf.lab.comparable import DEFAULT_COUNT, MIN_KILLS
+from wowperf.lab.death_classes import (
+    CLASS_ORDER,
+    ClassCount,
+    DeathClass,
+    class_counts,
+    classes_found,
+    death_class,
+)
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import (
     Spread,
@@ -26,14 +34,7 @@ from wowperf.lab.figures import (
     share,
     spread,
 )
-from wowperf.lab.night_model import (
-    KIND_ORDER,
-    KindCount,
-    Tick,
-    at_left,
-    kind_counts,
-    ticks,
-)
+from wowperf.lab.night_model import Tick, at_left, ticks
 from wowperf.lab.nights import Night, NightFacts, name_nights
 from wowperf.lab.reach import Outcome
 from wowperf.lab.sections import MechanicFacts, MechanicSection, section
@@ -54,6 +55,7 @@ class ReachFacts(Frozen):
     phase_name: str | None
     since_phase_ms: int | None
     loss_kind: LabKind | None
+    loss_took_ms: int | None
     loss_ability: str | None
 
 
@@ -77,10 +79,15 @@ class CountedDeathFacts(Frozen):
     death_order: int
     at_ms: int
     kind: LabKind
+    took_ms: int | None
     killing_ability_id: int | None
     ability_name: str | None
     own_ready: bool
 
+    @property
+    def death_class(self) -> DeathClass:
+        return death_class(self.kind, self.took_ms)
+
 
 class PlayerPullsFacts(Frozen):
     """The pulls one player played in one report, from the `player_pulls` view."""
@@ -235,7 +242,7 @@ class PullMark(Frozen):
     clock: str
     phase: PhaseTag
     since_clock: str | None
-    loss_kind: LabKind | None
+    loss_class: DeathClass | None
     loss_ability: str | None
     deaths_before_loss: int
     boss_percent: str | None
@@ -277,7 +284,9 @@ def _mark(night_index: int, night: Night, rank: int, pull: ReachFacts) -> PullMa
             if pull.since_phase_ms is not None and pull.since_phase_ms < pull.reach_ms
             else None
         ),
-        loss_kind=pull.loss_kind,
+        loss_class=(
+            None if pull.loss_kind is None else death_class(pull.loss_kind, pull.loss_took_ms)
+        ),
         loss_ability=pull.loss_ability,
         deaths_before_loss=pull.deaths_before_loss,
         boss_percent=(
@@ -708,18 +717,18 @@ KILLER_PERCENT = 5
 counted deaths; the rest fold into « autres » (design section 4.3)."""
 
 
-class KindPart(Frozen):
-    kind: LabKind
+class ClassPart(Frozen):
+    death_class: DeathClass
     count: int
     percent: int
     tip_id: str
 
 
-class KindBar(Frozen):
-    """One night's counted deaths by kind, and the median of its pulls' counted deaths."""
+class ClassBar(Frozen):
+    """One night's counted deaths by class, and the median of its pulls' counted deaths."""
 
     night: Night
-    parts: tuple[KindPart, ...]
+    parts: tuple[ClassPart, ...]
     deaths: int
     per_pull: Spread | None
 
@@ -733,7 +742,7 @@ class KillerCell(Frozen):
     width: float
     rate: str
     tip_id: str | None
-    kinds: tuple[KindCount, ...]
+    classes: tuple[ClassCount, ...]
     first: int
     fights: tuple[int, ...]
 
@@ -748,34 +757,33 @@ class KillerLine(Frozen):
 class Killing(Frozen):
     """What killed before each loss, night beside night (design section 4.3)."""
 
-    legend: tuple[KindCount, ...]
-    bars: tuple[KindBar, ...]
+    legend: tuple[ClassCount, ...]
+    bars: tuple[ClassBar, ...]
     killers: tuple[KillerLine, ...]
     killer_percent: int
 
 
-def _kind_parts(
-    deaths: Sequence[CountedDeathFacts], reads_falls: bool, tip_prefix: str
-) -> tuple[KindPart, ...]:
-    """Deaths as the parts of one bar of their kinds, each part its share."""
+def _class_parts(
+    deaths: Sequence[CountedDeathFacts], tip_prefix: str
+) -> tuple[ClassPart, ...]:
+    """Deaths as the parts of one bar of their classes, each part its share."""
     return tuple(
-        KindPart(
-            kind=count.kind, count=count.count,
-            percent=round(100 * count.count / len(deaths)),
-            tip_id=f"{tip_prefix}-{count.kind.value}",
+        ClassPart(
+            death_class=found.death_class, count=found.count,
+            percent=round(100 * found.count / len(deaths)),
+            tip_id=f"{tip_prefix}-{found.death_class.value}",
         )
-        for count in kind_counts((death.kind for death in deaths), reads_falls)
-        if count.count
+        for found in classes_found(death.death_class for death in deaths)
     )
 
 
-def _kind_bar(
-    index: int, group: _NightPulls, deaths: Sequence[CountedDeathFacts], reads_falls: bool
-) -> KindBar:
-    """The night's counted deaths as one bar of their kinds, each part its share."""
-    return KindBar(
+def _class_bar(
+    index: int, group: _NightPulls, deaths: Sequence[CountedDeathFacts]
+) -> ClassBar:
+    """The night's counted deaths as one bar of their classes, each part its share."""
+    return ClassBar(
         night=group.night,
-        parts=_kind_parts(deaths, reads_falls, f"tip-b{index}"),
+        parts=_class_parts(deaths, f"tip-b{index}"),
         deaths=len(deaths),
         per_pull=spread([pull.deaths_before_loss for pull in group.pulls], count_text),
     )
@@ -816,11 +824,7 @@ def _killer_cell(
         width=at_left(count / total, largest) if count else 0.0,
         rate=rate_text(count, pulls),
         tip_id=tip_id if count else None,
-        kinds=tuple(
-            KindCount(kind=kind, count=found)
-            for kind in KIND_ORDER
-            if (found := sum(1 for death in part if death.kind is kind))
-        ),
+        classes=classes_found(death.death_class for death in part),
         first=sum(1 for death in part if death.death_order == 1),
         fights=tuple(sorted({death.fight_id for death in part})),
     )
@@ -898,9 +902,9 @@ def _killing(
         for group in groups
     ]
     return Killing(
-        legend=kind_counts((death.kind for death in deaths), reads_falls),
+        legend=class_counts((death.death_class for death in deaths), reads_falls),
         bars=tuple(
-            _kind_bar(index, group, found, reads_falls)
+            _class_bar(index, group, found)
             for index, (group, found) in enumerate(zip(groups, night_deaths, strict=True))
         ),
         killers=_killers([len(group.pulls) for group in groups], night_deaths),
@@ -920,7 +924,7 @@ class DeathLine(Frozen):
     fight_id: int
     clock: str
     ability: str | None
-    kind: LabKind
+    death_class: DeathClass
     first: bool
     ready: bool
 
@@ -969,7 +973,7 @@ def _player_night(
             fight_id=death.fight_id,
             clock=clock(death.at_ms),
             ability=death.ability_name,
-            kind=death.kind,
+            death_class=death.death_class,
             first=death.death_order == 1,
             ready=death.own_ready,
         )
@@ -1599,19 +1603,19 @@ class TempoLine(Frozen):
     kills: tuple[KillTempo, ...]
 
 
-class LevelKindBar(Frozen):
-    """One column's deaths by kind: before the loss for us, over the whole kill for the
+class LevelClassBar(Frozen):
+    """One column's deaths by class: before the loss for us, over the whole kill for the
     kills."""
 
     column: LevelColumn
-    parts: tuple[KindPart, ...]
+    parts: tuple[ClassPart, ...]
     deaths: int
 
 
 class LevelDeaths(Frozen):
     per_pull: tuple[SpreadCell, ...]
-    legend: tuple[KindCount, ...]
-    bars: tuple[LevelKindBar, ...]
+    legend: tuple[ClassCount, ...]
+    bars: tuple[LevelClassBar, ...]
     killers: tuple[KillerLine, ...]
     killer_percent: int
 
@@ -1864,7 +1868,7 @@ def _level_deaths(
     deaths: Sequence[CountedDeathFacts],
     reads_falls: bool,
 ) -> LevelDeaths:
-    """Each column's deaths: per pull, by kind, and by killing ability, our night leading."""
+    """Each column's deaths: per pull, by class, and by killing ability, our night leading."""
     found = [_within(deaths, column.keys) for _, column in columns]
     per_pull = [
         spread([pull.deaths_before_loss for pull in _within(pulls, column.keys)], count_text)
@@ -1875,13 +1879,12 @@ def _level_deaths(
             SpreadCell(spread=cell, tip_id=None if cell is None else f"tip-vm-n{index}")
             for index, cell in enumerate(per_pull)
         ),
-        legend=kind_counts(
-            (death.kind for death in _within(deaths, _union(columns))), reads_falls
+        legend=class_counts(
+            (death.death_class for death in _within(deaths, _union(columns))), reads_falls
         ),
         bars=tuple(
-            LevelKindBar(
-                column=column, parts=_kind_parts(own, reads_falls, f"tip-vb{index}"),
-                deaths=len(own),
+            LevelClassBar(
+                column=column, parts=_class_parts(own, f"tip-vb{index}"), deaths=len(own)
             )
             for index, ((column, _), own) in enumerate(zip(columns, found, strict=True))
         ),
@@ -1936,7 +1939,8 @@ def _level(rows: BossRows, nights: Sequence[Night], types: Sequence[AddType]) ->
 
 class BossPage(Frozen):
     """The page. `wide_nights` are the nights « Les joueurs » and « Les adds » show, the
-    latest, and `left_out` counts the others; everything else shows every one of `nights`."""
+    latest, and `left_out` counts the others; everything else shows every one of `nights`.
+    `classes` are the classes of death a legend of the page shows, each explained once."""
 
     encounter_id: int
     boss: str
@@ -1950,6 +1954,7 @@ class BossPage(Frozen):
     call_deaths: int
     wall: Wall
     killing: Killing
+    classes: tuple[DeathClass, ...]
     roles: tuple[RoleGroup, ...]
     reads_falls: bool
     adds: Adds
@@ -1973,11 +1978,20 @@ def _sections(
     )
 
 
+def _shown_classes(killing: Killing, level: Level) -> tuple[DeathClass, ...]:
+    """The classes our legend or the kills' shows, in the order the pages draw them."""
+    others = () if level.deaths is None else level.deaths.legend
+    shown = {found.death_class for found in (*killing.legend, *others)}
+    return tuple(each for each in CLASS_ORDER if each in shown)
+
+
 def build_boss_page(rows: BossRows) -> BossPage:
     nights = name_nights(rows.nights)
     groups = _by_night(nights, rows.pulls)
     axis_ms = _axis_ms(groups)
     adds = _adds(groups, rows.adds, axis_ms)
+    killing = _killing(groups, rows.deaths, rows.reads_falls)
+    level = _level(rows, nights, adds.types)
     return BossPage(
         encounter_id=rows.encounter_id,
         boss=rows.boss,
@@ -1990,7 +2004,8 @@ def build_boss_page(rows: BossRows) -> BossPage:
         kills=sum(_count(group, Outcome.KILL) for group in groups),
         call_deaths=WIPE_CALL_DEATHS,
         wall=_wall(groups, nights, rows.openings, axis_ms),
-        killing=_killing(groups, rows.deaths, rows.reads_falls),
+        killing=killing,
+        classes=_shown_classes(killing, level),
         roles=_roles(groups, rows.players, rows.deaths),
         reads_falls=rows.reads_falls,
         adds=adds,
@@ -1998,6 +2013,6 @@ def build_boss_page(rows: BossRows) -> BossPage:
             groups, rows.phase_time, rows.targets, rows.player_damage, rows.players,
             frozenset(life.game_id for life in rows.adds),
         ),
-        level=_level(rows, nights, adds.types),
+        level=level,
         mechanics=_sections(rows.mechanics, [night.report_code for night in nights]),
     )
````

Modify `src/wowperf/lab/level.py`:

````diff
--- a/src/wowperf/lab/level.py
+++ b/src/wowperf/lab/level.py
@@ -167,7 +167,7 @@ def read_level(con: Connection, encounter_id: int, difficulty: int) -> LevelRows
                 con,
                 "SELECT report_code, fight_id, start_ms, end_ms, boss_percentage, "
                 "deaths_before_loss, outcome, reach_ms, phase_id, phase_name, since_phase_ms, "
-                f"loss_kind, loss_ability FROM boss_pulls WHERE {OTHERS}",
+                f"loss_kind, loss_took_ms, loss_ability FROM boss_pulls WHERE {OTHERS}",
                 scope, keys,
             )
         ),
@@ -185,7 +185,7 @@ def read_level(con: Connection, encounter_id: int, difficulty: int) -> LevelRows
             for row in _chosen(
                 con,
                 "SELECT report_code, fight_id, NULL AS name, NULL AS server, death_order, "
-                "at_ms, kind, killing_ability_id, ability_name, own_ready "
+                "at_ms, kind, took_ms, killing_ability_id, ability_name, own_ready "
                 f"FROM counted_deaths WHERE {OTHERS}",
                 scope, keys,
             )
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -1,7 +1,7 @@
 # ABOUTME: The night page's view model, and the pure builder that fills it from the lab's rows.
 # ABOUTME: Python computes and formats every figure; the template writes every sentence, in French.
 
-from collections.abc import Iterable, Sequence
+from collections.abc import Sequence
 from datetime import UTC, datetime
 
 from wowperf.domain.analysis.death_kinds import ONE_HIT_SHARE, WINDOW_MS, WINDOW_SHARE
@@ -31,10 +31,6 @@ from wowperf.lab.nights import REPORT_URL
 from wowperf.lab.sections import MechanicFacts, MechanicSection, section
 from wowperf.lab.wipe_calls import Suicide
 
-KIND_ORDER = (
-    LabKind.SCRIPTED, LabKind.ONE_SHOT, LabKind.BURST, LabKind.ATTRITION, LabKind.FALL,
-    LabKind.UNJUDGED,
-)
 TICK_MS = 60_000
 
 
@@ -143,11 +139,6 @@ class PullRow(Frozen):
     marks: tuple[Mark, ...]
 
 
-class KindCount(Frozen):
-    kind: LabKind
-    count: int
-
-
 class KillerRow(Frozen):
     ability: str | None
     is_fall: bool
@@ -255,15 +246,6 @@ def _pull_row(
     )
 
 
-def kind_counts(kinds: Iterable[LabKind], reads_falls: bool) -> tuple[KindCount, ...]:
-    """Every kind with its count. The unknown only when some death reads as it, and the
-    fall only on a boss whose `[wipe_call]` reads falls."""
-    found = list(kinds)
-    counts = tuple(KindCount(kind=kind, count=found.count(kind)) for kind in KIND_ORDER)
-    hidden_at_zero = {LabKind.UNJUDGED} if reads_falls else {LabKind.UNJUDGED, LabKind.FALL}
-    return tuple(c for c in counts if c.count or c.kind not in hidden_at_zero)
-
-
 def _id_key(ability_id: int | None) -> tuple[bool, int]:
     """An ability id as a sort key that makes no id a tie: a missing one sorts first."""
     return (ability_id is not None, ability_id or 0)
````

Modify `src/wowperf/lab/pages/boss.html.j2`:

````diff
--- a/src/wowperf/lab/pages/boss.html.j2
+++ b/src/wowperf/lab/pages/boss.html.j2
@@ -95,11 +95,11 @@
 <div class="wrap">
 <h2>Ce qui tue avant la perte</h2>
 <p class="note">Une mort compte jusqu'à la perte de son pull ; sur un kill et sur un reset, toutes comptent.{% if page.reads_falls %} Une chute est une mort sans coup fatal nommé, au bord de la salle.{% endif %}</p>
-<p class="legend">{% for count in page.killing.legend %}<span><i class="sw k-{{ count.kind }}"></i>{{ kit.kind_label(count.kind) }} {{ count.count }}</span>{% endfor %}{{ kit.badge("derived") }}</p>
+{{ kit.class_legend(page.killing.legend, "derived") }}
 <div class="card chart" id="types">
 <h3>Les morts comptées par type {{ kit.badge("derived") }}</h3>
 {% for bar in page.killing.bars %}
-<div class="wl"><span>{{ kit.night_label(bar.night) }}</span><span class="kb">{% for part in bar.parts %}<span class="kp k-{{ part.kind }}" style="flex-grow:{{ part.count }}" tabindex="0" role="img" aria-label="{{ kit.kind_label(part.kind) }}, {{ part.count }}" data-tip="{{ part.tip_id }}"></span>{% endfor %}</span><span class="r">{{ bar.deaths }} mort{{ "s" if bar.deaths > 1 else "" }}{% if bar.per_pull %} · médiane {{ bar.per_pull.median }} par pull{% endif %}</span></div>
+<div class="wl"><span>{{ kit.night_label(bar.night) }}</span>{{ kit.parts_bar(bar.parts) }}<span class="r">{{ bar.deaths }} mort{{ "s" if bar.deaths > 1 else "" }}{% if bar.per_pull %} · médiane {{ bar.per_pull.median }} par pull{% endif %}</span></div>
 {% endfor %}
 </div>
 <div class="card scroll" id="capacites">
@@ -305,12 +305,12 @@
 <div class="card scroll" id="niveau-morts">
 <h3>Les morts</h3>
 <p class="note">Par pull : avant la perte pour nous, sur tout le combat pour les kills.</p>
-<p class="legend">{% for count in deaths.legend %}<span><i class="sw k-{{ count.kind }}"></i>{{ kit.kind_label(count.kind) }} {{ count.count }}</span>{% endfor %}{{ kit.badge("derived") }}</p>
+{{ kit.class_legend(deaths.legend, "derived") }}
 <table>
 <thead><tr><th>Mesure</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 <tr><td>Morts par pull</td>{% for cell in deaths.per_pull %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.spread %}{{ kit.value(cell.spread.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
-<tr><td>Par type</td>{% for bar in deaths.bars %}<td class="kc">{% if bar.deaths %}<span class="kb">{% for part in bar.parts %}<span class="kp k-{{ part.kind }}" style="flex-grow:{{ part.count }}" tabindex="0" role="img" aria-label="{{ kit.kind_label(part.kind) }}, {{ part.count }}" data-tip="{{ part.tip_id }}"></span>{% endfor %}</span><small class="note">{{ bar.deaths }} mort{{ "s" if bar.deaths > 1 else "" }}</small>{% else %}—{% endif %}</td>{% endfor %}</tr>
+<tr><td>Par type</td>{% for bar in deaths.bars %}<td class="kc">{% if bar.deaths %}{{ kit.parts_bar(bar.parts) }}<small class="note">{{ bar.deaths }} mort{{ "s" if bar.deaths > 1 else "" }}</small>{% else %}—{% endif %}</td>{% endfor %}</tr>
 </tbody>
 </table>
 <h3>Ce qui tue</h3>
@@ -344,6 +344,7 @@
 <li><b>Meilleur pull perdu.</b> Le pull perdu dont la perte vient le plus tard, avec sa phase. Sur un boss dont les phases s'ouvrent sur les points de vie du boss, plus tard n'est pas toujours plus loin.</li>
 <li><b>Phase.</b> Celle que nomment les transitions du journal au moment de la perte, pas la dernière atteinte : un pull peut mourir en phase un puis glisser en phase deux. Un trait de phase est à l'ouverture médiane de la phase sur les pulls qui l'ont atteinte ; la première phase n'en a pas. « Sans phase » : le journal n'en nomme aucune à ce moment ; « phase inconnue » : il en nomme une que la liste du boss ignore.</li>
 <li><b>Courbe.</b> À chaque seconde, la part des pulls perdus ou gagnés d'une soirée encore debout ; un pull perdu à 3,5 secondes est encore debout à 3 et tombé à 4. Un kill reste debout jusqu'au bout.</li>
+<li><b>Comment une mort arrive.</b> Mécanique mortelle : l'excès de dégâts du coup fatal dépasse à lui seul une vie entière. One-shot : ce coup, absorbé et excès compris, fait au moins {{ class_rules.one_hit_percent }} % d'une vie. Les autres sont rangées selon le temps qu'ont mis à partir les derniers {{ class_rules.window_percent }} % d'une vie, arrondi au dixième de seconde. Indéterminé : le journal ne donne pas de quoi juger. Ce temps dit à quelle vitesse la mort est venue, pas si elle pouvait être évitée.</li>
 <li><b>Ce qui tue.</b> Les morts comptées de chaque soirée par capacité, une capacité étant reconnue par son identifiant d'un rapport à l'autre. Sa ligne apparaît dès qu'elle fait {{ page.killing.killer_percent }} % des morts comptées d'une soirée.</li>
 <li><b>Joueurs.</b> Morts par pull : les morts comptées sur les pulls joués. Fois mort en premier : les pulls dont sa mort est la première, quand elle compte. Défensif prêt, pas utilisé : un défensif du joueur prêt et non pressé à sa mort, en supposant les temps de recharge de la liste du projet.</li>
 <li><b>Chiffres.</b> Un moment, ou un compte d'un pull : une médiane et sa plage. Pour comparer des soirées de tailles différentes : une part, ou un taux par pull, le total divisé par les pulls joués. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas.</li>
@@ -367,6 +368,7 @@
 </section>
 <footer class="band alt"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab boss</code>, depuis la base locale du lab.</p></div></footer>
 <div class="tips">
+{{ kit.class_tips(page.classes) }}
 {% call kit.tip("tip-h-lost") %}Les pulls arrivés à leur perte : la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, ou l'appel du wipe sur un boss qui le lit.{% endcall %}
 {% call kit.tip("tip-h-reset") %}Un wipe abandonné avant sa perte, compté à part.{% endcall %}
 {% call kit.tip("tip-h-best") %}Le pull perdu dont la perte vient le plus tard dans la soirée.{% endcall %}
@@ -387,18 +389,18 @@
 {% for panel in page.wall.panels %}
 {% for point in panel.points %}
 {% set pull = point.pull %}
-{% call kit.tip(pull.tip_id) %}<b>{{ pull.night.label }} · pull {{ pull.rank }}</b> · combat {{ pull.fight_id }}<br>{{ kit.outcome_label(pull.outcome)|capitalize }} à {{ pull.clock }}, {{ kit.phase_label(pull.phase) }}{% if pull.since_clock %}, {{ pull.since_clock }} après son ouverture{% endif %}{% if pull.loss_kind %}<br>Perte : {{ kit.ability_label(pull.loss_ability, pull.loss_kind) }} ({{ kit.kind_label(pull.loss_kind) }}){% endif %}<br>{{ pull.deaths_before_loss }} mort{{ "s" if pull.deaths_before_loss > 1 else "" }} comptée{{ "s" if pull.deaths_before_loss > 1 else "" }}{% if pull.boss_percent %}<br>Boss à {{ pull.boss_percent }} %{% endif %}{% endcall %}
+{% call kit.tip(pull.tip_id) %}<b>{{ pull.night.label }} · pull {{ pull.rank }}</b> · combat {{ pull.fight_id }}<br>{{ kit.outcome_label(pull.outcome)|capitalize }} à {{ pull.clock }}, {{ kit.phase_label(pull.phase) }}{% if pull.since_clock %}, {{ pull.since_clock }} après son ouverture{% endif %}{% if pull.loss_class %}<br>Perte : {{ kit.ability_label(pull.loss_ability, pull.loss_class) }} ({{ kit.class_label(pull.loss_class) | lower }}){% endif %}<br>{{ pull.deaths_before_loss }} mort{{ "s" if pull.deaths_before_loss > 1 else "" }} comptée{{ "s" if pull.deaths_before_loss > 1 else "" }}{% if pull.boss_percent %}<br>Boss à {{ pull.boss_percent }} %{% endif %}{% endcall %}
 {% endfor %}
 {% endfor %}
 {% for bar in page.killing.bars %}
 {% for part in bar.parts %}
-{% call kit.tip(part.tip_id) %}<b>{{ bar.night.label }}</b><br>{{ kit.kind_label(part.kind) }} : {{ part.count }} mort{{ "s" if part.count > 1 else "" }}, {{ part.percent }} % des morts comptées{% endcall %}
+{% call kit.tip(part.tip_id) %}<b>{{ bar.night.label }}</b><br>{{ kit.class_label(part.death_class) }} : {{ part.count }} mort{{ "s" if part.count > 1 else "" }}, {{ part.percent }} % des morts comptées{% endcall %}
 {% endfor %}
 {% endfor %}
 {% for killer in page.killing.killers %}
 {% for cell in killer.cells %}
 {% if cell.tip_id %}
-{% call kit.tip(cell.tip_id) %}<b>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</b> · {{ page.nights[loop.index0].label }}<br>{{ cell.count }} mort{{ "s" if cell.count > 1 else "" }} comptée{{ "s" if cell.count > 1 else "" }}, {{ cell.percent }} % de la soirée, {{ cell.rate }} par pull<br>{% for count in cell.kinds %}{{ kit.kind_label(count.kind) }} {{ count.count }}{% if not loop.last %} · {% endif %}{% endfor %}<br>Premières morts : {{ cell.first }}<br>Combats : {{ cell.fights|join(", ") }}{% endcall %}
+{% call kit.tip(cell.tip_id) %}<b>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</b> · {{ page.nights[loop.index0].label }}<br>{{ cell.count }} mort{{ "s" if cell.count > 1 else "" }} comptée{{ "s" if cell.count > 1 else "" }}, {{ cell.percent }} % de la soirée, {{ cell.rate }} par pull<br>{{ kit.class_line(cell.classes) }}<br>Premières morts : {{ cell.first }}<br>Combats : {{ cell.fights|join(", ") }}{% endcall %}
 {% endif %}
 {% endfor %}
 {% endfor %}
@@ -406,7 +408,7 @@
 {% for player in group.players %}
 {% for night in player.nights %}
 {% if night.tip_id %}
-{% call kit.tip(night.tip_id) %}<b>{{ player.name }}{% if player.shares_name %} ({{ player.server or "serveur inconnu" }}){% endif %}</b> · {{ page.wide_nights[loop.index0].label }}{% for line in night.lines %}<br>Pull {{ line.rank }} · combat {{ line.fight_id }}, {{ line.clock }} : {{ kit.ability_label(line.ability, line.kind) }} ({{ kit.kind_label(line.kind) }}){% if line.first %}, première mort{% endif %}{% if line.ready %}, défensif prêt{% endif %}{% endfor %}{% endcall %}
+{% call kit.tip(night.tip_id) %}<b>{{ player.name }}{% if player.shares_name %} ({{ player.server or "serveur inconnu" }}){% endif %}</b> · {{ page.wide_nights[loop.index0].label }}{% for line in night.lines %}<br>Pull {{ line.rank }} · combat {{ line.fight_id }}, {{ line.clock }} : {{ kit.ability_label(line.ability, line.death_class) }} ({{ kit.class_label(line.death_class) | lower }}){% if line.first %}, première mort{% endif %}{% if line.ready %}, défensif prêt{% endif %}{% endfor %}{% endcall %}
 {% endif %}
 {% endfor %}
 {% endfor %}
@@ -480,14 +482,14 @@
 {% endfor %}
 {% for bar in level.deaths.bars %}
 {% for part in bar.parts %}
-{% call kit.tip(part.tip_id) %}<b>{{ kit.column_name(bar.column) }}</b><br>{{ kit.kind_label(part.kind) }} : {{ part.count }} mort{{ "s" if part.count > 1 else "" }}, {{ part.percent }} % des morts de la colonne{% endcall %}
+{% call kit.tip(part.tip_id) %}<b>{{ kit.column_name(bar.column) }}</b><br>{{ kit.class_label(part.death_class) }} : {{ part.count }} mort{{ "s" if part.count > 1 else "" }}, {{ part.percent }} % des morts de la colonne{% endcall %}
 {% endfor %}
 {% endfor %}
 {% for killer in level.deaths.killers %}
 {% for cell in killer.cells %}
 {% if cell.tip_id %}
 {% set column = level.columns[loop.index0] %}
-{% call kit.tip(cell.tip_id) %}<b>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</b> · {{ kit.column_name(column) }}<br>{{ cell.count }} mort{{ "s" if cell.count > 1 else "" }}, {{ cell.percent }} % de la colonne, {{ cell.rate }} par {{ "pull" if column.night else "kill" }}<br>{% for count in cell.kinds %}{{ kit.kind_label(count.kind) }} {{ count.count }}{% if not loop.last %} · {% endif %}{% endfor %}<br>Premières morts : {{ cell.first }}{% if column.night %}<br>Combats : {{ cell.fights|join(", ") }}{% endif %}{% endcall %}
+{% call kit.tip(cell.tip_id) %}<b>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</b> · {{ kit.column_name(column) }}<br>{{ cell.count }} mort{{ "s" if cell.count > 1 else "" }}, {{ cell.percent }} % de la colonne, {{ cell.rate }} par {{ "pull" if column.night else "kill" }}<br>{{ kit.class_line(cell.classes) }}<br>Premières morts : {{ cell.first }}{% if column.night %}<br>Combats : {{ cell.fights|join(", ") }}{% endif %}{% endcall %}
 {% endif %}
 {% endfor %}
 {% endfor %}
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -3,16 +3,18 @@
 {% macro badge(confidence) %}<span class="badge">{{ badge_word(confidence) }}</span>{% endmacro %}
 {% macro ask(name, tip_id, stop=true) %}<span class="q"{% if stop %} tabindex="0"{% endif %} data-tip="{{ tip_id }}">{{ name }}</span>{% endmacro %}
 {% macro value(figure, unit="") %}{% if figure is zero %}<span class="z">{{ figure }}{{ unit }}</span>{% else %}{{ figure }}{{ unit }}{% endif %}{% endmacro %}
-{% macro kind_label(kind) %}{% if kind == "scripted" %}scripté{% elif kind == "one_shot" %}one-shot{% elif kind == "burst" %}burst{% elif kind == "attrition" %}usure{% elif kind == "fall" %}chute{% elif kind == "unjudged" %}non jugé{% endif %}{% endmacro %}
 {% macro class_label(death_class) %}{% if death_class == "scripted" %}Mécanique mortelle{% elif death_class == "one_shot" %}One-shot{% elif death_class == "under_one" %}En moins d'{{ class_rules.fast_seconds }} s{% elif death_class == "one_to_three" %}En {{ class_rules.fast_seconds }} à {{ class_rules.window_seconds }} s{% elif death_class == "over_three" %}En plus de {{ class_rules.window_seconds }} s{% elif death_class == "fall" %}Chute{% elif death_class == "unjudged" %}Indéterminé{% endif %}{% endmacro %}
 {% macro class_rule(death_class) %}{% if death_class == "scripted" %}Un coup qui dépasse d'une vie entière ce qu'il fallait pour tuer.{% elif death_class == "one_shot" %}Un seul coup d'au moins {{ class_rules.one_hit_percent }} % d'une vie.{% elif death_class == "under_one" %}{{ class_rules.window_percent }} % d'une vie partis en moins d'{{ class_rules.fast_seconds }} s : pas le temps de réagir.{% elif death_class == "one_to_three" %}{{ class_rules.window_percent }} % d'une vie partis en {{ class_rules.fast_seconds }} à {{ class_rules.window_seconds }} s. Le temps seul ne dit pas si un soin ou un défensif pouvait encore tomber.{% elif death_class == "over_three" %}Une mort lente : {{ class_rules.window_percent }} % d'une vie partis en plus de {{ class_rules.window_seconds }} s.{% elif death_class == "fall" %}Aucun coup fatal nommé, et une dernière position au bord du terrain. C'est une règle écrite, qui peut se tromper.{% elif death_class == "unjudged" %}Le journal ne donne pas de quoi juger.{% endif %}{% endmacro %}
 {% macro class_name(death_class) %}<i class="sw k-{{ death_class }}"></i>{{ ask(class_label(death_class), "tip-c-" ~ death_class) }}{% endmacro %}
 {% macro class_legend(counts, confidence) %}<p class="legend">{% for each in counts %}<span>{{ class_name(each.death_class) }} <b>{{ each.count }}</b></span>{% endfor %}{{ badge(confidence) }}</p>{% endmacro %}
 {% macro class_tips(classes) %}{% for each in classes %}{% call tip("tip-c-" ~ each) %}<b>{{ class_label(each) }}</b><br>{{ class_rule(each) }}{% endcall %}{% endfor %}{% endmacro %}
-{% macro class_bar(counts, width) %}<span class="sb" style="width:{{ width }}%">{% for each in counts %}<span class="sg k-{{ each.death_class }}" style="flex:{{ each.count }}" role="img" aria-label="{{ class_label(each.death_class) }}, {{ each.count }}" data-tip="tip-c-{{ each.death_class }}">{{ each.count }}</span>{% endfor %}</span>{% endmacro %}
+{% macro class_part(death_class, count, tip_id, stop=false) %}<span class="sg k-{{ death_class }}" style="flex:{{ count }}"{% if stop %} tabindex="0"{% endif %} role="img" aria-label="{{ class_label(death_class) }}, {{ count }}" data-tip="{{ tip_id }}">{{ count }}</span>{% endmacro %}
+{% macro class_bar(counts, width) %}<span class="sb" style="width:{{ width }}%">{% for each in counts %}{{ class_part(each.death_class, each.count, "tip-c-" ~ each.death_class) }}{% endfor %}</span>{% endmacro %}
+{% macro parts_bar(parts) %}<span class="sb">{% for part in parts %}{{ class_part(part.death_class, part.count, part.tip_id, true) }}{% endfor %}</span>{% endmacro %}
+{% macro class_line(counts) %}{% for each in counts %}{{ class_label(each.death_class) }} : {{ each.count }}{% if not loop.last %}<br>{% endif %}{% endfor %}{% endmacro %}
 {% macro hits(speed) %}{{ speed.hits }} coup{% if speed.hits != 1 %}s {% if speed.took %}en {{ speed.took }} s{% else %}au même instant{% endif %}{% endif %}{% endmacro %}
 {% macro how(mark) %}{% if mark.speed %}{{ hits(mark.speed) }}{% else %}{{ class_label(mark.death_class) }}{% if mark.death_class in ("scripted", "one_shot") and mark.hit_share is not none %}, {{ mark.hit_share }} % d'une vie{% endif %}{% endif %}{% endmacro %}
-{% macro ability_label(ability, kind) %}{% if ability %}{{ ability }}{% elif kind == "fall" %}aucun coup fatal nommé{% else %}capacité non nommée{% endif %}{% endmacro %}
+{% macro ability_label(ability, death_class) %}{% if ability %}{{ ability }}{% elif death_class == "fall" %}aucun coup fatal nommé{% else %}capacité non nommée{% endif %}{% endmacro %}
 {% macro ordinal(n) %}{{ "1re" if n == 1 else n ~ "e" }}{% endmacro %}
 {% macro difficulty(n) %}{% if n == 3 %}Normal{% elif n == 4 %}Héroïque{% elif n == 5 %}Mythique{% else %}difficulté {{ n }}{% endif %}{% endmacro %}
 {% macro consumable_label(name) %}{% if name == "health potion" %}potion de soins{% elif name == "healthstone" %}pierre de soins{% else %}{{ name }}{% endif %}{% endmacro %}
````

Modify `src/wowperf/lab/pages/theme.css`:

````diff
--- a/src/wowperf/lab/pages/theme.css
+++ b/src/wowperf/lab/pages/theme.css
@@ -46,8 +46,6 @@ p{margin:0 0 12px;max-width:72ch}
 .lost{position:absolute;top:0;margin-left:-5px;width:0;height:0;border-left:5px solid transparent;border-right:5px solid transparent;border-top:6px solid var(--ink)}
 .k-scripted{background:var(--k7)}
 .k-one_shot{background:var(--k2)}
-.k-burst{background:var(--k1)}
-.k-attrition{background:var(--k3)}
 .k-under_one{background:var(--k1)}
 .k-one_to_three{background:var(--k5)}
 .k-over_three{background:var(--k3)}
@@ -104,7 +102,7 @@ td.kc{min-width:140px}
 .dtrk{position:relative;display:block}
 .nd{position:absolute;width:10px;height:10px;margin-left:-5px;border-radius:50%;background:var(--c);box-shadow:0 0 0 2px var(--bg)}
 .nd::after,.mp::after{content:"";position:absolute;inset:-4px}
-.nd:focus-visible,.mp:focus-visible,.kp:focus-visible,.rl:focus-visible,td[tabindex]:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
+.nd:focus-visible,.mp:focus-visible,.sg:focus-visible,.rl:focus-visible,td[tabindex]:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
 .sm{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}
 .smp{margin:0}
 .smp figcaption{font-size:14px;margin-bottom:6px}
@@ -118,8 +116,6 @@ td.kc{min-width:140px}
 .shape.o-lost,.shape.o-reset{border-radius:50%}
 .shape.o-reset{background:transparent;box-shadow:inset 0 0 0 2px var(--ink2)}
 .shape.o-kill{border-radius:2px}
-.kb{display:flex;gap:2px;height:14px;border-radius:4px;overflow:hidden}
-.kp{min-width:2px}
 .mb{display:block;height:6px;background:var(--line);border-radius:3px;margin-top:3px;min-width:60px}
 .mb span{display:block;height:100%;border-radius:3px;background:var(--bar)}
 tr.rg th{padding-top:14px;color:var(--ink);font-weight:700}
````

- [ ] **Step 4: Run the check**

The commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,377 passed over the pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss.py \
  src/wowperf/lab/boss_model.py \
  src/wowperf/lab/level.py \
  src/wowperf/lab/night_model.py \
  src/wowperf/lab/pages/boss.html.j2 \
  src/wowperf/lab/pages/kit.html.j2 \
  src/wowperf/lab/pages/theme.css \
  tests/lab/test_boss_model.py \
  tests/lab/test_boss_page.py \
  tests/lab/test_boss_read.py \
  tests/lab/test_kit.py \
  tests/lab/test_level_model.py
```

Commit message:

```
Cut the boss page's deaths by the same classes

The two pages must not name one death in two ways. Our nights and the
kills are read by the same rule, so their bars compare.
```

### Task 5: What each player still had, one row each

The defensives table had a row per player and defensive, mostly zeros, and its fullest column was « Jamais
vu ». It becomes a row per player, each death counted once in the first column that fits, with the
defensives named beside it. The detail per defensive stays, folded, under the new names. The
consumables get their own table, over the only deaths where the log says something of them.

**Files:**
- Create: `src/wowperf/lab/death_tools.py`
- Modify: `src/wowperf/lab/night.py`, `src/wowperf/lab/night_model.py`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/theme.css`
- Test: `tests/lab/test_death_tools.py`, `tests/lab/test_night_model.py`, `tests/lab/test_night_page.py`, `tests/lab/test_night_read.py`

**Interfaces:**
- Consumes: Tasks 1 and 3; the states of `domain/analysis/recap.py`: `READY`, `HELD`, `FADED`,
  `PRESSED`, `COOLDOWN`, `UNSEEN`.
- Produces:
  - `lab/death_tools.py`, which reads no database:
    - `Tool(ability_id, ability, state)`, `DeathTools(player, server, tools)`,
        `NamedTool(ability, deaths, untouched)`
    - `DefensiveRow(player, deaths, ready, untouched, active, used, unknown, named)`,
        `DefensiveTable(rows, total)`, `defensive_table(deaths) -> DefensiveTable`
    - `ConsumableRow(player, deaths, ready, drunk, cooldown, named)`,
        `ConsumableTable(rows, deaths, unsaid)`, `consumable_table(deaths) -> ConsumableTable`
  - `ToolFacts(fight_id, order, group, ability_id, ability, state)` and `NightRows.tools`;
      `DeathFacts.server`; `PooledFacts` loses `group` and gains the property `unknown`
  - `NightPage.defensives: DefensiveTable`, `.pooled: tuple[PooledFacts, ...]`,
      `.consumables: ConsumableTable`
  - kit macro `named_tools(named)`, the section's id `defensifs`

- [ ] **Step 1: Write the tests**

The columns compete for one death, so the tests take them two by two. They hold the strict reading of
conflict 1: a defensive only seen pressed is not one that is over.

Create `tests/lab/test_death_tools.py`:

````python
# ABOUTME: Which column a counted death falls in: its player's defensives, then their consumables.
# ABOUTME: Pure rules: each column alone, each pair that competes for a death, the rows' order.

import pytest

from wowperf.lab.death_tools import (
    ConsumableRow,
    DeathTools,
    DefensiveRow,
    NamedTool,
    Tool,
    consumable_table,
    defensive_table,
)

BLOCK, IMAGE, SHIELD = "Ice Block", "Mirror Image", "Shield Wall"


def death(player: str = "Emberkin", server: str = "Hyjal", **states: str) -> DeathTools:
    """A death of `player` and the state of each of their tools at it, by the tool's name."""
    names = {"block": BLOCK, "image": IMAGE, "wall": SHIELD}
    return DeathTools(
        player=player, server=server,
        tools=tuple(
            Tool(ability_id=len(name), ability=names[name], state=state)
            for name, state in states.items()
        ),
    )


def column(*deaths: DeathTools) -> str:
    """The one column the first of `deaths` falls in, the others only saying what was used."""
    alone, together = defensive_table(deaths[1:]).total, defensive_table(deaths).total
    (found,) = (
        name for name in ("ready", "untouched", "active", "used", "unknown")
        if getattr(together, name) - getattr(alone, name) == 1
    )
    return found


USED_BEFORE = death(block="cooldown", image="cooldown", wall="cooldown")
"""An earlier death that shows every tool was used that night, all of them over by then."""


@pytest.mark.parametrize(
    ("states", "expected"),
    [
        ({"block": "ready"}, "ready"),
        ({"block": "unseen"}, "untouched"),
        ({"block": "held"}, "active"),
        ({"block": "cooldown"}, "used"),
        ({"block": "faded"}, "used"),
        ({"block": "cooldown", "image": "faded"}, "used"),
        ({"block": "pressed"}, "unknown"),
        ({"block": "unjudged"}, "unknown"),
        ({}, "unknown"),
        # Two columns fit: the first from the left takes the death.
        ({"block": "unseen", "image": "ready"}, "ready"),
        ({"block": "held", "image": "ready"}, "ready"),
        ({"block": "held", "image": "unseen"}, "untouched"),
        ({"block": "cooldown", "image": "unseen"}, "untouched"),
        ({"block": "cooldown", "image": "held"}, "active"),
        # One tool the log cannot place is enough not to say that all were used.
        ({"block": "cooldown", "image": "unjudged"}, "unknown"),
        ({"block": "faded", "image": "pressed"}, "unknown"),
    ],
)
def test_a_death_falls_in_the_first_column_that_fits(
    states: dict[str, str], expected: str
) -> None:
    assert column(death(**states), USED_BEFORE) == expected


def test_a_tool_never_used_at_any_death_of_the_night_is_left_out() -> None:
    """A talent not taken looks exactly like a button never pressed."""
    assert column(death(block="unseen"), death(block="unseen")) == "unknown"
    assert column(death(block="unseen", image="cooldown"), death(image="faded")) == "used"


def test_another_player_s_use_does_not_make_a_tool_available() -> None:
    assert column(death(block="unseen"), death("Stonewake", block="cooldown")) == "unknown"
    # Nor does that of a player of the same name on another server.
    assert column(death(block="unseen"), death(server="Dalaran", block="cooldown")) == "unknown"


def test_two_tools_of_one_name_are_told_apart_by_their_ids() -> None:
    def pressed(ability_id: int, state: str) -> DeathTools:
        tool = Tool(ability_id=ability_id, ability=BLOCK, state=state)
        return DeathTools(player="Emberkin", server="Hyjal", tools=(tool,))

    assert column(pressed(45438, "unseen"), pressed(414658, "cooldown")) == "unknown"
    assert column(pressed(45438, "unseen"), pressed(45438, "cooldown")) == "untouched"


def test_a_row_counts_each_death_once_and_names_what_was_left_with_how_many_deaths() -> None:
    table = defensive_table([
        death(block="ready", image="unseen"),
        death(block="ready", image="ready"),
        death(block="cooldown", image="unseen"),
        death(block="held", image="cooldown"),
        death(block="faded", image="cooldown"),
        death(block="unjudged", image="cooldown"),
    ])

    (row,) = table.rows
    assert row == DefensiveRow(
        player="Emberkin", deaths=6, ready=2, untouched=1, active=1, used=1, unknown=1,
        named=(
            NamedTool(ability=BLOCK, deaths=2, untouched=False),
            NamedTool(ability=IMAGE, deaths=1, untouched=False),
            NamedTool(ability=IMAGE, deaths=1, untouched=True),
        ),
    )


def test_players_come_by_deaths_with_a_defensive_ready_and_the_raid_s_total_last() -> None:
    table = defensive_table([
        death("Bríala", block="cooldown"),
        death("Bríala", block="ready"),
        death("Stonewake", wall="cooldown"),
        death("Stonewake", wall="unseen"),
        death("Emberkin", block="ready"),
        death("Emberkin", block="ready"),
        *(death("Кириллица", block="cooldown") for _ in range(3)),
    ])

    assert [(row.player, row.ready, row.untouched) for row in table.rows] == [
        ("Emberkin", 2, 0), ("Bríala", 1, 0), ("Stonewake", 0, 1), ("Кириллица", 0, 0)
    ]
    for row in (*table.rows, table.total):
        assert row.deaths == row.ready + row.untouched + row.active + row.used + row.unknown
    assert (table.total.deaths, table.total.ready, table.total.untouched) == (9, 3, 1)
    assert table.total.named == ()


def test_a_night_with_no_counted_death_has_no_row() -> None:
    assert defensive_table([]).rows == ()
    assert defensive_table([]).total.deaths == 0


def test_consumables_are_judged_only_where_the_log_shows_one_drunk() -> None:
    """The core gives no state to a consumable never drunk in the pull, so such a death has
    none: it is counted apart, in no column."""
    table = consumable_table([
        death(block="ready", image="cooldown"),
        death(block="pressed"),
        death(block="cooldown"),
        death("Stonewake"),
        death("Stonewake", block="unjudged"),
    ])

    assert table.rows == (
        ConsumableRow(
            player="Emberkin", deaths=3, ready=1, drunk=1, cooldown=1,
            named=(NamedTool(ability=BLOCK, deaths=1, untouched=False),),
        ),
    )
    assert (table.deaths, table.unsaid) == (5, 2)


def test_consumables_come_by_deaths_with_one_ready() -> None:
    table = consumable_table([
        death("Bríala", block="cooldown"), death("Emberkin", block="ready"),
    ])

    assert [row.player for row in table.rows] == ["Emberkin", "Bríala"]
````

Modify `tests/lab/test_night_model.py`:

````diff
--- a/tests/lab/test_night_model.py
+++ b/tests/lab/test_night_model.py
@@ -14,6 +14,7 @@ from wowperf.lab.night_model import (
     NightRows,
     PooledFacts,
     PullFacts,
+    ToolFacts,
     build_night_page,
 )
 from wowperf.lab.wipe_calls import Suicide
@@ -60,23 +61,33 @@ def death_facts(
     took_ms, hits = speed or (None, None)
     return DeathFacts(
         fight_id=fight_id, order=order, at_ms=at_s * 1000, is_loss=is_loss, kind=kind,
-        player=player, ability=ability, ability_id=None if ability is None else ability_id,
+        player=player, server="Hyjal", ability=ability,
+        ability_id=None if ability is None else ability_id,
         max_hit_points=life, killing_hit=None if life is None else 400_000,
         window_damage=None if life is None else 800_000, took_ms=took_ms, hits=hits,
     )
 
 
-def pooled(
-    player: str, ability: str, *, group: str = "own", deaths: int = 1, **states: int
-) -> PooledFacts:
+def tool(
+    fight_id: int, order: int, ability: str, state: str, *, group: str = "own"
+) -> ToolFacts:
+    """The state of a tool of the player of the pull's death `order`, at that death."""
+    return ToolFacts(
+        fight_id=fight_id, order=order, group=group, ability_id=len(ability), ability=ability,
+        state=state,
+    )
+
+
+def pooled(player: str, ability: str, *, deaths: int = 1, **states: int) -> PooledFacts:
     counts = {"ready": 0, "held": 0, "faded": 0, "pressed": 0, "cooldown": 0,
               "unjudged": 0, "unseen": 0, **states}
-    return PooledFacts(group=group, player=player, ability=ability, deaths=deaths, **counts)
+    return PooledFacts(player=player, ability=ability, deaths=deaths, **counts)
 
 
 def night_rows(
     pulls: Sequence[PullFacts] = (),
     deaths: Sequence[DeathFacts] = (),
+    tools: Sequence[ToolFacts] = (),
     pooled_rows: Sequence[PooledFacts] = (),
     report_start_ms: int | None = NIGHT_MS,
     suicide: Suicide | None = None,
@@ -84,8 +95,8 @@ def night_rows(
 ) -> NightRows:
     return NightRows(
         report_code="abc123", boss="Ula'tek", difficulty=5, report_start_ms=report_start_ms,
-        pulls=tuple(pulls), deaths=tuple(deaths), pooled=tuple(pooled_rows), left_out=(),
-        suicide=suicide, lead_ms=lead_ms,
+        pulls=tuple(pulls), deaths=tuple(deaths), tools=tuple(tools),
+        pooled=tuple(pooled_rows), left_out=(), suicide=suicide, lead_ms=lead_ms,
     )
 
 
@@ -216,7 +227,7 @@ def test_tools_alike_in_every_key_come_in_the_order_of_their_ids(reverse: bool)
         pooled("Emberkin", "Ice Block", ability_id=ability_id, held=1) for ability_id in (5, 9)
     ]
     page = build_night_page(night_rows(pooled_rows=tools[::-1] if reverse else tools))
-    assert [row.ability_id for row in page.defensives] == [5, 9]
+    assert [row.ability_id for row in page.pooled] == [5, 9]
 
 
 def test_defensives_come_readiest_first_and_one_never_seen_is_left_out() -> None:
@@ -224,15 +235,36 @@ def test_defensives_come_readiest_first_and_one_never_seen_is_left_out() -> None
         pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=2),
         pooled("Stonewake", "Shield Wall", deaths=2, ready=2),
         pooled("Emberkin", "Mirror Image", deaths=3, unseen=3),
-        pooled("Emberkin", "healthstone", group="consumable", deaths=2, pressed=1, ready=1),
     ])
-    page = build_night_page(rows)
-    assert [(row.player, row.ability) for row in page.defensives] == [
+    assert [(row.player, row.ability) for row in build_night_page(rows).pooled] == [
         ("Stonewake", "Shield Wall"), ("Emberkin", "Ice Block")
     ]
-    assert [(row.player, row.ability) for row in page.consumables] == [
-        ("Emberkin", "healthstone")
+
+
+def test_a_press_that_may_not_have_covered_the_blow_and_one_not_judged_read_as_unknown() -> None:
+    assert pooled("Emberkin", "Ice Block", deaths=5, pressed=2, unjudged=1, held=2).unknown == 3
+
+
+def test_each_counted_death_is_read_with_the_tools_of_its_own_player() -> None:
+    rows = night_rows(
+        deaths=[death_facts(1, 1, 10), death_facts(1, 2, 20, player="Stonewake"),
+                death_facts(2, 1, 10)],
+        tools=[
+            tool(1, 1, "Ice Block", "ready"),
+            tool(1, 1, "healthstone", "pressed", group="consumable"),
+            tool(1, 2, "Shield Wall", "cooldown"),
+            tool(2, 1, "Ice Block", "held"),
+        ],
+    )
+    page = build_night_page(rows)
+
+    assert [(row.player, row.ready, row.active, row.used) for row in page.defensives.rows] == [
+        ("Emberkin", 1, 1, 0), ("Stonewake", 0, 0, 1)
+    ]
+    assert [(row.player, row.deaths, row.drunk) for row in page.consumables.rows] == [
+        ("Emberkin", 1, 1)
     ]
+    assert (page.consumables.deaths, page.consumables.unsaid) == (3, 2)
 
 
 def test_the_axis_ticks_every_minute_up_to_the_longest_pull() -> None:
````

Modify `tests/lab/test_night_page.py`:

````diff
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -8,7 +8,14 @@ from pathlib import Path
 from tests.lab.openings import night_html
 from tests.lab.page_rules import assert_self_contained
 from tests.lab.rows import CODE, ability, death, fight, player, put, state
-from tests.lab.test_night_model import a_night, death_facts, night_rows, pooled, pull_facts
+from tests.lab.test_night_model import (
+    a_night,
+    death_facts,
+    night_rows,
+    pooled,
+    pull_facts,
+    tool,
+)
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.lab.falls import LabKind, LossReason
 from wowperf.lab.night import bosses_in, read_night
@@ -37,10 +44,16 @@ def rich_rows() -> NightRows:
             *base.deaths,
             death_facts(4, 1, 20, LabKind.UNJUDGED, ability=None, life=None),
         ),
+        "tools": (
+            tool(1, 1, "Ice Block", "ready"),
+            tool(1, 2, "Ice Block", "unseen"),
+            tool(1, 3, "Ice Block", "cooldown"),
+            tool(1, 1, "healthstone", "pressed", group="consumable"),
+            tool(1, 2, "healthstone", "ready", group="consumable"),
+            tool(1, 3, "health potion", "ready", group="consumable"),
+        ),
         "pooled": (
-            pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=2),
-            pooled("Emberkin", "healthstone", group="consumable", deaths=2, pressed=1, ready=1),
-            pooled("Emberkin", "health potion", group="consumable", deaths=1, cooldown=1),
+            pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=1, unseen=1),
         ),
     })
 
@@ -263,12 +276,84 @@ def test_the_method_states_the_lines_the_code_applies() -> None:
     assert "4e mort" in text
 
 
+def rows_of(table: str) -> list[list[str]]:
+    """A table's body and foot, each row its cells' text."""
+    rows = re.findall(r"<tr>(.*?)</tr>", table[table.index("<tbody>"):], flags=re.S)
+    return [
+        [" ".join(re.sub(r"<[^>]+>", " ", cell).split())
+         for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S)]
+        for row in rows
+    ]
+
+
+def defensives(html: str) -> list[str]:
+    """The tables of « Défensifs à chaque mort »: the players', the detail, the consumables'."""
+    return html[html.index('id="defensifs"'):].split("</section>")[0].split("<table")[1:]
+
+
+def test_the_defensives_have_one_row_per_player_and_the_raid_s_total() -> None:
+    """Six counted deaths: the wipe's four, the short wipe's one and the kill's one. Emberkin's
+    fourth and the fourth pull's show no defensive at all."""
+    players, *_ = defensives(page_html())
+
+    assert re.findall(r'data-tip="tip-h-(\w+)"', players.split("</thead>")[0]) == [
+        "ready", "untouched", "which", "active", "used", "unknown"
+    ]
+    assert rows_of(players) == [
+        ["Emberkin", "5", "1", "1", "1× Ice Block 1× Ice Block", "0", "1", "2"],
+        ["Stonewake", "1", "0", "0", "", "0", "0", "1"],
+        ["Tout le raid", "6", "1", "1", "", "0", "1", "3"],
+    ]
+    assert '<span class="ch"><b>1×</b> Ice Block</span>' in players
+    assert '<span class="ch o"><b>1×</b> Ice Block</span>' in players
+
+
+def test_the_detail_by_defensive_is_folded_under_the_players_with_the_page_s_names() -> None:
+    html = page_html()
+    _, detail, _ = defensives(html)
+    folded = html[html.index("<details"):html.index("</details>")]
+
+    assert detail.split("</table>")[0] in folded
+    names = [
+        re.sub(r"<[^>]+>", "", name).strip()
+        for name in re.findall(r'<th class="num">(.*?)<span class="badge"', detail, flags=re.S)
+    ]
+    assert names == [
+        "Morts", "Prêt, pas utilisé", "Encore actif", "Terminé avant le coup", "En recharge",
+        "On ne sait pas", "Pas touché du pull",
+    ]
+    assert rows_of(detail) == [
+        ["Emberkin", "Ice Block", "3", "1", "0", "0", "1", "0", "1"]
+    ]
+
+
+def test_the_consumables_have_one_row_per_player_over_the_deaths_the_log_speaks_of() -> None:
+    html = page_html()
+    *_, consumables = defensives(html)
+
+    assert rows_of(consumables) == [
+        ["Emberkin", "3", "2", "1", "0", "1× potion de soins 1× pierre de soins"]
+    ]
+    assert "Sur 3 des 6 morts comptées, le journal ne dit rien" in flat(html)
+
+
+def test_a_night_where_the_log_shows_no_consumable_says_so_and_draws_no_table() -> None:
+    html = night_html(a_night())
+
+    assert len(defensives(html)) == 2
+    assert "Sur les 5 morts comptées, le journal ne dit rien" in flat(html)
+
+
+def flat(html: str) -> str:
+    return " ".join(visible_text(html).split())
+
+
 def test_the_method_judges_a_defensive_at_the_death_and_a_press_over_the_run_up() -> None:
     text = visible_text(page_html())
     assert "Chaque défensif est jugé à la mort." in text
     assert (
         f"Utilisé dans les {round(RUN_UP_SECONDS)} secondes qui la précèdent, "
-        "il est pressé, tenu ou estompé" in text
+        "il est encore actif au coup fatal, ou terminé avant" in text
     )
     assert "secondes avant la mort" not in text
     assert build_night_page(a_night()).run_up_seconds == round(RUN_UP_SECONDS)
@@ -298,7 +383,7 @@ def test_the_method_names_each_reason_a_death_is_unknown() -> None:
 def test_a_night_with_nothing_to_count_still_renders() -> None:
     html = empty_html()
     assert_self_contained(html)
-    assert "Aucune mort comptée." in html
+    assert html.count("Aucune mort comptée.") == 3
     assert "Aucun défensif vu à une mort comptée." in html
 
 
````

Modify `tests/lab/test_night_read.py`:

````diff
--- a/tests/lab/test_night_read.py
+++ b/tests/lab/test_night_read.py
@@ -97,6 +97,10 @@ def test_the_night_reads_our_pulls_of_the_boss_at_its_first_difficulty(con: Conn
     ]
     assert {(d.ability, d.ability_id) for d in rows.deaths} == {("Venom Bolt", 900)}
     assert [(p.player, p.ability, p.ready) for p in rows.pooled] == [("Emberkin", "Ice Block", 1)]
+    assert [t.model_dump() for t in rows.tools] == [
+        {"fight_id": 1, "order": 1, "group": "own", "ability_id": 45438, "ability": "Ice Block",
+         "state": "ready"}
+    ]
 
 
 def test_a_death_is_read_with_the_time_it_took_and_the_hits_that_took_it(
@@ -152,7 +156,27 @@ def test_two_tools_alike_in_every_key_keep_the_order_of_their_ids(
     page = build_night_page(rows)
 
     assert sorted(row.ability_id for row in rows.pooled if row.ability_id) == [45438, 414658]
-    assert [(row.held, row.pressed) for row in page.defensives] == [(1, 0), (0, 1)]
+    assert [(row.held, row.pressed) for row in page.pooled] == [(1, 0), (0, 1)]
+
+
+def test_the_tools_read_are_the_player_s_own_and_their_consumables_up_to_the_loss(
+    con: Connection,
+) -> None:
+    """A teammate's external is no defensive of theirs, and a death after the loss counts
+    nowhere."""
+    a_night(con)
+    put(
+        con, "death_defensives",
+        state(1, 11, 30_000, "healthstone", "pressed", grp="consumable"),
+        state(1, 11, 30_000, "Blessing of Sacrifice", "ready", grp="external", owner_id=12),
+        state(1, 11, 70_000, "Ice Block", "cooldown", ability_id=45438),
+    )
+    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))
+
+    assert [(t.order, t.group, t.ability) for t in rows.tools] == [
+        (1, "consumable", "healthstone"), (1, "own", "Ice Block")
+    ]
+    assert [p.ability for p in rows.pooled] == ["Ice Block"]
 
 
 def test_no_name_from_another_guild_is_read(con: Connection) -> None:
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_death_tools.py \
  tests/lab/test_night_model.py \
  tests/lab/test_night_page.py \
  tests/lab/test_night_read.py
```

Expected, as observed file by file:

- `tests/lab/test_death_tools.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.death_tools'`
- `tests/lab/test_night_model.py`: does not import, `ImportError: cannot import name 'ToolFacts' from 'wowperf.lab.night_model'`
- `tests/lab/test_night_page.py`: does not import, `ImportError: cannot import name 'ToolFacts' from 'wowperf.lab.night_model'`
- `tests/lab/test_night_read.py`: 4 failed, 11 passed, first with `AttributeError: 'NightRows' object has no attribute 'tools'`. Failing: `test_the_night_reads_our_pulls_of_the_boss_at_its_first_difficulty`, `test_the_tools_read_are_the_player_s_own_and_their_consumables_up_to_the_loss`, `test_two_tools_alike_in_every_key_keep_the_order_of_their_ids`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/death_tools.py`:

````python
# ABOUTME: What each player still had at their counted deaths: every death in one column, once.
# ABOUTME: Pure: the states the log gives in, one row per player out, defensives then consumables.

from collections import Counter
from collections.abc import Iterable, Sequence
from enum import StrEnum

from wowperf.domain.analysis.recap import COOLDOWN, FADED, HELD, PRESSED, READY, UNSEEN
from wowperf.domain.base import Frozen

_Player = tuple[str, str | None]
_ToolKey = tuple[int | None, str]


class Tool(Frozen):
    """One defensive or consumable of the dying player, and its state at the death."""

    ability_id: int | None
    ability: str
    state: str

    @property
    def key(self) -> _ToolKey:
        """A consumable is a category and has no id: its name tells it apart."""
        return (self.ability_id, self.ability)


class DeathTools(Frozen):
    """One counted death, with what the log says of the player's own tools at it."""

    player: str
    server: str | None
    tools: tuple[Tool, ...]


class NamedTool(Frozen):
    """A tool a row names, with how many of the row's deaths it concerns."""

    ability: str
    deaths: int
    untouched: bool


class DefensiveRow(Frozen):
    """Counted deaths, each in one column. `named` are the defensives that put a death in one
    of the first two."""

    player: str
    deaths: int
    ready: int
    untouched: int
    active: int
    used: int
    unknown: int
    named: tuple[NamedTool, ...]


class DefensiveTable(Frozen):
    rows: tuple[DefensiveRow, ...]
    total: DefensiveRow


class ConsumableRow(Frozen):
    """The deaths at which the log says something of the player's consumables, each in one
    column. `named` are those that were ready."""

    player: str
    deaths: int
    ready: int
    drunk: int
    cooldown: int
    named: tuple[NamedTool, ...]


class ConsumableTable(Frozen):
    """`deaths` are the night's counted deaths, and `unsaid` those the log says nothing of."""

    rows: tuple[ConsumableRow, ...]
    deaths: int
    unsaid: int


class _Column(StrEnum):
    READY = "ready"
    UNTOUCHED = "untouched"
    ACTIVE = "active"
    USED = "used"
    UNKNOWN = "unknown"


def _by_player(deaths: Iterable[DeathTools]) -> dict[_Player, list[DeathTools]]:
    found: dict[_Player, list[DeathTools]] = {}
    for death in deaths:
        found.setdefault((death.player, death.server), []).append(death)
    return found


def _defensive_column(tools: Sequence[Tool]) -> tuple[_Column, tuple[Tool, ...]]:
    """The first column that fits, from the left, with the tools that put the death there.
    `tools` are those the player used at some death of the night: one of them never pressed in
    this pull was probably available, though a talent can change between two pulls."""
    ready = tuple(tool for tool in tools if tool.state == READY)
    if ready:
        return _Column.READY, ready
    untouched = tuple(tool for tool in tools if tool.state == UNSEEN)
    if untouched:
        return _Column.UNTOUCHED, untouched
    states = {tool.state for tool in tools}
    if HELD in states:
        return _Column.ACTIVE, ()
    if states and states <= {FADED, COOLDOWN}:
        return _Column.USED, ()
    return _Column.UNKNOWN, ()


def _named(tools: Iterable[Tool], untouched: bool) -> tuple[NamedTool, ...]:
    """The tools, the one of the most deaths first."""
    counts = Counter(tool.key for tool in tools)
    return tuple(
        NamedTool(ability=ability, deaths=deaths, untouched=untouched)
        for (_, ability), deaths in sorted(
            counts.items(), key=lambda pair: (-pair[1], pair[0][1], pair[0][0] or 0)
        )
    )


def _defensive_row(player: str, deaths: Sequence[DeathTools]) -> DefensiveRow:
    used = {tool.key for death in deaths for tool in death.tools if tool.state != UNSEEN}
    placed = [
        _defensive_column([tool for tool in death.tools if tool.key in used]) for death in deaths
    ]
    columns = Counter(column for column, _ in placed)
    named = {
        wanted: [tool for column, tools in placed if column is wanted for tool in tools]
        for wanted in (_Column.READY, _Column.UNTOUCHED)
    }
    return DefensiveRow(
        player=player, deaths=len(deaths),
        ready=columns[_Column.READY], untouched=columns[_Column.UNTOUCHED],
        active=columns[_Column.ACTIVE], used=columns[_Column.USED],
        unknown=columns[_Column.UNKNOWN],
        named=(
            *_named(named[_Column.READY], untouched=False),
            *_named(named[_Column.UNTOUCHED], untouched=True),
        ),
    )


def defensive_table(deaths: Sequence[DeathTools]) -> DefensiveTable:
    """One row per player who died, the most deaths with a defensive ready first. `deaths` hold
    the players' own defensives."""
    rows = sorted(
        (
            (_defensive_row(name, found), server or "")
            for (name, server), found in _by_player(deaths).items()
        ),
        key=lambda pair: (
            -pair[0].ready, -pair[0].untouched, -pair[0].deaths, pair[0].player, pair[1]
        ),
    )
    kept = tuple(row for row, _ in rows)
    return DefensiveTable(
        rows=kept,
        total=DefensiveRow(
            player="", deaths=len(deaths),
            ready=sum(row.ready for row in kept), untouched=sum(row.untouched for row in kept),
            active=sum(row.active for row in kept), used=sum(row.used for row in kept),
            unknown=sum(row.unknown for row in kept), named=(),
        ),
    )


def _consumable_row(player: str, deaths: Sequence[DeathTools]) -> ConsumableRow:
    columns = Counter(
        next(
            state for state in (READY, PRESSED, COOLDOWN)
            if state in {tool.state for tool in death.tools}
        )
        for death in deaths
    )
    return ConsumableRow(
        player=player, deaths=len(deaths), ready=columns[READY], drunk=columns[PRESSED],
        cooldown=columns[COOLDOWN],
        named=_named(
            (tool for death in deaths for tool in death.tools if tool.state == READY),
            untouched=False,
        ),
    )


def consumable_table(deaths: Sequence[DeathTools]) -> ConsumableTable:
    """One row per player, over the deaths at which one of their consumables was ready, drunk or
    on cooldown. The log shows a consumable only when it is drunk, so at the others it says
    nothing: not that one was left. `deaths` hold the players' own consumables."""
    said = [
        death for death in deaths
        if any(tool.state in (READY, PRESSED, COOLDOWN) for tool in death.tools)
    ]
    rows = sorted(
        (
            (_consumable_row(name, found), server or "")
            for (name, server), found in _by_player(said).items()
        ),
        key=lambda pair: (-pair[0].ready, -pair[0].deaths, pair[0].player, pair[1]),
    )
    return ConsumableTable(
        rows=tuple(row for row, _ in rows), deaths=len(deaths), unsaid=len(deaths) - len(said)
    )
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -16,6 +16,7 @@ from wowperf.lab.night_model import (
     NightRows,
     PooledFacts,
     PullFacts,
+    ToolFacts,
     build_night_page,
     key_figures,
 )
@@ -94,7 +95,7 @@ def _read_deaths(con: Connection, scope: Sequence[object]) -> tuple[DeathFacts,
     rows = records(
         con,
         'SELECT fight_id, death_order AS "order", at_ms, is_loss, kind, name AS player, '
-        "ability_name AS ability, killing_ability_id AS ability_id, max_hit_points, "
+        "server, ability_name AS ability, killing_ability_id AS ability_id, max_hit_points, "
         "killing_hit, window_damage, took_ms, hits "
         f"FROM death_detail WHERE {OURS} AND before_loss ORDER BY fight_id, death_order",
         scope,
@@ -129,12 +130,20 @@ def read_night(
     difficulty, report_start_ms, suicide, lead_ms = int(first[0]), first[1], first[2], first[3]
     scope = [report_code, boss.encounter_id, difficulty]
 
+    tools = records(
+        con,
+        'SELECT fight_id, death_order AS "order", t.grp AS "group", t.ability_id, '
+        "t.name AS ability, t.state FROM death_detail d "
+        "JOIN death_defensives t USING (report_code, fight_id, actor_id, ts) "
+        f"WHERE {OURS} AND before_loss AND t.grp IN ('own', 'consumable') "
+        "ORDER BY fight_id, death_order, t.grp, t.name, t.ability_id",
+        scope,
+    )
     pooled = records(
         con,
-        'SELECT grp AS "group", name AS player, ability_name AS ability, ability_id, deaths, '
-        "ready, held, "
-        f"faded, pressed, cooldown, unjudged, unseen FROM pooled_defensives WHERE {OURS} "
-        "AND grp IN ('own', 'consumable')",
+        "SELECT name AS player, ability_name AS ability, ability_id, deaths, ready, held, faded, "
+        f"pressed, cooldown, unjudged, unseen FROM pooled_defensives WHERE {OURS} "
+        "AND grp = 'own'",
         scope,
     )
     left_out = records(
@@ -148,6 +157,7 @@ def read_night(
         report_start_ms=report_start_ms,
         pulls=_read_pulls(con, scope),
         deaths=_read_deaths(con, scope),
+        tools=tuple(ToolFacts(**row) for row in tools),
         pooled=tuple(PooledFacts(**row) for row in pooled),
         left_out=tuple(int(row["fight_id"]) for row in left_out),
         suicide=suicide, lead_ms=lead_ms,
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -18,6 +18,14 @@ from wowperf.lab.death_classes import (
     death_class,
     death_speed,
 )
+from wowperf.lab.death_tools import (
+    ConsumableTable,
+    DeathTools,
+    DefensiveTable,
+    Tool,
+    consumable_table,
+    defensive_table,
+)
 from wowperf.lab.falls import (
     CASCADE_HALF_WINDOW_MS,
     CASCADE_ROSTER_SHARE,
@@ -56,6 +64,7 @@ class DeathFacts(Frozen):
     is_loss: bool
     kind: LabKind
     player: str
+    server: str | None
     ability: str | None
     ability_id: int | None
     max_hit_points: int | None
@@ -69,10 +78,21 @@ class DeathFacts(Frozen):
         return death_class(self.kind, self.took_ms)
 
 
-class PooledFacts(Frozen):
-    """One player's defensive or consumable, its states pooled over the night's deaths."""
+class ToolFacts(Frozen):
+    """The state, at one counted death, of one of the player's own defensives, `group` "own",
+    or of one of their consumables, `group` "consumable"."""
 
+    fight_id: int
+    order: int
     group: str
+    ability_id: int | None
+    ability: str
+    state: str
+
+
+class PooledFacts(Frozen):
+    """One player's defensive, its states pooled over the night's deaths."""
+
     player: str
     ability: str
     ability_id: int | None = None
@@ -85,6 +105,11 @@ class PooledFacts(Frozen):
     unjudged: int
     unseen: int
 
+    @property
+    def unknown(self) -> int:
+        """Pressed, or not judged: either way the log does not say if it covered the blow."""
+        return self.pressed + self.unjudged
+
 
 class NightRows(Frozen):
     """Everything the page reads for one boss on one night, our side only.
@@ -102,6 +127,7 @@ class NightRows(Frozen):
     report_start_ms: int | None
     pulls: tuple[PullFacts, ...]
     deaths: tuple[DeathFacts, ...]
+    tools: tuple[ToolFacts, ...]
     pooled: tuple[PooledFacts, ...]
     left_out: tuple[int, ...]
     suicide: Suicide | None
@@ -176,8 +202,9 @@ class NightPage(Frozen):
     figures: KeyFigures
     classes: tuple[ClassCount, ...]
     killers: tuple[KillerRow, ...]
-    defensives: tuple[PooledFacts, ...]
-    consumables: tuple[PooledFacts, ...]
+    defensives: DefensiveTable
+    pooled: tuple[PooledFacts, ...]
+    consumables: ConsumableTable
     ticks: tuple[Tick, ...]
     call_deaths: int
     one_hit_percent: int
@@ -275,13 +302,30 @@ def _killer_rows(deaths: Sequence[DeathFacts]) -> tuple[KillerRow, ...]:
     )
 
 
-def _pooled(pooled: Sequence[PooledFacts], group: str) -> tuple[PooledFacts, ...]:
-    """One group's rows, readiest first. A tool never seen at any of its deaths is left out:
+def _with_tools(rows: NightRows, group: str) -> tuple[DeathTools, ...]:
+    """Each counted death with its player's tools of `group` at it, none where the log says
+    nothing."""
+    tools: dict[tuple[int, int], list[Tool]] = {}
+    for tool in rows.tools:
+        if tool.group == group:
+            tools.setdefault((tool.fight_id, tool.order), []).append(
+                Tool(ability_id=tool.ability_id, ability=tool.ability, state=tool.state)
+            )
+    return tuple(
+        DeathTools(
+            player=death.player, server=death.server,
+            tools=tuple(tools.get((death.fight_id, death.order), ())),
+        )
+        for death in rows.deaths
+    )
+
+
+def _pooled(pooled: Sequence[PooledFacts]) -> tuple[PooledFacts, ...]:
+    """The night's defensives, readiest first. One never seen at any of its deaths is left out:
     a talent not taken looks exactly like a button never pressed."""
-    rows = [row for row in pooled if row.group == group and row.unseen < row.deaths]
     return tuple(
         sorted(
-            rows,
+            (row for row in pooled if row.unseen < row.deaths),
             key=lambda row: (
                 -row.ready, -row.deaths, row.player, row.ability, _id_key(row.ability_id)
             ),
@@ -356,8 +400,9 @@ def build_night_page(rows: NightRows) -> NightPage:
             reads_falls=rows.suicide is Suicide.FALL,
         ),
         killers=_killer_rows(rows.deaths),
-        defensives=_pooled(rows.pooled, "own"),
-        consumables=_pooled(rows.pooled, "consumable"),
+        defensives=defensive_table(_with_tools(rows, "own")),
+        pooled=_pooled(rows.pooled),
+        consumables=consumable_table(_with_tools(rows, "consumable")),
         ticks=ticks(axis_ms),
         call_deaths=WIPE_CALL_DEATHS,
         one_hit_percent=round(100 * ONE_HIT_SHARE),
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -18,6 +18,7 @@
 {% macro ordinal(n) %}{{ "1re" if n == 1 else n ~ "e" }}{% endmacro %}
 {% macro difficulty(n) %}{% if n == 3 %}Normal{% elif n == 4 %}Héroïque{% elif n == 5 %}Mythique{% else %}difficulté {{ n }}{% endif %}{% endmacro %}
 {% macro consumable_label(name) %}{% if name == "health potion" %}potion de soins{% elif name == "healthstone" %}pierre de soins{% else %}{{ name }}{% endif %}{% endmacro %}
+{% macro named_tools(named) %}{% for tool in named %}<span class="ch{% if tool.untouched %} o{% endif %}"><b>{{ tool.deaths }}×</b> {{ consumable_label(tool.ability) }}</span>{% if not loop.last %} {% endif %}{% endfor %}{% endmacro %}
 {% macro figure(value, label, confidence, note="", past="") %}<div class="fig1"><b>{{ value }}</b><span>{{ label }} {{ badge(confidence) }}</span>{% if note %}<small>{{ note }}</small>{% endif %}{{ past }}</div>{% endmacro %}
 {% macro spread_figure(spread, label, confidence, empty, past="") %}{% if spread %}<div class="fig1"><b>{{ spread.median }}</b><span>{{ label }}, médiane {{ badge(confidence) }}</span><small>{% if spread.count == 1 %}sur un seul pull{% else %}de {{ spread.low }} à {{ spread.high }}, sur {{ spread.count }} pulls{% endif %}</small>{{ past }}</div>{% else %}<div class="fig1"><b>—</b><span>{{ label }} {{ badge(confidence) }}</span><small>{{ empty }}</small>{{ past }}</div>{% endif %}{% endmacro %}
 {% macro tip(id) %}<div class="tipc" id="{{ id }}" role="tooltip" hidden>{{ caller() }}</div>{% endmacro %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -77,32 +77,55 @@
 <section class="band" id="defensifs">
 <div class="wrap">
 <h2>Défensifs à chaque mort</h2>
-<p class="note">À chaque mort comptée, l'état de chaque défensif du joueur au coup fatal, cumulé sur la soirée, le plus souvent prêt en tête. Un défensif jamais vu à aucune de ses morts est omis : un talent non pris ressemble à un bouton jamais pressé.</p>
+<p class="note">Chaque mort comptée est rangée une seule fois, dans la première colonne qui lui convient en partant de la gauche. En pointillés : les défensifs pas touchés du pull. Un défensif jamais utilisé à aucune des morts du joueur est omis : un talent non pris ressemble à un bouton jamais pressé.</p>
+{% macro tool_counts(row) %}<td class="num" data-l="Morts">{{ row.deaths }}</td><td class="num" data-l="Défensif prêt, pas utilisé">{{ kit.value(row.ready) }}</td><td class="num" data-l="Défensif pas touché du pull">{{ kit.value(row.untouched) }}</td><td data-l="Lesquels">{{ kit.named_tools(row.named) }}</td><td class="num" data-l="Défensif actif">{{ kit.value(row.active) }}</td><td class="num" data-l="Tous déjà utilisés">{{ kit.value(row.used) }}</td><td class="num" data-l="On ne sait pas">{{ kit.value(row.unknown) }}</td>{% endmacro %}
 <div class="card scroll">
 <table class="stack">
-<thead><tr><th>Joueur</th><th>Défensif</th><th class="num">Morts {{ kit.badge("derived") }}</th><th class="num">Prêt {{ kit.badge("inferred") }}</th><th class="num">Tenu {{ kit.badge("derived") }}</th><th class="num">Estompé {{ kit.badge("derived") }}</th><th class="num">Pressé {{ kit.badge("measured") }}</th><th class="num">En recharge {{ kit.badge("inferred") }}</th><th class="num">Non jugé {{ kit.badge("derived") }}</th><th class="num">Jamais vu {{ kit.badge("measured") }}</th></tr></thead>
+<thead><tr><th>Joueur</th><th class="num">Morts {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Défensif prêt, pas utilisé", "tip-h-ready") }} {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("Défensif pas touché du pull", "tip-h-untouched") }} {{ kit.badge("inferred") }}</th><th>{{ kit.ask("Lesquels", "tip-h-which") }} {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("Défensif actif", "tip-h-active") }} {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("Tous déjà utilisés", "tip-h-used") }} {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("On ne sait pas", "tip-h-unknown") }} {{ kit.badge("inferred") }}</th></tr></thead>
 <tbody>
-{% for row in page.defensives %}
-<tr><td data-l="Joueur">{{ row.player }}</td><td data-l="Défensif">{{ row.ability }}</td><td class="num" data-l="Morts">{{ row.deaths }}</td><td class="num" data-l="Prêt">{{ row.ready }}</td><td class="num" data-l="Tenu">{{ row.held }}</td><td class="num" data-l="Estompé">{{ row.faded }}</td><td class="num" data-l="Pressé">{{ row.pressed }}</td><td class="num" data-l="En recharge">{{ row.cooldown }}</td><td class="num" data-l="Non jugé">{{ row.unjudged }}</td><td class="num" data-l="Jamais vu">{{ row.unseen }}</td></tr>
+{% for row in page.defensives.rows %}
+<tr><td data-l="Joueur">{{ row.player }}</td>{{ tool_counts(row) }}</tr>
 {% else %}
-<tr><td colspan="10">Aucun défensif vu à une mort comptée.</td></tr>
+<tr><td colspan="8">Aucune mort comptée.</td></tr>
+{% endfor %}
+</tbody>
+{% if page.defensives.rows %}
+<tfoot><tr><td data-l="Joueur">Tout le raid</td>{{ tool_counts(page.defensives.total) }}</tr></tfoot>
+{% endif %}
+</table>
+<details><summary>Le détail, défensif par défensif</summary>
+<p class="note">À chaque mort comptée, l'état de chaque défensif du joueur, cumulé sur la soirée, le plus souvent prêt en tête.</p>
+<table class="stack">
+<thead><tr><th>Joueur</th><th>Défensif</th><th class="num">Morts {{ kit.badge("derived") }}</th><th class="num">Prêt, pas utilisé {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("Encore actif", "tip-h-held") }} {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Terminé avant le coup", "tip-h-faded") }} {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("En recharge", "tip-h-cooldown") }} {{ kit.badge("inferred") }}</th><th class="num">{{ kit.ask("On ne sait pas", "tip-h-unsure") }} {{ kit.badge("derived") }}</th><th class="num">Pas touché du pull {{ kit.badge("measured") }}</th></tr></thead>
+<tbody>
+{% for row in page.pooled %}
+<tr><td data-l="Joueur">{{ row.player }}</td><td data-l="Défensif">{{ row.ability }}</td><td class="num" data-l="Morts">{{ row.deaths }}</td><td class="num" data-l="Prêt, pas utilisé">{{ kit.value(row.ready) }}</td><td class="num" data-l="Encore actif">{{ kit.value(row.held) }}</td><td class="num" data-l="Terminé avant le coup">{{ kit.value(row.faded) }}</td><td class="num" data-l="En recharge">{{ kit.value(row.cooldown) }}</td><td class="num" data-l="On ne sait pas">{{ kit.value(row.unknown) }}</td><td class="num" data-l="Pas touché du pull">{{ kit.value(row.unseen) }}</td></tr>
+{% else %}
+<tr><td colspan="9">Aucun défensif vu à une mort comptée.</td></tr>
 {% endfor %}
 </tbody>
 </table>
+</details>
 </div>
 <h3>Consommables de survie</h3>
+{% set drinks = page.consumables %}
+{% if drinks.rows %}
 <div class="card scroll">
 <table class="stack">
-<thead><tr><th>Joueur</th><th>Consommable</th><th class="num">Morts {{ kit.badge("derived") }}</th><th class="num">Prêt {{ kit.badge("inferred") }}</th><th class="num">Bu {{ kit.badge("measured") }}</th><th class="num">En recharge {{ kit.badge("inferred") }}</th><th class="num">Non jugé {{ kit.badge("derived") }}</th></tr></thead>
+<thead><tr><th>Joueur</th><th class="num">{{ kit.ask("Morts jugées", "tip-h-judged") }} {{ kit.badge("derived") }}</th><th class="num">Prêt, pas bu {{ kit.badge("inferred") }}</th><th class="num">Bu juste avant {{ kit.badge("inferred") }}</th><th class="num">En recharge {{ kit.badge("inferred") }}</th><th>Lesquels étaient prêts {{ kit.badge("inferred") }}</th></tr></thead>
 <tbody>
-{% for row in page.consumables %}
-<tr><td data-l="Joueur">{{ row.player }}</td><td data-l="Consommable">{{ kit.consumable_label(row.ability) }}</td><td class="num" data-l="Morts">{{ row.deaths }}</td><td class="num" data-l="Prêt">{{ row.ready }}</td><td class="num" data-l="Bu">{{ row.pressed }}</td><td class="num" data-l="En recharge">{{ row.cooldown }}</td><td class="num" data-l="Non jugé">{{ row.unjudged }}</td></tr>
-{% else %}
-<tr><td colspan="7">Aucun consommable jugé à une mort comptée.</td></tr>
+{% for row in drinks.rows %}
+<tr><td data-l="Joueur">{{ row.player }}</td><td class="num" data-l="Morts jugées">{{ row.deaths }}</td><td class="num" data-l="Prêt, pas bu">{{ kit.value(row.ready) }}</td><td class="num" data-l="Bu juste avant">{{ kit.value(row.drunk) }}</td><td class="num" data-l="En recharge">{{ kit.value(row.cooldown) }}</td><td data-l="Lesquels étaient prêts">{{ kit.named_tools(row.named) }}</td></tr>
 {% endfor %}
 </tbody>
 </table>
 </div>
+{% endif %}
+{% if not drinks.deaths %}
+<p class="note">Aucune mort comptée.</p>
+{% elif drinks.unsaid %}
+<p class="note">Sur {% if drinks.rows %}{{ drinks.unsaid }} des {{ drinks.deaths }}{% else %}les {{ drinks.deaths }}{% endif %} morts comptées, le journal ne dit rien : il ne montre une potion ou une pierre de soins que quand elle est bue, et un joueur qui n'en a pas bu du pull n'en avait peut-être pas.</p>
+{% endif %}
 </div>
 </section>
 {% set page_template = "/night_section.html.j2" %}
@@ -123,7 +146,7 @@
 {% if page.suicide == "fall" %}
 <li><b>Appel du wipe.</b> Une chute est dans une cascade quand au moins {{ page.cascade_percent }} % du roster du pull, arrondi au-dessus, meurt dans les {{ page.cascade_seconds }} secondes avant ou après elle, elle comprise. L'appel est la première des chutes qui sont dans une cascade, ou qui précèdent de {{ page.call_lead }} secondes au plus la première chute d'une cascade : certains sautent quelques secondes avant les autres. Sur ce boss, un pull est perdu à l'appel quand il vient au plus tard à la {{ kit.ordinal(page.call_deaths) }} mort, et la chute qui le date ne compte pas. Un kill n'a pas d'appel.</li>
 {% endif %}
-<li><b>Défensifs.</b> Chaque défensif est jugé à la mort. Utilisé dans les {{ page.run_up_seconds }} secondes qui la précèdent, il est pressé, tenu ou estompé ; sinon il est prêt, ou en recharge s'il avait servi trop récemment pour être revenu. Prêt et en recharge supposent les temps de recharge de la liste du projet, sans réduction de talent. Tenu : pressé et encore actif au coup fatal. Estompé : pressé, mais fini avant. Pressé : sans qu'on puisse le dire. Non jugé : la recharge remonte avant le début du pull, où un usage aurait pu la vider. Un consommable n'est jugé que si sa recharge tient entière dans le pull.</li>
+<li><b>Défensifs.</b> Chaque défensif est jugé à la mort. Utilisé dans les {{ page.run_up_seconds }} secondes qui la précèdent, il est encore actif au coup fatal, ou terminé avant ; sinon il est prêt, ou en recharge s'il avait servi trop récemment pour être revenu. Prêt et en recharge supposent les temps de recharge de la liste du projet, sans réduction de talent. Pas touché du pull : le joueur s'en sert à une autre de ses morts de la soirée, donc il l'avait sans doute, mais un talent peut changer d'un pull à l'autre. On ne sait pas : pressé sans que le journal dise s'il tenait encore, ou une recharge qui remonte avant le début du pull, où un usage aurait pu la vider. Un consommable n'est jugé que s'il a été bu dans le pull, et si sa recharge y tient entière.</li>
 <li><b>Chiffres.</b> Une médiane et sa plage, sur les pulls du boss à la difficulté de son premier pull. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas. Exploratoire : requête écrite en séance, non testée.</li>
 {% for section in page.mechanics if section.view is not none %}
 {% include section.name ~ "/night_method.html.j2" %}
@@ -138,6 +161,19 @@
 {% call kit.tip("tip-h-counted") %}Les morts jusqu'à la perte du pull, elle comprise quand c'est une mort. Celles d'après, quand le raid saute, ne comptent pas.{% endcall %}
 {% call kit.tip("tip-h-lost") %}{% if page.suicide == "fall" %}L'appel du wipe ou la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, le premier des deux.{% else %}La {{ kit.ordinal(page.call_deaths) }} mort d'un joueur.{% endif %} Un wipe qui n'y arrive pas n'a pas d'heure.{% endcall %}
 {% call kit.tip("tip-h-how") %}Un coup qui tue seul : ce qu'il prend d'une vie. Sinon, les coups qui ont pris les derniers {{ page.window_percent }} % de la vie, et le temps qu'ils ont mis.{% endcall %}
+{% call kit.tip("tip-h-ready") %}Au moins un défensif était prêt à cette mort, et n'a pas été pressé. Suppose les temps de recharge de base.{% endcall %}
+{% call kit.tip("tip-h-untouched") %}Aucun n'était prêt pour sûr, mais le joueur n'a pas touché un défensif de tout le pull, alors qu'il s'en sert dans un autre pull de la soirée. Il était sans doute disponible, sauf talent changé entre les deux.{% endcall %}
+{% call kit.tip("tip-h-which") %}Les défensifs des deux premières colonnes, et à combien de ces morts. En pointillés : pas touché du pull.{% endcall %}
+{% call kit.tip("tip-h-active") %}Un défensif était pressé et encore actif au coup fatal : ça n'a pas suffi.{% endcall %}
+{% call kit.tip("tip-h-used") %}Tout ce qu'il avait venait de servir : en recharge, ou terminé avant le coup.{% endcall %}
+{% call kit.tip("tip-h-unknown") %}Le journal ne montre aucun de ses défensifs, ou ne permet pas de juger l'un d'eux.{% endcall %}
+{% call kit.tip("tip-h-held") %}Pressé avant la mort, et encore actif au coup fatal.{% endcall %}
+{% call kit.tip("tip-h-faded") %}Pressé dans les {{ page.run_up_seconds }} secondes qui précèdent la mort, mais terminé au coup fatal.{% endcall %}
+{% call kit.tip("tip-h-cooldown") %}Utilisé plus tôt, et pas encore revenu. Suppose les temps de recharge de base.{% endcall %}
+{% call kit.tip("tip-h-unsure") %}Pressé sans que le journal dise s'il tenait encore au coup fatal, ou une recharge qui remonte avant le début du pull.{% endcall %}
+{% if page.consumables.rows %}
+{% call kit.tip("tip-h-judged") %}Ses morts dans un pull où le journal le montre buvant une potion ou une pierre de soins.{% endcall %}
+{% endif %}
 {{ kit.class_tips(page.classes | map(attribute="death_class")) }}
 {% for pull in page.pulls %}
 {% call kit.tip(pull.tip_id) %}<b>Pull {{ pull.attempt }}</b> · {{ pull.duration }} · {% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}{% if pull.lost_clock %}<br>{% if pull.loss_reason == "wipe_call" %}Wipe appelé à{% else %}Perdu à{% endif %} {{ pull.lost_clock }}{% endif %}{% for mark in pull.marks %}<br>{{ mark.clock }} {{ mark.player }} : {{ kit.ability_label(mark.ability, mark.death_class) }} ({{ kit.class_label(mark.death_class) | lower }}){% else %}<br>Aucune mort comptée{% endfor %}{% endcall %}
````

Modify `src/wowperf/lab/pages/theme.css`:

````diff
--- a/src/wowperf/lab/pages/theme.css
+++ b/src/wowperf/lab/pages/theme.css
@@ -72,6 +72,9 @@ h3+.kr{border-top:0}
 .sg{min-width:18px;border-radius:4px;color:#0d1117;font-size:12px;font-weight:700;line-height:22px;text-align:center}
 .sg.k-scripted,.sg.k-unjudged{color:light-dark(#fff,#0d1117)}
 .sg.k-one_to_three{color:light-dark(#0d1117,#fff)}
+.ch{display:inline-block;border:1px solid var(--rule);border-radius:6px;padding:1px 8px;margin:2px 2px 2px 0;font-size:13px;white-space:nowrap}
+.ch.o{border-style:dashed;color:var(--ink2)}
+tfoot{border-top:2px solid var(--ink2);font-weight:700}
 .meth li{margin-bottom:8px}
 .tipc{position:fixed;left:0;top:0;pointer-events:none;z-index:9;background:var(--ink);color:var(--bg);font-size:13px;line-height:1.4;padding:8px 10px;border-radius:8px;max-width:300px}
 .tipc[hidden]{display:none}
````

- [ ] **Step 4: Run the check**

The commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,408 passed over the pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/death_tools.py \
  src/wowperf/lab/night.py \
  src/wowperf/lab/night_model.py \
  src/wowperf/lab/pages/kit.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/theme.css \
  tests/lab/test_death_tools.py \
  tests/lab/test_night_model.py \
  tests/lab/test_night_page.py \
  tests/lab/test_night_read.py
```

Commit message:

```
Give each player one row for what they still had at a death

Forty-one rows of zeros hid the one figure the raid acts on: how many
deaths came with a defensive ready. Each death now counts once, in the
first column that fits, and the detail stays folded under the table.
```

### Task 6: The boss file's sentences

What a spell does is in no log. The boss's file says it, in a table the base reads as it reads
`[wipe_call]`: one French sentence per spell and per monster, without a figure, and the day the owner last
reviewed them. Every rule is refused with the file and the entry named. No page reads it yet.

**Files:**
- Create: `src/wowperf/lab/glossary.py`
- Modify: `src/wowperf/lab/boss_rules.py`, `src/wowperf/lab/figures.py`, `src/wowperf/lab/notes.py`
- Test: `tests/lab/test_boss_rules.py`, `tests/lab/test_figures.py`, `tests/lab/test_glossary.py`

**Interfaces:**
- Consumes: `BossDataError`, `require` and `check_verified` of `lab/boss_data.py`.
- Produces:
  - `lab/glossary.py`: `Glossary(reviewed: str | None, spells: dict[int, str], npcs: dict[int, str])`,
      `.spell(ability_id) -> str | None`, `.mob(game_id) -> str | None`, `NO_GLOSSARY`, `MELEE = 1`,
      `MELEE_SENTENCE`, `glossary(where: str, table: dict[str, Any]) -> Glossary`
  - `BossRules(wipe_calls, glossaries, readings)`, `BossRules.glossary_for(encounter_id) -> Glossary`,
      `boss_rules.GLOSSARY`, `boss_rules.OWN_TABLES`
  - `figures.states_a_figure(prose: str) -> bool` and `figures.PHASE_NAME`, which `notes.py` now uses

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_boss_rules.py`:

````diff
--- a/tests/lab/test_boss_rules.py
+++ b/tests/lab/test_boss_rules.py
@@ -8,6 +8,7 @@ import pytest
 from tests.lab.boss_files import BROKEN_EGGS, boss_files, use_boss_files
 from wowperf.lab.boss_data import BossDataError
 from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
+from wowperf.lab.glossary import NO_GLOSSARY
 from wowperf.lab.judge import load_catalogue
 from wowperf.lab.mechanics.eggs.mechanic import EGGS
 from wowperf.lab.mechanics.eggs.rules import EggRule
@@ -31,11 +32,23 @@ def test_a_mechanic_reads_no_difficulty_its_table_does_not_list() -> None:
     assert load_boss_rules().readings_for(3492, 4) == ()
 
 
-def test_a_boss_without_a_file_has_no_wipe_call_and_no_mechanic() -> None:
+def test_a_file_s_glossary_is_read_beside_its_other_tables(tmp_path: Path) -> None:
+    text = 'encounter_id = 11\n\n[glossary]\nverified = "2026-12-23"\n\n[glossary.spells]\n'
+    rules = load_boss_rules(
+        boss_files(tmp_path / "bosses", one=text + '900 = "Un jet de venin."\n')
+    )
+
+    assert rules.glossary_for(11).spell(900) == "Un jet de venin."
+    assert rules.wipe_call_for(11) is None
+
+
+def test_a_boss_without_a_file_has_no_wipe_call_no_mechanic_and_no_sentence() -> None:
     rules = load_boss_rules()
 
     assert rules.wipe_call_for(3421) is None
     assert rules.readings_for(3421, 5) == ()
+    assert rules.glossary_for(3421) == NO_GLOSSARY
+    assert NO_BOSS_RULES.glossary_for(3492) == NO_GLOSSARY
     assert NO_BOSS_RULES.wipe_call_for(3429) is None
     assert NO_BOSS_RULES.readings_for(3492, 5) == ()
 
@@ -56,7 +69,7 @@ def test_a_table_no_mechanic_reads_is_refused_naming_the_file_and_the_tables_the
         load_boss_rules(directory)
 
     assert f"{directory / 'misspelt.toml'}, [egs] is read by nothing" in str(refused.value)
-    assert "[wipe_call]" in str(refused.value)
+    assert "[wipe_call], [glossary]" in str(refused.value)
     assert "eggs" in str(refused.value)
 
 
@@ -69,8 +82,9 @@ def test_a_table_no_mechanic_reads_is_refused_naming_the_file_and_the_tables_the
             "[wipe_call]",
             "suicide 'jump' is not one of: fall",
         ),
+        ("encounter_id = 3429\n\n[glossary]\n", "[glossary]", "has no verified"),
     ],
-    ids=["eggs", "wipe call"],
+    ids=["eggs", "wipe call", "glossary"],
 )
 def test_a_table_its_reader_refuses_is_named_by_file_and_table(
     tmp_path: Path, text: str, place: str, said: str
````

Modify `tests/lab/test_figures.py`:

````diff
--- a/tests/lab/test_figures.py
+++ b/tests/lab/test_figures.py
@@ -1,6 +1,8 @@
 # ABOUTME: How the lab states a figure: a median and its range, French numbers, shares of a life.
 # ABOUTME: Pure formatting, checked on its edges: one value, an even count, none at all.
 
+import pytest
+
 from wowperf.lab.figures import (
     Badge,
     Spread,
@@ -14,6 +16,7 @@ from wowperf.lab.figures import (
     seconds_text,
     share,
     spread,
+    states_a_figure,
 )
 
 
@@ -88,3 +91,18 @@ def test_the_unit_of_a_rate_is_chosen_from_the_figure_as_it_is_shown() -> None:
 def test_a_figure_is_zero_when_it_reads_as_nothing_at_all() -> None:
     assert all(is_zero(figure) for figure in (0, "0", "0,0", "0,00", "0,0 %"))
     assert not any(is_zero(figure) for figure in (1, 10, "10", "0,41", "100 %", "0:00", "—"))
+
+
+@pytest.mark.parametrize(
+    ("prose", "expected"),
+    [
+        ("Le boss frappe en P1, puis en P2.", False),
+        ("Le boss frappe deux fois.", False),
+        ("Le boss frappe 2 fois.", True),
+        ("Le boss frappe en P10.", True),
+        ("Première ligne,\npuis 3.", True),
+        ("", False),
+    ],
+)
+def test_prose_may_name_a_phase_and_no_other_figure(prose: str, expected: bool) -> None:
+    assert states_a_figure(prose) is expected
````

Create `tests/lab/test_glossary.py`:

````python
# ABOUTME: The sentences a boss file's [glossary] holds, by game id, and each refusal of them.
# ABOUTME: Each refusal says where the entry is, so that the owner finds what to fix.

import tomllib

import pytest

from wowperf.lab.boss_data import BossDataError
from wowperf.lab.glossary import MELEE, NO_GLOSSARY, Glossary, glossary

WHERE = "boss.toml, [glossary]"
WAVES = "Vagues de poison qui traversent la salle."
RAWLING = "Arrive par paquets en P1 et court sur le raid."


def read(text: str) -> Glossary:
    return glossary(WHERE, tomllib.loads(text))


def test_a_table_gives_each_sentence_by_game_id_and_the_day_they_were_reviewed() -> None:
    found = read(
        f'verified = "2026-12-23"\n[spells]\n1292403 = "{WAVES}"\n[npcs]\n261874 = "{RAWLING}"\n'
    )

    assert found.reviewed == "23/12/2026"
    assert (found.spell(1292403), found.mob(261874)) == (WAVES, RAWLING)
    assert (found.spell(261874), found.mob(1292403)) == (None, None)


def test_either_list_may_be_left_out() -> None:
    assert read('verified = "2026-12-23"\n').spell(1292403) is None
    assert read(f'verified = "2026-12-23"\n[npcs]\n7 = "{RAWLING}"\n').mob(7) == RAWLING


def test_melee_is_the_same_on_every_boss() -> None:
    assert NO_GLOSSARY.spell(MELEE) == "Les coups de base d'un monstre, au corps à corps."
    assert NO_GLOSSARY.spell(1292403) is None
    assert NO_GLOSSARY.reviewed is None


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ('[spells]\n1 = "Un coup."', "has no verified"),
        ('verified = "yesterday"', 'verified must be a date written "YYYY-MM-DD"'),
        ('verified = "2026-12-23"\nmobs = 3', "mobs is read by nothing"),
        ('verified = "2026-12-23"\nspells = "x"', "spells must be a table, not 'x'"),
        (
            'verified = "2026-12-23"\n[spells]\nwaves = "Des vagues."',
            "spells.waves must be keyed by a game id, a whole number",
        ),
        (
            'verified = "2026-12-23"\n[spells]\n-4 = "Des vagues."',
            "spells.-4 must be keyed by a game id, a whole number",
        ),
        (
            'verified = "2026-12-23"\n[npcs]\n0012 = "Un œuf."',
            "npcs.0012 must be keyed by a game id, a whole number",
        ),
        (
            'verified = "2026-12-23"\n[npcs]\n12 = "  "',
            "npcs.12 must be a sentence, not '  '",
        ),
        ('verified = "2026-12-23"\n[npcs]\n12 = 5', "npcs.12 must be a sentence, not 5"),
        (
            'verified = "2026-12-23"\n[spells]\n12 = "Tue en 3 secondes."',
            "spells.12 states a figure; a sentence holds no digit, except in P1, P2 and on",
        ),
    ],
    ids=[
        "no verified", "verified not a date", "unknown entry", "list as text", "key as a name",
        "negative key", "key with leading zeros", "blank sentence", "sentence as a number",
        "a figure",
    ],
)
def test_what_the_lab_cannot_apply_is_refused_naming_the_entry(text: str, said: str) -> None:
    with pytest.raises(BossDataError) as refused:
        read(text)

    assert str(refused.value).startswith(WHERE)
    assert said in str(refused.value)
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_boss_rules.py \
  tests/lab/test_figures.py \
  tests/lab/test_glossary.py
```

Expected, as observed file by file:

- `tests/lab/test_boss_rules.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.glossary'`
- `tests/lab/test_figures.py`: does not import, `ImportError: cannot import name 'states_a_figure' from 'wowperf.lab.figures'`
- `tests/lab/test_glossary.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.glossary'`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/boss_rules.py`:

````diff
--- a/src/wowperf/lab/boss_rules.py
+++ b/src/wowperf/lab/boss_rules.py
@@ -1,4 +1,4 @@
-# ABOUTME: What the lab knows of each boss, from data/lab/bosses/: its wipe call and its mechanics.
+# ABOUTME: What the lab knows of each boss, from data/lab/bosses/: wipe call, sentences, mechanics.
 # ABOUTME: One place claims each table of each file, so a table nothing reads is refused by name.
 
 from pathlib import Path
@@ -6,12 +6,15 @@ from typing import Any, NamedTuple
 
 from wowperf.lab import mechanics
 from wowperf.lab.boss_data import BossDataError, BossFile, read_boss_files, table_place
+from wowperf.lab.glossary import NO_GLOSSARY, Glossary, glossary
 from wowperf.lab.mechanics.base import Mechanic
 from wowperf.lab.wipe_calls import WipeCallRule, wipe_call_rule
 
 WIPE_CALL = "wipe_call"
-"""The one table of a boss file the base reads: it moves every pull's loss. Every other table
-is named after the mechanic that reads it."""
+GLOSSARY = "glossary"
+OWN_TABLES = (WIPE_CALL, GLOSSARY)
+"""The tables of a boss file the base reads: the first moves every pull's loss, the second
+only words the pages' tooltips. Every other table is named after the mechanic that reads it."""
 
 
 class Reading(NamedTuple):
@@ -22,15 +25,19 @@ class Reading(NamedTuple):
 
 
 class BossRules(NamedTuple):
-    """Every boss file, read, by encounter. A boss without a file has no wipe-call rule and
-    no mechanic, and every section that knows no boss still draws it."""
+    """Every boss file, read, by encounter. A boss without a file has no wipe-call rule, no
+    mechanic and no sentence, and every section that knows no boss still draws it."""
 
     wipe_calls: dict[int, WipeCallRule]
+    glossaries: dict[int, Glossary]
     readings: dict[int, tuple[Reading, ...]]
 
     def wipe_call_for(self, encounter_id: int) -> WipeCallRule | None:
         return self.wipe_calls.get(encounter_id)
 
+    def glossary_for(self, encounter_id: int) -> Glossary:
+        return self.glossaries.get(encounter_id, NO_GLOSSARY)
+
     def readings_for(self, encounter_id: int, difficulty: int) -> tuple[Reading, ...]:
         """The mechanics that read a pull of this boss at this difficulty, in the order of
         `mechanics.MECHANICS`. A difficulty a rule does not list is one it was never checked
@@ -42,8 +49,8 @@ class BossRules(NamedTuple):
         )
 
 
-NO_BOSS_RULES = BossRules({}, {})
-"""No boss's file: what a caller is given that is to read no wipe call and no mechanic."""
+NO_BOSS_RULES = BossRules({}, {}, {})
+"""No boss's file: what a caller is given that is to read no table of any."""
 
 
 def load_boss_rules(directory: Path | None = None) -> BossRules:
@@ -57,6 +64,11 @@ def load_boss_rules(directory: Path | None = None) -> BossRules:
             for file in files
             if WIPE_CALL in file.tables
         },
+        glossaries={
+            file.encounter_id: glossary(table_place(file, GLOSSARY), file.tables[GLOSSARY])
+            for file in files
+            if GLOSSARY in file.tables
+        },
         readings={file.encounter_id: _readings(file) for file in files},
     )
 
@@ -64,10 +76,11 @@ def load_boss_rules(directory: Path | None = None) -> BossRules:
 def _readings(file: BossFile) -> tuple[Reading, ...]:
     known = {mechanic.name for mechanic in mechanics.MECHANICS}
     for name in file.tables:
-        if name != WIPE_CALL and name not in known:
+        if name not in OWN_TABLES and name not in known:
             raise BossDataError(
                 f"{table_place(file, name)} is read by nothing: a boss file's tables are "
-                f"[{WIPE_CALL}] and one per mechanic: {', '.join(sorted(known))}"
+                f"{', '.join(f'[{own}]' for own in OWN_TABLES)} and one per mechanic: "
+                f"{', '.join(sorted(known))}"
             )
     return tuple(
         Reading(mechanic, mechanic.rule_of(table_place(file, mechanic.name), table))
````

Modify `src/wowperf/lab/figures.py`:

````diff
--- a/src/wowperf/lab/figures.py
+++ b/src/wowperf/lab/figures.py
@@ -1,12 +1,17 @@
 # ABOUTME: How the lab's pages state a figure: a badge for its confidence, a median and a range.
 # ABOUTME: Pure formatting, in French: a decimal comma, and clocks as minutes and seconds.
 
+import re
 from collections.abc import Callable, Sequence
 from enum import StrEnum
 from statistics import median
 
 from wowperf.domain.base import Frozen
 from wowperf.domain.comparison.pace import clock_text
+from wowperf.domain.report.narrative import lines_with_digits
+
+PHASE_NAME = re.compile(r"\bP[1-9]\b")
+"""A phase as the raid calls it: the one digit the owner's prose may write."""
 
 
 class Badge(StrEnum):
@@ -89,6 +94,12 @@ def is_zero(figure: object) -> bool:
     return not str(figure).strip("0, %")
 
 
+def states_a_figure(prose: str) -> bool:
+    """Whether the owner's prose holds a digit, a phase's name apart: a figure comes from
+    tested code, and is never written by hand."""
+    return bool(lines_with_digits(PHASE_NAME.sub("", prose)))
+
+
 def share(part: int | None, whole: int | None) -> int | None:
     """`part` as a whole percentage of `whole`, or None when either is missing."""
     if part is None or not whole:
````

Create `src/wowperf/lab/glossary.py`:

````python
# ABOUTME: What a boss's spells and monsters do, one French sentence each, from its [glossary].
# ABOUTME: A sentence states no figure, as a note does not, and a refusal names its entry.

from datetime import date
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import BossDataError, check_verified, require
from wowperf.lab.figures import states_a_figure

FIELDS = ("verified", "spells", "npcs")

MELEE = 1
"""The id Warcraft Logs gives a monster's plain blows, on every boss."""

MELEE_SENTENCE = "Les coups de base d'un monstre, au corps à corps."


class Glossary(Frozen):
    """One boss's sentences by game id, and the day the owner last reviewed them, None where
    the boss has none. A spell or a monster without a sentence keeps what the log says."""

    reviewed: str | None = None
    spells: dict[int, str] = {}
    npcs: dict[int, str] = {}

    def spell(self, ability_id: int) -> str | None:
        return self.spells.get(ability_id, MELEE_SENTENCE if ability_id == MELEE else None)

    def mob(self, game_id: int) -> str | None:
        return self.npcs.get(game_id)


NO_GLOSSARY = Glossary()


def glossary(where: str, table: dict[str, Any]) -> Glossary:
    """The sentences a boss file's [glossary] holds, `where` naming it in a refusal."""
    require(where, table, ("verified",))
    for name in table:
        if name not in FIELDS:
            raise BossDataError(
                f"{where}: {name} is read by nothing; the table holds {', '.join(FIELDS)}"
            )
    check_verified(where, table)
    return Glossary(
        reviewed=date.fromisoformat(table["verified"]).strftime("%d/%m/%Y"),
        spells=_sentences(where, table, "spells"),
        npcs=_sentences(where, table, "npcs"),
    )


def _sentences(where: str, table: dict[str, Any], name: str) -> dict[int, str]:
    entries = table.get(name, {})
    if not isinstance(entries, dict):
        raise BossDataError(f"{where}: {name} must be a table, not {entries!r}")
    found: dict[int, str] = {}
    for key, sentence in entries.items():
        entry = f"{where}: {name}.{key}"
        # A TOML key is text: only the way a whole number is written makes it an id.
        if not key.isdecimal() or str(int(key)) != key:
            raise BossDataError(f"{entry} must be keyed by a game id, a whole number")
        if not isinstance(sentence, str) or not sentence.strip():
            raise BossDataError(f"{entry} must be a sentence, not {sentence!r}")
        if states_a_figure(sentence):
            raise BossDataError(
                f"{entry} states a figure; a sentence holds no digit, except in P1, P2 and on"
            )
        found[int(key)] = sentence
    return found
````

Modify `src/wowperf/lab/notes.py`:

````diff
--- a/src/wowperf/lab/notes.py
+++ b/src/wowperf/lab/notes.py
@@ -9,7 +9,7 @@ from pathlib import Path
 from typing import Any
 
 from wowperf.domain.base import Frozen
-from wowperf.domain.report.narrative import lines_with_digits
+from wowperf.lab.figures import states_a_figure
 from wowperf.lab.measures import Reading
 
 
@@ -55,9 +55,6 @@ PLACEHOLDER = re.compile(r"\{([a-z0-9_.]+)(?::(before|kills))?\}")
 """A figure's name in a note: `{key}` for tonight's, `{key:before}` for the night before's,
 `{key:kills}` for the kills'."""
 
-PHASE_NAME = re.compile(r"\bP[1-9]\b")
-"""A phase as the raid calls it: the one digit a note may write."""
-
 FIELDS = {"status", "headline", "summary", "work"}
 POINT_FIELDS = {"title", "why", "measure"}
 
@@ -144,7 +141,7 @@ def _line_refusals(value: str, is_title: bool) -> Iterator[tuple[int, str, str]]
                 if is_title
                 else "braces hold a measure's key, as {pull.loss} or {pull.loss:before}"
             )
-        elif lines_with_digits(PHASE_NAME.sub("", PLACEHOLDER.sub("", line))):
+        elif states_a_figure(PLACEHOLDER.sub("", line)):
             why = "a note states no figure of its own, it names a measure in braces"
         else:
             continue
````

- [ ] **Step 4: Run the check**

The commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,429 passed over the pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss_rules.py \
  src/wowperf/lab/figures.py \
  src/wowperf/lab/glossary.py \
  src/wowperf/lab/notes.py \
  tests/lab/test_boss_rules.py \
  tests/lab/test_figures.py \
  tests/lab/test_glossary.py
```

Commit message:

```
Read a boss's sentences on its spells and monsters

Neither the API nor a public database explains a spell in French, and a
link out of the page would explain nothing either. The sentence lives in
the boss's file, under the rule a note already obeys: no figure.
```

### Task 7: A tooltip on every spell and every monster

A spell's tooltip gives its icon, its sentence, who casts it, what one direct hit takes of a life, whether
it hurts over time, and the deaths it caused by class. A monster's gives its sentence, how many came and
were killed, when the first one arrives, and what it killed most with. A line that neither the log nor
the file can give is left out, so a boss with no file has tooltips on its first night.

**Files:**
- Create: `src/wowperf/lab/spell_facts.py`
- Modify: `src/wowperf/lab/boss.py`, `src/wowperf/lab/boss_model.py`, `src/wowperf/lab/night.py`, `src/wowperf/lab/night_model.py`, `src/wowperf/lab/opening_model.py`, `src/wowperf/lab/pages/boss.html.j2`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/opening.html.j2`, `src/wowperf/lab/pages/theme.css`
- Test: `tests/lab/test_boss_model.py`, `tests/lab/test_boss_page.py`, `tests/lab/test_boss_read.py`, `tests/lab/test_kit.py`, `tests/lab/test_lab_cli.py`, `tests/lab/test_level_model.py`, `tests/lab/test_night_model.py`, `tests/lab/test_night_page.py`, `tests/lab/test_night_read.py`, `tests/lab/test_opening_page.py`, `tests/lab/test_spell_facts.py`

**Interfaces:**
- Consumes: `ClassCount` and `classes_found` (Task 2), `ask` (Task 1), `class_line` (Task 3),
  `Glossary` and `glossary_for` (Task 6), `CdnIcons` of `adapters/render/icons.py`.
- Produces:
  - `lab/spell_facts.py`:
    - `HIGH_SHARE = 0.9`, `SpellFacts`, `MobFacts`, `Spell`, `Mob`
    - `read_spells(con, scope_sql, scope) -> tuple[SpellFacts, ...]`, and `read_mobs`, the same for
        `MobFacts`, both up to each pull's loss
    - `spell_tips(named, facts, deaths, glossary) -> dict[int, Spell]` and
        `mob_tips(named, facts, glossary) -> dict[int, Mob]`
  - `NightRows.spells` and `.glossary`, `NightPage.spells` and `.reviewed`; `BossRows.spells`, `.mobs` and
      `.glossary`, `BossPage.spells`, `.mobs` and `.reviewed`; `ability_id` on `Mark`, `KillerRow` and
      `KillerLine`
  - `Opening.sentences: dict[str, str]`, by measure, and `build_opening(…, glossary=NO_GLOSSARY)`
  - kit macros `icon`, `spell(name, ability_id, spells)`, `spell_tips`, `mob(kind, mobs)`, `mob_tips`,
      `tooltips_method(reviewed, mobs=false)`; the ids `tip-spell-<id>` and `tip-mob-<game id>`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_boss_model.py`:

````diff
--- a/tests/lab/test_boss_model.py
+++ b/tests/lab/test_boss_model.py
@@ -25,6 +25,7 @@ from wowperf.lab.boss_model import (
 from wowperf.lab.death_classes import ClassCount, DeathClass
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import Spread
+from wowperf.lab.glossary import Glossary
 from wowperf.lab.nights import NightFacts, Tone
 from wowperf.lab.reach import Outcome
 
@@ -1232,3 +1233,38 @@ def test_a_target_with_no_add_life_is_a_part_of_the_boss_and_never_an_add_type()
     assert [(line.name, line.cells) for group in rawlings.groups for line in group.players] == [
         ("Stonewake", (None, None)), ("Bríala", (None, None)), ("Emberkin", (40, None)),
     ]
+
+
+# --- The spells and the monsters the page explains
+
+
+def test_the_page_explains_the_abilities_it_has_a_row_for_over_all_our_nights() -> None:
+    """Twenty deaths a night: an ability of one death in forty has no row, so no tooltip."""
+    many = [died("a16", 1, "Emberkin", 1, 1_000 * n) for n in range(20)]
+    more = [died("b17", 4, "Emberkin", 1, 1_000 * n, LabKind.ONE_SHOT) for n in range(30)]
+    acid = died("b17", 4, "Emberkin", 1, 90_000, killing_ability_id=901, ability_name="Acid")
+    page = build_boss_page(two_nights(
+        deaths=(*many, *more, acid),
+        glossary=Glossary(reviewed="23/12/2026", spells={901: "Une flaque."}),
+    ))
+
+    assert [(line.ability, line.ability_id) for line in page.killing.killers] == [
+        ("Venom Bolt", 900), (None, None)
+    ]
+    assert {key: each.deaths for key, each in page.spells.items()} == {900: 50}
+    assert page.spells[900].classes == (
+        ClassCount(death_class=DeathClass.ONE_SHOT, count=30),
+        ClassCount(death_class=DeathClass.UNDER_ONE, count=20),
+    )
+    assert page.reviewed == "23/12/2026"
+
+
+def test_the_page_explains_each_monster_it_names_and_has_something_to_say_of() -> None:
+    page = build_boss_page(two_nights(
+        adds=LIVES,
+        glossary=Glossary(reviewed="23/12/2026", npcs={WRETCHES: "Soigne les autres."}),
+    ))
+
+    assert {key: each.sentence for key, each in page.mobs.items()} == {
+        WRETCHES: "Soigne les autres."
+    }
````

Modify `tests/lab/test_boss_page.py`:

````diff
--- a/tests/lab/test_boss_page.py
+++ b/tests/lab/test_boss_page.py
@@ -13,6 +13,7 @@ from tests.lab.test_boss_model import (
     DEALT,
     KILLED,
     LIVES,
+    RAWLINGS,
     SPENT,
     TARGETS,
     WRETCHES,
@@ -41,8 +42,10 @@ from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
 from wowperf.lab.boss import BossChoice, read_boss
 from wowperf.lab.boss_model import BossRows, LevelRows, LevelState, build_boss_page
 from wowperf.lab.falls import LabKind
+from wowperf.lab.glossary import Glossary
 from wowperf.lab.pages.render import render_boss_page
 from wowperf.lab.reach import Outcome
+from wowperf.lab.spell_facts import MobFacts, SpellFacts
 from wowperf.lab.store import connect
 
 
@@ -79,6 +82,22 @@ def rich_rows() -> BossRows:
             # One death in twenty-one: under the line on the only night it killed.
             died("b17", 7, "Bríala", 18, 180_000, killing_ability_id=904, ability_name="Acid"),
         ),
+        "spells": (
+            SpellFacts(
+                ability_id=900, icon="spell_x.jpg", casters=("Ula'tek", "Venom Heart"),
+                over_time=False, share=39.6, high_share=56.2,
+            ),
+        ),
+        "mobs": (
+            MobFacts(
+                game_id=RAWLINGS, arrived=7, pulls=3, first_ms=40_000, killed=6,
+                ability="Venom Bolt", ability_deaths=2,
+            ),
+        ),
+        "glossary": Glossary(
+            reviewed="23/12/2026", spells={900: "Un trait de venin."},
+            npcs={RAWLINGS: "Rampe vers le raid."},
+        ),
     })
 
 
@@ -662,7 +681,7 @@ def test_each_add_type_s_waves_read_us_beside_the_kills() -> None:
     html = level_html()
     text = flat(section(html))
 
-    assert "Blightscale Rawling, vague par vague" in text
+    assert ">Blightscale Rawling</span>, vague par vague</h3>" in html
     assert "Blightscale Wretch, vague par vague" in text
     assert (
         '<td class="num" tabindex="0" data-tip="tip-vw0-1-n1">2</td>'
@@ -778,9 +797,8 @@ def test_an_ability_under_the_line_in_every_column_folds_into_the_rest() -> None
     table = html[html.index("<h3>Ce qui tue</h3>"):]
 
     # Acid, one of the 17th's twenty-one deaths and none of the kills', folds into « autres ».
-    assert re.findall(r'<tr><td>([^<]+)</td><td class="num', table) == [
-        "Venom Bolt", "Tail Lash", "Blight", "autres",
-    ]
+    names = re.findall(r'<tr><td>(.*?)</td><td class="num', table)
+    assert [flat(name) for name in names] == ["Venom Bolt", "Tail Lash", "Blight", "autres"]
 
 
 def test_a_section_with_no_add_and_a_fastest_quarter_with_no_death_says_so_in_each_place() -> None:
@@ -794,7 +812,9 @@ def test_a_section_with_no_add_and_a_fastest_quarter_with_no_death_says_so_in_ea
         "count": 0, "percent": None, "width": 0.0, "tip_id": None, "classes": (), "first": 0,
         "fights": (),
     })
-    unnamed = first.model_copy(update={"ability": None, "cells": (*first.cells[:-1], deathless)})
+    unnamed = first.model_copy(update={
+        "ability": None, "ability_id": None, "cells": (*first.cells[:-1], deathless),
+    })
     drawn_level = level.model_copy(update={
         "adds": (), "kill_only": (),
         "deaths": deaths.model_copy(update={"bars": bars, "killers": (unnamed, *others)}),
@@ -965,3 +985,27 @@ def test_the_method_reads_its_draw_numbers_from_the_model_not_the_template() ->
     assert "En dessous de 4 kills, aucune comparaison n'est tirée." in text
     assert "puis les 50 plus proches" not in text
     assert "En dessous de 3 kills" not in text
+
+
+def test_a_spell_and_a_monster_open_what_they_do_in_every_table_that_names_them() -> None:
+    html = level_html()
+    ours, kills = html.split('id="niveau"')
+
+    assert ours[ours.index('id="capacites"'):].count('data-tip="tip-spell-900"') == 1
+    assert kills.count('data-tip="tip-spell-900"') == 1
+    rawling = f'data-tip="tip-mob-{RAWLINGS}">Blightscale Rawling</span>'
+    # Its own heading and a row of damage in each phase, for us and facing the kills.
+    assert (ours.count(rawling), kills.count(rawling)) == (3, 3)
+    assert tip_text(html, "tip-spell-900").startswith(
+        "Venom Bolt Un trait de venin. Lancé par plusieurs monstres Un coup direct prend 40 %"
+    )
+    assert tip_text(html, f"tip-mob-{RAWLINGS}") == (
+        "Blightscale Rawling Rampe vers le raid. 7 arrivés avant la perte, sur 3 pulls "
+        "Première vague à 0:40, en médiane 6 tués avant la perte "
+        "Tue surtout avec Venom Bolt : 2 morts"
+    )
+
+
+def test_the_boss_s_method_says_where_its_sentences_come_from() -> None:
+    assert "relues le 23/12/2026" in flat(page_html())
+    assert "Personne n'a encore écrit de phrase" in flat(empty_html())
````

Modify `tests/lab/test_boss_read.py`:

````diff
--- a/tests/lab/test_boss_read.py
+++ b/tests/lab/test_boss_read.py
@@ -6,6 +6,7 @@ from pathlib import Path
 
 import pytest
 
+from tests.lab.boss_files import boss_files
 from tests.lab.rows import (
     CODE,
     actor,
@@ -22,6 +23,7 @@ from tests.lab.rows import (
 )
 from wowperf.lab.adds import AddState
 from wowperf.lab.boss import BossChoice, LeftOut, choose_difficulty, left_out_of, read_boss
+from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.database import Connection
 from wowperf.lab.falls import LabKind
 from wowperf.lab.reach import Outcome
@@ -196,3 +198,27 @@ def test_the_adds_and_the_damage_are_read_over_every_report_of_ours_at_one_diffi
     assert sorted((d.report_code, d.name, d.damage) for d in rows.player_damage) == [
         (CODE, "Emberkin", 1_000), (OTHER, "Emberkin", 1_000),
     ]
+
+
+def test_the_boss_is_read_with_its_spells_its_monsters_and_its_sentences(
+    con: Connection, tmp_path: Path
+) -> None:
+    two_reports(con)
+    put(con, "pull_reach", reach(2, "lost", 100_000), reach(4, "lost", 100_000))
+    put(con, "actors", actor(2, 701, "Blightscale Rawling"), actor(4, 702, "Blightscale Wretch"))
+    put(con, "add_lives", life(2, 701, 0, 40_000, None), life(4, 702, 0, 40_000, None))
+    put(con, "death_kinds", death(2, 11, 1, 30_000), death(4, 11, 1, 30_000))
+    put(con, "damage_taken", taken(2, 1, 30_000, 11, 1), taken(4, 2, 30_000, 11, 1))
+    rules = load_boss_rules(boss_files(
+        tmp_path / "bosses",
+        one='encounter_id = 3492\n\n[glossary]\nverified = "2026-12-23"\n'
+        '\n[glossary.npcs]\n900701 = "Rampe vers le raid."\n',
+    ))
+
+    rows = read_boss(con, BossChoice(3492, "Ula'tek", 5), rules)
+
+    assert [(spell.ability_id, spell.casters) for spell in rows.spells] == [
+        (900, ("Blightscale Rawling",))
+    ]
+    assert [(mob.game_id, mob.arrived) for mob in rows.mobs] == [(900_701, 1)]
+    assert rows.glossary.mob(900_701) == "Rampe vers le raid."
````

Modify `tests/lab/test_kit.py`:

````diff
--- a/tests/lab/test_kit.py
+++ b/tests/lab/test_kit.py
@@ -19,10 +19,12 @@ from wowperf.lab.boss_model import (
 from wowperf.lab.death_classes import DeathClass, classes_found
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import Badge, Spread
+from wowperf.lab.glossary import NO_GLOSSARY
 from wowperf.lab.mechanics import MECHANICS
 from wowperf.lab.nights import Night, Tone
 from wowperf.lab.pages.render import PAGES_DIR, environment
 from wowperf.lab.reach import Outcome
+from wowperf.lab.spell_facts import MobFacts, SpellFacts, mob_tips, spell_tips
 
 
 def rendered(source: str, **context: object) -> str:
@@ -473,3 +475,51 @@ def test_a_lane_s_bars_sit_on_it_in_their_night_s_colour_and_its_loss_is_a_solid
     assert ".ln{position:relative;display:block;border-bottom:1px solid var(--line)}" in theme
     assert ".ab{position:absolute;height:4px;min-width:2px;background:var(--c)}" in theme
     assert ".lx{position:absolute;top:0;bottom:0;width:0;border-left:2px solid var(--ink)}" in theme
+
+
+@pytest.mark.parametrize(
+    ("share", "high_share", "over_time", "said"),
+    [
+        (39.6, 56.2, False, "Un coup direct prend 40 % d'une vie en médiane, et au moins 56 % "
+                            "une fois sur dix"),
+        (39.6, 99.6, False, "Un coup direct prend 40 % d'une vie en médiane, et une vie entière "
+                            "une fois sur dix"),
+        (3_463.0, 3_880.0, False, "Un coup direct prend une vie entière"),
+        (4.0, 6.0, True, "Un coup direct prend 4 % d'une vie en médiane, et au moins 6 % "
+                         "une fois sur dix<br>Blesse aussi sur la durée"),
+        # Only over time, or direct hits whose victim's life the log never carries.
+        (None, None, True, "Blesse sur la durée"),
+    ],
+)
+def test_a_spell_s_tooltip_says_what_a_hit_takes_of_a_life(
+    share: float | None, high_share: float | None, over_time: bool, said: str
+) -> None:
+    facts = SpellFacts(
+        ability_id=900, icon=None, casters=(), over_time=over_time, share=share,
+        high_share=high_share,
+    )
+    tips = spell_tips({900: "Venom Bolt"}, [facts], [], NO_GLOSSARY)
+
+    assert rendered("{{ kit.spell_tips(s) }}", s=tips) == (
+        '<div class="tipc" id="tip-spell-900" role="tooltip" hidden>'
+        f"<b>Venom Bolt</b><br>{said}</div>"
+    )
+
+
+def test_one_death_and_one_add_are_said_in_the_singular() -> None:
+    spells = spell_tips({900: "Venom Bolt"}, [], [(900, DeathClass.ONE_SHOT)], NO_GLOSSARY)
+    mobs = mob_tips(
+        {7: "Blightscale Wretch"},
+        [MobFacts(game_id=7, arrived=1, pulls=1, first_ms=3_000, ability="Fester Burst",
+                  ability_deaths=1)],
+        NO_GLOSSARY,
+    )
+
+    assert rendered("{{ kit.spell_tips(s) }}", s=spells).endswith(
+        "<br>1 mort comptée<br>One-shot : 1</div>"
+    )
+    assert rendered("{{ kit.mob_tips(m) }}", m=mobs) == (
+        '<div class="tipc" id="tip-mob-7" role="tooltip" hidden><b>Blightscale Wretch</b>'
+        "<br>1 arrivé avant la perte, sur 1 pull<br>Première vague à 0:03, en médiane"
+        "<br>Aucun tué avant la perte<br>Tue surtout avec Fester Burst : 1 mort</div>"
+    )
````

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -551,8 +551,9 @@ def test_boss_states_the_adds_and_our_damage_from_the_streams_it_loaded(
 
     assert result.exit_code == 0, result.stderr
     html = (out / "boss-3492-4.html").read_text(encoding="utf-8")
-    # Three a pull, on each night.
-    assert "Blightscale Rawling · 6 arrivés avant la perte" in html
+    # Three a pull, on each night; the name opens what the log says of the add.
+    assert "Blightscale Rawling</span> · 6 arrivés avant la perte" in html
+    assert "<br>6 arrivés avant la perte, sur 2 pulls<br>" in html
     # Nothing was hit in Stage Two, which the pull spent 76 s in: a note, no empty table.
     assert "Aucun coup porté à un PNJ dans cette phase." in html
     assert "<tbody>\n</tbody>" not in html
````

Modify `tests/lab/test_level_model.py`:

````diff
--- a/tests/lab/test_level_model.py
+++ b/tests/lab/test_level_model.py
@@ -41,6 +41,7 @@ from wowperf.lab.boss_model import (
 from wowperf.lab.death_classes import ClassCount, DeathClass
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import Spread
+from wowperf.lab.glossary import Glossary
 from wowperf.lab.reach import Outcome
 
 
@@ -549,3 +550,26 @@ def test_the_killers_run_by_our_night_first_each_a_rate_per_pull_of_its_column()
     assert [cell.tip_id for cell in blight.cells] == ["tip-vk0-n0", "tip-vk0-n1", "tip-vk0-n2"]
     # The 16th's death to Tail Lash is in no column.
     assert (lash.cells[0].count, lash.cells[0].tip_id) == (0, None)
+
+
+def test_an_ability_that_killed_only_other_guilds_is_explained_by_its_sentence_alone() -> None:
+    ours = tuple(death for death in death_rows().deaths if death.killing_ability_id != BOLT)
+    words = Glossary(reviewed="23/12/2026", spells={BOLT: "Un trait de venin."})
+    page = build_boss_page(
+        death_rows().model_copy(update={"deaths": ours, "glossary": words})
+    )
+
+    assert (page.spells[BOLT].sentence, page.spells[BOLT].deaths) == ("Un trait de venin.", 0)
+    # Blight killed us too: its deaths are ours alone, though the kills had some.
+    assert page.spells[BLIGHT].deaths == 2
+
+
+def test_a_monster_only_the_kills_met_or_hit_is_explained_by_its_sentence_alone() -> None:
+    words = Glossary(reviewed="23/12/2026", npcs={VENOM_EGG: "Un œuf.", HEART: "Le cœur."})
+    met = build_boss_page(add_rows().model_copy(update={"glossary": words}))
+    hit = build_boss_page(damage_rows().model_copy(update={"glossary": words}))
+
+    assert [line.game_id for line in met.level.kill_only] == [VENOM_EGG]
+    assert (met.mobs[VENOM_EGG].sentence, met.mobs[VENOM_EGG].arrived) == ("Un œuf.", 0)
+    assert HEART not in {line.game_id for table in hit.damage.raid for line in table.targets}
+    assert hit.mobs[HEART].sentence == "Le cœur."
````

Modify `tests/lab/test_night_model.py`:

````diff
--- a/tests/lab/test_night_model.py
+++ b/tests/lab/test_night_model.py
@@ -9,6 +9,7 @@ import pytest
 from wowperf.lab.death_classes import ClassCount, DeathClass, DeathSpeed
 from wowperf.lab.falls import LabKind, LossReason
 from wowperf.lab.figures import Spread
+from wowperf.lab.glossary import Glossary
 from wowperf.lab.night_model import (
     DeathFacts,
     NightRows,
@@ -353,3 +354,23 @@ def test_the_fall_and_call_lines_the_page_states_come_from_the_code_that_applies
     assert build_night_page(night_rows(suicide=Suicide.FALL, lead_ms=12_500)).call_lead == "12,5"
     without = build_night_page(a_night())
     assert (without.suicide, without.call_lead) == (None, None)
+
+
+def test_each_ability_the_page_names_has_one_tooltip_over_every_death_it_made() -> None:
+    rows = a_night()
+    page = build_night_page(rows.model_copy(update={
+        "deaths": (
+            *rows.deaths,
+            death_facts(2, 1, 20, LabKind.FALL, ability=None),
+            death_facts(2, 2, 30, ability="Acid", ability_id=901),
+        ),
+        "glossary": Glossary(reviewed="23/12/2026", spells={901: "Une flaque."}),
+    }))
+
+    assert {key: (each.name, each.deaths) for key, each in page.spells.items()} == {
+        900: ("Venom Bolt", 5), 901: ("Acid", 1)
+    }
+    assert page.spells[901].sentence == "Une flaque."
+    assert page.reviewed == "23/12/2026"
+    assert [killer.ability_id for killer in page.killers] == [900, None, 901]
+    assert [mark.ability_id for mark in page.pulls[1].marks] == [None, 901]
````

Modify `tests/lab/test_night_page.py`:

````diff
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -18,8 +18,10 @@ from tests.lab.test_night_model import (
 )
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.lab.falls import LabKind, LossReason
+from wowperf.lab.glossary import Glossary
 from wowperf.lab.night import bosses_in, read_night
 from wowperf.lab.night_model import NightRows, build_night_page
+from wowperf.lab.spell_facts import SpellFacts
 from wowperf.lab.store import connect
 from wowperf.lab.wipe_calls import Suicide
 
@@ -55,6 +57,13 @@ def rich_rows() -> NightRows:
         "pooled": (
             pooled("Emberkin", "Ice Block", deaths=3, ready=1, cooldown=1, unseen=1),
         ),
+        "spells": (
+            SpellFacts(
+                ability_id=900, icon="spell_x.jpg", casters=("Ula'tek",),
+                over_time=True, share=39.6, high_share=56.2,
+            ),
+        ),
+        "glossary": Glossary(reviewed="23/12/2026", spells={900: "Un trait de venin."}),
     })
 
 
@@ -246,9 +255,14 @@ def test_a_first_death_of_several_hits_at_once_or_of_one_has_no_time_to_state()
 def test_each_killing_ability_is_one_bar_cut_by_class_with_its_counts_written() -> None:
     html = page_html()
     killers = html[html.index('id="tueurs"'):html.index('id="pulls"')]
-    bars = re.findall(r'<div class="kr"><span>(.*?)</span>(.*?)</div>', killers, flags=re.S)
+    bars = re.findall(
+        r'<div class="kr"><span>(.*?)</span><span>(<span class="sb".*?)</div>', killers, flags=re.S
+    )
     drawn = [
-        (name, re.findall(r'class="sg k-(\w+)" style="flex:(\d+)"[^>]*>(\d+)<', bar))
+        (
+            visible_text(name).strip(),
+            re.findall(r'class="sg k-(\w+)" style="flex:(\d+)"[^>]*>(\d+)<', bar),
+        )
         for name, bar in bars
     ]
 
@@ -481,3 +495,32 @@ def test_the_closing_note_sends_the_reader_to_the_boss_page_for_earlier_nights()
 
     assert "Toutes nos soirées côte à côte" in text and "sont sur la page du boss" in text
     assert "wowperf lab boss" in text
+
+
+def test_a_spell_s_name_opens_what_it_does_wherever_the_page_draws_it() -> None:
+    html = page_html()
+    name = (
+        '<span class="q" tabindex="0" data-tip="tip-spell-900"><i class="ic" '
+        'style="background-image:url(https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg)">'
+        "</i>Venom Bolt</span>"
+    )
+
+    killers = html[html.index('id="tueurs"'):html.index('id="pulls"')]
+    pulls = html[html.index('id="pulls"'):html.index('id="defensifs"')]
+    assert killers.count(name) == 1
+    assert pulls.count(name) == 2
+    assert " ".join(visible_text(tip_text(html, "tip-spell-900")).split()) == (
+        "Venom Bolt Un trait de venin. Lancé par Ula&#39;tek "
+        "Un coup direct prend 40 % d'une vie en médiane, et au moins 56 % une fois sur dix "
+        "Blesse aussi sur la durée 5 morts comptées Mécanique mortelle : 1 One-shot : 1 "
+        "En moins d'1 s : 2 En plus de 3 s : 1"
+    )
+
+
+def test_a_night_with_no_sentence_and_no_facts_still_opens_what_its_deaths_say() -> None:
+    html = night_html(a_night())
+    text = " ".join(visible_text(tip_text(html, "tip-spell-900")).split())
+
+    assert text.startswith("Venom Bolt 5 morts comptées Mécanique mortelle : 1")
+    assert "Personne n'a encore écrit de phrase pour les sorts de ce boss." in flat(html)
+    assert "relues le 23/12/2026" in flat(page_html())
````

Modify `tests/lab/test_night_read.py`:

````diff
--- a/tests/lab/test_night_read.py
+++ b/tests/lab/test_night_read.py
@@ -6,7 +6,20 @@ from pathlib import Path
 
 import pytest
 
-from tests.lab.rows import CODE, ENCOUNTER, ability, death, fight, player, put, state, taken
+from tests.lab.boss_files import boss_files
+from tests.lab.rows import (
+    CODE,
+    ENCOUNTER,
+    ability,
+    death,
+    fight,
+    player,
+    put,
+    reach,
+    state,
+    taken,
+)
+from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.database import Connection
 from wowperf.lab.death_classes import DeathClass
 from wowperf.lab.falls import LabKind, LossReason
@@ -219,3 +232,24 @@ def test_a_boss_without_an_entry_reads_no_rule(con: Connection) -> None:
     rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))
 
     assert (rows.suicide, rows.lead_ms) == (None, None)
+
+
+def test_a_night_is_read_with_its_spells_and_its_boss_s_sentences(
+    con: Connection, tmp_path: Path
+) -> None:
+    a_night(con)
+    put(con, "pull_reach", reach(1, "lost", 60_000), reach(5, "lost", 60_000))
+    put(
+        con, "damage_taken",
+        taken(1, 1, 20_000, 11, 250_000, resource_actor=2, max_hit_points=1_000_000),
+        taken(5, 2, 20_000, 11, 900_000, resource_actor=2, max_hit_points=1_000_000),
+    )
+    rules = load_boss_rules(boss_files(
+        tmp_path / "bosses",
+        one=f'encounter_id = {ENCOUNTER}\n\n[glossary]\nverified = "2026-12-23"\n'
+        '\n[glossary.spells]\n900 = "Un trait de venin."\n',
+    ))
+    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3), rules)
+
+    assert [(spell.ability_id, spell.share) for spell in rows.spells] == [(900, 25.0)]
+    assert rows.glossary.spell(900) == "Un trait de venin."
````

Modify `tests/lab/test_opening_page.py`:

````diff
--- a/tests/lab/test_opening_page.py
+++ b/tests/lab/test_opening_page.py
@@ -8,6 +8,7 @@ from tests.lab.page_rules import assert_self_contained
 from tests.lab.test_night_model import a_night, night_rows
 from tests.lab.test_night_page import BADGES, ENGLISH, tip_text, visible_text
 from wowperf.lab.figures import Badge, Spread
+from wowperf.lab.glossary import Glossary
 from wowperf.lab.measures import Better, NightMeasures, Unread, Verdict
 from wowperf.lab.night_model import KeyFigures
 from wowperf.lab.notes import Note, NoteStatus, WorkPoint
@@ -379,3 +380,28 @@ def test_the_method_speaks_of_the_near_kills_only_where_there_are_some() -> None
 
 def test_a_night_s_long_label_may_wrap_in_the_header() -> None:
     assert ".ago .nl{white-space:normal}" in drawn()
+
+
+def test_a_measure_of_one_ability_s_deaths_opens_with_what_that_ability_does() -> None:
+    words = Glossary(reviewed="23/12/2026", spells={900: "Un trait de venin."})
+    opening = build_opening(NIGHT, EARLIER, None, None, words)
+    html = night_html(a_night(), opening)
+    [bolt, lash] = [
+        " ".join(visible_text(tip_text(html, f"tip-m-death-1-{ability}")).split())
+        for ability in (900, 901)
+    ]
+
+    assert "mieux quand ça baisse Un trait de venin." in bolt
+    assert "venin" not in lash
+
+
+def test_only_a_measure_of_an_ability_s_deaths_has_its_sentence() -> None:
+    night = measures(*(
+        reading(key, "1")
+        for key in ("death.first", "death.own_ready", "phase.900.time", "death.900", "death.2.900")
+    ))
+    words = Glossary(reviewed="23/12/2026", spells={900: "Un trait de venin."})
+
+    assert build_opening(night, (), None, None, words).sentences == {
+        "death.900": "Un trait de venin.", "death.2.900": "Un trait de venin.",
+    }
````

Create `tests/lab/test_spell_facts.py`:

````python
# ABOUTME: What the lab reads of a killing spell and of a monster, over some pulls up to their loss.
# ABOUTME: On a small database, then the tooltips made of it: each line left out when unknown.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import CODE, ability, actor, death, fight, life, put, reach, taken
from wowperf.lab.database import Connection
from wowperf.lab.death_classes import ClassCount, DeathClass
from wowperf.lab.glossary import MELEE, MELEE_SENTENCE, NO_GLOSSARY, Glossary
from wowperf.lab.spell_facts import (
    Mob,
    MobFacts,
    Spell,
    SpellFacts,
    mob_tips,
    read_mobs,
    read_spells,
    spell_tips,
)
from wowperf.lab.store import connect

OURS = "side = 'ours' AND report_code = ?"
BOSS, RAWLING, WRETCH, ROOM = 700, 701, 702, 703
BOLT, POOL = 900, 901


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def hit(fight_id: int, seq: int, at_ms: int, amount: int, **changes: object) -> dict[str, object]:
    """A hit on actor 11, whose log carries their own life of a million."""
    return taken(
        fight_id, seq, at_ms, 11, amount,
        **{"resource_actor": 2, "max_hit_points": 1_000_000, **changes},
    )


def killed(fight_id: int, order: int, at_ms: int, ability_id: int, killer: int) -> tuple[
    dict[str, object], dict[str, object]
]:
    """A counted death of actor 11, as `death_kinds` and `deaths` hold it."""
    judged = death(fight_id, 11, order, at_ms, killing_ability_id=ability_id)
    return judged, {
        "report_code": CODE, "fight_id": fight_id, "seq": order, "ts": judged["ts"],
        "target_id": 11, "killer_id": killer, "killer_instance": 0,
        "killing_ability_id": ability_id,
    }


def two_pulls(con: Connection) -> None:
    """Ours: pull 1 lost at 100 s and pull 2, a kill of 200 s. Another guild's pull 3."""
    put(con, "fights", fight(1), fight(2, kill=True), fight(3, side="others"))
    put(
        con, "pull_reach",
        reach(1, "lost", 100_000), reach(2, "kill", 200_000), reach(3, "kill", 200_000),
    )
    put(con, "abilities", ability(BOLT, "Venom Bolt"), ability(POOL, "Acid"))
    for fight_id in (1, 2, 3):
        put(
            con, "actors",
            actor(fight_id, BOSS, "Ula'tek", sub_type="Boss"),
            actor(fight_id, RAWLING, "Blightscale Rawling"),
            actor(fight_id, WRETCH, "Blightscale Wretch"),
            actor(fight_id, ROOM, "Environment", game_id=0),
            actor(fight_id, 11, "Emberkin", "Player"),
        )


def deaths(con: Connection, *found: tuple[dict[str, object], dict[str, object]]) -> None:
    put(con, "death_kinds", *(judged for judged, _ in found))
    put(con, "deaths", *(stored for _, stored in found))


def test_a_spell_s_share_of_a_life_is_that_of_its_direct_hits_up_to_the_loss(
    con: Connection,
) -> None:
    two_pulls(con)
    deaths(con, killed(1, 1, 90_000, BOLT, BOSS))
    put(
        con, "damage_taken",
        # 20, 40 and 60 per cent of a life: absorbs and overkill count, ticks do not.
        hit(1, 1, 10_000, 200_000, source_id=BOSS),
        hit(1, 2, 20_000, 300_000, absorbed=100_000, source_id=BOSS),
        hit(2, 3, 150_000, 500_000, overkill=100_000, source_id=BOSS),
        hit(1, 4, 21_000, 990_000, tick=True, source_id=BOSS),
        # No life of the victim's own: the caster's, then none at all.
        hit(1, 5, 22_000, 990_000, resource_actor=1, source_id=BOSS),
        hit(1, 6, 23_000, 990_000, max_hit_points=None, source_id=BOSS),
        # After the loss, of another ability, and another guild's.
        hit(1, 7, 100_001, 990_000, source_id=RAWLING),
        hit(1, 8, 24_000, 990_000, ability_id=POOL, source_id=RAWLING),
        hit(3, 9, 25_000, 990_000, source_id=RAWLING),
    )

    [bolt] = read_spells(con, OURS, [CODE])

    assert bolt.share == pytest.approx(40)
    assert bolt.high_share == pytest.approx(56)
    assert bolt.over_time
    assert (bolt.ability_id, bolt.icon, bolt.casters) == (BOLT, "spell_x.jpg", ("Ula'tek",))


def test_a_spell_names_each_monster_that_casts_it_and_not_the_room(con: Connection) -> None:
    two_pulls(con)
    deaths(con, killed(1, 1, 90_000, BOLT, BOSS), killed(1, 2, 95_000, POOL, ROOM))
    put(
        con, "damage_taken",
        hit(1, 1, 10_000, 1, source_id=RAWLING), hit(1, 2, 11_000, 1, source_id=BOSS),
        hit(1, 3, 12_000, 1, ability_id=POOL, source_id=ROOM, tick=True),
    )

    bolt, pool = read_spells(con, OURS, [CODE])

    assert bolt.casters == ("Blightscale Rawling", "Ula'tek")
    assert (pool.casters, pool.over_time, pool.share) == ((), True, None)


def test_only_what_killed_before_a_loss_is_read_and_a_spell_with_no_hit_still_is(
    con: Connection,
) -> None:
    two_pulls(con)
    late, stored = killed(1, 2, 150_000, POOL, BOSS)
    deaths(con, killed(1, 1, 90_000, BOLT, BOSS), ({**late, "before_loss": False}, stored))

    [bolt] = read_spells(con, OURS, [CODE])

    assert (bolt.ability_id, bolt.casters, bolt.over_time) == (BOLT, (), False)


def test_a_monster_s_arrivals_its_first_wave_and_what_it_kills_most_with(con: Connection) -> None:
    two_pulls(con)
    put(
        con, "add_lives",
        life(1, RAWLING, 0, 40_000, 50_000, state_at_loss="killed"),
        life(1, RAWLING, 1, 42_000, None),
        life(1, RAWLING, 2, 130_000, None, 2, "after_loss"),
        life(2, RAWLING, 0, 44_000, 60_000, state_at_loss="killed"),
        life(3, RAWLING, 0, 1_000, None),
    )
    deaths(
        con, killed(1, 1, 60_000, BOLT, RAWLING), killed(1, 2, 70_000, POOL, RAWLING),
        killed(2, 1, 80_000, POOL, RAWLING), killed(2, 2, 90_000, BOLT, BOSS),
        killed(3, 1, 10_000, BOLT, RAWLING),
    )

    boss, rawling = read_mobs(con, OURS, [CODE])

    assert rawling == MobFacts(
        game_id=900_000 + RAWLING, arrived=3, pulls=2, first_ms=42_000, killed=2,
        ability="Acid", ability_deaths=2,
    )
    assert boss == MobFacts(
        game_id=900_000 + BOSS, arrived=0, pulls=0, first_ms=None, killed=0,
        ability="Venom Bolt", ability_deaths=1,
    )


def test_what_a_monster_kills_most_with_is_read_up_to_the_loss_and_a_tie_goes_to_the_first_id(
    con: Connection,
) -> None:
    two_pulls(con)
    late, stored = killed(1, 3, 150_000, POOL, WRETCH)
    deaths(
        con, killed(1, 1, 60_000, POOL, WRETCH), killed(1, 2, 70_000, BOLT, WRETCH),
        ({**late, "before_loss": False}, stored),
    )

    [wretch] = read_mobs(con, OURS, [CODE])

    assert (wretch.ability, wretch.ability_deaths) == ("Venom Bolt", 1)


# --- The tooltips


FACTS = SpellFacts(
    ability_id=BOLT, icon="spell_x.jpg?cachebust", casters=("Ula'tek",),
    over_time=False, share=39.6, high_share=56.2,
)
WORDS = Glossary(
    reviewed="23/12/2026", spells={BOLT: "Un trait de venin."}, npcs={7: "Rampe vers le raid."}
)
KILLED_BY = [(BOLT, DeathClass.ONE_TO_THREE), (None, DeathClass.FALL), (BOLT, DeathClass.ONE_SHOT)]


def test_a_spell_s_tooltip_holds_its_sentence_its_facts_and_its_deaths_by_class() -> None:
    assert spell_tips({BOLT: "Venom Bolt"}, [FACTS], KILLED_BY, WORDS) == {
        BOLT: Spell(
            tip_id="tip-spell-900", name="Venom Bolt",
            icon="https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg",
            sentence="Un trait de venin.", caster="Ula'tek", many_casters=False, share=40,
            high_share=56, over_time=False, deaths=2,
            classes=(
                ClassCount(death_class=DeathClass.ONE_SHOT, count=1),
                ClassCount(death_class=DeathClass.ONE_TO_THREE, count=1),
            ),
        )
    }


def test_each_line_the_log_or_the_file_cannot_give_is_left_out() -> None:
    bare = FACTS.model_copy(update={
        "icon": None, "casters": (), "over_time": True, "share": None, "high_share": None,
    })
    spell = spell_tips({BOLT: "Venom Bolt"}, [bare], KILLED_BY, NO_GLOSSARY)[BOLT]

    assert (spell.icon, spell.sentence, spell.caster) == (None, None, None)
    assert (spell.share, spell.high_share, spell.over_time) == (None, None, True)


def test_melee_is_cast_by_several_monsters_and_has_the_page_s_own_sentence() -> None:
    melee = FACTS.model_copy(update={"ability_id": MELEE, "casters": ("Rawling", "Ula'tek")})
    spell = spell_tips({MELEE: "Melee"}, [melee], [], NO_GLOSSARY)[MELEE]

    assert (spell.caster, spell.many_casters, spell.sentence) == (None, True, MELEE_SENTENCE)


def test_a_spell_our_pulls_never_met_has_its_sentence_or_no_tooltip() -> None:
    """The page's section on other guilds names what killed them, and reads no fact of it."""
    assert spell_tips({BOLT: "Venom Bolt"}, [], [], NO_GLOSSARY) == {}
    told = spell_tips({BOLT: "Venom Bolt"}, [], [], WORDS)[BOLT]
    assert (told.sentence, told.deaths, told.classes) == ("Un trait de venin.", 0, ())


def test_a_monster_s_tooltip_and_the_ones_with_nothing_to_say() -> None:
    facts = MobFacts(
        game_id=7, arrived=3, pulls=2, first_ms=42_400.0, killed=2, ability="Acid",
        ability_deaths=2,
    )
    tips = mob_tips({7: "Blightscale Rawling", 8: "Ula'tek"}, [facts], WORDS)

    assert tips == {
        7: Mob(
            tip_id="tip-mob-7", name="Blightscale Rawling", sentence="Rampe vers le raid.",
            arrived=3, pulls=2, first="0:42", killed=2, ability="Acid", ability_deaths=2,
        )
    }
    assert mob_tips({7: None}, [], WORDS)[7].arrived == 0
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_boss_model.py \
  tests/lab/test_boss_page.py \
  tests/lab/test_boss_read.py \
  tests/lab/test_kit.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_level_model.py \
  tests/lab/test_night_model.py \
  tests/lab/test_night_page.py \
  tests/lab/test_night_read.py \
  tests/lab/test_opening_page.py \
  tests/lab/test_spell_facts.py
```

Expected, as observed file by file:

- `tests/lab/test_boss_model.py`: 2 failed, 58 passed, first with `AttributeError: 'KillerLine' object has no attribute 'ability_id'. Did you mean: 'ability'?`. Failing: `test_the_page_explains_each_monster_it_names_and_has_something_to_say_of`, `test_the_page_explains_the_abilities_it_has_a_row_for_over_all_our_nights`
- `tests/lab/test_boss_page.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.spell_facts'`
- `tests/lab/test_boss_read.py`: 1 failed, 8 passed, first with `AttributeError: 'BossRows' object has no attribute 'spells'. Did you mean: 'pulls'?`. Failing: `test_the_boss_is_read_with_its_spells_its_monsters_and_its_sentences`
- `tests/lab/test_kit.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.spell_facts'`
- `tests/lab/test_lab_cli.py`: 1 failed, 87 passed, first with an assertion on what the page draws. Failing: `test_boss_states_the_adds_and_our_damage_from_the_streams_it_loaded`
- `tests/lab/test_level_model.py`: 2 failed, 24 passed, first with `AttributeError: 'BossPage' object has no attribute 'spells'. Did you mean: 'pulls'?`. Failing: `test_a_monster_only_the_kills_met_or_hit_is_explained_by_its_sentence_alone`, `test_an_ability_that_killed_only_other_guilds_is_explained_by_its_sentence_alone`
- `tests/lab/test_night_model.py`: 1 failed, 26 passed, first with `AttributeError: 'NightPage' object has no attribute 'spells'. Did you mean: 'pulls'?`. Failing: `test_each_ability_the_page_names_has_one_tooltip_over_every_death_it_made`
- `tests/lab/test_night_page.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.spell_facts'`
- `tests/lab/test_night_read.py`: 1 failed, 15 passed, first with `AttributeError: 'NightRows' object has no attribute 'spells'. Did you mean: 'pulls'?`. Failing: `test_a_night_is_read_with_its_spells_and_its_boss_s_sentences`
- `tests/lab/test_opening_page.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.spell_facts'`
- `tests/lab/test_spell_facts.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.spell_facts'`

- [ ] **Step 3: Write the code**

The night page passes the boss's sentences to its opening. The test that sees it on a real boss's file
comes with the sentences, in Task 8.

Modify `src/wowperf/lab/boss.py`:

````diff
--- a/src/wowperf/lab/boss.py
+++ b/src/wowperf/lab/boss.py
@@ -25,6 +25,7 @@ from wowperf.lab.level import read_level
 from wowperf.lab.nights import NightFacts
 from wowperf.lab.pages.render import render_boss_page
 from wowperf.lab.sections import read_mechanics
+from wowperf.lab.spell_facts import read_mobs, read_spells
 from wowperf.lab.store import StoreError, connect
 from wowperf.lab.wipe_calls import Suicide
 
@@ -91,7 +92,8 @@ def read_boss(
     con: Connection, choice: BossChoice, rules: BossRules = NO_BOSS_RULES
 ) -> BossRows:
     """Everything the page draws for the boss at the chosen difficulty, over every report.
-    Each mechanic is read under the boss's file in `rules`, as it is now."""
+    Each mechanic is read under the boss's file in `rules`, as it is now, and so are the
+    sentences on its spells and its monsters."""
     scope = [choice.encounter_id, choice.difficulty]
     # Each query names its columns after the fields of the facts it fills.
     nights = records(
@@ -171,6 +173,9 @@ def read_boss(
         mechanics=read_mechanics(
             con, rules, choice.encounter_id, choice.difficulty, SCOPE, scope
         ),
+        spells=read_spells(con, SCOPE, scope),
+        mobs=read_mobs(con, SCOPE, scope),
+        glossary=rules.glossary_for(choice.encounter_id),
     )
 
 
````

Modify `src/wowperf/lab/boss_model.py`:

````diff
--- a/src/wowperf/lab/boss_model.py
+++ b/src/wowperf/lab/boss_model.py
@@ -34,10 +34,12 @@ from wowperf.lab.figures import (
     share,
     spread,
 )
+from wowperf.lab.glossary import NO_GLOSSARY, Glossary
 from wowperf.lab.night_model import Tick, at_left, ticks
 from wowperf.lab.nights import Night, NightFacts, name_nights
 from wowperf.lab.reach import Outcome
 from wowperf.lab.sections import MechanicFacts, MechanicSection, section
+from wowperf.lab.spell_facts import Mob, MobFacts, Spell, SpellFacts, mob_tips, spell_tips
 
 
 class ReachFacts(Frozen):
@@ -199,7 +201,7 @@ class BossRows(Frozen):
 
     `reads_falls` is whether any of its pulls was read under a rule that reads falls. The
     rows of part 3b default to none, so that a page built without them states no add, and
-    `level` defaults to no kill loaded.
+    `level` defaults to no kill loaded. `spells` and `mobs` are read over our own pulls.
     """
 
     encounter_id: int
@@ -217,6 +219,9 @@ class BossRows(Frozen):
     player_damage: tuple[PlayerDamageFacts, ...] = ()
     level: LevelRows = LevelRows()
     mechanics: tuple[MechanicFacts, ...] = ()
+    spells: tuple[SpellFacts, ...] = ()
+    mobs: tuple[MobFacts, ...] = ()
+    glossary: Glossary = NO_GLOSSARY
 
 
 # --- The nights and their heads
@@ -749,6 +754,7 @@ class KillerCell(Frozen):
 
 class KillerLine(Frozen):
     ability: str | None
+    ability_id: int | None
     is_fall: bool
     is_rest: bool
     cells: tuple[KillerCell, ...]
@@ -862,13 +868,15 @@ def _killers(
             key,
         ),
     )
-    rows = [(_killer_name(keyed[key]), key == FALL_KEY, False, keyed[key]) for key in kept]
+    rows: list[tuple[str | None, _KillerKey | None, list[list[CountedDeathFacts]]]] = [
+        (_killer_name(keyed[key]), key, keyed[key]) for key in kept
+    ]
     rest = [
         [death for key, parts in keyed.items() if key not in kept for death in parts[index]]
         for index in range(len(pulls))
     ]
     if any(rest):
-        rows.append((None, False, True, rest))
+        rows.append((None, None, rest))
     largest = max(
         (
             len(part) / total
@@ -881,8 +889,9 @@ def _killers(
     return tuple(
         KillerLine(
             ability=ability,
-            is_fall=is_fall,
-            is_rest=is_rest,
+            ability_id=None if key in (None, FALL_KEY, UNNAMED_KEY) else key[1],
+            is_fall=key == FALL_KEY,
+            is_rest=key is None,
             cells=tuple(
                 _killer_cell(part, total, count, largest or 1.0, f"tip-{prefix}{line}-n{index}")
                 for index, (count, part, total) in enumerate(
@@ -890,7 +899,7 @@ def _killers(
                 )
             ),
         )
-        for line, (ability, is_fall, is_rest, parts) in enumerate(rows)
+        for line, (ability, key, parts) in enumerate(rows)
     )
 
 
@@ -1940,7 +1949,10 @@ def _level(rows: BossRows, nights: Sequence[Night], types: Sequence[AddType]) ->
 class BossPage(Frozen):
     """The page. `wide_nights` are the nights « Les joueurs » and « Les adds » show, the
     latest, and `left_out` counts the others; everything else shows every one of `nights`.
-    `classes` are the classes of death a legend of the page shows, each explained once."""
+    `classes` are the classes of death a legend of the page shows, each explained once.
+    `spells` and `mobs` hold the tooltip of each ability and monster the page names, by its
+    id, where there is something to say; `reviewed` is the day the owner last read the
+    boss's sentences, None where it has none."""
 
     encounter_id: int
     boss: str
@@ -1960,6 +1972,9 @@ class BossPage(Frozen):
     adds: Adds
     damage: Damage
     level: Level
+    spells: dict[int, Spell]
+    mobs: dict[int, Mob]
+    reviewed: str | None
     mechanics: tuple[MechanicSection, ...] = ()
 
 
@@ -1985,6 +2000,26 @@ def _shown_classes(killing: Killing, level: Level) -> tuple[DeathClass, ...]:
     return tuple(each for each in CLASS_ORDER if each in shown)
 
 
+def _killing_spells(killing: Killing, level: Level) -> dict[int, str]:
+    """The abilities our table of killers names, or the one facing the kills."""
+    others = () if level.deaths is None else level.deaths.killers
+    return {
+        line.ability_id: line.ability
+        for line in (*killing.killers, *others)
+        if line.ability_id is not None and line.ability is not None
+    }
+
+
+def _named_mobs(adds: Adds, damage: Damage, level: Level) -> dict[int, str | None]:
+    """The monsters a heading or a row of the page names: the adds, the targets, and those
+    only the kills met."""
+    named: tuple[AddType | LevelAddType | AddName | TargetLine, ...] = (
+        *adds.types, *level.adds, *level.kill_only,
+        *(target for table in (*damage.raid, *level.damage) for target in table.targets),
+    )
+    return {each.game_id: each.name for each in named}
+
+
 def build_boss_page(rows: BossRows) -> BossPage:
     nights = name_nights(rows.nights)
     groups = _by_night(nights, rows.pulls)
@@ -1992,6 +2027,10 @@ def build_boss_page(rows: BossRows) -> BossPage:
     adds = _adds(groups, rows.adds, axis_ms)
     killing = _killing(groups, rows.deaths, rows.reads_falls)
     level = _level(rows, nights, adds.types)
+    damage = _damage(
+        groups, rows.phase_time, rows.targets, rows.player_damage, rows.players,
+        frozenset(life.game_id for life in rows.adds),
+    )
     return BossPage(
         encounter_id=rows.encounter_id,
         boss=rows.boss,
@@ -2009,10 +2048,14 @@ def build_boss_page(rows: BossRows) -> BossPage:
         roles=_roles(groups, rows.players, rows.deaths),
         reads_falls=rows.reads_falls,
         adds=adds,
-        damage=_damage(
-            groups, rows.phase_time, rows.targets, rows.player_damage, rows.players,
-            frozenset(life.game_id for life in rows.adds),
-        ),
+        damage=damage,
         level=level,
+        spells=spell_tips(
+            _killing_spells(killing, level), rows.spells,
+            ((death.killing_ability_id, death.death_class) for death in rows.deaths),
+            rows.glossary,
+        ),
+        mobs=mob_tips(_named_mobs(adds, damage, level), rows.mobs, rows.glossary),
+        reviewed=rows.glossary.reviewed,
         mechanics=_sections(rows.mechanics, [night.report_code for night in nights]),
     )
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -24,6 +24,7 @@ from wowperf.lab.notes import Note, NoteStatus, check_figures, note_path, read_n
 from wowperf.lab.opening_model import build_opening
 from wowperf.lab.pages.render import render_night_page
 from wowperf.lab.sections import read_mechanics
+from wowperf.lab.spell_facts import read_spells
 from wowperf.lab.store import StoreError, connect
 
 OURS = "report_code = ? AND side = 'ours' AND encounter_id = ? AND difficulty = ?"
@@ -118,7 +119,8 @@ def read_night(
 
     The wipe-call rule is read from that first pull too: one load reads a whole
     report under one data file, so every pull of the boss carries the same rule.
-    Each mechanic is read under the boss's file in `rules`, as it is now.
+    Each mechanic is read under the boss's file in `rules`, as it is now, and so are the
+    sentences on its spells.
     """
     first = con.execute(
         "SELECT difficulty, report_start_ms, wipe_call_suicide, wipe_call_lead_ms FROM fights "
@@ -162,6 +164,8 @@ def read_night(
         left_out=tuple(int(row["fight_id"]) for row in left_out),
         suicide=suicide, lead_ms=lead_ms,
         mechanics=read_mechanics(con, rules, boss.encounter_id, difficulty, OURS, scope),
+        spells=read_spells(con, OURS, scope),
+        glossary=rules.glossary_for(boss.encounter_id),
     )
 
 
@@ -241,7 +245,7 @@ def write_night_page(
     note = read_note(source)
     if note is not None:
         check_figures(source, note, {reading.key: reading for reading in measures.readings})
-    opening = build_opening(measures, earlier, note, previous)
+    opening = build_opening(measures, earlier, note, previous, rows.glossary)
     path = out / f"{name}.html"
     path.write_text(render_night_page(build_night_page(rows), opening), encoding="utf-8")
     return NightPageFile(
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -1,7 +1,7 @@
 # ABOUTME: The night page's view model, and the pure builder that fills it from the lab's rows.
 # ABOUTME: Python computes and formats every figure; the template writes every sentence, in French.
 
-from collections.abc import Sequence
+from collections.abc import Mapping, Sequence
 from datetime import UTC, datetime
 
 from wowperf.domain.analysis.death_kinds import ONE_HIT_SHARE, WINDOW_MS, WINDOW_SHARE
@@ -35,8 +35,10 @@ from wowperf.lab.falls import (
     LossReason,
 )
 from wowperf.lab.figures import Spread, clock, percent_text, seconds_text, share, spread
+from wowperf.lab.glossary import NO_GLOSSARY, Glossary
 from wowperf.lab.nights import REPORT_URL
 from wowperf.lab.sections import MechanicFacts, MechanicSection, section
+from wowperf.lab.spell_facts import Spell, SpellFacts, spell_tips
 from wowperf.lab.wipe_calls import Suicide
 
 TICK_MS = 60_000
@@ -133,6 +135,8 @@ class NightRows(Frozen):
     suicide: Suicide | None
     lead_ms: int | None
     mechanics: tuple[MechanicFacts, ...] = ()
+    spells: tuple[SpellFacts, ...] = ()
+    glossary: Glossary = NO_GLOSSARY
 
 
 class Mark(Frozen):
@@ -143,6 +147,7 @@ class Mark(Frozen):
     clock: str
     player: str
     ability: str | None
+    ability_id: int | None
     is_loss: bool
     hit_share: int | None
     window_share: int | None
@@ -167,6 +172,7 @@ class PullRow(Frozen):
 
 class KillerRow(Frozen):
     ability: str | None
+    ability_id: int | None
     is_fall: bool
     deaths: int
     width: float
@@ -191,7 +197,9 @@ class KeyFigures(Frozen):
 
 
 class NightPage(Frozen):
-    """The page, every figure formatted; its stated rules come from the code applying them."""
+    """The page, every figure formatted; its stated rules come from the code applying them.
+    `spells` holds the tooltip of each killing ability by its id, and `reviewed` the day the
+    owner last read the boss's sentences, None where it has none."""
 
     report_code: str
     report_link: str
@@ -217,6 +225,8 @@ class NightPage(Frozen):
     look_back_seconds: int
     cascade_percent: int
     cascade_seconds: str
+    spells: dict[int, Spell]
+    reviewed: str | None
     mechanics: tuple[MechanicSection, ...] = ()
 
 
@@ -235,6 +245,7 @@ def _marks(pull: PullFacts, deaths: Sequence[DeathFacts], axis_ms: int) -> tuple
             clock=clock(death.at_ms),
             player=death.player,
             ability=death.ability,
+            ability_id=death.ability_id,
             is_loss=death.is_loss,
             hit_share=share(death.killing_hit, death.max_hit_points),
             window_share=share(death.window_damage, death.max_hit_points),
@@ -294,11 +305,12 @@ def _killer_rows(deaths: Sequence[DeathFacts]) -> tuple[KillerRow, ...]:
     )
     return tuple(
         KillerRow(
-            ability=killed[0].ability, is_fall=is_fall, deaths=len(killed),
+            ability=killed[0].ability, ability_id=ability_id, is_fall=is_fall,
+            deaths=len(killed),
             width=at_left(len(killed), largest),
             classes=classes_found(death.death_class for death in killed),
         )
-        for (is_fall, _), killed in ordered
+        for (is_fall, ability_id), killed in ordered
     )
 
 
@@ -378,6 +390,15 @@ def key_figures(pulls: Sequence[PullFacts], deaths: Sequence[DeathFacts]) -> Key
     )
 
 
+def _killing_spells(deaths: Sequence[DeathFacts]) -> Mapping[int, str]:
+    """Every ability the page names as what killed, by id."""
+    return {
+        death.ability_id: death.ability
+        for death in deaths
+        if death.ability_id is not None and death.ability is not None
+    }
+
+
 def build_night_page(rows: NightRows) -> NightPage:
     pulls = sorted(rows.pulls, key=lambda pull: pull.start_ms)
     axis_ms = max((pull.end_ms - pull.start_ms for pull in pulls), default=0) or 1
@@ -415,6 +436,11 @@ def build_night_page(rows: NightRows) -> NightPage:
         look_back_seconds=LOOK_BACK_MS // 1000,
         cascade_percent=round(100 * CASCADE_ROSTER_SHARE),
         cascade_seconds=seconds_text(CASCADE_HALF_WINDOW_MS),
+        spells=spell_tips(
+            _killing_spells(rows.deaths), rows.spells,
+            ((death.ability_id, death.death_class) for death in rows.deaths), rows.glossary,
+        ),
+        reviewed=rows.glossary.reviewed,
         mechanics=_sections(
             rows, {pull.fight_id: attempt for attempt, pull in enumerate(pulls, start=1)}
         ),
````

Modify `src/wowperf/lab/opening_model.py`:

````diff
--- a/src/wowperf/lab/opening_model.py
+++ b/src/wowperf/lab/opening_model.py
@@ -7,6 +7,7 @@ from collections.abc import Mapping, Sequence
 from wowperf.domain.base import Frozen
 from wowperf.lab.base_measures import ABILITY_DEATHS, ABILITY_ROWS
 from wowperf.lab.figures import Spread
+from wowperf.lab.glossary import NO_GLOSSARY, Glossary
 from wowperf.lab.measures import (
     BEST,
     CHANCE_PERCENT,
@@ -26,6 +27,9 @@ VERDICTS = (Verdict.BETTER, Verdict.WORSE, Verdict.UNCLEAR, None)
 PHASE_TIME = re.compile(r"phase\.(\d+)\.time")
 """The key of the time held in a phase, as `lab/base_measures.py` writes it."""
 
+KILLING_ABILITY = re.compile(r"death\.(?:\d+\.)?(\d+)")
+"""The key of one ability's deaths, in a phase or none, as `lab/base_measures.py` writes it."""
+
 
 class Earlier(Frozen):
     """A night before the page's, and its value of each of the header's figures."""
@@ -73,8 +77,9 @@ class Opening(Frozen):
     `nights` ends on the page's own. `earlier` is the nights before it, the nearest first.
     Without a note, `status` and `headline` are None and the page opens on the boss's name.
     `unread` counts the pulls of `nights` that a mechanic's measures leave out.
-    `tips` is every measure drawn, each with one tooltip however often it is named. The four
-    last fields are the rules' own figures, for the method to state."""
+    `tips` is every measure drawn, each with one tooltip however often it is named, and
+    `sentences` says what the ability does whose deaths a measure counts, by the measure's
+    key. The four last fields are the rules' own figures, for the method to state."""
 
     nights: tuple[Night, ...]
     kills: int
@@ -87,6 +92,7 @@ class Opening(Frozen):
     followed: tuple[Followed, ...]
     groups: tuple[Group, ...]
     tips: tuple[Reading, ...]
+    sentences: dict[str, str]
     unread: tuple[Unread, ...]
     deals: str = f"{DEALS:,}".replace(",", "\u00a0")
     chance_percent: int = CHANCE_PERCENT
@@ -103,6 +109,17 @@ def _is_passed(measure: str | None, readings: Mapping[str, Reading]) -> bool:
     return found is not None and f"phase.{found[1]}.reached" in readings
 
 
+def _sentences(readings: Sequence[Reading], glossary: Glossary) -> dict[str, str]:
+    """What the ability does whose deaths a measure counts, where the glossary says it."""
+    found = {}
+    for reading in readings:
+        killing = KILLING_ABILITY.fullmatch(reading.key)
+        sentence = None if killing is None else glossary.spell(int(killing[1]))
+        if sentence is not None:
+            found[reading.key] = sentence
+    return found
+
+
 def _middle(figure: Spread | None) -> str:
     return "—" if figure is None else figure.median
 
@@ -124,10 +141,12 @@ def build_opening(
     earlier: Sequence[KeyFigures],
     note: Note | None,
     previous: Note | None,
+    glossary: Glossary = NO_GLOSSARY,
 ) -> Opening:
     """The opening of a night's page. `earlier` holds the header's figures of each night of
     `measures` before the last, in their order. `note` is tonight's, its figures checked
-    against `measures`, and `previous` the validated note of the night before."""
+    against `measures`, and `previous` the validated note of the night before. `glossary` is
+    what the boss's file says of its spells."""
     readings = {reading.key: reading for reading in measures.readings}
     judged = [reading for reading in measures.readings if reading.key != BEST]
     summary = () if note is None else pieces(note.summary, readings)
@@ -151,6 +170,7 @@ def build_opening(
     named = {piece.key for text in (summary, *(point.why for point in work)) for piece in text}
     named |= {point.reading.key for point in work if point.reading is not None}
     named |= {point.reading.key for point in followed if point.reading is not None}
+    tips = tuple(r for r in measures.readings if r.key != BEST or r.key in named)
     return Opening(
         nights=measures.nights,
         kills=measures.kills,
@@ -169,6 +189,7 @@ def build_opening(
             for verdict in VERDICTS
             if (found := tuple(r for r in judged if r.verdict is verdict))
         ),
-        tips=tuple(r for r in measures.readings if r.key != BEST or r.key in named),
+        tips=tips,
+        sentences=_sentences(tips, glossary),
         unread=measures.unread,
     )
````

Modify `src/wowperf/lab/pages/boss.html.j2`:

````diff
--- a/src/wowperf/lab/pages/boss.html.j2
+++ b/src/wowperf/lab/pages/boss.html.j2
@@ -109,7 +109,7 @@
 <thead><tr><th>Capacité</th>{% for night in page.nights %}<th class="num">{{ kit.night_label(night) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for killer in page.killing.killers %}
-<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</td>{% for cell in killer.cells %}<td class="num"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }}<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par pull</small>{% endif %}</td>{% endfor %}</tr>
+<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ kit.spell(killer.ability or "capacité non nommée", killer.ability_id, page.spells) }}{% endif %}</td>{% for cell in killer.cells %}<td class="num"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }}<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par pull</small>{% endif %}</td>{% endfor %}</tr>
 {% else %}
 <tr><td colspan="{{ 1 + page.nights|length }}">Aucune mort comptée.</td></tr>
 {% endfor %}
@@ -150,7 +150,7 @@
 {% macro wave_heads(unit, stop, confidence) %}{% set shown = " " ~ kit.badge(confidence) if confidence else "" %}<th class="num">{{ kit.ask("Arrivés par " ~ unit, "tip-h-arrived", stop) }}{{ shown }}</th><th class="num">{{ kit.ask("Tués avant la " ~ ("perte" if unit == "pull" else "fin"), "tip-h-killed", stop) }}{{ shown }}</th><th class="num">{{ kit.ask("Moment d'arrivée", "tip-h-arrival", stop) }}{{ shown }}</th><th class="num">{{ kit.ask("Temps pour les tuer", "tip-h-life", stop) }}{{ shown }}</th>{% endmacro %}
 {% for kind in page.adds.types %}
 <div class="card scroll" id="add-{{ loop.index0 }}">
-<h3>{{ kit.add_label(kind) }} · {{ kind.arrived }} arrivé{{ "s" if kind.arrived > 1 else "" }} avant la perte sur toutes les soirées {{ kit.badge("derived") }}{% if kind.after_loss %} <small class="note">et {{ kind.after_loss }} après elle, hors du tableau</small>{% endif %}</h3>
+<h3>{{ kit.mob(kind, page.mobs) }} · {{ kind.arrived }} arrivé{{ "s" if kind.arrived > 1 else "" }} avant la perte sur toutes les soirées {{ kit.badge("derived") }}{% if kind.after_loss %} <small class="note">et {{ kind.after_loss }} après elle, hors du tableau</small>{% endif %}</h3>
 {% if kind.waves %}
 <table>
 <thead>
@@ -189,7 +189,7 @@
 <thead><tr><th>Cible</th>{% for night in page.nights %}<th class="num">{{ kit.night_label(night) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for target in table.targets %}
-<tr><td>{{ kit.add_label(target) }}{% if target.part_of_boss %} <small class="note">(boss)</small>{% endif %}</td>{% for cell in target.cells %}<td class="num"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.rate %}{{ kit.value(cell.rate.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
+<tr><td>{{ kit.mob(target, page.mobs) }}{% if target.part_of_boss %} <small class="note">(boss)</small>{% endif %}</td>{% for cell in target.cells %}<td class="num"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.rate %}{{ kit.value(cell.rate.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
 {% endfor %}
 </tbody>
 </table>
@@ -262,7 +262,7 @@
 <p class="note">Les types et les vagues de « Les adds », alignés par numéro de vague. Tués : avant la perte pour nous, avant la fin pour les kills. « — » : une vague que la colonne n'atteint pas.</p>
 {% for kind in level.adds %}
 <div class="card scroll">
-<h3>{{ kit.add_label(kind) }}, vague par vague</h3>
+<h3>{{ kit.mob(kind, page.mobs) }}, vague par vague</h3>
 <table>
 <thead>
 <tr><th rowspan="2">Vague</th>{% for column in level.columns %}<th colspan="4">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr>
@@ -279,7 +279,7 @@
 <p class="note">Aucun add arrivé avant la perte d'un de nos pulls ni avant la fin d'un kill.</p>
 {% endfor %}
 {% if level.kill_only %}
-<p class="note">Seuls les kills rencontrent aussi : {% for kind in level.kill_only %}{{ kit.add_label(kind) }}{{ ", " if not loop.last else "." }}{% endfor %}</p>
+<p class="note">Seuls les kills rencontrent aussi : {% for kind in level.kill_only %}{{ kit.mob(kind, page.mobs) }}{{ ", " if not loop.last else "." }}{% endfor %}</p>
 {% endif %}
 <p class="note">Les dégâts par cible et par phase, par les règles de « Dégâts par cible et par phase » : une phase compte pour un pull ou un kill qui y a passé au moins {{ page.damage.floor }} secondes, les parties du boss d'abord.</p>
 {% for table in level.damage %}
@@ -290,7 +290,7 @@
 <thead><tr><th>Cible</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for target in table.targets %}
-<tr><td>{{ kit.add_label(target) }}{% if target.part_of_boss %} <small class="note">(boss)</small>{% endif %}</td>{% for cell in target.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.rate %}{{ kit.value(cell.rate.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
+<tr><td>{{ kit.mob(target, page.mobs) }}{% if target.part_of_boss %} <small class="note">(boss)</small>{% endif %}</td>{% for cell in target.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.rate %}{{ kit.value(cell.rate.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
 {% endfor %}
 </tbody>
 </table>
@@ -319,7 +319,7 @@
 <thead><tr><th>Capacité</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for killer in deaths.killers %}
-<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</td>{% for cell in killer.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }}<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par {{ "pull" if level.columns[loop.index0].night else "kill" }}</small>{% endif %}</td>{% endfor %}</tr>
+<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ kit.spell(killer.ability or "capacité non nommée", killer.ability_id, page.spells) }}{% endif %}</td>{% for cell in killer.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }}<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par {{ "pull" if level.columns[loop.index0].night else "kill" }}</small>{% endif %}</td>{% endfor %}</tr>
 {% else %}
 <tr><td colspan="{{ 1 + level.columns|length }}">Aucune mort.</td></tr>
 {% endfor %}
@@ -346,6 +346,7 @@
 <li><b>Courbe.</b> À chaque seconde, la part des pulls perdus ou gagnés d'une soirée encore debout ; un pull perdu à 3,5 secondes est encore debout à 3 et tombé à 4. Un kill reste debout jusqu'au bout.</li>
 <li><b>Comment une mort arrive.</b> Mécanique mortelle : l'excès de dégâts du coup fatal dépasse à lui seul une vie entière. One-shot : ce coup, absorbé et excès compris, fait au moins {{ class_rules.one_hit_percent }} % d'une vie. Les autres sont rangées selon le temps qu'ont mis à partir les derniers {{ class_rules.window_percent }} % d'une vie, arrondi au dixième de seconde. Indéterminé : le journal ne donne pas de quoi juger. Ce temps dit à quelle vitesse la mort est venue, pas si elle pouvait être évitée.</li>
 <li><b>Ce qui tue.</b> Les morts comptées de chaque soirée par capacité, une capacité étant reconnue par son identifiant d'un rapport à l'autre. Sa ligne apparaît dès qu'elle fait {{ page.killing.killer_percent }} % des morts comptées d'une soirée.</li>
+{{ kit.tooltips_method(page.reviewed, true) }}
 <li><b>Joueurs.</b> Morts par pull : les morts comptées sur les pulls joués. Fois mort en premier : les pulls dont sa mort est la première, quand elle compte. Défensif prêt, pas utilisé : un défensif du joueur prêt et non pressé à sa mort, en supposant les temps de recharge de la liste du projet.</li>
 <li><b>Chiffres.</b> Un moment, ou un compte d'un pull : une médiane et sa plage. Pour comparer des soirées de tailles différentes : une part, ou un taux par pull, le total divisé par les pulls joués. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas.</li>
 <li><b>Adds.</b> Tout PNJ que le journal ne marque pas comme boss. Un PNJ qui porte le nom d'un boss de la soirée n'est pas un add non plus. Un add arrive au premier signe qu'en donne le journal : un coup qu'on lui porte, un sort qu'il lance, un coup qu'il nous porte ; il meurt à sa mort dans le journal. Un add qui ne fait ni ne subit rien n'apparaît pas, et un add que le journal ne montre qu'à sa mort n'est pas compté. Tué avant la perte : mort au plus tard à la perte de son pull, ou à sa fin sur un kill et sur un reset.</li>
@@ -369,6 +370,8 @@
 <footer class="band alt"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab boss</code>, depuis la base locale du lab.</p></div></footer>
 <div class="tips">
 {{ kit.class_tips(page.classes) }}
+{{ kit.spell_tips(page.spells) }}
+{{ kit.mob_tips(page.mobs) }}
 {% call kit.tip("tip-h-lost") %}Les pulls arrivés à leur perte : la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, ou l'appel du wipe sur un boss qui le lit.{% endcall %}
 {% call kit.tip("tip-h-reset") %}Un wipe abandonné avant sa perte, compté à part.{% endcall %}
 {% call kit.tip("tip-h-best") %}Le pull perdu dont la perte vient le plus tard dans la soirée.{% endcall %}
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -15,6 +15,10 @@
 {% macro hits(speed) %}{{ speed.hits }} coup{% if speed.hits != 1 %}s {% if speed.took %}en {{ speed.took }} s{% else %}au même instant{% endif %}{% endif %}{% endmacro %}
 {% macro how(mark) %}{% if mark.speed %}{{ hits(mark.speed) }}{% else %}{{ class_label(mark.death_class) }}{% if mark.death_class in ("scripted", "one_shot") and mark.hit_share is not none %}, {{ mark.hit_share }} % d'une vie{% endif %}{% endif %}{% endmacro %}
 {% macro ability_label(ability, death_class) %}{% if ability %}{{ ability }}{% elif death_class == "fall" %}aucun coup fatal nommé{% else %}capacité non nommée{% endif %}{% endmacro %}
+{% macro icon(address) %}{% if address %}<i class="ic" style="background-image:url({{ address }})"></i>{% endif %}{% endmacro %}
+{% macro spell(name, ability_id, spells) %}{% set known = spells.get(ability_id) %}{% if known %}<span class="q" tabindex="0" data-tip="{{ known.tip_id }}">{{ icon(known.icon) }}{{ name }}</span>{% else %}{{ name }}{% endif %}{% endmacro %}
+{% macro spell_tips(spells) %}{% for each in spells.values() %}{% call tip(each.tip_id) %}<b>{{ icon(each.icon) }}{{ each.name }}</b>{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.caster %}<br>Lancé par {{ each.caster }}{% elif each.many_casters %}<br>Lancé par plusieurs monstres{% endif %}{% if each.share is not none %}<br>Un coup direct prend {% if each.share >= 100 %}une vie entière{% else %}{{ each.share }} % d'une vie en médiane, et {% if each.high_share >= 100 %}une vie entière{% else %}au moins {{ each.high_share }} %{% endif %} une fois sur dix{% endif %}{% endif %}{% if each.over_time %}<br>Blesse {{ "aussi " if each.share is not none }}sur la durée{% endif %}{% if each.deaths %}<br>{{ each.deaths }} mort{{ "s" if each.deaths > 1 }} comptée{{ "s" if each.deaths > 1 }}<br>{{ class_line(each.classes) }}{% endif %}{% endcall %}{% endfor %}{% endmacro %}
+{% macro tooltips_method(reviewed, mobs=false) %}<li><b>Infobulles.</b> Un sort{{ " ou un monstre" if mobs }} souligné en pointillés s'explique à la souris ou au clavier. {% if reviewed %}Les phrases sont écrites à la main, dans le fichier du boss, et relues le {{ reviewed }}.{% else %}Personne n'a encore écrit de phrase pour les sorts de ce boss.{% endif %} Le reste est lu sur les pulls de la page, jusqu'à la perte de chacun. La part d'une vie est celle d'un coup direct, absorbé et excès compris, sur les coups dont le journal porte la vie du joueur ; les dégâts sur la durée n'y comptent pas.{% if mobs %} Un monstre tue quand le journal le nomme comme l'auteur du coup fatal.{% endif %}</li>{% endmacro %}
 {% macro ordinal(n) %}{{ "1re" if n == 1 else n ~ "e" }}{% endmacro %}
 {% macro difficulty(n) %}{% if n == 3 %}Normal{% elif n == 4 %}Héroïque{% elif n == 5 %}Mythique{% else %}difficulté {{ n }}{% endif %}{% endmacro %}
 {% macro consumable_label(name) %}{% if name == "health potion" %}potion de soins{% elif name == "healthstone" %}pierre de soins{% else %}{{ name }}{% endif %}{% endmacro %}
@@ -33,6 +37,8 @@
 {% macro line_chart(lines, strips, rules) %}<div class="lc"><svg class="lcs" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{% for line in lines %}<polyline class="cv nt-{{ line.night.tone }}" points="{{ line.points }}"/>{% endfor %}</svg>{% for rule in rules %}<span class="rule" style="left:{{ rule.left }}%"></span>{% endfor %}{% for strip in strips %}<span class="xh" style="left:{{ strip.left }}%;width:{{ strip.width }}%" data-tip="{{ strip.tip_id }}"></span>{% endfor %}</div>{% endmacro %}
 {% macro dot_strip(row, rules) %}<span class="dtrk" style="height:{{ row.height }}px">{% for rule in rules %}<span class="rule" style="left:{{ rule.left }}%"></span>{% endfor %}{% for dot in row.dots %}<span class="nd nt-{{ row.night.tone }}" style="left:{{ dot.left }}%;top:{{ dot.top }}px" tabindex="0" role="img" aria-label="{{ pull_label(dot.pull) }}" data-tip="{{ dot.pull.tip_id }}"></span>{% endfor %}</span>{% endmacro %}
 {% macro add_label(kind) %}{{ kind.name or "PNJ sans nom" }}{% if kind.shares_name %} ({{ kind.game_id }}){% endif %}{% endmacro %}
+{% macro mob(kind, mobs) %}{% set known = mobs.get(kind.game_id) %}{% if known %}{{ ask(add_label(kind), known.tip_id) }}{% else %}{{ add_label(kind) }}{% endif %}{% endmacro %}
+{% macro mob_tips(mobs) %}{% for each in mobs.values() %}{% call tip(each.tip_id) %}<b>{{ each.name or "PNJ sans nom" }}</b>{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.arrived %}<br>{{ each.arrived }} arrivé{{ "s" if each.arrived > 1 }} avant la perte, sur {{ each.pulls }} pull{{ "s" if each.pulls > 1 }}<br>Première vague à {{ each.first }}, en médiane<br>{% if each.killed %}{{ each.killed }} tué{{ "s" if each.killed > 1 }}{% else %}Aucun tué{% endif %} avant la perte{% endif %}{% if each.ability %}<br>Tue surtout avec {{ each.ability }} : {{ each.ability_deaths }} mort{{ "s" if each.ability_deaths > 1 }}{% endif %}{% endcall %}{% endfor %}{% endmacro %}
 {% macro spread_text(spread) %}{% if spread.low == spread.high %}{{ spread.median }}{% else %}médiane {{ spread.median }}, de {{ spread.low }} à {{ spread.high }}{% endif %}{% endmacro %}
 {% macro lane_chart(lanes) %}<div class="lanes">{% for lane in lanes %}<div class="wl lane"><span>{{ lane.pull.night.label }} · pull {{ lane.pull.rank }}</span><span class="ln" style="height:{{ lane.height }}px">{% if lane.loss_left is not none %}<span class="lx" style="left:{{ lane.loss_left }}%"></span>{% endif %}{% for bar in lane.bars %}<span class="ab nt-{{ lane.pull.night.tone }}" style="left:{{ bar.left }}%;width:{{ bar.width }}%;top:{{ bar.top }}px" data-tip="{{ bar.tip_id }}"></span>{% endfor %}</span><span class="r">{{ outcome_label(lane.pull.outcome) }} à {{ lane.pull.clock }}</span></div>{% endfor %}</div>{% endmacro %}
 {% macro multiples(panels, rules) %}<div class="sm">{% for panel in panels %}<figure class="smp"><figcaption>{{ night_label(panel.night) }}</figcaption><div class="smb">{% for rule in rules %}<span class="hr" style="bottom:{{ rule.left }}%"></span>{% endfor %}{% for point in panel.points %}<span class="mp o-{{ point.pull.outcome }} nt-{{ panel.night.tone }}" style="left:{{ point.left }}%;bottom:{{ point.bottom }}%" tabindex="0" role="img" aria-label="{{ pull_label(point.pull) }}" data-tip="{{ point.pull.tip_id }}"></span>{% endfor %}</div></figure>{% endfor %}</div>{% endmacro %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -56,7 +56,7 @@
 <div class="card chart" id="tueurs">
 <h3>Ce qui tue avant la perte {{ kit.badge("derived") }}</h3>
 {% for killer in page.killers %}
-<div class="kr"><span>{% if killer.is_fall %}Chute, aucun coup fatal nommé{% else %}{{ killer.ability or "Capacité non nommée" }}{% endif %}</span><span>{{ kit.class_bar(killer.classes, killer.width) }}</span><b>{{ killer.deaths }}</b></div>
+<div class="kr"><span>{% if killer.is_fall %}Chute, aucun coup fatal nommé{% else %}{{ kit.spell(killer.ability or "Capacité non nommée", killer.ability_id, page.spells) }}{% endif %}</span><span>{{ kit.class_bar(killer.classes, killer.width) }}</span><b>{{ killer.deaths }}</b></div>
 {% else %}
 <p class="note">Aucune mort comptée.</p>
 {% endfor %}
@@ -67,7 +67,7 @@
 <thead><tr><th>Pull</th><th class="num">Durée {{ kit.badge("measured") }}</th><th>Issue {{ kit.badge("measured") }}</th><th class="num">{{ kit.ask("Morts comptées", "tip-h-counted") }} {{ kit.badge("derived") }}</th><th class="num">{{ kit.ask("Perdu à", "tip-h-lost") }} {{ kit.badge("derived") }}</th><th>Première mort {{ kit.badge("measured") }}</th><th>Tué par {{ kit.badge("measured") }}</th><th>{{ kit.ask("Comment", "tip-h-how") }} {{ kit.badge("derived") }}</th></tr></thead>
 <tbody>
 {% for pull in page.pulls %}
-<tr data-tip="{{ pull.tip_id }}"><td data-l="Pull"><a href="{{ pull.link }}">{{ pull.attempt }}</a></td><td class="num" data-l="Durée">{{ pull.duration }}</td><td data-l="Issue">{% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}</td><td class="num" data-l="Morts comptées">{{ kit.value(pull.deaths_before_loss) }}</td><td class="num" data-l="Perdu à">{% if pull.lost_clock %}{{ pull.lost_clock }}{% if pull.loss_reason == "wipe_call" %} (appel){% elif pull.loss_reason == "fourth_death" %} ({{ kit.ordinal(page.call_deaths) }} mort){% endif %}{% else %}—{% endif %}</td>{% if pull.marks %}{% set first = pull.marks[0] %}<td data-l="Première mort">{{ first.clock }} {{ first.player }}</td><td data-l="Tué par">{{ kit.ability_label(first.ability, first.death_class) }}</td><td data-l="Comment"><i class="sw k-{{ first.death_class }}"></i>{{ kit.how(first) }}</td>{% else %}<td data-l="Première mort">—</td><td data-l="Tué par">—</td><td data-l="Comment">—</td>{% endif %}</tr>
+<tr data-tip="{{ pull.tip_id }}"><td data-l="Pull"><a href="{{ pull.link }}">{{ pull.attempt }}</a></td><td class="num" data-l="Durée">{{ pull.duration }}</td><td data-l="Issue">{% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}</td><td class="num" data-l="Morts comptées">{{ kit.value(pull.deaths_before_loss) }}</td><td class="num" data-l="Perdu à">{% if pull.lost_clock %}{{ pull.lost_clock }}{% if pull.loss_reason == "wipe_call" %} (appel){% elif pull.loss_reason == "fourth_death" %} ({{ kit.ordinal(page.call_deaths) }} mort){% endif %}{% else %}—{% endif %}</td>{% if pull.marks %}{% set first = pull.marks[0] %}<td data-l="Première mort">{{ first.clock }} {{ first.player }}</td><td data-l="Tué par">{{ kit.spell(kit.ability_label(first.ability, first.death_class), first.ability_id, page.spells) }}</td><td data-l="Comment"><i class="sw k-{{ first.death_class }}"></i>{{ kit.how(first) }}</td>{% else %}<td data-l="Première mort">—</td><td data-l="Tué par">—</td><td data-l="Comment">—</td>{% endif %}</tr>
 {% endfor %}
 </tbody>
 </table>
@@ -147,6 +147,7 @@
 <li><b>Appel du wipe.</b> Une chute est dans une cascade quand au moins {{ page.cascade_percent }} % du roster du pull, arrondi au-dessus, meurt dans les {{ page.cascade_seconds }} secondes avant ou après elle, elle comprise. L'appel est la première des chutes qui sont dans une cascade, ou qui précèdent de {{ page.call_lead }} secondes au plus la première chute d'une cascade : certains sautent quelques secondes avant les autres. Sur ce boss, un pull est perdu à l'appel quand il vient au plus tard à la {{ kit.ordinal(page.call_deaths) }} mort, et la chute qui le date ne compte pas. Un kill n'a pas d'appel.</li>
 {% endif %}
 <li><b>Défensifs.</b> Chaque défensif est jugé à la mort. Utilisé dans les {{ page.run_up_seconds }} secondes qui la précèdent, il est encore actif au coup fatal, ou terminé avant ; sinon il est prêt, ou en recharge s'il avait servi trop récemment pour être revenu. Prêt et en recharge supposent les temps de recharge de la liste du projet, sans réduction de talent. Pas touché du pull : le joueur s'en sert dans un autre pull où il meurt, donc il l'avait sans doute, mais un talent peut changer d'un pull à l'autre. On ne sait pas : pressé sans que le journal dise s'il tenait encore, ou une recharge qui remonte avant le début du pull, où un usage aurait pu la vider. Un consommable n'est jugé que s'il a été bu dans le pull, et si sa recharge y tient entière.</li>
+{{ kit.tooltips_method(page.reviewed) }}
 <li><b>Chiffres.</b> Une médiane et sa plage, sur les pulls du boss à la difficulté de son premier pull. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas. Exploratoire : requête écrite en séance, non testée.</li>
 {% for section in page.mechanics if section.view is not none %}
 {% include section.name ~ "/night_method.html.j2" %}
@@ -175,6 +176,7 @@
 {% call kit.tip("tip-h-judged") %}Ses morts dans un pull où le journal le montre buvant une potion ou une pierre de soins, assez loin du début du pull pour savoir si elle était revenue.{% endcall %}
 {% endif %}
 {{ kit.class_tips(page.classes | map(attribute="death_class")) }}
+{{ kit.spell_tips(page.spells) }}
 {% for pull in page.pulls %}
 {% call kit.tip(pull.tip_id) %}<b>Pull {{ pull.attempt }}</b> · {{ pull.duration }} · {% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}{% if pull.lost_clock %}<br>{% if pull.loss_reason == "wipe_call" %}Wipe appelé à{% else %}Perdu à{% endif %} {{ pull.lost_clock }}{% endif %}{% for mark in pull.marks %}<br>{{ mark.clock }} {{ mark.player }} : {{ kit.ability_label(mark.ability, mark.death_class) }} ({{ kit.class_label(mark.death_class) | lower }}){% else %}<br>Aucune mort comptée{% endfor %}{% endcall %}
 {% for mark in pull.marks %}
````

Modify `src/wowperf/lab/pages/opening.html.j2`:

````diff
--- a/src/wowperf/lab/pages/opening.html.j2
+++ b/src/wowperf/lab/pages/opening.html.j2
@@ -92,6 +92,6 @@
 {% endmacro %}
 {% macro tips(opening) %}
 {% for reading in opening.tips %}
-{% call kit.tip(tip_id(reading.key)) %}<b>{{ reading.label }}</b> · {{ kit.badge_word(reading.badge) }} · {% if reading.better == "higher" %}mieux quand ça monte{% else %}mieux quand ça baisse{% endif %}{% for value in reading.nights %}<br>{{ opening.nights[loop.index0].label }} : {{ value or "pas de valeur" }}{% endfor %}{% if reading.kills %}<br>{{ opening.kills }} kills proches : {{ reading.kills }}{% endif %}{% if reading.verdict %}<br>{% if reading.chance %}Un écart aussi grand sort dans {{ reading.chance }} % des tirages au hasard{% else %}Aucun tirage au hasard ne fait un écart aussi grand{% endif %}{% endif %}{% endcall %}
+{% call kit.tip(tip_id(reading.key)) %}<b>{{ reading.label }}</b> · {{ kit.badge_word(reading.badge) }} · {% if reading.better == "higher" %}mieux quand ça monte{% else %}mieux quand ça baisse{% endif %}{% if reading.key in opening.sentences %}<br>{{ opening.sentences[reading.key] }}{% endif %}{% for value in reading.nights %}<br>{{ opening.nights[loop.index0].label }} : {{ value or "pas de valeur" }}{% endfor %}{% if reading.kills %}<br>{{ opening.kills }} kills proches : {{ reading.kills }}{% endif %}{% if reading.verdict %}<br>{% if reading.chance %}Un écart aussi grand sort dans {{ reading.chance }} % des tirages au hasard{% else %}Aucun tirage au hasard ne fait un écart aussi grand{% endif %}{% endif %}{% endcall %}
 {% endfor %}
 {% endmacro %}
````

Modify `src/wowperf/lab/pages/theme.css`:

````diff
--- a/src/wowperf/lab/pages/theme.css
+++ b/src/wowperf/lab/pages/theme.css
@@ -64,6 +64,7 @@ td.num{white-space:nowrap}
 .z{color:var(--ink2);opacity:.6}
 .q{border-bottom:1px dotted var(--ink2);cursor:help}
 .q:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
+.ic{display:inline-block;width:18px;height:18px;margin-right:6px;border-radius:3px;background-size:cover;vertical-align:-4px}
 tbody tr[data-tip]:hover td{background:var(--line)}
 .kr{display:grid;grid-template-columns:minmax(0,230px) minmax(0,1fr) 40px;gap:12px;align-items:center;padding:6px 0;border-top:1px solid var(--rule);font-size:14px}
 h3+.kr{border-top:0}
````

Create `src/wowperf/lab/spell_facts.py`:

````python
# ABOUTME: What a page's tooltips say of a spell and of a monster, over its pulls up to each loss.
# ABOUTME: Read from the log, beside the boss file's sentence; a line neither gives is left out.

from collections.abc import Iterable, Mapping, Sequence

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.lab.database import Connection, records
from wowperf.lab.death_classes import ClassCount, DeathClass, classes_found
from wowperf.lab.figures import clock
from wowperf.lab.glossary import Glossary

HIGH_SHARE = 0.9
"""The hits that take at least `Spell.high_share` of a life are one in ten."""


class SpellFacts(Frozen):
    """An ability that killed before a loss. `casters` are the monsters that dealt it, none
    where the room did. `share` and `high_share` are what one direct hit takes of a life, in
    percent, the median and the ninth decile, None where no hit carries its victim's life."""

    ability_id: int
    icon: str | None
    casters: tuple[str, ...]
    over_time: bool
    share: float | None
    high_share: float | None


class MobFacts(Frozen):
    """A type of monster that came as an add, or that killed. `first_ms` is when its first one
    arrives, the median of the pulls that saw it. `ability` is what it killed most with."""

    game_id: int
    arrived: int = 0
    pulls: int = 0
    first_ms: float | None = None
    killed: int = 0
    ability: str | None = None
    ability_deaths: int = 0


class Spell(Frozen):
    """A spell's tooltip. `deaths` counts the page's own, by class in `classes`."""

    tip_id: str
    name: str | None
    icon: str | None
    sentence: str | None
    caster: str | None
    many_casters: bool
    share: int | None
    high_share: int | None
    over_time: bool
    deaths: int
    classes: tuple[ClassCount, ...]


class Mob(Frozen):
    """A monster's tooltip."""

    tip_id: str
    name: str | None
    sentence: str | None
    arrived: int
    pulls: int
    first: str | None
    killed: int
    ability: str | None
    ability_deaths: int


def read_spells(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[SpellFacts, ...]:
    """Every ability that killed before a loss of the pulls `scope_sql` keeps, by id. A hit
    counts what its victim's shields took and what it did past their death."""
    rows = records(
        con,
        f"""
WITH pulls AS (
  SELECT f.report_code, f.fight_id, f.start_ms + r.reach_ms AS cut_ms
  FROM (SELECT * FROM fights WHERE {scope_sql}) f
  JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
),
killing AS (
  SELECT DISTINCT d.killing_ability_id AS ability_id
  FROM death_kinds d
  JOIN pulls p ON p.report_code = d.report_code AND p.fight_id = d.fight_id
  WHERE d.before_loss AND d.killing_ability_id IS NOT NULL
),
icons AS (
  SELECT b.ability_id, min(b.icon) AS icon
  FROM abilities b
  WHERE b.report_code IN (SELECT report_code FROM pulls)
  GROUP BY b.ability_id
),
hits AS (
  SELECT t.ability_id, coalesce(t.tick, false) AS tick, a.name AS caster,
         CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0
              THEN 100.0 * (t.amount + coalesce(t.absorbed, 0) + coalesce(t.overkill, 0))
                   / t.max_hit_points END AS share
  FROM damage_taken t
  JOIN pulls p
    ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  LEFT JOIN actors a
    ON a.report_code = t.report_code AND a.fight_id = t.fight_id AND a.actor_id = t.source_id
   AND a.actor_type = 'NPC' AND a.game_id > 0
)
SELECT k.ability_id, any_value(i.icon) AS icon,
       coalesce(list(DISTINCT h.caster ORDER BY h.caster)
                FILTER (WHERE h.caster IS NOT NULL), []) AS casters,
       coalesce(bool_or(h.tick), false) AS over_time,
       median(h.share) FILTER (WHERE NOT h.tick) AS share,
       quantile_cont(h.share, {HIGH_SHARE}) FILTER (WHERE NOT h.tick) AS high_share
FROM killing k
LEFT JOIN icons i ON i.ability_id = k.ability_id
LEFT JOIN hits h ON h.ability_id = k.ability_id
GROUP BY k.ability_id
ORDER BY k.ability_id
""",
        scope,
    )
    return tuple(SpellFacts(**row) for row in rows)


def read_mobs(
    con: Connection, scope_sql: str, scope: Sequence[object]
) -> tuple[MobFacts, ...]:
    """Every type that came as an add before a loss of the pulls `scope_sql` keeps, or that
    killed before one, by game id."""
    seen = records(
        con,
        f"""
WITH arrived AS (
  SELECT report_code, fight_id, game_id, count(*) AS arrived, min(arrival_ms) AS first_ms,
         count(*) FILTER (WHERE state_at_loss = 'killed') AS killed
  FROM boss_adds
  WHERE {scope_sql} AND state_at_loss <> 'after_loss'
  GROUP BY report_code, fight_id, game_id
)
SELECT game_id, sum(arrived)::BIGINT AS arrived, count(*) AS pulls,
       median(first_ms) AS first_ms, sum(killed)::BIGINT AS killed
FROM arrived
GROUP BY game_id
""",
        scope,
    )
    kills = records(
        con,
        f"""
SELECT a.game_id, d.killing_ability_id AS ability_id, min(d.ability_name) AS ability,
       count(*) AS ability_deaths
FROM (SELECT * FROM death_detail WHERE {scope_sql} AND before_loss) d
JOIN deaths k
  ON k.report_code = d.report_code AND k.fight_id = d.fight_id AND k.target_id = d.actor_id
 AND k.ts = d.ts
JOIN actors a
  ON a.report_code = k.report_code AND a.fight_id = k.fight_id AND a.actor_id = k.killer_id
 AND a.actor_type = 'NPC' AND a.game_id > 0
WHERE d.killing_ability_id IS NOT NULL
GROUP BY a.game_id, d.killing_ability_id
ORDER BY ability_deaths, ability_id DESC
""",
        scope,
    )
    # The rows end on each type's deadliest ability, which is therefore the one that stays.
    deadliest = {
        row["game_id"]: {key: row[key] for key in ("ability", "ability_deaths")}
        for row in kills
    }
    lives = {row["game_id"]: row for row in seen}
    return tuple(
        MobFacts(**{"game_id": game_id, **lives.get(game_id, {}), **deadliest.get(game_id, {})})
        for game_id in sorted(lives.keys() | deadliest.keys())
    )


def spell_tips(
    named: Mapping[int, str | None],
    facts: Iterable[SpellFacts],
    deaths: Iterable[tuple[int | None, DeathClass]],
    glossary: Glossary,
) -> dict[int, Spell]:
    """The tooltip of each ability the page names, by id. One that none of the page's own
    pulls met has its sentence alone, and no tooltip where it has none either."""
    read = {each.ability_id: each for each in facts}
    icons = CdnIcons({each.ability_id: each.icon for each in read.values() if each.icon})
    found: dict[int, list[DeathClass]] = {}
    for ability_id, death_class in deaths:
        if ability_id is not None:
            found.setdefault(ability_id, []).append(death_class)
    tips: dict[int, Spell] = {}
    for ability_id, name in named.items():
        known, sentence = read.get(ability_id), glossary.spell(ability_id)
        killed = found.get(ability_id, [])
        if known is None and sentence is None and not killed:
            continue
        casters = () if known is None else known.casters
        tips[ability_id] = Spell(
            tip_id=f"tip-spell-{ability_id}",
            name=name,
            icon=icons.url(ability_id),
            sentence=sentence,
            caster=casters[0] if len(casters) == 1 else None,
            many_casters=len(casters) > 1,
            share=None if known is None else _whole(known.share),
            high_share=None if known is None else _whole(known.high_share),
            over_time=known is not None and known.over_time,
            deaths=len(killed),
            classes=classes_found(killed),
        )
    return tips


def _whole(share: float | None) -> int | None:
    return None if share is None else round(share)


def mob_tips(
    named: Mapping[int, str | None], facts: Iterable[MobFacts], glossary: Glossary
) -> dict[int, Mob]:
    """The tooltip of each monster the page names, by game id, where there is something to say
    of it."""
    read = {each.game_id: each for each in facts}
    tips: dict[int, Mob] = {}
    for game_id, name in named.items():
        sentence = glossary.mob(game_id)
        if game_id not in read and sentence is None:
            continue
        known = read.get(game_id, MobFacts(game_id=game_id))
        tips[game_id] = Mob(
            tip_id=f"tip-mob-{game_id}",
            name=name,
            sentence=sentence,
            arrived=known.arrived,
            pulls=known.pulls,
            first=None if known.first_ms is None else clock(known.first_ms),
            killed=known.killed,
            ability=known.ability,
            ability_deaths=known.ability_deaths,
        )
    return tips
````

- [ ] **Step 4: Run the check**

The commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,458 passed over the pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss.py \
  src/wowperf/lab/boss_model.py \
  src/wowperf/lab/night.py \
  src/wowperf/lab/night_model.py \
  src/wowperf/lab/opening_model.py \
  src/wowperf/lab/pages/boss.html.j2 \
  src/wowperf/lab/pages/kit.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/opening.html.j2 \
  src/wowperf/lab/pages/theme.css \
  src/wowperf/lab/spell_facts.py \
  tests/lab/test_boss_model.py \
  tests/lab/test_boss_page.py \
  tests/lab/test_boss_read.py \
  tests/lab/test_kit.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_level_model.py \
  tests/lab/test_night_model.py \
  tests/lab/test_night_page.py \
  tests/lab/test_night_read.py \
  tests/lab/test_opening_page.py \
  tests/lab/test_spell_facts.py
```

Commit message:

```
Explain each spell and each monster in a tooltip

The pages named what killed and assumed the reader knew it. The log says
who casts it, how hard it hits and how often it killed; the boss's file
says what it does. What neither gives is left out, never guessed.
```

### Task 8: The first sentences

Sixteen spells and fifteen monsters: what killed at least five times over our nights, and every type of
add. They were drafted from public guides and from our own logs, in our own words. The owner reviews
them here, and again in the pull request.

**Files:**
- Modify: `data/lab/bosses/coiled-altar.toml`, `data/lab/bosses/ulatek.toml`
- Test: `tests/e2e/test_lab_e2e.py`, `tests/lab/test_boss_rules.py`, `tests/lab/test_night_opening.py`

**Interfaces:**
- Consumes: Tasks 6 and 7.
- Produces: `[glossary]` in `data/lab/bosses/ulatek.toml` and in `data/lab/bosses/coiled-altar.toml`.

- [ ] **Step 1: Write the tests**

The end-to-end test gains two checks on the pull it already fetches. It is not run here: it spends
points, and Task 9 asks for them.

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -103,6 +103,13 @@ def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Pa
             con.execute("SELECT actor_id, ts, x, y FROM positions").fetchall()
         )
         findings = con.execute("SELECT count(*) FROM findings").fetchall()
+        # How long the last of a life took, against the kind the same hits gave the death.
+        speeds = con.execute(
+            "SELECT count(*) FILTER (WHERE kind = 'burst' AND took_ms > 3000), "
+            "count(*) FILTER (WHERE kind = 'attrition' AND took_ms <= 3000), "
+            "count(*) FILTER (WHERE kind IN ('burst', 'attrition') AND took_ms IS NULL) "
+            "FROM death_detail WHERE before_loss"
+        ).fetchall()
         # The windows tile the pull: the first opens at its start, each closes where the
         # next opens, and the last closes at its end.
         tiling = con.execute(
@@ -179,6 +186,7 @@ def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Pa
     # A fall reads positions by the view's rule; the live stream mixes every kind of row.
     assert read_positions == view_positions
     assert findings[0][0] > 0
+    assert speeds == [(0, 0, 0)]
     html = page.path.read_text(encoding="utf-8")
     assert_self_contained(html)
     assert "Pourquoi on wipe" in html
@@ -189,6 +197,10 @@ def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Pa
     assert_self_contained(boss_html)
     assert "Le mur" in boss_html
     assert "Les adds" in boss_html and "Dégâts par cible et par phase" in boss_html
+    # What killed and what came are explained, from the live log and the boss's own file.
+    spells = 'data-tip="tip-spell-' in html and 'data-tip="tip-spell-' in boss_html
+    explained = 'data-tip="tip-mob-' in boss_html and "Lancé par " in boss_html
+    assert spells and explained
     # The damage-done stream is kept compressed, and nothing else is.
     pull_files = {path.name for path in (tmp_path / "raw" / "ours" / REPORT / str(WIPE)).iterdir()}
     assert "DamageDone.json.gz" in pull_files and "DamageDone.json" not in pull_files
````

Modify `tests/lab/test_boss_rules.py`:

````diff
--- a/tests/lab/test_boss_rules.py
+++ b/tests/lab/test_boss_rules.py
@@ -107,3 +107,19 @@ def test_the_catalogue_carries_the_boss_files_as_they_stand_when_it_is_loaded(
 
     assert bosses.wipe_call_for(11) == WipeCallRule(suicide=Suicide.FALL, lead_ms=15_000)
     assert bosses.wipe_call_for(3429) is None
+
+
+def test_the_two_bosses_we_fight_say_what_their_killers_and_their_adds_do() -> None:
+    """The first set (design `2026-12-23-lab-readability-design.md` section 6.3): what killed
+    at least five times over our nights, and every type of add."""
+    rules = load_boss_rules()
+    ulatek, altar = rules.glossary_for(3492), rules.glossary_for(3429)
+
+    assert (len(ulatek.spells), len(ulatek.npcs)) == (12, 12)
+    assert (len(altar.spells), len(altar.npcs)) == (4, 3)
+    assert "vagues" in (ulatek.spell(1292403) or "").lower()
+    assert "haches" in (altar.spell(1285017) or "")
+    for found in (ulatek, altar):
+        assert found.reviewed is not None
+        for sentence in (*found.spells.values(), *found.npcs.values()):
+            assert sentence.endswith(".") and len(sentence) <= 160, sentence
````

Modify `tests/lab/test_night_opening.py`:

````diff
--- a/tests/lab/test_night_opening.py
+++ b/tests/lab/test_night_opening.py
@@ -9,7 +9,7 @@ import pytest
 from tests.lab.page_rules import assert_self_contained
 from tests.lab.rows import ENCOUNTER
 from tests.lab.test_night_measures import NIGHTS, our_nights, their_kills
-from tests.lab.test_night_page import visible_text
+from tests.lab.test_night_page import tip_text, visible_text
 from tests.lab.test_opening_page import headings, rows_of
 from wowperf.lab.night import NightPageFile, read_key_figures, write_night_page
 from wowperf.lab.notes import NoteError, NoteStatus
@@ -183,3 +183,18 @@ def test_a_first_night_has_no_night_to_follow(lab: Path) -> None:
     html = html_of(write(lab, NIGHTS[0]))
 
     assert headings(html) == ["À travailler, dans l'ordre", "Les mesures de la soirée"]
+
+
+def test_on_a_boss_we_fight_what_killed_is_explained_wherever_it_is_named(lab: Path) -> None:
+    con = connect(lab / "lab.duckdb")
+    try:
+        con.execute("UPDATE abilities SET ability_id = 1292403")
+        con.execute("UPDATE death_kinds SET killing_ability_id = 1292403")
+    finally:
+        con.close()
+    write_note(lab, "n3", work=BOLT.replace("900", "1292403"))
+
+    html = html_of(write(lab))
+
+    for tip_id in ("tip-spell-1292403", "tip-m-death-2-1292403"):
+        assert "Vagues de poison" in tip_text(html, tip_id)
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_boss_rules.py \
  tests/lab/test_night_opening.py
```

Expected, as observed file by file:

- `tests/lab/test_boss_rules.py`: 1 failed, 10 passed, first with `assert (0, 0) == (12, 12)`. Failing: `test_the_two_bosses_we_fight_say_what_their_killers_and_their_adds_do`
- `tests/lab/test_night_opening.py`: 1 failed, 13 passed, first with an assertion on what the page draws. Failing: `test_on_a_boss_we_fight_what_killed_is_explained_wherever_it_is_named`

- [ ] **Step 3: Write the code**

`verified` is the day the owner last reviewed the sentences, and the pages print it. Put the day of their
review in both files if it is not the one below, and take the sentences as they corrected them.

Four rest on less than the others, so ask about them by name: **Toxin Cloud Stalker**, which no guide
mentions; **Deadly Venom** and **Mother's Wrath**, inferred from our logs, where the second hits the whole
raid each time; and **Weakened Doomscale**, on which the guides say little.

Modify `data/lab/bosses/coiled-altar.toml`:

````diff
--- a/data/lab/bosses/coiled-altar.toml
+++ b/data/lab/bosses/coiled-altar.toml
@@ -1,4 +1,4 @@
-# ABOUTME: The raid lab's knowledge of The Coiled Altar: how the raid kills itself at the call.
+# ABOUTME: The raid lab's knowledge of The Coiled Altar: the raid's suicide at the call, its glossary.
 # ABOUTME: Read by src/wowperf/lab/boss_rules.py, one file per boss and one table per thing known.
 #
 # encounter_id is the boss, as Warcraft Logs numbers it.
@@ -11,6 +11,13 @@
 # - lead_seconds: how long before the first fall of the final cascade an earlier
 #   fall still belongs to the call, because some players jump a few seconds early;
 # - verified: the day the table was checked against a real night.
+#
+# [glossary] says in French what an ability or an add does, for the tooltips of the lab's pages
+# (docs/plans/2026-12-23-lab-readability-design.md, section 6.3); a boss without this table keeps
+# its tooltips' other lines, read from the log:
+# - verified: the day the raid leader last reviewed the sentences, which the pages state;
+# - [glossary.spells] by ability id and [glossary.npcs] by game id: a sentence or two, in our
+#   own words, with no digit but in P1, P2 and on, since a figure comes from tested code.
 
 encounter_id = 3429     # The Coiled Altar
 
@@ -18,3 +25,24 @@ encounter_id = 3429     # The Coiled Altar
 suicide = "fall"        # at the call, the raid jumps into the void
 lead_seconds = 15       # a fall this long before the cascade belongs to the call
 verified = "2026-12-20"
+
+[glossary]
+verified = "2026-12-23"
+
+[glossary.spells]
+# Venom Rupture
+1299838 = "Un poison sur tout le raid, qui se cumule à chaque orbe détruite."
+# Axegrinder
+1285017 = "Les haches qui rôdent dans la salle blessent ceux qu'elles touchent, sans que l'armure y change rien."
+# Execution
+1283606 = "Tue quand trop peu de joueurs se partagent Guillotine."
+# Gravebound
+1297906 = "L'âme du joueur se brise en fragments au sol : il meurt s'il ne les ramasse pas à temps."
+
+[glossary.npcs]
+# Manifestation of Dread
+261218 = "Un fantôme qui poursuit un joueur, et s'arrête tant que ce joueur le regarde."
+# Axegrinder
+260474 = "Une hache de Zul'jan qui rôde dans la salle : on l'évite, elle ne se tue pas."
+# Spiteful Soulcoiler
+261521 = "Arrive derrière un bouclier, que Gloombomb brise. Son sort Wail of Terror est à interrompre."
````

Modify `data/lab/bosses/ulatek.toml`:

````diff
--- a/data/lab/bosses/ulatek.toml
+++ b/data/lab/bosses/ulatek.toml
@@ -1,4 +1,4 @@
-# ABOUTME: The raid lab's knowledge of Ula'tek: the eggs a raid carries, their room and the plan.
+# ABOUTME: The raid lab's knowledge of Ula'tek: its eggs, their room and plan, and its glossary.
 # ABOUTME: Read by src/wowperf/lab/boss_rules.py, one file per boss and one table per thing known.
 #
 # encounter_id is the boss, as Warcraft Logs numbers it.
@@ -19,6 +19,13 @@
 #   draws haut up and droite right;
 # - [eggs.plan]: the difficulty the raid plan is for, and its carriers in each quarter. Its
 #   difficulty is one of the table's difficulties.
+#
+# [glossary] says in French what an ability or an add does, for the tooltips of the lab's pages
+# (docs/plans/2026-12-23-lab-readability-design.md, section 6.3); a boss without this table keeps
+# its tooltips' other lines, read from the log:
+# - verified: the day the raid leader last reviewed the sentences, which the pages state;
+# - [glossary.spells] by ability id and [glossary.npcs] by game id: a sentence or two, in our
+#   own words, with no digit but in P1, P2 and on, since a figure comes from tested code.
 
 encounter_id = 3492             # Ula'tek
 
@@ -79,3 +86,58 @@ haut = 2
 droite = 1
 bas = 4
 gauche = 1
+
+[glossary]
+verified = "2026-12-23"
+
+[glossary.spells]
+# Caustic Waves
+1292403 = "Vagues de poison qui traversent la salle. Elles laissent un poison qui se cumule, et font éclore les œufs qu'elles touchent."
+# Blight Vein
+1317955 = "Frappe tout le raid quand on casse les crocs d'un Doomscale Warden, qui attachent des joueurs : à casser peu à la fois."
+# Spectral Coils
+1287265 = "Des anneaux de la queue s'abattent sur la salle et frappent tout le raid. Plus on est nombreux dessous, moins le coup fait mal."
+# Necrotic Vapors
+1286835 = "Des dégâts constants sur tout le raid, qui montent au fil du combat."
+# Putrid Membrane
+1308275 = "Asperge tout le raid quand un œuf éclot et libère un Viper. Se cumule à chaque éclosion."
+# Mephitic Thrash
+1296301 = "La queue balaie autour d'elle : un gros coup et un recul pour ceux qui sont près, un poison pour les autres."
+# Noxious Shell
+1307617 = "Blesse en continu celui qui porte un œuf, tant qu'il le porte."
+# Rage of the Shackled
+1307367 = "Ula'tek frappe tout le raid en rafale pendant que des débris tombent. Son cœur est alors à découvert."
+# Deadly Venom
+1297338 = "Le venin qui entoure la salle : il blesse tant qu'on reste dedans."
+# Mother's Wrath
+1301122 = "Quand le tank est trop loin pour être mordu, Ula'tek frappe tout le raid à sa place."
+# Noxious Splash
+1307635 = "Deux porteurs d'œufs trop proches : l'œuf éclot, et le porteur prend un gros coup puis un poison."
+# Fester Burst
+1310763 = "Une bulle du Blightscale Wretch, qui finit par éclater sur ceux qui sont loin de lui : on se serre contre lui."
+
+[glossary.npcs]
+# Blightscale Spawn
+265644 = "Un œuf de la P1. On casse sa coque, puis on le porte ; une vague, le venin ou un autre porteur le font éclore."
+# Blightscale Rawling
+261874 = "Sort d'un œuf bien éclos. S'il vit trop longtemps, il s'enrage et crache un poison sur tout le raid."
+# Blightscale Spawn
+268121 = "Un œuf de la P2. Le Doomscale Warden le fait grossir en Blightscale Clutch."
+# Blightscale Viper
+261915 = "Sort d'un œuf mal éclos, et asperge tout le raid. Il crache du poison, et pétrifie ceux qu'il pique."
+# Spectral Coil
+267679 = "Un anneau de la queue qui s'abat sur la salle : on se met à plusieurs dessous."
+# Blightscale Clutch
+263535 = "Un œuf de la P2 que le Doomscale Warden a fait grossir : plus il vit, plus il est fort."
+# Blightscale Wretch
+263942 = "Tombe du plafond, puis se réveille. Sa bulle, Fester Burst, frappe ceux qui sont loin de lui."
+# Doomscale Egg
+268164 = "Un gros œuf de la P2, à porter au chaudron avant qu'un Doomscale n'en sorte."
+# Doomscale Warden
+264045 = "Fait grossir les œufs de la P2, canalise Malice, à interrompre, et attache des joueurs avec ses crocs."
+# Ravenous Doomscale
+263900 = "Sort d'un Doomscale Egg laissé éclore. Son cri, Dread Roar, frappe et étourdit tout le raid."
+# Toxin Cloud Stalker
+265946 = "Un nuage de toxine au sol : il blesse ceux qui restent dedans."
+# Weakened Doomscale
+269200 = "Un Doomscale affaibli par le chaudron. Son sort Anguished Cry est à interrompre."
````

- [ ] **Step 4: Run the check**

The commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,460 passed over the pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  data/lab/bosses/coiled-altar.toml \
  data/lab/bosses/ulatek.toml \
  tests/e2e/test_lab_e2e.py \
  tests/lab/test_boss_rules.py \
  tests/lab/test_night_opening.py
```

Commit message:

```
Say what the spells and monsters of our two bosses do

What killed at least five times over our nights, and every type of add,
so that a page explains itself to a raider who opens it cold. The owner
reviewed the sentences on the day the files give.
```

### Task 9: The contributor's guide, the real nights and the outcome

The code is done. This task says so in `CLAUDE.md`, runs it on the owner's nights, on a copy first, and
records what came out. Steps 5 and 6 each wait for the owner's own words, given in the session: a
subagent's message is not one. The controller runs this task itself.

`lab-data/` and `out/` are ignored by git, so they are in the main checkout alone. From a worktree,
give their full paths: `--data-dir` and `--out` to the `lab` commands, and as arguments to the scripts.

**Files:**
- Modify: `CLAUDE.md`, `docs/plans/2026-12-23-lab-readability-design.md` (its outcome)
- Scratchpad only: `readability_states.py`, `rehearse.py`

**Interfaces:**
- Consumes: `write_night_page`, `write_boss_page`, `build_night_page`, `build_boss_page`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Say in `CLAUDE.md` what the pages and a boss's file now hold**

Modify `CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -351,6 +351,12 @@ never imports another; the same boundary tests hold it. A mechanic whose tables
 raises its own `version`, not the lab's schema's: the pages then say how many pulls the earlier
 version read, until `lab load` reads them again (`docs/plans/2026-12-22-lab-any-boss-design.md` §5).
 
+The base itself reads two tables of a boss's file: `[wipe_call]`, and `[glossary]`, one French
+sentence per spell and per monster for the pages' tooltips. A sentence is in our own words and
+states no figure (`glossary.py` refuses one that does). Its `verified` is the day the owner last
+reviewed the sentences, never the day an agent wrote them. The rest of a tooltip is read from the
+log, so a boss with no file has tooltips too (`docs/plans/2026-12-23-lab-readability-design.md` §6).
+
 A night page opens on what to work on and what moved. A **measure** (`measures.py`) is one figure
 a pull adds a part to: `base_measures.py` holds those any boss has, and a mechanic adds its own.
 Its verdict against the night before comes from dealing both nights' pulls at random, never from a
@@ -382,8 +388,8 @@ note names a measure in braces and states no figure itself, as the narrative of
 | `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it |
 | `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover; offline, spends nothing |
 | `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file; it takes minutes; offline, spends nothing |
-| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by kind, what killed, and each player's defensives at each death; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
-| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss, each player's deaths, each add type's waves, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, and what each player still had at each of theirs, one row per player; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, without auras, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, and no guild, server or player is named |
 
 Five commands read a report and take a report URL or a bare report code; `character` takes a
````

Run `uv run pytest tests/test_skills.py -q`, then add `CLAUDE.md` by name and commit:

```
Say in CLAUDE.md what the lab's pages and a boss's file now hold

The guide still described the deaths by kind and the defensives by
death, and did not say who reviews a sentence.
```

- [ ] **Step 2: Run the whole offline suite**

In fourteen parts at the same time, from the repository, in the background:

```bash
out=<scratchpad>/whole; mkdir -p $out
find tests -name 'test_*.py' -not -path 'tests/e2e/*' | sort > $out/files
split -n r/14 -d $out/files $out/part-
for n in 00 01 02 03 04 05 06 07 08 09 10 11 12 13; do
  ( uv run pytest $(cat $out/part-$n) -q -p no:cacheprovider > $out/o-$n.txt 2>&1 ) &
done; wait
grep -hE "^(FAILED|ERROR)|passed|failed" $out/o-*.txt
```

Expected, in a minute or two: no failure, and 5,019 passed over the fourteen lines together if no
review added a test. `uv run ruff check .` and `uv run mypy` are clean.

- [ ] **Step 3: Write the pages from a copy of the owner's database, and count their states**

A judgement is not done until a live run has exercised it. Opening the lab's database writes its views,
so this step reads a copy. In the scratchpad, make `live/`, copy `lab-data/lab.duckdb` to
`live/lab.duckdb` and `lab-data/notes/` to `live/notes/`, and save as `readability_states.py`:

````python
"""Throwaway: which states of the readability pass each real page reaches. Prints counts alone."""
import re
import sys
from collections import Counter
from pathlib import Path

from wowperf.lab.boss import choose_difficulty, read_boss, write_boss_page
from wowperf.lab.boss_model import build_boss_page
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.night import bosses_in, choose_boss, read_night, write_night_page
from wowperf.lab.night_model import build_night_page
from wowperf.lab.store import connect

NIGHTS = ("zNK6kt9XrGaMLpTc", "jMB8vZQWh7N6PyD1", "znq6apbDhYkWRmJ9", "XYPqZwa1ArTkt76d")
BOSSES = (3492, 3429)
database, out, rules = Path(sys.argv[1]), Path(sys.argv[2]), load_boss_rules()


def tips(html: str) -> str:
    named, held = set(re.findall(r'data-tip="([^"]+)"', html)), re.findall(r'"tipc" id="([^"]+)"', html)
    return (f"tooltips {len(held)}, missing {len(named - set(held))}, unused "
            f"{len(set(held) - named)}, twice {sum(n > 1 for n in Counter(held).values())}")


def spells(found) -> str:
    return (f"spells {len(found)}: sentence {sum(s.sentence is not None for s in found)}, "
            f"one caster {sum(s.caster is not None for s in found)}, several "
            f"{sum(s.many_casters for s in found)}, share {sum(s.share is not None for s in found)}, "
            f"a whole life {sum((s.high_share or 0) >= 100 for s in found)}, over time "
            f"{sum(s.over_time for s in found)}, icon {sum(s.icon is not None for s in found)}")


con = connect(database)
for code in NIGHTS:
    page = build_night_page(read_night(con, code, choose_boss(code, bosses_in(con, code), None), rules))
    total, drunk = page.defensives.total, page.consumables
    print(code, *(f"{each.death_class.value} {each.count}" for each in page.classes))
    print("  defensives", total.deaths, "deaths: ready", total.ready, "untouched", total.untouched,
          "active", total.active, "used", total.used, "unknown", total.unknown,
          "| players", len(page.defensives.rows))
    print("  consumables", drunk.deaths - drunk.unsaid, "of", drunk.deaths, "deaths: ready",
          sum(row.ready for row in drunk.rows), "drunk", sum(row.drunk for row in drunk.rows),
          "cooldown", sum(row.cooldown for row in drunk.rows))
    print(" ", spells(page.spells.values()))
for encounter in BOSSES:
    choice = choose_difficulty(con, encounter, None)
    boss = build_boss_page(read_boss(con, choice, rules))
    mobs = boss.mobs.values()
    print(encounter, "nights", len(boss.nights), "of which left out", boss.left_out)
    print(" ", spells(boss.spells.values()))
    print("  monsters", len(mobs), "sentence", sum(m.sentence is not None for m in mobs), "arrived",
          sum(m.arrived > 0 for m in mobs), "killed one of us", sum(m.ability is not None for m in mobs))
print("kinds against times:", *con.execute(
    "SELECT count(*) FILTER (WHERE kind = 'burst' AND took_ms > 3000), "
    "count(*) FILTER (WHERE kind = 'attrition' AND took_ms <= 3000), "
    "count(*) FILTER (WHERE kind IN ('burst', 'attrition') AND took_ms IS NULL), "
    "count(*) FILTER (WHERE kind IN ('burst', 'attrition')) FROM death_detail WHERE before_loss"
).fetchone())
con.close()
for written in [write_night_page(database, code, None, out) for code in NIGHTS] + [
    write_boss_page(database, boss, None, out) for boss in BOSSES
]:
    print(written.path.name, tips(written.path.read_text(encoding="utf-8")))
````

Run from the repository, in about half a minute:

```
uv run python <scratchpad>/readability_states.py <scratchpad>/live/lab.duckdb <scratchpad>/live/out
```

Expected, as measured on the trial on 2026-12-23. Another night loaded since then adds to Ula'tek's
lines, and to them alone:

```
zNK6kt9XrGaMLpTc scripted 0 one_shot 8 under_one 36 one_to_three 49 over_three 7
  defensives 100 deaths: ready 22 untouched 55 active 3 used 16 unknown 4 | players 19
  consumables 8 of 100 deaths: ready 4 drunk 0 cooldown 4
  spells 18: sentence 13, one caster 15, several 1, share 16, a whole life 0, over time 7, icon 18
jMB8vZQWh7N6PyD1 scripted 0 one_shot 9 under_one 43 one_to_three 44 over_three 12
  defensives 108 deaths: ready 26 untouched 40 active 3 used 16 unknown 23 | players 18
  consumables 19 of 108 deaths: ready 6 drunk 5 cooldown 8
  spells 19: sentence 12, one caster 15, several 1, share 17, a whole life 0, over time 7, icon 19
znq6apbDhYkWRmJ9 scripted 2 one_shot 8 under_one 51 one_to_three 48 over_three 8 unjudged 3
  defensives 120 deaths: ready 38 untouched 54 active 4 used 18 unknown 6 | players 18
  consumables 10 of 120 deaths: ready 4 drunk 3 cooldown 3
  spells 17: sentence 13, one caster 13, several 1, share 15, a whole life 0, over time 7, icon 17
XYPqZwa1ArTkt76d scripted 9 one_shot 20 under_one 9 one_to_three 18 over_three 4 fall 3 unjudged 7
  defensives 70 deaths: ready 24 untouched 19 active 2 used 11 unknown 14 | players 19
  consumables 12 of 70 deaths: ready 6 drunk 0 cooldown 6
  spells 16: sentence 4, one caster 16, several 0, share 13, a whole life 3, over time 3, icon 16
3492 nights 3 of which left out 0
  spells 12: sentence 12, one caster 9, several 1, share 11, a whole life 0, over time 4, icon 12
  monsters 14 sentence 12 arrived 11 killed one of us 8
3429 nights 1 of which left out 0
  spells 4: sentence 4, one caster 4, several 0, share 2, a whole life 2, over time 2, icon 4
  monsters 5 sentence 3 arrived 3 killed one of us 3
kinds against times: 0 0 0 514
zNK6kt9XrGaMLpTc-3492.html tooltips 565, missing 0, unused 0, twice 0
jMB8vZQWh7N6PyD1-3492.html tooltips 572, missing 0, unused 0, twice 0
znq6apbDhYkWRmJ9-3492.html tooltips 624, missing 0, unused 0, twice 0
XYPqZwa1ArTkt76d-3429.html tooltips 145, missing 0, unused 0, twice 0
boss-3492-5.html tooltips 5147, missing 0, unused 0, twice 0
boss-3429-5.html tooltips 1076, missing 0, unused 0, twice 0
```

`missing`, `unused` or `twice` above zero stops the task, and so does any of the first three figures
of `kinds against times`. The first two lines of each night are the design's §4.1 and §5.2.

No measure changes. Compare each `live/out/*.measures.json` with the file of the same name in the
owner's `out/lab/`, by `cmp`: identical, all four, unless a night was loaded since.

What no real page reaches today, and why. The tests alone exercise these, and the outcome says so:

| State | Why it does not occur |
| --- | --- |
| A fifth night, left out of the two wide tables | The lab holds three of our nights on Ula'tek and one on the Coiled Altar |
| A burst with no time | Every burst's last minute makes up 70 % of a life |
| A spell with no icon | The log names one for every ability that killed |
| A boss with no file | Both our bosses have one |

- [ ] **Step 4: Look at the pages**

Serve `live/out` over `http.server`. Open each of the six pages at 1,440 pixels, and run in it:

```js
document.querySelectorAll("details").forEach((d) => (d.open = true));
[...document.querySelectorAll("table")].filter((t) => t.offsetWidth > t.parentElement.clientWidth + 1).length
```

Expected: 0 on every page, and 0 again at 1,024 pixels. At 375 pixels only the boss pages' wide tables
are wider than their frame, as the design accepts. Then look, in both themes and at 375 pixels, at: « Ce
qui tue avant la perte », « Les pulls », « Défensifs », one wave table, a spell's tooltip and a
monster's. Reach one tooltip with the keyboard alone. Stop the server and put the viewport back when
done. The pages show real names: never paste their content into a message.

- [ ] **Step 5: Ask the owner, then write their pages**

Ask for their go-ahead to write `lab-data/lab.duckdb`, saying what changes: opening it makes its views
again, one of them new; no row moves, nothing is reloaded and no point is spent. `out/lab/` gets the six
pages again. On their yes, and not before:

```
uv run wowperf lab night zNK6kt9XrGaMLpTc
uv run wowperf lab night jMB8vZQWh7N6PyD1
uv run wowperf lab night znq6apbDhYkWRmJ9
uv run wowperf lab night XYPqZwa1ArTkt76d
uv run wowperf lab boss 3492
uv run wowperf lab boss 3429
```

Hand them the pages, and the sentences if they have not read them yet. Change what they ask for, and
make `verified` the day they said yes to them.

- [ ] **Step 6: Rehearse the end-to-end test offline, ask the owner, then run them**

The new checks can be tried for nothing on the raw store. Copy `lab-data/raw/ours/jMB8vZQWh7N6PyD1/21`
to `<scratchpad>/live/raw/ours/jMB8vZQWh7N6PyD1/21`, with the `Abilities.json`, `Actors.json` and
`Fights.json` beside it, and save as `rehearse.py`:

````python
"""Throwaway: the Mythic end-to-end test on a copy of the raw store, then the wipe test's own checks."""
import re
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, ".")
import tests.e2e.test_lab_e2e as e2e  # noqa: E402
from wowperf.lab.boss import write_boss_page  # noqa: E402

raw = Path(sys.argv[1])


def provision(client, store, report, fight_ids, reserve):
    shutil.copytree(raw, directory / "raw", dirs_exist_ok=True)
    return SimpleNamespace(pulls=fight_ids)


e2e.build_client = lambda: None
e2e.provision_report = provision
directory = Path(tempfile.mkdtemp(dir=raw.parent))
e2e.test_a_mythic_pull_of_ours_carries_its_eggs_live(directory)
night = next((directory / "out").glob("*-3492.html")).read_text(encoding="utf-8")
boss = write_boss_page(directory / "lab.duckdb", 3492, None, directory / "out")
html = boss.path.read_text(encoding="utf-8")
assert re.search('data-tip="tip-spell-', night) and re.search('data-tip="tip-spell-', html)
assert re.search('data-tip="tip-mob-', html) and "Lancé par " in html
print("ok")
````

Run `uv run python <scratchpad>/rehearse.py <scratchpad>/live/raw` from the repository. Expected: `ok`.

Then tell them the price: 206.76 points of the hour's 3600 at their last run. On their yes:

`uv run pytest -m e2e tests/e2e/test_lab_e2e.py -v`

Expected: 3 passed. A refusal for quota, or Warcraft Logs not answering in time, is no failure of the
code: say so, and run what was cut short again, with their yes.

- [ ] **Step 7: Record the outcome and commit**

Set the design's status line to built, and add at its end a section `## 11. Outcome, <the day's date>`
holding, from this task's own outputs and no other source: Step 3's counts as a table; the states no
real page reaches, and why; what Step 4 saw at each width; the points of Step 6; the day the owner
reviewed the sentences, and what they changed; every departure from this plan, with why. Name no guild,
no player, and no report of another guild.

Commit message:

```
Record what the readable pages say of the real nights

A judgement counts once a live run has reached its states: this is how
often each one occurs on our four nights, and which only the tests reach.
```

- [ ] **Step 8: Hand the branch over**

Use superpowers:finishing-a-development-branch. One pull request, onto main. The push and the pull
request wait for the owner's yes.
