# What the H2S (and the other Bambu Lab printers) send: research

Written Sat 2026-12-05 12:46 PT, during the H2S's first real print from PenguinSlicer, and
put into the repository the same day with the calibration run that followed it. Sources were
read, not copied. Orca and Bambu Studio are AGPL, so only short identifiers and table values
are quoted from them.

What the relay now reads, row by row, and which rows are seen, is kept in
[what the H2S sends](../orchestration/printer/h2s-messages.md); the tables themselves are in
[`printer_reading.py`](../../delivery/relay/penguin_delivery_relay/printer_reading.py). The
section [Where the sources contradicted the relay](#where-the-sources-contradicted-the-relay)
says what the calibration run changed. This document is a dated record: it is not kept
current.

**Marks.** Each claim carries one of these:

- **[seen]**: seen in the H2S's own messages in the log of the front server the owner's
  connector talks to (Sat 2026-12-05 11:47 to 12:43 PT, 2,876 reports; the print's end, to
  12:45 PT, was read afterwards), or in the print file PenguinSlicer sent for that print.
- **[H2 source]**: confirmed for the H2 series by source code or a source comment that names it.
- **[other models]**: known for other models only. The H2 series may differ.
- **[claim]**: an unverified claim, such as a forum post, an issue, or a comment in a client
  whose author saw it on a device.

**Sources and versions.**

- Orca `main` at cb660ec (Thu 2026-12-03 19:03 PT), read from a sparse checkout. Orca
  `v2.4.2` was read file by file.
- Bambu Studio `master` at 2273faba1d (Fri 2026-12-04 00:38 PT),
  `src/slic3r/GUI/DeviceManager.cpp`.
- ha-bambulab `main` at 9c3678856f (Fri 2026-12-04 14:57 PT): `pybambu/const.py`, `models.py`,
  `utils.py`, `bambu_client.py`, `commands.py`, and its issues 1506, 1512, 1520, 1648 and 1904.
- OpenBambuAPI `main` at cc383a2c96: `mqtt.md`, `ftp.md`.
- bambulabs_api 2.6.6, the version installed in `delivery/.venv`.
- Bambu's wiki answered HTTP 402 to automated fetches, so nothing in this brief comes from
  the wiki.

## Short answer

1. **The stage numbers come from the print file.** Each comes from a
   `M1002 gcode_claim_action : N` line in the start G-code of the machine profile, and
   `print.print_gcode_action` echoes the same N **[seen]**. The H2S profile in Orca 2.4.2
   claims 29, 13, 4, 8, 14, 1, 3 and 0, in that order. That is exactly the order seen.
   `print.stg` lists these planned stages ahead of time: `[29, 13, 4, 8, 14, 1, 3]` **[seen]**.
2. **Stage 29 is correct.** When the chamber target is below 40 °C, the profile sets the air
   duct to cooling mode and waits for the chamber (`M191 S0`) under claim 29. For a PETG print
   it is a step of a second or two. A friendlier label than "Cooling the chamber" would suit
   it.
3. **The stage table goes past 35.** Orca and Bambu Studio name stages 36 to 77, ha-bambulab
   also names 82, and some stages carry a model tag (63 for the H2S, H2D and H2D Pro). The H2S
   reports **-1 when idle**, as the X1 does. The P1 reports 255. `STAGES` has no -1 and nothing
   above 35.
4. **Stages 2 and 7 never come from the H2S profile.** Heating happens inside stages 13, 4, 8
   and 1. Read heating from the temperatures and their targets, never from a stage. Each H2
   temperature has two forms. The flat ones are `nozzle_temper`/`nozzle_target_temper` and
   `bed_temper`/`bed_target_temper`. The packed ones are `device.extruder.info[].temp`,
   `device.bed.info.temp` and `device.ctc.info.temp`, each holding the target in its high
   16 bits and the current temperature in its low 16 bits **[seen]**.
5. **`gcode_state` PREPARE is the file download, not the physical preparation.** It lasted
   1.3 s. Orca shows "Downloading… (`gcode_file_prepare_percent`%)" during PREPARE and SLICING.
   The whole physical preparation, about six minutes, happens in RUNNING with
   `stg_cur` ≠ 0.
6. **`mc_percent` and `mc_remaining_time` come from the file's `M73` lines,** which the slicer
   computes from estimated time, not layers. The H2S start G-code comments out its own `M73`
   lines, so the figures sit at `M73 P0 R18` through preparation. They jump to `P27 R13` at
   the first `M73` after preparation, which comes just before bed levelling. So 27% means
   "the preparation time is behind us" by the slicer's estimate.
7. **`printer_reading._loaded` gives the wrong answer on the H2S.** The H2S has no AMS, yet it
   sends `ams.tray_now` `"0"`. The relay prefers `tray_now`, so it reads that as AMS unit 0,
   slot 0. The extruder's `snow` is `0xFF00` (65280), which is the external spool. Orca parses
   the `device` subtree after the flat fields, so `snow` wins there [H2 source].
8. **The AMS HT presence bit is wrong in `UNIT_KINDS`.** Orca reads an AMS HT slot's presence
   from `tray_exist_bits` bit `16 + (unit − 128)`, in both v2.4.2 and main. It uses
   `ams_exist_bits` bit `4 + (unit − 128)` only to tell whether the unit itself is there.
9. **The H2S sends the whole report every time.** Each report has `msg` 0, is 6.7 kB, and
   arrives at a median gap of 1.16 s **[seen]**. Orca treats a report without `msg` as whole
   in LAN mode, `msg` 0 as whole and `msg` 1 as a delta that must be merged. The P1 sends
   deltas. A model-independent reader must merge every report.
10. **The spool is one set by hand.** `vir_slot[0]` has `id` `"255"`, with `tag_uid` and
    `tray_uuid` all zeros, `tray_info_idx` `"GFG60"` (Orca's id for Polymaker PolyLite PETG)
    and `tray_type` `"PETG"`. That is the usual pattern for a spool chosen at the printer,
    not read from an RFID tag.
11. **Commands do not need signing on this H2S as configured.** In
    `fun`, bit `0x20000000` is clear, and ha-bambulab reads that bit as
    "MQTT signature required". The stop, pause and resume messages are the same on every
    model in Bambu Studio (`print.command` `stop`/`pause`/`resume`, with `param` `""`).

## 1. The stages

**The table.** Orca main (`Slic3r::get_stage_string`, `DeviceManager.cpp:178`) and Bambu
Studio master (same function, line 134) agree on 0 to 35, which match `STAGES`, and go on
**[H2 source]**:

- **36 to 40:** measuring motion precision, enhancing motion precision, measuring motion
  accuracy, nozzle offset calibration, high-temperature auto bed levelling.
- **41 to 48:** auto checks of the quick-release lever (41), the door and upper cover (42) and
  the platform (44); laser calibration (43); confirming and calibrating the BirdsEye camera
  (45, 46); auto bed levelling phases 1 and 2 (47, 48).
- **49 to 58:** heating the chamber (49); cooling the heatbed, in Orca, or adjusting heatbed
  temperature, in Studio (50); printing calibration lines (51); auto check of the material
  (52); live-view camera calibration (53); waiting for the heatbed to reach its target (54);
  auto check of the material position (55); cutting-module offset calibration (56); measuring
  the surface (57); thermal preconditioning for the first layer (58).
- **59 to 62 and 64**, tagged O1C (H2C) in Studio: homing the blade holder, calibrating the
  camera offset, calibrating the blade-holder position, the hotend pick-and-place test, and
  preparing the hotend.
- **63**, tagged "O1S O1E/U1 O1D/U2.5": waiting for the chamber temperature to equalise. This
  one applies to the H2S.
- **65**, tagged N7 (P2S): calibrating the nozzle-clumping detection position.
- **66 to 77:** purifying the chamber air, measuring a rotary attachment, moving above the
  purge chute, cooling the nozzle, moving to the bed's centre, active arc fitting, hotend type
  detection, build-plate alignment detection, foreign-object detection on the bed's surface
  and underside, pre-extrusion, and preparing the AMS.

ha-bambulab's `CURRENT_STAGE_IDS` has the same names to 77, plus
`82: heatbed_stabilizing` ("H3C: confirmed on-device"). Its comments map `-1` to idle for the
X1 and `255` to idle for the P1 [claim; ha-bambulab `const.py`]. bambulabs_api 2.6.6
(`states_info.PrintStatus`) stops at 35, plus 255. That is where `STAGES` came from.

**What the H2S does.**

- **-1:** when idle, and for 8 s after RUNNING began **[seen]**.
- **Preparation:** 29, 13, 4, 8, 14, 1, 3, then 0 **[seen]**.
- **Where the numbers come from:** the H2S machine start G-code dated 2025/08/06, in the file
  PenguinSlicer sent, claims 29 (air duct and chamber wait when the chamber target is below
  40), 13 (homing), 4 (material switch), 8 (extrusion calibration, twice under conditions),
  14 (nozzle wipe), 49 (heating the chamber, only when its target is 40 or more), 1 (bed
  levelling), 3 (mechanical sweep), then 0 **[seen]**.
- **The relay's view:** what the relay sees as stages is what the slicer profile claims, so it
  varies with profile version and model.

**Fields beside `stg_cur`** **[seen]**:

- `stg`: the planned stage list. Orca reads it into `stage_list_info` and shows a stage name
  only when that list is non-empty (`MachineObject::get_curr_stage`).
- `stg_cd`: the seconds left in the stage. It stayed 0 here.
- `print_gcode_action`: equals `stg_cur`.
- `print_real_action`: a small number, 0 to 4, that changes within a stage.
- `mc_action`: equals `print_gcode_action + 256 × print_real_action`; for example 541 is
  29 + 2 × 256. This pattern was inferred from the H2S's values.
- `mc_print_stage` and `mc_stage`: 1 when idle or finished, 2 while running. They are coarse
  and not per step.
- `mc_print_sub_stage`: 0.
- No stage field sits under `print.device`.

**Which stages are preparation, and which wait for a person.** From the names in all three
tables [H2 source for the names]:

- **Waiting for a person:** 5 (M400 pause), 6, 16, 17, 20, 21, 23, 26, 27, 28, 30, 32, 33,
  34, 35. This matches `WAITING_STAGES`. No stage above 35 is named as a pause.
- **Preparation:** every other non-zero stage before the first layer.
- **Inside a print:** some stages (4, 22, 24 filament changes, 10 first-layer inspection)
  also occur during the print.

**Contradictions with `printer_reading.py`.**

- `STAGES` has no `-1`. On the H2S it reads as unread and is logged.
- `STAGES` has nothing above 35.
- `NOT_A_STEP` holds only 255. It should also hold -1.
- `HEATING_STAGES` names stages that the H2S profile never claims.

## 2. `gcode_state`

**Values.**

- Orca uses IDLE, PREPARE, SLICING, RUNNING, PAUSE, FINISH and FAILED
  (`MachineObject::is_in_printing_status`, `is_printing_finished`).
- ha-bambulab also lists `init`, `offline` and `unknown` [claim; `GCODE_STATE_OPTIONS`; `init`
  is not explained there].
- `MAIN_STATES` lacks INIT. If INIT appears, it is logged as unread.

**Normal print, seen on the H2S.**

- 11:47 PT: FINISH, the previous print, with `mc_percent` 100 and layers 68/68.
- 12:24:20 PT: PREPARE, with `gcode_file_prepare_percent` `"100"` and `prepare_per` 100.
- 12:24:21 PT: RUNNING.
- RUNNING held through preparation and printing.
- 12:44:50 PT: RUNNING with `stg_cur` back to -1, 74 of 74 layers, `mc_percent` 99 and
  `percent` 100, for a second.
- 12:44:51 PT: FINISH, `stg_cur` -1, `mc_percent` 100, layers 74/74, `mc_remaining_time` 0,
  `print_error` 0 **[seen]**; the relay ended the delivery job `done` three seconds later.

**Other sequences.**

- **During PREPARE**, Orca shows "Downloading…" with `gcode_file_prepare_percent`.
- **SLICING** is cloud slicing, a print sent from Bambu's apps; Orca then shows a queue
  position from `queue_number` [H2 source: the code is shared by all models].
- **Paused:** RUNNING → PAUSE → RUNNING. Orca offers pause only in RUNNING, resume only in
  PAUSE, and stop in PREPARE, SLICING, RUNNING and PAUSE [other models: no model branch].
- **Stopped:**
  - ha-bambulab says a user's cancel sends `print_error` 50348044 (`0x0300400C`), which is
    reset to 0 "a couple of seconds later" [claim; `models.py` ~line 1786; seen by its
    authors, models not named].
  - The state then goes to FAILED; ha-bambulab raises "canceled" instead of "failed" when the
    code came first [claim].
  - Orca treats FINISH and FAILED alike as "finished" and has no state for a stop.
- **Failed:** FAILED, with `print_error` holding the fault, `0xMMMMEEEE`, looked up as eight
  hex digits in `device_error` [H2 source: Orca HMS.cpp].
- **Started at the printer or from Bambu's apps:**
  - `print_type` is `"local"` for a print started from LAN or the touchscreen and `"cloud"`
    for one sent through Bambu Studio's cloud [claim; ha-bambulab issue 1520, on an H2C]. The
    H2S showed `"local"` for PenguinSlicer's print **[seen]**.
  - `subtask_name` is the cloud task title in one case and the 3MF's `Title` metadata in the
    other [claim; same issue].
  - On the H2S and H2D, a print from MakerWorld saves its file under a name that matches
    nothing in the report [claim; ha-bambulab issue 1520].

## 3. Progress figures

**`mc_percent` and `mc_remaining_time`.**

- They are the last `M73 P<percent> R<minutes>` the printer executed. The slicer writes these
  lines from its time estimate, which includes the start G-code's estimated time.
- The file PenguinSlicer sent:
  - holds `M73 P0 R18` (the file says "total estimated time: 18m 51s"), then the start
    G-code;
  - holds `M73 P27 R13` just before the bed-levelling claim;
  - then holds M73 lines all through the print;
  - comments out the start G-code's own `;M73 P99` lines **[seen]**.
- So on the H2S the figures are frozen during preparation and then jump. Both are slicer
  estimates, and the minutes are `R`.
- `M73.2 R1.0` resets the "left time magnitude", the printer's own correction of `R`.
- `percent` and `remain_time` duplicate them; `percent` changed about a second before
  `mc_percent` **[seen]**.

**`layer_num` and `total_layer_num`.**

- They come from `M73 L<n>` in the file, at each layer change. The total was 74 from PREPARE
  on, and `layer_num` was 0 until the first layer **[seen]**.
- Orca hides the layer count when `total_layer_num` is 0 or missing (`is_support_layer_num`).
- The `print.3D` object repeats them (`layer_num`, `total_layer_num`) **[seen]**.

**How Orca shows progress during preparation.**

- In PREPARE or SLICING: "Downloading…(n%)" or the cloud queue, with percent, time and layer
  shown as N/A.
- In RUNNING: the stage name from `stg_cur` (when `stg` is non-empty), the percent, the
  remaining time and "Layer: n/m" (`StatusPanel.cpp` ~3895–3960).
- So Orca shows "Homing toolhead … 0%" during preparation.

**For PenguinSlicer.**

- Show the stage name while `stg_cur` > 0 and the layer is 0.
- A progress through preparation can be told from `stg` (position of `stg_cur` in it).
- Do not present `mc_percent` during preparation as print progress.
- The rule in `this_prints` (a percent above 0 that differs from the first one read) fires at
  27% at bed levelling, before any layer. That fits "this print's figures", but not "printing
  has begun".

## 4. Heating

- **Stages 2 and 7.** They are in every table but are not claimed by the H2S profile
  **[seen]**. Whether X1 or P1 profiles claim them is not checked [other models: unknown].
- **The flat fields** `nozzle_temper`, `nozzle_target_temper`, `bed_temper`,
  `bed_target_temper` are present on the H2S as numbers **[seen]**.
  - Orca reads the flat nozzle fields only when the printer has exactly one extruder
    (`ExtderSystemParser::ParseV1_0`).
  - Orca also reads `chamber_temper` and `frame_temper` when present. The H2S sent no
    `chamber_temper` **[seen]**.
- **The packed fields under `print.device`:**
  - `extruder.info[i].temp`: (target << 16) | current; for example 9175058 is target 140,
    current 18 **[seen]**.
  - `bed.info.temp` and the copy `bed_temp`: the same packing, for example 4587541 is
    70/21 **[seen]**.
  - `ctc.info.temp`: the chamber. Seen as a plain current value (21 to 34), with no target
    set **[seen]**. ha-bambulab unpacks it the same way [claim].
  - ha-bambulab reads the packed form first and falls back to the flat fields [claim;
    `models.py` ~771–825].
- **Two nozzles** (H2D, H2D Pro, H2C, X2D): one `extruder.info[]` entry per extruder, `id` 0 is
  the right (main) and 1 the left [H2 source: Orca `DevDefs.h` `MAIN_EXTRUDER_ID` 0,
  `DevConfigUtil.cpp` left/right labels; ha-bambulab `NOZZLE_SIDES`]. The flat fields then
  describe only the active one, or nothing; Orca ignores them.
- **What the H2S did** **[seen]**:
  - The nozzle target went 140 → 175 → 255 → 250 → 270 → 255 → 215 → 175 → 140 → 255.
  - The bed target was 70 from stage 13 on.
  - `device.bed.state` was 1 while heating and 2 at target.
- **Heating, defined from the fields:** "heating" = a target above 0 with the current
  temperature below the target by more than a few degrees.

## 5. How a print's end is told apart

- **Finished:** FINISH, `mc_percent` 100, `layer_num` = `total_layer_num`, `print_error` 0,
  and `stg_cur` back to -1 on the H2S **[seen]**, from the previous print's report at
  11:47 PT and from this print's own end at 12:44:51 PT.
- **Stopped by a person, or by a command:**
  - `print_error` 50348044 (`0300400C`, "The task was canceled." in Orca's 093 table) appears,
    then clears; the state goes FAILED [claim; ha-bambulab].
  - Whether the H2S uses `0300400C` or `0500400E`, and whether a stop from the screen and one
    by command differ, is not known.
  - Orca's stop from an error dialog sends `err` and `job_id`; a plain stop names no job.
- **Failed:** FAILED with a non-zero `print_error`.
  - `mc_print_error_code` is a string (`"0"` here **[seen]**); Orca stores it but does not show
    it.
  - `fail_reason` is a string (`"0"` here); no client found reads it.
  - `err` `"0"`, `mc_err` 0, `ap_err` 0 and `err2` are present on the H2S **[seen]**; their
    meanings were not found.
- **`hms`, the health reports:**
  - An idle H2S carried `{attr 0x05000200, code 0x0003000A}`, which is level 3 ("common"),
    key `0500_0200_0003_000A`.
  - During the print a second one appeared: `0300_9600_0003_0001`.
  - Both are below `SERIOUS_LEVELS`.
  - ha-bambulab keeps a list of level-3 codes that are routine progress
    (`HMS_STATUS_CODES`).
  - H2S owners report HMS entries with an empty text that the screen never shows, and that
    stay until a reboot [claim; ha-bambulab issue 1648]. Orca hides entries whose `intro` is
    empty.
- **Afterwards:** the figures of the ended print stay on the printer until the next print's
  own arrive, as the relay already assumes.

## 6. Commands

**Stop, pause and resume.**

- The messages are `{"print": {"command": "stop"|"pause"|"resume", "param": "",
  "sequence_id": "<n>"}}`, identical in Bambu Studio master `command_task_abort`, `_pause` and
  `_resume`, with no model branch [H2 source].
- bambulabs_api and ha-bambulab send the same without `param`.
- The printer answers on the report topic with the command, `result` and `reason`.
- In OpenBambuAPI, `result` is case-insensitive ("success" or "SUCCESS").
- The H2S answered `project_file` and `gcode_line` with `result` `"SUCCESS"`, `reason`
  `"SUCCESS"`, echoing `sequence_id` **[seen]**.
- An `err_code` in an answer to a command sent by Studio opens an error dialog in Orca.

**Removing a file.**

- No MQTT command to delete a file was found in any source.
- Files are removed over FTPS: implicit TLS on port 990, user `bblp`, password = the access
  code, then DELE [other models: OpenBambuAPI `ftp.md`; bambulabs_api `ftp_client.delete_file`
  does the same].
- On the H2S, files can sit at the root, which is the USB stick when present, and under
  `cache/` [claim; ha-bambulab issue 1512, screenshots of an H2S over FTP].
- Bambu Studio's own file browser uses a different protocol on TCP 6000, through its closed
  network plugin. ha-bambulab uses TCP 6000 only to read media [claim].

**The print path.** The H2S reported `file` `"/data/Metadata/plate_1.gcode"` while printing
**[seen]**. ha-bambulab starts X1, P1 and A1 prints with `file:///sdcard/…` URLs and all
others, H2 and P2S included, with `ftp:///…` [claim; `LEGACY_SDCARD_PRINTERS`].

## 7. The nozzle and the filament sources

**The nozzle on the H2S** **[seen]**:

- The plain fields are `nozzle_diameter` `"0.6"` (a string) and `nozzle_type` `"HH01"`.
- The nested field is `device.nozzle.info[0]` = {`id` 0, `diameter` 0.6, `type` `"HH01"`,
  `stat`, `wear`, `color_m`, `fila_id` `""`, `tm`, and `sn`, which is omitted here}, with
  `device.nozzle.exist` 1 and `state` 4096.
- In Orca's code table (`DevNozzleSystem.cpp`), `HH01` is H = high flow, 01 = hardened steel.
- Another H2S reported `HS01`, standard flow [claim; ha-bambulab issue 1506].
- `extruder.info[0].hnow` 0 points at nozzle id 0.
- `extruder.state` 1 means one extruder; bits 4 to 7 (the current extruder) are 0.
- The relay's tables read this correctly.
- `flag3` is absent from the H2S report **[seen]**, so the flag3 rule never applies to it.

**The external spool.**

- The H2S sends `vir_slot` with one entry, `id` `"255"`; there is no `vt_tray` **[seen]**.
- The entry's fields are `tray_type`, `tray_info_idx`, `tray_color` `"161616FF"`, `cols`,
  `ctype` 2, `nozzle_temp_min`/`max` 220/270, `tray_diameter` `"1.75"`, `total_len`,
  `remain` 0, `tag_uid`, `tray_uuid`, and `xcam_info`.
- The H2D sends two entries, `255` (right or main) and `254` (left or deputy) [claim;
  ha-bambulab `models.py` example; ids from Orca `DevDefs.h` `VIRTUAL_TRAY_MAIN_ID` 255 and
  `VIRTUAL_TRAY_DEPUTY_ID` 254].
- The X1, P1 and A1 send one `vt_tray` object, with `id` `"254"` in the P1P example [claim;
  ha-bambulab].

**The AMS.**

- On the H2S with no AMS, `ams` is {`ams` [], all bit fields `"0"`, `tray_now` `"0"`,
  `tray_tar` `"0"`, `tray_pre` `"0"`, `version` 65, …} **[seen]**.
- `info` bits 0 to 3 give the unit type: 1 AMS, 2 AMS Lite, 3 AMS 2 Pro (N3F), 4 AMS HT (N3S),
  5 AMS Lite for the A2L. Bits 8 to 11 give the extruder the unit feeds [H2 source: Orca
  `DevDefs.h` `DevAmsType`].
- AMS HT units have ids 128 to 135.
- ha-bambulab adds 6 (AMS 3H) and 7 (AMS 3P) for the H3C and P3C [claim].
- **Presence:**
  - For type < 4, a unit's bit is `ams_exist_bits` bit `id`, and a slot's bit is
    `tray_exist_bits` bit `id×4 + slot`.
  - For the AMS HT, the unit's bit is `ams_exist_bits` bit `4 + id − 128`, and the slot's bit
    is `tray_exist_bits` bit `16 + id − 128`.
  - For type 5, the unit's bit is `ams_exist_bits` bit 12, and the slots are
    `tray_exist_bits` bits 24 to 27.
  - These are in Orca v2.4.2 and main, `DevFilaSystem.cpp` [H2 source].
- **What is loaded:**
  - The flat field is `ams.tray_now`: 255 nothing, 254 external, 128 to 135 an HT unit,
    otherwise unit `n>>2`, slot `n&3`.
  - The nested field is `device.extruder.info[].snow`: unit `<<8 |` slot.
  - Orca parses the nested one after the flat one, so the nested one wins [H2 source].
  - On the H2S, `snow` = 0xFF00 (external, unit 255), while `tray_now` = `"0"` **[seen]**.
  - The X1C sends `snow` 0xFF for "no tray" when idle [claim; ha-bambulab `extruder_slot`].

**Hand-set spool versus RFID.**

- `tag_uid` is the RFID chip's UID and `tray_uuid` the spool's unique id. Both are all zeros
  when no tag was read [claim; ha-bambulab examples; Orca defaults `tag_uid` to "0"].
- A spool read from a Bambu tag carries non-zero values. The H2S showed zeros **[seen]**.
- `tray_info_idx` is the filament preset id the printer was given: either by the tag, or by
  the person choosing a filament at the screen or in an app. `GFG60` is Polymaker PolyLite
  PETG in Orca's `bambu_filament_ids.json` and the BBL profile `PolyLite PETG @base`.
- So zeros together with an id mean "set by hand". `printer_reading._identified` already reads
  it that way.

## 8. Message traffic

- **Whole reports, by model.**
  - The X1 sends the whole object every time, and the P1 sends only changed values
    [other models: OpenBambuAPI `mqtt.md`, "push_status" sections].
  - Orca: `msg` 0 is a whole report, `msg` 1 a delta merged onto the last whole one
    (`diff2all`; if it cannot be merged, Orca sends a pushall); no `msg` at all is "full at
    LAN mode" (`DeviceManager.cpp:2997–3036`) [H2 source: shared code].
  - ha-bambulab treats `msg` 0 as a full refresh and merges everything else into its model
    [claim].
  - The H2S sent `msg` 0 every time: 6,685 to 6,765 bytes, gaps p10/median/p90 of
    1.06/1.16/1.29 s, and at most 1.7 s **[seen]**.
- **Fewer reports.**
  - No source documents a way to ask for fewer reports.
  - `pushing.start` and `pushing.stop` exist, and Orca sends them (`command_pushing`) with a
    minimum gap between requests [H2 source]. What `stop` does to the stream is not
    documented.
- **`pushall`.**
  - The request is `{"pushing": {"command": "pushall", "sequence_id", "version": 1,
    "push_target": 1}}` in Orca.
  - Orca sends it at most once every 3 s (`REQUEST_PUSH_MIN_TIME`) and on every connect.
  - OpenBambuAPI's rule of thumb is no more than once per 5 minutes on a P1P [other models].
  - bambulabs_api sends `pushall`, `get_version` and `get_history` in one message on connect,
    and again after 60 s without data when asked for a value.
- **Small messages between reports** **[seen]**:
  - 47 answers to `gcode_line`, each with `result` SUCCESS and a numeric `return_code`.
    Their `sequence_id` (for example 2553) is not one the connector uses. Who sends the
    commands is unknown.
  - One answer to `project_file`.
  - 9 answers to `system.ledctrl`.
  - No `info` (`get_version`) answer was in the log.
- **Signing, developer mode and LAN-only mode.**
  - Bambu's 2025 firmware for the X1, P1 and A1 requires signed commands, through Bambu
    Connect, unless the printer is in LAN-only mode with developer mode on [claim: Tom's
    Hardware and All3DP coverage; the wiki page `knowledge-sharing/enable-developer-mode` was
    unreachable].
  - ha-bambulab's thresholds for firmware that may require signing
    (`Features.MQTT_ENCRYPTION_FIRMWARE`): A1 ≥ 01.05.00.00, P1 ≥ 01.08.02.00,
    X1 ≥ 01.08.50.32, H2D and H2D Pro ≥ 01.01.00.00, and "true" for every other model,
    including the H2S [claim].
  - ha-bambulab reads the live state from `fun` bit `0x20000000` (`MQTT_SIGNATURE_REQUIRED`),
    with comment examples `…AFFF…` for developer mode off and `…8FFF…` for on. When `fun` is
    empty, it reads `flag3` bit `0x10`.
  - The H2S's `fun` ends `8FFF9CB3`, so the bit is clear **[seen]**. This matches the
    printer being in developer mode.
  - The relay could read this bit and tell the user "turn on developer mode" before a send
    fails.

## 9. How the printer names itself

- **Orca's model ids**, from `resources/printers/*.json` [H2 source]:

  | Model | Id | Model | Id |
  |---|---|---|---|
  | X1 Carbon | BL-P001 | A1 | N2S |
  | X1 | BL-P002 | A1 mini | N1 |
  | X1E | C13 | H2D | O1D |
  | P1P | C11 | H2D Pro | O1E |
  | P1S | C12 | H2S | O1S |
  | P2S | N7 | H2C | O1C, O1C2 |
  | X2D | N6 | A2L | N9 |

  Each file has a `display_name` of "Bambu Lab …".
- **Where the model id arrives.**
  - Orca takes it from `print.printer_type` when sent, or from discovery.
  - The H2S report had no `printer_type` field **[seen]**.
- **`get_version`.**
  - `info.module[]` entries carry `name`, `sw_ver`, `hw_ver`, `sn` and, on newer firmware,
    `product_name`.
  - ha-bambulab maps `product_name` "Bambu Lab H2S" → H2S, and likewise for A1, A1 mini, A2L,
    P1P, P1S, P2S, P3C, H2C, H3C, H2D, "H2D Pro" and X2D [claim; `utils.get_printer_type`].
  - Older firmware is told by `hw_ver` and `project_name`: AP02 → X1E; AP04 with C11 or
    C12 → P1P or P1S; N1 → A1 mini; AP05 with N2S → A1; AP05 without a project name → X1C.
  - On a newer P1S, `product_name` is on the `ota` module [claim].
- **The serial's first three characters** choose Orca's fault tables: 093 for the H2S (repo
  record), 094, 239, 22E, 20P, 26A and 31B.
  - The mapping from prefix to model is in no source read.
  - Community lists say 00M X1C, 00W X1, 03W X1E, 01S P1P, 01P P1S, 030 A1 mini, 039 A1,
    094 H2D [claim].
  - A page can show `product_name` when `get_version` answers, and fall back to a
    serial-prefix table marked as believed.

## What differs by model

Column groups: **X1** = X1, X1C, X1E. **P1** = P1P, P1S. **A1** = A1, A1 mini.
**H2** = H2D, H2D Pro, H2S, H2C. **Newer** = X2D, A2L, H3C, P3C.

| Behaviour | X1 | P1 | P2S | A1 | H2 | Newer |
|---|---|---|---|---|---|---|
| Model id (Orca) | BL-P001, BL-P002, C13 [src] | C11, C12 [src] | N7 [src] | N2S, N1 [src] | O1D, O1E, O1S, O1C/O1C2 [src] | N6, N9 [src]; H3C, P3C [claim] |
| Whole report or delta | whole [other models] | deltas, `msg` 1 [other models] | unknown | deltas [claim] | whole every ~1.2 s, `msg` 0 (H2S) [seen] | unknown |
| Idle `stg_cur` | -1 [claim] | 255 [claim] | unknown | 255 [claim] | -1 (H2S) [seen] | unknown |
| Stage table | one shared table [src] | same | same; 65 is P2S-only [src] | same | same; 59–62, 64 H2C, 63 H2S/H2D [src] | same; 82 H3C [claim] |
| Stage sequence | from the profile's start G-code [seen on the H2S; same mechanism assumed] | same | same | same | same | same |
| Temperatures | flat fields [src] | flat [src] | unknown | flat [src] | flat and packed `device.*` [seen] | packed [claim] |
| Nozzle | plain `nozzle_type` names or codes [src] | plain [src] | unknown | plain [src] | plain code and `device.nozzle.info` [seen] | nested [claim] |
| Two nozzles | no | no | no | no | H2D, H2D Pro, H2C: `extruder.info[0/1]` [src] | X2D [claim] |
| External spool | `vt_tray` [claim] | `vt_tray`, id 254 [claim] | unknown | `vt_tray` [claim] | `vir_slot[]`: 255 only (H2S) [seen]; 255 and 254 (H2D) [claim] | `vir_slot`; 247–253 for rack slots (H3C) [claim] |
| Loaded source | `ams.tray_now` [src] | `tray_now` | unknown | `tray_now` | `device.extruder.info[].snow`; `tray_now` misleading [seen, src] | `snow` [claim] |
| AMS kinds | AMS, AMS 2 Pro, AMS HT [claim] | same [claim] | same [claim] | AMS Lite; others now [claim] | AMS 2 Pro, AMS HT; AMS feeds an extruder (bits 8–11) [src] | AMS Lite mixed (A2L, type 5); AMS 3H/3P [src, claim] |
| Print URL and storage | `file:///sdcard/…`; internal, SD, `cache/` [claim] | SD card required (`ftp_folder` `sdcard/`) [src] | `ftp:///…`; no SD needed [src, claim] | SD required, `sdcard/` [src] | `ftp:///…`; internal or USB stick, `cache/` [claim] | A2L `sdcard/` [src] |
| Remove a file | FTPS DELE [other models] | same | same, assumed | same | same, assumed (not yet seen) | same, assumed |
| Signing threshold | ≥ 01.08.50.32 [claim] | ≥ 01.08.02.00 [claim] | always [claim] | ≥ 01.05.00.00 [claim] | H2D ≥ 01.01.00.00; others always [claim]; H2S in developer mode [seen] | always [claim] |
| Stop, pause, resume | same messages for every model [src] | same | same | same | same | same |
| Naming | `hw_ver` AP05 or AP02 [claim] | AP04 with C11/C12; newer: `ota.product_name` [claim] | `product_name` [claim] | N1, N2S [claim] | `product_name` "Bambu Lab H2S" [claim] | `product_name` [claim] |

**What a model-independent reading needs.**

*One table for every model:*

- the stage names (one numbering);
- the `gcode_state` values;
- the `print_error` key format;
- the `hms` key format and level;
- the stop, pause and resume messages;
- the meaning of `tag_uid` and `tray_uuid` zeros;
- the AMS unit kinds and their presence bits, since `info` names the kind;
- the 16-bit packing of temperatures;
- the merge of a report.

The merge rule for every report: merge objects key by key; for lists of units and slots,
merge by `id`; treat `msg` 0 as a reset.

*Rules that read every form, chosen by what is present, never by model:*

- temperatures: the packed field when present, else the flat one;
- the loaded source: `device.extruder` when present, else `ams.tray_now`;
- the external spool: `vir_slot` when present, else `vt_tray`;
- the nozzle: nested when present, else plain.

Most of the current tables already do this. The loaded-source order is the exception and must
be reversed.

*A table per model family:*

- the idle stage value (-1 or 255), unless both are simply listed;
- the fault-message table, by serial prefix as Orca does;
- the print URL form and storage paths, for sending and removing files;
- which firmware requires signing;
- the display name from the model id;
- whether stages exist that only one model reports. A shared table already holds these.

## Where the sources contradicted the relay

The rows of the relay's reading ([`printer_reading.py`](../../delivery/relay/penguin_delivery_relay/printer_reading.py))
as they stood when this was written, what the sources and the H2S showed, and what the
calibration run of Sat 2026-12-05 did with each.

| Row in `printer_reading.py` | What the sources and the H2S show | Done |
|---|---|---|
| `STAGES` | Lacks -1 (H2S idle, seen), 36–77 (Orca, Studio) and 82 (ha-bambulab). | 36 to 77 and 82 added, each believed with its source; -1 and 255 are no stage (`NO_STAGE`); each stage has a class: preparing, printing or waiting for a person |
| `STAGES[29]` "Cooling the chamber" | Correct by source: the profile's claim 29 when the chamber target is below 40. Better words: "Preparing the chamber". | Named `preparing_chamber`, "Preparing the chamber"; seen |
| `NOT_A_STEP` | Should also hold -1. | Gone: -1 and 255 are no stage, and a stage of a wait is never a step |
| `HEATING_STAGES` | Stages 2 and 7 never claimed by the H2S profile. Heating must come from the temperatures and targets. | Gone: the print card's Heating step became Preparing, read from the stages' classes. Heating from the temperatures is not built |
| `MAIN_STATES` | ha-bambulab also knows INIT [claim]. | Each state marked; INIT not added, its meaning not found |
| `FIGURES` percent | Correct field. Note that it is time-based, from the slicer's `M73`, and frozen in preparation. | Marked seen; the percent is not used for the delivery job's `fraction` while it prepares |
| `_loaded` (prefers `ams.tray_now`) | Wrong on the H2S: `tray_now` "0" with no AMS while `snow` 0xFF00 is external [seen]. Orca lets `device.extruder` win. | `snow` wins; verified against the log: the external spool now reads as loaded |
| `SNOW_NOTHING = 0xFFFF` | The X1C sends 0xFF for "no tray" [claim], which would read as unit 0, slot 255. | Left: an X1 claim |
| `UNIT_KINDS['ams_ht']` presence (`ams_exist_bits`, bit 4+) | Orca reads an HT slot's presence from `tray_exist_bits` bit 16 + (id − 128). `ams_exist_bits` tells only whether the unit is there. | Changed to `tray_exist_bits` from bit 16, believed (no AMS on the H2S) |
| `_external` takes `vir_slot[0]` | Fine on the H2S (one entry). On the H2D the two entries are 255 (right) and 254 (left); the one in use is the one the current extruder's `snow` names. | Left: the H2D is not supported |
| `FLAG3_HIGH_FLOW` | Harmless: the H2S sends no `flag3`. | Left |
| `FAULT_FIELDS` and the stop codes | Consistent: ha-bambulab confirms 50348044 (`0300400C`) for a user's cancel [claim]. | `print_error` 0 marked seen through a print and at its end |
| The rule of this print's figures (`this_prints`) | Not in the brief as first written: the first real print showed 0 percent, layer 0 of 74 and 18 minutes from its first stage, and the card said "not known yet" for six minutes, because the rule took the figures as this print's only once the percent was above 0 or a layer at least 1 [seen]. | A stage of the preparation, seen while the printer shows the print, makes the figures this print's: the file's `M73 P0 R<minutes>` stands at its head, before the stage claims |

## What remains unknown, and the action at the printer that would show it

1. **How a print ends on the H2S.**
   - State, `print_error`, `stg_cur` and figures at the end of a finished print: seen when
     the print finished at 12:44:51 PT (FINISH, -1, 100 percent, `print_error` 0).
   - Then stop a print from the touchscreen during preparation and again during printing.
   - Then stop one from PenguinSlicer, once that version is deployed.
2. **The pause stages and the PAUSE state.** Pause from the screen (expect 16), open the door
   if the door check is on (expect 17 or a pause code), and run a print with the plate removed
   (the `0500…` plate error).
3. **A failure.** A print that fails, for example a filament runout on the external spool
   (stage 6, `print_error`, `hms`).
4. **The model name.** Whether `get_version` reaches the connector and what `product_name`
   says. Have the connector log the `info` answer after it connects.
5. **The `gcode_line` answers.** Who sends the `gcode_line` commands answered 47 times. Watch
   with the Bambu Handy app and Bambu Studio closed.
6. **An RFID spool.** The fields when a Bambu spool with a tag is loaded on the external
   holder (`tag_uid` non-zero).
7. **The AMS.** Fields with an AMS 2 Pro or AMS HT attached: `tray_now`, `snow`, the bit
   fields.
8. **Heating the chamber.** Stages 49 and 63 and `ctc` with a target: print a material whose
   chamber temperature is 40 or more (ABS or ASA).
9. **File removal on the H2S.** FTPS DELE on the H2S, and whether its files live at the root,
   in `cache/` or on a USB stick when one is present: list the FTPS root after a send.
10. **Other models.** What `stg_cur` is when idle on the P1 and A1, and whether they send
    deltas with the current firmware. Only a calibration run on those printers can say.
