# What the lab must answer for a raid's strategies

**Status:** approved by the owner on 2026-12-29 for lot 1, which is built and was checked on ten
kills of Kith'ix the same day (section 3), and for lot 2 the same day, built and not yet run on a real character
(section 4). Lots 3 and 4, and each paid read, wait for the owner's word.

**Amends** `2026-12-21-lab-references-design.md` §4 (a second way to choose kills). **Would amend**, once lot 3 is built,
`2026-12-27-lab-caster-places-design.md` §8 (an enemy's movement).

Every figure given as measured was read offline on 2026-12-29, on a copy of the lab's base, but for the ten kills of
Kith'ix loaded that day for 297 points.

## 1. The need

`raid-strats` prepares the raid's strategies and asks the lab's base its questions. Preparing Kith'ix (encounter 3513,
Mythic) took some forty throwaway scripts and reads of Warcraft Logs outside the lab. The lab is to answer these
questions itself, on any boss, in four lots: one pull request each, in order, each from `main` once the one before is
merged.

## 2. What is there already

| Asked | In the base today | Missing |
| --- | --- | --- |
| 1. When enemies cast | `enemy_casts`: the start and the end of each cast, as two rows; `phase_visits` | pairing the two, the n-th occurrence, the summary |
| 2. Where a player is at a moment | `positions`: 0.35 s between two places of a player at the median | the place between two of them |
| 3. Who is hit | `damage_taken`, with role and place; `contacts.py` counts hits on one player, for our nights | the players one landing hits together |
| 4. The lowest life | `hit_points` on 88 % of the hits players take and 83 % of the cast rows | the question itself |
| 5. Cooldowns in a window | `casts`; the lists of cooldowns are in `data/`, not in the base | a view that joins the two |
| 5. The « moments » | read around one of our nights at the boss | they do not do: Kith'ix has no night of ours |
| First add dead | **`boss_adds` has it**: arrival, death and wave of each copy | nothing |
| 6. A character's kills | `character` reads that page's address, for Mythic+ | the raid side |
| 7. A ceiling in points | `--reserve`, and a ledger of what each request cost | the ceiling, the estimate |
| 8. An enemy's path | its place as a cast ends (`caster_places`) | the rest |
| 9. Buffs on enemies | one band in all of `buff_bands`: the request asks for our side alone | the request |

**The base held no pull of Kith'ix** when this was written, but Ula'tek, The Coiled Altar and Nymrissa Wavecaller.

## 3. Lot 1, offline: the questions as views

Nothing is fetched, no table changes and `SCHEMA_VERSION` does not move for it. New places are in **yards**; `positions` and
`caster_places` keep their hundredths, which `raid-strats` divides today. No view gives a player's name: an actor id, a
class, a specialisation and a role.

Two of the questions take a moment or a window, which a view cannot. DuckDB keeps **table macros**, functions that
answer a table; one stored in a base is read back through `lab query`'s own door. `lab query --schema` lists them, and
the mirror of the shared base has them too.

| Name | One row for | What it says |
| --- | --- | --- |
| `enemy_spells` | a cast | spell, caster and copy, `occurrence` in the pull, start and end since the pull, phase, visit of that phase, occurrence and start since it opened |
| `spell_schedule` | a spell's n-th occurrence, over the kills | median, min and max of the start and of the end, casters, `kills` that have it out of `kills_in_all` |
| `spell_schedule_by_phase` | the same, numbered in each visit of a phase | the same, since the phase opened |
| `player_places_at(at_ms, longest_gap_ms := 2500)` | a player of a pull | their place between the two readings around the moment, NULL where those are further apart; the gap |
| `spell_hits` | a player hit | spell, `occurrence`, role, place, whether it took anything, whether it is a tick |
| `spell_hit_counts` | an occurrence that hit players | how many players, by role, and how many it cost something |
| `lowest_life(from_ms, to_ms)` | a pull | the lowest share of a life the log states of the living in the window, whose, when; the deaths beside |
| `listed_cooldowns` | a cooldown a specialisation has | the project's lists: `raid`, `own` or `external` |
| `cooldown_presses` | a press | `raid`, `own` or `external`, whether a raid cooldown reduces damage, when, by which specialisation |

**The rules.**

- **A start is paired with its end** when the next row of the same spell by the same copy of the same caster is that
  end. Of the 23,998 casts of Ula'tek's 107 kills, 10,461 pair, 2,527 have a start alone, such as an interrupted cast,
  and keep an empty end, and 11,010 an end alone, an instant spell. Of those paired, 97 % last within 0.1 s of their
  spell's median, and nearly all the others are two spells also cast at half their length. A cast the log files under
  the environment, such as our own Anti-Magic Zone, is no enemy's.
- **Casts of one spell share an occurrence** where each starts within 1 s of the one before, whoever casts: four adds
  casting together are one occurrence of four casters.
- **Hits of one spell share an occurrence** within 500 ms, the lab's own rule for a contact. At 1 s, a spell that
  strikes every second would be cut at random, its hits coming 989 ms apart. Such a spell has one occurrence a
  strike, unless it ticks on several players each in their own time: those hits may run on as one, up to 46 s on
  Ula'tek, and `spell_hit_counts` gives the first and the last.
- **2.5 s between two readings**, `raid-strats`' own rule. Hiding known places and guessing them back, the error is
  0.5 yd at the median and 2.3 at the 90th percentile for gaps of 1 to 2 s, 1.2 and 4.1 for 2 to 3 s, 1.7 and 6.4 for 3
  to 5 s. Gaps of 2 s or less cover 97 % of the time, of 3 s or less 99 %.
- **Kills are grouped by side and by `drawn`**, whether `lab references` drew them near our level, so that lot 2's
  kills never mix with those.
- **The cooldowns are the lists the pages read**, written into the view when the base is opened to be written.

**A base gains its views the next time a command opens it to write**, a load or a page. `lab query` alone does not.
*(No longer: since the same day `lab query` makes the views of its own code in memory, at each question, and still
writes nothing. See section 3 of `2026-12-28-lab-shared-base-design.md`. Nor does a command that opens the base to
write make them again where they are already those of its code: a mark in the base says so, `_mark` in `store.py`.)*

**Tried on Ula'tek's 107 kills**, one question each, in a second and a half at most: Mother's Wrath starts at 0:21.9 (0:21.7 to 0:22.0)
and ends at 0:27.0, in 107 kills of 107; 2,127 of 2,140 players have a place as the second one lands.

**Lot 1 is done** when, on loaded kills of Kith'ix, one question each gives what the owner measured:

| | Measured on 10 public kills | Asked of |
| --- | --- | --- |
| Dark Devastation | starts 0:19, 0:39, 2:08, 2:28, ends 4 s later | `spell_schedule` |
| Extinguish | starts 0:29, 2:18, ends 7 s later | `spell_schedule` |
| First Voidweaver dead | about 0:19, then 2:11 in the second cycle | `boss_adds` |

`raid-strats` also has a Dark Devastation at 1:02 and 2:51 and an Extinguish at 1:11 and 3:00, in the intermissions. If
the log casts them under the same spell id, the times above are occurrences 1, 2, 4 and 5, and 1 and 3. The kills loaded
will not all be the same ten: a gap is shown, and no view is bent to close it.

**Checked on 2026-12-29**, on the ten kills nearest our level, of 4:43 to 6:11. They do share one id, and every
occurrence below is in ten kills of ten:

| | Asked for | Found, at the median | Spread over the kills |
| --- | --- | --- | --- |
| Dark Devastation, 1, 2, 4 and 5 | 0:19, 0:39, 2:08, 2:28 | 0:19.0, 0:39.0, 2:08.0, 2:28.0 | 0.12 s at most |
| its length | 4 s | 4.0 s | |
| Extinguish, 1 and 3 | 0:29, 2:18 | 0:29.0, 2:18.0 | 0.11 s at most |
| its length | 7 s | 7.0 s | |
| First Voidweaver dead, first cycle | about 0:19 | 0:18.2 | 0:15.9 to 0:26.3 |
| the same, second cycle | about 2:11 | 2:09.1 | 2:07.6 to 2:12.9 |

The Voidweavers die one to two seconds earlier than in the owner's sample. What the players do sets that moment, and
these are not known to be the same kills.

**What its plan settled:**

- A moment is given in milliseconds, which the functions take, and beside it in seconds, to read. `spell_schedule` is in
  seconds alone.
- **The dead are not the lowest life.** A killing blow leaves 0, which would hide how low the living went: it is left out,
  and `deaths` counts who died in the window.
- **An occurrence of several casters** goes from the first start to the last end, and belongs to the phase it opened in.
- **A function's argument may be any column of the asker's.** DuckDB pastes it into the body, where `start_ms` read as
  the pull's own and the answer was wrong without a word: each body now reads its arguments before it names a table.
- **The cooldowns' lists are a view of their own**, `listed_cooldowns`, that `cooldown_presses` joins.
- The base and the mirror make their views by one function, `make_views`, so that neither can lack one.
- Read on a copy of the real base: of 48,373 casts, 18,480 pair, 4,305 have a start alone and 25,588 an end alone.
  **No pull loaded comes back to a phase**, Kith'ix's included, whose log keeps one phase over its cycles: `visit` has
  only been above 1 in the tests.
- On Kith'ix, 370 casts of 716 have no end: 345 are eggs, nearly all killed before they hatched, and the others were cut
  short by their caster's death, the change of phase or the end of the fight.

## 4. Lot 2: the kills of one character

**`wowperf lab references 3513 --character <url>`** reads the kills Warcraft Logs ranks for that character at the boss,
at `--difficulty`, and loads them as other guilds' kills. The address is read by the parser `wowperf character` uses.

- **Apart without a new table.** Our comparisons choose among the kills of `reference_kills`. These get no row there,
  so no page reads them, and `drawn` is false in the views. One a later draw chooses joins the comparisons then, as any
  other.
- **Any raid size**, since the comparisons never see them.
- **One kill logged twice counts once.** A ranked kill is one the lab holds where a pull of the same boss and difficulty
  starts within 10 s of it by the clock and has a player of that character's name: nobody is in two kills at once. A
  logger's clock can be wrong, so one within half a day that lasts as long, to 0.2 s, is the same kill too. It is told
  before anything of the kill is fetched, where comparing whole rosters would cost 4 points a kill. The one already
  here is kept, ours included. A ranked kill whose report is one of ours is set aside too, as the draw does.
- `--item-level` and `--count` are refused beside `--character`. The character's name is in no line printed.

**`--max-points N`**, on `lab references` and on lot 3's command, counts what this run spends, over an hour's reset too,
where `--reserve` is a share of the hour. A kill whose estimate does not fit in what is left is not started. No request
is sent once less than 8 points are left: a request's cost is known only from the next one's answer, the dearest page of
events on record cost 3.3, and the closing quota read costs 1. So the ceiling holds even where the estimate is wrong, as
long as no page costs more than that. The query an hour's reset leaves unpriced counts as 3.5. What anything else spends
on the same API client meanwhile counts too, since the counter is one for both: the run then stops early.
What a stopped kill had fetched stays, and is not paid for again once the answer that says over which window it was
fetched is among it; a kill stopped before that one, its first requests, is fetched whole again.

**The estimate** is printed once the board or the character is read, before any kill: a kill's length times the points a
minute, 6, just above the two measured: 5.9 on Ula'tek (58 points for 9:51), 5.4 on Kith'ix (28 for 5:12). It asks
nothing, as today: a low `--max-points` is how to see it without paying for the kills.

**`--ask`, so that `raid-strats` says what it needs**, approved by the owner on 2026-12-29. Beside the same options, it
fetches nothing and answers in JSON: the boss, the difficulty and the number of kills asked for, how many the
base holds, how many are missing, their estimated cost, and the command that would fetch them, under a `--max-points`
that leaves 45 points for the board and the 8 kept in hand. With `--character`, only what is held of that character is known. `raid-strats` can call it
and show the answer; the owner runs the command, under `--max-points`. So a request never spends by itself, and there is
no queue to keep.

- Offline, it counts the kills held; it cannot say which ones are missing, for that is on the board, 12 points for
  Kith'ix, or on the character's page.
- The estimate takes the length of the kills held of that boss. With none held, it says that the cost is not known
  rather than give one.

**Checked live on 2026-12-29, for 6 points**, on one of our raiders at two bosses: the ranking lists every kill, not the
best one alone, two on Mythic and four and seven on Heroic, as many as its own count. What the command takes from it:

- **It must name the difficulty and ask for every patch** (`partition: -1`): left out, the API answers for the highest
  difficulty and the latest patch alone, and a kill of an earlier patch would be missing without a word.
- **A kill logged twice happens.** Our Mythic kill came back under the report of another logger, 0.4 s from ours by the
  clock and 0.1 s from its length. The ranking gives one report a kill, not always the one held here, so the clock tells
  them apart from a second kill, never the report's code.
- A character costs one point a boss and difficulty, before any kill.
- A kill with no public log has no report to read, as on Mythic+: it is counted and said, never fetched.
- Not known: whether a Heroic ranking with no `size` leaves out some raid sizes. Mythic has one size alone.

**What its plan settled:**

- **A kill is kept apart by a mark in the raw store**, an empty file in its directory. A load gives a row of
  `reference_kills` to any kill a stored board page names, chosen or not, and a draw keeps whole brackets: on Kith'ix,
  with 10 kills loaded of the 50 the pages look for, a recruit's kill would have joined them at once. The mark survives
  `lab load --all`, goes with a purge, and is removed by a draw that chooses the kill.
- **A request answered without a quota reading counts for 3.5** until the next reading, since whether a failed one is
  charged is not known. The one way left past the ceiling is the client's own retries of one request after a timeout or
  a server error: two by default, 7 points, if they are charged.
- **A kill that reaches the ceiling partway is counted as left out, and the run goes on**: a kill after it may be on disk
  and ask for nothing. Each kill is judged on its own estimate, so a short one can still fit after a long one did not.
- `--max-points` must be above 8, or not one request could be sent.
- **A kill held under its own report is asked for again**, since that is free unless it lacks a stream. One held under
  another report is not.
- **The realm is not compared**, only the name: a namesake would have to be in a kill of the same boss that passes for theirs.
- **A kill of ours the base lacks is filed as another guild's.** Nothing in the ranking says which guild is ours without
  keeping guilds' names.
- The ranking is not kept in the raw store: it names guilds, and costs a point to ask again.
- **The first real character, on 2026-12-29:** three Mythic Kith'ix kills ranked, all fetched, for 87.14 points where 95
  were estimated. The comparisons kept the same kills, and the three stay apart in the views. Two of them were one kill
  in two logs whose clocks sat 27 minutes apart, 17 ms from each other in length, which the clock alone let through: the
  length was added to the rule for it. Of 5,671 pairs of unrelated Mythic Ula'tek kills, 3 % are within 0.2 s, so the
  length counts only beside the character and the half day.
- `--ask` gives a ceiling rounded up to ten points, with 45 for the board: 12 were spent on Kith'ix's, but two full
  brackets of Ula'tek's cost 36. Where the cost is not known, the command holds `--max-points <points>`, for the owner to
  fill in, so that none is without a ceiling. With `--character` it writes `<url>`, not the address.

## 5. Lot 3: the enemies, on chosen pulls

**`wowperf lab enemies <url> --fight N... [--max-points N]`** fetches two streams for the pulls named, ours or another
guild's already loaded, and reloads them.

- **Places:** the hits we deal, with the place of their target: `relever.py`'s request. A reading per copy every 200 ms
  goes in `enemy_positions`, and `enemy_places_at(at_ms, longest_gap_ms := 5000)` answers as for the players.
- **Where it appears and dies** is its first and last known place, beside `boss_adds`' arrival and death, with how far
  apart the two moments are. **An enemy nobody hits has no place:** « appears » is where it is first hit or first casts.
- **Buffs on enemies:** the buff request, asked for the other side, paired by the rules of `bands.py` into
  `enemy_buff_bands`: which copy, which buff, given by whom, from when to when.

Both tables are empty until asked, and a pull never asked is told from a quiet one, as for the casters' places. So the
schema version stays.

**No free way was found for the places.** The hits our players take carry a place other than the victim's on 457,229
rows, and every one is a player hitting themself.

**Checked live on 2026-12-29, for 6.5 points**, on one Mythic Kith'ix kill of 283 s already loaded:

- **The place flag changes no row of the damage stream:** 38,037 of 38,037, in order, on every field stored. It costs no
  more either, 4.28 points for the same 4 pages. 37,784 rows place their target, and none of the others does.
- **A place agrees with the casts':** 0.0 yd apart on the 27 casts within half a second of a hit on the same copy.
- **A track has no hole there:** none over 5 s, 6 over 1 s, over the 50 copies hit. One reading per 200 ms and per copy
  leaves 2,445 rows.
- **Where an add appears and dies is known for the adds the raid hits:** the first hit comes 0 to 0.07 s after the
  arrival at the median, 1.1 s for a Voidweaver and 8 s for the latest, and the last one within 0.08 s of the death. 2
  of 6 Voidweavers and all 4 Twisted Appendages are never hit, so they have no place.
- **The enemies' buffs weigh nothing:** 38 rows, one page, 1.22 points. They are what was asked for: Voidweave on the
  Voidweavers, Voidswarm on the boss, Commanding Presence on the Hulks. All 19 applications have their removal.

**What follows from it, approved by the owner on 2026-12-29:**

- **A pull fetched from now on asks for the places in its one damage request**, and pays nothing for them. Its stored
  stream weighs half as much again, 1.1 MB for 0.7. A pull already here keeps its own, and is whole without the places.
- **`lab enemies` is then for the buffs of any pull, and the places of the older ones.** The buffs stay on demand, at
  about a point a pull: asked for everywhere they would add some 50 points to a draw of 50 kills, for few rows read.

**What its plan settled:**

- **The two damage streams are two queries.** The lab finds an answer on disk by its query's text, so the flag added to
  the old one would have had every pull paid for again. A pull that holds the older stream is not asked for the newer
  one, but by `lab enemies`; the loader reads the newer one where it is whole, else the older.
- **A pull is refused before any request** where it is not in the lab, was fetched before it ended or is not whole.
- **Each pull is loaded as it arrives,** so that one refused later leaves those before it in the base.
- **The estimate counts the pages** of the stream the lab holds, at 1.1 points each, and 1.25 for the buffs.
- **The ceiling met partway keeps what arrived:** the buffs, asked for first, are loaded, and the next run asks for the
  places alone.
- **`enemy_track` holds the hits and the casts together,** so that an enemy nobody hits is still placed where it casts.
  `add_places` sets each add's first and last known place beside its arrival and its death.
- **An enemy's place is given only between two readings.** Before the first and after the last it has no row, where a
  player has one with no place: an add that is not there is no gap in the log.
- **`enemy_buff_pulls` says which pulls were asked,** and counts what did not pair.

**Run on the real base on 2026-12-29**, on the kill of the check: 6.31 points for the 5 requests, against 5.65 estimated,
and 7.31 with the first of its two quota reads. Every other pull's rows stayed as many. Of its 55 adds, 51 have a place,
the last one 73 ms before the death at worst; the 4 Twisted Appendages have none. All 19 buffs paired.

## 6. Lot 4: the strategy against our pulls, a sketch

Not to be built from this document: `2026-12-29-lab-strat-against-pulls-design.md` replaces it. That one found that
Kith'ix's `ph` is not the log's phase, against what the third point says.

- **`raid-strats` writes** one JSON file per boss and version of the strategy: each soak's moment, place and radius in
  yards in the log's own frame, and players; and each NSRT reminder.
- **The lab answers**, pull by pull up to the loss: for each soak, who stood in the radius at the moment, who was
  expected and missing, who was there and not expected; for each reminder that names a spell, when it was pressed. It is
  `player_places_at` and `cooldown_presses`, asked at the strategy's moments.
- **`lab plan` can take the reminders in place of a second file, on two conditions.** A plan's line needs a player, a
  spell and a moment in a phase. Kith'ix's reminders name the spell in free text, though NSRT has a `spellid` field:
  `raid-strats` would have to fill it. And a reminder's `ph` has to be
  the log's phase: on Kith'ix it is, since the log too keeps one phase over the three cycles. A reminder addressed to a role names no player and stays out.
- **For the officers alone:** the page is written under `out/lab/`, never in `raid-strats`' `dist/`, which is public.
- **Missing on the other side:** Kith'ix has no `salles`, the table that sets the drawing in yards.

## 7. What each read costs

Points of 3,600 an hour. A page of 10,000 events costs about one.

| Read | Points | Known from |
| --- | --- | --- |
| Lot 1, the views | 0 | offline |
| **Lot 1, the kills to check them on:** Kith'ix's board | 20 to 60 | 20 pages a full bracket, one to three brackets |
| and 10 kills | **spent: 297 in all**, some 28 a kill | 12 board pages, and kills of 5:12 on average |
| Lot 2, the check before the code | about 5 | |
| Lot 2, a character's list of kills | 1 to 2 | 1 a boss, measured on Mythic+ |
| Lot 2, each kill | about 28 | as above |
| Lot 3, the check before the code | **spent: 6.5** | one kill |
| Lot 3, places, a pull fetched from now on | 0 | the check |
| Lot 3, places, one pull of ours already here | 1 to 12, 5 at the median | the damage rows of our 199 Ula'tek pulls |
| Lot 3, places, one whole kill already here | 12 to 39, 15 at the median; 4 on Kith'ix | the same on 107 Ula'tek kills; the check |
| Lot 3, buffs on enemies, one pull | about 1 | the check, on one kill |
| The lab's live tests, before lots 2 and 3 merge | about 330 each time | 326.59 on 2026-12-27 |

Each is asked for again when its turn comes, and one client does them all.

## 8. How it is checked

Test first. On synthetic pulls: a cast interrupted, instant, by several copies, across a phase come back to; a gap just
under and just over the limit; a spell that strikes every second; a kill that ends before an occurrence; a player with
no role. The mirror answers every view and macro as the base does. No name of another raid is in a page, a test, a
commit or a line printed.

Then each view on real kills, with how often each state occurs: paired, never ended, instant; placed or not. For lots 2
and 3 a live end-to-end test each, on the owner's word.

## 9. Left to `raid-strats`

Not changed from here. Read on 2026-12-29, once lot 3 was merged, it already asks through `wowperf lab query`. It has to:

1. read `enemy_positions` in place of the request of `relever.py --ennemis`: `ts, actor_id, instance, x, y`, in the
   order of `ts`, are the rows its `coups` returns. On the one kill both rules were run on, the 2,445 readings
   `relever.py` keeps are all in the table, equal, beside 43 more, the last hits of enemies. A pull with no row there was
   never asked for: `lab enemies` fetches it, and `relever.py` then needs neither the Python of `wow_perf` nor a request
   of its own;
2. keep reading the 13 pulls its `.ennemis/` cache holds, and write nothing more there. The lab has none of their
   places, and fetching them again would cost about 130 points for the same rows;
3. stop drawing a player's track across a hole. `relever.py` joins any two readings by a straight line, where
   `player_places_at` gives no place past 2.5 s. On our pulls such holes are at most 1.3 % of the players' time at
   Ula'tek and 2.6 % at the Coiled Altar, the time spent dead included, and 613 and 318 of them end more than 10 yards
   from where they began. A pull's file has no way to say that a place is unknown, so its page has to learn one first;
4. correct what its documents say of the enemies' places: the skills `mesurer-mecanique`, `demander-wow-perf` (and its
   `vues.md`) and `ajouter-replay`, the `README.md` of Ula'tek's pulls, and its `CLAUDE.md`;
5. for lot 4, write the JSON file, a `spellid` on the reminders, and Kith'ix's `salles`.

## 10. For the owner to decide

1. **One occurrence for casts within 1 s of each other**, rather than one a cast. Recommended: otherwise the second
   occurrence of a spell four adds cast is the second add.
2. **Loading Kith'ix for lot 1:** `lab references 3513 --difficulty 5 --count 10`. Approved and done on 2026-12-29, for 297
   points. Ten kills were enough to check the views; the page of a boss we have not pulled wants more, and a later draw
   keeps these where they are still among the nearest.
3. **The live checks before lots 2 and 3.** Lot 2's was approved and done on 2026-12-29, for 6 points; lot 3's, the
   same day, for 6.5.
4. **`--ask`, in lot 2** (section 4), so that `raid-strats` can say what it needs. Approved on 2026-12-29.
5. **The places asked for with every new pull, and the buffs on demand** (section 5). Recommended.
