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

## Not in scope

- **Reading more than one bracket below.** §3.1 measured what it would add.
- **A guild's first kill within one bracket.** The board shows only its fastest there.
- **Telling when our night's partition differs from the kills'.** Our wipes carry no partition.
- **Removing the kills set aside from the database.** They stay loaded and unused; `lab purge`
  (slice 7) is where data leaves.
