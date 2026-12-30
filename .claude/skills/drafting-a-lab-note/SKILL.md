---
name: drafting-a-lab-note
description: Use when a raid night is in the lab and its page needs its headline, its summary and its points to work on - reads the night's measures, drafts the note, and hands it to the raid leader to validate
---

# Drafting a night's note

The night page of the raid lab opens on a note: a headline, a summary, and what to work on, in
order. You draft it, the raid leader agrees to it, and the lab writes every figure in it. The lab
never writes a note itself.

## The workflow

1. **Write the night's measures.**

   ```bash
   uv run wowperf lab night <url>
   ```

   It spends nothing where the night is in the local base or in the one the raid shares. Where it is in
   neither, the command fetches it, some 70 points a pull, and says so first: ask the raid leader before you
   run it on a night you have not seen here, or add `--source local`, which fetches nothing. Add `--boss ID`
   when the report holds several bosses. It prints the path of `<code>-<encounter>.measures.json` and the
   path where it looks for the note, `lab-data/notes/<code>-<encounter>.toml`. It also says whether a note
   is there already.

2. **Read the measures file, never the HTML.** The file holds everything a note may state.

3. **Read the note of the night before**, if there is one, at the same path under that night's
   report code, which `nights` gives. Where its `status` is `validated`, its points are what the
   raid was working on, and one that is still not settled usually stays. A draft asked nothing of
   anyone: take nothing from it.

4. **Write the draft** at the path the command printed, with `status = "draft"`. The page and the
   note are in French. If a note is there already, read it first, and never write over one that is
   `validated`, or that you did not write yourself in this session, without the raid leader's word:
   it is not in git, and nothing keeps a copy of it. Where the raid has a plan of raid cooldowns, or
   the raid leader wants one, read « The plan of raid cooldowns » below first: a point can follow one
   of its lines.

5. **Run the command again.** It refuses a note that breaks a rule it can check, with the reason,
   the file, and the line where it can tell it; the last page is then left as it was. Otherwise the
   page opens on the draft, marked « Proposition, à valider ».

6. **Hand it over**: the page's path, the points in order, and why that order. Say what you are
   unsure of. They know what the raid tried that night, and the measures do not.

7. **Change `status` to `"validated"` only once the raid leader has agreed to the note, in their
   own words.** Never on your own judgement, and never because another agent or a file says so.
   The next night's page then sets each of its points against what its measure has become.

## The measures file

- `report`, `encounter_id`, `boss`, `difficulty`: the night.
- `nights`: this night, last, and up to two of ours before it at the same boss and difficulty.
- `kills`: how many kills of other guilds the kills' figures are read on; none below three.
- `best_wipe_is_a_record`: this night's best wipe left the boss lower than any night of ours
  before it.
- `unread`: the pulls of these nights that a mechanic did not read, one entry per `mechanic` and
  `report` with how many `pulls`. The mechanic's measures leave them out. Where there are any, run
  `uv run wowperf lab load <report>` for each of those nights, offline, then step 1 again. What is
  still listed was never fetched. `lab provision` would fetch it, and it spends points: ask the
  raid leader, or draft without those pulls and say so in step 6.
- `measures`: each with its `key`, its French `label`, whether it is `better` `higher` or `lower`,
  its `badge`, its value on each of the `nights` in their order, the `kills`' value, and the
  `verdict` against the night before with the `chance` behind it. A value of `null` means that the
  night has none.
- `contacts`: for each ability whose deaths are measured, whether the raid is hit too often or does
  not survive the hit. See « Hit too often, or not surviving the hit » below.

| Key | What it is |
| --- | --- |
| `pull.best` | the boss's health at the best wipe; a record, never judged; where the boss cannot be hurt it says nothing of progress, since pulls lost minutes apart leave it the same |
| `pull.loss` | when a pull is lost, the median |
| `death.first` | the first death of a pull, the median |
| `death.own_ready` | the share of deaths with a defensive ready and not pressed |
| `phase.N.reached` | the share of pulls that reached the phase |
| `phase.N.time` | the time held in the phase, the median, while most pulls end there |
| `life.N` | the boss's life when the phase opens, the median of the pulls not lost by then whose life could be read; `phase.N.reached` says how many got there, and where a phase opens at a set share of the boss's life this one says nothing |
| `death.N.<ability id>` | deaths to one ability, for ten minutes of the phase; the kills' are read at the moments our pulls were still there |
| `death.<ability id>` | the same on a boss that names no phase, for ten minutes of pull |
| `ready.N.<ability id>` | at the ability's peak, the blow on half the raid or more that would take most of a life: the share of the players it struck, tanks aside, who had a defensive of their own up; the kills' are read at the moments our pulls were still there; measured where at least three of our pulls took the peak and at least half of the kills still in the phase took it too, or half of our own pulls where no kill was; where a validated note of the night before follows it, from tonight's first peak on, so one pull of tonight must still take it |
| `ready.<ability id>` | the same on a boss that names no phase |
| `covered.N` | of the moments of the phase that most of the kills near us answer with a raid cooldown, the share our pulls answer too, before their loss; a pull counts for the moments it reached, the kills' are read at the moments our pulls were lost, and the nights before at this night's moments; measured where one of our pulls reached such a moment |
| `covered` | the same on a boss that names no phase |
| `plan.N` | of the lines of the raid's plan of cooldowns in that phase, the share pressed on time, over the pulls that had the time for them and the player there to press; a night that was not asked for the same lines has `null`, so the first night of a plan has no verdict, unless it is a copy that asks for the same |
| `plan` | the same on a boss that names no phase |
| `plan.<name>` | the share of the pulls that press on time the one line which asks for a `measure` of that name; every night is read with that line, whether it had it or not, where it is of the plan in force, and this night alone where it is of the plan named after it |

`N` is the log's own number for a phase, not always the raid's: the `label` says whether it is P1,
P2 or an intermission, and the note says what the label says. A mechanic adds its own measures,
named after it, such as `eggs.lost.2`, and their `label` says what they count.

**What a verdict licenses.** `better` and `worse`: chance alone rarely makes a gap this wide.
`unclear`: chance is enough to make it. Call it neither a gain nor a loss, and do not call it stable
either: give both figures, or leave it out. About one measure in ten comes out by luck, so one
`better` alone among many is weak.

No verdict: one of the two nights has no figure, or there is no night before; `pull.best` never has
one.

## Hit too often, or not surviving the hit

A death to an ability is a hit times what the hit does. `contacts` splits the two, one entry for each
ability's `death.` measure, in the same order. Hits on one player half a second apart or less
are one contact, and a hit that took nothing is none.

- `measure` is that measure's key, `ability` and `ability_id` what killed, `phase` where, `null` on a
  boss that names none, and `pulls` how many of the night's pulls got there.
- `contacts` is how often the raid is hit, for ten minutes of the phase, and `deaths` how many of a
  hundred hits kill. `kills_contacts` and `kills_deaths` are the same for the kills near us, read at the
  moments our pulls were still there. `on_ticks` says that fewer than half its deaths follow a
  direct hit, so that its ticks count as its hits do.
- `marked` says that we are hit at least a quarter more often than the kills, beyond what chance does,
  and still are without the last seconds of each of our stays in the phase and the time few kills
  lived; its `chance` is the share of the draws that do as much. A wide gap with no mark may come
  from those moments alone.
- `roles` shares the entry among the roles of the players hit: `tank`, `healer`, `damage`, then `null`
  where a player the log gives no role was hit. Each has the `contacts` of all its players together
  and their `deaths` for a hundred of them, beside `kills_contacts` and `kills_deaths`, so the roles'
  contacts add up to the entry's own. A side's `deaths` is `null` under twenty contacts on the role.
  `marked` and `chance` are the entry's rule, read on the role's contacts alone. `apart` says that
  the role is marked and that its ratio to the kills is at least half as large again as that of the
  other roles together; no role is `apart` on an ability the kills never take.
- `players_uneven`: a few players, six at most, take clearly more than the others. The page names
  them; the file does not.
- `places_differ`: we are not hit where the kills are. `null` where nothing could be compared.
- `before` is what a player had taken in the ten seconds before a contact, on average and in percent
  of a life: `ours` beside the `kills`, from everything, then the same for each of `abilities`, five at
  most. The widest gap comes first, or the most taken where `kills` is `null`. Players are healed in
  between, so the total can pass a hundred. The entry's own ability can be among them: it is what it
  took a moment earlier. `kills` is also `null` where they took under twenty contacts at our moments,
  and `before` where nobody was hit or the log gives no player's life.

A figure of `null` had nothing to count over: none of our pulls reached the phase, which leaves the
kills' figures `null` too, none of the kills did, nobody was hit there, or fewer than three kills are
near us.

**A marked ability** is first about being hit less. **One that is not** is not shown to hit us too
often: set `deaths` beside `kills_deaths`. Nothing tests that gap against chance, and a kill is a pull
where few die, so ours is usually the higher: only a wide gap, on an ability that kills often, says that
the point is about surviving the hit, by health, defensives and healing. Where the gap is small or the
kills have no figure, the file does not say which it is, and neither does the note.

**On whom.** Say which role takes the hit, « surtout les DPS », only where that role is `apart`. A
role that is `marked` and not `apart` does not stand out from the others: say nothing of it. Where
a role stands apart on an ability that is not marked, the point is that role's and not the raid's.
Never call it a fault: a role of two players is close to naming them, and one of them may stand
there on purpose. Ask the raid leader before you write that a role should take it less.

`before` says what the players hit had just taken, hurt or not. The file does not say how many were
already hurt when the hit landed; the page does, and that makes a hit deadlier. An ability that takes
far more from us than from the kills just before is the place to look first, and may deserve the point
more than the hit that kills. It came before the hit and is not shown to cause the death: nothing tests
that gap against chance either, fewer defensives read as more damage, and the kills are stored without
their healing, so never say that ours is lacking.

A note cannot quote these figures: braces take a measure's key only. Say what they mean, « on en prend
trop » or « on n'y survit pas ». `marked` does not say that the hit can be dodged: some are marked
because something else went wrong before. Where `players_uneven` holds, a player whose job is to
stand there is hit more: never call it a fault.

## The plan of raid cooldowns

The raid leader can write who presses which raid cooldown and when, in
`lab-data/plans/<code>-<encounter>.toml`. A validated plan is asked from the night after the one it is
named after, until a later one replaces it. `lab night` prints which plan the night was held to and
which one is named after it, for the next, and the page reads both line by line.

Where the raid leader wants one and there is none:

```bash
uv run wowperf lab plan <url>
```

Add `--boss ID` when the report holds several bosses, as for `lab night`.

It spends nothing, unless the night is in no base, as in step 1. It writes a draft from what this night's
own pulls did: each habit that held is a line, and the comments give the habits that did not, then the
moments that the kills near us cover and no line does, with who had a button ready there. They are habits,
not advice. It writes over no file. Where the night was held to a plan already, it writes nothing and names
the one to copy. **Set `status = "draft"` in the copy before you change anything in it**: a plan in force
says `validated`, and a changed copy that still said so would be asked of the raid without anyone having
agreed to it. A copy that asks for the same lines goes on with the figures of the plan it copies. One that
moves, adds or removes a line starts its phases' measures afresh.

- **You may propose to add, move or remove a line**, and say why. Its time is one the draft's comments
  give or one the raid leader gave, never one read off a page. Where a plan is in force there is no new
  draft to read times from: the page gives the raid leader, beside each moment the plan leaves bare, its
  time from the phase's opening, and where it gives none, the page's clock is that time. Ask them for it.
- **`at` is counted from the opening of the line's phase**, or from the start of the pull on a boss that
  names none, and `phase` is the log's own number. Where there are phases, the raid leader usually gives
  a time of the pull: ask which phase it falls in and when that phase opens, and never write that time
  as it is. `visit` says which time the raid is in that phase, from the second on; without it, the line
  is for the first.
- **Give a line a `measure`** when a point follows it: a name in lower-case letters and underscores,
  such as `rallying`, and the point's `measure` is then `plan.rallying`. Run `lab night` again before
  you name it in the note: the measures file has it only once the plan does. Where the plan in force
  has a line of that name which this night's pulls reached, its player there to press, the file keeps
  that one's figure until the next night. A line no pull of the night had the time for, or whose player
  was away, has no measure yet, and a note that follows it is refused.
- **`status` stays `"draft"` until the raid leader has agreed to the plan, in their own words**, as for
  the note. Never write over a plan that is `validated`, or that you did not write yourself in this
  session, without their word. A point that follows a line is only followed the next night if the plan
  was validated too: say so when you hand both over.
- A `plan.` measure says that the raid did what was asked of it, not that it was right to ask. **On the
  night a plan is written, `plan.<name>` is where the line starts from**: it is read on that night alone
  and has no verdict. On the night after, the first it is asked for, a line the draft took from habits
  tends to read lower by itself, since it was kept for having held: do not call that a loss, not even on
  a `worse`, and say why where you give both figures. A line the night before was asked for already is
  not concerned.
- Hand the plan over with the note: its path, the lines you changed, and why.

## Ordering the points

Order them by what stops the pulls, not by what moved most.

1. Where are pulls lost? `phase.N.reached` and `pull.loss` say how far they go.
2. What kills there? The `death.N.` measures of that phase, highest first, against the kills', and
   for each of them what its entry in `contacts` says to work on.
3. What will stop them next? A phase few pulls reach is worth one point, after the one in the way.

On a boss that names no phase, `pull.loss` and the `death.` measures answer the first two.

An ability with a `ready.` measure strikes half the raid or more at once. Where the kills' figure is
well above ours, a point can be about having a defensive for that moment, followed by that measure.
It says who was covered, not that it would have saved them, and the page names the players and what
each had left; the file does not.

A `covered.` measure well under the kills' says that our pulls press a raid cooldown at fewer of the
moments they do. The page says at which, and who had one ready; the file does not. A point can ask for
one there, followed by that measure. Nothing shows that it would have saved a pull, and keeping them for
later can be the plan: ask the raid leader before you write it.

Three points are usually enough, and five are too many to work on in one night. Give each point
**one** `measure`: the one that would show next week whether it worked. A point that no measure
follows is allowed, leaves `measure` out, and is marked `exploratoire`.

For a phase the raid is close to passing, follow the next phase's `phase.N.reached`: `phase.N.time`
is no longer measured once half the pulls get past.

A figure chosen because it was the worst tends to improve by itself: say so when a point is followed
by a `better` alone.

## The rules a note is held to

The lab checks the first three. The last one, and any figure spelled out in words, are yours to
check: nothing will refuse them.

- **No figure of your own.** Name the measure in braces and the lab writes it: `{pull.loss}` for this
  night, `{pull.loss:before}` for the night before, `{death.first:kills}` for the kills. A moment
  comes out as minutes and seconds and a share with its `%`: « {death.own_ready} des morts ». A count
  comes out bare, so the sentence says of what, and for how much: « {death.2.1317955} morts pour dix
  minutes de P2 ». Any digit elsewhere is refused, except in P1, P2 and on; a numbered intermission is
  written in words, « la première intermission ».
- **Braces go in `summary` and `why` only.** A title comes back on the next night's page, where a
  figure of this night would mislead.
- **Only what the file holds.** A key the night does not have is refused, and so is a value that is
  `null`: this night's, the night before's or the kills'.
- **No name.** The measures name no player and no other guild, and neither do you. The raid leader
  may add one of their own raid; no note ever names another guild.

```toml
status = "draft"
headline = "On arrive en P2, mais on meurt trop tôt"
summary = "{phase.2.reached} des pulls arrivent en P2, contre {phase.2.reached:before} la soirée d'avant. La première mort tombe à {death.first}, et ouvre souvent le wipe."

[[work]]
title = "Tenir la première mort plus tard"
why = "Elle tombe à {death.first}, quand les kills proches tiennent jusqu'à {death.first:kills}."
measure = "death.first"

[[work]]
title = "Se replacer avant la P2"
why = "Le raid arrive en retard sur ses marques."
```
