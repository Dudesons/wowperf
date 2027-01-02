# ABOUTME: The contacts' section of the night page as drawn: its table, bars, players and maps.
# ABOUTME: What it says with kills near us, without one, and with no ability to say it of.

import re

from tests.lab.contact_nights import (
    JUST_BEFORE,
    MOST_HIT,
    PLACES,
    UNEVEN_ROLES,
    contacts,
    lone_contacts,
    night,
    rich_contacts,
    role,
)
from tests.lab.openings import FIRST, LIVE, measures, night_html, reading
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.test_night_model import night_rows
from tests.lab.test_night_page import BADGES, ENGLISH, rich_rows, tip_text, visible_text
from wowperf.domain.chance import DEALS
from wowperf.lab.contacts import (
    APART_PERCENT,
    BAR_LEAST_MS,
    BAR_MS,
    BAR_PULLS,
    BEFORE_MS,
    EDGE_MS,
    FOLLOWED_MS,
    HURT_PERCENT,
    JUDGED_YARDS,
    LEAST_BEFORE_PERCENT,
    LEAST_CONTACTS,
    MORE_PERCENT,
    MOST_BEFORE,
    ROLE_APART_PERCENT,
    NightContacts,
    Rates,
)
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.measures import CHANCE_PERCENT
from wowperf.lab.night_model import KeyFigures
from wowperf.lab.opening_model import Opening, build_opening
from wowperf.lab.spell_facts import SpellFacts

SECOND = build_opening(
    measures(reading("pull.loss", "2:40", "3:00", label="Moment de la perte")),
    earlier=(
        KeyFigures(
            pulls=1, kills=0, best_wipe=None, duration=None, first_death=None, lost_at=None
        ),
    ),
    note=None, previous=None,
)
"""The opening of a night that has one before it."""


def page(found: NightContacts, opening: Opening = FIRST) -> str:
    return night_html(rich_rows(), opening, contacts=build_contacts(found))


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="contacts">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def said(html: str) -> str:
    return " ".join(visible_text(html).split())


def table_rows(html: str) -> list[str]:
    body = section(html).split("<tbody>")[1].split("</tbody>")[0]
    return [said(row) for row in body.split("</tr>") if row.strip()]


def blocks(html: str) -> dict[str, str]:
    """Each block of the section by its title. `said` parts what two tags hold with a space, which
    the page does not put before a comma."""
    found = re.findall(r'<details class="card ct"[^>]*>(.*?)</details>', section(html), re.S)
    return {said(block.split("</summary>")[0]).replace(" ,", ","): block for block in found}


def test_the_section_keeps_the_page_rules_and_speaks_french() -> None:
    for html in (page(rich_contacts()), page(lone_contacts()), page(night())):
        assert_self_contained(html)
        assert ENGLISH.findall(visible_text(html)) == []
        assert_every_tooltip_is_named(html)


def test_the_section_sits_between_the_boss_s_life_and_the_defensives() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page(rich_contacts()))

    assert ids == ["ouverture", "wipes", "vie", "contacts", "defensifs", "methode"]


def test_every_figure_of_the_section_carries_a_badge() -> None:
    html = section(page(rich_contacts()))

    headers = re.findall(r'<th[^>]*class="num"[^>]*>(.*?)</th>', html, re.S)
    # The table, one kind of contact beside another then three alone, what came before three of
    # them, the roles of each of the four, and the players.
    assert len(headers) == 5 + 4 + 3 * 2 + 3 * 2 + 4 * 4 + 3
    assert all('<span class="badge badge-derived">' in header for header in headers)
    for title in re.findall(r"<h3>(.*?)</h3>", html, re.S):
        assert title == "Sur qui" or '<span class="badge badge-derived">' in title
    badges = set(re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', html))
    assert badges == {"dérivé"} <= BADGES


def test_a_line_sets_our_two_figures_beside_the_kills() -> None:
    rows = table_rows(page(rich_contacts()))

    assert rows == [
        "Bolt 900 · trop sur : DPS P1 4 80,0 48,0 2,0 0",
        "Bolt 901 P1 4 50,0 48,0 2,0 0",
        "Bolt 902 ( tic par tic ) P2 4 50,0 — 2,0 —",
        "Bolt 903 P3 2 50,0 48,0 2,0 0",
    ]


def test_a_mark_says_the_gap_and_how_often_chance_makes_it() -> None:
    html = page(rich_contacts())

    assert section(html).split("<details")[0].count('class="hot"') == 1
    tip = said(tip_text(html, "tip-hot-death.1.900"))
    assert tip == (
        "Bolt 900, P1 · dérivé Nous : 80,0 · kills proches : 48,0, pour 10 min "
        "Un écart aussi grand sort dans 3 % des tirages au hasard"
    )
    never = page(night(contacts(900, chance=0)))
    assert "Aucun tirage au hasard ne fait un écart aussi grand" in tip_text(
        never, "tip-hot-death.1.900"
    )


def test_the_page_says_what_a_mark_asks_for() -> None:
    text = said(section(page(rich_contacts())))

    assert "Les 50 kills d'autres guildes" in text
    assert (
        "Un point : on est nettement plus touché qu'eux, et la première chose à travailler est "
        "de l'être moins. Sans point, rien de net ne dit qu'on l'est trop : regarder plutôt "
        "combien de ces fois finissent en mort."
    ) in text


def test_the_section_names_the_table_of_measures_as_the_page_titles_it() -> None:
    """« Ce qui bouge » is a title only where a night comes before."""
    empty = "Aucun sort n'a tué assez souvent, sur cette soirée"
    for opening, title, other, over in (
        (FIRST, "Les mesures de la soirée", "Ce qui bouge", empty + ", pour"),
        (SECOND, "Ce qui bouge", "Les mesures de la soirée", empty + " et celle d'avant, pour"),
    ):
        text = said(page(rich_contacts(), opening))
        assert f"les deux multipliés font ses morts dans « {title} »" in text
        assert f"Les sorts sont ceux que « {title} » mesure" in text
        assert f"Dans « {title} », les morts des kills à chaque capacité" in text
        assert other not in text
        assert over in said(page(night(), opening))


def test_the_headers_say_what_they_count_with_a_phase_and_without() -> None:
    phased, whole = page(rich_contacts()), page(lone_contacts())

    assert said(tip_text(phased, "tip-h-contact-pulls")) == (
        "Les pulls de la soirée qui sont arrivés dans la phase avant d'être perdus ou gagnés."
    )
    assert said(tip_text(whole, "tip-h-contact-pulls")) == "Les pulls de la soirée."
    assert "pour dix minutes passées dans la phase. Deux" in tip_text(phased, "tip-h-contacts")
    assert "pour dix minutes de pull. Deux" in tip_text(whole, "tip-h-contacts")
    # A narrow screen drops the headers: each figure then says its unit itself.
    for label in ("Fois touchés pour 10 min", "Morts pour 100 fois"):
        assert f'data-l="{label}, nous"' in phased
        assert f'data-l="{label}, kills proches"' in phased


def test_a_phase_none_of_our_pulls_reached_has_a_line_of_dashes() -> None:
    nothing = Rates(contacts=None, deaths=None)
    html = page(
        night(contacts(900, 2, pulls=0, ours=nothing, kills=nothing, bars=(), compared=False))
    )

    assert table_rows(html) == ["Bolt 900 P2 0 — — — —"]
    assert blocks(html) == {}


def test_without_a_kill_near_us_the_page_says_why_and_marks_nothing() -> None:
    html = page(lone_contacts())
    text = said(section(html))

    assert "Trop peu de kills d'autres guildes sont assez proches de cette soirée" in text
    assert "Kills proches" not in text and "Un point :" not in text
    assert 'class="hot"' not in section(html) and "nt-kills" not in section(html)
    assert table_rows(html)[0] == "Bolt 900 tout le pull 4 50,0 2,0"
    assert "selon le temps passé dans le pull" in text
    for title in ("Les kills à nos moments.", "Le point.", "Où."):
        assert f"<b>{title}</b>" not in html
        assert f"<b>{title}</b>" in page(rich_contacts())


def test_with_no_measured_ability_the_section_says_so_alone() -> None:
    html = night_html(night_rows())

    assert "Aucun sort n'a tué assez souvent" in section(html)
    assert "<table" not in section(html) and "<details" not in section(html)
    assert "<b>Fois touchés.</b>" not in html


def test_an_ability_opens_where_it_is_marked_or_has_a_map() -> None:
    html = section(page(rich_contacts()))

    assert list(blocks(page(rich_contacts()))) == [
        "Bolt 900, P1", "Bolt 901, P1", "Bolt 902, P2", "Bolt 903, P3"
    ]
    assert re.findall(r'<details class="card ct" id="contact-([^"]+)"( open)?>', html) == [
        ("death.1.900", " open"), ("death.1.901", " open"), ("death.2.902", ""),
        ("death.3.903", ""),
    ]


def test_a_block_s_title_recalls_the_ability_as_the_table_names_it() -> None:
    """Its icon and its tooltip, for a reader who has left the table behind."""
    html = page(rich_contacts())
    shown = blocks(html)["Bolt 900, P1"].split("</summary>")[0].removeprefix("<summary>")
    table = section(html).split("<details")[0]

    assert 'data-tip="tip-spell-900"' in shown
    assert '<i class="ic i-spell_x"></i>' in shown
    assert shown.removesuffix(", P1") in table


def causes(block: str) -> str:
    """What a block says of why we die of its ability, up to its next title."""
    return said(block.split("<h3>Pourquoi on en meurt ")[1].split("</h3>")[1].split("<h3>")[0])


def test_a_block_opens_on_why_we_die_of_it() -> None:
    for block in blocks(page(rich_contacts())).values():
        assert re.findall(r"<h3>([^<]*)", block)[0] == "Pourquoi on en meurt "


def test_one_hit_and_several_stand_side_by_side_each_beside_the_kills() -> None:
    shown = causes(blocks(page(rich_contacts()))["Bolt 900, P1"])

    assert shown.startswith("On a été touché 1 255 fois dans cette phase, cette soirée.")
    assert "Un seul coup Plusieurs à la fois Nous dérivé Kills proches dérivé Nous" in shown
    assert "Part des fois touchés 85,9 % 91,2 % 14,1 % 8,8 %" in shown
    assert "Vie enlevée par ces coups (médiane) 46,5 % 43,8 % 99,3 % —" in shown
    assert "Joueurs déjà sous 70 % de vie 19,2 % 9,1 % 25,0 % —" in shown
    assert "Morts pour 100 fois touchés 5,0 0,6 55,6 —" in shown


def test_read_together_there_is_one_column_a_side_and_no_share() -> None:
    shown = causes(blocks(page(rich_contacts()))["Bolt 901, P1"])

    assert "Un seul coup" not in shown and "Part des fois touchés" not in shown
    assert "Vie enlevée par ces coups (médiane) 46,5 % 43,8 %" in shown
    assert "Joueurs déjà sous 70 % de vie 19,2 % 0 %" in shown
    assert "Morts pour 100 fois touchés 2,0 moins de 0,1" in shown


def before(block: str) -> str:
    """What a block says of what came just before, up to its next title."""
    return said(block.split("<h3>Juste avant ")[1].split("</h3>")[1].split("<h3>")[0])


def test_what_came_before_follows_why_and_stands_beside_the_kills() -> None:
    found = blocks(page(rich_contacts()))
    for block in found.values():
        assert re.findall(r"<h3>([^<]*)", block)[1:3] == ["Juste avant ", "Quand "]

    shown = before(found["Bolt 900, P1"])

    assert shown.startswith(
        "Ce qu'un joueur avait pris dans les 10 s avant d'être touché, en moyenne et en % de sa "
        "vie ; il est soigné entre-temps, et le total peut dépasser 100 %. Les sorts listés sont "
        "ceux dont l'écart avec les kills est le plus large, dans un sens ou dans l'autre, pas "
        "ceux qui prennent le plus. C'est ce qui précède, pas forcément la cause."
    )
    assert shown.endswith(
        "Tous les sorts, listés ou non 140,7 % 117,5 % Bolt 904 9,8 % moins de 0,1 % "
        "Bolt 900 (ce sort, plus tôt) 10,2 % 7,7 % Capacité non nommée 0 % 1,4 %"
    )
    assert "Bolt 900 10,2 % 7,7 %" in before(found["Bolt 901, P1"])


def test_kills_touched_too_few_times_leave_what_came_before_to_us() -> None:
    shown = before(blocks(page(rich_contacts()))["Bolt 902, P2"])

    assert (
        "Les kills proches ont été touchés trop peu de fois pour servir de repère. Les sorts "
        "listés sont ceux qui prennent le plus."
    ) in shown
    assert shown.endswith(
        "Tous les sorts, listés ou non 140,7 % — Bolt 904 9,8 % — Bolt 900 10,2 % —"
    )


def test_without_a_kill_near_us_what_came_before_is_ours_alone() -> None:
    shown = before(blocks(page(lone_contacts()))["Bolt 900, tout le pull"])

    assert "kills" not in shown.lower()
    assert "Les sorts listés sont ceux qui prennent le plus." in shown
    assert shown.endswith(
        "Tous les sorts, listés ou non 140,7 % Bolt 904 9,8 % "
        "Bolt 900 (ce sort, plus tôt) 10,2 %"
    )


def test_with_no_life_in_the_log_nothing_came_before() -> None:
    shown = before(blocks(page(rich_contacts()))["Bolt 903, P3"])

    assert shown == "Le journal ne donne la vie d'aucun joueur touché : rien à lire ici."


def test_nothing_much_before_a_contact_is_its_total_alone() -> None:
    found = JUST_BEFORE.model_copy(update={"ours": 0.0, "kills": 0.4, "abilities": ()})

    shown = before(blocks(page(night(contacts(before=found))))["Bolt 900, P1"])

    assert "Les sorts listés" not in shown
    assert shown.endswith("Tous les sorts, listés ou non 0 % 0,4 %")


def test_an_ability_that_came_before_has_its_tooltip_if_it_has_a_name() -> None:
    facts = (
        SpellFacts(
            ability_id=ability_id, icon="spell_x.jpg", casters=("Ula'tek",), over_time=False,
            share=12.0, high_share=None,
        )
        for ability_id in (904, 905)
    )
    rows = rich_rows()
    html = night_html(
        rows.model_copy(update={"spells": (*rows.spells, *facts)}), FIRST,
        contacts=build_contacts(rich_contacts()),
    )

    assert 'data-tip="tip-spell-904"' in blocks(html)["Bolt 901, P1"]
    assert "Lancé par Ula&#39;tek" in tip_text(html, "tip-spell-904")
    assert "tip-spell-905" not in html


def test_why_we_die_is_said_to_be_no_verdict() -> None:
    shown = causes(blocks(page(lone_contacts()))["Bolt 900, tout le pull"])

    assert "Un pull qui se perd blesse tout le monde" in shown and "pas un verdict" in shown
    # On a boss that names no phase, the count is over the whole of the night's pulls.
    assert shown.startswith("On a été touché 1 255 fois cette soirée.")
    assert "Kills proches" not in shown
    assert "Part des fois touchés 85,9 % 14,1 %" in shown


def test_kills_that_never_met_it_leave_dashes() -> None:
    shown = causes(blocks(page(rich_contacts()))["Bolt 902, P2"])

    assert "Vie enlevée par ces coups (médiane) 46,5 % —" in shown


def test_what_an_ability_does_over_time_is_said_to_be_out_unless_it_is_what_is_read() -> None:
    found = blocks(page(rich_contacts()))

    apart = (
        "S'il laisse des dégâts sur la durée, la vie enlevée ne les compte pas, "
        "mais une mort par eux compte."
    )
    assert apart in causes(found["Bolt 900, P1"])
    assert "sur la durée" not in causes(found["Bolt 902, P2"])


def test_an_ability_that_touched_nobody_tonight_has_a_sentence_and_no_table() -> None:
    phased, whole = (
        blocks(page(night(contacts(900, phase_id, touches=0, tolls=())))).values()
        for phase_id in (1, None)
    )

    assert [causes(block) for block in phased] == [
        "Personne n'a été touché dans cette phase, cette soirée."
    ]
    assert [causes(block) for block in whole] == ["Personne n'a été touché cette soirée."]


def test_a_phone_says_of_each_figure_whose_it_is_and_of_which_kind() -> None:
    found = blocks(page(rich_contacts()))

    for label in (
        "Un seul coup, nous", "Un seul coup, kills proches",
        "Plusieurs à la fois, nous", "Plusieurs à la fois, kills proches",
    ):
        assert found["Bolt 900, P1"].count(f'data-l="{label}"') == 4
    # Read together: three figures a side of why, then the total and three abilities before it.
    why, earlier = found["Bolt 901, P1"].split("<h3>Juste avant ")
    for label in ("Nous", "Kills proches"):
        assert why.count(f'data-l="{label}"') == 3
        assert earlier.split("<h3>")[0].count(f'data-l="{label}"') == 1 + 3


def test_the_kinds_are_explained_only_where_they_are_read_apart() -> None:
    apart, together = page(rich_contacts()), page(night(contacts()))

    assert "au moins deux coups" in tip_text(apart, "tip-h-several")
    for html in (apart, together):
        assert "Un seul coup à 100 % ou plus tue" in tip_text(html, "tip-h-taken")
        assert "juste avant" in tip_text(html, "tip-h-hurt")
    assert "tip-h-several" not in together


def test_the_method_states_how_a_contact_kills() -> None:
    method = said(page(rich_contacts()).split('id="methode"')[1])
    alone = said(page(lone_contacts()).split('id="methode"')[1])

    for text in (method, alone):
        assert "Pourquoi on en meurt." in text
        assert f"au moins {LEAST_CONTACTS} de chaque" in text
        assert f"moins de {HURT_PERCENT} % de sa vie" in text
        assert "Un coup que les boucliers prennent en entier" in text
        assert "Les dégâts sur la durée d'un sort compté sur ses coups directs" in text
    dashes = f"Sous {LEAST_CONTACTS} fois touchés"
    assert dashes in method and dashes not in alone


def test_the_bars_are_as_tall_as_the_figures_their_tooltips_give() -> None:
    html = page(rich_contacts())
    block = blocks(html)["Bolt 900, P1"]

    assert re.findall(r'nt-latest" style="height:([\d.]+)%', block) == ["0.0", "100.0", "25.0"]
    assert re.findall(r'nt-kills" style="height:([\d.]+)%', block) == ["12.5", "0.2", "0.0"]
    assert "la plus haute barre est à 8,0" in said(block)
    assert said(tip_text(html, "tip-bar-death.1.900-1")) == (
        "De 0:10 à 0:20 · dérivé Nous : 8,0 par minute Kills proches : moins de 0,1 par minute"
    )
    assert "trop peu de pulls, ou de temps" in tip_text(html, "tip-bar-death.1.900-2")


def test_a_chart_with_no_bar_says_all_that_a_bar_asks_for() -> None:
    html = page(night(contacts(900, 1, pulls=BAR_PULLS, bars=())))

    assert (
        f"une barre de {BAR_MS // 1000} s demande au moins {BAR_PULLS} pulls, et "
        f"{BAR_LEAST_MS // 1000} s passées dedans à eux tous"
    ) in said(section(html))


def test_the_players_hit_most_are_described_and_not_judged() -> None:
    found = blocks(page(rich_contacts()))

    shown = said(found["Bolt 900, P1"])
    assert "Les 2 joueurs les plus touchés" in shown and "il ne juge pas" in shown
    assert "Stonewake 30 4 2 Emberkin 9 3 0" in shown
    assert "Aucun groupe de joueurs n'est nettement plus touché" in said(found["Bolt 901, P1"])


def on_whom(block: str) -> str:
    """What a block says of whom its ability hits, up to its next title."""
    return said(block.split("<h3>Sur qui</h3>")[1].split("<h3>")[0])


def test_on_whom_opens_on_the_roles_beside_the_kills() -> None:
    found = blocks(page(rich_contacts()))

    shown = on_whom(found["Bolt 900, P1"])
    assert shown.startswith(
        "Les mêmes fois touchés, selon le rôle du joueur touché : ces lignes font ensemble la "
        "ligne du tableau du haut. Un point : ce rôle est nettement plus touché que le même rôle "
        "dans les kills proches, par la règle du point du tableau du haut. Il y est nommé quand "
        "son rapport aux kills fait au moins 1,5 fois celui des autres rôles ensemble. "
        "Le tableau décrit, il ne juge pas : un tank est là où le boss frappe. "
        f"Sous {LEAST_CONTACTS} fois touchés, les morts pour 100 ne sont pas données."
    )
    assert (
        "Tanks 20,0 20,0 — — Soigneurs 12,0 9,0 — — DPS 48,0 19,0 3,2 moins de 0,1 "
        "Les 2 joueurs les plus touchés"
    ) in shown
    assert "DPS 20,0 19,0 — — Aucun groupe de joueurs" in on_whom(found["Bolt 901, P1"])
    # A phase the kills never had: their columns stay, with nothing in them.
    assert "Tanks 20,0 — — — Soigneurs" in on_whom(found["Bolt 902, P2"])


def test_a_marked_role_has_the_dot_and_says_why_in_its_own_tooltip() -> None:
    html = page(rich_contacts())
    block = blocks(html)["Bolt 900, P1"]

    assert re.findall(r'class="hot" tabindex="0" data-tip="(tip-hot-[^"]+)">([^<]+)', block) == [
        ("tip-hot-death.1.900-healer", "12,0"), ("tip-hot-death.1.900-damage", "48,0")
    ]
    assert said(tip_text(html, "tip-hot-death.1.900-healer")) == (
        "Soigneurs · Bolt 900, P1 · dérivé Nous : 12,0 · kills proches : 9,0, pour 10 min "
        "Un écart aussi grand sort dans 8 % des tirages au hasard "
        "Son rapport aux kills ne fait pas 1,5 fois celui des autres rôles ensemble : ce rôle "
        "n'est pas nommé dans le tableau du haut"
    )
    assert said(tip_text(html, "tip-hot-death.1.900-damage")) == (
        "DPS · Bolt 900, P1 · dérivé Nous : 48,0 · kills proches : 19,0, pour 10 min "
        "Aucun tirage au hasard ne fait un écart aussi grand "
        "À part : son rapport aux kills fait au moins 1,5 fois celui des autres rôles ensemble"
    )
    assert 'class="hot"' not in blocks(html)["Bolt 901, P1"]


def test_the_table_names_beside_an_ability_the_roles_that_stand_apart() -> None:
    """A role that is marked and no more is not named, and neither is one of a line that names
    none."""
    both = (role("tank", 9, 2, chance=1, is_apart=True), *UNEVEN_ROLES[1:])
    html = page(night(contacts(900, roles=both), contacts(901)))

    first, second = table_rows(html)
    assert first.startswith("Bolt 900 · trop sur : tanks, DPS P1")
    assert second.startswith("Bolt 901 P1")
    assert said(tip_text(html, "tip-h-role-apart")) == (
        "Un rôle nommé ici est nettement plus touché que le même rôle dans les kills proches, "
        "et son rapport aux kills fait au moins 1,5 fois celui des autres rôles ensemble. "
        "Le détail est dans « Sur qui », sous le sort."
    )
    assert "tip-h-role-apart" not in page(night(contacts(901)))


def test_a_role_that_stands_apart_opens_the_block_of_an_ability_that_is_not_marked() -> None:
    html = section(page(night(contacts(900, roles=UNEVEN_ROLES), contacts(901))))

    assert 'class="hot"' not in html.split("<details")[0]
    assert re.findall(r'<details class="card ct" id="contact-([^"]+)"( open)?>', html) == [
        ("death.1.900", " open"), ("death.1.901", "")
    ]


def test_without_a_kill_near_us_the_roles_are_ours_alone() -> None:
    shown = on_whom(blocks(page(lone_contacts()))["Bolt 900, tout le pull"])

    assert shown.startswith(
        "Les mêmes fois touchés, selon le rôle du joueur touché : ces lignes font ensemble la "
        "ligne du tableau du haut. Le tableau décrit, il ne juge pas"
    )
    assert "Tanks 20,0 — Soigneurs 10,0 — DPS 18,0 — Rôle inconnu 2,0 —" in shown


def test_a_phone_says_of_each_role_s_figure_what_it_counts_and_whose_it_is() -> None:
    block = blocks(page(rich_contacts()))["Bolt 901, P1"]

    roles = block.split("<h3>Sur qui</h3>")[1].split("</table>")[0]
    assert roles.count('data-l="Rôle"') == 3
    for label in ("Fois touchés pour 10 min", "Morts pour 100 fois"):
        for side in ("nous", "kills proches"):
            assert roles.count(f'data-l="{label}, {side}"') == 3


def test_the_method_states_how_the_roles_are_read() -> None:
    method = said(page(rich_contacts()).split('id="methode"')[1])
    alone = said(page(lone_contacts()).split('id="methode"')[1])
    live = night_html(rich_rows(), LIVE, contacts=build_contacts(rich_contacts(), is_over=False))
    followed = said(live.split('id="methode"')[1])
    times = f"{1 + ROLE_APART_PERCENT // 100},{ROLE_APART_PERCENT % 100 // 10}"

    for text in (method, alone, followed):
        assert "Par rôle. Le rôle est celui de la spécialisation du joueur dans ce pull" in text
        assert f"demandent {LEAST_CONTACTS} fois touchés de ce côté" in text
    read_as_ours = "Les rôles des kills sont lus à nos moments, comme le reste."
    assert read_as_ours in method and read_as_ours in followed and read_as_ours not in alone
    rule = (
        f"son rapport aux kills fait au moins {times} fois celui des autres rôles ensemble : "
        "trois rôles au-dessus des kills de la même façon ne désignent personne. "
        f"Le {times} est un choix, pas une mesure."
    )
    assert rule in method and rule not in followed and rule not in alone


def test_a_player_hit_alone_is_named_in_the_singular() -> None:
    alone = night(contacts(900, most_hit=MOST_HIT[:1]))

    shown = said(blocks(page(alone))["Bolt 900, P1"])

    assert "Le joueur le plus touché. Un joueur dont c'est le rôle" in shown
    assert "Les 1 joueurs" not in shown


def test_a_map_is_drawn_where_the_places_differ_and_a_sentence_where_not() -> None:
    found = blocks(page(rich_contacts()))
    drawn = found["Bolt 901, P1"]

    ours, theirs = re.findall(r"<svg.*?</svg>", drawn, re.S)
    assert (ours.count("<rect"), ours.count("<circle")) == (2, 1)
    assert (theirs.count("<rect"), theirs.count("<circle")) == (1, 0)
    assert 'viewBox="0 0 3 3"' in ours and 'viewBox="0 0 3 3"' in theirs
    text = said(drawn)
    assert "On n'est pas touché aux mêmes endroits" in text and (
        "Chaque cercle est une mort de chez nous par ce sort : la place du joueur la dernière "
        "fois que le sort l'a touché. Une mort que le journal ne place pas n'a pas de cercle."
    ) in text
    assert (
        "Comment la lire : une case vive chez nous et éteinte chez les kills est un endroit où "
        "nous prenons ce sort et pas eux, donc le premier à revoir. Des cercles à cet endroit "
        "disent qu'on en meurt aussi. Des cercles là où les kills sont touchés comme nous "
        "disent que la place n'explique pas ces morts : regarder plutôt la vie et les défensifs."
    ) in text
    # Only the side that has some says how many it could not place.
    assert "prend 75,0 % · 4 fois sans position" in text and "prend 100,0 %" in text
    assert text.count("sans position") == 1
    assert "Pas d'écart net avec les endroits" in said(found["Bolt 900, P1"])
    # Nothing could be compared: the block says nothing of places.
    assert "<h3>Où" not in found["Bolt 902, P2"]


def test_a_map_with_no_death_to_place_says_nothing_of_circles() -> None:
    unplaced = contacts(901, places=PLACES.model_copy(update={"deaths": ()}))

    drawn = blocks(page(night(unplaced)))["Bolt 901, P1"]

    assert "<rect" in drawn and "<circle" not in drawn
    text = said(drawn)
    assert "Comment la lire : une case vive chez nous" in text
    assert "cercle" not in text


def test_the_ticks_are_explained_where_an_ability_is_read_on_them() -> None:
    html = page(rich_contacts())
    assert 'data-tip="tip-h-ticks"' in html
    assert said(tip_text(html, "tip-h-ticks")) == (
        "Moins de la moitié de ses morts suivent un coup direct : ses tics comptent donc comme "
        "ses coups, avec la même règle des 0,5 s."
    )
    assert "tip-h-ticks" not in page(lone_contacts())


def test_an_ability_with_no_name_is_said_to_have_none() -> None:
    found = contacts(900, kills=Rates(contacts=1, deaths=1), chance=1, most_hit=MOST_HIT)
    nameless = found.model_copy(
        update={"ability": found.ability.model_copy(update={"name": None})}
    )

    html = page(night(nameless))

    assert table_rows(html)[0].startswith("Capacité non nommée P1")
    assert list(blocks(html)) == ["Capacité non nommée, P1"]


def test_the_method_states_how_what_came_before_is_read() -> None:
    method = said(page(rich_contacts()).split('id="methode"')[1])
    alone = said(page(lone_contacts()).split('id="methode"')[1])

    for text in (method, alone):
        assert f"dans les {BEFORE_MS // 1000} s avant d'être touché par le sort" in text
        assert "Ce qu'un joueur s'inflige lui-même n'y est pas" in text
    for beside in ("sans leurs soins", f"Sous {LEAST_CONTACTS} fois touchés côté kills, le"):
        assert beside in method and beside not in alone
    life = f"au moins {LEAST_BEFORE_PERCENT} % d'une vie"
    assert (
        f"Au plus {MOST_BEFORE} sorts, ceux dont l'écart est le plus large, s'ils prennent {life} "
        "d'un côté ou de l'autre."
    ) in method
    assert (
        f"Au plus {MOST_BEFORE} sorts, ceux qui prennent le plus, s'ils prennent {life}."
    ) in alone


def test_the_method_states_the_rules_the_section_is_built_by() -> None:
    method = said(page(rich_contacts()).split('id="methode"')[1])

    assert f"dans les {FOLLOWED_MS // 1000} s, un coup direct" in method
    assert f"que dans {CHANCE_PERCENT} % des tirages au plus" in method
    assert f"au moins {MORE_PERCENT} % plus souvent qu'eux" in method
    assert f"sans les {EDGE_MS // 1000} dernières secondes de chacun de nos passages" in method
    assert "chaque moment de nos pulls compte alors pour la part des kills encore là" in method
    assert f"par cases de {JUDGED_YARDS} yards" in method
    assert f"dépasse d'au moins {APART_PERCENT} points ce que le hasard donne" in method
    assert f"redistribuer {DEALS} fois" in method
    assert "Les barres ne sont pas corrigées ainsi" in method
    assert f"{BAR_LEAST_MS // 1000} s passées dedans à eux tous" in method
    assert "Un coup qui n'enlève rien, ni vie ni bouclier, ne compte pas." in method
    assert "Dans une phase, ce qu'on lit d'un kill" in method


def test_on_a_boss_that_names_no_phase_the_section_speaks_of_none() -> None:
    html = page(night(contacts(900, None, most_hit=MOST_HIT)))
    method = said(html.split('id="methode"')[1])

    assert "Ce qu'on lit d'un kill, une fois touché" in method
    assert "dernières secondes de chacun de nos pulls, parce" in method
    assert "Pulls joués dans la phase" not in html
    assert "Pulls joués dans la phase" in page(night(contacts(900, 1, most_hit=MOST_HIT)))


def test_a_followed_night_marks_nothing_and_keeps_every_figure() -> None:
    """A mark is a verdict: looked for again after each pull, chance would make one in the end."""
    over = page(rich_contacts())
    html = night_html(rich_rows(), LIVE, contacts=build_contacts(rich_contacts(), is_over=False))

    for gone in (
        'class="hot"', 'data-tip="tip-hot-', 'id="tip-hot-', "Un écart aussi grand sort",
        "trop sur", "tip-h-role-apart", "Un point : ce rôle",
    ):
        assert gone in over and gone not in html, gone
    assert table_rows(html) == [row.replace(" · trop sur : DPS", "") for row in table_rows(over)]
    assert "Soigneurs 12,0 9,0 — — DPS 48,0 19,0 3,2 moins de 0,1" in said(section(html))
    assert_self_contained(html, followed=True)
    assert_every_tooltip_is_named(html)
    # A map shows where, and judges nothing.
    assert section(html).count("<svg") == section(over).count("<svg") > 0


def test_a_followed_night_says_that_the_mark_waits_for_its_end() -> None:
    over = page(rich_contacts())
    html = night_html(rich_rows(), LIVE, contacts=build_contacts(rich_contacts(), is_over=False))
    waits = (
        "Le point qui marque ce qui nous touche trop attend la fin de la soirée : à regarder "
        "après chaque pull, un grand écart finirait par sortir par chance."
    )

    assert waits in said(section(html)) and waits not in said(over)
    assert "Un point :" not in said(section(html))
    assert "<b>Le point.</b>" in over and "<b>Le point.</b>" not in html
    # The maps' rule cannot lean on a rule the page no longer states.
    method = said(html.split('id="methode"')[1])
    assert "le même tirage" not in method and "le même tirage" in said(over)
    assert (
        f"passe un tirage au hasard ({DEALS} fois, les pulls sont redistribués entre nous et "
        f"les kills, et un écart aussi grand ne doit sortir que dans {CHANCE_PERCENT} % des "
        "tirages au plus) et dépasse"
    ) in method


def test_a_followed_night_without_a_kill_still_says_that_nothing_is_marked() -> None:
    html = night_html(rich_rows(), LIVE, contacts=build_contacts(lone_contacts(), is_over=False))
    text = said(section(html))

    assert "rien n'est marqué" in text
    assert "attend la fin de la soirée" not in text
