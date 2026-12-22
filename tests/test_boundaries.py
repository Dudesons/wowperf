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
        "wowperf.adapters", "wowperf.lab", "wowperf.cli", "httpx", "jinja2", "typer", "duckdb",
    )

    assert violations(SOURCE / "domain", banned) == []


def test_only_the_lab_and_the_composition_root_import_the_lab() -> None:
    assert violations(SOURCE, ("wowperf.lab",), exempt=(SOURCE / "lab", SOURCE / "cli.py")) == []


def test_duckdb_is_imported_under_the_lab_only() -> None:
    assert violations(SOURCE, ("duckdb",), exempt=(SOURCE / "lab",)) == []


def mechanic_folders(mechanics: Path) -> list[Path]:
    """Each mechanic's package under `mechanics`; none at all is refused, as `violations` does."""
    folders = sorted(path.parent for path in mechanics.glob("*/__init__.py"))
    if not folders:
        raise ValueError(f"{mechanics} holds no mechanic, so a check over it would pass on nothing")
    return folders


def mechanic_crossings(lab: Path, package: str) -> list[str]:
    """Every import of a mechanic's folder from outside it, but for the list's own."""
    mechanics = lab / "mechanics"
    found: list[str] = []
    for folder in mechanic_folders(mechanics):
        banned = (f"{package}.mechanics.{folder.name}",)
        found += violations(lab, banned, exempt=(folder, mechanics / "__init__.py"))
    return found


def test_only_the_list_of_mechanics_imports_a_mechanic_s_folder() -> None:
    """The base knows no mechanic by name, and no mechanic knows another (design
    `2026-12-22-lab-any-boss-design.md` section 5)."""
    assert mechanic_crossings(SOURCE / "lab", "wowperf.lab") == []


def test_a_mechanic_imported_by_the_base_or_by_another_is_named(tmp_path: Path) -> None:
    lab = tmp_path / "lab"
    write(lab / "mechanics" / "__init__.py", "from x.lab.mechanics.one import ONE\n")
    write(lab / "mechanics" / "one" / "__init__.py", "from x.lab.mechanics.one import rules\n")
    write(lab / "mechanics" / "two" / "__init__.py", "import x.lab.mechanics.one.rules\n")
    write(lab / "judge.py", "from x.lab.mechanics import two\n")

    assert mechanic_crossings(lab, "x.lab") == [
        "mechanics/two/__init__.py -> x.lab.mechanics.one.rules",
        "judge.py -> x.lab.mechanics.two",
    ]


def test_a_lab_with_no_mechanic_is_refused_rather_than_found_clean(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no mechanic"):
        mechanic_folders(tmp_path)
