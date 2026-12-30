# ABOUTME: Behaviour tests for reading season constants off disk.
# ABOUTME: Also asserts the committed data file parses, so a typo in it fails here.

import tomllib
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from wowperf.adapters.config.toml import (
    DEFAULT_SEASON_PATH,
    load_raid_cooldowns_given_back,
    load_raid_partition,
    load_season_data,
)
from wowperf.domain.season import (
    CooldownAbility,
    Defensives,
    Externals,
    ThroughputCooldowns,
)


def test_season_data_is_read_from_a_toml_file(tmp_path: Path) -> None:
    path = tmp_path / "season.toml"
    path.write_text(
        '[death_penalty]\n'
        'seconds = 4.0\n'
        'seconds_high_key = 14.0\n'
        'high_key_threshold = 10\n',
        encoding="utf-8",
    )
    season = load_season_data(path)
    assert season.death_penalty(9) == 4.0
    assert season.death_penalty(10) == 14.0


def test_the_committed_season_file_parses() -> None:
    season = load_season_data(DEFAULT_SEASON_PATH)
    assert season.death_penalty(2) == 5.0
    assert season.death_penalty(12) == 15.0


def test_the_raid_partition_is_read_from_the_file_not_assumed(tmp_path: Path) -> None:
    # 7, never the 1 the committed file currently carries: a loader that
    # returned the old hardcoded literal instead of reading the file would
    # pass against 1 and fail here.
    path = tmp_path / "season.toml"
    path.write_text('[raid]\npartition = 7\n', encoding="utf-8")
    assert load_raid_partition(path) == 7


def test_the_committed_season_file_carries_a_raid_partition() -> None:
    # A typo in the committed block fails here rather than at the first live
    # raid query. The value is not pinned: a partition is whatever the current
    # tier's is, and pinning one would make a new tier look like a code failure.
    assert load_raid_partition(DEFAULT_SEASON_PATH) >= 1


def test_the_length_a_raid_boss_gives_cooldowns_back_at_is_read_from_the_file(
    tmp_path: Path,
) -> None:
    # 95, never the value the committed file carries: a loader that returned a
    # literal instead of reading the file would pass against that one.
    path = tmp_path / "season.toml"
    path.write_text('[raid]\ncooldowns_given_back_seconds = 95\n', encoding="utf-8")
    length = load_raid_cooldowns_given_back(path)
    assert (length, type(length)) == (95.0, float)


def test_the_committed_season_file_dates_the_length_cooldowns_are_given_back_at() -> None:
    # The value is not pinned: a patch can move the line, and the date beside it
    # says which logs it was last measured on.
    assert load_raid_cooldowns_given_back(DEFAULT_SEASON_PATH) > 0
    raid = tomllib.loads(DEFAULT_SEASON_PATH.read_text(encoding="utf-8"))["raid"]
    assert date.fromisoformat(raid["verified_given_back"]) >= date(2026, 12, 28)


def test_a_missing_file_says_which_one(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="nope.toml"):
        load_season_data(tmp_path / "nope.toml")


def test_the_committed_defensives_file_parses() -> None:
    from wowperf.adapters.config.toml import DEFAULT_DEFENSIVES_PATH, load_defensives

    defensives = load_defensives(DEFAULT_DEFENSIVES_PATH)
    arcane = defensives.for_spec("Mage", "Arcane")
    assert any(ability.name == "Ice Block" for ability in arcane)
    # A class that cannot exist, so this keeps testing the empty-result path
    # however complete the file becomes.
    assert defensives.for_spec("Bard", "Jazz") == ()


def test_the_defensive_list_carries_cooldowns_and_charges() -> None:
    # Structure, not values: a cooldown is whatever the game currently says, and
    # pinning one here would make a balance patch look like a code failure. The
    # file's `verified` date records when the numbers were last checked.
    from wowperf.adapters.config.toml import load_defensives

    defensives = load_defensives()

    icebound = next(
        a for a in defensives.for_spec("DeathKnight", "Blood") if a.ability_id == 48792
    )
    assert icebound.name == "Icebound Fortitude"
    assert icebound.cooldown_seconds > 0
    assert icebound.charges == 1

    # An ability whose charges are not the default, so the field is actually read
    # rather than defaulted past.
    instincts = next(
        a for a in defensives.for_spec("Druid", "Guardian") if a.ability_id == 61336
    )
    assert instincts.charges == 2


def test_every_listed_defensive_has_a_positive_cooldown() -> None:
    from wowperf.adapters.config.toml import load_defensives

    defensives = load_defensives()

    for _spec, abilities in defensives.entries:
        for ability in abilities:
            assert ability.cooldown_seconds > 0, f"{ability.name} has no usable cooldown"


# The class strings Warcraft Logs actually returns, read from `subType` on player
# actors in cached responses on 2026-09-05. They carry no spaces: a key written
# "Death Knight/Blood" or "Hunter/Beast Mastery" matches no player, silently, for
# as long as it goes unnoticed.
WCL_CLASS_NAMES = frozenset(
    {
        "DeathKnight", "DemonHunter", "Druid", "Evoker", "Hunter", "Mage", "Monk",
        "Paladin", "Priest", "Rogue", "Shaman", "Warlock", "Warrior",
    }
)


def test_every_spec_key_names_a_class_the_log_api_reports() -> None:
    from wowperf.adapters.config.toml import load_defensives

    unknown = []
    for key, _abilities in load_defensives().entries:
        class_name, _, spec = key.partition("/")
        if class_name not in WCL_CLASS_NAMES or not spec:
            unknown.append(key)
    assert unknown == [], f"spec keys that can never match a player: {unknown}"


def test_the_defensive_list_covers_every_specialisation_of_every_class() -> None:
    """A specialisation left out reads as one whose players had nothing to press, and no
    page says that the list is what lacks it. The game gives each class three, druids four."""
    from wowperf.adapters.config.toml import load_defensives

    listed = Counter(key.partition("/")[0] for key, _ in load_defensives().entries)

    assert listed == {name: 4 if name == "Druid" else 3 for name in WCL_CLASS_NAMES}


def test_a_devourer_is_listed_with_the_blur_their_logs_cast() -> None:
    from wowperf.adapters.config.toml import load_defensives

    [blur] = load_defensives().for_spec("DemonHunter", "Devourer")

    assert (blur.ability_id, blur.name, blur.charges) == (198589, "Blur", 1)


@pytest.mark.parametrize("spec", ["Arcane", "Fire", "Frost"])
def test_no_mage_is_listed_with_a_spell_that_no_longer_prevents_damage(spec: str) -> None:
    """Patch 12.0.0 took the damage reduction off Mirror Image and Greater Invisibility: a
    death card calling one of them ready would name an answer that was none."""
    from wowperf.adapters.config.toml import load_defensives

    names = {ability.name for ability in load_defensives().for_spec("Mage", spec)}

    assert "Ice Block" in names
    assert not names & {"Mirror Image", "Greater Invisibility"}


@pytest.mark.parametrize("spec", ["Arcane", "Fire", "Frost"])
def test_a_mage_is_listed_with_ice_cold_beside_the_ice_block_it_replaces(spec: str) -> None:
    """The log names the talent's button apart. No source states its cooldown, so the entry takes
    Ice Block's: the two move together."""
    from wowperf.adapters.config.toml import load_defensives

    by_name = {ability.name: ability for ability in load_defensives().for_spec("Mage", spec)}

    assert by_name["Ice Cold"].ability_id == 414658
    assert by_name["Ice Cold"].cooldown_seconds == by_name["Ice Block"].cooldown_seconds


def test_no_spec_lists_the_same_ability_twice() -> None:
    from wowperf.adapters.config.toml import load_defensives

    duplicated = []
    for key, abilities in load_defensives().entries:
        ids = [ability.ability_id for ability in abilities]
        if len(ids) != len(set(ids)):
            duplicated.append(key)
    assert duplicated == [], f"specs listing an ability more than once: {duplicated}"


def test_no_spec_is_listed_twice() -> None:
    # TOML itself rejects a duplicated table, but the entries are a tuple of pairs
    # rather than a dict, so a future loader change could let one through and
    # `for_spec` would silently return only the first.
    from wowperf.adapters.config.toml import load_defensives

    keys = [key for key, _ in load_defensives().entries]
    assert len(keys) == len(set(keys)), "a spec appears more than once"


def test_the_committed_consumables_file_parses() -> None:
    from wowperf.adapters.config.toml import DEFAULT_CONSUMABLES_PATH, load_consumables

    consumables = load_consumables(DEFAULT_CONSUMABLES_PATH)
    names = {category.name for category in consumables.categories}
    assert names == {"health potion", "healthstone", "combat potion"}


def test_the_combat_potion_category_is_excluded_from_survival_categories() -> None:
    # A damage potion shares no cooldown with a health potion in the sense the
    # death-gated survival analysis cares about, so `survival = false` in the
    # data file must keep it out of `for_survival()` while `categories` (read
    # above) still carries it for the comparison half.
    from wowperf.adapters.config.toml import load_consumables

    consumables = load_consumables()
    survival_names = {category.name for category in consumables.for_survival()}
    assert "combat potion" not in survival_names
    assert {"health potion", "healthstone"} <= survival_names


def test_no_combat_potion_is_also_listed_as_a_survival_consumable() -> None:
    # `survival = false` keeps the category out, not its ids: one listed under
    # "health potion" as well would reach the death-gated analysis from there.
    from wowperf.adapters.config.toml import load_consumables

    consumables = load_consumables()
    combat = next(c for c in consumables.categories if c.name == "combat potion")
    survival_ids = {one for c in consumables.for_survival() for one in c.ability_ids}
    assert survival_ids.isdisjoint(combat.ability_ids)


def test_a_category_carries_its_cooldown_and_every_id_that_shares_it() -> None:
    from wowperf.adapters.config.toml import load_consumables

    stone = next(c for c in load_consumables().categories if c.name == "healthstone")
    assert stone.cooldown_seconds == 60.0
    # Soulburn: Healthstone consumes one without being drunk itself, so it has to
    # block the category like any other id in it.
    assert 387636 in stone.ability_ids


def test_every_consumable_category_has_a_positive_cooldown_and_some_ids() -> None:
    from wowperf.adapters.config.toml import load_consumables

    for category in load_consumables().categories:
        assert category.cooldown_seconds > 0, f"{category.name} has no usable cooldown"
        assert category.ability_ids, f"{category.name} lists no abilities"


def test_no_ability_belongs_to_two_categories() -> None:
    # An id in two categories would make availability depend on which category
    # was consulted first, which is not a question with an answer.
    from wowperf.adapters.config.toml import load_consumables

    seen: set[int] = set()
    for category in load_consumables().categories:
        overlap = seen & set(category.ability_ids)
        assert not overlap, f"{category.name} repeats ids from another category: {overlap}"
        seen |= set(category.ability_ids)


def test_the_committed_throughput_file_parses() -> None:
    from wowperf.adapters.config.toml import DEFAULT_THROUGHPUT_PATH, load_throughput_cooldowns

    cooldowns = load_throughput_cooldowns(DEFAULT_THROUGHPUT_PATH)
    assert cooldowns.for_spec("Mage", "Frost"), "Frost Mage has no throughput cooldowns listed"
    assert cooldowns.for_spec("Bard", "Jazz") == ()


def test_every_throughput_cooldown_is_long_enough_to_be_one() -> None:
    # The data file's own criterion. A 30s rotational ability is not a cooldown
    # anyone plans a pull around, and listing one would make the alignment claim
    # fire on abilities nobody holds.
    from wowperf.adapters.config.toml import load_throughput_cooldowns

    for spec, abilities in load_throughput_cooldowns().entries:
        for ability in abilities:
            assert ability.cooldown_seconds >= 45.0, f"{spec}: {ability.name} is too short"


def test_every_throughput_spec_key_names_a_class_the_log_api_reports() -> None:
    from wowperf.adapters.config.toml import load_throughput_cooldowns

    unknown = []
    for key, _abilities in load_throughput_cooldowns().entries:
        class_name, _, spec = key.partition("/")
        if class_name not in WCL_CLASS_NAMES or not spec:
            unknown.append(key)
    assert unknown == [], f"spec keys that can never match a player: {unknown}"


def test_the_committed_roles_file_names_six_tanks_and_seven_healers() -> None:
    from wowperf.adapters.config.toml import load_roles

    roles = load_roles()
    assert len(roles.tanks) == 6
    assert len(roles.healers) == 7
    assert not set(roles.tanks) & set(roles.healers)
    assert all(entry.count("/") == 1 for entry in roles.tanks + roles.healers)


def test_no_ability_is_both_a_defensive_and_a_throughput_cooldown_for_one_spec() -> None:
    """The two files ask opposite questions, so an ability in both answers neither.

    Several abilities are genuinely dual-purpose — a tank cooldown that also
    raises damage — and the judgement of which file owns one belongs in the data,
    made once, rather than being made twice and disagreeing.
    """
    from wowperf.adapters.config.toml import load_defensives, load_throughput_cooldowns

    defensive = {key: {a.ability_id for a in abilities}
                 for key, abilities in load_defensives().entries}
    clashes = []
    for key, abilities in load_throughput_cooldowns().entries:
        overlap = defensive.get(key, set()) & {ability.ability_id for ability in abilities}
        if overlap:
            clashes.append((key, sorted(overlap)))
    assert clashes == [], f"listed as both defensive and throughput: {clashes}"


def test_the_committed_externals_file_parses_and_names_healer_externals() -> None:
    from wowperf.adapters.config.toml import DEFAULT_EXTERNALS_PATH, load_externals

    externals = load_externals(DEFAULT_EXTERNALS_PATH)
    names = {ability.name for _, abilities in externals.entries for ability in abilities}
    assert {"Pain Suppression", "Ironbark", "Life Cocoon", "Guardian Spirit"} <= names
    assert externals.for_spec("Bard", "Jazz") == ()


def test_every_external_has_a_positive_cooldown_and_a_valid_spec_key() -> None:
    from wowperf.adapters.config.toml import load_externals

    for key, abilities in load_externals().entries:
        class_name, _, spec = key.partition("/")
        assert class_name in WCL_CLASS_NAMES and spec, f"spec key can never match: {key}"
        for ability in abilities:
            assert ability.cooldown_seconds > 0, f"{key}: {ability.name} has no cooldown"
            assert ability.charges >= 1


def test_the_committed_resurrections_file_lists_self_resurrection_spells() -> None:
    from wowperf.adapters.config.toml import DEFAULT_RESURRECTIONS_PATH, load_self_resurrections

    spells = load_self_resurrections(DEFAULT_RESURRECTIONS_PATH)
    assert spells.ability_ids, "the file lists no spell at all"
    assert len(set(spells.ability_ids)) == len(spells.ability_ids)


def test_no_ability_lives_in_two_of_the_three_cooldown_files_for_one_spec() -> None:
    """Defensives, throughput cooldowns and externals ask three different questions.

    An ability answering two of them at once would be judged twice and could
    disagree with itself; the judgement of which file owns it is made once, in
    the data.
    """
    from wowperf.adapters.config.toml import (
        load_defensives,
        load_externals,
        load_throughput_cooldowns,
    )

    owners: dict[tuple[str, int], list[str]] = {}
    for label, loaded in (
        ("defensive", load_defensives()),
        ("throughput", load_throughput_cooldowns()),
        ("external", load_externals()),
    ):
        for key, abilities in loaded.entries:
            for ability in abilities:
                owners.setdefault((key, ability.ability_id), []).append(label)
    clashes = {k: v for k, v in owners.items() if len(v) > 1}
    assert clashes == {}, f"listed in more than one file: {clashes}"


def test_the_consumable_buffs_file_loads_its_three_categories() -> None:
    from wowperf.adapters.config.toml import load_consumable_buffs

    buffs = load_consumable_buffs()
    assert set(buffs.categories()) == {"flask", "food", "augment rune"}


def test_well_fed_carries_every_id_it_was_measured_under() -> None:
    from wowperf.adapters.config.toml import load_consumable_buffs

    # Measured 2026-09-14: `Well Fed` spans six ability ids. One id per
    # category would miss five of them and report a fed player as unfed.
    assert len(load_consumable_buffs().ids_for("food")) >= 6


def test_an_unknown_category_has_no_ids() -> None:
    from wowperf.adapters.config.toml import load_consumable_buffs

    assert load_consumable_buffs().ids_for("weapon oil") == ()


def test_no_consumable_buff_category_carries_the_id_measured_for_another() -> None:
    # A wholesale swap of two categories' id lists would still pass the exact-name
    # check above, and would still pass food's >=6 count check above (augment
    # rune also lists more than six ids). Anchoring one measured id per category
    # to that category, and only that category, is what catches a swap.
    from wowperf.adapters.config.toml import load_consumable_buffs

    buffs = load_consumable_buffs()
    known_id_by_category = {
        "flask": 1235057,  # Flask of Thalassian Resistance
        "food": 451920,
        "augment rune": 1287770,  # Rune of the Versatile Warrior
    }
    for category, ability_id in known_id_by_category.items():
        for other_category in known_id_by_category:
            if other_category == category:
                assert ability_id in buffs.ids_for(category)
            else:
                assert ability_id not in buffs.ids_for(other_category)


def test_the_combat_potion_category_is_loaded_from_consumables() -> None:
    from wowperf.adapters.config.toml import load_consumables

    names = {category.name for category in load_consumables().categories}
    assert "combat potion" in names


def test_slot_names_are_read_from_a_toml_file(tmp_path: Path) -> None:
    from wowperf.adapters.config.toml import load_slot_names

    path = tmp_path / "slot_names.toml"
    path.write_text(
        'verified = "2026-09-14"\n'
        "[slots]\n"
        '7 = "feet"\n'
        '12 = "trinket"\n',
        encoding="utf-8",
    )
    slot_names = load_slot_names(path)
    assert slot_names.name_for(7) == "feet"
    assert slot_names.name_for(12) == "trinket"


def test_an_unlisted_slot_falls_back_to_its_raw_index() -> None:
    from wowperf.adapters.config.toml import load_slot_names

    # Slots 3 and 17 were never identified and are absent from the committed
    # file on purpose; the fallback must not invent a name for them.
    slot_names = load_slot_names()
    assert slot_names.name_for(3) == "slot 3"
    assert slot_names.name_for(17) == "slot 17"


def test_the_committed_slot_names_file_names_every_identified_slot() -> None:
    from wowperf.adapters.config.toml import load_slot_names

    slot_names = load_slot_names()
    # Read off icon filenames, per `.claude/skills/wcl-api/SKILL.md`.
    expected = {
        0: "head", 1: "neck", 2: "shoulder", 4: "chest", 5: "waist", 6: "legs",
        7: "feet", 8: "wrist", 9: "hands", 10: "ring", 11: "ring", 12: "trinket",
        13: "trinket", 14: "back", 15: "main hand", 16: "off hand",
    }
    for slot, name in expected.items():
        assert slot_names.name_for(slot) == name


def test_a_group_marker_is_read_and_its_absence_reads_false(tmp_path: Path) -> None:
    from wowperf.adapters.config.toml import load_externals

    path = tmp_path / "externals.toml"
    path.write_text(
        'verified = "2026-09-29"\n\n'
        '["Warrior/Arms"]\n'
        "abilities = [\n"
        '  { ability_id = 97462, name = "Rallying Cry", cooldown_seconds = 180.0, group = true },\n'
        '  { ability_id = 3411, name = "Intervene", cooldown_seconds = 30.0 },\n'
        "]\n",
        encoding="utf-8",
    )
    [rallying, intervene] = load_externals(path).for_spec("Warrior", "Arms")
    assert (rallying.name, rallying.group) == ("Rallying Cry", True)
    assert (intervene.name, intervene.group) == ("Intervene", False)


def test_the_other_ids_of_an_external_are_read_and_their_absence_reads_none(
    tmp_path: Path,
) -> None:
    from wowperf.adapters.config.toml import load_externals

    path = tmp_path / "externals.toml"
    path.write_text(
        'verified = "2026-12-29"\n\n'
        '["Paladin/Holy"]\n'
        "abilities = [\n"
        '  { ability_id = 633, name = "Lay on Hands", cooldown_seconds = 600.0, '
        "also_cast_as = [471195] },\n"
        '  { ability_id = 6940, name = "Blessing of Sacrifice", cooldown_seconds = 120.0 },\n'
        "]\n",
        encoding="utf-8",
    )
    [hands, sacrifice] = load_externals(path).for_spec("Paladin", "Holy")
    assert hands.cast_ids == (633, 471195)
    assert sacrifice.cast_ids == (6940,)


def test_an_external_says_whether_its_holder_can_take_it_and_which_talent_gives_it(
    tmp_path: Path,
) -> None:
    from wowperf.adapters.config.toml import load_externals

    path = tmp_path / "externals.toml"
    path.write_text(
        '["Paladin/Holy"]\n'
        "abilities = [\n"
        '  { ability_id = 633, name = "Lay on Hands", cooldown_seconds = 600.0, '
        "on_self = true, talent = 102583 },\n"
        '  { ability_id = 6940, name = "Blessing of Sacrifice", cooldown_seconds = 120.0 },\n'
        "]\n",
        encoding="utf-8",
    )
    [hands, sacrifice] = load_externals(path).for_spec("Paladin", "Holy")
    assert (hands.on_self, hands.talent) == (True, 102583)
    assert (sacrifice.on_self, sacrifice.talent) == (False, None)


@pytest.mark.parametrize("field", ("on_self = true", "talent = 102583"))
def test_a_defensive_with_a_field_of_an_external_is_refused(tmp_path: Path, field: str) -> None:
    from wowperf.adapters.config.toml import load_defensives

    path = tmp_path / "defensives.toml"
    path.write_text(
        '["Paladin/Holy"]\n'
        "abilities = [\n"
        '  { ability_id = 498, name = "Divine Protection", cooldown_seconds = 60.0, '
        f"{field} }},\n"
        "]\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="is an external's alone"):
        load_defensives(path)


ON_SELF = {
    "Druid/Restoration": {"Ironbark": 103141},
    "Evoker/Preservation": {"Time Dilation": 115650},
    "Monk/Mistweaver": {"Life Cocoon": 124875},
    "Paladin/Holy": {"Blessing of Protection": 102604, "Lay on Hands": 102583},
    # Its two blessings share one cooldown, so neither says which talent gives it.
    "Paladin/Protection": {
        "Blessing of Protection": None, "Blessing of Spellwarding": None, "Lay on Hands": 102583,
    },
    "Paladin/Retribution": {"Blessing of Protection": 102604, "Lay on Hands": 102583},
    "Priest/Discipline": {"Pain Suppression": 103713},
    "Priest/Holy": {"Guardian Spirit": 103774},
}


def test_the_committed_lists_say_which_externals_their_holder_can_take() -> None:
    from wowperf.adapters.config.toml import load_saving_tools

    defensives, externals = load_saving_tools()

    held = {
        key: {ability.name: ability.talent for ability in abilities}
        for key, abilities in defensives.own_externals if abilities
    }
    assert held == ON_SELF
    assert externals.for_spec("Paladin", "Holy")[0].name == "Blessing of Protection"
    assert [ability.name for ability in defensives.for_spec("Paladin", "Holy")] == [
        ability.name for ability in defensives.at_death("Paladin", "Holy")
        if ability.name not in held["Paladin/Holy"]
    ]


ADDED = (
    ("defensives", "Monk", "Brewmaster", 1241059, "Celestial Infusion", 90.0),
    ("defensives", "Paladin", "Protection", 389539, "Sentinel", 120.0),
    ("externals", "Paladin", "Protection", 204018, "Blessing of Spellwarding", 300.0),
    ("throughput", "Evoker", "Augmentation", 404977, "Time Skip", 180.0),
    ("throughput", "Warlock", "Demonology", 1276452, "Grimoire: Imp Lord", 120.0),
    ("throughput", "DeathKnight", "Frost", 439843, "Reaper's Mark", 45.0),
    ("throughput", "Rogue", "Subtlety", 426591, "Goremaw's Bite", 45.0),
    ("throughput", "Shaman", "Restoration", 378081, "Nature's Swiftness", 60.0),
)
"""The spells of docs/plans/2026-12-30-own-externals-design.md, section 4, that no list held."""


@pytest.mark.parametrize(("file", "class_name", "spec", "ability_id", "name", "seconds"), ADDED)
def test_a_spell_the_logs_showed_missing_is_listed(
    file: str, class_name: str, spec: str, ability_id: int, name: str, seconds: float
) -> None:
    from wowperf.adapters.config.toml import (
        load_defensives,
        load_externals,
        load_throughput_cooldowns,
    )

    loaded: Defensives | Externals | ThroughputCooldowns
    if file == "defensives":
        loaded = load_defensives()
    elif file == "externals":
        loaded = load_externals()
    else:
        loaded = load_throughput_cooldowns()
    found = [
        (one.name, one.cooldown_seconds, one.charges)
        for one in loaded.for_spec(class_name, spec) if one.ability_id == ability_id
    ]
    assert found == [(name, seconds, 1)]


def test_a_defensive_with_other_ids_is_refused_since_nothing_would_read_them(
    tmp_path: Path,
) -> None:
    from wowperf.adapters.config.toml import load_defensives

    path = tmp_path / "defensives.toml"
    path.write_text(
        '["Paladin/Holy"]\n'
        "abilities = [\n"
        '  { ability_id = 498, name = "Divine Protection", cooldown_seconds = 60.0, '
        "also_cast_as = [403876] },\n"
        "]\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Divine Protection: also_cast_as is an external's alone"):
        load_defensives(path)


def test_a_magic_only_marker_is_read_and_its_absence_reads_false(tmp_path: Path) -> None:
    from wowperf.adapters.config.toml import load_externals

    path = tmp_path / "externals.toml"
    path.write_text(
        'verified = "2026-12-26"\n\n'
        '["DeathKnight/Blood"]\n'
        "abilities = [\n"
        '  { ability_id = 51052, name = "Anti-Magic Zone", cooldown_seconds = 240.0, '
        "group = true, magic_only = true },\n"
        '  { ability_id = 97462, name = "Rallying Cry", cooldown_seconds = 180.0, group = true },\n'
        "]\n",
        encoding="utf-8",
    )
    [zone, rallying] = load_externals(path).for_spec("DeathKnight", "Blood")
    assert (zone.name, zone.magic_only) == ("Anti-Magic Zone", True)
    assert (rallying.name, rallying.magic_only) == ("Rallying Cry", False)


GROUP_THROUGHPUT = {
    ("Druid/Restoration", "Incarnation: Tree of Life"),
    ("Druid/Restoration", "Convoke the Spirits"),
    ("Druid/Restoration", "Tranquility"),
    ("Evoker/Preservation", "Rewind"),
    ("Evoker/Preservation", "Emerald Communion"),
    ("Monk/Mistweaver", "Invoke Yu'lon, the Jade Serpent"),
    ("Monk/Mistweaver", "Invoke Chi-Ji, the Red Crane"),
    ("Monk/Mistweaver", "Revival"),
    ("Monk/Mistweaver", "Restoral"),
    ("Paladin/Holy", "Avenging Wrath"),
    ("Priest/Discipline", "Evangelism"),
    ("Priest/Holy", "Apotheosis"),
    ("Priest/Holy", "Divine Hymn"),
    ("Shaman/Restoration", "Healing Tide Totem"),
    ("Shaman/Restoration", "Ascendance"),
}
"""The healer cooldowns that answer the whole group's damage. Touch of Death, Power Infusion,
Holy Word: Chastise and the rest of the healer blocks answer nobody's damage, or one target's."""

GROUP_EXTERNALS = {
    ("DeathKnight/Blood", "Anti-Magic Zone"),
    ("DeathKnight/Frost", "Anti-Magic Zone"),
    ("DeathKnight/Unholy", "Anti-Magic Zone"),
    ("DemonHunter/Devourer", "Darkness"),
    ("DemonHunter/Havoc", "Darkness"),
    ("DemonHunter/Vengeance", "Darkness"),
    ("Paladin/Holy", "Aura Mastery"),
    ("Priest/Discipline", "Power Word: Barrier"),
    ("Priest/Shadow", "Vampiric Embrace"),
    ("Shaman/Restoration", "Spirit Link Totem"),
    ("Warrior/Arms", "Rallying Cry"),
    ("Warrior/Fury", "Rallying Cry"),
    ("Warrior/Protection", "Rallying Cry"),
}


def test_the_committed_group_markers_are_exactly_the_reviewed_set() -> None:
    from wowperf.adapters.config.toml import load_externals, load_throughput_cooldowns

    def marked(
        entries: tuple[tuple[str, tuple[CooldownAbility, ...]], ...],
    ) -> set[tuple[str, str]]:
        return {(spec, one.name) for spec, abilities in entries for one in abilities if one.group}

    assert marked(load_throughput_cooldowns().entries) == GROUP_THROUGHPUT
    assert marked(load_externals().entries) == GROUP_EXTERNALS


def test_anti_magic_zone_alone_is_marked_as_reducing_magic_damage_only() -> None:
    from wowperf.adapters.config.toml import (
        load_defensives,
        load_externals,
        load_throughput_cooldowns,
    )

    marked = {
        ability.name
        for loaded in (load_defensives(), load_externals(), load_throughput_cooldowns())
        for _, abilities in loaded.entries
        for ability in abilities
        if ability.magic_only
    }
    assert marked == {"Anti-Magic Zone"}


def test_the_committed_lists_give_a_raids_answers_to_those_who_hold_them() -> None:
    """The lists, the roles and the rule together: a Shadow Priest is no healer, and Vampiric
    Embrace still answers for the raid."""
    from wowperf.adapters.config.toml import (
        load_externals,
        load_roles,
        load_throughput_cooldowns,
    )
    from wowperf.domain.analysis.spikes import answers_for
    from wowperf.domain.model import Player

    roster = tuple(
        Player(actor_id=index, name="Emberkin", class_name=class_name, spec=spec, item_level=690)
        for index, (class_name, spec) in enumerate(
            (("DeathKnight", "Blood"), ("DemonHunter", "Havoc"), ("Paladin", "Holy"),
             ("Priest", "Shadow"), ("Paladin", "Retribution"))
        )
    )
    held = [
        (one.actor_id, one.ability.name, one.ability.cooldown_seconds)
        for one in answers_for(
            roster, load_throughput_cooldowns(), load_externals(), load_roles()
        )
    ]
    assert held == [
        (0, "Anti-Magic Zone", 240.0),
        (1, "Darkness", 300.0),
        (2, "Avenging Wrath", 120.0),
        (2, "Aura Mastery", 180.0),
        (3, "Vampiric Embrace", 120.0),
    ]


def test_every_marked_throughput_cooldown_sits_under_a_healer_spec() -> None:
    from wowperf.adapters.config.toml import load_roles, load_throughput_cooldowns

    healers = set(load_roles().healers)
    for spec, abilities in load_throughput_cooldowns().entries:
        if any(one.group for one in abilities):
            assert spec in healers, f"{spec} is not a healer spec"


def test_the_committed_aura_groups_file_carries_the_three_measured_groups() -> None:
    from wowperf.adapters.config.toml import load_aura_groups

    groups = load_aura_groups().groups

    # The first id of each is the main one, the id the merged row is keyed by.
    assert groups == (
        (188290, 391459, 434034),  # Death and Decay, Sanguine Ground, Blood-Soaked Ground
        (81256, 1264407),  # Dancing Rune Weapon, Dance of Midnight
        (55233, 391519),  # Vampiric Blood, Umbilicus Eternus
    )


def test_aura_groups_are_read_from_a_toml_file_in_the_order_written(tmp_path: Path) -> None:
    from wowperf.adapters.config.toml import load_aura_groups

    path = tmp_path / "aura_groups.toml"
    path.write_text(
        'verified = "2026-10-14"\n'
        "[second]\n"
        "ability_ids = [30, 10]\n"
        "[first]\n"
        "ability_ids = [20, 40, 50]\n",
        encoding="utf-8",
    )

    assert load_aura_groups(path).groups == ((30, 10), (20, 40, 50))


def test_an_aura_id_in_two_groups_is_refused(tmp_path: Path) -> None:
    from wowperf.adapters.config.toml import load_aura_groups

    path = tmp_path / "aura_groups.toml"
    path.write_text(
        "[one]\nability_ids = [1, 2]\n[two]\nability_ids = [3, 2]\n", encoding="utf-8"
    )

    with pytest.raises(ValueError, match="ability id 2 is in more than one aura group"):
        load_aura_groups(path)


def test_an_aura_group_of_one_id_is_refused(tmp_path: Path) -> None:
    from wowperf.adapters.config.toml import load_aura_groups

    path = tmp_path / "aura_groups.toml"
    path.write_text("[lonely]\nability_ids = [1]\n", encoding="utf-8")

    with pytest.raises(ValueError, match="at least two ids"):
        load_aura_groups(path)
