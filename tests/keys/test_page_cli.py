# ABOUTME: `keys page`, from the raw answers of a small report to the file it writes.
# ABOUTME: Which season and specialisation it takes, what it refuses, and that it asks for nothing.

from pathlib import Path

import pytest
from typer.testing import CliRunner, Result

from tests.keys.compared import (
    EARLIER,
    OWN,
    PLAYED,
    ComparedApi,
    fetched,
    files_under,
    the_character,
    the_sample,
)
from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.keys.load import load_keys
from wowperf.keys.tables import open_base

CHARACTER = "https://www.warcraftlogs.com/character/eu/argent-dawn/emberkin"


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The data of a character with two keys and one whole sample, and no way to the API."""
    monkeypatch.chdir(tmp_path)
    for name in ("WCL_CLIENT_ID", "WCL_CLIENT_SECRET"):
        monkeypatch.delenv(name, raising=False)
    root = tmp_path / "keys-data"
    fetched(root, ComparedApi({OWN.fight_id: 4}))
    load_keys(
        root / "keys.duckdb", files_under(root), [the_character(OWN, EARLIER)],
        [the_sample(), the_sample(*PLAYED[:1], kind="best")],
    )
    return tmp_path


def page(*arguments: str) -> Result:
    return CliRunner().invoke(app, ["keys", "page", *arguments])


def test_the_page_is_written_and_what_it_reads_is_counted(folder: Path) -> None:
    done = page(CHARACTER)

    assert done.exit_code == 0, done.output
    assert "2 of 2 keys read beside the sample `level`\n" in done.stdout
    assert "0 of 2 keys read beside the sample `best`, 2 too few\n" in done.stdout
    written = folder / "out" / "keys" / "eu-argent-dawn-emberkin.html"
    html = written.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert_every_tooltip_is_named(html)
    assert "Arcane Blast" in html
    # Neither another of the party nor a player of a sample.
    assert "Stonewake" not in html


def test_a_key_without_a_specialisation_is_counted_as_such(folder: Path) -> None:
    con = open_base(folder / "keys-data" / "keys.duckdb")
    con.execute("UPDATE players SET spec = NULL WHERE fight_id = ?", [EARLIER.fight_id])
    con.close()

    done = page(CHARACTER)

    assert "1 of 2 keys read beside the sample `level`, 1 unknown spec\n" in done.stdout


@pytest.mark.parametrize(
    ("arguments", "said"),
    [
        (["https://www.warcraftlogs.com/character/eu/argent-dawn/bríala"], "holds no key of"),
        ([f"{CHARACTER}?zone=48"], "in zone 48: those it holds are of 47"),
        ([CHARACTER, "--spec", "Fire"], "in zone 47 as Fire: it holds Arcane"),
        ([CHARACTER, "--data-dir", "elsewhere"], "There is no base of keys"),
    ],
)
def test_what_cannot_be_read_is_refused_and_no_page_is_written(
    folder: Path, arguments: list[str], said: str
) -> None:
    done = page(*arguments)

    assert done.exit_code == 1
    assert said in plain(done.stderr)
    assert not (folder / "out").exists()


def test_a_base_that_cannot_be_read_is_named_and_no_page_is_written(folder: Path) -> None:
    base = Path("keys-data") / "keys.duckdb"
    con = open_base(base)
    con.execute("ALTER TABLE measures DROP COLUMN kind")
    con.close()

    done = page(CHARACTER)

    assert done.exit_code == 1
    assert isinstance(done.exception, SystemExit)
    assert f"Reading the keys of emberkin from {base} failed: " in done.stderr
    assert not (folder / "out").exists()


def test_the_help_says_that_a_character_has_one_file() -> None:
    said = " ".join(plain(page("--help").stdout).replace("│", " ").split())

    assert "one file a character, replaced whatever the season or the specialisation" in said


def test_the_zone_of_the_option_wins_over_that_of_the_address(folder: Path) -> None:
    assert page(f"{CHARACTER}?zone=48", "--zone", "47").exit_code == 0
