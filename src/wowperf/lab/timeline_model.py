# ABOUTME: Builds the damage timeline of a night: a pane for the night and one for each pull.
# ABOUTME: Pure: the rows and the rules' answers in, every place, figure and panel written out.

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from statistics import median
from typing import NamedTuple

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.lab.cards import card_key
from wowperf.lab.cooldown_moments import Stage, stage_name
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import clock, count_text, length_text, per_second_text, percent_text
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.night_model import DeathFacts, NightPage
from wowperf.lab.timeline import (
    BLOW_TIMES,
    CAST_APART_MS,
    JOIN_SECONDS,
    LEAST_PULLS,
    ROLE_SCOPES,
    SECOND_MS,
    TANK,
    Blow,
    Scope,
    Series,
    Shown,
    Sources,
    clusters,
    common_spells,
    night_turns,
    player_scope,
    read_blows,
    read_series,
    read_sources,
    seconds_of,
    spent_by_step,
)
from wowperf.lab.timeline_draw import (
    NAME_HEIGHT,
    area,
    flat,
    line,
    place,
    rows_height,
    scale_of,
    stack,
)
from wowperf.lab.timeline_rows import Button, Member, TimelineRows
from wowperf.lab.timeline_view import (
    Alone,
    Area,
    ButtonRow,
    Chart,
    Chip,
    Dot,
    Dots,
    KillsLine,
    Level,
    Mark,
    Name,
    Names,
    Option,
    OptionGroup,
    OwnRows,
    Pane,
    Panel,
    Press,
    SpentBar,
    SpentRow,
    Spot,
    Strip,
    Tick,
    TimelineView,
    Zoom,
)

NIGHT = "nuit"
"""The pane the page opens on."""

SPENT_SECONDS = 3
"""The step of the raid cooldowns pressed a pull."""

DEATH_BEFORE_SECONDS, DEATH_AFTER_SECONDS = 30, 10
"""What a card shows of the timeline: this long before its death, and this long after."""

PILE_SECONDS = 2
"""Deaths of the night within the same step of this length are one pile of dots."""

DOT_PIXELS = 8

NAMED = 4
"""How many sources the panel of a second names."""

BEFORE_SECONDS, AFTER_SECONDS = 18, 14
"""What a button of the zoom shows on either side of its blows."""

LEAST_SPAN = 8
"""The zoom shows this many seconds at least."""

MARK_SECONDS = 1.2
"""How wide a press is drawn where the log gives no effect."""

AREA_HITS, TARGETED = "zone", "cible"
"""The two families of the menu of sources."""

GROUPS = (
    (Scope.RAID, "Tout le raid"),
    (Scope.NO_TANKS, "Raid sans les tanks"),
    (Scope.TANKS, "Tanks"),
    (Scope.HEALERS, "Soigneurs"),
    (Scope.DAMAGE, "Joueurs de dégâts"),
)
ROLES = ((TANK, "Tanks"), ("healer", "Soigneurs"), ("damage", "Joueurs de dégâts"))


class TimelineRules(Frozen):
    """The section's rules, as the page states them."""

    blow_times: str
    join_seconds: int
    cast_apart_seconds: int
    least_pulls: int
    spent_seconds: int
    least_span: int


TIMELINE_RULES = TimelineRules(
    blow_times=count_text(BLOW_TIMES), join_seconds=JOIN_SECONDS,
    cast_apart_seconds=CAST_APART_MS // SECOND_MS, least_pulls=LEAST_PULLS,
    spent_seconds=SPENT_SECONDS, least_span=LEAST_SPAN,
)


class _Panels:
    """The panels of the section, each text written once whatever names it."""

    def __init__(self) -> None:
        self.found: dict[tuple[str, str | None, tuple[str, ...]], str] = {}

    def tip(self, title: str, *lines: str, icon: str | None = None) -> str:
        return self.found.setdefault((title, icon, lines), f"fr-t{len(self.found) + 1}")

    def written(self) -> tuple[Panel, ...]:
        return tuple(
            Panel(tip_id=tip_id, title=title, icon=icon, lines=lines)
            for (title, icon, lines), tip_id in self.found.items()
        )


class _Fell(NamedTuple):
    """A counted death: when, whose, and the card it opens."""

    at_ms: int
    scope: str | None
    player: str
    killer: str
    is_loss: bool
    attempt: int
    key: str

    @property
    def href(self) -> str:
        return f"#mort-{self.key}"


class _Night(NamedTuple):
    """What every part of the section is drawn from: the rows, the rules' answers, and the panels
    made on the way. `ours` and `kills` are the means, by scope, `heads` how many players of a
    role a kill has, `common` the boss's spells drawn, `attempts` the number the page gives
    each pull, and `lost` the pulls that end at their loss, past which nothing is drawn."""

    rows: TimelineRows
    seconds: int
    ours: Mapping[str, Series]
    kills: Mapping[str, Series]
    heads: Mapping[str, float]
    sources: Sources
    keys: Mapping[str, str]
    blows: Sequence[Blow]
    common: frozenset[str]
    fell: Mapping[int, Sequence[_Fell]]
    attempts: Mapping[int, int]
    lost: frozenset[int]
    labels: Mapping[int, str]
    phases: Mapping[int, str]
    spells: Glossary
    buttons: Glossary
    reduces: frozenset[int]
    icons: CdnIcons
    panels: _Panels

    def left(self, ms: float) -> str:
        return place(ms / SECOND_MS, self.seconds)

    def icon(self, name: str) -> str | None:
        ids = self.rows.spell_ids.get(name, ())
        return next((found for each in ids if (found := self.icons.url(each))), None)

    def said(self, name: str) -> tuple[str, ...]:
        """What the spells of this name do, by the boss's file or by those on the players'
        spells: some of what hurts a player is their own."""
        ids = self.rows.spell_ids.get(name, ())
        found = (self.spells.spell(each) or self.buttons.spell(each) for each in ids)
        return tuple(dict.fromkeys(said for said in found if said))

    def source_tip(self, name: str) -> str:
        kind = "Coup de zone" if name in self.sources.area else "Coup ciblé"
        share = percent_text(self.sources.shares.get(name, 0))
        return self.panels.tip(
            name, f"{kind}, {share} % des dégâts subis par le raid cette soirée",
            *self.said(name), icon=self.icon(name),
        )

    def others_tip(self) -> str:
        return self.panels.tip(
            "Autres sources", "Les plus lourdes se choisissent dans la liste « Source »."
        )

    def role(self, player: int, fight_id: int | None) -> str | None:
        """A player's role in a pull, and over the night the one they are listed under."""
        if fight_id is None:
            return self.rows.members[player].role
        return self.rows.ours[self.rows.report_code, fight_id].roles.get(player)

    def scope_name(self, scope: str) -> str:
        groups: dict[str, str] = {str(each): name for each, name in GROUPS}
        return groups[scope] if scope in groups else self.labels[int(scope[1:])]


def _rate(amount: float) -> str:
    return f"{per_second_text(amount)}/s"


def _seconds(ms: float) -> str:
    return f"{percent_text(ms / SECOND_MS)} s"


def _times(count: int, word: str) -> str:
    return f"{count} {word}{'s' if count > 1 else ''}"


def _labels(members: Mapping[int, Member]) -> dict[int, str]:
    """Each player as the lists name them: two who share a name are told apart by their servers."""
    shared = Counter(member.name for member in members.values())
    return {
        player: f"{member.name} ({member.server or 'serveur inconnu'})"
        if shared[member.name] > 1 else member.name
        for player, member in members.items()
    }


def _alone(
    by_source: Mapping[str, Sequence[float]], night: _Night
) -> list[tuple[str, Sequence[float]]]:
    """Each source of the menu, then the two families, with its damage by the second.

    The families are those of our night's sources, so in the kills' line, the only one that can
    hold a source our own raid never took, such a source counts as aimed."""
    found = [
        (night.keys[name], by_source[name]) for name in night.sources.listed if name in by_source
    ]
    for key, is_area in ((AREA_HITS, True), (TARGETED, False)):
        these = [
            cells for name, cells in by_source.items() if (name in night.sources.area) is is_area
        ]
        if these:
            found.append((key, [sum(each) for each in zip(*these, strict=True)]))
    return found


def _beside(
    scope: str, fight_id: int | None, night: _Night
) -> tuple[str, Series, float] | None:
    """What of the kills stands beside one of our scopes, and by how much its damage is divided:
    a player stands beside the mean of one player of their role, and nobody's without one."""
    theirs, share = scope, 1.0
    if scope not in set(Scope):
        role = night.role(int(scope[1:]), fight_id)
        if role not in ROLE_SCOPES:
            return None
        theirs, share = ROLE_SCOPES[role], night.heads[role]
    series = night.kills.get(theirs)
    return None if series is None else (theirs, series, share)


def _areas(
    by_source: Mapping[str, Sequence[float]], total: Sequence[float], tones: Sequence[str],
    height: float, night: _Night,
) -> tuple[Area, ...]:
    found = []
    base = [0.0] * len(total)
    for tone, name in enumerate(tones):
        if name not in by_source:
            continue
        path = area(by_source[name], base, height)
        if path:
            found.append(Area(tone=tone, tip_id=night.source_tip(name), path=path))
        base = [low + more for low, more in zip(base, by_source[name], strict=True)]
    path = area([all_ - low for all_, low in zip(total, base, strict=True)], base, height)
    if path:
        found.append(Area(tone=None, tip_id=night.others_tip(), path=path))
    return tuple(found)


def _strips(
    scope: str, series: Series, total: Sequence[float], fight_id: int | None, night: _Night
) -> tuple[Strip, ...]:
    """The panel of each second: ours, the kills' and the sources that make most of it."""
    is_night = fight_id is None
    beside = _beside(scope, fight_id, night)
    theirs = None if beside is None else beside[1].total()
    found = []
    for second, there in enumerate(series.pulls):
        if not there:
            continue
        lines = [f"{'Nous, en moyenne' if is_night else 'Dégâts subis'} : {_rate(total[second])}"]
        if beside is not None and theirs is not None and beside[1].pulls[second]:
            who = "Kills proches" if scope in set(Scope) else (
                "Un joueur de ce rôle, chez les kills proches"
            )
            lines.append(f"{who} : {_rate(theirs[second] / beside[2])}")
        first = sorted(series.by_source, key=lambda name: (-series.by_source[name][second], name))
        lines += [
            f"{name} : {_rate(series.by_source[name][second])}"
            for name in first[:NAMED] if series.by_source[name][second] > 0
        ]
        if is_night:
            with_them = "" if scope in set(Scope) else " avec ce joueur"
            lines.append(f"{there} pulls encore en jeu{with_them}")
        title = f"{clock(second * SECOND_MS)}, {night.scope_name(scope)}"
        found.append(Strip(second, night.panels.tip(title, *lines)))
    return tuple(found)


def _chart(
    scope: str, series: Series | None, fight_id: int | None, floor: float, night: _Night
) -> Chart:
    """One scope's damage, in a pull or over the night. `floor` is the height every pull shares,
    so that two pulls compare."""
    is_night = fight_id is None
    is_tank = scope == Scope.TANKS or (
        scope not in set(Scope) and night.role(int(scope[1:]), fight_id) == TANK
    )
    if series is None:
        said = "Personne cette soirée." if is_night else "Pas dans ce pull."
        return Chart(scope=scope, said=said, is_tank=is_tank)
    if not any(series.pulls):
        return Chart(scope=scope, is_tank=is_tank, said=(
            f"Pas de moyenne sur moins de {LEAST_PULLS} pulls : choisis un pull dans « Vue »."
        ))
    if not series.by_source:
        return Chart(scope=scope, said="Aucun dégât subi.", is_tank=is_tank)
    total = series.total()
    beside = _beside(scope, fight_id, night)
    height, steps = scale_of(max(
        floor, max(total), 0 if beside is None else max(beside[1].total()) / beside[2]
    ))
    return Chart(
        scope=scope, height=round(height / 1000) or 1, is_tank=is_tank,
        areas=_areas(
            series.by_source, total,
            night.sources.tank_tones if is_tank else night.sources.tones, height, night,
        ),
        alone=tuple(
            Alone(key=key, path=path)
            for key, cells in _alone(series.by_source, night) if (path := flat(cells, height))
        ),
        levels=tuple(
            Level(bottom=f"{100 * each / height:.2f}", text=_rate(each) if each else "0")
            for each in steps
        ),
        kills=None if beside is None else KillsLine(
            scope=beside[0], scale=f"{1 / beside[2]:.5f}",
            keys=tuple(key for key, _ in _alone(beside[1].by_source, night)),
        ),
        strips=_strips(scope, series, total, fight_id, night)
        if is_night or scope in (Scope.RAID, Scope.NO_TANKS) else (),
        falls=tuple(
            Mark(night.left(each.at_ms), night.panels.tip(clock(each.at_ms), "Mort de ce joueur"))
            for each in (() if fight_id is None else night.fell.get(fight_id, ()))
            if each.scope == scope
        ),
    )


def _names(found: Iterable[tuple[int, str, str, str | None, str | None]], night: _Night) -> Names:
    """Names at their moments, each a moment, a text, a panel, a scope and an address."""
    ordered = sorted(found, key=lambda each: each[0])
    placed = stack([(each[0] / SECOND_MS, each[1]) for each in ordered], night.seconds)
    return Names(height=rows_height(placed), names=tuple(
        Name(
            text=text, is_flipped=put.is_flipped, top=NAME_HEIGHT * put.row, tip_id=tip_id,
            side=place(night.seconds - at_ms / SECOND_MS, night.seconds) if put.is_flipped
            else night.left(at_ms),
            scope=scope, href=href,
        )
        for (at_ms, text, tip_id, scope, href), put in zip(ordered, placed, strict=True)
    ))


def _spell_names(
    marks: Iterable[tuple[int, str]], word: str, night: _Night, *, is_median: bool = False
) -> Names:
    after = ", en médiane" if is_median else ""
    return _names(
        (
            (at_ms, name, night.panels.tip(
                name, f"{word} à {clock(at_ms)}{after}", *night.said(name), icon=night.icon(name)
            ), None, None)
            for at_ms, name in marks
        ),
        night,
    )


def _death_tip(each: _Fell, is_night: bool, night: _Night) -> str:
    where = f", pull {each.attempt}" if is_night else ""
    return night.panels.tip(
        each.player, f"Mort à {clock(each.at_ms)}{where}", each.killer,
        *(("Le pull est perdu ici",) if each.is_loss else ()), "Un clic ouvre sa fiche",
    )


def _death_names(fight_id: int, night: _Night) -> Names | None:
    fell = night.fell.get(fight_id, ())
    if not fell:
        return None
    return _names(
        (
            (
                each.at_ms, f"{each.player} (perte)" if each.is_loss else each.player,
                _death_tip(each, False, night), each.scope, each.href,
            )
            for each in fell
        ),
        night,
    )


def _dots(night: _Night) -> Dots | None:
    piles: Counter[int] = Counter()
    dots = []
    for each in (each for fell in night.fell.values() for each in fell):
        step = each.at_ms // (PILE_SECONDS * SECOND_MS)
        dots.append(Dot(
            left=place(min((step + 0.5) * PILE_SECONDS, night.seconds), night.seconds),
            bottom=3 + DOT_PIXELS * piles[step],
            label=f"{each.player}, mort à {clock(each.at_ms)}, pull {each.attempt}",
            is_loss=each.is_loss, scope=each.scope, href=each.href,
            tip_id=_death_tip(each, True, night),
        ))
        piles[step] += 1
    if not dots:
        return None
    return Dots(height=DOT_PIXELS * (max(piles.values()) + 1), dots=tuple(dots))


def _button_lines(button: Button, night: _Night) -> list[str]:
    """What a button does, and how the night used it."""
    said = night.buttons.spell(button.ability_id)
    lines = [] if said is None else [said]
    if button.is_raid:
        lines.append(
            "Sert à réduire les dégâts du raid." if button.ability_id in night.reduces
            else "Sert à soigner le raid."
        )
    lasted = [
        each.lasted_ms for shown in button.shown.values() for each in shown
        if each.lasted_ms is not None and not each.is_before
    ]
    if lasted:
        lines.append(f"Effet vu dans le journal : {_seconds(median(lasted))}, en médiane")
    lines.append(f"Recharge de base : {length_text(button.cooldown_seconds)}, sans les talents")
    if not button.shown:
        quiet = _why_quiet(button, night)
        if button.held:
            quiet += (
                ", sur le seul pull où le talent est pris" if len(button.held) == 1
                else f", sur les {len(button.held)} pulls où le talent est pris"
            )
        return [*lines, quiet]
    whose = "le talent est pris" if button.is_cheat else "sa spécialisation l'a"
    done = "Déclenché avant la perte" if button.is_cheat else _done(button)
    return [
        *lines,
        f"{done} dans {_times(len(button.shown), 'pull')}"
        + (
            f", le seul où {whose}" if len(button.held) == 1
            else f" sur les {len(button.held)} où {whose}"
        ),
    ]


def _done(button: Button) -> str:
    """What happened to a button: nobody presses a cheat death."""
    return "Déclenché" if button.is_cheat else "Posé"


def _when(button: Button, shown: Shown) -> str:
    done = _done(button)
    return f"{done} avant le pull" if shown.is_before else f"{done} à {clock(shown.at_ms)}"


def _night_row(button: Button, night: _Night) -> ButtonRow:
    player, icon = night.labels[button.player], night.icons.url(button.ability_id)
    return ButtonRow(
        player=player, name=button.name, icon=icon,
        said=None if button.shown else _why_quiet(button, night),
        tip_id=night.panels.tip(button.name, *_button_lines(button, night), icon=icon),
        marks=tuple(
            Mark(night.left(each.at_ms), night.panels.tip(
                f"{button.name}, {player}", f"Pull {night.attempts[fight_id]}", _when(button, each)
            ))
            for fight_id, shown in button.shown.items() for each in shown
        ),
    )


def _why_quiet(button: Button, night: _Night) -> str:
    """What a whole night says of a cheat death that never triggered in it: the one button with a
    row all the same, since a pressed one has none on a night without a press."""
    if button.held:
        return "Jamais déclenché avant la perte"
    open_to = {
        fight_id for (_, fight_id), sat in night.rows.ours.items() if button.player in sat.roles
    } - button.off_spec
    unknown = open_to & (button.unread | button.untold)
    if not unknown:
        return "Talent pas pris de la soirée"
    if unknown == open_to:
        return "On ne sait pas si le talent est pris"
    return "Talent pas pris, sur les pulls où on le sait"


def _why_empty(button: Button, fight_id: int, night: _Night) -> str:
    """Why a button's row of a pull holds no press."""
    if button.player not in night.rows.ours[night.rows.report_code, fight_id].roles:
        return "Pas dans ce pull"
    if fight_id in button.off_spec:
        return "Pas sa spécialisation sur ce pull"
    if fight_id in button.unread:
        return "Cheat death pas lus sur ce pull"
    if fight_id in button.untold:
        return "Talents absents du journal sur ce pull"
    if button.is_cheat:
        if fight_id not in button.held:
            return "Talent pas pris sur ce pull"
        # A wipe sets off most of them after the loss, where the timeline stops.
        return f"Pas déclenché {'avant la perte' if fight_id in night.lost else 'sur ce pull'}"
    if fight_id not in button.held:
        return "Pas sa spécialisation sur ce pull"
    return "Pas posé sur ce pull"


def _lasting(shown: Shown) -> str:
    """What the log gives of a press's effect. One from before the pull has no length, only its
    end."""
    if shown.lasted_ms is None:
        return "Durée de l'effet absente du journal"
    if shown.is_before:
        return f"Effet vu jusqu'à {clock(shown.at_ms + shown.lasted_ms)}"
    return f"Effet vu pendant {_seconds(shown.lasted_ms)}"


def _pull_row(button: Button, fight_id: int, reach_ms: int, night: _Night) -> ButtonRow:
    player, icon = night.labels[button.player], night.icons.url(button.ability_id)
    shown = button.shown.get(fight_id, ())
    recharge = button.cooldown_seconds * SECOND_MS
    ends = [each.at_ms for each in shown[1:]] + [reach_ms]
    said = None if shown else _why_empty(button, fight_id, night)
    return ButtonRow(
        player=player, name=button.name, icon=icon, said=said,
        tip_id=night.panels.tip(
            button.name, *_button_lines(button, night),
            *(() if said is None else (said,)), icon=icon,
        ),
        presses=tuple(
            Press(
                left=night.left(each.at_ms),
                effect=night.left(min(
                    MARK_SECONDS * SECOND_MS if each.lasted_ms is None else each.lasted_ms,
                    max(0, reach_ms - each.at_ms),
                )),
                recharge=night.left(max(0, min(recharge, end - each.at_ms, reach_ms - each.at_ms))),
                tip_id=night.panels.tip(
                    f"{button.name}, {player}", _when(button, each), _lasting(each),
                    f"Recharge de base : {length_text(button.cooldown_seconds)}, sans les talents",
                    icon=icon,
                ),
            )
            for each, end in zip(shown, ends, strict=False)
        ),
    )


def _first_press(button: Button) -> tuple[bool, float, str, int]:
    """The order of the rows: by the median first press of the night, those without one last."""
    firsts = [shown[0].at_ms for shown in button.shown.values()]
    return not firsts, median(firsts) if firsts else 0, button.name, button.player


def _button_rows(
    buttons: Iterable[Button], fight_id: int | None, night: _Night
) -> tuple[ButtonRow, ...]:
    ordered = sorted(buttons, key=_first_press)
    if fight_id is None:
        return tuple(_night_row(each, night) for each in ordered)
    reach_ms = night.rows.ours[night.rows.report_code, fight_id].reach_ms
    return tuple(_pull_row(each, fight_id, reach_ms, night) for each in ordered)


def _spent(night: _Night) -> tuple[SpentRow, ...]:
    """The raid cooldowns pressed a pull, ours and then the kills'."""
    rows = night.rows
    sides = [(True, spent_by_step(
        {key: (sat.reach_ms, rows.our_presses.get(key, ())) for key, sat in rows.ours.items()},
        night.seconds, SPENT_SECONDS,
    ))]
    if rows.kills:
        theirs = {
            key: (sat.reach_ms, rows.kill_presses.get(key, ())) for key, sat in rows.kills.items()
        }
        sides.append((False, spent_by_step(theirs, night.seconds, SPENT_SECONDS)))
    most = max((rate for _, (rates, _) in sides for rate in rates), default=0) or 1
    return tuple(
        SpentRow(is_ours=is_ours, bars=tuple(
            SpentBar(
                left=place(index * SPENT_SECONDS, night.seconds),
                width=place(SPENT_SECONDS, night.seconds), height=f"{100 * rate / most:.1f}",
                tip_id=night.panels.tip(
                    f"{'Nous' if is_ours else 'Kills proches'}, "
                    f"{clock(index * SPENT_SECONDS * SECOND_MS)} à "
                    f"{clock((index + 1) * SPENT_SECONDS * SECOND_MS)}",
                    f"{count_text(round(rate, 2))} cooldown{'s' if round(rate, 2) >= 2 else ''}"
                    f" de raid par pull, sur {there} pulls",
                ),
            )
            for index, (rate, there) in enumerate(zip(rates, going, strict=True)) if rate
        ))
        for is_ours, (rates, going) in sides
    )


def _pane(
    fight_id: int | None, series: Mapping[str, Series], floors: Mapping[str, float],
    openings: Iterable[float], night: _Night,
) -> Pane:
    rows = night.rows
    is_night = fight_id is None
    reach_ms = 0 if fight_id is None else rows.ours[rows.report_code, fight_id].reach_ms
    casts = night_turns(rows.casts) if fight_id is None else [
        (at_ms, name) for name, marks in rows.casts.get(fight_id, {}).items()
        if name in night.common for at_ms in marks
    ]
    fell = () if fight_id is None else night.fell.get(fight_id, ())
    return Pane(
        key=NIGHT if is_night else f"f{fight_id}",
        end=None if is_night else night.left(reach_ms),
        openings=tuple(night.left(at_ms) for at_ms in openings),
        charts=tuple(
            _chart(scope, series.get(scope), fight_id, floors.get(scope, 0), night)
            for scope in (*(str(each) for each, _ in GROUPS), *map(player_scope, night.labels))
        ),
        deaths=None if fight_id is None else _death_names(fight_id, night),
        piles=_dots(night) if is_night else None,
        losses=tuple(
            Mark(night.left(sat.reach_ms), night.panels.tip(
                f"Pull {night.attempts[key[1]]}", f"Lu jusqu'à {clock(sat.reach_ms)}"
            ))
            for key, sat in rows.ours.items()
        ) if is_night else (),
        casts=_spell_names(casts, "Lancé", night, is_median=is_night),
        spent=_spent(night) if is_night else (),
        own=tuple(
            OwnRows(
                scope=player_scope(player), player=label,
                rows=_button_rows(
                    (each for each in rows.own if each.player == player), fight_id, night
                ),
            )
            for player, label in night.labels.items()
        ),
        reducing=_button_rows(
            (each for each in rows.raid if each.ability_id in night.reduces), fight_id, night
        ),
        healing=_button_rows(
            (each for each in rows.raid if each.ability_id not in night.reduces), fight_id, night
        ),
        lines=tuple((each.scope or "", night.left(each.at_ms)) for each in fell),
    )


def _night_openings(rows: TimelineRows) -> list[tuple[int, Stage]]:
    """When each stage after the first opens, in median, where enough of our pulls reached it."""
    found: dict[Stage, list[int]] = defaultdict(list)
    for opened in rows.phases.values():
        for stage, at_ms in opened:
            found[stage].append(at_ms)
    return sorted(
        (round(median(each)), stage) for stage, each in found.items() if len(each) >= LEAST_PULLS
    )


def _zooms(night: _Night) -> tuple[Zoom, ...]:
    """A button for the whole fight, for each cluster of blows and for each phase after the
    first."""
    found = [Zoom(from_second=0, to_second=night.seconds, label="Tout le combat")]
    for group in clusters(night.blows):
        first = group[0].seconds[0]
        more = " et suite" if len(group) > 1 else ""
        found.append(Zoom(
            from_second=max(0, first - BEFORE_SECONDS),
            to_second=min(night.seconds, group[-1].seconds[-1] + AFTER_SECONDS),
            label=f"{clock(first * SECOND_MS)} {group[0].source}{more}",
        ))
    opened = _night_openings(night.rows)
    closes = [at_ms for at_ms, _ in opened[1:]] + [night.seconds * SECOND_MS]
    # A boss that names no phase has an end and no opening.
    for (at_ms, stage), end_ms in zip(opened, closes, strict=False):
        found.append(Zoom(
            from_second=max(0, at_ms // SECOND_MS - 2),
            to_second=min(night.seconds, -(-end_ms // SECOND_MS)),
            label=f"{stage_name(stage, night.phases)} en entier",
        ))
    return tuple(found)


def _who(night: _Night) -> tuple[OptionGroup, ...]:
    by_role: dict[str | None, list[Option]] = defaultdict(list)
    for player, label in sorted(night.labels.items(), key=lambda each: each[1].casefold()):
        role = night.rows.members[player].role
        by_role[role].append(Option(key=player_scope(player), label=label))
    named = [(name, by_role.pop(role)) for role, name in ROLES if role in by_role]
    named += [("Rôle inconnu", each) for each in by_role.values()]
    return (
        OptionGroup(label="Groupes", options=tuple(
            Option(key=scope, label=label, is_group=True)
            for scope, label in GROUPS
        )),
        *(OptionGroup(label=name, options=tuple(each)) for name, each in named),
    )


def _source_groups(night: _Night) -> tuple[OptionGroup, ...]:
    """The two families, then each source of the menu under its own, the heaviest first."""
    found = [OptionGroup(label="Familles", options=(
        Option(key=AREA_HITS, label="Tous les coups de zone"),
        Option(key=TARGETED, label="Tous les coups ciblés"),
    ))]
    for label, is_area in (("Coups de zone", True), ("Coups ciblés", False)):
        these = tuple(
            Option(key=night.keys[name], label=name) for name in night.sources.listed
            if (name in night.sources.area) is is_area
        )
        if these:
            found.append(OptionGroup(label=label, options=these))
    return tuple(found)


def _choices(page: NightPage, night: _Night) -> tuple[Option, ...]:
    """The night, then its pulls, the longest first."""
    found = [Option(key=NIGHT, label=f"Toute la soirée ({_times(len(night.rows.ours), 'pull')})")]
    kills = {pull.fight_id for pull in page.pulls if pull.kill}
    for (_, fight_id), sat in sorted(
        night.rows.ours.items(), key=lambda each: (-each[1].reach_ms, each[0])
    ):
        end = "kill" if fight_id in kills else "perdu" if fight_id in night.lost else "fini"
        found.append(Option(
            key=f"f{fight_id}",
            label=f"Pull {night.attempts[fight_id]}, {end} à {clock(sat.reach_ms)}",
        ))
    return tuple(found)


def _fallen(
    deaths: Iterable[DeathFacts], attempts: Mapping[int, int], members: Mapping[int, Member],
    labels: Mapping[int, str],
) -> dict[int, list[_Fell]]:
    """The counted deaths by pull, in the rank their cards have, which this reads and never
    works out: two deaths can fall at one instant."""
    actors = {(member.name, member.server): actor for actor, member in members.items()}
    found: dict[int, list[_Fell]] = defaultdict(list)
    for death in sorted(deaths, key=lambda death: (death.fight_id, death.order)):
        actor = actors.get((death.player, death.server))
        found[death.fight_id].append(_Fell(
            at_ms=death.at_ms, scope=None if actor is None else player_scope(actor),
            player=death.player if actor is None else labels[actor],
            killer="Chute" if death.kind is LabKind.FALL
            else death.ability or "Capacité non nommée",
            is_loss=death.is_loss, attempt=attempts[death.fight_id],
            key=card_key(attempts[death.fight_id], death.order),
        ))
    return found


def _spots(night: _Night) -> dict[str, Spot]:
    """Where each death's card leads. A death whose player the pull does not list opens on the
    scope the page opens on; one in a pull the timeline does not draw leads nowhere."""
    found = {}
    for fight_id, fell in night.fell.items():
        if (night.rows.report_code, fight_id) not in night.rows.ours:
            continue
        for each in fell:
            second = each.at_ms // SECOND_MS
            found[each.key] = Spot(
                pane=f"f{fight_id}", scope=each.scope or Scope.NO_TANKS,
                from_second=max(0, second - DEATH_BEFORE_SECONDS),
                to_second=min(night.seconds, second + DEATH_AFTER_SECONDS),
            )
    return found


def _kill_lines(night: _Night) -> tuple[Alone, ...]:
    """The lines of the kills, each written once for every chart that shows it."""
    found = []
    for scope, _ in GROUPS:
        series = night.kills.get(scope)
        if series is None:
            continue
        found.append(Alone(key=scope, path=line(series.total(), series.pulls)))
        found += [
            Alone(key=f"{scope}-{key}", path=line(cells, series.pulls))
            for key, cells in _alone(series.by_source, night)
        ]
    return tuple(found)


def _chips(night: _Night) -> tuple[Chip, ...]:
    return tuple(
        Chip(
            key=night.keys[name], name=name, tone=tone, is_tank=is_tank,
            tip_id=night.source_tip(name),
        )
        for is_tank, tones in ((False, night.sources.tones), (True, night.sources.tank_tones))
        for tone, name in enumerate(tones) if name in night.keys
    )


def _read(
    rows: TimelineRows, page: NightPage, deaths: Sequence[DeathFacts], spells: Glossary,
    buttons: Glossary, reduces: frozenset[int], phases: Mapping[int, str],
) -> _Night:
    seconds = seconds_of(sat.reach_ms for sat in rows.ours.values())
    ours = read_series(rows.struck, rows.ours, seconds)
    kills = read_series(rows.kills_struck, rows.kills, seconds) if rows.kills else {}
    curve = ours.get(Scope.NO_TANKS)
    sources = read_sources(
        rows.struck, rows.ours, curve,
        [death.ability for death in deaths if death.ability and death.kind is not LabKind.FALL],
    )
    read_on = kills.get(Scope.NO_TANKS) if rows.kills else curve
    attempts = {pull.fight_id: pull.attempt for pull in page.pulls}
    labels = _labels(rows.members)
    return _Night(
        rows=rows, seconds=seconds, ours=ours, kills=kills,
        heads={
            role: sum(
                each == role for sat in rows.kills.values() for each in sat.roles.values()
            ) / max(1, len(rows.kills)) or 1.0
            for role in ROLE_SCOPES
        },
        sources=sources,
        keys={name: f"o{index}" for index, name in enumerate(sources.listed)},
        blows=() if curve is None or read_on is None else read_blows(read_on, curve),
        common=common_spells(rows.casts),
        fell=_fallen(deaths, attempts, rows.members, labels), attempts=attempts,
        lost=frozenset(pull.fight_id for pull in page.pulls if pull.lost_clock),
        labels=labels, phases=phases, spells=spells, buttons=buttons,
        reduces=reduces, icons=CdnIcons(rows.icons), panels=_Panels(),
    )


def build_timeline(
    rows: TimelineRows | None, page: NightPage, deaths: Sequence[DeathFacts],
    reduces: frozenset[int], phases: Mapping[int, str],
    spells: Glossary = NO_GLOSSARY, buttons: Glossary = NO_GLOSSARY,
) -> TimelineView | None:
    """The section, beside the deaths of `page`, which numbers the pulls. `spells` are the
    sentences on the boss's spells and `buttons` those on the players'. None where no pull has a
    length."""
    if rows is None:
        return None
    night = _read(rows, page, deaths, spells, buttons, reduces, phases)
    by_fight: dict[int, list[int]] = defaultdict(list)
    for index, hit in enumerate(rows.struck):
        by_fight[hit.pull[1]].append(index)
    alone = {
        key[1]: read_series(
            (rows.struck[index] for index in by_fight.get(key[1], ())), {key: sat}, night.seconds,
            is_alone=True,
        )
        for key, sat in rows.ours.items()
    }
    floors = {
        str(scope): max(
            (max(series[scope].total()) for series in alone.values() if scope in series),
            default=0,
        )
        for scope, _ in GROUPS
    }
    opened = [at_ms for at_ms, _ in _night_openings(rows)]
    longest = sorted(alone, key=lambda fight_id: (
        -rows.ours[rows.report_code, fight_id].reach_ms, fight_id
    ))
    panes = (
        _pane(None, night.ours, {}, opened, night),
        *(
            _pane(
                fight_id, alone[fight_id], floors,
                [at_ms for _, at_ms in rows.phases.get(fight_id, ())], night,
            )
            for fight_id in longest
        ),
    )
    blows = _spell_names(
        [(each.seconds[0] * SECOND_MS, each.source) for each in night.blows], "Frappe", night
    )
    return TimelineView(
        seconds=night.seconds, pulls=len(rows.ours), kills=len(rows.kills), panes=panes,
        choices=_choices(page, night), who=_who(night), sources=_source_groups(night),
        chips=_chips(night), zooms=_zooms(night),
        ticks=tuple(
            Tick(
                left=place(second, night.seconds), clock=clock(second * SECOND_MS),
                rank=0 if second % 30 == 0 else 1 if second % 10 == 0 else 2,
            )
            for second in range(0, night.seconds, 5)
        ),
        blow_marks=tuple(
            place(second, night.seconds) for each in night.blows for second in each.seconds
        ),
        blow_width=place(1, night.seconds), blows=blows, kill_lines=_kill_lines(night),
        panels=night.panels.written(), reviewed=buttons.reviewed, spots=_spots(night),
    )
