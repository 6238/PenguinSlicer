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

Still **believed** after this print: every stage not in the list above, the pause stages, a
print that fails by itself, a stop from PenguinSlicer that works, an AMS, heating the chamber
(stage 49), and every other model
([the checklist of the session at the H2S](../../guides/session-at-the-h2s.md)). `PAUSE`, a
print stopped at the printer, the answer to a stop and a file's removal were seen in the
second print ([below](#the-second-print-read-on-sat-2026-12-05)).

## The second print, read on Sat 2026-12-05

The second print sent from PenguinSlicer to the H2S, sent at 12:54 Pacific on Sat 2026-12-05
with a part of the print before still on the plate, read from the same log (20:54 to 21:02
UTC). Every row is **seen**, that day, in that print. The simulated printer plays it as
`paused_while_preparing` (written by hand with these values; nothing was cut from the log),
and the relay's suite replays it (`relay/tests/test_relay_end_settle.py`).

| What | Seen |
|---|---|
| A pause while preparing | During homing (`stg_cur` 13) `gcode_state` went `PAUSE` with `print_error` 83918982 (`0500-8086`, "Toolhead Camera is dirty, which affects the AI function; please clean the lens surface."; the printer's screen said the same; in fact a part was on the plate), and `hms` gained `0500-0400-0002-0043` ("The Toolhead Camera is dirty or obstructed; please clean it and continue."). `stg_cur` stayed 13: the wait is read from `PAUSE`, as the relay does, never from a stage. The relay's reading: waiting for a person with `0500-8086`, as built |
| `fail_reason` | Follows `print_error` one message later (`"0"`, then `"83918982"` 1.3 s after), and keeps the last fault after `print_error` clears. Not read |
| A resume at the printer's screen | The printer echoed `{"command": "resume", "err_code": 0, "reason": "SUCCESS", "result": "SUCCESS", "sequence_id": "280"}`, then `RUNNING` with `stg_cur` 13 and `print_error` 0 |
| A second pause | 20 s later, `PAUSE` with `print_error` 83918988 (`0500-808C`, "Detected build plate offset. Please align the build plate with the heatbed, and then continue."), `stg_cur` 13 |
| A stop from PenguinSlicer, in the plain form | Sent `{"print": {"command": "stop"}}` at QoS 0 during the second pause; the H2S answered `{"command": "stop", "is_from_mqtt": true, "reason": "ERROR COMMAND", "result": "FAIL"}` (no `sequence_id`) and stayed `PAUSE`. The relay noticed only 40 s later (`print_stop_not_stopped`): nothing read the answer |
| A stop at the printer's screen, of a waiting print | The printer echoed `{"command": "stop", "err_code": 0, "reason": "SUCCESS", "result": "SUCCESS", "sequence_id": "285"}` (no `is_from_mqtt`), then `FAILED` with `print_error` 0 and `stg_cur` 13 0.4 s after, `stg_cur` -1 1.2 s after that, and `print_error` 50348044 (`0300-400C`, "The task was canceled.") 4.6 s after `FAILED`. The relay ended it at `FAILED` as `delivery.print_ended_while_waiting`, the fault the standing health report `0500-0200-0003-000A` |
| Commands the H2S took | Each carried a `sequence_id`: the resume and the stop at the screen (`"280"`, `"285"`), and the library's start (`project_file`, `"10000000"`, with `is_from_mqtt` true) |
| The file's removal after a print that ended | `250 Delete operation successful.` from the file port, 2 s after `FAILED`: the first real removal |
| Standing health reports | Before and through both prints: `0300-9600-0003-0001` ("The front door is open.") and `0500-0200-0003-000A`, whose sentence in the fault tables is empty. A health report standing at the end of a print is read as its fault when `print_error` is 0 |

What changed from it:

| Reading | Now | Mark |
|---|---|---|
| The stop message (`printer.STOP_FORM`) | Orca's form, with `param` and a `sequence_id`, at QoS 1; the plain form was refused | the refusal **seen**; that Orca's form stops the H2S **seen** on Sat 2026-12-05 while it printed (layer 71 of 74): the answer `result` "SUCCESS" with the stop's `sequence_id`, `param` "" and `is_from_mqtt` true, then FAILED a second later and `0300400C` eight seconds after that. A stop while it prepares and while it waits for a person is still **believed** |
| The printer's answer to a stop | Passed on by the connector in the sync's `print_stop_answers`; the relay ends the print stop at once on a refusal (`delivery.printer_refused_stop`) | **seen**: the `FAIL` answer's form |
| Which answer is to the connector's stop | It carries the stop's `sequence_id`, or none with `is_from_mqtt` true | both **seen** (the first on Sat 2026-12-05: the answer to a stop in Orca's form carried its `sequence_id` and `is_from_mqtt` true) |
| The cancelling code after the end | An end with no sign of a stop is held 15 s (`deliveries.END_SETTLE_SECONDS`) for it | **seen**: 4.6 s after `FAILED` |
| `faults.STOP_KEYS` | `0300400C` | **seen** at a stop at the screen; `0500400E` still **believed** |
| PenguinSlicer's hint beside `0500-8086` | "This can also mean that something is still on the plate." (`faults.HINTS`) | **seen** that day |
| A fault whose sentence is empty | The page shows the code with its own words that the printer gave no description | **seen**: `0500-0200-0003-000A` |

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
| The sign of a stop at the screen | `print_error` set to `0300400C` ("The task was canceled.") or `0500400E` ("Printing was cancelled."), the two codes Orca's table for the H2S words as a cancelling (`faults.STOP_KEYS`) | **seen** Sat 2026-12-05 for a waiting print: `0300400C`, 4.6 s after `FAILED` ([the second print](#the-second-print-read-on-sat-2026-12-05)); `0500400E` believed | a stop at the screen of a print that is going |
| The main state after it | `FAILED`, or `IDLE`: both are read as the end of the print | **seen** Sat 2026-12-05: `FAILED` | the same |

### T11.0: the answer to a command

| What | Believed | Read from | Cases still needed |
|---|---|---|---|
| The stop message | Orca's form, with `param` and `sequence_id`, at QoS 1 (`printer.STOP_FORM = "orca"`) | the plain form (`"library"`) **seen** refused on Sat 2026-12-05; Orca's form **seen** to stop a print that was printing, the same day | a print stop from PenguinSlicer while the printer prepares, and while it waits for a person |
| The printer's answer on the report topic | a message with `print.command` `"stop"`, `result` and `reason`, read by the relay from the sync's `print_stop_answers` | **seen** Sat 2026-12-05: `FAIL`, `ERROR COMMAND`, `is_from_mqtt` true, to the plain form; `SUCCESS` with `err_code` 0 and the stop's `sequence_id`, to a stop at the screen | the answer to a stop in Orca's form |

## The printer behaviours PR-8 to PR-11 rest on

Every one was **believed** when written, the log then holding no printer message, but for
the first half of 6, seen on the screen and the status of Thu 2026-12-03; what the second
print of Sat 2026-12-05 showed is marked beside each.

1. A printer message carries the fault code the screen shows, in `print.print_error`.
   (**Seen** Sat 2026-12-05: `0500-8086` and `0500-808C`, the screen's words the tables'.)
2. The printer's fault messages are those of Orca's tables at `v2.5.3` for the model the
   serial's first three characters name (`093` for the H2S).
3. A health report's level is `code >> 16`; levels 1 and 2 are serious.
4. A pause, or a stage of the waiting stages (`printer_reading.WAITING_STAGES`), is a print
   waiting for a person; a fault while running is not. (**Seen** Sat 2026-12-05: a pause
   with a fault and the stage unchanged, read as waiting.)
5. The stage numbers mean what the printer library's table says.
6. After a start the printer still reports the previous print's layer, layer count, percent
   and minutes until the new print's own arrive. Its first half was seen on Thu 2026-12-03
   (the status after a start still showed the previous print's layer and time), with no
   printer message kept; what tells this print's figures from the last is believed.
7. A layer count of 0 is not known, and a negative minutes left is not known.
8. `print.ams` may arrive in parts; the connector's merge keeps the list whole.
9. The merged `print` object fits in 49,152 bytes.
10. A stop at the printer's screen sets `0300400C` or `0500400E`. (**Seen** on Sat
    2026-12-05: `0300400C`, a few seconds after `FAILED`.)
11. A stopped print ends `FAILED` or goes `IDLE`. (**Seen** on Sat 2026-12-05: `FAILED`.)
12. The H2S stops a print on the printer library's plain stop message. (**Seen false** on
    Sat 2026-12-05: refused with `FAIL`; the connector now sends Orca's form, believed.)
13. The stop message names no print, so a print begun at the screen between the
    connector's last look and the message would be stopped.
14. An idle printer that still shows a cancelling code after a stop is free.
