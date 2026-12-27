# The raid lab's draw reads its earlier draws again

**Status:** approved design, agreed 2026-12-21 with the repository owner in conversation.

**Extends:** `docs/plans/2026-12-21-lab-references-design.md` §4 (reading the board), and
`docs/plans/2026-12-21-lab-references-later-kills-design.md` (part 4c) §4 and §11. Their rules hold
throughout: a figure on the page comes from tested code, and no other guild, server or player is
named on a page, in a table or in this repository.

This is part 4d of slice 4: one plan and one pull request.

## 1. The question

The page and the draw choose their kills from different rows. Part 4c's live run showed it (part 4c
§11.3):
- **The page** chooses from every kill loaded. It sets aside a kill whose guild has an older kill on
  any stored board page.
- **The draw** chooses from the rows of its own pages only.

When the board moves between two draws, the two choices part:
- **A guild's row moves to a later kill.** The draw sees only the later kill and fetches it. The page
  sets it aside and keeps the older kill, loaded since the earlier draw.
- **A guild leaves the board.** A bracket shows at most 1000 guilds. When a guild drops out, the
  draw no longer sees its kill. The page still chooses it, since it is loaded.

The draw then fetches kills the page does not use. Ten hours after part 4b's draw, part 4c's
fetched 10 kills, and the page used 8. The 2 cost about 109 points.

A replay from the two stored draws (part 4c §11.3) tried three rules for the draw:

| Rule for the draw | Equal to the page's 50 | Kills fetched | …that the page uses |
| --- | --- | --- | --- |
| As shipped: sift the latest draw's rows | no | 10 | 8 |
| Also set aside a candidate whose guild has an older kill on any stored page | no | 10 | 8 |
| Sift every stored draw's rows of the boss | yes | 8 | 8 |

Done when:
- the draw sifts the rows of every earlier draw with its own, and so chooses the kills the page
  chooses;
- a re-draw fetches only kills the page uses;
- the page states the rule;
- the version-6 refusal says what a rebuild draw costs.

## 2. Decisions taken with the owner, 2026-12-21

1. **A kill the current board no longer shows stays a reference.** Its guild may have left the
   bracket's 1000, or its row may now show a later kill. Either way it is still that guild's kill at
   our item level, and the page keeps it already. A new partition, such as patch 12.2's in February,
   starts afresh, since neither the draw nor the page reads another partition's rows.
2. **The draw reads its earlier draws from the raw store, and sifts their rows with its own.**
   These are the pages `guild_first_kills` is built from, so the draw and the page read one source.
   Two alternatives were rejected:
   - **The kills loaded in the database as extra candidates.** The database is built from these
     same pages, and the draw would then depend on it as well as on the raw store.
   - **The board read as before, the earlier rows joined only at the final choice.** It chooses
     the same kills, but needs two sifts and two sets of counts to print.
3. **The rebuild of the board tables at each load is not changed.** One load of another guild's
   report took 5.38 seconds, of which reading 55 stored pages and rebuilding the two tables took
   about 0.03 (part 4c §11.1).
4. **No schema change.** No table or view changes, so the database at version 7 stands and needs
   no rebuild.

## 3. The draw

The draw reads the zone, as before. Then, before it reads or keeps any bracket of its own:
- **It reads the earlier rows.** These are the rows of every stored board page whose variables name
  the boss, the difficulty and the zone's partition. A page of another partition, another boss or
  another difficulty adds nothing.
- **A kill counts once.** Rows are told apart by report code and fight id. Where several pages name
  one kill, the earliest-fetched row stands, as `kill_facts` takes the earliest page's facts. A kill
  that an earlier draw and this one both name counts once, too. Otherwise it would be set aside as
  its own guild's later kill.

**The sift reads the earlier rows and this draw's rows together**, each kill once. Its order is
unchanged:
1. our reports and other raid sizes go;
2. of each guild's kills, its oldest is kept;
3. the kills rank by distance to our item level.

So a kill the board no longer shows stays a candidate. A later row of a guild whose older kill an
earlier draw saw is set aside.

**The walk is unchanged**: our bracket, then the brackets beside it in turn, until the stopping rule
holds, then the lookahead bracket of part 4c §4. Here "read" means read by this draw:
- the stopping rule's span is this draw's brackets, but it counts every candidate, earlier ones
  included;
- the lookahead looks for the lowest bracket this draw read that holds a chosen kill.

This draw always reads our bracket, and the lookahead below the lowest bracket it read that holds a
chosen kill. A kill new to the board there is never missed. An earlier kill can only make the
stopping rule hold sooner, and only where the rule already guarantees that no unread bracket holds
a nearer kill.

**What the command prints.** One line more, after « Brackets read »:
- « Earlier draws read again: 55 pages, 2725 rows. », the stored pages read again and the rows
  `read_page` keeps on them, duplicates included. A row naming no report code or no guild is left
  out, as it is left out of every draw;
- or « Earlier draws read again: none. » on a boss's first draw at the partition.

The counts on the candidates line, and those of rows set aside, now cover each kill of every draw
once. `unusable` stays this draw's own. A draw stores each page's whole payload, unusable rows
included, and `read_page` drops them when an earlier page is read again, so they enter neither the
sift nor the rows counted.

## 4. The choice and the page

**The choice is unchanged** (references design §6, as part 4c §6 amends it). It chooses from the
kills loaded.

**Why the page's 50 are the draw's.**
- Every loaded kill was chosen by some draw from a stored page, so it is among the rows the draw now
  sifts.
- Both set aside a guild's later kill by the same rule, over the same pages, and both rank by
  `nearest`.

The two choices are equal under preconditions. Four cases break one of them:
- **A kill the draw chose and could not fetch**: refused, loaded incomplete, or loaded with no item
  level on its players. The page then holds fewer kills. A re-draw keeps an earlier row, so such a
  kill keeps its place among the draw's nearest on every later draw at the partition, even after
  the board drops it. Each re-draw tries it again, and the page keeps holding one kill fewer. None
  was refused live.
- **A kill's rows disagree across draws.** The draw judges a kill by its earliest-fetched row. The
  page's `guild_first_kills` takes the earliest start over every row, under every guild id a kill
  was shown with. On the two stored draws, 0 of the 975 kills both name had rows that differ
  (measured 2026-12-21 while planning).
- **A kill's board facts differ from its pull's.** The draw ranks on the board's item level,
  filters on the row's size, and breaks a tie on the board's start. The page ranks on its players'
  mean item level, filters on the fight's size, and breaks a tie on the pull's start. The item
  level was equal on 50 of 50 kills (references design §13.3) and the start on 60 of 60 (part 4c
  §11.2). The size was never compared.
- **A report of ours shown on the board as a kill.** The draw drops our reports before it sets
  aside a guild's later kill. `guild_first_kills` does not. Once we kill the boss, a stored page
  showing our kill sets aside our guild's later rows on the page but not in the draw. This is not
  reached while we have no kill.

**« Méthode et limites », « Classement »** gains one sentence, and « sur le classement lu » becomes
« sur l'un des classements lus »:

> « **Classement.** Dans une tranche, le classement de Warcraft Logs ne montre que les 1000 guildes
> les plus rapides, et de chacune son meilleur kill. `wowperf lab references` lit donc aussi la
> tranche juste sous la plus basse qui contient un kill retenu, car un kill plus ancien de la même
> guilde peut s'y trouver. Il garde aussi ce que ses tirages précédents ont lu : un kill que le
> classement ne montre plus, parce que sa guilde est sortie des 1000 ou montre désormais un kill plus
> tardif, reste candidat. La page écarte tout kill dont la guilde a un kill plus ancien sur l'un des
> classements lus. Un kill retenu peut encore être un kill plus tardif de sa guilde quand le plus
> ancien tombe dans la même tranche, deux tranches ou plus en dessous, ou dans une tranche
> au-dessus. »

Nothing else on the page changes.

## 5. The refusal of an older database

`store.connect` refuses a database at another schema version and names two rebuilds. The second
becomes:
- **Per boss and difficulty:** « `wowperf lab references <encounter> --difficulty <N>` for each boss
  and difficulty whose kills of other guilds you drew ».
- **What it spends:** « It reads the kill board again and spends quota: each kill it chooses that is
  already on disk is loaded without fetching it, and each kill the board now offers nearer our item
  level is fetched. »

This part changes no schema, so no one meets the message until the next version. Part 4c's rebuild
spent 584 points following it without warning.

> **Amended 2026-12-22** by `docs/plans/2026-12-22-lab-any-boss-design.md` §5.2: from its part
> A on, the refusal names one rebuild, `wowperf lab load --all`, which reads both sides offline and
> spends nothing.

## 6. Documents

This design's own commit carries the notes:
- **`docs/plans/2026-12-21-lab-references-design.md` §4** gains an inline note: the draw also sifts
  its earlier draws' rows, per this design.
- **`docs/plans/2026-12-21-lab-references-later-kills-design.md` §11.9**: the known limit's bullet
  gains a note naming this design.
- **`docs/plans/2026-12-19-raid-lab-design.md` §11**: slice 4's amendment names part 4d.

The plan carries the rest. **`CLAUDE.md`**'s `lab references` row says the draw sifts its rows with
those of every earlier draw of the boss at the same partition, so a kill the board no longer shows
stays a candidate. `.claude/skills/wcl-api/SKILL.md` is unchanged, since no query changes.

## 7. Tests

Test first, at the three levels the repository requires, with the sanctioned names only.

- **The draw** (`tests/lab/test_board.py`), with an earlier draw kept in a temporary raw store:
  - a kill only the earlier draw names is chosen when it is among the nearest;
  - an earlier page of another partition, another boss or another difficulty adds nothing;
  - a kill both draws name counts once, and is not set aside as its guild's later kill;
  - a guild whose older kill an earlier draw saw loses the later row this draw reads;
  - earlier candidates count toward the stopping rule, and our bracket and the lookahead bracket are
    still read;
  - with no earlier draw, everything is as before: the existing tests stand unchanged.
- **The command** (`tests/lab/test_references.py`, `tests/lab/test_lab_cli.py`, over
  `httpx.MockTransport`). Two draws, with the board moving between them as it did live: one guild's
  row moves to a later kill, and another guild leaves the board.
  - The second draw fetches only kills the page chooses, and the page's choice equals the draw's.
  - The command prints the earlier draws' pages and rows, and « none » on a first draw.
- **The store**: the refusal names both rebuilds, the second per boss and difficulty, and says it
  spends quota.
- **The page**: the « Classement » line.
- **End to end** (`tests/e2e/test_lab_references_e2e.py`): a second draw right after the first.
  - It reads the first draw's pages again from disk.
  - It chooses the same kill, and fetches nothing.
  - Its cost is the zone and the same brackets as the first draw, at about one point a page
    (references design §13.4), up to 41 pages. The live run measures it.

## 8. Live run

With the owner's go-ahead, since it spends quota. The database at version 7 stands as it is.
1. **Draw Ula'tek Mythic a third time**: `lab references 3492 --difficulty 5`. Expected:
   - the 55 stored pages read again;
   - brackets 22 and 21 read, about 36 points;
   - fetched, only the kills the board now offers nearer our item level, at about 55 points each.
     How many there will be is not known.
2. **Check that the page chooses the draw's 50.** This is the check part 4c's run failed. Then
   recount the section's figures against the views, and count each state this part can reach.
3. **The end-to-end test**, with its second draw. About 90 points, and a few more for the second
   draw.

The outcome goes into a §9 of this design.

## 9. Outcome of part 4d

Run on 2026-12-21 against the owner's database, at version 7, with no rebuild.

### 9.1 Before the draw

- The database: schema 7, 60 kills of other guilds.
- The replay of the stored draws with this part's code, offline: 55 pages and 2725 rows read again;
  1311 candidates, 1 at another size and 438 a guild's later kill; the 50 chosen from 335.30 to
  335.60 for our 335.45, equal to the page's choice, and all 50 on disk.

### 9.2 The draw

`wowperf lab references 3492 --difficulty 5`, the third draw of Ula'tek Mythic, printed:
- « Our night jMB8vZQWh7N6PyD1: item level 335.45 at size 20, bracket 22 of 24, patch 12.1.5
  (partition 2). »
- « Brackets read: 22 (20 pages), 21 (15 pages). »
- « Earlier draws read again: 55 pages, 2725 rows. »
- « 1317 candidates; set aside: 0 of ours, 1 at another size, 444 a guild's later kill, 0 naming no
  report code or guild. »
- « Item levels: candidates 332.00 to 337.95, the 50 chosen 335.30 to 335.55. »
- « 50 kills: 3 fetched, 47 already there, 0 refused. »

The board offered 6 more candidates than the replay counted, and the draw chose 3 kills no earlier
draw had fetched.

**Spend: 210.42 points as printed, 211.42 by the hourly counter** (1.00 before, 213.42 after, less
the closing read). The board's 35 pages cost 35.35 and the zone 1.00, as in part 4c. The 3 kills
cost 173.07 together, 57.69 each, against 54.58 in part 4c: `DamageDone` 49 calls for 91.11,
`DamageTakenPositions` 8 for 24.08, `DamageTaken` 8 for 21.87, `Casts` 6 for 8.98, `Fights` 3 for
6.03, and seven more operations at 3 calls for 3.00 each.

### 9.3 The page chooses the draw's 50

`check_earlier.py` recomputed the draw from the stored pages without the draw's code:
- 3 draws of the boss, the latest reading brackets 21 and 22; 55 earlier pages and 2725 rows;
- 1317 candidates, the same counts set aside as the command printed;
- 1715 kills named by an earlier draw and by this one, **0 of them with rows that differ**;
- 2 chosen kills this draw's pages do not name, and 15 of its rows set aside for an older kill only
  earlier draws name;
- 63 kills of other guilds loaded, 9 of them set aside on the page as a guild's later kill.

Its seven checks were all `ok`:
- the bracket below the lowest holding a chosen kill was read;
- **the page chooses the draw's kills**: 50, the same 50. Part 4c's run failed this check;
- every kill the draw chose is loaded;
- **the draw fetched only kills the page chooses**: 3 fetched, all 3 chosen;
- no chosen kill is a later kill;
- the board's start equals the pull's own on every loaded kill;
- the head names the partition, « 12.1.5 ».

Of §4's cases that part the two choices, none occurred: no kill was refused, no kill's rows differ
across draws, the starts agree, and we have no kill of the boss. The item level and the size were not
compared in this run.

### 9.4 The page

`wowperf lab boss 3492 --difficulty 5`, then `check_level.py`: 320 figures checked, 320 equal. The
section's states against part 4c's (later-kills design §11.4). The 3 kills fetched entered the 50,
so 3 of part 4c's left; the count of loaded kills set aside stays 9. Every difference comes from them.
- **The head:** 50 kills, 13 fastest, partition « 12.1.5 »; 335.30 to 335.55 for our 335.45 (part
  4c: 335.30 to 335.60); the first kill on 21/10/2026, the last on 21/12/2026 (part 4c: 20/12/2026).
- **The tempo:** unchanged. Four phases, no « phase inconnue »; ours reached phase 1 on 27 pulls and
  phase 2 on 13; no kill cell empty.
- **« Durée d'un kill »:** the kills 9:52 (9:03 to 9:56), unchanged; the fastest 9:44 (9:03 to 9:49),
  against 9:42 (9:03 to 9:47).
- **The adds:** 11 types, 3 on the kill-only line, 30 waves, one type met by our night alone, as in
  part 4c; empty cells ours 9, the kills' 1, the fastest's 3 (part 4c: 2).
- **The damage:** 4 phases with 7, 8, 4 and 7 targets (part 4c: 7, 8, 6 and 7), of which 3, 2, 1 and
  2 are parts of the boss (part 4c: 3, 2, 2 and 2); our column empty in phases 3 and 4, 11 cells
  (part 4c: 13); no kill cell empty.
- **The deaths per pull:** ours 4 (4 to 4); the kills 4 (1 to 8), against 3,5 (1 to 8); the fastest
  3 (1 to 6), against 2 (1 to 6).
- **The deaths by kind:**

  | Column | `one_shot` | `burst` | `attrition` | `unjudged` |
  | --- | --- | --- | --- | --- |
  | Ours | 9 | 87 | 12 | 0 |
  | The kills | 36 | 146 | 8 | 1 |
  | The fastest | 6 | 31 | 1 | 0 |

- **The legend:** `scripted` 0, `one_shot` 45, `burst` 233, `attrition` 20, `unjudged` 1.
- **The killers:** 14 rows (part 4c: 13), one « autres », no fall row or unnamed row; empty cells
  ours 2, the kills' 3, the fastest's 4 (part 4c: 2, 2 and 3).
- **Tooltips:** 204 in the section (part 4c: 208), each `data-tip` with its tooltip.
- **Size:** the section is 50,181 characters of a page of 1,404,722 (part 4c: 50,273 of 1,405,586).
- **« Classement »:** « Il garde aussi ce que ses tirages précédents ont lu » and « sur l'un des
  classements lus » once each; « sur le classement lu » nowhere.
- **Privacy:** no reference report code appears on the page.

The page was not read in a browser: this part changes one sentence and no layout.

### 9.5 The states of this part

| State | Live | Where else it is reached |
| --- | --- | --- |
| Earlier draws read again | yes: 55 pages, 2725 rows | `test_a_kill_only_an_earlier_draw_names_is_chosen_when_it_is_among_the_nearest`, `test_a_second_draw_says_what_it_read_again_and_counts_each_kill_once` |
| No earlier draw, « none » | no: two draws were stored | `test_references_draws_fetches_and_says_what_it_read` |
| A kill an earlier draw and this one both name, counted once | yes: 1715 | `test_a_kill_both_draws_name_counts_once_and_is_not_its_guild_s_later_kill` |
| Two rows of one kill that differ | no: 0 of 1715 | `test_a_kill_both_draws_name_keeps_the_earlier_row_and_has_the_bracket_below_read` |
| A chosen kill this draw's pages do not name | yes: 2 | `test_a_kill_only_an_earlier_draw_names_is_chosen_when_it_is_among_the_nearest` |
| A row of this draw set aside for an older kill only an earlier draw names | yes: 15 | `test_a_guild_whose_older_kill_an_earlier_draw_saw_loses_the_later_row_this_draw_reads` |
| The stopping rule held sooner by earlier candidates | no: it held after our bracket, the first read, as in part 4c | `test_earlier_candidates_count_toward_the_stopping_rule_and_our_bracket_is_still_read` |
| A chosen kill only an earlier draw read, with no bracket read below it | no: bracket 22 holds chosen kills of this draw, so 21 was read | `test_a_chosen_kill_only_an_earlier_draw_read_has_no_bracket_read_below_it` |
| The refusal's wording | no: this part changes no schema | `test_the_refusal_names_the_draw_per_boss_and_difficulty_and_says_it_spends_quota` |
| « Classement »'s sentences | yes | `test_the_method_states_how_the_kills_are_drawn_chosen_and_read` |

Every state expected live occurred.

### 9.6 The end-to-end test

1 passed, in 45 seconds. **Spend: 92.80 points**, read on either side (214.42 before, 308.22 after,
less the closing read): 4.41 above the 88.39 of part 4c's run without the second draw, where the
three readings of the test without it spread over 1.15. The second draw's share is not shown by
operation, since the test prints no breakdown. The test's docstring now gives the figure.

The hour's counter closed at 308.22 of 3600.

### 9.7 Departures from this design

- The draw reads its earlier pages inside `draw_board`, after the zone and before its first bracket,
  filtered by each page's own variables (plan decision 1).
- `_lookahead` finds a chosen kill by report code and fight id rather than by row (plan decision 2),
  so a kill whose earlier row stands is still found in the bracket this draw read it in.
- `BoardDraw` carries the earlier pages and rows counted (plan decision 3).
- The end-to-end test draws a second time right after the first (plan decision 5).
- The final review found §3's reason for `unusable`, §3's rows and §7's cost misstated, and §4's
  list of cases incomplete; they were corrected before the live run.

## Not in scope

- **Letting earlier rows expire.** A partition bounds them, and `lab purge` (slice 7) is where data
  leaves.
- **The rebuild of the board tables at each load** (decision 3).
- **Reloading other guilds' reports offline in a rebuild, without a draw.** Since the draw now sifts
  the rows it read before, a rebuild draw fetches only what the board newly offers.
- **A lookahead below the bracket of a chosen kill that only an earlier draw read.** That kill's
  guild is judged on the pages kept, by the draw and the page alike.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-references-4d` plan (pull request #71): "Decisions and deviations"

The tasks cite these entries as "settled N" for the first list, and "decision N" for the second.

#### Settled in the design with the owner, 2026-12-21

1. **A kill the current board no longer shows stays a reference** (design §2.1). A new partition starts afresh, since neither the draw nor the page reads another partition's rows.
2. **The draw reads its earlier draws from the raw store, and sifts their rows with its own** (design §2.2). Rejected: the loaded kills as extra candidates, and the earlier rows joined only at the final choice.
3. **The rebuild of the board tables at each load is not changed** (design §2.3).
4. **No schema change** (design §2.4). The database at version 7 stands.

#### Interpretations and deviations, decided while writing this plan

1. **Where the earlier rows are read: inside `draw_board`, after the zone, before the first bracket.**
   - `draw_board` already holds the `RawStore`, and the zone's partition is known only once `zone_of` has read the zone. So the call sits between `zone_of(payload)` and the first `read_bracket`.
   - The draw keeps a bracket only after reading it. Reading the stored pages before the first bracket therefore never reads one of this draw's own. The zone the draw has already kept is not a page: `board_pages` reads `bracket-*.json` only.
   - The pages come from `RawStore.board_pages()`, every draw of every boss, which `first_kills` and `kill_facts` read too: one source for the draw and the page (settled 2).
   - **The filter** is each page's own variables: `encounterId`, `difficulty` and `partition` equal to the point's `encounter_id`, the point's `difficulty` and the zone's `partition`. The draw directory's name is not read: the variables are what `first_kills` and `kill_facts` key on.
   - **Rejected: passing the rows in from `references.draw_references`.** It would have to read the zone itself to know the partition, and the draw would be split across two modules.
2. **How a kill counts once.**
   - `read_earlier` returns the earlier rows with the pages sorted by `fetched_at`, as `kill_facts` sorts them, duplicates kept. The draw puts them before its own rows, which are fetched later.
   - `sift` then keeps the first row of each kill, by report code and fight id, before any other step. Its three counts are of kills, not rows.
   - **Measured offline, 2026-12-21**, on the two stored draws of `lab-data/raw/others/boards/3492-5/`, by a scratch script that printed counts only: 55 pages, 2725 rows, all of encounter 3492, difficulty 5 and partition 2, none unusable. The first draw holds 1000 distinct kills and the second 1725, neither naming one kill twice. **975 kills are named by both, and on all 975 the two rows are equal in every field.**
   - **`_lookahead` matches by report code and fight id all the same.** A kill's two rows could differ, for one, if the board re-reads its duration. The chosen kill is then the earlier row, and `kept.intersection(read.rows)` would no longer find it in the bracket this draw read it in, so the lookahead would be skipped. `test_a_kill_both_draws_name_keeps_the_earlier_row_and_has_the_bracket_below_read` pins it.
   - **`kill_facts` keeps its own loop.** It keeps facts the draw does not need, each page's variables and fetch time, and follows the same rule: earliest-fetched page first, first row standing.
3. **What `BoardDraw` gains: `earlier_pages: int` and `earlier_rows: int`**, after `chosen`.
   - `earlier_rows` counts every row `read_page` reads on those pages, duplicates included (design §3). A row naming no report code or no guild is left out, since `read_page` leaves it out. Live, that makes no difference: none of the 2725 rows is unusable.
   - `unusable` stays this draw's own.
   - **The line**, printed after « Brackets read »: « Earlier draws read again: 55 pages, 2725 rows. », or « Earlier draws read again: none. » when no stored page of the boss, difficulty and partition exists. `page` and `row` take no `s` at one, as « Brackets read » does for its pages.
   - The singular « 1 page » cannot be reached through the command's fixture: its zone puts our point in bracket 6, so a first draw keeps at least bracket 6's page and the lookahead's. A test pins « 1 row ». « Brackets read »'s « 5 (1 page) » already pins the same expression for pages.
4. **The integration test of the board moving between two draws** (`tests/lab/test_references.py`).
   - **Two boards.** The test draws once with `LabApi(board=first)`, then again with `LabApi(board=moved)`, as part 4c's `test_a_kill_an_earlier_draw_loaded_is_set_aside_once_a_later_draw_shows_an_older_one` already does. Each `LabApi` answers through its own `httpx.MockTransport`.
   - **Two moments.** The draws run with `now` at `WHEN`, 10:00, and `LATER`, 11:00. A draw's directory is named by its start, and a draw file is never replaced, so two draws at one moment would refuse.
   - **The board moves as it did live** (part 4c §11.3): guild 1's row shows its later `refkillB` in place of `refkillA`, guild 4's `refkillE` leaves the board, and guild 6's `refkillC` is new.
   - **What it asserts.** The draw chooses `refkillA`, `refkillC` and `refkillD`, and fetches `refkillC` alone: the report codes the second API was asked about are `{"refkillC"}`, since a kill already on disk asks nothing. The page's choice, `level.read_choice`, holds the draw's three kills, compared as sets of report code and fight id, and every fetched kill is among them.
   - **The fixture's limit.** Every fixture kill is the same report, so its players' mean item level and its start are the same for all. The page then orders loaded kills by report code. The codes are named so that this order is the board's.
   - Under the code before this part, the second draw chooses `refkillB`, `refkillC` and `refkillD`, and fetches `refkillB` and `refkillC`; the page keeps `refkillA` in `refkillB`'s place. Task 1's Step 2 shows it.
5. **The end-to-end test's second draw** (Task 4) runs right after the first, with `datetime.now(UTC)`.
   - It asserts that the stored pages of the boss at the zone's partition, read before it with `read_earlier`, are the first draw's pages, and that the second draw counts exactly those pages and rows.
   - It asserts that the second draw chooses the same kill, and fetches nothing: `(0, 1, ())`.
   - **Its cost** is the zone and the first draw's brackets again, at about 1.01 points a page (references design §13.4). With `count` 1, that is our bracket whole and the bracket below the chosen kill: at most 41 pages, `MAX_PAGE` (20) each and the zone. How many pages the first draw reads on this board is recorded nowhere. Part 4c's run cost 88.39 points against 88.32 and 87.24 before the bracket below was read, so that bracket is likely a page or none; our own bracket's count is not known. Task 5 measures the cost and writes it into the docstring.
6. **The refusal's English and « Classement »'s French are design §5's and §4's, word for word.** « Classement »'s new sentences replace « , et la page écarte tout kill dont la guilde a un kill plus ancien sur le classement lu. »; the rest of the line is unchanged.
7. **The documents.**
   - **`CLAUDE.md`**: the `lab references` row says the draw sifts its rows with those of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate. Task 1 carries it, since it documents the draw.
   - `.claude/skills/wcl-api/SKILL.md` is unchanged: no query changes (design §6).
   - `board.py`'s two `ABOUTME` lines stay as they are: both still hold.
8. **The live run** (Task 5) reuses part 4c's scripts where they still hold, and adds two.
   - Reused unchanged, from `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan4c\live\`: `read_quota.py`, `schema_of.py`, `check_level.py` and `count_states.py`. Should that directory be gone, each is the fenced block the 4b and 4c plans give for it: the `lab-references-4b` plan, pull request #68, Task 15, for `read_quota.py`, `check_level.py` and `count_states.py`, with the one edit to `check_level.py` in the `lab-references-4c` plan, pull request #69, Task 7; and that Task 7 for `schema_of.py`.
   - **`check_later.py` becomes `check_earlier.py`**, given whole in Task 5. Its check "the page chooses the draw's kills" failed in part 4c's run, because it re-sifted the latest draw's pages alone: `check_earlier.py` recomputes the draw from every stored page of the boss at the partition, without the draw's code. It also counts the kills the latest draw fetched, by the files of their pulls written after the draw began, and checks the page chooses each.
   - **`replay_4d.py`**, also given whole, predicts the third draw offline before any spend.
   - Not reused: `what_if_draw.py`, `diagnose_choice.py` and `load_others.py`. The first two replay the rule this part replaces, and nothing needs loading: every kill on disk is loaded.
   - **No look at the page in the browser.** This part changes one sentence of « Méthode et limites » and no layout. Task 5 counts the sentence in the written page instead.

### The `lab-references-4d` plan (pull request #71): "Design discrepancies"

1. **Design §3 gives a reason that does not hold.** It says "`unusable` stays this draw's own, since `read_page` drops those rows before any page is stored". A draw stores each page's whole payload, unusable rows included. `read_page` drops them when an earlier page is read again, so they enter neither the sift nor the rows counted. The outcome is the design's; the reason is this one.
2. **Design §7 says the end-to-end test's second draw costs "a few points".** It reads the zone and the same brackets as the first draw: up to 41 pages (decision 5). Task 5 measures it.
3. **Design §3's rows on the line are "the rows they hold, duplicates included".** This plan counts the rows `read_page` reads, which leaves out a row naming no report code or guild (decision 3). The two are equal on every stored page today.
