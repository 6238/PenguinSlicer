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
- [Old and new together](#old-and-new-together)
- [Tests on each side](#tests-on-each-side)

## Every request

- **Where.** The connector joins the front server's address it was given (its settings'
  `backend_url`) with the paths below. Every request goes over HTTPS: outside the relay's
  development mode (`RelaySettings.dev`), a request that reached it over plain HTTP is
  answered `403 {"error": "HTTPS required"}`, the fetch of a sliced file apart.
- **Who.** Every request carries `User-Agent: penguinslicer-connector/<version>`, the
  connector's version (`1.1.0` as built). The relay reads the version from it, and also from
  `penguincam-printer/<version>`, the name of the first attempt; any other value is the
  version `unknown`.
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
| `403` | `{"error": "HTTPS required"}` | Plain HTTP outside development mode | A failure: backs off and tries again |
| `403` | `{"error": "outdated", "version": <the connector's>, "oldest": <the oldest taken>}` | The connector's version is below the relay's `oldest_connector_version` (unset as built: none is refused); a version that cannot be read is not refused | Says so on its screen, backs off and tries again |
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

The offer may also be refused, in this order, as a route with a token is: `429` (below),
`403 {"error": "HTTPS required"}`, `403 {"error": "outdated", ...}` and
`503 {"error": "store unavailable"}`, each as in the table of answers above. It is never
answered `401` or `403 {"error": "unpaired"}`.

Offers are limited to 10 a minute from one address and 60 a minute for the whole relay
(`429` as above). An offer stays on offer for 90 s after its last repeat and fifteen minutes
after its first; the connector repeats it every thirty seconds until it has a token.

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

`job_progress.stage` is one of `waiting_for_printer`, `waiting_for_earlier_print`,
`downloading`, `uploading`, `starting` and `start_not_shown`; `downloading` and `uploading`
carry `bytes_sent` and `bytes_total` once bytes have moved (`downloading` is first sent
without them), `starting` carries `start_sent: true` once the start
command went, and `start_not_shown` carries `start_sent` and `waited_s`. A stage the relay
does not know, or one that is not a string, is ignored.

The relay keeps of the snapshot only the fields above (but `whole`, `job_progress` and
`hold`), each text without its control, format and direction characters and cut to 200
characters, each number only when it is plain, finite and at most 10⁹; anything else is
dropped.

**The answer** ([with a job](examples/connector-relay/sync-answer-job.json),
[without](examples/connector-relay/sync-answer-idle.json)):

| Field | Meaning |
|---|---|
| `job` | The delivery job to act on, or `null` |
| `holds` | `true`: this relay holds an idle sync that asks to be held. A connector holds no sync with a relay that does not say so |
| `stopping` | `true` while the relay stops for a deploy: the connector then waits a short random time before its next sync |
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

The answer is `200 {"ok": true}`, also to a repeat of an acknowledgement the relay took
already; or `404 {"error": "unknown job"}` when the relay no longer holds the job, final for
the connector.

### `POST /printer/connector/telemetry`

Connector telemetry: short reports the connector makes about itself, which the relay writes
to the log ([example](examples/connector-relay/telemetry-request.json)). The token is optional:
a connector that cannot pair is when telemetry is most needed. With a token, the token must
verify, name the body's `connector` and be the paired connector's; without one, the reports are
written as unproven and only the events allowed before pairing are kept. Telemetry is not
refused for an outdated connector.

| Field | Meaning |
|---|---|
| `connector` | The connector id |
| `boot` | Eight lowercase hexadecimal digits the connector makes at each start of its process |
| `version` | The connector's version, at most 32 characters |
| `platform` | `os` (`Windows`, `macOS`, `Linux` or the system's own name), `os_version`, `machine` and `runtime` (`CPython 3.12.7`), each at most 64 characters |
| `reports` | 1 to 50 telemetry reports, in rising `n` |
| `reports[].n` | The report's number in this `boot`, from 1, at most 10¹² |
| `reports[].at` | When the connector noted it, by its own wall clock, UTC, RFC 3339 to the millisecond |
| `reports[].event` | The event's name |
| `reports[].level` | `info`, `warning` or `error` |
| `reports[].fields` | That event's fields |

The events and their fields are printer delivery's list
([its details](../delivery/README-details.md#connector-telemetry), and the fixture file
`delivery/relay/tests/fixtures/telemetry/events.json`, which both halves are tested against).
The relay drops an event it does not know and a field not in its event's row, and counts them
in the log, so a connector that sends a new event breaks nothing. A text field is at most 300
characters, `detail` 1,000 and `trace` 2,000; a number is kept only when plain, finite and at
most 10¹²; one report is at most 2,048 bytes as JSON, which the connector fits before it sends
and the relay fits again.

| Status | Body | When |
|---|---|---|
| `200` | `{"accepted_through": <n>}` | Every report of this `boot` up to that `n` is taken (kept, or dropped by the relay's rules); the connector forgets them and sends the rest later |
| `400` | `{"error": <what is wrong>}`, or `{"error": "request too large"}` from 32,769 to 65,536 bytes (above that, the `413` of every route) | A body not of this shape; the connector drops that request's reports and counts them |
| `401` | `{"error": "repair"}` | A token that does not verify or names another connector |
| `403` | `{"error": "unpaired"}` | A token whose connector no paired-printer record names |
| `403` | `{"error": "HTTPS required"}` | Plain HTTP outside development mode |
| `429` | `{"error": "rate limited"}`, with `Retry-After` | A limit below |
| `503` | `{"error": "store unavailable"}` | The store failed while the token was proven |

**Limits.** A connector whose token verifies: 12 requests a minute, 60 telemetry reports
kept a minute (the rest answered by an `accepted_through` that stops before them) and 5,000
a day (the rest of the day's taken and dropped). Without a token, counted for the request's
address: 60 requests a minute, 30 telemetry reports a minute and 1,000 a day; and for the
whole relay, 300 unproven telemetry reports a minute and 10,000 a day. A day is the UTC day
of the front server's clock. A repeat of a request is harmless: the relay skips a report whose
`n` it took already for that connector and `boot`.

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

## Old and new together

A connector of one version meets a relay of another, in both directions, for as long as an
administrator leaves the connector as it is. So:

- A route, a field or a value is never removed or renamed once released, and never changes
  its meaning. A new field has a meaning when it is left out, which is what a sender of an
  earlier version means.
- A reader ignores a key it does not know: the relay a snapshot's, the connector an answer's
  or a job's.
- The relay asks nothing of a connector that the connector has not said it can do, and the
  connector does likewise (the relay's `holds` is the one example as built: a connector asks
  for the held wait only of a relay that says it holds one).

## Tests on each side

Printer delivery's fast suite holds both halves to this file
(`delivery/tests/test_connector_relay_contract.py`): the connector's real run loop and relay
client, paired with the relay and printing one delivery job through it in the same process,
send offers, syncs, a start gate's ask and an acknowledgement of the examples' shapes, and the
relay answers with the examples' shapes; the connector's telemetry sends a request of the
example's shape and the relay takes the example as it stands; and the routes headed in this
file are the routes the relay serves, and no other.
