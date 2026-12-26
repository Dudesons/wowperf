# ABOUTME: End-to-end report rendering against a real run; no mocks, real credentials.
# ABOUTME: Excluded from the default suite because it needs a network and spends API quota.

import json
import os
import re
from pathlib import Path
from typing import Any, cast

import pytest
from markupsafe import escape
from typer.testing import CliRunner

from tests.adapters.render.placement import places_of
from tests.adapters.render.test_html_invariants import ICON_HOST
from wowperf.cli import analyse_run, app, build_repository, run_report, write_page
from wowperf.domain.analysis.defensives import CEILING_WITHHELD_ID
from wowperf.domain.report.players import COMPARISON_PREFIXES
from wowperf.urls import parse_report_url

REPORT = os.environ.get("WOWPERF_E2E_REPORT", "")


@pytest.mark.e2e
def test_a_real_run_renders_a_self_contained_report(tmp_path: Path) -> None:
    if not REPORT:
        pytest.fail(
            "Set WOWPERF_E2E_REPORT to a public Warcraft Logs Mythic+ report URL to run this"
        )

    # The command's own path, down to the file it writes: `analyze` adds only its
    # messages and its quota readings. A copy of these steps here would test itself.
    code, fight = parse_report_url(REPORT)
    analysis = analyse_run(build_repository(tmp_path), tmp_path, code, fight)
    findings = analysis.findings
    assert analysis.reference_records, "no candidate was weighed at all"

    # A misconfigured WOWPERF_E2E_REPORT pointing at an empty or mismatched
    # fight must fail loudly here, not render a report with nothing to show
    # and pass vacuously.
    assert findings, "The analysis produced no findings at all"

    fetched_at = "2026-09-05 00:00"
    report = run_report(analysis, None, fetched_at)
    html = write_page(analysis, tmp_path, None, fetched_at).read_text(encoding="utf-8")

    # Every death on a real run renders a recap: a timeline, three availability
    # groups, and one return line with its badge.
    for recap in report.deaths:
        assert recap.timeline, f"{recap.player}: no timeline"
        assert [group.title for group in recap.availability] == [
            "Defensives", "Consumables", "Teammates' externals"
        ]
        assert recap.came_back and recap.came_back_badge is not None

    # The report's one hard promise: it loads its icons, from one host, and nothing else.
    # Checked by what the page can execute or load, not by whether a URL string appears at
    # all: a link the reader may click and the SVG's own namespace both fetch nothing.
    # One inline script is allowed — the tab toggle — and only one; its text is
    # checked in `test_html_invariants.py`.
    scripts = re.findall(r"<script\b([^>]*)>", html, flags=re.I)
    assert len(scripts) == 1 and "src=" not in scripts[0].lower()
    assert "@import" not in html.lower()
    assert "<link rel=" not in html.lower()
    for src in re.findall(r'src="([^"]*)"', html, flags=re.IGNORECASE):
        assert not src.startswith(("http://", "https://", "//")), src
    for href in re.findall(r'href="([^"]*)"', html):
        assert href.startswith(
            ("#", "https://www.warcraftlogs.com/reports/", ICON_HOST)
        ), href

    # Real rosters carry non-ASCII names; the file must hold them.
    for player in analysis.loaded.run.players:
        assert str(escape(player.name)) in html

    # Every finding the analysis produced reaches the page exactly once: as its
    # card, or as the anchor of the comparison row that carries it, never both and
    # never neither. The one exception is the defensives no ceiling could judge,
    # which Provenance states as a line and no tab draws.
    for finding in findings:
        if finding.id == CEILING_WITHHELD_ID:
            assert sum(finding.detail in line for line in report.provenance.withheld) == 1
            assert places_of(html, finding) == (0, 0)
        else:
            assert places_of(html, finding) in {(1, 0), (0, 1)}, finding.id

    # The timeline heading always renders, whether present or withheld.
    assert "Aligned timeline" in html

    # Spell, talent and uptime comparison rows must land on the analysed
    # player's own card, never a namesake's card. The code matches by actor id,
    # not by name, to avoid routing comparison rows to the wrong player when
    # names collide.
    [subject] = analysis.subjects
    if subject.parse is not None and subject.parse.members:
        comparison_ids = {
            finding.id
            for finding in findings
            if finding.seconds_lost is None
            and any(finding.id.startswith(prefix) for prefix in COMPARISON_PREFIXES)
        }
        assert comparison_ids, "No compare.* findings were produced to test the routing"
        # A player card's `name` is the roster's disambiguated display name, which
        # only differs from the raw `player.name` when another player shares it.
        subject_card = next(card for card in report.players if card.name == subject.display_name)
        assert subject_card.spell_and_talent.state.value == "present"
        # A finding about an ability a table's row measures is carried by that
        # row, and every other one is a card: between them, each exactly once.
        as_cards = {row.finding_id for row in subject_card.spell_and_talent_rows}
        in_a_row = {
            row.finding_id
            for table in subject_card.comparison_tables
            for row in table.rows
            if row.finding_id
        }
        assert as_cards.isdisjoint(in_a_row)
        assert as_cards | in_a_row == comparison_ids
        for card in report.players:
            if card is not subject_card:
                assert card.spell_and_talent_rows == ()

        # Both uptimes are read off the whole sample, so each needs our side and
        # enough references carrying it. A key that offers fewer would leave the
        # tables below unread and pass; it says so instead.
        members = subject.parse.members
        assert subject.our_auras is not None, "our own buffs were not read"
        assert subject.our_debuffs is not None, "our own debuffs were not read"
        for kind, carrying in (
            ("buffs", [one for one in members if one.auras is not None]),
            ("debuffs", [one for one in members if one.debuffs is not None]),
        ):
            assert subject.parse.can_aggregate(carrying), (
                f"only {len(carrying)} references carry their {kind}: "
                "point WOWPERF_E2E_REPORT at another key"
            )
        measured = analysis.tables[subject.slug]
        assert measured.auras, "three references or more carry buffs, and none was measured"
        # A specialisation with no debuff of its own has no debuff table; one whose
        # debuffs were measured has both, a row for each.
        rows_of = {table.heading: len(table.rows) for table in subject_card.comparison_tables}
        assert rows_of["Buff uptime"] == len(measured.auras)
        assert rows_of.get("Debuff coverage", 0) == len(measured.debuffs.rows)
        assert rows_of.get("Debuff reach", 0) == len(measured.debuffs.rows)


@pytest.mark.e2e
def test_all_players_compares_everyone_and_collides_no_ids(tmp_path: Path) -> None:
    r"""`--all-players` end to end: the real command, a cold cache, the real API.

    Driven as the command itself, where the test above calls the functions the
    command calls. The flag is read in `analyze` and nowhere else, so only the
    command shows that it reaches the roster it sweeps up, the slug stamped on
    every finding and the cards the report then fills.

    A parse sample is drawn per player, so this is also the run that prices
    the flag. What `analyze` says about its own spend goes to stderr, which
    the runner captures rather than shows; it is echoed back so that
    `pytest -s` prints it, which is how the figure in
    `.claude/skills/wcl-api/SKILL.md` was read. Take it from a cache this run
    filled itself -- against a warm one the command truthfully reports
    spending almost nothing.

    To take the reading again, at a cost of roughly 190 points of the 3600 an
    hour:

        WCL_CLIENT_ID=... WCL_CLIENT_SECRET=... \
        WOWPERF_E2E_REPORT='https://www.warcraftlogs.com/reports/<code>?fight=<n>' \
        uv run pytest -m e2e -s \
          tests/e2e/test_report_e2e.py::test_all_players_compares_everyone_and_collides_no_ids

    Both overrides earn their place. `pyproject.toml` sets `addopts = "-m 'not
    e2e' --strict-markers"`, and pytest applies `-m` to a node-id selection
    too, so without `-m e2e` this test is deselected and the command spends
    nothing; without `-s` the block below goes into pytest's capture and is
    never seen. The exact string behind the 2026-09-11 reading is recorded
    nowhere -- this is the smallest invocation that reproduces it, not a
    transcript of it.
    """
    if not REPORT:
        pytest.fail(
            "Set WOWPERF_E2E_REPORT to a public Warcraft Logs Mythic+ report URL to run this"
        )

    out = tmp_path / "out"
    result = CliRunner().invoke(
        app,
        [
            "analyze", REPORT,
            "--all-players",
            "--cache-dir", str(tmp_path / "cache"),
            "--out", str(out),
        ],
    )
    # Both halves of the diagnosis: a refusal the command wrote itself goes to
    # stderr, and an exception it never expected is held on the result instead.
    # This run costs real quota, so a failure has to say which it was.
    assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"

    [written] = out.glob("*.findings.json")
    findings = cast(dict[str, Any], json.loads(written.read_text(encoding="utf-8")))
    [page] = out.glob("*.html")
    html = page.read_text(encoding="utf-8")

    # Every finding id is minted once. The parse families are suffixed with the
    # player they are about, and five players' worth of them is where a suffix
    # that failed to distinguish anybody would first show. Named rather than
    # counted, as `test_html_invariants.py`'s offline sibling names them: a
    # failure here has already spent the run's quota, so it has to say which id
    # collided and not merely that one did.
    ids = [finding["id"] for finding in findings["findings"]]
    assert ids, "the run produced no findings at all"
    duplicate_ids = {value for value in ids if ids.count(value) > 1}
    assert duplicate_ids == set()

    # The same claim about the page, which mints an element id per card, per
    # sub-tab and per row. A duplicate is invalid HTML and sends the page's own
    # pointers to whichever of the two the browser happens to pick.
    element_ids = re.findall(r'\sid="([^"]+)"', html)
    assert element_ids, "a page with no element ids would pass this vacuously"
    duplicate_element_ids = {value for value in element_ids if element_ids.count(value) > 1}
    assert duplicate_element_ids == set()

    # Everyone means everyone: a card per roster member, and each of them
    # compared. A player the log records no specialisation for is compared too
    # -- their comparison is one finding saying why it is empty.
    compared = findings["comparison"]["players"]
    assert len(compared) > 1, "a roster of one cannot show that --all-players widened anything"
    assert set(compared) == set(re.findall(r'data-tab-panel="players" id="player-([^"]+)"', html))
    for slug in compared:
        assert any(finding.get("player_slug") == slug for finding in findings["findings"]), slug

    # Every parse candidate names whose comparison weighed it, and names
    # somebody who was actually compared.
    references = findings["comparison"]["references"]
    parse_references = [record for record in references if record["axis"] == "parse"]
    assert parse_references, "no parse candidate was weighed at all"
    assert {record["player_slug"] for record in parse_references} <= set(compared)

    # A reference is cheap for the second player who wants it: the cache is
    # keyed by report and fight with no character in it, so `from_cache` on a
    # candidate two players' samples both name is a load nobody paid for twice.
    slugs_by_reference: dict[tuple[str, int], set[str]] = {}
    for record in parse_references:
        key = (record["report_code"], record["fight_id"])
        slugs_by_reference.setdefault(key, set()).add(record["player_slug"])
    shared = [
        record
        for record in parse_references
        if record["from_cache"]
        and len(slugs_by_reference[(record["report_code"], record["fight_id"])]) > 1
    ]

    # The rest of the conditions the skill entry records, so that whoever
    # retakes the reading reproduces the whole entry and not only its total.
    # Printed and never asserted: how far two specialisations' leaderboards
    # overlap moves daily, and a partial failure that excluded a candidate is
    # a legitimate run whose figures are still worth reading.
    speed_references = [record for record in references if record["axis"] == "speed"]
    speed_keys = {(record["report_code"], record["fight_id"]) for record in speed_references}
    parse_keys = set(slugs_by_reference)
    excluded = [record for record in references if not record["loaded"]]

    assert "Where they went:" in result.stderr
    measurement = "\n".join(
        [
            result.stderr,
            f"players compared: {len(compared)}",
            f"parse candidates weighed: {len(parse_references)}",
            f"speed candidates weighed: {len(speed_references)}",
            f"distinct reference runs: {len(speed_keys | parse_keys)}",
            f"speed references also drawn as a parse: {len(speed_keys & parse_keys)}",
            f"candidates loaded: {len(references) - len(excluded)} of {len(references)}",
            f"candidates excluded: {len(excluded)}",
            f"served from another player's sample: {len(shared)}",
        ]
    )
    # Windows gives the process a cp1252 stdout, and `-s` sends this straight
    # to it rather than through pytest's own capture. A run that has already
    # spent its quota must not end in a UnicodeEncodeError over a character in
    # a dungeon or ability name, so the escape is taken here.
    print(measurement.encode("ascii", "backslashreplace").decode("ascii"))
