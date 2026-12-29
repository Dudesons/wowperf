# ABOUTME: Shared pytest configuration: the golden-file update flag, and one part of the suite.
# ABOUTME: Regenerating a golden file is a deliberate act, so it needs a deliberate flag.

import pytest

from tests.parts import part


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--golden-update",
        action="store_true",
        default=False,
        help="Rewrite golden files from the current output. Read the diff first.",
    )
    parser.addoption(
        "--part",
        default="1/1",
        help="Run one part of the suite alone, such as 2/3 for the second of three.",
    )


def pytest_configure(config: pytest.Config) -> None:
    try:
        part(config.getoption("--part"))
    except ValueError as error:
        raise pytest.UsageError(f"--part: {error}") from error


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    asked = part(config.getoption("--part"))
    left = [item for item in items if not asked.holds(item.nodeid)]
    if left:
        config.hook.pytest_deselected(items=left)
        items[:] = [item for item in items if asked.holds(item.nodeid)]
