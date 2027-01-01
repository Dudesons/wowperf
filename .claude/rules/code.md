---
paths:
  - "src/**/*"
  - "tests/**/*"
---

# Writing code and tests here

Read with `CLAUDE.md`, which holds the invariants, the git rules and the names a test may use.

# Code standards

## Design Philosophy

- YAGNI. The best code is no code. Don't add features we don't need right now.
- When it doesn't conflict with YAGNI, architect for extensibility and flexibility.
- We prefer simple, clean, maintainable solutions over clever or complex ones, even if the latter are more concise or performant. Readability and maintainability are primary concerns.
- **The Staff Engineer Test:** Ask yourself "Would a staff engineer say this is overcomplicated?" If yes, simplify. If you write 200 lines and it could be 50, rewrite it.

## Code Reuse

Before implementing new functionality:
- Search the codebase for similar patterns that could be reused or extended
- If you created a pattern earlier in this session, use it - don't reinvent
- After implementing, check if common code should be extracted/mutualized

## Refactoring

- BEFORE refactoring: ensure tests exist and pass - if no tests, write them first
- Refactoring changes structure, NOT behavior - if behavior changes, it's not a refactor
- Make incremental changes, verify tests pass after each step
- Understand the code fully before restructuring - read first, refactor second

## Writing Code

- When modifying code, match the style and formatting of surrounding code, even if it differs from standard style guides. Consistency within a file is more important than strict adherence to external standards.
- NEVER make code changes that aren't directly related to the task you're currently assigned. If you notice something that should be fixed but is unrelated to your current task, document it in a new issue instead of fixing it immediately.
- **Cleanup scope:** When your changes create orphans, remove imports/variables/functions that YOUR changes made unused. Don't remove pre-existing dead code unless asked - mention it instead.
- When you are trying to fix a bug or compilation error or any other issue, YOU MUST NEVER throw away the old implementation and rewrite without explicit permission from the user. If you are going to do this, YOU MUST STOP and get explicit permission from the user.
- NEVER name things as 'improved' or 'new' or 'enhanced', etc. Code naming should be evergreen. What is new someday will be "old" someday.

## Comments & Documentation

- NEVER remove code comments unless you can prove that they are actively false. Comments are important documentation and should be preserved even if they seem redundant or unnecessary to you.
- All code files should start with a brief 2 line comment explaining what the file does. Each line of the comment should start with the string "ABOUTME: " to make it easy to grep for.
- When writing comments, avoid referring to temporal context about refactors or recent changes. Comments should be evergreen and describe the code as it is, not how it evolved or was recently changed.

## Tools

- For code modification and refactoring, use standard editing tools rather than sed/awk.

# The common page base

Every page starts from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
the palette and the parts any page draws, and `tips.js`, the tooltip engine. It is the one folder
of the core a template of the lab or of the keys can name, as `base/…`, and it holds those two files only;
`tests/lab/test_kit.py` and `tests/adapters/render/test_base.py` hold both. What only the lab draws
stays in its own `theme.css`, what only the keys draw in theirs, and what only the core draws in `report.css.j2`
(`docs/plans/2026-12-25-common-page-base-design.md`). Every panel of a page sits in one box,
which the engine places, and a host names one panel or several, shown in the order named.

# Testing

## The reports the end-to-end tests read

- The five players on report `6Kx1P9GbNXrcLdHa` are real people. Refer to them by class, spec,
  role or index — in code, in tests, in commit messages and in documents.
- The twenty players on report `cW38jmwdnZfbHVL4` are real people. The raid end-to-end tests
  run against it: **fight 2 is the canonical kill and fight 30 the canonical wipe**, and
  `.env.example` carries both as `WOWPERF_E2E_RAID_KILL` and `WOWPERF_E2E_RAID_WIPE`. Point
  them at a different fight and tests unrelated to your change will fail. Refer to the players
  by class, spec, role or index — in code, in tests, in commit messages and in documents.
- The twenty players on report `6jHcTvtB4XAMGZag` are real people. It is a Mythic night, and the
  council end-to-end test reads **fight 8** (an Entombed Sentinels wipe): a Heroic board offers
  no reference kill at size 20 for that boss, so only a Mythic pull reaches the summing. Refer to
  the players by class, spec, role or index — in code, in tests, in commit messages and in
  documents.
- The twenty players on report `jMB8vZQWh7N6PyD1` are real people. It is one of the repository
  owner's Mythic Ula'tek nights, and the lab's end-to-end test reads **fight 21**, a pull that
  reached Stage Two, for the eggs: the canonical wipe is a Heroic pull, which the egg entry does
  not read (`data/lab/bosses/ulatek.toml`, `[eggs]`, `difficulties`). Refer to the players by
  class, spec, role or index — in code, in tests, in commit messages and in documents.

## Principles

- ALL TEST FAILURES ARE YOUR RESPONSIBILITY TO RESOLVE OR ESCALATE, even if they're not your fault. The Broken Windows theory is real.
- Tests MUST cover the functionality being implemented.
- Reducing test coverage is worse than failing tests.
- Never delete a test because it's failing. Instead, raise the issue with the person you are working with.
- Tests MUST comprehensively cover ALL functionality.

## Test Quality

- YOU MUST NEVER write tests that "test" mocked behavior. If you notice tests that test mocked behavior instead of real logic, you MUST stop and warn the person you are working with about them.
- YOU MUST NEVER implement mocks in end-to-end tests. We always use real data and real APIs.
- TEST OUTPUT MUST BE PRISTINE TO PASS
- If the logs are supposed to contain errors, capture and test it.

## What a test costs

- A test that needs a lab with pulls in it copies one built once (`tests/lab/built_once.py`, `copy_of`), before it changes anything the build reads.
- Rows go into a base in one `put` (`tests/lab/rows.py`), with every row of the table given at once: a call per row is a commit per row.
- A helper that only reads a base opens it with `open_reading`: `connect` checks the whole schema first, and may write.

## Test Coverage Requirements

- NO EXCEPTIONS POLICY: Under no circumstances should you mark any test type as "not applicable". Every project, regardless of size or complexity, MUST have unit tests, integration tests, AND end-to-end tests. If you believe a test type doesn't apply, you need the human to say exactly "I AUTHORIZE YOU TO SKIP WRITING TESTS THIS TIME"
