# ABOUTME: The pull that just ended, for the page of a followed night: its row, deaths and plan.
# ABOUTME: Pure: it gathers what the page already says of that pull, and judges nothing.

from wowperf.domain.base import Frozen
from wowperf.lab.cards import Card, DeathsView
from wowperf.lab.night_model import NightPage, PullRow
from wowperf.lab.plan_model import PullPlan


class LastPull(Frozen):
    """The last pull the page counts, and the card of each of its counted deaths, in order.
    `plan` is what became of the plan of raid cooldowns on it, None where none is in force."""

    pull: PullRow
    cards: tuple[Card, ...]
    plan: PullPlan | None = None


def last_pull(
    page: NightPage, deaths: DeathsView | None, plan: PullPlan | None = None
) -> LastPull:
    """The last pull of `page`, which holds at least one. `deaths` is the page's second view,
    None where nobody died, and `plan` the plan of raid cooldowns on that pull."""
    pull = page.pulls[-1]
    cards = () if deaths is None else tuple(
        card for each in deaths.pulls if each.attempt == pull.attempt for card in each.cards
    )
    return LastPull(pull=pull, cards=cards, plan=plan)
