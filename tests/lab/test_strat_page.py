# ABOUTME: The page that sets a night against a strategy: what it counts, says and leaves out.
# ABOUTME: Built from a lab database whose night meets the strategy in every way.

import re
import shutil
from collections.abc import Callable
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.rows import ENCOUNTER, put
from tests.lab.strat_files import strategy, text_of, write_strategy
from tests.lab.strat_nights import (
    GATHERS,
    MAGE,
    NIGHT,
    NIGHT_MS,
    PRIEST,
    press,
    strat_night,
)
from tests.lab.test_night_page import ENGLISH, visible_text
from tests.lab.test_strat_rows import BUTTONS, read
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.pages.render import render_strat_page
from wowperf.lab.plan_lines import Outcome
from wowperf.lab.store import connect
from wowperf.lab.strat_model import (
    Fault,
    MeetingCard,
    NoCard,
    SpellWords,
    StratPage,
    Told,
    build_strat_page,
)
from wowperf.lab.strat_moments import Presence
from wowperf.lab.strat_page import write_strat_page
from wowperf.lab.strat_reminders import Unread
from wowperf.storage.opening import StoreError

[TONIGHT] = name_nights([NightFacts(report_code=NIGHT, report_start_ms=NIGHT_MS)])
WORDS = SpellWords(
    names={501: "Lashing Coils", 502: "Festering", 503: "Breath", 504: "Eclipse"},
    icons={501: "spell_501.jpg", 1: "spell_1.jpg"}, boss={501: "La queue s'abat."},
    players={1: "Soigne tout le raid."},
)

runner = CliRunner()


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A lab whose one night is `strat_night`, built once and only read."""
    database = tmp_path_factory.mktemp("strat") / "lab.duckdb"
    con = connect(database)
    strat_night(con)
    con.close()
    return database


Pages = Callable[..., StratPage]


@pytest.fixture
def page_of(built: Path) -> Pages:
    def build(
        document: dict[str, Any] | None = None, held_on: date | None = date(2026, 12, 21)
    ) -> StratPage:
        con = connect(built)
        try:
            reading = read(con, document=document)
        finally:
            con.close()
        return build_strat_page(reading, TONIGHT, held_on, "Ula'tek", GATHERS, BUTTONS, WORDS)

    return build


def card(page: StratPage, name: str) -> MeetingCard:
    [found] = [each for each in page.cards if each.name == name]
    return found


def test_a_card_counts_the_pulls_and_says_who_was_not_in_place(page_of: Pages) -> None:
    soak = card(page_of(), "Soak de la queue")

    assert (soak.landed, soak.held, soak.unsaid, soak.uncast, soak.doubtful) == (2, 0, 0, 0, 1)
    assert (soak.inside, soak.expected, soak.told) == ("1", "2", Told.COUNT)
    right, left = soak.sides
    assert (right.name, right.pulls, right.groups[0].always) == (
        "Queue à droite", 1, ("Emberkin",),
    )
    [mage] = right.groups[0].rows
    assert (mage.name, mage.elsewhere, mage.off) == ("Кириллица", 1, "39,3")
    assert (left.groups[0].rows[0].name, left.groups[0].rows[0].dead) == ("Bríala", 1)
    first, second = soak.pulls
    assert (first.clock, first.side, first.inside, first.expected) == (
        "0:40", "Queue à droite", 1, 2,
    )
    assert first.faults == (Fault(name="Кириллица", presence=Presence.ELSEWHERE, off="39,3"),)
    assert (first.others, first.shared, first.is_doubtful) == (("Bríala",), 2, False)
    assert (second.shared, second.is_doubtful) == (4, True)


def test_a_player_nobody_saw_all_night_is_named_once_and_held_against_nobody(
    page_of: Pages,
) -> None:
    document = strategy()
    document["moments"][0]["sides"][0]["expected"] = [["Emberkin"], ["Stonewake"]]

    soak = card(page_of(document), "Soak de la queue")

    assert (soak.sides[0].groups[0].missing, soak.sides[0].groups[0].rows) == (("Stonewake",), ())
    assert (soak.pulls[0].absent, soak.pulls[0].held, soak.held) == (("Stonewake",), True, 1)


def test_a_player_who_was_to_leave_and_stayed_is_at_fault(page_of: Pages) -> None:
    [row] = card(page_of(), "Frontal").pulls

    assert row.faults == (
        Fault(name="Bríala", presence=Presence.INSIDE, off=None, is_in=True),
    )


def test_what_cannot_be_read_is_left_out_with_its_reason(page_of: Pages) -> None:
    document = strategy()
    document["moments"].append({**document["moments"][0], "name": "Trop tard", "at_s": 400})
    document["moments"][2]["sides"][0]["at_yd"] = None

    page = page_of(document)

    assert [(each.name, each.why) for each in page.left_out] == [
        ("Frontal", NoCard.NO_PLACE), ("Mur", NoCard.NO_SPELL), ("Trop tard", NoCard.UNREACHED),
    ]
    assert [each.why for each in page.unread] == [
        Unread.NO_SPELL, Unread.NO_PLAYER, Unread.UNLISTED,
    ]


def test_the_reminders_are_counted_over_the_night_and_pull_by_pull(page_of: Pages) -> None:
    page = page_of()

    hymn, dome = page.reminders
    assert (hymn.player, hymn.hour.clock, hymn.count.on_time, hymn.count.pulls) == (
        "Emberkin", "0:50", 1, 2,
    )
    assert dome.hour.zero is not None and dome.hour.zero.name == "Eclipse"
    assert (dome.hour.seconds, dome.hour.is_before, dome.player) == ("12", False, "Кириллица")
    assert (page.total.on_time, page.total.pulls, page.share) == (1, 3, "33,3")
    assert [each.attempt for each in page.reminder_pulls] == [1, 2]
    [late] = page.reminder_pulls[0].missed
    assert (late.player, late.off) == ("Кириллица", "8,0")


def every_page(page_of: Pages) -> list[str]:
    bare = strategy(moments=[], reminders=[])
    sparse = strategy()
    sparse["moments"][0]["sides"][0]["expected"] = [["Stonewake"]]
    sparse["moments"].append({**sparse["moments"][0], "name": "Trop tard", "at_s": 400})
    sparse["reminders"][1]["at_s"] = -12
    return [
        render_strat_page(page) for page in (
            page_of(), page_of(sparse, held_on=date(2026, 12, 19)), page_of(bare, held_on=None),
        )
    ]


def test_the_page_keeps_every_rule_of_the_lab_s_pages(page_of: Pages) -> None:
    full, sparse, bare = every_page(page_of)

    for html in (full, sparse):
        assert_self_contained(html)
        assert_every_tooltip_is_named(html)
    assert_self_contained(bare)
    for html in (full, sparse, bare):
        assert '<html lang="fr">' in html
        assert ENGLISH.findall(visible_text(html)) == []


def test_the_page_words_what_it_counts(page_of: Pages) -> None:
    full, sparse, bare = (
        re.sub(r"\s+", " ", unescape(visible_text(html))) for html in every_page(page_of)
    )

    assert "Complet sur 0 des 2 pulls qui l'ont vu." in full
    assert "Bríala dedans, à ne pas prendre" in full
    assert "12 s après la fin de Eclipse" in full
    assert "La queue s'abat." in full and "Soigne tout le raid." in full
    assert "écrite après la soirée" not in full
    assert "Cette strat a été écrite après la soirée." in sparse
    assert "12 s avant la fin de Eclipse" in sparse
    assert "Dans aucun de ces pulls : Stonewake" in sparse
    assert "Aucun moment de la strat ne se lit sur cette soirée." in bare
    assert "Rappel" not in bare


def test_a_circle_of_no_known_radius_says_so(page_of: Pages) -> None:
    document = strategy()
    document["moments"][1]["radius_yd"] = None

    html = render_strat_page(page_of(document))

    assert "cercle de rayon inconnu" in html and "None" not in visible_text(html)


def lab(built: Path, tmp_path: Path) -> Path:
    shutil.copy(built, tmp_path / "lab.duckdb")
    return tmp_path


def test_the_command_reads_the_night_against_the_strategy_it_was_held_to(
    built: Path, tmp_path: Path
) -> None:
    write_strategy(lab(built, tmp_path) / "strats", "2026-12-20")
    write_strategy(tmp_path / "strats", "2026-12-22")

    result = runner.invoke(app, [
        "lab", "strat", NIGHT, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o"),
    ])

    assert result.exit_code == 0, result.stderr
    said = plain(result.stdout).replace("\n", "")
    path = tmp_path / "o" / f"{NIGHT}-{ENCOUNTER}.strat.html"
    assert f"{ENCOUNTER}-2026-12-20.json" in said and f"page written to {path}" in said
    assert "written after the night" not in said
    html = path.read_text("utf-8")
    assert_self_contained(html)
    assert "strat du 20/12/2026" in html and "soirée du 21/12" in html


def test_a_grip_and_a_potion_are_judged_as_any_button(built: Path, tmp_path: Path) -> None:
    """No list of cooldowns holds the first, and the potion drunk is not the one asked for."""
    con = connect(lab(built, tmp_path) / "lab.duckdb")
    put(
        con, "casts", press(1, 50, PRIEST, 73325, 62_000), press(1, 51, MAGE, 1295247, 90_000),
        press(2, 50, PRIEST, 73325, 20_000),
    )
    con.close()
    asked = [
        {"player": who, "spell": spell, "at_s": at_s, "from": "pull", "text": "GO"}
        for who, spell, at_s in ((["Emberkin"], 73325, 60), (["Кириллица"], 1234768, 91))
    ]
    write_strategy(tmp_path / "strats", reminders=asked)

    page = write_strat_page(tmp_path / "lab.duckdb", NIGHT, None, None, tmp_path / "o").page

    grip, potion = page.reminders
    assert page.unread == ()
    assert (grip.spell.name, grip.count.on_time, grip.count.pulls) == ("Leap of Faith", 1, 2)
    assert [(each.outcome, each.pulls) for each in grip.missed] == [(Outcome.RECHARGING, 1)]
    assert (potion.spell.name, potion.count.on_time, potion.count.pulls) == (
        "Potion de soins", 1, 1,
    )


def test_the_command_reads_a_strategy_named_and_says_it_came_after(
    built: Path, tmp_path: Path
) -> None:
    named = write_strategy(lab(built, tmp_path) / "elsewhere", "2026-12-29")

    result = runner.invoke(app, [
        "lab", "strat", NIGHT, "--strat", str(named), "--data-dir", str(tmp_path),
        "--out", str(tmp_path / "o"),
    ])

    assert result.exit_code == 0, result.stderr
    assert "written after the night, which was not held to it" in plain(result.stdout)


def test_a_night_held_to_no_strategy_is_refused_with_where_to_put_one(
    built: Path, tmp_path: Path
) -> None:
    write_strategy(lab(built, tmp_path) / "strats", "2026-12-22")

    result = runner.invoke(app, ["lab", "strat", NIGHT, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    said = plain(result.stderr).replace("\n", "")
    assert "was written by 2026-12-21" in said and "--strat" in said


def test_a_strategy_of_another_boss_is_refused(built: Path, tmp_path: Path) -> None:
    named = tmp_path / "x.json"
    named.write_text(text_of(strategy(encounter=99)), encoding="utf-8")

    with pytest.raises(ValueError, match="is for boss 99 at difficulty 5"):
        write_strat_page(built, NIGHT, None, named, tmp_path / "o")
    assert not (tmp_path / "o").exists()


def test_a_missing_or_foreign_database_is_said(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="There is no lab database"):
        write_strat_page(tmp_path / "lab.duckdb", NIGHT, None, None, tmp_path)
    (tmp_path / "lab.duckdb").write_bytes(b"not a database" * 100)
    with pytest.raises(StoreError):
        write_strat_page(tmp_path / "lab.duckdb", NIGHT, None, None, tmp_path)
