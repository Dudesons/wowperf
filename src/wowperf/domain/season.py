# ABOUTME: Season constants the API does not expose, as a pure value object.
# ABOUTME: Reading them off disk is an adapter's job; this file performs no I/O.

from wowperf.domain.base import Frozen


class SeasonData(Frozen):
    """Timer constants Blizzard retunes between seasons."""

    death_penalty_seconds: float
    death_penalty_seconds_high_key: float
    high_key_threshold: int

    def death_penalty(self, keystone_level: int) -> float:
        """Seconds a single death adds to the keystone timer at this level."""
        if keystone_level >= self.high_key_threshold:
            return self.death_penalty_seconds_high_key
        return self.death_penalty_seconds


class CooldownAbility(Frozen):
    """One ability on a cooldown, identified by its spell id.

    Shared by the defensive and throughput lists, which differ in what they mean
    rather than in what they hold.
    """

    ability_id: int
    name: str
    # Required, not defaulted: an ability whose cooldown is unknown has no honest
    # ceiling, and a default would let that travel silently into a printed number.
    cooldown_seconds: float
    charges: int = 1
    # Whether pressing it answers a heavy moment for the whole group, as a
    # raid-wide heal or damage reduction does. Marked by hand per ability in
    # the data files, because the lists hold abilities that answer no one but
    # their target (Power Infusion, Ironbark) beside ones that answer everyone.
    group: bool = False
    # Whether it reduces magic damage and no other. Pressed, it answers a heavy
    # moment like any other; ready, it is not held against the group, because
    # the damage read here carries no school and may have been physical.
    magic_only: bool = False

    @property
    def cast_ids(self) -> tuple[int, ...]:
        """Every id a press of it can be logged under, its own first."""
        return (self.ability_id,)


class DefensiveAbility(CooldownAbility):
    """One personal damage-reduction cooldown."""


class ExternalAbility(CooldownAbility):
    """One cooldown a player casts on someone else to keep them alive.

    `also_cast_as` holds the other ids the log gives a press of it: Lay on Hands is
    logged under one of two, by which its player has. One that answers for the group
    has none, since those who read a group cooldown match `ability_id` alone.

    `on_self` is whether its holder can cast it on themself, and `talent` the entry of
    the game's talent table that gives it, None where the file names none: the log of a
    fight shows a press, so only the talents taken tell a button never pressed from one
    never held.
    """

    also_cast_as: tuple[int, ...] = ()
    on_self: bool = False
    talent: int | None = None

    @property
    def cast_ids(self) -> tuple[int, ...]:
        """Every id a press of it can be logged under, its own first."""
        return (self.ability_id, *self.also_cast_as)


class Defensives(Frozen):
    """Personal damage-reduction cooldowns per class and specialisation.

    A tuple of pairs rather than a dict, so the model stays hashable and cannot
    be mutated through the field.

    `own_externals` are the externals each specialisation can cast on itself, which
    `with_own_externals` fills. They are read at a death alone (`at_death`): what
    could have saved the player is the question there, while an external kept for a
    teammate is no defensive left unpressed anywhere else.
    """

    entries: tuple[tuple[str, tuple[DefensiveAbility, ...]], ...] = ()
    own_externals: tuple[tuple[str, tuple[ExternalAbility, ...]], ...] = ()

    def for_spec(self, class_name: str, spec: str) -> tuple[DefensiveAbility, ...]:
        """The known defensive abilities for a class/spec, or `()` if the list has none."""
        wanted = f"{class_name}/{spec}"
        for key, abilities in self.entries:
            if key == wanted:
                return abilities
        return ()

    def at_death(
        self, class_name: str, spec: str
    ) -> tuple[DefensiveAbility | ExternalAbility, ...]:
        """What a player of a class/spec could press to save themself: their defensives, then
        the externals they can cast on themself."""
        wanted = f"{class_name}/{spec}"
        return (
            *self.for_spec(class_name, spec),
            *(ability for key, held in self.own_externals if key == wanted for ability in held),
        )


class Externals(Frozen):
    """Externals per class and specialisation, keyed like the defensives.

    Kept apart from the defensives because the question differs: a defensive
    is the dying player's own answer, an external is a teammate's, and the
    death card names the owner of every external so nobody reads "Ironbark
    ready" as a button the dying player could have pressed.
    """

    entries: tuple[tuple[str, tuple[ExternalAbility, ...]], ...] = ()

    def for_spec(self, class_name: str, spec: str) -> tuple[ExternalAbility, ...]:
        """The known externals for a class/spec, or `()` if the list has none."""
        wanted = f"{class_name}/{spec}"
        for key, abilities in self.entries:
            if key == wanted:
                return abilities
        return ()


def with_own_externals(defensives: Defensives, externals: Externals) -> Defensives:
    """The defensives, with the externals each specialisation can cast on itself beside them."""
    return defensives.model_copy(update={"own_externals": tuple(
        (key, tuple(ability for ability in held if ability.on_self))
        for key, held in externals.entries
    )})


class ConsumableCategory(Frozen):
    """Healing consumables that share one cooldown.

    The category is the unit of availability, not the item: drinking any id in
    it blocks every other id in it. That is what makes a rank-upgraded potion
    join a group rather than needing the analyser to learn a new cooldown.
    """

    name: str
    # Required for the same reason a defensive's is: a category whose cooldown is
    # unknown cannot say whether anything was available.
    cooldown_seconds: float
    ability_ids: tuple[int, ...] = ()
    # Whether the death-gated survival analysis should consider this category.
    # True for every healing category; a category the game excludes from that
    # question on its own terms (a damage potion sharing no cooldown with a
    # health potion) sets this false in the data file, so a future addition
    # gets the same treatment without a name check in code.
    survival: bool = True


class Consumables(Frozen):
    """Healing consumables by cooldown category."""

    categories: tuple[ConsumableCategory, ...] = ()

    def for_survival(self) -> tuple[ConsumableCategory, ...]:
        """Categories the death-gated survival analysis should consider.

        `categories` itself keeps returning everything -- the combat potion
        included -- because the comparison family reads every category
        regardless of whether it heals.
        """
        return tuple(category for category in self.categories if category.survival)


class ConsumableBuffs(Frozen):
    """Buff ability ids by consumable category, from the committed TOML file.

    A tuple of pairs rather than a mapping, like every other curated list here:
    the domain layer's values are frozen and hashable, and a dict is neither.
    """

    entries: tuple[tuple[str, tuple[int, ...]], ...] = ()
    labels: tuple[tuple[str, str], ...] = ()
    """How each category reads after "carried", where the bare name will not do.

    "a flask" and "an augment rune" take an article; "food" is a mass noun and
    takes none, so "carried a food" is what a rule derived from the spelling
    produces and it is wrong. No rule can know that from the letters, so the
    phrasing is data rather than a guess.
    """

    def categories(self) -> tuple[str, ...]:
        return tuple(name for name, _ in self.entries)

    def ids_for(self, category: str) -> tuple[int, ...]:
        """The ability ids in this category, or `()` if the list has none."""
        for name, ability_ids in self.entries:
            if name == category:
                return ability_ids
        return ()

    def label_for(self, category: str) -> str:
        """The category as a title spells it, falling back to the bare name."""
        for name, label in self.labels:
            if name == category:
                return label
        return category


class SlotNames(Frozen):
    """Equipment slot names by slot index, read off icon filenames and dated.

    A tuple of pairs rather than a mapping, like every other curated list
    here: the domain layer's values are frozen and hashable, and a dict is
    neither. Two slots -- 3 and 17 -- were never identified and carry no
    entry; `name_for` falls back to the raw index for those rather than
    guessing at a name the source data does not support.
    """

    entries: tuple[tuple[int, str], ...] = ()

    def name_for(self, slot: int) -> str:
        for index, name in self.entries:
            if index == slot:
                return name
        return f"slot {slot}"

    def is_ambiguous(self, slot: int) -> bool:
        """Whether another slot in this table carries the same name.

        The two ring slots share "ring" and the two trinket slots share
        "trinket": a title built from the name alone would then read
        byte-identical for two different slots. A caller that finds this true
        needs to disambiguate its own text; this makes no attempt to, since
        which ring is "left" and which is "right" is not something the
        measurement this table comes from can answer.
        """
        name = self.name_for(slot)
        return sum(1 for _, other_name in self.entries if other_name == name) > 1


class SelfResurrections(Frozen):
    """Spells a dead player casts to bring themselves back.

    A player who returns without a resurrect event either released or cast one
    of these; the list is what tells the two apart. Empty when the log itself
    records a self-resurrection as a resurrect event, in which case nothing
    here is consulted.
    """

    ability_ids: tuple[int, ...] = ()


class Roles(Frozen):
    """Which specialisations tank and which heal, as "Class/Spec" entries.

    Empty by default, so a caller without the data file treats everyone as
    damage — the direction that produces a finding rather than silence.
    """

    tanks: tuple[str, ...] = ()
    healers: tuple[str, ...] = ()

    def role_of(self, class_name: str, spec: str) -> str:
        key = f"{class_name}/{spec}"
        if key in self.tanks:
            return "tank"
        if key in self.healers:
            return "healer"
        return "damage"


class ThroughputCooldowns(Frozen):
    """Throughput cooldowns per class and specialisation.

    Held apart from the defensive list rather than merged into it: the two ask
    opposite questions of the same shape of data. A defensive unpressed while
    dying is a loss; a throughput cooldown unpressed on a trivial pack is
    correct play, and only the pulls that mattered make it a question.
    """

    entries: tuple[tuple[str, tuple[CooldownAbility, ...]], ...] = ()

    def for_spec(self, class_name: str, spec: str) -> tuple[CooldownAbility, ...]:
        """The known throughput cooldowns for a class/spec, or `()` if none are listed."""
        wanted = f"{class_name}/{spec}"
        for key, abilities in self.entries:
            if key == wanted:
                return abilities
        return ()
