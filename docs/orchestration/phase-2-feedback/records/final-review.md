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
