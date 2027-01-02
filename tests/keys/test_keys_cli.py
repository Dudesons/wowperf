# ABOUTME: `keys add`, `load`, `query` and `purge`, through the real wiring over the fixture's API.
# ABOUTME: What each prints, what each refuses before spending, and what it leaves on disk.

import re
import shutil
import time
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner, Result

from tests.keys.fixture import (
    CHARACTER_URL,
    CODE,
    FIRST,
    GUEST_URL,
    HOUR_MS,
    SECOND,
    KeysApi,
    a_sample,
    fight,
    files_under,
)
from tests.test_cli import plain
from wowperf.adapters.wcl.client import RateLimit, WclClient
from wowperf.adapters.wcl.errors import WclError
from wowperf.cli import app
from wowperf.keys import load
from wowperf.keys.alone import alone
from wowperf.keys.fetch import fetch_keys
from wowperf.keys.people import KeyId, read_people, with_key, write_people
from wowperf.keys.raw import COMPLETED_BY
from wowperf.keys.samples import Sample, read_samples, write_samples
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


def test_a_key_left_behind_by_a_climb_is_completed_by_naming_its_level(api: KeysApi) -> None:
    api.fights.append(fight(44, 2 * HOUR_MS, 17))
    api.outages[("Deaths", SECOND)] = 1
    keys("add", CHARACTER_URL)
    api.ranks.append(api.rank(44, 17, 2 * HOUR_MS))

    climbed = keys("add", CHARACTER_URL)

    assert f"{CODE}/{SECOND}  " not in climbed.output
    assert f"{CODE}/{SECOND} was left out of the base" in climbed.output
    assert COMPLETED_BY in climbed.output and "--level N" in COMPLETED_BY
    assert "1 key loaded" in keys("add", CHARACTER_URL, "--level", "15").output
    held = keys("query", "SELECT fight_id FROM keys ORDER BY 1")
    assert held.stdout == f"fight_id\n{FIRST}\n{SECOND}\n44\n"


def test_nothing_to_keep_is_an_error_that_writes_nothing(api: KeysApi) -> None:
    api.ranks = []

    refused = keys("add", CHARACTER_URL)

    assert refused.exit_code == 1
    assert "No ranked key of Emberkin in Season 1" in refused.output
    assert [one.name for one in Path("keys-data").iterdir()] == ["keys.lock"]


def test_a_key_that_fails_is_named_and_the_other_is_kept(api: KeysApi) -> None:
    api.outages[("Deaths", FIRST)] = 1

    added = keys("add", CHARACTER_URL)

    assert added.exit_code == 0, added.output
    assert "1 key loaded" in added.output
    assert f"{CODE}/{FIRST} was not fetched whole: the query failed" in added.output
    assert f"{CODE}/{FIRST} was left out of the base: Deaths" in added.output
    assert "2 keys loaded" in keys("add", CHARACTER_URL).output


def test_a_key_refused_a_stream_it_can_do_without_is_loaded_and_its_gap_named(
    api: KeysApi,
) -> None:
    api.outages[("DamageByAbility", FIRST)] = 2

    for loaded, exit_code in (("1 key loaded", 0), ("0 keys loaded", 1)):
        added = keys("add", CHARACTER_URL, "--level", "16")

        assert added.exit_code == exit_code, added.output
        assert loaded in added.output
        assert f"{CODE}/{FIRST} was not fetched whole: the query failed" in added.output
        # In the base by the second run, which brings it nothing: it is not read again.
        assert ("was loaded without DamageByAbility" in added.output) == (exit_code == 0)
        held = keys("query", "SELECT k.fight_id, stream FROM keys k JOIN missing_streams USING "
                    "(report_code, fight_id)")
        assert held.stdout == f"fight_id,stream\n{FIRST},DamageByAbility\n"


@pytest.mark.parametrize("in_base", [True, False])
def test_a_key_whose_bounds_moved_and_that_fails_keeps_what_the_base_holds_of_it(
    api: KeysApi, in_base: bool
) -> None:
    api.started = int(time.time() * 1000) - 3 * HOUR_MS  # the report can still grow
    keys("add", CHARACTER_URL, "--level", "16")
    if not in_base:
        Path("keys-data/keys.duckdb").unlink()
    api.fights[0]["endTime"] += 60_000
    api.outages[("Deaths", FIRST)] = 1

    moved = keys("add", CHARACTER_URL, "--level", "16")

    assert moved.exit_code == 1, moved.output
    assert f"{CODE}/{FIRST} was not fetched whole: the query failed" in moved.output
    assert (f"{CODE}/{FIRST} was left out of the base" in moved.output) == (not in_base)
    assert f"{CODE}/{FIRST} was not loaded again" not in moved.output  # said once
    held = keys("query", "SELECT end_ms FROM keys")
    assert held.stdout == ("end_ms\n1920000\n" if in_base else "end_ms\n")


def test_a_key_whose_answer_breaks_its_reader_says_once_what_would_put_it_right(
    api: KeysApi,
) -> None:
    whole = api.answer

    def broken(name: str, variables: dict[str, Any]) -> dict[str, Any]:
        data = whole(name, variables)
        if name == "DamageByAbility" and variables["fightId"] == FIRST:
            del data["reportData"]["report"]["byAbility"]["data"]["entries"][0]["sources"]
        return data

    api.answer = broken  # type: ignore[method-assign]
    folder = Path(f"keys-data/raw/{CODE}/{FIRST}")

    added = keys("add", CHARACTER_URL)

    assert "1 key loaded" in added.output
    assert added.output.count("KeyError: 'sources'") == 1
    assert f"if the answers in {folder} are at fault" in added.output
    assert "about 30 points" in added.output
    assert folder.is_dir()
    api.answer = whole  # type: ignore[method-assign]
    shutil.rmtree(folder)
    assert "2 keys loaded" in keys("add", CHARACTER_URL).output


def test_under_a_ceiling_what_does_not_fit_is_left_for_another_run(api: KeysApi) -> None:
    for _ in range(2):
        left = keys("add", CHARACTER_URL, "--max-points", "20")

        assert left.exit_code == 1
        assert "2 keys left" in left.output
        assert "no key fits under --max-points 20 after what the run spends first" in left.output
        assert "about 52 would fetch one" in left.output
        assert "goes on from here" not in left.output


def test_a_ceiling_with_room_for_a_key_goes_on_run_by_run(api: KeysApi) -> None:
    first = keys("add", CHARACTER_URL, "--max-points", "50")

    assert "1 key loaded" in first.output
    assert "1 key left for another run" in first.output
    assert "goes on from here" in first.output and "no key fits" not in first.output
    assert "2 keys loaded" in keys("add", CHARACTER_URL, "--max-points", "50").output


@pytest.mark.parametrize("reports", [1, 3, 6])
def test_the_figure_given_fetches_a_key(api: KeysApi, reports: int) -> None:
    api.started = int(time.time() * 1000) - 2 * 3_600_000  # every report can still grow
    api.cost = 2.0  # a whole key of the fixture then costs about what a real one does
    api.ranks = [
        api.rank(FIRST, 16, number, code=f"report{number}") for number in range(reports)
    ]

    left = keys("add", CHARACTER_URL, "--max-points", "30")
    figure = re.search(r"about (\d+) would fetch one", left.output)

    assert figure is not None, left.output
    assert reports == 1 or int(figure[1]) > 52
    again = keys("add", CHARACTER_URL, "--max-points", figure[1])
    assert "1 key loaded" in again.output, again.output


def damage_the_window_of_the_first_key() -> None:
    Path(f"keys-data/raw/{CODE}/{FIRST}/Resurrects.json.gz").write_bytes(b"not gzip")


def test_a_damaged_key_is_named_and_the_others_go_on(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    damage_the_window_of_the_first_key()

    again = keys("add", CHARACTER_URL)

    assert again.exit_code == 0, again.output
    assert "1 key loaded" in again.output
    assert f"{CODE}/{FIRST} was not fetched whole" in again.output


def test_a_damaged_key_does_not_stop_ask(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    damage_the_window_of_the_first_key()

    asked = keys("add", CHARACTER_URL, "--ask")

    assert asked.exit_code == 0, asked.output
    assert "0 keys to fetch" in asked.output
    assert "CharacterRuns" in asked.stderr


def test_a_key_fetched_and_never_loaded_is_loaded_by_the_next_add(api: KeysApi) -> None:
    keys("add", CHARACTER_URL, "--level", "15")
    # As an add stopped after this key was fetched leaves it: listed, on disk, not loaded.
    people_file = Path("keys-data/people.toml")
    [emberkin] = read_people(people_file)
    write_people(people_file, [with_key(emberkin, 47, KeyId(CODE, FIRST))])
    fetch_keys(api.client(), files_under(Path("keys-data")), [KeyId(CODE, FIRST)])

    again = keys("add", CHARACTER_URL, "--level", "15")

    assert "2 keys loaded" in again.output
    held = keys("query", "SELECT fight_id FROM keys ORDER BY 1")
    assert held.stdout == f"fight_id\n{FIRST}\n{SECOND}\n"


def test_a_key_renewed_beside_those_chosen_is_loaded_again_after_a_stop(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    api.started = int(time.time() * 1000) - 3 * HOUR_MS  # the report can still grow
    keys("add", CHARACTER_URL)
    ends = "SELECT fight_id, end_ms FROM keys ORDER BY 1"
    api.fights[0]["endTime"] += 60_000

    def stop(*_: object) -> None:
        raise KeyboardInterrupt

    with monkeypatch.context() as stopping:
        stopping.setattr(load, "_put_holders", stop)
        assert keys("add", CHARACTER_URL, "--level", "15").exit_code != 0
    assert keys("query", ends).stdout.splitlines()[1] == f"{FIRST},1920000"

    again = keys("add", CHARACTER_URL, "--level", "15")

    assert "2 keys loaded" in again.output
    assert keys("query", ends).stdout.splitlines()[1] == f"{FIRST},1980000"
    assert "1 key loaded" in keys("add", CHARACTER_URL, "--level", "15").output


def test_a_key_of_a_sample_alone_is_loaded_by_an_add_and_by_a_load(api: KeysApi) -> None:
    keys("add", CHARACTER_URL, "--level", "15")
    write_samples(Path("keys-data/samples.json"), [a_sample(KeyId(CODE, FIRST))])
    fetch_keys(api.client(), files_under(Path("keys-data")), [KeyId(CODE, FIRST)])
    drawn = "SELECT fight_id, keystone_level FROM reference_runs"

    again = keys("add", CHARACTER_URL, "--level", "15")

    assert "2 keys loaded" in again.output
    assert keys("query", drawn).stdout == f"fight_id,keystone_level\n{FIRST},16\n"

    rebuilt = keys("load")

    assert rebuilt.exit_code == 0, rebuilt.output
    assert keys("query", drawn).stdout == f"fight_id,keystone_level\n{FIRST},16\n"


def test_a_player_whose_answers_are_damaged_since_is_named_by_the_add_that_compares(
    api: KeysApi,
) -> None:
    theirs = [KeyId(CODE, number) for number in (50, 51, 52)]
    api.fights += [
        fight(one.fight_id, (2 + place) * HOUR_MS, 16) for place, one in enumerate(theirs)
    ]
    keys("add", CHARACTER_URL, "--level", "15")
    write_samples(Path("keys-data/samples.json"), [a_sample(*theirs)])
    stored = files_under(Path("keys-data"))
    fetch_keys(api.client(), stored, theirs)
    assert "4 keys loaded" in keys("load").output
    (stored.directory(CODE, 50) / "Casts.json.gz").write_bytes(b"not gzip")

    added = keys("add", CHARACTER_URL, "--level", "16")

    assert added.exit_code == 0, added.output
    said = plain(added.stderr)
    assert (
        f"{CODE}/50 is in the base but could not be compared. Until it can be, its measures, or "
        "its part in those of the keys it is compared with, are missing: "
    ) in said


@pytest.mark.parametrize(
    "again", [("add", CHARACTER_URL), ("references", CHARACTER_URL, "--count", "3")]
)
def test_measures_a_stopped_load_left_are_made_by_a_command_with_nothing_to_fetch(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch, again: tuple[str, ...]
) -> None:
    theirs = [KeyId(CODE, number) for number in (50, 51, 52)]
    api.fights += [
        fight(one.fight_id, (2 + place) * HOUR_MS, 16) for place, one in enumerate(theirs)
    ]
    keys("add", CHARACTER_URL)
    write_samples(Path("keys-data/samples.json"), [
        a_sample(*theirs, kind="level", wanted=3), a_sample(*theirs, kind="best", wanted=3),
    ])
    fetch_keys(api.client(), files_under(Path("keys-data")), theirs)
    counted = "SELECT count(DISTINCT (fight_id, kind)) FROM measures"

    def stop(*_: object) -> None:
        raise KeyboardInterrupt

    with monkeypatch.context() as stopping:
        stopping.setattr(load, "measure_rows", stop)
        stopped = keys("load")

    assert stopped.exit_code != 0
    assert "Measuring 2 keys beside their samples, which may take minutes" in stopped.stderr
    assert keys("query", "SELECT count(*) FROM keys").stdout.splitlines()[1:] == ["5"]
    assert keys("query", counted).stdout.splitlines()[1:] == ["0"]
    api.asked.clear()

    done = keys(*again)

    assert done.exit_code == 0, done.output
    assert "Measuring 2 keys beside their samples" in done.stderr
    assert {name for name, _ in api.asked} == {"Zone", "CharacterRuns"}
    assert keys("query", counted).stdout.splitlines()[1:] == ["4"]


def test_a_closing_quota_read_that_fails_keeps_what_was_fetched(
    api: KeysApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = WclClient.rate_limit
    reads: list[None] = []

    def failing(client: WclClient) -> RateLimit:
        reads.append(None)
        if len(reads) > 1:
            raise WclError("the quota read failed")
        return real(client)

    monkeypatch.setattr(WclClient, "rate_limit", failing)

    added = keys("add", CHARACTER_URL)

    assert added.exit_code == 0, added.output
    assert "2 keys loaded" in added.output
    assert "the quota read failed" in added.stderr
    assert "CharacterRuns" in added.stderr


def test_a_purge_says_how_many_of_a_guest_s_keys_are_on_disk(api: KeysApi) -> None:
    keys("add", GUEST_URL, "--guest", "--max-points", "20")

    counted = keys("purge", "--character", GUEST_URL)
    removed = keys("purge", "--character", GUEST_URL, "--yes")

    assert "2 keys to remove" in counted.output
    assert "0 of those 2 are on disk" in counted.output
    assert "2 keys removed, 0 of them on disk" in removed.output
    assert "never fetched" not in removed.output


def test_a_key_nobody_holds_is_not_loaded_by_an_add(api: KeysApi) -> None:
    keys("add", CHARACTER_URL, "--level", "15")
    # On disk and in nobody's list, as a character taken out of the file by hand leaves a key.
    fetch_keys(api.client(), files_under(Path("keys-data")), [KeyId(CODE, FIRST)])

    again = keys("add", CHARACTER_URL, "--level", "15")

    assert "1 key loaded" in again.output
    assert keys("query", "SELECT fight_id FROM keys").stdout == f"fight_id\n{SECOND}\n"


def while_fetching(api: KeysApi, do: Any) -> None:
    """Do this once, when the API is asked for a key's casts."""
    answer, done = api.answer, False

    def answering(name: str, variables: dict[str, Any]) -> dict[str, Any]:
        nonlocal done
        if name == "Casts" and not done:
            done = True
            do()
        return answer(name, variables)

    api.answer = answering  # type: ignore[method-assign]


@pytest.mark.parametrize(
    "arguments",
    [
        ("purge", "--character", GUEST_URL, "--yes"),
        ("add", GUEST_URL, "--guest"),
        ("load",),
    ],
)
def test_a_command_that_writes_is_refused_while_an_add_runs(
    api: KeysApi, arguments: tuple[str, ...]
) -> None:
    keys("add", GUEST_URL, "--guest", "--level", "15")
    seen: list[Result] = []
    while_fetching(api, lambda: seen.append(keys(*arguments)))

    added = keys("add", CHARACTER_URL)

    [refused] = seen
    assert refused.exit_code == 1
    assert "another `wowperf keys` command is running" in refused.output
    assert added.exit_code == 0, added.output
    assert "2 keys loaded" in added.output
    assert [one.name for one in read_people(Path("keys-data/people.toml"))] == [
        "Stonewake", "Emberkin",
    ]


def test_ask_and_a_count_of_a_purge_need_no_lock(api: KeysApi) -> None:
    keys("add", GUEST_URL, "--guest", "--level", "15")

    with alone(Path("keys-data")):
        asked = keys("add", CHARACTER_URL, "--ask")
        counted = keys("purge", "--character", GUEST_URL)

    assert asked.exit_code == 0, asked.output
    assert counted.exit_code == 0, counted.output


def test_a_purge_with_nothing_kept_makes_no_folder(api: KeysApi) -> None:
    refused = keys("purge", "--character", GUEST_URL, "--yes")

    assert refused.exit_code == 1 and "No key is kept" in refused.output
    assert not Path("keys-data").exists()


@pytest.mark.parametrize(
    ("running", "gone"),
    [
        (("add", CHARACTER_URL), "Emberkin"),
        (("add", CHARACTER_URL), "Stonewake"),
        (("add", GUEST_URL, "--guest"), "Stonewake"),
    ],
)
def test_an_add_never_deletes_an_answer(
    api: KeysApi, running: tuple[str, ...], gone: str
) -> None:
    keys("add", GUEST_URL, "--guest", "--level", "15")
    people_file = Path("keys-data/people.toml")
    while_fetching(api, lambda: write_people(
        people_file, [one for one in read_people(people_file) if one.name != gone]
    ))

    keys(*running)

    for fight_id in (FIRST, SECOND):
        assert Path(f"keys-data/raw/{CODE}/{fight_id}/Resurrects.json.gz").exists()


def test_a_load_says_what_completes_a_key_partly_fetched(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    Path(f"keys-data/raw/{CODE}/{FIRST}/Casts.json.gz").unlink()

    loaded = keys("load")

    assert f"{CODE}/{FIRST} was left out of the base" in loaded.output
    assert COMPLETED_BY in loaded.output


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
    assert not Path("keys-data").exists()


def test_a_guest_is_counted_then_removed(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    keys("add", GUEST_URL, "--guest", "--level", "15")

    counted = keys("purge", "--character", GUEST_URL)
    line = "Stonewake: 0 keys to remove, 1 kept for another reason too"
    assert counted.stdout.splitlines()[0] == line
    assert "Nothing was removed" in counted.output
    assert len(read_people(Path("keys-data/people.toml"))) == 2

    removed = keys("purge", "--character", GUEST_URL, "--yes")
    assert removed.exit_code == 0
    assert removed.stdout.splitlines()[0] == (
        "Stonewake: 0 keys removed, 1 kept for another reason too"
    )
    assert [one.name for one in read_people(Path("keys-data/people.toml"))] == ["Emberkin"]


def test_a_guest_s_notes_are_counted_then_removed_with_them(api: KeysApi) -> None:
    keys("add", GUEST_URL, "--guest", "--level", "15")
    folder = Path("keys-data/notes/eu-argent-dawn-stonewake")
    folder.mkdir(parents=True)
    for name in ("47-blood-2027-01-02.toml", "47-blood-2027-02-02.toml", "mine.txt"):
        (folder / name).write_text("", encoding="utf-8")

    samples = keys("purge", "--character", GUEST_URL, "--references")
    counted = keys("purge", "--character", GUEST_URL)
    assert "note" not in samples.output
    assert "; 2 notes to remove\n" in counted.stdout
    assert len(list(folder.iterdir())) == 3

    removed = keys("purge", "--character", GUEST_URL, "--yes")

    assert "; 2 notes removed\n" in removed.stdout
    assert f"{folder} is not empty and stays" in removed.stdout


@pytest.mark.parametrize(
    ("arguments", "said"),
    [
        ((), "give --character, --references or both"),
        (("--zone", "47"), "give --character, --references or both"),
        (("--character", GUEST_URL, "--zone", "47"), "--zone goes with --references"),
    ],
)
def test_a_purge_that_does_not_say_what_goes_is_refused(
    api: KeysApi, arguments: tuple[str, ...], said: str
) -> None:
    keys("add", GUEST_URL, "--guest", "--level", "15")

    refused = keys("purge", *arguments, "--yes")

    assert refused.exit_code == 2
    assert said in plain(refused.stderr)
    assert len(read_people(Path("keys-data/people.toml"))) == 1


def test_samples_are_removed_as_asked_and_a_guest_takes_their_own_alone(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)
    keys("add", GUEST_URL, "--guest", "--level", "15")
    ours = a_sample(KeyId("zzTheirReport", FIRST))
    theirs = a_sample(KeyId("zzTheirReport", SECOND), name="Stonewake")
    earlier = a_sample(KeyId("zzTheirReport", 3), name="Stonewake", kind="best", zone_id=46)
    file = Path("keys-data/samples.json")
    write_samples(file, [ours, theirs, earlier])

    removed = keys("purge", "--references", "--character", GUEST_URL, "--zone", "47", "--yes")

    assert removed.exit_code == 0, removed.output
    assert "the samples of Stonewake in zone 47: 1 key removed" in removed.output
    assert read_samples(file) == (ours, earlier)
    assert len(read_people(Path("keys-data/people.toml"))) == 2

    guest = keys("purge", "--character", GUEST_URL, "--yes")

    assert guest.exit_code == 0, guest.output
    assert read_samples(file) == (ours,)


def three_samples() -> tuple[Path, tuple[Sample, Sample, Sample]]:
    """One of ours and two of Stonewake's, the last of an earlier season, each with a key."""
    keys("add", CHARACTER_URL)
    keys("add", GUEST_URL, "--guest", "--level", "15")
    samples = (
        a_sample(KeyId("zzTheirReport", FIRST)),
        a_sample(KeyId("zzTheirReport", SECOND), name="Stonewake"),
        a_sample(KeyId("zzTheirReport", 3), name="Stonewake", kind="best", zone_id=46),
    )
    file = Path("keys-data/samples.json")
    write_samples(file, samples)
    return file, samples


EARLIER_URL = GUEST_URL.replace("zone=47", "zone=46")


def test_the_address_s_zone_limits_the_samples_and_zone_wins_over_it(api: KeysApi) -> None:
    file, (ours, theirs, _) = three_samples()

    keys("purge", "--references", "--character", EARLIER_URL, "--yes")
    assert read_samples(file) == (ours, theirs)

    keys("purge", "--references", "--character", EARLIER_URL, "--zone", "47", "--yes")
    assert read_samples(file) == (ours,)


def test_a_guest_goes_whole_whatever_zone_their_address_names(api: KeysApi) -> None:
    file, (ours, _, _) = three_samples()

    keys("purge", "--character", EARLIER_URL, "--yes")

    assert read_samples(file) == (ours,)
    assert [one.name for one in read_people(Path("keys-data/people.toml"))] == ["Emberkin"]


@pytest.mark.parametrize(
    ("arguments", "who", "rest", "samples"),
    [
        (("--references",), "every sample", "0 kept for another reason too", "3 samples"),
        (
            ("--references", "--character", EARLIER_URL), "the samples of Stonewake in zone 46",
            "0 kept for another reason too", "1 sample",
        ),
        (("--character", GUEST_URL), "Stonewake", "1 kept for another reason too", "2 samples"),
    ],
)
def test_a_purge_counts_the_samples_it_takes(
    api: KeysApi, arguments: tuple[str, ...], who: str, rest: str, samples: str
) -> None:
    three_samples()
    gone = {"3 samples": "3 keys", "1 sample": "1 key", "2 samples": "2 keys"}[samples]
    on_disk = f", 0 of them on disk, {rest}; {samples} removed"

    counted = keys("purge", *arguments)
    removed = keys("purge", *arguments, "--yes")

    assert counted.stdout.splitlines()[0] == f"{who}: {gone} to remove, {rest}; {samples} to remove"
    assert removed.stdout.splitlines()[0] == f"{who}: {gone} removed{on_disk}"


def test_a_guest_s_removal_says_that_their_page_stays_and_leaves_it(api: KeysApi) -> None:
    keys("add", GUEST_URL, "--guest", "--level", "15")
    written = keys("page", GUEST_URL)
    assert written.exit_code == 0, written.output
    [page] = Path("out/keys").iterdir()

    for arguments in ((), ("--yes",)):
        said = keys("purge", "--character", GUEST_URL.replace("Stonewake", "STONEWAKE"), *arguments)

        assert said.exit_code == 0, said.output
        (line,) = [one for one in said.stdout.splitlines() if "`wowperf keys page`" in one]
        assert str(page) in line and "--out" in line
        assert page.exists()


@pytest.mark.parametrize("arguments", [(), ("--character", GUEST_URL)])
@pytest.mark.parametrize("yes", [(), ("--yes",)])
def test_a_removal_of_samples_says_nothing_of_a_page(
    api: KeysApi, arguments: tuple[str, ...], yes: tuple[str, ...]
) -> None:
    three_samples()

    said = keys("purge", "--references", *arguments, *yes)

    assert said.exit_code == 0, said.output
    assert "page" not in said.output


def test_a_purge_of_samples_leaves_a_comment_in_the_file_of_people(api: KeysApi) -> None:
    three_samples()
    people = Path("keys-data/people.toml")
    people.write_text(people.read_text("utf-8") + "# written by hand\n", "utf-8")

    removed = keys("purge", "--references", "--yes")

    assert removed.exit_code == 0, removed.output
    assert "# written by hand" in people.read_text("utf-8")


@pytest.mark.parametrize("yes", [(), ("--yes",)])
def test_a_purge_of_samples_with_nothing_kept_is_refused_and_creates_nothing(
    api: KeysApi, yes: tuple[str, ...]
) -> None:
    refused = keys("purge", "--references", *yes)

    assert refused.exit_code == 1
    assert refused.stderr == "No sample is kept\n"
    assert not Path("keys-data").exists()


def test_one_s_own_keys_are_not_purged(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)

    refused = keys("purge", "--character", CHARACTER_URL, "--yes")

    assert refused.exit_code == 1 and "kept as yours" in refused.output


def test_the_schema_names_every_table_and_every_view(api: KeysApi) -> None:
    keys("add", CHARACTER_URL)

    schema = keys("query", "--schema")

    assert "table damage_by_ability" in schema.output
    assert "not the dungeon's time limit" in schema.output
    assert "view runs\n  one row for each key" in schema.output
    assert "view reference_runs\n  one row for each player" in schema.output


@pytest.mark.parametrize(("relation", "said"), [
    ("table samples", "`loaded` counts those whose key the base holds"),
    ("view reference_runs", "a player whose key is not loaded has no row here"),
    ("view reference_runs", "read against `loaded`, in `samples`"),
    ("view runs", "a key that is not loaded has no row here"),
])
def test_the_schema_says_that_a_key_not_loaded_has_no_row(
    api: KeysApi, relation: str, said: str
) -> None:
    keys("add", CHARACTER_URL)

    schema = keys("query", "--schema").output

    note = schema.split(f"{relation}\n", 1)[1].split("\nview ", 1)[0].split("\ntable ", 1)[0]
    assert said in " ".join(note.split())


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
