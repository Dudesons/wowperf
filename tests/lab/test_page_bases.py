# ABOUTME: Command-level tests for where the lab's five pages are read from: the local base, the
# ABOUTME: shared one, or the two as one. The same page comes out, and which answered is said.

import os
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import duckdb
import pytest
import typer.main
from obstore.store import LocalStore
from typer.testing import CliRunner

from tests.lab.built_once import copy_of
from tests.lab.fixture import CODE, LabApi
from tests.lab.folder_bucket import FolderBucket
from tests.lab.shared_night import (
    build_kills_alone,
    build_night_alone,
    build_night_and_every_kill,
    build_night_and_kills_elsewhere,
    build_shared_night,
)
from tests.lab.strat_files import write_strategy
from tests.lab.test_lab_cli import wire
from tests.lab.test_mirror import garble, send
from tests.lab.two_sides import TWINS, their_report
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.lab.bases import asks_night, open_both
from wowperf.lab.bucket import (
    BUCKET,
    SETTINGS,
    Bucket,
    BucketError,
    BucketUnreachable,
    open_bucket,
)
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import SCHEMA_VERSION, connect, load_into

runner = CliRunner()

PAGES: dict[str, tuple[str, ...]] = {
    "night": ("night", CODE, "--boss", str(TWINS)),
    "player": ("player", "Emberkin", "--boss", str(TWINS)),
    "boss": ("boss", str(TWINS)),
    "plan": ("plan", CODE, "--boss", str(TWINS)),
    "strat": ("strat", CODE, "--boss", str(TWINS)),
}


@pytest.fixture(autouse=True)
def lab_api(monkeypatch: pytest.MonkeyPatch) -> LabApi:
    """Warcraft Logs, which no page here may ask anything of."""
    return wire(monkeypatch, LabApi())


class Refusing(FolderBucket):
    """A bucket that fails when it is asked anything."""

    def read(self, name: str) -> bytes | None:
        raise AssertionError(f"the shared base was asked for {name}")


class Away(FolderBucket):
    def read(self, name: str) -> bytes | None:
        raise BucketUnreachable("The bucket did not answer")


class Revoked(FolderBucket):
    def read(self, name: str) -> bytes | None:
        raise BucketError("The bucket refused the key")


def share(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, build: Callable[[Path], None],
    kind: type[Bucket] = Bucket,
) -> None:
    """Name a bucket that holds what `build` makes, exported."""
    root = tmp_path / "sender"
    root.mkdir()
    copy_of(build, root)
    folder = str(tmp_path / "bucket")
    send(root / "lab.duckdb", FolderBucket(LocalStore(folder, mkdir=True)))
    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: kind(LocalStore(folder)))


def build_an_unrelated_kill(root: Path) -> None:
    """A local base that holds nothing of the night, nor any kill the shared one has."""
    store = RawStore(root / "raw")
    their_report(store, "otherkill", (22,))
    load_into(root / "lab.duckdb", store, "others", "otherkill")


def a_lab(root: Path, build: Callable[[Path], None] | None) -> Path:
    root.mkdir()
    if build is not None:
        copy_of(build, root)
    return root


def draw(data_dir: Path, page: str, *options: str) -> Any:
    out = [] if page == "plan" else ["--out", str(data_dir / "out")]
    if page == "strat":
        named = write_strategy(data_dir / "strats", encounter=TWINS, difficulty=4)
        out += ["--strat", str(named)]
    return runner.invoke(
        app, ["lab", *PAGES[page], *options, *out, "--data-dir", str(data_dir)]
    )


def written(data_dir: Path) -> dict[str, bytes]:
    return {
        path.relative_to(data_dir).as_posix(): path.read_bytes()
        for folder in ("out", "plans") for path in (data_dir / folder).rglob("*")
        if path.is_file()
    }


SOURCES: dict[str, tuple[Callable[[Path], None] | None, Callable[[Path], None], str]] = {
    "the shared base alone": (None, build_shared_night, "the shared base answered"),
    "our night here, the kills there": (
        build_night_alone, build_kills_alone, "the local base and the shared one answered"
    ),
    "the kills here, our night there": (
        build_kills_alone, build_night_alone, "the local base and the shared one answered"
    ),
}


@pytest.mark.parametrize("source", SOURCES)
@pytest.mark.parametrize("page", PAGES)
def test_a_page_is_the_same_file_whichever_base_answers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, lab_api: LabApi, page: str, source: str
) -> None:
    whole = a_lab(tmp_path / "whole", build_shared_night)
    assert draw(whole, page).exit_code == 0
    here, there, said = SOURCES[source]
    share(monkeypatch, tmp_path, there)
    other = a_lab(tmp_path / "other", here)
    lab_api.calls.clear()

    result = draw(other, page)

    assert result.exit_code == 0, result.stderr
    assert written(other) == written(whole) != {}
    if (page, source) == ("strat", "our night here, the kills there"):
        said = "the local base answered"
    assert said in result.stderr
    assert lab_api.calls == []


@pytest.mark.parametrize("page", [page for page in PAGES if page != "strat"])
def test_the_kills_of_the_boss_are_found_in_reports_held_here_for_another_boss(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, page: str
) -> None:
    whole = a_lab(tmp_path / "whole", build_night_and_every_kill)
    assert draw(whole, page).exit_code == 0
    share(monkeypatch, tmp_path, build_kills_alone)
    here = a_lab(tmp_path / "here", build_night_and_kills_elsewhere)

    result = draw(here, page)

    assert result.exit_code == 0, result.stderr
    assert "the local base and the shared one answered" in result.stderr
    assert NOT_ENOUGH not in result.stderr
    assert written(here) == written(whole) != {}


@pytest.mark.parametrize("page", PAGES)
def test_a_local_base_that_is_enough_asks_the_shared_one_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, page: str
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, Refusing)

    result = draw(a_lab(tmp_path / "here", build_shared_night), page)

    assert result.exit_code == 0, result.stderr
    assert "the local base answered; --source bucket asks the shared one" in result.stderr


NOT_ENOUGH = "not enough kills of other guilds were found near our night to set the page beside"


def test_with_no_bucket_named_a_night_without_kills_is_drawn_and_says_what_brings_them(
    tmp_path: Path
) -> None:
    result = draw(a_lab(tmp_path / "here", build_night_alone), "night")

    assert result.exit_code == 0, result.stderr
    assert NOT_ENOUGH in result.stderr
    assert "wowperf lab references" in result.stderr
    assert "--source bucket" not in result.stderr
    assert "answered" not in result.stderr


def test_a_night_with_no_item_level_is_not_told_that_too_few_kills_are_here(
    tmp_path: Path
) -> None:
    here = a_lab(tmp_path / "here", build_shared_night)
    con = connect(here / "lab.duckdb")
    con.execute("UPDATE players SET item_level = NULL WHERE report_code = ?", [CODE])
    con.close()

    result = draw(here, "night")

    assert result.exit_code == 0, result.stderr
    assert NOT_ENOUGH in result.stderr


def test_a_night_without_kills_in_either_base_names_a_draw_alone(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    share(monkeypatch, tmp_path, build_night_alone)

    result = draw(a_lab(tmp_path / "here", build_night_alone), "night")

    assert result.exit_code == 0, result.stderr
    assert "the local base and the shared one answered" in result.stderr
    assert NOT_ENOUGH in result.stderr
    assert "wowperf lab references" in result.stderr
    assert "--source bucket" not in result.stderr


def test_a_night_without_kills_in_the_shared_base_alone_names_a_draw_alone(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    share(monkeypatch, tmp_path, build_night_alone)

    result = draw(a_lab(tmp_path / "here", None), "night", "--source", "bucket")

    assert result.exit_code == 0, result.stderr
    assert NOT_ENOUGH in result.stderr
    assert "wowperf lab references" in result.stderr
    assert "--source bucket" not in result.stderr


def test_an_item_level_given_for_a_boss_we_pulled_is_refused_and_asks_the_shared_base_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, Refusing)

    result = draw(a_lab(tmp_path / "here", build_night_alone), "boss", "--item-level", "700")

    check_refused(result, "--item-level is for a boss we have not pulled")
    assert "wowperf lab references" not in result.stderr


@pytest.mark.parametrize("why", [Away, Revoked])
def test_a_shared_base_that_cannot_be_read_leaves_the_page_to_the_local_one(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, why: type[Bucket]
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, why)

    result = draw(a_lab(tmp_path / "here", build_night_alone), "night")

    assert result.exit_code == 0, result.stderr
    assert "the local base answered alone" in result.stderr
    assert "The bucket" in result.stderr


@pytest.mark.parametrize("why", [Away, Revoked])
@pytest.mark.parametrize("here", [None, build_kills_alone])
def test_a_shared_base_that_cannot_be_read_stops_a_page_the_local_one_lacks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, lab_api: LabApi, why: type[Bucket],
    here: Callable[[Path], None] | None,
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, why)
    root = a_lab(tmp_path / "here", here)
    lab_api.calls.clear()

    result = draw(root, "night")

    assert result.exit_code == 1
    assert "The bucket" in result.stderr
    assert lab_api.calls == []


@pytest.mark.parametrize("page", PAGES)
def test_the_local_source_named_asks_the_shared_base_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, page: str
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, Refusing)

    result = draw(a_lab(tmp_path / "here", None), page, "--source", "local")

    assert result.exit_code == 1
    assert "There is no lab database" in plain(result.stderr)


def test_the_shared_source_named_leaves_the_local_base_out(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    share(monkeypatch, tmp_path, build_kills_alone)

    result = draw(a_lab(tmp_path / "here", build_shared_night), "night", "--source", "bucket")

    assert result.exit_code == 1
    assert "is not in the lab database" in plain(result.stderr)


def mirrored(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """A lab with our night, beside a shared base of the kills alone, its mirror already made."""
    share(monkeypatch, tmp_path, build_kills_alone)
    here = a_lab(tmp_path / "here", build_night_alone)
    assert draw(here, "night").exit_code == 0
    shutil.rmtree(here / "out")
    return here


def without_the_night(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, local: Callable[[Path], None] | None
) -> Path:
    """A lab without our night, beside a shared base that has it, its mirror already made."""
    share(monkeypatch, tmp_path, build_shared_night)
    here = a_lab(tmp_path / "here", local)
    assert draw(here, "night").exit_code == 0
    shutil.rmtree(here / "out")
    return here


def of_a_kill(here: Path, table: str) -> Path:
    [file] = here.glob(f"mirror/*/others/refkillB/*/{table}.parquet")
    return file


def check_refused(result: Any, reason: str) -> None:
    assert result.exit_code == 1, result.stderr
    assert result.exception is None or isinstance(result.exception, SystemExit)
    assert reason in plain(result.stderr)
    assert "refkill" not in result.stdout + result.stderr


def check_alone(result: Any, here: Path) -> None:
    assert result.exit_code == 0, result.stderr
    assert "the local base answered alone" in result.stderr
    assert list((here / "out").glob("*.html"))
    assert "refkill" not in result.stdout + result.stderr


def test_a_file_of_the_mirror_without_its_footer_leaves_the_page_to_the_local_base(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    here = mirrored(monkeypatch, tmp_path)
    of_a_kill(here, "fights").write_bytes(b"not Parquet at all, by any reading")

    check_alone(draw(here, "night"), here)


@pytest.mark.parametrize("table", ["fights", "reference_kills"])
def test_a_file_found_garbled_as_the_two_are_compared_leaves_the_page_to_the_local_base(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, table: str
) -> None:
    share(monkeypatch, tmp_path, build_kills_alone)
    here = a_lab(tmp_path / "here", build_night_and_kills_elsewhere)
    assert draw(here, "night").exit_code == 0
    shutil.rmtree(here / "out")
    garble(of_a_kill(here, table))

    result = draw(here, "night")

    check_alone(result, here)
    assert "missing or damaged" in plain(result.stderr)


def test_a_file_found_garbled_by_the_ask_leaves_the_page_to_the_local_base(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    here = mirrored(monkeypatch, tmp_path)
    garble(of_a_kill(here, "fights"))

    result = draw(here, "night")

    check_alone(result, here)
    assert "missing or damaged" in plain(result.stderr)


def test_a_file_found_garbled_as_the_page_is_drawn_stops_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    here = mirrored(monkeypatch, tmp_path)
    garble(of_a_kill(here, "damage_taken"))

    result = draw(here, "night")

    check_refused(result, "missing or damaged")
    assert not (here / "out").exists()


@pytest.mark.parametrize("table", ["fights", "damage_taken"])
@pytest.mark.parametrize("local", [None, build_an_unrelated_kill])
def test_a_garbled_file_stops_a_page_the_local_base_holds_nothing_of(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, table: str,
    local: Callable[[Path], None] | None,
) -> None:
    here = without_the_night(monkeypatch, tmp_path, local)
    garble(of_a_kill(here, table))

    result = draw(here, "night")

    check_refused(result, "missing or damaged")
    assert not (here / "out").exists()


def of_duckdb(here: Path) -> duckdb.IOException:
    """An error of DuckDB's own that names a file of the mirror, which reads whole."""
    named = f"{(here / 'mirror').as_posix()}/v{SCHEMA_VERSION}/others/refkillB/1/x.parquet"
    return duckdb.IOException(f'Cannot open file "{named}": in use')


def fail_the_ask_of_the_shared_base(
    monkeypatch: pytest.MonkeyPatch, here: Path, asked_before: int
) -> None:
    """The ask of a night's page raises once it has been asked `asked_before` times, which is
    once where there is a local base to look at first."""
    def failing(*args: Any, **kwargs: Any) -> Any:
        inner, seen = asks_night(*args, **kwargs), [0]

        def ask(con: Any) -> Any:
            seen[0] += 1
            if seen[0] > asked_before:
                raise of_duckdb(here)
            return inner(con)

        return ask

    monkeypatch.setattr("wowperf.cli.asks_night", failing)


def test_an_error_of_duckdb_at_the_ask_leaves_the_page_to_the_local_base(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    here = mirrored(monkeypatch, tmp_path)
    fail_the_ask_of_the_shared_base(monkeypatch, here, 1)

    result = draw(here, "night")

    check_alone(result, here)
    assert "could not be read: ask again" in plain(result.stderr)


def test_an_error_of_duckdb_at_the_ask_stops_a_page_the_local_base_lacks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    here = without_the_night(monkeypatch, tmp_path, None)
    fail_the_ask_of_the_shared_base(monkeypatch, here, 0)

    check_refused(draw(here, "night"), "could not be read: ask again")


def test_an_error_of_duckdb_as_the_page_is_drawn_stops_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    here = mirrored(monkeypatch, tmp_path)

    def fail(*args: Any) -> None:
        raise of_duckdb(here)

    monkeypatch.setattr("wowperf.lab.night.read_life", fail)

    result = draw(here, "night")

    check_refused(result, "could not be read: ask again")
    assert not (here / "out").exists()


@pytest.mark.parametrize("why", ["the ask", "the page"])
def test_the_shared_base_is_closed_after_a_page_that_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, why: str
) -> None:
    here = mirrored(monkeypatch, tmp_path)
    opened: list[Any] = []
    def keeping(*args: Any) -> Any:
        opened.append(open_both(*args))
        return opened[-1]

    monkeypatch.setattr("wowperf.cli.open_both", keeping)

    def fail(*args: Any) -> None:
        raise ValueError("no page")

    if why == "the ask":
        fail_the_ask_of_the_shared_base(monkeypatch, here, 1)
    else:
        monkeypatch.setattr("wowperf.lab.night.read_life", fail)

    draw(here, "night")

    [con] = opened
    with pytest.raises(duckdb.ConnectionException):
        con.execute("SELECT 1")


def name_part_of_a_bucket(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in SETTINGS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(BUCKET, "a-bucket")
    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: open_bucket(os.environ))


def test_a_bucket_partly_named_leaves_a_local_base_that_is_enough_to_draw_the_page(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    name_part_of_a_bucket(monkeypatch)

    result = draw(a_lab(tmp_path / "here", build_shared_night), "night")

    assert result.exit_code == 0, result.stderr
    assert "the local base answered" in result.stderr


def test_a_bucket_partly_named_stops_a_page_the_local_base_lacks_and_says_what_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    name_part_of_a_bucket(monkeypatch)

    result = draw(a_lab(tmp_path / "here", None), "night")

    check_refused(result, "The bucket's settings lack")
    assert all(name in plain(result.stderr) for name in SETTINGS if name != BUCKET)


def help_of(page: str) -> str:
    lab: Any = typer.main.get_command(app)
    return " ".join(lab.commands["lab"].commands[page].help.split())


def test_the_help_of_a_boss_s_page_says_that_it_spends_nothing() -> None:
    assert (
        "Spends nothing: reads the local base, and the shared one where that lacks something of "
        "the page." in help_of("boss")
    )


@pytest.mark.parametrize("page", [each for each in PAGES if each != "boss"])
def test_the_help_of_a_page_of_a_night_says_that_it_may_spend_quota(page: str) -> None:
    said = help_of(page)

    assert "Reads the local base, the shared one where that lacks something of the page," in said
    assert "from Warcraft Logs, which spends quota; with --source, nothing is fetched." in said
    assert "offline" not in said.lower()


def test_the_help_of_the_lab_does_not_say_it_is_offline() -> None:
    lab: Any = typer.main.get_command(app)

    assert lab.commands["lab"].help == "The raid lab: whole raid nights in a local database."
