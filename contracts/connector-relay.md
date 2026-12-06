# The connector and the relay

The requests the **connector** sends the **relay**, the two halves of
[printer delivery](../delivery/README.md), and the relay's answers. The connector runs on a
computer that reaches the printer over the network and only ever calls out; the relay runs
inside the front server's process ([the relay and its caller](relay-caller.md)) and serves
these requests under `/printer/` at the front server's public address. Built in phase 5;
this file describes the code as built.

The two halves deploy at different moments: a connector keeps running across a deploy of the
front server, and an administrator updates it when they choose. So what passes between them
is a contract like any other, and a change to it follows the rules of
[old and new together](#old-and-new-together). Examples of each body are in
[examples/connector-relay/](examples/connector-relay/README.md).

## Contents

- [Every request](#every-request)
- [The routes](#the-routes)
- [The connector's code, as served](#the-connectors-code-as-served)
- [Old and new together](#old-and-new-together)
- [Tests on each side](#tests-on-each-side)

## Every request

- **Where.** The connector joins the front server's address it was given (its settings'
  `backend_url`) with the paths below. The relay takes every request over plain HTTP as
  over HTTPS, always, and no answer depends on which: a connector given an address that
  begins `http://` sends its token and fetches sliced files unencrypted, which the owner
  accepts for whoever sets one up; the hosted service's address begins `https://`.
- **Who.** The connector has no version number. What identifies the code it runs is its
  **code id**, twelve lowercase hexadecimal digits of the hash of its packed code, and its
  **build time**, the UTC moment of the last commit that changed that code
  ([the connector's code, as served](#the-connectors-code-as-served)). Every request carries
  `User-Agent: penguinslicer-connector/<code id> (built <build time>)`, the build time in the
  form `2026-12-05T22:03:11Z`: for example
  `penguinslicer-connector/fd9f31483dc2 (built 2026-12-05T22:03:11Z)`. A connector whose
  build time is not known leaves out the space and the parenthesis; one run from a checkout,
  with no code id, sends `penguinslicer-connector/unpacked`. The relay reads the two from the
  `User-Agent` only when it has exactly this form, the build time only when it names a real
  moment; anything else, a connector of before code ids (which sent
  `penguinslicer-connector/1.1.0`) among them, is a code id and a build time not known. They
  are written on the relay's lines (no telemetry report's own field replaces them) and
  shown in the printer object, and decide nothing: no
  connector is refused for them, and being out of date is a matter of abilities.
- **Abilities.** Every request of the connector and every answer of the relay, a refusal and
  the sliced file included, carries the header `X-PenguinSlicer-Abilities`: the sender's own
  abilities, names joined by commas in alphabetical order. No header means none, a name the
  reader does not know is ignored, and only the first 512 characters are read. Each side
  uses a new thing only when the other side has listed its name, read afresh from each
  request or answer, which replaces the last. The names are `fault_codes`,
  `filament_sources`, `print_stop`, `printer_messages` and `remove_files`, and each side
  lists all five. The relay keeps the
  list a paired connector sent in its last request heard, in memory, and calls the
  connector out of date in the printer object while the relay lists a name the connector
  did not ([the wizard and the front server](wizard-front-server.md)); a connector not
  heard from since the relay started is not called out of date. The front server passes
  the header through unchanged in both directions.
- **The token.** Pairing gives the connector a token (`POST /printer/connector/pair`), which
  it keeps in its settings and sends as `Authorization: Bearer <token>` on the sync, the
  start gate, the acknowledgement and the ping, and on telemetry when it has one it may use.
  The token is opaque to the connector. The relay finds in it the connector id and the group
  the printer is paired to; no body names the group.
- **Bodies.** JSON objects, at most 65,536 bytes. A larger body, on any route, is refused
  before anything else is looked at: `413`
  `{"error": "request too large", "error_report": <an error report, delivery.request_too_large>}`.
  Telemetry's limit is 32,768 bytes: a telemetry body from 32,769 to 65,536 bytes is
  `400 {"error": "request too large"}`. A body that is not a JSON object is read as an
  empty one, but by telemetry, which refuses it.
- **Answers.** JSON objects, the sliced file apart. A key the reader does not know is
  ignored, on both sides.

**The answers every route with a token may give**, checked in this order:

| Status | Body | Why | The connector |
|---|---|---|---|
| `429` | `{"error": "Too Many Requests: <n> per 1 minute"}`, with `Retry-After` in whole seconds | The connector's limit for the minute: 120 syncs, and 60 of the start gate, the acknowledgement and the ping together, counted for its connector id and group (for the request's address when the token does not verify) | Waits `Retry-After` (60 s when it is missing or not a number, at most 300) |
| `401` | `{"error": "repair"}` | The token verifies under neither of the relay's secret keys | Forgets the token and shows a new pairing code |
| `503` | `{"error": "store unavailable"}` | The relay's store failed (while the token's pairing is read, or later while the route writes what the request brought); nothing the request brought is lost, since its repeat is answered the same way it would have been | Tries again after its wait |
| `403` | `{"error": "unpaired"}` | The token verifies, but the group's paired-printer record does not name this connector with its token collected | Forgets the token, says so and sends nothing more until it is paired again |

Any route may also answer `404 {"error": "not found"}` for a path the relay does not serve,
`405 {"error": "method not allowed"}`, and `500` with
`{"error": "The printer service failed: <what>", "error_report": <an error report>}` for an
exception that escapes the relay's code. The connector takes any `5xx` as the relay out of
reach, and a `404` that is not the relay's own JSON (a hosting platform's page) as a fault
of the link, which it tries again; a web page where JSON was due (a captive portal, a proxy,
a challenge page) is a failure that names what arrived.

**The connector's wait after a failure** (no answer, a `5xx`, a `503`, a link fault) is
1 s after the first, each wait after it 1.414 times the one before, up to 60 s, each spread
by up to a tenth either way at random: 1, 1.414, 2, 2.83, 4, 5.66, 8, 11.3, 16, 22.6, 32,
45.3, then 60 s ([printer delivery's details, "Retrying"](../delivery/README-details.md#retrying)).
An answer starts the waits again from 1 s; a `429` is waited out for its `Retry-After` and
grows no wait. The syncs, the acknowledgements and the telemetry requests are tried for as
long as the connector runs; the fetch of a sliced file and the start gate for up to ten
minutes without an answer. A wait never brings forward what keeps a rhythm of its own: an
offer of a pairing code is made at most every six seconds. One request that keeps failing so
makes at most ten attempts in any minute, inside every count a minute below; telemetry, sent
every ten seconds while taken, at most eleven, inside its twelve.

## The routes

### `POST /printer/connector/pair`

The offer of a pairing code ([example](examples/connector-relay/offer.json)). The connector
shows the code on its screen, a user types it into PenguinSlicer, and the offer made after
that collects the token. No token, but after `pair --fresh`: the connector's former token,
its proof that the connector id it offers is its own.

| Field | Meaning |
|---|---|
| `code` | The pairing code, eight symbols (the relay reads it in any case, with or without a dash or spaces, `O` as `0`, `I` and `L` as `1`) |
| `connector` | The connector id, `d` and sixteen lowercase hexadecimal digits; left out by a connector of an earlier version, which is then given one made from its code |
| `printer_name` | The printer's name as it announces itself, when known; left out otherwise |
| `printer_model` | The printer's model, `H2S`, when known; left out otherwise |

The relay keeps the name and the model without their control, format and direction
characters, trimmed and cut to 64 characters.

| Status | Body | When |
|---|---|---|
| `200` | `{"token": <the token>}` | A paired-printer record names this connector and holds the code's hash: a user has typed the code |
| `404` | `{"error": "not paired"}` | Any other case, the same body whatever was wrong: nobody has typed the code yet, the code was used already, or the connector id is another connector's |

The offer may also be refused, in this order, as a route with a token is: `429` (below)
and `503 {"error": "store unavailable"}`, each as in the table of answers above. It is never
answered `401` or `403 {"error": "unpaired"}`.

Offers are limited to 10 a minute from one address and 60 a minute for the whole relay
(`429` as above). An offer stays on offer for 90 s after its last repeat and fifteen minutes
after its first; the connector repeats it every six seconds until it has a token.

### `POST /printer/connector/sync`

The connector's word on the printer and on the delivery job it holds, and the relay's answer:
the delivery job to act on. The body is the connector's **snapshot** of the printer, with two
keys beside it that only some syncs carry ([example](examples/connector-relay/sync-body.json)):

| Field | Meaning |
|---|---|
| `state` | `idle`, `running`, `paused`, `finished`, `error`, `unrecognised` (the printer's main state is one the connector does not know, or not reported yet) or `unreachable` (no word from the printer) |
| `waiting_for`, `waiting_label`, `at_the_printer` | While the printer waits for a person: what for (a word), its label, and what to do at the printer; else `null` |
| `unrecognised` | What the connector did not recognise in the printer's report, at most 200 characters; else `null` |
| `file`, `job_name` | The name of the printer's current or last print, as the printer reports it (`""` when none) |
| `stage_code`, `stage`, `stage_label` | The printer's stage: its number as the printer sends it, a word, and its label; `null` when not reported |
| `percent`, `remaining_min`, `layer`, `layers` | The print's figures as the printer reports them: percent done, minutes left, the layer and the number of layers (`layer` and `layers` 0 when not reported, the others `null`) |
| `error` | The printer's most severe error, `HMS_XXXX_XXXX_XXXX_XXXX` or `PRINT_ERROR_XXXXXXXX`; else `null` |
| `whole` | `true` once a report carrying the printer's main state has arrived since the connector's connection to the printer began |
| `printer` | `{"model", "name", "serial"}`, each a string or `null` |
| `report_age_s` | Whole seconds since the printer last sent a status document |
| `job_progress` | While the connector holds a delivery job: `{"id", "stage", ...}`, below |
| `hold` | `true` when an idle connector asks the relay to hold the sync until a delivery job arrives (the held wait); left out otherwise |
| `printer_report`, `printer_report_cut` | Sent by a connector that lists `fault_codes`: the printer's `print` object as the connector has merged it from the printer's messages (objects merged key by key at every depth, lists replaced whole), at most 49,152 bytes serialised; when larger, only the keys of the keep list below, with `printer_report_cut` `true`; `printer_report_cut` is `false` when the report is whole ([example](examples/connector-relay/sync-body-report.json)) |
| `watching` | Sent by a connector that lists `print_stop` once the relay has listed it: the print the connector is watching, `{"id": "w" and 16 hexadecimal digits, "job": <the delivery job's id when the print's name carries it> or null}`, or `null` when no print is going or waiting or what the connector knows is not whole and fresh. A new id for each unbroken watch, so the same file printed again is another watch |
| `print_stops_sent` | Sent with `watching`: the id of the print stop the relay gave in its last answer, when the connector sent the printer its stop message for it; else `[]`. The connector names it at every sync in which the relay still gives that print stop; the relay reads the first 20 ids and takes a repeated id as the same fact |
| `print_stop_answers` | Sent with `watching`: the printer's answers to the stop message the connector sent for the print stop the relay gave in its last answer, at every sync in which the relay still gives that print stop ([example](examples/connector-relay/sync-body-stop-answered.json)), `{"id": <that print stop's id>, "sequence_id": <the stop message's sequence_id, or null for a message with none>, "answers": [...]}`; else `null`. Each answer is a message on the printer's report topic whose `print.command` is `"stop"` and that has a `result`, heard after the stop message was published, oldest first, at most five, with the fields `result`, `reason`, `err_code`, `sequence_id` and `is_from_mqtt` that are plain, each text at most 80 characters. The connector passes on every such answer as heard, its own or not; the relay judges which answers its stop message (the answer carries the message's `sequence_id`, or carries none and `is_from_mqtt` `true`) and what it means: a `result` other than `SUCCESS` ends the print stop at once as `not_stopped`, refused by the printer. A sync is due at once when a new answer is heard. The relay reads the first five |
| `removed` | Sent by a connector that lists `remove_files` once the relay has listed it: the names among the answer's `remove` that the connector removed from the printer or found not on it, at every sync for as long as the relay still names them; else `[]`. A removal the printer did not confirm is not listed, so the relay names the file again. The relay takes a name only when it is one it names to this connector |

**The printer's report.** A connector that lists `fault_codes` takes `state` from the
printer's main state alone, every state of it: no fault moves it. It leaves out
`waiting_for`, `waiting_label`, `at_the_printer`, `stage`, `stage_label` and `error`, which
the relay reads from `printer_report`; a relay that does not list `fault_codes` reads each as
`null`. This is the one exception to the rule of [abilities](#every-request): a connector
changes what it sends here without the relay having listed `fault_codes`, since the
connector's code comes from the front server it talks to and so meets an older relay only
when the front server is rolled back. **The keep list**, the keys kept when the report is
cut: `gcode_state`, `stg_cur`, `mc_print_stage`, `mc_print_sub_stage`, `print_error`,
`mc_print_error_code`, `hms`, `mc_percent`, `mc_remaining_time`, `layer_num`,
`total_layer_num`, `gcode_file_prepare_percent`, `subtask_name`, `subtask_id`, `task_id`,
`job_id`, `print_type`, `nozzle_diameter`, `nozzle_type`, `flag3`, `device`, `ams`,
`vt_tray`, `vir_slot`, `command`, `result`, `reason`.

`job_progress.stage` is one of `waiting_for_printer`, `waiting_for_earlier_print`,
`downloading`, `uploading`, `starting` and `start_not_shown`; `downloading` and `uploading`
carry `bytes_sent` and `bytes_total` once bytes have moved (`downloading` is first sent
without them), `starting` carries `start_sent: true` once the start
command went, and `start_not_shown` carries `start_sent` and `waited_s`. A stage the relay
does not know, or one that is not a string, is ignored.

The relay keeps of the snapshot only the fields above (but `whole`, `job_progress`, `hold`
and the printer's report), each text without its control, format and direction characters
and cut to 200 characters, each number only when it is plain, finite and at most 10⁹;
anything else is dropped. The printer's report it reads through its own tables; a value or
a form they do not know is read as not known.

**The answer** ([with a job](examples/connector-relay/sync-answer-job.json),
[without](examples/connector-relay/sync-answer-idle.json)):

| Field | Meaning |
|---|---|
| `job` | The delivery job to act on, or `null` |
| `holds` | `true`: this relay holds an idle sync that asks to be held. A connector holds no sync with a relay that does not say so |
| `stopping` | `true` while the relay stops for a deploy: the connector then waits a short random time before its next sync |
| `printer_messages` | Whether the connector is to send the printer's messages in its telemetry: `true` or `false`; left out means `false`. Given only to a connector whose sync lists the ability `printer_messages` |
| `printer_messages_filter` | Given with `printer_messages` `true`: which of the printer's messages the connector leaves out as unchanged ([the filter](#the-filter-of-the-printers-messages)), `{"ignored_paths": [<key path>, ...], "pass_on_every_s": <seconds>}`; left out means no filter, every message passed on |
| `print_stop` | A print stop ([example](examples/connector-relay/sync-answer-print-stop.json)): `{"id": "s" and 16 hexadecimal digits, "watch": <a watch id> or null, "job": <a delivery job's id> or null}`; given at each sync until the print ends, the print stop lapses or the printer is found not to have stopped, and only to a connector that lists `print_stop`; left out otherwise. The connector sends the printer its stop message at most once for each print stop, only while what it knows of the printer is whole and fresh and it watches a print, and only when the print stop names that watch, or names no watch and the connector's own process started its delivery job under that watch; a print stop of another shape is dropped |
| `remove` | Printed files to remove from the printer ([example](examples/connector-relay/sync-answer-remove.json)): at most 20 names, oldest end first, each the `printer_file` an acknowledgement gave for a delivery job of this pairing that has ended and whose file is not yet reported removed; given only to a connector that lists `remove_files`, and left out when there is none. A delivery job's record is kept a day after its end, so a file not removed within that day is not named again. The connector removes a named file only when the name is of the form it writes and the printer is free (below) |
| `token` | Only for a connector whose token was signed with the relay's previous secret key, or whose token names no pairing (one issued before tokens did): a new token, signed with the current key, which the connector saves and uses from then on |

**The job:**

| Field | Meaning |
|---|---|
| `id` | The delivery job's id, `j` and eight hexadecimal digits |
| `download_path` | Where to fetch the sliced file: `/printer/download/<delivery>/<download>` |
| `filename` | The sliced file's name, ending `.gcode.3mf` |
| `created_at` | When the delivery job was sent, in seconds since 1970 (UTC), a number |
| `size`, `sha256` | The sliced file's size in bytes and its SHA-256, which the connector checks its fetch against |
| `cancel` | `true` once a user has asked to cancel |
| `start_granted` | `true` once the start gate has said yes for this job |
| `start_granted_age_s` | Whole seconds since that yes; only when it was given |
| `previous_start` | Only when the printer's last start was given to another delivery job: `{"id", "filename", "age_s"}`, and `"ended": true` when the relay saw that print finish (its delivery job `done`); left out otherwise, a failed or cancelled earlier job included |
| `print_from` | The filament source to start from ([example](examples/connector-relay/job-print-from.json)): `{"kind": "external"}` or `{"kind": "ams", "unit": <int>, "slot": <int>}`; left out means the external spool. Given only to a connector that lists `filament_sources` |

**The places a start can name**
([filament-source-places.json](examples/connector-relay/filament-source-places.json)), read
by one test in the relay's suite and one in the connector's, so that the two sides cannot
drift: each place, as the job's `print_from` names it, with the start command's `use_ams` and
`ams_mapping` for it. The external spool is `ams_mapping` `[0]` with no AMS used; an AMS unit
0 to 3 with its slot 0 to 3 is `unit * 4 + slot`; a unit 128 to 135, which has one slot,
numbered 0, is the unit's own number. Any other place is refused before the upload: by the
relay at the send, and by the connector, which acknowledges it with
`delivery.filament_source_unnamable`. Just before the start command the connector looks once
in the printer's report for the named AMS tray (`ams.ams[].tray[]`, by their `id`s): only when
it finds that tray with no `tray_type` does it remove the file, start nothing and acknowledge
`delivery.filament_source_empty_at_start`; a tray it does not find starts the print.

**Printed files removed.** The connector removes a file the relay named in `remove` at most
one a tick, and only when the name is exactly of the form it writes
(`<safe name>-j<8 hex>.gcode.3mf`, no folder), what it knows of the printer is whole and
fresh, the printer is idle, finished or in error, no start is unsettled, none of its delivery
jobs is running, and the note of a start does not name that file.

The same job is handed out at every sync until it ends, so a connector restarted in the
middle of a job takes it up again. A held sync is answered when a job is sent to this
printer, when the group unpairs, when the relay stops, or after 55 s with `job` `null`; the
connector waits 75 s for it.

### `POST /printer/connector/jobs/<id>/start`

The start gate: the connector asks whether this process of it may send the start command for
the job's file now. The body is `{"instance": <the connector process's own name>}` (at most
64 characters are kept). The relay writes its yes to the delivery job's record before it
answers, so that a print is never started twice, across restarts of either half.

| Status | Body | When |
|---|---|---|
| `200` | `{"start": true, "outcome": "start"}` ([example](examples/connector-relay/start-gate-answer.json)) | Yes: the first ask, or a repeat by the same process |
| `200` | `{"start": false, "outcome": "cancelled"}` | A user asked to cancel first |
| `200` | `{"start": false, "outcome": "refused"}` | Another connector process holds the yes |
| `404` | `{"error": "unknown job"}` | The relay holds no such job for this connector: final for the connector |
| `400` | `{"error": "the start gate needs the connector process to name itself", "error_report": <delivery.start_without_instance>}` | No `instance` |

### `POST /printer/connector/jobs/<id>/ack`

The acknowledgement: the connector's own part of the delivery job is over, the print started
or the job ended unstarted ([example](examples/connector-relay/ack.json)).

| Field | Meaning |
|---|---|
| `ok` | `true` when the print started |
| `error` | The failure in one line, else `null` |
| `code` | The failure's error code (`delivery.download_failed`, `delivery.printer_busy_at_start` and the others the connector reports), at most 80 characters kept; else `null` |
| `detail` | The evidence, for the log; else `null` |
| `fields` | Only with a failure that has figures: those that fill its sentence (`seconds`, `minutes`, `name`, `percent`, `error`), plain values, others dropped |
| `printer_file` | Sent by a connector that lists `remove_files` to a relay that lists it, once an upload has begun ([example](examples/connector-relay/ack-printer-file.json)): the name the connector wrote on the printer, `<safe name>-j<8 hex>.gcode.3mf`, no folder. The relay keeps it in the delivery job's record exactly as given when it is a text of 1 to 255 characters with no `/`, `\` or control character, else drops it with a line; it holds no copy of the rule that makes the name |

The answer is `200 {"ok": true}`, also to a repeat of an acknowledgement the relay took
already; or `404 {"error": "unknown job"}` when the relay no longer holds the job, final for
the connector.

### `POST /printer/connector/telemetry`

Connector telemetry: short reports the connector makes about itself, which the relay writes
to the log ([example](examples/connector-relay/telemetry-request.json)). The token is optional:
a connector that cannot pair is when telemetry is most needed. With a token, the token must
verify, name the body's `connector` and be the paired connector's; without one, the reports are
written as unproven and only the events allowed before pairing are kept.

| Field | Meaning |
|---|---|
| `connector` | The connector id |
| `boot` | Eight lowercase hexadecimal digits the connector makes at each start of its process |
| `version` | Retired on Sat 2026-12-05 ([old and new together](#old-and-new-together)): sent by a connector of before code ids, `"1.1.0"`; a connector of now leaves it out, and the relay reads it from no one. The code id and build time travel in the `User-Agent` |
| `platform` | `os` (`Windows`, `macOS`, `Linux` or the system's own name), `os_version`, `machine` and `runtime` (`CPython 3.12.7`), each at most 64 characters |
| `reports` | 1 to 50 telemetry reports, in rising `n`; it may be empty when `printer_messages` is not |
| `reports[].n` | The report's number in this `boot`, from 1, at most 10¹² |
| `reports[].at` | When the connector noted it, by its own wall clock, UTC, RFC 3339 to the millisecond |
| `reports[].event` | The event's name |
| `reports[].level` | `info`, `warning` or `error` |
| `reports[].fields` | That event's fields |
| `printer_messages` | Only from a connector that sends the printer's messages: the list below, in rising `seq` |

**Printer messages.** The body's second list, `printer_messages`, beside `reports` and
apart from it, holds every message the printer sent the connector but those
[the filter](#the-filter-of-the-printers-messages) leaves out as unchanged
([example](examples/connector-relay/telemetry-printer-messages.json)). The connector sends
it only to a relay that lists the ability `printer_messages`, only with a token, and only
after a sync answer whose `printer_messages` is `true`. Each entry:

| Field | Meaning |
|---|---|
| `seq` | A count from 1 for this run of the connector (the request's `boot`) of the messages it passed on, in the order heard, rising, at most 10¹²; a message left out as unchanged takes no `seq`, so a gap is a message dropped |
| `at` | When the connector heard it, in the form of a telemetry report's `at` |
| `bytes` | Its length as the printer sent it |
| `unchanged_left_out` | How many messages the connector left out as unchanged since the entry before this one, when any; left out means none |
| `message` | The message, when the printer's payload is a JSON object: that object |
| `raw_base64` | In place of `message`, when the payload is not a JSON object, or is one no request body may hold or the log cannot write whole (holding `NaN`, an infinity or a number past a double's range, or nested deeper than 63 levels, the object counted): its bytes in base64 |
| `access_code_found` | `true` when the connector replaced its access code inside the message by `[access code]`; left out otherwise |

An entry is at most 262,144 bytes as serialised; the connector drops a larger one and counts
it. The relay never cuts and never cleans an entry. It takes them only from a connector
whose token verifies and is the paired connector's; from any other it writes none. The
connector holds the entries it has not been told are taken, at most 8,388,608 bytes, the
oldest dropped first and counted; what it dropped it says in the telemetry event
`printer_messages_dropped` (`count`, `bytes`, `reason`: `memory` or `too_large`). A message
left out as unchanged is not dropped in that sense and is never counted there; the count of
those left out before an entry dropped as too large is carried on to the next entry.

#### The filter of the printer's messages

The printer sends its whole status report about once a second, and while idle it is the
same report again but for a temperature that moves a degree. So the relay tells the
connector, in the sync answer's `printer_messages_filter`
([example](examples/connector-relay/sync-answer-idle.json)), which messages to leave out:

| Field | Meaning |
|---|---|
| `ignored_paths` | The key paths whose change alone does not make a message worth passing on, in the form `make -C delivery printer-messages` prints: keys joined by `.`, with `[]` after a key for any index of a list it holds (`print.device.extruder.info[].temp`). A path names a key and everything under it. At most 64 paths, each at most 200 characters, each key one or more characters with no `.`, `[` or `]` |
| `pass_on_every_s` | At least one message of each kind is passed on every this many seconds, by the connector's own clock, whatever the comparison says: a number from 1 to 3,600 |

A message's **kind** is its top-level keys, each with its `command` when it has one
(`{"print": {"command": "push_status", ...}}` is of the kind `print` `push_status`). The
connector passes a message on unless it is a JSON object and equal, as JSON and with the
ignored paths left out of both, to the last message of the same kind it passed on, and that
one was passed on less than `pass_on_every_s` ago. A message of a kind it has passed on none
of since the filter was given, and a message that is not a JSON object, is passed on. A
message of another kind in between hides no repeat. The entry passed on after messages were
left out says how many in `unchanged_left_out`, and the front server writes it on the
`printer_message` line ([the relay and its caller](relay-caller.md#the-log-1)).

The filter is data, read afresh from each sync answer: the connector holds no list of its
own, and a filter that differs from the last one given starts the comparisons again, as
does an entry dropped from the connector's memory (so no repeat is left out against a
message the relay never had). The connector remembers the last message of at most 64 kinds;
a message of any further kind is passed on. With no filter the connector passes on every
message (with `printer_messages` `false` it sends none at all, as above). A
filter not of this shape (not an object, a list that is not of texts, a path not of the
form, more or longer paths than above, an interval that is not a number from 1 to 3,600) is
read as no filter, and the connector says so once, in the telemetry event `note` of kind
`printer_messages_filter_unread` with `reason`, until a different filter is given.

Everything else the connector does with a message is the same whether it is left out or
not: its own reading of the printer's main state sees every message, and the access code is
replaced in every message passed on.

The events and their fields are printer delivery's list
([its details](../delivery/README-details.md#connector-telemetry), and the fixture file
`delivery/relay/tests/fixtures/telemetry/events.json`, which both halves are tested against).
The relay drops an event it does not know and a field not in its event's row, and counts them
in the log, so a connector that sends a new event breaks nothing. A text field is at most 300
characters, `detail` 1,000 and `trace` 2,000; a number is kept only when plain, finite and at
most 10¹²; one report is at most 2,048 bytes as JSON, which the connector fits before it sends
and the relay fits again.

**The connection check's reports.** The connector's `pair` and `status` run the connection
check and send one telemetry report for each of its steps, the event `connection_checked`,
always with no token (so a `status` beside a paired `run` never proves itself as that
connector), which the relay keeps as an event allowed before pairing
([example](examples/connector-relay/telemetry-connection-checked.json)): `step` (`ports`,
`system`, `tls`, `login`, `first_message`, `file_port`), `outcome` (`ok`, `failed`,
`not_reached`), `reason` (a word), `took_ms`, `system` (`macos`, `windows`, `linux`,
`other`) and `command` (`pair`, `status`), at level `warning`. A step that fails has one of
six codes, each shown with its sentence on the connector's own screen and never sent to a
page: `delivery.check_unreachable`, `delivery.check_system_in_the_way`,
`delivery.check_secure_connection`, `delivery.check_access_code`, `delivery.check_no_message`
and `delivery.check_file_port`, one for each step in that order
([the error report](error-report.md#printer-deliverys)).

**A line of the log file with no event of its own.** Each line the connector writes in its
own log file that no event above names is sent as the event `note`: `kind` (a word, the
line's own name) and that line's fields, cleaned as every field is, at most eight of them,
each a text, a number or a yes or no. The line's text never travels. A `delivery` field must
be a delivery job's id; anything else is counted unknown.

| Status | Body | When |
|---|---|---|
| `200` | `{"accepted_through": <n>}`, with `"printer_messages_through": <seq>` when the request held the list `printer_messages` ([example](examples/connector-relay/telemetry-answer-printer-messages.json)) | Every report of this `boot` up to that `n` is taken (kept, or dropped by the relay's rules); the connector forgets them and sends the rest later. `printer_messages_through` is the highest `seq` of this connector and `boot` that the relay has taken (written, or dropped at the day's ceiling, because the setting is off or because the connector is not the paired one); the connector forgets a printer message only at or below it |
| `400` | `{"error": <what is wrong>}`, or `{"error": "request too large"}` for a body over the request's size below | A body not of this shape; the connector drops that request's reports and counts them, and forgets no printer message |
| `401` | `{"error": "repair"}` | A token that does not verify or names another connector |
| `403` | `{"error": "unpaired"}` | A token whose connector no paired-printer record names |
| `429` | `{"error": "rate limited"}`, with `Retry-After` | A limit below |
| `503` | `{"error": "store unavailable"}` | The store failed while the token was proven |

**Limits.** A connector whose token verifies: 12 requests a minute, 60 telemetry reports
kept a minute (the rest answered by an `accepted_through` that stops before them) and 5,000
a day (the rest of the day's taken and dropped). Without a token, counted for the request's
address: 60 requests a minute, 30 telemetry reports a minute and 1,000 a day; and for the
whole relay, 300 unproven telemetry reports a minute and 10,000 a day. A day is the UTC day
of the front server's clock. A repeat of a request is harmless: the relay skips a report whose
`n` it took already for that connector and `boot`, and a printer message whose `seq` is at or
below the mark it keeps beside it, in its memory, for the same connector and `boot`.

**Sizes.** A telemetry request whose token verifies is at most 1,048,576 bytes, of which
`reports` at most 32,768 bytes and 50 telemetry reports, and `printer_messages` as many as
fit. Any other telemetry request is at most 32,768 bytes. The relay reads the token before
the body: a body stated longer than its limit is refused unread, and one of no stated length
is read to one byte past the limit at most; either is the `400` above. Every other route
takes a body of at most 65,536 bytes (`413` above that).

**Printer messages and the limits.** Printer messages count toward no limit on telemetry
reports, and a telemetry report that waits for the minute's limit holds back no printer
message. One paired connector's printer messages are kept up to 1,073,741,824 bytes in one
UTC day, counted in the relay's memory (so the count starts again when the relay does); past
that they are taken and dropped until the day is out. A request limited by `429` is taken in
no part.

### `GET /printer/connector/ping`

A health check for the connector's `status` command, with the token. It stores nothing. The
answer is `{"ok": true, "waiting": <true until this relay process has heard a sync, a start
gate's ask or an acknowledgement from the connector>, "online": <true while its last snapshot
is fresh>}`.

### `GET /printer/download/<delivery>/<download>`

The fetch of the sliced file, at the job's `download_path`. No token: the unguessable
`<download>`, 32 hexadecimal digits, is its whole authority, and no line of the log holds it.
The answer is `200`, `application/octet-stream`, with `Content-Length` and
`Content-Disposition: attachment` naming the sliced file, while the delivery job has not ended.
A wrong `<download>`, a job that has ended, or a sliced file no longer kept is
`404 {"error": "File not found or expired"}`; the last also fails the delivery job,
unstarted, with `delivery.download_failed`. A fetch is answered
`503 {"error": "store unavailable"}` when the store fails. Fetches are limited to 30 a minute from one
address.

## The connector's code, as served

The front server hands out the connector's file and its code, with no sign-in:
`GET /connector.py` and `GET /connector/penguin_delivery_connector-1.1.0-py3-none-any.whl`
([the page's contract](wizard-front-server.md#the-printer-connectors-file-and-its-code)).
The file's first lines name `uv` 0.8.14 as the lowest version it runs with, and its one
dependency, that wheel at the address written into the file (hosted, the front server's own
address; on one machine, the address the file was downloaded from). At each start the file fetches the
wheel again, then calls

`penguin_delivery_connector.entry.run(address=, script=, home=, fetched=, fetch_error=, argv=)`

([example](examples/connector-relay/connector-entry.json)). This call is frozen in every
file ever downloaded, so every later connector accepts exactly these keyword arguments:
`address` is the server the file came from, `script` the file's path as started, `home` the
settings folder, `fetched` whether this start's fetch of the code succeeded, and
`fetch_error` the last lines of `uv`'s error when it failed, else `None`; `argv` is the
command and its options.

The wheel's file name and metadata carry the version `1.1.0`, a placeholder that never
changes and is never shown or compared: a wheel must carry a version, and every file ever
downloaded names the wheel by this one. New code still reaches each connector at its next
start, since the file fetches the wheel again and the wheel's bytes differ whenever the code
does. The wheel holds two constants its packing writes, in
`penguin_delivery_connector/_code_of.py`:

- `CODE_OF`, the **code id**: the first twelve hexadecimal digits of the SHA-256 of the
  package's files, each name and its bytes in sorted order. It is the same for the same code
  on every machine.
- `BUILD_TIME`, the **build time**: the commit time, in UTC (`2026-12-05T22:03:11Z`), of the
  last commit that changed those files, read from the git history of the folder the front
  server packs at its start; `None` when that history cannot be read (no git, no repository,
  a shallow clone) or the files differ from that commit. It changes only when the code
  does, and is the same on every machine that packs the same commit.

The connector shows both on its start line and in `status` (the build time in its own
computer's time zone, `code fd9f31483dc2, built Sat 2026-12-05 14:03 PST`), sends both in
its `User-Agent`, and its `connector_started` telemetry report carries the code id again as
`code_of`, with `fetched` and `fetch_error`, so a line of the log says whether a connector
runs the code this deploy serves; the front server's `start` line names the code id and build
time it serves.

Since the connector's code comes from the front server it talks to, a connector meets an
older relay only when the front server is rolled back; the rules below still hold, for the
connector whose fetch failed and runs the copy it has.

## Old and new together

A connector of one version meets a relay of another, in both directions, for as long as an
administrator leaves the connector as it is. So:

- A route, a field or a value is never removed or renamed once released, and never changes
  its meaning. A new field has a meaning when it is left out, which is what a sender of an
  earlier version means. A field a sender stops sending is retired as
  [the contracts' rules](README.md#rules) say: it stays in its table, marked retired with
  the day.
- A reader ignores a key it does not know: the relay a snapshot's, the connector an answer's
  or a job's.
- The relay asks nothing of a connector that the connector has not said it can do, and the
  connector does likewise: each new thing has its name among the
  [abilities](#every-request), and is used only once the other side has listed it. (The
  relay's `holds`, older than abilities, works the same way in the sync's answer: a
  connector asks for the held wait only of a relay that says it holds one.) A connector that
  lists no ability, as one started before the relay's deploy, keeps pairing and printing as
  before and is called out of date.

The filter of the printer's messages needs no ability of its own. The relay gives
`printer_messages_filter` only beside `printer_messages`, so only to a connector that lists
`printer_messages`; a connector of before the filter ignores the key it does not know and
passes on every message, as it did; a relay of before the filter gives none, which the
connector reads as no filter; and the entry's `unchanged_left_out` is a key a relay of
before the filter ignores. Every pairing of old and new behaves as one of the two did.

The code id and the build time, which took the version number's place on Sat 2026-12-05,
need no ability either, since they decide nothing:

- **A connector of before code ids against a relay of now.** It sends
  `penguinslicer-connector/1.1.0` and the telemetry field `version`. The relay reads neither:
  its lines and the printer object show the code id and the build time as not known. The
  connector's `connector_started` report still carries its own `code_of`, which that report's
  line shows when it is twelve lowercase hexadecimal digits. It pairs and prints as before.
- **A connector of now against a relay of before code ids** (a front server rolled back, the
  connector's fetch having failed). That relay reads no version from the new `User-Agent`,
  so its lines and the printer object show the version `unknown`, and the telemetry body
  without `version` reads as `unknown` too. Its `connector_started` line still shows the
  report's `code_of`. It pairs and prints as before.

## Tests on each side

Printer delivery's fast suite holds both halves to this file
(`delivery/tests/test_connector_relay_contract.py`): the connector's real run loop and relay
client, paired with the relay and printing one delivery job through it in the same process,
send offers, syncs, a start gate's ask and an acknowledgement of the examples' shapes, and the
relay answers with the examples' shapes; the connector's telemetry sends a request of the
example's shape and the relay takes the example as it stands, as it does the connection
check's report from a connector with no token; and the routes headed in this
file are the routes the relay serves, and no other. The printer messages' examples are read
by each half's own tests (`delivery/relay/tests/test_relay_telemetry.py`,
`delivery/connector/tests/test_connector_printer_messages.py`), and the two halves are run
together on them by `delivery/tests/test_telemetry_together.py`, which also runs the real
relay's filter through the real connector to the count on the log line. Abilities are held across the two halves
by `delivery/tests/test_abilities_together.py` (a connector of now, whose code id and build
time reach the printer object, and one that lists none, against the relay), by the deploys and keys tests with a client that lists none,
and through the front server by `front/tests/test_connector_routes.py`. The relay's reading of
the `User-Agent`, hostile values and a connector of before code ids among them, is
`delivery/relay/tests/test_relay_code_id.py`; the connector's, `test_connector_code_id.py`
beside its other tests. The places a start
can name are read by `delivery/relay/tests/test_relay_printer_reading.py` and
`delivery/connector/tests/test_connector_filament_source.py`.
