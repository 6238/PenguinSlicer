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
- **The browser suite beside a heavy process.** Three runs of `make -C wizard test-browser` beside
  four processes each spinning a processor (and the other builders' work: load average 8 to 10 on
  the container's 8 processors) failed 1, 1 and 2 of 303. Every failure was the same first action
  of the shared helper `open_preview` (`tests_browser/test_preview_step.py`, line 31,
  `page.check("#upload-units input[value=mm]")`), which waited past the page's 10-second bound for
  the radio button to be visible and stable, right after the page opened and before any code this
  batch changed runs; the failing tests were two of this batch's and one older one
  (`test_offline_since_before_a_restart_says_at_least`). The container's processor quota was
  throttling it: `/sys/fs/cgroup/cpu.stat` showed 81,120 throttled periods and 19,415 s throttled in
  all. The earlier record of wizard-p3 ran the same suite beside three spinning processes (load
  8.5) with no failure. Not fixed: raising the 10-second bound would hide a page that cannot be
  touched for 10 s after opening, and whether it is the page's opening work or the throttling alone
  was not settled.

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
- Hand mutations: `wantsKept` made always false fails the restart tests in Node (4) and in Chromium;
  `elsewhere` made always false fails the other-plate tests in both.

## For the owner to look at

- The pictures: `docs/orchestration/printer/look/final-fixes/index.html` (open it in a browser):
  the wait after the upload, the card just after a restart, the user's other plate, the Send step
  after Unpair, and a new pairing with "Bambu Lab printer" (Send alone at 320 px) with its details,
  each beside the mockup's nearest screen at 320 and 680 px. Made by
  `make -C wizard look-final-fixes`.
- The review's own pictures, for comparison: `/var/tmp/penguin-printer-review/walk/pictures/`
  (`320-12-end.png`, `320-22-tabA-send-while-in-flight.png`, `680-60-unpaired-send-step.png`).
