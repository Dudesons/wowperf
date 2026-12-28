# ABOUTME: The raid cooldowns' section of the night page as drawn: its sentence, lines and tables.
# ABOUTME: What it says beside kills, with no mark, with no kill, and where nobody pressed one.

import re

import pytest

from tests.lab.contact_nights import rich_contacts
from tests.lab.cooldown_nights import (
    BARE,
    CHARTS,
    PHASES,
    cooldowns_of,
    covered_cooldowns,
    lone_cooldowns,
    rich_cooldowns,
    silent_cooldowns,
)
from tests.lab.openings import FIRST, LIVE, night_html
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.peak_nights import LISTED, rich_peaks
from tests.lab.test_night_page import ENGLISH, rich_rows, tip_text, visible_text
from tests.lab.test_peaks_model import ATTEMPTS, WORDS
from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.cooldown_moments import (
    ANSWERED_PERCENT,
    BAR_MS,
    BAR_PULLS,
    BARE_PERCENT,
    JOIN_MS,
    LEAST_PULLS,
    MOST_PERCENT,
    NEAR_MS,
    Moment,
    Stage,
)
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.cooldowns_model import NAMED, build_cooldowns
from wowperf.lab.pages.render import PAGES_DIR
from wowperf.lab.peaks_model import build_peaks

EVERY_NIGHT = (rich_cooldowns(), covered_cooldowns(), lone_cooldowns(), silent_cooldowns())


GIVEN_BACK = f"{load_raid_cooldowns_given_back():g}"
"""The season's length as a page prints it: no page types the figure."""


def page(night: NightCooldowns, *, is_over: bool = True) -> str:
    return night_html(
        rich_rows(), FIRST if is_over else LIVE, contacts=build_contacts(rich_contacts()),
        peaks=build_peaks(rich_peaks(), ATTEMPTS, LISTED, WORDS),
        cooldowns=build_cooldowns(night, PHASES, is_over=is_over),
    )


def said(html: str) -> str:
    text = " ".join(visible_text(html).split())
    return re.sub(r" ([,.])", r"\1", text)


def section(html: str) -> str:
    found = re.search(
        r'<section class="band alt" id="cooldowns-raid">(.*?)</section>', html, re.S
    )
    assert found is not None
    return found.group(1)


def rows(html: str, card: str) -> list[list[str]]:
    """The rows of one card's table, with the text of each cell."""
    table = section(html).split(f'id="{card}"')[1].split("</table>")[0]
    return [
        [said(cell) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        for row in table.split("<tbody>")[1].split("</tr>") if "<tr" in row
    ]


def method(html: str) -> str:
    return said(html.split('id="methode"')[1])


@pytest.mark.parametrize("is_over", [True, False], ids=["over", "followed"])
@pytest.mark.parametrize("night", EVERY_NIGHT, ids=["marked", "covered", "alone", "silent"])
def test_the_section_keeps_the_page_rules_and_speaks_french(
    night: NightCooldowns, is_over: bool
) -> None:
    html = page(night, is_over=is_over)

    assert_self_contained(html, followed=not is_over)
    assert ENGLISH.findall(visible_text(html)) == []
    assert_every_tooltip_is_named(html)


def test_the_section_follows_the_peaks() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page(rich_cooldowns()))

    assert ids[ids.index("pics") + 1] == "cooldowns-raid"


def test_it_opens_on_the_moment_left_barest() -> None:
    text = said(section(page(rich_cooldowns())))

    assert (
        "De 1:45 à 1:55, en P2 : à l'instant où nos pulls ont été perdus, 69 % des kills proches "
        "passés par la phase y avaient posé un cooldown de raid. Nous : 1 pull sur 6. dérivé"
    ) in text
    assert (
        f"« Peu couvert » : au moins {LEAST_PULLS} de nos pulls l'ont atteint, et la part qui le "
        f"couvre fait moins de {BARE_PERCENT} % de la leur."
    ) in text
    assert "Ce n'est pas forcément une faute" in text


def test_a_moment_s_phase_is_named_with_its_turn_and_left_out_where_there_is_none() -> None:
    again = BARE.model_copy(update={"moment": Moment(Stage(2, 2), 10_000, 20_000), "covered": 3})
    unphased = BARE.model_copy(update={"moment": Moment(Stage(None), 10_000, 20_000)})

    assert "De 1:45 à 1:55, en P2, 2e passage : à l'instant" in said(
        section(page(cooldowns_of(moments=(again,))))
    )
    text = said(section(page(cooldowns_of(moments=(unphased,)))))
    assert (
        "De 1:45 à 1:55 : à l'instant où nos pulls ont été perdus, 69 % des kills proches y "
        "avaient posé un cooldown de raid."
    ) in text
    assert "3 pulls sur 6" in said(section(page(cooldowns_of(moments=(again,)))))


def test_with_no_moment_marked_it_says_so_and_claims_no_more() -> None:
    html = page(covered_cooldowns())

    assert "Aucun de ces moments n'est marqué « peu couvert »." in said(section(html))
    assert "peu couvert par nous" not in said(section(html))
    assert "Sur fond rouge" not in said(section(html))


def test_while_a_night_is_followed_there_is_no_mark_and_the_page_says_why() -> None:
    html = page(rich_cooldowns(), is_over=False)
    text = said(section(html))

    assert "Pas de marque avant la fin de la soirée" in text
    assert "peu couvert" not in text.lower()
    assert 'pk-ready' not in section(html) and 'cdz bare' not in section(html)
    assert "Un moment est peu couvert quand" not in method(html)


def test_with_no_kill_it_shows_our_lines_and_says_what_is_missing() -> None:
    html = page(lone_cooldowns())
    text = said(section(html))

    assert "Aucun kill de référence : on ne sait pas quels moments ils couvrent." in text
    assert "Kills" not in text.replace("Aucun kill", "")
    assert 'id="raid-lignes"' in html
    assert 'id="raid-moments"' not in html and 'id="raid-joueurs"' not in html
    assert section(html).count('class="cdc lone"') == 2
    assert "Cooldowns de raid : les moments." not in method(html)
    assert "Cooldowns de raid : où en étaient les nôtres." not in method(html)


@pytest.mark.parametrize(
    ("later", "beside", "alone"),
    [
        (0, None, None),
        (
            1, "Les kills en ont un autre, qu'aucun de nos pulls n'a atteint cette soirée.",
            "Les kills en ont un, qu'aucun de nos pulls n'a atteint cette soirée.",
        ),
        (
            2, "Les kills en ont 2 autres, qu'aucun de nos pulls n'a atteints cette soirée.",
            "Les kills en ont 2, qu'aucun de nos pulls n'a atteints cette soirée.",
        ),
    ],
)
def test_the_moments_our_pulls_never_reached_are_counted(
    later: int, beside: str | None, alone: str | None
) -> None:
    reaching = said(section(page(cooldowns_of(later=later))))
    short = said(section(page(cooldowns_of(moments=(), later=later))))

    assert "Nos pulls n'ont atteint aucun moment que la plupart des kills proches" in short
    for text, words in ((reaching, beside), (short, alone)):
        assert (words in text) if words else ("Les kills en ont" not in text)


@pytest.mark.parametrize(
    "night", [rich_cooldowns(), lone_cooldowns()], ids=["kills", "none"]
)
def test_the_method_says_whose_clock_the_times_are_on(night: NightCooldowns) -> None:
    assert (
        "Cooldowns de raid : l'heure. Les heures affichées partent de l'ouverture médiane de la "
        "phase : celle des kills proches, ou la nôtre là où aucun kill n'y arrive. Un pull qui y "
        "entre plus tôt ou plus tard est décalé d'autant."
    ) in method(page(night))


@pytest.mark.parametrize("tip", ["tip-h-raid-spent", "tip-h-raid-favourites"])
def test_a_column_s_tooltip_says_how_close_a_press_is_in_a_moment(tip: str) -> None:
    text = said(tip_text(page(rich_cooldowns()), tip))

    assert f"dans le moment, à {NEAR_MS // 1000} s près" in text


def test_a_moment_s_zone_is_never_drawn_without_a_width() -> None:
    """A moment one second long is a zone of width zero, whose mark would not show."""
    sheet = (PAGES_DIR / "cooldowns.css").read_text(encoding="utf-8")

    assert re.search(r"\.cdz\{[^}]*min-width:2px", sheet)


def test_the_lines_draw_a_bar_a_side_with_what_was_pressed_in_its_tooltip() -> None:
    html = page(rich_cooldowns())

    assert section(html).count('<span class="cdb up"') == 2
    assert section(html).count('<span class="cdb down"') == 2
    assert said(tip_text(html, "tip-kills-0-1")) == (
        "Kills proches, 0:05 à 0:10 Cooldowns par pull : 3,0, sur 50 pulls encore dans la phase "
        "Wings : 100 fois Long Hymn : 50 fois"
    )
    assert said(tip_text(html, "tip-ours-0-0")).startswith("Nous, 15/12, 0:00 à 0:05")
    assert '<h4>P1</h4>' in section(html) and '<h4>P2</h4>' in section(html)


def unphased_cooldowns() -> NightCooldowns:
    """A boss that names no phase: one line and one moment, over the whole pull."""
    moment = BARE.model_copy(update={"moment": Moment(Stage(None), 10_000, 20_000)})
    chart = CHARTS[0].model_copy(update={"stage": Stage(None)})
    return cooldowns_of(moments=(moment,), charts=(chart,))


@pytest.mark.parametrize(
    ("night", "there", "not_there", "share"),
    [
        (
            rich_cooldowns(), "encore dans la phase", "encore en jeu",
            "Kills : la part, parmi ceux passés par la phase, qui pose",
        ),
        (
            unphased_cooldowns(), "encore en jeu", "encore dans la phase",
            "Kills : la part qui pose",
        ),
    ],
    ids=["phases", "none"],
)
def test_the_pulls_counted_are_those_in_the_phase_where_the_boss_has_one(
    night: NightCooldowns, there: str, not_there: str, share: str
) -> None:
    html = page(night)
    lines = said(section(html).split('id="raid-lignes"')[1].split("</h4>")[0])
    bar = said(tip_text(html, "tip-kills-0-1"))
    column = said(tip_text(html, "tip-h-raid-covered"))

    for text, words in (
        (lines, f"posés par pull {there}, par tranche"),
        (bar, f"sur 50 pulls {there}"),
        (column, f"sur ceux {there} quand le moment s'ouvre"),
    ):
        assert words in text
        assert not_there not in text
    assert share in column


def test_the_moments_are_set_beside_the_kills() -> None:
    html = page(rich_cooldowns())

    assert rows(html, "raid-moments") == [
        [
            "P1, 0:05 à 0:25", "100 %", "8 sur 8", "3,0 dont moins de 0,1 de réduction",
            "1,2 dont 0 de réduction", "62 % Long Hymn 62 % Wings (pas posé cette soirée)",
        ],
        [
            "P2, 1:45 à 1:55 peu couvert", "69 %", "1 sur 6", "1,4 dont 0,5 de réduction",
            "0,2 dont 0,2 de réduction", "40 % Grand Dome 20 % Wings (pas posé cette soirée)",
        ],
    ]


def test_each_player_is_named_once_over_all_their_cooldowns() -> None:
    html = page(rich_cooldowns())

    assert rows(html, "raid-joueurs") == [
        ["Emberkin", "Long Hymn", "prêt 8×", "prêt 5× en recharge 1×", "1"],
        ["Bríala", "Grand Dome", "posé 3× prêt 5×", "posé 1× prêt 3× en recharge 2×", "4"],
        ["Emberkin", "Grand Dome", "prêt 8×", "prêt 3× en recharge 2× mort 1×", "2"],
        ["Long Hymn", "posé 7× prêt 1×", "en recharge 6×", "7"],
    ]
    # Left ready is on red in the marked moment alone.
    assert section(html).count('<span class="pk pk-ready">prêt') == 3
    assert "Sur fond rouge, il était prêt à un moment peu couvert." in said(section(html))


def test_a_cooldown_that_reached_no_pull_of_a_moment_has_a_dash() -> None:
    gone = BARE.model_copy(update={"states": {}})

    table = rows(page(cooldowns_of(moments=(gone,))), "raid-joueurs")

    assert [row[-2] for row in table] == ["—"] * 4


def test_a_cooldown_s_name_opens_what_it_does_and_its_base_cooldown() -> None:
    html = page(rich_cooldowns())

    assert said(tip_text(html, "tip-raid-1")) == (
        "Long Hymn Sert à soigner le raid. Recharge de base : 1 min 30 ou 2 min, sans les talents"
    )
    assert said(tip_text(html, "tip-raid-2")) == (
        "Grand Dome Sert à réduire les dégâts du raid. Recharge de base : 4 min, sans les talents"
    )


def test_the_method_states_the_rule_with_the_lines_the_code_applies() -> None:
    text = method(page(rich_cooldowns()))

    for line in (
        f"au moins {ANSWERED_PERCENT} % des kills encore dans la phase posent un cooldown de "
        f"raid à {NEAR_MS // 1000} s près",
        f"à {JOIN_MS // 1000} s au plus les unes des autres font un moment",
        f"au moins {MOST_PERCENT} % des kills passés par la phase en posent un dedans, à "
        f"{NEAR_MS // 1000} s près, et tant qu'au moins {MOST_PERCENT} % d'entre eux y sont encore",
        f"Une phase que moins de {MOST_PERCENT} % des kills proches atteignent n'en a pas.",
        "Ces seuils ont été choisis sur un seul boss.",
        "Pour les kills passés par la phase, chacun de ces pulls repose la question : combien "
        "en avaient posé un à l'instant où ce pull a été perdu ?",
        f"au moins {LEAST_PULLS} de nos pulls l'ont atteint et que la part qui le couvre fait "
        f"moins de {BARE_PERCENT} % de celle des kills",
        f"Posé : pressé dans le moment, à {NEAR_MS // 1000} s près.",
        "il compte s'il était encore dans la phase quand le moment s'ouvre.",
        "Une fois le bouton servi dans le pull, un talent qui raccourcit la recharge peut donc "
        "le faire lire « en recharge » alors qu'il est revenu, jamais l'inverse.",
        "Pas encore servi vaut prêt parce que le jeu rend entre deux pulls les cooldowns dont "
        f"la recharge de base est d'au moins {GIVEN_BACK} s : c'est mesuré sur nos journaux de "
        "pulls répétés, le jeu ne l'écrit nulle part. Au premier pull sur un boss, ou après un "
        "pull de quelques secondes, rien ne le montre : prêt peut y être faux. Pour les "
        "cooldowns plus courts, c'est supposé.",
        "un talent pas pris ressemble à un bouton jamais pressé",
        "le journal ne dit pas qui en a profité",
    ):
        assert line in text, line
    assert "la page peut donc dire" not in text
    drawn = said(section(page(rich_cooldowns())))
    assert f"par tranche de {BAR_MS // 1000} s." in drawn
    assert f"Une barre demande au moins {BAR_PULLS} pulls encore là." in drawn
    assert (
        "Kills : la part, parmi ceux passés par la phase, qui pose au moins un cooldown de raid "
        f"dans le moment, à {NEAR_MS // 1000} s près, lue aux instants"
    ) in said(tip_text(page(rich_cooldowns()), "tip-h-raid-covered"))
    favourites = said(tip_text(page(rich_cooldowns()), "tip-h-raid-favourites"))
    assert "lus aux instants où nos pulls ont été perdus, et la part" in favourites
    assert favourites.endswith(
        "« Pas posé cette soirée » : par aucun de nos joueurs chez qui il compte, avant la perte "
        "d'un pull. Ceux de soin ne comptent en général que chez un soigneur."
    )
    assert f"Les {NAMED} cooldowns que le plus de kills posent" in said(
        tip_text(page(rich_cooldowns()), "tip-h-raid-favourites")
    )


def test_a_night_where_none_was_pressed_has_no_section_and_the_method_says_why() -> None:
    html = page(silent_cooldowns())

    assert 'id="cooldowns-raid"' not in html
    assert "la page n'a pas de bloc « Cooldowns de raid »" in method(html)
    assert "Cooldowns de raid : lesquels." not in method(html)


def test_the_section_never_says_a_cooldown_should_have_been_pressed() -> None:
    for night in (rich_cooldowns(), covered_cooldowns()):
        html = page(night)
        lines = re.findall(r"<li><b>Cooldowns de raid.*?</li>", html, re.S)
        tips = re.findall(r'id="(tip-(?:h-raid|raid|kills|ours)-[^"]+)"', html)
        text = said(" ".join([section(html), *lines, *(tip_text(html, each) for each in tips)]))

        assert "Prêt ne veut pas dire qu'il fallait le poser." in text
        # The one word of a duty is the disclaimer's.
        assert re.findall(r"sauv\w+|aurait\w*|fallait|devait|évit\w+", text, re.I) == ["fallait"]
