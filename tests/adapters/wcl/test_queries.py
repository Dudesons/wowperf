# ABOUTME: Tests the quota block spliced into every operation, so each query reports its own cost.
# ABOUTME: A query the splice cannot parse must go out untouched rather than corrupted.

from wowperf.adapters.wcl import queries
from wowperf.adapters.wcl.queries import (
    AFFIXES_QUERY,
    DAMAGE_DONE_PLACES_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    ENCOUNTER_ZONE_QUERY,
    ENEMY_BUFFS_QUERY,
    ENEMY_CAST_POSITIONS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEBUFFS_QUERY,
    FIGHTS_QUERY,
    KILL_BOARD_QUERY,
    PLAYER_BUFFS_QUERY,
    PLAYER_DEBUFFS_QUERY,
    PLAYER_DETAILS_QUERY,
    RATE_LIMIT_QUERY,
    ZONE_QUERY,
    character_runs_query,
    operation_name,
    with_rate_limit,
)
from wowperf.domain.report.character_build import SELECTION_QUERIES

BLOCK = "rateLimitData { limitPerHour pointsSpentThisHour pointsResetIn }"


def test_the_block_becomes_the_first_selection_of_a_query_taking_variables() -> None:
    spliced = with_rate_limit(FIGHTS_QUERY).strip().splitlines()

    assert spliced[0] == "query Fights($code: String!) {"
    assert spliced[1].strip() == BLOCK
    assert spliced[2].strip() == "reportData {"


def test_the_block_becomes_the_first_selection_of_a_query_taking_none() -> None:
    spliced = with_rate_limit(AFFIXES_QUERY).strip().splitlines()

    assert spliced[0] == "query Affixes {"
    assert spliced[1].strip() == BLOCK


def test_a_query_already_selecting_the_quota_is_left_alone() -> None:
    """Splicing a second copy in would be harmless but dishonest about the query."""
    assert with_rate_limit(RATE_LIMIT_QUERY) == RATE_LIMIT_QUERY


def test_an_operation_the_splice_cannot_recognise_goes_out_untouched() -> None:
    """Instrumentation must never be the reason a query stops working."""
    anonymous = "query { hello }"

    assert with_rate_limit(anonymous) == anonymous


def _every_query() -> dict[str, str]:
    """Every operation this module can send, the generated ones included."""
    named = {
        name: value
        for name, value in vars(queries).items()
        if name.endswith("_QUERY") and isinstance(value, str)
    }
    named["talents_query"] = queries.talents_query([12, 7])
    named["character_runs_query"] = queries.character_runs_query([102, 101])
    return named


def test_every_query_in_the_module_carries_the_block_as_its_first_selection() -> None:
    """A query the splice misses is a query whose cost stays invisible.

    Three of these wrap their variable list over several lines, so "first
    selection" is read as "nothing but the operation's own opening brace comes
    before the block", not as a line number.
    """
    unspliced = {}
    for name, query in _every_query().items():
        if name == "RATE_LIMIT_QUERY":
            continue
        before, block, _ = with_rate_limit(query).partition(BLOCK)
        if not block or before.count("{") != 1 or not before.rstrip().endswith("{"):
            unspliced[name] = query.strip().splitlines()[0]

    assert unspliced == {}


def test_a_comment_that_looks_like_a_header_is_not_mistaken_for_the_operation() -> None:
    """Splicing at the comment would put the block outside any operation and
    break a query that was perfectly valid before we touched it."""
    query = "# query Bar {\nquery Foo { hello }"

    assert queries.operation_name(query) == "Foo"
    assert with_rate_limit(query) == f"# query Bar {{\nquery Foo {{\n  {BLOCK} hello }}"


def test_an_operation_with_no_recognisable_header_has_no_name() -> None:
    assert queries.operation_name("query { hello }") is None


def test_the_player_details_query_asks_for_combatant_info() -> None:
    # The flag defaults off, and without it combatantInfo comes back as an
    # empty list rather than an error, so a query missing it fails silently.
    # Measured 2026-09-14; see the wcl-api skill.
    assert "includeCombatantInfo: true" in PLAYER_DETAILS_QUERY


def test_the_positions_query_asks_for_friendly_hits_taken_with_the_resource_flag() -> None:
    # The victim's x and y ride on the flag alone, and the raid lab's offline
    # fixture answers by operation name, so a query that dropped the flag or the
    # filter would still pass every provisioning test. Measured 2026-12-19; see
    # the wcl-api skill, "Positions, and what the resource flag adds".
    assert operation_name(DAMAGE_TAKEN_POSITIONS_QUERY) == "DamageTakenPositions"
    assert "dataType: DamageTaken" in DAMAGE_TAKEN_POSITIONS_QUERY
    assert "includeResources: true" in DAMAGE_TAKEN_POSITIONS_QUERY
    assert "hostilityType: Friendlies" in DAMAGE_TAKEN_POSITIONS_QUERY


def test_the_enemy_cast_positions_query_is_the_enemy_casts_one_with_the_resource_flag() -> None:
    # The lab finds an answer on disk by its query's exact text, so the core's own query must
    # not gain the flag: every pull already read would lose its enemy casts. Measured
    # 2026-12-27; see the wcl-api skill, "Positions, and what the resource flag adds".
    assert operation_name(ENEMY_CAST_POSITIONS_QUERY) == "EnemyCastPositions"
    assert ENEMY_CAST_POSITIONS_QUERY == (
        ENEMY_CASTS_QUERY.replace("query EnemyCasts(", "query EnemyCastPositions(")
        .replace("        limit: 10000", "        includeResources: true\n        limit: 10000")
    )
    assert "includeResources" not in ENEMY_CASTS_QUERY


def test_the_player_debuffs_query_asks_for_our_debuffs_filtered_on_the_server() -> None:
    # The raid lab's offline fixture answers by operation name, so a query that lost its
    # filter or its side would still pass every provisioning test. Verified offline on
    # 2026-12-22; see the wcl-api skill, "The players' debuffs, filtered by ability".
    assert operation_name(PLAYER_DEBUFFS_QUERY) == "PlayerDebuffs"
    assert "dataType: Debuffs" in PLAYER_DEBUFFS_QUERY
    assert "hostilityType: Friendlies" in PLAYER_DEBUFFS_QUERY
    assert "$filter: String!" in PLAYER_DEBUFFS_QUERY
    assert "filterExpression: $filter" in PLAYER_DEBUFFS_QUERY
    assert "limit: 10000" in PLAYER_DEBUFFS_QUERY


def test_the_player_buffs_query_is_the_enemy_debuffs_one_turned_to_our_buffs() -> None:
    # The raid lab's offline fixture answers by operation name, so a query that gained a filter
    # or lost its side would still pass every provisioning test. Measured 2026-12-25; see the
    # wcl-api skill, "The buff stream and the enemy-debuff stream on a 20-player pull".
    assert operation_name(PLAYER_BUFFS_QUERY) == "PlayerBuffs"
    assert PLAYER_BUFFS_QUERY == (
        ENEMY_DEBUFFS_QUERY.replace("query EnemyDebuffs(", "query PlayerBuffs(")
        .replace("dataType: Debuffs", "dataType: Buffs")
        .replace("hostilityType: Enemies", "hostilityType: Friendlies")
    )
    assert "filterExpression" not in PLAYER_BUFFS_QUERY


def test_the_damage_done_query_asks_for_every_hit_we_deal_as_events() -> None:
    # The raid lab's offline fixture answers by operation name, so a query that lost its
    # filter would still pass every provisioning test. Measured 2026-12-20; see the wcl-api
    # skill, "What the damage-done stream sums to, and where the tables fall short".
    assert operation_name(DAMAGE_DONE_QUERY) == "DamageDone"
    assert "events(" in DAMAGE_DONE_QUERY
    assert "dataType: DamageDone" in DAMAGE_DONE_QUERY
    assert "hostilityType: Friendlies" in DAMAGE_DONE_QUERY
    assert "nextPageTimestamp" in DAMAGE_DONE_QUERY


def test_the_damage_done_places_query_is_the_damage_done_one_with_the_resource_flag() -> None:
    # Measured 2026-12-29: the flag changes no row and costs nothing more, but the lab finds an
    # answer on disk by its query's exact text, so the flagless one must stay as it is.
    assert operation_name(DAMAGE_DONE_PLACES_QUERY) == "DamageDonePlaces"
    assert DAMAGE_DONE_PLACES_QUERY == (
        DAMAGE_DONE_QUERY.replace("query DamageDone(", "query DamageDonePlaces(")
        .replace("        limit: 10000", "        includeResources: true\n        limit: 10000")
    )
    assert "includeResources" not in DAMAGE_DONE_QUERY


def test_the_enemy_buffs_query_is_the_player_buffs_one_turned_to_the_enemies() -> None:
    # Measured 2026-12-29; see the wcl-api skill, "The buff stream and the enemy-debuff stream
    # on a 20-player pull".
    assert operation_name(ENEMY_BUFFS_QUERY) == "EnemyBuffs"
    assert ENEMY_BUFFS_QUERY == (
        PLAYER_BUFFS_QUERY.replace("query PlayerBuffs(", "query EnemyBuffs(")
        .replace("hostilityType: Friendlies", "hostilityType: Enemies")
    )


def test_the_kill_board_query_reads_one_item_level_bracket_of_the_speed_board() -> None:
    # The raid lab's offline fixture answers by operation name, so a query that lost an
    # argument would still pass every draw test. Measured 2026-12-21: design
    # `2026-12-21-lab-references-design.md` section 3.
    assert operation_name(KILL_BOARD_QUERY) == "KillBoard"
    for argument in (
        "metric: speed", "difficulty: $difficulty", "partition: $partition",
        "bracket: $bracket", "page: $page",
    ):
        assert argument in KILL_BOARD_QUERY, argument


def test_the_encounter_zone_query_reads_the_zone_s_brackets_and_partitions() -> None:
    assert operation_name(ENCOUNTER_ZONE_QUERY) == "EncounterZone"
    assert "encounter(id: $encounterId)" in ENCOUNTER_ZONE_QUERY
    assert "brackets { min max bucket type }" in ENCOUNTER_ZONE_QUERY
    assert "partitions { id name default }" in ENCOUNTER_ZONE_QUERY


def test_the_player_details_query_is_named_for_its_operation() -> None:
    assert operation_name(PLAYER_DETAILS_QUERY) == "PlayerDetails"


def test_the_player_details_query_allows_an_unlisted_report() -> None:
    assert "allowUnlisted: true" in PLAYER_DETAILS_QUERY


def test_the_player_details_query_structure_is_correct() -> None:
    # Catches field-name typos like playerDetials, and variable-name mismatches
    # like $fightID instead of $fightId. Task 5 will call this with the exact
    # variable names declared here, so both are runtime failures against a
    # quota-limited API if they slip past tests.
    assert "playerDetails(fightIDs: [$fightId], includeCombatantInfo: true)" in PLAYER_DETAILS_QUERY


def test_the_character_runs_query_aliases_one_ranking_per_dungeon_in_id_order() -> None:
    query = character_runs_query([102, 101])
    assert query.index("e101: encounterRankings(encounterID: 101)") < query.index(
        "e102: encounterRankings(encounterID: 102)"
    )
    assert operation_name(query) == "CharacterRuns"


def test_the_character_kills_query_asks_for_every_patch_at_the_difficulty_named() -> None:
    """Left out, each takes a default that hides kills: the latest partition, the highest
    difficulty."""
    asked = " ".join(queries.CHARACTER_KILLS_QUERY.split())

    assert (
        "encounterRankings( encounterID: $encounterId, difficulty: $difficulty, partition: -1 )"
        in asked
    )


def test_the_character_page_names_its_selection_queries_as_the_client_does() -> None:
    """The domain may not import this module, so it spells the two names itself;
    this is what keeps that spelling the one the cost printout uses."""
    assert SELECTION_QUERIES == (
        operation_name(ZONE_QUERY),
        operation_name(character_runs_query([101])),
    )
