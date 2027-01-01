# Examples: the relay and its caller

Each file here is one example of a shape fixed by
[the relay and its caller](../../relay-caller.md), complete, with values that break none of
its rules. The bodies the relay's calls hand back to the front server are the page's answers,
whose examples are the printer's files in [wizard-front/](../wizard-front/README.md).

| File | What it is |
|---|---|
| [connector-record.json](connector-record.json) | A printer connector record, paired, its token collected |
| [connector-record-moved.json](connector-record-moved.json) | The printer connector record left in the configuration a printer connector was moved from, `moved` |
| [printer-record.json](printer-record.json) | A printer record, `added`, with a history entry due (`history_due`) |
| [printer-record-ended.json](printer-record-ended.json) | A printer record `ended` by a removal, its other fields cleared |
| [printer-record-prusa.json](printer-record-prusa.json) | A Prusa's printer record, `added` (`kind`) |
| [log-line-printer-messages-day.json](log-line-printer-messages-day.json) | The relay's line `printer_messages_day` for one printer |
| [paired-printer-record.json](paired-printer-record.json) | A paired-printer record of before several printers, which the relay reads only to upgrade it: the token collected and the connector online |
| [paired-printer-print-stop.json](paired-printer-print-stop.json) | A paired-printer record holding a print stop, sent to the printer by the connector |
| [printer-record-warning-answer.json](printer-record-warning-answer.json) | A printer record holding a warning answer the printer took |
| [delivery-record.json](delivery-record.json) | A delivery job's record while its print goes on, the start allowed and sent |
| [delivery-record-printing.json](delivery-record-printing.json) | A delivery job's record while printing, with the stages seen and the marks of this print's figures (`printer_stages_seen`, `figures_first`, `figures_given`), its first figures the ones a previous print left |
| [delivery-record-stopped.json](delivery-record-stopped.json) | A delivery job's record of a print stopped at the printer's screen: `ended` `"cancelled"` with `stopped_by` `{"kind": "printer"}`, never a new value of `ended`, so that a relay of the previous deploy reads it |
| [delivery-record-ended.json](delivery-record-ended.json) | A delivery job's record after its print finished, with its final report and the marks of what was seen of the print |
| [delivery-record-print-from.json](delivery-record-print-from.json) | The same, sent from an AMS slot with what the plate needs (`print_from`, `needs`), its file on the printer named by the connector and since removed (`printer_file`, `file_removed_at`) |
| [log-line-delivery-ended.json](log-line-delivery-ended.json) | The `fields` the relay hands its caller's `log` for the line that ends a delivery job, and the line the front server writes from them |
| [log-line-telemetry.json](log-line-telemetry.json) | The same for one connector telemetry report, a failed attempt to connect to the printer |
| [log-line-printer-message.json](log-line-printer-message.json) | The same for one printer message, passed on after 58 left out as unchanged (`unchanged_left_out`), which the front server keeps in its log files and does not print |
| [paired-printer-record-outage.json](paired-printer-record-outage.json) | A paired-printer record during an outage: the printer's serial number, the computer's system and the time of the last connection (`printer_serial`, `connector_os`, `printer_lost_at`) |
| [log-line-connection-change.json](log-line-connection-change.json) | The relay's line for a connection change whose access code the printer rejected, naming the value and never holding it |
| [log-line-printer-case.json](log-line-printer-case.json) | The relay's line when the case changed from `access_code_rejected` to `no_answer` |
| [paired-printer-record-last-ending.json](paired-printer-record-last-ending.json) | A paired-printer record holding the last ending of a delivery job that failed (`last_ending`) |
| [log-line-printer-ending.json](log-line-printer-ending.json) | The relay's line for the printer's word alone: `FAILED` with `0300-400C` in `fail_reason`, `print_error` cleared, a level-3 health report standing |
| [log-line-printer-notice.json](log-line-printer-notice.json) | The relay's line when a printer notice comes |
| [log-line-send.json](log-line-send.json) | The relay's line for a send accepted: a Generic PETG plate sent to the AMS's first slot (place `slot` 0) while the relay preselected its second (`slot` 1), the one slot set to Generic PETG, so `changed` true |

The ids, names and times are those of the printer's files in
[wizard-front/](../wizard-front/README.md): the group 6238 (Popcorn Penguins), its printer
Shop H2S and Alex Chen's delivery jobs `j5b20e7c4` and `j19a3f6b0`. A SHA-256 here is the hash
of no real file. The paired-printer record's `token_key` is `0123456789abcdef`, sixteen
hexadecimal digits as the contract requires and plainly a placeholder: it names no real key,
and the record holds no secret (a `token_key` is a fingerprint of a key, never the key).
