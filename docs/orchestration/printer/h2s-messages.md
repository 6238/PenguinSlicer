# What the H2S sends

The record the tasks numbered `.0` of
[the plan for printer delivery after the first prints](../../plans/2026-12-04-printer-after-first-prints-plan.md)
write: for the fields each pull request reads, what the H2S really sends, read from the
printer messages kept in the log of the front server the owner's connector talks to
(`make -C delivery printer-messages LOG=<folder>`). Key paths and example values only: no
serial number, no file name, no address, no access code.

Each reading the relay makes of the printer's report is a table in
`delivery/relay/penguin_delivery_relay/printer_reading.py` (and the stop codes in
`faults.STOP_KEYS`, the stop message's form in the connector's `printer.STOP_FORM`), so a
reading of the log corrects data, not code. A row below marked **believed** is built from
[the design's table "What is not yet seen from the H2S"](../../specs/2026-12-03-printer-after-first-prints-design.md#what-is-not-yet-seen-from-the-h2s)
and Orca's source; a row marked **seen** names where in the log it was seen.

## PR-8 to PR-11, read on Sat 2026-12-05

**The log held no printer message.** The log folder of the running copy,
`/var/tmp/penguin-copy-2026-12-04/log`, held 423 files from Fri 2026-12-04 11:34 to Sat
2026-12-05 01:01 Pacific, with the front server's own lines (`load`, `sweep`, the start)
and not one `printer_message` line: `make -C delivery printer-messages` answered "no
printer messages". No connector had been paired and run against that copy with the H2S.
So none of the cases T9.0, T10.0 and T11.0 name could be read, and every reading below is
built as believed, marked so in the relay's tables, the simulated printer's scenarios and
printer delivery's details. The batch was built without stopping for the cases, by the
owner's word that this batch be built without questions; the cases are still to be made at
the printer, and the first reading of the log corrects the tables.

### T9.0: the main state, the stage, the fault and the figures

| What | Believed | Read from | Cases still needed in the log |
|---|---|---|---|
| The main state, `print.gcode_state` | `IDLE`, `PREPARE`, `RUNNING`, `PAUSE`, `FINISH`, `FAILED`; any other value is unrecognised | the printer library and Orca's source | every case below |
| The stage, `print.stg_cur` | the printer library's stage table (`printer_reading.STAGES`); `255` (idle) is no step of a print | the printer library | an ordinary print started after a finished one |
| The field that carries a fault at a pause | `print.print_error`, an unsigned 32-bit integer whose eight hexadecimal digits are Orca's key (`0500-8061` on the screen is `0x05008061`) | Orca's source; `0500-8061` was seen on the screen on Thu 2026-12-03, never in a message | a print that waited because the plate was not in place |
| `print.mc_print_error_code` | not read | Orca's source does not use it for the H2S's words | the same |
| Health reports, `print.hms` | a list of `{attr, code}`; levels 1 and 2 are serious; whether any stands while idle, and its level, is not known | Orca's source | an idle printer after a print |
| The figures | `mc_percent`, `layer_num`, `total_layer_num`, `mc_remaining_time`; after a start they still hold the previous print's until the print's own arrive (the rule of "Only this print's figures") | the status after a start of Thu 2026-12-03 still showed the previous print's layer and time (the design's "Seen from the H2S"; no printer message of it was kept) | a print started after a finished one, and after one stopped partway |
| `print.ams` | arrives whole or in parts; the connector merges object by object and replaces a list whole | Orca's source | any print with the AMS |
| The size of the merged `print` object | under 49,152 bytes of compact JSON | nothing | any print |

### T10.0: a stop at the printer's screen

| What | Believed | Read from | Cases still needed |
|---|---|---|---|
| The sign of a stop at the screen | `print_error` set to `0300400C` ("The task was canceled.") or `0500400E` ("Printing was cancelled."), the two codes Orca's table for the H2S words as a cancelling (`faults.STOP_KEYS`) | Orca's table; the stop of Thu 2026-12-03 was seen to end as a failure, with no message kept | a stop at the screen of a print that is going, and of one that is waiting |
| The main state after it | `FAILED`, or `IDLE`: both are read as the end of the print | Orca's source | the same |

### T11.0: the answer to a command

| What | Believed | Read from | Cases still needed |
|---|---|---|---|
| The stop message | `{"print": {"command": "stop"}}`, the printer library's own (`printer.STOP_FORM = "library"`); Orca's form, with `param` and `sequence_id` at QoS 1, is one constant away | the printer library and Orca's source | a print stop from PenguinSlicer, which cannot exist before PR-11 is deployed: the owner's walk settles it |
| The printer's answer on the report topic | a message with `print.command` `"stop"` and `result` and `reason`; not read by the relay | Orca's source | the same |

## The printer behaviours PR-8 to PR-11 rest on

Every one is **believed**, none having been seen in a printer message since the log held
none, but for the first half of 6, seen on the screen and the status of Thu 2026-12-03.

1. A printer message carries the fault code the screen shows, in `print.print_error`.
2. The printer's fault messages are those of Orca's tables at `v2.5.3` for the model the
   serial's first three characters name (`093` for the H2S).
3. A health report's level is `code >> 16`; levels 1 and 2 are serious.
4. A pause, or a stage of the waiting stages (`printer_reading.WAITING_STAGES`), is a print
   waiting for a person; a fault while running is not.
5. The stage numbers mean what the printer library's table says.
6. After a start the printer still reports the previous print's layer, layer count, percent
   and minutes until the new print's own arrive. Its first half was seen on Thu 2026-12-03
   (the status after a start still showed the previous print's layer and time), with no
   printer message kept; what tells this print's figures from the last is believed.
7. A layer count of 0 is not known, and a negative minutes left is not known.
8. `print.ams` may arrive in parts; the connector's merge keeps the list whole.
9. The merged `print` object fits in 49,152 bytes.
10. A stop at the printer's screen sets `0300400C` or `0500400E`.
11. A stopped print ends `FAILED` or goes `IDLE`.
12. The H2S stops a print on the printer library's plain stop message.
13. The stop message names no print, so a print begun at the screen between the
    connector's last look and the message would be stopped.
14. An idle printer that still shows a cancelling code after a stop is free.
