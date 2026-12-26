# ABOUTME: A run's figures: each named value a note may quote, ours beside the sample's median.
# ABOUTME: Pure: built from what the analysis already holds, every value written out as text.

from collections.abc import Callable, Iterator, Sequence

from pydantic import Field

from wowperf.domain.base import Frozen
from wowperf.domain.comparison.measures import AbilityRate, AuraUptime, PlayerMeasures, Verdict
from wowperf.domain.comparison.statistics import observed_range
from wowperf.domain.comparison.tempo import TempoMeasures
from wowperf.domain.findings import Confidence, Finding
from wowperf.domain.model import LoadedRun
from wowperf.domain.report.frame import finding_about, format_seconds
from wowperf.domain.report.model import Strip
from wowperf.domain.report.strip import strip_of


class Figure(Frozen):
    """One named value of a run, written out.

    `key` names the same thing in every run: it holds an ability's id, never a rank or a
    player's slug. `ours` is always there. `median`, `low` and `high` are the sample's, and
    `sample` how many references they were drawn from; all are missing together where the run
    was not compared, or where the sample is withheld. `verdict` is the branch the comparison
    took, where it takes one, and `finding_id` the finding that states this figure, where one
    does.

    `strip` is where the page draws ours against the sample's range, on a figure that has a
    sample. It is the page's alone: a dump of the figure leaves it out, so the findings file
    holds the values and no coordinate.
    """

    key: str
    label: str
    ours: str
    median: str | None = None
    low: str | None = None
    high: str | None = None
    sample: int = 0
    confidence: Confidence
    verdict: Verdict | None = None
    finding_id: str | None = None
    strip: Strip | None = Field(default=None, exclude=True)


COSTS = (
    ("compare.duration", "Time behind the fast runs' median"),
    ("deaths.total", "Play lost to deaths"),
    ("time.residual", "Time spent outside pulls"),
    ("compare.downtime", "Time between packs beyond the fast runs' median"),
    ("trash.overage", "Time spent on trash beyond the count required"),
)
"""The findings whose seconds are a figure, each with its label. Their ids hold no rank and no
name, so `cost.<id>` names the same thing in another run. A death, a gap or a pack has seconds
of its own under an id that holds its rank or a player's name: those stay in their findings."""


def run_figures(
    loaded: LoadedRun,
    tempo: TempoMeasures | None,
    findings: Sequence[Finding],
    measures: PlayerMeasures | None,
    slug: str,
) -> tuple[Figure, ...]:
    """Every figure of one run, the key's first, then what the findings cost, then the
    subject's casts, buffs and debuffs.

    `tempo` is None where the run was not compared or its sample is below the floor, and
    `measures` where the subject was not compared; `slug` is the subject's, by which their
    findings are told from a teammate's. No two figures share a key: each family has its own
    prefix, and each table holds one row to an ability.
    """
    figures = [*_key_figures(loaded, tempo, findings), *_cost_figures(findings)]
    if measures is not None:
        figures += _rate_figures("boss", measures.boss, findings, slug)
        figures += _rate_figures("trash", measures.trash, findings, slug)
        figures += [
            _uptime_figure("buff", row.uptime, "compare.uptime.self.", findings, slug)
            for row in measures.auras
        ]
        figures += [
            _uptime_figure("debuff", row.uptime, "compare.uptime.debuff.", findings, slug)
            for row in measures.debuffs.rows
            if not row.shared_with
        ]
    return tuple(figures)


_MEASURED = {
    "boss": "casts a minute on bosses",
    "trash": "casts a minute on trash",
    "buff": "uptime",
    "debuff": "uptime on enemies",
}
"""What each family of a player's figures measures, as a figure's label says it."""


def measure_key(family: str, ability_id: int) -> str:
    """The key of one ability's figure in one family: `boss` or `trash` for its casts, `buff`
    or `debuff` for its uptime. The same in every run, and on a page that reads several."""
    prefix = f"cast.{family}" if family in ("boss", "trash") else family
    return f"{prefix}.{ability_id}"


def measure_label(family: str, name: str) -> str:
    """The label of one ability's figure in one family: its name, then what is measured."""
    return f"{name}, {_MEASURED[family]}"


def _clock(seconds: float) -> str:
    written = format_seconds(seconds)
    assert written is not None  # only None is written as None
    return written


def _count(value: float) -> str:
    return f"{value:.0f}"


def _share(value: float) -> str:
    return f"{value:.0%}"


def _rate(value: float) -> str:
    return f"{value:.1f}"


def _compared(
    key: str,
    label: str,
    ours: float,
    median: float,
    spread: tuple[float, float],
    sample: int,
    show: Callable[[float], str],
    finding_id: str | None,
    verdict: Verdict | None = None,
) -> Figure:
    """A figure beside its sample: every comparison is derived, whatever ours alone is.

    The strip is placed from the sample's two ends, which is all a range is drawn from."""
    return Figure(
        key=key, label=label, ours=show(ours), median=show(median),
        low=show(spread[0]), high=show(spread[1]), sample=sample,
        confidence=Confidence.DERIVED, verdict=verdict, finding_id=finding_id,
        strip=strip_of(ours, median, spread),
    )


def _stated(findings: Sequence[Finding], finding_id: str) -> str | None:
    return finding_id if any(finding.id == finding_id for finding in findings) else None


def _key_figures(
    loaded: LoadedRun, tempo: TempoMeasures | None, findings: Sequence[Finding]
) -> Iterator[Figure]:
    """The key's time and deaths, always; beside the fast runs where there is a sample, with
    the time between packs and the share of casts kicked, which only a sample measures.

    Below the sample's floor the tempo findings compare with one reference: the two figures
    then name their finding and have no median, since one run is no sample."""
    time, deaths = loaded.run.keystone_time_seconds, len(loaded.deaths)
    if tempo is None or tempo.their_time is None or tempo.their_time_range is None:
        yield Figure(
            key="key.time", label="Key time", ours=_clock(time), confidence=Confidence.MEASURED,
            finding_id=_stated(findings, "compare.duration"),
        )
    else:
        yield _compared(
            "key.time", "Key time", time, tempo.their_time, tempo.their_time_range,
            tempo.time_members, _clock, _stated(findings, "compare.duration"),
        )
    if tempo is None:
        yield Figure(
            key="key.deaths", label="Deaths", ours=str(deaths), confidence=Confidence.MEASURED,
            finding_id=_stated(findings, "compare.deaths"),
        )
        return
    yield _compared(
        "key.deaths", "Deaths", deaths, tempo.their_deaths, tempo.their_deaths_range,
        tempo.members, _count, _stated(findings, "compare.deaths"),
    )
    yield _compared(
        "key.downtime", "Time between packs", tempo.our_downtime, tempo.their_downtime,
        tempo.their_downtime_range, tempo.members, _clock, _stated(findings, "compare.downtime"),
    )
    if tempo.our_kick_share is not None:
        yield _compared(
            "key.kicks", "Share of enemy casts kicked", tempo.our_kick_share,
            tempo.their_kick_share, tempo.their_kick_range, tempo.members, _share,
            _stated(findings, "compare.interrupts"),
        )


def _cost_figures(findings: Sequence[Finding]) -> Iterator[Figure]:
    by_id = {finding.id: finding for finding in findings}
    for finding_id, label in COSTS:
        finding = by_id.get(finding_id)
        if finding is not None and finding.seconds_lost is not None:
            yield Figure(
                key=f"cost.{finding_id}", label=label, ours=_clock(finding.seconds_lost),
                confidence=finding.confidence, finding_id=finding_id,
            )


def _stated_about(
    findings: Sequence[Finding], prefix: str, ability_id: int, slug: str, apart: str = ""
) -> str | None:
    """The id of the subject's finding about one ability in the family `prefix` names, where
    there is one; `apart` is a family inside it that is not meant."""
    finding = finding_about(findings, prefix, ability_id, slug, apart)
    return None if finding is None else finding.id


def _rate_figures(
    stretch: str, rates: Sequence[AbilityRate], findings: Sequence[Finding], slug: str
) -> list[Figure]:
    trash = "compare.spells.trash."
    prefix, apart = (trash, "") if stretch == "trash" else ("compare.spells.", trash)
    return [
        _compared(
            measure_key(stretch, rate.ability_id), measure_label(stretch, rate.name),
            rate.ours, rate.their_median, observed_range(rate.their_rates),
            len(rate.their_rates), _rate,
            _stated_about(findings, prefix, rate.ability_id, slug, apart), rate.verdict,
        )
        for rate in rates
    ]


def _uptime_figure(
    family: str, uptime: AuraUptime, prefix: str, findings: Sequence[Finding], slug: str
) -> Figure:
    return _compared(
        measure_key(family, uptime.ability_id), measure_label(family, uptime.name), uptime.ours,
        uptime.their_median, observed_range(uptime.their_fractions),
        len(uptime.their_fractions), _share,
        _stated_about(findings, prefix, uptime.ability_id, slug), uptime.verdict,
    )
