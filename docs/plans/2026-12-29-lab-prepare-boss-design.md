# The raid lab prepares a boss before our first pull of it

**Status:** approved by the owner on 2026-12-29, with the three choices of section 10 as they were proposed, and built the
same day: the draw is pull request #173, the page #176. The end-to-end test passed live on 2026-12-29; no draw has been
made yet for a boss we were about to pull.

**Amends:** `2026-12-21-lab-references-design.md` §4, "with no night of ours at the boss, the command refuses", and the
first line of its §4, for that case alone. A boss we have pulled is drawn exactly as today.

Every figure of section 2 was read on 2026-12-29, offline, from the lab's base and the kill boards the raw store kept
of earlier draws. Nothing was fetched.

## 1. What is wrong today

The lab reads our pulls against the kills of other guilds nearest our item level. Those kills can only be drawn once
we have pulled the boss: `wowperf lab references` starts from our latest night at it, and refuses without one.

- **The first night has no comparison**, on the evening it would teach the most.
- **The draw costs most of an hour of quota**, on that same evening, beside the night itself being fetched.
- **Nothing can be read before the first pull**: neither a page, nor a question asked by `lab query` for the raid's
  strategies.

The base is not what stands in the way. It holds any number of bosses at once, each row under its boss, and the shared
bucket names the bosses of each report. One base and one bucket for every boss stay as they are, for a night can hold
several bosses: two of our eight do.

Done when a boss we have never pulled can be drawn and read, and the first night at it opens with its comparison.

## 2. Measured: a starting point that is a little off

Without a night at the boss, the draw has to start from another item level than the one we will have there. Two
questions follow.

**How far off would it be?** Our nights, by their median item level, in Mythic:

| Night | Boss | Item level |
| --- | --- | --- |
| 7 Dec | The Coiled Altar | 334.60 |
| 9 Dec | The Coiled Altar | 334.70 |
| 9 Dec | Ula'tek, first night | 335.20 |
| 10 Dec | Nymrissa Wavecaller | 334.92 |
| 10 to 23 Dec | Ula'tek, six nights | 335.20 to 335.45 |

Drawn from our night before it, Ula'tek would have started from 334.60, or 0.60 below its first night.

**What does that change?** Which kills are drawn, almost entirely; what they say, little.

| Level drawn at | Of the 50 nearest 335.20, still chosen | Median length of the 50 | Median deaths |
| --- | --- | --- | --- |
| 334.60 | 0 | 598 s | 6 |
| 334.70 | 0 | 597 s | 6 |
| 334.92 | 0 | 597 s | 5 |
| 335.20 | 50 | 591 s | 4 |
| 335.45 | 2 | 592 s | 4 |
| 336.20 | 0 | 590 s | 3 |

The board is dense there: 1,368 candidates between 332.00 and 337.95, and the 50 nearest within 0.15 of us.
Fifty of them drawn at random have a median length between 591 and 596 s, 95 times in 100. Of the 107 kills loaded, the
50 lowest and the 50 highest open each phase at the same second, within 0.1 s.

Two rules come from this.

1. **A draw made from another boss's night is good enough to compare with.** It is not the one our own night would
   give, and it does not have to be.
2. **A second draw, once we have pulled the boss, is not free.** The 50 of 335.20 share none with those of 334.70 or
   334.92, so all 50 would be fetched, for figures this close. It is worth its quota when our item level has really
   moved, not after the first night.

**What this does not show.** One boss, one difficulty, and three figures: length, deaths, and when phases open. A
bracket's board stops at its 1,000 fastest kills, and the one from 335 up is full, so part of the six seconds between
334.70 and 335.20 may be slower kills the board does not show. The damage and the cooldowns were not compared: the
kills loaded span half an item level only. Over a jump of several levels, as at the start of a season, nothing here
applies.

## 3. The starting point

Where we have pulled the boss at the difficulty, nothing changes: our latest night there is the point.

Where we have not, the point is **our latest night at that difficulty, whatever its bosses**:

- its item level is the median, over all its pulls at that difficulty, of each pull's mean, as today;
- its raid size is the size most of those pulls had, as today;
- the difficulty defaults to that of our latest pull of any boss.

Two refusals remain, before any request:

- no pull of ours at that difficulty: the message lists the difficulties the lab holds, and proposes `--difficulty`;
- no pull of ours at all: the message names `lab provision`, as today.

**`--item-level X`** replaces the level alone, for a raid that expects to be better geared on the day; the size still
comes from our night. It is refused where we have already pulled the boss at the difficulty: the pages choose their
kills around our night there, so kills drawn elsewhere would be paid for and never shown.

Two other starting points were set aside. Asking for the level every time makes the owner look up a figure the lab
holds. Taking the middle of the board needs no night of ours, but compares us with guilds that are not at our level,
which the references design rules out (its §2, decision 2).

## 4. What the draw says before it spends

An encounter id is a number typed by hand, and a wrong one fetches fifty kills of another boss. The kill board's
answer already carries the boss's name, and the draw knows what is on the disk. So once the board is read, and before
any kill is fetched, the command prints on stderr:

- the boss's name, its difficulty, and the starting point with where it comes from: our night at the boss, our latest
  night elsewhere, or the level given;
- how many of the chosen kills are already here and how many are to be fetched whole, a kill whose files do not say when
  it ended among them, and, where kills of the boss are already loaded, how far from the point the `--count` nearest of
  those sit;
- where the point lies outside the board's item levels, that it does, and, at a boss we have not pulled there, that
  `--item-level` sets another: at one we have, the command refuses it (section 3).

It asks nothing and does not stop: Ctrl+C is there, and every kill already fetched is kept. The same lines are printed
for a boss we have pulled, where the second is what tells a useful draw from a wasted one.

The board itself costs about one point a page, 20 pages a bracket, and does not wait for `--reserve`, as today.

## 5. The page of a boss we have not pulled

`wowperf lab boss <encounter>` refused such a boss. Where kills of it are loaded, it writes the same file,
`boss-<encounter>-<difficulty>.html`, with the kills alone, under the title « Comment les autres le tuent ».

It opens on what was read: how many kills, their item levels, the days they were made on, the patch, and the starting
point. Then, each beside the fastest quarter of the same kills:

1. **Le tempo**: when each phase opens, how long it lasts, how long the kill takes.
2. **Les adds**: each type, wave by wave, when it comes and how fast it dies.
3. **Les dégâts** by target and by phase.
4. **Les morts**: how many a kill, what kills, and when each ability does.
5. **Les cooldowns de raid**: each moment most of the kills answer with one, how many do, and with which.

The first four are the section « Face aux kills de notre niveau » without our column, from the rows and the code it
has. The fifth takes the moments from `moments_of`, which reads the kills alone already; it says what others press and
when, never what we should.

- **The kills are chosen as everywhere else**: same boss, difficulty, size and partition, one per guild, the 50
  nearest the point of section 3. The command takes `--item-level` for that reason, under the same rule.
- **Below three kills** the page is not written, and the command says how many there are and names `lab references`.
- **The tooltips** of spells and monsters are read on the kills, since we have no pull to read them on. A boss with no
  file has no sentence, as today.
- **A mechanic draws nothing there**: its sections set our pulls beside the kills.
- **No guild, server or player is named**, and every figure keeps its badge.
- **It disappears by itself**: from our first pull on, the command writes the boss's usual page, under the same name.

## 6. What our first night then finds

Nothing to build. The night page, the page rewritten by `lab follow` after each pull, and a raider's page all choose
among the kills loaded, around that night's own item level. Those drawn in advance are there, and the boss page
already states their item levels beside ours. A test holds it (section 8).

## 7. What it costs, and what it holds

- **Quota:** 47 points a kill when it was last measured, on 2026-12-21, before the lab asked for buffs, debuffs on
  enemies and casters' places; so a little more today, and some 2,500 points for 50 out of 3,600 an hour. The live run
  measures it again. `--count` is there to draw fewer, and the page needs three.
- **Too early, there is nothing to draw.** A boss nobody has killed has an empty board. In the first weeks of a raid
  the few kills are of guilds better geared than us, and the page's head shows it.
- **A Heroic board** may hold few kills at our size, and the draw then reads bracket after bracket, as it does today.
- **The store holds more of other guilds' kills**, still for our own comparison. `lab purge --boss` removes them, on
  the machine and in the bucket. A plain `lab export` would send them, as any other: nothing changes to the rule that
  none leaves before the owner has read RPGLogs' terms.
- **The base's shape does not change**, nor does `SCHEMA_VERSION`.

## 8. Tests

Offline, on synthetic nights and boards:

- the point: our night at the boss when there is one, although a later night exists elsewhere; our latest night
  otherwise, over all its bosses, at the difficulty asked and never at another; each refusal, with no request made;
- `--item-level`: it replaces the level and not the size, is refused at a boss we have pulled at the difficulty, but not
  at one pulled at another difficulty alone, and is refused before any request where no kill can sit around it: zero, a
  negative, or no number;
- the lines of section 4: printed before the first kill is asked for, with each of the three origins, and with no
  guild, server or player;
- the page: each of its five parts; three kills, the fewest it is written from, whose fastest quarter is one; below
  three; a boss with no file; no name of theirs; the rules every page of the lab is held to (`tests/lab/page_rules.py`);
- the hand-over: kills drawn from another boss's night, then a first night at the boss, whose page compares with them.

Live, with the owner's word, since both spend quota:

- the end-to-end test draws three kills, the fewest a page needs, of a boss its base holds no pull of, and writes its
  page;
- one real draw at the next boss we mean to pull. It is what proves the feature: how many kills the board offers, how
  far they sit from us, what each part of the page shows, and what it cost.

## 9. Delivery

Two pull requests, one after the other, never stacked.

1. **The draw**: sections 3, 4 and 6. A boss can then be prepared, and asked about with `lab query`.
2. **The page**: section 5.

**Not in scope:**

- the timeline of the damage read on the kills alone. It would show the heavy blows before our first pull, and is the
  natural next step once the page has been used;
- the list of who had a defensive up at each peak, whose rule for keeping a peak asks for pulls of ours;
- drawing several bosses in one command, or on a schedule;
- a filter by boss for an officer's mirror of the shared base, until its size is a nuisance.

## 10. Decided by the owner on 2026-12-29

1. **The starting point** without a night at the boss: our latest night at the difficulty, or `--item-level`
   (section 3).
2. **The page's five parts** (section 5). The raid cooldowns are the one that asks for new drawing; the other four
   exist.
3. **How many kills in advance**: 50, as for any draw; `--count` draws fewer.

## 11. What its plans settled

The draw is pull request #173, the page #176.

**The draw**

- **An item level is a number above zero**, or both commands refuse it before any request: zero would have paid for
  fifty kills of the lowest geared.
- **"Already here" counts the kills that need no whole fetch.** One lacking a single stream is asked for that stream.

**The page**

- **The moments of the raid cooldowns are found on the kills nearest us alone**, by the night page's own rule. The
  fastest quarter is read at the same moments, and what is pressed is counted over the nearest kills, five cooldowns at
  most.
- **A moment's hours start from its phase's median opening**, over the kills that reached it, then its own seconds.
- **A share is of the kills that reached the phase**, which each cell names beside it.
- **When an ability kills** is the median instant of its deaths. The row of the rest has none: it would be a median over
  abilities that share nothing. The boss page shows no such instant, and its bytes were compared before and after.
- **Waves are matched by their number**, as on the boss page, and the page says so: at a boss whose adds do not come at
  set times, one wave can be read at an earlier instant than the wave before it. Ten kills of a boss we have not pulled
  showed it.
- **Our first night may be read against these very kills.** It chooses among those loaded, around its own level: with
  no other draw and the same raid size, they are the same unless more than fifty suited.
- **The tooltips read the kills chosen, not every kill loaded.** A boss read for falls is known by its kills, each
  loaded under its boss's rule.
- **A refusal says both things**: the bosses we did pull, then how many kills are missing and the command that draws
  them, with `--item-level` where one was given. The page names that same command.

**Seen on real kills**, offline, on 2026-12-29: in a copy of the base without our pulls of Ula'tek, 50 kills gave four
phases, nine waves of its first add and ten moments of raid cooldowns; ten kills of Kith'ix, which we have never
pulled, gave a page too. No name of a player, a server or a report was found on either.

**Seen live**, on 2026-12-29: the end-to-end test drew three kills of Ula'tek from a night elsewhere and wrote their page.
It spent 254 points for our wipe, the board and the three kills, ten minutes long each. That is more a kill than the 47 of
section 7, by how much the test does not separate: fifty kills of so long a fight may take most of the 3,600 points of an
hour, and `--count` draws fewer.
