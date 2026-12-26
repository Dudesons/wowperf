# The raid lab's player page, the cycle block: implementation plan

**Goal:** a raider's page also says how they play: the spells they cast, their damage cooldowns, the
time they cast nothing, and how much of the time their debuffs and their own buffs are up, over that
night and the two before it, beside every player of their specialisation in the kills near that night.

**Spec:** `docs/plans/2026-12-25-lab-player-page-design.md`, §5.2, §6 and the third row of §9. It
extends slice 2 (`docs/plans/2026-12-26-lab-player-damage-plan.md`), whose constraints all hold: test
first, the sanctioned names only, one raider named, no verdict, no network, no change of schema, and
no opening of the owner's own database.

This plan records the rules and the order of work. The code is the record of the rest.

## What was measured first

On a copy of the lab's database, over the latest Ula'tek night and the kills:

- **One press can be several rows.** Mutilate is written three times, under two ids, within 50 ms.
  Nothing else on a row tells an echo from a press.
- **An empowered spell has its `cast` row** beside its start and its end, so `cast` rows alone count
  presses on every class.
- **A proc can be written as a cast** (an Assassination Rogue's Fatebound Coin). No field tells it
  apart. Both sides are written alike, so the comparison holds, and the page says it.
- **A buff list is long and mostly not a choice.** 30 to 45 of a raider's own buffs pass a tenth of
  the time: procs, trinkets, runes. Those that bear the name of a spell the specialisation casts are
  few, and are what a player keeps up.
- **Not every add's death is in the log.** Of 17 types, 6 die in the log most of the time. The others
  leave without a death row, and their time alive is not known.
- **One name can be two ids** (Kingsbane, Crippling Poison), up at the same time.

## The rules

1. **Beside whom.** Every figure of the block is read beside all the peers, whatever they received
   (design §4.3), at the raider's own moments (`kill_cut.py`).
2. **A press** is a `cast` row, while alive. Rows of one name within 50 ms of the one before
   are one press. A spell is its name, so two ids of one name are one spell. An id four fifths of whose
   rows come within a second of a row of another id of its name is its echo, and no press.
3. **A spell has its row** where the raider pressed it tonight, or at least half the peers did. One
   pressed a minute or more, on either side, is in the table; the others are folded under it.
4. **A cooldown** is an entry of `data/throughput_cooldowns.toml` for the specialisation, under rule
   3, and has its row in that table alone. What a pull allowed is its charges, plus one for each whole
   base cooldown within the time alive. The figure is presses over that. Talents shorten cooldowns, so
   it can pass 100 %, on both sides alike.
5. **The first press** of a cooldown is a moment, the median of the pulls in which it was pressed. A
   peer's counts where at least one of our pulls was still going then.
6. **Time without a cast**: the gaps of more than three seconds between two rows of any kind, starts
   of casts included, as a share of the time alive. The pull's start and the end of what is read bound
   a gap too.
7. **Upkeep is the time covered**, the bands of one name joined. A row is there from a tenth of the
   time, for the raider tonight or in the peers' median.
8. **On a boss** upkeep is read by phase, in the phases the damage block reads. **On an add type** it is
   read over the lives of its copies, one that did not die living to the end of what is read. A type is
   read only where the log gives the death of at least half its copies, over everything read.
9. **What a player keeps up is what they press.** A debuff or a buff that bears the name of a spell
   of rule 3 is in the table. The others are folded under it.
10. **A buff from before the pull** that nothing touched has no band. A pull of ours whose aura table
    lists it all the same is left out, and so is a peer never seen with it, whose kill has no such
    table. The band is that of the peers who have it.
11. **A pull without its bands** says nothing of upkeep (`upkeep_pulls`), and the block says so.

## Files

| File | Holds |
| --- | --- |
| `src/wowperf/lab/readings.py` | `Mark`, `Band`, `Reading`, `read_beside`, moved out of `player_model.py` unchanged, for both blocks to use |
| `src/wowperf/lab/measures.py` | one unit more, `PER_MINUTE` |
| `src/wowperf/lab/cycle.py` | the rules above, pure |
| `src/wowperf/lab/cycle_rows.py` | what the block reads from the database |
| `src/wowperf/lab/cycle_model.py` | the block's view model, in French |
| `src/wowperf/lab/pages/cycle.html.j2` | the block; `player.html.j2` includes it |
| `src/wowperf/lab/player*.py` | the block joined to the page, its measures to the file |

## Tasks

Each one test first, and the lab's suite, `ruff` and `mypy` green at its end.

- [ ] 1. Move the readings, and add the unit
- [ ] 2. The rules, pure
- [ ] 3. The reader
- [ ] 4. The view model, joined to the page's
- [ ] 5. The template, and the words of each state
- [ ] 6. The end-to-end test, `CLAUDE.md`, the design's amendments
- [ ] 7. Every raider of every night, on a copy: how often each state occurred, and some figures
      worked out a second way
- [ ] 8. A review by someone who did not write it, and its fixes

## For the owner to confirm

1. The upkeep table shows what bears the name of a spell pressed. Everything else, procs and trinkets
   included, is folded under it, not dropped.
2. Add types whose death the log does not give are left out of the upkeep.
3. A cooldown's allowance uses the base cooldown, as everywhere else in the tool.
