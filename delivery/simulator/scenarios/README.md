# Scenarios for the simulated printer

Each file scripts one run of the simulated printer (`../printer.py`). Every sequence here
but `first_print_at_the_h2s`, `ams_spools_set_at_the_h2s` and `warnings_ignored_at_the_h2s` (below)
is **invented**: only one real status document of the H2S was recorded when they were
written (its fields are in `connector/tests/fixtures/h2s_status.json`,
`running_as_reported_by_h2s`), and the rest follows the first hardware test's notes and what
the printer library reads. Since the H2S's first real print of Sat 2026-12-05, the ordinary
print (`whole_print.json`) follows the order that print showed (a moment of `PREPARE` with no
stage, then `RUNNING` through stages of the preparation with the percent and minutes frozen,
then the layers, then `FINISH` with no stage), and `left_over_finish.json` pairs `FINISH`
with no stage, `-1`; their numbers are still invented
([what the H2S sends](../../../docs/orchestration/printer/h2s-messages.md#the-first-real-print-read-on-sat-2026-12-05)).

Three scenarios are cut from the log, every message seen. The first is `first_print_at_the_h2s`, the first
real print at the H2S on Sat 2026-12-05, sent from PenguinSlicer (1,187 messages over 22
minutes, about 11 MB). Before the start, 17 messages of the print before it, `FINISH` with
stage -1. After the start: the printer's echo of the start and of its own instructions, a
moment of `PREPARE` with no stage, then `RUNNING` for about six and a half minutes through
the preparing stages (29, 13, 4, 8, 14, then 1 and 3), the percent at 0 and the minutes left
at 18 frozen until the last two, then the layers at stage 0, 74 of them over about fourteen
minutes, then `FINISH` with stage -1 for the last minute. The light control's answers are in it too, one
of them a refusal for a light this printer does not have. A test plays it to its end with
no real wait.

The second is `ams_spools_set_at_the_h2s`: an AMS attached to the H2S and its spools put in
and set by hand, cut from the hosted log of Sun 2026-12-06 (156
messages over about ten minutes, about 1.2 MB, all before any start, the printer at
`FINISH` from the print before it throughout). One AMS unit, id 0, its slots filling one
by one (`tray_exist_bits` from `2` to `f`), each spool read and set to PLA or PETG with its
colour, with no RFID tag (every `tag_uid` and `tray_uuid` zeros); the printer's echo of
its own instructions for each (`ams_filament_setting`, `ams_select_slot`,
`extrusion_cali_get` and `extrusion_cali_sel`, some `gcode_line`), one start of drying for
PETG (`ams_filament_drying`, the unit's `dry_setting` and `dry_time` following), the
external spool under `vir_slot`, and the light control's answers.

The third is `warnings_ignored_at_the_h2s`: a print of Fri 2026-12-18 that paused on three warnings,
each passed at the printer's own screen (51 messages, about 340 kB, only the seconds around each
change kept). On `0500-8072` a `resume` brought the same warning back a second later and `ignore`
passed it; `ignore` then passed `0500-806E` and `0500-8062`. `err` differs at every pause.
`warning_answered` is invented on the same codes, with each pause standing until it is answered from
outside. `bed_warning_answered` has the one pause on `0500-806E`, by a printer that reports its nozzle, for
the joined suite. `failing_print_answered` pauses on `0300-8003`, the printer's own detection of a failing
print: believed whole, since no such pause was seen.

Each description says what in it was **seen** (and where: on the printer's screen, or in the
hardware walk of Thu 2026-12-03) and what is **believed**, as the spec's table "What is not
yet seen from the H2S" believes it. A fault code is one of Orca's table for the H2S
(`hms_en_093.json` of Orca 2.4.2), quoted with its words, or says it is in no table. What a
stage or a code means is never the scenario's to say: the relay reads it from its own
tables, so a calibration from the log changes a scenario's data and the relay's tables, not
code. The believed ones: `left_over_figures` (a print started from the finished state, the
previous print's layer 59 of 59, 0 minutes and stage -1 in the answer to the start: values
seen, field names believed), `plate_not_in_place` (homing, then a pause with 0x05008061:
seen on the screen only), `cover_open` (0x03008042), `filament_runout`, `error_mid_print`
and `error_clears` (0x07008011), the pause and resume of `stopped_at_printer` (its end, as a
stop at the screen ends, was seen on Sat 2026-12-05), and `stop_obeyed` (a stop from
PenguinSlicer in Orca's form taken) and `stop_ignored`. Written by hand with the values of the
second print of Sat 2026-12-05, every step seen that day: `paused_while_preparing` (a pause on
0x05008086 while homing, a resume at the screen, a second pause on 0x0500808C, a stop at the
screen, `FAILED`, then 0x0300400C) and `stop_refused` (the answer `FAIL` to a stop; seen for
the plain form, believed for Orca's).
Four scenarios hold the last print's ending, each played into the relay by its suite. Written
by hand from the values the hosted log of Sat 2026-12-05 22:28 to Sun 2026-12-06 21:59 (Pacific)
recorded, because that log is in the log bucket, which their build could not reach; each is to
be cut from the log at its next reading (steps 1 to 4 below), the moments around the seen
values being invented: `stopped_then_idle` (a stop from PenguinSlicer, `FAILED` with
`print_error` 0x0300400C, `fail_reason` following as `"50348044"` and keeping it after
`print_error` clears, standing for hours beside a level-3 health report) and `idle_prompt`
(the level 2 report 07FF-2000-0002-0004 for 10 s while idle, as seen at 13:31 on Sun
2026-12-06). Invented: `failed_by_itself` (a print that fails by itself, never seen at the
real printer: `FAILED` with `print_error` 0 and 0x03004006 in `fail_reason` alone) and
`failed_before_pairing` (the first report already `FAILED`, with no code).
The nozzle and the filament sources are believed in every form, from Orca's source, since
the log held no printer message when they were written: `nozzle_plain_fields` (the two
plain fields, the flow in `flag3`, the AMS under `ams` and the external spool under
`vt_tray`), `nozzle_new_form` (`device.nozzle` and `device.extruder`, the external spool
under `vir_slot`), `nozzle_standard_0_6` (the new form with a standard nozzle),
`nozzle_not_reported` (neither form), `ams_whole` (two units sent whole), `ams_in_parts`
(the units, then `tray_now` alone, then `vt_tray` alone), `ams_slot_empty` (a slot emptied
between the upload and the start) and `ams_ht_unit` (an AMS HT unit, id 128). So are a
start drawing from the source it names (the key `start_from_slot`) and the file port's
answer to a removal (`remove_refused_while_printing`). Each such scenario lists what in it
is believed under `believed`, so a calibration from the log replaces its data.

Six scenarios stand for Bambu Lab models other than the H2S, written by hand and **believed
in every key** until a real printer of that model is cut from the log (its model answer, its
reports, its start and its storage card; the marks are in
[the design for other models](../../../docs/specs/2026-12-15-other-bambu-models-design-details.md#which-models-and-the-family-table)):
`p1_changes_only_print` (a P1S that reports only what changed, `msg` 1 after a whole report
marked `msg` 0, printing from its card with `file:///sdcard/<name>`, the file at the
root of its file port, which is the card, and naming no file once the print finished, seen Fri
2027-01-01 at a P1P), `p1_slot_emptied_before_start` (that P1S with an AMS slot emptied by a change
after the Send step read it, which the whole report before the start finds),
`p1_no_card` (that P1S with no card: `home_flag` reads 0 for the card and the file port
refuses every file), `a1_mini_ams_lite_print` (an A1 mini with an AMS Lite, a
start from its slot 2), `x1_idle_snow_ff` (an X1 Carbon that reports whole, idle with its
extruder's `snow` at 0xFF, starting from the file store's root) and `signed_only_refused`
(that X1 Carbon with `fun` bit 0x20000000 set, which answers a start with `result` failed
and `reason` "mqtt message verify failed" and prints nothing). The H2S's answer to the
model question (`model_answer` "Bambu Lab H2S") is the one key of these seen, once, in the
hosted log of Sun 2026-12-13 (`get_version`, module `ota`); a scenario that leaves the key
out answers nothing.

`ams_slot_empty` sends the emptied slot as `{"id": "1"}`, with no `msg` and no main state.
The printer connector merges a change into its picture of the report by `id`, so that slot
keeps the material it last had until the next whole report: whether a printer that sends
changes never removes an entry, or an emptied slot sends no `tray_type`, is believed either
way until a slot is run out at the H2S (the checklist's "a slot run out").

**The serial number.** A simulated printer's serial number is `0930SIM00000001` unless its
start names another: `python -m simulator --serial <serial>` (8 to 32 capital letters and
digits; one starting `093` reads as an H2S's, as the default does), or
`SimulatedPrinter(serial=...)` in a test. Two simulated printers, each on its own ports and
with its own serial number, can then be added to one printer connector. `{serial}` in a
scenario is filled with it. `python -m simulator` prints its serial number, its access code
and the IP address to type when adding it on the page, `127.0.0.1:<mqtt>,<ftps>`, the
address with the simulated printer's two ports, which the printer connector takes only from
a PenguinSlicer that is not hosted.

| Key | Meaning |
|---|---|
| `description` | What the scenario plays, and what in it is invented |
| `source` | `invented` or `from the log`, in every scenario's own file (never taken from its `base`): a fault made up on top of a sequence from the log is invented |
| `base` | Another scenario this one changes; only the keys given here differ |
| `idle` | The status document before any print |
| `upload` | How the FTPS server answers a `STOR`: `{}` stores it and answers 226; `reply` another final line (the 426 case); `short_by` keeps that many bytes fewer; `cut_bytes` drops the connection after that many bytes and answers 426; `refuse` answers 550; `close_unanswered` says nothing to the client's TLS close until the connection has ended (believed of a P1P, Fri 2027-01-01) |
| `start` | `accept` (the default) starts the uploaded file; `ignore` does nothing |
| `stop` | How a stop is answered, in the printer library's plain form (`{"print": {"command": "stop"}}`) or Orca's (with `param` and `sequence_id`, at QoS 1, acknowledged): `obey` (the default), as the H2S was seen to on Sat 2026-12-05, refuses a stop with no `sequence_id` (the plain form) with `{"command": "stop", "is_from_mqtt": true, "reason": "ERROR COMMAND", "result": "FAIL"}`, and takes one with a `sequence_id`, echoing it with `result` `SUCCESS` and its `sequence_id`, then ends a print going or waiting with `stopped`; `refuse` answers every stop with that `FAIL` and the print plays on; `ignore` answers nothing and the print plays on. A stop with no print going or waiting ends nothing. Every stop is in the printer's `stops`, with its command, its QoS and whether it ended a print. An answer to a command is sent but is no part of the status a `pushall` is answered with |
| `warning` | How `ignore` and `resume` are answered while the print is paused on an error. `play` (the default): they are only recorded and the scenario plays on. `obey`: the pause stands until it is answered; `ignore` goes on with the print, `resume` goes on for a moment and pauses on the same warning with another `err`, but on `0300-8003` it goes on with the print. `refuse`: `FAIL`, "ERROR STATE". `silent`: no answer, and the pause stands. Every one is in the printer's `warnings_answered`. Believed of commands from the network |
| `remove` | How the file port answers a `DELE` of a file it holds: `obey` (the default) removes it with 250; `refuse_while_printing` answers 450 while a print is going or waiting and removes it after. A file it does not hold is answered `550 No such file.`, or, with `missing_unsaid`, `550 Delete operation failed.`, which does not say that it is not there. Every one is in the printer's `removals` |
| `start_from_slot` | `obey` (the default): a start's `use_ams` and `ams_mapping` load the source it names, `ams.tray_now` (and the extruder's `snow` in the new form) moved in a message of its own before the print's first document, the external spool (254) when `use_ams` is false; a number no start can name changes nothing. `ignore`: the loaded source stays. Only a printer whose status has `ams`, and never in a scenario from the log |
| `believed` | A list of texts, each a thing in the scenario believed and not yet seen from the H2S; every invented scenario that reports a nozzle or filament sources has it |
| `stopped` | Whole messages in the form of `messages_after_start`, played in place of what was left of the print once a stop is obeyed, the first at once after the echo. Left out, the ending a stop at the screen was seen to have on Sat 2026-12-05: `FAILED` with `print_error` 0, the stage -1 1.2 s later, then `print_error` 0x0300400C ("The task was canceled.") 3.4 s after that |
| `tls` | `1.2` (the default) caps both servers at TLS 1.2; `1.3` makes them speak only TLS 1.3; `fail` makes the handshake fail on both ports with the printer's alert (`tls_fail`) |
| `data_session` | `any` (the default) takes every data connection of the file port; `resumed` refuses one that does not resume the control connection's TLS session (believed of a printer; the printer connector in Rust is tested with it) |
| `listen` | `both` (the default); `status_only` or `files_only` keeps the other port bound and refusing every connection (`listen_status_only`, `listen_files_only`) |
| `file_login` | `accept` (the default); `refuse` makes the file port answer 530 to the access code the status port takes (`file_login_refused`) |
| `pushall` | `answer` (the default) answers a request for the whole status (`pushall`) with it; `ignore` says nothing, as a printer whose stream went quiet (a test can also switch it with `answer_pushall`) |
| `reports` | `whole` (the default) sends every status document as the whole status; `changes` sends the whole status only in answer to a request for it (`pushall`, which the printer connector makes at each connection), marked `"command": "push_status", "msg": 0`, and after that only the keys that changed, marked `"msg": 1`. Either way each message is `{"print": {...}}`; a test sends a message with other top-level keys, or bytes that are not JSON, with `publish_message`. A message marked `msg` 1 is merged into the status with lists of objects with ids merged by id, as a change names only the entries that changed (believed) |
| `card` | The storage card, in bits 8 and 9 of the idle's `home_flag` (Orca's `SdcardState`): `none` (0; with `start_address` `sdcard` the file port then refuses every file with 550), `normal` (1), `abnormal` (2), `readonly` (3); `absent` (the default) leaves `home_flag` as the idle has it. Believed |
| `fun`, `flag3` | Put into the status as given: `fun` a text of hexadecimal (bit 0x20000000 set: a printer that takes only signed commands, claim), `flag3` a number. Believed |
| `start_answer` | Left out (the default), the printer answers a start with nothing of its own, as before; `accept` echoes it with `result` and `reason` `SUCCESS` and its `sequence_id`, as the H2S did on Sat 2026-12-05, then plays the print; `verify_failed` answers `result` failed, `reason` "mqtt message verify failed" (claim) and starts nothing |
| `start_address` | The form of the start's `url` the printer takes: `store` (the default, `ftp:///<name>`, the file at the store's root; seen at the H2S) or `sdcard` (`file:///sdcard/<name>`, the same place by the name a P1 or an A1 gives its card; claim). A start in the other form starts nothing. A start with no `url` names its file by `file` |
| `folders` | The folders the file port holds, a list of paths from its root; none by default. A file for any other folder is refused with 553. Believed |
| `model_answer` | The `product_name` the printer gives in its answer to the model question (`{"info": {"command": "get_version"}}`), as module `ota`'s; left out or `null`, the question is not answered. Seen for the H2S only ("Bambu Lab H2S") |
| `print` | The status documents sent once the print starts, one per `step()`. Each is merged into the last, as the printer's own updates are. `{subtask}` is the uploaded name without `.gcode.3mf`, `{file}` the whole name, `{other}` the scenario's `other_subtask`, `{serial}` the printer's serial |
| `messages_before_start` | Whole messages, each `{"after_s": number, "message": {...}}`, sent as written before any start, one per `step()` |
| `messages_after_start` | In place of `print`: whole messages in the same form, the first sent at once in answer to the start, then one per `step()` |

## Scenarios of whole messages

A scenario cut from the log plays the printer's messages as it sent them, every top-level
key kept, rather than status documents merged by the simulated printer. `after_s` is the
seconds since the message before it in its list: for the first of `messages_before_start`,
since the simulated printer started; for the first of `messages_after_start`, since the start
command. A test plays them one per `step()`; `python -m simulator --as-recorded` plays each at
its own `after_s`, and without it one every `--step-seconds`. In every value (never in a key),
`{serial}`, `{subtask}`, `{file}` and `{other}` are filled; before a start, `{subtask}` and
`{file}` name the last file the printer received, or are empty. A literal brace in a value is
doubled in the file (`{{` for `{`). A message's `print` part is merged into the whole status
the printer answers a `pushall` with, so `idle` is still the status before the first message.

## Replacing an invented sequence with one from the log

1. Run a printer connector to which the printer is added and send a print (or start one on
   the printer's screen). Every message the printer sends reaches the front server's log
   folder whole, as a printer message, but those the connector left out as repeating the
   last one (at least one a minute of each kind still arrives; a scenario cut from the log
   plays the messages kept, at their own times). `make -C delivery printer-messages LOG=<folder>`
   says which connector, and from when to when.
2. Cut the stretch into a scenario:

   ```
   make -C delivery scenario-from-log LOG=<folder> CONNECTOR=<id> FROM=<time> TO=<time> \
       OUT=simulator/scenarios/<name>.json
   ```

   It splits the messages at the connector's `start_sent` report, writes `source: from the
   log`, and replaces by their place in the message the serial by `{serial}`, the print's
   name by `{subtask}` and `{file}` (another print's by `{other}`), unit and spool numbers,
   print and account ids, names someone gave, network masks, hardware and e-mail addresses,
   dates and values of unknown meaning by made-up ones, and every address by `192.0.2.1`
   ([its rules](../../README-details.md#supportable-from-the-server)). Left with the real
   print's name, the simulated printer would report a print of the real file, the
   connector would never see its own, and the delivery job would fail after five minutes
   saying the printer started a different file (found by trying it, batch
   printer-h2s-session-walk). It needs no access code: the connector replaced the code in
   every message before it reached the log, and the command says which messages carry the
   connector's flag or mark.
3. **Before the file is committed, an agent who did not cut it reads what the command
   printed and the scenario itself**, and confirms three things:
   - nothing identifies a person: no name, account or user id, e-mail address, cloud
     account or project id, nor anything someone typed, such as a print's or a file's name;
   - nothing says anything about the network: no address in any form (packed into a whole
     number included), mask, gateway, name server, Wi-Fi name, hardware (MAC) address, host
     name, or port particular to this network;
   - nothing identifies one of the owner's machines: no serial of the printer or of any other
     device, module or board, no other id of a device, no computer's name or system details,
     and no path from a computer's file system.

   The printer's model, its firmware versions and its ordinary status values are fine. The
   reader also takes the real serial, addresses and file names from the log folder and
   searches the scenario for each, writing none of them anywhere. The command lists every
   value it left but known harmless figures (the table `HARMLESS` at the top of
   `delivery/scripts/printer_messages.py`, a reason with each) and small whole numbers, so
   that list is what to read. Where the reader is unsure whether a value identifies, it is
   replaced: a table at the top of the script gains its key and the stretch is cut again,
   never edited by hand. The owner is not a step.
4. Run `make -C delivery test-sim`, which checks that every scenario loads; a scenario kept
   for a print the simulated printer should play to its end gets a test that plays it, with
   no real waits (`first_print_at_the_h2s` has one). Where the connector reads the real
   sequence differently from the invented one, a test of the simulated printer's suite
   written for the scenario pins it.
