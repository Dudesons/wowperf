# ABOUTME: Renders the page of one character's keys: Jinja over this folder and the common base.
# ABOUTME: Escaping on, one tooltip script, and nothing loaded but the icons.

from functools import cache
from pathlib import Path

from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, StrictUndefined

from wowperf.adapters.render.html import BASE_DIR
from wowperf.adapters.render.icons import icon_name, with_icon_rules
from wowperf.domain.chance import DEALS
from wowperf.domain.comparison.sample import MIN_SAMPLE_FOR_AGGREGATE
from wowperf.keys.followed import CHANCE_PERCENT, JUDGED_KEYS, NoteOpening
from wowperf.keys.page_model import LEAST_KEYS, KeysPage

PAGES_DIR = Path(__file__).parent


@cache
def environment() -> Environment:
    """The common base is the one folder of the core a template here can name, as `base/…`."""
    made = Environment(
        loader=ChoiceLoader(
            [FileSystemLoader(PAGES_DIR), PrefixLoader({"base": FileSystemLoader(BASE_DIR)})]
        ),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        undefined=StrictUndefined,
    )
    made.filters["icon_name"] = icon_name
    made.globals["least_keys"] = LEAST_KEYS
    made.globals["deals"] = f"{DEALS:,}".replace(",", "\u202f")
    made.globals["judged_keys"] = JUDGED_KEYS
    made.globals["chance_percent"] = CHANCE_PERCENT
    made.globals["least_players"] = MIN_SAMPLE_FOR_AGGREGATE
    return made


def render_keys_page(page: KeysPage, opening: NoteOpening | None = None) -> str:
    """One self-contained page: one inline script, which only shows and places its tooltips. It
    opens on its note where there is one."""
    return with_icon_rules(
        environment().get_template("keys.html.j2").render(page=page, opening=opening)
    )
