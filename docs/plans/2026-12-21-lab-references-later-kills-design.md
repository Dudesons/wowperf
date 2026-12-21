# The raid lab sets aside a guild's later kill, and names the partition

**Status:** approved design, agreed 2026-12-21 with the repository owner in conversation.

**Extends:** `docs/plans/2026-12-21-lab-references-design.md` (parts 4a and 4b of slice 4), its §4,
§5, §6 and §7. That design's rules hold throughout: a figure on the page comes from tested code, and
no other guild, server or player is named on a page or stored by name in a table this design adds.

This is part 4c of slice 4: one plan and one pull request.

## 1. The question

Part 4b's live run (design §14) left three things to settle:
- **A chosen kill can be its guild's later kill.** The rule is "one kill per guild, its oldest", so
  that a reference is a guild's progression kill rather than one of its farm kills. But the draw read
  one bracket of the board, and the board shows one row per guild in a bracket. A guild's older kill
  in a lower bracket was never seen. One read of bracket 21 found 8 of the 50 chosen kills in that
  case (§14.6).
- **The fastest group is off-screen at 1280 pixels.** The wave tables are 1601 pixels wide in a
  1135-pixel card, and the tempo table 1172 (§14.5).
- **The head names the partition by number** (« dans la partition 2 »). With patch 12.2 due in
  February, a new partition will open, and the page must say which patch its kills come from.

Done when the draw sees a guild's older kill one bracket below its own, the page sets aside every
loaded kill whose guild has an older kill on the board, the head names the partition, and the
fastest group is on screen at 1280 pixels.

## 2. Decisions taken with the owner, 2026-12-21

1. **The draw reads one bracket below the lowest it needs, and no further.** Bracket 20 was measured
   before deciding (§3): it adds at most 2 later kills to bracket 21's 8. A rule reading every
   bracket below would cost up to 20 pages a bracket on a Heroic board, where the low brackets are
   full.
2. **The page sets aside a loaded kill whose guild has an older kill on a stored board page.** The
   page chooses its kills at render time, from the kills loaded (design §6). The 8 later kills are
   loaded already, and without this the page would choose them again.
3. **Schema version 7 also stores each partition's name, and the head names it.** The owner left
   this choice open; it is taken because the version changes anyway, and because a name such as
   `12.2` says which patch the kills come from where « partition 3 » does not.
4. **The page does not count the kills set aside.** `lab references` already prints how many rows it
   set aside as a guild's later kill. The count changes no decision of the raid leader's.
5. **The tempo and wave tables carry one badge per column group**, in the group's header, instead of
   one per column.
6. **The raid-lab design gains its slice 4 amendment**, as slices 2 and 3 have theirs.

## 3. Measured 2026-12-21

All three probes were session scripts, not kept. They read the lab's database read-only, wrote
nothing, and printed counts only, never a guild id, a name or a report code.

### 3.1 The brackets below our draw

Our draw read bracket 22 (item level 335 to 338) at partition 2. Its 50 chosen kills span 335.35 to
335.55.

| | Bracket 21 | Bracket 20 |
|---|---|---|
| Pages | 15 | 2 |
| Rows | 725 | 82 |
| Unusable rows | 0 | 0 |
| Guilds also in bracket 22 | 420 | 63 |
| Chosen kills whose guild has a kill in the bracket | 8 | 3 |
| …of which that kill is older than the chosen one | 8 | 2 |
| Spend, read on either side | 16.15 | 3.02 |

Bracket 21 was read for part 4b (design §14.6), bracket 20 for this design. Bracket 21 was not read
again with bracket 20, so the 2 may be among the 8: bracket 20 adds **at most** 2.

### 3.2 Partition names

The zone file each draw stores (`EncounterZone.json`) already holds every partition's `id` and
`name`. Zone 53 names partition 1 `12.1` and partition 2 `12.1.5`, as design §3.2 read live.

### 3.3 Table widths

Measured in a browser on `boss-3492-5.html`, with the column badges of the second header row hidden
by a script:

| Viewport | Card | Wave table | Wave table, one badge per group | Tempo table | Tempo table, one badge per group |
|---|---|---|---|---|---|
| 1280 | 1135 | 1601 | 1099 | 1172 | 1099 |
| 1024 | 905 | 1601 | 869 | 1172 | 869 |

The damage and death tables already carry one badge per column and fit at both widths.

## 4. The draw

The draw reads our bracket, then the brackets beside it, one below and one above in turn, until the
stopping rule holds (design §4). It then reads one more bracket:

- **The lookahead bracket** is the one just below the lowest bracket that holds one of the `--count`
  nearest candidates.
- If that bracket exists and has not been read, the draw reads it, keeps its pages like any other
  bracket's, and sifts every row read again.
- **The draw stops** when the stopping rule holds and the lookahead bracket has been read or does not
  exist. Otherwise it goes on in the same order.

The sift already keeps one kill per guild, its oldest. A guild with an older kill in the lookahead
bracket therefore has that kill as its candidate. That kill sits farther from our item level, so it
is rarely among the nearest, and the next guild takes the place.

The rule ends, since each lookahead reads a bracket not read before and a zone has finitely many. It
reads a second lookahead only when the first one's kills come to hold one of the nearest, which needs
kills within a few tenths of our item level there. On Ula'tek the draw reads brackets 22 and 21.

**Cost.** One more bracket a draw, 20 pages at most: about 16 points on Ula'tek.

**What the command prints** is unchanged in shape. The brackets read now include the lookahead one.
The count of rows set aside as "a guild's later kill" now includes the guilds the lookahead caught.

## 5. Data, schema version 7

Two tables are added. Neither holds a name of a guild, a server or a player.

- **`guild_first_kills`**: for each boss, difficulty and partition, each guild's oldest kill on any
  stored board page: `encounter_id`, `difficulty`, `wcl_partition`, `guild_id`, `kill_start_ms`. It is
  rebuilt from the stored draws, as `reference_kills` is (design §5.3). Every guild a board page names
  has a row, not only the guilds of loaded kills.
- **`partitions`**: `encounter_id`, `wcl_partition`, `name`, from each stored draw's zone file. Where
  two draws name one partition differently, the latest draw's name stands.

**The view `reference_pulls`** gains each kill's `guild_first_start_ms`, the start of its guild's
oldest kill on the board at that boss, difficulty and partition.

**The schema version is 7.** A database at version 6 is refused. The error names the two rebuilds, as
version 6's did: the offline `lab load` for each report of ours, and `lab references` for each boss
whose kills were drawn. The second reads the board again, the lookahead bracket included, and loads
the kills already on disk without fetching them.

## 6. The choice

Design §6's step 2, "per guild, its oldest stored kill", becomes two steps:
1. **A loaded kill is set aside when its guild has an older kill on the board**: when its
   `guild_first_start_ms` is earlier than its own start. Where the guild's oldest board kill is
   loaded too, that kill passes this step, and the guild keeps it.
2. **Per guild, its oldest stored kill**, as before.

Everything else in design §6 stands: same boss, difficulty and size, the latest draw's partition, the
50 nearest, the fastest quarter, nothing below 3 kills.

## 7. The page

- **The head** names the partition: « dans la partition 12.1.5 du classement de Warcraft Logs ». It
  keeps the word « partition », since nothing guarantees that every zone names its partitions after a
  patch. Where no name is stored, it falls back to the number.
- **« Méthode et limites »:**
  - **« Classement »** says what holds after this change. The draw reads the bracket below the lowest
    one holding a chosen kill, and a kill whose guild has an older kill on the board is set aside.
    Within one bracket the board shows only a guild's fastest kill, so a chosen kill can still be its
    guild's later kill when both sit in one bracket.
  - **« Partition »** says what a partition is, and that our wipes carry none. After a change of
    partition, the kills stay those of the previous one until the next `wowperf lab references`, and
    the head's name shows which.
- **One badge per column group** in the tempo table and in each wave table. The badge sits in the
  group's header, beside the column's name, and the second header row carries none. Every column of
  those groups is `dérivé`, so the badge says the same thing once.

## 8. Documents

This design's own commit carries two notes:
- **`docs/plans/2026-12-19-raid-lab-design.md` §11** gains an "Amended" note for slice 4, as slices 2
  and 3 have: what shipped, where its live runs are recorded, and what changed from row 4.
- **`docs/plans/2026-12-21-lab-references-design.md`** gains inline notes at §4 (reading the board),
  §5.3 (the schema version), §6 (step 2) and §7 (the head's patch), naming this design.

The plan carries the rest:
- **`CLAUDE.md`**: the `lab references` row states the lookahead bracket.
- **`.claude/skills/wcl-api/SKILL.md`**, "A raid kill board is read by item-level bracket", gains §3.1's
  measurements, dated.

## 9. Tests

Test first, at the three levels the repository requires, with the sanctioned names only.

- **The draw**, offline over `httpx.MockTransport` boards:
  - it reads the lookahead bracket after the stopping rule holds;
  - it never reads below bracket 1;
  - it goes on when the lookahead's rows break the stopping rule;
  - a guild with an older kill in the lookahead bracket loses its later candidate.
- **The tables**: `guild_first_kills` keeps each guild's oldest board row per boss, difficulty and
  partition, across draws; `partitions` keeps the latest draw's name; a version-6 database is refused
  with both rebuilds named.
- **The choice**: a kill whose guild has an older board kill is set aside; the guild's oldest loaded
  kill is chosen when it is its oldest on the board.
- **The page**: the head names the partition, and falls back to the number; the two method lines;
  one badge per group in the tempo and wave tables, and none in their second header row.
- **Privacy**: `test_lab_cli.py`'s sweep reads every text column, so it covers the new tables by
  itself.
- **End to end**: `tests/e2e/test_lab_references_e2e.py` checks that the draw read the lookahead
  bracket.

## 10. Live run

With the owner's go-ahead, since it spends quota:
1. **Rebuild** `lab-data/lab.duckdb` at schema version 7: `lab load` for each report of ours
   (offline), then `lab references 3492 --difficulty 5`. Expected:
   - brackets 22 and 21 read;
   - about 420 rows set aside as a guild's later kill, one for each guild in both brackets (§3.1);
   - about 8 replacement kills fetched, at 47.39 points each on average (design §13.4);
   - about 416 points in all, with the zone, bracket 22 at 20.20 and bracket 21 at 16.15.
2. **Recount** the section's figures against the views, as part 4b did, and count each state.
3. **The end-to-end test**, its draw now reading one bracket more.
4. **Read the page** at 1280 and 1024 pixels: the fastest group in view, the partition's name in the
   head.

The outcome goes into a §11 of this design.

## 11. Outcome of part 4c

Measured live on 2026-12-21, with the plan's six tasks and its final fix wave applied. The owner moved
the version-6 database aside by hand, to `lab-data/lab-v6.duckdb`, and the lab was rebuilt from the
raw store at schema version 7. Every count reads ids, phases, kinds and numbers. No other guild,
server or player is named here.

### 11.1 The rebuild and the draw

- **Our nights**, offline: `lab load` loaded 25 pulls of `XYPqZwa1ArTkt76d`, 27 of
  `jMB8vZQWh7N6PyD1` and 25 of `zNK6kt9XrGaMLpTc`, none incomplete.
- **`lab references 3492 --difficulty 5`**, as it printed:
  - our night `jMB8vZQWh7N6PyD1`: item level 335.45 at size 20, bracket 22 of 24, patch 12.1.5
    (partition 2);
  - « Brackets read: 22 (20 pages), 21 (15 pages). », as expected;
  - 1305 candidates of 1725 rows. Set aside: 0 of ours, 1 at another size, 419 as a guild's later
    kill (about 420 expected), and 0 naming no report code or guild;
  - the 50 chosen from 335.30 to 335.60;
  - 50 kills: 10 fetched, 40 already there, 0 refused. About 8 and 42 were expected; §11.3 explains
    the difference.
- **Spend:** 583.10 points as the command printed it, and 584.10 by the hour's counter, read on
  either side. About 416 were expected.
  - The board cost 35.35 for 35 pages, and the zone 1.00.
  - The 10 kills cost 545.75, 54.58 each on average against the 47.39 of part 4a's draw. 314.86 of
    that is `DamageDone`, over 226 calls.
  - The overrun is the 2 kills more and the dearer kill.
- **The reports of other guilds already on disk**, loaded offline with the owner's go-ahead (plan
  discrepancy 1): 60 reports, 60 pulls loaded, 0 incomplete. These are part 4b's 50 and this draw's
  10.
  - The load ran for more than ten minutes. The time goes to the pulls, not to the board.
  - Measured afterwards: one such report loaded into an empty database took 5.38 seconds. Reading
    the 55 stored board pages and rebuilding the two new tables from them (plan decision 3) took
    about 0.03 seconds of that.

### 11.2 Every figure against the raw store and the database

`check_level.py` recomputed each figure of the section from the views' rows, without the page's
code: **326 figures checked, 326 equal** (part 4b: 320).

`check_later.py` recomputed the draw and the set-aside step from the raw board pages:
- 2 draws of the boss, the latest reading `{21: 15, 22: 20}`;
- the bracket below the lowest holding a chosen kill was read;
- `guild_first_kills` holds 1312 rows, one per guild and size the stored pages name, as recomputed;
- on 60 of 60 loaded kills, `guild_first_start_ms` equals the recomputed oldest start, and the board
  start equals the pull's own;
- 9 loaded kills set aside as a guild's later kill, and 0 that no stored page names;
- no chosen kill is a later kill;
- the head names the partition `12.1.5`;
- **one mismatch:** the page does not choose exactly the draw's 50 (§11.3).

### 11.3 The page's 50 are not the draw's 50

The plan expected the page to choose the draw's 50. It chooses 48 of them, and 2 kills that only part
4b's draw listed. Both differences come from the board moving between the two draws, about ten hours
apart:
- **A guild's row moved to a later kill.**
  - Part 4b's draw chose a guild's kill, which stayed loaded.
  - By this draw, that guild's row in bracket 22 showed a later kill instead.
  - The draw reads only its own pages. It saw only the later kill, and fetched it.
  - The page reads every stored page. It sets the later kill aside, and keeps the older one.
  - This is the case the final review raised.
- **A guild left the board.**
  - Bracket 22's 20 pages hold 1000 rows, the board's cap.
  - One guild whose kill part 4b chose, 0.05 from our item level, no longer appears in them.
  - The page still chooses its loaded kill.
- **The draw fetched two kills in their place, and the page uses neither.**
  - One is the later kill above.
  - The other sits at the 50th kill's distance, 0.15 from our item level, and loses the tie.

Of the 9 loaded kills set aside, 8 are the later kills of part 4b's draw that §1 named. Each has its
guild's older kill in bracket 21. The 9th is the later kill this draw fetched. The page therefore
holds 42 of part 4b's 50 and 8 of the 10 kills fetched.

**The page follows design §6**, which chooses from the kills loaded, and no code changed. The draw is
what diverges: it chooses from its own pages. Here it fetched 2 kills the page does not use, about
109 points at this draw's mean.

**Replayed offline** from the two stored draws, by a session script that printed counts only:

| Rule for the draw | Equal to the page's 50 | Kills fetched | …that the page uses |
| --- | --- | --- | --- |
| As shipped: sift the latest draw's rows | no | 10 | 8 |
| Also set aside a candidate whose guild has an older kill on any stored page | no | 10 | 8 |
| Sift every stored draw's rows of the boss | yes | 8 | 8 |

The second rule does not close the gap, since the draw still cannot see a loaded kill that its own
pages no longer list. The third does. Neither is built: this is recorded as a known limit (§11.9), as
proposed to the owner before the live run. The page stays right, and a later draw can spend on kills
the page will not use.

### 11.4 The states the section showed

Compared with part 4b's counts (references design §14.3). Every difference comes from the 8 later
kills replaced and the 2 kills of §11.3.

- **The head:**
  - 50 kills, 13 fastest, partition « 12.1.5 »;
  - item levels 335.30 to 335.60 for our 335.45 (part 4b: 335.35 to 335.55);
  - the first kill on 21/10/2026 and the last on 20/12/2026.
- **The columns:** our 27 pulls, the 50 kills and the 13 fastest.
- **The tempo:** as part 4b read it.
  - Four phases, and no « phase inconnue » line.
  - Ours reached phase 1 on 27 pulls (100 %) and phase 2 on 13 (48 %).
  - 14 losses in phase 1 and 13 in phase 2.
  - No kill cell empty.
- **« Durée d'un kill »:**
  - the kills 9:52 (9:03 to 9:56), against 9:52 (8:42 to 9:56) in part 4b;
  - the fastest 9:42 (9:03 to 9:47), against 9:39 (8:42 to 9:45).
  - Part 4b's fastest kill, at 8:42, was a guild's later kill.
- **The adds:**
  - 11 types in the section, 3 on the kill-only line, and 30 waves;
  - empty cells: ours 9, the kills' 1, the fastest's 2 (part 4b: 3);
  - one type met by our night alone.
- **The damage:**
  - 4 phases, with 7, 8, 6 and 7 targets (part 4b: 7, 8, 4 and 7);
  - of these, 3, 2, 2 and 2 are parts of the boss (part 4b: 3, 2, 1 and 2);
  - our column is empty in phases 3 and 4: 13 cells (part 4b: 11);
  - no kill cell empty.
- **The deaths per pull:**
  - ours 4 (4 to 4);
  - the kills 3,5 (1 to 8), against 3 (0 to 8);
  - the fastest 2 (1 to 6), against 2 (0 to 6).
  - No chosen kill is deathless now: the deathless kills of part 4b's choice were later kills.
- **The deaths by kind:**

  | Column | `one_shot` | `burst` | `attrition` | `unjudged` |
  | --- | --- | --- | --- | --- |
  | Ours | 9 | 87 | 12 | 0 |
  | The kills | 32 | 151 | 6 | 1 |
  | The fastest | 5 | 28 | 2 | 0 |

- **The legend:** `scripted` 0, `one_shot` 41, `burst` 238, `attrition` 18, `unjudged` 1.
- **The killers:**
  - 13 rows (part 4b: 12), one of them « autres », and no fall row or unnamed row;
  - empty cells: ours 2, the kills' 2, the fastest's 3 (part 4b: 1, 3 and 4).
- **Tooltips:** 208 in the section (part 4b: 198), each `data-tip` with its tooltip.
- **Privacy:** no reference report code appears on the page.

### 11.5 The states of this part

| State | Live | Where else it is reached |
| --- | --- | --- |
| The lookahead bracket read | yes: bracket 21, 15 pages, after bracket 22 | Task 1's tests |
| A second lookahead | no: the 50 chosen all sit in bracket 22 | `test_a_chosen_kill_found_in_the_bracket_below_has_the_one_below_it_read_too` |
| The draw reading on after the lookahead | no, for the same reason | `test_a_draw_reads_on_when_the_bracket_below_breaks_the_stopping_rule` |
| No lookahead below bracket 1 | no: our bracket is 22 | `test_a_draw_whose_chosen_sit_in_the_first_bracket_reads_none_below_it` |
| A board row set aside as a guild's later kill | yes, 419 | `test_our_reports_other_sizes_and_a_guild_s_later_kills_are_set_aside_and_counted` |
| A loaded kill set aside | yes, 9 (§11.3) | Task 3's tests |
| A loaded kill no stored page names | no: 0 of 60 | `test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_set_aside`, guild 3 |
| The head naming the partition | yes, `12.1.5` | Task 4's tests |
| The head falling back to the number | no: the zone names both partitions | `test_a_partition_no_draw_kept_a_name_for_is_named_by_its_number` |

Every state the plan expected live occurred.

### 11.6 The end-to-end test

1 passed, in 37 seconds. **Spend: 88.39 points**, read on either side, against 87.24 and 88.32 before
the draw read the bracket below its chosen kill (references design §13.4, §14.1). The test's
docstring now gives it.

### 11.7 Size and reading the page

- `out/lab/boss-3492-5.html`: 1,432,878 bytes. The section is 50,273 characters of a page of
  1,405,586 (part 4b: 52,568 of 1,405,281).
- The page was read at 1280 and 1024 pixels, light and dark, in a new tab each time.
  - The head reads « dans la partition 12.1.5 du classement de Warcraft Logs ».
  - The tempo table and each wave table carry one « dérivé » badge in each group's header, and none
    in the second header row.
  - « Classement » and « Partition » read as the fix wave left them.
- **Widths.** Each of the section's 18 tables is 1099 pixels wide in a card of 1135 at 1280, and 869
  in a card of 905 at 1024, as §3.3 measured. The fastest group is in view without scrolling the
  card.

What looking found:
1. **At 1024 pixels, « Les plus rapides » wraps its badge onto a second line**, while « Nous, 17/12 »
   and « Kills proches » keep theirs on one. The table still fits its card, and nothing was changed.
2. **Outside this section, the tables still overflow at 1280 pixels.** The 11 tables of « Les adds »,
   which keep one badge per column (slice 3b), are 1275 pixels wide in a card of 1135. The table of
   « Les joueurs » is 1284. Both are outside this part's scope and were left as they are.

### 11.8 Where the plan departed from this design

1. **The live run loaded every report of another guild on disk**, offline and with the owner's
   go-ahead (plan discrepancy 1). Without it, the page's new step would set aside nothing live. It
   set aside 9.
2. **`guild_first_kills` carries `size`** (plan decision 4). A Mythic board holds size 20 only, so
   Ula'tek is unaffected.
3. **A kill's "own start" is the board's start** (plan decision 5). On 60 of 60 loaded kills it
   equals the pull's own.
4. **The draw's unit tests answer through `board_source`** (plan discrepancy 4). `httpx.MockTransport`
   is exercised by `tests/lab/test_references.py` and `tests/lab/test_lab_cli.py`.
5. **The two tables are rebuilt whole at each load of another guild's report** (plan decision 3). A
   load of our own report leaves them as they were, and a test the final review asked for pins it.
6. **« Classement » names three cases, not one.** §7 says a chosen kill can still be its guild's
   later kill when both sit in one bracket. The page also names the guild's oldest kill sitting two
   or more brackets below, and in a bracket above.

### 11.9 Open

- **The draw and the page diverge when the board moves between draws** (§11.3). Sifting every
  stored draw's rows of the boss would align them. This is a known limit. This draw came ten hours
  after the last; how many unused kills a draw weeks later fetches has not been measured.

  > **Amended 2026-12-21** by `docs/plans/2026-12-21-lab-references-earlier-draws-design.md`
  > (part 4d), which makes the draw sift every earlier draw's rows with its own.
- **Each load of another guild's report re-reads every stored board page** (§11.1). It grows with
  the stored draws times the loads, but took about 0.03 seconds over 55 pages: not worth changing
  yet.
- **The version-6 refusal's wording** says each boss where a draw is by boss and difficulty. It does
  not say that the second rebuild fetches the kills newly chosen: here 10, for 545.75 points.

  > **Amended 2026-12-21** by `docs/plans/2026-12-21-lab-references-earlier-draws-design.md` §5
  > (part 4d), which words the refusal per boss and difficulty and says what a rebuild draw spends.

## Not in scope

- **Reading more than one bracket below.** §3.1 measured what it would add.
- **A guild's first kill within one bracket.** The board shows only its fastest there.
- **Telling when our night's partition differs from the kills'.** Our wipes carry no partition.
- **Removing the kills set aside from the database.** They stay loaded and unused; `lab purge`
  (slice 7) is where data leaves.
