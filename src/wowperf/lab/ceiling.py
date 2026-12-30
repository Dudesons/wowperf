# ABOUTME: What one pull should cost to fetch whole: another guild's kill, and one of ours.
# ABOUTME: Read before a pull is fetched, to leave out one that does not fit under a ceiling.

POINTS_A_MINUTE = 6.0
"""What another guild's kill costs to fetch whole, by the minute it lasts: just above 5.9, 58
points for 9:51 at Ula'tek, and 5.4, 28 for 5:12 on average over ten kills of Kith'ix, both
measured in December 2026, before its players' details were asked for."""

POINTS_FOR_DETAILS = 2.0
"""What the players' details of one pull cost, whatever its length: `PlayerDetails`, 2.00 a
call (wcl-api skill, `references/cost.md`)."""


OUR_PULL_POINTS = 70.0
"""What a pull of ours should cost to fetch whole, whatever its length: no run measured it, and
it is a sum of measures rounded up. 60.93 points a pull over a Mythic night of 30 wipes on
2026-12-23, an aura table a player and a healing window a death included; 4.9 a pull for the
buffs and the debuffs on enemies, added since and measured on 2026-12-26; about 1 for the
casters' places, added since too (wcl-api skill, `references/cost.md` and `references/auras.md`).
A pull with many deaths costs more and a short one with none less, and a kill's buffs ran to
three times a wipe's."""


def estimate(duration_ms: float) -> float:
    """The points another guild's kill of this length should cost to fetch whole."""
    return duration_ms / 60_000 * POINTS_A_MINUTE + POINTS_FOR_DETAILS
