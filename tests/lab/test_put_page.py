# ABOUTME: Behaviour tests for moving a page into place while a browser may be reading it.
# ABOUTME: The page is whole or the one before, and a refusal of Windows is tried again.

import sys
from pathlib import Path

import pytest

from wowperf.lab.night import MOVES, put_page


def test_a_page_is_put_at_its_address_and_leaves_nothing_beside_it(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text("before", encoding="utf-8")

    put_page(page, "la soirée")

    assert page.read_text(encoding="utf-8") == "la soirée"
    assert list(tmp_path.iterdir()) == [page]


def test_a_page_being_read_is_moved_into_place_once_it_is_let_go(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text("before", encoding="utf-8")
    waits: list[float] = []

    with page.open(encoding="utf-8") as reader:

        def let_go(seconds: float) -> None:
            waits.append(seconds)
            reader.close()

        put_page(page, "after", let_go)

    assert page.read_text(encoding="utf-8") == "after"
    # Only Windows refuses to move a file over one that is open.
    assert len(waits) == (1 if sys.platform == "win32" else 0)


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows refuses the move")
def test_a_page_that_is_never_let_go_is_an_error_and_stays_as_it_was(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text("before", encoding="utf-8")
    waits: list[float] = []

    with page.open(encoding="utf-8"), pytest.raises(PermissionError):
        put_page(page, "after", waits.append)

    assert len(waits) == MOVES - 1
    assert page.read_text(encoding="utf-8") == "before"
    assert list(tmp_path.iterdir()) == [page]
