# ABOUTME: The potion before the pull on a raider's page: theirs, beside their peers added up.
# ABOUTME: As facts, as the page draws it, and through a real base for the page as written.

import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path

from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.player_page import BEFORE, facts, html_of, lived, ours, page_of, peer
from tests.lab.prepull_nights import B, L, N
from tests.lab.rows import buff_band, fight, player, put, reach, reference, upkeep
from tests.lab.test_night_measures import DAY
from tests.lab.test_night_page import visible_text
from wowperf.adapters.config.toml import load_consumables
from wowperf.lab.player import write_player_page
from wowperf.lab.player_measures import MIN_PEERS, Seat
from wowperf.lab.player_model import PlayerPage
from wowperf.lab.prepull import Start, combat_potions
from wowperf.lab.store import connect

KEY = "player.prepull"


def page(
    tonight: Sequence[Start | None], peers: Sequence[Start | None] = (),
    before: Sequence[Start] = (),
) -> PlayerPage:
    """A raider's pulls, None being one never read, and one kill per peer."""
    starts: Mapping[Seat, Start | None] = {
        **{ours(n): start for n, start in enumerate(tonight, 1)},
        **{ours(n, BEFORE): start for n, start in enumerate(before, 1)},
        **{peer(n): start for n, start in enumerate(peers)},
    }
    return page_of(
        facts(
            [lived(seat) for seat in starts if seat not in {peer(n) for n in range(len(peers))}],
            [lived(peer(n)) for n in range(len(peers))],
        ),
        starts={seat: start for seat, start in starts.items() if start is not None},
    )


def card(html: str) -> str:
    found = re.search(r'id="avant-le-pull">(.*?)</div>', html, re.S)
    assert found is not None
    return " ".join(visible_text(found.group(1)).split())


def test_the_raiders_starts_stand_beside_their_peers_added_up() -> None:
    found = page([B, B, L, N, None], [B, B, N, N, None], [N]).start
    assert found is not None
    assert (found.before, found.late, found.neither, found.pulls) == (2, 1, 1, 4)
    assert [mark.text for mark in found.share.marks] == ["0,0 %", "50,0 %"]
    assert found.share.kills is not None
    assert (found.share.kills.text, found.share.kills.count) == ("50,0 %", 4)


def test_under_three_peers_read_there_is_nothing_beside() -> None:
    enough = page([B], [B] * MIN_PEERS).start
    few = page([B], [*([B] * (MIN_PEERS - 1)), None]).start
    assert enough is not None and few is not None
    assert enough.share.kills is not None
    assert few.share.kills is None


def test_a_night_with_no_pull_read_has_no_line_whatever_the_one_before() -> None:
    assert page([None], [B] * 3, [B]).start is None


def test_the_page_says_how_the_other_pulls_began() -> None:
    html = html_of(page([B, B, L, N, N], [B, B, B]))
    told = card(html)
    assert "2 sur 5 40,0 % 100,0 %" in told
    assert told.endswith(
        "Dans les autres : 1 fois une potion bue dans les 30 premières secondes, 2 fois aucune "
        "potion au départ ni dans les 30 premières secondes."
    )
    assert_self_contained(html)
    assert_every_tooltip_is_named(html)


def test_the_page_names_no_way_of_starting_that_never_happened() -> None:
    late, neither = card(html_of(page([B, L]))), card(html_of(page([B, N])))
    assert "1 fois une potion bue" in late and "aucune potion" not in late
    assert "1 fois aucune potion" in neither and "potion bue" not in neither
    assert "Dans les autres" not in card(html_of(page([B, B])))


def test_a_night_never_read_says_that_it_does_not_know() -> None:
    html = html_of(page([None], [B] * 3))
    assert "Aucun de tes pulls de cette soirée ne dit si tu es parti avec une potion" in card(html)
    assert_every_tooltip_is_named(html)


def test_the_page_as_written_reads_the_base_and_its_measure_can_be_named(tmp_path: Path) -> None:
    potion = min(combat_potions(load_consumables()))
    kills = ("k1", "k2", "k3")
    pulls = [(1, "n1", 11, "Emberkin"), (2, "n1", 11, "Emberkin"),
             *((1, code, 21, "Кириллица") for code in kills)]
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", *(
            fight(n, report_code=code, report_start_ms=DAY,
                  **({"side": "others", "kill": True} if code in kills else {}))
            for n, code, *_ in pulls
        ))
        put(con, "pull_reach", *(
            reach(n, "lost", 160_000, None, report_code=code) for n, code, *_ in pulls
        ))
        put(con, "players", *(
            player(n, actor, name, report_code=code) for n, code, actor, name in pulls
        ))
        put(con, "upkeep_pulls", *(upkeep(n, report_code=code) for n, code, *_ in pulls))
        put(con, "reference_kills", *(
            reference(1, report_code=code, guild_id=n) for n, code in enumerate(kills)
        ))
        put(con, "buff_bands", *(
            buff_band(1, actor, actor, potion, 0, 25_000, report_code=code)
            for code, actor in (("n1", 11), ("k1", 21), ("k2", 21), ("k3", 21))
        ))
    finally:
        con.close()

    written = write_player_page(tmp_path / "lab.duckdb", "Emberkin", None, None, tmp_path)

    [measure] = [
        each for each in json.loads(written.measures.read_text(encoding="utf-8"))["measures"]
        if each["key"] == KEY
    ]
    assert measure["nights"] == ["50,0 %"]
    assert measure["kills"] == {"text": "100,0 %", "count": 3}
    assert "1 sur 2 50,0 % 100,0 %" in card(written.path.read_text(encoding="utf-8"))
