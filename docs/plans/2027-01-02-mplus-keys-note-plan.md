# The note of the page of keys: implementation plan

**Goal:** `wowperf keys page` opens on a character's note, and judges each of its points once.

**Spec:** `docs/plans/2026-12-30-mplus-keys-base-design.md`, section 8.1. One pull request, built test first.

**Constraints:** no figure from a note's prose; no name but the character's on the page; the keys never import the lab;
test names from the sanctioned set.

- [ ] **1. One way to deal at random.** `src/wowperf/domain/chance.py` takes `DEALS`, `SEED` and `deals` out of
  `lab/measures.py`, and adds `as_large(gap, before, now)`, how many deals make a gap as large as the real one. The lab's
  `judge` uses it. Its tests pass unchanged but for their imports. Test: `tests/domain/test_chance.py`.
- [ ] **2. A measure has a name a note can write.** In `keys/page_model.py`, `MeasureRow.key` is `buff.195181` or
  `key.party_deaths`, and `Mark` carries `gap`, the character's figure less the sample's median. Tests:
  `tests/keys/test_page_model.py`.
- [ ] **3. The file.** `keys/notes.py`: `notes_folder`, `latest_note` (a file of the folder whose name is not a note's is
  refused, so that a slip in a date never gives a page without its note) and the grammar. Tests:
  `tests/keys/test_notes.py`.
- [ ] **4. The verdict.** `keys/followed.py`: `opening(page, note, day)` checks the figures and gives each point its
  `Outcome`: `draft`, `waiting`, `too_few_before`, `better`, `worse`, `unclear`, or none without a measure. Tests:
  `tests/keys/test_followed.py`, each edge on both sides.
- [ ] **5. The page.** The note comes first, in French; the header and the method say what is judged and how. The command
  says which note it read, or that there is none and where one would go. Tests: `tests/keys/test_page.py`,
  `tests/keys/test_page_cli.py`.
- [ ] **6. The purge** takes a guest's notes, and counts them. Tests: `tests/keys/test_purge.py`,
  `tests/keys/test_keys_cli.py`.
- [ ] **7. The message where there is no base** names `keys load` where raw answers are there to fill one. Test:
  `tests/keys/test_page_cli.py`.
- [ ] **8. Real keys**, on a private copy: the page opens on a draft, then on the same note dated earlier, and how often
  each outcome occurs is reported. Then the whole suite, a review, and this plan closes.
