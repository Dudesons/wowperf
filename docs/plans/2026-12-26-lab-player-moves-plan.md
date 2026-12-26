# The raid lab's player page, what moved and the note: implementation plan

**Goal:** a raider's page opens on a note the raid leader validated, says what became of the points of the
note before it, and gives a verdict on the few figures that have a good and a bad way to move.

**Spec:** `docs/plans/2026-12-25-lab-player-page-design.md`, §5.5, §5.6, §6 and the fifth row of §9, as
amended with this plan. It extends slices 2 to 4 (`2026-12-26-lab-player-damage-plan.md`,
`2026-12-26-lab-player-cycle-plan.md`, `2026-12-26-lab-player-survival-plan.md`), whose constraints hold:
test first, the sanctioned names only, one raider named, no network, no change of schema, and no opening of
the owner's own database. Their "no verdict" ends here, for the measures of rule 3 and no other.

This plan records the rules and the order of work. The code is the record of the rest.

## What was measured first

On a copy of the lab's database, over the 53 pages, all of Ula'tek, that have a night before theirs. The
verdict is the lab's own (`measures.py`, `judge`).

- **A page holds about 160 measures** (median; 186 at most), and the rule lets one in ten out by luck. Judged
  all, 25 % come out clear between two nights, and 9 to 11 % between two halves of one night: some fifteen
  verdicts a page would be luck, and nothing would tell them from the others.
- **A rate depends on when a pull ends, and our nights do not end alike.** In P2 the raider's shorter pulls
  do 21 % more damage a second than the longer ones, since they hold the burst and little else; in P1, 9 %
  less. From one night to the next the time alive in P2 went up by 43 % (median). Read as it is, a raider
  who lives longer reads as one who does less. The time without a cast goes the other way: it is a third
  lower in the shorter pulls.
- **Read at the same moments (rule 1), the verdict changes** for 28 of 82 phase rates, 26 of 53 silences,
  175 of 960 spells, 43 of 143 defensives, 73 of 373 hits, 110 of 421 rates by target and 5 of 53 deaths.
  The gap changes sign on 22 of the 82 phase rates.
- **What is a share of a time that is itself read moves little**: upkeep and cooldown use are the same in
  short and long pulls (median ratios of 1.00 and 1.02).
- **Not every upkeep is something to keep up.** Of the 559 rows for what a raider presses, 348 have a peers'
  median under 50 %: windows of a cooldown, potions, a sprint. Above it stand Rupture, Moonfire, Sunfire,
  Rejuvenation, Battle Shout.
- **The list of rule 3 has 8 rows on the middle page**, 3 to 21, the 39 upkeep rows with no band left out of
  the count. 23 % are clear between two nights, 10 % between the odd and the even pulls of one, as luck alone
  would have it. 10 of the 53 pages have none clear.
- **No raider's situation differed** between their two last nights: 48 without Power Infusion on both, 5
  with it on both. The state of rule 4 is real and has not occurred.
- **A measure can leave the page from one night to the next**: 64 of 933 spells, 42 of 1,328 debuffs, 88 of
  1,651 own buffs, 53 of 362 hits. Followed by a note, those rows are the ones that matter most: a spell no
  longer cast is the point.

## The rules

1. **Every night is read at tonight's moments.** A rate over time alive counts a pull's time for what the
   raider's pulls, those of the nights shown together, usually give in the moments it lived; the scale leaves
   tonight's figure as it is. An earlier night then reads as what it would have given over tonight's moments.
   It holds for damage a second, by phase and by target, spells, defensives and hits by the minute, silences
   and deaths. It does not touch shares, upkeep, cooldown use, first presses, nor the peers, who are cut
   already.
2. **One figure a night, everywhere.** The earlier nights' marks and tooltips, the measures file, the verdict
   and the note all read rule 1's figure. The figures of an earlier night already on the page therefore
   change, and its method says so.
3. **What is judged**, against the raider's night before on the same specialisation:

   | Measure | Better |
   | --- | --- |
   | Damage a second alive, by phase | higher |
   | Time alive without a cast | lower |
   | Deaths before the loss | lower |
   | Each damage cooldown's presses against what it allowed | higher |
   | Each effect the raider presses and keeps up, where the peers' median is half the time or more; with no band, where the raider's figure is on either night | higher |

   Everything else has no good way to move, and says so: spells, shares, rates by target, hits, defensives,
   first presses, what others gave.
4. **No verdict on damage where the situation differs** between the two nights, or is not known on one: the
   page says which entry was there on one night and not the other.
5. **A point of the note can follow any measure of the page.** One without a good way to move reads `plus`,
   `moins` or `pas net`, by the same rule of chance, and never `mieux`.
6. **What was worked on.** The points of the validated note of the raider's night before, that same one rule
   3 judges against, each with its measure on both nights. A draft asked nothing of anyone. The measures it
   follows keep their row tonight, under a floor or at zero; one that has none left says so.
7. **The note** is `notes/players/<player>-<code>-<encounter>.toml`, `<player>` as the page's own file has it.
   The rules are the core's (`domain/report/note.py`): no figure of its own, a measure in braces. Its sides
   are `before`, `peers`, `raid` and `kills`, each refused where the measure has none. A session drafts it,
   the raid leader alone validates it, and the lab writes none. It says « tu ».
8. **A note that names another raider of ours is refused**, by the names of the nights shown, whole and with
   their capitals: the page is handed to one person.
9. **The page opens** on the note's headline and summary, the points, what was worked on, then the judged
   measures, those that moved first. With no note it opens as today, then on the measures. A draft says that
   it is one. The first night at a boss has no verdict.
10. **It says what a verdict is**, in words: luck makes about one in ten, `pas net` does not say that nothing
    changed, and the raid's own progress moves a raider's figures too.

## The one piece of new arithmetic

Tried outside the repository on 2026-12-26: seven tests, `mypy` and `ruff` clean. The usual
is made from every night together, so dealing the pulls at random leaves it as it is. The verdict is then fair
where the nights' pulls last alike, and only nearly so where they do not: see « What the review found ».

`src/wowperf/lab/moments.py`:

```python
# ABOUTME: Reads every night of a raider at the moments of the fight they were alive in tonight.
# ABOUTME: Pure: a pull's time counts for what the raider usually does in the moments it lived.

from bisect import bisect_right
from collections.abc import Mapping, Sequence

from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import Part, PullKey

Happened = Mapping[PullKey, Sequence[tuple[int, float]]]
"""What each pull saw: the moment, in ms into the time read, and how much."""


def usual_by(stays: Mapping[PullKey, int], happened: Happened) -> dict[PullKey, float]:
    """What the raider's pulls together make usual up to the end of each: at every moment, the
    mean over the pulls that were still there, added up."""
    cut = cut_at(stays.values())
    moments: list[int] = []
    totals = [0.0]
    for at_ms, amount in sorted(
        (min(at_ms, stays[pull]), amount)
        for pull, seen in happened.items() if pull in stays for at_ms, amount in seen
    ):
        moments.append(at_ms)
        totals.append(totals[-1] + amount / (cut.share(at_ms) * len(stays)))
    return {pull: totals[bisect_right(moments, stay)] for pull, stay in stays.items()}


def at_tonights_moments(
    parts: Mapping[PullKey, Part], stays: Mapping[PullKey, int], happened: Happened,
    tonight: str,
) -> dict[PullKey, Part]:
    """The parts of a rate, each pull's `out_of` made what is usual in the moments it lived, on
    a scale that leaves tonight's own figure as it is. An earlier night then reads as what it
    would have given over tonight's moments: nothing, where nothing ever happens in them. A
    night over before anything ever happens gives no part, since it says nothing of what follows."""
    usual = usual_by(stays, happened)
    whole: dict[str, float] = {}
    spent: dict[str, float] = {}
    for pull, part in parts.items():
        whole[pull[0]] = whole.get(pull[0], 0.0) + usual[pull]
        spent[pull[0]] = spent.get(pull[0], 0.0) + part.out_of
    if not whole.get(tonight):
        return {pull: Part(0, part.out_of) for pull, part in parts.items()}
    scale = spent[tonight] / whole[tonight]
    return {
        pull: Part(part.amount, scale * usual[pull])
        for pull, part in parts.items() if whole[pull[0]]
    }
```

Its tests: the same play over longer pulls reads the same; tonight's figure does not move; a night twice as
strong reads twice as strong; equal stays change nothing; nothing anywhere keeps its zeros; what an earlier
night saw past tonight's last moment is left out; a night gone before anything happens has no figure; what happens as a pull ends counts for it.

## Files

| File | Holds |
| --- | --- |
| `src/wowperf/lab/moments.py` | rule 1, pure |
| `src/wowperf/lab/measures.py` | `Better.NEITHER`, and `Verdict.MORE` and `Verdict.LESS`, which `judge` gives a measure with no good way to move. A night's measures use none of them |
| `src/wowperf/lab/readings.py` | a reading carries its `Measure`, so that it can be judged later; `measure_of` takes which way is better, `NEITHER` unless told |
| `src/wowperf/lab/player_model.py`, `cycle_model.py`, `survival_model.py` | rule 1 where each rate is read, and the measures a note asks for keep their row |
| `src/wowperf/lab/survival_rows.py`, `night_measures.py` | the hits a note follows are read too, by the `asked` that `measured_abilities` has already |
| `src/wowperf/lab/player_moves.py` | rules 3 to 6: which are judged, the verdicts, the opening |
| `src/wowperf/lab/player_notes.py` | rules 7 and 8: the path, the sides, the names refused. `notes.py` reads the file for both |
| `src/wowperf/lab/opening_model.py`, `pages/opening.html.j2` | the points and what was worked on, taken out of the night's opening for both pages to draw |
| `src/wowperf/lab/pages/moves.html.j2` | the table of judged measures; `player.html.j2` includes it |
| `src/wowperf/lab/player.py`, `src/wowperf/cli.py` | the note found and checked after the measures are written, as `lab night` does, and the path printed |
| `.claude/skills/drafting-a-player-note/SKILL.md` | how a session drafts one: the measures file, what a verdict licenses, what to put first, the peers in the raider's situation, a figure the page calls no fault, one point one measure, three points at most |

## Tasks

Each one test first, and the lab's suite, `ruff` and `mypy` green at its end.

- [x] 1. `moments.py`, then every rate of the page through it; the tests that state an earlier night's figure are
      worked out again by hand, never copied from the output
- [x] 2. `NEITHER`, `MORE` and `LESS`; a test that no measure of a night page uses them
- [x] 3. The judged list and its verdicts, the situation's refusal included; the measures file gains `better`,
      `verdict` and `chance`, null where a measure is not judged
- [x] 4. The night's opening cut into its parts, a refactoring: the pages of `lab night` stay the same to the byte
- [x] 5. The player's note: its path, its sides, its refusals, and the note of the night before
- [x] 6. The followed measures kept on the page: a spell no longer cast, an upkeep under the floor, a hit whose
      ability the night page no longer measures
- [x] 7. The page: header, points, what was worked on, the table, the method, and the words of each state
- [x] 8. The command and what it prints; `lab purge` says that a raider's note quoting the kills is refused too
- [x] 9. The skill, and the tests that hold it to the file's fields, the command and an example the lab takes;
      `CLAUDE.md`, which counts five skills; the end-to-end test; what the build changes in the design
- [x] 10. Every raider of every night, on a copy: how often each state occurs, tonight's figures the same as
      before the slice, and the verdicts worked out a second way. The clear share between the halves of one
      night must stay near one in ten
- [x] 11. A review by someone who did not write it, and its fixes
- [ ] 12. One real raider, chosen by the owner: a draft, which he corrects and validates. The slice is done
      when that page opens on it (design §9)

## What the review found

By an agent that had not written it, on 2026-12-26. Each is fixed, with a test that fails without the fix.

- **An effect or a cooldown given up left the page**, under the floor of a row, while the same change the
  other way read as `mieux`. What the raider kept up half the time or more the night before, and a damage
  cooldown they pressed then, keep their row and are judged.
- **Two verdicts were firm and wrong where nothing is usual**: an earlier night's deaths past tonight's last
  moment counted, and an earlier night over before anything ever happens read as a zero. The first now counts
  for nothing, and the second has no figure.
- **A spell's key can change**: it is the lowest id any report lists for the name, and a report read since can
  lower it. A note's keys are read as they stand today.
- **The note of the night before is held to the names in its titles alone**, the only words of it drawn.

One thing is said and not fixed. Rule 1 leaves the deaths' verdict less fair where the pulls of one night last
two or three times those of the other: simulated, 12 to 16 % come out clear by luck, against 4 to 7 % on
pulls that last alike. The page and the skill say so. Without rule 1 it is worse.

One is left as it is. The day two of our raiders share a name, the server joins their files' names, and the
notes written before are no longer found.

## Confirmed by the owner

All five on 2026-12-26.

1. **Eight judged figures and not 160.** The design gave a verdict to every measure of the page. That would
   print some fifteen lucky verdicts on each.
2. **The earlier nights' figures change on the page**, read at tonight's moments. Without it, living longer in
   P2 reads as doing less damage.
3. **No good or bad for hits, spells and defensives**: `plus` or `moins` where a point follows one. Taking a hit
   may be the raider's job, and pressing a spell more is not always better.
4. **A note that names another of our raiders is refused**, not only advised against.
5. **A skill of its own**, beside the night note's: the file, the reader and what to put first all differ.

## Not in scope

- A change to the verdict's rule (issue #91). The night page's own verdicts read each night whole, with the
  same weakness as here on a rate; this slice does not touch them.
- Placement, which is slice 6, with its own design first.
