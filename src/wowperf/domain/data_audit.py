# ABOUTME: Checks the hand-maintained ability data against the ability ids real logs cast.
# ABOUTME: An entry never cast, whose name the logs cast under another id, reads as a wrong id.

from collections.abc import Collection, Mapping, Sequence

from wowperf.domain.base import Frozen


class AuditEntry(Frozen):
    """One ability as a data file lists it: which file, which specialisation, which id."""

    file: str
    spec: str
    ability_id: int
    name: str
    also_cast_as: tuple[int, ...] = ()

    @property
    def cast_ids(self) -> frozenset[int]:
        return frozenset((self.ability_id, *self.also_cast_as))


class NeverCast(Frozen):
    """One entry no cast row carries, and the same-named ids the logs did cast.

    `cast_as` pairs each such id with how many cast rows carry it, most cast
    first and the lowest id on a tie. Empty means the logs never cast that name
    under any id -- which a talent nobody took explains as well as a wrong id,
    so the audit reports it and does not guess between the two.
    """

    entry: AuditEntry
    cast_as: tuple[tuple[int, int], ...] = ()


class OtherIds(Frozen):
    """One entry its specialisation does cast, `casts` times, and the same-named ids it casts as
    well. A button that repeats itself under another id reads the same as a press the entry
    misses, so the audit reports it and does not guess between the two."""

    entry: AuditEntry
    casts: int
    cast_as: tuple[tuple[int, int], ...]


class Pressed(Frozen):
    """How the players of one specialisation press one ability. `gap_seconds` is the time between
    two presses of one player in one pull, the shortest 2 % left out, to a tenth: None where
    nobody pressed it twice in a pull. `classes` counts the classes that cast it at all."""

    spec: str
    ability_id: int
    name: str | None
    presses: int
    players: int
    gap_seconds: float | None
    classes: int


LEAST_GAP_SECONDS = 45.0
"""The shortest rhythm that reads as a cooldown, and the shortest base cooldown
`data/throughput_cooldowns.toml` holds."""

LEAST_PLAYERS = 5
"""Below that, a rhythm is one player's habit."""

SHARED_CLASSES = 3
"""What that many classes cast is no class's button: a racial, a trinket or an item."""


class SpecAudit(Frozen):
    """The entries read against the casts of their own specialisation alone. `unseen` names the
    specialisations nobody played, whose entries are not judged."""

    never: tuple[NeverCast, ...] = ()
    others: tuple[OtherIds, ...] = ()
    unseen: tuple[str, ...] = ()


def _cast_as(
    entry: AuditEntry, casts: Mapping[int, int], named: Mapping[str, frozenset[int]]
) -> tuple[tuple[int, int], ...]:
    """The ids of the entry's name that are cast and are none of its own, most cast first."""
    others = named.get(entry.name.casefold(), frozenset()) - entry.cast_ids
    return tuple(sorted(
        ((other, casts[other]) for other in others if casts.get(other, 0)),
        key=lambda pair: (-pair[1], pair[0]),
    ))


def _times(entry: AuditEntry, casts: Mapping[int, int]) -> int:
    return sum(casts.get(ability_id, 0) for ability_id in entry.cast_ids)


def never_cast(
    entries: Sequence[AuditEntry],
    casts: Mapping[int, int],
    named: Mapping[str, frozenset[int]],
) -> tuple[NeverCast, ...]:
    """Every entry none of whose ids a cast row carries, in the order the entries came.

    `casts` counts cast rows by ability id. `named` maps a case-folded ability
    name to every id a report's ability table gives that name. An id a table
    names but no row casts is not offered as a replacement: a table lists what
    a report mentions, and only a cast row says what a press logs.
    """
    return tuple(
        NeverCast(entry=entry, cast_as=_cast_as(entry, casts, named))
        for entry in entries if not _times(entry, casts)
    )


def by_spec(
    entries: Sequence[AuditEntry],
    casts: Mapping[str, Mapping[int, int]],
    named: Mapping[str, frozenset[int]],
) -> SpecAudit:
    """Each entry against what the players of its own specialisation cast: over every player
    together, one specialisation's casts hide that another logs the same button apart.

    `casts` counts cast rows by ability id for each specialisation somebody played, one who cast
    nothing included, keyed as the data files key it.
    """
    never: list[NeverCast] = []
    others: list[OtherIds] = []
    for entry in entries:
        if entry.spec not in casts:
            continue
        own = casts[entry.spec]
        cast_as, times = _cast_as(entry, own, named), _times(entry, own)
        if not times:
            never.append(NeverCast(entry=entry, cast_as=cast_as))
        elif cast_as:
            others.append(OtherIds(entry=entry, casts=times, cast_as=cast_as))
    unseen = dict.fromkeys(entry.spec for entry in entries if entry.spec not in casts)
    return SpecAudit(never=tuple(never), others=tuple(others), unseen=tuple(unseen))


def unlisted(
    entries: Sequence[AuditEntry],
    pressed: Sequence[Pressed],
    consumables: Collection[int] = (),
) -> tuple[Pressed, ...]:
    """What a specialisation presses on the rhythm of a cooldown and none of its entries names,
    in the order given. One an entry names under another id is for the checks above.

    Most of it belongs on no list, a grip or a movement spell among them: it is a list to read.
    A button whose cooldown is often cut short has no such rhythm, and is missed.
    """
    ids = {(entry.spec, ability_id) for entry in entries for ability_id in entry.cast_ids}
    names = {(entry.spec, entry.name.casefold()) for entry in entries}
    return tuple(
        one for one in pressed
        if one.gap_seconds is not None and one.gap_seconds >= LEAST_GAP_SECONDS
        and one.players >= LEAST_PLAYERS and one.classes < SHARED_CLASSES
        and one.ability_id not in consumables
        and (one.spec, one.ability_id) not in ids
        and (one.spec, (one.name or "").casefold()) not in names
    )


def _ids_text(cast_as: Sequence[tuple[int, int]]) -> str:
    return ", ".join(f"{other} x{count}" for other, count in cast_as)


def audit_lines(entries: Sequence[AuditEntry], found: Sequence[NeverCast]) -> tuple[str, ...]:
    """The audit as the command prints it: one heading per file, one line per entry never cast."""
    lines: list[str] = []
    for file in dict.fromkeys(entry.file for entry in entries):
        total = sum(entry.file == file for entry in entries)
        missing = [one for one in found if one.entry.file == file]
        lines.append(f"{file}: {len(missing)} of {total} entries never cast")
        for one in missing:
            entry = one.entry
            where = f"  {entry.spec}  {entry.name}  {entry.ability_id}"
            if one.cast_as:
                lines.append(f"{where}: never cast; the logs cast it as {_ids_text(one.cast_as)}")
            else:
                lines.append(f"{where}: {NEVER_AT_ALL}")
    return tuple(lines)


NEVER_AT_ALL = "never cast, under this or any other id of that name"


def spec_lines(found: SpecAudit) -> tuple[str, ...]:
    """The audit by specialisation as the command prints it."""

    def entries(count: int) -> str:
        return f"by specialisation: {count} {'entry' if count == 1 else 'entries'}"

    def where(entry: AuditEntry) -> str:
        return f"  {entry.file}  {entry.spec}  {entry.name}  {entry.ability_id}"

    lines = [f"{entries(len(found.never))} never cast by the players of theirs"]
    lines += [
        f"{where(one.entry)}: never cast; they cast it as {_ids_text(one.cast_as)}"
        if one.cast_as else f"{where(one.entry)}: {NEVER_AT_ALL}"
        for one in found.never
    ]
    lines.append(f"{entries(len(found.others))} cast under another id as well")
    lines += [
        f"{where(one.entry)} x{one.casts}: also cast as {_ids_text(one.cast_as)}"
        for one in found.others
    ]
    if found.unseen:
        lines.append(f"by specialisation: nobody played {', '.join(found.unseen)}")
    return tuple(lines)


def unlisted_lines(found: Sequence[Pressed]) -> tuple[str, ...]:
    """What no list holds as the command prints it."""
    buttons = "1 button" if len(found) == 1 else f"{len(found)} buttons"
    return (
        f"on no list: {buttons} pressed at least {LEAST_GAP_SECONDS:.0f} s apart by "
        f"{LEAST_PLAYERS} players or more",
        *(
            f"  {one.spec}  {one.name or 'unnamed'}  {one.ability_id} x{one.presses}: "
            f"{one.players} players, {one.gap_seconds:.1f} s apart"
            for one in found
        ),
    )
