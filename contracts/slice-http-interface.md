# The slice service's HTTP interface

The requests the front server makes of the slice service, and every answer. The front server
is the slice service's only caller: hosted, over Railway's private network; on one machine,
over the loopback address ([the architecture](../docs/architecture.md#the-shape)). The
shapes that travel in these requests are the data contracts:
[the plate configuration](plate-configuration.md), [the sliced file](sliced-file.md),
[the table of settings](settings-table.md), [the error report](error-report.md) and
[the progress report](progress-report.md).

*Built in phase 2.* This contract is the interface of phase 2, and the slice service answers
all of it: the user key on every request marked "yes", `POST /parts`, `POST /slices` with the
plate configuration in its phase 2 form, with the repeat and the replacement of
[Repeat and replacement](#post-slices--submit-a-plate-configuration), `ahead` in a waiting
slice job's report, `GET`, `events`, `file`, `summary` and `DELETE` of one slice job,
`GET /settings-table`, `GET /slices`, `DELETE /slices/<job>/file`, `GET /log`,
`slice.output_too_large` and `slice.stopping`
([The HTTP interface](../slice/README-details.md#the-http-interface) in the slice
service's details file). *Phase 3 added, built:* `GET /health`, the field `version` of the
lines `slice_service_started` and `slice_service_load`, and a stop that does not wait for its
lines to be gathered when the stop's own bound is set ([Gathered before it exits](#gathered-before-it-exits)).
*Added Thu 2026-12-17, built:* `GET /health` answering `503` until the start-up slice has
sliced ([The health route](#the-health-route)).
*Stage 1 of the plan before other Onshape groups added, built:* the table of settings in format 2
and the four requests of [The wider catalog and profiles](#the-wider-catalog-and-profiles), with
their three codes.
The slice service's builder and the front
server's builder both build to this file; neither settles a name or a shape of it alone. A
change to it changes this file, its examples in [examples/slice-http/](examples/slice-http/)
and both components' tests in one commit ([the contracts' rules](README.md#rules)).

## Contents

- [The requests at a glance](#the-requests-at-a-glance)
- [Rules for every request](#rules-for-every-request)
- [Parts](#parts)
- [Slice jobs](#slice-jobs)
- [The sliced file](#the-sliced-file)
- [The table of settings](#the-table-of-settings)
- [The log](#the-log)
- [The record of a group](#the-record-of-a-group)
- [The health route](#the-health-route)
- [Error codes](#error-codes)
- [Examples](#examples)

## The requests at a glance

| Method | Path | For | User key |
|---|---|---|---|
| `POST` | `/parts?units=mm` or `?units=in` | Upload one part, to be checked and kept in the part store | yes |
| `POST` | `/slices` | Submit a plate configuration | yes |
| `GET` | `/slices` | Every slice job the slice service process knows, for a front server that has just started | no |
| `GET` | `/slices/<job>` | A slice job's latest progress report | yes |
| `GET` | `/slices/<job>/events` | A slice job's progress stream | yes |
| `GET` | `/slices/<job>/file` | The sliced file of a done slice job | yes |
| `GET` | `/slices/<job>/summary` | The sliced file's summary | yes |
| `DELETE` | `/slices/<job>/file` | The front server has stored the sliced file; the slice service deletes its own copy | yes |
| `DELETE` | `/slices/<job>` | Cancel a slice job: kept as built, and sent by no component of PenguinSlicer | yes |
| `GET` | `/settings-table` | The table of settings, with the profile catalog's names; `?format=2` the table in format 2 ([The wider catalog and profiles](#the-wider-catalog-and-profiles)) | no |
| `POST` | `/catalog/entries` | The catalog's entries for one configuration ([The wider catalog and profiles](#the-wider-catalog-and-profiles)) | no |
| `GET` | `/catalog/offered` | Every offered catalog filament, for Add a filament | no |
| `GET` | `/filament-values?alias=&printer=&nozzle_flow=` | One catalog filament's values for one printer type and nozzle | no |
| `POST` | `/profiles/check` | The one check of profiles' changes | no |
| `GET` | `/log?after=<n>` | The log lines written after line `n` | no |
| `GET` | `/health` | Phase 3: Railway's health check; answers with the version once the start-up slice has sliced, `503` with its state before | no |

Any other path answers `404` `slice.bad_request`, and a method a path does not take `405`
`slice.bad_request`, as built.

## Rules for every request

**The user key.** A request marked "yes" above carries the header `X-Penguin-User-Key`: the
signed-in user's Onshape id, which the front server takes from the cookie and from nowhere
else. The slice service compares user keys and never interprets them. A part is kept, and a
slice job held, under the user key that sent it. A request marked "yes" without the header, or
with an empty one, is answered `400` `slice.no_user_key`, which is a fault of the front
server's. A request about a slice job of another user key is answered exactly as one about an
unknown slice job, `404` `slice.unknown_job`, and logged as a refusal, so that nobody learns
that the slice job exists. The four requests marked "no" answer for the whole slice service
and ignore the header.

**Answers.** A successful answer is a JSON object (`Content-Type: application/json`), except
the sliced file, the progress stream and a compressed table of settings. Every failure is an
[error report](error-report.md) as the whole JSON body, with the status the tables below give,
but the health route's `503` ([The health route](#the-health-route)).
Every answer carries `Cache-Control: no-store`.

**Times and ids.** A time is a string in UTC, RFC 3339, to the second
(`2026-11-27T22:14:05Z`), except the `time` of a log line, which is to the millisecond
([The log](#the-log)). A slice job's id (`job`) is the slice service's, an opaque string of
1 to 64 letters, digits, `-` and `_`, made at random (as built, `j` and 16 hexadecimal
characters), so that a restarted process never gives an id an earlier process gave: the front
server keeps a sliced file under its slice job's id after the process that made it has gone.

**One process.** A slice service process holds its slice jobs in its memory. A restarted
process knows none of the slice jobs of the process before it, and answers them
`slice.unknown_job`.

**While stopping.** From the moment the slice service is asked to stop, `POST /slices`
answers `503` `slice.stopping` (except a repeat of a remembered submission, which is answered
with its slice job, and a body that cannot be read as JSON at all — a multipart form (`400`,
whatever its size), a body over the size cap (`413`) or one that is not JSON, nested too
deep to read included (`400`), looked at in that order — which is refused
`slice.bad_plate_configuration` as at any other time, since the body is read before the
repeat is looked for); every other request is answered as usual until the process exits
([the slice service's details, "Asked to stop"](../slice/README-details.md#asked-to-stop)).
Once its sliced files are collected, a stopping slice service on one machine goes on
answering, in the same way, until its log lines have been gathered, for at most 10 seconds;
hosted, where its stop has a bound of its own, it exits without that wait
([Gathered before it exits](#gathered-before-it-exits)).

**Old and new versions together.** From phase 3 the front server and the slice service are
deployed apart, so a change to this contract may only add: a new request, a new optional query
parameter or header with a meaning when it is left out, a new field of an answer, a new error
code. Removing or renaming a request, a field or a code, or changing a meaning, is forbidden
while a previous front server or slice service may meet it
([Old and new versions together](../docs/architecture.md#old-and-new-versions-together)).

## Parts

### `POST /parts?units=` — upload one part

**Request.** The query parameter `units`, `mm` or `in`: the part's units label. The body is
the part's binary STL, exactly as the browser read it, with `Content-Type:
application/octet-stream` and a `Content-Length`. The front server passes the page's upload
through in pieces with the user key ([`POST /api/parts`](wizard-front-server.md#post-apiparts--upload-one-part)).

**Answers.**

| Status | When | Body |
|---|---|---|
| `201` | The part passes the checks and is kept in the part store | The part's record |
| `413` | A `Content-Length` over 7,864,320 bytes (`MAX_PART_BYTES`), refused before the body is read; or more than 157,284 triangles (`MAX_PART_TRIANGLES`) | `slice.part_too_detailed`, exactly [examples/error-report-part-over-size.json](examples/error-report-part-over-size.json) for the first case |
| `422` | A check refuses the part | `slice.part_unreadable`, `slice.part_not_binary`, `slice.part_too_small`, `slice.part_no_volume`, `slice.part_too_large` (against the largest printer of the profile catalog) |
| `400` | No units label, or one that is neither `mm` nor `in` | `slice.bad_units` |
| `400` | No `Content-Length` | `slice.bad_request` |
| `400` | No user key | `slice.no_user_key` |
| `500` | The part store cannot be written (a full disk, for one) | `slice.scratch_unwritable` |

**The part's record** is the object of [`POST /api/parts`](wizard-front-server.md#post-apiparts--upload-one-part),
which the front server passes to the page unchanged: `sha256` (64 lowercase hexadecimal
characters), `units` (the label it was kept under), `measurements` (`triangles`; `size_mm`,
the bounding box in millimetres after the scale; `volume_mm3`, or `null` for a surface that is
not closed) and `warnings`, each in the shape of the sliced file's `part_warnings` without
`where`. See [examples/slice-http/part-record.json](examples/slice-http/part-record.json).

**Repeat.** The same bytes under the same user key and units answer the same record and count
as a use of the part.

## Slice jobs

### `POST /slices` — submit a plate configuration

**Request.** The body is a [plate configuration](plate-configuration.md#the-form-built-in-phase-2) in its
phase 2 form, `Content-Type: application/json`, at most 1,048,576 bytes, with no files. See
[examples/plate-configuration-phase-2.json](examples/plate-configuration-phase-2.json).

**Answers.**

| Status | When | Body |
|---|---|---|
| `202` | Accepted; or a repeat of a submission the slice service remembers, which starts nothing | The slice job, below |
| `413` | A body over 1,048,576 bytes, refused before it is read | `slice.bad_plate_configuration`, exactly [examples/error-report-plate-configuration-over-size.json](examples/error-report-plate-configuration-over-size.json) |
| `400` | Not JSON, a multipart body, or a field missing, unknown or of a bad form | `slice.bad_plate_configuration` |
| `422` | Parts the part store does not hold under this user key | `slice.part_missing`, with `where.missing_parts` ([Parts missing from the part store](plate-configuration.md#parts-missing-from-the-part-store)) |
| `422` | Another check refuses it | `slice.too_many_instances`, `slice.too_many_parts`, `slice.unknown_printer`, `slice.profiles_not_offered`, `slice.bad_overrides`, `slice.profile_unreadable`, `slice.part_missing` (an instance naming no key of `parts`), `slice.part_too_large` (against the plate's own printer), `slice.placement_off_plate`, `slice.placement_too_tall`, `slice.placement_too_close` |
| `503` | One slice running and four waiting: no more may wait | `slice.busy`, `retryable` true |
| `503` | The slice service has been asked to stop | `slice.stopping`, `retryable` true |
| `400` | No user key | `slice.no_user_key` |
| `500` | The slice job's folder cannot be made, or a bug | `slice.scratch_unwritable`, `slice.unexpected` |

**The slice job,** in the `202` answer:

| Field | Type | Meaning |
|---|---|---|
| `job` | string | The slice job's id |
| `plate_id` | string | The plate configuration's `plate_id`, as sent |
| `submission_id` | string | The plate configuration's `submission_id`, as sent |
| `progress` | object | The slice job's latest [progress report](progress-report.md) at the moment of the answer: for a new slice job its first, `queued` with `ahead`, unless the slice has already started, as it does at once when nothing is ahead of it, and then a later one; for a repeat, whatever is latest |
| `part_warnings` | array | The warnings found on the plate's parts when each was uploaded, in the shape of the sliced file's `part_warnings` (with `where` naming the part) |

See [examples/slice-http/slice-accepted.json](examples/slice-http/slice-accepted.json).

**Repeat and replacement.** A plate configuration whose user key and `submission_id` are those
of a slice job the slice service remembers is answered `202` with that slice job before any
check. A plate configuration that passes its checks ends early the earlier waiting or running
slice job of the same user key and `plate_id`, whose last report is `cancelled` with
`cancel_reason` `replaced` ([The plate and the submission](plate-configuration.md#the-plate-and-the-submission)).

### `GET /slices` — every slice job

**For:** a front server that has just started, to find the slice jobs it must follow again and
the sliced files it must still collect ([the front server's details](../front/README-details.md#starting-and-what-a-restart-does)).

**Answer.** `200` `{"slices": [<entry>, …]}`, every slice job the slice service process
remembers, waiting, running or ended, of every user key, in the order they were accepted. An
empty list from a newly started process. Each entry:

| Field | Type | Meaning |
|---|---|---|
| `job` | string | The slice job's id |
| `user_key` | string | The user key it was submitted under |
| `plate_id` | string | Its plate's id |
| `submission_id` | string | Its submission's value |
| `progress` | object | Its latest progress report |
| `file_on_disk` | boolean | `true` while a done slice job's sliced file is still held by the slice service; `false` before it is done, after `DELETE /slices/<job>/file`, and for a slice job that did not end `done` |
| `ended_at` | string or null | When it reached its final state, RFC 3339; `null` while it waits or runs. The front server writes this as the sliced file's `slice_ended_at` when it collects the file at start |

See [examples/slice-http/slices-list.json](examples/slice-http/slices-list.json).

### `GET /slices/<job>` — the latest progress report

**Answer.** `200` with the slice job's latest [progress report](progress-report.md) as the
whole body. `404` `slice.unknown_job` for a slice job unknown, expired, of another process or of
another user key.

### `GET /slices/<job>/events` — the progress stream

**Answer.** `200`, `Content-Type: text/event-stream`. The first event is the latest report at
once; then one event for each new report, ending with the final one, after which the stream
closes. Each event is:

```
id: <the report's sequence>
event: progress
data: <the progress report as JSON, on one line>
```

While nothing changes, a comment line, `: keep-alive` and a blank line, is sent every 15
seconds, so that a quiet stream is never silent for longer; a report is never sent twice. A
follower passes over a comment line, and still drops a report whose `sequence` it has
already passed (a slice service of phase 2 repeated the latest report instead, with the same
`id` and `sequence`). `404` `slice.unknown_job` before the stream starts, as for
`GET /slices/<job>`. See [examples/slice-http/events.txt](examples/slice-http/events.txt).

### `DELETE /slices/<job>` — cancel

Kept as built (`{"job", "cancel": "cancelled" | "cancelling" | "finished", "progress"}`), now
with the user key. A slice cannot be cancelled by hand, and no component of PenguinSlicer sends
it; its `cancelled` report carries `cancel_reason` `requested`.

## The sliced file

### `GET /slices/<job>/file` — the sliced file

**Answer.** `200`, `Content-Type: application/octet-stream`, `Content-Length`, and
`Content-Disposition: attachment; filename="<file>"`, the [sliced file](sliced-file.md),
at most 50 MB.

| Status | When | Body |
|---|---|---|
| `409` | The slice job has not finished | `slice.not_ready` |
| `409` | The slice job failed, or was cancelled | Its own error report, or `slice.cancelled` |
| `410` | The sliced file has been deleted by `DELETE /slices/<job>/file`, or is gone from the disk | `slice.file_gone` |
| `404` | Unknown, or another user key's | `slice.unknown_job` |

### `GET /slices/<job>/summary` — its summary

**Answer.** `200` with the [sliced file's summary](sliced-file.md#summary) as the whole JSON
body, its fields in the contract's order. The same refusals as `/file`, `slice.file_gone`
included once the sliced file is deleted. See [examples/sliced-file.json](examples/sliced-file.json).

### `DELETE /slices/<job>/file` — stored, delete your copy

**For:** the front server, once it has written the sliced file and its record in the state
bucket. The slice service deletes its copy at once and keeps the slice job's record until it
expires, two hours after the slice job ended.

| Status | When | Body |
|---|---|---|
| `200` | Deleted, or already deleted (a repeat answers as the first) | `{"job": "<job>", "file": "deleted"}` |
| `409` | The slice job has not finished | `slice.not_ready` |
| `404` | Unknown, or another user key's | `slice.unknown_job` |

A slice job that did not end `done` has no sliced file; the request answers `200` as for one
already deleted. See [examples/slice-http/file-deleted.json](examples/slice-http/file-deleted.json).

## The table of settings

### `GET /settings-table`

**Answer.** `200` with the [table of settings](settings-table.md) whole, for the Orca version
this slice service runs, `gzip`-encoded (`Content-Encoding: gzip`) when the request's
`Accept-Encoding` allows it. The front server passes it to the page as it is, compressed or not
([`GET /api/settings-table`](wizard-front-server.md#get-apisettings-table)). See
[examples/settings-table.json](examples/settings-table.json). That is format 1, from the kept
copy; `?format=2` answers [format 2](settings-table.md#format-2), and any other `format` is
`400 slice.bad_request` ([The wider catalog and profiles](#the-wider-catalog-and-profiles)).

## The log

### `GET /log?after=<n>`

**For:** the front server, which gathers the slice service's log lines every 5 seconds, and at
once again after an answer with `more` true, or with `stopping` true and at least one line,
and writes them with every other component's into the log
([the front server's details](../front/README-details.md#the-log)). The slice service holds no
credential to store anything itself.

**Request.** `after`, a whole number: the `n` of the last line the front server received from
this process, `0` for none (left out, it is `0`). Any other `after` is answered `400`
`slice.bad_request`.

**Answer.** `200`:

| Field | Type | Meaning |
|---|---|---|
| `process` | string | A random id the slice service process makes when it starts. When it differs from the one of the previous answer, the process restarted, its numbering began again at 1, and the front server asks again with `after` `0` |
| `lines` | array | The lines after `n`, oldest first, at most 1,000 in one answer; each is one log line as written, with the field `n` added |
| `dropped` | integer | How many lines after `n` were dropped from the buffer before they were asked for; 0 when none. They are still in the process's standard error |
| `more` | boolean | `true` when lines remain after the last one in `lines`; the front server asks again at once |
| `stopping` | boolean | `true` once the slice service process has been asked to stop, `false` before. When it is `true` and `lines` holds at least one line, the front server asks again at once with `after` set to the last line's `n`, which tells the slice service that those lines were received ([Gathered before it exits](#gathered-before-it-exits)). A front server that does not know the field ignores it |

`n` counts the lines of the process from 1. The slice service keeps the most recent 10,000
lines in memory; an older one is dropped and counted. Every line carries `n`, `time` (UTC,
RFC 3339, to the millisecond), `component` (`"slice"`) and `event`, and whichever of
`user_key` and `job` it concerns; the group is added by the front server
([Reading what happened](../docs/architecture.md#reading-what-happened)). A line never holds a
part's bytes, a payload, a path of the caller's or an environment variable. A failing buffer
never changes any other answer. A line about the slice service process itself
(`slice_service_started`, with its `host`, `port`, `pid` and `version`; `slice_service_load`,
once a minute, with `memory_kb`, `running`, `waiting` and `version`; `slice_service_stopping`;
`slice_service_stopped`; `http_server_message`, a message of the web server's own) carries no
`job` and no `user_key`. `version` is the slice service's version as [GET /health](#get-health)
gives it, `null` when it has none, as on one machine: the deploy check finds the
slice service's release by it in the log bucket (phase 3). Once the process listens, its standard error holds these lines and
no access line for a request: every answer of 400 or more leaves a line of its own
(`slice_http_refused` when nothing else wrote one). Text Python writes itself, such as a
traceback of a thread outside any request or a warning of its `warnings` module, would still
reach standard error as plain text, outside the log the front server collects. See [examples/slice-http/log.json](examples/slice-http/log.json): two lines of a
slice job, then one of the process stopping.

#### Fields the Sentry sender reads

The slice service sends its own errors and log lines to Sentry
([Sentry's kinds and attributes](sentry-events.md)), from the lines it writes. These fields are
on the lines `GET /log` serves, beside every field above; a reader that does not know one
ignores it (additions only, as [the rule for old and new versions](#rules-for-every-request)
allows):

| Field | On | Meaning |
|---|---|---|
| `incident` | Every line whose row in the slice service's routing can make a Sentry error, whether or not a limit then holds the error back | 12 lowercase hexadecimal digits, the same id as on the Sentry error |
| `stage_s` | The final `slice_job` lines (`done`, `failed`, `cancelled`) and `slice_job_progress` | An object: each stage reached and the seconds spent in it, the current one counted to now |
| `failed_stage` | A `failed` `slice_job` line | The last stage before the final report |
| `exit_code`, `signal` | A `failed` `slice_job` line whose Orca ended with a code or on a signal | Orca's exit code, or the signal's name (`SIGSEGV`); absent when Orca did not run |
| `orca_sentence` | A `failed` `slice_job` line whose error report carries one | Orca's own sentence, as [the error report](error-report.md) quotes it |
| `memory_share`, `time_share` | The final `slice_job` lines whose Orca ran, with a memory ceiling or a time limit set | Orca's peak memory as a share of the memory ceiling, and Orca's time as a share of the time limit, to three places; over 1 past the bound |
| `parts_bytes`, `plate_bytes`, `printer_profile`, `nozzle_flow`, `build_plate`, `override_count`, `part_override_count`, `supports` | Every `slice_job` line of a slice job accepted, from `queued` on, as the slice job's description is | The sum of the parts' bytes, the plate configuration's Content-Length, the catalog's Orca printer profile name and its nozzle flow, the build plate's word (null for a printer with no choice of them), the number of overrides, the number of the parts' own overrides together, and whether any part has supports |
| `exception_class`, `exception_message`, `frames` | Every line written from an exception (`slice_http_error`, `slice_sweeper_error`, `unexpected_exit`, `thread_failed`, …) | The exception's class name, its message, and its traceback's frames, oldest first, each `{"file", "line", "function"}` |
| `sentry_drops`, `route_faults`, `lines_held` | `slice_service_load` | Since the last load line: events and lines Sentry's library dropped, faults of the sender's own routing, and lines held past a day's ceiling |

A line carries no `error_kind`: the slice service's sender works out the kind of each
`error_code` from the one table of kinds, "Every code and its kind" in
[the error report](error-report.md), when it builds the Sentry line or error.

One event is added: **`slice_job_progress`**, written every `PENGUIN_SLICE_SENTRY_PROGRESS_S`
seconds (5 by default) while a slice job runs, with `job`, `user_key`, `stage`, `fraction`
(Orca's, absent when none), `stage_s`, `elapsed_s`, `memory_kb` and `peak_rss_kb` (the
watchdog's last reading, absent with no memory ceiling) and `memory_share`. None follows the
slice job's final line.

#### Gathered before it exits

What a stopping slice service does about its lines depends on where it runs: on one machine
it waits for them to be gathered; hosted, it does not.

**On one machine** (its stop has no bound of its own), a stopping slice service exits only
once the front server has received every line it wrote, so that a stop loses none of its
lines from the log:

1. Once it is drained (its sliced files are collected and nothing waits or runs) and the
   answers being written have ended, it writes its last line, `slice_service_stopped`. From
   then on it waits for its lines to be gathered, answering every request as while stopping:
   `POST /slices` with `503` `slice.stopping`, every other request as usual.
2. **The receipt.** A `GET /log` whose `after` is at least the `n` of the last line the
   process has written tells the slice service that the front server holds every line up to
   it. An `after` counts as a receipt only when it is no greater than the highest `n` the
   process has handed out in an earlier answer: a larger one is a cursor of another process
   (the front server's first asking of a new process carries the previous process's `after`,
   and it asks again from `0` once it sees the changed `process`), and receives nothing. The
   slice service answers that request, then exits as soon as the answer has been
   written. A line written while it waits (a refusal of a request, for one) moves the last
   line on, and the wait goes on until a receipt covers it.
3. **The bound.** It waits at most 10 seconds from writing `slice_service_stopped`: the
   gathering's interval of 5 seconds, and a margin of 5 seconds for one late or failed
   gathering and the answers' round trips. Past the bound it writes the line
   `slice_service_lines_not_gathered`, with `last_line` (its last line's `n`) and
   `received` (the highest `after` it was asked with that counted as a receipt, by step 2;
   `0` for none), and exits; that line
   and any line not gathered reach only its standard error. A front server that is itself
   stopping or restarting, or one of a previous version that gathers every 60 seconds and
   ignores `stopping`, meets the bound.
4. **A second stop** ends the wait at once: `slice_service_stopped` with `how`
   `second_stop` is written and the process exits without waiting for a receipt.

With the front server asking every 5 seconds and again at once on `stopping`, the wait for a
receipt adds at most about 5 seconds to a stop.

**Hosted** (its stop has a bound of its own, set at Railway to 20 seconds, under the slice
service's draining time of 30), a stopping slice service does not wait for its lines to be
gathered. A deploy moves the slice service's name to the new container before the old one is
told to stop, so nothing can count on reaching the old process: the front server's next
request goes to the new one. Once it is drained, the stopping slice service writes
`slice_service_stopped`, waits only for the answers being written to end, and exits. If it is
not drained by its stop's bound, it stops there as at a second stop: the running slice job
ends early with `cancel_reason` `shutdown`, and `slice_service_stopped` has `how`
`stop_bound` and `files_lost`; the slice runs again in the new container when its page
submits it again. Either way the lines the front server had not gathered (that it is stopping,
that it stopped, at least) reach only its standard error, which Railway keeps in its own log
view for seven days, and not the log bucket. Until it exits, `GET /log` answers as above, with
`stopping` true, to a front server whose connection still reaches it; a receipt changes
nothing.

## The record of a group

The front server's setting names the Onshape groups whose record is kept in full
([its details](../front/README-details.md#the-record-of-a-group)); the slice service does not know
an Onshape group. So every request the front server makes for one of those Onshape groups carries the
header `X-Penguin-Log: full`. The lines of that request, and all lines of a slice job it submitted, are
written whole and carry `in_full` `true`, which the front server takes off as it gathers them.

A line of any other request, of a request without the header or with another value of it, and of the
slice service itself is reduced before it reaches the buffer, standard error or Sentry:

- numbers, yes or no, and ids stay;
- a text stays only in a field the slice service names for it (`reduced_log.KEPT`), and any other
  field is left out;
- in a text that stays, each part's name, also in the form Orca is given, is "part 1", "part 2", in
  the order of the plate configuration's parts; what stands in quotation marks is `…`; an address is
  `[address]`; and of a serial number the last four characters stay.

[examples/reduced-texts.json](examples/reduced-texts.json) holds texts with what is left of each. The
suites of `slice/` and `front/` each run every case through their own code.

## The health route

### `GET /health`

**For:** Railway's health check of a new slice container, which Railway waits on before it
moves the slice service's name to that container (added in phase 3). The front server makes
no request of it.

**Answer when healthy.** `200`, `{"version": <the slice service's version, or null>}`: the
version is `<the build moment in UTC, YYYYMMDDTHHMMSSZ>-<the first 7 characters of the
commit>`, which the slice container's build writes, and `null` on one machine, where it has
none. See [examples/slice-http/health.json](examples/slice-http/health.json).

**Not healthy until its start-up slice has sliced** (built Thu 2026-12-17). A slice service
process slices one small built-in plate at start, the way a slice job is sliced
([the start-up slice](../slice/README-details.md#the-start-up-slice)), and answers healthy only
once that slice has succeeded; with the setting `PENGUIN_SLICE_START_SLICE` `0` it answers
healthy at once. Until then it answers `503` with
`{"version": <as above>, "state": <state>, "reason": <one line for a person>}`, `state` one of
`starting` (the start-up slice has not ended,
[health-starting.json](examples/slice-http/health-starting.json)), `failed` (it failed: the
reason names the error code and Orca's words, at most 500 characters, and the answer stays so
for as long as the process lives, so the host keeps the previous release,
[health-failed.json](examples/slice-http/health-failed.json)) and `stopped` (asked to stop before
it ended). This `503` is the one failure of this interface that is not an error report: its
only reader is the host's health check, which reads the status alone, and a person reading
the reason. A reader takes any status other than `200` as not healthy and never relies on
`state` or `reason` beyond showing them.

The route does nothing else: it writes no log line, its `503` included (a check every few
seconds would fill the log), reads no file and takes no lock a slice, a stop or a gathering
may hold, so it answers while the slice service slices and while it stops. It answers for the
whole slice service and ignores the user key. A slice service of phase 2 has no such route and
answers it `404` `slice.bad_request`.

## Error codes

The codes of this interface, with the status each is answered with. The others, those of the
checks and of a slice, are listed in the slice service's details file
([Error codes](../slice/README-details.md#error-codes)). A code never changes once released.

| Code | Status | When |
|---|---|---|
| `slice.no_user_key` | `400` | A request that needs the user key arrived without it, or with an empty one. A fault of the front server's; the front server answers its page `500` `front.unexpected` |
| `slice.bad_request` | `400`, `404`, `405` | No `Content-Length` on an upload; an `after` on `GET /log` that is not a whole number; a path the interface does not offer; a method a path does not take |
| `slice.bad_units` | `400` | An upload whose units label is missing or is neither `mm` nor `in` |
| `slice.bad_plate_configuration` | `400`, `413` | A plate configuration that is not JSON, is multipart, breaks its form, or is over 1,048,576 bytes (`413`; a multipart body is `400` whatever its size) |
| `slice.stopping` | `503` | A new plate configuration while the slice service has been asked to stop; `retryable` true. Never `slice.busy` |
| `slice.output_too_large` | in a `failed` report | The sliced file would be over 50 MB; stage `saving`, `retryable` false; its sentence is the slice service's own, and its remedy to remove some instances and print them later |
| `slice.file_gone` | `410` | The sliced file or its summary after the sliced file was deleted, or a sliced file gone from the disk |
| `slice.not_ready` | `409` | The sliced file, its summary or its deletion asked of a slice job that has not finished |
| `slice.unknown_job` | `404` | A slice job never known, expired, of another process, or of another user key |
| `slice.bad_filament_overrides` | `400` | A plate configuration's `filament_overrides`, or a profile's in `POST /profiles/check`, with a setting not offered, of the wrong form, out of its bounds, past an exclusive bound, `nil` where not allowed, a per-flow object for a plain setting, or a name outside `filament_settings` with a value no profile of the built-in default holds ([bad-filament-overrides.json](examples/slice-http/bad-filament-overrides.json)) |
| `slice.unknown_filament` | `404` | `GET /filament-values` for an alias the catalog lacks, or with no filament profile for that printer type and nozzle ([unknown-filament.json](examples/slice-http/unknown-filament.json)) |
| `slice.setting_past_printer_limit` | (in a problem of `POST /profiles/check`) | A value past a limit of the printer profile that the check holds, with a printer only ([profiles-check.json](examples/slice-http/profiles-check.json)) |

## Examples

In [examples/slice-http/](examples/slice-http/):

| File | What it is |
|---|---|
| [part-record.json](examples/slice-http/part-record.json) | The `201` answer to `POST /parts?units=mm` for [examples/parts/bracket.stl](examples/parts/bracket.stl) |
| [slice-accepted.json](examples/slice-http/slice-accepted.json) | The `202` answer to `POST /slices` for [examples/plate-configuration-phase-2.json](examples/plate-configuration-phase-2.json) |
| [slices-list.json](examples/slice-http/slices-list.json) | The answer to `GET /slices` holding one running and one done slice job |
| [events.txt](examples/slice-http/events.txt) | A progress stream from its first event to its final one |
| [file-deleted.json](examples/slice-http/file-deleted.json) | The answer to `DELETE /slices/<job>/file` |
| [log.json](examples/slice-http/log.json) | The answer to `GET /log?after=41` from a slice service just asked to stop (`stopping` true) |
| [no-user-key.json](examples/slice-http/no-user-key.json) | The error report for a request without the user key |
| [stopping.json](examples/slice-http/stopping.json) | The error report answered to a submission while the slice service stops |
| [health.json](examples/slice-http/health.json) | The answer to `GET /health` from a slice service built at a commit (phase 3) |
| [health-starting.json](examples/slice-http/health-starting.json) | The `503` answer to `GET /health` while the start-up slice has not ended |
| [health-failed.json](examples/slice-http/health-failed.json) | The `503` answer to `GET /health` after the start-up slice failed, Orca unable to read its printer profile |
| [catalog-entries-request.json](examples/slice-http/catalog-entries-request.json) | The body of `POST /catalog/entries`, with `process_names` |
| [catalog-entries.json](examples/slice-http/catalog-entries.json) | Its answer: one lost alias, one lost set of Orca print settings, two rows of the table of layers, one with `thin_as_medium` |
| [catalog-offered.json](examples/slice-http/catalog-offered.json) | The answer to `GET /catalog/offered`: four aliases, one with `no_high_flow_form` |
| [filament-values.json](examples/slice-http/filament-values.json) | The answer to `GET /filament-values`, shortened |
| [unknown-filament.json](examples/slice-http/unknown-filament.json) | `slice.unknown_filament` |
| [bad-filament-overrides.json](examples/slice-http/bad-filament-overrides.json) | `slice.bad_filament_overrides` for a setting not offered |
| [profiles-check-request.json](examples/slice-http/profiles-check-request.json) | The body of `POST /profiles/check` for the Settings step |
| [profiles-check.json](examples/slice-http/profiles-check.json) | Its answer: a value past the table's bound and one past the A1's limit (`slice.setting_past_printer_limit`) |
| [slicer-import/](examples/slicer-import/) | An import from Bambu Studio or Orca Slicer: two made-up presets in the programs' form (`process-preset.json`, `filament-preset.json`); the whole answers the page reads for them, held to the real catalog (`entries-by-name.json` and `entries-by-printer.json` of `POST /catalog/entries`, `filament-values.json`); and the body of `POST /profiles/check` their profile makes (`profiles-check-request.json`), which has no problem |

The answers that carry a data contract whole have their examples beside that contract: the
summary is [examples/sliced-file.json](examples/sliced-file.json), the table of settings
[examples/settings-table.json](examples/settings-table.json), the parts missing
[examples/error-report-parts-missing.json](examples/error-report-parts-missing.json), and the
two over-size refusals
[examples/error-report-part-over-size.json](examples/error-report-part-over-size.json) and
[examples/error-report-plate-configuration-over-size.json](examples/error-report-plate-configuration-over-size.json).
Each component's tests assert their answers against these files.

## The wider catalog and profiles

The requests of [the wider profile catalog](../docs/specs/2026-12-15-wider-profile-catalog-design-details.md#the-contracts-to-be-built)
and [profiles an Onshape group makes for itself](../docs/specs/2026-12-15-group-profiles-design-details.md#the-slice-services-http-interface-contractsslice-http-interfacemd),
with `process_names` by decision 6 of
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md#decisions-made-while-planning).
Every request here only adds to the interface
([Old and new versions together](#rules-for-every-request)); none needs the user key. Their
examples are in [Examples](#examples); the format 2 table's is
[examples/settings-table-2.json](examples/settings-table-2.json).

| Method | Path | For |
|---|---|---|
| `GET` | `/settings-table?format=2` | The [table of settings in format 2](settings-table.md#format-2), compressed when accepted as format 1 is. Without `format` (or with `format=1`), format 1 as above, from the kept copy. Any other `format` is `400 slice.bad_request` |
| `POST` | `/catalog/entries` | The catalog's entries for one configuration: its catalog filaments, the table of layers' rows of its printer types and nozzles, their Orca print settings with their values; and Orca print settings asked by name |
| `GET` | `/catalog/offered` | Every offered catalog filament, for Add a filament |
| `GET` | `/filament-values?alias=&printer=&nozzle_flow=` | One catalog filament's values for one printer type and nozzle, for advanced settings' Filament tab |
| `POST` | `/profiles/check` | The one check of profiles' changes, at a save (no printer) and for the Settings step (one printer type and nozzle) |

### `POST /catalog/entries`

**Body** ([catalog-entries-request.json](examples/slice-http/catalog-entries-request.json)):
`{"printers": [{"printer", "nozzle_flow"}], "filaments": [<alias>], "process_names": [<Orca print settings>]}`.
`printers` and `filaments` are required (either may be empty); `process_names` is optional,
left out meaning none. Bounds, the route's own and above the configuration's limits: at most as
many printer types and nozzles as the catalog holds (107 at Orca 2.4.2, the figure the build
writes), at most 100 aliases, at most 100 names in `process_names`, each name at most 120
characters; past them, a field not listed or a value of the wrong type is `400
slice.bad_request`. `process_names` is sent by the front server's conversion of a format 1
configuration, and by the page's import of presets for the Orca print settings a preset is
based on. A name past these bounds is never sent: both read it as lost.

**Answer** `200` ([catalog-entries.json](examples/slice-http/catalog-entries.json)):

| Field | Meaning |
|---|---|
| `format` | `1` |
| `orca_version` | The catalog's Orca version |
| `filaments` | For each alias asked that the catalog holds: `alias`, `vendor`, `material` (the plastic as Orca names it, `TPU`), `offered` (false when the offered list names it), `profiles`, each with `name` (the filament profile) and `fits` as `[{"printer", "nozzle_flow"}]`, a fit carrying `"no_high_flow_form": true` where the filament has no form for that flow. The fits are every printer type and nozzle of the catalog the profile fits, whatever `printers` asked (Generic PETG: 107, 12 marked); a reader that wants the printer types it asked for picks them out. A profile for a printer that takes several build plates also has `build_plates`: for each word of [the build plate](plate-configuration.md#the-build-plate) it states a temperature for, `[<the first layer's>, <the other layers'>]` in °C, one not stated or not a number being null, and 0 meaning that the filament does not support it |
| `layers` | For each printer type and nozzle asked that the catalog holds, under its printer profile's name, that printer profile's row of the table of layers: `thin`, `medium`, `thick` (each the name of Orca print settings), `thin_as_medium`, `thick_as_medium` (booleans). The flow chooses nothing: one row serves both flows |
| `processes` | Each set of Orca print settings the rows name: `name`, `layer_height` (number, millimetres, resolved through `inherits`), `fits` as above, `standard_speeds_on_high_flow` (true when the set holds another speed for the High Flow nozzle, which Orca 2.4.2 does not use) |
| `named_processes` | For each name of `process_names` the catalog holds, the same fields as `processes`; `[]` when none was asked |
| `process_values` | For each set of `processes` and `named_processes`, under its name, every setting of `settings` with its value, as format 1's `process_values` |
| `lost` | `{"printers": [{"printer", "nozzle_flow"}], "filaments": [<alias>], "processes": [<name>]}`: what was asked that the catalog does not hold. G-Flex PETG's own filament profile is in no list a user adds from |

### `GET /catalog/offered`

**Answer** `200` ([catalog-offered.json](examples/slice-http/catalog-offered.json)),
compressed when accepted: `{"format": 1, "orca_version", "filaments": [...]}`, every offered
alias sorted by alias, each with `alias`, `vendor`, `material` and `profiles`; each profile
`name`, `fits` (names of Orca's printer profiles) and `no_high_flow_form` (the names of
printer profiles with a High Flow nozzle whose High Flow form it lacks, present only when not empty). About
1.13 MB compact and 44 kB compressed.

### `GET /filament-values`

**Query:** `alias`, `printer` (Orca's printer profile) and `nozzle_flow`, each required; a
missing one, or a `nozzle_flow` that is neither word, is `400 slice.bad_request`.

**Answer** `200` ([filament-values.json](examples/slice-http/filament-values.json)):
`{"format": 1, "orca_version", "alias", "filament_profile", "variants", "values"}`: the filament
profile of the alias that fits the printer type and nozzle; `variants`, its
`filament_extruder_variant` list; `values`, every entry of `filament_settings` and the two
range settings (`nozzle_temperature_range_low`, `nozzle_temperature_range_high`), each a
string, or, for a `per_variant` setting, a list in the order of `variants`; Orca's default
where the profile holds none. `404 slice.unknown_filament`
([unknown-filament.json](examples/slice-http/unknown-filament.json)) for an alias
the catalog lacks or one with no filament profile for that printer type and nozzle.

### `POST /profiles/check`

**Body** ([profiles-check-request.json](examples/slice-http/profiles-check-request.json)),
at most 524,288 bytes (512 kB; larger is `413 slice.bad_request`):
`{"printers": [{"printer", "nozzle_flow"}], "profiles": [{"path", "alias", "overrides", "filament_overrides"}]}`.
`path` is the profile's place in the configuration (`filaments[0].profiles[2]`), returned as
it is; `alias` its filament's catalog filament; `overrides` and `filament_overrides` as in a
profile's entry, a `per_variant` filament value as the object of
[the configuration](configuration.md#format-2-an-onshape-groups-differences); as a string
only with `printers` named, where it is that nozzle flow's.

- **For a save** the front server sends only the profiles the save adds or changes, and
  `printers` empty. The check then holds what is wrong whatever the printer: `filament_overrides`
  against `filament_settings` (names, the per-flow form, each value within its entry's own
  bounds; a plain string for a `per_variant` setting refused, `slice.bad_filament_overrides`,
  "<setting> must be given for the standard nozzle, the High Flow nozzle or both.", the
  configuration's rule 10) and `overrides` against `settings` (the same, and no name of
  `follows_nozzle`). Never a printer's limit.
- **For the Settings step**, one profile (the plate's changes on top) and one printer type and
  nozzle: the same, and, where the profile's alias fits that printer type and nozzle, each value
  against that printer profile's limits the check holds (`printer_limits`). An alias that does
  not fit is skipped there, not refused.

**Answer** `200 {"problems": []}`, or `200 {"problems": [...]}`
([profiles-check.json](examples/slice-http/profiles-check.json)), at most 50,
each `{"path", "printer", "nozzle_flow", "setting", "value", "limit", "report"}`: `printer` and
`nozzle_flow` null for a problem that holds whatever the printer; `setting`, `value` and
`limit` (strings, `limit` null when none applies) for the page's sentence; `report` an
[error report](error-report.md) whose code is `slice.bad_overrides`,
`slice.bad_filament_overrides`, `slice.profiles_not_offered`, `slice.unknown_printer` or
`slice.setting_past_printer_limit` (only with a printer). It reads no part and starts
nothing: the same functions the slice path runs. Every report carries `where` `{"stage":
"checking"}`, as every report of the slice service does.

Its codes, `slice.bad_filament_overrides`, `slice.unknown_filament` and
`slice.setting_past_printer_limit`, are in [Error codes](#error-codes).

## The Prusa printers in the catalog

The catalog holds 50 printer types and nozzles that are not Bambu Lab's, of the models `Prusa MK3S+`, `Prusa MK3.5`,
`Prusa MK4`, `Prusa MK4S`, `Prusa MINI+`, `Prusa XL`, `Prusa CORE One` and `Prusa CORE One L`:

- the printer profiles are named `<model> <size> nozzle`, such as `Prusa MK3S+ 0.4 nozzle`, in sizes of 0.25, 0.3, 0.4, 0.5, 0.6
  and 0.8 mm, not every one on every model;
- a High Flow nozzle has a printer profile of its own, `<model> HF <size> nozzle`, of the same `model` and with the
  `nozzle_flow` `high_flow` only. Every other one is `standard` only. The slice service's default flow for a plate that
  names none is the one the printer profile has;
- "Generic PETG", "Generic PLA" and "Generic TPU" fit every one of them, as 283 catalog filaments do. Their filament
  profiles are named `<alias> @<printer profile>`, such as `Generic PETG @Prusa MK3S+ 0.4 nozzle`, those of
  Orca's filament library `<alias> @<an ending of the build's>`: a caller finds one by its fits, never by its name;
- a name may hold a `+`: a query that carries it writes `%2B`.
