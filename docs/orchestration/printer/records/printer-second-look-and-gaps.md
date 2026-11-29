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
   `delivery.outcome_unknown` already did. To overrule: new words in the eleven new files of printer delivery's refusals.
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
   not, being the front server's answers to any request. To overrule: files for those too, and
   the front server's new test reads the rules' bullets.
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
11. **The page lives at `docs/guides/how-to-pair-a-printer.md`, served by nothing, and the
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

## Targets missed

- **The new browser test of item 1 was written after the code it tests,** which existed; it
  was seen to fail only by mutation (`!s.sent` removed: the line's count 1 for 0).
- **The new examples' tests were seen to fail as gaps first** (the front server's new test:
  more than twenty-five answers without an example; the wizard's README check on its first
  file), and the files'
  checks by mutation of two files by hand (two tests failed); not each new file one by one.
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
  wizard's 290 browser tests passed once (seed 2701330768).
