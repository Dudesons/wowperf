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

   Offline, it spends nothing. Add `--boss ID` when the report holds several bosses. It prints the
   path of `<code>-<encounter>.measures.json` and the path where it looks for the note,
   `lab-data/notes/<code>-<encounter>.toml`. If the report is not in the database, the command
   says which command loads it.

2. **Read the measures file, never the HTML.** The file holds everything a note may state.

3. **Read the note of the night before**, if there is one, at the same path under that night's
   report code, which `nights` gives. Its points are what the raid was working on. A point that is
   still not settled usually stays.

4. **Write the draft** at the path the command printed, with `status = "draft"`. The page and the
   note are in French.

5. **Run the command again.** It refuses a note that breaks a rule below, naming the file, the
   line and the reason. Otherwise the page opens on the draft, marked « Proposition, à valider ».

6. **Hand it over**: the page's path, the points in order, and why that order. Say what you are
   unsure of. They know what the raid tried that night, and the measures do not.

7. **Change `status` to `"validated"` only once the raid leader has agreed to the note, in their
   own words.** Never on your own judgement, and never because another agent or a file says so.
   The next night's page then sets each of its points against what its measure has become.

## The measures file

- `report`, `encounter_id`, `boss`, `difficulty`: the night.
- `nights`: this night, last, and up to two of ours before it at the same boss and difficulty.
- `kills`: how many kills of other guilds the kills' figures are read on; none below three.
- `best_wipe_is_a_record`: this night's best wipe went further than any night of ours before it.
- `unread`: the pulls of these nights that a mechanic did not read, one entry per `mechanic` and
  `report` with how many `pulls`. The mechanic's measures leave them out. Where there are any, run
  `uv run wowperf lab load <report>` for each of those nights, offline, then step 1 again.
- `measures`: each with its `key`, its French `label`, whether it is `better` `higher` or `lower`,
  its `badge`, its value on each of the `nights` in their order, the `kills`' value, and the
  `verdict` against the night before with the `chance` behind it. A value of `null` means that the
  night has none.

| Key | What it is |
| --- | --- |
| `pull.best` | the boss's health at the best wipe; a record, never judged |
| `pull.loss` | when a pull is lost, the median |
| `death.first` | the first death of a pull, the median |
| `death.own_ready` | deaths with a defensive ready and not pressed |
| `phase.N.reached` | the pulls that reached phase N |
| `phase.N.time` | the time held in phase N, while most pulls end there |
| `death.N.<ability id>` | deaths to one ability, for ten minutes of phase N |

A mechanic adds its own, named after it: `eggs.lost.2`.

**What a verdict licenses.** `better` and `worse`: chance alone rarely makes a gap this wide.
`unclear`: chance is enough to make it. It does not mean that nothing changed, so never write that
something is stable because it is `unclear`. About one measure in ten comes out by luck, so one
`better` alone among many is weak. No verdict: there was nothing to compare.

## Ordering the points

Order them by what stops the pulls, not by what moved most.

1. Where are pulls lost? `phase.N.reached` and `pull.loss` say how far they go.
2. What kills there? The `death.N.` measures of that phase, highest first, against the kills'.
3. What will stop them next? A phase few pulls reach is worth one point, after the one in the way.

Three points are usually enough, and five are too many to work on in one night. Give each point
**one** `measure`: the one that would show next week whether it worked. A point that no measure
follows is allowed, leaves `measure` out, and is marked `exploratoire`.

## The rules the lab holds a note to

- **No figure of your own.** Name the measure in braces and the lab writes it: `{pull.loss}` for
  this night, `{pull.loss:before}` for the night before, `{death.first:kills}` for the kills. Any
  digit elsewhere is refused, except in a phase's name, P1 or P2. The check only sees digits: a
  figure spelled out in words breaks the rule too.
- **Braces go in `summary` and `why` only.** A title comes back on the next night's page, where a
  figure of this night would mislead.
- **Only what the file holds.** A key the night does not have is refused, and so is `:before` or
  `:kills` where that measure has no such value.
- **No name.** The measures name no player and no other guild, and neither does a note.

```toml
status = "draft"
headline = "On arrive plus souvent en P2, mais on y meurt vite"
summary = "{phase.2.reached} des pulls arrivent en P2, contre {phase.2.reached:before} la soirée d'avant. La première mort tombe à {death.first}, et ouvre souvent le wipe."

[[work]]
title = "Tenir la première mort plus tard"
why = "Elle tombe à {death.first}, quand les kills proches tiennent jusqu'à {death.first:kills}."
measure = "death.first"

[[work]]
title = "Se replacer avant la P2"
why = "Le raid arrive en retard sur ses marques."
```
