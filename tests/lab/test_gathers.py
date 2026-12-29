# ABOUTME: What a boss's file says of the circles: how many shared a blow, and who was outside one.
# ABOUTME: The shipped figures of Ula'tek are read back on the blows its logs hold.

from typing import Any

import pytest

from wowperf.lab.boss_data import BossDataError
from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
from wowperf.lab.gathers import NO_GATHERS, Gathers, Shelter, Soak, gathers

SOAK = {"cast": 501, "hit": 601, "empty": 1_000, "step_percent": 5, "most": 8}
SHELTER = {"cast": 502, "hit": 502}
TABLE: dict[str, Any] = {
    "verified": "2026-12-29", "difficulties": [5], "soaks": [SOAK], "shelters": [SHELTER],
}
ULATEK = 3492


def test_a_table_gives_each_circle_by_its_cast() -> None:
    assert gathers("here", TABLE) == Gathers(
        difficulties=(5,),
        soaks={501: Soak(cast=501, hit=601, empty=1_000, step_percent=5, most=8)},
        shelters={502: Shelter(cast=502, hit=502)},
    )


@pytest.mark.parametrize(
    ("amount", "players"),
    [(1_000, 0), (950, 1), (600, 8), (612, 8), (588, 8), (625, None), (550, None), (1_050, None)],
)
def test_a_blow_says_how_many_shared_it_where_it_falls_on_a_whole_number(
    amount: int, players: int | None
) -> None:
    assert gathers("here", TABLE).soaks[501].shared_by(amount) == players


@pytest.mark.parametrize(
    ("changes", "said"),
    [
        ({"verified": "yesterday"}, "verified must be a date"),
        ({"difficulties": []}, "difficulties must be a list"),
        ({"more": 1}, "more is read by nothing"),
        ({"soaks": 3}, "soaks must be a list of tables"),
        ({"soaks": [{**SOAK, "more": 1}]}, "here, soak 1: more is read by nothing"),
        ({"soaks": [{**SOAK, "hit": 0}]}, "here, soak 1: hit must be a positive whole number"),
        ({"soaks": [{**SOAK, "empty": 1.5}]}, "here, soak 1: empty must be a positive"),
        ({"soaks": [{**SOAK, "step_percent": 13}]}, "here, soak 1: step_percent must be a share"),
        ({"shelters": [{"cast": 502}]}, "here, shelter 1 has no hit"),
        ({"shelters": [{**SHELTER, "cast": 501}]}, "501 is there twice"),
    ],
)
def test_a_table_the_lab_cannot_apply_is_refused(changes: dict[str, Any], said: str) -> None:
    with pytest.raises(BossDataError, match=said):
        gathers("here", {**TABLE, **changes})


def test_a_table_that_lacks_a_field_is_refused() -> None:
    with pytest.raises(BossDataError, match="here has no soaks"):
        gathers("here", {name: each for name, each in TABLE.items() if name != "soaks"})


def test_ulateks_tail_strikes_with_the_nine_blows_its_logs_hold() -> None:
    [soak] = load_boss_rules().gathers_for(ULATEK, 5).soaks.values()

    # The nine sizes of 606 blows, read on the lab's base on 2026-12-29.
    seen = (733_397, 696_727, 660_057, 623_387, 586_717, 550_047, 513_377, 476_708, 440_038)
    assert [soak.shared_by(amount) for amount in seen] == list(range(9))


def test_a_boss_or_a_difficulty_without_the_table_has_no_circle() -> None:
    assert load_boss_rules().gathers_for(ULATEK, 4) == NO_GATHERS
    assert NO_BOSS_RULES.gathers_for(ULATEK, 5) == NO_GATHERS
