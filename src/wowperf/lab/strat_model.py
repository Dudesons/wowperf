# ABOUTME: A night against a strategy as its page draws it: a card by circle, a row by reminder.
# ABOUTME: Pure: every figure written out; the template words them, in French.

from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from enum import StrEnum
from statistics import median

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.lab.figures import clock, length_text, percent_text, tenths_text
from wowperf.lab.gathers import Gathers
from wowperf.lab.nights import Night
from wowperf.lab.plan_lines import APART, Answer, Outcome, tally_of
from wowperf.lab.plan_model import Count, OutcomeCount, off_text, outcomes_missed
from wowperf.lab.player_rows import Raider
from wowperf.lab.strat import DAY, Kind, Meeting, Player, When
from wowperf.lab.strat_moments import EDGE_YARDS, NEAR_CAST_MS, Landing, Presence, Shared, Stood
from wowperf.lab.strat_reminders import Buttons, Unread
from wowperf.lab.strat_rows import PullReading, StrategyReading


class StratRules(Frozen):
    """The rules of a circle, as the page states them."""

    near_seconds: int
    edge_yards: str


STRAT_RULES = StratRules(
    near_seconds=NEAR_CAST_MS // 1000, edge_yards=tenths_text(EDGE_YARDS).removesuffix(",0")
)


class NamedSpell(Frozen):
    """A spell over its tooltip: an enemy's, or a button of the raid, which alone has a base
    cooldown."""

    tip_id: str
    name: str
    icon: str | None
    sentence: str | None
    recharges: tuple[str, ...] = ()


class SpellWords(Frozen):
    """What the page writes a spell with: the names and the art the logs give, and the sentences
    held on the boss's and on the players' own."""

    names: Mapping[int, str]
    icons: Mapping[int, str]
    boss: Mapping[int, str]
    players: Mapping[int, str]


class Hour(Frozen):
    """A moment of the strategy. `clock` is on the pull's own, and None where it counts from the
    first cast of `zero`, `seconds` after its end, or before it."""

    clock: str | None
    seconds: str | None = None
    is_before: bool = False
    zero: NamedSpell | None = None


class PlayerRow(Frozen):
    """Where one player was over the pulls that drew a side. `off` is how far outside the circle
    they stood when they were elsewhere, in yards, the median over the pulls that say it."""

    name: str
    inside: int
    edge: int
    elsewhere: int
    off: str | None
    dead: int
    unknown: int
    absent: int


class Group(Frozen):
    """The players of one side who were to be in, or out: a row for each who was not always so,
    the names of those who were on every pull, and of those who were in none."""

    rows: tuple[PlayerRow, ...]
    always: tuple[str, ...]
    missing: tuple[str, ...]
    is_out: bool


class SideTable(Frozen):
    """One side of a circle, and what it asks of whom."""

    name: str
    pulls: int
    groups: tuple[Group, ...]


class Fault(Frozen):
    """A player who was not where the strategy puts them on one pull. `is_in` where they stood in
    a circle they were to leave."""

    name: str
    presence: Presence
    off: str | None
    is_in: bool = False


class LandingRow(Frozen):
    """One circle on one pull. `expected` counts those who were in the pull, and `absent` names the
    others. `shared` is how many the blow says stood in it, and `is_most`
    that it counts no further."""

    attempt: int
    kill: bool
    clock: str
    side: str
    held: bool | None
    inside: int
    expected: int
    absent: tuple[str, ...]
    faults: tuple[Fault, ...]
    others: tuple[str, ...]
    shared: int | None
    is_most: bool
    is_doubtful: bool


class Told(StrEnum):
    """What a boss's blow says of a circle, beside the places."""

    COUNT = "count"
    WHO = "who"


class MeetingCard(Frozen):
    """One circle over the night. `inside` is how many of the players expected were in place, the
    median over the pulls, and `expected` the median of those who were in the pull. `held` counts
    the pulls where everyone was in place and `unsaid` those where a place is missing to say it;
    `uncast` those that outlived the hour with no cast near it, and `doubtful` those where the
    blow and the places disagree."""

    rank: int
    name: str
    is_gather: bool
    hour: Hour
    spell: NamedSpell
    radius: str | None
    around_caster: bool
    told: Told | None
    landed: int
    inside: str | None
    expected: str | None
    held: int
    unsaid: int
    uncast: int
    doubtful: int
    has_sides: bool
    sides: tuple[SideTable, ...]
    pulls: tuple[LandingRow, ...]


class NoCard(StrEnum):
    """Why a circle has no card."""

    NO_SPELL = "no_spell"
    NO_PLACE = "no_place"
    UNREACHED = "unreached"


class LeftOut(Frozen):
    name: str
    hour: Hour
    why: NoCard


class ReminderRow(Frozen):
    """One reminder over the night, with what it did when it was not on time. `never` is always
    false: the page does not say that a player never touched the button."""

    hour: Hour
    spell: NamedSpell
    player: str
    count: Count
    missed: tuple[OutcomeCount, ...]
    is_rare: bool
    never: bool = False


class MissedReminder(Frozen):
    hour: Hour
    spell: NamedSpell
    player: str
    outcome: Outcome
    off: str | None


class ReminderPull(Frozen):
    """The reminders of one pull: how many were on time, and each that was not."""

    attempt: int
    kill: bool
    count: Count
    missed: tuple[MissedReminder, ...]


class UnreadReminder(Frozen):
    hour: Hour
    player: str | None
    text: str
    why: Unread


class StratPage(Frozen):
    """The page. `is_after` says that the strategy was written after the night, which was then not
    held to it."""

    report_code: str
    boss: str
    difficulty: int
    night: Night
    written: str
    is_after: bool
    pulls: int
    cards: tuple[MeetingCard, ...]
    left_out: tuple[LeftOut, ...]
    reminders: tuple[ReminderRow, ...]
    total: Count
    share: str | None
    reminder_pulls: tuple[ReminderPull, ...]
    unread: tuple[UnreadReminder, ...]
    spells: tuple[NamedSpell, ...]

    @property
    def landed(self) -> int:
        return sum(card.landed for card in self.cards)

    @property
    def held(self) -> int:
        return sum(card.held for card in self.cards)


class _Writer:
    """Writes a strategy's spells, hours and players, keeping each spell written."""

    def __init__(
        self, words: SpellWords, buttons: Buttons, raiders: Iterable[Raider]
    ) -> None:
        self._words, self._buttons = words, buttons
        self._raiders = tuple(raiders)
        self._icons = CdnIcons(dict(words.icons))
        self.written: dict[str, NamedSpell] = {}

    def _keep(self, spell: NamedSpell) -> NamedSpell:
        return self.written.setdefault(spell.tip_id, spell)

    def enemy_spell(self, spell: int) -> NamedSpell:
        return self._keep(NamedSpell(
            tip_id=f"tip-boss-{spell}", name=self._words.names.get(spell, f"sort {spell}"),
            icon=self._icons.url(spell), sentence=self._words.boss.get(spell),
        ))

    def button(self, ability_id: int) -> NamedSpell:
        seconds = sorted({
            each.cooldown_seconds for _, abilities in self._buttons.held.entries
            for each in abilities if each.ability_id == ability_id
        })
        return self._keep(NamedSpell(
            tip_id=f"tip-button-{ability_id}", name=self._buttons.names[ability_id],
            icon=self._icons.url(ability_id), sentence=self._words.players.get(ability_id),
            recharges=tuple(map(length_text, seconds)),
        ))

    def hour(self, when: When) -> Hour:
        if when.zero is None:
            return Hour(clock=clock(when.after_ms))
        return Hour(
            clock=None, seconds=tenths_text(abs(when.after_ms) / 1000).removesuffix(",0"),
            is_before=when.after_ms < 0, zero=self.enemy_spell(when.zero),
        )

    def player(self, player: Player) -> str:
        """The character of the player the night saw, or the first the strategy names."""
        return next(
            (name for name in player if any(raider.is_called(name) for raider in self._raiders)),
            player[0],
        )


def _player_row(name: str, stood: Sequence[Stood]) -> PlayerRow:
    def times(presence: Presence) -> int:
        return sum(each.presence is presence for each in stood)

    off = [
        each.off_yards for each in stood
        if each.presence is Presence.ELSEWHERE and each.off_yards is not None
    ]
    return PlayerRow(
        name=name, inside=times(Presence.INSIDE), edge=times(Presence.EDGE),
        elsewhere=times(Presence.ELSEWHERE), off=tenths_text(median(off)) if off else None,
        dead=times(Presence.DEAD), unknown=times(Presence.UNKNOWN), absent=times(Presence.ABSENT),
    )


IN_PLACE = {Presence.INSIDE, Presence.EDGE}


def _faults(landing: Landing, writer: _Writer) -> tuple[Fault, ...]:
    return (
        *(
            Fault(
                name=writer.player(player), presence=each.presence,
                off=None if each.off_yards is None else tenths_text(each.off_yards),
            )
            for player, each in landing.stood.items()
            if each.presence not in (*IN_PLACE, Presence.ABSENT)
        ),
        *(
            Fault(name=writer.player(player), presence=each.presence, off=None, is_in=True)
            for player, each in landing.banned.items() if each.presence is Presence.INSIDE
        ),
    )


def _landing_row(
    pull: PullReading, landing: Landing, roster: Mapping[int, Raider], writer: _Writer
) -> LandingRow:
    shared: Shared | None = landing.shared
    return LandingRow(
        attempt=pull.attempt, kill=pull.kill, clock=clock(landing.at_ms), side=landing.side,
        held=landing.is_held,
        inside=sum(each.presence in IN_PLACE for each in landing.stood.values()),
        expected=sum(each.presence is not Presence.ABSENT for each in landing.stood.values()),
        absent=tuple(
            writer.player(player) for player, each in landing.stood.items()
            if each.presence is Presence.ABSENT
        ),
        faults=_faults(landing, writer),
        others=tuple(roster[actor].name for actor in landing.others),
        shared=None if shared is None else shared.players,
        is_most=shared is not None and shared.players == shared.most,
        is_doubtful=landing.is_doubtful,
    )


def _group(
    players: tuple[Player, ...], stood: Sequence[Mapping[Player, Stood]], writer: _Writer,
    is_out: bool = False,
) -> Group:
    rows, always, missing = [], [], []
    for player in players:
        found = [each[player] for each in stood]
        name = writer.player(player)
        right = {Presence.ELSEWHERE} if is_out else {Presence.INSIDE}
        if all(each.presence in right for each in found):
            always.append(name)
        elif all(each.presence is Presence.ABSENT for each in found):
            missing.append(name)
        else:
            rows.append(_player_row(name, found))
    return Group(
        rows=tuple(rows), always=tuple(always), missing=tuple(missing), is_out=is_out
    )


def _middle(counts: Sequence[int]) -> str | None:
    return tenths_text(median(counts)).removesuffix(",0") if counts else None


def _card(
    rank: int, meeting: Meeting, reading: StrategyReading, gathers: Gathers, writer: _Writer
) -> MeetingCard:
    landed = [
        (pull, pull.landings[rank]) for pull in reading.pulls if rank in pull.landings
    ]
    assert meeting.spell is not None
    pulls = tuple(
        _landing_row(pull, landing, reading.rosters[pull.key], writer) for pull, landing in landed
    )
    sides = []
    for side in meeting.sides:
        drawn = [landing for _, landing in landed if landing.side == side.name]
        if drawn:
            sides.append(SideTable(
                name=side.name, pulls=len(drawn),
                groups=tuple(group for group in (
                    _group(side.expected, [each.stood for each in drawn], writer),
                    _group(side.outside, [each.banned for each in drawn], writer, is_out=True),
                ) if group.rows or group.always or group.missing),
            ))
    return MeetingCard(
        rank=rank, name=meeting.name, is_gather=meeting.kind is Kind.GATHER,
        hour=writer.hour(meeting.when), spell=writer.enemy_spell(meeting.spell),
        radius=(
            None if meeting.radius is None else tenths_text(meeting.radius).removesuffix(",0")
        ),
        around_caster=meeting.around_caster,
        told=(
            Told.WHO if meeting.spell in gathers.shelters
            else Told.COUNT if meeting.spell in gathers.soaks else None
        ),
        landed=len(landed), inside=_middle([row.inside for row in pulls]),
        expected=_middle([row.expected for row in pulls]),
        held=sum(each.is_held is True for _, each in landed),
        unsaid=sum(each.is_held is None for _, each in landed),
        uncast=sum(rank in pull.uncast for pull in reading.pulls),
        doubtful=sum(each.is_doubtful for _, each in landed),
        has_sides=len(meeting.sides) > 1, sides=tuple(sides), pulls=pulls,
    )


def _why_no_card(rank: int, meeting: Meeting, reading: StrategyReading) -> NoCard | None:
    if meeting.spell is None:
        return NoCard.NO_SPELL
    if rank not in reading.readable:
        return NoCard.NO_PLACE
    if any(rank in pull.landings or rank in pull.uncast for pull in reading.pulls):
        return None
    return NoCard.UNREACHED


def _counted(answers: Iterable[Answer]) -> Count:
    tally = tally_of(answers)
    return Count(on_time=tally.on_time, pulls=tally.pulls)


def _reminder_rows(
    reading: StrategyReading, writer: _Writer, is_after: bool
) -> tuple[ReminderRow, ...]:
    rows = []
    for rank, asked in enumerate(reading.reminders.asked):
        tally = tally_of(pull.answers[rank] for pull in reading.pulls if rank in pull.answers)
        rows.append(ReminderRow(
            hour=writer.hour(asked.reminder.when), spell=writer.button(asked.ability_id),
            player=writer.player(asked.reminder.player),
            count=Count(on_time=tally.on_time, pulls=tally.pulls), missed=outcomes_missed(tally),
            is_rare=tally.is_rare and not is_after,
        ))
    return tuple(rows)


def _reminder_pull(
    pull: PullReading, reading: StrategyReading, writer: _Writer
) -> ReminderPull:
    missed = []
    for rank, answer in sorted(pull.answers.items()):
        if answer.outcome is Outcome.ON_TIME or answer.outcome in APART:
            continue
        asked = reading.reminders.asked[rank]
        missed.append(MissedReminder(
            hour=writer.hour(asked.reminder.when), spell=writer.button(asked.ability_id),
            player=writer.player(asked.reminder.player), outcome=answer.outcome,
            off=off_text(answer.outcome, (answer.off_ms,)),
        ))
    return ReminderPull(
        attempt=pull.attempt, kill=pull.kill, count=_counted(pull.answers.values()),
        missed=tuple(missed),
    )


def build_strat_page(
    reading: StrategyReading, night: Night, held_on: date | None, boss: str, gathers: Gathers,
    buttons: Buttons, words: SpellWords,
) -> StratPage:
    """The page of one night against a strategy. `held_on` is the night's day, None where its
    report gives none."""
    strategy = reading.strategy
    raiders = {raider for roster in reading.rosters.values() for raider in roster.values()}
    writer = _Writer(words, buttons, sorted(raiders, key=lambda each: each.name))
    is_after = held_on is not None and strategy.written > held_on
    cards, left_out = [], []
    for rank, meeting in enumerate(strategy.meetings):
        why = _why_no_card(rank, meeting, reading)
        if why is None:
            cards.append(_card(rank, meeting, reading, gathers, writer))
        else:
            left_out.append(LeftOut(name=meeting.name, hour=writer.hour(meeting.when), why=why))
    reminder_pulls = tuple(
        _reminder_pull(pull, reading, writer) for pull in reading.pulls if pull.answers
    )
    total = _counted(answer for pull in reading.pulls for answer in pull.answers.values())
    return StratPage(
        report_code=night.report_code, boss=boss, difficulty=strategy.difficulty, night=night,
        written=strategy.written.strftime(DAY), is_after=is_after, pulls=len(reading.pulls),
        cards=tuple(cards), left_out=tuple(left_out),
        reminders=_reminder_rows(reading, writer, is_after), total=total,
        share=percent_text(100 * total.on_time / total.pulls) if total.pulls else None,
        reminder_pulls=reminder_pulls,
        unread=tuple(
            UnreadReminder(
                hour=writer.hour(each.when),
                player=writer.player(each.player) if each.player else None, text=each.text,
                why=why,
            )
            for each, why in reading.reminders.unread
        ),
        spells=tuple(writer.written.values()),
    )
