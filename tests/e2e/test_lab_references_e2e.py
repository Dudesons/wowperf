# ABOUTME: End-to-end: kills of other guilds drawn, at a boss we pulled and at one we did not.
# ABOUTME: The board read stops, the kills load as other guilds', a page holds them. Marked e2e.

import time
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.lab.page_rules import assert_self_contained
from wowperf.cli import build_client
from wowperf.lab.board import MAX_PAGE, read_draws, read_earlier
from wowperf.lab.boss import write_boss_page
from wowperf.lab.comparable import Origin
from wowperf.lab.level import read_choice
from wowperf.lab.provision import provision_report
from wowperf.lab.purge import purge, read_holdings
from wowperf.lab.raw_store import RawStore
from wowperf.lab.references import draw_references, our_point_in
from wowperf.lab.store import connect, load_into

REPORT = "6jHcTvtB4XAMGZag"
# The Mythic wipe CLAUDE.md names for the council test. Every row of a Mythic board is
# twenty players, so the board answers this night with candidates where a Heroic one may not.
WIPE = 8
NOT_PULLED = 3492


@pytest.mark.e2e
def test_one_kill_nearest_a_mythic_wipe_is_drawn_fetched_and_chosen(tmp_path: Path) -> None:
    """87.24 and 88.32 points, measured cold on two runs on 2026-12-21, for the wipe, the kill
    and the board pages together (design `2026-12-21-lab-references-design.md` sections 13.4 and
    14.1), before the draw read the bracket below the chosen kill's; 88.39 points, measured cold
    on 2026-12-21 once it did (design `2026-12-21-lab-references-later-kills-design.md`
    section 11.6). A second draw right after adds the zone and the first draw's board pages
    again: 92.80 points for the whole test, measured cold on 2026-12-21, 4.41 above the 88.39
    without it, where the three readings above spread over 1.15 (design
    `2026-12-21-lab-references-earlier-draws-design.md` section 9). All of these are from before
    each pull was asked for its buffs and its debuffs on enemies: on 2026-12-26 this file and
    `test_lab_e2e.py` spent 323 points together, cold, against 287 before. The report's players
    are real people: nothing here prints a name."""
    client = build_client()
    store = RawStore(tmp_path / "raw")
    database = tmp_path / "lab.duckdb"
    # No reserve: with the default, an hour already well spent would hold the test in a
    # silent wait for the reset before it fetched anything.
    provision_report(client, store, REPORT, fight_ids=(WIPE,), reserve=0.0)
    load_into(database, store, "ours", REPORT)
    con = connect(database)
    try:
        [(encounter_id, size)] = con.execute("SELECT encounter_id, size FROM fights").fetchall()
    finally:
        con.close()
    point, ours = our_point_in(database, encounter_id, None)

    outcome = draw_references(
        client, store, database, point, ours, 1, reserve=0.0, sleep=time.sleep,
        say=lambda _: None, now=lambda: datetime.now(UTC),
    )

    assert (point.report_code, point.size) == (REPORT, size)
    assert ours == frozenset({REPORT})
    draw = outcome.draw
    # The read stopped: it began at our bracket, and left some bracket of the zone unread.
    assert draw.brackets[0][0] == draw.start
    assert len(draw.brackets) < draw.zone.last
    assert all(1 <= pages <= MAX_PAGE for _, pages in draw.brackets)
    assert outcome.kills.refused == ()
    assert (outcome.kills.fetched, outcome.kills.already) == (1, 0)
    [kill] = draw.chosen
    con = connect(database)
    try:
        fight = con.execute(
            "SELECT side, kill, encounter_id, difficulty, size FROM fights "
            "WHERE report_code = ? AND fight_id = ?",
            [kill.report_code, kill.fight_id],
        ).fetchall()
        facts = con.execute(
            "SELECT wcl_partition, bracket, guild_id FROM reference_kills"
        ).fetchall()
        firsts = con.execute(
            "SELECT kill_start_ms FROM guild_first_kills WHERE encounter_id = ? "
            "AND difficulty = ? AND wcl_partition = ? AND size = ? AND guild_id = ?",
            [point.encounter_id, point.difficulty, draw.zone.partition, point.size,
             kill.guild_id],
        ).fetchall()
        names = con.execute(
            "SELECT name FROM partitions WHERE encounter_id = ? AND wcl_partition = ?",
            [point.encounter_id, draw.zone.partition],
        ).fetchall()
        judged = con.execute(
            "SELECT (SELECT count(*) FROM findings WHERE report_code = ?), "
            "(SELECT count(*) FROM death_defensives WHERE report_code = ?), "
            "(SELECT count(*) FROM healing WHERE report_code = ?), "
            "(SELECT count(*) FROM auras WHERE report_code = ?)",
            [kill.report_code] * 4,
        ).fetchall()
        reach = con.execute(
            "SELECT count(*) FROM pull_reach WHERE report_code = ? AND fight_id = ?",
            [kill.report_code, kill.fight_id],
        ).fetchall()
        upkept = con.execute(
            "SELECT (SELECT count(*) FROM upkeep_pulls WHERE report_code = ? AND fight_id = ?), "
            "(SELECT count(*) FROM buff_bands WHERE report_code = ? AND fight_id = ?), "
            "(SELECT count(*) FROM enemy_debuff_bands WHERE report_code = ? AND fight_id = ?)",
            [kill.report_code, kill.fight_id] * 3,
        ).fetchall()
        [(cast, placed, pointed)] = con.execute(
            "SELECT count(*), count(x), count(direction) FROM caster_places "
            "WHERE report_code = ? AND fight_id = ?",
            [kill.report_code, kill.fight_id],
        ).fetchall()
        [(read_for_details, with_talents, with_ratings)] = con.execute(
            "SELECT (SELECT count(*) FROM detail_pulls WHERE report_code = ? AND fight_id = ?), "
            "(SELECT count(DISTINCT actor_id) FROM player_talents "
            "WHERE report_code = ? AND fight_id = ?), "
            "(SELECT count(*) FROM player_stats WHERE report_code = ? AND fight_id = ?)",
            [kill.report_code, kill.fight_id] * 3,
        ).fetchall()
        choice = read_choice(con, point, 1)
    finally:
        con.close()
    assert fight == [("others", True, point.encounter_id, point.difficulty, point.size)]
    [(partition, bracket, guild_id)] = facts
    assert partition == draw.zone.partition
    read = {number for number, _ in draw.brackets}
    assert bracket in read
    # The bracket below the chosen kill's was read, where its guild's older kill would show,
    # and none showed: the kill is its guild's oldest on every page read.
    assert bracket == 1 or bracket - 1 in read
    assert firsts == [(kill.kill_start_ms,)]
    assert names == [(draw.zone.patch,)]
    assert guild_id == kill.guild_id
    assert judged == [(0, 0, 0, 0)]
    # The zero counts show the kill was not judged as ours are; this one shows it was loaded
    # and judged as a reference: the judge writes a reach row for every pull.
    assert reach == [(1,)]
    # A kill of another guild has its buffs and its debuffs on enemies as ours have, and is
    # recorded as read for them.
    [(read_for_bands, buffs_paired, debuffs_paired)] = upkept
    assert outcome.kills.without_upkeep == 0
    assert read_for_bands == 1 and buffs_paired > 0 and debuffs_paired > 0
    # And the places of its enemies' casters.
    assert outcome.kills.without_enemy_places == 0
    assert cast > placed == pointed > 0
    # And its players' talents, each of them, with the ratings of those whose own never moved.
    assert outcome.kills.without_details == 0
    assert (read_for_details, with_talents) == (1, point.size)
    assert 0 < with_ratings <= point.size
    assert choice.partition == draw.zone.partition
    assert [(chosen.report_code, chosen.fight_id) for chosen in choice.nearest] == [
        (kill.report_code, kill.fight_id)
    ]
    # One kill is fewer than three: it is chosen, and no comparison is drawn from it.
    assert not choice.drawn
    # The boss page, written offline, says so, and names nothing of the other guild's.
    page = write_boss_page(database, encounter_id, None, tmp_path / "out")
    html = page.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "1 kill d'autres guildes comparable à notre dernière soirée" in html
    assert kill.report_code not in html
    # A second draw right after reads the first one's pages again from disk, chooses the same
    # kill, and finds it there: it spends the zone and its own board pages alone.
    kept = read_earlier(
        read_draws(store).pages, point.encounter_id, point.difficulty, draw.zone.partition
    )

    again = draw_references(
        client, store, database, point, ours, 1, reserve=0.0, sleep=time.sleep,
        say=lambda _: None, now=lambda: datetime.now(UTC),
    )

    assert kept.pages == sum(pages for _, pages in draw.brackets)
    assert (again.draw.earlier_pages, again.draw.earlier_rows) == (kept.pages, len(kept.rows))
    assert [(chosen.report_code, chosen.fight_id) for chosen in again.draw.chosen] == [
        (kill.report_code, kill.fight_id)
    ]
    assert (again.kills.fetched, again.kills.already, again.kills.refused) == (0, 1, ())
    # A purge finds that kill and both draws, and leaves our wipe alone, on disk and loaded.
    [held] = read_holdings(store, database).bosses
    assert (held.encounter_id, held.kills, held.draws) == (point.encounter_id, 1, 2)

    purge(store, database, point.encounter_id)

    assert read_holdings(store, database) == ((), 0, 0)
    assert store.fight_ids("ours", REPORT) == (WIPE,)
    con = connect(database)
    try:
        left = con.execute("SELECT side, report_code, fight_id FROM fights").fetchall()
        names = con.execute("SELECT DISTINCT report_code FROM abilities").fetchall()
        banded = con.execute(
            "SELECT report_code FROM upkeep_pulls UNION SELECT report_code FROM buff_bands "
            "UNION SELECT report_code FROM enemy_debuff_bands"
        ).fetchall()
        casters = con.execute(
            "SELECT DISTINCT report_code FROM enemy_cast_positions"
        ).fetchall()
    finally:
        con.close()
    assert (left, names) == ([("ours", REPORT, WIPE)], [(REPORT,)])
    assert casters == [(REPORT,)]
    # The kill's bands went with it, and our wipe's stayed.
    assert banded == [(REPORT,)]


@pytest.mark.e2e
def test_a_boss_we_never_pulled_is_drawn_from_a_night_elsewhere_and_has_its_page(
    tmp_path: Path,
) -> None:
    """Three kills, the fewest a page is written from, of Ula'tek, which the wipe is not of. The
    base holds no pull of ours at that boss, so `write_boss_page` writes the page of the kills
    alone. 254.17 points and three minutes, measured cold on 2026-12-29, for the wipe, the three
    kills, of ten minutes each, and two brackets of the board. The report's players are real
    people: nothing here prints a name."""
    client = build_client()
    store = RawStore(tmp_path / "raw")
    database = tmp_path / "lab.duckdb"
    provision_report(client, store, REPORT, fight_ids=(WIPE,), reserve=0.0)
    load_into(database, store, "ours", REPORT)
    point, ours = our_point_in(database, NOT_PULLED, None)
    said: list[str] = []

    outcome = draw_references(
        client, store, database, point, ours, 3, reserve=0.0, sleep=time.sleep,
        say=said.append, now=lambda: datetime.now(UTC),
    )

    assert (point.report_code, point.origin) == (REPORT, Origin.ELSEWHERE)
    assert (outcome.kills.fetched, outcome.kills.refused) == (3, ())
    assert any(line.startswith("Ula'tek, difficulty 5, from ") for line in said)
    written = write_boss_page(database, NOT_PULLED, None, tmp_path / "out")
    assert (written.difficulty, written.kills_alone) == (point.difficulty, 3)
    html = written.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "Comment les autres le tuent" in html
    for kill in outcome.draw.chosen:
        assert kill.report_code not in html
