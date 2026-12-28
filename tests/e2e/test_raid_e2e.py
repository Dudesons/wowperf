# ABOUTME: One real raid fight, fetched from the live API, analysed end to end.
# ABOUTME: Excluded from the default suite because it needs a network and spends API quota.

"""Measured 2026-09-14 against report cW38jmwdnZfbHVL4, a fresh cache directory each time,
using `WclRunRepository.load_encounter` as this module's two tests call it.

- The kill (a boss with zero deaths): 14.21 points -- under the 20-point guess in
  the `raid-foundation` plan, pull request #1.
- The wipe (a boss with 21 deaths across the raid): 34.21 points -- over that guess.

The gap is not noise: `WclRunRepository.load_encounter` fetches one `HEALING_QUERY` per
healing window, and a healing window is opened per death (see the comment above that loop
in `src/wowperf/adapters/wcl/repository.py`). The kill's `Deaths` query returned zero rows,
so no healing window ever opened and no `Healing` line appears in the command's own
breakdown. The wipe's did open 21, one per healing query, and each cost a full point. A
cold raid load's cost therefore scales with how many players died in the fight, not with a
fixed per-fight overhead -- so "under 20" is not a safe claim for a chaotic wipe, only for a
clean kill. Both numbers came from `uv run wowperf raid <code> --fight <id> --cache-dir
<fresh>`, read from the command's own "Rate limit: ... points spent" line.

Mechanics engaged (the default, no `--no-compare`), measured the same way: 16.22 points for the
kill, 39.22 for the wipe. Both add one `EncounterKillRankings` call (1.01 points) plus one
`AbilityTakenTable` call per report actually weighed -- our own report always, plus one per
reference kill whose size matched. The kill's own leaderboard page carried no row at our size 20
(its 50 rows ran 10 to 25, none of them 20), so only our own report's table was fetched: 14.21 +
1.01 + 1.00 = 16.22, exactly. The wipe's page offered two rows at size 20, so three tables were
fetched (39.22, against a naive 34.21 + 1.01 + 3.00 = 38.22; the two 34.21-shaped runs were
measured minutes apart against a cost the API does not document per query, so a one-point gap
between them is not chased further here).

Below the aggregate floor of three comparable members, a two-reference sample like the wipe's
still produces a finding -- stated as one reference, not an aggregate, per `too_few` in
`src/wowperf/domain/comparison/mechanics.py` -- while the kill's zero-reference sample produces
none. Both are real, current outcomes of `select_reference_kills`' size filter meeting this
report's own leaderboard, not a defect: see `.claude/skills/wcl-api/SKILL.md`, "`fightRankings`
echoes no `difficulty` per row" (2026-09-14), for why the filter matches size alone.
"""

import json
import os
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any, NamedTuple, cast

import pytest
from typer.testing import CliRunner

from wowperf.adapters.cache.disk import DiskCache
from wowperf.adapters.config.toml import (
    load_aura_groups,
    load_consumables,
    load_defensives,
    load_externals,
    load_raid_cooldowns_given_back,
    load_roles,
    load_throughput_cooldowns,
)
from wowperf.adapters.wcl.encounter_rankings import WclEncounterRankingRepository
from wowperf.adapters.wcl.pace import GRIDS_DIFFER_REASON, NO_BOSS_SERIES
from wowperf.adapters.wcl.repository import WclRunRepository
from wowperf.cli import (
    REFERENCE_CACHE_SECONDS,
    REFERENCE_CACHE_SUBDIR,
    _ability_taken,
    _mechanics_sample,
    _parse_samples,
    _resolve_requested,
    app,
    build_repository,
)
from wowperf.domain.analysis.encounter_service import analyse_encounter
from wowperf.domain.analysis.roster import display_names
from wowperf.domain.analysis.severity import SEVERITY_BY_FAMILY, UNKNOWN_SEVERITY, family_of
from wowperf.domain.analysis.spikes import SPIKES_ID, answers_for
from wowperf.domain.comparison.mechanics import AbilityTakenRow, MechanicsSample
from wowperf.domain.comparison.parse_axis import ParseSubject
from wowperf.domain.encounter import LoadedEncounter
from wowperf.domain.findings import Confidence, Finding
from wowperf.urls import parse_report_url

KILL = os.environ.get("WOWPERF_E2E_RAID_KILL", "")
WIPE = os.environ.get("WOWPERF_E2E_RAID_WIPE", "")

# Findings a boss fight cannot support. Slice 1 emits all four; if one reaches a
# raid report, an analyser is reading an aggregate that has no such thing and
# answering zero rather than abstaining.
KEYSTONE_SHAPED = ("time.", "trash.", "compare.route", "compare.downtime")


def in_family(finding_id: str, family: str) -> bool:
    """Whether one id belongs to `family`, slug and all.

    `encounter_service._for_raider` re-mints every `compare.*` id as
    `<family>.<slug>`, one per raider, so on a raid page the bare id never
    occurs. Its own docstring says every consumer matches by prefix; these
    tests did not, and asserted ids that cannot exist from the commit that
    introduced the slug until 2026-09-19, unnoticed because the gate runs the
    offline suite only and no file recorded which report to run these against.
    """
    return finding_id == family or finding_id.startswith(f"{family}.")


def has_family(ids: Sequence[str], family: str) -> bool:
    """Whether any finding on the page belongs to `family`."""
    return any(in_family(one, family) for one in ids)


def assert_mechanics_output_is_well_formed(
    findings: Sequence[Finding],
    mechanics_sample: MechanicsSample,
    our_abilities: Sequence[AbilityTakenRow],
) -> None:
    """What the mechanics comparison must be true of, whatever it found.

    A raid in line with its references legitimately produces no finding at
    all -- `test_an_ability_in_line_with_the_sample_states_nothing` pins that
    offline -- so a loaded sample cannot be asked to yield one. What it can be
    asked for is that both sides of the comparison actually arrived and that
    everything it did emit is well formed.

    The other direction is still absolute: with no reference loaded there is
    nothing to compare against, so a `mechanics.ability.*` finding would be the
    comparison inventing a reference side.
    """
    mechanics = [f for f in findings if f.id.startswith("mechanics.ability")]
    if not mechanics_sample.members:
        assert not mechanics, "no reference sample loaded, but a mechanics finding exists"
        return

    assert our_abilities, "a reference sample loaded but our own ability table did not"
    assert len({f.id for f in mechanics}) == len(mechanics), "duplicate mechanics ids"
    for finding in mechanics:
        assert finding.confidence is Confidence.DERIVED, finding.id
        assert finding.ability_id is not None, finding.id
        assert finding.ability_name, finding.id
        assert finding.ability_name in finding.title, finding.title
        assert finding.evidence, finding.id
        assert finding.seconds_lost is None, "a landing rate is not priced in seconds"


def assert_the_wipe_analysis_fired(
    loaded: LoadedEncounter,
    mechanics_sample: MechanicsSample,
    findings: Sequence[Finding],
) -> None:
    """The three families the wipe analysis added, against a real wiped attempt.

    Offline every one of these reads a fixture that decided its own phases, its
    own deaths and its own reference sample. This is the only place all three
    arrive from the API at once, and the only place the ability-id join behind
    a phase label meets the two API surfaces it spans: a `viewBy: Ability`
    table carrying no timestamps, and a damage-taken stream carrying no landing
    counts. Nothing offline can tell whether those two number their abilities
    the same way.
    """
    encounter = loaded.encounter
    ids = [finding.id for finding in findings]

    # Both sides have to have arrived, so this is stated both ways: with no
    # deaths carrying a killing ability, or no reference sample, a lethal
    # finding would be the comparison inventing a side it never drew.
    attributable = [death for death in loaded.deaths if death.killing_blow_id]
    lethal = [one for one in ids if one.startswith("mechanics.lethal.")]
    if attributable and mechanics_sample.members:
        assert lethal, "a wipe with deaths and a reference sample named no lethal ability"
    else:
        assert not lethal, "a lethal finding with no deaths to read or no sample to compare"
    for finding in findings:
        if finding.id.startswith("mechanics.lethal."):
            assert finding.ability_id, f"{finding.id} names no ability id at all"

    # Phase names come from the API and never from a table of ours, so every
    # phase a finding names has to be one this encounter supplied. Transitions
    # tile the fight -- measured across 104 fights, every first transition sat
    # at its fight's start -- so an encounter with phases and damage events
    # places them, and a silent phase family means the gate broke.
    named = {phase.name for phase in encounter.phases}
    phase_findings = [f for f in findings if f.id.startswith("mechanics.phase.")]
    if encounter.phases and encounter.phase_transitions and loaded.damage_taken:
        assert phase_findings, "an encounter carrying named phases reported none of them"
    else:
        assert not phase_findings, "a phase finding on an encounter that names no phases"
    for finding in phase_findings:
        assert any(name in finding.title for name in named), finding.title

    # The label a whole-fight comparison picks up from our own event stream.
    for finding in findings:
        for fact in finding.facts:
            if fact.label == "Mostly in":
                assert fact.value in named, f"{finding.id} named a phase this fight has not"

    # The verdict. Its two preconditions are asserted first, so an attempt the
    # API reports no boss health for, or one nothing comparable was drawn for,
    # fails by name rather than looking like a verdict that went missing.
    assert encounter.boss_percentage is not None, (
        "the report gives this attempt no boss health, so no verdict could be reached"
    )
    assert mechanics_sample.members, "no reference kills drawn, so the verdict has no duration"
    verdicts = [f for f in findings if f.id == "wipe.cause"]
    assert verdicts, (
        "a real wipe reached no verdict. Design 8.3's fourth outcome is to withhold on "
        "conflicting signals, so read this attempt's own alive count, boss health and "
        "duration before relaxing this"
    )
    assert verdicts[0].confidence is Confidence.INFERRED
    assert len(verdicts[0].evidence) == 4, "the verdict states its reasoning, not its conclusion"


def assert_the_raids_own_cooldowns_answer(findings: Sequence[Finding]) -> None:
    """The canonical wipe's heavy moments are answered by more than the healers' own cooldowns.

    Their ids and their holders come from `data/externals.toml`, so a wrong one shows here as
    an answer that went missing.
    """
    [moments] = [finding for finding in findings if finding.id == SPIKES_ID]
    answered = [line for line in moments.evidence if "answered by" in line]
    for name in ("Anti-Magic Zone", "Aura Mastery", "Darkness", "Rallying Cry"):
        assert any(f"{name} (" in line for line in answered), f"no moment answered by {name}"


def draw_parse_subjects(
    repository: WclRunRepository,
    rankings: WclEncounterRankingRepository,
    transient: DiskCache,
    loaded: LoadedEncounter,
) -> tuple[ParseSubject, ...]:
    """What `raid` hands `analyse_encounter` for the external frame, for the report owner.

    Rebuilt here rather than mocked, for the reason the mechanics sample above
    gives: a defaulted-away comparison is exactly the shape these tests exist to
    catch.
    """
    encounter = loaded.encounter
    names = display_names(encounter.players)
    _subject, to_compare = _resolve_requested(
        encounter.players, encounter.owner_name, [], False, names
    )
    subjects, _records = _parse_samples(
        rankings,
        repository,
        WclRunRepository(repository.client, transient),
        loaded,
        to_compare,
        names,
        load_aura_groups(),
    )
    return subjects


def assert_no_aura_band_overhangs_the_fight(loaded: LoadedEncounter, subject: ParseSubject) -> None:
    """The one thing `seconds_up_over_the_fight` trusts and has never measured on a raid.

    That rule divides the seconds an aura's own bands cover by the fight's
    duration, and nothing clips the numerator: a band running past the fight it
    was queried for would render an uptime above 100%. Measured across 22 cached
    Mythic+ tables and 49,514 bands, none was outside its fight, and
    `.claude/skills/wcl-api/SKILL.md` records that the measurement covered no
    raid table at all. This is the raid half, taken live against the one
    endpoint that could contradict it.
    """
    if subject.our_auras is None:
        pytest.fail("no aura table fetched, so the band check below asserts nothing")
    fight = (loaded.encounter.start_ms, loaded.encounter.end_ms)
    overhanging = [
        (aura.ability_id, band.start_ms, band.end_ms)
        for aura in subject.our_auras.on_self
        for band in aura.bands
        if band.start_ms < fight[0] or band.end_ms > fight[1]
    ]
    assert overhanging == [], (
        f"a raid aura band falls outside fight {fight}, so an uptime fraction can exceed "
        f"100%: {overhanging[:5]}"
    )


@pytest.mark.e2e
def test_a_real_boss_kill_is_measured_against_the_world(tmp_path: Path) -> None:
    """The external frame, end to end, against a real leaderboard.

    Every assertion below names something only a fetched reference side can
    produce, and the sample's own presence is asserted first: an empty sample
    fails here rather than quietly reducing this test to "the command did not
    crash", which is the shape plan 2's kill test degraded into.
    """
    if not KILL:
        pytest.fail(
            "Set WOWPERF_E2E_RAID_KILL to a public report URL naming a boss kill "
            "(include the #fight=N fragment) to run this"
        )

    code, fight = parse_report_url(KILL)
    repository = build_repository(tmp_path)
    loaded = repository.load_encounter(code, fight)
    assert loaded.standing is not None, "a kill returned no rankings row of its own"

    transient = DiskCache(
        tmp_path / REFERENCE_CACHE_SUBDIR, max_age_seconds=REFERENCE_CACHE_SECONDS
    )
    rankings = WclEncounterRankingRepository(repository.client, transient)
    [subject] = draw_parse_subjects(repository, rankings, transient, loaded)

    assert subject.board, "the all-damage leaderboard offered no row for this specialisation"
    assert subject.boss_board, "the boss-damage leaderboard offered no row"
    assert subject.sample.members, "no reference kill loaded, so nothing was compared"
    assert subject.our_targets, "our own damage-by-target table never arrived"
    assert any(subject.their_targets), "no reference's damage-by-target table arrived"
    assert_no_aura_band_overhangs_the_fight(loaded, subject)

    findings = analyse_encounter(
        loaded,
        load_defensives(),
        load_consumables(),
        parse_subjects=(subject,),
        given_back_seconds=load_raid_cooldowns_given_back(),
    )
    ids = [finding.id for finding in findings]

    assert has_family(ids, "compare.damage.total")
    assert has_family(ids, "compare.damage.targets")
    assert has_family(ids, "compare.rank")
    assert not has_family(ids, "compare.parse.unavailable"), "the frame was withheld from a kill"

    external = [f for f in findings if f.id.startswith("compare.")]
    for finding in external:
        assert isinstance(finding.confidence, Confidence), finding.id
        assert finding.seconds_lost is None, "an external comparison is not priced in seconds"
        assert subject.display_name in finding.title, finding.title

    # F9, live: both sides of the damage comparison are per-second rates, and a
    # raid boss total runs to hundreds of millions. A nine-digit figure here
    # means a total reached a sentence that says "per second".
    [damage] = [f for f in findings if in_family(f.id, "compare.damage.total")]
    for fact in damage.facts:
        for number in fact.value.replace(",", " ").split():
            digits = number.split(".")[0]
            if digits.isdigit():
                assert len(digits) < 9, f"a total reached a per-second sentence: {fact.value}"


@pytest.mark.e2e
def test_a_real_wipe_withholds_the_external_frame_and_pays_for_none_of_it(
    tmp_path: Path,
) -> None:
    """Design 13's first risk, live: a reader must not read absence as a clean result.

    And the saving beside it: every family of this axis reads a rankings row
    this attempt does not have, so no leaderboard, no reference report and no
    per-target table is bought.
    """
    if not WIPE:
        pytest.fail(
            "Set WOWPERF_E2E_RAID_WIPE to a public report URL naming a wiped attempt "
            "(include the #fight=N fragment) to run this"
        )

    code, fight = parse_report_url(WIPE)
    repository = build_repository(tmp_path)
    loaded = repository.load_encounter(code, fight)
    assert loaded.standing is None, "a wipe carried a rankings row after all"

    transient = DiskCache(
        tmp_path / REFERENCE_CACHE_SUBDIR, max_age_seconds=REFERENCE_CACHE_SECONDS
    )
    rankings = WclEncounterRankingRepository(repository.client, transient)
    before = repository.rate_limit().points_spent_this_hour
    [subject] = draw_parse_subjects(repository, rankings, transient, loaded)
    after = repository.rate_limit().points_spent_this_hour

    assert not subject.board and not subject.sample.members and not subject.our_targets
    # Two quota reads and nothing between them. Their own cost is billed to the
    # read that follows, so the gap is what the frame spent: zero.
    assert after - before <= 2.0, f"a withheld frame still spent {after - before:.2f} points"

    findings = analyse_encounter(
        loaded,
        load_defensives(),
        load_consumables(),
        parse_subjects=(subject,),
        given_back_seconds=load_raid_cooldowns_given_back(),
    )
    ids = [finding.id for finding in findings]

    withheld = [f for f in findings if in_family(f.id, "compare.parse.unavailable")]
    assert withheld, "the wipe withheld the external frame without saying why"
    # The withheld notice is the only `compare.*` family a wipe may carry: any
    # other means a measure read a rankings row this attempt does not have.
    assert [one for one in ids if one.startswith("compare.")] == [f.id for f in withheld]
    for notice in withheld:
        assert "did not kill" in notice.detail
    assert findings != withheld, "the internal frame went with the external one"


@pytest.mark.e2e
def test_a_real_boss_kill_produces_ranked_findings(tmp_path: Path) -> None:
    if not KILL:
        pytest.fail(
            "Set WOWPERF_E2E_RAID_KILL to a public report URL naming a boss kill "
            "(include the #fight=N fragment) to run this"
        )

    code, fight = parse_report_url(KILL)
    repository = build_repository(tmp_path)
    loaded = repository.load_encounter(code, fight)

    # Rebuilds what `raid` passes to `analyse_encounter`: the reference sample
    # and our own report's ability-taken table, fetched the same way the
    # command does, so this test actually exercises the mechanics comparison
    # instead of defaulting it away.
    transient = DiskCache(
        tmp_path / REFERENCE_CACHE_SUBDIR, max_age_seconds=REFERENCE_CACHE_SECONDS
    )
    rankings = WclEncounterRankingRepository(repository.client, transient)
    mechanics_sample, _reference_records = _mechanics_sample(
        rankings, repository.client, transient, loaded.encounter
    )
    our_abilities, _ = _ability_taken(
        repository.client, repository.cache, loaded.encounter.report_code, loaded.encounter.fight_id
    )

    findings = analyse_encounter(
        loaded,
        load_defensives(),
        load_consumables(),
        mechanics=mechanics_sample,
        our_abilities=our_abilities,
        given_back_seconds=load_raid_cooldowns_given_back(),
    )

    assert loaded.encounter.kill is True
    assert loaded.encounter.duration_seconds > 0
    assert findings, "a real boss kill should produce at least one finding"
    assert all(isinstance(finding.confidence, Confidence) for finding in findings)
    assert len({finding.id for finding in findings}) == len(findings)

    leaked = [f.id for f in findings if f.id.startswith(KEYSTONE_SHAPED)]
    assert leaked == [], f"Mythic+ findings reached a raid report: {leaked}"

    severities = [SEVERITY_BY_FAMILY.get(family_of(f.id), UNKNOWN_SEVERITY) for f in findings]
    assert severities == sorted(severities), "findings are not ranked by severity first"

    assert_mechanics_output_is_well_formed(findings, mechanics_sample, our_abilities)

    # The verdict withholds on a kill, whatever else it reads: there is no
    # failure to explain. Asserted here because the wipe test asserts the
    # opposite, and one of the two without the other would pass on an analyser
    # that answered the same thing every time.
    assert "wipe.cause" not in {finding.id for finding in findings}

    # The streams the analysers depend on must have actually arrived, or every
    # assertion above holds over an empty list and proves nothing.
    assert loaded.casts, "no casts fetched"
    assert loaded.damage_taken, "no damage taken fetched"


@pytest.mark.e2e
def test_a_real_wipe_is_analysed_rather_than_refused(tmp_path: Path) -> None:
    if not WIPE:
        pytest.fail(
            "Set WOWPERF_E2E_RAID_WIPE to a public report URL naming a wiped attempt "
            "(include the #fight=N fragment) to run this"
        )

    code, fight = parse_report_url(WIPE)
    repository = build_repository(tmp_path)
    loaded = repository.load_encounter(code, fight)

    # See the matching comment in the kill test above: this rebuilds what
    # `raid` passes to `analyse_encounter` for the mechanics comparison.
    transient = DiskCache(
        tmp_path / REFERENCE_CACHE_SUBDIR, max_age_seconds=REFERENCE_CACHE_SECONDS
    )
    rankings = WclEncounterRankingRepository(repository.client, transient)
    mechanics_sample, _reference_records = _mechanics_sample(
        rankings, repository.client, transient, loaded.encounter
    )
    our_abilities, _ = _ability_taken(
        repository.client, repository.cache, loaded.encounter.report_code, loaded.encounter.fight_id
    )

    findings = analyse_encounter(
        loaded,
        load_defensives(),
        load_consumables(),
        mechanics=mechanics_sample,
        our_abilities=our_abilities,
        given_back_seconds=load_raid_cooldowns_given_back(),
        answers=answers_for(
            loaded.encounter.players, load_throughput_cooldowns(), load_externals(), load_roles()
        ),
    )

    assert loaded.encounter.kill is False
    assert loaded.encounter.outcome.startswith("wiped")
    assert findings, "an empty list is exactly the silent failure this slice guards against"
    assert all(isinstance(finding.confidence, Confidence) for finding in findings)
    assert loaded.casts, "no casts fetched for the wipe"

    leaked = [f.id for f in findings if f.id.startswith(KEYSTONE_SHAPED)]
    assert leaked == [], f"Mythic+ findings reached a raid report: {leaked}"

    severities = [SEVERITY_BY_FAMILY.get(family_of(f.id), UNKNOWN_SEVERITY) for f in findings]
    assert severities == sorted(severities), "findings are not ranked by severity first"

    # The canonical wipe logs 21 deaths, far past the call.
    lost = [f for f in findings if f.id == "wipe.lost"]
    assert len(lost) == 1, "the canonical wipe was not called lost"
    assert lost[0].confidence is Confidence.DERIVED, "wipe.lost was not badged derived"
    assert "raid.dirty_kill" not in {f.id for f in findings}, "a wipe was labelled a dirty kill"

    assert_mechanics_output_is_well_formed(findings, mechanics_sample, our_abilities)
    assert_the_wipe_analysis_fired(loaded, mechanics_sample, findings)
    assert_the_raids_own_cooldowns_answer(findings)


@pytest.mark.e2e
def test_a_real_raid_roster_renders_one_page_with_no_collisions(tmp_path: Path) -> None:
    """`--all-players` end to end: the real command, the real API, twenty people.

    Driven as the command rather than reassembled from its parts. Who is
    compared is decided in `raid` and nowhere else -- the flag, the roster it
    sweeps up, the slug stamped on every finding it mints and the cards the
    page then fills -- so a reassembly here would exercise the reassembly.

    This is the run that would have caught what one live run at twenty raiders
    measured before this plan: 266 findings over 79 distinct ids, 206 of them
    sharing one.

    Costs real quota. Against a warm cache it costs almost nothing, which is
    how it should usually be run.
    """
    if not KILL:
        pytest.fail(
            "Set WOWPERF_E2E_RAID_KILL to a public report URL naming a boss kill "
            "(include the #fight=N fragment) to run this"
        )

    out = tmp_path / "out"
    result = CliRunner().invoke(
        app,
        [
            "raid", KILL,
            "--all-players",
            "--cache-dir", str(tmp_path / "cache"),
            "--out", str(out),
        ],
    )
    # Both halves of the diagnosis: a refusal the command wrote itself goes to
    # stderr, and an exception it never expected is held on the result instead.
    # This run costs real quota, so a failure has to say which it was.
    assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"

    # Windows gives the process a cp1252 stdout, and `-s` sends this straight to
    # it rather than through pytest's own capture. The breakdown names an
    # operation and a point cost, never a player, so it is the one thing this
    # test may print unconditionally once the command has actually succeeded.
    print(result.stderr.encode("ascii", "backslashreplace").decode("ascii"))

    [written] = out.glob("*.findings.json")
    payload = cast(dict[str, Any], json.loads(written.read_text(encoding="utf-8")))
    [page] = out.glob("*.html")
    html = page.read_text(encoding="utf-8")

    # Every finding id is minted once. A collision is a real player's slug two
    # raiders collided under, and this file must never print one -- so a
    # failure here reports a count and the families that collided, the slug
    # segment stripped off each, rather than the raw ids. `has_duplicate_ids`
    # is asserted rather than `duplicate_ids` itself so the id set never
    # reaches pytest's own assertion introspection, which would print it
    # regardless of the message. This is the defect a fixture roster of three
    # sanctioned names can never reproduce.
    ids = [finding["id"] for finding in payload["findings"]]
    assert ids, "the run produced no findings at all"
    duplicate_ids = {value for value in ids if ids.count(value) > 1}
    duplicate_id_families = sorted({value.rsplit(".", 1)[0] for value in duplicate_ids})
    has_duplicate_ids = bool(duplicate_ids)
    assert not has_duplicate_ids, (
        f"{len(duplicate_ids)} duplicate finding id(s) across families {duplicate_id_families}"
    )

    # The same claim about the page, which mints an element id per card, per
    # sub-tab and per row. A duplicate is invalid HTML and sends the page's
    # own pointers to whichever of the two the browser happens to pick. Same
    # care as above: a player card's id is `player-<slug>` outright, so that
    # shape is named by its constant prefix alone rather than split on a dot
    # that is never there.
    element_ids = re.findall(r'\sid="([^"]+)"', html)
    assert element_ids, "a page with no element ids would pass this vacuously"
    duplicate_element_ids = {value for value in element_ids if element_ids.count(value) > 1}
    duplicate_element_id_families = sorted({
        "player" if value.startswith("player-") else value.rsplit(".", 1)[0]
        for value in duplicate_element_ids
    })
    has_duplicate_element_ids = bool(duplicate_element_ids)
    assert not has_duplicate_element_ids, (
        f"{len(duplicate_element_ids)} duplicate element id(s) across families "
        f"{duplicate_element_id_families}"
    )

    # `raid`'s own `comparison.players` is the roster's display names, not
    # slugs -- unlike `analyze`'s, which the offline suite pins as slugs -- so
    # the page's own cards are this test's only source of a slug. Under
    # `--all-players` the whole roster is swept into the comparison, so the
    # name list's length is the roster size, and doubles as an independent
    # count to weigh the page's cards against: a card silently dropped, or an
    # extra one minted, would show up here even though neither collides an id.
    card_slugs = set(re.findall(r'data-tab-panel="players" id="player-([^"]+)"', html))
    roster_size = len(payload["comparison"]["players"])
    assert card_slugs, "a page with no player cards would pass this vacuously"
    assert len(card_slugs) == roster_size, (
        f"{len(card_slugs)} player card(s) rendered for a roster of {roster_size}"
    )

    # Every compared slug appears as some finding's `player_slug` -- the
    # routing `raid` promises in its own docstring: a raider swept up by
    # `--all-players` is compared once, under the one slug `slugs_by_actor`
    # mints for them, and every family of the comparison stamps it onto
    # whatever it emits about them. A slug with a card but no finding naming
    # it would mean the comparison built their card and then lost them.
    finding_player_slugs = {
        finding["player_slug"] for finding in payload["findings"] if finding.get("player_slug")
    }
    uncompared = card_slugs - finding_player_slugs
    assert uncompared == set(), f"{len(uncompared)} card(s) with no finding naming their slug"


PLAYER_PACE_LEADS = ("Behind the kills' ", "On the kills' ", "Ahead of the kills' ")


def assert_player_pace_is_well_formed(findings: Sequence[dict[str, Any]]) -> None:
    """What every per-player pace finding and notice must be true of, whatever it found.

    Every check is reduced to a bool, and every message names a shape and a
    count: these ids carry a real player's slug and these titles a real
    player's result, and pytest prints a failing assertion's operands
    whatever the message says.
    """
    notice_prefix = "compare.pace.player.unavailable."
    notices = [f for f in findings if f["id"].startswith(notice_prefix)]
    readings = [
        f
        for f in findings
        if f["id"].startswith("compare.pace.player.") and not f["id"].startswith(notice_prefix)
    ]
    has_any = bool(notices or readings)
    assert has_any, "no compare.pace.player. finding or notice of either kind on a wipe"

    badly_badged = sum(f["confidence"] != "derived" for f in readings)
    assert badly_badged == 0, f"{badly_badged} per-player pace finding(s) not badged derived"
    badly_led = sum(not cast(str, f["title"]).startswith(PLAYER_PACE_LEADS) for f in readings)
    assert badly_led == 0, f"{badly_led} per-player pace title(s) open with no recognised state"
    shares = [re.search(r"(\d+)% of their median", cast(str, f["title"])) for f in readings]
    unshared = sum(match is None for match in shares)
    assert unshared == 0, f"{unshared} per-player pace title(s) carry no share"
    out_of_range = sum(not 0 <= int(m.group(1)) <= 400 for m in shares if m is not None)
    assert out_of_range == 0, f"{out_of_range} per-player share(s) outside 0 to 400"

    badly_badged_notices = sum(f["confidence"] != "measured" for f in notices)
    assert badly_badged_notices == 0, (
        f"{badly_badged_notices} per-player pace notice(s) not badged measured"
    )


@pytest.mark.e2e
def test_a_real_wipe_is_compared_against_the_kills_pace(tmp_path: Path) -> None:
    """The wipe damage pace comparison, driven as the command against the live API.

    Every check below is reduced to a bool before the assertion, and every
    message names a shape rather than quoting a title or an evidence line:
    the reference records this findings file carries point at other players'
    reports, and pytest prints a failing assertion's operands regardless of
    what the message says.
    """
    if not WIPE:
        pytest.fail(
            "Set WOWPERF_E2E_RAID_WIPE to a public report URL naming a wiped attempt "
            "(include the #fight=N fragment) to run this"
        )

    out = tmp_path / "out"
    result = CliRunner().invoke(
        app,
        [
            "raid", WIPE,
            "--all-players",
            "--cache-dir", str(tmp_path / "cache"),
            "--out", str(out),
        ],
    )
    assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"

    stderr_ascii = result.stderr.encode("ascii", "backslashreplace").decode("ascii")
    print(stderr_ascii)

    spent_match = re.search(r"Rate limit: ([\d.]+) points spent", stderr_ascii)
    assert spent_match is not None, "no rate-limit line in the command's own output"
    spent = float(spent_match.group(1))

    [written] = out.glob("*.findings.json")
    payload = cast(dict[str, Any], json.loads(written.read_text(encoding="utf-8")))
    findings = payload["findings"]

    pace_findings = [f for f in findings if f["id"] == "compare.pace.boss"]
    assert len(pace_findings) == 1, "compare.pace.boss did not appear exactly once"
    pace = pace_findings[0]
    assert pace["confidence"] == "derived", "compare.pace.boss was not badged derived"

    title = cast(str, pace["title"])
    starts_as_expected = title.startswith(("Behind ", "On ", "Ahead of "))
    assert starts_as_expected, "the pace finding's title did not open with a recognised state"

    share_match = re.search(r"(\d+)% of", title)
    assert share_match is not None, "the pace finding's title carried no percentage"
    share = int(share_match.group(1))
    share_in_range = 1 <= share <= 300
    assert share_in_range, "the pace finding's share fell outside the range this test expects"

    evidence = cast(list[str], pace["evidence"])
    behind_lines = [line for line in evidence if line.startswith("Behind from ")]
    compared_through_matches = (
        re.search(r"Compared through(?: the wipe at| )\s*(\d+:\d{2})", line) for line in evidence
    )
    compared_through_match = next((m for m in compared_through_matches if m), None)
    if behind_lines:
        behind_match = re.search(r"Behind from (\d+:\d{2}) to (\d+:\d{2})", behind_lines[0])
        assert behind_match is not None, "a 'Behind from' line did not match the expected shape"
        a_clock, b_clock = behind_match.group(1), behind_match.group(2)

        def _as_seconds(clock: str) -> int:
            minutes, seconds = clock.split(":")
            return int(minutes) * 60 + int(seconds)

        a_before_or_at_b = _as_seconds(a_clock) <= _as_seconds(b_clock)
        assert a_before_or_at_b, "the behind stretch's start came after its own end"

        assert compared_through_match is not None, "no 'Compared through' line to check b against"
        b_matches_compared_through = b_clock == compared_through_match.group(1)
        assert b_matches_compared_through, (
            "the behind stretch's end did not match the 'Compared through' clock"
        )

    projection_findings = [f for f in findings if f["id"] == "compare.pace.projection"]
    if projection_findings:
        [projection] = projection_findings
        assert projection["confidence"] == "inferred", (
            "compare.pace.projection was not badged inferred"
        )

    references = payload["comparison"]["references"]
    pace_references = [r for r in references if r["axis"] == "pace"]
    reference_records_are_well_formed = all(
        bool(r["loaded"]) or bool(r["reason"]) for r in pace_references
    )
    assert reference_records_are_well_formed, (
        "a pace reference record was neither loaded nor carried a reason"
    )

    assert_player_pace_is_well_formed(findings)

    # Asserted last, so a run over the bound still checks everything above
    # before failing: a second live run costs as much again.
    # Measured 2026-09-28 against report cW38jmwdnZfbHVL4 fight 30, a fresh
    # cache directory, comparison on, `--all-players`: 83.00 points of 3600
    # (89.01 for the one-player run earlier the same day, whose composition
    # was not recorded, so the gap between the two is not explained here). Each
    # player's pace reads the per-player series of the boss-only graphs the
    # raid-wide pace already fetches, and the reference rosters come in the
    # same `ReferenceFight` lookup at 2.00 a call, so twenty players cost no
    # more requests than one. No reference kill's deaths were read: one
    # `Deaths` call, our own. The bound leaves headroom over that figure
    # without hiding a real regression.
    assert spent <= 120.0, "the run spent more than the bound this test allows"


COUNCIL_WIPE = "https://www.warcraftlogs.com/reports/6jHcTvtB4XAMGZag#fight=8"
"""A wipe at a council: two boss-flagged enemies, neither named after the fight.

Fight 8 of `cW38jmwdnZfbHVL4` is the same council at Heroic, but its board offered no
reference kill at our size of 20 on 2026-10-01, so its pace withheld before any graph was
summed. A Mythic board holds only 20-player kills, so this Mythic wipe is the one that
reaches the summing. Its twenty players are real people too: assert on shapes only.
"""


class LiveRaid(NamedTuple):
    """One live `wowperf raid` run: what it spent, its findings file, and its own stderr."""

    spent: float
    payload: dict[str, Any]
    stderr: str


def invoke_raid_live(tmp_path: Path, url: str) -> LiveRaid:
    """`wowperf raid <url>` against the live API with a fresh cache.

    The command's own output is printed as ASCII so the run's cost reaches the
    log; nothing a finding says is echoed.
    """
    out = tmp_path / "out"
    result = CliRunner().invoke(
        app, ["raid", url, "--cache-dir", str(tmp_path / "cache"), "--out", str(out)]
    )
    assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"
    stderr_ascii = result.stderr.encode("ascii", "backslashreplace").decode("ascii")
    print(stderr_ascii)
    spent_match = re.search(r"Rate limit: ([\d.]+) points spent", stderr_ascii)
    assert spent_match is not None, "no rate-limit line in the command's own output"
    [written] = out.glob("*.findings.json")
    payload = cast(dict[str, Any], json.loads(written.read_text(encoding="utf-8")))
    return LiveRaid(float(spent_match.group(1)), payload, stderr_ascii)


def run_raid_live(tmp_path: Path, url: str) -> tuple[float, list[dict[str, Any]]]:
    """`invoke_raid_live`, cut to the points spent and the findings."""
    live = invoke_raid_live(tmp_path, url)
    return live.spent, cast(list[dict[str, Any]], live.payload["findings"])


def operation_calls(stderr: str, operation: str) -> int:
    """How many calls the command's cost breakdown names for one operation.

    The breakdown's row reads `  BossDamageGraph   12 calls   12.00 points`.
    """
    match = re.search(
        rf"^\s+{re.escape(operation)}\s+(\d+) calls?\s", stderr, flags=re.MULTILINE
    )
    assert match is not None, f"the cost breakdown names no {operation} row"
    return int(match.group(1))


@pytest.mark.e2e
def test_a_real_kill_is_read_against_the_kills_time_and_pace(tmp_path: Path) -> None:
    """A kill's time and damage pace against the reference kills, on a boss with framed adds.

    The canonical kill's fight lists three boss-flagged enemies -- the boss and
    two adds carrying a boss frame -- so its pace is only drawn if the boss is
    told apart by being named after the fight.

    Measured 2026-10-01 with a fresh cache, one player, comparison on: 101.12
    points of 3600, of which the kill's pace added `NpcActors` 1, `ReferenceFight`
    4 for 8.00 and `BossDamageGraph` 5 for 5.00. The time came from 4 reference
    kills. The bound leaves headroom over that figure without hiding a real
    regression.
    """
    if not KILL:
        pytest.fail(
            "Set WOWPERF_E2E_RAID_KILL to a public report URL naming a boss kill "
            "(include the #fight=N fragment) to run this"
        )
    spent, findings = run_raid_live(tmp_path, KILL)
    ids = [f["id"] for f in findings]

    kill_times = [f for f in findings if f["id"] == "compare.kill.time"]
    assert len(kill_times) == 1, "compare.kill.time did not appear exactly once on a kill"
    assert kill_times[0]["confidence"] == "measured", "compare.kill.time was not badged measured"
    reads_a_clock = re.search(r"took \d+:\d{2} against ", cast(str, kill_times[0]["title"]))
    assert reads_a_clock is not None, "the kill-time title did not set two clocks side by side"

    paces = [f for f in findings if f["id"] == "compare.pace.boss"]
    assert len(paces) == 1, "compare.pace.boss did not appear exactly once on a kill"
    assert paces[0]["confidence"] == "derived", "compare.pace.boss was not badged derived"
    one_boss = not any(line.startswith("Summed over") for line in paces[0]["evidence"])
    assert one_boss, "the kill's pace summed its framed adds with the boss named after the fight"
    no_projection = "compare.pace.projection" not in ids
    assert no_projection, "a kill was projected, though it already dealt the boss its health"
    no_player_pace = not any(one.startswith("compare.pace.player.") for one in ids)
    assert no_player_pace, "a kill carried a per-player pace reading, which stays a wipe's"

    # The canonical kill has no deaths: neither side of the wipe call applies.
    assert "wipe.lost" not in ids, "a kill was called lost"
    assert "raid.dirty_kill" not in ids, "a deathless kill was labelled dirty"

    assert spent <= 140.0, "the run spent more than the bound this test allows"


@pytest.mark.e2e
def test_a_real_council_wipe_sums_its_bosses_damage_pace(tmp_path: Path) -> None:
    """A council's damage pace, each boss's graph read and summed, on both sides.

    Measured 2026-10-01 with a fresh cache, one player, comparison on: 90.06
    points of 3600; `BossDamageGraph` 12 calls -- two of our own and two for
    each of 5 reference kills -- for 12.00, and `ReferenceFight` 5 for 10.00.

    The pace finding names how many bosses it summed, which is what was chosen,
    not what was read, so the graph count is what proves the summing: two graphs
    for our own fight and two for every reference whose graphs were fetched,
    where a single boss would cost one each. A reference whose graphs were fetched is
    one that loaded, or one dropped for what its graphs held.
    """
    live = invoke_raid_live(tmp_path, COUNCIL_WIPE)
    spent = live.spent
    findings = cast(list[dict[str, Any]], live.payload["findings"])
    ids = [f["id"] for f in findings]

    assert "compare.pace.boss" in ids, "the council's pace was not compared"
    withheld = "compare.pace.unavailable" in ids
    assert not withheld, "the council's pace was withheld"
    [pace] = [f for f in findings if f["id"] == "compare.pace.boss"]
    against = [line for line in pace["evidence"] if re.match(r"Against \d+ reference kills", line)]
    assert against, "the council's pace stood on fewer than three reference kills"
    summed = "Summed over 2 boss-flagged enemies of this fight" in pace["evidence"]
    assert summed, "the council's pace did not say it summed two bosses"

    pace_references = [
        one for one in live.payload["comparison"]["references"] if one["axis"] == "pace"
    ]
    graphed = [
        one
        for one in pace_references
        if one["loaded"] or one["reason"] in (GRIDS_DIFFER_REASON, NO_BOSS_SERIES)
    ]
    graphs = operation_calls(live.stderr, "BossDamageGraph")
    assert graphs == 2 * (len(graphed) + 1), (
        "the boss graphs fetched were not two per fight, ours and every graphed reference's"
    )

    assert spent <= 130.0, "the run spent more than the bound this test allows"
