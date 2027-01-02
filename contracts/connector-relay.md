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
- [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)
- [Several printers and other Bambu Lab models](#several-printers-and-other-bambu-lab-models)
- [A camera picture](#a-camera-picture)
- [Prusa printers](#prusa-printers)
- [A token of a printer connector that was moved](#a-token-of-a-printer-connector-that-was-moved)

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
  request or answer, which replaces the last. The names are `build_plate`, `camera_picture`, `fault_codes`,
  `filament_sources`, `print_stop`, `printer_messages`, `printer_values`, `remove_files`,
  `several_printers`, `warning_answers`, `prusa_link` and `prusa_models` ([Prusa printers](#prusa-printers)) and the three of
  [a printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)
  (`connection_change`, `connection_value_access_code`, `connection_value_address`), and each
  side lists all fifteen, but that the Python connector lists neither `prusa_link` nor `prusa_models`. `several_printers` is the one ability the relay does not wait for: a
  connector that does not list it is given no delivery job and no printer
  ([several printers](#several-printers-and-other-bambu-lab-models)). The relay keeps the
  list a paired connector sent in its last request heard, in memory, and calls the
  connector out of date in the printer object while the relay lists a name the connector
  did not, `prusa_link` and `prusa_models` apart ([the wizard and the front server](wizard-front-server.md)); a connector not
  heard from since the relay started is not called out of date. The front server passes
  the header through unchanged in both directions.
- **The token.** Pairing gives the connector a token (`POST /printer/connector/pair`), which
  it keeps in its settings and sends as `Authorization: Bearer <token>` on the sync, the
  start gate, the acknowledgement, the ping and the answer for a printer's three values, and
  on telemetry when it has one it may use. The relay finds in it the connector id, the Onshape
  group the connector is paired to and the pairing (`paired`, the pairing's `paired_at`); no
  body names the Onshape group. The connector reads `group` and `paired` from the token's
  claims to know which pairing it holds, and checks no signature.
- **Bodies.** JSON objects, at most 65,536 bytes; the sync's limit grows with the printers it
  names ([the sync body's size](#several-printers-and-other-bambu-lab-models)), and the answer
  for a printer's three values is at most 1,024 bytes. A larger body, on any route, is refused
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
| `429` | `{"error": "Too Many Requests: <n> per 1 minute"}`, with `Retry-After` in whole seconds | The connector's limit for the minute: 120 syncs, and 60 of the start gate, the acknowledgement, the ping and the answer for a printer's three values together, counted for its connector id and Onshape group (for the request's address when the token does not verify) | Waits `Retry-After` (60 s when it is missing or not a number, at most 300) |
| `401` | `{"error": "repair"}` | The token verifies under neither of the relay's secret keys | Forgets the token and shows a new pairing code |
| `503` | `{"error": "store unavailable"}` | The relay's store failed (while the token's pairing is read, or later while the route writes what the request brought); nothing the request brought is lost, since its repeat is answered the same way it would have been | Tries again after its wait |
| `403` | `{"error": "unpaired", "removed": true, "pairing": <the removed pairing's paired_at>}` ([refused-removed.json](examples/connector-relay/refused-removed.json)) | The token is of the pairing a user removed with the printer connector | Acts only on the relay's own JSON body, to a request made with the token it holds now, naming its own pairing: abandons every collected addition, forgets every printer of that pairing and its token, and shows a new pairing code |
| `403` | `{"error": "unpaired"}` | The token verifies, but the Onshape group's printer connector record does not name this pairing with its token collected (any other earlier pairing) | Keeps its token and its printers, and tries again by the one retry policy |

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

The offer of a pairing code ([example](examples/connector-relay/offer-pairing.json)). The
connector shows the code on its screen, a user types it into PenguinSlicer under Add a
printer connector, and the offer made after that collects the token. The offer carries no
token.

| Field | Meaning |
|---|---|
| `code` | The pairing code, eight symbols (the relay reads it in any case, with or without a dash or spaces, `O` as `0`, `I` and `L` as `1`) |
| `connector` | The connector id, `d` and sixteen lowercase hexadecimal digits; left out by a connector of an earlier version, which is then given one made from its code |
| `pairing` | The earlier pairing the connector holds, `{"group", "paired_at"}` read from its token's claims, or `null` when it holds none |
| `printer_name`, `printer_model` | Retired on Thu 2026-12-17: sent by a connector of before several printers; a relay of now ignores both |

| Status | Body | When |
|---|---|---|
| `200` | `{"token", "connector_name", "kept", "earlier_removed"}` ([pair-answer.json](examples/connector-relay/pair-answer.json)) | A printer connector record of an Onshape group names this connector and holds the code's hash: a user has typed the code. `connector_name` is the Onshape group's name for the connector; `kept`, the printer ids `added` for this connector in this Onshape group, which the connector keeps under the new pairing; `earlier_removed`, `true` when the record of the earlier pairing is `removed` with that pairing, and the connector then clears every printer of that pairing and starts empty. Printers neither kept nor cleared stay in the settings file as unknown to PenguinSlicer. An answer without `kept` (a relay of before) keeps every printer |
| `404` | `{"error": "not paired"}` | Any other case, the same body whatever was wrong: nobody has typed the code yet, the code was used already, or the connector id is another connector's |

The offer may also be refused, in this order, as a route with a token is: `429` (below)
and `503 {"error": "store unavailable"}`, each as in the table of answers above. It is never
answered `401` or `403 {"error": "unpaired"}`.

Offers are limited to 10 a minute from one address and 60 a minute for the whole relay
(`429` as above). An offer stays on offer for 90 s after its last repeat and fifteen minutes
after its first; the connector repeats it every six seconds until it has a token.

### `POST /printer/connector/sync`

The connector's word on its printers and on the delivery jobs it holds, and the relay's
answer: the delivery jobs to act on. The body
([example](examples/connector-relay/sync-body-printers.json)) holds, at its top level,
`boot`, `os`, `hold`, `connection_changes`, `checking` and `printers`
([several printers](#several-printers-and-other-bambu-lab-models)); `printers` holds one
entry for each printer the connector holds, at most 10, each the connector's **snapshot** of
that printer with `printer`, the printer's id:

| Field | Meaning |
|---|---|
| `printer` | The printer's id, `p` and sixteen lowercase hexadecimal digits, or `null` for a printer the connector held before several printers, until the relay's `assign` gives it one |
| `state` | `idle`, `running`, `paused`, `finished`, `error`, `unrecognised` (the printer's main state is one the connector does not know, or not reported yet) or `unreachable` (no word from the printer) |
| `waiting_for`, `waiting_label`, `at_the_printer` | While the printer waits for a person: what for (a word), its label, and what to do at the printer; else `null` |
| `unrecognised` | What the connector did not recognise in the printer's report, at most 200 characters; else `null` |
| `file`, `job_name` | The name of the printer's current or last print, as the printer reports it (`""` when none) |
| `stage_code`, `stage`, `stage_label` | The printer's stage: its number as the printer sends it, a word, and its label; `null` when not reported |
| `percent`, `remaining_min`, `layer`, `layers` | The print's figures as the printer reports them: percent done, minutes left, the layer and the number of layers (`layer` and `layers` 0 when not reported, the others `null`) |
| `error` | The printer's most severe error, `HMS_XXXX_XXXX_XXXX_XXXX` or `PRINT_ERROR_XXXXXXXX`; else `null` |
| `whole` | `true` once a report carrying the printer's main state has arrived since the connector's connection to the printer began |
| `model`, `found_by`, `found_age_s` | The printer's model in the relay's short form (`H2S`, `X1 Carbon`), or `null`; how the connector came to the address it uses and how long ago ([a printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)). No sync body holds any character of a serial number or an IP address |
| `report_age_s` | Whole seconds since the printer last sent a status document |
| `job_progress` | While the connector holds a delivery job for this printer: `{"id", "stage", ...}`, below |
| `printer_report`, `printer_report_cut` | Sent by a connector that lists `fault_codes`: the printer's `print` object as the connector has merged it from the printer's messages (objects merged key by key at every depth, lists replaced whole), at most 49,152 bytes serialised; when larger, only the keys of the keep list below, with `printer_report_cut` `true`; `printer_report_cut` is `false` when the report is whole |
| `watching` | Sent by a connector that lists `print_stop` once the relay has listed it: the print the connector is watching, `{"id": "w" and 16 hexadecimal digits, "job": <the delivery job's id when the print's name carries it> or null}`, or `null` when no print is going or waiting or what the connector knows is not whole and fresh. A new id for each unbroken watch, so the same file printed again is another watch |
| `print_stops_sent` | Sent with `watching`: the id of the print stop the relay gave in its last answer, when the connector sent the printer its stop message for it; else `[]`. The connector names it at every sync in which the relay still gives that print stop; the relay reads the first 20 ids and takes a repeated id as the same fact |
| `print_stop_answers` | Sent with `watching`: the printer's answers to the stop message the connector sent for the print stop the relay gave in its last answer, at every sync in which the relay still gives that print stop ([example](examples/connector-relay/sync-body-stop-answered.json)), `{"id": <that print stop's id>, "sequence_id": <the stop message's sequence_id, or null for a message with none>, "answers": [...]}`; else `null`. Each answer is a message on the printer's report topic whose `print.command` is `"stop"` and that has a `result`, heard after the stop message was published, oldest first, at most five, with the fields `result`, `reason`, `err_code`, `sequence_id` and `is_from_mqtt` that are plain, each text at most 80 characters. The connector passes on every such answer as heard, its own or not; the relay judges which answers its stop message (the answer carries the message's `sequence_id`, or carries none and `is_from_mqtt` `true`) and what it means: a `result` other than `SUCCESS` ends the print stop at once as `not_stopped`, refused by the printer. A sync is due at once when a new answer is heard. The relay reads the first five |
| `warning_answers_sent` | Sent by a connector that lists `warning_answers` once the relay has listed it: the id of the warning answer the relay gave in its last answer, when the connector sent the printer its message for it; else `[]`. Named at every sync in which the relay still gives that warning answer; the relay reads the first five ids |
| `warning_answers_held` | Sent with `warning_answers_sent`: the warning answer the relay gave in its last answer, when the connector ended it without a message, as `{"id", "why"}`; else `[]`. It is never sent later. `why`: `not_known` (no recent report from the printer in time), `another_watch`, `not_paused`, `another_pause`, `not_handed_over` (the connection did not take the message), `withdrawn` (the relay's last answer no longer gave it), `stop_sent`, `already_answered` (a message for that pause had gone). A sync is due at once when one is held. The relay lets the pause be answered again after the first six, and after any other word does not |
| `warning_answer_replies` | Sent with `warning_answers_sent`: the printer's replies to the message the connector sent for that warning answer ([example](examples/connector-relay/sync-body-warning-answered.json)), `{"id": <the warning answer's id>, "sequence_id": <the message's>, "answers": [...]}`; else `null`. Each is a message on the printer's report topic whose `print.command` is `ignore` or `resume` and that has a `result`, heard after the message was published, oldest first, at most five, with the plain fields `result`, `reason`, `err_code`, `sequence_id` and `is_from_mqtt`. The relay takes the one that carries the message's `sequence_id`: a `result` other than `SUCCESS` is the printer's refusal. A sync is due at once when a new reply is heard |
| `removed` | Sent by a connector that lists `remove_files` once the relay has listed it: the names among the answer's `remove` that the connector removed from the printer or found not on it, at every sync for as long as the relay still names them; else `[]`. A removal the printer did not confirm is not listed, so the relay names the file again. The relay takes a name only when it is one it names to this connector for this printer |
| `outage`, `followed` | The outage while `state` is `unreachable`, and a followed printer ([a printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)) |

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
`vt_tray`, `vir_slot`, `command`, `result`, `reason`, `fun`, `home_flag`, `aux` (these last
three, from which the relay reads a model's storage card and signing), `ipcam` and `lights_report` (the
camera's address and the lights), `err` and `job_attr` (from
which the relay reads whether a pause can be answered). **`err`** in `printer_report` is the
printer's own mark of a pause, the code after digits that differ at each pause (`405008072`, then
`505008072`; seen from the H2S on Fri 2026-12-18). A command's reply may carry an `err` of another
meaning, so the connector never merges `err` from a message that is not a status report.

`job_progress.stage` is one of `waiting_for_printer`, `waiting_for_earlier_print`,
`downloading`, `uploading`, `starting` and `start_not_shown`; `downloading` and `uploading`
carry `bytes_sent` and `bytes_total` once bytes have moved (`downloading` is first sent
without them), `starting` carries `start_sent: true` once the start
command went, and `start_not_shown` carries `start_sent` and `waited_s`. A stage the relay
does not know, or one that is not a string, is ignored. So is one of the four stages before
the start gate once the relay knows the start was allowed, since a sync may be built before
the connector asks the gate and reach the relay after the yes; `starting` and
`start_not_shown` are taken whether or not that relay gave the yes. This holds per relay
process: a relay knows of a yes it gave, one in the record it took the delivery job up from,
and the start acknowledged or seen at the printer, but while two relays answer at a deploy,
the one holding the delivery job that did not give the yes does not learn of it until then.

The relay keeps of the snapshot only the fields above (but `whole`, `job_progress` and the
printer's report), each text without its control, format and direction characters and cut
to 200 characters, each number only when it is plain, finite and at most 10⁹; anything else
is dropped. The printer's report it reads through its own tables; a value or a form they do
not know is read as not known.

**The answer** ([example](examples/connector-relay/sync-answer-printers.json)). `jobs`,
`connection_changes`, `printers`, `forget`, `connector_name`, `model_marks`, `holds` and
`stopping` are in every answer to a connector that lists `several_printers`; `print_stops`,
`warning_answers`, `remove`, `values_asked`, `pictures_asked`, `assign` and `token` are left out when there is nothing to give:

| Field | Meaning |
|---|---|
| `jobs` | The delivery jobs to act on, one list for every printer of the connector, each a job (below) with `printer`, the printer's id; `[]` when none |
| `connection_changes`, `printers`, `forget`, `assign`, `connector_name`, `model_marks`, `values_asked` | The additions and connection changes, the connector's printers with their names and `printer_family`, the printers to forget, the id for a printer held from before several printers, the connector's name, the marks of the models and the asks for a printer's three values ([several printers](#several-printers-and-other-bambu-lab-models)) |
| `job`, `print_stop`, `connection_change` | Retired on Thu 2026-12-17 as single values, by `jobs`, `print_stops` and `connection_changes`. A connector that does not list `several_printers` is answered `{"job": null, "jobs": [], "holds": true, "stopping": <as below>}` and nothing else ([several printers](#several-printers-and-other-bambu-lab-models)) |
| `holds` | `true`: this relay holds an idle sync that asks to be held. A connector holds no sync with a relay that does not say so |
| `stopping` | `true` while the relay stops for a deploy: the connector then waits a short random time before its next sync |
| `pictures_asked` | The camera pictures to take, given only to a connector that lists `camera_picture` ([a camera picture](#a-camera-picture)) |
| `printer_messages` | Whether the connector is to send the printer's messages in its telemetry: `true` or `false`; left out means `false`. Given only to a connector whose sync lists the ability `printer_messages` |
| `printer_messages_filter` | Given with `printer_messages` `true`: which of the printer's messages the connector leaves out as unchanged ([the filter](#the-filter-of-the-printers-messages)), `{"ignored_paths": [<key path>, ...], "pass_on_every_s": <seconds>}`; left out means no filter, every message passed on |
| `print_stops` | The print stops, each `{"id": "s" and 16 hexadecimal digits, "printer": <the printer's id>, "watch": <a watch id> or null, "job": <a delivery job's id> or null}`; each given at each sync until the print ends, the print stop lapses or the printer is found not to have stopped, and only to a connector that lists `print_stop`; left out when there is none. The connector sends a printer its stop message at most once for each print stop, only while what it knows of that printer is whole and fresh and it watches a print, and only when the print stop names that watch, or names no watch and the connector's own process started its delivery job under that watch; a print stop of another shape is dropped |
| `warning_answers` | The warning answers, given for a printer whose model the relay lists for them (today the H2S), each `{"id": "a" and 16 hexadecimal digits, "printer": <the printer's id>, "watch": <a watch id>, "answer": "try_again" or "ignore", "print_error": <the warning's code, a whole number>, "mark": <the report's err at the pause it is for>}`; at most one for a printer, each given at each sync until its outcome is known, and only to a connector that lists `warning_answers`; left out when there is none. [A warning answer](#a-warning-answer) says what the connector does with it; one of another shape is dropped |
| `remove` | Printed files to remove from the printers: at most 20 `{"printer", "file"}`, oldest end first, each `file` the `printer_file` an acknowledgement gave for a delivery job of this pairing that has ended and whose file is not yet reported removed; given only to a connector that lists `remove_files`, and left out when there is none. A delivery job's record is kept a day after its end, so a file not removed within that day is not named again. The connector removes a named file only when the name is of the form it writes and the printer is free (below) |
| `token` | Only for a connector whose token was signed with the relay's previous secret key, or whose token names no pairing (one issued before tokens did): a new token, signed with the current key, which the connector saves and uses from then on |

#### A warning answer

A user's answer to one warning a paused print waits on. The relay decides which warnings may be
answered and what must come first; the connector acts on what it is given, with these rules:

- It takes each id once, for the life of its process.
- Its `answer` names the message to send, which is not always the button the user pressed: **Ignore and
  continue** on a warning of the set `failing` is given as `try_again`, since the printer goes on with
  such a print on `resume`.
- It reads the printer's report again just before it sends, and sends only when the report is whole
  and younger than 3 seconds, `gcode_state` is `PAUSE`, `print_error` is the answer's `print_error`,
  `err` is its `mark`, and the connector is watching a print under its `watch`. With an older report it
  asks the printer for a whole one and waits up to 5 seconds. In every other case, and when that wait
  ends, the answer is held: it is over, it never goes later, and `warning_answers_held` says why.
- It sends one message for one pause, whatever ids and watches name it. It remembers the pause it last
  sent a message for until a report shows the printer out of it: another `gcode_state`, or another
  `print_error` or `err`. That memory is its process's; what a restart loses, the relay's record
  keeps ([the printer record's `warning_answer`](relay-caller.md#the-paired-printer-record)).
- It never answers a warning of a watch in which it sent the printer a stop. It acts on the
  `print_stops` of a sync's answer before the `warning_answers`.
- Its message is `{"print": {"command": "ignore" or "resume" (for try_again), "err": <print_error as
  decimal text>, "param": "reserve", "job_id": <the report's job_id as text>, "sequence_id": <its
  own>}}`, published once at QoS 0, so that nothing sends it again after a break in the
  connection.

That the H2S takes this message from the network is **believed**, from Bambu Studio and OrcaSlicer; it
was seen to take both commands at its own screen (Fri 2026-12-18).

**The job:**

| Field | Meaning |
|---|---|
| `id` | The delivery job's id, `j` and eight hexadecimal digits, unique across printers |
| `printer` | The id of the printer the job is for |
| `download_path` | Where to fetch the sliced file: `/printer/download/<delivery>/<download>` |
| `filename` | The sliced file's name, ending `.gcode.3mf` |
| `created_at` | When the delivery job was sent, in seconds since 1970 (UTC), a number |
| `size`, `sha256` | The sliced file's size in bytes and its SHA-256, which the connector checks its fetch against |
| `cancel` | `true` once a user has asked to cancel |
| `start_granted` | `true` once the start gate has said yes for this job |
| `start_granted_age_s` | Whole seconds since that yes; only when it was given |
| `previous_start` | Only when the printer's last start was given to another delivery job: `{"id", "filename", "age_s"}`, and `"ended": true` when the relay saw that print finish (its delivery job `done`), which the connector acts on only when `age_s` is 300 or more; left out otherwise, a failed or cancelled earlier job included |
| `print_from` | The filament source to start from ([example](examples/connector-relay/job-print-from.json)): `{"kind": "external"}` or `{"kind": "ams", "unit": <int>, "slot": <int>}`; left out means the external spool. Given only to a connector that lists `filament_sources` |
| `build_plate` | The build plate the plate was sliced for, a word of [the plate configuration](plate-configuration.md#the-build-plate), which the connector writes as the start command's `bed_type`; left out means Textured PEI, `"textured_plate"`. Given only to a connector that lists `build_plate`. A real printer has taken `textured_plate`; that it takes the other five, which Orca writes in the sliced file under the same name, is believed |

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
jobs is running, and the note of a start does not name that file. A file whose removal is not
confirmed is tried again by the retry policy, and one that its own job removed is listed in
`removed` without being tried again.

The same job is handed out at every sync until it ends, so a connector restarted in the
middle of a job takes it up again. A held sync is answered at once for a job sent to any of
its printers, a print stop, a connection change, an addition, a rename, a removal of any of
its printers, an ask for three values, or when the relay stops, and
otherwise after 55 s with `jobs` `[]`; the connector waits 75 s for it.

### `POST /printer/connector/jobs/<id>/start`

The start gate: the connector asks whether this process of it may send the start command for
the job's file now. The body is `{"instance": <the connector process's own name>}` (at most
64 characters are kept). The relay writes its yes to the delivery job's record before it
answers, so that a print is never started twice, across restarts of either half.

| Status | Body | When |
|---|---|---|
| `200` | `{"start": true, "outcome": "start"}` ([example](examples/connector-relay/start-gate-answer.json)) | Yes: the first ask, or a repeat by the same process |
| `200` | `{"start": false, "outcome": "cancelled"}` | A user asked to cancel first |
| `200` | `{"start": false, "outcome": "refused"}` | Another connector process holds the yes; or the job's printer record, read from the store at each ask, is not `added` (its printer was removed, or is being removed) |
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
| `start_answer` | The printer's answer to the start command, as heard, `{"command": "project_file", "result", "reason"}`, each text at most 80 characters; left out when no answer was heard ([example](examples/connector-relay/ack-start-answer.json)). The relay reads it through `model_families.start_refusal`, which gives the code `delivery.start_refused_unverified` for a `result` of `failed` or `fail` (case aside) whose `reason` holds `verif`; that code then ends the delivery job unstarted, in place of the acknowledgement's own, whose `detail` stands. Any other answer leaves the acknowledgement as sent |

Job ids are unique across printers, so the route names no printer. The answer is `200 {"ok": true}`, also to a repeat of an acknowledgement the relay took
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
| `platform` | `os` (`Windows`, `macOS`, `Linux` or the system's own name), `os_version`, `machine` and `runtime` (`CPython 3.12.7`; the printer connector as one executable says `Rust` and its compiler's version, which is how the two are told apart), each at most 64 characters |
| `reports` | 1 to 50 telemetry reports, in rising `n`; it may be empty when `printer_messages` is not |
| `reports[].n` | The report's number in this `boot`, from 1, at most 10¹² |
| `reports[].at` | When the connector noted it, by its own wall clock, UTC, RFC 3339 to the millisecond |
| `reports[].event` | The event's name |
| `reports[].level` | `info`, `warning` or `error` |
| `reports[].fields` | That event's fields; on each of the seven printer events (`printer_probe`, `printer_certificate`, `printer_connecting`, `printer_followed`, `printer_follow_refused`, `connection_change`, `printer_values_given`) also `printer`, the id of the printer it concerns, which the relay keeps only in that form, as the line's own field beside `connector` |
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
| `printer` | The id of the printer that sent it ([example](examples/connector-relay/telemetry-printers.json)) |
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
([example](examples/connector-relay/sync-answer-printers.json)), which messages to leave out:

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

The `trace` of the event `error` is the places in the connector's own code, outermost first, each
`module:function:line`, joined by ` > `. The printer connector as one executable knows one place, and not
its function, so its `trace` is `module:line` (`run_loop:1330`), and its `kind` is `Panic` for a fault
nobody foresaw. The front server keeps a place for Sentry only when the connector's own code has that
function, or for `module:line` that module.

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
| `403` | `{"error": "unpaired"}`, or with `removed` and `pairing` as on [every route with a token](#every-request) | A token whose pairing no printer connector record names with its token collected |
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

### `POST /printer/connector/debug`

**Temporary**, with the next route: the debug mode of
[the camera's calibration](../docs/specs/2026-12-22-printer-camera-design.md#the-debug-mode),
taken out when it ends. Only a printer connector started with `--debug-mode` calls it, about
every 5 seconds, with its token. A front server given no cookie key answers it `404`.

| Body | Answer |
|---|---|
| `{"session", "ends_in_s", "printers"}`, at most 4 kB: `session` is 32 hexadecimal digits, new at each start | `{"key", "run"}`: `key` is the public half of the signing key, 64 hexadecimal digits; `run`, only when a script waits for this connector and session, is `{"run", "printer", "name", "time_limit_s", "script", "signature"}` |
| `{"session", "result"}`, at most 6.5 MB, read only while a script given to this connector has no result: `result` is `{"run", "outcome", "status", "output", "files", "left_out", "seconds", "lights_before", "lights_back"}`, each file `{"name", "data"}` in base64 | `{"taken"}`, false for a script that was not given to it or already has a result |

The signature is Ed25519, in hexadecimal, over the bytes `penguinslicer debug script`, a line
feed, and the JSON list (no spaces, ASCII only) of the connector id, the session, `run`,
`printer`, `name`, `time_limit_s` and `script`. The connector runs nothing whose signature
does not hold.

### `POST /printer/debug`

**Temporary.** The operator's request, from `make -C deploy connector-debug`; no page sends it
and no cookie or token opens it. The header `X-PenguinSlicer-Debug-Signature` holds the
Ed25519 signature over the bytes `penguinslicer debug request`, a line feed and the body as
sent. The body holds `at` (seconds since the epoch, within 120 s of the relay's clock) and
`nonce` (16 to 64 characters, taken once), and `do`: `list`, `send` (`connector`, `session`,
`script`) or `result` (`run`, and `forget` to drop it). Anything not signed so is answered `404`.
Scripts and results are in the relay's memory only, for 15 minutes at most.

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

### A connector version

The printer connector as one executable ([the project](../delivery/connector-rust/README.md)) is
built from one state of its folder, `delivery/connector-rust/`. The files built from it are one
**connector version**:

| File | What it is |
|---|---|
| `mac`, `windows.exe`, `linux` | The program for each system. The Mac's runs on both kinds of Mac |
| `mac.zip` | The Mac's program in a zip, under the name `penguinslicer-connector` |
| `names.json` | `functions`, each `module:function`, and `classes`, its types and the kinds it gives its errors: the names of the source, which the front server keeps when it passes a connector's error to Sentry |
| `version.json` | The build's report of the other five ([example](examples/connector-relay/connector-version.json)): the connector version's **statement** |
| `version.json.minisig` | The owner's signature of the statement, made with minisign; not there until the owner has signed |

`version.json` holds `format` (1), `code`, `built`, `commit` (the whole commit it was built from),
`abilities` (what its programs list, in alphabetical order; left out by a version of before Tue 2026-12-29)
and `files`, the size in bytes and the SHA-256 of each of the other five by its name. In the connector
bucket the files lie under `versions/<code id>-<build time>/`, the build time as `20261229T162011Z`, and
`version.json` is written last, so a connector version without it counts as absent; one that has it is never
written again, but for the signature, which comes later.

**The signature.** A printer connector takes an update, at a start and while it runs, only when all of this
holds, in this order:

1. The answer of `/connector/current` carries the statement and its signature, and one of the public keys built
   into the printer connector (`delivery/connector-rust/public-keys.txt`) verifies the signature over the
   statement's exact bytes. A signature is minisign's with an Ed25519 key, in its prehashed form.
2. The statement names another code id than its own, and a later build time. So no printer connector ever
   goes back to an earlier one. To undo a connector version, its change is undone in a new commit: the
   connector version built of that is another one, with its own build time, even when its code id is one
   that was released before.
3. The file downloaded has the size and the SHA-256 that the statement gives for its system. Only then is it
   started for its trial.

Anything else leaves the running program in its place, with one line on the screen that says why; an earlier
or equal build time at a start says nothing. Nothing outside the signed statement decides anything: the header
below only says when to ask. GitHub's build of `main` attests the statement (`gh attestation verify`), which
the owner's script checks before it signs ([the signing script](../deploy/README.md#signing-a-connector-version)).

**An unsigned connector version** has no `version.json.minisig`. A `version.json` made by the deploy command
of before the signature may hold `earlier`, `{"mac": {"code": …, "built": …}}`, when its `mac` and `mac.zip` are of an earlier
code. What the front server answers for either is in
[the page's contract](wizard-front-server.md#the-printer-connector-as-one-executable).

- **The code id** is the first twelve digits of git's hash of the folder at a commit,
  `git rev-parse <commit>:delivery/connector-rust`. It is another number than the code id of the
  connector's wheel, worked out another way; each says which code runs, and neither decides
  anything at the relay.
- **The build time** is the time of the last commit on the first-parent line that changed the
  folder.
- **Each program carries its mark,** the text `penguinslicer-connector code <code id>`, twice in the
  Mac's. The command `version` prints it as its first line, and `built <build time>` as its second.
- **The trial.** An executable about to be replaced starts the new one with `version --trial` and the options it
  was itself started with. The new one prints those two lines, then `settings read`, `settings not there` or
  `settings not read`, then `PenguinSlicer answered` or `no answer from PenguinSlicer: <reason>`, and ends with
  status 0. It writes nothing, and no line holds anything from the settings. These forms never change. An answer
  counts only with a signature that the new one takes, so a program that could take no later update is never
  put in place. Its first two lines must be the code id and the build time of the signed statement.

The front server offers one connector version
([the page's contract](wizard-front-server.md#the-printer-connector-as-one-executable)). The
executable asks which at each start and takes it when it is signed and newer than the one that runs.

### The update of a connector that runs

The executable also takes a newer program while it runs, once it is idle. The Python connector does
not.

- **The header.** While the front server serves a connector version, it puts on every answer under
  `/printer/`, a refusal and the relay's own `500` included, the header `X-PenguinSlicer-Connector`:
  for each system the code id and the build time of the program it serves, joined by commas, for
  example `linux=3f9a1c2b7e04 2026-12-29T06:02:58Z, mac=2bfa1dff386e 2026-12-29T03:35:19Z,
  windows=3f9a1c2b7e04 2026-12-29T06:02:58Z`. The relay neither writes nor reads it. Its form never
  changes, since connectors already running read it. A reader takes its own system's part, ignores a part it
  does not know, and takes a part of any other form as if it were not there.
- **When it is newer.** Only a program of another code id that is built later than the one that runs is taken: by
  the header, and then by the signed statement. So two front servers,
  one of them of before a deploy, never send a connector back and forth.
- **When it is taken.** At a moment of its own within ten minutes of hearing of it, so that a deploy is not
  followed by every connector's download at once, and only between two syncs, while the connector is paired and nothing
  a restart would cut is under way
  ([what counts](../delivery/connector-rust/README.md#the-update-while-it-runs)). It asks
  `/connector/current`, and holds the program to the signed statement and tries it as at a start. When that answer does not name the program
  of the header, as while two front servers answer, it asks again ten minutes later.
- **What the relay sees.** The `telemetry` report `connector_stopping` with `why` `signal`, then
  `connector_started` and a sync with another `boot` and the new code id, as after any restart. The first
  sync waits up to ten seconds for the printers' first word.
- **Old and new.** A connector of before the header ignores it. Without it, from a front server of before or one
  that serves no connector version, the connector updates only at its start.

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
  connector asks for the held wait only of a relay that says it holds one.) The one
  exception is `several_printers`: a connector that does not list it, as one started before
  the relay's deploy, pairs and is called out of date, but is given no printer and no
  delivery job until it restarts
  ([several printers](#several-printers-and-other-bambu-lab-models)).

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
time reach the printer object, and one that lists none, which pairs, is given no printer and
no job, and is out of date), by the keys tests with a client that lists none,
and through the front server by `front/tests/test_connector_routes.py`. The printer
connector as released before several printers, run against the relay of now across a deploy
and then restarted with the current code on the same home, is
`delivery/tests/test_previous_connector.py`. The relay's reading of
the `User-Agent`, hostile values and a connector of before code ids among them, is
`delivery/relay/tests/test_relay_code_id.py`; the connector's, `test_connector_code_id.py`
beside its other tests. The places a start
can name are read by `delivery/relay/tests/test_relay_printer_reading.py` and
`delivery/connector/tests/test_connector_filament_source.py`.

## A printer that cannot be connected to

Fixed by [the design of Mon 2026-12-07](../docs/specs/2026-12-07-printer-unreachable-design.md)
and [its reference](../docs/specs/2026-12-07-printer-unreachable-reference.md), and built by
both halves ([the build plan](../docs/plans/2026-12-08-printer-unreachable-plan.md)). Its
examples are in [examples/connector-relay/](examples/connector-relay/README.md).

Words used here are the reference's: the **outage**, the **case**, the **try**, the **probe**,
the **search**, **following**, the **serial check**, the **status port** (8883) and the
**file port** (990), a **connection value** and a **connection change**.

**Addresses in what travels.** Every field below that holds an IP address holds it only when
it is a private one (IPv4 10/8, 172.16/12, 192.168/16, 169.254/16 and 127/8; IPv6 `fc00::/7`,
`fe80::/10` and `::1`). An IP address that is not private is sent as the word `public`, which
the page shows as "a public IP address". A host name a user typed at `pair` or on the page
is sent as typed. A hardware address never travels; the log holds a digest of it (below).

| Name | Shape |
|---|---|
| Three abilities | `connection_change` (the connector takes a connection change from a sync answer and reports its result), `connection_value_access_code` and `connection_value_address` (each, the connector takes that connection value). Both halves list all three. The relay gives a connection change only to a connector that lists `connection_change` and the ability of every value it holds. A relay that lists them calls a connector that does not out of date, by the rule of [abilities](#every-request) |
| The printer, in the snapshot | Three keys of each printer's entry, in every state: `model` (the model the printer gave when the connector asked it at its last connection, else the one the relay's `model_marks` give for its serial number's first three characters, in the relay's short form, else `null`), `found_by` (how the connector came to the address it uses: `typed` and `discovered` as `printer_connecting` has them, an addition's address being `typed`, `entered` for a connection change from the page, `searched` for following), `found_age_s` (whole seconds since the connector took the address, for `entered` and `searched`; `null` for `typed` and `discovered`). The printer's name, serial number and address are not in the sync body ([example](examples/connector-relay/sync-body-printers.json)) |
| The connector's run, in the snapshot | `boot`, in every sync: the eight lowercase hexadecimal digits the connector makes at each start of its process, the same as its telemetry body's `boot` |
| The computer's system, in the snapshot | `os`, in every state: the system's name as telemetry's `platform.os` has it (`Windows`, `macOS`, `Linux` or the system's own name), at most 64 characters |
| The outage, in the snapshot | `outage`, an object while `state` is `unreachable`, else `null`; its keys in the table below ([example](examples/connector-relay/sync-body-printers.json), the second printer) |
| A followed printer, in the snapshot | `followed`, in every state: `{"age_s": <whole seconds since the connector moved>}` for 24 hours after the connector followed the printer to a new address, else `null`. The addresses before and after are in the telemetry event `printer_followed` only |
| A connection change, to the connector | An entry of the sync answer's `connection_changes`: `{"id": "c" and 16 lowercase hexadecimal digits, "printer": <the printer's id>, "add": false, "values": {"access_code": <text>, "address": <text>}}`, `values` holding one or both. Given at every sync answer, a held one included, from the moment the relay holds the change until a sync body names its `id`, and only to a connector that lists the abilities above; left out otherwise ([example](examples/connector-relay/sync-answer-connection-change.json), in the single form `connection_change` of before, whose `values` are those of an entry) |
| A held sync answered for a change | A held sync is answered at once for a connection change held for any printer of this connector |
| A connection change, from the connector | An entry of the sync body's `connection_changes`, in every state: `{"id": <the change's id>, "printer": <the printer's id>, "results": {"access_code": <result or null>, "address": <result or null>}, "existing": null}`, with `"other_serial_end": <text>` beside them when the change has one (the page shows it), `results` holding a key for each value the change held, `null` until that value has a result; no entry when the connector names no change. The connector names the `id` in its first sync after it takes the change (results `null`), and in every sync after until each value has a final result and a sync with it has been answered `200`, and in any case for 10 minutes after the last result became final, since during a deploy that sync may be answered by a relay that does not hold the change. Once every result is final the connector forgets the values and keeps the results for those 10 minutes; a change given again under that `id` in that time is named again with its results (the 10 minutes starting again) and never tried again. A relay writes one `connection_change_result_dropped` line for the results of a change it does not hold, and never replaces a final result. A result makes a sync due at once ([example](examples/connector-relay/sync-body-printers.json), whose entry is an addition's) |
| The results of a value | For `access_code`: `applied` (the printer accepted it at a login of its own; the connector wrote it to its settings and connected again with it), `rejected` (the printer refused the login; nothing changed), `pending` (the status port did not open; the connector keeps the access code in memory until its process ends and tries it first at the next try the printer answers, then reports `applied` or `rejected` under the same `id`). For `address`: `applied` (a device there passed the serial check within 15 s; the connector wrote the address to its settings and uses it), `address_silent` (nothing there passed the serial check within 15 s and no certificate was read), `address_other_serial` (a device there completed the secure connection with another serial number, whose last 4 characters are `other_serial_end`). For either, `not_this_printer`: the change names a printer whose serial number is not the one the connector holds for it, and the connector tried nothing. `pending` is the one result that is not final |
| The access code in the connector | From the sync answer that carries it, the connector adds a new access code to the secrets it replaces in everything it passes on (telemetry, printer messages, its log file, its screen), for its whole run, before any try. It never sends it back to the relay in any form |
| The printer's events in telemetry | Five events, each kept from a paired connector only (not before pairing), in the table of events of [printer delivery's details](../delivery/README-details.md#connector-telemetry) and its fixture `events.json` ([example](examples/connector-relay/telemetry-outage-reports.json)): `printer_probe`, `printer_certificate`, `printer_followed`, `printer_follow_refused`, `connection_change`, with the fields in the table below, and `printer` beside them ([telemetry](#post-printerconnectortelemetry)). `printer_connecting`'s `found_by` takes `entered` and `searched` too |

**The outage's keys.** `null` stands for a value not known or not read; an observation whose
tool failed is not read.

| Key | Meaning |
|---|---|
| `case` | `access_code_rejected`, `connected_no_status`, `connector_computer_moved`, `other_device`, `blocked_on_computer`, `printer_not_accepting`, `no_answer` or `not_known`, decided from the last try and the last probe in the reference's order |
| `case_age_s` | Whole seconds since this case began to hold |
| `last_message_age_s` | Whole seconds since the last connection, the last moment a message from the printer reached the connector; `null` when there is none |
| `last_message_from` | `run` (a message arrived in this run), `file` (from the file of the last connection, written by `run` in an earlier run) or `pair` (that file, written by `pair` when the printer answered it); `null` with `last_message_age_s` `null` |
| `tries`, `last_try_age_s`, `last_try_took_s`, `last_reason` | The failed tries of this outage; whole seconds since the last one ended; how long it took, in whole seconds; its reason, one of `printer_connect_failed`'s words (`timeout`, `refused`, `tls`, `access_code`, `no_route`, `name`, `other`) |
| `rejected_age_s` | Whole seconds since the printer last rejected the access code in this outage, or `null` when it did not |
| `ports` | `{"status_port": …, "file_port": …}`, each `open`, `refused`, `silent`, `no_route` or `not_read` |
| `ping`, `ping_ms` | `answered`, `silent` or `not_read`; with `answered`, the round trip in whole milliseconds, else `null` |
| `device` | Which device answers at the address, by its hardware address against the one in the file of the last connection: `printer`, `other`, `none` or `not_read` |
| `computer` | `{"same_network", "same_router"}`: whether the computer's network (address and size) toward the printer is the same as at the last connection, and whether its router's hardware address is the same; each `null` when not read. The computer's own IP addresses are in the telemetry event `printer_probe` only |
| `search` | The last search of this outage, `{"age_s": <whole seconds since it ended>, "addresses": <how many addresses it tried>, "found": <whether the printer was found>}`, or `null` when none has run |

**The figures of the probe and the search,** settled from the reference's proposed ones: a
probe at the outage's first failed try, when the reason of a failed try changes, and every
10 minutes while the outage lasts; a search at 1, 2, 5 and 10 minutes into the outage, then
every 30 minutes, 50 addresses at a time, 1 second each, never on a network of more than
1,022 addresses. A search falls due only while the case is `no_answer`, `other_device`,
`printer_not_accepting` or `connector_computer_moved`; one that comes due while the case is
another waits, and runs as soon as a probe concludes one of those four, once however many
came due meanwhile. Each is a setting of `run` that its help does not show, as every
interval of the connector is.

**The printer's events**: the five above, and `printer_values_given` of
[several printers](#several-printers-and-other-bambu-lab-models). As in every telemetry
report, a field whose value is not known or not read is left out, not sent as `null`; each
carries `printer` beside its fields.

| Event | Level | When | Fields |
|---|---|---|---|
| `printer_probe` | info | Each probe | `case`, `tries`, `last_reason`, `status_port`, `status_port_ms`, `file_port`, `file_port_ms`, `ping`, `ping_ms`, `device`, `device_digest_now`, `device_digest_then`, `address_now`, `address_then`, `same_network`, `same_router`, `router_digest_now`, `router_digest_then`, `other_serial_end`, `search_addresses`, `search_found`, `search_ms`. A digest is the first 12 hexadecimal digits of the SHA-256 of the connector id, a space and the hardware address in lower case, enough to see that it changed and no more |
| `printer_certificate` | info | Each working connection, on each port | `port` (`status`, `file`), `serial_end` (the last 4 characters of the certificate's common name), `issuer` (the issuer's common name, at most 120 characters, with every place it holds the printer's serial number, in any case, replaced by `<serial ending XXXX>`, its last four characters: a whole serial number is never sent; the connector's own log line adds "(reduced: it held the serial number)"), `key_digest` (the first 16 hexadecimal digits of the SHA-256 of the public key in its DER form) |
| `printer_followed` | info | The connector moved to a new address after the serial check passed there | `from`, `to`, `found_by` (`searched`, or `discovered` when an announcement named the address) |
| `printer_follow_refused` | warning | An announced or searched address failed the serial check | `address`, `found_by`, `other_serial_end` (or `null` when no certificate was read) |
| `connection_change` | info | The connector took a change, and each result | `change_id`, `value` (`access_code`, `address`), `result` (a result above, or `taken`). Never the value |
| `printer_values_given` | info | The connector answered an ask for a printer's three values | `ask` (the ask's id). Never a value |

**How a connection is secured.** The note `printer_tls` (event `note`, `kind` `printer_tls`)
is sent for each port once, and again only when it changed: `port` (`status`, `file`),
`tls_version`, `cipher`, `certificate_version` (the X.509 version, 1 to 3) and `key_type`
(`RSA 2048`, `EC P-256`, `Ed25519` or `other`). It names no serial number and no address. The
file port is used only by an upload, so its note comes with the next print.

### The examples, and the tests that hold them

`delivery/tests/test_connector_relay_contract.py` holds the connector of now, its looking at
the network on, to the keys of `sync-body-printers.json` (its change's entry, and the outage
of its second printer), the relay's answer that hands it a change to the values of
`sync-answer-connection-change.json`, and the connector's telemetry and the relay's taking of
it to `telemetry-outage-reports.json`. The relay's reading of an outage is held to
`sync-body-unreachable.json`, a snapshot in the form a connector sent before several printers,
by `delivery/relay/tests/test_relay_outage.py`. `delivery/tests/test_connection_change_together.py`
runs a change through both halves to each result, and
`delivery/tests/test_abilities_together.py` a connector of now against a relay that lists
none of the three abilities.

The examples carry the example values of the design: the printer whose serial number ends in
4F2A at 192.168.1.40 and the computer at 192.168.1.23. No example holds an access code: where
the sync answer carries one, the example holds the text `[access code]`, the mark the
connector puts in place of its access code in what it passes on, and a test that needs a
value makes one up at run time and asserts that it appears nowhere but in that answer.

### Old and new together, for a printer that cannot be connected to

- **A connector of now, a relay of before.** The relay keeps no key it does not list, so it
  drops `boot`, `outage`, `followed`, `os`, `connection_change` and the printer's new keys; it gives
  no connection change, since it lists none of the three abilities. The connector sends the
  new keys without waiting for an ability: a key the relay ignores changes nothing, as the
  printer messages' filter needs no ability either. The page shows what it shows today.
- **A connector of before, a relay of now.** A connector that lists `several_printers` but
  sends no `outage`: the relay reads `unreachable` without one as the case `not_known`, with
  the time of loss by the rule of
  [the relay and its caller](relay-caller.md#a-printer-that-cannot-be-connected-to). One that
  lists none of the three abilities is given no change, and the page's change is refused as
  too old, or ends `too_old` when the connector was not heard from since the relay started.
  A connector without `several_printers` meets the case `connector_needs_restart` instead
  ([several printers](#several-printers-and-other-bambu-lab-models)).
- **A connector of now whose home was written by a connector of before.** There is no file
  of the last connection: `last_message_from` is `null` until the printer next connects, and
  `device` and `computer` are `not_read` and `null`, so the cases that compare with the last
  connection do not hold.

## Several printers and other Bambu Lab models

The shapes of [several printers' contract changes](../docs/specs/2026-12-15-several-printers-design-details.md#contract-changes)
and [other Bambu Lab models' contracts](../docs/specs/2026-12-15-other-bambu-models-design-details.md#what-a-user-sees-contracts),
which the routes above use. The examples are in
[examples/connector-relay/](examples/connector-relay/README.md), each held to its keys by the
table at the end of this section. This is the one release in which old and new are not kept
together for the connector: a connector without `several_printers` meets the case
`connector_needs_restart` ([the relay and its caller](relay-caller.md#several-printers-and-other-bambu-lab-models)).

| Shape | As built |
|---|---|
| Abilities | `several_printers` (this section's sync shapes, the merged reports, the start as the connector's own message, `printer_family` and the printer's id on the connector's reports) and `printer_values` (the connector answers for a printer's three values), each listed by both halves |
| A connector without `several_printers` | Pairs as any connector does. Its syncs are answered `200 {"job": null, "jobs": [], "holds": true, "stopping": <as built>}` (held as any idle sync when it asks to be held), with the line `sync` coded `connector_needs_restart`, and nothing of its snapshot is kept. Its printer reads the case `connector_needs_restart`, a delivery job of it not yet collected ends `failed` `delivery.connector_needs_restart`, and a print going keeps its delivery job `running` until the printer's own word ends it once the connector, restarted with the current code, syncs again. The relay's other routes answer it as built: the start gate and the acknowledgement of an ended job `404 {"error": "unknown job"}`. It keeps its token, its settings file and its printer; restarted, it is given its printer's id by `assign` at its first sync, with no pairing again |
| The pair offer, the answer that gives the token, `403` for a removed pairing | In [`POST /printer/connector/pair`](#post-printerconnectorpair) ([offer-pairing.json](examples/connector-relay/offer-pairing.json), [pair-answer.json](examples/connector-relay/pair-answer.json)) and [the answers every route with a token may give](#every-request) ([refused-removed.json](examples/connector-relay/refused-removed.json)). `pair --fresh` and the former token are gone |
| The sync body | Top level `boot`, `os`, `hold`, `connection_changes`, `checking` and `printers` ([sync-body-printers.json](examples/connector-relay/sync-body-printers.json)). `connection_changes`: one `{"id", "printer", "results", "existing"}` for each change or addition the connector names, with a change's `other_serial_end` beside them when it has one (an addition's never does); an addition's `results` hold `add` with its result word, `existing` the printer id of an `already_added` result, else `null`. `checking`: the printer id of every addition collected and neither reported nor abandoned. `printers`: at most 10 entries, one for each printer the connector holds, each the snapshot of [the sync](#post-printerconnectorsync) with `printer`, the printer's id, or `null` for a printer held from before several printers until `assign`; a printer unknown to PenguinSlicer is listed by its id with the snapshot `unreachable` |
| A printer's entry in the sync body | `printer`, `state`, `unrecognised`, `file`, `job_name`, `stage_code`, `percent`, `remaining_min`, `layer`, `layers`, `whole`, `model`, `found_by`, `found_age_s`, `report_age_s`, `job_progress`, `printer_report`, `printer_report_cut`, `watching`, `print_stops_sent`, `print_stop_answers`, `warning_answers_sent`, `warning_answers_held`, `warning_answer_replies`, `removed`, `outage`, `followed`. `waiting_for`, `waiting_label`, `at_the_printer`, `stage`, `stage_label` and `error` are left out, the relay reading them from `printer_report` ([the printer's report](#post-printerconnectorsync)). The specs gave two keys the name `printer` (the id, and the descriptive object `{model, name, serial}` of before), so the descriptive object is flattened into the entry as `model` (the relay's short form, `H2S`, `X1 Carbon`), `found_by` and `found_age_s`. No sync body holds the printer's name or any character of a serial number or an IP address: `outage` holds no `computer.address_now`, `computer.address_then` or `other_serial_end`, and `followed` is `{"age_s"}` only |
| The sync body's size | 65,536 bytes plus 53,248 for each printer beyond the first, counted for the printers the body names, at most 544,768 (ten printers); a larger body is `413` as on every route. Under the front server's bound of 7,864,321 |
| The sync answer | `jobs`, `print_stops` and `warning_answers` (lists, each item as in [the sync](#post-printerconnectorsync) plus `printer`), `remove` (a list of `{"printer", "file"}`), `connection_changes` (a list of `{"id", "printer", "add", "values"}`; an addition's `add` is `true` and its `values` hold `serial`, `address` and `access_code`), `printers` (`{"printer", "name", "printer_family"}` for each printer `added` to this connector: names for the connector's screen only, never read as a list to forget by), `forget` (printer ids the connector forgets), `assign` (`{"printer": <id>}`, once, for a printer held from before several printers; left out otherwise), `connector_name`, `model_marks`, `values_asked`; `holds`, `stopping`, `printer_messages`, `printer_messages_filter` and `token` as in [the sync](#post-printerconnectorsync) ([sync-answer-printers.json](examples/connector-relay/sync-answer-printers.json)). The connector applies `forget` before any addition of the same answer, and the relay never hands out an addition without every `forget` pending for that connector. An answer that says nothing of the printers (no `printers`) keeps every printer the connector holds |
| An addition's address | `values.address` is an IP address or a host name, or the simulated printer's form `host:mqtt,ftps` (an IPv4 address or host name and its two ports, each 1 to 65535). The relay accepts that form in an addition and a connection change from any front server, since it does not know whether it is hosted. The connector takes the ports only from a PenguinSlicer whose address is not `https`; from a hosted one it uses the host alone |
| `printer_family` | On each entry of the answer's `printers`: `{"standing", "start_address": "sdcard", "store" or null, "upload_folder": <text> or null, "whole_report_every_s", "reports": "whole", "changes" or null}` from the relay's family table, `null` for a cell the table does not know (the P2S's `start_address`, `upload_folder` and `reports`); or `null` whole when the printer's model is not known or no family lists it. The connector holds no family table of its own and reads a `null` cell as not known. The H2S's is `{"standing": "seen", "start_address": "store", "upload_folder": "", "whole_report_every_s": 3, "reports": "whole"}` |
| `model_marks` | An object from a serial number's first three characters to the relay's short form of the model (`{"093": "H2S", "01P": "P1S"}`), from the relay's one table, `printer_reading.SERIAL_PREFIXES`. The connector reports `model` from the printer's answer to the model question, else from these marks; it never sends any part of the serial |
| The three values | `values_asked`, a list of `{"ask", "printer"}` (the ask id `v` and 16 lowercase hexadecimal digits), given only to a connector that lists `printer_values`, at every sync until the ask is answered or its page request ends. The connector answers each once, [below](#post-printerconnectorprinter-values) |
| Telemetry | Each `printer_messages` entry and the fields of each of the seven printer events (`printer_probe`, `printer_certificate`, `printer_connecting`, `printer_followed`, `printer_follow_refused`, `connection_change`, `printer_values_given`) carry `printer`, the printer's id ([telemetry-printers.json](examples/connector-relay/telemetry-printers.json)). The connector replaces each printer's access code in everything it passes on; serial numbers and IP addresses stay in telemetry, the log bucket's exception |
| The acknowledgement | `start_answer` ([the acknowledgement](#post-printerconnectorjobsidack), [ack-start-answer.json](examples/connector-relay/ack-start-answer.json)) |
| The start gate | Reads the printer record from the store at each ask and refuses (`{"start": false, "outcome": "refused"}`) a job on a printer whose record is not `added` |
| The keep list | `fun`, `home_flag`, `aux`, `err` and `job_attr` beside the others ([the printer's report](#post-printerconnectorsync)) |
| The start | The connector's own message on the printer's command topic, its `url` `file:///sdcard/<name>` for `start_address` `sdcard` and `ftp:///<name>` for `store`; its answer passed on as `start_answer` |

### `POST /printer/connector/printer-values`

The connector's answer to an ask for a printer's three values, once for each ask, with its
token: `{"ask", "printer", "values": {"serial", "address", "access_code"}}` read from its
settings file ([printer-values-answer.json](examples/connector-relay/printer-values-answer.json)),
the address of a printer with ports in an addition's form, or `{"ask", "printer", "missing": true}`
for a printer it does not hold
([printer-values-missing.json](examples/connector-relay/printer-values-missing.json)). A body
over 1,024 bytes is `413`, before the token is read.

| Status | Body | When |
|---|---|---|
| `204` | none | An ask this relay holds took the answer |
| `404` | `{"error": "unknown ask"}` | An ask this relay does not hold (answered already, its page request ended, or another relay's): the answer is dropped with the line `printer_values_dropped`, never a value, and the connector does not send it again |

The route's other answers are those of every route with a token. The connector writes no
line of the values and sends the telemetry event `printer_values_given` (`ask`, with
`printer` beside it), never a value. A failed or refused answer is not sent again: the page
offers Try again.

### The examples and their keys

Each example has exactly the keys its row lists, at its top and at each key path the row
lists keys under.

| Example | Keys |
|---|---|
| `connector-relay/offer-pairing.json` | `code`, `connector`, `pairing`, `pairing.group`, `pairing.paired_at` |
| `connector-relay/pair-answer.json` | `token`, `connector_name`, `kept`, `earlier_removed` |
| `connector-relay/refused-removed.json` | `error`, `removed`, `pairing` |
| `connector-relay/sync-body-printers.json` | `boot`, `os`, `hold`, `connection_changes`, `checking`, `printers`, `connection_changes[].id`, `connection_changes[].printer`, `connection_changes[].results`, `connection_changes[].existing`, `printers[].printer`, `printers[].state`, `printers[].unrecognised`, `printers[].file`, `printers[].job_name`, `printers[].stage_code`, `printers[].percent`, `printers[].remaining_min`, `printers[].layer`, `printers[].layers`, `printers[].whole`, `printers[].model`, `printers[].found_by`, `printers[].found_age_s`, `printers[].report_age_s`, `printers[].job_progress`, `printers[].printer_report`, `printers[].printer_report_cut`, `printers[].watching`, `printers[].print_stops_sent`, `printers[].print_stop_answers`, `printers[].warning_answers_sent`, `printers[].warning_answers_held`, `printers[].warning_answer_replies`, `printers[].removed`, `printers[].outage`, `printers[].followed`, `printers[].outage.computer.same_network`, `printers[].outage.computer.same_router`, `printers[].followed.age_s` |
| `connector-relay/sync-answer-printers.json` | `jobs`, `print_stops`, `warning_answers`, `remove`, `connection_changes`, `printers`, `forget`, `assign`, `connector_name`, `model_marks`, `values_asked`, `holds`, `stopping`, `printer_messages`, `printer_messages_filter`, `jobs[].id`, `jobs[].printer`, `jobs[].download_path`, `jobs[].filename`, `jobs[].created_at`, `jobs[].size`, `jobs[].sha256`, `jobs[].cancel`, `jobs[].start_granted`, `print_stops[].id`, `print_stops[].printer`, `print_stops[].watch`, `print_stops[].job`, `warning_answers[].id`, `warning_answers[].printer`, `warning_answers[].watch`, `warning_answers[].answer`, `warning_answers[].print_error`, `warning_answers[].mark`, `remove[].printer`, `remove[].file`, `connection_changes[].id`, `connection_changes[].printer`, `connection_changes[].add`, `connection_changes[].values`, `connection_changes[].values.serial`, `connection_changes[].values.address`, `connection_changes[].values.access_code`, `printers[].printer`, `printers[].name`, `printers[].printer_family`, `printers[].printer_family.standing`, `printers[].printer_family.start_address`, `printers[].printer_family.upload_folder`, `printers[].printer_family.whole_report_every_s`, `printers[].printer_family.reports`, `assign.printer`, `values_asked[].ask`, `values_asked[].printer`, `pictures_asked`, `pictures_asked[].picture`, `pictures_asked[].printer`, `pictures_asked[].camera`, `pictures_asked[].camera.form`, `pictures_asked[].camera.port`, `pictures_asked[].camera.path` |
| `connector-relay/printer-values-answer.json` | `ask`, `printer`, `values`, `values.serial`, `values.address`, `values.access_code` |
| `connector-relay/printer-values-missing.json` | `ask`, `printer`, `missing` |
| `connector-relay/picture-taken.json` | `picture`, `printer`, `taken_s`, `light`, `format`, `data` |
| `connector-relay/picture-failed.json` | `picture`, `printer`, `light`, `failed`, `detail` |
| `connector-relay/telemetry-printers.json` | `connector`, `boot`, `platform`, `reports`, `printer_messages`, `reports[].n`, `reports[].at`, `reports[].event`, `reports[].level`, `reports[].fields`, `reports[].fields.printer`, `reports[].fields.address`, `reports[].fields.attempt`, `printer_messages[].seq`, `printer_messages[].at`, `printer_messages[].bytes`, `printer_messages[].printer`, `printer_messages[].message`, `printer_messages[].raw_base64` |
| `connector-relay/ack-start-answer.json` | `ok`, `error`, `code`, `detail`, `printer_file`, `start_answer`, `start_answer.command`, `start_answer.result`, `start_answer.reason` |

## A camera picture

One picture from a printer's camera, taken when a user asks. The connector opens the camera, keeps
its first complete picture, closes the camera and hands the picture to the relay, which holds it in
memory only ([the relay and its caller](relay-caller.md#camera-pictures)). Each half lists the
ability `camera_picture`. A connector that does not is never asked, and prints as before.

**The ask.** The sync answer's `pictures_asked`, a list, oldest first, of
`{"picture", "printer", "camera": {"form", "port", "path"}}`
([example](examples/connector-relay/sync-answer-printers.json)): `picture` is the picture's id, `i`
and 16 lowercase hexadecimal digits. The relay ends a held sync at once for a new ask, and names the
ask at every sync until it is answered or given up. `form` is `rtsps`, H.264 video over RTSP inside
TLS, the only form there is today. The relay reads the form, port and path from the printer's own
report (`ipcam.rtsp_url`) and never sends the address in it: the connector adds the address it holds
for the printer.

**What the connector does.**

- It takes each `picture` id once in the life of its process, on a thread of its own, one at a time
  for each printer. A sync, a print and a print stop never wait for it.
- It sends the access code only after the camera's certificate names the printer's serial number.
- **The light.** It turns on each chamber light the printer reports `off`, waits until the printer
  reports it on, takes the picture and puts those same lights back. A light that is on, or whose
  state the printer does not report, is left alone. No picture is taken of a printer whose light
  is still being put back until the printer reports it off. A light not put back within five minutes, or
  after eight tries, is left as it is.
- It gives up 15 seconds after it began to open the camera, however much the camera has sent by then.

### `POST /printer/connector/picture`

The connector's answer to an ask, with its token. A body is at most 2,900,000 bytes (`413` above
that, before the token is read).

| Field | Meaning |
|---|---|
| `picture`, `printer` | As in the ask |
| `taken_s` | With a picture: the seconds, on the connector's own steady clock, from its first hearing of the ask to the picture's first byte reaching it. The relay adds them to the moment it gave the ask out ([when a picture was taken](relay-caller.md#when-a-picture-was-taken)) |
| `light` | `as_it_was`, `turned_on`, or `off`: a chamber light reads off and could not be turned on, so the picture may be dark |
| `format` | With a picture: `h264`, one complete picture as an Annex B byte stream that begins with its parameter sets, or `jpeg` |
| `data` | With a picture: its bytes in base64, at most 2,000,000 bytes before it |
| `failed` | Without a picture, one of the words below; `detail` beside it, at most 300 characters, holds no address, serial number or access code |

| `failed` | Meaning |
|---|---|
| `camera_off` | The printer refused the connection to its camera, or ended it before it was secure |
| `not_reached` | Nothing answered at the camera's port |
| `login_refused` | The camera refused the access code |
| `other_serial` | The camera's certificate does not name this printer's serial number |
| `no_picture` | No complete picture came in time, or the camera ended the connection |
| `too_large` | The picture is over the limit |
| `unknown_format` | The camera's video is not H.264, or the ask names a form this connector does not know |
| `not_held` | The connector does not hold this printer |
| `stopped` | The connector is stopping |
| `fault` | Anything else |

Examples: [picture-taken.json](examples/connector-relay/picture-taken.json),
[picture-failed.json](examples/connector-relay/picture-failed.json).

| Status | Body | When |
|---|---|---|
| `204` | none | The relay took it, or had taken it before: a repeat is harmless |
| `400` | `{"error": <what is wrong>}` | A body not of this shape; the ask ends as `fault` when the body names it |
| `404` | `{"error": "unknown picture"}` | An ask this relay does not hold; the connector does not send it again |

The route's other answers are those of every route with a token. The connector sends an answer that
got through to nobody twice more, then drops it. Its log file's line, sent as the event `note`, says
what came of each ask (`picture_taken`, `picture_not_taken`), never the picture.

## Prusa printers

Fixed by [the design of Prusa printers](../docs/specs/2026-12-29-prusa-printers-design.md) and
[its details](../docs/specs/2026-12-29-prusa-printers-design-details.md), which hold the table of old and new
together and what PrusaLink answers, and by
[the design of more Prusa models](../docs/specs/2026-12-29-prusa-filaments-and-models-models.md), for those with
PrusaLink in their own firmware. Only the Rust connector serves a Prusa. Everything not named here is as for a
Bambu Lab printer. Examples: [sync-body-prusa.json](examples/connector-relay/sync-body-prusa.json),
[sync-answer-prusa.json](examples/connector-relay/sync-answer-prusa.json),
[printer-values-answer-prusa.json](examples/connector-relay/printer-values-answer-prusa.json),
[telemetry-prusa.json](examples/connector-relay/telemetry-prusa.json) and
[ack-start-refused-prusa.json](examples/connector-relay/ack-start-refused-prusa.json).

| Shape | For a Prusa |
|---|---|
| The ability `prusa_link` | The thirteenth name, listed by the relay and by the Rust connector, never by the Python one. Each side uses everything in this section only with a side that lists it. The relay does not count it when it says whether a connector is out of date |
| The ability `prusa_models` | The fourteenth name: every Prusa with its own PrusaLink, beside the MK3S+. A connector that lists only `prusa_link` is given an MK3S+ as before and nothing of another, as a connector without `prusa_link` is given nothing of any. The relay does not count it when it says whether a connector is out of date |
| `model` on an addition | The model the person chose, in the short form (`MK4S`), only to a connector that lists `prusa_models`. With it any PrusaLink is taken, whichever model was chosen, and what it says of itself goes back in `version`. Left out (a relay of before): an MK3S+, whose PrusaLink must say type `I3MK3S` |
| `kind` | `"prusa"` on a printer's entry in the sync body, on an entry of the answer's `printers` and on an addition. Left out: a Bambu Lab printer. A kind the reader does not know: the entry is left alone, with one line `printer_kind_unknown` in the log |
| To a connector that does not list `prusa_link` | Nothing of a Prusa, in any list of the sync answer (`jobs`, `print_stops`, `remove`, `connection_changes`, `printers`, `forget`, `values_asked`), and nothing that waits for one keeps its sync from being held |
| To a relay that does not list `prusa_link` | No entry of a Prusa in `printers`, no result and no `checking` of one, no message in telemetry. The connector keeps the printer and its results, and names them once the relay lists the ability |
| The settling of a removal, and the check of what a new pairing kept | For a Prusa, only by a sync that lists `prusa_link` |
| A Prusa's values | `address` (an IP address or a host name, with `:<port>` when it is not 80; the port from a PenguinSlicer whose address is `https` too), `username`, `password`. No serial number. A connection change holds one or more of them, and those it does not hold stay |
| A change's `results` | A key for each value it held: `applied`, `rejected` (`username` and `password` together: PrusaLink refused them), `pending`, `address_silent`, `address_other_serial`, `not_prusalink` |
| An addition's result | `applied`, `rejected`, `address_silent`, `already_added` (the serial number PrusaLink tells is one this connector holds), and four new ones: `not_prusalink` (something else answered), `other_model` (an addition without `model`, or a connector without `prusa_models`: the type is not `I3MK3S`), `printer_not_told` (PrusaLink has not read its printer: it has no serial number or type yet), `prusalink_too_old` (no upload by `PUT`). With `applied`, `serial_end`: the last 4 characters of the serial number, upper case, which the relay writes into the printer record. `version`: PrusaLink's answer to `GET /api/version` without `hostname`, when it gave one. `detail`: with `address_silent` or `not_prusalink`, why, in the connector's words |
| The addition's time | 15 seconds, as today |
| `printer_family` | `{"standing", "start_address": null, "upload_folder": null, "whole_report_every_s": null, "reports": "prusalink"}`. No key is new; `prusalink` is a new word of `reports` |
| `printer_report` | `{"version": <that of GET /api/version>, "status": <the answer of GET /api/v1/status>, "job": <that of GET /api/v1/job, or null>, "nozzle_diameter": <number or null>}`, as heard, without `name`, `hostname` and `serial` anywhere. `null` until PrusaLink answered |
| A printer's entry | `model` the one of its addition, in the short form, which the relay does not read: it goes by its record; `layer` and `layers` 0; `stage_code` `null`; `whole` `true` with a report; `percent` whole; `remaining_min` rounded up to whole minutes. `state` by [the table of states](../docs/specs/2026-12-29-prusa-printers-design-details.md#the-printer-connector) |
| `outage` | The keys there are. `ports.status_port` is PrusaLink's port, `ports.file_port` is `not_read`. One new case, `prusalink_without_printer`: PrusaLink answers and its printer does not |
| `jobs` | As they are: `filename`, `size` and `sha256` are the sliced file's. The connector takes `Metadata/plate_1.gcode` out of it and sends that, named `<the filename without .gcode.3mf>-<job id>.gcode` |
| `remove` | The names ending in `.gcode` that the connector gave |
| The acknowledgement | `start_answer` is `{"command": "prusalink_start", "result": <the status PrusaLink answered, as text>, "reason": <its title or text>}`. A start refused is `delivery.start_refused`; an upload refused `delivery.upload_failed`, the status in the `detail` |
| `print_stop_answers` | `sequence_id` `null`, and `answers` one `{"result": "SUCCESS" or "FAIL", "reason": <the status PrusaLink answered, and its text>}` for each answer to the stop |
| `printer_messages` | `{"prusalink": {"method", "path", "status", "body"}}`: one of PrusaLink's answers, those to the upload, the start and the stop too. Of an upload `status` is `null` when none came, and `upload` has `bytes`, `bytes_sent`, `took_ms` and `broke` (how the connection ended, or `null`). After a refused upload the connector asks `GET /api/v1/storage` and passes that on. Never a request, an `Authorization` header or a challenge. The filter's ignored paths begin `prusalink.` |
| The answer for a printer's values | `values` holds `address`, `username` and `password`, 1,024 bytes as today |
| `warning_answers`, `pictures_asked` | Never given for a Prusa |
| A connector version's `version.json` | `abilities`, written by `pack.py` from the source the programs were built from. Left out: the version is read as lacking `prusa_link`. A system in `earlier` counts as lacking it too |

## A token of a printer connector that was moved

A user can move a printer connector to another of their configurations
([Moving a printer connector](relay-caller.md#moving-a-printer-connector)). No shape on the wire is
new for it, and no printer connector changes.

A token names its printer connector, its configuration (`group`) and its pairing (`paired`). When the
printer connector was moved, the record the token names is `moved` and says where the printer connector went; the
relay follows it, through several moves when there were several and never the same record twice, to the first record that is not
`moved`. Only that record is compared with the token's pairing: when it is `paired` with that pairing, the request is
served in its configuration. The same reading holds on every route of the connector, and for the earlier
`pairing` an offer names. A token that names no pairing is followed in the same way, and the new one it is given names
one. The sync's answer then carries `token`, one that names the configuration the
printer connector is in, as it does for a token signed with the previous key; the printer connector saves
it and uses it from its next request. A sync held while the move is made is ended for it. A printer connector that was off at the move is served in the same way
when it comes back. One removed after the move is answered
`403` `{"error": "unpaired", "removed": true, "pairing"}` whichever of its tokens it holds, since the pairing is the same.

A request that meets a move not yet made whole is served once the relay has made its first steps; when the relay's
store does not take them it is answered `503` `{"error": "store unavailable"}`, which the printer connector repeats
after its wait, and never a bare `403`.
