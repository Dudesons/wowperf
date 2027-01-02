---
paths:
  - "src/wowperf/keys/**/*"
  - "src/wowperf/storage/**/*"
  - "tests/keys/**/*"
  - "tests/storage/**/*"
---

# The base of Mythic+ keys, in detail

`CLAUDE.md` holds the component's invariants, under "The keys component", and the row of each command. What it shares
with the lab, `src/wowperf/storage/`, is described in `.claude/rules/lab.md`, "What it shares with any base".

A **party** is the five people of a key. A **sample** is players a comparison draws on. Never "group" for either.

## What is kept

Everything is under `keys-data/`, which git ignores, and the base is rebuilt from the rest without the network.

- **The raw answers**, `raw/<report>/<fight>/<stream>.json.gz`, with the report's own lists under `raw/<report>/` and,
  at the root of `raw/`, what the game says of itself (its affixes). A key is stored once, and nothing there says who it
  is for.
- **`people.toml`** (`people.py`): each character followed, by region, realm and name, `mine` or `guest`, the day they
  were added, and the keys kept for them by zone. The commands write it whole, so a comment left in it goes. What the
  file holds is read whole or refused with the reason: an unknown name, a field of another type, a character twice. Read
  as nothing, it would be erased by the next write. It is written before a key is fetched and after one is removed: no
  command leaves a key here for nobody, which only a change to the file by hand does.
- **`samples.json`** (`samples.py`): which players each character is compared with, and their keys: whose sample, at
  which dungeon, key level and specialisation, how many were wanted, how many could not be read, why the board
  gave no more where it is known, and each player by their row on the board and the day they were drawn. Written by the
  program alone, whole, and read as strictly as the file of people. No page of a board is kept: it names a hundred
  players for the ten taken.
- **`keys.duckdb`** (`tables.py`). One schema version: a change to a table, or to what fills it, raises
  `SCHEMA_VERSION`, and a base of another version is refused with the command that rebuilds it. A key that is not loaded
  has no row in `runs` nor in `reference_runs`: `loaded`, in the table `samples`, counts the players whose key is, and a
  median over a sample is read against it. What the table `measures` holds is below, "The page".

`keys add` and `keys references`, but for `--ask`, `keys load` and `keys purge --yes` run one at a time over a data
folder: each holds a lock of the operating system on `keys.lock` there (`alone.py`), which goes with the program however
it ends, and another is refused while it does.

## How a key is read

`read_key` (`streams.py`) asks for every stream of one key through whatever source it is given, and is the one list of
them: `keys add` runs it over the API and records what it asks for, `keys load` runs it over the raw answers. The core's
part is `assemble_run`, which `analyze` runs too, so a key reads here as it reads on the core's page. Beside it: the
aura tables, the debuffs on enemies, and the party's damage by ability, asked for in one table: its `sources` stop at
five, which is a whole party.

A key here to be compared with, and for nobody followed, is not asked for its healing, which only the cards of one's own
deaths read (`unhealed`, `fetch_keys`), by either command. `missing_streams` names it and no command complains of it.
`keys add` asks for it the day the key is kept for itself.

A stream in `DONE_WITHOUT`, the auras, the debuffs and the damage by ability may be missing: the key is loaded without
it and `missing_streams` names it, so that an empty table is not read as nothing having happened. A key without the
game's affixes names its own by their ids. Any other missing stream leaves the key out, named.

An answer that breaks its reader leaves its key out too, at the fetch and at the load, named with the error, and the
others go on (`UNREADABLE`, `streams.py`). It stays stored, so it does so on every run: the message names the folder of
the key's answers, to set aside and never to delete, and what fetching them again costs, as a possibility, since the
fault may be in our own code (`why`). Nothing is deleted by the program, but by `keys purge` and in two cases ("The two
samples", below): the key of a sample's player refused before the base ever held it, and the keys of samples that a
change of key level replaces.

**What a fetch leads to loading is told from the disk** (`keys_to_load`, `load.py`), by `keys add` and `keys references`
alike: every key whose answers are not those its rows were read from, or that has no rows. So a run stopped at any point
before its load commits, or a fetch that failed, leaves nothing to remember: the next of either command that gets to its
load loads what it left, whoever the key is for. The base keeps a stamp of each key's answers in `loaded_from`, the
name, size and time of each file (`stamp`, `raw.py`): none is opened, so a run with nothing to load stays fast. A copy
of `keys-data/` that gives its files another time has every key loaded again, once. `keys add` also loads again the keys
it chose. Left out are those left under a ceiling, and one that neither the base, nor `people.toml`, nor `samples.json`
holds.

There, a key that cannot be read, as one stopped partway, or that lacks a stream its rows were read with, keeps the
rows and the stamp the base had of it, and is named at each run until it is whole (`LoadSummary.outdated`); one the base
does not hold is left out, and named. `keys load` fills the base from nothing, so what it cannot read is out of it.

**A query whose text changes** is asked again, and what was stored under the older text goes only once the whole key is
in hand (`Recording.commit`): a guest's report may be archived by then. A reader that still accepts an older text names
it in `RawFiles`' `earlier`.

`keys add` asks for a report's fight list again until it is final, by the core's own rule (`growing_report.is_final`).
A list that cannot be asked for, as of a report archived or gone, is the one kept, and that is said. A key whose bounds
moved, whoever it is kept for, is fetched whole again, and said. A key asks for its resurrections first: that request
says over which window the key is fetched, so that one stopped partway goes on from there. The new answers of a key
fetched whole again replace the old ones as soon as any is committed.

`keys add` goes back only to the keys it chooses, below, and to those of their reports whose bounds moved. A key stopped
partway that is no longer among its character's highest is completed by `--level N`, as the messages on what a key
lacks say (`COMPLETED_BY`, `raw.py`).

## What is chosen

`choose_keys`: the highest level of each dungeon and the one below, whatever the specialisation, or the levels of
`--level`; only ranked keys with a public log, newest first, once each. Those without one are counted.

Who a character is in a key is told by their name in its party, and by their realm where two share it; `actor_id` is
NULL in `people_keys` where neither tells.

The findings are the core's own, by `analyse`, each with its badge. A key's findings are those of the code and the
data files when it was last loaded, and `keys load` renews them all. None is written again in SQL, and a figure read
through `keys query` is exploratory.

## The two samples

`keys references` (`references.py`) draws, for each dungeon and one specialisation, from the character's **best key
among those kept**: the highest score, not the highest level, since a key over time scores under one of a lower level
done in time. A better one that is not kept is said. Both samples are at that dungeon, that level, that
specialisation.

- `level`: the board of the character's region (`board.py`). The page their score falls on is found by halving, then
  pages are read on either side while one may hold a row as near as the last one wanted. Rows go by distance in score,
  to a tenth, and ties, which are many, to the key played nearest in time to theirs. At the end of the last page only
  the rows above their score can be read.
- `best`: the first rows of the world's board.

The board is asked for rows with a public log alone (`leaderboard: LogsOnly`), and its 20 pages are 2,000 keys: a
character under the last of them has no `level` sample, and `missing` says so. The last rows it gives are better keys
than theirs, not equal ones.

`usable` (`draw.py`) takes one key a player and one player a key, never the character, nor a key they were in: told by
its report and fight, and by its start within a minute, since another of the party may have logged it. A key logged
twice, by two of its players, is told by a start within a minute and a length within 200 ms: a precaution, never seen
needed in 1,992 rows. A row that names no player or no log is passed over; one without another field that is read stops
the board, named with the field. A sample that ends with nobody says why in `missing`.

**A sample stays as it was drawn** until the character's best key in that dungeon changes level. The same command then
draws again, and removes the players of the old level once the new board is read; where the level went down, it says so,
and whether that is for want of a public log. Until then it only completes: a sample stopped partway, or asked for with
a larger `--count`, around the score its players were drawn at. A smaller `--count` takes nobody out of it, nor lowers
what it wanted. One that holds nobody is drawn around the score of today, for the `--count` of today. Each zone has
samples of its own (`Sample.slot`): they stand side by side until `keys purge --references --zone` takes some, and a run
says which other zones have samples here, with the command that would remove them. The file is written before a key is
fetched, as `people.toml` is.

**A run stopped at the boards keeps what it drew** (`draw`). A ceiling goes on to the end of the run: the samples drawn
are written, fetched as far as it allows and loaded, and a ceiling that would read the other boards is named. An error
writes them too, then ends the run. Either way a sample whose board was not read stays as it was, at its old level. A
sample the file does not hold is read first: one that came up short reads its board at every run, and would keep the
others from ever being drawn under the same ceiling.

**A key the base holds is never replaced nor removed by a draw**, whatever fails: it stays in its sample, with its rows
and its answers, and is named with why. Only `keys purge` or a change of level takes it.

**A player whose key was refused before the base held it** (`WclError`, or `IngestError` over an answer of this run or
with nothing of the key on disk, unless the network kept the report's list from being asked for: `Fetched.refused`)
gives their place to the next of the board, is not drawn again in that run, and is counted (`unreadable`), in both
samples where both hold them. Once more are lost than are wanted, no more are drawn. What was fetched of the key goes,
unless somebody else needs it, and only then does `samples.json` stop naming it. The other way round, a run stopped in
between would leave another player's log that no purge finds.

**A key that failed otherwise** stays in its sample with its answers too, and is named with why: an error of the
network, a damaged file, an answer that breaks our own reader or one it refuses on the disk say nothing of the key. So
is another key of the same report that was fetched again since its bounds moved, and failed. A board that cannot be read
again stops the run there: what was fetched is loaded, and the next run goes on.

## What it costs

About 30 points a key (`KEY_POINTS`), and 10 for the opening quota read, the zone and the rankings, asked for afresh at
every `keys add`, `--ask` included. Each run that fetches asks again for the fight list of every report among its keys
that is not final yet, one request a report. Under `--max-points` a key that does not fit in what is left is left for
another run. 8 points are kept in hand there, so a new key needs about 38 left: a ceiling of about 52 for a first key
(`FIRST_KEY_CEILING`). Where a run under a ceiling fetches nothing, it says about which ceiling would fetch a key. A low
ceiling is not refused, since it can finish a key stopped partway. In what `--ask` says, a key stopped partway counts as
here, and so does one whose log has grown since it was fetched, which is fetched whole: neither is in the price.

A reference costs about 27 points (`REFERENCE_POINTS`), 26.7 over 30 real ones on 2026-12-30. Its sample's board costs
about 3 more (`BOARD_POINTS`), and every board is read before the first key: over eight dungeons, two boards each, a
first `keys references` spends about 10 to open and 48 on the boards. By those figures, an estimate, a ceiling of about
21 is the least that draws one sample, and about 100 the least that also fetches a first key in the same run. A lower
one gets there in several runs, since a sample drawn whole reads no board again. `--ask` reads the boards too, and keeps
none.

## The page

`keys page` writes one character's keys of one season beside their two samples, in French, from the base alone. It names
no teammate and no player of a sample, and gives no verdict on progress but on the points of its note, below: the
design, section 8, says why. A character has one file, replaced whatever the season or the specialisation.

**The figures are in the table `measures`**, one row for each measure of each key beside each sample, and a load fills
it (`measure.py`, `load.py`). They are the core's own, by `comparison_measures`, but for five of the whole key that no
comparison of the core holds: the character's deaths and the party's, interrupts, item level, and the length, which is
there only where every key is of one level. The core finds a member of a sample by name: each is handed over alone, so
that no namesake is read in their place.

**The table `measured` records what each was measured from**: for each key beside each sample, which player of which key
was read, the character's first (`sides`). A load measures again only where that is not what is there today, or where it
loads one of those keys again, one dungeon at a time, from the raw answers. A key whose answers no longer can be read is
named at every load until it can, and left out of what it was read for: what was measured without it has no row in
`measured`, so the next load tries it again. `forget_keys` drops the measures a removal made false, and the next load
makes them again.

**A load is two transactions** (`load_keys`): the keys, with every measure they or the samples of today make false taken
out, then the measures. Stopped while measuring, it leaves the keys and no false measure. The next load makes those
missing, whoever they are of and even with no key to load: `keys add` and `keys references` both end on one, where no
error stopped them before. It says before it measures that it does, and that it may take minutes.

A measure is that of the code and the data files when it was made. `keys load` makes them all again, since it loads
every key; the two others make again only those of a key they load, of a sample that changed or of a stopped load. A
change to what a measure is raises `SCHEMA_VERSION`, or a base would hold both.

A key is read beside a sample of its dungeon and specialisation, one key level apart at most, with three players at
least whom the log of their key identifies: `Standing` (`page_model.py`) names each other case, a specialisation the log
does not give among them, and the page says it on the key's line. **The size of a sample is who was measured beside that
key**, the `players` of its row `deaths`, which nobody is without, and never `loaded`: a player whose key could not be
read again is in `loaded` still.

A key loaded without its auras or its debuffs has no buff or no debuff here: `missing_streams` names the stream, and the
key's line says which of the two was not read (`STREAMS`, `KeyLine.unread`).

**What is counted.** A cast, a buff or a debuff has a median and a range over the players who have it alone, and for a
cast three times at least. So a key is counted on it only where eight players in ten do (`LEAST_SHARE`): with fewer, a
figure below the range is in the middle of the sample, and one cast in three came out below on real keys, against one in
seven. Nor is one counted that the core does not judge, as a buff never seen on the character. What is counted falls
under the range, in it, or above: this is read here, from the range, and not from the core's verdict, which the page
does not show.

A cast the sample makes and the character does not is a row at 0, which `unpressed_measures` of the core gives: `below`,
and counted, where they cast it elsewhere in that key; `unjudged`, drawn and not counted, where they cast it nowhere in
it, since the log does not say whether they had it.

A measure counted in no key is folded in one of three places (`Family`). `theirs_alone`: the core judges it in none of
the keys drawn, and the character is at zero in each. `unjudged`: judged in none either, but the character had it in one
at least, as a debuff whose slot another player's takes, or one the sample keeps up long enough on bosses alone.
`too_few`: the rest, which too few of the sample have in one key at least.

**What is set in front** is a measure out of the range on one same side in half of the counted keys at least, over five
or more, beside either sample. Beside ten players, an eleventh drawn like them falls under the range one time in
eleven, and the page says so. The others are folded, none is left out. The statistics and the figures
of the whole key are all shown, whatever the range.

**The drawing** has one column a key, in the order played, the same in every row. Both strips of a row share a scale,
which starts at zero only where the figures do, and spans a quarter of its highest value at least (`LEAST_SPAN`). A
key's own state is in the tooltip as figures, and the count beside the drawing in words.

## The note

A page opens on a note where there is one: `notes/<region>-<realm>-<name>/<zone>-<specialisation>-<day>.toml` under the
data folder, the latest of its season and specialisation (`notes.py`). Its rules are the core's
(`domain/report/note.py`). **No command writes one**: a session drafts it, and the character alone validates it. Every
`.toml` file there is a note, and one named otherwise is refused, as is one that names a figure the page does not have:
no page is written then. `keys page` says which note it opened on, or where one would be.

**What a note may name** is a measure of the page by its key, `MeasureRow.key`: its family, then its ability's id or its
name as the base writes it, with underscores (`buff.195181`, `key.party_deaths`). `{key}` is the page's "Toi" beside the
best, or beside the nearest where the measure is not read beside the best, and `{key:best}` and `{key:level}` the "Eux"
of each sample. They are today's figures, and change with the keys: a note's words must hold whatever they become.

**A point is judged once** (`followed.py`), on the first eight keys (`JUDGED_KEYS`) counted beside the `best` sample and
played after the note's day, in UTC. Those played on that day are before it. The keys of both sides are dealt at random
(`domain/chance.py`, which the lab uses too), and the change of the mean gap to the median of the best stands where at
most 5 deals in 100 make one as large. Better is nearer to the best, from either side: no measure says which way is good,
so a point must not follow one where the best are no model, such as a taunt. Where the gap went to the other side of
them, nearer is asked of the distance, by dealing the gaps mirrored, and "not clear" is said where it is neither nearer
nor further. A draft is not judged.

- **The day is trusted.** Nothing tells that a file was changed since. A point added later is another note, or it would be
  judged on keys it was drawn from.
- **Only the keys kept are counted**, and `keys add` keeps the highest level of each dungeon and the one below: a key
  under those does not bring the eighth nearer.
- **A verdict is made again at each page**, and not kept. It moves only where its keys or their measures do: samples
  drawn again after a change of level, or larger, or a key kept later, whether it was played before the note or since.
  `keys add --level N` brings such keys in.
- **A climb takes keys away from it, one dungeon at a time.** A dungeon's samples are drawn again at its best key's new
  level, and a key more than one level under is no longer read beside them: one level up takes those of the level below
  the old best, two levels up every old one. Once fewer than eight are left before the note there is no verdict, even
  where one was shown. The page says how many are counted, and that a key too far from the sample is not.

## What a removal takes

`keys purge` (`purge.py`) takes the base first, written afresh so that nothing of whoever leaves stays in its file
(`storage/rewriting.py`), then the raw answers, then the samples, then a guest's notes and their name, so that the same
command finishes a removal that was stopped. A guest leaves whole, with their samples of every season and their notes;
what their folder of notes holds beside them stays, and is said. `--references` takes the samples alone: everybody's, or
those of the character at `--character`, followed or not; and those of one season, which `--zone` names, or else the
address's `?zone=`. It says whose samples go, and how many, and refuses a choice that matches none, naming the zones that
hold some. A key somebody followed or another sample holds stays, and the rows
naming its party with it. A file is written only where what it holds changes.

**A page already written stays**: a guest's removal, and its count, say so and name where `keys page` puts it by default
(`_keys_page_path`, `cli.py`), since `--out` may have put it anywhere. A removal of samples alone says nothing of it: a
page names no player of a sample.
