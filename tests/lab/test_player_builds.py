# ABOUTME: The talents and stats of a raider's page: theirs, beside those of their peers.
# ABOUTME: As facts, as the page draws it, and through a real base for the page as written.

import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest

from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
from tests.lab.player_page import BEFORE, facts, html_of, lived, ours, page_of, peer
from tests.lab.rows import fight, player, put, reach, reference
from tests.lab.test_builds import (
    CHOICE,
    DEEP,
    FIRST,
    HEROIC,
    NAMES,
    SECOND,
    SHARED,
    build,
)
from tests.lab.test_night_measures import DAY
from tests.lab.test_night_page import visible_text
from wowperf.lab.build_rows import BuildRows, Ratings, read_builds
from wowperf.lab.builds import MIN_ALIKE, Build
from wowperf.lab.builds_model import BuildBlock
from wowperf.lab.glossary import Glossary
from wowperf.lab.player import write_player_page
from wowperf.lab.player_model import PlayerPage
from wowperf.lab.player_spells import NO_SENTENCES, PlayerSentences
from wowperf.lab.store import connect

OTHER_TREE = 91
NODE = {FIRST: 7, SECOND: 7}


def page(
    tonight: Sequence[Build | None], peers: Sequence[Build | None] = (),
    before: Sequence[Build] = (), own: Sequence[Ratings] = (),
    theirs: Sequence[Ratings] = (), unread: int = 0,
    sentences: PlayerSentences = NO_SENTENCES,
) -> PlayerPage:
    """A raider's pulls and one kill per peer, None being one the log gives no talent of. The
    last `unread` kills never had their details read."""
    mine = [lived(ours(n)) for n in range(1, len(tonight) + 1)]
    earlier = [lived(ours(n, BEFORE)) for n in range(1, len(before) + 1)]
    others = [lived(peer(n)) for n in range(len(peers))]
    everyone = [*zip((*mine, *earlier, *others), (*tonight, *before, *peers), strict=True)]
    read = [alive.seat[:2] for alive, _ in everyone]
    return page_of(
        facts([*earlier, *mine], others),
        builds=BuildRows(
            {alive.seat: found for alive, found in everyone if found is not None},
            {**{ours(n): each for n, each in enumerate(own, 1)},
             **{peer(n): each for n, each in enumerate(theirs)}},
            frozenset(read[: len(read) - unread]),
        ),
        talents=NAMES, sentences=sentences,
    )


def block_of(found: PlayerPage) -> BuildBlock:
    assert found.builds is not None
    return found.builds


def section(html: str) -> str:
    found = re.search(r'<section class="band" id="talents">(.*?)</section>', html, re.S)
    assert found is not None
    return " ".join(visible_text(found.group(1)).split())


def frost(ranks: Mapping[int, int]) -> Build:
    """A build of the raider's own hero tree."""
    return build({CHOICE: 1, **ranks}, NODE)


def test_the_peers_of_the_raiders_hero_tree_alone_are_compared_from_ten_of_them() -> None:
    alike, others = [frost({FIRST: 1})] * MIN_ALIKE, [build({OTHER_TREE: 1, DEEP: 1})] * 20

    enough = block_of(page([frost({})], [*alike, *others]))
    few = block_of(page([frost({})], [*alike[1:], *others]))

    assert (enough.compared, enough.is_one_hero_tree) == (10, True)
    assert [each.name for each in enough.missing] == ["Ice Nova"]
    assert [(each.name, each.count) for each in enough.hero_trees] == [
        ("Spellslinger", 20), ("Frostfire", 10)
    ]
    assert (few.compared, few.is_one_hero_tree) == (29, False)
    assert [each.name for each in few.missing] == ["Deep Shatter"]


def test_a_hero_tree_s_own_talents_are_no_difference_with_players_of_another() -> None:
    found = block_of(page([frost({HEROIC: 1})], [build({OTHER_TREE: 1})] * 4))
    assert (found.missing, found.own) == ((), ())


def test_a_raider_whose_hero_tree_is_unknown_is_set_beside_every_peer() -> None:
    found = block_of(page([build({SHARED: 1})], [frost({SHARED: 1})] * 12))
    assert (found.hero_tree, found.compared, found.is_one_hero_tree) == (None, 12, False)


def test_under_three_peers_there_is_no_comparison_and_the_raider_s_own_are_still_shown() -> None:
    found = page([frost({SHARED: 1})], [frost({FIRST: 1})] * 2 + [None])
    block = block_of(found)

    assert (block.peers, block.compared, block.missing, block.own) == (2, 0, (), ())
    assert [each.name for each in block.talents] == ["Ice Lance"]
    told = section(html_of(found))
    assert "2 joueurs de ta spécialisation avec des talents connus" in told
    assert "et il en faut 3" in told
    assert "Pairs" not in told.replace("Chez les pairs", "")


def test_the_most_played_talents_of_the_night_are_compared_and_the_others_told() -> None:
    one, two = frost({SHARED: 1, FIRST: 1}), frost({SHARED: 1, SECOND: 1, DEEP: 1})
    found = page([one, two, two, None], [two] * 3, before=[one] * 5)
    block = block_of(found)

    assert (block.pulls, block.pulls_read) == (2, 3)
    assert [(each.pulls, each.changed) for each in block.others] == [(1, 2)]
    assert block.missing == ()
    assert (
        "sur 2 de tes 3 pulls. Sur 1 pull, 2 talents étaient différents." in section(html_of(found))
    )


def test_a_night_with_no_talent_has_no_section_and_the_method_says_they_are_not_read() -> None:
    found = page([None], [frost({})] * 4)
    html = html_of(found)
    assert found.builds is None
    assert 'id="talents"' not in html
    assert "Les talents, l'équipement et la nourriture" in visible_text(html)


def test_the_ratings_are_the_night_s_median_beside_the_peers_compared() -> None:
    alike = [frost({})] * MIN_ALIKE
    found = block_of(page(
        [frost({})] * 3, [*alike, build({OTHER_TREE: 1})],
        own=[Ratings(100, 1, 1, 1), Ratings(300, 1, 1, 1), Ratings(200, 1, 1, 1)],
        theirs=[*(Ratings(100 * n, 5, 5, 5) for n in range(10)), Ratings(9_999, 9, 9, 9)],
    ))
    crit = found.ratings[0]
    assert (crit.label, crit.mine, crit.median, crit.low_half, crit.high_half) == (
        "Coup critique", 200, 450, 225, 675
    )
    assert [each.key for each in found.ratings] == ["crit", "haste", "mastery", "versatility"]


def test_a_rating_under_zero_is_said_to_be_the_logs() -> None:
    """The log gives some players a negative versatility, ours and the kills' alike."""
    said = "Un score sous zéro n'est pas une erreur de la page"
    under = section(html_of(page([frost({})], own=[Ratings(100, 1, 1, -126)])))
    over = section(html_of(page([frost({})], own=[Ratings(100, 1, 1, 0)])))
    assert "Polyvalence -126" in under and said in under
    assert said not in over


def test_a_rating_nobody_has_is_a_dash_and_not_a_zero() -> None:
    found = page([frost({})], [frost({})] * 3)
    assert {(each.mine, each.median) for each in block_of(found).ratings} == {(None, None)}
    assert "Hâte — — —" in section(html_of(found))


def test_the_page_writes_each_kind_of_difference() -> None:
    theirs = [frost({FIRST: 1, DEEP: 2, SHARED: 1})] * 9 + [frost({SECOND: 1, DEEP: 1})] * 2
    found = page([frost({SECOND: 1, DEEP: 1})], theirs)
    html = html_of(found)
    told = section(html)

    assert "La plupart le prennent, pas toi : 3" in told
    assert "Ice Nova Classe 9 sur 11 Ring of Frost à la place, comme 2 pairs" in told
    assert "Ice Lance Classe 9 sur 11 —" in told
    assert "Deep Shatter Spécialisation 9 sur 11, le plus souvent 2 points 1 point" in told
    assert "Tu le prends, peu le font : 0 Aucun de plus que ceux pris à la place" in told
    assert "Tu es comparé aux 11 pairs qui jouent Frostfire comme toi" in told
    assert_self_contained(html)
    assert_every_tooltip_is_named(html)


def test_the_page_writes_a_talent_of_the_raiders_own() -> None:
    told = section(html_of(page([frost({DEEP: 2})], [frost({DEEP: 1})] * 9 + [frost({})] * 2)))
    assert "La plupart le prennent, pas toi : 0 Aucun : tu as tous les talents que" in told
    assert "au moins 2 pairs sur 3" in told
    assert (
        "Deep Shatter Spécialisation 0 sur 11, le plus souvent 1 point 2 points" in told
    )


@pytest.mark.parametrize("unread", [0, 3])
def test_kills_never_asked_for_their_talents_are_told_from_players_without_any(
    unread: int,
) -> None:
    told = section(html_of(page([frost({})], [None] * 3, unread=unread)))
    assert ("n'a pas encore récupéré les talents des kills proches" in told) is (unread == 3)
    assert ("aucun joueur de ta spécialisation" in told) is (unread == 0)


def test_the_method_says_of_how_many_peers_the_talents_are_known() -> None:
    """Of the peers, and not of the kills: a kill read may hold none of the specialisation."""
    found = page([frost({})], [*[frost({})] * 3, None, None], unread=1)
    block = block_of(found)

    assert (block.peers_read, block.peers) == (4, 3)
    told = " ".join(visible_text(html_of(found)).split())
    assert "Les talents sont connus pour 3 de tes 5 pairs" in told
    assert "La page n'estime pas ce qu'un talent changerait à tes dégâts" in told


def test_a_talent_without_a_name_is_counted_and_never_shown() -> None:
    html = html_of(page([frost({77_777: 1})], [frost({})] * 3))
    told = " ".join(visible_text(html).split())
    assert "1 talent n'y est pas : la page le laisse de côté" in told
    assert "77777" not in html


def test_a_talent_the_project_has_a_sentence_on_is_explained() -> None:
    sentences = PlayerSentences(
        Glossary(spells={102: "Gèle les ennemis proches."}, npcs={}, reviewed=None),
        NO_SENTENCES.defensives,
    )
    html = html_of(page([frost({})], [frost({FIRST: 1})] * 3, sentences=sentences))
    assert "Gèle les ennemis proches." in html
    assert_every_tooltip_is_named(html)


# Through the base.


def stored(tmp_path: Path) -> Path:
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
        put(con, "reference_kills", *(
            reference(1, report_code=code, guild_id=n) for n, code in enumerate(kills)
        ))
        # The second pull holds rows a load left before the lab said which pulls it read.
        put(con, "detail_pulls", *(
            {"report_code": code, "fight_id": n} for n, code, *_ in pulls if n == 1
        ))
        put(con, "player_talents", *(
            {"report_code": code, "fight_id": n, "actor_id": actor, "entry_id": entry,
             "node_id": 5, "rank": None if code == "k1" else 1}
            for n, code, actor, _ in pulls
            for entry in ((114737,) if code in kills else (96264,))
        ))
        put(con, "player_stats", *(
            {"report_code": code, "fight_id": n, "actor_id": actor, "crit": 700, "haste": 600,
             "mastery": 500, "versatility": 400}
            for n, code, actor, _ in pulls
        ))
    finally:
        con.close()
    return tmp_path / "lab.duckdb"


def test_only_pulls_whose_details_were_read_give_talents_and_ratings(tmp_path: Path) -> None:
    con = connect(stored(tmp_path))
    try:
        found = read_builds(con, [("n1", 1, 11), ("n1", 2, 11), ("k1", 1, 21)])
        nobody = read_builds(con, [])
    finally:
        con.close()

    assert set(found.builds) == set(found.ratings) == {("n1", 1, 11), ("k1", 1, 21)}
    assert found.read == {("n1", 1), ("k1", 1)}
    # A talent the log lists without its points is taken all the same.
    assert found.builds["k1", 1, 21] == {114737: (5, 1)}
    assert found.ratings["n1", 1, 11] == Ratings(700, 600, 500, 400)
    assert (nobody.builds, nobody.ratings, nobody.read) == ({}, {}, frozenset())


def test_the_page_as_written_reads_the_base_and_the_shipped_names(tmp_path: Path) -> None:
    written = write_player_page(stored(tmp_path), "Emberkin", None, None, tmp_path)

    told = section(written.path.read_text(encoding="utf-8"))
    assert "Cheat Death Classe 3 sur 3 Purgatory à la place, qu'aucun pair ne prend" in told
    assert "Coup critique 700 700 700 à 700" in told
    block = json.loads(written.measures.read_text(encoding="utf-8"))["builds"]
    assert [each["name"] for each in block["missing"]] == ["Cheat Death"]
    assert (block["compared"], block["is_one_hero_tree"]) == (3, False)
