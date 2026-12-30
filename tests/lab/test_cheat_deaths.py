# ABOUTME: Tests of the talents that keep their player alive: their file, their triggers and rows.
# ABOUTME: A pull whose answers the raw store lacks loads whole, says nothing of them, and is named.

from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import CODE, LabApi, player_details, provisioned
from wowperf.adapters.wcl.loadouts import TalentEntry, build_talents
from wowperf.adapters.wcl.queries import PLAYER_DEBUFFS_QUERY, PLAYER_DETAILS_QUERY
from wowperf.lab.boss_data import BossDataError, read_document
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.cheat_deaths import (
    CHEAT_DEATHS_PATH,
    Trigger,
    debuff_filter,
    load_cheat_deaths,
    read_triggers,
)
from wowperf.lab.provision import OURS, REFERENCE, fetch_pull, provision_report
from wowperf.lab.raw_store import RawStore, Side
from wowperf.lab.store import (
    CHEAT_DEATH_TABLES,
    LoadSummary,
    connect,
    load_into,
    pull_tables,
)
from wowperf.storage.files import NotInRawStore

LISTED = load_cheat_deaths()
CHEAT_DEATH, PURGATORY, BLOOD_DRAW, LAST_RESORT = 31230, 114556, 374598, 209258
START, END = 1_000, 375_000
"""Fight 22's window."""


def put(at_ms: int, ability: int, kind: str = "applydebuff", actor: int = 11) -> dict[str, Any]:
    return {"timestamp": at_ms, "type": kind, "sourceID": actor, "targetID": actor,
            "abilityGameID": ability}


def nothing(_: float) -> None:
    return None


def ask(database: Path, sql: str) -> list[tuple[Any, ...]]:
    con = connect(database)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def load(tmp_path: Path, store: RawStore, side: Side = "ours") -> LoadSummary:
    return load_into(tmp_path / "lab.duckdb", store, side, CODE)


def written(tmp_path: Path, **changes: Any) -> Path:
    """A list of one talent, with these fields changed, or left out where None."""
    fields = {"name": '"Cheat Death"', "class": '"Rogue"', "talent": 1, "debuff": 2,
              "recharge_seconds": 360, **changes}
    path = tmp_path / "cheat_deaths.toml"
    path.write_text(
        'verified = "2026-12-29"\n[talents.31230]\n'
        + "".join(f"{key} = {value}\n" for key, value in fields.items() if value is not None),
        encoding="utf-8",
    )
    return path


# The file.


def test_the_file_holds_the_six_talents_read_on_our_pulls() -> None:
    assert {
        each.spell_id: (each.class_name, each.spec, each.talent_id, each.trigger_id,
                        each.trigger_is_buff, each.effect_id, each.effect_is_buff,
                        each.recharge_ms // 1000)
        for each in LISTED
    } == {
        CHEAT_DEATH: ("Rogue", None, 114737, 45181, False, 45182, True, 360),
        PURGATORY: ("DeathKnight", "Blood", 96264, 123981, False, 116888, False, 240),
        BLOOD_DRAW: ("DeathKnight", None, 96184, 454871, True, 454871, True, 120),
        LAST_RESORT: ("DemonHunter", "Vengeance", 112895, 209261, False, None, False, 480),
        86949: ("Mage", "Fire", 135612, 87024, False, 87023, False, 360),
        404195: ("Evoker", "Augmentation", 115522, 404369, False, 404381, True, 360),
    }


def test_each_class_and_specialisation_is_spelled_as_the_lab_names_it() -> None:
    """A misspelled one would match no player, and the talent would never be spoken of."""
    named = read_document(CHEAT_DEATHS_PATH.with_name("specs.toml"))

    for each in LISTED:
        assert each.spec is None or each.spec in named[each.class_name]["specs"]
        assert each.class_name in named


def test_a_talent_of_one_specialisation_is_open_to_it_alone() -> None:
    purgatory = next(each for each in LISTED if each.spell_id == PURGATORY)
    drawn = next(each for each in LISTED if each.spell_id == BLOOD_DRAW)

    assert purgatory.is_open_to("DeathKnight", "Blood")
    assert not purgatory.is_open_to("DeathKnight", "Frost")
    assert not purgatory.is_open_to("DeathKnight", None)
    assert drawn.is_open_to("DeathKnight", "Frost") and drawn.is_open_to("DeathKnight", None)
    assert not drawn.is_open_to("Mage", "Frost")


@pytest.mark.parametrize(
    ("changes", "said"),
    [
        ({"debuff": None}, "neither debuff nor buff"),
        ({"buff": 3}, "both debuff and buff"),
        ({"effect_buff": 3, "effect_debuff": 4}, "both effect_debuff and effect_buff"),
        ({"debuff": 0}, "debuff must be a positive whole number"),
        ({"talent": '"x"'}, "talent must be a positive whole number"),
        ({"class": '" "'}, "class must be a name"),
        ({"spec": "3"}, "spec must be a name"),
        ({"name": None}, "has no name"),
        ({"recharge_seconds": 0}, "recharge_seconds must be a positive number"),
        ({"cooldown": 3}, "cooldown is read by nothing"),
    ],
)
def test_an_entry_the_lab_cannot_apply_is_refused_by_name(
    tmp_path: Path, changes: dict[str, Any], said: str
) -> None:
    with pytest.raises(BossDataError, match=said) as refusal:
        load_cheat_deaths(written(tmp_path, **changes))
    assert "[talents.31230]" in str(refusal.value)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ('verified = "2026-12-29"\n', "has no talents"),
        ('verified = "soon"\n[talents]\n', "verified must be a date"),
        ('verified = "2026-12-29"\n[talents]\n', "one talent or more"),
        ('verified = "2026-12-29"\nmore = 1\n[talents.1]\n', "more is read by nothing"),
        ('verified = "2026-12-29"\n[talents.x]\n', "must be keyed by a spell id"),
        ('verified = "2026-12-29"\n[talents]\n1 = 2\n', "must be a table"),
    ],
)
def test_a_file_the_lab_cannot_read_is_refused(tmp_path: Path, text: str, said: str) -> None:
    path = tmp_path / "cheat_deaths.toml"
    path.write_text(text, encoding="utf-8")

    with pytest.raises(BossDataError, match=said):
        load_cheat_deaths(path)


def test_a_missing_file_is_an_installation_at_fault(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_cheat_deaths(tmp_path / "none.toml")


def test_the_filter_names_every_debuff_of_the_list_and_no_buff() -> None:
    assert debuff_filter(LISTED) == (
        "ability.id in (45181, 87023, 87024, 116888, 123981, 209261, 404369)"
    )


# The triggers.


def test_a_trigger_is_dated_by_what_the_log_puts_on_the_player() -> None:
    debuffs = [
        put(50_000, 123981), put(50_000, 116888), put(53_000, 116888, "removedebuff"),
        put(290_000, 123981, "removedebuff"), put(60_000, 209261, actor=12),
        put(70_000, 45181, actor=13),
    ]
    buffs = [
        put(69_900, 45182, "applybuff", 13), put(72_900, 45182, "removebuff", 13),
        put(80_000, 454871, "applybuff"), put(88_000, 454871, "removebuff"),
        put(30_000, 1459, "applybuff"),
    ]

    assert read_triggers(LISTED, debuffs, buffs, START, END) == (
        Trigger(11, PURGATORY, 50_000, 53_000),
        # The log shows Last Resort's effect under no id.
        Trigger(12, LAST_RESORT, 60_000, None),
        # The effect can be written a moment before what says it triggered.
        Trigger(13, CHEAT_DEATH, 70_000, 72_900),
        Trigger(11, BLOOD_DRAW, 80_000, 88_000),
    )


def test_a_trigger_of_an_earlier_pull_is_none_of_this_one() -> None:
    """Its debuff is still on as the pull starts: the log says so by its removal alone, or by an
    application at the pull's very start."""
    debuffs = [put(40_000, 123981, "removedebuff"), put(START, 45181, actor=12)]

    assert read_triggers(LISTED, debuffs, [], START, END) == ()


def test_an_effect_is_the_player_s_own_and_of_that_trigger() -> None:
    debuffs = [put(50_000, 123981), put(50_000, 123981, actor=12), put(50_100, 116888, actor=12)]
    debuffs += [put(52_000, 116888), put(55_000, 116888, "removedebuff")]

    assert read_triggers(LISTED, debuffs, [], START, END) == (
        # Two seconds later is another cause's.
        Trigger(11, PURGATORY, 50_000, None),
        # Still on when the pull ends.
        Trigger(12, PURGATORY, 50_000, END),
    )


def test_the_same_id_read_as_a_buff_says_nothing_of_a_debuff() -> None:
    assert read_triggers(LISTED, [], [put(50_000, 123981, "applybuff")], START, END) == ()


# The talents.


def test_a_player_the_log_gives_no_talent_of_is_unknown_and_not_without_any() -> None:
    payload = player_details({11: (96264, 96184), 12: ()})
    roster = payload["reportData"]["report"]["playerDetails"]["data"]["playerDetails"]
    roster["healers"] = [{"id": 13, "combatantInfo": []}, {"id": 14, "combatantInfo": {}}]

    assert build_talents(payload) == {
        11: (TalentEntry(96264, 96269, 1), TalentEntry(96184, 96189, 1))
    }
    assert build_talents({"reportData": {"report": None}}) == {}


# The pull.


def test_a_pull_of_ours_is_asked_for_them_and_a_kill_of_another_guild_is_not() -> None:
    api = LabApi(cheats=[put(50_000, 123981)], talents={11: (96264,)})
    asked: list[tuple[str, dict[str, Any]]] = []

    ours = fetch_pull(api.source([]), CODE, 22, OURS, rules=load_boss_rules())
    theirs = fetch_pull(api.source(asked), CODE, 22, REFERENCE, rules=load_boss_rules())

    assert ours.cheat_deaths == [put(50_000, 123981)]
    assert theirs.cheat_deaths is None
    assert PLAYER_DEBUFFS_QUERY not in {query for query, _ in asked}


@pytest.mark.parametrize("lost", [PLAYER_DEBUFFS_QUERY, PLAYER_DETAILS_QUERY])
def test_a_pull_lacking_either_answer_is_whole_and_holds_no_cheat_death(lost: str) -> None:
    """The players' details say who had one, so the debuffs alone say nothing."""
    answers = LabApi().source([])

    def replay(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if query == lost:
            raise NotInRawStore("never asked for")
        return answers(query, variables)

    pull = fetch_pull(replay, CODE, 22, rules=load_boss_rules())

    assert pull.cheat_deaths is None
    assert pull.upkeep is not None and pull.enemy_places


# The rows.


def test_the_two_tables_belong_to_a_pull() -> None:
    assert set(CHEAT_DEATH_TABLES) <= set(pull_tables())


def test_a_pull_s_triggers_and_talents_are_kept_and_the_pull_is_said_read(tmp_path: Path) -> None:
    api = LabApi(
        cheats=[put(50_000, 123981), put(50_000, 116888), put(53_000, 116888, "removedebuff")],
        talents={11: (96264, 96184), 12: (1,)},
    )

    summary = load(tmp_path, provisioned(tmp_path / "raw", api=api))

    database = tmp_path / "lab.duckdb"
    assert summary.without_cheat_deaths == ()
    assert ask(database, "SELECT * FROM cheat_deaths") == [
        (CODE, 22, 11, PURGATORY, 50_000, 53_000)
    ]
    assert ask(database, "SELECT * FROM player_talents ORDER BY ALL") == [
        (CODE, 22, 11, 96184, 96189, 1), (CODE, 22, 11, 96264, 96269, 1), (CODE, 22, 12, 1, 6, 1),
    ]
    assert ask(database, "SELECT * FROM cheat_death_pulls") == [(CODE, 22)]


def test_a_pull_fetched_before_is_whole_without_them_named_and_then_given_them_alone(
    tmp_path: Path,
) -> None:
    store = provisioned(tmp_path / "raw", api=LabApi(cheats=[put(50_000, 123981)]))
    for name in ("PlayerDebuffs.json", "PlayerDetails.json.gz"):
        (tmp_path / "raw" / "ours" / CODE / "22" / name).unlink()

    summary = load(tmp_path, store)

    assert summary == LoadSummary(
        loaded=(22,), incomplete=(), without_cheat_deaths=(22,), without_details=(22,)
    )
    for table in CHEAT_DEATH_TABLES:
        assert ask(tmp_path / "lab.duckdb", f"SELECT * FROM {table}") == []

    api = LabApi(cheats=[put(50_000, 123981)])
    provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)

    assert api.operations() == ["Fights", "Abilities", "Actors", "PlayerDebuffs", "PlayerDetails"]
    assert load(tmp_path, store).without_cheat_deaths == ()
    assert len(ask(tmp_path / "lab.duckdb", "SELECT * FROM cheat_deaths")) == 1


def test_a_kill_of_another_guild_is_never_said_to_lack_them(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
    )

    assert load(tmp_path, store, "others").without_cheat_deaths == ()
    assert ask(tmp_path / "lab.duckdb", "SELECT * FROM cheat_death_pulls") == []
