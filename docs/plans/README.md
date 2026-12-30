# The designs, and where each stands

One row per design under this folder. Read the row before the design: it says whether the design
still stands as written, and which later document changed it.

| Status | Means |
| --- | --- |
| `in force` | no later document changes it |
| `amended` | a later document or pull request changes part of it; the part carries a note naming the later one |
| `superseded in part` | a later document replaces its main rule; the rest stands |

Where a design and a later one disagree, the later one is right. Where a design and the code
disagree, the code is the record, and the design is the one to correct.

**Keeping it true.** A pull request that adds a design adds its row, and one that amends a design
changes that design's row and writes the note at the part it changes. The gate checks that every
`*-design.md` here has exactly one row, and that no tracked file names a document this folder does
not hold (`tests/design_index.py`). It does not check a status: whoever amends keeps it.

**Plans.** A plan lives here while its feature is being built, and leaves with the pull request
that builds its last task. To read one that left:

```
git log --diff-filter=D --format=%h -1 -- docs/plans/<name>-plan.md
git show <that commit>^:docs/plans/<name>-plan.md
```

What a plan settled against its design is in the design, under "What its plans settled".

## Mythic+ analysis and comparison

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`mplus-postmortem`](2026-09-03-mplus-postmortem-design.md) | Master design of slice 1: a Mythic+ run post-mortem, hexagonal layers, badged findings, one HTML report. | `amended` | [`sampling`](2026-09-08-sampling-design.md) (§6); [`report-tabs`](2026-09-06-report-tabs-design.md); [`death-recap`](2026-09-07-death-recap-design.md); [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md); [`enemy-debuff-uptime`](2026-10-07-enemy-debuff-uptime-design.md); [`character-command`](2026-10-14-character-command-design.md); [`trash-spell-comparison`](2026-09-13-trash-spell-comparison-design.md) (§6.5); [`mplus-opening`](2026-12-24-mplus-opening-design.md), where the narrative becomes a note |
| [`mplus-inference-layer`](2026-09-05-mplus-inference-layer-design.md) | Python states facts and Claude interprets them; the narrative states no number and the CLI refuses a digit. | `superseded in part` | [`mplus-opening`](2026-12-24-mplus-opening-design.md) §6: the narrative becomes a note that names its figures in braces |
| [`sampling`](2026-09-08-sampling-design.md) | Compare a run against a sample of five references per axis, by median and range, never one stranger's run. | `in force` |  |
| [`per-player-parse-comparison`](2026-09-10-per-player-parse-comparison-design.md) | Run the parse comparison for several players: --player is repeatable, --all-players takes the roster. | `in force` |  |
| [`trash-spell-comparison`](2026-09-13-trash-spell-comparison-design.md) | Compare cast rates on trash packs that align with a reference's route, beside the boss-pull comparison. | `in force` |  |
| [`loadout-and-consumables`](2026-09-14-loadout-and-consumables-design.md) | Fetch gear and stats per player; compare gear, stats, consumables with top parses; drop unowned-item advice. | `in force` |  |
| [`enemy-debuff-uptime`](2026-10-07-enemy-debuff-uptime-design.md) | Per-player debuff uptime on Mythic+ bosses, rebuilt from the Debuffs event stream, against top parses. | `superseded in part` | [`council-debuff-coverage`](2026-10-08-council-debuff-coverage-design.md) and [`key-uptime-coverage`](2026-10-13-key-uptime-coverage-design.md), where they overlap |
| [`council-debuff-coverage`](2026-10-08-council-debuff-coverage-design.md) | Measure a council's debuffs as coverage: debuff-seconds over each boss's alive seconds, summed. | `superseded in part` | [`key-uptime-coverage`](2026-10-13-key-uptime-coverage-design.md) |
| [`key-uptime-coverage`](2026-10-13-key-uptime-coverage-design.md) | Uptime over the whole key: buffs on the key clock, debuffs as coverage and reach across every enemy. | `in force` |  |

## The report's pages

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`mplus-report`](2026-09-05-mplus-report-design.md) | The HTML report is a frozen view model, a pure builder and a Jinja template that decides nothing. | `amended` | [`report-tabs`](2026-09-06-report-tabs-design.md); [`death-recap`](2026-09-07-death-recap-design.md) |
| [`report-tabs`](2026-09-06-report-tabs-design.md) | Group the report under six tabs, driven by one inline script that only shows and hides. | `amended` | [`report-density-and-interaction`](2026-09-11-report-density-and-interaction-design.md) and [`common-page-base`](2026-12-25-common-page-base-design.md) §10 widen what the page's script may do |
| [`finding-icons`](2026-09-09-finding-icons-design.md) | Draw a spell icon beside every ability a finding names; Finding gains ability_id and ability_name. | `amended` | pull request #2: icons are addressed on Wowhead's CDN and no longer embedded |
| [`report-icons`](2026-09-09-report-icons-design.md) | Embed a spell icon beside each ability on death cards, as bytes from Blizzard's CDN; no tooltips. | `superseded in part` | pull request #2 reverses "embed, never hotlink" |
| [`per-player-page`](2026-09-10-per-player-page-design.md) | One sub-tab per player in the Players tab, each with a multi-track timeline on the run's clock. | `amended` | [`per-player-parse-comparison`](2026-09-10-per-player-parse-comparison-design.md) replaces §13 |
| [`report-density-and-interaction`](2026-09-11-report-density-and-interaction-design.md) | Roomier pages, hover that highlights, buff cover windows, ability tooltips; all geometry computed in Python. | `amended` | [`report-second-reading`](2026-09-12-report-second-reading-design.md) §6; [`common-death-card`](2026-12-26-common-death-card-design.md) §5.2: the line between two readings is solid again |
| [`damage-done-track`](2026-09-12-damage-done-track-design.md) | Add a damage-done bar track to the player timeline, from one WCL graph query, without ranking damage. | `in force` |  |
| [`report-second-reading`](2026-09-12-report-second-reading-design.md) | Seven fixes from a second reading: shorter death cards, clearer player timeline, tooltips, interruptibility. | `amended` | [`timeline-row-panels`](2026-09-12-timeline-row-panels-design.md) §8; [`common-death-card`](2026-12-26-common-death-card-design.md) §5.2 (its §4.4) |
| [`timeline-row-panels`](2026-09-12-timeline-row-panels-design.md) | Each player-timeline row gets a badged panel: presses, not judged, on cooldown, ready unpressed, buff up. | `amended` | [`common-page-base`](2026-12-25-common-page-base-design.md): a row names its panels by `data-tip` |
| [`comparison-table`](2026-09-13-comparison-table-design.md) | Under each compared player's card, a table of every ability and aura measured: ours, median, range, verdict. | `amended` | [`mplus-opening`](2026-12-24-mplus-opening-design.md) §4.2 opens the tables and anchors a finding on its row |
| [`mplus-opening`](2026-12-24-mplus-opening-design.md) | Mythic+ pages open on what to work on, with figures, a note, tiles and tables taken from the lab. | `amended` | [`common-page-base`](2026-12-25-common-page-base-design.md) §6; [`common-death-card`](2026-12-26-common-death-card-design.md), where the two differ |

## The death card and the defensives

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`death-recap`](2026-09-07-death-recap-design.md) | A death card becomes a recap: a health timeline, plus each defensive, consumable and external's state. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) (a seventh state); [`common-death-card`](2026-12-26-common-death-card-design.md); [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md); [`own-externals`](2026-12-30-own-externals-design.md) (§3.3, §4.3) |
| [`defensives-at-a-hit`](2026-09-20-defensives-at-a-hit-design.md) | A press before a death splits into held, faded or pressed, by whether its aura was up at the killing blow. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) |
| [`retire-defensives-never`](2026-09-20-retire-defensives-never-design.md) | Retire the defensives.never finding: the death card's "not seen this run" row already says it. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) (the count of states) |
| [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) | A cooldown whose base window reaches before the log's first second reads "not judged", never ready. | `amended` | [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md): §2, on a raid boss |
| [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md) | A player is dead until their first cast, and on a raid boss a cooldown of 120 s and more is judged from the pull's first second. | `in force` | pull request #163 built it; §3.3 then has the core's card name an external's dead holder |
| [`own-externals`](2026-12-30-own-externals-design.md) | A player's own externals, Lay on Hands first, are read at their death; a talent taken is a button held; the audit lists what is pressed and on no list. | `in force` |  |
| [`common-death-card`](2026-12-26-common-death-card-design.md) | One death card for both stacks: its rules live in the core, and the core's and the lab's cards read them. | `amended` | [`lab-damage-timeline`](2026-12-28-lab-damage-timeline-design.md) (§6.6) |

## Raid fights and wipes

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`raid-analysis`](2026-09-13-raid-analysis-design.md) | Slice 2: one raid boss fight against top parses and reference kills: casts, damage by target, mechanics. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md); [`raid-defensive-ceiling`](2026-09-22-raid-defensive-ceiling-design.md) (§6.12); [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md) (§6.11) |
| [`wipe-analysis`](2026-09-18-wipe-analysis-design.md) | One boss fight: a ranked list of what cost most, a per-player grid, and an execution-or-throughput verdict. | `amended` | [`defensives-at-a-hit`](2026-09-20-defensives-at-a-hit-design.md) (§7.4); [`wipe-damage-pace`](2026-09-27-wipe-damage-pace-design.md) (ruling 4.5) |
| [`wipe-analysis-layer-2`](2026-09-19-wipe-analysis-layer-2-design.md) | Build the per-player damage-taken grid and a players-alive chart, and put wipe.cause at the top of Summary. | `amended` | [`raid-leader-night`](2026-10-01-raid-leader-night-design.md) §5.4, the wipe's summary |
| [`raid-defensive-ceiling`](2026-09-22-raid-defensive-ceiling-design.md) | On raid wipes, judge the defensive ceiling up to a player's death, and say when a fight is too short. | `in force` |  |
| [`wipe-damage-pace`](2026-09-27-wipe-damage-pace-design.md) | On a wipe, compare cumulative boss damage with the reference kills second by second, and project a kill time. | `amended` | [`raid-leader-night`](2026-10-01-raid-leader-night-design.md) (§4, §7, §11, §12, §14) |
| [`wipe-call`](2026-10-07-wipe-call-design.md) | A pull is lost at its fourth roster death; heavy moments and death cards stop there; such a kill is "dirty". | `in force` | the lab dates its own: [`lab-wipe-call`](2026-12-20-lab-wipe-call-design.md) |

## A night and a boss's attempts

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`progression-analysis`](2026-09-16-progression-analysis-design.md) | Read a night of attempts on one boss as a series: where they sit, what repeats, the best one; no trend line. | `in force` |  |
| [`night-report`](2026-09-23-night-report-design.md) | `wowperf night`: one HTML file for every boss and pull of a report, chosen by dropdowns, no later fetch. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md); [`wipe-damage-pace`](2026-09-27-wipe-damage-pace-design.md) §14.2 (`--no-compare`); [`raid-leader-night`](2026-10-01-raid-leader-night-design.md) §4, which restores its §5 |
| [`first-death-killing-blow`](2026-09-26-first-death-killing-blow-design.md) | New progression finding: which ability dealt the first death, counted across a boss's attempts. | `in force` |  |
| [`night-boss-summary`](2026-09-26-night-boss-summary-design.md) | On the night page, each boss pulled twice or more gets its progression page as a summary, shown first. | `amended` | [`raid-leader-night`](2026-10-01-raid-leader-night-design.md) §5.1: a boss pulled once has a summary too |
| [`night-defensives-pooled`](2026-09-26-night-defensives-pooled-design.md) | Per named player, which own defensives were up and unpressed at their deaths, pooled over a boss's pulls. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md); [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md) |
| [`raid-leader-night`](2026-10-01-raid-leader-night-design.md) | Rebuild the night page for the raid leader: every boss compared with reference kills, wipes read as collapses. | `in force` |  |

## Healers

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`healer-side-of-death`](2026-09-29-healer-side-of-death-design.md) | Add a Healers group to each death card: where each other healer aimed casts, and where their cooldowns stood. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md); [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md) (§3, who is dead) |
| [`healing-cooldowns`](2026-09-29-healing-cooldowns-design.md) | Say whether the group answered its heaviest 5-second damage moments with a healing or group cooldown. | `amended` | pull request #134, the answer set; [`wipe-call`](2026-10-07-wipe-call-design.md): the moments stop at the fourth death; [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md) (§5) |

## A character

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`character-command`](2026-10-14-character-command-design.md) | `wowperf character`: one recent high key per dungeon for one spec, and a page of what repeats across them. | `amended` | [`mplus-opening`](2026-12-24-mplus-opening-design.md) §4.3 |
| [`mplus-keys-base`](2026-12-30-mplus-keys-base-design.md) | `wowperf keys`: a base of its own for a player's Mythic+ keys and a guest's, set beside players of their level and the best at the same key. | `in force` | nothing is built |

## Zones and bosses

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`zone-list`](2026-12-29-zone-list-design.md) | `wowperf zones`: the zones Warcraft Logs lists, or one found by name, or by id even before it opens, with its bosses' encounter ids. | `in force` |  |

## Hand-kept data

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`cast-ids-from-the-log`](2026-09-30-cast-ids-from-the-log-design.md) | Ability ids in data/ must be the ids the log casts, checked against cached logs, not merely ids that resolve. | `amended` | [`lab-cheat-deaths`](2026-12-29-lab-cheat-deaths-design.md) §3: the check is also made by specialisation, on the lab's base; [`own-externals`](2026-12-30-own-externals-design.md) §5: it lists what is pressed and on no list |

## The page base

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`common-page-base`](2026-12-25-common-page-base-design.md) | One stylesheet base and the lab's tooltip engine for both the core's pages and the lab's. | `in force` |  |

## The raid lab

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`raid-lab`](2026-12-19-raid-lab-design.md) | The raid lab: whole raid nights in a local DuckDB store, recurring questions as tested commands, French pages. | `amended` | [`lab-follow`](2026-12-25-lab-follow-design.md) (replaces §7.5); [`lab-wipe-call`](2026-12-20-lab-wipe-call-design.md); [`lab-across-nights`](2026-12-20-lab-across-nights-design.md); [`lab-references`](2026-12-21-lab-references-design.md) and its two sequels; [`lab-any-boss`](2026-12-22-lab-any-boss-design.md); [`lab-eggs`](2026-12-22-lab-eggs-design.md); [`lab-readability`](2026-12-23-lab-readability-design.md); [`lab-contacts`](2026-12-23-lab-contacts-design.md); [`lab-shared-base`](2026-12-28-lab-shared-base-design.md) (§3 item 7); [`mplus-keys-base`](2026-12-30-mplus-keys-base-design.md) (§4.3, once built) |
| [`lab-across-nights`](2026-12-20-lab-across-nights-design.md) | `lab boss`: our nights at one boss side by side: where pulls are lost, what kills, who dies, adds, damage. | `amended` | [`raid-lab`](2026-12-19-raid-lab-design.md) §6.1 (§13: which streams are compressed) |
| [`lab-wipe-call`](2026-12-20-lab-wipe-call-design.md) | Per boss, date the wipe call from the raid's suicide signature (falls); else the fourth death stands. | `amended` | [`lab-any-boss`](2026-12-22-lab-any-boss-design.md) §4 |
| [`lab-references`](2026-12-21-lab-references-design.md) | `lab references`: read our latest night against other guilds' kills nearest our item level, naming none. | `amended` | [`lab-references-later-kills`](2026-12-21-lab-references-later-kills-design.md); [`lab-references-earlier-draws`](2026-12-21-lab-references-earlier-draws-design.md); [`lab-player-page`](2026-12-25-lab-player-page-design.md) §7; [`lab-prepare-boss`](2026-12-29-lab-prepare-boss-design.md) §3; [`lab-strat-queries`](2026-12-29-lab-strat-queries-design.md) §4 |
| [`lab-references-later-kills`](2026-12-21-lab-references-later-kills-design.md) | Set aside a guild's later kill by reading one bracket below, and name the partition on the page. | `amended` | [`lab-references-earlier-draws`](2026-12-21-lab-references-earlier-draws-design.md) |
| [`lab-references-earlier-draws`](2026-12-21-lab-references-earlier-draws-design.md) | The reference draw also sifts every earlier draw's rows, so it fetches only kills the page uses. | `amended` | [`lab-any-boss`](2026-12-22-lab-any-boss-design.md) §5.2 |
| [`lab-any-boss`](2026-12-22-lab-any-boss-design.md) | One data file per boss, one folder per mechanic, and a night page opening on measures, verdicts and a note. | `amended` | [`lab-contacts`](2026-12-23-lab-contacts-design.md); [`lab-readability`](2026-12-23-lab-readability-design.md); [`lab-doomscale`](2026-12-26-lab-doomscale-design.md); [`lab-player-page`](2026-12-25-lab-player-page-design.md) |
| [`lab-eggs`](2026-12-22-lab-eggs-design.md) | Ula'tek's Stage One eggs against the raid plan's four quarters: carried, delivered, hatched, and why. | `amended` | [`lab-any-boss`](2026-12-22-lab-any-boss-design.md) |
| [`lab-contacts`](2026-12-23-lab-contacts-design.md) | Split deaths per ability into how often it hits us and how often a hit kills, beside the kills near us. | `amended` | [`lab-contacts-by-role`](2026-12-27-lab-contacts-by-role-design.md) (§5's table, §6 « who », §9) |
| [`lab-readability`](2026-12-23-lab-readability-design.md) | Lab pages that need no manual: tooltips on spells and mobs, centred tables, deaths by how fast they came. | `in force` |  |
| [`lab-boss-life`](2026-12-24-lab-boss-life-design.md) | Rebuild the boss's life from our stored hits and set it, at key moments, beside the kills' range. | `in force` |  |
| [`lab-death-cards`](2026-12-24-lab-death-cards-design.md) | Lab death cards: the ten seconds before each counted death, as a second view of the night page. | `amended` | [`common-death-card`](2026-12-26-common-death-card-design.md); [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md) (§4.5); [`lab-damage-timeline`](2026-12-28-lab-damage-timeline-design.md) (§3, §7); [`lab-cheat-deaths`](2026-12-29-lab-cheat-deaths-design.md) (a link to the timeline, and the cheat deaths) |
| [`lab-follow`](2026-12-25-lab-follow-design.md) | `lab follow`: look at a report every 15 s during the raid and rewrite the night page after each pull. | `in force` | not done until a real night has been followed |
| [`lab-peak`](2026-12-25-lab-peak-design.md) | At each raid-wide blow that would take most of a life, who had a defensive of their own up, beside the kills. | `in force` |  |
| [`lab-raid-cooldowns`](2026-12-26-lab-raid-cooldowns-design.md) | The moments most kills answer with a raid cooldown, how many of our pulls cover each, and what ours did. | `in force` | [`lab-cooldown-plan`](2026-12-26-lab-cooldown-plan-design.md) adds to its section; [`dead-and-ready-on-a-boss`](2026-12-28-dead-and-ready-on-a-boss-design.md) has the core take §4.3's reading |
| [`lab-cooldown-plan`](2026-12-26-lab-cooldown-plan-design.md) | The raid leader's file of raid cooldowns, and what each pull did with each line, within five seconds. | `in force` |  |
| [`lab-doomscale`](2026-12-26-lab-doomscale-design.md) | Ula'tek's Stage Two Doomscale eggs: who took each of the four, what became of it, who stood beside it. | `in force` |  |
| [`lab-player-page`](2026-12-25-lab-player-page-design.md) | `lab player`: one raider's page against same-spec players in the kills, compared at an equal situation. | `amended` | [`lab-player-placement`](2026-12-26-lab-player-placement-design.md); [`lab-builds`](2026-12-29-lab-builds-design.md) §4, §5 |
| [`lab-player-placement`](2026-12-26-lab-player-placement-design.md) | Placement on the raider's page is read from movement: silence while running, and runs unlike the peers'. | `amended` | [`lab-player-moments`](2026-12-26-lab-player-moments-design.md) (§4 rules 3 to 6, §5, §9) |
| [`lab-player-moments`](2026-12-26-lab-player-moments-design.md) | A second moved 14 yards or more is a leap or throw, not a run; each moment shows casts, targets, a boss map. | `amended` | [`lab-caster-places`](2026-12-27-lab-caster-places-design.md) (§2 rule 6, its reason) |
| [`lab-caster-places`](2026-12-27-lab-caster-places-design.md) | Where each enemy stood as its cast ended and which way it faced: a table of its own, and a view that places casters alone. | `in force` |  |
| [`lab-contacts-by-role`](2026-12-27-lab-contacts-by-role-design.md) | Each measured ability's contacts split by the role of the player hit, beside the same role in the kills near us. | `in force` |  |
| [`lab-damage-timeline`](2026-12-28-lab-damage-timeline-design.md) | A third tab of the night page: the raid's damage second by second and by source, with the deaths and the cooldowns on it, filtered and zoomed. | `amended` | [`lab-cheat-deaths`](2026-12-29-lab-cheat-deaths-design.md) (§5.1 the colours, §5.3 the rows, §6.3 a link from a card) |
| [`lab-cheat-deaths`](2026-12-29-lab-cheat-deaths-design.md) | A card opens the timeline on its death, what kills most always has a colour, cheat deaths and talents are read, and the audit looks by specialisation. | `amended` | [`lab-builds`](2026-12-29-lab-builds-design.md) §5.1: the kills are asked for their talents too |
| [`lab-shared-base`](2026-12-28-lab-shared-base-design.md) | One command reads the base, `lab query`, and `lab export` shares it as Parquet files in a private bucket, read with the same views. | `amended` | a question is answered by the views of the code it is asked through, since pull request #179 (section 3); sections 3 to 7 are built, by pull requests #169 (`lab query`) and #172 (the bucket); 8, in `raid-strats`, is not; [`lab-pages-from-bases`](2026-12-30-lab-pages-from-bases-design.md) (section 5: the pages read the shared base too); [`lab-several-exporters`](2026-12-30-lab-several-exporters-design.md) (sections 4, 6 and 7: several people send, a purge is remembered, `--ours-only` takes nothing back) |
| [`lab-pages-from-bases`](2026-12-30-lab-pages-from-bases-design.md) | Every page of the lab reads the local base, then the shared one, then fetches the night asked for from Warcraft Logs where neither has it. | `in force` | built: sections 4 and 5 by pull request #198, the fetch by the one that deleted its plan |
| [`lab-prepare-boss`](2026-12-29-lab-prepare-boss-design.md) | Draw and read the kills of a boss we have not pulled yet, from our latest night at another. | `in force` |  |
| [`lab-test-server-pulls`](2026-12-29-lab-test-server-pulls-design.md) | `lab reports`: the public pulls of a boss on the test server, which has no kill board; `lab provision --others`, `--ask` and `--max-points` to read one as another guild's. | `in force` |  |
| [`lab-strat-queries`](2026-12-29-lab-strat-queries-design.md) | What `raid-strats` asks of the base as tested views and macros, then a character's kills, enemies' paths and buffs, and the strategy against our pulls. | `amended` | [`lab-shared-base`](2026-12-28-lab-shared-base-design.md), section 3 as amended (§3, when a base gains its views); [`lab-strat-against-pulls`](2026-12-29-lab-strat-against-pulls-design.md) (§6); its four lots are built |
| [`lab-strat-against-pulls`](2026-12-29-lab-strat-against-pulls-design.md) | Each soak and each reminder of a `raid-strats` strategy set against our pulls, on a page for the officers. | `in force` | built; `raid-strats` writes the file it reads |
| [`lab-builds`](2026-12-29-lab-builds-design.md) | The talents and stats of each raider beside the players of their specialisation in the kills, and the potion before the pull. | `in force` |  |
| [`lab-several-exporters`](2026-12-30-lab-several-exporters-design.md) | Several people send to the shared base: the manifest is written on a condition, no report loses what the bucket holds of it, and a purge is remembered. | `in force` | built; not yet run on the real bucket: its plan stays beside it for its task 6, open on purpose, which is the rehearsal, the live test and the first export |

## The documents themselves

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`docs-housekeeping`](2026-12-27-docs-housekeeping-design.md) | An index of the designs, a shorter CLAUDE.md held to the CLI, and plans that leave once built. | `amended` | [`agent-context`](2026-12-27-agent-context-design.md) (§4, §8 choice 3) |
| [`agent-context`](2026-12-27-agent-context-design.md) | A root CLAUDE.md under a byte budget, rules read with the code they bind, the wcl-api skill cut by subject, and a skill for a raid's open questions. | `in force` |  |

## The other documents

Rulings, briefs, a spike and a roadmap: records of how a decision was reached, none of them a design.

| Document | What it is |
| --- | --- |
| [`audit-and-improvement-roadmap`](2026-09-06-audit-and-improvement-roadmap.md) | The audit of September and its roadmap; phases G to J are built |
| [`deep-link-scroll-defect`](2026-09-08-deep-link-scroll-defect.md) | A note on one defect of the report's deep links |
| [`icons-and-tooltips-spike`](2026-09-08-icons-and-tooltips-spike.md) | A spike; its entry of 2026-09-14 records why icons are addressed on the CDN |
| [`report-ui-decision-brief`](2026-09-08-report-ui-decision-brief.md) | Input to a brainstorm; decides nothing |
| [`sampling-decision-brief`](2026-09-08-sampling-decision-brief.md) | Input to a brainstorm; decides nothing |
| [`sampling-quota-measurement`](2026-09-08-sampling-quota-measurement.md) | What sampling costs in quota, measured |
| [`comparison-table-rulings`](2026-09-13-comparison-table-rulings.md) | The rulings made while the comparison table was built |
| [`earlier-plan-rulings-archive`](2026-09-13-earlier-plan-rulings-archive.md) | The rulings of five earlier plans; a record, not guidance |
| [`raid-mechanics-rulings`](2026-09-14-raid-mechanics-rulings.md) | The rulings made while the raid mechanics axis was built |
| [`raid-report-rulings`](2026-09-15-raid-report-rulings.md) | The rulings made while the raid report was built |
