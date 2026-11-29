# The seam between the wizard and the front server, for the printer

The first joining of the wizard's printer half with the real front server running printer
delivery's real relay, batch printer-join-2-wizard-browser, Sat 2026-11-28 to Sun 2026-11-29
(Pacific time). Until then the wizard's printer half (records wizard-p1 to wizard-p3) had run
only against its two fake front servers (`wizard/tests/fakes/printer.js` and
`wizard/tests_browser/fake_printer.py`), and the front server with the relay had been driven
only over HTTP ([the seam of the front server and the relay](seam-front-relay.md)). This file
records, request by request, where the two sides, or the wizard's fakes and the real front
server, read the same words of the contract differently, which side departs, the evidence, and
what was done.

Read beside [the page's printer requests](../../../contracts/wizard-front-server.md#the-printer-from-phase-5),
[the relay and its caller](../../../contracts/relay-caller.md),
[the gaps the lanes recorded](contract-gaps.md) and the phase 2 seam,
[the wizard and the front server](../phase-2/seam-wizard-front.md). The code read: the wizard's
`printer.js`, `printer-model.js`, `pairing.js`, `sending.js`, `printing.js`, `following.js`,
`panel/printer-icon.js`, `panel/send-step.js` and `panel/print-card.js`; the front server's
`printer.py` and `streams.py` (`delivery_stream`); the relay's `service.py` and `deliveries.py`;
and the two fakes. The tests that ran the two together are
`together/tests/test_browser_printer.py` and `together/tests_orca/test_real_orca_printer.py`
([the joined suite's README](../../../together/README.md)); the batch's record is
[records/printer-join-2-wizard-browser.md](records/printer-join-2-wizard-browser.md).

## Short answer

The front server passes every printer request to the relay and its answer back unchanged
(`printer.py`'s `answered`), so the seam the wizard meets is the relay's answers through the
front server's rules. Joined in Chromium, every request the wizard makes reached its call and
came back as the wizard reads it: pairing from the daemon's code, the status every ten seconds,
a send and its refusal, the delivery job's stream through a restart of the front server, a
refresh, a cancel in time and too late, Stop following of a print gone quiet, and unpairing.
Seven mismatches were found, the seventh in the batch's review:

| # | What | Which side departs | Done |
|---|---|---|---|
| 1 | "The printer is busy" while a print is starting | The wizard's two fakes | Both fakes now answer `delivery.job_in_flight` for a print of the group whose figures are all `null`; one shared case holds them |
| 2 | The share of a plate sent | The contract (no field) | `current.sent_percent` added on both sides; the wizard's icon, details, busy card and print card show it |
| 3 | A failed print's Details | The contract (no field) | `failure_details` added on both sides; the print card folds it under Details |
| 4 | The print card's share counted the fetch as sent | The wizard, against the new field's meaning | The card's share is the upload's alone |
| 5 | Send with a long printer name overflowed the panel at 320 px | The wizard | The label is cut with an ellipsis; a browser test at 320 and 680 px |
| 6 | The share sent is not known between the upload's end and the start | Neither (both as written) | Kept; the icon reads "Sending 78%", then "Sending", then "Printing" |
| 7 | The card lit Printing, then went back to Heating, before the printer had reported the print | The relay, by the stage table's words | The wizard keeps such a report under Starting |

## Mismatches

### 1. `delivery.printer_busy` or `delivery.job_in_flight` while a print is starting

- **The contract** (the paragraph after the send's order, written by
  [the front server's joining](seam-front-relay.md#3-deliveryprinter_busy-or-deliveryjob_in_flight-while-a-print-is-starting)):
  "the printer is printing" is the printer's own report; while a delivery job of the group has
  not ended and the printer's report shows no print, a send of another slice job is
  `delivery.job_in_flight`, although the printer object may already read `printing`.
- **The fakes** answered by the printer object's `state` alone: `printing` was always
  `delivery.printer_busy`.
- **Evidence:** the relay's `_send_refusal` (busy only from the printer's report); the gaps'
  entry 33; a new case of `wizard/tests/fakes/printer-cases.json`, "another delivery job of the
  group printing by the daemon's word, before the printer's own report shows the print", seen
  failing in both fakes (the Node fake's test and the Python fake's) before the fix.
- **Done:** both fakes answer `delivery.job_in_flight` for `printing` when `current` is a
  delivery job of the group (`from_penguinslicer`) whose figures of the print (`percent`,
  `layer`, `total_layers`, `remaining_min`) are all `null`, which is what the real relay's
  printer object shows in that moment; `printing` with a figure stays `delivery.printer_busy`.
  The moment lasts about a second on one machine and is marked by no event, so no joined test
  holds it; the joined browser test of a refused send holds the other side of the rule, a
  second user's plate on its way while the printer shows nothing:
  `delivery.job_in_flight`, its sentence in place of Send, then the busy card.

### 2. The share of a plate sent

- **The mockup and the wizard's guide:** the icon "Sending 40%", the printer details' "Done:
  sending 40%" with a bar, the busy card's "40% sent", for every user of the group.
- **The contract** carried nothing for it: `current.percent` is the printer's own and `null`
  while sending (the gaps' entry 4). The wizard said "Sending" with no figure.
- **Done:** `current.sent_percent` in the printer object (both contracts, the example
  [printer-sending.json](../../../contracts/examples/wizard-front/printer-sending.json)), made by
  the relay from the bytes the daemon already reports while it uploads; the wizard shows it on
  the icon, in the details with its bar and on the busy card. Joined: the icon read
  "Sending 78%" in the walk (`test_a_user_pairs_slices_sends_and_follows_the_print_to_the_last_print_note`).
  Recorded as a decision the owner may overrule
  ([the record](records/printer-join-2-wizard-browser.md#decisions-made)).

### 3. A failed print's Details

- **The mockup and the wizard's guide:** a failed print card with a folded Details, "where the
  printer's screen shows the fault and what to check".
- **The contract** carried nothing a user may read beyond `message` and `remedy` (the gaps'
  entry 5).
- **Done:** `failure_details` on a final `failed` report of `delivery.print_failed`, the
  printer's own error code as a person reads it and where to look
  ([printer-delivery-failed.json](../../../contracts/examples/wizard-front/printer-delivery-failed.json));
  the print card folds it under Details as text. What to check is not known to printer
  delivery and is not said. Joined: the simulated printer's scenario `error_mid_print` fails
  the print on 0x07008011, and the card reads "The print failed partway through: the filament
  ran out." with "The printer reported error 0700 8011. The printer's screen shows the fault
  and its own help for it." under Details, Send back for the same plate
  (`test_a_print_the_printer_reports_failed_shows_its_details_folded_and_send_comes_back`).

### 4. The print card's share counted the fetch

- **The wizard as it was:** the print card's big figure and bar were the share of the file moved
  while it was fetched *or* uploaded, so a user saw the fetch run to 100 %, then the upload
  start again from 0 %.
- **The new field** counts the upload only: nothing has reached the printer while the daemon
  fetches. The wizard read "sent" two ways.
- **Done:** the card's share is the upload's alone (`printing.js`, `shareOf`); a Node test holds
  that a fetch shows no figure and an upload of 400 of 1,000 bytes shows 40 %.

### 5. Send with a long printer name

- **The fakes** name the printer "Shop H2S". **The real relay** names a printer found by its
  typed address, as the simulated printer always is, "Bambu Lab printer" (the front server's
  seam, "Seen while joining").
- **Evidence:** the look at 320 px ([look/final/](look/final/index.html), step 17 before the
  fix): "Send to Bambu Lab printer" with its caret ran past the panel's right edge.
- **Done:** the wizard departs from the mockup's rule that nothing leaves the panel. The label
  is cut with an ellipsis (`wizard/src/css/wizard.css`), its text and accessible name whole;
  `tests_browser/test_send_printer.py::test_send_with_a_long_printer_name_stays_inside_the_panel_and_is_cut_with_an_ellipsis`
  was seen failing at 320 px first.

### 6. No share sent between the upload's end and the start

- **Both sides as written:** `sent_percent` is the share while the stage is `uploading`; once the
  upload has ended the daemon waits for a fresh picture of the printer and for the start gate,
  in a stage under Sending, and the figure is `null`.
- **Evidence:** the joined walk's icon read, in order, "Free", "Sending", "Sending 78%",
  "Sending", "Printing …", "Free".
- **Done:** nothing. Saying 100 % there would need the relay to remember that this delivery
  job's upload ended whole, a field of the delivery job's own; the moment lasts a second or two
  on one machine. A target missed in the record.

### 7. Printing before the printer has reported the print

- **The contract:** the delivery job's stage `printing` is "the printer's reports", with
  `printer_stage` and the printer's figures beside it; the print card stands under Heating while
  `printer_stage` is `heating_bed` or `heating_nozzle`, else under Printing.
- **The relay** moves a delivery job to `printing` as soon as the daemon acknowledges the start
  (`Delivery.started` in `deliveries.py`), before the printer's first report: a report with no `printer_stage`
  and no `percent`. **The wizard** read it as Printing, with Heating lit as done, and went back
  to Heating a moment later when the printer's report named its stage.
- **Evidence:** the joined walk's print card, once its stages were asserted in order (the
  review of the batch): "none, sending, starting, printing, heating, printing, none"; the look's
  step 14 showed the card at Printing with Starting and Heating green, the button "Printing…".
- **Which side departs:** the relay, by the stage table's words; the wizard is the cheaper side
  to change, and the printer object's state table (rule 5) is untouched, so the icon may still
  read Printing in that moment.
- **Done:** the wizard keeps a running `printing` report that carries none of the printer's own
  word (no `printer_stage`, no `percent`) under Starting, with no "Printing" line under the track
  and Send reading "Sending…" (`printing.js`, `trackOf`; Node tests seen failing first). The
  joined walk now asserts "none, sending, starting, heating, printing, none".
- **The first report after a restart** (found in the second review) has the same shape:
  `Relay.restore` rebuilds a print under way as `printing` with none of the printer's word until
  the daemon's next sync. With the fix above alone the card went back from Printing to Starting
  (the joined restart test, watched: "none, sending, starting, heating, printing, starting,
  none"). Both fakes departed too: their restart kept `printer_stage` and `printer_stage_label`,
  so the wizard's own tests never met the shape. **Done:** the wizard keeps, for each delivery
  job, the place the printer's word last gave it (Heating or Printing) and stands a report
  without that word there, never back at Starting; both fakes' restart now leaves out the
  printer's word as the relay does, and a running `waiting_for_person` comes back `printing`;
  Node tests seen failing first, and the joined restart test now asserts the card's kinds in
  order, "none, sending, starting, heating, printing, none" (seen failing first with the
  `starting` after `printing`). A page opened between the restart and the daemon's next sync
  still shows Starting for that moment (the record's Targets missed).

## Request by request

| Request | The wizard reads | The real front server and relay give | The fakes, against the real | Joined in Chromium |
|---|---|---|---|---|
| `GET /api/printer` | The printer object; asks every 10 s, at once after each change; a `429` waits `Retry-After` | The relay's object, passed whole | Answer the example files the test sets; now `sent_percent` in each `current` | Every state the walk passes: No printer, the grey dot, Free, Sending (with its share), Printing, Heating, Free |
| `POST /api/printer/pairing` | `201` with the printer; `404` the sentence under the field | The same; the code read as printer delivery reads it | The same codes and bodies | The daemon's code typed in small letters with a space: `201`, "Paired with Bambu Lab printer. Everyone in Development Group can now send to it." |
| `DELETE /api/printer/pairing` | `200` with `no_printer` | The same; the daemon's next sync `403 unpaired` | The same | The icon back to No printer, the form back, the daemon saying it was unpaired |
| `POST /api/printer/deliveries` | `202` with the delivery job; `409` the sentence in place of Send and the status asked at once | The same, the relay's order | Now the relay's reading of "printing" (mismatch 1) | Accepted from the Send step; refused `delivery.job_in_flight` when another user's plate got there first, then the busy card |
| `GET …/deliveries/<id>` | The report, taken as current | The relay's report | The latest fed report | Not met: the stream was open throughout |
| `GET …/deliveries/<id>/events` | `version`, the first report as current whatever its sequence, rising sequences after; reopened when closed | The same; closed with no final at a stop | The same; `restart` lowers the sequence | Followed from `waiting_for_daemon` to `done`; reopened after a restart of the front server and after a refresh; held by the test and let through again |
| `POST …/cancel` | `200` and `202`; `409` start refusals on the card, Cancel sending goes | The same | The same | In time (the upload paced): the card goes, "Sending cancelled. Nothing reached Bambu Lab printer and nothing will print."; too late: `delivery.cancel_too_late`'s sentence on the card, which follows the print to its end |
| `POST …/stop-following` | `200` the final, the card goes, the notification | The same; offered only past the start while stale | The same | The daemon switched off: stale after the relay's 40 s, Stop following asked and confirmed, "Stopped following your print on Bambu Lab printer." |
| `GET /api/printer/mine` | `live` and `last_print` after a refresh | The same | The same | A refresh during a print opens on the Send step with the same print card |

What the contract left to the page and the joining confirmed as built alike: the first report
of every opened stream taken whatever its `sequence` (the restart test reopens the stream on a
new relay); `null` meaning "not reported" for every figure, never 0; whole seconds for
`stale_age_s` and a decimal for `elapsed_s`; the busy card's other user named by the display
name the front server's cookie gives ("Second User"); the rate limits never met by a page that
asks every ten seconds.

## Seen while joining, outside this seam

- The printer-status icon follows the printer's status every ten seconds while the print card
  follows its stream at once, so for up to ten seconds the icon may say "Sending 100%" or
  "Heating" while the card says "Printing 25%" (the look's steps 14 and 15). As designed.
- The daemon's `pair` prints "Connected to the printer  (SIM00H2S0001)." with two spaces where a
  printer found by its typed address has no name: printer delivery's sentence, not changed.
- A print gone quiet because its daemon is switched off keeps the icon on "Printing" until the
  two minutes of Offline; the joined test does not wait for them.
