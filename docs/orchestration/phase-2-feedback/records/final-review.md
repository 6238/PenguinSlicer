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
