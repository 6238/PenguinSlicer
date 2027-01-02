# Examples: the wizard and the front server

Each file here is one example request, answer or window message of
[the contract between the wizard and the front server](../../wizard-front-server.md), written
out whole from the example that stands inline in the contract, where a link to the file
stands beside it. A file holds exactly what its inline example holds; where the inline example
is shortened (an ellipsis, a placeholder in angle brackets), the file completes it with values
taken from the other contracts' examples, so that every file is a complete request or answer. The printer's files of phase 5 have no
inline example: the contract defines each of their objects field by field and links each
file beside the answer it shows.
The contract wins over a file wherever the two differ.

One file holds values that break a rule of the contract, because the contract's own example
holds them: [part-record.json](part-record.json) carries a `slice.part_not_watertight`
warning beside `volume_mm3` 9910.4, as the inline record does, while the contract says
`volume_mm3` is `null` for a surface that is not closed. A check of the part's record should
not take that pair as the rule.

The slice service's reports and summary, passed unchanged, carry lengths of time with a
fraction or written as a decimal (`elapsed_s` 31.5 and 52.8 in [slice-done.json](slice-done.json)
and [slice-events.txt](slice-events.txt), `print_time_s` 2145.0 in the summary of both and of
[slice-summary.json](slice-summary.json)), as the contract allows for those two; the values
the front server reckons itself (`expires_in_s`, and the files' invented printer delivery
figures) are whole.

The `done` report of [slice-done.json](slice-done.json) and [slice-events.txt](slice-events.txt)
carries no `stage`, `stage_label` or `fraction`, as the real one does not. One report differs
from what the slice service sends, which the front server passes unchanged
([the record of the seam](../../../docs/orchestration/phase-2/seam-wizard-front.md#mismatches)):
the real first `running` report, which the `202` of [slice-accepted.json](slice-accepted.json)
often carries in place of its `queued` one, has no `stage`. A reader acts on it either way.

The files show shapes, not one story: [slice-accepted.json](slice-accepted.json) names
[the phase 2 plate configuration](../plate-configuration-phase-2.json), of 4 instances, while
the summary that slice job `3f9a1c2b` carries in [slice-done.json](slice-done.json),
[slice-events.txt](slice-events.txt) and [slice-summary.json](slice-summary.json) is the
slice service's [example of the sliced file's details](../sliced-file.json) unchanged, of 3
instances.

The front server's builder and the wizard's builder each check their stand-ins against these
files, and printer delivery's builder checks the relay's answers against the printer's files
(their bodies are what the relay hands the front server:
[the relay and its caller](../../relay-caller.md)).

| File | What it is | Phase |
|---|---|---|
| [me.json](me.json) | The `200` answer to `GET /api/me`: the signed-in user, their two groups, their configurations and the printer they last sent to | 2 |
| [me-only-me.json](me-only-me.json) | The same for a user in no Onshape group | choosing a printer |
| [me-claude.json](me-claude.json) | The same for a user who may use PenguinSlicer through Claude: `claude` true | Claude |
| [claude.json](claude.json) | The `200` answer to `GET /api/claude`: one Claude connection, and one that ended by itself | Claude |
| [claude-none.json](claude-none.json) | The same before the first Claude connection | Claude |
| [claude-code-shown.json](claude-code-shown.json) | The same while a connection code is good | Claude |
| [claude-code-request.json](claude-code-request.json) | The body of `POST /api/claude/code` | Claude |
| [claude-code.json](claude-code.json) | Its `201` answer: the connection code and until when it is good | Claude |
| [configurations.json](configurations.json) | The `200` answer to `GET /api/configurations` | choosing a printer |
| [configuration-write-request.json](configuration-write-request.json) | The body of `PUT /api/configuration`: `based_on` and the whole document, here [the hand-written configuration](../configuration-hand-written.json) | 2 |
| [configuration-written.json](configuration-written.json) | The `200` answer to that `PUT`: the new `revision`, `source` `"group"` and the group's name | 2 |
| [part-record.json](part-record.json) | The `201` answer to `POST /api/parts?units=in`: the part's record, with one `slice.part_not_watertight` warning | 2 |
| [slice-accepted.json](slice-accepted.json) | The `202` answer to `POST /api/slices` for [the phase 2 plate configuration](../plate-configuration-phase-2.json): the slice job, waiting behind two others | 2 |
| [slice-done.json](slice-done.json) | The `200` answer to `GET /api/slices/<slice>` for a finished slice job: its `done` report, carrying the sliced file's details | 2 |
| [slice-events.txt](slice-events.txt) | `GET /api/slices/<slice>/events`: the `version` event, a running report, a comment line and the final `done` report | 2 |
| [slice-summary.json](slice-summary.json) | The `200` answer to `GET /api/slices/<slice>/summary`: the sliced file's details, later than the `done` report and so with fewer seconds to expiry | 2 |
| [report-failure-request.json](report-failure-request.json) | The body of `POST /api/reports/failure`: a part the page cannot draw | 2 |
| [report-drawing-request.json](report-drawing-request.json) | The body of `POST /api/reports/drawing`: one summary of the Preview step, with its Preview fields | 2 |
| [signout.json](signout.json) | The `200` answer to `POST /api/signout` | 3 |
| [signin-window-signed-in.json](signin-window-signed-in.json) | The message the callback's small window sends its opener after a sign-in | 4 |
| [signin-window-failed.json](signin-window-failed.json) | The message the small window sends its opener after a failed trip, here one the user refused, with its error report | 4 |
| [sign-in-renewing.json](sign-in-renewing.json) | The `503` answer to a request whose renewal of Onshape's tokens was refused: a quiet retry | 4 |
| [printer-no-printer.json](printer-no-printer.json) | The `200` answer to `GET /api/printer`: no printer paired | 5 |
| [printer-free.json](printer-free.json) | The `200` answer to `GET /api/printer`: free, after another user's print that finished | 5 |
| [printer-free-with-sources.json](printer-free-with-sources.json) | The `200` answer to `GET /api/printer`: free, with its nozzle, the external spool and an AMS of four slots, one empty | 5 |
| [printer-free-for-plate.json](printer-free-for-plate.json) | The `200` answer to `GET /api/printer` asked with `slice`: the same, with the relay's verdict on the plate, a slot preselected and a warning on another (`for_plate`) | 5 |
| [printer-free-for-plate-nozzle-refused.json](printer-free-for-plate-nozzle-refused.json) | The `200` answer to `GET /api/printer` asked with `slice`: a standard nozzle against a plate sliced for a high-flow one, so Send is refused | 5 |
| [printer-sending.json](printer-sending.json) | The `200` answer to `GET /api/printer`: another user's plate on its way, 40 percent of it uploaded (`current.sent_percent`) | 5 |
| [printer-preparing-yours.json](printer-preparing-yours.json) | The `200` answer to `GET /api/printer`: the asking user's own print while the printer prepares it, homing, its figures given at 0 percent and layer 0 of 74, the printer paired by its address and named by its model | 5 |
| [printer-printing-yours.json](printer-printing-yours.json) | The `200` answer to `GET /api/printer`: the asking user's own print, at 38 percent | 5 |
| [printer-printing-claude.json](printer-printing-claude.json) | The same, sent through Claude (`via`) | Claude |
| [printer-busy-at-the-printer.json](printer-busy-at-the-printer.json) | The `200` answer to `GET /api/printer`: a print started at the printer's own screen | 5 |
| [printer-waiting-for-person.json](printer-waiting-for-person.json) | The `200` answer to `GET /api/printer`: the user's own print waiting at its start because the plate is not in place, with the printer's fault, a warning of the set `bed` that cannot be answered from the page for want of a picture, its figures not yet this print's | 5 |
| [printer-waiting-with-hint.json](printer-waiting-with-hint.json) | The `200` answer to `GET /api/printer`: the user's own print waiting on `0500-8086`, the printer's fault carrying PenguinSlicer's own `hint` beside the printer's sentence, and a warning of the set `camera` that may be answered from the page | 5 |
| [printer-printing-anothers.json](printer-printing-anothers.json) | The `200` answer to `GET /api/printer`: another user's print, as every user of the group sees it | 5 |
| [printer-gone-quiet.json](printer-gone-quiet.json) | The `200` answer to `GET /api/printer`: offline, with the user's followed print gone quiet | 5 |
| [printer-offline-at-least.json](printer-offline-at-least.json) | The `200` answer to `GET /api/printer`: offline since before a restart of the front server | 5 |
| [printer-free-after-stop.json](printer-free-after-stop.json) | The `200` answer to `GET /api/printer`: free, after another user's print was stopped at the printer's screen | 5 |
| [printer-not-followed.json](printer-not-followed.json) | The `200` answer to `GET /api/printer`: offline, after the user stopped following a print | 5 |
| [printer-rate-limited.json](printer-rate-limited.json) | The `429` answer to `GET /api/printer` and `GET /api/printer/mine` past their 120 a minute, and to a `POST /api/printer/deliveries` that repeats a live send, counted with them, sent with `Retry-After: 12` | 5 |
| [printer-state-bucket-unreachable.json](printer-state-bucket-unreachable.json) | The `503` answer to `GET /api/printer`, `GET /api/printer/mine`, `POST /api/printer/pairing`, `DELETE /api/printer/pairing`, `POST /api/printer/deliveries`, `GET /api/printer/deliveries/<delivery>`, `GET …/events`, `POST …/cancel`, `POST …/stop-following`, `POST /api/printer/print-stop`, `POST /api/printer/warning-answer` and `POST /api/printer/connection-change` when the relay's call raises `StoreUnavailable`; the front server's own report, its detail naming the call | 5 |
| [printer-pairing-request.json](printer-pairing-request.json) | The body of `POST /api/printer/pairing` | 5 |
| [printer-paired.json](printer-paired.json) | The `201` answer to `POST /api/printer/pairing` | 5 |
| [printer-pairing-code-unknown.json](printer-pairing-code-unknown.json) | The `404` answer to `POST /api/printer/pairing`: a wrong code | 5 |
| [printer-already-paired.json](printer-already-paired.json) | The `409` answer to `POST /api/printer/pairing`: the group already has a printer | 5 |
| [printer-pairing-rate-limited.json](printer-pairing-rate-limited.json) | The `429` answer to `POST /api/printer/pairing`, sent with `Retry-After: 41` | 5 |
| [printer-pairing-bad-request.json](printer-pairing-bad-request.json) | The `400` answer to `POST /api/printer/pairing` whose body has no `code` that is a string; the front server's own report | 5 |
| [printer-unpaired.json](printer-unpaired.json) | The `200` answer to `DELETE /api/printer/pairing` | 5 |
| [printer-unpair-while-printing.json](printer-unpair-while-printing.json) | The `409` answer to `DELETE /api/printer/pairing` while a print is followed | 5 |
| [printer-change-rate-limited.json](printer-change-rate-limited.json) | The `429` answer to `POST /api/printer/deliveries` that is not a repeat, `DELETE /api/printer/pairing`, `POST …/cancel`, `POST …/stop-following`, `POST /api/printer/print-stop`, `POST /api/printer/warning-answer` and `POST /api/printer/connection-change` past their 10 a minute together, sent with `Retry-After: 20` | 5 |
| [printer-send-request.json](printer-send-request.json) | The body of `POST /api/printer/deliveries` | 5 |
| [printer-send-accepted.json](printer-send-accepted.json) | The `202` answer to `POST /api/printer/deliveries` | 5 |
| [printer-send-expired.json](printer-send-expired.json) | The `410` answer to `POST /api/printer/deliveries`: the sliced file has expired | 5 |
| [printer-send-bad-request.json](printer-send-bad-request.json) | The `400` answer to `POST /api/printer/deliveries` whose body has no `slice` that is a string; the front server's own report | 5 |
| [printer-send-slice-unknown.json](printer-send-slice-unknown.json) | The `404` answer to `POST /api/printer/deliveries`: no sliced file of that slice job for this user in the current group; the front server's own report | 5 |
| [printer-send-not-ready.json](printer-send-not-ready.json) | The `409` answer to `POST /api/printer/deliveries`: the slice has not finished, or its sliced file is not stored; the front server's own report | 5 |
| [printer-send-not-paired.json](printer-send-not-paired.json) | The `409` answer to `POST /api/printer/deliveries`: no printer paired | 5 |
| [printer-send-connector-never-reported.json](printer-send-connector-never-reported.json) | The `409` answer to `POST /api/printer/deliveries`: the connector has not synced since the front server started | 5 |
| [printer-send-connector-silent.json](printer-send-connector-silent.json) | The `409` answer to `POST /api/printer/deliveries`: the connector's last sync is seven minutes old | 5 |
| [printer-send-no-printer-status.json](printer-send-no-printer-status.json) | The `409` answer to `POST /api/printer/deliveries`: the connector has synced without the printer's status | 5 |
| [printer-send-printer-unreachable.json](printer-send-printer-unreachable.json) | The `409` answer to `POST /api/printer/deliveries`: the connector cannot reach the printer | 5 |
| [printer-send-state-unrecognised.json](printer-send-state-unrecognised.json) | The `409` answer to `POST /api/printer/deliveries`: the printer reports a state printer delivery does not know | 5 |
| [printer-send-refused-busy.json](printer-send-refused-busy.json) | The `409` answer to `POST /api/printer/deliveries`: the printer is busy | 5 |
| [printer-send-refused-paused.json](printer-send-refused-paused.json) | The `409` answer to `POST /api/printer/deliveries`: the printer has a paused print | 5 |
| [printer-send-job-in-flight.json](printer-send-job-in-flight.json) | The `409` answer to `POST /api/printer/deliveries`: another delivery job of the group has not ended | 5 |
| [printer-send-nozzle-mismatch.json](printer-send-nozzle-mismatch.json) | The `409` answer to `POST /api/printer/deliveries`: the printer's nozzle is not the one the plate was sliced for | 5 |
| [printer-send-connector-needs-restart.json](printer-send-connector-needs-restart.json) | The `409` answer to `POST /api/printer/deliveries`: the plate was sliced for another build plate than Textured PEI and the printer connector cannot name it to the printer | 5 |
| [printer-send-filament-source-gone.json](printer-send-filament-source-gone.json) | The `409` answer to `POST /api/printer/deliveries`: the chosen filament source is no longer reported | 5 |
| [printer-send-filament-source-empty.json](printer-send-filament-source-empty.json) | The `409` answer to `POST /api/printer/deliveries`: the chosen filament source holds no spool | 5 |
| [printer-send-filament-source-unnamable.json](printer-send-filament-source-unnamable.json) | The `409` answer to `POST /api/printer/deliveries`: the chosen filament source is one a start cannot name | 5 |
| [printer-delivery-preparing.json](printer-delivery-preparing.json) | The `200` answer to `GET /api/printer/deliveries/<delivery>`: preparing, the printer calibrating extrusion, its figures this print's at 0 percent and layer 0 of 74, as the H2S's first real print showed them | 5 |
| [printer-delivery-printing.json](printer-delivery-printing.json) | The `200` answer to `GET /api/printer/deliveries/<delivery>`: printing, its figures this print's and the printer's stages seen | 5 |
| [printer-delivery-waiting.json](printer-delivery-waiting.json) | The `200` answer to `GET /api/printer/deliveries/<delivery>`: the print waiting for a person, with the printer's fault, its figures not yet this print's | 5 |
| [printer-delivery-done.json](printer-delivery-done.json) | The `200` answer to `GET /api/printer/deliveries/<delivery>`: done, with `sliced_file_kept` | 5 |
| [printer-delivery-failed.json](printer-delivery-failed.json) | The `200` answer to `GET /api/printer/deliveries/<delivery>`: failed at layer 51 on the printer's fault, a code its table does not hold, with `sliced_file_kept` | 5 |
| [printer-delivery-filament-source-empty-at-start.json](printer-delivery-filament-source-empty-at-start.json) | The `200` answer to `GET /api/printer/deliveries/<delivery>`: failed at the start, the chosen slot holding no spool, nothing started | 5 |
| [printer-delivery-ended-while-waiting.json](printer-delivery-ended-while-waiting.json) | The `200` answer to `GET /api/printer/deliveries/<delivery>`: the print ended while it waited for a person, with no sign of a stop | 5 |
| [printer-delivery-stopped-at-printer.json](printer-delivery-stopped-at-printer.json) | The `200` answer to `GET /api/printer/deliveries/<delivery>`: the print stopped at the printer's screen, `cancelled` with `stopped_by` | 5 |
| [printer-delivery-stopped-by-user.json](printer-delivery-stopped-by-user.json) | The `200` answer to `GET /api/printer/deliveries/<delivery>`: the print stopped by another user of the group from PenguinSlicer, `cancelled` with `stopped_by` | 5 |
| [printer-delivery-stopped-through-claude.json](printer-delivery-stopped-through-claude.json) | The same, stopped through Claude (`via`) | Claude |
| [printer-delivery-upload-failed.json](printer-delivery-upload-failed.json) | The `200` answer to `GET /api/printer/deliveries/<delivery>`: failed at the upload, its sentence saying the printer's storage may be full | 5 |
| [printer-delivery-rate-limited.json](printer-delivery-rate-limited.json) | The `429` answer to `GET /api/printer/deliveries/<delivery>` past its 120 a minute, sent with `Retry-After: 45` | 5 |
| [printer-delivery-unknown.json](printer-delivery-unknown.json) | The `404` answer to `GET /api/printer/deliveries/<delivery>`, `GET …/events`, `POST …/cancel`, `POST …/stop-following` and `POST /api/printer/print-stop` naming a delivery job of another group, or one not known; the front server's own report | 5 |
| [printer-delivery-too-many-streams.json](printer-delivery-too-many-streams.json) | The `429` answer to `GET …/events` when the user already holds four progress streams, sent with no `Retry-After`; the front server's own report | 5 |
| [printer-delivery-events.txt](printer-delivery-events.txt) | `GET /api/printer/deliveries/<delivery>/events`: the `version` event, reports from the send to the end (some skipped), a comment line and the final `done` | 5 |
| [printer-cancel-cancelled.json](printer-cancel-cancelled.json) | The `200` answer to `POST …/cancel`: cancelled before the connector collected it | 5 |
| [printer-cancel-marked.json](printer-cancel-marked.json) | The `202` answer to `POST …/cancel`: marked while the connector uploads | 5 |
| [printer-cancel-start-being-sent.json](printer-cancel-start-being-sent.json) | The `409` answer to `POST …/cancel` once the relay has allowed the start, before the connector has said the start command went | 5 |
| [printer-cancel-too-late.json](printer-cancel-too-late.json) | The `409` answer to `POST …/cancel` after the start command | 5 |
| [printer-already-finished.json](printer-already-finished.json) | The `409` answer to `POST …/cancel` and `POST …/stop-following` for a delivery job that has ended (here `done`) | 5 |
| [printer-stop-following.json](printer-stop-following.json) | The `200` answer to `POST …/stop-following` | 5 |
| [printer-stop-following-refused.json](printer-stop-following-refused.json) | The `409` answer to `POST …/stop-following` while the printer still reports the print | 5 |
| [printer-stop-following-start-not-shown-yet.json](printer-stop-following-start-not-shown-yet.json) | The `409` answer to `POST …/stop-following` past the start, while the printer answers and has not shown the print | 5 |
| [printer-stop-following-not-started.json](printer-stop-following-not-started.json) | The `409` answer to `POST …/stop-following` and `POST /api/printer/print-stop` before the start was allowed, with its `action` `cancel` | 5 |
| [printer-mine.json](printer-mine.json) | The `200` answer to `GET /api/printer/mine`: a live delivery job printing, and the last one, done, whose sliced file is no longer kept | 5 |
| [printer-mine-nothing.json](printer-mine-nothing.json) | The `200` answer to `GET /api/printer/mine` for a user with no delivery job | 5 |
| [printer-print-stop-accepted.json](printer-print-stop-accepted.json) | The `202` answer to `POST /api/printer/print-stop`: the print stop asked, by the signed-in user, of another user's print | 5 |
| [printer-print-stop-bad-request.json](printer-print-stop-bad-request.json) | The `400` answer to `POST /api/printer/print-stop` whose body has no `print` that is a string; the front server's own report | 5 |
| [printer-print-stop-already-finished.json](printer-print-stop-already-finished.json) | The `409` answer to `POST /api/printer/print-stop` naming a delivery job that has ended | 5 |
| [printer-print-stop-nothing-printing.json](printer-print-stop-nothing-printing.json) | The `409` answer to `POST /api/printer/print-stop` naming a watch the relay does not hold: nothing is printing | 5 |
| [printer-print-stop-unavailable.json](printer-print-stop-unavailable.json) | The `409` answer to `POST /api/printer/print-stop` when the connector did not list the ability to stop a print | 5 |
| [printer-print-stop-lapsed.json](printer-print-stop-lapsed.json) | The `200` answer to `GET /api/printer`: a print stop that did not reach the printer within its minute, with its error report | 5 |
| [printer-print-stop-not-stopped.json](printer-print-stop-not-stopped.json) | The `200` answer to `GET /api/printer`: a print started at the printer, told to stop, still printing thirty seconds later | 5 |
| [printer-print-stop-refused.json](printer-print-stop-refused.json) | The `200` answer to `GET /api/printer`: a print waiting for a person, told to stop, whose printer answered the stop message with a refusal (`delivery.printer_refused_stop`) | 5 |
| [printer-warning-bed.json](printer-warning-bed.json) | The `200` answer to `GET /api/printer`: a print paused on a warning of the set `bed`, a picture offered (`current.pause_warning`) | 5 |
| [printer-warning-failing.json](printer-warning-failing.json) | The `200` answer to `GET /api/printer`: a print the printer paused because it seems to be failing, the set `failing`, with one answer (`current.pause_warning`) | 5 |
| [printer-warning-answer-accepted.json](printer-warning-answer-accepted.json) | The `202` answer to `POST /api/printer/warning-answer`: a warning of the set `camera` answered by the signed-in user | 5 |
| [printer-warning-answer-refused.json](printer-warning-answer-refused.json) | The `200` answer to `GET /api/printer`: the printer refused the answer (`delivery.printer_refused_answer`) | 5 |
| [printer-warning-answer-bad-request.json](printer-warning-answer-bad-request.json) | The `400` answer to `POST /api/printer/warning-answer` whose `answer` is neither of the two; the front server's own report | 5 |
| [printer-warning-gone.json](printer-warning-gone.json) | The `409` answer to `POST /api/printer/warning-answer` naming a pause the printer has left | 5 |
| [printer-unreachable-no-answer.json](printer-unreachable-no-answer.json) | The `200` answer to `GET /api/printer`: the design's worked example 1, the incident of Sun 2026-12-06 at 2:20 pm, `no_answer` after the printer rejected the access code | 5 |
| [printer-unreachable-access-code-rejected.json](printer-unreachable-access-code-rejected.json) | The `200` answer to `GET /api/printer`: the design's worked example 2, the printer back on its network and rejecting the access code | 5 |
| [printer-unreachable-not-known.json](printer-unreachable-not-known.json) | The `200` answer to `GET /api/printer` for a printer connector of before: `unreachable` with the case `not_known`, its time "at least" | 5 |
| [printer-offline-outage.json](printer-offline-outage.json) | The `200` answer to `GET /api/printer`: the case `connector_offline`, with the computer's system and who paired | 5 |
| [printer-followed.json](printer-followed.json) | The `200` answer to `GET /api/printer`: free, after the connector followed the printer to a new IP address, an access code entered by another user accepted earlier | 5 |
| [printer-connection-change-request.json](printer-connection-change-request.json) | The body of `POST /api/printer/connection-change` with a new access code; the file holds the text `[access code]` where the value goes | 5 |
| [printer-connection-change-again-request.json](printer-connection-change-again-request.json) | The same change sent again by its tab, with its `id` and `entered_age_s` | 5 |
| [printer-connection-change-accepted.json](printer-connection-change-accepted.json) | The `202` answer to `POST /api/printer/connection-change`: a new access code held while the printer connector is offline | 5 |
| [printer-connection-change-bad-request.json](printer-connection-change-bad-request.json) | The `400` answer to `POST /api/printer/connection-change` whose body has no `printer` that is a string; the front server's own report | 5 |
| [printer-connection-change-printer-unknown.json](printer-connection-change-printer-unknown.json) | The `404` answer to `POST /api/printer/connection-change` naming a printer that is not the group's paired printer (`delivery.printer_unknown`) | 5 |
| [printer-connection-change-unavailable.json](printer-connection-change-unavailable.json) | The `409` answer to `POST /api/printer/connection-change` when the printer connector did not list the abilities of the change (`delivery.connection_change_unavailable`) | 5 |
| [printer-connection-change-access-code-invalid.json](printer-connection-change-access-code-invalid.json) | The `422` answer to `POST /api/printer/connection-change` for an access code that cannot be one (`delivery.access_code_invalid`) | 5 |
| [printer-connection-change-address-invalid.json](printer-connection-change-address-invalid.json) | The `422` answer to `POST /api/printer/connection-change` for an address that is not an IP address or a host name (`delivery.address_invalid`) | 5 |
| [report-failure-printer-case.json](report-failure-printer-case.json) | The body of `POST /api/reports/failure` when the page first shows a case (`printer_case_shown`) | 5 |
| [printer-free-news-failed.json](printer-free-news-failed.json) | The `200` answer to `GET /api/printer`: free; Alex Chen's print failed at 3:12 pm, at layer 51 of 74, as another user of the group sees it ten minutes later: news, exact | 5 |
| [printer-free-news-finished-yours.json](printer-free-news-finished-yours.json) | The `200` answer to `GET /api/printer`: free; the user's own print finished ten minutes ago: news, exact | 5 |
| [printer-free-stopped-from-page.json](printer-free-stopped-from-page.json) | The `200` answer to `GET /api/printer`: free; Sam Rivera stopped Alex Chen's print from the page, its stop read from `fail_reason` after a restart of the front server | 5 |
| [printer-free-at-printer-news.json](printer-free-at-printer-news.json) | The `200` answer to `GET /api/printer`: free; a print someone started on the printer's screen failed, the relay having seen its end: news, exact | 5 |
| [printer-free-span.json](printer-free-span.json) | The `200` answer to `GET /api/printer`: free; a print started on the printer's screen failed while the printer connector was silent: a span, never news | 5 |
| [printer-free-bound.json](printer-free-bound.json) | The `200` answer to `GET /api/printer`: free; Alex Chen's print finished, learned after a restart of the front server in a silence: a bound, never news | 5 |
| [printer-free-printer-word.json](printer-free-printer-word.json) | The `200` answer to `GET /api/printer`: free; the printer's word alone, `FAILED` with a cancelling code and nothing known under this pairing | 5 |
| [printer-free-notice.json](printer-free-notice.json) | The `200` answer to `GET /api/printer`: free with a printer notice (`07FF-2000-0002-0004`), no last ending | 5 |
| [printer-free-not-followed.json](printer-free-not-followed.json) | The `200` answer to `GET /api/printer`: free; the last ending a delivery job whose following a user stopped | 5 |
| [report-failure-last-ending-badge.json](report-failure-last-ending-badge.json) | The body of `POST /api/reports/failure` when the page first draws an ending's badge (`last_ending_badge_shown`) | 5 |
| [report-failure-last-ending-seen.json](report-failure-last-ending-seen.json) | The body of `POST /api/reports/failure` when the user has seen an ending (`last_ending_seen`) | 5 |
| [report-failure-source-chosen.json](report-failure-source-chosen.json) | The body of `POST /api/reports/failure` when the user picks a filament source other than the preselected one (`source_chosen`): the AMS's unit 0, slot 2 preselected (as in `printer-free-for-plate.json`), its slot 1 picked | 5 |
| [configuration-new.json](configuration-new.json) | The answer to `GET /api/configuration?shape=new` for the differences of [configuration-differences.json](../configuration-differences.json) | stage 1 |
| [configuration-unusable.json](configuration-unusable.json) | The same read for unusable stored differences | stage 1 |
| [configuration-save-request.json](configuration-save-request.json) | The body of `PUT /api/configuration`, format 2 | stage 1 |
| [configuration-save-from-file-request.json](configuration-save-from-file-request.json) | The same with `from_file` | stage 1 |
| [configuration-saved.json](configuration-saved.json) | Its `200` answer | stage 1 |
| [configuration-save-repeated.json](configuration-save-repeated.json) | Its `200` answer to a repeat after another user's save | stage 1 |
| [configuration-invalid.json](configuration-invalid.json) | `front.configuration_invalid`, a failure of the service | stage 1 |
| [configuration-file-invalid-rule.json](configuration-file-invalid-rule.json) | `front.configuration_file_invalid` with `why` `"rule"` | stage 1 |
| [configuration-file-invalid-value.json](configuration-file-invalid-value.json) | `front.configuration_file_invalid` with `why` `"value"` | stage 1 |
| [configuration-file-preview-request.json](configuration-file-preview-request.json) | The body of `POST /api/configuration/file-preview` | stage 1 |
| [configuration-file-preview.json](configuration-file-preview.json) | Its answer | stage 1 |
| [configuration-history.json](configuration-history.json) | The answer to `GET /api/configuration/history` | stage 1 |
| [configuration-history-claude.json](configuration-history-claude.json) | The same with one entry, saved through Claude (`via`) | Claude |
| [configuration-history-entry.json](configuration-history-entry.json) | The answer to `GET /api/configuration/history/<entry>` | stage 1 |
| [configuration-save-unknown.json](configuration-save-unknown.json) | `front.configuration_save_unknown` | stage 1 |
| [profiles-check-request.json](profiles-check-request.json) | The body of `POST /api/profiles/check` | stage 1 |
| [slice-submit.json](slice-submit.json) | A submit with `config_filament_id` and `config_profile_id` | stage 1 |
| [printers.json](printers.json) | The answer to `GET /api/printers`: two printer connectors, three printers (an H2S free, a P1S of a believed model printing with the signed-commands warning, a P2S for slicing only), an addition adding, one ended `rejected`, one removal | stage 2 |
| [printers-for-plate.json](printers-for-plate.json) | The same with `?slice=`: one printer that takes the plate, one refused `delivery.plate_for_another_model` | stage 2 |
| [printers-needs-restart.json](printers-needs-restart.json) | The printer of the upgrade, its printer connector without `several_printers`: the case `connector_needs_restart` | stage 2 |
| [printer-connector-pair-request.json](printer-connector-pair-request.json) | The body of `POST /api/printer/connectors` | stage 2 |
| [printer-connector-paired.json](printer-connector-paired.json) | Its `201` answer | stage 2 |
| [printer-connector-rename-request.json](printer-connector-rename-request.json) | The body of `PATCH /api/printer/connectors/<id>` | stage 2 |
| [printer-connector-renamed.json](printer-connector-renamed.json) | Its `200` answer | stage 2 |
| [printer-removed.json](printer-removed.json) | A removal's answer when this call made the removal | stage 2 |
| [printer-remove-nothing.json](printer-remove-nothing.json) | A removal's answer when nothing changed | stage 2 |
| [printer-add-request.json](printer-add-request.json) | The body of `POST /api/printer/printers`, with made-up values | stage 2 |
| [printer-add-accepted.json](printer-add-accepted.json) | Its `202` answer | stage 2 |
| [printer-add-applied.json](printer-add-applied.json) | Its `202` answer to a repeat after the result `applied` | stage 2 |
| [printer-update-request.json](printer-update-request.json) | The body of `PATCH /api/printer/printers/<id>` | stage 2 |
| [printer-updated.json](printer-updated.json) | Its `200` answer | stage 2 |
| [printer-values.json](printer-values.json) | The answer to `GET /api/printer/printers/<id>/values`, made-up values | stage 2 |
| [printer-send-request-printer.json](printer-send-request-printer.json) | The body of `POST /api/printer/deliveries` naming `printer` | stage 2 |
| [printer-connector-name-taken.json](printer-connector-name-taken.json) | `delivery.connector_name_taken` | stage 2 |
| [printer-name-taken.json](printer-name-taken.json) | `delivery.printer_name_taken` | stage 2 |
| [printer-name-invalid.json](printer-name-invalid.json) | `delivery.name_invalid`, too long | stage 2 |
| [printer-serial-invalid.json](printer-serial-invalid.json) | `delivery.serial_invalid` | stage 2 |
| [printer-connector-unknown.json](printer-connector-unknown.json) | `delivery.connector_unknown` | stage 2 |
| [printer-connector-offline.json](printer-connector-offline.json) | `delivery.connector_offline` at an addition | stage 2 |
| [printer-nozzles-invalid.json](printer-nozzles-invalid.json) | `delivery.nozzles_invalid` | stage 2 |
| [printer-values-no-answer.json](printer-values-no-answer.json) | `delivery.values_no_answer` | stage 2 |
| [printer-values-needs-restart.json](printer-values-needs-restart.json) | `delivery.connector_needs_restart` at once for the three values, from a printer connector that cannot be asked | stage 2 |
| [printer-picture-asked.json](printer-picture-asked.json) | The answer to `POST /api/printer/printers/<id>/pictures` | camera pictures |
| [printer-picture-taking.json](printer-picture-taking.json) | The answer to `GET /api/printer/printers/<id>/pictures/<picture>` while the picture is being taken | camera pictures |
| [printer-picture.json](printer-picture.json) | Its answer with the picture, its data shortened | camera pictures |
| [printer-camera-none.json](printer-camera-none.json) | `delivery.camera_none` | camera pictures |
| [printer-camera-off.json](printer-camera-off.json) | `delivery.camera_off` | camera pictures |
| [printer-picture-unknown.json](printer-picture-unknown.json) | `delivery.picture_unknown` | camera pictures |
| [printer-picture-failed.json](printer-picture-failed.json) | `delivery.picture_failed` | camera pictures |
| [printer-picture-format.json](printer-picture-format.json) | `delivery.picture_format` | camera pictures |
| [printer-was-removed.json](printer-was-removed.json) | `delivery.printer_was_removed`, at a send | stage 2 |
| [printer-too-many-printers.json](printer-too-many-printers.json) | `delivery.too_many_printers` | stage 2 |
| [printer-too-many-connectors.json](printer-too-many-connectors.json) | `delivery.too_many_connectors` | stage 2 |
| [printer-send-printer-not-named.json](printer-send-printer-not-named.json) | `delivery.printer_not_named` | stage 2 |
| [printer-pairing-retired.json](printer-pairing-retired.json) | `POST /api/printer/pairing` from a front server of now: `front.no_such_request` | stage 2 |
| [printer-send-model-cannot-be-sent-to.json](printer-send-model-cannot-be-sent-to.json) | `delivery.model_cannot_be_sent_to`, for a P2S | stage 2 |
| [printer-send-plate-for-another-model.json](printer-send-plate-for-another-model.json) | `delivery.plate_for_another_model` | stage 2 |
| [printer-send-storage-card-missing.json](printer-send-storage-card-missing.json) | `delivery.storage_card_missing` | stage 2 |
| [printer-send-storage-card-problem.json](printer-send-storage-card-problem.json) | `delivery.storage_card_problem` | stage 2 |
| [printer-delivery-printer-removed.json](printer-delivery-printer-removed.json) | A delivery job ended `delivery.printer_removed` before the start | stage 2 |
| [printer-delivery-connector-needs-restart.json](printer-delivery-connector-needs-restart.json) | A delivery job ended `delivery.connector_needs_restart` | stage 2 |
| [printer-delivery-start-refused-unverified.json](printer-delivery-start-refused-unverified.json) | A delivery job ended `delivery.start_refused_unverified` | stage 2 |
| [printer-print-stop-after-removal.json](printer-print-stop-after-removal.json) | A printing delivery job ended by a removal, its print stop `lapsed` with `delivery.stop_after_removal` | stage 2 |
| [report-failure-printer-chosen.json](report-failure-printer-chosen.json) | The page's line `printer_chosen` | stage 2 |
| [report-failure-printer-case-printer.json](report-failure-printer-case-printer.json) | The page's line `printer_case_shown` naming `printer` | stage 2 |
| [report-failure-catalog-lost-shown.json](report-failure-catalog-lost-shown.json) | The page's line `catalog_lost_shown` | stage 2 |
| [report-failure-printer-type-none.json](report-failure-printer-type-none.json) | The page's line `printer_type_none` | stage 2 |
| [report-failure-camera-picture-not-shown.json](report-failure-camera-picture-not-shown.json) | The page's line `camera_picture_not_shown` | camera pictures |
| [printers-prusa.json](printers-prusa.json) | The answer to `GET /api/printers`: a Prusa, two printer connectors with `adds`, an addition that failed | Prusa printers |
| [printer-add-request-prusa.json](printer-add-request-prusa.json) | The body of `POST /api/printer/printers` for a Prusa, with made-up values | Prusa printers |
| [printer-values-prusa.json](printer-values-prusa.json) | The answer to `GET /api/printer/printers/<id>/values` for a Prusa, made-up values | Prusa printers |
| [printer-connection-change-request-prusa.json](printer-connection-change-request-prusa.json) | The body of `POST /api/printer/connection-change`: a new username and password | Prusa printers |
| [printer-add-connector-lacks-kind.json](printer-add-connector-lacks-kind.json) | `delivery.connector_lacks_kind` at an addition: a restart helps | Prusa printers |
| [printer-send-connector-lacks-kind.json](printer-send-connector-lacks-kind.json) | `delivery.connector_lacks_kind` at a send: the Mac's program is not out | Prusa printers |
| [printer-delivery-connector-lacks-kind.json](printer-delivery-connector-lacks-kind.json) | A delivery job ended `delivery.connector_lacks_kind` | Prusa printers |
| [printer-username-invalid.json](printer-username-invalid.json) | `delivery.username_invalid` | Prusa printers |
| [printer-password-invalid.json](printer-password-invalid.json) | `delivery.password_invalid` | Prusa printers |
| [printers-every-configuration.json](printers-every-configuration.json) | The answer to `GET /api/printers?configurations=all` | choosing a printer |
| [printer-mine-every-configuration.json](printer-mine-every-configuration.json) | The answer to `GET /api/printer/mine?configurations=all` | choosing a printer |
| [printer-connector-move-request.json](printer-connector-move-request.json) | The body of `PATCH /api/printer/connectors/<id>` that renames a printer connector and moves it | choosing a printer |
| [printer-connector-moved.json](printer-connector-moved.json) | Its answer | choosing a printer |
| [printer-delivery-printer-moved.json](printer-delivery-printer-moved.json) | A delivery job ended `delivery.printer_moved` | choosing a printer |

The printer objects written before a printer that cannot be connected to was built carry its
nine fields as the relay gives them for a printer connector that names no address and no
system: the printer's `id`, `paired` and `serial_end` (but `serial_end` `null` before the
connector's first sync), `outage` with the case `connector_offline` in the state `offline`,
and `null` for the rest. The files of that build show them filled, with the design's example
values: the printer whose serial number ends in 4F2A at 192.168.1.40, the computer at
192.168.1.23, the id `p7c21e0b94a5d3f86`.

The printer objects written before the last print's ending was built carry its two fields as
the relay gives them for a paired-printer record of before, which holds no last ending:
`last_ending` and `printer_notice` both `null`. A `last_print` they show is the user's own
delivery job, as before, and no longer the last ending. No file carries the state `failed`,
which a front server of now never sends.

The printer's files break no rule of the contract. They are moments of one group, 6238
(Popcorn Penguins), seen by Alex Chen, with Sam Rivera as the other user; each file is a
moment of its own, so two files may show prints that could not both be going at once. Their
error reports carry the sentences printer delivery writes from phase 5 for those codes, in
the words of the design of Thu 2026-12-03 ("the printer connector", "the computer the
printer connector runs on", and "PenguinSlicer" where a sentence names the service), which
printer delivery's code carries; and the front server's own sentences as it writes them, `front.sliced_file_expired`
with its phase 5 rule. A file that answers several requests (a limit counted for them
together, a refusal alike for each) names each in its row.

The error reports the front server passes on from the slice service have their examples
beside [the error report](../../error-report.md) and in [slice-http/](../slice-http/); the
configuration and the table of settings that `GET /api/configuration` and
`GET /api/settings-table` carry have theirs beside [the configuration](../../configuration.md)
and [the table of settings](../../settings-table.md).
