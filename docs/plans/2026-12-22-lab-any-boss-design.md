# The raid lab on any boss: one file per boss, one folder per mechanic, and an opening that coaches

**Status:** approved by the repository owner, 2026-12-22. Part A's plan is
`docs/plans/2026-12-22-lab-any-boss-part-a-plan.md`, and part A is merged; what it measured is in its
outcome, at the end. Part B's plan is `docs/plans/2026-12-23-lab-any-boss-part-b-plan.md`, and part B is
built; its outcome follows part A's.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout: the page is
in French, boss knowledge lives under `data/lab/`, a figure comes from tested code or carries the
badge `exploratoire`, and no player is named in this repository.

**Amends:** `docs/plans/2026-12-22-lab-eggs-design.md` §4.1 (what a missing answer does to a pull)
and §5.1 (where the eggs' entry lives).

## 1. The question

Three things, asked by the raid leader on 2026-12-22:
- **Will the lab scale?** It must read Kithix, perhaps soon, and a new raid in February 2027.
  Specific code for a peculiar mechanic is acceptable; a lab reorganised for each boss is not.
- **Does it say what matters?** The lab should work "as a coaching staff": say faster what
  happens and what improves.
- **Can its pages open like the hand-made report of 17 December?** That report opens on a
  headline, key figures beside the previous nights', what to work on in order, and what moved.
  The lab's pages open on a generic sentence and describe one night.

## 2. Decisions taken with the owner, 2026-12-22

- One file per boss and one folder per mechanic. A mechanic is generalised only when a second boss
  needs it; there is no all-configurable engine.
- The night page opens like the 17 December report.
- Computed and written parts stay apart. Claude drafts the summary and « À travailler, dans
  l'ordre »; the owner corrects and validates them before the page is shared. Figures in the text
  come from the lab's measures and are never typed.
- The order: the files and the shared measures, then the opening, then the placement views common
  to every boss.

## 3. What was measured, 2026-12-22

### 3.1 What already knows no boss

Of the 13 sections on the lab's two pages, 11 know no boss and run on both Coiled Altar and
Ula'tek. The other two are « Les œufs ». The eggs took 1,192 lines of their own, and 431 lines
spread over 14 shared files. They also raised the database's schema, which forced a rebuild and
left out the 63 reference kills.

So the base is sound. What does not scale is the way a mechanic plugs into it.

### 3.2 The 19 measures of the 17 December report

Its table « Trois soirées côte à côte » is a list of measures. Each has a label, a unit, a value
per night, sometimes the kills' value, and the direction that is better.

| Kind | Count | In the lab's database |
| --- | --- | --- |
| Any boss: best wipe, pulls reaching a phase, time in a phase | 3 | yes |
| Deaths by one ability per 10 minutes of a phase, on any boss | 3 | yes |
| Stage One's eggs | 5 | yes |
| Tail waves, fangs, Blight Vein, Stage Two's eggs | 8 | not judged |

### 3.3 Its verdict rule fires on noise

The report calls a measure better or worse when the two nights differ by more than 10 %. To test
that rule, each night's pulls were split in two at random, 400 times a night on our three nights.
Two halves of one night should read as no change. The share that did not:

| Measure | Read as a change |
| --- | --- |
| First death, median | 78.2 % |
| Deaths with an own defensive ready | 77.8 % |
| Pulls reaching a phase | 69.9 % |
| Moment of the loss, median | 64.5 % |
| Time in a phase, median | 62.6 % |
| Best wipe (more than 1 point) | 44.8 % |

Between two nights of about 25 pulls, a 10 % gap is mostly luck.

### 3.4 A rule that does not

Deal the two nights' pulls to the two nights at random, many times. If the real gap is rarely
matched, it is not luck. On random halves of the two Ula'tek nights, at a threshold of 10 %, this
rule called a change on 8.9 % of 1,920 comparisons. (The comparisons repeat the same two nights,
so they are not independent.)

From 16 December (25 pulls) to 17 December (27 pulls), up to each pull's loss:

| Measure | 16 Dec | 17 Dec | Gap matched by chance | 10 % rule | This rule |
| --- | --- | --- | --- | --- | --- |
| Eggs lost, series 2 | 39.4 % | 16.8 % | 3 % | better | better |
| Eggs lost to a wave, per 100 | 6.4 | 2.7 | 6 % | better | better |
| Blight Vein deaths, per 10 min of P2 | 21.1 | 6.7 | 1 % | better | better |
| Time in P2, median | 43.6 s | 59.1 s | 3 % | better | better |
| First death, median | 119.1 s | 64.3 s | 10 % | worse | at the threshold |
| Eggs lost, series 1 | 4.5 % | 5.7 % | 83 % | worse | unclear |
| Caustic Waves deaths, per 10 min of P1 | 4.4 | 4.8 | 74 % | worse | unclear |
| Pulls reaching P2 | 36.0 % | 48.1 % | 42 % | better | unclear |
| Moment of the loss, median | 145.5 s | 160.2 s | 41 % | better | unclear |

The four gains that luck does not explain stay. Two alarms and two gains that it could explain
become « pas net » (§7).

### 3.5 The reference kills come back for nothing

The 63 Ula'tek Mythic kills were replayed from the raw store into a throwaway database: 63 loaded,
none incomplete, all named by a stored draw, in 609 seconds, without a request. Only a command to
do it is missing: `lab load` files every report as ours. The eggs design (Outcome, "The reference
kills") says they need `lab references` and its spend; they do not.

They give the kills' column at once. Deaths per 10 minutes of the phase, all of a kill's deaths
against ours up to each pull's loss:

| Ability | Phase | Kills | 17 Dec |
| --- | --- | --- | --- |
| Caustic Waves | P1 | 0.60 | 4.8 |
| Blight Vein | P2 | 0.13 | 6.7 |
| Necrotic Vapors | P2 | 0.00 | 5.2 |

These count all 63 kills. The page's column counts the 50 nearest our item level (§8), so its figures
differ a little: 0.8, 0.2 and 0.0.

## 4. One file per boss

`data/lab/eggs.toml` and `data/lab/wipe_calls.toml` become one file per boss:

```
data/lab/bosses/
  coiled-altar.toml     encounter_id = 3429, and its [wipe_call]
  ulatek.toml           encounter_id = 3492, and its [eggs]
```

- The file holds the encounter's id and one table per thing known about the boss. `[wipe_call]`
  belongs to the base, since it moves every pull's loss. Every other table is named after a
  mechanic.
- Each table keeps its own `verified` date and its comments. The values do not change.
- **A boss with no file is not an error.** It gets every section and measure that knows no boss.
- Refused, naming the file: a table no mechanic claims, two files for one encounter, and whatever
  each table's loader already refuses.

> **Amended 2026-12-23.** The base reads a second table, `[glossary]`: a sentence per spell and per mob
> for the pages' tooltips (`docs/plans/2026-12-23-lab-readability-design.md` §6.3).

## 5. One folder per mechanic

```
src/wowperf/lab/                 the base: names no mechanic
  mechanics/__init__.py          the list: MECHANICS = (EGGS,)
  mechanics/base.py              what a mechanic is
  mechanics/eggs/                rules, judgement, page model, templates
```

A mechanic provides, and the base loops over:

| It provides | The base uses it to |
| --- | --- |
| its name | find its table in the boss's file |
| its rule, read from that table | skip a boss or a difficulty it does not cover |
| its extra requests | fetch and replay them |
| its tables and views | create them |
| its judgement of one pull | fill its tables at load |
| its measures (§6) | build the opening |
| its sections for the two pages | place them where « Les œufs » sits today |

> **Amended 2026-12-26.** A mechanic may ask for nothing and store nothing. It is then read
> when a page is written, from rows the base holds, on our pulls and on the kills near us. It
> has no row in `mechanic_pulls`, and no pull is ever « not read » by it
> (`docs/plans/2026-12-26-lab-doomscale-design.md` §7).

A boundary test holds the shape: only `mechanics/__init__.py` imports a mechanic's folder, and a
mechanic imports the base, never another mechanic. The wheel check in `gate.yml` reads the
mechanics' template folders too.

### 5.1 A mechanic that arrives late

Three things went wrong when the eggs arrived. Each gets a rule:

- **The rebuild.** The base keeps its schema version, 8. Each mechanic has its own version, raised
  when its tables or its judgement change. Only `lab load` and `lab provision` replace a mechanic's
  tables, and only that mechanic's. The page commands replace nothing.
- **The missing answer.** A pull fetched before a mechanic asked for its stream is loaded without
  that mechanic, and `lab load` names it. Today the whole pull is left out.
- **The silent zero.** A table, `mechanic_pulls`, records which version of which mechanic read each
  pull. Where some pulls were not read, or were read by an older version, the page says how many
  and which command reads them. Unread eggs never show as no eggs.

The eggs keep their three table names, `debuffs` included, so today's database opens as it is. A
later mechanic's tables start with its name. A database made before `mechanic_pulls` holds eggs and
no record of who read them, so its pages say those pulls were not read until `lab load` reads them
again.

### 5.2 `wowperf lab load --all`

Reloads every report of the raw store, ours and the other guilds', offline and for no point. It
brings the reference kills back, and reloads every night when a mechanic changes. It takes minutes
(§3.5), so it prints its progress by count, naming no other guild's report.

## 6. Measures

A measure is a key, a French label, a unit, the better direction, a badge, and one part per pull.
A part is either an amount and what it is out of, pooled as a rate, or one value, pooled as a
median. Keeping the parts by pull is what lets one function judge every measure (§7).

The base's measures, on any boss:

| Key | Reads | Pooled | Better | Kills' value |
| --- | --- | --- | --- | --- |
| `pull.loss` | the moment of the loss | median | later | no |
| `death.first` | the first death | median | later | yes |
| `death.own_ready` | deaths with an own defensive ready and unpressed | rate | lower | no: no auras fetched |
| `phase.N.reached` | pulls that reached phase N, past the first | rate | higher | no: always all |
| `phase.N.time` | time in phase N, over the pulls that reached it, while fewer than half got past it | median | longer | no: a kill wants it shorter |
| `death.N.<ability>` | deaths by an ability in phase N, per 10 minutes of it | rate | lower | yes |

- The kills' value of a `death.` measure counts what a kill does for the share of our pulls still
  in the phase at that moment, or still going on a boss that names none. (Amended 2026-12-24 by
  `docs/plans/2026-12-23-lab-contacts-design.md` §8: it was read over the whole kill, which lasts
  longer than our pulls and compared other moments of the fight.)
- Abilities: those that killed at least 5 times over the two nights compared, the 6 most frequent.
  The choice reads the two nights together, so it does not favour a gap between them. One tied with
  the sixth is kept too, and so is one the previous night's note follows, however little it killed.
- Once half our pulls get past a phase, over the two nights compared, the median time in it is the
  phase's own length, and a longer one is no better: `phase.N.time` stops there.
- A boss that names no phase has one `death.<ability>` measure per 10 minutes of pull.
- The eggs add five: lost in series 1, lost in series 2, and lost to contact, to a wave and to
  venom per 100 eggs judged.
- Everything stops at the pull's loss, as elsewhere in the lab. The values therefore differ a
  little from the hand-made report: 16.8 % of series 2 lost on 17 December, against its 18.2 %.

`lab night` writes the measures beside the page, as `<code>-<encounter>.measures.json`: keys,
labels, values, verdicts and badges, and no player. That file is what the writer of §9 reads,
never the HTML.

## 7. The verdict

- The night is compared with our previous night on the same boss at the same difficulty.
- For each measure, the pulls of both nights that have a value are dealt to the two nights at random
  2,000 times, each night keeping as many as it had. When a gap as large as the real one comes up in
  at most 10 % of the deals, the measure reads **mieux** or **moins bien**. (Amended 2026-12-23: every
  pull was dealt, those without a value included. Where few pulls had reached a phase the night
  before, that gave a verdict by luck alone two to four times as often as the one in ten below.)
- Otherwise it reads **pas net**, not « stable »: with 25 pulls, a gap that could be luck does not
  prove that nothing changed. This is the one place where the page departs from the report the
  owner likes.
- The random draw has a fixed seed, so the same database gives the same page.
- The three verdicts are green, orange and red, in that order, and a legend above the first table
  that gives one says what each means. Green and red are one colour to some eyes, so each has a shape
  of its own too: a disc, a ring, a diamond. (Added 2026-12-24, at the owner's request. Orange was
  « moins bien » until then, and also the mark of an ability that hits us too often in
  `2026-12-23-lab-contacts-design.md` section 5; that mark is red now, so that orange says one thing.)
- No verdict when one of the two nights has no value, or on a first night.
- The best wipe gets no verdict: it is a record. It reads « nouveau record » when it beats every
  earlier night in the lab, and none of them killed the boss.
- The badge is `dérivé`. The page's method section says what the rule is, that it treats a night's
  pulls as interchangeable, and that at this threshold about one measure in ten can come out by
  luck alone.

## 8. The night page's opening

In order, above today's sections, which do not change:

1. **The headline and the summary**, from the note (§9). Without one, the boss's name as today.
2. **The key figures**: today's, each with the values of the two previous nights beneath.
3. **« À travailler, dans l'ordre »**, from the note: each point with its measure, tonight's value
   and the kills'.
4. **« Ce qu'on travaillait »**: the points of the previous night's validated note, with then, now
   and the verdict. This is what makes it a follow-up and not a list.
5. **« Ce qui bouge »**: every measure over this night and the two before it, the kills' value, and
   the verdict, in three groups: « Ce qui marche maintenant », « Ce qui recule », « Pas net ». A
   fourth, « Sans verdict », appears when a measure has none (§7).

The kills' column reads the kills the boss page already chooses, nearest our item level. It shows
one pooled value per measure and names no guild, server or player. It is absent under three kills,
by the same rule. On a first night the section is titled « Les mesures de la soirée »: the measures
show with no group and no verdict, and the page says so.

## 9. The note

`lab-data/notes/<code>-<encounter>.toml`: outside git, since it may name players.

```toml
status = "draft"                 # "validated" once the raid leader has agreed to it
headline = "La deuxième série d'œufs tient, les vagues tuent toujours"
summary = "On perd {eggs.lost.2} de la deuxième série, contre {eggs.lost.2:before}."

[[work]]
title = "Les vagues de la queue en P1"
why = "Elles tuent {death.1.1292403} fois pour dix minutes, contre {death.1.1292403:kills}."
measure = "death.1.1292403"
```

- `{key}` is tonight's value with its unit, `:before` the previous night's, `:kills` the kills'.
- **A digit outside braces is refused**, naming its line, except in a phase's name (P1, P2). It is
  the rule `analyze --narrative` already applies.
- The headline and a point's title name no figure. The title comes back on the next night's page,
  where a figure of its own night would pass for that one's.
- An unknown key is refused, and so is `:before` or `:kills` where there is no such value. An unknown
  field is refused too.
- A work point with no `measure` carries the badge `exploratoire`.
- A draft shows « Proposition, à valider » at the top of the page. Only the owner's agreement turns
  it to `validated`. The lab itself never writes a note.
- A short repository skill tells a session how to draft one: read the measures file, order the
  points by what stops the pulls, one measure each, and hand it over as a draft.

## 10. A boss seen for the first time

On the first night of Kithix, or of the new raid:

1. `lab provision` and `lab night`, with no file and no code. The page has why the pulls were
   lost, the defensives at each death, the measures, and the abilities that kill most by phase.
2. The second night brings the verdicts and « Ce qu'on travaillait ».
3. If the raid kills itself in a way the log shows, its file gets a `[wipe_call]`.
4. If one mechanic decides the fight, it gets a folder. The measures say which one to look at.

## 11. Tests

Test first, at the three levels.

- **The move changes nothing.** Before and after part A, the pages of our two Ula'tek nights, of
  our Coiled Altar night and of both bosses are byte for byte the same, each written from a database
  its own code built from the raw store. One exception: the night page's method names the eggs'
  file, which moves, so the two Ula'tek nights differ by that path and by nothing else. The eggs'
  request keeps its exact text and variables, or the raw store would no longer answer it.
- **A second mechanic, in the tests only**, plugs in, is fetched, stored, judged, measured and
  drawn without a change to the base. It is what proves the folder rule.
- **The late mechanic**: a missing answer, an older version, and a pull never read, each seen on
  the page.
- **The verdict**: a real gap, no gap, one value in a night, none, and the same page twice.
- **The note**: a digit, a phase's name, an unknown key, a missing value, a draft, a validated one,
  a point with no measure.
- **End to end**, against the real API, on the sanctioned reports.
- **Live**: both pages on our three nights, with how often each verdict and each state occurred. A
  state that never occurs is a defect until it is explained.

## 12. Parts and spend

| Part | Content | Done when |
| --- | --- | --- |
| A | One file per boss, one folder per mechanic, `mechanic_pulls`, `lab load --all` | The pages are unchanged byte for byte but for the file's path (§11), and the 63 kills are back |
| B | Measures, verdicts, the measures file, the opening, the note, the skill | The 17 December page opens on a note the owner validated |

One plan and one pull request each, A first. Neither spends a point, except the end-to-end tests:
194.39 points at their last run, each time with the owner's yes. Writing to `lab-data/lab.duckdb`
(`lab load --all`) also waits for his go-ahead.

## 13. Not in scope

- The placement views and the zones, which come next, and the 8 measures not judged today.
- The boss page's opening. It keeps « Les soirées ».
- The night of 14 December, which is not in the lab. That of 17 December took about 1,460 points.
- Measures read player by player.
  *Amended 2026-12-25:* designed by `docs/plans/2026-12-25-lab-player-page-design.md`, whose §6
  reads a measure for one raider without changing what a measure is.
- A guess at an unknown boss's mechanics beyond what kills.

## Outcome of part A, 2026-12-22

What each figure rests on: the commands' own output and the plan's throwaway scripts, kept in the
session's scratchpad. The pages before are those of `2cd2ce47`, from a database that commit built.

### The pages

Written from the owner's database after its reload, and compared byte for byte:

| Page | Bytes before | Bytes after | |
| --- | --- | --- | --- |
| Boss 3492, Mythic | 1,437,337 | 1,437,337 | identical |
| Boss 3429, Mythic | 357,272 | 357,272 | identical |
| Coiled Altar, `XYPqZwa1ArTkt76d` | 86,778 | 86,778 | identical |
| Ula'tek, 16 December | 274,084 | 274,093 | the data file's path alone |
| Ula'tek, 17 December | 271,165 | 271,174 | the data file's path alone |

### The reload

`wowperf lab load --all` on the owner's database: 12 min 33 s, 66 reports, 140 pulls, of which 77 are
ours and 63 are the kills of other guilds, which came back for no point. No pull and no kill was
left out. The database opened as it was and gained one table, `mechanic_pulls`.

### Each state of the note, on real data

| Database | Version of the eggs | 16 December | 17 December | Boss 3492 | Coiled Altar's two pages |
| --- | --- | --- | --- | --- | --- |
| the owner's, copied before its reload | this one | 25 not read | 27 not read | 52 not read | no section |
| rebuilt from the raw store | this one | nothing said | nothing said | nothing said | no section |
| rebuilt from the raw store | the next | 25 read by another | 27 read by another | 52 read by another | no section |

All three states occur. What no real report reaches today: a mechanic's tables being replaced, which
needs a second version, and a pull loaded without its eggs, which needs a missing answer. The tests
alone exercise those two.

### The end-to-end tests

`tests/e2e/test_lab_e2e.py`, 3 tests, all passed. On the first run two passed and the kill's was cut
short: Warcraft Logs did not answer its rankings query in time (`httpx.ReadTimeout`), before any
assertion. Run again alone, it passed. The hourly counter moved by 206.76 points over both runs.

### Where the build left the plan

- **What `lab load --all` leaves out.** The plan's closing line gave one cause for every kill left
  out and missed a report with no pull on disk. It now counts both, and says that an answer is
  missing or that the log cannot be read. A damaged file of another guild no longer points to
  `lab provision`, which would file their report as ours.
- **A malformed answer.** An answer on disk that is not what the API promises stopped the whole
  reload with a traceback. The pull is now left out and named, and the rest are loaded.
- **The tables replaced.** `lab load --all` says so too, as a single load does.
- **The folder rule.** The plan's test missed `cli.py`, and a mechanic taken from the list by its
  name. It now lists what may be imported: `base`, `MECHANICS` and `named`.
- **« Aucun œuf sur les pulls lus ».** The plan's sentence spoke of "these pulls", unread ones
  included: the silent zero §5.1 forbids. Both pages now speak of the pulls read.
- **A section that read no pull** draws nothing in the comparison with the kills either.

### Left open

- A malformed events page is still stored when it arrives, then replayed for ever, so that
  `lab provision` cannot heal the pull. This is older than part A, none of the 66 reports holds one,
  and it gets its own change. **Closed on 2026-12-23:** such an answer is refused before it is
  stored, and one already on disk is named with the file to delete
  (`src/wowperf/adapters/wcl/answers.py`).
- The tests of the eggs assume that no other mechanic reads Ula'tek. A second one there breaks about
  twenty of them, all in `tests/`: the next mechanic's plan has to say so.
- The night page's method names `data/lab/bosses/ulatek.toml` in its template, which is wrong as soon
  as a second boss has eggs.

## Outcome of part B, 2026-12-23

What each figure rests on: the commands' own output on the owner's database, the pages written from it, and
the plan's throwaway scripts, kept in the session's scratchpad. A state that none of the three nights
reaches was exercised on a copy, or by the tests alone, and the table says which.

### The pages

Written on the owner's go-ahead. Opening `lab-data/lab.duckdb` added one view, `phase_deaths`; every
table holds as many rows as before, and nothing was fetched.

| Page | Below the opening |
| --- | --- |
| Ula'tek, 16 December | sections identical, every tooltip kept, 16 added |
| Ula'tek, 17 December, on its note | sections identical, every tooltip kept, 19 added |
| Coiled Altar, `XYPqZwa1ArTkt76d` | sections identical, every tooltip kept, 13 added |
| Boss 3492 and boss 3429, Mythic | one line of the theme alone |

**The 17 December page opens on a note the owner validated**, drafted from the measures file with the
skill `drafting-a-lab-note`: a headline, a summary and three points, each followed by one measure.
This is what §12 says part B is done by.

### Each state, on the real nights

| | 16 December | 17 December | Coiled Altar |
| --- | --- | --- | --- |
| Nights compared | 1 | 2 | 1 |
| Kills the column reads | 50 | 50 | none |
| Measures judged, the best wipe aside | 16 | 18 | 13 |
| `mieux` | 0 | 5 | 0 |
| `moins bien` | 0 | 2 | 0 |
| `pas net` | 0 | 11 | 0 |
| no verdict, for want of a night before | 16 | 0 | 13 |
| « nouveau record » | no | yes | no |
| Note | none | a draft, then validated | none |

> **Amended 2026-12-23.** A fourth night of ours, 30 Mythic Ula'tek pulls of 21 December, was loaded
> the same day, and its page shows the first two states of the table below: « Ce qu'on travaillait »,
> its three points judged, two `pas net` and one `moins bien`, and two nights before the page's own.
> Of its 17 measures judged, 5 are `moins bien`, 12 `pas net` and none `mieux`. The 17 December note
> it follows was validated after that night was played, so the page says how the measures moved, not
> whether working on the points paid.

What no page of the owner's showed on 2026-12-23, before that night:

| State | Why | Exercised |
| --- | --- | --- |
| « Ce qu'on travaillait », its points judged or with no measure | no note for 16 December | on a copy with a sample note, and the tests |
| Two nights before the page's own | two nights of one boss are in the lab | the tests |
| « Sans verdict » beside judged measures | every measure has a figure on both nights | the tests |
| A followed measure the two nights cannot give | as above | the tests |
| A followed phase that half the pulls now get past | no note follows the time held in a phase | the tests |
| A kill of ours | none is in the lab | the tests |
| Pulls a mechanic did not read | the eggs read all 52 of our Ula'tek pulls | on a copy, 7 and 1 counted, and the tests |

### The end-to-end tests

`tests/e2e/test_lab_e2e.py`, 3 tests, all passed, over two runs. In the first, the wipe's and the Mythic
pull's passed, and the kill's was cut short before any assertion: Warcraft Logs did not answer its
rankings query within the client's 60 s (`httpx.ReadTimeout`). Run again alone, it passed. The hourly
counter moved by 160.85 points over the first run and 48.50 over the second. This query of this kill
had timed out twice before: at part A, and at `2026-12-20-lab-across-nights-design.md` §12.3.

### Where the build left the plan

- **The verdict deals only the pulls that have a value** (§7, amended). The final review found that the
  rule as designed gave a verdict by luck too often where few pulls had reached a phase the night
  before. Simulated with nothing changed between two nights, 500 tries a case: 17.6 to 42.6 % as it
  was, 7.0 to 10.0 % as it is. No verdict of the three nights changed.
- **`phase.N.time` stops over the two nights compared** (§6, amended), so that a phase passed faster
  never reads `moins bien`. A point that followed it says so on the next page.
- **Pulls a mechanic did not read** are counted on the page and in the measures file's `unread`, for the
  nights compared, with the command that reads them again. The plan's code dropped the counts, which
  part A's rule forbids (§5.1). The verdict is still given, on the pulls that were read.
- **Only our pulls and the chosen kills are read**: a kill the page does not use could name an ability
  or make a measure appear.
- **A death on the very millisecond a phase opens** stopped the page with an error. It no longer does.
- **A digit refused in a note names its line**, as §9 asks; the plan's code could name another. The
  other refusals name the file, and quote the key or the field.
- **A figure in a note's prose carries its badge in its tooltip**, not beside it: a pill inside a
  sentence breaks it.
- **The skill** was corrected against §9 and the code, since the plan's text claimed more than either.
  A drafting session names nobody; the raid leader may add a player of their own raid.
- **`lab night` writes its messages in UTF-8**, or a refused note's French was garbled on Windows.

### Left open

- An older night's kills column is chosen among the kills loaded when the page is written, so a later
  `lab references` can move it. Our own figures cannot move.
- How many pulls a figure rests on is said in the header alone. On the Coiled Altar night, the time held
  in the log's fourth phase rests on 6 pulls of 25, and the table does not say so.
- A report with no date sorts first, and its page would read « Première soirée ». None is known.
- `PullFacts` and `DeathFacts` name two classes each, in `base_measures.py` and `night_model.py`.
- Older assertions of `tests/e2e/test_lab_e2e.py` look for a text in a whole page inside an `assert`:
  a failure would print a real page, names included.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-any-boss-part-a` plan (pull request #73): "Conflicts found"

Each is a place where the design and the code, or two parts of the design, disagree. The plan
picks one side and says why; none is settled silently.

1. **"Byte for byte the same" (§11) vs the page that prints a path.** The night page's method names
   the eggs' data file, `data/lab/eggs.toml`, which this part renames. That path must change, so
   the two Ula'tek night pages differ by it and by nothing else. Measured on the prototype: the
   Coiled Altar night and both boss pages are identical, and each Ula'tek night differs on one line,
   by nine bytes. The design's §11 and §12 were corrected with this plan.
2. **« Aucun œuf lu sur ces pulls » lost its second half.** Today that sentence, shown on a night
   with no egg at all, ends « ou des pulls chargés sans le flux des débuffs ». The new note says
   exactly that, with a count, so the sentence stops at the first reason. No real night shows it.
3. **"Today's database opens as it is" (§5.1) vs the record of what was read.** A database made
   before `mechanic_pulls` holds eggs and no record of who read them. The plan does not fill the
   record in: that would state a version nobody noted. So the owner's own database opens, keeps its
   rows, and its pages say « 25 pulls n'ont pas été lus » until a reload. Task 9 reloads it. The
   byte comparison is therefore made on databases built from the raw store, before and after. The
   design's §5.1 and §11 were corrected with this plan.
4. **"Mechanic imports the base" (§5) vs import cycles.** The store imports the mechanics to create
   their tables, and a mechanic needs the store's helpers. Two modules sit below both, and neither
   names a mechanic: `lab/database.py` (tables, rows) and `lab/pull.py` (one pull in memory). The
   design's tree does not show them.
5. **"A later mechanic's tables start with its name" (§5.1) vs `debuffs`.** The eggs keep all three
   names, so `debuffs` breaks the rule it introduces. `mechanics/base.py` names it as the one
   exception, and Task 8 refuses two mechanics that declare one table.
6. **"Its measures" (§5, the table).** Measures are part B's. `Mechanic` gets no member for them
   here: an unused abstract method would be a guess at part B's shape. For the same reason the
   tests' own mechanic is fetched, stored, judged and drawn here, and measured in part B.
7. **"Naming no other guild's report" (§5.2) vs a damaged file.** A raw file that cannot be read has
   to be deleted by hand, so its path is printed on either side, and the path holds the report's
   code. Nothing else names a report of another guild: what cannot be loaded is counted.
8. **A broken `[wipe_call]` now stops the pages too.** Today a broken `wipe_calls.toml` stops the
   load and leaves the pages alone, since the pages read only `eggs.toml`. With one file per boss,
   the page commands read the file, so whatever is broken in it refuses them. Better: the page
   would otherwise print a method its data did not follow.
9. **The eggs design says the kills need `lab references`.** They do not (§3.5). The refusal of an
   outdated database (`SchemaOutdated`) repeats it; Task 5 points it to `lab load --all`.
10. **A kill of another guild is never "not read".** It asks no mechanic for anything, so it gets no
    `mechanic_pulls` row and never counts in the note, which counts our pulls alone.
11. **A mechanic's own style vs pages that do not move.** Every page carries every mechanic's
    `style.css`, even a boss's that has none of them. The eggs' styles are on the Coiled Altar's
    pages today, and a page whose theme depended on its boss would be harder to check.

### The `lab-any-boss-part-b` plan (pull request #76): "Conflicts found"

Each is a place where the design and the code, or two parts of the design, disagree, or where the
design leaves a choice open. The plan picks one side and says why. Those marked † were corrected in
the design with this plan.

1. **The kills' figures of §3.5 are not the page's.** † The design counted all 63 loaded kills. The
   page shows the 50 nearest our item level, by the boss page's rule (§8), so Caustic Waves reads 0,8
   and not 0.60, and Blight Vein 0,2 and not 0.13.
2. **« Three groups » (§8) vs a measure with no verdict (§7).** † On a night that has one before it, a
   measure can still have no verdict: one night has no value, or too few deals give both one. It goes
   in a fourth group, « Sans verdict », drawn only when it holds something. On a first night there is
   nothing to group, and the section is titled « Les mesures de la soirée »: nothing moves yet.
3. **« Longer is better » (§6) vs a phase we get past.** † Once half our pulls that reach a phase get
   past it, the median time in it is the phase's own length, and a longer one is no better. The
   measure is given only below that half.
4. **« The 6 most frequent » (§6) vs a tie, and vs a followed point.** † An ability tied with the sixth is
   kept with it, since nothing separates them. An ability the previous note follows is measured
   however little it killed since: « Ce qu'on travaillait » would lose its point exactly when the
   work paid off.
5. **The kills' column belongs to the night, not to today.** `lab boss` compares our *latest* night. A
   night page written again next month must not change, so its kills are those near its own night.
   For the same reason a night pulled later is not on it.
6. **A figure in a title (§9 does not say).** † Refused, as Task 6 explains.
7. **`:before` in a point that comes back.** « Ce qu'on travaillait » shows the point's title and its
   measure, not its `why`: that sentence was written about another night.
8. **A followed measure that is gone.** The previous note may follow a measure that tonight's pulls no
   longer give. The row says « Les pulls de ces deux soirées ne donnent plus cette mesure. », and a
   point without a measure says « Aucune mesure ne suivait ce point. ». Neither is refused: that note
   was valid when it was agreed to.
9. **The best wipe has no verdict (§7) but is quotable.** `pull.best` is in the measures file and a note
   may name it. The page draws it in the header alone, never among the measures.
10. **« Nouveau record » after a kill.** A best wipe is a record only while no earlier night killed the
    boss, and only when there is an earlier night to beat.
11. **"Today's sections do not change" (§8) vs the shared theme.** One rule of `theme.css` changes, as
    Task 8 explains. It moves the badges of both boss pages, and nothing else on them.
12. **"Hand it over as a draft" vs "the 17 December page opens on a validated note" (§12).** No agent can
    finish this part alone. Task 10 drafts the note and stops until the owner has agreed to it.
