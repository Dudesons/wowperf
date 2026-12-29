# ABOUTME: The talents that keep their player alive by themselves, from data/lab/cheat_deaths.toml.
# ABOUTME: And when each triggered in a pull, read from what the log then puts on the player. Pure.

from collections.abc import Collection, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, NamedTuple

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.bands import BuffBand, pair_buffs
from wowperf.lab.boss_data import (
    BossDataError,
    check_ids,
    check_verified,
    milliseconds,
    read_document,
    require,
)

CHEAT_DEATHS_PATH = DATA_DIR / "lab" / "cheat_deaths.toml"

FIELDS = ("verified", "talents")
TALENT_FIELDS = ("name", "class", "talent", "recharge_seconds")
TRIGGERS = ("debuff", "buff")
EFFECTS = ("effect_debuff", "effect_buff")

EFFECT_FROM_MS, EFFECT_TO_MS = -300, 1_500
"""When its effect starts, from the instant it triggers. The two are written at the same instant
or nearly, in either order; the effect of a later trigger is minutes away."""


class CheatDeath(Frozen):
    """One of these talents. `spec` is None where every specialisation of the class can take it.
    `trigger_id` is what the log puts on the player as it triggers, and `effect_id` what it then
    does, None where the log does not show it."""

    spell_id: int
    name: str
    class_name: str
    spec: str | None
    talent_id: int
    trigger_id: int
    trigger_is_buff: bool
    effect_id: int | None
    effect_is_buff: bool
    recharge_ms: int

    def is_open_to(self, class_name: str | None, spec: str | None) -> bool:
        """Whether a player of this class and specialisation can take it."""
        return class_name == self.class_name and self.spec in (None, spec)


TRIGGERED, QUIET, UNTAKEN = "triggered", "quiet", "untaken"
"""What is said of a cheat death at a death: it triggered before it in the pull, it did not
though the player had the talent, or they did not have it. Never that it was ready: the log does
not say why one that did not trigger did not, nor what a talent takes off its recharge."""


def state_at(
    each: CheatDeath, has_triggered: bool, talents: Collection[int] | None
) -> str | None:
    """The state of `each` for a player with these talent entries, None where the log gives none
    of them. One that triggered was taken, whatever the log says of the talents."""
    if has_triggered:
        return TRIGGERED
    if talents is None:
        return None
    return QUIET if each.talent_id in talents else UNTAKEN


class Trigger(NamedTuple):
    """One time a cheat death saved its player, in the log's own milliseconds. `effect_end_ms`
    is None where the log shows no effect."""

    actor_id: int
    spell_id: int
    at_ms: int
    effect_end_ms: int | None


def art_of(listed: Iterable[CheatDeath], icons: Mapping[int, str]) -> dict[int, str]:
    """The art of each talent by its spell id, among `icons` by ability id: its own, or that of
    what the log shows of it, since a talent nobody casts is often in no log."""
    return {
        each.spell_id: found
        for each in listed
        if (found := next(
            (icons[one] for one in (each.spell_id, each.effect_id, each.trigger_id)
             if one is not None and one in icons), None,
        ))
    }


def debuff_filter(listed: Sequence[CheatDeath]) -> str:
    """The server-side filter of the players' debuffs: the triggers and the effects that are one.
    It is part of the request, so that a change of those ids asks every pull again."""
    ids = {each.trigger_id for each in listed if not each.trigger_is_buff} | {
        each.effect_id for each in listed if each.effect_id is not None and not each.effect_is_buff
    }
    return f"ability.id in ({', '.join(str(ability) for ability in sorted(ids))})"


def _bands(
    events: Iterable[Mapping[str, Any]], ids: set[int], start_ms: int, end_ms: int
) -> list[BuffBand]:
    """The bands of these ids. A debuff on a player is written as a buff is, under other words."""
    wanted = (
        {**event, "type": str(event["type"]).replace("debuff", "buff")}
        for event in events
        if event.get("abilityGameID") in ids
    )
    return list(pair_buffs(wanted, start_ms, end_ms)[0])


def read_triggers(
    listed: Sequence[CheatDeath],
    debuffs: Iterable[Mapping[str, Any]],
    buffs: Iterable[Mapping[str, Any]],
    start_ms: int,
    end_ms: int,
) -> tuple[Trigger, ...]:
    """Every trigger of a pull from `start_ms` to `end_ms`, in the order of the log. A band on
    before the pull takes the pull's start: it triggered earlier, and is no trigger of this one."""
    ids = {each.trigger_id for each in listed} | {
        each.effect_id for each in listed if each.effect_id is not None
    }
    kept = {
        True: _bands(buffs, ids, start_ms, end_ms), False: _bands(debuffs, ids, start_ms, end_ms)
    }
    found = []
    for each in listed:
        for band in kept[each.trigger_is_buff]:
            if band.ability_id != each.trigger_id or band.start_ms <= start_ms:
                continue
            effect = next(
                (
                    one.end_ms
                    for one in kept[each.effect_is_buff]
                    if one.ability_id == each.effect_id and one.target_id == band.target_id
                    and EFFECT_FROM_MS <= one.start_ms - band.start_ms <= EFFECT_TO_MS
                ),
                None,
            )
            found.append(Trigger(band.target_id, each.spell_id, band.start_ms, effect))
    return tuple(sorted(found, key=lambda one: (one.at_ms, one.actor_id, one.spell_id)))


def _one_of(where: str, table: dict[str, Any], fields: tuple[str, str]) -> str | None:
    """The one of these fields the table holds, or None for neither."""
    held = [field for field in fields if field in table]
    if len(held) > 1:
        raise BossDataError(f"{where} has both {fields[0]} and {fields[1]}, and the log shows one")
    check_ids(where, table, tuple(held))
    return held[0] if held else None


def _text(where: str, table: dict[str, Any], field: str) -> str:
    text = table[field]
    if not isinstance(text, str) or not text.strip():
        raise BossDataError(f"{where}: {field} must be a name, not {text!r}")
    return text


def _cheat_death(where: str, key: str, table: Any) -> CheatDeath:
    if not key.isdecimal() or str(int(key)) != key:
        raise BossDataError(f"{where} must be keyed by a spell id, a whole number")
    if not isinstance(table, dict):
        raise BossDataError(f"{where} must be a table, not {table!r}")
    require(where, table, TALENT_FIELDS)
    unread = set(table) - {*TALENT_FIELDS, "spec", *TRIGGERS, *EFFECTS}
    if unread:
        raise BossDataError(f"{where}: {', '.join(sorted(unread))} is read by nothing")
    check_ids(where, table, ("talent",))
    trigger = _one_of(where, table, TRIGGERS)
    if trigger is None:
        raise BossDataError(f"{where} has neither debuff nor buff, so nothing says it triggered")
    effect = _one_of(where, table, EFFECTS)
    return CheatDeath(
        spell_id=int(key),
        name=_text(where, table, "name"),
        class_name=_text(where, table, "class"),
        spec=_text(where, table, "spec") if "spec" in table else None,
        talent_id=table["talent"],
        trigger_id=table[trigger],
        trigger_is_buff=trigger == "buff",
        effect_id=None if effect is None else table[effect],
        effect_is_buff=effect == "effect_buff",
        recharge_ms=milliseconds(where, table, "recharge_seconds"),
    )


def load_cheat_deaths(path: Path | None = None) -> tuple[CheatDeath, ...]:
    """The talents `path` holds, or `CHEAT_DEATHS_PATH` as it stands at the call. The lab ships
    that file, so its absence is an installation at fault."""
    source = CHEAT_DEATHS_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No cheat deaths at {source}")
    document = read_document(source)
    require(str(source), document, FIELDS)
    check_verified(str(source), document)
    for name in document:
        if name not in FIELDS:
            raise BossDataError(
                f"{source}: {name} is read by nothing; the file holds {', '.join(FIELDS)}"
            )
    talents = document["talents"]
    if not isinstance(talents, dict) or not talents:
        raise BossDataError(f"{source}: talents must be a table of one talent or more")
    return tuple(
        _cheat_death(f"{source}, [talents.{key}]", key, table) for key, table in talents.items()
    )
