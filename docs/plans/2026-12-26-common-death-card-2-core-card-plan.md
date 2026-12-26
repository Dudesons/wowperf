# The common death card, pull request 2: the card on the core's pages — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A death card on a key's page, a raid pull's page and a night's deep pull says how the death came, in the classes and the speed the lab's cards read; draws a health line that never goes under nothing and is nothing from the killing blow on; lists what each ability took; folds a run of heals into one row; and gives each row a point on the curve that shows it and leads to it. A key's aligned timeline marks each death. A trimmed card, and the night page made of them, do not change.

**Architecture:** The tooltip engine of the common base places one box that holds every panel of a page, and a host names one panel or several. `domain/analysis/recap.py` walks the life with two new rules, and `domain/report/deaths.py` reads the rules of pull request 1 (`death_kinds.py`, `what_hit.py`) to give a card its class, its speed, one sentence of figures and the table of what hit, then groups the events into rows. `domain/report/health_curve.py` adds what the curve draws beside its line: the zone of the last of the life, an icon on a heavy hit, a bar under the plot for a covered window, and one point per instant. The template `_deaths.html.j2` keeps the trimmed card in a branch of its own and draws the full card from macros; what only a full card needs is in two new files, `deaths.css.j2` and `deaths.js.j2`, which a night page made of trimmed cards leaves out. `domain/report/timeline.py` sets one mark per death over our track.

**Tech Stack:** Python 3.12, uv, pydantic (the domain's `Frozen`), Jinja2, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-26-common-death-card-design.md`, §5, with §3, §7, §8 and §9. The owner confirmed the three pull requests and the six choices of its §3 on 2026-12-26. Pull request 1 is merged (#133). This plan is the second of the three. The diffs below were made on `main` at `d5069464`. If `main` has moved since and a hunk does not apply, read the hunk and make the same change by hand; compare the counts by difference.

**How this plan was checked:** the first six tasks were built in a throwaway copy of `main`, test first, each by an agent that had only its own task's brief. The diffs of Tasks 1 to 3 and the card's template were then read whole, and the rules of Tasks 4 to 6 where the defects below were made in them; the rest is the builder's reviewers' to read. The new files and the diffs below are copied from that copy by a script, not retyped.

- The states were then laid over a fresh copy of `main` at `d5069464`, one task after the other: each task's tests alone first, which failed; then its code; then the pinned pages written again by the command of that step; then the task's tests and the five pinned-page tests, which passed. The counts each step expects below are the ones that replay gave. The plan's own blocks were then applied from its text to a third copy, each diff with `git apply` and each new file written whole: the result is the replay, file for file, and the pinned pages the command then wrote there are the replay's, byte for byte.
- The whole offline suite passed on the built code: 7,360 tests. The lint and the types are clean.
- 34 one-line defects were made in turn in the trial copy: 5 in the walk (the life allowed under nothing, the death not read, a stated life keeping the old maximum, the first of two blows marked, the blow marked at any moment), 11 in the curve (no drop at the death, a line beginning at the death drawn, a zone of no tenth drawn, a zone not cut at the card's edge, the icon's line held strictly, shields counted for an icon, an icon for no ability, icons never lifted, lifts unbounded, a point keeping its first row only, one bar per row), 14 in the rows and the judgement (a heal of nothing listed, a heal of nothing cutting a run, a hit not cutting a run, soaks counted as healing, a run naming four abilities, a run naming its smallest, a run set at its first event, a blow that took nothing stated, shields left out of the life taken, one ability beside small ones left with no table, one hit given a time, the class's method written on a trimmed page, the previous death read loosely, one heal counted in the plural), and 4 in the timeline's marks (marks that touch sharing a level, lifts unbounded, a death past the track, a death before the first pull). The tests noticed 31 at first. Two tests were added for two of the three they missed (Task 3's `test_one_listed_ability_beside_a_small_one_is_still_a_table`, Task 6's `test_a_mark_is_lifted_only_where_it_would_touch_the_one_before`). The third, the blow marked at any moment, could not change anything: the card's window ends at the death and `lethal_hit` takes the latest hit of its ability at or before it, so the condition was removed from the code. All 33 that are left are noticed.
- **On real keys**, from the cache alone, with a client that refuses every query: of the 43 keys already analysed on this machine, 17 could be read whole. Their 56 death cards:

  | What | Count |
  | --- | --- |
  | A curve, and a sentence | 56 of 56 |
  | « What hit » drawn (left off where one ability alone hit) | 48 |
  | One-shot | 14 |
  | In under 1 s | 15 |
  | In 1 to 3 s | 21 |
  | In over 3 s | 5 |
  | Lethal mechanic | 1 |
  | Not judged | 0 |
  | A speed with a time / with none / « 2 hits at the same instant » | 38 / 16 / 2 |
  | Rows a card lists: least, median, most | 1, 20, 66 (before this work: median 49, most 111) |
  | Runs of heals that are one row | 311 |
  | Cards with a heal of nothing left unlisted | 50 |
  | The killing blow among the rows | 56 of 56, at most 212 ms before the death |
  | The line at nothing before the killing blow | 5 cards |
  | A death within ten seconds of the same player's earlier death | 1 |
  | Rows of « What hit »: least, median, most | 1, 3, 6 |

  The seven states of a defensive all occurred (ready 165, on cooldown 144, never seen 50, not judged 33, pressed 14, held 8, faded 7). **« Not judged » never occurred as a class.** It needs a death whose player states no life anywhere in the fight, and on a key every player's casts state one. It is reached in the tests, and the function that gives it is the one pull request 1 ran on 923 real deaths of the lab's base, where it gave it 13 times. Design §9 calls a class that never occurs a defect: this one is said here rather than hidden, and the live run of Task 7 counts it again.
- **On a raid**, from the cache alone: the canonical wipe draws 4 full cards (it is lost at its fourth death), with 121 points on their curves, 54 of them naming several panels, and 200 panels in the page's one box. The canonical kill has no death and draws no card. A night of that report with the wipe as its one deep pull draws the same 4 cards under ids of their own (`f30-death-0` …): no id is on the page twice, each of its 331 panels is named by a host, every panel a host names is on the page, and every icon a curve uses is defined.
- **The lab's real pages**: the five night pages, the two boss pages and one raider's page were written from a scratch copy of the base with `main`'s code and with the trial's. The six measures files are the same byte for byte. The eight pages are the same once the two files of the common base are taken out of both, the raider's with its panels sorted (issue #131, older than this work).
- **In the browser**, at 1280 pixels, dark and light: the curve stays pinned while its events scroll; a point shows its panels, three at once in the order named; a click on a point opens the folded list, lands on the row and marks it; a row lights its marker and a press its window; the zone, the icons with their lifts, the bar under the plot, the chips by state and the bars of « What hit » draw. Seen on two keys, on the raid wipe, on the night's deep pull, and on a key's timeline with seven marks, three of them stacked.
- **The trimmed night page** weighs 100,274 bytes on `main`, 100,835 after Task 1 (the box and the engine), and 100,789 after Task 5 (the dash leaves the shared sheet): 211 bytes under its budget, which does not move.
- Not done: the end-to-end tests were not run, since they spend quota. Nothing was asked of Warcraft Logs. No real key was read with a reference beside it, so the timeline's marks were seen over our lone track only, with the track forced by a throwaway script: a compared key is Task 7's live run, on the owner's word.

## Conflicts found

Each is a place where the design, the brief of the trial and the code disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **The lab already writes one box.** `night.html.j2`, `boss.html.j2` and `player.html.j2` of the lab hold their panels in one `<div class="tips">` today; only the core's `_tips.html.j2` does not. No source file of the lab changes. Its tests change: the rule that the names and the panels are the same two sets becomes `assert_every_tooltip_is_named` in `tests/lab/page_rules.py`, which reads each word of every `data-tip` (design §5.6).
2. **No pinned page drew a health curve or a full card.** `minimal.html` has no reading, `raid.html` had no event in its window and `night.html` is trimmed. Task 5 gives the fixture behind `raid.html` one death with a whole run-up, so the page pins a card with every part it can have. That page moves elsewhere too, because its fight now holds more hits: Task 5's step says where.
3. **Two new files, not `report.css.j2`.** CLAUDE.md says what only the core draws is in `report.css.j2`. Every core page inlines that sheet, the trimmed night included, which has 211 bytes left. The full card's rules and its script are in `deaths.css.j2` and `deaths.js.j2`; `report.html.j2` and `raid.html.j2` include them always, and `night.html.j2` only where `NightReport.draws_full_cards` says a pull draws a full card. Task 7 says so in CLAUDE.md.
4. **The dash leaves the shared sheet.** The owner chose a whole line on both stacks. A trimmed card draws no curve, so `.hp-line` is read by full cards alone and the rule loses its dash where it is, in `report.css.j2`: no override, and the night page loses 46 bytes.
5. **The overkill is not read.** Design §5.2 sets the line, at a killing blow that states an overkill, to the life that was left. From the killing blow on the life is nothing whatever the blow states, which draws the same line with one rule in place of two. The sentence reads what the blow took from health.

   > **Amended 2026-12-26**, on the owner's word: this was wrong, and the design's rule is built, in the walk. The two are not the same line: where the arithmetic has drifted from what the blow took, the line held one life and the sentence beside it stated another.
6. **The sentence and « What hit » stop at the player's previous death; the events and the curve do not.** A player brought back and killed again within ten seconds has, in their second card's window, the hits that killed them the first time. The lab counts only what came after (pull request 1's `last_of_life` does too), so the sentence and the table do, and the sentence says « In the 4.0 seconds since the previous death ». The rows and the line keep the whole window: they describe, and the earlier death is on them.
7. **The class's method is left off a trimmed pull.** `DEATH_CLASS_METHOD` is added to a page's provenance where a card carries a class badge and is drawn in full. A trimmed card computes its class, since the timeline's mark and a later page may read it, and draws none of it. `night_build.py` adds no method itself: its pulls are built by `build_raid_report`.
8. **`MARKED_PERCENT` moves to the core**, to `domain/analysis/what_hit.py`, with the other lines of a card. `lab/cards.py` imports it, and the lab's pages are the same.
9. **A run of one is that heal's own row**, as the design has it: only several heals or soaks between two listed rows fold.
10. **`test_the_report_carries_no_total_row` allows more names.** That test refuses a numeric field of the view model whose name it does not know, to keep a sum off the page. Tasks 3, 5 and 6 each add the names of the figures they introduce (a width, a coordinate, a count of hits), none of which adds findings up.
11. **No pinned page draws a death's mark on the timeline.** The minimal page's timeline is withheld and the analysed mock run has no death. Task 6 holds the marks by tests that go through the real `build_report` and the real `render`.
12. **A comment that became false is amended.** The raid fixture's docstring said every hit of the killing ability falls before the second transition; the killing blow now does not, and the sentence says so.
13. **A link from outside to a card of a night's pull that is not shown does not open that pull.** It never did: the night page's script switches pulls from its two controls and from an attempt's row alone. A point on a curve is inside the pull that is shown, so its link works. Not changed here.

## Global Constraints

- **The trimmed night page's budget does not move**: `TRIMMED_NIGHT_BUDGET_BYTES = 101_000` in `tests/adapters/render/test_night_html_invariants.py`. Nothing new goes into `report.css.j2`, `report.js.j2`, `night.css.j2` or `night.js.j2`. If a step leaves that page over its budget, stop: the cause is something that reached a shared file.
- **A trimmed card is drawn as it is today.** `tests/adapters/render/golden/night.html` moves in Task 1 by the box and the engine, in Task 5 by the one rule of the line, and in no other task.
- **The domain layer performs no I/O**, and the core never imports the lab; `tests/test_boundaries.py` holds both.
- **The page's script shows, hides, highlights and places.** `deaths.js.j2` opens a folded list, which is showing. It writes no text and fetches nothing; `tests/adapters/render/test_html_invariants.py` holds it.
- **Every new figure carries a badge**: the class, the sentence and « What hit » are `derived`.
- **The lines do not move:** `ONE_HIT_SHARE` 0.8, `WINDOW_MS` 3 000, `WINDOW_SHARE` 0.7, `SPEED_LOOK_BACK_MS` 60 000, `FAST_TENTHS` 10, `LISTED_PERCENT` 1, `MARKED_PERCENT` 8, `RUN_UP_SECONDS` 10.
- **The words are the owner's** (design §3, 6): « Lethal mechanic », « One-shot », « In under 1 s », « In 1 to 3 s », « In over 3 s », « Not judged », and a speed as « 4 hits in 1.2 s ».
- **The lab's database and pages are not touched.** `SCHEMA_VERSION` stays 8. The lab's pages change by the two files of the common base alone.
- **No real name** in a test, a commit or the pull request: `Emberkin`, `Stonewake`, `Bríala`, `Кириллица`. No report code, guild, server or player.
- **No request to Warcraft Logs** before Task 7's last step, which is the owner's to allow.
- English for code, comments, tests, commits and the pull request. Commit messages in plain ASCII, no `feat:` prefix, the body saying why, written to a file and passed with `git commit -F`.
- `uv` is the only toolchain. Never `--no-verify`.
- One pull request, seven commits, one per task.

**The five pinned-page tests**, which every task runs after its own, are written `<pinned>` below:

```text
tests/adapters/render/test_html_invariants.py tests/adapters/render/test_night_html_invariants.py tests/adapters/render/test_progression_html_invariants.py tests/adapters/render/test_raid_html_invariants.py tests/test_cli_analyze_pin.py
```

They compare five pages with the files under `tests/adapters/render/golden/` and `tests/golden/analyze/`. `--golden-update` writes those files again from the code as it stands. A step that says to write the pinned pages again runs:

```bash
uv run pytest <pinned> -q --golden-update
```

and then reads `git diff --stat -- tests/adapters/render/golden tests/golden` against what the step says must have moved. A pinned page that moved and is not named by the step is a defect: stop and find it.

---

## File structure

| File | What it holds after this pull request |
| --- | --- |
| `src/wowperf/adapters/render/base/base.css`, `base/tips.js` | The box every panel sits in, and the engine that places it and shows the panels a host names, in the order named |
| `src/wowperf/adapters/render/_tips.html.j2` | The core's panels, inside the one box |
| `src/wowperf/domain/analysis/recap.py` | The walk: never under nothing, a life stated after a hit, and nothing from the killing blow on |
| `src/wowperf/domain/analysis/what_hit.py` | `MARKED_PERCENT`, beside `LISTED_PERCENT` |
| `src/wowperf/domain/report/deaths.py` | A card's class, speed, sentence and table; the rows a card lists; the chips' lines; the methods a page's provenance states |
| `src/wowperf/domain/report/health_curve.py` | The line's drop at the death; the zone, the icons, the bars and the points |
| `src/wowperf/domain/report/tooltip.py` | A run's panel, and the two lines every row's panel opens on |
| `src/wowperf/domain/report/timeline.py` | One mark per death over our track |
| `src/wowperf/domain/report/model.py`, `night_model.py` | The fields of all of the above |
| `src/wowperf/adapters/render/_deaths.html.j2` | The trimmed card as it was, and the full card |
| `src/wowperf/adapters/render/deaths.css.j2`, `deaths.js.j2` | What only a full card draws, and the script that opens a folded list |
| `src/wowperf/adapters/render/_summary.html.j2` | The marks on the aligned timeline |
| `CLAUDE.md` | What a death card is, and where a full card's rules live |

---

### Task 1: The tooltip engine: one box, several panels

Design §5.6. The box is what the script places; a panel is in the flow inside it and is shown or hidden. `data-tip` names one panel or several, separated by one space. The pointer, the keyboard, Escape and the placing arithmetic stay as they are. A page with no panel writes no box, and the script does not fail on it.

**Files:**
- Modify: `src/wowperf/adapters/render/_tips.html.j2`
- Modify: `src/wowperf/adapters/render/base/base.css`
- Modify: `src/wowperf/adapters/render/base/tips.js`
- Test: `tests/adapters/render/test_look.py`
- Test: `tests/adapters/render/test_panels.py`
- Test: `tests/lab/page_rules.py`
- Test: `tests/lab/test_boss_life_page.py`
- Test: `tests/lab/test_boss_page.py`
- Test: `tests/lab/test_contacts_page.py`
- Test: `tests/lab/test_cooldowns_page.py`
- Test: `tests/lab/test_deaths_page.py`
- Test: `tests/lab/test_kit.py`
- Test: `tests/lab/test_last_pull.py`
- Test: `tests/lab/test_night_page.py`
- Test: `tests/lab/test_opening_page.py`
- Test: `tests/lab/test_page_rules.py`
- Test: `tests/lab/test_peaks_page.py`
- Test: `tests/lab/test_player_page.py`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/minimal.html`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/night.html`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/progression.html`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/raid.html`
- Pinned page, written by the command of its step: `tests/golden/analyze/abc123-36.html`

**Interfaces:**
- Produces: on every page of both stacks, `<div class="tips">` holding every `<div class="tipc" id="…" role="tooltip" hidden>`; `data-tip="tip-3 tip-7"` shows both panels, the first named on top.
- Produces, for tests: `assert_every_tooltip_is_named(html)` in `tests/lab/page_rules.py`, which fails where a word of a `data-tip` is no panel, a panel is named by no host, a panel is on the page twice, a panel does not start hidden, or a panel sits outside the box.

- [ ] **Step 1: Write the tests**

The lab's page tests each compared the set of `data-tip` values with the set of panel ids. Each now calls the one helper. The core's tests gain a host that names two panels, and a page with no panel.

Change `tests/adapters/render/test_look.py`:

```diff
diff --git a/tests/adapters/render/test_look.py b/tests/adapters/render/test_look.py
index 7ecf9161..826f9d76 100644
--- a/tests/adapters/render/test_look.py
+++ b/tests/adapters/render/test_look.py
@@ -141,7 +141,8 @@ def test_a_colour_typed_in_is_a_class_s_or_the_cooldown_s_grey() -> None:
 
 
 @pytest.mark.parametrize(
-    "selector", ["*", "a", "h1", "h3", "p", ".card", "table", "th", "td", "thead", ".q", ".tipc"]
+    "selector", ["*", "a", "h1", "h3", "p", ".card", "table", "th", "td", "thead", ".q", ".tipc",
+                 ".tips"]
 )
 def test_what_the_base_draws_the_core_does_not_draw_again(selector: str) -> None:
     assert selector in {" ".join(one.split()) for one in re.findall(r"([^{},]+)[{,]", the_base())}
```

Change `tests/adapters/render/test_panels.py`:

```diff
diff --git a/tests/adapters/render/test_panels.py b/tests/adapters/render/test_panels.py
index bb140b59..c337e166 100644
--- a/tests/adapters/render/test_panels.py
+++ b/tests/adapters/render/test_panels.py
@@ -65,6 +65,11 @@ def hosts_of(html: str) -> list[str]:
     return re.findall(r'\sdata-tip="([^"]*)"', html.split("</style>")[1])
 
 
+def names_of(html: str) -> set[str]:
+    """Every panel a host names: a host names one, or several separated by a space."""
+    return {name for host in hosts_of(html) for name in host.split(" ")}
+
+
 def panels_of(html: str) -> list[str]:
     return re.findall(r'<div class="tipc" id="([^"]*)" role="tooltip" hidden>', html)
 
@@ -81,11 +86,11 @@ PANELLED: dict[str, Callable[[], str]] = {
 def test_every_host_names_a_panel_and_every_panel_is_named(page: str) -> None:
     html = PANELLED[page]()
 
-    hosts, panels = hosts_of(html), panels_of(html)
+    names, panels = names_of(html), panels_of(html)
 
-    assert hosts, "a page with no tooltip would pass every line below"
+    assert names, "a page with no tooltip would pass every line below"
     assert len(panels) == len(set(panels))
-    assert set(hosts) == set(panels)
+    assert names == set(panels)
     assert html.count('class="tipc"') == len(panels)
     assert panels == [f"tip-{number}" for number in range(1, len(panels) + 1)]
 
@@ -100,7 +105,19 @@ def test_the_panels_sit_between_the_page_s_content_and_its_script(page: str) ->
 
     assert foot.count('class="tipc"') == html.count('class="tipc"')
     assert re.sub(r'<div class="tipc" id="tip-\d+" role="tooltip" hidden>.*?</div>\n', "",
-                  foot, flags=re.S) == "</main>\n"
+                  foot, flags=re.S) == '</main>\n<div class="tips">\n</div>\n'
+
+
+def test_a_host_that_names_two_panels_has_both_on_the_page_in_the_one_box() -> None:
+    page = _environment().from_string(
+        '<style></style><i data-tip="{{ panels.id_of(first) }} {{ panels.id_of(second) }}"></i>\n'
+        '{% include "_tips.html.j2" %}'
+    ).render(panels=Panels(), first=PRESSES, second=COVER)
+
+    assert hosts_of(page) == ["tip-1 tip-2"]
+    assert panels_of(page) == ["tip-1", "tip-2"]
+    box = page[page.index('<div class="tips">'):]
+    assert box.count('class="tipc"') == page.count('class="tipc"') == 2
 
 
 def test_a_night_s_pulls_share_the_panel_of_what_they_state_alike() -> None:
@@ -112,11 +129,12 @@ def test_a_night_s_pulls_share_the_panel_of_what_they_state_alike() -> None:
 
 
 @pytest.mark.parametrize("page", [rich_html, a_progression_page, a_character_page])
-def test_a_page_that_draws_no_tooltip_writes_no_panel(page: Callable[[], str]) -> None:
+def test_a_page_that_draws_no_tooltip_writes_no_panel_and_no_box(page: Callable[[], str]) -> None:
     html = page()
 
     assert hosts_of(html) == []
     assert 'class="tipc"' not in html
+    assert 'class="tips"' not in html
     assert html.split("</main>")[1].startswith("\n<script>")
 
 
@@ -144,6 +162,7 @@ def test_every_page_of_the_core_writes_at_its_foot_what_was_named(
     foot = html[html.index("</main>"):html.index("<script>")]
     assert foot.count('<div class="tipc" id="tip-1" role="tooltip" hidden>') == 1
     assert "Named before the page" in foot
+    assert foot.count('<div class="tips">') == html.count('class="tips"') == 1
 
 
 @pytest.mark.parametrize("page", ALL_PAGES)
```

Change `tests/lab/page_rules.py`:

```diff
diff --git a/tests/lab/page_rules.py b/tests/lab/page_rules.py
index 0cc94265..b61683b7 100644
--- a/tests/lab/page_rules.py
+++ b/tests/lab/page_rules.py
@@ -57,3 +57,21 @@ def assert_self_contained(html: str, *, followed: bool = False) -> None:
     assert ids, "a page with no element ids would pass the uniqueness rule vacuously"
     duplicates = sorted({value for value in ids if ids.count(value) > 1})
     assert duplicates == [], f"duplicate id: {duplicates}"
+
+
+def assert_every_tooltip_is_named(html: str) -> None:
+    """Every name a host gives is a panel's id, and every panel is named by a host.
+
+    A host names one panel or several, separated by a space. Every panel starts hidden,
+    in the one box the script places, which the page writes just before its script.
+    """
+    names = {name for host in re.findall(r'data-tip="([^"]*)"', html) for name in host.split(" ")}
+    panels = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
+    assert names, "a page with no tooltip would pass the rules below vacuously"
+    assert names <= set(panels), f"named and not written: {sorted(names - set(panels))}"
+    assert set(panels) <= names, f"written and not named: {sorted(set(panels) - names)}"
+    assert len(panels) == len(set(panels)), "a panel written twice"
+    assert html.count('class="tipc"') == len(panels), "a panel that does not start hidden"
+    assert html.count('<div class="tips">') == 1, "not one box of panels"
+    box = html[html.index('<div class="tips">'):html.index("<script>")]
+    assert box.count('class="tipc"') == len(panels), "a panel outside the box"
```

Change `tests/lab/test_boss_life_page.py`:

```diff
diff --git a/tests/lab/test_boss_life_page.py b/tests/lab/test_boss_life_page.py
index 14d11a0a..ff611c6c 100644
--- a/tests/lab/test_boss_life_page.py
+++ b/tests/lab/test_boss_life_page.py
@@ -25,7 +25,7 @@ from tests.lab.life_views import (
     view,
 )
 from tests.lab.openings import FIRST, night_html
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.rows import ENCOUNTER, actor, dealt, life, player, put, reference
 from tests.lab.test_night_model import a_night
 from tests.lab.test_night_page import ENGLISH, tip_text, visible_text
@@ -83,8 +83,7 @@ def test_the_section_keeps_the_page_rules_and_speaks_french(drawn: BossLifeView)
 
     assert_self_contained(html)
     assert ENGLISH.findall(visible_text(html)) == []
-    targets = set(re.findall(r'data-tip="([^"]+)"', html))
-    assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))
+    assert_every_tooltip_is_named(html)
 
 
 def test_the_section_sits_between_the_wipes_and_the_contacts() -> None:
```

Change `tests/lab/test_boss_page.py`:

```diff
diff --git a/tests/lab/test_boss_page.py b/tests/lab/test_boss_page.py
index 46e4a915..1b742c06 100644
--- a/tests/lab/test_boss_page.py
+++ b/tests/lab/test_boss_page.py
@@ -6,7 +6,7 @@ import tempfile
 from html import unescape
 from pathlib import Path
 
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.rows import actor, dealt, death, fight, life, player, put, reach
 from tests.lab.test_boss_model import (
     ALIVE,
@@ -211,12 +211,7 @@ def test_figures_are_medians_and_ranges_never_means() -> None:
 
 def test_every_hover_target_has_its_tooltip_and_every_tooltip_starts_hidden() -> None:
     for html in every_page():
-        targets = set(re.findall(r'data-tip="([^"]+)"', html))
-        tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
-
-        assert targets == set(tips)
-        assert len(tips) == len(set(tips))
-        assert html.count('class="tipc"') == len(tips)
+        assert_every_tooltip_is_named(html)
 
 
 def test_a_fifth_night_leaves_the_two_widest_tables_and_no_other() -> None:
```

Change `tests/lab/test_contacts_page.py`:

```diff
diff --git a/tests/lab/test_contacts_page.py b/tests/lab/test_contacts_page.py
index 81e073f4..eab8c20c 100644
--- a/tests/lab/test_contacts_page.py
+++ b/tests/lab/test_contacts_page.py
@@ -12,7 +12,7 @@ from tests.lab.contact_nights import (
     rich_contacts,
 )
 from tests.lab.openings import FIRST, LIVE, measures, night_html, reading
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.test_night_model import night_rows
 from tests.lab.test_night_page import BADGES, ENGLISH, rich_rows, tip_text, visible_text
 from wowperf.lab.contacts import (
@@ -80,8 +80,7 @@ def test_the_section_keeps_the_page_rules_and_speaks_french() -> None:
     for html in (page(rich_contacts()), page(lone_contacts()), page(night())):
         assert_self_contained(html)
         assert ENGLISH.findall(visible_text(html)) == []
-        targets = set(re.findall(r'data-tip="([^"]+)"', html))
-        assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))
+        assert_every_tooltip_is_named(html)
 
 
 def test_the_section_sits_between_the_boss_s_life_and_the_defensives() -> None:
@@ -554,8 +553,7 @@ def test_a_followed_night_marks_nothing_and_keeps_every_figure() -> None:
         assert gone in over and gone not in html, gone
     assert table_rows(html) == table_rows(over)
     assert_self_contained(html, followed=True)
-    targets = set(re.findall(r'data-tip="([^"]+)"', html))
-    assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))
+    assert_every_tooltip_is_named(html)
     # A map shows where, and judges nothing.
     assert section(html).count("<svg") == section(over).count("<svg") > 0
 
```

Change `tests/lab/test_cooldowns_page.py`:

```diff
diff --git a/tests/lab/test_cooldowns_page.py b/tests/lab/test_cooldowns_page.py
index 1a076d07..7f6f5514 100644
--- a/tests/lab/test_cooldowns_page.py
+++ b/tests/lab/test_cooldowns_page.py
@@ -17,7 +17,7 @@ from tests.lab.cooldown_nights import (
     silent_cooldowns,
 )
 from tests.lab.openings import FIRST, LIVE, night_html
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.peak_nights import LISTED, rich_peaks
 from tests.lab.test_night_page import ENGLISH, rich_rows, tip_text, visible_text
 from tests.lab.test_peaks_model import ATTEMPTS, WORDS
@@ -85,8 +85,7 @@ def test_the_section_keeps_the_page_rules_and_speaks_french(
 
     assert_self_contained(html, followed=not is_over)
     assert ENGLISH.findall(visible_text(html)) == []
-    targets = set(re.findall(r'data-tip="([^"]+)"', html))
-    assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))
+    assert_every_tooltip_is_named(html)
 
 
 def test_the_section_follows_the_peaks() -> None:
```

Change `tests/lab/test_deaths_page.py`:

```diff
diff --git a/tests/lab/test_deaths_page.py b/tests/lab/test_deaths_page.py
index 74511cf4..a63ac02f 100644
--- a/tests/lab/test_deaths_page.py
+++ b/tests/lab/test_deaths_page.py
@@ -9,7 +9,7 @@ import pytest
 from tests.lab.card_nights import external, hit
 from tests.lab.contact_nights import contacts, night
 from tests.lab.openings import night_html
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.test_night_model import a_night, death_facts, night_rows, pull_facts, tool
 from tests.lab.test_night_page import (
     BADGES,
@@ -529,11 +529,10 @@ def test_a_night_nobody_died_on_has_no_second_view() -> None:
 def test_the_page_keeps_its_rules_and_every_address_leads_somewhere(rows: NightRows) -> None:
     html = night_html(rows, contacts=build_contacts(night(contacts(900, 1), contacts(901, 1))))
     ids = set(re.findall(r'\bid="([^"]+)"', html))
-    targets = set(re.findall(r'data-tip="([^"]+)"', html))
 
     assert_self_contained(html)
     assert set(re.findall(r'href="#([^"]+)"', html)) <= ids
-    assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))
+    assert_every_tooltip_is_named(html)
 
 
 def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> None:
```

Change `tests/lab/test_kit.py`:

```diff
diff --git a/tests/lab/test_kit.py b/tests/lab/test_kit.py
index 12e5ee5b..505a3ffc 100644
--- a/tests/lab/test_kit.py
+++ b/tests/lab/test_kit.py
@@ -387,6 +387,22 @@ def test_the_script_only_shows_hides_and_places() -> None:
     assert "style.left" in script and "style.top" in script
 
 
+def test_the_script_shows_every_panel_a_host_names_in_the_order_named() -> None:
+    script = (BASE_DIR / "tips.js").read_text(encoding="utf-8")
+
+    assert '.split(" ").forEach(function (name, place)' in script
+    assert "tip.style.order = place" in script
+
+
+def test_the_script_places_the_box_and_never_a_panel() -> None:
+    script = (BASE_DIR / "tips.js").read_text(encoding="utf-8")
+
+    assert 'document.querySelector(".tips")' in script
+    for placed in ("style.left", "style.top", "style.transform", "classList"):
+        owners = set(re.findall(rf"(\w+)\.{re.escape(placed)}", script))
+        assert owners == {"box"}, placed
+
+
 def test_a_tooltip_too_big_for_its_side_of_the_pointer_slides_back_into_the_window() -> None:
     """A percentage in translate() is the tooltip's own size, so the browser holds its four
     edges inside the window and the script measures nothing."""
@@ -401,9 +417,21 @@ def test_a_tooltip_keeps_its_width_beside_the_window_s_edge() -> None:
     """A fixed box left to itself shrinks to the room on its right: at the right edge, a column
     one word wide and taller than the window."""
     base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
+    [box] = re.findall(r"^\.tips\{(.*?)\}", base, flags=re.M)
+
+    assert {"width:max-content", "max-width:300px"} <= set(box.split(";"))
+
+
+def test_the_box_is_what_is_placed_and_a_panel_is_in_the_flow_inside_it() -> None:
+    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
+    [box] = re.findall(r"^\.tips\{(.*?)\}", base, flags=re.M)
     [tip] = re.findall(r"^\.tipc\{(.*?)\}", base, flags=re.M)
 
-    assert {"width:max-content", "max-width:300px"} <= set(tip.split(";"))
+    assert {"position:fixed", "pointer-events:none", "display:grid", "gap:4px"} <= set(
+        box.split(";")
+    )
+    assert not re.search(r"(?:^|;)(?:position|left|top|z-index|width|max-width):", tip)
+    assert "\n.tips.foot{" in base and ".tipc.foot" not in base
 
 
 def test_a_tooltip_is_a_panel_of_the_page_s_colour_with_a_border_and_a_shadow() -> None:
```

Change `tests/lab/test_last_pull.py`:

```diff
diff --git a/tests/lab/test_last_pull.py b/tests/lab/test_last_pull.py
index 53656989..73086122 100644
--- a/tests/lab/test_last_pull.py
+++ b/tests/lab/test_last_pull.py
@@ -4,7 +4,7 @@
 import re
 
 from tests.lab.openings import FIRST, LIVE, night_html
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.test_deaths_page import said
 from tests.lab.test_night_model import a_night, death_facts, night_rows, pull_facts, tool
 from tests.lab.test_night_page import BADGES, ENGLISH, falls_rows, rich_rows, visible_text
@@ -166,9 +166,7 @@ def test_a_followed_page_keeps_every_rule_of_the_lab_s_pages() -> None:
         html = night_html(rows, LIVE)
         assert_self_contained(html, followed=True)
         assert ENGLISH.findall(visible_text(html)) == []
-        targets = set(re.findall(r'data-tip="([^"]+)"', html))
-        tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
-        assert targets == set(tips) and len(tips) == len(set(tips))
+        assert_every_tooltip_is_named(html)
         badges = set(re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', html))
         assert badges
         assert badges <= BADGES
```

Change `tests/lab/test_night_page.py`:

```diff
diff --git a/tests/lab/test_night_page.py b/tests/lab/test_night_page.py
index d30490a0..6fdaec4f 100644
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -11,7 +11,7 @@ import pytest
 from tests.lab.card_nights import RICH_CARDS
 from tests.lab.contact_nights import lone_contacts, rich_contacts
 from tests.lab.openings import night_html
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.rows import CODE, ability, death, fight, player, put, state
 from tests.lab.test_night_model import (
     a_night,
@@ -225,13 +225,7 @@ def test_figures_are_medians_and_ranges_never_means() -> None:
 
 
 def test_every_hover_target_has_its_tooltip_and_every_tooltip_starts_hidden() -> None:
-    html = page_html()
-    targets = set(re.findall(r'data-tip="([^"]+)"', html))
-    tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
-
-    assert targets
-    assert targets == set(tips)
-    assert html.count('class="tipc"') == len(tips)
+    assert_every_tooltip_is_named(page_html())
 
 
 def test_each_death_mark_can_be_reached_from_the_keyboard() -> None:
```

Change `tests/lab/test_opening_page.py`:

```diff
diff --git a/tests/lab/test_opening_page.py b/tests/lab/test_opening_page.py
index db788aea..1a0bb690 100644
--- a/tests/lab/test_opening_page.py
+++ b/tests/lab/test_opening_page.py
@@ -6,7 +6,7 @@ import re
 import pytest
 
 from tests.lab.openings import measures, night_html, note, reading
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.test_night_model import a_night, night_rows
 from tests.lab.test_night_page import BADGES, ENGLISH, tip_text, visible_text
 from wowperf.adapters.render.html import BASE_DIR
@@ -90,9 +90,7 @@ def test_every_opening_keeps_the_page_s_rules_and_is_in_french() -> None:
         assert_self_contained(html)
         assert ENGLISH.findall(visible_text(html)) == []
         assert "moyenne" not in visible_text(html).lower()
-        targets = set(re.findall(r'data-tip="([^"]+)"', html))
-        tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
-        assert targets == set(tips) and len(tips) == len(set(tips))
+        assert_every_tooltip_is_named(html)
         badges = set(re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', html))
         assert badges
         assert badges <= BADGES
```

Change `tests/lab/test_page_rules.py`:

```diff
diff --git a/tests/lab/test_page_rules.py b/tests/lab/test_page_rules.py
index cf3d7afc..1874f342 100644
--- a/tests/lab/test_page_rules.py
+++ b/tests/lab/test_page_rules.py
@@ -3,7 +3,7 @@
 
 import pytest
 
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 
 VALID = (
     '<!DOCTYPE html><html lang="fr"><head><style>.a{color:red}</style></head><body>'
@@ -65,3 +65,41 @@ def test_each_breach_is_refused(old: str, new: str, match: str) -> None:
     assert old in VALID
     with pytest.raises(AssertionError, match=match):
         assert_self_contained(VALID.replace(old, new, 1))
+
+
+PANELLED = (
+    '<p><span data-tip="tip-a tip-b">x</span><span data-tip="tip-a">y</span></p>'
+    '<div class="tips">\n'
+    '<div class="tipc" id="tip-a" role="tooltip" hidden>a</div>\n'
+    '<div class="tipc" id="tip-b" role="tooltip" hidden>b</div>\n'
+    "</div>\n<script></script>"
+)
+
+
+def test_a_host_may_name_two_panels_when_both_are_on_the_page() -> None:
+    assert_every_tooltip_is_named(PANELLED)
+
+
+@pytest.mark.parametrize(
+    ("old", "new", "match"),
+    [
+        ('id="tip-b"', 'id="tip-c"', r"named and not written: \['tip-b'\]"),
+        ('"tip-a tip-b"', '"tip-a"', r"written and not named: \['tip-b'\]"),
+        ('id="tip-b" role="tooltip" hidden', 'id="tip-a" role="tooltip" hidden',
+         "named and not written"),
+        ('<div class="tips">\n', '<div class="tips">\n'
+         '<div class="tipc" id="tip-a" role="tooltip" hidden>a</div>\n', "a panel written twice"),
+        ('<div class="tips">\n', '<div class="tips">\n<div class="tipc" id="tip-c">c</div>\n',
+         "a panel that does not start hidden"),
+        ('<div class="tips">', "<div>", "not one box of panels"),
+        ('<div class="tips">\n<div class="tipc" id="tip-a" role="tooltip" hidden>a</div>\n',
+         '<div class="tipc" id="tip-a" role="tooltip" hidden>a</div>\n<div class="tips">\n',
+         "a panel outside the box"),
+    ],
+    ids=["a second name with no panel", "a panel no host names", "a panel under another's id",
+         "a panel twice", "a panel shown from the start", "no box", "a panel before the box"],
+)
+def test_each_breach_of_the_tooltips_is_refused(old: str, new: str, match: str) -> None:
+    assert old in PANELLED
+    with pytest.raises(AssertionError, match=match):
+        assert_every_tooltip_is_named(PANELLED.replace(old, new, 1))
```

Change `tests/lab/test_peaks_page.py`:

```diff
diff --git a/tests/lab/test_peaks_page.py b/tests/lab/test_peaks_page.py
index 0cf2b7c9..52cf7795 100644
--- a/tests/lab/test_peaks_page.py
+++ b/tests/lab/test_peaks_page.py
@@ -8,7 +8,7 @@ import pytest
 from tests.contrast import READS_AT, contrast, drawn
 from tests.lab.contact_nights import rich_contacts
 from tests.lab.openings import FIRST, night_html
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.peak_nights import (
     LISTED,
     VEIN,
@@ -74,8 +74,7 @@ def test_the_section_keeps_the_page_rules_and_speaks_french() -> None:
         html = page(night, {**ATTEMPTS, **{n: n for n in range(1, 12)}})
         assert_self_contained(html)
         assert ENGLISH.findall(visible_text(html)) == []
-        targets = set(re.findall(r'data-tip="([^"]+)"', html))
-        assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))
+        assert_every_tooltip_is_named(html)
 
 
 def test_the_section_follows_the_contacts() -> None:
```

Change `tests/lab/test_player_page.py`:

```diff
diff --git a/tests/lab/test_player_page.py b/tests/lab/test_player_page.py
index 048f8853..dbedfcd1 100644
--- a/tests/lab/test_player_page.py
+++ b/tests/lab/test_player_page.py
@@ -5,7 +5,7 @@ import re
 
 import pytest
 
-from tests.lab.page_rules import assert_self_contained
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from tests.lab.player_page import (
     BEFORE,
     GARROTE,
@@ -191,9 +191,7 @@ def test_a_raider_alive_in_no_phase_long_enough_is_told_so() -> None:
 def test_every_drawing_has_its_tooltip_with_the_range_and_the_nights() -> None:
     html = drawn(beside(5, given=1))
 
-    asked = set(re.findall(r'data-tip="([^"]+)"', html))
-    written = set(re.findall(r'class="tipc" id="([^"]+)"', html))
-    assert asked and asked <= written
+    assert_every_tooltip_is_named(html)
     [tip] = re.findall(r'id="tip-player\.damage\.1"[^>]*>(.*?)</div>', html, re.S)
     assert "02/01 : 50,0 k" in tip
     assert "Mages Givre dans ta situation : médiane 40,0 k" in tip
@@ -383,8 +381,7 @@ def test_the_cycle_s_tables_state_the_raider_beside_every_peer() -> None:
     assert "Une amélioration posée avant le pull et jamais touchée pendant" in text
     for figure in ("casts.703", "cooldown.385627", "first.385627", "silent", "own.1943"):
         assert f'data-tip="tip-player.{figure}"' in html
-    asked = set(re.findall(r'data-tip="([^"]+)"', html))
-    assert asked <= set(re.findall(r'class="tipc" id="([^"]+)"', html))
+    assert_every_tooltip_is_named(html)
 
 
 def test_a_spell_s_art_stands_beside_its_name() -> None:
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/adapters/render/test_look.py tests/adapters/render/test_panels.py tests/lab/test_boss_life_page.py tests/lab/test_boss_page.py tests/lab/test_contacts_page.py tests/lab/test_cooldowns_page.py tests/lab/test_deaths_page.py tests/lab/test_kit.py tests/lab/test_last_pull.py tests/lab/test_night_page.py tests/lab/test_opening_page.py tests/lab/test_page_rules.py tests/lab/test_peaks_page.py tests/lab/test_player_page.py <pinned> -q`
Expected: 15 failed, 817 passed. Each failure is one of the new or amended tests; the pinned-page tests still pass.

- [ ] **Step 3: Write the box and the engine**

Change `src/wowperf/adapters/render/_tips.html.j2`:

```diff
diff --git a/src/wowperf/adapters/render/_tips.html.j2 b/src/wowperf/adapters/render/_tips.html.j2
index cfec0c56..e7a25667 100644
--- a/src/wowperf/adapters/render/_tips.html.j2
+++ b/src/wowperf/adapters/render/_tips.html.j2
@@ -1,6 +1,12 @@
-{# ABOUTME: Every tooltip's panel, once, at the foot of the page: the ones its hosts named above. #}
-{# ABOUTME: It starts hidden and the page's script shows it; a page that named none writes none. #}
+{# ABOUTME: Every tooltip's panel, once, in one box at the foot of the page: those its hosts named. #}
+{# ABOUTME: Each starts hidden and the page's script shows it; a page that named none has no box. #}
 {% from "_macros.html.j2" import tip with context %}
 {% for panel_id, tooltip, heading, ability_id in panels %}
+{% if loop.first %}
+<div class="tips">
+{% endif %}
 {{ tip(panel_id, tooltip, heading, ability_id) }}
+{% if loop.last %}
+</div>
+{% endif %}
 {% endfor %}
```

Change `src/wowperf/adapters/render/base/base.css`:

```diff
diff --git a/src/wowperf/adapters/render/base/base.css b/src/wowperf/adapters/render/base/base.css
index fde2dab3..04d65474 100644
--- a/src/wowperf/adapters/render/base/base.css
+++ b/src/wowperf/adapters/render/base/base.css
@@ -39,7 +39,8 @@ td.num{white-space:nowrap}
 tbody tr[data-tip]:hover td{background:var(--line)}
 .ch{display:inline-block;border:1px solid var(--rule);border-radius:6px;padding:1px 8px;margin:2px 2px 2px 0;font-size:13px;white-space:nowrap}
 tfoot{border-top:2px solid var(--ink2);font-weight:700}
-.tipc{position:fixed;left:0;top:0;pointer-events:none;z-index:9;background:var(--panel);color:var(--ink);border:1px solid var(--rule);box-shadow:0 6px 20px rgba(0,0,0,.45);font-size:13px;line-height:1.4;padding:8px 10px;border-radius:8px;width:max-content;max-width:300px}
+.tips{position:fixed;left:0;top:0;pointer-events:none;z-index:9;display:grid;gap:4px;width:max-content;max-width:300px}
+.tipc{background:var(--panel);color:var(--ink);border:1px solid var(--rule);box-shadow:0 6px 20px rgba(0,0,0,.45);font-size:13px;line-height:1.4;padding:8px 10px;border-radius:8px}
 .tipc[hidden]{display:none}
-.tipc.foot{left:50%;top:auto;bottom:16px;transform:translateX(-50%)}
+.tips.foot{left:50%;top:auto;bottom:16px;transform:translateX(-50%)}
 @media(max-width:600px){.figs{grid-template-columns:repeat(2,minmax(0,1fr))}.fig1 b{font-size:24px}table{font-size:13px}th,td{padding:6px 4px}}
```

Change `src/wowperf/adapters/render/base/tips.js`:

```diff
diff --git a/src/wowperf/adapters/render/base/tips.js b/src/wowperf/adapters/render/base/tips.js
index 2f972aee..dc7299a0 100644
--- a/src/wowperf/adapters/render/base/tips.js
+++ b/src/wowperf/adapters/render/base/tips.js
@@ -1,21 +1,30 @@
 (function () {
-  var shown = null;
+  var box = document.querySelector(".tips");
+  var shown = [];
+  var named = null;
   function hide() {
-    if (shown) {
-      shown.hidden = true;
-      shown = null;
-    }
+    shown.forEach(function (tip) {
+      tip.hidden = true;
+    });
+    shown = [];
+    named = null;
   }
+  // A host names one panel or several, which the box stacks in the order named.
   function show(host) {
-    var tip = host ? document.getElementById(host.getAttribute("data-tip")) : null;
-    if (tip !== shown) {
+    var names = host ? host.getAttribute("data-tip") : null;
+    if (names !== named) {
       hide();
-      if (tip) {
-        tip.hidden = false;
-        shown = tip;
-      }
+      named = names;
+      (names || "").split(" ").forEach(function (name, place) {
+        var tip = document.getElementById(name);
+        if (tip) {
+          tip.hidden = false;
+          tip.style.order = place;
+          shown.push(tip);
+        }
+      });
     }
-    return tip;
+    return shown.length > 0;
   }
   function hostOf(target) {
     return target && target.closest ? target.closest("[data-tip]") : null;
@@ -28,29 +37,27 @@
       : "min(0px,100" + side + " - " + at + "px - 100%)";
   }
   document.addEventListener("pointermove", function (event) {
-    var tip = show(hostOf(event.target));
-    if (!tip) {
+    if (!show(hostOf(event.target))) {
       return;
     }
     var leftward = event.clientX > window.innerWidth / 2;
     var upward = event.clientY > window.innerHeight / 2;
-    tip.classList.remove("foot");
+    box.classList.remove("foot");
     var x = event.clientX + (leftward ? -14 : 14);
     var y = event.clientY + (upward ? -14 : 14);
-    tip.style.left = x + "px";
-    tip.style.top = y + "px";
-    tip.style.transform =
+    box.style.left = x + "px";
+    box.style.top = y + "px";
+    box.style.transform =
       "translate(" + slide(x, leftward, "vw") + "," + slide(y, upward, "vh") + ")";
   });
   document.addEventListener("focusin", function (event) {
-    var tip = show(hostOf(event.target));
-    if (!tip) {
+    if (!show(hostOf(event.target))) {
       return;
     }
-    tip.style.left = "";
-    tip.style.top = "";
-    tip.style.transform = "";
-    tip.classList.add("foot");
+    box.style.left = "";
+    box.style.top = "";
+    box.style.transform = "";
+    box.classList.add("foot");
   });
   document.addEventListener("focusout", hide);
   document.addEventListener("keydown", function (event) {
```

- [ ] **Step 4: Write the pinned pages again**

All five move, each by the box around its panels, the `.tips` and `.tipc` rules, and the script. Read the diff of `tests/adapters/render/golden/night.html`: it holds nothing else. That page now weighs 100,835 bytes.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/adapters/render/test_look.py tests/adapters/render/test_panels.py tests/lab/test_boss_life_page.py tests/lab/test_boss_page.py tests/lab/test_contacts_page.py tests/lab/test_cooldowns_page.py tests/lab/test_deaths_page.py tests/lab/test_kit.py tests/lab/test_last_pull.py tests/lab/test_night_page.py tests/lab/test_opening_page.py tests/lab/test_page_rules.py tests/lab/test_peaks_page.py tests/lab/test_player_page.py <pinned> -q`
Expected: 832 passed

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 6: Commit**

```text
Place one box of tooltip panels, and let a host name several

A point on a death card's curve stands for every event of its instant,
so it has several panels to show. The engine placed one panel; it now
places the box that holds them all and shows those a host names, in
the order named. The lab's pages already wrote that box, so only the
core's panels move into one, and the lab's tests read each word of a
host's names.
```

---

### Task 2: The walk: never under nothing, and the death is a reading

Design §5.2. Two rules change how the life is walked between readings, and a third lets a hit state the life it left, which the lab's cards will give in pull request 3 and the core's loader never does.

**Files:**
- Modify: `src/wowperf/domain/analysis/recap.py`
- Modify: `src/wowperf/domain/report/deaths.py`
- Modify: `src/wowperf/domain/report/health_curve.py`
- Test: `tests/domain/analysis/test_recap_timeline.py`
- Test: `tests/domain/report/test_build_deaths.py`
- Test: `tests/domain/report/test_build_health_curve.py`

**Interfaces:**
- Produces: `RecapEvent.is_killing_blow: bool = False`, `RecapEvent.hit_points: int | None = None`, `RecapEvent.max_hit_points: int | None = None`.
- Produces: `recap_timeline` marks one event as the killing blow: the last hit, among the card's events, of the ability `lethal_hit(loaded.damage_taken, death)` returns. None where `lethal_hit` finds none or its hit is before the window.

  > **Amended 2026-12-26**, on the owner's word: the event marked is `lethal_hit`'s own row. Two rows can share the blow's instant, and the class is read from the first of them.
- Produces: `with_health` never gives a life under nothing; a hit whose `hit_points` and `max_hit_points` are both set replaces the arithmetic for that hit and anchors a walk that had no reading; from the killing blow on every row reads 0, whatever follows. With no anchor at all the rows keep `None`.
- Produces: `build_health_curve`'s line ends at `PLOT_BOTTOM` at `PLOT_X1`, always; a line that would begin at the death is no curve.

- [ ] **Step 1: Write the tests**

Change `tests/domain/analysis/test_recap_timeline.py`:

```diff
diff --git a/tests/domain/analysis/test_recap_timeline.py b/tests/domain/analysis/test_recap_timeline.py
index db740a4f..3f11fecb 100644
--- a/tests/domain/analysis/test_recap_timeline.py
+++ b/tests/domain/analysis/test_recap_timeline.py
@@ -171,6 +171,129 @@ def test_the_killing_blow_clamps_at_zero_rather_than_going_negative() -> None:
     assert with_health(events, (a_sample(50_000, 20_000),), 50_000)[0].health_percent == 0
 
 
+def test_a_heal_after_a_hit_larger_than_the_life_left_adds_from_nothing() -> None:
+    # 20,000 left and 500,000 taken: the life is nothing, not 480,000 short of it,
+    # so a heal of 30,000 brings it to 30%.
+    events = (
+        RecapEvent(kind=HIT, timestamp_ms=55_000, ability_name="x", amount=500_000),
+        RecapEvent(kind=HEAL, timestamp_ms=56_000, ability_name="h", amount=30_000),
+    )
+    percents = [e.health_percent for e in with_health(events, (a_sample(50_000, 20_000),), 50_000)]
+    assert percents == [0, 30]
+
+
+def test_a_heal_logged_after_the_killing_blow_leaves_the_life_at_nothing() -> None:
+    # The blow takes less than the arithmetic says was left, which is where the
+    # death has to win over the walk.
+    events = (
+        RecapEvent(
+            kind=HIT, timestamp_ms=59_900, ability_name="x", amount=10_000, is_killing_blow=True
+        ),
+        RecapEvent(kind=HEAL, timestamp_ms=59_950, ability_name="h", amount=30_000),
+    )
+    percents = [e.health_percent for e in with_health(events, (a_sample(50_000, 50_000),), 50_000)]
+    assert percents == [0, 0]
+
+
+def test_a_reading_after_the_killing_blow_leaves_the_life_at_nothing() -> None:
+    events = (
+        RecapEvent(
+            kind=HIT, timestamp_ms=59_900, ability_name="x", amount=50_000, is_killing_blow=True
+        ),
+        RecapEvent(kind=CAST, timestamp_ms=59_950, ability_name="y"),
+    )
+    samples = (a_sample(50_000, 50_000), a_sample(59_950, 40_000))
+    assert [e.health_percent for e in with_health(events, samples, 50_000)] == [0, 0]
+
+
+def test_a_life_stated_after_a_hit_replaces_the_arithmetic_and_the_maximum() -> None:
+    # The arithmetic says 90,000 of 100,000. The hit says 60,000 of 120,000, and the
+    # next hit is taken off that, against that maximum.
+    events = (
+        RecapEvent(
+            kind=HIT, timestamp_ms=55_000, ability_name="x", amount=10_000,
+            hit_points=60_000, max_hit_points=120_000,
+        ),
+        RecapEvent(kind=HIT, timestamp_ms=56_000, ability_name="x", amount=30_000),
+    )
+    percents = [e.health_percent for e in with_health(events, (a_sample(50_000, 100_000),), 50_000)]
+    assert percents == [50, 25]
+
+
+def test_a_life_stated_after_a_hit_anchors_a_walk_with_no_reading() -> None:
+    events = (
+        RecapEvent(kind=HIT, timestamp_ms=54_000, ability_name="x", amount=10_000),
+        RecapEvent(
+            kind=HIT, timestamp_ms=55_000, ability_name="x", amount=10_000,
+            hit_points=60_000, max_hit_points=100_000,
+        ),
+        RecapEvent(kind=HIT, timestamp_ms=56_000, ability_name="x", amount=10_000),
+    )
+    assert [e.health_percent for e in with_health(events, (), 50_000)] == [None, 60, 50]
+
+
+def test_a_life_stated_by_the_killing_blow_itself_does_not_outlive_it() -> None:
+    events = (
+        RecapEvent(
+            kind=HIT, timestamp_ms=59_900, ability_name="x", amount=10_000, is_killing_blow=True,
+            hit_points=40_000, max_hit_points=100_000,
+        ),
+    )
+    assert [e.health_percent for e in with_health(events, (), 50_000)] == [0]
+
+
+def test_a_killing_blow_on_a_walk_with_no_reading_states_no_life() -> None:
+    events = (
+        RecapEvent(
+            kind=HIT, timestamp_ms=59_900, ability_name="x", amount=10_000, is_killing_blow=True
+        ),
+        RecapEvent(kind=HEAL, timestamp_ms=59_950, ability_name="h", amount=30_000),
+    )
+    assert [e.health_percent for e in with_health(events, (), 50_000)] == [None, None]
+
+
+def test_a_first_reading_after_the_killing_blow_anchors_the_walk_at_nothing() -> None:
+    events = (
+        RecapEvent(
+            kind=HIT, timestamp_ms=59_900, ability_name="x", amount=10_000, is_killing_blow=True
+        ),
+        RecapEvent(kind=CAST, timestamp_ms=59_950, ability_name="y"),
+    )
+    samples = (a_sample(59_950, 40_000),)
+    assert [e.health_percent for e in with_health(events, samples, 50_000)] == [None, 0]
+
+
+def test_the_timeline_marks_the_killing_blow_and_no_other_hit() -> None:
+    # An earlier hit of the same ability, and a tick of another one after the blow.
+    run = loaded(
+        damage_taken=(
+            a_hit(55_000, 10), a_hit(59_900, 20), a_hit(59_950, 30).model_copy(
+                update={"ability_id": 2}
+            ),
+        ),
+    )
+    death = a_death().model_copy(update={"killing_blow_id": 1})
+    marks = [(e.timestamp_ms, e.is_killing_blow) for e in recap_timeline(run, death)]
+    assert marks == [(55_000, False), (59_900, True), (59_950, False)]
+
+
+def test_of_two_rows_sharing_the_killing_blows_moment_the_last_is_marked() -> None:
+    run = loaded(damage_taken=(a_hit(59_900, 10), a_hit(59_900, 20)))
+    death = a_death().model_copy(update={"killing_blow_id": 1})
+    marks = [(e.amount, e.is_killing_blow) for e in recap_timeline(run, death)]
+    assert marks == [(10, False), (20, True)]
+
+
+def test_no_row_is_marked_where_the_killing_blow_is_unknown_or_before_the_window() -> None:
+    run = loaded(damage_taken=(a_hit(49_000, 10), a_hit(59_900, 20).model_copy(
+        update={"ability_id": 2}
+    )))
+    unnamed = a_death()
+    before_the_window = a_death().model_copy(update={"killing_blow_id": 1})
+    for death in (unnamed, before_the_window):
+        assert [e.is_killing_blow for e in recap_timeline(run, death)] == [False]
+
+
 def test_the_percentage_uses_the_latest_sampled_maximum() -> None:
     events = (RecapEvent(kind=HIT, timestamp_ms=55_000, ability_name="x", amount=0),)
     samples = (a_sample(50_000, 60_000, maximum=120_000),)
```

Change `tests/domain/report/test_build_deaths.py`:

```diff
diff --git a/tests/domain/report/test_build_deaths.py b/tests/domain/report/test_build_deaths.py
index 37c3972e..57a85344 100644
--- a/tests/domain/report/test_build_deaths.py
+++ b/tests/domain/report/test_build_deaths.py
@@ -22,6 +22,7 @@ from wowperf.domain.model import LoadedRun, Player
 from wowperf.domain.report.build import build_report
 from wowperf.domain.report.deaths import (
     CONSUMABLE_CAVEAT,
+    HEALTH_METHOD,
     NO_CONSUMABLE_DATA,
     NO_TIMELINE_EVENT,
     TRIMMED_CARD_NOTE,
@@ -567,6 +568,11 @@ def test_the_provenance_states_the_health_method_only_when_a_card_has_a_health_c
     assert bare.provenance.methods == ()
 
 
+def test_the_health_method_says_the_life_stops_at_nothing_and_ends_at_the_killing_blow() -> None:
+    assert "never under nothing" in HEALTH_METHOD
+    assert "from the killing blow on it is nothing" in HEALTH_METHOD
+
+
 def a_loaded_with_a_healer(deaths: tuple[Death, ...]) -> LoadedRun:
     return LoadedRun(
         run=a_run(players=(a_player(), a_healer()), pulls=(a_pull(0, 0, 120_000),)),
@@ -633,6 +639,26 @@ def test_a_death_card_carries_a_health_curve_when_the_run_up_reported_health() -
     assert [reading.percent for reading in curve.readings] == [100]
 
 
+def test_a_card_reads_nothing_from_the_killing_blow_on_whatever_heal_follows() -> None:
+    # The blow takes less than the arithmetic says was left, and a heal is logged
+    # between it and the death.
+    death = a_death(1, 60_000).model_copy(update={"killing_blow_id": 1})
+    loaded = a_loaded_with((death,), (a_hit(1, 59_900, "Frigid Roar", 10_000),)).model_copy(
+        update={
+            "health_samples": (a_reading(50_000, 50_000),),
+            "healing": (
+                HealingEvent(actor_id=1, source_id=2, ability_id=7, ability_name="Rejuvenation",
+                             amount=30_000, timestamp_ms=59_950),
+            ),
+        }
+    )
+    card = build_deaths(loaded, NO_DEFENSIVES, NO_CONSUMABLES)[0]
+    assert [row.health for row in card.timeline] == ["0%", "0%"]
+    assert card.health_curve is not None
+    end = card.health_curve.points[-1]
+    assert (end.x, end.y) == (card.health_curve.plot_x1, card.health_curve.plot_y1)
+
+
 def test_a_death_card_carries_no_curve_when_nothing_reported_health() -> None:
     loaded = a_loaded_with((a_death(1, 60_000),), (a_hit(1, 54_200, "Snowdrift", 82_410),))
     assert build_deaths(loaded, NO_DEFENSIVES, NO_CONSUMABLES)[0].health_curve is None
```

Change `tests/domain/report/test_build_health_curve.py`:

```diff
diff --git a/tests/domain/report/test_build_health_curve.py b/tests/domain/report/test_build_health_curve.py
index 8c12bd1b..7fbb1b87 100644
--- a/tests/domain/report/test_build_health_curve.py
+++ b/tests/domain/report/test_build_health_curve.py
@@ -86,10 +86,29 @@ def test_events_sharing_a_moment_add_no_level_run() -> None:
     assert corners(curve)[:2] == [(x_at(0.5), y_at(90)), (x_at(0.5), y_at(30))]
 
 
-def test_the_line_runs_on_to_the_death_at_its_last_value() -> None:
+def test_the_line_runs_on_to_the_death_at_its_last_value_and_drops_there() -> None:
+    # No row is the killing blow, so nothing says when the life went: it is held to
+    # the death, which is the one moment known to have ended it.
     curve = build_health_curve((an_event(55_000, 30),), (), a_death())
     assert curve is not None
-    assert corners(curve)[-1] == (PLOT_X1, y_at(30))
+    assert corners(curve)[1:] == [(PLOT_X1, y_at(30)), (PLOT_X1, PLOT_BOTTOM)]
+
+
+def test_the_line_runs_along_nothing_from_the_killing_blow_to_the_death() -> None:
+    blow = an_event(59_000, 0).model_copy(update={"is_killing_blow": True})
+    curve = build_health_curve((an_event(55_000, 30), blow), (), a_death())
+    assert curve is not None
+    assert corners(curve)[1:] == [
+        (x_at(0.9), y_at(30)),
+        (x_at(0.9), PLOT_BOTTOM),
+        (PLOT_X1, PLOT_BOTTOM),
+    ]
+
+
+def test_both_line_legends_say_the_life_stops_at_nothing_and_ends_there() -> None:
+    for legend in (LINE_LEGEND, UNANCHORED_LINE_LEGEND):
+        assert "never under nothing" in legend
+        assert "nothing at the death" in legend
 
 
 def test_events_before_the_first_reading_are_not_drawn() -> None:
@@ -168,13 +187,15 @@ def test_an_event_that_moves_nothing_adds_no_corner() -> None:
     held = (an_event(51_000, 90), an_event(53_000, 90), an_event(55_000, 90))
     curve = build_health_curve(held, (), a_death())
     assert curve is not None
-    assert corners(curve) == [(x_at(0.1), y_at(90)), (PLOT_X1, y_at(90))]
+    assert corners(curve) == [
+        (x_at(0.1), y_at(90)), (PLOT_X1, y_at(90)), (PLOT_X1, PLOT_BOTTOM)
+    ]
 
 
 def test_there_is_no_curve_when_the_line_would_have_no_length() -> None:
     # The one event carrying health lands at the instant of death, so the line has
-    # nowhere to run. A polyline of one point paints nothing, and the legend beside
-    # it would grade a line that is not on the page.
+    # nowhere to run: only the drop to nothing is left, a stroke on the plot's own
+    # edge, and the legend beside it would grade arithmetic that is not on the page.
     assert build_health_curve((an_event(60_000, 40),), (), a_death()) is None
 
 
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/domain/analysis/test_recap_timeline.py tests/domain/report/test_build_deaths.py tests/domain/report/test_build_health_curve.py <pinned> -q`
Expected: 15 failed, 290 passed. Each failure is one of the new or amended tests; the pinned-page tests still pass.

- [ ] **Step 3: Write the walk and the drop**

Change `src/wowperf/domain/analysis/recap.py`:

```diff
diff --git a/src/wowperf/domain/analysis/recap.py b/src/wowperf/domain/analysis/recap.py
index bd0c5bec..f8e647c6 100644
--- a/src/wowperf/domain/analysis/recap.py
+++ b/src/wowperf/domain/analysis/recap.py
@@ -69,15 +69,18 @@ class RecapEvent(Frozen):
     overkill: int = 0
     is_area: bool = False
     is_tick: bool = False
+    # The one hit the death names as what killed the player, where the log carries it.
+    is_killing_blow: bool = False
+    # The life the log states after this hit and its maximum, where it states one.
+    hit_points: int | None = None
+    max_hit_points: int | None = None
 
 
 def health_percent(hit_points: int, max_hit_points: int) -> int | None:
     """A health figure as a share of the maximum, or None when the maximum is unusable.
 
-    Clamped to nought and a hundred. The arithmetic between two readings can
-    overshoot either end — a hit landing after the log stopped reporting, a heal
-    the reconstruction double-counts — and a figure outside the range would be a
-    claim the log never made.
+    Clamped to nought and a hundred: a figure outside the range would be a claim
+    the log never made, whichever caller's arithmetic or reading it came from.
     """
     if max_hit_points <= 0:
         return None
@@ -165,6 +168,19 @@ def recap_timeline(loaded: LoadedFight, death: Death) -> tuple[RecapEvent, ...]:
                 )
             )
     events.sort(key=lambda event: (event.timestamp_ms, KIND_ORDER[event.kind]))
+    lethal = lethal_hit(loaded.damage_taken, death)
+    if lethal is not None:
+        blows = [
+            index
+            for index, event in enumerate(events)
+            if event.kind == HIT and event.ability_id == lethal.ability_id
+        ]
+        # None where the blow landed before the window opened. Otherwise the last hit
+        # of its ability is the blow: the window ends at the death, and `lethal_hit`
+        # takes the latest at or before it. Where several share its moment, what the
+        # others took came off first.
+        if blows:
+            events[blows[-1]] = events[blows[-1]].model_copy(update={"is_killing_blow": True})
     samples = tuple(
         sorted(
             (sample for sample in loaded.health_samples if sample.actor_id == actor),
@@ -183,16 +199,23 @@ def with_health(
 
     The anchor is the latest reading at or before the window opens, or failing
     that the first reading inside it; rows before any anchor carry no value.
-    Walking forward, a hit subtracts what reached health, a heal adds its
-    amount capped at the sampled maximum, an absorb changes nothing because the
-    shield took it, a cast changes nothing because it is there for what the
-    player was doing, and a reading replaces the running value outright. When a
-    reading disagrees with the arithmetic the reading wins and nothing is said:
-    the drift came from an event the log did not carry, and the reading is the
-    only fact available. `samples` must be sorted by time.
+    Walking forward, a hit subtracts what reached health and never takes the
+    life under nothing, a heal adds its amount capped at the sampled maximum, an
+    absorb changes nothing because the shield took it, a cast changes nothing
+    because it is there for what the player was doing, and a reading replaces the
+    running value outright. When a reading disagrees with the arithmetic the
+    reading wins and nothing is said: the drift came from an event the log did
+    not carry, and the reading is the only fact available. A hit that states the
+    life it left is such a reading, taken after it: it stands in place of the
+    arithmetic for that hit, and anchors a walk that had none.
+
+    The death is a reading too. From the killing blow on the life is nothing,
+    whatever heal or reading the log carries after it; a walk with no anchor
+    still states no life there. `samples` must be sorted by time.
     """
     running: int | None = None
     maximum = 0
+    dead = False
     pending = list(samples)
     while pending and pending[0].timestamp_ms <= window_start_ms:
         sample = pending.pop(0)
@@ -203,11 +226,20 @@ def with_health(
         while pending and pending[0].timestamp_ms <= event.timestamp_ms:
             sample = pending.pop(0)
             running, maximum = sample.hit_points, sample.max_hit_points
-        if running is not None:
+        if (
+            event.kind == HIT
+            and event.hit_points is not None
+            and event.max_hit_points is not None
+        ):
+            running, maximum = event.hit_points, event.max_hit_points
+        elif running is not None:
             if event.kind == HIT:
-                running -= event.amount
+                running = max(running - event.amount, 0)
             elif event.kind == HEAL:
                 running = min(running + event.amount, maximum)
+        dead = dead or event.is_killing_blow
+        if dead and running is not None:
+            running = 0
         percent = None if running is None else health_percent(running, maximum)
         rows.append(event.model_copy(update={"health_percent": percent}))
     return tuple(rows)
```

Change `src/wowperf/domain/report/deaths.py`:

```diff
diff --git a/src/wowperf/domain/report/deaths.py b/src/wowperf/domain/report/deaths.py
index 3cca27b5..0976ceff 100644
--- a/src/wowperf/domain/report/deaths.py
+++ b/src/wowperf/domain/report/deaths.py
@@ -112,8 +112,9 @@ qualifies rather than several screens below it.
 
 HEALTH_METHOD = (
     "Health on a death card is reconstructed: the log states a player's health only on their "
-    "own casts, so between readings each hit is subtracted and each heal added, and the next "
-    "reading replaces the running value. The curve's line and the recap's health column are "
+    "own casts, so between readings each hit is subtracted and each heal added, never under "
+    "nothing, and the next reading replaces the running value; from the killing blow on it is "
+    "nothing. The curve's line and the recap's health column are "
     "badged derived for that reason, and the dots on the curve are the readings themselves."
 )
 
```

Change `src/wowperf/domain/report/health_curve.py`:

```diff
diff --git a/src/wowperf/domain/report/health_curve.py b/src/wowperf/domain/report/health_curve.py
index 6dc9fedb..5e02dea9 100644
--- a/src/wowperf/domain/report/health_curve.py
+++ b/src/wowperf/domain/report/health_curve.py
@@ -63,14 +63,16 @@ reading of its own -- a row lights its marker, and a press its cover window, eit
 so it closes both `LINE_LEGEND` and `UNANCHORED_LINE_LEGEND`."""
 
 LINE_LEGEND = (
-    f"Between dots the line is arithmetic: each hit subtracted, each heal added. "
+    f"Between dots the line is arithmetic: each hit subtracted, each heal added, never under "
+    f"nothing, and nothing at the death. "
     f"{INTERACTION_LEGEND}"
 )
 """What joins the dots, and the claim the derived badge grades."""
 
 UNANCHORED_LINE_LEGEND = (
     f"The log stated this player's health at no moment this axis covers, so the whole "
-    f"line is arithmetic from the last reading before it. {INTERACTION_LEGEND}"
+    f"line is arithmetic from the last reading before it, never under nothing, and nothing at "
+    f"the death. {INTERACTION_LEGEND}"
 )
 """Said instead of the two sentences above when the run-up carried no reading.
 
@@ -111,7 +113,10 @@ def _step(plotted: list[tuple[int, int]], start_ms: int, span_ms: int) -> tuple[
     event's moment and only there to its value, and a slope — which would claim
     a gradual drain nothing measured — never appears. Events sharing a moment
     add the drop alone, having no time between them to run level for. The last
-    value carries on to the death for the same reason every other one is held.
+    value carries on to the death for the same reason every other one is held,
+    and drops to nothing there: the player died, which is the one thing known
+    about their health at that moment. A line already at nothing since the
+    killing blow has no drop left to draw.
 
     Only a change earns a corner. Most events of a run-up move nothing — a cast,
     a hit a shield swallowed whole — and a vertex apiece would land in the page
@@ -130,6 +135,8 @@ def _step(plotted: list[tuple[int, int]], start_ms: int, span_ms: int) -> tuple[
         points.append(CurvePoint(x=x, y=y))
     if points[-1].x != PLOT_X1:
         points.append(CurvePoint(x=PLOT_X1, y=points[-1].y))
+    if points[-1].y != PLOT_BOTTOM:
+        points.append(CurvePoint(x=PLOT_X1, y=PLOT_BOTTOM))
     return tuple(points)
 
 
@@ -167,10 +174,10 @@ def build_health_curve(
     than at the axis's edge: before that there is no reading to anchor the
     arithmetic, and a line drawn there would be invention.
 
-    A line of one point is no line: a polyline paints nothing for it, and the
-    legend beside it would grade a mark that is not on the page. That card gets
-    None and falls back to its table, the same as one the log reported nothing
-    for.
+    A line that begins at the death is no line: it has no time to run over, only
+    the drop on the plot's own edge, and the legend beside it would grade
+    arithmetic between moments that are not there. That card gets None and falls
+    back to its table, the same as one the log reported nothing for.
     """
     start_ms = window_start(death)
     span_ms = death.timestamp_ms - start_ms
@@ -192,7 +199,7 @@ def build_health_curve(
             )
         )
     points = _step(plotted, start_ms, span_ms)
-    if len(points) < 2:
+    if points[0].x == PLOT_X1:
         return None
     return HealthCurve(
         width=CURVE_WIDTH,
```

- [ ] **Step 4: Write the pinned pages again**

No pinned page moves: none draws a health curve yet, and the method that says how the health is read is written on a page only where one is drawn. `git diff --stat` on the pinned pages is empty.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/domain/analysis/test_recap_timeline.py tests/domain/report/test_build_deaths.py tests/domain/report/test_build_health_curve.py <pinned> -q`
Expected: 305 passed

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 6: Commit**

```text
Walk a death's health down to nothing, and no further

Between two readings the life was arithmetic that could go under
nothing, and a heal logged between the killing blow and the death left
the line above nothing at a death. The walk now stops at nothing, and
from the killing blow on the life is nothing whatever follows. A hit
may state the life it left, which stands in place of the arithmetic:
the core's loader gives none, and the lab's cards will.
```

---

### Task 3: The judgement on the card: class, speed, sentence, what hit

Design §5.1 and §5.3. The builder reads the rules of pull request 1 for each death. The template is not touched: nothing of this is drawn before Task 5, except one method in the Provenance.

**Files:**
- Modify: `src/wowperf/domain/report/build.py`
- Modify: `src/wowperf/domain/report/deaths.py`
- Modify: `src/wowperf/domain/report/model.py`
- Modify: `src/wowperf/domain/report/raid_build.py`
- Test: `tests/adapters/render/test_html_invariants.py`
- Test, new: `tests/domain/report/test_death_judgement.py`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/minimal.html`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/raid.html`

**Interfaces:**
- Consumes: `judge_death`, `last_of_life`, `death_class`, `tenths`, `DeathKind`, `LastOfLife` from `domain/analysis/death_kinds.py`; `what_hit`, `last_blows`, `Blow` from `domain/analysis/what_hit.py`; `RecapEvent.is_killing_blow` from Task 2.
- Produces on `DeathCard`: `death_class: str` (the `DeathClass` value), `class_label: str`, `speed: str` (« 4 hits in 1.2 s », « 1 hit », « 3 hits at the same instant », or ""), `class_badge: Badge | None`, `sentence: str`, `sentence_badge: Badge | None`, `what_hit: WhatHitTable | None`.
- Produces: `WhatHitTable(rows, taken_heading, has_last, small_note, badge)` and `WhatHitRow(ability, ability_id, hits, largest, taken, width, last)`. The table is None on a trimmed card, where the maximum life is unknown, where no hit took anything, and where one ability alone hit.
- Produces: `CLASS_LABELS`, `DEATH_CLASS_METHOD` and `death_methods(cards, *, trimmed=False) -> tuple[str, ...]`, which `build.py` and `raid_build.py` call in place of adding `HEALTH_METHOD` themselves.
- The player's previous death is the latest entry of `loaded.deaths` with the same `actor_id` strictly before this one. The sentence and the table count only what came after it.

- [ ] **Step 1: Write the tests**

Change `tests/adapters/render/test_html_invariants.py`:

```diff
diff --git a/tests/adapters/render/test_html_invariants.py b/tests/adapters/render/test_html_invariants.py
index 80590b1c..d4ea3dd7 100644
--- a/tests/adapters/render/test_html_invariants.py
+++ b/tests/adapters/render/test_html_invariants.py
@@ -65,6 +65,7 @@ from wowperf.domain.report.model import (
     Timeline,
     TimelineBlock,
     TimelineTrack,
+    WhatHitRow,
     all_ledger_rows,
 )
 from wowperf.domain.report.note import Note
@@ -1128,6 +1129,9 @@ NUMBERS_THAT_ARE_NOT_TOTALS = {
     (RecapRow, "ability_id"),  # a spell's identity, not a duration
     (AvailabilityRow, "ability_id"),  # a spell's identity, not a duration
     (DeathCard, "killing_blow_id"),  # a spell's identity, not a duration
+    (WhatHitRow, "ability_id"),  # a spell's identity, not a duration
+    (WhatHitRow, "hits"),  # how many times one ability hit, not a duration
+    (WhatHitRow, "width"),  # a bar's share of the widest bar, not a duration
     (LedgerRow, "ability_id"),  # a spell's identity, not a duration
     (ComparisonRow, "ability_id"),  # a spell's identity, not a duration
     (GridColumn, "ability_id"),  # a spell's identity, not a duration
```

Create `tests/domain/report/test_death_judgement.py`:

```python
# ABOUTME: What a death card says of how the player died: the class, the speed, one sentence of
# ABOUTME: figures, and what hit them ability by ability. Read off `build_deaths` on small runs.

import pytest

from tests.domain.report.test_build_deaths import a_loaded_with, a_player
from tests.domain.report.test_build_frame import FETCHED, NO_CONSUMABLES, NO_DEFENSIVES
from tests.domain.report.test_night_build import a_night
from wowperf.domain.events import DamageTakenEvent, Death, HealingEvent, HealthSample
from wowperf.domain.model import LoadedRun
from wowperf.domain.report.build import build_report
from wowperf.domain.report.deaths import build_deaths
from wowperf.domain.report.model import Badge, DeathCard
from wowperf.domain.report.raid_build import build_raid_report
from wowperf.domain.season import Roles

LIFE = 100_000
DIES_AT = 60_000
VENOM = 1
ACID = 2
ROAR = 3
BITE = 4
STING = 5
NAMES = {
    0: "Unknown Ability", VENOM: "Venom Bolt", ACID: "Acid Pool", ROAR: "Frigid Roar",
    BITE: "Bite", STING: "Sting",
}
DERIVED = Badge(label="derived", tint="badge-derived")


def died(at_ms: int = DIES_AT, *, actor: int = 1, ability: int = VENOM) -> Death:
    return Death(
        player_name="Stonewake", actor_id=actor, timestamp_ms=at_ms, killing_blow="Venom Bolt",
        killing_blow_id=ability, pull_index=0,
    )


def hit(
    at_ms: int, health: int, ability: int = VENOM, *, absorbed: int = 0, overkill: int = 0
) -> DamageTakenEvent:
    return DamageTakenEvent(
        actor_id=1, ability_id=ability, ability_name=NAMES[ability], amount=health + absorbed,
        timestamp_ms=at_ms, health_damage=health, absorbed=absorbed, overkill=overkill,
    )


def healed(at_ms: int, amount: int, *, absorbed: bool = False) -> HealingEvent:
    return HealingEvent(
        actor_id=1, source_id=2, ability_id=7, ability_name="Rejuvenation", amount=amount,
        timestamp_ms=at_ms, absorbed=absorbed,
    )


def reading(at_ms: int = 1_000, hit_points: int = LIFE) -> HealthSample:
    """Before the run-up by default, so that it gives the maximum life and no first reading."""
    return HealthSample(
        actor_id=1, timestamp_ms=at_ms, hit_points=hit_points, max_hit_points=LIFE
    )


def a_run_of(
    *hits: DamageTakenEvent,
    deaths: tuple[Death, ...] | None = None,
    healing: tuple[HealingEvent, ...] = (),
    readings: tuple[HealthSample, ...] | None = None,
) -> LoadedRun:
    return a_loaded_with((died(),) if deaths is None else deaths, hits).model_copy(update={
        "healing": healing,
        "health_samples": (reading(),) if readings is None else readings,
    })


def cards_of(loaded: LoadedRun, *, trimmed: bool = False) -> tuple[DeathCard, ...]:
    return build_deaths(loaded, NO_DEFENSIVES, NO_CONSUMABLES, trimmed=trimmed)


def card_of(loaded: LoadedRun, *, trimmed: bool = False) -> DeathCard:
    (card,) = cards_of(loaded, trimmed=trimmed)
    return card


ONE_CLASS_EACH = (
    ((hit(DIES_AT, 10_000, overkill=LIFE),), "scripted", "Lethal mechanic", ""),
    ((hit(DIES_AT, 80_000),), "one_shot", "One-shot", ""),
    ((hit(59_100, 50_000), hit(DIES_AT, 30_000)), "under_one", "In under 1 s", "2 hits in 0.9 s"),
    (
        (hit(58_800, 50_000), hit(DIES_AT, 30_000)),
        "one_to_three", "In 1 to 3 s", "2 hits in 1.2 s",
    ),
    ((hit(56_000, 50_000), hit(DIES_AT, 30_000)), "over_three", "In over 3 s", "2 hits in 4.0 s"),
    ((), "unjudged", "Not judged", ""),
)


@pytest.mark.parametrize("trimmed", [False, True])
@pytest.mark.parametrize(("hits", "death_class", "label", "speed"), ONE_CLASS_EACH)
def test_a_card_says_how_the_death_came_and_how_fast(
    hits: tuple[DamageTakenEvent, ...], death_class: str, label: str, speed: str, trimmed: bool
) -> None:
    card = card_of(a_run_of(*hits), trimmed=trimmed)

    assert (card.death_class, card.class_label, card.speed) == (death_class, label, speed)
    assert card.class_badge == DERIVED


def test_a_life_taken_by_one_hit_has_a_speed_with_no_time() -> None:
    # Under eighty percent of a life, so a burst and not a one-shot.
    assert card_of(a_run_of(hit(DIES_AT, 75_000))).speed == "1 hit"


def test_hits_whose_time_rounds_to_no_tenth_landed_at_the_same_instant() -> None:
    at_once = a_run_of(hit(59_951, 30_000), hit(59_960, 20_000), hit(DIES_AT, 30_000))
    a_tenth = a_run_of(hit(59_950, 30_000), hit(59_960, 20_000), hit(DIES_AT, 30_000))

    assert card_of(at_once).speed == "3 hits at the same instant"
    assert card_of(a_tenth).speed == "3 hits in 0.1 s"


def test_a_life_is_not_read_back_past_the_player_s_latest_death_before_this_one() -> None:
    hits = (hit(54_000, 60_000), hit(DIES_AT, 40_000))
    # Listed out of order, as a stream may list them.
    own = a_run_of(*hits, deaths=(died(55_000), died(40_000), died()))
    another_s = a_run_of(*hits, deaths=(died(55_000, actor=2), died()))

    assert cards_of(own)[-1].speed == ""
    assert cards_of(another_s)[-1].speed == "2 hits in 6.0 s"


def test_the_sentence_holds_the_first_reading_the_blow_the_life_taken_and_what_was_received(
) -> None:
    card = card_of(a_run_of(
        hit(52_000, 95_000, ACID, absorbed=16_000), hit(DIES_AT, 31_000),
        healing=(healed(55_000, 30_000), healed(56_000, 8_000),
                 healed(52_000, 12_000, absorbed=True)),
        readings=(reading(50_400, 84_000), reading(53_000, 20_000)),
    ))

    assert card.sentence == (
        "Health was at 84% 9.6 s before the death. "
        "The killing blow took what was left: 31%. "
        "In 10 seconds: 142% of a life taken, shields included. "
        "Healing received: 38%, shields: 12%."
    )
    assert card.sentence_badge == DERIVED


def test_the_sentence_leaves_the_first_reading_out_where_the_run_up_holds_none() -> None:
    assert card_of(a_run_of(hit(DIES_AT, 80_000))).sentence == (
        "The killing blow took what was left: 80%. "
        "In 10 seconds: 80% of a life taken, shields included. "
        "Healing received: 0%, shields: 0%."
    )


def test_the_sentence_names_no_blow_that_is_unknown_or_took_no_health() -> None:
    unknown = card_of(a_run_of(hit(DIES_AT, 50_000), deaths=(died(ability=0),)))
    soaked = card_of(a_run_of(hit(59_000, 50_000, ACID), hit(DIES_AT, 0, absorbed=9_000)))

    assert "In 10 seconds: 50%" in unknown.sentence
    assert "killing blow" not in unknown.sentence
    assert "In 10 seconds: 59%" in soaked.sentence
    assert "killing blow" not in soaked.sentence


def test_a_run_up_with_no_hit_says_only_what_was_received() -> None:
    card = card_of(a_run_of(healing=(healed(55_000, 38_000),)))

    assert card.sentence == "Healing received: 38%, shields: 0%."


def test_a_share_under_one_percent_is_not_written_as_none() -> None:
    card = card_of(a_run_of(healing=(healed(55_000, 999), healed(56_000, 1_000, absorbed=True))))

    assert card.sentence == "Healing received: under 1%, shields: 1%."


def test_with_nothing_to_state_there_is_no_sentence_and_no_badge() -> None:
    quiet = card_of(a_run_of())
    # Hits and heals, and no life to set them against.
    unread = card_of(a_run_of(
        hit(DIES_AT, 80_000), healing=(healed(55_000, 38_000),), readings=()
    ))

    assert (quiet.sentence, quiet.sentence_badge) == ("", None)
    assert (unread.sentence, unread.sentence_badge) == ("", None)


def test_what_hit_lists_the_ability_that_took_most_of_the_end_first() -> None:
    table = card_of(a_run_of(
        hit(52_000, 50_000), hit(53_000, 5_000, ROAR), hit(53_500, 500, BITE),
        hit(58_000, 20_000), hit(59_000, 10_000), hit(59_500, 30_000, ACID, absorbed=10_000),
        hit(DIES_AT, 30_000),
    )).what_hit

    assert table is not None
    # The last of the life is the two hits the speed counts: 30,000 and 40,000.
    assert [
        (row.ability, row.ability_id, row.hits, row.largest, row.taken, row.width, row.last)
        for row in table.rows
    ] == [
        ("Acid Pool", ACID, 1, "40%", "40%", 36.4, "40%"),
        ("Venom Bolt", VENOM, 4, "50%", "110%", 100.0, "30%"),
        ("Frigid Roar", ROAR, 1, "5%", "5%", 4.5, ""),
    ]
    assert table.has_last
    assert table.small_note == "1 other ability took under 1% of a life."
    assert table.badge == DERIVED


def test_what_hit_counts_several_small_abilities_and_says_nothing_of_none() -> None:
    big = (hit(59_000, 30_000, ACID), hit(DIES_AT, 50_000))
    several = card_of(a_run_of(hit(52_000, 500, BITE), hit(53_000, 999, STING), *big)).what_hit
    none = card_of(a_run_of(*big)).what_hit

    assert several is not None and none is not None
    assert several.small_note == "2 other abilities took under 1% of a life each."
    assert none.small_note == ""


def test_the_end_of_a_one_shot_is_its_killing_blow_alone() -> None:
    table = card_of(a_run_of(
        hit(52_000, 10_000), hit(55_000, 20_000, ACID), hit(DIES_AT, 80_000)
    )).what_hit

    assert table is not None
    assert [(row.ability, row.taken, row.last) for row in table.rows] == [
        ("Venom Bolt", "90%", "80%"), ("Acid Pool", "20%", ""),
    ]


def test_what_hit_has_no_end_where_the_death_has_no_speed() -> None:
    table = card_of(a_run_of(hit(52_000, 20_000, ACID), hit(DIES_AT, 10_000))).what_hit

    assert table is not None
    assert not table.has_last
    assert [(row.ability, row.last) for row in table.rows] == [
        ("Acid Pool", ""), ("Venom Bolt", ""),
    ]


def test_an_ability_the_log_did_not_name_has_no_icon_id_in_what_hit() -> None:
    table = card_of(a_run_of(hit(52_000, 20_000, 0), hit(DIES_AT, 10_000))).what_hit

    assert table is not None
    assert [(row.ability, row.ability_id) for row in table.rows] == [
        ("Unknown Ability", None), ("Venom Bolt", VENOM),
    ]


def test_what_hit_is_left_off_where_it_would_say_nothing_more() -> None:
    two = (hit(59_000, 40_000, ACID), hit(DIES_AT, 40_000))

    assert card_of(a_run_of(*two)).what_hit is not None
    assert card_of(a_run_of(*two), trimmed=True).what_hit is None
    assert card_of(a_run_of(*two, readings=())).what_hit is None
    # One ability alone hit: the other took neither health nor a shield, or came too early.
    assert card_of(a_run_of(hit(59_000, 0, ACID), hit(DIES_AT, 80_000))).what_hit is None
    assert card_of(a_run_of(hit(49_000, 40_000, ACID), hit(DIES_AT, 80_000))).what_hit is None
    assert card_of(a_run_of(hit(59_000, 0, ACID), hit(DIES_AT, 0))).what_hit is None
    # Two abilities, and neither took enough to be a row.
    assert card_of(a_run_of(hit(59_000, 500, ACID), hit(DIES_AT, 500))).what_hit is None


def test_one_listed_ability_beside_a_small_one_is_still_a_table() -> None:
    # Two abilities hit, so the heading does not say it all: one row, and the note.
    table = card_of(a_run_of(hit(59_000, 500, BITE), hit(DIES_AT, 80_000))).what_hit

    assert table is not None
    assert [row.ability for row in table.rows] == ["Venom Bolt"]
    assert table.small_note == "1 other ability took under 1% of a life."


def test_a_trimmed_card_carries_no_sentence_since_its_run_up_is_not_read() -> None:
    loaded = a_run_of(hit(DIES_AT, 80_000), readings=(reading(55_000),))

    assert card_of(loaded).sentence != ""
    card = card_of(loaded, trimmed=True)
    assert (card.sentence, card.sentence_badge) == ("", None)


def class_methods(methods: tuple[str, ...]) -> list[str]:
    return [line for line in methods if "How a death came" in line]


def test_a_key_s_provenance_says_how_the_class_is_read_when_it_has_a_card() -> None:
    with_a_death = build_report(
        a_run_of(hit(DIES_AT, 80_000)), (), None, None, a_player(), None, FETCHED,
        NO_DEFENSIVES, NO_CONSUMABLES,
    )
    without = build_report(
        a_run_of(deaths=()), (), None, None, a_player(), None, FETCHED, NO_DEFENSIVES,
        NO_CONSUMABLES,
    )

    (method,) = class_methods(with_a_death.provenance.methods)
    for words in (
        "a whole life of overkill", "80% of a life", "70% of a life", "last 3 seconds",
        "over 3 s", "under 1 s", "60 seconds", "Not judged",
    ):
        assert words in method
    assert class_methods(without.provenance.methods) == []


def test_a_raid_pull_s_provenance_says_it_of_full_cards_and_not_of_trimmed_ones() -> None:
    """A trimmed card draws no class, and a trimmed night is held to a budget."""
    loaded = a_night(bosses=(1,)).loaded[0].loaded[0]

    def methods(*, trimmed: bool) -> tuple[str, ...]:
        report = build_raid_report(
            loaded, (), loaded.encounter.players[0], None, FETCHED, NO_DEFENSIVES,
            NO_CONSUMABLES, Roles(), trimmed=trimmed,
        )
        assert report.deaths
        return report.provenance.methods

    assert len(class_methods(methods(trimmed=False))) == 1
    assert methods(trimmed=True) == ()
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/adapters/render/test_html_invariants.py tests/domain/report/test_death_judgement.py <pinned> -q`
Expected: 5 errors at collection: the tests import names the code does not have yet.

- [ ] **Step 3: Write the judgement**

Change `src/wowperf/domain/report/build.py`:

```diff
diff --git a/src/wowperf/domain/report/build.py b/src/wowperf/domain/report/build.py
index b10d9326..35877987 100644
--- a/src/wowperf/domain/report/build.py
+++ b/src/wowperf/domain/report/build.py
@@ -9,7 +9,7 @@ from wowperf.domain.comparison.measures import PlayerMeasures
 from wowperf.domain.comparison.sample import SpeedSample
 from wowperf.domain.findings import Finding
 from wowperf.domain.model import LoadedRun, Player
-from wowperf.domain.report.deaths import HEALTH_METHOD, build_deaths
+from wowperf.domain.report.deaths import build_deaths, death_methods
 from wowperf.domain.report.figures import Figure
 from wowperf.domain.report.finding_tooltip import tooltips_by_finding_id
 from wowperf.domain.report.frame import (
@@ -189,7 +189,7 @@ def build_report(
         loaded, defensives, consumables, externals, self_resurrections,
         roles=roles, throughput=throughput,
     )
-    methods = (HEALTH_METHOD,) if any(card.health_badge for card in deaths) else ()
+    methods = death_methods(deaths)
 
     return Report(
         header=build_header(loaded),
```

Change `src/wowperf/domain/report/deaths.py`:

```diff
diff --git a/src/wowperf/domain/report/deaths.py b/src/wowperf/domain/report/deaths.py
index 0976ceff..43dc0350 100644
--- a/src/wowperf/domain/report/deaths.py
+++ b/src/wowperf/domain/report/deaths.py
@@ -4,6 +4,20 @@
 from collections.abc import Sequence
 
 from wowperf.domain.analysis.cooldown_reading import Reading
+from wowperf.domain.analysis.death_kinds import (
+    FAST_TENTHS,
+    ONE_HIT_SHARE,
+    SPEED_LOOK_BACK_MS,
+    WINDOW_MS,
+    WINDOW_SHARE,
+    DeathClass,
+    DeathKind,
+    LastOfLife,
+    death_class,
+    judge_death,
+    last_of_life,
+    tenths,
+)
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.domain.analysis.healer_side import HealerCooldown, HealerSide, healer_side
 from wowperf.domain.analysis.recap import (
@@ -32,11 +46,12 @@ from wowperf.domain.analysis.recap import (
     window_start,
 )
 from wowperf.domain.analysis.roster import display_names
+from wowperf.domain.analysis.what_hit import LISTED_PERCENT, Blow, last_blows, what_hit
 from wowperf.domain.analysis.wipe_call import CALL_ORDINAL, death_order, deaths_after
 from wowperf.domain.auras import PlayerAuras, band_holding, resolve_aura
 from wowperf.domain.comparison.pace import clock_text
 from wowperf.domain.comparison.pace_player import pair_label
-from wowperf.domain.events import Death
+from wowperf.domain.events import Death, HealthSample
 from wowperf.domain.fight import LoadedFight
 from wowperf.domain.findings import Confidence, quantity
 from wowperf.domain.report.frame import badge_for, format_seconds
@@ -50,6 +65,8 @@ from wowperf.domain.report.model import (
     HealerLine,
     RecapRow,
     Tooltip,
+    WhatHitRow,
+    WhatHitTable,
 )
 from wowperf.domain.report.tooltip import (
     absorb_tooltip,
@@ -118,6 +135,43 @@ HEALTH_METHOD = (
     "badged derived for that reason, and the dots on the curve are the readings themselves."
 )
 
+DEATH_CLASS_METHOD = (
+    "How a death came is read from the hits on the player, by fixed shares of their maximum "
+    "life, and the first line that holds wins. A killing blow with a whole life of overkill is a "
+    f"lethal mechanic. One that took {ONE_HIT_SHARE:.0%} of a life or more, absorbed and overkill "
+    f"included, is a one-shot. Otherwise, {WINDOW_SHARE:.0%} of a life or more taken in the last "
+    f"{WINDOW_MS / 1000:g} seconds, shields included and overkill left out, is a burst, and "
+    f"anything slower is over {WINDOW_MS / 1000:g} s. The speed is how long the "
+    f"last {WINDOW_SHARE:.0%} of a life took to go and in how many hits, read back "
+    f"{SPEED_LOOK_BACK_MS / 1000:g} seconds at most and never past the player's previous death; "
+    f"a burst is under {FAST_TENTHS / 10:g} s when its time, rounded to a tenth, is. Not judged "
+    "means the log names no killing blow, does not carry it, or never read the player's health."
+)
+
+
+def death_methods(cards: Sequence[DeathCard], *, trimmed: bool = False) -> tuple[str, ...]:
+    """The paragraphs of method a page's death cards call for, for its Provenance.
+
+    A trimmed card draws neither its health nor its class, so a page of them
+    explains neither.
+    """
+    methods = []
+    if any(card.health_badge for card in cards):
+        methods.append(HEALTH_METHOD)
+    if not trimmed and any(card.class_badge for card in cards):
+        methods.append(DEATH_CLASS_METHOD)
+    return tuple(methods)
+
+
+CLASS_LABELS = {
+    DeathClass.SCRIPTED: "Lethal mechanic",
+    DeathClass.ONE_SHOT: "One-shot",
+    DeathClass.UNDER_ONE: "In under 1 s",
+    DeathClass.ONE_TO_THREE: "In 1 to 3 s",
+    DeathClass.OVER_THREE: "In over 3 s",
+    DeathClass.UNJUDGED: "Not judged",
+}
+
 NO_HEALTH_READING = (
     "The log carries no health reading for this player before the death, so this card "
     "draws no health curve and the health column of its recap is empty."
@@ -548,6 +602,115 @@ def _healers(
     )
 
 
+def _speed_text(speed: LastOfLife | None) -> str:
+    """In how many hits the last of the life went, and over how long where there are several."""
+    if speed is None:
+        return ""
+    hits = quantity(speed.hits, "hit", "hits")
+    if speed.hits == 1:
+        return hits
+    took = tenths(speed.took_ms)
+    return f"{hits} in {took / 10:.1f} s" if took else f"{hits} at the same instant"
+
+
+def _share(part: int, life: int) -> str:
+    """A share of a life, as a whole percent. One under a hundredth is not written as none."""
+    percent = 100 * part / life
+    return "under 1%" if 0 < percent < 1 else f"{percent:.0f}%"
+
+
+def _took(event: RecapEvent) -> int:
+    """What a hit took, in health and shields together."""
+    return event.amount + event.absorbed
+
+
+def _sentence(
+    events: Sequence[RecapEvent], readings: Sequence[HealthSample], death: Death,
+    life: int | None,
+) -> str:
+    """The run-up's figures in a line, each part only where its figures exist.
+
+    `readings` are those of `readings_in_window`, oldest first. What was healed
+    is stated, a nought included, wherever a hit or a heal says the player was
+    in anything at all.
+    """
+    parts = []
+    if readings:
+        first = readings[0]
+        before = (death.timestamp_ms - first.timestamp_ms) / 1000
+        parts.append(
+            f"Health was at {_share(first.hit_points, first.max_hit_points)} {before:.1f} s "
+            "before the death."
+        )
+    if life is None:
+        return " ".join(parts)
+    blow = next((event for event in events if event.is_killing_blow), None)
+    if blow is not None and blow.amount:
+        parts.append(f"The killing blow took what was left: {_share(blow.amount, life)}.")
+    taken = sum(_took(event) for event in events if event.kind == HIT)
+    healed = sum(event.amount for event in events if event.kind == HEAL)
+    shielded = sum(event.amount for event in events if event.kind == ABSORB)
+    if taken:
+        parts.append(
+            f"In {RUN_UP_SECONDS:g} seconds: {_share(taken, life)} of a life taken, "
+            "shields included."
+        )
+    if taken or healed or shielded:
+        parts.append(
+            f"Healing received: {_share(healed, life)}, shields: {_share(shielded, life)}."
+        )
+    return " ".join(parts)
+
+
+def _what_hit_table(
+    events: Sequence[RecapEvent], death: Death, kind: DeathKind, speed: LastOfLife | None,
+    life: int | None,
+) -> WhatHitTable | None:
+    """What each ability took over the run-up, or None where a table would say nothing more.
+
+    `events` come in time order, hits of one instant as the stream gives them,
+    which is the order `last_of_life` counts them back in. One ability alone
+    would repeat the card's heading, and abilities that all took too little to
+    be listed leave no row to draw.
+    """
+    hits = [event for event in events if event.kind == HIT and _took(event)]
+    if life is None:
+        return None
+    blows = [Blow(ability_id=hit.ability_id, took=_took(hit)) for hit in hits]
+    last = last_blows(
+        blows, speed.hits if speed else None, kind in (DeathKind.ONE_SHOT, DeathKind.SCRIPTED),
+        death.killing_blow_id,
+    )
+    found = what_hit(blows, last, life)
+    if not found.rows or len(found.rows) + found.small == 1:
+        return None
+    ability_names = {hit.ability_id: hit.ability_name for hit in hits}
+    widest = max(row.taken for row in found.rows)
+    small_note = ""
+    if found.small:
+        small_note = (
+            f"{quantity(found.small, 'other ability', 'other abilities')} took under "
+            f"{LISTED_PERCENT}% of a life{'' if found.small == 1 else ' each'}."
+        )
+    return WhatHitTable(
+        rows=tuple(
+            WhatHitRow(
+                ability=ability_names[row.ability_id],
+                ability_id=row.ability_id or None,
+                hits=row.hits,
+                largest=_share(row.biggest, life),
+                taken=_share(row.taken, life),
+                width=round(100 * row.taken / widest, 1),
+                last=_share(row.last, life) if row.last else "",
+            )
+            for row in found.rows
+        ),
+        has_last=last is not None,
+        small_note=small_note,
+        badge=badge_for(Confidence.DERIVED),
+    )
+
+
 def build_deaths(
     loaded: LoadedFight,
     defensives: Defensives,
@@ -567,12 +730,13 @@ def build_deaths(
     exists at all. The same run-up window decides the timeline and the
     availability, so the card shows the damage and the answers side by side.
 
-    `trimmed` drops the timeline and the health curve, and nothing else: the
-    seven availability states below still come from `availability_at`, which
-    reads the cast stream and the aura table directly rather than through the
-    timeline this flag skips building. Skipping means what it says -- the
-    timeline is never assembled and then discarded, which is the whole point
-    of a tier that exists to avoid the work.
+    `trimmed` drops the timeline, the health curve, and the sentence and the
+    table read from the same run-up, and nothing else: the class and the speed
+    are read from the hits themselves, and the seven availability states below
+    still come from `availability_at`, which reads the cast stream and the aura
+    table directly rather than through the timeline this flag skips building.
+    Skipping means what it says -- the timeline is never assembled and then
+    discarded, which is the whole point of a tier that exists to avoid the work.
 
     `roles` draws the Healers group: without it nothing says who heals, so no
     card carries the group. `throughput` names each healer's group healing
@@ -597,16 +761,33 @@ def build_deaths(
         player = players_by_id.get(death.actor_id)
         slug = f"death-{index}"
         auras = loaded.auras_by_actor.get(death.actor_id)
+        judged = judge_death(loaded.damage_taken, loaded.health_samples, death)
+        speed = last_of_life(
+            loaded.damage_taken, death, judged.kind, judged.max_hit_points,
+            max(
+                (
+                    earlier.timestamp_ms
+                    for earlier in loaded.deaths
+                    if earlier.actor_id == death.actor_id
+                    and earlier.timestamp_ms < death.timestamp_ms
+                ),
+                default=None,
+            ),
+        )
+        came = death_class(judged.kind, speed.took_ms if speed else None)
         if trimmed:
             # Not computed and discarded: the tier exists to skip this work.
             curve = None
             timeline: tuple[RecapRow, ...] = ()
             has_health = False
+            sentence = ""
+            hit_table = None
         else:
             events = recap_timeline(loaded, death)
-            curve = build_health_curve(
-                events, readings_in_window(loaded.health_samples, death), death
-            )
+            readings = readings_in_window(loaded.health_samples, death)
+            curve = build_health_curve(events, readings, death)
+            sentence = _sentence(events, readings, death, judged.max_hit_points)
+            hit_table = _what_hit_table(events, death, judged.kind, speed, judged.max_hit_points)
             # Every event still reaches the curve and the press tooltips below:
             # health is reconstructed from the whole run-up, and a press sums what
             # arrived inside its cover from the same unfiltered list. Only which
@@ -645,8 +826,14 @@ def build_deaths(
                 when=_when(death, start_ms, loaded.has_pulls),
                 killing_blow=death.killing_blow,
                 killing_blow_id=death.killing_blow_id or None,
+                death_class=came.value,
+                class_label=CLASS_LABELS[came],
+                speed=_speed_text(speed),
+                class_badge=badge_for(Confidence.DERIVED),
+                sentence=sentence,
+                sentence_badge=badge_for(Confidence.DERIVED) if sentence else None,
+                what_hit=hit_table,
                 timeline=timeline,
-                # Every other fact on this card is read straight from the log.
                 # The health column is reconstructed, and says so in the same
                 # words the ledger uses.
                 health_badge=badge_for(Confidence.DERIVED) if has_health else None,
```

Change `src/wowperf/domain/report/model.py`:

```diff
diff --git a/src/wowperf/domain/report/model.py b/src/wowperf/domain/report/model.py
index 196c4b4a..cf318124 100644
--- a/src/wowperf/domain/report/model.py
+++ b/src/wowperf/domain/report/model.py
@@ -532,6 +532,39 @@ class HealerGroup(Frozen):
     note: str = ""
 
 
+class WhatHitRow(Frozen):
+    """What one ability did to the dying player over the card's seconds.
+
+    `largest`, `taken` and `last` are shares of a life, shields included: its
+    largest hit, all its hits, and those among the last of the life, "" where it
+    had no part in it. `width` is how wide its bar is beside the widest row's, in
+    percent. `ability_id` is None where the log named no ability, as on a
+    `RecapRow`.
+    """
+
+    ability: str
+    ability_id: int | None = None
+    hits: int
+    largest: str
+    taken: str
+    width: float
+    last: str = ""
+
+
+class WhatHitTable(Frozen):
+    """What hit the dying player, the ability that took the most of the end first.
+
+    `has_last` is whether the hits that took the last of the life are known, so
+    whether the column has anything to say. `small_note` counts the abilities
+    that took too little to be a row, or is "" where there is none.
+    """
+
+    rows: tuple[WhatHitRow, ...] = ()
+    has_last: bool = False
+    small_note: str = ""
+    badge: Badge | None = None
+
+
 class DeathCard(Frozen):
     """One death as a recap: what killed the player, what was up, how they came back.
 
@@ -547,6 +580,13 @@ class DeathCard(Frozen):
     where the log named none. Zero is never used: the ability dictionary maps
     zero to "Unknown Ability" with a real icon file, so a zero would draw art
     beside a killing blow nobody identified.
+
+    `death_class` is a `DeathClass` value and `class_label` its words; `speed`
+    says in how many hits and over how long the last of the life went, "" where
+    no speed is known. The builder always sets `class_badge`. `sentence` states
+    the figures of the run-up, "" with no badge where there is none to state.
+    `what_hit` is None where the table would add nothing to the heading or has
+    no life to set a hit against, and on a trimmed card.
     """
 
     player: str
@@ -554,6 +594,13 @@ class DeathCard(Frozen):
     when: str
     killing_blow: str
     killing_blow_id: int | None = None
+    death_class: str = ""
+    class_label: str = ""
+    speed: str = ""
+    class_badge: Badge | None = None
+    sentence: str = ""
+    sentence_badge: Badge | None = None
+    what_hit: WhatHitTable | None = None
     timeline: tuple[RecapRow, ...] = ()
     timeline_summary: str = ""
     timeline_note: str = ""
```

Change `src/wowperf/domain/report/raid_build.py`:

```diff
diff --git a/src/wowperf/domain/report/raid_build.py b/src/wowperf/domain/report/raid_build.py
index bca051eb..41ad4739 100644
--- a/src/wowperf/domain/report/raid_build.py
+++ b/src/wowperf/domain/report/raid_build.py
@@ -28,9 +28,9 @@ from wowperf.domain.model import Player
 from wowperf.domain.report.alive_chart import build_alive_chart
 from wowperf.domain.report.build import _check_unique_finding_ids, ceiling_withheld_line
 from wowperf.domain.report.deaths import (
-    HEALTH_METHOD,
     NO_CARDS_ASKED,
     build_deaths,
+    death_methods,
     folded_deaths_line,
 )
 from wowperf.domain.report.finding_tooltip import tooltips_by_finding_id
@@ -504,7 +504,7 @@ def build_raid_report(
         if death_cards
         else ()
     )
-    methods = (HEALTH_METHOD,) if any(card.health_badge for card in deaths) else ()
+    methods = death_methods(deaths, trimmed=trimmed)
 
     # `reading` is the one computation the pace finding's own sentence and the
     # chart's own coordinates both read, so the two can never disagree about
```

- [ ] **Step 4: Write the pinned pages again**

`minimal.html` and `raid.html` move by one method in their Provenance, the one that says how the class is read. `night.html` does not move, since its cards are trimmed, nor does `abc123-36.html`, whose run has no death.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/adapters/render/test_html_invariants.py tests/domain/report/test_death_judgement.py <pinned> -q`
Expected: 211 passed

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 6: Commit**

```text
Give a death card its class, its speed and what hit

The lab's cards say how a death came, and how fast, by rules that are
now the core's. A key's and a raid pull's cards read the same rules:
the class in the owner's words, the speed, one sentence of figures and
the table of what each ability took. Nothing is drawn yet but the
method in the Provenance; the card is redrawn two commits on.
```

---

### Task 4: The events: runs of heals, what is not listed, a share of a life

Design §5.4. A card of a real key listed a median of 49 rows, most of them heals. Heals and shield soaks between two listed rows are one row; a heal of nothing is counted under the list and not listed.

**Files:**
- Modify: `src/wowperf/adapters/render/_deaths.html.j2`
- Modify: `src/wowperf/adapters/render/_macros.html.j2`
- Modify: `src/wowperf/domain/report/deaths.py`
- Modify: `src/wowperf/domain/report/model.py`
- Modify: `src/wowperf/domain/report/tooltip.py`
- Test: `tests/adapters/render/test_html_sections.py`
- Test: `tests/adapters/render/test_night_html_invariants.py`
- Test: `tests/domain/report/test_build_deaths.py`
- Test, new: `tests/domain/report/test_death_events.py`
- Test: `tests/domain/report/test_death_judgement.py`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/minimal.html`

**Interfaces:**
- Produces: `RecapRow.kind` may be `"heals"`, a run: `seconds_before` « 4.2 s » or « 4.2 – 3.1 s », `ability` « Healing received » or « Shields », no ability id, `detail` « 3 heals from 2 players: Rejuvenation +4.1%, Riptide +2.0%, Healing Wave +0.8% », then « · shields soaked 12,000 » where it holds soaks. Its health and its marker are those of its last event.
- Produces: `RecapRow.share: str`, « −12.3% » for a hit (health and shields over the maximum life, a real minus sign), « +4.1% » for a heal or a run that healed, "" otherwise and where the maximum life is unknown. `RecapRow.heading: str`, the row's name for a panel shown away from it.
- Produces: `DeathCard.timeline_unlisted: str`, « 3 heals that healed nothing are not listed. », and `timeline_summary` « Event by event, 12 events ».
- Produces in `domain/report/tooltip.py`: `healing_run_tooltip(run, names) -> Tooltip`, one line per heal and per soak with its caster, and `at_moment(tooltip, before, health) -> Tooltip`, which opens any row's panel on « Before the death » and « Health after ».
- Produces: the template's `ability(ability_id, name, tooltip=None, heading="")` macro passes `heading` and the ability's id to `Panels.id_of`, which takes them already, so that a row's panel shown away from its row names what it is about.

- [ ] **Step 1: Write the tests**

Change `tests/adapters/render/test_html_sections.py`:

```diff
diff --git a/tests/adapters/render/test_html_sections.py b/tests/adapters/render/test_html_sections.py
index 2c777d43..f421eed3 100644
--- a/tests/adapters/render/test_html_sections.py
+++ b/tests/adapters/render/test_html_sections.py
@@ -241,13 +241,13 @@ AVAILABILITY_STATES = ("pressed", "held", "faded", "ready", "cooldown", "unseen"
 
 def test_every_row_kind_and_every_availability_state_reaches_the_page_as_a_class() -> None:
     # The template maps a kind and a state to a class and to nothing else, so
-    # the ten names below are the whole of what tells the rows apart on screen.
+    # the eleven names below are the whole of what tells the rows apart on screen.
     card = DeathCard(
         player="Stonewake", class_name="DeathKnight", when="12:04, pull 5",
         killing_blow="Frigid Roar",
         timeline=tuple(
             RecapRow(seconds_before="1.0 s", kind=kind, ability=kind.title())
-            for kind in ("hit", "absorb", "heal", "cast")
+            for kind in ("hit", "absorb", "heal", "heals", "cast")
         ),
         availability=(
             AvailabilityGroup(title="Defensives", rows=tuple(
@@ -259,7 +259,7 @@ def test_every_row_kind_and_every_availability_state_reaches_the_page_as_a_class
 
     html = render(a_report(deaths=(card,)))
 
-    assert [kind for kind in ("hit", "absorb", "heal", "cast")
+    assert [kind for kind in ("hit", "absorb", "heal", "heals", "cast")
             if f'<tr class="{kind}">' not in html] == []
     assert [state for state in AVAILABILITY_STATES
             if f'<li class="{state}">' not in html] == []
@@ -612,6 +612,39 @@ def test_the_recap_table_sits_behind_a_summary_naming_its_size() -> None:
     assert "<details" in deaths and "<summary>2 events</summary>" in deaths
 
 
+def test_a_recap_row_prints_its_share_of_a_life_between_the_event_and_its_detail() -> None:
+    row = RecapRow(seconds_before="5.8 s", kind="hit", ability="Snowdrift", share="−12.3%",
+                   detail="82,410 to health", health="61%")
+    deaths = deaths_of(a_card(timeline=(row,)))
+    assert re.findall(r"<th>(.*?)</th>", deaths) == [
+        "Before", "Event", "Life", "Detail", "Health",
+    ]
+    cells = re.findall(r"<td[^>]*>(.*?)</td>", deaths, re.DOTALL)
+    assert [re.sub(r"<[^>]+>", "", cell).strip() for cell in cells] == [
+        "5.8 s", "Snowdrift", "−12.3%", "82,410 to health", "61%",
+    ]
+
+
+def test_the_line_of_what_is_not_listed_comes_after_the_list_or_after_its_note() -> None:
+    line = "3 heals that healed nothing are not listed."
+    listed = deaths_of(a_card(timeline_unlisted=line))
+    empty = deaths_of(a_card(timeline=(), timeline_note="Nothing here.", timeline_unlisted=line))
+    assert listed.index("</details>") < listed.index(f'<p class="nests">{line}</p>')
+    assert empty.index("Nothing here.") < empty.index(f'<p class="nests">{line}</p>')
+    assert "not listed" not in deaths_of(a_card())
+
+
+def test_a_recap_row_s_panel_is_titled_with_the_row_s_heading_and_its_icon() -> None:
+    row = RecapRow(seconds_before="5.8 s", kind="hit", ability="Snowdrift", heading="Snowdrift",
+                   ability_id=42, tooltip=Tooltip(lines=(TooltipLine(label="Area", value="yes"),)))
+    html = render(a_report(deaths=(a_card(timeline=(row,)),)),
+                  icons=CdnIcons({42: "spell_a.jpg"}))
+    host = html[html.index('<tr class="hit"'):html.index("</tr>", html.index('<tr class="hit"'))]
+    assert (
+        '<span class="tip-head"><span class="icon i-42" aria-hidden="true"></span>Snowdrift</span>'
+    ) in panel_of(html, host)
+
+
 def test_an_icon_is_drawn_beside_the_ability_it_names() -> None:
     card = a_card(timeline=(RecapRow(seconds_before="5.8 s", kind="hit", ability="Snowdrift",
                                      ability_id=42),))
```

Change `tests/adapters/render/test_night_html_invariants.py`:

```diff
diff --git a/tests/adapters/render/test_night_html_invariants.py b/tests/adapters/render/test_night_html_invariants.py
index 0121243c..9ae10ba0 100644
--- a/tests/adapters/render/test_night_html_invariants.py
+++ b/tests/adapters/render/test_night_html_invariants.py
@@ -741,7 +741,7 @@ def test_a_fragment_link_inside_a_pull_lands_inside_that_same_pull() -> None:
 def test_a_trimmed_card_says_it_was_trimmed_instead_of_claiming_no_events() -> None:
     """`_deaths.html.j2` guards its timeline block on the timeline being there.
 
-    A trimmed card's `timeline_summary` reads "0 events" and its
+    A trimmed card's `timeline_summary` ends on "0 events" and its
     `timeline_note` explains that the run-up was never built. Composing the
     partial in a way that dropped the guard would print the label beside the
     note -- a page claiming the log was quiet in the seconds before a death it
```

Change `tests/domain/report/test_build_deaths.py`:

```diff
diff --git a/tests/domain/report/test_build_deaths.py b/tests/domain/report/test_build_deaths.py
index 57a85344..8d110812 100644
--- a/tests/domain/report/test_build_deaths.py
+++ b/tests/domain/report/test_build_deaths.py
@@ -681,7 +681,7 @@ def test_the_recap_table_is_labelled_with_how_many_events_it_holds() -> None:
     card = build_deaths(
         a_loaded_with((a_death(1, 60_000),), hits), NO_DEFENSIVES, NO_CONSUMABLES
     )[0]
-    assert card.timeline_summary == "2 events"
+    assert card.timeline_summary == "Event by event, 2 events"
 
 
 def test_a_recap_table_holding_one_event_is_labelled_in_the_singular() -> None:
@@ -689,7 +689,7 @@ def test_a_recap_table_holding_one_event_is_labelled_in_the_singular() -> None:
     card = build_deaths(
         a_loaded_with((a_death(1, 60_000),), hits), NO_DEFENSIVES, NO_CONSUMABLES
     )[0]
-    assert card.timeline_summary == "1 event"
+    assert card.timeline_summary == "Event by event, 1 event"
 
 
 def test_a_recap_row_carries_the_ability_id_the_page_draws_an_icon_from() -> None:
@@ -1210,10 +1210,12 @@ def test_a_cast_whose_buff_the_card_can_draw_stays() -> None:
     assert [row.ability for row in card.timeline] == ["Whirlwind"]
 
 
-def test_a_heal_that_landed_for_nothing_still_gets_a_row() -> None:
-    """Overheal is a fact about who was healing; only casts are filtered."""
+def test_a_heal_that_landed_for_nothing_is_counted_under_the_list_and_gets_no_row() -> None:
+    """It moved nothing, and the line under the list keeps it from vanishing in silence."""
+    assert [row.detail for row in a_card_with_heal(amount=1).timeline] == ["+1 from Emberkin"]
     card = a_card_with_heal(amount=0)
-    assert [row.detail for row in card.timeline] == ["+0 from Emberkin"]
+    assert card.timeline == ()
+    assert card.timeline_unlisted == "1 heal that healed nothing is not listed."
 
 
 def test_a_card_withholds_a_defensive_whose_base_cooldown_reaches_before_the_first_pull() -> None:
```

Create `tests/domain/report/test_death_events.py`:

```python
# ABOUTME: The event list of a death card: which events get a row, how heals are grouped into runs,
# ABOUTME: what each row took or gave as a share of a life, and what its panel opens on.

from tests.domain.report.test_build_deaths import a_player
from tests.domain.report.test_build_frame import NO_CONSUMABLES, NO_DEFENSIVES, a_pull, a_run
from tests.domain.report.test_death_judgement import ACID, DIES_AT, LIFE, died, hit, reading
from wowperf.domain.auras import Aura, AuraBand, PlayerAuras
from wowperf.domain.events import CastEvent, DamageTakenEvent, HealingEvent, HealthSample
from wowperf.domain.model import LoadedRun
from wowperf.domain.report.deaths import NO_TIMELINE_EVENT, build_deaths
from wowperf.domain.report.health_curve import curve_x
from wowperf.domain.report.model import DeathCard, RecapRow, Tooltip
from wowperf.domain.report.tooltip import NO_OVERHEAL_FIELD

EMBERKIN = 2
BRIALA = 3
STRANGER = 99
"""An actor the roster does not hold, as a creature that heals is."""

REJUVENATION = (7, "Rejuvenation")
RIPTIDE = (8, "Riptide")
WAVE = (9, "Healing Wave")
MEND = (10, "Mend")
SHIELD = (17, "Power Word: Shield")


def heal(
    at_ms: int, amount: int, ability: tuple[int, str] = REJUVENATION, source: int = EMBERKIN
) -> HealingEvent:
    return HealingEvent(
        actor_id=1, source_id=source, ability_id=ability[0], ability_name=ability[1],
        amount=amount, timestamp_ms=at_ms,
    )


def soak(at_ms: int, amount: int, source: int = EMBERKIN) -> HealingEvent:
    return heal(at_ms, amount, SHIELD, source).model_copy(update={"absorbed": True})


def press(at_ms: int, name: str = "Icebound Fortitude") -> CastEvent:
    return CastEvent(actor_id=1, ability_id=48792, ability_name=name, timestamp_ms=at_ms)


COVERED = PlayerAuras(actor_id=1, on_self=(
    Aura(ability_id=48792, name="Icebound Fortitude", total_uptime_ms=3_000, uses=1,
         bands=(AuraBand(start_ms=56_000, end_ms=59_000),)),
))


def a_card(
    *healing: HealingEvent,
    hits: tuple[DamageTakenEvent, ...] = (),
    casts: tuple[CastEvent, ...] = (),
    auras: tuple[PlayerAuras, ...] = (),
    readings: tuple[HealthSample, ...] = (reading(),),
    trimmed: bool = False,
) -> DeathCard:
    players = (a_player(), a_player(EMBERKIN, "Emberkin"), a_player(BRIALA, "Bríala"))
    loaded = LoadedRun(
        run=a_run(players=players, pulls=(a_pull(0, 0, 120_000),)),
        deaths=(died(),), damage_taken=hits, healing=healing, casts=casts, auras=auras,
        health_samples=readings,
    )
    (card,) = build_deaths(loaded, NO_DEFENSIVES, NO_CONSUMABLES, trimmed=trimmed)
    return card


def said(row: RecapRow) -> tuple[Tooltip, list[tuple[str, str]]]:
    assert row.tooltip is not None
    return row.tooltip, [(line.label, line.value) for line in row.tooltip.lines]


THREE_HEALS_AND_A_SOAK = (
    heal(55_800, 4_100), heal(56_000, 2_000, RIPTIDE, BRIALA), soak(56_500, 12_000),
    heal(56_900, 800, WAVE, BRIALA),
)


def test_heals_and_soaks_between_two_hits_are_one_row() -> None:
    card = a_card(
        *THREE_HEALS_AND_A_SOAK, hits=(hit(52_000, 60_000), hit(DIES_AT, 40_000)),
    )

    assert [row.kind for row in card.timeline] == ["hit", "heals", "hit"]
    row = card.timeline[1]
    assert (row.seconds_before, row.ability, row.share, row.detail, row.health) == (
        "4.2 – 3.1 s",
        "Healing received",
        "+6.9%",
        "3 heals from 2 players: Rejuvenation +4.1%, Riptide +2.0%, Healing Wave +0.8%"
        " · shields soaked 12,000",
        "47%",
    )
    assert (row.ability_id, row.health_percent) == (None, 47)


def test_a_run_s_panel_lists_each_heal_and_each_soak_with_who_cast_it() -> None:
    row = a_card(*THREE_HEALS_AND_A_SOAK, hits=(hit(52_000, 60_000, ACID),)).timeline[1]

    tooltip, lines = said(row)
    assert lines == [
        ("Before the death", "4.2 – 3.1 s"),
        ("Health after", "47%"),
        ("Rejuvenation, from Emberkin", "+4,100"),
        ("Riptide, from Bríala", "+2,000"),
        ("Power Word: Shield, from Emberkin", "12,000 soaked"),
        ("Healing Wave, from Bríala", "+800"),
    ]
    assert tooltip.note == NO_OVERHEAL_FIELD
    assert row.heading == "Healing received"


def test_a_run_names_its_three_largest_abilities_each_summed_over_its_heals() -> None:
    row = a_card(
        heal(55_000, 3_000), heal(55_100, 1_000, MEND), heal(55_200, 5_000, RIPTIDE),
        heal(55_300, 4_000, WAVE), heal(55_400, 3_000),
    ).timeline[0]

    assert row.detail == (
        "5 heals from 1 player: Rejuvenation +6.0%, Riptide +5.0%, Healing Wave +4.0%"
    )


def test_a_run_does_not_count_a_source_off_the_roster_as_a_player() -> None:
    mixed = a_card(heal(55_000, 3_000), heal(55_100, 2_000, source=STRANGER)).timeline[0]
    unknown = a_card(
        heal(55_000, 3_000, source=STRANGER), heal(55_100, 2_000, source=STRANGER)
    ).timeline[0]

    assert mixed.detail.startswith("2 heals from 1 player and an unknown source: ")
    assert unknown.detail.startswith("2 heals from an unknown source: ")


def test_a_run_whose_ends_read_the_same_tenth_is_written_as_one_instant() -> None:
    row = a_card(heal(55_800, 4_000), heal(55_810, 2_000, RIPTIDE)).timeline[0]

    assert (row.kind, row.seconds_before) == ("heals", "4.2 s")


def test_a_run_s_marker_sits_at_its_last_event() -> None:
    row = a_card(*THREE_HEALS_AND_A_SOAK, hits=(hit(52_000, 60_000),)).timeline[1]

    assert row.marker_x == curve_x(56_900, died())


def test_a_run_of_one_keeps_its_own_row_and_its_own_panel() -> None:
    card = a_card(heal(55_800, 4_100), soak(57_000, 12_000), hits=(hit(56_000, 60_000),))

    alone, _, shield = card.timeline
    assert (alone.seconds_before, alone.kind, alone.ability, alone.ability_id, alone.detail) == (
        "4.2 s", "heal", "Rejuvenation", 7, "+4,100 from Emberkin",
    )
    assert said(alone)[1][2:] == [("Healed for", "4,100"), ("From", "Emberkin")]
    assert (shield.kind, shield.ability, shield.detail) == (
        "absorb", "Power Word: Shield", "12,000 soaked",
    )
    assert said(shield)[1][2:] == [("Soaked", "12,000"), ("Shield from", "Emberkin")]


def test_a_run_is_cut_by_a_hit_and_by_a_press_the_card_draws() -> None:
    heals = tuple(heal(at_ms, 1_000) for at_ms in (55_000, 55_100, 56_500, 56_600, 58_000, 58_100))
    card = a_card(
        *heals, hits=(hit(56_000, 9_000),), casts=(press(57_000),), auras=(COVERED,),
    )

    assert [row.kind for row in card.timeline] == ["heals", "hit", "heals", "cast", "heals"]


def test_a_run_is_not_cut_by_a_cast_or_a_heal_of_nothing_the_card_does_not_list() -> None:
    card = a_card(
        heal(55_000, 1_000), heal(55_200, 0), heal(55_400, 1_000),
        casts=(press(55_300, "Frostbolt"),),
    )

    assert [row.kind for row in card.timeline] == ["heals"]
    assert card.timeline[0].detail.startswith("2 heals from 1 player: ")


def test_a_heal_or_a_soak_of_nothing_is_counted_and_not_listed() -> None:
    hits = (hit(DIES_AT, 40_000),)
    none = a_card(heal(55_000, 1_000), hits=hits)
    one = a_card(heal(55_000, 0), hits=hits)
    several = a_card(heal(55_000, 0), heal(55_100, 0), soak(55_200, 0), hits=hits)

    assert none.timeline_unlisted == ""
    assert one.timeline_unlisted == "1 heal that healed nothing is not listed."
    assert several.timeline_unlisted == "3 heals that healed nothing are not listed."
    assert [row.kind for row in several.timeline] == ["hit"]
    assert several.timeline_summary == "Event by event, 1 event"


def test_a_run_up_of_heals_of_nothing_alone_has_no_row_and_still_counts_them() -> None:
    card = a_card(heal(55_000, 0))

    assert (card.timeline, card.timeline_note) == ((), NO_TIMELINE_EVENT)
    assert card.timeline_unlisted == "1 heal that healed nothing is not listed."


def test_a_trimmed_card_counts_no_heal_since_its_run_up_is_not_read() -> None:
    assert a_card(heal(55_000, 0), trimmed=True).timeline_unlisted == ""


def test_a_run_of_soaks_alone_is_shields_and_gives_no_share_of_a_life() -> None:
    row = a_card(soak(55_000, 12_000), soak(56_000, 3_000, BRIALA)).timeline[0]

    assert (row.kind, row.ability, row.heading, row.detail, row.share) == (
        "heals", "Shields", "Shields", "15,000 soaked", "",
    )
    tooltip, lines = said(row)
    assert lines[2:] == [
        ("Power Word: Shield, from Emberkin", "12,000 soaked"),
        ("Power Word: Shield, from Bríala", "3,000 soaked"),
    ]
    assert tooltip.note == ""


def test_each_row_says_what_it_took_or_gave_as_a_share_of_a_life() -> None:
    card = a_card(
        heal(55_000, 4_100), soak(56_500, 2_000), heal(57_500, 1_000), heal(57_600, 2_000),
        hits=(hit(52_000, 10_000, absorbed=2_300), hit(56_000, 0), hit(57_000, 5_000)),
        casts=(press(58_000),), auras=(COVERED,),
    )

    assert [(row.kind, row.share) for row in card.timeline] == [
        ("hit", "\N{MINUS SIGN}12.3%"),
        ("heal", "+4.1%"),
        ("hit", "0.0%"),
        ("absorb", ""),
        ("hit", "\N{MINUS SIGN}5.0%"),
        ("heals", "+3.0%"),
        ("cast", ""),
    ]


def test_with_no_maximum_life_no_row_has_a_share_and_a_run_states_its_amounts() -> None:
    card = a_card(
        heal(55_000, 40_000), heal(55_100, 1_500, RIPTIDE),
        hits=(hit(DIES_AT, 40_000),), readings=(),
    )

    assert [row.share for row in card.timeline] == ["", ""]
    assert card.timeline[0].detail == (
        "2 heals from 1 player: Rejuvenation +40,000, Riptide +1,500"
    )


def test_every_kind_of_panel_opens_on_when_and_on_the_life_after() -> None:
    card = a_card(
        heal(53_000, 10_000), soak(55_000, 2_000), heal(57_500, 1_000), heal(57_600, 2_000),
        hits=(hit(52_000, 60_000, ACID), hit(54_000, 10_000, ACID)), casts=(press(57_000),),
        auras=(COVERED,),
    )

    assert [(row.kind, said(row)[1][:2]) for row in card.timeline] == [
        ("hit", [("Before the death", "8.0 s"), ("Health after", "40%")]),
        ("heal", [("Before the death", "7.0 s"), ("Health after", "50%")]),
        ("hit", [("Before the death", "6.0 s"), ("Health after", "40%")]),
        ("absorb", [("Before the death", "5.0 s"), ("Health after", "40%")]),
        ("cast", [("Before the death", "3.0 s"), ("Health after", "40%")]),
        ("heals", [("Before the death", "2.5 – 2.4 s"), ("Health after", "43%")]),
    ]


def test_a_panel_leaves_the_life_out_where_it_is_unknown() -> None:
    row = a_card(hits=(hit(55_000, 40_000),), readings=()).timeline[0]

    assert [label for label, _ in said(row)[1]] == [
        "Before the death", "Struck for", "Mitigated", "Reached health",
    ]


def test_a_row_s_heading_is_the_name_of_what_it_is_about() -> None:
    card = a_card(
        heal(55_000, 10_000), hits=(hit(52_000, 60_000),), casts=(press(57_000),),
        auras=(COVERED,),
    )

    assert [row.heading for row in card.timeline] == [
        "Venom Bolt", "Rejuvenation", "Icebound Fortitude",
    ]


def test_the_curve_walks_every_heal_a_run_holds_and_every_event_the_list_leaves_out() -> None:
    # The reading at 58 s is taken up at the next event, a cast with no row.
    card = a_card(
        heal(55_000, 10_000), heal(56_000, 10_000), heal(57_000, 10_000),
        hits=(hit(52_000, 60_000, ACID),), casts=(press(58_500, "Frostbolt"),),
        readings=(reading(), reading(58_000, 20_000)),
    )

    assert [row.kind for row in card.timeline] == ["hit", "heals"]
    assert card.health_curve is not None
    turns = {point.x for point in card.health_curve.points}
    assert {curve_x(at_ms, died()) for at_ms in (55_000, 56_000, 57_000, 58_500)} <= turns


def test_a_card_whose_only_known_life_is_on_an_unlisted_event_does_not_deny_its_curve() -> None:
    card = a_card(
        heal(57_000, 0), hits=(hit(52_000, 60_000),), readings=(reading(56_000, LIFE),),
    )

    assert [row.health for row in card.timeline] == [""]
    assert card.health_curve is not None
    assert card.health_note == ""
    assert card.health_badge is not None
```

Change `tests/domain/report/test_death_judgement.py`:

```diff
diff --git a/tests/domain/report/test_death_judgement.py b/tests/domain/report/test_death_judgement.py
index dc37bbf2..9eb39ab0 100644
--- a/tests/domain/report/test_death_judgement.py
+++ b/tests/domain/report/test_death_judgement.py
@@ -278,6 +278,56 @@ def test_a_trimmed_card_carries_no_sentence_since_its_run_up_is_not_read() -> No
     assert (card.sentence, card.sentence_badge) == ("", None)
 
 
+TWICE_IN_FOUR_SECONDS = (died(56_000), died())
+
+
+def test_the_sentence_counts_only_what_came_after_the_player_s_previous_death() -> None:
+    loaded = a_run_of(
+        hit(52_000, 90_000, ACID), hit(56_000, 10_000, ACID), hit(58_000, 20_000, ACID),
+        hit(DIES_AT, 30_000),
+        deaths=TWICE_IN_FOUR_SECONDS,
+        healing=(healed(53_000, 40_000), healed(54_000, 9_000, absorbed=True),
+                 healed(57_000, 5_000), healed(58_000, 2_000, absorbed=True)),
+        readings=(reading(51_000, 95_000), reading(57_500, 60_000)),
+    )
+
+    assert cards_of(loaded)[-1].sentence == (
+        "Health was at 60% 2.5 s before the death. "
+        "The killing blow took what was left: 30%. "
+        "In the 4.0 seconds since the previous death: 50% of a life taken, shields included. "
+        "Healing received: 5%, shields: 2%."
+    )
+
+
+def test_a_previous_death_before_the_run_up_or_another_player_s_changes_no_sentence() -> None:
+    hits = (hit(52_000, 60_000, ACID), hit(DIES_AT, 30_000))
+    for earlier in (died(50_000), died(56_000, actor=2)):
+        card = cards_of(a_run_of(*hits, deaths=(earlier, died())))[-1]
+        assert "In 10 seconds: 90% of a life taken" in card.sentence
+
+
+def test_what_hit_reads_only_the_blows_after_the_player_s_previous_death() -> None:
+    table = cards_of(a_run_of(
+        hit(52_000, 90_000, ROAR), hit(56_000, 10_000, ACID), hit(58_000, 20_000, ACID),
+        hit(DIES_AT, 30_000), deaths=TWICE_IN_FOUR_SECONDS,
+    ))[-1].what_hit
+
+    assert table is not None
+    assert [(row.ability, row.hits, row.taken) for row in table.rows] == [
+        ("Venom Bolt", 1, "30%"), ("Acid Pool", 1, "20%"),
+    ]
+
+
+def test_the_events_and_the_curve_are_not_cut_at_the_previous_death() -> None:
+    hits = (hit(52_000, 60_000, ACID), hit(DIES_AT, 30_000))
+    cut = cards_of(a_run_of(*hits, deaths=TWICE_IN_FOUR_SECONDS))[-1]
+    whole = card_of(a_run_of(*hits))
+
+    assert cut.sentence != whole.sentence
+    assert [row.seconds_before for row in cut.timeline] == ["8.0 s", "0.0 s"]
+    assert cut.health_curve == whole.health_curve
+
+
 def class_methods(methods: tuple[str, ...]) -> list[str]:
     return [line for line in methods if "How a death came" in line]
 
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/adapters/render/test_html_sections.py tests/adapters/render/test_night_html_invariants.py tests/domain/report/test_build_deaths.py tests/domain/report/test_death_events.py tests/domain/report/test_death_judgement.py <pinned> -q`
Expected: 29 failed, 389 passed. Each failure is one of the new or amended tests; the pinned-page tests still pass.

- [ ] **Step 3: Write the rows and the panels**

Change `src/wowperf/adapters/render/_deaths.html.j2`:

```diff
diff --git a/src/wowperf/adapters/render/_deaths.html.j2 b/src/wowperf/adapters/render/_deaths.html.j2
index f076f796..e896e1b3 100644
--- a/src/wowperf/adapters/render/_deaths.html.j2
+++ b/src/wowperf/adapters/render/_deaths.html.j2
@@ -73,12 +73,13 @@
       <details class="events">
       <summary>{{ death.timeline_summary }}</summary>
       <table class="timeline">
-        <thead><tr><th>Before</th><th>Event</th><th>Detail</th><th>Health</th></tr></thead>
+        <thead><tr><th>Before</th><th>Event</th><th>Life</th><th>Detail</th><th>Health</th></tr></thead>
         <tbody>
         {% for row in death.timeline %}
         <tr class="{{ row.kind }}"{% if row.marker_id %} id="{{ scope }}{{ row.marker_id }}" tabindex="0"{% endif %}>
           <td>{{ row.seconds_before }}</td>
-          <td>{{ ability(row.ability_id, row.ability, row.tooltip) }}</td>
+          <td>{{ ability(row.ability_id, row.ability, row.tooltip, row.heading) }}</td>
+          <td>{{ row.share }}</td>
           <td>{{ row.detail }}</td>
           <td class="hp">
             {%- if row.health_percent is not none %}<span class="hp-bar" style="width: {{ row.health_percent }}%"></span>{% endif -%}
@@ -95,6 +96,9 @@
       {% elif death.timeline_note %}
       <p class="sub">{{ death.timeline_note }}</p>
       {% endif %}
+      {% if death.timeline_unlisted %}
+      <p class="nests">{{ death.timeline_unlisted }}</p>
+      {% endif %}
       {% if death.health_note %}
       <p class="nests">{{ death.health_note }}</p>
       {% endif %}
```

Change `src/wowperf/adapters/render/_macros.html.j2`:

```diff
diff --git a/src/wowperf/adapters/render/_macros.html.j2 b/src/wowperf/adapters/render/_macros.html.j2
index ed9420b9..d32b1b50 100644
--- a/src/wowperf/adapters/render/_macros.html.j2
+++ b/src/wowperf/adapters/render/_macros.html.j2
@@ -60,7 +60,8 @@
    span cannot be, so it takes a tabindex -- but only when it carries a
    tooltip: an ability with no panel to reveal has nothing for focus to earn,
    and making every one of the page's icons a tab stop would wreck keyboard
-   navigation to buy nothing. #}
-{% macro ability(ability_id, name, tooltip=None) %}
-<span class="ability"{% if tooltip %} tabindex="0" data-tip="{{ panels.id_of(tooltip) }}"{% endif %}>{% if ability_id in icons_by_id %}<span class="icon i-{{ ability_id }}" aria-hidden="true"></span>{% endif %}<span class="ability-name">{{ name }}</span></span>
+   navigation to buy nothing. `heading` titles the panel, with this ability's
+   icon, for a panel that is also shown away from the name. #}
+{% macro ability(ability_id, name, tooltip=None, heading="") %}
+<span class="ability"{% if tooltip %} tabindex="0" data-tip="{{ panels.id_of(tooltip, heading, ability_id if heading else none) }}"{% endif %}>{% if ability_id in icons_by_id %}<span class="icon i-{{ ability_id }}" aria-hidden="true"></span>{% endif %}<span class="ability-name">{{ name }}</span></span>
 {%- endmacro %}
```

Change `src/wowperf/domain/report/deaths.py`:

```diff
diff --git a/src/wowperf/domain/report/deaths.py b/src/wowperf/domain/report/deaths.py
index 43dc0350..ce92f000 100644
--- a/src/wowperf/domain/report/deaths.py
+++ b/src/wowperf/domain/report/deaths.py
@@ -70,8 +70,10 @@ from wowperf.domain.report.model import (
 )
 from wowperf.domain.report.tooltip import (
     absorb_tooltip,
+    at_moment,
     caster_name,
     heal_tooltip,
+    healing_run_tooltip,
     hit_tooltip,
     press_tooltip,
     run_ability_tooltip,
@@ -310,13 +312,138 @@ def _cover_of(
     return (start_x, round(curve_x(band[1], death) - start_x, PRECISION))
 
 
+RUN = "heals"
+"""The row class of a run: several heals and soaks between two listed hits or presses."""
+
+RUN_ABILITIES = 3
+"""How many abilities a run's row names. Its panel lists every heal and every soak."""
+
+
+def _lands_nothing(event: RecapEvent) -> bool:
+    """A heal that healed nothing, or a shield that soaked nothing."""
+    return event.kind in (HEAL, ABSORB) and event.amount <= 0
+
+
+def _listed(
+    events: Sequence[RecapEvent], death: Death, auras: PlayerAuras | None
+) -> tuple[tuple[RecapEvent, ...], ...]:
+    """The events each row of the table stands for, in time order.
+
+    A hit is a row, and so is a press whose band the aura table states: any
+    other press has no window and no figure to give a row. The heals and the
+    soaks between two of those are one row together. What gets no row, a heal
+    of nothing included, does not cut a run either.
+    """
+    rows: list[list[RecapEvent]] = []
+    in_a_run = False
+    for event in events:
+        if event.kind in (HEAL, ABSORB):
+            if _lands_nothing(event):
+                continue
+            if in_a_run:
+                rows[-1].append(event)
+            else:
+                rows.append([event])
+            in_a_run = True
+        elif event.kind == HIT or _press_band(event, death, auras) is not None:
+            rows.append([event])
+            in_a_run = False
+    return tuple(tuple(row) for row in rows)
+
+
+def _unlisted_text(events: Sequence[RecapEvent]) -> str:
+    """The line counting the heals and soaks of nothing, or "" where there is none."""
+    count = sum(1 for event in events if _lands_nothing(event))
+    if not count:
+        return ""
+    heals = quantity(count, "heal", "heals")
+    return f"{heals} that healed nothing {'is' if count == 1 else 'are'} not listed."
+
+
+def _before(event: RecapEvent, death: Death) -> str:
+    """How long before the death an event came, in seconds with one decimal."""
+    return f"{(death.timestamp_ms - event.timestamp_ms) / 1000:.1f}"
+
+
+def _health_text(event: RecapEvent) -> str:
+    """The life left after an event, or "" where it is unknown."""
+    return "" if event.health_percent is None else f"{event.health_percent}%"
+
+
+def _tenths_share(part: int, life: int) -> str:
+    """A share of a life with one decimal, finer than `_share`: one event is often a few percent."""
+    return f"{100 * part / life:.1f}%"
+
+
+def _row_share(row: Sequence[RecapEvent], life: int | None) -> str:
+    """What a row took or gave as a signed share of a life, or "" where it did neither."""
+    if life is None:
+        return ""
+    if row[0].kind == HIT:
+        took = _took(row[0])
+        return f"{'\N{MINUS SIGN}' if took else ''}{_tenths_share(took, life)}"
+    healed = sum(event.amount for event in row if event.kind == HEAL)
+    return f"+{_tenths_share(healed, life)}" if healed else ""
+
+
+def _run_detail(run: Sequence[RecapEvent], names: dict[int, str], life: int | None) -> str:
+    """How many heals a run holds, from how many players, its largest abilities, and its soaks.
+
+    A caster the roster does not hold is no player, and is said as
+    `caster_name` says it.
+    """
+    heals = [event for event in run if event.kind == HEAL]
+    soaked = sum(event.amount for event in run if event.kind == ABSORB)
+    if not heals:
+        return f"{soaked:,} soaked"
+    known = {event.source_id for event in heals if event.source_id in names}
+    casters = [quantity(len(known), "player", "players")] if known else []
+    if any(event.source_id not in names for event in heals):
+        casters.append(caster_name(None, names))
+    healed: dict[str, int] = {}
+    for event in heals:
+        healed[event.ability_name] = healed.get(event.ability_name, 0) + event.amount
+    largest = sorted(healed.items(), key=lambda item: item[1], reverse=True)[:RUN_ABILITIES]
+    abilities = ", ".join(
+        f"{name} +{f'{amount:,}' if life is None else _tenths_share(amount, life)}"
+        for name, amount in largest
+    )
+    detail = f"{quantity(len(heals), 'heal', 'heals')} from {' and '.join(casters)}: {abilities}"
+    return f"{detail} · shields soaked {soaked:,}" if soaked else detail
+
+
+def _run_row(
+    run: Sequence[RecapEvent], death: Death, names: dict[int, str], marker_id: str,
+    has_curve: bool, life: int | None,
+) -> RecapRow:
+    """The one row of several heals and soaks, placed at the last of them."""
+    last = run[-1]
+    start, end = _before(run[0], death), _before(last, death)
+    before = f"{end} s" if start == end else f"{start} \N{EN DASH} {end} s"
+    health = _health_text(last)
+    ability = "Healing received" if any(event.kind == HEAL for event in run) else "Shields"
+    return RecapRow(
+        seconds_before=before,
+        kind=RUN,
+        ability=ability,
+        heading=ability,
+        share=_row_share(run, life),
+        detail=_run_detail(run, names, life),
+        health=health,
+        health_percent=last.health_percent,
+        tooltip=at_moment(healing_run_tooltip(run, names), before, health),
+        marker_id=marker_id,
+        marker_x=curve_x(last.timestamp_ms, death) if has_curve else None,
+    )
+
+
 def _recap_row(
     event: RecapEvent, death: Death, names: dict[int, str], marker_id: str, has_curve: bool,
-    auras: PlayerAuras | None, events: tuple[RecapEvent, ...],
+    auras: PlayerAuras | None, events: tuple[RecapEvent, ...], life: int | None,
 ) -> RecapRow:
-    """One row of the recap table.
+    """One row of the recap table that stands for a single event.
 
-    `events` is every row of the same run-up, which a press reads to sum what
+    `events` is every event of the same run-up, which a press reads to sum what
     arrived while its buff was up. A row that is not a press ignores it.
     """
     if event.kind == HIT:
@@ -341,15 +468,19 @@ def _recap_row(
     if band is not None:
         tooltip = press_tooltip(band, death.timestamp_ms, events)
     cover_x, cover_width = _cover_of(band, death)
+    before = f"{_before(event, death)} s"
+    health = _health_text(event)
     return RecapRow(
-        seconds_before=f"{(death.timestamp_ms - event.timestamp_ms) / 1000:.1f} s",
+        seconds_before=before,
         kind=event.kind,
         ability=event.ability_name,
+        heading=event.ability_name,
+        share=_row_share((event,), life),
         detail=detail,
-        health="" if event.health_percent is None else f"{event.health_percent}%",
+        health=health,
         health_percent=event.health_percent,
         ability_id=event.ability_id or None,
-        tooltip=tooltip,
+        tooltip=None if tooltip is None else at_moment(tooltip, before, health),
         marker_id=marker_id,
         # `curve_x` does not clamp its input to the run-up window: it trusts
         # that `recap_timeline` already filtered events to
@@ -626,13 +757,17 @@ def _took(event: RecapEvent) -> int:
 
 def _sentence(
     events: Sequence[RecapEvent], readings: Sequence[HealthSample], death: Death,
-    life: int | None,
+    life: int | None, previous_ms: int | None,
 ) -> str:
     """The run-up's figures in a line, each part only where its figures exist.
 
     `readings` are those of `readings_in_window`, oldest first. What was healed
     is stated, a nought included, wherever a hit or a heal says the player was
     in anything at all.
+
+    `previous_ms` is the player's previous death. Where it falls inside the
+    run-up, `events` and `readings` start after it, and the sentence says over
+    how long they run.
     """
     parts = []
     if readings:
@@ -651,10 +786,11 @@ def _sentence(
     healed = sum(event.amount for event in events if event.kind == HEAL)
     shielded = sum(event.amount for event in events if event.kind == ABSORB)
     if taken:
-        parts.append(
-            f"In {RUN_UP_SECONDS:g} seconds: {_share(taken, life)} of a life taken, "
-            "shields included."
-        )
+        span = f"In {RUN_UP_SECONDS:g} seconds"
+        if previous_ms is not None and previous_ms > window_start(death):
+            since = (death.timestamp_ms - previous_ms) / 1000
+            span = f"In the {since:.1f} seconds since the previous death"
+        parts.append(f"{span}: {_share(taken, life)} of a life taken, shields included.")
     if taken or healed or shielded:
         parts.append(
             f"Healing received: {_share(healed, life)}, shields: {_share(shielded, life)}."
@@ -762,23 +898,23 @@ def build_deaths(
         slug = f"death-{index}"
         auras = loaded.auras_by_actor.get(death.actor_id)
         judged = judge_death(loaded.damage_taken, loaded.health_samples, death)
-        speed = last_of_life(
-            loaded.damage_taken, death, judged.kind, judged.max_hit_points,
-            max(
-                (
-                    earlier.timestamp_ms
-                    for earlier in loaded.deaths
-                    if earlier.actor_id == death.actor_id
-                    and earlier.timestamp_ms < death.timestamp_ms
-                ),
-                default=None,
+        life = judged.max_hit_points
+        previous_ms = max(
+            (
+                earlier.timestamp_ms
+                for earlier in loaded.deaths
+                if earlier.actor_id == death.actor_id
+                and earlier.timestamp_ms < death.timestamp_ms
             ),
+            default=None,
         )
+        speed = last_of_life(loaded.damage_taken, death, judged.kind, life, previous_ms)
         came = death_class(judged.kind, speed.took_ms if speed else None)
         if trimmed:
             # Not computed and discarded: the tier exists to skip this work.
             curve = None
             timeline: tuple[RecapRow, ...] = ()
+            unlisted = ""
             has_health = False
             sentence = ""
             hit_table = None
@@ -786,23 +922,31 @@ def build_deaths(
             events = recap_timeline(loaded, death)
             readings = readings_in_window(loaded.health_samples, death)
             curve = build_health_curve(events, readings, death)
-            sentence = _sentence(events, readings, death, judged.max_hit_points)
-            hit_table = _what_hit_table(events, death, judged.kind, speed, judged.max_hit_points)
+            # A player who died a few seconds earlier had another life in this
+            # run-up: what took that one says nothing of how this one went.
+            since = window_start(death) if previous_ms is None else previous_ms + 1
+            lived = tuple(event for event in events if event.timestamp_ms >= since)
+            sentence = _sentence(
+                lived, tuple(one for one in readings if one.timestamp_ms >= since), death, life,
+                previous_ms,
+            )
+            hit_table = _what_hit_table(lived, death, judged.kind, speed, life)
             # Every event still reaches the curve and the press tooltips below:
             # health is reconstructed from the whole run-up, and a press sums what
             # arrived inside its cover from the same unfiltered list. Only which
             # rows a reader is shown narrows here -- see design section 4.1.
-            drawn = tuple(
-                event
-                for event in events
-                if event.kind != CAST or _press_band(event, death, auras) is not None
-            )
+            has_curve = curve is not None
             timeline = tuple(
-                _recap_row(event, death, names, f"{slug}-e{position}", curve is not None, auras,
-                           events)
-                for position, event in enumerate(drawn)
+                _recap_row(row[0], death, names, f"{slug}-e{position}", has_curve, auras, events,
+                           life)
+                if len(row) == 1
+                else _run_row(row, death, names, f"{slug}-e{position}", has_curve, life)
+                for position, row in enumerate(_listed(events, death, auras))
             )
-            has_health = any(row.health_percent is not None for row in timeline)
+            unlisted = _unlisted_text(events)
+            # Read off every event, as the curve is: a life known only at an event
+            # with no row still draws a line, which the card must not deny.
+            has_health = any(event.health_percent is not None for event in events)
         at = availability_at(
             loaded.players, loaded.casts, death, defensives, consumables, externals,
             visible_from_ms=start_ms,
@@ -838,7 +982,10 @@ def build_deaths(
                 # words the ledger uses.
                 health_badge=badge_for(Confidence.DERIVED) if has_health else None,
                 health_curve=curve,
-                timeline_summary=quantity(len(timeline), "event", "events"),
+                timeline_summary=(
+                    f"Event by event, {quantity(len(timeline), 'event', 'events')}"
+                ),
+                timeline_unlisted=unlisted,
                 timeline_note=(
                     TRIMMED_CARD_NOTE if trimmed else ("" if timeline else NO_TIMELINE_EVENT)
                 ),
```

Change `src/wowperf/domain/report/model.py`:

```diff
diff --git a/src/wowperf/domain/report/model.py b/src/wowperf/domain/report/model.py
index cf318124..c9193516 100644
--- a/src/wowperf/domain/report/model.py
+++ b/src/wowperf/domain/report/model.py
@@ -354,26 +354,32 @@ class PlayerTimeline(Frozen):
 
 
 class RecapRow(Frozen):
-    """One event of a death's last seconds, formatted.
+    """One event of a death's last seconds, or one run of heals and soaks, formatted.
 
-    `kind` is one of "hit", "absorb", "heal", "cast": a row class the template
-    maps to colour and to nothing else. `health` is the reconstructed health
-    after the event as "62%", or "" before the first reading; `health_percent`
-    is the same figure as a number, so the template can draw a bar without
-    computing one. A share of the player's own health, never a duration.
+    `kind` is one of "hit", "absorb", "heal", "cast", or "heals" for a run: a
+    row class the template maps to colour and to nothing else. `health` is the
+    reconstructed health after the event, or after a run's last one, as "62%",
+    or "" before the first reading; `health_percent` is the same figure as a
+    number, so the template can draw a bar without computing one. A share of the
+    player's own health, never a duration.
 
-    `ability_id` names the ability for an icon, or is None where the log named
-    none. Zero is never used: the ability dictionary maps zero to "Unknown
-    Ability" with a real icon file, so a zero would draw art beside a row
-    nobody identified.
+    `ability_id` names the ability for an icon, or is None on a run and where
+    the log named none. Zero is never used: the ability dictionary maps zero to
+    "Unknown Ability" with a real icon file, so a zero would draw art beside a
+    row nobody identified.
 
-    `tooltip` is what the log recorded about this one event, or None on a
-    cast, which carries no figures of its own to show.
+    `tooltip` is when the row happened, the life after it, and what the log
+    recorded about it.
     """
 
     seconds_before: str
     kind: str
     ability: str
+    heading: str = ""
+    """What this row's panel is about, for a panel shown away from the row."""
+    share: str = ""
+    """What a hit took or heals gave, signed, as a share of the maximum life. "" on
+    a row that did neither, and where that life is unknown."""
     detail: str = ""
     health: str = ""
     health_percent: int | None = None
@@ -570,11 +576,13 @@ class DeathCard(Frozen):
 
     Every string is formatted by the builder. `timeline_summary` labels the table
     with what it holds and `timeline_note` says why it is empty when it is.
-    `health_badge` is None when no row carries health and `health_note` then says
-    why. `health_curve` is None then too, and on the rarer condition that the
-    line would have no length to draw, so a card never carries an axis with
-    nothing on it. `came_back` is one of the four return lines and always
-    carries its badge.
+    `timeline_unlisted` counts the heals and soaks of nothing the table leaves
+    out, "" where there is none.
+    `health_badge` is None when no event of the run-up, listed or not, carries
+    health, and `health_note` then says why. `health_curve` is None then too,
+    and on the rarer condition that the line would have no length to draw, so a
+    card never carries an axis with nothing on it. `came_back` is one of the
+    four return lines and always carries its badge.
 
     `killing_blow_id` names the ability in the heading for an icon, or is None
     where the log named none. Zero is never used: the ability dictionary maps
@@ -604,6 +612,7 @@ class DeathCard(Frozen):
     timeline: tuple[RecapRow, ...] = ()
     timeline_summary: str = ""
     timeline_note: str = ""
+    timeline_unlisted: str = ""
     health_badge: Badge | None = None
     health_curve: HealthCurve | None = None
     health_note: str = ""
```

Change `src/wowperf/domain/report/tooltip.py`:

```diff
diff --git a/src/wowperf/domain/report/tooltip.py b/src/wowperf/domain/report/tooltip.py
index 0305a1a3..11d96700 100644
--- a/src/wowperf/domain/report/tooltip.py
+++ b/src/wowperf/domain/report/tooltip.py
@@ -1,7 +1,9 @@
 # ABOUTME: What one event of a death is worth saying, as labelled lines the page prints.
 # ABOUTME: Reports the fields of a single event and apportions none of them between causes.
 
-from wowperf.domain.analysis.recap import HIT, RecapEvent
+from collections.abc import Sequence
+
+from wowperf.domain.analysis.recap import HEAL, HIT, RecapEvent
 from wowperf.domain.auras import PlayerAuras, clipped_bands, resolve_aura
 from wowperf.domain.events import CastEvent, DamageTakenEvent
 from wowperf.domain.findings import Confidence
@@ -96,6 +98,31 @@ def absorb_tooltip(event: RecapEvent, names: dict[int, str]) -> Tooltip:
     )
 
 
+def healing_run_tooltip(run: Sequence[RecapEvent], names: dict[int, str]) -> Tooltip:
+    """Each heal and each soak of a run, in time order, and who cast it."""
+    return Tooltip(
+        lines=tuple(
+            TooltipLine(
+                label=f"{event.ability_name}, from {caster_name(event.source_id, names)}",
+                value=f"+{event.amount:,}" if event.kind == HEAL else f"{event.amount:,} soaked",
+            )
+            for event in run
+        ),
+        note=NO_OVERHEAL_FIELD if any(event.kind == HEAL for event in run) else "",
+    )
+
+
+def at_moment(tooltip: Tooltip, before: str, health: str) -> Tooltip:
+    """A row's panel, opened on when the row happened and on the life it left.
+
+    `health` is "" where the life is unknown, and its line is then left out.
+    """
+    opening = [TooltipLine(label="Before the death", value=before)]
+    if health:
+        opening.append(TooltipLine(label="Health after", value=health))
+    return tooltip.model_copy(update={"lines": (*opening, *tooltip.lines)})
+
+
 RATE_GAP_IS_SUGGESTIVE = (
     "The gap between the two rates is suggestive, not attributable: this ability is one of "
     "several things reducing every hit, and the log separates none of them."
```

- [ ] **Step 4: Write the pinned pages again**

`minimal.html` moves where it draws its card's table: the « Life » column, the summary's words, and the panels' two opening lines. No other pinned page moves: `raid.html`'s death has no event in its window before Task 5.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/adapters/render/test_html_sections.py tests/adapters/render/test_night_html_invariants.py tests/domain/report/test_build_deaths.py tests/domain/report/test_death_events.py tests/domain/report/test_death_judgement.py <pinned> -q`
Expected: 418 passed

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 6: Commit**

```text
Fold a death card's heals into runs, and state each row's share

A card listed every heal on its own row: a median of 49 rows on the
keys read, most of them heals between two hits. The heals and soaks
between two hits or presses are now one row naming its three largest,
with each heal and its caster in the row's panel; a heal of nothing is
counted under the list. Each row states what it took or gave as a
share of a life, and its panel opens on when it came and the life
after it, so that it reads away from the table.
```

---

### Task 5: The card as drawn

Design §5.1, §5.2, §5.5 and §5.7. The full card, top to bottom: a line with the moment, the class in its colour, the speed and the badge; the title; the sentence; the curve, pinned; then two columns, « What hit » and the events on the left, the defensives and what the others could give on the right, as chips grouped by state.

**Files:**
- Modify: `src/wowperf/adapters/render/_deaths.html.j2`
- Create: `src/wowperf/adapters/render/deaths.css.j2`
- Create: `src/wowperf/adapters/render/deaths.js.j2`
- Modify: `src/wowperf/adapters/render/html.py`
- Modify: `src/wowperf/adapters/render/night.html.j2`
- Modify: `src/wowperf/adapters/render/raid.html.j2`
- Modify: `src/wowperf/adapters/render/report.css.j2`
- Modify: `src/wowperf/adapters/render/report.html.j2`
- Modify: `src/wowperf/domain/analysis/what_hit.py`
- Modify: `src/wowperf/domain/report/deaths.py`
- Modify: `src/wowperf/domain/report/health_curve.py`
- Modify: `src/wowperf/domain/report/model.py`
- Modify: `src/wowperf/domain/report/night_build.py`
- Modify: `src/wowperf/domain/report/night_model.py`
- Modify: `src/wowperf/lab/cards.py`
- Test, new: `tests/adapters/render/test_death_card_html.py`
- Test: `tests/adapters/render/test_html.py`
- Test: `tests/adapters/render/test_html_invariants.py`
- Test: `tests/adapters/render/test_html_sections.py`
- Test: `tests/adapters/render/test_raid_html_invariants.py`
- Test: `tests/adapters/render/test_unjudged_row_html.py`
- Test: `tests/adapters/render/tooltips.py`
- Test, new: `tests/domain/report/test_death_drawing.py`
- Test: `tests/domain/report/test_death_judgement.py`
- Test: `tests/lab/test_cards.py`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/minimal.html`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/night.html`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/progression.html`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/raid.html`
- Pinned page, written by the command of its step: `tests/golden/analyze/abc123-36.html`

**Interfaces:**
- Consumes: everything Tasks 2 to 4 produce.
- Produces on `HealthCurve`: `zone: CurveZone | None` (the last of the life, cut at the card's left edge, none where the speed has no time), `marks: tuple[CurveMark, ...]` (an icon on each hit that took `MARKED_PERCENT` of a life or more in health, lifted where two are nearer than an icon's width, three times at most), `covers: tuple[CurveCover, ...]` (one bar per covered window), `moments: tuple[CurveMoment, ...]` (one point per tenth of a second that holds a listed row, with its rows), and a legend for each.
- Produces: `with_rows(curve, rows, instants, death) -> HealthCurve` in `health_curve.py`, which `build_deaths` calls once the rows are built.
- Produces: `AvailabilityGroup.heading` and `AvailabilityGroup.lines: tuple[AvailabilityLine, ...]`, each a state, its words and its rows, in the order Ready, Not seen, Pressed and still up, Pressed and over by then, Pressed, On cooldown, Not judged. `AvailabilityGroup.rows` stays for the trimmed card.
- Produces: `DeathCard.is_trimmed: bool`, `NightReport.draws_full_cards: bool`, `MARKED_PERCENT` in `domain/analysis/what_hit.py`, `Panels.ids_of(rows) -> str` (each row's panel id once, in the rows' order, joined by a space).
- Produces, for tests: `panels_named_by(html, names) -> list[str]` in `tests/adapters/render/tooltips.py`, each panel a host names, in its order.
- Produces in the page: a card carries `id="{{ scope }}{{ death.slug }}"`; a point is `<a class="hp-at" href="#<row id>" data-tip="<panel ids>" aria-label="4.2 s before the death">`; an icon is `<use class="hp-icon" href="#icon-<ability id>">`.

- [ ] **Step 1: Write the tests**

The fixture behind `golden/raid.html` gains one death with a whole run-up: a reading, hits of two abilities of which one takes a fair share, one hit too small for an icon and one soaked whole, a run of two heals from two casters, a heal of nothing, a shield soak, a press of an own defensive whose aura the fixture states, and a killing blow.

Create `tests/adapters/render/test_death_card_html.py`:

```python
# ABOUTME: The full death card as each page draws it: its heading, its curve, what hit, the events
# ABOUTME: and the chips. And which pages carry the rules and the script that draw one.

import re
from collections.abc import Callable
from pathlib import Path

import pytest
from markupsafe import escape

from tests.adapters.render.test_deaths_healers_html import mplus_html
from tests.adapters.render.test_night_html_invariants import (
    a_night_page_with_no_cards,
    a_night_report,
    golden_night_html,
)
from tests.adapters.render.test_raid_html_invariants import (
    _panel,
    a_golden_raid_report,
    golden_raid_html,
)
from tests.adapters.render.tooltips import panels_named_by
from wowperf.adapters.render import html as renderer
from wowperf.adapters.render.html import _environment, render_night, render_raid
from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.analysis.death_kinds import DeathClass
from wowperf.domain.report.model import DeathCard, HealthCurve

TEMPLATES = Path(renderer.__file__).parent


def the_card() -> DeathCard:
    """The one death of the pinned raid page: a whole run-up, built by the real builder."""
    (card,) = a_golden_raid_report().deaths
    return card


def the_curve() -> HealthCurve:
    curve = the_card().health_curve
    assert curve is not None
    return curve


PAGES: dict[str, Callable[[], str]] = {
    "run": lambda: mplus_html(the_card()),
    "raid": golden_raid_html,
}


def card_on(html: str) -> str:
    """The full card's own markup, up to what the Deaths tab draws after its cards."""
    panel = _panel(html, "tab-deaths")
    start = panel.index('<div class="card death-card"')
    ends = [at for mark in ('<p class="sub">Not additive', "</section>")
            if (at := panel.find(mark, start)) > 0]
    return panel[start:min(ends)]


def text_of(markup: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup)).strip()


def test_the_fixture_s_card_holds_every_part_a_card_can_draw() -> None:
    """The precondition of the pinned page: a part the fixture lacks is a part it cannot guard."""
    card, curve = the_card(), the_curve()

    assert not card.is_trimmed
    assert card.speed and card.sentence and card.what_hit and card.timeline_unlisted
    assert len(card.what_hit.rows) > 1
    assert {row.kind for row in card.timeline} == {"hit", "heals", "absorb", "cast"}
    assert curve.zone and curve.covers and curve.readings and curve.moments
    assert 0 < len(curve.marks) < sum(row.kind == "hit" for row in card.timeline)
    assert {line.state for group in card.availability for line in group.lines} >= {
        "faded", "unseen"
    }


@pytest.mark.parametrize("page", sorted(PAGES))
def test_the_parts_of_a_full_card_come_in_their_order(page: str) -> None:
    html = card_on(PAGES[page]())

    parts = [
        '<p class="death-crumb">', "<h3>", '<p class="detail">', "<h4>Health</h4>",
        '<div class="hp-pinned">', '<svg class="hp-curve"', '<p class="hp-keys">',
        "A dot is", '<div class="death-grid">', "<h4>What hit", "<h4>Events</h4>",
        '<details class="events">', "not listed", "<h4>Their defensives",
        "<h5>Consumables", "<h4>What the others could give", 'class="avail healers"',
    ]
    places = [html.find(part) for part in parts]
    assert -1 not in places, parts[places.index(-1)]
    assert places == sorted(places)


@pytest.mark.parametrize("page", sorted(PAGES))
def test_the_crumb_and_the_heading_say_when_how_who_and_what(page: str) -> None:
    card, html = the_card(), card_on(PAGES[page]())

    crumb = html[html.index('<p class="death-crumb">'):html.index("</p>")]
    said = " &middot; ".join((card.when, card.class_label, card.speed))
    assert text_of(crumb) == f"{said} derived"
    assert f'<span class="swatch k-{card.death_class}"></span>' in crumb
    heading = html[html.index("<h3>"):html.index("</h3>")]
    assert text_of(heading) == f"{card.player} {card.class_name} died to {card.killing_blow}"
    assert f"<small>{card.class_name}</small>" in heading
    assert str(escape(card.sentence)) in html


def test_a_card_with_no_speed_and_no_sentence_draws_neither() -> None:
    card = the_card().model_copy(
        update={"speed": "", "sentence": "", "sentence_badge": None, "class_badge": None}
    )
    html = card_on(mplus_html(card))

    crumb = html[html.index('<p class="death-crumb">'):html.index("</p>")]
    assert text_of(crumb) == f"{card.when} &middot; {card.class_label}"
    assert '<p class="detail">' not in html[:html.index("<h4>")]


@pytest.mark.parametrize("page", sorted(PAGES))
def test_the_card_carries_its_own_id(page: str) -> None:
    html = PAGES[page]()

    assert html.count(f'<div class="card death-card" id="{the_card().slug}">') == 1


# The curve.


def test_the_zone_and_the_bars_are_drawn_where_the_builder_put_them() -> None:
    curve, html = the_curve(), card_on(golden_raid_html())

    assert curve.zone is not None
    assert (f'<rect class="hp-zone" x="{curve.zone.x}" y="{curve.plot_y0}" '
            f'width="{curve.zone.width}" height="{curve.plot_height}"></rect>') in html
    (bar,) = curve.covers
    assert (f'<rect class="hp-bar-under" x="{bar.x}" y="{curve.cover_y}" width="{bar.width}" '
            f'height="{curve.cover_height}"><title>{bar.hover}</title></rect>') in html


def test_a_curve_with_no_zone_no_bar_and_no_point_draws_and_names_none() -> None:
    bare = the_curve().model_copy(update={
        "zone": None, "covers": (), "cover_legend": "", "marks": (), "mark_legend": "",
        "moments": (), "moment_legend": "",
    })
    html = card_on(mplus_html(the_card().model_copy(update={"health_curve": bare})))

    for part in ("hp-zone", "hp-bar-under", "hp-at", "hp-icon", "hp-keys"):
        assert part not in html, part


def test_the_keys_name_what_the_curve_draws() -> None:
    curve, html = the_curve(), card_on(golden_raid_html())

    keys = text_of(html[html.index('<p class="hp-keys">'):].split("</p>")[0])
    assert curve.zone is not None
    # No icon resolves on this page, so none is drawn and the keys do not speak of one.
    assert keys == " ".join((curve.zone.legend, curve.cover_legend, curve.moment_legend))


def test_a_marked_hit_draws_its_icon_from_the_page_s_own_symbol() -> None:
    curve = the_curve()
    mark = curve.marks[0]
    html = render_raid(
        a_golden_raid_report(), CdnIcons({mark.ability_id: "spell_holy_divineshield.jpg"})
    )

    size = f'width="{curve.mark_size}" height="{curve.mark_size}"'
    drawn = (f'<use class="hp-icon" href="#icon-{mark.ability_id}" '
             f'x="{mark.x}" y="{mark.y}" {size}></use>')
    assert drawn in card_on(html)
    assert html.count(f'<symbol id="icon-{mark.ability_id}"') == 1
    assert curve.mark_legend in card_on(html)


def points_on(html: str) -> list[tuple[str, str, str]]:
    return re.findall(
        r'<a class="hp-at" href="#([^"]+)" data-tip="([^"]+)"\s+aria-label="([^"]+)">', html
    )


@pytest.mark.parametrize("page", sorted(PAGES))
def test_a_point_names_the_panels_of_its_rows_and_links_to_the_first(page: str) -> None:
    html = PAGES[page]()
    moments = the_curve().moments

    points = points_on(html)
    assert len(points) == len(moments) > 1
    for (href, _tips, label), moment in zip(points, moments, strict=True):
        assert (href, label) == (moment.rows[0].marker_id, moment.label)
        assert f'<tr class="{moment.rows[0].kind}" id="{href}" tabindex="0">' in html
    for (_href, tips, _label), moment in zip(points, moments, strict=True):
        assert [name for row in moment.rows for name in [tip_of(html, row.marker_id)]] == (
            tips.split(" ")
        )
        assert len(panels_named_by(html, tips)) == len(moment.rows)


def tip_of(html: str, row_id: str) -> str:
    row = html[html.index(f'id="{row_id}" tabindex="0"'):]
    found = re.search(r'data-tip="([^"]+)"', row[:row.index("</tr>")])
    assert found is not None
    return found.group(1)


def test_a_point_that_several_rows_share_names_each_panel_once_in_their_order() -> None:
    curve = the_curve()
    first, second = curve.moments[0], curve.moments[1]
    shared = first.model_copy(update={"rows": (*first.rows, *second.rows, *first.rows)})
    html = mplus_html(the_card().model_copy(update={
        "health_curve": curve.model_copy(update={"moments": (shared,)})
    }))

    ((href, tips, _label),) = points_on(html)
    assert href == first.rows[0].marker_id
    assert tips.split(" ") == [tip_of(html, row.marker_id) for row in (*first.rows, *second.rows)]


def test_a_point_whose_rows_have_no_panel_names_none_and_still_links() -> None:
    curve = the_curve()
    mute = curve.moments[0].model_copy(update={
        "rows": tuple(row.model_copy(update={"tooltip": None}) for row in curve.moments[0].rows)
    })
    html = card_on(mplus_html(the_card().model_copy(update={
        "health_curve": curve.model_copy(update={"moments": (mute,)})
    })))

    opening = html[html.index('<a class="hp-at"'):].split(">")[0]
    assert f'href="#{mute.rows[0].marker_id}"' in opening
    assert "data-tip" not in opening


def test_a_point_s_strip_covers_the_plot_and_is_drawn_over_everything_else() -> None:
    curve, html = the_curve(), card_on(golden_raid_html())

    drawing = html[html.index('<svg class="hp-curve"'):html.index("</svg>")]
    first = curve.moments[0]
    assert (f'<rect x="{first.x}" y="{curve.plot_y0}" width="{curve.moment_width}" '
            f'height="{curve.plot_height}"></rect>') in drawing
    after = drawing[drawing.index('<a class="hp-at"'):]
    assert set(re.findall(r'class="([^"]+)"', after)) == {"hp-at"}


LINKED: dict[str, Callable[[], str]] = {
    "run": lambda: mplus_html(the_card()),
    "raid": golden_raid_html,
    "raid, with icons": lambda: render_raid(
        a_golden_raid_report(),
        CdnIcons({mark.ability_id: "spell_holy_divineshield.jpg" for mark in the_curve().marks}),
    ),
    "night, every pull deep": lambda: golden_night_html(deep_every_pull=True),
}


@pytest.mark.parametrize("page", sorted(LINKED))
def test_every_link_inside_the_page_names_an_id_of_the_page_and_no_id_is_twice(page: str) -> None:
    html = LINKED[page]()

    ids = re.findall(r'\sid="([^"]+)"', html)
    assert len(ids) == len(set(ids))
    links = re.findall(r'\shref="#([^"]+)"', html)
    assert links
    assert set(links) <= set(ids)


# What hit, and the events.


@pytest.mark.parametrize("page", sorted(PAGES))
def test_what_hit_is_a_table_with_a_bar_on_the_life_each_ability_took(page: str) -> None:
    table, html = the_card().what_hit, card_on(PAGES[page]())
    assert table is not None

    drawn = html[html.index("<h4>What hit"):html.index("<h4>Events</h4>")]
    assert re.findall(r"<th(?: [^>]*)?>(.*?)</th>", drawn) == [
        "Ability", "Hits", "Largest", table.taken_heading, "Of which at the end",
    ]
    assert re.findall(r'<span class="taken-bar"><span style="width: ([\d.]+)%">', drawn) == [
        str(row.width) for row in table.rows
    ]
    for row in table.rows:
        cells = (row.ability, str(row.hits), row.largest, row.taken, row.last)
        assert " ".join(cell for cell in cells if cell) in text_of(drawn)
    assert table.badge is not None
    assert f'<a class="badge {table.badge.tint}"' in drawn


def test_the_column_of_the_end_goes_where_the_end_is_not_known() -> None:
    table = the_card().what_hit
    assert table is not None
    unknown = table.model_copy(update={"has_last": False, "small_note": "2 more took little."})
    html = card_on(mplus_html(the_card().model_copy(update={"what_hit": unknown})))

    drawn = html[html.index("<h4>What hit"):html.index("<h4>Events</h4>")]
    assert "Of which at the end" not in drawn
    assert drawn.count("<td") == 4 * len(table.rows)
    assert '<p class="nests">2 more took little.</p>' in drawn


def test_a_card_with_nothing_to_say_of_what_hit_draws_no_table_of_it() -> None:
    html = card_on(mplus_html(the_card().model_copy(update={"what_hit": None})))

    assert "What hit" not in html
    assert "<h4>Events</h4>" in html


def test_an_ability_only_the_table_of_hits_names_still_draws_its_icon() -> None:
    table = the_card().what_hit
    assert table is not None
    only = 987_654
    row = table.rows[0].model_copy(update={"ability_id": only})
    report = a_golden_raid_report()
    card = the_card().model_copy(update={"what_hit": table.model_copy(update={"rows": (row,)})})
    html = render_raid(
        report.model_copy(update={"deaths": (card,)}),
        CdnIcons({only: "spell_holy_divineshield.jpg"}),
    )

    assert f'<span class="icon i-{only}" aria-hidden="true"></span>' in card_on(html)


# The chips.


@pytest.mark.parametrize("page", sorted(PAGES))
def test_every_state_of_every_group_is_a_line_of_chips(page: str) -> None:
    card, html = the_card(), card_on(PAGES[page]())

    lines = re.findall(r'<div class="death-state (\w+)">(.*?)</div>', html, re.S)
    wanted = [line for group in card.availability for line in group.lines]
    assert [state for state, _ in lines] == [line.state for line in wanted]
    for (_state, markup), line in zip(lines, wanted, strict=True):
        assert f'<span class="state-word">{line.label}</span>' in markup
        chips = [text_of(chip) for chip in markup.split('<span class="ch">')[1:]]
        assert chips == [
            " ".join(part for part in (row.ability, row.owner, row.detail) if part)
            for row in line.rows
        ]


def test_a_group_with_no_chip_says_why_under_its_heading() -> None:
    card = the_card()
    empty = card.availability[2]
    assert not empty.lines and empty.note

    html = card_on(mplus_html(card))
    assert str(escape(empty.note)) in html[html.index("<h4>What the others could give"):]


# Which pages carry the rules and the script of a full card.


def sheet() -> str:
    return _environment().get_template("deaths.css.j2").render()


def script() -> str:
    return _environment().get_template("deaths.js.j2").render()


@pytest.mark.parametrize("page", sorted(LINKED))
def test_a_page_with_a_full_card_carries_its_rules_and_its_script_once(page: str) -> None:
    html = LINKED[page]()

    style = html[html.index("<style>"):html.index("</style>")]
    (code,) = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert style.count(sheet()) == 1
    assert code.count(script()) == 1


def test_a_night_with_one_deep_pull_carries_them_and_one_without_does_not() -> None:
    assert a_night_report(deep_every_pull=True).draws_full_cards
    for html in (golden_night_html(), a_night_page_with_no_cards()):
        assert "death-card" not in html
        assert script() not in html
    assert "death-card" in render_night(a_night_report(deep_every_pull=True))


def test_the_list_opens_before_the_page_scrolls_to_the_row_in_it() -> None:
    html = golden_raid_html()

    assert html.index(script()) < html.index("target.scrollIntoView()")


def test_only_the_pages_that_draw_a_full_card_include_its_two_files() -> None:
    for name in ("deaths.css.j2", "deaths.js.j2"):
        including = sorted(
            template.name
            for template in TEMPLATES.rglob("*.j2")
            if f'"{name}"' in template.read_text(encoding="utf-8")
        )
        assert including == ["night.html.j2", "raid.html.j2", "report.html.j2"], name


def test_every_class_of_death_has_its_colour() -> None:
    assert set(re.findall(r"\.k-(\w+) \{ --kind: var\(--\w+\); \}", sheet())) == {
        str(one) for one in DeathClass
    }
```

Change `tests/adapters/render/test_html.py`:

```diff
diff --git a/tests/adapters/render/test_html.py b/tests/adapters/render/test_html.py
index b9aa8540..ba9e46c5 100644
--- a/tests/adapters/render/test_html.py
+++ b/tests/adapters/render/test_html.py
@@ -315,5 +315,5 @@ def test_the_death_card_heading_still_carries_no_panel() -> None:
         killing_blow="Frigid Roar", killing_blow_id=45438,
     ),)))
     head = html[html.index('<h2 id="deaths">'):html.index('<h2 id="interrupts">')]
-    assert 'class="row-head"' in head
+    assert '<div class="card death-card">' in head
     assert "data-tip=" not in head
```

Change `tests/adapters/render/test_html_invariants.py`:

```diff
diff --git a/tests/adapters/render/test_html_invariants.py b/tests/adapters/render/test_html_invariants.py
index d4ea3dd7..954aeda1 100644
--- a/tests/adapters/render/test_html_invariants.py
+++ b/tests/adapters/render/test_html_invariants.py
@@ -45,10 +45,14 @@ from wowperf.domain.report.model import (
     ComparisonRow,
     ComparisonTable,
     CooldownRow,
+    CurveCover,
     CurveGuide,
+    CurveMark,
+    CurveMoment,
     CurvePoint,
     CurveReading,
     CurveTick,
+    CurveZone,
     DamageBar,
     DamageTrack,
     DeathCard,
@@ -794,6 +798,8 @@ def test_an_ability_only_a_comparison_table_names_still_draws_its_icon() -> None
     drawn_anyway = {row.ability_id for row in all_ledger_rows(report)}
     for card in report.deaths:
         drawn_anyway.add(card.killing_blow_id)
+        if card.what_hit is not None:
+            drawn_anyway.update(row.ability_id for row in card.what_hit.rows)
         drawn_anyway.update(row.ability_id for row in card.timeline)
         for group in card.availability:
             drawn_anyway.update(row.ability_id for row in group.rows)
@@ -1149,6 +1155,19 @@ NUMBERS_THAT_ARE_NOT_TOTALS = {
     (HealthCurve, "label_x"),
     (HealthCurve, "tick_label_y"),
     (HealthCurve, "plot_height"),   # a viewBox coordinate, not a quantity
+    # What the curve carries beside its line, all of it placed in the viewBox.
+    (HealthCurve, "mark_size"),
+    (HealthCurve, "cover_y"),
+    (HealthCurve, "cover_height"),
+    (HealthCurve, "moment_width"),
+    (CurveZone, "x"),
+    (CurveZone, "width"),
+    (CurveMark, "x"),
+    (CurveMark, "y"),
+    (CurveMark, "ability_id"),  # a spell's identity, not a duration
+    (CurveCover, "x"),
+    (CurveCover, "width"),
+    (CurveMoment, "x"),
     (RecapRow, "marker_x"),         # a viewBox coordinate, not a quantity
     (RecapRow, "cover_x"),          # a viewBox coordinate, not a quantity
     (RecapRow, "cover_width"),      # a viewBox coordinate, not a quantity
@@ -1381,9 +1400,8 @@ def a_page_with(cast: CastEvent) -> str:
     )
 
 
-AVAILABILITY_ROW = r'<li class="(pressed|held|faded|ready|cooldown|unseen)">'
-"""One row of an availability group. An evidence bullet is also an `<li>` and carries no
-class, so matching on the class is what tells a judged tool from a finding's evidence.
+AVAILABILITY_ROW = r'<div class="death-state (pressed|held|faded|ready|cooldown|unseen|unjudged)">'
+"""One line of an availability group, holding a chip per tool that stood in that state.
 
 Every state a judged tool can carry, because the assertions below read "this section shows no
 judged tool at all". A state left out of the alternation would let one through and the
@@ -1394,13 +1412,13 @@ def test_a_death_card_names_the_defensives_it_judged() -> None:
     # Cast at 10s, its 25s cooldown elapsed before the window opens at 40s.
     section = deaths_section(a_page_with(owns_barrier(10_000)))
     assert "Prismatic Barrier" in section
-    assert '<li class="ready">' in section
+    assert '<div class="death-state ready">' in section
 
 
 def test_a_defensive_pressed_inside_the_run_up_reads_as_pressed() -> None:
     # Cast at 45s, inside the window that ends at the death at 50s.
     section = deaths_section(a_page_with(owns_barrier(45_000)))
-    assert '<li class="pressed">' in section
+    assert '<div class="death-state pressed">' in section
     assert "5.0 s before death" in section
 
 
@@ -1418,7 +1436,7 @@ def test_the_defensives_group_carries_its_confidence_badge() -> None:
     # Scoped to the group's own heading: the finding card in the same section
     # carries an inferred badge too, and would answer for a missing one here.
     section = deaths_section(a_page_with(owns_barrier(10_000)))
-    heading = re.search(r'<p class="avail-title">Defensives.*?</p>', section, re.S)
+    heading = re.search(r"<h4>Their defensives.*?</h4>", section, re.S)
     assert heading is not None
     assert "badge-inferred" in heading.group()
     assert 'href="#provenance"' in heading.group()
@@ -1445,7 +1463,7 @@ def test_a_death_card_names_a_consumable_whose_cooldown_was_clear() -> None:
                             timestamp_ms=10_000, pull_index=0)
     section = deaths_section(a_page_with_consumables(drunk_early))
     assert "health potion" in section
-    assert '<li class="ready">' in section
+    assert '<div class="death-state ready">' in section
 
 
 def test_the_consumable_group_carries_its_caveat_beside_it() -> None:
@@ -1469,7 +1487,7 @@ def test_a_consumable_still_on_cooldown_shows_its_upper_bound() -> None:
     drunk = CastEvent(actor_id=1, ability_id=1234768, ability_name="Health Potion",
                       timestamp_ms=200_000, pull_index=0)
     section = deaths_section(a_page_with_consumables(drunk))
-    assert '<li class="cooldown">' in section
+    assert '<div class="death-state cooldown">' in section
     assert "at most 100 s left" in section
 
 
```

Change `tests/adapters/render/test_html_sections.py`:

```diff
diff --git a/tests/adapters/render/test_html_sections.py b/tests/adapters/render/test_html_sections.py
index f421eed3..e4c058c1 100644
--- a/tests/adapters/render/test_html_sections.py
+++ b/tests/adapters/render/test_html_sections.py
@@ -26,6 +26,7 @@ from wowperf.domain.report import timeline as timeline_module
 from wowperf.domain.report.build import build_report
 from wowperf.domain.report.model import (
     AvailabilityGroup,
+    AvailabilityLine,
     AvailabilityRow,
     Badge,
     CooldownRow,
@@ -235,13 +236,28 @@ def test_the_rendered_geometry_matches_what_build_timeline_computed() -> None:
     assert f'y="{timeline.ours.baseline_y}"' in html
 
 
-AVAILABILITY_STATES = ("pressed", "held", "faded", "ready", "cooldown", "unseen")
+AVAILABILITY_STATES = ("pressed", "held", "faded", "ready", "cooldown", "unseen", "unjudged")
 """Every state an availability row can carry, which is what this test's name claims to cover."""
 
 
+def a_group(
+    title: str, rows: tuple[AvailabilityRow, ...] = (), badge: Badge | None = None, note: str = ""
+) -> AvailabilityGroup:
+    """A group as the builder hands it over: its rows, and the same rows by state."""
+    states = dict.fromkeys(row.state for row in rows)
+    return AvailabilityGroup(
+        title=title, rows=rows, badge=badge, note=note,
+        lines=tuple(
+            AvailabilityLine(state=state, label=state.title(),
+                             rows=tuple(row for row in rows if row.state == state))
+            for state in states
+        ),
+    )
+
+
 def test_every_row_kind_and_every_availability_state_reaches_the_page_as_a_class() -> None:
     # The template maps a kind and a state to a class and to nothing else, so
-    # the eleven names below are the whole of what tells the rows apart on screen.
+    # the twelve names below are the whole of what tells the rows apart on screen.
     card = DeathCard(
         player="Stonewake", class_name="DeathKnight", when="12:04, pull 5",
         killing_blow="Frigid Roar",
@@ -250,7 +266,7 @@ def test_every_row_kind_and_every_availability_state_reaches_the_page_as_a_class
             for kind in ("hit", "absorb", "heal", "heals", "cast")
         ),
         availability=(
-            AvailabilityGroup(title="Defensives", rows=tuple(
+            a_group(title="Defensives", rows=tuple(
                 AvailabilityRow(ability=state.title(), state=state)
                 for state in AVAILABILITY_STATES
             )),
@@ -262,7 +278,7 @@ def test_every_row_kind_and_every_availability_state_reaches_the_page_as_a_class
     assert [kind for kind in ("hit", "absorb", "heal", "heals", "cast")
             if f'<tr class="{kind}">' not in html] == []
     assert [state for state in AVAILABILITY_STATES
-            if f'<li class="{state}">' not in html] == []
+            if f'<div class="death-state {state}">' not in html] == []
 
 
 def test_a_death_card_with_no_timeline_prints_the_note_the_builder_wrote() -> None:
@@ -290,12 +306,12 @@ def test_a_death_card_renders_its_recap() -> None:
         came_back="Released; first action against an enemy 34.2 s after death.",
         came_back_badge=Badge(label="derived", tint="badge-derived"),
         availability=(
-            AvailabilityGroup(title="Defensives", rows=(
+            a_group(title="Defensives", rows=(
                 AvailabilityRow(ability="Icebound Fortitude", state="cooldown",
                                 detail="at most 14 s left"),
             ), badge=Badge(label="inferred", tint="badge-inferred")),
-            AvailabilityGroup(title="Consumables", note="nothing judged"),
-            AvailabilityGroup(title="Teammates' externals", rows=(
+            a_group(title="Consumables", note="nothing judged"),
+            a_group(title="Teammates' externals", rows=(
                 AvailabilityRow(ability="Ironbark", owner="Leafy", state="ready"),
             ), badge=Badge(label="inferred", tint="badge-inferred")),
         ),
@@ -308,7 +324,7 @@ def test_a_death_card_renders_its_recap() -> None:
     assert '<tr class="hit">' in deaths and str(escape("Snowdrift")) in deaths
     assert 'style="width: 61%"' in deaths and "61%" in deaths
     assert "34.2 s after death" in deaths
-    assert '<li class="cooldown">' in deaths and "at most 14 s left" in deaths
+    assert '<div class="death-state cooldown">' in deaths and "at most 14 s left" in deaths
     assert "Leafy" in deaths and "nothing judged" in deaths
     assert deaths.count('href="#provenance"') >= 4  # health, return, two groups
 
@@ -507,23 +523,26 @@ def test_the_curve_prints_the_legend_and_both_badges_the_builder_wrote() -> None
     assert "measured" in deaths and "derived" in deaths
 
 
-def test_the_health_curve_and_its_legends_share_a_pinned_wrapper() -> None:
+def test_the_health_curve_is_pinned_and_how_it_is_read_scrolls_away_under_it() -> None:
     # A reader hovering a row 1400px down the table still needs the curve that
-    # row lights, and the card stands 2007px against a 900px viewport. Nothing
-    # inside the wrapper is itself a div, so the first closing tag after it is
-    # the wrapper's own.
+    # row lights, and the card stands 2007px against a 900px viewport. The two
+    # sentences on how it is read do not have to stay: pinned, they would take
+    # the rows' own room. Nothing inside the wrapper is itself a div, so the
+    # first closing tag after it is the wrapper's own.
     html = render(a_report(deaths=(a_card(health_curve=a_curve()),)))
     start = html.index('<div class="hp-pinned">')
     pinned = html[start:html.index("</div>", start)]
     assert '<svg class="hp-curve"' in pinned
-    assert pinned.count('<p class="legend">') == 2
+    assert '<p class="legend">' not in pinned
+    after = html[html.index("</div>", start):html.index('<div class="death-grid">')]
+    assert after.count('<p class="legend">') == 2
     assert ".hp-pinned { position: sticky;" in html
 
 
-def test_the_curve_draws_arithmetic_dashed_and_a_stated_reading_as_a_ring() -> None:
+def test_the_curve_draws_a_whole_line_and_a_stated_reading_as_a_ringed_dot() -> None:
     # The line is derived and the dots are measured, and the badges beneath say
-    # so. Saying it in shape as well as in words means a reader who never reads
-    # the legend still sees two different claims.
+    # so. The dots say it in shape too: a reader who never reads the legend
+    # still sees which figures the log stated.
     curve = HealthCurve(
         width=680.0, height=148.0, plot_x0=40.0, plot_x1=648.0, plot_y0=14.0, plot_y1=116.0,
         plot_height=102.0,
@@ -535,11 +554,11 @@ def test_the_curve_draws_arithmetic_dashed_and_a_stated_reading_as_a_ring() -> N
     card = DeathCard(player="Stonewake", class_name="DeathKnight", when="12:04, pull 5",
                      killing_blow="Frigid Roar", health_curve=curve)
     html = render(a_report(deaths=(card,)))
-    # The line is dashed: stroke-linejoin followed by stroke-dasharray appears
-    # only in the .hp-line rule after this change.
-    assert "stroke-linejoin: round; stroke-dasharray: 5 3;" in html
-    # The reading is ringed: the rule now has both fill and stroke, a
-    # combination that did not exist before.
+    # The line's rule ends on its join: no dash follows it, on any page.
+    assert "stroke-width: 1.5;\n  stroke-linejoin: round; }" in html
+    assert "stroke-dasharray: 5 3" not in html
+    assert '<div class="card death-card"' in html
+    # The reading is ringed: the rule has both a fill and a stroke.
     assert "fill: var(--badge-measured); stroke: var(--page); stroke-width: 1.5;" in html
     # The reading's radius is increased so the ring stroke is visible: assert
     # the whole opening tag rather than the bare radius, which could appear
@@ -617,7 +636,7 @@ def test_a_recap_row_prints_its_share_of_a_life_between_the_event_and_its_detail
                    detail="82,410 to health", health="61%")
     deaths = deaths_of(a_card(timeline=(row,)))
     assert re.findall(r"<th>(.*?)</th>", deaths) == [
-        "Before", "Event", "Life", "Detail", "Health",
+        "Before", "Event", "Life", "Detail", "Health after",
     ]
     cells = re.findall(r"<td[^>]*>(.*?)</td>", deaths, re.DOTALL)
     assert [re.sub(r"<[^>]+>", "", cell).strip() for cell in cells] == [
@@ -685,7 +704,7 @@ def test_rendering_without_an_icon_source_is_the_page_as_it_was() -> None:
         timeline=(RecapRow(seconds_before="5.8 s", kind="hit", ability="Snowdrift",
                             ability_id=42),),
         availability=(
-            AvailabilityGroup(title="Defensives", rows=(
+            a_group(title="Defensives", rows=(
                 AvailabilityRow(ability="Icebound Fortitude", state="ready", ability_id=99),
             )),
         ),
@@ -695,7 +714,7 @@ def test_rendering_without_an_icon_source_is_the_page_as_it_was() -> None:
         "timeline": (RecapRow(seconds_before="5.8 s", kind="hit", ability="Snowdrift",
                                ability_id=None),),
         "availability": (
-            AvailabilityGroup(title="Defensives", rows=(
+            a_group(title="Defensives", rows=(
                 AvailabilityRow(ability="Icebound Fortitude", state="ready", ability_id=None),
             )),
         ),
@@ -715,7 +734,7 @@ def test_an_icon_is_drawn_beside_the_killing_blow_in_the_heading() -> None:
 
 def test_an_icon_is_drawn_beside_an_availability_rows_ability() -> None:
     card = a_card(availability=(
-        AvailabilityGroup(title="Defensives", rows=(
+        a_group(title="Defensives", rows=(
             AvailabilityRow(ability="Icebound Fortitude", state="ready", ability_id=99),
         )),
     ))
@@ -1667,15 +1686,15 @@ def test_an_ability_with_no_tooltip_is_not_a_tab_stop() -> None:
     assert "data-tip=" not in html
 
 
-def _li(html: str, state: str) -> str:
-    """The one `<li>` of this state, isolated from the rest of the page.
+def _state_line(html: str, state: str) -> str:
+    """The one line of this state, isolated from the rest of the page.
 
     The death's events already put tooltips on the page, so a bare substring
     check for one proves nothing about the availability rows -- the check has
-    to be scoped to this one list item, and to the panel its host names.
+    to be scoped to this one line, and to the panel its chip names.
     """
-    start = html.index(f'<li class="{state}">')
-    return html[start:html.index("</li>", start)]
+    start = html.index(f'<div class="death-state {state}">')
+    return html[start:html.index("</div>", start)]
 
 
 def test_an_availability_row_with_a_tooltip_names_the_panel_that_says_it() -> None:
@@ -1684,24 +1703,24 @@ def test_an_availability_row_with_a_tooltip_names_the_panel_that_says_it() -> No
         note="suggestive, not attributable",
     )
     card = a_card(availability=(
-        AvailabilityGroup(title="Defensives", rows=(
+        a_group(title="Defensives", rows=(
             AvailabilityRow(ability="Icebound Fortitude", state="ready", tooltip=tooltip),
         )),
     ))
     html = render(a_report(deaths=(card,)))
-    panel = panel_of(html, _li(html, "ready"))
+    panel = panel_of(html, _state_line(html, "ready"))
     assert "Base cooldown" in panel and "120 s" in panel
     assert "suggestive, not attributable" in panel
 
 
 def test_an_availability_row_with_no_tooltip_renders_no_tooltip_element() -> None:
     card = a_card(availability=(
-        AvailabilityGroup(title="Defensives", rows=(
+        a_group(title="Defensives", rows=(
             AvailabilityRow(ability="Icebound Fortitude", state="ready"),
         )),
     ))
     html = render(a_report(deaths=(card,)))
-    assert "data-tip=" not in _li(html, "ready")
+    assert "data-tip=" not in _state_line(html, "ready")
     assert 'class="tipc"' not in html
 
 
@@ -1716,12 +1735,12 @@ def test_a_tooltip_line_with_a_tier_renders_a_badge_beside_its_label() -> None:
                            tier=Badge(label="inferred", tint="badge-inferred")),),
     )
     card = a_card(availability=(
-        AvailabilityGroup(title="Defensives", rows=(
+        a_group(title="Defensives", rows=(
             AvailabilityRow(ability="Icebound Fortitude", state="ready", tooltip=tooltip),
         )),
     ))
     html = render(a_report(deaths=(card,)))
-    panel = panel_of(html, _li(html, "ready"))
+    panel = panel_of(html, _state_line(html, "ready"))
     assert '<span class="badge badge-inferred">inferred</span>' in panel
     assert '<a class="badge badge-inferred"' not in panel
 
@@ -1729,12 +1748,12 @@ def test_a_tooltip_line_with_a_tier_renders_a_badge_beside_its_label() -> None:
 def test_a_tooltip_line_with_no_tier_renders_no_badge() -> None:
     tooltip = Tooltip(lines=(TooltipLine(label="Presses", value="1"),))
     card = a_card(availability=(
-        AvailabilityGroup(title="Defensives", rows=(
+        a_group(title="Defensives", rows=(
             AvailabilityRow(ability="Icebound Fortitude", state="ready", tooltip=tooltip),
         )),
     ))
     html = render(a_report(deaths=(card,)))
-    assert "badge" not in panel_of(html, _li(html, "ready"))
+    assert "badge" not in panel_of(html, _state_line(html, "ready"))
 
 
 def test_a_panel_can_carry_a_heading_for_a_surface_that_is_not_its_own_label() -> None:
```

Change `tests/adapters/render/test_raid_html_invariants.py`:

```diff
diff --git a/tests/adapters/render/test_raid_html_invariants.py b/tests/adapters/render/test_raid_html_invariants.py
index d2ab0662..d49e7bb6 100644
--- a/tests/adapters/render/test_raid_html_invariants.py
+++ b/tests/adapters/render/test_raid_html_invariants.py
@@ -64,7 +64,14 @@ from wowperf.domain.comparison.raid_reference import (
 from wowperf.domain.comparison.sample import ParseMember, ParseSample
 from wowperf.domain.comparison.targets import TargetRow
 from wowperf.domain.encounter import LoadedEncounter
-from wowperf.domain.events import CastEvent, DamageTakenEvent, Death, EnemyCastRow
+from wowperf.domain.events import (
+    CastEvent,
+    DamageTakenEvent,
+    Death,
+    EnemyCastRow,
+    HealingEvent,
+    HealthSample,
+)
 from wowperf.domain.findings import Confidence, Finding, FindingFact
 from wowperf.domain.model import Player
 from wowperf.domain.phases import Phase, PhaseTransition
@@ -1671,9 +1678,74 @@ GOLDEN_ABILITIES_TAKEN = (
 )
 
 
+VENOM_LASH = 451290
+ICEBOUND_FORTITUDE = 48792
+VAMPIRIC_BLOOD = 55233
+
+GOLDEN_DEFENSIVES = Defensives(entries=((
+    "DeathKnight/Blood",
+    (
+        DefensiveAbility(ability_id=ICEBOUND_FORTITUDE, name="Icebound Fortitude",
+                         cooldown_seconds=180.0),
+        DefensiveAbility(ability_id=VAMPIRIC_BLOOD, name="Vampiric Blood", cooldown_seconds=90.0),
+    ),
+),))
+"""The one pressed in the run-up below, and one the fight never shows pressed."""
+
+
+def _run_up_hit(before_ms: int, ability: tuple[int, str], cost: int, absorbed: int = 0
+                ) -> DamageTakenEvent:
+    return DamageTakenEvent(
+        actor_id=2, ability_id=ability[0], ability_name=ability[1], amount=cost + absorbed,
+        health_damage=cost, absorbed=absorbed, timestamp_ms=DEATH_MS - before_ms,
+    )
+
+
+GOLDEN_RUN_UP_HITS = (
+    _run_up_hit(8_000, (VENOM_LASH, "Venom Lash"), 30_000),
+    _run_up_hit(7_000, (VENOM_LASH, "Venom Lash"), 4_000),
+    _run_up_hit(4_800, (VENOM_LASH, "Venom Lash"), 0, absorbed=9_000),
+    _run_up_hit(1_200, (VENOM_LASH, "Venom Lash"), 35_000),
+    _run_up_hit(0, (KILLING_BLOW_ID, "Ravenous Feast"), 40_000),
+)
+"""What the one death's card reads: every part a full card can draw has its cause here.
+
+One hit is too small for an icon and one was soaked whole. The killing blow
+stays small beside what the other raiders took of the same ability, so the
+outlier the page states elsewhere is still the Mage.
+"""
+
+
+def _run_up_heal(before_ms: int, source_id: int, ability: tuple[int, str], amount: int,
+                 absorbed: bool = False) -> HealingEvent:
+    return HealingEvent(
+        actor_id=2, source_id=source_id, ability_id=ability[0], ability_name=ability[1],
+        amount=amount, timestamp_ms=DEATH_MS - before_ms, absorbed=absorbed,
+    )
+
+
+GOLDEN_RUN_UP_HEALS = (
+    _run_up_heal(6_200, 3, (2061, "Flash Heal"), 6_000),
+    _run_up_heal(5_600, 2, (DEATH_STRIKE, "Death Strike"), 3_000),
+    _run_up_heal(5_400, 3, (139, "Renew"), 0),
+    _run_up_heal(4_800, 3, (17, "Power Word: Shield"), 9_000, absorbed=True),
+)
+
+GOLDEN_AURAS = (
+    PlayerAuras(actor_id=2, on_self=(
+        Aura(ability_id=ICEBOUND_FORTITUDE, name="Icebound Fortitude", total_uptime_ms=2_600,
+             uses=1, bands=(AuraBand(start_ms=DEATH_MS - 4_200, end_ms=DEATH_MS - 1_600),)),
+    )),
+)
+
+
 def a_compared_raid_fight() -> LoadedEncounter:
     """`a_raid_fight`'s fight with everything a real comparison reads attached.
 
+    And with a whole run-up before its one death, so that the page pins a death
+    card with every part it can have.
+
+
     The same roster, the same single death and the same killing blow, plus the
     streams the comparison modules join against: our own casts, this report's
     own rankings rows on both metrics, an enemy cast that landed, and the damage
@@ -1693,7 +1765,15 @@ def a_compared_raid_fight() -> LoadedEncounter:
         casts=(
             *_casts(1, ARCANE_BLAST, "Arcane Blast", 10, FIGHT_START_MS + 5_000),
             *_casts(2, DEATH_STRIKE, "Death Strike", 30, FIGHT_START_MS + 4_000),
+            CastEvent(actor_id=2, ability_id=ICEBOUND_FORTITUDE,
+                      ability_name="Icebound Fortitude", timestamp_ms=DEATH_MS - 4_200),
+        ),
+        healing=GOLDEN_RUN_UP_HEALS,
+        health_samples=(
+            HealthSample(actor_id=2, timestamp_ms=DEATH_MS - 9_000, hit_points=98_000,
+                         max_hit_points=100_000),
         ),
+        auras=GOLDEN_AURAS,
         deaths=(
             Death(
                 actor_id=2,
@@ -1733,6 +1813,7 @@ def a_compared_raid_fight() -> LoadedEncounter:
             # what makes it an uninterrupted cast rather than a stray hit.
             DamageTakenEvent(actor_id=2, ability_id=VOID_BOLT, ability_name="Void Bolt",
                              amount=98_000, timestamp_ms=FIGHT_START_MS + 61_600),
+            *GOLDEN_RUN_UP_HITS,
         ),
         standing=GOLDEN_STANDING,
         boss_standing=GOLDEN_BOSS_STANDING,
@@ -1817,7 +1898,7 @@ def a_golden_raid_report() -> RaidReport:
         GOLDEN_ROSTER[0],
         COMPARED,
         FETCHED,
-        NO_DEFENSIVES,
+        GOLDEN_DEFENSIVES,
         NO_CONSUMABLES,
         load_roles(),
         reference_records=GOLDEN_REFERENCES,
@@ -1954,10 +2035,11 @@ one is recognisable as quoting one.
 def a_phased_raid_fight() -> LoadedEncounter:
     """The golden fight with phases on its encounter and nothing else changed.
 
-    Its Ravenous Feast hits all fall before the second transition and its Void
-    Bolt after, so `dominant_phase_by_ability` has a real choice to make and the
-    comparison that names the killing blow picks up a phase label beside its
-    reference rate -- the pair of facts this rule exists to keep apart.
+    Its Ravenous Feast hits fall before the second transition, all but the
+    killing blow, and its Void Bolt after, so `dominant_phase_by_ability` has a
+    real choice to make and the comparison that names the killing blow picks up
+    a phase label beside its reference rate -- the pair of facts this rule
+    exists to keep apart.
     """
     fight = a_compared_raid_fight()
     return fight.model_copy(
@@ -2291,7 +2373,7 @@ def test_a_defensive_that_lapsed_says_so_on_the_card() -> None:
     )
 
     assert "over by then" in html
-    assert '<li class="faded">' in html
+    assert '<div class="death-state faded">' in html
 
 
 def test_a_defensive_still_covering_says_that_instead() -> None:
@@ -2303,9 +2385,10 @@ def test_a_defensive_still_covering_says_that_instead() -> None:
         blow_at_ms=4985,
     )
 
-    assert '<span class="avail-detail">3.0 s before death, still up</span>' in html
+    assert '<div class="death-state held">' in html
+    assert '<span class="state-word">Pressed, still up</span>' in html
+    assert '<span class="chip-detail">3.0 s before death</span>' in html
     assert "over by then" not in html
-    assert '<li class="held">' in html
 
 
 def test_a_death_whose_killing_blow_was_never_fetched_claims_neither() -> None:
@@ -2318,11 +2401,12 @@ def test_a_death_whose_killing_blow_was_never_fetched_claims_neither() -> None:
         blow_at_ms=None,
     )
 
-    assert '<span class="avail-detail">3.0 s before death</span>' in html
+    assert '<span class="chip-detail">3.0 s before death</span>' in html
     assert "over by then" not in html
-    assert '<li class="faded">' not in html
-    assert '<li class="held">' not in html
-    assert '<li class="pressed">' in html
+    assert '<div class="death-state faded">' not in html
+    assert '<div class="death-state held">' not in html
+    assert '<div class="death-state pressed">' in html
+    assert '<span class="state-word">Pressed</span>' in html
 
 
 def test_a_lost_wipe_states_the_deaths_it_did_not_card() -> None:
```

Change `tests/adapters/render/test_unjudged_row_html.py`:

```diff
diff --git a/tests/adapters/render/test_unjudged_row_html.py b/tests/adapters/render/test_unjudged_row_html.py
index f96fb5c7..2f6e6cef 100644
--- a/tests/adapters/render/test_unjudged_row_html.py
+++ b/tests/adapters/render/test_unjudged_row_html.py
@@ -15,8 +15,10 @@ def test_an_unjudged_row_is_drawn_with_its_state_and_its_sentence() -> None:
         update={"casts": owns_icebound(70_000)}
     )
     card = build_deaths(loaded, BLOOD, NO_CONSUMABLES)[0]
-    [row] = card.availability[0].rows
+    [line] = card.availability[0].lines
+    [row] = line.rows
     deaths = _panel(mplus_html(card), "tab-deaths")
-    assert '<li class="unjudged">' in deaths
-    assert str(escape(row.detail)) in deaths
+    assert '<div class="death-state unjudged">' in deaths
+    assert f'<span class="state-word">{line.label}</span>' in deaths
+    assert f'<span class="chip-detail">{escape(row.detail)}</span>' in deaths
     assert ">None<" not in deaths
```

Change `tests/adapters/render/tooltips.py`:

```diff
diff --git a/tests/adapters/render/tooltips.py b/tests/adapters/render/tooltips.py
index 325c6dbb..94eaa353 100644
--- a/tests/adapters/render/tooltips.py
+++ b/tests/adapters/render/tooltips.py
@@ -4,11 +4,20 @@
 import re
 
 
+def panels_named_by(html: str, names: str) -> list[str]:
+    """Each panel of a host's `data-tip`, in its order, as the foot of `html` writes it."""
+    panels = []
+    for name in names.split(" "):
+        opening = f'<div class="tipc" id="{name}" role="tooltip" hidden>'
+        assert html.count(opening) == 1, opening
+        start = html.index(opening)
+        panels.append(html[start:html.index("</div>", start)])
+    return panels
+
+
 def panel_of(html: str, host: str) -> str:
     """The panel that the one host inside `host` names, as the foot of `html` writes it."""
-    names = re.findall(r'data-tip="([^"]+)"', host)
-    assert len(names) == 1, names
-    opening = f'<div class="tipc" id="{names[0]}" role="tooltip" hidden>'
-    assert html.count(opening) == 1, opening
-    start = html.index(opening)
-    return html[start:html.index("</div>", start)]
+    hosts = re.findall(r'data-tip="([^"]+)"', host)
+    assert len(hosts) == 1, hosts
+    (panel,) = panels_named_by(html, hosts[0])
+    return panel
```

Create `tests/domain/report/test_death_drawing.py`:

```python
# ABOUTME: What a death card's curve and chips are drawn from: the shaded end, the icons over the
# ABOUTME: heavy hits, the bars of what covered, the points one can hover, and the chips by state.

import pytest

from tests.domain.report.test_build_frame import FETCHED, NO_CONSUMABLES, NO_DEFENSIVES
from tests.domain.report.test_death_events import COVERED, a_card, heal, press
from tests.domain.report.test_death_judgement import (
    ACID,
    BITE,
    DIES_AT,
    ROAR,
    VENOM,
    a_run_of,
    died,
    hit,
    reading,
)
from tests.domain.report.test_night_build import a_night
from wowperf.domain.analysis.recap import (
    COOLDOWN,
    FADED,
    HELD,
    PRESSED,
    READY,
    UNJUDGED,
    UNSEEN,
    AbilityState,
)
from wowperf.domain.auras import Aura, AuraBand, PlayerAuras
from wowperf.domain.events import DamageTakenEvent
from wowperf.domain.report.deaths import _group, build_deaths
from wowperf.domain.report.health_curve import (
    COVER_LEGEND,
    MARK_LEGEND,
    MARK_LIFT,
    MARK_SIZE,
    MOMENT_LEGEND,
    MOMENT_WIDTH,
    PLOT_BOTTOM,
    PLOT_TOP,
    PLOT_X0,
    PLOT_X1,
    curve_x,
)
from wowperf.domain.report.model import AvailabilityGroup, CurveMark, HealthCurve
from wowperf.domain.report.night_build import build_night_report
from wowperf.domain.season import Roles


def curve_of(*hits: DamageTakenEvent) -> HealthCurve:
    curve = a_card(hits=hits).health_curve
    assert curve is not None
    return curve


def top_of(percent: float) -> float:
    """Where an unlifted icon's top edge sits over a life of that many percent."""
    return round(PLOT_BOTTOM - (PLOT_BOTTOM - PLOT_TOP) * percent / 100 - MARK_SIZE - 2, 1)


# The shaded zone of the last of the life.


def test_the_zone_runs_from_where_the_speed_starts_to_the_death() -> None:
    zone = curve_of(hit(55_000, 10_000), hit(58_800, 40_000), hit(DIES_AT, 30_000)).zone

    assert zone is not None
    assert zone.x == curve_x(58_800, died())
    assert round(zone.x + zone.width, 1) == PLOT_X1
    assert zone.legend == "The shaded band is the last of the life: 2 hits in 1.2 s."


def test_a_zone_that_starts_before_the_card_is_cut_at_its_left_edge() -> None:
    zone = curve_of(hit(45_000, 50_000), hit(55_000, 1_000), hit(DIES_AT, 30_000)).zone

    assert zone is not None
    assert (zone.x, zone.width) == (PLOT_X0, round(PLOT_X1 - PLOT_X0, 1))


def test_a_death_with_no_speed_has_no_zone() -> None:
    assert curve_of(hit(55_000, 10_000), hit(DIES_AT, 90_000)).zone is None


def test_a_life_that_went_in_no_time_the_card_can_write_has_no_zone() -> None:
    # Two hits forty milliseconds before the death: a band of two units would be
    # named by the legend and seen by nobody.
    card = a_card(hits=(hit(55_000, 1_000), hit(59_960, 40_000), hit(59_960, 40_000)))

    assert card.speed == "2 hits at the same instant"
    assert card.health_curve is not None
    assert card.health_curve.zone is None


# The icons over the hits that took a fair share of a life.


def test_a_hit_that_took_a_fair_share_of_a_life_is_marked_above_the_life_it_found() -> None:
    curve = curve_of(hit(52_000, 7_999, BITE), hit(54_000, 8_000, ACID), hit(56_000, 20_000, ROAR))

    assert curve.marks == (
        CurveMark(x=round(curve_x(54_000, died()) - MARK_SIZE / 2, 1), y=top_of(92),
                  ability_id=ACID),
        CurveMark(x=round(curve_x(56_000, died()) - MARK_SIZE / 2, 1), y=top_of(84),
                  ability_id=ROAR),
    )
    assert curve.mark_size == MARK_SIZE
    assert curve.mark_legend == MARK_LEGEND == (
        "An icon marks a hit that took 8% of a life or more."
    )


def test_what_a_shield_took_of_a_hit_does_not_earn_it_an_icon() -> None:
    curve = curve_of(hit(54_000, 5_000, absorbed=50_000))

    assert (curve.marks, curve.mark_legend) == ((), "")


def test_a_hit_the_log_names_no_ability_for_has_no_icon_to_draw() -> None:
    assert curve_of(hit(54_000, 20_000, 0)).marks == ()


def test_a_hit_before_the_first_known_life_has_no_height_to_sit_at() -> None:
    card = a_card(hits=(hit(52_000, 20_000), hit(57_000, 20_000)), readings=(reading(55_000),))

    assert card.health_curve is not None
    assert [mark.x for mark in card.health_curve.marks] == [
        round(curve_x(57_000, died()) - MARK_SIZE / 2, 1)
    ]


def test_the_later_of_two_icons_too_near_is_lifted_and_never_more_than_three_times() -> None:
    curve = curve_of(*(hit(55_000 + 100 * at, 10_000) for at in range(6)), hit(58_000, 10_000))

    lifts = [
        round((top_of(100 - 10 * at) - mark.y) / MARK_LIFT) for at, mark in enumerate(curve.marks)
    ]
    assert lifts == [0, 1, 2, 3, 3, 3, 0]


def test_two_icons_a_whole_icon_apart_are_both_left_down() -> None:
    apart_ms = int(MARK_SIZE / (PLOT_X1 - PLOT_X0) * 10_000) + 5
    curve = curve_of(hit(55_000, 10_000, ROAR), hit(55_000 + apart_ms, 10_000, ACID))

    assert [mark.y for mark in curve.marks] == [top_of(100), top_of(90)]


# The bars of the windows a press covered.


def test_a_press_leaves_a_bar_over_its_window_under_the_plot() -> None:
    card = a_card(hits=(hit(55_000, 10_000),), casts=(press(57_000),), auras=(COVERED,))

    curve = card.health_curve
    assert curve is not None
    (bar,) = curve.covers
    row = next(row for row in card.timeline if row.kind == "cast")
    assert (bar.x, bar.width, bar.hover) == (row.cover_x, row.cover_width, "Icebound Fortitude")
    assert PLOT_BOTTOM < curve.cover_y < curve.cover_y + curve.cover_height < curve.tick_label_y
    assert curve.cover_legend == COVER_LEGEND


def test_two_presses_of_one_window_are_one_bar_and_no_press_is_none() -> None:
    twice = a_card(casts=(press(57_000), press(57_500)), auras=(COVERED,)).health_curve
    none = curve_of(hit(55_000, 10_000))

    assert twice is not None
    assert len(twice.covers) == 1
    assert (none.covers, none.cover_legend) == ((), "")


def test_two_windows_are_two_bars() -> None:
    other = PlayerAuras(actor_id=1, on_self=(
        *COVERED.on_self,
        Aura(ability_id=2, name="Vampiric Blood", total_uptime_ms=1_000, uses=1,
             bands=(AuraBand(start_ms=52_000, end_ms=53_000),)),
    ))
    second = press(52_000, "Vampiric Blood").model_copy(update={"ability_id": 2})
    curve = a_card(casts=(second, press(57_000)), auras=(other,)).health_curve

    assert curve is not None
    assert [bar.hover for bar in curve.covers] == ["Vampiric Blood", "Icebound Fortitude"]


# The points one can hover and click.


def test_every_listed_row_belongs_to_one_point_at_its_moment() -> None:
    card = a_card(
        heal(53_000, 1_000), heal(54_000, 1_000), heal(55_000, 0),
        hits=(hit(52_000, 60_000), hit(DIES_AT, 40_000)),
    )

    curve = card.health_curve
    assert curve is not None
    assert [moment.label for moment in curve.moments] == [
        "8.0 s before the death", "6.0 s before the death", "0.0 s before the death",
    ]
    assert [row for moment in curve.moments for row in moment.rows] == list(card.timeline)
    assert [moment.x + curve.moment_width / 2 for moment in curve.moments] == [
        pytest.approx(curve_x(at_ms, died()), abs=0.06) for at_ms in (52_000, 54_000, DIES_AT)
    ]
    assert curve.moment_width == MOMENT_WIDTH
    assert curve.moment_legend == MOMENT_LEGEND


def test_rows_of_one_instant_share_a_point_in_row_order() -> None:
    curve = curve_of(hit(55_010, 5_000, VENOM), hit(55_010, 6_000, ACID), hit(55_020, 7_000, BITE))

    (moment,) = curve.moments
    assert [row.ability_id for row in moment.rows] == [VENOM, ACID, BITE]


def test_two_points_never_cover_each_other_whole() -> None:
    # A hundredth of a second apart and written a tenth apart: placed at their
    # own milliseconds the first would be out of the pointer's reach.
    curve = curve_of(hit(55_845, 5_000), hit(55_855, 5_000))

    first, second = curve.moments
    assert second.x - first.x == pytest.approx((PLOT_X1 - PLOT_X0) / 100, abs=0.11)


def test_a_card_with_no_curve_has_no_point() -> None:
    assert a_card(hits=(hit(55_000, 1_000),), readings=()).health_curve is None


# The chips of the defensives, by state.

SOMEONE = 2


def a_group(*states: AbilityState, setting: str = "run") -> AvailabilityGroup:
    return _group("Defensives", states, {SOMEONE: "Emberkin"}, "", {}, setting=setting)


def a_state(state: str, seconds: float | None = None, name: str = "Barkskin") -> AbilityState:
    return AbilityState(name=name, state=state, seconds=seconds)


EACH_STATE = (
    a_state(COOLDOWN, 37.0), a_state(PRESSED, 4.2), a_state(UNJUDGED), a_state(FADED, 6.0),
    a_state(UNSEEN), a_state(HELD, 3.0), a_state(READY),
)


def test_the_chips_come_by_state_what_could_still_be_pressed_first() -> None:
    lines = a_group(*EACH_STATE).lines

    assert [(line.state, line.label, [row.detail for row in line.rows]) for line in lines] == [
        ("ready", "Ready", [""]),
        ("unseen", "Not seen this run", [""]),
        ("held", "Pressed, still up", ["3.0 s before death"]),
        ("faded", "Pressed, over by then", ["6.0 s before death"]),
        ("pressed", "Pressed", ["4.2 s before death"]),
        ("cooldown", "On cooldown", ["at most 37 s left"]),
        ("unjudged", "Not judged", ["its base cooldown reaches before the run's first second"]),
    ]


def test_a_fight_s_chips_say_fight() -> None:
    lines = a_group(a_state(UNSEEN), a_state(UNJUDGED), setting="fight").lines

    assert lines[0].label == "Not seen this fight"
    assert lines[1].rows[0].detail == "its base cooldown reaches before the fight's first second"


def test_the_tools_of_one_state_share_its_line_in_the_group_s_own_order() -> None:
    owned = AbilityState(name="Ironbark", state=READY, owner_id=SOMEONE, seconds=3.0)
    (line,) = a_group(a_state(READY), owned).lines

    assert [(row.ability, row.owner, row.detail) for row in line.rows] == [
        ("Barkskin", "", ""), ("Ironbark", "Emberkin", "for at least 3.0 s"),
    ]


def test_the_rows_of_a_group_keep_their_whole_sentences() -> None:
    assert [row.detail for row in a_group(*EACH_STATE).rows] == [
        "at most 37 s left", "4.2 s before death",
        "not judged, its base cooldown reaches before the run's first second",
        "6.0 s before death, over by then", "not seen this run", "3.0 s before death, still up",
        "ready",
    ]


def test_an_empty_group_has_no_line() -> None:
    assert a_group().lines == ()


def test_a_group_says_which_heading_it_opens_on_the_card() -> None:
    own, consumables, externals = a_card().availability

    assert (own.heading, consumables.heading, externals.heading) == (
        "Their defensives", "", "What the others could give",
    )


# What the table of hits says over how long it counts, and which card is trimmed.


def test_the_table_of_hits_says_over_how_long_it_counts() -> None:
    hits = (hit(57_000, 30_000), hit(59_000, 40_000, ACID))
    alone = build_deaths(a_run_of(*hits), NO_DEFENSIVES, NO_CONSUMABLES)[0].what_hit
    again = build_deaths(
        a_run_of(*hits, deaths=(died(55_000), died())), NO_DEFENSIVES, NO_CONSUMABLES
    )[1].what_hit

    assert alone is not None and again is not None
    assert alone.taken_heading == "Life taken in 10 s"
    assert again.taken_heading == "Life taken since the previous death"


@pytest.mark.parametrize("trimmed", [False, True])
def test_a_card_says_whether_it_is_trimmed(trimmed: bool) -> None:
    assert a_card(trimmed=trimmed).is_trimmed is trimmed


@pytest.mark.parametrize(
    ("deep", "death_cards", "full"),
    [(frozenset(), True, False), (frozenset({11}), True, True), (frozenset(), False, False),
     (frozenset({99}), True, False)],
)
def test_a_night_says_whether_it_draws_a_full_card(
    deep: frozenset[int], death_cards: bool, full: bool
) -> None:
    report = build_night_report(
        a_night(bosses=(2, 1)), {}, FETCHED, NO_DEFENSIVES, NO_CONSUMABLES, Roles(),
        deep_fights=deep, death_cards=death_cards, findings_by_boss={},
    )

    assert report.draws_full_cards is full
```

Change `tests/domain/report/test_death_judgement.py`:

```diff
diff --git a/tests/domain/report/test_death_judgement.py b/tests/domain/report/test_death_judgement.py
index 9eb39ab0..a9dd99c9 100644
--- a/tests/domain/report/test_death_judgement.py
+++ b/tests/domain/report/test_death_judgement.py
@@ -325,7 +325,15 @@ def test_the_events_and_the_curve_are_not_cut_at_the_previous_death() -> None:
 
     assert cut.sentence != whole.sentence
     assert [row.seconds_before for row in cut.timeline] == ["8.0 s", "0.0 s"]
-    assert cut.health_curve == whole.health_curve
+    assert cut.health_curve is not None and whole.health_curve is not None
+    # The shaded end is the speed's, which no hit before the previous death counts in.
+    assert cut.health_curve.zone is None and whole.health_curve.zone is not None
+    # A point holds its rows, whose ids are their own card's.
+    assert [point.label for point in cut.health_curve.moments] == [
+        point.label for point in whole.health_curve.moments
+    ]
+    own = {"zone": None, "moments": ()}
+    assert cut.health_curve.model_copy(update=own) == whole.health_curve.model_copy(update=own)
 
 
 def class_methods(methods: tuple[str, ...]) -> list[str]:
```

Change `tests/lab/test_cards.py`:

```diff
diff --git a/tests/lab/test_cards.py b/tests/lab/test_cards.py
index 61301615..64a2447b 100644
--- a/tests/lab/test_cards.py
+++ b/tests/lab/test_cards.py
@@ -8,11 +8,10 @@ import pytest
 
 from tests.lab.card_nights import LIFE, external, hit
 from tests.lab.test_night_model import death_facts, night_rows, pooled, pull_facts, tool
-from wowperf.domain.analysis.what_hit import LISTED_PERCENT
+from wowperf.domain.analysis.what_hit import LISTED_PERCENT, MARKED_PERCENT
 from wowperf.lab.card_rows import CardRows, HealedFacts, HitFacts
 from wowperf.lab.cards import (
     ICON_LIFT_PX,
-    MARKED_PERCENT,
     Card,
     Choice,
     CurveMark,
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/adapters/render/test_death_card_html.py tests/adapters/render/test_html.py tests/adapters/render/test_html_invariants.py tests/adapters/render/test_html_sections.py tests/adapters/render/test_raid_html_invariants.py tests/adapters/render/test_unjudged_row_html.py tests/domain/report/test_death_drawing.py tests/domain/report/test_death_judgement.py tests/lab/test_cards.py <pinned> -q`
Expected: 10 errors at collection: the tests import names the code does not have yet.

- [ ] **Step 3: Draw the card**

Change `src/wowperf/adapters/render/_deaths.html.j2`:

```diff
diff --git a/src/wowperf/adapters/render/_deaths.html.j2 b/src/wowperf/adapters/render/_deaths.html.j2
index e896e1b3..64068095 100644
--- a/src/wowperf/adapters/render/_deaths.html.j2
+++ b/src/wowperf/adapters/render/_deaths.html.j2
@@ -1,10 +1,16 @@
-{# ABOUTME: The Deaths panel: a health curve and a recap per death, the death costs below. #}
-{# ABOUTME: A recap says what was pressed and what was ready, never what should have been. #}
+{# ABOUTME: The Deaths panel: one card per death, in full or trimmed, the death costs below. #}
+{# ABOUTME: A card says what was pressed and what was ready, never what should have been. #}
 {% from "_macros.html.j2" import ability, ledger_row with context %}
+{# What tells the reader the drawing's parts apart is short and stays with it; how
+   a dot and the line are read comes after the pinned box, which must leave the
+   rows room to scroll under it. #}
 {% macro health_curve(curve, rows) %}
 <div class="hp-pinned">
-<svg class="hp-curve" width="100%" viewBox="0 0 {{ curve.width }} {{ curve.height }}">
-  <title>Health through the seconds before the death</title>
+<svg class="hp-curve" width="100%" viewBox="0 0 {{ curve.width }} {{ curve.height }}"
+     role="group" aria-label="Health through the seconds before the death">
+  {% if curve.zone %}
+  <rect class="hp-zone" x="{{ curve.zone.x }}" y="{{ curve.plot_y0 }}" width="{{ curve.zone.width }}" height="{{ curve.plot_height }}"></rect>
+  {% endif %}
   {% for guide in curve.guides %}
   <line class="hp-guide" x1="{{ curve.plot_x0 }}" y1="{{ guide.y }}"
         x2="{{ curve.plot_x1 }}" y2="{{ guide.y }}"></line>
@@ -20,6 +26,9 @@
         width="{{ row.cover_width }}" height="{{ curve.plot_height }}"></rect>
   {% endif %}
   {% endfor %}
+  {% for cover in curve.covers %}
+  <rect class="hp-bar-under" x="{{ cover.x }}" y="{{ curve.cover_y }}" width="{{ cover.width }}" height="{{ curve.cover_height }}"><title>{{ cover.hover }}</title></rect>
+  {% endfor %}
   <polyline class="hp-line" points="
     {%- for point in curve.points %}
     {{ point.x }},{{ point.y }}
@@ -36,7 +45,35 @@
         x2="{{ row.marker_x }}" y2="{{ curve.plot_y1 }}"></line>
   {% endif %}
   {% endfor %}
+  {% for mark in curve.marks %}
+  {% if mark.ability_id in icons_by_id %}
+  <use class="hp-icon" href="#icon-{{ mark.ability_id }}" x="{{ mark.x }}" y="{{ mark.y }}" width="{{ curve.mark_size }}" height="{{ curve.mark_size }}"></use>
+  {% endif %}
+  {% endfor %}
+  {% for moment in curve.moments %}
+  <a class="hp-at" href="#{{ scope }}{{ moment.rows[0].marker_id }}"
+     {%- if panels.ids_of(moment.rows) %} data-tip="{{ panels.ids_of(moment.rows) }}"{% endif %}
+
+     aria-label="{{ moment.label }}"><rect x="{{ moment.x }}" y="{{ curve.plot_y0 }}" width="{{ curve.moment_width }}" height="{{ curve.plot_height }}"></rect></a>
+  {% endfor %}
 </svg>
+{% if curve.zone or curve.moments %}
+<p class="hp-keys">
+  {% if curve.zone %}
+  <span><span class="sw"></span>{{ curve.zone.legend }}</span>
+  {% endif %}
+  {% if curve.marks | selectattr("ability_id", "in", icons_by_id) | list %}
+  <span>{{ curve.mark_legend }}</span>
+  {% endif %}
+  {% if curve.cover_legend %}
+  <span>{{ curve.cover_legend }}</span>
+  {% endif %}
+  {% if curve.moment_legend %}
+  <span>{{ curve.moment_legend }}</span>
+  {% endif %}
+</p>
+{% endif %}
+</div>
 {% if curve.reading_legend %}
 <p class="legend">{{ curve.reading_legend }}
   {%- if curve.reading_badge %} <a class="badge {{ curve.reading_badge.tint }}"
@@ -45,6 +82,150 @@
 <p class="legend">{{ curve.line_legend }}
   {%- if curve.line_badge %} <a class="badge {{ curve.line_badge.tint }}"
      href="#{{ scope }}provenance">{{ curve.line_badge.label }}</a>{% endif %}</p>
+{% endmacro %}
+{# A badge beside what it qualifies, linking to the legend that explains its word. #}
+{% macro badge_link(badge) %}
+{% if badge %} <a class="badge {{ badge.tint }}" href="#{{ scope }}provenance">{{ badge.label }}</a>{% endif %}
+{%- endmacro %}
+{# The other healers' side of a death, the same on a full card and on a trimmed one. #}
+{% macro healers_group(healers) %}
+      <div class="avail healers">
+        <p class="avail-title">{{ healers.title }}
+          {%- if healers.badge %} <a class="badge {{ healers.badge.tint }}"
+             href="#{{ scope }}provenance">{{ healers.badge.label }}</a>{% endif %}</p>
+        {% for line in healers.lines %}
+        <p class="healer-line"><span class="owner">{{ line.holder }}</span>: {{ line.summary }}</p>
+        {% if line.cooldowns %}
+        <ul>
+          {% for row in line.cooldowns %}
+          <li class="{{ row.state }}">
+            <span class="avail-name">{{ ability(row.ability_id, row.ability, row.tooltip) }}</span>
+            <span class="avail-detail">{{ row.detail }}</span>
+          </li>
+          {% endfor %}
+        </ul>
+        {% endif %}
+        {% if line.note %}
+        <p class="nests">{{ line.note }}</p>
+        {% endif %}
+        {% endfor %}
+        {% if healers.note %}
+        <p class="nests">
+          {%- if healers.cooldown_badge %}<a class="badge {{ healers.cooldown_badge.tint }}"
+             href="#{{ scope }}provenance">{{ healers.cooldown_badge.label }}</a> {% endif -%}
+          {{ healers.note }}</p>
+        {% endif %}
+      </div>
+{% endmacro %}
+{% macro what_hit(table) %}
+<h4>What hit{{ badge_link(table.badge) }}</h4>
+<table>
+  <thead><tr><th>Ability</th><th class="num">Hits</th><th class="num">Largest</th><th>{{ table.taken_heading }}</th>{% if table.has_last %}<th class="num">Of which at the end</th>{% endif %}</tr></thead>
+  <tbody>
+  {% for row in table.rows %}
+  <tr>
+    <td>{{ ability(row.ability_id, row.ability) }}</td>
+    <td class="num">{{ row.hits }}</td>
+    <td class="num">{{ row.largest }}</td>
+    <td><span class="taken-bar"><span style="width: {{ row.width }}%"></span></span>{{ row.taken }}</td>
+    {% if table.has_last %}
+    <td class="num">{{ row.last }}</td>
+    {% endif %}
+  </tr>
+  {% endfor %}
+  </tbody>
+</table>
+{% if table.small_note %}
+<p class="nests">{{ table.small_note }}</p>
+{% endif %}
+{% endmacro %}
+{% macro events(death) %}
+<h4>Events</h4>
+{% if death.timeline %}
+<details class="events">
+<summary>{{ death.timeline_summary }}</summary>
+<table class="timeline">
+  <thead><tr><th>Before</th><th>Event</th><th>Life</th><th>Detail</th><th>Health after{{ badge_link(death.health_badge) }}</th></tr></thead>
+  <tbody>
+  {% for row in death.timeline %}
+  <tr class="{{ row.kind }}"{% if row.marker_id %} id="{{ scope }}{{ row.marker_id }}" tabindex="0"{% endif %}>
+    <td>{{ row.seconds_before }}</td>
+    <td>{{ ability(row.ability_id, row.ability, row.tooltip, row.heading) }}</td>
+    <td>{{ row.share }}</td>
+    <td>{{ row.detail }}</td>
+    <td class="hp">
+      {%- if row.health_percent is not none %}<span class="hp-bar" style="width: {{ row.health_percent }}%"></span>{% endif -%}
+      {{ row.health }}</td>
+  </tr>
+  {% endfor %}
+  </tbody>
+</table>
+</details>
+{% elif death.timeline_note %}
+<p class="sub">{{ death.timeline_note }}</p>
+{% endif %}
+{% if death.timeline_unlisted %}
+<p class="nests">{{ death.timeline_unlisted }}</p>
+{% endif %}
+{% if death.health_note %}
+<p class="nests">{{ death.health_note }}</p>
+{% endif %}
+{% if death.came_back %}
+<p class="detail">{{ death.came_back }}{{ badge_link(death.came_back_badge) }}</p>
+{% endif %}
+{% endmacro %}
+{% macro chips(group) %}
+{% if group.heading %}
+<h4>{{ group.heading }}{{ badge_link(group.badge) }}</h4>
+{% else %}
+<h5>{{ group.title }}{{ badge_link(group.badge) }}</h5>
+{% endif %}
+{% for line in group.lines %}
+<div class="death-state {{ line.state }}">
+  <span class="state-word">{{ line.label }}</span>
+  <span>
+    {% for row in line.rows %}
+    <span class="ch">{{ ability(row.ability_id, row.ability, row.tooltip) }}
+      {%- if row.owner %} <span class="owner">{{ row.owner }}</span>{% endif %}
+      {%- if row.detail %} <span class="chip-detail">{{ row.detail }}</span>{% endif %}</span>
+    {% endfor %}
+  </span>
+</div>
+{% endfor %}
+{% if group.note %}
+<p class="nests">{{ group.note }}</p>
+{% endif %}
+{% endmacro %}
+{% macro full_card(death) %}
+<div class="card death-card"{% if death.slug %} id="{{ scope }}{{ death.slug }}"{% endif %}>
+<p class="death-crumb">{{ death.when }}
+  {%- if death.class_label %} &middot; <span class="death-kind"><span class="swatch k-{{ death.death_class }}"></span>{{ death.class_label }}</span>{% endif %}
+  {%- if death.speed %} &middot; {{ death.speed }}{% endif %}
+  {{- badge_link(death.class_badge) }}</p>
+<h3>{{ death.player }} <small>{{ death.class_name }}</small> died to {{ ability(death.killing_blow_id, death.killing_blow) }}</h3>
+{% if death.sentence %}
+<p class="detail">{{ death.sentence }}{{ badge_link(death.sentence_badge) }}</p>
+{% endif %}
+{% if death.health_curve %}
+<h4>Health</h4>
+{{ health_curve(death.health_curve, death.timeline) }}
+{% endif %}
+<div class="death-grid">
+<div>
+{% if death.what_hit %}
+{{ what_hit(death.what_hit) }}
+{% endif %}
+{{ events(death) }}
+</div>
+<div>
+{% for group in death.availability %}
+{{ chips(group) }}
+{% endfor %}
+{% if death.healers %}
+{{ healers_group(death.healers) }}
+{% endif %}
+</div>
+</div>
 </div>
 {% endmacro %}
 <section class="panel" data-tab-panel="{{ scope }}main" id="{{ scope }}tab-deaths">
@@ -58,50 +239,18 @@
 {% endif %}
 {% endif %}
 {% for death in report.deaths %}
+{% if death.is_trimmed %}
 <div class="card">
   <div class="row-head">
     <h3>{{ ability(death.killing_blow_id, death.killing_blow) }} — {{ death.player }}</h3>
     <span class="death-when">{{ death.when }}</span>
   </div>
   <p class="detail">{{ death.class_name }}</p>
-  {% if death.health_curve %}
-  {{ health_curve(death.health_curve, death.timeline) }}
-  {% endif %}
   <div class="recap">
     <div class="recap-timeline">
-      {% if death.timeline %}
-      <details class="events">
-      <summary>{{ death.timeline_summary }}</summary>
-      <table class="timeline">
-        <thead><tr><th>Before</th><th>Event</th><th>Life</th><th>Detail</th><th>Health</th></tr></thead>
-        <tbody>
-        {% for row in death.timeline %}
-        <tr class="{{ row.kind }}"{% if row.marker_id %} id="{{ scope }}{{ row.marker_id }}" tabindex="0"{% endif %}>
-          <td>{{ row.seconds_before }}</td>
-          <td>{{ ability(row.ability_id, row.ability, row.tooltip, row.heading) }}</td>
-          <td>{{ row.share }}</td>
-          <td>{{ row.detail }}</td>
-          <td class="hp">
-            {%- if row.health_percent is not none %}<span class="hp-bar" style="width: {{ row.health_percent }}%"></span>{% endif -%}
-            {{ row.health }}</td>
-        </tr>
-        {% endfor %}
-        </tbody>
-      </table>
-      {% if death.health_badge %}
-      <p class="nests">Health after each event
-        <a class="badge {{ death.health_badge.tint }}" href="#{{ scope }}provenance">{{ death.health_badge.label }}</a></p>
-      {% endif %}
-      </details>
-      {% elif death.timeline_note %}
+      {% if death.timeline_note %}
       <p class="sub">{{ death.timeline_note }}</p>
       {% endif %}
-      {% if death.timeline_unlisted %}
-      <p class="nests">{{ death.timeline_unlisted }}</p>
-      {% endif %}
-      {% if death.health_note %}
-      <p class="nests">{{ death.health_note }}</p>
-      {% endif %}
       {% if death.came_back %}
       <p class="detail">{{ death.came_back }}
         {%- if death.came_back_badge %} <a class="badge {{ death.came_back_badge.tint }}"
@@ -131,37 +280,14 @@
       </div>
       {% endfor %}
       {% if death.healers %}
-      <div class="avail healers">
-        <p class="avail-title">{{ death.healers.title }}
-          {%- if death.healers.badge %} <a class="badge {{ death.healers.badge.tint }}"
-             href="#{{ scope }}provenance">{{ death.healers.badge.label }}</a>{% endif %}</p>
-        {% for line in death.healers.lines %}
-        <p class="healer-line"><span class="owner">{{ line.holder }}</span>: {{ line.summary }}</p>
-        {% if line.cooldowns %}
-        <ul>
-          {% for row in line.cooldowns %}
-          <li class="{{ row.state }}">
-            <span class="avail-name">{{ ability(row.ability_id, row.ability, row.tooltip) }}</span>
-            <span class="avail-detail">{{ row.detail }}</span>
-          </li>
-          {% endfor %}
-        </ul>
-        {% endif %}
-        {% if line.note %}
-        <p class="nests">{{ line.note }}</p>
-        {% endif %}
-        {% endfor %}
-        {% if death.healers.note %}
-        <p class="nests">
-          {%- if death.healers.cooldown_badge %}<a class="badge {{ death.healers.cooldown_badge.tint }}"
-             href="#{{ scope }}provenance">{{ death.healers.cooldown_badge.label }}</a> {% endif -%}
-          {{ death.healers.note }}</p>
-        {% endif %}
-      </div>
+{{- healers_group(death.healers) -}}
       {% endif %}
     </div>
   </div>
 </div>
+{% else %}
+{{ full_card(death) }}
+{% endif %}
 {% endfor %}
 {% if report.deaths_folded %}
 <p class="sub">{{ report.deaths_folded }}</p>
```

Create `src/wowperf/adapters/render/deaths.css.j2`:

```css
{# ABOUTME: The rules a full death card is drawn with, on every page that draws one. #}
{# ABOUTME: A night whose cards are all trimmed leaves them out: that page is held to a byte budget. #}
/* One hue per class of death, the lab's own, so that a class reads alike on
   every page. The class names the hue; what draws it says where it goes. */
.k-scripted { --kind: var(--k7); }
.k-one_shot { --kind: var(--k2); }
.k-under_one { --kind: var(--k1); }
.k-one_to_three { --kind: var(--k5); }
.k-over_three { --kind: var(--k3); }
.k-unjudged { --kind: var(--ink2); }
.death-crumb { color: var(--ink-dim); font-size: 14px; margin: 0 0 6px; }
.death-kind { color: var(--ink); font-weight: 700; white-space: nowrap; }
.death-kind .swatch { background: var(--kind); margin-right: 6px; }
.death-card > h3 { font-size: 22px; margin: 0 0 8px; }
.death-card > h3 small { color: var(--ink-dim); font-size: 15px; font-weight: 400; margin: 0 6px; }
.death-card h4 { font-size: 15px; margin: 22px 0 10px; }
.death-card h5 { font-size: 13px; margin: 14px 0 4px; }
.death-grid { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr);
  gap: 8px 32px; align-items: start; }
@media (max-width: 1000px) { .death-grid { grid-template-columns: minmax(0, 1fr); } }
/* An icon lifted over its neighbours can stand above the drawing: the box leaves it room. */
/* The shadow covers the outline of a focused row, which is wider than the box it scrolls under. */
.death-card .hp-pinned { padding: 20px 0 4px; box-shadow: -3px 0 var(--card), 3px 0 var(--card); }
.death-card .hp-curve { margin: 0; overflow: visible; }
.hp-zone { fill: var(--k2); opacity: 0.14; }
.hp-bar-under { fill: var(--badge-measured); }
/* The points are drawn over everything: an icon must not take the pointer from the one below it. */
.hp-icon { pointer-events: none; }
.hp-at { cursor: pointer; }
.hp-at rect { fill: transparent; }
.hp-at:hover rect, .hp-at:focus-visible rect { fill: var(--ink); fill-opacity: 0.16; }
.hp-at:focus-visible { outline: none; }
.hp-keys { display: flex; flex-wrap: wrap; gap: 2px 18px; max-width: none; margin: 4px 0 0;
  color: var(--ink-dim); font-size: 13px; }
.hp-keys .sw { background: var(--k2); opacity: 0.5; }
.hp-pinned ~ .legend { margin: 6px 0 0; font-size: 13px; }
/* A row reached by a link stops below the tab bar and the pinned curve, whose
   height follows the page's width. The page's own scroll padding covers the bar. */
.death-card tr[id] { scroll-margin-top: calc(min(1240px, 90vw) * 0.218 + 72px); }
.death-card tr:target td { background: color-mix(in srgb, var(--k4) 24%, transparent); }
.taken-bar { display: inline-block; width: 90px; height: 8px; margin-right: 8px;
  background: var(--line); border-radius: 3px; vertical-align: middle; }
.taken-bar span { display: block; height: 100%; border-radius: 3px; background: var(--k1); }
.death-state { display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 10px;
  padding: 6px 0; border-top: 1px solid var(--rule); font-size: 14px; }
.state-word { color: var(--ink-dim); padding-top: 3px; }
.death-state .ch { white-space: normal; margin-right: 4px; }
/* A name with an icon stands on the icon's foot: its owner and its detail are centred beside it. */
.death-state .ch > span { vertical-align: middle; }
.chip-detail { color: var(--ink-dim); }
.death-card .healer-line { font-size: 14px; }
```

Create `src/wowperf/adapters/render/deaths.js.j2`:

```js
{# ABOUTME: The death cards' part of the one script: the folded list that holds a linked row opens. #}
{# ABOUTME: It runs before the part that scrolls to the row, which has no place while the list is shut. #}
(function () {
  function unfold() {
    var id = decodeURIComponent(location.hash.slice(1));
    var row = id ? document.getElementById(id) : null;
    var list = row ? row.closest("details") : null;
    if (list) { list.open = true; }
  }
  window.addEventListener("hashchange", unfold);
  window.addEventListener("load", unfold);
  unfold();
})();
```

Change `src/wowperf/adapters/render/html.py`:

```diff
diff --git a/src/wowperf/adapters/render/html.py b/src/wowperf/adapters/render/html.py
index c4c496cf..87b186b5 100644
--- a/src/wowperf/adapters/render/html.py
+++ b/src/wowperf/adapters/render/html.py
@@ -14,6 +14,7 @@ from wowperf.domain.report.model import (
     DeathCard,
     LedgerRow,
     PlayerCard,
+    RecapRow,
     Report,
     Tooltip,
     all_ledger_rows,
@@ -71,6 +72,19 @@ class Panels:
         """The id of the panel that says `tooltip` under `heading`, made on its first use."""
         return self._ids.setdefault((tooltip, heading, ability_id), f"tip-{len(self._ids) + 1}")
 
+    def ids_of(self, rows: Iterable[RecapRow]) -> str:
+        """The panels of `rows`, for a host that stands for several: each id once, in their order.
+
+        A row of the table names its own panel under its heading, so the host
+        and the row share one. Two rows that say the same share it too.
+        """
+        named = [
+            self.id_of(row.tooltip, row.heading, row.ability_id if row.heading else None)
+            for row in rows
+            if row.tooltip is not None
+        ]
+        return " ".join(dict.fromkeys(named))
+
     def __iter__(self) -> Iterator[tuple[str, Tooltip, str, int | None]]:
         for (tooltip, heading, ability_id), panel_id in self._ids.items():
             yield panel_id, tooltip, heading, ability_id
@@ -126,6 +140,8 @@ def _icon_addresses(
     asked: set[int] = set()
     for card in deaths:
         candidates = [card.killing_blow_id]
+        if card.what_hit is not None:
+            candidates.extend(row.ability_id for row in card.what_hit.rows)
         candidates.extend(row.ability_id for row in card.timeline)
         for group in card.availability:
             candidates.extend(row.ability_id for row in group.rows)
```

Change `src/wowperf/adapters/render/night.html.j2`:

```diff
diff --git a/src/wowperf/adapters/render/night.html.j2 b/src/wowperf/adapters/render/night.html.j2
index 4a8b32be..ec7dc012 100644
--- a/src/wowperf/adapters/render/night.html.j2
+++ b/src/wowperf/adapters/render/night.html.j2
@@ -11,6 +11,9 @@
 <style>
 {% include "report.css.j2" %}
 {% include "night.css.j2" %}
+{% if report.draws_full_cards %}
+{% include "deaths.css.j2" %}
+{% endif %}
 {% for ability_id, uri in icons_by_id.items() %}
 .i-{{ ability_id }} { background-image: url({{ uri }}); }
 {% endfor %}
@@ -77,6 +80,9 @@
 </main>
 {% include "_tips.html.j2" %}
 <script>
+{% if report.draws_full_cards %}
+{% include "deaths.js.j2" %}
+{% endif %}
 {% include "report.js.j2" %}
 {% include "night.js.j2" %}
 {% include "base/tips.js" %}
```

Change `src/wowperf/adapters/render/raid.html.j2`:

```diff
diff --git a/src/wowperf/adapters/render/raid.html.j2 b/src/wowperf/adapters/render/raid.html.j2
index dbf1eba5..06c3e3b3 100644
--- a/src/wowperf/adapters/render/raid.html.j2
+++ b/src/wowperf/adapters/render/raid.html.j2
@@ -8,6 +8,7 @@
 <title>{{ report.header.boss }} {{ report.header.difficulty }}</title>
 <style>
 {% include "report.css.j2" %}
+{% include "deaths.css.j2" %}
 {% for ability_id, uri in icons_by_id.items() %}
 .i-{{ ability_id }} { background-image: url({{ uri }}); }
 {% endfor %}
@@ -57,6 +58,7 @@
 </main>
 {% include "_tips.html.j2" %}
 <script>
+{% include "deaths.js.j2" %}
 {% include "report.js.j2" %}
 {% include "base/tips.js" %}
 </script>
```

Change `src/wowperf/adapters/render/report.css.j2`:

```diff
diff --git a/src/wowperf/adapters/render/report.css.j2 b/src/wowperf/adapters/render/report.css.j2
index 4beab0d6..95dc53d8 100644
--- a/src/wowperf/adapters/render/report.css.j2
+++ b/src/wowperf/adapters/render/report.css.j2
@@ -137,13 +137,12 @@ h2 { margin-top: 48px; }
 .hp-axis { fill: var(--ink-faint); font-size: 11px; }
 .hp-health { text-anchor: end; dominant-baseline: middle; }
 .hp-time { text-anchor: middle; }
-/* The line takes the derived tint and a dashed stroke, because it is
-   arithmetic between readings rather than anything the log stated. The
-   readings take the measured tint and a ring against the page colour, so a
-   stated figure reads as a mark on the drawing rather than as a kink in the
-   line it happens to sit on. */
+/* The line takes the derived tint, because it is arithmetic between readings
+   rather than anything the log stated. The readings take the measured tint
+   and a ring against the page colour, so a stated figure reads as a mark on
+   the drawing rather than as a kink in the line it happens to sit on. */
 .hp-line { fill: none; stroke: var(--badge-derived); stroke-width: 1.5;
-  stroke-linejoin: round; stroke-dasharray: 5 3; }
+  stroke-linejoin: round; }
 .hp-reading { fill: var(--badge-measured); stroke: var(--page); stroke-width: 1.5; }
 /* Placed by the builder, hidden until the row it belongs to is hovered or
    focused. Hidden by opacity rather than by display so the browser has no
```

Change `src/wowperf/adapters/render/report.html.j2`:

```diff
diff --git a/src/wowperf/adapters/render/report.html.j2 b/src/wowperf/adapters/render/report.html.j2
index ed06194b..9fcfc415 100644
--- a/src/wowperf/adapters/render/report.html.j2
+++ b/src/wowperf/adapters/render/report.html.j2
@@ -10,6 +10,7 @@
 {% include "report.css.j2" %}
 {% include "opening.css.j2" %}
 {% include "compared.css.j2" %}
+{% include "deaths.css.j2" %}
 {% for ability_id, uri in icons_by_id.items() %}
 .i-{{ ability_id }} { background-image: url({{ uri }}); }
 {% endfor %}
@@ -56,6 +57,7 @@
 </main>
 {% include "_tips.html.j2" %}
 <script>
+{% include "deaths.js.j2" %}
 {% include "report.js.j2" %}
 {% include "base/tips.js" %}
 </script>
```

Change `src/wowperf/domain/analysis/what_hit.py`:

```diff
diff --git a/src/wowperf/domain/analysis/what_hit.py b/src/wowperf/domain/analysis/what_hit.py
index b3f465f6..90ad3746 100644
--- a/src/wowperf/domain/analysis/what_hit.py
+++ b/src/wowperf/domain/analysis/what_hit.py
@@ -9,6 +9,10 @@ from wowperf.domain.base import Frozen
 LISTED_PERCENT = 1
 """An ability that took less of a life than this over a card's seconds is counted, not listed."""
 
+MARKED_PERCENT = 8
+"""A hit that cost at least this much of a life in health, shields aside, carries its ability's
+icon on the curve, which draws the health alone."""
+
 
 class Blow(NamedTuple):
     """One hit on the dying player: its ability, and the health and the shields it took."""
```

Change `src/wowperf/domain/report/deaths.py`:

```diff
diff --git a/src/wowperf/domain/report/deaths.py b/src/wowperf/domain/report/deaths.py
index ce92f000..0544e3d5 100644
--- a/src/wowperf/domain/report/deaths.py
+++ b/src/wowperf/domain/report/deaths.py
@@ -55,9 +55,16 @@ from wowperf.domain.events import Death, HealthSample
 from wowperf.domain.fight import LoadedFight
 from wowperf.domain.findings import Confidence, quantity
 from wowperf.domain.report.frame import badge_for, format_seconds
-from wowperf.domain.report.health_curve import PRECISION, build_health_curve, curve_x
+from wowperf.domain.report.health_curve import (
+    PRECISION,
+    before_text,
+    build_health_curve,
+    curve_x,
+    with_rows,
+)
 from wowperf.domain.report.model import (
     AvailabilityGroup,
+    AvailabilityLine,
     AvailabilityRow,
     Badge,
     DeathCard,
@@ -239,7 +246,12 @@ def not_judged_detail(setting: str) -> str:
     One sentence for every group on the card -- a defensive, an external, a
     group healing cooldown -- so the rows beside each other say it one way.
     """
-    return f"not judged, its base cooldown reaches before the {setting}'s first second"
+    return f"not judged, {not_judged_reason(setting)}"
+
+
+def not_judged_reason(setting: str) -> str:
+    """The same sentence's reason alone, for a chip whose line already says it was not judged."""
+    return f"its base cooldown reaches before the {setting}'s first second"
 
 
 NO_OTHER_HEALER = "No other healer was in the group."
@@ -360,11 +372,6 @@ def _unlisted_text(events: Sequence[RecapEvent]) -> str:
     return f"{heals} that healed nothing {'is' if count == 1 else 'are'} not listed."
 
 
-def _before(event: RecapEvent, death: Death) -> str:
-    """How long before the death an event came, in seconds with one decimal."""
-    return f"{(death.timestamp_ms - event.timestamp_ms) / 1000:.1f}"
-
-
 def _health_text(event: RecapEvent) -> str:
     """The life left after an event, or "" where it is unknown."""
     return "" if event.health_percent is None else f"{event.health_percent}%"
@@ -418,7 +425,7 @@ def _run_row(
 ) -> RecapRow:
     """The one row of several heals and soaks, placed at the last of them."""
     last = run[-1]
-    start, end = _before(run[0], death), _before(last, death)
+    start, end = before_text(run[0].timestamp_ms, death), before_text(last.timestamp_ms, death)
     before = f"{end} s" if start == end else f"{start} \N{EN DASH} {end} s"
     health = _health_text(last)
     ability = "Healing received" if any(event.kind == HEAL for event in run) else "Shields"
@@ -468,7 +475,7 @@ def _recap_row(
     if band is not None:
         tooltip = press_tooltip(band, death.timestamp_ms, events)
     cover_x, cover_width = _cover_of(band, death)
-    before = f"{_before(event, death)} s"
+    before = f"{before_text(event.timestamp_ms, death)} s"
     health = _health_text(event)
     return RecapRow(
         seconds_before=before,
@@ -531,28 +538,47 @@ def _availability_tooltips(
     return tooltips
 
 
+LINE_LABELS = {
+    READY: "Ready",
+    UNSEEN: "Not seen this {setting}",
+    HELD: "Pressed, still up",
+    FADED: "Pressed, over by then",
+    PRESSED: "Pressed",
+    COOLDOWN: "On cooldown",
+    UNJUDGED: "Not judged",
+}
+"""The lines a full card draws a group's chips under, in their order: what could still be
+pressed first, then what had been, then what the log cannot say."""
+
+
+def _chip_detail(state: AbilityState, setting: str) -> str:
+    """What a tool's state leaves to say once its line has named the state."""
+    if state.state in (HELD, FADED, PRESSED):
+        return f"{state.seconds:.1f} s before death"
+    if state.state == COOLDOWN:
+        return f"at most {state.seconds:.0f} s left"
+    if state.state == READY and state.seconds is not None:
+        return f"for at least {state.seconds:.1f} s"
+    if state.state == UNJUDGED:
+        return not_judged_reason(setting)
+    return ""
+
+
 def _availability_row(
     state: AbilityState, names: dict[int, str], tooltips: dict[tuple[int | None, int], Tooltip],
     setting: str,
 ) -> AvailabilityRow:
+    detail = _chip_detail(state, setting)
     if state.state == HELD:
-        detail = f"{state.seconds:.1f} s before death, still up"
+        detail += ", still up"
     elif state.state == FADED:
-        detail = f"{state.seconds:.1f} s before death, over by then"
-    elif state.state == PRESSED:
-        detail = f"{state.seconds:.1f} s before death"
-    elif state.state == COOLDOWN:
-        detail = f"at most {state.seconds:.0f} s left"
-    elif state.state == READY and state.seconds is not None:
-        detail = f"ready, for at least {state.seconds:.1f} s"
+        detail += ", over by then"
     elif state.state == READY:
-        detail = "ready"
+        detail = f"ready, {detail}" if detail else "ready"
     elif state.state == UNSEEN:
         detail = f"not seen this {setting}"
     elif state.state == UNJUDGED:
         detail = not_judged_detail(setting)
-    else:
-        detail = ""
     tooltip = tooltips.get((state.owner_id, state.ability_id)) if state.ability_id is not None \
         else None
     return AvailabilityRow(
@@ -574,13 +600,27 @@ def _group(
     caveat: str = "",
     *,
     setting: str,
+    heading: str = "",
 ) -> AvailabilityGroup:
     """A group with rows carries the badge and any caveat; an empty one says why it is empty."""
     if not states:
-        return AvailabilityGroup(title=title, note=empty_note)
+        return AvailabilityGroup(title=title, heading=heading, note=empty_note)
+    rows = tuple(_availability_row(state, names, tooltips, setting) for state in states)
     return AvailabilityGroup(
         title=title,
-        rows=tuple(_availability_row(state, names, tooltips, setting) for state in states),
+        heading=heading,
+        rows=rows,
+        lines=tuple(
+            AvailabilityLine(state=name, label=label.format(setting=setting), rows=chips)
+            for name, label in LINE_LABELS.items()
+            if (
+                chips := tuple(
+                    row.model_copy(update={"detail": _chip_detail(state, setting)})
+                    for state, row in zip(states, rows, strict=True)
+                    if state.state == name
+                )
+            )
+        ),
         badge=badge_for(Confidence.INFERRED),
         note=caveat,
     )
@@ -800,14 +840,15 @@ def _sentence(
 
 def _what_hit_table(
     events: Sequence[RecapEvent], death: Death, kind: DeathKind, speed: LastOfLife | None,
-    life: int | None,
+    life: int | None, previous_ms: int | None,
 ) -> WhatHitTable | None:
     """What each ability took over the run-up, or None where a table would say nothing more.
 
     `events` come in time order, hits of one instant as the stream gives them,
     which is the order `last_of_life` counts them back in. One ability alone
     would repeat the card's heading, and abilities that all took too little to
-    be listed leave no row to draw.
+    be listed leave no row to draw. `previous_ms` is the player's previous death,
+    which `events` start after where it falls inside the run-up.
     """
     hits = [event for event in events if event.kind == HIT and _took(event)]
     if life is None:
@@ -841,6 +882,11 @@ def _what_hit_table(
             )
             for row in found.rows
         ),
+        taken_heading=(
+            "Life taken since the previous death"
+            if previous_ms is not None and previous_ms > window_start(death)
+            else f"Life taken in {RUN_UP_SECONDS:g} s"
+        ),
         has_last=last is not None,
         small_note=small_note,
         badge=badge_for(Confidence.DERIVED),
@@ -921,7 +967,9 @@ def build_deaths(
         else:
             events = recap_timeline(loaded, death)
             readings = readings_in_window(loaded.health_samples, death)
-            curve = build_health_curve(events, readings, death)
+            curve = build_health_curve(
+                events, readings, death, life=life, speed=speed, speed_text=_speed_text(speed)
+            )
             # A player who died a few seconds earlier had another life in this
             # run-up: what took that one says nothing of how this one went.
             since = window_start(death) if previous_ms is None else previous_ms + 1
@@ -930,19 +978,22 @@ def build_deaths(
                 lived, tuple(one for one in readings if one.timestamp_ms >= since), death, life,
                 previous_ms,
             )
-            hit_table = _what_hit_table(lived, death, judged.kind, speed, life)
+            hit_table = _what_hit_table(lived, death, judged.kind, speed, life, previous_ms)
             # Every event still reaches the curve and the press tooltips below:
             # health is reconstructed from the whole run-up, and a press sums what
             # arrived inside its cover from the same unfiltered list. Only which
             # rows a reader is shown narrows here -- see design section 4.1.
             has_curve = curve is not None
+            listed = _listed(events, death, auras)
             timeline = tuple(
                 _recap_row(row[0], death, names, f"{slug}-e{position}", has_curve, auras, events,
                            life)
                 if len(row) == 1
                 else _run_row(row, death, names, f"{slug}-e{position}", has_curve, life)
-                for position, row in enumerate(_listed(events, death, auras))
+                for position, row in enumerate(listed)
             )
+            if curve is not None:
+                curve = with_rows(curve, timeline, [row[-1].timestamp_ms for row in listed], death)
             unlisted = _unlisted_text(events)
             # Read off every event, as the curve is: a life known only at an event
             # with no row still draws a line, which the card must not deny.
@@ -963,6 +1014,7 @@ def build_deaths(
         tooltips = _availability_tooltips(loaded, death, defensives, externals)
         cards.append(
             DeathCard(
+                is_trimmed=trimmed,
                 # Falls back to the raw event name only for an actor id that is not
                 # on the roster at all, which `display_names` cannot disambiguate.
                 player=names.get(death.actor_id, death.player_name),
@@ -994,12 +1046,12 @@ def build_deaths(
                 came_back_badge=came_back_badge,
                 availability=(
                     _group("Defensives", at.own, names, f"No data file covers {spec}.", tooltips,
-                           setting=setting),
+                           setting=setting, heading="Their defensives"),
                     _group("Consumables", at.consumables, names,
                            NO_CONSUMABLE_DATA.format(setting=setting), tooltips,
                            CONSUMABLE_CAVEAT, setting=setting),
                     _group("Teammates' externals", at.externals, names, NO_TEAMMATE_EXTERNALS,
-                           tooltips, setting=setting),
+                           tooltips, setting=setting, heading="What the others could give"),
                 ),
                 healers=(
                     None
```

Change `src/wowperf/domain/report/health_curve.py`:

```diff
diff --git a/src/wowperf/domain/report/health_curve.py b/src/wowperf/domain/report/health_curve.py
index 5e02dea9..cb8abc36 100644
--- a/src/wowperf/domain/report/health_curve.py
+++ b/src/wowperf/domain/report/health_curve.py
@@ -1,16 +1,25 @@
 # ABOUTME: One death's health across the run-up, in viewBox units the template only prints.
 # ABOUTME: A step between events, and the log's own readings drawn apart from that arithmetic.
 
-from wowperf.domain.analysis.recap import RecapEvent, health_percent, window_start
+from collections.abc import Sequence
+
+from wowperf.domain.analysis.death_kinds import LastOfLife, tenths
+from wowperf.domain.analysis.recap import HIT, RecapEvent, health_percent, window_start
+from wowperf.domain.analysis.what_hit import MARKED_PERCENT
 from wowperf.domain.events import Death, HealthSample
 from wowperf.domain.findings import Confidence
 from wowperf.domain.report.frame import badge_for
 from wowperf.domain.report.model import (
+    CurveCover,
     CurveGuide,
+    CurveMark,
+    CurveMoment,
     CurvePoint,
     CurveReading,
     CurveTick,
+    CurveZone,
     HealthCurve,
+    RecapRow,
 )
 
 CURVE_WIDTH = 680.0
@@ -80,6 +89,28 @@ Naming dots that are not drawn would have a reader hunting the axis for a
 measurement it does not hold.
 """
 
+MARK_SIZE = 11.0
+"""The side of a hit's icon, in viewBox units: eighteen pixels at the width a card is drawn on
+a 1280-pixel screen, the size of every other icon of the page. Two icons nearer than this would
+cover each other."""
+MARK_GAP = 2.0
+"""Between an icon's lower edge and the life its hit found."""
+MARK_LIFT = 12.0
+MOST_LIFTS = 3
+"""The later of two icons too near is drawn that much higher, and at most so many times."""
+
+COVER_Y = PLOT_BOTTOM + 2
+COVER_HEIGHT = 3.0
+"""The bar of a covered window, between the plot and the time labels."""
+
+MOMENT_WIDTH = 10.0
+"""How wide a point answers the pointer. An instant is far too thin to aim at."""
+
+ZONE_LEGEND = "The shaded band is the last of the life: {speed}."
+MARK_LEGEND = f"An icon marks a hit that took {MARKED_PERCENT}% of a life or more."
+COVER_LEGEND = "A bar under the plot is the window a press covered."
+MOMENT_LEGEND = "A point on the curve shows its event, and a click goes to its row."
+
 DEATH_TICK = "death"
 """The rightmost label. The axis counts down to the death, so its end is named, not zeroed:
 "0 s" beside a line that stops there reads as a measurement rather than as the moment."""
@@ -162,10 +193,104 @@ def _guides() -> tuple[CurveGuide, ...]:
     return (CurveGuide(y=PLOT_TOP, label="100%"), CurveGuide(y=PLOT_BOTTOM, label="0%"))
 
 
+def before_text(timestamp_ms: int, death: Death) -> str:
+    """How long before the death an instant was, in seconds with one decimal."""
+    return f"{(death.timestamp_ms - timestamp_ms) / 1000:.1f}"
+
+
+def _zone(speed: LastOfLife | None, speed_text: str, death: Death) -> CurveZone | None:
+    """The seconds the last of the life took to go, cut where the card begins.
+
+    None where no speed is known, and where the time rounds to no tenth of a
+    second: that band would be too thin to see, under a legend naming it.
+    """
+    if speed is None or not tenths(speed.took_ms):
+        return None
+    x = curve_x(max(death.timestamp_ms - speed.took_ms, window_start(death)), death)
+    return CurveZone(
+        x=x, width=round(PLOT_X1 - x, PRECISION), legend=ZONE_LEGEND.format(speed=speed_text)
+    )
+
+
+def _marks(
+    events: tuple[RecapEvent, ...], death: Death, life: int | None
+) -> tuple[CurveMark, ...]:
+    """The icon of each hit that took a fair share of a life, over the life it found.
+
+    That life is the one the line holds as the hit lands. Before the first
+    known life there is no line, so nothing to sit an icon on.
+    """
+    if life is None:
+        return ()
+    marks: list[CurveMark] = []
+    found: int | None = None
+    lifts, last_x = 0, 0.0
+    for event in events:
+        before, found = found, event.health_percent
+        if event.kind != HIT or not event.ability_id or found is None:
+            continue
+        if 100 * event.amount / life < MARKED_PERCENT:
+            continue
+        x = curve_x(event.timestamp_ms, death)
+        near = bool(marks) and x - last_x < MARK_SIZE
+        lifts, last_x = (min(lifts + 1, MOST_LIFTS) if near else 0), x
+        if before is None:
+            before = min(found + round(100 * event.amount / life), 100)
+        marks.append(
+            CurveMark(
+                x=round(x - MARK_SIZE / 2, PRECISION),
+                y=round(_y(before) - MARK_GAP - MARK_SIZE - lifts * MARK_LIFT, PRECISION),
+                ability_id=event.ability_id,
+            )
+        )
+    return tuple(marks)
+
+
+def with_rows(
+    curve: HealthCurve, rows: Sequence[RecapRow], instants: Sequence[int], death: Death
+) -> HealthCurve:
+    """The curve with what its table's rows add to it: the covered windows and the points.
+
+    `instants` are the rows' own moments, in step with `rows`. Those written as
+    one tenth of a second are one point, set on that tenth: two points are then
+    always a tenth apart, so neither lies whole under the other.
+    """
+    covers: dict[tuple[float, float], CurveCover] = {}
+    by_tenth: dict[str, list[RecapRow]] = {}
+    for row, at_ms in zip(rows, instants, strict=True):
+        by_tenth.setdefault(before_text(at_ms, death), []).append(row)
+        if row.cover_x is not None and row.cover_width is not None:
+            window = (row.cover_x, row.cover_width)
+            covers.setdefault(
+                window, CurveCover(x=window[0], width=window[1], hover=row.ability)
+            )
+    return curve.model_copy(update={
+        "covers": tuple(covers.values()),
+        "cover_legend": COVER_LEGEND if covers else "",
+        "moments": tuple(
+            CurveMoment(
+                x=round(
+                    curve_x(death.timestamp_ms - round(float(before) * 1000), death)
+                    - MOMENT_WIDTH / 2,
+                    PRECISION,
+                ),
+                label=f"{before} s before the death",
+                rows=tuple(shared),
+            )
+            for before, shared in by_tenth.items()
+        ),
+        "moment_legend": MOMENT_LEGEND if by_tenth else "",
+    })
+
+
 def build_health_curve(
     events: tuple[RecapEvent, ...],
     readings: tuple[HealthSample, ...],
     death: Death,
+    *,
+    life: int | None = None,
+    speed: LastOfLife | None = None,
+    speed_text: str = "",
 ) -> HealthCurve | None:
     """The run-up's health as a drawing, or None when the log reported none of it.
 
@@ -178,6 +303,11 @@ def build_health_curve(
     the drop on the plot's own edge, and the legend beside it would grade
     arithmetic between moments that are not there. That card gets None and falls
     back to its table, the same as one the log reported nothing for.
+
+    `life` is the maximum life a hit's share is read against, and marks none
+    where it is unknown. `speed` is over how long the last of the life went, and
+    `speed_text` the same in the card's own words. What the table's rows add,
+    `with_rows` adds once they are built.
     """
     start_ms = window_start(death)
     span_ms = death.timestamp_ms - start_ms
@@ -201,6 +331,7 @@ def build_health_curve(
     points = _step(plotted, start_ms, span_ms)
     if points[0].x == PLOT_X1:
         return None
+    marks = _marks(events, death, life)
     return HealthCurve(
         width=CURVE_WIDTH,
         height=CURVE_HEIGHT,
@@ -219,4 +350,11 @@ def build_health_curve(
         line_legend=LINE_LEGEND if dots else UNANCHORED_LINE_LEGEND,
         line_badge=badge_for(Confidence.DERIVED),
         reading_badge=badge_for(Confidence.MEASURED) if dots else None,
+        zone=_zone(speed, speed_text, death),
+        marks=marks,
+        mark_size=MARK_SIZE,
+        mark_legend=MARK_LEGEND if marks else "",
+        cover_y=COVER_Y,
+        cover_height=COVER_HEIGHT,
+        moment_width=MOMENT_WIDTH,
     )
```

Change `src/wowperf/domain/report/model.py`:

```diff
diff --git a/src/wowperf/domain/report/model.py b/src/wowperf/domain/report/model.py
index c9193516..93aafc61 100644
--- a/src/wowperf/domain/report/model.py
+++ b/src/wowperf/domain/report/model.py
@@ -439,11 +439,51 @@ class CurveGuide(Frozen):
     label: str
 
 
+class CurveZone(Frozen):
+    """The seconds over which the last of the life went, and the sentence that says so."""
+
+    x: float
+    width: float
+    legend: str
+
+
+class CurveMark(Frozen):
+    """The icon of a hit that took a fair share of a life: its top left corner, in viewBox units."""
+
+    x: float
+    y: float
+    ability_id: int
+
+
+class CurveCover(Frozen):
+    """One window a press covered, as a bar under the plot. `hover` names the press."""
+
+    x: float
+    width: float
+    hover: str
+
+
+class CurveMoment(Frozen):
+    """One instant that holds a listed row: a point to hover, and to follow to its first row.
+
+    `x` is the point's left edge. `rows` are the rows of the table at that
+    instant, in the table's own order, and each lends the point its panel.
+    `label` says when it was, for a reader who hears the page.
+    """
+
+    x: float
+    label: str
+    rows: tuple[RecapRow, ...]
+
+
 class HealthCurve(Frozen):
     """A death's health across the run-up, as coordinates the template only prints.
 
     A card carries None rather than an empty curve when no event of the run-up
     reported health: an axis with no line on it reads as a flat line at zero.
+
+    `mark_legend`, `cover_legend` and `moment_legend` say what an icon, a bar
+    and a point are, each "" where the curve draws none.
     """
 
     width: float
@@ -465,6 +505,17 @@ class HealthCurve(Frozen):
     line_legend: str = ""
     line_badge: Badge | None = None
     reading_badge: Badge | None = None
+    zone: CurveZone | None = None
+    marks: tuple[CurveMark, ...] = ()
+    mark_size: float = 0.0
+    mark_legend: str = ""
+    covers: tuple[CurveCover, ...] = ()
+    cover_y: float = 0.0
+    cover_height: float = 0.0
+    cover_legend: str = ""
+    moments: tuple[CurveMoment, ...] = ()
+    moment_width: float = 0.0
+    moment_legend: str = ""
 
 
 class AvailabilityRow(Frozen):
@@ -488,9 +539,24 @@ class AvailabilityRow(Frozen):
     tooltip: Tooltip | None = None
 
 
+class AvailabilityLine(Frozen):
+    """The tools of one group that stood in one state, under that state's words.
+
+    `rows` are the group's own, their detail cut of what `label` already says.
+    """
+
+    state: str
+    label: str
+    rows: tuple[AvailabilityRow, ...]
+
+
 class AvailabilityGroup(Frozen):
     """One of the three availability groups: own defensives, consumables, teammates' externals.
 
+    A trimmed card lists `rows`; a full card draws `lines`, the same tools by
+    state. `heading` is the title of the part of a full card the group opens,
+    or "" where it continues the part before it under its own `title`.
+
     A group with rows carries the inferred badge. A group with none and a
     `note` is empty for one of two reasons: a spec absent from a file, which
     the tool could say nothing about at all, or — for consumables — every
@@ -501,7 +567,9 @@ class AvailabilityGroup(Frozen):
     """
 
     title: str
+    heading: str = ""
     rows: tuple[AvailabilityRow, ...] = ()
+    lines: tuple[AvailabilityLine, ...] = ()
     badge: Badge | None = None
     note: str = ""
 
@@ -563,9 +631,11 @@ class WhatHitTable(Frozen):
     `has_last` is whether the hits that took the last of the life are known, so
     whether the column has anything to say. `small_note` counts the abilities
     that took too little to be a row, or is "" where there is none.
+    `taken_heading` heads the column of what each took and says over how long.
     """
 
     rows: tuple[WhatHitRow, ...] = ()
+    taken_heading: str = ""
     has_last: bool = False
     small_note: str = ""
     badge: Badge | None = None
@@ -595,8 +665,12 @@ class DeathCard(Frozen):
     the figures of the run-up, "" with no badge where there is none to state.
     `what_hit` is None where the table would add nothing to the heading or has
     no life to set a hit against, and on a trimmed card.
+
+    `is_trimmed` says the run-up was not read for this card, which the page
+    then draws in its shorter form.
     """
 
+    is_trimmed: bool = False
     player: str
     class_name: str
     when: str
@@ -623,12 +697,11 @@ class DeathCard(Frozen):
     """The other healers' side of this death, or None where the card was built without the
     roles that say who heals."""
     slug: str = ""
-    """The stem every marker id on this card is built from, unique within the report.
+    """A full card's own element id, unique within the report, so that a link can open it.
 
-    Not a fragment id: nothing on the page renders `id="{{ slug }}"` or links
-    to it, unlike `PlayerCard.slug`, which is one. This is only a prefix a
-    recap row and the mark it lights on the curve share, so the script can
-    resolve one from the other.
+    Every marker id on the card is built from it too: a recap row and the mark
+    it lights on the curve share that prefix, so the script can resolve one
+    from the other. A trimmed card writes neither.
     """
 
 
```

Change `src/wowperf/domain/report/night_build.py`:

```diff
diff --git a/src/wowperf/domain/report/night_build.py b/src/wowperf/domain/report/night_build.py
index d6cb377d..a6e4799e 100644
--- a/src/wowperf/domain/report/night_build.py
+++ b/src/wowperf/domain/report/night_build.py
@@ -296,6 +296,12 @@ def build_night_report(
     return NightReport(
         header=build_night_header(loaded),
         bosses=tuple(bosses),
+        draws_full_cards=any(
+            not card.is_trimmed
+            for boss in bosses
+            for pull in boss.pulls
+            for card in pull.report.deaths
+        ),
         total_pulls=sum(len(boss.pulls) for boss in bosses),
         failed_pulls=loaded.failed_pulls,
         observations=(not_drawn,),
```

Change `src/wowperf/domain/report/night_model.py`:

```diff
diff --git a/src/wowperf/domain/report/night_model.py b/src/wowperf/domain/report/night_model.py
index bedf4f24..5996044d 100644
--- a/src/wowperf/domain/report/night_model.py
+++ b/src/wowperf/domain/report/night_model.py
@@ -128,11 +128,16 @@ class NightReport(Frozen):
     finding true of the whole night rather than of any one pull -- today,
     that the page draws no parse axis at all -- is stated here once instead
     of being repeated on every pull's tab.
+
+    `draws_full_cards` is whether any pull carries a death card read in full.
+    Only such a page needs the rules and the script a full card is drawn with,
+    and a trimmed night is held to a byte budget.
     """
 
     header: NightHeader
     provenance: NightProvenance
     bosses: tuple[BossSection, ...] = ()
+    draws_full_cards: bool = False
     total_pulls: int = 0
     failed_pulls: tuple[FailedPull, ...] = ()
     observations: tuple[LedgerRow, ...] = ()
```

Change `src/wowperf/lab/cards.py`:

```diff
diff --git a/src/wowperf/lab/cards.py b/src/wowperf/lab/cards.py
index 974c8f17..9c099335 100644
--- a/src/wowperf/lab/cards.py
+++ b/src/wowperf/lab/cards.py
@@ -15,7 +15,13 @@ from wowperf.domain.analysis.recap import (
     UNJUDGED,
     UNSEEN,
 )
-from wowperf.domain.analysis.what_hit import LISTED_PERCENT, Blow, last_blows, what_hit
+from wowperf.domain.analysis.what_hit import (
+    LISTED_PERCENT,
+    MARKED_PERCENT,
+    Blow,
+    last_blows,
+    what_hit,
+)
 from wowperf.domain.base import Frozen
 from wowperf.lab.base_measures import death_key
 from wowperf.lab.card_rows import RUN_UP_MS, ExternalFacts, HealedFacts, HitFacts
@@ -26,10 +32,6 @@ from wowperf.lab.figures import clock, length_text, percent_text, tenths_text
 from wowperf.lab.night_model import DeathFacts, NightPage, NightRows, ToolFacts, killer_key
 from wowperf.lab.spell_facts import Spell
 
-MARKED_PERCENT = 8
-"""A hit that cost at least this much of a life in health, shields aside, carries its ability's
-icon on the curve, which draws the health alone."""
-
 ICON_WIDTH = 2.6
 """Two icons nearer than this, in percent of the curve's width, would cover each other."""
 
```

- [ ] **Step 4: Write the pinned pages again**

- `raid.html` moves most: its one death is now a full card with a curve, a zone, icons, a bar, points, « What hit », a run of heals and chips. It also moves outside the card, in four places, because the fixture's fight now holds five more hits and one more cast: on the Mechanics tab, the finding that a player took a multiple of the group's median of the killing ability reads 2.8x where it read 3.8x, and the finding that no moment was heavy enough to rank is replaced by one that ranks two; on the Players tab, the dying player's casts are 31 where they were 30; in the Provenance, the method that says how the health is read is there, since a curve is drawn. The Summary, Damage and Interrupts tabs do not move. Read each against the fixture.
- `minimal.html` and `abc123-36.html` move by the two new files, by the card's new markup where they draw one, and by the shared sheet's rule of the line.
- `night.html` moves by that one rule and its comment, and by nothing else: read its whole diff. It weighs 100,789 bytes.
- `progression.html` moves by that rule alone.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/adapters/render/test_death_card_html.py tests/adapters/render/test_html.py tests/adapters/render/test_html_invariants.py tests/adapters/render/test_html_sections.py tests/adapters/render/test_raid_html_invariants.py tests/adapters/render/test_unjudged_row_html.py tests/domain/report/test_death_drawing.py tests/domain/report/test_death_judgement.py tests/lab/test_cards.py <pinned> -q`
Expected: 456 passed

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 6: Commit**

```text
Draw a death card as the lab draws one, and keep the core's curve

The owner read both stacks' cards and took parts of each: the lab's
class, speed, sentence, icons and table of what hit; the core's pinned
curve, its covered windows and its states of a defensive. A full card
now draws all of them, each row has a point on the curve that shows it
and leads to it, and the line is whole. What only a full card draws is
in two files a night of trimmed cards leaves out, since that page has
a byte budget and its cards do not change.
```

---

### Task 6: The deaths on the aligned timeline

Design §5.8. Each death of a key gains a mark over our track at its moment, in its class's colour, linked to its card.

**Files:**
- Modify: `src/wowperf/adapters/render/_summary.html.j2`
- Modify: `src/wowperf/adapters/render/deaths.css.j2`
- Modify: `src/wowperf/domain/report/build.py`
- Modify: `src/wowperf/domain/report/deaths.py`
- Modify: `src/wowperf/domain/report/model.py`
- Modify: `src/wowperf/domain/report/timeline.py`
- Test: `tests/adapters/render/test_html_invariants.py`
- Test: `tests/adapters/render/test_html_sections.py`
- Test, new: `tests/adapters/render/test_timeline_deaths_html.py`
- Test: `tests/domain/report/test_build_timeline.py`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/minimal.html`
- Pinned page, written by the command of its step: `tests/adapters/render/golden/raid.html`
- Pinned page, written by the command of its step: `tests/golden/analyze/abc123-36.html`

**Interfaces:**
- Consumes: `DeathCard.death_class`, `class_label`, `slug` and `player`.
- Produces: `carded_deaths(deaths, stop_after=None) -> tuple[Death, ...]` in `domain/report/deaths.py`, the deaths a page draws a card for, in the cards' order. `build.py` zips it with the cards, `strict=True`.
- Produces: `build_timeline(ours, sample, section, deaths=())`, `deaths` a sequence of `(Death, DeathCard)`; `Timeline.deaths: tuple[TimelineDeath, ...]`, each with `x`, `y`, `css_class` (`k-<death class>`), `href` (the card's slug) and `hover` (« Emberkin, 12:34, One-shot »); `Timeline.death_radius`; `TimelineTrack.caption_y`, which rises over lifted marks on our track.
- A mark takes the lowest level free at its moment, a level being `DEATH_LIFT` (8 units) above the one under it, four lifts at most. A death before the first pull or after the last is held at that end of the track. A withheld timeline marks nothing.
- The marks' colours are the `.k-<class>` rules of `deaths.css.j2`, which a key's page always includes.

- [ ] **Step 1: Write the tests**

Change `tests/adapters/render/test_html_invariants.py`:

```diff
diff --git a/tests/adapters/render/test_html_invariants.py b/tests/adapters/render/test_html_invariants.py
index 954aeda1..7659d380 100644
--- a/tests/adapters/render/test_html_invariants.py
+++ b/tests/adapters/render/test_html_invariants.py
@@ -68,6 +68,7 @@ from wowperf.domain.report.model import (
     Span,
     Timeline,
     TimelineBlock,
+    TimelineDeath,
     TimelineTrack,
     WhatHitRow,
     all_ledger_rows,
@@ -1128,9 +1129,13 @@ NUMBERS_THAT_ARE_NOT_TOTALS = {
     (Timeline, "caption_x"),
     (Timeline, "caption_dy"),
     (Timeline, "block_height"),
+    (Timeline, "death_radius"),
     (TimelineBlock, "x"),
     (TimelineBlock, "width"),
     (TimelineTrack, "baseline_y"),
+    (TimelineTrack, "caption_y"),
+    (TimelineDeath, "x"),
+    (TimelineDeath, "y"),
     (RecapRow, "health_percent"),  # a share of the player's own health, not a duration
     (RecapRow, "ability_id"),  # a spell's identity, not a duration
     (AvailabilityRow, "ability_id"),  # a spell's identity, not a duration
```

Change `tests/adapters/render/test_html_sections.py`:

```diff
diff --git a/tests/adapters/render/test_html_sections.py b/tests/adapters/render/test_html_sections.py
index e4c058c1..a8803c33 100644
--- a/tests/adapters/render/test_html_sections.py
+++ b/tests/adapters/render/test_html_sections.py
@@ -65,6 +65,7 @@ def a_timeline() -> Timeline:
         ours=TimelineTrack(
             caption="Ours — 31:48",
             baseline_y=58.0,
+            caption_y=58.0,
             blocks=(
                 TimelineBlock(label="Loa Speaker Nanea", x=46.0, width=50.0, is_boss=True,
                               kind="matched", css_class="block block-boss"),
@@ -75,6 +76,7 @@ def a_timeline() -> Timeline:
         theirs=TimelineTrack(
             caption="Reference — 27:30",
             baseline_y=132.0,
+            caption_y=132.0,
             blocks=(
                 TimelineBlock(label="Shale Prowlers", x=60.0, width=15.0, is_boss=False,
                               kind="skipped", css_class="block-skipped"),
```

Create `tests/adapters/render/test_timeline_deaths_html.py`:

```python
# ABOUTME: The deaths on a key's aligned timeline, as the Summary tab draws them.
# ABOUTME: Each is a link to its card on the Deaths tab, in the colour of its class of death.

import re

from tests.adapters.render.test_html_invariants import (
    rich_findings,
    rich_loaded,
    rich_speed_sample,
)
from tests.adapters.render.test_raid_html_invariants import _panel
from tests.domain.report.test_build_frame import FETCHED, NO_CONSUMABLES, NO_DEFENSIVES
from tests.domain.report.test_build_observations import SUBJECT
from wowperf.adapters.render.html import _environment, render
from wowperf.domain.comparison.sample import SpeedSample
from wowperf.domain.events import Death
from wowperf.domain.report.build import build_report
from wowperf.domain.report.model import Report
from wowperf.domain.report.timeline import DEATHS_LEGEND


def a_report_with_deaths(speed: SpeedSample | None) -> Report:
    """Two deaths of one instant and one later, through the builder a run goes through."""
    deaths = tuple(
        Death(player_name=name, actor_id=actor, timestamp_ms=at_ms, killing_blow="Roar")
        for name, actor, at_ms in (
            ("Emberkin", 1, 30_000), ("Stonewake", 2, 30_000), ("Emberkin", 1, 150_000),
        )
    )
    return build_report(
        rich_loaded().model_copy(update={"deaths": deaths}), rich_findings(), speed, None,
        SUBJECT, None, FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
    )


def test_each_death_is_drawn_where_the_builder_put_it() -> None:
    report = a_report_with_deaths(rich_speed_sample())
    summary = _panel(render(report), "tab-summary")

    timeline = report.timeline
    assert len(timeline.deaths) == 3
    for mark in timeline.deaths:
        assert (
            f'<a class="death-mark {mark.css_class}" href="#{mark.href}">'
            f"<title>{mark.hover}</title>"
            f'<circle cx="{mark.x}" cy="{mark.y}" r="{timeline.death_radius}"></circle></a>'
        ) in summary
    assert summary.count('class="death-mark ') == 3
    assert DEATHS_LEGEND in summary


def test_a_mark_links_to_the_card_of_its_death_on_the_deaths_tab() -> None:
    html = render(a_report_with_deaths(rich_speed_sample()))

    links = re.findall(r'class="death-mark [^"]*" href="#([^"]+)"', html)
    cards = re.findall(r'<div class="card death-card" id="([^"]+)">', _panel(html, "tab-deaths"))
    assert links == cards == ["death-0", "death-1", "death-2"]


def test_the_marks_are_drawn_over_the_blocks_and_on_our_track_alone() -> None:
    summary = _panel(render(a_report_with_deaths(rich_speed_sample())), "tab-summary")

    drawing = summary[summary.index("<title>Both runs on one"):]
    drawing = drawing[:drawing.index("</svg>")]
    assert "<rect" not in drawing[drawing.index('class="death-mark '):]


def test_our_caption_is_drawn_where_the_builder_put_it() -> None:
    report = a_report_with_deaths(rich_speed_sample())
    ours = report.timeline.ours
    assert ours is not None and ours.caption_y != ours.baseline_y

    assert f'<text class="track-label" x="46.0" y="{ours.caption_y}"' in render(report)


def test_a_withheld_timeline_draws_no_mark_and_the_cards_stay() -> None:
    html = render(a_report_with_deaths(None))

    assert 'class="death-mark ' not in html
    assert html.count('<div class="card death-card"') == 3


def test_a_mark_takes_the_colour_its_class_names() -> None:
    sheet = _environment().get_template("deaths.css.j2").render()

    assert ".death-mark circle { fill: var(--kind); }" in sheet
```

Change `tests/domain/report/test_build_timeline.py`:

```diff
diff --git a/tests/domain/report/test_build_timeline.py b/tests/domain/report/test_build_timeline.py
index 3d695698..16fb729f 100644
--- a/tests/domain/report/test_build_timeline.py
+++ b/tests/domain/report/test_build_timeline.py
@@ -13,13 +13,19 @@ from tests.domain.report.test_build_frame import (
 from wowperf.domain.comparison.alignment import Alignment, align_pulls
 from wowperf.domain.comparison.reference import Comparability, SpeedRow
 from wowperf.domain.comparison.sample import SpeedMember, SpeedSample
-from wowperf.domain.model import Run
+from wowperf.domain.events import Death
+from wowperf.domain.model import LoadedRun, Run
 from wowperf.domain.report.build import build_report
-from wowperf.domain.report.model import Section, SectionState
+from wowperf.domain.report.model import DeathCard, Section, SectionState
 from wowperf.domain.report.timeline import (
     CAPTION_UNITS_PER_CHARACTER,
     COMPARED_TIMELINE_LEGEND,
+    DEATH_LIFT,
+    DEATH_RADIUS,
+    DEATHS_LEGEND,
     LONE_TIMELINE_LEGEND,
+    MOST_DEATH_LIFTS,
+    OURS_BASELINE_Y,
     TRACK_X0,
     TRACK_X1,
     build_timeline,
@@ -387,3 +393,152 @@ def test_a_reference_artefact_pull_is_not_drawn_as_a_pack_we_skipped() -> None:
         "matched",
         "skipped",
     ]
+
+
+# The deaths on our own track.
+
+
+def a_death(at_ms: int, slug: str = "death-0") -> tuple[Death, DeathCard]:
+    """A death and its card, the pair the timeline is handed."""
+    return (
+        Death(player_name="Emberkin", actor_id=1, timestamp_ms=at_ms, killing_blow="Roar"),
+        DeathCard(
+            player="Emberkin", class_name="Mage", when="", killing_blow="Roar",
+            death_class="one_shot", class_label="One-shot", slug=slug,
+        ),
+    )
+
+
+THOUSAND_SECONDS = a_run(pulls=(a_pull(0, 50_000, 1_050_000),))
+"""Its first pull starts fifty seconds into the report, so a mark set from the report's zero
+stands apart from one set from the key's."""
+
+
+def test_a_death_is_marked_at_its_moment_on_our_track_and_names_its_card() -> None:
+    sample = a_sample(a_member(THOUSAND_SECONDS, THOUSAND_SECONDS))
+    timeline = build_timeline(
+        THOUSAND_SECONDS, sample, PRESENT, (a_death(804_000, "death-3"),)
+    )
+
+    (mark,) = timeline.deaths
+    assert round(mark.x, 6) == round(TRACK_X0 + (TRACK_X1 - TRACK_X0) * 0.754, 6)
+    assert mark.css_class == "k-one_shot"
+    assert mark.href == "death-3"
+    assert mark.hover == "Emberkin, 12:34, One-shot"
+
+
+def test_a_longer_reference_moves_a_death_as_it_moves_our_blocks() -> None:
+    twice = a_run(pulls=(a_pull(0, 0, 2_000_000),))
+    timeline = build_timeline(
+        THOUSAND_SECONDS, a_sample(a_member(THOUSAND_SECONDS, twice)), PRESENT,
+        (a_death(1_050_000),),
+    )
+
+    assert timeline.ours is not None
+    (block,) = timeline.ours.blocks
+    assert round(timeline.deaths[0].x, 6) == round(block.x + block.width, 6)
+
+
+def test_a_mark_stands_above_the_blocks_and_clear_of_them() -> None:
+    timeline = build_timeline(THOUSAND_SECONDS, None, PRESENT, (a_death(804_000),))
+
+    assert timeline.death_radius == DEATH_RADIUS
+    assert timeline.deaths[0].y + DEATH_RADIUS <= OURS_BASELINE_Y
+
+
+def test_a_death_outside_the_pulls_stays_on_the_track() -> None:
+    timeline = build_timeline(
+        THOUSAND_SECONDS, None, PRESENT, (a_death(10_000), a_death(1_090_000))
+    )
+
+    assert [mark.x for mark in timeline.deaths] == [TRACK_X0, TRACK_X1]
+    # The card of a death before the first pull says the same.
+    assert timeline.deaths[0].hover == "Emberkin, 0:00, One-shot"
+
+
+def test_two_deaths_of_one_instant_are_two_marks_one_over_the_other() -> None:
+    timeline = build_timeline(
+        THOUSAND_SECONDS, None, PRESENT,
+        (a_death(804_000, "death-0"), a_death(804_000, "death-1")),
+    )
+
+    first, second = timeline.deaths
+    assert (first.href, second.href) == ("death-0", "death-1")
+    assert first.x == second.x
+    assert first.y - second.y == DEATH_LIFT > 2 * DEATH_RADIUS
+
+
+def test_a_mark_is_lifted_only_where_it_would_touch_the_one_before() -> None:
+    # A second is 0.61 of a unit on this axis: thirteen of them are just under a
+    # lift, and fourteen just over.
+    def levels(*at: int) -> list[float]:
+        timeline = build_timeline(
+            THOUSAND_SECONDS, None, PRESENT, tuple(a_death(one) for one in at)
+        )
+        foot = timeline.deaths[0].y
+        return [(foot - mark.y) / DEATH_LIFT for mark in timeline.deaths]
+
+    assert levels(800_000, 813_000) == [0, 1]
+    assert levels(800_000, 814_000) == [0, 0]
+
+
+def test_marks_that_would_touch_are_lifted_and_never_out_of_the_drawing() -> None:
+    # Six deaths in five seconds, then one a minute later: under a second apart
+    # is about half a unit on this axis.
+    at = [*range(800_000, 806_000, 1_000), 866_000]
+    timeline = build_timeline(
+        THOUSAND_SECONDS, None, PRESENT, tuple(a_death(one) for one in at)
+    )
+
+    foot = timeline.deaths[0].y
+    assert [(foot - mark.y) / DEATH_LIFT for mark in timeline.deaths] == [0, 1, 2, 3, 4, 4, 0]
+    assert MOST_DEATH_LIFTS == 4
+    assert min(mark.y for mark in timeline.deaths) - DEATH_RADIUS > 0
+
+
+def test_our_caption_rises_over_lifted_marks_and_the_reference_s_stays() -> None:
+    def captions(*deaths: tuple[Death, DeathCard]) -> tuple[float, float]:
+        sample = a_sample(a_member(THOUSAND_SECONDS, THOUSAND_SECONDS))
+        timeline = build_timeline(THOUSAND_SECONDS, sample, PRESENT, deaths)
+        assert timeline.ours is not None and timeline.theirs is not None
+        return timeline.ours.caption_y, timeline.theirs.caption_y
+
+    ours, theirs = captions()
+    assert ours == OURS_BASELINE_Y
+    assert captions(a_death(804_000)) == (ours, theirs)
+    assert captions(a_death(60_000), a_death(60_000)) == (ours - DEATH_LIFT, theirs)
+
+
+def test_the_legend_explains_the_marks_only_where_there_are_some() -> None:
+    with_one = build_timeline(THOUSAND_SECONDS, None, PRESENT, (a_death(804_000),))
+
+    assert with_one.legend == f"{LONE_TIMELINE_LEGEND} {DEATHS_LEGEND}"
+    assert build_timeline(THOUSAND_SECONDS, None, PRESENT).legend == LONE_TIMELINE_LEGEND
+
+
+def test_a_withheld_timeline_marks_no_death() -> None:
+    assert build_timeline(THOUSAND_SECONDS, None, WITHHELD, (a_death(804_000),)).deaths == ()
+
+
+def test_the_report_marks_each_death_with_its_own_card() -> None:
+    """Listed out of order, as a stream may list them: a mark that took the card of its
+    place in the list would open another player's death."""
+    run = THOUSAND_SECONDS.model_copy(update={"players": (a_player(),)})
+    deaths = tuple(
+        Death(player_name=name, actor_id=actor, timestamp_ms=at_ms, killing_blow="Roar")
+        for name, actor, at_ms in (("Emberkin", 8, 804_000), ("Bríala", 9, 110_000))
+    )
+    report = build_report(
+        LoadedRun(run=run, deaths=deaths), (), a_sample(a_member(run, run)), None, a_player(),
+        None, FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
+    )
+
+    assert [(mark.href, mark.hover) for mark in report.timeline.deaths] == [
+        ("death-0", "Bríala, 1:00, Not judged"),
+        ("death-1", "Emberkin, 12:34, Not judged"),
+    ]
+    for mark, card in zip(report.timeline.deaths, report.deaths, strict=True):
+        assert mark.href == card.slug
+        assert mark.hover.startswith(card.player)
+        assert mark.hover.split(", ")[1] == card.when.split(", ")[0]
+        assert mark.css_class == f"k-{card.death_class}"
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/adapters/render/test_html_invariants.py tests/adapters/render/test_html_sections.py tests/adapters/render/test_timeline_deaths_html.py tests/domain/report/test_build_timeline.py <pinned> -q`
Expected: 8 errors at collection: the tests import names the code does not have yet.

- [ ] **Step 3: Write the marks**

Change `src/wowperf/adapters/render/_summary.html.j2`:

```diff
diff --git a/src/wowperf/adapters/render/_summary.html.j2 b/src/wowperf/adapters/render/_summary.html.j2
index 0ba5ac16..602c1a2a 100644
--- a/src/wowperf/adapters/render/_summary.html.j2
+++ b/src/wowperf/adapters/render/_summary.html.j2
@@ -40,7 +40,7 @@ never be summed.</p>
   {% endfor %}
   {% for track in [report.timeline.ours, report.timeline.theirs] %}
   {% if track %}
-  <text class="track-label" x="{{ report.timeline.caption_x }}" y="{{ track.baseline_y }}"
+  <text class="track-label" x="{{ report.timeline.caption_x }}" y="{{ track.caption_y }}"
         dy="{{ report.timeline.caption_dy }}">{{ track.caption }}</text>
   {% for block in track.blocks %}
   <rect x="{{ block.x }}" y="{{ track.baseline_y }}" width="{{ block.width }}"
@@ -50,6 +50,9 @@ never be summed.</p>
   {% endfor %}
   {% endif %}
   {% endfor %}
+  {% for death in report.timeline.deaths %}
+  <a class="death-mark {{ death.css_class }}" href="#{{ death.href }}"><title>{{ death.hover }}</title><circle cx="{{ death.x }}" cy="{{ death.y }}" r="{{ report.timeline.death_radius }}"></circle></a>
+  {% endfor %}
 </svg>
 {% endif %}
 
```

Change `src/wowperf/adapters/render/deaths.css.j2`:

```diff
diff --git a/src/wowperf/adapters/render/deaths.css.j2 b/src/wowperf/adapters/render/deaths.css.j2
index 1916dd82..d7365d3c 100644
--- a/src/wowperf/adapters/render/deaths.css.j2
+++ b/src/wowperf/adapters/render/deaths.css.j2
@@ -11,6 +11,10 @@
 .death-crumb { color: var(--ink-dim); font-size: 14px; margin: 0 0 6px; }
 .death-kind { color: var(--ink); font-weight: 700; white-space: nowrap; }
 .death-kind .swatch { background: var(--kind); margin-right: 6px; }
+/* A death on a key's aligned timeline, which links to its card. */
+.death-mark circle { fill: var(--kind); }
+.death-mark:hover circle, .death-mark:focus-visible circle { stroke: var(--ink); stroke-width: 1.5; }
+.death-mark:focus-visible { outline: none; }
 .death-card > h3 { font-size: 22px; margin: 0 0 8px; }
 .death-card > h3 small { color: var(--ink-dim); font-size: 15px; font-weight: 400; margin: 0 6px; }
 .death-card h4 { font-size: 15px; margin: 22px 0 10px; }
```

Change `src/wowperf/domain/report/build.py`:

```diff
diff --git a/src/wowperf/domain/report/build.py b/src/wowperf/domain/report/build.py
index 35877987..a1ab37e5 100644
--- a/src/wowperf/domain/report/build.py
+++ b/src/wowperf/domain/report/build.py
@@ -9,7 +9,7 @@ from wowperf.domain.comparison.measures import PlayerMeasures
 from wowperf.domain.comparison.sample import SpeedSample
 from wowperf.domain.findings import Finding
 from wowperf.domain.model import LoadedRun, Player
-from wowperf.domain.report.deaths import build_deaths, death_methods
+from wowperf.domain.report.deaths import build_deaths, carded_deaths, death_methods
 from wowperf.domain.report.figures import Figure
 from wowperf.domain.report.finding_tooltip import tooltips_by_finding_id
 from wowperf.domain.report.frame import (
@@ -196,7 +196,10 @@ def build_report(
         opening=build_opening(figures, note),
         ledger_decomposition=ledger_decomposition,
         summary_pointers=summary_pointers,
-        timeline=build_timeline(loaded.run, speed, timeline_section),
+        timeline=build_timeline(
+            loaded.run, speed, timeline_section,
+            tuple(zip(carded_deaths(loaded.deaths), deaths, strict=True)),
+        ),
         route=route_section,
         route_rows=placed_rows["route_rows"],
         deaths=deaths,
```

Change `src/wowperf/domain/report/deaths.py`:

```diff
diff --git a/src/wowperf/domain/report/deaths.py b/src/wowperf/domain/report/deaths.py
index 0544e3d5..881a9233 100644
--- a/src/wowperf/domain/report/deaths.py
+++ b/src/wowperf/domain/report/deaths.py
@@ -893,6 +893,15 @@ def _what_hit_table(
     )
 
 
+def carded_deaths(deaths: Sequence[Death], stop_after: Death | None = None) -> tuple[Death, ...]:
+    """The deaths a page draws a card of, in the order of its cards."""
+    return tuple(
+        death
+        for death in sorted(deaths, key=lambda d: d.timestamp_ms)
+        if stop_after is None or death_order(death) <= death_order(stop_after)
+    )
+
+
 def build_deaths(
     loaded: LoadedFight,
     defensives: Defensives,
@@ -934,12 +943,7 @@ def build_deaths(
     start_ms = loaded.window_ms[0]
     setting = "run" if loaded.has_pulls else "fight"
     cards = []
-    carded = [
-        death
-        for death in sorted(loaded.deaths, key=lambda d: d.timestamp_ms)
-        if stop_after is None or death_order(death) <= death_order(stop_after)
-    ]
-    for index, death in enumerate(carded):
+    for index, death in enumerate(carded_deaths(loaded.deaths, stop_after)):
         player = players_by_id.get(death.actor_id)
         slug = f"death-{index}"
         auras = loaded.auras_by_actor.get(death.actor_id)
```

Change `src/wowperf/domain/report/model.py`:

```diff
diff --git a/src/wowperf/domain/report/model.py b/src/wowperf/domain/report/model.py
index 93aafc61..d31ecfcd 100644
--- a/src/wowperf/domain/report/model.py
+++ b/src/wowperf/domain/report/model.py
@@ -121,25 +121,42 @@ class TimelineBlock(Frozen):
 
 
 class TimelineTrack(Frozen):
-    """One run's blocks, and the y at which they and their caption sit."""
+    """One run's blocks, the y at which they sit, and the y their caption is placed from."""
 
     caption: str
     baseline_y: float = 0.0
+    caption_y: float = 0.0
     blocks: tuple[TimelineBlock, ...] = ()
 
 
+class TimelineDeath(Frozen):
+    """One death of our run, as a mark over our track that links to its card.
+
+    `x` and `y` are the mark's centre. `css_class` names the class of the death,
+    which gives the mark its colour, and `href` is the card's slug.
+    """
+
+    x: float
+    y: float
+    css_class: str
+    href: str
+    hover: str
+
+
 class Timeline(Frozen):
     """Both runs on one elapsed-time axis. Empty tracks when the section is withheld.
 
-    Every coordinate the SVG needs lives here or on `TimelineTrack.baseline_y`
-    so the template never computes one: `tick_y1`/`tick_y2` bound the tick
-    lines, `tick_label_y` positions their text, `caption_x`/`caption_dy` place
-    each track's caption, and `block_height` is shared by every block.
+    Every coordinate the SVG needs lives here, on `TimelineTrack` or on
+    `TimelineDeath`, so the template never computes one: `tick_y1`/`tick_y2`
+    bound the tick lines, `tick_label_y` positions their text,
+    `caption_x`/`caption_dy` place each track's caption, `block_height` is
+    shared by every block and `death_radius` by every death's mark.
     """
 
     section: Section
     ours: TimelineTrack | None = None
     theirs: TimelineTrack | None = None
+    deaths: tuple[TimelineDeath, ...] = ()
     # What the marks on the blocks mean, or why only one track is drawn. Written
     # here rather than in the template because it depends on whether a reference
     # was drawable, which is a judgement the renderer must not make.
@@ -153,6 +170,7 @@ class Timeline(Frozen):
     caption_x: float = 0.0
     caption_dy: float = 0.0
     block_height: float = 0.0
+    death_radius: float = 0.0
 
 
 class DamageBar(Frozen):
```

Change `src/wowperf/domain/report/timeline.py`:

```diff
diff --git a/src/wowperf/domain/report/timeline.py b/src/wowperf/domain/report/timeline.py
index 8265f43d..bc3935d6 100644
--- a/src/wowperf/domain/report/timeline.py
+++ b/src/wowperf/domain/report/timeline.py
@@ -1,14 +1,19 @@
 # ABOUTME: Both runs on one elapsed-time axis, in viewBox units the template only prints.
 # ABOUTME: Every coordinate is computed here, so the SVG on the page decides nothing.
 
+from collections.abc import Sequence
+
 from wowperf.domain.comparison.sample import SpeedSample
+from wowperf.domain.events import Death
 from wowperf.domain.model import Run
 from wowperf.domain.report.frame import format_seconds, run_seconds, run_start_ms
 from wowperf.domain.report.model import (
+    DeathCard,
     Section,
     SectionState,
     Timeline,
     TimelineBlock,
+    TimelineDeath,
     TimelineTrack,
 )
 
@@ -60,6 +65,23 @@ OURS_BASELINE_Y = 58.0
 THEIRS_BASELINE_Y = 132.0
 """The y at which the reference track's blocks and caption sit."""
 
+DEATH_RADIUS = 3.5
+"""A death's mark: small enough to stand between our caption and our blocks."""
+
+DEATH_Y = OURS_BASELINE_Y - 4.0
+"""Where a mark's centre sits: over our blocks and just clear of them."""
+
+DEATH_LIFT = 8.0
+"""How much higher a mark is drawn that would touch an earlier one: a little over its width."""
+
+MOST_DEATH_LIFTS = 4
+"""Five marks one over the other, for a group of five that died together."""
+
+DEATHS_LEGEND = (
+    "A dot over our blocks is a death, in the colour of how it came: a click opens its card."
+)
+"""What the marks over our track are, said only where there is one."""
+
 COMPARED_TIMELINE_LEGEND = (
     "A thin outline marks a boss pull. A heavier outline marks a pack we pulled that the "
     "reference run skipped. A dashed, unfilled block is a pack the reference run pulled that "
@@ -185,7 +207,45 @@ def _timeline_caption(label: str, seconds: float, suffix: str = "") -> str:
     return f"{base}, {suffix}" if suffix else base
 
 
-def build_timeline(ours: Run, sample: SpeedSample | None, section: Section) -> Timeline:
+def _death_marks(
+    deaths: Sequence[tuple[Death, DeathCard]], scale: float, origin_ms: int
+) -> tuple[TimelineDeath, ...]:
+    """One mark per death over our track, lifted where it would touch an earlier one.
+
+    A death is set on the axis our blocks are set on, and the hover states its
+    moment as its card does. One logged before the first pull or after the last
+    is held at that end of the track, which is where the drawing stops.
+
+    A group that dies together dies within a few units of this axis, and a mark
+    lying under another could not be pointed at: each takes the lowest level
+    free at its moment, and the highest where none is.
+    """
+    marks: list[TimelineDeath] = []
+    ends: list[float] = []
+    for death, card in deaths:
+        elapsed = max(death.timestamp_ms - origin_ms, 0) / 1000
+        x = min(TRACK_X0 + elapsed * scale, TRACK_X1)
+        free = (level for level, last in enumerate(ends) if abs(x - last) >= DEATH_LIFT)
+        level = min(next(free, len(ends)), MOST_DEATH_LIFTS)
+        ends[level:level + 1] = [x]
+        marks.append(
+            TimelineDeath(
+                x=x,
+                y=DEATH_Y - level * DEATH_LIFT,
+                css_class=f"k-{card.death_class}",
+                href=card.slug,
+                hover=f"{card.player}, {format_seconds(elapsed)}, {card.class_label}",
+            )
+        )
+    return tuple(marks)
+
+
+def build_timeline(
+    ours: Run,
+    sample: SpeedSample | None,
+    section: Section,
+    deaths: Sequence[tuple[Death, DeathCard]] = (),
+) -> Timeline:
     """Both runs on one elapsed-time axis, scaled so the longer one fills the width.
 
     The space between blocks is travel. That is why this layout exists: a
@@ -205,6 +265,10 @@ def build_timeline(ours: Run, sample: SpeedSample | None, section: Section) -> T
     else ran this keystone level; withholding them because no reference was
     comparable would hide a fact to protect a comparison that was never needed
     to state it. `legend` then says why the second track is missing.
+
+    `deaths` are our run's, each with the card the page draws of it, oldest
+    first: this function places them and reads nothing else of them. Our
+    caption rises over the marks where some are lifted into its line.
     """
     if section.state is SectionState.WITHHELD:
         return Timeline(section=section, width=TIMELINE_WIDTH, height=TIMELINE_HEIGHT)
@@ -244,6 +308,7 @@ def build_timeline(ours: Run, sample: SpeedSample | None, section: Section) -> T
                 ),
             ),
             baseline_y=THEIRS_BASELINE_Y,
+            caption_y=THEIRS_BASELINE_Y,
             blocks=_blocks(
                 member.run,
                 _unmatched_packs(member.run, member.alignment.only_theirs, "skipped"),
@@ -253,15 +318,22 @@ def build_timeline(ours: Run, sample: SpeedSample | None, section: Section) -> T
             ),
         )
 
+    marks = _death_marks(deaths, scale, run_start_ms(ours))
+    highest_lift = DEATH_Y - min((mark.y for mark in marks), default=DEATH_Y)
+    legend = COMPARED_TIMELINE_LEGEND if theirs_track else LONE_TIMELINE_LEGEND
+
     return Timeline(
         section=section,
         ours=TimelineTrack(
             caption=_timeline_caption("Ours", our_seconds),
             baseline_y=OURS_BASELINE_Y,
+            caption_y=OURS_BASELINE_Y - highest_lift,
             blocks=_blocks(ours, our_kinds, scale, run_start_ms(ours)),
         ),
         theirs=theirs_track,
-        legend=COMPARED_TIMELINE_LEGEND if theirs_track else LONE_TIMELINE_LEGEND,
+        deaths=marks,
+        death_radius=DEATH_RADIUS,
+        legend=f"{legend} {DEATHS_LEGEND}" if marks else legend,
         ticks=axis_ticks(longest, scale),
         width=TIMELINE_WIDTH,
         height=TIMELINE_HEIGHT,
```

- [ ] **Step 4: Write the pinned pages again**

`minimal.html`, `raid.html` and `abc123-36.html` move by the three rules of a mark in `deaths.css.j2`, and by nothing else: no pinned page draws a mark (Conflict 11). `night.html` and `progression.html` do not move.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/adapters/render/test_html_invariants.py tests/adapters/render/test_html_sections.py tests/adapters/render/test_timeline_deaths_html.py tests/domain/report/test_build_timeline.py <pinned> -q`
Expected: 329 passed

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 6: Commit**

```text
Mark each death on a key's aligned timeline

The timeline showed where the time went and not where the group died.
Each death is now a dot over our track at its moment, in the colour of
how it came, and a click opens its card. Deaths that would touch are
stacked, since a group that dies together dies within a few units of
this axis.
```

---

### Task 7: CLAUDE.md, the whole suite, and the real pages

**Files:**
- Modify: `CLAUDE.md`

- [ ] **Step 1: Say it in CLAUDE.md**

Two paragraphs change: what a death card is, in the overview of the report, and where a full card's rules live, in the paragraph on the common base.

Change `CLAUDE.md`:

```diff
diff --git a/CLAUDE.md b/CLAUDE.md
index b4e007de..73c8fa12 100644
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -265,9 +265,13 @@ Summary, Route & tempo, Deaths, Interrupts, Players, Provenance. The raid page c
 Summary, Damage, Mechanics, Deaths, Interrupts, Players, Provenance — Route & tempo replaced
 by the two axes a boss fight has in its place. The progression page carries five —
 Summary, Attempts, Repeats, Best attempt, Provenance — the night's shape rather than any one
-attempt's anatomy, which stays `raid --fight N`'s work. Each death is a recap: a
-health curve reconstructed between the player's own readings, a timeline of what hit them,
-how they came back, and every defensive, consumable and teammate external placed in one of
+attempt's anatomy, which stays `raid --fight N`'s work. Each death is a recap: how it came —
+a lethal mechanic, a one-shot, in under a second, in one to three, in over three, or not
+judged, by the rules the lab's cards read (`domain/analysis/death_kinds.py`) — a
+health curve reconstructed between the player's own readings, which never goes under nothing
+and is nothing from the killing blow on, what each ability took, a timeline of what hit them
+in which a run of heals is one row, each row a point on the curve that shows it and leads to
+it, how they came back, and every defensive, consumable and teammate external placed in one of
 seven states at the moment of death — pressed, ready, on cooldown, not judged in place of a
 ready whose base cooldown reaches before the log's first second, or never seen all run, with a
 consumable whose window reaches that far left off the card instead, and a press on the dying
@@ -356,7 +360,11 @@ the palette and the parts any page draws, and `tips.js`, the tooltip engine. It
 of the core a template of the lab can name, as `base/…`, and it holds those two files only;
 `tests/lab/test_kit.py` and `tests/adapters/render/test_base.py` hold both. What only the lab draws
 stays in its own `theme.css`, and what only the core draws in `report.css.j2`
-(`docs/plans/2026-12-25-common-page-base-design.md`).
+(`docs/plans/2026-12-25-common-page-base-design.md`). Every panel of a page sits in one box,
+which the engine places, and a host names one panel or several, shown in the order named. What
+only a full death card draws is in `deaths.css.j2` and `deaths.js.j2`, which a night page whose
+cards are all trimmed leaves out: that page is held to a byte budget
+(`tests/adapters/render/test_night_html_invariants.py`).
 
 The lab reads any boss with no file and no code of its own. What only one boss has is a mechanic: a
 table of its own in the boss's file, and a folder under `src/wowperf/lab/mechanics/` that provides
```

- [ ] **Step 2: Run everything offline**

Run: `uv run pytest -n auto --dist worksteal -q`
Expected: 7,360 passed.

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 3: Commit**

```text
Describe the common death card in CLAUDE.md

The overview said what a death card was before it gained its class,
its table and its points, and said that everything only the core draws
is in one sheet. Both are now false.
```

- [ ] **Step 4: Read the cards on real pages, from the cache**

No request is made in this step. Pick, among the files under `out/`, a key and a raid pull whose answers are all in `cache/`, and write their pages to a scratch folder with a client that refuses every query (replace `wowperf.cli.build_client` by a class whose `execute` raises and whose `rate_limit` returns a full budget, and call the command through `typer.testing.CliRunner`). A command that needs an answer the cache does not hold fails there and spends nothing: take another.

Open the pages at 1280 pixels, dark then light, served over `uv run python -m http.server` and not as local files, and check on one card of each:

- the curve stays pinned from the first row of its events to the last;
- hovering a point shows its panels, and a point of several events shows each;
- a click on a point opens the folded list where it is shut, lands on the row and marks it;
- hovering a row lights its marker, and a press its window;
- the line is whole and ends at nothing at the death.

Report, as counts and with no name: how often each class occurred, how many cards drew « What hit », the rows a card lists (least, median, most), and how many cards have the line at nothing before the killing blow. The figures of this plan's header are what the trial counted on 17 keys.

- [ ] **Step 5: The live run, on the owner's word**

Design §9, and CLAUDE.md's rule that a new judgement is not done until a live run has exercised it. Ask the owner before spending anything, with the cost: a compared key read cold cost 103 points on 2026-12-26.

One compared key, cold or from the cache where its references are still there: `uv run wowperf analyze <url>`. On its page, read the aligned timeline beside a real reference track: every death has a mark over our track, none touches another, and each opens its card. Report how often each class occurred, and say plainly whether « Not judged » did.

Then, with the owner's word again, the end-to-end tests: `uv run pytest -m e2e`.

---

## What this leaves out

- **The card on a lab night page** is pull request 3 (design §6): the stored life after a hit, the other healers, the schema's version 9.
- **The life read from the hits on the core's pages** (design §3, 2, and §7).
- **A link from outside to a card of a night's pull that is not shown** (Conflict 13).
- **The raider's page is not written the same twice** (issue #131).
- **Rough edges seen in the browser and left as they are:**
  - the pinned curve takes about 290 of a 900-pixel window;
  - two presses whose windows overlap read as one bar under the plot;
  - two icons can still overlap after three lifts;
  - a tooltip of several panels can be taller than the plot and cover the legend;
  - the line can rise in its last step where a heal shares the killing blow's instant, before it drops at the death;
  - the right column is empty beside a long list of events;
  - a click on a point whose row is already the page's address does not open a list shut by hand since;
  - `HEALER_LANDED` says the heals are named by caster, which is true of a run's panel and not of its row.
- **Phones.** Desktop first, by the owner's word of 2026-12-25: under 1000 pixels the two columns are one, and nothing else was looked at.
