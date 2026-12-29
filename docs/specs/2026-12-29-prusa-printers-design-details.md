# A Prusa printer in PenguinSlicer: details for builders

Written Tue 2026-12-29, beside [the design](2026-12-29-prusa-printers-design.md), whose terms it uses.
The shapes are in the contracts, under the headings "To be built: Prusa printers". Each fact is marked
**read** (in the named source) or **believed**. None was seen from a real printer.

## What PrusaLink does

Read in the source of PrusaLink at its tag 0.8.1 (`github.com/prusa3d/Prusa-Link`, commit 31e85687, Fri
2024-06-28, the newest release tag on Tue 2026-12-29), its web framework PoorWSGI 2.5.0, and Orca 2.4.2's client
(`src/slic3r/Utils/OctoPrint.cpp`, class `PrusaLink`). Those are under the GPL and the AGPL: they are read for
what they do, and none of their code is copied. Paths are below `prusa/link/` unless they say otherwise.

### Signing in

| Fact | Where |
|---|---|
| HTTP Digest, realm `Administrator`, algorithm `MD5-sess`, `qop` `auth`. No `Authorization` answers `401` with a challenge | `web/lib/auth.py:18`, `:31`, `:37`; PoorWSGI `wsgi.py:133` |
| A nonce that ran out answers `401` with `stale=True`; wrong credentials answer `401` without it | `web/lib/auth.py:48`, `:51` |
| The nonce is tied to the `User-Agent` and lasts 60 to 120 seconds; `opaque` is a hash of the `Host`; the count `nc` is not checked | PoorWSGI `digest.py:85`, `:92`, `session.py` |
| `X-Api-Key` works on `/api/v1/*` too; a wrong one is `403`. There is no key until the owner makes one | `web/lib/auth.py:54`, `:68`; `web/lib/core.py:22` |
| `503` while PrusaLink has not made its printer object | `web/lib/auth.py:61` |
| The username and the password are the ones of PrusaLink's own page. A username has 3 or more characters, no `:` and no quotation mark | `web/lib/auth.py:98`, `printer_adapter/structures/regular_expressions.py:20`, `:30` |

**So the connector** gets a challenge with a `GET` before any `PUT`, signs each request, signs again once at
a `401`, and reads a second `401` as refused credentials. It keeps one `User-Agent` and one `Host`.

### What tells the printer

| Fact | Where |
|---|---|
| `GET /api/version` has `original`: `PrusaLink I3MK3S`, or `Unknown printer type` until the printer was read; and `capabilities.upload-by-put` | `web/main.py:280`, `:284` |
| An MK3S and an MK3S+ are one type, `I3MK3S`. An MK3 is another, `I3MK3` | `const.py:29` |
| `GET /api/v1/info` has `serial`, `nozzle_diameter`, `name`, `hostname`, `port`. `serial` is empty until the printer was read | `web/main.py:168` |
| Plain HTTP. PrusaLink listens on 8080, and Prusa's image sends port 80 there | `README.md:103`, `:113` |
| `/api/v1/*` with an upload by `PUT` came with 0.7.0 | Prusa-Link's change log |

### Sending, starting, stopping

| Request | Answers | Where |
|---|---|---|
| `PUT /api/v1/files/local/<name>` with `Content-Length`, `Content-Type: text/x.gcode`, `Overwrite: ?1` | `201`; `400` forbidden characters or a failed upload; `408` too slow; `409` file there; `411`; `415` | `web/files.py:190` to `:293` |
| `POST /api/v1/files/local/<name>` starts it | `204`; `404` not found, which it also answers for about a second after the upload; `409` printing, within 11 seconds of a print's end, in ERROR or in ATTENTION | `web/files.py:327`, `:335`, `:337`, `printer_adapter/command_handlers.py:266` |
| `DELETE /api/v1/job/<id>` stops the print | `204`; `404` another job; `409` unless PRINTING or PAUSED, so not in ATTENTION | `web/main.py:607`, `:616`, `:622` |
| `DELETE /api/v1/files/local/<name>` | `204`; `404`; `409` while it prints | `web/files.py:301` |

- `Content-Type: application/octet-stream` makes 0.8.1 look into the file at its final path, which fails:
  send `text/x.gcode` (`web/files.py:266`).
- A second upload at once, and a full storage, have no answer of their own in 0.8.1. **Believed** `500`.
- It takes plain-text G-code only (`.gcode`, `.gco`, `.g`, `.gc`), and sends it to the printer line by line.
- A file name has at most 248 bytes.

### The states

`GET /api/v1/status` has `printer.state`, `printer.status_printer` (`ok`, `message`), temperatures, `storage`, and
`job` (`id`, `progress`, `time_remaining`, `time_printing`) while there is one. `GET /api/v1/job` adds the file's
name, or answers `204` (`web/main.py:192`, `:569`). No layer number is anywhere.

```mermaid
flowchart TB
  I["IDLE, READY, BUSY"] -->|start| P["PRINTING"]
  P --> U["PAUSED"]
  U --> P
  P --> A["ATTENTION"]
  A --> P
  P -->|the end| F["FINISHED, 11 s"]
  P -->|a stop| S["STOPPED, 11 s"]
  F --> I
  S --> I
  P -->|unplugged, too hot| E["ERROR"]
```

| At the printer | PrusaLink | Where |
|---|---|---|
| Heating before a print | PRINTING | |
| The end, a stop | FINISHED, STOPPED, for 11 seconds, then IDLE | `const.py:100`, `printer_adapter/state_manager.py:743` |
| A pause | PAUSED | |
| A filament change (`M600`), a question on its screen, a fan error, failed levelling | ATTENTION | `printer_adapter/state_manager.py:507`, `:692`, `:757` |
| Switched off or its cable out | ERROR, `status_printer.ok` false, "Serial device does not exist". The job ends | `conditions.py:47`, `const.py:55` |
| Too hot, too cold | ERROR | |

### Versions people run

0.8.1 is the newest released version and the one to expect. 0.7 has the same requests. Older ones lack
`/api/v1/*` uploads: `capabilities.upload-by-put` is missing, and the connector says `prusalink_too_old`. The
unreleased 1.0 refuses requests whose `Origin` is a stranger's (the connector sends none) and answers `409` for a
second upload.

## The printer connector

**Where it stands.** `starting.rs`'s `Around.port` picks the port by the printer's kind. A new port,
`connections/prusalink.rs`, implements `PrinterPort`. The loop, the start gate, the stop, the start record and
the file removal stay one path.

| Step | For a Prusa |
|---|---|
| Fetch | The sliced file as today, its size and SHA-256 checked |
| Prepare | `Metadata/plate_1.gcode` is unpacked to a file in the connector's working folder, its length and CRC-32 checked. It is never held whole in memory |
| Copy | `PUT`, name `<safe name>-j<8 hex>.gcode`. It is given up when no byte moved for 60 seconds, never for its whole length |
| Start | After the start gate says yes, `POST`. A `404` is tried again for 10 seconds. The start record is written before it, as today |
| Started | The state is PRINTING, PAUSED or ATTENTION and the job's file is this one |
| Follow | `/api/v1/status` every 2 seconds while a job of ours goes, and every 5 seconds otherwise; `/api/v1/job` when the job's id changes. The ending is held for 11 seconds only, so an interval over 5 seconds could miss it |
| An ending missed | A job that is gone with no FINISHED or STOPPED seen ends as today's print whose ending was not seen |
| Stop | `DELETE` of the job, only when its file is ours or the watched print |
| Remove files | `DELETE` of the names given; `404` is done |

**The report.** `printer_report` is `{"status": …, "job": …, "nozzle_diameter": …}`, PrusaLink's answers whole, less
`name`, `hostname` and `serial`. The connector maps the states for its own snapshot:

| PrusaLink | `state` |
|---|---|
| IDLE, READY, BUSY | `idle` |
| PRINTING | `running` |
| PAUSED | `paused` |
| ATTENTION with a job | `paused` |
| ATTENTION without a job | `idle` |
| FINISHED | `finished` |
| STOPPED | `error` |
| ERROR while a print was going | `error`, until a sync has told the relay |
| ERROR otherwise, `status_printer.ok` false | `unreachable`, with the case `prusalink_without_printer` |
| ERROR otherwise | `error` |
| Any other word | as an unrecognised state today |

BUSY counts as free because PrusaLink itself starts a print in BUSY. The relay may read the report again:
its reading decides what a page shows.

**What it keeps.** `prusa-printers.toml` beside `config.toml`: a list `[[printers]]` of `printer`, `pairing`,
`address`, `username`, `password`, `serial`, `model`. It is written as `config.toml` is (whole, private to the user).
An earlier program neither reads nor rewrites it. The limit of 10 printers counts both files. An entry whose
`pairing` is not the connector's current one is not used, and is dropped at the first sync with the new pairing.

**The identity.** After an addition the serial number read from PrusaLink is kept. When the printer at the
address tells another one, the case is `other_device`, as for a Bambu Lab printer.

**The password** is added to the secrets the connector takes out of everything it writes before its first use. So
is every `Authorization` header: none is ever written.

**What is kept for later.** Each PrusaLink answer that differs from the one before goes into telemetry's
`printer_messages`, as `{"prusalink": {"path", "status", "body"}}`, temperatures left out of the comparison. An
answer the connector refuses to understand goes whole. This is what will correct the simulated PrusaLink.

**The outage cases** are the ones there are: refused credentials are `access_code_rejected`, no answer is
`no_answer`, an answer that is not PrusaLink's is `printer_not_accepting`. One is new, `prusalink_without_printer`. The
connection's one port is reported as `ports.status_port`, and `file_port` is `not_read`. **The search of the
network** is not run for a Prusa.

## The slice service

- **The catalog.** The flattener gets a table of printers of other makers: Orca's profile name, our name, and
  the filament profiles taken with it. One row: `Prusa MK3S 0.4 nozzle`, ours `Prusa MK3S+ 0.4 nozzle`, model
  `Prusa MK3S+`, and `Prusa Generic PETG`, ours `Generic PETG @Prusa MK3S+ 0.4 nozzle`.
- **What the flattener writes** where Orca's profiles lack it: `printer_extruder_variant`,
  `print_extruder_variant` and `filament_extruder_variant` `Direct Drive Standard`, `extruder_type` `Direct Drive`;
  the PETG's `textured_plate_temp` and `textured_plate_temp_initial_layer` from its `hot_plate_temp` ones (85), since the slice
  service always slices for a textured plate; the PETG's `filament_id` `GFG99`, a text, that of Generic PETG.
  Without the plate temperature Orca would heat the plate to its own default.
- **The table of layers**, by its rule: Thin `0.15mm Quality`, Medium `0.20mm Speed`, Thick `0.30mm Draft`.
- **Nozzle flows** `["standard"]`. The default flow is standard where a printer has no High Flow one.
- **The summary** gains `printer_file` `gcode`.
- **Seen** with Orca 2.4.2 and these values: the sample part with Structural, Pulley, Mount, Draft and G-Flex PETG.
  Every setting the print settings leave out has a known default of Orca's.
- **The name has a `+`**, which a query string reads as a space: `GET /filament-values?printer=…` needs `%2B`.

### Does "PETG, then switch printers" work?

Yes, by data. The page reads each step from the catalog: `settings-choice.js` greys a printer the filament does not
fit, `configuration.js` finds the filament profile and the layers of the new printer, `layout.js` takes the plate
from `usable_area` and `usable_height`. Read in the code, not tried in a browser: unit 1 proves it there.

## The relay

- **The kind** of a printer is in its record, `kind`, left out for Bambu Lab.
- **`model_families.py`** gets a row for the MK3S+, maker `Prusa `, standing `believed`, `reports` `prusalink`. The maker stops
  being one constant.
- **`printer_reading.read`** takes the family's `reports` and reads PrusaLink's report by one table in a module of its
  own, `prusalink_reading.py`, into the same `Reading`. A pause and ATTENTION read as waiting for a person.
- **Shared sentences** that hold a Bambu Lab word get a second form through the variants there are, chosen by the
  kind: `delivery.upload_failed`, `start_timeout`, `start_refused`, `address_invalid`, `model_cannot_be_sent_to`,
  `printer_refused_stop`.
- **The front server's reduced log** knows the catalog's names by a pattern that has to admit `Prusa MK3S+`.

## Printer connectors of different ages

`prusa_link` is the one new ability, listed by both sides. Four places in today's relay would
break the rule "no message, nothing lost", and each changes:

1. **`_outdated`** calls a connector out of date when it lacks any name the relay lists. `prusa_link` is left out of
   that comparison. Otherwise every Bambu Lab user would read that note as soon as the new server is out.
2. **`_settle_removals`** ends a removal at the first sync that does not name the printer. A connector without the
   ability never names a Prusa. So a Prusa's removal is settled only by a connector that lists the ability.
3. **`_kept_check`** ends a printer that the first sync of a new pairing does not name. For a Prusa it waits for a
   sync that lists the ability.
4. **`connector_may_hold`** does not hold a sync while a removal, an addition or an ask waits. A Prusa's never
   reaches a connector without the ability, which would then ask again without a pause for ever. What waits
   for a Prusa is left out of that question for such a connector.

### The table of pairs

| Pair | What passes between them | What a user sees |
|---|---|---|
| **An old connector, the new server** | Nothing of a Prusa: no addition, no entry in `printers` or `forget`, no job, no ask for values | Bambu Lab printers as before, with no message. At Add a printer with Prusa chosen: one of the four texts |
| **A new connector, the server of before** (a deploy, or a server put back) | The connector names no Prusa in its sync and keeps its file. It goes on following a print of ours and reports it once the server lists the ability | For those minutes the Prusa reads Not connected. A print goes on |
| **Two connectors of one group, one able** | Each by its own abilities | Add a printer on the one that cannot offers the one that can |
| **A connector restarted, now able** | Its next sync lists the ability | The fields appear by themselves in an open form |
| **A Mac's connector restarted, its new program not out** | It lists what it did | "…is not out yet, so a restart does not help." Never "restart it" |
| **A connector put back to an earlier program** | It reads `config.toml` and does not know the other file. The relay sends it nothing of the Prusa | Bambu Lab printers as before. The Prusa: case `connector_lacks_kind`. A job not started ends with `delivery.connector_lacks_kind`. A print going shows no news until the ability is back |
| **The same, then able again** | It reads both files and names the Prusa | The Prusa is back, nothing typed |
| **A connector that is `connector.py`** | As an old one | The text for the earlier kind, which never names the file: users are not told of it |
| **A page of before, the new server** | It sends no `kind`, which is Bambu Lab | No Prusa to add. One added by another page can be chosen and sent to |
| **A new page, the server of before** | `adds` is missing | The kind of printer is not shown |

### What a restart would bring

The page is given one word for each connector and kind, `adds.prusa`, worked out by the relay in this order:

| Word | When |
|---|---|
| `yes` | The connector lists `prusa_link` |
| `not_known` | It was not heard since the server started, or its system is not known, or no connector version is served |
| `not_out` | The program served for its system lacks the ability |
| `other_program` | Its telemetry's `platform.runtime` begins `CPython`: it is `connector.py`, and its system's program has the ability |
| `restart` | All others: a restart gives it the ability |

**What a program can do** is written into the connector version's `version.json` as `abilities`, by `pack.py` from
the same source the programs are built from. Missing means none. A system named in `earlier` (its program is of an
earlier code, as when GitHub had no Mac free) counts as lacking the ability whatever that code can do, since a
restart takes nothing there (`Version.restart_brings`). The front server gives the relay this as a function of
the system; nothing compares a code or a date.

**Refusals.** `delivery.connector_lacks_kind`, with the word in its `detail`, answers an addition, a send, a value
change and a fetch of the values, and ends a delivery job not started. A stop of a print on such a printer answers it
too. The page's text at Add a printer comes from `adds` before anything is typed; the refusal is for a page that
was open while things changed.

## What a test shows, and where

| Behaviour | Lowest place that shows it |
|---|---|
| Signing in, a stale nonce, refused credentials | The connector's own tests, against the simulated PrusaLink |
| Each row of the state table | The connector's and the relay's table tests, from one shared file of PrusaLink's answers |
| Each word of `adds` and each refusal | The relay's own tests |
| The released Rust program against the new relay | One run with the real program (code 2bfa1dff386e), which no fake shows |
| Add, slice, send, follow, stop with a Prusa on the page | One walk of the joined suite |
| Five PETG profiles in real Orca | The slice service's Orca suite, one plate each |

**The simulated PrusaLink** is a model kept like code: each of its behaviours is marked `read`, `believed` or
`seen`. The first run with a real printer corrects it from the telemetry.

## The riskiest beliefs

1. The `404` just after an upload lasts about a second. If it lasts longer, a start fails.
2. FINISHED is held for 11 seconds. If it is shorter, prints end "not seen".
3. An upload of a large file over a Raspberry Pi's wireless network does not run into PrusaLink's own `408`.
4. `prusalink.local` is found by the computer. A Linux computer without that service does not find it, and an IP address works.
