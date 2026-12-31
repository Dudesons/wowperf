# ABOUTME: `wowperf keys references`, through the real wiring over the fixture's API.
# ABOUTME: What it draws, what it says it cannot, what a second run does, and what a purge takes.

from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner, Result

from tests.keys.fixture import CHARACTER_URL, CODE, FIRST, HOUR_MS, KeysApi, board_row, fight
from wowperf.cli import app
from wowperf.keys.people import read_people
from wowperf.keys.samples import Kind, Sample, read_samples, write_samples

SAMPLES = Path("keys-data/samples.json")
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


def test_both_samples_are_drawn_fetched_and_asked_about(api: KeysApi) -> None:
    drawn = draw()

    assert drawn.exit_code == 0, drawn.output
    assert "+16, at their level: 2 of 2 players, scores 460.1 to 462.0" in drawn.output
    assert "+16, the best: 2 of 2 players, scores 479.0 to 480.0" in drawn.output
    assert "4 keys loaded" in drawn.output
    assert "2 of 2 samples drawn whole" in drawn.output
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
    assert "4 keys to fetch, about 108 points" in asked.output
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


def test_a_larger_count_adds_to_the_sample_and_a_smaller_one_takes_nobody_out(
    api: KeysApi,
) -> None:
    keys("references", CHARACTER_URL, "--count", "1")

    draw()
    assert reports("level") == ["near1", "near0"]

    keys("references", CHARACTER_URL, "--count", "1")
    assert reports("level") == ["near1", "near0"]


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


def test_a_run_stopped_before_it_drops_a_player_has_removed_their_log(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The file still names them then, so a purge or the next run finds whatever is left."""
    fail_partway(api, "near1")
    named: list[bool] = []

    def stopping(path: Path, samples: tuple[Sample, ...]) -> None:
        held = {key.report_code for sample in samples for key in sample.held}
        named.append("near1" in held)
        if not named[-1]:
            raise OSError("the disk is full")
        write_samples(path, samples)

    monkeypatch.setattr("wowperf.cli.write_samples", stopping)
    stopped = draw()

    assert stopped.exit_code == 1
    assert "the disk is full" in stopped.output
    assert named == [True, False]
    assert "near1" not in on_disk()
    assert reports("level") == ["near1", "near0"]


def test_a_sample_that_came_up_short_is_said_so(api: KeysApi) -> None:
    api.gone_reports = {"near0", "near1"}

    drawn = draw()

    assert "1 of 2 samples drawn whole" in drawn.output
    assert "short: Den of Nalorakk +16, at their level: 1 of 2 players" in drawn.output
    assert "2 passed over, unreadable" in drawn.output


def test_an_empty_board_is_a_sample_missing_with_why(api: KeysApi) -> None:
    api.boards["EU"] = []

    drawn = draw()

    assert drawn.exit_code == 0, drawn.output
    assert "0 of 2 players: the board holds no key with a public log" in drawn.output
    assert in_base("SELECT kind, missing FROM samples WHERE missing IS NOT NULL") == [
        "level,the board holds no key with a public log"
    ]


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
    assert {one.keystone_level for one in read_samples(SAMPLES)} == {17}
    assert on_disk() == [CODE, "best0", "higher"]
    assert in_base("SELECT DISTINCT report_code FROM keys ORDER BY 1") == [CODE, "best0", "higher"]


def test_a_better_key_that_is_not_kept_is_said(api: KeysApi) -> None:
    api.ranks.append(api.rank(44, 17, 2 * HOUR_MS))

    drawn = draw()

    assert "their best key with a log, a +17, is not kept, and the +16 is compared" in drawn.output
    assert {one.keystone_level for one in read_samples(SAMPLES)} == {16}


def test_under_a_ceiling_the_rest_is_left_and_the_next_run_goes_on(api: KeysApi) -> None:
    """Every request costs a point here, so a key takes about twenty of them."""
    first = draw("--max-points", "55")

    assert first.exit_code == 0, first.output
    assert "left for another run, under --max-points 55" in first.output
    assert in_base(f"SELECT count(*) FROM keys WHERE report_code <> '{CODE}'") == ["1"]
    assert len(reports("level") + reports("best")) == 4

    assert "2 of 2 samples drawn whole" in draw().output
    assert in_base(f"SELECT count(*) FROM keys WHERE report_code <> '{CODE}'") == ["4"]


def test_an_outage_replaces_nobody(api: KeysApi, monkeypatch: pytest.MonkeyPatch) -> None:
    whole = api.handler

    def dropping(request: httpx.Request) -> httpx.Response:
        if b"near1" in request.content:
            raise httpx.ConnectError("the host is unreachable")
        return whole(request)

    monkeypatch.setattr("wowperf.adapters.wcl.client.time.sleep", lambda _: None)
    api.handler = dropping  # type: ignore[method-assign]
    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda *_, **__: real_client())

    drawn = draw()

    assert f"near1/{FIRST} was not fetched whole: the host is unreachable" in drawn.output
    assert reports("level") == ["near1", "near0"]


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
    assert said in " ".join(refused.output.replace("│", " ").split())
    assert not SAMPLES.exists()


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


def test_a_season_that_is_over_is_named_with_what_removes_it(api: KeysApi) -> None:
    draw()
    drawn = read_samples(SAMPLES)
    over = [one.model_copy(update={"zone_id": 46, "encounter_id": 1}) for one in drawn]
    write_samples(SAMPLES, [*drawn, *over])

    said = draw()

    assert f"--references --character {CHARACTER_URL} --zone 46 --yes" in said.output
    keys("purge", "--references", "--zone", "46", "--yes")
    assert {one.zone_id for one in read_samples(SAMPLES)} == {47}
    assert len(on_disk()) == 5
