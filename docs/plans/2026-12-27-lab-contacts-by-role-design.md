# The raid lab's contacts by role: who takes the hits we take too often?

**Status:** approved by the repository owner on 2026-12-27, on two previews of the night page of
23 December with the table added: the second drew §4's rule for standing apart, and he kept it.
Built: pull request #159. §12 says what its plan settled and what our nights gave.

**Extends:** `docs/plans/2026-12-23-lab-contacts-design.md`, called *the contacts design* below.
Its contact (§3), its kills read at our moments (§4) and its mark (§5) are used as they are.

**Amends:** the contacts design's §5, where a row of the table now names roles; its §6, where
« Sur qui » opens on the roles; its §9, the measures file.

## 1. The question

« Trop touchés, ou pas assez solides ? » says how often an ability hits the raid, beside the kills
of other guilds near our level. It does not say whom it hits. « Sur qui » names up to six of our
players, and only where they take clearly more than the others: six names do not say « the damage
dealers », and the kills have no names to set beside them.

On 2026-12-27 the owner asked whether gear and consumables explain why the kills survive better.
They do not, by a hand reading of the raw store. What that reading left was who is hit: on Caustic
Waves our damage dealers are hit about twice as often as the kills', and our tanks and healers as
often as theirs.

A role is the one grouping both sides have. Split by it, the section answers three things the
total cannot:

- whether an excess is the whole raid's or one role's;
- whether a total that is not marked hides a role that is hit far more;
- which role dies of the hit.

It knows no boss, as the rest of the section.

## 2. Decisions taken with the owner, 2026-12-27

- The split is by role, inside each ability's block of the contacts' section, and was shown on a
  preview before this document.
- The table of the section names, beside an ability, the roles that stand apart (§5). The other
  choice was to keep the roles inside the blocks alone; he kept the mention.
- A role is named there only where it stands apart from the rest of the raid (§4), and not
  wherever it is marked. He kept that rule on a second preview, where it left Blight Vein and
  Putrid Membrane with no role named.
- It describes and does not judge, as « Sur qui » already does.
- **No floor on a role's mark.** A role hit fewer than 20 times in the night can be marked and
  stand apart, wherever the chance test passes it. He chose it after this document was first
  merged, on the case §10 gives: our healers on Melee, marked on three nights of seven with 7, 11
  and 12 contacts. The other choice asked 20 of our contacts of a role before it could be marked,
  as its deaths for a hundred do, and would have left those three unsaid.
- **No role is named on an ability the kills never take** (§4). The rule as first written named
  the three roles at once there. He confirmed that it names none, on the plan's pull request.

## 3. A role's contacts

**The role** is the one the lab's `players` table gives the player in that pull: tank, healer or
damage. A player who changes specialisation between two pulls counts under each pull's own role.

**The contacts, the deaths and the cut are the contacts design's.** A role's contacts are the
ability's contacts on the players of that role, and its deaths the ability's deaths among them. A
kill's contact still counts for the share of our pulls that were still in the phase at that moment:
the cut is the raid's, and no role has one of its own.

**The figures**, ours beside the kills':

| Figure | Reads |
| --- | --- |
| Fois touchés, pour 10 min | the role's contacts for ten minutes of the phase, all its players together |
| Morts pour 100 fois touchés | the role's deaths to the ability, for a hundred of its contacts |

The contacts of the three roles add up to the ability's row in the table above them. That is why
they are the role's, and not a player's of that role: the reader sees at once what part of an
excess each role carries.

**A role's deaths for a hundred contacts** are given where that side has at least 20 contacts on
the role, a kill's weighed by its share: the floor the block « Pourquoi on en meurt » already
asks of the kills, asked here of both sides. Split in three, a row would otherwise read 100 where one healer was hit once and died of it.
The ability's own row keeps its figure however few, as today.

**A player with no role** in the `players` table counts in a fourth row, « Rôle inconnu », drawn
only where it holds a contact or a death that counts, so that the rows' deaths add up as their
contacts do: a kill's contact after our last pull was over counts for nothing, and draws no row.
There is none at this boss, ours or the kills'.

## 4. The mark, and standing apart

**A role is marked** by the contacts design's own rule, read on that role's contacts alone: chance
does not explain the gap with the same role in the kills, we take at least a quarter more, and
both still hold without the last 5 s of each of our stays in the phase and with each moment
counted on both sides for the share of the other still there. The cut of that second reading is
the raid's too.

**A role stands apart** where it is marked and its ratio to the kills is at least half as large
again as the ratio of the two other roles together:

    ours(role) × kills(rest) ≥ 1.5 × ours(rest) × kills(role)

The rest is the ability's row less the role. Written as a product, the rule needs no division: a
role the kills never take a hit on stands apart as soon as it is marked. So does a role that
takes the ability alone, where the rest holds no contact on either side: both products are then
nothing, and an ability one role alone takes is that role's.

**No role stands apart on an ability the kills never take.** Both products are nothing there for
every role, and the rule as written would name the three: every role of ours is above theirs in
the same way, which is the case the rule exists to leave unsaid. So the left product must be
more than nothing, unless the rest of our raid takes none of it either. The plan's first build
and a review of it found the case, and the owner confirmed the rule on 2026-12-27 (§2); the
other reading names the three roles. It does not occur on our seven nights, where the kills take
every measured ability.

**Why a second rule.** Three rows are three tests, and a mark alone says too little:

- Putrid Membrane is marked on every night, and so are its three roles: the whole raid takes it,
  and naming three roles says nothing the ability's own mark does not.
- Blight Vein on 23 December is not marked. Its three roles take 1.22 to 1.29 times the kills',
  and the healers alone are marked. A mention « healers » beside it would point at a role that is
  hit as the two others are.
- Melee on 23 December is not marked either: the tanks take nearly all of it, as often as the
  kills' tanks. Our damage dealers take it 4.8 times as often as the kills', and that is the case
  the split is for.

Standing apart keeps the third and drops the first two.

**1.5 is a choice, not a measurement.** On our seven nights it falls in a gap: where a role is
marked, its ratio against the rest is 1.24 or less on 29 rows and 1.53 or more on 21 (§7).

**No mark on a role's deaths**, for the reason the contacts design gives: a kill is a pull where
few die.

**No mark for a role hit less than the kills'**, as for an ability.

## 5. On the page

**« Sur qui »** now opens every block, in this order:

1. One sentence, then the table of roles: a row per role, Tanks, Soigneurs, DPS as
   `kit.role_label` names them, with the two figures of §3 on each side. A marked role carries the
   dot the ability's row carries, with a tooltip of its own that states the rule and the chance,
   pre-rendered as the others are. The badge is `dérivé`.
2. The players hit most, where they are uneven, as today and by today's rule. Where they are not,
   the sentence that says so stays.

The sentence says that the three rows make the row of the table above, what the dot means, and
that it describes and does not judge: a tank stands where the boss strikes.

**The table of the section** names, beside an ability, the roles that stand apart: « trop sur :
DPS ». Nothing is written where none does.

**A block is open** where the ability is marked, where a map is drawn, or where a role stands
apart. Without the third, the block of Melee would stay folded on the night it has most to say.

**Without reference kills**, the roles' table keeps our side alone, nothing is marked and no role
stands apart, as for the rest of the section. **A night that is not over** marks no role and
names none either, as it marks no ability: the page of a night being followed gives the figures
alone.

**The method** under the section gains one line: what a role is, that the kills' roles are read at
our moments like the rest, and the two rules of §4.

**What the first preview showed differently.** It named a role beside an ability as soon as the
role was marked, so it read « trop sur : soigneurs » beside Blight Vein and three roles beside
Putrid Membrane. A looser rule, proposed in words with it, would still have named the healers
there. The second preview drew the rule of §4, and it is the one the owner kept.

## 6. The measures file and the note

Each entry of `contacts` in `<code>-<encounter>.measures.json` gains `roles`: one item per role
that the page draws, with `role`, `contacts`, `kills_contacts`, `deaths`, `kills_deaths` as the
page writes them, `marked`, its `chance`, and `apart`. It names no player.

A note still cannot quote these figures. The `drafting-a-lab-note` skill gains a paragraph:

- say on whom, « surtout les DPS », only where the role stands `apart`;
- a role that is marked and not apart does not stand out from the others: say nothing of it;
- where one role stands apart on an ability that is not marked, the point is that role's and not
  the raid's;
- never call it a fault. A role of two players is close to naming them, and one of them may stand
  there on purpose: the raid's own choices come before the figure.

`.claude/rules/lab.md` gains the clause that `contacts.py` also splits each ability's contacts by
the role of the player hit.

## 7. What it gives on real nights

Measured on 2026-12-27 by a throwaway script that calls the lab's own `read_ability_contacts`,
`read_lived`, `cut_at`, `pooled`, `_where_we_take_more` and `_at_shared_moments`, on our seven
Mythic Ula'tek nights, each beside its 50 kills. Exploratory until the built section finds these
figures again, or says why not. Read with no role, the script gives the figures the real pages
write, on the three nights checked: Caustic Waves on 17, 21 and 23 December, Blight Vein on the
last.

**23 December**, contacts for ten minutes of the phase, ours / kills:

| Ability, phase | Tanks | Healers | Damage | Ability marked | Stand apart |
| --- | --- | --- | --- | --- | --- |
| Caustic Waves, P1 | 9.4 / 10.0 | 4.8 / 4.4 | 24.3 / 11.5 | yes | damage |
| Melee, P1 | 212.7 / 235.3 | 3.6 / 0.6 | 39.5 / 8.2 | no | healers, damage |
| Blight Vein, P2 | 120.1 / 95.8 | 232.2 / 180.2 | 765.0 / 628.9 | no | none |
| Spectral Coils, P1 | 26.0 / 25.6 | 51.9 / 51.6 | 180.4 / 179.6 | no | none |
| Mephitic Thrash, P1 | 15.4 / 14.9 | 30.8 / 30.3 | 107.2 / 105.5 | no | none |
| Putrid Membrane, P1 | 76.5 / 6.8 | 151.0 / 14.0 | 506.7 / 47.4 | yes | none |

On Caustic Waves that night, 17.4 of a hundred contacts kill a damage dealer of ours, against 2.7
in the kills, and 9.4 a healer, against 2.6.

**Across the seven nights**, 9 to 23 December:

| Ability | Role | Ours / kills, each night in order | Apart |
| --- | --- | --- | --- |
| Caustic Waves, P1 | damage | 43.9 / 8.4, 32.2 / 9.4, 39.7 / 8.9, 32.2 / 12.9, 27.8 / 13.6, 31.9 / 12.5, 24.3 / 11.5 | 7 of 7 |
| Caustic Waves, P1 | tanks | 13.4 / 5.3, 11.3 / 7.7, 14.7 / 9.0, 16.3 / 10.3, 12.6 / 10.6, 11.4 / 9.4, 9.4 / 10.0 | never; marked on the first 4 |
| Melee, P1 | damage | 97.7 / 7.3, 81.6 / 6.6, 35.0 / 6.3, 20.2 / 8.0, 15.0 / 8.3, 35.3 / 7.7, 39.5 / 8.2 | 7 of 7 |

Melee is marked as an ability on the first of those nights alone.

**How often each state occurred**, over 47 rows of ability and night, 141 of role:

| State | Rows |
| --- | --- |
| Role marked: tanks / healers / damage | 11 / 18 / 21 of 47 each |
| Role apart: tanks / healers / damage | 0 / 7 / 14 |
| Ability marked, a role apart | 8: Caustic Waves on 7 nights, Melee on 1 |
| Ability marked, its three roles marked, none apart | 7: Putrid Membrane on 7 nights |
| Ability not marked, a role apart | 8: Melee on 6 nights, Noxious Shell on 2 |
| Ability not marked, one role marked, none apart | 2: Blight Vein on 2 nights |
| Ability not marked, no role marked | 22 |
| Role with under 20 of our contacts in the night | 6 of 141 |
| … marked among them, and apart | 3, and the same 3: healers on Melee on three nights, with 7, 11 and 12 contacts |
| Role with under 20 contacts in the kills, at our moments | 10 of 141 |

**A state that never occurs: a tank standing apart.** Tanks are marked on 11 rows, 7 of them
Putrid Membrane's, and stand apart on none. It is what the rule should give on this boss, where
tanks take what tanks take in the kills, and it is not proof that the state can be reached: the
build's tests must reach it on a fixture, and its live run must say whether another boss does.

**The role's total against a player's.** A kill that plays five healers has more healers to hit.
Here nearly every pull has two tanks, four healers and fourteen damage dealers: all of ours but
eleven of 21 December, played with thirteen damage dealers, and all the kills but one with three
tanks. Read for one player of the role, the ratio to the kills moves by 2.2 % at most, over the
rows where the role takes a contact or more for ten minutes, so the totals of §3 stand. A raid whose make-up is far from the kills' would move it more (§9).

## 8. Where the code goes

| Piece | Gains |
| --- | --- |
| `lab/contact_rows.py` | the role of each player of our pulls and of the chosen kills, from `players`, handed to `read_ability` beside the rosters |
| `lab/contacts.py` | a role's contacts, its two rates on each side, its mark and whether it stands apart: §3 and §4. Pure. `AbilityContacts` carries them |
| `lab/contacts_model.py` | the rows of the roles' table, every figure written out; the roles a row of the section names; a block open where one stands apart; `roles` on `ContactRow`, which the measures file writes |
| `lab/pages/contacts.html.j2` | the roles' table in « Sur qui », the mention in the section's table, the dot's tooltip, the method's line |
| `.claude/skills/drafting-a-lab-note/SKILL.md`, `.claude/rules/lab.md` | §6 |

`_where_we_take_more` and `_at_shared_moments` are used as they are: a role's reading hands them
that role's contacts and the raid's own time in the phase.

**No table changes.** `players.role` is already stored: no schema version, no `lab load`, no point
spent. The section runs its chance test three more times for each ability. In the hand script
the four readings, the three roles' and the raid's, took 4.6 s over the seven nights together.
In the build, `lab night` wrote the seven pages in 119 s, on a machine other sessions shared. The
plan's trial, on the same nights, took 107.0 s with the roles and 104.9 s without: 2 % more, which is
within what a second run moves.

## 9. Tests

Test first, at the three levels. Players of the fixtures carry the sanctioned names.

- **The sum**: the roles' contacts add up to the ability's, ours and the kills', and their deaths
  to its deaths, on every row of the fixture.
- **The cut is the raid's**: an ability that hits everyone at set moments comes out even for each
  role, whatever the lengths of our pulls, and with a role that dies early.
- **The mark by role**: each of its three conditions on both sides, one at a time, on one role
  while the two others are even.
- **Apart**: on both sides of 1.5; the three roles marked alike, none apart; one role marked on an
  ability that is not; a role the kills never take a hit on; a tank apart.
- **The floor**: a role's deaths for a hundred on both sides of 20 contacts, ours and the kills'
  weighed; the ability's own row unchanged by it.
- **The role**: a player who changes role between two pulls; a player with no role, and the fourth
  row drawn then and only then.
- **The page**: a block opened by a role apart alone; the mention beside the ability and none
  where no role is apart; no reference kill; the lab's page rules.
- **The names**: the measures file holds none, and `roles` names no player.
- **The same page twice** from the same database.
- **Live**: our nights, with §7's tables filled in again from the built pages, and how often each
  state occurred. A state that never occurs is a defect until it is explained.
- **End to end**: the section adds no request, so nothing to the price of the lab's live tests;
  they run on the owner's word.

## 10. What it does not say

- **Why a role is hit more.** Nothing here says why our damage dealers take a wave or a swing
  that the kills' do not: where they stand and what they were doing is for the placement views
  and the raider's page.
- **That a role is at fault.** A tank is there to be struck, and a player may take a hit on
  purpose. The raid leader knows; the page does not.
- **Melee from ranged.** The log gives a role, not a range: the damage dealers are read together.
- **Certainty.** At 10 %, about one row in ten passes the chance test by luck, and there are now
  three more rows for each ability. Standing apart removes the marks that follow the raid's own;
  it does not remove luck.
- **That the roles are made up alike.** The totals compare our tanks, healers and damage dealers
  with the kills' whatever their numbers. On these nights that moves a ratio by 2.2 % at most; a
  raid of another make-up would need the figure for one player.
- **That a small count means something.** A role hit a handful of times in a night can be marked
  and stand apart: our healers on Melee are, on three nights of seven, with 7, 11 and 12 contacts
  in the night where the kills' healers take 1.5 to 2.8 at our moments (§7). The chance test
  passes them, at 1 or 2 %. The owner chose to keep them (§2): a role's mark asks no floor of
  20 contacts, which its deaths for a hundred do ask. Read such a mark as the test's word on a
  handful of hits, not as a habit of the role.
- **A cause of death.** A role's deaths for a hundred contacts carry no mark and no verdict.

## 11. Not in scope

- The raider's page and the boss page. The split starts on the night page.
- A split by class or specialisation: too few players in each to say anything on one night.
- What each role had up when the hit landed. The hand reading of 2026-12-27 saw a gap on the
  tanks' own defensives during Caustic Waves; it is a question for the peaks and the death cards,
  and another design if the owner wants it.
- A change in a role's contacts from one night to the next.

## 12. What its plans settled

Its plan, `lab-contacts-by-role`, was built whole in a throwaway copy before it was written, then
built from its own blocks in the repository: pull request #159.

**Where the design was silent or wrong.** The sections above were corrected with the plan; this is
what changed and why.

1. **No floor on a role's mark.** The owner chose it on 2026-12-27 (§2).
2. **A role that takes the ability alone stands apart once marked** (§4): the rest holds no contact
   on either side, and all of the excess is that role's.
3. **The fourth row is drawn for a death too** (§3): a player with no role can die of the ability's
   lasting damage with no contact of their own, and the rows' deaths would no longer add up.
4. **A night that is not over marks no role and names none** (§5), as it marks no ability.
5. **The badge `dérivé` is on each column of the roles' table** (§5), as on the section's table. The
   heading « Sur qui » keeps none.
6. **The three more chance tests cost nothing a reader would notice** (§8).
7. **Two of §9's tests existed already**: that the measures file names no player, and that the same
   page comes out twice. The first now reads the roles too, and the second's reading carries them.
8. **No role stands apart on an ability the kills never take** (§4): as first written, the product
   named the three at once. The owner confirmed the rule on 2026-12-27 (§2).
9. **A fourth row that would hold nothing is not drawn** (§3): a kill's contact after our last pull
   was over counts for nothing at our moments.
10. **The page states the rule and no more.** A tooltip said that the other roles were nearly as far
    above the kills, which the rule does not show, and « Sur qui » read as hit more than the other
    roles, where our healers are named on Melee with a sixtieth of the tanks' contacts. Both now
    compare the role's ratio to the kills with that of the other roles together.

**Choices the design does not make.**

- **`_read_players` reads every compared pull in one query**, and asks for a name only where the pull
  is ours: a role is all that is read of another guild's player. No test can hold that, since nothing
  shows it, so do not simplify the query back.
- **The rule was built before the reader handed it a role**, so that every task ended green. Nothing
  of that is left in the code.
- **A tally's count is `times`**: `count` is a tuple's own method.
- **A tooltip's id** is `tip-hot-<measure>-<role>`, `unknown` for the fourth row, and the mention's is
  `tip-h-role-apart`, written only where a role stands apart.
- **One rule of style**, `.ct table+.note`, keeps the sentence under the roles' table off it.

**What our seven Mythic nights gave**, 9 to 23 December, written by the built command from a copy of
the database, each beside its 50 kills. The figures are §7's again, night by night, and so are the
states, over 47 rows of ability and night:

| State | Times |
| --- | --- |
| The ability is marked, and a role stands apart | 8 |
| The ability is marked, its three roles are too, none apart | 7 |
| The ability is marked, fewer than three roles are, none apart | 0 |
| The ability is not marked, and a role stands apart | 8 |
| The ability is not marked, a role is, none apart | 2 |
| The ability is not marked, and no role is | 22 |

| Role | Rows | Marked | Apart | Our deaths for a hundred withheld | The kills' withheld |
| --- | --- | --- | --- | --- | --- |
| Tanks | 47 | 11 | 0 | 1 | 1 |
| Soigneurs | 47 | 18 | 7 | 5 | 9 |
| DPS | 47 | 21 | 14 | 0 | 0 |
| Rôle inconnu | 0 | | | | |

**Our three nights at two other bosses**, 7 to 10 December, reach a state the seven do not: no kill
near us. Their 15 rows of ability and night give our side alone, with no role marked and none named.
Neither boss needed anything of its own, and one of them names no phase.

**Four states never occur on any of our ten nights, and tests alone reach them:**

- **A tank apart.** Where our tanks take more than the kills' tanks, the rest of the raid does too.
  Another boss may show one: its nights need kills beside them first.
- **The fourth row.** The lab knows every specialisation in these logs, ours and the kills'.
- **An ability the kills never take while our roles are marked on it.** The kills take every measured
  ability of the seven nights at our moments.
- **A night that is not over.** Each of them is. The page of a night being followed is the one place
  it occurs, and the next raid is in January 2027.
