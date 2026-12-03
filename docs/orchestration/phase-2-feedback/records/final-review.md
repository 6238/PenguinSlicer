# The final review's findings, and their fixes

Each round of fixers appends a section here, one per area: each finding, what was found
when it was checked, and what was done, or why not.

## Round 1, contracts

Written Wed 12-02 22:09 PT. All three findings were documentation only, and each was
checked against the code before it was fixed; none changed what a component does, so no
test was written for them. The contract's own check,
`python3 contracts/scripts/check_user_words.py`, reads the error report's tables and
passed after the edits ("ok").

1. **The contract and the guide quote words the wizard's over-size sentence does not say
   (minor, item 20).** Found true: the wizard's `partOverSize` in
   [wizard/src/sentences.js](../../../../wizard/src/sentences.js) says "bracket.stl is
   7.6 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added.", while "larger
   than 7.5 MB" is the front server's and the slice service's. Done: the row
   `wizard.part_over_size` in [the error report](../../../../contracts/error-report.md)
   quotes the wizard's own sentence, and item 20 of
   [the review guide](../../../phase-2-feedback-review-guide.md) quotes both, saying whose
   each is.
2. **The contract says the service's words never say whose doing the failure was
   (minor, item 21).** Found true: "Something went wrong inside PenguinSlicer." does say
   the failure was PenguinSlicer's, as the owner asked. Done: the contract now says the
   words say the failure was PenguinSlicer's, name no component and never blame the user;
   decision 10 of the review guide says they name no component and do not blame the user.
3. **The error report's contract says every code is listed in the component's guide
   (minor, item 21).** Found true: a guide holds no error codes by the rule in
   [CLAUDE.md](../../../../CLAUDE.md), and the same contract's section on kinds says the
   details file. Done: the sentence says "details file".

## Round 1, slice

Written Wed 12-02 22:31 PT. Each finding was checked against the code first. Tests were
changed first and seen failing for the right reason before each code change. Pictures of
the changed words are in [look/final-slice/](../look/final-slice/README.md).

1. **"new plate" still told the user (minor, items 1 and 2), and 2. the slice service's
   limit and remedy sentences still said "new plate" (minor, items 1 and 2).** Both found
   true, and they were one fault. Ruling: one wording for printing some instances another
   time, the wizard's Parts step's: "print the rest later" (or "print them later"), and the
   two limits said as what "can be printed together". Done:
   - The slice service: "This plate has 151 instances; up to 150 can be printed together."
     with "Lower some quantities and print the rest later."; "This plate uses 26 different
     parts; up to 25 can be printed together." with "Use fewer different parts and print the
     rest later."; out of memory, "Remove some instances or the largest part and print them
     later."; sliced file too large, "Remove some instances, print them later, and slice
     again."; two instances too close, "Spread the instances out (or press Arrange), or
     remove some and print them later; then slice again." (with supports, "turn supports
     off," added).
   - The wizard's Layout step: "Press Arrange to make room, or lower some quantities and
     print the rest later.", and the same words in Arrange's partial-fit offer and note.
   - The front server's own refusal of a sliced file over 50 MB said "split its parts over
     two plates": it now says the slice service's words for the same limit, with a test
     seen failing first.
   - The test that held the old words, `test_no_report_says_a_second_plate_and_another_plate_is_a_new_plate`,
     is now `test_no_report_says_new_plate_and_printing_another_time_is_later`: no report says
     "new plate" or "second plate", and exactly the six codes' remedies say "later". The
     real-Orca suite's assertion on the supports remedy follows (not run: no Orca change).
   - The guides, details files and contracts that quoted the old words follow
     (slice, wizard and front server guides and details,
     [the slice HTTP interface](../../../../contracts/slice-http-interface.md),
     [the sliced file](../../../../contracts/sliced-file.md)). The wizard's guide had said a
     timeout's remedy was "fewer instances or a new plate"; the slice service's remedy is
     "Try again, or slice fewer instances at once.", which the guide now quotes.
3. **Two comments said the gathering runs once a minute (minor, item 19).** Found true.
   Done: both say every 5 seconds.
4. **A cursor from another process counted as a receipt (minor, item 19).** Found true
   as described: `LogBuffer.read` counted `min(after, last)`. Done: a receipt counts only an
   `after` no greater than the highest `n` this process has handed out in an earlier answer;
   a larger one receives nothing, and the front server's asking from 0 that follows gathers
   as before (the front server needs no change). New tests in `tests/test_log_buffer.py`
   (`test_an_after_this_process_never_handed_out_is_no_receipt` at 3, 500 and eighteen
   nines, `test_an_after_past_the_lines_handed_out_counts_none_of_them`), seen failing
   first; the tests of the wait in `tests/test_cli.py` now ask from 0 first, as the front
   server does. The contract's "Gathered before it exits" steps 2 and 3, the slice details
   and the slice guide say so.
5. **Past the work bound, a plate the wizard shows as fitting is refused as too close
   (minor, item 14).** Found as described, and allowed by the contract's "A bound on the
   work"; already recorded for the owner in [slice-2](slice-2.md). Not built: no part in the
   repository comes near the bound, and the finding itself says the remedy, if it is ever
   met, is a sentence of its own, not a change now.
6. **The estimate's error stated two ways (minor, item 15).** Found true. Ruling: the
   measured figure, "within about a factor of two on the plates it was fitted to, and five
   times over on the 100 spacers", in the slice guide, the contract
   [progress report](../../../../contracts/progress-report.md), the plan, the wizard's
   details and a wizard test's comment. The owner's ruling paraphrased in the slice guide
   now says "an estimate this far off (five times over on the 100 spacers)".
7. **"today" in living documents (minor, items 18 and 19).** Found true. Done: every
   "Built today" marker in the slice guide is "Built", and its other "today"s are "as
   built" or dropped; the wizard guide's "today 240 seconds", the wizard details'
   "today's 157,284" and the pairing guide's two uses (now "as of Wed 2026-12-02" and "until
   they are") go too.

Suites run after the fixes: slice fast suite 2,097 passed; front server fast suite 2,032
passed; wizard fast suite 1,373 page tests and 320 tool tests passed; both contract
scripts "ok"; the joined suite (run because the receipt is part of how the front server
and the slice service talk) 92 passed. The real-Orca suite was not run: no Orca call
changed, only the wording one of its assertions checks.

## Round 1, front

Written Wed 12-02 22:43 PT. One finding answered with a ruling, two fixed. No change a user
can see, so no pictures.

1. **An earlier slice job's file is still served by its id after the plate changed and was
   sliced again (minor, item 22).** Found as described: `GET /api/slices/<slice>/file` and
   `/summary` answer each stored slice job with its own file and details for its two hours,
   whatever later slice job of the same plate is stored, and a slice job whose plate changed
   while it ran is stored like any other. Ruling: not built. (a) Item 22's scope for the
   front server is that it "never answers a request for a plate's sliced file with one made
   from an earlier plate configuration". No request names a plate; a request names a slice
   job and is answered with that slice job's own file, never another's, which
   `tests/test_no_old_sliced_file.py` holds. The owner's worry, "the user getting
   out-of-date information", is about what the user is offered, and the finding itself
   shows that in every case tried the wizard never offers, shows or sends an earlier slice
   job's file: the only way to reach one is a hand-made request carrying an id that only the
   user's own page ever held, for the user's own file, within its two hours. (b) The front
   server does not know which slice jobs belong to one plate: its records hold the slice
   job, the group and the description, not the plate's id. Retiring earlier slice jobs would
   need the plate's id in every record, a search of the user's records each time a sliced
   file is stored, and a rule for an earlier slice job whose file a print in progress still
   keeps (phase 5's prints keep a file past its two hours); that is not a small fix, and it
   would change the phase 5 rules for keeping a file, which nobody asked for. Left for the
   owner to look at if a request by slice job is ever to mean "only the plate's latest".
2. **The cookie cap's tests do not hold the line at 3,800 bytes (minor, item 24).** Found
   true: both hand mutants (`< COOKIE_SIZE_LINE_BYTES + 200` in the first check, `<=` in the
   search) passed the tests in `tests/test_identity.py` and `tests/test_groups.py`. Done:
   `sealing_to` in `tests/test_identity.py` tunes the last group's name so the first groups
   seal to a cookie of an exact size. `test_a_full_list_is_kept_whole_only_when_its_cookie_is_under_3800_bytes`
   seals full lists of 3,798, 3,800, 3,802, 3,900 and 3,998 bytes: kept whole only at
   3,798, one group fewer, under the line, otherwise.
   `test_the_search_keeps_a_prefix_under_the_line_and_never_one_on_it` puts three more
   groups after a first part of 3,798, 3,800 and 3,802 bytes: the search keeps that part only
   at 3,798. 3,798 is the nearest size under the line a seal can make: an unpadded base64
   text is never one character over a multiple of four, so 3,799 cannot be made. Seen
   failing: the `+ 200` mutant fails four of the new cases (3,800 to 3,998), the search's
   `<=` fails the search at 3,800, and the first check's `<=` fails the full list at 3,800;
   `cookie.py` itself is unchanged. The details file's list of the cookie's tests says so.
3. **The fast suite's time and count stated three ways (minor, item 25).** Found true, and
   worse than stated: measured now, Wed 12-02 22:40 PT, at 2,040 tests (the eight new cases
   above added) and a load of 2 to 3.5, `make -C front test` took 16.7 and 18.7 s on one
   worker and `make -C front test-parallel` 11.1 and 11.8 s on two. The owner's 7 to 10 s
   was measured at 1,028 tests; the time has doubled with the suite. Ruling: the owner's
   ruling stands and nothing is built to make the suite faster, but no document says the
   present time meets 7 to 10 s. Done: the front guide, the front details and the owner's
   guide (item 25, "What falls short" and the suites table) give the same figures, 2,040
   tests, 17 and 19 s on one worker, about 11 s on two, and say the time on one worker on
   a machine with nothing else running is not measured. For the owner to look at: whether
   17 to 19 s on one worker still counts as "seconds".

Suites run after the fixes: the front server's fast suite, 2,040 passed, twice on one
worker and twice on two. The joined suite was not run: nothing in how the components talk
changed.

## Round 1, wizard

Written Wed 12-02 23:18 PT. Each finding was checked against the code first; each real fault
got a test seen failing for the right reason before the fix. Decisions and the suites are in
[the batch's record](wizard-r1.md); pictures of the changed screens at 320 and 680 px are in
[look/wizard-r1/](../look/wizard-r1/README.md).

1. **The 3D view jumps by 87 to 105 px at the release of a turn or drag (blocking, item 11).**
   Found true by reading: the messages above the view were held during a drag and drawn at
   the release. Done: the status line above the view, one line whose height never changes,
   now says what holds Next at the top in the red message's style; the red messages sit under
   the view, where the mockup has them; everything is drawn at every movement; and the step
   never grows shorter while the user is on it, so messages that go never pull a scrolled
   panel down. Browser tests at 320 and 680 px hold the view's place on the screen through
   several drags in a row (making, changing and ending a problem) and with the panel scrolled
   to its end; the second was seen failing with the step's height not kept.
2. **The Parts step's message out of sight (minor, item 2).** Found true (test failing at
   y = -157 and -175 px). Done: the step's red messages are pinned at the top of the panel's
   body while the list scrolls. Bringing the message into view by scrolling was tried first
   and lost to the browser scrolling the focused field back into view after Tab.
3. **The Preview tab after turning Supports on submits a plate the service refuses (minor,
   item 14).** Found true: the tab is held by the check's last answer, and the check of the
   wider spacing answers a moment after the change. Done: entering the Preview step, which
   already waits for the check, submits nothing when the check holds the plate and goes to
   the Layout step with "Not sliced: the layout needs a change first.". Node test seen failing
   first (one submission).
4. **The stale "Arranged 4 instances." beside a collision (minor, item 13).** Found true.
   Done: a green note of what the wizard did goes at the user's first move or turn. Node tests
   for a move and a turn, seen failing first.
5. **"7.6 MB" for 7.5002 MB (minor, item 20).** Found as described, and not built: rounding up
   is the contract's rule for every size a user reads, chosen so a file over a limit never
   reads as the limit ("is 7.5 MB … takes parts up to 7.5 MB, so it was not added" would
   contradict itself), and it is already decision 14 of
   [the review guide](../../../phase-2-feedback-review-guide.md) for the owner to overrule.
6. **"a new plate" in three Layout step sentences (minor, items 1 and 2)** and 11. **the same
   in the slice service's remedies.** Already fixed by the slice round above ("print the rest
   later"). The rest of 11, **"The slicer is restarting"**: not built. It is the one exception
   the error report's contract allows, where the user waits during a deploy; it says why the
   slice waits and names no part of the service. Added to the review guide's decisions to
   overrule (decision 20).
7. **Words lag the colour when red messages show at the press (minor, item 13).** Fixed by
   finding 1: the status line and the messages are drawn at every movement whatever showed at
   the press; a browser test drags a third instance onto a problem already shown and reads
   the new words while held. The review guide's shortfall and decision 3 are rewritten.
8. **Item 22's cases lack Brim (minor).** Done: the row "Settings: a quick change (Brim)"; it
   passed at once, as the finding expected (the rule holds by construction).
9. **A part removed while the join places new instances (minor, item 12).** Found true and
   worse than read: a Node test removing either part while a join waits for a new instance's
   place showed a layout failure to the user in both cases. Done: the removal runs in turn,
   after the change running; a change that would next ask the worker about the removed part
   (which the worker forgets at once) stops quietly before asking, or on a failed answer
   while a part on the plate is no longer listed; the removal then tidies and checks the
   plate, and the next join places what the quantities still want.
10. **Whether the sliced plate stands, worked out at every reading (minor, item 22).** Done:
    the answer is kept until the stored plate (a revision the storage module now gives), the
    configuration or the slice followed changes. Node test seen failing first (seven readings
    of the stored plate for six readings of the model); a change of the plate or of the
    configuration is seen at the next reading.
12. **The guide says the message appears at the moment the instances turn red (blocking,
    item 13).** True of the old build. Now the build does what the sentence says; the
    sentence names the status line at the top and the message under the view.
13. **Guides say sentences never send the user to a person, and printer delivery uses old
    words (blocking, item 21).** Found true. Done: the wizard's guide and details and the
    slice service's guide state the two kinds of failure and the service's two sentences
    naming the PenguinSlicer team; the wizard guide's row of work needed from printer delivery
    is dropped.
14. **150,000 triangles (blocking, item 20).** Done: 157,284.
15. **"plate" not used for the user's work (minor).** Done: the guide says the panel does not
    use "plate" broadly, and names the count line and "This plate is too large to slice." as
    sentences that still say it.

Suites run after the fixes: the wizard's fast suite (1,380 page tests and 320 tool tests
passed), its browser suite (344 passed), both contract scripts ("ok"), and the joined suite
(92 passed).

## Round 1, together

Written Wed 12-02 23:30 PT (2026-12-02, Pacific).

1. **The stand-in Orca still writes the same bytes for every plate (minor, item 22).** Found
   true: `slice/tests/fake_orca.py` wrote one G-code for every plate, so the joined suite
   could tell slice jobs apart only by their details' `slice`, and the request in
   [the invalidation review's record](invalidation-review.md) had no taker. Built, not
   deferred (commit `972fd77`): the stand-in now writes, after the G-code's header, the
   line `; fake orca plate:` naming each build item's object and transform, as read from
   the plate 3MF Orca is given. The slice service's fast suite has
   `test_the_stand_ins_sliced_file_tells_one_plate_from_another_by_its_bytes` (the same
   plate twice gives the same G-code, a moved instance other G-code differing only in that
   line), seen failing before the change. The joined suite's two item 22 scenarios in
   `together/tests/test_browser_scenarios.py` now check that the downloaded bytes are the
   changed plate's sliced file and that its placement line differs from the out-of-date
   sliced file's; the second scenario is now marked `keep_sliced`. Both were seen failing
   against the old stand-in (no placement line) and passing with the new one. The joined
   suite's guide, the slice service's details and the front server's details say so.

   Ruling: the line lives in the G-code rather than a new archive member, since the slice
   service's checks of the archive and the page's layer preview both read the G-code
   already and ignore a comment; it compares G-code, not whole archives, because the zip's
   own timestamps make two archives of the same plate differ anyway.

Suites run after the fix: the slice service's fast suite (2,098 passed); the joined suite's
browser scenarios alone (4 passed); the whole joined suite (92 passed in 1,087 s, random seed 1909795258).

## Round 1, documents

Written Wed 12-02 23:58 PT (2026-12-02, Pacific), from work begun Wed 12-02 23:48 PT.

Rulings for the whole round:

- (a) A fault in a document has no suite of its own. Where a test already reads the document
  (the wizard's tests read [How to pair a printer](../../../guides/how-to-pair-a-printer.md)),
  the fault got a test there, seen failing first. Elsewhere it was checked by a script outside
  the repository, run before the fix to see the fault and after it to see none: a link and
  anchor checker over the living documents, the records and the guides, and searches for the
  words at fault. The checker is not committed: run over the whole repository it would fail on
  the records of earlier builds, which are not edited.
- (b) No screen of the panel changed, so this round has no pictures.

1. **The pairing page opens with what is unconfirmed and leaves the install unwritten
   (minor, item 17).** Found true, but for the 404: `main` already holds
   `docs/guides/how-to-pair-a-printer.md`, so the wizard's link answers, with the page as it
   was before this branch. Done (commit `787e0a0`): the page opens with what pairing does and
   the paragraph for a reader from the Send step, then one line saying it is untried at a real
   printer; the unconfirmed steps stand in one section at its end, "What has not been tried at
   a real printer", with updating the program added to them. Step 2 is one command,
   `python -m pip install "https://github.com/6238/PenguinSlicer/archive/refs/heads/main.zip#subdirectory=delivery/daemon"`,
   which needs no git; it was run into a fresh Python 3.12 environment on this Linux machine
   from `main` and `python -m penguin_delivery_daemon --help` then answered (Windows untried,
   as the page says). Updating is the same command with `--force-reinstall`. The example
   message names the group "Maker Club". The wizard's test
   `the page the Send step links to starts with what to do, names the Send step, writes out the install, and says nothing of the inside of the service`
   (`wizard/tests/sending.test.js`) failed against the old page and passes. Printer delivery's
   guide and details describe the same install.
2. **Builder decisions a user can see missing from the owner's guide (minor).** Checked each
   against the records and the code. Done (commit `16ee4d7`): (2) is added to decision 20
   with the slicing card's "This slice began again from the start."; (3) to decision 11, the
   three more codes of the service's kind and the buttons they lose; (4) to (7) and (9) are
   new decisions 22 to 27 of the guide, each with what overruling takes, and the shortfall on
   printer delivery's sentences points at decision 23's words. Not added, because the code
   no longer does them: (1) join decision 3, since the final review's round 1 made the Layout
   step say "print the rest later" (`wizard/src/layout-sentences.js`); (8) panel-1 R2-1, since
   the status line now stays at the top with the red messages under the view, as the guide's
   item 2 and decision 3 say, and no style hides it.
3. **Broken anchor to the slice guide's removed section (minor, item 23).** Found true (the
   checker named it, the only broken link). Done (commit `d118db7`): the review guide's link
   now says the owner has ruled on all five, that each stands in its own section of the slice
   service's guide (each linked in the list below it), and links "What is undecided or
   unmeasured" for what stays open. No anchor added to the slice guide, which has no single
   place for the four now.
4. **The two measures of the spacing rule have several names (minor, item 14).** Found true.
   Done (commit `9c64ed1`): the wizard's guide defines shadow and footprint once, under "The
   placement rules", as the slice service's guide does, and uses them in the selection line,
   Arrange, the placement check and its figures; the owner's guide defines them in item 14 and
   uses them in its shortfalls and decisions 8 and 9; the plan's row is "Arrange packing
   shadows"; the build folder's table, the contract's gloss, the wizard's details and the slice
   service's details lose "true outline", "convex outline" and "hulls" for the two.
5. **MB against MiB and KB (minor, item 20).** Found true. Done (commit `92f9c71`): every
   living document writes "MB", "kB" and "GB" (CLAUDE.md, the joined suite's guide, printer
   delivery's details, the front server's details, the slice service's details, the
   architecture, the walk at the H2S, the geometry trial's README, the owner's guide and the
   wizard's details row, whose "decimal megabytes" now reads "megabytes of 1,000,000 bytes").
   The measured sliced-file sizes are marked rather than restated, since the bytes of the
   smallest (0.08) and of the 10.8 are in no record: the rule for sizes in
   [the contracts' README](../../../../contracts/README.md#sizes-a-user-reads) states that the
   measured sizes of sliced files are in megabytes of 1,000,000 bytes until measured again, and
   gives the largest, 14,129,734 bytes, as 13.5 MB; the sliced file's contract and the wizard's
   guide say the same where they give the 14.1.
6. **Bodies tell history (minor).** Found true for each line named but the wizard guide's 869
   and 957, which read as the design. Done (commit `60c48cc`): "as the owner asked", "as
   before", "is now", "no longer shows", "the new words", "never 'too large to keep'", "read"
   for "reads", "longer than before", "open now", "What the owner's review of phase 2 changed",
   "before this bound", "faster than before" and "the view's former name" are each restated as
   the design is; four more in the wizard's guide of the same kind ("the rules now handle",
   "as first written", "now starts ... before, it would have failed") likewise. Dated rulings
   stay.
7. **The pairing page tells a user about the inside of the service (minor, items 17 and 21).**
   Found true. Done with finding 1 (commit `787e0a0`): no server, keys, builders, server
   started by hand or school's network; the step is named "PenguinSlicer's **Send** step"; a
   right code refused for half a minute is said without its cause. The same test as finding 1
   holds it. Printer delivery's guide also loses "a school's network" twice.
8. **The owner's guide: three items cannot be checked from the page alone (minor).** Found
   true. Done (commit `9c64ed1`): item 17 links the page and says the wizard's link opens
   `main`'s copy, which has this branch's changes only after the merge; item 14 names
   `contracts/examples/parts/corner.stl`; item 20 gives a `dd` command for a file of 7,884,800
   bytes, which the wizard refuses as "big.stl is 7.6 MB." (checked by calling the wizard's
   sentence with that size).
9. **One of the four text settings has two names (minor, item 27).** Found true. Done (commit
   `9c64ed1`): the wizard's guide says "extra solid infill layers (Orca's label is "Insert
   solid layers")", the name the plan and the owner's guide use.
10. **Bare clock times in two records, and 21:45 (minor).** Found true. Done (commit
    `9c55551`): each clock time in the suites of
    [rename-and-documents](rename-and-documents.md) and [join](join.md) carries "Wed 12-02 ...
    PT"; the owner's guide ends the build at 21:40, the last record's end, and says the final
    review's fixes followed from 22:09.

Suites run after the fixes, Wed 12-02 23:50 to 23:58 PT: the wizard's fast suite (1,381 page
tests and 320 tools' tests passed), printer delivery's fast suite on two workers (1,936
passed), both contract scripts ("ok", "ok"), and the link checker over the living documents
and this build's records (0 broken). No code changed and no component talks differently, so
the joined suite was not run.

## Round 2, contracts

Thu 12-03 00:34 PT.

1. **The plate configuration's contract gives `MAX_PARTS` two meanings in its two tables of
   limits (minor, item 20).** Found true: "Limits" said `MAX_PARTS` bounds the upload
   (`MAX_PARTS` x `MAX_PART_BYTES`), "Limits in phase 2" said it no longer does, and its next
   row ("Now applied to each part when it is uploaded") told history. The slice service's
   details ("Plate limits", 188.5 MB) and the comment over `MAX_PARTS` in `limits.py` carried
   the old meaning too. Done (commit `6cc386a`): the "Limits" row states the one meaning as
   built, the parts one plate makes the slice service hold, since a plate configuration
   carries no file; the `MAX_PART_TRIANGLES` and `MAX_PART_BYTES` rows say each is checked
   when the part is uploaded, by itself; the two history rows leave "Limits in phase 2", which
   keeps only `MAX_PLATE_CONFIGURATION_BYTES`, and the note under "Limits" points there for that
   limit alone; the slice details and the code comment say the same. Ruling: a fault in words
   only, with no figure and no behaviour changed, so no test can fail for it; none was written.

Suites run after the fix, Thu 12-03 00:35 PT: the slice service's fast suite (2,098 passed)
and the user-words script ("ok"). No component talks differently, so the joined suite was not
run.

## Round 2, slice

Thu 12-03 00:35 PT.

1. **The slice guide and details still say the remedy sentences say "a new plate" or "a
   second plate" (blocking, items 1 and 2).** Found true. The code (`errors.py`, `limits.py`,
   `plate.py`) and `tests/test_errors.py` say "print the rest later" or "print them later" and
   never "new plate" or "second plate". The guide's section on what a user sees said otherwise,
   and the details file said "a second plate" in three places. The finding named two of
   them. The third was the measured-plates paragraph, where `slice.out_of_memory` for the
   twelve Bottom Inners had "a second plate" as its remedy. Done (commit `1809470`): the
   guide's sentence now says that a remedy to print some instances another time uses "print
   the rest later" or "print them later", the words of the wizard's panel. The details file
   gives the remedy as built in all three places: `slice.orca_too_close` offers removing some
   instances and printing them later, `slice.out_of_memory` says to remove some instances or
   the largest part and print them later, and the plates over the ceiling are stopped with
   the remedy to remove some instances and print them later. The other matches of "new plate"
   in the slice documents and the contracts are correct and stay. "A new plate configuration"
   names a request, and the details file's "never 'a new plate' or 'a second plate'" states
   the rule. Ruling: the fault is in the documents' words only, and the code and its test
   already hold the rule, so no new test can fail for it and none was written.

Suites run after the fix, Thu 12-03 00:35 PT: the slice service's fast suite (2,098 passed)
and the user-words script ("ok"). No component talks differently, so the joined suite was not
run.

## Round 2, wizard

Thu 12-03 00:20 to 01:08 PT. The decisions are numbered in
[the round's record](wizard-r2.md#decisions-made); the pictures are in
[look/wizard-r2](../look/wizard-r2/README.md).

1. **The 3D view moves 8 px under a held drag at 680 px, panel scrolled to its end (blocking,
   items 11 and 13).** Not reproduced as reported: with four spacers, and with four real parts
   and a real mouse, at 680 px in a 900 px panel, the panel's height and the view stayed put.
   The cause the finding names was confirmed, though: at the step's tallest, the figures
   line's 8 px bottom margin lay outside the step (0.4 px between the step's bottom and the
   line's, measured), so the kept height left it out. Done (`83a6a10`): the Layout step is
   `display: flow-root`, which keeps that margin inside the step at every height, so the kept
   height counts it whatever the step's last line. New browser test
   `test_the_view_does_not_move_under_a_held_drag_when_a_message_goes_in_a_tall_panel_scrolled_to_its_end`
   (320 and 680 px). It checks that the margin is inside the step at its tallest, which failed
   before the change (0.44 and 0.39 px against 8), and that the panel's height and the view
   stay put under a held drag as a message goes, at the release and after Arrange.
2. **At 320 px the status line is cut short (minor, item 2).** True. Ruled to state it rather
   than shorten the words (decision 3): the line is one line so that the view never moves, the
   whole sentence is its tooltip and the red message under it, and new short sentences for
   every problem would be a second set of words for one thing. Done (`26031c3`): the wizard's
   guide, its details and decision 3 of
   [the feedback review guide](../../../phase-2-feedback-review-guide.md) say the line is cut
   with "…" at 320 px for most problems.
3. **"This slice began again from the start." on a plate that was still waiting (minor,
   item 21).** True. Done (`d1f2817`): the card says it only for a slice that had begun, that
   is, a running report came for it, or its card already said so. A page that came back says
   it when the cancelled report's time run is above 0. When the front server no longer knows
   the slice, it cannot tell, so it does not say it (decision 4). Node tests seen failing
   first: a waiting slice ended by a stop and one the front server no longer knows, both
   without the line; a slice that had begun keeps it across a second stop; and a page that
   came back to a waiting slice ended by a stop. The joined test of a stop during a waiting
   slice now checks the card has no such line. The guide and the details say so.
4. **Comments and a test name still say "New plate" (minor, item 1)**, with the finding
   **"New plate" in comments, a method and test names (minor, item 1)**: the same finding
   twice. True. Done (`79d156c`): the two comments, every test name and test comment
   and two sentences of the details file say Remove all parts. The method `newPlate` keeps its
   name, and its comment now says once that it is Remove all parts and begins the plate again
   with a new plate_id (decision 5). "A new plate" in lowercase, a fresh plate, stays.
5. **Removing one of two too-close parts leaves the Layout step broken (blocking, item 12).**
   Reproduced in Node: the model threw `TypeError: Cannot read properties of undefined
   (reading 'id')` at once. Done (`4a671d2`): every removal of instances (a part removed, a
   quantity lowered) goes through one function that keeps the last check's answer for the
   instances left, moves its indices to theirs and drops every problem naming a removed
   instance (decision 1). The model is never worked out from a check older than the instance
   list. A too-close problem whose instance is gone is also passed over as an off-plate one
   already was. A listener that throws no longer stops the others or the change that told
   them, so storing and the new check always run; its fault goes to the page's error event
   through `reportError`, which the page's reports about itself hear (decision 2). Node tests
   seen failing first: removing either of the two parts, with a listener reading the model at
   every telling, leaves the model, the stored instances and `layoutProblem` those of the one
   part left; a listener that throws stops nothing and its fault is raised. A browser test of
   the same walk saw `layoutProblem` still naming the removed bracket before the fix:
   `test_removing_one_of_two_too_close_parts_on_the_parts_step_frees_next_and_the_layout_step`.
6. **The first spacing check of a part at the triangle limit takes 1.5 to 4 s (minor,
   item 14).** True. Done (`f2caed9`): whether a side of an edge is covered is now asked once
   for all the edges one above another that look the same from above. On the finding's comb
   of 13,000 teeth the first check went from 3.5 to 3.8 s down to 1.0 to 1.9 s, measured with
   its script on Node, the same answers. The column with uneven walls gains nothing, since its
   edges all differ. The details and the guide now state this first-check cost beside the
   check's times. Changing which side is asked made a shadow test fail, so the test suite
   catches it.
7. **The guide gives the estimate's error as "two to five times" (minor, item 15).** True.
   Done (`f8f8976`): the sentence now says right only to within about a factor of two on the
   plates it was fitted to, and five times over on a plate of 100 spacers.

Suites run after the fixes, Thu 12-03 00:40 to 01:00 PT: the wizard's fast suite (1,388 page
tests and 320 tool tests passed, at most 2 workers), its browser suite (347 passed) and the
joined suite (92 passed in 18 min). The joined suite ran because one of its tests changed.

## Round 2, documents

Thu 12-03 01:08 to 01:14 PT. Nine findings, five faults: findings 1 and 3 are one fault, 2 and
6 are one, 4 and 7 are one, 5 and 8 (its first half) are one. Rulings for the round: (a) as in
round 1, a fault in a document's words has no test that can fail for it; each was checked by
reading the code or the records before the fix, and the edited documents by a link checker
outside the repository (0 broken). (b) Pictures that show a superseded screen are taken again
rather than labelled, where their script still runs, since the owner compares them with the
running copy.

1. **An earlier slice job still answers by its id; the ruling is not in the owner's guide
   (minor, item 22), with finding 3, the same.** Found true: `front/tests/test_no_old_sliced_file.py`
   holds that two slice jobs of one plate each answer their own file, and only a slice job
   replaced while it waited has none. The front round 1 ruling (not built) stands. Also found:
   the words "neither shown as current nor served" are the feedback file's "What is asked",
   not the owner's own; the guide quotes both, each as what it is. Done (`2f5a482`): item 22
   says it in two sentences; "What falls short" has the entry; decision 28 gives the reason
   and what overruling takes (the plate's id in every record, a search at each store, a rule
   for a file a print still keeps, a change of the front server and its contract with the
   wizard).
2. **The suites table gives counts from before the final review's fixes, and its closing
   sentence is false (blocking), with finding 6, the same.** Found true. Done (`2f5a482`):
   the table is "The last run of each suite", each row with weekday, date and time. Slice,
   front, delivery and the wizard's fast suite were run again now, on two workers (2,098,
   2,040, 1,936, 1,388 and 320, all passed, Thu 12-03 01:12 to 01:13 PT), and both contract
   scripts ("ok", "ok", 01:12). The browser suite (347) and the joined suite (92) keep round 2
   wizard's runs, Thu 12-03 00:40 to 01:00 PT, after which no code changed but two picture
   scripts' descriptions. The slice real-Orca row is the final reviewer's run, 128 passed,
   Thu 12-03 00:02 to 00:06 PT on `2a0dc42`; after it only a comment in `limits.py` and the
   comment of its test changed. The joined walks with the real Orca were run again
   (`make -C together test-orca`, which takes the real-Orca lock itself, under the browser
   lock): 3 passed in 38 s, Thu 12-03 01:09 PT. The closing sentence now says exactly that.
   The table goes stale again if a later round changes code; that round's fixer updates it.
3. See 1.
4. **The final-slice pictures are linked from neither the guide nor the build folder, and the
   rewording is not in decision 1 (minor, items 1 and 2), with finding 7, the same.** Found
   true. Done (`2f5a482`): item 2 has a paragraph with the words and where they are said
   (checked in `wizard/src/layout-sentences.js`, `front/src/penguin_front/errors.py`) and links
   final-slice; decision 1 adds the words, the pictures and what overruling takes; the build
   folder's README lists final-slice, and also wizard-r2 (record and pictures), which round 2
   wizard had not added; the guide's "How it was built" links both wizard rounds' records and
   pictures.
5. **Items 11 and 13 link pictures of a screen no longer built (minor), with finding 8's
   first half.** Found true. Done (`28cef80`): ruling (b); the pictures of join
   (`look_join.py`) and layout-1 (`look_layout_turning.py`) were taken again from the current
   build at 320 and 680 px (the two 680 px pictures of the group's turn came out unchanged).
   They now show the status line above the view and the red message under it. Both READMEs
   and both scripts' descriptions say what they show; items 11 and 13 and the build folder say
   they were taken again. panel-1's pictures were not taken again: item 2 already says they
   are from before the change and points at wizard-r1.
6. See 2.
7. See 4.
8. **The guide's opening says "on the evening" (minor).** Found true. Done (`2f5a482`): the
   opening and "How it was built" give one span, about 13:37 Wed 2026-12-02 to about 01:30
   Thu 2026-12-03, the final review included; the build folder's README the same.
9. **"today" in living documents (minor).** Found true for every line named. Done (`348e724`):
   "as built", "the built ceiling", or for printer delivery's figures that wait for a
   measurement, "the guide's present figures". Two more of the same kind found and fixed
   (`wizard/README.md` "Nothing checks for it today", `together/README.md` "today's" package).
   Left: "today's user" in the wizard's table of targets (a user of the present day, not the
   document's date), the Python names `today`, `date.today` in printer delivery's details,
   and the feedback file, which is the owner's review as written.

Suites run, Thu 12-03 01:09 to 01:13 PT: the joined walks with the real Orca (3 passed), the
wizard's fast suite (1,388 page tests and 320 tools' tests passed), the slice service's,
the front server's and printer delivery's fast suites on two workers (2,098, 2,040 and 1,936
passed), both contract scripts ("ok", "ok"). No component talks differently, so the joined
suite was not run again.

## Round 3, front

Thu 12-03 01:48 PT.

1. **After a slice service restart the running slice is put behind the waiting one
   (minor, item 21 with 18).** Found true, read in the code rather than run again. The
   finding names "the front server's submitting again", but the front server submits
   nothing again: when the slice service answers a followed slice job unknown, the front
   server's following ends and closes the pages' streams with no final report
   (`front/src/penguin_front/following.py`). Each page then reconnects after its own
   retry wait, which carries random jitter, is answered `front.slice_unknown`, and submits
   its plate again with a new submission id (`wizard/src/slicing.js`, `onRefused`). The
   new slice service queues the plates in the order they arrive, so the order after a
   restart is whichever page comes back first: the swap the finding saw.

   Ruling: the finding's second remedy, said in the guides. Keeping the first order is not
   a small fix: it needs the original acceptance order carried into a new slice service
   process that has forgotten it (a new field of the slice service's HTTP interface and a
   queue ordered by it), and even then the slicer, idle at the restart, starts whichever
   plate arrives first unless it holds back for one that has not come back, which would
   make every user wait on the slowest page. The cost of the present behaviour is a longer
   wait for one slice, only after a restart, with no failure and no lost work, which the
   finding confirms. Said in three places, in the same words:
   [the front server's guide](../../../../front/README.md) (under submitting, after the
   paragraph on a slice still waiting when the slice service was asked to stop),
   [the wizard's guide](../../../../wizard/README.md) (the slicing card's row "The slice
   service restarted") and [the architecture](../../../architecture.md) ("What a restart
   does", the slice container's first row). No code changed, so no test; the slice
   service's guide says nothing of the order and needed no change.

Suites run: `python3 contracts/scripts/check_user_words.py` ("ok"). No code changed, so no
fast suite and no joined suite was run again.

## Round 3, wizard

Thu 12-03 01:48 to 02:05 PT. The decisions are numbered in
[the round's record](wizard-r3.md#decisions-made); the pictures are in
[look/wizard-r3](../look/wizard-r3/README.md).

1. **The panel line moves the Layout step's view when it comes and goes (blocking, items 11
   and 13).** Found true: a new browser test on the Layout step, Preview held by two too-close
   instances, saw the view go down from 270.3 to 293.1 px at 320 and from 271.0 to 310.5 px at
   680 when the line came. Done: the line is drawn over the top of the body, hanging from the
   header's lower edge on the panel's white with a hairline under it, and takes no press but
   for its link and button (`wizard/src/css/wizard.css`; the mockup's `panel.css` is not
   edited). New browser test
   `test_the_panel_line_coming_and_going_never_moves_the_view_and_the_handle_turns_at_the_next_press`
   (320 and 680 px): the view's top and the header's height unchanged when the line comes, with
   a reason of several lines, and when it goes; the next press on the rotation handle turns the
   selected part by the 40 degrees swept, the selection unchanged. The 8-second going and the
   lasting use draw through the same element, so the fix covers them. The guides' statements
   that nothing above the view changes height are now true; the wizard's guide and details say
   how the line is drawn ([decision 1](wizard-r3.md#decisions-made)).
2. **A check in flight across a removal is published with old numbers (minor, item 12).** Found
   true, reproduced in Node as the finding describes, with the finding's own sentence ("Bracket
   #1 and Box #1 are 0 mm apart; …") at a telling; the fake worker gained
   `hold(op, { workedOut: true })`, a reply worked out on arrival and delivered late. Done:
   `dropInstances` moves `version` and a count of removals; `runCheck` takes no answer asked
   before a removal (after the check and after the fits) and asks again about the instances
   left. Also found by the same test: between the removal and the next answer `layoutProblem`
   still held the removed pair's sentence; `forgetRemoved` now publishes at once
   ([decision 5](wizard-r3.md#decisions-made)). New test: "a check in flight when a part is
   removed is not taken: …", the model, marks, bounds and `layoutProblem` read at every telling.
3. **Round 2's fixes held by no test (minor, items 12 and 21).** Found true. Done: "removing the
   first of three instances, the second and third too close, keeps their problem, marks and
   bounds at the first telling" (kills the moved numbers, the bounds, heights and shapes not
   picked); "removing a part before an instance too long for the plate keeps its Turn it to fit
   at the first telling" (kills `fits` not remapped); the redundant guard in `problemMessages`
   removed so the filter's `every` is held (its `some` mutant now fails three tests,
   [decision 3](wizard-r3.md#decisions-made)); `parked.delete` left untested, since ids are never
   reused and nothing shows it ([decision 4](wizard-r3.md#decisions-made)). For the slice: "a
   slice seen only waiting whose cancelled report counts time run: …", which fails with
   `r.elapsed_s > 0` cut. Each mutant run and restored by hand.
4. **The wizard's details tell a speed-up's history (minor, item 14).** Found true. Done: the
   sentence states the rule and that it keeps the comb to the figures given just before; the
   former figures are gone. The slice service's details' placing bound is reworded to state the
   figures with the bound, then what the bound prevents, with the dated measurement.
5. **The two counts of places called settings (minor, item 18).** Found true. Done: the wizard's
   guide says "both figures are the slice service's, fixed as built and settings of the slice
   service from phase 3".

Suites run: `make -C wizard test` (1,392 page tests, 320 tool tests, passed); the wizard's
browser suite (349 passed). No change to how components talk, so the joined suite was not run.

## Round 3, together

Thu 12-03 02:06 PT.

1. **The joined closing-walk picture script still presses "New plate" (minor, item 1).** Found
   true: `together/look_closing_walk.py` clicked `.new-plate button` and a confirmation button
   named "New plate", neither of which the page has since item 1 (the button is `.remove-all
   .btn`, "Remove all parts", its confirmation's button "Remove all"), so the script would stop
   at step 19. Done: the two selectors now read `.remove-all button` and "Remove all", the same
   ones the wizard's browser suite presses in `test_parts_step.py` (passing), and step 19's
   description reads "A second plate: Remove all parts, then one real part". Ruling: no new test
   and no new run. The script is a hand-run picture script, not a test; it needs the five
   processes started by hand and the real Orca, and its pictures were taken for the printer
   work's record, which item 1 does not change. The selectors it now uses are held by the
   browser suite. Its pictures 19 to 22 in the printer work's look folder still show "New plate"
   as it was then; they are that record's and are not retaken.
2. **The pairing-and-send picture script's "unpaired" description names Pair a printer (same
   finding).** Found true: item 17 replaced the message's "Pair a printer" with a link to the
   pairing instructions. Done: `wizard/tests_browser/look_pairing_send.py` describes the picture
   as "the message with its link to the pairing instructions, Download alone". The script was
   not run again, as the guide already says.

Suites run: none. Only two picture scripts' words and selectors changed, which no suite imports
and no make target of the fast or joined suites runs; how components talk did not change, so
the joined suite was not run.

## Round 3, documents

Thu 12-03 02:06 to 02:29 PT. Seven findings, six faults: findings 2 and 7 are one. Rulings
for the round: (a) as in rounds 1 and 2, a fault in a document's words has no test that can
fail for it; each was checked against the code, the commits or the files before the fix.
(b) A time in a record is the clock's, read with `TZ=America/Los_Angeles date` or taken from
a commit's or a file's time, never written ahead. (c) The rounds for the wizard, the front
server and together ran before this one, so the guide's table is brought up to date by
running again every suite their changes touch, rather than by naming each change after the
earlier runs.

1. **Decision 20 does not say when "This slice began again from the start." is withheld
   (minor, item 21).** Found true, and read in `wizard/src/slicing.js`: the line shows when a
   running report came for the slice or its card already said it, or, on a page that came
   back, when the front server's cancelled report counts time run; a plate still waiting, and a
   page that comes back to a slice the front server no longer knows, get none. Done: decision 20
   says both cases and what overruling takes (the front server keeping, for an ended slice
   job, whether it had begun, and telling the page; a change of the front server, its contract
   with the wizard and the wizard). The wizard's guide's row "The slice service restarted" said
   that no page closed and opened again shows the line, which is wider than the code: it now
   names the page that comes back to a slice the front server no longer knows, as the details
   already did.
2. **The sentence under the suites table leaves out a picture script and its make target
   (minor), with finding 7, the same.** Found true, and since then round 3 for the wizard
   changed the wizard's code (`wizard/src/layout.js`, `wizard/src/css/wizard.css`) after the
   browser and joined runs, so the table was stale beyond the sentence. Done by ruling (c): run
   again, all passing: the wizard's fast suite (1,392 page tests and 320 tools' tests, Thu 12-03
   02:08), both contract scripts ("ok", "ok", 02:08), the joined suite (92 passed in 18 min,
   02:07 to 02:25), the wizard's browser suite (349 passed, 02:25 to 02:28), the joined walks
   with the real Orca (3 passed in 36 s, 02:28). The slice service's, the front server's and
   printer delivery's fast suites keep their 01:13 runs: since then those components changed in
   documents only (`git diff --stat f85d104 HEAD`). The sentence under the table now says that.
   "How to run them again" gains `make -C slice test-upstream` and `make -C together test-orca`,
   with a line that the two run one after the other. Not done: `WORKERS=2` on printer delivery's
   line. Its `test-parallel` has no such variable and always runs `-n 2`
   (`delivery/Makefile`), so the word would do nothing; the guide says it always runs on two
   workers instead.
3. **Clock times written ahead of the clock (minor).** Found true for every line named, by the
   commits' times and the pictures' file times (all of join's and layout-1's pictures written at
   01:10). Done: layout-1's and join's READMEs say 01:10; round 2 wizard ends at 01:08, its last
   commit, in both [wizard-r2](wizard-r2.md) and this record; round 2 documents ends at 01:14, its
   last commit. The same fault was found in round 3's own records, written before this round:
   round 3 wizard said 01:48 to 02:10 here and in [wizard-r3](wizard-r3.md), its last commit
   being 02:05, and round 3 together said 02:06 to 02:15, its one commit being 02:06; both now
   end at their commits. The guide's span of the build ends at this round's end, read from the
   clock just before its commit, and says the final review ran in three rounds.
4. **"No real plate comes within a factor of a thousand of the bound" (minor, item 14).**
   Found true: 12,236 of 10,000,000 pairs (817 times under) and 9,437 of 8,000,000 segments
   (848 times) in `slice/README-details.md`. Done: "Every plate of real parts stays at least
   about 800 times under each bound."
5. **"Outline" for the shadow and the footprint (minor, item 14).** Found true. Done: the
   owner's guide says the two shadows overlap; the wizard's guide says Arrange places each
   instance's footprint, and that each check measures the instances' shadows. The other uses of
   "outline" in the wizard's guide were read: the red message's pale red outline, the dashed
   line along an instance's outline on the view, the shadow's outline and the outline of a part
   at the plate in the search for faces are each the edge of a drawn or measured shape and stay.
6. **Item 2's "Try" cannot be followed, and the final-slice link promises words two pictures
   do not carry (minor).** Found true: `contracts/examples/parts` with its folder `real` holds
   fifteen part files, so a twenty-sixth part cannot be added by hand from the repository; and
   final-slice's README says the Layout step's picture kept its words and the two failures say
   "print them later". Done: the "Try" adds eight of those parts and raises a quantity past 150
   instances, and says that the refusal of a twenty-sixth part is shown only by the pictures
   "parts-holds"; the link says what each of the four pairs shows.
7. See 2.

Also done, found while checking: the build folder's README and the guide's "How it was built"
did not list round 3 for the wizard; both now link [wizard-r3](wizard-r3.md) and
[its pictures](../look/wizard-r3/README.md), and item 13 of the guide says that the line at the
top of the panel is drawn over the step so its coming and going never moves the view, linking
the same pictures.

Suites run: listed under finding 2. No component talks differently in this round, which changed
documents only.

## The findings still open

Thu 12-03 03:02 PT, at the close of the build ([ship](ship.md)). The fourteen findings of the
final review's third round were each checked against the branch at `f1fd072`: every one was
handled in round 3 above, and every suite passed on that code
([the guide's table](../../../phase-2-feedback-review-guide.md#how-it-was-built-and-checked)).
No finding is left open as a fault. What stays, each by a ruling written above:

1. **The order of slices after a slice service restart is not kept** (minor, item 21 with 18).
   Said in the guides instead of changed (round 3, front): keeping it needs the acceptance order
   carried into a new slice service process, a change of the slice service's HTTP interface, and
   the cost now is one longer wait after a restart, with no failure and no lost work.
2. **`WORKERS=2` on printer delivery's line in "How to run them again"** (minor). Not added
   (round 3, documents, finding 2): its `test-parallel` always runs on two workers and takes no
   such variable; the guide says so instead.
3. **`parked.delete` in `dropInstances` is held by no test** (minor, item 12). Left (round 3,
   wizard, finding 3): instance ids are never reused, so a stale entry shows nothing a test
   could see.
4. **The picture scripts of the printer work and `look_pairing_send.py` were not run again**
   (minor, item 1 and 17). Their words and selectors were corrected (round 3, together); their
   pictures are the printer work's record and are not retaken.
