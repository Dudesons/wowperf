# ABOUTME: The page of a boss we never pulled: how the kills nearest our level kill it.
# ABOUTME: Pure: the level section's tables without our column, and the raid cooldowns' moments.

from collections.abc import Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.boss_model import (
    PHASE_FLOOR_MS,
    Level,
    LevelRows,
    build_kills_level,
)
from wowperf.lab.comparable import Origin
from wowperf.lab.cooldown_moments import (
    Answer,
    Moment,
    Pull,
    answer_of,
    moments_of,
    openings_of,
    phase_name,
)
from wowperf.lab.cooldown_rows import KillCooldowns
from wowperf.lab.cooldowns_model import NAMED, SpellTip, tips_of
from wowperf.lab.death_classes import CLASS_ORDER, DeathClass
from wowperf.lab.figures import clock, seconds_text, share
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.raid_words import Spell, highest_first, spell_of
from wowperf.lab.spell_facts import Mob, MobFacts, SpellFacts, mob_tips, spell_tips
from wowperf.lab.spell_facts import Spell as KillingSpell


class PreparedRows(Frozen):
    """What the page reads of a boss we never pulled at the difficulty: the kills chosen around
    the point `origin` says we started from, their rows, and what the log says of the spells and
    the monsters over those kills. `reads_falls` is whether one was read under a rule that reads
    falls, and `draw` the command that draws the kills nearest the point."""

    encounter_id: int
    boss: str
    difficulty: int
    size: int
    origin: Origin
    draw: str
    level: LevelRows
    reads_falls: bool
    cooldowns: KillCooldowns
    spells: tuple[SpellFacts, ...] = ()
    mobs: tuple[MobFacts, ...] = ()
    glossary: Glossary = NO_GLOSSARY


class Answered(Frozen):
    """The share of a column's kills that answer a moment, in percent of those that reached its
    phase, `kills`; None where none did."""

    percent: int | None
    kills: int


class Pressed(Frozen):
    """A raid cooldown, and the share of the kills nearest us that press it in a moment."""

    spell: Spell
    percent: int


class PreparedMoment(Frozen):
    """One moment most of the kills answer with a raid cooldown, on the pull's clock. `phase` is
    None on a boss that names none, `cells` go by column, and `pressed` holds the cooldowns the
    most kills press, those first."""

    phase: str | None
    turn: int
    start: str
    end: str
    cells: tuple[Answered, ...]
    pressed: tuple[Pressed, ...]


class PreparedPage(Frozen):
    """The page. `level` holds the tables of the boss page's section on the kills, without our
    column, and `floor` how long a phase lasts at least to count its damage. `classes` are the
    classes of death a legend shows, each explained once, and `draw` the command the method
    names."""

    encounter_id: int
    boss: str
    difficulty: int
    size: int
    origin: Origin
    draw: str
    level: Level
    reads_falls: bool
    floor: str
    moments: tuple[PreparedMoment, ...]
    raid_spells: tuple[SpellTip, ...]
    classes: tuple[DeathClass, ...]
    spells: dict[int, KillingSpell]
    mobs: dict[int, Mob]
    reviewed: str | None


def _answered(answer: Answer) -> Answered:
    return Answered(percent=share(answer.answering, answer.kills), kills=answer.kills)


def _pressed(answer: Answer, cooldowns: KillCooldowns) -> tuple[Pressed, ...]:
    most = highest_first(answer.pressing, cooldowns.names)
    return tuple(
        Pressed(spell=spell_of(ability_id, cooldowns), percent=percent)
        for ability_id, times in most[:NAMED]
        if (percent := share(times, answer.kills)) is not None
    )


def _moments(
    rows: PreparedRows, phases: dict[int, str]
) -> tuple[PreparedMoment, ...]:
    """Each moment, over the kills nearest us then over the fastest of them. Where the moments
    are is read on the first alone, by the rule the night page reads its own by."""
    kills = rows.cooldowns.pulls
    quick = {(kill.report_code, kill.fight_id) for kill in rows.level.kills if kill.fastest}
    fastest = [pull for pull in kills if pull.key in quick]
    opens = openings_of(kills)

    def drawn(moment: Moment, groups: Sequence[Sequence[Pull]]) -> PreparedMoment:
        stage, opens_ms = moment.stage, opens[moment.stage]
        answers = [answer_of(group, moment) for group in groups]
        return PreparedMoment(
            phase=None if stage.phase_id is None else phase_name(stage.phase_id, phases),
            turn=stage.turn,
            start=clock(opens_ms + moment.from_ms), end=clock(opens_ms + moment.to_ms),
            cells=tuple(_answered(each) for each in answers),
            pressed=_pressed(answers[0], rows.cooldowns),
        )

    return tuple(drawn(moment, (kills, fastest)) for moment in moments_of(kills))


def build_prepared_page(rows: PreparedRows) -> PreparedPage:
    level = build_kills_level(rows.level, rows.reads_falls)
    phases = {
        line.phase.phase_id: line.phase.name for line in level.tempo
        if line.phase.phase_id is not None and line.phase.name is not None
    }
    moments = _moments(rows, phases)
    deaths = () if level.deaths is None else level.deaths.killers
    legend = () if level.deaths is None else level.deaths.legend
    shown = {found.death_class for found in legend}
    mobs = {
        **{kind.game_id: kind.name for kind in level.adds},
        **{target.game_id: target.name for table in level.damage for target in table.targets},
    }
    return PreparedPage(
        encounter_id=rows.encounter_id,
        boss=rows.boss,
        difficulty=rows.difficulty,
        size=rows.size,
        origin=rows.origin,
        draw=rows.draw,
        level=level,
        reads_falls=rows.reads_falls,
        floor=seconds_text(PHASE_FLOOR_MS),
        moments=moments,
        raid_spells=tips_of(
            {each.spell.ability_id: each.spell for row in moments for each in row.pressed},
            rows.cooldowns,
        ),
        classes=tuple(each for each in CLASS_ORDER if each in shown),
        spells=spell_tips(
            {
                line.ability_id: line.ability for line in deaths
                if line.ability_id is not None and line.ability is not None
            },
            rows.spells,
            ((death.killing_ability_id, death.death_class) for death in rows.level.deaths),
            rows.glossary,
        ),
        mobs=mob_tips(mobs, rows.mobs, rows.glossary),
        reviewed=rows.glossary.reviewed,
    )
