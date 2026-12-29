# Talents, stats and the potion before the pull, beside the kills

**Status:** approved by the owner on 2026-12-29, with the three choices of section 8 as recommended, and built the same
day in two pull requests: the potion (#191), then talents and stats, save §5.4, which is dropped. The fetch it needed was
allowed the same day, and spent 100 points on 50 kills.

**Amends** `2026-12-25-lab-player-page-design.md` §4.4, §12 and §13 (talents are no longer left out) and
`2026-12-29-lab-cheat-deaths-design.md` §5.3 (the players' details are asked for on the kills too).

Every figure given as measured was read offline on 2026-12-29 on the lab's base, by hand queries, on Mythic Ula'tek
unless said otherwise. They are exploratory until the code below gives them again.

## 1. What was asked

The owner, looking at the talent page Warcraft Logs draws from its top hundred: to see the talents other players take
beside ours, not to force a change but to bring the differences out and weigh whether one would have mattered; and to
see the potions used, whether there is a potion before the pull, and the players' average stats.

## 2. What is there already

| | Our 238 pulls | The kills |
| --- | --- | --- |
| Casts and buffs, so potions | held | held, on the 50 nearest at Ula'tek |
| Talents, stats | held in `PlayerDetails`; talents loaded, stats not | never asked for |

- **Three combat potions are drunk**, not one: Potion of Recklessness (1236994), Light's Potential (1236616) and Liquid
  Luster (1295132). `data/consumables.toml` names the first alone. Its correction is a change of the core, under way in
  a pull request of its own, and §4 waits for it.
- **A potion drunk before the pull shows** as its buff already on when the pull starts. On pulls of 40 s or more:

  | With one | Ours | Kills |
  | --- | --- | --- |
  | Damage dealers, first three nights | 8, 12 and 30 % | 93 % |
  | Damage dealers, the four nights since | 79 to 83 % | 93 % |
  | Tanks, the seven nights | 27 % | 84 % |
  | Healers, the seven nights | 0.1 % | 12 % |

- **A player's talents change within a night**: in 29 of 205 cases of one player, one night and one boss, 9 of them by
  a change of specialisation.
- **The stat blocks are whole**: none of 400 read had a stat whose lowest and highest values differed.
- **Fifty kills give enough peers** for 13 of the 14 specialisations of our latest night: 21 to 85 each, and 5 Frost
  Mages.

## 3. What this can say, and what it cannot

It can say who takes what: « 41 des 44 joueurs de ta spé prennent ce talent, pas toi », the figures being made up here. It cannot say that a talent
would have saved a raider or given them so much damage. Those who take another talent also differ by their skill, their
gear and their raid, and the log separates none of it.

So the blocks describe. No difference is written as a mistake, none is coloured as one, and none has a verdict. Stats
were already found not to explain survival: on the damage everyone takes, our raid reduces what the kills reduce.

## 4. The potion before the pull

Nothing to fetch.

**On the night page**, a block « Avant le pull », one row per damage dealer and per tank: the pulls started with a
potion on, those where one was drunk in the first 30 seconds instead, and those with neither. Above them, one line per
role gives ours beside the kills'. Healers have the line and no rows: few drink one in the kills either.

**On a raider's page**, one line in the same words, beside their peers added up.

- A pull shorter than 30 s is left out, 5 of our 238: a potion's buff could outlast it and leave no row in the log. The
  method line counts them.
- A pull whose buffs were never read is left out and counted, as everywhere (`upkeep_pulls`).
- The second potion is not shown. In the kills it comes near 4:50, and none of our pulls of this boss lasted five
  minutes.
- The potions are the core's group in `data/consumables.toml`, never a second list.
- `prepull.damage`, the share of damage dealers' starts with a potion on, is a measure of the night, so that it has its
  verdict against the night before and a note can name it.

> **Built 2026-12-29.** What the build settled:
>
> - *The kills are those whose buffs were read*, and the method line says how many. A night whose nearest kills are not
>   the latest draw's has fewer of them: 4 for two of our nights, 13 for another, 50 for the latest.
> - *A healer's page has its line too*, beside healers of their specialisation: the figure describes, and few drink one.
> - *`player.prepull` has no verdict.* It is not among the few measures a raider's page judges, but a note can follow it.
> - *The three starts occur*, over our ten night pages: 1,879 with a potion on, 1,227 with one drunk in the first
>   30 s, 1,567 with neither. Each of the 2,709 first potions put on after a start, ours and the kills', has its press in
>   the log within half a second.
> - The table of section 2 comes out again: 80.0 % against 92.7 % for the damage dealers of the latest night.

## 5. Talents and stats

### 5.1 What is fetched and kept

`PLAYER_DETAILS_QUERY` is asked for on the kills as on our pulls, 2.00 points each. It becomes a stream of its own that
a pull is whole without: a kill fetched before is asked for it alone, `lab load` counts those that lack it, and the
cheat deaths go on reading it on our side.

- `player_talents` takes the kills' rows too. Its readers on our side join `cheat_death_pulls` first and are unchanged.
- `player_stats`: one row per player and pull, the ratings of critical strike, haste, mastery and versatility. A block
  the core refuses, one whose value moved, gives no row.
- `detail_pulls`: one row per pull whose details were read, which whatever reads the kills' talents joins first.

`SCHEMA_VERSION` rises by one, so the base is rebuilt by `lab load --all`. (Amended: it does not, see the note at the
end of this section.) The players' details of the kills go to the
shared bucket with the rest of their rows, and the purge takes them back with them.

**Fifty kills, not 107.** The pages read the 50 kills nearest a night, and only those 50 have the buffs that say what
others gave a player. The other 57 would double the price and be read by no page. `lab references 3492` tops up the
50 for some 100 points, and the reading of the board. A night whose 50 nearest are not quite the same has a few more to
fetch. Kith'ix's 52 kills are not part of the owner's yes.

### 5.2 The names

The log gives a talent by a number, the game's `TraitNodeEntry` id. SimulationCraft's `trait_data.inc`, read on
2026-12-29 for build 12.1.7.71586, names every one of the 1,843 entries our players had, and says which are of the
class, of the specialisation or of a hero tree. `data/lab/talents.toml` keeps, for each entry, its name, its spell
and its tree, with the build and the day it was read. No other text is taken. (Amended: this said its node too. The log
gives it with each talent, so the file would have held it twice.)

An entry the file does not hold is counted in the method line and never shown under a guessed name. A new patch of the
game therefore shows as a count, not as a wrong talent.

The logs give an icon for about half of these talents, by the spell or by its name. The others have none: a talent
is always written by its name.

### 5.3 What the raider's page shows

A block « Talents et stats », folded under the blocks on how they play. Its peers are the page's own: the
specialisation's players in the kills near that night.

1. **The hero tree**: theirs, and how the peers share out.
2. **The differences**, against the peers of the same hero tree, since another tree changes the talents worth taking:
   - *« Presque tous le prennent, pas toi »*: a talent at least two peers in three have and the raider has not;
   - *« Tu le prends, peu le font »*: the reverse, one in three at most.

   Two talents of one node, a choice between two, make one row: « Cheat Death à la place d'Elusiveness ». A talent
   taken at a lower rank says so.
3. **The four ratings**, each with the peers' median and middle half. They are ratings, not percentages: the log gives no
   percentage, and turning one into the other needs a figure of the game that has no source here.
4. **All the talents**, folded, with the share of peers for each.

- Below ten peers of the same hero tree, all the peers are read and the page says so. Below three there is no
  comparison, as in the rest of the page.
- The raider's talents are those of most of their pulls that night. Where they changed, the page says on how many pulls
  they had each set, and compares the most played.
- Cheat deaths and defensives among the differences keep the sentence the project already has for them.

> **Built 2026-12-29.** What the build settled:
>
> - *`SCHEMA_VERSION` stays where it was.* The two new tables say the truth while empty: a pull with no row in
>   `detail_pulls` was never read. So no base has to be rebuilt; loading one of our reports again fills its own.
> - *« La plupart le prennent, pas toi »*, where this section said « Presque tous »: two in three is most, not nearly all.
> - *A difference counts points, not only talents.* Two peers in three with more points than the raider make a row, and so
>   does a raider with more points than two peers in three.
> - *Among peers of other hero trees, the hero trees' talents are left out*, since they would all differ.
> - *The most played talents are those compared*, the later set where two were played as much, and the page says on how
>   many pulls another was, and how many talents changed.
> - *The ratings are a table, not drawn*, folded with the rest: the raider's is the median of their pulls that night.
> - *The page's measures file holds the block* under `builds`, so that a note knows why a spell is not pressed; no note
>   may ask for another talent.
> - *A versatility under zero is the log's*: 246 of 1,600 players have one, ours and the kills' alike, and the page says
>   that it is no mistake of its own.
> - *The states occur.* On the latest night, 19 raiders of 20 are set beside 21 to 85 peers of their hero tree, and one,
>   a Frost Mage, beside all 5 there are; one changed talents; 8 have a choice made the other way, 3 a talent at a lower
>   rank, 6 no talent missing and 4 none of their own. No talent was without a name. More points than most occurs once,
>   over the 80 raiders of our four nights at this boss.
> - *An earlier night has few peers with talents*, since its 50 nearest kills are not the latest's: 4, 4 and 13 were
>   fetched. Its page says how many peers' talents are known, and 10 of those 60 pages have too few to compare.
> - *`lab references --ask` counts the kills held without their players' details*, since a draw pays for them.

### 5.4 Weighing a difference

For each difference with at least ten peers on both sides, the page gives the damage a second of those who have the
talent and of those who have not, at the raider's own moments and in their situation, as the damage block does. The
badge is `exploratory`, and one sentence says that the two groups differ by more than a talent.

> **Dropped 2026-12-29**, by the rule below. Over the 20 raiders of the latest night, 66 differences: 14 have ten peers
> on both sides, before the raider's situation cuts them again, and five of those are healers', who have no damage block.
> The page says that it does not estimate what a talent would change, and why.

This part is built last, and only if the kills can feed it. A talent nearly everyone takes leaves too few on the other
side, and the raider's situation cuts the peers again. Once the kills are fetched, the plan counts how many differences
of our raiders pass that floor. If hardly any does, the part is dropped and the page says that the kills cannot tell.

## What its plans settled

One plan, of two parts, one a pull request. What each settled is in the notes of §4, §5.3 and §5.4, and:

- *The players' details are asked for last*, after the cheat deaths' debuffs, and on every profile; our cheat deaths are
  read only where both are there.
- *A pull is counted without them by `lab load`*, and a draw says before it fetches how many kills it is to ask for them
  alone.

## 6. What this does not do

- Name a best build, or advise a change.
- Compare trinkets, gems, enchants or tier pieces, though the same answer holds them: they can be a later step.
- Read flasks and food. The ids the project holds matched almost nobody on either side.
- Read talents on the night page or the boss page.
- Fetch anything for a boss other than Ula'tek without the owner's word.

## 7. How it is checked

- Unit tests for each rule: the share of two in three, a node's choice, a lower rank, a build that changes, the floors
  of three and ten peers, an entry the file does not know.
- A test that a kill fetched before is asked for its details alone, and one that our cheat deaths read as before.
- The live end-to-end test of `lab references` fetches a kill's details. It spends quota, so it waits for a yes.
- On our real nights, how often each state occurs, for every raider of the latest one: a state that never occurs is a
  defect until explained. The thresholds of §5.3 are chosen before the kills are read, and are looked at again there.
- The figures of §2 come out again from the tested code.

## 8. What the owner decided

All three as recommended, on 2026-12-29.

1. **The list of names.** SimulationCraft is under the GPL and this repository under the MIT licence. The list would hold
   facts of the game, a number and the name it stands for, with its source, as `data/lab/cheat_deaths.toml` already
   does for a handful. Here it is some thousands of them. Recommended: keep them in the repository. Otherwise the file
   stays out of it, under `lab-data/`, and each machine makes its own.
2. **Fifty kills rather than 107** (§5.1). Recommended.
3. **Two pull requests**: the potion first, which needs no fetch, then talents and stats. Recommended.
