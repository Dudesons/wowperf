# ABOUTME: The section on the boss's life as the night page draws it, and as the command writes it.
# ABOUTME: Its words with kills and without, with a night before and without, and when unread.

import re
from collections.abc import Iterator
from html import unescape
from pathlib import Path

import pytest

from tests.lab.fixture import CODE as LOADED
from tests.lab.fixture import LabApi, provisioned
from tests.lab.life_nights import GUARD, PERCENT, RAIDER, boss_pull, steady_night
from tests.lab.life_views import (
    BEFORE,
    EARLIER,
    OURS,
    close_phases,
    life_rows,
    lived,
    lone_life,
    night,
    rich_life,
    unread_life,
    view,
)
from tests.lab.openings import FIRST, night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.rows import ENCOUNTER, actor, dealt, life, player, put, reference
from tests.lab.test_night_model import a_night
from tests.lab.test_night_page import ENGLISH, tip_text, visible_text
from wowperf.lab.boss_life import LifeState, NightLives
from wowperf.lab.boss_life_model import BossLifeView
from wowperf.lab.database import Connection
from wowperf.lab.night import write_night_page
from wowperf.lab.store import connect, load_report


def page(drawn: BossLifeView) -> str:
    return night_html(a_night(), FIRST, life=drawn)


def section(html: str) -> str:
    found = re.search(r'<section class="band" id="vie">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def said(html: str) -> str:
    return " ".join(unescape(visible_text(html)).split())


def card(html: str, card_id: str) -> str:
    return section(html).split(f'id="{card_id}">')[1].split('<div class="card')[0]


def rows_of(table: str) -> list[list[str]]:
    body = table.split("<tbody>")[1].split("</tbody>")[0]
    return [
        [said(cell) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        for row in body.split("</tr>") if row.strip()
    ]


def methods(html: str) -> str:
    return said(html.split('id="methode"')[1].split("</section>")[0])


def before_without_kills() -> BossLifeView:
    earlier = night(dict(enumerate(BEFORE, start=1)), EARLIER)
    return view(life_rows(night(OURS), before=earlier, kills=()))


EVERY = [
    rich_life(), lone_life(), before_without_kills(),
    *(unread_life(state) for state in LifeState if state != "read"),
]


@pytest.mark.parametrize("drawn", EVERY)
def test_the_section_keeps_the_page_rules_and_speaks_french(drawn: BossLifeView) -> None:
    html = page(drawn)

    assert_self_contained(html)
    assert ENGLISH.findall(visible_text(html)) == []
    targets = set(re.findall(r'data-tip="([^"]+)"', html))
    assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))


def test_the_section_sits_between_the_wipes_and_the_contacts() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page(rich_life()))

    assert ids == ["ouverture", "wipes", "vie", "contacts", "defensifs", "methode"]


def test_two_sections_that_follow_each_other_have_not_the_same_ground() -> None:
    grounds = re.findall(r'<section class="(band[^"]*)" id="', page(rich_life()))

    assert all(one != next_one for one, next_one in zip(grounds, grounds[1:], strict=False))


def test_every_part_carries_its_badge() -> None:
    titles = re.findall(r"<h3>(.*?)</h3>", section(page(rich_life())), re.S)

    assert [said(title) for title in titles] == [
        "La vie au fil du pull dérivé", "Aux moments clés dérivé", "Les adds qui comptent dérivé"
    ]


def test_the_opening_line_says_what_was_left_out_and_why() -> None:
    rich, lone = (said(section(page(drawn))) for drawn in (rich_life(), lone_life()))

    assert (
        "Un pull est laissé de côté : la vie retrouvée n'y finit pas là où le journal le dit. "
        "2 pulls sont laissés de côté : trop peu de pulls à la même taille de raid"
    ) in rich
    assert "2 pulls sont laissés de côté : la vie retrouvée" in lone
    assert "Un pull est laissé de côté : trop peu" in lone


@pytest.mark.parametrize(
    ("unread", "words"),
    [
        (0, "."),
        (1, " ; un autre est laissé de côté, la vie du boss ne s'y lit pas."),
        (2, " ; 2 autres sont laissés de côté, la vie du boss ne s'y lit pas."),
    ],
)
def test_the_opening_line_says_how_many_kills_were_left_out(unread: int, words: str) -> None:
    drawn = rich_life().model_copy(update={"unread_kills": unread})

    assert (
        "Les kills proches sont 3 kills d'autres guildes, parmi les plus proches de notre "
        f"niveau{words}"
    ) in said(section(page(drawn)))


@pytest.mark.parametrize(
    ("unread", "words"),
    [(0, ""), (1, " (1 laissé de côté)"), (2, " (2 laissés de côté)")],
)
def test_without_kills_the_opening_line_says_how_many_were_left_out(
    unread: int, words: str
) -> None:
    drawn = view(life_rows(night(OURS), kills=(), unread_kills=unread))

    assert (
        f"Trop peu de kills proches dont la vie se lise pour servir de repère{words} : la "
        "section ne montre que nos pulls."
    ) in said(section(page(drawn)))


def test_the_opening_line_says_on_how_many_pulls_the_life_is_read() -> None:
    several = said(section(page(rich_life())))
    one = said(section(page(rich_life().model_copy(update={"pulls": 1}))))

    assert (
        "Elle est ici retrouvée sur 3 pulls, en additionnant les coups, et vérifiée à la fin "
        "de chacun."
    ) in several
    assert (
        "Elle est ici retrouvée sur un pull, en additionnant les coups, et vérifiée à sa fin."
    ) in one


def test_a_night_before_whose_life_is_not_read_is_said() -> None:
    drawn = view(life_rows(night(OURS), before=NightLives(state=LifeState.TOO_FEW)))

    assert (
        "La soirée du 02/01 n'est pas dessinée : la vie du boss ne s'y lit pas."
    ) in said(section(page(drawn)))
    for other in (rich_life(), lone_life()):
        assert "n'est pas dessinée" not in said(section(page(other)))


@pytest.mark.parametrize(
    ("state", "words"),
    [
        (
            LifeState.TOO_FEW,
            "Trop peu de pulls pour lire la vie du boss : il en faut au moins 3 à cette "
            "difficulté et à cette taille de raid où le boss a perdu au moins 10 % de sa vie.",
        ),
        (
            LifeState.NOT_ONE_LIFE,
            "Sur cette soirée, la somme de nos coups ne retrouve pas la vie que Warcraft Logs "
            "affiche à la fin des pulls : ce boss n'a pas une seule barre de vie, ou sa vie "
            "n'était pas la même sur les autres pulls et kills lus. La section reste donc vide.",
        ),
    ],
)
def test_a_life_that_is_not_read_says_why_and_draws_nothing(
    state: LifeState, words: str
) -> None:
    html = page(unread_life(state))

    assert words in said(section(html))
    assert "<svg" not in section(html) and "<table" not in section(html)
    assert "Vie du boss." not in methods(html)


def test_the_curve_draws_the_kills_the_pulls_and_both_medians() -> None:
    drawn = card(page(rich_life()), "vie-courbe")

    assert drawn.count("<polygon") == 1
    assert drawn.count('class="cv thin nt-latest"') == 3
    for line in ("cv nt-kills", "cv dash nt-previous", "cv nt-latest"):
        assert drawn.count(f'class="{line}"') == 1
    assert (
        "Les traits épais sont des médianes, tracées tant qu'au moins 3 pulls sont en cours ; "
        "celle des kills s'arrête au plus tard avec le plus court d'entre eux ; la soirée "
        "d'avant est en tirets."
    ) in said(drawn)
    assert "du kill le plus bas au plus haut" in said(drawn)
    assert "de la soirée, jusqu'à sa perte, ou sa fin s'il n'en a pas." in said(drawn)


@pytest.mark.parametrize("drawn", [rich_life(), close_phases()], ids=["rich", "close phases"])
def test_every_line_mark_and_label_is_drawn_where_the_view_puts_it(drawn: BossLifeView) -> None:
    """Each on its own line: whose curve it is, which pull's mark, which phase's name."""
    html, curve = section(page(drawn)), drawn.curve
    assert curve is not None

    lines = re.findall(r'<poly(?:gon|line) class="([^"]*)" points="([^"]*)"', html)
    expected = [
        ("bd nt-kills", curve.band),
        *(("cv thin nt-latest", pull.points) for pull in curve.pulls),
        ("cv nt-kills", curve.kills),
        ("cv dash nt-previous", curve.before),
        ("cv nt-latest", curve.ours),
    ]
    assert lines == [(kind, points) for kind, points in expected if points]

    marks = re.findall(
        r'<a class="pe [^"]*" href="([^"]*)" style="left:([\d.]+)%;top:([\d.]+)%" '
        r'data-tip="([^"]*)" aria-label="Pull (\d+),', html
    )
    assert marks == [
        (pull.link, str(pull.left), str(pull.top), pull.tip_id, str(pull.attempt))
        for pull in curve.pulls
    ]
    names = re.findall(r'<span class="rl" style="left:([\d.]+)%;top:(\d+)px">(.*?)</span>', html)
    assert names == [(str(rule.left), str(rule.top), rule.name) for rule in curve.rules]
    assert re.findall(r'<div class="rls" style="height:(\d+)px">', html) == [
        str(curve.rule_height)
    ]
    rules = re.findall(r'<span class="rule" style="left:([\d.]+)%">', html)
    assert rules == [str(rule.left) for rule in curve.rules]
    strips = re.findall(
        r'<span class="xh" style="left:([\d.]+)%;width:([\d.]+)%" data-tip="([^"]*)">', html
    )
    assert strips == [(str(s.left), str(s.width), s.tip_id) for s in curve.strips]
    levels = re.findall(r'<span style="top:([\d.]+)%">(\d+) %</span>', html)
    assert levels == [(str(level.top), str(level.percent)) for level in curve.levels]
    ticks = re.findall(r'<span style="left:([\d.]+)%">([\d:]+)</span>', html)
    assert ticks == [(str(tick.left), tick.clock) for tick in curve.ticks]

    # Nothing else of the section has a place of its own.
    assert html.count("points=") == len(lines)
    assert html.count("left:") == sum(map(len, (marks, names, rules, strips, ticks)))
    assert html.count("top:") == sum(map(len, (marks, names, levels)))


def test_without_kills_nor_a_night_before_the_curve_is_ours_alone() -> None:
    drawn = card(page(lone_life()), "vie-courbe")

    assert "<polygon" not in drawn and "nt-kills" not in drawn and "nt-previous" not in drawn
    assert "tirets" not in said(drawn) and "Kills proches" not in said(drawn)
    assert "tracées tant qu'au moins 3 pulls sont en cours." in said(drawn)


def test_a_pull_s_mark_opens_its_log_and_says_how_it_ended() -> None:
    html = page(rich_life())
    marks = re.findall(r'<a class="pe ([^"]*)" href="([^"]+)"[^>]*aria-label="([^"]+)"', html)

    assert [(kind, label) for kind, _, label in marks] == [
        ("nt-latest", "Pull 1, perdu à 2:30"), ("nt-latest", "Pull 2, reset à 1:00"),
        ("nt-latest kill", "Pull 3, kill à 4:00"),
    ]
    assert marks[0][1].endswith("abc123#fight=1")
    assert "Vie du boss à ce moment : 62,0 %" in said(tip_text(html, "tip-life-pull-1"))
    assert "Pull 2 · reset à 1:00" in said(tip_text(html, "tip-life-pull-2"))


def test_a_moment_s_tooltip_gives_each_side_with_what_it_stands_on() -> None:
    html = page(rich_life())

    assert said(tip_text(html, "tip-life-2")) == (
        "0:10 03/01 : 96,4 %, sur 3 pulls 02/01 : 96,7 %, sur 4 pulls "
        "Kills proches : 95,8 %, de 95,6 à 96,0, sur 3 kills"
    )
    assert said(tip_text(page(lone_life()), "tip-life-40")) == (
        "3:20 03/01 : moins de 3 pulls encore en cours"
    )


def test_a_step_s_tooltip_names_the_night_that_has_too_few_pulls_going() -> None:
    assert said(tip_text(page(before_without_kills()), "tip-life-20")) == (
        "1:40 03/01 : moins de 3 pulls encore en cours 02/01 : 68,0 %, sur 3 pulls"
    )


def test_the_stretch_where_nothing_moves_is_said_under_the_curve() -> None:
    assert "De 2:10 à 4:35 environ, la vie du boss ne bouge pas chez les kills" in said(
        card(page(rich_life()), "vie-courbe")
    )
    assert "ne bouge pas" not in said(card(page(lone_life()), "vie-courbe"))


def test_the_key_moments_set_us_beside_the_night_before_and_the_kills() -> None:
    assert rows_of(card(page(rich_life()), "vie-moments")) == [
        ["Ouverture de P2", "1:40", "1:40", "63,0 % (2 pulls)", "68,0 % (3 pulls)",
         "58,0 % (de 56,0 à 60,0)", "0 sur 2"],
        ["Ouverture de l'intermission", "3:20", "3:20", "60,0 % (1 pull)", "—",
         "45,0 % (de 40,0 à 50,0)", "0 sur 1"],
        ["Ouverture de P3", "—", "4:30", "—", "—", "45,0 % (de 40,0 à 50,0)", "—"],
    ]
    assert "y être ne garantit rien" in said(card(page(rich_life()), "vie-moments"))


def test_without_kills_the_key_moments_have_our_columns_alone() -> None:
    drawn = card(page(lone_life()), "vie-moments")

    assert rows_of(drawn)[0] == ["Ouverture de P2", "1:40", "63,0 % (2 pulls)"]
    assert "Dans la tranche" not in said(drawn) and "kill" not in said(drawn)
    assert "Ouverture de P3" not in said(drawn)


def test_the_key_moments_say_that_their_figures_are_medians() -> None:
    assert (
        "La vie qui reste au boss quand la phase s'ouvre, sur les pulls pas encore perdus ; "
        "moments et vies sont des médianes."
    ) in said(card(page(rich_life()), "vie-moments"))


@pytest.mark.parametrize(("drawn", "columns"), [(rich_life(), 2), (lone_life(), 1)])
def test_the_openings_header_spans_its_columns(drawn: BossLifeView, columns: int) -> None:
    assert f'<th colspan="{columns}">S\'ouvre à</th>' in card(page(drawn), "vie-moments")


def test_a_boss_with_no_second_phase_says_so_in_place_of_the_table() -> None:
    bare = rich_life().model_copy(update={"moments": ()})

    assert (
        "Aucun des pulls lus ici, ni aucun kill proche, n'a ouvert une deuxième phase avant sa "
        "perte, ou le journal n'en nomme pas."
    ) in said(card(page(bare), "vie-moments"))
    alone = lone_life().model_copy(update={"moments": ()})
    assert (
        "Aucun des pulls lus ici n'a ouvert une deuxième phase avant sa perte, ou le journal "
        "n'en nomme pas."
    ) in said(card(page(alone), "vie-moments"))


def test_a_second_phase_the_night_before_alone_opened_has_its_row() -> None:
    short = {1: lived(1.8, 60), 2: lived(1.8, 80), 3: lived(1.8, 90)}
    earlier = night(dict(enumerate(BEFORE, start=1)), EARLIER)
    drawn = view(life_rows(night(short), before=earlier, kills=()))

    assert rows_of(card(page(drawn), "vie-moments")) == [
        ["Ouverture de P2", "—", "—", "68,0 % (3 pulls)"]
    ]


def test_an_add_is_named_once_above_its_waves() -> None:
    drawn = card(page(rich_life()), "vie-adds")

    assert rows_of(drawn) == [
        ["Doomscale Warden"],
        ["1", "2", "57", "45", "50 % (1 sur 2)", "100 % (3 sur 3) en 65 s", "0"],
        ["2", "1", "—", "45", "—", "100 % (3 sur 3) en 65 s", "1 (vie restante 75 %)"],
        ["Moult Hound"],
        ["1", "1", "40", "45", "100 % (1 sur 1)", "100 % (3 sur 3) en 65 s", "0"],
    ]
    assert drawn.count("Doomscale Warden") == 1


def test_the_adds_listed_are_said_to_be_those_the_code_keeps() -> None:
    assert "Ceux qu'au moins 50 % des kills proches tuent." in said(
        card(page(rich_life()), "vie-adds")
    )


def test_an_add_with_a_sentence_opens_it() -> None:
    assert "Un gardien à tuer vite." in tip_text(page(rich_life()), "tip-mob-263001")


@pytest.mark.parametrize(
    ("drawn", "opens"),
    [
        (rich_life(), "Un sort ou un monstre"),
        (rich_life().model_copy(update={"mobs": {}}), "Un sort"),
        (lone_life(), "Un sort"),
    ],
    ids=["adds", "adds with no sentence", "no adds"],
)
def test_the_method_says_what_opens_a_tooltip_on_this_page(
    drawn: BossLifeView, opens: str
) -> None:
    """A monster is underlined among the adds alone, and its tooltip never says what it kills
    with: the method explains no such line."""
    said_of_it = methods(page(drawn))

    assert f"Infobulles. {opens} souligné en pointillés s'explique" in said_of_it
    assert "Un monstre tue quand" not in said_of_it


def test_the_time_to_kill_says_what_it_is_a_median_of() -> None:
    html = page(rich_life())

    assert 'data-tip="tip-h-took"' in card(html, "vie-adds")
    assert said(tip_text(html, "tip-h-took")) == (
        "La médiane du temps entre l'arrivée et la mort, sur ceux tués avant la perte, ou avant "
        "la fin d'un pull sans perte. Dans la colonne « Tués à temps » des kills, « en … s » est "
        "le temps dans lequel 90 % de ceux qu'ils tuent sont morts."
    )


def test_the_share_killed_in_time_says_what_a_dash_stands_for() -> None:
    html = page(rich_life())

    assert 'data-tip="tip-h-in-time"' in card(html, "vie-adds")
    assert said(tip_text(html, "tip-h-in-time")) == (
        "Tués dans le temps où 90 % de ceux que les kills tuent sont morts, sur ceux dont le "
        "pull a duré au moins ce temps après leur arrivée. Un tiret : aucun de ces pulls n'a "
        "duré assez longtemps, ou les kills ont tué moins de 3 adds de la vague."
    )


def test_the_least_sure_figure_says_so_where_it_is_read() -> None:
    assert "le moins sûr du tableau" in tip_text(page(rich_life()), "tip-h-standing")


def test_without_kills_or_without_adds_the_table_says_what_it_lacks() -> None:
    none_came = rich_life().model_copy(update={"adds": (), "mobs": {}})

    assert (
        "Il faut au moins 3 kills proches dont la vie se lise pour savoir quels adds comptent, "
        "et en combien de temps ils meurent."
    ) in said(card(page(lone_life()), "vie-adds"))
    assert (
        "Aucun add qu'au moins 50 % des kills proches tuent n'est arrivé avant la perte d'un "
        "de nos pulls."
    ) in said(card(page(none_came), "vie-adds"))
    assert "Adds qui comptent." not in methods(page(none_came))


def test_the_method_states_the_lines_the_code_applies() -> None:
    rich, lone = methods(page(rich_life())), methods(page(lone_life()))

    for words in (
        "finit à plus de 1 point de celle du journal", "toutes les 5 secondes",
        "sur la courbe, une médiane demande au moins 3 pulls encore en cours",
        "La tranche des kills s'arrête au plus tard avec le plus court d'entre eux.",
        "moins de 0,5 point en au moins 30 secondes",
        "au moins 50 % des kills proches", "90 % de ceux que les kills ont tués",
    ):
        assert words in rich
    assert "ce ne sont pas n'importe lesquels" in lone and "kills perd" not in lone
    for method in (rich, lone):
        assert (
            "La pastille d'un pull donne la vie du boss à sa perte, ou à sa fin s'il n'en a "
            "pas ; la liste des pulls donne celle du journal, à la fin du combat."
        ) in method


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def test_the_page_written_reads_the_life_its_measure_does(
    tmp_path: Path, con: Connection
) -> None:
    """Two nights and four kills, from the database to the page: the boss at the opening of
    P2, and a warden killed in every kill read that we left standing. The night before was at
    another raid size, so that the kills are near the page's own night alone."""
    steady_night(con, "n1", 30, 32, 34, report_start_ms=86_400_000, size=25)
    steady_night(con, "n2", 38, 40, 44, report_start_ms=2 * 86_400_000)
    pulls = [("n1", n) for n in (1, 2, 3)] + [("n2", n) for n in (1, 2, 3)]
    for index, code in enumerate(("k1", "k2", "k3")):
        boss_pull(con, 1, [(90, 41 + index), (150, 59 - index)], code=code, side="others",
                  kill=True)
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
        put(con, "actors", actor(1, GUARD, "Doomscale Warden", report_code=code))
        put(con, "add_lives", life(1, GUARD, 0, 110_000, 140_000, report_code=code))
        put(con, "damage_done",
            dealt(1, 50, 130_000, RAIDER, GUARD, 20 * PERCENT, report_code=code))
        pulls.append((code, 1))
    # A fourth, near us too, that does not end where its log says.
    boss_pull(con, 1, [(90, 60)], code="k4", side="others", kill=True, stated=0.0)
    put(con, "reference_kills", reference(1, report_code="k4", guild_id=4))
    pulls.append(("k4", 1))
    for code, n in pulls:
        put(con, "players", player(n, RAIDER, "Emberkin", report_code=code))
    put(con, "actors", actor(2, GUARD, "Doomscale Warden", report_code="n2"))
    put(con, "add_lives", life(2, GUARD, 0, 110_000, None, report_code="n2"))
    put(con, "damage_done",
        dealt(2, 50, 130_000, RAIDER, GUARD, 5 * PERCENT, report_code="n2"))
    con.close()

    written = write_night_page(tmp_path / "lab.duckdb", "n2", ENCOUNTER, tmp_path / "out")
    html = written.path.read_text(encoding="utf-8")

    assert (
        "Les kills proches sont 3 kills d'autres guildes, parmi les plus proches de notre "
        "niveau ; un autre est laissé de côté, la vie du boss ne s'y lit pas."
    ) in said(section(html))
    [second] = rows_of(card(html, "vie-moments"))
    assert second == [
        "Ouverture de P2", "1:40", "1:40", "60,0 % (3 pulls)", "68,0 % (3 pulls)",
        "58,0 % (de 57,0 à 59,0)", "1 sur 3",
    ]
    # The same three figures, on the line of the measure in « Ce qui bouge ».
    [measured] = [
        " ".join(row) for row in rows_of(html.split('id="ouverture"')[1])
        if "à l'ouverture de P2" in row[0]
    ]
    assert all(figure in measured for figure in ("60,0 %", "68,0 %", "58,0 %"))
    assert rows_of(card(html, "vie-adds")) == [
        ["Doomscale Warden"],
        ["1", "1", "—", "30", "0 % (0 sur 1)", "100 % (3 sur 3) en 30 s",
         "1 (vie restante 75 %)"],
    ]


def test_a_night_loaded_with_one_pull_says_it_lacks_some(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(30,), api=LabApi())
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", LOADED)
    finally:
        con.close()

    written = write_night_page(tmp_path / "lab.duckdb", LOADED, None, tmp_path / "out")

    assert "Trop peu de pulls pour lire la vie du boss" in said(
        section(written.path.read_text(encoding="utf-8"))
    )
