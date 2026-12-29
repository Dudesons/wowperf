# The strategy against our pulls: design

Lot 4 of `2026-12-29-lab-strat-queries-design.md`, whose section 6 was a sketch. Written on 2026-12-29 for the
repository owner to approve, who did the same day. It was to wait for our first pulls of Kith'ix. Nothing but the last
check needs them: Ula'tek has a strategy, its rooms measured in yards, and 199 pulls of ours in the base.

Every figure below was read that day on the lab's own base, offline, by scripts thrown away since. None is a tested
measure.

## 1. The question

After a night, an officer asks of each soak and of each reminder: was it done, by whom, and who was missing? The
strategy is written in `raid-strats`, the pulls are in the lab, and nothing sets one beside the other.

The answer is for the officers alone. `raid-strats`' site is public, so nothing of it goes back there.

## 2. What the log can say, measured on Ula'tek

**A soak's blow does not name who soaked.** Spectral Coils strikes the whole raid, 18 players a cast, all with the
same blow. Who stood in the circle can only be read from places.

**Its size says how many did.** Over 606 blows before reduction it takes nine values, evenly spaced: the lightest, and
up to eight more of a twelfth of it each. The strategy says the blow gets lighter up to 8 players, so the nine values
read as 8 soakers down to none. That gives places something to be checked against:

| Radius | Players counted as the blow says | Within one | Mean error |
| --- | --- | --- | --- |
| 8 yd | 58 % | 83 % | -0.49 |
| **9.4 yd, the strategy's own** | **75 %** | **92 %** | **-0.02** |
| 11 yd | 75 % | 93 % | +0.18 |

So a count by place is right on average and off by one now and then: a player near the edge is not to be called
missing.

**A bubble says itself who was out of it.** Fester Burst strikes those outside alone: none of the 2,553 players within
11 yd of the Wretch, 4 % between 11 and 12, all beyond 13. The strategy says 12.

**The moment is the cast's, not the strategy's.** The four soaks land within 0.75 s of their hour, but for one of the
last 3.3 s off. On our three latest nights the bubble of 1:11 has no cast within 5 s of its hour on 61 pulls, and that
of 2:20 on none of the 39 that lived past it: the Wretch, enraged, does not keep the strategy's clock. A moment with no cast is
its own answer, never an absence.

**The side drawn at random is read from the caster.** The circle that held the most players was on the tail's side 381
times of 390, so the side nearest the caster is the one kept, and the fullest where the log does not place it.

**Today's strategy says nothing of yesterday's pulls.** Set against our three latest nights, the groups of 29 December
find 484 of 891 expected players in the first soak and 213 of 648 in the second. It was written after those
nights and never tried, so the gap says at least as much of the change of plan as of the play. Section 4 follows from
it.

**Neither boss's reminders count from the log's phases**, where the sketch said that Kith'ix's do. On Ula'tek every
reminder says `ph:1`, seven minutes in. On Kith'ix `ph:2` starts 8 s before the log's phase: Negation is asked for at 0:20 and ends 12 s into it, on 50 kills. The strategy counts from Stygian Howl, which the log
has no cast of. A reminder needs a zero both sides can find, and the end of a spell's first cast is one: `raid-strats`
already dates its maps by a first cast (`debut` in `releve.toml`). On Kith'ix it is Eightfold Eclipse, cast once a pull,
whose end is the opening of the log's phase on all 52 kills.

## 3. The file `raid-strats` writes

One per boss and day of the strategy, `strats/<encounter>-<date>.json` beside the lab's database, which git ignores: it
names our players. Never in `dist/`, never committed.

```json
{
  "format": 1, "encounter": 3492, "difficulty": 5, "written": "2026-12-29",
  "moments": [
    {"name": "Soak de la queue", "kind": "gather", "spell": 1299010, "at_s": 40.4, "from": "pull",
     "radius_yd": 9.4, "around_caster": false,
     "sides": [
       {"name": "Queue à droite", "at_yd": [24.0, 1542.4], "outside": [],
        "expected": [["Emberkin"], ["Stonewake", "Bríala"]]},
       {"name": "Queue à gauche", "at_yd": [-24.0, 1563.4], "outside": [], "expected": [["Emberkin"]]}]}
  ],
  "reminders": [
    {"player": ["Emberkin"], "spell": 108280, "at_s": 49, "from": "pull", "text": "HEALING TIDE"},
    {"player": ["Stonewake"], "spell": 740, "at_s": 12, "from": {"spell": 1301479}, "text": "TRANQUILITY"}
  ]
}
```

- **A player is the list of their characters**, since one may play a second one.
- **`from`** is `"pull"`, or a spell of the enemies: the zero is then the end of its first cast. The export turns its
  own hours into these, so that the 0:20 of Kith'ix's `ph:2` is written 12.
- **`kind`** is `gather`, a circle to be in, or `avoid`, one that those in `outside` leave. `cone`, `[direction,
  opening]` in degrees, narrows it on one side of the moment, since a blow drawn left or right points elsewhere on each:
  0 points to +x of the log, counter-clockwise, from the centre of the circle. `around_caster` puts the circle where the caster stood, as the bubble is.
- **`sides`** are places drawn at random for one hour. The same mechanic at two hours, as Kith'ix's two cycles, is two
  moments.
- **`at_yd` and `radius_yd` may be null** where the room was never measured. The moment is then listed, and not judged,
  unless its blow says by itself who was in it.
- **A moment may have no `spell`**, where nobody knows whose cast it is. It is listed, and not judged.
- **`spell` may be missing from a reminder**, for an instruction such as « SORS DERRIÈRE LA LUNE ». It is counted as not
  read, never judged. So is one whose `player` is an empty list: it is to a role or a group.

The lab refuses a file it cannot read whole, naming each fault, as it does a plan's.

## 4. Which strategy a night was held to

The latest written on the night's day or before it. A night before the first file has none, and the command says so.
`--strat FILE` names one all the same, to rehearse on a past night, and the page then says at its top that the strategy
was written after the pulls. No verdict is drawn between two nights held to different files.

## 5. What the lab answers

`lab strat <url> [--boss ID] [--strat FILE]` writes `<code>-<encounter>.strat.html` under `out/lab/`, in French. It is a
page of its own rather than a fourth view of the night page: it names who was missing, it goes to fewer people, and the night
page already weighs up to 21 MB.

**For each moment**, pull by pull up to the loss: when it landed, how many were in, and for each expected player one of

| State | When |
| --- | --- |
| dedans | inside the radius, or not struck where the blow spares those inside |
| au bord | within a yard of the edge, either side: neither in nor missing. The width is settled at the build, on the 606 blows |
| ailleurs | farther, with how far |
| mort | dead at that moment |
| place inconnue | no reading within 2.5 s, as `player_places_at` has it |
| absent | not in the pull |

and those who were in and not expected. Over the night: how many of the pulls that came to it had it full, and who was
elsewhere most often. « Ailleurs » says where a player was and never why: they may have carried an egg, or taken a
place on a call.

**For each reminder with a spell**, what became of it, by the rules « Cooldowns de raid » follows for a plan's line:
within 5 s is on time, within 30 s early or late, otherwise dead, ready or recharging. It covers the raid's cooldowns,
the externals and the players' own, those of `listed_cooldowns`, and the buttons of "What its plans settled", 8. A spell
outside those lists is named as not read, and so is a reminder to a role.

**How full a soak was, from its blow**, is measured where places are derived. It needs three figures of one boss, the
blow's id, how many share it and the step, so they go in the boss's file, `[gathers]` in `ulatek.toml`. Where it and the
places differ the page shows both. A boss without that table shows the places alone.

Nothing is stored: a page is written from rows the base already holds, so no schema changes and no pull is read again.

## 6. The reminders in place of a second plan

Where a strategy is in force, its reminders for raid cooldowns are the plan « Cooldowns de raid » is held to, and a file
of `plans/` for the same night is refused rather than chosen between. Elsewhere `plans/` and `lab plan` stay as they are.
Two sources for one cooldown would end by disagreeing, and the raid already follows the note. `plan.<phase>` keeps its
name; a line's phase is then the log's, at the moment its zero gives.

## 7. What it costs

No points, for the pulls held or for any night to come: places, casts, blows and presses are fetched with every pull.

## 8. How it is checked

- Tests on the shared fixture: each state of section 5, the side, the missing cast, each zero, each refusal.
- The count by place against the blow, on the 606 soaks, printed again by the build's own code.
- **A rehearsal on our nights of 21 and 23 December**, with how often each state occurs. It cannot say whether the raid
  played the strategy, which came later.
- Our first Kith'ix night, for what only it can show: whether the officers' questions are these.

## 9. Left to `raid-strats`

1. An export that writes section 3's file. It has the hours, circles, players and characters. The spell of each circle is
   in `pulls/releve.toml`, for a boss that has one.
2. The spell of each reminder that asks for a button. It may be `spellid` in the note, which could change what NSRT
   shows in game and has to be tried there first, or a table of the export's own: the lab reads the file alone.
3. For Kith'ix: `salles`, measured on the kills the lab holds, and the spells of its circles.

## 10. For the owner to decide

1. **A page of its own**, rather than a view of the night page. Recommended, for section 5's reasons.
2. **The soak's fullness from its blow**, a table in the boss's file. Recommended: it is the one measured figure here,
   and it says when the places are wrong.
3. **The reminders replace the plan** where a strategy is in force. Recommended.
4. **One pull request**, the page first and the plan's change after it in the same one. Recommended.

## What its plans settled

Built whole in one pull request, from a plan of eight tasks.

1. **The edge is one yard wide.** Over the 606 soaks, the blow and the places count a different number of players on
   24.6 % of them with no edge, 16.2 % at one yard, 10.2 % at two. Nothing in the curve stops it anywhere, so the yard
   stays: at two, 1.2 players a soak at the edge become many more, and the page would say little of anybody.
2. **A player who was not in the pull is held against nobody**, where section 5 counted them as missing. The strategy
   names more characters than twenty seats hold, so a soak was full on 10 of 275 readings before, and is on 46 of 140
   since. Their replacement reads « en plus »: the lab does not know who replaces whom.
3. **A blow that spares those inside is believed before the places**, and it alone judges a circle nobody measured. The
   boss's file names both kinds of blow under `[gathers]`: the soaks, shared, and the shelters, which spare those inside.
4. **The page groups those who never move.** A row per player and side was mostly zeros: those always in place, and those
   in none of the pulls, are named on one line each.
5. **A reminder becomes a line of the plan.** Its phase is the last to have opened by its hour on the median pull, and
   names the line and its measure. One counted from the pull is asked at that hour on every pull, whenever the phase
   opened there, since that is when the note shows it. One counted from a spell follows its phase's opening, from the
   median hour of that spell: right where the spell opens the phase, as on Kith'ix, and a few seconds off elsewhere.
6. **A strategy whose reminders ask for the same raid cooldowns as the one before is the same plan**, as a copy of a
   plan's file is, so a change of a soak's place does not end the comparison between two nights.
7. **`lab plan` refuses a night held to a strategy** that asks for a raid cooldown: the reminders are to be changed in
   `raid-strats`. A strategy that asks for none leaves the plans as they are, and the command says so.
8. **A reminder may ask for a button that is no cooldown of any list**: a taunt, a grip, Blessing of Freedom. Those are
   in `data/lab/strat_buttons.toml`, which `lab strat` alone reads, so that no death card or finding comes to judge them.
   The damage cooldowns of the core's list count too. A **health potion** is one button for every player: the export
   writes the id of one, and whichever is drunk answers. The game gives it back between two pulls: of the 595 times one
   of our players drank again in a later pull of the night, 133 came within its five minutes, and none of the 68 times a
   player, ours or another guild's, drank twice in one pull did. So « prêt » holds for it as for a cooldown.

**Rehearsed on 21 and 23 December 2026** with the strategy of the 29th, which the raid did not have. Every state of
section 5 occurred: over both nights 2,381 readings inside, 145 at the edge, 749 elsewhere, 11 dead, 12 unknown, 317
absent. With the file `raid-strats` exports, on the 23rd: 46 circles held of 140, 146 reminders on time of 317; 102
reminders ask for no button. Another 19 asked for one the page did not read then, such as Zephyr or Blessing of Freedom:
with point 8's buttons every reminder that names one is read, and 230 are on time of 481. Only nights played after the
strategy can say whether these are the officers' questions.
