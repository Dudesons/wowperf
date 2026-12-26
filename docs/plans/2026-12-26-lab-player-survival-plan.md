# The raid lab's player page, the survival block: implementation plan

**Goal:** a raider's page also says how they survive: how often they die before the loss and of what,
what they still had at each death, how often they press their defensives, and how often the abilities
that kill us touch them, over that night and the two before it.

**Spec:** `docs/plans/2026-12-25-lab-player-page-design.md`, §5.3, §6 and the fourth row of §9, as
amended with this plan. It extends slices 2 and 3 (`2026-12-26-lab-player-damage-plan.md`,
`2026-12-26-lab-player-cycle-plan.md`), whose constraints all hold: test first, the sanctioned names
only, one raider named, no verdict, no network, no change of schema, and no opening of the owner's own
database.

This plan records the rules and the order of work. The code is the record of the rest.

## What was measured first

On a copy of the lab's database, every figure over our latest Ula'tek night and the 50 kills near it
unless it says otherwise:

- **A peer's own figure is nearly always zero.** A kill's player dies once in a hundred pulls at our
  moments; ours die 0 to 43 times. A peer is one pull of two minutes, so a median over peers reads 0
  for any rare thing, even where the rates are equal. Peers must be added up, not set side by side.
- **The kills alone would blame a raider for the raid.** Each of our 14 damage dealers took 29 to 39
  Putrid Membranes in ten minutes of P1, where at least three kill players in four took none. That gap
  is ours together, and no one's own.
- **The rest of the raid can be read at the same moments.** It took the same pulls. Over all our nights,
  5 of them on 2 bosses, 90 of the 100 raider-nights have at least three others of their role; the 10
  others are tanks. Coiled Altar has no kill at all, and the raid is then the only thing to read
  against.
- **It tells raiders apart.** Among those 90, 22 die more than the middle half of the others, 46 within
  it and 22 less. For the hits: 171 more, 241 within, 164 less.
- **A role is not one way of being hit.** In the kills, melee specialisations take 87 Caustic Waves
  where an even share is 64, and ranged ones 79 for 102, beyond chance. On our night they do not
  differ on it, and no other of the six shows a wider gap. Three roles stay enough, and the page
  says that a melee and a ranged player may differ.
- **Few hits each.** Of 576 raider and ability pairs, 402 have 20 hits or more, 148 fewer and 26 none.
- **Defensives are pressed on both sides**, but rarely: of the 71 a night's raiders could press, 13 are
  pressed by nobody, and 25, those 13 included, count fewer than ten presses of the peers at our moments.
- **Hardly anybody comes back.** Of 561 deaths of ours that night, those after the losses included, 21
  were followed by a return. The time spent dead is 0 to 3 % of our pulls, and says little more than
  the share after the first death, which the page already gives.
- **Every counted death has its tools judged**, all 518 of ours, and 10 name no killing ability.

## The rules

1. **What is read.** Deaths are read over the whole pull up to its loss, a player brought back
   included. Everything else is read while alive, up to the first death, as in the other blocks.
2. **Beside the raid.** The others of the raider's role, in the raider's own pulls of that night, those
   who played at least half of them. Each gives one figure. From three of them on, the page draws their
   median and their middle half. It gives no range and names nobody. A phase counts for each from ten
   seconds alive in it.
3. **Beside the kills.** The peers of the role, all added up: what happened to them at the raider's
   moments (`kill_cut.py`) over the time or the pulls it is counted in. One figure, from three peers on,
   with how many they are. No band: rule 2's reason. For deaths the moments are those of the pulls up to
   their loss, not up to the raider's death, which is what is being counted.
4. **Deaths before the loss**, for a hundred pulls, beside both. The page says that a kill is a pull in
   which few die, so its figure is what a kill looks like and not an average.
5. **Of what.** The raider's deaths by killing ability, counted on each night, the most frequent first.
   Those without one are a row of their own.
6. **Each death of the night** has a row: the pull, linked to its report as on the night page, the
   moment, the phase, the ability, how fast it came (`death_classes.py`), and which of the raider's own
   defensives and consumables were ready, by the states the lab stored. A defensive never pressed at any
   of those deaths' pulls is left out, by the rule of `death_tools.used_tools`. No band: the lab judges
   no kill.
7. **Defensives pressed**, for ten minutes alive: each entry of `data/defensives.toml` for the
   specialisation that the raider pressed that night, or at least half the peers did. A press is read as
   in the cycle block. A defensive belongs to a class, so it is read beside the peers of the
   **specialisation**, added up as in rule 3, and not beside the raid. It leaves the cycle's table of
   spells: a spell has one row on the page.
8. **Hits taken**, for ten minutes of the phase alive: the abilities the night page measures
   (`measured_abilities`), each in its phase, a hit being a contact of `contacts.py`. Beside both.
9. **Already hurt**: how many of those hits found the raider under 70 % of their life
   (`HURT_PERCENT`), written as a count of a count. It has its percentage from 20 hits on
   (`LEAST_CONTACTS`), the raid's others and the kills added up under the same floor.
10. **It describes.** No verdict, no colour for more or less. Being hit may be the raider's job, as a
    tank's is, and the page says so.

## Files

| File | Holds |
| --- | --- |
| `src/wowperf/lab/night_measures.py` | the choice of the measured abilities, readable without the boss's life |
| `src/wowperf/lab/contact_rows.py` | its two readers of contacts, made public, unchanged |
| `src/wowperf/lab/survival.py` | the rules above, pure |
| `src/wowperf/lab/survival_rows.py` | what the block reads from the database |
| `src/wowperf/lab/survival_model.py` | the block's view model, in French |
| `src/wowperf/lab/pages/survival.html.j2` | the block; `player.html.j2` includes it |
| `src/wowperf/lab/cycle_model.py` | the defensives leave its table |
| `src/wowperf/lab/player*.py` | the block joined to the page, its measures to the file |

## Tasks

Each one test first, and the lab's suite, `ruff` and `mypy` green at its end.

- [ ] 1. Make the measured abilities and the contacts readable from outside the night page
- [ ] 2. The rules, pure: the raid's band, the peers added up, the deaths, the hits, the defensives
- [ ] 3. The reader, the raid's others included, by role and by the raider's own pulls
- [ ] 4. The view model, joined to the page's, and the defensives out of the cycle's table
- [ ] 5. The template, and the words of each state: no kill, too few others, too few peers, a tank, no
      death, no hit, a phase not reached
- [ ] 6. No teammate named: a test that no other raider of the night is on the page or in its file
- [ ] 7. The end-to-end test, `CLAUDE.md`, and what the build changes in the design
- [ ] 8. Every raider of every night, on a copy: how often each state occurred, and some figures worked
      out a second way. The players the night page names as most hit must be over the median of
      their role here, where it has one
- [ ] 9. A review by someone who did not write it, and its fixes

## Confirmed by the owner, 2026-12-26

1. **The rest of the raid is on the page**, as a median and a middle half of the raider's role, naming
   nobody. The design read the raider beside other guilds and beside their own nights alone. Without it
   the block would blame each raider for what the whole raid takes.
2. The time spent dead, which the design promised to this block, is left out: it says what the page
   already gives.
3. Defensives move from the table of spells to this block.
4. The hits are those of the abilities the night page measures, five to eight of them on our nights,
   and not of every ability.
