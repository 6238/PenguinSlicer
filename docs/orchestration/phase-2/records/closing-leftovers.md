# Batch closing-leftovers: what the four final fixes left to one another, and every suite on the final main

Built Sat 2026-11-28 on the branch `phase-2/closing-leftovers`, from `origin/main` at aef2538
(the merge of the wizard's final fixes), by one builder with nobody to ask. The four batches
before it ([final-fixes-wizard](final-fixes-wizard.md), [final-fixes-front](final-fixes-front.md),
[final-fixes-slice-contracts](final-fixes-slice-contracts.md) and
[final-fixes-documents](final-fixes-documents.md)) each kept to their own folders and left
things to the others; this batch could edit any folder. Each item below was checked against
`main` before anything changed, and every change of behaviour began with a test seen to fail.
Times are Pacific.

## The items, one by one

1. **The page reopening at once a progress stream that closed after carrying events**:
   fixed. Checked first: `streamLoop` in `wizard/src/following.js` reset its count of quiet
   closes whenever a stream carried any event, so a stream that gives the `version` and the
   report the page already holds and then closes (a following that has ended on the front
   server) was reopened with no pause, about 36 times a second. A stream is now reopened at
   once only when it brought a progress report above the last one the page holds; otherwise
   after retrying's waits (1, 2, 4 s and on), counted from the last stream that brought one
   (decision 1). Two tests in `wizard/tests/following.test.js`, on the fake clock, failed
   first (the first with 9 streams opened where 2 were expected); the wizard's guide and
   details file say the rule.
2. **The wizard's documents and one fixture quoting the slice service's old sentences**:
   fixed. The guide's out-of-memory sentence, its paragraph saying the slice service still says
   "the print server", its example of a part's warning, its row of what other components owe,
   the details file's paragraph and out-of-memory sentence and its row, and
   `wizard/tests/python/test_make_sliced_files.py`'s `slice.file_gone` sentence now quote what
   the slice service sends. No sentence of the slice service was changed for the guide's
   words: the guide asks for "your CAD program" or "in CAD", and the slice service says "in
   CAD" (decision 2). The contract's example of a part's warning was left (decision 3).
3. **The slice service's guide calling the front server's submission limit a figure its
   builder settles**: fixed; it says 30 submissions a minute for each user and links to the
   front server's table of limits.
4. **The documents batch's "Not done", left to other batches**, each checked:
   - [contracts/README.md](../../../../contracts/README.md)'s "what phase 2 builds is marked in
     each contract as to be built": fixed; it says what a later phase adds is marked where it
     appears, with its phase (decision 8).
   - [settings-table.md](../../../../contracts/settings-table.md) line 3 and
     [plate-configuration.md](../../../../contracts/plate-configuration.md)'s "To be built":
     the text was already fixed on `main` by the slice and contracts batch, which renamed the
     section "The form built in phase 2"; two living documents still linked to the old
     anchor `#to-be-built`, and now point at the sections that hold what they cite: the
     decision map's item 6 (a part's units) at "A part in phase 2", and the wizard's details
     file's "By phase" item 11 (submitting) at "The plate and the submission" (decision 14).
   - The slice service's details file: its eighteen "Built: see ..." stubs of phase 2 are gone
     from "To be built", whose phase 2 subsection now says in one paragraph that nothing is left
     and where each item is described (decision 7); line 13 no longer says the plate
     configuration carries the parts as STL files; line 26 dates what is built rather than
     naming pull request 12.
   - The sliced file's range: "8.8 to 14.1 MB" is "0.08 to 14.1 MB", with a link to the
     architecture, in the wizard's guide and details file and in printer delivery's guide (twice);
     the front server's two documents had it already.
   - The wizard's details file naming under phase 3 something built in phase 2: already true
     on `main` (the wizard's fixer moved it); the plan's phase 3 list still named "the stored
     work tied to its user", and now says it is built in phase 2.
   - The choice about the slice service's last lines at a deploy: each of the slice service's
     and the front server's guides has an item under what is undecided that says what is lost
     and points to the architecture's section, which holds the options and the
     recommendation (decision 10). The front server's guide now counts six points left open.
   - Beyond the list, the front server's fixer had left to the contracts' fixer the row
     `Unknown` of the wizard's contract's table of asking: it now names the front server's
     `lost` record (decision 9).
5. **The card's figure frozen for about 30 s when the slice service dies mid-slice**: the
   front server's waits were checked against its details file, which says of following a slice
   job that a stream that closes is reopened after waits of one second doubling to thirty
   (`FIRST_WAIT_S`, `LONGEST_WAIT_S` in `front/src/penguin_front/following.py`), and the code
   does exactly that. So nothing was changed, and the figure is recorded under Targets missed
   as a target nobody set (decision 6).
6. **A file of 52.4 MB shown for a file the slice service's sentence calls larger than 50 MB**:
   fixed in the sentences. The slice service's `slice.output_too_large` now reads "The sliced
   file of this plate is larger than the 52.4 MB a sliced file may be." and the front
   server's `front.sliced_file_too_large` "This plate's sliced file is larger than 52.4 MB,
   too large to keep.", the limit (52,428,800 bytes, unchanged) counted in the megabytes of a
   million bytes in which the panel shows every size (decision 5). A test in each component
   failed first; the slice service's guide and details file, the front server's details file
   and the wizard's guide and details file say it.
7. **Every suite on the final main**: see [The suites](#the-suites). All passed; nothing
   failed, so nothing needed fixing at its cause.
8. **The walk by hand with the real Orca**, at 320 px and 680 px: done, with a picture of
   every step beside the mockup's in [look/final](../look/final/README.md). It found one defect,
   fixed in this batch: on its first try, a quantity raised after slicing put the new pulley
   over the middle of an elevator block, the page's placement check passed the plate and the
   slice service refused it, "elevator-block-bottom-inner #1 and pulley-v3 #2 are closer than
   5 mm." The cause: `overlap` in `wizard/src/geometry/outline.js` took an edge between two
   corners a rounding apart (the 32-corner coarse outline of the block holds such corners) as a
   separating axis, and such an edge points any way at all, so the pulley's outline, lying
   wholly inside the block's, was judged 20.3 mm from it. Both outlines are now projected on
   each edge's normal (decision 4). Two tests in `wizard/tests/geometry/placement.test.js`
   failed first: an outline with a doubled corner by hand, and the walk's own plate of real
   parts.

## The suites

Every suite on the batch's code, which is `main` at aef2538 with this batch's changes, on
Sat 2026-11-28 between 09:13 and 09:16 (the fast suites) and 08:54 and 09:14 (the others),
Pacific, after `make install` in each component (decision 12). Each run was one plain
`make` target under a time limit on the whole process group; the seeds are those
pytest-randomly and Node printed. "Load" is the one-minute load average at the run's start
and end, on a machine of 8 processors (the container's share). No test failed in any run,
and none was retried or given a longer wait.

| Suite | Run | Order | Passed | Time | Load | Seed |
|---|---|---|---|---|---|---|
| `make -C front test` | 1 | 1st of 9 | 1,121 of 1,121 | 9.7 s | 3.2 to 2.9 | 1633141406 |
| `make -C slice test` | 1 | 2nd | 1,758 of 1,758 | 18.2 s | 2.9 to 2.2 | 1589599009 |
| `make -C wizard test` | 1 | 3rd | 944 Node and 184 Python | 20.5 s | 2.2 to 2.5 | 4251089541 |
| `make -C wizard test` | 2 | 4th | 944 and 184 | 18.7 s | 2.5 to 2.1 | 2136689677 |
| `make -C slice test` | 2 | 5th | 1,758 | 18.8 s | 2.1 to 1.8 | 3309142098 |
| `make -C front test` | 2 | 6th | 1,121 | 7.6 s | 1.8 to 2.1 | 2405745994 |
| `make -C front test` | 3 | 7th | 1,121 | 7.4 s | 2.1 | 310239759 |
| `make -C slice test` | 3 | 8th | 1,758 | 19.8 s | 2.1 to 2.3 | 84935985 |
| `make -C wizard test` | 3 | 9th | 944 and 184 | 18.4 s | 2.3 to 2.4 | 3806902219 |
| `make -C wizard test-browser` | 1, quiet | | 199 of 199 | 90.7 s | 1.2 to 2.6 | 3943399864 |
| `make -C wizard test-browser` | 2, quiet | | 199 | 85.6 s | 2.6 to 2.0 | 3767611856 |
| `make -C wizard test-browser` | 3, quiet | | 199 | 94.6 s | 2.0 to 2.4 | 1608174968 |
| `make -C wizard test-browser` | 4, loaded | | 199 | 131.8 s | 2.4 to 7.2 | 1629150735 |
| `make -C wizard test-browser` | 5, loaded | | 199 | 137.3 s | 7.2 to 7.5 | 330894585 |
| `make -C wizard test-browser` | 6, loaded | | 199 | 137.3 s | 7.5 to 7.7 | 2452296396 |
| `make -C together test` | 1 | | 37 of 37 | 85.5 s | 6.6 to 3.1 | 1659501055 |
| `make -C together test` | 2 | | 37 | 82.0 s | 3.1 to 1.6 | 1357184785 |
| `make -C together test` | 3 | | 37 | 80.7 s | 1.6 to 2.8 | 3311018761 |
| `make -C slice test-upstream` (real Orca, under the lock) | 1 | | 122 of 122 | 203.4 s (pytest 191.5 s) | 2.8 to 3.5 | fixed order |
| `make -C together test-orca` (real Orca, takes the lock) | 1 | | 2 of 2 | 4.8 s | 3.5 to 3.8 | fixed order |

"Loaded" means four `sha256sum /dev/zero` processes, each burning a processor, throughout the
run. The fast suites were also run three times each between 08:41 and 08:44, before the
placement fix of item 8, and all passed (1,121, 1,758, and 942 Node with 184 Python tests;
7.5 to 20.4 s). The wizard's browser suite, the joined suite and the two real-Orca suites ran
on the code with every fix; nothing they run changed after them but documents.

## Decisions made

1. **When a progress stream is reopened at once.** The wizard's details say a stream that
   closes before a final report is reopened "at once and then with the waits of Retrying",
   and are silent on what starts the waits afresh. Chosen: at once only when the stream
   brought a progress report above the last one the page holds; a stream that brought
   nothing new (no event, or only the `version` and the report already held) is reopened after
   retrying's waits, counted from the last stream that brought a new report. The front
   server's fixer suggested waiting when a reopening repeats the same `sequence`, which is
   this rule. Reason: it is the one fact that tells a stream worth reopening at once (the slice
   is moving) from one a server keeps closing; a stream closed by a host's time limit after a
   quiet stretch is reopened a second later, which no user can see, since the card would show
   the same report. To overrule: reset `quietCloses` in `streamLoop` on any event again, and
   find another guard against a server that closes a stream after its first report.
2. **"in CAD" or "your CAD program".** The task said to change any slice service sentence
   lacking words the wizard's guide requires. The guide's rule (under "Who writes the sentences
   of a failure") allows "your CAD program" or "in CAD"; only its row of what other components
   owe said "your CAD program" alone. Chosen: the row now says both, and is owed by printer
   delivery alone; no sentence of the slice service changed. Reason: the guide's own rule
   allows the slice service's words, and the row was the narrower restatement. To overrule:
   change the sentences in `slice/src/penguin_slice/errors.py`, `mesh.py`, `service.py` and
   `plate_configuration.py` to "your CAD program", with `slice/tests/test_errors.py`.
3. **The contract's example of a part's warning.** `contracts/examples/wizard-front/part-record.json`
   carries a not-watertight sentence that is not the slice service's ("This part is not
   watertight: its mesh has 14 open edges in 2 places. ... look in your CAD program ...").
   It is the shape's example, and the wizard's and front server's tests split its first
   sentence from the rest. Chosen: left as it is; the wizard's guide, which quoted it as what
   to expect, now quotes the slice service's real sentence ("Gusset Plate has holes in its
   surface (14 open edges, 2 separate pieces); if the slice fails or looks wrong, repair it in
   CAD."). Reason: the example shows a shape, and the task's item was the slice service's
   reworded sentences, of which this is not one. To overrule: put the real sentence in the
   example and change `wizard/tests_browser/test_parts_step.py` and `wizard/tests/parts-step.test.js`,
   which read its first sentence.
4. **How two outlines are judged to overlap.** The documents say the wizard's check uses the
   slice service's rules and outlines, and are silent on the method; the slice service uses
   shapely. Chosen: separating axes with both outlines projected on each edge's normal, an
   edge of zero length skipped. Reason: the test is then right for any axis, so an edge of no
   true direction can never separate two outlines that overlap; the cost is a second pass over
   the edge's own outline, and the 150-instance check still runs in one pass. No plate was
   added to the shared set of plates: the fault needs a real part's hull, whose doubled corners
   the set's boxes and bracket do not have. To overrule: drop the near-duplicate corners from
   `simplified` instead, or add a plate of the two real parts to the shared set
   (`slice/scripts/make_placement_parts.py`).
5. **The megabyte the user reads for the 50 MB limit.** The contracts count 50 MB as
   52,428,800 bytes; the wizard's guide counts every size on the panel in megabytes of a
   million bytes so that "a megabyte is one size on the panel" (its Send step); the front
   server's guide says the limit is 50 MB "counted as the contracts count a megabyte". Chosen:
   the limit stays 52,428,800 bytes, and the two sentences a user can read about it give it as
   52.4 MB, the panel's count. Reason: the wizard's guide is the one that speaks of what the
   panel shows, and it already chose one megabyte for the panel; changing the panel's count
   instead would make a 7.5 MB part read 7.2 MB. The documents keep "50 MB" where they speak of
   the limit itself. To overrule: count 1,048,576 bytes in `wizard/src/units.js` and
   `result.js`, and put "50 MB" back in `slice/src/penguin_slice/limits.py` and
   `front/src/penguin_front/errors.py`, with their tests.
6. **The card frozen while the slice service is down.** No document sets how long the card
   may keep its figure when the slice service dies. The front server's waits are as its
   details file states them, so nothing was changed, and the figure is recorded under
   Targets missed. To overrule: set a target, then either cap the following's waits lower
   while a slice job is running (`LONGEST_WAIT_S`), or have the front server tell the pages
   "no news" while it cannot reach the slice service.
7. **The slice service's details file's phase 2 stubs.** CLAUDE.md says a built item's text
   moves into the body; the stubs only pointed to the body. Chosen: deleted, with the
   subsection "Phase 2: one machine" kept as one paragraph, since the six slice service build
   records (slice-0 to slice-5) link to its anchor to name the phase. The details file's own
   eleven "Item N of Phase 2, built" links, which led to a paragraph listing no items, now read
   "Built in phase 2" (decision 15). Two living documents
   linked to it for one item each, which the stubs no longer hold: the HTTP interface's
   contract (item 14, the stop) now links to "Asked to stop", and the decision map's row for
   item 5 (every setting that is a parameter, all in advanced mode) to "The table of
   settings". To overrule: delete the subsection too and mend the build records' and the
   details file's links.
8. **The sentence about the contracts in contracts/README.md.** Chosen: "what a later phase adds
   (hosting, signing in with Onshape and signing out in phase 3, the Onshape panel in phase 4,
   printers in phase 5) is marked where it appears, with its phase", which is what the
   contracts do. To overrule: the sentence alone.
9. **The contract's row `Unknown`.** The front server's fixer wrote the words and left them to
   the contracts' fixer, who did not take them. Chosen: added as written, since the front
   server answers a `lost` record so. To overrule: the row alone.
10. **Where the slice service's and the front server's guides name the log choice.** Chosen: a
    short item in each, saying what is lost and pointing to the architecture's section, rather
    than a copy of its options, so that the choice has one home. To overrule: move the section
    into one guide and point the architecture to it.
11. **How the walk was made.** The task asked for a walk by hand. Chosen: the servers started
    by hand as the details file says; the browser driven by a script
    ([walk.py](../look/final/walk.py)) through the joined suite's `Wizard`, so that both widths
    take the same path and every step is pictured at the same moment. Four of the block on the
    first plate, so that the slice lasts about 5.5 s and the refresh falls in its middle. The
    mockup's pictures beside each step are those the wizard's builders took, chosen by step:
    the Parts step empty and listed, the Settings step unchanged, the Layout step all fitting,
    the slicing card, the result, the Send step with no printer paired (phase 2's nearest), and
    the downloaded notification. To overrule: walk it by hand with the script's steps.
12. **A clean state for the suites.** Chosen: `make install` for each component (the
    environments synced, the Orca install checked), the wizard rebuilt by each target that
    needs it, and a clean `git status`; the environments and the 506 MB Orca were not deleted
    and made anew. To overrule: delete the `.venv` folders and `slice/tools/` first.
13. **The review's findings.** The blocking finding (two links to the emptied "Phase 2: one
    machine", and decision 7 counting three build records where there are six) was real and is
    fixed as decision 7 says. Of the minor findings: the zero-length-edge skip in `overlap` is
    an equivalent mutant, as said (on a zero normal both projections are 0, and `0 > 0` never
    separates); kept as a shortcut, with a comment saying so, rather than a test that cannot
    tell it apart. The front server's guide now says its sentence gives the limit as 52.4 MB.
    The slice details file's paragraph on `slice.output_too_large` is wrapped; its lines near
    167-168 were already wrapped, and its other long lines are table rows. The look page's
    title now says a script drove the walk. Declined: the not-watertight sentence in
    `contracts/examples/wizard-front/part-record.json` stays, for the reason of decision 3,
    and because the two wizard tests that read it check that a warning of two sentences is
    split into what is wrong and what to do, which the slice service's real sentence, one
    sentence, would no longer test.
14. **The second review's findings.** The blocking finding (two living documents linking to
    the plate configuration's removed `#to-be-built`) was real: item 4 had checked the
    section's text and not the links into it. Fixed as item 4 says; a check of every relative
    link and anchor in the tracked Markdown files now finds none broken in a living document:
    the broken ones left are all in the historical briefs, results, fixes, records and reviews
    under `docs/orchestration/`, which point at files and sections of their day and are not
    edited. Of the minor findings:
    the slice details file's line of 154 characters in the `slice.output_too_large`
    paragraph is wrapped (round 1 wrapped the paragraph's start and missed this line); the
    `minQ > maxP` test in `overlap` is an equivalent mutant (two touching outlines are 0
    apart by the edge distances either way), so it gets a comment saying why the strict
    form stays, not a test that cannot tell the two apart. Nothing declined.
15. **The third review's findings.** The blocking finding was real: no test checked that a
    stream's reopen waits grow past 2 s, and the reviewer's mutant (`retryWaitS(Math.min(
    quietCloses, 1), random)`, every wait capped at 2 s) passed all 944 page tests. The test
    "a stream that keeps closing after repeating the report the page holds..." in
    `wizard/tests/following.test.js` now follows eight quiet closes on the fixed clock
    (random 0.5, no spread) and checks each reopening comes at 1, 2, 4, 8, 16, 30, 30 and 30 s
    and not a millisecond before; with the mutant it fails ("not before the 4 s wait"),
    without it it passes. The wizard details file's test list under "Progress streams" says
    so. Of the minor findings, all four fixed: the front server's slice stand-in now answers
    `slice.unknown_job` with the slice service's sentence ("...; it may have expired."), its
    remedy ("Send the slice again.") and its stage (`fetching`); the slice details file's
    lines 13 and 26 are wrapped; the decision tags lost with the stubs are back on the
    paragraphs that carry them ("Going on without its page" [D95, D96, D297], "Remembered for
    two hours" [D90, D100, D298, D299], "The list of slice jobs" [D296]); and the eleven
    "Item N of Phase 2, built" links read "Built in phase 2". The item numbers in "Where it
    stands" ("Items 5 and 6 ...") are left as plain words: they name the build order of the
    six build records. To overrule the last: restore the numbered list in "Phase 2: one
    machine" and the links.

## Targets missed

- **The slicing card keeps its last figure while the slice service is down, and for up to
  30 s after it is back.** Nobody set a target. The front server reopens the slice service's
  stream after 1, 2, 4, 8 and 16 s, then every 30 s, and keeps the page's stream alive with
  comment lines meanwhile, so the page sees no failure and shows no "no news"; it learns of
  the restart only when the new slice service process answers the slice job unknown. With the
  slice service down 22 s (the final review's walk) the next try comes at 31 s from the loss,
  9 s after it is back; down 32 s, the try after 31 s fails and the next is at 61 s, 29 s after.
- **The third review's fixes (decision 15) were merged without a further review.** After them
  the fast suites passed twice in random order on the branch (slice 1,758 in 16.5 s and
  16.9 s, front 1,121 in 7.8 s and 7.5 s, wizard 944 page tests and 184 tool tests in about
  12 s each) and again after merging main; the browser, joined and real-Orca suites were not
  rerun for them, since they change one page test, one front server fake and documents.

## Not done

- No plate of nested outlines was added to the shared set of plates (decision 4).
- The contract's example of a part's warning still holds a sentence the slice service does not
  write (decision 3).
- The walk is a script kept with its pictures, not a test of any suite: the joined suite's
  real-Orca browser walk covers one part, not the refresh or the quantity changed after slicing.

## For the owner to look at

- [The walk's pictures beside the mockup's](../look/final/README.md), at 320 px and 680 px.
- In the running page: put four Elevator Block Bottom Inners and one Pulley v3 on a plate,
  slice, go back to Parts, raise the pulley to 2 and press the Preview circle: the new pulley
  is placed clear of the blocks and the plate slices.
- The two sentences of decision 5, "larger than the 52.4 MB a sliced file may be" and "larger
  than 52.4 MB, too large to keep", beside Download's "(52.4 MB)" for a file at the limit.
