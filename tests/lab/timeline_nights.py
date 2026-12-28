# ABOUTME: Nights of a damage timeline, built by hand for the tests of its view and of its page.
# ABOUTME: Four pulls of 40 s at most, three kills, and a player for every role and for none.

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from tests.lab.test_night_model import death_facts, night_rows, pull_facts
from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.falls import LabKind
from wowperf.lab.glossary import Glossary
from wowperf.lab.night_model import NightRows, build_night_page
from wowperf.lab.timeline import Sat, Shown, Struck
from wowperf.lab.timeline_model import build_timeline
from wowperf.lab.timeline_rows import Button, Member, TimelineRows
from wowperf.lab.timeline_view import Chart, Pane, Panel, TimelineView

TANK, HEALER, MAGE, NAMESAKE = 11, 12, 13, 14
ROLES: dict[int, str | None] = {TANK: "tank", HEALER: "healer", MAGE: "damage", NAMESAKE: None}
MEMBERS = {
    TANK: Member(name="Stonewake", server="Hyjal", role="tank"),
    HEALER: Member(name="Bríala", server="Hyjal", role="healer"),
    MAGE: Member(name="Emberkin", server="Hyjal", role="damage"),
    NAMESAKE: Member(name="Emberkin", server="Ysondre", role=None),
}
HYMN, DOME, VEIL = 3, 2, 5
REDUCES = frozenset({DOME})
PHASES = {1: "P1", 2: "P2"}
SPELLS = Glossary(reviewed="28/12/2026", spells={900: "Frappe tout le raid."})
BUTTONS = Glossary(spells={HYMN: "Tu soignes tout le raid."})

DEATHS = [
    death_facts(1, 1, 20, player="Emberkin", ability="Blast", ability_id=900),
    death_facts(1, 2, 20, player="Stonewake", ability=None),
    death_facts(1, 3, 39, LabKind.FALL, player="Bríala", ability=None, is_loss=True),
    death_facts(3, 1, 21, player="Emberkin", ability="Blast", ability_id=900),
]
"""Two of the first pull fall at one instant, and the third is lost to a fall."""

LISTED = night_rows(
    pulls=[
        pull_facts(1, start_s=1_000, length_s=45, counted=3, lost_s=40),
        pull_facts(3, start_s=2_000, length_s=40, counted=1, kill=True),
        pull_facts(4, start_s=3_000, length_s=40),
        pull_facts(5, start_s=4_000, length_s=2),
    ],
    deaths=DEATHS,
)
"""The night's own rows. The log skips pull 2, so the page's numbers are not the log's."""


def calm(key: tuple[str, int], seconds: int, blast: int) -> list[Struck]:
    """A pull where vapours burn everyone at every second, a tank is struck now and then, and a
    blast strikes the raid at 20 s and at 23 s."""
    found = [
        Struck(key, who, "Vapors", second, 10_000, 10_000)
        for second in range(seconds) for who in ROLES
    ]
    found += [Struck(key, TANK, "Melee", second, 90_000, 0) for second in range(0, seconds, 2)]
    return found + [
        Struck(key, who, "Blast", second, blast, blast)
        for second in (20, 23) if second < seconds for who in ROLES
    ]


def timeline_rows(kills: int = 3, **changes: Any) -> TimelineRows:
    ours = {
        ("n1", 1): Sat(40_000, ROLES), ("n1", 3): Sat(40_000, ROLES),
        ("n1", 4): Sat(40_000, {who: ROLES[who] for who in (TANK, HEALER, NAMESAKE)}),
        ("n1", 5): Sat(1_500, ROLES),
    }
    theirs = {
        (f"k{n}", 1): Sat(60_000, {21: "tank", 22: "healer", 23: "damage", 24: "damage"})
        for n in range(1, kills + 1)
    }
    return TimelineRows(**{
        "report_code": "n1", "ours": ours, "kills": theirs,
        "struck": tuple(
            hit for key, sat in ours.items() for hit in calm(key, sat.reach_ms // 1_000, 200_000)
            if hit.player in sat.roles
        ),
        "kills_struck": tuple(
            Struck(key, who + 10, source, second, amount, area)
            for key in theirs
            for _, who, source, second, amount, area in calm(key, 40, 100_000)
        ),
        "members": MEMBERS,
        "raid": (
            button(HEALER, HYMN, "Long Hymn", {1: [Shown(10_000, None), Shown(38_000, 8_000)]}),
            button(
                MAGE, DOME, "Grand Dome", {1: [Shown(5_000, 8_000)], 3: [Shown(6_000, 8_000)]},
                held=(1, 3, 5),
            ),
        ),
        "own": (
            button(
                MAGE, VEIL, "Pale Veil", {1: [Shown(0, 6_000, is_before=True)]},
                held=(1, 3, 5), is_raid=False,
            ),
        ),
        "our_presses": {("n1", 1): (5_000, 10_000, 38_000), ("n1", 3): (6_000,)},
        "kill_presses": {key: (21_000,) for key in theirs},
        "phases": {
            1: ((Stage(2), 30_000),), 3: ((Stage(2), 31_000),), 4: ((Stage(2), 32_000),), 5: (),
        },
        "casts": {
            1: {"Blast": (18_000,), "Rare": (1_000,)}, 3: {"Blast": (19_000,)},
            4: {"Blast": (18_000,)},
        },
        "icons": {900: "spell_x.jpg", HYMN: "spell_y.jpg"},
        "spell_ids": {"Blast": (901, 900), "Vapors": (902,), "Melee": (1,)},
        **changes,
    })


def only(rows: TimelineRows, *fights: int) -> TimelineRows:
    """The same night with these pulls alone, their hits and their presses."""
    raid = [
        each.model_copy(update={
            "shown": {pull: shown for pull, shown in each.shown.items() if pull in fights},
            "held": each.held & set(fights),
        })
        for each in rows.raid
    ]
    return rows.model_copy(update={
        "raid": tuple(each for each in raid if each.shown),
        "ours": {key: sat for key, sat in rows.ours.items() if key[1] in fights},
        "struck": tuple(hit for hit in rows.struck if hit.pull[1] in fights),
    })


def button(
    player: int, ability_id: int, name: str, shown: Mapping[int, Sequence[Shown]], *,
    held: Collection[int] = (1, 3, 4, 5), is_raid: bool = True,
) -> Button:
    return Button(
        player=player, ability_id=ability_id, name=name, cooldown_seconds=90, is_raid=is_raid,
        held=frozenset(held), shown={pull: tuple(each) for pull, each in shown.items()},
    )


def timeline_of(
    rows: TimelineRows | None = None, listed: NightRows = LISTED
) -> TimelineView:
    found = build_timeline(
        timeline_rows() if rows is None else rows, build_night_page(listed), listed.deaths,
        REDUCES, PHASES, SPELLS, BUTTONS,
    )
    assert found is not None
    return found


def pane(view: TimelineView, key: str) -> Pane:
    [found] = [each for each in view.panes if each.key == key]
    return found


def chart(view: TimelineView, key: str, scope: str) -> Chart:
    [found] = [each for each in pane(view, key).charts if each.scope == scope]
    return found


def panel(view: TimelineView, tip_id: str) -> Panel:
    [found] = [each for each in view.panels if each.tip_id == tip_id]
    return found
