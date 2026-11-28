# Record of batch wizard-p1-fake-following-icon

The first wizard batch of the printer work the owner directed on Sat 2026-11-28: items 1 to 3 of
[the wizard's phase 5 list](../../../../wizard/README-details.md#phase-5-the-real-printer), built
against the contract's printer requests while the front server's half and printer delivery's relay
are built in other worktrees.

1. **The fake front servers' printer requests.** Both fakes, the Node one of the fast suite and the
   Python one of the browser tests, answer every printer request of
   [the contract](../../../../contracts/wizard-front-server.md#the-printer-from-phase-5) from its
   example files and a small model of the relay; every code of its table on demand; a delivery
   job's stream fed report by report; a restart that cuts every stream and lowers a delivery job's
   `sequence`. One list of cases, played by a test in each language, keeps the two alike, and a
   test reads the contract's tables of codes.
2. **Following a delivery job.** `followJob` takes the first report of every opened stream, and
   every asked answer, as current whatever its `sequence`; a `429` `delivery.rate_limited` to the
   page's own polling is waited out quietly.
3. **The printer-status icon and the printer details**, in every state of the contract, asked
   every ten seconds, with pictures beside the mockup's.

## Decisions made

1. **The Python fake answers the printer's requests only when asked to (`printer=True`); without
   it, it is a front server of phase 2, answering each `404` `front.no_such_request`.** The
   documents say both fakes answer the printer's requests as the contract says, and are silent on
   the phase 2 browser tests. Answering by default would put an icon reading "No printer" and a
   request every ten seconds into every phase 2 browser test: the answers would wake the requests
   the retry tests hold failing and change their countdowns, and the Send step's test that no word
   names a printer would fail. The Node fake answers by default, since no phase 2 test of the fast
   suite asks for the printer. To overrule: turn the Python fake's printer on by default and rewrite
   the phase 2 browser tests that count requests, read the panel line or read the panel's words.
2. **The page hides the icon when `GET /api/printer` is answered `404` `front.no_such_request`, and
   does not ask again.** The documents are silent on a page of phase 5 meeting a front server
   without the printer's requests; the real front server is in that state until the front server's
   batch merges, and the joined suite (`together/`) runs the wizard over it. Hiding keeps such a
   page as phase 2 showed it; the front server's next version reloads the page, so asking again
   is not needed. The browser tests' console check now treats that one `404` as expected. To
   overrule: show the grey dot and "…" instead, and keep asking.
3. **Any other refusal of `GET /api/printer`, and an answer without a printer the page can show,
   is the grey dot and "…", and the asking goes on.** The guide names "…" for "a sign-in could not
   be made"; I extended it to every refusal and to an answer that is not a printer object with one
   of the twelve states, so that the icon never shows a state it was not told. To overrule: a
   message of its own for those, in the details.
4. **The icon shows "…" from the page's load until the first answer.** The guide says a page
   first opened in the seconds after a restart shows "…"; the documents are silent before the first
   answer. To overrule: keep the icon hidden until the first answer (the header then grows by the
   icon's height when it arrives).
5. **`starting` says Printing (with the percent when given), `sending` says Sending with no
   percent.** The guide's icon table puts `starting` under "Heating, or Printing 61%" and gives
   "Sending 40%"; the contract's printer object has no share sent (`current.percent` is `null`
   while sending). To overrule `starting`: say Heating, or add a word to the guide's table. The
   percent of Sending needs a field (see "For the other builders").
6. **The screen reader's sentences** for every state, and three lines the guide does not quote:
   "The last print ended on a fault at the printer." (`failed` with no failed `last_print`, a print
   started at the printer), "Waiting to hear from the printer." (no status the page can show) and
   "The printer's status is not known yet" (the icon's sentence then). The guide quotes only "Shop
   H2S is free". The sentences follow the mockup's where it had one. To overrule: new words in
   `wizard/src/printer-sentences.js`.
7. **A figure the printer object gives as `null` leaves its row of the details out,** and the
   sending bar shows only with a percent. The mockup always drew every row; the Send step's card
   already leaves out a `null` figure. To overrule: show a dash for an unknown figure.
8. **Expected finish is the moment of the figures plus `remaining_min`:** the answer's moment, or,
   for a print gone quiet, the moment of the last news (`stale_age_s` before the answer). The
   documents are silent. To overrule: count from the answer for a quiet print too (a finish that
   moves on while nothing is heard).
9. **A print followed while the printer is `not_heard_from`** (after a restart) shows the print's
   rows with what is known, then "Waiting to hear from Shop H2S."; beside `offline`, `unreachable`
   or `not_understood` the print's rows win alone. The guide says the print's rows win over
   Offline; it is silent on the other three. To overrule: show only the state's line.
10. **The line of a print no longer followed stands while `current` is `null`.** The guide says
    "until the next print"; the next print is `current`. To overrule: hide it once `last_print`
    changes instead.
11. **"How to pair a printer" and "How to update it" lead to printer delivery's guide on GitHub,
    "Pairing in phase 5", in a new tab,** until phase 5 writes its page on pairing (not written).
    The documents name a page that does not exist. To overrule: another address in
    `PAIRING_GUIDE` (`wizard/src/printer-model.js`).
12. **A delivery job's first report of a stream that is the very report the page holds (the same
    `sequence`) is not told again,** and counts as nothing new for the waits of reopening. The
    contract says the first report is taken as current; telling the same report twice would make
    a front server that closes every stream at once be asked again without a pause. To overrule:
    tell it every time, and reopen after the waits regardless.
13. **A `429` `delivery.rate_limited` to the page's polling counts as an answer of the front
    server** (the panel line goes and waiting requests are sent again), and a `Retry-After` that is
    missing or cannot be read waits one second. The documents say only that it is asked again after
    the `Retry-After`, shown nowhere. To overrule: leave the board untouched by it; another
    fallback figure (`RATE_LIMITED_FALLBACK_S`).
14. **The asking of the printer's status waits for each answer before counting its ten seconds,**
    and a `refresh()` during an ask asks once more after it; a change of the current group forgets
    the printer shown and asks at once. The contract says "every 10 seconds". To overrule: a fixed
    ten-second beat, overlapping answers allowed.
15. **The fakes' model of the relay** (a send refused by the first refusal of the contract's
    table that the printer's `state` shows; a cancel by the delivery job's stage; a stop-following
    by `stale`; a pairing by the codes on offer) is mine; the documents ask only that the fakes
    answer the example files and every code on demand. Where a case needs another answer, a test
    scripts it. The `state` alone does not always name the first refusal, so the model reads it
    thus (corrected after review: it first answered `sending` and `starting` with
    `delivery.printer_busy`): `sending` and `starting` are a delivery job of the group in flight
    while the printer is not printing, so the first refusal is `delivery.job_in_flight`, since
    `delivery.printer_busy` is "the printer is printing"; `heating` and `printing` are
    `delivery.printer_busy`; `waiting_for_person` `delivery.printer_paused`. To overrule: the case
    list `wizard/tests/fakes/printer-cases.json` and both models change together.
18. **The fakes refuse a send to a `not_heard_from` printer with `delivery.daemon_never_reported`
    while `pairing` is `awaiting_daemon` or `daemon` is `null`, else `delivery.no_printer_status`.**
    Rule 4 of the contract's `state` puts two cases under one state: no sync since the token's
    collection or the front server's start (whose send refusal is `delivery.daemon_never_reported`,
    the restart table's answer), and a sync without the printer's status
    (`delivery.no_printer_status`). The printer object tells them apart only by `daemon`, which is
    `null` "while the relay has heard nothing from the daemon since the front server started". The
    fakes first answered `delivery.no_printer_status` whenever pairing was complete, unlike the
    real front server after a restart. To overrule: a field in the printer object that names the
    case, read by both fakes.
19. **An answer the page cannot show is checked field by field** (`isPrinter`): besides a state of
    the twelve and a name, every field the icon and the details read must be of the contract's
    type, or `null` or left out where the contract allows it (`last_print` with a sender and an
    `ended_at` that is a time, the figures of `current` and `silent_for_s` numbers, `current` and
    `daemon` objects). Anything else is decision 3's grey dot and "…"; before review, a
    `last_print` with a `null` sender threw in the details and a `remaining_min` that was not a
    number showed "NaN min". To overrule: draw what can be drawn of such an answer instead.
20. **The icon's sentence for a screen reader says "at least" with `silent_at_least` true**, as the
    details do ("Shop H2S has not been heard from for at least 3 minutes"). The documents give the
    words only for the details. To overrule: new words in `wizard/src/printer-sentences.js`.
21. **Escape closes the printer details unless it was meant for another box:** pressed while the
    focus is inside another dialog (`role` `dialog` or `alertdialog`), or stopped on its way by a
    box that takes it, as a confirmation does. The details listen in the bubbling phase for that;
    they first listened in the capture phase, ahead of every box opened later, so that the Escape
    that kept things in a confirmation (Unpair, item 4, sits in the details) also closed the
    details. The documents say only "Escape" closes them. To overrule: Escape closes every box at
    once.
22. **A change of the current group while an ask of the printer's status is under way** stops the
    ask and asks for the new group at once; an answer already arrived for the old group, but not
    yet read, is dropped and the new group asked as soon as it is. Before review that last case
    waited the ten seconds of the next regular ask. The documents say only that the page asks
    every ten seconds. To overrule: nothing to change but `wizard/src/printer.js`.
16. **The icon's details are redrawn only when the printer's status or advanced mode changes,**
    so that nothing is replaced under the pointer; "Not heard from for 7 minutes." therefore
    advances at each answer (every ten seconds) rather than every second.
17. **The details' look is the mockup's script, taken over:** the joined tab's placement, a touch
    pointer never opening them by resting, a click on details the pointer opened pinning them, and
    the move into advanced mode's name line.

### For the other builders

- **The printer object carries no share sent while a plate is on its way.** The mockup and the
  guide show "Sending 40%" on the icon and, in the details, the percent sent, the time left, the
  expected finish and a bar; the contract's `current.percent` is the printer's own percent and is
  `null` during `sending`, and nothing else carries the share. I built the nearest thing: "Sending"
  with no figure, and the details' description and sender only. A field such as
  `current.sent_fraction` (from the delivery job's `bytes_sent` and `bytes_total`) in the printer
  object would let the wizard draw the mockup's sending row; until then the sender's own page could
  take it from its delivery job's report (items 6 and 8).
- Nothing else of the contract was found that cannot be built as written.

## Targets missed

- **The sending state does not match the mockup:** the icon says "Sending", not "Sending 49%", and
  the details show neither "Done: sending 49%", Time left, Expected finish nor the bar (see "For
  the other builders"). Seen at every width in the `other_sending` pairs.
- **Times differ between the pairs** (an expected finish of 9:14 pm in the mockup beside 9:06 pm),
  since the mockup runs on the wall clock and the built page on a fixed one; the configuration's
  name is plain text beside the mockup's blue link, as in phase 2 (a user in one group). Every
  other pair matches pixel for pixel by eye: the icon's glyph, dot, word and colours, the joined
  tab, the grid, the amber line and the link.
- **The browser tests of the icon were written alongside the drawing and run green at their first
  run,** so I saw them fail by mutating the code instead (the open delay at 100 ms, and a click on
  the details no longer pinning them: the two tests that cover those failed); the fast suite's
  tests were each seen to fail before their code. This cannot be made good after the fact, so the
  reviewer's finding on it was answered by mutation only. The review's new test of a touch
  pointer's rest likewise covers code already written, and was seen to fail with the touch check
  removed; the review's other new tests failed before their fixes, or, for the fakes' accepted
  stop-following, cancel at once and reading of O, I and L, with the reviewer's mutations of them
  (each of which they now catch, in both fakes).
- None of the header's height: the header with its icon is 98.4 px at 320 px and 97.8 px from 480
  px, the mockup's at every width (`header.json`), where the phase 2 pictures recorded it 2 px
  short.

## Not done

- **What the details hold of later items:** the pairing form (item 4), Unpair this printer (item
  4), Stop following (item 7), and the last-print line going at the user's own next send (items 6
  and 8; it goes at 12 hours now). They are their items' work.
- **Nothing in the page follows a delivery job yet:** `followJob` can, and the page will when the
  print card (item 6) and coming back (item 8) are built; `refresh()` is likewise ready for their
  moments (after a send, a pairing, and so on) and called by nothing yet.
- **CLAUDE.md's row for the wizard** does not name the new `look-printer` target or phase 5's
  progress: the task kept this batch to `wizard/` and the wizard's own two documents.
- **The joined suite (`together/`) was not run:** it needs the front server's printer requests,
  being built elsewhere; against today's front server the page hides its icon, which the
  Python fake's phase 2 mode tests.

## For the owner to look at

- The pictures: `make -C wizard look-printer`, then open
  [the pairs](../look/wizard-p1-fake-following-icon/index.html) (the mockup's eight printer states
  and ten it never drew, at four widths, with the header's heights in
  [header.json](../look/wizard-p1-fake-following-icon/header.json)). The `other_sending` pairs show
  the one gap.
- The guide's new paragraph on phase 5 in
  [What is to be built, by phase](../../../../wizard/README.md#what-is-to-be-built-by-phase), and
  the decisions above that change what a user sees: 3 to 6, 9 and 11.
- The suites: `make -C wizard test` and `make -C wizard test-browser`. In the agent container the
  environment's `PLAYWRIGHT_BROWSERS_PATH` (`/opt/ms-playwright`) held an older Chromium build than
  the wizard's Playwright wants; the browser tests of the review ran with
  `PLAYWRIGHT_BROWSERS_PATH=$HOME/.cache/ms-playwright`, where `make -C wizard install` put it.

## The review, and what was declined

Pull request #61's review found two blocking problems and eight minor ones. Fixed: the fakes'
accepted stop-following, cancel at once and reading of O, I and L now have shared cases and stream
tests (the reviewer's mutations of each now fail both suites); `sending` and `starting` refuse a
send with `delivery.job_in_flight` (decision 15); a change of group during an ask is tested, both
the stop and the late answer, which also fixed the late answer's ten-second wait (decision 22); the
old daemon's line is tested under a print's rows; `not_heard_from` refuses by `daemon`
(decision 18); out-of-contract answers are the grey dot (decision 19); the screen reader hears "at
least" (decision 20); Escape meant for another box (decision 21); a touch pointer's rest is tested.
Declined: the finding that item 3's browser tests were not seen failing before their code, which
was already disclosed under "Targets missed" and cannot be redone after the code exists.
