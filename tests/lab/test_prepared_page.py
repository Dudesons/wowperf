# ABOUTME: Tests of the page of a boss we never pulled, as written: its rules, words and tables.
# ABOUTME: It keeps every rule of the lab's pages, and says nothing of a night we do not have.

import re

from tests.lab.page_rules import (
    assert_every_icon_is_written_once,
    assert_every_tooltip_is_named,
    assert_self_contained,
)
from tests.lab.test_boss_model import spent
from tests.lab.test_cooldown_moments import pull
from tests.lab.test_level_model import KILLS, kill_deaths, kill_pulls
from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
from tests.lab.test_prepared_model import (
    PRESSED,
    cooldowns,
    prepared_rows,
    three_kills_rows,
)
from wowperf.lab.comparable import Origin
from wowperf.lab.falls import LabKind
from wowperf.lab.pages.render import render_prepared_page
from wowperf.lab.prepared_model import PreparedRows, build_prepared_page


def page_html(rows: PreparedRows | None = None) -> str:
    return render_prepared_page(build_prepared_page(prepared_rows() if rows is None else rows))


def quiet_html() -> str:
    """Kills with no press, no add, no damage and no death read of them."""
    bare = prepared_rows().level.model_copy(update={
        "pulls": tuple(
            each.model_copy(update={"deaths_before_loss": 0}) for each in kill_pulls()
        ),
        "openings": (), "deaths": (), "adds": (), "phase_time": (), "targets": (),
    })
    return page_html(
        prepared_rows(level=bare, cooldowns=cooldowns(dict.fromkeys(PRESSED, ())))
    )


def fast_kills_stop_early_html() -> str:
    """Neither of the fastest kills, ref2 and ref5, leaves Stage One."""
    fast = {kill.report_code for kill in KILLS if kill.fastest}
    level = prepared_rows().level
    early = level.model_copy(update={
        "openings": tuple(
            each for each in level.openings if each.report_code not in fast or each.phase_id == 1
        ),
        "phase_time": tuple(
            each for each in level.phase_time
            if each.report_code not in fast or each.phase_id == 1
        ),
        "targets": tuple(
            each for each in level.targets
            if each.report_code not in fast or each.phase_id == 1
        ),
    })
    read = cooldowns()
    stopped = read.model_copy(update={"pulls": tuple(
        pull(1, 100, *PRESSED[each.key[0]][:1], code=each.key[0])
        if each.key[0] in fast else each
        for each in read.pulls
    )})
    return page_html(prepared_rows(level=early, cooldowns=stopped))


def nameless_html() -> str:
    """The log names no phase, no add, no target and no ability."""
    level = prepared_rows().level
    nameless = level.model_copy(update={
        "openings": tuple(each.model_copy(update={"name": None}) for each in level.openings),
        "phase_time": tuple(
            each.model_copy(update={"phase_name": None}) for each in level.phase_time
        ),
        "adds": tuple(each.model_copy(update={"name": None}) for each in level.adds),
        "targets": tuple(each.model_copy(update={"name": None}) for each in level.targets),
        "deaths": tuple(each.model_copy(update={"ability_name": None}) for each in level.deaths),
    })
    return page_html(prepared_rows(level=nameless))


def no_phase_html() -> str:
    """A boss that names no phase: nothing opens, and the whole fight is one stretch."""
    level = prepared_rows().level
    flat_fight = level.model_copy(update={
        "openings": (),
        "phase_time": tuple(
            spent(kill.report_code, 1, None, kill.duration_ms) for kill in KILLS
        ),
        "targets": tuple(
            each.model_copy(update={"phase_id": None}) for each in level.targets
            if each.phase_id == 1
        ),
    })
    read = cooldowns()
    one_stretch = read.model_copy(update={"pulls": tuple(
        pull(1, kill.duration_ms / 1000, *PRESSED[kill.report_code], code=kill.report_code,
             opens=())
        for kill in KILLS
    )})
    return page_html(prepared_rows(level=flat_fight, cooldowns=one_stretch))


def falls_html() -> str:
    """A boss whose file reads falls, and a kill's death that is one."""
    level = prepared_rows().level
    first, *others = level.deaths
    fallen = first.model_copy(
        update={"kind": LabKind.FALL, "killing_ability_id": None, "ability_name": None}
    )
    return page_html(prepared_rows(
        level=level.model_copy(update={"deaths": (fallen, *others)}), reads_falls=True
    ))


def every_page() -> list[str]:
    return [
        page_html(), page_html(prepared_rows(origin=Origin.GIVEN)), quiet_html(),
        fast_kills_stop_early_html(), nameless_html(), no_phase_html(), falls_html(),
        page_html(three_kills_rows()),
    ]


def flat(html: str) -> str:
    return re.sub(r"\s+", " ", visible_text(html))


def test_the_page_keeps_every_rule_of_the_lab_s_pages() -> None:
    for html in every_page():
        assert_self_contained(html)
        assert_every_tooltip_is_named(html)
        assert_every_icon_is_written_once(html)
        assert '<html lang="fr">' in html
        assert ENGLISH.findall(visible_text(html)) == []
        badges = re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', html, flags=re.S)
        assert badges and set(badges) <= BADGES
        assert not re.search(r"\bNone\b", visible_text(html))


def test_the_page_names_no_kill_s_report() -> None:
    for html in every_page():
        assert "warcraftlogs.com" not in html
        assert not [kill.report_code for kill in KILLS if kill.report_code in html]


def test_the_head_says_where_the_kills_were_looked_for() -> None:
    elsewhere = flat(page_html())
    given = flat(page_html(prepared_rows(origin=Origin.GIVEN)))

    assert "Comment les autres le tuent" in elsewhere
    assert "aucun pull à nous" in elsewhere
    assert "les plus proches de 335,45, à 20 joueurs" in elsewhere
    assert (
        "le niveau et la taille de notre dernière soirée à cette difficulté, où nous n'avons aucun "
        "pull de ce boss"
    ) in elsewhere
    assert "sur un autre boss" not in elsewhere
    assert "le niveau d'objet demandé" not in elsewhere
    assert "le niveau d'objet demandé, et la taille de notre dernière soirée" in given
    assert "aucun pull de ce boss" not in given


def test_no_table_speaks_of_our_night() -> None:
    for html in every_page():
        text = flat(html)
        for words in ("en magenta", "avant la perte", "Pour nous", "Pulls qui l'atteignent",
                      "de nos pulls", "Face aux kills"):
            assert words not in text, words


def test_the_tempo_has_two_columns_a_phase_and_a_kill_s_length_under_them() -> None:
    html = page_html()
    tempo = html[html.index('id="tempo"'):html.index("vague par vague")]

    assert re.findall(r'<th colspan="(\d)">', tempo) == ["2", "2"]
    assert re.findall(r'<td class="num[^"]*" colspan="(\d)"', tempo) == ["2", "2"]
    # A phase's cells: its name, then the opening and the time spent for each column.
    row = re.search(r"<tr><td>Second Stage.*?</tr>", tempo, flags=re.S)
    assert row is not None and row.group(0).count("<td") == 5


def test_what_kills_says_when() -> None:
    text = flat(page_html())

    assert "l'instant médian de ces morts" in text
    assert "vers 0:45" in text


def test_a_raid_cooldown_s_moment_reads_the_share_and_what_is_pressed() -> None:
    html = page_html()
    text = flat(html[html.index('id="raid-moments"'):html.index('id="methode"')])

    assert "Stage One, 0:45 à 0:55" in text
    assert "80 % sur 5" in text and "50 % sur 2" in text
    assert "60 % Long Hymn" in text and "40 % Grand Dome" in text


def test_kills_that_press_nothing_say_so_in_place_of_the_table() -> None:
    html = quiet_html()
    moments = html[html.index('id="raid-moments"'):html.index('id="methode"')]

    assert "Aucun moment où la plupart des kills en posent un." in flat(moments)
    assert "<table>" not in moments


def test_the_row_of_the_rest_says_no_instant() -> None:
    """« autres » gathers abilities that have nothing in common: no instant is theirs."""
    bolt = kill_deaths()[0].model_copy(
        update={"killing_ability_id": 900, "ability_name": "Venom Bolt", "at_ms": 45_000}
    )
    lash = bolt.model_copy(
        update={"killing_ability_id": 901, "ability_name": "Tail Lash", "at_ms": 100_000}
    )
    deaths = tuple(
        death.model_copy(update={"death_order": order})
        for order, death in enumerate((*[bolt] * 30, lash), start=1)
    )
    level = prepared_rows().level.model_copy(update={"deaths": deaths})

    html = page_html(prepared_rows(level=level))
    table = html[html.index("<h3>Ce qui tue</h3>"):]
    named, rest = re.findall(r"<tr><td>.*?</tr>", table[:table.index("</table>")], flags=re.S)

    assert "vers 0:45" in named
    assert "<td>autres</td>" in rest
    assert "vers" not in rest
    assert "l'instant médian de ces morts, sauf pour « autres »." in flat(html)
    # Each row's tooltips, of the one column that holds these deaths.
    tips = dict(re.findall(r'<div class="tipc" id="(tip-vk[^"]+)"[^>]*>(.*?)</div>', html, re.S))
    [named_tip], [rest_tip] = (
        [tips[each] for each in re.findall(r'data-tip="(tip-vk[^"]+)"', row)]
        for row in (named, rest)
    )
    assert "Quand : 0:45" in named_tip
    assert "Quand" not in rest_tip


def method(html: str) -> str:
    return flat(html[html.index('id="methode"'):html.index("<footer")])


def covered_tip(html: str) -> str:
    [found] = re.findall(r'<div class="tipc" id="tip-h-raid-covered"[^>]*>(.*?)</div>', html, re.S)
    return str(found)


def test_the_method_says_what_our_first_night_will_be_read_against() -> None:
    text = method(page_html())

    assert (
        "Notre première soirée ici sera lue face aux kills chargés de sa taille de raid les plus "
        "proches de son propre niveau d'objet. Sans nouveau tirage et à la même taille, ce sont "
        "ceux de cette page, sauf si plus de 50 kills chargés convenaient."
    ) in text
    assert "pas tout à fait ceux" not in text


def test_a_boss_that_reads_falls_says_what_a_fall_is() -> None:
    fall = "Chute. Une mort qui ne nomme aucun coup fatal est une chute"
    html = falls_html()

    assert "chute, aucun coup fatal nommé" in flat(html)
    assert fall in method(html)
    assert fall not in method(page_html())


def test_the_method_states_the_rule_of_the_moments_as_the_night_page_does() -> None:
    text = method(page_html())

    assert "Une seconde est couverte quand au moins" in text
    assert "Des secondes couvertes à" in text
    assert "Une phase que moins de" in text
    assert "Ces seuils ont été choisis sur un seul boss." in text
    assert "Les heures affichées partent de l'ouverture médiane de la phase, sur ces kills." in text
    assert "kill médian" not in text


def test_the_method_says_what_sans_phase_is_and_a_boss_with_none_speaks_of_no_phase() -> None:
    assert "« Sans phase » : le journal n'en nomme aucune." in method(page_html())
    assert "atteint la phase" in covered_tip(page_html())
    html = no_phase_html()
    assert 'id="raid-moments"' in html and "tip-h-raid-covered" in html
    assert "atteint la phase" not in covered_tip(html)


def test_the_lede_says_which_level_the_kills_are_near() -> None:
    assert "des kills les plus proches de notre niveau." in flat(page_html())
    given = flat(page_html(prepared_rows(origin=Origin.GIVEN)))
    assert "des kills les plus proches du niveau demandé." in given


def test_a_phase_no_fast_kill_reached_reads_empty_for_them() -> None:
    html = fast_kills_stop_early_html()
    moments = html[html.index('id="raid-moments"'):html.index('id="methode"')]

    assert '<td class="num fa">—</td>' in moments


def test_what_the_log_does_not_name_is_said_to_be_unnamed() -> None:
    text = flat(nameless_html())

    for words in ("phase inconnue", "PNJ sans nom", "capacité non nommée"):
        assert words in text, words


def test_the_lede_says_what_brings_the_page_of_our_nights() -> None:
    elsewhere = page_html()
    given = page_html(prepared_rows(origin=Origin.GIVEN))

    assert (
        "Une fois notre premier pull chargé, la même commande écrit la page de nos soirées à la "
        "place de celle-ci."
    ) in flat(elsewhere)
    assert (
        "Une fois notre premier pull chargé, la même commande, sans <code>--item-level</code>, "
        "écrit la page de nos soirées à la place de celle-ci."
    ) in given
    assert "sans <code>--item-level</code>" not in elsewhere
    assert "la même commande écrit" not in flat(given)


def test_the_method_says_how_the_waves_of_two_kills_are_matched() -> None:
    assert (
        "Les vagues sont rapprochées par leur numéro : cela tient pour des arrivées réglées sur "
        "le temps. Quand une vague arrive plus tôt que la précédente, c'est que les kills ne les "
        "ont pas vues au même moment."
    ) in method(page_html())


def test_the_method_says_what_a_kill_that_never_touched_a_target_counts() -> None:
    assert "Un kill qui n'a pas touché la cible dans la phase compte pour zéro." in method(
        page_html()
    )
