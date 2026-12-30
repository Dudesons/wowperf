# The lab's base is read through one command, and shared with the officers as files

**Status:** the outline was approved by the owner on 2026-12-28, in conversation, and the local mirror of section 5
the same day, after the trial of section 11. Sections 3 to 7 are built, and have run on the real base for our own
nights. No kill of another guild has been sent yet. Section 8, in `raid-strats`, is not built. Where the code left the
text, a note headed "As built" says so at that part, and what holds over several is under "What its plans settled".

**Amends:** `2026-12-19-raid-lab-design.md`, item 7 of §3 ("the only thing that leaves the machine is the HTML
page") and the row "No corpus of other players' logs" of its §9 table. The same row of `CLAUDE.md` changes with the
pull request that builds section 4, not before: until then nothing leaves the machine.

Figures of section 1 were counted on 2026-12-28, on `lab.duckdb` at schema 10 and on the scratch folders of earlier
sessions. Those of sections 4, 5 and 11 come from a trial of the same day, on a copy of that base.

## 1. What is wrong today

The project `raid-strats` draws its boss maps and its pull replays from `lab.duckdb`. It does so with no contract:

- **It opens the file itself.** `raid-strats/relever.py` and one script of its Ula'tek view call
  `duckdb.connect(path, read_only=True)` on `lab-data/lab.duckdb`. They pass by `store.connect()`, so a base of
  another schema version is read without a word.
- **Its sessions write the same SQL again and again.** One session of measuring left 113 throwaway scripts that open
  the base, 2,812 lines. Of the scripts of that folder, 101 write the same filter on the encounter, 98 turn `ts`
  into a time since the pull's start, 69 hold the path of the base.
- **The shape of the base is described by hand**, in prose, in a skill of `raid-strats`, and corrected by hand when
  a view is added here.
- **A reader can break a rebuild.** `lab load --all` opens and closes the base once per report
  (`cli.py`, `_load_all`). A reader holding the file between two of those has the next opening refused, and one
  refusal ends the whole rebuild. Seen in the trial: with one reader asking every second, three loads of eight were
  refused.
- **The base is on one machine.** It weighs 763 MiB and is rebuilt from a raw store of 4.5 GB. From 2026-12-29 a
  second officer works on `raid-strats`, and more may follow. Today that person can measure nothing and add no pull
  to the replay.

The lab's own rule already answers the second point: a query used again becomes a tested view
(`2026-12-19-raid-lab-design.md`, §4.2). It did not apply, because the sessions that reuse live in another
repository.

## 2. What is decided

1. **One command reads the base**: `wowperf lab query`. Whatever reads the base from outside this repository goes
   through it.
2. **One command shares it**: `wowperf lab export` writes the base as Parquet files to a private Cloudflare R2
   bucket. An officer reads those files with the same `lab query`, and the same views.
3. **The kills of other guilds are exported too**, by the owner's decision of 2026-12-28, with an option to leave
   them out and a purge that reaches the bucket (section 6).
4. **No server.** Nothing listens on a network. The bucket holds files; the lab's rule "no service" stands.
5. **No MCP server, and no third repository.** Every reader here is a coding agent with a shell. A server would only
   wrap `lab query`, and is worth writing the day a client without a shell needs the base.

## 3. `wowperf lab query`

```
uv run wowperf lab query ["<sql>"] [--file FILE] [--out FILE] [--limit N] [--source local|bucket] [--data-dir DIR]
uv run wowperf lab query --schema [--source local|bucket] [--data-dir DIR]
```

- **Read-only.** On the local base it opens the file with `read_only=True`. It creates nothing: the tables and the
  views are those `connect()` last made.
  *(Since 2026-12-29 the views are the asking code's own, made in memory over the file's tables at each question,
  as section 5 does over the bucket's files; a table the code declares and the file lacks reads as empty. A view
  added to the code was missing until a page or a load opened the base, and one whose rule had changed answered
  by the older rule without a word. It takes 0.05 s, and the file is still not written.)*
- **It checks the schema version first**, as `connect()` does, and refuses another one with the same message.
- **It holds the file for one statement.** It opens, runs, writes its answer and closes. It is never left open by a
  session.
- **Every command that opens the base waits for whoever holds it, up to 60 seconds**, then names the reason. A
  question is a reader, and it was a reader that had the loads of section 1 refused: beside one, a page, a plan, a
  draw of kills or a purge would be refused as a load was. One of our nights holds the file 35 s while it loads, a
  kill 3 s, and the slowest question asked in the trial took 7 s. During a `lab load --all` a question may wait out
  its minute, since the file is free for an instant only between two reports; it then says that a load may be
  writing.
- **One statement that reads**, as DuckDB's own parser tells it: a `SELECT` or a `WITH`, and what it counts as one,
  `FROM fights` or `DESCRIBE fights`. Anything else is refused before the base is opened.
- **It can neither fetch from an address nor install a DuckDB extension.** Left to its defaults, DuckDB answers
  `FROM 'https://...'` by downloading `httpfs` into the user's home and making the request. The base is opened with
  the installing and the loading of extensions both off; CSV, JSON and Parquet are built into DuckDB and need neither.
- **It reads no file beside the base.** DuckDB reads any file a `SELECT` names, by `read_text` or `FROM 'file.csv'`,
  and the statement may not be written by whoever runs it: it could print the `.env` that holds the API's keys. So
  before it runs, the connection is shut off from the disk (`enable_external_access`) and its settings are locked.
  The base's own files stay open to it, and `--out`'s, with the `tmp_` file DuckDB writes beside one already there.
  The lock is put on by what runs the question, not by `open_reading`: the export writes its files through that
  connection. It is no sandbox, as DuckDB's own page on securing it says: a question can still fill the memory or
  the disk.
- **`--out FILE` writes the whole answer** as CSV, JSON or Parquet, by the file's extension, and prints the count of
  rows and the columns. Without it, the answer is printed, cut at `--limit` rows (default 200) with a line saying so.
  A session reads a large answer from the file, not from its context.
- **`--schema` prints every table and every view** with its columns and their types, and the comment the code
  carries for each view, which moves from a comment into the code's own data (`VIEW_NOTES`). This replaces the
  description kept by hand in `raid-strats`.
- **It prints no quota line**: it never reaches Warcraft Logs.

**A figure read through `lab query` is exploratory.** The invariant stands: a figure on a page comes from tested
code, or carries the badge `exploratory` (`CLAUDE.md`, the lab's table). `lab query` is session SQL with a door; it
makes no figure a tested one.

**What it does not do yet:** it adds no view. The filter on the encounter and the time since the pull's start are
written 100 times in the scratch folders; whether each deserves a view is decided once `lab query` exists and its
real questions can be read, not guessed here.

## 4. `wowperf lab export`

```
uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]
```

It reads the local base and writes one Parquet file per table and per report:

```
<bucket>/v<SCHEMA_VERSION>/ours/<report_code>/<digest>/<table>.parquet
<bucket>/v<SCHEMA_VERSION>/others/<report_code>/<digest>/<table>.parquet
<bucket>/v<SCHEMA_VERSION>/board/<digest>/<table>.parquet
<bucket>/v<SCHEMA_VERSION>/manifest.json
```

- **A folder is named by a digest of the report's rows**, and of the version of each mechanic whose tables it holds.
  No file is ever changed: rows that differ go in a new folder, and the former one is removed after the manifest
  names the new one. A reader therefore never sees half of one export and half of another.

  > **As built:** the former folder goes in one sweep at the end of the export, so both are in the bucket until then,
  > and an export stopped before its sweep leaves the former one for the next. The sweep leaves the files of a report
  > of ours the manifest names nowhere: a manifest that was lost may have named it, and this base not hold it.

- **What is sent is what differs.** The digests of the whole base take 1.2 s, so an export finds by itself a report
  loaded again, or a night that gained pulls. `--report` keeps to the reports it names. The digest is DuckDB's own
  hash, so another version of DuckDB may send everything again once.

  > **As built:** `--report` sends no kill board, since those are of no report.

- **Every table of `pull_tables()` is exported**, the mechanics' tables included, and `abilities`; the board's tables
  go under `board/`. A table a report has no row in has no file, 1,283 of 3,567 on the owner's base. No view is
  exported: a view is made again on reading, from this code. A mechanic's tables that another version of it made, and
  that wait for a `lab load`, are not sent.
- **`manifest.json`** names the schema version, every report with its side, its bosses, its folder, its tables and
  its mechanics' versions, and when it was written. It is written after each report's files, so a reader never sees a
  night half exported, and an export stopped partway goes on from there.
- **`--ours-only`** leaves `others/` and the board out, and takes back what the bucket already holds of them. Left
  there, the option would not be the way back section 6 makes it.

  > **As built:** it takes them back at every schema version the bucket holds, not at this code's alone. Where an
  > older one cannot be read it does the rest, says so and exits 1.
  >
  > **Amended on 2026-12-30** by `2026-12-30-lab-several-exporters-design.md`: it takes nothing back any more. It leaves
  > them out, and what the bucket holds of them stays; `lab purge --only bucket` is what takes them back.

- **A report the base does not hold stays in the bucket**: another officer may have sent it.
- **A new schema version writes under a new `v<N>/`.** The old one stays until removed by hand: an officer whose
  code is one version behind keeps reading. `lab export` prints the versions the bucket holds.
- **One person exports at a time.** Nothing locks the manifest, and two exports at once would lose one's reports from
  it until the next. The owner alone exports today (section 7).

  > **Amended on 2026-12-30** by `2026-12-30-lab-several-exporters-design.md`: several people export, at the same time
  > too. The manifest is written only over the one that was read, a report never loses what the bucket holds of it, and
  > the sweep leaves what others sent until it is a day older than the manifest.

- **Nothing private that the base does not hold is added.** `lab-data/raid.md`, the notes and the plans stay on the
  machine: they are the raid leader's words, not the log's.

**How the files are written.** DuckDB writes them locally, and an S3 client, `obstore`, sends them, reads them and
removes them. Decided by the owner on 2026-12-28, over DuckDB alone, which could do it all through its extension
`httpfs`:

| | `obstore` (decided) | DuckDB and `httpfs` |
| --- | --- | --- |
| Removing a file | a call made for it | no function; a partitioned `COPY` of no row with `OVERWRITE` empties a folder |
| Installing | with the project, its version locked | an extension of 52 MB, fetched by DuckDB on each machine |
| Tests without a network | a local folder, by the same calls | a mock S3 server |
| One more dependency | yes, a beta | no |

The purge decides it (section 6): what takes other guilds' kills back must rest on a call made to remove, not on a
side effect. DuckDB 2.0.1 did empty a folder that way on a mock S3 server on 2026-12-28, and left its neighbours, but
its page on partitioned writes says that overwriting is not supported on a remote file system. `obstore` brings
in no package the project lacks, and documents R2. `boto3` is the older choice, at 29 MB installed for 13.

> **As built, the records.** What this machine sent is kept beside the base, one manifest per schema version,
> `shared/v<N>.json` (`records.py`): a purge that cannot reach the bucket has nothing else to say what is left there. A
> record is widened before a file goes, and cut down once the bucket is swept: it may name too much, never too little.
>
> **And the files on their way.** They are written under `--data-dir`, in `.sending/`, and not in the system's temporary
> folder: an export that is killed leaves a kill's there, where the next export and `lab purge --yes` remove them.

## 5. Reading the bucket

`lab query --source bucket` opens an in-memory DuckDB, and makes one view per table, named as the table, over the
Parquet files of the manifest's reports. `POSITIONS_VIEW`, `VIEWS` and each mechanic's views are then created
unchanged over them. A query written for the local base runs as it is.

- **It reads the manifest first**, and refuses a schema version other than its own, naming the versions the bucket
  holds.
- **It allows the mirror's folder before it hands the connection over** (`allowed_directories`), since a question reads
  nothing else of the disk (section 3).
- **Where no local base exists, `bucket` is the default source.** An officer's machine needs no `lab-data/`.

> **Amended on 2026-12-30** by `2026-12-30-lab-pages-from-bases-design.md`: the lab's pages read the shared base too,
> beside the local one, where the local one alone lacks what a page needs. `lab query` keeps one source at a time.

**Decided by the owner on 2026-12-28, after the trial: a local mirror.**

| | A. A local mirror (decided) | B. Read the bucket at each query |
| --- | --- | --- |
| What an officer runs | `lab query` fetches the files the manifest names and the mirror lacks, then reads them from disk | nothing more |
| One night's deaths | 0.06 s | 229 requests: a view over every report opens every report's file |
| One spell's casts, every pull | 0.07 s | 687 requests, over three tables |
| Offline | works once mirrored, and says so | never |
| Disk | 472 MiB, then 16 to 28 a night | none |
| Depends on DuckDB's remote reading | no | yes |

The mirror lives under `--data-dir`, as `mirror/`, git-ignored like the rest. A folder's name changes with its rows,
so one already there is never fetched again. Before anything is read, what the manifest no longer names is dropped,
another schema version's files with it. Where the bucket does not answer, the mirror is read as it stands, and a line
says of when it is; one that was stopped halfway through a fetch is not. Where the bucket refuses, as with a revoked
token, that is an error.

> **As built:** a mirror that differs from the manifest is marked first, by a file `v<N>.unfinished` beside its folder,
> and the mark goes last: a marked mirror is not read without a connection. The date said offline is the one the
> manifest was written on, so the last export's, not the day this mirror was brought up to date.

A mechanic's files that another version of it wrote are left out of the mirror, since their columns may differ. Which
version read each pull travels in `mechanic_pulls`, so the mirror says it as the base does.

## 6. The kills of other guilds

The lab keeps them by the owner's decision of 2026-12-19, in "a local store that never leaves the machine"
(`CLAUDE.md`). On 2026-12-28 the owner decided to share them with the raid's officers, in a private bucket, for no
commercial use. This design records that decision; it does not argue it.

- **What the terms say was not read again for this design.** The page asks for a human check that an agent does not
  pass. The project's own reading (`wcl-api`, "Terms of service", read 2026-09-03) is that §5d draws no line between
  local and served use. The owner reads the page himself before the first export of `others/`.
- **`lab purge` reaches the bucket**, at every schema version it holds. After the local purge has succeeded it takes
  the same reports out of the manifest, then removes their files. A report that also holds a kill of another boss goes
  whole, and so do the board's tables: the next export sends again what the base still holds. A bucket that refuses or
  does not answer stops nothing on this machine, and the same command finishes the work later, files left by a purge
  that was stopped included. Without the settings it says how many kills the last export from
  this machine left there.
- **`--ours-only` is the way back**: an export that never sends them, and takes back those it finds.

  > **Amended on 2026-12-30** by `2026-12-30-lab-several-exporters-design.md`: it only leaves them out, and `lab purge
  > --only bucket` takes them back. The bucket remembers a purge, so that no later export brings back what was fetched
  > before it.

- **A report with pulls on both sides is ours whole**, under `ours/` and left there by a purge, since the log is
  our raid's.
- **§2c is unchanged**: one API client per person, never several to multiply a quota. An officer who provisions a
  night does it with their own client, as the owner does with his.
- **An officer's mirror is a second copy.** A purge cannot reach it. `lab query` on a mirror whose manifest no
  longer names a report removes that report's files before reading. The mirror under the purge's own `--data-dir`
  loses all it holds of other guilds, whatever the boss: it refills from the bucket.

  > **As built:** the officer's mirror drops a purged kill at the next question asked with a connection. Before that, a
  > question asked without one still reads it.

## 7. Access

- **The bucket is private.** Our rows name who died and of what; the site of `raid-strats` is public, and this is
  not.
- **Two kinds of token**, made in Cloudflare by the owner: one that reads, per officer, and one that writes, for
  whoever exports. A token is revoked alone.

  > **Amended on 2026-12-30** by `2026-12-30-lab-several-exporters-design.md`: each officer who sends has one that
  > writes, given once their `wowperf` is up to date.

- **They are read from the environment or from `.env`**, as `WCL_CLIENT_ID` is, and never written to a file of the
  repository: `WOWPERF_R2_ENDPOINT`, `WOWPERF_R2_BUCKET`, `WOWPERF_R2_ACCESS_KEY_ID` and
  `WOWPERF_R2_SECRET_ACCESS_KEY`. Not the `AWS_` names, which every S3 client reads by itself: a machine may hold
  another account's. For the same reason they are given to `obstore` by a credentials function, since a key given as
  an argument is sent beside an `AWS_SESSION_TOKEN` found in the environment (seen in the trial).
- **No offline test may reach the bucket.** The purge's tests run `lab purge --yes`, and a developer's `.env` names
  the raid's bucket: `tests/lab/conftest.py` keeps it out of every one of them.
- **Importing a night still needs Warcraft Logs.** A token of the bucket lets a person export; `lab provision`
  needs their own API client. Until a second person has both, the owner exports after each night.

## 8. What changes in `raid-strats`

Its own pull request, after this is built:

- `relever.py` and the Ula'tek view's script ask `lab query` for their rows, in place of opening the file.
- They stop importing `wowperf.cli.build_client` and `apply_dotenv`. What they still ask Warcraft Logs for, the
  enemies' tracks and the boss's life, is outside this design.
- The skill `mesurer-mecanique` loses its description of the base, for `lab query --schema`, and its line "only on
  the owner's machine".

## 9. How it is checked

Test first, each test seen failing before its code:

- **Unit:** a statement that is not a `SELECT` or a `WITH` is refused; an answer past the limit is cut and says so;
  the manifest names each report once; a manifest of another version is refused.
- **Integration, on a small base made by the test:** every view of `VIEWS`, `positions` and each mechanic's views
  gives the same rows over the export as over the base; `--ours-only` writes no file of another guild; an export run
  twice writes nothing the second time; a purge leaves no kill's file and a manifest that names none; a mirror drops
  a report the manifest no longer names. Every table holds a row in that base: one empty on both sides would pass
  however it was shared.
- **The bucket itself** is replaced in the offline suite by a folder: the layout is the same, and only the last step
  differs. One live test, marked as the end-to-end ones are, writes and reads one small report in a bucket of its
  own.
- **On the real base:** the export's size, and how long `lab query` takes on the mirror for three questions already
  asked of the base: a pull's positions, a night's deaths, the wave casts of Ula'tek across every pull.

## 10. What is left out

- **An MCP server**, for the reason of section 2.
- **A measure of plan against play**: the places `raid-strats` plans, set beside where each player stood. It is the
  next design, and it needs `raid-strats` to write its plan as a file first.
- **Automatic export** after `lab provision` or `lab follow`. A command run by hand first.
- **The raw store.** It stays on the machine that fetched it. An officer who wants to rebuild a base provisions
  their own.
- **A base an officer writes to.** The bucket is read-only for all but the exporter. Since
  `2026-12-30-lab-several-exporters-design.md` an officer can send to it too.
- **A lock on the manifest**, for two exporters at once. `2026-12-30-lab-several-exporters-design.md` writes it on a
  condition instead.
- **Two first questions at once on one mirror.** Both would fetch it, and one would be refused. A mirror up to date is
  only read, by as many as ask.
- **Reaching an officer's mirror.** It drops a purged kill at that officer's next question, and not before.

## 11. What the trial measured

On 2026-12-28, with DuckDB 2.0.1 and `obstore` 0.12.1, on a copy of the owner's base at schema 10: 345 pulls, 238 of
ours in 8 reports and 107 kills of other guilds. Nothing left the machine: a folder and a mock S3 server stood for the
bucket.

| What | Figure |
| --- | --- |
| The export, zstd | 472 MiB: 172 of ours, 300 of theirs; `damage_done` is 332 of it |
| The export, snappy | 714 MiB |
| Time to write it to a folder | 23 s; a second export, 0.3 s and no file |
| One of our nights | 16 to 28 MiB |
| Opening the mirror, every view made | 0.2 s |
| Every table and every view, mirror against base | the same rows and the same column types |

R2's free tier is 10 GB a month of storage and no charge for what is read out (Cloudflare's pricing page, read
2026-12-28).

**On the real bucket, the same day**, with twenty megabytes of noise in the test bucket and nothing of the lab: a
token "Object Read & Write" writes them in 1.0 s, reads them back whole in 0.5 s, and removes the file, which
Cloudflare's page does not say. One "Object Read only" lists and reads, and is refused a write and a removal. A bucket
that does not exist answers 403 to a token bound to others, as a wrong secret does: a refusal, never a silence.

## What its plans settled

The plan left with the pull request that built its last task. What the build settled against the text above, beside the
notes "As built":

- **A manifest that cannot be read stops its own schema version alone.** The rest is done, the version is named, and the
  command exits 1. A folder written otherwise, as `v010/`, is refused rather than guessed at.
- **A purge is never stopped by a record** it cannot read or write. `lab export` is, by the record of its own version,
  before anything is sent: it would write over the only trace of what it left.
- **A record does not say which bucket it speaks of.** Where it names kills the bucket lacks, the purge gives the causes
  there can be and keeps the record until the owner moves it away.
- **`lab purge --yes` empties the mirror under its own `--data-dir`** of other guilds whatever `--boss` says, by the
  owner's decision of 2026-12-28.
- **A base that lacks a table the code declares is refused**, not exported in part, and the base is held open for the
  whole export: it is run once the raid is over.
- **A file has ten minutes to go or come**, and everything else thirty seconds. The client's own limit is thirty seconds
  for a whole request, which no try would have passed on a slow line.
- **A file of the mirror carries no checksum.** One damaged on the disk is said with its remedy wherever DuckDB fails on
  it; about 3 in 100 of those garbled on purpose gave a wrong value with no error. A schema version has its own folder,
  so a checksum can come with a later one.
- **The end-to-end test refuses a bucket that holds anything**, and sees its own files listed before it trusts what the
  listing lacks.

**Our nights on the real bucket, 2026-12-28**, sent to the test bucket by `lab export --ours-only`, from a base of 8 of
our reports, 238 pulls, and 107 kills of other guilds:

| What | Figure |
| --- | --- |
| The export | 8 reports in 229 files, 179.9 MB, 13.1 s; nothing under `others/` or `board/` |
| A second export | nothing sent, 2.0 s |
| The first fetch of a fresh mirror | 4.5 s; 0.1 s once up to date |
| The mirror against the base | 52 tables and views, 35,172,281 rows, the same |
| A pull's positions, a night's deaths, one spell's casts over every pull | 0.01 s, 0.02 s and 0.05 s, after 0.13 s to open |
| With the bucket out of reach | the mirror answers, and says of when it is |
