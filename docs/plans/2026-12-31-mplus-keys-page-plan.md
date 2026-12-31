# A base of Mythic+ keys, slice 3: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `wowperf keys page <character-url>` writes one page, in French, where each of a character's keys stands beside the range and the median of their two samples, for every measure the core compares and five of the whole key.

**Architecture:** A load fills one more table, `measures`: each key of a character against each sample, by the core's own `comparison_measures` (`measure.py`). The page reads the base alone: rows (`page_rows.py`), a pure view model that decides what stands out and what is not counted (`page_model.py`), and templates over the common base (`pages/`). One drawing a row, one column a key in the order played, serves both "where they stand" and "what changed".

**Tech Stack:** Python 3.12, DuckDB, Pydantic, Jinja2, Typer, pytest with xdist. No new dependency.

**Spec:** `docs/plans/2026-12-30-mplus-keys-base-design.md`, sections 6, 8, 11 and 12. This plan builds its slice 3, less the note (below), and no other.

**Where this code comes from.** Every block below was built in a throwaway branch cut from `main` at `13a03630` and cut in tasks. The lint, the type check and the tests of each task pass at the end of that task. The guards of the code were then broken one by one in a copy, 38 of them and 20 more after the last changes, and a test was added or written again for each that none noticed. The trial ran on a private copy of the owner's keys, 20 of theirs and 150 of their samples: all 170 load, and the table gives the same counts as a separate computation over the same answers. The page was read at 1440 pixels, without a table overflowing. What it was not run on: the live test of task 4, whose addition no run has read yet, and a guest's keys.

## Global Constraints

- **One pull request**, on a branch cut from `main`. Tasks in order: each needs the ones before.
- **Nothing reaches Warcraft Logs, a bucket, `lab-data/` or `keys-data/`** but where task 5 says so. No test of the offline suite does.
- `uv` only. Before anything: `uv sync`. In Git Bash, `export PYTHONUTF8=1`.
- Read `.claude/rules/code.md` and `.claude/rules/keys.md` before touching `src/` or `tests/`, and `.claude/rules/lab.md` for task 1. A subagent may not load them by itself: name them in its brief.
- To apply a block, save it to a file and `git apply` it, or edit by hand. Read it either way: it is the change under review. Where a block does not apply because `main` moved, the block says what to write, and the tests say whether it is right.
- Every code file opens on two `ABOUTME: ` lines. Lines of code are 100 characters at most.
- No real character name in `tests/`: `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` alone. No real character is named in a document or a commit either.
- A **party** is the five people of a key; a **sample** is players a comparison draws on. Never "group" for either. In the page's French, `le groupe` is the five of a key.
- The page names no teammate and no player of a sample. It gives no verdict on progress.
- No figure is computed in a template, and every figure stands under a badge: `mesuré`, `dérivé`.
- The page loads its icons and nothing else, and has one inline script, `base/tips.js`.
- The lab and the keys never import each other, and the core imports neither (`tests/test_boundaries.py`).
- `CLAUDE.md` stays under 24,000 bytes (`tests/test_claude_md.py`): it ends this plan 6 bytes below.
- Commit messages in plain ASCII English, imperative mood, no prefix; the body says why. Never `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`. Stage files by name.
- The check of every task, all clean before its commit: `uv run ruff check .`, `uv run mypy`, and the tests the task names. The whole suite, `uv run pytest -q -n auto --dist worksteal`, before the pull request.

## What this plan settles against the design

- **The page's figures are a table, `measures`, filled by a load** and not computed by the page. The raw answers of a key take about 0.3 s to read, and a page would read 170 of them. The table is asked about by `keys query` too. A load measures again only what changed. The base goes to schema 3, so it is rebuilt once: `keys-data/keys.duckdb` deleted by hand, then `keys load`, offline.
- **One drawing serves parts 1 and 2 of section 8.** A row a measure, a strip a sample, a column a key in the order played: where a key stands and what changed are read in the same place, against the same scale.
- **What is set in front is a rule, and is said on the page**: out of the sample's range on one same side in half of the counted keys at least, over five keys or more. Everything else is folded and nothing is left out.
- **A key is counted on a cast or a buff only where eight players in ten have it.** The range is over those who have it alone, and for a cast three times at least, so with few of them it says nothing of the sample. On the owner's keys, casts that fewer than eight players had put 89 keys of 244 under the range, and the others 175 of 1,197. Without the rule, seven more casts would be set in front, and one fewer.
- **The page reads the range, and not the core's verdict**, which says `level` for nearly every buff. The verdict only says what is not judged.
- **Five figures of the whole key are measured here**, since no comparison of the core holds them: the character's deaths and the party's, interrupts, item level, and the length, which is there only where every key is of one level.
- **Talents are not a measure**: Warcraft Logs gives them as one code. The page gives, per dungeon, the code most of the `best` sample shares, how many play it, and whether it is the character's.
- **Enemy forces are not compared.** On real keys done in time the count reached stays under the count required, so the field does not say what its name says.
- **What was not read is on each key's own line**, with why. A dungeon without a public log is not on the page: the base knows only the keys kept, and `keys add` counts the others.
- **A dungeon goes by the board's name.** A log may name it after its bosses.
- **The note, and the points judged from it, are a pull request of their own.** Its points name measures of this page, which the owner has not read yet, and are judged on keys not played yet. Section 8 asks for them, so slice 3 is done only with it.

## The files

| File | Task | What it is responsible for |
| --- | --- | --- |
| `src/wowperf/adapters/render/icons.py` | 1 | (changed) the icon rules of a page that draws each icon many times, taken from the lab |
| `src/wowperf/keys/measure.py` | 2 | one key against a sample, as rows |
| `src/wowperf/keys/tables.py`, `load.py` | 2 | (changed) the table `measures`, and what a load fills of it |
| `src/wowperf/keys/page_rows.py` | 3 | what a page reads of the base |
| `src/wowperf/keys/page_model.py` | 3 | what stands out, what is not counted, where each mark goes, every figure written out |
| `src/wowperf/keys/pages/` | 4 | the templates, the theme and their environment |
| `src/wowperf/cli.py`, the gate, the documents | 4 | `keys page`, and what is written of it |

---

### Task 1: The icon rules in the core

**Files:**
- Modify: `src/wowperf/adapters/render/icons.py`, `src/wowperf/lab/pages/render.py`
- Test: `tests/lab/test_kit.py`


**Interfaces:**
- Consumes: `CDN_BASE` of `adapters/render/icons.py`.
- Produces, in `adapters/render/icons.py`: `icon_name(address: str) -> str`; `with_icon_rules(html: str) -> str`; `DRAWN_ICON`. The lab imports them from there; what they do does not change.


- [ ] **Step 1: Point the lab's tests at the core**

````diff
diff --git a/tests/lab/test_kit.py b/tests/lab/test_kit.py
index 50185ae4..7f4b8dfa 100644
--- a/tests/lab/test_kit.py
+++ b/tests/lab/test_kit.py
@@ -13,7 +13,7 @@ from tests.lab.mechanics.marks.mechanic import plug_marks
 from tests.lab.page_rules import MEASURING, assert_self_contained
 from tests.lab.test_boss_model import LIVES, two_nights
 from wowperf.adapters.render.html import BASE_DIR, TEMPLATE_DIR
-from wowperf.adapters.render.icons import CDN_BASE, CdnIcons
+from wowperf.adapters.render.icons import CDN_BASE, CdnIcons, with_icon_rules
 from wowperf.lab.boss_model import (
     ColumnTone,
     LevelColumn,
@@ -27,7 +27,7 @@ from wowperf.lab.figures import Badge, Spread
 from wowperf.lab.glossary import NO_GLOSSARY, Glossary
 from wowperf.lab.mechanics import MECHANICS
 from wowperf.lab.nights import Night, Tone
-from wowperf.lab.pages.render import PAGES_DIR, environment, with_icon_rules
+from wowperf.lab.pages.render import PAGES_DIR, environment
 from wowperf.lab.reach import Outcome
 from wowperf.lab.spell_facts import MobFacts, SpellFacts, mob_tips, spell_tips
 
````

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/lab/test_kit.py`
Expected: FAIL, an `ImportError`: `with_icon_rules` is not in `wowperf.adapters.render.icons`.

- [ ] **Step 3: Write the code**

The keys draw icons as the lab does, and neither may import the other. The three names move as they are.

````diff
diff --git a/src/wowperf/adapters/render/icons.py b/src/wowperf/adapters/render/icons.py
index 2f9ae36f..d805df4e 100644
--- a/src/wowperf/adapters/render/icons.py
+++ b/src/wowperf/adapters/render/icons.py
@@ -60,3 +60,26 @@ class CdnIcons:
             return None
         name = icon_filename(raw)
         return None if name is None else CDN_BASE + name
+
+
+DRAWN_ICON = re.compile(r'<i class="ic i-([a-z0-9_-]+)"></i>')
+"""An icon as the kit's `icon` draws it. No text of a page can look like one: it is escaped."""
+
+
+def icon_name(address: str) -> str:
+    """The name of the icon at an address `CdnIcons` gave: its file's, without the extension."""
+    return address.removeprefix(CDN_BASE).removesuffix(".jpg")
+
+
+def with_icon_rules(html: str) -> str:
+    """The page with, at the end of its style, the address of each icon it draws, once.
+
+    A page draws some icons hundreds of times, so each use is a class named after the icon. The
+    icons are read from the page as drawn, which alone knows them all: its sections come from
+    many models, and a list kept beside them could miss one or name one that no section draws.
+    """
+    rules = "".join(
+        f".i-{name}{{background-image:url({CDN_BASE}{name}.jpg)}}\n"
+        for name in sorted(set(DRAWN_ICON.findall(html)))
+    )
+    return html.replace("</style>", f"{rules}</style>", 1)
diff --git a/src/wowperf/lab/pages/render.py b/src/wowperf/lab/pages/render.py
index efac7968..29b86400 100644
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -1,7 +1,6 @@
 # ABOUTME: The lab's page environment: Jinja over the lab's own and each mechanic's templates.
 # ABOUTME: Escaping on; one theme, one tooltip script, and the kit's French macros.
 
-import re
 from functools import cache
 from pathlib import Path
 from typing import Any
@@ -10,7 +9,7 @@ from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, St
 
 from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
 from wowperf.adapters.render.html import BASE_DIR
-from wowperf.adapters.render.icons import CDN_BASE
+from wowperf.adapters.render.icons import icon_name, with_icon_rules
 from wowperf.lab import mechanics
 from wowperf.lab.boss_life_model import LIFE_RULES, BossLifeView
 from wowperf.lab.boss_model import BossPage
@@ -37,29 +36,6 @@ from wowperf.lab.timeline_view import TimelineView
 
 PAGES_DIR = Path(__file__).parent
 
-DRAWN_ICON = re.compile(r'<i class="ic i-([a-z0-9_-]+)"></i>')
-"""An icon as the kit's `icon` draws it. No text of a page can look like one: it is escaped."""
-
-
-def icon_name(address: str) -> str:
-    """The name of the icon at an address `CdnIcons` gave: its file's, without the extension."""
-    return address.removeprefix(CDN_BASE).removesuffix(".jpg")
-
-
-def with_icon_rules(html: str) -> str:
-    """The page with, at the end of its style, the address of each icon it draws, once.
-
-    A page draws some icons hundreds of times, so each use is a class named after the icon. The
-    icons are read from the page as drawn, which alone knows them all: its sections come from
-    many models, and a list kept beside them could miss one or name one that no section draws.
-    """
-    rules = "".join(
-        f".i-{name}{{background-image:url({CDN_BASE}{name}.jpg)}}\n"
-        for name in sorted(set(DRAWN_ICON.findall(html)))
-    )
-    return html.replace("</style>", f"{rules}</style>", 1)
-
-
 def environment() -> Environment:
     """The environment for the mechanics plugged in now, made once for each list of them."""
     return _environment(mechanics.MECHANICS)
````

- [ ] **Step 4: Run the checks**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/lab/test_kit.py tests/adapters/render tests/test_boundaries.py`
Expected: all pass. No page of the lab changes by a byte: the functions are the same.

- [ ] **Step 5: Commit**

```bash
git add tests/lab/test_kit.py \
  src/wowperf/adapters/render/icons.py \
  src/wowperf/lab/pages/render.py
git commit -F - <<'MESSAGE'
Move the rules of a page's icons to the core

A page of Mythic+ keys draws each icon many times, as the lab's do, and the
two components never import each other. One implementation serves both.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 2: The measures of a key beside a sample

**Files:**
- Create: `src/wowperf/keys/measure.py`, `tests/keys/compared.py`
- Modify: `src/wowperf/keys/tables.py`, `src/wowperf/keys/load.py`, `src/wowperf/cli.py`
- Test: `tests/keys/test_measures.py`, `tests/keys/test_measure_rows.py`, `tests/keys/test_keys_cli.py`


**Interfaces:**
- Consumes: `comparison_measures(ours, subjects) -> dict[str, PlayerMeasures]`, `ComparisonSubject`, `ParseMember`, `ParseSample`, `key_debuffs` of `domain/comparison/`; `read_key`, `KeyStreams` of `keys/streams.py`; the views `runs` and the tables `samples`, `reference_keys`.
- Produces: `are_comparable(own_level: int, sample_level: int) -> bool`; `Reader(streams, actor_id)`, with `level`, `figures`, `member`; `measure_rows(ours: KeyStreams, actor_id: int, sample: Sequence[Reader], groups: AuraGroups) -> list[Row]`; the table `measures` (`report_code`, `fight_id`, `region`, `realm`, `name`, `zone_id`, `encounter_id`, `spec`, `kind`, `family`, `ability_id`, `measure`, `icon`, `ours`, `their_median`, `their_low`, `their_high`, `players`, `verdict`); `SCHEMA_VERSION = 3`; `LoadSummary.unmeasured`. `family` is `boss`, `trash`, `buff`, `debuff`, `stat` or `key`; the measures of `key` are `deaths`, `party deaths`, `interrupts`, `minutes`, `item level`.
- Produces, in the tests: `ComparedApi(casts, levels, encounters)`, `OWN`, `EARLIER`, `PLAYED`, `the_character(*keys)`, `the_sample(*keys, kind)`, `fetched(root, api)`.


- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/compared.py b/tests/keys/compared.py
new file mode 100644
index 00000000..9b2bd680
--- /dev/null
+++ b/tests/keys/compared.py
@@ -0,0 +1,80 @@
+# ABOUTME: A character's keys beside a sample, for the tests of the measures and of the page.
+# ABOUTME: One report of long keys, where each key's player casts as often as the test says.
+
+from pathlib import Path
+from typing import Any
+
+from tests.keys.fixture import CODE, HOUR_MS, MAGE, WARRIOR, WHEN, KeysApi, a_sample, fight, no_wait
+from tests.keys.fixture import files_under as files_under
+from wowperf.keys.fetch import fetch_keys
+from wowperf.keys.people import KeyId, Person
+from wowperf.keys.samples import Kind, Sample
+
+OWN, EARLIER = KeyId(CODE, 2), KeyId(CODE, 1)
+"""The character's keys: the second is a day's first, played an hour before the other."""
+
+PLAYED = tuple(KeyId(CODE, number) for number in (11, 12, 13, 14))
+"""The keys of the players of the samples."""
+
+PACK_MS, BOSS_MS = 90_000, 120_000
+
+
+def long_fight(fight_id: int, level: int, encounter_id: int = 12660) -> dict[str, Any]:
+    """A key with one pack of a minute and a half and one boss of two minutes, which starts as
+    many hours into the report as its number."""
+    start = fight_id * HOUR_MS
+    found = {**fight(fight_id, start, level), "encounterID": encounter_id}
+    pack, boss = found["dungeonPulls"]
+    found["dungeonPulls"] = [
+        {**pack, "startTime": start + 1_000, "endTime": start + 1_000 + PACK_MS},
+        {**boss, "startTime": start + 200_000, "endTime": start + 200_000 + BOSS_MS},
+    ]
+    return found
+
+
+class ComparedApi(KeysApi):
+    """The fixture's API over long keys. `casts` is how often each key's two players cast ability
+    100 on the boss, and as often on the pack; five times where it says nothing."""
+
+    def __init__(self, casts: dict[int, int] | None = None, levels: dict[int, int] | None = None,
+                 encounters: dict[int, int] | None = None) -> None:
+        super().__init__()
+        self.casts = casts or {}
+        keys = [OWN, EARLIER, *PLAYED]
+        self.fights = [
+            long_fight(
+                key.fight_id, (levels or {}).get(key.fight_id, 16),
+                (encounters or {}).get(key.fight_id, 12660),
+            )
+            for key in sorted(keys)
+        ]
+
+    def answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
+        if name != "Casts":
+            return super().answer(name, variables)
+        fight_id = int(variables["fightId"])
+        start, count = fight_id * HOUR_MS, self.casts.get(fight_id, 5)
+        rows = [
+            {"type": "cast", "sourceID": source, "abilityGameID": 100,
+             "timestamp": start + since + 1_000 * place, "targetID": 702}
+            for since in (2_000, 201_000) for place in range(count) for source in (MAGE, WARRIOR)
+        ]
+        return {"reportData": {"report": {"events": {
+            "data": sorted(rows, key=lambda row: int(str(row["timestamp"]))),
+            "nextPageTimestamp": None,
+        }}}}
+
+
+def the_character(*keys: KeyId) -> Person:
+    return Person("eu", "argent-dawn", "Emberkin", "mine", WHEN.date(), {47: keys or (OWN,)})
+
+
+def the_sample(*keys: KeyId, kind: Kind = "level", **fields: Any) -> Sample:
+    return a_sample(*(keys or PLAYED), kind=kind, **fields)
+
+
+def fetched(root: Path, api: KeysApi) -> None:
+    """Every key of the report, whole, in the raw store under `root`."""
+    keys = [KeyId(CODE, one["id"]) for one in api.fights]
+    found = fetch_keys(api.client(), files_under(root), keys, sleep=no_wait, now=lambda: WHEN)
+    assert set(found.here) == set(keys)
diff --git a/tests/keys/test_keys_cli.py b/tests/keys/test_keys_cli.py
index e81ce9b6..2dcae700 100644
--- a/tests/keys/test_keys_cli.py
+++ b/tests/keys/test_keys_cli.py
@@ -304,6 +304,27 @@ def test_a_key_of_a_sample_alone_is_loaded_by_an_add_and_by_a_load(api: KeysApi)
     assert keys("query", drawn).stdout == f"fight_id,keystone_level\n{FIRST},16\n"
 
 
+def test_a_player_whose_answers_are_damaged_since_is_named_by_the_add_that_compares(
+    api: KeysApi,
+) -> None:
+    theirs = [KeyId(CODE, number) for number in (50, 51, 52)]
+    api.fights += [
+        fight(one.fight_id, (2 + place) * HOUR_MS, 16) for place, one in enumerate(theirs)
+    ]
+    keys("add", CHARACTER_URL, "--level", "15")
+    write_samples(Path("keys-data/samples.json"), [a_sample(*theirs)])
+    stored = files_under(Path("keys-data"))
+    fetch_keys(api.client(), stored, theirs)
+    assert "4 keys loaded" in keys("load").output
+    (stored.directory(CODE, 50) / "Casts.json.gz").write_bytes(b"not gzip")
+
+    added = keys("add", CHARACTER_URL, "--level", "16")
+
+    assert added.exit_code == 0, added.output
+    said = plain(added.stderr)
+    assert f"{CODE}/50 is in the base and could not be read again to be compared: " in said
+
+
 def test_a_closing_quota_read_that_fails_keeps_what_was_fetched(
     api: KeysApi, monkeypatch: pytest.MonkeyPatch
 ) -> None:
diff --git a/tests/keys/test_measure_rows.py b/tests/keys/test_measure_rows.py
new file mode 100644
index 00000000..50bd82c2
--- /dev/null
+++ b/tests/keys/test_measure_rows.py
@@ -0,0 +1,197 @@
+# ABOUTME: The buffs, debuffs, statistics and whole-key figures of one key beside a sample.
+# ABOUTME: Built by hand from the core's own types, where a fetched key would hide which is which.
+
+from typing import Any
+
+import pytest
+
+from tests.domain.comparison.test_enemy_lives import (
+    BOSS_GAME,
+    DOT,
+    OTHER,
+    PLAYER,
+    PULLS,
+    a_log,
+    applied,
+    died,
+    removed,
+)
+from wowperf.domain.aura_groups import AuraGroups
+from wowperf.domain.auras import Aura, AuraBand, PlayerAuras
+from wowperf.domain.debuffs import DebuffLog
+from wowperf.domain.loadout import Loadout, StatBlock
+from wowperf.domain.model import LoadedRun, Player, Run
+from wowperf.keys.measure import Reader, measure_rows
+from wowperf.keys.streams import KeyStreams
+
+NO_GROUPS = AuraGroups()
+FIGHT_MS = (0, 100_000)
+FLASK, FLASK_TWIN, STANCE = 900, 901, 902
+
+
+def carrying(actor_id: int, **up: int) -> PlayerAuras:
+    """What a player carried, by the aura's name, each from the start for so many seconds."""
+    ids = {"Flask": FLASK, "Twin": FLASK_TWIN, "Stance": STANCE}
+    return PlayerAuras(actor_id=actor_id, on_self=tuple(
+        Aura(
+            ability_id=ids[name], name=name, total_uptime_ms=seconds * 1_000, uses=1,
+            bands=(AuraBand(start_ms=0, end_ms=seconds * 1_000),),
+        )
+        for name, seconds in up.items()
+    ))
+
+
+def rotting(seconds: int, source: int = PLAYER) -> DebuffLog:
+    """One enemy that lives forty seconds under a teammate's plague, and under `source`'s for so
+    many of them. The boss of the fixture's pulls lives another minute, under none."""
+    return a_log(
+        applied(10_000, source=99), removed(50_000, source=99),
+        applied(10_000, source=source), removed(10_000 + seconds * 1_000, source=source),
+        deaths=(died(50_000),),
+    )
+
+
+def a_key(
+    auras: tuple[PlayerAuras, ...] = (), debuffs: DebuffLog | None = None, haste: int = 0,
+    item_level: int = 320, icons: tuple[tuple[int, str], ...] = (),
+) -> KeyStreams:
+    """A key of two players, whose second has another item level and all their ratings in
+    mastery."""
+    def player(actor_id: int, name: str, level: int, stats: StatBlock) -> Player:
+        return Player(
+            actor_id=actor_id, name=name, class_name="DeathKnight", spec="Blood",
+            item_level=level, loadout=Loadout(stats=stats),
+        )
+
+    return KeyStreams(
+        loaded=LoadedRun(
+            run=Run(
+                report_code="own", fight_id=1, encounter_id=BOSS_GAME, dungeon_name="Den",
+                keystone_level=18, keystone_time_ms=1_800_000, keystone_bonus=1, affix_ids=(),
+                count_reached=0, count_required=0, npc_counts=(), pulls=PULLS, fight_ms=FIGHT_MS,
+                players=(
+                    player(OTHER, "Stonewake", 700, StatBlock(mastery=100)),
+                    player(
+                        PLAYER, "Emberkin", item_level, StatBlock(crit=100 - haste, haste=haste)
+                    ),
+                ),
+            ),
+            casts=(), auras=auras, ability_icons=icons,
+        ),
+        servers={}, report_start_ms=0, debuffs=debuffs, damage=None, lacking=(),
+    )
+
+
+def beside(
+    ours: KeyStreams, *theirs: KeyStreams, groups: AuraGroups = NO_GROUPS
+) -> dict[str, dict[str, Any]]:
+    """The rows by the name of their measure."""
+    rows = measure_rows(ours, PLAYER, [Reader(one, PLAYER) for one in theirs], groups)
+    assert len({one["measure"] for one in rows}) == len(rows)
+    return {one["measure"]: one for one in rows}
+
+
+def test_a_buff_is_the_share_of_the_key_it_was_on_the_player_and_not_on_a_teammate() -> None:
+    def key(seconds: int) -> KeyStreams:
+        return a_key(auras=(carrying(OTHER, Flask=99), carrying(PLAYER, Flask=seconds)))
+
+    found = beside(key(40), key(60), key(80), key(100))["Flask"]
+
+    assert (found["family"], found["ability_id"], found["players"]) == ("buff", FLASK, 3)
+    assert (found["ours"], found["their_low"], found["their_median"], found["their_high"]) == (
+        pytest.approx((0.4, 0.6, 0.8, 1.0))
+    )
+
+
+def test_a_buff_of_two_ids_the_core_reads_as_one_is_one_row() -> None:
+    ours = a_key(auras=(carrying(PLAYER, Twin=50),))
+    theirs = [a_key(auras=(carrying(PLAYER, Flask=70),))] * 3
+
+    alone = beside(ours, *theirs)["Flask"]
+    folded = beside(
+        ours, *theirs, groups=AuraGroups(groups=((FLASK, FLASK_TWIN),))
+    )["Flask"]
+
+    assert (alone["ours"], alone["verdict"]) == (0.0, "unjudged")
+    assert folded["ours"] == pytest.approx(0.5)
+
+
+def test_a_debuff_is_the_share_of_the_enemies_lives_the_player_kept_it_on() -> None:
+    found = beside(
+        a_key(debuffs=rotting(10)), *(a_key(debuffs=rotting(one)) for one in (20, 30, 40))
+    )["Blood Plague"]
+
+    assert (found["family"], found["ability_id"], found["players"]) == ("debuff", DOT, 3)
+    assert (found["ours"], found["their_low"], found["their_high"]) == pytest.approx(
+        (0.1, 0.2, 0.4)
+    )
+    assert found["verdict"] != "unjudged"
+
+
+def test_a_debuff_a_teammate_s_replaced_is_not_judged() -> None:
+    # Theirs ends as ours goes on: the game keeps one of the two.
+    ours = a_log(
+        applied(10_000), removed(20_000), applied(20_000, source=OTHER),
+        removed(50_000, source=OTHER), deaths=(died(50_000),),
+    )
+
+    found = beside(a_key(debuffs=ours), *[a_key(debuffs=rotting(40))] * 3)["Blood Plague"]
+
+    assert (found["ours"], found["verdict"]) == (pytest.approx(0.1), "unjudged")
+
+
+def test_a_statistic_is_its_share_of_the_player_s_own_ratings() -> None:
+    found = beside(a_key(haste=20), a_key(haste=30), a_key(haste=40), a_key(haste=60))
+
+    haste = found["haste"]
+    assert (haste["family"], haste["ability_id"], haste["icon"]) == ("stat", None, None)
+    assert (haste["ours"], haste["their_low"], haste["their_median"], haste["their_high"]) == (
+        pytest.approx((0.2, 0.3, 0.4, 0.6))
+    )
+
+
+def test_an_item_level_the_log_does_not_give_counts_for_nobody() -> None:
+    known = [a_key(item_level=one) for one in (330, 334, 338)]
+
+    found = beside(a_key(), *known, a_key(item_level=0))["item level"]
+    assert (found["ours"], found["their_low"], found["players"]) == (320.0, 330.0, 3)
+    assert "item level" not in beside(a_key(item_level=0), *known)
+    assert "item level" not in beside(a_key(), *known[:2], a_key(item_level=0))
+
+
+def test_the_icon_of_what_only_the_sample_has_is_theirs() -> None:
+    def key(name: str, icon: str) -> KeyStreams:
+        return a_key(auras=(carrying(PLAYER, **{name: 50}),), icons=((FLASK, icon),))
+
+    theirs = [key("Flask", "theirs.jpg")] * 3
+
+    assert beside(key("Flask", "ours.jpg"), *theirs)["Flask"]["icon"] == "ours.jpg"
+    assert beside(a_key(auras=(carrying(PLAYER, Stance=5),)), *theirs)["Flask"]["icon"] == (
+        "theirs.jpg"
+    )
+
+
+def test_the_icon_of_a_passive_buff_is_its_table_s_own() -> None:
+    def key(icon: str) -> KeyStreams:
+        carried = carrying(PLAYER, Flask=50)
+        (flask,) = carried.on_self
+        return a_key(auras=(
+            carried.model_copy(update={"on_self": (flask.model_copy(update={"icon": icon}),)}),
+        ))
+
+    assert beside(key("own.jpg"), *[key("theirs.jpg")] * 3)["Flask"]["icon"] == "own.jpg"
+    assert beside(a_key(auras=(carrying(PLAYER, Stance=5),)), *[key("theirs.jpg")] * 3)[
+        "Flask"]["icon"] == "theirs.jpg"
+
+
+@pytest.mark.parametrize("count", [0, 2])
+def test_under_three_players_there_is_no_sample(count: int) -> None:
+    # None at all where every key of a sample could not be read again.
+    assert measure_rows(a_key(), PLAYER, [Reader(a_key(), PLAYER)] * count, NO_GROUPS) == []
+
+
+def test_what_a_player_is_read_by_holds_nobody_else() -> None:
+    reader = Reader(a_key(auras=(carrying(OTHER, Flask=9), carrying(PLAYER, Flask=5))), PLAYER)
+
+    assert [one.name for one in reader.member.players] == ["Emberkin"]
+    assert reader.member.auras is not None and reader.member.auras.actor_id == PLAYER
diff --git a/tests/keys/test_measures.py b/tests/keys/test_measures.py
new file mode 100644
index 00000000..155007fb
--- /dev/null
+++ b/tests/keys/test_measures.py
@@ -0,0 +1,270 @@
+# ABOUTME: The measures of a character's keys beside their samples, as a load fills them.
+# ABOUTME: What each figure is, which keys have none, and what makes a load measure one again.
+
+from pathlib import Path
+from typing import Any
+
+import pytest
+
+from tests.keys.compared import (
+    EARLIER,
+    OWN,
+    PLAYED,
+    ComparedApi,
+    fetched,
+    files_under,
+    the_character,
+    the_sample,
+)
+from wowperf.keys import load
+from wowperf.keys.load import LoadSummary, forget_keys, load_keys
+from wowperf.keys.people import KeyId, Person
+from wowperf.keys.samples import Sample
+from wowperf.keys.streams import read_key
+from wowperf.keys.tables import open_question
+from wowperf.storage.database import records
+
+
+def loaded(
+    root: Path, people: list[Person], samples: list[Sample], keys: list[KeyId] | None = None
+) -> LoadSummary:
+    return load_keys(root / "keys.duckdb", files_under(root), people, samples, keys)
+
+
+def measures(root: Path, where: str = "true") -> list[dict[str, Any]]:
+    con = open_question(root / "keys.duckdb")
+    try:
+        return records(con, f"SELECT * FROM measures WHERE {where} ORDER BY ALL", ())
+    finally:
+        con.close()
+
+
+def compared(root: Path) -> set[tuple[int, str]]:
+    """Each key that has measures, with the sample they are beside."""
+    return {(one["fight_id"], one["kind"]) for one in measures(root)}
+
+
+def test_a_key_s_casts_stand_beside_the_median_and_the_range_of_the_sample(
+    tmp_path: Path,
+) -> None:
+    fetched(tmp_path, ComparedApi({2: 4, 11: 6, 12: 8, 13: 12, 14: 20}))
+
+    loaded(tmp_path, [the_character()], [the_sample()])
+
+    (boss,) = measures(tmp_path, "family = 'boss'")
+    # Two minutes of boss: half as many a minute as were cast.
+    assert boss == {
+        "report_code": OWN.report_code, "fight_id": OWN.fight_id, "region": "eu",
+        "realm": "argent-dawn", "name": "Emberkin", "zone_id": 47, "encounter_id": 12660,
+        "spec": "Arcane", "kind": "level", "family": "boss", "ability_id": 100,
+        "measure": "Arcane Blast", "icon": "spell_a.jpg", "ours": 2.0, "their_median": 5.0,
+        "their_low": 3.0, "their_high": 10.0, "players": 4, "verdict": "below",
+    }
+    (trash,) = measures(tmp_path, "family = 'trash'")
+    assert (trash["ours"], trash["their_low"]) == pytest.approx((4 / 1.5, 6 / 1.5))
+
+
+def test_a_player_who_cast_it_less_than_the_core_s_floor_is_in_no_median(tmp_path: Path) -> None:
+    fetched(tmp_path, ComparedApi({11: 6, 12: 8, 13: 12, 14: 2}))
+
+    loaded(tmp_path, [the_character()], [the_sample()])
+
+    (boss,) = measures(tmp_path, "family = 'boss'")
+    assert (boss["players"], boss["their_low"]) == (3, 3.0)
+
+
+def test_a_player_their_own_party_does_not_hold_is_left_out(tmp_path: Path) -> None:
+    fetched(tmp_path, ComparedApi())
+    sample = the_sample()
+    lost = sample.references[0].model_copy(update={"name": "Bríala"})
+
+    loaded(
+        tmp_path, [the_character()],
+        [sample.model_copy(update={"references": (lost, *sample.references[1:])})],
+    )
+
+    assert {one["players"] for one in measures(tmp_path)} == {3}
+
+
+def test_every_family_has_its_measures(tmp_path: Path) -> None:
+    fetched(tmp_path, ComparedApi())
+
+    loaded(tmp_path, [the_character()], [the_sample()])
+
+    found = {(one["family"], one["measure"]): one for one in measures(tmp_path)}
+    assert {family for family, _ in found} == {"boss", "trash", "key"}
+    assert {
+        name: (one["ours"], one["their_median"], one["verdict"])
+        for (family, name), one in found.items() if family == "key"
+    } == {
+        "deaths": (1.0, 0.0, None),
+        "party deaths": (1.0, 1.0, None),
+        "interrupts": (0.0, 1.0, None),
+        "minutes": (pytest.approx(1_909 / 60), pytest.approx(1_909 / 60), None),
+        "item level": (318.0, 321.0, None),
+    }
+
+
+def test_a_length_is_left_out_beside_keys_of_another_level(tmp_path: Path) -> None:
+    fetched(tmp_path, ComparedApi(levels={OWN.fight_id: 15}))
+
+    loaded(tmp_path, [the_character()], [the_sample()])
+
+    names = {one["measure"] for one in measures(tmp_path, "family = 'key'")}
+    assert names == {"deaths", "party deaths", "interrupts", "item level"}
+
+
+@pytest.mark.parametrize(
+    ("levels", "sample"),
+    [
+        ({OWN.fight_id: 14}, {}),
+        ({}, {"spec": "Fire"}),
+        ({}, {"encounter_id": 12661}),
+        ({}, {"zone_id": 48}),
+        ({}, {"realm": "hyjal"}),
+    ],
+    ids=["two levels under", "another specialisation", "another dungeon", "another season",
+         "somebody else's"],
+)
+def test_a_key_that_is_not_the_sample_s_like_has_no_measure(
+    tmp_path: Path, levels: dict[int, int], sample: dict[str, Any]
+) -> None:
+    fetched(tmp_path, ComparedApi(levels=levels))
+
+    loaded(tmp_path, [the_character()], [the_sample(**sample)])
+
+    assert measures(tmp_path) == []
+
+
+def test_a_sample_of_two_players_gives_no_measure(tmp_path: Path) -> None:
+    fetched(tmp_path, ComparedApi())
+
+    loaded(tmp_path, [the_character()], [the_sample(*PLAYED[:2])])
+
+    assert measures(tmp_path) == []
+
+
+def test_each_key_is_read_beside_each_sample(tmp_path: Path) -> None:
+    fetched(tmp_path, ComparedApi({11: 30}))
+
+    loaded(
+        tmp_path, [the_character(OWN, EARLIER)],
+        [the_sample(*PLAYED[1:]), the_sample(kind="best")],
+    )
+
+    assert compared(tmp_path) == {
+        (OWN.fight_id, "level"), (OWN.fight_id, "best"),
+        (EARLIER.fight_id, "level"), (EARLIER.fight_id, "best"),
+    }
+    highest = {
+        one["kind"]: one["their_high"]
+        for one in measures(tmp_path, f"family = 'boss' AND fight_id = {OWN.fight_id}")
+    }
+    assert highest == {"level": 2.5, "best": 15.0}
+
+
+def reads(monkeypatch: pytest.MonkeyPatch) -> list[int]:
+    """The keys read to be compared, as each is: the load's own reading comes before it."""
+    asked: list[int] = []
+    real = read_key
+
+    def read(source: Any, code: str, fight_id: int) -> Any:
+        asked.append(fight_id)
+        return real(source, code, fight_id)
+
+    monkeypatch.setattr(load, "read_key", read)
+    return asked
+
+
+def test_a_load_measures_again_only_what_changed(
+    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    fetched(tmp_path, ComparedApi())
+    people, samples = [the_character(OWN, EARLIER)], [the_sample()]
+    loaded(tmp_path, people, samples)
+    before = measures(tmp_path)
+    asked = reads(monkeypatch)
+
+    loaded(tmp_path, people, samples, [])
+
+    assert asked == []
+    assert measures(tmp_path) == before != []
+
+    loaded(tmp_path, people, samples, [EARLIER])
+
+    # Loaded, then read again beside the sample's players, whose own keys are not loaded again.
+    assert asked == [1, 11, 12, 13, 14, 1]
+    assert measures(tmp_path) == before
+
+
+def test_a_player_more_in_a_sample_measures_its_keys_again(tmp_path: Path) -> None:
+    fetched(tmp_path, ComparedApi())
+    people = [the_character()]
+    loaded(tmp_path, people, [the_sample(*PLAYED[:3])])
+    assert {one["players"] for one in measures(tmp_path)} == {3}
+
+    loaded(tmp_path, people, [the_sample()], [])
+
+    assert {one["players"] for one in measures(tmp_path)} == {4}
+
+
+def test_a_player_s_key_loaded_again_measures_every_key_beside_it(tmp_path: Path) -> None:
+    api = ComparedApi({11: 30})
+    fetched(tmp_path, api)
+    people, samples = [the_character(OWN, EARLIER)], [the_sample()]
+    loaded(tmp_path, people, samples)
+    api.casts[11] = 40
+    for one in files_under(tmp_path).directory(*PLAYED[0]).glob("*"):
+        one.unlink()
+    fetched(tmp_path, api)
+
+    loaded(tmp_path, people, samples, [PLAYED[0]])
+
+    assert [one["their_high"] for one in measures(tmp_path, "family = 'boss'")] == [20.0, 20.0]
+
+
+def test_measures_go_with_their_key_and_with_their_sample(tmp_path: Path) -> None:
+    fetched(tmp_path, ComparedApi())
+    both = [the_sample(), the_sample(kind="best")]
+    loaded(tmp_path, [the_character(OWN, EARLIER)], both)
+
+    forget_keys(tmp_path / "keys.duckdb", [the_character(OWN)], both, [EARLIER])
+    assert compared(tmp_path) == {(OWN.fight_id, "level"), (OWN.fight_id, "best")}
+
+    loaded(tmp_path, [the_character(OWN)], both[1:], [])
+    assert compared(tmp_path) == {(OWN.fight_id, "best")}
+
+    loaded(tmp_path, [], both[1:])
+    assert compared(tmp_path) == set()
+
+
+def damage(root: Path, key: KeyId) -> None:
+    (files_under(root).directory(*key) / "Casts.json.gz").write_bytes(b"not gzip")
+
+
+def test_a_player_whose_answers_are_damaged_since_is_left_out_and_named(tmp_path: Path) -> None:
+    fetched(tmp_path, ComparedApi())
+    people, samples = [the_character(OWN, EARLIER)], [the_sample()]
+    loaded(tmp_path, people, samples)
+    damage(tmp_path, PLAYED[0])
+
+    summary = loaded(tmp_path, people, samples, [OWN])
+
+    assert summary.left_out == ()
+    ((key, why),) = summary.unmeasured
+    assert key == PLAYED[0] and "Casts" in why
+    assert {one["players"] for one in measures(tmp_path, f"fight_id = {OWN.fight_id}")} == {3}
+
+
+def test_an_own_key_whose_answers_are_damaged_since_is_named_and_the_others_measured(
+    tmp_path: Path,
+) -> None:
+    fetched(tmp_path, ComparedApi())
+    people, samples = [the_character(OWN, EARLIER)], [the_sample()]
+    loaded(tmp_path, people, samples)
+    damage(tmp_path, OWN)
+
+    summary = loaded(tmp_path, people, samples, [PLAYED[0]])
+
+    assert [key for key, _ in summary.unmeasured] == [OWN]
+    assert compared(tmp_path) == {(EARLIER.fight_id, "level")}
````

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_measures.py tests/keys/test_measure_rows.py`
Expected: FAIL at collection: there is no `wowperf.keys.measure`, and a base has no table `measures`.

- [ ] **Step 3: Write the code**

Three things to know before reading it. The core finds a member of a sample by name, so each is handed over alone in their party. `_pairs` is taken before anything is removed, so that the measures of a key or a sample that goes are found. A reference's raw answers are read again when a key is compared: they weigh too much to be held for a whole load.

````diff
diff --git a/src/wowperf/cli.py b/src/wowperf/cli.py
index 66bb9c94..cff4247f 100644
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -5596,6 +5596,11 @@ def _echo_loaded(summary: KeysLoaded) -> None:
         typer.secho(
             f"{key} was loaded without {', '.join(streams)}: {COMPLETED_BY}", err=True, fg="yellow"
         )
+    for key, why in summary.unmeasured:
+        typer.secho(
+            f"{key} is in the base and could not be read again to be compared: {why}",
+            err=True, fg="yellow",
+        )
 
 
 def _echo_left(
diff --git a/src/wowperf/keys/load.py b/src/wowperf/keys/load.py
index 1804d028..41114784 100644
--- a/src/wowperf/keys/load.py
+++ b/src/wowperf/keys/load.py
@@ -1,22 +1,26 @@
 # ABOUTME: Fills the base from the raw answers, the files of people and of samples; no network.
 # ABOUTME: One key or all of them, in one transaction: a load that stops leaves the base as it was.
 
-from collections.abc import Callable, Collection, Iterable, Sequence
+from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
+from itertools import groupby
 from pathlib import Path
 from typing import NamedTuple
 
 import duckdb
 
+from wowperf.adapters.config.toml import load_aura_groups
 from wowperf.adapters.wcl.queries import HEALING_QUERY
 from wowperf.keys.draw import plain
 from wowperf.keys.judge import load_catalogue
+from wowperf.keys.measure import Reader, are_comparable, measure_rows
 from wowperf.keys.people import KeyId, Person
 from wowperf.keys.raw import COMPLETED_BY, keys_held
 from wowperf.keys.rows import key_rows
 from wowperf.keys.samples import Sample, held_by, only_references, zones_of
-from wowperf.keys.streams import UNREADABLE, read_key, why
+from wowperf.keys.streams import UNREADABLE, KeyStreams, read_key, why
 from wowperf.keys.tables import (
     KEY_TABLES,
+    MEASURE_TABLES,
     PEOPLE_TABLES,
     SAMPLE_TABLES,
     open_base,
@@ -29,11 +33,13 @@ from wowperf.storage.opening import StoreError
 
 class LoadSummary(NamedTuple):
     """What a load did: the keys it read, those it left out and why, and those it read without a
-    stream, with the streams' names."""
+    stream, with the streams' names. `unmeasured` are the keys the base holds and whose answers
+    could not be read again to compare them, and why."""
 
     loaded: tuple[KeyId, ...]
     left_out: tuple[tuple[KeyId, str], ...]
     lacking: tuple[tuple[KeyId, tuple[str, ...]], ...]
+    unmeasured: tuple[tuple[KeyId, str], ...] = ()
 
 
 def actor_of(name: str, realm: str, players: Sequence[Row]) -> int | None:
@@ -98,6 +104,112 @@ def _put_holders(con: Connection, people: Iterable[Person], samples: Iterable[Sa
         insert(con, table, columns, rows[table])
 
 
+class _Pair(NamedTuple):
+    """One key of a character's beside one sample of theirs: what the measures are of."""
+
+    report_code: str
+    fight_id: int
+    region: str
+    realm: str
+    name: str
+    zone_id: int
+    encounter_id: int
+    spec: str
+    kind: str
+
+
+_PAIR = ", ".join(_Pair._fields)
+
+
+class _Side(NamedTuple):
+    """Who one player is in one key."""
+
+    key: KeyId
+    actor_id: int
+
+
+def _pairs(con: Connection) -> dict[_Pair, tuple[_Side, frozenset[_Side]]]:
+    """Each key of a character's that can be read beside a sample of theirs: who they are in it,
+    and the sample's players the base holds."""
+    found: dict[_Pair, tuple[_Side, set[_Side]]] = {}
+    for *pair, own_level, level, actor_id, code, fight_id, their_id in con.execute(
+        "SELECT o.report_code, o.fight_id, o.region, o.realm, o.character, s.zone_id, "
+        "s.encounter_id, s.spec, s.kind, o.keystone_level, s.keystone_level, o.actor_id, "
+        "r.report_code, r.fight_id, r.actor_id "
+        "FROM runs o "
+        "JOIN samples s ON (s.region, s.realm, s.name, s.zone_id, s.encounter_id, s.spec) "
+        "= (o.region, o.realm, o.character, o.zone_id, o.encounter_id, o.spec) "
+        "JOIN reference_keys r "
+        "ON (r.region, r.realm, r.name, r.zone_id, r.encounter_id, r.spec, r.kind) "
+        "= (s.region, s.realm, s.name, s.zone_id, s.encounter_id, s.spec, s.kind) "
+        "WHERE r.actor_id IS NOT NULL"
+    ).fetchall():
+        if are_comparable(own_level, level):
+            of = _Pair(*pair)
+            own = _Side(KeyId(of.report_code, of.fight_id), actor_id)
+            found.setdefault(of, (own, set()))[1].add(_Side(KeyId(code, fight_id), their_id))
+    return {pair: (own, frozenset(theirs)) for pair, (own, theirs) in found.items()}
+
+
+def _drop_measures(con: Connection, pairs: Iterable[_Pair]) -> None:
+    for pair in pairs:
+        con.execute(
+            f"DELETE FROM measures WHERE ({_PAIR}) = ({', '.join('?' * len(pair))})", [*pair]
+        )
+
+
+def _measure(
+    con: Connection, source: Replay, before: Mapping[_Pair, object], loaded: frozenset[KeyId]
+) -> tuple[tuple[KeyId, str], ...]:
+    """Fill again the measures of each key read beside a sample whose own streams, players or
+    players' streams changed, and take out those of a key or a sample that is gone. Gives each
+    key whose answers could not be read, and why: it is left out of what it was read for.
+
+    One dungeon at a time: the streams of a sample are the heaviest thing a load holds."""
+    now = _pairs(con)
+    stale = {
+        pair for pair, sides in now.items()
+        if before.get(pair) != sides
+        or not loaded.isdisjoint({sides[0].key, *(one.key for one in sides[1])})
+    }
+    _drop_measures(con, (before.keys() - now.keys()) | stale)
+    groups = load_aura_groups()
+    failed: dict[KeyId, str] = {}
+
+    def read(key: KeyId) -> KeyStreams | None:
+        try:
+            return read_key(source, *key)
+        except UNREADABLE as error:
+            failed[key] = str(error)
+            return None
+
+    for _, of_one in groupby(
+        sorted(stale), lambda pair: (pair.encounter_id, pair.region, pair.realm, pair.name)
+    ):
+        wanted = tuple(of_one)
+        readers: dict[_Side, Reader] = {}
+        for key, sides in groupby(
+            sorted(frozenset().union(*(now[pair][1] for pair in wanted))), lambda side: side.key
+        ):
+            streams = read(key)
+            if streams is not None:
+                readers |= {side: Reader(streams, side.actor_id) for side in sides}
+        for own, pairs in groupby(
+            sorted(wanted, key=lambda pair: now[pair][0]), lambda pair: now[pair][0]
+        ):
+            streams = read(own.key)
+            if streams is None:
+                continue
+            for pair in pairs:
+                sample = [readers[side] for side in sorted(now[pair][1]) if side in readers]
+                rows = measure_rows(streams, own.actor_id, sample, groups)
+                insert(
+                    con, "measures", MEASURE_TABLES["measures"],
+                    [{**pair._asdict(), **row} for row in rows],
+                )
+    return tuple(failed.items())
+
+
 def _forget(con: Connection, keys: Collection[KeyId]) -> None:
     for table in KEY_TABLES:
         for key in keys:
@@ -113,6 +225,7 @@ def _fill(
     unhealed = only_references(people, samples)
     source = Replay(files)
     loaded, left_out, lacking = [], [], []
+    before = _pairs(con)
     if keys is None:
         for table in KEY_TABLES:
             con.execute(f"DELETE FROM {table}")
@@ -138,7 +251,8 @@ def _fill(
         if gaps:
             lacking.append((key, gaps))
     _put_holders(con, people, samples)
-    return LoadSummary(tuple(loaded), tuple(left_out), tuple(lacking))
+    unmeasured = _measure(con, source, before, frozenset(loaded))
+    return LoadSummary(tuple(loaded), tuple(left_out), tuple(lacking), unmeasured)
 
 
 def _changed[T](database: Path, change: str, act: Callable[[Connection], T]) -> T:
@@ -225,8 +339,10 @@ def forget_keys(
     again."""
 
     def forget(con: Connection) -> None:
+        before = _pairs(con)
         _forget(con, keys)
         _put_holders(con, people, samples)
+        _drop_measures(con, before.keys() - _pairs(con).keys())
 
     if database.exists():
         _changed(database, "Removing keys", forget)
diff --git a/src/wowperf/keys/measure.py b/src/wowperf/keys/measure.py
new file mode 100644
index 00000000..70d87ba3
--- /dev/null
+++ b/src/wowperf/keys/measure.py
@@ -0,0 +1,142 @@
+# ABOUTME: One key of a character against a sample: each measure of the core, as a row of the base.
+# ABOUTME: The figures and the verdicts are `domain/comparison`'s own; nothing is judged here.
+
+from collections.abc import Collection, Iterable, Sequence
+
+from wowperf.domain.aura_groups import AuraGroups
+from wowperf.domain.auras import PlayerAuras
+from wowperf.domain.comparison.key_debuffs import KeyDebuffs, key_debuffs
+from wowperf.domain.comparison.measures import PlayerMeasures, Verdict
+from wowperf.domain.comparison.reference import MAX_LEVEL_GAP
+from wowperf.domain.comparison.sample import MIN_SAMPLE_FOR_AGGREGATE, ParseMember, ParseSample
+from wowperf.domain.comparison.service import ComparisonSubject
+from wowperf.domain.comparison.spells import boss_seconds
+from wowperf.domain.comparison.statistics import median, observed_range
+from wowperf.domain.comparison.tables import comparison_measures
+from wowperf.domain.model import Player
+from wowperf.keys.streams import KeyStreams
+from wowperf.storage.database import Row
+
+
+def are_comparable(own_level: int, sample_level: int) -> bool:
+    """Whether a key may be read beside a sample: the core offers no reference further apart."""
+    return abs(own_level - sample_level) <= MAX_LEVEL_GAP
+
+
+def _auras_of(streams: KeyStreams, actor_id: int) -> PlayerAuras | None:
+    return next((one for one in streams.loaded.auras if one.actor_id == actor_id), None)
+
+
+def _debuffs_of(
+    streams: KeyStreams, actor_id: int, others: Collection[int] = ()
+) -> KeyDebuffs | None:
+    if streams.debuffs is None:
+        return None
+    return key_debuffs(streams.debuffs, streams.loaded.run.pulls, actor_id, frozenset(others))
+
+
+def _own_figures(streams: KeyStreams, actor_id: int, player: Player) -> dict[str, float]:
+    """What a key says of a player that no core comparison measures, by name."""
+    loaded = streams.loaded
+    found = {
+        "deaths": float(sum(one.actor_id == actor_id for one in loaded.deaths)),
+        "party deaths": float(len(loaded.deaths)),
+        "interrupts": float(sum(one.actor_id == actor_id for one in loaded.interrupts)),
+        "minutes": loaded.run.keystone_time_ms / 60_000,
+    }
+    if player.item_level:
+        found["item level"] = float(player.item_level)
+    return found
+
+
+def _icons(auras: PlayerAuras | None, cast: tuple[tuple[int, str], ...]) -> dict[int, str]:
+    """The icon of each ability of a key, a passive buff's too, which only its own table names."""
+    carried = {one.ability_id: one.icon for one in (auras.on_self if auras else ()) if one.icon}
+    return {**carried, **dict(cast)}
+
+
+class Reader:
+    """One player in one key, kept without the rest of its streams, which weigh far more."""
+
+    def __init__(self, streams: KeyStreams, actor_id: int) -> None:
+        run = streams.loaded.run
+        player = next(one for one in run.players if one.actor_id == actor_id)
+        self.level = run.keystone_level
+        self.figures = _own_figures(streams, actor_id, player)
+        self.member = ParseMember(
+            character_name=player.name,
+            report_code=run.report_code,
+            fight_id=run.fight_id,
+            boss_seconds=boss_seconds(run.pulls),
+            # The core finds a member by name: alone here, they cannot be taken for a namesake.
+            players=(player,),
+            casts=tuple(one for one in streams.loaded.casts if one.actor_id == actor_id),
+            auras=_auras_of(streams, actor_id),
+            ability_icons=streams.loaded.ability_icons,
+            pulls=run.pulls,
+            debuffs=_debuffs_of(streams, actor_id),
+            fight_ms=run.fight_ms,
+        )
+
+
+Figure = tuple[str, int, str, float, Sequence[float], str]
+"""A measure: its family, its ability or 0, its name, ours, the sample's, and its verdict."""
+
+
+def _judged(measures: PlayerMeasures) -> Iterable[Figure]:
+    """Each measure of the core. A debuff another player's copies replaced is not judged,
+    whatever its verdict."""
+    for family, rates in (("boss", measures.boss), ("trash", measures.trash)):
+        for one in rates:
+            yield family, one.ability_id, one.name, one.ours, one.their_rates, one.verdict
+    for buff in measures.auras:
+        up = buff.uptime
+        yield "buff", up.ability_id, up.name, up.ours, up.their_fractions, up.verdict
+    for row in measures.debuffs.rows:
+        up = row.uptime
+        verdict = Verdict.UNJUDGED if row.shared_with else up.verdict
+        yield "debuff", up.ability_id, up.name, up.ours, up.their_fractions, verdict
+    for stat in measures.stats:
+        yield "stat", 0, stat.name, stat.ours, stat.their_shares, stat.verdict
+
+
+def measure_rows(
+    ours: KeyStreams, actor_id: int, sample: Sequence[Reader], groups: AuraGroups
+) -> list[Row]:
+    """Every measure of one player's key against a sample, without whose key and which sample.
+
+    Nothing under three players: the core states no median there. A length means the same thing
+    at one key level alone, so `minutes` is there only where every key is of that level."""
+    if len(sample) < MIN_SAMPLE_FOR_AGGREGATE:
+        return []
+    loaded = ours.loaded
+    player = next(one for one in loaded.run.players if one.actor_id == actor_id)
+    subject = ComparisonSubject(
+        player=player,
+        slug="own",
+        display_name=player.name,
+        parse=ParseSample(members=tuple(one.member for one in sample)),
+        our_auras=_auras_of(ours, actor_id),
+        our_debuffs=_debuffs_of(ours, actor_id, [one.actor_id for one in loaded.run.players]),
+        aura_groups=groups,
+    )
+    icons = _icons(subject.our_auras, loaded.ability_icons)
+    for one in sample:
+        icons = {**_icons(one.member.auras, one.member.ability_icons), **icons}
+    found = list(_judged(comparison_measures(loaded, [subject])["own"]))
+    for name, figure in _own_figures(ours, actor_id, player).items():
+        known = [one.figures[name] for one in sample if name in one.figures]
+        if name == "minutes" and {one.level for one in sample} != {loaded.run.keystone_level}:
+            continue
+        if len(known) >= MIN_SAMPLE_FOR_AGGREGATE:
+            found.append(("key", 0, name, figure, known, ""))
+    rows = []
+    for family, ability_id, name, own, theirs, verdict in found:
+        low, high = observed_range(theirs)
+        rows.append({
+            "family": family, "ability_id": ability_id or None, "measure": name,
+            "icon": icons.get(ability_id), "ours": own, "their_median": median(theirs),
+            "their_low": low, "their_high": high, "players": len(theirs),
+            "verdict": str(verdict) or None,
+        })
+    return rows
diff --git a/src/wowperf/keys/tables.py b/src/wowperf/keys/tables.py
index b2e4c3de..9aed0cb4 100644
--- a/src/wowperf/keys/tables.py
+++ b/src/wowperf/keys/tables.py
@@ -10,7 +10,7 @@ from wowperf.storage.findings import FINDINGS
 from wowperf.storage.opening import Blueprint
 from wowperf.storage.question import Relation
 
-SCHEMA_VERSION = 2
+SCHEMA_VERSION = 3
 """Raised when a table's columns or what fills them change: a base of another version is refused,
 with how to rebuild it."""
 
@@ -241,7 +241,32 @@ SAMPLE_TABLES: dict[str, tuple[Column, ...]] = {
 }
 """The tables `samples.json` fills."""
 
-TABLES: Mapping[str, tuple[Column, ...]] = {**KEY_TABLES, **PEOPLE_TABLES, **SAMPLE_TABLES}
+MEASURE_TABLES: dict[str, tuple[Column, ...]] = {
+    # One measure of one key of a character's, `report_code` and `fight_id`, beside one sample.
+    # `family` is what it is of: `boss` and `trash`, casts a minute there; `buff` and `debuff`, a
+    # share of the time, from 0 to 1; `stat`, a share of the player's own ratings; `key`, a figure
+    # of the whole key. `players` counts those the median and the range are over, which for a cast
+    # or a buff are those of the sample who have it. `verdict` is the core's, NULL for a `key`.
+    "measures": (
+        *FIGHT_KEY,
+        *_SAMPLE,
+        ("family", "VARCHAR"),
+        ("ability_id", "BIGINT"),
+        ("measure", "VARCHAR"),
+        ("icon", "VARCHAR"),
+        ("ours", "DOUBLE"),
+        ("their_median", "DOUBLE"),
+        ("their_low", "DOUBLE"),
+        ("their_high", "DOUBLE"),
+        ("players", "INTEGER"),
+        ("verdict", "VARCHAR"),
+    ),
+}
+"""The table a character's keys and their samples fill together."""
+
+TABLES: Mapping[str, tuple[Column, ...]] = {
+    **KEY_TABLES, **PEOPLE_TABLES, **SAMPLE_TABLES, **MEASURE_TABLES,
+}
 
 _KEY_AND_PLAYER = """
                k.*, a.actor_id, a.class_name, a.spec, a.role, a.item_level,
@@ -282,6 +307,10 @@ NOTES = {
     "under `wanted` is one that came up short; `loaded` counts those whose key the base holds, "
     "the only ones `reference_runs` has a row for; `missing` says why the board gave "
     "no more, where it is known, and always for one that holds nobody",
+    "measures": "one row for each measure of each key of a character, beside each sample: `ours`, "
+    "and the median and the range of the sample's players; a key more than one level from its "
+    "sample, in another specialisation, or whose sample has under three keys loaded has none; "
+    "`report_code` and `fight_id` name the character's key",
     "runs": "one row for each key of each character followed: the key, who they were in it, "
     "and the deaths, their own and the party's; a key that is not loaded has no row here, and is "
     "in `people_keys` alone; `actor_id` and `own_deaths` are NULL where the party holds no one of "
````

- [ ] **Step 4: Run the checks**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/keys tests/test_boundaries.py`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add tests/keys/compared.py \
  tests/keys/test_keys_cli.py \
  tests/keys/test_measure_rows.py \
  tests/keys/test_measures.py \
  src/wowperf/cli.py \
  src/wowperf/keys/load.py \
  src/wowperf/keys/measure.py \
  src/wowperf/keys/tables.py
git commit -F - <<'MESSAGE'
Measure each key of a character beside their samples

The page to come sets every key against ten players twice over, and reading
their raw answers takes a minute: a load does it once, for what changed, and
the base can then be asked about it. The figures are the core's own.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 3: What the page says

**Files:**
- Create: `src/wowperf/keys/page_rows.py`, `src/wowperf/keys/page_model.py`, `tests/keys/drawn.py`
- Test: `tests/keys/test_page_rows.py`, `tests/keys/test_page_model.py`


**Interfaces:**
- Consumes: the table `measures` and `are_comparable` of task 2; the views `runs` and `reference_runs`; `CdnIcons`.
- Produces: `PageRows(character, region, realm, zone_id, spec, keys, samples, measures, builds)`; `read_page_rows(con, ref: CharacterRef, zone_id: int | None, spec: str | None) -> PageRows`, which raises `ValueError` where the base holds nothing asked for; `build_page(rows: PageRows) -> KeysPage`; `KeysPage.standings(kind) -> Counter[Standing]`; `KINDS`, `LEAST_KEYS = 5`, `LEAST_SHARE = 0.8`; the models `KeyLine`, `Beside`, `Family(leaning, others, too_few, theirs_alone)`, `MeasureRow`, `Strip`, `Mark`, `Build`; the enumerations `Standing` and `Side`.
- Produces, in the tests: `a_key(number)`, `a_measure(number)`, `an_item_level(number)`, `the_sample()`, `rows(keys, measures, samples, builds)`.


- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/drawn.py b/tests/keys/drawn.py
new file mode 100644
index 00000000..17de30c0
--- /dev/null
+++ b/tests/keys/drawn.py
@@ -0,0 +1,51 @@
+# ABOUTME: Rows of the base as a page of keys reads them, made by hand for the page's tests.
+# ABOUTME: Plausible by default: each test says only what it is about.
+
+from datetime import datetime
+from typing import Any
+
+from wowperf.keys.page_rows import PageRows
+
+
+def a_key(number: int, **fields: Any) -> dict[str, Any]:
+    return {
+        "report_code": "own", "fight_id": number, "encounter_id": 12660, "zone_id": 47,
+        "dungeon": "Den of Nalorakk", "keystone_level": 18, "spec": "Blood",
+        "class_name": "DeathKnight", "started_at": datetime(2026, 12, number, 21, 0),
+        "chests": 1, "item_level": 320 + number, "talents": "OWN", **fields,
+    }
+
+
+def a_measure(number: int, **fields: Any) -> dict[str, Any]:
+    """Five a minute, in a range of four to eight whose median is six, unless told otherwise."""
+    return {
+        "report_code": "own", "fight_id": number, "encounter_id": 12660, "kind": "level",
+        "family": "boss", "ability_id": 100, "measure": "Blood Boil", "icon": "spell_a.jpg",
+        "ours": 5.0, "their_median": 6.0, "their_low": 4.0, "their_high": 8.0, "players": 10,
+        "verdict": "level", **fields,
+    }
+
+
+def an_item_level(number: int, **fields: Any) -> dict[str, Any]:
+    return a_measure(number, **{
+        "family": "key", "ability_id": None, "measure": "item level", "icon": None,
+        "ours": 320.0, "their_median": 333.5, "their_low": 330.0, "their_high": 336.0,
+        "verdict": None, **fields,
+    })
+
+
+def the_sample(**fields: Any) -> dict[str, Any]:
+    return {
+        "encounter_id": 12660, "kind": "level", "dungeon": "Den of Nalorakk",
+        "keystone_level": 19, "wanted": 10, "loaded": 10, **fields,
+    }
+
+
+def rows(
+    keys: list[dict[str, Any]], measures: list[dict[str, Any]],
+    samples: list[dict[str, Any]] | None = None, builds: list[dict[str, Any]] | None = None,
+) -> PageRows:
+    return PageRows(
+        "Emberkin", "eu", "argent-dawn", 47, "Blood", keys,
+        [the_sample()] if samples is None else samples, measures, builds or [],
+    )
diff --git a/tests/keys/test_page_model.py b/tests/keys/test_page_model.py
new file mode 100644
index 00000000..015dfb33
--- /dev/null
+++ b/tests/keys/test_page_model.py
@@ -0,0 +1,252 @@
+# ABOUTME: What a page of keys sets in front, what it does not count, and how it draws a key.
+# ABOUTME: Every figure is made by hand, so that each rule is seen on either side of its edge.
+
+from datetime import date
+from typing import Any
+
+import pytest
+
+from tests.keys.drawn import a_key, a_measure, an_item_level, rows, the_sample
+from wowperf.keys.page_model import (
+    COLUMN,
+    HEIGHT,
+    INSET,
+    KeysPage,
+    Side,
+    Standing,
+    build_page,
+    number_text,
+    share_text,
+)
+
+
+def six(*ours: float, **fields: Any) -> KeysPage:
+    """Six keys and one measure of each."""
+    assert len(ours) == 6
+    return build_page(rows(
+        [a_key(number) for number in range(1, 7)],
+        [a_measure(number, ours=one, **fields) for number, one in enumerate(ours, start=1)],
+    ))
+
+
+def names(page: KeysPage) -> dict[str, list[str]]:
+    """Where each measure of the first family is drawn."""
+    family = page.families[0]
+    return {
+        place: [one.name for one in getattr(family, place)]
+        for place in ("leaning", "others", "too_few", "theirs_alone")
+    }
+
+
+@pytest.mark.parametrize(
+    ("ours", "place"),
+    [
+        ((3, 3, 3, 5, 5, 5), "leaning"),
+        ((9, 9, 9, 5, 5, 5), "leaning"),
+        ((3, 3, 5, 5, 5, 5), "others"),
+        # Out of the range in four keys of six, and on neither side in half of them.
+        ((3, 3, 9, 9, 5, 5), "others"),
+        # On the edge of the range is in it: one of the sample stands there too.
+        ((4, 4, 4, 8, 8, 8), "others"),
+    ],
+)
+def test_a_measure_out_on_one_side_in_half_of_the_keys_is_set_in_front(
+    ours: tuple[float, ...], place: str
+) -> None:
+    assert names(six(*ours)) == {
+        "leaning": [], "others": [], "too_few": [], "theirs_alone": [], place: ["Blood Boil"],
+    }
+
+
+def test_under_five_keys_nothing_is_set_in_front() -> None:
+    def page(count: int) -> KeysPage:
+        numbers = range(1, count + 1)
+        return build_page(rows(
+            [a_key(number) for number in numbers],
+            [a_measure(number, ours=1.0) for number in numbers],
+        ))
+
+    assert names(page(4))["others"] == ["Blood Boil"]
+    assert names(page(5))["leaning"] == ["Blood Boil"]
+
+
+@pytest.mark.parametrize("verdict", ["unjudged", "bosses_only"])
+def test_what_the_core_does_not_judge_is_drawn_and_never_counted(verdict: str) -> None:
+    page = six(0, 0, 0, 0, 0, 0, verdict=verdict)
+
+    assert names(page) == {
+        "leaning": [], "others": [], "too_few": [], "theirs_alone": ["Blood Boil"],
+    }
+    strip = page.families[0].theirs_alone[0].strips["level"]
+    assert {one.side for one in strip.marks} == {Side.UNJUDGED}
+    assert (strip.below, strip.above, strip.read) == (0, 0, 0)
+
+
+@pytest.mark.parametrize(
+    ("players", "read", "place"),
+    [(8, 10, "leaning"), (7, 10, "too_few"), (4, 5, "leaning"), (3, 5, "too_few")],
+)
+def test_a_key_is_not_counted_on_what_few_of_the_sample_have(
+    players: int, read: int, place: str
+) -> None:
+    numbers = range(1, 7)
+
+    page = build_page(rows(
+        [a_key(number) for number in numbers],
+        [a_measure(number, ours=1.0, players=players) for number in numbers],
+        [the_sample(loaded=read)],
+    ))
+
+    assert names(page)[place] == ["Blood Boil"]
+    assert sum(map(len, names(page).values())) == 1
+
+
+def test_each_sample_counts_its_own_players() -> None:
+    numbers = range(1, 7)
+
+    page = build_page(rows(
+        [a_key(number) for number in numbers],
+        [
+            a_measure(number, kind=kind, ours=1.0, players=5)
+            for number in numbers for kind in ("level", "best")
+        ],
+        [the_sample(loaded=10), the_sample(kind="best", loaded=5)],
+    ))
+
+    strips = page.families[0].leaning[0].strips
+    assert (strips["level"].read, strips["best"].read) == (0, 6)
+
+
+def test_a_measure_never_counted_but_once_seen_is_not_theirs_alone() -> None:
+    keys = [a_key(1), a_key(2)]
+    found = [a_measure(1, verdict="unjudged", ours=0.0), a_measure(2, players=3)]
+
+    assert names(build_page(rows(keys, found)))["too_few"] == ["Blood Boil"]
+
+
+def test_a_class_of_two_words_is_written_in_two() -> None:
+    page = build_page(rows([a_key(1, class_name="DemonHunter")], []))
+
+    assert page.class_name == "Demon Hunter"
+
+
+def test_the_measures_furthest_out_come_first() -> None:
+    keys = [a_key(number) for number in range(1, 7)]
+    found = [
+        a_measure(number, measure=name, ability_id=place, ours=1.0 if number <= out else 5.0)
+        for place, (name, out) in enumerate([("Often", 3), ("Always", 6), ("Most", 5)], start=1)
+        for number in range(1, 7)
+    ]
+
+    assert names(build_page(rows(keys, found)))["leaning"] == ["Always", "Most", "Often"]
+
+
+def test_a_key_is_drawn_in_its_column_over_the_range_of_its_own_sample() -> None:
+    page = six(3, 9, 5, 5, 5, 5)
+
+    strip = page.families[0].others[0].strips["level"]
+    first, second = strip.marks[:2]
+    assert (first.x, second.x) == (COLUMN / 2, COLUMN * 1.5)
+    # The row spans 3 to 9: its lowest is at the foot of the drawing, its highest at the top.
+    assert (first.y, second.y) == (HEIGHT - INSET, INSET)
+    assert first.top < first.middle < first.bottom < first.y
+    assert (first.side, second.side) == (Side.BELOW, Side.ABOVE)
+    assert (strip.below, strip.above, strip.read) == (1, 1, 6)
+    assert (strip.ours, strip.theirs) == ("5", "6")
+
+
+def test_a_gap_too_small_to_matter_is_not_drawn_across_the_whole_height() -> None:
+    page = six(*[99.4] * 6, their_low=99.6, their_median=99.8, their_high=100.0)
+
+    mark = page.families[0].leaning[0].strips["level"].marks[0]
+    assert 0 < mark.y - mark.top < 2
+
+
+def test_both_samples_of_a_row_share_its_scale() -> None:
+    keys = [a_key(1)]
+    found = [
+        a_measure(1, ours=5.0),
+        a_measure(1, kind="best", ours=5.0, their_median=15.0, their_low=10.0, their_high=20.0),
+    ]
+
+    page = build_page(rows(keys, found, [the_sample(), the_sample(kind="best")]))
+
+    strips = page.families[0].others[0].strips
+    assert strips["level"].marks[0].y == strips["best"].marks[0].y
+    assert strips["best"].marks[0].side == Side.BELOW
+
+
+def test_two_measures_of_one_name_are_told_apart_by_their_number() -> None:
+    found = [a_measure(1, ability_id=one) for one in (100, 200)] + [
+        a_measure(1, measure="Marrowrend", ability_id=300)
+    ]
+
+    page = build_page(rows([a_key(1)], found))
+
+    assert sorted(
+        (one.name, one.ability_id or 0) for one in page.families[0].others
+    ) == [("Blood Boil", 100), ("Blood Boil", 200), ("Marrowrend", 0)]
+
+
+@pytest.mark.parametrize(
+    ("key", "sample", "standing"),
+    [
+        ({}, {}, Standing.COMPARED),
+        ({"spec": "Frost"}, {}, Standing.OTHER_SPEC),
+        ({"encounter_id": 12661}, {}, Standing.NO_SAMPLE),
+        ({}, {"loaded": 2}, Standing.TOO_FEW),
+        ({"keystone_level": 17}, {}, Standing.TOO_FAR),
+        ({}, {}, Standing.UNREAD),
+    ],
+)
+def test_each_key_says_whether_it_is_read_beside_a_sample_or_why_not(
+    key: dict[str, Any], sample: dict[str, Any], standing: Standing
+) -> None:
+    # A measure alone says that a key was read: its log may lack the item levels.
+    measured = [] if standing is Standing.UNREAD else [a_measure(1)]
+    elsewhere = a_key(2, encounter_id=12699)
+
+    page = build_page(rows([a_key(1, **key), elsewhere], measured, [the_sample(**sample)]))
+
+    assert page.keys[0].beside["level"].standing == standing
+    assert page.keys[0].beside["best"].standing in (Standing.NO_SAMPLE, Standing.OTHER_SPEC)
+    assert page.keys[0].beside["level"].item_level is None
+    assert page.standings("level")[standing] == (2 if standing is Standing.NO_SAMPLE else 1)
+
+
+def test_a_dungeon_a_log_names_by_its_bosses_goes_by_the_board_s_name() -> None:
+    page = build_page(rows([a_key(1, dungeon="Lithiel / Xathuux")], [an_item_level(1)]))
+
+    assert page.keys[0].dungeon == "Den of Nalorakk"
+
+
+def test_the_talents_are_the_code_most_of_the_best_share() -> None:
+    def build(code: str | None, sample: str = "best") -> dict[str, Any]:
+        return {
+            "encounter_id": 12660, "sample": sample, "talents": code, "drawn": date(2026, 12, 31)
+        }
+
+    def found(*codes: str | None) -> tuple[Any, ...]:
+        (one,) = build_page(rows(
+            [a_key(1)], [], builds=[build("LEVEL", "level"), *(build(code) for code in codes)]
+        )).builds
+        return one.code, one.sharing, one.players, one.is_ours
+
+    assert found("TOP", "SHARED", None, "SHARED") == ("SHARED", 2, 3, False)
+    assert found("OWN", "OWN", "X") == ("OWN", 2, 3, True)
+    # Where nobody shares one, the best score's.
+    assert found("TOP", "SECOND") == ("TOP", 1, 2, False)
+
+
+@pytest.mark.parametrize(
+    ("value", "text"),
+    [(3.0, "3"), (0.342, "0,34"), (0.996, "1,0"), (15.56, "15,6"), (0.0, "0")],
+)
+def test_a_figure_is_written_in_french(value: float, text: str) -> None:
+    assert number_text(value) == text
+
+
+def test_a_share_is_a_percentage() -> None:
+    assert [share_text(one) for one in (0.934, 1.0, 0.0, 0.0042)] == [
+        "93,4 %", "100 %", "0 %", "0,40 %"
+    ]
diff --git a/tests/keys/test_page_rows.py b/tests/keys/test_page_rows.py
new file mode 100644
index 00000000..7dba78c7
--- /dev/null
+++ b/tests/keys/test_page_rows.py
@@ -0,0 +1,118 @@
+# ABOUTME: Which keys, samples and measures a character's page reads of the base.
+# ABOUTME: Its season and specialisation where none is asked for, and nobody else's rows.
+
+from pathlib import Path
+from typing import Any
+
+import pytest
+
+from wowperf.keys.page_rows import PageRows, read_page_rows
+from wowperf.keys.tables import TABLES, open_base, open_question
+from wowperf.storage.database import insert
+from wowperf.urls import CharacterRef
+
+EMBERKIN = CharacterRef("eu", "argent-dawn", "emberkin", None)
+
+
+def write(base: Path, tables: dict[str, list[dict[str, Any]]]) -> None:
+    con = open_base(base)
+    try:
+        for table, rows in tables.items():
+            empty = {name: None for name, _ in TABLES[table]}
+            insert(con, table, TABLES[table], [{**empty, **row} for row in rows])
+    finally:
+        con.close()
+
+
+def a_base(base: Path, keys: list[tuple[str, int, str | None]]) -> None:
+    """Emberkin's keys, one a day, each as its report, its zone and the specialisation played."""
+    who = {"region": "eu", "realm": "argent-dawn", "name": "Emberkin"}
+    other = {**who, "realm": "hyjal"}
+    ids = [{"report_code": code, "fight_id": 7} for code, _, _ in keys]
+    held = [{"report_code": code, "zone_id": zone, "spec": spec} for code, zone, spec in keys]
+    of_samples = [
+        {**whose, "zone_id": zone, "encounter_id": 1, "spec": spec, "kind": "level"}
+        for whose in (who, other) for zone in (47, 48) for spec in ("Arcane", "Fire")
+    ]
+    write(base, {
+        "people": [{**one, "kind": "mine", "added": "2026-12-30"} for one in (who, other)],
+        "people_keys": [{**who, **one, "actor_id": 3} for one in ids],
+        "keys": [
+            {**one, "zone_id": each["zone_id"], "encounter_id": 1, "dungeon": "Murder Row",
+             "keystone_level": 16, "started_at": f"2026-12-{day:02} 20:00:00"}
+            for day, (one, each) in enumerate(zip(ids, held, strict=True), start=1)
+        ],
+        "players": [
+            {**one, "actor_id": 3, "name": "EMBERKIN", "spec": each["spec"], "talents": "CODE"}
+            for one, each in zip(ids, held, strict=True)
+        ],
+        "samples": of_samples,
+        "measures": [{**one, **each} for one, each in zip(ids * 8, of_samples, strict=False)],
+        "reference_keys": [
+            {**one, "report_code": f"their{number}", "fight_id": 1, "actor_id": 9,
+             "score": 400.0 + number, "drawn": "2026-12-31"}
+            for number, one in enumerate(of_samples)
+        ],
+    })
+    write(base, {
+        "keys": [{"report_code": f"their{number}", "fight_id": 1} for number in range(10)],
+        "players": [
+            {"report_code": f"their{number}", "fight_id": 1, "actor_id": 9, "talents": f"T{number}"}
+            for number in range(10)
+        ],
+        # Two players more in one of the samples, one with a better score and one with a lower.
+        "reference_keys": [
+            {**of_samples[3], "report_code": f"their{number}", "fight_id": 1, "actor_id": 9,
+             "score": score, "drawn": "2026-12-31"}
+            for number, score in ((8, 300.0), (9, 500.0))
+        ],
+    })
+
+
+def read(base: Path, zone: int | None = None, spec: str | None = None) -> PageRows:
+    con = open_question(base)
+    try:
+        return read_page_rows(con, EMBERKIN, zone, spec)
+    finally:
+        con.close()
+
+
+@pytest.mark.parametrize(
+    ("keys", "zone", "spec"),
+    [
+        ([("a", 48, "Fire"), ("b", 47, "Arcane")], 47, "Arcane"),
+        ([("a", 47, "Arcane"), ("b", 47, "Arcane"), ("c", 47, "Fire")], 47, "Arcane"),
+        ([("a", 47, "Fire"), ("b", 47, "Arcane")], 47, "Arcane"),
+        ([("a", 47, "Arcane"), ("b", 47, "Fire")], 47, "Fire"),
+        ([("a", 47, "Fire"), ("b", 47, None), ("c", 47, None)], 47, "Fire"),
+    ],
+    ids=["the latest season", "the most played", "the latest of two", "the other way round",
+         "one the log does not give"],
+)
+def test_the_season_is_the_latest_and_the_specialisation_the_most_played(
+    tmp_path: Path, keys: list[tuple[str, int, str | None]], zone: int, spec: str
+) -> None:
+    base = tmp_path / "keys.duckdb"
+    a_base(base, keys)
+
+    found = read(base)
+
+    assert (found.zone_id, found.spec, found.character) == (zone, spec, "EMBERKIN")
+    assert [one["report_code"] for one in found.keys] == [
+        code for code, of, _ in keys if of == zone
+    ]
+
+
+def test_only_the_rows_of_the_character_the_season_and_the_specialisation_are_read(
+    tmp_path: Path,
+) -> None:
+    base = tmp_path / "keys.duckdb"
+    a_base(base, [("a", 47, "Arcane"), ("b", 48, "Fire")])
+
+    found = read(base, 48, "Fire")
+
+    for table in (found.samples, found.measures):
+        assert [(one["realm"], one["zone_id"], one["spec"]) for one in table] == [
+            ("argent-dawn", 48, "Fire")
+        ]
+    assert [one["talents"] for one in found.builds] == ["T9", "T3", "T8"]
````

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/keys/test_page_rows.py tests/keys/test_page_model.py`
Expected: FAIL at collection: there is no `wowperf.keys.page_rows` and no `wowperf.keys.page_model`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/keys/page_model.py b/src/wowperf/keys/page_model.py
new file mode 100644
index 00000000..5cad55d1
--- /dev/null
+++ b/src/wowperf/keys/page_model.py
@@ -0,0 +1,407 @@
+# ABOUTME: One character's keys laid beside their two samples, as the page draws them.
+# ABOUTME: Where each key stands is read here; how it is said in French is the templates'.
+
+import re
+from collections import Counter
+from collections.abc import Callable, Iterable, Sequence
+from datetime import date, datetime
+from enum import StrEnum
+from statistics import median
+from typing import get_args
+
+from wowperf.adapters.render.icons import CdnIcons
+from wowperf.domain.base import Frozen
+from wowperf.domain.comparison.measures import Verdict
+from wowperf.domain.comparison.sample import MIN_SAMPLE_FOR_AGGREGATE
+from wowperf.domain.findings import Confidence
+from wowperf.keys.measure import are_comparable
+from wowperf.keys.page_rows import PageRows
+from wowperf.keys.people import KeyId
+from wowperf.keys.samples import Kind
+from wowperf.storage.database import Row
+
+KINDS: tuple[Kind, ...] = get_args(Kind)
+
+LEAST_SHARE = 0.8
+"""The least share of the sample's players who must have a cast or a buff for a key to be counted
+on it. The range is over those who have it alone: where half of them do not, a player under it is
+in the middle of the sample. Measured on 2026-12-31, over 38 comparisons of one tank: the boss
+casts that 5 players had put 14 keys of 19 under the range, and those that 10 had, 51 of 422."""
+
+LEAST_KEYS = 5
+"""Under this many keys read beside a sample, a measure is drawn and never set apart."""
+
+COLUMN, HEIGHT, INSET = 14, 44, 6
+"""One key's width in a drawing, a drawing's height, and what is kept clear above and below the
+extremes so that a dot is whole, in pixels."""
+
+LEAST_SPAN = 0.25
+"""The least a drawing spans, as a share of its highest value: one of 99.4 to 99.9 % would
+otherwise look like a gulf."""
+
+
+class Standing(StrEnum):
+    """Whether a key is read beside a sample, or why it is not."""
+
+    COMPARED = "compared"
+    OTHER_SPEC = "other_spec"
+    NO_SAMPLE = "no_sample"
+    TOO_FEW = "too_few"
+    TOO_FAR = "too_far"
+    UNREAD = "unread"
+
+
+class Side(StrEnum):
+    """Where a key falls against the range of the sample's players, or why it is not counted:
+    too few of them have it, or the core does not judge it, as what the character never had."""
+
+    BELOW = "below"
+    WITHIN = "within"
+    ABOVE = "above"
+    TOO_FEW = "too_few"
+    UNJUDGED = "unjudged"
+
+
+class Beside(Frozen):
+    """One key beside one sample: how many of its players are read, at which level, and their
+    median item level."""
+
+    standing: Standing
+    level: int | None = None
+    players: int = 0
+    wanted: int = 0
+    item_level: str | None = None
+
+
+class KeyLine(Frozen):
+    """One key of the character's. `number` is its place in the order they were played, which is
+    its column in every drawing."""
+
+    number: int
+    dungeon: str
+    level: int
+    day: date
+    chests: int
+    item_level: str
+    beside: dict[Kind, Beside]
+
+
+class Mark(Frozen):
+    """One key in a drawing: the range of the sample's players, their median, and the key's own
+    figure, in pixels from the drawing's top left."""
+
+    number: int
+    x: float
+    top: float
+    bottom: float
+    middle: float
+    y: float
+    side: Side
+    ours: str
+    median: str
+    low: str
+    high: str
+    players: int
+
+
+class Strip(Frozen):
+    """One measure over the keys read beside one sample. `ours` and `theirs` are the median of
+    the keys, each side's. `read` counts the keys that are counted."""
+
+    marks: tuple[Mark, ...]
+    ours: str
+    theirs: str
+    below: int
+    above: int
+    read: int
+
+    @property
+    def leans(self) -> bool:
+        """Whether half of the keys at least fall out of the range on one same side."""
+        return self.read >= LEAST_KEYS and max(self.below, self.above) * 2 >= self.read
+
+    @property
+    def out(self) -> float:
+        return max(self.below, self.above) / self.read if self.read else 0.0
+
+
+class MeasureRow(Frozen):
+    """One measure beside both samples. `ability_id` is there only where another row of the family
+    has the same name."""
+
+    key: str
+    name: str
+    icon: str | None
+    ability_id: int | None
+    strips: dict[Kind, Strip]
+
+    @property
+    def leans(self) -> bool:
+        return any(one.leans for one in self.strips.values())
+
+    @property
+    def is_theirs_alone(self) -> bool:
+        """Whether no key of the character's shows any of it, so that none is judged."""
+        return all(
+            mark.side is Side.UNJUDGED for one in self.strips.values() for mark in one.marks
+        )
+
+    @property
+    def is_counted(self) -> bool:
+        return any(one.read for one in self.strips.values())
+
+
+class Family(Frozen):
+    """The measures of one kind: those that stand apart, the others, those too few of the sample
+    have, and those the character never had."""
+
+    name: str
+    confidence: Confidence
+    leaning: tuple[MeasureRow, ...]
+    others: tuple[MeasureRow, ...]
+    too_few: tuple[MeasureRow, ...]
+    theirs_alone: tuple[MeasureRow, ...]
+
+
+class Build(Frozen):
+    """The talents most of the best players share in one dungeon, and how many of them play it."""
+
+    dungeon: str
+    code: str
+    sharing: int
+    players: int
+    is_ours: bool
+
+
+class KeysPage(Frozen):
+    character: str
+    spec: str
+    class_name: str
+    keys: tuple[KeyLine, ...]
+    in_time: int
+    drawn: tuple[date, date] | None
+    families: tuple[Family, ...]
+    builds: tuple[Build, ...]
+    width: int
+    height: int = HEIGHT
+
+    def standings(self, kind: Kind) -> Counter[Standing]:
+        """How many keys are read beside one sample, and how many are not, by why."""
+        return Counter(one.beside[kind].standing for one in self.keys)
+
+
+FAMILIES: dict[str, Confidence] = {
+    "boss": Confidence.DERIVED,
+    "trash": Confidence.DERIVED,
+    "buff": Confidence.DERIVED,
+    "debuff": Confidence.DERIVED,
+    "stat": Confidence.DERIVED,
+    "key": Confidence.MEASURED,
+}
+"""Each family of measures, in the page's order, with the badge its findings carry in the core."""
+
+UNSORTED = ("stat", "key")
+"""The families whose few rows are all shown, in the order they were measured."""
+
+
+def number_text(value: float) -> str:
+    """A figure with the French decimal comma: whole where it is, to two decimals under one, and
+    to one above: "3", "0,34", "15,6"."""
+    if value == round(value):
+        return f"{value:.0f}"
+    return f"{value:.{2 if abs(value) < 0.995 else 1}f}".replace(".", ",")
+
+
+def share_text(value: float) -> str:
+    """A share from 0 to 1 as a percentage to one decimal: "93,4 %"."""
+    return f"{number_text(round(100 * value, 1))} %"
+
+
+SHOWN: dict[str, Callable[[float], str]] = {
+    "buff": share_text, "debuff": share_text, "stat": share_text,
+}
+
+
+def _side(row: Row, read: int) -> Side:
+    """`read` is how many of the sample's players are, whether they have this or not."""
+    if row["verdict"] in (Verdict.UNJUDGED, Verdict.BOSSES_ONLY):
+        return Side.UNJUDGED
+    if row["players"] < LEAST_SHARE * read:
+        return Side.TOO_FEW
+    if row["ours"] < row["their_low"]:
+        return Side.BELOW
+    return Side.ABOVE if row["ours"] > row["their_high"] else Side.WITHIN
+
+
+def _scale(rows: Iterable[Row]) -> Callable[[float], float]:
+    """Where a value falls in a drawing, over what every key of the measure and both samples
+    span: the two drawings of a row are read against each other."""
+    values = [row[name] for row in rows for name in ("ours", "their_low", "their_high")]
+    high = max(values)
+    low = max(0.0, min(*values, high - LEAST_SPAN * high))
+    span = high - low or 1.0
+    return lambda value: round(INSET + (HEIGHT - 2 * INSET) * (high - value) / span, 1)
+
+
+def _strip(
+    rows: Sequence[Row], numbers: dict[KeyId, int], read: dict[int, int],
+    at: Callable[[float], float], show: Callable[[float], str],
+) -> Strip:
+    marks = []
+    for row in rows:
+        number = numbers[KeyId(row["report_code"], row["fight_id"])]
+        marks.append(Mark(
+            number=number, x=COLUMN * (number - 0.5), top=at(row["their_high"]),
+            bottom=at(row["their_low"]), middle=at(row["their_median"]), y=at(row["ours"]),
+            side=_side(row, read[row["encounter_id"]]), ours=show(row["ours"]),
+            median=show(row["their_median"]),
+            low=show(row["their_low"]), high=show(row["their_high"]), players=row["players"],
+        ))
+    sides = Counter(one.side for one in marks)
+    return Strip(
+        marks=tuple(sorted(marks, key=lambda one: one.number)),
+        ours=show(median(row["ours"] for row in rows)),
+        theirs=show(median(row["their_median"] for row in rows)),
+        below=sides[Side.BELOW], above=sides[Side.ABOVE],
+        read=len(marks) - sides[Side.UNJUDGED] - sides[Side.TOO_FEW],
+    )
+
+
+def _family(
+    name: str, measured: Sequence[Row], numbers: dict[KeyId, int],
+    read: dict[Kind, dict[int, int]],
+) -> Family | None:
+    """`read` is how many players of each sample are, by dungeon."""
+    of: dict[tuple[str, int | None], list[Row]] = {}
+    for row in measured:
+        if row["family"] == name:
+            of.setdefault((row["measure"], row["ability_id"]), []).append(row)
+    if not of:
+        return None
+    named = Counter(measure for measure, _ in of)
+    icons = CdnIcons({
+        row["ability_id"]: row["icon"] for row in measured if row["ability_id"] and row["icon"]
+    })
+    show = SHOWN.get(name, number_text)
+    rows = []
+    for place, ((measure, ability_id), found) in enumerate(of.items()):
+        at = _scale(found)
+        rows.append(MeasureRow(
+            key=f"{name}-{place}", name=measure,
+            icon=None if ability_id is None else icons.url(ability_id),
+            ability_id=ability_id if named[measure] > 1 else None,
+            strips={
+                kind: _strip(beside, numbers, read[kind], at, show)
+                for kind in KINDS if (beside := [one for one in found if one["kind"] == kind])
+            },
+        ))
+    if name in UNSORTED:
+        return Family(
+            name=name, confidence=FAMILIES[name], leaning=tuple(rows), others=(), too_few=(),
+            theirs_alone=(),
+        )
+    rows.sort(key=lambda row: (-max(one.out for one in row.strips.values()), row.name, row.key))
+    return Family(
+        name=name, confidence=FAMILIES[name],
+        leaning=tuple(row for row in rows if row.leans),
+        others=tuple(row for row in rows if row.is_counted and not row.leans),
+        too_few=tuple(
+            row for row in rows if not row.is_counted and not row.is_theirs_alone
+        ),
+        theirs_alone=tuple(row for row in rows if row.is_theirs_alone),
+    )
+
+
+def _beside(
+    key: Row, sample: Row | None, spec: str, item_levels: dict[KeyId, str | None]
+) -> Beside:
+    """`item_levels` holds every key measured beside this kind of sample, with the sample's
+    median where it is known."""
+    if key["spec"] != spec:
+        return Beside(standing=Standing.OTHER_SPEC)
+    if sample is None:
+        return Beside(standing=Standing.NO_SAMPLE)
+    of = KeyId(key["report_code"], key["fight_id"])
+    if sample["loaded"] < MIN_SAMPLE_FOR_AGGREGATE:
+        standing = Standing.TOO_FEW
+    elif not are_comparable(key["keystone_level"], sample["keystone_level"]):
+        standing = Standing.TOO_FAR
+    else:
+        standing = Standing.COMPARED if of in item_levels else Standing.UNREAD
+    return Beside(
+        standing=standing, level=sample["keystone_level"], players=sample["loaded"],
+        wanted=sample["wanted"], item_level=item_levels.get(of),
+    )
+
+
+def _builds(rows: PageRows, names: dict[int, str]) -> tuple[Build, ...]:
+    ours = {one["encounter_id"]: one["talents"] for one in rows.keys if one["spec"] == rows.spec}
+    found = []
+    for encounter_id in ours:
+        codes = [
+            one["talents"] for one in rows.builds
+            if one["encounter_id"] == encounter_id and one["sample"] == "best" and one["talents"]
+        ]
+        if not codes or ours[encounter_id] is None:
+            continue
+        # The first of two as shared is the best score's: `builds` go by it.
+        code, sharing = Counter(codes).most_common(1)[0]
+        found.append(Build(
+            dungeon=names[encounter_id], code=code, sharing=sharing, players=len(codes),
+            is_ours=code == ours[encounter_id],
+        ))
+    return tuple(sorted(found, key=lambda one: one.dungeon))
+
+
+def build_page(rows: PageRows) -> KeysPage:
+    """The page of one character over one season, for one specialisation."""
+    samples = {(one["encounter_id"], one["kind"]): one for one in rows.samples}
+    # A log may name its dungeon after its bosses: the board's own name is the dungeon's.
+    names = {one["encounter_id"]: one["dungeon"] for one in rows.keys}
+    names |= {one["encounter_id"]: one["dungeon"] for one in rows.samples}
+    item_levels: dict[Kind, dict[KeyId, str | None]] = {kind: {} for kind in KINDS}
+    for row in rows.measures:
+        measured = item_levels[row["kind"]]
+        of = KeyId(row["report_code"], row["fight_id"])
+        measured.setdefault(of, None)
+        if (row["family"], row["measure"]) == ("key", "item level"):
+            measured[of] = number_text(row["their_median"])
+    keys = []
+    for number, one in enumerate(rows.keys, start=1):
+        started: datetime = one["started_at"]
+        keys.append(KeyLine(
+            number=number, dungeon=names[one["encounter_id"]], level=one["keystone_level"],
+            day=started.date(), chests=one["chests"] or 0,
+            item_level=number_text(one["item_level"]) if one["item_level"] else "—",
+            beside={
+                kind: _beside(
+                    one, samples.get((one["encounter_id"], kind)), rows.spec, item_levels[kind]
+                )
+                for kind in KINDS
+            },
+        ))
+    numbers = {
+        KeyId(one["report_code"], one["fight_id"]): number
+        for number, one in enumerate(rows.keys, start=1)
+    }
+    read: dict[Kind, dict[int, int]] = {
+        kind: {one["encounter_id"]: one["loaded"] for one in rows.samples if one["kind"] == kind}
+        for kind in KINDS
+    }
+    drawn = sorted(one["drawn"] for one in rows.builds)
+    return KeysPage(
+        character=rows.character, spec=rows.spec,
+        # Warcraft Logs writes a class in one word: "DeathKnight".
+        class_name=re.sub(
+            "(?<=[a-z])(?=[A-Z])", " ",
+            next(one["class_name"] for one in rows.keys if one["spec"] == rows.spec),
+        ),
+        keys=tuple(keys), in_time=sum(one.chests > 0 for one in keys),
+        drawn=(drawn[0], drawn[-1]) if drawn else None,
+        families=tuple(
+            found for name in FAMILIES
+            if (found := _family(name, rows.measures, numbers, read)) is not None
+        ),
+        builds=_builds(rows, names),
+        width=COLUMN * len(keys),
+    )
diff --git a/src/wowperf/keys/page_rows.py b/src/wowperf/keys/page_rows.py
new file mode 100644
index 00000000..a91a5638
--- /dev/null
+++ b/src/wowperf/keys/page_rows.py
@@ -0,0 +1,80 @@
+# ABOUTME: What the page of one character reads of the base: their keys, samples and measures.
+# ABOUTME: One season and one specialisation at a time, each row as its table holds it.
+
+from typing import NamedTuple
+
+from wowperf.storage.database import Connection, Row, records
+from wowperf.urls import CharacterRef
+
+
+class PageRows(NamedTuple):
+    """`character` is their name as their latest key writes it, since the address may not have
+    its capitals. `keys` go in the order they were played, whatever the specialisation. `builds`
+    are the players of the samples with their talents' code, the best score first."""
+
+    character: str
+    region: str
+    realm: str
+    zone_id: int
+    spec: str
+    keys: list[Row]
+    samples: list[Row]
+    measures: list[Row]
+    builds: list[Row]
+
+
+def _of(ref: CharacterRef) -> tuple[str, str, str]:
+    return ref.region, ref.realm, ref.name.casefold()
+
+
+def read_page_rows(
+    con: Connection, ref: CharacterRef, zone_id: int | None, spec: str | None
+) -> PageRows:
+    """The rows of one character's page. The season is the one asked for, or that of their latest
+    key, and the specialisation the one asked for, or the one most of its keys are in."""
+    everything = records(
+        con,
+        "SELECT r.*, p.talents, p.name AS player_name FROM runs r "
+        "LEFT JOIN players p USING (report_code, fight_id, actor_id) "
+        "WHERE (r.region, r.realm, lower(r.character)) = (?, ?, ?) "
+        "ORDER BY started_at, report_code, fight_id",
+        _of(ref),
+    )
+    if not everything:
+        raise ValueError(
+            f"The base holds no key of {ref.name} ({ref.region}, {ref.realm}): `wowperf keys add` "
+            "keeps some, and `wowperf keys load` fills the base again"
+        )
+    zone = zone_id if zone_id is not None else everything[-1]["zone_id"]
+    keys = [one for one in everything if one["zone_id"] == zone]
+    played = [one["spec"] for one in keys if one["spec"] is not None]
+    if not played or (spec is not None and spec not in played):
+        zones = ", ".join(str(one) for one in sorted({one["zone_id"] for one in everything}))
+        raise ValueError(
+            f"The base holds no key of {ref.name} in zone {zone}"
+            + (f" as {spec}: it holds {', '.join(sorted(set(played)))}" if played else
+               f": those it holds are of {zones}")
+        )
+    # The latest of two specialisations played as often.
+    chosen = spec or max(played, key=lambda one: (
+        played.count(one), len(played) - played[::-1].index(one)
+    ))
+    whose = (*_of(ref), zone, chosen)
+    where = "(region, realm, lower({name}), {zone}, {spec}) = (?, ?, ?, ?, ?)"
+    held = where.format(name="name", zone="zone_id", spec="spec")
+    return PageRows(
+        character=keys[-1]["player_name"] or keys[-1]["character"],
+        region=ref.region, realm=ref.realm, zone_id=zone,
+        spec=chosen, keys=keys,
+        samples=records(con, f"SELECT * FROM samples WHERE {held}", whose),
+        measures=records(con, f"SELECT * FROM measures WHERE {held}", whose),
+        builds=records(
+            con,
+            "SELECT r.encounter_id, r.sample, r.drawn, p.talents FROM reference_runs r "
+            "JOIN players p USING (report_code, fight_id, actor_id) WHERE "
+            + where.format(name="r.character", zone="r.sample_zone_id", spec="r.sample_spec")
+            .replace("(region, realm", "(r.region, r.realm")
+            + " ORDER BY r.score DESC, r.report_code, r.fight_id",
+            whose,
+        ),
+    )
````

- [ ] **Step 4: Run the checks**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/keys/test_page_rows.py tests/keys/test_page_model.py`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add tests/keys/drawn.py \
  tests/keys/test_page_model.py \
  tests/keys/test_page_rows.py \
  src/wowperf/keys/page_model.py \
  src/wowperf/keys/page_rows.py
git commit -F - <<'MESSAGE'
Decide what a page of keys sets in front

A measure is counted only where most of the sample has it: over fewer, the
range is that of the players who press it most, and a key under it says
nothing. Every figure and every place of a drawing is settled here, so that
the templates only loop.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 4: The page and its command

**Files:**
- Create: `src/wowperf/keys/pages/__init__.py` (empty), `src/wowperf/keys/pages/render.py`, `src/wowperf/keys/pages/keys.html.j2`, `src/wowperf/keys/pages/kit.html.j2`, `src/wowperf/keys/pages/theme.css`
- Modify: `src/wowperf/cli.py`, `.github/workflows/gate.yml`, `CLAUDE.md`, `README.md`, `docs/how-it-works.md`, `.claude/rules/keys.md`, `.claude/rules/code.md`
- Test: `tests/keys/test_page.py`, `tests/keys/test_page_cli.py`, `tests/e2e/test_keys_e2e.py`


**Interfaces:**
- Consumes: `icon_name`, `with_icon_rules` of task 1; `read_page_rows`, `build_page`, `KINDS`, `Standing`, `LEAST_KEYS`, `LEAST_SHARE` of task 3; `BASE_DIR` of `adapters/render/html.py`; `assert_self_contained`, `assert_every_tooltip_is_named` of `tests/lab/page_rules.py`.
- Produces: `render_keys_page(page: KeysPage) -> str`; `wowperf keys page <character-url> [--zone] [--spec] [--data-dir] [--out]`, which writes `<region>-<realm>-<name>.html` under `out/keys/` and prints how many keys are read beside each sample, and why the others are not.


- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/e2e/test_keys_e2e.py b/tests/e2e/test_keys_e2e.py
index f74e3c1e..7b1e0984 100644
--- a/tests/e2e/test_keys_e2e.py
+++ b/tests/e2e/test_keys_e2e.py
@@ -8,11 +8,13 @@ samples of three."""
 import csv
 import io
 import os
+import re
 from pathlib import Path
 
 import pytest
 from typer.testing import CliRunner
 
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 from wowperf.adapters.config.dotenv import apply_dotenv
 from wowperf.cli import app
 from wowperf.keys.people import KeyId, read_people, write_people
@@ -119,7 +121,24 @@ def test_two_real_samples_are_drawn_from_one_key_and_removed(tmp_path: Path) ->
     )
     assert int(whole) == len(held)
 
+    # The one key kept is read beside the best, and beside those of its level where there are any.
+    written = keys("page", url, "--out", str(tmp_path / "out"))
+    assert "1 of 1 key read beside the sample `best`\n" in written
+    beside_level = 1 if len(level.references) == 3 else 0
+    assert f"{beside_level} of 1 key read beside the sample `level`" in written
+    [page] = (tmp_path / "out").glob("*.html")
+    html = page.read_text(encoding="utf-8")
+    assert_self_contained(html)
+    assert_every_tooltip_is_named(html)
+    # A count and not the names, so that no failure prints one. Whole words: a name may be short.
+    named = [one.name for sample in samples for one in sample.references]
+    assert sum(bool(re.search(rf"\b{re.escape(name)}\b", html)) for name in named) == 0
+    families = {family for [family] in rows("SELECT DISTINCT family FROM measures")}
+    # Some specialisations keep no debuff on an enemy.
+    assert families - {"debuff"} == {"boss", "trash", "buff", "stat", "key"}
+
     keys("purge", "--references", "--yes")
+    assert rows("SELECT count(*) FROM measures") == [["0"]]
     assert rows("SELECT report_code, fight_id FROM keys") == [[code, fight_id]]
     assert stored() == before
     assert read_samples(tmp_path / "samples.json") == ()
diff --git a/tests/keys/test_page.py b/tests/keys/test_page.py
new file mode 100644
index 00000000..937f07cc
--- /dev/null
+++ b/tests/keys/test_page.py
@@ -0,0 +1,106 @@
+# ABOUTME: The page of one character's keys rendered whole, with every state it can say.
+# ABOUTME: Held to the rules of every page: self-contained, tooltips named, one script.
+
+import re
+from datetime import date
+from typing import Any
+
+import pytest
+
+from tests.adapters.render.test_html_invariants import ICON_HOST
+from tests.keys.drawn import a_key, a_measure, an_item_level, rows, the_sample
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
+from wowperf.keys.page_model import build_page
+from wowperf.keys.pages.render import render_keys_page
+
+
+@pytest.fixture
+def page() -> str:
+    """A page with every state a key can be in, and every place a measure can be drawn."""
+    numbers = range(1, 7)
+    keys = [a_key(number) for number in numbers]
+    keys += [
+        a_key(7, spec="Frost"), a_key(8, encounter_id=12661, dungeon="Murder Row"),
+        a_key(9, encounter_id=12662, dungeon="Kings' Rest", chests=0),
+        a_key(10, keystone_level=15), a_key(11),
+    ]
+    measured: list[dict[str, Any]] = []
+    for number in numbers:
+        for kind in ("level", "best"):
+            measured += [
+                a_measure(number, kind=kind, ours=1.0),
+                a_measure(number, kind=kind, ability_id=101, measure="Marrowrend"),
+                a_measure(number, kind=kind, family="buff", ability_id=102, measure="<Flask>",
+                          ours=0.0, their_median=1.0, their_low=0.5, their_high=1.0,
+                          verdict="unjudged"),
+                an_item_level(number, kind=kind),
+                a_measure(number, kind=kind, family="stat", ability_id=None, measure="haste",
+                          icon=None, ours=0.36, their_median=0.31, their_low=0.3,
+                          their_high=0.35),
+            ]
+        measured.append(a_measure(number, ability_id=103, measure="Icebound Fortitude"))
+        measured.append(a_measure(number, ability_id=104, measure="Lichborne", players=3))
+    samples = [
+        the_sample(), the_sample(kind="best", loaded=7),
+        the_sample(encounter_id=12662, dungeon="Kings' Rest", loaded=1),
+        the_sample(encounter_id=12662, dungeon="Kings' Rest", kind="best", loaded=0),
+    ]
+    return render_keys_page(build_page(rows(keys, measured, samples, [{
+        "encounter_id": 12660, "sample": "best", "talents": "C4D+/=", "drawn": date(2026, 12, 31),
+    }])))
+
+
+def text_of(html: str) -> str:
+    body = html[html.index("<body>"):html.index("<script>")]
+    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
+
+
+def test_the_page_keeps_the_rules_of_every_page(page: str) -> None:
+    assert_self_contained(page)
+    assert_every_tooltip_is_named(page)
+    assert f"{ICON_HOST}" in page
+
+
+def test_the_page_says_each_key_s_state_in_words(page: str) -> None:
+    said = text_of(page)
+
+    for sentence in (
+        "+19 , 10 joueurs, niveau d'objet 333,5",
+        "+19 , 7 joueurs sur 10 voulus",
+        "autre spécialisation",
+        "aucun échantillon tiré",
+        "1 joueur : il en faut 3",
+        "aucun joueur : il en faut 3",
+        "échantillon à +19 : plus d'un niveau d'écart",
+        "la clé ou ses joueurs n'ont pas pu être lus",
+        "2 autres mesures",
+        "1 que trop peu d'entre eux ont",
+        "1 vue chez eux et jamais sur toi",
+        "aucune de tes clés lue à côté d'eux pour cette mesure",
+        "6 sous sur 6",
+        "pas compté",
+    ):
+        assert sentence.replace("'", "&#39;") in said or sentence in said, sentence
+
+
+def test_the_page_escapes_a_name_and_draws_one_figure_a_key(page: str) -> None:
+    assert "&lt;Flask&gt;" in page and "<Flask>" not in page
+    start = page.index("Blood Boil")
+    drawing = page[page.index("<svg", start):page.index("</svg>", start)]
+    assert drawing.count("<circle") == drawing.count('class="out"') == 6
+
+
+@pytest.mark.parametrize("name", ["Lichborne", "&lt;Flask&gt;"])
+def test_what_is_not_counted_is_drawn_apart_and_said(page: str, name: str) -> None:
+    row = page[page.index(name):]
+    row = row[:row.index("</tr>")]
+
+    assert row.count("<circle") == row.count('class="un"') > 0
+    assert "pas compté" in row
+
+
+def test_a_page_with_one_key_and_no_sample_is_written() -> None:
+    html = render_keys_page(build_page(rows([a_key(1)], [], [])))
+
+    assert "aucun échantillon tiré" in html
+    assert "clé gardée" in html and "clés gardées" not in html
diff --git a/tests/keys/test_page_cli.py b/tests/keys/test_page_cli.py
new file mode 100644
index 00000000..3b2ab71b
--- /dev/null
+++ b/tests/keys/test_page_cli.py
@@ -0,0 +1,81 @@
+# ABOUTME: `keys page`, from the raw answers of a small report to the file it writes.
+# ABOUTME: Which season and specialisation it takes, what it refuses, and that it asks for nothing.
+
+from pathlib import Path
+
+import pytest
+from typer.testing import CliRunner, Result
+
+from tests.keys.compared import (
+    EARLIER,
+    OWN,
+    PLAYED,
+    ComparedApi,
+    fetched,
+    files_under,
+    the_character,
+    the_sample,
+)
+from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
+from tests.test_cli import plain
+from wowperf.cli import app
+from wowperf.keys.load import load_keys
+
+CHARACTER = "https://www.warcraftlogs.com/character/eu/argent-dawn/emberkin"
+
+
+@pytest.fixture
+def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
+    """The data of a character with two keys and one whole sample, and no way to the API."""
+    monkeypatch.chdir(tmp_path)
+    for name in ("WCL_CLIENT_ID", "WCL_CLIENT_SECRET"):
+        monkeypatch.delenv(name, raising=False)
+    root = tmp_path / "keys-data"
+    fetched(root, ComparedApi({OWN.fight_id: 4}))
+    load_keys(
+        root / "keys.duckdb", files_under(root), [the_character(OWN, EARLIER)],
+        [the_sample(), the_sample(*PLAYED[:1], kind="best")],
+    )
+    return tmp_path
+
+
+def page(*arguments: str) -> Result:
+    return CliRunner().invoke(app, ["keys", "page", *arguments])
+
+
+def test_the_page_is_written_and_what_it_reads_is_counted(folder: Path) -> None:
+    done = page(CHARACTER)
+
+    assert done.exit_code == 0, done.output
+    assert "2 of 2 keys read beside the sample `level`\n" in done.stdout
+    assert "0 of 2 keys read beside the sample `best`, 2 too few\n" in done.stdout
+    written = folder / "out" / "keys" / "eu-argent-dawn-emberkin.html"
+    html = written.read_text(encoding="utf-8")
+    assert_self_contained(html)
+    assert_every_tooltip_is_named(html)
+    assert "Arcane Blast" in html
+    # Neither another of the party nor a player of a sample.
+    assert "Stonewake" not in html
+
+
+@pytest.mark.parametrize(
+    ("arguments", "said"),
+    [
+        (["https://www.warcraftlogs.com/character/eu/argent-dawn/bríala"], "holds no key of"),
+        ([f"{CHARACTER}?zone=48"], "in zone 48: those it holds are of 47"),
+        ([CHARACTER, "--spec", "Fire"], "in zone 47 as Fire: it holds Arcane"),
+        ([CHARACTER, "--data-dir", "elsewhere"], "There is no base of keys"),
+    ],
+)
+def test_what_cannot_be_read_is_refused_and_no_page_is_written(
+    folder: Path, arguments: list[str], said: str
+) -> None:
+    done = page(*arguments)
+
+    assert done.exit_code == 1
+    assert said in plain(done.stderr)
+    assert not (folder / "out").exists()
+
+
+def test_the_zone_of_the_option_wins_over_that_of_the_address(folder: Path) -> None:
+    assert page(f"{CHARACTER}?zone=48", "--zone", "47").exit_code == 0
````

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/keys/test_page.py tests/keys/test_page_cli.py`
Expected: FAIL at collection for the first, there is no `wowperf.keys.pages`, and every test of the second fails on `No such command 'page'`.

- [ ] **Step 3: Write the code**

`git apply` makes the empty `src/wowperf/keys/pages/__init__.py` too. The gate's wheel check names the template folders one by one, so this one is added there.

````diff
diff --git a/.github/workflows/gate.yml b/.github/workflows/gate.yml
index 6a13543c..52f3c528 100644
--- a/.github/workflows/gate.yml
+++ b/.github/workflows/gate.yml
@@ -117,6 +117,7 @@ jobs:
               pathlib.Path('src/wowperf/adapters/render'),
               pathlib.Path('src/wowperf/adapters/render/base'),
               pathlib.Path('src/wowperf/lab/pages'),
+              pathlib.Path('src/wowperf/keys/pages'),
               *mechanics,
           ):
               found = [p for p in sorted(render.iterdir()) if p.is_file() and p.suffix != '.py']
diff --git a/src/wowperf/cli.py b/src/wowperf/cli.py
index cff4247f..52ed575c 100644
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -169,6 +169,10 @@ from wowperf.keys.draw import starts
 from wowperf.keys.fetch import FIRST_KEY_CEILING, LIST_POINTS, after_the_reserve, fetch_keys
 from wowperf.keys.load import LoadSummary as KeysLoaded
 from wowperf.keys.load import classes_played, keys_in_base, keys_to_load, load_keys
+from wowperf.keys.page_model import KINDS, Standing
+from wowperf.keys.page_model import build_page as build_keys_page
+from wowperf.keys.page_rows import read_page_rows
+from wowperf.keys.pages.render import render_keys_page
 from wowperf.keys.people import KeyId, Kind, Person, keep, read_people, with_key, write_people
 from wowperf.keys.purge import (
     Leaving,
@@ -330,6 +334,7 @@ KEYS_DATABASE = "keys.duckdb"
 KEYS_RAW_SUBDIR = "raw"
 KEYS_PEOPLE = "people.toml"
 KEYS_SAMPLES = "samples.json"
+DEFAULT_KEYS_OUT = Path("out") / "keys"
 
 REFERENCE_CACHE_SUBDIR = "references"
 REFERENCE_CACHE_SECONDS = 24 * 3600.0
@@ -6054,6 +6059,55 @@ def keys_query(
         raise typer.Exit(1) from error
 
 
+@keys_app.command("page")
+def keys_page(
+    url: str = typer.Argument(
+        ..., help="Warcraft Logs page URL of a character whose keys are kept"
+    ),
+    zone: int | None = typer.Option(
+        None, help="Zone id; defaults to the URL's ?zone=, or to that of their latest key"
+    ),
+    spec: str | None = typer.Option(
+        None, help="The specialisation compared; defaults to the one most of their keys are in"
+    ),
+    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
+    out: Path = typer.Option(DEFAULT_KEYS_OUT, help="Where to write the page"),
+) -> None:
+    """Write one character's page, in French: each of their keys beside their two samples, for
+    every measure of the comparison, in the order they were played. Names no other player. Offline.
+    """
+    for stream in (sys.stdout, sys.stderr):
+        if hasattr(stream, "reconfigure"):
+            stream.reconfigure(encoding="utf-8")
+
+    try:
+        ref = parse_character_url(url)
+        con = open_keys(data_dir / KEYS_DATABASE)
+        try:
+            page = build_keys_page(
+                read_page_rows(con, ref, zone if zone is not None else ref.zone_id, spec)
+            )
+        finally:
+            con.close()
+        path = out / f"{ref.region}-{ref.realm}-{ref.name.casefold()}.html"
+        path.parent.mkdir(parents=True, exist_ok=True)
+        path.write_text(render_keys_page(page), encoding="utf-8", newline="\n")
+    except (ValueError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+    for kind in KINDS:
+        read = page.standings(kind)
+        others = "".join(
+            f", {read[why]} {why.value.replace('_', ' ')}"
+            for why in Standing if why is not Standing.COMPARED and read[why]
+        )
+        typer.echo(
+            f"{read[Standing.COMPARED]} of {quantity(len(page.keys), 'key', 'keys')} read beside "
+            f"the sample `{kind}`{others}"
+        )
+    typer.echo(f"Wrote {path}")
+
+
 @keys_app.command("purge")
 def keys_purge(
     ctx: typer.Context,
diff --git a/src/wowperf/keys/pages/__init__.py b/src/wowperf/keys/pages/__init__.py
new file mode 100644
index 00000000..e69de29b
diff --git a/src/wowperf/keys/pages/keys.html.j2 b/src/wowperf/keys/pages/keys.html.j2
new file mode 100644
index 00000000..c3de53a7
--- /dev/null
+++ b/src/wowperf/keys/pages/keys.html.j2
@@ -0,0 +1,126 @@
+{% import "kit.html.j2" as kit with context %}
+{%- set titles = {
+  "boss": ("Sur les boss", "Tes lancers par minute, pendant les combats de boss."),
+  "trash": ("Sur les packs", "Tes lancers par minute, sur les packs que tu as faits et qu'eux aussi ont faits."),
+  "buff": ("Tes améliorations", "La part de la clé, du début à la fin, où chacune était sur toi."),
+  "debuff": ("Tes affaiblissements", "La part de la vie des ennemis où chacun était sur eux, posé par toi."),
+  "stat": ("Tes statistiques", "La part de chacune dans tes propres scores : ce qu'un équipement plus haut ne change pas à lui seul."),
+  "key": ("La clé entière", "Ce que la clé donne d'un coup. Les morts du groupe et la durée sont celles des cinq joueurs. La durée n'est lue qu'à côté de clés du même niveau."),
+} -%}
+<!DOCTYPE html>
+<html lang="fr">
+<head>
+<meta charset="utf-8">
+<meta name="viewport" content="width=device-width,initial-scale=1">
+<title>{{ page.character }} · clés mythiques +</title>
+<style>
+{% include "base/base.css" %}
+{% include "theme.css" %}
+</style>
+</head>
+<body>
+<header class="band">
+<div class="wrap top">
+<div>
+<p class="sub">{{ page.class_name }} · {{ page.spec }} · clés mythiques +</p>
+<h1>{{ page.character }}</h1>
+<p class="lede">Tes clés, une par une et dans l'ordre où tu les as jouées, à côté de deux échantillons de joueurs de ta spécialisation, dans le même donjon : ceux dont le score est le plus proche du tien, et les meilleurs du monde au même niveau de clé.</p>
+<p class="note">La page décrit, elle ne te note pas, et elle ne dit pas si tu progresses.{% if page.drawn %} Échantillons tirés {% if page.drawn[0] == page.drawn[1] %}le {{ kit.day(page.drawn[0]) }}{% else %}du {{ kit.day(page.drawn[0]) }} au {{ kit.day(page.drawn[1]) }}{% endif %}.{% endif %}</p>
+</div>
+<div class="figs">
+<div class="fig1"><b>{{ page.keys|length }}</b><span>clé{{ kit.s(page.keys|length) }} gardée{{ kit.s(page.keys|length) }} {{ kit.badge("measured") }}</span><small>du {{ kit.day(page.keys[0].day) }} au {{ kit.day(page.keys[-1].day) }}</small></div>
+<div class="fig1"><b>{{ page.in_time }}</b><span>dans les temps {{ kit.badge("measured") }}</span></div>
+<div class="fig1"><b>{{ page.keys[-1].item_level }}</b><span>ton niveau d'objet à la dernière {{ kit.badge("measured") }}</span><small>{{ page.keys[0].item_level }} à la première</small></div>
+</div>
+</div>
+</header>
+<section class="band alt" id="cles">
+<div class="wrap">
+<h2>Tes clés</h2>
+<p>Le numéro d'une clé est sa colonne dans tous les dessins de la page.</p>
+<div class="card scroll">
+<table>
+<thead><tr><th class="num">N°</th><th>Jour</th><th>Donjon</th><th>Dans les temps</th><th class="num">Ton niveau d'objet</th><th class="first">Proches de ton score</th><th class="first">Les meilleurs</th></tr></thead>
+<tbody>
+{% for key in page.keys %}
+<tr><td class="num">{{ key.number }}</td><td>{{ kit.day(key.day) }}</td><td>{{ key.dungeon }} <b>+{{ key.level }}</b></td><td>{% if key.chests %}oui, +{{ key.chests }}{% else %}non{% endif %}</td><td class="num">{{ key.item_level }}</td>{% for kind in ("level", "best") %}<td class="first">{{ kit.standing(key.beside[kind]) }}</td>{% endfor %}</tr>
+{% endfor %}
+</tbody>
+</table>
+</div>
+</div>
+</section>
+{% for family in page.families %}
+<section class="band{{ loop.cycle("", " alt") }}" id="{{ family.name }}">
+<div class="wrap">
+<h2>{{ titles[family.name][0] }}</h2>
+<p>{{ titles[family.name][1] }}</p>
+<p class="legend"><span><svg class="st key" width="12" height="18" aria-hidden="true"><rect x="2" y="2" width="8" height="14" rx="2"/><path d="M1 9h10"/></svg>leur fourchette, et leur médiane</span><span><svg class="st key" width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="4"/></svg>toi, dedans</span><span><svg class="st key" width="12" height="12" aria-hidden="true"><circle class="out" cx="6" cy="6" r="4"/></svg>toi, en dehors</span><span><svg class="st key" width="12" height="12" aria-hidden="true"><circle class="un" cx="6" cy="6" r="4"/></svg>toi, pas compté</span></p>
+{% if family.leaning %}
+{{ kit.measures(family.leaning, page, family.confidence) }}
+{% else %}
+<p>Aucune mesure ne sort de leur fourchette, du même côté, dans la moitié de tes clés.</p>
+{% endif %}
+{% if family.others %}
+<details><summary>{{ family.others|length }} autre{{ kit.s(family.others|length) }} mesure{{ kit.s(family.others|length) }}</summary>
+{{ kit.measures(family.others, page, family.confidence) }}
+</details>
+{% endif %}
+{% if family.too_few %}
+<details><summary>{{ family.too_few|length }} que trop peu d'entre eux ont</summary>
+<p class="note">La fourchette ne porte que sur ceux qui l'ont. Quand beaucoup ne l'ont pas, être en dessous ne veut rien dire : rien n'est compté.</p>
+{{ kit.measures(family.too_few, page, family.confidence) }}
+</details>
+{% endif %}
+{% if family.theirs_alone %}
+<details><summary>{{ family.theirs_alone|length }} vue{{ kit.s(family.theirs_alone|length) }} chez eux et jamais sur toi</summary>
+<p class="note">Un consommable, un équipement, un talent que tu n'as pas, ou ce qu'un autre joueur ne t'a pas donné : le journal ne dit pas lequel, donc rien n'est jugé.</p>
+{{ kit.measures(family.theirs_alone, page, family.confidence) }}
+</details>
+{% endif %}
+</div>
+</section>
+{% endfor %}
+{% if page.builds %}
+<section class="band" id="talents">
+<div class="wrap">
+<h2>Leurs talents</h2>
+<p>Le code que le plus de joueurs partagent parmi les meilleurs de chaque donjon, à côté de celui de ta dernière clé là-bas. Un clic le sélectionne en entier. Un build différent n'est pas un build moins bon.</p>
+<div class="card scroll">
+<table>
+<thead><tr><th>Donjon {{ kit.badge("measured") }}</th><th class="num">Le jouent</th><th class="num">Le tien</th><th>Code à importer</th></tr></thead>
+<tbody>
+{% for build in page.builds %}
+<tr><td>{{ build.dungeon }}</td><td class="num">{{ build.sharing }} sur {{ build.players }}</td><td class="num">{{ "le même" if build.is_ours else "un autre" }}</td><td class="code">{{ build.code }}</td></tr>
+{% endfor %}
+</tbody>
+</table>
+</div>
+</div>
+</section>
+{% endif %}
+<section class="band alt" id="methode">
+<div class="wrap">
+<h2>Comment c'est lu</h2>
+<ul class="meth">
+<li><b>Les échantillons.</b> Dans chaque donjon, au niveau de ta meilleure clé gardée : les joueurs de ta région au score le plus proche du tien, et les premiers du classement mondial. Aucun n'est nommé. Un même score veut dire qu'un groupe a fini une clé aussi haute, aussi vite ; pas que le joueur joue comme toi.</li>
+<li><b>Une clé à côté d'un échantillon.</b> Du même donjon, à un niveau d'écart au plus, et avec au moins {{ least_players }} joueurs lus. Le tableau de tes clés dit lesquelles ne le sont pas.</li>
+<li><b>La fourchette.</b> Du plus bas au plus haut des joueurs de l'échantillon. Un lancer ou une amélioration n'y compte que ceux qui l'ont, trois lancers au moins : leur nombre est dans l'infobulle. Une clé n'est comptée que si huit joueurs lus sur dix l'ont. À côté de dix joueurs, un onzième pris comme eux tombe au-dessous une fois sur onze, et au-dessus une fois sur onze.</li>
+<li><b>Ce qui est mis devant.</b> Une mesure hors de la fourchette, du même côté, dans la moitié au moins de tes clés, à partir de {{ least_keys }} clés. Les autres sont repliées dessous.</li>
+<li><b>Toi, Eux.</b> La médiane de tes clés, et la médiane des médianes de l'échantillon dans ces mêmes clés.</li>
+<li><b>Les dessins.</b> Une colonne par clé. Chaque ligne a sa propre échelle, la même des deux côtés, et elle ne part pas toujours de zéro.</li>
+<li><b>D'une clé à la suivante.</b> Ton équipement, le donjon et le groupe changent aussi. La page montre l'ordre et n'en tire pas de progrès.</li>
+<li><b>Ce qui n'est pas lu.</b> L'équipement, les gemmes et les enchantements. Les meilleurs ont souvent un niveau d'objet plus haut que le tien : un écart peut venir de là.</li>
+</ul>
+</div>
+</section>
+<div class="tips">
+{% for family in page.families %}
+{{ kit.tips(family.leaning + family.others + family.too_few + family.theirs_alone, page) }}
+{% endfor %}
+</div>
+<script>
+{% include "base/tips.js" %}
+</script>
+</body>
+</html>
diff --git a/src/wowperf/keys/pages/kit.html.j2 b/src/wowperf/keys/pages/kit.html.j2
new file mode 100644
index 00000000..ce73451f
--- /dev/null
+++ b/src/wowperf/keys/pages/kit.html.j2
@@ -0,0 +1,29 @@
+{# What the page draws more than once, and the French of what the base names in English. #}
+{% macro s(count) %}{% if count > 1 %}s{% endif %}{% endmacro %}
+{% macro day(when) %}{{ when.strftime("%d/%m") }}{% endmacro %}
+{% macro badge(confidence) %}<span class="badge badge-{{ confidence }}">{% if confidence == "measured" %}mesuré{% elif confidence == "derived" %}dérivé{% else %}déduit{% endif %}</span>{% endmacro %}
+{% macro sample(kind) %}{% if kind == "level" %}Proches de ton score{% else %}Les meilleurs{% endif %}{% endmacro %}
+{% macro measure(name) %}{{ {
+  "crit": "Coup critique", "haste": "Hâte", "mastery": "Maîtrise", "versatility": "Polyvalence",
+  "speed": "Vitesse", "leech": "Ponction", "avoidance": "Évitement",
+  "deaths": "Tes morts", "party deaths": "Morts du groupe", "interrupts": "Tes interruptions",
+  "minutes": "Durée de la clé, en minutes", "item level": "Niveau d'objet",
+}.get(name, name) }}{% endmacro %}
+{% macro name(row) %}{% if row.icon %}<i class="ic i-{{ row.icon | icon_name }}"></i>{% endif %}{{ measure(row.name) }}{% if row.ability_id %} <small class="note">n° {{ row.ability_id }}</small>{% endif %}{% endmacro %}
+{% macro out(strip) %}{% if not strip.read %}pas compté{% elif not strip.below and not strip.above %}aucune{% else %}{% if strip.below %}{{ strip.below }} sous{% endif %}{% if strip.below and strip.above %}<br>{% endif %}{% if strip.above %}{{ strip.above }} au-dessus{% endif %}{% endif %}{% if strip.read %}<br><small class="note">sur {{ strip.read }}</small>{% endif %}{% endmacro %}
+{% macro drawing(row, kind, strip, page) %}<svg class="st" tabindex="0" role="img" aria-label="{{ measure(row.name) }}, {{ sample(kind)|lower }}" data-tip="tip-{{ row.key }}-{{ kind }}" width="{{ page.width }}" height="{{ page.height }}">{% for mark in strip.marks %}<rect x="{{ mark.x - 4 }}" y="{{ mark.top }}" width="8" height="{{ [mark.bottom - mark.top, 2]|max|round(1) }}" rx="2"/>{% endfor %}<path d="{% for mark in strip.marks %}M{{ mark.x - 5 }} {{ mark.middle }}h10{% endfor %}"/>{% for mark in strip.marks %}<circle cx="{{ mark.x }}" cy="{{ mark.y }}" r="4"{% if mark.side in ("unjudged", "too_few") %} class="un"{% elif mark.side != "within" %} class="out"{% endif %}/>{% endfor %}</svg>{% endmacro %}
+{% macro numbers(page) %}<span class="sth" aria-hidden="true">{% for key in page.keys %}<span>{{ key.number if key.number == 1 or key.number % 5 == 0 }}</span>{% endfor %}</span>{% endmacro %}
+{% macro measures(rows, page, confidence) %}<div class="card scroll">
+<table>
+<thead><tr><th rowspan="2">Mesure {{ badge(confidence) }}</th>{% for kind in ("level", "best") %}<th colspan="4" class="first">{{ sample(kind) }}</th>{% endfor %}</tr>
+<tr>{% for kind in ("level", "best") %}<th class="num first">Toi</th><th class="num">Eux</th><th>Clé par clé{{ numbers(page) }}</th><th class="num">Hors de leur fourchette</th>{% endfor %}</tr></thead>
+<tbody>
+{% for row in rows %}
+<tr><td>{{ name(row) }}</td>{% for kind in ("level", "best") %}{% set strip = row.strips.get(kind) %}{% if strip %}<td class="num first">{{ strip.ours }}</td><td class="num">{{ strip.theirs }}</td><td class="sc">{{ drawing(row, kind, strip, page) }}</td><td class="num">{{ out(strip) }}</td>{% else %}<td class="first note" colspan="4">aucune de tes clés lue à côté d'eux pour cette mesure</td>{% endif %}{% endfor %}</tr>
+{% endfor %}
+</tbody>
+</table>
+</div>{% endmacro %}
+{% macro tips(rows, page) %}{% for row in rows %}{% for kind, strip in row.strips.items() %}<div class="tipc" id="tip-{{ row.key }}-{{ kind }}" role="tooltip" hidden><b>{{ measure(row.name) }}</b> · {{ sample(kind)|lower }}<table><tr><th>Clé</th><th class="num">Toi</th><th class="num">Eux, médiane</th><th class="num">Fourchette</th><th class="num">Joueurs</th></tr>{% for mark in strip.marks %}{% set key = page.keys[mark.number - 1] %}<tr><td>{{ mark.number }} · {{ key.dungeon }} +{{ key.level }}</td><td class="num">{{ mark.ours }}</td><td class="num">{{ mark.median }}</td><td class="num">{{ mark.low }} à {{ mark.high }}</td><td class="num">{{ mark.players }}</td></tr>{% endfor %}</table></div>
+{% endfor %}{% endfor %}{% endmacro %}
+{% macro standing(beside) %}{% if beside.standing == "compared" %}<b>+{{ beside.level }}</b>, {{ beside.players }} joueurs{% if beside.players < beside.wanted %} sur {{ beside.wanted }} voulus{% endif %}{% if beside.item_level %}, niveau d'objet {{ beside.item_level }}{% endif %}{% elif beside.standing == "other_spec" %}autre spécialisation{% elif beside.standing == "no_sample" %}aucun échantillon tiré{% elif beside.standing == "too_few" %}{{ beside.players or "aucun" }} joueur{{ s(beside.players) }} : il en faut {{ least_players }}{% elif beside.standing == "too_far" %}échantillon à +{{ beside.level }} : plus d'un niveau d'écart{% else %}la clé ou ses joueurs n'ont pas pu être lus{% endif %}{% endmacro %}
diff --git a/src/wowperf/keys/pages/render.py b/src/wowperf/keys/pages/render.py
new file mode 100644
index 00000000..860716c1
--- /dev/null
+++ b/src/wowperf/keys/pages/render.py
@@ -0,0 +1,38 @@
+# ABOUTME: Renders the page of one character's keys: Jinja over this folder and the common base.
+# ABOUTME: Escaping on, one tooltip script, and nothing loaded but the icons.
+
+from functools import cache
+from pathlib import Path
+
+from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, StrictUndefined
+
+from wowperf.adapters.render.html import BASE_DIR
+from wowperf.adapters.render.icons import icon_name, with_icon_rules
+from wowperf.domain.comparison.sample import MIN_SAMPLE_FOR_AGGREGATE
+from wowperf.keys.page_model import LEAST_KEYS, KeysPage
+
+PAGES_DIR = Path(__file__).parent
+
+
+@cache
+def environment() -> Environment:
+    """The common base is the one folder of the core a template here can name, as `base/…`."""
+    made = Environment(
+        loader=ChoiceLoader(
+            [FileSystemLoader(PAGES_DIR), PrefixLoader({"base": FileSystemLoader(BASE_DIR)})]
+        ),
+        autoescape=True,
+        trim_blocks=True,
+        lstrip_blocks=True,
+        keep_trailing_newline=True,
+        undefined=StrictUndefined,
+    )
+    made.filters["icon_name"] = icon_name
+    made.globals["least_keys"] = LEAST_KEYS
+    made.globals["least_players"] = MIN_SAMPLE_FOR_AGGREGATE
+    return made
+
+
+def render_keys_page(page: KeysPage) -> str:
+    """One self-contained page: one inline script, which only shows and places its tooltips."""
+    return with_icon_rules(environment().get_template("keys.html.j2").render(page=page))
diff --git a/src/wowperf/keys/pages/theme.css b/src/wowperf/keys/pages/theme.css
new file mode 100644
index 00000000..007ba02d
--- /dev/null
+++ b/src/wowperf/keys/pages/theme.css
@@ -0,0 +1,25 @@
+.band{padding-block:clamp(24px,3.5vw,48px);padding-left:max(4vw,16px);padding-right:max(4vw,16px)}
+.alt{background:var(--panel)}
+.wrap{max-width:1240px;margin:0 auto}
+.lede{font-size:18px;max-width:64ch}
+.top{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:28px;align-items:end}
+.scroll{overflow-x:auto}
+.ic{display:inline-block;width:18px;height:18px;margin-right:6px;border-radius:3px;background-size:cover;vertical-align:-4px}
+.meth li{margin-bottom:8px}
+details>summary{cursor:pointer;margin:12px 0 8px;font-weight:600}
+.st{display:block;overflow:visible}
+.st rect{fill:var(--kr2)}
+.st path{stroke:var(--kr);stroke-width:2;fill:none}
+.st circle{fill:var(--bg);stroke:var(--n1);stroke-width:2}
+.st circle.out{fill:var(--n1)}
+.st circle.un{stroke:var(--ink2)}
+.sth{display:flex;font-size:11px;line-height:14px;font-weight:400;color:var(--ink2)}
+.sth span{flex:0 0 14px;text-align:center}
+td.sc{padding:4px 8px}
+td.first,th.first{border-left:1px solid var(--rule)}
+.key{display:inline-block;vertical-align:-3px;margin-right:6px}
+.tips{max-width:460px}
+.tipc table{font-size:12px;margin-top:4px}
+.tipc td,.tipc th{padding:1px 6px;white-space:nowrap}
+.code{font:12px/1.5 ui-monospace,Consolas,monospace;overflow-wrap:anywhere;user-select:all}
+@media(max-width:900px){.top{grid-template-columns:minmax(0,1fr)}}
````

And what is written of it:

````diff
diff --git a/.claude/rules/code.md b/.claude/rules/code.md
index b0b08bde..54b815b4 100644
--- a/.claude/rules/code.md
+++ b/.claude/rules/code.md
@@ -53,9 +53,9 @@ Before implementing new functionality:
 
 Every page starts from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
 the palette and the parts any page draws, and `tips.js`, the tooltip engine. It is the one folder
-of the core a template of the lab can name, as `base/…`, and it holds those two files only;
+of the core a template of the lab or of the keys can name, as `base/…`, and it holds those two files only;
 `tests/lab/test_kit.py` and `tests/adapters/render/test_base.py` hold both. What only the lab draws
-stays in its own `theme.css`, and what only the core draws in `report.css.j2`
+stays in its own `theme.css`, what only the keys draw in theirs, and what only the core draws in `report.css.j2`
 (`docs/plans/2026-12-25-common-page-base-design.md`). Every panel of a page sits in one box,
 which the engine places, and a host names one panel or several, shown in the order named.
 
diff --git a/.claude/rules/keys.md b/.claude/rules/keys.md
index c8a3bdd0..7a207c59 100644
--- a/.claude/rules/keys.md
+++ b/.claude/rules/keys.md
@@ -33,7 +33,7 @@ Everything is under `keys-data/`, which git ignores, and the base is rebuilt fro
 - **`keys.duckdb`** (`tables.py`). One schema version: a change to a table, or to what fills it, raises
   `SCHEMA_VERSION`, and a base of another version is refused with the command that rebuilds it. A key that is not loaded
   has no row in `runs` nor in `reference_runs`: `loaded`, in the table `samples`, counts the players whose key is, and a
-  median over a sample is read against it.
+  median over a sample is read against it. What the table `measures` holds is below, "The page".
 
 `keys add` and `keys references`, but for `--ask`, `keys load` and `keys purge --yes` run one at a time over a data
 folder: each holds a lock of the operating system on `keys.lock` there (`alone.py`), which goes with the program however
@@ -163,6 +163,39 @@ first `keys references` spends about 10 to open and 48 on the boards. By those f
 one gets there in several runs, since a sample drawn whole reads no board again. `--ask` reads the boards too, and keeps
 none.
 
+## The page
+
+`keys page` writes one character's keys of one season beside their two samples, in French, from the base alone. It names
+no teammate and no player of a sample, and gives no verdict on progress: the design, section 8, says why.
+
+**The figures are in the table `measures`**, one row for each measure of each key beside each sample, and a load fills
+it (`measure.py`, `load.py`). They are the core's own, by `comparison_measures`, but for five of the whole key that no
+comparison of the core holds: the character's deaths and the party's, interrupts, item level, and the length, which is
+there only where every key is of one level. The core finds a member of a sample by name: each is handed over alone, so
+that no namesake is read in their place. A load measures again only the keys whose own answers, players or players'
+answers changed, one dungeon at a time, by reading the raw answers of the players again. A key whose answers no longer
+can be is named, and left out of what it was read for.
+
+A key is read beside a sample of its dungeon and specialisation, one key level apart at most, with three players loaded
+at least: `Standing` (`page_model.py`) names each other case, and the page says it on the key's line.
+
+**What is counted.** A cast or a buff has a median and a range over the players who have it alone, and for a cast three
+times at least. So a key is counted on it only where eight players in ten do (`LEAST_SHARE`): with fewer, a figure below
+the range is in the middle of the sample, and one cast in three came out below on real keys, against one in seven. Nor
+is one counted that the core does not judge, as a buff never seen on the character. What is counted falls under the
+range, in it, or above: this is read here, from the range, and not from the core's verdict, which the page does not
+show.
+
+**What is set in front** is a measure out of the range on one same side in half of the counted keys at least, over five
+or more, beside either sample. Beside ten players, an eleventh drawn like them falls under the range one time in
+eleven, and the page says so. The others are folded, none is left out.
+
+**The drawing** has one column a key, in the order played, the same in every row. Both strips of a row share a scale,
+which starts at zero only where the figures do, and spans a quarter of its highest value at least (`LEAST_SPAN`). A
+key's own state is in the tooltip as figures, and the count beside the drawing in words.
+
+What the note says of the character, and the points judged from it, is not built.
+
 ## What a removal takes
 
 `keys purge` (`purge.py`) takes the base first, written afresh so that nothing of whoever leaves stays in its file
diff --git a/CLAUDE.md b/CLAUDE.md
index 36b51c08..93edb167 100644
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -145,6 +145,7 @@ references', on this machine alone and with a purge, by the owner's decision of
 | `uv run wowperf keys references <character-url> [--zone ID] [--spec NAME] [--count N] [--ask] [--max-points N] [--reserve F] [--data-dir DIR]` | Keep, per dungeon, two samples of `--count` players at a character's best kept key level: the nearest in score in their region, the world's best; spends quota, leaving `--reserve`; `--ask` only counts |
 | `uv run wowperf keys load [--data-dir DIR]` | Rebuild the base of keys from the raw answers; offline |
 | `uv run wowperf keys query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--data-dir DIR]` | Ask the base of keys one `SELECT`, read-only; offline |
+| `uv run wowperf keys page <character-url> [--zone ID] [--spec NAME] [--data-dir DIR] [--out DIR]` | Write a character's page, in French: keys beside both samples; offline |
 | `uv run wowperf keys purge [--character URL] [--references] [--zone ID] [--yes] [--data-dir DIR]` | Remove a guest, or with `--references` samples, of `--zone` or the address's zone if any; a key needed elsewhere stays; no match is refused; without `--yes` it only counts; for good |
 | `uv run wowperf lab provision <url> [--fight N]... [--others] [--max-points N] [--ask] [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the lab's raw store under `--data-dir` (default `lab-data/`), then into `lab.duckdb` beside it; `--others` files the named ones as another guild's; spends quota, leaving `--reserve`; `--ask` only counts |
 | `uv run wowperf lab follow <url> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]` | Follow one of our reports while it is being logged: read each boss pull once it is over, and write its boss's night page again; spends quota, until Ctrl+C or an hour without a change |
@@ -163,10 +164,9 @@ references', on this machine alone and with a purge, by the owner's decision of
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Gzip the raw store's large streams still in plain JSON; only counts without `--yes` |
 | `uv run wowperf lab purge [--boss ID] [--only here\|bucket] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one, then in the shared bucket too, for everybody; without `--yes` it only counts; for good |
 
-Five commands read a report and take a report URL or a bare report code; `character`, `keys add` and
-`keys references` take a character page URL instead, with `?zone=` or `--zone` naming the season, and
-`keys purge` takes one in `--character`. All but `keys purge` print what they spent of the hourly points, by operation.
-Of the lab's commands and the keys', those whose row says so spend quota and print it the same way. A
+`<url>` is a report's address or bare code, `<character-url>` a character page's, with `?zone=` or
+`--zone` naming the season. What spends quota prints the hourly points it spent, by operation: the
+first six commands, and each whose row says so. A
 page of the lab may fetch a night no base holds, unless given `--source`. The others are offline, but
 for the raid's bucket.
 
diff --git a/README.md b/README.md
index c238993d..590e75ab 100644
--- a/README.md
+++ b/README.md
@@ -188,6 +188,14 @@ the ten best of the world. A whole draw over eight dungeons costs about 4,300 po
 drawn and about what it costs; under a `--max-points` too low for every board, the samples drawn are kept and the same
 command goes on with the others.
 
+```bash
+uv run wowperf keys page https://www.warcraftlogs.com/character/eu/<realm>/<name>?zone=<id>
+```
+
+`keys page` writes one page, in French, under `out/keys/`: each key of the character in the order they were played,
+beside the range and the median of both samples, for casts, buffs, debuffs, statistics, deaths and interrupts, with
+the talents most of the best players share. It names no other player, and spends nothing.
+
 `keys purge --references` counts the samples and says whose they are, and `--yes` removes them: every one, or with
 `--character <url>` that character's, of the season the address or `--zone` names, if one does. `keys query --schema`
 lists what can be asked, and `keys load` rebuilds the database from the answers already fetched. Nothing leaves your
diff --git a/docs/how-it-works.md b/docs/how-it-works.md
index 8858ad2c..68cd82f3 100644
--- a/docs/how-it-works.md
+++ b/docs/how-it-works.md
@@ -432,6 +432,8 @@ src/wowperf/
 │   ├── streams.py         every stream of one key, read from the API or from the raw answers
 │   ├── fetch.py · raw.py  fetches the keys not here yet, and where their answers are
 │   ├── tables.py · rows.py · judge.py · load.py    the schema, and what fills it — `keys load`
+│   ├── measure.py         one key beside a sample, by the core's own comparison
+│   ├── page_rows.py · page_model.py · pages/    a character's page, in French — `keys page`
 │   └── purge.py           the removal of a guest, or of samples — `keys purge`
 └── lab/                   the raid lab, `wowperf lab …` — a component apart
     ├── raw_store.py       the two sides of the raw store, ours and other guilds', each a folder of `storage/files.py`
@@ -525,6 +527,7 @@ The base of Mythic+ keys has its commands under `wowperf keys`:
 | `keys references` | a character's ranked keys, the score boards at the level of the best one kept, then each player's key, from the API | the raw answers, `samples.json`, then the base |
 | `keys load` | the raw answers, `people.toml` and `samples.json` | the base, whole |
 | `keys query` | the base | the answer to one `SELECT`, printed or written to a file |
+| `keys page` | the base | one character's page, in French: each of their keys beside their two samples |
 | `keys purge` | who is followed, and the samples | the base, `people.toml` and `samples.json` without a guest, or without the samples of one character, of one season or all; the keys nothing else needs are removed |
 
 The raid lab's commands sit under `wowperf lab`, and write their pages in French:
````

- [ ] **Step 4: Run the checks**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/keys tests/lab/test_kit.py tests/adapters/render tests/test_boundaries.py tests/test_claude_md.py tests/test_skills.py`
Expected: all pass, the documents of step 3 included.
Run the gate's wheel check, or `uv build --wheel --out-dir <a temporary folder>`, and see `wowperf/keys/pages/keys.html.j2`, `kit.html.j2` and `theme.css` in it.

- [ ] **Step 5: Commit**

```bash
git add tests/e2e/test_keys_e2e.py \
  tests/keys/test_page.py \
  tests/keys/test_page_cli.py \
  .claude/rules/code.md \
  .claude/rules/keys.md \
  .github/workflows/gate.yml \
  CLAUDE.md \
  README.md \
  docs/how-it-works.md \
  src/wowperf/cli.py \
  src/wowperf/keys/pages/__init__.py \
  src/wowperf/keys/pages/keys.html.j2 \
  src/wowperf/keys/pages/kit.html.j2 \
  src/wowperf/keys/pages/render.py \
  src/wowperf/keys/pages/theme.css
git commit -F - <<'MESSAGE'
Add wowperf keys page

A character reads, on one page and in French, each of their keys beside the
players nearest their score and the best at the same key, in the order they
were played. It counts and describes, names nobody else, and does not say
whether they progress: twenty keys cannot.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 5: The real page, and the end of the plan

**Files:**
- Modify: `docs/plans/2026-12-30-mplus-keys-base-design.md`, `docs/plans/README.md`
- Delete: `docs/plans/2026-12-31-mplus-keys-page-plan.md`

**Interfaces:** none.

- [ ] **Step 1: Run the whole suite**

Run: `uv run pytest -q -n auto --dist worksteal`
Expected: all pass.

- [ ] **Step 2: Run the live tests, on the owner's word**

They need the owner's credentials and `WOWPERF_E2E_CHARACTER`, spend 380 points at most by their ceilings, write to temporary folders, and remove what they kept.

Run: `uv run pytest -q -m e2e tests/e2e/test_keys_e2e.py`
Expected: 2 passed. A failure is a defect to fix with an offline test first, not a reason to weaken this one.

- [ ] **Step 3: Write the owner's page from a private copy of their keys**

Copy `keys-data/` of the main checkout to a temporary folder, leaving `keys.duckdb` out, and never write to the original.

Run: `uv run wowperf keys load --data-dir <the copy>`, then `uv run wowperf keys page <their character page> --data-dir <the copy> --out <the copy>/out`
Expected: every key loaded, none left out, and two lines that count the keys read beside each sample.

Serve the page over HTTP and read it at 1440 pixels: no table scrolls sideways, a tooltip opens on a strip and holds one line a key, the folded tables open, the icons load. Report how often each state occurs, by `Standing` and by `Side`; a state that never does is said. On the trial, over 20 keys: 38 comparisons read of 40, and 2 `too_few`, their sample holding nobody; `other_spec`, `no_sample`, `too_far` and `unread` did not occur, since the keys are all of one specialisation and within a level of their samples, so tests alone show them.

- [ ] **Step 4: Close the plan**

In the design, `Slices 1 and 2 are built; slices 3 and 4 are not.` becomes `Slices 1 and 2 are built, and slice 3 but for its note; slice 4 is not.` The last sentence of the document, which says that the ten-player samples of the owner's own keys are still to be drawn, becomes: `The ten-player samples were drawn on 2026-12-31, on the owner's word: 150 keys for 4,283 points, 15 samples of 16 whole, and one missing since the board of its region stops above the character's score.` After it, add:

```markdown
**Slice 3**, the page, planned and built from 2026-12-31, in one pull request. Its note is still to be built.

```

followed by "What this plan settles against the design", above, whole, and by the counts of step 3. Name the pull request in the first line.

Section 8 gets a note under its list: `> **Settled by slice 3** (section 15): one drawing serves parts 1 and 2, talents are a code and not a measure, and the note's points are still to be built.`

In `docs/plans/README.md`, the row of `mplus-keys-base` says `slices 1 and 2 are built, and slice 3 but for its note` in place of `slices 1 and 2 are built`.

Then `git rm docs/plans/2026-12-31-mplus-keys-page-plan.md`, and see that nothing still names it: `uv run python -m tests.design_index docs/plans` prints no complaint.

- [ ] **Step 5: Commit**

```bash
git add docs/plans/2026-12-30-mplus-keys-base-design.md docs/plans/README.md
git commit -F - <<'MESSAGE'
Close the plan of the page of keys

Its last task is built. What it settled against the design is in the design,
which says that the note is still to come.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

- [ ] **Step 6: Once merged, the owner's own base**

The schema changed: `keys-data/keys.duckdb` of the main checkout is deleted by its owner, then `uv run wowperf keys load` fills it again, offline, in a few minutes, and `uv run wowperf keys page <their character page>` writes the page. The samples and the raw answers stay: nothing is paid for again.
