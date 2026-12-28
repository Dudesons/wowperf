# The lab's base is read through one command, and shared with the officers as files

**Status:** the outline was approved by the owner on 2026-12-28, in conversation. This text awaits his review, and
nothing of it is built.

**Amends:** `2026-12-19-raid-lab-design.md`, item 7 of §3 ("the only thing that leaves the machine is the HTML
page") and the row "No corpus of other players' logs" of its §9 table. The same row of `CLAUDE.md` changes with the
pull request that builds section 4, not before: until then nothing leaves the machine.

Figures of section 1 were counted on 2026-12-28, on `lab.duckdb` at schema 10 and on the scratch folders of earlier
sessions. Every claim about DuckDB's remote reading, in sections 4 and 5, is marked where it is not yet verified.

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
  (`cli.py`, `_load_all`). A reader holding the file between two of those would have the next opening refused.
  Deduced from the code; not tested.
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
uv run wowperf lab query "<sql>" [--file FILE] [--out FILE] [--limit N] [--source local|bucket] [--data-dir DIR]
uv run wowperf lab query --schema [--source local|bucket] [--data-dir DIR]
```

- **Read-only.** On the local base it opens the file with `read_only=True`. It creates nothing: the tables and the
  views are those `connect()` last made.
- **It checks the schema version first**, as `connect()` does, and refuses another one with the same message.
- **It holds the file for one statement.** It opens, runs, writes its answer and closes. It is never left open by a
  session. `lab load --all` in turn waits and tries again when it finds the file held, for a bounded time, and then
  names the reason. How long is settled in the plan.
- **One statement, a `SELECT` or a `WITH`.** Anything else is refused before the base is opened.
- **`--out FILE` writes the whole answer** as CSV, JSON or Parquet, by the file's extension, and prints the count of
  rows and the columns. Without it, the answer is printed, cut at `--limit` rows (default 200) with a line saying so.
  A session reads a large answer from the file, not from its context.
- **`--schema` prints every table and every view** with its columns and their types, and the comment the code
  carries for each view. This replaces the description kept by hand in `raid-strats`.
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
<bucket>/v<SCHEMA_VERSION>/ours/<report_code>/<table>.parquet
<bucket>/v<SCHEMA_VERSION>/others/<report_code>/<table>.parquet
<bucket>/v<SCHEMA_VERSION>/board/<table>.parquet
<bucket>/v<SCHEMA_VERSION>/manifest.json
```

- **The layout is the raw store's**: `ours/` and `others/`, one folder per report. A night adds files and changes
  none; a purge removes folders.
- **Every table of `pull_tables()` is exported**, the mechanics' tables included, and `abilities`. The board's
  tables go under `board/`. No view is exported: a view is made again on reading, from this code.
- **`manifest.json`** names the schema version, each mechanic's version, every report with its side, and when it was
  written. It is written last, so a reader never sees a night half exported.
- **Without `--report`, it exports what the manifest lacks.** A report whose rows changed since, after a `lab load`,
  is exported again when named.
- **`--ours-only`** leaves `others/` and the board out.
- **A new schema version writes under a new `v<N>/`.** The old one stays until removed by hand: an officer whose
  code is one version behind keeps reading. `lab export` prints the versions the bucket holds.
- **Nothing private that the base does not hold is added.** `lab-data/raid.md`, the notes and the plans stay on the
  machine: they are the raid leader's words, not the log's.

**How the files are written.** Not yet verified, to settle by a spike before the plan is cut: whether DuckDB 2.0.1
writes Parquet straight to R2 through its `httpfs` extension (`COPY … TO` an S3 address), which would add no
dependency, or whether the files are written locally and sent by an S3 client. The spike also measures the size of
the export: the base is 763 MiB, of which `damage_done` holds 31 million rows.

## 5. Reading the bucket

`lab query --source bucket` opens an in-memory DuckDB, and makes one view per table, named as the table, over the
Parquet files of the manifest's reports. `POSITIONS_VIEW`, `VIEWS` and each mechanic's views are then created
unchanged over them. A query written for the local base runs as it is.

- **It reads the manifest first**, and refuses a schema version other than its own, naming the versions the bucket
  holds.
- **Where no local base exists, `bucket` is the default source.** An officer's machine needs no `lab-data/`.

| | A. A local mirror (recommended) | B. Read the bucket at each query |
| --- | --- | --- |
| What an officer runs | `lab query` fetches the files the manifest names and the mirror lacks, then reads them from disk | nothing more |
| A query's speed | the disk's | the network's, each time; a scan of `damage_done` reads it whole unless the files are cut to help |
| Offline | works once mirrored | never |
| Disk | the export's size, to be measured | none |
| Depends on DuckDB's remote reading | no: any S3 client fetches a file | yes, and on how it prunes a remote Parquet file |

The files of a report never change under one schema version, so the mirror only ever adds. It lives under
`--data-dir`, as `mirror/`, git-ignored like the rest.

## 6. The kills of other guilds

The lab keeps them by the owner's decision of 2026-12-19, in "a local store that never leaves the machine"
(`CLAUDE.md`). On 2026-12-28 the owner decided to share them with the raid's officers, in a private bucket, for no
commercial use. This design records that decision; it does not argue it.

- **What the terms say was not read again for this design.** The page asks for a human check that an agent does not
  pass. The project's own reading (`wcl-api`, "Terms of service", read 2026-09-03) is that §5d draws no line between
  local and served use. The owner reads the page himself before the first export of `others/`.
- **`lab purge` reaches the bucket.** With the write token present it removes the same reports' folders there, after
  the local purge has succeeded, and writes the manifest again. Without the token it says that the bucket still
  holds them, and how many.
- **`--ours-only` is the way back**: an export that never sends them.
- **§2c is unchanged**: one API client per person, never several to multiply a quota. An officer who provisions a
  night does it with their own client, as the owner does with his.
- **An officer's mirror is a second copy.** A purge cannot reach it. `lab query` on a mirror whose manifest no
  longer names a report removes that report's files before reading.

## 7. Access

- **The bucket is private.** Our rows name who died and of what; the site of `raid-strats` is public, and this is
  not.
- **Two kinds of token**, made in Cloudflare by the owner: one that reads, per officer, and one that writes, for
  whoever exports. A token is revoked alone.
- **They are read from the environment or from `.env`**, as `WCL_CLIENT_ID` is, and never written to a file of the
  repository. Their names are settled in the plan, with the spike of section 4: they depend on what the chosen
  client expects.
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
  a report the manifest no longer names.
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
- **A base an officer writes to.** The bucket is read-only for all but the exporter.
