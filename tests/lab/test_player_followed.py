# ABOUTME: A raider's note from one night to the next, over a whole database and its files.
# ABOUTME: What it follows keeps its row, its verdict and its key, and whom it may not name.

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import ability, fight, player, put, reach, taken, window
from tests.lab.test_player_page import read
from tests.lab.test_survival_rows import DAY, EARLIER, TONIGHT, VENOM, deadly, night
from wowperf.lab.notes import NoteError
from wowperf.lab.player import PlayerPageFile, write_player_page
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

AWAY = "n1b"
"""A night of the raid's between the two, which the raider missed."""
FROST, FROST_FIRST = 500, 499
PULLS = 6


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def seed(con: Connection) -> None:
    """The night before, the raider presses Frostbolt thrice a pull and Venom Bolt, which kills
    five times, hits them each time. Tonight, neither."""
    night(con, EARLIER, 1, pulls=PULLS)
    night(con, TONIGHT, 3, pulls=PULLS)
    deadly(con, EARLIER)
    put(con, "abilities", {**ability(FROST, "Frostbolt"), "report_code": EARLIER})
    put(con, "fights", fight(1, report_code=AWAY, report_start_ms=DAY * 2))
    put(con, "pull_reach", reach(1, "lost", 160_000, 2, report_code=AWAY))
    put(con, "phase_windows", window(1, 0, 1, 0, 240_000, report_code=AWAY))
    put(con, "players", player(1, 12, "Stonewake", report_code=AWAY))
    start_ms = fight(1)["start_ms"]
    for n in range(1, PULLS + 1):
        for seq in range(3):
            put(con, "casts", {
                "report_code": EARLIER, "fight_id": n, "seq": seq, "event_type": "cast",
                "ts": start_ms + 10_000 * (seq + n), "source_id": 11, "ability_id": FROST,
            })
        put(con, "damage_taken", taken(n, 1, 20_000 + n, 11, 100, report_code=EARLIER))


def note(tmp_path: Path, code: str, **said: Any) -> None:
    said = {"summary": "-", "title": "Un point", "measure": "player.casts.500", **said}
    path = tmp_path / "notes" / "players" / f"emberkin-{code}-{fight(1)['encounter_id']}.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'status = "validated"\nheadline = "-"\n'
        f'summary = "{said["summary"]}"\n\n[[work]]\ntitle = "{said["title"]}"\nwhy = "-"\n'
        f'measure = "{said["measure"]}"\n', encoding="utf-8",
    )


def written(con: Connection, tmp_path: Path) -> tuple[PlayerPageFile, dict[str, Any], str]:
    con.close()
    file = write_player_page(tmp_path / "lab.duckdb", "Emberkin", None, None, tmp_path / "out")
    measures = json.loads(file.measures.read_text(encoding="utf-8"))["measures"]
    return file, {each["key"]: each for each in measures}, file.path.read_text(encoding="utf-8")


@pytest.mark.parametrize("key", ["player.casts.500", f"player.hits.1.{VENOM}"])
def test_a_followed_measure_that_left_the_page_is_there_and_judged(
    con: Connection, tmp_path: Path, key: str
) -> None:
    """The points are those of the raider's own night before, not of the raid's."""
    seed(con)
    note(tmp_path, EARLIER, measure=key)

    _, measures, html = written(con, tmp_path)

    assert (measures[key]["verdict"], measures[key]["nights"][-1]) == ("less", "0,0")
    assert "Ce qu'on travaillait" in read(html)
    assert "Cette soirée ne donne pas cette mesure" not in read(html)


@pytest.mark.parametrize("key", ["player.silent.running", "player.silent.standing"])
def test_a_half_of_the_silence_can_be_followed_and_named_and_is_no_better_or_worse(
    con: Connection, tmp_path: Path, key: str
) -> None:
    """The night before, the raider spends each pull silent, half of it on the run. Tonight they
    cast all along."""
    night(con, EARLIER, 1, pulls=PULLS)
    night(con, TONIGHT, 3, pulls=PULLS)
    for n in range(1, PULLS + 1):
        put(con, "damage_taken", *(
            taken(
                n, second, 1_000 * second, 11, 100, report_code=EARLIER, resource_actor=2,
                x=500 * min(second, 80), y=0,
            )
            for second in range(161)
        ))
        put(con, "casts", *(
            {
                "report_code": TONIGHT, "fight_id": n, "seq": second, "event_type": "cast",
                "ts": fight(n)["start_ms"] + 1_000 * second, "source_id": 11, "ability_id": FROST,
            }
            for second in range(161)
        ))
    note(tmp_path, EARLIER, measure=key)
    note(tmp_path, TONIGHT, summary=f"{{{key}}}", measure=key)

    _, measures, html = written(con, tmp_path)

    figure = measures[key]
    assert (figure["verdict"], figure["better"], figure["nights"][-1]) == ("less", None, "0,0 %")
    assert "Ce qu'on travaillait" in read(html)


def test_a_point_opens_the_sentence_of_each_spell_it_names(
    con: Connection, tmp_path: Path
) -> None:
    seed(con)
    put(con, "abilities", *(
        {**ability(ability_id, name), "report_code": TONIGHT}
        for ability_id, name in ((1292403, "Caustic Waves"), (358267, "Hover"))
    ))
    note(tmp_path, EARLIER, title="Garder Hover pour les Caustic Waves")

    _, _, html = written(con, tmp_path)

    assert 'data-tip="tip-nom-sort-358267">Hover</span>' in html
    assert 'data-tip="tip-nom-sort-1292403">Caustic Waves</span>' in html
    assert html.count('id="tip-nom-') == 2


def test_a_measure_nobody_follows_leaves_with_what_it_measured(
    con: Connection, tmp_path: Path
) -> None:
    seed(con)

    _, measures, html = written(con, tmp_path)

    assert not {"player.casts.500", f"player.hits.1.{VENOM}"} & measures.keys()
    assert "Ce qu'on travaillait" not in read(html)


def test_a_note_still_names_a_spell_a_later_report_lists_under_a_lower_id(
    con: Connection, tmp_path: Path
) -> None:
    seed(con)
    put(con, "abilities", {**ability(FROST_FIRST, "Frostbolt"), "report_code": TONIGHT})
    note(tmp_path, EARLIER)
    note(tmp_path, TONIGHT, summary="{player.casts.500} contre {player.casts.500:before}.")

    _, measures, html = written(con, tmp_path)

    assert measures["player.casts.499"]["verdict"] == "less"
    before, now = measures["player.casts.499"]["nights"]
    assert f"{now} contre {before}." in read(html)
    assert "Cette soirée ne donne pas cette mesure" not in read(html)


def test_a_raider_who_played_on_an_earlier_night_alone_is_not_named_either(
    con: Connection, tmp_path: Path
) -> None:
    seed(con)
    put(con, "players", player(1, 15, "Briala", report_code=EARLIER, role="healer"))
    note(tmp_path, TONIGHT, summary="Demande à Briala.", measure="player.deaths")

    with pytest.raises(NoteError, match="names Briala"):
        written(con, tmp_path)


def test_of_the_note_before_only_the_titles_are_held_to_tonight_s_names(
    con: Connection, tmp_path: Path
) -> None:
    """Its summary was agreed to before a newcomer came, and this page does not draw it."""
    seed(con)
    put(con, "players", player(1, 15, "Briala", report_code=TONIGHT, role="healer"))
    note(tmp_path, EARLIER, summary="Briala est un mot.")
    file, _, _ = written(con, tmp_path)
    assert file.path.exists()

    note(tmp_path, EARLIER, title="Suivre Briala")
    with pytest.raises(NoteError, match="names Briala"):
        write_player_page(tmp_path / "lab.duckdb", "Emberkin", None, None, tmp_path / "out")
