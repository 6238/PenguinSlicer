# The printer contracts' gaps, as the two finished lanes met them

Every place where [the page's printer requests](../../../contracts/wizard-front-server.md#the-printer-from-phase-5)
or [the relay and its caller](../../../contracts/relay-caller.md) could not tell two cases
apart or said nothing, as the front server's builders and the wizard's builders recorded them
(each record's "For the other builders", and its decisions that begin from the contract's
silence), with what each side built and whether the two built the same thing, checked in the
code on `main` as of Sun 2026-11-29. The joining batch reads this file first.

A decision of a record that begins from the documents' silence on one side's own workings,
and touches nothing that passes between components, is not a gap of the contracts and has no
entry here; the records hold those. Of the wizard's, that is its screen (what a line says,
when a button turns off); of the front server's, its settings and keys, its stand-in's own
defaults, its stop, and how it writes the SHA-256 into its own record of a sliced file. A
decision on what one side does with a call, a line or an answer that the other side hands it
across the seam does have an entry, even when it only copes with something the contract does
not allow (entries 26 to 34). The records were searched for every decision that begins from
the documents' silence and every "For the other builders" item, a second time after the
review of this file.

The records are the front server's
[front-p1](records/front-p1-relay-standin-store-routing.md),
[front-p2](records/front-p2-printer-requests-streams.md) and
[front-p3](records/front-p3-log-telemetry-whole.md), and the wizard's
[wizard-p1](records/wizard-p1-fake-following-icon.md),
[wizard-p2](records/wizard-p2-pairing-send.md) and
[wizard-p3](records/wizard-p3-after-send-quiet-last-print-whole.md). "The relay" below is
printer delivery's relay as merged on `main` (`delivery/relay/`), built and joined to the front
server in batches printer-join-1 and printer-join-2.

## Short answer

- **One mismatch, closed since:** the sentences of printer delivery's refusals. The example
  files say "the computer beside the printer" and "PenguinSlicer", the wizard's guide's words;
  the relay's code wrote "the daemon's computer", "the printer service" and "printer delivery"
  when this file was written, and writes the examples' words since printer delivery's item 16
  ([entry 10](#10-the-words-of-printer-deliverys-sentences)).
- **Two gaps closed in this batch:** the missing example files
  ([entry 1](#1-answers-with-no-example-file)) and the missing `429` rows of three requests'
  tables ([entry 2](#2-the-429-of-unpairing-cancelling-and-stopping-following)).
- **Two gaps closed by batch printer-join-2-wizard-browser:** the share of a plate sent while it
  is on its way ([entry 4](#4-the-share-of-a-plate-sent-while-it-is-on-its-way)) and a failed
  print's details for a user ([entry 5](#5-a-failed-prints-details-for-a-user)), each a new field
  of both contracts, recorded as a decision the owner may overrule.
- **Everything else** listed here (entries 3 and 6 to 34) was built alike on both sides, or
  concerns one side only and is compatible with the other; entries 22 and 33, which could be
  held only once the relay joined, are held by the joined suite (each entry says how).

## The entries

### 1. Answers with no example file

- **Met by:** the front server (front-p1, front-p2 and front-p3, "For the other builders").
- **The contract:** lists every answer of every printer request, and says each has a complete
  example file; most `409` refusals of a send, a cancel and a stop-following, and the `429` of
  a send, an unpairing, a cancel and a stop-following, had none, so neither the stand-in relay
  nor the wizard's fakes could be held to them.
- **Built:** the front server's stand-in answers only example files, so it could not give
  those answers; the wizard's fakes gave them with sentences of their own.
- **Same?** Not applicable; closed in this batch. Every answer the page's contract lists, and
  the `503` that the relay's `StoreUnavailable` becomes, now has an example file named in
  [the examples' README](../../../contracts/examples/wizard-front/README.md). A test of the
  front server (`front/tests/test_printer_examples.py`) reads the contract's answers and fails
  for any without one; the stand-in relay has an example of every status of every call; both
  of the wizard's fakes answer each file, and a Node test reads the README to hold them to it.

### 2. The `429` of unpairing, cancelling and stopping following

- **Met by:** this batch, while writing entry 1.
- **The contract:** its rules said each limited request "lists this `429` among its answers",
  and the relay's contract listed `429` for `unpair`, `cancel` and `stop_following`; but the
  three requests' answer tables had no `429` row, only their "Limit" lines.
- **Built:** the front server passes the relay's `429` with its `Retry-After`; the wizard
  shows it where the button is and turns the button off for the wait (wizard-p2 decision 27
  for unpairing, wizard-p3 decision 9 for cancel and stop following).
- **Same?** Yes. The three tables now have the row, with
  [printer-change-rate-limited.json](../../../contracts/examples/wizard-front/printer-change-rate-limited.json).

### 3. A front server without the printer's requests

- **Met by:** both (front-p1 decision 2, front-p2 decision 1; wizard-p1 decision 2).
- **The contract:** silent on a front server that has no relay (every front server until the
  relay joins).
- **Built:** the front server without a relay answers each of the nine requests, and every
  path under `/printer/`, `404` `front.no_such_request`, as before phase 5. The wizard, met by
  that `404` on `GET /api/printer`, hides the printer-status icon and does not ask again.
- **Same?** Yes: the wizard reads exactly the answer the front server gives.

### 4. The share of a plate sent while it is on its way

- **Met by:** the wizard (wizard-p1 "For the other builders" and decision 5; wizard-p3
  decision 4).
- **Closed** by batch printer-join-2-wizard-browser
  ([the seam, mismatch 2](seam-wizard-front-printer.md#2-the-share-of-a-plate-sent)).
- **The contract:** the printer object's `current.percent` is the printer's own and is `null`
  while `sending`; `current.sent_percent`, an integer from 0 to 100, is the share of the sliced
  file uploaded to the printer while the delivery job's stage is `uploading`, `null` otherwise.
- **Built:** the relay makes `current.sent_percent` from the daemon's `bytes_sent` and
  `bytes_total`; the front server passes it as it is; the wizard's icon ("Sending 40%"), its
  details with their bar, the busy card and the sender's print card show it.
- **Same?** Yes.
- **Before the batch:** neither side had a field; the icon said "Sending" with no figure.

### 5. A failed print's details for a user

- **Met by:** the wizard (wizard-p3 "For the other builders" and decision 13).
- **Closed** by batch printer-join-2-wizard-browser
  ([the seam, mismatch 3](seam-wizard-front-printer.md#3-a-failed-prints-details)).
- **The contract:** an error report's `detail` is never shown to a user; `failure_details`, a
  string of at most 300 characters on a final `failed` report of `delivery.print_failed`, says
  what the printer reported of the fault and where to look for more.
- **Built:** the relay writes it from the printer's own error code; the front server passes the
  final report as it is; the wizard's failed card folds it under Details.
- **Same?** Yes.
- **Before the batch:** neither side had a field; the failed card had no Details.

### 6. The headers of the relay's answer

- **Met by:** the front server (front-p2 decision 3).
- **The contract:** an `Answer`'s headers are "only `Retry-After`, on a `429`".
- **Built:** the front server passes every header of the relay's `Answer`, then sets its
  version and `Cache-Control` after them. The relay builds `Answer(429, …, {"Retry-After": …})`
  and no other header.
- **Same?** Yes in effect, while the relay keeps to the contract.

### 7. What makes a body an error report

- **Met by:** the front server (front-p2 decision 2).
- **The contract:** the front server writes "its error line when the body is an error report",
  without saying how one is told.
- **Built:** the front server treats a status of 400 or more with a body that has a `code`
  as a passed error report. Every refusal the relay builds carries a `code`.
- **Same?** Yes.

### 8. A send's three unknown cases share one detail

- **Met by:** the front server (front-p2 decision 9).
- **The contract:** "the three alike in status and body".
- **Built:** the front server gives the three one `detail` and tells them apart only in its
  `refused` line. The wizard never reads a `detail`.
- **Same?** Yes.

### 9. A refusal of a send carries no `where`

- **Met by:** the contract's own batch (printer-0 decision 44); checked here.
- **The contract's example** of a busy printer has no `where`, since no delivery job exists
  and a send is no stage.
- **Built:** the relay's table of codes gives the send's refusals the stage `send`, and its
  service takes it out of every refusal of a send (`_without_send_stage`). The wizard reads no
  `where` on a send.
- **Same?** Yes; the new example files of a send's refusals carry no `where`.

### 10. The words of printer delivery's sentences

- **Met by:** this batch, while writing entry 1.
- **The contract:** fixes the codes, not the sentences; the examples' README says their
  sentences are "the sentences printer delivery writes from phase 5", and the plan names those
  words as printer delivery's item 16, still to be built.
- **Built:** the example files, old and new, use the wizard's guide's words: "the computer
  beside the printer" (as the stage labels do) and "PenguinSlicer" where a sentence names the
  service (as the example of `delivery.outcome_unknown` already did). The relay's table of
  codes (`delivery/relay/penguin_delivery_relay/errors.py`) still writes "the daemon's
  computer", "the printer service" and "printer delivery" in the refusals of a send (`delivery.daemon_never_reported`,
  `delivery.daemon_silent`, `delivery.printer_unreachable`, `delivery.printer_state_unrecognised`),
  of a cancel (`delivery.start_being_sent`) and of a stop-following
  (`delivery.start_not_shown_yet`), and in `delivery.outcome_unknown`. The wizard shows a
  `delivery.*` sentence as it is given.
- **Same?** No: a mismatch. The relay departs from the guides, whose words the examples
  follow. Not fixed in this batch, which may not edit `delivery/` while its builder works
  there. Printer delivery's item 16 ([The words](../../../delivery/README-details.md#the-words))
  already requires it: the daemon's computer is "the computer beside the printer" in a sentence
  a user reads, and "each code's sentences that an example file carries equal the file's", so
  the new files make that test cover twelve more codes (`delivery.not_paired`, `delivery.daemon_never_reported`,
  `delivery.daemon_silent`, `delivery.no_printer_status`, `delivery.printer_unreachable`,
  `delivery.printer_state_unrecognised`, `delivery.printer_paused`, `delivery.job_in_flight`,
  `delivery.start_being_sent`, `delivery.already_finished`, `delivery.start_not_shown_yet` and
  `delivery.not_started`). Until then a user would read "the daemon's computer" in those refusals.
  **Closed (delivery-6-telemetry-words-whole):** the relay's table of codes writes "The
  computer beside the printer" and the examples' sentences; `delivery/tests/test_words.py`
  holds every `delivery.*` example file's sentences equal to the relay's. The old words survive
  only in the relay's patterns for the texts older daemons send (`RULES`), which no user reads.

### 11. The relay made once in a process

- **Met by:** the front server (front-p1, "For the other builders").
- **The contract:** "`Relay(...)` may be made once in a process".
- **Built:** the front server's fast suite makes one relay with each application, hundreds in
  one process, reading the sentence as "needs to be made only once". The relay's service holds
  its state in each object and has no check that refuses a second one.
- **Same?** Yes. The joining batch can run the front server's suite on the real relay.

### 12. The store tests' names

- **Met by:** the front server (front-p1, "For the other builders").
- **The contract:** the relay names every record with a name beginning `printer/`.
- **Built:** the front server's store refuses any other name with `ValueError`; the relay's
  `testing.store_tests` uses only names under `printer/tests/` and `printer/elsewhere/`.
- **Same?** Yes.

### 13. `relay.start()` and `relay.stop()` raising

- **Met by:** the front server (front-p1 decision 12 and "For the other builders"; front-p3
  "For the other builders").
- **The contract:** silent on either raising.
- **Built:** the front server stops its own start if `start()` raises, and writes
  `relay_stop_failed` with the trace and goes on if `stop()` raises. The relay's `start()`
  notes the time, writes a line and starts its thread, raising nothing in honest use; its
  `stop()` raises `RuntimeError` if its thread has not ended within ten seconds.
- **Same?** Yes: each failure the relay can raise is one the front server handles.

### 14. What reaches `daemon_app`

- **Met by:** the front server (front-p1, "For the other builders").
- **The contract:** the front server hands every `/printer/` request on unchanged, with
  `REMOTE_ADDR` and `wsgi.url_scheme` set; the relay applies no proxy rule of its own.
- **Built:** a body of 7,500,085 bytes or more is refused by the front server's web server
  before it is read (the contract now says so); the web server passes no `X-Forwarded-*`
  header. The relay refuses a body over 65,536 bytes itself and reads no forwarding header.
- **Same?** Yes.

### 15. `RelaySettings.held_wait_s`

- **Met by:** the front server (front-p1, "For the other builders").
- **The contract:** names the held wait's 55 seconds as a figure of `RelaySettings` without
  its field's name.
- **Built:** the stand-in names it `held_wait_s`, and so does the relay; the front server
  sets only `dev`.
- **Same?** Yes.

### 16. A listener called before `subscribe` returns

- **Met by:** the front server (front-p2, "For the other builders", decision 20).
- **The contract:** says the listener is called on whichever thread made the change, silent on
  a change during `subscribe` itself.
- **Built:** the front server's stream is ready for a listener's call before `subscribe`
  returns. Whether the relay ever makes one is the relay's; either way the front server copes.
- **Same?** Compatible. **Joined (printer-join-1-real-relay):** the relay does make such a
  call; the stand-in now can, and the front server is tested for it
  ([the seam, mismatch 2](seam-front-relay.md#2-a-listener-called-inside-subscribe)).

### 17. `sliced_files.expiry` and `sliced_files.open` beyond the contract's cases

- **Met by:** the front server (front-p2 decisions 12, 15 and 16, "For the other builders").
- **The contract:** `expiry` gives `None` when the sliced file is no longer kept; `open`
  raises `SlicedFileGone` for a record "missing or `expired`".
- **Built:** the front server's `expiry` answers `{"slice", "expires_at": null,
  "expires_in_s": null}` while `print_live` is true and never looks for the file; its `open`
  raises `StoreUnavailable` for a record of a newer format and `SlicedFileGone` for any state
  but `stored`. The wizard, given a sliced file whose `expires_at` is `null`, holds its expiry
  count (wizard-p3 decision 21), as the contract's sliced file's details say of a file in use.
- **Same?** Yes.

### 18. The one-line description

- **Met by:** the front server (front-p2 decisions 5 and 6).
- **The contract:** fixes the rule for a well-formed plate configuration.
- **Built:** the front server's description is never empty and at most 200 characters; a
  sliced file stored before phase 5 is described "`<n>` instances", "1 instance" or "A plate".
  The relay requires a string of at most 200 characters; the wizard shows it as given.
- **Same?** Yes.

### 19. The first report of a stream, whatever its sequence

- **Met by:** the contract's own batch (printer-0 decision 17); checked here.
- **The contract:** the page takes the first report of every opened stream, and every asked
  answer, as current whatever its `sequence`.
- **Built:** the wizard's following takes the first report of a stream and every asked answer
  whatever its sequence, and within one stream ignores a report not above the last. The front
  server passes the relay's reports in the order given.
- **Same?** Yes.

### 20. `Retry-After` always sent

- **Met by:** the wizard (wizard-p2, "For the other builders").
- **The contract:** every `429` `delivery.rate_limited` carries `Retry-After`.
- **Built:** the wizard reads it on pairing, sending, unpairing, cancelling and stopping
  following, and waits 60 seconds without it; the front server passes the relay's header; the
  relay always sends one, 1 to 60. `front.too_many_streams`, the front server's own `429`,
  carries none, and the wizard follows by asking every two seconds without waiting for one
  (the contract is silent; its new example file says so).
- **Same?** Yes.

### 21. Recovering after a lost answer

- **Met by:** the wizard (wizard-p2, "For the other builders").
- **The contract:** a resent pairing whose code was collected meanwhile is `404`
  `delivery.pairing_code_unknown`, after which `GET /api/printer` shows the printer; a resent
  send of a live delivery job is `202` with it.
- **Built:** the wizard asks `GET /api/printer` after such a `404`, and, should a resent send
  meet `409` `delivery.job_in_flight` all the same, asks `GET /api/printer/mine` and follows
  `live` when it uses the same slice job. The front server passes both; the relay checks the
  repeat of a send first.
- **Same?** Yes, as far as each side is built; joined only at item 10.

### 22. What the wizard relies on of the relay

- **Met by:** the wizard (wizard-p3, "For the other builders").
- **The contract:** says each of these, and no test across the seam holds it yet.
- **Built:** the wizard relies on `GET /api/printer` showing the user's own print
  (`current.sender.you`, `current.delivery`) from the moment a send is accepted; on
  `sliced_file_kept` on every final report; and on `live` of `GET /api/printer/mine` never
  naming a delivery job that its stream calls unknown. The front server passes each as the
  relay gives it.
- **Same?** Not checkable until the relay joins: the joining batch's walk from pairing to a
  finished print holds all three. **Joined (printer-join-1-real-relay):** yes; the joined
  walk holds `current.delivery` and `current.sender.you` and `live` from the accepted send,
  and `sliced_file_kept` on the final report.

### 23. The word for `starting` on the icon

- **Met by:** the wizard (wizard-p1 decision 5).
- **The contract:** rule 5 of `state` gives the icon "Sending, Heating, Printing or Waiting",
  naming none for `starting`.
- **Built:** the wizard says Printing, with the percent when given; the front server passes
  the state.
- **Same?** Yes (one side only).

### 24. The relay's log lines

- **Met by:** the front server (front-p3, "For the other builders").
- **The contract:** the relay's lines carry `component` `"relay"` or `"daemon"`, and no line
  holds a secret.
- **Built:** the front server writes any other component as `relay` with `component_named`,
  withholds fields named as secrets at any depth, and replaces the relay's secret keys in
  every text of a line. It cannot recognise a token under another name or inside free text;
  the relay's own tests must hold that.
- **Same?** Yes as far as the front server can see; the rest is the relay's to hold.

### 25. A path under `/printer/` with encoded or doubled slashes

- **Met by:** the front server (front-p1 decision 15).
- **The contract:** "hands every request whose path begins `/printer/`", silent on encoded or
  doubled slashes.
- **Built:** the front server reads the path as sent, the request's target, so `//printer/x`
  and `/printer%2Fx` are its own to refuse (`404` `front.no_such_request`) and never reach the
  relay. The relay's `daemon_app` routes only paths under `/printer/daemon/` and
  `/printer/download/`, as its web framework decodes them, and answers any other path under
  `/printer/` itself, `404` `{"error": "not found"}`.
- **Same?** Compatible: every path the front server hands on begins `/printer/` as sent, so
  the relay never meets one the front server would read differently.

### 26. The relay's `fields` of another form than a mapping of names

- **Met by:** the front server (front-p3 decision 2).
- **The contract:** `log(component: str, event: str, fields: dict)`; silent on anything else.
- **Built:** the front server writes one line whatever it is given: `None` is no field, a key
  that is not text is its text, fields that are not a mapping are one field
  `fields_unreadable`, an event that is not text is its text. The relay's `Service.log` always
  passes a `dict` of its keyword arguments (text names, `None` values left out), and
  `Service.log_daemon` passes `dict(fields)` of the daemon's telemetry fields as given; the
  relay's telemetry (`telemetry.py`) calls `log_daemon` for each report it keeps.
- **Same?** Compatible: the relay never passes another form, and the front server copes if it
  did. A daemon's field of a name that is not text would be written as its text.

### 27. A relay's field named `time`, `component` or `event`

- **Met by:** the front server (front-p3 decision 3).
- **The contract:** the front server adds `time`, `component` and `event` first; silent on a
  field of the relay's of one of those names.
- **Built:** the front server drops such a field, as for every line of the log. No line of the
  relay's on `main` passes a field of those names; the daemon's telemetry names its own time
  `daemon_time` (printer delivery's [daemon telemetry](../../../delivery/README-details.md#daemon-telemetry)).
- **Same?** Yes: neither side writes such a field. A future telemetry field of one of those
  names would be lost, which the relay's tests of its telemetry must keep from happening.

### 28. The relay's fields named `component_named` or `withheld`

- **Met by:** the front server (front-p3 decision 12).
- **The contract:** gives the relay neither name and is silent on a relay that supplies one.
- **Built:** the front server does not write a relay's field of either name, so each means
  only what the front server says. No line of the relay's on `main` passes either.
- **Same?** Yes.

### 29. A relay's line of a component other than `relay` or `daemon`

- **Met by:** the front server (front-p3 decision 1).
- **The contract:** the relay calls `log` with `component` `"relay"` or `"daemon"`; silent on
  any other.
- **Built:** the front server writes a line of any other component, of any type, as `relay`,
  with the name it was given in `component_named`, so that no line of the relay's passes for
  the front server's, the slice service's or the page's. The relay's `Service.log` always
  passes `"relay"` and `Service.log_daemon` always `"daemon"`.
- **Same?** Compatible: the relay never passes another component, and the front server copes if
  it did.

### 30. A relay's field whose name withholding makes another field's

- **Met by:** the front server (front-p3 decisions 16 and 18).
- **The contract:** no line holds a secret; silent on what becomes of a field's name that holds
  one.
- **Built:** the front server writes a field's name that holds one of the relay's secret keys
  with the key withheld, and when that name then equals another name of the same object it
  takes the first free name of `<name> 2`, `<name> 3`, and so on; names withholding did not
  change never move. So the log's reader can meet a relay's field under a name the relay did not
  give, but only for a name that held a secret key. No line of the relay's on `main` names a
  field with a key.
- **Same?** Compatible: the relay's honest lines keep every name; only a line that already broke
  the contract is renamed, and it loses no value.

### 31. An exception escaping `daemon_app`

- **Met by:** the front server (front-p1 decision 18).
- **The contract:** the relay answers every failure of a daemon's request itself; silent on an
  exception that escapes.
- **Built:** the front server answers an exception escaping `daemon_app` before its answer
  began `500` `front.unexpected`, with its `error` line, and raises one after the answer began
  to the web server. The relay's `daemon_app` has a handler for every exception
  (`errorhandler(Exception)`), its own `500` with an error report and a `daemon_request_failed`
  line, so nothing escapes it in honest use.
- **Same?** Compatible: the front server's answer is a backstop the relay never reaches.

### 32. The contents handed to the store's `put`

- **Met by:** the front server (front-p1 decision 26).
- **The contract:** `put(name, data: bytes, ...)`, naming no failure for `data` of another type.
- **Built:** the front server's `RelayStore.put` refuses contents that are not `bytes`,
  `bytearray` or `memoryview` with `TypeError`, before the bucket. The relay always passes
  `records.encode(...)`, which is `bytes`, and its `testing.store_tests` pass only `bytes`.
- **Same?** Yes.

### 33. Which refusal a send meets when the printer's `state` names two cases

- **Met by:** the wizard (wizard-p1 decisions 15 and 18).
- **The contract:** rule 4 of `state` puts under `not_heard_from` both no sync since the token's
  collection or the front server's start (`delivery.daemon_never_reported`) and a sync without
  the printer's status (`delivery.no_printer_status`); and `sending` and `starting` do not by
  themselves say whether the printer is printing.
- **Built:** the wizard's two fakes answer `delivery.daemon_never_reported` while `pairing` is
  `awaiting_daemon` or `daemon` is `null`, else `delivery.no_printer_status`; and `sending` and
  `starting` with `delivery.job_in_flight`, `heating` and `printing` with
  `delivery.printer_busy`, `waiting_for_person` with `delivery.printer_paused`. The relay's
  `_send_refusal` answers `delivery.daemon_never_reported` with no token collected or no sync
  since its start, then the printer's own refusal (`no_printer_status`, busy, paused,
  unreachable, unrecognised) from the printer's status, and only then `job_in_flight` for a
  delivery job of the group not ended, so a printer that is idle while the group's job is sent
  gives `job_in_flight`.
- **Same?** Yes, as read in the code: the fakes' order is the relay's. Only the joining batch's
  walk can hold it across the seam. **Joined (printer-join-1-real-relay):** not quite. The
  relay reads "printing" as the printer's own report, so for the moment between the daemon
  saying the start command went (stage `printing`) and its next sync bringing the report, a
  send is `delivery.job_in_flight` while the fakes say `delivery.printer_busy`. The contract
  now says the relay's reading; the fakes are the wizard's joining batch's
  ([the seam, mismatch 3](seam-front-relay.md#3-deliveryprinter_busy-or-deliveryjob_in_flight-while-a-print-is-starting)).
  **Fixed (printer-join-2-wizard-browser):** both fakes answer `delivery.job_in_flight` for a
  print of the group whose figures are all `null`
  ([the seam of the wizard, mismatch 1](seam-wizard-front-printer.md#1-deliveryprinter_busy-or-deliveryjob_in_flight-while-a-print-is-starting)).

### 34. A success the page cannot read

- **Met by:** the wizard (wizard-p2 decisions 26 and 28; wizard-p3 decision 1).
- **The contract:** a pairing's `201` carries the paired `printer`, a send's `202` its
  `delivery`; silent on a success whose body lacks them.
- **Built:** the wizard, given a `201` whose `printer` it cannot read, waits for the next status
  answer instead of naming a printer; given a `202` without a readable `delivery`, keeps the send
  a success and follows `live` of `GET /api/printer/mine` with this slice job. The front server
  passes the relay's body as it is; the relay's `pair` answers `201` with its printer object and
  `send` `202` `{"delivery": ...}` always.
- **Same?** Compatible: the relay never sends such a body, and the wizard copes if it did.
