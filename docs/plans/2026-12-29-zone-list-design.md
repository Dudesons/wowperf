# Finding a raid's zone and its bosses' ids

**Status:** asked for by the owner on 2026-12-29, who left the shape of the command to this design. Built the same
day, and changed by its first live run, which section 5 records.

## 1. What is wrong today

Every command that starts from a boss takes its Warcraft Logs encounter id: `wowperf lab references <encounter>`,
`lab boss`, `--boss`. No command says what that id is. Before a new season, the ids have to be read off the
site's own addresses, or guessed from the game's data files, which Warcraft Logs may not follow.

Done when a raid's or a boss's name, or a zone's id, leads to the zone's bosses with their encounter ids, in one command.

## 2. The command

`wowperf zones [<zone>] [--json] [--cache-dir DIR]`

- **With nothing**, one line per zone, by id: id, name, expansion, difficulties.
- **With a whole number**, the zone of that id, listed or not, and one line per boss under it: encounter id and name.
- **With any other text**, every zone whose name holds it, or one of whose bosses' names does, whatever the case. The
  whole zone is printed, since its other bosses are what a season is prepared from.
- **`--json`** prints the same zones as one list, each with its difficulties and its encounters, for a script.
- **Nothing found** is an error on stderr and exit code 1, with nothing on stdout.

It never says which zones are raids. The API has no such field; it gives the difficulties, and those tell: a raid lists 3
Normal, 4 Heroic and nearly always 5 Mythic, a season's dungeons list 10 alone.

## 3. Why a command of the core, and not of the lab

It reads the game's own structure, no log and no player, stores nothing in the lab's base and is as useful before a
key as before a raid. The core's commands are the ones that print in English and write no lab data.

## 4. Two requests, never both

- **The list and a name** read `worldData.zones`: every listed zone with its expansion, difficulties and encounters. A
  search by a boss's name could not be made with fewer.
- **An id** reads `worldData.zone(id:)`, the request `wowperf character` already makes. It costs less, and it is the only
  way to a zone that is not open yet.

Both answers are kept in the one-day cache, beside the leaderboards. An answer with no zone is refused before it is
stored, so the next run asks again.

## 5. What the first live run showed, 2026-12-29

- **The list leaves out the zones not open yet**, which are the ones a season is prepared from: The Worldcore is zone 59,
  its test server's copy zone 60, and the list stops at 55. The command first searched ids in the list alone, and would have
  said that neither exists.
- **A name therefore finds a raid only once it is listed.** Before that the way in is its id, and the message says so.
  Asking for the ids the list skips, to search their names, is left out until somebody needs it.
- **A name of the site's can hide a raid's**: zone 46 is "VS / DR / MQD", and only its bosses' names find it.
- **A boss of a zone not open yet can carry two names**: zone 59 calls 3540 "Azerite Elemental" and the encounter itself
  answers "Azhemoth". The command prints the zone's.
- Cost: 2.65 points for the list, 1.00 for one zone, and about 2 for the two quota reads around either.
