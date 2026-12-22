# The raid lab dates the wipe call, per boss, from how the raid kills itself

**Status:** approved design, agreed 2026-12-20 with the repository owner in conversation.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`. Section 14 of that design left one question
open: what a death that names no killing blow is. Its slice-2 rule of a fixed fourth death (§5.2,
taken from `domain/analysis/wipe_call.py`) also stands as the general case here.

## 1. The problem

The night page counts each pull's deaths up to its loss, and the loss is the fourth roster death.
Deaths after the wipe call are not causes, because the raid kills itself so that it can pull again
sooner. On 7 December, at The Coiled Altar, the raid jumped into the void. The fourth death often fell
among the jumps, so the jumps were counted as causes and read "non jugé".

Measured 2026-12-20 on report `XYPqZwa1ArTkt76d`: 25 Mythic wipes, 470 roster deaths.
- **204 deaths carry no killer and no killing ability.** The Deaths event stream and the Deaths table
  (`killingBlow` empty) agree on this, so the log never names one.
- **188 of them have a position, and 183 of those 188 died beyond the 95th percentile of their pull's
  distances from its centre.**
  - Their median distance was 57 yards, against 28 for deaths that name their killing blow.
  - Almost all of them were on one side of the room.
- **They were last seen about 2 s before they died, at about 80 % of their life.**
  - Their last three seconds held a median of 14 % of a life in damage.
  - They had run there from about 25 yards out.
- **175 of the 188 died in a cascade**, with five or more deaths within 7.5 s either side, near the
  pull's end.

The owner's reading of the night:
- the raid kills itself at the call, and how it does so depends on the boss;
- a few players linger after the call, but most of the raid dies;
- players also fall alone after a bad move;
- the game sometimes logs a death badly and names no killing blow.

### 1.1 What does not date the call

Measured on the same two nights, 17 December (Ula'tek, 27 wipes) and 7 December (25 wipes):

- **A cascade of deaths does not tell a call from a collapse.** Almost every wipe on both nights sees
  half the raid die within 15 s, starting at its first or second death. On 17 December these deaths
  name their killing blows: the raid gave way under the mechanics. A rule of "half the raid dies"
  would place the call at the first death and hide every cause.
- **The raid's activity collapses too late.** This is the share of living players who pressed
  anything in the last 3 s.
  - The calibration of 15 December, taking the lowest share before a first death, gives 0.15 on both
    nights. A single quiet moment drags it down.
  - The call is then found only when the raid is nearly dead.
  - The healers' activity drops a median of about 5 s after the first jump, because the healers jump
    too.
- **On Ula'tek, the deaths after the fourth one spread over about a dozen abilities**, and no way of
  killing oneself stands out.

**Only a suicide with a signature dates the call:** the first jump of the cascade. The signature
depends on the boss, which is knowledge only the lab may hold
(`2026-12-19-raid-lab-design.md` §9.4).

## 2. The design

### 2.1 A boss data file

> **Amended 2026-12-22** by `docs/plans/2026-12-22-lab-any-boss-design.md` §4: from its part A
> on, this entry is the table `[wipe_call]` of `data/lab/bosses/coiled-altar.toml`, one file per
> boss, its values unchanged.

`data/lab/wipe_calls.toml` is the lab's first file of boss knowledge. It holds one entry per boss
whose suicide leaves a signature:

```toml
[[boss]]
encounter_id = 3429     # The Coiled Altar
suicide = "fall"        # at the call, the raid jumps into the void
lead_seconds = 15       # a fall this long before the cascade belongs to the call
verified = "2026-12-20"
```

- **`suicide`** names the signature. `fall` is the only value. A boss where the raid kills itself
  another way gets a new value when one is measured, not before.
- **`lead_seconds`** is configurable at the owner's request. Players who jump early do so a few
  seconds before the rest, and how many seconds may depend on the room.
- **A boss without an entry keeps the fourth-death rule alone.** That covers Ula'tek.
- **An unknown `suicide` value, a missing field, or a non-positive `lead_seconds` is refused at
  load**, naming the file and the entry.

### 2.2 The fall, a lab death kind

On a boss whose entry says `fall`, a roster death is a **fall** when both of these hold:
1. the death names no killing ability;
2. the player's last position in the 5 s before the death lies at or beyond the 95th percentile of
   the pull's position distances from its centre, the centre being the median `x` and median `y` of
   every position in the pull.

The details:
- **Where positions come from.** A position is the one the lab's `positions` view reads: a cast places
  its caster on rows whose resource actor is 1, and a hit places its victim on rows whose resource
  actor is 2.
- **The badge.** The fall is `derived`: the log names no fall, and the edge test is a rule that can be
  wrong.
- **What stays unjudged.** A death that names no killing ability but fails the test, or has no
  position, stays `unjudged`. That covers the death the game logs badly.
- **The core is untouched.** `DeathKind` and `read_deaths` are unchanged. The lab refines an
  `unjudged` reading into `fall`, because only the lab reads positions and only the lab may know that
  a room has a void.

The three lines stay documented constants in the lab's code, not configuration:
- **the 95th percentile**: on 7 December, 183 of 188 unnamed deaths sat beyond it, and 55 of 266
  named ones did;
- **the 5 s look-back**: an unnamed death's last position came a median 2.2 s before it;
- **the quarter of the roster** (§2.3): it split 175 cascade falls from 13 isolated ones.

### 2.3 The call

- **A fall is in a cascade** when at least a quarter of the pull's roster, rounded up (5 of 20), dies
  within 7.5 s before or after it. The fall itself is among those counted.
- **The call is the earliest fall** that either is in a cascade, or comes at most `lead_seconds`
  before the first fall in a cascade. A pull with no fall in a cascade has no call.

On 7 December the isolated falls were of three sorts. In the table, and wherever this design numbers
a pull, the number is the report's fight id. The page numbers attempts instead: fights 8, 9, 20, 23
and 25 are attempts 7, 8, 18, 21 and 23.

| Fight | Order | At | Before the cascade | Reading |
|---|---|---|---|---|
| 8 | 1st | 0:51 | 4.9 s | an early jumper: the call |
| 9 | 4th | 3:27 | 9.4 s | an early jumper: the call |
| 25 | 2nd | 3:04 | 21.5 s | a fall: a cause |
| 20, 23 | 2nd | 3:05, 3:11 | 144 s, 159 s | a fall: a cause |
| 7, 12, 18, 19 | 16th to 19th | the end | after it | stragglers, after the loss |

At 15 s, any lead from 9.4 s up to 21.4 s reads that night the same way. Pull 25's fall at 3:04
matches pulls 20 and 23: a mechanic around that moment seems to throw someone off, and the call comes
later.

### 2.4 The loss

A wipe is lost at its fourth roster death or at its call, whichever comes first.
- **Lost at the fourth death:** that death counts, as it does today.
- **Lost at the call:** the fall that opens the call does not count, because it is not a cause.
  Only the deaths strictly before it count.
- **A kill** keeps no loss, as in the core.

**Schema.** The loss is still marked on one death with `is_loss`.
- `death_kinds` gains `loss_reason`, which is `fourth_death` or `wipe_call` on the death the pull is
  lost at, and NULL everywhere else.
- At a call, that death has `is_loss` true and `before_loss` false.
- `wipe_summary` gains `loss_reason`, read from that death, and `killing_abilities` gains a `fall`
  count.
- `SCHEMA_VERSION` becomes 3. An older database is refused with the existing message, and
  `wowperf lab load` rebuilds it from the raw store, offline.

### 2.5 The page

- **The legend** gains « chute », badged `derived` (« dérivé »), as §2.2 says. Its colour comes from the reference palette and
  must pass `validate_palette.js` in light and dark against the five kinds already drawn.
- **The pull table's « Perdu à » column** reads « 3:10 (appel) » or « 3:10 (4e mort) ».
- **A pull's tooltip** reads « Wipe appelé à 3:10 » or « Perdu à 3:10 ».
- **In "Pourquoi on wipe"**, a row of falls names no ability. It reads « chute, aucun coup fatal
  nommé » rather than « capacité non nommée ».
- **"Méthode et limites"** gains two items:
  - the fall, with its two tests;
  - the call, with the cascade, the lead read from the boss's entry, and the loss it sets.

  Both appear only on a page whose boss has an entry. The unjudged item keeps its wording.

## 3. Testing and live runs

- **Unit tests** cover the fall test, the cascade, the lead, and the loss's moment and reason, on
  positions and deaths made for each case:
  - an unnamed death inside the area;
  - an unnamed death with no position;
  - a named death at the edge;
  - an early jumper just inside and just outside the lead;
  - a pull lost at the fourth death before its call;
  - a pull whose call opens before any death.
- **Loader tests** cover `wipe_calls.toml`, its refusals included.
- **Store and view tests** cover `loss_reason` and the `fall` count, plus the version-2 refusal.
- **Page tests** cover the new labels and the method items, and their absence on a boss with no
  entry.
- **Live runs**, read by SQL:
  - **7 December.** Both loss reasons must occur, as must a fall counted as a cause and a fall in a
    call. Fights 20, 23 and 25 each count one fall, and fights 8 and 9 lose at the call.
  - **17 December.** The counted kinds must stay 87 burst, 12 attrition, 9 one-shot and 0 scripted.
    Ula'tek has no entry, so every loss reads `fourth_death`.

## 4. Not in scope

- Another way to kill oneself (Ula'tek's, for one). The owner will say how the raid does it there,
  and it becomes a new `suicide` value.
- Dating the call from the raid's activity (§1.1).
- Kills. A kill has no call.

## 5. Outcome, measured 2026-12-20

The plan is `docs/plans/2026-12-20-lab-wipe-call-plan.md`. Its "Decisions and deviations" hold the
interpretations made, items 1 to 3 above all:
- the fall is badged `derived`;
- this design's numbers are fight ids;
- a call on the fourth death itself loses the pull at the call.

**Method.** Both nights were re-read offline from a copy of the raw store under schema version 3,
with `wowperf lab load`, and counted by SQL. The figures below are the queries' output, not
computed by hand.

| 7 December, The Coiled Altar, 25 pulls | Scripted | One-shot | Burst | Attrition | Fall | Unjudged |
|---|---|---|---|---|---|---|
| Counted | 9 | 20 | 27 | 4 | 3 | 7 |
| Every | 31 | 124 | 80 | 26 | 183 | 26 |

| 17 December, Ula'tek, 27 pulls | Scripted | One-shot | Burst | Attrition | Fall | Unjudged |
|---|---|---|---|---|---|---|
| Counted | 0 | 9 | 87 | 12 | none | none |
| Every | 1 | 29 | 369 | 120 | none | none |

**The rule stored per pull.** All 25 pulls of 7 December read `fall` with a lead of 15000 ms. All 27
pulls of 17 December read no rule.

**Loss reasons.**
- 7 December: 13 pulls lose at the call and 12 at the fourth death.
- 17 December: all 27 lose at the fourth death.
- No call is dated by a death other than a fall.

**Where each call falls in the order of deaths**, on 7 December:

| Order of the call's death | Fights |
|---|---|
| First | 2, 8, 14 |
| Second | 10, 13 |
| Third | 5, 6, 26, 27 |
| Fourth | 9, 15, 20, 22 |

The four calls in the last row depend on decision 3 above: each is the fourth death itself.

**Falls counted as causes.** Fights 20, 23 and 25 count one each. Each is the pull's second death,
at 185304, 191252 and 184223 ms into its fight.

**The pulls §3 names:**

| Fight | Counted deaths | Lost at, ms into the fight | Reason |
|---|---|---|---|
| 8 | 0 | 50881 | `wipe_call` |
| 9 | 3 | 206701 | `wipe_call` |
| 20 | 3 | 329282 | `wipe_call` |
| 23 | 4 | 343723 | `fourth_death` |
| 25 | 4 | 202919 | `fourth_death` |

**Agreement.** Every count meets §3 and equals the prototype's, with no difference to explain.

**The end-to-end test passed once, live.** It ran on the canonical report `cW38jmwdnZfbHVL4` and
checked three things:
- the canonical wipe loses at its fourth death;
- no fall is read on Ula'tek;
- `positions_of` gives the same positions as the `positions` view on the live streams.

The test does not print what it spent.

**The pages, looked at in a browser.**
- The Coiled Altar page reads « chute » in the legend, 13 rows « (appel) » and 12 « (4e mort) ».
  Each call pull's tooltip reads « Wipe appelé à ». The killers card has its falls bar.
- Three pulls show « — » for their first death: fights 2, 8 and 14, whose call is their first
  death. The header's median of first deaths is therefore taken over 22 pulls.
- The Ula'tek page has no « chute » and no « appel », and every lost row reads « (4e mort) ».

**What the cut does not reach.** On the 13 pulls lost at the call, the core's stored findings keep
the core's cut at the fourth death:
- `wipe.lost`, on all 13;
- `healing.spikes`, on the 4 where it was drawn; the other 9 carry `healing.spikes.unavailable`.

No page reads these findings yet. A slice that reads them on a boss with an entry must cut them at
the call first.
