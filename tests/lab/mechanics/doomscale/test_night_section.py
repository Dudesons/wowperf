# ABOUTME: The Doomscale eggs' section of the night page, as drawn: its lines, its words, its tips.
# ABOUTME: What it says with and without kills beside, and on a night with nothing to draw.

import re

import pytest

from tests.contrast import READS_AT, contrast, drawn
from tests.lab.mechanics.doomscale.nights import (
    ATTEMPTS,
    CORNERS_UNKNOWN,
    LOST_EARLIER,
    LOST_WITH_AN_EGG,
    NIGHT,
    TOO_EARLY,
    every_pull_read,
)
from tests.lab.mechanics.doomscale.pulls import KILLS, judged, kill, rows_of
from tests.lab.mechanics.doomscale.table import HATCH
from tests.lab.openings import night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_night_page import ENGLISH, rich_rows, tip_text, visible_text
from wowperf.adapters.render.html import BASE_DIR
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull, DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import Egg, Fate
from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
from wowperf.lab.mechanics.doomscale.model import build_night_doomscale

STYLE = DOOMSCALE.pages / "style.css"
DERIVED = '<span class="badge badge-derived">dérivé</span>'


def renumbered(pull: DoomscalePull) -> DoomscalePull:
    """The pull under a fight the page's own night holds: it has three."""
    return pull.model_copy(update={"fight_id": {4: 1}.get(pull.fight_id, pull.fight_id)})


def page(*pulls: DoomscalePull) -> str:
    rows: DoomscaleRows = rows_of(*map(renumbered, pulls))
    return night_html(rich_rows().model_copy(update={"mechanics": every_pull_read(rows)}))


def whole() -> str:
    return page(LOST_EARLIER, CORNERS_UNKNOWN, LOST_WITH_AN_EGG, *KILLS)


def said(html: str) -> str:
    return " ".join(visible_text(html).split())


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="doomscale">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def lines(html: str) -> list[list[str]]:
    """Each row of the section's table, by the text of its cells, the track left out."""
    return [
        [said(cell) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", section(html), re.S)[1:]
    ]


def tip(html: str, tip_id: str) -> str:
    return said(tip_text(html, tip_id))


def test_the_section_keeps_the_page_s_rules_and_speaks_french() -> None:
    html = whole()

    assert_self_contained(html)
    assert ENGLISH.findall(visible_text(section(html))) == []
    assert "<h2>Les œufs Doomscale</h2>" in section(html)
    assert "Cette section est incomplète" not in html


def test_the_opening_sentence_says_when_they_hatch_and_who_carries_them() -> None:
    words = said(section(whole()))

    assert "éclosent ensemble vers 4:25 dérivé s'ils sont encore au sol" in words
    assert (
        "Dans les kills proches, les porteurs sont le plus souvent 2 soigneurs et 2 DPS "
        "(3 kills sur 3) dérivé ."
    ) in words
    assert f"(3 kills sur 3) {DERIVED}." in section(whole())
    assert "va au-delà de la perte du pull, et le dit" in words


def test_the_kills_come_first_one_line_per_egg_taken() -> None:
    html = whole()

    assert lines(html)[:5] == [
        ["Les 3 kills proches, en médiane"],
        ["1er œuf pris", "", "4:18", "", "livré à 4:28", ""],
        ["2e œuf pris", "", "4:20", "", "livré à 4:30", ""],
        ["3e œuf pris", "", "4:21", "", "livré à 4:31", ""],
        ["4e œuf pris", "", "4:23", "", "livré à 4:33", ""],
    ]
    assert tip(html, "tip-dm-k1") == (
        "1er œuf pris, kills proches Pris : médiane 4:18, de 4:17 à 4:19 "
        "Livré : médiane 4:28, de 4:27 à 4:29"
    )
    assert 'aria-label="Pris à 4:18, livré à 4:28"' in section(html)


def test_each_pull_says_what_became_of_its_eggs_and_who_was_beside() -> None:
    found = lines(whole())
    start = found.index(["Pull 3, perdu à 4:31"])

    assert found[start + 1:start + 5] == [
        ["haut gauche", "", "4:20", "Emberkin", "livré à 4:32 après la perte", ""],
        ["haut droite", "", "—", "—", "éclos au sol à 4:25", "personne"],
        ["bas gauche", "", "—", "—", "éclos au sol à 4:25",
         "2 joueurs , le premier depuis 11 s"],
        ["bas droite", "", "4:18", "Кириллица", "éclos à 4:31 , porteur mort", ""],
    ]


def test_an_egg_never_taken_or_never_ended_is_said_to_be() -> None:
    found = lines(whole())
    start = found.index(["Pull 1, perdu à 4:17"])

    assert found[start + 1:start + 5] == [
        ["haut gauche", "", "—", "—", "encore au sol à la fin du pull", ""],
        ["haut droite", "", "4:16", "Stonewake", "le journal ne le dit pas après la perte", ""],
        ["bas gauche", "", "—", "—", "encore au sol à la fin du pull", ""],
        ["bas droite", "", "—", "—", "encore au sol à la fin du pull", ""],
    ]


def test_an_egg_whose_corner_is_unknown_says_so_and_nothing_of_who_was_beside() -> None:
    found = lines(whole())
    start = found.index(["Pull 2, perdu à 4:35"])

    assert found[start + 1:start + 5] == [
        ["coin inconnu", "", "4:21", "Emberkin", "livré à 4:30", ""],
        *[["coin inconnu", "", "—", "—", "éclos au sol à 4:25", ""]] * 3,
    ]


def test_a_bar_s_tooltip_names_its_carrier_and_its_moments() -> None:
    html = whole()

    assert tip(html, "tip-dm-3-1") == (
        "Emberkin Premier coup de la coquille à 4:20, dernier à 4:31 "
        "Porté et livré, à 4:32, après la perte"
    )
    assert tip(html, "tip-dm-3-4").endswith("Porté, porteur mort, à 4:31")
    assert tip(html, "tip-dm-1-2").endswith("dernier à 4:22 Fin non lue, après la perte")
    assert 'aria-label="Pris vers 4:20, porté et livré"' in section(html)
    # An egg nobody took has a mark, and no moment of a carry to tell.
    assert 'id="tip-dm-3-2"' not in html
    assert section(html).count('class="dm-mark"') == 5


def test_those_beside_are_named_in_a_tooltip_with_how_far_and_how_long() -> None:
    html = whole()

    assert tip(html, "tip-dm-3-3-b") == (
        "À côté quand il éclot Bríala : 3 yards, là depuis 6 s "
        "Stonewake : 1 yard, là depuis 11 s"
    )
    assert html.count('data-tip="tip-dm-3-3-b"') == 1


def test_every_tooltip_named_is_on_the_page_and_every_one_written_is_named() -> None:
    html = whole()
    named = set(re.findall(r'data-tip="(tip-dm-[^"]+)"', html))
    written = set(re.findall(r'id="(tip-dm-[^"]+)"', html))

    assert named == written
    assert {"tip-dm-taken", "tip-dm-fate", "tip-dm-beside"} <= named


def test_each_track_is_drawn_where_the_view_puts_it() -> None:
    """Row by row: the pull's own hatch line, its bar or mark in the state's colour, the loss."""
    html = section(whole())
    view = build_night_doomscale(NIGHT, {fight_id: fight_id for fight_id in ATTEMPTS})
    assert view.kills is not None

    expected = [
        [
            ("dm-hatch", str(view.kills.hatch_left), ""),
            ("dm-bar dm-kills", str(row.bar.left), str(row.bar.width)),
        ]
        for row in view.kills.rows
    ]
    for pull in view.pulls:
        for egg in pull.rows:
            drawn_here = [("dm-hatch", str(pull.hatch_left), "")]
            if egg.bar is not None:
                drawn_here.append(
                    (f"dm-bar dm-{egg.fate}", str(egg.bar.left), str(egg.bar.width))
                )
            elif egg.mark_left is not None:
                drawn_here.append(("dm-mark", str(egg.mark_left), ""))
            if pull.loss_left is not None:
                drawn_here.append(("dm-loss", str(pull.loss_left), ""))
            expected.append(drawn_here)

    tracks = [
        re.findall(r'<span class="([^"]+)" style="left:([\d.]+)%(?:;width:([\d.]+)%)?"', track)
        for track in re.findall(r'<span class="dm-track">(.*?)</span></td>', html)
    ]
    ticks = re.findall(r'<span style="left:([\d.]+)%">([\d:]+)</span>', html)

    assert len({pull.hatch_left for pull in view.pulls}) > 1
    assert tracks == expected
    assert ticks == [(str(tick.left), tick.clock) for tick in view.ticks]
    # Nothing else of the section has a place of its own.
    assert html.count("left:") == sum(map(len, expected)) + len(ticks)


def test_the_legend_shows_the_marks_the_table_draws() -> None:
    legend = re.search(r'<p class="legend">(.*?)</p>', section(whole()), re.S)
    bare = re.search(r'<p class="legend">(.*?)</p>', section(page(CORNERS_UNKNOWN)), re.S)

    assert legend is not None and bare is not None
    assert [said(each) for each in re.findall(r"<span>(.*?)</span>", legend.group(1))] == [
        "kills proches", "porté et livré", "porté, porteur mort", "fin non lue",
        "éclos au sol", "éclosion des œufs au sol", "perte du pull",
    ]
    assert [said(each) for each in re.findall(r"<span>(.*?)</span>", bare.group(1))] == [
        "porté et livré", "éclos au sol", "éclosion des œufs au sol",
    ]


def test_a_reset_has_no_loss_line_nor_a_key_for_one() -> None:
    drawn = section(page(LOST_WITH_AN_EGG.model_copy(update={"outcome": "reset"})))

    assert "Pull 3, reset à 4:31" in said(drawn)
    assert "dm-loss" not in drawn and "perte du pull</span>" not in drawn


@pytest.mark.parametrize(
    ("pulls", "says"),
    [
        ((TOO_EARLY,), "1 pull de la soirée a vu les œufs, mais était perdu ou arrêté avant"),
        ((LOST_WITH_AN_EGG, TOO_EARLY),
         "1 autre pull de la soirée a vu les œufs, mais était perdu ou arrêté avant"),
        ((TOO_EARLY, TOO_EARLY.model_copy(update={"fight_id": 2})),
         "2 pulls de la soirée ont vu les œufs, mais étaient perdus ou arrêtés avant"),
        ((LOST_WITH_AN_EGG, TOO_EARLY, TOO_EARLY.model_copy(update={"fight_id": 2})),
         "2 autres pulls de la soirée ont vu les œufs, mais étaient perdus ou arrêtés avant"),
        ((), "Aucun pull de la soirée n'a vu ces œufs."),
    ],
    ids=["one", "one more", "some", "some more", "none"],
)
def test_the_pulls_with_no_line_are_counted_in_words(
    pulls: tuple[DoomscalePull, ...], says: str
) -> None:
    found = section(page(*pulls))

    assert says in said(found)
    if pulls:
        assert f"ou qu'ils éclosent {DERIVED}." in found


def test_only_a_table_with_a_pull_of_ours_says_it_goes_past_the_loss() -> None:
    kills_alone = section(page(*KILLS))

    assert "<table" in kills_alone
    for found in (kills_alone, section(page()), section(page(TOO_EARLY))):
        assert "au-delà de la perte" not in said(found)


def test_a_night_with_nothing_to_draw_has_no_table_and_no_tooltip() -> None:
    for html in (page(), page(TOO_EARLY)):
        assert "<table" not in section(html)
        assert "tip-dm-" not in html


def test_without_a_kill_beside_the_section_says_why() -> None:
    html = page(LOST_WITH_AN_EGG)

    assert "Aucun kill de référence à côté : il en faut au moins 3" in said(section(html))
    assert "kills proches" not in said(section(html))
    assert "Aucun kill de référence" not in said(section(whole()))
    # A night with no egg to show still shows how the kills carry theirs.
    assert len(lines(page(*KILLS))) == 5


@pytest.mark.parametrize(
    ("roles", "words"),
    [
        (("tank",) * 4, "4 tanks"),
        ((None,) * 4, "4 joueurs de rôle inconnu"),
        (("healer",) * 4, "4 soigneurs"),
        (("healer", "healer", "damage", "damage"), "2 soigneurs et 2 DPS"),
        (("tank", "healer", "damage", "damage"), "1 tank, 1 soigneur et 2 DPS"),
    ],
    ids=["tanks", "unknown", "healers", "two kinds", "three kinds"],
)
def test_the_carriers_roles_are_named_as_the_raid_names_them(
    roles: tuple[str | None, ...], words: str
) -> None:
    starts = (258_000, 259_000, 260_000, 262_000)
    kills = [
        kill(code, *starts, roles=dict(zip((11, 12, 13, 14), roles, strict=True)))
        for code in ("k1", "k2", "k3")
    ]

    assert f"les porteurs sont le plus souvent {words} (3 kills sur 3)" in said(
        section(page(*kills))
    )


def test_the_method_states_the_rules_with_the_file_s_own_figures() -> None:
    html = said(whole().split('id="methode"')[1])

    for sentence in (
        "deux coups à 2,5 s au plus : il a donc été pris jusqu'à 2,5 s avant",
        "de 5 s avant le premier coup à 0,5 s après, à 40 yards au plus",
        "paraît 3,2 s au plus après le dernier coup",
        "paraît à 0,5 s au plus de la mort du porteur",
        "au plus tard à sa perte, ou quand il n'était pas encore perdu à l'éclosion",
        "éclosent 90,8 s après leur apparition, à 0,2 s près",
        "vieille de 3 s au plus, est à 15 yards au plus du coin",
    ):
        assert sentence in html


@pytest.mark.parametrize("ground", ["--bg", "--panel", "--zebra"])
@pytest.mark.parametrize("theme_index", [0, 1], ids=["light", "dark"])
def test_the_words_that_tell_a_loss_can_be_read(theme_index: int, ground: str) -> None:
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    colour = re.search(r"\.dm-bad{color:([^;}]+)", STYLE.read_text(encoding="utf-8"))
    assert colour is not None

    ink = drawn(colour.group(1), base, theme_index)

    assert contrast(ink, drawn(f"var({ground})", base, theme_index)) >= READS_AT


def test_an_egg_delivered_with_no_carry_has_neither_bar_nor_mark() -> None:
    delivered = Egg(corner="haut gauche", fate=Fate.DELIVERED, ended_ms=HATCH + 9_000)
    html = page(judged(3, delivered))

    assert lines(html)[1:] == [["haut gauche", "", "—", "—", "livré à 4:34", ""]]
    assert "dm-mark" not in section(html)
    assert "dm-delivered" not in section(html)
