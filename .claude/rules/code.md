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

# Testing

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
