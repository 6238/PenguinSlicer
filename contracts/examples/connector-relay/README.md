# Examples: the connector and the relay

Each file here is one example of a body fixed by
[the connector and the relay](../../connector-relay.md), complete, with values that break
none of its rules, taken from what the code sends. Printer delivery's fast suite holds the code
to each (`delivery/tests/test_connector_relay_contract.py`).

| File | What it is |
|---|---|
| [offer.json](offer.json) | The body of an offer of a pairing code, the connector id and the printer's name and model beside it |
| [sync-body.json](sync-body.json) | The body of a sync just after the start command went: the printer's snapshot, and the connector's word on the delivery job it holds (`job_progress`) |
| [sync-body-report.json](sync-body-report.json) | The body of a sync from a connector of this version, which lists `fault_codes` and `print_stop`: the snapshot without the fields the relay reads from the printer's report, the printer's report itself (`printer_report`, `printer_report_cut`), the print the connector watches (`watching`) and the print stops it sent (`print_stops_sent`); `sync-body.json` above is the body of the version before |
| [sync-body-stop-answered.json](sync-body-stop-answered.json) | The body of a sync just after the connector sent the printer its stop message, which the printer refused: the print stop named as sent, and the printer's answer to the stop message passed on as heard, with the `sequence_id` that message carried (`print_stop_answers`); read by the relay's print stop tests |
| [sync-answer-print-stop.json](sync-answer-print-stop.json) | The relay's answer to a sync that gives the connector a print stop (`print_stop`) |
| [sync-answer-job.json](sync-answer-job.json) | The relay's answer to a sync that hands the connector a delivery job, before the start gate's yes; the connector listed `printer_messages`, so the answer says whether to send them, and with its yes the filter of which to leave out as unchanged (`printer_messages_filter`) |
| [sync-answer-idle.json](sync-answer-idle.json) | The relay's answer to a sync with no delivery job to act on, to the same connector, with the relay's filter as built |
| [sync-answer-remove.json](sync-answer-remove.json) | The relay's answer to a sync with no delivery job, naming an ended print's file to remove from the printer (`remove`) |
| [job-print-from.json](job-print-from.json) | A delivery job handed to a connector that lists `filament_sources`, with its filament source (`print_from`) |
| [filament-source-places.json](filament-source-places.json) | The places a start can name, and the start command's `use_ams` and `ams_mapping` for each; read by a test in the relay's suite and one in the connector's |
| [ack.json](ack.json) | The body of the acknowledgement that the print started |
| [ack-printer-file.json](ack-printer-file.json) | The same, from a connector that lists `remove_files`, naming the file it wrote on the printer (`printer_file`) |
| [start-gate-answer.json](start-gate-answer.json) | The start gate's yes |
| [telemetry-request.json](telemetry-request.json) | The body of a telemetry request carrying one telemetry report, a failed attempt to connect to the printer |
| [telemetry-printer-messages.json](telemetry-printer-messages.json) | The body of a telemetry request holding both lists, `reports` and `printer_messages`: a message that is a JSON object, one that is not, and one in which the connector replaced its access code, passed on after 58 messages left out as unchanged (`unchanged_left_out`) |
| [telemetry-answer-printer-messages.json](telemetry-answer-printer-messages.json) | The telemetry answer to it, with the mark of the printer messages taken (`printer_messages_through`) |
| [telemetry-connection-checked.json](telemetry-connection-checked.json) | A telemetry report of the connection check (`connection_checked`): the login refused the access code at a `pair` on Windows |
| [sync-body-unreachable.json](sync-body-unreachable.json) | The body of a sync while the printer cannot be connected to (the incident of Sun 2026-12-06 at 2:20 pm): the snapshot `unreachable` with its `outage` (`no_answer`, after the printer rejected the access code), the printer's address and how it was found, the run (`boot`) and the computer's system (`os`) |
| [sync-body-followed.json](sync-body-followed.json) | The body of a sync after the connector followed the printer to a new IP address (`followed`), naming the result of a connection change (`connection_change`) |
| [sync-answer-connection-change.json](sync-answer-connection-change.json) | The relay's answer to a held sync, given at once for a connection change holding an access code; the file holds the text `[access code]` where the value goes, and a test makes one up at run time |
| [telemetry-outage-reports.json](telemetry-outage-reports.json) | A telemetry request holding one report of each event of a printer that cannot be connected to: `printer_probe`, `printer_certificate`, `connection_change`, `printer_follow_refused`, `printer_followed` |
| [connector-entry.json](connector-entry.json) | The keyword arguments of the call that `connector.py` makes into the connector's code, at a start on Windows whose fetch failed; read by the connector's entry tests (`delivery/connector/tests/test_connector_entry.py`) |

The ids, names and times are those of the printer's files in
[wizard-front/](../wizard-front/README.md) and [relay-caller/](../relay-caller/README.md): the
connector `d3f8a61c09b27e450`, its printer Shop H2S, and Alex Chen's delivery job `j5b20e7c4`
sent at 18:12:30 UTC on Sat 2026-11-28. The pairing code is the examples' own, and a SHA-256
here is the hash of no real file.
