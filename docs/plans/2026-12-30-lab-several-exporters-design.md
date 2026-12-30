# Several people send to the shared base, and nothing is lost

**Status:** approved by the owner on 2026-12-30, the four choices of section 9 included, and built the same day by
pull request #201. It has run on the real bucket since (section 8). The owner decided that day that the officers send to
the bucket too, the kills of other guilds included. Writing the plan corrected sections 3, 4, 5, 6 and 8, each
where it says so; what the build settled is under "What its plans settled".

**Amends:** `2026-12-28-lab-shared-base-design.md`: section 4 ("One person exports at a time", the sweep, and what
`--ours-only` takes back), section 6 (the purge and the way back), section 7 (who holds a token that writes) and two
lines of section 10.

It is built after pull request #198, whose rule for reading two bases as one (`bases.py`) it uses to send them as one.

## 1. What is wrong today

`lab export` was written for one sender. With two, on made-up bases and a bucket in memory (2026-12-30):

| What happens | What it does to the bucket |
| --- | --- |
| Someone sends a night with fewer pulls than the bucket's | theirs replaces it, and the pulls are lost |
| Two exports run at once | the manifest written last forgets the reports of the other |
| An export ends while another is sending | its sweep removes the other's files, which no manifest names yet. The other then names them, and no mirror can be brought up to date any more |
| An officer runs `lab export --ours-only` | every kill of another guild goes, for everyone |
| An officer exports after a purge | the kills that were purged come back |

None of it has happened: on 2026-12-30 the owner's base and the mirror of the bucket held 167 reports alike, one where
the base has more, and eight that only the base has.

## 2. The rules

1. **The manifest is written only over the one that was read.** Otherwise the sender reads it again and decides again.
2. **A report never loses what the bucket holds of it.**
3. **No export removes what another is sending.**
4. **A purge is remembered in the manifest**, and what was fetched before it does not come back.
5. **An export takes nothing of other guilds back.** Only a purge does.

The command holds these rules, not the key. Cloudflare's page on R2 tokens limits one to a bucket and names no limit to
a folder (read 2026-12-30), so whoever holds a key that writes can remove anything in the bucket with another program.

## 3. Writing the manifest

R2 accepts a write on a condition and refuses it with HTTP 412 where the condition fails, judged at the moment of the
write (its page on the S3 API, read 2026-12-30). `obstore` 0.12.1 asks for it: `mode="create"` where no manifest was
read, and `mode={"e_tag": ...}` with the tag of the one that was.

- **Refused, the sender reads the manifest again and decides again** for the report in hand: it may have nothing left to
  send. It waits a short random time between tries, and gives up after a number of them, saying that others are sending.
- **A refusal is not always a stranger's.** A write that landed but whose answer was lost is sent again by the client,
  and refused because of itself. A manifest read back that is byte for byte the one just written is therefore a success.
- **A purge writes the same way**, and so does any other change of a manifest.
- **A file that goes while the sender is reading it** is no error where the manifest has changed since: somebody replaced
  that report, and the sender decides again. (Found while writing the plan.)

## 4. What an export may replace

The digest says that two versions of a report differ, not which one has more. **Its parts** say it: for each pull, the
row in each table that says what was read of it.

| Table | What a row says was read |
| --- | --- |
| `fights` | the pull |
| `mechanic_pulls`, `upkeep_pulls`, `enemy_buff_pulls` | a mechanic, the bands, the enemies' buffs, each with the version that read it: a later version has more |
| `cheat_death_pulls`, `detail_pulls` | the cheat deaths, the talents and ratings |
| `enemy_cast_positions`, `enemy_positions` | any row: the places of the casters, of the enemies |

No other table counts: a rule that is corrected may well leave a pull with fewer rows. A test holds each table of the
lab to be in this list or named as one that says nothing, so that a stream added later is not forgotten.

The manifest does not hold the parts. The sender fetches those tables' files, for the reports that differ alone: one of
176 on the owner's base today.

| The report | What the sender does |
| --- | --- |
| Not in the bucket | sends it |
| Ours, and the sender has every part the bucket has | replaces it. With the same parts and other rows, the last to send is kept |
| Ours, and the bucket has every part and more | leaves it |
| Ours, and each has something the other lacks | leaves the bucket's, and says so, with what fetches the rest: `lab provision`, and `lab enemies` for the pulls that lack their enemies' places or their buffs, which the first never fetches for a pull already here. Then the export goes through. Two versions of a night are never mixed |
| Ours on one side, another guild's on the other | ours is kept, whole: it is our own log. Where the bucket's is ours, the export says how many reports it left so. A report filed as ours by mistake can so no longer be corrected by a later export, only by hand (below) |
| Another guild's on both sides | sends the two as one: every pull of either, each from the side with more parts, the sender's where both have the same, the bucket's where each lacks one. The report's files are fetched for that |

**A report filed as ours by mistake leaves the bucket by hand**, in this order: its entry is taken out of
`v<N>/manifest.json`, and nothing else in that file is changed; then its folder, `v<N>/ours/<code>/`, is removed. In the
other order the manifest names files that have gone, and no mirror can be brought up to date until its entry is out. Whoever still holds it as ours would send it there again.

Where the two sides read a mechanic at different versions, its tables come from the later one alone, since their columns
may differ. A kill either side drew is a reference, with its earliest draw. The kill boards' tables are sent as one too:
each guild's oldest kill, and one name a partition.

## 5. Files on their way

- **Each sending has a folder of its own**: the digest, then a random part. Two people who send the same rows no longer
  write in the same place, so removing one's files never removes the other's.
- **An export removes at its end what is its own**: the files it sent and ends up not naming, and those of the rows it
  replaced. An officer who is fetching those at that very moment asks again, as today. (This section said that they stay
  a day: they cannot, since a file's age counts from the day it was sent.)
- **Any other file no manifest names goes only once it is a day older than the manifest**, both dates being the bucket's
  own. That is what an export that was killed leaves. The files of ours that no manifest names at all stay, as today.

## 6. A purge that lasts

- **The manifest gains `withdrawn`**: for each boss purged, or for all of them, the date of the last purge.
- **A kill fetched before that date is not sent.** Its date is the earliest `fetched_at` of its answers in the raw store:
  of nine real kills read, five had been completed on a later day. It is read only for the kills of a boss that was
  purged. One whose raw files are not there has no date, and is not sent either.
- **It holds pull by pull.** A report with a kill of two bosses keeps the other one.
- **A boss's rows of the kill boards are sent only where every draw held here is later than the purge.**
- **The sender is told**: how many kills stay out, the date of the purge, and the command that removes them here.
- **A new schema version starts with the purges of the earlier ones** it can read.

  > **As built:** of every other version it can read, the later ones too. A version removed from the bucket by hand and
  > sent again would else forget a purge that a later one remembers.


**A purge while someone is sending.** The purge lists the files first, then writes the manifest, even where it takes
nothing out of it, then removes each file of other guilds it had listed and that the manifest does not name. No date is
compared: what is sent after the list was made is not on it. The manifest also gains `cleared`, the last time somebody
was about to remove such files whatever their age, as a purge refused for its boss does too. On the other side, whatever
was sent before is void: a sender who finds a new purge or a new `cleared` in the manifest sends its files again under
another name, or not at all. Section 8 shows that neither rule does without the other.

**Who a purge is for.** `lab purge` keeps its meaning: this machine, then the bucket. An officer who only wants the disk
space back would empty the bucket for everyone, so:

- `--only here` leaves the bucket alone, and `--only bucket` leaves this machine alone;
- without `--yes`, the count says that the bucket's part goes for the whole raid.

`--ours-only` sends our reports alone and touches nothing else. `lab purge --only bucket` takes its place as the way
back.

## 7. Moving to it

- **An older `wowperf` refuses the new manifest**, since it holds a field it does not know, and says to update. That is
  wanted: an older export would break every rule here. The officers who only read have to update too, from the first
  manifest this code **writes**. An export with nothing to send writes none, and shuts nobody out: until one has sent
  something, or a purge was made, an older `wowperf` can still export by its own rules.
- **The keys come last.** The owner makes in Cloudflare one key "Object Read & Write" per officer who sends, on this
  bucket alone, once that officer's `wowperf` is up to date. A key is revoked alone.
- **Fetching stays personal.** An officer's kills come from their own Warcraft Logs client (§2c): the bucket gathers what
  each fetched for themself.
- **`CLAUDE.md` and `.claude/rules/lab.md`** change with the pull request that builds this: who sends, what
  `--ours-only` does, and "one person exports at a time", which goes.

## 8. How it is checked

**The rules were tried first**, on 2026-12-30, in a model of the protocol: three senders and, one time in two, a purge,
at once on a bucket in memory with real conditional writes, 6,000 times. No night lost a pull, no kill was lost, no
manifest named a file that was gone, no purged kill or file of one was left. In 1,000 runs with one rule taken out:

| Without | Runs that went wrong |
| --- | --- |
| the write on a condition | 897 lost pulls of a night, 863 lost a kill |
| the parts | 827 lost pulls of a night, 490 lost a kill |
| the memory of a purge | 479 brought a purged kill back |
| what was sent before a purge being void | 20 named a file that was gone |
| the purge sparing files later than its write (then by their dates) | 51 named a file that was gone |
| a folder of its own for each sending | 18 named a file that was gone |

With the purge that lists before it writes, 12,000 more runs went wrong in none, and 32 in 1,000 did once what was sent
before a purge was no longer void. The model knows neither a sender killed partway nor an answer that is lost: those are
for the tests.

**The whole of it was then built in a throwaway copy**, to cut the plan from code that runs. The tests make another
export or a purge run at each step of an export, by hand and not by chance. Each of these fourteen rules was taken out
in turn, and a test went red each time: the write on a condition, the parts, the kills sent as one, the purge remembered
for the kills and for the boards, what was sent being void, a folder of its own, the young files spared, the list made
before the write, the purges a new schema version starts with, ours kept over theirs, the earliest draw, a mechanic a
later wowperf read, and one's own write taken for a stranger's refusal. Two of them had no test at first, and have one now.

`obstore`'s folder has no write on a condition, and its store in memory has. The suite keeps its folder, whose files the
tests look at and age, with a condition judged by the tests themselves, and one test holds it to what the memory does.

**The first export was rehearsed on the real base** the same day, read from the mirror, with nothing sent: 167 reports as
they are, eight kills the bucket lacks, one report of another guild that goes from one kill to three, no night of ours
replaced, 16 MB, 3.4 seconds.

**On the real bucket**, on the owner's word, in the test bucket: creating twice, writing over the right tag and over an
old one, and writing over a manifest that has gone, for which Cloudflare's page gives no status. Run the same day: it
takes the first of two creations and the write over the right tag, and refuses the three others.

**On the real base**, again once it was built: the same rehearsal, with the same figures. The first export with this code
then sent what it had said, nine reports of other guilds and 16.2 MB, in fifteen seconds. Every file the manifest names
was there after it, the bucket and the base held the same reports and pulls, and a second export sent nothing.

## 9. Choices the owner confirmed

1. **Each side has something of one of our nights:** the bucket's stays, and the sender is told what to run. Joining them
   would mix two readings of one night.
2. **A purge holds for everyone, the owner included.** A kill comes back only once it is fetched again, for points.
3. **`lab purge` still reaches the bucket by itself**, and `--only here` is the exception. A purge asked for other guilds'
   sake must not depend on an option someone forgot.
4. **Everyone updates before the first export made with this code.**

## 10. What is left out

- **A record of who sent what.** It would name people in the bucket, and no rule needs it.
- **Undoing a purge.** Fetching the kills again does it.
- **A lock.** One left by an export that was killed would stop everyone.
- **Keys that open one folder.** Two buckets, ours and theirs, would come near it, for twice the settings: worth it only
  if a key must one day go to someone who may not touch the kills.
- **Automatic export.** A command run by hand, as before.

## What its plans settled

What the build settled against the text above, beside the notes in it.

- **A purge under way is noted on the machine that makes it**, in `shared/purge-<boss>.txt`, or `purge-all.txt` for
  every boss, from before anything goes until every schema version remembers it. What tells the boss of a purge goes
  first: this machine's kills, then the names in the manifests. One that the bucket stopped was so refused when it was
  run again, its boss being known nowhere, and the versions it had not come to never remembered it. The manifests could
  not tell: one that remembers the purge says nothing of the versions that do not, and files no manifest names belong to
  no boss.
- **What was sent more than half a day before it could be named is sent again**, as after a purge. A machine that slept
  meanwhile may have had its files swept as a day old, and would name files that are gone. Half of the day leaves room
  for a clock that runs slow.
- **What a later `wowperf` wrote is left alone, on every side**: a report with a later version of a mechanic or of any
  other part, or with a table this code does not declare, and the kill boards alike. This goes before "ours is kept,
  whole". The export counts them and says to update.
- **A copy that would be replaced is read whole.** Section 4 leaves out a mechanic's tables that another version wrote.
  Counted so, a night of ours would take the place of one with a part it lacks, so every part of the bucket's copy
  counts there (`every`, in `copies.py`), whatever version read it.
- **`--only bucket` knows a boss** by a kill the bucket holds at it, by one this machine's records name, or by the note
  of a purge under way. Any other boss is refused, nothing is remembered, and the files no manifest names go all the
  same: the exit is 0 where there were some, 1 where there was nothing to finish. It is 1 too where a version of the
  bucket cannot be read, and where the bucket stops the purge.
- **A purge of what the bucket does not hold is written all the same**, since another officer may hold it: the count
  says so before `--yes`.
- **A manifest that names nothing is no base.** A purge writes one at its own schema version where nobody has sent
  anything. A mirror is emptied after it, then refused as where the version is not there.
