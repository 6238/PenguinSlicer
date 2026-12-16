# Errors, the log of the running service and long work, in Sentry: details

For the agents who build [the design](2026-12-15-sentry-design.md); not needed for its
approval. Sectioned like the design. A name or figure marked *proposed* is the builder's to
settle while building; a name or shape that passes between components (a header, a field of
a log line another component reads) is fixed here and goes into its contract under "To be
built" ([Shapes that pass between components](#shapes-that-pass-between-components)). What is
true of the code as built and what is to be built is listed at the end
([The code as built, and what is to be built](#the-code-as-built-and-what-is-to-be-built)).
The mirror's patterns are cited from
[the Sentry brief](../orchestration/before-other-teams/sentry-brief.md) (section numbers) and
[the conventions brief](../orchestration/before-other-teams/sentry-conventions-brief.md);
read the mirror itself with `git -C /repos/popcornpenguins/statbotics show
origin/cph-staging:<path>` (slow lines and progress lines on `origin/build/rf-f`), never by
checking it out.

## Settings and the senders

**Two services send, to one project.** The front server (`front/`, with the relay in its
process) and the slice service (`slice/`) each initialise `sentry_sdk` and send to the one
project `penguinslicer`. The page and the printer connector never import or load a Sentry
library. The deploy command (`deploy/`) sends its own run lines through a small sender of its
own. The three are the senders; each has one gate (below).

**Settings** (one home each):

| Setting | Home | Value |
|---|---|---|
| Organisation slug, host, project slug | `deploy/settings.toml`, new table `[sentry]`: `org`, `host`, `project` | The mirror's organisation and host, as its `ship.env` holds them (`SENTRY_ORG`, `SENTRY_HOST`); `project = "penguinslicer"` |
| `PENGUIN_SENTRY_DSN` on `penguinslicer-front` and on `penguinslicer-slice` | Railway variable of each service, set by `python -m penguin_deploy setup`, which reads the project's DSN from Sentry's API with `SENTRY_AUTH_TOKEN`. Which services take it: `sentry_dsn = true` under each `[services.<name>]` of `deploy/settings.toml`, beside the existing `owner_secrets` and `made_keys` tables (fixed: `deploy/` writes it and the two services' setups read it) | The same DSN for both. Never committed, never printed; empty or absent outside the hosted services. When Sentry does not answer, `setup` leaves the DSN already stored at Railway, prints `sentry: DSN not read, left as it was`, and goes on (test against `FakeSentry` refusing) |
| `PENGUIN_SENTRY_REQUIRED` on both services | `deploy/settings.toml`, each service's `variables` table, `"1"` (fixed: written by `deploy/`, read by `front/` and `slice/`) | Makes a missing or malformed DSN refuse the start (below). The front server could read "hosted" from `PENGUIN_BASE_URL`; the slice service has no such setting, so both read this one |
| `PENGUIN_SENTRY_LOG_FLUSH_S` on both services | Each service's settings, default 5.0 (the library's `LogBatcher.FLUSH_WAIT_TIME`), *proposed* name | The sender sets its batcher's wait from it, so the real-process tests set it to 0.05 s and wait on no production timer |
| The deploy command's DSN | Read from Sentry's API with `SENTRY_AUTH_TOKEN` at the start of `deploy`, held in memory | When it cannot be read, the deploy prints `sentry: not sent: no DSN` and goes on |
| Sentry's `release` | `PENGUIN_RELEASE_COMMIT`, which the deploy command already sets on each service (`deploy/penguin_deploy/config.py`, `RELEASE_VARIABLE`), all 40 characters | Lines keep `version` (`PENGUIN_VERSION`, the build moment and seven characters) beside it. The slice service's image takes `PENGUIN_RELEASE_COMMIT` as a build argument today and writes `PENGUIN_VERSION` from it; for `release` at run time the service variable is read as the front server reads it |
| The front server's thresholds and ceilings | Front server settings (`front/src/penguin_front/settings.py`, the one typed surface), defaults in code, each overridable by an environment variable *proposed* `PENGUIN_SENTRY_*` | As tabled below |
| The slice service's interval and ceilings | Slice service settings, read as its other settings are (`limits.py`, refused at start with a message naming the setting, as `PENGUIN_SLICE_TIME_LIMIT_S` is), *proposed* `PENGUIN_SLICE_SENTRY_*` | As tabled below |

`SENTRY_AUTH_TOKEN` is read only by the commands in `deploy/`, never by a service, never
printed (replaced by `[removed]` in every printed line, as the mirror's `sentry_setup.py`
does); the DSN is replaced the same way. It needs no new credential: the token agents hold
already creates projects and reads DSNs at the mirror.

**Fail closed, at the deploy, not at run time.** A service with `PENGUIN_SENTRY_REQUIRED` `1`
whose `PENGUIN_SENTRY_DSN` is absent or not of the DSN's form does not start, naming the
variable: the front server as for any required setting; the slice service with exit status 2
and a message naming the setting, as for its other refused settings
(`slice/src/penguin_slice/__main__.py`'s docstring). The deploy check then fails and Railway
keeps the running deployment. So `setup` runs, after `sentry-setup`, before the first deploy
of either sender. Outside the hosted services an empty value starts nothing.

**Each sender** *proposed* `front/src/penguin_front/sentry.py` and
`slice/src/penguin_slice/sentry.py`, the only module of its component that imports
`sentry_sdk` (a test in each fails on any other import, as the mirror's guard does):

- `sentry-sdk` pinned to the mirror's version (2.78.0) in `front/pyproject.toml` and
  `slice/pyproject.toml`; the slice container's image gains it through `uv sync --frozen`.
- `init` bare, as the mirror's (brief section 1; mirror `backend/src/failures/sentry.py`
  296-300, "no integration captures anything by itself"): `default_integrations=False` with
  the atexit integration alone (its flush time 0: the one flush is the stop's, below),
  `auto_enabling_integrations=False`, `send_default_pii=False`,
  `include_local_variables=False`, `server_name=""`, `attach_stacktrace=False`,
  `enable_logs=True`, `environment="production"` when required, `release` as above, its own
  transport subclass, `before_send` and `before_send_log` that keep only the keys of **the
  allowed envelope** (below). No excepthook, threading, logging or web framework integration.
- **The gate**, *proposed* `sentry.gate(kind, line, in_hand=())` in each sender, is the one
  place an event or log line is built. It drops the never fields by name, copies every other
  field of the line, replaces secrets and addresses in every string ([What never goes to
  Sentry](#what-never-goes-to-sentry)), and calls `decide` (the repeating rule, the source
  limits, the day's share, the line ceilings) before anything reaches `sentry_sdk`. No other
  code calls `sentry_sdk.capture_event`, `capture_exception` or `sentry_sdk.logger`; a test in
  each sender reads its code with `ast` and fails on any such call outside the gate.
- **Exceptions the library would catch itself go to the gate.** Each service sets its own
  `sys.excepthook` and `threading.excepthook` (*proposed* in `sentry.py`), which write the
  failure line (`unexpected_exit` in the main thread, `thread_failed` in another, with
  `thread` the thread's name), call the gate, write the record of faults sent at once, and
  flush (at most 2 s in the front server, 1 s in the slice service) before handing on to
  Python's own hook. **Required test
  (slice service, fast, fake sender):** a function run in a thread named as a slice job's
  (`orca-memory`) raises the same `RuntimeError` 1,000 times in 1,000 threads: at most one
  Sentry error and the repeat lines are captured, and never more errors than the share
  `SENTRY_ERRORS_PER_DAY`; a second test with 1,000 different messages gives the same, since
  a fault's name holds no text.
- Module variables `SENDER` (errors) and `LINE_SENDER` (log lines), replaced by `list.append`
  in tests (fixtures `sentry_sent`, `sentry_lines` in each component's `conftest.py`): **the
  fake sender**. No fast test of either component sends through the real SDK but the envelope
  test and the real-process tests.
- **With no DSN** (every suite, one machine), the gate, the records of faults sent, the ceilings
  and the progress lines run all the same; only the send is skipped. The front server's reduced
  form keeps its state bucket on the container's disk, so its record of faults sent is lost at
  each restart there.
- **The gate catches its own faults.** `route(line)`, which calls the gate, runs inside a `try` that catches every
  exception, prints `sentry: not sent: <exception class> building <event>` once a minute at
  most, counts `route_faults`, and returns; it never raises into a write. Test (each sender): a
  payload builder made to raise leaves the answer and the logged line unchanged.
- The transport counts each event or line the SDK drops (failed send, 429, back-off, full
  queue) in `sentry_drops`, printed once each as `sentry: not sent: <reason> (<category>)`.
- No flush inside a request. At a stop, one flush: the front server's of at most
  `SENTRY_FLUSH_S` = 2 s in its drain (`server.py`, inside its 45 s draining time); the slice
  service's of at most 1 s after `slice_service_stopped`, taken out of `STOP_END_S`, so the
  stop bound of 20 s, the end of the stop and the flush fit Railway's draining time of 30 s
  (`__main__.py` 61-67). Against a hung Sentry the last lines stay in the log bucket alone. One
  flush at a time (conventions brief, "One flush at a time").
- **The log bucket and Sentry.** Every line a service sends to Sentry is first written through
  its log's writer, so the log bucket holds it: the slice job's start, progress and finish
  lines (new `slice_job_progress` lines, and start and finish from today's `slice_job` lines),
  the front server's accepted line (today's `slice_submitted`), the run lines of sweeps and
  delivery jobs, slow-request and summary lines (`slow_request`, `request_summary`), early
  warnings (`early_warning`). Two kinds go to Sentry only: the lines the gate makes about its
  own counting (repeat lines, the held errors), whose underlying lines are already in the log;
  and the deploy command's, which has no log writer and prints its own log on the agent's
  screen.

**Where each sender routes.** The front server: `Log.write_as` (`front/src/penguin_front/log.py`)
calls `sentry.route(line)` after the line is kept, for its own lines, the relay's and the
connectors' telemetry. `Log.gather`, which keeps the slice service's gathered lines, does not
route: the slice service has already sent what it sends. The slice service: its one log sink,
`jobs.SafeLog` over `log_buffer.LogBuffer`, calls its own `sentry.route(line)` after the line
is buffered, so every line the slice service writes (the pool's, the routes', `_ToTheLog`'s)
passes the one door.

**The incident id** is made before the line is written, by the writer, for every event whose
row can make a Sentry error, whether or not a limit then holds it back: the front server in
`Log.write_as`, the slice service in `SafeLog`. It goes on the line as `incident`, so the
gathered line in the log bucket carries the slice service's own id.

## Where each stream goes

**Exceptions on the line.** Each writer of a failure line that holds an exception puts
`exception_class`, `exception_message` and `frames` on the line beside today's `trace` text,
from the exception object, through one helper in each component *proposed*
`errors.frames_of(exc)`. The router never parses `trace` text.

**Every event has a row.** *Proposed* `sentry.ROUTES` in each sender maps each event to its
row. A test in each reads its component's code with `ast` (the front server's: `penguin_front`
and the relay; the slice service's: `penguin_slice`), collects every literal event name passed
to a write, and fails naming each with no row; its message says "give the event a row in
`sentry.ROUTES`", never a fallback. An event with no row at run time is sent nowhere and
counted (`unrouted`), which the test makes unreachable.

**The front server's rows:**

| Component, events | Sentry |
|---|---|
| front `error`, code of kind `SERVICE` (`errors.py`), with an identity or from background work | Error |
| front `error`, `front.unexpected` (`incident`, `trace`) | Error, whoever asked |
| front `error`, code of kind `USER`, signed in | Line `user_failure`, warning |
| front `error`, `front.sign_in_unavailable` | Error, though no identity |
| front `error`, `front.sign_in_failed` with a trip open (no `why` from the trip), `front.onshape_unreachable` on the trip | Counts toward **sign-in failing** (below) |
| front `error`, `front.sign_in_refused`, `front.sign_in_limited`, `front.sign_in_failed` with no trip open | None |
| front `error`, any other code with no identity | None; counted by code on the sweep's finish line (`unsigned_errors`) |
| front `error` with a `delivery.*` code | By the relay's kind table: of kind service an error; of kind user, signed in, a line `user_failure` (the relay writes no line of its own for these) |
| front `error` with a `slice.*` code (a `PassedReport` of the slice service's answer) | None: the slice service's own line is the one sent |
| front `reduced_form`, hosted | Error, fingerprint by `what` |
| front `front_server_newest`, `front_server_took_up` finding a previous holder neither fresh nor stopped | Error **restarted without a stop** (below) |
| front `front_server_stood_down`, `start`, `stop` | Line `container` |
| front `slice_submitted`, not a repeat | Line `slice_accepted`, info: the accepted line (below, "Errors from the slicer") |
| front `sign_in`, `sign_in_trip` | Reset the sign-in count; otherwise none |
| front `refused`, signed in | Line `user_failure` |
| front `load` (the minute's line) | None; early warning `memory-high` at 75% of the container's limit |
| front `log_bucket_unwritable`, `log_lines_dropped`, `log_files_failed`, `slice_log_unavailable`, `sliced_file_lost` (a slice job that ended `done` whose sliced file was gone before it was stored: title `Sliced file lost before it was stored (front server)`, no finish line, since the slice service sent the slice job's), `slice_log_cursor_unwritten`, `slice_log_cursor_unreadable`, `slice_log_lines_dropped`, `slice_log_lines_unreadable`, `relay_start_failed`, `relay_stop_failed`, `loop_failed`, `following_failed`, `slice_use_failed`, `slice_record_unwritten`, `sliced_file_expire_failed`, `abandoned_writes_failed`, `newest_record_unwritten`, `newest_record_unread`, `newest_record_unrefreshed`, `record_unreadable`, `plate_needs_unreadable`, `plate_needs_unread`, `slices_entry_unreadable`, `previous_key_connectors_unlisted`, `connector_py_refused` | Error (repeating rule). `slice_log_unavailable` is **the slice service not answering** |
| front `slice_unknown`, or a `slice.file_gone` that finds no `stored` or `failed` record, for a followed slice job with no final report | **Slice job lost** (below): the slice job's finish line `lost` once for each slice job, and an error fingerprint `[front, slice_job_lost]` (repeating rule) |
| front `slice_log_process_changed` | Line `container`; not a trigger of a lost slice job (the following's ask is the one trigger) |
| front `stop_requests_cut`, `stop_storing_cut`, `stop_background_cut`, `answer_after_stop` | Line `container`, warning |
| front `panel_lines_dropped` | Line `user_failure`, warning, no code |
| front `loop_guard_tripped`; the page's line of a loop guard trip | Error, fingerprint by kind of call |
| front configuration lines: a saved configuration the front server cannot use; `configuration_history_failed` (from [editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design-details.md)) | Error (repeating rule) |
| front `sweep`, `sweep_failed`, `sweep_item_failed` | Sweep run lines; `sweep_failed` error; `sweep_item_failed` error by `state` and exception class, within the run's limit |
| front `onshape_call` | None; Onshape's calls left read for the allowance error |
| front `onshape_answer`, `onshape_token`, `onshape_renewal`, `part_uploaded`, `sliced_file_*`, `stream_*`, configuration edits, the panel's lines (`panel_lines.py`), `printer_messages_kept`, `printer_chosen`, `catalog_lost_shown`, `printer_profile_none`, `process_fallback_shown` | None |
| every gathered slice service line (`component` `slice`) | None: the slice service sent it |
| wizard `failure_report`, `what` of kind service | Error, fingerprint `[page, what, step]` |
| wizard `failure_report`, `what` of kind can act on | Line `user_failure` |
| wizard `failure_report` notes (`printer_case_shown`, `last_ending_badge_shown`, `last_ending_seen`, `source_chosen`), `drawing_report` | None |
| relay `record_write_failed`, `records_unread`, `record_unreadable`, `record_remove_failed`, `tick_failed`, `connector_request_failed`, `send_choice_failed`, `connector_in_two_groups`, `printer_unknown_to_relay` (from several printers) | Error (repeating rule); its exception's message and every text field pass the gate's replacement with the relay's values in hand (below) |
| relay exceptions while an addition, a change or a removal of a printer passes through | Error (repeating rule), the same |
| relay `printer_report_unread`, the printer's model seen | Error (repeating rule), fingerprint `[relay, printer_report_unread, model, field]`, within the connector's limit |
| relay `printer_report_unread`, the model not yet seen | Early warning `report-unread-not-yet-seen`, by model and field |
| relay `printer_model_not_yet_seen` (from [other Bambu Lab models](2026-12-15-other-bambu-models-design-details.md)) | Error **model not yet seen** (below), within the connector's limit |
| relay `printer_record_upgraded` (from [several printers](2026-12-15-several-printers-design-details.md)) | Line `container` |
| relay `delivery`, `delivery_stage`, `delivery_restored`, `delivery_ended` | Delivery job run lines |
| relay `delivery_quiet`, `connector_offline`, `printer_outage` | Line `printer_event`, info |
| relay `send`, `printer_message`, `pair`, `unpair`, `token_*`, `connection_change*`, `printer_ending`, `printer_notice`, `connector_request`, `print_stop_*` | None |
| connector telemetry, paired, `error` event | Error, connector limit, fingerprint `[connector, event, exception_class, top kept frame]`; its `message` and `detail` go as attributes after the gate's replacement, never into the title (below) |
| connector telemetry, paired, `warning` level | Early warning `connector-warning`, by connector, printer and event |
| connector telemetry, `info`, `note`, `connection_checked`, any report without a verified token | None |

**The slice service's rows:**

| Events | Sentry |
|---|---|
| `slice_job` `queued` | The slice job's start line |
| `slice_job` `running` | Starts the progress lines, each written as a `slice_job_progress` line and routed (below) |
| `slice_job` `done`, `failed`, `cancelled` | The slice job's finish line; a `failed` whose code is of kind service also an error, title `Slice job failed inside the service: <code> (slice service)`, fingerprint `[slice, <code>]` |
| `slice_job` `refused`, `part_upload` `refused`, `slice_http_refused`, with a code of kind can act on and a user key | Line `user_failure`; `slice.busy` also the early warning `slice-queue-full` |
| `slice_http_refused` with `slice.unknown_job`, `slice.not_ready`, `slice.file_gone` or `slice.bad_request` | Line `routine`, info: answers in ordinary work (after a restart, two front servers at a deploy), never an error |
| `slice_job` `refused`, `part_upload` `refused`, `slice_http_refused` with any other code of kind service (`slice.no_user_key`, `slice.bad_plate_configuration`, `slice.scratch_unwritable`, `slice.unexpected`, …) | Error (repeating rule), fingerprint `[slice, <code>, <subject>]` |
| `slice_http_error`, `http_server_message` with a traceback, `slice_sweeper_error`, `slice_cleanup_error`, `slice_file_delete_error`, `slice_service_orca_not_gone`, `slice_service_lines_not_gathered` | Error (repeating rule) |
| `unexpected_exit`, `thread_failed` (the service's own hooks, above) | Error (repeating rule), through the gate, before exit for the first |
| a setting refused at start | Error **slice service failed at start** (below). The slice service does not check Orca at start (today's start checks settings only); Orca missing is reported at the first slice job, `slice.orca_missing` |
| a record of running found unmarked at start | Error **slice service restarted without a stop** (below) |
| `slice_near_limit` | Early warning `slice-near-limit` |
| `slice_service_load` | None; early warning `memory-high` at 75% of the slice container's cgroup limit, read as the front server's `load.py` reads it; carries the minute's `sentry_drops`, `route_faults`, `lines_held` |
| `slice_service_started`, `slice_service_stopping`, `slice_service_stopped`, `slice_service_answers_cut` | Line `container` |
| `slice_repeat`, `part_upload` `stored`, `stored_again`, `file_deleted`, `expired`, `cancelling`, every other line | None |

**A code's kind** is read from each component's own table: the front server's `errors.py`;
the slice service's error code table (`slice/src/penguin_slice/errors.py`, which gains each
code's kind as `contracts/error-report.md`, "Every code and its kind", gives it); the relay's
codes (`delivery.*` are `user` but `delivery.request_too_large`, `service`). `reports.py`
gains each page `what`'s kind, as this table gives it (the first four not in the contract's
table, so their kinds are this design's):

| Page `what` | Kind | Sentry |
|---|---|---|
| `part_not_drawable` | Can act on (`wizard.part_not_drawable`) | Line `user_failure` |
| `storage_refused`, `storage_cleared`, `drawing_context_lost` | Can act on (the browser's settings or state; reloading helps) | Line `user_failure` |
| `layout_failed`, `page_failed` | The service's (`wizard.layout_failed`; a page's own fault) | Error, fingerprint `[page, what, step]` |
| `loop_guard_tripped` | — | Error, by its own row |
| `printer_case_shown`, `last_ending_badge_shown`, `last_ending_seen`, `source_chosen` | Notes | None |

`check_user_words.py` gains a check that every code of the slice service's and the wizard's
tables has the same kind there as in the contract.

**The reader** (`front/src/penguin_front/log_reading.py`): `REPORTS` loses `errors` and
`near-limit` with `report_errors`, `errors_figures`, `error_groups`, `report_near_limit` and
their tests; `--event error` still prints raw lines, and gains `--incident <id>` and `--code
<code>` filters. The module docstring, `front/README-details.md` "Reading", `CLAUDE.md`
"Deploying and reading production" and the guide change with it. `GET /favicon.ico` serves the
wizard's mark, `GET /robots.txt` serves `User-agent: *` and `Disallow: /`, both outside the
sign-in rule.

## Which failures are Sentry errors

**Sign-in failing.** *Proposed* `SIGN_IN_FAILURES_IN_A_ROW` = 3, counted in memory by the front
server across every address, reset by `sign_in`. At the third, one error, fingerprint
`[front, sign_in_failing]`, title `Sign-in failing: 3 in a row with none finished (front
server)`, carrying the codes of the three. Tests (front, fast): an Onshape stand-in that
refuses every token exchange gives one error at the third failure and none at the second; a
finished sign-in between the second and third gives none; three `front.sign_in_refused`, three
`front.sign_in_limited` and three callbacks with no trip open give none;
`front.sign_in_unavailable` gives one error with no identity; a hosted application made without
the Onshape settings gives one error `Front server in its reduced form: sign_in (front
server)`, and one that is not hosted gives none.

**Front server restarted without a stop.** The newest front server's record (`newest.py`,
`NAME`) gains `stopped_at`, written by the front server at work at the end of its drain
(`server.py`). At `claim` and at a take-up, the front server reads the record it replaces:
when that record has no `stopped_at` and its `refreshed_at` is older than `STALE_ROUNDS` ×
`every_s`, the holder died. One error, fingerprint `[front, restarted_without_stop]`, title
`Front server restarted without a stop: not seen from <refreshed_at> to <now> (front server)`,
times in Pacific, `HH:MM` for the same day, `Ddd MM-DD HH:MM` otherwise. Tests: a claim over a
fresh record sends nothing; over a stale one with `stopped_at`, nothing; over a stale one
without, one error; a record of a previous release (no `round`) sends nothing. **A known false
alarm:** a front server whose refreshes failed for longer than the stale bound (the state
bucket not answering) and is then replaced by a deploy is reported as restarted without a
stop; it stays a single error by the repeating rule.

**Slice job lost** (the front server). One trigger: the following of a slice job with no final
report ends because the slice service answers `slice.unknown_job` (`following.py`, the
`slice_unknown` line), or `slice.file_gone` with no `stored` or `failed` record found
(`_write_lost`). `slice_log_process_changed` is not a trigger. **Once for each slice job:** the
front server first writes *proposed* `sliced/sentry-lost/<job>.json` in the state bucket with
`if_absent`; only the front server whose write succeeds sends the finish line (`outcome`
`lost`, `job` and `run` the job id, `waited_s` and `duration_s` as far as it knows) and offers
the error, fingerprint `[front, slice_job_lost]`, title `Slice job lost with its slice service
process (front server)`, with the job ids (repeating rule: one outage, one mail). A write
refused because the mark exists sends nothing, so a restart of the front server and two front
servers alive at a deploy report a slice job once. A state bucket that cannot be written
sends anyway: at most once for each front server alive, two at a deploy, stated as the bounded
repeat. The mark goes after three days by the state bucket's lifecycle rule on `sliced/`. A
slice job that ended `done` and whose sliced file was then lost is `sliced_file_lost` (its own
error, above), never a `lost` finish line. **Not reported:** the front server and the slice
service both restarting together, since the following is in memory; Sentry shows the slice
service's start line with no finish. Tests (front, fast, the fake slice service and the
bucket's fake): an ask answered `slice.unknown_job` gives one finish line `lost` and one error;
the same slice job met again by a second front server on the same bucket gives none; a
`slice.file_gone` with a `stored` record gives none; a bucket that refuses the mark's write
gives one; a second loss in the same minute, a repeat line.

**Model not yet seen.** `printer_model_not_yet_seen` is one error for each model, fingerprint
`[relay, model_not_yet_seen, <model>]`, title `Printer of a model not yet seen: <model> first
reported by <printer name> (relay)`. `<model>` is kept only when it matches
`[A-Za-z0-9 ._-]{1,32}` (the form [several printers](2026-12-15-several-printers-design-details.md)
fixes), else `unreadable`. Its record entry has no seven-day forgetting and no weekly send
(`"once": true`); it is never sent again for that model. A record holds at most
`ONCE_ENTRIES` = 200 `once` entries (*proposed*); past it a new `once` fault is a log line, so
a connector that sends invented model strings neither grows the record without end nor spends
more than its connector's limit of 5 errors a day. The front server's record holds at most
`FAULT_ENTRIES` = 1,000 other entries (faults and early warnings): past it the held entry
seen least recently is let go first, then the entry seen least recently, and a fault let go
is new again when next heard, so a source of ever-new fingerprints cannot grow the record
either.

**Titles** (the mirror's report rule, brief section 2), under 100 characters:

| Source | Title |
|---|---|
| An error report of kind service | `<Job or request> failed inside the service: <code> (<component>)`; `<Job or request>` is `Slice job`, `Upload`, `Delivery job`, `Request` |
| An unexpected failure | `Unexpected failure: <exception class> in <top frame's function> (<component>)` |
| Background work | `<work> failed: <event> (<component>)`, e.g. `Log not written: log_bucket_unwritable (front server)` |
| Failure check | `Background work late: the <work> has not finished for <n> minutes (front server)`, `Background work failing: the <work> (front server)` |
| Slice service at start | `Slice service failed at start: <setting or what> (slice service)`; `Slice service restarted without a stop: not seen since <time> (slice service)` |
| Slice job lost | `Slice job lost with its slice service process (front server)` |
| Page | `Page failed: <what> on the <step> step (page)` |
| Connector | `Printer connector failed: <exception class> in <function> (printer connector)` |
| Sign-in, reduced form, front server restart, model | As above |
| Deploy | `Deploy failed: <step>, exit <code> (deploy)` |
| Limits | `Sentry errors held: <sender> reached its <n> today (<sender>)`; `Sentry errors held: <n> in <work> <run> (front server)` |
| Onshape allowance | `Onshape's allowance nearly spent: <n> calls left (front server)` |

`<component>` is `front server`, `relay`, `page`, `printer connector` (sent by the front
server) or `slice service` (sent by the slice service).

**Tags** on every error and line: `component` (`front`, `relay`, `connector`, `page`,
`slice`, `deploy`; named as the log line's own field, never "part", which is the user's word
for a part), `code_or_event` (a code from the contract or an event name from the sender's
`sentry.ROUTES`), `subject`, `release`, `incident` on errors. `user.id` the user key and
`user.username` the user's name when known; `group` the Onshape group's id. **`subject`** is
matched against *proposed* `SUBJECT_PATTERNS`, never free text: the route template (Flask's
`url_rule` in the front server, the slice service's route in `web.create_app`); for a request
no route matched, the method and the first segment of the path when it is one of the
component's fixed prefixes, else `other`; the work's name; the page's step. **Fingerprint**:
`[component, code_or_event, subject]`; for an unexpected failure `[component, exception class,
top frame's file, function]`.

**The names readers depend on** (the kinds of line, `component`, `code_or_event`, `job`,
`run`, `event`, `work`, `outcome`, and each kind's attribute names) are written by the two
services and the deploy command and read by `deploy/`'s Sentry commands. They are fixed in one
file, `contracts/sentry-events.md` with `contracts/examples/to-be-built/sentry-events.json`
(to be built), and the suites of `front/`, `slice/` and `deploy/` each read the example and
fail on a kind or attribute their code writes or reads that it does not name.

## Errors from the slicer

**Each sender says what it alone knows, joined by `job`.** The slice service never learns an
Onshape group's names (the rule of [the plate configuration](../../contracts/plate-configuration.md#from-a-profile-to-a-plate-configuration)
stands), so its events and lines carry the slice job's id and what it knows today: the user
key, the printer profile, filament and process names of the catalog it is given, counts,
sizes, stages, figures and Orca's reason. The front server sends one Sentry log line of its
own when it accepts a slice job, **the accepted line** (row kind `slice_accepted`, from the
`slice_submitted` line `slices.py` writes today, and not for a repeat): `job`, `group`,
`user_key`, `user_name`, `profile_name`, `plate_id`, `submission_id`. Both senders put the
slice job's id in the field **`job`** (the slice service's id as `POST /slices` answers it;
the front server's log line names it `slice`, and its Sentry line copies it into `job`); the
slice job's run lines carry `job` beside `run`, which equals it. A reader joins the two in
Sentry by `job` (`sentry-logs QUERY=job:<id>`, and `runs` does it for each slice job it
prints). **The profile's name** is not in the page's request today, so the front server reads
it from the Onshape group's configuration (*proposed* rule): among the profiles whose printer
profile, filament and process are the plate configuration's, those whose every override the
plate configuration holds with the same value; of these, the one with the most overrides. That
names every built-in profile correctly (PETG Structural and PETG Mount share their printer
profile, filament and process and differ in their overrides' values, `contracts/configuration.md`,
so a plate of one never holds the other's; PLA Standard's only override, supports on, is in
every plate of it). When the user changed a setting the profile itself sets, the profile no
longer matches: `profile_name` is `null`, `profiles_matching` gives the count (0, or 2 or more
for a tie), and `override_count` still shows the plate's settings. Tests (front, fast): a plate
of each built-in profile names it; a Structural plate with the walls changed gives `null` and
0. This is not double reporting: neither line repeats a field the other holds but `job` and
`user_key`.

**Every failed slice job's finish line** carries, from the `failed` line the pool already
writes (`jobs.py`, the final state's entry): `error_code`, `error_kind`, `error_detail` (the
slice service's own account and evidence, `errors.py` 152-158, which may name instances: the
known limit), the stage it failed
in (*proposed* `failed_stage`, the last `stage` before the final report), `orca_reason`
(today's: the lines Orca said, `result.json`'s `error_string` and `warning_message`, the debug
log's warnings, joined as `slicer.py` joins them), `orca_sentence` when present, `exit_code`
or `signal` (*proposed* fields beside `orca_reason`, from what `slicer.settle` decides),
`stop_note`, `memory_note`, and the figures of every finish line (below). Free-text fields are
cut at *proposed* `SENTRY_TEXT_CHARS` = 8,192 characters each, with `cut` true; the log bucket
keeps them whole.

**Slice service failed at start.** The slice service initialises its sender first, before it
reads any other setting, so a refused setting (`limits.SettingError`) or a work folder it cannot
write is sent through the gate as one error (fingerprint `[slice, start_failed, <setting or
what>]`), its record of faults sent written at once where the work folder allows, and flushed
(at most 1 s) before it exits with today's status. A DSN refused by the fail-closed check
cannot be sent, and is not.

**Slice service restarted without a stop.** *Proposed* `/work/sentry/running.json`
(`<work>/sentry/running.json`): `{"format": 1, "process", "release", "started_at",
"refreshed_at", "jobs": [<job ids waiting or running>], "stopped_at": null}`, written at start
after any record found is read, rewritten with each slice job's start and final state and with
each load line (every minute, `refreshed_at`), and given `stopped_at` after
`slice_service_stopped` (every way out of `serve` that writes it, the second stop included). A
new process that finds a record with `stopped_at` null sends one error, fingerprint `[slice,
restarted_without_stop]`, title as tabled, `refreshed_at` in Pacific, with the previous
`process`, `release` and `jobs`. A record it cannot read is written over and counted
(`running_record_unreadable`, a line, not an error). `service.clean_stale_scratch` leaves the
`sentry/` folder alone. **When it can know:** on one machine the work folder outlives the
process, so the report comes. On Railway it is believed not possible: `/work` is no volume, and
a container Railway restarts after a failure is believed to start from its image with an empty
`/work`, so the record is gone. The calibration run settles it (below, "When Sentry fails");
if the folder does survive there, the report comes there too, with no change to the code.

**Required tests, each producing the failure on purpose** (slice service, fast, the stand-in
Orca and the fake sender):

| Failure | Produced by | Expected |
|---|---|---|
| Orca fails with a reason (`slice.orca_failed`, `slice.empty_layers`) | The stand-in Orca writing a `result.json` with `error_string` and `warning_message` and a debug log warning | One finish line `failed` with `orca_reason` holding all three, the stage, `exit_code`; no error |
| Orca crashes (`slice.orca_crashed`) | The stand-in Orca ending on SIGSEGV | One finish line and one error with `orca_reason` and `signal` |
| Orca killed (`slice.orca_killed`) | The test sending SIGKILL to the stand-in Orca's group | One finish line and one error |
| Orca missing | `PENGUIN_SLICE_ORCA` naming no file, a slice submitted (not at start) | One finish line and one error `slice.orca_missing` |
| The scratch folder unwritable (`slice.scratch_unwritable`) | A work folder the test makes read-only, a slice submitted | One error carrying `error_detail`, the cause text |
| An exception in a slice job's thread, 1,000 times | As under "Each sender" | At most one error, then repeat lines |
| Timeout, out of memory | The stand-in Orca sleeping on the test's event past a time limit of 1 s; a ceiling of 1 MB | Finish line only (kind can act on), `time_share` or `memory_share` over 1 |
| An exception in a route | A route patched to raise `KeyError("PLANTED-PART-7f3a")` | One error `Unexpected failure: KeyError in <function> (slice service)`, message and traceback in it |
| An exception in a thread | The sweeper patched to raise | One error from `slice_sweeper_error` |
| An exception that ends the process | `serve` run as a subprocess with a hook that raises in the main thread, the DSN a loopback fake ingest | The fake ingest receives one error before the process exits, and the record of faults sent in the work folder holds its fault |
| A refused setting at start | `serve` as a subprocess with `PENGUIN_SLICE_TIME_LIMIT_S=abc` and a loopback fake ingest | One error naming the setting received; exit status 2 |
| A restart without a stop | A work folder holding `running.json` with `stopped_at` null and two job ids; `create_app` started on it | One error naming the two jobs; a record with `stopped_at` set gives none |
| A slice service process killed outright | Not testable in the slice service; the front server's slice job lost test above stands for it | — |

The subprocess tests run real processes on loopback with a hang guard and wait on the fake
ingest's event, never on a duration; they show what the fake sender cannot, that the SDK sends
before the process exits.

## A fault sent once, and when it is heard again

**The records of faults sent**, one per sender, same form:

```json
{"format": 1, "day": "YYYY-MM-DD", "errors_today": 0, "release_started": "<release>@<UTC ms>",
 "faults": {"<fingerprint joined by |>": {"first": 0, "last": 0, "sent": 0, "held": false,
 "once": false}}}
```

- **The front server's**, *proposed* `sentry/sent.json` in the state bucket. Read at start.
  Written by the background work of the front server at work (`newest.working`), never on a
  request's thread: changes collect in memory and a background round writes them at most once
  a minute, conditionally on the ETag; a refused write is read again and merged (union of
  faults, latest moments, larger count; the larger `errors_today` undercounts when two front
  servers both sent that day, harmless at these figures). It is also written at once, where no
  request waits, by the excepthook before an exception ends the process, so a front server
  that crashes in its first minute does not send its faults again at each of Railway's
  restarts. A stood-down front server keeps memory only.
  `release_started` is set by the first front server of a release to claim. **Unread at
  start**: until the record is read, the front server sends at most `SENTRY_ERRORS_UNREAD` = 5
  errors, then log lines.
- **The slice service's**, *proposed* `<work>/sentry/sent.json`, read at start, written by a
  thread of its own at most once a minute (the load line's thread), never on a request's
  thread, and at once at a start failure and in the excepthook before exit; `release_started`
  set at start when `release` differs from the record's. A record it cannot read starts empty.
  It survives a process restart wherever the work folder does.

**A fault is new** when it has no entry, or its entry is not `once` and any of: `last` older
than `RETAIN_S` = 7 days; `last` before `release_started`; `sent` older than `RESEND_S` = 7 days
while it still stands; `held` true and the limit that held it now allows.

**The order** (`sentry.decide(fingerprint, source)` in each sender), first match wins:

1. Not new: a repeat line, at most one a minute a fault (`REPEAT_LINE_S` = 60) with `count`
   since the last; counted against no limit; updates `last`.
2. New, and its source's limit spent: front server, `SENTRY_ERRORS_PER_RUN` = 20 for one sweep
   (one error at the run's end with `held`) and `SENTRY_ERRORS_PER_CONNECTOR_DAY` = 5 for one
   printer connector and UTC day, in memory, counting every error made from that connector's
   reports (its telemetry, and the relay's `printer_model_not_yet_seen` and
   `printer_report_unread` from its printers); slice service, one error for one slice job (its
   failure). A log line; entry `held`.
3. New, and `errors_today` = the sender's share: front server `SENTRY_ERRORS_PER_DAY` = 20,
   slice service `SENTRY_ERRORS_PER_DAY` = 10 (*proposed* setting names in each component). A
   log line, entry `held`; the first such in a day sends the one error `Sentry errors held`.
4. Otherwise a Sentry error; `sent`, `last` set, `held` false, `errors_today` + 1.

The two shares hold with no coordination: neither sender reads the other's record. The front
server's report limits (6 a minute a page, 30 a user, `reports.py`) come before all of it.

Tests (each sender, fast, moved clock): a fault every minute for 7 days: one error and repeat
lines; the same fault after `release_started` moves: one more; repeating 8 days: two; quiet 8
days then back: two; a share's worth plus one of new faults in a day: the share in errors, the
`held` error, one log line, and the last fault an error the next day; repeats leave
`errors_today` unchanged; a `once` fault never resends. Front server only: a sixth new fault
of one connector in a day: a log line, an error the next day; a connector reporting 50 invented
models in a day: 5 errors and no more, and at most `ONCE_ENTRIES` entries; a sweep's 21st new fault: a line,
and the run's end error with `held` 1; an unread record: the sixth error is a line. Slice
service only: a second process started on the same work folder reads the first's record, so a
standing fault sent by the first is a repeat line in the second of the same release.

**Resolving.** *Proposed* `make -C deploy sentry-resolve ISSUE=<id>` marks an issue resolved
through the API. The agent who deploys a fix runs it for the fix's issue; the regular look runs
it for each issue its ledger entry says was fixed and shipped, and writes the ids in the entry.
A forgotten resolve means a fault back after its fix lands in an open issue and mails nobody:
`sentry-recent` therefore marks each open issue that received an error after the last deploy
(`reopened after deploy, not resolved`), and the regular look lists those first.

## Long work: start, progress and finish

Every run line is a Sentry log line at `info`, attribute `event` `start`, `progress` or
`finish`, `run` (the job id, or the run id), `work` (`slice_job`, `delivery_job`, `sweep`,
`deploy`), `release`, `outcome` on `progress` (`running`) and `finish` (`ok`, `failed`,
`stopped`, `lost`), `duration_s`, `errors_sent`, `sentry_drops`, `lines_held`, and the work's
figures.

**The slice job's lines**, written by the slice service from its pool (`jobs.JobPool`) and the
`slice_job` lines it already writes (`PlateConfiguration.describe` and the final state's
entry):

| Line | Fields |
|---|---|
| Start (at `queued`) | `part_count`, `instance_count`, `parts_bytes` (the sum of the parts' `bytes` in the part store), `plate_bytes` (the plate configuration's Content-Length), `printer_profile` (the catalog's Orca printer profile name) and `nozzle_flow`, `filament` (the catalog's filament name), `process`, `override_count`, `supports`, `job`, `user_key`, `ahead`, `time_limit_s`, `memory_ceiling_mb`, `expected_s`, `estimated_peak_mb` |
| Progress (every `SLICE_PROGRESS_S` while `running`, written as `slice_job_progress`) | `job`, `stage`, `fraction` (Orca's, as the progress report has it, absent when none), `stage_s` (an object: each stage reached so far and the seconds spent in it, the current one to now), `elapsed_s`, `memory_kb` and `peak_rss_kb` (the watchdog's last reading, below), `memory_share` so far |
| Finish (at `done`, `failed`, `cancelled`) | `job`, `outcome` (`ok`, `failed`, `stopped` with `cancel_reason`), `error_code`, `error_kind`, `error_detail`, `failed_stage`, `orca_reason`, `orca_sentence`, `exit_code`, `signal`, `waited_s`, `orca_wall_s`, `orca_cpu_s`, `stage_s` (every stage), `peak_rss_kb`, `memory_ceiling_mb`, `memory_share`, `time_share`, `memory_note`, `stop_note`, `sliced_bytes`, `file_discarded` |

`stage_s` is to be built: the pool notes the moment of each stage change in `_progress`
(`jobs.py`) on its clock and keeps the durations beside the report; it is written on the
`done`, `failed` and `cancelled` lines too, so the log bucket has it. The progress lines run
from the pool's load line thread or a thread of their own (*proposed*), read the stage, the
fraction and `stage_s` from the pool's report under its lock, and stop when the slice job
leaves `running`, so no progress line follows a finish line (the mirror's `_Progress`,
conventions brief section 2).

**The memory figures, to be built.** Today the watchdog's readings live in `run_process`
(`slicer.py`): `sample()` reads `(resident, high-water)` for Orca's group and keeps only the
peak in a local `memory` dict, and the watchdog thread exists only when a memory ceiling is
set. To be built: `sample()` also stores its last reading as `(resident_kb, peak_kb)` in a
holder the slice job owns (one attribute written by the watchdog thread alone, read by the
progress thread without the pool's lock; a stale read costs one sample, 0.25 s). The progress
line carries `memory_kb` (the last resident figure) and `peak_rss_kb` (the peak so far). With no
ceiling set there is no watchdog and the progress line carries no memory figure; the slice
service always runs with one (2,000 MB by default, 6,000 MB hosted). Test: a stand-in memory
reader giving three readings; the progress line after them carries the last resident figure
and the highest peak.

**The interval.** `SLICE_PROGRESS_S` = 5 s, a setting of the slice service (*proposed*
`PENGUIN_SLICE_SENTRY_PROGRESS_S`, 1 to 3,600, refused at start otherwise). The figures it
rests on: the series measured on the slice container at Railway on Sat 2026-12-05 took 4.0 to
29.8 s ([the slice service's details, "Measuring on the slice container"](../../slice/README-details.md#measuring-on-the-slice-container));
the time limit is 240 s (`PENGUIN_SLICE_TIME_LIMIT_S`). So 0 to 5 progress lines for those
plates, at most 48 for a slice at the limit. Tests: on the fake clock, a slice job running
12 s sends progress at 5 and 10 s and none after its finish; a slice job of 3 s sends none and
its finish line has every stage's time.

**Delivery jobs, sweeps and deploys** (the front server and the deploy command):

| Work | Written from | Start | Finish figures | Progress |
|---|---|---|---|---|
| Delivery job | The relay's `delivery`, `delivery_stage`, `delivery_restored`, `delivery_ended` | `delivery`, `printer` (id), `printer_name`, `connector`, `connector_name`, `bytes` | How it ended, `fetch_s`, `upload_s`, `print_s`, `error_code`, the printer's fault text when the print failed | 60 s while fetching or uploading (bytes, share), `DELIVERY_PRINT_PROGRESS_S` = 600 s while printing (stage class, layer, percent); one line marked `restored` after a restart |
| Sweep | `sweep.py` | Run id | Its counts as the `sweep` line has them, plus `unsigned_errors` (counts by code), `slow_lines_held`, `sentry_drops`, `lines_held`, `route_faults`, `values_replaced` since the last | 60 s |
| Deploy | `penguin_deploy deploy` | Run id, services, commits | Each step's outcome and time, the check, the walk, the month's Sentry use | 60 s: the step |

**The run id**: 12 lowercase hexadecimal digits made at the start of a sweep or a deploy.

**The deploy command's sender** *proposed* `deploy/penguin_deploy/sentry_send.py`, standard
library only, posting envelopes with a timeout of 10 s; each log line carries a `trace_id` (32
random hexadecimal digits, one for the deploy's run) as the mirror's `sentry_report.py` does,
since a line without one was accepted and then dropped at the mirror. A failed step sends one error with the
step's name, exit code, time and the line number of its failure in the deploy's own printed
log; never a line of its output (which may print a credential's shape or a variable). It keeps
the step's exit status. Sentry down never stops a deploy.

**Ceilings**, each sender's own, per process and UTC day, past which a line is held, printed
once, and counted in `lines_held`:

| Sender | Ceiling | Figure | Sized from |
|---|---|---|---|
| Slice service | `SLICE_RUN_LINES_PER_DAY` start and finish lines | 4,000 | 2,000 slice jobs, ten times the expected 200 |
| Slice service | `SLICE_PROGRESS_LINES_PER_DAY` | 17,280 | One slice running all day at 5 s (86,400 / 5); with one Orca at a time (`PENGUIN_SLICE_MAX_RUNNING` 1) it is reached only by a fault |
| Slice service | `SLICE_OTHER_LINES_PER_DAY` (user failures, early warnings, repeats, container lines) | 1,000 | Under 50 a day expected |
| Front server | `RUN_LINES_PER_DAY` start and finish lines | 3,000 | 20 prints and 144 sweeps a day, with room |
| Front server | `RUN_PROGRESS_LINES_PER_DAY` | 10,000 | Fifty printers printing all day (50 × 144 = 7,200) plus transfers |
| Front server | `SLOW_LINES_PER_DAY` | 2,000 | Below |
| Front server | `OTHER_LINES_PER_DAY` | 3,000 | Under 150 a day expected |

A slice job's progress stops with it at the time limit, and a delivery job's print lines come
one each 600 s, so a stuck job's lines never cost a finish line.

## Slow requests

The front server only; the slice service's calls are seen from the front server's side.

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

**The summary line** (the mirror's latency summary, conventions brief section 1): every
`SUMMARY_S` = 300 s, for each type with at least one request in the interval, signed in or not
(not-signed-in requests are counted here only), `event` `summary`, `type`, `count`, the fixed
buckets `b_0_1`, `b_0_25`, `b_0_5`, `b_1`, `b_2`, `b_5`, `b_10`, `b_30`, `b_inf`, `p50_s`,
`p90_s`, `max_s`, `status_5xx`, `status_4xx`, `threads_max`. Sent from the background round, not
inside a request. About 1 kB; at most 9 types × 288 = 2,592 a day.

**Requests running slow**: early warning `requests-slow` when a summary of the page's ordinary
requests has `p90_s` over `SLOW_P90_ALERT_S` = 5.0 with `count` at least 10.

Not taken: the mirror's loop-stall line, which watches one event loop; waitress serves from a
thread pool, and `threads_in_use` on each line and `threads_max` on each summary show it full.

## Early warnings

An early warning is a log line at `warning`, `event` `early_warning`, `warning` one of, by
sender:

- slice service: `slice-near-limit` (its `slice_near_limit`), `slice-queue-full` (a `slice.busy`
  refusal), `memory-high` (its load line at 75% of the slice container's cgroup limit);
- front server: `memory-high` (`load` at 75% of the cgroup's limit, read as `load.py` reads
  it), `store-retrying` (at least 5 R2 retries in one run or one minute), `run-slow` (a sweep
  past 50% of its interval), `printer-messages-high` (a printer past 80% of the relay's 1 GB
  day for each printer), `requests-slow`, `report-unread-not-yet-seen`, `connector-warning`.

Each is sent once while it stands and remembered 7 quiet days in its sender's record of faults
sent. The Onshape allowance is an error once a Pacific year when Onshape's count of calls left
(the `onshape_call` line's) falls below `ONSHAPE_LEFT_ALERT` = 250.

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
at most. It creates no uptime and no cron monitor. Every call has a timeout. `setup` then
writes `PENGUIN_SENTRY_DSN` to each service marked `sentry_dsn`, and only those two.

Read commands, each `make -C deploy <target>`:

| Target | Prints |
|---|---|
| `sentry-repeating HOURS=` | Faults with repeat lines in the span, by sender: fingerprint, issue, first sent (Pacific), repeats in the span, last seen; read first by the look |
| `sentry-usage` | Accepted errors this billing month (from the 14th) for every project of the organisation and the total of 5,000; log bytes of 5 GB |
| `sentry-recent MIN=` | PenguinSlicer's issues with an error in the span, new or reopened marked, first and last seen in Pacific |
| `sentry-logs MIN= [QUERY=]` | PenguinSlicer's log lines, most accurate search mode (brief section 7) |
| `runs HOURS=` | Per `work`: finish lines ok, failed, stopped, lost, slowest, last; starts with no finish; slice jobs whose `time_share` or `memory_share` passed 0.8, each with Onshape group and job; failed slice jobs by `error_code` with their first `orca_reason` line |
| `requests HOURS=` | From summary lines, per type: requests, median, 90th percentile, max, 5xx and 4xx shares; then the twenty slowest from slow lines |
| `failures HOURS=` | `user_failure` lines grouped by part and code: count, users, first, last |
| `sentry-resolve ISSUE=` | Marks one PenguinSlicer issue resolved; refuses an issue of another project |
| `sentry-test` | One test error and one test log line through the hosted front server's sender (a route *proposed* reached only with the test identity's cookie, as the walk's), one of each from the deploy command, and one line sent from the background round, each with a mark; reads them back for up to 300 s; exits 1 on any not read back |

The slice service's sender is tested in the calibration run by *proposed*
`python -m penguin_slice sentry-test`, run inside the slice container from `railway ssh` as
the container's checks are ([the slice container's checks](../../slice/README-details.md#the-slice-containers-checks)),
which sends one error and one line with a mark; `sentry-test MARK=` then reads them back. No
route of the HTTP interface is added for it.

`deploy` prints `sentry-usage`'s total at its end, a warning line past 2,500; when Sentry does
not answer it prints `sentry: month's use not read` and goes on, never failing the deploy
(test against `FakeSentry` refusing). **The DSN's rotation:** *proposed* `sentry-setup
--new-key` makes a new client key for the project, `setup` writes it to both services, a
deploy of both follows, and then the agent revokes the old key through the API; the owner
revokes nothing. A leaked DSN is rotated this way.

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
| Gathering the slice service's lines | 60 s since `slice_log_gathered_at`, while no `slice_log_unavailable` stands (a silent slice service is that one error, not two) | Not judged here: `slice_log_unavailable` is already the error |
| The relay's rounds | 60 s since its last tick | `tick_failed` repeating |

The joints report gains `failing`: a list of `{"work", "reason": "late"|"failing", "since"}`,
empty when all is well; it still always answers 200, so the deploy check reads `failing` into
its report and is otherwise unchanged. Newly in `failing` is one error (repeating rule); leaving
it sends a log line. A stood-down front server runs no check; with none at work, nothing does,
and the restart error covers a holder that died.

## What never goes to Sentry

**The rule is a never list.** The gate copies every field of a line but the never fields below,
dropped by name at any depth; no field is withheld for not being listed, and no value is
checked against a form. The cause text of a failure goes: the slice service's `error_detail`,
the front server's `detail` (on `log_bucket_unwritable`, `log.py` 248-250, and every line that
has one) and `why` (on `slice_log_unavailable`, `gathering.py` 167, `slice_record_unwritten`,
`slices.py` 99-100, and every line that has one), `orca_reason`, `orca_sentence`, `stop_note`,
`memory_note`, `exception_message` and the traceback's frames, the printer's fault text, and
the printer connector's `message` and `detail`; each is cut at `SENTRY_TEXT_CHARS`, and each
passes the replacement below.

**The never fields, by name:**

| Never | The fields dropped by name |
|---|---|
| Part and instance names as fields | The plate configuration's `parts` and `instances` (the slice service's `slice_job` lines and `refused`'s `parts`); an error report's `where` (`part`, `instance`, `other_instance`, `missing_parts`); `part_uploaded`'s `name`; a sliced file's `file` name; the Onshape panel's picks (`picks`). The same names in free text are the known limit |
| Geometry and file contents | Every request body; the per-part mesh figures `size_mm`, `volume_mm3`, `triangles` and `sha256` of the slice service's lines (the counts and byte sums go) |
| Secrets | `access_code`, `code` (pairing), `token`, `cookie`, `authorization`, `code_hash`, `token_key`; every request header, cookie and query string (the sign-in return's `code` and `state` among them); a frame's local variables (`include_local_variables=False`; the envelope keeps no `request`) |
| Whole serial numbers | `serial`, `printer_serial`, `serial_mark`, and the printer's own messages (`printer_message`, never routed) |
| IP addresses | `address`, `printer_address`, `from`, `to`, `address_now`, `address_then`, the client's address (`X-Real-IP`, `client`); `scrubIPAddresses` set on the project as a second guard |

**The replacement, in every string.** After the fields are dropped, the gate walks every string
of the event or line (attributes, the exception's value, every frame's text, the title, the
body) and replaces with `[removed]`:

- the exact value of each secret the process holds: front server `PENGUIN_COOKIE_KEY`,
  `PENGUIN_RELAY_SECRET_KEY`, `PENGUIN_R2_ACCESS_KEY_ID`, `PENGUIN_R2_SECRET_ACCESS_KEY`,
  `PENGUIN_ONSHAPE_CLIENT_SECRET`, `PENGUIN_SENTRY_DSN` and its key part; the slice service
  `PENGUIN_SENTRY_DSN` and its key part; the deploy command `SENTRY_AUTH_TOKEN`, the DSN and
  the owner's values it holds;
- the cookie and `Authorization` values of the request in hand, and the user's Onshape tokens
  the request holds;
- each access code, whole serial number and address in hand on that path: the relay exposes
  *proposed* `relay.values_in_hand()`, the set of every serial number, address and access code
  it holds at that moment (the paired-printer records' `printer_serial` and entered address
  as loaded, the serials named by the syncs it is answering, the values of additions, changes
  and removals passing through), which the front server's gate reads at each event;
- anything shaped like an IPv4 address (four dotted decimal groups of 0 to 255) or an IPv6
  address (the RFC 4291 text forms, `::` shortening included), replaced by `[address]`, by
  the one rule of [Sentry's kinds and attributes](../../contracts/sentry-events.md#addresses-in-every-string),
  whose cases each sender's suite reads.

Every string is replaced whole before it is cut at `SENTRY_TEXT_CHARS`, so a value in hand
that runs across the cut never leaves in part.

Each replacement is counted in `values_replaced`. A serial number not in hand is not
recognised by shape (it has none a pattern could hold without catching ordinary words); the
paths that hold one are all named below, and each passes the values it holds.

**The paths that hold a whole serial number or an address**, each planted in the test below:

| Path | Events routed from it |
|---|---|
| The printer connector's telemetry | connector `error` and `warning` reports |
| The relay's sync with each printer connector (each sync names the serial, `contracts/relay-caller.md`) | `connector_request_failed`, `tick_failed`, `send_choice_failed`, `printer_report_unread`, `printer_model_not_yet_seen` |
| The relay's paired-printer records (`printer_serial`, the entered address, `delivery/relay/penguin_delivery_relay/service.py`) | `record_write_failed`, `records_unread`, `record_unreadable`, `record_remove_failed`, `printer_unknown_to_relay`, `connector_in_two_groups` |
| The relay's addition, change and removal of a printer (from several printers) | their failure lines and exceptions |
| The relay's connection changes (`connection_change*`, not routed themselves) | an exception raised while one passes |
| The front server's routes that take those values (`POST /api/printer/connection-change` and several printers' routes) | `front.unexpected` |

**What each kind carries** (a description of the lines as written, not a list the gate
enforces; the kinds and these attribute names are fixed in `contracts/sentry-events.md`).
Every kind also carries `component`, `code_or_event`, `subject`, `release`, `version`,
`user_key`, `user_name`, `group` (the Onshape group's id), and on errors `incident`, `title`;
the slice service never fills `user_name` or `group`, which it does not know. `serial_end`
(the last four characters) goes wherever a line has it.

| Kind | Fields beyond the common ones |
|---|---|
| `error` | `code`, `error_kind`, `exception_class`, `exception_message`, `frames` (each `file`, `line`, `function`), `detail` or `error_detail`, `why`, `route`, `method`, `status`, `job`, `run`, `work`, `printer`, `printer_name`, `serial_end`, `connector`, `connector_name`, `model`, `field`, `held`, `count`, `since`, `reason`, `what`, `step`, `calls_left`, `reduced`, `codes`, `exit_code`, `signal`, `step_name`, `setting`, `previous_process`, `jobs`, `orca_reason`, `failed_stage`, `thread` |
| `user_failure` | `code`, `error_kind`, `detail` or `error_detail`, `route`, `method`, `status`, `job`, `what`, `step`, `printer`, `printer_name` |
| `routine` | `code`, `route`, `method`, `status`, `job` |
| `slice_accepted` (front server only) | `job`, `profile_name`, `profiles_matching`, `plate_id`, `submission_id` |
| `container` | `boot`, `process`, `memory_limit_mb`, `cpus`, `stood_down`, `cut`, `how` |
| `printer_event` | `printer`, `printer_name`, `serial_end`, `connector`, `connector_name`, `delivery`, `state`, `since` |
| `connector` | `event`, `level`, `doing`, `exception_class`, `frames`, `message`, `detail`, `connector`, `connector_name`, `printer`, `printer_name`, `delivery`, `code` |
| `run` | `event`, `run`, `job` (slice jobs), `work`, `outcome`, the work's figures of the long-work tables |
| `slow` | `direction`, `type`, `route`, `method`, `status`, `duration_s`, `bytes`, `in_flight`, `threads_in_use` |
| `summary` | `type`, `count`, the buckets, `p50_s`, `p90_s`, `max_s`, `status_5xx`, `status_4xx`, `threads_max` |
| `early_warning` | `warning`, `share`, `limit`, `model`, `field`, `connector`, `printer`, `event` |
| `repeat` | `fingerprint`, `count`, `first_sent` |

**The allowed envelope** is a list of the library's keys, not of PenguinSlicer's fields; it
stops a library feature switched on later from adding a field. `before_send` keeps only
`event_id`, `timestamp`, `platform`, `level`, `release`, `environment`, `message`,
`exception` (values of `type`, `value` (the `exception_message` after the replacement) and a
`stacktrace` of `frames` with `filename`, `lineno`, `function`, `in_app` only), `tags`,
`fingerprint`, `user` (`id`, `username`), `contexts.runtime` and `contexts.trace`, `extra`
holding the line's fields after the gate.

**What a log line needs to be accepted and kept** (`sentry-sdk` 2.78.0 as pinned): the log
handed to `before_send_log` has the keys `severity_text`, `severity_number`, `body`,
`attributes`, `time_unix_nano`, `trace_id` and `span_id` (`sentry_sdk/logger.py` 56-62); the
scope fills `trace_id` (`Scope.apply_to_telemetry`), and the batcher reads `time_unix_nano`,
`severity_text` and `severity_number`, adds the attributes `sentry.severity_number` and
`sentry.severity_text`, and sends `trace_id` when present (`sentry_sdk/_log_batcher.py`
22-42). `before_send_log` therefore keeps all seven keys, removes no attribute whose name
begins `sentry.` (the library's own: severity, release, environment, the library's name and
version, `sentry.message.*`), and applies the gate's never fields and replacement only to the
other attributes and the body. **Seen** at the mirror: a line without a `trace_id` was accepted
with 200 and then counted invalid ([the Sentry brief](../orchestration/before-other-teams/sentry-brief.md),
section 7). **Believed:** that the other six keys and the `sentry.*` attributes are all Sentry
needs, and that nothing else the library would add is required. The calibration run settles it
against real Sentry before the first deploy is called done: `sentry-test` sends one line from
each service and from the deploy command through the real `before_send_log`, and reads each
back; a line not read back within 300 s fails the run and the deploy is not done. The envelope
test holds `before_send_log` to exactly these keys, so it fails if one is stripped.

**The printer connector's frames and class**: today's `error` event carries `kind` (the
exception's class), `where` and `trace` (`module:function:line`, newest last, joined by ` > `;
`delivery/README-details.md`, "Connector telemetry"). When the front server packs the
connector's code (`connector_files.pack`), it reads that code with `ast` and keeps the set of
`module:function` pairs and of class names it defines. The relay keeps a frame of `trace` only
when its `module:function` is in that set and its line is a whole number under 100,000; frames
of the printer library or of any other form are dropped and counted (`frames_dropped`). It keeps
`kind` only when it is the name of one of Python's built-in exceptions or a class of that set;
else `exception_class` is `other`. The title is built from those alone, so nothing a connector
sends as text reaches a mail's title. Its `message` and `detail` go as attributes after the
gate (the connector's address fields dropped by name, the serials and addresses the relay holds
for that connector's printers replaced, any address shape replaced). No change to the
connector or its contract.

**The planted-values test**, at the lowest level of each sender, one test each. Planted: the
part name `PLANTED-PART-7f3a`, the file contents `solid PLANTEDSTL7f3a`, the access code
`PLANTEDCODE01`, the token `PLANTEDTOKEN7f3a`, the cookie `penguin=PLANTEDCOOKIE7f3a`, the
serial number `0938PLANTEDSNQZXW`, the IPv4 address `192.0.2.77` and the IPv6 address
`2001:db8::77` (documentation ranges), and each secret the process holds set to a planted value
(`PLANTEDKEY7f3a` for the cookie key, the R2 keys and the DSN's key). On every path, each kind
is planted twice: as a field of the line (in a never field by its name, and in an ordinary
text field such as `detail` or `why`), and in an exception's message raised on that path. The
serial number and the address are given to the path as values it holds (in the relay's
records, its sync or its addition), as in use. The test asserts none of them is in any
captured payload's JSON (`sentry_sent`, `sentry_lines`, titles, tags, fingerprints, the
exception's value); `QZXW` may appear, and the part name may appear only in free text. **It
must be able to fail for each kind:** run again with the gate's replacement turned off (a test
switch), it fails naming each of the secrets, the serial number and both addresses; run with
the never fields not dropped, it fails naming the part name as a field and the file contents.
The slice service, whose gate also passes only the contract's attributes, has a switch for
each of its two protections: with the never fields not dropped it fails naming the part name
held inside a contract attribute, and with every field passed it fails naming the part name in
a field the contract does not name.
Paths:

- front server: every event of its `sentry.ROUTES`, through `Log.write_as`, and a request to a
  route that raises with the cookie, an `Authorization` header and the query string planted;
- front server, the gathering: slice service lines holding all the values, gathered through the
  real `gathering` with the fake slice service: nothing sent at all;
- relay, each path of the table above: a sync naming the planted serial whose handling raises
  (`connector_request_failed`, `tick_failed`, `send_choice_failed`); a paired-printer record
  holding the serial and the address whose write and read fail (`record_write_failed`,
  `records_unread`, `record_unreadable`, `record_remove_failed`); a report with an unread field
  (`printer_report_unread`); an addition, a change, a removal and a connection change whose
  processing raises `ValueError` with the serial, the address and the access code in its
  message;
- connector: a telemetry request with every value in every field, `kind`, `where` and `trace`
  included (a frame `PLANTED-PART-7f3a:run:12` and one
  `penguin_delivery_connector.sync:Bracket7f3a:3`);
- page: a failure report with every value in `detail` and every free field;
- slice service: every event of its `sentry.ROUTES` through `SafeLog`, from a plate
  configuration whose part and instance names are the planted part name, uploaded with the
  planted contents, with the planted values in the request's headers and query, a too-close
  failure whose `error_detail` names the planted instance (it arrives: the known limit), an
  exception in a route and one in a slice job's thread with the planted DSN key and an address
  in their messages (neither arrives);
- deploy: a failing step whose output holds every value; the error holds only name, exit code
  and time.

**The envelope test** (each sender): a real `sentry_sdk` and an in-memory transport; an
exception raised in a function whose local holds the planted part name; assert the envelope's
keys, at every depth, are within the allowed envelope, and that the value appears nowhere.

**The real-process test** (front, port 0, loopback): the real front server under waitress with
`PENGUIN_SENTRY_DSN` naming a loopback fake ingest and `PENGUIN_SENTRY_LOG_FLUSH_S` 0.05, so no
wait is the library's 5 s; one request that raises, with the planted
values in its query string, a header, a cookie and its body. It shows the SDK initialises, the
error reaches the fake with none of them and no `request`, a line sent from the background
round after the answer reaches it, and a fake that never answers holds no request. It shows
what no fake sender can: the real SDK, transport and server threads together. It waits on
events, never durations. The slice service's subprocess tests (above) are its counterpart.

## When Sentry fails

- A refused, timed-out or dropped send changes no answer and no run's outcome; printed
  `sentry: not sent: <reason>`, counted in `sentry_drops` (the front server's sweep finish
  line; the slice service's `slice_service_load` line, a field added to it).
- A stuck Sentry: a real SDK with a transport whose send waits on an event the test releases;
  requests are answered and runs finish while it waits (each sender); the hang guard `HANG_S` =
  10 bounds only a broken test, and says so.
- The router's own fault: above, in "Each sender".
- The records of faults sent: written in background work, or at once in an excepthook or a
  start failure where no request waits; a test with a store that hangs
  on writes (the state bucket for the front server, a work folder whose write waits on an event
  for the slice service) shows a request answered while the write waits.
- Tests reach no Sentry: `PENGUIN_SENTRY_DSN` empty in every suite (each `conftest.py` refuses
  a non-loopback DSN), the joined suite's servers run with none, and `penguin_deploy`'s Sentry
  commands are tested against `FakeSentry`.

**The calibration run** (an agent, once): read-only calls first, their answers saved under
`deploy/tests/data/sentry/` and each behaviour of `FakeSentry` marked SEEN or BELIEVED; then
`sentry-setup`, then `setup` (the DSN to both services); after the build's deploy,
`sentry-test` and the slice service's `sentry-test` in its container, each reading back its
log lines (which settles what a log line needs, above, before the first deploy is called done);
then `sentry-resolve` on the test issue and `sentry-test` again, recording whether a mail came:
no command reads the alert's fire history, which Sentry's public interface documentation does
not offer ([the backlog's entry](../plans/penguin-slicer-plan.md#reading-the-alerts-fire-history)),
so the owner is asked, once, whether two mails arrived.
Whether the slice service's work folder survives a container restart: while nothing slices, it
writes a marker file in `/work` from `railway ssh`, ends the slice service process with
SIGKILL, and after Railway's restart looks for the marker and for the restart error. It reads
`sentry-usage` before and after. The record goes in a build record under
`docs/orchestration/`.

## What is kept where, and who can see it

Sentry: the project's events and lines, for Sentry's retention on the free plan (believed:
errors 30 days, logs 30 days; not read). R2 log bucket: unchanged, 90 days. The slice
service's work folder: its two small records, gone with the container. The Sentry
organisation's members: the owner alone (the setup refuses otherwise). Readers: the owner, and
agents holding `SENTRY_AUTH_TOKEN`.

## Older versions together

The page: no contract shape changes, and no mark is kept in the browser's storage. The printer
connector: no change; the relay reads today's `kind`, `where` and `trace`; the printer's id on
its reports comes with [several printers' upgrade](2026-12-15-several-printers-design.md#the-moment-this-ships-one-printer-connector-release),
and a report without it is sent without `printer`. The front server and the slice service:
no request changes between them. The slice service is deployed first (`order = 1`), so for
the minutes between the two deploys its slice jobs have no accepted line to join, and nothing
else differs.

## Fitting the free plan

Line sizes from the mirror (brief section 3; conventions brief section 1): a start line about
470 bytes, a finish line 1,120 to 1,310, a slow line about 750, a test line 380; PenguinSlicer's
are taken as 0.5 kB (start), 1.3 kB (finish; a failed slice job's with Orca's text up to about
10 kB), 1 kB (progress, summary, other), 0.75 kB (slow).

| Stream | Expected a day | Ceiling a day |
|---|---|---|
| Errors | Under 1 (the first look's week: 0) | 20 front server, 10 a slice service process, and each sender's `held` error |
| Slice job start and finish lines | 200 × 1.8 kB = 0.36 MB | 4,000 lines; at 2 kB average, 8 MB |
| Slice job progress lines | 200 × 3 × 1 kB = 0.6 MB | 17,280 (17.3 MB) |
| Sweep run lines | 144 × 1.8 kB = 0.26 MB | Within the front server's 3,000 run lines (3.9 MB) |
| Delivery job run lines | 20 × 1.8 kB = 0.04 MB | Within the same |
| Delivery and sweep progress lines | 20 prints × 60 = 1,200 (1.2 MB) | 10,000 (10 MB) |
| Summary lines | About 3 types × 144 intervals = 0.43 MB | 2,592 (2.6 MB) |
| Slow lines | Not known | 2,000 (1.5 MB) |
| User failures, early warnings, repeats, container, connector lines | Under 0.15 MB | 3,000 front server + 1,000 slice service (4 MB) |

A month as expected: about 3.1 MB a day, 95 MB, under 2% of 5 GB. At the ceilings: errors 30 a
day plus the `held` errors and deploys, about 1,000 a month of the shared 5,000; lines about
47 MB a day, 1.4 GB a month (28%): slice jobs 25 MB a day, delivery jobs, sweeps and deploys
14 MB, requests 4 MB, other 4 MB. Every ceiling is per process, so a month of deploys or
restarts can pass that column; the answer stays inside both allowances. The first look's week
(`docs/error-looks.md`): 103 error lines, 99 without a signed-in user, 2
`delivery.connection_change_unavailable` (user), 2 `printer_case_shown` (page notes): 0 errors,
2 lines. Not in Sentry: printer messages, 6,951 bytes a line for the idle H2S's 14 kB status,
13 MB in half an hour before the filter ([what the H2S sends](../orchestration/printer/h2s-messages.md)),
up to 1 GB a day a printer.

## New entities and identifiers

| Entity | Identifier | Durability | Documented | Rename or lifecycle |
|---|---|---|---|---|
| Sentry project | Slug `penguinslicer`, for both senders | Durable | `deploy/settings.toml` `[sentry] project` | A rename is a settings change, `sentry-setup` and `setup`; a new DSN follows |
| Front server's record of faults sent | `sentry/sent.json` in the state bucket | Durable, 7 days of content but `once` entries | The front server's details | Rebuilt from nothing if lost, at most 5 errors until read |
| Slice service's record of faults sent | `<work>/sentry/sent.json` | With the work folder | The slice service's details | Starts empty in a new container |
| Slice service process's record of running | `<work>/sentry/running.json` | With the work folder | The slice service's details | Rewritten at each start |
| Lost slice job's mark | `sliced/sentry-lost/<job>.json` in the state bucket, written `if_absent` | Three days, by the lifecycle rule on `sliced/` | The front server's details | None |
| Fault | Fingerprint, as above, first part the sender's `component` | Derived; key of the records and of Sentry's grouping | This file | A rename of a code (which the contract forbids), route, function or file makes a new fault: one more mail |
| Incident | 12 lowercase hex, `secrets.token_hex(6)` as the front server's `app.py` makes it today, made by each sender | Ephemeral; on the Sentry error and the log line | `contracts/error-report.md` and `contracts/slice-http-interface.md` (to be built: the log line's `incident`) | None |
| Run | 12 lowercase hex for a sweep or a deploy | Ephemeral | This file | None |
| Newest record's `stopped_at` | UTC milliseconds | With the record | `newest.py` | None |

## Shapes that pass between components

For the contracts, each under "To be built" with its example under
`contracts/examples/to-be-built/`:

- **[The slice service's HTTP interface](../../contracts/slice-http-interface.md):** no new
  request or header. On `GET /log` lines: `incident` on a line that made a Sentry error,
  `stage_s`, `failed_stage`, `exit_code`, `signal` on the final lines, `exception_class`,
  `exception_message` and `frames` on exception lines, `sentry_drops`, `route_faults` and
  `lines_held` on `slice_service_load`. Additions only, as the contract's rule for old and new
  versions allows.
- **A new contract, `contracts/sentry-events.md`,** with
  `contracts/examples/to-be-built/sentry-events.json`: the kinds of Sentry error and line, the
  tags, and the attribute names the senders write and `deploy/`'s commands read, `job` among
  them (the slice job's id as `POST /slices` answers it, in every event and line of both
  services that concerns a slice job). The suites of `front/`, `slice/` and `deploy/` read the
  example and fail on a kind or attribute they write or read that it does not name.
- **The settings `PENGUIN_SENTRY_DSN` and `PENGUIN_SENTRY_REQUIRED`** and the table key
  `sentry_dsn`, written by `deploy/` and read by the two services: fixed names, in the
  hosting guide's table of settings beside the others.
- **[The plate configuration](../../contracts/plate-configuration.md):** unchanged. An Onshape
  group's names never reach the slice service.
- **[The error report](../../contracts/error-report.md):** `incident` on the log line of a
  failure that made a Sentry error; each slice service code's kind, which the slice service's
  table now holds too.
- The relay's lines ([the relay and its caller](../../contracts/relay-caller.md), "The log"):
  `error_kind` on a line that carries `error_code`.

## Principles, adversaries and assumptions

**Principles touched.** "Supportable from the server" amended: the log keeps everything, and
Sentry is where faults are heard (the requirement's text gains one sentence). "Tests" conforms
(no test reaches Sentry, no real wait). "Deploys" conforms (no sender holds a request; a restart
loses at most the queued lines, which the log bucket has). "Retrying" conforms: the SDK's own
back-off is inside the transport; PenguinSlicer adds no retry. Architecture, "Reading what
happened" and "Security", amended: Sentry is a second place holding users' names and keys,
document names, Onshape group ids, the names an Onshape group gives, the last four characters
of serial numbers and error free text, at an outside service, sent by two services. "No log
line holds a secret, a token, a pairing code or a part's geometry" conforms, extended for
Sentry by the never list. The page sends nothing to any outside service: conforms. The
printer connector talks only to the relay: conforms. The slice service talks to Sentry, its
first outside service: the architecture's "what runs where" gains it. Single
source: a code's kind lives in its component's table and in the contract, held by
`check_user_words.py`; thresholds in each component's settings; Sentry's names in
`settings.toml`; the routing in each sender's `sentry.ROUTES`, held by its test; the kinds and
attribute names in `contracts/sentry-events.md`, held by the three suites.

**Adversaries each mechanism defends against**:

| Mechanism | Adversary | Without it |
|---|---|---|
| Not sending failures of clients not signed in | Anyone on the internet (probes, crawlers) | 99 errors a week of nothing, spending the shared 5,000 and burying real mail |
| Counting sign-in failures only on a trip this front server opened | The same | A forged callback mails the owner; even so the repeating rule bounds it to one a week |
| Each sender's day share and the run and connector limits | A fault of PenguinSlicer's own code in a loop; a hostile connector of a signed-in user | One loop spends the organisation's month in a day, blinding the mirror too |
| The gate's never fields, its replacement in every string, the allowed envelope and the planted-values tests | A future change of PenguinSlicer's own code that adds a field, quotes a value in an exception or switches a library feature on | A secret, serial or address reaches an outside service |
| The one gate, no library integration capturing by itself | A fault raised in every slice job's thread | One ordinary bug spends the shared 5,000 in weeks |
| Titles built from a connector's class and kept frames only | A connector modified on a user's computer | Free text in a title that mails the owner |
| Only paired connectors' telemetry reaches Sentry | Anyone posting telemetry without a token | Unproven reports spend the allowance |
| The DSN kept out of the repository | Anyone reading the public repository | Errors sent past every limit, each new title mailing the owner |
| `sentry-setup` and `sentry-resolve` refusing other slugs | A fault of the command itself, holding a token that reaches the mirror | The mirror's projects, issues or mail rule changed |

No mechanism defends against the owner or a user of the same Onshape group.

**Load-bearing assumptions about outside systems**:

| Assumption | Rests on | Seen or believed | If wrong |
|---|---|---|---|
| The free organisation accepts 5,000 errors a month | The mirror's `sentry-usage` | Seen at the mirror | Figures of the design move |
| 5 GB of log lines a month, counted in bytes as sent | The free plan's terms as the mirror's design read them | Believed | The fitting table changes; the lines' share stays under a third |
| Sentry refuses errors past 5,000 a month, with 429 | Sentry's documents, not read here; the mirror never spent them | Believed | No mail for new faults for the rest of the month; `sentry_drops` shows it; the warning at 2,500 comes first |
| Sentry mails on an issue's first event | The mirror's first test errors | Seen at the mirror | No mail; the calibration run shows it |
| Sentry mails on an event for a resolved issue, not for an open one | The mirror's alert workflow's triggers | Believed | A fault back after its fix is heard only at the look; the calibration run tests it |
| The free plan cannot change the mail | The mirror's `DEPLOY.md` | Believed | Titles could carry less |
| A Sentry log line never mails | The mirror's design | Believed | More mail than designed |
| The free plan has no limit for one sender | The mirror's design | Believed | A second bound exists; nothing breaks |
| A log line's attribute takes 8,192 characters | Not read | Believed | Orca's longer text is cut at Sentry's own bound; the log bucket keeps it whole |
| The SDK's log lines leave in batches within about 5 s | The library's batcher as read at 2.78.0 | Believed | A lost slice job's last progress line in Sentry is older; the finish line `lost` still comes |
| Spike protection is set on a project and bounds a flood | The mirror's setup sets it per project | Seen that it is set; believed that it bounds | The DSN kept private is the main bound |
| The free plan's one uptime monitor is the mirror's | The mirror's setup and the free plan's terms as read there | Believed | A monitor on the failure check becomes possible; the owner decided against one for now |
| A free organisation may hold a third project | The mirror holds two | Believed | `sentry-setup` reports `refused (...)` and the run stops; the owner is asked |
| The library started bare adds no field by itself | The mirror's settings at 2.78.0 | Seen at the mirror for its settings; here `attach_stacktrace`, `environment`, the user and the services' own excepthooks differ | The envelope test fails |
| A log line needs the seven keys of `before_send_log` and the library's `sentry.*` attributes, and no more | `sentry-sdk` 2.78.0 read (`logger.py`, `_log_batcher.py`); the mirror's dropped line without `trace_id` | Seen at the mirror for `trace_id`; believed for the rest | Lines are dropped after a 200; the calibration run's read-back fails before the first deploy is called done |
| Background threads run at Railway between requests | The front server's log file every minute and gathering every 5 s, seen in the joints report after every deploy since Sat 2026-12-05 | Seen for those threads; believed for the SDK's batcher, and for the slice service's threads (its load line every minute is seen in the log) | Lines wait for the next flush; `sentry-test` reads back a line sent from the round |
| The slice service's work folder survives Railway restarting a failed container | Not read | Believed not | The restart without a stop is not reported by the slice service; the calibration run shows which |
| The slice service reaches Sentry's ingest host from Railway's network | The front server's outbound calls to R2 and Onshape from the same project | Believed | The slice service sends nothing; `sentry-test` in its container shows it; the slice service's own log at Railway still holds everything |
| Log lines readable about 61 s after acceptance, read back only by the most accurate search | The mirror's calibration (brief section 7) | Seen at the mirror | `sentry-test` waits longer |
| A log line accepted (200) may still be dropped | The mirror (brief section 7) | Seen at the mirror | Only a read-back proves delivery |
| The alert must be linked to the project's own issue stream | The mirror (brief section 7) | Seen at the mirror | No mail; `sentry-setup` checks the link |
| `SENTRY_AUTH_TOKEN` can create projects, workflows, read a DSN and resolve issues | The mirror's setup made two projects and a workflow and wrote DSNs with it | Seen for the first three; believed for resolving | `sentry-setup` or `sentry-resolve` refuses, naming the scope; then the owner widens the token |
| The billing month starts on the 14th | The mirror's `sentry-usage` | Seen at the mirror | The usage figure's span shifts |
| The usage reading shows a third project's use | The mirror's two | Believed | `sentry-usage` shows the organisation's total only |
| `scrubIPAddresses` takes effect | Accepted as a setting at the mirror | Seen accepted; believed effective | No address is in the allowed envelope anyway |
| The free plan's retention (30 days) | Belief | Believed | Older issues are read from the log bucket by incident id |
| Railway lets a stopping container flush (2 s front server, 1 s slice service) | The front server's draining time of 45 s; the slice service's 20 s bound and `STOP_END_S` inside 30 s | Seen for the drains | Lines of the last seconds stay in the log bucket only |

## What the owner must do

Nothing, as planned. An agent runs `sentry-setup` with the `SENTRY_AUTH_TOKEN` already in its
environment, then `setup`, which writes each service's DSN at Railway. Brought to the owner
only: the free organisation refusing a third project, or the token lacking a scope, with what
was refused; and, once, whether two mails arrived, if the calibration run cannot read the
alert's fire history through the API.

## The code as built, and what is to be built

**True of the code as built**, which this design rests on:

- The front server writes its own, the relay's and the connectors' lines through
  `Log.write_as` and keeps the slice service's through `Log.gather`
  (`front/src/penguin_front/log.py`), gathering them every `LOG_GATHER_S` (5 s) from
  `GET /log?after=<n>` (`gathering.Gatherer`), adding the Onshape group from the following, and
  writing `slice_log_process_changed` when the slice service process changes
  ([the front server's details, "The log"](../../front/README-details.md#the-log)).
- The slice service holds no credential for the buckets; every line goes through `jobs.SafeLog`
  into `log_buffer.LogBuffer` (10,000 lines) and on to stderr under `serve`
  ([the slice service's details, "The log the front server collects"](../../slice/README-details.md#progress-cancellation-and-cleanup)).
  It knows the user key but not the Onshape group, the user's name or a profile's name, and
  this design keeps it so. The front server writes `slice_submitted` (`user_key`, `group`,
  `slice`, `plate_id`, `submission_id`, `state`, `repeat`) when it accepts a slice job
  (`slices.py`); it does not know the profile's name, which the page's request does not carry.
- `/work` is the slice container's own folder; `deploy/settings.toml` gives the slice service
  no Railway volume.
- The slice service's `slice_job` lines carry `ahead` at acceptance, and on a final state
  `waited_s`, `part_count`, `instance_count`, each part's `bytes`, `sliced_bytes`,
  `orca_wall_s`, `orca_cpu_s`, `peak_rss_kb`, `time_limit_s`, `memory_ceiling_mb`,
  `orca_reason`, `memory_note`, `stop_note`; `slice_near_limit` at 80% of a limit;
  `slice_service_load` every minute (`jobs.LOAD_LINE_INTERVAL_S`).
- Orca's progress comes through `--pipe` as one message per stage, mapped by
  `slicer.ORCA_STAGES` to the progress report's stages; its reason is read from `result.json`
  (`error_string`, `warning_message`) and its debug log before the scratch folder is removed;
  peak memory is the watchdog's `VmHWM` reading (`slicer.group_memory_kb`, every 0.25 s and
  after each progress message).
- A setting the slice service refuses stops it at start with exit status 2 and a message
  naming the setting (`slice/src/penguin_slice/__main__.py`).
- `deploy/settings.toml` gives each service its variables, the front server's owner secrets
  and made keys; `setup` writes them to Railway; the slice service is deployed first.
- The figures: the eleven plates measured at Railway took 4.0 to 29.8 s; the time limit is
  240 s; the hosted memory ceiling 6,000 MB.

**To be built:**

- Both senders (`sentry.py` in `front/` and `slice/`), `sentry-sdk` in both projects, the
  settings and the fail-closed check in both, `[sentry]` and `sentry_dsn` in
  `deploy/settings.toml`, `setup` writing the DSN to both services.
- The front server's routing from `Log.write_as` only; `Log.gather` routes nothing.
- The slice service's routing from `SafeLog`, its slice job start, progress and finish lines,
  `stage_s` and `failed_stage` in the pool, `exit_code` and `signal` beside `orca_reason`,
  `job` on every Sentry event and line about a slice job, its records in `<work>/sentry/`, the
  start failure and restart errors, its own `sys.excepthook` and `threading.excepthook`, the
  watchdog's last reading handed to the slice job for the progress line.
- The gate in each sender (never fields, the replacement in every string, `values_replaced`),
  the relay's `values_in_hand()`, `contracts/sentry-events.md` and its example.
- The front server's accepted line (`slice_accepted`, from `slice_submitted`, with the
  profile's name found in the configuration), the slice job lost finish line and error with its
  mark, `sliced_file_lost` as its own error, and the `routine` lines.
- Each component's kind table for its codes (the slice service's `errors.py`, `reports.py`) and
  the check in `check_user_words.py`.
- Every other item of the design: the records of faults sent, the repeating rule and the
  shares, run lines of delivery jobs, sweeps and deploys, slow and summary lines, early
  warnings, the failure check and the joints report's `failing`, `stopped_at`, the incident id
  on every error's line, the reader's retired reports and new filters, `GET /favicon.ico` and
  `GET /robots.txt`, `penguin_deploy`'s Sentry commands and `FakeSentry`, the slice service's
  `sentry-test` command.
- The narrative sweep at build time: `docs/architecture.md` ("Reading what happened", "All the
  state, in one table", "Security", what runs where), the plan ("Supportable from the server";
  the backlog entries "Errors to Sentry", removed once built, and "The regular look for errors,
  run by itself"), `front/README.md` and its details ("The log", "Reading", "The report of the
  joints", "Two front servers at once"), `slice/README.md` and its details ("The log",
  "Settings"), `delivery/README.md` and its details ("Connector telemetry"),
  `wizard/README.md` and its details ("What the wizard reports about itself"),
  `deploy/README.md`, `docs/guides/hosting.md`, `docs/error-looks.md`,
  `.claude/commands/error-look.md`, `CLAUDE.md` ("Deploying and reading production", the
  component table, and the quality bar's sentence that the log's reports `errors` and `panel`
  put the loop guard first, since `errors` is retired), and the contracts named above.

## Adversarial review (folded in)

The design was reviewed once on its own and twice as part of the set of six before the owner
read it: [the review of this design](../orchestration/before-other-teams/reviews/sentry-review.md),
[the review of the six as a set](../orchestration/before-other-teams/reviews/whole-set-review.md),
[the rulings that settled where the six met](../orchestration/before-other-teams/rulings-after-review.md)
and [the check of the revised set](../orchestration/before-other-teams/reviews/whole-set-check-2.md).
