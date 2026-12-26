# ABOUTME: The lab's page kit: each macro in French, the theme without a font link, the script.
# ABOUTME: A minimal page built from the kit keeps every rule the core's reports keep.

import re
from pathlib import Path

import pytest
from jinja2 import TemplateNotFound

from tests.adapters.render.test_html_invariants import FORBIDDEN_IN_SCRIPT
from tests.contrast import READS_AT, contrast, drawn
from tests.lab.mechanics.marks.mechanic import plug_marks
from tests.lab.page_rules import MEASURING, assert_self_contained
from tests.lab.test_boss_model import LIVES, two_nights
from wowperf.adapters.render.html import BASE_DIR, TEMPLATE_DIR
from wowperf.adapters.render.icons import CDN_BASE, CdnIcons
from wowperf.lab.boss_model import (
    ColumnTone,
    LevelColumn,
    PhaseTag,
    TargetLine,
    build_boss_page,
)
from wowperf.lab.death_classes import DeathClass, classes_found
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Badge, Spread
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.mechanics import MECHANICS
from wowperf.lab.nights import Night, Tone
from wowperf.lab.pages.render import PAGES_DIR, environment, with_icon_rules
from wowperf.lab.reach import Outcome
from wowperf.lab.spell_facts import MobFacts, SpellFacts, mob_tips, spell_tips


def rendered(source: str, **context: object) -> str:
    return environment().from_string('{% import "kit.html.j2" as kit %}' + source).render(
        **context
    )


@pytest.mark.parametrize(
    ("badge", "word"),
    [
        (Badge.MEASURED, "mesuré"),
        (Badge.DERIVED, "dérivé"),
        (Badge.INFERRED, "déduit"),
        (Badge.EXPLORATORY, "exploratoire"),
    ],
)
def test_each_badge_names_its_confidence_in_french(badge: Badge, word: str) -> None:
    assert rendered("{{ kit.badge(b) }}", b=badge) == (
        f'<span class="badge badge-{badge.value}">{word}</span>'
    )


@pytest.mark.parametrize(
    ("ability", "kind", "label"),
    [
        ("Venom Bolt", LabKind.BURST, "Venom Bolt"),
        (None, LabKind.FALL, "aucun coup fatal nommé"),
        (None, LabKind.UNJUDGED, "capacité non nommée"),
        ("<Venom>", LabKind.FALL, "&lt;Venom&gt;"),
    ],
)
def test_a_killing_ability_is_named_or_its_absence_said_for_what_it_is(
    ability: str | None, kind: LabKind, label: str
) -> None:
    assert rendered("{{ kit.ability_label(a, k) }}", a=ability, k=kind) == label


def test_ordinals_and_difficulties_are_written_in_french() -> None:
    assert rendered("{{ kit.ordinal(1) }} {{ kit.ordinal(4) }}") == "1re 4e"
    assert rendered(
        "{{ kit.difficulty(3) }}/{{ kit.difficulty(4) }}/{{ kit.difficulty(5) }}"
        "/{{ kit.difficulty(7) }}"
    ) == "Normal/Héroïque/Mythique/difficulté 7"


def test_the_two_survival_consumables_are_named_in_french_and_others_kept() -> None:
    assert rendered(
        "{{ kit.consumable_label('health potion') }}/{{ kit.consumable_label('healthstone') }}"
        "/{{ kit.consumable_label('Elixir') }}"
    ) == "potion de soins/pierre de soins/Elixir"


def test_a_figure_carries_its_value_its_label_and_its_badge() -> None:
    html = rendered('{{ kit.figure(12, "pulls", "measured") }}')
    assert (
        '<div class="fig1"><b>12</b><span>pulls '
        '<span class="badge badge-measured">mesuré</span></span>'
    ) in html


def test_a_spread_figure_states_the_median_and_the_range_or_one_pull_or_nothing() -> None:
    many = Spread(median="2:00", low="1:00", high="5:00", count=3)
    one = Spread(median="2:00", low="2:00", high="2:00", count=1)
    template = '{{ kit.spread_figure(s, "durée", "measured", "aucun pull") }}'

    assert "<b>2:00</b><span>durée, médiane" in rendered(template, s=many)
    assert "de 1:00 à 5:00, sur 3 pulls" in rendered(template, s=many)
    assert "sur un seul pull" in rendered(template, s=one)
    assert "aucun pull" in rendered(template, s=None)
    assert 'class="badge badge-measured"' in rendered(template, s=None)


def test_an_icon_is_a_class_named_after_its_file_and_none_draws_nothing() -> None:
    address = CdnIcons({900: "spell_x-2.jpg"}).url(900)

    assert rendered("{{ kit.icon(a) }}", a=address) == '<i class="ic i-spell_x-2"></i>'
    assert rendered("{{ kit.icon(a) }}", a=None) == ""


def test_the_style_gains_one_rule_an_icon_drawn_in_the_order_of_their_names() -> None:
    page = (
        "<style>.a{}</style><i class=\"ic i-spell_b\"></i><i class=\"ic i-spell_a\"></i>"
        "<i class=\"ic i-spell_b\"></i> i-spell_c"
    )

    assert with_icon_rules(page) == page.replace(
        "</style>",
        f".i-spell_a{{background-image:url({CDN_BASE}spell_a.jpg)}}\n"
        f".i-spell_b{{background-image:url({CDN_BASE}spell_b.jpg)}}\n</style>",
    )


def test_an_icon_whose_file_has_a_hyphen_gains_its_rule_too() -> None:
    page = with_icon_rules('<style></style><i class="ic i-spell_x-2"></i>')

    assert f".i-spell_x-2{{background-image:url({CDN_BASE}spell_x-2.jpg)}}" in page


def test_a_page_that_draws_no_icon_gains_no_rule() -> None:
    page = "<style>.a{}</style><p>i-spell_a</p>"

    assert with_icon_rules(page) == page


def test_a_tooltip_is_written_hidden_around_what_the_page_gives_it() -> None:
    html = rendered('{% call kit.tip("tip-a") %}<b>x</b>{% endcall %}')
    assert html == '<div class="tipc" id="tip-a" role="tooltip" hidden><b>x</b></div>'


def test_a_mark_is_placed_coloured_focusable_and_names_its_tooltip() -> None:
    html = rendered(
        '{{ kit.mark("tip-d1-1", 12.5, c, "<Emberkin>, 0:30", "#mort-1-1", true) }}',
        c=DeathClass.ONE_SHOT,
    )
    assert html == (
        '<a href="#mort-1-1" class="dt k-one_shot loss" style="left:12.5%" '
        'aria-label="&lt;Emberkin&gt;, 0:30" data-tip="tip-d1-1"></a>'
    )


@pytest.mark.parametrize(
    ("death_class", "name"),
    [
        (DeathClass.SCRIPTED, "Mécanique mortelle"),
        (DeathClass.ONE_SHOT, "One-shot"),
        (DeathClass.UNDER_ONE, "En moins d'1 s"),
        (DeathClass.ONE_TO_THREE, "En 1 à 3 s"),
        (DeathClass.OVER_THREE, "En plus de 3 s"),
        (DeathClass.FALL, "Chute"),
        (DeathClass.UNJUDGED, "Indéterminé"),
    ],
)
def test_each_class_of_death_has_its_name_and_its_rule(
    death_class: DeathClass, name: str
) -> None:
    assert rendered("{{ kit.class_label(c) }}", c=death_class) == name
    assert rendered("{{ kit.class_rule(c) }}", c=death_class).endswith(".")


def test_a_bar_of_classes_is_cut_by_their_counts_each_written_and_named() -> None:
    counts = classes_found([DeathClass.FALL, DeathClass.UNDER_ONE, DeathClass.UNDER_ONE])

    assert rendered('{{ kit.class_bar(c, 50.0, "900") }}', c=counts) == (
        '<span class="sb" style="width:50.0%">'
        '<a href="#les-morts" data-only-type="under_one" data-only-joueur="" data-only-sort="900" '
        'data-only-phase="" class="sg k-under_one" style="flex:2" '
        'aria-label="En moins d\'1 s, 2" data-tip="tip-c-under_one">2</a>'
        '<a href="#les-morts" data-only-type="fall" data-only-joueur="" data-only-sort="900" '
        'data-only-phase="" class="sg k-fall" style="flex:1" aria-label="Chute, 1" '
        'data-tip="tip-c-fall">1</a></span>'
    )


@pytest.mark.parametrize(
    ("figure", "unit", "html"),
    [
        (0, "", '<span class="z">0</span>'),
        ("0,00", "", '<span class="z">0,00</span>'),
        (0, " %", '<span class="z">0 %</span>'),
        (10, "", "10"),
        ("0,41", "", "0,41"),
        (100, " %", "100 %"),
    ],
)
def test_a_figure_of_zero_is_dimmed_and_still_written(
    figure: object, unit: str, html: str
) -> None:
    assert rendered("{{ kit.value(f, u) }}", f=figure, u=unit) == html


def test_a_name_with_a_tooltip_is_marked_and_reached_from_the_keyboard() -> None:
    assert rendered('{{ kit.ask("<Perdus>", "tip-h-lost") }}') == (
        '<span class="q" tabindex="0" data-tip="tip-h-lost">&lt;Perdus&gt;</span>'
    )


def styles() -> list[tuple[str, str]]:
    """Every rule of the base, of the theme and of each mechanic's style, as its selector and
    its body, in the order a page includes them."""
    sheets = [
        BASE_DIR / "base.css",
        PAGES_DIR / "theme.css",
        *(m.pages / "style.css" for m in MECHANICS),
    ]
    text = "".join(sheet.read_text(encoding="utf-8") for sheet in sheets)
    return re.findall(r"([^{}]+)\{([^{}]*)\}", text)


def test_a_header_puts_its_badge_under_its_name_which_may_wrap() -> None:
    """What made the pages' widest tables scroll sideways was a name and its badge on one line
    that could not wrap (design `2026-12-23-lab-readability-design.md` section 3)."""
    header = re.compile(r"\bth\b")
    found = [(selector.strip(), body) for selector, body in styles()]

    assert ("th .badge", "display:block;margin:2px 0 0;padding:0;border:0;font-size:12px;"
            "font-weight:400") in found
    assert not [s for s, body in found if header.search(s) and "white-space" in body]


def test_figures_are_centred_text_is_not_and_every_row_is_told_from_the_next() -> None:
    # A phone's rules come after a wide screen's, so the first body a selector has is the latter's.
    found = {selector.strip(): body for selector, body in reversed(styles())}

    assert found["td.num,th.num"] == "text-align:center;font-variant-numeric:tabular-nums"
    assert "text-align:left" in found["th,td"]
    assert "border-top:1px solid var(--rule)" in found["th,td"]
    assert found["thead"] == "border-bottom:2px solid var(--ink2)"
    assert found["tbody tr:nth-child(even)"] == "background:var(--zebra)"
    assert found["tbody tr[data-tip]:hover td"] == "background:var(--line)"


@pytest.mark.parametrize("sheet", [BASE_DIR / "base.css", PAGES_DIR / "theme.css"])
def test_neither_the_base_nor_the_theme_loads_a_font(sheet: Path) -> None:
    text = sheet.read_text(encoding="utf-8")
    assert "Figtree" not in text
    assert "url(" not in text


CLASS_COLOURS = {
    DeathClass.SCRIPTED: ("--k7", "#6a4ce2", "#9887ef"),
    DeathClass.ONE_SHOT: ("--k2", "#f47230", "#e76624"),
    DeathClass.UNDER_ONE: ("--k1", "#257de0", "#4f97e8"),
    DeathClass.ONE_TO_THREE: ("--k5", "#84b9f3", "#1c63c0"),
    DeathClass.OVER_THREE: ("--k3", "#00b894", "#00a888"),
    DeathClass.FALL: ("--k4", "#f2a600", "#d28e05"),
    DeathClass.UNJUDGED: ("--ink2", "#5b6370", "#a0a7b2"),
}
"""Each class's colour, light and dark, the unknown's being the secondary ink. The six hues were
validated against one another in both themes on 2026-12-23; another is validated again before it
replaces one of these."""


def test_the_classes_are_coloured_as_the_palette_validator_passed_them() -> None:
    palette = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert set(CLASS_COLOURS) == set(DeathClass)
    for death_class, (name, light, dark) in CLASS_COLOURS.items():
        assert f"{name}:light-dark({light},{dark})" in palette
        assert f".k-{death_class.value}{{background:var({name})}}" in theme


@pytest.mark.parametrize("death_class", list(DeathClass))
@pytest.mark.parametrize("theme_index", [0, 1])
def test_a_count_reads_on_the_colour_of_its_class(
    death_class: DeathClass, theme_index: int
) -> None:
    """At least 4.5 to 1, what small text needs: the ink a segment sets for its class, or the
    one every segment shares."""
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
    own = re.search(
        rf"\.sg\.k-{death_class.value}\b[^{{]*{{color:light-dark\((#\w+),(#\w+)\)}}", theme
    )
    shared = re.search(r"\.sg{[^}]*color:(#\w+)", theme)
    assert shared is not None
    ink = own.group(theme_index + 1) if own else shared.group(1)
    ink = "#ffffff" if ink == "#fff" else ink

    assert contrast(ink, CLASS_COLOURS[death_class][theme_index + 1]) >= READS_AT


def test_the_nights_are_coloured_as_the_palette_validator_passed_them() -> None:
    """Magenta for the latest night and green for the one before, validated light and dark
    against each other on 2026-12-20; older nights take the secondary ink. Another colour
    is validated again before it replaces one of these."""
    palette = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert "--n1:light-dark(#ee7fac,#e24d8b)" in palette
    assert "--n2:light-dark(#008a17,#0aac23)" in palette
    for tone, colour in (("latest", "--n1"), ("previous", "--n2"), ("older", "--ink2")):
        assert f".nt-{tone}{{--c:var({colour})}}" in theme


def test_the_kills_are_coloured_as_the_palette_validator_passed_them() -> None:
    """Blue for the kills nearest our level, a paler blue for the fastest of them, validated
    light and dark against the nights' magenta and green and against each other on
    2026-12-21. No other hue of the palette passed."""
    palette = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert "--kr:light-dark(#257de0,#338ced)" in palette
    assert "--kr2:light-dark(#84b9f3,#1757ac)" in palette
    for tone, colour in (("kills", "--kr"), ("fastest", "--kr2")):
        assert f".nt-{tone}{{--c:var({colour})}}" in theme


@pytest.mark.parametrize(
    ("tone", "night", "name"),
    [
        (ColumnTone.LATEST, Night(report_code="b17", label="17/12", tone=Tone.LATEST, link="#"),
         "Nous, 17/12"),
        (ColumnTone.KILLS, None, "Kills proches"),
        (ColumnTone.FASTEST, None, "Les plus rapides"),
    ],
)
def test_a_column_of_the_kills_section_is_named_with_the_swatch_of_its_tone(
    tone: ColumnTone, night: Night | None, name: str
) -> None:
    column = LevelColumn(tone=tone, night=night, pulls=5)

    assert rendered("{{ kit.column_label(c) }}", c=column) == (
        f'<span class="nl nt-{tone.value}"><i class="sw"></i>{name}</span>'
    )
    assert rendered("{{ kit.column_name(c) }}", c=column) == name


@pytest.mark.parametrize("tone", list(Tone))
def test_a_night_is_named_with_the_swatch_of_its_tone(tone: Tone) -> None:
    night = Night(report_code="a16", label="16/12", tone=tone, link="#")

    assert rendered("{{ kit.night_label(n) }}", n=night) == (
        f'<span class="nl nt-{tone.value}"><i class="sw"></i>16/12</span>'
    )


@pytest.mark.parametrize(
    ("phase", "label"),
    [
        (PhaseTag(phase_id=2, name="Stage Two"), "Stage Two"),
        (PhaseTag(phase_id=9, name=None), "phase inconnue"),
        (PhaseTag(phase_id=None, name=None), "sans phase"),
    ],
)
def test_a_phase_is_named_or_its_absence_said_for_what_it_is(
    phase: PhaseTag, label: str
) -> None:
    assert rendered("{{ kit.phase_label(p) }}", p=phase) == label


@pytest.mark.parametrize(
    ("role", "label"),
    [("tank", "Tanks"), ("healer", "Soigneurs"), ("damage", "DPS"), (None, "Rôle inconnu")],
)
def test_each_role_has_its_french_heading(role: str | None, label: str) -> None:
    assert rendered("{{ kit.role_label(r) }}", r=role) == label


@pytest.mark.parametrize(
    ("outcome", "label"),
    [(Outcome.LOST, "perdu"), (Outcome.RESET, "reset"), (Outcome.KILL, "kill")],
)
def test_each_outcome_has_its_french_name(outcome: Outcome, label: str) -> None:
    assert rendered("{{ kit.outcome_label(o) }}", o=outcome) == label


def test_a_lost_pull_s_dot_is_placed_coloured_focusable_and_names_its_pull() -> None:
    wall = build_boss_page(two_nights()).wall
    html = rendered("{{ kit.dot_strip(r, rules) }}", r=wall.dots[0], rules=wall.rules)

    assert html.startswith('<span class="dtrk" style="height:12px">')
    assert (
        '<span class="nd nt-previous" style="left:40.0%;top:0px" tabindex="0" role="img" '
        'aria-label="16/12, pull 1, perdu à 2:00, Stage One" data-tip="tip-n0-p1"></span>'
    ) in html


def test_the_small_multiples_draw_every_pull_shaped_by_its_outcome() -> None:
    wall = build_boss_page(two_nights()).wall
    html = rendered("{{ kit.multiples(p, rules) }}", p=wall.panels, rules=wall.rules)

    assert html.count('<figure class="smp">') == 2
    assert html.count('class="mp o-lost nt-previous"') == 2
    assert html.count('class="mp o-reset nt-previous"') == 1
    assert html.count('class="mp o-lost nt-latest"') == 1
    assert html.count('class="mp o-kill nt-latest"') == 1


def test_the_line_chart_draws_a_line_per_night_and_a_hover_strip_per_second() -> None:
    wall = build_boss_page(two_nights()).wall
    html = rendered(
        "{{ kit.line_chart(l, s, r) }}", l=wall.survival, s=wall.strips, r=wall.rules
    )

    assert 'viewBox="0 0 100 100" preserveAspectRatio="none"' in html
    assert html.count('<polyline class="cv nt-') == 2
    assert html.count('<span class="xh" ') == 300
    assert 'data-tip="tip-s0"' in html and 'data-tip="tip-s299"' in html


def test_the_script_only_shows_hides_and_places() -> None:
    script = (BASE_DIR / "tips.js").read_text(encoding="utf-8")
    for forbidden in (*FORBIDDEN_IN_SCRIPT, *MEASURING):
        assert forbidden not in script, forbidden
    assert ".hidden = false" in script
    assert ".hidden = true" in script
    assert "style.left" in script and "style.top" in script


def test_the_script_shows_every_panel_a_host_names_in_the_order_named() -> None:
    script = (BASE_DIR / "tips.js").read_text(encoding="utf-8")

    assert '.split(" ").forEach(function (name, place)' in script
    assert "tip.style.order = place" in script


def test_the_script_places_the_box_and_never_a_panel() -> None:
    script = (BASE_DIR / "tips.js").read_text(encoding="utf-8")

    assert 'document.querySelector(".tips")' in script
    for placed in ("style.left", "style.top", "style.transform", "classList"):
        owners = set(re.findall(rf"(\w+)\.{re.escape(placed)}", script))
        assert owners == {"box"}, placed


def test_a_tooltip_too_big_for_its_side_of_the_pointer_slides_back_into_the_window() -> None:
    """A percentage in translate() is the tooltip's own size, so the browser holds its four
    edges inside the window and the script measures nothing."""
    script = (BASE_DIR / "tips.js").read_text(encoding="utf-8")

    assert '"max(-100%," + -at + "px)"' in script
    assert '"min(0px,100" + side + " - " + at + "px - 100%)"' in script
    assert 'slide(x, leftward, "vw") + "," + slide(y, upward, "vh")' in script


def test_a_tooltip_keeps_its_width_beside_the_window_s_edge() -> None:
    """A fixed box left to itself shrinks to the room on its right: at the right edge, a column
    one word wide and taller than the window."""
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    [box] = re.findall(r"^\.tips\{(.*?)\}", base, flags=re.M)

    assert {"width:max-content", "max-width:300px"} <= set(box.split(";"))


def test_the_box_is_what_is_placed_and_a_panel_is_in_the_flow_inside_it() -> None:
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    [box] = re.findall(r"^\.tips\{(.*?)\}", base, flags=re.M)
    [tip] = re.findall(r"^\.tipc\{(.*?)\}", base, flags=re.M)

    assert {"position:fixed", "pointer-events:none", "display:grid", "gap:4px"} <= set(
        box.split(";")
    )
    assert not re.search(r"(?:^|;)(?:position|left|top|z-index|width|max-width):", tip)
    assert "\n.tips.foot{" in base and ".tipc.foot" not in base


def test_a_tooltip_is_a_panel_of_the_page_s_colour_with_a_border_and_a_shadow() -> None:
    """Not the page's colours inverted: the panel the owner took on 2026-12-25, for every
    page (design `2026-12-25-common-page-base-design.md` section 3)."""
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    [tip] = re.findall(r"^\.tipc\{(.*?)\}", base, flags=re.M)

    assert {
        "background:var(--panel)",
        "color:var(--ink)",
        "border:1px solid var(--rule)",
        "box-shadow:0 6px 20px rgba(0,0,0,.45)",
    } <= set(tip.split(";"))


def test_a_badge_is_a_pill_in_the_colour_of_its_level_and_an_exploratory_one_stays_grey() -> None:
    """The word and the outline take the level's colour, so a level is read without reading the
    word. The palette's own hues are too pale for a word on a white page: each level has a
    darker one there."""
    found = {selector.strip(): body for selector, body in styles()}

    assert "color:var(--ink2);border:1px solid var(--line);border-radius:999px" in found[".badge"]
    assert found[".badge-measured"] == "color:var(--good-text);border-color:currentColor"
    assert found[".badge-derived"] == "color:var(--k1-text);border-color:currentColor"
    assert found[".badge-inferred"] == "color:var(--k4-text);border-color:currentColor"
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    assert "--good-text:light-dark(#08801c,var(--good));" in base
    assert "--k1-text:light-dark(#1a66bd,var(--k1));" in base
    assert "--k4-text:light-dark(#9a6700,var(--k4));" in base
    assert ".badge-exploratory" not in found


@pytest.mark.parametrize(
    ("level", "ground"),
    [
        ("measured", "--bg"), ("measured", "--panel"), ("measured", "--zebra"),
        ("derived", "--bg"), ("derived", "--panel"), ("derived", "--zebra"),
        ("inferred", "--bg"), ("inferred", "--panel"),
    ],
)
@pytest.mark.parametrize("theme_index", [0, 1])
def test_a_badge_s_word_reads_on_the_ground_it_is_written_on(
    level: str, ground: str, theme_index: int
) -> None:
    """At least 4.5 to 1, what small text needs, on the page, on a panel and on a shaded row.
    One pair is left out: the amber of the light theme is at 4.496 to 1 on a shaded row."""
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    colour = re.search(rf"\.badge-{level}{{color:([^;]+);", base)
    assert colour is not None
    ink = drawn(colour.group(1), base, theme_index)

    assert contrast(ink, drawn(f"var({ground})", base, theme_index)) >= READS_AT


def test_a_rule_is_in_the_base_or_in_the_theme_and_never_in_both() -> None:
    """But for `:root`: the theme declares there the hues only the lab draws with."""

    def selectors(sheet: Path) -> set[str]:
        text = re.sub(r"@media[^{]*\{", "", sheet.read_text(encoding="utf-8"))
        return {selector.strip() for selector, _ in re.findall(r"([^{}]+)\{([^{}]*)\}", text)}

    assert selectors(BASE_DIR / "base.css") & selectors(PAGES_DIR / "theme.css") == {":root"}


@pytest.mark.parametrize("page", ["night.html.j2", "boss.html.j2", "player.html.j2"])
def test_a_page_s_style_starts_with_the_base_then_the_theme(page: str) -> None:
    """A later sheet may restate a rule of the base, and the later one must be the one kept."""
    source = (PAGES_DIR / page).read_text(encoding="utf-8")
    style = source[source.index("<style>"):source.index("</style>")]

    assert re.findall(r'{% include "([^"]+)" %}', style)[:2] == ["base/base.css", "theme.css"]


def test_no_mechanic_is_named_as_the_base_s_folder() -> None:
    """A mechanic's templates are named after it, `eggs/style.css`, and its folder is asked
    first: one named `base` would hide the stylesheet every page starts with."""
    assert "base" not in {mechanic.name for mechanic in MECHANICS}


def test_a_page_built_from_the_kit_keeps_every_rule() -> None:
    page = environment().from_string(
        '<!DOCTYPE html><html lang="fr"><head><style>{% include "base/base.css" %}'
        '{% include "theme.css" %}</style></head>'
        '<body><div id="x"></div><script>{% include "base/tips.js" %}</script></body></html>'
    ).render()
    assert_self_contained(page)


def test_every_page_file_ships_beside_the_renderer() -> None:
    names = {path.name for path in Path(PAGES_DIR).iterdir()}
    assert {"theme.css", "kit.html.j2"} <= names


@pytest.mark.parametrize(
    "name",
    [
        "report.css.j2",
        "report.js.j2",
        "_macros.html.j2",
        "base/../report.css.j2",
        "tips.js",
        "base.css",
    ],
)
def test_a_lab_page_can_name_the_base_and_nothing_else_of_the_core(name: str) -> None:
    """The base is the one folder the two stacks share, and it is named in full: a page of
    the lab that included a template of the core would tie the two together unseen, since
    the import boundaries read Python only."""
    lab = environment()

    assert lab.get_template("base/base.css") and lab.get_template("base/tips.js")
    with pytest.raises(TemplateNotFound):
        lab.get_template(name)


def test_the_base_s_two_files_are_all_a_lab_page_can_reach_in_the_core_s_folder() -> None:
    """Read from what the loader lists, so that a way into the core under any name shows."""
    lab = environment()
    assert lab.loader is not None
    core = TEMPLATE_DIR.resolve()
    reached = {
        name
        for name in lab.list_templates(extensions=["css", "js", "j2"])
        if Path(str(lab.loader.get_source(lab, name)[1])).resolve().is_relative_to(core)
    }

    assert reached == {"base/base.css", "base/tips.js"}


def test_the_lab_s_environment_is_made_once_for_the_same_mechanics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An environment keeps the templates it compiled, so one is made for each list of
    mechanics and not for each page: a mechanic plugged in is still seen, and one taken out
    again gives back the first."""
    shipped = environment()

    assert environment() is shipped
    with monkeypatch.context() as plugged:
        plug_marks(plugged)
        assert environment().get_template("marks/style.css")
        assert environment() is environment()
    assert environment() is shipped


def narrow_rules() -> str:
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
    return "".join(re.findall(r"@media\(max-width:600px\)\{(.*)\}", theme))


def test_on_a_narrow_screen_each_phase_name_takes_a_line_of_its_own() -> None:
    narrow = narrow_rules()

    assert ".rls{height:auto!important}" in narrow
    assert ".rl{position:relative;display:block;width:max-content;top:auto!important}" in narrow


def test_on_a_narrow_screen_the_first_tick_keeps_clear_of_the_y_labels() -> None:
    assert ".ticks span:first-child{transform:none}" in narrow_rules()


def test_on_a_narrow_screen_every_other_tick_is_hidden() -> None:
    assert ".ticks span:nth-child(even){display:none}" in narrow_rules()


def test_on_a_narrow_screen_only_the_empty_right_hand_cells_are_hidden() -> None:
    narrow = narrow_rules()

    assert ".wl>.r{display:none}" not in narrow
    assert ".wl>.r:empty{display:none}" in narrow
    assert ".wl>.r:not(:empty){grid-column:2;white-space:normal}" in narrow


def test_on_a_narrow_screen_a_lane_s_loss_text_sits_above_the_line_closing_its_own_pull() -> None:
    narrow = narrow_rules()

    assert ".wl.lane .ln{border-bottom:0}" in narrow
    assert ".wl.lane{border-bottom:1px solid var(--line);padding-bottom:2px}" in narrow


@pytest.mark.parametrize(
    ("name", "shared", "label"),
    [
        ("Blightscale Rawling", False, "Blightscale Rawling"),
        ("Ula'tek", True, "Ula&#39;tek (900801)"),
        (None, False, "PNJ sans nom"),
    ],
)
def test_an_enemy_type_is_named_with_its_game_id_where_another_type_bears_the_name(
    name: str | None, shared: bool, label: str
) -> None:
    kind = TargetLine(game_id=900_801, name=name, part_of_boss=False, shares_name=shared, cells=())

    assert rendered("{{ kit.add_label(k) }}", k=kind) == label


def test_a_spread_in_a_sentence_is_its_value_or_its_median_and_range() -> None:
    one = Spread(median="0:11", low="0:11", high="0:11", count=1)
    many = Spread(median="2,5", low="2", high="3", count=2)

    assert rendered("{{ kit.spread_text(s) }}", s=one) == "0:11"
    assert rendered("{{ kit.spread_text(s) }}", s=many) == "médiane 2,5, de 2 à 3"


def test_the_lane_chart_draws_a_lane_per_pull_a_bar_per_add_and_each_loss() -> None:
    lanes = build_boss_page(two_nights(adds=LIVES)).adds.types[0].lanes
    html = rendered("{{ kit.lane_chart(l) }}", l=lanes)

    assert html.count('<div class="wl lane">') == 5
    assert html.count('<span class="ab ') == 8
    assert (
        '<span class="ab nt-previous" style="left:13.33%;width:4.0%;top:0px" '
        'data-tip="tip-a0-n0-p1-0"></span>'
    ) in html
    assert '<span class="ln" style="height:12px"><span class="lx" style="left:40.0%">' in html
    assert html.count('class="lx"') == 3
    assert "<span>16/12 · pull 1</span>" in html
    assert '<span class="r">perdu à 2:00</span>' in html
    # A bar is the hover target under the pointer and takes no tab stop: its figures
    # reach the pointer alone, as the crosshair's per-second shares do.
    assert "tabindex" not in html


def test_a_lane_s_bars_sit_on_it_in_their_night_s_colour_and_its_loss_is_a_solid_line() -> None:
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert ".ln{position:relative;display:block;border-bottom:1px solid var(--line)}" in theme
    assert ".ab{position:absolute;height:4px;min-width:2px;background:var(--c)}" in theme
    assert ".lx{position:absolute;top:0;bottom:0;width:0;border-left:2px solid var(--ink)}" in theme


@pytest.mark.parametrize(
    ("share", "high_share", "over_time", "said"),
    [
        (39.6, 56.2, False, "Un coup direct prend 40 % d'une vie en médiane, et au moins 56 % "
                            "une fois sur dix"),
        (39.6, 99.6, False, "Un coup direct prend 40 % d'une vie en médiane, et une vie entière "
                            "une fois sur dix"),
        (3_463.0, 3_880.0, False, "Un coup direct prend une vie entière en médiane"),
        (4.0, 6.0, True, "Un coup direct prend 4 % d'une vie en médiane, et au moins 6 % "
                         "une fois sur dix<br>Blesse aussi sur la durée"),
        # Only over time, or direct hits whose victim's life the log never carries.
        (None, None, True, "Blesse sur la durée"),
    ],
)
def test_a_spell_s_tooltip_says_what_a_hit_takes_of_a_life(
    share: float | None, high_share: float | None, over_time: bool, said: str
) -> None:
    facts = SpellFacts(
        ability_id=900, icon=None, casters=(), over_time=over_time, share=share,
        high_share=high_share,
    )
    tips = spell_tips({900: "Venom Bolt"}, [facts], [], NO_GLOSSARY)

    assert rendered("{{ kit.spell_tips(s, 'cette soirée') }}", s=tips) == (
        '<div class="tipc" id="tip-spell-900" role="tooltip" hidden>'
        f"<b>Venom Bolt</b> · dérivé, sur cette soirée<br>{said}</div>"
    )


def test_one_death_and_one_add_are_said_in_the_singular() -> None:
    spells = spell_tips({900: "Venom Bolt"}, [], [(900, DeathClass.ONE_SHOT)], NO_GLOSSARY)
    mobs = mob_tips(
        {7: "Blightscale Wretch"},
        [MobFacts(game_id=7, arrived=1, pulls=1, first_ms=3_000, ability="Fester Burst",
                  ability_deaths=1)],
        NO_GLOSSARY,
    )

    assert rendered("{{ kit.spell_tips(s, 'cette soirée') }}", s=spells).endswith(
        "<br>1 mort comptée<br>One-shot : 1</div>"
    )
    assert rendered("{{ kit.mob_tips(m, 'nos soirées') }}", m=mobs) == (
        '<div class="tipc" id="tip-mob-7" role="tooltip" hidden><b>Blightscale Wretch</b>'
        " · dérivé, sur nos soirées"
        "<br>1 arrivé avant la perte, sur 1 pull<br>Première vague à 0:03, en médiane"
        "<br>Aucun tué avant la perte<br>Tue surtout avec Fester Burst : 1 mort</div>"
    )


def test_a_spell_and_a_monster_with_their_sentence_alone_have_no_badge_and_no_scope() -> None:
    words = Glossary(reviewed="23/12/2026", spells={900: "Un trait."}, npcs={7: "Un œuf."})
    spells = spell_tips({900: "Venom Bolt"}, [], [], words)
    mobs = mob_tips({7: "Blightscale Wretch"}, [], words)

    assert rendered("{{ kit.spell_tips(s, 'nos soirées') }}", s=spells) == (
        '<div class="tipc" id="tip-spell-900" role="tooltip" hidden>'
        "<b>Venom Bolt</b><br>Un trait.</div>"
    )
    assert rendered("{{ kit.mob_tips(m, 'nos soirées') }}", m=mobs) == (
        '<div class="tipc" id="tip-mob-7" role="tooltip" hidden>'
        "<b>Blightscale Wretch</b><br>Un œuf.</div>"
    )
