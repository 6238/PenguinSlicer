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

## The idle report, read on Sat 2026-12-05

The first printer messages of the H2S reached the log of the running copy
(`/var/tmp/penguin-copy-2026-12-04/log`) on Sat 2026-12-05, from one connector paired with
the H2S, under one `boot`. Read from 11:47:50 to 12:24:20 Pacific, the stretch before the
first `gcode_state` other than `FINISH` (a print was started after it):

| What | Seen |
|---|---|
| The idle report | `print.command` `push_status`, the whole status every time: 1,882 of them in 36.5 minutes, 0.86 a second |
| Its size | 14,084 bytes as the printer sent it (`bytes`), 5,976 as compact JSON, each `printer_message` line of the log 6,951 bytes: 13 MB of log in that half hour |
| Its sameness | 1,507 (80 %) identical to the one before; the other 374 differed only in one or more of `print.nozzle_temper`, `print.device.extruder.info[].temp`, `print.info.temp`, `print.device.ctc.info.temp`, `print.device.bed.info.temp`, `print.bed_temper` and `print.device.bed_temp`, each a degree at a time; none differed in anything else |
| `print.wifi_signal` | `-60dBm` throughout |
| `print.gcode_state`, `print.stg_cur` | `FINISH` and `-1` in every report |
| Other messages in the stretch | nine: one `print.command` `project_file`, six `gcode_line` and two `system` messages |

So the relay's table `printer_reading.UNCHANGED_IGNORED` has the connector leave out a
message equal to the last one of its kind once those seven temperatures are set aside (each
row **seen**), and `print.wifi_signal` too (**believed**: a signal strength is believed to
jitter, though constant here), passing one of each kind on at least every 60 s
(`printer_reading.PASS_ON_EVERY_S`; [the connector and the relay](../../../contracts/connector-relay.md#the-filter-of-the-printers-messages)).
Replayed through the connector's filter, the stretch's 1,891 messages would have been 46
lines of the log (37 of them status reports, about one a minute); the whole log as it stood
at 12:28:49 Pacific, the stretch and the first four minutes of the print after it, 2,165
messages, would have been 210.

| What | Reading | Mark |
|---|---|---|
| `print.stg_cur` `-1` | no stage, with no `printer_report_unread` line (`printer_reading.NO_STAGE`); before, it was read as not known with that line, while `gcode_state` was `FINISH` | **seen** Sat 2026-12-05: every idle report, and also a few reports in `PREPARE` and `RUNNING` at the start of the print after it |

## The first real print, read on Sat 2026-12-05

The H2S's first real print from PenguinSlicer: sent at 12:24 Pacific, finished at 12:44:51
Pacific, a PETG plate of 74 layers from the external spool, with no AMS. Read from the same
log with `make -C delivery printer-messages`, values only. The sources behind each believed
row are in [the research of the same day](../../research/2026-12-05-bambu-printer-messages.md).

| What | Seen |
|---|---|
| The main state, `print.gcode_state` | `FINISH` (the previous print) → `PREPARE` for 1 s (the file's download) → `RUNNING` from then to the end, through six minutes of preparation and the layers alike → `FINISH` |
| The stage, `print.stg_cur` | `-1` in `PREPARE` and for the first 8 s of `RUNNING`; then 29, 13, 4, 8, 14, 1, 3 (the stages of the preparation, in that order); then 0 from about six and a half minutes after the start; `-1` again for one report in `RUNNING` just before `FINISH`, and in `FINISH` |
| Where the stages come from | The print file's own start instructions, which claim each stage (`M1002 gcode_claim_action`); `print.stg` lists them ahead (`[29, 13, 4, 8, 14, 1, 3]`). Which stages come and their order change with the profile, the filament and the print |
| `print.mc_percent`, `print.mc_remaining_time` | `0` and the previous print's `0` in `PREPARE`; `0` and `18` from the second report of `RUNNING`; unchanged until bed levelling (stage 1), then `27` and `13`; then the layers; `100` and `0` at `FINISH`. They are the slicer's time estimate from the file's `M73` lines, so 27 percent came at layer 0 |
| `print.layer_num`, `print.total_layer_num` | In `PREPARE` the previous print's layer (68) under the new count (74); `0` of `74` from `RUNNING` on; `74` of `74` at the end |
| A heating stage (2, 7) | None: the printer heats inside the stages of its preparation |
| The end of a finished print | `FINISH`, `stg_cur` `-1`, `mc_percent` `100`, layer 74 of 74, `print_error` `0` |
| The loaded spool | `print.device.extruder.info[0].snow` `0xFF00` (the external spool) beside `print.ams.tray_now` `"0"` with no AMS unit |
| A model id | None: no `printer_type` in any report |

What the relay made of it before this run, and what it does now:

| What | Before | Now | Mark |
|---|---|---|---|
| The print card's step | Printing from the start ("Printing: Homing"), Heating never lit | Preparing while the printer is in a stage of the class preparing or in no stage, Printing from the stage `printing` (`printer_reading.STAGES`, each row's class; [the delivery job's stage `preparing`](../../../contracts/wizard-front-server.md#a-delivery-jobs-progress-report)) | **seen** |
| Layer, time left and expected finish | "not known yet" for six minutes, until the percent left 0 | Given from the first stage of the preparation: 0 of 74, 18 minutes | **seen** |
| `stg_cur` `-1` | No stage | No stage in every main state; `255` too (**believed**: the P1 and A1 when idle) | **seen** |
| Stages 36 to 77 and 82 | Read as unknown, with a line | In the table, each of the class preparing | **believed** (Orca, Bambu Studio, ha-bambulab) |
| Stage 29 | "Cooling the chamber" | "Preparing the chamber" | **seen** |
| The loaded spool | The AMS's first slot, which is not there: no spool marked loaded | The external spool, by `snow` | **seen** |
| An AMS HT slot's presence | `ams_exist_bits` from bit 4 | `tray_exist_bits` from bit 16 | **believed** (Orca) |
| The printer's name, paired by its address | "Bambu Lab printer" | "Bambu Lab H2S", from the serial number's first three characters | **believed** (Orca's fault table for the H2S is under `093`) |

Still **believed**: every stage not in the list above, the pause stages and `PAUSE`, a stopped
print and a failed one, a print stopped at the printer, the stop command and the printer's
answer to it, a file's removal, an AMS, heating the chamber (stage 49), and every other model
([the checklist of the session at the H2S](../../guides/session-at-the-h2s.md)).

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
