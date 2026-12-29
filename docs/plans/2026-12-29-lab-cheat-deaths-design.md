# The death card and the timeline, one step closer: design

Approved on 2026-12-29 by the repository owner, as four changes in one pull request, with leave to
widen the search to defensives, cheat deaths and talents. Every figure below was read that day on
the lab's own base, our nights and the kills of other guilds, or on one live pull; none of it is a
tested measure.

## 1. What was asked

1. From a death card, a button that opens the timeline on that death.
2. The cooldowns the lab misses, cheat deaths first: rogue, death knight, demon hunter tank.
3. Why Ula'tek's Caustic Waves is not seen on the timeline.

The third had a plain answer. The wave is counted, and it is in the list of sources, but the colours
go to the heaviest sources: on three of our seven Ula'tek nights the wave is eighth, so it falls in
« Autres », though it is what kills us most on those same nights.

The second turned up two faults in the lists the core reads too: ids that no longer match what the
game writes (§3).

## 2. From a card to the timeline

Each card has a link, « Voir sur la frise ». It opens the timeline on the card's pull, with the dead
player chosen in « Qui », so their own defensives show, and the zoom on the thirty seconds before the
death and the ten after. The source goes back to « Toutes les sources ».

- The place is written in Python (`TimelineView.spots`, by card key): the pane, the scope and the two
  seconds, held inside the fight. The script sets the three choices from it and computes nothing.
- The death's own name on the timeline is lit and scrolled to, by the rule that already lights the
  link a card was opened from. A click on it, or on « Revenir à la fiche », goes back to the card.
- « Revenir à la fiche » starts hidden, and is shown by that link alone.
- No link where there is no timeline (a night being followed), or where the pull is not on it.

## 3. The ids

An id that matches nothing fails without a word: the ability reads as never pressed, and the lab
leaves out what a player never pressed. Checked by specialisation over the lab's base:

| Entry | Listed | What the log casts |
| --- | --- | --- |
| Divine Protection, Retribution | 498 | 403876, in all 819 casts |
| Deep Breath, Devastation | 357210 | 433874, in all 583 casts |
| Lay on Hands, the three Paladins | 633 | 633, or 471195: one player casts one of the two, but for one of ours who cast both |

The first two entries take the id the log casts. So does the lab's own table of what reduces damage:
403876 took 29 % off 5,967 of our hits.

**An external can have a second id.** `ExternalAbility` gains `also_cast_as`, and what reads presses
of an external matches `cast_ids`, the entry's id then its others. Its `ability_id` stays the one the
pages draw and key on. The field is on externals alone. The audit below, once built,
found a defensive that needs it too, Guardian of Ancient Kings, which 8 of 32 Protection paladins cast
under 212641, none of them ours: many more readers match a defensive by one id, so it is work of its
own. A second entry of the same name would have shown « Lay on Hands, never pressed » beside « Lay on
Hands, ready ». A test refuses it on an external marked `group`: the lab reads the raid's cooldowns by
one id.

**`audit-data` looks by specialisation.** It counted casts by id over every player, so Holy's 498 hid
Retribution's. The core's cache cannot do better: a cached page does not say which report it is of.
The lab's base can, so where it exists the command adds what it says: each entry that no player of its
own specialisation cast, though some were there, with what they cast under the same name, and each
entry that is cast under a second id. Many are talents nobody took and buttons that repeat themselves;
the audit reports and does not judge, as before. `--data-dir` names the base.

## 4. A colour for what kills most

The source that dealt the most counted deaths of the night has a colour among the six, whatever its
weight: when it is not among the six heaviest, it takes the place of the sixth. Deaths of every player
count, falls apart since they have no source. On a tie the heaviest goes first. It must have hit
somebody other than a tank, since the six colours are those of the raid without its tanks. The tanks'
own colours do not change. The method line says so.

## 5. Cheat deaths

A cheat death is a talent that saves its player from a killing blow by itself. Nobody presses it, so no
cast says it: it is not a defensive, and never enters the core's lists.

### 5.1 What the log gives

- **That it happened.** Each puts a debuff on its player that lasts its recharge. Read live on 23 pulls,
  ours and kills of other guilds: Cheated Death 14 times, Perdition (Purgatory) 16, Uncontained Fel
  (Last Resort) 10, Cauterized once, and Defy Fate's 6, always by the player on themself. Where the
  log shows its end it lasts the recharge exactly: 360.0 s five times out of five for the Rogue's,
  240.0 s four out of four for the Death Knight's. The lab never asked for the players' debuffs.
- **Who has it.** `playerDetails` with `includeCombatantInfo` gives each player's `talentTree`, a list
  of `{id, nodeID, rank}`, for every player of the live pull read. The `id` is the game's
  `TraitNodeEntry` id, which its public tables join to a spell: 1,528 of the pull's 1,548 were found
  there. On that pull both Blood Death Knights had Purgatory and Blood Draw, and neither Rogue had
  Cheat Death.

The second was not known when this was approved, and changes what can be said: the lab was to stay
silent on a talent it could not see. It now says « Talent pas pris ».

### 5.2 The list

`data/lab/cheat_deaths.toml`, one entry per talent: its class, its spell id and name, its talent entry,
the id the log shows when it triggers and whether that is a buff or a debuff, the id of its effect
where one was seen, and its recharge.

| Talent | Class | Entry | Trigger | Effect | Recharge |
| --- | --- | --- | --- | --- | --- |
| Cheat Death | Rogue | 114737 | debuff 45181 | buff 45182 | 360 s |
| Purgatory | Death Knight | 96264 | debuff 123981 | debuff 116888 | 240 s |
| Last Resort | Demon Hunter | 112895 | debuff 209261 | none seen | 480 s |
| Cauterize | Mage | 135612 | debuff 87024 | debuff 87023 | 360 s |
| Defy Fate | Evoker | 115522 | debuff 404369 | buff 404381 | 360 s |
| Blood Draw | Death Knight | 96184 | buff 454871 | the same | 120 s |

The entries and the recharges are those of the game's data of build 12.1.7 (SimulationCraft's dump and
wago.tools), read on 2026-12-29. Blood Draw does not stop a killing blow: it reduces damage by itself
under a low life. It is in the list because the question was about the Death Knight's several nets,
and because its own debuff is not in the log, its buff is what says it. Our shortest gap between two is
120.2 s.

Left out: Kill or Be Killed (Fury), which no pull read shows; Restitution (Holy Priest), which brings
back a dead player and does not keep one alive; Guardian Spirit and Ardent Defender, which somebody
presses and the lists already hold; and the other effects that trigger by themselves under a low life,
some fourteen talents.

Defy Fate leaves `data/defensives.toml`, where it stood as a button: it is passive, nobody ever cast it
in the lab's base, and it read « never pressed » on every card.

### 5.3 What is fetched and kept

Two requests more a pull, on our side alone: the players' debuffs filtered to the ids of the list
(`PLAYER_DEBUFFS_QUERY`, 1.02 points) and the players' details (`PLAYER_DETAILS_QUERY`, 2.00 points).
They are read together or not at all, as the bands are: a pull fetched before is whole without them,
is counted by `lab load`, and `lab provision` fetches what it lacks. A change of the list's debuffs
changes the filter, so the request: every pull then lacks it.

- `cheat_deaths`: one row per trigger, which, when, and when its effect ended where the log shows it.
- `player_talents`: one row per talent entry a player had in a pull. Whole, since it is paid for: it
  will also tell a defensive never pressed from one never taken, which no page says yet.
- `cheat_death_pulls`: one row per pull read, so that a pull never read is not taken for a quiet one.

`SCHEMA_VERSION` goes to 11, since §3 changes the defensives stored at each death.

### 5.4 What is said

On a death card, under the player's defensives, one line per talent of the list their class has:

| State | When |
| --- | --- |
| « Déclenché il y a X s » | the last trigger of the pull before the death |
| « Pas déclenché du pull » | the talent was taken, and nothing triggered |
| « Talent pas pris » | the talent was not taken |

Never « prêt »: a talent that did not trigger may have been unable to, by the rules of the blow, and a
recharge that a talent shortens is not in the log. A pull never read has no line, and the method line
says how many.

On the timeline, a cheat death that triggered during the night is a row among its player's own
defensives, with its effect and its recharge as the others have, and « Déclenché » where they say
« Posé ».

> **Amended 2026-12-29**, on the owner's word once the pages were read: every cheat death the player's
> specialisation can take has its row, triggered or not. An absent row did not tell a talent not taken
> from one that never triggered, and the owner looked for one of a Rogue who had taken Elusiveness, the
> other choice of that talent point. An empty row says which over the night too, or that it is not known,
> and comes after the others. A pull played in a specialisation that cannot take it says that.

## 6. What this does not do

- The core's reports get §3 and nothing else.
- The kills of other guilds are not asked for their talents: no comparison is drawn with theirs. (Amended the same
  day by `2026-12-29-lab-builds-design.md` §5.1: they are, for a raider's page. Their cheat deaths are still not.)
- No verdict: a card describes.

## 7. How it is checked

Tests first, then one of our pulls fetched live and loaded, then, on the owner's word, the others, and
the count of each state of §5.4 that occurs over our nights.

## What its plans settled

The plan left with the pull request that built it.

- **A talent can belong to one specialisation.** §5.2 gave each its class alone. Purgatory, Last Resort,
  Cauterize and Defy Fate are in one specialisation's tree, so the file names it: by class alone a card
  would have said « Talent pas pris » to a Frost Death Knight, who cannot take Purgatory.
- **« Pas déclenché avant cette mort »**, where §5.4 said « du pull ». A player brought back can trigger one
  after the death a card tells.
- **A talent that triggered was taken**, whatever the log says of the talents, and a player it gives no talent
  of has the lines of what triggered alone.
- **On the timeline, « Pas déclenché avant la perte »** in a pull that was lost: it stops there, and a wipe
  sets off most cheat deaths after it. A pull whose log gives no talent of a player says so, rather than
  « Talent pas pris ».
- **An answer that lists no player is refused** and never stored, or the pull would be read for ever as one
  whose talents are unknown.
- **The buffs are needed too**: Blood Draw is told by its buff. A pull without them has no cheat death read.
- **The players' details are kept under gzip**: 189 KB for one pull, 22 KB compressed.
- **The pages write « cheat death » with no plural mark**, as the raid does.
- **The states, on real pulls.** On the 30 pulls of one night, 24 of the 120 cards have the block: triggered 8
  times on 7 of them, not taken on 17, all Rogues. « Pas déclenché » never came there, and came on one of two
  deaths fetched from another night to look for it, where that night's 23 other pulls were counted as never
  read. A wipe kills everyone, so each Blood Death Knight had one Purgatory in each of the 30 pulls, in median
  3.0 s before their death; few of those deaths come before the loss.
