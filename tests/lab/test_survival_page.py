# ABOUTME: The survival's section as drawn: what each state says, and that it names nobody else.
# ABOUTME: Read as text, tags aside; the last test writes the page from a whole database.

from pathlib import Path
from typing import Any

import pytest

from tests.lab.player_page import (
    BARRIER,
    BLOCK,
    VENOM,
    cycle,
    facts,
    html_of,
    lived,
    mate,
    measured,
    other,
    ours,
    own_death,
    page_of,
    peer,
    presses_of,
    survival,
    tool,
    touches,
)
from tests.lab.rows import ability, death, put, state, taken
from tests.lab.test_player_page import drawn, read
from tests.lab.test_survival_rows import EARLIER, KILL, TONIGHT, deadly, kills, night
from wowperf.domain.analysis.recap import COOLDOWN, READY, UNJUDGED, UNSEEN
from wowperf.lab.player import write_player_page
from wowperf.lab.store import connect
from wowperf.lab.survival import Fell


def beside(others: int, crowd: int, kills: int = 50, **changes: Any) -> str:
    """The page of a raider beside so many others of the raid, and so many players of the
    kills."""
    page = page_of(
        facts([lived(ours(1))], kills=kills, **changes),
        survived=survival(
            mates=[lived(mate(12 + n)) for n in range(others)],
            role_peers=[lived(other(n)) for n in range(crowd)],
        ),
    )
    return read(html_of(page))


@pytest.mark.parametrize(
    ("others", "crowd", "role", "said"),
    [
        (3, 9, "damage", "À côté des 3 autres DPS du raid, qui ont joué au moins la moitié de tes "
         "pulls de cette soirée. À côté aussi des 9 DPS des 50 kills les plus proches, "
         "additionnés."),
        (3, 9, "healer", "À côté des 3 autres soigneurs du raid"),
        (1, 9, "tank", "Pas de comparaison avec le raid : un seul autre tank a joué au moins la "
         "moitié de tes pulls de cette soirée, et il en faut 3."),
        (0, 9, "tank", "aucun autre tank n'a joué"),
        (2, 9, "healer", "seulement 2 autres soigneurs ont joué"),
        (3, 2, "damage", "Pas de comparaison avec les kills : 2 DPS dans les 50 les plus proches, "
         "et il en faut 3."),
        (3, 0, "healer", "Pas de comparaison avec les kills : aucun soigneur dans les 50"),
        (3, 0, None, "Le journal ne donne pas ton rôle : il n'y a personne à mettre à côté de "
         "toi."),
    ],
)
def test_the_section_says_beside_whom_it_is_read_or_why_beside_no_one(
    others: int, crowd: int, role: str | None, said: str
) -> None:
    assert said in beside(others, crowd, role=role)


def test_with_no_kill_the_raid_stays_beside_the_raider() -> None:
    text = beside(3, 0, kills=0)

    assert "À côté des 3 autres DPS du raid" in text
    assert "Le labo n'a pas assez de kills d'autres guildes à mettre à côté" in text
    assert "Un kill est un pull où peu de joueurs meurent" not in text


def test_beside_the_kills_alone_nothing_is_said_to_be_beside_them_too() -> None:
    assert "il en faut 3. À côté des 9 tanks des 50 kills" in beside(1, 9, role="tank")


def test_a_defensive_s_tooltip_is_of_the_specialisation_and_a_hit_s_of_the_role() -> None:
    page = page_of(
        facts([lived(ours(1))], [lived(peer(n)) for n in range(4)]),
        cycle(casts=presses_of(ours(1), 1, BLOCK)),
        survival(role_peers=[lived(other(n)) for n in range(5)]),
    )
    text = read(html_of(page))

    assert "Mages Givre des kills proches, 4 ensemble : 0,0" in text
    assert "Les DPS des kills, 5 ensemble : 0,0" in text


def test_a_night_without_a_death_says_so_and_lists_none() -> None:
    text = read(drawn(facts([lived(ours(1)), lived(ours(2))])))

    assert "aucune mort en 2 pulls" in text
    assert "De quoi tu meurs" not in text and "Chaque mort de la soirée" not in text


def test_each_death_is_a_line_with_what_was_left() -> None:
    survived = survival(
        deaths=[Fell(ours(n), 50_000, VENOM) for n in (1, 2, 3, 4)],
        own=[
            own_death(1, defensives=(tool(BLOCK, READY),),
                      consumables=(tool("healthstone", READY, 1),)),
            own_death(2, defensives=(tool(BLOCK, UNSEEN), tool(BARRIER, COOLDOWN))),
            own_death(3, defensives=(tool(BLOCK, COOLDOWN),)),
            own_death(4, ability_id=None, defensives=(tool(BLOCK, UNJUDGED),)),
        ],
    )
    html = html_of(page_of(facts([lived(ours(n)) for n in range(1, 5)]), None, survived))
    text = read(html)

    assert 'href="https://www.warcraftlogs.com/reports/tonight#fight=2">2</a>' in html
    assert "1 0:50 P1 Venom Bolt En moins d'1 s, 3 coups en 0,8 s prêt : Ice Block prête : " \
        "pierre de soins 2 0:50" in text
    assert "pas touché du pull : Ice Block 3 0:50" in text
    assert "aucun défensif 4 0:50" in text
    assert "aucun coup fatal nommé" in text
    assert "défensifs : le journal ne permet pas de le dire" in text


def test_what_was_left_at_a_death_is_badged_as_the_night_page_badges_it() -> None:
    """Ready supposes a base cooldown no talent shortens, which the log cannot confirm."""
    survived = survival(
        deaths=[Fell(ours(1), 50_000, VENOM)],
        own=[own_death(1, defensives=(tool(BLOCK, READY),))],
    )
    text = read(html_of(page_of(facts([lived(ours(1))]), None, survived)))

    assert "Comment dérivé Ce qu'il te restait déduit" in text


def test_a_defensive_says_how_often_it_is_pressed_and_by_how_many_peers() -> None:
    page = page_of(
        facts([lived(ours(1))], [lived(peer(n)) for n in range(4)]),
        cycle(casts=[
            *presses_of(ours(1), 2, BLOCK),
            *(row for n in range(2) for row in presses_of(peer(n), 1, BARRIER)),
        ]),
    )
    text = read(html_of(page))

    assert "À côté des 4 Mages Givre des kills proches, additionnés" in text
    assert "Ice Block recharge 4 min, pressé par aucun des 4 pairs 12,0 2 appuis 0,0" in text
    assert "Ice Barrier recharge 25 s, pressé par 2 des 4 pairs 0,0 jamais pressé" in text


def test_no_defensive_and_no_hit_are_said_in_their_place() -> None:
    text = read(drawn(facts([lived(ours(1))])))

    assert "Aucun des défensifs que l'outil connaît pour ta spécialisation n'a été pressé" in text
    assert "de ton vivant, ni par toi, ni par la moitié des pairs" not in text
    assert "de ton vivant, ni par toi, ni par la moitié des pairs" in read(
        drawn(facts([lived(ours(1))], [lived(peer(n)) for n in range(4)]))
    )
    assert "Aucune capacité n'a tué assez souvent le raid" in text


def test_what_touches_the_raider_is_counted_and_a_phase_too_short_is_said() -> None:
    page = page_of(
        facts([lived(ours(1))]),
        survived=survival(
            abilities=[measured(), measured(phase_id=2)],
            contacts={(1, VENOM): [
                *touches(ours(1), 2, before=50.0), *touches(ours(1), 1), *touches(ours(1), 1,
                                                                                  before=None),
            ]},
        ),
    )
    text = read(html_of(page))

    assert "Venom Bolt, P1 24,0 4 coups — — 2 sur 3 — —" in text
    assert "Venom Bolt, P2 — moins de 10 secondes en vie dans la phase — — — — —" in text


def test_the_page_and_its_file_name_no_one_else(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    try:
        night(con, TONIGHT, 1)
        kills(con)
        deadly(con)
        put(
            con, "death_kinds", death(1, 11, 9, 30_000, report_code=TONIGHT),
            death(1, 12, 10, 31_000, report_code=TONIGHT), death(1, 21, 1, 9_000, report_code=KILL),
        )
        put(
            con, "death_defensives",
            state(1, 11, 30_000, "Ironbark", "ready", report_code=TONIGHT, grp="external",
                  owner_id=14),
        )
        for seq, (code, target) in enumerate(
            [(TONIGHT, 11), (TONIGHT, 12), (TONIGHT, 13), (KILL, 21)]
        ):
            put(con, "damage_taken", taken(1, seq, 10_000, target, 100, report_code=code))
    finally:
        con.close()

    written = write_player_page(database, "Emberkin", None, None, tmp_path / "out")

    html = written.path.read_text(encoding="utf-8")
    assert "Venom Bolt, P1" in read(html) and "À côté des 3 DPS des 3 kills" in read(html)
    for name in ("Stonewake", "Bríala", "Кириллица"):
        assert name not in html and name not in written.measures.read_text(encoding="utf-8")


def test_what_killed_on_an_earlier_night_has_its_tooltip_too(tmp_path: Path) -> None:
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    try:
        for day, code in enumerate((EARLIER, TONIGHT), start=1):
            night(con, code, day)
            put(con, "abilities", {**ability(77, "Ember Rain"), "report_code": code})
        put(
            con, "death_kinds",
            {**death(1, 11, 1, 9_000, report_code=EARLIER), "killing_ability_id": 77},
        )
        put(con, "damage_taken", {**taken(1, 1, 10_000, 12, 100, report_code=TONIGHT),
                                  "ability_id": 77})
    finally:
        con.close()

    html = write_player_page(database, "Emberkin", None, None, tmp_path / "out").path.read_text(
        encoding="utf-8"
    )

    assert 'data-tip="tip-spell-77"' in html and 'id="tip-spell-77"' in html
