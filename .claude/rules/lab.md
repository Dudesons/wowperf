---
paths:
  - "src/wowperf/lab/**/*"
  - "src/wowperf/storage/**/*"
  - "tests/lab/**/*"
  - "data/lab/**/*"
---

# The raid lab, in detail

`CLAUDE.md` holds the lab's invariants and its boundaries, under "The lab component". This file
holds what each part of the lab reads and decides, and each of its commands in full.

## What it shares with any base

`src/wowperf/storage/` holds what keeping a base takes and imports no component: tables declared by name
(`database.py`), opening a file another process may hold and refusing one of another schema (`opening.py`, through a
`Blueprint` that each component fills), the raw answers under `<report>/<fight>` (`files.py`), the hourly reserve, the
ceiling in points and the fetching of one fight, asked for once more after a refusal for quota (`budget.py`), one
`SELECT` shut off from the disk and the network (`question.py`), a base written again without what was deleted, in
one move (`rewriting.py`), and a finding as a row (`findings.py`). `store.py`
gives it the lab's schema, views and functions, `raw_store.py` its two sides and which streams are compressed,
`provision.py` its requests, `query.py` the notes of its views, and `judge.py` its findings. The estimates of
`ceiling.py` stay the lab's. A change there is a change to every component that keeps a base.

## Mechanics

The lab reads any boss with no file and no code of its own. What only one boss has is a mechanic: a
table of its own in the boss's file, and a folder under `src/wowperf/lab/mechanics/` that provides
its rule, its requests, its database tables, its judgement of a pull and its sections of the two
pages (`mechanics/base.py`). Only `mechanics/__init__.py` imports that folder, and a mechanic
never imports another; `tests/test_boundaries.py` holds it. A mechanic whose tables or judgement change
raises its own `version`, not the lab's schema's: the pages then say how many pulls the earlier
version read, until `lab load` reads them again (`docs/plans/2026-12-22-lab-any-boss-design.md` §5).

## What each part reads and decides

A mechanic may store nothing, as the Doomscale eggs of Ula'tek's Stage Two do: it is then judged when a page is
written, from rows the base already holds, on our pulls and on the kills near us alike, and no pull is said to be
unread by it (`docs/plans/2026-12-26-lab-doomscale-design.md` §7).

The lab's base itself reads two tables of a boss's file: `[wipe_call]`, and `[glossary]`, one French
sentence per spell and per monster for the pages' tooltips. A sentence is in our own words and
states no figure (`glossary.py` refuses one that does). Its `verified` is the day the owner last
reviewed the sentences, never the day an agent wrote them. The rest of a tooltip is read from the
log, so a boss with no file has tooltips too (`docs/plans/2026-12-23-lab-readability-design.md` §6).
The players' defensives are the same on every boss: their sentences are in `data/lab/defensives.toml`,
under the same rules, and their cooldowns stay the core's, in `data/defensives.toml`. The same file names
in `[reductions]` those that reduce damage; by how much is measured on our own hits (`reductions.py`).
Their other spells are in `data/lab/spells.toml`, for the raider's page (`player_spells.py`), found by id or
by name. That file has no `verified` until the owner has reviewed it, and the page says so meanwhile. A
sentence there comes from a source on the current retail game, named in the file with the day it was read.
The points of a note, those to work on and those of the night before, are written in names too:
`named.py` cuts each at the names of spells and monsters it holds, as the logs write them, and each
opens its sentence. The night page takes them from the boss's file and the defensives', the raider's
page from the other spells' as well, and so does the night's timeline. `[glossary.words]` in a boss's
file holds the raid's own words, such as « Wretch », each with the game id it stands for. A name with no
sentence stays plain.

A night page opens on what to work on and what moved. A **measure** (`measures.py`) is one figure
a pull adds a part to: `base_measures.py` holds those any boss has, and a mechanic adds its own.
Its verdict against the night before comes from dealing both nights' pulls at random, never from a
bare difference: `better`, `worse` or `unclear`, in French on the page, and none where there is
nothing to compare. The headline and the points come from a
**note**, `notes/<code>-<encounter>.toml` beside the database: a session drafts it by the
`drafting-a-lab-note` skill, the raid leader alone validates it, and the lab never writes one. A
note names a measure in braces and states no figure itself, as the note of a run does not.
The rules are the core's, `domain/report/note.py`, which refuses one that does; `lab/notes.py`
gives them the sides a night has, and reads the file.

A kill lasts longer than our pulls, so on a night page a kill's hits and deaths to an ability count for
the share of our pulls still in that phase at that moment (`kill_cut.py`); the boss page reads its kills
whole, and a night page's bars set both sides at the same moment. `contacts.py` splits the deaths to
each measured ability into how often it hits us and how often a hit kills, and sets how much a hit takes
beside how many players it finds already hurt, and what they had taken in the ten seconds before, on any
boss. It also shares each ability's contacts among the roles of the players hit, ours beside the same
role in the kills: a role is marked by the ability's own rule read on its contacts alone, and the page
names it beside the ability only where it stands apart from the other roles together
(`docs/plans/2026-12-27-lab-contacts-by-role-design.md`).

The log states the boss's life only where a pull ends. `boss_life.py` rebuilds it from our hits, and
that statement is its check: a pull that ends more than a point away is left out, and a night most of whose
pulls do, such as on a boss that states its life afresh in each phase, has no curve and the page says why.
The view `phase_life` gives `lab query` the same life pull by pull, as each phase opened, on every kill held and
not the nearest alone; it keeps the pulls the pages leave out and says so in `readable`. It holds the rule again in
SQL, with the constants of `boss_life.py`, and `tests/lab/test_phase_life.py` holds the two equal. What takes the
boss's life is said once, in the view `boss_hits`, which both read.

A **death card** (`cards.py`) shows the ten seconds before one counted death: the life, as the core walks it
between the lives the log states on the hits (`with_health`), what each ability took, what the player still
had, and what the others could have given. Its events (`card_events.py`) are one row per hit and per press,
the heals and shields between two of those folded into one, each row a point on the curve, rows of one
tenth of a second sharing one, and the curve stays pinned above them. An external the player can cast on
themself is among their own, and one never pressed is judged where the pull's details say its talent was
taken, theirs or a teammate's (`judge.py`); the peaks and the timeline read neither. The other healers have one
row each (`card_healers.py`), read at load by the core's `healer_side` into `death_healers` and
`death_healer_cooldowns`. How fast a death came is stored at load too, in
`death_kinds`, by the core's `last_of_life`. Its link, « Voir sur la frise », opens the timeline on that death, from
the place `TimelineView.spots` gives. A card describes and never judges: `ready` does not say that it
would have saved them, nor that they were within reach.

A **cheat death** (`cheat_deaths.py`, `data/lab/cheat_deaths.toml`) is a talent that keeps its player alive by itself.
Nobody presses it, so it never enters the core's lists: the log shows what it puts on its own player as it triggers,
and the players' details say who took it. `cheat_deaths` and `player_talents` hold both, and `cheat_death_pulls` one
row per pull read, which whatever reads them for the cheat deaths joins first. Our pulls alone are asked for the debuffs. A card says of each one the
dying player's specialisation can take that it triggered and how long before, that it had not before that death, or
that the talent was not taken; never « prêt », since the log does not say why one stayed quiet. A player the log gives
no talent of has no such line, and the method line counts the pulls never read. A talent of one specialisation names
it in the file, or the page would say of the others that they did not take it. The list's debuffs are the request's
filter, so another one there leaves every pull unread until it is provisioned again
(`docs/plans/2026-12-29-lab-cheat-deaths-design.md`).

Every pull the lab judges is a raid boss's. Its catalogue (`judge.py`) therefore holds the season's
`cooldowns_given_back_seconds` and hands it to the core's findings, to the defensives and to the healers at
each death, and the night page hands it to the peaks: a cooldown of that base length and more is judged from
the pull's first second, a shorter one is still « on ne sait pas » early in a pull, and no consumable is read
by it. Dead is the core's rule in the lab's own readers too (`card_rows.py`, `cooldown_rows.py`): until the
first cast later than 1.2 s after the death. The method lines print the length from the season's value and say
that it was measured on our logs, never that the game states it. « Cooldowns de raid » alone reads a shorter
cooldown ready before its first press of a pull, and its method line calls that supposed. The findings, the
defensives and the healers at each death are stored at load with no version of their rule, where a mechanic's
rows and the bands have one of their own, so a change of that rule raises `SCHEMA_VERSION` (`store.py`) as
a change of shape does, a change of the length included, which `tests/lab/test_judge.py` holds, and
`lab load --all` rebuilds the database.

A **peak** (`peaks.py`) is one ability's blow on half the raid or more at once that would take most of a
life before any reduction. « Prêts au pic ? » says who had a defensive of their own up at it, told by the
auras the log lists on the hit, and what the others had left, beside the kills near us. It is kept where at
least three of the night's pulls took it, and at least half of those kills, or half of our own pulls with no
kill to ask: otherwise it is a mistake of ours, not a moment of the fight. One that the validated note of
the night before follows is kept from its first pull on. It describes, as a death card does.

The **timeline**, « La frise », is the night page's third view: what the raid takes second by second, by
source, with the deaths and the cooldowns on it, over the night and pull by pull. `timeline.py` holds its
rules, `timeline_rows.py` reads it, `timeline_draw.py` its shapes and `timeline_model.py` its view
(`timeline_view.py`). A **blow** is a second at two and a half times the median one, the tanks left out, read
on the kills near us or on our own pulls with none: it is not a peak, and most are none. A press is read by
`cooldown_rows.py` or as a death card reads it, and its effect is the band of the same name that starts with
it. It shows both and says neither that a press was late nor that a button was ready. An empty row says why,
not pressed, not in the pull, or not the specialisation, which is known where a talent is not. The source that deals
the most counted deaths has a colour whatever its weight. Every cheat death a player's specialisation can take is a row
among their own defensives, over the night and pull by pull, and an empty one says whether the talent was taken. A night being
followed has none, and it is most of the page's weight, up to 21 MB in all
(`docs/plans/2026-12-28-lab-damage-timeline-design.md`).

A **moment** (`cooldown_moments.py`) is a stretch of the fight that most of the kills near us answer with a raid
cooldown. « Cooldowns de raid » reads our pulls at each of them: who covers it, what each of our own cooldowns was
doing there, and one measure per phase, `covered.<phase>`. The kills are read at our own losses. Which cooldowns
answer for a raid is the core's list and `data/lab/raid_cooldowns.toml`'s, and that file also says of each whether it
reduces damage or heals: one the core comes to mark as a group answer stops the night pages until it does. It
describes: « prêt » does not say that the button should have been pressed, since keeping it can be the plan.

A **plan** (`cooldown_plan.py`, `plan_lines.py`) is the raid leader's own file, `plans/<code>-<encounter>.toml` beside
the database: who presses which raid cooldown, and when. Once validated it is asked from the night after the one it
is named after, until a later one replaces it. « Cooldowns de raid » says of each line how many pulls pressed it
within five seconds, and what the others did; a button the plan keeps for later reads « gardé », never on red.
`plan.<phase>` is measured on the nights held to the same plan alone, a copy that asks for the same being the same
plan, and `plan.<name>`, for a line that asks for a measure, on every night compared, or on its own night alone while
its plan is the next one. `lab plan` drafts one from a night's habits, and only the raid leader validates it.

A **strategy** (`strat.py`) is what `raid-strats` exports of a boss, `strats/<encounter>-<date>.json` beside the
database: where each player stands at each circle, and the reminders. A night was held to the latest written on its day
or before. `lab strat` sets it against each pull up to the loss, on a page for the officers, since it names who was not
in place. A circle lands as the boss's cast nearest its hour ends (`strat_moments.py`); a player within a yard of the edge
is neither in nor out, and one who was not in the pull is held against nobody. The blow is believed before the places
where the boss's file has it under `[gathers]` (`gathers.py`): its size before any reduction says how many shared it, or
it strikes only those outside. Each reminder with a button is judged by the rules of a plan's line
(`strat_reminders.py`). The buttons are those of the project's lists, the damage cooldowns included, then those of
`data/lab/strat_buttons.toml`, which no other list holds, such as a taunt or a grip, and the health potion, one button
whichever is drunk (`strat_buttons.py`); `lab strat` alone reads that file. The reminders for a raid cooldown are the
plan of « Cooldowns de raid » (`strat_plan.py`): a night with a validated plan in `plans/` too is refused, and `lab plan`
leaves such a night to `raid-strats`. A file with one fault is refused whole, naming each. It says what the pulls did of
the strategy, and never judges the strategy
(`docs/plans/2026-12-29-lab-strat-against-pulls-design.md`).

**The potion before the pull** (`prepull.py`, `prepull_rows.py`, `prepull_model.py`) is read from the bands: the log has no
row of a potion drunk before the pull, but its effect is on already when the pull starts. A start is `before`, `late`
where one was drunk in the first 30 s instead, or `neither`. The potions are the core's `combat potion` group in
`data/consumables.toml`, never a second list, and a list without that group stops the page. A pull under 30 s is not read,
since a potion's effect can outlast it and leave no band, nor is one with no row in `upkeep_pulls`; the method line counts
both. The night page sets each role beside the near kills whose bands were read, then gives the damage dealers and the
tanks a row, and `prepull.damage` its verdict; a raider's page sets `player.prepull` beside their peers added up, with no
verdict (`docs/plans/2026-12-29-lab-builds-design.md` §4).

**Talents and ratings** (`builds.py`, `build_rows.py`, `builds_model.py`) are read from the players' details of every pull,
ours and another guild's: `player_talents`, `player_stats`, and one row of `detail_pulls` per pull read, which whatever
compares them joins first. A raider's page sets the talents they played most that night beside the players of their
specialisation in the near kills, those of their hero tree alone where ten have it: what two peers in three have and they
have not, then what they have and one in three at most does. Two talents of one node are one row. The page describes: no
row is a mistake, has a verdict or a colour, since those who take another talent also differ by their raid, their gear and
their play. The ratings are what the gear gives, never percentages, which the log does not hold. The names come from
`data/lab/talents.toml`, facts of the game with their source and build beside them; a talent the file lacks is counted in the
method line and never named by a guess, so a new patch of the game asks for the file to be written again
(`docs/plans/2026-12-29-lab-builds-design.md` §5).

Every pull, ours and another guild's, also keeps its buffs and its debuffs on enemies as **bands**
(`bands.py`): who gave which buff to whom, and whose debuff sat on which enemy, from when to when,
in `buff_bands` and `enemy_debuff_bands`. `upkeep_pulls`, one row per pull read, counts what did not
pair: a buff whose first row is not an application was on before the pull and takes a band from the
pull's start, and a band still open when the stream ends takes the pull's end. A debuff on an enemy
that was on before the pull is not rebuilt, so its removal, like any other removal with nothing
open, is dropped and counted. A pull fetched before the lab asked for the two streams is whole
without them and has no row there: whatever reads the bands joins `upkeep_pulls` first, so that a
pull never read is not taken for a quiet one
(`docs/plans/2026-12-25-lab-player-page-design.md` §7).

Every pull also keeps where each enemy stood as its cast ended, and which way it faced: the log's rows
in `enemy_cast_positions`, and in the view `caster_places` the caster's place and direction alone, NULL
where the log gives none or gives its target's. The start of a cast has none. A pull fetched before the
lab asked for that stream is whole without it, and has rows in `enemy_casts` and none there. No page
reads it: it is there for whoever queries the base (`docs/plans/2026-12-27-lab-caster-places-design.md`).

A pull is asked for the hits we deal with the place of their target, which costs no more than without:
`enemy_places.py` keeps a reading per copy of an enemy every fifth of a second, in `enemy_positions`. A pull
fetched before that keeps its own stream, is asked for nothing more (`ON_DEMAND`, `provision.py`), and has rows in
`damage_done` and none there. The buffs on the enemies are fetched for no pull unasked. `lab enemies` (`enemies.py`)
fetches both for the pulls named, and `enemy_buff_pulls` has a row for each pull asked for its buffs: join it first,
so that a pull never asked is not taken for a quiet one. In `enemy_buff_bands` each copy of an add is apart, where
`buff_bands` reads a pet's copies as one. The views are `enemy_track`, `add_places` and `enemy_buffs`, and
`FROM enemy_places_at(19000)` places every enemy at a moment. An enemy nobody hits and that casts nothing has no
place, and where an add is first hit is not always where it appeared. No page reads any of it. A version of wowperf
without the places sees no damage in a pull fetched with them, and would fetch that pull's again
(`docs/plans/2026-12-29-lab-strat-queries-design.md` §5).

A **raider's page** (`player.py`, `player_model.py`, `player_rows.py`) is written for one of our raiders,
beside their **peers**: the players of their specialisation in the kills near that night. It names that
raider alone; a teammate or a peer is a class and a specialisation. Every figure is read up to that
player's own first death or the pull's loss, whichever came first, and a peer's at our own moments. What
others gave comes from the bands, never from the casts. Two seats are in the same **situation** when both
or neither received each buff `data/lab/received.toml` names under `[gives]`, such as Power Infusion:
damage a second is read beside the peers in the raider's situation alone, everything else beside every
peer, and below three there is no band and the page says why. Its **cycle** (`cycle.py`, `cycle_rows.py`,
`cycle_model.py`) is their spells by the minute, their damage cooldowns, those of
`data/throughput_cooldowns.toml`, against what the base cooldown allowed, the time without a cast, and what
they keep up on enemies and on themself. A spell is told by its name, rows of one name within 50 ms are
one press, and an id that nearly always trails another of its name is its echo. The log has no row of a
cast made before the pull: a damage cooldown whose own effect is on at its start counts as pressed at 0:00, unless it is
gone within the time that effect lasts when it comes without a press, to the raider or to a peer (`unpressed_lengths`). A buff from before the pull
that no band dates leaves its pull out, never a 0 %. A boss is read from the raid's first hit to its last in each phase, an add over its copies' lives,
and a type most of whose deaths the log does not give is left out and named. Their **survival**
(`survival.py`, `survival_rows.py`, `survival_model.py`) is their deaths before the loss, those after they were
brought back included, what they had left at each, their defensives, and how often each ability the night page
measures touches them and finds them already hurt. Deaths and hits stand beside the **others of their role** in
their own pulls, as a median and a middle half, and beside the kills' players of that role **added up into one
figure**: one kill gives each of them too few of either for a median. Defensives stand beside the peers alone,
added up too. The French names of the classes and specialisations are in `data/lab/specs.toml`.

Its **placement** (`placement.py`, `placement_rows.py`, `placement_model.py`) says how they move, never where to
stand, which is the raid's plan and nowhere in the log. The time without a cast is cut in what was spent running and
standing, `player.silent.running` and `player.silent.standing`, and a night with no place near more than a third of
that silence has neither. A **run of their own** is a stretch of a phase where their usual yards are beyond nine peers in ten
on both halves of the night's pulls. A second of `LEAP_YARDS` or more is no run, since nobody runs at that speed: it is a
**leap** or a throw, which the log does not tell apart, read on its own by how many pulls and peers it comes to. A tank is set
beside the tanks the same enemy strikes. Each moment says what is cast then and whom the raider fights before and after, and
its map marks each boss where it strikes in melee, on the pulls alone where the bosses stand alike. The page counts the teammates who move apart from their own peers then, and asks whether it was an
assignment (`docs/plans/2026-12-26-lab-player-moments-design.md`).

It opens on **what moved** (`player_moves.py`). Of its hundred and sixty measures, only the few with a good way
to move are judged against the raider's night before, by the lab's one rule: damage a second by phase, damage
cooldowns, silence, what the peers keep up at least half the time, and deaths. Judged all, some fifteen would
come out clear by luck. A measure the note of the night before follows is judged too, `more` or `less` where it
has no good way, and keeps its row where the page would have dropped it. Damage a second has no verdict where
what others gave differs between the two nights. An earlier night's rate is read at tonight's moments
(`moments.py`), for a raider who lives longer would else read as one who does less. The raider's own note,
`notes/players/<name>-<code>-<encounter>.toml` beside the database (`player_notes.py`), follows the rules of a
night's, is drafted by the `drafting-a-player-note` skill, and is refused when it names another raider of ours.

## What a page's script may do

It shows, hides and positions pre-rendered tooltips, which start hidden (`docs/plans/2026-12-19-raid-lab-design.md` §8.2); on a night page it also shows one of three views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, and in the timeline one pull, one scope and one source of those drawn with the legend that fits, and when asked the kills' line and the boss's spells, and on a card the way back to it and in the timeline the way back to the card, which alone start hidden, widening and sliding its band by two numbers, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`), on a death card lights the point and the bar a row names and, on a click on the curve or at a row's address, opens the folded list, scrolls to the row and marks it, a click leaving the address the card's, and on the page of a night being followed reads that page's own file again. `tests/lab/page_rules.py` holds the lab's pages to the rest.

## The kills of one character, and a ceiling in points

`lab references --character` (`character_kills.py`) loads the kills Warcraft Logs ranks for one character, as another
guild's, and keeps them out of the comparisons: an empty file, `apart`, in the kill's directory of the raw store says so
to every load, which then gives it no row in `reference_kills` though a stored board page names it. No page reads it and
`drawn` is false in the views. A draw that chooses it removes the file, and a kill a draw had chosen never gets one. A ranked kill is one the lab holds where a pull of the boss at the difficulty starts within ten
seconds of it by the clock with a player of that name, whatever report either is in, or within half a day and lasts as
long to 0.2 s, since a logger's clock can be wrong: it is not fetched again. A kill of
our own raid whose night was never provisioned is not told from another guild's, and would be filed as theirs. The
ranking is kept nowhere, since it names guilds, and no line printed names the character.

`--max-points` (`Capped`, `storage/budget.py`) counts what the run spends, over an hour's reset too, and keeps 8 points in hand, since a
request's cost is known only from the next one's answer. One answered without a quota reading counts for 3.5 until the
next reading; the client's own retries of one request, after a timeout or a server error, are judged once together, and
could pass the ceiling if Warcraft Logs charges them, which is not known. A kill is estimated at 6 points a minute of
fight, and 2 for its players' details (`ceiling.py`). `--ask` (`ask.py`) makes no request and reads no credentials: it counts what is held, those held
without their players' details, which a draw asks for alone, and cannot say which kills are missing
(`docs/plans/2026-12-29-lab-strat-queries-design.md` §4).

## A boss's public pulls, and one read by hand

`lab reports` (`reports.py`) is the way to a boss no kill board holds, as on the test server, where a raid's rooms are
already what they will be. The zone comes from the boss, and its public reports are read with their pulls of the boss
nested, a point a report. The list states neither a total nor a last page, and its rows are in no order of date: pages
are read until enough reports hold the boss, and the newest of those found are kept. Two reports are one night logged
twice when they hold as many pulls of the boss, each starting and lasting the same to a second (`same_night`). Its
ceiling counts each page at its estimate, 20 points, and not the run's readings as `Capped` does: a page is priced
only by the next request's answer, and costs more than the 8 points that rule keeps in hand. No guild, owner, server or
player is asked for, and nothing is kept: not in the raw store, and in no cache.

`lab provision --others` files a pull named by hand on the other guilds' side, with their profile, and `lab purge`
removes it as any kill of theirs. It is kept `apart`, as a character's kills are, so it is no reference kill even where
a stored board page names it, unless a draw had chosen it before. `lab query` reads it, and `lab enemies` adds its
enemies' places. `lab load <url>` loads our side alone: `lab load --all` is what loads such a pull again. Under
`--max-points` a pull to fetch whole is estimated before it is asked for (`pull_estimate`): another guild's by its
length, as a reference kill is, and ours at 70 points whatever its length, a sum of what its streams were measured at
that no run measured whole. `--ask` (`ask_for_pulls`, `ask.py`) reads the fight list to count the pulls and stores
nothing (`docs/plans/2026-12-29-lab-test-server-pulls-design.md`).

## A report on both sides of the raw store

A report can be under `raw/ours/` and `raw/others/` at once: a kill of our own raid drawn before its night was
provisioned, or a report read with `--others` and then provisioned as ours. `lab load --all` reads it as ours alone,
whole, as an export and a page do. What the others' side holds of it is not loaded, and the rows an earlier load made of
that copy leave the base. A pull that side alone holds is left out, and named with the `lab provision` that fetches it
as ours: loaded as another guild's, it would split the night in two and set our own kill among those our nights are read
against, and it lacks the streams a pull of ours is asked for. The same holds where our side has no pull yet or cannot
be read: their copy never stands in for ours. A line on stderr counts the reports on both sides, and nothing leaves the
raw store.

## Where a page is read from

`lab night`, `lab player`, `lab boss`, `lab plan` and `lab strat` read the local base alone where it holds what the page
needs (`bases.py`): the night, or a pull of the raider, and enough kills near it, by the rule that draws the comparison;
`lab strat` reads no kill and asks for none. Where it does not and a bucket is named, the mirror is brought up to date
as for `lab query`, and the two are read as one (`open_both`): a connection in memory over the mirror's files and the
local file attached to read alone. A report that is ours on either side comes whole from one, ours before another
guild's, then the one with the most pulls, then the local one, so that two versions of a night are never mixed. One that
is another guild's on both is read pull by pull: every pull of the local base, then those the shared one alone holds, and
a kill either side drew is a reference. The shared files of those reports are read once as the two are opened, and none
of a report with nothing to add is read again. The kill boards' tables belong to no report: a guild's oldest kill is
kept over the two. A line on stderr says which base answered, and another says where not enough kills were found near our
night, with `lab references`, which draws them. A shared base that cannot be opened, or that is found damaged as the
page's need is asked of it, leaves the page to the local one, with the reason, and stops it only where the local one
holds nothing of it. A damaged file met only once the page is being drawn stops the command, said as `lab query` says
it, and no error names a file of the mirror (`drawing_from_mirror`, `mirror.py`). `--source` keeps to one base, `local`
being the offline command. The notes, the plans and the strategies are read from the folders under `--data-dir` wherever
the rows come from. The same rows give the same file whichever base they come from, so a query a page reads has a last
sort key: rows that tie come in another order from the mirror (`docs/plans/2026-12-30-lab-pages-from-bases-design.md`).

A night a page is asked for by its report, and that neither base holds, is fetched (`missing_night.py`), by the code of
`lab provision` and with its reserve: `lab night`, `lab plan`, `lab strat`, and `lab player` with `--night`. A report
the raw store holds as another guild's, and not as ours, is refused before any request. The report's fight list is read
first, and refuses for its price alone what could not be drawn: no boss fight, a boss fight with no difficulty, a boss
that is not there or not named among several, a report none of whose players is in a night of ours held here, which
`lab provision` still takes, a raider who is not there, checked after that so that no stranger is named where a night of
ours is held, no strategy, for `lab night` a night held to both a validated plan and a strategy's raid cooldowns, and for
`lab plan` a plan already there or a night held to an earlier validated plan or to a strategy's raid cooldowns.
`lab player` with no `--boss` looks for its raider in every boss pull. Nothing else is fetched unasked: not the kills,
nor the nights before, nor the pulls a night held in part lacks, nor a pull logged since the fetch, and a line says that
`lab provision` reads it. Nor is a night where a source is named, or where a bucket is named and did not answer, refused,
or holds nothing at this schema version, an older mirror kept or not, since it may well be in there.

## Asking the base a question

`lab query` (`query.py`) is the way into the base from outside this repository, and `raid-strats` is to read through
it, in a pull request of its own. It opens the file to read alone, checks the schema version, and holds it for one
statement. It makes this code's views and functions in memory, over the file's tables (`open_question`, `store.py`), so
a question follows the rules of the code it is asked through, whatever code last wrote the base: a view added or changed
needs no load, no page and no command, only a checkout that has it. A load, a page and a question wait for each other, up to `WAIT_SECONDS`: every command opens the base by
`open_base`, or by `open_reading` to read alone (`store.py`); a purge also attaches the file to copy it, and does not
wait there. A question cannot fetch from an address off the machine:
DuckDB does that by an extension, and `open_reading` lets it install and load none (`OFFLINE`). Nor can it read a
file beside the base: `read_answer` and `write_answer` shut the connection off from the disk before the statement
runs, `--out`'s file excepted (`_confine`, `storage/question.py`), and that connection answers no other. Whoever opens a base made of files
puts their folder in `allowed_directories` first. It is no sandbox: a question can still fill the memory. A figure
read through it is `exploratory`: a question asked again and again becomes a tested view. Each view says what it
holds in `VIEW_NOTES` (`views.py`) or `QUESTION_NOTES` (`questions.py`), `positions` in `POSITIONS_NOTE`
(`store.py`), and a mechanic's in its `view_notes`; `--schema` prints them all.

What a raid's strategies ask of any boss is in `questions.py`: when each enemy casts, since the pull and since a phase
opened, one by one and gathered over the kills; whom each spell hits; the raid's lowest life; where each player stood;
and who pressed which cooldown of `listed_cooldowns`, the project's own lists as a view (`listed_cooldowns.py`). No
page reads them. A question that takes a moment or a window is a function of the base, a DuckDB table macro declared in
`MACROS`: `FROM player_places_at(19000)`. None names a player, only an actor, a class, a specialisation and a role. They
gather the kills a draw chose near our level apart from any other kill of another guild (`drawn`). `make_views`
(`store.py`) makes every view and function, each time a mirror is opened and, in the base, when a command opens it to
write and finds that they are not this code's. A mark on the table `lab_schema` tells it: a digest of what the code
declares and of the tables and views the base holds, so that a base another code or a hand changed is made again
(`docs/plans/2026-12-29-lab-strat-queries-design.md` §3).

## Sharing the base

`lab export` (`export.py`) writes one Parquet file per table and per report to a private Cloudflare R2 bucket
(`bucket.py`), and a manifest (`share.py`) that names every one. Several people may send, at the same time too. The
manifest is written only over the one that was read (`change_manifest`), and a sender who is refused reads it again and
decides again. Each sending of a report has a folder of its own, a digest of its rows and a random part, so no file is
ever changed and nobody's files are another's. The digest is DuckDB's own hash, so another version of DuckDB may send
everything again.

Where the bucket holds other rows of a report, **its parts** say who has more (`copies.py`): `READ` lists the tables
whose rows say what was read of a pull, and `SILENT` the others, so a table added to the lab goes in one of the two. A
night of ours takes the bucket's place only where nothing of it is lost; one that lacks a part leaves the bucket's, and
where each side has something the other lacks, the bucket's stays and the export names what fetches the rest (`Split`):
`lab provision`, then `lab enemies` for the pulls that lack their enemies' places or their buffs, which provisioning
never fetches for a pull already here. The bucket's copy is counted whole then, what another version of a mechanic read
included (`read_parts`, `every`). A night filed as ours is kept over the same one filed as another guild's, even where
that copy had more, and an export counts the reports it holds as another guild's and the bucket as ours. One filed by
mistake as ours therefore leaves the bucket by hand alone: its entry goes out of `v<N>/manifest.json` first, then its
folder, since the other order breaks every mirror. The two copies of another guild's report are sent as one, pull by
pull, and so are the kill boards; the manifest names each mechanic either copy gives, the ones the sender's own base
waits for a load to read included, or the mirror would leave its rows out. What a later wowperf wrote there, with a
later version of a mechanic or of any other part (`read_later`), or with a table this code does not declare, is left
alone, whichever side sends and before ours is kept over theirs, the kill boards too, and the export says to update.

An export ends by removing the files it sent and did not name, those its own replaced, and any other the manifest does
not name once it is a day older than it, except a report of ours the manifest names nowhere, which a lost manifest may
have named. The files are written in `.sending/`, under `--data-dir`, before they go: an export starts by emptying it,
since one that was killed leaves a kill's there. What this machine left in the bucket is recorded beside the base, one
file per schema version (`records.py`, `shared/v<N>.json`): the record is widened before a file goes and cut down only
once the bucket is swept, so it may name too much and never too little, wherever an export stopped. An export stops at
a record of its own version it cannot read, and none is written over. A record does not say which bucket it is of.

**A purge is remembered** in the manifest, boss by boss or for all, and binds whoever exports, the one who purged
included: a kill goes again only where every answer the raw store keeps of it was fetched since (`fetched_since`), and
a boss's boards only where every draw was (`drawn_since`). A purge lists the files, writes the manifest, then removes
those of other guilds listed that it does not name. A sender who finds the manifest's `withdrawn` or `cleared` changed
sends its files again under another name, since they may have gone. So does one that finds, by its own clock, that it
began to send them more than half a day before (`VOID`), as after a night asleep: another's export may have swept them.
A new schema version, or one removed by hand and sent again, starts with the purges of every other version it can
read.

An officer's `lab query`, or a page of the lab that reads the shared base, keeps a mirror under `--data-dir`
(`mirror.py`): it fetches what the manifest names and it lacks, drops what the manifest no longer names, and makes this
code's views over the files; a question to it is asked inside `reading_mirror`, so that a damaged file is said without
the report it is of. Each folder fetched is counted on stderr. Where `lab query` is given no `--source` and a local base
stands beside a mirror, the local base answers, and a line on stderr says so. A mechanic's files another version of it
wrote are left out of the mirror; which version read each pull is in `mechanic_pulls`, as in the base. A manifest that
names nothing, as a purge writes where nobody has sent anything at this schema version, is no base: the mirror is
emptied after it, and the command says that the bucket holds none of that version.

Without `--only`, `lab purge` asks the bucket to remove nothing before what the store and the database hold has gone.
It also empties first the mirror under the same `--data-dir` of all it holds of other guilds, whatever the boss, since
the mirror refills from the bucket. The mirror is marked first, and not read again before it is brought up to date;
where it cannot be emptied, the bucket's part goes on all the same, and the command exits 1. Then the purge withdraws,
at every schema version, each report with a kill of the boss, whole, and the kill boards; it removes no file of ours. A
boss that neither this machine, its records nor the bucket holds a kill of, and that no purge under way is noted for
here, is refused, and takes no kill and no board; the files a stopped export or purge left in the bucket go all the
same. A known boss the bucket holds no kill at is written there as purged all the same, since another officer may hold
one, and the count says so. No record stops it: one it cannot read or cut down is said, as is a file of the mirror that
cannot be removed. What a record names and the bucket does not hold may have been removed from the bucket by hand, be
in another one, or never have been sent by an export that was stopped: the purge says all three, and leaves it in the
record. A record keeps every report of ours it named, since their files stay, even at a version whose manifest is
missing. On every way out but those of `--only bucket`, the purge says what stays on this machine that no boss is known
for (`_echo_staying`): the files a stopped purge had moved aside and those a stopped export left in `.sending/`, which
any such run with `--yes` removes, and, with `--boss`, the kills no file says the boss of, which only a run without it
removes. Those of `.sending/` go once the base has been opened, since an export that is running holds it.

`--only here` keeps a purge to this machine and asks the bucket nothing, so a boss is known there by this machine and
its records alone. `--only bucket` starts with the bucket, where what goes is gone for everybody who reads it, and
leaves this machine's store, database, mirror and `.sending/` as they are, bringing down its records alone. There the
boss is known where the bucket holds a kill at it, where this machine's records name one, or where a purge at it is
noted here as under way. At any other boss, the purge is refused, the files no manifest names go all the same, and
nothing is remembered: the exit is 0 where there were such files, 1 where there were none.

**A purge under way is noted** on this machine (`PurgeNotes`, `records.py`), in `shared/purge-<boss>.txt`, or
`purge-all.txt` for every boss, since what tells its boss goes before the bucket has been through whole. With `--yes`,
where a bucket is named and without `--only here`, the note is written once the boss is known and before anything of it
is removed, and goes once every schema version there remembers the purge: a version that cannot be read keeps it. While
it is there its boss is known, with `--only bucket` and without `--only`, a purge of every boss covers each of them, and
a count says what is left to finish. A note that cannot be written, read or removed is said and stops nothing. As a
record, it does not say which bucket it is of.

A wowperf from before the purges were remembered refuses every manifest this code writes, and says to update. An export
with nothing to send writes none, so it is the first one written that shuts an older wowperf out. No test may reach the
bucket: `tests/lab/conftest.py` keeps the one a `.env` names away from them. `obstore`'s folder has no write on a
condition, so the tests that look at files use `tests/lab/folder_bucket.py`, which judges it itself, and
`tests/lab/test_bucket.py` holds it to what the store in memory does.

## The commands, in full

| Command | Role |
| --- | --- |
| `uv run wowperf lab provision <url> [--fight N]... [--others] [--max-points N] [--ask] [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it; a pull already there is asked only for what it lacks, as one fetched before the lab read every pull's buffs, debuffs on enemies, enemy casters' places, cheat deaths and talents lacks those streams, and is fetched whole again when it was fetched before it ended or nothing there says when it ended; with `--others`, file the report as another guild's instead: the pulls named alone, refused before any request where none is named or where the raw store holds the report as ours, fetched as a kill of another guild is, each kept apart from what our nights are read against unless it was here already, and loaded as theirs; under `--max-points` leave out each pull to fetch whole whose estimate does not fit in what is left, and stop before a request that might not; with `--ask`, fetch no pull: read the report's fight list, keep it nowhere, and print as JSON how many of the pulls asked for are here, what the others should cost and the command that fetches them |
| `uv run wowperf lab follow <url> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]` | Follow one of our reports while it is being logged, until Ctrl+C or an hour without any change to it: look at its fight list every 15 seconds, read each boss pull once it is over into the raid lab's raw store and database, leaving a share of the hourly budget unspent, and write the night page of the last pull's boss once the database holds a pull, and again after each look that read any, which opens on the last pull and each of its counted deaths, says what became of the plan of raid cooldowns on it, gives no verdict before the night is over, nor any mark among the contacts, a mark being one, and reads its own file again in the browser once nobody has touched it for 15 seconds; after one Ctrl+C, the quiet hour or an error, each followed boss's page is written a last time, as `lab night` writes it |
| `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover, and counting those loaded without their buffs and their debuffs on enemies, those loaded without their enemy casters' places, those loaded without their cheat deaths, and those loaded without their players' talents and stats; offline, spends nothing |
| `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file, and counting on each side the pulls loaded without their buffs and their debuffs on enemies, those loaded without their enemy casters' places, those loaded without their players' talents and stats, and ours loaded without their cheat deaths; a report on both sides of the raw store is loaded as ours, whole, and said (A report on both sides of the raw store); it takes minutes; offline, spends nothing |
| `uv run wowperf lab night <url> [--boss ID] [--source local\|bucket] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, who had a defensive of their own up at each peak kept, a blow that strikes half the raid at once and would take most of a life, pull by pull and beside the same kills, when the raid's cooldowns go, how many of our pulls answer each moment most of the same kills answer with one, and what each of ours was doing there; what became of each line of the raid leader's plan of raid cooldowns, where `plans/` under `--data-dir` holds the one the night was held to, or `strats/` the strategy whose reminders stand in for it, and how the one named after the night reads on it; and what each player still had at each of their deaths, one row per player; beside the same kills, the boss's life over each pull, rebuilt from our hits, what was left of it when each phase opened, and wave by wave how fast the adds that the kills kill died; behind a second tab, one card per counted death, reached from every mark, bar, player and block of "Trop touchés, ou pas assez solides ?" that counts it, and chosen by type of death, player, ability and phase; behind a third, the timeline of the night's damage, deaths and cooldowns; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; on one whose file holds a `[doomscale]`, pull by pull and corner by corner, who took each of the four eggs of its Stage Two and what became of it, past the loss where it must, and who stood beside one that hatched, under the same kills; who started each pull with a combat potion on, by role beside the same kills, then player by player; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); read from the local base, or with the shared one where that lacks something of it, `--source` keeping to one; spends nothing, but for a night named that no base holds, fetched first where no source is named |
| `uv run wowperf lab plan <url> [--boss ID] [--source local\|bucket] [--data-dir DIR]` | Draft a plan of raid cooldowns from what the pulls of one of our nights did, in `plans/<code>-<encounter>.toml` under `--data-dir`, for the raid leader to correct and validate: a line for each cooldown that at least half of at least five pulls pressed at its usual moment, and as comments the other habits, then each moment most of the kills of other guilds nearest that night's item level answer and no line does, with who had a button ready there; writes over no file, and nothing for a night already held to a plan or to a strategy's reminders; read from the local base, or with the shared one where that lacks something of it, `--source` keeping to one; spends nothing, but for a night named that no base holds, fetched first where no source is named |
| `uv run wowperf lab strat <url> [--boss ID] [--strat FILE] [--source local\|bucket] [--data-dir DIR] [--out DIR]` | Set one of our nights against the raid's strategy for the boss, in French and for the officers alone, from the raid lab's database and the file `raid-strats` exports to `strats/` under `--data-dir`: for each circle, pull by pull up to the loss, when it landed, on which side, who was expected and was in, at the edge, elsewhere and how far, dead, absent or nowhere known, who was in and not expected, and how many shared the blow where the boss's file says how to count them; then what became of each reminder that asks a player for a button, over the night and pull by pull, and those it cannot read; the strategy is the latest written on the night's day or before, or the one `--strat` names, and the page says at its top where it was written after the night; writes `<code>-<encounter>.strat.html` under `--out` (default `out/lab/`); read from the local base, or with the shared one where that lacks something of it, `--source` keeping to one; spends nothing, but for a night named that no base holds, fetched first where no source is named |
| `uv run wowperf lab boss <encounter> [--difficulty N] [--item-level X] [--source local\|bucket] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night, and on one whose file holds a `[doomscale]` how many of those eggs were taken and delivered; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; of a boss we have not pulled at the difficulty, how those kills kill it, and nothing else: the same tables without our column, when each ability kills, and the moments most of them answer with a raid cooldown, with which; there the kills are chosen around the point `lab references` starts from, `--item-level` included, and fewer than three are refused; the difficulty defaults to that of our latest pull of the boss, or of any boss where we never pulled this one; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); read from the local base, or with the shared one where that lacks something of it, `--source` keeping to one; spends nothing |
| `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--source local\|bucket] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, in French and for them to read, from the raid lab's database: what other players gave them, their damage by phase and by target, and their cycle, which is their spells by the minute, their damage cooldowns, the time without a cast and what they keep up on enemies and on themself, over that night and the two before it, beside the players of their specialisation in the kills of other guilds nearest that night's item level; and how many of their pulls they started with a combat potion on; then their survival, which is their deaths before each loss, what they had left at each death of that night, their defensives, and how often each ability the night page measures touches them and finds them already hurt, the deaths and the hits beside the others of their role in the raid and beside the players of that role in those kills; then how they move, which is their time without a cast spent running or standing, and the moments where they run well beyond those players of their specialisation, or are thrown or leap where few of those are, on both halves of the night's pulls, a tank beside the tanks the same enemy strikes, each with what is cast then, whom they fight before and after, its map with the bosses and how many of the raid move apart from their own peers then; then their talents and their four ratings beside those players of their specialisation, of their hero tree alone where enough have it; it opens on the raider's note when `notes/players/` under `--data-dir` holds one, then on what became of the points of the validated note of their night before, and on the few measures with a good way to move, each with a verdict against that night, the earlier nights read at this one's moments; damage a second is read beside those who received the same as they did, Power Infusion first, and where fewer than three did the page says so instead; it names no other raider, guild, server or player; `<name>` is `Name`, or `Name-Server` where two servers share it; the boss and the night default to those of their latest pull, and a healer's page has no damage; a pull of that night at another difficulty than their first is left out, and said; writes `<name>-<encounter>.html` and `<name>-<encounter>.measures.json`, the name in lower case with its accents kept, under `--out`'s `players/` (default `out/lab/`); read from the local base, or with the shared one where that lacks something of it, `--source` keeping to one; spends nothing, but for a night named that no base holds, with `--night`, fetched first where no source is named |
| `uv run wowperf lab references <encounter> [--difficulty N] [--item-level X] [--count N] [--character URL] [--max-points N] [--ask] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; at a boss we have not pulled at the difficulty, they are those nearest our latest night at that difficulty whatever its bosses, whose item level `--item-level` replaces and whose raid size stays; that option is refused at a boss we have pulled there, since its pages choose their kills around our night; say on stderr, once the board is read and before any kill is fetched, the boss's name, where the draw starts from, how many of the kills chosen are already here and how many are left to fetch whole, how near our item level the kills already loaded sit, and, where our item level is outside the board's, that it is; fetch each into the raid lab's raw store as another guild's, with its buffs, its debuffs on enemies, its enemy casters' places and its players' talents and stats as ours have them, and without aura tables, healing, report rankings, talent codes or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, unless it lacks one of those streams, which is then fetched alone, or nothing there says when it ended, and it is then fetched whole again, and no guild, server or player is named; with `--character`, fetch instead every kill of the boss Warcraft Logs ranks for that character at the difficulty, whatever its raid size and patch, but for those with no public log, those of ours and those the lab holds from another log, and never beside `--item-level` or `--count`; say what fetching should cost before the first kill, and under `--max-points` leave out each kill whose estimate does not fit in what is left, and stop before a request that might not; with `--ask`, fetch nothing and print as JSON how many of the kills asked for are here, how many are missing, how many of those here lack their players' talents and stats, what both should cost and the command that fetches them, offline |
| `uv run wowperf lab reports <encounter> [--difficulty N] [--count N] [--max-points N] [--ask] [--json] [--reserve F]` | List the public pulls of one boss that no kill board holds, such as a test server's: say the boss's name and its zone's, read from the encounter id, then read the zone's public reports in pages of 20, each with its pulls of the boss, at `--difficulty` alone where one is given, until `--count` reports hold the boss (default 5), the zone has no more, or the next page's estimate would pass `--max-points` (default 40, and at least a page's 20); print one line a pull, newest report first: the report's code, the fight, the day by UTC, the difficulty, the raid's size, a kill or the share of the fight left, and its length, then the `lab provision` command that reads the first kill listed as another guild's; list a night logged twice once, under the first code read; ask for no guild, owner, server or player, and keep nothing on disk, in no cache either; say on stderr how far it read and why it stopped; with `--ask`, read the boss and its zone alone and say what a page costs; with `--json`, print either answer for a script; leaves a share of the hourly budget unspent; a list with no pull exits 1 |
| `uv run wowperf lab enemies <url> --fight N... [--max-points N] [--reserve F] [--data-dir DIR]` | Fetch, for the pulls named with `--fight`, or the one the URL names, what the raid lab lacks of where their enemies stood and of the buffs on them, then load those pulls again, for `lab query` to read; the pulls must be in the lab already, ours or another guild's, and one that is not, that was fetched before it ended or that is not whole stops the run before any request, with the command that fetches it; say on stderr what it should cost before anything is fetched, about a point for the buffs of a pull and 1.1 a page for the places of one fetched without them; leaves a share of the hourly budget unspent, and under `--max-points` leaves out each pull whose estimate does not fit in what is left, and stops before a request that might not; a pull that lacks nothing costs nothing and is loaded again |
| `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the raid lab's database one question, a single `SELECT` or `WITH` given as the argument or in `--file`, and print its answer as CSV on stdout, NULL written `NULL`, cut at `--limit` rows (default 200) with a line on stderr saying so; or write the whole of it to `--out`, as CSV, JSON or Parquet by the file's extension, and print how many rows and which columns; or, with `--schema`, print every table, every view and every function with its columns, their types and what each view and function answers; anything but one statement that reads is refused before the database is opened; it waits up to a minute for a load to let go of the file, and changes nothing; a figure read this way is exploratory; `--source bucket`, the default where there is no local database and a bucket is named, reads the one `lab export` shared, from a mirror under `--data-dir` it brings up to date first, counting on stderr each folder it fetches, or as it stands where the bucket does not answer, which it says; without `--source`, where both a local database and a mirror are there, a line on stderr says that the local one answered; offline but for that, spends nothing |
| `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send the raid lab's database to the private bucket named by the four `WOWPERF_R2_` settings of the environment or `.env`, for the raid's officers to read with `lab query` and the lab's pages: every report, ours and the kills of other guilds too, whose rows the bucket lacks or holds otherwise, and the kill boards' tables, or the reports `--report` names alone; `--ours-only` sends nothing of other guilds and leaves what the bucket holds of them; others may be sending at the same time, and a report never loses what the bucket holds of it, but for a night filed on both sides (Sharing the base): say how many of our nights were left alone because the bucket has more of them, how many reports and kill boards a later wowperf wrote there, which this one leaves until it is updated, and each night of ours where each side has something the other lacks, with the `lab provision`, the `lab enemies` or both to run, and how many reports held here as another guild's the bucket holds as ours; the kills a purge took out of the bucket stay out until they are fetched again, and it says how many, of which boss, since when, and how to remove them here; nothing is sent twice, and a run stopped partway goes on from there; run it once the raid is over, since it holds the database open for its whole length, and a `lab load` or a page waits for it a minute at most, then fails, where `lab follow` says so and tries again; prints how many reports and bytes went and the schema versions the bucket holds, an older one staying until it is removed by hand; names no report of another guild; spends no quota |
| `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Put under gzip the streams of the raid lab's raw store the lab keeps compressed (`COMPRESSED`, `raw_store.py`) and that are still there as plain JSON, ours and the other guilds': each file's own bytes, the plain one removed only once its compressed copy is on the disk and gives them back, so that a run stopped partway is finished by another; a plain file with an answer its compressed one lacks is left beside it and named, and the command exits 1; the lab reads either file, so nothing is loaded again, but a version of wowperf without this command sees none of these streams once compressed, and would fetch those pulls again, whether this command wrote them or `lab provision`, `lab follow`, `lab references` or a page that fetches its night did, which write them compressed from the first; without `--yes` it only counts; run it while no other lab command is running; offline, spends nothing |
| `uv run wowperf lab purge [--boss ID] [--only here\|bucket] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes, the plans and the pages already written stay; then take the same kills, with every kill board's tables, back from the bucket where one is named, for everybody who reads it, and write there that they were purged, so that no export brings back what was fetched before, or say how many this machine's records say are left there; with `--only here` leave the bucket as it is, and with `--only bucket` this machine; except with `--only bucket`, the mirror of the shared base under `--data-dir` loses all it holds of other guilds, whatever the boss, and what an export that was stopped had written before sending it goes too; a bucket that does not answer, refuses or is wrongly set stops nothing here, and the command then says that the bucket may still hold them and exits 1, as it does once the rest is done where a schema version there cannot be read, and the same command finishes it; without `--yes` it only counts what would go, there too; for good, since a kill fetched again spends quota, and a night's or a raider's note that quotes the kills is then refused; offline but for the bucket, spends nothing |

The raid lab's `lab provision`, `lab follow`, `lab load`, `lab enemies`,
`lab night`, `lab plan` and `lab strat` also take a report URL or a bare report code; `lab boss`, `lab references` and
`lab reports` take an encounter id instead, and `lab boss` reads every report of ours that holds the boss, if any, and the kills of
other guilds `lab references` loaded for it; `lab player` takes a raider's name. `wowperf zones` finds
an encounter id from a boss's name or its raid's. `lab provision`, `lab follow` and
`lab load` file the report as one of ours, `lab provision --others` as another guild's, and
`lab load --all` each report on the side it was fetched for, and as ours where it is on both; `lab references` files each kill it draws
as another guild's; `lab enemies` leaves each pull on its side; `lab reports` files nothing and reads
nothing here; `lab night`, `lab plan`, `lab strat`, `lab boss` and `lab player` read only the lab's
bases, and beside them the notes for `lab player`, the strategies for `lab strat`, those and the plans
for `lab plan`, and all three for `lab night`; they file nothing, but for a night fetched, filed as one
of ours.
`lab provision`, `lab follow`, `lab references`, `lab reports` and `lab enemies` print their spend
broken down by operation, as does a page that fetches its night, `lab load` reads only the lab's raw
store, and none of `lab load`, `lab boss`, `lab query`, `lab export`, `lab compress` and `lab purge`
spends anything.
