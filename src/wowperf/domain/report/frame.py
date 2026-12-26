# ABOUTME: The pieces every other part of the report needs: badges, formatted seconds, run bounds.
# ABOUTME: A section's state is decided here too, from the finding that explains an absence.

from collections.abc import Sequence

from wowperf.domain.comparison.sample import ParseSample, SpeedSample
from wowperf.domain.findings import Confidence, Finding, quantity
from wowperf.domain.model import LoadedRun, Run
from wowperf.domain.report.model import Badge, Header, Section, SectionState

SPEED_UNAVAILABLE_ID = "compare.speed.unavailable"
PARSE_UNAVAILABLE_ID = "compare.parse.unavailable"

# Said when `--no-compare` skipped the comparison entirely, so no finding explains the absence.
NO_COMPARISON_RAN = (
    "No reference was fetched for this analysis, so there is nothing to compare against."
)

# Said when the comparison ran but this player was not among the ones asked for.
# Distinct from NO_COMPARISON_RAN, which says nothing was compared at all, and
# from a withheld section, which says the leaderboard had nothing to offer.
NOT_REQUESTED = (
    "No parse comparison was requested for this player. Name them with --player, "
    "or pass --all-players, to compare them against top parses of their specialisation."
)


def parse_unavailable_id(slug: str) -> str:
    """This player's own `compare.parse.unavailable`."""
    return f"{PARSE_UNAVAILABLE_ID}.{slug}"


def stated_elsewhere(finding: Finding, stated_once: str) -> bool:
    """Whether `finding` is a parse notice whose reason the page already states once.

    A `compare.parse.unavailable` notice whose reason the page states once for
    the whole fight is said there, not per card: neither as a card's withheld
    line nor as one of its rows. A notice whose reason differs is about that
    player and stays on their card. An empty `stated_once` states nothing and
    silences nothing.
    """
    return (
        bool(stated_once)
        and finding.id.startswith(PARSE_UNAVAILABLE_ID)
        and finding.detail == stated_once
    )


def plural(count: int, singular: str) -> str:
    """`singular` unless `count` is not one: the noun alone, for a sentence that does not print
    the count right before it.

    A count and its noun together are `quantity`'s, and this reads the same rule
    from it, so the noun alone and the noun after its count cannot disagree.
    """
    return quantity(count, singular, f"{singular}s").removeprefix(f"{count} ")


def badge_for(confidence: Confidence) -> Badge:
    """A word and a palette token. The word is what a reader without colour sees."""
    return Badge(label=str(confidence), tint=f"badge-{confidence}")


def format_seconds(seconds: float | None) -> str | None:
    """Minutes and seconds, or nothing at all.

    `None` stays `None` rather than becoming "0:00": a finding with no honest
    seconds figure must not read as one that cost no time.

    A negative figure counts back from zero, and the sign is taken off before
    the split rather than left to `//` and `%`. Those two disagree about which
    way to round a negative: `-6 // 60` is -1 and `-6 % 60` is 54, so six
    seconds before an origin printed as "-1:54" -- wrong by nearly two minutes,
    and wrong in the direction that looks like a real reading rather than a
    bug. It also inverted the order across a minute boundary, which is how it
    was found: two damage buckets six seconds apart printed as "-1:50" and
    "-1:57", so the earlier one read as the later.
    """
    if seconds is None:
        return None
    whole = int(round(seconds))
    sign = "-" if whole < 0 else ""
    whole = abs(whole)
    return f"{sign}{whole // 60}:{whole % 60:02d}"


def finding_by_id(findings: Sequence[Finding], finding_id: str) -> Finding | None:
    return next((finding for finding in findings if finding.id == finding_id), None)


def finding_about(
    findings: Sequence[Finding], prefix: str, ability_id: int, slug: str, apart: str = ""
) -> Finding | None:
    """One player's finding about one ability in the family `prefix` names, where there is
    one; `apart` is a family inside it that is not meant.

    `slug` is the player's, by which their finding is told from a teammate's about the
    same ability. A figure and a table's row both ask this, so that the two name one
    finding.
    """
    return next(
        (
            finding
            for finding in findings
            if finding.ability_id == ability_id
            and finding.player_slug == slug
            and finding.id.startswith(prefix)
            and not (apart and finding.id.startswith(apart))
        ),
        None,
    )


def sampled(sample: SpeedSample | ParseSample | None) -> bool:
    """Whether a comparison actually had a reference to run against.

    No sample at all (`--no-compare`) and a sample the leaderboard could not
    fill are the same thing to every section that gates on one.
    """
    return sample is not None and bool(sample.members)


def section_for(findings: Sequence[Finding], unavailable_id: str, present: bool) -> Section:
    """Present, or withheld with the reason the comparison itself gave.

    When no comparison ran at all there is no finding to quote, so the fallback
    states that plainly rather than implying a leaderboard came back empty.
    """
    if present:
        return Section(state=SectionState.PRESENT)
    finding = finding_by_id(findings, unavailable_id)
    return Section(
        state=SectionState.WITHHELD,
        reason=finding.detail if finding else NO_COMPARISON_RAN,
    )


def run_start_ms(run: Run) -> int:
    """The run's own clock origin: the earliest pull's start, or zero with no pulls.

    Shared by `run_seconds` and the timelines so a run's span and the blocks
    drawn across it are measured from the same point and cannot drift apart.
    `Run.window_ms` is where that point is decided, because a loaded fight of
    either kind has to be able to state it without going through this module.
    """
    return run.window_ms[0]


def run_seconds(run: Run) -> float:
    """Wall-clock span from the first pull's start to the last pull's end.

    Not `total_pull_seconds`, which sums pull durations and so omits every
    second spent travelling — the very time this report exists to show.
    """
    if not run.pulls:
        return 0.0
    return (max(p.end_ms for p in run.pulls) - run_start_ms(run)) / 1000


def build_header(loaded: LoadedRun) -> Header:
    run = loaded.run
    verb = "Timed" if run.keystone_bonus >= 1 else "Depleted"
    duration = format_seconds(run.keystone_time_seconds)
    assert duration is not None  # keystone_time_seconds is never None
    return Header(
        dungeon=run.dungeon_name,
        keystone_level=run.keystone_level,
        affixes=(
            run.affix_names
            if run.affix_names
            else tuple(str(affix_id) for affix_id in run.affix_ids)
        ),
        result=f"{verb} in {duration}",
    )
