# ABOUTME: The common base's folder as the core's pages reach it, and what they cannot reach.
# ABOUTME: The lab's templates stay out of the core's loader; the lab's tests hold its own side.

from pathlib import Path

import pytest
from jinja2 import TemplateNotFound

from wowperf.adapters.render.html import BASE_DIR, TEMPLATE_DIR, _environment


def test_the_common_base_is_a_folder_of_the_core_s_templates_holding_two_files() -> None:
    assert BASE_DIR.parent == TEMPLATE_DIR
    assert {path.name for path in BASE_DIR.iterdir()} == {"base.css", "tips.js"}
    for name in ("base/base.css", "base/tips.js"):
        assert _environment().get_template(name)


def test_the_core_s_environment_is_made_once() -> None:
    """An environment keeps the templates it compiled: one made afresh for each page would
    compile them all again, which costs far more than drawing the page."""
    assert _environment() is _environment()


@pytest.mark.parametrize("name", ["theme.css", "kit.html.j2", "deaths.css", "eggs/style.css"])
def test_a_page_of_the_core_can_name_nothing_of_the_lab(name: str) -> None:
    with pytest.raises(TemplateNotFound):
        _environment().get_template(name)


def test_every_template_the_core_can_list_is_in_its_own_folder() -> None:
    """Read from what the loader lists, so that a way out of the folder under any name
    shows."""
    core = _environment()
    assert core.loader is not None
    names = core.list_templates(extensions=["css", "js", "j2"])

    assert names
    for name in names:
        source = Path(str(core.loader.get_source(core, name)[1])).resolve()
        assert source.is_relative_to(TEMPLATE_DIR.resolve()), name
