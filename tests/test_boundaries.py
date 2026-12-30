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
    """`file -> module` for every banned import under `root`, outside the exempt paths.

    A root holding no Python file is refused: a check over a tree that has moved
    would otherwise read nothing and pass.
    """
    paths = sorted(root.rglob("*.py"))
    if not paths:
        raise ValueError(f"{root} holds no Python file, so a check over it would pass on nothing")
    found = []
    for path in paths:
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


def test_a_root_with_no_python_file_is_refused_rather_than_found_clean(tmp_path: Path) -> None:
    """A source tree moved away would leave the real-tree checks below reading
    nothing, and passing."""
    with pytest.raises(ValueError, match="no Python file"):
        violations(tmp_path / "moved", ("httpx",))


def test_the_domain_imports_nothing_that_touches_the_outside() -> None:
    banned = (
        "wowperf.adapters", "wowperf.lab", "wowperf.keys", "wowperf.storage",
        "wowperf.cli", "httpx", "jinja2", "typer", "duckdb",
    )

    assert violations(SOURCE / "domain", banned) == []


def test_only_the_lab_and_the_composition_root_import_the_lab() -> None:
    assert violations(SOURCE, ("wowperf.lab",), exempt=(SOURCE / "lab", SOURCE / "cli.py")) == []


def test_only_the_keys_and_the_composition_root_import_the_keys() -> None:
    """The lab is not exempt: neither component imports the other."""
    assert violations(SOURCE, ("wowperf.keys",), exempt=(SOURCE / "keys", SOURCE / "cli.py")) == []


def test_duckdb_is_imported_by_the_components_that_keep_a_base_only() -> None:
    kept = (SOURCE / "lab", SOURCE / "keys", SOURCE / "storage")

    assert violations(SOURCE, ("duckdb",), exempt=kept) == []


def test_only_a_component_that_keeps_a_base_and_the_composition_root_import_the_storage() -> None:
    exempt = (SOURCE / "storage", SOURCE / "lab", SOURCE / "keys", SOURCE / "cli.py")

    assert violations(SOURCE, ("wowperf.storage",), exempt=exempt) == []


def test_the_storage_knows_none_of_the_components_it_serves() -> None:
    assert violations(SOURCE / "storage", ("wowperf.lab", "wowperf.keys", "wowperf.cli")) == []


def test_the_bucket_s_client_is_imported_by_one_module() -> None:
    assert violations(SOURCE, ("obstore",), exempt=(SOURCE / "lab" / "bucket.py",)) == []


def mechanic_folders(mechanics: Path) -> list[Path]:
    """Each mechanic's package under `mechanics`; none at all is refused, as `violations` does."""
    folders = sorted(path.parent for path in mechanics.glob("*/__init__.py"))
    if not folders:
        raise ValueError(f"{mechanics} holds no mechanic, so a check over it would pass on nothing")
    return folders


def mechanic_crossings(source: Path, package: str) -> list[str]:
    """`file -> module` for every import, anywhere under `source`, of something under the
    lab's mechanics that the file may not take.

    Any file may take what names no mechanic: `base`, the list and `named`. The list's own
    module may also import every mechanic, and a mechanic's folder may import itself.
    """
    mechanics = source / "lab" / "mechanics"
    folders = mechanic_folders(mechanics)
    prefix = f"{package}.lab.mechanics."
    shared = tuple(f"{prefix}{name}" for name in ("base", "MECHANICS", "named"))
    found = []
    for path in sorted(source.rglob("*.py")):
        if path == mechanics / "__init__.py":
            continue
        own = tuple(f"{prefix}{folder.name}" for folder in folders if folder in path.parents)
        for name in sorted(imported_modules(path)):
            if name.startswith(prefix) and not any(
                name == taken or name.startswith(f"{taken}.") for taken in (*shared, *own)
            ):
                found.append(f"{path.relative_to(source).as_posix()} -> {name}")
    return found


def test_only_the_list_of_mechanics_imports_a_mechanic_s_folder() -> None:
    """The base knows no mechanic by name, and no mechanic knows another (design
    `2026-12-22-lab-any-boss-design.md` section 5)."""
    assert mechanic_crossings(SOURCE, "wowperf") == []


def test_a_mechanic_imported_by_the_base_or_by_another_is_named(tmp_path: Path) -> None:
    source = tmp_path / "x"
    mechanics = source / "lab" / "mechanics"
    write(mechanics / "__init__.py", "from x.lab.mechanics.one import ONE\n")
    write(mechanics / "one" / "__init__.py", "from x.lab.mechanics.one import rules\n")
    write(mechanics / "two" / "__init__.py", "import x.lab.mechanics.one.rules\n")
    write(source / "lab" / "judge.py", "from x.lab.mechanics import two\n")
    write(source / "lab" / "night.py", "from x.lab.mechanics import ONE\n")
    write(source / "cli.py", "from x.lab.mechanics.one import rules\n")

    assert mechanic_crossings(source, "x") == [
        "cli.py -> x.lab.mechanics.one",
        "cli.py -> x.lab.mechanics.one.rules",
        "lab/judge.py -> x.lab.mechanics.two",
        "lab/mechanics/two/__init__.py -> x.lab.mechanics.one.rules",
        "lab/night.py -> x.lab.mechanics.ONE",
    ]


def test_the_list_the_lookup_and_the_base_class_are_anyone_s_to_import(tmp_path: Path) -> None:
    source = tmp_path / "x"
    mechanics = source / "lab" / "mechanics"
    taken = (
        "from x.lab import mechanics\n"
        "from x.lab.mechanics import MECHANICS, named\n"
        "from x.lab.mechanics.base import Mechanic\n"
    )
    write(mechanics / "__init__.py", "")
    write(mechanics / "base.py", "")
    write(mechanics / "one" / "__init__.py", taken)
    write(source / "cli.py", taken)

    assert mechanic_crossings(source, "x") == []


def test_a_lab_with_no_mechanic_is_refused_rather_than_found_clean(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no mechanic"):
        mechanic_folders(tmp_path)
