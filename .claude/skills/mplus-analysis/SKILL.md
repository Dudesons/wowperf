---
name: mplus-analysis
description: Use when interpreting a wowperf findings file, or answering a question about what this project's Mythic+ analysis can and cannot honestly say
---

# Interpreting a Mythic+ run

## Everything is seconds

A keystone is a race. The unit that makes findings comparable is time, so every analyser that can
express a loss in seconds does, and `seconds_lost` is what `rank_findings` orders the file by.

A finding with `seconds_lost: null` is not a small finding. It is one where no honest figure
exists — a talent the top parse takes and you do not, a completion time withheld across a
keystone-level gap. Ranking puts them last; that is a sort key, not a verdict. Never treat
`null` as zero, and never sort it as though it were.

A death's cost (`deaths.total` and its nested findings) is measured to the player's first cast at
another actor, because a respawned player casts self-only spells while running back.

## Findings are ranked, never summed

The findings file says this itself, in `findings_are_ranked_not_additive`. It is the single
easiest way to produce a confident wrong number, so it is worth restating:

- `compare.duration` is the total gap against the median of the sample. It does not contain the
  other figures below: the median prices one quantity — the sample as a whole — while every other
  `seconds_lost` figure is priced against a particular run's own route, so the numbers overlap
  without either containing the other. It carries none — `null` — in two cases: a keystone-level
  gap withheld the comparison, or we finished no slower than the sample.
- `time.gap.*` and `compare.downtime` both nest inside `time.residual`.
- `deaths.single.*`, `deaths.chain.*` and `deaths.repeat.*` nest inside `deaths.total`.
- `compare.route.skipped.*` overlaps the waste `trash.overage` already reports.

Summing a nested pair double-counts the piece they share. Summing `compare.duration` with anything
else is a different mistake: the two figures are priced on different bases and were never meant to
combine into a total at all. The report labels every nested row "Already counted inside …" for
exactly this reason, and a test holds that label set and the warning above in step, so neither can
drift from the other.

## The quantifier is the only count the prose may write

A run's note states no figure of its own — `analyze --note` refuses a file that holds a digit
outside the braces that name a figure — and `character --note` holds a character's note to the same rule.
An aggregate finding carries a `quantifier` for exactly this: one of `every`,
`most`, `about half`, `some`, `none`, or empty, already computed from the sample so the prose
can echo it rather than calculate one of its own.

Use only the quantifier a finding was given, and only on that finding. Reaching for "most" because
a ratio in the evidence looks high, or carrying one finding's word onto a different finding, is
reading a number off the page and writing it back in words — the exact thing the digit ban exists
to stop.

An empty quantifier means the finding is not an aggregate over a sample at all — one reference's
own figure, say — and there is no "how many agreed" to have an opinion about. Say nothing.

## The night's four boss rollups

On a night page each boss's Summary leads with up to four rollups, each only where it fires. A
rollup counts findings the boss's pulls already carry and reads the log nowhere. It takes the
confidence of what it counts, the least certain where they differ, and its `quantifier` is the only
count prose about it may echo: the title and evidence carry the digits, so name a rollup by its
quantifier and its subject, and never carry its word onto another finding, the other rollups
included.

- `progression.lead.kill_speed`, on a boss that died. It lifts the kill's own time and pace
  findings, so its badge is the less certain of the two, and it has no quantifier: it is one kill,
  not a count. The reference kills are among the best of the boss, so a slower kill is the expected
  result; the finding offers where the gap opened, not that one exists.
- `progression.lead.verdicts`, why the wipes ended. It counts each wipe's own verdict, and a
  withheld verdict is counted under its reason rather than dropped, as is a wipe whose pull
  did not load (the night's Provenance names that failure). It is `inferred` where any
  verdict was read, because each is an inference, so write "suggests". It is `measured` where every
  one was withheld, since it then states only what the report lacked; its quantifier reads `none`
  there, meaning no verdict could be read, not that nothing ended the wipes. Otherwise the
  quantifier is how much of all the wipes the commonest verdict covered, withheld ones in the
  denominator.
- `progression.lead.never_taken`, what kept landing that no reference kill took. It counts, by
  compared pull and never by hit, the abilities that every compared pull reporting them read as
  ones no reference kill took at all. It names an ability only where more than half of all the
  compared pulls reported it, and it never fires on fewer than two compared pulls. It is
  `derived`. Its title counts every qualifying ability; its evidence lists only the most reported,
  and a last line says so wherever that list was cut. A pull whose sample drew no member compared
  nothing and is outside the denominator. Its quantifier is the most-reported ability's, even where
  the title names several abilities, so it is only ever `most` or `every`. An ability whose record
  is mixed (some pulls read it as one no reference kill took, others as one some reference kill
  took) goes to `overlanding`, as does one read against a single reference, which counts no
  references. Its counts are floors, and its title says "at least": each pull names only its
  widest gaps, so an ability can land in a pull that does not name it. Write "no reference kill
  took it" and never "avoidable": it states what the log shows, not that a landing could have been
  prevented, which is not in the log.
- `progression.lead.overlanding`, what kept over-landing. It counts, by compared pull and never by
  hit, every other ability that more than half of the compared pulls reported, and it never fires
  on fewer than two compared pulls. A pull reports an ability when its own `mechanics.ability.*`
  finding fires: the pull took the ability, and its rate a minute is at least `MECHANIC_MULTIPLE`
  (twice) the reference kills' median rate, or that median is zero, where any landing at all
  qualifies. Read against a single reference, the median is that one kill's own rate. It is
  `derived`. Its title counts every such ability; its evidence lists only the most reported, and a
  last line says so wherever that list was cut. A pull whose sample drew no member compared
  nothing and is outside the denominator. Its quantifier is the most-reported ability's, even
  where the title names several abilities, so it is only ever `most` or `every`. Its counts are
  floors for the same reason, and its title says "at least". It states a difference, not a
  mistake: whether a landing could have been prevented is not in the log.

## What each confidence badge licenses you to say

Every finding carries one. It is the difference between a report that is trusted and one that is
argued with.

| Badge | What it means | What you may write |
| --- | --- | --- |
| `measured` | read from the log, or plain arithmetic over logged facts and dated constants, needing no assumption that could be wrong | "was", "cost", plain assertion |
| `derived` | reconstructed by a documented rule, or computed with a modelling choice that could be wrong | "works out to", "on this reckoning" |
| `inferred` | requires an assumption the log cannot confirm | "suggests", "looks like", never a flat claim |

Asserting an `inferred` finding as fact is the fastest way to lose a reader who knows the game
better than the tool does. Every judgement a defensives finding makes is `inferred`, in two
different ways, and a third finding beside them discloses where no judgement was possible at all.
`defensives.ceiling.*` infers one: a use count set against what the cooldown allowed over the
seconds the player spent alive and in combat. That arithmetic is exact, but a defensive is
pressed into incoming damage rather than on cooldown, so the ceiling is a ceiling and not a
target — the finding says so itself, and the interpretation must keep saying it.

`defensives.unused.*` is the second: the player died while an ability was, as far as cast
timestamps and a base cooldown can tell, off cooldown. It is the stronger of the two, because
it is anchored to a moment rather than to a whole run and because it only names abilities the
player cast somewhere in the run — a talent they never took can never appear. It is still a
question rather than a verdict: a defensive held for a worse moment thirty seconds later is
ordinary play. Say "had it available", never "should have pressed it".

`defensives.ceiling.withheld` is the third, and it is `measured`, not `inferred` — do not soften
it with "suggests" or read it as a ceiling claim about anyone's play. A press count is a positive
integer, so the ceiling claim above cannot fire until an ability's cooldown, divided by its
charges, fits more than five uses into the run; below that the analyser is structurally unable to
judge a defensive someone actually pressed, and saying nothing would read on the page exactly like
having used it enough. This finding is the disclosure of that silence, named per ability in its
own evidence, not a verdict on any of the abilities it names. Read it as "the run was too short to
judge this", never as "this was used enough" or "this was used too little" — both of those are the
`defensives.ceiling.*` claim this finding explicitly declined to make.

`defensives.unused.*` reconstructs "off cooldown" from cast timestamps and a base cooldown
rather than reading it off the log, because the log records no cooldown state to check it
against. The death card's `unseen` state runs into a different version of that same absence: an
ability with no cast anywhere in the run reads exactly like a talent the player never took, so it
says only "not seen this run" ("this fight" on a boss fight's card) — the log cannot tell a talent
not chosen from one chosen and never pressed, or from one that was genuinely unavailable the whole
time.

An ability that would otherwise read ready, whose base cooldown reaches back before the log's
first second — a keystone's first pull, a boss fight's own start — is not judged instead. The
death card lists it as "not judged, its base cooldown reaches before the run's (or fight's)
first second", and `defensives.unused.*` does not name an ability whose window reaches before
the log. `progression.repeat.ready.*` leaves that death out of its count and its denominator.
Read "not judged" as a withheld judgement, never as a fault and never as "it was up": the log
may not hold a press before that second.

On a raid boss the long cooldowns are the exception. One whose base is at least the season's
`cooldowns_given_back_seconds` (`data/season.toml`, under `[raid]`) is judged from the pull's
first second, because the game gives those back between two pulls: an early death counts for it,
in `defensives.unused.*` and in `progression.repeat.ready.*` alike, and the findings' details
state the length. A shorter cooldown may carry over from the pull before, and is not judged,
as on a key. The length was measured on one raid's logs of repeated pulls and is no rule the game
states. On the first pull at a boss no pull ended just before, and after a pull of a few seconds
the logs show nothing either way: "ready" there can overstate. A key is never read by it.

Silence from either defensives finding means one of two things, and they are not the same:
the player's spec is absent from `data/defensives.toml`, which covers every specialisation, or it
checked and found nothing to say. The death cards distinguish them — "Defensives off cooldown: none"
is a check that came back empty, and no line at all is a spec nobody has entered. The findings file
cannot distinguish them, so do not read a missing `defensives.*` finding as a clean run.

## Throughput cooldowns ask about placement, not rate

`throughput.alignment.*` names cooldowns a player owned, had off cooldown when a big pack was
engaged, and did not press. It is deliberately scoped to the run's boss pulls and its three
largest trash packs, because pressing burst on cooldown is not what a keystone rewards — the
route decides how many packs are worth it. Read it as "these were the pulls that mattered and
the button was up", never as "they should press it more".

**Expect it on most runs, for most players.** A spec with five or six listed cooldowns will
almost always have left one of them unpressed on one of the six selected pulls, and several
of them are situational buttons a player casts once and correctly never again. Two to four
players named in a run is ordinary. Treat a single line as noise and a player named on every
big pull as the signal.

It also covers healing cooldowns for healing specs — Tranquility and Divine Hymn are in the
same file — so for a healer read it as "a throughput cooldown was up", not as damage.

The log records presses, not plans. A cooldown held through a big pack because a bigger one was
thirty seconds away is good play and appears here as a gap. Say so when you repeat it.

`throughput.ceiling.*` is the rate claim, and it appears **only when someone passed
`--throughput-ceiling`**. Its absence therefore means nothing at all. When it is present, it carries
the same caveat as the defensive ceiling and one more: a route, not a rotation, sets how many
windows existed.

## The heaviest moments ask whether the group answered, not who failed to

`healing.spikes` (`derived`) ranks the group's heaviest 5-second windows of damage taken -- one
per started three minutes of the fight or run, never overlapping, each weighed as a multiple of
the median window -- and says of each whether a healing or group-wide defensive cooldown was
pressed from 10 seconds before it to its close. `healing.spikes.unanswered` (`inferred`) lists
only the moments where nothing was pressed while an answer sat ready. It carries no time lost and
never reaches the Summary.

On a raid wipe that reached its fourth roster death, the heaviest moments are ranked and judged
only up to that death: the pull carries `wipe.lost`, and a moment after it is never picked, so its
absence says nothing about how the collapse was healed. The spike findings' detail states the cut,
and the notice that no moment ranked says none ranked before that death.

- **The judgement is the group's.** Healers plan rotations together, and one holding while
  another spends is usually right. Name the holders the evidence names, but never say one healer
  should have pressed: the file cannot see the plan.
- **"Ready" is understated, never invented.** A cooldown never pressed in the log read for the
  fight or run is invisible (a press before a key's first pull is in that read, so it counts), a second charge reads as not ready, and cooldowns are base values with no talent
  reduction. Unready, it may still have been usable; ready, it truly was off its base cooldown.
  On a raid boss one reading is the exception: a cooldown of the season's length and more, not yet
  pressed in the pull, reads ready on the measurement above, and on the first pull at a boss, or
  after a pull of a few seconds, that can be wrong.
- **"Not judged" is not a fault.** Early on, a base cooldown reaches back before the first
  second -- the fight's start on a raid page, the first pull's start on a keystone -- so the tool
  cannot tell whether it was up, and says so. On a raid boss that is left to the cooldowns
  shorter than the length the game gives them back at: one of that length or more is judged from
  the pull's first second, and the finding's detail says so. "Unanswered, no answer shown ready"
  is stated as fact, with a reason per answer -- holder dead, pressed within its base cooldown (at
  a clock, or before a key's first pull), or not judged -- and is not held against the group.
- **Anti-Magic Zone answers, and is never missing.** It reduces magic damage only, and the finding
  does not tell magic damage from physical. Pressed, it counts as an answer. Off its cooldown and
  left unpressed, it is never among the ready ones, so a moment where it alone was available is not
  `unanswered`: that moment gives "not judged, it reduces magic damage only" as its reason. Never
  say that it should have been pressed. A death card still lists it as ready where it was: a card
  describes, and holds nothing against anyone.
- **The 10-second lead and the floor of twice the median are chosen numbers**, not measured
  ones. A window below the floor never ranks, so a gentle fight shows a notice rather than a
  crisis.
- **A group with one listed answer reads "ready" often.** A lone healer's two-minute cooldown
  pressed a handful of times across a key sits ready at most heavy moments, so a long
  `unanswered` list on a keystone is weaker than it looks. Say how many answers the group held.
- `healing.spikes.unavailable` (`measured`) replaces both when the judgement cannot be made: no
  casts were read, nobody holds a listed answer, or no window cleared the floor. None of these
  says the fight was clean.

## The Healers group is on the page, not in the findings file

Every death card carries a "Healers" group: one line per other healer in the group — every
other healer gets one, whatever the log shows for them — stating their side of this player's
last ten seconds. Each line counts that healer's casts by where they were aimed — at this
player, at themselves, at another player, at a non-player, untargeted — and then says one of
three things: the last cast that was aimed at this player, that a cast this window never aimed
at this player, or that this healer cast nothing at all in the window. A cast's target is where it
was aimed, not everyone it healed: a smart heal or a heal-over-time can reach this player with
no cast aimed at them, and a cast at an enemy can still heal, as Discipline's Atonement does. It
never names the other targets of a healer's casts. A player the log names no specialisation for
cannot be told a healer from any other role, and the card says so in its note rather than
silently leaving them out of the group.

A healer who was alive also has a row for each of their listed group healing cooldowns the log
ever shows pressed, following the same rule `healing.spikes` reads them by: "ready" is
understated, never invented — a second charge reads as not ready, and cooldowns carry no talent
reduction — and "not judged" is not a fault, only a base cooldown reaching back before the
fight's or run's first second, which a raid boss's card says only of a cooldown shorter than the
length the game gives them back at, and its note states that length. On a raid boss "ready"
carries one exception, the one given for the heaviest moments: for a cooldown of that length or
more, before its first press of the pull, it rests on the measurement. A cooldown never pressed
anywhere in the log read draws no row at all, the same rule the heaviest moments follow. A healer
who died before this player is read the same way, as the run-up opens, so a press just before they
died still shows; their line says
"died N s before this player, not seen acting since", which is what the log shows — a death with
no cast of theirs later than 1.2 s after it; a resurrection row alone does not bring them back,
since it dates the spell and not the player standing up — and not proof they were out of the
fight: on a key a healer who released is alive at the entrance until they cast. Two different
notes on a line can otherwise look alike but say different things: "No group healing cooldown is
listed for ..." is a gap in the reference data — that specialisation lists none at all — while
"None of their group healing cooldowns was pressed ..." is a fact about the log — cooldowns are
listed, and none of them was pressed anywhere in the read for this fight or run. Neither is a
verdict on the healer.

The group is descriptive, never a verdict: it never says a healer should have pressed something,
held in the wrong place, or was too busy elsewhere — the log cannot show a group's plan, and one
healer holding while another spends is often exactly right. There is no finding behind it, and no
badge to read from the findings file: it exists only on the page, under every death card, and
`out/<code>-<fight>.findings.json` says nothing about it at all.

## The two consumable claims, and which one to lead with

`consumables.never.*` says the player died and drank from a whole category at no point in the run.
Lead with this one. It is a habit rather than a coincidence, a reader can act on it without
knowing what was in anyone's bags, and it is said once however many times they died.

`consumables.unused.*` says a category the player **does** use was off cooldown at a particular
death. It only appears for a category they drank from at least once, so it is no longer the
near-universal line it was — but it is still a coincidence of timing, so treat it as the weaker of
the two.

Neither can see a bag. Both mean "none was used", never "none was carried", and the difference
matters because they want the same fix.

## Reading either of them

Both are about what a player carried rather than what their spec gives them, and both are claims
whose absence of evidence is not evidence. A consumable reaches the log only when it is drunk, so
either finding means **none was used** — never that one was in the bag. Write "no potion was used";
do not write that they had one.

Two silences mean nothing at all rather than something good. A death early enough that the
category's window reaches back before the log begins is not judged, because casts are fetched per
fight and a potion drunk before the pull is invisible. Mana potions are not tracked at all — they
stopped sharing a cooldown with health potions in patch 9.0, so their absence from the data is
deliberate and carries no meaning. Combat potions share that same history but are no longer
untracked: `compare.consumables.potion`, below, counts them against the sample. They still take no
part in `consumables.never.*` or `consumables.unused.*` above, which is what this section is
about — a damage potion cannot make a health potion unavailable, so it is excluded from the
death-gated survival analysis on purpose (`data/consumables.toml` records why).

## The consumable comparison, against the sample rather than a death

`compare.consumables.buff.<category>` and `compare.consumables.potion` ask a different question
from the two claims above: not "did this player ever use one", but "did the sample". Both are
`measured`, and neither is gated on a death.

`compare.consumables.buff.<category>` fires only when every comparable reference in the sample
carried the category's buff at some point and this player carried none of it all run — the same
unanimity rule `compare.gear.enchant.<slot>` uses, and for the same reason: a category the sample
splits on is not something this tool has an opinion about.

`compare.consumables.potion` counts combat potion casts across the whole run and fires when this
player drank fewer than the sample's median. It is counted from casts, not from the aura the
potion applies: the claim is about a press, and a cast is what a press is.

## What a death recap can honestly say

Each death card says how the death came and how fast, draws the health of the last ten seconds as a
curve, lists what each ability took and every event, and gives the state of every saving tool and a
return line. These of its claims need care.

**The class is a rule, not an event**, badged `derived`: lethal mechanic, one-shot, in under 1 s, in
1 to 3 s, in over 3 s, or not judged. The Provenance tab states the rule and its lines. The class
says how the life went, not whether the death could have been avoided, and "lethal mechanic" names a
killing blow with a whole life of overkill, not a mechanic the tool recognised. "Not judged" is
never a verdict on the player: the log lacks the killing blow or their health, or they had died a
few seconds before and the hits since do not make the share of a life the speed asks for.

**The speed counts the last of the life, not the whole fight for it.** "3 hits in 1.2 s" is how long
the last 70% of a life took to go, shields included. A lethal mechanic and a one-shot carry none.

**Every share of a life is `derived`**, in the sentence, in "What hit" and in the events' "Life"
column: the amount is the log's, and the maximum life it is set against comes from one of the
player's readings, the latest before the death where there is one. "Of which at the end" covers the
hits the speed counts, as far as the card's ten seconds hold them, or the killing blow alone. A
large share is what an ability took, not a mistake.

**The sentence adds up, it does not judge.** The life taken in ten seconds counts shields and can
pass 100%, since heals gave life back in between; "since the previous death" replaces the ten
seconds for a player brought back and killed again within them. The healing and the shields received
are what landed: a low share does not say that a healer was free, near enough, or late.

**A row of several heals is their sum**, over the time between two other events. Do not read it as
one large heal, nor its first moment as the moment of them all.

**The health column and the curve are reconstructed**, badged `derived`. The log states a player's
health only on their own casts; between readings each hit is subtracted and each heal added, never
under nothing, and the next reading replaces the running value. From the killing blow on it is
nothing. Where that blow states an overkill, what it took is all that was left, and the curve is set
to it there: a step at the blow, before the drop to nothing, is the arithmetic being corrected, not
health moving. Write "was around", never a flat figure, and expect the column to be empty for a
player who never cast before the end.

**None of these says what would have saved the player.** The card does not say that a hit was
avoidable, whose fault the death was, or that a tool marked ready would have been enough. Nor do
you.

**A remaining cooldown is an upper bound.** "At most 14 s left" means the base cooldown says so;
a talent or a reset could have made it ready. "Ready, for at least 4 s" is the mirror: a lower
bound. "Not seen this run" is a fact about the log, not about the player — a talent not taken
looks the same. An external marked ready is a fact about a teammate's cooldown; the report draws
no finding from it, and neither should you. "Its holder was dead" stands in place of ready, on
cooldown and not judged, and holds until that teammate's first cast after their death. An external
never pressed stays "not seen", dead holder or not.

**"Released" is a reading, not an event.** A resurrection is logged; a release is not. The card
says "released" when no resurrection preceded the player's first action against an enemy, and
gives that action as the return time, which is the same anchor the death cost uses. It is badged
`derived` for that reason. "Not seen acting again this run" means exactly that.

## Why damage goes unranked

Warcraft Logs deliberately exports no per-boss Mythic+ damage metric, because the unit of
optimisation is the whole dungeon. Ranking individual throughput in a key invites the behaviour
this tool exists to coach out, so this project does not rank damage.

What `analysis/players.py` does instead is state damage taken **per ability, against the median
of the players who took at least one hit of that same ability** — with the analyser's own caveat
attached: it is a difference, not a mistake, and whether any single hit was avoidable is not
something the log records. The figure is unmitigated damage, before absorbs, and the finding is
badged `derived`.

Do not turn that into "avoidable damage". The report deliberately refuses the phrase.

A tank taking many multiples of the group median from melee is the job, not a mistake, so tanks
are left out of the damage-against-median comparison altogether: as the only member of their role
in a keystone they have no honest median to be measured against. Which specialisations tank is
read from `data/roles.toml`, which is maintained by hand and carries the date it was checked, and
a specialisation absent from it is treated as damage — so a tank the table does not know would
still appear. The finding's evidence names the class and spec beside the figure, which is what
lets a reader spot that case.

An Augmentation Evoker on either roster raises `compare.confound.augmentation`: while it stands,
treat every per-player damage figure in the report as approximate.

## Activity is cast-based here, and Warcraft Logs' is not

Warcraft Logs computes Activity from damage events, so damage-over-time ticks mask real downtime.
This project counts successful cast events instead — the API's own `Casts` events, as `wcl-api`
records — and only those inside a pull window, so waiting between packs is charged to the route
rather than to a player. The two numbers will not agree, and ours is the one that answers "were
you doing something".

The measure is deliberately coarse: the analyser charges one second per cast and calls that a
floor on time spent acting, not a simulation of a rotation. The percentage it reports is that
floor over pull time on that reckoning, which is why the finding is `derived` rather than
`measured`. A finding only appears below 60% — silence means above the threshold, not perfect
play.

## The confounds the comparison declares rather than corrects

The references are five other groups on other keys. The comparison states its confounds
instead of adjusting for them, because adjusting would invent a number:

- **Group composition.** Which packs can be held, which mechanics are trivial, and how much damage
  a route can absorb all change with the roster.
- **Item level.** A gap here is still declared rather than corrected, and so is the aggregate
  throughput effect of better gear — but item level is no longer the only gear difference the
  tool can see. `compare.gear.enchant.<slot>`, `compare.gear.tier` and
  `compare.stats.rating.<stat>` each draw their own finding now. Secondary stats also draw a
  **table** on every player card, one row per secondary, and the table is the part worth
  reading: it reports each stat's share of that player's own rating budget against the
  sample's median, and calls a share level whenever it sits inside the range every reference
  sat in. Shares, not ratings — a top parse out-gears the run and holds more of every stat at
  once, so raw ratings would read as "behind on everything" whatever the player chose. A
  reference whose `combatantInfo` carries a negative rating is discarded from that sample
  (measured on `43HaCNQwPrKqtYgn` fight 2), so a table's `n` can be smaller than five. An item
  the references wore
  and the analysed player does not own draws **no finding at all**: the join that detects it
  still runs, and its only effect is to suppress the `compare.spells.missing` row that would
  otherwise tell the player to press a button they do not have. Do not read the absence of such
  a row as evidence the player's gear matched. Embellishments are the one gear signal still
  uncompared.
- **Keystone level.** Enemy health scales about 10% a level and compounds, so anything shaped like
  a duration means something different on each side of a gap. `compare.duration` is what this
  gates: with fewer than three references at our own keystone level it becomes "Completion times
  are not compared", carries no seconds, and `compare.confound.keystone_level` counts how many sat
  elsewhere. Pull composition, pull order, packs skipped, deaths, missed interrupts and
  between-pull downtime do not depend on how much health a mob had, so they are still compared. A
  reference more than one level away is never offered at all.
- **Pull segmentation.** Warcraft Logs records a chain of packs fought without a break as one
  pull. It also cuts a single engagement in two, leaving a pull of a few milliseconds — usually
  the tail of a boss pull, holding one of that pull's own enemies — and it records pulls with no
  enemies at all. Neither is a pack a route decision could have taken or left. `Pull.is_a_pack`
  is the test and `MIN_PACK_SECONDS` its floor, measured 2026-09-11 against 98 cached pulls where
  six ran under a second, the longest of those 0.525s, and the next shortest ran 6.770s. Neither
  shape is ever named as skipped, drawn as skipped on the timeline, counted in the match rate or
  in the share that decides eligibility, or ranked among the packs that bought fewest enemy
  forces. That last one carries a reading worth having: a `trash.pull.*` row saying a pull bought
  no forces at all is now always a real pack that paid nothing, which is this analyser at its
  strongest rather than an artefact scoring zero because it was never a pack. Some figures
  deliberately do still count every pull
  the log recorded: the two route lengths, and the "in common", "only ours" and "only theirs"
  evidence beneath them, here and on `compare.route.unaligned`. So one summary can read "2 of 2
  trash packs found a counterpart" above "2 only ours" with neither line wrong, and can say our
  route was ten pulls and eight trash packs in the same breath. Alignment matches a pull to every
  separate pull it covers, so "in common" counts pulls of ours that found a counterpart and never
  the pairs. A reference whose route lined up with fewer than half of our packs is dropped from
  the skipped-pack counts outright, and `compare.route.summary` states how many were left to
  price a skip against — which is why route
  rows can carry a smaller denominator than tempo rows on the same page. No
  `compare.route.unaligned` finding marks that exclusion; read the summary's own count, and never
  read a reference's silence as agreement. `compare.route.unaligned` survives only below the
  floor, where one reference is stated pairwise: there it means the two logs cut the route
  differently, and an unmatched pull is not a skipped pack. Say that, not "the reference skipped
  it".
- **The spell rate comparison is scoped to boss pulls**, the one stretch where two runs fought the
  same encounter, so it says nothing about trash. The "never cast it" finding is the exception: it
  checks the whole of our run, boss and trash, before claiming a spell is absent.
- **The parse references are five other characters.** A spell missing from our run is "either a
  talent not taken or a button not pressed; the log cannot tell which" — a prompt to check a
  build, not a verdict on it. The uptime comparison matches by exact ability, so a gap can still
  mean a different item of the same kind. On the aggregate path it no longer means gear one
  player happens to own: an uptime gap is reported only where at least three of the parses
  carried that aura, which a single proc or a single trinket cannot reach. Below that floor, the
  comparison falls back to a single reference stated pairwise, where a gap can still mean gear
  this player does not own. `compare.talents.<slug>` is the one row still drawn from a single
  reference — the top-ranked parse, whose report its evidence links to.
- **Buff uptime is judged over the whole key clock**, from the fight's start to its end with the
  walking between pulls included, on our side and on every reference's. A buff only up in combat
  reads lower the more of the key was spent between pulls, so a reference that walked less reads
  higher whatever either player did: say so before reading a narrow gap as play. The card's
  Without bosses and Bosses columns describe and never judge; its Range and Sample are Overall's.
  A boss pull Warcraft Logs lists twice counts once in Bosses, as it does for debuffs.
  `comparison_tables.<slug>.auras` carries each row's `uptime`, the judged figure, beside
  `without_bosses` and `bosses`.
  One cause is one row where `data/aura_groups.toml` lists its ids: the aura table names no
  source, so Death and Decay, Sanguine Ground and Blood-Soaked Ground arrive as three rows of
  one uptime, and the comparison folds each side's members into one aura under the group's
  first id before it measures anything. A folded aura's name lists every member that side
  carried, the row is named as the references spell it, its uptime is the union of the members'
  bands, and `ability_id` is the main id. A cause the file
  does not list still reads as one row per id, so several rows with the same figures are
  one cause the file has not been told about, and not several findings.
- **Debuff coverage is rebuilt, not read.** `compare.uptime.debuff.<rank>.<slug>` is the share
  of the enemies' alive time, summed over every enemy of the key, that carried a debuff from the
  player or their pets, against the median of the parses that applied it, by the buff family's
  thresholds. It is derived: the intervals come from the log's own applications and removals. A
  trash mob's life runs from the first debuff anyone applied to it to its death. A boss keeps the
  boss rule: a single boss over its pull, and a council's bosses each from the pull's start to
  their own death, or to the pull's end if they did not die there. Overall carries the verdict.
  Trash (the mobs of trash pulls) and Bosses describe, and adds that spawn during a boss fight
  count in Overall only, and so do the enemies of a boss pull with no boss found, whose boss
  figure is withheld as "no boss found". Coverage is not reach. Each row's `reach` is the share of the enemies
  that carried the debuff at least once, described and never judged; its `overall_fractions` are
  the references' Overall reaches behind its median. Low coverage with high reach
  is a debuff spread but not kept up; low coverage with low reach is one kept on too few mobs.
  Unlike a buff, a debuff names who applied it, so `compare.uptime.debuff.unjudged` is the
  player's own zero; what it cannot say is whether their build has the ability. A debuff only one
  copy of which sits on a target is another matter. When at least two of the run's players held
  it, at least one pair of them on a common target (a boss within one pull, or one enemy's life),
  and every such pair's copies overlapped by at most a second in total, a teammate's application
  replaced theirs. Two players who held it only on different targets were never compared. Such a
  debuff is shown as shared, its row's `shared_with` naming those teammates' actor ids, and is
  never judged: no gap finding, and not in `unjudged`. In the findings JSON a shared row still
  carries the `uptime.verdict` its figures reach, "below" for instance, beside the non-empty
  `shared_with`; read that row as not judged, whatever its verdict says. A zero beside a single
  teammate who held it stays `unjudged`, because one holder cannot show the copies never coexist.
  A debuff the references keep under a tenth of the key's enemy life but over it on the bosses
  keeps a row for its boss figure. Its `uptime.verdict` reads `bosses_only`, which is not
  `unjudged`: that one says our side showed none of it, this one says the verdict, which reads
  Overall, was not made. It raises no gap finding and is not named in `unjudged`, and the page
  reads "Not judged" with a sentence under the table saying why. Its cells are read like any
  row's, and it follows the judged rows. A cell with no median says why, in its `withheld` value:
  `no reference measured this boss` when none of the references had that stretch to measure (a
  Trash, Bosses or reach cell can carry it too, whatever the wording says, and the page words it
  "no reference measured it"); `no reference applied it` when at least three measured it and every
  one sat at zero, as where bosses are immune to the debuff; `too few references` when fewer than
  three carried it. None of the three is a verdict.
  `comparison_tables.<slug>.debuffs.tally` counts what the pairing met in our own log, and is
  provenance, not a finding. It is recorded whenever our stream was read, even beside no rows, and
  is null when it was not: null is "no stream read", while a zero tally is a log that paired
  cleanly. `comparison_tables.<slug>.debuffs.deathless` is provenance too: how many council
  bosses of a kill pull had no death in the log and were measured to the pull's end. So are
  `unmeasured_no_death` and `undebuffed_deaths`. The first counts the enemies debuffed with no
  death after it in the log, left out of coverage and reach. The second counts the enemies that
  died with no debuff from anyone since their previous death, which count toward reach only.
  Neither is judged, and zero is none.

When a comparison was withheld, the report says why in the tool's own words — a
`compare.*.unavailable` finding, or `compare.confound.keystone_level`. Repeat that reason; do not
invent a better-sounding one.

## Reading a character page

`wowperf character` writes `character.json` and a page that count what the per-run analysis said
across one character's recent runs, one per dungeon, for one specialisation. Its findings are about
the character across runs, not about any one run: a figure belongs to the run that produced it, and
each run's own findings file sits beside `character.json`. There are three kinds of statement, and
each licenses something different.

**A repeated judgement** (`character.repeat.*`) is a judgement the per-run analysis made in at least
half of the loaded runs, and in at least three, counted once per run however often that run made it.
Its badge is the least certain among the findings counted, so one `inferred` run makes it `inferred`
and you assert it no harder than that. Its `quantifier` is the word for its count — `every`, `most`,
`about half` — and its title carries the "N of M" it rests on. Say "again and again", or name the
quantifier; do not say a number. It says the analysis flagged this repeatedly, not that the
character is wrong to do it, and a spell flagged below the top parses in every run is as likely a
build or a role as an error.

**A consistent direction** (`character.direction.*`) is a measure — a cast rate on bosses or on
trash, a buff uptime, a debuff coverage, a stat share — that sat on the same side of the top parses'
median in every run that judged it. It is `derived`, its `quantifier` is always `every`, and it
needs at least six judged runs, every one on the same side, with a median gap of at least one tenth
of the references' rate, a relative gap, for a cast rate or five points for an uptime, a coverage or a share. Those two floors are chosen,
not measured: they sit well under the single-run thresholds on purpose, so that a gap no single run
could call can still be seen, and the page says so. A run counts only where its own comparison
judged the row, so a row a run declined to judge was never counted for or against. A direction
states a difference from the top parses, not a mistake. A chain of related directions — two abilities
of one rotation both under — is the useful reading, and it is yours to point at from the titles, not
a finding the tool made. With fewer than six loaded runs the whole source is withheld and
`character.direction.withheld` says how many loaded; repeat that, never lower the bar yourself.

**The ledger** is on the Group tab and in `group_ledger`. It counts, for each of completion time,
deaths, time between packs and kick share, how many runs sat above, below or level with the fast
runs' median, and in how many runs the character died. It is not a finding: it is counts of logged
figures, carries no badge and states no verdict. "Above the median in some runs" is a count, not a failure, and a completion time withheld for the keystone
level gap stays withheld with its reason.

**Nothing is summed.** Seconds in different dungeons, at different keys, on different routes are not
one quantity, and the page carries the ranked-not-additive warning for it. Do not add a count from
one kind to a count from another, and do not turn a count into a rate the file does not state.

**Two sets of families are not counted, and the page does not say they were clean.** The count reads
only an allowlist: the comparison's judgement families about the character, and two families about
the run, the pack fast runs skipped (`compare.route.skipped`) and the one analysis-side family
counted, more trash than the key required (`trash.overage`). Every other analysis-side finding is
outside it: deaths and what each cost, missed interrupts, defensives, healing consumables,
throughput cooldowns, the group's heaviest moments of damage. The defensive, healing-consumable and
throughput-cooldown findings could not be counted in any case, since they do not name their player
in a form the count can read. All of these are absent from a character page, not clear on it. The
combat-potion and consumable-buff comparisons are counted; only the healing consumables are left
out. Talent comparisons are left out too: the per-run analysis writes one id for every outcome,
matched or differed or could not be compared, so it would fire in every run and the count would say
nothing. Each run's own page still carries all of them. Say so if asked, rather than reading an
absence as a pass.

**One habit can be counted twice, once per id.** An ability name can own several game ids, and
nothing in the log says whether two ids are one press or two abilities (`comparison/spells.py`,
`_one_row_per_sentence`). Repeats and directions are keyed by ability id, so one habit can split
across ids, and the two halves can even disagree: on 2026-10-14 a live page carried two directions
for two "Boiling Point" aura ids, one up more of the key than the top parses and one up less. Two
statements naming one ability are not two observations, and opposite ones are not a contradiction
in the play; say that the ability is logged under more than one id, and do not add or net them.

**The tables** on the Summary are where a finding about one ability's casts on bosses or on trash,
its buff or its debuff is drawn: one row per ability, one column per run, ours against that run's
median. A repeated judgement and a direction on the same ability are one row there, and one
observation told twice; say it once. `figures` in `character.json` holds what each row counts: in
how many of the runs that count it sat on the row's `side` of the top parses' median, its median
`gap` over those runs, and `marked`, in how many of them the run's own comparison judged it there.
A row whose `marked` is well under its count is a gap the single-run thresholds mostly did not
call: it is the same small difference again and again, not a failure repeated. A run that does not
count for a row, one whose own comparison declined to judge it or a debuff another player shared,
is dimmed in its cell and in neither count. A finding about an ability no run measured, a spell
never cast at all among them, has no row and stays a card.

**The note** states no figure of its own, as a run's does not: it names a row's count or its
median gap in braces, by its key under `figures`. Echo a finding by its `quantifier` and its
subject, or by a title that holds no "N of M".

## Reading the file

`out/<code>-<fight>.findings.json` carries the run's metadata (`report_code`, `fight_id`,
`dungeon_name`, `keystone_level`, `keystone_time_seconds`, `in_time`, `player`), a `comparison`
block, the `findings_are_ranked_not_additive` warning, and the findings themselves — each with an
`id`, a `title`, a `detail`, a `confidence`, a `seconds_lost`, an `evidence` list, a `facts` list,
a `pull_index`, an `ability_id`, an `ability_name`, a `quantifier` and a `player_slug`. Every
finding carries the last of those, and it is empty on any finding that is a statement about the
run rather than about one player: a route, a tempo or a confound belongs to nobody.

`facts` holds the same figures the `evidence` states in prose, as a `label`, a `value` and an
optional `confidence` of the line's own — what the page lays out in the hover panel at the
finding's ability name. It says nothing `evidence` does not; read either, and never both as two
measurements.

`comparison.references` lists every candidate the sample considered, loaded or not, each carrying
its `axis` (`speed` or `parse`), the `report_code`, `fight_id` and `keystone_level` that name it,
a `url` to the report, whether it `loaded`, the `reason` it was not used if it was not, whether
everything it needed was already `from_cache`, and the player whose comparison weighed it — twice
over, as a `player_slug` to match on and a `player_name` spelled the way the page spells it. Both
are empty on the speed axis, which is drawn once for the run. `comparison.players` lists the
players compared, subject first, by that same slug. `sample_size.speed` gives how many references
loaded for the run, and `sample_size.parse` how many loaded for each of those players, keyed by
their slug. A player absent from that mapping was never compared. A player present with a zero
was compared and drew nothing, for either of two reasons the count itself does not separate: the
leaderboard for their specialisation returned nothing, or the log records no specialisation for
them at all, so no leaderboard could be asked for one. Their own
`compare.parse.unavailable.<slug>` finding says which. None of these counts is the denominator of
any one finding: eligibility is decided per finding — our own keystone level for a duration, a
route that lined up for a skipped pack, aura data for an uptime — so the "4 of 5" in a title is
the only count that describes what that finding was drawn from.

`comparison.compared` is a statement about the run rather than about the subject: it is `true`
when the speed sample loaded, or when any one compared player's parse sample did. Under
`--all-players` a teammate's sample is enough on its own, so a run whose subject drew nothing
still reports `true`. For the subject's own axis read `sample_size.parse[<subject slug>]`, the
first entry of `comparison.players`. A `false` therefore means neither axis loaded for anybody,
and that arises in two different situations the findings tell apart. Under `--no-compare` the
comparison never ran, so no `compare.*` finding exists at all and `references` is empty.
Otherwise `compare.speed.unavailable`, and a `compare.parse.unavailable.<slug>` for each compared
player, are there to say so, and `references` may still list candidates that were tried and
failed to load. Both differ again from a comparison that ran and was withheld, which leaves its
findings in place with `seconds_lost: null` and the reason in the `detail`. The route, tempo,
duration and confound findings hang off the speed sample; spells, talents, uptime, gear, secondary
stats and consumables all hang off the parse sample. One axis can be absent while the other is
not, and the two are named differently:
every id in the parse family ends `.<slug>`, because each is a statement about one player, while
the speed family — `compare.speed.unavailable` included — carries no suffix at all.

The `title` is prose written for a reader. The `id` is a machine identifier. When you want to
point a reader at a finding, echo its title — they can find it on the page. An id means nothing to
them. An aggregate title carries its denominator, and so carries digits a note may not
write; name such a finding by its `quantifier` and its subject instead of echoing the title.
A cast-rate or uptime finding about an ability one of the player's comparison tables measures
has no card on a key's page: the ability's row of that table is its place, and its title is not
drawn, so name the ability and the table.

The page groups the findings under six tabs, so when you point a reader at one, you can also say
where to look. Summary holds the three decomposition rows, up to five pointers at the biggest
losses, the aligned timeline and anything no tab claimed. Route & tempo holds the gaps, the
downtime, the skipped and extra packs, the trash rates and the confounds. Deaths holds each death
card and the death costs, defensives and consumables beneath them. Interrupts holds the kicks.
Players holds the cards — under each player's timeline their comparison tables stand open, a
finding about a cast rate or an uptime being its ability's row there, and the spell findings no
row holds, talents, gear, stats and consumables sit together beneath, alongside the per-player
defensive and throughput rates. Provenance holds the
sources, everything withheld, and the badge legend. Without scripting, the same sections stack in
that order.
