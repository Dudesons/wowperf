# The raid lab during the raid: the page follows the night

**Status:** approved by the repository owner on 2026-12-25, with the points §2 left to them, and built the
same day (`docs/plans/2026-12-25-lab-follow-plan.md`). §10 says what it does and what it departs from. It
is not done until a real night has been followed (§8).

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`. It replaces that design's §7.5, and the
`--follow` of its §7.1; the plan puts a note at both places. Everything else there holds.

## 1. The question

The night page is written the next day. During the raid, the raid leader has the time between two
pulls to answer one question: what killed us just now, and what did those players still have?

That time is short. Measured offline on our five nights, from the end of a pull to the start of the
next one:

| Night | Pulls | Median pull | Median gap | Shortest gap |
| --- | --- | --- | --- | --- |
| 7 December (Coiled Altar) | 25 | 209 s | 98 s | 52 s |
| 16 December | 25 | 167 s | 87 s | 39 s |
| 17 December | 27 | 192 s | 70 s | 35 s |
| 21 December | 30 | 139 s | 48 s | 36 s |
| 23 December | 30 | 166 s | 71 s | 43 s |

The master design planned to look every two minutes. On every one of these nights, that would often
show a pull after the next one had begun.

## 2. Decisions

Taken while writing, for the owner to confirm by reading:

1. **A command of its own, `wowperf lab follow <report>`**, not `lab provision --follow`. It fetches,
   loads and writes the page, and `provision` writes no page.
2. **It looks every 15 seconds**, not every two minutes (§4.1). This costs 240 to 480 points an hour.
3. **The page opens on the last pull** (§5.1), in a form shown on a trial page.
4. **No verdict against the night before while the night goes on** (§5.2).
5. **The page reloads itself**, and never while someone is reading it (§5.3). The page's script gains
   one right it does not have today.
6. **The loop stops by itself** after an hour in which the report did not change (§4.5).

## 3. What was measured, and what is not known

### 3.1 The time one pull takes

Measured on 2026-12-25 on our stored nights and on a copy of the database. No request was sent.

| Step | Time | Read on |
| --- | --- | --- |
| Fetching a pull | 17 to 18 s in median, 9 to 25 s | the moments at which 112 pulls' answers were stored |
| Loading the whole night again, as `lab provision` does | 64 s for 30 pulls | one load |
| Loading one pull | 1.1 to 1.5 s | three pulls |
| Writing the page | 3.5 to 4.3 s up to 20 pulls, 6.4 s at 30 | seven pages |

Loading the whole night after each pull would take longer than the gap. Only the pull that ended is
loaded.

With one look every 15 seconds, the page is ready about 40 seconds after Warcraft Logs shows the end
of a pull, and 65 at worst: the look, the fetch, the three answers read afresh for the report, the
load, the page, the reload. **How long Warcraft Logs takes to show it is not known** (§3.3).

On a night like 21 December, then, the page arrives as the next pull starts. The fetch is the one
long step left: about 50 requests, one after the other. Sending several at once would shorten it, but
the client prices each request by the reading of the next (`wcl-api` skill, "Every query reports its
own cost"), and that needs them in order. This waits for the first followed night to say whether it
is worth the change.

### 3.2 How the log names a pull in progress

`ReportFight` has a Boolean `inProgress`. Its comment says that when it is false, the whole fight has
been uploaded. This was read on 2026-12-25 in a public copy of the schema
(`math280h/go-wcl`, `schema/schema.graphql`), **not** on the live one. The first step of the plan
checks it live, on a finished report, before any code reads it.

It cannot be added to `FIGHTS_QUERY`. The raw store answers a request only under its exact text, so
every report on disk would have to be fetched again. The loop has a query of its own, `LiveFights`,
which asks for `id`, `encounterID`, `keystoneLevel`, `startTime`, `endTime` and `inProgress`.

### 3.3 What only a live log can say

- how long after a pull ends the report shows it;
- whether a pull appears while it is being fought. A search engine's summary of a Warcraft Logs
  article says that uploading as the fight goes on needs a guild setting; their page refuses automated
  reading, so this is not verified;
- whether `inProgress` behaves as its comment says, and whether a pull's end can still move after it
  turned false;
- what `LiveFights` costs: 1 to 2.01 points, the price of the lightest query and that of `Fights`.

§4.2 is written so that none of these answers can produce a wrong page. They only move the delay and
the cost.

### 3.4 A trap already in the raw store

The aura tables, the talents and the report rankings are asked for by report and pull, without the
pull's end. A pull fetched before its end would keep aura tables cut short, and every later run would
read them from disk without a word: a defensive still up would read as faded.

No pull on disk is affected: the 137 pulls of ours were all fetched over the window the fight list
gives. But `lab provision` run during a raid would fall into it today. §4.3 closes it for both
commands.

## 4. The loop

### 4.1 One turn

1. Read the fight list with `LiveFights`.
2. Keep the boss pulls, those of `--boss` alone when it is given. Among them, find the ones to read
   (§4.2). With none, wait 15 seconds and start again.
3. Fetch them, oldest first, through `provision_report`, naming each. It reads the report's fights,
   abilities and actors afresh once, then only what the raw store lacks.
4. Load these pulls alone into the database.
5. Write the page of the boss of the last pull.

The first turn is no special case. Started late, or started again, the command finds every finished
pull the database lacks and reads them first, about 20 seconds each, saying how far it is.

A report with no boss pull yet is waited on: the link exists before the first pull.

> **Amended 2026-12-25, while building.** The report's three answers are read afresh once for the
> round, then each pull is fetched and loaded before the next is asked for (`refresh_report`,
> `provision_pull`, `load_into`), so that a night joined late and stopped halfway keeps what it read.
> `lab provision` goes through the same two functions. The page is written once, at the end of the round,
> and before a wait for the reset where one falls inside it (§4.4).

**The cost.** A pull costs about 61 points and its report's three answers 4. On 21 December, our
densest night at 14.6 pulls an hour, this makes 1,190 to 1,430 points an hour with the looks, of the
3,600. The reserve is kept as `provision` keeps it, and the loop looks no more while it waits for the
reset.

### 4.2 Which pulls are read

The database already holds each pull's start and end, so it is what the fight list is compared with.
No other state is kept: a loop stopped at any moment starts again from what is on disk.

| The fight list says | The database holds | The loop |
| --- | --- | --- |
| `inProgress` is true | anything | leaves the pull alone |
| the pull is over | nothing | reads it |
| the pull is over | the same start and end | does nothing |
| the pull is over | another start or end | waits until two looks in a row agree, then reads it whole again |

The last line is the net under §3.3. Were `inProgress` to turn false too early, or never to be true,
the loop would read a pull once too soon, see its end move, and read it again once it stands still.
The waste is a fetch or two, 61 points at most each, and the page is right once the pull is over. The
command says each time it happens.

> **Amended 2026-12-25, while building.** A look at which the pull was still in progress counts as one of
> the two that agree. And a pull is fetched over the window the *whole* fight list gives: were that list
> late on the live one, the pull would be loaded short. It is said, the next look waits a minute, and the
> pull is read again, three times in all; the third time, the line names the command that reads it later.
>
> The waste is a fetch or two where the end moves at every look. Where `inProgress` is never said and the log
> arrives in batches, each pause between two batches looks like an end: a simulated pull of five minutes was
> fetched whole 2 times for batches of 15 s, 10 for 30 s, 6 for 45 s and 5 for 60 s. Each is said, and the
> reserve bounds the whole.

### 4.3 A pull whose window moved is fetched whole

`provision_report` compares each pull on disk with the fight list. One stored over another window is
fetched again with nothing served from disk, and its answers replace the old ones rather than joining
them. This is offline until a pull has moved, so it costs nothing on any night we have.

> **Amended 2026-12-25, while building.** A pull whose window the store cannot give, for want of the one
> stream whose request says it, is fetched whole too: its aura tables may date from another window.

### 4.4 When something fails

A followed night must not stop on an error it can outlive.

| What happens | What the loop does |
| --- | --- |
| Warcraft Logs errs or times out, past the client's own retries | says so, waits a minute, looks again |
| The hourly budget is spent | waits for the reset, as `provision` does, and says until when |
| The database is open elsewhere | says so, waits a minute, tries again; no pull already fetched is fetched twice |
| A pull cannot be read three times in a row | leaves it out, names it and why, goes on with the others |
| A note the page reads breaks a rule | says why, as `lab night` does; the pulls are read all the same, and the page stays as it was until the note is mended |
| The credentials are refused, or the report is private | stops at once, with the message `provision` gives |

> **Amended 2026-12-25, while building.** Whatever stops a pull counts as one of its three tries, a disk or
> a database that refuses it included; a spent budget and a database that cannot be opened do not. An
> answer that is not the JSON asked for is an error of Warcraft Logs like another. The credentials and the
> private report stop the command at its first look alone: later, they are waited out like the first line.
>
> An answer whose shape nothing foresaw counts as a try too, and its line names the type of the error. It is
> on disk by then: were it to end the night, each new start would end at the same pull, and none after it
> would ever be read. At the look or at the page, an error nothing foresaw still ends the night (§4.5).
>
> A wait for the reset may last an hour. Before one, the page is written if anything read is not on it yet.
> One that fails there is said and tried again after the wait, which goes on: it costs the pull being read
> no try.

A database opened by a command of ours is held for the seconds of a load or of a page. A session that
wants to read it in between can, and `lab night` run by hand meanwhile may have to be run twice.

> **Amended 2026-12-25, while building.** `lab night` run by hand during a follow leaves the ordinary page,
> which no longer reloads. The next pull puts the followed one back on disk, and the page open in the
> browser has to be reloaded by hand once.

### 4.5 Stopping

Ctrl+C stops it, and so does an hour in which the report did not change: a loop forgotten overnight
would ask Warcraft Logs two thousand times for nothing. Either way the command writes each followed
boss's page a last time as `lab night` writes it, with its verdicts and without what §5 adds, then
prints what the night cost. The page left on disk is therefore the ordinary one.

A second Ctrl+C stops it without that last page. `lab night` then writes it.

> **Amended 2026-12-25, while building.** An error nothing foresaw gets the last pages too, before it goes
> on: a page left reloading would say for ever that the night goes on. One boss's page that fails holds up
> no other. The hour adds up the time between looks, a minute at most for each: a wait for the reset, or a
> machine that slept, says nothing of the report. A pull still shown in progress at the end is named, with
> the command that reads it.

## 5. The page while the night goes on

It is the night page, at the same address, with three differences.

### 5.1 « Le dernier pull »

A section right under the header, before everything else:

- one line: the pull's number, how it ended, the boss's health, its length, when it was lost and why;
- one row per death counted before the loss, in order: when and in which phase, who, to what, how
  fast, which defensive was ready and not pressed, and which was not touched all pull. The moment
  opens that death's card.

Each of these is on the page already, further down or behind the second tab, under the same words and
the same badges. The section computes nothing: it gathers what one pull says from the pull's row and
the cards of its deaths. A pull with no counted death says so. The last pull is the last the page
counts: one at another difficulty than the boss's first pull is left out, as it is today.

The trial page of 2026-12-25 shows it on our night of 23 December stopped at its twelfth pull.

What it leaves out: the eggs of that pull, which the eggs' section lists series by series, and the
boss's life against the kills, whose curve needs more than one pull to be read.

### 5.2 No verdict before the end

« Ce qui bouge » and « Ce qu'on travaillait » keep their figures and give « en cours » in place of a
verdict, with one sentence saying why.

A verdict says that chance alone rarely makes a gap this wide. That holds when one looks once. Looking
again after each of thirty pulls, over eighteen measures, chance will make such a gap at some point.
Tried on 23 December stopped at 1, 3, 5, 10 and 20 pulls, two verdicts appeared, a « moins bien » after
one pull and a « mieux » after ten. Neither was there at the next stop.

> **Amended 2026-12-25, while building.** The point that marks an ability in « Trop touchés, ou pas assez
> solides ? » is a verdict too, drawn from the same kind of test: it waits for the end as well, and the
> section says so. Its figures stay, and so do its maps, which say where and not how much. The measures
> file keeps the measures' verdicts. The contacts' rows lose their mark and their chance in it until the last
> page writes it again: a note is drafted from it once the night is over.

### 5.3 The page reloads itself

A page left open on a second screen must show the pull that just ended without a gesture. The page
reloads 15 seconds after the last movement of the mouse, key, touch or scroll, and every 15 seconds
while nobody touches it.

Tried on 2026-12-25 on the real page of 23 December: after a reload, the page is at the same height,
and a card opened from « Les morts » is still the one shown. An open tooltip or an unfolded detail
closes.

The page's script may today show, hide and position what is on the page, and rewrite its address. It
gains the right to reload it, on a followed page alone. It still fetches nothing: it asks the browser
to read the same file again. `CLAUDE.md` and `tests/lab/page_rules.py` say so, and the test holds that
no other page has it.

The page is written beside itself, then moved into place, so that no reload finds half a page. A move
that Windows refuses because the browser is reading the file is tried again.

## 6. Where the code goes

| File | What changes |
| --- | --- |
| `src/wowperf/adapters/wcl/queries.py` | `LIVE_FIGHTS_QUERY` |
| `src/wowperf/lab/follow.py`, a new file | what to read at each turn, as a pure function; the loop around it, with its clock, its waits and its messages given to it |
| `src/wowperf/lab/provision.py`, `raw_store.py` | §4.3 |
| `src/wowperf/lab/store.py` | a load of named pulls alone; the windows the database holds |
| `src/wowperf/lab/night.py` | the page written as followed or not, moved into place |
| `src/wowperf/lab/last_pull.py`, `pages/last_pull.html.j2`, `pages/follow.js`, new files | §5.1 and §5.3 |
| `src/wowperf/lab/opening_model.py`, `pages/opening.html.j2` | §5.2 |
| `src/wowperf/cli.py` | `lab follow <report> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]` |
| `CLAUDE.md`, the `wcl-api` skill, the master design | the command, the script's right, the field with the day it was checked live, the two notes |

The database's schema does not change, so nothing has to be loaded again.

`--boss` keeps the loop to the boss being progressed. Without it, a night that begins with bosses
already killed spends about 65 points on each of their pulls too.

## 7. Tests

- **Unit**: each line of §4.2's table, `inProgress` absent among them; a pull that moves twice; three
  failures in a row; the hour without change; the section's rows, a pull with no death, a kill.
- **Integration**, against the tests' fake API, which learns to show a night as it grows: a night of
  three pulls followed to its end; a pull shown in progress, then over; one whose end moves after it
  was read, whose aura tables must be the second ones; a 520, a 429, a locked database; a stop, and
  the ordinary page after it.
- **End to end**: `LiveFights` read live on a finished report, and one boss of one pull followed until
  nothing is left to read. About 65 points, estimated.

## 8. What proves it

**Before a raid, for free.** Our nights replayed from the raw store as though they were being logged,
the clock sped up: every pull shown in progress and then over, at its own hour. At the end, the
database's rows and the page must be those `lab load` and `lab night` give. How often each line of
§4.2 and §4.4 occurred is reported.

**Before a raid, if the owner agrees.** Any live log answers §3.3, a Mythic+ key included. A script
kept out of the repository reads the fight list every 15 seconds and writes down what it says; it
stores nothing else. Half an hour costs 120 to 240 points.

**During a raid.** One night followed to its end. For each pull are recorded: when it ended, when the
report showed it, when the page was ready, when the next pull started. The figure that matters is the
share of pulls whose page was ready before the next one. This design is not done until that night has
been played (`CLAUDE.md`, "A new judgement is not done until a live run has exercised it").

## 9. Left out

- **Finding the report by itself.** The link is given by hand. A field that lists our reports was
  verified live on 2026-12-24, so this can come later for little.
- **Requests sent together** (§3.1), until a followed night says that the fetch is too long.
- **Sharing the page during the raid.** It is a file on one machine. Only the owner sees it live.
- **A sound, a message, anything in the game.** An addon can read neither the log nor this page during
  a boss.
- **A note written during the raid.** It is the next day's work, on a night that is over.

## 10. Outcome, 2026-12-25

Built as designed, but for the notes dated the same day in §4 and §5. The whole offline suite passes: 5,813
tests, lint and types clean.

### 10.1 What was read live

- **`inProgress` exists and says false of a report that is over**: 35 fights of a finished report, false on
  each, never null. `LiveFights` cost 1.00 point, the lower of §3.3's two figures.
- **The end-to-end test passed twice**, before the last corrections of the loop and of the client and after
  them: a finished report's two fight lists give the same windows, one boss of one pull was fetched, loaded and
  shown, and a second run asked for the fight list and nothing else. 25 and 26 s, and the same 42 answers
  stored. The hourly counter moved by 50.46 points of 3,600, then by 67.37, with the opening read, where §7
  estimated 65. What made the second dearer is not known: the counter also moves with any other command on the
  same credentials.

### 10.2 The night of 23 December, replayed as though it were being logged

The raw store answered in Warcraft Logs' place, cut at the hour it was by then. The clock jumped over the loop's
waits, and counted its own work at its real length. Two figures are assumed: the log shows a moment 10 s after
the game, and a request takes 0.35 s.

| Replay | Pulls | Times each was read | Page ready after the pull's end | Before the next pull |
| --- | --- | --- | --- | --- |
| live, from an empty database | 27 | 1 | 48 s in median, 34 to 59 | 25 of 27, 24 s to spare in median |
| live, over the whole database, to the night's last pull | 3 | 1 | 49 s, 45 to 67 | 2 of 2 |
| `inProgress` never said | 3 | 2 | 63 s, 59 to 70 | 3 of 3 |
| an outage, two spent budgets, a database held open | 3 | 1 | after the two resets | 0 of 3 |

The browser then takes up to 15 s to read the page again. Over the four replays, 3,194,549 rows were compared
with the owner's database, and none differs. The page left behind by the second is the one `lab night` writes,
byte for byte.

**Which lines were reached.** Every line of §4.2, the last by the third replay alone: each of its three pulls was
read while it was being fought, said to be short, and read again once its end stood still. Of §4.4, the first
three by the fourth replay. A pull left out after three tries, a note that breaks a rule and a private report
are reached by the tests alone, and so are a whole fight list late on the live one and an answer that is not
JSON, an answer whose shape nothing foresaw, and a page written before a wait for the reset: in the fourth
replay the budget is spent before anything was read.

**What the replay could not show.** It served the finished report's lists of actors and abilities from the first
look. On a live report they grow, and the database's `actors` table may then lack one that joined after the
last pull was read; `lab load` completes it. In a probe where one add joined late, the table held 13 rows after
the follow and 14 after `lab load`, and the page was the same.

### 10.3 What the page was seen to do

Looked at on the last pull of 23 December, at 1,280 and 390 pixels wide, in both themes: the last pull and its
deaths fit without scrolling sideways, « en cours » stands in every verdict's place, and no ability is marked.

One thing is lost at each reload: a choice made in « Les morts » among the filters goes back to all the deaths,
since the page's address holds the card and not the filters. The reload waits for 15 s without a gesture.

### 10.4 What is left as it is

- With Warcraft Logs down for good, the night ends after about two and a half hours rather than one: each
  failed look waits out the client's own retries, and counts for a minute.
- A database held open from the start, or a budget refused for ever, never ends the loop. It asks for nothing,
  or for three requests every two hours.
- A pull that cannot be read *and* whose end still moves gets three tries for each window. This needs a log
  that never says a pull is in progress.
- A Ctrl+C in the instant between a pull's load and the noting of its boss leaves that boss without its last
  page; one during the very first creation of the database leaves a file to delete.
- A mistake of ours in reading a pull no longer ends the night: were it to hit every pull, each would be said
  and left out, three tries apiece.
- The page is written before the waits of the loop, not before those of the client: refused, a request waits
  half a minute, then for the reset, before the loop hears of it.
- The spend is read off the hourly counter, which every command on the same credentials moves: the line the
  command closes with says so. A night ended by an error prints none, as with the other commands.

### 10.5 What still waits

One real night followed to its end (§8), which alone answers §3.3. It should also say how the end of a pull
moves while it is being uploaded, at every look or in batches (§4.2), and whether a kill's report rankings are
complete the moment its end stands still: they are read once, with the pull.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-follow` plan (pull request #110): "Conflicts found"

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **§4.1 fetches « through `provision_report` » and loads the pulls after.** Joined late, thirty pulls would be fetched before the first is loaded, and a stop in between would lose the loads. `provision_report` is cut in two, `refresh_report` for the report's three answers and `provision_pull` for one pull, and the loop calls both itself: the answers once per round, then each pull fetched and loaded before the next. The page is still written once, after the round.
2. **§4.4 waits out an error, and stops at once on refused credentials or a private report.** The same error can be either. Until a first look succeeds, an outage (the network, or a 5xx) is waited out and anything else stops the command. After it, everything is waited out: a report that was readable a minute ago is not private for good.
3. **« Three times in a row » (§4.4).** Counted per pull and per window, so a pull whose end moves starts again from none. A pull that failed is read after those that did not, so that it holds up no other. A read that succeeds counts too: should the two fight lists ever disagree on where a pull ends, it is read three times, not for ever.
4. **The hour without change (§4.5) is told by the looks, not by the clock.** Reading many pulls, or waiting for the reset, can last more than an hour and says nothing of the report. An hour of looks that all fail does end the night: nothing tells it from a night that is over. A database open elsewhere never does, since no look is made meanwhile and none is paid for.
5. **« The page of the boss of the last pull » (§4.1)** is that of the last pull the database holds: the very last may still be in progress, or have been left out.
6. **« What the night cost » (§4.5) is told without a closing quota reading.** `lab provision` ends on one, and at a spent budget it would wait for the reset after a Ctrl+C. The command adds up what its own queries reported, which leaves the last one out, and says so.
7. **Verdicts are what « Ce qui bouge » groups its rows by (§5.2).** With none, the rows keep their order and lose their group titles, and the method loses its paragraph on verdicts.
8. **A Ctrl+C while DuckDB runs a query** reaches Python as a bare `RuntimeError("Query interrupted")`, seen on 2026-12-25, after the load's transaction was rolled back. `ctrl_c` turns it back into what it is.
9. **`lab provision` gains §4.3 as well**, as §3.4 asks. On a report already on disk whose pulls did not move, it fetches what it fetched before.
