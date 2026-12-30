# ABOUTME: The four commands of `wowperf keys`, through the real wiring over the fixture's API.
# ABOUTME: What each prints, what each refuses before spending, and what it leaves on disk.

from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner, Result

from tests.keys.fixture import CHARACTER_URL, CODE, FIRST, GUEST_URL, SECOND, KeysApi
from wowperf.cli import app
from wowperf.keys.people import read_people
from wowperf.keys.tables import open_base

runner = CliRunner()


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> KeysApi:
    """The fixture's API behind every client the commands build, from an empty folder."""
    served = KeysApi()
    real_client = httpx.Client
    monkeypatch.setattr(
        httpx, "Client",
        lambda *_, **__: real_client(transport=httpx.MockTransport(served.handler)),
    )
    monkeypatch.setenv("WCL_CLIENT_ID", "id")
    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")
    monkeypatch.chdir(tmp_path)
    return served


def keys(*arguments: str) -> Result:
    return runner.invoke(app, ["keys", *arguments])


def test_keys_are_added_then_asked_about_offline(api: KeysApi) -> None:
    added = keys("add", CHARACTER_URL)

    assert added.exit_code == 0, added.output
    assert f"Den of Nalorakk +16  {CODE}/{FIRST}  to fetch" in added.output
    assert "2 keys loaded" in added.output
    assert "points" in added.output
    api.asked.clear()

    asked = keys("query", "SELECT character, keystone_level FROM runs ORDER BY 2")

    assert asked.exit_code == 0, asked.output
    assert asked.stdout == "character,keystone_level\nEmberkin,15\nEmberkin,16\n"
    assert api.asked == []


def test_a_second_run_asks_for_the_rankings_alone(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    api.asked.clear()

    again = keys("add", CHARACTER_URL)

    assert again.exit_code == 0, again.output
    assert f"{CODE}/{FIRST}  here" in again.output
    assert {name for name, _ in api.asked} == {"Zone", "CharacterRuns"}


def test_ask_names_the_keys_and_their_price_and_keeps_nothing(api: KeysApi) -> None:
    asked = keys("add", CHARACTER_URL, "--ask")

    assert asked.exit_code == 0, asked.output
    assert "2 keys to fetch, about 60 points" in asked.output
    assert {name for name, _ in api.asked} == {"Zone", "CharacterRuns"}
    assert not Path("keys-data").exists()


def test_a_level_named_replaces_the_rule(api: KeysApi) -> None:
    added = keys("add", CHARACTER_URL, "--level", "15")

    assert "1 key loaded" in added.output
    assert [one.held for one in read_people(Path("keys-data/people.toml"))] == [
        frozenset({(CODE, SECOND)})
    ]


def test_a_key_with_no_public_log_is_counted(api: KeysApi) -> None:
    api.ranks.append(api.rank(None, 16, 5, code=""))

    assert "1 more have no public log" in keys("add", CHARACTER_URL, "--ask").output


def test_nothing_to_keep_is_an_error_that_writes_nothing(api: KeysApi) -> None:
    api.ranks = []

    refused = keys("add", CHARACTER_URL)

    assert refused.exit_code == 1
    assert "No ranked key of Emberkin in Season 1" in refused.output
    assert not Path("keys-data").exists()


def test_a_key_that_fails_is_named_and_the_other_is_kept(api: KeysApi) -> None:
    api.outages[("Deaths", FIRST)] = 1

    added = keys("add", CHARACTER_URL)

    assert added.exit_code == 0, added.output
    assert "1 key loaded" in added.output
    assert f"{CODE}/{FIRST} was not fetched: the query failed" in added.output
    assert "2 keys loaded" in keys("add", CHARACTER_URL).output


def test_under_a_ceiling_what_does_not_fit_is_left_for_another_run(api: KeysApi) -> None:
    left = keys("add", CHARACTER_URL, "--max-points", "20")

    assert left.exit_code == 1
    assert "2 keys left for another run" in left.output


@pytest.mark.parametrize(
    ("arguments", "said"),
    [
        ((CHARACTER_URL.split("?")[0],), "--zone"),
        (("https://example.com/x",), "character"),
        ((CHARACTER_URL, "--reserve", "2"), "reserve"),
    ],
)
def test_what_cannot_be_asked_is_refused_before_anything_is_spent(
    api: KeysApi, arguments: tuple[str, ...], said: str
) -> None:
    refused = keys("add", *arguments)

    assert refused.exit_code != 0
    assert said in refused.output
    assert api.asked == []


def test_a_character_is_not_added_under_the_other_kind(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    api.asked.clear()

    refused = keys("add", CHARACTER_URL, "--guest")

    assert refused.exit_code == 1
    assert "is kept as mine" in refused.output and "without --guest" in refused.output
    assert api.asked == []


def test_a_base_of_another_version_is_refused_before_anything_is_spent(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    con = open_base(Path("keys-data/keys.duckdb"))
    con.execute("UPDATE keys_schema SET version = 99")
    con.close()
    api.asked.clear()

    refused = keys("add", CHARACTER_URL)

    assert refused.exit_code == 1 and "wowperf keys load" in refused.output
    assert api.asked == []


def test_the_base_is_rebuilt_from_the_raw_answers(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    Path("keys-data/keys.duckdb").unlink()
    api.asked.clear()

    loaded = keys("load")

    assert loaded.exit_code == 0 and "2 keys loaded" in loaded.output
    assert api.asked == []


def test_a_base_made_again_by_an_add_holds_everybody_s_keys(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    Path("keys-data/keys.duckdb").unlink()

    added = keys("add", GUEST_URL, "--guest", "--level", "15")

    assert "2 keys loaded" in added.output


def test_a_load_with_nothing_kept_says_how_to_keep_some(api: KeysApi) -> None:
    refused = keys("load")

    assert refused.exit_code == 1 and "wowperf keys add" in refused.output


def test_a_guest_is_counted_then_removed(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    keys("add", GUEST_URL, "--guest", "--level", "15")

    counted = keys("purge", "--character", GUEST_URL)
    assert "0 keys to remove, 1 kept for somebody else too" in counted.output
    assert "Nothing was removed" in counted.output
    assert len(read_people(Path("keys-data/people.toml"))) == 2

    removed = keys("purge", "--character", GUEST_URL, "--yes")
    assert removed.exit_code == 0 and "0 keys removed" in removed.output
    assert [one.name for one in read_people(Path("keys-data/people.toml"))] == ["Emberkin"]


def test_one_s_own_keys_are_not_purged(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)

    refused = keys("purge", "--character", CHARACTER_URL, "--yes")

    assert refused.exit_code == 1 and "kept as yours" in refused.output


def test_the_schema_names_every_table_and_the_view(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)

    schema = keys("query", "--schema")

    assert "table damage_by_ability" in schema.output
    assert "view runs\n  one row for each key" in schema.output


@pytest.mark.parametrize(
    ("arguments", "said"),
    [
        ((), "give one statement"),
        (("SELECT 1", "--schema"), "give one statement"),
        (("DROP TABLE keys",), "SELECT"),
        (("SELECT * FROM read_csv('x.csv')",), "disabled"),
        (("SELECT 1", "--out", "x.txt"), ".parquet"),
    ],
)
def test_a_question_that_is_not_one_is_refused(
    api: KeysApi, arguments: tuple[str, ...], said: str
) -> None:
    keys("add", CHARACTER_URL)

    refused = keys("query", *arguments)

    assert refused.exit_code != 0
    assert said in refused.output


def test_an_answer_is_written_to_a_file(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)

    written = keys("query", "SELECT dungeon FROM keys", "--out", "answer.csv")

    assert "2 rows written to answer.csv" in written.output
    assert Path("answer.csv").read_text(encoding="utf-8").splitlines()[0] == "dungeon"
