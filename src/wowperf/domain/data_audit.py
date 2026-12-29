# ABOUTME: Checks the hand-maintained ability data against the ability ids real logs cast.
# ABOUTME: An entry never cast, whose name the logs cast under another id, reads as a wrong id.

from collections.abc import Mapping, Sequence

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
