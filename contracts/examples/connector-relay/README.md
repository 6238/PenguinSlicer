# Examples: the connector and the relay

Each file here is one example of a body fixed by
[the connector and the relay](../../connector-relay.md), complete, with values that break
none of its rules, taken from what the code sends. Printer delivery's fast suite holds the code
to each (`delivery/tests/test_connector_relay_contract.py` and the tests each row names).

| File | What it is |
|---|---|
| [offer-pairing.json](offer-pairing.json) | The body of an offer of a pairing code, the connector id and the earlier pairing the connector holds (`pairing`) |
| [pair-answer.json](pair-answer.json) | The answer that gives the token, with `connector_name`, `kept` and `earlier_removed` |
| [refused-removed.json](refused-removed.json) | The `403` to a token of a removed pairing |
| [sync-body-printers.json](sync-body-printers.json) | The body of a sync for two printers: one printing a delivery job just after the start command went, its printer's report passed on, the print watched; the other out of reach, its `outage` (`no_answer`) and `followed`; with the result of an addition in `connection_changes` and an addition still being checked (`checking`) |
| [sync-answer-printers.json](sync-answer-printers.json) | A sync answer with `jobs`, `print_stops`, `warning_answers`, `remove`, an addition, `printers` with `printer_family` (the H2S's, a P1S's and a printer whose model is not known), `forget`, `assign`, `model_marks` and `values_asked`, and the relay's filter of the printer's messages |
| [sync-answer-connection-change.json](sync-answer-connection-change.json) | The answer to a held sync, given at once for a connection change holding an access code, in the single form `connection_change` that a connector of before several printers read; the values of an entry of `connection_changes` are the same. The file holds the text `[access code]` where the value goes, and a test makes one up at run time |
| [sync-answer-idle.json](sync-answer-idle.json) | The answer to a sync with no delivery job, in the single form of before several printers, holding the relay's filter of the printer's messages as built; read by the connector's tests of the filter (`delivery/connector/tests/test_connector_printer_messages.py`) |
| [sync-body.json](sync-body.json) | The body of a sync from a connector of before several printers, one printer's snapshot at the top level: the body the relay answers with the word that the connector must restart; sent by the front server's hosted measurement (`front/scripts/measure_hosted.py`) |
| [sync-body-stop-answered.json](sync-body-stop-answered.json) | A printer's snapshot just after the connector sent the printer its stop message, which the printer refused: the print stop named as sent, and the printer's answer to the stop message passed on as heard, with the `sequence_id` that message carried (`print_stop_answers`); read by the relay's print stop tests |
| [sync-body-warning-answered.json](sync-body-warning-answered.json) | A printer's snapshot just after the connector sent the printer a warning answer, which the printer refused: the warning answer named as sent, and the printer's reply passed on as heard (`warning_answer_replies`); read by the relay's warning answer tests |
| [sync-body-unreachable.json](sync-body-unreachable.json) | A printer's snapshot while the printer cannot be connected to (the incident of Sun 2026-12-06 at 2:20 pm), in the form of before several printers: `unreachable` with its `outage` (`no_answer`, after the printer rejected the access code), the printer's address and how it was found, the run (`boot`) and the computer's system (`os`); read by the relay's outage tests |
| [job-print-from.json](job-print-from.json) | A delivery job handed to a connector that lists `filament_sources`, with its filament source (`print_from`) |
| [filament-source-places.json](filament-source-places.json) | The places a start can name, and the start command's `use_ams` and `ams_mapping` for each; read by a test in the relay's suite and one in the connector's |
| [ack.json](ack.json) | The body of the acknowledgement that the print started |
| [ack-printer-file.json](ack-printer-file.json) | The same, from a connector that lists `remove_files`, naming the file it wrote on the printer (`printer_file`) |
| [ack-start-answer.json](ack-start-answer.json) | An acknowledgement carrying the printer's answer to the start (`start_answer`), a refused verification |
| [start-gate-answer.json](start-gate-answer.json) | The start gate's yes |
| [printer-values-answer.json](printer-values-answer.json) | The connector's answer for a printer's three values |
| [printer-values-missing.json](printer-values-missing.json) | The same for a printer the connector does not hold |
| [picture-taken.json](picture-taken.json) | The connector's answer with a camera picture, its data shortened |
| [picture-failed.json](picture-failed.json) | The same when there is no picture |
| [telemetry-request.json](telemetry-request.json) | The body of a telemetry request carrying one telemetry report, a failed attempt to connect to the printer |
| [telemetry-printers.json](telemetry-printers.json) | Telemetry whose printer event and printer messages name `printer` |
| [telemetry-printer-messages.json](telemetry-printer-messages.json) | The body of a telemetry request holding both lists, `reports` and `printer_messages`: a message that is a JSON object, one that is not, and one in which the connector replaced its access code, passed on after 58 messages left out as unchanged (`unchanged_left_out`) |
| [telemetry-answer-printer-messages.json](telemetry-answer-printer-messages.json) | The telemetry answer to it, with the mark of the printer messages taken (`printer_messages_through`) |
| [telemetry-connection-checked.json](telemetry-connection-checked.json) | A telemetry report of the connection check (`connection_checked`): the login refused the access code at a `pair` on Windows |
| [telemetry-outage-reports.json](telemetry-outage-reports.json) | A telemetry request holding one report of each event of a printer that cannot be connected to: `printer_probe`, `printer_certificate`, `connection_change`, `printer_follow_refused`, `printer_followed` |
| [sync-body-prusa.json](sync-body-prusa.json) | The body of a sync with a Prusa printing, PrusaLink's answers passed on, and the result of its addition with `serial_end` |
| [sync-answer-prusa.json](sync-answer-prusa.json) | A sync answer with a delivery job for a Prusa, a file to remove from it and the addition of another |
| [printer-values-answer-prusa.json](printer-values-answer-prusa.json) | The connector's answer for a Prusa's three values |
| [ack-start-refused-prusa.json](ack-start-refused-prusa.json) | An acknowledgement of a start PrusaLink refused, with its status and its words |
| [telemetry-prusa.json](telemetry-prusa.json) | Telemetry holding one of PrusaLink's answers |
| [connector-entry.json](connector-entry.json) | The keyword arguments of the call that `connector.py` makes into the connector's code, at a start on Windows whose fetch failed; read by the connector's entry tests (`delivery/connector/tests/test_connector_entry.py`) |
| [connector-current.json](connector-current.json) | The answer of `GET /connector/current`: the connector version served, each file by its download address |
| [connector-version.json](connector-version.json) | `version.json`, a connector version's own report, with what its programs can do, each file by its name in the connector bucket |

The ids, names and times are those of the printer's files in
[wizard-front/](../wizard-front/README.md) and [relay-caller/](../relay-caller/README.md): the
connector `d3f8a61c09b27e450`, its printer Shop H2S, and Alex Chen's delivery job `j5b20e7c4`
sent at 18:12:30 UTC on Sat 2026-11-28. The pairing code is the examples' own, and a SHA-256
here is the hash of no real file.
