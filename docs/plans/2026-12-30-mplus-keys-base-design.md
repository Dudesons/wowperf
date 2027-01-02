# A base of Mythic+ keys: a player's own, and two samples to set them beside

**Status:** agreed with the owner on 2026-12-30. Section 2 holds what they decided, and section 13 the choices made
while writing, which they accepted the same day. Section 8.1, the note, was agreed on 2027-01-02. Slices 1 to 3
are built; slice 4 is not.

**Answers** issue #88, "follow our own keys over time", and the part of issue #89 that asks who a key is compared with.

**Amends** `2026-12-19-raid-lab-design.md` §4.3, where DuckDB is imported under the lab only. It also widens, for this
component, the rule of `CLAUDE.md` against a corpus of other players' logs (section 9). `CLAUDE.md` and the rules change
with the pull requests that build this, not before.

## 1. What is wrong today

- **The Mythic+ side has no memory.** `wowperf character` reads one recent key per dungeon and writes its page again
  each time. Nothing says whether a player moved between two weeks.
- **What was fetched ages badly.** The cache files an answer under a hash of its query. Of the 33 keys analysed on the
  owner's machine, 18 still load offline. 13 are stopped by a query whose text changed since, and 2 have no fight list
  in that cache.
- **A key is only ever set beside the best.** `analyze` reads the first page of two world boards: the first hundred
  players of a specialisation, for a player who may be the two-thousandth.
- **References leave after a day.** Comparing again next week pays for them again, and with other players.

Done when a player's keys are kept, can be asked any question offline, and can be read beside players of their own level
and beside the best at the same key.

## 2. What the owner decided, 2026-12-30

1. **A base apart from the raid's**, in a file of its own.
2. **It keeps reference runs**, not only the player's keys. The first recommendation was to keep none; the owner decided
   otherwise, knowing what the terms say (section 9).
3. **Two samples of references**: players at an equivalent level, and much stronger ones.
4. **"Much stronger" means the best of the board at the same key level**, not higher keys. The conditions are then the
   same, so a gap speaks of the player.
5. **Somebody else may ask to have their runs analysed**, at any time.
6. **A bucket is never required.** Whether one is used depends on the user's own setup.
7. **Ten players a sample**, of the character's specialisation and from ten different keys. Five, the core's sample, would
   cost half as much, and let one unusual player weigh more.

## 3. What was measured

Live, on 2026-12-30, with the project's client: about 200 points. The boards' behaviour is recorded in the `wcl-api`
skill, `references/mythic-plus.md`.

**How deep a board goes.** `characterRankings` answers 100 rows a page and 20 pages at most: 2,000 rows for one dungeon,
key level and specialisation, at about 1 point a page. That is not enough worldwide:

| Board, one tank specialisation, +19 | Score of its last reachable row | Reaches the owner's best there |
| --- | --- | --- |
| World, first dungeon | 474.9 | no, by a few tenths |
| Europe, first dungeon | 470.2 | yes |
| Europe, second dungeon | 319.0, among the untimed keys | yes |

A board can be cut by region, and not by realm: "Zone does not support server rankings". Between 56 and 89 rows in a
hundred carry a public log.

**One draw, on the second dungeon.** Finding the page of the player's score and reading its neighbours, with the first
page of the world board, took 6 requests and 5 to 6 points. The ten nearest rows with a log sat within 0.01 of the
player's score; the probe did not take the player's own row out.

**Two samples that differ.** Three keys of each were read whole:

| | Nearest our score | Best of the board |
| --- | --- | --- |
| Length of the key, ten rows | 27.6 min | 20.3 to 21.5 min |
| Item level of the player | 327, 330, 331 | 334, 335, 338 |
| Deaths in the party of five | 3, 6, 9 | 1, 2, 2 |
| Points to read it whole | 31.8, 33.3, 25.0 | 24.6, 24.4, 26.7 |

The mean is 27.6 points a key, of which 3.8 are the healing windows before each death.

**Room on disk.** 11.7 MB a key as JSON, 0.7 MB under gzip.

**Speed is not the reason for a base.** 18 keys replay from the cache in 2.8 s, and two questions asked of them in SQL
and in Python gave the same answers, in milliseconds either way. The base is for keeping a history and for asking what
nobody wrote a command for.

**Not measured:** a board of a specialisation few people play, a region other than Europe, how many old reports are
archived and refuse to be read, and the price of the damage table of section 5.

## 4. Where it goes

A component, `src/wowperf/keys/`, run as `wowperf keys`, beside the lab. **Neither imports the other**, and the core
imports neither, `cli.py` apart.

What both need moves out of the lab into `src/wowperf/storage/`, with no change of behaviour:

| Part | Today | What moves |
| --- | --- | --- |
| Tables, rows and views declared by name | `lab/database.py` | whole: it already names no table |
| Opening a base, waiting for the file, refusing another version | `lab/store.py` | the mechanism; each component gives its tables and its version |
| The raw store | `lab/raw_store.py` | the files, gzip and replay; "ours" and "others" stay the lab's |
| The reserve, the ceiling in points, `--ask` | `lab/provision.py`, `lab/ceiling.py` | the mechanism; each component gives its own estimates |
| One `SELECT`, shut off from the disk and the network | `lab/query.py` | the mechanism |

The bucket's code stays in the lab until slice 4 needs it.

**One seam in the core.** A raid fight is assembled by `assemble_encounter`, a function that takes any source of answers;
a key is assembled inside `WclRunRepository._load`. That assembly becomes `assemble_run`, on the same pattern. The
repository passes the API behind its cache, `keys` passes its raw store, and both get the same `LoadedRun`.

**Python judges one key, SQL reads across keys**, as in the lab. The findings and the measures of a key come from the
core's analysers and comparisons, unchanged. None is written again in SQL.

Rejected:
- **The lab's own base.** Its schema has one version for everything: 11 in ten days, each a reload
  of every pull kept, 411 today. On Windows a load shuts every other program out of the file. The base
  is shared with the raid's officers, who have no use for one player's keys. And a "pull" is a boss fight there, a pack of a dungeon here.
- **A folder inside the lab.** The lab is about a raid: its sides, its bosses and its pages. Keys would bend each of them.
- **`analyze` reading a base in place of its cache.** It would gain nothing a reader sees.

## 5. What is kept

Everything sits under `keys-data/`, which git ignores: the raw answers, the base, and the file of people.

**The raw store**, `raw/<report>/<fight>/<stream>.json.gz`. A key is stored **once**, whoever it is there for: it says
nothing of who. Two guests in one party, or a guest who is also a reference, cost one key.

**People**, `people.toml`, written by the commands and readable by hand: each character followed, by region, realm and
name, `mine` or `guest`, with the day they were added.

**Draws**, `raw/boards/`: each board page read for a draw, with its date. They say why a key is a reference: for whom,
for which dungeon and level, in which sample.

> **Settled otherwise by slice 2** (section 15): the draws are one file, `samples.json`, and no page is kept.

**The base**, `keys.duckdb`, rebuilt from those three without the network:

| Tables | Hold |
| --- | --- |
| `keys` | dungeon, zone, level, affixes, time, chests, forces, absolute start |
| `packs` | each pull of the key: its enemies, its bounds, its place, whether it is a boss |
| `players` | name and realm, class, specialisation, role, item level, talents, stats |
| Event tables | casts, hits taken, deaths, resurrections, enemies' casts and deaths, interrupts |
| `buff_bands`, `debuff_bands` | who had what, and who put it on which enemy |
| `damage_by_ability` | each player's damage by ability, from the key's damage table |
| `findings`, `measures` | what the core judged of the key, and each compared figure with its median and range |
| `people`, `reference_keys` | who is followed; which key stands in which sample, for which draw |

> **Added by slice 3** (section 15): `measured`, what each compared figure was measured from.

The damage of a key is kept by ability and not hit by hit: hit by hit is 36 of the lab's 52 million rows.

**When a query's text changes.** The lab asks such a stream again. That is not enough here, since a guest's or a
stranger's report may be archived or gone. So an answer already stored is replaced only once the new one is in hand, and
a query may name the earlier texts its reader still accepts. A key left without a stream is loaded without it and named,
unless the stream is one the key cannot be read without.

**When a report grows.** A report's fight list can gain fights, or see one's bounds move, while its log is still being
uploaded. Pull request #203, open as this is written, settles when the core asks for the list again. The base follows the same rule and does not
copy it: a key whose bounds moved since it was stored is fetched again, and the command says so.

## 6. The commands

| Command | Does | Spends |
| --- | --- | --- |
| `wowperf keys add <character-url> [--guest] [--level N]... [--ask] [--max-points N]` | Keeps a character's ranked keys that have a public log | yes |
| `wowperf keys references <character-url> [--count N] [--ask] [--max-points N]` | Draws and keeps the two samples for that character | yes |
| `wowperf keys page <character-url>` | Writes the character's page | no |
| `wowperf keys query [<sql>]` | Answers one `SELECT` over the base | no |
| `wowperf keys load` | Rebuilds the base from the raw store | no |
| `wowperf keys purge [--references] [--character <character-url>] [--yes]` | Removes references, or one guest; only counts without `--yes` | no |

- **`keys add` keeps the highest level the character finished in each dungeon and the one below**, newest first, the rule
  `wowperf character` already follows. The owner has 172 ranked keys this season, of which 23 are at +18 or +19: all of
  them would cost close to 5,000 points. `--level` names others.
- **A key already there is not paid for again**, unless its bounds moved (section 5). A command stopped
  partway goes on from there when it is run again.
- **Both spending commands leave the hourly reserve** the lab leaves, 720 points of 3,600, and print what they spent by
  operation. `--ask` says what it would cost and stops.
- `analyze` and `character` stay as they are, and read nothing here.

## 7. The two samples

For each dungeon, the point of departure is the character's best key with a public log. Both samples are drawn at **that
dungeon, that key level and that specialisation**, ten players each.

**A sample is not a party.** A Mythic+ party is five people. A sample is ten players of the character's own
specialisation, each taken from a different key, with four other people around them who are not compared.

**At their level.** The board of the character's region, searched for the page that holds their score by halving, then
read on either side. Rows are taken by distance in score, rounded to a tenth. Ties are many, so they go to the key played
nearest in time to the character's, which keeps the patch and the gear close.

**The best.** The first rows of the world board.

In both:
- one key per player, and never the character themself, nor a key they were in;
- a row with no public log, or whose report cannot be read, is passed over and counted;
- where the region's board stops above the character's score, the nearest reachable rows are not passed off as equals:
  the sample is said to be missing, and why.

> **Settled by slice 2** (section 15): the board is asked for rows with a public log alone, so none is passed over for
> that.

**A sample is redrawn when the character's best key in a dungeon changes level**, and not each week, so that two pages
written a month apart are read against the same players. The page says when each sample was drawn.

**What an equal score means.** `playerscore` says how high and how fast the party's key was. It does not say that two
players play equally well. The page says so, and shows the item level of each sample beside the character's: it is on no
board, and is known only once a key is loaded.

**What it costs.** Eight dungeons, two samples of ten: 160 keys. At the 27.6 points measured, about 4,400. A reference
needs no healing windows, which only our own death cards read: about 3,800 without them. The reserve leaves 2,880 points
an hour, so a full draw runs into a second hour of quota for one specialisation. `--count 5`
halves it, and fits in one.

> **Measured by slice 2** (section 15): 26.7 points a reference, about 4,300 for a full draw.

## 8. The page

One page for one character, for them to read. It names no teammate and no reference player.

1. **Where their keys stand.** For each measure, the character's keys one by one, over the range and the median of each
   sample. The measures are the core's: casts on bosses and on packs, buffs, debuffs, deaths, interrupts, stats and
   talents, by the rules of `domain/comparison/`, each with its badge.
2. **What changed.** The same measures in the order the keys were played.
3. **What was not read**: samples missing or under three keys, dungeons without a public log.

> **Settled by slice 3** (section 15): one drawing serves parts 1 and 2, and talents are a code and not a measure.

**The page gives no verdict on progress of its own accord.** The unit is the key, and a player has few. The owner's
sixteen keys were cut at the day they received advice, six before and ten after: 5 abilities of 24 moved at one chance
in ten, where luck alone gives 2.4. The lab measured the same on its nights (issue #91). So a change is judged only on
the points **written in the note before the keys were played**. Everything else is drawn and not judged.

A comparison between two key levels follows the core's rule: one level apart at most, and said.

### 8.1 The note

Agreed with the owner on 2027-01-02, once they had read the page and chosen three points.

**A file a note**, `keys-data/notes/<region>-<realm>-<name>/<zone>-<specialisation>-<day>.toml`, by the rules of every
note (`domain/report/note.py`): a headline, a summary, points to work on, no figure of its own. No command writes one.
The page opens on the latest of its season and its specialisation. **The day is in the file's name** because it divides
the keys: those played up to that day are before the note, the others after. A point added later is another note. Nothing
checks that the file was not changed since.

**A figure is the page's own**: `{buff.195181}` is the "Toi" of that measure beside the best, `{buff.195181:best}` and
`{buff.195181:level}` the "Eux" of each sample.

**A point is judged once, on the first eight keys counted after the note.** Until then the page says how many there are.
Judged again after each key, a point would end by coming out clear by luck.

- **What is judged is the gap to the median of the `best` sample**, in the key's own dungeon, so that a dungeon where
  everybody is lower does not count against the character. The best, and not the nearest in score, because the gap to
  them is the wider one: on the owner's keys, Death's Caress closed up to the nearest would be seen one time in two.
- **The keys of both sides are dealt at random**, as the lab deals its pulls, and the change of the mean gap stands where
  at most 5 deals in 100 make one as large. The lab says 10; three points judged together would be wrong more often.
- **Better is nearer to the best**, whichever side the character was on. Where the gap went to their other side, the
  distance decides, by the same deals, and "not clear" is said where that is neither nearer nor further.
- **Eight keys counted before the note too**, or there is no verdict. That happens when the character climbs: a dungeon's
  samples are drawn again at the new level, and a key more than one level under is no longer read beside them. One level
  up takes the keys of the level below the old best, two levels up every old one.
- **A draft is shown and not judged**: its points are not agreed yet.

Why eight: a rough trial on the owner's twenty keys, drawn from with replacement. Over eight keys, a gap closed whole was
seen 98 times in 100 or more, and one half closed between 56 and 59 times in 100. So "not clear" does not say that
nothing changed, and the page says so.

**A guest's notes leave with them.**

## 9. Other players' logs

The project's reading of the RPGLogs terms (`wcl-api`, "Terms of service", read 2026-09-03) is that §5d prohibits building
databases and keeping permanent copies, with no line between local and served use. They could not be read again on
2026-12-30: the site refuses automated readers. **Keeping reference keys goes against that reading, by the owner's
decision of 2026-12-30**, as the lab's kills do by theirs of 2026-12-19. What bounds it:

- **The purge ships with the first reference**, in the same slice, and not at the end.
- **It removes what is there for that reason alone.** A key that is also the owner's or a guest's stays, and is no longer
  a reference.
- **References serve one season.** When a character's keys move to another zone, `keys references` names those of the old
  one and the command that removes them.
- **A guest can be removed whole**: their name, their draws, and every key nobody else needs.
- **Nothing leaves the machine by default.**
- §2c still binds: one API client, never several credentials.

The core's rule does not move: `analyze` and `character` still keep a reference for a day.

## 10. The bucket, for whoever wants one

With no bucket set, every command of section 6 works, and none mentions a bucket. That is the ordinary case.

Slice 4 adds `wowperf keys export` for a user who names one, in a setting of its own: the raid's bucket is never taken by
default, since its readers are the officers. It sends the user's own keys. Guests and references go only when asked for
by name. It is built when somebody needs it.

## 11. Slices

Each has its plan, is built test first, and is done only once it has run on real keys.

| # | Slice | Done when |
| --- | --- | --- |
| 1 | **The keys.** `storage/` taken out of the lab, `assemble_run`, the raw store, the base, `keys add`, `load` and `query`, and a guest's removal. | The owner's keys are kept, a guest's too, and a question over all of them is answered offline |
| 2 | **The two samples.** `keys references` and its purge. | Both samples are drawn for one character, the purge removes them, and how often a sample came up short is reported |
| 3 | **The page.** | The owner reads it on their own keys, and how often each state occurs is reported |
| 4 | **The bucket.** | Built only on request |

Slice 1 is two pull requests: the move out of the lab, where every file of the lab's pages keeps the same bytes; then the
keys.

## 12. Tests

- **Boundaries:** `tests/test_boundaries.py` lets DuckDB into `lab`, `keys` and `storage`, forbids `lab` and `keys` to
  import each other, and `storage` to import either.
- **The seam:** `assemble_run` and the repository's `load` build the same `LoadedRun` from the same answers.
- **The draw**, on hand-made boards: a score in the middle, above the first row, under the last; ties; rows with no log;
  a player ranked twice; the character among the rows.
- **The purge:** a key held for two reasons survives the removal of one.
- **Every table** is read back from a small base built in the test. Test data uses the sanctioned names only.
- **Live:** one key added, one sample of three drawn, both removed.

## 13. Choices made while writing, accepted by the owner on 2026-12-30

1. **`keys add` takes the top level and the one below**, and not the 172 keys.
2. **A sample is kept until the character's level changes**, so that progress is read against the same players.
3. **No verdict on progress outside the note's points** (section 8.1).
4. **The page is in French**, as the lab's are, since the people who will ask are the owner's own circle. The language of
   the core's pages stays open in issue #99.

## 14. Left out

- Keys abandoned before the end: the rankings do not list them, and the core refuses them.
- Higher keys as a third sample (section 2, decision 4).
- The party's route as a subject of its own: `analyze` reads it, against the fastest runs.
- Class resources (issue #90), which would be new measures for both.
- Following a character without being asked: a command is run by hand.

## 15. What its plans settled

**Slice 1**, planned and built on 2026-12-30, in two pull requests: #207, the move out of the lab, then the keys. The
live test kept one real key and removed it, for 53 points, the zone and the rankings included.

**What is kept**

- **`people.toml` names each character's keys too**, by zone: nothing in the raw store says who a key is for. The base has
  a table for it, `people_keys`. The file is written whole by the commands, so it is read strictly: what was read as
  nothing would be erased.
- **Two more tables.** `healing` holds what landed on a player before each death, which the core reads.
  `missing_streams` names what a key was loaded without, so that an empty table is not read as nothing having happened.
- **The party's damage by ability is one table of the API**, at 2.17 points, and not one per player.
- **An answer under an older query text stays until the whole key is fetched again** (section 5), but for a key whose log
  grew: its older answers describe a window the report no longer gives, and go with the first new ones. No query names an
  earlier text yet: the first whose text changes will.

**The commands**

- **`keys add` keeps keys of any specialisation**, and takes `--zone` where the address names none.
- **A report that can no longer be asked for** is read from the fight list kept, and that is said: a guest's archived
  report is what section 5 keeps answers for.
- **A stopped key is completed by the same command only while it is among the character's highest.** Afterwards
  `--level N` completes it, as the messages say. Going back to every key by itself would spend points `--ask` does not
  announce.
- **A stream the API refuses ends that key's fetch for the run.** The key is loaded if what is there can be read, with
  its gap named, and the next run asks for the rest.
- **An answer that breaks its reader leaves out its key and no other.** It is named with its folder, and nothing is
  deleted by the program, since the fault may be in our own code.
- **`keys add`, `load` and `purge` run one at a time over a data folder**, by a lock the system frees when the program
  ends, however it ends. A purge during an add brought the guest back.

**The removal** (section 9) goes base, raw answers, name, so that a base that cannot be opened refuses before anything is
gone, and the same command finishes one that was stopped. The base is written afresh: deleted rows stayed readable in
DuckDB's file. The lab's purge did so already, and the two now share `storage/rewriting.py`.

**Slice 2**, planned and built from 2026-12-30 to 2026-12-31, in one pull request, #209.

**What is kept**

- **The draws are one file, `samples.json`, and not board pages under `raw/boards/`** (section 5). A page does not say
  which of its rows were taken, and it names a hundred players for the ten kept. The file names each sample's character,
  dungeon, key level and specialisation, how many players were wanted, how many could not be read, why one is missing,
  and each player by their row on the board and the day they were drawn. It is written before a key is fetched, so no
  key is ever here for nobody.
- **The base says how much of a sample it holds.** `samples` counts the players named and, apart, those whose key is
  loaded: a full draw takes hours of quota, and a median over two players of ten must not read as one over ten. A
  view, `reference_runs`, holds the loaded ones.
- **The table `measures` waits for slice 3**, whose page decides what it compares.
- **`keystone_time_ms` is explained where it is read.** It is the official time, the penalties of deaths included, and
  not the dungeon's limit. `keys query --schema` says it.

**The draw**

- **The board is asked for rows with a public log alone** (`leaderboard: LogsOnly`). Section 7 passed the others over and
  counted them; there are none left to count, and the 2,000 rows a board gives at most reach further down. The 1 to 4
  rows in 100 that name no player are passed over uncounted.
- **"Best key" is the highest score, among the keys kept.** A +18 done in time scores above a +19 done over time. Where a
  better key with a log is not kept, the command says so and names `keys add`.
- **The character must be followed already**: `keys add` first. Their class is read from the base, since the rankings
  give a number and not a name. A run draws for one specialisation, `--spec`, by default the one most of the
  character's kept keys are in.
- **A sample is completed around the score it was drawn at.** A larger `--count` adds players to it, and a smaller one
  takes nobody out. A character whose score moves at the same level is still read against the same players. A sample
  that holds nobody is drawn around the score of the day.
- **When the level changes, the old sample goes once the new one's board is read**, from the base, the raw answers and
  the file, in that order. A dungeon whose board was not reached keeps its old sample whole. Another season's samples
  stay until they are purged, and the command names them.
- **A player gives their place to the next of the board only where Warcraft Logs refused their key**, or where its first
  answers cannot be read. A key the base already holds is never replaced by a draw, whatever fails, and one our own
  reader breaks on is kept and named: the reviews of this slice found that a fault of ours could otherwise have deleted
  every reference already paid for.
- **A draw that is stopped keeps what it drew**, under a ceiling or by an error, and the same command goes on from there.
- **A key logged twice** is told by a start within a minute and a length within 200 ms. It is a precaution: none was
  seen in 1,992 rows of the boards.

**The removal** (section 9): `keys purge --references` takes `--character` and `--zone`, and follows the zone of the
character's address, so that one character's samples, or one season's, go alone. It says how many samples go beside the
keys, and refuses a choice that matches none.

**What it costs.** A reference costs 26.7 points, measured over 30, and not 23.8 (section 7). A full draw of 160 keys
costs about 4,300, its board pages included, and runs into a second hour of quota.

**What the live runs showed.** On a private copy of real keys, 16 samples of two players: 15 whole, and one missing
since the board of its region stops above the character's score. The 30 references were each found in their party, at
the dungeon, the level and the specialisation asked for, for 861 points. A second run fetched nothing. The purge gave
back the 20 keys there were before. On the final code, three runs under a ceiling of 45 points went on from one
another without paying for a filled sample's board twice. The ten-player samples were
drawn on 2026-12-31, on the owner's word: 150 keys for 4,283 points, 15 samples of 16 whole, and one missing since the
board of its region stops above the character's score.

**Slice 3**, the page, planned and built from 2026-12-31 to 2027-01-01, in one pull request, #210. Its note
came after, below.

**The figures**

- **They are a table, `measures`, filled by a load** and not computed by the page: the answers of a key take about 0.3 s
  to read, and a page would read 170 of them. `keys query` asks it too. The base goes to schema 3, so it is rebuilt once:
  `keys.duckdb` deleted by hand, then `keys load`, offline.
- **A second table, `measured`, records what each was measured from.** A load measures again only what changed, and what
  an unreadable answer left out is tried again at every load, and named until it is read.
- **A cast the sample makes and the character does not is a figure too.** The core's page lists those apart; here they
  are at 0: counted where the character cast it elsewhere in that key, drawn and not counted where they did nowhere,
  since the log does not say whether they had it. The core gives them through `unpressed_measures`.
- **Five figures of the whole key are measured here**, since no comparison of the core holds them: the character's deaths
  and the party's, interrupts, item level, and the length, which is there only where every key is of one level.
- **Talents are not a measure**: Warcraft Logs gives them as one code. The page gives, per dungeon, the code shared by the
  most players of the `best` sample, how many play it, and whether it is the character's.
- **Enemy forces are not compared.** On real keys done in time the count reached stays under the count required, so the
  field does not say what its name says.

**What is counted, and what is set in front**

- **The page reads the range, and not the core's verdict**, which says `level` for nearly every buff. The verdict only
  says what is not judged.
- **A key is counted on a cast, a buff or a debuff only where eight players in ten have it.** The range is over those who
  have it alone, and for a cast three times at least, so with few of them it says nothing of the sample. On the owner's
  keys, casts that fewer than eight players had put 89 keys of 244 under the range, and the others 175 of 1,197.
- **The size of a sample is who was measured beside that key**, and not how many of its keys the base holds: the log does
  not always identify the player, and a key may no longer be read.
- **What is set in front is a rule, said on the page**: out of the range on one same side in half of the counted keys at
  least, over five or more, beside either sample. The others are folded, none is left out, and what is counted nowhere
  is in three places by why.
- **"Toi" and "Eux" are medians over the counted keys**, so that they speak of the same keys as the count beside them.

**The page**

- **One drawing serves parts 1 and 2 of section 8.** A row a measure, a strip a sample, a column a key in the order
  played: where a key stands and what changed are read in the same place, against the same scale.
- **What was not read is on each key's own line**, with why. A dungeon without a public log is not on the page: the base
  knows only the keys kept, and `keys add` counts the others.
- **A dungeon goes by the board's name.** A log may name it after its bosses.
- **A character has one file**, whatever the season or the specialisation: the page is written again offline at will.
- **The note, and the points judged from it, are a pull request of their own**, since its points name measures the owner
  had to read first.

**What the real keys showed.** On a private copy of real keys, 20 of one character's beside 150 of their
samples, a whole load took five to eight minutes on a busy machine, left no key out and made 4,186 measures; a load of
nothing took 0.1 s. Of 40 comparisons 38 were read, and 2 were `too_few`, their sample holding nobody. 11 measures were
set in front by the rule, out of 145 casts, buffs and debuffs; 20 more were `too_few` and 25 `theirs_alone`. A cast at 0
occurred 55 times, 14 of them counted. Six states never occurred, and only tests show them: `other_spec`,
`unknown_spec`, `no_sample`, `too_far`, `unread` and `Family.unjudged`. They are kept because each says why a figure is
not there, where saying nothing would read as nothing to see. Nor was any key loaded without its auras or its debuffs. The live
tests passed on 2027-01-01: one real key, two samples of three drawn around it, its page, which names none of their
players nor of its party, then the purge.

**Known then, and put right since.** Where the report of a key had grown, a `keys references` stopped before its load
left that key's older rows in the base until `keys load`, and so did a `keys add` for a key it had not chosen. The base
now records which answers each key was loaded from (`loaded_from`, schema 4), and the next of either command loads again
every key whose answers on disk are others. A key stopped partway keeps its older rows until it is whole.

**The note** (section 8.1), planned and built on 2027-01-02, in one pull request.

- **What a note names a measure by is its family, then its ability's id or its name** (`MeasureRow.key`). The page's
  tooltips go by the same key.
- **Each figure of a note opens the keys it is the median of**: the core's `Piece` carries the side it was named from.
- **The deals are the lab's**, moved to `domain/chance.py` with their number and their seed: the lab's verdicts are the
  same, on random measures of every unit.
- **A gap that went past the best is judged by its distance.** The first rule looked at the direction alone, and said
  "better" of a character who went from just under the best to far above them. The gaps since the note are mirrored onto
  the side they came from and dealt again. Where no distance stands out, the page says "not clear" and that the gap
  changed side.
- **A verdict is not kept**, so it can move when a climb or an older key changes what is counted: `.claude/rules/keys.md`
  lists when. Keeping it would take a file the program writes beside one the character does.
- **A missing base beside raw answers names `keys load`**, which costs nothing. It named `keys add`, which spends quota.

**What the real keys showed.** On the same private copy, a note of three points dated at each day a key was played: too
few keys before it 15 times, waiting 15, not clear 7, worse 4, better 1. Over all 157 measures of the page, at the four
days that leave eight keys on either side: too few before 306 times, not clear 258, better 22, worse 16, waiting 14, and
not clear for having changed side 12. Every outcome occurs, a draft included. These dates are in the past, so none of
those verdicts is one: the points were chosen from the same keys.
