# ABOUTME: The night page's opening as drawn, with and without a note, on a first night and later.
# ABOUTME: Each figure has its badge and its tooltip, and every verdict is said in words.

import re

import pytest

from tests.lab.openings import measures, night_html, note, reading
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_night_model import a_night, night_rows
from tests.lab.test_night_page import BADGES, ENGLISH, tip_text, visible_text
from wowperf.adapters.render.html import BASE_DIR
from wowperf.lab.figures import Badge, Spread
from wowperf.lab.glossary import Glossary
from wowperf.lab.measures import Better, NightMeasures, Unread, Verdict
from wowperf.lab.night_model import KeyFigures
from wowperf.lab.notes import Note, NoteStatus, WorkPoint
from wowperf.lab.opening_model import build_opening
from wowperf.lab.pages.render import PAGES_DIR

NIGHT = measures(
    reading("pull.best", "50,0 %", "40,0 %", "30,0 %", label="Vie du boss au meilleur wipe"),
    reading("pull.loss", "2:00", "2:10", "2:20", label="Moment de la perte",
            better=Better.HIGHER, badge=Badge.DERIVED, verdict=Verdict.UNCLEAR, chance=40),
    reading("death.1.900", "4,0", "5,0", "1,0", label="Morts par Venom Bolt", kills="0,5",
            badge=Badge.DERIVED, verdict=Verdict.BETTER, chance=0),
    reading("death.1.901", "1,0", "1,0", "6,0", label="Morts par Ember Lash",
            badge=Badge.DERIVED, verdict=Verdict.WORSE, chance=1),
    reading("phase.2.time", None, None, "0:40", label="Temps tenu en P2",
            better=Better.HIGHER, badge=Badge.DERIVED),
    kills=12, is_record=True,
)
SPREAD = Spread(median="3:01", low="0:01", high="9:59", count=3)
EARLIER = tuple(
    KeyFigures(
        pulls=pulls, kills=0, best_wipe="50,0", duration=SPREAD, first_death=None, lost_at=None
    )
    for pulls in (17, 23)
)
TONIGHT = note(
    WorkPoint(title="Le contact", why="Il tue {death.1.901} fois.", measure="death.1.901"),
    WorkPoint(title="Les vagues", why="Presque réglé.", measure="death.1.900"),
    WorkPoint(title="Le placement", why="Le raid se resserre."),
    status=NoteStatus.DRAFT, summary="Le boss est à {pull.best}, contre {pull.best:before}.",
)
BEFORE = note(
    WorkPoint(title="Tenir plus longtemps", why="-", measure="pull.loss"),
    WorkPoint(title="Les adds", why="-", measure="death.2.7"),
    WorkPoint(title="Le centre", why="-"),
)


def drawn(
    tonight: Note | None = TONIGHT, before: Note | None = BEFORE, night: NightMeasures = NIGHT
) -> str:
    return night_html(a_night(), build_opening(night, EARLIER, tonight, before))


def first_night(tonight: Note | None = None) -> str:
    first = measures(reading("pull.best", "30,0 %"), reading("pull.loss", "2:20", label="Perte"))
    return night_html(a_night(), build_opening(first, (), tonight, None))


PARTLY_READ = NIGHT.model_copy(update={"unread": (
    Unread(title="Œufs", night=NIGHT.nights[1], pulls=1),
    Unread(title="Œufs", night=NIGHT.nights[2], pulls=3),
)})


def every_opening() -> list[str]:
    return [drawn(), drawn(None, None), drawn(before=None), first_night(),
            first_night(note(summary="On tient {pull.loss}.")), drawn(night=PARTLY_READ)]


def rows_of(html: str, table: str) -> list[str]:
    """The text of each row of one of the opening's tables, its header first."""
    [found] = re.findall(rf'<div class="card scroll" id="{table}">(.*?)</table>', html, re.S)
    return [
        re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", row)).strip()
        for row in re.findall(r"<tr.*?</tr>", found, re.S)
    ]


def headings(html: str) -> list[str]:
    return re.findall(r"<h2>(.*?)</h2>", html[: html.index('id="wipes"')])


def test_every_opening_keeps_the_page_s_rules_and_is_in_french() -> None:
    for html in every_opening():
        assert_self_contained(html)
        assert ENGLISH.findall(visible_text(html)) == []
        assert "moyenne" not in visible_text(html).lower()
        targets = set(re.findall(r'data-tip="([^"]+)"', html))
        tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
        assert targets == set(tips) and len(tips) == len(set(tips))
        badges = set(re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', html))
        assert badges
        assert badges <= BADGES


def test_the_sections_come_in_the_order_the_raid_leader_reads_them() -> None:
    assert headings(drawn()) == [
        "À travailler, dans l'ordre", "Ce qu'on travaillait", "Ce qui bouge"
    ]
    assert headings(drawn(None, None)) == ["Ce qui bouge"]
    assert headings(first_night()) == ["Les mesures de la soirée"]


def test_a_note_gives_the_page_its_headline_and_its_summary() -> None:
    html = drawn()
    header = html[: html.index("</header>")]

    assert "<h1>La deuxième série tient</h1>" in header
    assert "Ula'tek · Mythique" in visible_text(header).replace("&#39;", "'")
    assert "Le boss est à  30,0 % , contre  40,0 % ." in visible_text(header)
    assert "Pourquoi les pulls sont perdus" not in header


def test_without_a_note_the_page_opens_on_the_boss_s_name() -> None:
    header = drawn(None, None).split("</header>")[0]

    assert "<h1>Ula&#39;tek</h1>" in header
    assert "Pourquoi les pulls sont perdus" in header


def test_a_draft_is_marked_at_the_top_and_a_validated_note_is_not() -> None:
    validated = TONIGHT.model_copy(update={"status": NoteStatus.VALIDATED})

    assert "Proposition, à valider" in drawn().split("</header>")[0]
    assert "Proposition" not in drawn(validated)
    assert "Proposition" not in drawn(None)


def test_each_point_to_work_on_shows_its_measure_tonight_and_the_kills() -> None:
    [work] = re.findall(r'<ol class="work">(.*?)</ol>', drawn(), re.S)
    points = [
        re.sub(r"\s+", " ", visible_text(point)).strip()
        for point in re.findall(r'<li class="card">(.*?)</li>', work, re.S)
    ]

    assert points == [
        "Le contact Il tue 6,0 fois. Morts par Ember Lash dérivé 6,0 cette soirée",
        "Les vagues Presque réglé. Morts par Venom Bolt dérivé 1,0 cette soirée, "
        "0,5 sur les kills proches",
        "Le placement exploratoire Le raid se resserre. "
        "Aucune mesure ne suit ce point : rien ne dira s'il a bougé.",
    ]


def test_last_night_s_points_show_then_now_and_the_verdict() -> None:
    assert rows_of(drawn(), "suivi")[1:] == [
        "Tenir plus longtemps Moment de la perte dérivé 2:10 2:20 pas net",
        "Les adds Cette soirée ne donne pas cette mesure.",
        "Le centre Aucune mesure ne suivait ce point.",
    ]


def test_a_followed_time_the_raid_now_passes_is_not_said_to_be_missing() -> None:
    night = measures(
        reading("pull.best", "30,0 %", "20,0 %"),
        reading("phase.2.reached", "20,0 %", "80,0 %", label="Pulls arrivés en P2"),
    )
    before = note(WorkPoint(title="La phase", why="-", measure="phase.2.time"))

    html = night_html(a_night(), build_opening(night, EARLIER[:1], None, before))

    assert rows_of(html, "suivi")[1:] == [
        "La phase Sur ces deux soirées, au moins la moitié des pulls arrivés dans cette phase en "
        "sortent : le temps tenu ne la mesure plus."
    ]


def test_the_measures_are_listed_under_their_verdict_with_the_nights_and_the_kills() -> None:
    header, *rows = rows_of(drawn(), "mesures")

    assert re.findall(r"\d\d/\d\d|Kills proches \(\d+\)|Verdict", header) == [
        *(night.label for night in NIGHT.nights), "Kills proches (12)", "Verdict"
    ]
    assert rows == [
        "Ce qui marche maintenant",
        "Morts par Venom Bolt dérivé 4,0 5,0 1,0 0,5 mieux",
        "Ce qui recule",
        "Morts par Ember Lash dérivé 1,0 1,0 6,0 — moins bien",
        "Pas net",
        "Moment de la perte dérivé 2:00 2:10 2:20 — pas net",
        "Sans verdict",
        "Temps tenu en P2 dérivé — — 0:40 — —",
    ]


LEGEND = (
    "mieux : un écart dans le bon sens, que le hasard fait rarement. "
    "pas net : le hasard suffit à faire cet écart, ce qui ne dit pas que rien n'a changé. "
    "moins bien : un écart dans le mauvais sens, que le hasard fait rarement. "
    "— : une des deux soirées n'a pas de valeur."
)


@pytest.mark.parametrize(("before", "table"), [(BEFORE, "suivi"), (None, "mesures")])
def test_the_verdicts_are_explained_once_above_the_first_table_that_gives_one(
    before: Note | None, table: str
) -> None:
    html = drawn(before=before)

    [legend] = re.findall(r'<ul class="legend" id="verdicts">(.*?)</ul>', html, re.S)
    assert re.sub(r"\s+", " ", visible_text(legend)).replace(" :", ":").strip() == LEGEND.replace(
        " :", ":"
    )
    tables = re.findall(r'id="(verdicts|suivi|mesures)"', html)
    assert tables[:2] == ["verdicts", table]


def test_a_first_night_explains_no_verdict() -> None:
    assert 'id="verdicts"' not in first_night()


WAITING = "Pas de verdict avant la fin de la soirée"


def said_of(html: str) -> str:
    return " ".join(visible_text(html).split())


def in_progress(before: Note | None = BEFORE) -> str:
    return night_html(
        a_night(), build_opening(NIGHT, EARLIER, TONIGHT, before, is_over=False)
    )


def test_a_night_that_is_not_over_says_so_in_place_of_every_verdict() -> None:
    html = in_progress()

    assert rows_of(html, "suivi")[1:] == [
        "Tenir plus longtemps Moment de la perte dérivé 2:10 2:20 en cours",
        "Les adds Cette soirée ne donne pas cette mesure.",
        "Le centre Aucune mesure ne suivait ce point.",
    ]
    assert rows_of(html, "mesures")[1:] == [
        "Moment de la perte dérivé 2:00 2:10 2:20 — en cours",
        "Morts par Venom Bolt dérivé 4,0 5,0 1,0 0,5 en cours",
        "Morts par Ember Lash dérivé 1,0 1,0 6,0 — en cours",
        "Temps tenu en P2 dérivé — — 0:40 — —",
    ]
    assert "tirages au hasard" not in tip_text(html, "tip-m-pull-loss")
    assert 'id="verdicts"' not in html
    assert "redistribués au hasard" not in visible_text(html)


@pytest.mark.parametrize("before", [BEFORE, None], ids=["points followed", "none"])
def test_why_there_is_no_verdict_yet_is_said_once_above_the_first_table(
    before: Note | None,
) -> None:
    html = in_progress(before)
    first = "suivi" if before else "mesures"

    assert html.count(WAITING) == 1
    # The legend is gone, and a measure one of the two nights lacks still shows a dash.
    assert "Un tiret : une des deux soirées n'a pas de valeur." in said_of(html)
    assert html.index("</header>") < html.index(WAITING) < html.index(f'id="{first}"')
    assert "Le verdict la compare" not in html
    assert WAITING not in drawn()


def test_a_first_night_that_is_not_over_has_nothing_to_wait_for() -> None:
    first = measures(reading("pull.best", "30,0 %"), reading("pull.loss", "2:20", label="Perte"))
    html = night_html(a_night(), build_opening(first, (), None, None, is_over=False))

    assert WAITING not in html
    assert rows_of(html, "mesures") == ["Mesure 15/12", "Perte mesuré 2:20"]
    assert "donc aucun verdict" in html


def test_each_verdict_has_a_colour_and_a_shape_of_its_own() -> None:
    """Green, orange and red, as traffic lights. Green and red are one colour to some eyes, by the
    palette validator on 2026-12-24, so the shape tells them apart too: a disc, a ring, a diamond.
    Red is what is bad wherever a mark judges, so that orange never says two things."""
    palette = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    opening = (PAGES_DIR / "opening.css").read_text(encoding="utf-8")
    contacts = (PAGES_DIR / "contacts.css").read_text(encoding="utf-8")

    assert "--good:#0aac23" in palette and "--bad:#dc3c3d" in palette
    assert ".vd.better .sw{background:var(--good)}" in opening
    assert ".vd.unclear .sw{box-shadow:inset 0 0 0 3px var(--k4)}" in opening
    diamond = "border-radius:1px;transform:rotate(45deg)"
    assert f".vd.worse .sw{{background:var(--bad);{diamond}}}" in opening
    assert re.search(r"\.hot::before{[^}]*background:var\(--bad\)", contacts)


def test_without_kills_near_ours_no_column_names_them() -> None:
    html = drawn(None, None, NIGHT.model_copy(update={"kills": 0}))

    assert "Kills proches" not in "".join(rows_of(html, "mesures"))


def test_a_first_night_has_its_measures_and_no_verdict_and_says_why() -> None:
    html = first_night()

    assert rows_of(html, "mesures")[1:] == ["Perte mesuré 2:20"]
    assert "il n'y a rien à quoi la comparer, donc aucun verdict" in visible_text(html)
    assert "Verdict" not in "".join(rows_of(html, "mesures"))


def test_the_header_shows_the_nights_before_nearest_first_under_each_figure() -> None:
    header = drawn().split("</header>")[0]
    figures = [
        re.sub(r"\s+", " ", visible_text(figure))
        for figure in re.findall(r'<div class="fig1">(.*?)</div>', header, re.S)
    ]
    older, previous, _ = (night.label for night in NIGHT.nights)

    assert len(figures) == 6
    for figure, values in zip(
        figures,
        [("23", "17"), ("0", "0"), ("50,0 %", "50,0 %"), ("3:01", "3:01"), ("—", "—"), ("—", "—")],
        strict=True,
    ):
        assert f"{previous} : {values[0]} {older} : {values[1]}" in figure
    assert "nouveau record" in figures[2]


def test_a_night_that_beats_none_before_it_claims_no_record() -> None:
    assert "nouveau record" not in drawn(night=NIGHT.model_copy(update={"is_record": False}))
    assert "nouveau record" not in first_night()


def test_a_night_with_nothing_to_measure_still_opens() -> None:
    empty = measures(reading("pull.best", None))

    html = night_html(night_rows(), build_opening(empty, (), None, None))

    assert_self_contained(html)
    assert rows_of(html, "mesures")[1:] == []


def test_a_measure_s_tooltip_states_its_direction_its_nights_and_the_chance() -> None:
    html = drawn()
    waves, loss = tip_text(html, "tip-m-death-1-900"), tip_text(html, "tip-m-pull-loss")
    older, previous, latest = (night.label for night in NIGHT.nights)

    assert "mieux quand ça baisse" in waves and "mieux quand ça monte" in loss
    assert f"{older} : 4,0" in waves and f"{previous} : 5,0" in waves and f"{latest} : 1,0" in waves
    assert "12 kills proches : 0,5" in waves and "kills proches" not in loss
    assert "Aucun tirage au hasard ne fait un écart aussi grand" in waves
    assert "Un écart aussi grand sort dans 40 % des tirages au hasard" in loss
    assert f"{older} : pas de valeur" in tip_text(html, "tip-m-phase-2-time")
    assert "tirage" not in tip_text(html, "tip-m-phase-2-time")


def test_the_method_states_the_rules_with_the_figures_the_code_applies() -> None:
    text = visible_text(drawn()).replace("\u00a0", " ")

    assert "au moins 5 fois sur les deux soirées comparées ; les 6 plus fréquentes" in text
    assert "pulls qui y arrivent en sortent, sur les deux soirées comparées : il ne" in text
    assert "les pulls des deux soirées qui en ont une valeur sont redistribués" in text
    assert "au hasard entre elles, 2 000 fois, chaque soirée en gardant autant." in text
    assert "Pas de verdict quand une des deux soirées n'a pas de valeur." in text.replace(
        "&#39;", "'"
    )
    assert "moins de la moitié des tirages" not in text
    assert "ne sort que dans 10 % de ces tirages au plus" in text
    assert "les pulls d'une soirée se valent" in text
    assert "environ une mesure sur dix peut sortir par chance seule" in text


def test_the_method_warns_of_luck_only_where_a_point_was_followed() -> None:
    sentence = (
        "Un point est souvent choisi parce que son chiffre était mauvais, et un mauvais chiffre "
        "s'améliore souvent tout seul : dans « Ce qu'on travaillait », « mieux » sort par chance "
        "plus d'une fois sur dix."
    )

    followed = visible_text(drawn()).replace("&#39;", "'")
    alone = visible_text(drawn(before=None)).replace("&#39;", "'")

    assert f"c'est un record, battu ou non. {sentence}" in re.sub(r"\s+", " ", followed)
    assert sentence not in alone


def test_the_first_point_to_work_on_stands_off_its_heading() -> None:
    assert ".work{list-style:none;counter-reset:point;margin:12px 0 0;padding:0}" in drawn()


def test_pulls_left_unread_are_said_above_both_tables_with_their_command() -> None:
    html = drawn(night=PARTLY_READ)
    between = html[html.index("</ol>", html.index('<ol class="work">')):
                   html.index("<h2>Ce qu'on travaillait</h2>")]
    [found] = re.findall(r'<p class="note">(.*?)</p>', between, re.S)
    text = re.sub(r"\s+", " ", visible_text(found))
    _, previous, latest = NIGHT.nights

    assert f"Œufs, {previous.label} : 1 pull non lu" in text
    assert f"Œufs, {latest.label} : 3 pulls non lus" in text
    assert f"<code>wowperf lab load {previous.report_code}</code>" in found
    assert f"<code>wowperf lab load {latest.report_code}</code>" in found
    assert (
        f"Œufs, {previous.label} : 1 pull non lu par cette version du lab (à relire : "
        f"wowperf lab load {previous.report_code} )."
    ) in text
    assert "Aucun pull non lu ne compte dans les mesures de sa mécanique." in text
    assert "lab load lit depuis le disque, sans dépenser de point ;" in text
    assert "il nomme la commande qui va chercher ce qui manque." in text


def test_pulls_left_unread_are_said_where_no_point_was_followed() -> None:
    html = drawn(None, None, PARTLY_READ)

    assert html.index("wowperf lab load") < html.index('id="mesures"')


def test_a_night_whose_every_pull_was_read_says_nothing_of_it() -> None:
    assert "wowperf lab load" not in drawn()


def test_a_figure_s_tooltip_says_how_sure_it_is() -> None:
    night = measures(
        reading("pull.best", "30,0 %", badge=Badge.MEASURED),
        reading("pull.loss", "2:20", badge=Badge.DERIVED),
        reading("death.own_ready", "10,0 %", badge=Badge.INFERRED),
    )
    html = night_html(a_night(), build_opening(night, (), None, None))

    for key, word in (("death-own_ready", "déduit"), ("pull-loss", "dérivé")):
        assert f"</b> · {word} · mieux" in tip_text(html, f"tip-m-{key}")
    named = night_html(
        a_night(), build_opening(night, (), note(summary="{pull.best}"), None)
    )
    assert "</b> · mesuré · mieux" in tip_text(named, "tip-m-pull-best")


def test_the_verdict_keeps_its_badge_where_the_header_row_is_hidden() -> None:
    html = drawn()

    for table in ("suivi", "mesures"):
        assert rows_of(html, table)[0].endswith("Verdict dérivé")
    assert 'data-l="Verdict"' not in html
    # One followed point has a measure, and four measures are listed.
    assert html.count('data-l="Verdict, dérivé"') == 5


def test_a_missing_figure_is_a_dash() -> None:
    night = measures(
        reading("death.1.901", "1,0", "1,0", None, label="Morts par Ember Lash"),
        reading("phase.2.time", "0:30", None, "0:50", label="Temps tenu en P2"),
        reading("pull.loss", "2:00", "2:10", None, label="Moment de la perte"),
    )
    tonight = note(WorkPoint(title="Le contact", why="-", measure="death.1.901"))
    before = note(
        WorkPoint(title="La phase", why="-", measure="phase.2.time"),
        WorkPoint(title="La perte", why="-", measure="pull.loss"),
    )

    html = drawn(tonight, before, night)

    [work] = re.findall(r'<ol class="work">(.*?)</ol>', html, re.S)
    assert "mesuré — cette soirée" in re.sub(r"\s+", " ", visible_text(work))
    assert rows_of(html, "suivi")[1:] == [
        "La phase Temps tenu en P2 mesuré — 0:50 —",
        "La perte Moment de la perte mesuré 2:10 — —",
    ]


def test_the_method_says_a_followed_ability_is_kept_however_few_it_killed() -> None:
    assert "qu'un point validé suit est gardée, si peu qu'elle ait tué" in visible_text(
        drawn()
    ).replace("&#39;", "'")


def test_the_method_says_the_boss_s_life_is_a_median() -> None:
    assert "une médiane pour un moment, une durée ou la vie du boss, un taux pour le reste" in (
        visible_text(drawn())
    )


def test_on_a_first_night_the_method_speaks_of_one_night_and_no_verdict() -> None:
    html = first_night()

    assert "deux soirées" not in visible_text(html)
    assert "sur la soirée ;" in visible_text(html)
    assert "pulls qui y arrivent en sortent : il ne" in visible_text(html)
    assert "<b>Verdict.</b>" not in html
    assert "<b>Verdict.</b>" in drawn()


def test_the_method_speaks_of_the_near_kills_only_where_there_are_some() -> None:
    assert "Les kills proches sont ceux" in visible_text(drawn())
    assert (
        "sauf leurs morts à chaque capacité, leurs défensifs à chaque pic et leurs cooldowns "
        "de raid, lus aux moments où nos pulls étaient encore là"
    ) in visible_text(drawn())
    assert "Les kills proches sont ceux" not in visible_text(
        drawn(night=NIGHT.model_copy(update={"kills": 0}))
    )


def test_a_night_s_long_label_may_wrap_in_the_header() -> None:
    assert ".ago .nl{white-space:normal}" in drawn()


def test_a_measure_of_one_ability_s_deaths_opens_with_what_that_ability_does() -> None:
    words = Glossary(reviewed="23/12/2026", spells={900: "Un trait de venin."})
    opening = build_opening(NIGHT, EARLIER, None, None, words)
    html = night_html(a_night(), opening)
    [bolt, lash] = [
        " ".join(visible_text(tip_text(html, f"tip-m-death-1-{ability}")).split())
        for ability in (900, 901)
    ]

    assert "mieux quand ça baisse Un trait de venin." in bolt
    assert "venin" not in lash


def test_only_a_measure_about_an_ability_has_its_sentence() -> None:
    night = measures(*(
        reading(key, "1")
        for key in (
            "death.first", "death.own_ready", "phase.900.time", "death.900", "death.2.900",
            "ready.900", "ready.2.900",
        )
    ))
    words = Glossary(reviewed="23/12/2026", spells={900: "Un trait de venin."})

    assert build_opening(night, (), None, None, words).sentences == {
        key: "Un trait de venin."
        for key in ("death.900", "death.2.900", "ready.900", "ready.2.900")
    }
