# Raid lab, slice 1: foundations — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One of our raid nights is fetched into a local raw store and a DuckDB database, and can be queried offline, positions included.

**Architecture:**
- **The provisioner runs the core's own assembly.** It drives `assemble_encounter`, a function extracted from `WclRunRepository.load_encounter`, through a payload source that answers from the raw store and fetches only what is missing. The raw store therefore holds exactly what the core needs to rebuild a `LoadedEncounter` offline, plus the lab's own two streams: damage taken with positions, and one aura table per player.
- **The loader replays the raw store.** It rebuilds each pull through the same assembly for the fight and player rows, and reads raw event rows straight from the stored responses for the event tables. Those rows keep the `x`, `y`, `resourceActor` and hit-point fields that ingestion drops.

**Tech Stack:** Python 3.12, uv, Typer, httpx, pydantic, DuckDB (new dependency), pytest, mypy strict, ruff.

**Spec:** `docs/plans/2026-12-19-raid-lab-design.md`. Read it before any task; slice 1 is its §11 row 1. Every task below argues from it.

## Global Constraints

Every task's requirements include these.

**Toolchain**
- `uv` is the only toolchain. In Git Bash on this machine, run `export PATH="$HOME/.local/bin:$PATH"` and `export PYTHONIOENCODING=utf-8` before `uv`.
- `uv run ruff check .`, `uv run mypy` (no paths) and `uv run pytest` must all pass before every commit. mypy runs `strict = true` over `src` and `tests`. ruff selects `E, F, I, UP, B` with line length 100.

**Code**
- Every new `.py` file starts with two lines beginning `# ABOUTME: `, then a blank line. Empty `__init__.py` files carry none.
- Code, comments, docstrings, commit messages and documentation are in English.
- Never remove a comment unless it is provably false. Moving a docstring with the code it describes is not removal.

**Tests**
- Test first, every time: write the test, run it, see it fail for the expected reason, then write the code.
- The only fake allowed is `httpx.MockTransport` at the HTTP boundary, as the rest of the suite does. There is none in end-to-end tests.
- Test output must be pristine.
- Character names in `tests/` are `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` only.
- The players of reports `cW38jmwdnZfbHVL4`, `6Kx1P9GbNXrcLdHa` and `6jHcTvtB4XAMGZag` are real people. Refer to them by class, spec, role or index, never by name, in code, tests, commits and documents.
- For `cW38jmwdnZfbHVL4`, fight 2 is the canonical kill and fight 30 the canonical wipe.

**Boundaries**
- **The domain performs no I/O.** Nothing under `src/wowperf/domain/` imports adapters, `httpx`, `jinja2`, `typer` or `duckdb`.
- **The core never imports the lab**, except `src/wowperf/cli.py`, the composition root. **`duckdb` is imported under `src/wowperf/lab/` only.** Task 2 adds the test that enforces both.
- **Never invent an API field name.** Every field the lab reads is verified, with a date, in `.claude/skills/wcl-api/SKILL.md`. Task 1 verifies and records the position fields before any later task uses them.
- **Timestamps are stored in milliseconds**, as integers, and rounded only for display (design §6.2, §10).

**Secrets and data**
- `WCL_CLIENT_ID` and `WCL_CLIENT_SECRET` are never read, printed, committed or put on a command line. `.env` is UTF-16 and is never opened.
- Nothing under `cache/` is deleted.
- The lab's data directory, `lab-data/`, never enters git.

**Git**
- Commits use the imperative mood, with no `feat:`-style prefix. The body says why.
- Commit messages are plain ASCII: a `§` is mangled. Each ends with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Stage files by name. Never use `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`.
- State any git flag, and why, before using it.
- In a worktree session, call git as `/mingw64/bin/git`.

---

## Deviations from the design, for the owner to confirm

Each was decided while writing this plan, because the code read for it showed something the design did not settle.

1. **`src/wowperf/cli.py` imports the lab.** The design (§4.3) says the core never imports `lab`. But the commands are registered in `cli.py`, which already builds every client and prints every cost breakdown. The boundary test therefore exempts `cli.py` alone, and names it the composition root in `CLAUDE.md`.
2. **A stored response carries no cost of its own.** The design's raw file (§6.1) holds "the points it cost". A query's cost is known only when the next quota reading arrives, so it cannot be written beside its response (`wcl-api`, "A reading reports the spend before its own query is billed"). The command prints its cost breakdown by operation, as every command does, and Task 8 records the night's figure in `wcl-api`.
3. **The lab also fetches the plain damage-taken stream.** The core's assembly asks for it. The positions stream is a second query, adding a few points a pull; Task 1 measures how many. Passing a lab-only query into the core's assembly would have cost more in clarity than it saves.
4. **A pull's streams are committed together, once the whole pull has arrived.** Resumption is still per stream: a later run replays every stream on disk and fetches only the missing ones. A pull cut off midway is fetched again.
5. **After the client's own two waits, a refused pull waits for the reset once and is fetched again.** A second refusal stops the command. Every pull committed before it stays on disk.
6. **An `abilities` table** (ability names and icons, per report) is added. The design's §6.2 does not list it, but every readable query needs it.
7. **Slice 1's schema holds what slice 1 loads.** The rest of §6.2 arrives with the slice whose views read it, its streams included:
   - `findings` and the players' `role` come with slice 2;
   - phase transitions, damage done by target and enemy deaths come with slice 3;
   - the guild in a fight's provenance comes with slice 4, which brings other guilds;
   - `zones` comes with slice 5.

   `fights.side` already says ours or others.
8. **A fight's partition is stored only when it comes from the report's own rankings row.** On a wipe there is no such row, and the core's assembly falls back to `data/season.toml`, whose value §6.4 records as stale. The lab stores NULL there rather than a value it knows to be wrong. The `partition_source` column says which source the core used.

## File map

| File | Responsibility | Task |
|---|---|---|
| `.claude/skills/wcl-api/SKILL.md` | Dated measurements; the terms-of-service section scoped | 1, 2, 8 |
| `tests/test_boundaries.py` | Import boundaries: a pure domain, the lab kept apart, DuckDB confined | 2 |
| `CLAUDE.md` | Invariants scoped core and lab; the lab commands | 2, 7 |
| `src/wowperf/adapters/cache/disk.py` | Docstring scoped (Task 2); `write_atomically` extracted (Task 4) | 2, 4 |
| `src/wowperf/adapters/wcl/repository.py` | `assemble_encounter` and its readers, extracted from `load_encounter` | 3 |
| `tests/adapters/wcl/test_repository.py` | Raid fixture payloads lifted to module level, behind `raid_payload` | 3 |
| `tests/adapters/wcl/test_assemble_encounter.py` | The seam builds what `load_encounter` builds | 3 |
| `src/wowperf/lab/__init__.py`, `tests/lab/__init__.py` | Packages | 4 |
| `src/wowperf/lab/raw_store.py` | Raw store, replay source, recording source | 4 |
| `tests/lab/test_raw_store.py` | Raw store behaviour | 4 |
| `tests/adapters/cache/test_write_atomically.py` | The extracted atomic write | 4 |
| `src/wowperf/adapters/wcl/client.py` | `WclClient.last_quota` | 5 |
| `tests/adapters/wcl/test_last_quota.py` | Its behaviour | 5 |
| `src/wowperf/adapters/wcl/ingest.py` | `boss_fights`, extracted from `select_raid_fight` | 5 |
| `tests/adapters/wcl/test_boss_fights.py` | Its behaviour | 5 |
| `src/wowperf/adapters/wcl/queries.py` | `DAMAGE_TAKEN_POSITIONS_QUERY` | 5 |
| `src/wowperf/lab/provision.py` | Provisioning, budget reserve, retry after a refusal | 5 |
| `tests/lab/fixture.py` | The lab's offline API: the core's raid fixture plus the lab's streams | 5 |
| `tests/lab/test_provision.py` | Provisioning behaviour | 5 |
| `pyproject.toml`, `uv.lock` | DuckDB dependency | 6 |
| `src/wowperf/lab/store.py` | DuckDB schema, positions view, loader | 6 |
| `tests/lab/test_store.py` | Loader behaviour, DuckDB's locking | 6 |
| `src/wowperf/cli.py` | `build_client` split out; `wowperf lab provision` and `wowperf lab load` | 7 |
| `.gitignore` | `/lab-data/` | 7 |
| `tests/lab/test_lab_cli.py` | The two commands, offline | 7 |
| `tests/e2e/test_lab_e2e.py` | One canonical pull, live | 7 |
| `docs/plans/2026-12-19-raid-lab-design.md` | DuckDB's locking result in §12 | 6 |

---

### Task 1: Measure what the design left open

No repository code. A probe spends quota on one of our own pulls and prints counts and costs only, never a name. Its results go into `wcl-api` before any later task relies on them (design §12).

**Files:**
- Create, outside the repository: `lab_probe.py` in your session scratchpad (throwaway, never committed)
- Modify: `.claude/skills/wcl-api/SKILL.md` (a new section after "The event stream, probed for a death recap")

**Interfaces:**
- Consumes: `wowperf.cli.build_repository`, `fetch_all_events`, `select_raid_fight`, `CASTS_QUERY`, `DAMAGE_TAKEN_QUERY`, `FIGHTS_QUERY`, `WclClient.costs.by_operation()`.
- Produces: the dated facts that Tasks 5 and 6 rely on:
  - the `x` and `y` fields on rows whose `resourceActor` is 1 (friendly casts) or 2 (damage taken);
  - the same events with and without `includeResources`.

- [ ] **Step 1: Write the probe**

Write this to `lab_probe.py` in your scratchpad:

```python
# ABOUTME: Probe for the raid lab design's open measurements (2026-12-19 design, section 12).
# ABOUTME: Spends quota on one of our own pulls and prints counts and costs only, never a name.

import statistics
import sys
import tempfile
from bisect import bisect_left
from collections import Counter
from pathlib import Path
from typing import Any

from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import select_raid_fight
from wowperf.adapters.wcl.pagination import fetch_all_events
from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_QUERY, FIGHTS_QUERY
from wowperf.cli import build_repository

EVENTS = """
query {name}($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {{
  reportData {{
    report(code: $code, allowUnlisted: true) {{
      events(
        dataType: {data_type}
        hostilityType: {hostility}
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        {flag}
        limit: 10000
      ) {{
        data
        nextPageTimestamp
      }}
    }}
  }}
}}
"""

TYPE = """
query ProbeType($name: String!) {
  __type(name: $name) {
    name
    fields { name type { kind name ofType { kind name ofType { kind name } } } }
  }
}
"""

IDENTITY = (
    "timestamp", "type", "sourceID", "sourceInstance", "targetID",
    "abilityGameID", "amount", "unmitigatedAmount", "absorbed",
)


def events_query(name: str, data_type: str, hostility: str, resources: bool) -> str:
    flag = "includeResources: true" if resources else ""
    return EVENTS.format(name=name, data_type=data_type, hostility=hostility, flag=flag)


def identity(event: dict[str, Any]) -> tuple[Any, ...]:
    return tuple(event.get(key) for key in IDENTITY)


def leaf(kind: dict[str, Any]) -> tuple[str, str]:
    while kind.get("ofType"):
        kind = kind["ofType"]
    return kind["kind"], kind["name"]


def nearest_distances(hits: list[dict[str, Any]], casts: list[dict[str, Any]]) -> list[float]:
    """Yards between each positioned hit and its victim's nearest positioned cast, within 1.5 s."""
    tracks: dict[int, list[tuple[int, int, int]]] = {}
    for cast in casts:
        if cast.get("resourceActor") == 1 and "x" in cast and "y" in cast:
            tracks.setdefault(cast["sourceID"], []).append((cast["timestamp"], cast["x"], cast["y"]))
    times = {actor: [sample[0] for sample in sorted(samples)] for actor, samples in tracks.items()}
    tracks = {actor: sorted(samples) for actor, samples in tracks.items()}
    distances = []
    for hit in hits:
        actor = hit.get("targetID")
        if hit.get("resourceActor") != 2 or "x" not in hit or actor not in tracks:
            continue
        at = bisect_left(times[actor], hit["timestamp"])
        near = [tracks[actor][i] for i in (at - 1, at) if 0 <= i < len(tracks[actor])]
        best = min(near, key=lambda sample: abs(sample[0] - hit["timestamp"]))
        if abs(best[0] - hit["timestamp"]) <= 1500:
            distances.append(((best[1] - hit["x"]) ** 2 + (best[2] - hit["y"]) ** 2) ** 0.5 / 100)
    return distances


def main(report_code: str, fight_id: int) -> None:
    client = build_repository(Path(tempfile.mkdtemp(prefix="lab-probe-"))).client

    def execute(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        return client.execute(query, variables)

    report = execute(FIGHTS_QUERY, {"code": report_code})["reportData"]["report"]
    fight = select_raid_fight(report["fights"], fight_id)
    window = {
        "code": report_code,
        "fightId": fight_id,
        "startTime": float(fight["startTime"]),
        "endTime": float(fight["endTime"]),
    }

    plain = fetch_all_events(execute, DAMAGE_TAKEN_QUERY, window)
    rich = fetch_all_events(
        execute, events_query("ProbeDamageTakenResources", "DamageTaken", "Friendlies", True), window
    )
    print("1. damage taken rows, plain then with the resource flag:", len(plain), len(rich))
    print("   same events in the same order:", [identity(e) for e in plain] == [identity(e) for e in rich])
    print("   resourceActor values:", dict(Counter(e.get("resourceActor") for e in rich)))
    for actor in (1, 2):
        rows = [e for e in rich if e.get("resourceActor") == actor]
        print(
            f"   resourceActor {actor}: {len(rows)} rows; x and y on "
            f"{sum('x' in e and 'y' in e for e in rows)}; hitPoints on "
            f"{sum('hitPoints' in e for e in rows)}; maxHitPoints on "
            f"{sum('maxHitPoints' in e for e in rows)}"
        )
    print("   keys on resourceActor 2 rows:", sorted({k for e in rich if e.get("resourceActor") == 2 for k in e}))

    casts = fetch_all_events(execute, CASTS_QUERY, window)
    positioned = [e for e in casts if e.get("resourceActor") == 1]
    print("2. friendly casts:", len(casts), "; resourceActor values:", dict(Counter(e.get("resourceActor") for e in casts)))
    print(f"   resourceActor 1: x and y on {sum('x' in e and 'y' in e for e in positioned)} of {len(positioned)}")

    distances = nearest_distances(rich, casts)
    if len(distances) >= 10:
        print(
            f"3. hits matched to their victim's own cast within 1.5 s: {len(distances)}; "
            f"median {statistics.median(distances):.1f} yd; "
            f"90th percentile {statistics.quantiles(distances, n=10)[-1]:.1f} yd"
        )
    else:
        print("3. fewer than ten hits matched a cast position of their victim:", len(distances))

    enemy = fetch_all_events(
        execute, events_query("ProbeEnemyCastsResources", "Casts", "Enemies", True), window
    )
    print("4. enemy casts with the flag:", len(enemy), "; resourceActor values:", dict(Counter(e.get("resourceActor") for e in enemy)))
    print(f"   x and y on {sum('x' in e and 'y' in e for e in enemy)} of {len(enemy)}")

    done = fetch_all_events(
        execute, events_query("ProbeDamageDone", "DamageDone", "Friendlies", False), window
    )
    print("5. damage done rows:", len(done), "; keys:", sorted({k for e in done for k in e}))

    def fields(type_name: str) -> dict[str, tuple[str, str]]:
        found = execute(TYPE, {"name": type_name})["__type"]
        if found is None:
            return {}
        return {field["name"]: leaf(field["type"]) for field in found["fields"] or []}

    try:
        zone = fields("Zone")
        print("6. Zone fields:", sorted(zone))
        if "partitions" in zone:
            partition = fields(zone["partitions"][1])
            print("   partition type", zone["partitions"][1], "fields:", partition)
            scalars = [name for name, (kind, _) in partition.items() if kind in ("SCALAR", "ENUM")]
            encounter = fields("Encounter")
            if "zone" in encounter and scalars:
                names = " ".join(name for name in ("id", "name") if name in zone)
                query = (
                    "query ProbePartitions($id: Int!) { worldData { encounter(id: $id) { "
                    f"zone {{ {names} partitions {{ {' '.join(scalars)} }} }} }} }} }}"
                )
                answer = execute(query, {"id": int(fight["encounterID"])})
                print("   partitions:", answer["worldData"]["encounter"]["zone"])
            else:
                print("   Encounter fields:", sorted(encounter))
    except WclError as error:
        print("6. the partition probe was refused:", error)

    client.rate_limit()  # prices the last probe query, which no later reading would
    print("7. cost by operation:")
    for row in client.costs.by_operation():
        print(f"   {row.operation}: {row.calls} calls, {row.points:.2f} points")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
```

- [ ] **Step 2: Run it on one of our own pulls**

The pull is fight 27 of the 17 December night. If the probe answers "Fight 27 is not a boss fight", run `uv run wowperf progression jMB8vZQWh7N6PyD1`. It costs about 3 points, cold, and prints the attempts. Pick the longest one instead.

Run, from the repository root so that `.env` is found:

```bash
uv run python "<scratchpad>/lab_probe.py" jMB8vZQWh7N6PyD1 27
```

Expected: the numbered lines 1 to 7. It costs roughly 10 to 30 points; line 7 says exactly.

- [ ] **Step 3: Check the three assumptions the later tasks stand on**

Stop and report to the owner, without writing code, if any of these fails. Each one breaks a design assumption (§6.3):
- **Line 1:** the two counts differ, or "same events in the same order" is `False`. One damage-taken stream would then not give both the damage and the positions.
- **Line 2:** fewer than nine in ten `resourceActor 1` rows carry `x` and `y`.
- **Line 3:** the median is above 5 yd, or fewer than ten hits were matched. The position on a `resourceActor 2` row would then not be shown to be the victim's.

- [ ] **Step 4: Record the measurements in `wcl-api`**

Add a section `## Positions, and what the resource flag adds` right after the section "The event stream, probed for a death recap" in `.claude/skills/wcl-api/SKILL.md`. Write one dated paragraph per finding, quoting the probe's own figures, and name the report and fight. Cover these:
- **Friendly casts carry the caster's position on `resourceActor: 1` rows.** Give the count of rows with `x` and `y`. Units are hundredths of a yard, measured 2026-12-03 on report `VMjt1LRAqaKpd2Gz` (design §6.3).
- **Damage taken with `includeResources: true` returns the same events as without it** (line 1). The victim's `x` and `y` sit on `resourceActor: 2` rows (counts, line 1). Their distance to the victim's nearest cast position is line 3's median and 90th percentile.
- **Whether `resourceActor: 2` rows carry `hitPoints` and `maxHitPoints`** (line 1). This settles design §12's second unknown. Say what it means for health curves only if the counts make it plain.
- **What the flag costs on damage taken.** Compare `ProbeDamageTakenResources` with `DamageTaken` (line 7).
- **Whether enemy casts carry a position** with the flag (line 4).
- **The damage-done stream:** rows, pages (its calls in line 7) and points, for the pull's length.
- **What a partition holds** (line 6), or that the probe was refused and why.

Do not add rows to the `## Fields` table. Its test holds every row against `queries.py`, and these are response keys, documented in prose as the table's own note allows.

- [ ] **Step 5: Check the skill still passes its test**

Run: `uv run pytest tests/test_skills.py -q`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add .claude/skills/wcl-api/SKILL.md
git commit -m "Record where positions sit in the event stream, and what the resource flag costs" -m "The raid lab reads player positions from friendly casts and from damage taken, and its design left five costs and meanings unmeasured. A probe on one of our own pulls settles them before any code depends on them." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Enforce the boundaries, and scope the invariants

**Files:**
- Create: `tests/test_boundaries.py`
- Modify: `CLAUDE.md` (section "Invariants not to break")
- Modify: `.claude/skills/wcl-api/SKILL.md` (section "Terms of service")
- Modify: `src/wowperf/adapters/cache/disk.py` (the `DiskCache` docstring only)

**Interfaces:**
- Produces: `imported_modules(path: Path) -> set[str]` and `violations(root: Path, banned: tuple[str, ...], exempt: tuple[Path, ...] = ()) -> list[str]`, both test-local. They also hold the lab's boundaries from Task 4 on.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_boundaries.py`:

```python
# ABOUTME: Holds the repository's import boundaries: the domain stays pure, the lab stays apart.
# ABOUTME: Reads every module's import statements, so a crossing fails here rather than in review.

import ast
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parent.parent / "src" / "wowperf"


def imported_modules(path: Path) -> set[str]:
    """Every module one file imports, as dotted names.

    `from a.b import c` counts both `a.b` and `a.b.c`, because `c` may itself be a
    module: `from wowperf import lab` imports the lab as surely as `import wowperf.lab`.
    A relative import is refused rather than resolved -- this repository has none, and
    a checker guessing at one could wave a crossing through.
    """
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level or node.module is None:
                raise ValueError(f"{path} uses a relative import, which these checks refuse")
            names.add(node.module)
            names.update(f"{node.module}.{alias.name}" for alias in node.names)
    return names


def violations(root: Path, banned: tuple[str, ...], exempt: tuple[Path, ...] = ()) -> list[str]:
    """`file -> module` for every banned import under `root`, outside the exempt paths."""
    found = []
    for path in sorted(root.rglob("*.py")):
        if any(path == skip or skip in path.parents for skip in exempt):
            continue
        for name in sorted(imported_modules(path)):
            if any(name == ban or name.startswith(f"{ban}.") for ban in banned):
                found.append(f"{path.relative_to(root).as_posix()} -> {name}")
    return found


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_a_from_import_counts_the_module_and_each_name_it_takes(tmp_path: Path) -> None:
    module = write(tmp_path / "m.py", "from wowperf import lab\n")

    assert imported_modules(module) == {"wowperf", "wowperf.lab"}


def test_an_import_inside_a_function_is_still_an_import(tmp_path: Path) -> None:
    module = write(tmp_path / "m.py", "def f() -> None:\n    import duckdb\n")

    assert imported_modules(module) == {"duckdb"}


def test_a_relative_import_is_refused_rather_than_guessed(tmp_path: Path) -> None:
    module = write(tmp_path / "m.py", "from . import sibling\n")

    with pytest.raises(ValueError, match="relative import"):
        imported_modules(module)


def test_a_banned_import_is_named_with_the_file_that_makes_it(tmp_path: Path) -> None:
    write(tmp_path / "domain" / "clean.py", "import json\n")
    write(tmp_path / "domain" / "dirty.py", "from httpx import Client\n")

    assert violations(tmp_path / "domain", ("httpx",)) == [
        "dirty.py -> httpx",
        "dirty.py -> httpx.Client",
    ]


def test_an_exempt_file_or_directory_is_not_read(tmp_path: Path) -> None:
    write(tmp_path / "cli.py", "import wowperf.lab\n")
    write(tmp_path / "lab" / "store.py", "import duckdb\n")
    write(tmp_path / "report.py", "import duckdb\n")

    assert violations(
        tmp_path, ("wowperf.lab", "duckdb"), exempt=(tmp_path / "cli.py", tmp_path / "lab")
    ) == ["report.py -> duckdb"]


def test_the_domain_imports_nothing_that_touches_the_outside() -> None:
    banned = (
        "wowperf.adapters", "wowperf.lab", "wowperf.cli", "httpx", "jinja2", "typer", "duckdb",
    )

    assert violations(SOURCE / "domain", banned) == []


def test_only_the_lab_and_the_composition_root_import_the_lab() -> None:
    assert violations(SOURCE, ("wowperf.lab",), exempt=(SOURCE / "lab", SOURCE / "cli.py")) == []


def test_duckdb_is_imported_under_the_lab_only() -> None:
    assert violations(SOURCE, ("duckdb",), exempt=(SOURCE / "lab",)) == []
```

- [ ] **Step 2: Prove the checker can fail**

The five checker tests use synthetic trees, so they pass only if `violations` and `imported_modules` really catch a crossing. To see one fail, change `name.startswith(f"{ban}.")` to `name.startswith(ban + "x")` and run:

Run: `uv run pytest tests/test_boundaries.py -q`
Expected: FAIL in `test_a_banned_import_is_named_with_the_file_that_makes_it`, because `httpx.Client` goes unreported.

Restore `name.startswith(f"{ban}.")`.

- [ ] **Step 3: Run all of them**

Run: `uv run pytest tests/test_boundaries.py -q`
Expected: 8 passed. The three real-tree tests pass because today's tree holds no crossing: the domain imports none of the banned modules, and nothing imports `wowperf.lab` or `duckdb` yet.

- [ ] **Step 4: Scope the invariants in `CLAUDE.md`**

Make three edits.

**Edit 1.** In the bullet "The domain layer performs no I/O", replace

```
  that, behind the ports in `src/wowperf/domain/ports.py`.
```

with

```
  that, behind the ports in `src/wowperf/domain/ports.py`. `tests/test_boundaries.py` reads
  every import under `src/wowperf/domain/` and fails on a crossing.
```

**Edit 2.** Replace

```
- **Never accumulate a corpus of other players' logs.** RPGLogs terms §5d prohibit it.
  Reference runs are fetched for one comparison and cached locally, never warehoused.
```

with

```
- **Never accumulate a corpus of other players' logs.** RPGLogs terms §5d prohibit it.
  Reference runs are fetched for one comparison and cached locally, never warehoused. This
  binds the core; the lab below is scoped apart.
```

**Edit 3.** Between the last invariant bullet, which ends `it renders its art when opened with a connection and names every ability without one.`, and `## Commands`, insert:

```markdown
### The lab component

`src/wowperf/lab/`, run as `wowperf lab`, keeps whole raid nights in a local DuckDB database
for the raid leader's own analysis (`docs/plans/2026-12-19-raid-lab-design.md`). It is a
separate component inside this repository. Every invariant above binds it, except where this
table says otherwise:

| Invariant | Core | Lab |
| --- | --- | --- |
| No corpus of other players' logs | yes | no: a local store that never leaves the machine, with a purge, by the repository owner's decision of 2026-12-19. RPGLogs §2c still binds both: one API client, never several credentials |
| Page language | English | French |
| Boss knowledge | none | in the component's own data files |
| A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |

The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
outside `src/wowperf/lab/` that may, to register its commands. DuckDB is imported under
`src/wowperf/lab/` alone. `tests/test_boundaries.py` enforces both.
```

- [ ] **Step 5: Scope the terms-of-service section in `wcl-api`**

In `.claude/skills/wcl-api/SKILL.md`, right after the line `cached only as long as it stays useful locally.`, insert:

```markdown

**Scoped 2026-12-19.** The consequence above binds the core commands. `wowperf lab` keeps our own
raid nights and a sample of other guilds' kills in a local store that never leaves the machine,
by the repository owner's decision of 2026-12-19, with a purge planned
(`docs/plans/2026-12-19-raid-lab-design.md` §3 item 7). §2c binds both: one API client, never
several credentials.
```

- [ ] **Step 6: Scope the `DiskCache` docstring**

In `src/wowperf/adapters/cache/disk.py`, replace

```
    reference run expire, so that no standing store of other players' logs
    accumulates. The age of an entry is its file's modification time, stamped
```

with

```
    reference run expire, so that no standing store of other players' logs
    accumulates. That is the core's rule: the raid lab keeps a raw store of its
    own, apart from this cache, under the scope `CLAUDE.md` gives it. The age of
    an entry is its file's modification time, stamped
```

- [ ] **Step 7: Run the gate**

Run: `uv run ruff check .`, then `uv run mypy`, then `uv run pytest -q`
Expected: all clean, the suite green.

- [ ] **Step 8: Commit**

```bash
git add tests/test_boundaries.py CLAUDE.md .claude/skills/wcl-api/SKILL.md src/wowperf/adapters/cache/disk.py
git commit -m "Hold the import boundaries in a test, and scope the invariants for the raid lab" -m "The domain's purity held by convention only, and the raid lab brings two more boundaries: the core never imports it, and DuckDB stays inside it. A test now reads every import. The lab keeps other guilds' kills locally by the owner's decision, so the no-corpus rule is scoped to the core in CLAUDE.md, the wcl-api skill and the cache docstring, rather than left contradicted." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Extract the encounter assembly into a seam any payload source can feed

A pure refactor of `load_encounter`, guarded by the existing raid tests, plus one new test file showing the seam works without a repository. Design §4.3.

**Files:**
- Modify: `tests/adapters/wcl/test_repository.py:1046-1149`. The fixture payloads move to module level, behind `raid_payload`.
- Modify: `src/wowperf/adapters/wcl/repository.py`. Module-level readers and `assemble_encounter` go above `class WclRunRepository`; the methods delegate to them.
- Create: `tests/adapters/wcl/test_assemble_encounter.py`

**Interfaces:**
- Consumes: `Execute = Callable[[str, dict[str, Any]], dict[str, Any]]` from `wowperf.adapters.wcl.pagination`.
- Produces, all in `wowperf.adapters.wcl.repository`:
  - `require_report(payload: dict[str, Any] | None, variables: dict[str, Any]) -> None`
  - `read_report(query: Execute, report_code: str) -> dict[str, Any]`
  - `read_talents(query: Execute, report_code: str, fight: dict[str, Any]) -> dict[int, str]`
  - `read_ability_dictionary(query: Execute, report_code: str) -> tuple[dict[int, str], tuple[tuple[int, str], ...]]`
  - `read_report_rankings(query: Execute, report_code: str, fight_id: int, metric: str) -> ReportRankings | None`
  - `event_variables(report_code: str, fight: dict[str, Any]) -> dict[str, Any]`
  - `assemble_encounter(query: Execute, report_code: str, fight_id: int | None) -> LoadedEncounter`
- Also produces `raid_payload(name: str, variables: dict[str, Any]) -> dict[str, Any]` in `tests.adapters.wcl.test_repository`, together with `RAID_REPORT_CODE`.

- [ ] **Step 1: Lift the raid fixture's payloads to module level**

In `tests/adapters/wcl/test_repository.py`, insert the following right above `def recording_raid_repository(`. The values are the ones the function builds today, moved unchanged:

```python
def _raid_events(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {"reportData": {"report": {"events": {"data": rows, "nextPageTimestamp": None}}}}


RAID_ABILITIES_PAYLOAD: dict[str, Any] = {
    "reportData": {
        "report": {
            "masterData": {
                "abilities": [{"gameID": 900, "name": "Venom Bolt", "icon": "spell_x.jpg"}]
            }
        }
    }
}

RAID_DAMAGE_DONE_GRAPH_PAYLOAD: dict[str, Any] = {
    "reportData": {
        "report": {
            "graph": {
                "data": {
                    "series": [
                        {
                            "id": 11, "guid": 1001, "type": "Mage",
                            "pointStart": 0, "pointInterval": 6000.0,
                            "total": 600, "data": [100.0],
                        }
                    ],
                    "startTime": 0, "endTime": 700_000,
                }
            }
        }
    }
}

RAID_TALENTS_PAYLOAD: dict[str, Any] = {
    "reportData": {"report": {"fights": [{"id": 22, "a11": "C4DAAAAA", "a12": "C4DBBBBB"}]}}
}

RAID_EVENT_PAYLOADS: dict[str, dict[str, Any]] = {
    "Casts": _raid_events(
        [{"type": "cast", "sourceID": 11, "abilityGameID": 900, "timestamp": 2_000}]
    ),
    "Deaths": _raid_events(
        [{"type": "death", "sourceID": -1, "targetID": 11, "timestamp": 5_000}]
    ),
    "EnemyCasts": _raid_events(
        [{"type": "cast", "sourceID": 701, "abilityGameID": 950, "timestamp": 2_500}]
    ),
    "Interrupts": _raid_events(
        [
            {
                "type": "interrupt", "abilityGameID": 300, "extraAbilityGameID": 950,
                "sourceID": 11, "targetID": 701, "targetInstance": 0, "timestamp": 2_600,
            }
        ]
    ),
    "DamageTaken": _raid_events(
        [{"type": "damage", "abilityGameID": 900, "targetID": 11, "amount": 500,
          "timestamp": 3_000}]
    ),
    "Healing": _raid_events(
        [{"type": "heal", "abilityGameID": 774, "sourceID": 12, "targetID": 11,
          "amount": 4200, "timestamp": 4_500}]
    ),
    "Resurrects": _raid_events([]),
}


def raid_payload(name: str, variables: dict[str, Any]) -> dict[str, Any]:
    """The `data` block the raid fixture answers for one operation.

    An operation with no branch here raises KeyError, so a fetch nobody expected
    fails the test that made it rather than passing on an empty answer.
    """
    if name == "Fights":
        return RAID_FIGHTS_PAYLOAD
    if name == "Abilities":
        return RAID_ABILITIES_PAYLOAD
    if name == "DamageDoneGraph":
        return RAID_DAMAGE_DONE_GRAPH_PAYLOAD
    if name == "ReportRankings":
        if variables["fightId"] != 22:
            return RAID_RANKINGS_EMPTY_PAYLOAD
        if variables["metric"] == "bossdps":
            return RAID_RANKINGS_BOSSDPS_PAYLOAD
        return RAID_RANKINGS_DPS_PAYLOAD
    if name == "Talents":
        return RAID_TALENTS_PAYLOAD
    return RAID_EVENT_PAYLOADS[name]
```

Then, inside `recording_raid_repository`, keep the docstring. Replace everything from `    def events_payload(rows: list[dict[str, Any]]) -> dict[str, Any]:` through the handler's last line, `        return httpx.Response(200, json={"data": event_payloads[name]})`, with:

```python
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        body = json.loads(request.content)
        name = operation_name(body)
        calls.append(name)
        return httpx.Response(200, json={"data": raid_payload(name, body["variables"])})
```

The two lines after the handler (`cache_dir = …` and `return a_repository(handler, cache_dir)`) stay.

- [ ] **Step 2: Check the fixture still answers as before**

Run: `uv run pytest tests/adapters/wcl/test_repository.py -q`
Expected: PASS, with the same count as before the edit.

- [ ] **Step 3: Write the failing seam tests**

Create `tests/adapters/wcl/test_assemble_encounter.py`:

```python
# ABOUTME: The encounter assembly runs over any payload source, not only the API behind the cache.
# ABOUTME: The raid lab replays stored responses through it, so it must match load_encounter.

import copy
from collections.abc import Callable
from typing import Any

from tests.adapters.wcl.test_repository import (
    RAID_REPORT_CODE,
    raid_payload,
    recording_raid_repository,
)
from wowperf.adapters.wcl.queries import operation_name
from wowperf.adapters.wcl.repository import assemble_encounter


def fixture_source(asked: list[str]) -> Callable[[str, dict[str, Any]], dict[str, Any]]:
    """The raid fixture as a plain function: no client, no cache, no repository."""

    def source(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        name = operation_name(query)
        assert name is not None
        asked.append(name)
        return copy.deepcopy(raid_payload(name, variables))

    return source


def test_a_plain_source_builds_the_encounter_load_encounter_builds() -> None:
    expected = recording_raid_repository([]).load_encounter(RAID_REPORT_CODE, 22)

    assembled = assemble_encounter(fixture_source([]), RAID_REPORT_CODE, 22)

    assert assembled == expected


def test_a_wipe_assembles_as_load_encounter_loads_it() -> None:
    expected = recording_raid_repository([]).load_encounter(RAID_REPORT_CODE, 30)

    assembled = assemble_encounter(fixture_source([]), RAID_REPORT_CODE, 30)

    assert assembled == expected


def test_the_source_is_asked_for_every_stream_load_encounter_fetches() -> None:
    calls: list[str] = []
    recording_raid_repository(calls).load_encounter(RAID_REPORT_CODE, 22)
    asked: list[str] = []

    assemble_encounter(fixture_source(asked), RAID_REPORT_CODE, 22)

    assert asked == calls
```

- [ ] **Step 4: Run them to see them fail**

Run: `uv run pytest tests/adapters/wcl/test_assemble_encounter.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'assemble_encounter'`.

- [ ] **Step 5: Extract the module-level readers and the assembly**

In `src/wowperf/adapters/wcl/repository.py`, insert the following right above `class WclRunRepository:`. `Execute` and `cast` are already imported there.

What moves and what is new:
- **Moved.** `require_report`, `read_talents`, `read_ability_dictionary` and `read_report_rankings` carry the docstrings of the methods they replace. Their bodies are the methods' bodies, with `self._query(…, hits)` becoming `query(…)`.
- **New.** `read_report`, `event_variables` and `assemble_encounter` get new docstrings: `_report` had none, and the other two did not exist.
- **The body of `assemble_encounter` is `load_encounter`'s,** its comments moved word for word. Its local `event_variables` dict is renamed `window`, because a module function now carries that name.

```python
def require_report(payload: dict[str, Any] | None, variables: dict[str, Any]) -> None:
    """Reject a null report.

    An unlisted or unknown report usually answers HTTP 200 with
    `reportData.report` null and no GraphQL errors. Since
    `WclClient.execute` now raises on a null `data` block, only a stale
    cache entry from an older build can deliver None here. Raising before
    the payload is cached matters: an entry lives for a day or forever, so
    caching one would poison the key for that whole span.
    """
    if payload is None:
        raise IngestError(
            f"Report {variables.get('code')} was not found, or is not accessible "
            "with these credentials. Private reports need a personal login, which "
            "this tool does not support."
        )
    report_data = payload.get("reportData")
    if isinstance(report_data, dict) and report_data.get("report") is None:
        raise IngestError(
            f"Report {variables.get('code')} was not found, or is not accessible "
            "with these credentials. Private reports need a personal login, which "
            "this tool does not support."
        )


def read_report(query: Execute, report_code: str) -> dict[str, Any]:
    """The report's header and every fight it holds, from the `Fights` query."""
    return cast(
        dict[str, Any],
        query(FIGHTS_QUERY, {"code": report_code})["reportData"]["report"],
    )


def read_talents(query: Execute, report_code: str, fight: dict[str, Any]) -> dict[int, str]:
    """The talent import string per player, keyed by actor id.

    A player with no recorded build is left out rather than given an empty
    string: absent and "took no talents" are different claims.
    """
    actor_ids = [int(actor_id) for actor_id in fight.get("friendlyPlayers") or []]
    if not actor_ids:
        return {}

    payload = query(talents_query(actor_ids), {"code": report_code, "fightId": fight["id"]})
    fights = payload["reportData"]["report"]["fights"] or [{}]
    codes = fights[0]
    return {
        actor_id: codes[f"a{actor_id}"]
        for actor_id in actor_ids
        if codes.get(f"a{actor_id}")
    }


def read_ability_dictionary(
    query: Execute, report_code: str
) -> tuple[dict[int, str], tuple[tuple[int, str], ...]]:
    """The report's ability names by game id, and the icon file names beside them.

    One query for the whole report rather than one per fight, which is why
    it is keyed by report code alone. An ability with no icon is left out of
    the second half rather than carried with an empty name: an empty string
    is not a file name, and a page addressing one draws a broken image where
    a clean gap belongs.
    """
    payload = query(ABILITIES_QUERY, {"code": report_code})
    try:
        rows = payload["reportData"]["report"]["masterData"]["abilities"]
        names = {ability["gameID"]: ability["name"] for ability in rows}
        icons = tuple(
            (ability["gameID"], ability["icon"])
            for ability in rows
            if ability.get("icon")
        )
    except (KeyError, TypeError) as error:
        raise WclError(
            "The abilities response did not carry masterData.abilities as expected"
        ) from error
    return names, icons


def read_report_rankings(
    query: Execute, report_code: str, fight_id: int, metric: str
) -> ReportRankings | None:
    """One `Report.rankings` row for one `playerMetric`, or `None` off a wipe.

    Called once for `dps` and once for `bossdps`: Tasks 7 and 8 each read
    one of the two rows, and fetching either again later would pay its
    2.00 points twice. A wipe's row list is empty, with no field
    distinguishing it from a kill -- design section 14 item 7, measured
    2026-09-14.
    """
    payload = query(
        REPORT_RANKINGS_QUERY,
        {"code": report_code, "fightId": fight_id, "metric": metric},
    )
    return build_report_rankings(payload, fight_id)


def event_variables(report_code: str, fight: dict[str, Any]) -> dict[str, Any]:
    """The window every event stream of one boss fight is fetched over.

    The same variables `load_encounter` has always sent, so every response it
    cached still answers: `build_encounter` takes `fight_id` from `fight["id"]`,
    and the bounds are floats, as the queries declare them.
    """
    return {
        "code": report_code,
        "fightId": int(fight["id"]),
        "startTime": float(fight["startTime"]),
        "endTime": float(fight["endTime"]),
    }


def assemble_encounter(query: Execute, report_code: str, fight_id: int | None) -> LoadedEncounter:
    """Every stream the raid analysers and the death cards read, for one boss fight.

    `query` answers one GraphQL request with its `data` block. `load_encounter`
    passes the API behind the response cache; the raid lab passes its raw store.
    The same requests, in the same order, build the same `LoadedEncounter`
    wherever their answers come from, which is why this takes a function rather
    than a repository.
    """
    report = read_report(query, report_code)
    fight = select_raid_fight(report["fights"], fight_id)
    talents = read_talents(query, report_code, fight)
    standing = read_report_rankings(query, report_code, fight["id"], "dps")
    boss_standing = read_report_rankings(query, report_code, fight["id"], "bossdps")
    # ReportFight carries no partition field at all. Design 2.2 prescribes
    # reading it from the report's own `Report.rankings` row, and this is
    # that read. `boss_standing` is fetched and kept for Tasks 7 and 8 but
    # takes no part here: only the `dps` row (`standing`) has been
    # measured against a wipe, so it is the only one this fallback trusts.
    # A wipe returns no row at all -- measured, design section 14 item 7
    # -- so `data/season.toml` stays as the fallback for exactly that case
    # rather than as the source for every case.
    partition = standing.partition if standing else load_raid_partition()
    partition_source = "report rankings" if standing else "data/season.toml"
    encounter = build_encounter(report, fight, partition=partition, talents=talents)

    ability_names, ability_icons = read_ability_dictionary(query, report_code)

    window = event_variables(report_code, fight)

    cast_events = fetch_all_events(query, CASTS_QUERY, window)
    death_events = fetch_all_events(query, DEATHS_QUERY, window)
    enemy_cast_events = fetch_all_events(query, ENEMY_CASTS_QUERY, window)
    interrupt_events = fetch_all_events(query, INTERRUPTS_QUERY, window)
    damage_taken_events = fetch_all_events(query, DAMAGE_TAKEN_QUERY, window)

    # A boss fight carries no pulls at all, so every builder below gets an
    # empty tuple where the Mythic+ path passes `run.pulls`: pull_index_at
    # returns None unconditionally over an empty sequence, which is the
    # correct answer for an event that is never "inside" or "outside" a pull.
    no_pulls: tuple[Pull, ...] = ()
    casts = build_casts(cast_events, no_pulls, ability_names)
    player_names = {player.actor_id: player.name for player in encounter.players}
    deaths = build_deaths(death_events, no_pulls, casts, player_names, ability_names)
    enemy_cast_rows = build_enemy_cast_rows(enemy_cast_events, no_pulls, ability_names)
    interrupts = build_interrupts(interrupt_events, no_pulls, player_names)
    damage_taken = build_damage_taken(damage_taken_events, no_pulls, ability_names)
    # Pre-aggregated by the API, so one call rather than a paginated stream,
    # exactly as `load` fetches it.
    damage_done = build_damage_done(query(DAMAGE_DONE_GRAPH_QUERY, window))
    resurrections = build_resurrections(
        fetch_all_events(query, RESURRECTS_QUERY, window), ability_names
    )

    # One healing window per stretch of run-ups, scoped to the dying player,
    # exactly as `load` fetches it.
    healing: list[HealingEvent] = []
    for actor_id, start, end in healing_windows(deaths):
        scoped = {
            "code": report_code,
            "fightId": encounter.fight_id,
            "actorId": actor_id,
            "startTime": float(start),
            "endTime": float(end),
        }
        healing.extend(
            build_healing(fetch_all_events(query, HEALING_QUERY, scoped), ability_names)
        )

    return LoadedEncounter(
        encounter=encounter,
        casts=casts,
        deaths=deaths,
        enemy_cast_rows=enemy_cast_rows,
        interrupts=interrupts,
        damage_taken=damage_taken,
        damage_done=damage_done,
        health_samples=build_health_samples(cast_events),
        healing=tuple(healing),
        resurrections=resurrections,
        ability_icons=ability_icons,
        standing=standing,
        boss_standing=boss_standing,
        partition_source=partition_source,
    )
```

- [ ] **Step 6: Make the methods delegate**

Inside `class WclRunRepository`, make these changes. Every other method stays as it is.

Add this method right after `_fetch`:

```python
    def _execute_with(self, hits: list[bool] | None) -> Execute:
        """`_query` as a plain payload source, recording hits into `hits` when given."""

        def query(one_query: str, variables: dict[str, Any]) -> dict[str, Any]:
            return self._query(one_query, variables, hits)

        return query
```

Replace the body of the `_require_report` staticmethod, keeping its signature, with:

```python
        """Reject a null report; `require_report` says why."""
        require_report(payload, variables)
```

Replace the four reader methods with delegates. The signatures stay, so their other callers are untouched:

```python
    def _report(self, report_code: str, hits: list[bool] | None = None) -> dict[str, Any]:
        return read_report(self._execute_with(hits), report_code)
```

```python
    def _talents(
        self, report_code: str, fight: dict[str, Any], hits: list[bool] | None = None
    ) -> dict[int, str]:
        """See `read_talents`."""
        return read_talents(self._execute_with(hits), report_code, fight)
```

```python
    def _ability_dictionary(
        self, report_code: str, hits: list[bool] | None = None
    ) -> tuple[dict[int, str], tuple[tuple[int, str], ...]]:
        """See `read_ability_dictionary`."""
        return read_ability_dictionary(self._execute_with(hits), report_code)
```

```python
    def _report_rankings(
        self,
        report_code: str,
        fight_id: int,
        metric: str,
        hits: list[bool] | None = None,
    ) -> ReportRankings | None:
        """See `read_report_rankings`."""
        return read_report_rankings(self._execute_with(hits), report_code, fight_id, metric)
```

Replace the body of `load_encounter` after its docstring, keeping the docstring, with:

```python
        return assemble_encounter(self._execute_with(None), report_code, fight_id)
```

The original collected `hits` into a local list nobody read, so passing `None` changes nothing observable.

- [ ] **Step 7: Run the seam tests and every repository test**

Run: `uv run pytest tests/adapters/wcl/ -q`
Expected: PASS, the three new tests included.

- [ ] **Step 8: Run the gate**

Run: `uv run ruff check .`, then `uv run mypy`, then `uv run pytest -q`
Expected: all clean. `test_cli.py`, `test_repository_night.py` and the rest are unchanged and green.

- [ ] **Step 9: Commit**

```bash
git add src/wowperf/adapters/wcl/repository.py tests/adapters/wcl/test_repository.py tests/adapters/wcl/test_assemble_encounter.py
git commit -m "Extract the encounter assembly so any payload source can feed it" -m "The raid lab rebuilds every pull from responses it stored on disk. Lifting load_encounter's body into assemble_encounter, over a plain query function, lets the lab replay its raw store through the very code the raid command runs, instead of a second copy of it. load_encounter now passes the API behind the cache to the same function." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: The raw store

One JSON file per stream of a pull, addressed by run (design §6.1). Two payload sources sit over it: one replays without the network, one records what it has to fetch.

**Files:**
- Modify: `src/wowperf/adapters/cache/disk.py`. Extract `write_atomically`.
- Create: `tests/adapters/cache/test_write_atomically.py`
- Create: `src/wowperf/lab/__init__.py` (empty), `tests/lab/__init__.py` (empty)
- Create: `src/wowperf/lab/raw_store.py`
- Create: `tests/lab/test_raw_store.py`

**Interfaces:**
- Consumes: `operation_name(query: str) -> str | None` from `wowperf.adapters.wcl.queries`, and `Execute` from `wowperf.adapters.wcl.pagination`.
- Produces, in `wowperf.adapters.cache.disk`: `write_atomically(path: Path, text: str) -> None`.
- Produces, in `wowperf.lab.raw_store`:
  - `Side = Literal["ours", "others"]`
  - `class NotInRawStore(LookupError)`
  - `class RawEntry(NamedTuple)`: `query: str`, `variables: dict[str, Any]`, `payload: dict[str, Any]`, `fetched_at: str`
  - `canonical(variables: Mapping[str, Any]) -> str`
  - `class RawStore(root: Path)`, with these members:
    - `root -> Path`
    - `stream_path(side, operation, variables) -> Path`
    - `lookup(side, query, variables) -> dict[str, Any] | None`
    - `save(side, entries: Sequence[RawEntry]) -> None`
    - `replace(side, entry: RawEntry) -> None`
    - `entries(side, report_code, fight_id: int | None, operation) -> list[RawEntry] | None`
    - `fight_ids(side, report_code) -> tuple[int, ...]`
  - `class ReplaySource(store, side)`, callable as an `Execute`; raises `NotInRawStore`.
  - `class RecordingSource(store, side, fetch: Execute, now: Callable[[], datetime])`, callable as an `Execute`, plus `commit() -> int`.

- [ ] **Step 1: Write the failing test for the extracted atomic write**

Create `tests/adapters/cache/test_write_atomically.py`:

```python
# ABOUTME: Behaviour tests for the atomic file write the cache and the raid lab's raw store share.
# ABOUTME: The file holds the whole text, and no temporary neighbour is left behind.

from pathlib import Path

from wowperf.adapters.cache.disk import write_atomically


def test_the_whole_text_lands_and_no_temporary_file_is_left(tmp_path: Path) -> None:
    target = tmp_path / "entry.json"

    write_atomically(target, '{"a": 1}')

    assert target.read_text(encoding="utf-8") == '{"a": 1}'
    assert [path.name for path in tmp_path.iterdir()] == ["entry.json"]


def test_a_second_write_replaces_the_first(tmp_path: Path) -> None:
    target = tmp_path / "entry.json"
    write_atomically(target, "first")

    write_atomically(target, "second")

    assert target.read_text(encoding="utf-8") == "second"
```

Run: `uv run pytest tests/adapters/cache/test_write_atomically.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'write_atomically'`.

- [ ] **Step 2: Extract it from `DiskCache`**

In `src/wowperf/adapters/cache/disk.py`, add this module function above `class DiskCache`:

```python
def write_atomically(path: Path, text: str) -> None:
    """Write through a temporary neighbour and rename it into place.

    A file read for a day or forever must never be found half-written: a
    process dying mid-write would otherwise poison it for that whole span.
    os.replace is atomic on POSIX and on Windows, and the temporary file
    shares the directory so the rename stays within one filesystem.
    """
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
```

Replace `DiskCache._write_atomically` with:

```python
    def _write_atomically(self, path: Path, text: str) -> None:
        """Write atomically, then stamp the modification time from `now`.

        The time is stamped rather than left to the filesystem, because the age
        of an entry is read from it and a test must be able to drive that clock.
        """
        write_atomically(path, text)
        stamp = self._now()
        os.utime(path, (stamp, stamp))
```

Run: `uv run pytest tests/adapters/cache/ -q`
Expected: PASS, the existing `DiskCache` tests included.

- [ ] **Step 3: Write the failing raw-store tests**

Create the empty `src/wowperf/lab/__init__.py` and `tests/lab/__init__.py`. Then create `tests/lab/test_raw_store.py`:

```python
# ABOUTME: Behaviour tests for the raid lab's raw store: where a stream lives, what is served back.
# ABOUTME: A recording fetches only what the store lacks, and writes nothing until it is committed.

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from wowperf.lab.raw_store import (
    NotInRawStore,
    RawEntry,
    RawStore,
    RecordingSource,
    ReplaySource,
)

CASTS = (
    "query Casts($code: String!, $fightId: Int!) "
    "{ reportData { report(code: $code) { code } } }"
)
FIGHTS = "query Fights($code: String!) { reportData { report(code: $code) { code } } }"
PULL: dict[str, Any] = {"code": "abc123", "fightId": 22, "startTime": 1000.0, "endTime": 2000.0}
WHEN = datetime(2026, 12, 19, 20, 0, tzinfo=UTC)


def page(marker: int) -> dict[str, Any]:
    return {"reportData": {"report": {"events": {"data": [{"timestamp": marker}]}}}}


def entry(query: str, variables: dict[str, Any], marker: int) -> RawEntry:
    return RawEntry(query, variables, page(marker), "2026-12-19T20:00:00+00:00")


class Network:
    """Stands where the API would, answering each request with a page of its own."""

    def __init__(self) -> None:
        self.asked: list[dict[str, Any]] = []

    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        self.asked.append(dict(variables))
        return page(len(self.asked))


def test_a_pull_stream_lives_under_its_fight_and_a_report_stream_under_the_report(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    report = tmp_path / "ours" / "abc123"

    assert store.stream_path("ours", "Casts", PULL) == report / "22" / "Casts.json"
    assert store.stream_path("ours", "Fights", {"code": "abc123"}) == report / "Fights.json"


def test_a_stored_response_is_found_whatever_order_its_variables_come_in(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 1)])

    reordered = dict(reversed(list(PULL.items())))

    assert store.lookup("ours", CASTS, reordered) == page(1)


def test_a_response_stored_for_another_query_text_is_not_served(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 1)])

    other = CASTS.replace("{ code }", "{ title }")

    assert store.lookup("ours", other, PULL) is None


def test_a_recording_fetches_what_the_store_lacks_and_writes_it_only_on_commit(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    source = RecordingSource(store, "ours", Network(), lambda: WHEN)

    assert source(CASTS, PULL) == page(1)
    assert store.lookup("ours", CASTS, PULL) is None

    assert source.commit() == 1
    assert store.lookup("ours", CASTS, PULL) == page(1)


def test_a_recording_serves_the_store_before_the_network(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 7)])
    network = Network()

    answer = RecordingSource(store, "ours", network, lambda: WHEN)(CASTS, PULL)

    assert answer == page(7)
    assert network.asked == []


def test_a_request_repeated_before_commit_reaches_the_network_once(tmp_path: Path) -> None:
    network = Network()
    source = RecordingSource(RawStore(tmp_path), "ours", network, lambda: WHEN)

    source(CASTS, PULL)
    source(CASTS, PULL)

    assert len(network.asked) == 1


def test_entries_keep_the_order_their_pages_arrived_in(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    source = RecordingSource(store, "ours", Network(), lambda: WHEN)
    second = {**PULL, "startTime": 1500}
    source(CASTS, PULL)
    source(CASTS, second)

    source.commit()

    entries = store.entries("ours", "abc123", 22, "Casts")
    assert entries is not None
    assert [stored.variables for stored in entries] == [PULL, second]
    assert entries[0].fetched_at == "2026-12-19T20:00:00+00:00"


def test_a_later_commit_adds_to_a_stream_rather_than_replacing_it(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, PULL, 1)])

    store.save("ours", [entry(CASTS, {**PULL, "startTime": 1500}, 2)])

    entries = store.entries("ours", "abc123", 22, "Casts")
    assert entries is not None
    assert [stored.payload for stored in entries] == [page(1), page(2)]


def test_replacing_a_report_stream_keeps_only_the_new_response(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.replace("ours", entry(FIGHTS, {"code": "abc123"}, 1))

    store.replace("ours", entry(FIGHTS, {"code": "abc123"}, 2))

    entries = store.entries("ours", "abc123", None, "Fights")
    assert entries is not None
    assert [stored.payload for stored in entries] == [page(2)]


def test_a_replay_names_the_stream_it_does_not_hold(tmp_path: Path) -> None:
    replay = ReplaySource(RawStore(tmp_path), "ours")

    with pytest.raises(NotInRawStore, match="Casts"):
        replay(CASTS, PULL)


def test_the_pulls_on_disk_are_listed_in_order(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    store.save("ours", [entry(CASTS, {**PULL, "fightId": 30}, 1), entry(CASTS, PULL, 2)])
    store.replace("ours", entry(FIGHTS, {"code": "abc123"}, 3))

    assert store.fight_ids("ours", "abc123") == (22, 30)


def test_a_report_never_stored_has_no_pulls(tmp_path: Path) -> None:
    assert RawStore(tmp_path).fight_ids("ours", "abc123") == ()


def test_an_unnamed_query_is_refused(tmp_path: Path) -> None:
    unnamed = "{ reportData { report(code: $code) { code } } }"

    with pytest.raises(ValueError, match="operation name"):
        RawStore(tmp_path).save("ours", [entry(unnamed, PULL, 1)])
```

- [ ] **Step 4: Run them to see them fail**

Run: `uv run pytest tests/lab/test_raw_store.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'wowperf.lab.raw_store'`.

- [ ] **Step 5: Write the raw store**

Create `src/wowperf/lab/raw_store.py`:

```python
# ABOUTME: The raid lab's raw store: every API response it fetched, one JSON file per stream.
# ABOUTME: Replays those responses to the core's assembly, and fetches only what is not on disk.

import json
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, NamedTuple, cast

from wowperf.adapters.cache.disk import write_atomically
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import operation_name

Side = Literal["ours", "others"]


class NotInRawStore(LookupError):
    """A request the raw store holds no response for."""


class RawEntry(NamedTuple):
    """One request and its response, as the store keeps them."""

    query: str
    variables: dict[str, Any]
    payload: dict[str, Any]
    fetched_at: str


def canonical(variables: Mapping[str, Any]) -> str:
    """One spelling per set of variables, whatever order its keys came in."""
    return json.dumps(variables, sort_keys=True, separators=(",", ":"))


def _operation(query: str) -> str:
    name = operation_name(query)
    if name is None:
        raise ValueError(
            "The raw store files a response under its query's operation name, and this "
            "query has none"
        )
    return name


def _response(entry: RawEntry) -> dict[str, Any]:
    return {"variables": entry.variables, "fetched_at": entry.fetched_at, "payload": entry.payload}


class RawStore:
    """`<root>/<side>/<report>/[<fight>/]<operation>.json`, one file per stream.

    A request carrying a `fightId` belongs to that pull's directory, and one
    without belongs to the report's. A file holds one query text and every
    response fetched for it, in the order they arrived: the pages of a stream,
    the windows of the healing stream, one aura table per player. Addressed by
    run rather than by a hash of the query, so that a night, a guild or a boss
    can be read or purged by its directory (design section 6.1).
    """

    def __init__(self, root: Path) -> None:
        self._root = root

    @property
    def root(self) -> Path:
        return self._root

    def _directory(self, side: Side, report_code: str, fight_id: int | None) -> Path:
        report = self._root / side / report_code
        return report if fight_id is None else report / str(fight_id)

    def stream_path(self, side: Side, operation: str, variables: Mapping[str, Any]) -> Path:
        fight_id = variables.get("fightId")
        directory = self._directory(
            side, str(variables["code"]), None if fight_id is None else int(fight_id)
        )
        return directory / f"{operation}.json"

    @staticmethod
    def _read(path: Path) -> dict[str, Any] | None:
        if not path.exists():
            return None
        return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))

    @staticmethod
    def _write(path: Path, query: str, responses: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        document = {"operation": _operation(query), "query": query, "responses": responses}
        write_atomically(path, json.dumps(document))

    def lookup(
        self, side: Side, query: str, variables: Mapping[str, Any]
    ) -> dict[str, Any] | None:
        """The stored answer to exactly this query and these variables, or None.

        A file written for another query text answers nothing: a response to an
        older selection may lack a field the current one reads.
        """
        document = self._read(self.stream_path(side, _operation(query), variables))
        if document is None or document["query"] != query:
            return None
        wanted = canonical(variables)
        for response in document["responses"]:
            if canonical(response["variables"]) == wanted:
                return cast(dict[str, Any], response["payload"])
        return None

    def save(self, side: Side, entries: Sequence[RawEntry]) -> None:
        """Add responses to their streams, each file rewritten whole and atomically."""
        grouped: dict[Path, list[RawEntry]] = {}
        for entry in entries:
            path = self.stream_path(side, _operation(entry.query), entry.variables)
            grouped.setdefault(path, []).append(entry)
        for path, group in grouped.items():
            query = group[0].query
            if any(entry.query != query for entry in group):
                raise ValueError(f"Two query texts were fetched for one stream, {path.name}")
            document = self._read(path)
            kept = document["responses"] if document and document["query"] == query else []
            self._write(path, query, [*kept, *(_response(entry) for entry in group)])

    def replace(self, side: Side, entry: RawEntry) -> None:
        """Make this response the stream's only one: for what must be read afresh each run."""
        path = self.stream_path(side, _operation(entry.query), entry.variables)
        self._write(path, entry.query, [_response(entry)])

    def entries(
        self, side: Side, report_code: str, fight_id: int | None, operation: str
    ) -> list[RawEntry] | None:
        """Every stored response of one stream, in arrival order, or None with no file."""
        path = self._directory(side, report_code, fight_id) / f"{operation}.json"
        document = self._read(path)
        if document is None:
            return None
        return [
            RawEntry(
                document["query"],
                response["variables"],
                response["payload"],
                response["fetched_at"],
            )
            for response in document["responses"]
        ]

    def fight_ids(self, side: Side, report_code: str) -> tuple[int, ...]:
        """The pulls of one report that have a directory, in fight order."""
        report = self._directory(side, report_code, None)
        if not report.is_dir():
            return ()
        pulls = (path for path in report.iterdir() if path.is_dir() and path.name.isdigit())
        return tuple(sorted(int(path.name) for path in pulls))


class ReplaySource:
    """A payload source answering from the raw store alone: it never reaches the network."""

    def __init__(self, store: RawStore, side: Side) -> None:
        self._store = store
        self._side = side

    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = self._store.lookup(self._side, query, variables)
        if payload is None:
            operation = _operation(query)
            path = self._store.stream_path(self._side, operation, variables)
            raise NotInRawStore(
                f"{operation} {canonical(variables)} is not in the raw store at {path}"
            )
        return payload


class RecordingSource:
    """A payload source that answers from the store first and fetches the rest.

    What it fetches is held back until `commit`, so a pull cut off midway leaves
    nothing half-written on disk: the next run fetches it again.
    """

    def __init__(
        self, store: RawStore, side: Side, fetch: Execute, now: Callable[[], datetime]
    ) -> None:
        self._store = store
        self._side = side
        self._fetch = fetch
        self._now = now
        self._held: list[RawEntry] = []

    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        wanted = canonical(variables)
        for entry in self._held:
            if entry.query == query and canonical(entry.variables) == wanted:
                return entry.payload
        stored = self._store.lookup(self._side, query, variables)
        if stored is not None:
            return stored
        payload = self._fetch(query, variables)
        fetched_at = self._now().isoformat(timespec="seconds")
        self._held.append(RawEntry(query, dict(variables), payload, fetched_at))
        return payload

    def commit(self) -> int:
        """Write everything fetched since the last commit; how many responses that was."""
        held, self._held = self._held, []
        self._store.save(self._side, held)
        return len(held)
```

- [ ] **Step 6: Run the tests**

Run: `uv run pytest tests/lab/test_raw_store.py tests/test_boundaries.py -q`
Expected: PASS. The boundary tests now read a real `src/wowperf/lab/` and still pass, because the lab imports the core and never the other way round.

- [ ] **Step 7: Run the gate**

Run: `uv run ruff check .`, then `uv run mypy`, then `uv run pytest -q`
Expected: all clean.

- [ ] **Step 8: Commit**

```bash
git add src/wowperf/adapters/cache/disk.py tests/adapters/cache/test_write_atomically.py src/wowperf/lab/__init__.py tests/lab/__init__.py src/wowperf/lab/raw_store.py tests/lab/test_raw_store.py
git commit -m "Add the raid lab's raw store, with replay and recording sources over it" -m "The lab keeps every response it fetched, addressed by report, pull and operation, so a night can be read, re-ingested under a changed rule, or purged by directory without spending quota. A recording source fetches only what the store lacks and commits a pull whole. The cache's atomic write is extracted so both stores share it." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: The provisioner

It fetches a night pull by pull through the core's assembly, plus the lab's two streams. It leaves a reserve of the hourly budget, and waits out a refusal once (design §7).

**Files:**
- Modify: `src/wowperf/adapters/wcl/client.py`. Add `WclClient.last_quota`.
- Create: `tests/adapters/wcl/test_last_quota.py`
- Modify: `src/wowperf/adapters/wcl/ingest.py:63-119`. Extract `boss_fights`.
- Create: `tests/adapters/wcl/test_boss_fights.py`
- Modify: `src/wowperf/adapters/wcl/queries.py`. Add `DAMAGE_TAKEN_POSITIONS_QUERY` after `DAMAGE_TAKEN_QUERY`.
- Create: `src/wowperf/lab/provision.py`
- Create: `tests/lab/fixture.py`
- Create: `tests/lab/test_provision.py`

**Interfaces:**
- Consumes:
  - From Task 3: `assemble_encounter`, `event_variables`, `read_report` and `require_report`.
  - From Task 4: `RawStore`, `RawEntry`, `RecordingSource`, `ReplaySource` and `Side`.
  - From Task 3's test module: `raid_payload` and `RAID_REPORT_CODE`.
- Produces:
  - `WclClient.last_quota -> RateLimit | None` (a property).
  - `boss_fights(fights: list[dict[str, Any]]) -> list[dict[str, Any]]`, in `ingest`.
  - `DAMAGE_TAKEN_POSITIONS_QUERY`, operation `DamageTakenPositions`.
  - In `wowperf.lab.provision`:
    - `DEFAULT_RESERVE = 0.2`
    - `class ProvisionOutcome(NamedTuple)`: `pulls: tuple[int, ...]`, `fetched: int`
    - `fetch_pull(source: Execute, report_code: str, fight_id: int) -> None`
    - `wait_for_reserve(client, reserve, sleep, say) -> None`
    - `provision_report(client: WclClient, store: RawStore, report_code: str, *, fight_ids: Sequence[int] = (), side: Side = "ours", reserve: float = DEFAULT_RESERVE, sleep: Callable[[float], None] = time.sleep, say: Callable[[str], None] = ..., now: Callable[[], datetime] = ...) -> ProvisionOutcome`
  - In `tests.lab.fixture`: `CODE`, `CAST_ROWS`, `HIT_ROWS`, `LabApi` and `provisioned(root, fight_ids=(22,)) -> RawStore`.

- [ ] **Step 1: Write the failing test for the free quota reading**

Create `tests/adapters/wcl/test_last_quota.py`:

```python
# ABOUTME: Behaviour tests for the client's last quota reading, the one that costs no query.
# ABOUTME: The reset counts down on the client's clock, and a reading past its reset is withdrawn.

from typing import Any

import httpx

from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import RateLimit, WclClient

QUERY = "query Fights($code: String!) { reportData { report(code: $code) { code } } }"
BLOCK = {"limitPerHour": 3600, "pointsSpentThisHour": 2900.5, "pointsResetIn": 600}


def a_client(now: list[float], block: dict[str, Any] | None) -> WclClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        data: dict[str, Any] = {"reportData": {"report": {"code": "abc123"}}}
        if block is not None:
            data["rateLimitData"] = block
        return httpx.Response(200, json={"data": data})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    return WclClient(TokenProvider("id", "secret", http), http, clock=lambda: now[0])


def test_no_reading_is_offered_before_any_response_carried_one() -> None:
    assert a_client([0.0], BLOCK).last_quota is None


def test_the_last_reading_counts_its_reset_down_on_the_clock() -> None:
    now = [100.0]
    client = a_client(now, BLOCK)
    client.execute(QUERY, {"code": "abc123"})

    now[0] = 340.0

    assert client.last_quota == RateLimit(
        limit_per_hour=3600, points_spent_this_hour=2900.5, points_reset_in=360
    )


def test_a_reading_past_its_reset_is_withdrawn() -> None:
    now = [100.0]
    client = a_client(now, BLOCK)
    client.execute(QUERY, {"code": "abc123"})

    now[0] = 700.0

    assert client.last_quota is None


def test_a_response_without_a_reading_leaves_none() -> None:
    client = a_client([0.0], None)

    client.execute(QUERY, {"code": "abc123"})

    assert client.last_quota is None
```

Run: `uv run pytest tests/adapters/wcl/test_last_quota.py -q`
Expected: FAIL, `AttributeError: 'WclClient' object has no attribute 'last_quota'`.

- [ ] **Step 2: Add `last_quota`**

In `src/wowperf/adapters/wcl/client.py`, add this property right after the `costs` property:

```python
    @property
    def last_quota(self) -> RateLimit | None:
        """The latest quota reading a response carried, its reset counted down to now.

        Free, where `rate_limit` spends a query. None before any response carried
        a complete reading, and None again once that reading's reset has passed:
        what it said was spent belongs to an hour that is over.
        """
        if self._last_quota is None:
            return None
        spent, limit, reset_in, taken_at = self._last_quota
        remaining = reset_in - (self._clock() - taken_at)
        if remaining <= 0:
            return None
        return RateLimit(
            limit_per_hour=int(limit),
            points_spent_this_hour=spent,
            points_reset_in=round(remaining),
        )
```

Run: `uv run pytest tests/adapters/wcl/test_last_quota.py tests/adapters/wcl/test_client.py -q`
Expected: PASS.

- [ ] **Step 3: Write the failing test for `boss_fights`**

Create `tests/adapters/wcl/test_boss_fights.py`:

```python
# ABOUTME: Behaviour tests for listing a report's boss fights, the pulls the raid lab provisions.
# ABOUTME: Trash and keystones are left out, and the report's own order is kept.

from wowperf.adapters.wcl.ingest import boss_fights


def test_boss_fights_are_the_boss_pulls_in_report_order() -> None:
    fights = [
        {"id": 1, "encounterID": 0, "keystoneLevel": None},
        {"id": 30, "encounterID": 3492, "keystoneLevel": None},
        {"id": 4, "encounterID": 12660, "keystoneLevel": 16},
        {"id": 22, "encounterID": 3421, "keystoneLevel": None},
    ]

    assert [fight["id"] for fight in boss_fights(fights)] == [30, 22]
```

Run: `uv run pytest tests/adapters/wcl/test_boss_fights.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'boss_fights'`.

- [ ] **Step 4: Extract `boss_fights` from `select_raid_fight`**

In `src/wowperf/adapters/wcl/ingest.py`, add this right above `def select_raid_fight(`:

```python
def boss_fights(fights: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every boss fight of a report, in report order.

    A boss fight carries a non-zero encounterID and no keystoneLevel;
    `select_raid_fight` says why neither test alone is enough.
    """
    return [
        fight
        for fight in fights
        if fight.get("encounterID") and fight.get("keystoneLevel") is None
    ]
```

In `select_raid_fight`, replace

```python
    boss_fights = [
        fight
        for fight in fights
        if fight.get("encounterID") and fight.get("keystoneLevel") is None
    ]
```

with

```python
    candidates = boss_fights(fights)
```

The local name would otherwise shadow the new function. Rename its four later uses to `candidates`:
- `if not boss_fights:`
- `if len(boss_fights) > 1:`
- `ids = ", ".join(str(fight["id"]) for fight in boss_fights)`
- `return boss_fights[0]`

The comments, the docstring and every message stay word for word.

Run: `uv run pytest tests/adapters/wcl/ -q`
Expected: PASS.

- [ ] **Step 5: Add the positions query**

In `src/wowperf/adapters/wcl/queries.py`, right after the `DAMAGE_TAKEN_QUERY` constant, add:

```python
# The same stream with the resource flag: the raid lab reads it for where each
# victim stood, on the rows whose `resourceActor` is 2. `.claude/skills/wcl-api/
# SKILL.md`, "Positions, and what the resource flag adds", records the measurement.
DAMAGE_TAKEN_POSITIONS_QUERY = """
query DamageTakenPositions($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: DamageTaken
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        includeResources: true
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""
```

Run: `uv run pytest tests/test_skills.py -q`
Expected: PASS. Every field the query selects already has a `yes` row in the skill's table.

- [ ] **Step 6: Write the lab's offline API fixture**

Create `tests/lab/fixture.py`:

```python
# ABOUTME: The raid report the lab provisions offline: the core's raid fixture, lab streams added.
# ABOUTME: Casts and hits carry positions and each player has an aura table, as the live API has.

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import httpx

from tests.adapters.wcl.test_repository import RAID_REPORT_CODE, raid_payload
from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import WclClient
from wowperf.adapters.wcl.queries import operation_name
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore

CODE = RAID_REPORT_CODE

CAST_ROWS: list[dict[str, Any]] = [
    {
        "type": "cast", "sourceID": 11, "targetID": -1, "abilityGameID": 900,
        "timestamp": 2_000, "resourceActor": 1, "hitPoints": 700_000,
        "maxHitPoints": 1_000_000, "x": 12_000, "y": 34_000,
    }
]

HIT_ROWS: list[dict[str, Any]] = [
    {
        "type": "damage", "sourceID": 701, "targetID": 11, "abilityGameID": 900,
        "amount": 500, "unmitigatedAmount": 650, "absorbed": 150, "hitType": 1,
        "isAoE": False, "buffs": "391395.", "timestamp": 3_000, "resourceActor": 2,
        "hitPoints": 690_000, "maxHitPoints": 1_000_000, "x": 12_100, "y": 34_050,
    }
]


def _events(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {"reportData": {"report": {"events": {"data": rows, "nextPageTimestamp": None}}}}


def _aura_table(actor_id: int) -> dict[str, Any]:
    aura = {
        "guid": 2825, "name": "Bloodlust", "totalUptime": 40_000, "totalUses": 1,
        "abilityIcon": "spell_nature_bloodlust.jpg",
        "bands": [{"startTime": 10_000 + actor_id, "endTime": 50_000}],
    }
    return {"reportData": {"report": {"onSelf": {"data": {"auras": [aura]}}}}}


class LabApi:
    """The fixture's API: answers every operation the lab sends, and records each one.

    `refusals` maps an operation and a fight id to how many 429s it answers
    before it answers properly. `private` makes the report answer as a private
    one does: a null report.
    """

    def __init__(
        self,
        spent: float = 100.0,
        refusals: dict[tuple[str, int], int] | None = None,
        private: bool = False,
    ) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.spent = spent
        self.refusals = dict(refusals or {})
        self.private = private

    def operations(self) -> list[str]:
        return [name for name, _ in self.calls]

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        if self.private and name == "Fights":
            return {"reportData": {"report": None}}
        if name == "RateLimit":
            return {}
        if name == "Casts":
            return _events(CAST_ROWS)
        if name == "DamageTakenPositions":
            return _events(HIT_ROWS)
        if name == "AuraTable":
            return _aura_table(int(variables["actorId"]))
        return raid_payload(name, variables)

    def handler(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "abc", "expires_in": 3600})
        body = json.loads(request.content)
        name = operation_name(body["query"])
        assert name is not None
        variables: dict[str, Any] = body["variables"]
        self.calls.append((name, variables))
        refusal = (name, int(variables.get("fightId", 0)))
        if self.refusals.get(refusal, 0) > 0:
            self.refusals[refusal] -= 1
            return httpx.Response(429)
        quota = {"limitPerHour": 3600, "pointsSpentThisHour": self.spent, "pointsResetIn": 600}
        data = {**self._answer(name, variables), "rateLimitData": quota}
        return httpx.Response(200, json={"data": data})

    def client(self, sleeps: list[float] | None = None) -> WclClient:
        """A real client over this fixture, whose own waits are recorded, never slept."""
        waits = sleeps if sleeps is not None else []
        http = httpx.Client(transport=httpx.MockTransport(self.handler))
        return WclClient(
            TokenProvider("id", "secret", http), http, sleep=waits.append, clock=lambda: 0.0
        )


def provisioned(root: Path, fight_ids: Sequence[int] = (22,)) -> RawStore:
    """A raw store holding the fixture's pulls, provisioned the way the command does it."""
    store = RawStore(root)
    provision_report(LabApi().client(), store, CODE, fight_ids=fight_ids, sleep=lambda _: None)
    return store
```

- [ ] **Step 7: Write the failing provisioner tests**

Create `tests/lab/test_provision.py`:

```python
# ABOUTME: Behaviour tests for provisioning a raid night into the raw store, pull by pull.
# ABOUTME: A re-run fetches only what is missing, the reserve waits, and a refusal is retried once.

from pathlib import Path

import pytest

from tests.lab.fixture import CODE, LabApi
from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore

PULL_STREAMS = {
    "Talents", "ReportRankings", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
    "DamageDoneGraph", "Resurrects", "Healing", "DamageTakenPositions", "AuraTable",
}


def nothing(_: float) -> None:
    return None


def test_every_boss_fight_is_provisioned_when_none_is_named(tmp_path: Path) -> None:
    store = RawStore(tmp_path)

    outcome = provision_report(LabApi().client(), store, CODE, sleep=nothing)

    assert outcome.pulls == (22, 30)
    assert store.fight_ids("ours", CODE) == (22, 30)


def test_a_named_fight_is_the_only_one_fetched(tmp_path: Path) -> None:
    api = LabApi()
    store = RawStore(tmp_path)

    provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)

    assert store.fight_ids("ours", CODE) == (22,)
    assert all(variables.get("fightId") in (None, 22) for _, variables in api.calls)


def test_a_trash_fight_is_refused_before_any_pull_is_fetched(tmp_path: Path) -> None:
    store = RawStore(tmp_path)

    with pytest.raises(IngestError, match="Fight 1 is not a boss fight"):
        provision_report(LabApi().client(), store, CODE, fight_ids=(22, 1), sleep=nothing)

    assert store.fight_ids("ours", CODE) == ()


def test_a_pull_holds_the_core_streams_the_positions_and_one_aura_table_per_player(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)

    provision_report(LabApi().client(), store, CODE, fight_ids=(22,), sleep=nothing)

    pull = tmp_path / "ours" / CODE / "22"
    assert {path.stem for path in pull.glob("*.json")} == PULL_STREAMS
    assert {path.stem for path in (tmp_path / "ours" / CODE).glob("*.json")} == {
        "Fights", "Abilities",
    }
    auras = store.entries("ours", CODE, 22, "AuraTable")
    assert auras is not None
    assert sorted(entry.variables["actorId"] for entry in auras) == [11, 12]


def test_a_second_run_reads_the_report_afresh_and_fetches_nothing_of_the_pull(
    tmp_path: Path,
) -> None:
    api = LabApi()
    store = RawStore(tmp_path)
    provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)
    api.calls.clear()

    outcome = provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)

    assert api.operations() == ["Fights", "Abilities"]
    assert outcome.fetched == 2


def test_at_the_reserve_each_pull_waits_for_the_reset_first(tmp_path: Path) -> None:
    waits: list[float] = []

    provision_report(
        LabApi(spent=3000.0).client(), RawStore(tmp_path), CODE,
        fight_ids=(22,), reserve=0.2, sleep=waits.append,
    )

    assert waits == [605.0]


def test_below_the_reserve_nothing_waits(tmp_path: Path) -> None:
    waits: list[float] = []

    provision_report(
        LabApi(spent=100.0).client(), RawStore(tmp_path), CODE,
        fight_ids=(22,), reserve=0.2, sleep=waits.append,
    )

    assert waits == []


def test_a_refused_pull_waits_for_the_reset_and_is_fetched_again(tmp_path: Path) -> None:
    api = LabApi(refusals={("AuraTable", 22): 3})
    store = RawStore(tmp_path)
    waits: list[float] = []

    outcome = provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=waits.append)

    assert waits == [605.0]
    assert outcome.pulls == (22,)
    auras = store.entries("ours", CODE, 22, "AuraTable")
    assert auras is not None
    assert len(auras) == 2


def test_a_pull_refused_twice_stops_the_run_and_keeps_what_was_committed(
    tmp_path: Path,
) -> None:
    api = LabApi(refusals={("AuraTable", 30): 6})
    store = RawStore(tmp_path)

    with pytest.raises(RateLimitExceeded):
        provision_report(api.client(), store, CODE, fight_ids=(22, 30), sleep=nothing)

    assert store.fight_ids("ours", CODE) == (22,)


def test_a_private_report_is_refused_before_anything_is_stored(tmp_path: Path) -> None:
    with pytest.raises(IngestError, match="not accessible"):
        provision_report(LabApi(private=True).client(), RawStore(tmp_path), CODE, sleep=nothing)

    assert not (tmp_path / "ours").exists()
```

Run: `uv run pytest tests/lab/test_provision.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'wowperf.lab.provision'`. The fixture imports it.

- [ ] **Step 8: Write the provisioner**

Create `src/wowperf/lab/provision.py`:

```python
# ABOUTME: Fetches whole raid nights into the raw store, pull by pull, within the hourly budget.
# ABOUTME: Drives the core's own encounter assembly, so the store holds exactly what it replays.

import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from typing import Any, NamedTuple

from wowperf.adapters.wcl.client import (
    CYCLE_SECONDS,
    RESET_MARGIN_SECONDS,
    RateLimitExceeded,
    WclClient,
)
from wowperf.adapters.wcl.ingest import boss_fights, select_raid_fight
from wowperf.adapters.wcl.pagination import Execute, fetch_all_events
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    AURA_TABLE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    FIGHTS_QUERY,
)
from wowperf.adapters.wcl.repository import (
    assemble_encounter,
    event_variables,
    read_report,
    require_report,
)
from wowperf.lab.raw_store import RawEntry, RawStore, RecordingSource, ReplaySource, Side

DEFAULT_RESERVE = 0.2
"""Share of the hourly budget provisioning leaves unspent: 720 of 3600 (design section 7.3).

It keeps a command run by hand possible while a night is being fetched."""


class ProvisionOutcome(NamedTuple):
    pulls: tuple[int, ...]
    fetched: int


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _silent(_: str) -> None:
    return None


def _fetching(client: WclClient) -> Execute:
    """The network as a payload source, refusing a null report before it is stored."""

    def fetch(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = client.execute(query, variables)
        require_report(payload, variables)
        return payload

    return fetch


def fetch_pull(source: Execute, report_code: str, fight_id: int) -> None:
    """Ask `source` for everything one pull needs: the core's streams, then the lab's own."""
    loaded = assemble_encounter(source, report_code, fight_id)
    fight = select_raid_fight(read_report(source, report_code)["fights"], fight_id)
    fetch_all_events(source, DAMAGE_TAKEN_POSITIONS_QUERY, event_variables(report_code, fight))
    for player in loaded.encounter.players:
        source(
            AURA_TABLE_QUERY,
            {"code": report_code, "fightId": fight_id, "actorId": player.actor_id},
        )


def _seconds_to_reset(client: WclClient) -> float:
    reading = client.last_quota
    remaining = float(reading.points_reset_in) if reading is not None else CYCLE_SECONDS
    return remaining + RESET_MARGIN_SECONDS


def wait_for_reserve(
    client: WclClient,
    reserve: float,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
) -> None:
    """Wait for the reset when the hour's spend has reached the reserve, and say so."""
    reading = client.last_quota
    if reading is None:
        return
    if reading.points_spent_this_hour < reading.limit_per_hour * (1 - reserve):
        return
    seconds = reading.points_reset_in + RESET_MARGIN_SECONDS
    say(
        f"{reading.points_spent_this_hour:.0f} of {reading.limit_per_hour} points spent this "
        f"hour, the {reserve:.0%} reserve reached; waiting {seconds:.0f} s for the reset."
    )
    sleep(seconds)


def provision_report(
    client: WclClient,
    store: RawStore,
    report_code: str,
    *,
    fight_ids: Sequence[int] = (),
    side: Side = "ours",
    reserve: float = DEFAULT_RESERVE,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = _silent,
    now: Callable[[], datetime] = _utc_now,
) -> ProvisionOutcome:
    """Fetch every boss pull of a report, or the named ones, into the raw store.

    The fight list and the ability names are read afresh on every run, so a
    pull logged since the last one is found; every other stream already on disk
    is replayed rather than fetched. A pull is committed whole once it has
    arrived. A pull the API refuses, after the client's own waits, waits for the
    reset and is fetched once more; refused again, the run stops, and every pull
    committed before it stays on disk.
    """
    fetch = _fetching(client)
    fetched = 0
    for query in (FIGHTS_QUERY, ABILITIES_QUERY):
        variables = {"code": report_code}
        fetched_at = now().isoformat(timespec="seconds")
        store.replace(side, RawEntry(query, variables, fetch(query, variables), fetched_at))
        fetched += 1

    fights = read_report(ReplaySource(store, side), report_code)["fights"]
    pulls = tuple(fight_ids) or tuple(int(fight["id"]) for fight in boss_fights(fights))
    for fight_id in pulls:
        select_raid_fight(fights, fight_id)

    def fetch_and_commit(fight_id: int) -> int:
        source = RecordingSource(store, side, fetch, now)
        fetch_pull(source, report_code, fight_id)
        return source.commit()

    for fight_id in pulls:
        wait_for_reserve(client, reserve, sleep, say)
        try:
            count = fetch_and_commit(fight_id)
        except RateLimitExceeded:
            seconds = _seconds_to_reset(client)
            say(
                f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
                "reset, then fetching it again."
            )
            sleep(seconds)
            count = fetch_and_commit(fight_id)
        say(f"Fight {fight_id}: {count} responses fetched.")
        fetched += count
    return ProvisionOutcome(pulls, fetched)
```

- [ ] **Step 9: Run the tests**

Run: `uv run pytest tests/lab/ tests/adapters/wcl/ tests/test_boundaries.py -q`
Expected: PASS.

- [ ] **Step 10: Run the gate**

Run: `uv run ruff check .`, then `uv run mypy`, then `uv run pytest -q`
Expected: all clean.

- [ ] **Step 11: Commit**

```bash
git add src/wowperf/adapters/wcl/client.py tests/adapters/wcl/test_last_quota.py src/wowperf/adapters/wcl/ingest.py tests/adapters/wcl/test_boss_fights.py src/wowperf/adapters/wcl/queries.py src/wowperf/lab/provision.py tests/lab/fixture.py tests/lab/test_provision.py
git commit -m "Provision raid nights into the raw store, pull by pull, within the hourly budget" -m "The provisioner drives the core's own encounter assembly through a recording source, so the store holds exactly what replaying it needs, and adds the positions stream and one aura table per player. It reads the fight list afresh each run, leaves a reserve of the hour for commands run by hand, and waits out one refusal per pull. The client's last quota reading is exposed because the reserve check must not spend a query of its own." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: The DuckDB schema and the loader

**Files:**
- Modify: `pyproject.toml` and `uv.lock`, through `uv add`
- Create: `src/wowperf/lab/store.py`
- Create: `tests/lab/test_store.py`
- Modify: `docs/plans/2026-12-19-raid-lab-design.md` §12 (the DuckDB row's result)

**Interfaces:**
- Consumes:
  - From Task 3: `assemble_encounter`, `read_report` and `read_ability_dictionary`.
  - From Task 4: `RawStore`, `ReplaySource`, `NotInRawStore` and `Side`.
  - From Task 5: `tests.lab.fixture.provisioned`, `CODE` and `LabApi`.
  - `build_player_auras` from `ingest`.
- Produces, in `wowperf.lab.store`:
  - `TABLES: dict[str, tuple[tuple[str, str], ...]]` and `POSITIONS_VIEW: str`
  - `class StoreError(Exception)`
  - `class LoadSummary(NamedTuple)`: `loaded: tuple[int, ...]`, `incomplete: tuple[tuple[int, str], ...]`
  - `connect(path: Path) -> duckdb.DuckDBPyConnection`
  - `load_report(con, store, side, report_code) -> LoadSummary`
  - `load_into(database: Path, store: RawStore, side: Side, report_code: str) -> LoadSummary`

- [ ] **Step 1: Add the dependency**

Run: `uv add duckdb`
Expected: `pyproject.toml` lists `duckdb>=<version>` under `dependencies`, and `uv.lock` changes. Then check it:

Run: `uv run python -c "import duckdb; print(duckdb.__version__)"`
Expected: a version number. The spike ran 2.0.1.

- [ ] **Step 2: Write the failing store tests**

Create `tests/lab/test_store.py`:

```python
# ABOUTME: Behaviour tests for the lab database: the schema, and a pull loaded from the raw store.
# ABOUTME: Rows keep positions and raw health; a reload replaces a pull; DuckDB's locking is pinned.

import subprocess
import sys
from pathlib import Path

import pytest

from tests.lab.fixture import CODE, provisioned
from wowperf.lab.raw_store import NotInRawStore, RawStore
from wowperf.lab.store import TABLES, connect, load_report

LOCK_PROBE = (
    "import sys\n"
    "import duckdb\n"
    "try:\n"
    "    duckdb.connect(sys.argv[1], read_only=True).close()\n"
    "except duckdb.Error:\n"
    "    sys.exit(3)\n"
)


def loaded_rows(tmp_path: Path, sql: str) -> list[tuple[object, ...]]:
    store = provisioned(tmp_path / "raw")
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_connecting_creates_every_table_and_the_positions_view(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        kinds = dict(
            con.execute(
                "SELECT table_name, table_type FROM information_schema.tables "
                "WHERE table_schema = 'main'"
            ).fetchall()
        )
        ts_type = con.execute(
            "SELECT data_type FROM information_schema.columns "
            "WHERE table_name = 'casts' AND column_name = 'ts'"
        ).fetchall()
    finally:
        con.close()

    assert {name for name, kind in kinds.items() if kind == "BASE TABLE"} == set(TABLES)
    assert {name for name, kind in kinds.items() if kind == "VIEW"} == {"positions"}
    assert ts_type == [("BIGINT",)]


def test_connecting_twice_keeps_the_schema(tmp_path: Path) -> None:
    connect(tmp_path / "lab.duckdb").close()

    connect(tmp_path / "lab.duckdb").close()


def test_a_pull_is_one_fight_row_with_its_outcome_and_where_its_partition_came_from(
    tmp_path: Path,
) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT fight_id, side, encounter_id, boss_name, kill, size, start_ms, end_ms, "
        "report_start_ms, wcl_partition, partition_source FROM fights",
    )

    assert rows == [
        (22, "ours", 3421, "The Twin Fangs", True, 20, 1_000, 375_000, 0, 1, "report rankings")
    ]


def test_a_wipe_keeps_no_partition_it_did_not_read_from_the_report(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(30,))
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        rows = con.execute(
            "SELECT fight_id, kill, wcl_partition, partition_source FROM fights"
        ).fetchall()
    finally:
        con.close()

    assert rows == [(30, False, None, "data/season.toml")]


def test_players_carry_the_server_that_keys_them_across_reports(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT actor_id, name, server, class_name, spec, item_level FROM players "
        "ORDER BY actor_id",
    )

    assert rows == [
        (11, "Emberkin", "Hyjal", "Mage", "Arcane", 700),
        (12, "Stonewake", "Hyjal", "Warrior", "Protection", 702),
    ]


def test_casts_keep_the_position_and_health_that_ingestion_drops(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT seq, ts, event_type, source_id, ability_id, hit_points, max_hit_points, "
        "resource_actor, x, y FROM casts",
    )

    assert rows == [(0, 2_000, "cast", 11, 900, 700_000, 1_000_000, 1, 12_000, 34_000)]


def test_damage_taken_comes_from_the_stream_that_carries_positions(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT ts, source_id, target_id, ability_id, amount, unmitigated_amount, absorbed, "
        "hit_type, is_aoe, buffs, resource_actor, hit_points, x, y FROM damage_taken",
    )

    assert rows == [
        (3_000, 701, 11, 900, 500, 650, 150, 1, False, "391395.", 2, 690_000, 12_100, 34_050)
    ]


def test_positions_come_from_casts_and_from_hits_taken(tmp_path: Path) -> None:
    rows = loaded_rows(tmp_path, "SELECT actor_id, ts, x, y, source FROM positions ORDER BY ts")

    assert rows == [(11, 2_000, 12_000, 34_000, "cast"), (11, 3_000, 12_100, 34_050, "hit")]


def test_aura_bands_are_one_row_per_band(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT actor_id, ability_id, name, start_ms, end_ms FROM auras ORDER BY actor_id",
    )

    assert rows == [
        (11, 2825, "Bloodlust", 10_011, 50_000),
        (12, 2825, "Bloodlust", 10_012, 50_000),
    ]


def test_every_other_stream_lands_in_its_own_table(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT (SELECT count(*) FROM deaths), (SELECT count(*) FROM enemy_casts), "
        "(SELECT count(*) FROM interrupts), (SELECT count(*) FROM healing), "
        "(SELECT count(*) FROM resurrections)",
    )

    assert rows == [(1, 1, 1, 1, 0)]


def test_a_death_keeps_who_died(tmp_path: Path) -> None:
    rows = loaded_rows(tmp_path, "SELECT ts, target_id FROM deaths")

    assert rows == [(5_000, 11)]


def test_an_interrupt_keeps_the_kick_and_the_spell_it_stopped(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT source_id, target_id, ability_id, interrupted_ability_id FROM interrupts",
    )

    assert rows == [(11, 701, 300, 950)]


def test_a_heal_keeps_its_healer_and_its_target(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path, "SELECT event_type, source_id, target_id, ability_id, amount FROM healing"
    )

    assert rows == [("heal", 12, 11, 774, 4_200)]


def test_abilities_are_loaded_once_per_report(tmp_path: Path) -> None:
    rows = loaded_rows(tmp_path, "SELECT ability_id, name, icon FROM abilities")

    assert rows == [(900, "Venom Bolt", "spell_x.jpg")]


def test_loading_twice_replaces_a_pull_rather_than_doubling_it(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        load_report(con, store, "ours", CODE)
        counts = con.execute(
            "SELECT (SELECT count(*) FROM fights), (SELECT count(*) FROM casts), "
            "(SELECT count(*) FROM abilities)"
        ).fetchall()
    finally:
        con.close()

    assert counts == [(1, 1, 1)]


def test_a_pull_missing_a_stream_is_reported_and_left_out(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    (tmp_path / "raw" / "ours" / CODE / "30" / "Interrupts.json").unlink()
    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", CODE)
        fights = con.execute("SELECT fight_id FROM fights").fetchall()
    finally:
        con.close()

    assert summary.loaded == (22,)
    assert [fight_id for fight_id, _ in summary.incomplete] == [30]
    assert "Interrupts" in summary.incomplete[0][1]
    assert fights == [(22,)]


def test_a_report_never_provisioned_says_how_to_fetch_it(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        with pytest.raises(NotInRawStore, match="wowperf lab provision"):
            load_report(con, RawStore(tmp_path / "raw"), "ours", CODE)
    finally:
        con.close()


def test_a_second_process_cannot_open_the_database_while_a_writer_holds_it(
    tmp_path: Path,
) -> None:
    """Design section 7.5 plans the follow loop on this, so it is pinned here.

    While one process holds the file open for writing, another cannot open it
    even read-only; once the writer closes it, a reader can.
    """
    database = tmp_path / "lab.duckdb"
    command = [sys.executable, "-c", LOCK_PROBE, str(database)]
    writer = connect(database)
    try:
        refused = subprocess.run(command, capture_output=True, timeout=120, check=False)
    finally:
        writer.close()
    allowed = subprocess.run(command, capture_output=True, timeout=120, check=False)

    assert refused.returncode == 3
    assert allowed.returncode == 0
```

The expected rows are read off the fixture: fight 22's row in `RAID_FIGHTS_PAYLOAD`, partition 1 from `RAID_RANKINGS_DPS_PAYLOAD`. `class_name` is the actor's `subType`, as `_build_players` reads it. Fight 30 is the fixture's wipe, with no rankings row.

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/lab/test_store.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'wowperf.lab.store'`.

- [ ] **Step 4: Write the store**

Create `src/wowperf/lab/store.py`:

```python
# ABOUTME: The raid lab's DuckDB schema, and the loader that fills it from the raw store.
# ABOUTME: Rows keep what ingestion drops, positions and raw health among them, and judge nothing.

import json
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

import duckdb

from wowperf.adapters.wcl.ingest import IngestError, build_player_auras
from wowperf.adapters.wcl.repository import (
    assemble_encounter,
    read_ability_dictionary,
    read_report,
)
from wowperf.lab.raw_store import NotInRawStore, RawStore, ReplaySource, Side

Column = tuple[str, str]
Row = dict[str, Any]

PULL_KEY: tuple[Column, ...] = (("report_code", "VARCHAR"), ("fight_id", "INTEGER"))
EVENT_KEY: tuple[Column, ...] = (*PULL_KEY, ("seq", "INTEGER"), ("ts", "BIGINT"))

# Declared, never inferred: inference typed some ids HUGEINT in the spike (design
# section 10). Timestamps are milliseconds, as the log gives them, and stay so.
TABLES: dict[str, tuple[Column, ...]] = {
    "fights": (
        *PULL_KEY,
        ("side", "VARCHAR"),
        ("encounter_id", "INTEGER"),
        ("boss_name", "VARCHAR"),
        ("difficulty", "INTEGER"),
        ("size", "INTEGER"),
        ("kill", "BOOLEAN"),
        ("fight_percentage", "DOUBLE"),
        ("boss_percentage", "DOUBLE"),
        ("last_phase", "INTEGER"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
        ("report_start_ms", "BIGINT"),
        ("wcl_partition", "INTEGER"),
        ("partition_source", "VARCHAR"),
    ),
    "players": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("name", "VARCHAR"),
        ("server", "VARCHAR"),
        ("class_name", "VARCHAR"),
        ("spec", "VARCHAR"),
        ("item_level", "INTEGER"),
    ),
    "abilities": (
        ("report_code", "VARCHAR"),
        ("ability_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("icon", "VARCHAR"),
    ),
    "casts": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("hit_points", "BIGINT"),
        ("max_hit_points", "BIGINT"),
        ("resource_actor", "INTEGER"),
        ("x", "INTEGER"),
        ("y", "INTEGER"),
    ),
    "enemy_casts": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
    ),
    "deaths": (
        *EVENT_KEY,
        ("target_id", "INTEGER"),
        ("killer_id", "INTEGER"),
        ("killer_instance", "INTEGER"),
        ("killing_ability_id", "BIGINT"),
    ),
    "damage_taken": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("amount", "BIGINT"),
        ("unmitigated_amount", "BIGINT"),
        ("absorbed", "BIGINT"),
        ("mitigated", "BIGINT"),
        ("overkill", "BIGINT"),
        ("hit_type", "INTEGER"),
        ("tick", "BOOLEAN"),
        ("is_aoe", "BOOLEAN"),
        ("buffs", "VARCHAR"),
        ("resource_actor", "INTEGER"),
        ("hit_points", "BIGINT"),
        ("max_hit_points", "BIGINT"),
        ("x", "INTEGER"),
        ("y", "INTEGER"),
    ),
    "interrupts": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("interrupted_ability_id", "BIGINT"),
    ),
    "resurrections": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
    ),
    "healing": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("amount", "BIGINT"),
        ("soaked_ability_id", "BIGINT"),
        ("attacker_id", "INTEGER"),
    ),
    "auras": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
}

PULL_TABLES = tuple(table for table in TABLES if table != "abilities")

# Where a player stood, in hundredths of a yard: a cast places its caster on rows
# whose resourceActor is 1, a hit places its victim on rows whose resourceActor
# is 2 (`.claude/skills/wcl-api/SKILL.md`, "Positions, and what the resource
# flag adds").
POSITIONS_VIEW = """
CREATE OR REPLACE VIEW positions AS
SELECT report_code, fight_id, source_id AS actor_id, ts, x, y, 'cast' AS source
FROM casts
WHERE resource_actor = 1 AND x IS NOT NULL AND y IS NOT NULL
UNION ALL
SELECT report_code, fight_id, target_id AS actor_id, ts, x, y, 'hit' AS source
FROM damage_taken
WHERE resource_actor = 2 AND x IS NOT NULL AND y IS NOT NULL
"""


class StoreError(Exception):
    """The database refused to open or to load. Carries DuckDB's own message."""


class LoadSummary(NamedTuple):
    loaded: tuple[int, ...]
    incomplete: tuple[tuple[int, str], ...]


def _cast_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance"),
        "ability_id": event.get("abilityGameID"),
        "hit_points": event.get("hitPoints"),
        "max_hit_points": event.get("maxHitPoints"),
        "resource_actor": event.get("resourceActor"),
        "x": event.get("x"),
        "y": event.get("y"),
    }


def _enemy_cast_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance"),
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
    }


def _death_row(event: Row) -> Row:
    return {
        "target_id": event.get("targetID"),
        "killer_id": event.get("killerID"),
        "killer_instance": event.get("killerInstance"),
        "killing_ability_id": event.get("killingAbilityGameID"),
    }


def _damage_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance"),
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
        "amount": event.get("amount"),
        "unmitigated_amount": event.get("unmitigatedAmount"),
        "absorbed": event.get("absorbed"),
        "mitigated": event.get("mitigated"),
        "overkill": event.get("overkill"),
        "hit_type": event.get("hitType"),
        "tick": event.get("tick"),
        "is_aoe": event.get("isAoE"),
        "buffs": event.get("buffs"),
        "resource_actor": event.get("resourceActor"),
        "hit_points": event.get("hitPoints"),
        "max_hit_points": event.get("maxHitPoints"),
        "x": event.get("x"),
        "y": event.get("y"),
    }


def _interrupt_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance"),
        "ability_id": event.get("abilityGameID"),
        "interrupted_ability_id": event.get("extraAbilityGameID"),
    }


def _resurrection_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
    }


def _healing_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "ability_id": event.get("abilityGameID"),
        "amount": event.get("amount"),
        "soaked_ability_id": event.get("extraAbilityGameID"),
        "attacker_id": event.get("attackerID"),
    }


# Which stored stream fills which table. Healing is fetched only for a pull with
# deaths, so a pull without its file is still whole.
EVENT_STREAMS: tuple[tuple[str, str, Callable[[Row], Row]], ...] = (
    ("casts", "Casts", _cast_row),
    ("enemy_casts", "EnemyCasts", _enemy_cast_row),
    ("deaths", "Deaths", _death_row),
    ("damage_taken", "DamageTakenPositions", _damage_row),
    ("interrupts", "Interrupts", _interrupt_row),
    ("resurrections", "Resurrects", _resurrection_row),
    ("healing", "Healing", _healing_row),
)
OPTIONAL_STREAMS = frozenset({"Healing"})


def connect(path: Path) -> duckdb.DuckDBPyConnection:
    """Open the lab database, creating its tables and views where they are missing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    for table, columns in TABLES.items():
        declared = ", ".join(f"{name} {kind}" for name, kind in columns)
        con.execute(f"CREATE TABLE IF NOT EXISTS {table} ({declared})")
    con.execute(POSITIONS_VIEW)
    return con


def _insert(con: duckdb.DuckDBPyConnection, table: str, rows: list[Row]) -> None:
    """Bulk-insert through a newline-delimited JSON file read with the declared types."""
    if not rows:
        return
    columns = TABLES[table]
    names = ", ".join(name for name, _ in columns)
    struct = ", ".join(f"'{name}': '{kind}'" for name, kind in columns)
    with tempfile.TemporaryDirectory() as directory:
        staging = Path(directory) / f"{table}.ndjson"
        with staging.open("w", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps({name: row.get(name) for name, _ in columns}) + "\n")
        source = staging.as_posix().replace("'", "''")
        con.execute(
            f"INSERT INTO {table} SELECT {names} FROM read_json('{source}', "
            f"format = 'newline_delimited', columns = {{{struct}}})"
        )


def _stream_events(
    store: RawStore, side: Side, report_code: str, fight_id: int, operation: str
) -> list[Row]:
    entries = store.entries(side, report_code, fight_id, operation)
    if entries is None:
        if operation in OPTIONAL_STREAMS:
            return []
        raise NotInRawStore(f"Fight {fight_id} has no {operation} stream in the raw store")
    return [
        event
        for entry in entries
        for event in entry.payload["reportData"]["report"]["events"]["data"]
    ]


def _pull_rows(
    store: RawStore,
    side: Side,
    source: ReplaySource,
    report: dict[str, Any],
    report_code: str,
    fight_id: int,
) -> dict[str, list[Row]]:
    loaded = assemble_encounter(source, report_code, fight_id)
    encounter = loaded.encounter
    key: Row = {"report_code": report_code, "fight_id": fight_id}
    actors = (report.get("masterData") or {}).get("actors") or []
    servers = {int(actor["id"]): actor.get("server") for actor in actors}

    rows: dict[str, list[Row]] = {
        "fights": [
            {
                **key,
                "side": side,
                "encounter_id": encounter.encounter_id,
                "boss_name": encounter.boss_name,
                "difficulty": encounter.difficulty,
                "size": encounter.size,
                "kill": encounter.kill,
                "fight_percentage": encounter.fight_percentage,
                "boss_percentage": encounter.boss_percentage,
                "last_phase": encounter.last_phase,
                "start_ms": encounter.start_ms,
                "end_ms": encounter.end_ms,
                "report_start_ms": report.get("startTime"),
                # Kept only when the report's own rankings row gave it. On a wipe
                # the core falls back to data/season.toml, whose value the lab
                # design records as stale (section 6.4), and a known-wrong value
                # would read as a measured one.
                "wcl_partition": (
                    encounter.partition if loaded.partition_source == "report rankings" else None
                ),
                "partition_source": loaded.partition_source,
            }
        ],
        "players": [
            {
                **key,
                "actor_id": player.actor_id,
                "name": player.name,
                "server": servers.get(player.actor_id),
                "class_name": player.class_name,
                "spec": player.spec,
                "item_level": player.item_level,
            }
            for player in encounter.players
        ],
    }

    for table, operation, row_of in EVENT_STREAMS:
        events = _stream_events(store, side, report_code, fight_id, operation)
        rows[table] = [
            {**key, "seq": seq, "ts": event.get("timestamp"), **row_of(event)}
            for seq, event in enumerate(events)
        ]

    tables = store.entries(side, report_code, fight_id, "AuraTable")
    if tables is None and encounter.players:
        raise NotInRawStore(f"Fight {fight_id} has no AuraTable stream in the raw store")
    rows["auras"] = [
        {
            **key,
            "actor_id": int(entry.variables["actorId"]),
            "ability_id": aura.ability_id,
            "name": aura.name,
            "start_ms": band.start_ms,
            "end_ms": band.end_ms,
        }
        for entry in tables or []
        for aura in build_player_auras(entry.payload, int(entry.variables["actorId"])).on_self
        for band in aura.bands
    ]
    return rows


def load_report(
    con: duckdb.DuckDBPyConnection, store: RawStore, side: Side, report_code: str
) -> LoadSummary:
    """Replace one report's rows with what its raw store holds, in one transaction.

    A pull whose streams are not all on disk is left out and named, rather than
    loaded in part: a missing stream would read as a quiet pull.
    """
    source = ReplaySource(store, side)
    try:
        report = read_report(source, report_code)
    except NotInRawStore as error:
        raise NotInRawStore(
            f"Report {report_code} is not in the raw store at {store.root}; fetch it with "
            f"`wowperf lab provision {report_code}` first"
        ) from error
    names, icons = read_ability_dictionary(source, report_code)
    icon_of = dict(icons)

    loaded: list[int] = []
    incomplete: list[tuple[int, str]] = []
    con.execute("BEGIN TRANSACTION")
    try:
        con.execute("DELETE FROM abilities WHERE report_code = ?", [report_code])
        _insert(
            con,
            "abilities",
            [
                {"report_code": report_code, "ability_id": ability_id, "name": name,
                 "icon": icon_of.get(ability_id)}
                for ability_id, name in names.items()
            ],
        )
        for fight_id in store.fight_ids(side, report_code):
            for table in PULL_TABLES:
                con.execute(
                    f"DELETE FROM {table} WHERE report_code = ? AND fight_id = ?",
                    [report_code, fight_id],
                )
            try:
                rows = _pull_rows(store, side, source, report, report_code, fight_id)
            except (NotInRawStore, IngestError) as error:
                incomplete.append((fight_id, str(error)))
                continue
            for table, table_rows in rows.items():
                _insert(con, table, table_rows)
            loaded.append(fight_id)
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise
    return LoadSummary(tuple(loaded), tuple(incomplete))


def load_into(database: Path, store: RawStore, side: Side, report_code: str) -> LoadSummary:
    """Open the database only for the length of one load, as design section 7.5 needs."""
    try:
        con = connect(database)
    except duckdb.Error as error:
        raise StoreError(
            f"The lab database at {database} could not be opened: {error}"
        ) from error
    try:
        return load_report(con, store, side, report_code)
    except duckdb.Error as error:
        raise StoreError(
            f"Loading report {report_code} into {database} failed: {error}"
        ) from error
    finally:
        con.close()
```

- [ ] **Step 5: Run the tests**

Run: `uv run pytest tests/lab/test_store.py -q`
Expected: PASS.

Three ways it can fail, and what to do:
- **Windows refuses to delete the staging file** (`WinError 32`) when `TemporaryDirectory` exits. Stop and report it. Do not add `ignore_cleanup_errors`, which would hide a handle DuckDB keeps open.
- **DuckDB rejects `columns = {...}` in `read_json`.** Stop, read the installed version's `read_json` documentation, and report what it accepts rather than guessing.
- **The locking test fails.** Then DuckDB lets another process read alongside a writer, or refuses a reader after the writer closed. Record which, in Step 7, and tell the owner. The follow loop's plan (design §7.5) changes.

- [ ] **Step 6: Run the gate**

Run: `uv run ruff check .`, then `uv run mypy`, then `uv run pytest -q`
Expected: all clean.

If mypy reports that `duckdb` has no type information, add this to `pyproject.toml`:

```toml
[[tool.mypy.overrides]]
module = ["duckdb", "duckdb.*"]
ignore_missing_imports = true
```

Name it in the task report, and do not widen it to any other module.

- [ ] **Step 7: Record DuckDB's locking in the design**

In `docs/plans/2026-12-19-raid-lab-design.md` §12, append to the DuckDB row's "Decides" cell:

` Measured <date>, DuckDB <version>: another process cannot open the file while a writer holds it, even read-only, and can once it is closed (tests/lab/test_store.py).`

Use whatever the test showed, if it differs.

- [ ] **Step 8: Commit**

```bash
git add pyproject.toml uv.lock src/wowperf/lab/store.py tests/lab/test_store.py docs/plans/2026-12-19-raid-lab-design.md
git commit -m "Load the raw store into a DuckDB database, positions included" -m "The lab's questions join across pulls and nights, which the hand-made scripts did by copying functions between files. A declared schema keeps what ingestion drops, the x and y of every cast and hit and the raw health readings, and the positions view reads them as one track per player. The core's own assembly rebuilds each fight and roster, so no parse is written twice. DuckDB's one-writer locking, which the follow loop will rely on, is pinned by a test." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: The commands, and the live end-to-end test

**Files:**
- Modify: `src/wowperf/cli.py`:
  - split `build_client` out of `build_repository`;
  - register `lab_app` after `app`;
  - add the two commands at the end of the file.
- Modify: `.gitignore`
- Modify: `CLAUDE.md` (Commands table)
- Create: `tests/lab/test_lab_cli.py`
- Create: `tests/e2e/test_lab_e2e.py`

**Interfaces:**
- Consumes:
  - From Task 4: `RawStore` and `NotInRawStore`.
  - From Task 5: `provision_report` and `DEFAULT_RESERVE`.
  - From Task 6: `load_into`, `LoadSummary`, `StoreError`, `connect` and `load_report`.
  - Existing helpers in `cli.py`: `_quota_sentence`, `_echo_cost_breakdown` and `parse_report_url`.
- Produces:
  - `build_client() -> WclClient`, in `wowperf.cli`.
  - `wowperf lab provision <report> [--fight N]... [--reserve F] [--data-dir DIR]`.
  - `wowperf lab load <report> [--data-dir DIR]`.

- [ ] **Step 1: Write the failing command tests**

Create `tests/lab/test_lab_cli.py`:

```python
# ABOUTME: Behaviour tests for `wowperf lab provision` and `wowperf lab load`, offline.
# ABOUTME: The real wiring runs over the lab fixture's transport; loading never touches the network.

from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from tests.lab.fixture import CODE, LabApi
from wowperf.cli import app
from wowperf.lab.store import connect

runner = CliRunner()


@pytest.fixture
def lab_api(monkeypatch: pytest.MonkeyPatch) -> LabApi:
    """Point the commands at the lab fixture, keeping the real wiring otherwise intact."""
    api = LabApi()
    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=httpx.MockTransport(api.handler))

    monkeypatch.setattr(httpx, "Client", fake_client)
    monkeypatch.setenv("WCL_CLIENT_ID", "id")
    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")
    return api


def fights_in(database: Path) -> list[tuple[object, ...]]:
    con = connect(database)
    try:
        return con.execute("SELECT fight_id FROM fights ORDER BY fight_id").fetchall()
    finally:
        con.close()


def test_the_lab_offers_provision_and_load() -> None:
    result = runner.invoke(app, ["lab", "--help"])

    assert result.exit_code == 0
    assert "provision" in result.stdout
    assert "load" in result.stdout


def test_provision_fetches_a_pull_and_loads_it(lab_api: LabApi, tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    assert f"1 pull of {CODE} loaded into" in result.stdout
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]
    assert (tmp_path / "raw" / "ours" / CODE / "22" / "AuraTable.json").exists()


def test_load_rebuilds_the_database_without_the_network(lab_api: LabApi, tmp_path: Path) -> None:
    runner.invoke(app, ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)])
    (tmp_path / "lab.duckdb").unlink()
    lab_api.calls.clear()

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert lab_api.calls == []
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]


def test_loading_a_report_never_provisioned_says_how_to_fetch_it(tmp_path: Path) -> None:
    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "wowperf lab provision" in result.stderr


def test_a_fight_named_in_the_url_is_the_one_provisioned(
    lab_api: LabApi, tmp_path: Path
) -> None:
    url = f"https://www.warcraftlogs.com/reports/{CODE}?fight=22"

    result = runner.invoke(app, ["lab", "provision", url, "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]
```

Run: `uv run pytest tests/lab/test_lab_cli.py -q`
Expected: FAIL. `lab --help` exits 2 ("No such command 'lab'").

- [ ] **Step 2: Split `build_client` out of `build_repository`**

In `src/wowperf/cli.py`, replace the whole `build_repository` function with the two functions below. The body is the same code; the comments move with it.

```python
def build_client() -> WclClient:
    """A Warcraft Logs client over the credentials in the environment or a `.env` file."""
    # Credentials come from a `.env` in the working directory, which is how a
    # fresh clone is told to hold them, or from the environment, which wins.
    apply_dotenv(Path.cwd() / ".env", os.environ)

    client_id = os.environ.get("WCL_CLIENT_ID")
    client_secret = os.environ.get("WCL_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise typer.BadParameter(
            "Set WCL_CLIENT_ID and WCL_CLIENT_SECRET, either in your environment or "
            "in a .env file in the directory you run this from: copy .env.example to "
            ".env and fill both values in. Create a client at "
            "https://www.warcraftlogs.com/api/clients/"
        )

    http = httpx.Client(timeout=60.0)
    return WclClient(
        TokenProvider(client_id, client_secret, http),
        http,
        # A wait for the hourly reset can run to an hour, so the reader is
        # told why the command paused and for how long before it sleeps.
        on_wait=lambda line: typer.secho(line, err=True, fg="yellow"),
    )


def build_repository(cache_dir: Path) -> WclRunRepository:
    return WclRunRepository(build_client(), DiskCache(cache_dir))
```

Run: `uv run pytest tests/test_cli.py -q`
Expected: PASS, unchanged.

- [ ] **Step 3: Register the lab group and write the two commands**

In `src/wowperf/cli.py`, add these imports in their sorted places among the `wowperf.*` imports (`uv run ruff check .` names any misplacement):

```python
from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
from wowperf.lab.raw_store import NotInRawStore, RawStore
from wowperf.lab.store import LoadSummary, StoreError, load_into
```

Right after the line `app = typer.Typer(help="Analyse World of Warcraft logs and report what to improve.")`, add:

```python
lab_app = typer.Typer(help="The raid lab: whole raid nights in a local database, read offline.")
app.add_typer(lab_app, name="lab")
```

At the end of the file, add:

```python
DEFAULT_LAB_DIR = Path("lab-data")
LAB_RAW_SUBDIR = "raw"
LAB_DATABASE = "lab.duckdb"


def _echo_lab_summary(code: str, summary: LoadSummary, database: Path) -> None:
    pulls = len(summary.loaded)
    typer.echo(f"{pulls} pull{'' if pulls == 1 else 's'} of {code} loaded into {database}")
    for fight_id, reason in summary.incomplete:
        typer.secho(f"fight {fight_id} left out: {reason}", err=True, fg="yellow")


@lab_app.command("provision")
def lab_provision(
    report: str = typer.Argument(..., help="Report URL or code"),
    fight: list[int] = typer.Option(
        [],
        "--fight",
        help="A boss fight to fetch. Repeatable; every boss fight in the report when none "
        "is named",
    ),
    reserve: float = typer.Option(
        DEFAULT_RESERVE,
        min=0.0,
        max=0.9,
        help="Share of the hourly point budget left unspent, so other commands can still run",
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Fetch one of our reports into the lab's raw store, then load it into the database.

    A pull already on disk costs nothing to fetch again: only the report's fight
    list and ability names are read afresh, so a pull logged since the last run
    is found.
    """
    # See the matching comment on `fetch`: Windows gives the process a
    # locale-dependent stdout encoding that cannot hold non-ASCII names.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    database = data_dir / LAB_DATABASE
    try:
        code, fight_from_url = parse_report_url(report)
        named = tuple(fight) or ((fight_from_url,) if fight_from_url is not None else ())
        client = build_client()
        before = client.rate_limit()
        store = RawStore(data_dir / LAB_RAW_SUBDIR)
        provision_report(
            client,
            store,
            code,
            fight_ids=named,
            reserve=reserve,
            say=lambda line: typer.echo(line, err=True),
        )
        after = client.rate_limit()
        summary = load_into(database, store, "ours", code)
    except (ValueError, NotInRawStore, WclError, httpx.HTTPError, OSError, StoreError) as error:
        # IngestError subclasses ValueError, and NotInRawStore is a LookupError,
        # named here for that reason. Anything else keeps its traceback, because
        # an unexpected failure is a bug and should look like one.
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    _echo_lab_summary(code, summary, database)
    typer.echo(_quota_sentence(before, after), err=True)
    _echo_cost_breakdown(client.costs)


@lab_app.command("load")
def lab_load(
    report: str = typer.Argument(..., help="Report URL or code"),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Rebuild one report's rows in the database from the raw store. Offline: spends nothing."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    database = data_dir / LAB_DATABASE
    try:
        code, _ = parse_report_url(report)
        summary = load_into(database, RawStore(data_dir / LAB_RAW_SUBDIR), "ours", code)
    except (ValueError, NotInRawStore, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    _echo_lab_summary(code, summary, database)
```

- [ ] **Step 4: Run the command tests**

Run: `uv run pytest tests/lab/test_lab_cli.py tests/test_boundaries.py -q`
Expected: PASS. The boundary test lets `cli.py` import the lab, and nothing else.

- [ ] **Step 5: Keep the data out of git, and document the commands**

In `.gitignore`, after the line `out/`, add:

```
/lab-data/
```

In `CLAUDE.md`, add two rows to the Commands table, right after the `audit-data` row:

```markdown
| `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it |
| `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store; offline, spends nothing |
```

- [ ] **Step 6: Write the end-to-end test**

Create `tests/e2e/test_lab_e2e.py`:

```python
# ABOUTME: End-to-end: the canonical wipe provisioned into the lab and loaded, against the live API.
# ABOUTME: Spends quota, about seventy points cold. Marked e2e so the offline gate skips it.

from pathlib import Path

import pytest

from wowperf.cli import build_client
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import connect, load_report

REPORT = "cW38jmwdnZfbHVL4"
WIPE = 30  # the canonical wipe CLAUDE.md names


@pytest.mark.e2e
def test_the_canonical_wipe_is_provisioned_and_answers_offline(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    outcome = provision_report(build_client(), store, REPORT, fight_ids=(WIPE,))
    assert outcome.pulls == (WIPE,)

    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", REPORT)
        fight = con.execute("SELECT kill, size FROM fights").fetchall()
        players = con.execute("SELECT count(*), count(server) FROM players").fetchall()
        hits = con.execute("SELECT count(*) FROM damage_taken").fetchall()
        sources = dict(
            con.execute("SELECT source, count(*) FROM positions GROUP BY source").fetchall()
        )
        unplaced = con.execute(
            "SELECT count(*) FROM players p WHERE NOT EXISTS (SELECT 1 FROM positions q "
            "WHERE q.fight_id = p.fight_id AND q.actor_id = p.actor_id)"
        ).fetchall()
        aura_players = con.execute("SELECT count(DISTINCT actor_id) FROM auras").fetchall()
    finally:
        con.close()

    plain = store.entries("ours", REPORT, WIPE, "DamageTaken") or []
    plain_rows = sum(len(e.payload["reportData"]["report"]["events"]["data"]) for e in plain)

    assert summary.loaded == (WIPE,)
    assert summary.incomplete == ()
    assert fight == [(False, 20)]
    assert players == [(20, 20)]
    # The design's assumption, re-checked on every live run: the positions stream
    # holds the same hits as the plain one the core reads.
    assert hits == [(plain_rows,)]
    assert sources.get("cast", 0) > 0
    assert sources.get("hit", 0) > 0
    assert unplaced == [(0,)]
    assert aura_players == [(20,)]
```

- [ ] **Step 7: Run it against the API**

Run: `uv run pytest tests/e2e/test_lab_e2e.py -m e2e -q`
Expected: PASS. The test asserts no cost; Task 8 records what provisioning costs, from the command's own breakdown.

If `unplaced` is not zero, find which player has no position and why before touching the assertion. A player who never cast and was never hit is a finding to report, not a test to loosen.

- [ ] **Step 8: Run the gate**

Run: `uv run ruff check .`, then `uv run mypy`, then `uv run pytest -q`
Expected: all clean, e2e deselected.

- [ ] **Step 9: Commit**

```bash
git add src/wowperf/cli.py .gitignore CLAUDE.md tests/lab/test_lab_cli.py tests/e2e/test_lab_e2e.py
git commit -m "Add wowperf lab provision and wowperf lab load" -m "Provisioning a night is now one command that fetches, loads and prints where its points went, and loading is a second, offline one, so a changed ingestion rule never spends quota. The client is built apart from the repository, because the lab needs the client and none of the response cache. The lab's data directory stays out of git." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: The live run: one of our nights, queried offline

This is the slice's done-criterion (design §11, row 1). It spends quota on our own report: about 1,400 to 1,800 points for 27 pulls. That estimate is per-operation arithmetic over `wcl-api`'s recorded costs: roughly 50 to 65 a pull, with aura tables and per-death healing the bulk of it. The reserve makes it wait rather than starve other commands.

**Files:**
- Modify: `.claude/skills/wcl-api/SKILL.md` (the measured cost)

- [ ] **Step 1: Provision the 17 December night, in the background**

Run in the background (it can take an hour if the reserve is reached):

```bash
uv run wowperf lab provision jMB8vZQWh7N6PyD1
```

Expected:
- one `Fight N: K responses fetched.` line per pull;
- then `27 pulls of jMB8vZQWh7N6PyD1 loaded into lab-data/lab.duckdb`, the rate-limit sentence and the cost breakdown.

Keep the whole output. If any pull is listed as left out, read its reason, then fix the cause, or report it, before going on.

- [ ] **Step 2: Read the database offline**

With the network unused, run:

```bash
uv run python -c "
import duckdb
con = duckdb.connect('lab-data/lab.duckdb', read_only=True)
for table in ('fights', 'players', 'casts', 'enemy_casts', 'deaths', 'damage_taken', 'interrupts', 'resurrections', 'healing', 'auras', 'abilities'):
    print(table, con.execute(f'SELECT count(*) FROM {table}').fetchone()[0])
print('player deaths', con.execute('SELECT count(*) FROM deaths d JOIN players p ON p.report_code = d.report_code AND p.fight_id = d.fight_id AND p.actor_id = d.target_id').fetchone()[0])
print('positions', con.execute('SELECT source, count(*), count(DISTINCT fight_id * 1000 + actor_id) FROM positions GROUP BY source ORDER BY source').fetchall())
print('players never placed', con.execute('SELECT count(*) FROM players p WHERE NOT EXISTS (SELECT 1 FROM positions q WHERE q.report_code = p.report_code AND q.fight_id = p.fight_id AND q.actor_id = p.actor_id)').fetchone()[0])
"
```

- [ ] **Step 3: Compare with the spike, and check the positions stream at scale**

The spike of 2026-12-19 (design §10) read this same night from the core's cache. Expect `fights` 27, `casts` 106,347, `damage_taken` 177,864, `enemy_casts` 3,644 and `player deaths` 519. Any difference is investigated and explained, or fixed, before the slice is called done; it is never explained away.

Then check, pull by pull, that the positions stream holds the same hits as the plain one:

```bash
uv run python -c "
from pathlib import Path
from wowperf.lab.raw_store import RawStore
store = RawStore(Path('lab-data/raw'))
def rows(fight, operation):
    return sum(len(e.payload['reportData']['report']['events']['data']) for e in store.entries('ours', 'jMB8vZQWh7N6PyD1', fight, operation) or [])
odd = [(f, rows(f, 'DamageTaken'), rows(f, 'DamageTakenPositions')) for f in store.fight_ids('ours', 'jMB8vZQWh7N6PyD1') if rows(f, 'DamageTaken') != rows(f, 'DamageTakenPositions')]
print('pulls where the two streams differ:', odd)
"
```

Expected: `pulls where the two streams differ: []`.

- [ ] **Step 4: Record the cost in `wcl-api`**

Under "## Rate limit", after the last bullet of measurements, add one dated bullet:
- **What:** `wowperf lab provision` on a 27-pull Mythic night, cold, on report `jMB8vZQWh7N6PyD1`.
- **Composition:** the total and the per-operation breakdown, as the command printed them.
- **Per pull:** the total divided by 27, labelled as arithmetic over a total rather than a measured marginal cost, as the file's other such figures are.
- **Re-run:** the warm figure, from a second `uv run wowperf lab provision jMB8vZQWh7N6PyD1`, which should spend about 5 points: Fights, Abilities and the two quota reads.

- [ ] **Step 5: Report the distribution to the owner**

In the task report, give:
- the counts from Steps 2 and 3, and the spike comparison;
- position samples by source;
- how many player-pulls have no position at all.

Slice 1 adds no judgement, so there is no state distribution to read. What is reported is whether every stream arrived and every player is placed.

- [ ] **Step 6: Commit**

```bash
git add .claude/skills/wcl-api/SKILL.md
git commit -m "Record what provisioning a whole raid night into the lab costs" -m "The first live night through the lab, the slice's done-criterion, measured against the spike's counts for the same night. The cost is the figure later nights and the reference sample will be planned with." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the design

| Design | Where |
|---|---|
| §11 row 1: measurements of §12 except the live log | Task 1 (API), Task 6 (DuckDB locking). The live log stays with slice 6. |
| §11 row 1: boundary tests | Task 2 |
| §11 row 1: `CLAUDE.md` scoped, `wcl-api` and `DiskCache` docstring updated in the same change | Task 2 |
| §11 row 1: the shared `LoadedEncounter` seam | Task 3 |
| §11 row 1: raw store, `lab provision` in one pass | Tasks 4, 5, 7 |
| §11 row 1: schema and loader, positions included | Task 6 |
| §11 row 1: done when one night is provisioned and queried offline | Task 8 |
| §6.1 raw store layout | Task 4. The per-stream cost is not stored (deviation 2). |
| §6.2 declared schema, milliseconds | Task 6. What a later slice reads arrives with it (deviation 7). |
| §6.4 partition read from the data, not `data/season.toml` | Task 6 (deviation 8); Task 1 reads what a partition holds |
| §6.3 positions from casts and from damage taken | Tasks 1, 5, 6 |
| §7.3 budget: reserve, 429 waits | Task 5 (deviation 5) |
| §7.4 resumption: replace, never add; skip what is on disk | Tasks 4, 5, 6 (deviation 4) |
| §9.1 unit, offline integration on sanctioned names, e2e on the canonical report | Tasks 2 to 7 |
| §9.3 boundary tests, except "no reference name reaches a page" | Task 2. That test comes with the first page, in slice 2. |
