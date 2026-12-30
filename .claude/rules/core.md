---
paths:
  - "src/wowperf/cli.py"
  - "src/wowperf/domain/**/*"
  - "src/wowperf/adapters/**/*"
  - "tests/domain/**/*"
  - "tests/adapters/**/*"
  - "data/*.toml"
---

# The core, part by part

`CLAUDE.md` holds the core's invariants and its commands. This file holds what each part does.

## The slices

The project is cut into four slices, each with its own design, plan, and implementation
cycle. Slice 1 is the Mythic+ run post-mortem; slices 2 to 4 cover raid analysis, wipe
analysis, and healer analysis. Slices 1 and 2 have shipped. Slice 3 has shipped, and declined
its one causal claim — that one raider's action caused another's death — after measuring it: the
log attributes no death to a player, and no mechanic passed between raiders could be told apart
from class debuffs without encoding boss knowledge (`2026-09-16-progression-analysis-design.md`
§2.5, §9.1). Slice 4 has shipped as planned, in two sub-slices: whether the group answered its
heaviest moments of damage with a healing or group-wide defensive cooldown, and the other
healers' side of each death. Healing throughput and mana stay deliberately undesigned, since
healing done depends on how much damage the group took.

## The network and the cache

Everything that touches the network lives in `src/wowperf/adapters/wcl/`: OAuth client
credentials, the GraphQL client, event pagination, and the ingest that turns a response into
the domain model. Responses are cached to disk in two tiers — the analysed run is kept for
good, leaderboard rows and reference runs expire after a day. The analysed report's fight list is
kept for good only once it was read a week after the report's last event: until then each command
asks for it once, because a group can log its next night into the same report. A list that changed
has the names and actors of the report forgotten, and every answer kept by a fight's id alone where
that fight's window moved (`growing_report.py`); a request that names a fight and not its window
belongs in that file's list. An events page, or a report's
list of fights, actors or abilities, that comes back null is never cached, and one found in the
cache is asked for again (`answers.py`). Every query records what it cost from the API's own
quota reading, so every command that touches the network closes by printing where the run's
points went, dearest operation first.

## The analysers and the data they read

The analysers under `src/wowperf/domain/analysis/` produce the findings: time decomposition,
deaths and what each one cost, missed interrupts, trash efficiency, per-player facts, defensives
off cooldown at a death and defensives pressed far below what their cooldown allowed, healing
consumables, throughput cooldowns spent away from the pulls worth spending them on, the group's
heaviest moments of damage taken and whether a group cooldown answered each, read on a wipe only
up to its fourth roster death, the recap behind each death card, and what the other healers were
doing when each player died. The class data they read — cooldowns, teammates' externals,
self-resurrections, roles, and which aura ids are one cause (`aura_groups.toml`, read by the
buff comparison alone) — is hand-maintained under `data/`. An external marked `on_self` in
`externals.toml`, such as Lay on Hands, is its holder's own too: `load_saving_tools` hands it over
beside the defensives, and a death alone reads it (`Defensives.at_death`), pressed on themself alone
and spent when given to another. `talent` names what gives it: whoever hands in the talents taken, as
the lab does, has one never pressed judged rather than never seen
(`2026-12-30-own-externals-design.md`). `audit-data` lists beside the lab's base what a
specialisation presses on the rhythm of a cooldown and no list holds; most of it belongs on none.

## The comparison

`src/wowperf/domain/comparison/` measures the run against two axes: fast completions of the
same dungeon, and top parses of the analysed player's specialisation. Each axis draws a
sample of five references and reports a median and an observed range, never a mean; below
three comparable members it falls back to a single reference, and the finding says so.
Pulls align by the enemy types they contain, and a comparison is withheld rather than
printed when the reference sits more than one keystone level away, or when fewer than half
the pulls match. The families are the route, the tempo, the cast spells, the talents, the
buff uptime, and the confounds that would make any of the others misleading. Uptime covers
buffs over the whole key clock and debuffs on every enemy of a Mythic+ key, as coverage of
their alive time and reach across them. The enemy-debuff *table* cannot be
scoped to one caster (measured 2026-09-05), but the `Debuffs` event stream names each
application's caster (measured 2026-10-07), and the figure is rebuilt from it. Both are
recorded in the `wcl-api` skill. Raid pulls are not measured
yet; `docs/plans/2026-10-07-enemy-debuff-uptime-design.md` §2 says why.

## The report

The report is a frozen view model and a pure builder under `src/wowperf/domain/report/`,
holding every judgement the page makes, and a Jinja2 adapter under
`src/wowperf/adapters/render/` that loops and decides nothing. The page carries six tabs —
Summary, Route & tempo, Deaths, Interrupts, Players, Provenance. The raid page carries seven —
Summary, Damage, Mechanics, Deaths, Interrupts, Players, Provenance — Route & tempo replaced
by the two axes a boss fight has in its place. The progression page carries five —
Summary, Attempts, Repeats, Best attempt, Provenance — the night's shape rather than any one
attempt's anatomy, which stays `raid --fight N`'s work. Each death is a recap: how it came —
a lethal mechanic, a one-shot, in under a second, in one to three, in over three, or not
judged, by the rules the lab's cards read (`domain/analysis/death_kinds.py`) — a
health curve reconstructed between the player's own readings, which never goes under nothing
and is nothing from the killing blow on, what each ability took, a timeline of what hit them
in which a run of heals is one row, each row a point on the curve that shows it and leads to
it, how they came back, and every defensive, consumable and teammate external placed in one of
seven states at the moment of death — pressed, ready, on cooldown, not judged in place of a
ready whose base cooldown reaches before the log's first second, or never seen all run, with a
consumable whose window reaches that far left off the card instead, and a press on the dying
player's own defensive refined to held or faded by whether that ability's aura was still up
when the killing blow landed. `pressed` is what a press reads as when that
refinement cannot be made, the explicit unknown rather than a guess. A teammate's external has
an eighth, dead, in place of ready, on cooldown or not judged where its holder was dead
(`recap.with_dead_holders`). Below those sits a Healers group, one line per other healer: alive or dead, where their casts in the last
ten seconds were aimed, and where each of their group healing cooldowns stood, by the same rule
the heavy-moment finding reads them. It describes and never judges, and it is on the page only,
not in the findings file.

Two rules sit under those readings, and each is asked in one place. A player is
**dead** from a death until their first cast later than 1.2 seconds after it
(`cooldown_reading.dead_at`): a resurrection row dates the spell, not the player standing up, so
it brings nobody back, and a player can be dead several times in one pull. It is asked of the
other healers, of who holds a group cooldown, and of the teammate whose external a card lists. And
on a **raid boss** a cooldown whose base is at least `cooldowns_given_back_seconds`, in `data/season.toml` under
`[raid]`, is judged from the pull's first second instead of being left not judged, because the
game gives those back between two pulls (`defensives.window_inside_log`). The domain reads no
file, so `raid` and `night` load that length once and hand it, as `given_back_seconds`, to the
analysis and to the page alike; a key's commands hand in nothing, and no consumable is read by
it. The length was measured on logs of repeated pulls and is no rule the game states: a finding
or a note that judges by it says so, with the length printed from the season's value, and names
the two pulls the measurement says nothing of, the first at a boss and one after a pull of a few
seconds.

Ability icons are addressed on Wowhead's CDN and fetched by the reader's browser, so the
build makes no request for art and the page carries no image bytes of its own.

What a full death card draws beyond the curve and the event rows of `report.css.j2` is in
`deaths.css.j2` and `deaths.js.j2`, which a night page whose cards are all trimmed leaves out: that
page is held to a byte budget (`tests/adapters/render/test_night_html_invariants.py`).

## The character page

`wowperf character` takes a character page rather than a report: it reads one recent high key per
dungeon for one specialisation, writes each run's own report, and states in one page what repeats
across them (`2026-10-14-character-command-design.md`). That page's Summary opens on three counts
of the runs, and on the character's note where `--note` names one, then sets the runs side by
side: one table for each of casts on bosses, casts on trash, buffs and debuffs, a row per ability
a cross-run finding names and a column per run, ours against that run's median. A finding a row
carries is anchored on its row and is no card as well; what no table holds stays a card
(`2026-12-24-mplus-opening-design.md`).

## The list of zones

`wowperf zones` reads every zone Warcraft Logs lists, with its bosses, in one request and searches
the answer here by name; a zone id is asked for by itself (`2026-12-29-zone-list-design.md`). The
list leaves out a zone that is not open yet, which its id still finds. Both answers sit in the
one-day cache. No zone is named a raid: the API does not say, and the difficulties do.

## The note

The inference layer of design §8 is the skills under `.claude/skills/` and a guardrail
with tested Python behind it: `analyze --note` refuses a note that states a figure of its own,
before it fetches anything, and writes each figure the note names in braces from the run's own.
`character --note` does the same for a character's page, from the figures of its runs.
