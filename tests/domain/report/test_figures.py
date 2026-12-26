# ABOUTME: A run's figures: which keys a run has, what each is worth, and where each comes from.
# ABOUTME: Every value is text; a figure with no sample has ours and nothing else.

from tests.domain.character.builders import (
    a_buff,
    a_debuff,
    a_finding,
    a_rate,
    a_tempo,
    measures_of,
)
from wowperf.domain.comparison.measures import Stretch, Verdict
from wowperf.domain.events import Death
from wowperf.domain.findings import Confidence, Finding
from wowperf.domain.model import LoadedRun, Run
from wowperf.domain.report.figures import Figure, run_figures
from wowperf.domain.report.model import Strip

SLUG = "emberkin-0"


def a_loaded(*, time_s: float = 1864.0, deaths: int = 2) -> LoadedRun:
    run = Run(
        report_code="abc123", fight_id=36, dungeon_name="Den of Nalorakk", encounter_id=12825,
        keystone_level=16, affix_ids=(9, 10, 147), keystone_time_ms=int(time_s * 1000),
        keystone_bonus=1, count_reached=744, count_required=729, npc_counts=(), players=(),
        pulls=(),
    )
    return LoadedRun(
        run=run,
        deaths=tuple(
            Death(player_name="Emberkin", actor_id=693, timestamp_ms=n, killing_blow="X")
            for n in range(deaths)
        ),
    )


def a_cost(finding_id: str, seconds: float | None,
           confidence: Confidence = Confidence.MEASURED) -> Finding:
    return Finding(id=finding_id, title="A title", detail="", confidence=confidence,
                   seconds_lost=seconds)


def by_key(figures: tuple[Figure, ...]) -> dict[str, Figure]:
    return {figure.key: figure for figure in figures}


def test_a_run_that_was_not_compared_has_its_time_and_its_deaths_and_no_median() -> None:
    figures = run_figures(a_loaded(time_s=1864.0, deaths=2), None, (), None, "")

    assert figures == (
        Figure(key="key.time", label="Key time", ours="31:04", confidence=Confidence.MEASURED),
        Figure(key="key.deaths", label="Deaths", ours="2", confidence=Confidence.MEASURED),
    )


def test_a_run_compared_with_one_reference_names_its_findings_and_has_no_median() -> None:
    """Below the sample's floor the tempo findings stand against one run, which is no
    sample: the figures point at them and state ours alone."""
    findings = (a_cost("compare.duration", 60.0), a_cost("compare.deaths", None))

    figures = by_key(run_figures(a_loaded(), None, findings, None, ""))

    assert figures["key.time"] == Figure(
        key="key.time", label="Key time", ours="31:04", confidence=Confidence.MEASURED,
        finding_id="compare.duration",
    )
    assert figures["key.deaths"] == Figure(
        key="key.deaths", label="Deaths", ours="2", confidence=Confidence.MEASURED,
        finding_id="compare.deaths",
    )
    assert "key.downtime" not in figures


def test_a_compared_run_has_the_four_figures_of_the_key_beside_the_fast_runs() -> None:
    findings = tuple(
        a_cost(finding_id, None)
        for finding_id in ("compare.duration", "compare.deaths", "compare.interrupts")
    )
    tempo = a_tempo(
        time=1864.0, their_time=1700.0, deaths=2, downtime=90.0, kick=0.3
    ).model_copy(update={"time_members": 4})

    figures = by_key(run_figures(a_loaded(time_s=1864.0, deaths=2), tempo, findings, None, ""))

    assert figures["key.time"] == Figure(
        key="key.time", label="Key time", ours="31:04", median="28:20", low="27:20",
        high="29:50", sample=4, confidence=Confidence.DERIVED, finding_id="compare.duration",
        strip=Strip(low="88.0", width="8.0", median="91.2", ours="100.0"),
    )
    assert figures["key.deaths"] == Figure(
        key="key.deaths", label="Deaths", ours="2", median="1", low="0", high="3", sample=5,
        confidence=Confidence.DERIVED, finding_id="compare.deaths",
        strip=Strip(low="0.0", width="100.0", median="33.3", ours="66.7"),
    )
    assert figures["key.downtime"] == Figure(
        key="key.downtime", label="Time between packs", ours="1:30", median="1:40", low="1:20",
        high="2:20", sample=5, confidence=Confidence.DERIVED, finding_id=None,
        strip=Strip(low="57.1", width="42.9", median="71.4", ours="64.3"),
    )
    assert figures["key.kicks"] == Figure(
        key="key.kicks", label="Share of enemy casts kicked", ours="30%", median="30%",
        low="20%", high="50%", sample=5, confidence=Confidence.DERIVED,
        finding_id="compare.interrupts",
        strip=Strip(low="40.0", width="60.0", median="60.0", ours="60.0"),
    )


def test_a_time_withheld_keeps_ours_and_the_other_three_keep_their_sample() -> None:
    tempo = a_tempo(their_time=None)
    withheld = a_cost("compare.duration", None)

    figures = by_key(run_figures(a_loaded(), tempo, (withheld,), None, ""))

    assert figures["key.time"] == Figure(
        key="key.time", label="Key time", ours="31:04", confidence=Confidence.MEASURED,
        finding_id="compare.duration",
    )
    assert figures["key.deaths"].sample == 5
    assert set(figures) == {"key.time", "key.deaths", "key.downtime", "key.kicks"}


def test_a_run_whose_casts_the_log_did_not_resolve_has_no_share_kicked() -> None:
    figures = by_key(run_figures(a_loaded(), a_tempo(kick=None), (), None, ""))

    assert "key.kicks" not in figures
    assert "key.downtime" in figures


def test_ours_is_read_from_the_run_whichever_way_the_figure_comes() -> None:
    loaded = a_loaded(time_s=1864.0, deaths=2)

    alone = by_key(run_figures(loaded, None, (), None, ""))
    compared = by_key(run_figures(loaded, a_tempo(time=9999.0, deaths=99), (), None, ""))

    assert alone["key.time"].ours == compared["key.time"].ours == "31:04"
    assert alone["key.deaths"].ours == compared["key.deaths"].ours == "2"


def test_a_finding_s_seconds_are_a_figure_where_its_id_holds_no_rank_and_no_name() -> None:
    findings = (
        a_cost("deaths.total", 95.0),
        a_cost("time.residual", 412.4),
        a_cost("trash.overage", 61.0, Confidence.DERIVED),
        a_cost("compare.downtime", 20.0, Confidence.DERIVED),
        a_cost("compare.duration", 164.0, Confidence.DERIVED),
        a_cost("time.gap.0", 75.0),
        a_cost("deaths.chain.1", 40.0),
        a_cost("deaths.repeat.Emberkin", 55.0),
        a_cost("compare.route.skipped.0", 33.0),
    )

    figures = [
        figure
        for figure in run_figures(a_loaded(), None, findings, None, "")
        if figure.key.startswith("cost.")
    ]

    assert [(figure.key, figure.ours, figure.confidence.value) for figure in figures] == [
        ("cost.compare.duration", "2:44", "derived"),
        ("cost.deaths.total", "1:35", "measured"),
        ("cost.time.residual", "6:52", "measured"),
        ("cost.compare.downtime", "0:20", "derived"),
        ("cost.trash.overage", "1:01", "derived"),
    ]
    assert figures[1].label == "Play lost to deaths"
    assert all(figure.finding_id == figure.key.removeprefix("cost.") for figure in figures)
    assert all(figure.median is None and figure.sample == 0 for figure in figures)


def test_a_finding_that_states_no_seconds_has_no_cost_and_one_that_lost_none_has_zero() -> None:
    """No seconds is nothing to quote; none lost is a statement, and a note may make it."""
    findings = (a_cost("compare.duration", None), a_cost("deaths.total", 0.0))

    figures = run_figures(a_loaded(), None, findings, None, "")

    assert [figure.key for figure in figures] == ["key.time", "key.deaths", "cost.deaths.total"]
    assert figures[2].ours == "0:00"


def test_the_subject_s_casts_are_figures_by_stretch_and_by_ability() -> None:
    measures = measures_of(
        boss=(a_rate(195182, 6.24, 9.0, verdict=Verdict.BELOW, name="Marrowrend"),),
        trash=(a_rate(195182, 4.0, 4.1, stretch=Stretch.TRASH, name="Marrowrend"),),
    )
    findings = (
        a_finding("compare.spells.rate.0.emberkin-0", ability_id=195182),
        a_finding("compare.spells.trash.rate.0.stonewake-1", slug="stonewake-1",
                  ability_id=195182),
    )

    figures = by_key(run_figures(a_loaded(), None, findings, measures, SLUG))

    assert figures["cast.boss.195182"] == Figure(
        key="cast.boss.195182", label="Marrowrend, casts a minute on bosses", ours="6.2",
        median="9.0", low="9.0", high="9.0", sample=1, confidence=Confidence.DERIVED,
        verdict=Verdict.BELOW, finding_id="compare.spells.rate.0.emberkin-0",
        strip=Strip(low="100.0", width="0.0", median="100.0", ours="69.3"),
    )
    assert figures["cast.trash.195182"] == Figure(
        key="cast.trash.195182", label="Marrowrend, casts a minute on trash", ours="4.0",
        median="4.1", low="4.1", high="4.1", sample=1, confidence=Confidence.DERIVED,
        verdict=Verdict.LEVEL, finding_id=None,
        strip=Strip(low="100.0", width="0.0", median="100.0", ours="97.6"),
    )


def test_a_trash_finding_about_an_ability_is_not_its_boss_figure_s() -> None:
    measures = measures_of(
        boss=(a_rate(195182, 6.0, 9.0),),
        trash=(a_rate(195182, 4.0, 9.0, stretch=Stretch.TRASH),),
    )
    findings = (a_finding("compare.spells.trash.rate.0.emberkin-0", ability_id=195182),)

    figures = by_key(run_figures(a_loaded(), None, findings, measures, SLUG))

    assert figures["cast.boss.195182"].finding_id is None
    assert figures["cast.trash.195182"].finding_id == "compare.spells.trash.rate.0.emberkin-0"


def test_buffs_and_debuffs_are_figures_as_shares_of_time() -> None:
    measures = measures_of(
        auras=(a_buff(77535, 0.624, 0.91, verdict=Verdict.BELOW, name="Blood Shield"),),
        debuffs=(a_debuff(55078, 0.8, 0.95, name="Blood Plague"),),
    )
    findings = (
        a_finding("compare.uptime.self.0.emberkin-0", ability_id=77535),
        a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=55078),
    )

    figures = by_key(run_figures(a_loaded(), None, findings, measures, SLUG))

    assert figures["buff.77535"] == Figure(
        key="buff.77535", label="Blood Shield, uptime", ours="62%", median="91%", low="91%",
        high="91%", sample=1, confidence=Confidence.DERIVED, verdict=Verdict.BELOW,
        finding_id="compare.uptime.self.0.emberkin-0",
        strip=Strip(low="100.0", width="0.0", median="100.0", ours="68.6"),
    )
    assert figures["debuff.55078"] == Figure(
        key="debuff.55078", label="Blood Plague, uptime on enemies", ours="80%", median="95%",
        low="95%", high="95%", sample=1, confidence=Confidence.DERIVED, verdict=Verdict.LEVEL,
        finding_id="compare.uptime.debuff.0.emberkin-0",
        strip=Strip(low="100.0", width="0.0", median="100.0", ours="84.2"),
    )


def test_a_finding_about_a_debuff_is_not_the_finding_of_the_buff_of_the_same_ability() -> None:
    measures = measures_of(
        auras=(a_buff(55078, 0.5, 0.9),), debuffs=(a_debuff(55078, 0.5, 0.9),)
    )
    findings = (a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=55078),)

    figures = by_key(run_figures(a_loaded(), None, findings, measures, SLUG))

    assert figures["buff.55078"].finding_id is None
    assert figures["debuff.55078"].finding_id == "compare.uptime.debuff.0.emberkin-0"


def test_a_debuff_shared_with_a_teammate_is_no_figure_of_the_subject_s() -> None:
    measures = measures_of(
        debuffs=(a_debuff(55078, 0.4, 0.95, shared_with=(694,)), a_debuff(194310, 0.5, 0.6)),
    )

    figures = by_key(run_figures(a_loaded(), None, (), measures, SLUG))

    assert "debuff.55078" not in figures
    assert "debuff.194310" in figures


def test_the_figures_come_in_the_order_a_reader_meets_them() -> None:
    measures = measures_of(
        boss=(a_rate(1, 1.0, 1.0),), trash=(a_rate(2, 1.0, 1.0, stretch=Stretch.TRASH),),
        auras=(a_buff(3, 0.5, 0.5),), debuffs=(a_debuff(4, 0.5, 0.5),),
    )

    figures = run_figures(a_loaded(), a_tempo(), (a_cost("deaths.total", 9.0),), measures, SLUG)

    assert [figure.key for figure in figures] == [
        "key.time", "key.deaths", "key.downtime", "key.kicks", "cost.deaths.total",
        "cast.boss.1", "cast.trash.2", "buff.3", "debuff.4",
    ]


def test_a_figure_s_key_is_one_a_note_can_write_in_braces() -> None:
    measures = measures_of(
        boss=(a_rate(1, 1.0, 1.0),), trash=(a_rate(2, 1.0, 1.0, stretch=Stretch.TRASH),),
        auras=(a_buff(3, 0.5, 0.5),), debuffs=(a_debuff(4, 0.5, 0.5),),
    )
    findings = tuple(a_cost(finding_id, 9.0) for finding_id in (
        "deaths.total", "time.residual", "trash.overage", "compare.downtime", "compare.duration",
    ))

    figures = run_figures(a_loaded(), a_tempo(), findings, measures, SLUG)

    assert len(figures) == 13
    assert all(set(figure.key) <= set("abcdefghijklmnopqrstuvwxyz0123456789_.")
               for figure in figures)


def test_a_figure_s_strip_is_the_page_s_and_never_reaches_the_findings_file() -> None:
    """The findings file is written from each figure's dump: a strip is where the page
    draws the figure, and no value a reader of that file is given."""
    compared, alone = (
        by_key(run_figures(a_loaded(), tempo, (), None, ""))["key.deaths"]
        for tempo in (a_tempo(deaths=2), None)
    )

    assert compared.strip == Strip(low="0.0", width="100.0", median="33.3", ours="66.7")
    assert alone.strip is None
    assert "strip" not in compared.model_dump(mode="json")
    assert "strip" not in compared.model_dump()
    assert set(compared.model_dump(mode="json")) == {
        "key", "label", "ours", "median", "low", "high", "sample", "confidence", "verdict",
        "finding_id",
    }
