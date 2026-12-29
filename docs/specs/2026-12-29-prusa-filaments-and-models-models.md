# More Prusa models in PenguinSlicer: design

Written Tue 2026-12-29. It extends [the design for the Prusa MK3S+](2026-12-29-prusa-printers-design.md)
and [its details](2026-12-29-prusa-printers-design-details.md), and uses their terms. The nozzles and filaments of
each model are in [the design of filaments and nozzles](2026-12-29-prusa-filaments-and-models-filaments.md).

**Terms added here.** **Built-in PrusaLink** is the PrusaLink inside the printer's own firmware: every
model here but the MK3S+ has it. **Raspberry Pi PrusaLink** is the program beside an MK3S+. The **chosen
model** is what the user picked. The **stated model** is what PrusaLink says the printer is.

## Short answer

- A user adds any of eight Prusa models by choosing it under **Kind of printer**: MK3S+, MK3.5, MK4, MK4S,
  MINI+, XL, CORE One, CORE One L. Sending, following and stopping are as for the MK3S+.
- The chosen model stands. When the printer states another one, the page says so and blocks nothing.
- The seven new models need a printer connector with a new ability. The one released on the morning of
  Tue 2026-12-29 goes on serving the MK3S+ and cannot add the others.
- PrusaLink tells the size of the nozzle, never whether it is High Flow.
- **Nothing here has met a real printer.** All of it was read in the source of Prusa's firmware 9.2.0,
  with the parts that matter compared with 6.4.2.

## What a user sees

| Where | What |
|---|---|
| **Add a printer**, Kind of printer | Bambu Lab, then the eight Prusa models by name |
| Its fields | Name, IP address, Username, Password, as for the MK3S+. On the seven new models the printer's own screen shows the username and the password, under Settings, Network, PrusaLink. The username is always `maker` |
| After adding | On a model that can have a High Flow nozzle: "PrusaLink does not say whether its nozzle is High Flow. If it is, choose Shop MK4S here and add that nozzle." Only when the stated model differs: "The printer says that it is a Prusa MK4." |
| **The printer's screen** | The chosen model; the same line while the stated model differs; the list of nozzles, to which the user adds others as for a Bambu Lab printer |
| **Send** | Nothing new. An untried model has the line that untried Bambu Lab models have, and no other |
| **The print card** | As for the MK3S+: percent and time left, no layer number. **Stop print** also works while the printer waits for a person, which the MK3S+ refuses |
| No USB drive in the printer | "The printer could not store the file." and "Check that a USB drive is in the printer and has room, then send the print again." |

**Questions at the printer.** Before a print the printer compares the file with itself: model, nozzle size,
filament type and more. On a difference its screen shows a message with Print and Abort. That is Prusa's
default for every one of these checks; its owner can turn a check off or make it stop the print. Meanwhile
the page reads "Waiting for a person" and "Look at the printer's screen." After Abort the printer is free
again, and PrusaLink does not say that anyone aborted.

**When the stated model differs.** Built-in PrusaLink states the model in firmware 6.5.7, 6.8.1, 6.10.3
and 7.0.0 or later. In 6.4.2 and older it does not, and the page shows no line. An MK3.5S, MK3.9, MK3.9S
or XL+ also gets no line when added as MK3.5, MK4, MK4S or XL: that is how a user adds one.

## Printer connectors of different ages

The page goes by abilities, as before.

| Printer connector | MK3S+ | The seven new models |
|---|---|---|
| Has the new ability | Works | Works |
| That of the morning of Tue 2026-12-29 | Works, with no message | "Shop cannot add a Prusa MK4S yet. Restart it on its computer: it then brings itself up to date." |
| Older | The texts there are today | The same texts, with the model's name |
| Any of these, when Workshop has the ability | | One more line: "Workshop can add it." and **Add it to Workshop** |

The other texts of today (the program is not out yet, download it again, cannot tell) stay, with the model's
name in place of "a Prusa printer". A printer connector put back to an earlier program goes on with its Bambu
Lab printers and its MK3S+. Its other Prusas read Not connected with the same texts, and come back by
themselves.

## Decisions to look at

**The first nozzle is Standard.** When a printer is added, the nozzle it reports becomes the first in its
list, and PrusaLink gives its size only. The MK4S, CORE One and CORE One L can have a High Flow nozzle, and
Prusa's firmware assumes one on all three when they are new. The page says "PrusaLink does not say
whether its nozzle is High Flow. If it is, choose Shop MK4S here and add that nozzle.", and the user adds a High Flow nozzle on the printer's
screen. When Standard is wrong, a High Flow nozzle prints slower than it could, and the part is sound
(believed). The other way, High Flow on those three, asks a standard nozzle for more plastic than it can
melt when it is wrong, and an MK4S does not ask at its screen, because Orca's file for it does not say High
Flow.

**A model chosen wrongly is corrected by removing the printer and adding it again.** The line about the
stated model appears right after adding, when little is lost. The other way, a model that can be changed on
the printer's screen, can be added later without undoing anything.

## What is not offered

| Not offered | Why |
|---|---|
| The INDX versions of the CORE One and CORE One L, and the Pro HT90 and iX | Orca 2.4.2 has no profile for them |
| MK3.5S, MK3.9, MK3.9S, XL+ under their own names | They are added as MK3.5, MK4, MK4S and XL. An XL+ shows a compatibility message at its screen |
| An XL with several tools in use, and the multi-material unit | A print has one filament. An XL with more than one tool asks at its screen which one to use, at every print |
| Answering the printer's questions from the page | PrusaLink has no request for it |
| Prusa's binary G-code | Every model takes plain `.gcode`. It is larger, so the upload is longer |
| A picture of the part on the printer's screen | Not needed to print; the screen shows none |
| The camera, and finding a printer whose IP address changed | As for the MK3S+ |

## What is seen and what is believed

Nothing is seen. "Read" means found in source code; it becomes "seen" with a first print. The beliefs that
would hurt most if wrong, worst first:

1. The printer's own name for the file it prints. If the connector misreads it, it does not recognise its
   own print and stops following it.
2. Orca's files start with no message at the screen. Firmware 9.2.0 asks at
   every print when the line is missing that says a file is made for input shaping. The MINI+ is sliced for with
   Orca's "Prusa MINIIS", which has it, and the catalog adds it for the XL.
3. An upload of a large file. The printer closes a connection that is silent for 10 seconds.
4. The states around a crash or a power cut.

---

# For builders

Sources: Prusa-Firmware-Buddy tag v9.2.0 (`cf37f497`), paths under `lib/WUI/` unless given in full;
v6.4.2 compared for the API, sign-in, status and upload files. Orca 2.4.2, `resources/profiles/Prusa`.
Everything is read, not seen, unless marked believed.

## How built-in PrusaLink differs

| | Raspberry Pi PrusaLink 0.8.1 | Built-in PrusaLink 9.2.0 | File |
|---|---|---|---|
| Sign-in | Digest, chosen username | Digest, realm `Printer API`, no `qop`, `algorithm` or `opaque`; nonce lives 300 s; username `maker`, else 401. An empty password on the printer refuses all | `nhttp/req_parser.cpp`, `nhttp/status_page.cpp`, `wui_api.h` |
| `/api/version` | `original` names the model | No `original`. `firmware`, and `printer` as `type.version.subversion`, from 6.5.7, 6.8.1, 6.10.3, 7.0.0 | `link_content/basic_gets.cpp` |
| `/api/v1/info` | `serial`, may come late; `nozzle_diameter` | `serial` always; `nozzle_diameter` of the first tool; no flow | same |
| Status | `status_printer` | No `status_printer`. An unreachable printer does not answer at all | `nhttp/status_renderer.cpp` |
| Storage in paths | `local` | `usb`; `local` answers 403 | `link_content/prusa_api_helpers.cpp` |
| `job.file.name` | The long name | An 8.3 short name; the long one is `display_name` | `nhttp/status_renderer.cpp` |
| FINISHED, STOPPED | About 11 s | Until someone leaves the screen or the next print starts, with no job | `src/state/printer_state.cpp` |
| BUSY | Before and after a print | A menu operation, or crash or power-cut recovery inside a print; no job | same |
| ATTENTION | Stop refused | Has a job in a print and in the questions before it; stop accepted | `link_content/prusa_link_api_v1.cpp` |
| Upload | 201 | 201 once the file is in place. 409 exists, busy or another transfer; 507 no drive, full or write error; 415 ending; 411 no length | `nhttp/gcode_upload.cpp` |
| Names | 255 bytes | 98 bytes, and the whole request path 168 bytes with percent-encoding | `include/buddy/filename_defs.hpp`, `src/common/http/types.h` |
| Error texts | JSON | After an upload has begun, plain text: `507: Insufficient Storage`, an empty line, then the reason | `nhttp/status_page.cpp` |
| Start | 204 | 204 once accepted; 409 unless IDLE, READY, STOPPED, FINISHED or its file preview | `wui_api.cpp` |

An upload opens the printer's file preview on its screen; a start is accepted from there. Deleting the file
of a finished print also closes the finished screen. `GET /api/v1/storage` says in `available` whether a USB
drive is in; the status names `/usb/` in any case.

### Stated model

`include/common/printer_model_data.hpp`. One data table in the relay:

| `printer` | Reads as |
|---|---|
| 1.3.5, 1.3.6 | MK3.5 (MK3.5S) |
| 1.3.9, 1.4.0 | MK4 (MK3.9) |
| 1.3.10, 1.4.1 | MK4S (MK3.9S) |
| 2.1.0 | MINI+ (a MINI states the same) |
| 3.1.0, 3.1.1 | XL (XL+) |
| 7.1.0, 7.2.0 | CORE One |
| 8.1.0 | CORE One L |

`original` `PrusaLink I3MK3S` reads as MK3S+. Another value is recorded and shown to nobody. On the
MK3.5, MK3.9/MK4 and XL families the exact type is a setting of the printer, so it can be set wrongly.

### What the G-code asks

Checks: `src/common/gcode/gcode_info.cpp`, `src/feature/compatibility_checks/gcode_compatibility.cpp`,
`src/common/marlin_print_preview.cpp`. The severity of the hardware checks starts at Warning.

| Orca profile | Model line | Input shaping line | High Flow stated |
|---|---|---|---|
| MK3.5 | `MK3.5` | yes | |
| MK4 | `MK4` | yes | |
| MK4S, MK4S HF | `MK4S` | yes | no, also not for HF |
| MINI | `MINI` | **no** | |
| MINI IS | `MINI` | yes | |
| XL (one tool) | `XL` | **no** | |
| CORE One, CORE One L, and HF | `COREONE`, `COREONEL` | yes | yes |

A file for a near model (MK4 on MK4S, MK4S on CORE One, CORE One on CORE One L) gets the compatibility
message, any other model "Incompatible printer model". The nozzle and filament checks run only when the
file's `filament used` comments are found in its head or its last 75,000 bytes; Orca writes them there
(believed). A firmware reminder closes by itself after 30 s.

## Connector

- **Which PrusaLink** is found from `/api/version`: `original` present means Raspberry Pi, absent means
  built-in. Never from the chosen model. One value then gives the storage name, the name limits, and the
  reading of BUSY, FINISHED and STOPPED.
- **Names**: at most 98 bytes with the ending and the job's id, and at most 149 once percent-encoded, for both
  PrusaLinks. The user's part is cut at its end. A longer name given before is still recognised and removed.
- **Own print**: compare `display_name`, else `name`. Keep the job id seen; FINISHED or STOPPED ends the
  print last seen and never one that was not. Idle after ATTENTION is an end not told.
- **BUSY** with no job, while a print is followed and PrusaLink is built in: the print goes on.
- **Adding**: an addition may carry `model`. With it, any PrusaLink is accepted and the model is written to
  the `model` field that `prusa-printers.toml` already has. Without it (an older server) today's rule
  stands: only an MK3S+, else `other_model`.
- **Refusals**: keep the whole text of an answer, not its first line. On a refused upload also read
  `/api/v1/storage`.
- **Report**: `printer_report` gains `version`, the `/api/version` answer without `hostname`. An addition's
  result carries it too, and `detail`, why an address was not taken for PrusaLink's. A message in
  `printer_messages` carries `method`, and an upload's `upload`: its length, how much was sent, how long it took
  and where it broke.
- **Ability**: `prusa_models`, beside `prusa_link`.

## Relay and front server

- `kinds.py`: the kind stays `prusa`. A record whose model is not the MK3S+ needs `prusa_models`. A printer
  connector without it is given nothing of such a printer: no addition, job, change or stop.
- `adds` keeps `prusa` and gains `prusa_models`, both with today's words. The out-of-date comparison leaves
  `prusa_models` out, as it does `prusa_link`.
- An addition of kind `prusa` may name a `model` of the eight; without one it is the MK3S+. `model` goes to
  the connector only when it lists `prusa_models`. The record's model is the chosen one, and no sync
  changes it.
- `model_families.py` and `PRUSA_MODELS` gain the seven models, standing believed.
- `prusalink_reading.py`: nozzle flow is `null` for a model with High Flow nozzles, else `standard`. The
  first nozzle is the one reported, for the MK3S+ too, whose size reads 0.4 mm until PrusaLink tells one.
- The relay accepts the nozzle sizes 0.25, 0.3 and 0.5 mm in a printer's list, which Prusa has.
- The printer object gains `stated_model`, `null` when not told or when it is the chosen one.
- `errors.py`: the texts for a Prusa that name a Raspberry Pi are for the MK3S+ only. 507 gets the USB
  drive text above.

## Page

- `KIND_NAMES` becomes a list: Bambu Lab, then the models. The model chosen is sent as `model`.
- "PenguinSlicer cannot send to another Prusa yet." becomes "Choose its model under Kind of printer." This
  is met only with the connector of the morning of Tue 2026-12-29.
- `defaultNozzle` and the Nozzle field in Settings match a Prusa's nozzle with no flow by size, standard first when both flows are listed,
  so a user who lists only 0.4 mm High Flow is not offered 0.4 mm standard as the fitted one.

## Pairs of versions

| Pair | What happens |
|---|---|
| New connector, older server | MK3S+ as today; the unknown ability is ignored |
| Morning connector, new server, MK3S+ | As today |
| Morning connector, new server, another model | The page offers no fields and says what to do; the server refuses with `connector_lacks_kind` |
| Older page, new server | Sees `adds.prusa`, adds an MK3S+ |
| New page, older server | No `adds.prusa_models`: the other models read as "cannot add yet" |
| Connector put back, other models in its file | It reads them and fails on them; the server ignores what it says of them |
| `connector.py` | "Download the printer connector again and run it in place of this one." |

## What is recorded

Enough to understand a field problem without asking the user, for every Onshape group:

| Fact | Onshape group kept in full | Every other one (the reduced record) |
|---|---|---|
| Chosen and stated model, firmware, API version | `printer_messages`, and the line `prusa_stated` | The line `prusa_stated` |
| State changes, in PrusaLink's own word | `printer_messages` | `printer_state` |
| Each refused request: method, status, text | `printer_messages` | The line `prusalink_refused`, names in it replaced |
| Whether a USB drive is in, after a refused upload | `printer_messages` | The line `prusalink_storage`, after it |
| An upload's length, duration and where it broke | `printer_messages` | The line `prusalink_upload` |

No password, username, host name, address or whole serial number is on any of these lines.

## Tests

The simulator `delivery/simulator/prusalink.py` gains built-in PrusaLink as a second behaviour: sign-in
without `qop`, `usb`, short names, lasting FINISHED, 507, stop in ATTENTION, and versions with and without
`printer`. Each row of "How built-in PrusaLink differs" is tested once, in the connector's unit tests against
recorded-form answers; the model table and abilities in the relay's; the menu and texts in the page's. One
joined test adds, sends to, follows and stops an MK4S: it shows that the real connector and server agree on
`model` and the ability, which no fake can.

## What the build leaves open

Built Tue 2026-12-29. The names, the abilities and the examples are in the contracts:
[the connector and the relay](../../contracts/connector-relay.md#prusa-printers),
[the relay and its caller](../../contracts/relay-caller.md#prusa-printers) and
[the page and the front server](../../contracts/wizard-front-server.md#prusa-printers). Nothing has met a real
printer: the first person who prints on one of the seven models turns "read" into "seen".
