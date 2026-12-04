# Examples of shapes not yet built

The examples of the shapes that the contracts fix under a heading "To be built: printer
delivery after the first prints" and that no component builds yet
([Shapes not yet built](../../README.md#shapes-not-yet-built)). No component's test reads
them as built. The pull request that builds a shape moves its example over the as-built one
of the same path under [examples/](../), deletes it here and deletes its row below. A row
naming two pull requests is a shape the first builds in part: the first moves a copy holding
only what it builds, as the contract that names the example says, and leaves the example
here; the second moves it as it stands and deletes it. The
pull requests are those of
[the plan for printer delivery after the first prints](../../../docs/plans/2026-12-04-printer-after-first-prints-plan.md#the-pull-requests).

`python3 contracts/scripts/check_to_be_built.py` holds this folder to the table: every file
here has its row, and every row its file.

| File | What it is | Built in |
|---|---|---|
| `connector-relay/sync-body-report.json` | A sync's body carrying the printer's report (`printer_report`) | PR-9 |
| `connector-relay/sync-answer-print-stop.json` | A sync's answer giving the connector a print stop (`print_stop`) | PR-11 |
| `connector-relay/sync-answer-remove.json` | A sync's answer naming printed files to remove (`remove`) | PR-12 |
| `connector-relay/job-print-from.json` | A job given to the connector with its filament source (`print_from`) | PR-14 |
| `connector-relay/telemetry-printer-messages.json` | A telemetry request holding both lists, `reports` and `printer_messages` | PR-3 |
| `connector-relay/telemetry-answer-printer-messages.json` | The telemetry answer acknowledging printer messages (`printer_messages_through`) | PR-3 |
| `connector-relay/telemetry-connection-checked.json` | A telemetry report of the connection check (`connection_checked`) | PR-5 |
| `connector-relay/connector-entry.json` | The keyword arguments of the call that `connector.py` makes into the connector's code | PR-4 |
| `connector-relay/ack-printer-file.json` | The acknowledgement that the upload is done, naming the file on the printer (`printer_file`) | PR-12 |
| `connector-relay/filament-source-places.json` | The places a start can name, and the number each becomes, read by a test on each side | PR-14 |
| `sliced-file.json` | The sliced file's summary with what the plate needs (`material`, `nozzle_diameter_mm`, `nozzle_flow`) | PR-13 |
| `wizard-front/slice-done.json` | The page's answer for a sliced plate, its summary carrying what the plate needs | PR-13 |
| `wizard-front/slice-summary.json` | The page's answer with the sliced file's details, its summary carrying what the plate needs | PR-13 |
| `wizard-front/slice-events.txt` | A slice job's progress stream, its last report's summary carrying what the plate needs | PR-13 |
| `relay-caller/delivery-record-print-from.json` | A delivery job's record with its filament source and what the plate needs | PR-14 |
| `relay-caller/delivery-record-stopped.json` | A delivery job's record of a print that was stopped (`ended: "cancelled"` with `stopped_by`) | PR-10 |
| `relay-caller/delivery-record-printing.json` | A delivery job's record while printing, with the stages seen and the marks of this print's figures | PR-9 |
| `relay-caller/paired-printer-print-stop.json` | A paired-printer record holding a print stop | PR-11 |
| `relay-caller/log-line-printer-message.json` | The log line of a printer message | PR-3 |
| `wizard-front/printer-free-with-sources.json` | The printer's status, free, with its nozzle and filament sources | PR-13, PR-14 |
| `wizard-front/printer-free-for-plate.json` | The printer's status asked with a sliced plate, carrying `for_plate` | PR-13, PR-14 |
| `wizard-front/printer-free-for-plate-nozzle-refused.json` | The same, the nozzle not the plate's, so Send is refused | PR-13, PR-14 |
| `wizard-front/printer-send-nozzle-mismatch.json` | A send refused: the printer's nozzle is not the plate's | PR-13 |
| `wizard-front/printer-send-filament-source-empty.json` | A send refused: the chosen filament source is empty | PR-14 |
| `wizard-front/printer-send-filament-source-gone.json` | A send refused: the chosen filament source is no longer there | PR-14 |
| `wizard-front/printer-send-filament-source-unnamable.json` | A send refused: the chosen filament source is one a start cannot name | PR-14 |
| `wizard-front/printer-delivery-filament-source-empty-at-start.json` | A delivery job that failed: the filament source was empty when the print started | PR-14 |
| `wizard-front/printer-delivery-upload-failed.json` | A delivery job that failed at the upload, saying the printer's storage may be full | PR-10 |
| `wizard-front/printer-printing-anothers.json` | The printer's status while it prints another user's print, as every user of the group sees it | PR-9, PR-10 |
| `wizard-front/printer-busy-at-the-printer.json` | The printer's status while it prints something not sent from PenguinSlicer | PR-9 |
| `wizard-front/printer-waiting-for-person.json` | The printer's status while a print waits for a person, with the printer's fault | PR-9 |
| `wizard-front/printer-delivery-printing.json` | A delivery job printing, its figures this print's | PR-9 |
| `wizard-front/printer-delivery-waiting.json` | A delivery job whose print waits for a person | PR-9 |
| `wizard-front/printer-delivery-stopped-by-user.json` | A delivery job whose print a user stopped | PR-11 |
| `wizard-front/printer-delivery-stopped-at-printer.json` | A delivery job whose print was stopped at the printer's screen | PR-10 |
| `wizard-front/printer-delivery-failed.json` | A delivery job whose print failed, with the printer's fault | PR-10 |
| `wizard-front/printer-delivery-ended-while-waiting.json` | A delivery job whose print ended while it waited for a person | PR-10 |
| `wizard-front/printer-print-stop-accepted.json` | A print stop accepted | PR-11 |
| `wizard-front/printer-print-stop-nothing-printing.json` | A print stop refused: nothing is printing | PR-11 |
| `wizard-front/printer-print-stop-already-finished.json` | A print stop refused: the print has already finished | PR-11 |
| `wizard-front/printer-print-stop-unavailable.json` | A print stop refused: the connector cannot stop a print | PR-11 |
| `wizard-front/printer-print-stop-lapsed.json` | The printer's status after a print stop that could not reach the printer | PR-11 |
| `wizard-front/printer-print-stop-not-stopped.json` | The printer's status after a print stop the printer did not obey | PR-11 |
| `wizard-front/printer-free-after-stop.json` | The printer's status, free, after a print was stopped | PR-10 |
| `wizard-front/printer-delivery-unknown.json` | A delivery job not known in the asker's group | PR-10 |
