# ABOUTME: `wowperf keys references`, through the real wiring over the fixture's API.
# ABOUTME: What it draws, what it says it cannot, what a second run does, and what a purge takes.

import re
import shutil
import time
from datetime import date, datetime, tzinfo
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner, Result

from tests.keys.fixture import (
    CHARACTER_URL,
    CODE,
    FIRST,
    HOUR_MS,
    SECOND,
    KeysApi,
    a_sample,
    board_row,
    fight,
    files_under,
)
from tests.test_cli import plain
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.adapters.wcl.pagination import Execute
from wowperf.cli import app
from wowperf.keys import load
from wowperf.keys.alone import alone
from wowperf.keys.fetch import FIRST_KEY_CEILING, fetch_keys
from wowperf.keys.people import KeyId, Person, read_people, write_people
from wowperf.keys.samples import Kind, Sample, read_samples, write_samples
from wowperf.keys.streams import KeyStreams, read_key
from wowperf.keys.tables import TABLES

SAMPLES = Path("keys-data/samples.json")
ONE_BOARD = "15"
"""A ceiling under which a run reads one board, where a request costs three points."""
runner = CliRunner()


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> KeysApi:
    """The fixture's API, with the character's two keys kept: +16 at a score of 460, +15 at 450.
    The region's board holds three players around 460, and the world's three better ones."""
    served = KeysApi()
    served.boards = {
        "EU": [
            board_row(0, 462.0, code="near0"), board_row(1, 460.1, code="near1"),
            board_row(2, 455.0, code="near2"),
        ],
        None: [
            board_row(9, 480.0, code="best0", name="Stonewake"),
            *(board_row(9 + n, 480.0 - n, code=f"best{n}") for n in (1, 2)),
        ],
    }
    real_client = httpx.Client
    monkeypatch.setattr(
        httpx, "Client",
        lambda *_, **__: real_client(transport=httpx.MockTransport(served.handler)),
    )
    monkeypatch.setenv("WCL_CLIENT_ID", "id")
    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")
    monkeypatch.chdir(tmp_path)
    assert keys("add", CHARACTER_URL).exit_code == 0
    served.asked.clear()
    return served


def keys(*arguments: str) -> Result:
    return runner.invoke(app, ["keys", *arguments])


def draw(*arguments: str) -> Result:
    return keys("references", CHARACTER_URL, "--count", "2", *arguments)


def reports(kind: Kind) -> list[str]:
    """The reports of one sample's players, in the order they were drawn."""
    return [
        one.report_code for sample in read_samples(SAMPLES) if sample.kind == kind
        for one in sample.references
    ]


def in_base(sql: str) -> list[str]:
    asked = keys("query", sql)
    assert asked.exit_code == 0, asked.output
    return asked.stdout.splitlines()[1:]


def on_disk() -> list[str]:
    return sorted(one.name for one in Path("keys-data/raw").iterdir() if one.is_dir())


def fail_partway(api: KeysApi, code: str) -> None:
    """Have the keys of this report fail at their deaths, once other streams are on disk."""
    whole = api.answer

    def refusing(name: str, variables: dict[str, object]) -> dict[str, object]:
        if name == "Deaths" and variables.get("code") == code:
            return {"reportData": {"report": None}}
        return whole(name, variables)

    api.answer = refusing  # type: ignore[method-assign]


def unreadable(monkeypatch: pytest.MonkeyPatch, codes: list[str], error: Exception) -> None:
    """Have the keys of these reports fail in our reader, over whatever answers there are."""
    def failing(source: Execute, report_code: str, fight_id: int) -> KeyStreams:
        read = read_key(source, report_code, fight_id)
        if report_code in codes:
            raise error
        return read

    monkeypatch.setattr("wowperf.keys.fetch.read_key", failing)
    monkeypatch.setattr("wowperf.keys.load.read_key", failing)


def log_further(api: KeysApi) -> None:
    """Have every report go on past the first key: it ends a minute later, with one cast more."""
    whole = api.answer
    api.fights[0]["endTime"] += 60_000

    def longer(name: str, variables: dict[str, Any]) -> dict[str, Any]:
        data = whole(name, variables)
        if name == "Casts" and variables["fightId"] == FIRST:
            events = data["reportData"]["report"]["events"]["data"]
            events.append({**events[0], "timestamp": events[0]["timestamp"] + 1_000})
        return data

    api.answer = longer  # type: ignore[method-assign]


def stop_at(api: KeysApi, stopping: pytest.MonkeyPatch, code: str) -> None:
    """Have Ctrl+C come once the first stream of this report's key is here, and not the others."""
    whole = api.answer

    def answer(name: str, variables: dict[str, Any]) -> dict[str, Any]:
        if variables.get("code") == code and "fightId" in variables and name != "Resurrects":
            raise KeyboardInterrupt
        return whole(name, variables)

    stopping.setattr(api, "answer", answer)


def stop(*_: object) -> None:
    """What Ctrl+C does to whatever this stands for."""
    raise KeyboardInterrupt


def held_of(code: str) -> list[str]:
    """When the base says the key of this report ended, and how many casts it holds of it."""
    return in_base(
        "SELECT end_ms, (SELECT count(*) FROM casts c WHERE c.report_code = k.report_code) "
        f"FROM keys k WHERE report_code = '{code}'"
    )


def whole_base() -> dict[str, list[str]]:
    return {table: in_base(f"SELECT * FROM {table} ORDER BY ALL") for table in TABLES}


def follow_the_player_of(code: str) -> None:
    """Keep this report's key for a guest too, whom the board names."""
    path = Path("keys-data/people.toml")
    guest = Person(
        "eu", "hyjal", "Stonewake", "guest", date(2026, 12, 30), {47: (KeyId(code, FIRST),)}
    )
    write_people(path, [*read_people(path), guest])


def test_both_samples_are_drawn_fetched_and_asked_about(api: KeysApi) -> None:
    drawn = draw()

    assert drawn.exit_code == 0, drawn.output
    assert "+16, at their level: 2 of 2 players, scores 460.1 to 462.0" in drawn.output
    assert "+16, the best: 2 of 2 players, scores 479.0 to 480.0" in drawn.output
    assert "4 keys loaded" in drawn.output
    assert "is compared instead" not in drawn.output
    assert "2 of 2 samples have all their players; 4 of their 4 keys are here" in drawn.output
    assert (reports("level"), reports("best")) == (["near1", "near0"], ["best0", "best1"])
    assert on_disk() == [CODE, "best0", "best1", "near0", "near1"]
    assert api.count("Healing") == 0
    assert in_base(
        "SELECT sample, player_name, actor_id IS NOT NULL FROM reference_runs "
        "WHERE report_code IN ('best0', 'near0') ORDER BY 1"
    ) == ["best,Stonewake,True", "level,Player0,False"]


def test_ask_says_what_would_be_drawn_and_its_price_and_keeps_nothing(api: KeysApi) -> None:
    asked = draw("--ask")

    assert asked.exit_code == 0, asked.output
    assert (
        "4 keys to fetch, about 108 points, and about 6 for the boards, which the draw reads again"
    ) in asked.output
    assert not SAMPLES.exists()
    assert {name for name, _ in api.asked} == {"Zone", "CharacterRuns", "ScoreBoard"}


def test_a_sample_drawn_whole_asks_for_no_board_and_no_key(api: KeysApi) -> None:
    draw()
    before = SAMPLES.read_bytes()
    api.asked.clear()
    api.boards = {"EU": [], None: []}

    again = draw()

    assert again.exit_code == 0, again.output
    assert "0 keys loaded" in again.output
    assert {name for name, _ in api.asked} == {"Zone", "CharacterRuns"}
    assert SAMPLES.read_bytes() == before
    assert "0 keys to fetch, about 0 points\n" in draw("--ask").output


def test_a_board_is_read_from_its_top_for_the_best_and_around_the_score_for_their_level(
    api: KeysApi,
) -> None:
    api.boards = {
        region: [board_row(n, 500.0 - n / 5, code=f"{side}{n}") for n in range(300)]
        for region, side in (("EU", "near"), (None, "best"))
    }

    draw()

    assert (reports("level"), reports("best")) == (["near200", "near199"], ["best0", "best1"])


def test_a_character_under_the_last_page_of_the_board_has_no_sample_at_their_level(
    api: KeysApi,
) -> None:
    api.boards["EU"] = [board_row(n, 900.0 - n / 5) for n in range(2_001)]

    drawn = draw()

    assert "the 2000 keys the board gives at most stop at a score of 500.2" in drawn.output
    assert "above the character's 460.0" in drawn.output
    assert (reports("level"), reports("best")) == ([], ["best0", "best1"])


def test_a_sample_with_no_player_is_drawn_around_the_score_of_today(api: KeysApi) -> None:
    api.boards["EU"] = [board_row(n, 900.0 - n / 5, code=f"near{n}") for n in range(2_001)]
    draw()
    assert reports("level") == []
    api.ranks[0]["score"] = 600.0

    draw()

    assert reports("level") == ["near1500", "near1499"]
    assert in_base("SELECT kind, score, missing FROM samples ORDER BY 1") == [
        "best,460.0,NULL", "level,600.0,NULL",
    ]


def test_a_sample_with_players_is_completed_around_its_own_score(api: KeysApi) -> None:
    api.boards["EU"] = [board_row(n, 500.0 - n, code=f"near{n}") for n in range(90)]
    draw()
    api.ranks[0]["score"] = 480.0

    keys("references", CHARACTER_URL, "--count", "4")

    assert reports("level") == ["near40", "near39", "near41", "near38"]
    assert {one.score for one in read_samples(SAMPLES)} == {460.0}


def test_neither_the_character_nor_a_key_they_were_in_is_drawn(api: KeysApi) -> None:
    api.boards["EU"] += [
        board_row(3, 460.0, code=CODE), board_row(4, 460.0, name="Emberkin", server="Argent Dawn"),
    ]

    draw()

    assert reports("level") == ["near1", "near0"]


def test_a_larger_count_adds_to_the_sample_and_a_smaller_one_takes_nobody_out(
    api: KeysApi,
) -> None:
    keys("references", CHARACTER_URL, "--count", "1")

    draw()
    assert reports("level") == ["near1", "near0"]

    smaller = keys("references", CHARACTER_URL, "--count", "1")
    assert reports("level") == ["near1", "near0"]
    assert "at their level: 2 of 2 players" in smaller.output


def test_a_smaller_count_does_not_make_a_short_sample_whole(api: KeysApi) -> None:
    api.boards["EU"] = api.boards["EU"][:2]
    keys("references", CHARACTER_URL, "--count", "3")

    smaller = keys("references", CHARACTER_URL, "--count", "1")

    assert "short: Den of Nalorakk +16, at their level: 2 of 3 players" in smaller.output
    assert in_base("SELECT kind, wanted, held FROM samples ORDER BY 1") == ["best,3,3", "level,3,2"]


def test_a_sample_with_no_player_wants_as_many_as_are_asked_for_now(api: KeysApi) -> None:
    whole, api.boards["EU"] = api.boards["EU"], []
    keys("references", CHARACTER_URL, "--count", "3")
    api.boards["EU"] = whole

    smaller = keys("references", CHARACTER_URL, "--count", "1")

    assert reports("level") == ["near1"]
    assert "2 of 2 samples have all their players" in smaller.output
    assert in_base("SELECT kind, wanted, held FROM samples ORDER BY 1") == ["best,3,3", "level,1,1"]


def test_a_reference_in_a_report_of_one_s_own_is_fetched_again_without_its_healing(
    api: KeysApi,
) -> None:
    api.started = int(time.time() * 1000) - 2 * HOUR_MS  # the report can still grow
    Path(f"keys-data/raw/{CODE}/Fights.json.gz").unlink()
    api.boards["EU"] = [board_row(1, 460.1, code=CODE, fight_id=44)]
    api.fights.append(fight(44, 5 * HOUR_MS, 16))
    draw()
    assert reports("level") == [CODE]
    api.asked.clear()
    for one in (api.fights[0], api.fights[2]):
        one["endTime"] += 1_000

    added = keys("add", CHARACTER_URL)

    assert ("Deaths", 44) in api.asked
    assert [one for one in api.asked if one[0] == "Healing"] == [("Healing", FIRST)]
    assert "loaded without" not in added.output


def test_a_reference_that_becomes_a_key_of_one_s_own_is_given_its_healing(api: KeysApi) -> None:
    draw()
    assert api.count("Healing") == 0
    api.ranks.append(api.rank(FIRST, 16, 9 * HOUR_MS, code="near1"))

    added = keys("add", CHARACTER_URL)

    assert api.count("Healing") == 1
    assert "loaded without" not in added.output


def test_a_player_whose_fight_the_held_list_does_not_have_gives_their_place(
    api: KeysApi,
) -> None:
    """The report is one of the character's own, and its list can no longer change."""
    api.boards["EU"] = [board_row(8, 460.1, code=CODE, fight_id=77), *api.boards["EU"]]

    drawn = draw()

    assert f"{CODE}/77 could not be read, and its player was left" in drawn.output
    assert reports("level") == ["near1", "near0"]
    assert files_under(Path("keys-data")).fight_ids(CODE) == (FIRST, SECOND)


@pytest.mark.parametrize("refusal", ["our reader", "a report gone"])
def test_a_key_refused_leaves_both_samples_and_both_are_completed(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch, refusal: str
) -> None:
    api.boards["EU"].insert(0, board_row(9, 461.0, code="best0", name="Stonewake"))
    if refusal == "our reader":
        unreadable(monkeypatch, ["best0"], IngestError("no such actor"))
    else:
        api.gone_reports = {"best0"}

    drawn = draw()

    assert drawn.output.count(f"best0/{FIRST} could not be read, and its player was left") == 1
    assert (reports("level"), reports("best")) == (["near1", "near0"], ["best1", "best2"])
    assert "2 of 2 samples have all their players; 4 of their 4 keys are here" in drawn.output
    assert in_base("SELECT unreadable, held, loaded FROM samples") == ["1,2,2", "1,2,2"]
    assert "best0" not in on_disk()


def lost_from_both(api: KeysApi) -> None:
    """One player in both samples, drawn by a run stopped before their key, gone since."""
    lost = KeyId("lost", 1)
    write_samples(SAMPLES, [
        a_sample(lost, wanted=1), a_sample(lost, kind="best", wanted=1),
    ])
    api.gone_reports = {"lost"}


def test_a_ceiling_met_while_two_samples_lose_a_player_names_both(api: KeysApi) -> None:
    lost_from_both(api)

    stopped = keys("references", CHARACTER_URL, "--count", "1", "--max-points", "10")

    assert api.count("ScoreBoard") == 0
    assert "2 samples left to draw, under --max-points 10" in stopped.output
    assert in_base("SELECT held, unreadable, missing FROM samples") == [
        "0,1,no player drawn has a key that could be read"
    ] * 2


def test_a_sample_short_of_a_board_already_read_waits_for_none(api: KeysApi) -> None:
    api.boards["EU"] = []
    write_samples(SAMPLES, [a_sample(KeyId("lost", 1), kind="best", wanted=1)])
    api.gone_reports = {"lost"}

    stopped = keys("references", CHARACTER_URL, "--count", "1", "--max-points", "11")

    assert (api.count("ScoreBoard"), api.count("Fights")) == (1, 1)
    assert "1 sample left to draw, under --max-points 11" in stopped.output


def test_no_board_is_read_for_a_player_lost_once_a_key_does_not_fit(api: KeysApi) -> None:
    write_samples(SAMPLES, [
        a_sample(KeyId("lost", 1), KeyId("near0", FIRST)),
        a_sample(KeyId("best0", FIRST), kind="best", wanted=1),
    ])
    api.gone_reports = {"lost"}

    left = keys("references", CHARACTER_URL, "--count", "1", "--max-points", "30")

    assert reports("level") == ["near0"]
    assert "2 keys left" in left.output
    assert api.count("ScoreBoard") == 0


def test_a_board_that_fails_while_two_samples_lose_a_player_is_the_last_one_asked_for(
    api: KeysApi,
) -> None:
    lost_from_both(api)
    api.outages[("ScoreBoard", 0)] = 1

    stopped = keys("references", CHARACTER_URL, "--count", "1")

    assert "A board could not be read: the query failed" in stopped.output
    assert api.count("ScoreBoard") == 1


def test_a_place_taken_again_leaves_no_reason_behind(api: KeysApi) -> None:
    lost_from_both(api)

    keys("references", CHARACTER_URL, "--count", "1")

    # The player lost and the first of the world's board have one name: neither is drawn again.
    assert (reports("level"), reports("best")) == (["near1"], ["best1"])
    assert in_base("SELECT DISTINCT missing FROM samples") == ["NULL"]


def test_a_player_whose_report_cannot_be_read_gives_their_place_to_the_next(api: KeysApi) -> None:
    api.gone_reports = {"near1"}

    drawn = draw()

    assert drawn.exit_code == 0, drawn.output
    assert f"near1/{FIRST} could not be read, and its player was left" in drawn.output
    assert reports("level") == ["near0", "near2"]
    assert "near1" not in on_disk()
    assert in_base("SELECT unreadable, held FROM samples WHERE kind = 'level'") == ["1,2"]


def test_a_key_that_fails_partway_leaves_nothing_behind(api: KeysApi) -> None:
    fail_partway(api, "near1")

    draw()

    assert reports("level") == ["near0", "near2"]
    assert "near1" not in on_disk()


def test_a_player_somebody_follows_keeps_their_key_though_it_cannot_be_read(api: KeysApi) -> None:
    follow_the_player_of("near1")
    fail_partway(api, "near1")

    draw()

    assert reports("level") == ["near0", "near2"]
    assert "near1" in on_disk()


def test_a_reference_somebody_comes_to_follow_is_completed_with_its_healing(api: KeysApi) -> None:
    lacking = "SELECT stream FROM missing_streams WHERE report_code = 'near1'"
    draw()
    assert in_base(lacking) == ["Healing"]
    follow_the_player_of("near1")

    draw()

    assert api.count("Healing") == 1
    assert in_base(lacking) == []


def lose_the_casts_of(code: str) -> None:
    """Take one stream of this report's key off the disk, as a query whose text changed would:
    the key is asked for again."""
    Path(f"keys-data/raw/{code}/{FIRST}/Casts.json.gz").unlink()


@pytest.mark.parametrize("stopped", ["the raw answers", "the file of samples"])
def test_a_player_refused_leaves_the_disk_before_the_file(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch, stopped: str
) -> None:
    """Wherever it stops, the file still names them, so the same command finishes."""
    fail_partway(api, "near1")

    def stop(*_: object) -> None:
        raise OSError("the disk is full")

    def stopping(path: Path, samples: tuple[Sample, ...]) -> None:
        if not any(key.report_code == "near1" for sample in samples for key in sample.held):
            stop()
        write_samples(path, samples)

    with monkeypatch.context() as broken:
        if stopped == "the raw answers":
            broken.setattr("wowperf.storage.files.RawFiles.remove_fight", stop)
        else:
            broken.setattr("wowperf.cli.write_samples", stopping)
        halted = draw()

    assert halted.exit_code == 1
    assert "the disk is full" in halted.output
    assert reports("level") == ["near1", "near0"]
    assert ("near1" in on_disk()) == (stopped == "the raw answers")

    assert "2 of 2 samples have all their players" in draw().output
    assert reports("level") == ["near0", "near2"]
    assert "near1" not in on_disk()


@pytest.mark.parametrize("error", [IngestError("no such actor"), WclError("no such report")])
def test_a_first_fetch_that_is_refused_gives_the_place_to_the_next(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    unreadable(monkeypatch, ["near1"], error)

    drawn = draw()

    assert f"near1/{FIRST} could not be read, and its player was left" in drawn.output
    assert reports("level") == ["near0", "near2"]
    assert on_disk() == [CODE, "best0", "best1", "near0", "near2"]


def test_a_first_fetch_that_breaks_our_reader_keeps_the_player(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    unreadable(monkeypatch, ["near1"], KeyError("our own fault"))

    drawn = draw()

    assert f"near1/{FIRST} was left out of the base: KeyError: 'our own fault'" in drawn.output
    assert "its player was left" not in drawn.output
    assert reports("level") == ["near1", "near0"]


def test_a_player_refused_before_their_key_came_is_named_in_the_base_no_more(api: KeysApi) -> None:
    """The base names them from the first load, with no row of their key."""
    named = "SELECT count(*) FROM reference_keys WHERE report_code = 'near1'"
    draw("--max-points", "20")
    assert in_base(named) == ["1"]
    # Nothing of the report is held, so its list is asked for.
    shutil.rmtree("keys-data/raw/near1")
    api.gone_reports = {"near1"}

    draw()

    assert in_base(named) == ["0"]


@pytest.mark.parametrize(
    "fault", ["our reader", "a damaged file", "an answer our reader refuses", "a report gone"]
)
def test_a_player_whose_key_is_loaded_stays_whatever_fails(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    draw()
    samples, codes = SAMPLES.read_bytes(), on_disk()

    for code in codes[1:]:
        if fault == "our reader":
            unreadable(monkeypatch, codes[1:], KeyError("our own fault"))
        elif fault == "a damaged file":
            Path(f"keys-data/raw/{code}/{FIRST}/Casts.json.gz").write_bytes(b"not gzip")
        elif fault == "an answer our reader refuses":
            unreadable(monkeypatch, codes[1:], IngestError("no such actor"))
        else:
            lose_the_casts_of(code)
            api.gone_reports = {*api.gone_reports, code}
    folders = sorted(Path("keys-data/raw").rglob("*"))

    again = draw()

    assert (SAMPLES.read_bytes(), on_disk()) == (samples, codes)
    assert sorted(Path("keys-data/raw").rglob("*")) == folders
    assert again.output.count("was not fetched whole") == 4
    assert "its player was left" not in again.output
    assert "2 of 2 samples have all their players; 4 of their 4 keys are here" in again.output
    assert len(in_base("SELECT DISTINCT report_code FROM keys")) == 5
    assert again.exit_code == 1


def test_players_left_out_of_a_base_filled_again_stay_in_their_samples(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A reader stricter than the one that fetched them finds fault with what is on disk."""
    draw()
    samples, codes = SAMPLES.read_bytes(), on_disk()
    folders = sorted(Path("keys-data/raw").rglob("*"))
    unreadable(monkeypatch, codes[1:], IngestError("no such actor"))
    Path("keys-data/keys.duckdb").unlink()
    keys("load")
    assert in_base("SELECT DISTINCT report_code FROM keys") == [CODE]

    again = draw()

    assert (SAMPLES.read_bytes(), on_disk()) == (samples, codes)
    assert sorted(Path("keys-data/raw").rglob("*")) == folders
    assert "its player was left" not in again.output
    assert all(f"{code}/{FIRST} was" in again.output for code in codes[1:])


def test_a_player_lost_from_a_whole_sample_is_not_drawn_again_and_is_counted(
    api: KeysApi,
) -> None:
    """Drawn by a run stopped before their key, whose report is gone since."""
    write_samples(SAMPLES, [a_sample(KeyId("near1", FIRST), wanted=1)])
    api.gone_reports = {"near1"}

    keys("references", CHARACTER_URL, "--count", "1")

    assert reports("level") == ["near0"]
    assert in_base("SELECT unreadable FROM samples WHERE kind = 'level'") == ["1"]


def test_another_key_of_a_report_that_fails_is_no_player_left(api: KeysApi) -> None:
    """A guest is followed in a second key of the same report, whose bounds moved."""
    api.started = int(time.time() * 1000) - 2 * HOUR_MS  # the report can still grow
    draw()
    path = Path("keys-data/people.toml")
    second = KeyId("near1", SECOND)
    guest = Person("eu", "hyjal", "Stonewake", "guest", date(2026, 12, 30), {47: (second,)})
    write_people(path, [*read_people(path), guest])
    fetch_keys(api.client(), files_under(Path("keys-data")), [second])
    api.fights[1]["endTime"] += 1_000
    whole = api.answer

    def refusing(name: str, variables: dict[str, object]) -> dict[str, object]:
        if (variables.get("code"), variables.get("fightId")) == second:
            return {"reportData": {"report": None}}
        return whole(name, variables)

    api.answer = refusing  # type: ignore[method-assign]

    drawn = draw()

    assert f"{second} was not fetched whole: Report near1 was not found" in drawn.output
    assert "its player was left" not in drawn.output
    assert reports("level") == ["near1", "near0"]
    assert files_under(Path("keys-data")).fight_ids("near1") == (FIRST, SECOND)


def test_a_board_that_fails_while_a_player_is_replaced_stops_the_drawing_alone(
    api: KeysApi,
) -> None:
    """Both samples were drawn by a run stopped before their keys. What is fetched is loaded."""
    write_samples(SAMPLES, [
        a_sample(KeyId("near1", FIRST), KeyId("lost", 1)),
        a_sample(KeyId("best0", FIRST), kind="best", wanted=1),
    ])
    api.gone_reports = {"lost"}
    api.outages[("ScoreBoard", 0)] = 9

    stopped = keys("references", CHARACTER_URL, "--count", "1")

    assert stopped.exit_code == 0, stopped.output
    assert "1 key loaded" in stopped.output
    assert "lost/1 could not be read, and its player was left" in stopped.output
    assert "A board could not be read: the query failed" in stopped.output
    assert "1 key left for another run: the same command goes on from here" in stopped.output
    assert (reports("level"), reports("best")) == (["near1"], ["best0"])
    assert api.count("ScoreBoard") == 1


@pytest.mark.parametrize("stopped_at", ["the next key", "the load"])
@pytest.mark.parametrize(
    "again", [("references", CHARACTER_URL, "--count", "2"), ("add", CHARACTER_URL)]
)
def test_a_key_renewed_by_a_run_that_was_stopped_is_loaded_again_by_the_next(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch, stopped_at: str, again: tuple[str, ...]
) -> None:
    api.started = int(time.time() * 1000) - 2 * HOUR_MS  # the reports can still grow
    draw()
    renewed, following = reports("level")
    assert held_of(renewed) == ["1920000,2"]
    log_further(api)
    with monkeypatch.context() as stopping:
        if stopped_at == "the load":
            stopping.setattr(load, "_put_holders", stop)
        else:
            stop_at(api, stopping, following)
        assert draw().exit_code != 0
    assert held_of(renewed) == ["1920000,2"]

    done = keys(*again)

    assert done.exit_code == 0, done.output
    assert held_of(renewed) == ["1980000,3"]
    if again[0] == "references" or stopped_at == "the load":
        found = whole_base()
        keys("load")
        assert found == whole_base()


def test_a_key_stopped_partway_keeps_its_older_rows_until_it_is_whole(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    api.started = int(time.time() * 1000) - 2 * HOUR_MS  # the reports can still grow
    draw()
    partway = reports("level")[0]
    log_further(api)
    with monkeypatch.context() as stopping:
        stop_at(api, stopping, partway)
        draw()

    added = keys("add", CHARACTER_URL)

    assert added.exit_code == 0, added.output
    assert held_of(partway) == ["1920000,2"]
    assert f"{partway}/{FIRST} was not loaded again" in added.stderr
    assert f"{partway}/{FIRST} was left out" not in added.stderr

    assert draw().exit_code == 0
    assert held_of(partway) == ["1980000,3"]


def test_a_sample_that_came_up_short_is_said_so(api: KeysApi) -> None:
    api.gone_reports = {"near0", "near1"}

    drawn = draw()

    assert "1 of 2 samples have all their players" in drawn.output
    assert "short: Den of Nalorakk +16, at their level: 1 of 2 players" in drawn.output
    assert "2 passed over, unreadable" in drawn.output
    # The next run walks the same board again, over the same two.
    draw()
    assert in_base("SELECT unreadable FROM samples WHERE kind = 'level'") == ["2"]


def test_players_are_replaced_no_further_than_the_sample_s_own_size(api: KeysApi) -> None:
    api.boards["EU"] = [board_row(n, 460.0 + n, code=f"near{n}") for n in range(9)]
    api.gone_reports = {f"near{n}" for n in range(9)}

    drawn = draw()

    # Two drawn, two in their place, and no more once those are lost too.
    assert (
        "0 of 2 players, 4 passed over, unreadable: no player drawn has a key that could be read"
    ) in drawn.output


def test_an_empty_board_is_a_sample_missing_with_why(api: KeysApi) -> None:
    api.boards["EU"] = []

    drawn = draw()

    assert drawn.exit_code == 0, drawn.output
    assert "0 of 2 players: the board holds no key with a public log" in drawn.output
    assert in_base("SELECT kind, missing FROM samples WHERE missing IS NOT NULL") == [
        "level,the board holds no key with a public log"
    ]


def test_a_board_of_their_own_keys_alone_is_a_sample_missing_with_why(api: KeysApi) -> None:
    api.boards["EU"] = [board_row(1, 460.1, code=CODE)]

    drawn = draw()

    why = "every row read on the board is the character's own, or of a key they were in"
    assert f"at their level: 0 of 2 players: {why}" in drawn.output
    assert in_base("SELECT missing FROM samples WHERE kind = 'level'") == [f'"{why}"']


def test_a_malformed_board_is_refused_by_name_and_keeps_what_was_drawn(api: KeysApi) -> None:
    del api.boards[None][1]["duration"]

    failed = draw()

    assert failed.exit_code == 1
    assert "no readable `duration`" in failed.output
    assert "Rate limit" in failed.output
    assert (reports("level"), reports("best")) == (["near1", "near0"], [])


@pytest.mark.parametrize("ask", [False, True])
def test_a_best_key_of_a_lower_level_is_said_with_why_the_samples_go(
    api: KeysApi, ask: bool
) -> None:
    """The log of the +16 they were drawn at is no longer public."""
    draw()
    api.ranks[0]["report"] = None

    drawn = draw(*(("--ask",) if ask else ()))

    assert "2 samples were drawn at another key level: 4 keys go with them" in drawn.output
    assert drawn.output.count(
        "Den of Nalorakk: their best key kept is now a +15, and its samples were drawn at +16: no "
        "+16 kept is ranked with a public log any longer"
    ) == 1


def test_a_lower_key_that_scores_more_is_said_without_a_log_gone(api: KeysApi) -> None:
    draw()
    api.ranks[1]["score"] = 470.0

    drawn = draw()

    assert "their best key kept is now a +15, and its samples were drawn at +16\n" in drawn.output


def test_a_climb_draws_the_dungeon_again_and_the_old_players_go(api: KeysApi) -> None:
    draw()
    api.fights.append(fight(44, 2 * HOUR_MS, 17))
    api.ranks.append(api.rank(44, 17, 2 * HOUR_MS))
    api.boards = {
        "EU": [board_row(20, 471.0, code="higher", level=17)],
        # One of the old best is among the new.
        None: [board_row(21, 490.0, code="best0", level=17)],
    }
    keys("add", CHARACTER_URL)

    climbed = draw()

    assert climbed.exit_code == 0, climbed.output
    assert "2 samples were drawn at another key level: 4 keys go with them" in climbed.output
    assert "their best key kept is now" not in climbed.output
    assert {one.keystone_level for one in read_samples(SAMPLES)} == {17}
    assert on_disk() == [CODE, "best0", "higher"]
    assert in_base("SELECT DISTINCT report_code FROM keys ORDER BY 1") == [CODE, "best0", "higher"]


@pytest.mark.parametrize("zone", [46, 48])
def test_a_sample_of_another_zone_stands_beside_the_one_of_this_zone(
    api: KeysApi, zone: int
) -> None:
    draw()
    others = [one.model_copy(update={"zone_id": zone}) for one in read_samples(SAMPLES)]
    write_samples(SAMPLES, others)

    drawn = draw()

    assert [one.zone_id for one in read_samples(SAMPLES)] == [zone, zone, 47, 47]
    assert "drawn at another key level" not in drawn.output
    assert f"Samples of zone {zone} are here too: `wowperf keys purge" in drawn.output
    assert in_base(
        "SELECT sample_zone_id, count(*) FROM reference_runs GROUP BY 1 ORDER BY 1"
    ) == sorted([f"{zone},4", "47,4"])


def test_only_the_samples_of_this_character_and_specialisation_are_touched(api: KeysApi) -> None:
    others = (
        a_sample(KeyId("theirs", 1), name="Stonewake", keystone_level=12),
        a_sample(KeyId("theirs", 2), name="Stonewake", zone_id=46, encounter_id=1),
        a_sample(KeyId("fire", 1), spec="Fire", keystone_level=12),
    )
    write_samples(SAMPLES, others)

    drawn = draw()

    assert read_samples(SAMPLES)[:3] == others
    assert "2 of 2 samples have all their players" in drawn.output
    assert "Samples of zone" not in drawn.output


def test_the_specialisation_is_the_one_of_the_keys_kept_not_of_those_ranked(api: KeysApi) -> None:
    api.ranks += [
        {**api.rank(50 + n, 12, n * HOUR_MS, code="elsewhere"), "spec": "Fire"} for n in range(3)
    ]

    assert "2 of 2 samples have all their players" in draw().output


def test_a_specialisation_the_base_has_no_class_for_is_refused(api: KeysApi) -> None:
    api.ranks = [{**one, "spec": "Fire"} for one in api.ranks]

    refused = draw()

    assert refused.exit_code == 1
    assert "The base does not say which class Emberkin plays Fire with" in refused.output


def test_a_dungeon_whose_kept_keys_have_no_score_is_said_and_draws_nothing(api: KeysApi) -> None:
    api.ranks = [{**one, "score": None} for one in api.ranks]

    drawn = draw()

    assert drawn.exit_code == 0, drawn.output
    assert "Den of Nalorakk: the keys kept as Arcane have no score, so nothing" in drawn.output
    assert "samples have" not in drawn.output
    assert api.count("ScoreBoard") == 0


def test_a_specialisation_ranked_and_not_kept_is_refused_as_that(api: KeysApi) -> None:
    api.ranks.append({**api.rank(50, 12, HOUR_MS, code="elsewhere"), "spec": "Fire"})

    refused = draw("--spec", "fire")

    assert refused.exit_code == 1
    assert "No key as Fire is kept, though some are ranked" in refused.output


def test_keys_kept_that_are_ranked_no_longer_are_said_so(api: KeysApi) -> None:
    api.ranks = [api.rank(50, 16, HOUR_MS, code="elsewhere")]

    refused = draw()

    assert refused.exit_code == 1
    assert "None of the keys kept is ranked any longer" in refused.output


@pytest.mark.parametrize(("level", "score"), [(17, 470.0), (16, 475.0), (15, 465.0)])
def test_a_better_key_that_is_not_kept_is_said(api: KeysApi, level: int, score: float) -> None:
    api.ranks.append(api.rank(44, level, 2 * HOUR_MS, score=score))

    drawn = draw()

    assert (
        f"their best key with a log, a +{level} at {score:.1f}, is not kept, and the +16 at 460.0 "
        f"is compared instead: `wowperf keys add --level {level}` keeps it"
    ) in drawn.output
    assert {one.keystone_level for one in read_samples(SAMPLES)} == {16}


def test_under_a_ceiling_the_rest_is_left_and_the_next_run_goes_on(api: KeysApi) -> None:
    """Every request costs a point here, so a key takes about twenty of them."""
    first = draw("--max-points", "55")

    assert first.exit_code == 0, first.output
    assert "3 keys left for another run, under --max-points 55" in first.output
    assert "2 of 2 samples have all their players; 1 of their 4 keys are here" in first.output
    assert in_base(f"SELECT count(*) FROM keys WHERE report_code <> '{CODE}'") == ["1"]
    assert len(reports("level") + reports("best")) == 4
    # The first key that did not fit ended the run: the other sample's reports were not asked for.
    assert on_disk() == [CODE, "near0", "near1"]

    assert "2 of 2 samples have all their players" in draw().output
    assert in_base(f"SELECT count(*) FROM keys WHERE report_code <> '{CODE}'") == ["4"]


def test_a_ceiling_too_low_for_a_key_names_one_that_fetches_it(api: KeysApi) -> None:
    """Said once the boards are paid for: the run that reads them is no measure of the next."""
    first = draw("--max-points", "20")
    assert "4 keys left for another run, under --max-points 20: the same command" in first.output

    low = draw("--max-points", "20")

    assert "4 keys left: no key fits under --max-points 20" in low.output
    enough = re.search(r"about (\d+) would fetch one", low.output)
    assert enough is not None and int(enough[1]) < FIRST_KEY_CEILING
    assert "0 keys loaded" in draw("--max-points", str(int(enough[1]) - 2)).output

    assert "1 key loaded" in draw("--max-points", enough[1]).output


def test_a_run_that_spent_on_the_boards_is_gone_on_from_under_the_same_ceiling(
    api: KeysApi,
) -> None:
    first = draw("--max-points", "44")

    assert "0 keys loaded" in first.output
    assert "4 keys left for another run, under --max-points 44: the same command" in first.output
    assert "1 key loaded" in draw("--max-points", "44").output


def test_a_board_that_is_read_at_every_run_is_no_step_further(api: KeysApi) -> None:
    """A sample that came up short reads its board again: the next run has no more to spend."""
    api.boards["EU"] = api.boards["EU"][:1]
    draw("--max-points", "20")

    again = draw("--max-points", "20")

    assert "3 keys left: no key fits under --max-points 20" in again.output


def test_a_key_a_ceiling_stopped_partway_is_left_and_not_complained_of(api: KeysApi) -> None:
    api.cost = 3.0

    stopped = draw("--max-points", "66")

    assert Path(f"keys-data/raw/near1/{FIRST}").is_dir()
    assert "4 keys left for another run" in stopped.output
    assert "0 keys loaded" in stopped.output
    assert "0 of their 4 keys are here" in stopped.output
    assert "left out of the base" not in stopped.output


def test_a_ceiling_reached_while_a_player_is_replaced_is_said(api: KeysApi) -> None:
    """The best player was drawn by a run stopped before their key, whose report is gone since."""
    keys("references", CHARACTER_URL, "--count", "1")
    [level, _] = read_samples(SAMPLES)
    write_samples(SAMPLES, [level, a_sample(KeyId("lost", 1), kind="best", wanted=1)])
    api.gone_reports = {"lost"}
    api.asked.clear()

    stopped = keys("references", CHARACTER_URL, "--count", "1", "--max-points", "10")

    assert (api.count("Fights"), api.count("ScoreBoard")) == (1, 0)
    assert "1 sample left to draw, under --max-points 10" in stopped.output
    assert reports("best") == []


def test_a_ceiling_at_the_boards_keeps_what_was_drawn_and_the_next_run_goes_on(
    api: KeysApi,
) -> None:
    """The first sample comes up short, and reads its board at every run: it goes last."""
    api.cost = 3.0
    api.boards["EU"] = api.boards["EU"][:1]

    first = draw("--max-points", ONE_BOARD)

    assert first.exit_code == 1
    assert (reports("level"), reports("best")) == (["near0"], [])
    assert "1 sample left to draw" in first.output
    assert "0 of 2 samples have all their players; 0 of their 1 keys are here" in first.output
    assert "Rate limit" in first.output
    assert in_base("SELECT kind FROM samples") == ["level"]

    draw("--max-points", ONE_BOARD)
    assert (reports("level"), reports("best")) == (["near0"], ["best0", "best1"])


def test_the_ceiling_named_reads_the_boards_left(api: KeysApi) -> None:
    api.cost = 3.0
    first = draw("--max-points", ONE_BOARD)
    enough = re.search(r"about (\d+) would read their boards", first.output)
    assert enough is not None, first.output

    write_samples(SAMPLES, [])
    assert "left to draw" not in draw("--max-points", enough[1]).output


def test_the_ceiling_named_for_a_key_has_room_for_the_boards_left(api: KeysApi) -> None:
    api.cost = 1.3  # a report's lists and a whole key then cost about what real ones do
    write_samples(SAMPLES, [a_sample(KeyId("near0", FIRST), KeyId("near1", FIRST))])
    first = draw("--max-points", "10")
    assert "1 sample left to draw" in first.output
    enough = re.search(r"about (\d+) would fetch one", first.output)
    assert enough is not None, first.output

    assert "1 key loaded" in draw("--max-points", enough[1]).output


def test_a_ceiling_under_every_board_ends_as_a_failure(api: KeysApi) -> None:
    stopped = draw("--max-points", "9")

    assert "2 samples left to draw, under --max-points 9" in stopped.output
    assert "left for another run" not in stopped.output
    assert stopped.exit_code == 1


def test_a_run_whose_every_key_failed_ends_as_a_failure(api: KeysApi) -> None:
    whole = api.answer

    def out_of_reach(name: str, variables: dict[str, object]) -> dict[str, object]:
        if "code" in variables:
            raise httpx.ConnectError("the host is unreachable")
        return whole(name, variables)

    api.answer = out_of_reach  # type: ignore[method-assign]

    failed = draw()

    assert failed.output.count("was not fetched whole: the host is unreachable") == 4
    assert failed.exit_code == 1


def test_a_run_a_board_stopped_with_nothing_loaded_ends_as_a_failure(api: KeysApi) -> None:
    keys("references", CHARACTER_URL, "--count", "1")
    [_, best] = read_samples(SAMPLES)
    write_samples(SAMPLES, [a_sample(KeyId("lost", 1), wanted=1), best])
    api.gone_reports = {"lost"}
    api.outages[("ScoreBoard", 0)] = 9

    stopped = keys("references", CHARACTER_URL, "--count", "1")

    assert "A board could not be read" in stopped.output
    assert "0 keys loaded" in stopped.output
    assert "left for another run" not in stopped.output
    assert stopped.exit_code == 1


@pytest.mark.parametrize(
    "stop", [None, WclError("the query failed"), httpx.ConnectError("the host is unreachable")]
)
def test_a_stop_at_the_boards_keeps_the_old_sample_of_what_was_not_drawn(
    api: KeysApi, stop: Exception | None
) -> None:
    draw()
    api.fights.append(fight(44, 2 * HOUR_MS, 17))
    api.ranks.append(api.rank(44, 17, 2 * HOUR_MS))
    api.boards["EU"] = [board_row(20, 471.0, code="higher", level=17)]
    keys("add", CHARACTER_URL)
    whole, read = api.answer, list[str]()

    def failing(name: str, variables: dict[str, object]) -> dict[str, object]:
        if name == "ScoreBoard":
            read.append(name)
            if stop is not None and len(read) == 2:
                raise stop
        return whole(name, variables)

    api.answer = failing  # type: ignore[method-assign]
    if stop is None:
        api.cost = 3.0

    stopped = draw(*(("--max-points", ONE_BOARD) if stop is None else ()))

    assert stopped.exit_code == 1
    assert "1 sample was drawn at another key level: 2 keys go with it" in stopped.output
    assert "Rate limit" in stopped.output
    assert stop is None or str(stop) in stopped.output
    levels = [(one.kind, one.keystone_level) for one in read_samples(SAMPLES)]
    assert sorted(levels) == [("best", 16), ("level", 17)]
    assert (reports("level"), reports("best")) == (["higher"], ["best0", "best1"])
    assert on_disk() == [CODE, "best0", "best1"]
    assert in_base("SELECT DISTINCT report_code FROM keys ORDER BY 1") == [CODE, "best0", "best1"]


def test_a_board_that_fails_is_the_last_one_asked_for(api: KeysApi) -> None:
    api.outages[("ScoreBoard", 0)] = 1

    failed = draw()

    assert failed.exit_code == 1
    assert "the query failed" in failed.output
    assert api.count("ScoreBoard") == 1


def test_keys_left_by_a_board_that_fails_are_not_laid_to_the_ceiling(api: KeysApi) -> None:
    write_samples(SAMPLES, [
        a_sample(KeyId("lost", 1), wanted=1),
        a_sample(KeyId("best0", FIRST), kind="best", wanted=1),
    ])
    api.gone_reports = {"lost"}
    api.outages[("ScoreBoard", 0)] = 1

    stopped = keys("references", CHARACTER_URL, "--count", "1", "--max-points", "200")

    assert "A board could not be read: the query failed" in stopped.output
    assert "1 key left for another run, under --max-points 200" in stopped.output
    assert "no key fits" not in stopped.output


def test_what_is_left_is_counted_without_the_keys_already_here(api: KeysApi) -> None:
    keys("references", CHARACTER_URL, "--count", "1")

    left = draw("--max-points", "30")

    # One more player in each sample, and the first of each is here.
    assert "2 keys left for another run" in left.output
    assert "2 of 2 samples have all their players; 2 of their 4 keys are here" in left.output


def test_a_player_is_drawn_on_the_day_of_the_command(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One clock, the reader's own, for who is drawn first and for who takes a place later."""
    class Frozen(datetime):
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> "Frozen":
            return cls(2027, 3, 5, 0, 30, tzinfo=tz)

    monkeypatch.setattr("wowperf.cli.datetime", Frozen)
    api.gone_reports = {"near1"}

    draw()

    days = {one.drawn for sample in read_samples(SAMPLES) for one in sample.references}
    assert days == {date(2027, 3, 5)}


def test_the_boards_wait_for_the_reserve_and_ask_does_not(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    whole, said = api.answer, list[str]()

    def reading(name: str, variables: dict[str, object]) -> dict[str, object]:
        if name == "ScoreBoard":
            said.append(name)
            api.spent = 0.0  # no key waits after a board
        return whole(name, variables)

    api.answer = reading  # type: ignore[method-assign]
    monkeypatch.setattr("wowperf.cli.time.sleep", lambda _: said.append("wait"))

    api.spent = 3_000.0
    draw("--ask")
    api.spent = 3_000.0
    draw()

    assert said == ["ScoreBoard", "ScoreBoard", "wait", "ScoreBoard", "ScoreBoard"]


def test_a_draw_runs_alone_and_ask_beside_another(api: KeysApi) -> None:
    with alone(Path("keys-data")):
        refused, asked = draw(), draw("--ask")

    assert refused.exit_code == 1
    assert "another `wowperf keys` command is running" in refused.output
    assert asked.exit_code == 0, asked.output


def test_an_outage_replaces_nobody(api: KeysApi, monkeypatch: pytest.MonkeyPatch) -> None:
    whole = api.handler
    api.gone_reports = {"near0"}
    tried: list[bytes] = []

    def dropping(request: httpx.Request) -> httpx.Response:
        if b"near1" in request.content:
            tried.append(request.content)
            raise httpx.ConnectError("the host is unreachable")
        return whole(request)

    monkeypatch.setattr("wowperf.adapters.wcl.client.time.sleep", lambda _: None)
    api.handler = dropping  # type: ignore[method-assign]
    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda *_, **__: real_client())

    drawn = draw()

    assert f"near1/{FIRST} was not fetched whole: the host is unreachable" in drawn.output
    assert "2 of 2 samples have all their players; 3 of their 4 keys are here" in drawn.output
    # Another player was replaced meanwhile, and the one out of reach was not tried again.
    assert reports("level") == ["near1", "near2"]
    assert len(tried) == 1


@pytest.mark.parametrize(
    ("arguments", "said"),
    [
        (("references", CHARACTER_URL.replace("Emberkin", "Stonewake")), "No key of Stonewake"),
        (("references", CHARACTER_URL, "--zone", "48"), "No key of Emberkin is kept for zone 48"),
        (("references", CHARACTER_URL, "--spec", "Fire"), "No ranked runs as 'Fire'"),
        (("purge",), "give --character, --references or both"),
        (("purge", "--character", CHARACTER_URL, "--zone", "47"), "--zone goes with --references"),
    ],
)
def test_what_cannot_be_done_is_refused(
    api: KeysApi, arguments: tuple[str, ...], said: str
) -> None:
    refused = keys(*arguments)

    assert refused.exit_code != 0
    assert said in " ".join(plain(refused.output).replace("│", " ").split())
    assert not SAMPLES.exists()
    assert api.count("ScoreBoard") == 0


def test_the_samples_are_counted_then_removed_and_the_character_s_keys_stay(api: KeysApi) -> None:
    draw()

    counted = keys("purge", "--references")
    assert "every sample: 4 keys to remove, 0 kept for another reason too" in counted.output
    assert len(on_disk()) == 5

    removed = keys("purge", "--references", "--character", CHARACTER_URL, "--yes")

    assert removed.exit_code == 0, removed.output
    assert "the samples of Emberkin in zone 47: 4 keys removed" in removed.output
    assert read_samples(SAMPLES) == ()
    assert on_disk() == [CODE]
    assert in_base("SELECT DISTINCT report_code FROM keys") == [CODE]
    assert in_base("SELECT count(*) FROM reference_keys") == ["0"]
    assert [one.name for one in read_people(Path("keys-data/people.toml"))] == ["Emberkin"]


def test_another_zone_s_samples_are_named_with_what_removes_them(api: KeysApi) -> None:
    draw()
    drawn = read_samples(SAMPLES)
    others = [one.model_copy(update={"zone_id": 46, "encounter_id": 1}) for one in drawn]
    write_samples(SAMPLES, [*drawn, *others])

    said = draw()

    assert f"--references --character {CHARACTER_URL} --zone 46 --yes" in said.output
    keys("purge", "--references", "--zone", "46", "--yes")
    assert {one.zone_id for one in read_samples(SAMPLES)} == {47}
    assert len(on_disk()) == 5
