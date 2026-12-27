# Progression Analysis — Design

**Status:** Approved 2026-09-16. Slice 3 of four. This design covers **one piece** of slice 3 —
a night of attempts on one boss, read as a series. The other two pieces slice 3 owns, the
single-wipe diagnosis and the causal narrative, are named in §3.2 and are not built here.

**Spec lineage.** `docs/plans/2026-09-03-mplus-postmortem-design.md` is the master design and
remains the authority on architecture. `docs/plans/2026-09-13-raid-analysis-design.md` is slice
2, complete and merged; its §3.2 draws the line this design stands on the other side of. Where
this document and slice 2 overlap, this one governs the progression command and slice 2 governs
the single-fight command.

---

## 1. Purpose

A guild pulls a boss fifteen times in a night and wants to know one thing: **are we getting
anywhere.** The tool answers with three claims, in descending order of how well the log
supports them — where the attempts sit, what repeats across them, and what was different about
the best one.

It refuses a fourth claim it is often asked for: a trend line. §2.3 records why.

---

## 2. Verified context

Every figure here was measured on 2026-09-16 against the live API. Nothing in this section is
projected, and the two projections this document does make are labelled as such in §7.3.

### 2.1 The phase vocabulary exists, and we encode none of it

Introspected 2026-09-16. `ReportFight` carries 43 fields, among them `lastPhase`,
`lastPhaseAsAbsoluteIndex`, `lastPhaseIsIntermission`, `phaseTransitions`, `bossPercentage` and
`wipeCalledTime`. `Report.phases` returns `[EncounterPhases]`, where `EncounterPhases` is
exactly `{encounterID, separatesWipes, phases}` and `PhaseMetadata` is exactly
`{id, name, isIntermission}`. `PhaseTransition` is exactly `{id, startTime}`.

**This dissolves the tension §3.3 of the raid design created.** That section forbids "no
per-encounter rules, no phase table, no mechanic list", and a phase-aware report appears to
need one. It does not: the API names the phases and we read the names. We encode nothing, and
a boss the API says nothing about draws no phase claim at all.

`.claude/skills/wcl-api/SKILL.md` carries the full field list and the dated introspection.

### 2.2 `separatesWipes` is the API's own opinion, and it varies

Measured across one report's six phase entries: True for two encounters, False for a third.
Warcraft Logs is stating whether phase is a meaningful way to group attempts on that encounter.
**Every phase claim in this design is gated on it.** Where it is False, the report carries depth
and duration and says nothing about phases.

`phaseTransitions` is not a ladder. One encounter's transitions ran `1 -> 2 -> 1 -> 2 -> 1`, and
another ran `1 -> 2 -> 1 -> 3 -> 1`. On such an encounter neither the last phase nor the deepest
one means progress, which is the same fact `separatesWipes` reports from the other side.

### 2.3 Progression is not monotonic, and this is the finding that shapes the design

Measured on a real eight-attempt night, no kill. **`fightPercentage`** — encounter progress
remaining, not boss health — at each attempt's end, in the order they were pulled:

| Attempt | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `fightPercentage` | 64.81 | 85.80 | **16.49** | 85.40 | 87.65 | 53.30 | 55.65 | 100 |
| Duration (s) | 215.7 | 105.9 | **480.0** | 110.0 | 88.0 | 278.8 | 227.0 | 15.8 |

**Corrected 2026-09-16.** This table was headed "boss health remaining" until the `progression`
command read the same night from the live API. The figures are and always were `fightPercentage`.
The deepest attempt's `bossPercentage` is **23.15**, not the 16.49 above, and the two scales
diverge by 3 to 8 points on six of the eight attempts. They agree on *which* attempt was deepest,
so nothing this table is used to argue changes — but §2.4's rule that every printed percentage
names which one it is binds this design's own prose too.

The deepest attempt was **third of eight**. Five pulls followed it without coming close, two
recovered partway, and the night ended on a 15.8-second reset.

**A raid that pushes deep and then does not repeat it is the normal shape of progression, not a
decline.** A regression line fitted to this data would report a trend, and the trend would be an
artefact. The tool therefore states where attempts cluster and what the best one reached, and
never extrapolates a slope. §5.1 carries the finding that says so out loud.

### 2.4 `fightPercentage` counts down

A kill reads `0` or `0.01`; an attempt that ended immediately reads `100`. It is health
remaining, not progress made. `Encounter.fight_percentage` already documents this correctly and
this design keeps that meaning.

`bossPercentage` is a different figure and the two diverge sharply: one attempt read
`fightPercentage` 51.12 against `bossPercentage` 3.76. **Every printed percentage names which
one it is.** Where they disagree by more than a stated margin the report shows both, because a
raid that pushed the boss to 3.76% on an encounter still reading 51.12% overall has learned
something the single figure hides.

### 2.5 The log does not attribute a death to a player

Measured against a fight known in advance to contain a player-caused death, reported by a raider
who was there. Across all 15 deaths, `killerID` was a friendly player **zero** times; where it
is set it names an enemy actor, and it is `None` on 7 of the 15. The killing blow on the death in
question is credited to the boss.

The causal chain — one raider passes a mechanic to another, the damage that follows is credited
to the encounter — is **reconstructed, never read**. §9.1 carries this as the design's first
risk, with the measurement that must precede any attempt to build it.

### 2.6 Damage events name their source, and the ingest already keeps it

Every one of 2009 damage-taken rows on one wipe carried `sourceID`. **357 rows (17.8%) came from
a friendly player, across 6 distinct abilities.**

**Corrected 2026-09-16.** This section was headed "our ingest discards it" and said
`DamageTakenEvent` keeps the victim and drops the source. That is wrong, and was wrong on the day
it was written: `source_id: int | None` has been a field on `DamageTakenEvent` and populated by
`build_damage_taken` since `fd90170` on 2026-09-11, five days earlier. `sourceInstance` and
`sourceMarker` are the source fields the ingest really drops, and nothing here wants them. The
same false claim reached `.claude/skills/wcl-api/SKILL.md` and is corrected there too.

**So the damage half of §4.4 is already built, and no plan should re-add the field.** What is
genuinely missing is a *reader*: no analyser asks whether a hit's source was a friendly player.

Self-damage (`sourceID == targetID`) is class mechanics and is excluded wherever this design
counts player-sourced damage.

---

## 3. Scope

### 3.1 In scope

**Every attempt on one boss, at one difficulty, from one report**, read against each other.
Three layers of claim, three fetch depths (§4.1).

A kill stays in the series. Two wipes and a kill is the shape worth showing, and one encounter
in the probed report had exactly it.

### 3.2 What this takes from slice 3's other pieces, and what they keep

The raid design gives slice 3 five things: why an attempt ended, which phase it ended in, what
the raid was doing when it collapsed, progression across a night's attempts, and any claim about
causation between players.

**This design builds the fourth**, and takes the second only as a counted fact (`lastPhase`,
gated on `separatesWipes`) because the API hands it over for the price of a field.

**The single-wipe diagnosis keeps** the anatomy of one attempt: why it ended, what the raid was
doing in its last seconds, the reconstruction of the collapse. Layer 2 of this design counts what
repeats across attempts and stops. Where Layer 2 wants to explain a single attempt, it links to
`wowperf raid --fight N`, which already renders it in seven tabs.

**The causal narrative keeps** any statement that one raider's action caused another's death.
This design measures co-occurrence, badges it `inferred`, and uses no causal verb (§5.2, §9.1).

### 3.3 Out of scope

- **Encoding any boss.** No per-encounter rules, no phase table, no mechanic list. Phase names
  come from the API or the claim is not made.
- **Naming a mechanic as missed.** The raid design's §6.8 line holds here unchanged.
- **Any external reference.** The series compares attempts to each other. Drawing a parse sample
  per attempt is the one shape that would make this command expensive (§7.3).
- **Several bosses at once.** One command invocation reads one boss.
- **Several reports at once.** §9.6 records what this costs.
- **Healer throughput.** Slice 4.
- **Mythic+.** Nothing in `analyze` or `raid` changes behaviour.

---

## 4. Domain model

### 4.1 Three layers, three fetch depths

The structure of the command falls out of what each claim needs.

| Layer | Claim | Needs | Cost |
| --- | --- | --- | --- |
| 1 | Where attempts sit | Fight metadata | One `Fights` query, whole night |
| 2 | What repeats | Deaths, damage taken, debuffs per attempt | N attempts |
| 3 | What the best attempt did differently | One attempt's internal frame | 1 |

Layer 1 is effectively free: every figure in §2.3's table arrived in a single query. `Progression`
is therefore cheap to build, and `LoadedProgression` deepens only the attempts a layer asks for.

### 4.2 The aggregates

`Progression` (`src/wowperf/domain/progression.py`) holds `report_code`, `encounter_id`,
`boss_name`, `difficulty`, `size`, `phases: tuple[Phase, ...]`, `separates_wipes: bool`, and
`attempts: tuple[Encounter, ...]` ordered by start time.

`LoadedProgression` holds `progression: Progression` and
`loaded: tuple[LoadedEncounter, ...]` — the subset deepened, not necessarily all of them.

`Phase` is `{id: int, name: str, is_intermission: bool}`, read from `Report.phases` and matched
on `encounter_id`. A boss the API lists no phases for gets an empty tuple, and every phase claim
goes silent. Two of the eight bosses in the probed report were such bosses, so this path is
exercised by real data rather than defended against in the abstract.

**`Encounter` is reused unchanged in meaning and gains four optional fields**: `boss_percentage`,
`last_phase`, `last_phase_is_intermission`, and `phase_transitions: tuple[PhaseTransition, ...]`.
Each is `None` or empty where the report is silent, which is the discipline `fight_percentage`
already follows.

`LoadedEncounter` gains nothing. What Layer 2 needs from the debuff stream is a new field on a
new event type (§4.4), not a change to the existing aggregate's meaning.

### 4.3 Which attempts are in the series

Same `encounter_id`; **same difficulty**, never mixed, because a Heroic pull is not evidence
about a Mythic one and slice 2 already refuses that comparison; above the duration floor; ordered
by start time.

**The duration floor is measured, not chosen.** Three attempts in the probed report ran 15.8s,
17.1s and 25.4s at or near 100% remaining — resets and instant disasters, not pulls a night's
shape should be read from. `MIN_PACK_SECONDS` in the keystone path was measured against 98 cached
pulls before its value was set, and this floor gets the same treatment: the plan measures a
population of real attempts and records the reading with its date before the constant exists.

An attempt below the floor is counted and reported (`progression.attempts.discarded`), never
silently dropped.

### 4.4 The player-sourced damage seam

`DamageTakenEvent` **already carries** `source_id: int | None` (§2.6's correction). Where it is a
friendly player and not the victim, the hit is player-sourced. Nothing is added to that event
type; what is missing is a reader, and the roster that says which actor ids are friendly players
is already on `Encounter.players`.

The debuff stream is new to this project. `PlayerDebuffEvent` carries
`{source_id, target_id, ability_id, ability_name, kind, timestamp_ms}` where `kind` is the event
type the API reports (`applydebuff`, `refreshdebuff`, `applydebuffstack`, `removedebuff`). It is
fetched only for attempts Layer 2 deepens, and only §9.1's measurement decides whether anything
is built on it.

---

## 5. Analysers

All progression findings cost no seconds, so they are ranked by the severity table slice 2 built
rather than by `seconds_lost`. §6 covers the vocabulary that table gains.

### 5.1 Layer 1 — where attempts sit

- **`progression.best`** — which attempt went deepest, what it reached, how long it lasted.
  `measured`.
- **`progression.cluster`** — the median depth across qualifying attempts and the observed range,
  never a mean. `measured`. This is the project's house style for every sample it reports.
- **`progression.movement`** — whether the later attempts sat deeper than the earlier ones.
  `derived`, because splitting a night into halves is a modelling choice that could be wrong,
  and the finding says so in its own words.
- **`progression.attempts.discarded`** — how many fell below the floor and why, so a reader can
  see what was excluded.

**`progression.movement` must be able to say nothing.** "No movement we can distinguish" is a
first-class result, and a tool that manufactures a slope rather than reaching it is worse than
one that stays quiet. Below a stated minimum of qualifying attempts the finding is withheld
entirely, in the same words the keystone comparison uses when its sample falls below three.

**What §2.3's night actually reports, computed rather than assumed.** Its seven qualifying
attempts split into half-medians of 64.81 and 55.65, so the later half sat **9.16 points
deeper** and the finding says so.

**Corrected 2026-09-16: that worked example is on the `fightPercentage` scale, and the shipped
command does not read this night on that scale.** Every qualifying attempt here carries a
`bossPercentage`, so `Progression.uses_boss_health` selects boss health, and the figures the
command printed on 2026-09-16 are half-medians of **59.2 and 54.1 on boss health — a gap of
5.1 points**, against the 9.16 derived here. The arithmetic above is still the arithmetic; only
the column it runs on changed. Any later plan quoting 9.16 as "what the tool says" is quoting the
wrong scale.

**That 5.1 clears the 5.0-point threshold by a tenth of a point**, and the threshold is the one
constant in the shipped command with no measurement behind it. Raise it to 5.2 and this night
reports "no movement we can distinguish" instead. Any plan that builds on
`progression.movement` measures how far a static night's half-medians drift by chance before it
relies on the current value.

That is not a contradiction of §2.3: the deepest attempt is
still the third of eight, and the raid never came close to it again. Stating a gap between two
halves and extrapolating a slope are different claims, and only the second is forbidden. A
reader told "later attempts sat deeper by nine points" and "the best attempt was your third"
has both facts and can hold them at once, which a trend line would not allow.

### 5.2 Layer 2 — what repeats

- **`progression.repeat.phase`** — how many attempts ended in the same phase. Gated on
  `separates_wipes`; silent where the API says phases do not separate wipes.
- **`progression.repeat.ability`** — an ability present in the run-up to the end of several
  attempts, stated as presence and a count. **Never as a mechanic failed.**
- **`progression.repeat.first_death`** — which role or specialisation died first, counted across
  attempts. A count, not an accusation.
- **`progression.collapse`** — seconds from the first death to the wipe. A slow bleed and a sudden
  detonation are different problems wanting different fixes, and the single figure that separates
  them is cheap.
- ~~**`progression.player_sourced.<ability>`** — damage taken from a friendly player, counted per
  ability across attempts.~~ **Cut 2026-09-16 by the measurement §9.1 required.** See below.

**The discriminator is the night itself, never boss knowledge.** An ability whose player-sourced
damage appears in the attempts that ended early and not in the deepest attempt is a real
within-night difference and may be named. An ability that appears in every attempt including the
best one is the encounter working as designed — a soak, a link, a controlled detonation — and the
tool stays quiet. The best attempt is the control, so no per-encounter rule is required.

**That rule was run against real data on 2026-09-16 and named nothing, because there was nothing
to name.** The measurement is recorded in `.claude/skills/wcl-api/SKILL.md`; what it found:

- Across 19 boss fights and 8 encounters, 139,891 damage rows, **89.9% of all friendly-sourced
  damage is self-damage**, which this design excludes by its own rule. What remains — one player
  hitting another — is **1.66% of all damage rows**.
- **95.7% of that remainder falls on two fights of one encounter**, and every ability in it is an
  ordinary class ability from the class that owns it. The shape is a raid damaging a raid member
  the encounter turned hostile. Naming those would report a rogue's Rupture as a finding.
- On this design's own fixture night the whole population is **34 hits of `Blessing of Sacrifice`
  on the deepest attempt**, a Paladin cooldown that redirects damage *away* from an ally — and the
  source the log records for it is the protected player, not the Paladin.
- §2.6's "357 rows (17.8%)" is the friendly-sourced figure *before* self-damage is split out. The
  share replicates; the conclusion does not survive the split.

So the finding is cut under §9.1's own rule rather than shipped behind a hedge. **`source_id`
keeps its place in Layer 2 by exclusion**: it is how `progression.repeat.ability` avoids reporting
a teammate's bleed as something that repeatedly ends attempts.

**The confound is declared, not corrected**, in the house style of every comparison this project
ships: on some encounters player-sourced damage is correct play, and a raid soaking properly will
show a great deal of it. That confound is now measured rather than anticipated, and it is large
enough to have taken the finding with it.

### 5.3 Layer 3 — what the best attempt did differently

The deepest attempt's internal frame against the cluster's: deaths that did not happen before the
phase that usually ends the night, damage that did not arrive, a role still alive that usually is
not. Internal comparison only.

This layer names differences and does not explain them. Where a reader wants the anatomy, the
finding carries the `wowperf raid --fight N` invocation that renders it.

**"A role still alive that usually is not" was built as `progression.best.survived`, measured
2026-09-16 against a real night, and cut the same day. The reading is negative, and the reason is
structural rather than circumstantial.** On report `cW38jmwdnZfbHVL4`, encounter 3492, Heroic, 20
players, 7 qualifying attempts: the 20 players resolved to **19 distinct specialisation labels**,
of which **18 died on the deepest attempt**, leaving a candidate set of **one** before any filter
ran. Every attempt that night logged **19 to 21 roster deaths**, so the finding's own "died in more
than half the other attempts" test rejected nothing — the single candidate scored 5 of 6 — and the
finding's output was decided entirely by who happened not to die once, while its title claimed a
comparison it never performed.

What this rules out is the rule as written, on the nights this command exists for. A raid wiping
at 16% remaining loses nearly everyone on nearly every attempt, so the candidate set is small **by
construction** on a progression night; the comparison has almost nothing to discriminate precisely
where it would be read. A cap on how many specialisations may be named cannot reach this: it
guards the opposite end of the funnel, and was tried and found inert here.

What would reopen it: **a night whose deepest attempt leaves a real minority dead** — enough
survivors that the candidate set is a choice rather than an accident, and enough variation in who
dies across attempts that "usually died" excludes somebody. A relative gate, reading a candidate's
death rate against the roster's rather than against one half, is the shape such a finding would
need; it is not written here because it would again be a rule written rather than measured, which
is what this reading exists to stop. The population behind this is **one report, one night, one
boss** — it says the rule does not work on the night we have, not that no night could support it.

`progression.best.deaths` — "deaths that did not happen" — is unaffected and ships. It is
`measured`, it survived the same live run, and correcting its title there ("lost 21 players" on a
20-player raid, where the figure counts deaths and a battle rez makes one player die twice) is
what that run was for.

---

## 6. Ranking

Slice 2's severity ranker is reused and its table gains the `progression.*` families, guarded by
the test that enumerates every family the progression path can emit — the same guard the raid
path already carries.

**No `severity` field is added to `Finding`.** A required one touches every slice-1 analyser; an
optional one defaults quietly, which is this repository's documented failure mode. The raid design
settled this and nothing here reopens it.

---

## 7. The API surface

### 7.1 What is fetched

One query for the night: `Report.phases` and `fights` with `id, encounterID, name, difficulty,
size, kill, fightPercentage, bossPercentage, lastPhase, lastPhaseAsAbsoluteIndex,
lastPhaseIsIntermission, phaseTransitions { id startTime }, startTime, endTime, friendlyPlayers`.

Per attempt deepened: `events(dataType: Deaths)`, `events(dataType: DamageTaken)` keeping
`sourceID`, and `events(dataType: Debuffs)`. `EventDataType` offers fourteen values (introspected
2026-09-16 and recorded in the skill file); these are the three that earn their place.

### 7.2 One field this design refuses to use

**`wipeCalledTime` was `null` on all nineteen fights of the probed report.** It exists in the
schema and carries nothing in this data. Recorded here so that nobody rediscovers it and builds
the half-feature the skill file's opening warning describes.

### 7.3 Cost

**Measured 2026-09-16:** the whole day's investigation — four schema introspections, two fully
paginated event streams on a 20-player fight, and a report-wide fight listing — spent **14.04
points of 3600**.

**Projected, and labelled as a projection:** one `Fights` query for the night, then roughly 3 to
4 points per attempt deepened, putting an eight-attempt night near **40 to 60 points**. Against
slice 2's **measured** 877.74 for a cold `--all-players` raid, the progression command is an
order of magnitude cheaper, because it draws no external sample at all.

**The projection must not be stated as a measurement anywhere.** The raid design projected ~730
for a shape that measured 877.74, and recorded both; this design inherits that discipline.

---

## 8. The report

One page, five tabs — **Summary, Attempts, Repeats, Best attempt, Provenance** — built as slice
2's is: a frozen view model, a pure builder under `src/wowperf/domain/report/progression_*.py`,
and Jinja templates that loop and decide nothing.

**The Attempts tab is the spine and the reason to render a page at all.** One row per attempt in
pull order: depth reached, duration, phase ended in, deaths. A night's shape — the cluster, the
one attempt that went deep, the resets — is a visual fact and a poor paragraph.

**Its geometry is computed by the builder and emitted as SVG.** CLAUDE.md allows exactly one
inline script, which "may show, hide and highlight what is already on the page; it may not fetch,
write text". No charting library, no axes drawn in JavaScript. The keystone route timeline already
works this way.

**Phase colouring is gated on `separates_wipes`**, like every other phase claim.

**The page never redraws one fight's anatomy.** That is `wowperf raid --fight N`'s work and it
already does it. Keeping the two pages from becoming duplicate templates is a CLAUDE.md
prohibition, not a preference.

**The tab mechanism is inherited, and so is its obligation.** `data-tab-for="tab-X"` and
`data-tab-panel="main" id="tab-X"` are two hand-written halves matched only by string equality,
with nothing looping or counting them. The invariant tests that pin the id set are what make this
safe, and the progression page needs its own.

---

## 9. Risks

1. **The log does not attribute deaths to players (§2.5), and the reconstruction may not be
   separable from noise.** The debuff stream carried 610 player-to-another-player applications on
   one fight, and several of the most frequent ability ids resemble ordinary class debuffs rather
   than a passed mechanic. **The plan measures that composition across several fights and several
   encounters before building anything on it.** If a passed mechanic cannot be separated from a
   rogue's bleed without encoding boss knowledge, the feature is cut. It is not fudged, and it is
   not shipped behind a hedge.

   **Measured 2026-09-16 across 19 fights and 8 encounters — 26,328 debuff rows, 1,900 of them
   player-to-player across 67 abilities. It cannot be separated, so it is cut.** 64 of the 67
   abilities are applied by exactly one class and are named class debuffs; of the three
   exceptions two are shared class effects. 97.7% of all applications fall on two fights of one
   encounter. Both discriminators tested — "also arrives from a non-player source" and "applied
   by more than one class" — either produce false positives or isolate a single candidate with no
   way to confirm what it is. `.claude/skills/wcl-api/SKILL.md` carries the full reading.
   **The positive control arrived the same day and makes the cut firmer.** RwlRwlRwlRwl named a
   death of their own caused by another raider passing them `Gloombomb`. Every one of that
   ability's 18 debuff rows and 22 damage rows is sourced to an NPC; not one names a player. **The
   mechanic is not in the player-to-player stream at all**, so the composition measured above
   could never have decided it either way — it was the wrong stream.

   **The carrier is unrecoverable, but the spread is not.** Each detonation applies the debuff to
   exactly three players; the damage that follows hit 12, then 3, then 7. The middle one is the
   same mechanic contained, and it is the control that makes the other two readable. The generic
   rule — a debuff removed from N actors, then damage from the same ability id to M actors within
   about a second, M > N — encodes no encounter and names no carrier. **That is a new finding this
   design does not contain**, and it belongs in a brainstorm rather than smuggled into a plan.
2. **Small n.** Eight attempts is a small sample and a four-against-four split is smaller. State
   the count, and withhold `progression.movement` below a floor, exactly as the keystone
   comparison falls back below three comparable members.
3. **The duration floor is a magic number until it is measured.** §4.3 sets the obligation.
4. **`lastPhase` is a trap on a cycling boss.** Gated by `separates_wipes`, but anyone reading the
   raw field will be misled, which is why §2.2 records the two measured cycles.
5. **The two percentages disagree (§2.4).** Every printed figure names which one it is.
6. **One report is not always one night.** A guild logging two sessions into one report gets both
   in one series, and "did we improve" then spans a sleep. Detectable from gaps between attempt
   start times; the report declares it rather than guessing a session boundary.
7. **Scope pressure from the two pieces slice 3 keeps.** Layer 2 sits one step from the
   single-wipe diagnosis. §3.2 draws the line and the implementation plan quotes it, which is
   what slice 2's plan was told to do with the line drawn against it.

---

## 10. Testing

Unit, integration and end-to-end. No test type is ever "not applicable".

**The rule that decides quality here is the repository's own: no assertion may survive deleting
the arithmetic or the string it claims to check.** Every real defect slice 2 shipped into review
was a test that could not have failed, so the fixtures carry the burden.

- **The fixture's shape is the real shape.** Deepest attempt in the middle, per §2.3. A monotonic
  fixture never exercises the one behaviour this tool must get right.
- **A mutation flipping `fight_percentage`'s direction must fail a test.** It counts down, and
  reversing it inverts the report while leaving every page plausible.
- **Both guard states are present:** a boss with phases and one without, `separates_wipes` True
  and False, at least one sub-floor attempt, at least one kill in the series.
- **The golden page carries a night that varies.** Slice 2's Mythic+ golden held no reference run,
  so comparison wording could be mutated freely and the golden stayed green. The progression
  golden carries several attempts, a discarded one, and a phase-gated section in both states.
- **End-to-end against the real API**, on the eight-attempt night §2.3 measures.
- **No real character name reaches `tests/`.** The sanctioned set only.

---

## 11. Open items

1. ~~**The composition of player-to-player debuff applications** (§9.1).~~ **Settled 2026-09-16:
   it is ordinary class debuffs, and both player-sourced findings are cut** — the debuff-derived
   one and `progression.player_sourced` alike (§5.2, §9.1). Measured across 19 fights and 8
   encounters; the reading is in `.claude/skills/wcl-api/SKILL.md`. Reopening needs a positive
   control fight, which only a person who was there can name.
2. ~~**The duration floor** (§4.3).~~ **Settled 2026-09-16**: `MIN_ATTEMPT_SECONDS = 44.0`,
   measured over 349 cached boss attempts across 37 reports. The docstring in
   `src/wowperf/domain/progression.py` carries the reading, the corridor it sits in, and the one
   attempt it could not classify.
3. **The margin at which `fightPercentage` and `bossPercentage` are reported separately** (§2.4).
   **Partly measured 2026-09-16**: on the one boss read so far, every qualifying attempt carried a
   `bossPercentage`, so the series reads on boss health and the question of showing both never
   arose. The margin is still unmeasured, and so is how often a night has attempts on only one of
   the two scales — which is the case `Progression.uses_boss_health` exists to handle.
4. **Whether a session gap should split a series or merely be declared** (§9.6). The design's
   position is declare; a measurement of real multi-session reports could change it.
   **Measured 2026-09-16, and the reading is negative: no report this project has cached holds
   two sessions.** Across 295 cached responses, 4 distinct reports carry raid fights with both a
   start and an end time, giving 9 series of two or more attempts and 59 within-series gaps
   measured end-of-one to start-of-the-next. Median 143s, p90 701s, **maximum 6281s (1.74h)**;
   across a whole report's consecutive raid fights, 71 gaps with a maximum of 10572s (2.94h). An
   overnight boundary is eight hours or more, and nothing here reaches two. The two largest
   within-series gaps both sit on one encounter of report `xBDdYAjbRFqWKC8n`, whose cached fights
   carry no `difficulty` at all, so they may be a difficulty switch inside one evening rather
   than a break. **So the declaration is cut from plan 3**: a threshold above 2.94h would never
   fire on any data we have, and one below it would call an ordinary break a second night. The
   population is small — 4 reports, three of them this project's own probes — so this says no
   multi-session report is *here* to set a threshold against, not that none exists. One turning
   up reopens the item.
5. **The movement threshold** (§5.1). 5.0 points is chosen, not measured, and the first real night
   cleared it by 0.1. Blocks nothing that already ships; blocks any new claim built on
   `progression.movement`.

Each is a measurement, not a debate. None may be settled by assumption.

---

## 12. How this slice is cut into plans

**Plan 1 — the series and Layer 1.** §4's aggregates, §4.3's measured floor, §7.1's single query,
§5.1's four findings, and the `Encounter` fields of §4.2. Ends at findings JSON. Needs no new
event stream and no report.

**Plan 2 — Layer 2, and the seam of §4.4.** The deaths, damage-taken and debuff streams per
attempt; §5.2's findings; §6's severity vocabulary. **Opens with §9.1's measurement**, and its
first task is to settle open item 1 before any code depends on the answer.

**Plan 3 — Layer 3 and the report.** §5.3 and all of §8.

Plan 1 is the only one that can start today. Plans 2 and 3 each begin with an open item this
design deliberately leaves unmeasured, because measuring them needs the fetch path plan 1 builds.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `progression-layer-2` plan (pull request #11): "What the measurement already settled, before this plan was written"

Design §12 says plan 2 "opens with §9.1's measurement, and its first task is to settle open item 1
before any code depends on the answer". **That measurement has been run and committed** (`70aeb50`)
rather than left as a task, because its outcome decides which tasks exist at all. Its readings are
in `.claude/skills/wcl-api/SKILL.md` under three new dated sections. The three results that bind
this plan:

1. **Both player-sourced findings are cut.** Across 19 boss fights and 8 encounters, the
   player-to-player debuff stream is ordinary class debuffs (64 of 67 abilities are applied by
   exactly one class), and friendly-sourced damage is 89.9% self-damage with 95.7% of the
   remainder confined to one encounter where it is a raid damaging a raid member the encounter
   turned hostile. §9.1 says cut rather than hedge. **So this plan builds no `PlayerDebuffEvent`,
   sends no `Debuffs` query, and emits no `progression.player_sourced` finding.**
2. **`source_id` on `DamageTakenEvent` already exists and is already populated**, since `fd90170`
   on 2026-09-11. Nothing adds it. Task 5 reads it to *exclude* friendly-sourced hits.
3. **`lastPhase` is a `PhaseMetadata.id`** on all 8 encounters measured, so a phase name can be
   looked up by matching it against `Progression.phases[].id`. **`lastPhaseAsAbsoluteIndex` counts
   transitions, not phases**, and reading it as a phase number is wrong on 5 of those 8. One
   encounter reports a `lastPhase` that is not its last transition's id, so **read `lastPhase`,
   never `phase_transitions[-1].id`.**

### The `progression-layer-2` plan (pull request #11): "Rulings made while writing this plan"

Recorded here so a reviewer can reject them rather than discover them.

**R1 — The command always deepens; no new flag.** Measured 2026-09-16: an event stream costs about
1.00 points a fight, so an eight-attempt night reading two streams is around 20 points of 3600.
The design's 40-to-60 projection priced a third stream this plan does not send. *Cost if wrong:* a
user wanting metadata only pays ~20 points instead of ~3.

**R2 — The "run-up to the end" in §5.2 is the collapse window**: from the attempt's first death to
its end. No new constant, and the same window `progression.collapse` already reports. An attempt
with no death has no run-up and contributes nothing to `progression.repeat.ability`. *Cost if
wrong:* on an attempt where everyone died at once the window is near zero and the finding says
little — which is honest, and `progression.collapse` says so in the same breath.

**R3 — `progression.repeat.ability` excludes hits whose `source_id` is a friendly player other
than the victim.** Measured: on one encounter those are entirely teammates' class abilities
landing on a raid member the encounter turned hostile, and naming them would report a rogue's
Rupture as a repeating threat. Self-damage (`source_id == actor_id`) is excluded by the same
clause. *Cost if wrong:* an encounter where a passed mechanic really does the damage goes
unreported — which is exactly the feature §9.1 cut, so this loses nothing that was going to ship.

**R4 — The severity table needs no new key.** `family_of` in `severity.py` splits on the first
dot, so `progression.repeat.phase` and `progression.collapse` are both family `progression`, which
`SEVERITY_BY_FAMILY` already carries at 1. Do not add `progression.repeat` or any sibling.

**R5 — `progression.repeat.first_death` reports a specialisation, never a name.** CLAUDE.md
sanctions class, spec, role and index. `Player` carries `class_name` and `spec` and no role, so
the finding says "Frost Death Knight" and counts.

**R6 — `analyse_progression` changes signature** from `Progression` to `LoadedProgression`. Layer
1's four findings are untouched and read `loaded.progression`. *Cost if wrong:* one call site.

### The `progression-layer-3` plan (pull request #13): "What this plan settled before it was written"

**The opening measurement is open item 4 — whether a session gap should split a series or merely be declared (§9.6).** Plan 2's lesson was that the measurement decides which tasks exist, so it ran first.

**Measured 2026-09-16 over this project's own response cache.** 295 cached responses; 24 of them carry a `fights` list; 4 distinct reports hold raid fights with both a start and an end time. Grouping those into series by `(encounterID, difficulty)` gives 9 series with two or more timed attempts and **59 within-series gaps**, measured end-of-one-attempt to start-of-the-next:

| | n | min | p50 | p90 | max |
| --- | --- | --- | --- | --- | --- |
| Within a series | 59 | 45s | 143s | 701s | **6281s (1.74h)** |
| Between consecutive raid fights of one report | 71 | 45s | 168s | 800s | **10572s (2.94h)** |

**Nothing in this population is a second session.** Two within-series gaps exceed half an hour (1.74h and 1.39h, both on one encounter of one of them, whose cached fights carry no `difficulty` at all — so those two may be a difficulty switch inside one evening rather than a break). Not one gap in either column reaches two hours within a series or three hours across a report. An overnight boundary would be eight hours or more.

**Ruling: the session-gap declaration is cut from this plan.** A threshold above 2.94h would never fire on any data this project has seen; one below it would fire on an ordinary evening's break and call it a second night. That is the same shape as plan 2's player-sourced cut: a feature with no positive control is not shipped behind a hedge. Open item 4 stays open with this dated negative reading, and the population's weakness is part of the reading — 4 reports is small, and three of the four are this project's own probe reports. A genuinely multi-session report turning up reopens it.

**A second ruling, from reading the code rather than measuring it: the page must not use `Encounter.outcome`.** That property returns `f"wiped at {self.fight_percentage:.1f}%"` — a printed percentage that does not name its scale, against the constraint above. It has no production consumer today (`RaidHeader.outcome` is built separately in `raid_frame.py`), so it is dead code with a latent defect rather than a live one. This plan does not fix it, because fixing it would change slice 2's meaning for no reason this plan has; it simply does not reach for it. The Attempts tab computes its own depth column through `remaining_percent` and names the scale once in the column header. **This is recorded as a known gap below.**

### The `progression-layer-3` plan (pull request #13): "Known gaps, recorded rather than hidden"

1. **`Encounter.outcome` still prints a percentage without naming its scale.** It is dead production code today and this page does not reach for it (ruling above). It will bite the first consumer that does.
2. **No phase colouring on the chart.** §8 says the colouring is gated on `separates_wipes`; this plan draws no phase colour at all, and a gate on a thing that does not exist is satisfied. The phase reaches the page as the Attempts table's "Ended in" column, correctly gated. Colouring the bars by ending phase is a later change and must carry the same gate.
3. **No Layer 3 phase finding.** §5.3's "deaths that did not happen before the phase that usually ends the night" joins two claims that `progression.best` and `repeat.phase` already make separately. Left out under YAGNI, recorded so the omission is visible rather than accidental.
4. **The golden page carries one `separates_wipes` state.** A golden file is one page; the other state is covered by a test.
5. **The session-gap declaration is cut**, with the measurement above. The design's open item 4 gains this dated negative reading in this plan's first commit.
6. ~~**`progression.best.survived` has no positive control from real data.** Unlike the floor and the debuff composition, this finding's rule was not measured against a real night before being written — the night is available and Task 9 step 5 is where it meets one. If it names a specialisation on the fixture night that a reader would call noise, cut it there rather than shipping it hedged.~~ **Outcome, Task 9: the positive control failed and the finding is cut.** On the real night the deepest attempt's 20 players resolved to 19 distinct specialisation labels, 18 of which died on it, leaving one candidate before any filter ran; every attempt logged 19 to 21 roster deaths, so "usually died" rejected nothing and the single candidate scored 5 of 6. The output was decided entirely by who happened not to die once. A `MAX_SURVIVORS` gate was tried first and measured inert — it guards the opposite end of the funnel — so the finding, its helpers and its tests were removed. The design's §5.3 gains the dated negative reading and names what would reopen it. `progression.best.deaths` is unaffected and ships.
