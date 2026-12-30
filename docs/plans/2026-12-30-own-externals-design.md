# A player's own externals at their death, and the spells no list held

**Status:** asked for by the repository owner on 2026-12-30, who noticed that Lay on Hands was shown
nowhere to the paladin who holds it, and approved the three points of §1 the same day, to be built at
once in one pull request. That pull request holds this design and its build; there was no plan beside it.
**Area:** the hand-kept lists under `data/`, what a death says its player still had, and `audit-data`.

## 1. What was missing

1. **A player's own externals.** `data/externals.toml` holds what a player casts on a teammate, and a
   death lists those of the teammates alone. A paladin who dies with Lay on Hands ready, which heals them as well as
   anyone, saw no line about it. It had one until 2026-09-07, when Lay on Hands and Ironbark left the
   defensives for the externals (`2026-09-07-death-recap-design.md` §3.3).
2. **Spells no list held.** The lists are written by hand, and nothing said what they lack.
3. **The way to see it.** `audit-data` checked that each entry is cast. It never said that a button is
   pressed and is on no list.

Measured on 2026-12-30 over 411 raid pulls of the lab's base, 238 of them ours. Our Retribution paladins
cast Lay on Hands on themselves 45 times of 48, and died 103 times before the loss with its talent, 96 of
them without having pressed it in the pull.

## 2. A player's own externals

An external marked `on_self = true` in `data/externals.toml` can be cast by its holder on themself. Eight
are: Lay on Hands, Blessing of Protection, Blessing of Spellwarding, Guardian Spirit, Ironbark, Life
Cocoon, Time Dilation and Pain Suppression. Blessing of Sacrifice is not: the logs hold no cast of it on
its caster. The others are cast on their own holder between one press in ten and four in five.

**They are read at a death, and nowhere else.** `Defensives.at_death` gives a specialisation's own
defensives, then its own externals; `Defensives.for_spec` stays the defensives alone. Read by the first:
the death card, the finding on defensives ready at a death and the one that adds it up over a boss's
pulls, and the states the lab stores at each death. Read by the second: the ceiling ("used n of a
possible m times"), « Prêts au pic ? », the presses on a raider's page and both timelines. An external
kept for a teammate is no misuse, and a heal of ten minutes is not what a player is expected to press at
every peak. On a timeline a row with the presses on oneself alone would read « pas posé sur ce pull » in a
pull where the button saved somebody. At a death the question is only what could still have been pressed.

Two rules differ from a defensive's:

- **A press on somebody else spends it.** It is then on cooldown for its holder. It is pressed, held or
  faded only when it was cast on themself, or on no one in particular.
- **Every id it is logged under counts**, `also_cast_as` included.

**Forbearance is not modelled.** Divine Shield, Lay on Hands and Blessing of Protection each forbid the others
for a while, and a card can read one of them ready then. It was possible at 6 of those 96 deaths. The
night page's method line says so.

## 3. A talent taken is a button held

A button never pressed in the pull read "never seen", since a talent not taken looks the same. For a
cooldown of ten minutes that is nearly every death. The lab holds the talents of every player, so it
knows: `talent` in `data/externals.toml` is the entry of the game's talent table that gives the ability,
and `availability_at` takes the talents each player had. One whose talent was taken is judged like one
that was pressed: ready, or not judged where its cooldown may carry over from the pull before.

It is read for the teammates' externals too. One paladin's Lay on Hands would else be ready on their own card and
never seen on the card of the player who died beside them.

Whoever cast one of these abilities in a pull whose talents are held, 644 times a player, a pull and an id,
had the talent named here. Pain Suppression alone had no such caster to check it by.
Protection's two blessings name none: they share one cooldown, so each would read ready after the other
was pressed. The core has no talents of a raid without one more request, so it still reads those as never
seen, and the findings, the lab's included, still name only what was pressed in the log.

## 4. The spells added

Each cooldown was read in the game's own data, build 12.1.7.71586 of the live game, as SimulationCraft
dumps it (2026-12-29), and each id is the one the logs of the lab's base cast.

| Spell | Specialisation | Id | Cooldown | List |
| --- | --- | --- | --- | --- |
| Celestial Infusion | Brewmaster | 1241059 | 90 s | defensives |
| Sentinel | Protection Paladin | 389539 | 120 s | defensives |
| Blessing of Spellwarding | Protection Paladin | 204018 | 300 s | externals |
| Time Skip | Augmentation | 404977 | 180 s | throughput |
| Grimoire: Imp Lord | Demonology | 1276452 | 120 s | throughput |
| Reaper's Mark | Frost Death Knight | 439843 | 45 s | throughput |
| Goremaw's Bite | Subtlety | 426591 | 45 s | throughput |
| Nature's Swiftness | Restoration Shaman | 378081 | 60 s | throughput |

Left out, and why: Moonlight Chakram has no cooldown of its own in that data. Zephyr covers the nearest
allies only, and is cast on no one in particular: it would read as pressed on a dying player it never reached.

## 5. What the audit says

Under the lab's base, `audit-data` also prints what each specialisation presses and no list holds: an
ability with the rhythm of a cooldown, whose two nearest presses are at least 45 s apart once the 2 % of
the shortest gaps are left out, pressed by at least five players. 45 s is the floor
`data/throughput_cooldowns.toml` gives itself. Left out: what three classes or more cast, which are
racials, trinkets and potions; and what bears the name of an entry of that specialisation, which the
checks above already report.

It is a list to read, not a list of faults: most of it is utility, a grip, a totem or a movement spell,
which no list is for: 127 lines on the base of 2026-12-30. It says nothing of a spell whose cooldown is
under 45 s or often cut short, as Celestial Infusion's is, nor of one never pressed twice in a pull.

## 6. What it changes in the lab

The states at each death are stored at load, so the schema goes to version 12, and `lab load --all`
rebuilds the base from the raw store. The share of deaths with a defensive ready goes up for paladins and
healers, on every night at once.

Measured on our eight nights, 238 pulls and 928 counted deaths, loaded into a base apart before and after:

| At the counted deaths | Before | After |
| --- | --- | --- |
| Deaths with a defensive of their own ready | 238 (25.6 %) | 350 (37.7 %) |
| of which Retribution paladins, of 103 | 21 | 103 |
| of which Restoration druids, of 41 | 5 | 24 |
| Teammates' externals ready | 1177 | 5265 |
| Teammates' externals never seen | 8681 | 4476 |

A player's own externals read ready 243 times, on cooldown 16, not judged 9, never seen 8 (Protection's two
blessings) and pressed 2. None read held or faded: nobody of ours died within ten seconds of an Ironbark or a
Blessing of Protection of their own. Sentinel read on cooldown 5 times and held 2, and Celestial Infusion never came
up, since we have no Brewmaster. A Retribution paladin now has something ready at every death, so that share says
nothing of how they play, and the names of what was ready do.
