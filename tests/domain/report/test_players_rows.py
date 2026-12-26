# ABOUTME: Behaviour tests for a comparison table's rows as the place of their findings.
# ABOUTME: A row a finding is about carries it, the card then draws no card for it, nothing is lost.

from collections.abc import Mapping

from tests.domain.character.builders import a_buff, a_rate, a_stat
from tests.domain.report.test_build_frame import a_pull, a_run
from wowperf.domain.comparison.measures import (
    AbilityRate,
    AuraRow,
    AuraUptime,
    DebuffReach,
    DebuffRow,
    DebuffTable,
    PlayerMeasures,
    Stretch,
    StretchCell,
    Verdict,
)
from wowperf.domain.debuffs import PairingTally
from wowperf.domain.findings import Confidence, Finding
from wowperf.domain.model import LoadedRun, Player
from wowperf.domain.report.ledger import NO_TOOLTIPS, placed_finding_ids
from wowperf.domain.report.model import (
    Badge,
    ComparisonRow,
    ComparisonTable,
    Method,
    PlayerCard,
    Strip,
    Tooltip,
    TooltipLine,
)
from wowperf.domain.report.players import build_players
from wowperf.domain.season import Defensives, ThroughputCooldowns

EMBERKIN = Player(
    actor_id=1, name="Emberkin", class_name="Warrior", spec="Protection", item_level=680
)
STONEWAKE = Player(
    actor_id=2, name="Stonewake", class_name="DeathKnight", spec="Blood", item_level=680
)
SLUG = "emberkin-0"

RATE_METHOD = "Both rates are casts per minute of boss pulls."
ABOVE_METHOD = "This row states a difference and no verdict."

PANEL = Tooltip(lines=(TooltipLine(label="Ours", value="1.4 casts a minute"),))

SHIELD_SLAM = AbilityRate(
    ability_id=2001, name="Shield Slam", ours=1.4, their_median=2.6,
    their_rates=(1.9, 2.6, 3.7), stretch=Stretch.BOSS, verdict=Verdict.BELOW,
)
BELOW_ON_BOSSES = "compare.spells.rate.0.emberkin-0"


def about(
    finding_id: str,
    ability_id: int | None,
    *,
    slug: str = SLUG,
    detail: str = RATE_METHOD,
    evidence: tuple[str, ...] = (),
) -> Finding:
    return Finding(
        id=finding_id, title=f"The sentence of {finding_id}", detail=detail,
        confidence=Confidence.DERIVED, evidence=evidence, ability_id=ability_id,
        player_slug=slug,
    )


def a_debuff_table(*rows: DebuffRow) -> DebuffTable:
    return DebuffTable(rows=rows, seconds=100.0, tally=PairingTally())


NO_REACH = DebuffReach()


def a_debuff(
    ability_id: int, ours: float, *, verdict: Verdict = Verdict.BELOW,
    shared_with: tuple[int, ...] = (), reach: DebuffReach = NO_REACH,
) -> DebuffRow:
    return DebuffRow(
        uptime=AuraUptime(
            ability_id=ability_id, name="Blood Plague", ours=ours, their_median=0.9,
            their_fractions=(0.8, 0.9, 1.0), verdict=verdict,
        ),
        reach=reach,
        shared_with=shared_with,
    )


def card_of(
    measures: PlayerMeasures,
    findings: tuple[Finding, ...] = (),
    tooltips: Mapping[str, Tooltip] = NO_TOOLTIPS,
) -> PlayerCard:
    """Emberkin's card, in a run they share with Stonewake."""
    loaded = LoadedRun(
        run=a_run(players=(EMBERKIN, STONEWAKE), pulls=(a_pull(0, 0, 120_000),))
    )
    return build_players(
        loaded, findings, frozenset({SLUG}), EMBERKIN,
        {finding.id: finding.title for finding in findings},
        Defensives(), ThroughputCooldowns(), tooltips, measures={SLUG: measures},
    )[0]


def table_of(card: PlayerCard, heading: str) -> ComparisonTable:
    return next(table for table in card.comparison_tables if table.heading == heading)


def rows_of(card: PlayerCard, heading: str) -> dict[str, ComparisonRow]:
    return {row.name: row for row in table_of(card, heading).rows}


def test_a_row_a_finding_is_about_carries_its_id_its_panel_and_a_strip() -> None:
    finding = about(
        BELOW_ON_BOSSES, 2001, evidence=("ability 2001", "ours over 648s of boss pulls")
    )

    card = card_of(
        PlayerMeasures(boss=(SHIELD_SLAM,), boss_seconds=648.0), (finding,),
        {BELOW_ON_BOSSES: PANEL},
    )

    [row] = table_of(card, "Casts on boss pulls").rows
    assert row.finding_id == BELOW_ON_BOSSES
    # What the card's evidence lines said is the panel's note.
    assert row.tooltip == Tooltip(
        lines=PANEL.lines, note="ability 2001 · ours over 648s of boss pulls"
    )
    assert row.strip == Strip(low="51.4", width="48.6", median="70.3", ours="37.8")


def test_a_finding_that_earned_no_panel_gives_its_row_no_tooltip() -> None:
    finding = about(BELOW_ON_BOSSES, 2001, evidence=("ability 2001",))

    card = card_of(PlayerMeasures(boss=(SHIELD_SLAM,), boss_seconds=648.0), (finding,))

    [row] = table_of(card, "Casts on boss pulls").rows
    assert (row.finding_id, row.tooltip) == (BELOW_ON_BOSSES, None)


def test_a_finding_with_no_evidence_gives_its_panel_as_it_is() -> None:
    card = card_of(
        PlayerMeasures(boss=(SHIELD_SLAM,), boss_seconds=648.0),
        (about(BELOW_ON_BOSSES, 2001),), {BELOW_ON_BOSSES: PANEL},
    )

    [row] = table_of(card, "Casts on boss pulls").rows
    assert row.tooltip == PANEL


def test_a_row_no_finding_is_about_carries_none_and_keeps_its_strip() -> None:
    """A level row has no finding of its own, and neither has the sixth judged row of a
    family: the verdict stays, with no anchor and no panel."""
    level = a_rate(2002, 5.0, 5.0, name="Revenge")
    sixth = a_rate(2003, 1.0, 4.0, verdict=Verdict.BELOW, name="Thunder Clap")

    card = card_of(
        PlayerMeasures(boss=(SHIELD_SLAM, level, sixth), boss_seconds=648.0),
        (about(BELOW_ON_BOSSES, 2001),),
    )

    rows = rows_of(card, "Casts on boss pulls")
    assert (rows["Revenge"].finding_id, rows["Revenge"].tooltip) == ("", None)
    assert (rows["Thunder Clap"].finding_id, rows["Thunder Clap"].verdict) == ("", "below")
    assert rows["Revenge"].strip == Strip(low="100.0", width="0.0", median="100.0", ours="100.0")


def test_a_trash_finding_lands_on_the_trash_row_and_not_on_the_boss_row() -> None:
    on_trash = SHIELD_SLAM.model_copy(update={"stretch": Stretch.TRASH})
    measures = PlayerMeasures(
        boss=(SHIELD_SLAM,), trash=(on_trash,), boss_seconds=648.0, trash_seconds=950.0,
        pack_count=8,
    )
    trash = "compare.spells.trash.rate.0.emberkin-0"

    card = card_of(measures, (about(trash, 2001),))

    assert rows_of(card, "Casts on boss pulls")["Shield Slam"].finding_id == ""
    assert rows_of(card, "Casts on shared trash packs")["Shield Slam"].finding_id == trash


def test_a_boss_finding_lands_on_the_boss_row_and_not_on_the_trash_row() -> None:
    on_trash = SHIELD_SLAM.model_copy(update={"stretch": Stretch.TRASH})
    measures = PlayerMeasures(
        boss=(SHIELD_SLAM,), trash=(on_trash,), boss_seconds=648.0, trash_seconds=950.0,
        pack_count=8,
    )

    card = card_of(measures, (about(BELOW_ON_BOSSES, 2001),))

    assert rows_of(card, "Casts on boss pulls")["Shield Slam"].finding_id == BELOW_ON_BOSSES
    assert rows_of(card, "Casts on shared trash packs")["Shield Slam"].finding_id == ""


def test_a_teammate_s_finding_about_the_same_ability_lands_on_no_row_of_this_card() -> None:
    theirs = about("compare.spells.rate.0.stonewake-1", 2001, slug="stonewake-1")

    card = card_of(PlayerMeasures(boss=(SHIELD_SLAM,), boss_seconds=648.0), (theirs,))

    [row] = table_of(card, "Casts on boss pulls").rows
    assert row.finding_id == ""


def test_a_buff_s_finding_and_a_debuff_s_each_land_in_their_own_table() -> None:
    """One ability can be a buff on the player and a debuff on the enemies."""
    measures = PlayerMeasures(
        auras=(a_buff(55078, 0.5, 0.9, verdict=Verdict.BELOW, name="Blood Plague"),),
        debuffs=a_debuff_table(a_debuff(55078, 0.45)),
        key_seconds=1834.0,
    )
    buff = about("compare.uptime.self.0.emberkin-0", 55078)
    debuff = about("compare.uptime.debuff.0.emberkin-0", 55078)

    only_debuff = card_of(measures, (debuff,))
    both = card_of(measures, (debuff, buff))

    assert rows_of(only_debuff, "Buff uptime")["Blood Plague"].finding_id == ""
    assert rows_of(only_debuff, "Debuff coverage")["Blood Plague"].finding_id == debuff.id
    assert rows_of(both, "Buff uptime")["Blood Plague"].finding_id == buff.id
    assert rows_of(both, "Debuff coverage")["Blood Plague"].finding_id == debuff.id


def test_a_debuff_shared_with_a_teammate_carries_no_finding() -> None:
    """The row is not judged, whatever a finding says about the ability."""
    measures = PlayerMeasures(
        debuffs=a_debuff_table(a_debuff(55078, 0.45, shared_with=(2,)))
    )
    finding = about("compare.uptime.debuff.0.emberkin-0", 55078)

    card = card_of(measures, (finding,))

    [row] = table_of(card, "Debuff coverage").rows
    assert row.verdict_label == "Shared with Blood Death Knight"
    assert (row.finding_id, row.tooltip) == ("", None)
    # No row took it, so it is still a card.
    assert [one.finding_id for one in card.spell_and_talent_rows] == [finding.id]


def test_the_reach_and_the_stat_rows_carry_no_finding() -> None:
    measures = PlayerMeasures(
        debuffs=a_debuff_table(a_debuff(55078, 0.45)),
        stats=(a_stat("crit", 0.42, 0.31, verdict=Verdict.ABOVE),),
    )
    findings = (
        about("compare.uptime.debuff.0.emberkin-0", 55078),
        about("compare.stats.crit.emberkin-0", None),
    )

    card = card_of(measures, findings)

    assert [row.finding_id for row in table_of(card, "Debuff reach").rows] == [""]
    assert [row.finding_id for row in table_of(card, "Secondary stat balance").rows] == [""]


def test_an_uptime_row_draws_its_strip_from_the_overall_figure() -> None:
    measures = PlayerMeasures(
        auras=(
            AuraRow(uptime=AuraUptime(
                ability_id=195181, name="Bone Shield", ours=0.5, their_median=0.6,
                their_fractions=(0.4, 0.8), verdict=Verdict.LEVEL,
            )),
        ),
        debuffs=a_debuff_table(a_debuff(55078, 0.45)),
        key_seconds=1834.0,
    )

    card = card_of(measures)

    [buff] = table_of(card, "Buff uptime").rows
    [debuff] = table_of(card, "Debuff coverage").rows
    assert buff.strip == Strip(low="50.0", width="50.0", median="75.0", ours="62.5")
    assert debuff.strip == Strip(low="80.0", width="20.0", median="90.0", ours="45.0")


def test_a_reach_row_draws_a_strip_only_where_both_sides_measured_it() -> None:
    """A sample too small to give a median still holds its members' values: they are a
    range with no tick to draw on it, so the row has no strip."""
    measured = DebuffReach(
        overall=StretchCell(ours=0.4, their_median=0.9), overall_fractions=(0.8, 0.9, 1.0)
    )
    too_few = DebuffReach(overall=StretchCell(ours=0.4), overall_fractions=(0.8, 0.9))
    measures = PlayerMeasures(
        debuffs=a_debuff_table(
            a_debuff(55078, 0.45, reach=measured),
            a_debuff(194310, 0.30, reach=DebuffReach(overall=StretchCell(ours=0.4))),
            a_debuff(48707, 0.25, reach=too_few),
            a_debuff(191587, 0.20),
        )
    )

    first, second, third, fourth = table_of(card_of(measures), "Debuff reach").rows

    assert first.strip == Strip(low="80.0", width="20.0", median="90.0", ours="40.0")
    assert second.strip is None
    assert third.strip is None
    assert fourth.strip is None


def test_a_stat_row_draws_its_strip_from_the_shares() -> None:
    measures = PlayerMeasures(stats=(a_stat("crit", 0.42, 0.31, verdict=Verdict.ABOVE),))

    [row] = table_of(card_of(measures), "Secondary stat balance").rows

    assert row.strip == Strip(low="73.8", width="0.0", median="73.8", ours="100.0")


def a_card_with_rows_and_cards() -> tuple[PlayerCard, tuple[Finding, ...]]:
    """Two findings two rows carry, beside every family no row can carry."""
    cleave = AbilityRate(
        ability_id=2004, name="Cleave", ours=6.0, their_median=2.0,
        their_rates=(1.0, 2.0, 3.0), stretch=Stretch.BOSS, verdict=Verdict.ABOVE,
    )
    findings = (
        about("compare.spells.missing.0.emberkin-0", 2099),
        about(BELOW_ON_BOSSES, 2001),
        about("compare.spells.above.0.emberkin-0", 2004, detail=ABOVE_METHOD),
        about("compare.spells.level.emberkin-0", None),
        about("compare.talents.emberkin-0", None),
        about("compare.stats.crit.emberkin-0", None),
    )
    measures = PlayerMeasures(
        boss=(SHIELD_SLAM, cleave),
        stats=(a_stat("crit", 0.42, 0.31, verdict=Verdict.ABOVE),),
        boss_seconds=648.0,
    )
    return card_of(measures, findings), findings


def test_a_card_draws_no_card_for_a_finding_one_of_its_rows_carries() -> None:
    card, _findings = a_card_with_rows_and_cards()

    assert [row.finding_id for row in card.spell_and_talent_rows] == [
        "compare.spells.missing.0.emberkin-0",
        "compare.spells.level.emberkin-0",
        "compare.talents.emberkin-0",
        "compare.stats.crit.emberkin-0",
    ]


def test_every_finding_of_a_card_is_a_card_or_a_row_and_never_both() -> None:
    card, findings = a_card_with_rows_and_cards()
    as_cards = [row.finding_id for row in card.spell_and_talent_rows]
    as_rows = [
        row.finding_id
        for table in card.comparison_tables for row in table.rows if row.finding_id
    ]

    assert as_rows == ["compare.spells.above.0.emberkin-0", BELOW_ON_BOSSES]
    assert sorted(as_cards + as_rows) == sorted(finding.id for finding in findings)


def test_the_findings_a_card_s_rows_carry_are_placed() -> None:
    """`build_observations` takes what no field claims: a row's finding is claimed."""
    card, findings = a_card_with_rows_and_cards()

    assert placed_finding_ids((), {}, (card,)) == {finding.id for finding in findings}


def test_a_table_states_once_the_method_its_rows_findings_repeated() -> None:
    """One paragraph per distinct detail, under the verdict of the first row that gave it,
    in the rows' order: the widest gap is above here, so its paragraph comes first."""
    thunder = AbilityRate(
        ability_id=2003, name="Thunder Clap", ours=3.0, their_median=4.5,
        their_rates=(4.0, 4.5, 5.0), stretch=Stretch.BOSS, verdict=Verdict.BELOW,
    )
    cleave = AbilityRate(
        ability_id=2004, name="Cleave", ours=6.0, their_median=2.0,
        their_rates=(1.0, 2.0, 3.0), stretch=Stretch.BOSS, verdict=Verdict.ABOVE,
    )
    findings = (
        about(BELOW_ON_BOSSES, 2001),
        about("compare.spells.rate.1.emberkin-0", 2003),
        about("compare.spells.above.0.emberkin-0", 2004, detail=ABOVE_METHOD),
    )

    card = card_of(
        PlayerMeasures(boss=(SHIELD_SLAM, thunder, cleave), boss_seconds=648.0), findings
    )

    table = table_of(card, "Casts on boss pulls")
    assert [row.name for row in table.rows] == ["Cleave", "Thunder Clap", "Shield Slam"]
    assert table.methods == (
        Method(label="Above", text=ABOVE_METHOD),
        Method(label="Below", text=RATE_METHOD),
    )


def test_a_method_two_verdicts_share_is_stated_once_under_the_first_row_s() -> None:
    """The comparison gives each verdict a paragraph of its own. Were two to share one,
    it is still said once, and the row that leads the table is the one that names it."""
    thunder = AbilityRate(
        ability_id=2003, name="Thunder Clap", ours=3.0, their_median=4.5,
        their_rates=(4.0, 4.5, 5.0), stretch=Stretch.BOSS, verdict=Verdict.BELOW,
    )
    cleave = AbilityRate(
        ability_id=2004, name="Cleave", ours=6.0, their_median=2.0,
        their_rates=(1.0, 2.0, 3.0), stretch=Stretch.BOSS, verdict=Verdict.ABOVE,
    )
    findings = (
        about("compare.spells.rate.0.emberkin-0", 2003),
        about("compare.spells.above.0.emberkin-0", 2004),
    )

    card = card_of(PlayerMeasures(boss=(thunder, cleave), boss_seconds=648.0), findings)

    table = table_of(card, "Casts on boss pulls")
    assert [row.name for row in table.rows] == ["Cleave", "Thunder Clap"]
    assert table.methods == (Method(label="Above", text=RATE_METHOD),)


def test_a_table_whose_rows_carry_no_finding_states_no_method() -> None:
    measures = PlayerMeasures(
        boss=(SHIELD_SLAM,), trash=(SHIELD_SLAM.model_copy(update={"stretch": Stretch.TRASH}),),
        boss_seconds=648.0, trash_seconds=950.0, pack_count=8,
    )

    card = card_of(measures, (about(BELOW_ON_BOSSES, 2001),))

    assert table_of(card, "Casts on shared trash packs").methods == ()
    assert len(table_of(card, "Casts on boss pulls").methods) == 1


def test_every_table_carries_the_derived_badge_and_no_caption_says_it_again() -> None:
    measures = PlayerMeasures(
        boss=(SHIELD_SLAM,), trash=(SHIELD_SLAM.model_copy(update={"stretch": Stretch.TRASH}),),
        auras=(a_buff(195181, 0.5, 0.9),),
        debuffs=a_debuff_table(a_debuff(55078, 0.45)),
        stats=(a_stat("crit", 0.42, 0.31),),
        boss_seconds=648.0, trash_seconds=950.0, pack_count=8, key_seconds=1834.0,
    )

    tables = card_of(measures).comparison_tables

    assert [table.heading for table in tables] == [
        "Casts on boss pulls", "Casts on shared trash packs", "Buff uptime",
        "Debuff coverage", "Debuff reach", "Secondary stat balance",
    ]
    for table in tables:
        assert table.badge == Badge(label="derived", tint="badge-derived"), table.heading
        assert "Derived" not in table.caption, table.heading
        assert table.caption.endswith("."), table.heading
