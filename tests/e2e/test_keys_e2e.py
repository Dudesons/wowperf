# ABOUTME: Real keys kept by `wowperf keys`, one of a character then two samples, then removed.
# ABOUTME: Excluded from the default suite because it needs a network and spends API quota.

"""Asserts shapes and invariants only, never a name: the character is a real person, named only
in the untracked `.env`. The ceilings leave room for the rankings, and for one key or for two
samples of three."""

import csv
import io
import os
import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.cli import app
from wowperf.keys.people import KeyId, read_people, write_people
from wowperf.keys.samples import read_samples
from wowperf.keys.tables import KEY_TABLES

pytestmark = pytest.mark.e2e

QUIET = {"deaths", "resurrections", "healing", "missing_streams"}
"""The tables a good key may leave empty: nobody died in it, or nothing is missing."""


def character() -> str:
    apply_dotenv(Path.cwd() / ".env", os.environ)
    url = os.environ.get("WOWPERF_E2E_CHARACTER")
    if not url:
        pytest.fail(
            "Set WOWPERF_E2E_CHARACTER in .env to a character URL with ?zone=<id>; "
            "see .env.example."
        )
    return url


def test_a_real_key_is_kept_asked_about_and_removed(tmp_path: Path) -> None:
    url = character()

    def keys(*arguments: str) -> str:
        result = CliRunner().invoke(app, ["keys", *arguments, "--data-dir", str(tmp_path)])
        assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"
        return result.stdout

    added = keys("add", url, "--guest", "--max-points", "60", "--reserve", "0")
    assert "1 key loaded" in added

    counts = " UNION ALL ".join(f"SELECT '{table}', count(*) FROM {table}" for table in KEY_TABLES)
    rows = dict(list(csv.reader(io.StringIO(keys("query", counts))))[1:])
    assert {table for table, count in rows.items() if count == "0"} <= QUIET
    assert rows["players"] == "5"
    assert rows["missing_streams"] == "0"
    [_, known] = csv.reader(io.StringIO(keys("query", "SELECT count(actor_id) FROM people_keys")))
    assert known == ["1"], "the character was not found in the party of their own key"
    [_, apart] = csv.reader(io.StringIO(keys(
        "query",
        "SELECT count(*) FROM damage_by_ability WHERE actor_id IS NULL",
    )))
    assert apart == ["0"]

    assert "0 keys loaded" not in keys("load")
    keys("purge", "--character", url, "--yes")
    assert not any((tmp_path / "raw").glob("*/*"))
    assert read_people(tmp_path / "people.toml") == ()
    emptied = " UNION ALL ".join(
        f"SELECT '{table}', count(*) FROM {table}" for table in ("keys", "players", "people")
    )
    left = dict(list(csv.reader(io.StringIO(keys("query", emptied))))[1:])
    assert left == {"keys": "0", "players": "0", "people": "0"}


def test_two_real_samples_are_drawn_from_one_key_and_removed(tmp_path: Path) -> None:
    url = character()

    def keys(*arguments: str) -> str:
        result = CliRunner().invoke(app, ["keys", *arguments, "--data-dir", str(tmp_path)])
        assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"
        return result.stdout

    def rows(sql: str) -> list[list[str]]:
        return list(csv.reader(io.StringIO(keys("query", sql))))[1:]

    def stored() -> set[str]:
        return {str(one) for one in (tmp_path / "raw").rglob("*")}

    keys("add", url, "--guest", "--max-points", "60", "--reserve", "0")
    before = stored()
    # The file names every key chosen, and the samples are drawn in each dungeon of those.
    people = tmp_path / "people.toml"
    [guest] = read_people(people)
    [zone] = guest.keys
    [[code, fight_id]] = rows("SELECT report_code, fight_id FROM keys")
    write_people(people, [guest._replace(keys={zone: (KeyId(code, int(fight_id)),)})])

    drawn = keys("references", url, "--count", "3", "--max-points", "260", "--reserve", "0")

    samples = read_samples(tmp_path / "samples.json")
    assert sorted(one.kind for one in samples) == ["best", "level"]
    best, level = sorted(samples, key=lambda one: one.kind)
    assert len(best.references) == 3
    scores = [one.score for one in best.references]
    assert scores == sorted(scores, reverse=True)
    # A character under the last page of their region's board has no sample at their level.
    assert len(level.references) == 3 or level.missing
    # A comparison and not the two sides, so that no failure prints whom it is about.
    assert all(one.region == guest.region for one in level.references)
    complete = sum(len(one.references) == 3 for one in samples)
    assert f"{complete} of 2 samples have all their players" in drawn
    held = {(one.report_code, one.fight_id) for sample in samples for one in sample.references}
    assert len(held) == sum(len(sample.references) for sample in samples)
    assert (code, int(fight_id)) not in held
    # Each player was found in their party, at the level and in the specialisation asked for.
    [[whole]] = rows(
        "SELECT count(*) FROM reference_runs r JOIN samples s ON s.kind = r.sample "
        "WHERE r.actor_id IS NOT NULL AND r.spec = s.spec AND r.keystone_level = s.keystone_level "
        "AND r.encounter_id = s.encounter_id"
    )
    assert int(whole) == len(held)

    # The one key kept is read beside the best, and beside those of its level where there are any.
    written = keys("page", url, "--out", str(tmp_path / "out"))
    assert "1 of 1 key read beside the sample `best`\n" in written
    beside_level = 1 if len(level.references) == 3 else 0
    assert f"{beside_level} of 1 key read beside the sample `level`" in written
    [page] = (tmp_path / "out").glob("*.html")
    html = page.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert_every_tooltip_is_named(html)
    # Counts and not the names, so that no failure prints one. Whole words: a name may be short, and
    # a code of talents, which is letters drawn at random, may hold one.
    text = re.sub(
        r'<style>.*?</style>|<script>.*?</script>|<td class="code">.*?</td>|<[^>]+>', " ", html,
        flags=re.DOTALL,
    )
    own = guest.name.casefold()
    drawn_names = {one.name for sample in samples for one in sample.references}
    party_names = {name for [name] in rows("SELECT DISTINCT name FROM players")}
    for names in (drawn_names, party_names):
        others = [name for name in names if name.casefold() != own]
        assert len(others) > 0
        assert sum(bool(re.search(rf"\b{re.escape(name)}\b", text)) for name in others) == 0
    # Every key has its deaths, and three players of one specialisation all press some button three
    # times on the bosses of a whole key. The rest may be missing: packs no two routes share, a
    # stream of auras or of debuffs, a log without readable statistics.
    families = {family for [family] in rows("SELECT DISTINCT family FROM measures")}
    assert {"boss", "key"} <= families

    keys("purge", "--references", "--yes")
    assert rows("SELECT count(*) FROM measures") == [["0"]]
    assert rows("SELECT report_code, fight_id FROM keys") == [[code, fight_id]]
    assert stored() == before
    assert read_samples(tmp_path / "samples.json") == ()
