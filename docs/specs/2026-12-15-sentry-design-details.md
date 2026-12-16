# Errors, the log of the running service and long work, in Sentry: details

For the agents who build [the design](2026-12-15-sentry-design.md); not needed for its
approval. Sectioned like the design. A name or figure marked *proposed* is the builder's to
settle while building; a shape that passes between components is fixed here and goes into
its contract under "To be built". The mirror's patterns are cited from
[the Sentry brief](../orchestration/before-other-teams/sentry-brief.md) (section numbers) and
[the conventions brief](../orchestration/before-other-teams/sentry-conventions-brief.md);
read the mirror itself with `git -C /repos/popcornpenguins/statbotics show
origin/cph-staging:<path>` (slow lines and progress lines on `origin/build/rf-f`), never by
checking it out. The design recommends option A of the owner's choice (one project, the front
server the only sender); everything below is written for A, and "If the owner chooses B" at
the end says what changes.

## Settings and the sender

**Settings** (one home each):

| Setting | Home | Value |
|---|---|---|
| Organisation slug, host, project slug | `deploy/settings.toml`, new table `[sentry]`: `org`, `host`, `project` | The mirror's organisation and host, as its `ship.env` holds them (`SENTRY_ORG`, `SENTRY_HOST`); `project = "penguinslicer"` |
| `PENGUIN_SENTRY_DSN` on `penguinslicer-front` | Railway variable, set by `python -m penguin_deploy setup`, which reads the project's DSN from Sentry's API with `SENTRY_AUTH_TOKEN` | Never committed, never printed; empty or absent outside the hosted service |
| The deploy command's DSN | Read from Sentry's API with `SENTRY_AUTH_TOKEN` at the start of `deploy`, held in memory | When it cannot be read, the deploy prints `sentry: not sent: no DSN` and goes on |
| Sentry's `release` | `PENGUIN_RELEASE_COMMIT`, the variable the deploy command already sets on the service (`deploy/penguin_deploy/config.py`, `RELEASE_VARIABLE`), all 40 characters, as the mirror uses | Lines keep `version` (`PENGUIN_VERSION`, the build moment and seven characters) beside it |
| Thresholds and ceilings below | Front server settings (`settings.py`, the one typed surface), defaults in code, each overridable by an environment variable *proposed* `PENGUIN_SENTRY_*` | As tabled |

The DSN is kept out of the repository so that only the front server and the deploy command
can spend the shared 5,000 (the design's risks); it needs no new credential, since the token
agents hold already reads it. The slice service gets no Sentry setting and no dependency.
`SENTRY_AUTH_TOKEN` is read only by the commands in `deploy/`, never by a service, never
printed (replaced by `[removed]` in every printed line, as the mirror's `sentry_setup.py`
does); the DSN is replaced the same way.

**Fail closed, at the deploy, not at run time.** A hosted front server (`PENGUIN_BASE_URL`
https) whose `PENGUIN_SENTRY_DSN` is absent or not of the DSN's form does not start, naming
the variable; the deploy check then fails and Railway keeps the running deployment. So
`setup` runs, after `sentry-setup`, before the first deploy of the sender. Outside the hosted
service an empty value starts nothing. This is a setting's check; "Sentry failing never fails
the work" is about Sentry at run time.

**The sender** *proposed* `front/src/penguin_front/sentry.py`, the only module that imports
`sentry_sdk` (a test fails on any other import, as the mirror's guard does):

- `sentry-sdk` pinned to the mirror's version (2.78.0) in `front/pyproject.toml`.
- `init` bare, as the mirror's (brief section 1): no default integrations but atexit, no
  auto-enabled ones, `send_default_pii=False`, `include_local_variables=False`,
  `server_name=""`, `attach_stacktrace=False`, `enable_logs=True`, `environment="production"`
  when hosted, `release` as above, its own transport subclass, `before_send` and
  `before_send_log` that keep only the keys of **the allowed envelope** (below).
- Module variables `SENDER` (errors) and `LINE_SENDER` (log lines), replaced by `list.append`
  in tests (fixtures `sentry_sent`, `sentry_lines`).
- Every send goes through `send_error(kind_of_payload, fields)` and
  `send_line(kind_of_payload, fields)`, which copy only the fields of that kind's row in
  **the field lists** and check each value's form; a value of the wrong form is replaced by
  `"withheld"` and counted (`fields_withheld`).
- **The router catches its own faults.** `route(line)` runs inside a `try` that catches every
  exception, prints `sentry: not sent: <exception class> building <event>` once a minute at
  most, counts `route_faults`, and returns; it never raises into a write. Test: a payload
  builder made to raise leaves the request's answer and the line in the log bucket unchanged.
- The transport counts each event or line the SDK drops (failed send, 429, back-off, full
  queue) in `sentry_drops`, printed once each as `sentry: not sent: <reason> (<category>)`.
- No flush inside a request. At the front server's stop (`server.py`, the drain), one flush
  of at most `SENTRY_FLUSH_S` = 2 s; one flush at a time (conventions brief, "One flush at a
  time").

## Where each stream goes

**Two doors.** Lines enter the log in two places: the front server's own and the relay's
through `Log.write_as`, the slice service's through `Log.gather` (`log.py`). Both call
`sentry.route(line)` after the line is kept. **The incident id** is made before the line is
written, by `Log.write_as`, for every event whose row below can make a Sentry error, whether
or not a limit then holds it back; a gathered slice line is given `incident` in the front
server's kept form only (the slice service printed its own line without it).

**Exceptions on the line.** Each writer of a failure line that holds an exception puts
`exception_class` and `frames` on the line beside today's `trace` text, from the exception
object, through one helper *proposed* `errors.frames_of(exc)`; the slice service does the same
on its own lines (`frames` and `exception_class` to be built in
[the slice service's HTTP interface](../../contracts/slice-http-interface.md), `GET /log`). The
router never parses `trace` text from the front server or the slice service.

**Every event has a row.** *Proposed* `sentry.ROUTES` maps each event to its row. A test reads
the code of `penguin_front`, the relay and the slice service with `ast`, collects every literal
event name passed to a write, and fails naming each with no row; its message says "give the
event a row in `sentry.ROUTES`", never a fallback. An event with no row at run time is sent
nowhere and counted (`unrouted`), which the test makes unreachable.

| Component, events | Sentry |
|---|---|
| front `error`, code of kind `SERVICE` (`errors.py`), with an identity or from background work | Error |
| front `error`, `front.unexpected` (`incident`, `trace`) | Error, whoever asked |
| front `error`, code of kind `USER`, signed in | Line `user_failure`, warning |
| front `error`, `front.sign_in_unavailable` | Error, though no identity |
| front `error`, `front.sign_in_failed` with a trip open (no `why` from the trip), `front.onshape_unreachable` on the trip | Counts toward **sign-in failing** (below) |
| front `error`, `front.sign_in_refused`, `front.sign_in_limited`, `front.sign_in_failed` with no trip open | None |
| front `error`, any other code with no identity | None; counted by code on the sweep's finish line (`unsigned_errors`) |
| front `error` whose code is not `front.*` or `onshape.*` (a `PassedReport`) | None: the owning component's own line is the one sent |
| front `reduced_form`, hosted | Error, fingerprint by `what` |
| front `front_server_newest`, `front_server_took_up` finding a previous holder neither fresh nor stopped | Error **restarted without a stop** (below) |
| front `front_server_stood_down` | Line `container` |
| front `sign_in`, `sign_in_trip` | Reset the sign-in count; otherwise none |
| front `refused`, signed in | Line `user_failure` |
| front `start`, `stop` | Line `container` |
| front `load` (the minute's line) | None; early warning `memory-high` at 75% of the container's limit |
| front `log_bucket_unwritable`, `log_lines_dropped`, `log_files_failed`, `slice_log_unavailable`, `slice_log_cursor_unwritten`, `slice_log_cursor_unreadable`, `slice_log_lines_dropped`, `slice_log_lines_unreadable`, `relay_start_failed`, `relay_stop_failed`, `loop_failed`, `following_failed`, `sliced_file_lost`, `slice_use_failed`, `slice_record_unwritten`, `sliced_file_expire_failed`, `abandoned_writes_failed`, `newest_record_unwritten`, `newest_record_unread`, `newest_record_unrefreshed`, `record_unreadable`, `plate_needs_unreadable`, `plate_needs_unread`, `slices_entry_unreadable`, `previous_key_connectors_unlisted`, `connector_py_refused` | Error (repeating rule) |
| front `stop_requests_cut`, `stop_storing_cut`, `stop_background_cut`, `answer_after_stop` | Line `container`, warning |
| front `panel_lines_dropped` | Line `user_failure`, warning, no code |
| front `loop_guard_tripped`; the page's line of a loop guard trip | Error, fingerprint by kind of call |
| front configuration lines: a saved configuration the front server cannot use; `configuration_history_failed` (from [editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design-details.md)) | Error (repeating rule) |
| front `sweep`, `sweep_failed`, `sweep_item_failed` | Sweep run lines; `sweep_failed` error; `sweep_item_failed` error by `state` and exception class, within the run's limit |
| front `onshape_call` | None; Onshape's calls left read for the allowance error |
| front `onshape_answer`, `onshape_token`, `onshape_renewal`, `part_uploaded`, `sliced_file_*`, `stream_*`, configuration edits, the panel's lines (`panel_lines.py`), `printer_messages_kept`, `printer_chosen`, `catalog_lost_shown`, `printer_profile_none`, `process_fallback_shown` | None |
| slice `slice_job` `refused`, `part_upload` refused, with `error_code` | By `error_kind` (to be built) as above |
| slice `slice_http_error`, `slice_sweeper_error`, `slice_cleanup_error`, `slice_file_delete_error`, `slice_service_orca_not_gone`, `slice_service_lines_not_gathered` | Error (repeating rule) |
| slice `slice_job` with a final state | The slice job's finish line |
| slice `slice_near_limit` | Early warning `slice-near-limit` |
| slice `slice_service_started`, `slice_service_stopped` | Line `container` |
| slice `slice_service_load`, every other slice line | None |
| wizard `failure_report`, `what` of kind service | Error, fingerprint `[page, what, step]` |
| wizard `failure_report`, `what` of kind can act on | Line `user_failure` |
| wizard `failure_report` notes (`printer_case_shown`, `last_ending_badge_shown`, `last_ending_seen`, `source_chosen`), `drawing_report` | None |
| relay `record_write_failed`, `records_unread`, `record_unreadable`, `record_remove_failed`, `tick_failed`, `connector_request_failed`, `send_choice_failed`, `connector_in_two_groups`, `printer_unknown_to_relay` (from several printers; fields `group`, `connector`, `printer` only) | Error (repeating rule) |
| relay `printer_report_unread`, the printer's model seen | Error (repeating rule), fingerprint `[relay, printer_report_unread, model, field]` |
| relay `printer_report_unread`, the model not yet seen | Early warning `report-unread-not-yet-seen`, by model and field |
| relay `printer_model_not_yet_seen` (from [other Bambu Lab models](2026-12-15-other-bambu-models-design-details.md)) | Error **model not yet seen** (below) |
| relay `printer_record_upgraded` (from [several printers](2026-12-15-several-printers-design-details.md)) | Line `container` |
| relay `delivery`, `delivery_stage`, `delivery_restored`, `delivery_ended` | Delivery job run lines |
| relay `delivery_quiet`, `connector_offline`, `printer_outage` | Line `printer_event`, info |
| relay `send`, `printer_message`, `pair`, `unpair`, `token_*`, `connection_change*`, `printer_ending`, `printer_notice`, `connector_request`, `print_stop_*` | None |
| connector telemetry, paired, `error` event | Error, connector limit, fingerprint `[connector, event, exception_class, top kept frame]` |
| connector telemetry, paired, `warning` level | Early warning `connector-warning`, by connector, printer and event: once while it stands |
| connector telemetry, `info`, `note`, `connection_checked`, any report without a verified token | None |
| deploy command | Its own run lines and errors, sent by `penguin_deploy` |

**A page code's kind**: `reports.py` holds the `what`s it accepts and gains each one's kind
beside it; `check_user_words.py` gains a check that every `what` of the wizard's codes has the
same kind there as in `contracts/error-report.md`, "Every code and its kind".

**The reader** (`front/src/penguin_front/log_reading.py`): `REPORTS` loses `errors` and
`near-limit` with `report_errors`, `errors_figures`, `error_groups`, `report_near_limit` and
their tests; `--event error` still prints raw lines, and gains `--incident <id>` and `--code
<code>` filters, for the spans Sentry holds nothing for. The module docstring,
`front/README-details.md` "Reading", `CLAUDE.md` "Deploying and reading production" and the
guide change with it. The ledger's first entry's favicon and `robots.txt`: `GET /favicon.ico`
serves the wizard's mark, `GET /robots.txt` serves `User-agent: *` and `Disallow: /`, both
outside the sign-in rule.

## Which failures are Sentry errors

**`error_kind`** (to be built in [the slice service's HTTP interface](../../contracts/slice-http-interface.md),
`GET /log`, and in [the relay and its caller](../../contracts/relay-caller.md), "The log"): a
line that carries `error_code` carries `error_kind`, `service` or `user`, from its component's
own table of codes. `delivery.*` codes are `user` but `delivery.request_too_large` (`service`),
as the contract says. The front server never infers a code's kind.

**Sign-in failing.** *Proposed* `SIGN_IN_FAILURES_IN_A_ROW` = 3, counted in memory by the front
server across every address, reset by `sign_in`. At the third, one error, fingerprint
`[front, sign_in_failing]`, title `Sign-in failing: 3 in a row with none finished (front
server)`, carrying the codes of the three. Tests (front, fast): an Onshape stand-in that
refuses every token exchange gives one error at the third failure and none at the second; a
finished sign-in between the second and third gives none; three `front.sign_in_refused`, three
`front.sign_in_limited` and three callbacks with no trip open give none;
`front.sign_in_unavailable` gives one error with no identity; a hosted application made without
the Onshape settings gives one error `Front server in its reduced form: sign_in (front
server)`, and a non-hosted one gives none.

**Restarted without a stop.** The newest front server's record (`newest.py`, `NAME`) gains
`stopped_at`, written by the front server at work at the end of its drain (`server.py`). At
`claim` and at a take-up, the front server reads the record it replaces: when that record has
no `stopped_at` and its `refreshed_at` is older than `STALE_ROUNDS` × `every_s`, the holder
died. One error, fingerprint `[front, restarted_without_stop]`, title `Front server restarted
without a stop: not seen from <refreshed_at> to <now> (front server)`, times in Pacific,
`HH:MM` for the same day, `Ddd MM-DD HH:MM` otherwise. A deploy is not such a case: the old
front server refreshes its record until the new one claims. Tests: a claim over a fresh record
sends nothing; over a stale one with `stopped_at`, nothing; over a stale one without, one
error; a record of a previous release (no `round`) sends nothing.

**Model not yet seen.** `printer_model_not_yet_seen` is one error for each model, fingerprint
`[relay, model_not_yet_seen, <model>]`, title `Printer of a model not yet seen: <model> first
reported by <printer name> (relay)`. `<model>` is kept only when it matches
`[A-Za-z0-9 ._-]{1,32}` (the form [several printers](2026-12-15-several-printers-design-details.md)
fixes), else `unreadable`. Its record entry has no seven-day forgetting and no weekly send
(`"once": true`); it is never sent again for that model.

**Titles** (the mirror's report rule, brief section 2), under 100 characters:

| Source | Title |
|---|---|
| An error report of kind service | `<Job or request> failed inside the service: <code> (<component>)`; `<Job or request>` is `Slice job`, `Upload`, `Delivery job`, `Request` |
| An unexpected failure | `Unexpected failure: <exception class> in <top frame's function> (<component>)` |
| Background work | `<work> failed: <event> (<component>)`, e.g. `Log not written: log_bucket_unwritable (front server)` |
| Failure check | `Background work late: the <work> has not finished for <n> minutes (front server)`, `Background work failing: the <work> (front server)` |
| Page | `Page failed: <what> on the <step> step (page)`, e.g. `Page failed: layout_failed on the layout step (page)` |
| Connector | `Printer connector failed: <exception class> in <function> (printer connector)` |
| Sign-in, reduced form, restart, model | As above |
| Deploy | `Deploy failed: <step>, exit <code> (deploy)` |
| Limits | `Sentry errors held: PenguinSlicer reached 30 today (front server)`; `Sentry errors held: <n> in <work> <run> (front server)` |
| Onshape allowance | `Onshape's allowance nearly spent: <n> calls left (front server)` |

**Tags** on every error and line: `part` (`front`, `slice`, `relay`, `connector`, `page`,
`deploy`), `code_or_event` (a code from the contract or an event name from `sentry.ROUTES`),
`subject`, `release`, `incident` on errors. `user.id` the user key and `user.username` the
user's name when known; `group` the Onshape group's id. **`subject`** is matched against *proposed*
`SUBJECT_PATTERNS`, never free text: the route template; for a request no route matched, the
method and the first segment of the path when it is one of the front server's fixed prefixes
(`api`, `printer`, `onshape`, `open`, `guides`, `health`), else `other`; the work's name; the
page's step. **Fingerprint**: `[part, code_or_event, subject]`; for an unexpected failure
`[part, exception class, top frame's file, function]`.

## A fault sent once, and when it is heard again

**The record of faults sent** *proposed* `sentry/sent.json` in the state bucket:

```json
{"format": 1, "day": "YYYY-MM-DD", "errors_today": 0, "release_started": "<release>@<UTC ms>",
 "faults": {"<fingerprint joined by |>": {"first": 0, "last": 0, "sent": 0, "held": false,
 "once": false}}}
```

Read at start. Written by the background work of the front server at work (`newest.working`),
never on a request's thread: changes collect in memory and a background round writes them at
most once a minute, conditionally on the ETag; a refused write is read again and merged (union
of faults, latest moments, larger count). It gates nothing a user sees: a lost write costs at
most an error more. A stood-down front server keeps memory only. `release_started` is set by
the first front server of a release to claim. **Unread at start**: until the record is read,
the front server sends at most `SENTRY_ERRORS_UNREAD` = 5 errors, then log lines.

**A fault is new** when it has no entry, or its entry is not `once` and any of: `last` older
than `RETAIN_S` = 7 days; `last` before `release_started` of the release now running; `sent`
older than `RESEND_S` = 7 days while it still stands; `held` true and the limit that held it now
allows.

**The order** (`sentry.decide(fingerprint, source)`), first match wins:

1. Not new: a repeat line, at most one a minute a fault (`REPEAT_LINE_S` = 60) with `count`
   since the last; counted against no limit; updates `last`.
2. New, and its source's limit spent: `SENTRY_ERRORS_PER_RUN` = 20 for one run (one error at
   the run's end with `held`); `SENTRY_ERRORS_PER_CONNECTOR_DAY` = 5 for one printer connector
   and UTC day, in memory per process. A log line; entry `held`.
3. New, and `errors_today` = `SENTRY_ERRORS_PER_DAY` = 30: a log line, entry `held`; the first
   such in a day sends the one error `Sentry errors held` (the 31st).
4. Otherwise a Sentry error; `sent`, `last` set, `held` false, `errors_today` + 1.

Removed by the repeating rule: the mirror's per-place day limit and the page's daily mark in the
browser's storage, which no fault could reach. The front server's report limits (6 a minute a
page, 30 a user, `reports.py`) come before all of it.

Tests (front, fast, moved clock): a fault every minute for 7 days: one error and repeat lines;
the same fault after `release_started` moves: one more; repeating 8 days: two; quiet 8 days then
back: two; 31 new faults in a day: 30 errors, the `held` error, one log line, and the 31st fault
an error the next day; a sixth new fault of one connector in a day: a log line, an error the
next day; a run's 21st new fault: a line, and the run's end error with `held` 1; repeats leave
`errors_today` unchanged; an unread record: the sixth error is a line; a `once` fault never
resends.

**Resolving.** *Proposed* `make -C deploy sentry-resolve ISSUE=<id>` marks an issue resolved
through the API. The agent who deploys a fix runs it for the fix's issue; the regular look runs
it for each issue its ledger entry says was fixed and shipped, and writes the ids in the entry.

## Long work: start, progress and finish

Every run line is a Sentry log line at `info`, attribute `event` `start`, `progress` or
`finish`, `run` (the job id, or the run id), `work` (`slice_job`, `delivery_job`, `sweep`,
`deploy`), `release`, `outcome` on `progress` (`running`) and `finish` (`ok`, `failed`,
`stopped`, `lost`), `duration_s`, `errors_sent`, `sentry_drops`, `lines_held`, and the work's
figures:

| Work | Written from | Start | Finish figures | Progress |
|---|---|---|---|---|
| Slice job | The front server's following (`following.py`) and the gathered `slice_job` lines | `parts` (count), `instances`, `printer_profile` (the catalog's Orca printer profile name and nozzle flow), `filament_name` and `profile_name` (as the configuration names them, the built-in default's included), `filament_overrides` (the count of filament settings the profile changes), `user_key`, `group` | `state`, `waited_s`, `ahead`, `orca_wall_s`, `orca_cpu_s`, `peak_rss_kb`, the ceiling, the estimate, `time_share`, `memory_share`, `sliced_bytes`, `error_code`, `error_kind` | Every `RUN_PROGRESS_S` = 60 s: stage, percent |
| Delivery job | The relay's `delivery`, `delivery_stage`, `delivery_restored`, `delivery_ended` | `delivery`, `printer` (id), `printer_name`, `connector`, `connector_name`, `bytes` | How it ended, `fetch_s`, `upload_s`, `print_s`, `error_code` | 60 s while fetching or uploading (bytes, share), `DELIVERY_PRINT_PROGRESS_S` = 600 s while printing (stage class, layer, percent); one line marked `restored` after a restart |
| Sweep | `sweep.py` | Run id | Its counts as the `sweep` line has them, plus `unsigned_errors` (counts by code), `slow_lines_held`, `sentry_drops`, `lines_held`, `route_faults`, `fields_withheld` since the last | 60 s |
| Deploy | `penguin_deploy deploy` | Run id, services, commits | Each step's outcome and time, the check, the walk, the month's Sentry use | 60 s: the step |

A slice job lost with its process (`slice_log_process_changed`, `sliced_file_lost`, the
following ending without a final report) gets `finish` `lost` from the front server. The
progress thread only reads the run's figures under its lock and stops when the run closes, so
no progress line follows a finish line (the mirror's `_Progress`, conventions brief section 2).

**The run id**: 12 lowercase hexadecimal digits made at the start of a sweep or a deploy.

**The deploy command's sender** *proposed* `deploy/penguin_deploy/sentry_send.py`, standard
library only, posting envelopes with a timeout of 10 s. A failed step sends one error with the
step's name, exit code, time and the line number of its failure in the deploy's own printed
log; never a line of its output. It keeps the step's exit status. Sentry down never stops a
deploy.

**Ceilings**, per process and UTC day, past either held, printed once, counted in
`lines_held`: `RUN_LINES_PER_DAY` = 3,000 start and finish lines; `RUN_PROGRESS_LINES_PER_DAY`
= 10,000 progress lines, sized from fifty printers printing all day (50 x 144 = 7,200) plus
transfers and slice jobs over a minute, so that a stuck job's lines never cost a finish line.
Each job's progress also stops with it: a slice job's at its time limit, a delivery job's print
lines at one each 600 s.

## Slow requests

**A slow-request line**: Sentry log line at `info`, `event` `slow`, `direction` (`in` or
`out`), `type` (the request type below), `route` (the template: Flask's `url_rule`, the relay's
route, or for calls out the service and its operation, `onshape:export`, `r2:put_record`,
`slice:submit`), `method`, `status`, `duration_s`, `bytes`, `in_flight`, `threads_in_use`,
`user_key` when signed in, `release`. Never the path's ids, a query string or a host.

| Type | Setting *proposed* | Default | Measured |
|---|---|---|---|
| Page's ordinary requests | `SLOW_PAGE_S` | 1.0 | From the first byte seen by the WSGI app to the answer's last byte handed to waitress |
| Sign-in trip and the page's first load (`GET /`, the callback) | `SLOW_ENTRY_S` | 2.0 | Same; sent with no identity |
| Part upload, sliced file served | `SLOW_TRANSFER_S` | 10.0 | Same |
| Progress stream | `SLOW_STREAM_FIRST_S` | 2.0 | To its first report written |
| Connector's requests but the held sync | `SLOW_CONNECTOR_S` | 1.0 | Same as the page's |
| Connector's fetch of a sliced file | `SLOW_CONNECTOR_FETCH_S` | 30.0 | Same |
| Calls to the slice service, R2 records | `SLOW_CALL_S` | 2.0 | Around the call |
| Storing a sliced file or a log file | `SLOW_STORE_S` | 10.0 | Around the call |
| Calls to Onshape | `SLOW_ONSHAPE_S` | 5.0 | Each call, not the whole export |

Excluded from slow lines: requests without a signed-in identity but the entry type and the
connector's (verified token), the held sync, `GET /health` and the joints report.
`SLOW_LINES_PER_DAY` = 2,000 per process; past it counted in `slow_lines_held`.

**The summary line** (the mirror's latency summary, conventions brief section 1): every
`SUMMARY_S` = 300 s, for each type with at least one request in the interval, signed in or not
(not-signed-in requests are counted here only), `event` `summary`, `type`, `count`, the fixed
buckets `b_0_1`, `b_0_25`, `b_0_5`, `b_1`, `b_2`, `b_5`, `b_10`, `b_30`, `b_inf`, `p50_s`,
`p90_s`, `max_s`, `status_5xx`, `status_4xx`, `threads_max`. Sent from the background round, not
inside a request. About 1 kB; at most 9 types x 288 = 2,592 a day.

**Requests running slow**: early warning `requests-slow` when a summary of the page's ordinary
requests has `p90_s` over `SLOW_P90_ALERT_S` = 5.0 with `count` at least 10.

Not taken: the mirror's loop-stall line, which watches one event loop; waitress serves from a
thread pool, and `threads_in_use` on each line and `threads_max` on each summary show it full.

## Early warnings

An early warning is a log line at `warning`, `event` `early_warning`, `warning` one of:
`slice-near-limit` (the slice service's `slice_near_limit`), `memory-high` (`load` at 75% of
the cgroup's limit, read as `load.py` reads it), `slice-queue-full` (a `slice.busy` refusal),
`store-retrying` (at least 5 R2 retries in one run or one minute), `run-slow` (a sweep past 50%
of its interval), `printer-messages-high` (a printer past 80% of the relay's 1 GB day for each printer),
`requests-slow`, `report-unread-not-yet-seen`, `connector-warning`. Each is sent once while it
stands and remembered 7 quiet days in the record of faults sent. The Onshape allowance is an
error once a Pacific year when Onshape's count of calls left (the `onshape_call` line's) falls
below `ONSHAPE_LEFT_ALERT` = 250.

## What the owner hears, and where to look

**`python -m penguin_deploy sentry-setup`** (`make -C deploy sentry-setup`), API only,
idempotent, standard library, prints `found`, `created`, `changed (...)`, `not created
(...)`, `refused (...)` per item and exits 1 naming refusals:

- the project `penguinslicer`, platform `python`, `scrubIPAddresses` true, created with
  `default_rules` false, spike protection on, as the mirror's setup sets each of its projects;
- the alert workflow `penguinslicer: mail on a new issue`, triggers `first_seen_event`,
  `regression_event`, `reappeared_event`, frequency 0, mailing the organisation's one member,
  linked to the project's own issue stream (brief section 7).

It **refuses to create, change or delete anything whose slug does not begin `penguinslicer`**:
the mirror's projects, workflow and monitors, the organisation's settings and members are read
at most. It creates no uptime and no cron monitor. Every call has a timeout.

Read commands, each `make -C deploy <target>`:

| Target | Prints |
|---|---|
| `sentry-repeating HOURS=` | Faults with repeat lines in the span: fingerprint, issue, first sent (Pacific), repeats in the span, last seen; read first by the look |
| `sentry-usage` | Accepted errors this billing month (from the 14th) for every project of the organisation and the total of 5,000; log bytes of 5 GB |
| `sentry-recent MIN=` | PenguinSlicer's issues with an error in the span, new or reopened marked, first and last seen in Pacific |
| `sentry-logs MIN= [QUERY=]` | PenguinSlicer's log lines, most accurate search mode (brief section 7) |
| `runs HOURS=` | Per `work`: finish lines ok, failed, stopped, lost, slowest, last; starts with no finish; slice jobs whose `time_share` or `memory_share` passed 0.8, each with Onshape group and job |
| `requests HOURS=` | From summary lines, per type: requests, median, 90th percentile, max, 5xx and 4xx shares; then the twenty slowest from slow lines |
| `failures HOURS=` | `user_failure` lines grouped by part and code: count, users, first, last |
| `sentry-resolve ISSUE=` | Marks one PenguinSlicer issue resolved; refuses an issue of another project |
| `sentry-test` | One test error and one test log line through the hosted front server's sender (a route *proposed* reached only with the test identity's cookie, as the walk's), one of each from the deploy command, and one line sent from the background round, each with a mark; reads them back for up to 300 s; exits 1 on any not read back |

`deploy` prints `sentry-usage`'s total at its end, a warning line past 2,500.

**The regular look** (`.claude/commands/error-look.md`): the sub-agent's brief reads
`sentry-repeating` first, then `sentry-recent`, `failures`, `sentry-logs
QUERY=event:early_warning`, `runs`, `requests` and `sentry-usage` for the span, the joints
report's verdict, and `make -C front log ARGS="--report slicing ..."`; it runs `sentry-resolve`
for each issue whose fix has shipped. The ledger's counts line (`docs/error-looks.md`, "The form
of an entry") becomes: faults repeating, Sentry errors and issues, failures users could act on,
early warnings, runs by outcome, requests and slow lines, the month's use, issues resolved; then
the slicing figures as today. When `sentry-usage` shows the month spent or the span is older
than 30 days, the look reads `make -C front log ARGS="--event error ..."` raw.

## The failure check

*Proposed* `front/src/penguin_front/failure_check.py`, run every 60 s by the front server at
work, reading moments it already holds (`joints.py`) plus each background work's last finish:

| Work | Late after | Failing when |
|---|---|---|
| Sweep | 1,500 s since its last finish, or since the start when none (2.5 intervals) | Its last run ended `failed` |
| The minute's log file | 180 s since `log_file_written_at` | `log_bucket.last_write_ok` false |
| Gathering the slice service's lines | 60 s since `slice_log_gathered_at` | `slice_log_unavailable` repeating |
| The relay's rounds | 60 s since its last tick | `tick_failed` repeating |

The joints report gains `failing`: a list of `{"work", "reason": "late"|"failing", "since"}`,
empty when all is well; it still always answers 200, so the deploy check reads `failing` into
its report and is otherwise unchanged. Newly in `failing` is one error (repeating rule); leaving
it sends a log line. A stood-down front server runs no check; with none at work, nothing does,
and the restart error covers a holder that died.

## What may go to Sentry, and how that is held to

**The field lists** (*proposed* `sentry.FIELDS`), one row per kind of payload. Every row also
holds `part`, `code_or_event`, `subject`, `release`, `version`, `user_key`, `user_name`, `group`
(the Onshape group's id), and on errors `incident`, `title`. Value forms: **N** a number; **B** yes or
no; **C** a code of the contract or an event of `sentry.ROUTES`; **I** an id of its documented
form (job, slice, delivery, run, printer, connector, user key, Onshape group, boot, incident); **R** a
route template of the app's rules or a fixed operation name; **V** a version or commit; **E**
a word of a fixed list named beside it; **U** the user's name; **G** a name an Onshape group gave
its printer, printer connector, filament or profile, at most the length that record allows;
**M** a model of the pattern above. No field holds any part of a serial number: the printer
object's `serial_end` (the last 4 characters the configuration area shows) is in no row.

| Kind | Fields beyond the common ones |
|---|---|
| `error` | `code` C, `error_kind` E (service, user), `exception_class` E (bounded below), `frames` list of {`file` E, `line` N, `function` E} (bounded below), `route` R, `method` E, `status` N, `job` I, `run` I, `work` E, `printer` I, `printer_name` G, `connector` I, `connector_name` G, `model` M, `field` E (the relay's table of fields), `held` N, `count` N, `since` N, `reason` E, `what` E and `step` E (`reports.py`), `calls_left` N, `reduced` E (`REDUCED_WORDS`'s keys), `codes` list of C, `exit_code` N, `step_name` E (the deploy's steps) |
| `user_failure` | `code` C, `error_kind` E, `route` R, `method` E, `status` N, `job` I, `what` E, `step` E, `printer` I, `printer_name` G |
| `container` | `component` E, `boot` I, `memory_limit_mb` N, `cpus` N, `stood_down` B, `cut` N |
| `printer_event` | `printer` I, `printer_name` G, `connector` I, `connector_name` G, `delivery` I, `state` E, `since` N |
| `connector` | `event` E (the connector's events, `contracts/connector-relay.md`), `level` E, `doing` E (the connector's `doing` list), `exception_class` E, `frames` as in `error`, `connector` I, `connector_name` G, `printer` I, `printer_name` G, `delivery` I, `code` C |
| `run` | `event` E, `run` I, `work` E, `outcome` E, the work's figures of the long-work table, each N, B, E or G (`filament_name`, `profile_name`), `printer_profile` E (the catalog's printer profiles) |
| `slow` | `direction` E, `type` E, `route` R, `method` E, `status` N, `duration_s` N, `bytes` N, `in_flight` N, `threads_in_use` N |
| `summary` | `type` E, `count` N, the buckets N, `p50_s` N, `p90_s` N, `max_s` N, `status_5xx` N, `status_4xx` N, `threads_max` N |
| `early_warning` | `warning` E, `share` N, `limit` N, `model` M, `field` E, `connector` I, `printer` I, `event` E |
| `repeat` | `fingerprint` (joined parts, each C, E, I, M or R), `count` N, `first_sent` N |

**The allowed envelope**: `before_send` keeps only `event_id`, `timestamp`, `platform`,
`level`, `release`, `environment`, `message`, `exception` (values of `type` and a `stacktrace`
of `frames` with `filename`, `lineno`, `function`, `in_app` only, `value` set to the title),
`tags`, `fingerprint`, `user` (`id`, `username`), `contexts.runtime`; `before_send_log` keeps
`body`, `level`, `timestamp` and `attributes` of the row. Everything else is dropped.

**The printer connector's frames and class**: today's `error` event carries `kind` (the
exception's class), `where` and `trace` (`module:function:line`, newest last, joined by ` > `;
`delivery/README-details.md`, "Connector telemetry"). When the front server packs the
connector's code (`connector_files.pack`), it reads that code with `ast` and keeps the set of
`module:function` pairs and of class names it defines. The relay keeps a frame of `trace` only
when its `module:function` is in that set and its line is a whole number under 100,000; frames
of the printer library or of any other form are dropped and counted (`frames_dropped`). It keeps
`kind` only when it is the name of one of Python's built-in exceptions or a class of that set;
else `exception_class` is `other`. `message`, `detail`, `address`, `printer_address`,
`serial_end`, `from`, `to` and every other field are never read for Sentry. No change to
the connector or its contract.

**The planted-values test**, at the lowest level of each sender, one test each. Planted:
`PLANTED-PART-7f3a` and `0938PLANTEDSNQZXW`, and in the bodies of the routes that add or
change a printer the access code `PLANTEDCODE01`; a printer object in the line carries
`serial_end` `QZXW`. Each test fills every text field of the line (keys at any depth, list
items) that is not of form G or U with the planted values, puts them in an exception's
message and a frame local, and asserts none, nor the serial number's last four characters
`QZXW`, is in any captured payload's JSON
(`sentry_sent`, `sentry_lines`, titles, tags, fingerprints):

- front: every event of `sentry.ROUTES`;
- slice: its exception lines and job lines, gathered through the real `gathering` with the fake
  slice service;
- relay: every relay line through `relaying.relay_log`;
- connector: a telemetry request with both values in every field, `kind`, `where` and `trace`
  included (a frame `PLANTED-PART-7f3a:run:12` and one `penguin_delivery_connector.sync:Bracket7f3a:3`);
- page: a failure report with both in `detail` and every free field;
- deploy: a failing step whose output holds both; the error holds only name, exit code and time.

**The envelope test**: a real `sentry_sdk` and an in-memory transport; an exception raised in a
function whose local holds the planted part name; assert the envelope's keys, at every depth,
are within the allowed envelope, and that neither value appears.

**The real-process test** (front, port 0, loopback): the real front server under waitress with
`PENGUIN_SENTRY_DSN` naming a loopback fake ingest; one request that raises, with both planted
values in its query string, a header, a cookie and its body. It shows the SDK initialises, the
error reaches the fake with neither value and no `request`, a line sent from the background
round after the answer reaches it, and a fake that never answers holds no request. It shows
what no fake sender can: the real SDK, transport and server threads together. It waits on
events, never durations.

## When Sentry fails

- A refused, timed-out or dropped send changes no answer and no run's outcome; printed
  `sentry: not sent: <reason>`, counted in `sentry_drops`.
- A stuck Sentry: a real SDK with a transport whose send waits on an event the test releases;
  requests are answered and runs finish while it waits; the hang guard `HANG_S` = 10 bounds only
  a broken test, and says so.
- The router's own fault: above, in "The sender".
- The record of faults sent: written only by the background round; a test with a state bucket
  that hangs on writes shows a request answered while the round waits.
- Tests reach no Sentry: `PENGUIN_SENTRY_DSN` empty in every suite (a `conftest.py` refuses a
  non-loopback DSN), the joined suite's servers run with none, and `penguin_deploy`'s Sentry
  commands are tested against `FakeSentry`.

**The calibration run** (an agent, once): read-only calls first, their answers saved under
`deploy/tests/data/sentry/` and each behaviour of `FakeSentry` marked SEEN or BELIEVED; then
`sentry-setup`, then `setup` (the DSN to Railway); after the build's deploy, `sentry-test`; then
`sentry-resolve` on the test issue and `sentry-test` again, recording whether a mail came
(the owner says whether two mails arrived, or the agent reads the alert's fire history through
the API if it can). It reads `sentry-usage` before and after. The record goes in a build record
under `docs/orchestration/`.

## What is kept where, and who can see it

Sentry: the project's events and lines, for Sentry's retention on the free plan (believed:
errors 30 days, logs 30 days; not read). R2 log bucket: unchanged, 90 days. The Sentry
organisation's members: the owner alone (the setup refuses otherwise). Readers: the owner, and
agents holding `SENTRY_AUTH_TOKEN`.

## Older pages and the printer connector

The page: no contract shape changes; the failure report's fields are as today, and no mark is
kept in the browser's storage. The printer connector: no change and no contract change; the
relay reads today's `kind`, `where` and `trace`. The printer's id on the connector's reports
comes with [several printers' upgrade](2026-12-15-several-printers-design.md#the-moment-this-ships-one-printer-connector-release),
the one connector release; a report without it is sent without `printer`.

## Fitting the free plan

Line sizes from the mirror (brief section 3; conventions brief section 1): a start line about
470 bytes, a finish line 1,120 to 1,310, a slow line about 750, a test line 380; PenguinSlicer's
are taken as 0.5 kB (start), 1.3 kB (finish), 1 kB (progress, summary, other), 0.75 kB (slow).

| Stream | Expected a day | Ceiling a day |
|---|---|---|
| Errors | Under 1 (the first look's week: 0) | 30, and the `held` error |
| Slice job run lines | 200 x 1.8 kB = 0.36 MB | Within 3,000 run lines (3.9 MB) |
| Sweep run lines | 144 x 1.8 kB = 0.26 MB | Within the run lines |
| Delivery job run lines | 20 x 1.8 kB = 0.04 MB | Within the run lines |
| Progress lines | 20 prints x 60 = 1,200 (1.2 MB) | 10,000 (10 MB) |
| Summary lines | About 3 types x 144 intervals = 0.43 MB | 2,592 (2.6 MB) |
| Slow lines | Not known | 2,000 (1.5 MB) |
| User failures, early warnings, repeats, container, connector lines | Under 0.15 MB | *proposed* `OTHER_LINES_PER_DAY` 3,000 (3 MB) |

A month as expected: about 2.5 MB a day, 80 MB, under 2% of 5 GB. At the ceilings: about 930
errors plus the `held` errors and deploys, about 950; lines about 21 MB a day, 650 MB a month
(13%). Every ceiling but the day's 30 is per process, so a month of deploys can pass that
column; the answer stays far inside both allowances. The first look's week
(`docs/error-looks.md`): 103 error lines, 99 without a signed-in user, 2
`delivery.connection_change_unavailable` (user), 2 `printer_case_shown` (page notes): 0 errors,
2 lines. Not in Sentry: printer messages, 6,951 bytes a line for the idle H2S's 14 kB status,
13 MB in half an hour before the filter ([what the H2S sends](../orchestration/printer/h2s-messages.md)),
up to 1 GB a day a printer.

## New entities and identifiers

| Entity | Identifier | Durability | Documented | Rename or lifecycle |
|---|---|---|---|---|
| Sentry project | Slug `penguinslicer` | Durable | `deploy/settings.toml` `[sentry] project` | A rename is a settings change, `sentry-setup` and `setup`; a new DSN follows |
| Record of faults sent | `sentry/sent.json` in the state bucket | Durable, 7 days of content but `once` entries | The front server's details | Rebuilt from nothing if lost, at most 5 errors until read |
| Fault | Fingerprint, as above | Derived; key of the record and of Sentry's grouping | This file | A rename of a code (which the contract forbids), route, function or file makes a new fault: one more mail |
| Incident | 12 lowercase hex, `secrets.token_hex(6)` as `app.py` makes it today | Ephemeral; on the Sentry error and the log line | `contracts/error-report.md` (to be built: the log line's `incident`) | None |
| Run | 12 lowercase hex for a sweep or a deploy | Ephemeral | This file | None |
| Newest record's `stopped_at` | UTC milliseconds | With the record | `newest.py` | None |

## Principles, adversaries and assumptions

**Principles touched.** "Supportable from the server" amended: the log keeps everything, and
Sentry is where faults are heard (the requirement's text gains one sentence). "Tests" conforms
(no test reaches Sentry, no real wait). "Deploys" conforms (no sender holds a request; a restart
loses at most the queued lines, which the log bucket has). "Retrying" conforms: the SDK's own
back-off is inside the transport; PenguinSlicer adds no retry. Architecture, "Reading what
happened" and "Security", amended: Sentry is a second place holding users' names and keys,
Onshape group ids and the names an Onshape group gives its printers, printer connectors, filaments and profiles,
at an outside service. "No log line holds a secret, a token, a pairing code or a part's
geometry" conforms, extended for Sentry with part names, serials, addresses and free text. The
page sends nothing to any outside service: conforms. The printer connector talks only to the
relay: conforms. Single source: a code's kind lives in its component's table and in the
contract, held by `check_user_words.py`; thresholds in `settings.py`; Sentry's names in
`settings.toml`; the routing in `sentry.ROUTES`, held by its test.

**Adversaries each mechanism defends against**:

| Mechanism | Adversary | Without it |
|---|---|---|
| Not sending failures of clients not signed in | Anyone on the internet (probes, crawlers) | 99 errors a week of nothing, spending the shared 5,000 and burying real mail |
| Counting sign-in failures only on a trip this front server opened | The same | A forged callback mails the owner; even so the repeating rule bounds it to one a week |
| The daily limit and the run and connector limits | A fault of PenguinSlicer's own code in a loop; a hostile connector of a signed-in user | One loop spends the organisation's month in a day, blinding the mirror too |
| The field lists, the allowed envelope and the planted-values tests | A future change of PenguinSlicer's own code that adds a field or switches a library feature on | A part name or serial reaches an outside service |
| The connector's frames and class kept only when they exist in the served code | A connector modified on a user's computer | Free text in a title that mails the owner |
| Only paired connectors' telemetry reaches Sentry | Anyone posting telemetry without a token | Unproven reports spend the allowance |
| The DSN kept out of the repository | Anyone reading the public repository | Errors sent past every limit, each new title mailing the owner |
| `sentry-setup` and `sentry-resolve` refusing other slugs | A fault of the command itself, holding a token that reaches the mirror | The mirror's projects, issues or mail rule changed |

No mechanism defends against the owner or a user of the same Onshape group.

**Load-bearing assumptions about outside systems**:

| Assumption | Rests on | Seen or believed | If wrong |
|---|---|---|---|
| The free organisation accepts 5,000 errors a month | The mirror's `sentry-usage` | Seen at the mirror | Figures of the design move |
| 5 GB of log lines a month, counted in bytes as sent | The free plan's terms as the mirror's design read them | Believed | The fitting table changes; the lines' share is still small |
| Sentry refuses errors past 5,000 a month, with 429 | Sentry's documents, not read here; the mirror never spent them | Believed | No mail for new faults for the rest of the month; `sentry_drops` shows it; the warning at 2,500 comes first |
| Sentry mails on an issue's first event | The mirror's first test errors | Seen at the mirror | No mail; the calibration run shows it |
| Sentry mails on an event for a resolved issue, not for an open one | The mirror's alert workflow's triggers | Believed | A fault back after its fix is heard only at the look; the calibration run tests it |
| The free plan cannot change the mail | The mirror's `DEPLOY.md` | Believed | Titles could carry less |
| A Sentry log line never mails | The mirror's design | Believed | More mail than designed |
| The free plan has no limit for one sender | The mirror's design | Believed | A second bound exists; nothing breaks |
| Spike protection is set on a project and bounds a flood | The mirror's setup sets it per project | Seen that it is set; believed that it bounds | The DSN kept private is the main bound |
| The free plan's one uptime monitor is the mirror's | The mirror's setup and the free plan's terms as read there | Believed | A monitor on the failure check becomes possible; the owner decided against one for now |
| A free organisation may hold a third project | The mirror holds two | Believed | `sentry-setup` reports `refused (...)` and the run stops; the owner is asked |
| The library started bare adds no field by itself | The mirror's settings at 2.78.0 | Seen at the mirror for its settings; here `attach_stacktrace`, `environment` and the user differ | The envelope test fails |
| Background threads of the front server run at Railway between requests | The log file every minute and the gathering every 5 s, seen in the joints report after every deploy since Sat 2026-12-05 | Seen for those threads; believed for the SDK's batcher | Lines wait for the next flush; `sentry-test` reads back a line sent from the round |
| Log lines readable about 61 s after acceptance, read back only by the most accurate search | The mirror's calibration (brief section 7) | Seen at the mirror | `sentry-test` waits longer |
| A log line accepted (200) may still be dropped | The mirror (brief section 7) | Seen at the mirror | Only a read-back proves delivery |
| The alert must be linked to the project's own issue stream | The mirror (brief section 7) | Seen at the mirror | No mail; `sentry-setup` checks the link |
| `SENTRY_AUTH_TOKEN` can create projects, workflows, read a DSN and resolve issues | The mirror's setup made two projects and a workflow and wrote DSNs with it | Seen for the first three; believed for resolving | `sentry-setup` or `sentry-resolve` refuses, naming the scope; the owner widens the token |
| The billing month starts on the 14th | The mirror's `sentry-usage` | Seen at the mirror | The usage figure's span shifts |
| The usage reading shows a third project's use | The mirror's two | Believed | `sentry-usage` shows the organisation's total only |
| `scrubIPAddresses` takes effect | Accepted as a setting at the mirror | Seen accepted; believed effective | No address is in the allowed envelope anyway |
| The free plan's retention (30 days) | Belief | Believed | Older issues are read from the log bucket by incident id |
| Railway lets a stopping container flush for 2 s | The drain of 30 s already used | Seen for the drain | Lines of the last seconds stay in the log bucket only |

## What the owner must do

Nothing. If the calibration run finds the token lacks a scope or the free organisation refuses
a third project, that is the one thing to bring to the owner, with what was refused.

## If the owner chooses B

A second project `penguinslicer-pages` made by `sentry-setup` with the browser filters the
mirror sets; its DSN public, a build setting of the wizard; the page's `connect-src` (today
`'self'`, `pages.py`) opened to Sentry's ingest host; the mirror's page collector design taken
over (brief section 2: a draw share, one report per error a day kept in the browser's storage,
5 a load, the library loaded after the page's first reads); the slice service gains
`sentry-sdk`, a DSN variable and a bare `init` of its own sending to `penguinslicer`, with its
own planted-values test. The architecture's rule that the page sends nothing to any outside
service is amended.

## Differences from the code as built

- No `sentry-sdk` dependency, `sentry.py`, failure check, record of faults sent, run lines,
  progress, slow or summary lines or early warnings exist.
- `deploy/settings.toml` has no `[sentry]`; `penguin_deploy` has no Sentry command, `setup` sets
  no `PENGUIN_SENTRY_DSN`, and the deploy sends nothing.
- `log_reading.py` has `errors` and `near-limit` and no `--incident` or `--code`; the regular
  look's command and `docs/error-looks.md`'s form read `errors` and `slicing`.
- `app.py` makes an incident id for `front.unexpected` only; no line carries `incident`,
  `exception_class` or `frames`.
- The slice service's lines carry `error_code` but no `error_kind`, `exception_class` or
  `frames`; the relay's lines no `error_kind`.
- `reports.py` holds the `what`s without their kinds; `check_user_words.py` does not compare
  them.
- The joints report has no `failing`; the newest record has no `stopped_at`.
- No `GET /favicon.ico` or `GET /robots.txt`.
- The plan for before other Onshape groups names two Sentry projects (one for the pages).
- The narrative sweep at build time: `docs/architecture.md` ("Reading what happened", "All the
  state, in one table", "Security"), the plan ("Supportable from the server"; the backlog
  entries "Errors to Sentry", removed once built, and "The regular look for errors, run by
  itself", whose text names what a look reads), `front/README.md` ("The log", "A deploy that
  fails, and learning that the service is down"), `front/README-details.md` ("The log",
  "Reading", "The report of the joints", "Two front servers at once"), `slice/README.md` and its
  details ("The log"), `delivery/README.md` and its details ("Connector telemetry"),
  `wizard/README.md` and its details ("What the wizard reports about itself"),
  `deploy/README.md`, `docs/guides/hosting.md`, `docs/error-looks.md`,
  `.claude/commands/error-look.md`, `CLAUDE.md` ("Deploying and reading production" and the
  component table), and the contracts named above.

## Adversarial review (folded in)

This design was reviewed once on its own and twice as part of the set of six, before the
owner read it, and revised to every finding judged material; the body of both files states
the result. The records:
[the review of this design](../orchestration/before-other-teams/reviews/sentry-review.md),
[the review of the six as a set](../orchestration/before-other-teams/reviews/whole-set-review.md),
[the rulings that settled where the six met](../orchestration/before-other-teams/rulings-after-review.md)
and [the check of the revised set](../orchestration/before-other-teams/reviews/whole-set-check-2.md).
