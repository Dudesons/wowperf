---
paths:
  - ".github/workflows/*"
  - "tests/parts.py"
  - "tests/conftest.py"
---

# The gate

Read with `CLAUDE.md`. `.github/workflows/gate.yml` runs on every push to `main` and on every pull
request. The end-to-end tests never run there: they need credentials and spend a shared quota.

## Its jobs

| Job | What it does |
| --- | --- |
| `tests` | the offline suite in parts, `pytest --part 1/3` and on, each on a runner of its own |
| `checks` | the lint, the types, the documents (`tests/design_index.py`), and the wheel, opened to check that it carries the templates |
| `gate` | succeeds only if every other job did |

- **`gate` is the check `main` requires, by that name.** Renamed, it leaves every pull request waiting
  for a check that never comes. It keeps `if: always()`: GitHub counts a required check that was
  skipped as passed.
- **A job added is a job `gate` needs**, in its `needs` and in the results it compares. Out of them, it
  can fail under a green gate.
- **A skip is a step's, never a job's.** A pull request that changes `docs/` alone skips the suite that
  way, so no test may read `docs/`. The documents are checked all the same.
- **A test's part is told from its id** (`tests/parts.py`): no list is kept, and a new test is in one
  part from its first run. To change how many parts there are, change `matrix.part` and the number
  after `--part`; `tests/test_parts.py` fails while they disagree.
- An action is pinned to a full version, and `uv sync --locked` refuses a lock file out of date.

## When it is slow

1. **Read each job's time, and the slowest tests its log lists**, before touching anything.
2. **Never judge a change by two runs of the gate.** One test took from 4.6 to 12.7 s from one runner to
   the next (measured 2026-12-29). Run both versions on one machine at once, and compare the CPU time
   of the tests (`time.process_time`), which a busy disk moves less than the clock.
3. **Look for work done again before cutting further**: a lab built by every test, rows inserted one by
   one, a base opened to write only to be read. `code.md` says how a test avoids each.
4. **Then add a part.** Each costs some 25 s of installing and collecting whatever it runs, so parts
   stop paying long before the tests run out.

A test is never removed, skipped or marked to make the gate faster.

## When it is red

Read the log of the job that failed, not of `gate`, which only repeats it. Run the test named by its
id, without `--part`. A test that fails there and passes here is a defect to find, of the test or of
the code: running the job again until it is green hides it.

**Set `GITHUB_ACTIONS=true` to see here what a command prints there.** Typer then colours its help and its
refusals, and splits an option in escape codes: `--zone` is no longer in the text. A test reads such output
through `plain` (`tests/test_cli.py`); without it, the test passes on a desk and fails in the gate.
