# ABOUTME: The lab's page environment: Jinja over the lab's own and each mechanic's templates.
# ABOUTME: Escaping on; one theme, one tooltip script, and the kit's French macros.

import re
from functools import cache
from pathlib import Path
from typing import Any

from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, StrictUndefined

from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
from wowperf.adapters.render.html import BASE_DIR
from wowperf.adapters.render.icons import CDN_BASE
from wowperf.lab import mechanics
from wowperf.lab.boss_life_model import LIFE_RULES, BossLifeView
from wowperf.lab.boss_model import BossPage
from wowperf.lab.cards import CARD_RULES, DeathsView
from wowperf.lab.contacts_model import CONTACT_RULES
from wowperf.lab.cooldowns_model import COOLDOWN_RULES, NO_COOLDOWNS, CooldownsView
from wowperf.lab.death_classes import CLASS_RULES
from wowperf.lab.figures import is_zero
from wowperf.lab.last_pull import LastPull
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.named import cut_at
from wowperf.lab.night_model import NightPage
from wowperf.lab.opening_model import Opening
from wowperf.lab.peaks_model import NO_PEAKS, PEAK_RULES, PeaksView
from wowperf.lab.plan_model import PLAN_RULES
from wowperf.lab.player_model import PlayerPage
from wowperf.lab.player_moves import PlayerOpening
from wowperf.lab.prepared_model import PreparedPage
from wowperf.lab.prepull_model import NO_PREPULL, PREPULL_RULES, PrepullView
from wowperf.lab.reductions import REDUCTION_RULES
from wowperf.lab.strat_model import STRAT_RULES, StratPage
from wowperf.lab.timeline_model import TIMELINE_RULES
from wowperf.lab.timeline_view import TimelineView

PAGES_DIR = Path(__file__).parent

DRAWN_ICON = re.compile(r'<i class="ic i-([a-z0-9_-]+)"></i>')
"""An icon as the kit's `icon` draws it. No text of a page can look like one: it is escaped."""


def icon_name(address: str) -> str:
    """The name of the icon at an address `CdnIcons` gave: its file's, without the extension."""
    return address.removeprefix(CDN_BASE).removesuffix(".jpg")


def with_icon_rules(html: str) -> str:
    """The page with, at the end of its style, the address of each icon it draws, once.

    A page draws some icons hundreds of times, so each use is a class named after the icon. The
    icons are read from the page as drawn, which alone knows them all: its sections come from
    many models, and a list kept beside them could miss one or name one that no section draws.
    """
    rules = "".join(
        f".i-{name}{{background-image:url({CDN_BASE}{name}.jpg)}}\n"
        for name in sorted(set(DRAWN_ICON.findall(html)))
    )
    return html.replace("</style>", f"{rules}</style>", 1)


def environment() -> Environment:
    """The environment for the mechanics plugged in now, made once for each list of them."""
    return _environment(mechanics.MECHANICS)


@cache
def _environment(plugged: tuple[Mechanic[Any, Any], ...]) -> Environment:
    """Autoescaping on, as in the core: names and ability names come from an external API.

    Undefined is strict, so that a template naming a field the view model does not
    have fails the render rather than printing nothing.

    The lab's own templates are beside this file; each mechanic's are in its own folder and
    named after it, `eggs/night_section.html.j2`. The common base's two files are in the
    core's folder, named `base/base.css` and `base/tips.js`, for a page of either stack to
    include: the one folder of the core a page of the lab can name.
    """
    own = {
        mechanic.name: FileSystemLoader(mechanic.pages) for mechanic in plugged
    }
    shared = {"base": FileSystemLoader(BASE_DIR)}
    made = Environment(
        loader=ChoiceLoader(
            [FileSystemLoader(PAGES_DIR), PrefixLoader(own), PrefixLoader(shared)]
        ),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        undefined=StrictUndefined,
    )
    # Every page carries every mechanic's style: a page's theme does not depend on its boss.
    made.globals["mechanics"] = plugged
    made.globals["class_rules"] = CLASS_RULES
    made.globals["contact_rules"] = CONTACT_RULES
    made.globals["reduction_rules"] = REDUCTION_RULES
    made.globals["card_rules"] = CARD_RULES
    made.globals["life_rules"] = LIFE_RULES
    made.globals["peak_rules"] = PEAK_RULES
    made.globals["cooldown_rules"] = COOLDOWN_RULES
    made.globals["plan_rules"] = PLAN_RULES
    made.globals["prepull_rules"] = PREPULL_RULES
    made.globals["strat_rules"] = STRAT_RULES
    made.globals["timeline_rules"] = TIMELINE_RULES
    # The season's own length, in seconds as a page prints it: the method lines name the
    # base cooldown from which a raid boss gives a cooldown back, and none of them types it.
    made.globals["given_back_seconds"] = f"{load_raid_cooldowns_given_back():g}"
    made.tests["zero"] = is_zero
    made.filters["icon_name"] = icon_name
    made.filters["cut_at"] = cut_at
    return made


def render_night_page(
    page: NightPage, opening: Opening, deaths: DeathsView | None, life: BossLifeView,
    last: LastPull | None = None, peaks: PeaksView = NO_PEAKS,
    cooldowns: CooldownsView = NO_COOLDOWNS, timeline: TimelineView | None = None,
    prepull: PrepullView = NO_PREPULL,
) -> str:
    """One self-contained page: one inline script that only shows, hides and places what is on
    it. `deaths` is its second view, None on a night with no death to show, and `life` its
    section on the boss's life. `last` is the pull that just ended, None unless the night is
    being followed: the page then opens on it, and its script also reads the page again.
    `peaks` is its section on who was ready, drawn where the night has a peak, and `cooldowns` the
    one on the raid's cooldowns, drawn where one was pressed or a plan asks for one. `timeline` is
    the last view, None on a night being followed or with no pull to draw. `prepull` is its section
    on who started a pull with a potion on."""
    return with_icon_rules(environment().get_template("night.html.j2").render(
        page=page, opening=opening, deaths=deaths, life=life, last=last, peaks=peaks,
        cooldowns=cooldowns, timeline=timeline, prepull=prepull,
    ))


def render_boss_page(page: BossPage) -> str:
    """One self-contained page, by the same rules as the night page."""
    return with_icon_rules(environment().get_template("boss.html.j2").render(page=page))


def render_prepared_page(page: PreparedPage) -> str:
    """The page of a boss we never pulled, by the same rules as the night page."""
    return with_icon_rules(environment().get_template("prepared.html.j2").render(page=page))


def render_strat_page(page: StratPage) -> str:
    """The page of a night against the raid's strategy, by the same rules as the night page."""
    return with_icon_rules(environment().get_template("strat.html.j2").render(page=page))


def render_player_page(page: PlayerPage, opening: PlayerOpening) -> str:
    """One self-contained page, by the same rules as the night page. `opening` is what it opens
    on: the raider's note where there is one, and the measures that are judged."""
    return with_icon_rules(
        environment().get_template("player.html.j2").render(page=page, opening=opening)
    )
