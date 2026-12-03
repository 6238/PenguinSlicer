# Record of batch "panel-2": the slicing card, the Send step with no printer, sizes and the wizard's sentences

Built Wed 12-02 17:00 PT to Wed 12-02 17:35 PT, on the branch `feedback/wizard-panel` in the
worktree `.worktrees/fb-wizard-panel`, after batch [panel-1](panel-1.md), from items 15, 17, 20
and 21 (the wizard's half) of [the owner's feedback](../../../phase-2-review-feedback.md),
against the contracts as they stand on `feedback/phase-2-review` ([the contracts batch's
record](contracts.md), "For each lane", "Wizard panel"). `origin/feedback/phase-2-review` had not
moved since panel-1, so nothing was merged. Only `wizard/` was changed, but for the page of
instructions on pairing, `docs/guides/how-to-pair-a-printer.md`, which the assignment named.
Pictures of every changed screen at 320 and 680 px are in [look/panel-2](../look/panel-2/README.md).

## What was built, item by item

- **Item 15, the slicing card.** The card shows the percentage, the stage and the time taken
  ("0:31 elapsed"), and nothing of the seconds expected: no "about 0:44 left", no "finishing",
  no "taking longer than the expected 1:15", however near or far past the estimate. Gone with
  them: `ABOUT_LEFT`, `FINISHING`, `LONGER_THAN` (`slicing-sentences.js`), `LATE_FACTOR` and the
  card model's `left` and `late` (`slicing.js`). The model's `news` holds only "no news since …"
  while nothing is heard, and `stalled` only that. The report's `expected_s` is read by nothing in
  the wizard; the slice service still sends and logs it (the slice lane's). The mockup's style
  sheet and ids stay byte for byte (the fast suite checks them), so the no-news line lives in the
  mockup's `#slice-expected`, coloured by its `.late`. Tests: `tests/slicing.test.js` (the card
  near and far past the estimate shows none of it, and its JSON holds no "expected", "left",
  "finishing" or "longer"), `tests_browser/test_preview_step.py` ("0:32 elapsed" alone).
- **Item 17, the Send step with no printer paired.** Heading "Sliced file cannot be sent
  directly to printer."; body the one sentence "Follow these instructions to pair a printer with
  PenguinSlicer.", all of it an `<a>` to
  `https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md`
  (`PAIRING_GUIDE`), `target="_blank"`, `rel="noopener"`; Download stays the footer's button. The
  sentence about Orca Slicer or Bambu Studio, the group's name, the "Pair a printer" button and
  the code that served only it (`printerIcon.openPairing`, the send step's `printerIcon`
  parameter, `sendView`'s `group`, the `.msg .todo .linkish` rule) are gone. Pairing stays in the
  printer details, opened from the printer-status icon on every step; a browser test pairs from
  there with the Send step showing the message. The page of instructions (existing,
  `docs/guides/how-to-pair-a-printer.md`) gains a paragraph for a reader arriving from the Send
  step (what the message means, that Download still works, where the code is typed) and says
  the icon is on every step; it already had what is needed, the program beside the printer, the
  code in the printer details and unpairing. A fast test reads the page and checks it names the
  message and holds those sections.
- **Item 20, sizes.** One function, `fileSize(bytes)` in `wizard/src/units.js`, by the contracts'
  rule (kB of 1,024, MB of 1,048,576, rounded up to a tenth, the tenth only when not 0, a comma
  in thousands, bytes under 1,024), tested at every boundary the contract names and one past
  each limit. It writes the refusal of a part over the limit ("bracket.stl is 7.6 MB.
  PenguinSlicer takes parts up to 7.5 MB, so it was not added.", size and limit both by the
  rule, no triangle count) and Download's notification ("(50 MB)" at 52,428,800 bytes).
  `megabytes` and `sizeText` are gone. `MAX_PART_BYTES` 7,864,320 and `MAX_PART_TRIANGLES`
  157,284, checked by the Parts step (by the file's size, before reading it) and by the worker's
  reader (bytes, then the header's count). A part's row shows no file size, only the part's
  dimensions in its units, so nothing changed there. Tests at the new limits on Node and in
  Chromium; the browser test of a full plate of 25 parts now stores 25 of the largest binary STL
  allowed (157,284 triangles).
- **Item 21, the wizard's sentences.** `SERVICE_WORDS` (`wizard/src/service-words.js`, a module
  with no imports so that the workers' sentence files take it) is "Something went wrong inside
  PenguinSlicer." / "Tell the PenguinSlicer team what you were doing when it happened.", the
  contract's words. The wizard's five codes of the service's kind carry it: `wizard.bad_answer`
  (was "The server gave an answer this page cannot read." / "Reload the page to try again."),
  `wizard.plate_configuration_over_size` (was a sentence of bytes), `wizard.layout_failed`,
  `wizard.preview_failed` and `wizard.preview_unreadable` (each was "PenguinSlicer could not …").
  The slicing card's line after a lost slice job reads "This slice began again from the start."
  (was "The slicer restarted, so this slice began again."). On a slice, a failure of the service
  (`SERVICE_CODES` and `isServiceFailure` in `slicing.js`, equal to the contract's table, which
  a test checks) has Slice again when `retryable` is true, no button when false, no button for
  its `action` and no Details; `slice.bad_plate_configuration` and `slice.profile_unreadable`
  left the Back to Layout and Back to Settings rows, `wizard.plate_configuration_over_size` the
  Back to Parts row. Details already held only Orca's sentence on the two gap failures and a
  failed print's `failure_details`; a test shows a failure of the service carrying an
  `orca_sentence` has no Details. The slice service's, the front server's and printer delivery's
  sentences are shown unchanged. `tests/user-words.test.js` walks every export of the eight
  sentence files (strings, objects, and functions called with sample arguments and with each of
  the file's codes) for the contract's words of the inside and the rest of its list put as
  words, and for role words but "the PenguinSlicer team"; checks every one of the thirteen codes
  of the contract's "The wizard's own" is made, the service's in exactly `SERVICE_WORDS`; and
  checks a planted word of each kind is caught.
- **Documents.** The guide (`wizard/README.md`) and the details (`wizard/README-details.md`):
  the slicing card, the failures table, "Who writes the sentences of a failure" with the two
  kinds, a new section "Sizes" in each, the limits, the Send step's message and pairing, the
  look's departures (items 15 and 17), the measurements that still name the 150,000 triangles
  they were measured at, and "By phase" naming items 15, 17, 20 and 21 as built. In passing,
  the two guides' figure of slice jobs waiting is four, as the contracts now say (item 18), so
  that "No room to wait" is true.

## Decisions made

1. **The existing page of instructions is used, not a new `docs/guides/pair-a-printer.md`.** The
   assignment said to check for a page for users first and use or extend it; `how-to-pair-a-printer.md`
   is that page, already linked from the printer details, read by the tests and named in the
   printer review guide and the walk at the H2S. A second page would give one thing two names.
   The Send step links to it on `main`, as the printer details do.
2. **The whole sentence is the link**, not the two words "these instructions": the owner allowed
   either; a link read aloud as "these instructions" says nowhere, and the whole sentence is a
   larger target at 320 px. It ends with a full stop, inside the link.
3. **"PenguinSlicer", one word,** in the body, as the owner answered for item 17.
4. **The no-news line stays** on the slicing card: it is not of the estimate, it tells the user
   the figures have stopped. It keeps the mockup's `#slice-expected` place and `.late` colour,
   since `css/panel.css` must stay the mockup's byte for byte.
5. **`wizard.bad_answer` is `retryable` true.** Its kind is the service's; with false it would
   leave a failed slice with no button at all. An answer the page could not read may well be read
   next time, so true is honest; the page still never retries it by itself (its retrying goes by
   code, not by `retryable`).
6. **`wizard.preview_unreadable` and `wizard.preview_failed` are `retryable` true**, as the
   contract says for the first; the first keeps its Slice again, which the code already gave it.
7. **A code the wizard does not know keeps the last row's buttons**, Slice again and Back to
   Layout, as before: the contract's new last rows are for the codes of the service's kind,
   which the wizard knows by name; an unknown code is still shown as it comes.
8. **A failure of the service on an upload keeps the part's name before it and "Your other parts
   are fine."**, the wizard's own framing of a notification about one part, as for every refusal of
   a part; the sentences themselves are the service's, unchanged.
9. **The panel line "The server could not be reached." stays.** It is said after 300 s with no
   answer at all, which may be the user's own connection as much as the service; it names no
   part of the service and the contract allows "the server" where the user can wait. Recorded in
   the details' "Nothing of the inside".
10. **"PenguinSlicer needs to be paired with a printer." stays** in the printer details: the
    contract bars "the service needs fixing, or needs anything" in the sense of the inside; this
    asks the user to pair a printer, a state the user acts on. Changing it would also break the
    joined suite's browser test (`together/tests/test_browser_printer.py`), another lane's file.
    The word check bars "server/service/slicer needs", not this.
11. **"bytes" is not a word of the inside.** The rule for sizes writes a file under 1,024 bytes in
    bytes; what the rule bars is a limit stated in bytes, which a test of the over-size sentence
    checks instead.
12. **`geometry/errors.js` and `tests/layout.test.js` were changed** though they sit with the
    Layout step: `wizard.layout_failed`'s sentences are item 21's, and one assertion in
    `layout.test.js` quoted the old ones. `geometry/constants.js` was changed for item 20's two
    limits. None of the three is in the Layout lane's commits so far; `layout-sentences.js` was
    left alone (the walk reads it, and it holds nothing of the inside).
13. **The measurements are not run again** at 157,284 triangles, as the owner ordered; the guide
    says once that figures on "the largest part allowed" were measured at 150,000, and each
    names it.

## Targets missed

- None of the four items' targets. The fast suite's five failing tests are the Layout lane's,
  the same five as before this batch (the shared plates of the spacing rule's shadows).

## Not done

- Nothing of items 15, 17, 20 and 21 in `wizard/`. The look scripts of phase 2 that draw the old
  card or the old Send step message (`look-preview-step`, `look-pairing-send`) were not run again:
  they write into the phase 2 records, left as they were; `look-panel-2` pictures the changed
  screens.

## Needed from another lane

- **Integration:** the repository's `CLAUDE.md` wizard row lists the look targets; add
  `look-panel-2` (the panel-2 pictures), as panel-1 asked for `look-panel-feedback`.
- **Front server and slice lanes:** none of their sentences was changed here; the wizard shows
  theirs as they come. The wizard's set of the service's codes (`SERVICE_CODES`) equals the
  contract's table today; a code added to the table needs adding there, which
  `tests/slicing.test.js` will say.

## For the owner to look at

- The Send step's message with no printer ([pictures](../look/panel-2/README.md)): the whole
  sentence is the link (decision 2).
- A failure of the service with `retryable` false now shows its sentences with no button at all
  on the Preview step (for example a plate configuration too large, which the page itself made);
  the user moves on by the footer's Back or the step tabs. This is the contract's rule.
- "PenguinSlicer needs to be paired with a printer." in the printer details is kept (decision 10).

## Suites

Run Wed 12-02 17:20 to 17:32 PT, on the batch's last code:

- `make -C wizard test`: the page's tests on Node in random order, 1,314 run, 1,309 passed, 5
  failed, the Layout lane's five (shared plates: `nested-pass.json`, `nested-supports-pass.json`,
  `ring-pass.json`, and the two counts of thirteen plates), the same five as before this batch;
  the tools' tests, 320 passed.
- `make -C wizard test-browser` under `/var/tmp/penguin-locks/fb-browser.lock`, with
  `PLAYWRIGHT_BROWSERS_PATH=/home/agent/.cache/ms-playwright` (as panel-1 found): 330 collected,
  329 passed, 1 failed (`test_result_send.py`, a download answered without details, still quoting
  `wizard.bad_answer`'s old sentences); fixed, and `tests_browser/test_result_send.py` run again
  alone: 18 passed.
- `contracts/scripts/check_user_words.py`: ok.
- `make -C wizard look-panel-2`: the twelve pictures, each looked at.
- Each new test was seen to fail first against the code before its change (the card's, the
  sizes', the service's words', the Send step's); the walk's own test plants a word of each kind
  and sees it caught. No separate mutation run was made: the review by another agent remains.
- One slip of the shell rules: two test files' expected sizes ("4.0 MB" to "3.8 MB") were changed
  with `sed -i`, not the Edit tool.
