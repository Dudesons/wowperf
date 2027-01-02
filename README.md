# wowperf

Two halves. A command-line tool that reads a Mythic+ run, a raid boss fight, every attempt at one
boss, a whole raid night or one character's recent keys from Warcraft Logs and computes what
happened, and a set of Claude skills that read those numbers back and tell you what they mean.
Beside them sits the [raid lab](#the-raid-lab), which keeps a guild's own raid nights in a local
database.

The line between them is the whole design: **Python produces facts, Claude produces meaning.**
Every figure comes from tested code. The model never does arithmetic — the note it writes names
each figure in braces for the tool to write in, and is refused outright if it holds a digit
anywhere else. The result is a coach that cannot invent a number at you.

It all runs on your machine. Point it at a key, and it works out where the time went, what each
death cost, which interrupts were missed, which defensives sat off cooldown at a death and which
were pressed far below what their cooldown allowed, and compares all of it against fast
completions of the same dungeon. Point it at a boss fight, and it says what ended the attempt, who
took far more of something than the rest of the raid, and how the pull reads against kills of the
same boss. Either way, out comes one HTML file you open from disk.

Every finding is labelled `measured`, `derived` or `inferred`, so you can always tell what the
tool saw from what it worked out.

## What you need

- **uv**, which brings its own Python. Install it from
  [the uv documentation](https://docs.astral.sh/uv/getting-started/installation/).
- **A Warcraft Logs API client.** Free, takes a minute, and yours alone — see below.
- **A log that is public or unlisted.** A report set to *private* needs a Warcraft Logs login,
  which this tool does not implement. Unlisted is fine and keeps the run out of the rankings.
- **Claude Code**, for the coaching half only. The tool works without it.

## Setup

```bash
uv sync
```

Then get yourself credentials:

1. Go to <https://www.warcraftlogs.com/api/clients/> and create a client. Any name, any redirect
   URL — the flow this tool uses needs neither.
2. Copy `.env.example` to `.env`.
3. Paste the client ID and secret into it.

`.env` is gitignored and stays on your machine. If you would rather export the two variables in
your shell, do that instead — the environment wins over the file.

When a Claude Code session starts or resumes here, a hook (`.claude/hooks/behind.sh`) checks whether
your clone is behind `main` on GitHub. If it is, Claude says so, and on `main` offers to update it. It
updates nothing by itself, and does not see what is merged while the session is open.

## Analysing a run

```bash
uv run wowperf analyze https://www.warcraftlogs.com/reports/YOURCODE
```

That writes two files into `out/`: the findings as JSON, and the report as one HTML file. Open
the HTML in a browser.

The flags worth knowing:

| Flag | What it does |
| --- | --- |
| `--fight N` | Pick a run when the report holds several keys |
| `--player NAME` | Analyse this player rather than the report owner; repeatable |
| `--all-players` | Give every player in the group their own page |
| `--no-compare` | Skip reference runs and judge the run on its own |
| `--note FILE` | Open the page on a note: a headline, a summary and what to work on, each figure written by the tool |
| `--out DIR` | Where the two files go (default `out`) |

`uv run wowperf fetch <url>` prints the raw run as JSON without analysing it, which is
occasionally useful when something looks wrong.

`uv run wowperf zones` lists the zones Warcraft Logs knows, one line each: id, name, expansion and
difficulties. Given a zone id, or part of a raid's or a boss's name, it adds one line per boss with the
encounter id that `--boss` and `wowperf lab references` take; `--json` prints the same for a script.
A zone that is not open yet is not in the list, and only its id finds it. Answers are kept for a day.

`uv run wowperf audit-data` is for whoever maintains the class data. It checks the ability ids in
`data/defensives.toml`, `data/externals.toml` and `data/throughput_cooldowns.toml` against the ids
the cached logs cast, and prints the entries never cast with what their name was cast as instead.
Beside a raid lab's database, it also lists what each specialisation presses on the rhythm of a
cooldown and no file holds. It reads only what is on the disk, so it spends nothing.

## Analysing a raid

```bash
uv run wowperf raid https://www.warcraftlogs.com/reports/YOURCODE --fight 12
```

A sibling of `analyze`, not a mode of it: one boss fight, kill or wipe, written as the same two
files. It takes `--fight`, `--player`, `--all-players`, `--no-compare`, `--cache-dir` and `--out`,
and nothing else — a boss has no pulls and no figures for a note to name, so
`--throughput-ceiling` and `--note` are not offered.

A kill is compared against kills of the same boss. A wipe is told what ended it and where the
raid's damage went, and every comparison that needs a completed kill is withheld and says so:
Warcraft Logs ranks kills alone.

```bash
uv run wowperf progression https://www.warcraftlogs.com/reports/YOURCODE --boss 3492
```

reads every attempt at one boss in one report and writes the night rather than the pull — how
deep each attempt got, what kept ending them, and what the best one did differently. `--boss` is
required once a report holds more than one boss. It draws no outside reference at all, a night's
attempts being judged against each other, which is why it is the cheapest of the three by an
order of magnitude.

```bash
uv run wowperf night https://www.warcraftlogs.com/reports/YOURCODE
```

reads every boss and every pull the report holds and writes them as one page, behind two
dropdowns — a boss, then a pull within it. There is no `--fight`; covering every fight is the
point. Every pull, kill or wipe, is compared against its boss's reference kills — what hit and
killed the raid, why a wipe ended, the damage pace, and a kill's time — and `--no-compare` skips
all of it. The per-player parse comparison is not drawn: `--player` and `--all-players` are not
offered, and the page says so once instead of leaving those families silently missing.
`--deep FIGHT` buys back one named pull's full death anatomy, repeatable; `--no-deaths` drops
death cards from the whole page instead, and the two together are a contradiction the command
refuses. It writes `<code>.night.json` and `<code>.night.html`.

Every boss with at least one pull on the page opens on a summary, led by how the night went at it:
killed on which attempt, or how deep the deepest attempt got. Under that come how fast the kill
was against other kills, why the wipes ended, which abilities kept landing that no reference kill
took, which kept landing harder than they did for the reference kills, and what kept repeating
across attempts. Each attempt is a row saying how deep it got, how it ended, who died first and
how long the raid held after; a row opens its pull. A wipe's own page opens on why it ended, where
a verdict was reached, then on how it started rather than on its death toll; a kill's opens on its
speed wherever a reference kill was drawn to compare it with.

## Reading one character

```bash
uv run wowperf character https://www.warcraftlogs.com/character/eu/<realm>/<name>?zone=<id>
```

takes a Warcraft Logs character page rather than a report, and answers the question one run cannot:
what repeats. For each dungeon of the zone it reads the character's most recent run at their
highest key there, or one level below it, timed or not, and analyses each as `analyze` would. The
page then counts across them: judgements the per-run analysis made again and again, measures that
sat on the same side of the top parses in every run, and a ledger of the group comparisons that
carries no verdict. Nothing is summed across runs.

The zone comes from `?zone=` in the URL or from `--zone`; with neither the command stops and says
where to find the id, since it never guesses the season. The runs are all of one specialisation,
the one with the most ranked runs unless `--spec NAME` names another. `--out DIR` and
`--cache-dir DIR` work as on `analyze`, and `--note FILE` opens the page on a note as it does
there: a headline, a summary and what to work on, each figure written by the tool from the keys
under `figures` in `character.json`. `--player`, `--all-players`, `--no-compare`, `--fight`
and `--throughput-ceiling` are not offered: the subject is the character, the comparison is what
the patterns read, and the runs are chosen by rule.

Everything lands in `out/<region>-<realm>-<name>/`: `character.json` and `character.html`, and
beside them each run's own findings file and report, which the page links to. A run that fails to
load is listed with its reason and the page counts what loaded; a spent point budget stops the
command rather than writing a page the budget shrank. A page needs at least six loaded runs to state
a consistent direction and says so when it has fewer.

## Keeping your keys

`character` reads one key per dungeon to write its page. `wowperf keys` keeps your keys, in a local DuckDB
database under `keys-data/`, so that a question can be asked across weeks of keys with no connection:

```bash
uv run wowperf keys add https://www.warcraftlogs.com/character/eu/<realm>/<name>?zone=<id> --ask
uv run wowperf keys query "SELECT dungeon, keystone_level, own_deaths FROM runs ORDER BY started_at"
```

`keys add` keeps the ranked keys that have a public log, at the highest level of each dungeon and the one
below, or at each `--level` given. A key costs about 30 points of the hourly 3600, and one already here
whole is not fetched again: `--ask` says which would be fetched and keeps none, and `--max-points` caps a
run, which the same command then goes on from, given about 52 points for a first key.
`--guest` keeps somebody else's keys, who asked you to read them, and `keys purge --character <url> --yes`
removes them again, with the notes you wrote on them, but for a key kept for somebody else too, and for a page already written, which it names.

```bash
uv run wowperf keys references https://www.warcraftlogs.com/character/eu/<realm>/<name>?zone=<id> --ask
```

`keys references` keeps the players a character is compared with. For each dungeon, at the level of the best key
kept there, it draws ten players of the same specialisation whose score is nearest in the character's region, and
the ten best of the world. A whole draw over eight dungeons costs about 4,300 points, so it runs into a second hour;
`--count 5` halves it. The players stay the same until the character's best key changes level. `--ask` says what would be
drawn and about what it costs; under a `--max-points` too low for every board, the samples drawn are kept and the same
command goes on with the others.

```bash
uv run wowperf keys page https://www.warcraftlogs.com/character/eu/<realm>/<name>?zone=<id>
```

`keys page` writes one page, in French, under `out/keys/`: each key of the character in the order they were played,
beside the range and the median of both samples, for casts, buffs, debuffs, statistics, deaths and interrupts, with
the talents' code most shared among the best players. It names no other player, and spends nothing.

The page opens on a note, if you write one: what to work on, in order, each point followed by a measure of the page. It
is a file, `keys-data/notes/<region>-<realm>-<name>/<zone>-<specialisation>-<year>-<month>-<day>.toml`:

```toml
status = "validated"            # or "draft", shown and not judged
headline = "Keep the shield up"
summary = "It is on you {buff.195181} of a key, and {buff.195181:best} for the best."

[[work]]
title = "Renew it before it ends"
why = "It falls while you press other spells."
measure = "buff.195181"         # boss, trash, buff or debuff, and an ability's id; or stat.haste, key.interrupts
```

A note states no figure: it names one in braces, and the page writes it. Each point is judged once, on the first eight
keys counted beside the best and played after the day in the file's name, by whether the gap to them closed more than
luck would close it. It takes eight such keys from before that day too.

`keys purge --references` counts the samples and says whose they are, and `--yes` removes them: every one, or with
`--character <url>` that character's, of the season the address or `--zone` names, if one does. `keys query --schema`
lists what can be asked, and `keys load` rebuilds the database from the answers already fetched. Nothing leaves your
machine.

## The raid lab

`wowperf lab` is a component apart, for a raid leader working on one guild's progression. The
commands above read a report and keep nothing but a cache; the lab keeps whole raid nights in a
local DuckDB database under `lab-data/`, beside the kills of other guilds nearest that guild's
item level, and answers the recurring questions from it. Its pages are in French, and read the base
your raid shares in a private bucket, where one is named, for what the local one lacks.

| Command | Reads | Writes |
| --- | --- | --- |
| `lab provision <url>` | every boss pull of one of your reports, from Warcraft Logs, or with `--others` the pulls you name of another guild's | the raw store, then the database |
| `lab follow <url>` | a report while it is being logged, each pull once it is over | the same, and the night page again after each pull |
| `lab references <encounter>` | the boss's kill board, then the kills nearest your latest night's item level, at that boss or, before your first pull of it, at the same difficulty | those kills, filed as another guild's |
| `lab reports <encounter>` | the public reports of the boss's zone, with their pulls of the boss | nothing: it lists those pulls, and names no guild |
| `lab load <url>`, `lab load --all` | the raw store | one report's rows in the database, or every report's |
| `lab night <url>` | the database, and the night's note and plan where there is one | one boss's night page, and its measures as JSON |
| `lab boss <encounter>` | the database | one boss's page across your nights, or of the kills alone before your first pull |
| `lab player <name>` | the database, and the raider's note where there is one | one raider's page at a boss, and its measures as JSON |
| `lab plan <url>` | the database | a draft plan of raid cooldowns, over no existing file |
| `lab query "<sql>"` | the database | the answer to one `SELECT`, printed or written to a file |
| `lab export` | the database | the same rows, other guilds' kills included unless `--ours-only` is given, as files in a private bucket for the raid's officers |
| `lab compress` | the raw store | the large streams still there as plain JSON, under gzip; it only counts them without `--yes` |
| `lab purge` | the raw store, the database and the copy of the shared base, then the private bucket where one is named | nothing: it removes what the lab holds of other guilds, there too, and only counts it without `--yes` |

The first four ask Warcraft Logs, and so do `lab enemies`, which fetches where the enemies of pulls
already here stood, and a page asked for a night that no base holds, which it fetches first;
`--source local` keeps a page offline. All of these print what they spent. `lab provision`,
`lab follow`, `lab references`, `lab reports` and `lab enemies` take `--reserve`, which leaves a share
of the hourly budget unspent so that other commands can still run; a page that fetches leaves the
default share. The other commands of the table spend nothing. Every one but `lab reports` takes
`--data-dir` (default `lab-data/`), and those that write a page take `--out` (default `out/lab/`).
`lab references` needs a night of yours at the difficulty in the database first, at that boss or at
another.

A raid is on the test server for weeks before it opens, and no kill board holds its bosses yet.
`lab reports <encounter>` lists the public pulls of one of them, by the encounter id `wowperf zones`
gives for the test server's zone, and ends on the command that reads the first kill listed:
`lab provision <code> --fight N --others`, which files that pull as another guild's, for `lab query`
to read. `--ask` on either says what it would cost before it spends it, and `--max-points` caps it.

`lab export` and `lab purge` reach the private bucket named in `.env`, and so do `lab query` and the
five pages, `lab night`, `lab boss`, `lab player`, `lab plan` and `lab strat`, when they read the
shared base. An officer who only reads needs only a token that reads: any of the six keeps a copy
of the files under `--data-dir` and counts on stderr those it fetches. A page reads the local
database first, and both as one where that one lacks something of it; `--source` keeps it to one.
`lab query` reads one of the two, the shared one with `--source bucket`, or with no `--source` where
there is no local database: once an officer has a database of their own, it answers in the place of
the shared one, and a line says so. Run `lab export` once the raid is over: it holds the database open for its whole
length, and a load or a page waits for it a minute at most, then fails; `lab follow` says so and
tries again. Several people may send, each with a token that writes, at the same time too. A report
never loses what the bucket holds of it, but for a night filed as ours, which is kept over the same
one filed as another guild's, even where that copy had more. Each export says how many of our nights
it left because the bucket has more of them, and names those where each side has something the other
lacks.

A night page says what killed and how fast, whether the raid is hit too often or does not survive
the hit, who had a defensive up at each blow that strikes half the raid, and what the raid's
cooldowns did, each beside the same kills, with one card per counted death. It opens on a note
where `lab-data/notes/` holds one: drafted by the `drafting-a-lab-note` skill, validated by the
raid leader alone, and held to the rule of a run's note — a figure is named in braces, never
stated. A raider's page is written for that raider to read and names no one else. No page names
another guild, its server or its players.

The lab reads any boss with no file of its own. What only one boss has is kept in that boss's
file under `data/lab/bosses/`.

One invariant differs here, on purpose. The rest of the tool fetches a reference for one comparison
and never keeps a collection of other players' logs. The lab does keep other guilds' kills, in a
local store, by the repository owner's decision of 2026-12-19, and `lab purge` removes them from it.
By their decision of 2026-12-28 `lab export` shares them with the raid's officers alone, in the
private bucket, and by that of 2026-12-30 the officers may send theirs too. Each person has one API
client, their own.

`lab purge` takes them back from the bucket too, for everybody who reads it, after it has removed
them from the store and the database; `--only here` leaves the bucket alone, and `--only bucket`
this machine. The bucket remembers a purge, and a kill fetched before it is not sent again. Where
the bucket does not answer or refuses, it says that they may still be there and exits 1, and the
same command finishes it. Where no bucket is named, it says what this machine recorded sending
there. What an export that was killed had written under `--data-dir` and not sent goes with any `lab
purge --yes`, except with `--only bucket`, or with the next export. Except with `--only bucket`, the
copy of the shared base that `lab query` and the pages keep on this machine loses all it holds of
other guilds; an officer's copy drops them the next time either reaches the bucket.

The design is `docs/plans/2026-12-19-raid-lab-design.md`. `CLAUDE.md`, under "The lab component",
holds what the lab may and may not do, and `.claude/rules/lab.md` the rest: what each block of a
page reads, and each command in full.

## Asking Claude to coach you

The tool gives you a report. The skills give you someone to read it with.

`.claude/skills/` ships with the repo, so a clone already has them. Open Claude Code in the
folder and paste a log URL — *"have a look at this run"* is enough.

- **`analyzing-a-run`** takes it from there: fetches the fight, reads the findings, writes the
  interpretation in plain language, and hands you a finished report. On a key it drafts a note
  and feeds it back through `--note`, so the page opens on what to work on, each figure written
  by the tool; a raid page opens on no note, and the reading comes back in the conversation
  instead.
- **`mplus-analysis`** governs what may be said about those findings — which comparisons are
  sound, which must be withheld, what each confidence badge does and does not licence. It is the
  half that stops coaching from turning into confident invention. It is written around a key and
  a character page; of what only a raid has, it covers the rollups a night page leads each boss
  with, and the raid's own comparison families have no section there yet.

The other five are for other work:

- **`coaching-staff`** answers the open questions of a raid: why a boss does not die, what to work
  on next, what to tell the raid or one player. It names no player as the cause of a wipe, and says
  so when the log cannot answer.
- **`drafting-a-lab-note`** and **`drafting-a-player-note`** draft the note a page of the
  [raid lab](#the-raid-lab) opens on — a night's, and one raider's — for the raid leader to
  validate.
- **`wcl-api`** is read before changing any code that queries Warcraft Logs: the field names
  verified against the live schema, each with the date it was checked, the terms of service, and
  what the queries were measured to cost.
- **`testing/test-driven-development`** is read before writing a test. It sits a level deeper
  than the others, so Claude Code does not surface it by itself.

You can also just ask: *why did we lose the key? Was the third death avoidable? What should I
press earlier next week?* It answers from the findings file — never from the HTML, and never from
what it happens to believe about your specialisation.

Without Claude Code, everything above still works. You read the report yourself.

## What the report holds

A key gets six tabs — Summary, Route & tempo, Deaths, Interrupts, Players, Provenance. A boss
fight gets seven: Route & tempo gives way to Damage and Mechanics, the two axes a boss has in its
place. Every attempt at one boss gets five — Summary, Attempts, Repeats, Best attempt, Provenance —
the night's shape rather than any one pull's anatomy, which stays `raid --fight N`'s work. A whole
report is one page behind two dropdowns, a boss and then a pull, with a summary for each boss and
the raid page's seven tabs for each pull.
A character is four tabs — Summary, Group, Runs, Provenance — with each run's own report beside it.
Its Summary sets the runs side by side: a table for each of casts on bosses, casts on trash, buffs
and debuffs, one row per ability and one column per run.

Each death gets a recap: how it came, from a lethal mechanic or a one-shot to over three seconds, a
health curve, what each ability took, a timeline of what hit you, how you came back, and every
defensive, consumable and teammate external it lists placed in one of seven states at the moment
you died — pressed, ready, on cooldown, or never seen all run, and one of your own defensives you
pressed refined to held or faded by whether its aura was still up when the killing blow landed. A
defensive or external that would otherwise read ready, while its base cooldown reaches before
the log's first second, reads not judged instead — the seventh; a consumable whose window
reaches that far is left off the card instead. A teammate's external has an eighth: "its holder
was dead", in place of ready, on cooldown or not judged; one never pressed stays not seen, and one
given to you just before stays pressed. An external you can cast on yourself, such as Lay on Hands,
is listed among your own defensives too. On a raid boss, a defensive or
external whose base cooldown is 120 seconds or more is judged from the pull's first second all the
same, because our logs of repeated pulls show the game giving it back between two pulls; on the
first pull at a boss, or after a pull of a few seconds, that can be wrong.

The Provenance tab is the one to read when a number looks wrong. It says where each figure came
from.

## What it will not tell you

Being clear about this matters more than the features:

- **Comparisons are withheld rather than guessed.** If the reference run sits more than one
  keystone level away, or fewer than half the pulls match, the tool says nothing instead of
  something misleading.
- **It reports a median and an observed range, never an average.** Below three comparable
  reference runs it falls back to a single reference and says so on the finding.
- **Uptime covers buffs over the whole key and debuffs on every enemy of a Mythic+ key.** Warcraft
  Logs offers no way to scope the enemy-debuff table to a single caster, but its event stream
  names each application's caster, so "what you kept up on enemies" is rebuilt from that stream,
  as coverage of their alive time and reach across them. Raid pulls are not measured yet.
- **A character page counts; it does not diagnose.** A direction says a measure sat on one side
  of the top parses in every run, a difference rather than a mistake, and the floors it needs
  are chosen numbers, not measured ones. The analysis-side findings other than trash overage
  (deaths, missed interrupts, defensives, healing consumables, throughput cooldowns, heavy moments
  of damage) and talent comparisons are not counted across runs, so the page being silent on them
  is not a clean bill.
  Each run's own page still carries them.
- **Nothing here is a DPS ranking.** It is about decisions, not throughput.

## Quota

Warcraft Logs gives each client 3600 points an hour, and every response is cached under `cache/`,
so a second look at a fight you have already read costs a single point. What a first look costs
depends on the command and on how wide you cast it. Measured, against a cold cache, except the two
`analyze` rows of 2026-10-08, whose references were cold but whose own run was already cached:

| Command | Points |
| --- | --- |
| `progression`, every attempt | 3 to 26 |
| `raid --all-players`, a wipe | 65 |
| `raid`, one player, a kill | 63 |
| `analyze`, one player, 2026-10-08 | 107.53 |
| `night --no-deaths`, a whole report | 186 |
| `analyze --all-players`, 2026-10-08 | 298.65 |
| `night`, a whole report | 705 |
| `raid --all-players`, a kill | 878 |
| `character`, eight dungeons, 2026-10-14 | 1090.57 |

Each is one reading on one day rather than a budget: of one report, or for the `character` row,
of one character's eight runs, each in its own report. The dates and the conditions behind them
are recorded in `.claude/skills/wcl-api/references/cost.md`, which is where a new measurement
goes.

**The two `analyze` rows are the readings of 2026-10-08, taken once boss debuff uptime
had added its event stream.** Both ran with the references cold and our own run already cached.
The one-player reading is a +18 Temple of Sethraliss, the same key as the 94.69 reading of
2026-09-23, 20 of its points the debuff stream. The `--all-players` reading is a different key,
74 of its points the stream, and it is the only one of the two with no older cost reading. The
skill records the older spread for the one-player shape as 66 through 94.69, and the older
`--all-players` reading, 190.90 on 2026-09-11, was another report; so do not subtract an older
figure from either row to price the stream. Its own line in each breakdown is that price.

**The two `night` rows are two different reports, both read cold on 2026-10-01 with every pull
compared.** The 186 is a sixteen-pull Heroic report at the `--no-deaths` tier, 83 of it the
comparison; the 705 a twenty-one-pull Mythic report at the default tier, about 130 of it the
comparison. `--no-compare` skips that part. What separates the two rows is mostly the death cards:
the default tier draws one per death and needs an aura table per raider per pull to tell a
defensive that was held from one that had faded, and that single query family was 423 of the
705.

**Whether the boss died is what moves the raid figures, not how many players you name.**
Warcraft Logs ranks kills alone, so an attempt that wiped carries no rankings row, and the
per-player reference sample that dominates the last line is never drawn — `--all-players` on a
wipe costs about what one player costs. Only that last line is worth a thought before you run
it: naming every raider on a kill draws a sample for each of the twenty, and four such runs
would spend the hour. Every command that touches the network closes by printing what it spent,
dearest operation first.

**Running out mid-command costs a wait, not the run.** When Warcraft Logs refuses a request
because the hour's points are spent, the command says so, waits for the reset — up to an hour —
and retries. It stops only if the refusal outlasts that wait, and a second run then pays only for
what the first had not yet cached.

## Roadmap

The project was cut into four slices, and all four have shipped. Each later one reuses the API
client, cache, domain model, findings format, report renderer and skills layer of the first, and
adds analysers on top.

| Slice | Status | What it covers |
| --- | --- | --- |
| 1. Mythic+ post-mortem | **Shipped** | `analyze` — everything described above |
| 2. Single-player raid analysis | **Shipped** | `raid` — your own fight, read against kills of the same boss |
| 3. Raid wipe analysis | **Shipped** | `raid` on a wipe, and `progression` across a night of them. The claim that one raider's action caused another's death was measured and declined |
| 4. Healer analysis | **Shipped** | Healing asks different questions and fails in different ways. Both planned sub-slices built: the group's heaviest moments of damage taken, and whether a healing or group-wide defensive cooldown answered each; and the other healers' side of each death card — where their casts were aimed and which group healing cooldowns read ready (`analyze`, `raid`, `night`). Healing throughput and mana are deliberately left undesigned: healing done depends on how much damage the group took |

Slice 3 declined the one claim it was deliberately slow about: that one raider's action caused
another's death. It was measured on real logs (2026-09-16,
`docs/plans/2026-09-16-progression-analysis-design.md` §2.5 and §9.1). Warcraft Logs attributes
no death to a player, and no mechanic passed between raiders could be told apart from ordinary
class debuffs without encoding boss knowledge. So the tool states what happened alongside what,
and uses no causal verb. What stays open is a descriptive reading, not a causal one: how far a
passed debuff spread on one attempt against the night's best.

Three things stand beside the slices. `night` reads a whole report as one page. `character` took
up the personal run history the first design deferred: one run per dungeon, read as of now. And
the [raid lab](#the-raid-lab) keeps a guild's own nights in a local database, each read beside
the nights before it. Deliberately out of scope: raw combat-log ingestion, since everything
arrives through the Warcraft Logs API, and, outside the lab, trends over weeks.

## Feedback

Open an issue. The template asks for the report code and fight number, which is enough for
anyone to reproduce what you saw.

**Please do not attach the findings JSON or the HTML report.** Both carry the real character
names of everyone in your group, and an issue is public. The report code and a description of
what looked wrong are all that is needed.

## Licence

MIT — see [LICENSE](LICENSE).

That covers this code and nothing else. The combat log data belongs to Warcraft Logs, and your
use of it is governed by the RPGLogs API Terms of Service — §2c forbids holding several API
clients to multiply your hourly budget, and §5d forbids building a standing collection of other
people's logs. Fetching a run on demand and caching it locally is ordinary use; warehousing is
not. Ability icons are Blizzard's artwork, addressed on Wowhead's CDN (`wow.zamimg.com`) and
fetched by your browser when you open a report, so the page carries no image bytes of its own —
and names every ability in text when you open it without a connection.
