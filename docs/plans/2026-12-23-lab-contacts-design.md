# The raid lab's contacts: are we hit too often, or do we not survive the hit?

**Status:** approved by the repository owner on 2026-12-23, its three parts one by one. Built on
2026-12-24 by the `lab-contacts` plan, pull request #81, and accepted by the owner the same day;
§14 is the outcome.

**Extends:** `docs/plans/2026-12-19-raid-lab-design.md`, whose rules hold throughout, and starts its
§6.5, the placement views common to every boss.

**Amends:** `docs/plans/2026-12-22-lab-any-boss-design.md` §6, on what the kills' value of a
`death.` measure reads (§8 below).

## 1. The question

The night page says what kills the raid. It does not say what to do about it. For each ability that
kills, there are two ways to die less:
- **be hit less often**, which is placement and handling the mechanic;
- **survive the hit**, which is health, defensives and healing.

The two multiply: deaths = contacts × deaths per contact. The section splits the « Morts par … » of
« Ce qui bouge » into these two figures, beside those of the kills of other guilds nearest our
level. For each ability it then says when we are hit, and, only where it teaches something, who and
where.

It knows no boss. Everything it reads is in the database for any boss we have loaded.

## 2. Decisions taken with the owner, 2026-12-23

- Start from contacts, not from a map of every ability. A map is drawn only where our places differ
  from the kills'. A map of each ability was the other choice: more visual, but most would have
  nothing to say.
- Each kill is read at the same moments of the fight as our pulls (§4).
- « Qui » names our own players on the night page, as the defensives' table does.
- The kills' column of « Ce qui bouge » is read the same way (§8).
- The readability pass the owner asked for the same day comes first, with a short design and a pull
  request of its own. This section is then written with its tables, tooltips and column names.

## 3. A contact

**Which abilities.** Those « Ce qui bouge » measures: they killed at least 5 times over the two
nights compared, the 6 most frequent, those tied with the sixth, and any that the previous night's
note follows, however little it killed. One list, chosen in one place. An ability that killed nobody
in the night still has its row: contacts without a death are worth reading.

**What counts.** A direct hit of the ability on a player, up to the pull's loss. A hit at most 0.5 s
after the player's previous one from that ability belongs to the same contact.

*Amended 2026-12-24:* a hit that took nothing, neither health nor shield, is no hit: a swing dodged or
parried, a player immune. The speed of a death reads hits the same way (`death_speed`, in the
readability design). It is a third of Melee's rows on both sides, and 6 % or less of any other ability's.

**Abilities read on their ticks.** Some kill only through damage over time, with no direct hit to
count. An ability is read on its ticks when fewer than half of its deaths, ours and the kills'
together, follow a direct hit of it on that player within 10 s.

**A death** is one the log gives that ability as its killing blow, counted up to the loss, as
everywhere in the lab. Nothing is attributed to a contact by a delay, so the two figures multiply
exactly to the deaths per 10 minutes.

**What the data says of these rules**, on our three Ula'tek nights, the reference kills and our Coiled
Altar night:

- 0.5 s falls in a gap. Of the intervals between two hits of Putrid Membrane on one of our players,
  20 last from 0.3 to 0.5 s, 13,583 from 0.5 to 1 s, and 13,230 from 1 to 2 s; for Necrotic Vapors,
  0, 134,404 and 120,429. Both hit about once a second, so one second, tried first, kept about
  every other hit at random.
- The tick rule is all or nothing there. No death by Deadly Venom or Venom Rupture follows a direct
  hit, and 1 of 10 by Axegrinder does. Every death by each other ability does.
- A window after each contact, 6 s, was tried and dropped. It counted deaths another ability caused,
  and nearly every death follows a hit of an ability that never stops.

## 4. The kills at our moments

Our pulls end earlier than a kill. A rate per 10 minutes of phase therefore compares different
moments of the fight: an ability cast late looks rarer for us, and one cast early more frequent.

**The rule.** In a phase, everything read from a kill, a contact, a death or a second lived, counts
for the share of our pulls that were still in that phase at that moment. It is as if each kill were
cut once at the end of each of our pulls, and the cuts averaged. Our pulls are the page's own night,
those that reached the phase. On a boss that names no phase, the pull is the phase.

**Why it is believed.** An ability that hits the whole raid at set moments must come out even. On
21 December these do, and the first did not before:

| Ability | Phase | Contacts, ours / kills, whole phase | At our moments |
| --- | --- | --- | --- |
| Blight Vein | P2 | 1,087.9 / 461.3 (2.36) | 1,087.9 / 1,062.5 (1.02) |
| Mephitic Thrash | P1 | 158.4 / 137.6 (1.15) | 158.4 / 160.9 (0.98) |
| Spectral Coils | P1 | 264.1 / 275.2 (0.96) | 264.1 / 269.5 (0.98) |

Without the rule the section would have said that the raid is hit by Blight Vein more than twice as
often as the kills. It is hit as often.

## 5. The table

One row per ability and phase:

| Column | Reads |
| --- | --- |
| Sort, phase | the ability as the log names it, the phase as « Ce qui bouge » calls it |
| Pulls | how many of the night's pulls reached the phase |
| Fois touchés, pour 10 min | contacts per 10 minutes of the phase: ours, the kills' |
| Morts pour 100 fois touchés | ours, the kills' |

**The mark.** Our contacts are marked when both hold:
- chance does not explain the gap: `measures.judge`, the kills in the place of the night before,
  2,000 deals of the pulls, at most 10 %;
- we take at least a quarter more than the kills. Chance alone is not enough: with many pulls a small
  gap passes it. Melee did on 21 December, 14 % above the kills, and Blight Vein on 17 December, 17 %
  above. A quarter is a choice, not a measurement.

*Amended 2026-12-24, accepted by the owner:* a third condition. Both must still hold when the last
5 s of each of our stays in the phase are left out, and when what hits us, too, counts only for the
share of the kills still in the phase at that moment. A pull is lost on the hits that end it: ours
always count, and a kill takes the same ones a moment too late. That alone marked Blight Vein on
16 December, 1.37 times the kills as the table reads it, 1.21 without those 5 s. The table's figures do
not change; only the mark is held to this second reading. The rule is §4's: what hits everyone at set
moments must come out even.

**Marked**, the first thing to work on is being hit less. **Not marked**, ~~it is surviving the hit~~
nothing says that we are hit too often (*amended 2026-12-24*): a gap that chance could make, or too small,
is no proof of the opposite. The page then sends the reader to the deaths per 100 contacts, and says
both in one sentence above the table.

**Deaths per contact carry no mark.** They were beyond the kills' on 18 of 21 rows: a kill is by
definition a pull where few people die, so the mark would always be lit. There is no mark either
for being hit less than the kills, which no row reached.

A figure that rounds to zero without being zero reads « moins de 0,1 ». The badge is `dérivé`.

*Amended 2026-12-27 by `docs/plans/2026-12-27-lab-contacts-by-role-design.md` §5:* a row names,
beside its ability, the roles whose contacts stand apart from the rest of the raid's.

**Without a reference kill** (fewer than three, by the lab's own rule), the kills' columns are absent,
nothing is marked, and the page says why. How a night compares with the one before stays in « Ce
qui bouge »: one page does not give two verdicts on the same deaths.

## 6. Why, when, who, where

**Why we die of it, always.** *Added on 2026-12-24, asked for by the owner after the night of 23
December: we had read its Caustic Waves deaths as a matter of taking two waves at once, and the log
said otherwise.* A contact kills because it is large, or because it finds a player already hurt. A small
table, ours beside the kills', tells the two apart:

| Row | What it reads |
| --- | --- |
| Share of the contacts | how many of the side's contacts are of the column's kind |
| Life taken | the median of a contact: its hits' health, shield and overkill, in % of the player's maximum |
| Players already hurt | the contacts whose first hit found the player under 70 % of their health |
| Deaths for 100 contacts | the deaths whose player's last contact in the phase is of the column's kind |

- **Two kinds of contact**, « un seul coup » and « plusieurs à la fois », are read apart where our night
  holds at least 20 of each. Otherwise one column reads them all, and the first row goes. An ability read
  on its ticks always has one column: its ticks follow each other by nature.
- **The kills** are read at our moments, as everywhere here (§4): a contact weighs its share in the
  counts and in the median. Under 20 of them so counted, a column keeps its share and nothing else, or
  its deaths where all are read together: the table of §5 gives those however few.
- **The health** is the log's own reading on the hit. It is what is left after the hit, so what the hit
  took from it is added back. A direct hit that shields took whole has none, and no other lacks it. A
  contact without it is left out of the two rows that need it, and of no other.
- **What the ability does over time** is out of the life taken, where the ability is read on its direct
  hits, while a death by it counts. It is 36 to 38 % of what Caustic Waves takes from us, and 60 % of
  Mephitic Thrash's. The block says that it is out, not how much it is.
- **No verdict.** A pull being lost hurts everyone, so a player already hurt may be a symptom of what
  came before. The page says so.
- 70 % and 20 are choices, not measures.

**What came just before, always.** *Added on 2026-12-24, asked for by the owner once the table above had
said that a wave finds twice as many of us already hurt.* What a player took in the 10 seconds before a
contact, ability by ability, ours beside the kills':

- **Every contact counts**, not only those that found a player hurt: kept to the hurt ones, both sides
  would read high by construction. A kill's contact weighs its share (§4).
- **What counts** is every hit on that player, of any ability and in any phase, direct or over time: its
  health and its shield, in % of the player's maximum. The hits of the contact's own instant are out. The
  ability itself is in: a wave that came just before, or what it goes on taking, is what hurt them too.
- **What a player deals themselves is out**: Stagger and Time Dilation spread a hit the log has already
  counted whole, so they would count it twice. No ability of either boss is dealt that way (read on
  2026-12-24 over both). Damage a teammate moves onto them, by Blessing of Sacrifice, is theirs and counts.
- **The figure is a mean**, so that the abilities add up to the total above them. Players are healed in
  between, so the total can pass 100 %.
- **Which abilities**: the five whose gap with the kills is the widest, in either direction, the widest
  first, and none that took under 1 % of a life on both sides. Without reference kills, or where they took
  under 20 contacts at our moments, the five that took the most from us.
- **No verdict.** It says what came before, not what caused it, and the page says so. The kills are stored
  without their healing, so the healing cannot be compared. What a hit takes is read after every
  reduction, so fewer defensives read as more damage.
- 10 seconds, five abilities and 1 % are choices, not measures.

**When, always.** Contacts per minute of pull still in the phase, by 10 seconds, ours beside the
kills'. No weight is needed: within a bar, both are read at the same moment. A bar needs at least
three pulls that reached it, *and, since 2026-12-24, 15 s spent in it by those pulls together*: read over
a fraction of a second, one hit could stand fifty times taller than every other bar.

**Who, when it is uneven.** The six players hit most, fewer when fewer were hit, with their contacts,
the night's pulls they played and their deaths to the ability. Shown when both hold:
- chance does not explain it: each pull's own counts are dealt to that pull's players 2,000 times,
  and the totals are as uneven in at most 10 % of the deals. Dealing a pull's counts, not its
  contacts one by one, keeps the pull where one player took five hits in a row;
- the six took at least a quarter more than an equal share of each pull's contacts. Without this,
  abilities that hit everyone show up, because players who die early take fewer.

It describes and does not judge: a player whose job is to stand there is hit more. The page says so.

*Amended 2026-12-27 by `docs/plans/2026-12-27-lab-contacts-by-role-design.md`:* « Sur qui » opens,
always, on the ability's contacts by the role of the player hit, beside the same role in the kills.
The six players come under it, by the rule above.

**Where, when it differs.** Two maps side by side, ours with a circle at each death's last contact,
and the kills'. Same scale and frame, cells of 6 yards shaded by their share of the contacts, x to
the right and y up as the log has them. Shown when both hold:
- chance does not explain the gap between the two shares over cells of 12 yards, half the sum of
  their differences: the pulls dealt 2,000 times, at most 10 %;
- the gap is at least 0.10 above its mean over the deals, about one contact in ten somewhere else.
  Few contacts spread over many cells differ by luck alone, so the bare gap says nothing. This size
  is a choice too: Mephitic Thrash misses it on 21 December, at 0.09.

A contact with no position is left out of the map and counted under it. The map draws no room: the
base knows none.

**On the page.** The section stands between « Pourquoi on wipe » and « Défensifs à chaque mort ».
Under the table, one block per ability, titled by its icon, its name with the tooltip it has in the
table, and its phase: open where the contacts are marked or a map is drawn, folded in a `<details>`
otherwise.

## 7. What it gives on real nights

*This is the throwaway script's reading, which the design was approved on. §14 has the built page's.*

Measured on 2026-12-23 by a throwaway script, with the lab's own `kills_near`, `judge` and `pooled`,
and 2,000 deals throughout. The built section must find these figures again, or say why not.

| Night | Ability, phase | Contacts, ours / kills | Marked | Who | Map |
| --- | --- | --- | --- | --- | --- |
| 16 December | Caustic Waves, P1 | 55.1 / 29.9 | yes | yes | no |
| | Blight Vein, P2 | 1,442.6 / 1,082.7 | yes | no | no |
| 17 December | Caustic Waves, P1 | 45.5 / 31.0 | yes | yes | no |
| | Putrid Membrane, P1 | 589.0 / 41.6 | yes | no | no |
| | Blight Vein, P2 | 1,168.4 / 1,000.2 | no | no | yes |
| 21 December | Caustic Waves, P1 | 49.6 / 28.2 | yes | yes | no |
| | Putrid Membrane, P1 | 988.5 / 62.1 | yes | no | no |
| | Blight Vein, P2 | 1,087.9 / 1,062.5 | no | no | yes |

How often each state occurred, over 21 rows of Ula'tek and 5 of Coiled Altar, which has no reference
kill:

| State | Rows |
| --- | --- |
| Contacts marked / beyond chance but too small / chance | 6 / 5 / 10 |
| Who shown / not | 8 / 18 |
| Map drawn / not | 6 / 15 |
| Read on ticks | 4, all on Coiled Altar |
| No reference kill | 5 |

## 8. The kills' column of « Ce qui bouge »

The kills' value of each `death.` measure is read at our moments too (§4), so that the page reads the
kills in one way. On 21 December, per 10 minutes: Caustic Waves 0.69 becomes 0.54, Blight Vein 0.17
becomes 0.40.

- No verdict changes: none reads the kills.
- A validated note that quotes a `:kills` figure shows the new one. Its text does not change.
- A phase that no pull of the night reached has no moment to read the kills at: the value is absent.
- `death.first` keeps its median. It is one moment per pull, not a rate.

## 9. The measures file and the note

`<code>-<encounter>.measures.json` gains `contacts`: one entry per row of §5, with the ability, the
phase, the pulls, the four figures as the page writes them, and whether the contacts are marked, the
players uneven and the places different. It names no player. *Since 2026-12-24* each entry also carries the
figures of « What came just before » (§6), so that a note's writer can read what the players had taken
before a hit, whether it kills or not. The tooltips cover them too: they say what the log knows of any
ability that hit us, and no longer only of those that killed.

*Amended 2026-12-27 by `docs/plans/2026-12-27-lab-contacts-by-role-design.md` §6:* each entry also
carries its figures by role, and which roles stand apart.

A note cannot quote these figures: braces take a measure's key, and a contact is not a measure. It may
say what they mean, « on en prend trop » or « on n'y survit pas ». The `drafting-a-lab-note` skill
says so, and that a point on an ability whose contacts are not marked is about surviving it.

## 10. Where the code goes

| Piece | Holds |
| --- | --- |
| `lab/kill_cut.py` | §4: the share of our pulls still in a phase at a moment, and a kill's time under it. Pure, read by the base measures and by the contacts. |
| `lab/contacts.py` | §3, §5 and §6: what a contact is, the mark, who, when and where. Pure. |
| `lab/contact_rows.py` | The rows from `damage_taken`, `players` and the death views, for our pulls and the chosen kills alone. |
| `lab/contacts_model.py` | The view model, every figure written out. |
| `lab/pages/contacts.html.j2`, `contacts.css` | The section. |

`measures.deals` and `measures.judge` are reused as they are. The abilities measured are chosen in
`base_measures.py`, which the contacts read rather than choosing again.

**No table changes.** The section reads `damage_taken` when the page is written: no schema version, no
`lab load`, no point spent. The script took 3.5 to 4.5 s for each Ula'tek night, where `lab night`
takes a little over one today.

## 11. Tests

Test first, at the three levels.

- **A contact**: two hits 0.5 s apart and just over; an ability with ticks beside direct hits, and one
  with ticks alone; a hit after the loss.
- **The cut**: an ability that hits everyone comes out even, whatever the lengths of our pulls. This
  is the test that would have caught the bias of §4. Then a kill shorter than our longest pull, a phase
  none of our pulls reached, and a boss that names no phase.
- **The identity**: contacts per 10 minutes × deaths per contact = deaths per 10 minutes, ours and the
  kills', on every row of the fixture.
- **Why**: one hit and several, on both sides of 20; a contact without a health reading; a death with
  no contact before it; a kill's contact at its weight; an ability read on its ticks.
- **Just before**: a hit at both ends of the 10 seconds, on another player and in another pull; a contact
  with nothing before it, and one with no maximum to divide by; a gap in either direction, the sixth
  ability, one under 1 %; the kills on both sides of 20, and none at all.
- **The mark, who and where**: each on both sides of its chance and of its size, one condition at a
  time; the same page twice from the same database.
- **The page**: no reference kill, no position, one phase, no ability to show, and the lab's page rules.
- **The names**: the measures file holds none, and the page none of another guild's.
- **End to end**, against the real API, on the pulls the lab's tests already fetch. The section adds no
  request, so nothing to their price: 209.35 points the last time, 160.85 and 48.50 over two runs. Run
  on 2026-12-24 with the owner's yes: §14.
- **Live**: our four nights, with §7's two tables filled in again from the built pages. A state that
  never occurs is a defect until it is explained.

## 12. What it does not say

- **Why a contact kills**, past its size, the player's health before it and what they had just taken (§6,
  since 2026-12-24). Their healing, their defensives, what the ability goes on taking over time, and
  other abilities' damage at the same moment are for later.
- **That a marked ability can be dodged.** Putrid Membrane is marked because we lose eggs, and nobody
  dodges it. The mark says that we take more, not what to do.
- **A cause.** The kills are other raids, chosen for their level, not for how they play.
- **Certainty.** At 10 %, about one row in ten passes the chance test by luck. The minimum size removes
  the small ones only. The minimum sizes and the 10 s of the tick rule were chosen on these four
  nights of two bosses, and a third boss may move them.
- **That a map always teaches something.** With few contacts or few pulls, one can be drawn by luck
  more often than one time in ten. In nights made up with no real difference, about one in five under
  some fifty contacts; and at four pulls, one in four at a contact a minute and one in seven at
  four a minute, against 7 % and none at fifteen pulls. The leanest map of our nights stands on 473
  contacts over 6 pulls.
- **That enough kills reached the phase.** Three kills near the night are asked for, not three in each
  phase. On our three nights all 50 reached every phase measured.
- **That a gap made only at the end of pulls is an artefact.** The third condition of §5 drops it either
  way.

## 13. Not in scope

- The boss page. The section starts on the night page, where the next night's work is decided.
- Zones and distances between players (§6.5 of the lab's design). Zones need drawing boss by boss.
- A change in contacts from one night to the next.
- A raid of varying size: contacts are the raid's, not a player's, as the `death.` measures are.

## 14. Outcome, 2026-12-24

The section is built, and was run on a copy of the lab's database for our four nights: no report
reloaded, no point spent. The owner accepted the section on the trial pages, §5's third condition
included. Their own four pages were then rewritten from the lab's database, byte for byte the trial ones.

### What it says of the real nights

The section's own files, beside 50 kills on each Ula'tek night:

| Night | Ability, phase | Contacts, ours / kills | Deaths per 100, ours / kills | Marked | Who | Map |
| --- | --- | --- | --- | --- | --- | --- |
| 16 December | Caustic Waves, P1 | 54.2 / 29.2 | 8.1 / 2.3 | yes | yes | no |
| | Blight Vein, P2 | 1,402.1 / 1,025.7 | 1.5 / under 0.1 | no | no | no |
| 17 December | Caustic Waves, P1 | 44.9 / 30.2 | 10.7 / 2.2 | yes | yes | no |
| | Putrid Membrane, P1 | 585.0 / 41.2 | 0.1 / 0 | yes | no | no |
| | Blight Vein, P2 | 1,142.3 / 941.1 | 0.6 / under 0.1 | no | no | yes |
| 21 December | Caustic Waves, P1 | 48.1 / 27.4 | 11.5 / 2.0 | yes | yes | no |
| | Putrid Membrane, P1 | 980.8 / 61.9 | 0.1 / 0 | yes | no | no |
| | Blight Vein, P2 | 1,058.8 / 1,001.2 | 1.7 / under 0.1 | no | no | yes |

Every figure is a little under §7's: a hit that took nothing is out. One mark went, Blight Vein's on
16 December, by §5's third condition. Caustic Waves hits us 1.5 to 1.9 times as often as the
kills on the three nights, and one of its hits kills 3.5 to 5.8 times as often.

| State | Rows |
| --- | --- |
| Marked | 5 |
| Not marked: falls at the third condition | 1 |
| Not marked: beyond chance, but under a quarter more, or fewer than the kills | 5 (2 and 3) |
| Not marked: chance | 10 |
| Who shown / not | 8 / 18 |
| Map drawn / not | 6 / 15 |
| Read on ticks | 4, all on Coiled Altar |
| No reference kill | 5, all on Coiled Altar |

On every row, contacts times deaths per contact give back the deaths « Ce qui bouge » writes. The kills'
deaths moved there by §8, by 0.3 at most; nothing else of the measures file did.

**What no real page reaches**, and tests alone hold: a map without a circle, fewer than six players hit
most, a chart with no bar or with a bar the kills have nothing for, a boss that names no phase, a night
with no ability to show, a phase no pull reached. Each asks for a shorter night or a leaner boss than
ours. The second half of §5's third condition finds nothing to cut on our nights either: none of our
stays in a phase outlasts the kills' median one.

A page takes 4 to 8 s to write for an Ula'tek night, over two runs, and 1.4 s for Coiled Altar's.

### Why we die of it, added the same day

Read on our five nights, the 23 December one included, from the lab's own database; no point spent, and no
measures file changed by a byte. Caustic Waves in P1, ours beside the 50 kills':

| Night | Kind | Share | Life taken | Already hurt | Deaths per 100 |
| --- | --- | --- | --- | --- | --- |
| 16 December | one hit | 86.6 / 91.4 | 46.1 / 43.6 | 20.9 / 10.0 | 3.9 / 0.6 |
| | several | 13.4 / 8.6 | 97.0 / 83.3 | 9.8 / 11.1 | 34.9 / 20.5 |
| 17 December | one hit | 86.7 / 91.5 | 45.3 / 43.2 | 22.9 / 11.2 | 5.6 / 0.6 |
| | several | 13.3 / 8.5 | 95.6 / 83.3 | 20.6 / 10.9 | 44.4 / 19.6 |
| 21 December | one hit | 88.2 / 91.4 | 46.9 / 43.8 | 19.6 / 8.6 | 5.0 / 0.6 |
| | several | 11.8 / 8.6 | 103.4 / 79.1 | 5.7 / 10.7 | 60.0 / 16.6 |
| 23 December | one hit | 85.9 / 91.2 | 46.5 / 43.8 | 19.4 / 9.9 | 5.0 / 0.6 |
| | several | 14.1 / 8.8 | 100.0 / 79.1 | 25.0 / 10.9 | 55.6 / 17.1 |

The hit of one wave takes from us about what it takes from the kills, and finds twice as many of us
already hurt, on every night. The kills' 0.6 rests on three deaths in all.

| State | Rows, of 32 |
| --- | --- |
| Read apart / together | 13 / 19, of which 4 on ticks |
| The kills' figures left out, too few contacts | 2 |
| No reference kill | 5, all on Coiled Altar |

**What no real night reaches**, and tests alone hold: an ability that touched nobody that night, one with no
health reading at all, and a death with no contact before it, of which there is none in 332 of ours and
58 of the kills'. Between 3 and 7 contacts in 100 of ours a night have no reading of the health before
them, and between 4 and 11 of the kills': the hits that shields took whole.

### What came just before, added the same day

Read on the same five nights, offline. Each measures file is the same as before but for the new `before`.
What the players had taken in the 10 seconds before a Caustic Wave in P1, ours beside the kills', in % of
a life:

| Night | From everything | Putrid Membrane | Noxious Shell |
| --- | --- | --- | --- |
| 16 December | 133.7 / 113.4 | 10.4 / 0.2 | 16.3 / 5.5 |
| 17 December | 125.7 / 115.7 | 6.0 / 0.2 | 12.0 / 5.6 |
| 21 December | 127.7 / 111.3 | 6.0 / 0.3 | 10.6 / 5.9 |
| 23 December | 138.8 / 114.3 | 9.8 / 0.3 | 11.5 / 5.4 |

These two open the list on every night: an egg that hatches, and an egg being carried. A second reading,
written apart from the module, gives the same totals and the same five abilities in the same order.

| State | Rows, of 32 |
| --- | --- |
| Beside the kills | 27: ours the higher total in 24, the kills' in 3, all three before Putrid Membrane |
| Beside the kills, the widest gap being something they take more of | 4 |
| No reference kill, ours alone | 5, all on Coiled Altar |
| Five abilities listed / fewer | 31 / 1, which lists two |
| The measured ability among them | 14 |

What players deal themselves, left out, is 0.9 % of what our players take on Ula'tek and 2.0 % of what
the kills' do. The reading adds about a second to a page.

**What no real night reaches**, and tests alone hold: the kills' side left out for too few contacts, an
ability the log does not name, no player's life in the log, and nothing at all worth a line.

### Where the build departs from this document

- The amendments above, in §3, §5 and §6.
- A contact is told apart on the pull's clock and belongs to the phase it opens in; the figures of §7 were
  counted phase by phase.
- The bars answer the pointer alone, as the waves' bars of the boss page do.
- `measures.json` also carries each row's measure key and ability id, whether it was read on ticks, and the
  chance behind a mark, so that a note's writer finds the row of a measure.
- A note already validated that quotes the kills' deaths in a phase its night never reached would now be
  refused, that figure being absent (§8). Neither of the two notes there today does.

### The end-to-end tests

`tests/e2e/test_lab_e2e.py`, 3 tests, all passed in one run on 2026-12-24, in 88 s. The hourly counter
moved by 193.42 points, beside the 194.39 the same three took cold on 2026-12-22: the section adds
nothing to their price. `test_lab_references_e2e.py`, 92.80 points the last time, was not run: it draws
one kill and writes the boss page, and the branch changes neither.

The two night pages they drew hold one pull each, so no ability killed often enough to be read. None
of our four nights reaches that state: the section is there and says so in one sentence.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `lab-contacts` plan (pull request #81): "Conflicts found"

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **A contact that crosses a change of phase (§3).** Two hits 0.3 s apart may land in two phases, and a phase may come back. A contact is counted on the time of the pull, and belongs to the phase it opens in. The design's figures were counted phase by phase; one of the 26 rows moves, Axegrinder in P2, from 132.7 to 130.1.
2. **« One block per ability » (§6) vs a phase no pull of the night reached.** The table keeps its line, with a dash for each figure, since « Ce qui bouge » has one too. There is no block: it would have nothing to show.
3. **« `measures.judge` reused as it is » (§10) vs three tests of the same rule.** Who and where are dealt over other things than a measure's parts, so they cannot call `judge`. Its rule on luck becomes a function, `measures.is_luck`, which all three call. No verdict changes.
4. **What the measures file says of a row (§9).** It also carries the measure's key and the ability's id, so that the note's writer finds the row of a measure, whether it was read on its ticks, and the chance behind a mark.
5. **A tooltip that answers the keyboard (readability design §6) vs up to eighteen bars a block.** The bars answer the pointer alone, as the waves' bars of the boss page do. A marked figure, an ability's name and a column's answer both.
6. **The order of the sections' backgrounds.** The section takes the plain background after « Pourquoi on wipe », and « Défensifs à chaque mort » the shaded one. Two shaded sections in a row keep the theme's line between them, as the eggs' and the method's do today.
7. **The end-to-end test vs « killed at least five times ».** One pull rarely has five deaths to one ability, so no ability is measured on it. The test asks for each ability that killed by its measure's key, as last night's note does.
