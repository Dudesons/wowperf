# Cheat deaths, ids, colours and the way to the timeline: plan

Builds `2026-12-29-lab-cheat-deaths-design.md`, in one pull request, each task test first.

1. **Ids** (§3). `data/defensives.toml`, `data/throughput_cooldowns.toml`, `data/externals.toml`,
   `data/lab/defensives.toml`; `ExternalAbility.also_cast_as` and `cast_ids` (`domain/season.py`), its
   loader, and the readers of an external's presses: `recap.availability_at`, `cooldown_reading`,
   `run_ability_tooltip`. Defy Fate leaves the defensives.
2. **`audit-data` by specialisation** (§3). The rule in `domain/data_audit.py`, the casts by
   specialisation from the lab's base in `lab/`, `--data-dir` in `cli.py`.
3. **The deadliest source's colour** (§4). `read_sources` in `lab/timeline.py`.
4. **From a card to the timeline** (§2). `TimelineView.spots`, `deaths.html.j2`, `timeline.js`,
   `deaths.js`.
5. **Cheat deaths, read and stored** (§5.2, §5.3). `data/lab/cheat_deaths.toml`, `lab/cheat_deaths.py`,
   `provision.py`, `pull.py`, `store.py` at version 11, the counts of `cli.py`.
6. **Cheat deaths, shown** (§5.4). `card_rows.py`, `cards.py`, `timeline_rows.py`, `timeline_model.py`,
   the templates, the sentences.
7. **The rules and the live test** (§7). `.claude/rules/lab.md`, `CLAUDE.md`, the wcl-api skill; one pull
   live, a browser check, the review; this plan leaves.
