# The strategy against our pulls: plan

Builds `2026-12-29-lab-strat-against-pulls-design.md`, approved with its four choices on 2026-12-29, in one pull
request. Each task is test first, and ends with its tests, `ruff` and `mypy` clean.

**Constraints.** Offline. Sanctioned names alone in the tests. No other guild's player on the page. No schema change.
Nothing written in `raid-strats`. Every figure on the page from tested code, with its badge.

| Task | Files | What it gives |
| --- | --- | --- |
| 1. The file | `lab/strat.py`, `tests/lab/test_strat.py` | `parse_strategy(source, text)`, which names every fault at once; `strategies_in(directory, encounter)`; `strategy_on(strategies, difficulty, day)`, the latest written on that day or before |
| 2. The boss's figures | `lab/gathers.py`, `boss_rules.py`, `data/lab/bosses/ulatek.toml`, `tests/lab/test_gathers.py` | `[gathers]`: the soaks whose blow says how many shared it, the shelters whose blow spares those inside; `soakers(amount)` |
| 3. A moment on a pull | `lab/strat_moments.py`, `tests/lab/test_strat_moments.py` | Pure: the cast that answers each moment, its side, each player's state, who was there unexpected, whether it was full |
| 4. A reminder on a pull | `plan_lines.py`, `cooldown_plan.py`, `lab/strat_reminders.py`, their tests | The plan's rule on a line opened to any ask (`answers_to`), a line that names several characters of one player, reminders as asks and as a plan's lines |
| 5. The rows | `lab/strat_rows.py`, `tests/lab/test_strat_rows.py` | Casts and casters' places, players' places at each cast, blows, deaths, presses, zeros |
| 6. The page | `lab/strat_model.py`, `lab/strat_page.py`, `pages/strat.html.j2`, `cli.py`, their tests | `wowperf lab strat` |
| 7. The reminders as the plan | `plan_rows.py`, `night.py`, `plan.py`, `plan.html.j2`, their tests | « Cooldowns de raid » held to the strategy in force, two sources refused |
| 8. Rehearsal and closing | the design, `CLAUDE.md`, `.claude/rules/lab.md` | How often each state occurs on 21 and 23 December, the edge's width, "What its plans settled", this plan deleted |

A mistake to avoid: a player with no known place counted as elsewhere, or a moment with no cast counted as missed.
