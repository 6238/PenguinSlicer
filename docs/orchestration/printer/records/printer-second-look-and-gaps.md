# Record of batch printer-second-look-and-gaps

A second look at the fixes of the fourth review round that merged unreviewed (pull requests
64 and 63), the gaps the front server's and the wizard's printer lanes left in the
contracts' examples, and the page "How to pair a printer". Built Sat 2026-11-28 to Sun
2026-11-29 on the branch `printer/printer-second-look-and-gaps`.

What the batch builds:

1. **The second look.** Pull request 64: both findings hold. With the relay made with only
   the current key handed to the log's withholding, `test_relay_start.py`'s test of the relay
   made fails; with the log not wrapped at all, three tests fail; with either unpadded base64
   form dropped from `relaying.key_texts`, a test of `test_relay_log.py` fails (and for the
   url-safe form a second, in `test_relay_start.py`). Nothing to fix. Pull request 63: the
   pairing field emptied after a `201` holds (`test_pairing.py` fails on `'b6mq dn77' == ''`
   without `code.value = ''`). The plate-clear line hidden during "Sending…" did not hold:
   dropping `!s.sent` from `send-step.js` left every test passing, since the print card's
   following (built after the fix) hides the line too. A new browser test covers it, and the
   guide and details now say what the step shows while the send awaits its answer.
2. **The examples' gaps.** Nineteen new example files, one for every answer the page's contract
   lists for a printer request that had none, and for the `503` the relay's `StoreUnavailable`
   becomes; each named in [the examples' README](../../../../contracts/examples/wizard-front/README.md)
   beside the requests it answers. The contract's unpair, cancel and stop-following tables
   gain their `429` row, and its tables link each file. The three checks that hold a stand-in
   to the examples are extended: the front server's stand-in relay (an example of every status
   of every call, and a new test that reads the contract's answers and fails for any without
   an example), and the wizard's Node and Python fakes (every error report the README gives is
   their answer to each request it names, and their cases answer files where they answered
   bare codes). The front server's own answers are held to the new files of its own reports.
   [contract-gaps.md](../contract-gaps.md) collects every gap the two lanes recorded.
3. **The page [How to pair a printer](../../../guides/how-to-pair-a-printer.md)**, under
   `docs/guides/`, linked from the wizard's two links on GitHub.

## Decisions made

1. **Pull request 64's fixes stand as merged.** The task: check each finding's fix is real and
   held by a test. Both were tests only and both hold by hand mutation (figures above). Nothing
   to overrule.
2. **The plate-clear line's rule on a send in flight is held through a `202` whose delivery
   job the page cannot read.** The documents (guide "The Send button", details "Send") say the
   line goes from a `202` until the status answers; the test the fourth round added no longer
   told the rule apart, because the print card's `following` hides the line too. A `202`
   without a readable delivery job starts no print card, so only `!s.sent` hides the line
   there; the new browser test fails without it (count 1 for 0). It needed an answer that
   waits, so the Python fake gains `held(status, body)`. To overrule: drop `!s.sent` (the line
   would show beside "Sending…" after such a `202`) and the new test.
3. **While a send awaits its answer, the line stays and the button keeps its words, off.** The
   guide was silent on the moment between the press and the answer. The page as built already
   did this; the guide and details now say it, with the reason (nothing is accepted yet, and a
   refusal leaves the step as it was), and the new browser test asserts it. To overrule: hide
   the line from the press, in `send-step.js`, and the two sentences.
4. **The new refusals of printer delivery carry printer delivery's sentences in the guides'
   words.** The contract fixes codes but no sentences; the examples' README says their
   sentences are printer delivery's; printer delivery's details (item 16, "The words") require
   "the computer beside the printer" in a sentence a user reads and each code's sentences
   equal to its example's. I took each sentence from `delivery/relay/penguin_delivery_relay/errors.py`
   and put "the computer beside the printer" for "the daemon's computer" and "PenguinSlicer"
   for "the printer service" and "printer delivery", as the existing example of
   `delivery.outcome_unknown` already did. One file changes more than the words:
   `printer-send-daemon-never-reported.json` says "has not checked in since it was paired or
   since the server started", where the relay says "since the printer service started", since
   the contract's row for the code names both cases ("no sync since the token was collected or
   since the front server started") and the relay's sentence is wrong for the first. Printer
   delivery's item 16 makes the relay's sentence equal the file's. To overrule: new words in
   the twelve new files of printer delivery's refusals (every new `delivery.*` file but
   `printer-change-rate-limited.json`, whose sentence is the relay's own, decision 5).
5. **One file answers the limit of sends, cancels, stop-followings and unpairings for all four
   requests** (`printer-change-rate-limited.json`, `Retry-After: 20`), since the relay counts
   them together, as `printer-rate-limited.json` does for the status requests; its sentence is
   the relay's own ("Too many sends and other changes to the printer."). A repeat of a live
   send past the status requests' limit answers `printer-rate-limited.json`, whose row now
   names the send. One file, `printer-already-finished.json`, answers both a cancel and a
   stop-following, whose sentence names both. To overrule: a file for each request.
6. **Examples are added for the answers named under a request or a call, not for the rules
   for every request.** The `400` of a pairing and of a send (`front.bad_request`, named in
   each request's text) and the `503` of `StoreUnavailable` (named by the relay's contract for
   every call) get files; the `401` and the `403`s of the rules for every printer request do
   not, being the front server's answers to any request. This reads the task's "every answer
   the two contracts list for every printer request" narrowly, as the answers a request's own
   section or a call lists. The `401` and `403` of the rules for every request have no example
   file for any request, of phase 2 or of phase 5, so a file for the printer's would be the
   first; the stand-in relay never gives them, since the front server answers them before any
   call. To overrule: files for
   those too, and the front server's new test reads the rules' bullets.
7. **The front server's own new files carry its own sentences, its `detail` in the form it
   writes with the examples' ids.** `front.slice_unknown`, `front.sliced_file_not_ready`,
   `front.bad_request`, `front.too_many_streams` and `front.state_bucket_unreachable` are the
   front server's, whose sentences `front/src/penguin_front/errors.py` holds; the tests compare
   all but `detail`, and `detail`'s form. To overrule: new words in both.
8. **`front.too_many_streams` carries no `Retry-After`.** The contract is silent; the front
   server sends none and the page follows by asking every two seconds. The examples' README
   says "sent with no `Retry-After`", and the new test ties `Retry-After` to
   `delivery.rate_limited` rather than to every `429`. To overrule: the front server sends one,
   and the row and the test change.
9. **The README's rows name every request they answer**, the row of `front.delivery_unknown`
   rewritten from "any request naming a delivery job" to its four requests, so that each check
   maps a file to its requests from the text alone. To overrule: a hand-written table in each
   check.
10. **Where two files answer one request with one code, the wizard's fakes give the request's
    own** (for a send's `429`, the limit of sends, not a repeat's), and their check accepts
    either file the README gives. The fakes model a repeat as `202`. To overrule: let a test
    choose the file in `refuse`.
11. **The page lives at [docs/guides/how-to-pair-a-printer.md](../../../guides/how-to-pair-a-printer.md), served by nothing, and the
    links open it on GitHub's `main`;** "How to update it" opens its section "When the program
    is out of date" (`UPDATE_GUIDE`). No guide says where the page belongs. To overrule: serve
    it from the front server and change `PAIRING_GUIDE`.
12. **The page shows the commands a person types: pair, run, status, and pair with its option
    to start afresh.** The task allowed "the one command they type"; a person cannot pair
    without the first two, and the guide names the other two for the cases the page covers.
    Installing the program is described in words, with no command, since the guides give no
    step for someone who is not a developer; the page says so. To overrule: one command only,
    and the rest in words.
13. **The mismatch of printer delivery's words is recorded, not fixed.** The relay on `main`
    still writes "the daemon's computer", "the printer service" or "printer delivery" in six
    refusals that now have example files, and in `delivery.outcome_unknown`; the side that departs from the guides is printer delivery's, whose
    `delivery/` this batch may not touch while its builder works there. Its item 16 closes it.
    To overrule: change the examples to the relay's present words.
14. **The contract's row of `delivery.printer_paused` says "naming the file when known".** The
    row said only `retryable` true, where the busy printer's row says "naming the file and its
    percent when known". The relay's sentence is "The printer has a paused print[, {name},]
    waiting for someone." (its `errors.py`), naming the file when the printer gives one, and
    the new example names it; the row now says what both do. To overrule: take the words out
    of the row, and the file's name out of the example.
15. **After review: each entry of the wizard's fakes' table answers with a file of its own
    code** (blocking finding 1). The Node README check and both on-demand tests, Node and
    Python, now compare the file's `code` with the entry's; the reviewer's mutation (the
    `delivery.start_being_sent` entry naming `printer-cancel-too-late.json`, and a made-up
    `delivery.start_not_shown_yet`/cancel entry naming `printer-cancel-start-being-sent.json`)
    was made by hand and fails three Node tests and two Python tests. To overrule: drop the
    three assertions.
16. **After review: each example's `retryable` and `action` are read from the contract**
    (blocking finding 2). `front/tests/test_printer_examples.py` reads, for each code, the
    `retryable` and `action` of a request's row ("`retryable` false, `action` `cancel`"), of
    the table of the codes of the printer requests and of the table of the front server's
    error reports, fails if two rows give a code two ways, and compares each example file with
    them: a file has an `action` exactly when its code's row names one. Both of the reviewer's
    mutations (`printer-cancel-start-being-sent.json` with `retryable` true;
    `printer-stop-following-not-started.json` without its `action`) were made by hand and each
    fails its file's test. The contract's answers are now read once for the module (minor
    finding 5). To overrule: the type check alone.
17. **After review: [contract-gaps.md](../contract-gaps.md) gains entries 25 to 28** (blocking
    finding 3): the path read as sent (front-p1 decision 15), fields of any form (front-p3
    decision 2), fields named `time`, `component` or `event` (front-p3 decision 3) and the
    relay's `component_named` and `withheld` (front-p3 decision 12), each checked in the
    relay's code on `main`; all four are compatible. Its opening now says which silences it
    leaves out (one side's own workings that pass nothing between components), and its short
    answer's "Everything else" names the entries it covers. To overrule: list the one-sided
    decisions too.
18. **Minor finding 4 is declined beyond the record:** decision 6 now says plainly that it
    reads the task narrowly, and why; no `401` or `403` file is added, since no request of any
    phase has one and the stand-in relay cannot give them.
19. **Second review: every `delivery.rate_limited` example's sentence is held to its
    `Retry-After`** (blocking finding 1). The contract's "Limits" say the sentence names the
    wait: "Wait N seconds, then try again." for 30 or less, "Wait a minute, then try again."
    for 31 to 60. `front/tests/test_printer_examples.py` now reads both sentences from the
    contract (`rate_limited_remedy`, with a test of its own at 12, 30, 31 and 60) and holds each
    file's `remedy` to the README's `Retry-After`, which must be 1 to 60. Seen to fail first by
    the reviewer's mutation (`printer-change-rate-limited.json` saying "Wait 5 seconds" beside
    `Retry-After: 20`) and by a second one (`printer-delivery-rate-limited.json` saying "Wait 45
    seconds" beside 45); both restored, and the four files (12, 20, 41 and 45 s) pass. The
    wizard's two fakes serve the file as it is, so the one check holds the sentences they
    serve. To overrule: the check in `test_each_example_answer_is_complete_and_one_the_contract_lists`.
20. **Second review: [contract-gaps.md](../contract-gaps.md) gains entries 29 to 34**
    (blocking finding 2 and minor finding 1), after a second search of the six records for
    every decision that begins from the documents' silence and every "For the other builders"
    item: a relay's line of another component (front-p3 decision 1), a field's name renumbered
    after withholding (front-p3 decisions 16 and 18, minor finding 1: it changes what the log's
    reader sees of the relay's line, so it is a gap of the seam, not one side's workings), an
    exception escaping `daemon_app` (front-p1 decision 18), `put` of contents not bytes
    (front-p1 decision 26), which refusal a send meets when `state` names two cases (wizard-p1
    decisions 15 and 18) and a success the page cannot read (wizard-p2 decisions 26 and 28,
    wizard-p3 decision 1). Each was checked in the relay's code on `main`; all six are the same
    or compatible. The opening now says that a decision on what one side does with what the
    other hands it across the seam has an entry even when it only copes with what the contract
    does not allow. Left out as one side's workings: the stand-in's defaults, the store's name
    check (entry 12 covers its seam), the front server's handling of `slice_use` raising
    (the contract lists the raise) and a `HEAD` that subscribes (the contract says `subscribe`
    counts toward no limit, and the relay's does not). To overrule: list those too.
21. **Second review, minor finding 2 declined:** the browser test's `timeout=30` bounds a wait
    on an event, as the quality bar allows; no change.
22. **Third review, blocking finding 1: entry 10 of [contract-gaps.md](../contract-gaps.md) says
    twelve more codes, and names them.** Checked with `git grep '"delivery.<code>"'` over
    `contracts/examples` on `origin/main` and on the branch: the branch's files carry twelve
    `delivery.*` codes that none on `main` carried (`delivery.rate_limited` already was). To
    overrule: nothing; the figure is a count.
23. **Third review, minor finding 1: one second is "Wait 1 second, then try again."** The
    contract quotes only the plural form ("Wait N seconds"); the relay's `wait_sentence` writes
    the singular for 1. The front server's `rate_limited_remedy` now does the same, with a test
    at 1 and 2 that failed first. To overrule: make the relay write "1 seconds".
24. **Third review, minor finding 2: each example refusal's `where` is held to a table in
    `front/tests/test_printer_examples.py`.** The contract's rows fix no `where`; the table
    takes the stages of the relay's table of codes (`starting` for `delivery.cancel_too_late`,
    `delivery.start_being_sent` and `delivery.start_not_shown_yet`, `printing` for
    `delivery.still_reporting`, none for every other code), and a second assertion holds entry
    9's claim that no refusal of a send carries a `where`. The reviewer's mutation
    (`printer-cancel-start-being-sent.json` with stage `send`) was made by hand, failed that
    file's test, and was restored. To overrule: write the stages into the contract's rows and
    read them from there.
25. **Third review, minor finding 3: both wizard fakes, Python and Node, write a
    `delivery.rate_limited` remedy from the wait they send.** A test's own `retry_after` used to
    leave a file's sentence naming the file's wait; now the remedy follows the
    `Retry-After` header by the contract's rule (seconds to 30, with the singular for 1, a
    minute from 31 to 60). New tests in both fakes' suites (1, 7 and 45 s for a send, a pairing
    and a cancel) failed first. A file served at its own `Retry-After` is unchanged, so the
    on-demand tests that compare it with its file still pass. One Node test of the pairing
    (`tests/pairing.test.js`) asked for 30 s on a file of 41 s and expected the file's "Wait a
    minute"; it now expects "Wait 30 seconds", which is what the relay would write. This
    replaces decision 19's "the wizard's two fakes serve the file as it is". To overrule: serve
    the file unchanged and forbid a test its own wait.
26. **Third review, minor findings 4 and 5 declined:** both are already recorded with their
    reason (decision 12 for the page's four commands; "Targets missed" for
    `delivery.start_being_sent` only on demand); the reviewer asked for no change.

## Targets missed

- **The new browser test of item 1 was written after the code it tests,** which existed; it
  was seen to fail only by mutation (`!s.sent` removed: the line's count 1 for 0).
- **The new examples' tests were seen to fail as gaps first** (the front server's new test:
  more than twenty-five answers without an example; the wizard's README check on its first
  file), and the files'
  checks by mutation of two files by hand (two tests failed); not each new file one by one.
  After review, each file's `retryable` and `action` are held to its contract row by a test
  (decision 16), so a wrong value in any one file now fails.
- **`delivery.start_being_sent` cannot be produced by the wizard's fakes' model,** only on
  demand: the model has no "start allowed, not yet sent" moment.
- **Until printer delivery's item 16, the relay's refusals of a send, a cancel and a
  stop-following differ in words from their example files** (six codes, and
  `delivery.outcome_unknown`); a user would read "the daemon's computer".
- **Printer delivery's fast suite was not run:** this batch changed nothing under `delivery/`,
  and its tests read none of the changed example files. Its environment is not installed in
  this worktree.
- **The page "How to pair a printer" is untried** at a real printer and with the whole chain.

## Not done

- **The mismatch of printer delivery's words** ([contract-gaps.md](../contract-gaps.md), entry
  10): `delivery/` is another builder's at this moment.
- **The two open gaps of [contract-gaps.md](../contract-gaps.md)** (the share of a plate sent,
  a failed print's details for a user): each is a new field between components, the owner's to
  add.
- **The page's unknown steps:** which address the program uses to reach PenguinSlicer, where
  the H2S shows its mode, access code, address and serial number, what the required mode
  costs, and installing on Windows. They wait for the session at the H2S and for hosting.
- **The joined suite (`together/`) was not run:** nothing of the joining of the printer is
  built (the front server's item 10).

## For the owner to look at

- [How to pair a printer](../../../guides/how-to-pair-a-printer.md): read it as a person who
  has never paired a printer.
- [The contracts' gaps](../contract-gaps.md): the short answer at its top, then entries 4, 5 and
  10.
- The new example files, in
  [the examples' README](../../../../contracts/examples/wizard-front/README.md), and the send's
  table in [the page's contract](../../../../contracts/wizard-front-server.md#post-apiprinterdeliveries--send).
- The suites: `make -C front test`, `make -C wizard test`, and
  `make -C wizard test-browser` (in the agent container with
  `PLAYWRIGHT_BROWSERS_PATH=$HOME/.cache/ms-playwright`). On this branch after merging `main`:
  the front server's 1,727 passed (seeds 862974260, 3280369809, and 1802103450 after the
  merge); the wizard's 1,236 Node tests and 310 tool tests passed (seeds 1225673456 and
  953923341, 2723570014 and 2916028169, and 4020705418 and 4262377065 after the merge); the
  wizard's 290 browser tests passed once (seed 2701330768). After the review's fixes (`main`
  had nothing new to merge): the front server's 1,728 passed (seeds 3094771382 and
  3580165942); the wizard's 1,236 Node tests and 310 tool tests passed (seeds 2562103299 and
  1239896394, 2474265198 and 588449525). The browser tests were not rerun: the fixes touch no
  page code and no browser test. After the second review's fixes (`main`
  again had nothing new to merge): the front server's 1,729 passed three times (seeds
  3233056976 and 3061717596 among them); the wizard's 1,236 Node tests passed (seeds 3959830336
  and 1993095442) and its 310 tool tests (seeds 961716159 and 207097640). The browser tests
  were not rerun: the fixes touch no page code and no browser test.
  After the third review's fixes: the front server's 1,778 passed (seeds 2374452846 and
  others); the wizard's 1,237 Node tests passed (seeds 1648553294 and 3046417694) and its 319
  tool tests (seeds 1894437896 and 1307176642); the browser tests of the pairing, the send and
  the print card (50, which use the Python fake's rate-limited refusals) passed once.
