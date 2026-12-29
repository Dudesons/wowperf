# ABOUTME: The start of the pull as the two pages draw it: who had a combat potion on already.
# ABOUTME: Pure: every figure written out; the templates word them, in French.

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.measures import Part, PullKey, Unit, pooled, value_text
from wowperf.lab.nights import Night
from wowperf.lab.player_measures import MIN_PEERS, Alive, Seat
from wowperf.lab.prepull import DAMAGE, OPENING_MS, Start, Starter, share_before
from wowperf.lab.prepull_rows import NightPrepull
from wowperf.lab.readings import AmongReading, key_of, measure_of, read_among

ROLES = (DAMAGE, "tank", "healer")
"""The roles with a line, in the page's order."""

NAMED_ROLES = (DAMAGE, "tank")
"""Those whose players have a row: few healers drink one in the kills either."""


class PrepullRules(Frozen):
    """The block's rule, as the pages state it."""

    opening_seconds: int


PREPULL_RULES = PrepullRules(opening_seconds=OPENING_MS // 1000)


class RoleShare(Frozen):
    """The starts of one role on one side: `share` had a potion on, out of `starts`."""

    share: str
    starts: int


class RoleRow(Frozen):
    """One role's line. `shares` follow the view's sides, None where nobody of it was read."""

    role: str
    shares: tuple[RoleShare | None, ...]


class PlayerStarts(Frozen):
    """A player's starts on the page's night: the three counts make `pulls`."""

    player: str
    server: str | None
    role: str
    before: int
    late: int
    neither: int
    pulls: int


class PrepullView(Frozen):
    """The night page's block. `sides` are the nights, then the near kills as None where some
    were read, `kills` of them. `short` and `unread` count the night's pulls left out."""

    sides: tuple[Night | None, ...]
    roles: tuple[RoleRow, ...]
    players: tuple[PlayerStarts, ...]
    kills: int
    short: int
    unread: int


NO_PREPULL = PrepullView(sides=(), roles=(), players=(), kills=0, short=0, unread=0)


class OwnStart(Frozen):
    """The raider's starts on the page's night, over the `pulls` that were read, and their share
    beside the peers added up, None under `MIN_PEERS` of them."""

    before: int
    late: int
    neither: int
    pulls: int
    share: AmongReading


def _share(starts: Collection[Start]) -> RoleShare | None:
    """None where there is no start to share out."""
    value = pooled(Unit.PERCENT, [share_before(starts)])
    if value is None:
        return None
    return RoleShare(share=value_text(Unit.PERCENT, value), starts=len(starts))


def _players(starters: Iterable[Starter]) -> tuple[PlayerStarts, ...]:
    """A row per player and role, the damage dealers first, and in a role those who start with a
    potion the least often."""
    counts: dict[tuple[str, str | None, str], Counter[Start]] = defaultdict(Counter)
    for each in starters:
        if each.role in NAMED_ROLES:
            counts[each.name, each.server, each.role][each.start] += 1
    rows = [
        PlayerStarts(
            player=name, server=server, role=role, before=count[Start.BEFORE],
            late=count[Start.LATE], neither=count[Start.NEITHER], pulls=count.total(),
        )
        for (name, server, role), count in counts.items()
    ]
    return tuple(sorted(
        rows,
        key=lambda row: (
            ROLES.index(row.role), row.before / row.pulls, -row.neither, row.player,
            row.server or "",
        ),
    ))


def build_prepull(prepull: NightPrepull) -> PrepullView:
    """The block, with nothing to draw where no pull of the page's night was read."""
    tonight = prepull.nights[-1].report_code
    codes = {night.report_code for night in prepull.nights}
    of_night: dict[str | None, list[Starter]] = defaultdict(list)
    for each in prepull.starters:
        code = each.seat[0]
        of_night[code if code in codes else None].append(each)
    if not of_night[tonight]:
        return NO_PREPULL.model_copy(
            update={"short": prepull.short, "unread": prepull.unread}
        )
    sides: tuple[Night | None, ...] = (*prepull.nights, *((None,) if prepull.kills else ()))

    def shares(role: str) -> tuple[RoleShare | None, ...]:
        return tuple(
            _share([
                each.start
                for each in of_night[None if side is None else side.report_code]
                if each.role == role
            ])
            for side in sides
        )

    return PrepullView(
        sides=sides,
        roles=tuple(
            row for role in ROLES
            if any((row := RoleRow(role=role, shares=shares(role))).shares)
        ),
        players=_players(of_night[tonight]), kills=prepull.kills, short=prepull.short,
        unread=prepull.unread,
    )


def build_own_start(
    ours: Sequence[Alive], peers: Sequence[Alive], starts: Mapping[Seat, Start],
    nights: Sequence[Night],
) -> OwnStart | None:
    """The raider's starts, `nights` being the page's columns, its night last; None where none of
    that night's pulls was read."""
    tonight = Counter(
        starts[each.seat] for each in ours
        if each.seat[0] == nights[-1].report_code and each.seat in starts
    )
    if not tonight:
        return None
    parts: dict[PullKey, Part] = {
        (each.seat[0], each.seat[1]): share_before([starts[each.seat]])
        for each in ours if each.seat in starts
    }
    theirs = [starts[each.seat] for each in peers if each.seat in starts]
    return OwnStart(
        before=tonight[Start.BEFORE], late=tonight[Start.LATE],
        neither=tonight[Start.NEITHER], pulls=tonight.total(),
        share=read_among(
            measure_of(
                key_of("prepull"), "Pulls partis avec une potion active", Unit.PERCENT, parts
            ),
            nights, (),
            (share_before(theirs), len(theirs)) if len(theirs) >= MIN_PEERS else None,
        ),
    )
