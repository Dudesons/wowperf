# The lab's pages read the bases first, and Warcraft Logs for a missing night

**Status:** agreed to by the owner on 2026-12-30, every choice of section 10 included. Built:
sections 4 and 5 by pull request #198, section 6 by the one that deleted its plan. What the build settled against this
text is under "What its plans settled".

**Amends:** `2026-12-28-lab-shared-base-design.md` §5, where `lab query` alone reads the shared base; and the rule that
the lab's pages are offline and spend nothing, stated in `CLAUDE.md`, `.claude/rules/lab.md`, `README.md` and the
skills that draft a note. `lab boss` still spends nothing, but may read the bucket. Those texts change with the pull
requests that build this, not before.

The figures of section 2 were measured on 2026-12-29 and 2026-12-30, on the owner's machine.

## 1. What is wrong today

An officer can ask the shared base any question with `lab query`, and cannot draw one page from it. Every page opens
`lab-data/lab.duckdb` and nothing else. To write the page of a night the raid has already shared, an officer fetches
that night, the two before it and fifty kills from Warcraft Logs again: about 9,000 points, so three to four hours of
one person's quota, for rows that sit in the bucket.

Done when `wowperf lab night <report>` writes the page on a machine that holds nothing but the settings of the bucket
and a Warcraft Logs client, spending nothing where the raid has shared the night, and the points of that one night
where it has not.

## 2. What the trial measured

The night of 23 December (30 pulls) and one raider's page of it, on the owner's base at schema 11, with the mirror of
the bucket already on the disk.

| Read from | Night page | Raider's page | Measures, against the local base's |
| --- | --- | --- | --- |
| The local base, as today | 15.2 s | 6.0 s | |
| The mirror alone | 27.1 s | 18.2 s | the same file |
| Both: that night from the local base, all else from the mirror | 29.9 s | 20.2 s | the same file |

The pages differed by one line at most, and only in the order of rows that tie: names of the night's timeline, and
panels of two monsters on the raider's page. Two queries lack a last sort key.

**Not measured:** a fetch followed by a page; the boss page, the plan and the strategy page over the mirror; the first
fetch of a whole mirror, kills included, from the bucket. That mirror holds about 539 MB.

What Warcraft Logs asks, by the lab's own estimates (`ceiling.py`): 70 points for a pull of ours, 6 a minute of fight
and 2 more for a kill. A night of 30 pulls is 2,100 points, under the 2,880 an hour leaves once the reserve is kept.

## 3. The order

Every command that draws from the base follows it: `lab night`, `lab player`, `lab boss`, `lab plan` and `lab strat`.

1. **The local base alone**, where it holds what the page needs (section 4). Nothing leaves the machine.
2. **The local and the shared base read as one** (section 5), where it does not and a bucket is named.
3. **Warcraft Logs, for the night asked for alone** (section 6), where neither base holds it. The night is loaded into
   the local base, and the page is then drawn by step 1 or 2.

The command says on stderr which bases answered, and what it fetched. Everything else it prints stays as it is.

`--source local|bucket` keeps to one base, as for `lab query`: `local` is today's command, offline, and `bucket` leaves
the local base out. **A source that is named never fetches a night**: it refuses as today. That is also how to be sure
of spending nothing.

## 4. When the local base is enough

| Command | It holds |
| --- | --- |
| `lab night`, `lab plan` | the report as ours, and enough kills to compare the night with, by the lab's own rule (`ReferenceChoice.drawn`) |
| `lab strat` | the report as ours: the page reads no kill |
| `lab player` | a pull of that raider, at `--boss` and on `--night` where given, and enough kills for that night |
| `lab boss` | enough kills around the point the page starts from |

On the owner's machine this is what holds today, so nothing changes there: no request, no added time.

Two consequences, both said rather than hidden:

- **The local base may lack a night the shared one has**, and still be enough: an earlier night of the comparison, or
  a raider's latest one. Where a bucket is named, the command says that the local base answered alone, as `lab query`
  does, and `--source bucket` asks the other.
- **With no bucket named**, a base without kills is still what the page is drawn from, as today. The command then adds
  the `lab references` command that would fetch them.

## 5. The two bases read as one

A connection in memory, as a mirror's is, where each table is the union of the mirror's files and of the local base,
attached to read alone. The code's own views and functions are then made over it. No page's query changes.

- **A report that is ours on either side comes whole from one side**, never pull by pull: two versions of one of our
  nights are never mixed. It is taken where it is ours before another guild's, then where it holds the most pulls, then
  from the local base.
- **A report that is another guild's on both sides is read pull by pull**: every pull the local base holds, and from
  the shared one those the local base lacks, so that a guild's kills at two bosses are both seen where each side holds
  one. The names of its abilities, kept by report, are the local ones, then the shared ones of the abilities the local
  base has no name for. A kill held on both sides is a reference where either drew it, by the local row first. The
  shared files of these reports are read once as the two are opened, for their pulls and their references, and those of
  a report with nothing to add are not read again.
- **The kill boards' tables belong to no report.** `guild_first_kills` keeps each guild's oldest kill over the two, which
  is what the table means; `partitions` keeps one name for each partition, the shared one's first.
- **A mechanic's tables written by another version of it are left out**, on the local side as the mirror already does
  on the other. The page then counts those pulls as unread.
- **A local base of another schema version is refused**, with the message of today.
- **The mirror is brought up to date first**, exactly as for `lab query`, and its folder is read inside
  `reading_mirror`, so that a damaged file is said the same way.
- **The local base is held while the page is read**, as today. A load waits for it, up to the minute it waits now.

What the raid leader writes is in neither base: notes, plans and strategies are read from the folders beside the local
base, wherever the rows come from. An officer without them gets the page without its note. Sharing them is a design of
its own (section 9).

**Where the shared base cannot be read** (no answer and no mirror kept, a revoked token, no export at this schema
version), the page is drawn from the local base if the night is there, and the command says why the other was left out.
If the night is not there, the command stops with the reason. It does not fetch: the night may well be in the bucket,
and two thousand points are not the price of a dropped connection. `lab provision` remains for whoever wants it anyway.

## 6. The night asked for, fetched

Only where a report is named: always for `lab night`, `lab plan` and `lab strat`, for `lab player` with `--night`, and
never for `lab boss`, which names none. Only where neither base holds that report.

The command reads the report's fight list and its actors, a few points, then says how many pulls there are, how many
are already on the disk, and what the others should cost. Then it fetches the night's boss pulls and loads them, by the
code of `lab provision`, the hourly reserve included: a night too long for what is left of the hour waits for the reset
and says so. One stopped partway goes on from there when the same command is run again. It ends by printing what was
spent, broken down by operation.

**Every refusal that can be made before paying is made before paying**, on that first reading:

- the report holds no boss fight, or several bosses and no `--boss`, or not the one named, where today's messages list
  what it holds;
- the raider `lab player` names is not among its players;
- `lab strat` has no strategy to read the night against, or `lab plan` already has a plan for it;
- **none of its players is known as one of ours**, by name, where the bases hold any night of ours. `lab provision`
  takes its reader's word that a report is ours. Here the fetch comes of itself, and a wrong link would spend a night's
  points and file strangers among our nights, where they would become "our latest night". The message names
  `lab provision`, which still takes it.

A report held as another guild's is not fetched either: it is there, and it is not ours.

**What is never fetched of itself:** the kills, the nights before, and the pulls missing from a night held in part. The
page is drawn without them, and the command says which command brings them. Otherwise a page could cost 9,000 points
without a word asked.

| Case | Points |
| --- | --- |
| The night is in either base | 0 |
| Neither has it, 30 pulls | about 2,100 |
| No bucket, nothing held, and everything wanted, as the 23 December page is | about 9,000, by `lab provision` and `lab references`, as today |

## 7. Where it goes in the code

- **One new module, `src/wowperf/lab/bases.py`**, opens what a page reads: the local base, the mirror, or both. It
  decides by section 4 and says which it opened. It asks nothing of Warcraft Logs.
- **The five writers take the connection they are given**, and the folder the notes, plans and strategies lie in, in
  place of the path of a base. Each opens the base at one point today, so this moves one line of each. `lab follow`
  goes on giving them the local base: it writes there what it reads.
- **`cli.py` composes**: it opens, and where the night is missing, fetches and opens again. The five commands share one
  function for it.
- **The two queries of section 2 gain their last sort key**, so that the same rows give the same file whichever
  base they come from.

## 8. How it is checked

Test first, each test seen failing before its code.

- **The same page from every source.** On a small lab built by the test and exported to a folder, each of the five
  commands writes the same bytes from the local base, from the mirror, and from the two with the night on one side
  only.
- **One of our nights, one side:** more pulls in the mirror, more in the local base, as many in both; ours on one side
  and another guild's on the other.
- **Another guild's report, both sides:** a kill at one boss here and at another there, the same kill on both, one drawn
  on one side alone, a mechanic's tables of another version on either. No row twice in any table, and no shared file
  read for a report with nothing to add.
- **When the local base is enough:** the shared one is not touched. Seen by a bucket that fails when it is asked.
- **Each refusal of section 6** spends no more than the first reading, counted on the requests sent.
- **Never paid for:** a bucket that does not answer or refuses, a source that is named, a night held in part.
- **Live, on the real bucket and Warcraft Logs**, in an empty `--data-dir`: a page of a shared night, for no point; then
  a short report of ours that the bucket lacks, fetched and drawn. The end-to-end test of the second is run on the
  owner's word, since it spends quota.

## 9. What is left out

- **The notes, plans and strategies in the bucket.** They are the raid leader's words about real people, which the
  export leaves out on purpose. To be decided apart.
- **An export after the fetch.** The night fetched is in the local base alone until whoever exports runs `lab export`.
- **`lab query`.** It keeps its one source at a time.
- **The Mythic+ and raid pages of the core** (`analyze`, `raid`, `progression`, `night`, `character`). They read no
  base: Warcraft Logs answers them, through their own cache on the disk.
- **The season's progression page** the owner has in `out/lab/`. A script outside this repository's commands writes it;
  it can follow this order the day it becomes a command.
- **A faster page over the mirror.** Thirty seconds is twice today's time, and a hundredth of a fetch.

## 10. The choices

1. **The night asked for is fetched without asking**, its cost said first. Agreed.
2. **The kills and the nights before are never fetched of themselves.** Agreed.
3. **`--source` keeps to one base.** A source that is named never fetches a night. Agreed.
4. **Every page of the lab follows the order**, `lab plan` and `lab strat` included. Agreed.
5. **Nothing is paid where the shared base did not answer** (section 5). Agreed. An older mirror kept on
   the disk changes nothing to it: the page may be drawn from that mirror, and nothing is fetched.
6. **A report with none of our raiders is refused before it is paid for** (section 6). Agreed.
7. **Another guild's report held on both sides is read pull by pull** (section 5). Agreed on 2026-12-30, after a review
   found that a guild's kill at a second boss could go unseen.

## 11. Delivery

Two pull requests, one after the other, never stacked.

1. **The two bases**: sections 4 and 5, for the five commands. An officer draws any shared night for no point.
2. **The fetch**: section 6.

## What its plans settled

- **The writers keep the path of the base and take a connection beside it**, where section 7 had them take the
  connection and the folder: the calls of the tests and `lab follow` stay as they were.
- **One request reads the fight list and the actors**, the first reading of section 6.
- **A bucket that does not answer pays for nothing even where an older mirror is kept and read**: the night may have been
  shared since. So does one that refuses the key, or holds nothing at this schema version.
- **A night is fetched only where no pull of its report is held**, on either side.
- **`lab night` and `lab plan` refuse before paying what they would refuse to draw**: a night two plans of raid cooldowns
  bind, and for `lab plan` one that a validated plan or a strategy already binds. The page and the first reading go by the
  same rule and the same sentence.
- **`lab player --night` with no `--boss` is not refused** on a report of several bosses: that page refuses none.
- **A report the raw store holds as another guild's alone is refused** before any request, though no base holds it.
- **A night fetched while it is still being logged is not completed by a page.** The command names the `lab provision`
  that reads the pulls logged since.
- **Left as it is:** a note or a plan file that cannot be read is said after the fetch. The night is loaded by then, and
  the page costs nothing once the file is mended.

Tried on 2026-12-30, on the night of 23 December:

- **The fetch**, in a folder that held the night's raw answers but for one short pull, with no base and no bucket: that
  pull alone was fetched, 62 answers for 91.89 points, the report's lists included, and the page came in 2 min 10. The
  same command again spent nothing and wrote the same bytes. Of the 39 tables that name a report, 38 held the same rows
  as the owner's base; `enemy_positions` held more, from a stream the owner's copy of that pull was stored without.
- **A shared night**, in an empty folder with the bucket's settings and no Warcraft Logs key: 90 s the first time, for a
  mirror of 554 MB, then 32 s. The page and its measures are the bytes the owner's base gives.
- **Not tried:** a whole night fetched, and `tests/e2e/test_lab_missing_night_e2e.py`, which reads a short report of one
  boss. The shortest night the owner's base holds has 25 pulls.
