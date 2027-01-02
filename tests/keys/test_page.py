# ABOUTME: The page of one character's keys rendered whole, with every state it can say.
# ABOUTME: Held to the rules of every page: self-contained, tooltips named, one script.

import re
from datetime import date
from html import unescape
from typing import Any

import pytest

from tests.adapters.render.test_html_invariants import ICON_HOST
from tests.keys.drawn import (
    a_death_count,
    a_key,
    a_measure,
    an_item_level,
    rows,
    the_sample,
    words_of,
)
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from wowperf.domain.findings import Confidence
from wowperf.domain.report.note import Note, NoteStatus, WorkPoint
from wowperf.keys.followed import Followed, NoteOpening, Outcome, Point, opening_of
from wowperf.keys.page_model import (
    KINDS,
    STREAMS,
    Beside,
    Family,
    KeysPage,
    MeasureRow,
    Standing,
    build_page,
)
from wowperf.keys.pages.render import environment, render_keys_page

BUCKETS = [name for name in Family.model_fields if name not in ("name", "confidence")]
"""Where a family puts its measures."""


@pytest.fixture
def model() -> KeysPage:
    """Every state a key can be in, and every place a measure can be drawn."""
    numbers = range(1, 7)
    keys = [a_key(number) for number in numbers]
    keys += [
        a_key(7, spec="Frost"), a_key(8, encounter_id=12661, dungeon="Murder Row"),
        a_key(9, encounter_id=12662, dungeon="Kings' Rest", chests=0),
        a_key(10, keystone_level=15), a_key(11), a_key(12, spec=None),
    ]
    measured: list[dict[str, Any]] = []
    for number in numbers:
        for kind in ("level", "best"):
            measured += [
                a_measure(number, kind=kind, ours=1.0),
                a_measure(number, kind=kind, ability_id=101, measure="Marrowrend"),
                a_measure(number, kind=kind, family="buff", ability_id=102, measure="<Flask>",
                          ours=0.0, their_median=1.0, their_low=0.5, their_high=1.0,
                          verdict="unjudged"),
                a_measure(number, kind=kind, family="debuff", ability_id=105,
                          measure="Blood Plague", ours=0.4, their_median=0.8, their_low=0.7,
                          their_high=0.9, verdict="unjudged"),
                an_item_level(number, kind=kind),
                a_measure(number, kind=kind, family="stat", ability_id=None, measure="haste",
                          icon=None, ours=0.36, their_median=0.31, their_low=0.3,
                          their_high=0.35),
            ]
        measured.append(a_measure(number, ability_id=103, measure="Icebound Fortitude"))
        measured.append(a_measure(number, ability_id=104, measure="Lichborne", players=3))
    samples = [
        the_sample(), the_sample(kind="best", loaded=7),
        the_sample(encounter_id=12662, dungeon="Kings' Rest", loaded=1),
        the_sample(encounter_id=12662, dungeon="Kings' Rest", kind="best", loaded=0),
    ]
    builds = [{
        "encounter_id": 12660, "sample": "best", "talents": "C4D+/=", "drawn": date(2026, 12, 31),
    }]
    auras, debuffs = STREAMS
    missing = [
        {"report_code": "own", "fight_id": number, "stream": stream}
        for number, stream in ((3, auras), (4, debuffs), (5, auras), (5, debuffs))
    ]
    return build_page(rows(keys, measured, samples, builds, missing))


@pytest.fixture
def page(model: KeysPage) -> str:
    return render_keys_page(model)


def text_of(html: str) -> str:
    body = html[html.index("<body>"):html.index("<script>")]
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))


def test_the_page_keeps_the_rules_of_every_page(page: str) -> None:
    assert_self_contained(page)
    assert_every_tooltip_is_named(page)
    assert f"{ICON_HOST}" in page


def test_the_page_says_each_key_s_state_in_words(page: str) -> None:
    said = text_of(page)

    for sentence in (
        "+19 , 10 joueurs, niveau d'objet 333,5",
        "+19 , 7 joueurs sur 10 voulus",
        "autre spécialisation",
        "spécialisation inconnue : le journal ne la donne pas, ou on ne t'y retrouve pas sous "
        "ce nom",
        "aucun échantillon tiré",
        "1 joueur lu : il en faut 3",
        "aucun joueur lu : il en faut 3",
        "échantillon à +19 : plus d'un niveau d'écart",
        "ta clé, ou trop de joueurs de l'échantillon, n'ont pas été relus",
        "2 autres mesures",
        "1 que trop peu d'entre eux ont",
        "1 que rien ne permet de juger",
        "1 vue chez eux et jamais chez toi, dans les clés dessinées",
        "rien à comparer : trop peu d'entre eux l'ont, ou trop peu longtemps, ou aucune de tes "
        "clés n'est lue à côté d'eux",
        "6 sous sur 6",
        "pas compté",
    ):
        assert sentence.replace("'", "&#39;") in said or sentence in said, sentence


@pytest.mark.parametrize("sentence", [
    "au niveau qu'avait ta meilleure clé gardée dans ce donjon quand ils ont été tirés.",
    "La durée est l'officielle, pénalités de mort comprises, et n'est lue qu'à côté de clés du "
    "même niveau.",
    "un sort que moins de trois joueurs de l'échantillon lancent au moins trois fois",
    "une amélioration ou un affaiblissement que moins de trois d'entre eux ont, ou que "
    "l'échantillon garde trop peu de temps",
])
def test_the_page_says_what_it_reads_and_what_it_leaves_out(page: str, sentence: str) -> None:
    assert sentence in unescape(text_of(page))


def test_the_length_is_named_as_the_official_one_wherever_it_is_drawn() -> None:
    length = a_measure(1, family="key", ability_id=None, measure="minutes", icon=None)
    html = render_keys_page(build_page(rows([a_key(1)], [length])))

    # In its row, in its tooltip and in what a screen reader says of its drawing.
    assert html.count("Durée officielle de la clé, pénalités de mort comprises, en minutes") == 3
    assert "Durée de la clé" not in html


def test_the_words_of_a_page_are_its_text_and_its_labels_alone() -> None:
    html = (
        "<style>.Styled{}</style><body class=\"Classed\"><p>Shown</p>"
        '<svg aria-label="Labelled, les meilleurs" data-tip="tipped"></svg><i title="Titled"></i>'
        '<td class="code">Coded</td><script>Scripted</script></body>'
    )

    assert words_of(html).split() == ["Shown", "Labelled,", "les", "meilleurs", "Titled"]


def test_the_page_escapes_a_name_and_draws_one_figure_a_key(page: str) -> None:
    assert "&lt;Flask&gt;" in page and "<Flask>" not in page
    start = page.index("Blood Boil")
    drawing = page[page.index("<svg", start):page.index("</svg>", start)]
    assert drawing.count("<circle") == drawing.count('class="out"') == 6


@pytest.mark.parametrize("name", ["Lichborne", "&lt;Flask&gt;"])
def test_what_is_not_counted_is_drawn_apart_and_said(page: str, name: str) -> None:
    row = page[page.index(name):]
    row = row[:row.index("</tr>")]

    assert row.count("<circle") == row.count('class="un"') > 0
    assert "pas compté" in row


def test_a_page_with_one_key_and_no_sample_is_written() -> None:
    html = render_keys_page(build_page(rows([a_key(1)], [], [])))

    assert "aucun échantillon tiré" in html
    assert "<span>clé de la saison dans la base " in html


def test_under_five_counted_keys_the_page_says_how_many_it_takes_to_set_one_in_front() -> None:
    numbers = range(1, 5)
    html = render_keys_page(build_page(rows(
        [a_key(number) for number in numbers], [a_measure(number, ours=1.0) for number in numbers]
    )))

    said = text_of(html)
    assert "4 sous sur 4" in said
    assert (
        "Aucune mesure n'est mise devant : il faut 5 clés comptées au moins à côté d'un même "
        "échantillon, dont la moitié hors de leur fourchette, du même côté."
    ) in said


def test_a_length_read_beside_one_sample_says_what_the_other_lacks() -> None:
    length = a_measure(1, family="key", ability_id=None, measure="minutes", icon=None)
    said = text_of(render_keys_page(build_page(
        rows([a_key(1)], [length, a_death_count(1, kind="best")],
             [the_sample(), the_sample(kind="best")])
    )))

    assert "aucune de tes clés n'est lue à côté de clés toutes du même niveau qu'elle" in said
    assert "rien à comparer" not in said


def test_the_table_of_keys_stands_under_its_badges(page: str) -> None:
    table = page[page.index('id="cles"'):]
    own, *samples = table[table.index("<thead>"):table.index("</thead>")].split('class="first"')

    assert own.count("mesuré</span>") == 1 and "dérivé" not in own
    assert [one.count("dérivé</span>") for one in samples] == [1, 1]
    assert not any("mesuré" in one for one in samples)


def test_a_pack_is_never_called_a_group(page: str) -> None:
    """The group is the five of a key: one word a thing."""
    assert "groupes d'ennemis" not in page


def test_every_standing_has_words_of_its_own() -> None:
    """A standing the page has no words for would leave a key's line empty."""
    standing = environment().get_template("kit.html.j2").module.standing  # type: ignore[attr-defined]

    said = {one: str(standing(Beside(standing=one, level=19))).strip() for one in Standing}

    assert all(said.values()), said
    assert len(set(said.values())) == len(Standing), said


def test_a_key_read_without_a_stream_says_so_under_its_dungeon(page: str) -> None:
    table = page[page.index('id="cles"'):page.index("</table>", page.index('id="cles"'))]
    dungeons = [
        text_of(f"<body>{row}<script>") for row in re.findall(
            r'<tr><td class="num">\d+</td><td>[^<]*</td><td>(.*?)</td>', table
        )
    ]

    assert [one.partition("+18")[2].strip() for one in dungeons[:6]] == [
        "", "", "améliorations non lues", "affaiblissements non lus",
        "améliorations non lues, affaiblissements non lus", "",
    ]


@pytest.mark.parametrize("bucket", BUCKETS)
def test_the_rows_of_every_bucket_are_drawn_with_their_tooltips(
    model: KeysPage, page: str, bucket: str
) -> None:
    held: list[MeasureRow] = [row for one in model.families for row in getattr(one, bucket)]
    names = [f"tip-{row.key}-{kind}" for row in held for kind in KINDS if kind in row.strips]

    assert names, "a bucket with no measure would pass vacuously"
    for name in names:
        assert page.count(f'data-tip="{name}"') == page.count(f'id="{name}"') == 1, name


FAMILY_MEASURES = ("boss.100", "buff.102", "debuff.105", "stat.haste", "key.item_level")


def outcome(**fields: Any) -> Followed:
    return Followed(**{
        "name": "Blood Boil", "key": "boss.100", "family": "boss",
        "confidence": Confidence.DERIVED, "ours": "1", "theirs": "6", "tip": "best",
        "outcome": Outcome.WAITING, "before": 8, "after": 1, **fields,
    })


def noted(model: KeysPage, *work: WorkPoint, status: NoteStatus = NoteStatus.VALIDATED) -> str:
    note = Note(
        status=status, headline="Tenir <le> rythme",
        summary="Tu lances {boss.100} fois, eux {boss.100:best}.", work=work,
    )
    return render_keys_page(model, opening_of("n", model, note, date(2026, 12, 31)))


def test_the_page_opens_on_its_note_and_keeps_the_rules_of_every_page(model: KeysPage) -> None:
    html = noted(model, *(
        WorkPoint(title=f"Point {key}", why="Le reste.", measure=key) for key in FAMILY_MEASURES
    ), WorkPoint(title="Sans mesure", why="Rien."))

    assert_self_contained(html)
    assert_every_tooltip_is_named(html)
    assert html.index('id="note"') < html.index('id="cles"')
    assert "<le>" not in html
    said = unescape(text_of(html))
    assert "Tenir <le> rythme La note du 31/12. Tu lances 1 fois, eux 6 ." in said
    assert "Point key.item_level Le reste. Mesure suivie : Niveau d'objet , sur la clé" in said
    assert said.count("Mesure suivie : ") == len(FAMILY_MEASURES)
    assert "Aucune mesure ne suit ce point : rien ne dira s'il a bougé." in said
    assert "que sur les points d'une note validée qu'une mesure suit, et une seule fois" in said
    assert "Un point de la note." in said and "2 000 fois" in said


def test_a_page_without_a_note_says_nothing_of_one(page: str) -> None:
    said = text_of(page)

    assert 'id="note"' not in page
    assert "et elle ne dit pas si tu progresses." in said
    assert "la note" not in said


def test_a_draft_says_so(model: KeysPage) -> None:
    said = text_of(noted(
        model, WorkPoint(title="T", why="W", measure="boss.100"), status=NoteStatus.DRAFT
    ))

    assert "La note du 31/12, brouillon : pas encore validée." in said
    assert "La note est un brouillon : ce point n'est pas encore jugé." in said


@pytest.mark.parametrize(
    ("fields", "sentence"),
    [
        ({}, "1 clé sur 8 depuis la note. Le verdict tombera une seule fois, à la 8 e ."),
        ({"after": 0}, "0 clé sur 8 depuis la note."),
        ({"outcome": Outcome.TOO_FEW_BEFORE, "before": 0},
         "Pas de verdict possible : aucune clé comptée à côté des meilleurs jusqu'au 31/12, il en "
         "faut 8."),
        ({"outcome": Outcome.TOO_FEW_BEFORE, "before": 7},
         "Pas de verdict possible : 7 clés comptées à côté"),
        ({"outcome": Outcome.BETTER, "gap_before": "−3", "gap_after": "−1", "chance": 1},
         "Mieux. L'écart moyen avec eux, par minute, est passé de −3 à −1. Le hasard seul le fait "
         "changer autant 1 fois sur 100 au plus. dérivé"),
        ({"outcome": Outcome.WORSE, "family": "buff", "gap_before": "−1", "gap_after": "−3",
          "chance": 5},
         "Moins bien. L'écart moyen avec eux, en points, est passé de −1 à −3. Le hasard seul le "
         "fait changer autant 5 fois sur 100 au plus. dérivé"),
        ({"outcome": Outcome.UNCLEAR, "family": "key", "gap_before": "−1", "gap_after": "−2",
          "chance": 40},
         "Pas net. L'écart moyen avec eux est passé de −1 à −2. Le hasard seul le fait changer "
         "autant 40 fois sur 100 : ça ne dit pas que rien n'a changé. dérivé"),
        ({"outcome": Outcome.PASSED, "gap_before": "−3", "gap_after": "3", "chance": 1},
         "Pas net. L'écart moyen avec eux, par minute, est passé de −3 à 3. Le hasard seul le fait "
         "changer autant 1 fois sur 100 au plus, mais te voilà de l'autre côté d'eux, ni nettement "
         "plus près ni nettement plus loin. dérivé"),
    ],
)
def test_each_outcome_has_words_of_its_own(
    model: KeysPage, fields: dict[str, Any], sentence: str
) -> None:
    opening = NoteOpening(
        day=date(2026, 12, 31), is_draft=False, headline="H", summary=(), tips={},
        points=(Point(title="T", why=(), followed=outcome(**fields)),),
    )

    assert sentence in text_of(render_keys_page(model, opening))


def test_a_figure_a_note_names_opens_the_keys_of_its_own_sample() -> None:
    numbers = range(1, 7)
    both = build_page(rows(
        [a_key(number) for number in numbers],
        [a_measure(number, kind=kind, their_median=median)
         for number in numbers for kind, median in (("level", 5.5), ("best", 6.0))],
        [the_sample(), the_sample(kind="best")],
    ))

    html = noted(both, WorkPoint(
        title="T", why="{boss.100}, {boss.100:level}, {boss.100:best}", measure="boss.100"
    ))

    section = html[html.index('<ol class="work">'):html.index('id="cles"')]
    assert re.findall(r'data-tip="tip-boss\.100-(\w+)">([^<]+)<', section) == [
        ("best", "5"), ("level", "5,5"), ("best", "6"), ("best", "5"),
    ]
