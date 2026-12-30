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
- **`keys.duckdb`** (`tables.py`). One schema version: a change to a table, or to what fills it, raises
  `SCHEMA_VERSION`, and a base of another version is refused with the command that rebuilds it.

`keys add`, but for `--ask`, `keys load` and `keys purge --yes` run one at a time over a data folder: each holds a lock of
the operating system on `keys.lock` there (`alone.py`), which goes with the program however it ends, and another is
refused while it does.

## How a key is read

`read_key` (`streams.py`) asks for every stream of one key through whatever source it is given, and is the one list of
them: `keys add` runs it over the API and records what it asks for, `keys load` runs it over the raw answers. The core's
part is `assemble_run`, which `analyze` runs too, so a key reads here as it reads on the core's page. Beside it: the
aura tables, the debuffs on enemies, and the party's damage by ability, asked for in one table: its `sources` stop at
five, which is a whole party.

A stream in `DONE_WITHOUT`, the auras, the debuffs and the damage by ability may be missing: the key is loaded without
it and `missing_streams` names it, so that an empty table is not read as nothing having happened. A key without the
game's affixes names its own by their ids. Any other missing stream leaves the key out, named.

An answer that breaks its reader leaves its key out too, at the fetch and at the load, named with the error, and the
others go on (`UNREADABLE`, `streams.py`). It stays stored, so it does so on every run: the message names the folder of
the key's answers, to set aside and never to delete, and what fetching them again costs, as a possibility, since the
fault may be in our own code (`why`). Nothing is deleted by the program.

`keys add` loads the keys it has fetched, and every key on disk the base does not hold, as one a stopped run paid for or
one that failed, which is loaded if it can be read and named if not. It leaves out those left under a ceiling, and one
nobody in `people.toml` holds (`keys_to_load`, `load.py`). A key that failed and is in the base already stays there as
it was.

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

## What it costs

About 30 points a key (`KEY_POINTS`), and 10 for the opening quota read, the zone and the rankings, asked for afresh at
every `keys add`, `--ask` included. Under `--max-points` a key that does not fit in what is left is left for another run.
8 points are kept in hand there, so a new key needs about 38 left: a ceiling of about 52 for a first key
(`FIRST_KEY_CEILING`). Where a run under a ceiling fetches nothing, it says about which ceiling would fetch a key. A low
ceiling is not refused, since it can finish a key stopped partway. In what `--ask` says, a key stopped partway counts as
here, and so does one whose log has grown since it was fetched, which is fetched whole: neither is in the price.

## What a removal takes

`keys purge` (`purge.py`) takes the base first, written afresh so that nothing of the guest stays in its file
(`storage/rewriting.py`), then the raw answers, then their name, so that the same command finishes a removal that was
stopped. A key somebody else keeps stays, and the rows naming its party with it.
