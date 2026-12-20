# ABOUTME: The lab's page kit: each macro in French, the theme without a font link, the script.
# ABOUTME: A minimal page built from the kit keeps every rule the core's reports keep.

from pathlib import Path

import pytest

from tests.adapters.render.test_html_invariants import FORBIDDEN_IN_SCRIPT
from tests.lab.page_rules import MEASURING, assert_self_contained
from wowperf.domain.analysis.death_kinds import DeathKind
from wowperf.lab.figures import Badge, Spread
from wowperf.lab.pages.render import PAGES_DIR, environment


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
    assert rendered("{{ kit.badge(b) }}", b=badge) == f'<span class="badge">{word}</span>'


@pytest.mark.parametrize(
    ("kind", "word"),
    [
        (DeathKind.SCRIPTED, "scripté"),
        (DeathKind.ONE_SHOT, "one-shot"),
        (DeathKind.BURST, "burst"),
        (DeathKind.ATTRITION, "usure"),
        (DeathKind.UNJUDGED, "non jugé"),
    ],
)
def test_each_death_kind_has_its_french_name(kind: DeathKind, word: str) -> None:
    assert rendered("{{ kit.kind_label(k) }}", k=kind) == word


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
    assert '<div class="fig1"><b>12</b><span>pulls <span class="badge">mesuré</span></span>' in html


def test_a_spread_figure_states_the_median_and_the_range_or_one_pull_or_nothing() -> None:
    many = Spread(median="2:00", low="1:00", high="5:00", count=3)
    one = Spread(median="2:00", low="2:00", high="2:00", count=1)
    template = '{{ kit.spread_figure(s, "durée", "measured", "aucun pull") }}'

    assert "<b>2:00</b><span>durée, médiane" in rendered(template, s=many)
    assert "de 1:00 à 5:00, sur 3 pulls" in rendered(template, s=many)
    assert "sur un seul pull" in rendered(template, s=one)
    assert "aucun pull" in rendered(template, s=None)
    assert 'class="badge"' in rendered(template, s=None)


def test_a_tooltip_is_written_hidden_around_what_the_page_gives_it() -> None:
    html = rendered('{% call kit.tip("tip-a") %}<b>x</b>{% endcall %}')
    assert html == '<div class="tipc" id="tip-a" role="tooltip" hidden><b>x</b></div>'


def test_a_mark_is_placed_coloured_focusable_and_names_its_tooltip() -> None:
    html = rendered(
        '{{ kit.mark("tip-d1-1", 12.5, k, "<Emberkin>, 0:30", true) }}', k=DeathKind.ONE_SHOT
    )
    assert html == (
        '<span class="dt k-one_shot loss" style="left:12.5%" tabindex="0" role="img" '
        'aria-label="&lt;Emberkin&gt;, 0:30" data-tip="tip-d1-1"></span>'
    )


def test_a_bar_is_as_wide_as_its_share_of_the_largest() -> None:
    html = rendered('{{ kit.bar("Venom Bolt", 50.0, 3) }}')
    assert '<span class="b" style="width:50.0%"></span>' in html
    assert '<span class="v">3</span>' in html


def test_the_theme_loads_no_font_and_colours_every_kind() -> None:
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
    assert "Figtree" not in theme
    assert "url(" not in theme
    for kind in DeathKind:
        assert f".k-{kind.value}{{" in theme


def test_the_script_only_shows_hides_and_places() -> None:
    script = (PAGES_DIR / "tips.js").read_text(encoding="utf-8")
    for forbidden in (*FORBIDDEN_IN_SCRIPT, *MEASURING):
        assert forbidden not in script, forbidden
    assert ".hidden = false" in script
    assert ".hidden = true" in script
    assert "style.left" in script and "style.top" in script


def test_a_page_built_from_the_kit_keeps_every_rule() -> None:
    page = environment().from_string(
        '<!DOCTYPE html><html lang="fr"><head><style>{% include "theme.css" %}</style></head>'
        '<body><div id="x"></div><script>{% include "tips.js" %}</script></body></html>'
    ).render()
    assert_self_contained(page)


def test_every_page_file_ships_beside_the_renderer() -> None:
    names = {path.name for path in Path(PAGES_DIR).iterdir()}
    assert {"theme.css", "tips.js", "kit.html.j2"} <= names
