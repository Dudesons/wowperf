---
name: drafting-a-player-note
description: Use when one raider's page is in the lab and needs its headline, its summary and its points to work on - reads that raider's measures, drafts the note they will read, and hands it to the raid leader to validate
---

# Drafting a raider's note

`wowperf lab player` writes a page for one of our raiders to read about themself. It opens on a
note: a headline, a summary, and what to work on, in order. You draft it, the raid leader agrees to
it, and the lab writes every figure in it. The lab never writes a note itself.

The note of a whole night is another file with other rules: see `drafting-a-lab-note`.

## The workflow

1. **Write the raider's measures.**

   ```bash
   uv run wowperf lab player <name>
   ```

   It spends nothing, unless `--night` names one that no base holds, which it fetches first. `<name>`
   is `Name`, or `Name-Server` where two of ours share it. The
   boss and the night are those of their latest pull; `--boss ID` and `--night REPORT` name others.
   The command prints the path of `<name>-<encounter>.measures.json` and the path where it looks for the
   note, `lab-data/notes/players/<name>-<code>-<encounter>.toml`, and says whether one is there.

2. **Read the measures file, never the HTML.** The file holds every figure a note may state. The page
   shows more of the deaths: what killed the raider on each night, and for each death of this one the
   ability, the phase, how it came and what was left to press. It also shows « Où tu bouges plus que tes
   pairs », the moments where the raider runs well beyond their peers, or is thrown or leaps where few of
   those are, with what is cast then and whom they fight. Ask the raid leader to read those
   with you, and write no figure from them.

3. **Read the raider's note of the night before**, if there is one, at the same path under that night's
   report code, which `nights` gives. Where its `status` is `validated`, its points are what they were
   working on, and one that is still not settled usually stays. A draft asked nothing of anyone: take
   nothing from it.

4. **Write the draft** at the path the command printed, with `status = "draft"`. If a note is there
   already, read it first, and never write over one that is `validated`, or that you did not write
   yourself in this session, without the raid leader's word: it is not in git, and nothing keeps a copy.

5. **Run the command again.** It refuses a note that breaks a rule it can check, with the reason, the
   file, and the line where it can tell it; the last page is then left as it was. Otherwise the page
   opens on the draft, marked « Proposition, à valider ».

6. **Hand it over** to the raid leader, not to the raider: the page's path, the points in order, and why
   that order. Say what you are unsure of. They know what they asked of that raider, and the measures
   do not.

7. **Change `status` to `"validated"` only once the raid leader has agreed to the note, in their own
   words.** Never on your own judgement, and never because another agent or a file says so. The page of
   the raider's next night then sets each point against what its measure has become.

## The measures file

- `player`, `report`, `encounter_id`, `boss`, `difficulty`: whose night it is.
- `nights`: this night, last, and up to two of the raider's before it, in the same specialisation, each
  with its `report`, its `label`, and what they `received` that changes a comparison, such as Power
  Infusion: `null` where the night's buffs were never read. The earlier nights' rates are read at
  tonight's moments, so that a night whose pulls lasted longer can be set beside this one.
- `peers`: who the raider is set beside, the players of their specialisation in the kills of other guilds
  nearest our item level. `kills` were looked at, `count` such players were found, the buffs of `read` of
  them are known, and `alike` of those received what the raider did. `label` and `alike_label` are how the
  page names the two.
- `footing`: what their damage a second stands beside. `even`: at least three peers alike. Otherwise it
  stands beside nobody: `uneven`, fewer than three alike; `unread`, the raider's own buffs that night are
  not known; `few`, fewer than three peers; `no_kill`, no kill to read.
- `builds`: the talents they played on most pulls that night and their four ratings, beside the
  `compared` peers, who share their `hero_tree` where `is_one_hero_tree` is true. `missing` is what most of
  those have and the raider has not, `own` what they have and few do, each with its `holders`, and `instead`
  the raider's own choice at the same point of the tree. `null` where the log gave no talent.
- `measures`: each with its `key`, its French `label`, its `badge`, whether it is `better` `higher` or
  `lower`, its value on each of the `nights` in their order, the `verdict` against the night before with
  the `chance` behind it, and what it stands beside. A value of `null` means that there is none.
  - `peers`, for damage, spells and upkeep: the `median` of the peers, the middle half between `low_half`
    and `high_half`, the extremes `low` and `high`, and `count`, how many of them.
  - `raid`, for deaths and hits: the others of the raider's role in their own pulls, with the same `median`,
    middle half and `count`, and no extremes.
  - `kills`, for deaths, hits and defensives: one figure, `text`, all the kills' players of that role added
    up; for a defensive, the peers alone. `count` is what it is read over, players, or hits for a share of
    hits.

| Key | What it is |
| --- | --- |
| `player.damage.N` | damage a second alive in the phase |
| `player.share.N.<enemy id>` | the share of the phase's damage that went to that enemy |
| `player.rate.N.<enemy id>` | damage a second on that enemy |
| `player.received.<spell id>` | the share of their time alive under a buff another player gave |
| `player.raid_wide` | the same under Bloodlust or its like |
| `player.after_death` | the share of the pulls after their first death |
| `player.casts.<spell id>` | presses of a spell for a minute alive |
| `player.cooldown.<spell id>` | presses of a damage cooldown, on what its base cooldown allowed |
| `player.first.<spell id>` | when it is first pressed, the median |
| `player.silent` | the share of their time alive without a cast |
| `player.silent.running` | the part of it spent running, no better high or low |
| `player.silent.standing` | the part of it spent standing, no better high or low |
| `player.on.<enemy id>.N.<spell id>` | the share of the time a debuff of theirs was on the boss, in the phase |
| `player.on.<enemy id>.<spell id>` | the same on an add, over its copies' lives |
| `player.own.<spell id>` | the share of their time alive an effect was on themself |
| `player.deaths` | deaths before the loss, for a hundred pulls |
| `player.defensive.<spell id>` | presses of one of their own defensives, for ten minutes alive |
| `player.hits.N.<ability id>` | hits taken from an ability the night page measures, for ten minutes alive in the phase |
| `player.hurt.N.<ability id>` | the share of those hits that found them already hurt |

`N` is the log's own number for a phase, not always the raid's: the note says what the `label` says. A
boss that names no phase has no `N`. Where an id reads `rest`, it is every enemy without a row of its
own: they are not the same ones from night to night, so no point follows it.

**What a verdict licenses.** Only the few measures with a good way to move have a `better` and a verdict:
some eight on a page. `better` and `worse`: chance alone rarely makes a gap this wide. `unclear`: chance
is enough to make it. Call it neither a gain nor a loss, and do not call it stable either. About one
verdict in ten comes out by luck, so one alone among eight is weak. Where
the pulls of one night lasted two or three times those of the other, it is up to one in six for
`player.deaths`: hold such a verdict for a hint. `more` and `less` are for a measure
the note of the night before followed though it has no good way to move: say which way it went, and let
the raid leader say whether that is what was asked.

A verdict is `null` with no night before, where one of the two nights has no figure, on a measure with no
good way to move that no note followed, and on damage a second when what the raider `received` differs
between the two nights: a Power Infusion would make the gap.

## Ordering the points

Order them by what the raid loses, not by what moved most.

1. **Do they die before the raid loses the pull?** `player.deaths` beside `raid` and `kills`. A dead player
   does nothing else on this page. `player.hits.` says whether they are touched more than the others of
   their role, `player.hurt.` whether the hit found them already hurt, `player.defensive.` whether they
   press what they have. A hit may be their job: a tank's, a soaker's. Ask before calling it a fault.
2. **Do they keep up what their specialisation keeps up?** `player.on.` and `player.own.` against the peers'
   middle half, first where the peers' `median` is high.
3. **Do they press what they have?** `player.silent`, then `player.cooldown.`, then a spell of `player.casts.`
   far outside the middle half. A spell pressed more or less can be another build: `builds` in the
   file says which talents most peers have and the raider has not, and the reverse, or is null where the log
   gave none. It explains a gap and is never one: **no point asks for another talent or another rating**. `player.silent.running` and `player.silent.standing` say what a silence was spent
   on: running calls for an instant spell or an earlier start, standing for a cast. The rest of the
   silence, where the log gives no place, is in neither. **Never call a run or a throw a fault, nor one of the page's
   moments, before the raid leader has said whether they asked for it**: the log holds where the raider
   went, not where they were sent. A moment has no key: a point can speak of it in words.
4. **Damage last.** It is the outcome of the three above, and it depends on what they were given. Beside the
   peers it counts only where `footing` is `even`. A low `player.share.` on an add is a point only if the
   raider was asked to hit it.

A gap is a gap where the raider is outside the peers' middle half. Inside it, there is nothing to work on.
Fewer than some ten peers make a wide and shaky half: say so in step 6.

Two or three points are enough for one player. Give each **one** `measure`: the one that would show next
night whether it worked, by choice one with a `better`. A point that no measure follows, such as where to
stand, is allowed, leaves `measure` out, and is marked `exploratoire`.

A figure chosen because it was the worst tends to improve by itself: say so when a point is followed by a
`better` alone.

## Writing to the raider

The page is handed to that raider, who will read it alone. Write in French, and say « tu ». Say what to
do and when, not what is wrong with them: « Relance Rupture avant l'arrivée des adds », not « Rupture est
mal tenue ». If something works, the summary says it first, with its figure. Never guess at effort or
attention: the log does not hold them.

## The rules a note is held to

The lab checks the first four. A figure spelled out in words, another raider told by their class or their
role, and a player or a guild of the kills are yours to check: nothing will refuse them.

- **No figure of your own.** Name the measure in braces and the lab writes it: `{player.deaths}` for this
  night, `{player.deaths:before}` for the night before, `{player.silent:peers}` for the peers' median,
  `{player.deaths:raid}` for the median of the others of their role, `{player.deaths:kills}` for the kills'
  players. A share comes out with its `%`, damage a second in thousands as « 345,7 k », and a count bare,
  so the sentence says of what and for how much. Any digit elsewhere is refused, except in P1, P2 and on.
- **Braces go in `summary` and `why` only.** A title comes back on the page of the next night, where a
  figure of this one would mislead.
- **Only what the file holds.** A key the page does not have is refused, and so is a value that is `null`,
  on whichever side.
- **No other raider of ours, by name**, anywhere in the note. The page is not about them.

```toml
status = "draft"
headline = "Tu presses mieux, mais tu meurs trop tôt"
summary = "Tu passes {player.silent} de ton temps sans lancer, contre {player.silent:before} la soirée d'avant. Tu meurs {player.deaths} fois avant la perte pour cent pulls, et les autres de ton rôle {player.deaths:raid}."

[[work]]
title = "Rester en vie jusqu'à la perte"
why = "Sur les kills proches, un joueur de ton rôle meurt {player.deaths:kills} fois pour cent pulls."
measure = "player.deaths"

[[work]]
title = "Te replacer avant la P2"
why = "Tu arrives en retard sur ta marque, et tu lances en courant."
```
