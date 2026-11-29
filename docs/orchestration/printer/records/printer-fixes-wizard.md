# Record of batch printer-fixes-wizard

The final review's findings on the wizard's printer half
(`/var/tmp/penguin-printer-review/findings-wizard.md`, six findings, one blocking), checked against
the code and fixed test first, on the branch `printer/printer-fixes-wizard` from `main` at
`bfac62a`. Only `wizard/` and the wizard's two documents,
[its guide](../../../../wizard/README.md) and [its details](../../../../wizard/README-details.md),
were changed.

The code: `wizard/src/printing.js` (the kept figures, the wait after the upload, `elsewhere`, the
last print dropped at an unpairing), `wizard/src/sending.js` (`sendView`'s `elsewhere`, the busy
card's titles for the user's own other plate), `wizard/src/printer.js` (`unpairedAt`),
`wizard/src/printer-model.js` (`detailsOf`'s `unpairedAt`), `wizard/src/panel/send-step.js` (Send
alone when its label does not fit), `wizard/src/panel/printer-icon.js`, and the sentences in
`wizard/src/printer-sentences.js`. Tests: eight new and two changed cases in `tests/printing.test.js`,
one in `tests/sending.test.js`, one new and one changed in `tests/printer-status.test.js`, seven
cases in `tests_browser/test_print_card.py`, six in `tests_browser/test_send_printer.py`. Pictures:
`make -C wizard look-final-fixes`.

## The findings, each with what became of it

1. **[blocking] After a restart of the front server the print card loses its figures.** Checked:
   true. `printCard` drew the figures from the report alone, and the relay's first report after a
   restart carries none; `tests/printing.test.js` asserted `pct` empty. The departing side is the
   page: the architecture's restart table, the guide's
   [printer-status icon](../../../../wizard/README.md#the-printer-status-icon) and "A restart or a
   deploy" say the card keeps its last figures, and the relay cannot have them before the daemon's
   next sync. **Fixed**: the delivery job keeps the printer's last figures with the moment they are
   as of, and a running `printing` with none of the printer's word shows them until a report brings
   new ones; the guide's sentence that contradicted the rest is corrected.
2. **[minor] The Send step of a second plate shows only a greyed "Printing…" while the same user's
   other plate prints.** Checked: true (`sendView` returned `mine` for any `current.sender.you`).
   **Fixed**: the busy card in the user's own words; the row is added to the guide's table "When
   Send is not offered" and to the details' table.
3. **[minor] The print card falls back from a full bar to "Waiting for the printer to answer" with
   an empty bar before the start.** Checked: true (the share was drawn only on `uploading`).
   **Fixed**: after a whole upload the waits keep the bar full at 100% and the line reads "The file
   is on the printer. Waiting for the printer to answer".
4. **[minor] The card shows a fresh "Printing 0%" for a minute after the printer comes back idle
   from a mid-print loss.** Checked: the page draws what it is sent. The relay's reports in that
   minute are fresh (`stale` absent) and carry the figures from before the loss, while its own rule
   (`PRINT_VANISH_SECONDS`, two minutes of reports not showing the print) runs; nothing in the
   contract's progress report or printer object tells the page that the printer reports itself
   idle. **Left** (under "Targets missed", and for printer delivery's builder below). The drifting
   expected finish follows from the same stale figures sent as fresh; the page reckons it from the
   moment of the last fresh word, which is right for fresh figures.
5. **[minor] The last-print note and "Last print finished" survive Unpair and a new pairing.**
   Checked: true. **Fixed** on the page that sees the unpairing: the note goes at once, and neither
   the note nor the printer details show a print that ended before it. **Left in part** (under
   "Targets missed"): a page opened only after the new pairing still shows the earlier print's line,
   since the contract keeps `last_print` for the group for a day across an unpairing.
6. **[minor] At 320 px the Send button cuts off the default printer name.** Checked: true ("Send to
   Bambu Lab p…"). **Fixed**: the button says Send alone when the whole label does not fit. The
   print card's head "Sending to Bambu Lab printer" wrapping to two lines beside the percent is
   **declined**: it shows the whole name, cuts nothing, and the heading is the mockup's words; see
   decision 6.

## The second review's findings, each with what became of it

A reviewer who did not write the batch looked at pull request #78 (four blocking findings, five
minor). Each was checked against the code before anything changed; each test below was seen to
fail on the code as it was before its fix.

1. **[blocking] The test for the expected finish passes when the expected finish is wrong.**
   Checked: true (the clock moved 15 s inside one minute). **Fixed**: the Node test now moves the
   clock 40 s, takes the figures at 8:00:40 pm, restarts at 8:01:10 pm and asserts "8:33 pm",
   never 8:34 pm; the browser test (`test_a_restart_of_the_front_server_keeps_the_cards_last_figures…`)
   moves the page's clock 30 s and 40 s across a minute before the restart, so its comparison of
   the cells can fail. Each move is shorter than the stream's 45 s of silence, so the stream stays
   open. The mutation `asOf = lastNews` now fails both.
2. **[blocking] Nothing tests that a send just accepted on this page is never "your other
   plate".** Checked: true, and worse than the finding says: `!sent` in `sending.js` held only
   until the status's refresh after the `202` answered, so a `202` the page could not follow at
   once, with `GET /api/printer/mine` slow to answer, already read "Shop H2S is busy: printing
   your other plate." about the plate just sent. **Fixed**: `printing.js` holds the rule
   (`awaiting`, set from such a `202` until `GET /api/printer/mine` answers); the `!sent` guard in
   `sending.js` is gone, so one place holds the rule. Test: a `202` with no delivery job, `GET
   /api/printer/mine` held, the status naming the delivery job: the view stays `mine`.
3. **[blocking] Two more rules of the new code have no test.** Checked: true. **Fixed**: (a) a
   test whose figures come from a report gone quiet for 5 minutes: after a restart the expected
   finish is 8:28 pm, from the last news, never 8:33 pm; (b) a test of an upload, a fetch made
   again, then a wait: no figure, an empty bar, printer delivery's words alone. The mutations `at:
   now` and the removal of the `downloading` line each fail one test.
4. **[blocking] The browser suite fails without an added heavy process.** Checked: true, and the
   cause is found and fixed; the first record's account (only beside a heavy process, the
   container's throttling) was wrong. The stalled `page.check` in `open_preview` waited for the
   radio button to be "stable", which needs two animation frames; frames came 2 to 4 s late, the
   page's main thread answering in 5 ms meanwhile. They came late after a test that had moved the
   page's clock many seconds on the Send step: behind that step the layer preview asked for a
   frame on every frame (312 asks in 5 s of the clock), each doing a little drawing work, so a move
   of 70 s queued some 4,200 frames of work on the graphics side, which the next page then waited
   behind. The order of the suite put a test opening after such a test, the same tests each run
   with the same seed; this batch's longer clock moves in the restart test made it worse. **Fixed
   at its cause** in `panel/layer-preview.js`: out of sight (no `offsetParent`) the view draws
   nothing and asks for no frame, as the Layout view already does, and its `ResizeObserver` asks
   for a frame again when it is shown. Test:
   `test_the_layer_preview_out_of_sight_asks_for_no_frames_while_the_send_step_shows` (312 asks
   before, 0 after), which also shows the view drawing again on the Preview step. The batch's
   `ResizeObserver` on `#final-action` was ruled out: the same stalls came with `main`'s code at
   `bfac62a`, before this batch, and the page's layout did not move during a stall. A probe of
   the whole suite afterwards found no `page.check` waiting past 0.7 s.
5. **[minor] `elsewhere` assumes every print of this page's plate is followed once
   `printing.start()` has run.** Checked: true, for a refusal at the opening and for a change of
   group and back. **Fixed**: `opened` is true only once `GET /api/printer/mine` has answered in
   the current group (a refusal leaves it false); a change of group asks the new group's `GET
   /api/printer/mine` and sets it then; a delivery job that `live` named is another plate's only
   when its `slice` is not the sliced plate's (`liveSlices`). Tests for both cases; the details'
   sentence is rewritten.
6. **[minor] The `<=` against `unpairedAt` in `detailsOf` has no test of its boundary.**
   **Fixed**: a print that ended at the very moment the page saw the unpairing is left out; the
   mutation `<` fails it.
7. **[minor] The quiet line's `time(lastNews)` can be changed to `time(asOf)` and no test
   fails.** Checked: true; the two differ only over kept figures, and there `asOf` is the true
   one, since the line ends "these figures are from then". **Fixed** the other way round: the line
   now names `asOf`, with a test (kept 8:00 pm figures under a restart's report gone quiet at
   8:01 pm: "since 8:00 pm"); decision 9.
8. **[minor] `aria-label` is set even when the whole label fits.** Checked: true. **Fixed**:
   set only while the button is shortened; the browser tests assert none at 680 px and for "Send
   to Shop H2S" at 320 px.
   One more flaky test turned up in the reruns and is fixed at its cause:
   `test_page.py::test_the_page_runs_its_code_with_no_error_under_the_content_security_policy`
   failed once (seed 2359620520, not again with that seed) with the browser's own line "Failed to
   load resource: … 404" for `GET /api/printer`, which a front server of phase 2 answers with
   `front.no_such_request`. The test ended at `data-started`, before or after that answer as the
   load had it. It now waits for the whole opening and the icon hidden (so it saw the 404 every
   time, failing), and leaves that one line out as `conftest.py`'s `Wizard` does.
9. **[minor] A page clock off by hours would hide the note of a new pairing's print.**
   **Declined**: true as stated, and decision 7 already names it. The fix would need the front
   server to name the pairing a last print belongs to (or drop `last_print` at an unpairing),
   asked of it below; the page has nothing else to compare with. Under "Targets missed".

## Decisions made

1. **What the card keeps through a restart.** The architecture and the guide say "keeps its last
   figures"; they are silent on which. Chosen: the percent, the layer and layers, and the minutes
   left of the last running `printing` or `waiting_for_person` report that carried the printer's
   word, with the moment they are as of; the expected finish is reckoned from that moment, so it
   does not move at the restart. Not kept: the printer's words of its stage and a waiting message,
   because after a restart the card stands on the track by its own memory (`printerAt`), and a
   paused print's words shown again would be news the page does not have. Not greyed and no line:
   the guide gives the restart's seconds the icon's grey dot and "…", not the quiet line, which is
   for 40 seconds without news. To overrule: change `FIGURES` and `keptFigures` in `printing.js`
   and the guide's sentence under "After Send".
2. **Where the fault of finding 1 lies.** The relay cannot send figures it does not have until the
   daemon's next sync, and the architecture's row puts the keeping on the card. Chosen: the page
   keeps them; nothing is asked of the front server or the relay. To overrule: the relay would have
   to keep the last figures in its record of the delivery job, a contract change.
3. **The wait after the upload.** The finding offered a sentence of its own or a full bar. Chosen:
   both: the bar full at "100%", and "The file is on the printer." before printer delivery's own
   `stage_label`, so the stage stays printer delivery's words. Only after a report of `uploading`
   with every byte sent, until a fetch or an upload begins again; a page opened during that wait has
   seen no upload and shows the wait as before. To overrule: `uploadedOf` and `FILE_ON_PRINTER`.
4. **How the page knows the user's own print is another plate's.** The contract gives the page the
   delivery job's id (`current.delivery`) but not its slice job. Chosen: once the opening's coming
   back has run (`printing.start()`), which follows any print of the page's own plate, a delivery
   job of the user's that this page never followed in the current group is another plate's, sent
   from another tab or browser. Before that moment, and while a `202` of this page's awaits its
   following, the print stays the page's own. Asking `GET /api/printer/mine` for its slice job was
   not needed for that. To overrule: `elsewhere` in `printing.js`.
5. **The words for the user's own other plate.** The guide's table had no row. Chosen: the busy
   card with "Shop H2S is busy: printing your other plate." ("receiving your other plate.", "waiting
   for a person, printing your other plate."), the plate's description, the figures, and the same
   line "Send comes back when the printer is free; nothing queues."; no print card, which belongs
   to the tab that sent it. To overrule: the three sentences in `printer-sentences.js` and the
   guide's row.
6. **The Send button with a long name.** Chosen: "Send" alone when "Send to <name>" overflows the
   button, measured at each drawing and whenever the footer changes width; the whole label stays
   the button's accessible name and the caret's menu item; the card above names the printer. The
   print card's head is left to wrap, since it cuts nothing. To overrule: `setLabel` in
   `send-step.js`, and the guide's sentence under "The Send button".
7. **The last print and the pairing.** The guide said the note goes at the next send or after 12
   hours, and was silent on unpairing. Chosen: it goes with the pairing. The page keeps the moment
   it last saw the group with no printer (`unpairedAt` in `printerStatus`), and a print that ended
   at or before it is never the note and never a line of the printer details (finished, no longer
   followed, or a failed print's sender and layer). The page's clock is compared with the front
   server's `ended_at`, so a clock off by minutes could misplace a print that ended within those
   minutes of the unpairing, which the refusal of an unpairing during a print makes unlikely. To
   overrule: `ended` in `printing.js`, `detailsOf`, and the guide's sentence under "The user's last
   print".
8. **When the page may call the user's print "your other plate"** (second review, findings 2
   and 5). The documents are silent past decision 4. Chosen: never for a delivery job this page
   followed in the current group, never while a `202` of its own awaits `GET
   /api/printer/mine`, by its slice job when `GET /api/printer/mine` named it, and otherwise only
   once `GET /api/printer/mine` has answered in the current group. Where the page cannot know, it
   says the print is its own plate's (the greyed button following the stage), the smaller error:
   the other way it tells a user that the plate they just sent is another. After a refusal at the
   opening the page does not ask again by itself. To overrule: `elsewhere`, `opened`,
   `liveSlices` and `awaiting` in `printing.js`.
9. **The time the quiet line names over kept figures** (second review, finding 7). The details
   said "the report's arrival less its `stale_age_s`", written before figures were kept. Chosen:
   the moment the figures shown are as of, which is that same time when nothing is kept, so that
   "these figures are from then" is true. To overrule: the `stale` line of `printCard`.
10. **The layer preview out of sight** (second review, finding 4). The details were silent.
    Chosen: as the Layout view, nothing drawn and no frame asked for without an `offsetParent`;
    work left waits for the view to be shown. To overrule: the first lines of `loop` in
    `panel/layer-preview.js`.

## For the other builders

- **Printer delivery (finding 4).** While the printer's reports show a followed print not under way
  (`not_seen_since` set in `deliveries.py`), the relay sends fresh reports with the figures from
  before. A report that kept `stale` true, or that said the printer does not show the print, during
  those two minutes would let the card say so; it is a change to the contract's progress report.
- **The front server (finding 5).** `last_print` is the group's and outlives an unpairing by a day.
  Dropping it at an unpairing (or naming the pairing it belongs to) would let a page that never saw
  the unpairing leave it out too; it is a change to the contract's printer object.
- **The joined suite (finding 1).** `together/tests/test_browser_printer.py`'s restart walk checks
  the card's kinds only. An assertion that the card's percent is never empty across the restart
  would join the page's keeping; `together/` was not this batch's to change.

## Targets missed

- **The fresh "Printing 0%" after a printer comes back idle (finding 4)** is not fixed: about a
  minute of stale figures shown as fresh, as the review measured, until the relay's two-minute rule
  ends the print. Needs printer delivery (above).
- **A page opened only after a new pairing (finding 5)** still shows "Last print finished … (you)"
  for the earlier pairing's print, for up to 12 hours after it ended, and the last-print note when
  the user comes back. Needs the front server (above).
- **A page clock off by hours (second review, minor finding 5)** could hide the note of a new
  pairing's print, or show an earlier pairing's: the page compares its own clock with the front
  server's `ended_at`. Needs the front server (above).
- **A refusal of `GET /api/printer/mine` at the opening** leaves the page unable to say "your other
  plate" for the rest of its life in that group: the user's other plate then shows as the greyed
  button following its stage, as before this batch (decision 8).

## Not done

- **A joined assertion of the kept figures** in `together/`: another builder's folder at this
  moment (above).
- **CLAUDE.md's row for the wizard** does not name `look-final-fixes`: this batch kept to `wizard/`
  and its two documents.

## The suites' figures

- `make -C wizard test`, three runs in random order: 1,258 of 1,258 Node tests and 320 of 320
  pytest tests each time (Node seeds 3874115305, 2708652033, 50170824; pytest seeds 667906086,
  4196683507, 3781930874), 15.1, 15.9 and 15.9 s for pytest.
- `make -C wizard test-browser`, six runs in random order. Alone: 303 of 303 each time, 148.8,
  141.0 and 255.9 s (seeds 2067697598, 1849858983, 1520126055). Beside four spinning processes:
  302, 302 and 301 of 303, 252.1, 292.3 and 286.1 s (seeds 3823140361, 992601567, 3145436344), the
  failures as under "Targets missed".
- After the second review's fixes and the merge of `origin/main` (Sun 11-29):
  `make -C wizard test` three times: 1,264 of 1,264 Node tests and 320 of 320 pytest tests each
  time (Node seeds 3840563411, 3784443018, 14868991; pytest seeds 3036698505, 2448987788,
  2405844229). `make -C wizard test-browser` six times in random order. Alone (load average 2 to
  4 from the other builders): 304 of 304 at seed 1917447002, 303 of 304 at seed 2359620520 (the
  content-security-policy test, fixed as above and the suite rerun), then after that fix 304 of
  304 at seeds 2788799656, 1615560299 and 3165639441 (141.6, 141.0 and 197.9 s). Beside four
  processes each spinning a processor (load average 8 to 9.6): 304 of 304 at seeds 324935538,
  3691018741 and 3594519394 (761.7, 231.7 and 203.2 s; the container's throttled periods rose
  from 81,154 to 81,578 over them).
- Hand mutations of the second review: `asOf = lastNews`, `at: now` in `keptFigures`, the
  `downloading` line of `uploadedOf` removed, `awaiting` dropped from `elsewhere` and `<` for
  `<=` in `detailsOf` each fail at least one Node test; the layer preview's out-of-sight line
  removed fails its browser test (312 frames asked for).
- Hand mutations: `wantsKept` made always false fails the restart tests in Node (4) and in Chromium;
  `elsewhere` made always false fails the other-plate tests in both.

## For the owner to look at

- The pictures: `docs/orchestration/printer/look/final-fixes/index.html` (open it in a browser):
  the wait after the upload, the card just after a restart, the user's other plate, the Send step
  after Unpair, and a new pairing with "Bambu Lab printer" (Send alone at 320 px) with its details,
  each beside the mockup's nearest screen at 320 and 680 px. Made by
  `make -C wizard look-final-fixes`.
- The second review's fixes changed no screen's look: a print the page cannot yet place shows the
  greyed button already drawn, the quiet line's time is one word, the accessible name is not seen,
  and the layer preview draws as before when shown. So no new pictures were made; the ones above
  stand.
- To see the cause of the stalled openings: `test_the_layer_preview_out_of_sight_asks_for_no_frames_while_the_send_step_shows`
  in `wizard/tests_browser/test_send_printer.py` counts the frames the page asks for on the Send
  step (312 in 5 s of the page's clock before the fix, 0 after).
- The review's own pictures, for comparison: `/var/tmp/penguin-printer-review/walk/pictures/`
  (`320-12-end.png`, `320-22-tabA-send-while-in-flight.png`, `680-60-unpaired-send-step.png`).
