# Record of batch "rename-and-documents": the term, the documents as a set, and the guide to the build

Built Wed 12-02 21:27 PT to Wed 12-02 21:40 PT, on the branch `feedback/phase-2-review` in the
worktree `.worktrees/fb-integrate`, after [invalidation-review](invalidation-review.md), from
items 9, 10, 25 and 26 of [the owner's feedback](../../../phase-2-review-feedback.md) and the
documents of the whole feedback. Only documents and one style sheet's comments (then put back)
were changed; no screen changed, so there are no pictures.

## What was built, item by item

- **Item 9, the term.** The earlier batches had renamed almost everything. This batch found
  what was left with a search across line breaks, and changed it: the wizard's guide's
  departure line (the mockup's name now "another name"), and in the wizard's details file the
  mockup's style sheet note, a test list's "no sentence saying …", three rows of the table of
  the mockup's decisions, the item 9 row, two test descriptions, the reload paragraph and the
  "By phase" item 4, each "advanced mode" broken over a line. `wizard/src/css/panel.css` was
  edited and then put back (decision 1).
- **Item 2's set of documents.** Checked, against one another and the code, every figure and
  name the feedback changed; fixed what disagreed:
  - [the table of settings](../../../../contracts/settings-table.md): the stale "(as built, 338
    parameters and 14 not offered, 370 kB and 34 kB)" removed; the size compressed now about
    34 kB, measured on the slice service's `table.json` (374,608 bytes, 35,193 gzipped);
  - [the plate configuration](../../../../contracts/plate-configuration.md): the 1 MB limit of
    a plate configuration no longer *proposed* but accepted by the owner (item 23);
  - [the architecture](../../../architecture.md): the 6,000 MB ceiling stated as the accepted
    starting figure (item 23, twice), and the cookie's groups capped by size (item 24) under
    "To confirm before building on it";
  - [the plan](../../../plans/penguin-slicer-plan.md): phase 2 reviewed and its feedback built,
    in the summary and in "Where things stand", dated Wed 2026-12-02; the four free-text settings
    named in the phase 1 direction "keep reachable every slicing setting" (item 27); "the
    proposed ceiling" now the starting ceiling of 6,000 MB;
  - [the repository's README](../../../../README.md): phase 2 reviewed and its feedback built,
    with a link to the new guide;
  - [printer delivery's guide](../../../../delivery/README.md): the Send step with no printer
    paired says the sliced file cannot be sent directly and links to the instructions (item 17),
    no longer "links to the printer details";
  - [the wizard's details](../../../../wizard/README-details.md): the Layout view's row says parts
    up to 157,284 triangles, measured at 150,000, as the guide does;
  - [CLAUDE.md](../../../../CLAUDE.md): the contracts' two scripts and that the fast suites run
    them.
  Found agreeing, unchanged: four waiting slice jobs and the fifth busy; 7,864,320 bytes and
  7,864,321 refused; 157,284 triangles; the megabyte of 1,048,576 bytes; "50 MB"; 334 settings;
  lines gathered every 5 seconds and the stop that waits at most 10 seconds; the cookie's
  3,800 bytes; shadows for spacing and footprints for the margin; the Infill and Walls lists;
  one column and 480 px; no countdown; the service's two sentences; the Send step's message.
  CLAUDE.md's table already listed `look-panel-feedback`, `look-panel-2` and
  `look-invalidation` and the term "advanced settings".
- **Items 25, 26 and 10.** Item 25 was already stated as accepted in the front server's guide
  and details (batch front-1). Item 26: the wizard's guide and details state the memory at the
  heaviest plate as accepted by the owner on Wed 2026-12-02, looked at again only if users
  report a problem. Item 10: the Layout view's row in both say the owner found the Layout step
  "very good" on a MacBook Air in first testing on Wed 2026-12-02, with no figure, the 30
  frames a second at 150 instances still unmeasured.
- **The guide to the build**, [docs/phase-2-feedback-review-guide.md](../../../phase-2-feedback-review-guide.md):
  one section per item in the feedback's order, what falls short in one place, nineteen
  decisions the owner may want to overrule, and how the build was made and checked. The list of
  records is [the build's folder README](../README.md). The one sentence added at the top of
  [the guide for the owner's review](../../../phase-2-review-guide.md) links it.

## Decisions made

1. **`wizard/src/css/panel.css` keeps the mockup's three comments with the old name.** The
   wizard's page tests hold the file byte for byte equal to the mockup's style sheet, which is
   never edited (`tests/page.test.js`, "the panel's style sheet is the mockup's, byte for
   byte"; batch join's decision 6). Edited first, the test failed (run of Wed 12-02 21:32 PT);
   the file was put back (commit `172ba3f`). So the search of `wizard/src` finds these three
   comments and nothing else.
2. **The anchors `<a id="advanced-mode">` in the wizard's guide and details stay.** Links from
   records of the past, which are not edited, land on them.
3. **Tests that assert the old name never appears keep it** (`tests/settings.test.js`,
   `tests_browser/test_settings_step.py`): a test name and an assertion are not renamed, by the
   assignment, and they need the old words to look for them.
4. **The legacy "Overrides" table of the plate configuration's contract keeps its own values**
   (infill 10 to 100 without 50 and 90, walls 2, 3, 4, 6): it is the form before phase 2, which
   the slice service no longer reads, kept for its example; it is not the wizard's quick
   changes.
5. **A sentence of the mockup's name is rephrased, not quoted**, in the living documents ("the
   mockup gives it another name"), so the search of the living documents finds nothing.
6. **"Where things stand" in the plan is dated Wed 2026-12-02**, the day of the review and the
   build.
7. **The guide's "Try" lines are things the owner can do in the running copy**; where nothing can
   be seen on the screen (items 18, 19, 21, 24), the guide says so and points to the suite or
   the pictures.

## The search

The living documents, with every line break and comment marker allowed between the two words,
and `wizard/src`, `front/src`, `slice/src`; records of the past excluded as the assignment lists
them:

```
python3 wrapsearch.py   # regex advanced(?:\s|//|#|\*|-->|<!--|>)*\s+mode, case ignored
```

Result, Wed 12-02 21:40 PT:

```
wizard/tests_browser/test_settings_step.py:359: 'advanced mode'
wizard/src/css/panel.css:184: 'Advanced mode'
wizard/src/css/panel.css:417: 'advanced mode'
wizard/src/css/panel.css:419: 'advanced mode'
wizard/tests/settings.test.js:142: 'advanced mode'
wizard/tests/settings.test.js:154: 'advanced mode'
```

Every hit is a test that looks for the old name or the mockup's byte-for-byte style sheet
(decisions 1 and 3). With those two excluded, the plain search finds nothing:

```
grep -rniI "advanced mode" CLAUDE.md README.md docs/plans docs/architecture.md docs/guides \
  docs/phase-2-feedback-review-guide.md contracts together slice front wizard delivery \
  --exclude-dir=.venv --exclude-dir=node_modules --exclude-dir=dist \
  --exclude-dir=tests --exclude-dir=tests_browser --exclude=panel.css
(no output)
```

## Suites run

Wed 12-02, Pacific time, in this worktree:

- `make -C slice test-parallel WORKERS=2` (Wed 12-02 21:33 PT): 2,094 passed, 14.4 s.
- `make -C front test-parallel WORKERS=2` (Wed 12-02 21:33 PT): 2,032 passed, 11.7 s.
- `make -C delivery test-parallel` (Wed 12-02 21:33 PT): 1,936 passed, 10.9 s.
- `make -C wizard test` (Wed 12-02 21:32 PT): 1,372 of 1,373 page tests passed, the one failing
  the panel's style sheet against the mockup's (decision 1); after the file was put back
  (Wed 12-02 21:36 PT): 1,373 page tests and 320 tools' tests passed.
- `contracts/scripts/check_user_words.py` and `contracts/scripts/make_nesting_plates.py --check`
  (Wed 12-02 21:36 PT): ok, ok.
- Links: every relative link and anchor in the files changed here was checked by a script; all
  land.
- Not run: the browser suite and the joined suite, since no code changed after
  [invalidation-review](invalidation-review.md) ran them (340 and 92 passed, Wed 12-02 20:55 to
  21:20 PT).

## Targets missed

None.

## Not done

- No pictures: nothing a user sees changed in this batch.

## Needed from another lane

None.

## For the owner to look at

- [The guide to the build](../../../phase-2-feedback-review-guide.md), above all "Decisions the
  builders made that the owner may want to overrule".
- The three comments of the wizard's style sheet that keep the mockup's old name (decision 1).
