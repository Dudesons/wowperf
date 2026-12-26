# ABOUTME: The plan of raid cooldowns as the night page draws it: its cards, « gardé », its method.
# ABOUTME: In force, the next one, both, on a followed night, and what a page without one says.

import re
from html import unescape
from typing import Any

import pytest

from tests.lab.cooldown_nights import PHASES
from tests.lab.openings import FIRST, LIVE, night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.plan_nights import (
    BEFORE,
    FOLLOWING,
    IN_FORCE,
    held_to,
    planned_cooldowns,
)
from tests.lab.test_cooldowns_page import method, rows, said, section
from tests.lab.test_night_page import ENGLISH, rich_rows, tip_text, visible_text
from wowperf.lab.cooldown_moments import LEAST_PULLS
from wowperf.lab.cooldown_plan import Plan
from wowperf.lab.cooldowns_model import build_cooldowns
from wowperf.lab.measures import PullKey
from wowperf.lab.nights import Night
from wowperf.lab.notes import NoteStatus
from wowperf.lab.pages.render import PAGES_DIR
from wowperf.lab.plan_lines import (
    CLOSE_MS,
    NO_PLAN,
    ON_TIME_MS,
    RARE_PERCENT,
    Answer,
    NightPlan,
    Outcome,
)
from wowperf.lab.plan_model import build_pull_plan
from wowperf.lab.raid_words import Words

BOTH = held_to().model_copy(update={"following": FOLLOWING})
EVERY_PLAN = (held_to(), NightPlan(following=FOLLOWING), BOTH, NO_PLAN)
NO_KILL: dict[str, Any] = {"kills": 0, "moments": (), "later": 0}
NO_PRESS: dict[str, Any] = {"pressed": {}}
"""A night with no kill beside it, whose page has no moment, and one where nobody pressed a raid
cooldown."""


def page(
    planned: NightPlan, before: Night | None = BEFORE, *, is_over: bool = True, pull: int = 2,
    **changes: Any,
) -> str:
    night = planned_cooldowns(**changes)
    on_plan = None if planned.in_force is None else build_pull_plan(
        planned.in_force, Words(night, PHASES), ("n1", pull)
    )
    return night_html(
        rich_rows(), FIRST if is_over else LIVE,
        cooldowns=build_cooldowns(night, PHASES, planned, before, is_over=is_over),
        plan=on_plan,
    )


def card(html: str, name: str) -> str:
    """The text of one card of the section, up to the next."""
    return said(section(html).split(f'id="{name}">')[1].split('<div class="card')[0])


def assert_every_tooltip_opens(html: str) -> None:
    targets = set(re.findall(r'data-tip="([^"]+)"', html))
    assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))


@pytest.mark.parametrize("is_over", [True, False], ids=["over", "followed"])
@pytest.mark.parametrize("planned", EVERY_PLAN, ids=["in force", "next", "both", "none"])
def test_the_page_keeps_its_rules_and_speaks_french(planned: NightPlan, is_over: bool) -> None:
    html = page(planned, is_over=is_over)

    assert_self_contained(html, followed=not is_over)
    assert ENGLISH.findall(visible_text(html)) == []
    assert_every_tooltip_opens(html)


def test_the_plan_opens_the_section_and_the_next_one_follows_it() -> None:
    def cards(planned: NightPlan) -> list[str]:
        return re.findall(r'<div class="card[^"]*" id="([^"]+)"', section(page(planned)))

    drawn = ["raid-lignes", "raid-moments", "raid-joueurs"]
    assert cards(BOTH) == ["raid-plan", "raid-plan-suivant", *drawn]
    assert cards(held_to()) == ["raid-plan", *drawn]
    assert cards(EVERY_PLAN[1]) == ["raid-plan-suivant", *drawn]
    assert cards(NO_PLAN) == drawn


def test_each_line_says_when_what_who_and_what_became_of_it() -> None:
    """A name with deaths to read is a link and its server is not: the text read here parts them."""
    found = rows(page(held_to()), "raid-plan")

    assert found == [
        ["P1, 0:10", "Long Hymn", "Emberkin -Hyjal", "4 sur 5", "plus tard 1× (5,1 s)", "1 sur 2"],
        [
            "P1, 0:20 rarement à l'heure", "Grand Dome", "Bríala", "0 sur 6",
            "plus tard 2× (11,0 s, médiane) prêt, pas posé 2× en recharge 1× mort 1× absent 1×",
            "1 sur 2",
        ],
        [
            "P1, 0:35", "Long Hymn",
            "Emberkin deux joueurs portent ce nom : écrire Nom-Serveur", "—", "—", "—",
        ],
        [
            "P2, 1:37 0:02 après son ouverture", "Long Hymn", "Emberkin-Ysondre", "0 sur 2",
            "pas posé de la soirée 2×", "—",
        ],
        [
            "P2, 2:15 0:40 après son ouverture", "Grand Dome", "Emberkin -Hyjal", "2 sur 3",
            "plus tôt 1× (7,2 s) dans une autre spécialisation 1×", "0 sur 1",
        ],
        [
            "phase inconnue, 2e passage 0:05 après son ouverture", "Wings",
            "Кириллица aucun de nos pulls sur ce boss n'a ce joueur "
            "aucun pull du lab n'a vu la phase 3 à cette difficulté", "—", "—", "—",
        ],
        [
            "1:00 après son ouverture", "Grand Dome",
            "Bríala ce boss a des phases : dire laquelle", "—", "—", "—",
        ],
    ]


def test_the_plan_opens_on_its_share_and_says_how_it_was_read() -> None:
    text = card(page(held_to()), "raid-plan")

    assert text.startswith(
        "Le plan, ligne par ligne dérivé 6 cooldowns sur 16 à l'heure, soit 37,5 %. À l'heure : à "
        f"{ON_TIME_MS // 1000} s près. Un pull compte pour une ligne s'il était encore dans la "
        "phase à ce moment-là, s'il a duré assez pour qu'on voie le bouton partir, et si le "
        f"joueur était là. Le {BEFORE.label} est lu avec ce plan-ci, qu'il n'avait pas. "
        f"« Rarement à l'heure » : au moins {LEAST_PULLS} pulls comptés, et moins de "
        f"{RARE_PERCENT} % à l'heure."
    )
    assert "Le plan ne met rien à ce moment que les kills couvrent : P2, 1:45 à 1:55." in text


def test_a_night_before_held_to_the_same_plan_is_set_beside_this_one() -> None:
    text = card(page(held_to(IN_FORCE, "n0")), "raid-plan")

    assert f"soit 37,5 %, contre 40,0 % le {BEFORE.label} avec le même plan." in text
    assert "qu'il n'avait pas" not in text


def test_a_first_night_has_no_column_for_the_one_before() -> None:
    html = page(held_to(), None)

    assert [len(row) for row in rows(html, "raid-plan")] == [5] * 7
    assert "qu'il n'avait pas" not in card(html, "raid-plan")


def test_a_followed_night_has_no_mark_and_does_not_explain_one() -> None:
    html = page(held_to(), is_over=False)

    assert "arement à l'heure" not in section(html)
    assert "pk-ready" not in section(html)


def test_a_line_that_rarely_goes_is_on_red_where_its_button_was_ready() -> None:
    html = section(page(held_to())).split('id="raid-plan"')[1].split("</table>")[0]

    red = re.findall(r'<span class="pk pk-ready[^"]*">(.*?)</span>', html)
    assert [said(each) for each in red] == ["rarement à l'heure", "prêt, pas posé 2×"]


def test_one_cooldown_on_time_is_said_in_the_singular() -> None:
    one = IN_FORCE.model_copy(update={
        "given": {("n1", 1): {1: IN_FORCE.given["n1", 1][1], 2: IN_FORCE.given["n1", 3][2]}}
    })

    assert "1 cooldown de raid sur 2 à l'heure, soit 50,0 %." in card(
        page(held_to(one)), "raid-plan"
    )


@pytest.mark.parametrize(
    "answers", [{}, {("n1", 2): {2: Answer(Outcome.ABSENT)}}], ids=["no time for it", "absent"]
)
def test_a_plan_no_pull_counts_for_says_so(answers: dict[PullKey, dict[int, Answer]]) -> None:
    """Lost too soon, or without the player: neither is said to be the other."""
    html = page(held_to(IN_FORCE.model_copy(update={"given": answers})), is_over=False)

    assert "Aucun pull ne compte pour une ligne du plan." in card(html, "raid-plan")
    assert said(html.split('id="dernier-plan">')[1]).startswith(
        "Au plan dérivé Ce pull ne compte pour aucune ligne du plan."
    )


def test_a_plan_with_no_line_says_so_and_still_names_the_moments() -> None:
    empty = IN_FORCE.model_copy(update={
        "plan": Plan(night="n0", status=NoteStatus.VALIDATED), "given": {}, "doubts": {},
        "unpressed": frozenset(),
    })

    text = card(page(held_to(empty)), "raid-plan")

    assert "Ce plan n'a pas encore de ligne." in text
    assert "Aucun pull ne compte" not in text
    assert (
        "Le plan ne met rien à ces moments que les kills couvrent : P1, 0:05 à 0:25 ; P2, 1:45 à "
        "1:55."
    ) in text


def test_the_next_plan_is_a_proposal_until_validated_and_marks_nothing() -> None:
    html = page(NightPlan(following=FOLLOWING))
    text = card(html, "raid-plan-suivant")

    assert text.startswith(
        "Plan de la prochaine soirée dérivé Proposition, à valider Lu sur les pulls de cette "
        "soirée, à qui ce plan-là n'était pas demandé : le bouton était-il libre"
    )
    assert "soit" not in text and "arement" not in text
    assert "Les moments que les kills couvrent et que nous atteignons ont tous une ligne" in text
    assert rows(html, "raid-plan-suivant") == [
        ["P1, 0:10", "Grand Dome", "Bríala", "0 sur 6", "prêt, pas posé 6×"],
        ["P2, 1:50 0:15 après son ouverture", "Grand Dome", "Bríala", "1 sur 2",
         "prêt, pas posé 1×"],
    ]
    agreed = FOLLOWING.model_copy(update={
        "plan": FOLLOWING.plan.model_copy(update={"status": NoteStatus.VALIDATED})
    })
    assert "Proposition" not in card(page(NightPlan(following=agreed)), "raid-plan-suivant")


def test_a_button_the_plan_wants_later_is_kept_and_never_on_red() -> None:
    html = page(held_to())
    kept = [cell for row in rows(html, "raid-joueurs") for cell in row if "gardé" in cell]

    # The hymn of one Emberkin is asked for at 1:37, the dome of the other at 2:15.
    assert kept == [
        "gardé 8× pour 1:37", "gardé 8× pour 2:15", "gardé 3× pour 2:15 en recharge 2× mort 1×",
    ]
    table = section(html).split('id="raid-joueurs"')[1]
    red = [said(each) for each in re.findall(r'<span class="pk pk-ready">(.*?)</span>', table)]
    assert red == ["prêt 5×", "prêt 3×"]
    assert "Gardé : prêt, et le plan le prévoit plus tard" in said(table)
    without = section(page(NO_PLAN))
    assert "ardé" not in without
    assert "prêt 8×" in said(without.split('id="raid-joueurs"')[1])


def test_the_last_pull_says_which_lines_it_missed() -> None:
    html = page(held_to(), is_over=False)
    block = html.split('id="dernier-pull"')[1].split("</section>")[0]
    text = said(block.split('id="dernier-plan">')[1])

    assert text.startswith("Au plan dérivé 2 cooldowns sur 4 à l'heure. Les autres déduit :")
    assert [said(each) for each in re.findall(r"<li>(.*?)</li>", block, re.S)] == [
        "Grand Dome, Bríala, prévu à 0:20 : plus tard de 13,0 s",
        "Long Hymn, Emberkin-Ysondre, prévu à 1:42 : pas posé de la soirée",
    ]


def test_a_last_pull_with_all_or_nothing_of_the_plan_lists_nothing() -> None:
    def text(pull: int, **changes: object) -> str:
        reading = IN_FORCE.model_copy(update=changes)
        html = page(held_to(reading), is_over=False, pull=pull)
        return unescape(said(html.split('id="dernier-plan">')[1].split("</section>")[0]))

    assert text(9) == "Au plan dérivé Ce pull ne compte pour aucune ligne du plan."
    first = {("n1", 1): {1: IN_FORCE.given["n1", 1][1]}}
    assert text(1, given=first) == "Au plan dérivé 1 cooldown de raid sur 1 à l'heure."
    one = {("n1", 3): {2: IN_FORCE.given["n1", 3][2]}}
    assert "0 cooldown de raid sur 1 à l'heure. L'autre déduit :" in text(3, given=one)


def test_a_followed_night_without_a_plan_has_no_such_card() -> None:
    assert 'id="dernier-plan"' not in page(NO_PLAN, is_over=False)
    assert 'id="dernier-plan"' not in page(NightPlan(following=FOLLOWING), is_over=False)
    assert 'id="dernier-plan"' not in page(held_to())


def test_the_method_gives_the_rules_where_there_is_a_plan() -> None:
    text = method(page(held_to()))

    for rule in (
        f"qu'il a été perdu plus de {ON_TIME_MS // 1000} s après",
        f"À l'heure : à {ON_TIME_MS // 1000} s près.",
        f"Plus tôt ou plus tard : à {CLOSE_MS // 1000} s près",
        "Gardé. Un bouton prêt à un moment est gardé quand",
    ):
        assert rule in text, rule
    following = method(page(NightPlan(following=FOLLOWING)))
    assert "Plan de cooldowns." in following and "Gardé." not in following
    assert "Plan de cooldowns." not in method(page(NO_PLAN))


@pytest.mark.parametrize("changes", [NO_KILL, NO_PRESS], ids=["no kill", "no press"])
def test_a_page_without_the_table_of_buttons_defines_their_states_itself(
    changes: dict[str, Any]
) -> None:
    html = page(BOTH, **changes)
    text = method(html)

    assert_every_tooltip_opens(html)
    assert 'id="raid-joueurs"' not in html
    assert "Nos cooldowns, un par un" not in text and "n'est pas dans le tableau" not in text
    assert "au moment prévu : mort, si le joueur l'était et n'a rien lancé depuis ; prêt" in text
    drawn = method(page(BOTH))
    assert "au moment prévu : mort, prêt ou en recharge, lus comme dans « Nos cooldowns" in drawn
    assert drawn.count("si le joueur l'était et n'a rien lancé depuis") == 1


def test_a_button_nobody_pressed_has_its_tooltip() -> None:
    html = page(held_to())

    assert "Un talent pas pris se lit pareil" in visible_text(tip_text(html, "tip-h-plan-never"))
    assert "tip-h-plan-never" not in page(NightPlan(following=FOLLOWING))


def test_no_threshold_of_the_plan_is_written_out_in_its_template() -> None:
    """Every figure of the rules comes from the code, a list's column span and P1 apart."""
    template = (PAGES_DIR / "plan.html.j2").read_text(encoding="utf-8")
    prose = re.sub(r"\{%.*?%\}|\{\{.*?\}\}|\{#.*?#\}|<[^>]*>", "", template, flags=re.S)

    assert re.findall(r"\d", prose) == []
