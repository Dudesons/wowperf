# One reading of dead, and of ready, on a raid boss

**Status:** proposed on 2026-12-28. The repository owner approved its two rules the same day, in
conversation, as recommendations on issue #146: the core takes the lab's reading of a dead player,
and on a raid boss a cooldown the game gives back is ready from the pull's first second. He read the
six choices §9 lists, which the measurements of this document brought up, and approved them the same
day. Built the same day by pull request #163, whose plan corrected this document at §4.3 and §5,
where each says so. §11 holds what the build settled, and what it has not run.
**Area:** the core's `dead_at` and its one predicate for "not judged", and what the lab stores and
draws from both. It settles points 2 and 4 of issue #146. Point 5 waits for a raid night followed
live, and is not designed here.

## 1. Two contradictions on one page

A night page of the lab can say two things of one player at one instant.

1. **Dead and alive.** A healer brought back who has cast nothing since reads « En vie » in the
   other healers' rows of a death card, and their external is counted under « dont le porteur était
   mort » on the same card. The first is the core's `dead_at`, which takes a resurrection row as a
   return. The second is the lab's `_read_externals`, which waits for a cast.
2. **Ready and unknown.** A healer's group cooldown not pressed yet in the pull reads « prêt » under
   « Cooldowns de raid », and « dont on ne sait rien » on a death card of the same minute. The first
   is the lab's `standing_at`, which takes the game to give these cooldowns back between two pulls.
   The second is the core's predicate, written for a Mythic+ key, where a press before the timer is
   invisible and nothing is given back.

Each rule is sound where it was written. This design keeps one of each pair, on what our own logs
show, and says where the other one stays.

## 2. Decisions

- **A player is dead until their first cast.** A resurrection row no longer makes them alive. The
  owner approved it on 2026-12-28; he had kept the same rule for « Cooldowns de raid » on
  2026-12-27.
- **On a raid boss, a cooldown of 120 s and more is judged from the pull's first second.** One not
  pressed yet in the pull is ready, on the card as under « Cooldowns de raid ». The owner approved
  the rule on 2026-12-28, and the length with §9. The length comes from the measurement of §4.1 and
  from nothing else: no written source says what the retail game gives back today.
- **A key is not touched.** Nothing here measures a keystone run, and the rule of
  `2026-09-29-not-judged-before-the-log-design.md` stands there as written.
- **The lab's stored rows are rebuilt once**, for both rules together.

## 3. Dead until the first cast

### 3.1 The rule

A player is dead at an instant when they died before it and the log shows no cast of theirs later
than 1.2 s after their latest death before it, up to the instant.

A player can therefore be dead several times in one pull. Each death opens a stretch of its own,
which their first cast later than 1.2 s after it closes. One brought back who dies again before
casting has been dead all along, with two deaths counted. The three readers of §3.3 already read
the latest death before the instant; this document changes what closes a stretch, not that.

A cast is the one sign of a return that every way back leaves. A resurrection accepted is followed
by a cast. A self-resurrection is an ordinary cast with no resurrection row. A player who released
and ran back leaves no event at all until they cast
(`.claude/skills/wcl-api/references/events.md`).

The 1.2 s are the lab's, from `2026-12-26-lab-raid-cooldowns-design.md` §4.3: the log still writes
casts for a player who has just died, up to 1,023 ms after the death on our nights, and no true
return came before 1,390 ms.

### 3.2 What the logs say

Measured on a copy of the lab's database of 2026-12-27: eight reports of ours, 238 Mythic pulls.

- Of the 100 resurrections of five of those nights, 13 are followed by no cast of the player brought
  back until the pull ends. For the others the first cast comes 3.2 s after the row in median, and
  more than 8.3 s after it for a tenth of them (issue #146, measured 2026-12-27).
- Of 17,504 rows of another healer on our death cards, 65 read « En vie » by a resurrection row
  alone, with no cast since the death. They come from four resurrections. **In all 65, that healer
  casts nothing more until the pull ends.** Eight of the 65 are on a death before the loss, the ones
  a night page draws.
- Those healers' group cooldowns stand on the same cards as 73 pressed within their base cooldown,
  16 « mort », read ten seconds earlier, and **9 « prêt »**: nine times a card says that a button
  was ready whose holder never stood up.
- No row is alive today by a cast within the 1.2 s alone. The border moves nothing on these rows.

So where the two rules disagree on our nights, the resurrection row is wrong every time. The other
direction costs a few seconds: a player brought back reads dead until they press something.

### 3.3 Where it is read

| Surface | Today | After |
| --- | --- | --- |
| The core's `dead_at` (`domain/analysis/cooldown_reading.py`), read by `healer_side` for the other healers' rows and by `read_cooldown` for each group cooldown, on a card and at a heavy moment | no resurrection row and no cast since | the rule of §3.1 |
| The lab's `_read_externals` (`lab/card_rows.py`), for the holder of an external | no cast since | the rule of §3.1: it gains the 1.2 s |
| The lab's `_read_absences` (`lab/cooldown_rows.py`), for « Cooldowns de raid » and the plan | no cast later than 1.2 s after the death | unchanged |

The 1.2 s become one constant of the core, beside `dead_at`, which the lab's two readers take from
it. The two readers stay SQL, read when a page is written. One table of cases holds the three to the
same answers: a death, a cast in the border, a resurrection row alone, a first cast after it, and
a second death after that cast.

The core's pages follow, on a key as on a boss: a healer brought back in a key reads dead on a death
card until their first cast, and a heavy moment that their cooldown did not answer says that its
holder was dead. Both err toward saying less of a player, which is the direction this project
allows.

**Added on 2026-12-28, after pull request #163.** The table leaves out one reader: the core's death
card listed a teammate's external as ready, or on cooldown, without asking whether its holder was
alive, where the lab's card says it. The repository owner chose, the same day, to name them on a
line of their own, « Its holder was dead », after « On cooldown » in « What the others could give »,
on a key as on a boss. The order is the one `read_cooldown` asks in: an external never pressed stays
« Not seen », since a talent not taken looks the same, and one pressed in the last ten seconds on
the dying player, or on no target the log names, stays « Pressed », since it was given. The rule is `recap.with_dead_holders`, apart from
`availability_at`, whose states the lab stores as they are and reads its own dead holders beside:
no stored row changes, and the schema's version does not move.

### 3.4 What it does not touch

Four other rules read a return from death, each for its own question, and stay as they are:
`alive_over_time` (the alive chart and the wipe verdict, by resurrection rows), `return_of` (how a
player came back, on a card), `seconds_until_next_action` (what a death cost in a key), and the
Doomscale mechanic's reading of a place logged after a death. None of them says whether a button
could be pressed.

## 4. Given back between two pulls

### 4.1 What the logs say

The core measured this once, on another raid's Heroic night, and found no sign of it
(`2026-09-29-healing-cooldowns-design.md` §5): the earliest press of the same answer in a later pull
came at 0.85 of its base cooldown, and talents alone explain that. The lab found one on our nights,
for one ability (`2026-12-26-lab-raid-cooldowns-design.md` §4.3). Neither told a cooldown given back
from a cooldown shortened by a talent, and base cooldowns are far above the real ones: inside one
pull, 7,156 of 14,139 presses of a listed ability under 120 s follow the one before by less than its
base cooldown.

So each player is measured against themself. Their **own least gap** is the shortest time between two
of their presses of one ability inside one pull of the night: the cooldown they really have, talents
included. A **pair** is two presses in a row of that ability by that player with a pull's end between
them. It **can tell** when the second pull began sooner than 0.9 of that gap after the first press:
without a gift from the game, the button could not be pressed as the pull began. It **shows** a
cooldown given back when the second press itself comes sooner than 0.9 of that gap.

On the same eight reports, over the 170 abilities of `data/defensives.toml`, `data/externals.toml`
and `data/throughput_cooldowns.toml`, for the players with at least two gaps of their own:

| Base cooldown | Pairs that can tell | Show a cooldown given back | of which in the pull's first 20 s |
| --- | --- | --- | --- |
| under 120 s | 72 | 18 | 18 |
| 120 s | 245 | 163 | 133 |
| 180 s and more | 216 | 70 | 8 |

- **At 120 s and above, the game gives them back.** Two pairs in three show it at 120 s, and one in
  three above. The others do not say the opposite: the player pressed later than they could have.
  Fifteen of the seventeen abilities of 120 s with such a pair show it, and twelve of the fourteen
  of 180 s and more, Spirit Link Totem, Rallying Cry, Divine Hymn, Tranquility and Aura Mastery
  among them.
- **No listed cooldown lies between 120 s and 180 s**, so the line can only be drawn at one or the
  other, and the logs put it at 120 s.
- **Under 120 s, four abilities of seventeen carry all 18**: Shadow Blades, Arcane Surge, Celestial
  Conduit and Frostwyrm's Fury, listed at 90 s. Touch of Karma, Anti-Magic Shell and Ironbark show
  none in 30 pairs. Whether the game gives those four back, or their real base cooldown is longer than the one
  listed, is not known. They stay under the line, and read « not judged » as today.
- **It does not depend on waiting.** Our raid starts a pull 76 s after the one before in median, and
  within 180 s of it 203 times in 230. A cooldown of three minutes is ready as a pull begins because
  the game gave it back, not because time passed.
- **After a very short pull, nothing is known.** Three pairs follow a pull of under 30 s, and none
  shows a cooldown given back. After a pull of 30 to 60 s, 42 of 58 do.

**The logs are the rule's only ground.** No list of what the retail game gives back today was found.
What was found is a hotfix note of 2021 and notes about Classic: the first is five years and several
expansions old, the second is about another game, and the owner asked on 2026-12-28 that the rule
rest on neither. A later patch can move the line, and `verified_given_back` in §4.2 dates the
measurement for that reason.

All of it is one raid's Mythic pulls, on one patch.

### 4.2 The rule

On a pull of a raid boss, a cooldown whose base is at least the season's
`cooldowns_given_back_seconds` is judged from the pull's first second: where no press of it lies
between the pull's start and the moment, every charge of it is there.

Everything that comes first in each reading stays first. A cooldown never pressed in the log read is
still unseen, a press in the window still counts, a holder who is dead is still dead, and a press
inside the base cooldown still spends it. Only the last question changes: whether an unseen press
before the log could have spent the button. On a raid boss, for these cooldowns, it could not.

The length is a constant with no source in the API, so it goes in `data/season.toml` under `[raid]`,
with the day it was verified and what it was verified on:

```toml
cooldowns_given_back_seconds = 120.0
verified_given_back = "2026-12-28"
```

### 4.3 One predicate, one more input

The core asks the question in one place, `window_inside_log` (`domain/analysis/defensives.py`), and
repeats it inline in `ready_at` (`domain/analysis/throughput.py`). Neither knows a boss from a key,
and `LoadedFight` is written to keep it so. The rule therefore arrives as an input beside the visible
origin, which only a reader of a raid boss fills. The domain reads no file, so the length is loaded
outside it and handed in: by the commands `raid` and `night` for the core's raid pages, to the
analysis and to the page alike, and by `lab/judge.py` for what the lab stores, with `lab/night.py`
for the peaks. A key's commands pass nothing, and every reading of a key is what it is today.
*Corrected by the plan:* this paragraph had `encounter_service` fill the input, which a module of
the domain cannot.

What reads the predicate, and so follows on a raid boss:

| Reader | What changes there |
| --- | --- |
| `state_of`, through `availability_at`: the dying player's own defensives and teammates' externals on a card | `unjudged` becomes `ready` for a cooldown of 120 s and more |
| `read_cooldown`, through `healer_side` and the heavy moments: the healers' group cooldowns | `not judged` becomes `ready` |
| `defensives_up_at`: the finding "died with a defensive available", and its pooled night version | a death early in a pull is judged for those cooldowns, and counts in the denominator |
| the player timeline's not-judged stretch at the opening of a cooldown's row | nothing: the timeline is a key's, and no raid page draws one (*corrected by the plan*) |
| the lab's `peaks._what_was_left` | as `state_of` |

Consumables do not change: a category whose window reaches before the log is still left off the
card.

### 4.4 What it moves on our nights

On the deaths before a loss, the 928 a night page draws cards for:

| Rows that read « not judged » today | All | 120 s and more: ready after | Under 120 s: unchanged |
| --- | --- | --- | --- |
| Healers' group cooldowns | 431, on 201 cards | 431 | 0 |
| Teammates' externals | 613 | 591 | 22 |
| The dying player's own defensives | 63 | 48 | 15 |

One card in five carries a healer's cooldown « dont on ne sait rien » today. All of those rows are
of a cooldown pressed later in the same pull: one never pressed in the pull has no row.

**A measure moves.** `death.own_ready`, « Morts avec un défensif prêt et non pressé », counts a
death where an own defensive reads ready. Night by night, at each boss:

| Night | Deaths counted | Ready today | Ready after |
| --- | --- | --- | --- |
| 1 | 70 | 26 | 27 |
| 2 | 76 | 4 | 7 |
| 3 | 32 | 9 | 10 |
| 4 | 30 | 7 | 8 |
| 5 | 140 | 26 | 29 |
| 6 | 132 | 13 | 14 |
| 7 | 100 | 22 | 25 |
| 8 | 108 | 26 | 30 |
| 9 | 120 | 37 | 40 |
| 10 | 120 | 28 | 33 |

One to five deaths a night, one to four points. Every night is read again under the same rule, so a
verdict still compares like with like, and a note that names the measure in braces is written with
the new figure the next time its page is. The raider's page reads the same rows for what a player
had left at each death, and moves with them.

## 5. The core's raid pages

`wowperf raid` and `wowperf night` read the same predicate through `encounter_service`, and follow:
one rule for every surface that asks is why the predicate exists, and a card and a finding
that disagreed on one page would be the defect this design removes.

The finding "died with a defensive available" names a player, and the core's raid pages read any
raid's log, where §4.1 measured one raid. Before the core's raid pages take the rule, the plan
therefore runs §4.1's measurement on the pulls of `cW38jmwdnZfbHVL4`, from the warm
cache, offline. Either it shows cooldowns given back there too, or it has too few pairs that can
tell to say anything, and the rule goes ahead on our nights alone. If it has pairs
that can tell and none shows a cooldown given back, the plan stops there and the owner decides: the
lab alone would then take the rule.

**Measured by the plan, 2026-12-28.** The report holds nineteen boss pulls of eight bosses, eleven
of them at a boss already pulled, where this section first said fifteen repeated pulls.

| Base cooldown | Pairs | Can tell | Show a cooldown given back |
| --- | --- | --- | --- |
| under 120 s | 638 | 0 | 0 |
| 120 s | 271 | 7 | 0 |
| 180 s and more | 206 | 15 | 4 |

At 180 s and more it shows cooldowns given back, for four abilities of five; three of the four
pairs are of one transition between two pulls. At 120 s it says nothing: in all seven pairs the
second press came after the player's own cooldown had run anyway, so none could show a cooldown
given back and none denies one. The rule goes ahead by the criterion above, and **the line at 120 s
rests on our nights alone**. The owner read this result on 2026-12-28 and kept 120 s for the core's
raid pages as for the lab: our nights show it, nothing denies it, and the findings that judge by it
stay `inferred`.

## 6. What is stored, and the reload

`death_defensives`, `death_healers`, `death_healer_cooldowns` and the lab's `findings` are written
at load by the core's rules, and hold no version of them. A changed rule with unchanged columns
leaves stale rows without a word until `lab load --all` is run, and a night loaded after the change
would then stand beside nights loaded before it, with `death.own_ready` counted two ways.

So the change raises the lab's `SCHEMA_VERSION`, though no table changes shape, and its docstring
says that a stored judgement whose rule changes raises it too. The database is then refused until it
is rebuilt, offline, by `lab load --all`, which took 26 minutes the last time. One reload serves
both rules.

`_read_externals`, `_read_absences`, `standing_at` and the peaks are read when a page is written,
and need none.

## 7. Tests

Test first, each shown able to fail.

- **`dead_at`:** a resurrection row alone leaves the player dead; a cast within 1.2 s of the death
  does too; the first cast after it brings them back; a boundary at 1,200 ms and one millisecond
  later. `test_dead_until_a_resurrection_or_a_cast_says_otherwise`, and the tests of the healers'
  side and of the heavy moments that hold a resurrection row to mean alive, are rewritten to the
  rule, not deleted.
- **One table of cases** for `dead_at`, `_read_externals` and `_read_absences`, so that the three
  cannot drift apart again. `test_an_owner_brought_back_is_dead_until_their_first_cast` loses the
  sentence that says the difference is "not to be settled here".
- **The predicate:** on a raid boss, a cooldown of exactly the season's length is judged from the
  first second and one a second shorter is not; with no length passed, every existing test of
  "not judged" passes unchanged, on a clock with a non-zero origin. `unseen`, a press in the window,
  a spent cooldown and a dead holder still come first. A two-charge ability with one press early in
  the pull reads ready.
- **Each reader of §4.3**, once, on a raid boss and on a key.
- **A key's pages do not move:** the Mythic+ goldens are byte for byte what they were, unless one
  holds a healer brought back, which §3.3 moves and the plan counts first.
- **The lab:** the stored rows of a pull under both rules; the page's method lines, which say today
  that the game's gift is "supposé", say what was measured.

**Live, not optional.** On a copy of the lab's database, reloaded: the counts of §3.2 and §4.4 before
and after, row for row, and how often each state of a card's three groups occurs, a state that never
occurs being a defect. The core's `raid` on the canonical kill and wipe, from the warm cache. The
lab's and the core's end-to-end tests, on the owner's word.

## 8. What it cannot say

- **Which abilities the game leaves out.** The rule is a length read off our logs, and what the
  game's own rule is, no current source says. An ability of 120 s and more that the game does not
  give back would read ready when it was not. None is known. Guardian Spirit and Aspect of the
  Turtle show nothing in 14 pairs, which says only that nobody pressed them early.
- **The first pull at a boss.** No encounter ended just before it, so nothing was given back, and a
  button spent on the way there would read ready. Ten of our 238 pulls are a first pull, and hold 25
  of the 431 healers' rows and 32 of the 676 others. « Cooldowns de raid » already reads them ready.
- **A pull after a pull of a few seconds**, as §4.1 says: nothing is known after one of under 30 s.
- **A button pressed just before the pull.** The log does not hold the press, and the gift came
  before it. Looked for by its effect, already up at the pull's first millisecond, on the rows of
  our nights that read « not judged » before this design: none of the 691 defensives and externals
  is in that case, and 13 of the 449 healers' cooldowns are, all Ascendance. Where such a pull
  holds a later press, it comes 18 to 113 s in, under the 180 s of its base cooldown, so the early
  effect had probably not spent it. A cooldown whose effect has another name escapes the count.
- **Talents.** A base cooldown listed at 120 s or more that a talent takes under it is still read by
  its base.
- **A cooldown never pressed in the pull.** The card has no row for it and counts it as « aucun
  pressé dans ce pull » or « Pas touché du pull », where « Cooldowns de raid » reads it ready if it
  was pressed anywhere that night. Of the 8,014 group cooldowns listed for the healers of our cards,
  3,065 are in that case. The two blocks say different true things there, and this design leaves
  them.
- **A press exactly one base cooldown before** reads ready under « Cooldowns de raid » and spent on a
  card, and `ready_at` counts no charges where the two others do. Both predate this.

## 9. Choices this document makes, for the owner

The owner approved the six on 2026-12-28.

1. **The line is at 120 s, and not at 180 s.** §4.1 is the reason.
2. **The core's raid pages follow the lab**, after the check of §5.
3. **The first pull at a boss is read as the others.** The other choice keeps « not judged » there,
   on the card and under « Cooldowns de raid » alike, and asks every reader whether a pull follows
   another: 57 rows, for a case nobody has seen go wrong.
4. **The 1.2 s go into the core's rule**, though they move no row of ours: one rule in three places
   cannot have two borders.
5. **The schema's version is raised** for a change of rule. The other choice is a version of the
   stored judgements of its own, as a mechanic has, with pages that say how many pulls an earlier
   rule read. It is more to build for a reload that costs half an hour.
6. **A cooldown never pressed in the pull stays as it is** (§8).

## 10. Documents the build changes

`.claude/rules/core.md` and `.claude/rules/lab.md`, where they state either rule;
`.claude/skills/mplus-analysis/SKILL.md`, which says that on a raid a cooldown carries over from the
pull before; `.claude/skills/wcl-api`, if the border is recorded there; the page's method lines
under « Cooldowns de raid » and « Fiches de mort »; and issue #146, whose points 2 and 4 close with
the build.

## 11. What its plans settled

Its plan, `dead-and-ready-on-a-boss`, was built whole in a throwaway copy before it was written, then
built from its own blocks in the repository: pull request #163.

**Where the design was silent or wrong.** §4.3 and §5 were corrected with the plan. The rest is here.

1. **One listed raid cooldown is shorter than the length**: Evangelism, 90 s. « Cooldowns de raid »
   reads it ready before its first press of a pull, as it reads every one, and a death card of the
   same minute would say « dont on ne sait rien ». The second contradiction of §1 therefore survives
   under the length. `standing_at` stays as §6 leaves it, and its method line keeps « supposé » for
   the shorter ones. Our nights hold no such row: our raid presses no group healing cooldown under
   120 s.
2. **The very millisecond of a death.** `dead_at` and the card's reader ask for a death before the
   instant; « Cooldowns de raid » reads the player dead at it. No page judges a button at that
   millisecond. The table of cases leaves the instant out and says why, and a test of the core pins
   `dead_at`'s side.
3. **The length a load judged under is stored nowhere.** It is part of the rule, and a patch can move
   it: edited alone, it would leave stored rows judged under the old one beside peaks and method
   lines read under the new. One test holds the length and the schema's version together, and the
   comment beside the length sends its editor there.
4. **A state our nights no longer reach.** No healer's group cooldown reads « dont on ne sait rien »
   on any of our 238 pulls: every one our raid presses is of 120 s and more. A group cooldown under
   the length still reaches it, and the offline tests do. The words stay on the page for an external
   or an own defensive under the length.
5. **The deaths page has almost no room left**: 37 bytes under its budget, which did not move. The
   French sentence on the two pulls the measurement says nothing of is short for that reason.
6. **"A raid boss" is, in code, any fight `raid`, `night` or the lab reads.** A dungeon boss logged
   outside a keystone run and read by `raid` is judged by the length too. Nothing measures it.
7. **"Ready is understated, never invented" was no longer true on a raid boss.** The pages said it
   beside the sentence naming the pulls where ready can be wrong. On a raid boss, the claim now sets
   aside the reading before a cooldown's first press of the pull; a key's sentence did not move. The
   lab's « jamais l'inverse », the method of the raider's page and of the boss page, the
   repository's `README.md` and the `mplus-analysis` skill took the same correction. The plan
   named none of these sentences.
8. **A known limit of the core's raid page.** A death card with no Healers note shows an own
   defensive or an external ready early in a pull with no word of the rule. How often is not
   counted: the core's live runs below have not been made.

**On a copy of the lab's database, reloaded on 2026-12-28.** Eight reports of ours, 238 pulls, 928
deaths before a loss on both sides, schema 9 before and 10 after. The figures of §3.2 and §4.4 are
reached row for row:

| On the cards a page draws | Before | After |
| --- | --- | --- |
| Healers' group cooldowns not judged | 431 | 0 |
| Healers' group cooldowns ready | 166 | 597 |
| Healers' group cooldowns of a dead holder | 43 | 49 |
| Teammates' externals not judged | 613 | 22 |
| Teammates' externals ready | 499 | 1,090 |
| The dying player's own defensives not judged | 63 | 15 |
| The dying player's own defensives ready | 232 | 280 |
| Other healers read dead | 105 | 113 |
| Other healers read alive | 3,559 | 3,551 |

Every other state counts what it did, no consumable row differs, and no row was lost. Over every
death of ours, the loss's cascade included, 449 healers' cooldowns, 643 externals and 48 own
defensives become ready, and the 65 healers of §3.2 read dead. Of their cooldowns, 76 follow them: 9
that read ready, and 67 of the 73 within their base cooldown. The other six keep their state,
because a cooldown is read where the run-up opens, ten seconds before the death, and those healers
died after that. Of the findings, `defensives.unused` goes from 884 to 909 and `healing.spikes` from
238 to 248; no other moves. `death.own_ready` moves as §4.4 says.

The page of our latest night was written from that copy and read. Its 42 cards of a pull's first two
minutes hold 49 healers' cooldowns « prêt » and none « dont on ne sait rien », words the whole page
writes twice, where it wrote them 71 times before.

**The external of a dead holder, on the core's cards**, counted on 2026-12-28 on the cached logs,
offline. Of the 45 fights our findings files name, 28 were read; the other 17 could not be read
from the cache alone. The states of a teammate's external there:

| Externals on the cards drawn | 18 keys, 61 cards: before | After | 10 boss fights, 36 cards: before | After |
| --- | --- | --- | --- | --- |
| Ready | 95 | 92 | 42 | 40 |
| On cooldown | 76 | 75 | 194 | 187 |
| Its holder was dead | — | 4 | — | 9 |
| Pressed | 7 | 7 | 16 | 16 |
| Not judged | 31 | 31 | 1 | 1 |
| Not seen | 17 | 17 | 195 | 195 |

Of the externals not seen, 2 and 17 are of a dead holder, and stay as they are. A boss's cards stop
at the loss: over all 177 deaths of those boss fights, cards nobody draws included, 80 externals
read ready, and 415 on cooldown, whose holder was dead. No external not judged was of a dead
holder; the offline tests hold that case.

**Not run when the pull request was opened**, each waiting for the owner's word: `wowperf raid` on
the canonical kill and wipe, the end-to-end tests of the core and of the lab, whose calls the build
changed, and the reload of the owner's own database, which the raised schema refuses until then.
