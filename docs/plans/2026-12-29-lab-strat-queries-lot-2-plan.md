# The kills of one character, a ceiling in points, and a request: implementation plan

> Built task by task in one session, test first. Spec: `2026-12-29-lab-strat-queries-design.md` section 4. The pull
> request that builds the last task moves what it settled there and deletes this file.

**Goal:** `lab references` can load the kills of one character, spend no more than a number of points, and say what is
missing without spending anything.

**Constraints:** no name of a player, guild or server in a page, a test, a commit or a printed line. The schema version
does not move. `CLAUDE.md` keeps to its byte budget. No paid read without the owner's word.

## Task 1: the ceiling and the estimate

Files: create `src/wowperf/lab/ceiling.py`, `tests/lab/test_ceiling.py`; `provision.py` takes a `Client`, a protocol of
`execute` and `last_quota`, in place of `WclClient`.

- `spent(ledger)`: the priced queries, and 3.5 for each reset the run crossed.
- `Capped(client, most)`: a `Client` that raises `CeilingReached` in place of a request once less than 8 points are left.
- `estimate(duration_ms)`: 6 points a minute.
- Tests: the last request allowed keeps the total under the ceiling at the dearest page's cost; a reset; a free request.

## Task 2: the draw under the ceiling

Files: `references.py`, its tests, `cli.py`.

- `fetch_kills` is the loop `draw_references` holds today, over any kill with a report, a fight and a length.
- A kill to fetch whole whose estimate does not fit is `left`; one on disk is tried, since it may cost nothing.
- The estimate is said before the first kill. The closing line counts what was left.
- Tests: some fit and some do not; a run that stops inside a kill; a board read that reaches the ceiling.

## Task 3: the kills of one character

Files: `queries.py` (`CHARACTER_KILLS_QUERY`), `character_runs.py` (`build_ranked_kills`, sharing its checks with
`build_ranked_runs`), create `src/wowperf/lab/character_kills.py`, `cli.py`, tests of each.

- `sort_kills`: no public log, a report of ours, held under another report, twice in the ranking, or to fetch; newest
  first.
- A ranking that counts more kills than it lists is said.
- Tests: each state; any raid size; no comparison reads these kills; `drawn` is false; no name is printed.

## Task 4: the request

Files: create `src/wowperf/lab/ask.py`, `cli.py`, tests.

- Kills held, missing, estimated, and the command; no request is made, and the credentials are not read.
- Tests: some held, all held, none held (the cost is not known), a character.

## Task 5: the documents, a review, the whole suite, the pull request
