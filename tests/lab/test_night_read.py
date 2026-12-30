# ABOUTME: Reading one boss's night from the lab's views: our side only, one difficulty.
# ABOUTME: Choosing the boss: alone it is taken, among several it must be named.

from collections.abc import Iterator
from itertools import count
from pathlib import Path
from typing import Any

import pytest

from tests.lab.boss_files import boss_files
from tests.lab.rows import (
    CODE,
    ENCOUNTER,
    PULL_MS,
    ability,
    actor,
    death,
    fight,
    player,
    put,
    reach,
    state,
    taken,
    window,
)
from tests.lab.test_night_page import flat, tip_text
from wowperf.adapters.config.toml import load_defensives, load_raid_cooldowns_given_back
from wowperf.domain.season import DefensiveAbility, Defensives, ExternalAbility, Externals
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.death_classes import DeathClass
from wowperf.lab.falls import LabKind, LossReason
from wowperf.lab.figures import length_text
from wowperf.lab.glossary import Glossary
from wowperf.lab.night import BossPulls, bosses_in, choose_boss, read_night, write_night_page
from wowperf.lab.night_model import build_night_page
from wowperf.lab.peak_rows import read_peaks
from wowperf.lab.reductions import BARE_HITS, COVERED_HITS, PAIRS, FatalBlow
from wowperf.lab.store import connect
from wowperf.lab.wipe_calls import Suicide
from wowperf.storage.database import Connection

OTHER_BOSS = 3421


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def a_night(con: Connection) -> None:
    """Two Mythic pulls of one boss, one Heroic pull of it, one pull of another boss,
    and another guild's pull of the same boss."""
    put(
        con, "fights",
        fight(1, report_start_ms=1_000), fight(2, kill=True), fight(3, difficulty=4),
        fight(4, encounter_id=OTHER_BOSS, boss_name="The Twin Fangs"),
        fight(5, side="others"),
    )
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(1, 12, "Stonewake"), player(2, 11, "Emberkin"),
        player(5, 11, "Кириллица"),
    )
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000, took_ms=1_200, hits=2), death(1, 12, 2, 41_000, "one_shot"),
        death(1, 11, 3, 70_000, before_loss=False), death(5, 11, 1, 20_000),
    )
    put(
        con, "death_defensives",
        state(1, 11, 30_000, "Ice Block", "ready", ability_id=45438, seconds=3.5),
        state(5, 11, 20_000, "Ice Block", "ready", ability_id=45438),
    )


def test_the_bosses_of_our_side_are_listed_in_the_order_first_pulled(con: Connection) -> None:
    a_night(con)
    assert bosses_in(con, CODE) == (
        BossPulls(ENCOUNTER, "Ula'tek", 3), BossPulls(OTHER_BOSS, "The Twin Fangs", 1)
    )


def test_a_report_s_only_boss_is_taken_without_being_named() -> None:
    only = BossPulls(ENCOUNTER, "Ula'tek", 3)
    assert choose_boss(CODE, (only,), None) == only


def test_among_several_bosses_one_must_be_named_and_the_choices_are_listed() -> None:
    bosses = (BossPulls(ENCOUNTER, "Ula'tek", 3), BossPulls(OTHER_BOSS, "The Twin Fangs", 1))
    with pytest.raises(ValueError, match="--boss") as refused:
        choose_boss(CODE, bosses, None)
    assert "3492 Ula'tek (3 pulls)" in str(refused.value)
    assert "3421 The Twin Fangs (1 pull)" in str(refused.value)
    assert choose_boss(CODE, bosses, OTHER_BOSS) == bosses[1]


def test_a_boss_the_report_does_not_hold_is_refused_with_the_ones_it_does() -> None:
    with pytest.raises(ValueError, match="no boss 9999.*3492 Ula'tek"):
        choose_boss(CODE, (BossPulls(ENCOUNTER, "Ula'tek", 3),), 9999)


def test_a_report_the_database_does_not_hold_says_how_to_load_it() -> None:
    with pytest.raises(ValueError, match="wowperf lab provision"):
        choose_boss(CODE, (), None)


def test_the_night_reads_our_pulls_of_the_boss_at_its_first_difficulty(con: Connection) -> None:
    a_night(con)
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))

    assert (rows.boss, rows.difficulty, rows.report_start_ms) == ("Ula'tek", 5, 1_000)
    assert [pull.fight_id for pull in rows.pulls] == [1, 2]
    assert rows.left_out == (3,)
    assert [(d.fight_id, d.order, d.player, d.kind) for d in rows.deaths] == [
        (1, 1, "Emberkin", LabKind.BURST), (1, 2, "Stonewake", LabKind.ONE_SHOT)
    ]
    assert {(d.ability, d.ability_id) for d in rows.deaths} == {("Venom Bolt", 900)}
    assert [(p.player, p.ability, p.ready) for p in rows.pooled] == [("Emberkin", "Ice Block", 1)]
    assert [t.model_dump() for t in rows.tools] == [
        {"fight_id": 1, "order": 1, "group": "own", "ability_id": 45438, "ability": "Ice Block",
         "state": "ready", "seconds": 3.5}
    ]


def test_each_death_is_read_with_its_phase_and_each_phase_with_its_name(con: Connection) -> None:
    a_night(con)
    put(con, "pull_reach", reach(1, "lost", 41_000), reach(2, "kill", 240_000))
    put(
        con, "phase_windows",
        window(1, 1, 1, 35_000, 240_000), window(2, 1, 2, 0, 240_000),
    )
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))

    assert [(d.fight_id, d.order, d.phase_id) for d in rows.deaths] == [(1, 1, None), (1, 2, 1)]
    assert rows.phases == {1: "P1", 2: "P2"}


def test_a_death_is_read_with_the_time_it_took_and_the_hits_that_took_it(
    con: Connection,
) -> None:
    a_night(con)
    burst, one_shot = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3)).deaths

    assert (burst.took_ms, burst.hits, burst.death_class) == (1_200, 2, DeathClass.ONE_TO_THREE)
    assert (one_shot.took_ms, one_shot.hits, one_shot.death_class) == (
        None, None, DeathClass.ONE_SHOT
    )


@pytest.mark.parametrize("burst_first", [True, False])
def test_two_killers_alike_in_count_and_name_keep_the_order_of_their_ids(
    con: Connection, burst_first: bool
) -> None:
    # Two abilities named alike, each with one death: id 901 at once, id 902 by one blow.
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"), player(1, 12, "Stonewake"))
    put(con, "abilities", ability(901, "Venom Bolt"), ability(902, "Venom Bolt"))
    by_burst = death(1, 11, 1, 30_000, "burst", killing_ability_id=901, took_ms=0, hits=1)
    by_one_shot = death(1, 12, 2, 41_000, "one_shot", killing_ability_id=902)
    deaths = (by_burst, by_one_shot) if burst_first else (by_one_shot, by_burst)
    put(con, "death_kinds", *deaths)
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 1))
    page = build_night_page(rows)

    assert sorted(death.ability_id for death in rows.deaths if death.ability_id) == [901, 902]
    assert [[count.death_class for count in row.classes] for row in page.killers] == [
        [DeathClass.UNDER_ONE], [DeathClass.ONE_SHOT]
    ]


@pytest.mark.parametrize("held_first", [True, False])
def test_two_tools_alike_in_every_key_keep_the_order_of_their_ids(
    con: Connection, held_first: bool
) -> None:
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"))
    put(con, "death_kinds", death(1, 11, 1, 30_000))
    held = state(1, 11, 30_000, "Ice Block", "held", ability_id=45438)
    pressed = state(1, 11, 30_000, "Ice Block", "pressed", ability_id=414658)
    put(con, "death_defensives", *((held, pressed) if held_first else (pressed, held)))
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 1))
    page = build_night_page(rows)

    assert sorted(row.ability_id for row in rows.pooled if row.ability_id) == [45438, 414658]
    assert [(row.held, row.pressed) for row in page.pooled] == [(1, 0), (0, 1)]


def test_the_tools_read_are_the_player_s_own_and_their_consumables_up_to_the_loss(
    con: Connection,
) -> None:
    """A teammate's external is no defensive of theirs, and a death after the loss counts
    nowhere."""
    a_night(con)
    put(
        con, "death_defensives",
        state(1, 11, 30_000, "healthstone", "pressed", grp="consumable"),
        state(1, 11, 30_000, "Blessing of Sacrifice", "ready", grp="external", owner_id=12),
        state(1, 11, 70_000, "Ice Block", "cooldown", ability_id=45438),
    )
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))

    assert [(t.order, t.group, t.ability) for t in rows.tools] == [
        (1, "consumable", "healthstone"), (1, "own", "Ice Block")
    ]
    assert [p.ability for p in rows.pooled] == ["Ice Block"]


def test_no_name_from_another_guild_is_read(con: Connection) -> None:
    a_night(con)
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))

    assert "Кириллица" not in rows.model_dump_json()


def test_the_night_reads_each_loss_s_reason_the_falls_and_the_rule_applied(
    con: Connection,
) -> None:
    rule = {"wipe_call_suicide": "fall", "wipe_call_lead_ms": 15_000}
    put(con, "fights", fight(1, **rule), fight(2, **rule))
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(1, 12, "Stonewake"), player(2, 11, "Emberkin"),
    )
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000, "fall", killing_ability_id=None),
        death(1, 12, 2, 40_000, "fall", killing_ability_id=None, before_loss=False,
              is_loss=True, loss_reason="wipe_call"),
        death(2, 11, 1, 20_000, is_loss=True, loss_reason="fourth_death"),
    )
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 2))

    assert [(pull.fight_id, pull.loss_reason) for pull in rows.pulls] == [
        (1, LossReason.WIPE_CALL), (2, LossReason.FOURTH_DEATH)
    ]
    assert [(d.fight_id, d.kind, d.ability) for d in rows.deaths] == [
        (1, LabKind.FALL, None), (2, LabKind.BURST, "Venom Bolt")
    ]
    assert (rows.suicide, rows.lead_ms) == (Suicide.FALL, 15_000)


def test_a_boss_without_an_entry_reads_no_rule(con: Connection) -> None:
    a_night(con)
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))

    assert (rows.suicide, rows.lead_ms) == (None, None)


def test_a_night_is_read_with_its_spells_and_its_boss_s_sentences(
    con: Connection, tmp_path: Path
) -> None:
    a_night(con)
    put(con, "pull_reach", reach(1, "lost", 60_000), reach(5, "lost", 60_000))
    put(
        con, "damage_taken",
        taken(1, 1, 20_000, 11, 250_000, resource_actor=2, max_hit_points=1_000_000),
        taken(5, 2, 20_000, 11, 900_000, resource_actor=2, max_hit_points=1_000_000),
    )
    rules = load_boss_rules(boss_files(
        tmp_path / "bosses",
        one=f'encounter_id = {ENCOUNTER}\n\n[glossary]\nverified = "2026-12-23"\n'
        '\n[glossary.spells]\n900 = "Un trait de venin."\n',
    ))
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3), rules)

    assert [(spell.ability_id, spell.share) for spell in rows.spells] == [(900, 25.0)]
    assert rows.glossary.spell(900) == "Un trait de venin."


def test_a_night_is_read_with_what_each_player_played_and_what_is_known_of_their_defensives(
    con: Connection,
) -> None:
    a_night(con)
    base = Defensives(entries=(("Mage/Frost", (
        DefensiveAbility(ability_id=45438, name="Ice Block", cooldown_seconds=240),
    )),))
    rows = read_night(
        con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3), base_defensives=base,
        defensive_sentences=Glossary(spells={45438: "Une prison de glace."}),
    )
    page = build_night_page(rows)

    assert {(death.class_name, death.spec) for death in rows.deaths} == {("Mage", "Frost")}
    assert [(row.player, row.server) for row in rows.pooled] == [("Emberkin", "Hyjal")]
    [tip] = page.defensive_tips.values()
    assert (tip.name, tip.cooldowns, tip.sentence) == (
        "Ice Block", ("4 min",), "Une prison de glace."
    )
    assert [(spot.attempt, spot.clock) for spot in tip.ready] == [(1, "0:30")]


def test_a_night_is_read_with_what_its_defensives_take_off_and_the_blows_that_killed(
    con: Connection,
) -> None:
    """Hits with a teammate's external up are left out, by the project's list, and those with an
    effect that the lab's own file names."""
    a_night(con)
    put(con, "actors", actor(1, 701, "Ula'tek"))
    put(con, "abilities", ability(45438, "Ice Block"), ability(102342, "Ironbark"))
    put(con, "abilities", ability(386208, "Defensive Stance"))
    before = {"unmitigated_amount": 1_000}
    seqs = count(1)
    put(
        con, "damage_taken",
        *(taken(1, next(seqs), 5_000, 11, 800, **before) for _ in range(BARE_HITS)),
        *(
            taken(1, next(seqs), 6_000, 11, 600, buffs="45438.", **before)
            for _ in range(COVERED_HITS)
        ),
        *(
            taken(1, next(seqs), 7_000, 11, 100, buffs=f"45438.{beside}.", **before)
            for beside in (102342, 386208) for _ in range(BARE_HITS)
        ),
        taken(1, next(seqs), 29_990, 11, 300_000, overkill=100_000),
        taken(1, next(seqs), 40_000, 12, 400_000),
    )
    # The night before measures too, at its own rate; its deaths are not this night's.
    other = {"report_code": "def456"}
    put(con, "fights", fight(1, report_start_ms=1_000 - 24 * 3600 * 1000, **other))
    put(con, "players", player(1, 11, "Emberkin", **other))
    put(con, "actors", actor(1, 701, "Ula'tek", **other))
    put(con, "abilities", ability(45438, "Ice Block") | other)
    put(con, "death_kinds", death(1, 11, 1, 90_000, **other))
    put(
        con, "damage_taken",
        *(taken(1, seq, 5_000, 11, 800, **before, **other) for seq in range(1, BARE_HITS + 1)),
        *(
            taken(1, 100 + seq, 6_000, 11, 400, buffs="45438.", **before, **other)
            for seq in range(COVERED_HITS)
        ),
        taken(1, 200, 90_000, 11, 300_000, overkill=100_000, **other),
    )
    base = Defensives(entries=(("Mage/Frost", (
        DefensiveAbility(ability_id=45438, name="Ice Block", cooldown_seconds=240),
    )),))
    externals = Externals(entries=(("Druid/Restoration", (
        ExternalAbility(ability_id=102342, name="Ironbark", cooldown_seconds=90),
    )),))
    rows = read_night(
        con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3), base_defensives=base, externals=externals,
        defensive_sentences=Glossary(others={386208: "Defensive Stance"}),
    )

    assert {(pair.player, pair.server, pair.spec, pair.defensive) for pair in rows.removed} == {
        ("Emberkin", "Hyjal", "Frost", "Ice Block")
    }
    assert sorted(pair.share for pair in rows.removed) == pytest.approx([0.25, 0.5])
    assert rows.blows == (
        FatalBlow(fight_id=1, order=1, size=400_000, overkill=100_000, area=False),
    )


def test_the_page_written_holds_a_card_for_each_counted_death_as_the_log_tells_it(
    tmp_path: Path,
) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        a_night(con)
        put(con, "pull_reach", reach(1, "lost", 41_000), reach(2, "kill", 240_000))
        put(
            con, "phase_windows",
            window(1, 1, 1, 0, 35_000), window(1, 2, 2, 35_000, 240_000),
            window(2, 1, 1, 0, 240_000),
        )
        put(
            con, "damage_taken",
            taken(1, 1, 28_800, 11, 300_000, resource_actor=2, hit_points=400_000,
                  max_hit_points=1_000_000),
            taken(1, 2, 30_000, 11, 400_000, resource_actor=2, hit_points=0,
                  max_hit_points=1_000_000),
        )
        put(
            con, "death_defensives",
            state(1, 11, 30_000, "Ironbark", "ready", grp="external", owner_id=12,
                  ability_id=102342),
        )
    finally:
        con.close()
    written = write_night_page(tmp_path / "lab.duckdb", CODE, ENCOUNTER, tmp_path / "out")
    html = written.path.read_text(encoding="utf-8")
    cards = html.split('<article class="mort card" ')[1:]

    assert [card[:13] for card in cards] == ['id="mort-1-1"', 'id="mort-1-2"']
    assert "· 0:30 · P1 ·" in cards[0] and "· 0:41 · P2 ·" in cards[1]
    assert "La vie était à 70 % à 1,2 s de la mort. " in cards[0]
    assert "Le coup fatal a pris ce qui restait : 40 %. " in cards[0]
    assert "Ironbark · Stonewake" in cards[0] and "Ironbark" not in cards[1]


def test_the_page_written_measures_with_the_project_s_own_lists(tmp_path: Path) -> None:
    """Barkskin is measured, and the hits with Ironbark up are left out: neither list is given
    by hand here."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1))
        put(con, "players", player(1, 11, "Emberkin", class_name="Druid", spec="Balance"))
        put(con, "actors", actor(1, 701, "Ula'tek"))
        put(con, "abilities", ability(22812, "Barkskin"), ability(102342, "Ironbark"))
        put(con, "death_kinds", death(1, 11, 1, 30_000))
        put(
            con, "death_defensives",
            state(1, 11, 30_000, "Barkskin", "ready", ability_id=22812),
        )
        seqs = count(1)
        for ability_id in range(900, 900 + PAIRS):
            for hits, kept, buffs in (
                (BARE_HITS, 800, None), (COVERED_HITS, 600, "22812."),
                (BARE_HITS, 100, "22812.102342."),
            ):
                put(con, "damage_taken", *(
                    taken(
                        1, next(seqs), 5_000, 11, kept, buffs=buffs, ability_id=ability_id,
                        unmitigated_amount=1_000,
                    )
                    for _ in range(hits)
                ))
    finally:
        con.close()
    written = write_night_page(tmp_path / "lab.duckdb", CODE, ENCOUNTER, tmp_path / "out")
    html = written.path.read_text(encoding="utf-8")

    assert "Réduction, d'après ses coups reçus ces semaines-là : 25 %, talents compris" in flat(
        tip_text(html, "tip-own-1-1")
    )


def test_the_page_written_reads_an_external_the_player_pressed_on_themself(
    tmp_path: Path,
) -> None:
    """The log casts Lay on Hands under its other id: the card names it once, as pressed, and
    its tooltip states the project's cooldown."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", fight(1))
        put(
            con, "players",
            player(1, 11, "Emberkin", class_name="Paladin", spec="Retribution"),
        )
        put(con, "actors", actor(1, 701, "Ula'tek"))
        put(con, "abilities", ability(633, "Lay on Hands"), ability(471195, "Lay on Hands"))
        put(con, "death_kinds", death(1, 11, 1, 30_000))
        put(
            con, "death_defensives",
            state(1, 11, 30_000, "Lay on Hands", "pressed", ability_id=633, seconds=5.0),
        )
        put(
            con, "casts",
            {"report_code": CODE, "fight_id": 1, "seq": 1, "event_type": "cast",
             "source_id": 11, "target_id": 11, "ability_id": 471195, "ts": PULL_MS + 25_000},
        )
    finally:
        con.close()

    written = write_night_page(tmp_path / "lab.duckdb", CODE, ENCOUNTER, tmp_path / "out")
    html = written.path.read_text(encoding="utf-8")
    [card] = html.split('<article class="mort card" ')[1:]

    assert "10 min" in flat(tip_text(html, "tip-own-1-1"))
    assert "</i>Lay on Hands</td>" in card.partition("<tbody>")[2]


def test_a_night_s_peaks_are_read_under_the_season_s_length(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A peak read with no length would judge a defensive as a key is judged, and disagree
    with the death card of the same night on one button."""
    seen: list[float | None] = []

    def spy(*args: Any, **kwargs: Any) -> Any:
        seen.append(kwargs.get("given_back_seconds"))
        return read_peaks(*args, **kwargs)

    monkeypatch.setattr("wowperf.lab.night.read_peaks", spy)
    con = connect(tmp_path / "lab.duckdb")
    try:
        a_night(con)
    finally:
        con.close()
    write_night_page(tmp_path / "lab.duckdb", CODE, ENCOUNTER, tmp_path / "out")

    assert seen == [load_raid_cooldowns_given_back()]


def test_the_page_written_states_the_project_s_cooldown_and_the_lab_s_sentence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sentences = tmp_path / "defensives.toml"
    sentences.write_text(
        'verified = "2026-12-24"\n\n[spells]\n11426 = "Un bouclier de glace."\n',
        encoding="utf-8",
    )
    monkeypatch.setattr("wowperf.lab.glossary.DEFENSIVES_PATH", sentences)
    con = connect(tmp_path / "lab.duckdb")
    try:
        a_night(con)
        put(
            con, "death_defensives",
            state(1, 11, 30_000, "Ice Barrier", "ready", ability_id=11426),
        )
    finally:
        con.close()
    [listed] = [
        each for each in load_defensives().for_spec("Mage", "Frost") if each.ability_id == 11426
    ]
    written = write_night_page(tmp_path / "lab.duckdb", CODE, ENCOUNTER, tmp_path / "out")
    html = written.path.read_text(encoding="utf-8")

    assert flat(tip_text(html, "tip-own-1-1")) == (
        "Ice Barrier · déduit, sur cette soirée Un bouclier de glace. "
        f"Recharge de base : {length_text(listed.cooldown_seconds)}, sans les talents "
        "Prêt à 1 mort : pull 1 à 0:30, Venom Bolt"
    )
    assert "relues le 24/12/2026" in flat(html)
