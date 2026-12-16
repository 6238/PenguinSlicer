# Errors, the log of the running service and long work, in Sentry: the plan

This plan builds [the design the owner approved on Wed 2026-12-16](../specs/2026-12-15-sentry-design.md)
and [its details](../specs/2026-12-15-sentry-design-details.md). The design and its details
hold every value, rule, title and figure. This plan does four things: it cuts the work into
units that do not depend on each other, it fixes what passes between those units, it maps
each guarantee to the test that holds it, and it settles what the details left to the
builder.

The design was fixed against an adversarial review before the build. That review is not in
this repository: it arrives with PR 164, which is not merged. So each finding of it that a
unit must not fall back into is written out in full under that unit's "Traps", and no
brief depends on the review being present.

[The review of this plan](2026-12-16-sentry-plan-review.md) is folded in, with the
coordinator's seven rulings. [Review folded in](#review-folded-in) says where each finding
went.

## What ships, and what does not

**What ships:**

- Two services send to one Sentry project, `penguinslicer`. The front server sends for
  itself, the relay, the page and the printer connector. The slice service sends for itself.
  Each service has one gate: the never list, the replacement of secrets and address-shaped
  text, the repeating rule, the source limits, its day's share and its line ceilings.
- The slice job's start, progress and finish lines, with Orca's reason on a failure. The
  slice service's own exceptions, its failures at start and its restarts without a stop.
- The front server's slow-request and summary lines, its early warnings, its failure check
  (with the joints report's `failing`), its report of its own restart without a stop, its
  mark for a lost slice job, and its accepted line with the profile's name.
- The run lines of delivery jobs, sweeps and deploys.
- The deploy command's Sentry commands, the settings and the one secret of each service,
  one off state that stops sending, and the calibration run against real Sentry. The
  calibration run is a set of commands outside every suite.
- The log reader loses its reports `errors` and `near-limit` and gains `--incident` and
  `--code`. The front server serves `GET /favicon.ico` and `GET /robots.txt`.
- Documents: each changed component's guide and details, the architecture, the hosting
  guide, the plan's backlog, the regular look for errors, and [CLAUDE.md](../../CLAUDE.md).

**What does not ship:** the page and the printer connector do not change. Neither loads a
Sentry library, and neither talks to any outside service. There is no new screen and no
changed sentence a user reads. No request or answer between the components changes. No
uptime monitor and no cron monitor are created. The events that the other five specs of
[what is left before other groups](2026-12-15-before-other-groups.md) add get their rows
when those specs are built. See [Where the design and the code disagree](#where-the-design-and-the-code-disagree),
item 6.

## Terms of this plan

- **The DSN** is the design's "address" of the Sentry project: the one secret each service
  holds. This plan says "DSN" throughout.
- **The fake sender:** each sender's module variables `SENDER` (errors) and `LINE_SENDER`
  (log lines), replaced in tests by `list.append`. Each component's `conftest.py` gives them
  as the fixtures `sentry_sent` and `sentry_lines`.
- **The fake ingest:** a small HTTP server on loopback, port 0, in the test folder of the
  front server and of the slice service. It takes the envelopes the real `sentry_sdk` posts.
  It can answer, refuse, or hold a request until the test releases it. It records what it
  receives and sets an event per item, so a test waits on that event and never on a
  duration. It models no part of Sentry's acceptance: it only receives.
- **FakeSentry:** the deploy command's stand-in for Sentry's interface and its ingest, in
  `deploy/tests/fakes.py`. Each of its behaviours is marked SEEN or BELIEVED, as the
  stand-ins for Railway and Cloudflare are.
- **A seam:** a small hook, parameter or setting that unit A lands in a shared file. It lets
  two later units each work in their own files ([Shared files and their seams](#shared-files-and-their-seams)).
- **A join test:** a test that needs the code of two units. It is written on the joining
  branch `feature/sentry` once both units are merged
  ([Join tests](#join-tests-written-on-the-joining-branch)).
- **The off state:** the one configuration in which no service sends to Sentry, and which
  survives the next `setup` and the next deploy ([The off state](#the-off-state)).
- **The calibration run:** the agent's comparison of FakeSentry, and of what the senders
  believe, with real Sentry ([The calibration run](#the-calibration-run)).

## Units

Each unit is built test-first in its own worktree, on its own branch, and merged into
`feature/sentry`. A unit states outcomes; the technique is the builder's. Unit A is settled
first, alone. Then B1, B2, C1, C2, R and D run at the same time: six at once. Unit E starts
once those six are merged.

| Unit | Branch | What it delivers |
|---|---|---|
| A Contracts and seams | `feature/sentry-contracts` | The new contract of Sentry's kinds and attributes with its example; the additions to four contracts; the kind checks for the slice service's and the wizard's codes; every new setting of the two services, parsed and refused; the seams in shared files |
| B1 Front sender | `feature/sentry-front-sender` | `penguin_front/sentry.py`: init, the gate, the records of faults sent, the routing from `Log.write_as` with every row, titles, tags, fingerprints, the excepthooks, the fake sender, the connector's kept frames, the incident id, `python -m penguin_front sentry-test` |
| B2 Front lines | `feature/sentry-front-lines` | The new lines the front server writes: restart without a stop, slice job lost with its mark, the accepted line with the profile's name, sign-in failing, the failure check with the joints report's `failing` and the deploy check's reading of it, slow-request and summary lines, early warnings, the sweep's run lines; the reader's retired reports and new filters; the favicon and the file for crawlers |
| C1 Slice sender | `feature/sentry-slice-sender` | `penguin_slice/sentry.py`: init before the settings, the gate, the routing through `SafeLog`'s hooks, the records in `<work>/sentry/`, the excepthooks, the failure at start, the restart without a stop, the ceilings, the flush at the stop, `python -m penguin_slice sentry-test` |
| C2 Slice job figures | `feature/sentry-slice-figures` | The slice job's start-line fields, `slice_job_progress` lines every `SLICE_PROGRESS_S`, `stage_s`, `failed_stage`, `exit_code` and `signal`, and the watchdog's last reading handed to the slice job |
| R Relay lines | `feature/sentry-relay-lines` | `values_in_hand()`, the exception fields and `error_kind` on the relay's lines, `delivery_progress` lines, the line for printer messages near their day's ceiling, and the moment of the relay's last tick |
| D Deploy | `feature/sentry-deploy` | `[sentry]` and `sentry_dsn` in the settings; `setup` writing the DSN before the requirement, and the off state; `sentry-setup`; the read commands; `sentry-resolve`; `sentry-test`; the hosted test and kill-step commands; key disabling and revoking; the deploy command's sender and run lines; FakeSentry; the guard that keeps the suite from real Sentry; the shape recorder and the first step of the calibration run |
| E Documents | `feature/sentry-documents` | Every document listed under [Unit E](#unit-e-documents) |

### What each unit works in, what it must not touch, what it hands on

| Unit | Works in | Must not touch | Hands on |
|---|---|---|---|
| A | `contracts/` (the new contract and example, `README.md`, four contracts, `scripts/check_user_words.py`); the seams: `front/src/penguin_front/settings.py`, `errors.py` (`frames_of`), `app.py` and `server.py` (the loop and drain hooks), `sweep.py` (the `counts` parameter only), `requests_timing.py` and `failure_check.py` (empty modules with `register(app)`); `slice/src/penguin_slice/limits.py`, `errors.py` (`frames_of`), `jobs.py` (`SafeLog`'s two hooks), `web.py` (`plate_bytes` in the description); a test for each seam | Anything a later unit builds | The fixed names below and the seams, merged before any other unit starts |
| B1 | `front/src/penguin_front/sentry.py` (new), `log.py`, `app.py` and `server.py` beyond A's hooks (init, record read, flush in the drain, hooks), `__main__.py` (`sentry-test`), `reports.py` (the page's kinds), `connector_files.py`, the exception fields on `front.unexpected`, `relay_start_failed`, `loop_failed` and `relay_stop_failed`, `front/pyproject.toml`, `front/uv.lock`, `front/tests/conftest.py`, its own test files and the fake ingest | `following.py`, `newest.py`, `signing_in.py`, `slices.py`, `sweep.py`, `joints.py`, `load.py`, `deploy_check.py`, `log_reading.py`, `requests_timing.py`, `failure_check.py`, `delivery/`, `slice/`, `deploy/`, documents | The routing, ready for B2's and R's events by name; `ctx["sentry_counts"]` set to its own counts |
| B2 | `newest.py`, `signing_in.py`, `following.py` (also the exception fields of `following_failed`), `slices.py`, `sweep.py` beyond A's parameter, `failure_check.py`, `requests_timing.py`, `joints.py`, `deploy_check.py`, `load.py`, `slice_client.py`, `r2.py`, `onshape.py` (timing only), `log_reading.py`, `pages.py` or `plain_pages.py` (the two new routes), `front/Makefile` (its comment on `log`), its own test files and helper module, `test_loop_guard.py`, `test_log_reading_walk.py`, `test_deploy_check.py` | `sentry.py`, `log.py`, `app.py`, `server.py`, `settings.py`, `front/tests/conftest.py`, any import of `sentry_sdk`, `delivery/`, `slice/`, `deploy/`, documents | The new events below, each written through `Log.write` |
| C1 | `slice/src/penguin_slice/sentry.py` (new), `__main__.py`, `web.py` beyond A's line (registering on `SafeLog`'s hooks, the exception fields on its exception lines), `slice/pyproject.toml`, `slice/uv.lock`, `slice/tests/conftest.py`, its own test files and the fake ingest | `jobs.py`, `slicer.py`, `plate_configuration.py`, `limits.py`, `errors.py` (`SERVICE_CODES` stays as it is and is the kind table), `front/`, `delivery/`, `deploy/`, documents | The routing for C2's fields and events by name |
| C2 | `jobs.py` (`JobPool` only), `slicer.py`, `plate_configuration.py`, its own test files and helper module | `sentry.py`, `SafeLog`, `web.py`, `limits.py`, `slice/tests/conftest.py`, any import of `sentry_sdk`, documents | The fields and the `slice_job_progress` event below |
| R | `delivery/relay/penguin_delivery_relay/` (`service.py`, `deliveries.py`, `telemetry.py`, `errors.py`, `contract.py`), `delivery/relay/tests/` | `front/`, the connector, the simulator, documents | `values_in_hand()`, `last_tick_at`, the fields and events below |
| D | `deploy/` (code, `settings.toml`, `Makefile`, `tests/` including a new `conftest.py` and `front_standin.py`'s `failing`, `tests/data/sentry/` holding shapes only) | `front/`, `slice/`, Railway (no `setup`, no deploy during the build), documents | The commands the calibration run and shipping use |
| E | The documents of [Unit E](#unit-e-documents) | Code | The documents as true of the code as built |

### Shared files and their seams

A shared file has one owning unit. A file where two units' work meets is either given to
one unit, or split by a seam that unit A lands before the others start.

| File | Owner | What the others do instead |
|---|---|---|
| `front/.../settings.py` | A | A adds every new front setting (`PENGUIN_SENTRY_DSN`, `_REQUIRED`, `_LOG_FLUSH_S`, `_SLOW_S`, `_SUMMARY_S`) with its parsing and refusals. B1 and B2 only read the fields |
| `front/.../errors.py` | A (`frames_of`) | B1 and B2 call `errors.frames_of(exc)` to put `exception_class`, `exception_message` and `frames` on a line |
| `front/.../app.py` | A's seam, then B1 | A adds `ctx["loops"]` (a list of `Every` loops), `ctx["at_drain_end"]` (a list of callables), `ctx["sentry_counts"]` (default `lambda: {}`), `Sweeper(counts=lambda: ctx["sentry_counts"]())`, and `requests_timing` and `failure_check` in the list of modules registered. B2 adds its loops and drain-end calls from those two modules' `register(app)` and from `newest`, never by editing `app.py` |
| `front/.../server.py` | A's seam, then B1 | A starts every loop of `ctx["loops"]` with the background work, waits for each at the stop within the stop's bound, and calls each of `ctx["at_drain_end"]` after the drain and before `log.stop()`. B1 adds the sender's init, the record's read and the flush. B2 does not edit it |
| `front/.../sweep.py` | B2 | A adds the `counts` parameter, which gives `{}` by default. B2 builds the run lines with it. B1 sets `ctx["sentry_counts"]`, and J3 holds the wiring |
| `front/.../following.py` | B2 | B1 does not touch it. B2 puts the exception fields on `following_failed` with A's `frames_of` |
| `front/.../deploy_check.py` | B2 | D adds `failing` to `deploy/tests/front_standin.py` |
| `front/tests/conftest.py` | B1 | B2 keeps its fixtures in its own helper module (`tests/front_lines_helpers.py`) |
| `slice/.../limits.py` | A | A adds `PENGUIN_SENTRY_DSN`, `_REQUIRED`, `_LOG_FLUSH_S` and `PENGUIN_SLICE_SENTRY_PROGRESS_S`, each refused at start naming itself. C1 and C2 only read |
| `slice/.../errors.py` | A (`frames_of`) | `SERVICE_CODES` is left as it is: it already is the kind table, and C1 reads it |
| `slice/.../jobs.py` | C2 (`JobPool`) | A gives `SafeLog` two hook lists: `prepare` (each called with the entry before the sink, and it may add `incident`) and `after` (each called with the entry after the sink). Both are called inside the existing `try`. C1 registers on them from `web.create_app` and never edits `jobs.py` |
| `slice/.../web.py` | C1 | A adds `plate_bytes` (the request's Content-Length) to the description at the submit, so C2 never edits `web.py` |
| `slice/tests/conftest.py` | C1 | C2 keeps its fixtures in its own helper module |

With these seams, no two of the six parallel units edit the same file.

**What cannot be used twice at once.** Only one real Orca runs at a time. No unit needs it:
the stand-in Orca serves every test here. A unit that runs `make -C slice test-upstream`
anyway takes the real-Orca lock that `make -C together test-orca` takes. No test uses a
fixed port: the fake ingest, the real-process tests and the subprocess tests all listen on
port 0. Real Sentry is called by D alone, for the calibration run's first step. Railway is
called by no unit during the build, only at shipping, by one agent, within the 1,000
requests an hour the token allows.

**Seven worktrees at once (A's, then six).** Each front worktree runs `make -C front install`
before its first test, because the relay is a path dependency. A slice worktree runs only
`make -C slice sync`: `install` also fetches the pinned Orca, which no unit needs. When a
unit merges, its worktree, its merged branch and its caches are removed, to spare the disk.

## What passes between units

These names are fixed here. A builder may add a field, but may not rename or drop one.

### The contract of Sentry's kinds and attributes (unit A)

`contracts/sentry-events.md` describes every kind of Sentry error and log line, the tags,
and every attribute name the senders write and `deploy/`'s commands read. All of these are
as the details' tables give them: "What each kind carries", "Tags", "Long work" and "Slow
requests". `contracts/examples/sentry-events.json` holds them as data:

```json
{"format": 1,
 "common": ["component", "code_or_event", "subject", "release", "version", "user_key", "user_name", "group"],
 "error_only": ["incident", "title"],
 "tags": ["component", "code_or_event", "subject", "release", "incident"],
 "components": ["front", "relay", "connector", "page", "slice", "deploy"],
 "kinds": {"error": [...], "user_failure": [...], "routine": [...], "slice_accepted": [...],
           "container": [...], "printer_event": [...], "connector": [...], "run": [...],
           "slow": [...], "summary": [...], "early_warning": [...], "repeat": [...]},
 "senders": {"front": {"kinds": [...]}, "slice": {"kinds": [...]}, "deploy": {"kinds": [...]}},
 "work": ["slice_job", "delivery_job", "sweep", "deploy"],
 "run_events": ["start", "progress", "finish"],
 "outcomes": ["running", "ok", "failed", "stopped", "lost"],
 "warnings": ["slice-near-limit", "slice-queue-full", "memory-high", "store-retrying", "run-slow",
              "printer-messages-high", "requests-slow", "report-unread-not-yet-seen", "connector-warning"],
 "run_figures": {"slice_job": [...], "delivery_job": [...], "sweep": [...], "deploy": [...]}}
```

Each `[...]` lists, in full, the attribute names of the details' row for that kind.
`senders` names the kinds each sender writes. The delivery job's figures are those of
disagreement 10.

**The contract tests compare both ways.** Each of the suites of `front/`, `slice/` and
`deploy/` checks two things against the example. First, the set of kinds and attributes its
code writes or reads equals the set the example gives that sender: no more, no fewer. The
code's names are read from the sender's `ROUTES` and its builders, not typed again in an
assertion. Second, every name the example lists is the details' name, letter for letter. So
a name that no code writes fails, as does a name the example lacks.

### The additions to four contracts (unit A)

- [The slice service's HTTP interface](../../contracts/slice-http-interface.md), on `GET /log`
  lines (additions only):
  - `incident` on a line that can make a Sentry error;
  - `stage_s`, `failed_stage`, `exit_code` and `signal` on the final `slice_job` lines;
  - the start fields `parts_bytes`, `plate_bytes`, `printer_profile`, `nozzle_flow`,
    `override_count` and `supports` on the `queued` line;
  - the event `slice_job_progress`;
  - `exception_class`, `exception_message` and `frames` (each frame `file`, `line`,
    `function`) on exception lines;
  - `sentry_drops`, `route_faults` and `lines_held` on `slice_service_load`.
- [The error report](../../contracts/error-report.md): `incident` on the log line of a
  failure that made a Sentry error. Nothing else changes: "Every code and its kind" already
  holds every code's kind.
- [The relay and its caller](../../contracts/relay-caller.md), "The log":
  - `error_kind` beside every `error_code`, and the same three exception fields;
  - the event `delivery_progress` (`delivery`, `connector`, `stage_class`, `bytes`,
    `share`, `layer`, `percent`, `restored`);
  - the event `printer_messages_near_ceiling` (`connector`, `bytes_today`, `limit`,
    `share`). The relay counts the day's bytes for each connector, and no printer id exists
    before [several printers](../specs/2026-12-15-sentry-design.md#what-this-design-needs-from-the-others),
    so `printer` is added with that spec;
  - the relay's `values_in_hand()`: a frozen set of the serial numbers, addresses and
    access codes it holds at that moment;
  - its `last_tick_at`: the clock's moment of its last finished tick, or `None`.
- [The wizard and the front server](../../contracts/wizard-front-server.md):
  - the joints report gains `failing`, a list of `{"work", "reason", "since"}` that is empty
    when all is well; the report still answers `200`;
  - `GET /favicon.ico` and `GET /robots.txt` join the paths outside the sign-in rule.

**These are written as built, not under "To be built".** The whole feature reaches `main`
in one pull request, so `main` never holds a contract without its code. Writing them as
built lets the three suites read the example at its as-built path,
`contracts/examples/sentry-events.json`, without breaking the repository's rule that no
component's test reads an example under `to-be-built/`. This differs from the details'
wording. It is decision 1 below.

### Fixed settings

| Setting | Read by | Values |
|---|---|---|
| `PENGUIN_SENTRY_DSN` | front, slice | Empty or absent: nothing is sent. With the requirement `1`, only the hosted form is accepted: `https://<32 hex>@<host>/<digits>`, where the host is not loopback. With the requirement off, the loopback form is accepted too, `http://<32 hex>@<loopback host>:<port>/<digits>`, for the fake ingest. A DSN of neither form, with the requirement off, sends nothing and prints `sentry: DSN not of its form, nothing sent` once. Written by `setup` |
| `PENGUIN_SENTRY_REQUIRED` | front, slice | `1`: a DSN that is absent or not of the hosted form refuses the start, naming `PENGUIN_SENTRY_DSN`. `0`, empty or absent: not required. Any other value refuses the start, naming `PENGUIN_SENTRY_REQUIRED` |
| `PENGUIN_SENTRY_LOG_FLUSH_S` | front, slice | Seconds, more than 0 and at most 60. Default 5.0 |
| `PENGUIN_SENTRY_SLOW_S` | front | `type=seconds,...` over the nine types of the details' table, in the form of `PENGUIN_RELAY_RATE_LIMITS`. Unset: the table's defaults |
| `PENGUIN_SENTRY_SUMMARY_S` | front | Seconds, more than 0 and at most 3,600, fractions allowed (the real-process test sets 0.05). Default 300 |
| `PENGUIN_SLICE_SENTRY_PROGRESS_S` | slice | A whole number from 1 to 3,600. Default 5. Refused at start, naming it |
| `[sentry]` `org`, `host`, `project`; `sentry_dsn = true` or `false` under each `[services.<name>]` | deploy | The mirror's organisation and host from its `ship.env`; `project = "penguinslicer"` |

Every share, ceiling, interval and threshold that this table does not name is a constant in
its sender's module, with the figure of the details.

### Fixed shapes kept in buckets and folders

- The front server's record of faults sent is `sentry/sent.json` in the state bucket. The
  slice service's is `<work>/sentry/sent.json`. Both take the details' form, `format` 1.
- The slice service's record of running is `<work>/sentry/running.json`, in the details'
  form.
- The mark for a lost slice job is `sliced/sentry/lost/<job>.json`, written `if_absent`. Its
  three segments keep it out of the sweep's listing, which takes only
  `sliced/<user key>/<leaf>`. This differs from the design's table "New entities and
  identifiers", which names `sliced/sentry-lost/<job>.json`. The hand-off to the owner points
  at it (disagreement 2).
- The newest front server's record (`front-servers/newest.json`) gains `stopped_at` (UTC
  milliseconds, or absent) and `stops_marked: true`. A front server of this release always
  writes `stops_marked`. Today's release already writes `round` and never `stopped_at`, so
  the restart verdict reads only records that carry `stops_marked`.
- The mark of a test send is 12 lowercase hexadecimal digits, the run id's form.

### Events B2 writes and B1 routes

Each event is one line through `Log.write`, with these fields beside the usual `user_key`,
`group` and `slice` where they apply:

| Event | Fields | B1 routes it as |
|---|---|---|
| `front_server_restarted` | `stale_boot`, `refreshed_at`, `seen_at`, `stale_version` | Error **restarted without a stop**, fingerprint `[front, restarted_without_stop]` |
| `slice_job_lost` | `job`, `waited_s`, `duration_s`, `marked` (true, or false when the mark could not be written) | The finish line with `outcome` `lost`, and an error fingerprint `[front, slice_job_lost]` |
| `slice_accepted` | `job`, `profile_name`, `profiles_matching`, `override_count`, `plate_id`, `submission_id`, `user_name` | Line `slice_accepted` |
| `sign_in_failing` | `codes` (the three) | Error `[front, sign_in_failing]` |
| `background_work_late`, `background_work_failing`, `background_work_recovered` | `work`, `since`, `limit_s` | Error, error, and line `container` |
| `early_warning` | `warning`, `share`, `limit`, `subject` and the details' fields of that warning | Line `early_warning`, once while it stands |
| `slow_request` | The details' slow-request fields | Line `slow`, within `SLOW_LINES_PER_DAY` |
| `request_summary` | The details' summary fields | Line `summary` |
| `sweep_started`, `sweep_progress` | `run` | Run lines `start` and `progress` |
| `sweep` (today's line) | Plus `run`, `duration_s` and what the `counts` callable gives | Run line `finish` |

### Events and fields R writes and B1 routes

- `delivery_progress`: progress run lines of the delivery job.
- `delivery_ended` (today's line, with `to_printer_s`, `printed_s` and `size_bytes`): the
  delivery job's finish line.
- `printer_messages_near_ceiling`: early warning `printer-messages-high`.
- `error_kind`: used by the `delivery.*` row in place of a table typed in the front server.
- The exception fields: used in place of `trace` text, which the router never parses.

### Fields C2 writes and C1 routes

These are the fields of the slice job's lines in the details' table "The slice job's lines".
The progress line is the event `slice_job_progress`, written through the pool's log, so it
passes `SafeLog` like every other line.

### The seams as landed (unit A)

Unit A landed these on `feature/sentry`; each is held by `tests/test_seams.py` or
`tests/test_settings.py` (front), `tests/test_seams.py` or `tests/test_limits.py` (slice).

- **The example's extra keys.** `contracts/examples/sentry-events.json` follows the shape
  above and adds three keys: `slow_types` (the nine request types, `page`, `entry`,
  `transfer`, `stream_first`, `connector`, `connector_fetch`, `call`, `store`, `onshape`,
  which `type` takes and `PENGUIN_SENTRY_SLOW_S` names), `failing_work` (`sweep`,
  `log_file`, `slice_log`, `relay`, the `work` of the joints report's `failing` and of the
  failure check's lines), and `common` gains `serial_end` and `cut`. `run_figures` holds, for
  each work, its start, progress and finish figures as one list beside `kinds.run`. The
  delivery job's finish figures are the relay's own: `ended`, `stopped_by`, `error_code`
  (the relay's `code`), `printer_codes`, `to_printer_s`, `printed_s`, `size_bytes`. The
  deploy's are `services`, `commits`, `step`, `steps`, `check`, `walk`, `month_errors`.
  `senders` names the kinds each sender writes; the kinds `deploy/`'s commands read are D's
  to test against `kinds`.
- **Front settings** (`penguin_front.settings.Settings`): `sentry_dsn` (str or None, never in
  `repr`), `sentry_dsn_refused` (a DSN of neither form with the requirement off: B1 prints
  `sentry: DSN not of its form, nothing sent` once), `sentry_required` (bool),
  `sentry_log_flush_s` (float), `sentry_slow_s` (a dict of every type of
  `settings.SENTRY_SLOW_S_DEFAULTS` to its seconds), `sentry_summary_s` (float).
  `settings.dsn_form(value)` gives `"hosted"`, `"loopback"` or None.
- **Slice settings:** `limits.sentry_settings(environ=None)` gives a `SentrySettings` with
  `dsn`, `dsn_refused`, `required`, `log_flush_s` and `progress_s` (an int), or raises
  `limits.SettingError` naming the setting; `web.create_app` calls it beside the other
  settings, so a refused one stops the start. `limits.dsn_form(value)` as the front's.
- **`errors.frames_of(exc)`** in each service gives `{"exception_class", "exception_message",
  "frames"}`, the frames oldest first, each `{"file", "line", "function"}`, at most the
  innermost `errors.FRAMES_KEPT` (50); `file` is named from the folder after the last
  `site-packages` or `src` on (`penguin_front/errors.py`), else by its name alone.
- **Front application** (`app.extensions["penguin_front"]`, `ctx`): `ctx["loops"]` (a list;
  each item an `Every`, whose new public `name` is its work's name at the stop),
  `ctx["at_drain_end"]` (a list of callables taking nothing), `ctx["sentry_counts"]` (a
  callable taking nothing and giving a dict; `lambda: {}` until B1 sets it). The running
  server starts each loop in `_start_background` (at the claim and each take-up), halts each
  where the sweep is halted, waits for each with the other loops by `_wait_for(loop,
  loop.name, ...)`, then, after the web server's connections are closed and before the `stop`
  line and `log.stop()`, calls each of `ctx["at_drain_end"]` once; one that raises writes
  `loop_failed` with `loop` `at_drain_end` and the next is called all the same. A module adds
  to both lists from its `register(app)`, through `app.extensions["penguin_front"]`.
- **`requests_timing` and `failure_check`** are registered after `groups_again`, in that
  order, each with an empty `register(app)` that B2 fills.
- **`Sweeper(..., counts=dict)`:** the `sweep` line carries `{**counts(), **the sweep's own
  counts}`; `sweep()` still gives its own counts only. The application passes
  `counts=lambda: ctx["sentry_counts"]()`. The callable must not raise.
- **`SafeLog`'s hooks** (slice): `SafeLog.prepare` and `SafeLog.after`, plain lists. Each call
  of the log runs every `prepare` hook in order with the entry (which it may change, adding
  `incident`), then the sink, then every `after` hook; each of these is guarded on its own,
  so a hook that raises adds one to `failures` and the rest still run. They run holding the
  pool's lock. C1 reaches the `SafeLog` that `create_app` makes and appends to both lists.
- **`plate_bytes`** (slice) is in the description of every slice job `POST /slices`
  accepts: the bytes of the plate configuration as read (its Content-Length), so it is on
  every `slice_job` line of the job. C2 adds its start figures to the description in
  `JobPool` or `plate_configuration.describe`, never in `web.py`.
- **The wizard's contract:** `GET /favicon.ico` and `GET /robots.txt` are in the list of
  paths outside the sign-in rule, and the joints report's example and table hold `failing`.
  The two routes are not yet rows of "The requests at a glance": `front/tests/test_rules.py`
  holds that table to the routes offered, so B2 adds the two rows in the commit that adds
  the routes.
- **The kind check:** `check_user_words.py` (its sixth check) holds the slice service's
  `CODES` and `SERVICE_CODES` and the wizard's `SERVICE_CODES` (`wizard/src/slicing.js`) to
  the contract's kinds both ways; `slice.part_missing`, of both kinds, is left to each table.

## The tests of each unit

Every test below is written first and seen to fail. Each produces its failure on purpose,
waits on events and never on a duration, reaches nothing beyond loopback, and runs in the
fast suite of its component unless it says otherwise. "Moved clock" means the component's
fake clock.

### Unit A: Contracts and seams

| Test | Command |
|---|---|
| `check_user_words.py` fails when a code of `slice/src/penguin_slice/errors.py` (`SERVICE_CODES`) or of the wizard's table has a kind other than the contract's. Its `--self-test` plants one of each | `python3 contracts/scripts/check_user_words.py --self-test` |
| The contracts' five checks pass with the new texts, and `sentry-events.json` parses (`check_to_be_built.py`'s rule 2 parses every example) | `make -C onshape test` |
| Each new front setting is parsed and refused as the table says: every form of the DSN with the requirement `1` and off, a loopback DSN refused with the requirement `1`, the requirement's values, the flush, the slow thresholds, the summary interval with a fraction | `make -C front test` (`tests/test_settings.py` additions) |
| Each new slice setting is refused at start naming itself, the same forms | `make -C slice test` (`tests/test_limits.py` additions) |
| The seams: `frames_of` in each service gives the class, the message and the frames of a raised exception. `SafeLog`'s `prepare` and `after` hooks are called in order, a hook that raises is counted like a failing sink, and nothing else changes. The submit's description carries `plate_bytes`. The front server starts and stops each loop of `ctx["loops"]` and calls `ctx["at_drain_end"]` after the drain. `Sweeper(counts=...)` passes the counts it is given to its line | `make -C front test`, `make -C slice test` (`tests/test_seams.py` in each) |

### Unit B1: Front sender

All of these run with `make -C front test`.

| Behaviour | Test file |
|---|---|
| `sentry.py` is the only module that imports `sentry_sdk`. No code outside the gate calls `capture_event`, `capture_exception` or `sentry_sdk.logger` (read with `ast`). No file under `wizard/src/`, `onshape/src/` or `delivery/connector/` names `sentry` in an import, a script source or a URL (read as text) | `tests/test_sentry_imports.py` |
| Every literal event passed to a write in `penguin_front` and in the relay package has a row in `sentry.ROUTES`. The failure names each event and says "give the event a row in `sentry.ROUTES`". An event with no row at run time is counted in `unrouted` | `tests/test_sentry_routes.py` |
| Each row of the details' front table routes as it says, table-driven from a line per row: a `SERVICE` code with an identity gives an error; `front.unexpected` gives an error whoever asked; `front.sign_in_unavailable` gives an error with no identity; a `USER` code signed in gives a line `user_failure`; any other code without an identity gives nothing and is counted in `unsigned_errors`; `delivery.*` routes by `error_kind`; `slice.*` gives nothing; `reduced_form` gives an error only when hosted; `refused` signed in gives `user_failure`; `panel_lines_dropped`; `loop_guard_tripped`; the page's `failure_report` by `what` kind; the connector's `error` gives an error and its `warning` an early warning; telemetry without a verified token gives nothing; `delivery_ended` gives the delivery job's finish line with `to_printer_s`, `printed_s` and `size_bytes`; each B2 and R event as tabled above, from a line written by hand | `tests/test_sentry_rows.py` |
| `incident` is put on every line whose row can make an error, whether or not a limit holds it. `log_bucket_unwritable` and `log_lines_dropped`, which do not pass `write_as`, are routed | `tests/test_log.py` (additions) |
| The gathering routes nothing: slice service lines holding every planted value, gathered through the real `gathering` with the fake slice service, send nothing at all | `tests/test_sentry_gathering.py` |
| The never fields are dropped by name at any depth. Every other field goes. Each free-text field is cut at `SENTRY_TEXT_CHARS` with `cut` true. In every string, the exact value of each secret the process holds, the request's cookie and `Authorization`, the user's Onshape tokens, and each value of the relay's `values_in_hand()` are replaced; any IPv4 or IPv6 shape becomes `[address]`. Each replacement is counted in `values_replaced` | `tests/test_sentry_gate.py` |
| The planted-values test of the details, on every front server path and on the page's and connector's paths, against the relay fake's `values_in_hand()`. It fails naming each kind when the replacement is turned off, and naming the part name as a field and the file contents when the never fields are kept | `tests/test_sentry_planted.py` |
| The order of every limit, on a moved clock: a fault every minute for 7 days gives one error and the repeat lines; the same fault after `release_started` moves gives one more; repeating 8 days gives two; quiet 8 days then back gives two; a share plus one of new faults in a day gives the share in errors, the `held` error, one line, and the last fault an error the next day; repeats leave `errors_today` unchanged; a `once` fault never resends and the record holds at most `ONCE_ENTRIES`; a sixth new fault of one connector in a day gives a line, then an error the next day; a sweep's 21st new fault gives a line and the run's end error with `held` 1; with the record unread, the sixth error is a line | `tests/test_sentry_decide.py` |
| The record is written at most once a minute by the round of the front server at work, conditional on its marker. A refused write is read again and merged (union of faults, latest moments, larger count). A stood-down front server writes nothing. The excepthook writes it at once. A state bucket that hangs on the write leaves a request answered | `tests/test_sentry_record.py` |
| Titles stay under 100 characters in the details' forms, the longest name of each field in the title's place. An unexpected failure's title names the class and the top frame's function. Tags and fingerprints are as the details give them. `subject` comes from the route template or the fixed prefixes, never free text | `tests/test_sentry_titles.py` |
| The connector's frames: a frame whose `module:function` is not in the set the packing read with `ast`, or whose line is not a whole number under 100,000, is dropped and counted in `frames_dropped`. A `kind` that is neither a built-in exception nor a class of that set becomes `other`. The title is built only from what is kept | `tests/test_sentry_connector.py` |
| Onshape's calls left below `ONSHAPE_LEFT_ALERT` give one error, once a Pacific year | `tests/test_sentry_rows.py` |
| The page's `what` kinds, as the details tabulate them | `tests/test_reports.py` (additions) |
| The exception fields sit on `front.unexpected`, `relay_start_failed`, `loop_failed` and `relay_stop_failed` | `tests/test_sentry_exception_fields.py` |
| With the requirement `0` and an empty DSN, the front server starts and sends nothing, and the gate, the records, the ceilings and the counts still run. A DSN not of its form with the requirement off sends nothing and prints once. `conftest.py` refuses a DSN that is not loopback | `tests/test_sentry_no_dsn.py` |
| The front server's `sys.excepthook` and `threading.excepthook` write `unexpected_exit` or `thread_failed`, call the gate, write the record at once, flush for at most `SENTRY_FLUSH_S`, and hand on to Python's hook | `tests/test_sentry_hooks.py` |
| The router's own fault: a builder made to raise leaves the answer and the logged line unchanged, prints `sentry: not sent: <class> building <event>` at most once a minute, and counts `route_faults`. Drops reported by the transport are counted in `sentry_drops` and printed once each | `tests/test_sentry_faults.py` |
| A stuck Sentry: a real SDK whose transport waits on an event the test releases. Requests are answered and a sweep finishes meanwhile. `HANG_S` = 10 guards only a broken test, and says so | `tests/test_sentry_faults.py` |
| The front server's ceilings: run lines, run progress, slow lines and other lines, each held past its figure, printed once and counted in `lines_held` | `tests/test_sentry_ceilings.py` |
| The front server's kinds and attributes equal the example's for `front`, both ways | `tests/test_sentry_events_contract.py` |
| `python -m penguin_front sentry-test --mark M`, with the fake ingest: one error (fingerprint `[front, test]`) and one line, each ending in `M`. It plants the DSN's key, a documentation-range address, and a made-up serial number and access code passed to the gate as values in hand, and none of them arrives. It writes no record to the state bucket, and exits 1 on a drop | `tests/test_sentry_test_command.py` |
| The envelope: a real `sentry_sdk` with an in-memory transport, an exception raised in a function whose local holds the planted part name. Every key at every depth is within the allowed envelope, and the value appears nowhere. `before_send_log` keeps exactly the seven keys and every `sentry.*` attribute | `tests/test_sentry_envelope.py` |
| The real process: the real front server under waitress on port 0 sends to the fake ingest, with `PENGUIN_SENTRY_LOG_FLUSH_S` and `PENGUIN_SENTRY_SUMMARY_S` both 0.05. A request raising with planted values in its query string, a header, a cookie and its body: the error arrives with none of them and with no `request`. The `request_summary` line sent from the background round after the answer arrives. An ingest that never answers holds no request. This is what no fake sender can show: the real SDK, its transport and waitress's threads together | `tests/test_sentry_real_process.py` |

**Traps:**

- **No integration of the library captures by itself.** The library's excepthook and
  threading integrations call `capture_event` themselves, outside every limit. A bug raised
  in a slice job's thread would then send one error for each slice job, and at 200 a day
  spend the shared 5,000 in under a month. Start the library with `default_integrations`
  off and the atexit integration alone. The services' own hooks go through the gate.
- **A log line keeps the library's seven keys.** `before_send_log` that strips
  `time_unix_nano`, `severity_text`, `severity_number` or `trace_id` makes the batcher's
  thread raise. A line without `trace_id` was accepted with 200 and then dropped at the
  mirror.
- **`delivery.*` failures route through the front server's `error` row by their kind.** The
  relay writes no line of its own for them, so a rule that defers to "the owning
  component's line" sends nothing.
- **The tag is `component`, never `part`.** "Part" is the user's word for a part, and part
  names are on the never list.
- Nothing is sent or flushed inside a request. The only flush is the one at the stop.
- The planted test registers its planted values with the gate, not with the suite's secret
  watch (`tests/secret_watch.py`). The exemption holds for that one test file alone and is
  said there. The watch is unchanged for every other test.
- If the real SDK meets the suite's guard on `time.sleep`, find the call and give it a
  setting. Never loosen the guard.

### Unit B2: Front lines

All of these run with `make -C front test`.

| Behaviour | Test file |
|---|---|
| `claim` reads the record it replaces before it writes its own. Over a fresh record: nothing. Over a stale record with `stopped_at`: nothing. Over a stale record with `stops_marked` and no `stopped_at`: one `front_server_restarted`, with the times shown in Pacific in its fields as the title needs them. Over a stale record shaped as today's release writes it (`round`, no `stops_marked`): nothing. A take-up gives the same verdicts | `tests/test_newest.py` (additions) |
| A record holding `stopped_at` and `stops_marked` is read by today's reading code path (`read_record` and `_seen`) as before: the new fields change no verdict of an older reader | `tests/test_newest.py` |
| `stopped_at` is written at the end of the drain only while the record is still this front server's (under its marker). A stood-down front server never writes over the newer one's record | `tests/test_newest.py`, `tests/test_stopping.py` |
| Sign-in failing: an Onshape stand-in that refuses every token exchange gives one `sign_in_failing` at the third failure and none at the second. A finished sign-in between the second and the third gives none. Three `front.sign_in_refused`, three `front.sign_in_limited`, or three callbacks with no trip open give none | `tests/test_signing_in_failing.py` |
| Slice job lost: a following answered `slice.unknown_job` before any final report gives one mark and one `slice_job_lost`. The same slice job met again by a second front server on the same bucket gives none. A bucket that refuses the mark's write gives one, with `marked` false. A `slice.unknown_job` after a final `done` gives `sliced_file_lost`, not `slice_job_lost`. `slice.file_gone` with a `stored` record gives nothing; with none, `sliced_file_lost` only. A sweep over a bucket holding marks reads none of them | `tests/test_slice_lost.py` |
| The accepted line: only a following started by `slices.py` carries what the line needs (the plate configuration's printer, filament, process and overrides, and that it is not a repeat), and its thread writes the line once. A plate of each built-in profile names that profile. A Structural plate with its walls changed gives `profile_name` null and `profiles_matching` 0. A tie gives null with the count. A configuration that cannot be read gives null and the line still comes. A following started by the collector at start, and one started by a page's ask, write none. The submit request reads nothing more | `tests/test_slice_accepted.py` |
| The failure check, on a moved clock: each work late after its limit, failing after a failed run, recovered when it leaves the list. The gathering is not judged while `slice_log_unavailable` stands. The relay's rounds are judged by a stand-in exposing `last_tick_at`. A stood-down front server runs no check | `tests/test_failure_check.py` |
| The joints report holds `failing` and still answers 200 | `tests/test_joints.py` (additions) |
| The deploy check reads `failing` into its report: empty passes, and a non-empty one is named in its report | `tests/test_deploy_check.py` (additions) |
| Slow requests: one `slow_request` for each request past its type's threshold, with the details' fields and never a path's ids, a query string or a host. The connector's requests are timed with the rest. The excluded requests give none. A summary every `SUMMARY_S` for each type with requests, with the fixed buckets, `p50_s`, `p90_s` and `max_s`. `requests-slow` when `p90_s` passes 5.0 with at least 10 requests. Calls out to the slice service, R2 and Onshape are timed around the call | `tests/test_requests_timing.py` |
| Early warnings: `memory-high` at 75 percent of the cgroup's `memory.max`, with none when it is unreadable or `max`; `store-retrying` at 5 R2 retries in one run or one minute; `run-slow` for a sweep past half its interval | `tests/test_load.py` (additions), `tests/test_early_warnings.py` |
| The sweep's run lines: `sweep_started` with a run id of 12 hex digits, `sweep_progress` every 60 s while it runs, and the finish carrying `run`, `duration_s` and the counts the `counts` callable gives | `tests/test_sweep_runs.py` |
| The reader: `--report errors` and `--report near-limit` are refused as unknown reports. `--incident` and `--code` filter raw lines. The loop guard's test reads the `panel` report. The walk's reader test no longer asks for `errors` | `tests/test_log_reading.py`, `tests/test_loop_guard.py`, `tests/test_log_reading_walk.py` |
| `GET /favicon.ico` serves the wizard's mark. `GET /robots.txt` serves `User-agent: *` and `Disallow: /`. Both answer without a sign-in | `tests/test_pages.py` (additions) |

**Traps:**

- **A lost slice job is reported once, from the following.** The trigger is the following's
  own call on `slice.unknown_job`. A lost slice job is not inferred from a line, because
  the mark must be written on the following's thread before the line.
- **A slice job that ended `done` never gets a second finish line.** The slice service
  already sent it, so a later loss of its file is `sliced_file_lost`.

### Unit C1: Slice sender

All of these run with `make -C slice test`.

| Behaviour | Test file |
|---|---|
| Only `sentry.py` imports `sentry_sdk`, and nothing outside the gate captures | `tests/test_sentry_imports.py` |
| Every literal event of `penguin_slice` has a row in `ROUTES` | `tests/test_sentry_routes.py` |
| The rows: `queued` gives the start line; `running` starts progress; the finals give the finish line; a `failed` of service kind also gives the error `Slice job failed inside the service: <code> (slice service)`; refusals of kind "can act on" with a user key give `user_failure`, and `slice.busy` also gives `slice-queue-full`; the four routine codes give `routine` lines and never an error; other service codes give errors; the error and exception events, `slice_near_limit`, and `memory-high` at 75 percent of the cgroup limit; container lines; `slice_service_load` carrying `sentry_drops`, `route_faults` and `lines_held` | `tests/test_sentry_rows.py` |
| A placement failure (decision 22) gives no error. Its finish line and its `user_failure` line carry the code and the figures and none of `error_detail`, `orca_reason` or the sentence, for each placement code, with the planted part name in each of those fields | `tests/test_sentry_rows.py` |
| `incident` is put by `SafeLog`'s `prepare` hook on every line whose row can make an error, held or not, and it is on the line in the buffer `GET /log` serves | `tests/test_sentry_incident.py` |
| 1,000 threads named `orca-memory` each raise the same `RuntimeError`: at most one error plus repeat lines, and never more than `SENTRY_ERRORS_PER_DAY`. A second test with 1,000 different messages gives the same | `tests/test_sentry_threads.py` |
| A route patched to raise `KeyError("PLANTED-PART-7f3a")` gives one error `Unexpected failure: KeyError in <function> (slice service)` carrying its message and traceback. The sweeper patched to raise gives one error from `slice_sweeper_error` | `tests/test_sentry_rows.py` |
| The order of limits on a moved clock: the same list as B1, without the connector and sweep cases, and with the slice job's own limit (a slice job's failure and a second fault met in the same slice job give one error for it, and the second is a line marked held). A second process started on the same work folder reads the first's record, so a standing fault is a repeat line there | `tests/test_sentry_decide.py` |
| The records: `sent.json` is written at most once a minute on the load line's thread, at once in the excepthook, and at once at a start failure. A work folder whose write waits on an event leaves a request answered. A record that cannot be read starts empty | `tests/test_sentry_record.py` |
| The restart without a stop: `running.json` with `stopped_at` null and two job ids gives one error naming both; with `stopped_at` set, none; unreadable, a line `running_record_unreadable` and the record written over. `clean_stale_scratch` leaves `sentry/` alone | `tests/test_sentry_running.py` |
| The gate's never fields (`parts`, `instances`, `size_mm`, `volume_mm3`, `triangles`, `sha256`, request headers and query), its replacement of the DSN and the DSN's key, and the IPv4 and IPv6 shapes. The planted-values test on every path of the slice service, which must fail for each kind with the replacement off | `tests/test_sentry_gate.py`, `tests/test_sentry_planted.py` |
| Titles stay under 100 characters in the details' slice service forms | `tests/test_sentry_titles.py` |
| Ceilings: 17,280 progress lines, 4,000 start and finish lines and 1,000 other lines a day. Past the progress ceiling only progress is held, and a finish line is never lost to it | `tests/test_sentry_ceilings.py` |
| The requirement `1` with a bad DSN exits 2 with a message naming `PENGUIN_SENTRY_DSN`. `0` or unset starts and sends nothing. A DSN not of its form with the requirement off sends nothing and prints once. `conftest.py` refuses a DSN that is not loopback | `tests/test_sentry_settings.py` |
| The stop: one flush of at most 1 s after `slice_service_stopped`, taken out of `STOP_END_S` (with the timer the suite already replaces) | `tests/test_serve_stop.py` (additions) |
| The router's own fault, drops, a stuck transport and no DSN, as in B1 | `tests/test_sentry_faults.py` |
| The slice service's kinds and attributes equal the example's for `slice`, both ways | `tests/test_sentry_events_contract.py` |
| The envelope test, as in B1 | `tests/test_sentry_envelope.py` |
| Subprocess, `serve --port 0` with the fake ingest: a hook that raises in the main thread; the fake ingest receives one error before the process exits, and `<work>/sentry/sent.json` holds the fault | `tests/test_sentry_process.py` |
| Subprocess, `PENGUIN_SLICE_TIME_LIMIT_S=abc`: one error naming the setting is received, and the exit status is 2 | `tests/test_sentry_process.py` |
| `python -m penguin_slice sentry-test --mark M` sends one error (fingerprint `[slice, test]`) and one line, each ending in `M`. It plants the DSN's key and a documentation-range address, and neither arrives. It writes no record, and exits 1 on a drop | `tests/test_sentry_test_command.py` |

**Traps:**

- **The gate runs under the pool's lock.** `_log_transition` is called holding it. So the
  route never calls back into the pool and never does input or output.
- **The sender is made before `create_app` reads any setting,** so that a refused setting is
  sent. The record of faults sent is written before the process exits at a start failure
  and in the excepthook. Without that, a failing start would send its error again at each
  of Railway's ten restarts.
- **No excepthook or threading integration of the library** (the first trap of B1).

### Unit C2: Slice job figures

All of these run with `make -C slice test`.

| Behaviour | Test file |
|---|---|
| On a moved clock, a slice job running 12 s writes `slice_job_progress` at 5 s and 10 s and none after its finish. A slice job of 3 s writes none, and its finish line has every stage's time in `stage_s` | `tests/test_jobs.py` (additions) |
| `stage_s` holds each stage reached with its seconds, the current one counted to now, and is on the `done`, `failed` and `cancelled` lines. `failed_stage` is the last stage before the final report | `tests/test_jobs.py` |
| A stand-in memory reader giving three readings: the progress line after them carries the last resident figure as `memory_kb` and the highest peak as `peak_rss_kb`. With no ceiling set, no memory figure is carried | `tests/test_slicer.py` (additions) |
| The start line's figures: `parts_bytes`, `plate_bytes` (from A's seam), `printer_profile`, `nozzle_flow`, `override_count` and `supports` | `tests/test_jobs.py` (additions) |
| The line-level part of the required failures (stand-in Orca, lines from the pool's log): `slice.orca_failed` and `slice.empty_layers` carry `orca_reason` holding the `error_string`, the `warning_message` and the debug log's warning, plus the stage and `exit_code`; a crash on SIGSEGV carries `signal`; SIGKILL to the stand-in's group gives `slice.orca_killed`; a `PENGUIN_SLICE_ORCA` naming no file gives `slice.orca_missing` at the first slice job; a read-only work folder gives `slice.scratch_unwritable` with its `error_detail`; the time limit, met when the test fires the replaced `slicer.TIMER` while the stand-in waits on the test's event (no real second passes), and a ceiling of 1 MB, give `time_share` or `memory_share` over 1 | `tests/test_job_figures_failures.py` |

### Unit R: Relay lines

All of these run with `make -C delivery test`, whose fast tests include
`delivery/relay/tests/`.

| Behaviour | Test file |
|---|---|
| `values_in_hand()` holds each paired record's `printer_serial` and entered address, the serials named by the syncs being answered, and the values of additions, changes, removals and connection changes in flight, and nothing once they are gone | `delivery/relay/tests/test_relay_values_in_hand.py` |
| Every relay line that carries an `error_code` carries `error_kind`: `user` for `delivery.*`, `service` for `delivery.request_too_large` | `delivery/relay/tests/test_relay_log.py` (additions) |
| Each failure line written from an exception (`tick_failed`, `connector_request_failed`, `send_choice_failed`, `record_write_failed`, `records_unread`, `record_unreadable`, `record_remove_failed`) carries `exception_class`, `exception_message` and `frames` | `delivery/relay/tests/test_relay_log.py` (additions) |
| On a moved clock, `delivery_progress` lines come every `delivery_transfer_progress_s` (60) while fetching or uploading, with bytes and share, and every `delivery_print_progress_s` (600) while printing, with the stage class, layer and percent. After a restart of the relay, one line comes marked `restored` | `delivery/relay/tests/test_relay_delivery_progress.py` |
| `printer_messages_near_ceiling` comes once a day for a connector that passes 80 percent of its day's bytes | `delivery/relay/tests/test_relay_telemetry.py` (additions) |
| `last_tick_at` moves after each finished tick and stays put after a failed one | `delivery/relay/tests/test_relay_ticks.py` |

### Unit D: Deploy

All of these run with `make -C deploy test`, with coverage held at 100 percent by `make -C
deploy coverage`.

| Behaviour | Test file |
|---|---|
| The suite cannot reach real Sentry. `deploy/tests/conftest.py` removes `SENTRY_AUTH_TOKEN` and every `PENGUIN_SENTRY_*` variable from the environment of every test, and makes the default opener (`urllib.request.urlopen`, and `web.send`'s default) raise. Every Sentry client in a test takes its token, host and DSN from FakeSentry. The guard's test sets `SENTRY_AUTH_TOKEN` before a test, runs `main()` with no injected client, and finds no token in the command's environment and no call made | `tests/test_no_real_sentry.py` |
| `[sentry]` is read and refused when malformed. `sentry_dsn` is `true` on both services and `PENGUIN_SENTRY_REQUIRED` `"1"` on both. No value of the form of a DSN is in `settings.toml` | `tests/test_settings.py` (additions) |
| `setup` reads the project's DSN with `SENTRY_AUTH_TOKEN`. For each service marked `sentry_dsn = true`, it writes `PENGUIN_SENTRY_DSN` first and writes `PENGUIN_SENTRY_REQUIRED` `1` only once the service holds a DSN (read now, or stored before). The DSN is never printed. A first run against a refusing FakeSentry writes neither, prints `sentry: DSN not read, left as it was`, and exits 1 naming each service without a DSN, after everything else is set. A later run against a refusing FakeSentry, with a DSN stored, leaves it and goes on. `PENGUIN_SENTRY_DSN` counts as named, so it is never said to be "not named in the settings file" | `tests/test_setup.py` (additions) |
| The off state: with `sentry_dsn = false` and `PENGUIN_SENTRY_REQUIRED = "0"` on a service, `setup` writes the requirement `0` first, then removes `PENGUIN_SENTRY_DSN` from that service. A second `setup` changes nothing. `deploy` writes no `PENGUIN_SENTRY_*` variable. So the state holds across both commands | `tests/test_setup.py`, `tests/test_deploy.py` (additions) |
| `sentry-key-disable` marks the project's client keys inactive and `sentry-key-enable` active again; `sentry-revoke-key KEY=` revokes one key that is not the one stored; each refuses a key of another project | `tests/test_sentry_setup.py` |
| `sentry-setup`: creates the project `penguinslicer` (platform `python`, `default_rules` false), sets `scrubIPAddresses` true, finds spike protection on, and creates the workflow `penguinslicer: mail on a new issue` with three triggers, frequency 0, mailing the one member, linked to the project's issue stream. A second run prints `found` for each item. It refuses to create, change or delete any slug that does not begin `penguinslicer`, exits 1 naming refusals, and creates no monitor. It refuses to go on when the organisation has more than one member. Every call has a timeout. The token and the DSN print as `[removed]`. `--new-key` makes a new client key | `tests/test_sentry_setup.py` |
| The shape recorder: given FakeSentry answers holding a planted DSN, client key `secret` and `public`, a member's name, mail address and id, the mirror's project slugs and ids, the organisation's slug and id, and the token, the files `sentry-calibration` writes and what it prints hold none of them. They hold only key paths, types, status codes, counts and the slug `penguinslicer` | `tests/test_sentry_calibration.py` |
| The deploy command's sender: run lines `start`, `progress` (60 s) and `finish` with one `trace_id` for the run. A failed step sends one error holding the step's name, exit code, time and line number, and never a line of its output (a failing step whose output holds every planted value). In every string the sender builds, `SENTRY_AUTH_TOKEN`, the DSN and each of the owner's values in the environment are replaced by `[removed]`, with each planted in a step's name and in the run's figures. Titles stay under 100 characters. Sentry down never stops a deploy and never changes a step's exit status. Without a DSN it prints `sentry: not sent: no DSN` | `tests/test_sentry_send.py` |
| `deploy` prints the month's use at its end, PenguinSlicer's and the organisation's together, and a warning past 2,500. When Sentry does not answer it prints `sentry: month's use not read` and goes on | `tests/test_deploy.py` (additions) |
| The read commands print from FakeSentry, in Pacific times: `sentry-repeating`, `sentry-usage` (from the 14th; PenguinSlicer's, the organisation's other projects as one figure, and the total), `sentry-recent` (open issues with an error after the last deploy marked `reopened after deploy, not resolved`), `sentry-logs` (asking for the most accurate search), `runs`, `requests` and `failures` | `tests/test_sentry_read.py` |
| `sentry-resolve` marks one issue of `penguinslicer` resolved and refuses an issue of another project | `tests/test_sentry_read.py` |
| `sentry-test MARK=` sends the deploy command's own test error (fingerprint `[deploy, test]`) and line, then reads back, on a moved clock for up to 300 s, the marked error and line of each service and of the deploy command, and the release's first `request_summary` line. It exits 1 naming any not read back, or any planted value that arrived | `tests/test_sentry_read.py` |
| `sentry-hosted-test MARK=` runs `railway ssh` into each service, naming the project from `settings.toml`, `production` and the service in code, and runs each service's `sentry-test --mark`. It refuses without `SSH_AUTH_SOCK`, names any service whose command failed, and never prints the command's environment. It is tested with a stand-in for the `railway` program | `tests/test_sentry_hosted.py` |
| `sentry-workfolder-check`: refuses unless the slice service lists no slice job; writes a marker in `/work`; ends the slice service process with SIGKILL; asks for the deployment's state no more often than every 10 s until it serves again; reports whether the marker is there. Tested with the same stand-in, and with a stand-in that never serves again (a bound on the asks) | `tests/test_sentry_hosted.py` |
| The deploy command's kinds and attributes equal the example's for `deploy`, both ways | `tests/test_sentry_events_contract.py` |
| The stand-in front server's joints report carries `failing` | `tests/test_walk.py` (additions, through `front_standin.py`) |

The make targets added to `deploy/Makefile`, all outside every suite: `sentry-setup [ARGS=]`,
`sentry-usage`, `sentry-recent MIN=`, `sentry-logs MIN= [QUERY=]`, `sentry-repeating HOURS=`,
`runs HOURS=`, `requests HOURS=`, `failures HOURS=`, `sentry-resolve ISSUE=`,
`sentry-test MARK=`, `sentry-hosted-test MARK=`, `sentry-workfolder-check`,
`sentry-key-disable`, `sentry-key-enable`, `sentry-revoke-key KEY=`, and
`sentry-calibration` (the read-only calls, reduced to shape).

**Traps:** the repository is public. Nothing read from real Sentry is written to a file, or
printed by the calibration commands, except reduced to shape (ruling 1). Each Railway
command names the project, the environment and the service in code.

### Unit E: Documents

E starts once A, B1, B2, C1, C2, R and D are merged. Each document then describes the code as
built:

- `front/README.md` and `front/README-details.md`: "The log", "Reading", "The report of the
  joints", "Two front servers at once", "Secrets and settings", and "By phase", with the
  sections added to the opening paragraph's list.
- `slice/README.md` and `slice/README-details.md`: "Settings", "Progress, cancellation and
  cleanup", and "The log the front server collects", with the items moved out of "To be
  built".
- `delivery/README.md` and `delivery/README-details.md`: "Connector telemetry" and the
  relay's lines.
- `wizard/README.md` and `wizard/README-details.md`: "What the wizard reports about itself",
  as far as the kinds of the page's reports.
- `deploy/README.md`, with the off state and the key commands.
- [The architecture](../architecture.md): "Reading what happened", "All the state, in one
  table" (the mark's path as built), "Security", and what runs where, with the slice
  service's first outside service.
- [The hosting guide](../guides/hosting.md): the settings table, the token, the Sentry steps
  of setting up and deploying, the off state, and putting the previous release back.
- [The plan](penguin-slicer-plan.md):
  - "Supportable from the server" gains its sentence;
  - the backlog entry "Errors to Sentry" is removed;
  - "The regular look for errors, run by itself" is corrected;
  - a new entry, "Slow-request thresholds moved", holds the design's review of the
    thresholds after two weeks of summaries.
- [The ledger of looks](../error-looks.md), with the new form of an entry's counts line, and
  `.claude/commands/error-look.md`.
- [CLAUDE.md](../../CLAUDE.md):
  - the component table rows (front, slice, delivery and deploy, with the new targets);
  - "Deploying and reading production", with a short "Reading Sentry" note naming
    `sentry-repeating`, `sentry-recent`, `sentry-logs`, `runs`, `sentry-usage` and
    `sentry-resolve`;
  - the quality bar's sentence about the reports `errors` and `panel`, which becomes
    `panel` alone;
  - the contracts list, which gains the new contract.
- The guides of the components (`README.md`) hold no code-level names.

The check for E: `make -C onshape test` passes. The review of the whole reads each changed
document. No make target checks links or prose, so this check is a reviewer's reading, not a
test.

### Join tests, written on the joining branch

| Test | Needs | Shows | Command |
|---|---|---|---|
| J1 `front/tests/test_sentry_planted_relay.py` | B1, R | The planted-values test on every relay path, with the real relay's `values_in_hand()` and its exception fields | `make -C front test` |
| J2 `slice/tests/test_sentry_slicer_failures.py` | C1, C2 | The details' table of required failures from end to end: stand-in Orca, then the pool, then `SafeLog`, then the fake sender. One finish line for each failure, and an error only for the service's kind | `make -C slice test` |
| J3 `front/tests/test_sentry_front_lines.py` | B1, B2 | Each B2 event written by the real code reaches the fake sender as its row says: the restart error, the lost finish line and error, sign-in failing, late and failing, slow and summary lines within their ceiling, an early warning once while it stands, and the sweep's finish line carrying B1's counts through `ctx["sentry_counts"]` | `make -C front test` |
| J4 | A, B1, C1, D | The three contract tests pass on the joined tree, both ways | `make -C front test`, `make -C slice test`, `make -C deploy test` |
| J5 `front/tests/test_sentry_relay_ticks.py` | B2, R | The real relay's `last_tick_at` left past its limit gives `background_work_late` for the relay's rounds | `make -C front test` |

The joined suite (`make -C together test`) gains no test. What only real processes show
here is shown by the front server's real-process test and the slice service's subprocess
tests, inside their own suites. `together/joined/servers.py` already removes every
`PENGUIN_*` variable from the servers it starts, so no joined server can reach Sentry.

## Verification

Each guarantee of the design, the test that holds it, and the command that runs it. A test
named here that does not exist is written by its unit.

| Guarantee (design section) | Test | Command |
|---|---|---|
| Every line still goes to the log bucket whole; Sentry gets only the routed kinds ("What the work does") | `test_log.py` additions (routing follows keeping); `test_sentry_rows.py` in both services | `make -C front test`, `make -C slice test` |
| Two services send to one project; the page and the connector load no Sentry library ("What the work does") | `test_sentry_imports.py` in both services, the front server's reading `wizard/src/`, `onshape/src/` and `delivery/connector/` | `make -C front test`, `make -C slice test` |
| The DSN is a private setting of each service, never in the repository ("What the work does") | `test_settings.py` (deploy), `test_sentry_setup.py` (never printed), `test_sentry_calibration.py` (nothing recorded but shapes) | `make -C deploy test` |
| Nothing is reported twice; the gathering routes nothing ("Where each stream goes") | `test_sentry_gathering.py` | `make -C front test` |
| Every line has a row; a test fails on a line with none ("Where each stream goes") | `test_sentry_routes.py` in both services | `make -C front test`, `make -C slice test` |
| The table of streams, row by row ("Where each stream goes") | `test_sentry_rows.py` (front, slice), J3, `test_sentry_send.py` (deploy) | the three fast suites |
| A failure of the service is an error; a failure a user can act on is a `user_failure` line; routine answers are lines; a placement failure is never an error and its sentence never goes ("Which failures are Sentry errors", decision 22) | `test_sentry_rows.py` in both services | `make -C front test`, `make -C slice test` |
| Clients that are not signed in make no error but a broken sign-in, `front.sign_in_unavailable` and an unexpected failure ("Which failures are Sentry errors") | `test_sentry_rows.py` (front); `test_signing_in_failing.py` | `make -C front test` |
| A hosted start in the reduced form is an error ("Which failures are Sentry errors") | `test_sentry_rows.py` (front) | `make -C front test` |
| A front server that crashed and came back says so, and one of today's release replaced late does not ("Which failures are Sentry errors") | `test_newest.py` additions, J3 | `make -C front test` |
| A printer of a model not yet seen gives one error for each model | `test_sentry_decide.py` (`once` entries, `ONCE_ENTRIES`); its row waits for its event (disagreement 6) | `make -C front test` |
| Every failed slice job reaches Sentry with its cause in full, each free text cut at 8,192 characters; a failure of the service's kind is also an error ("Errors from the slicer") | `test_job_figures_failures.py`, `test_sentry_gate.py` (slice, the cut), J2 | `make -C slice test` |
| An exception, one that ends the process, and a setting refused at start, each sent by the slice service itself ("Errors from the slicer") | `test_sentry_rows.py`, `test_sentry_process.py` (slice) | `make -C slice test` |
| An exception in a slice job's thread for every slice job is one error, then repeats ("Errors from the slicer", "The gate") | `test_sentry_threads.py` | `make -C slice test` |
| A restart without a stop is reported when the work folder survives ("Errors from the slicer") | `test_sentry_running.py`; at Railway, `sentry-workfolder-check` | `make -C slice test`; calibration step 4 |
| A slice service process killed outright: its slice jobs shown lost by the front server, once each, across restarts and two front servers ("Errors from the slicer") | `test_slice_lost.py`, J3 | `make -C front test` |
| A repeating failure is sent once; the three ways a fault is new again; each sender keeps its own record ("A fault sent once") | `test_sentry_decide.py`, `test_sentry_record.py` in both services | `make -C front test`, `make -C slice test` |
| One order for every limit: the repeating rule, the source limits (a sweep's 20, a connector's 5, a slice job's one), the shares 20 and 10, the held error, records written before exit ("A fault sent once") | `test_sentry_decide.py` in both services, `test_sentry_hooks.py`, `test_sentry_process.py` | `make -C front test`, `make -C slice test` |
| `sentry-resolve` exists, and the regular look lists issues reopened after a deploy ("A fault sent once") | `test_sentry_read.py` | `make -C deploy test` |
| The slice job's start, progress every 5 s, and finish lines, with their fields ("Long work") | `test_jobs.py`, `test_slicer.py` additions; `test_sentry_rows.py` (slice); J2 | `make -C slice test` |
| The interval is a setting ("Long work") | `test_limits.py` additions (unit A) | `make -C slice test` |
| The slice service's day ceilings, and a finish line never lost to the progress ceiling ("Long work") | `test_sentry_ceilings.py` (slice) | `make -C slice test` |
| Delivery job, sweep and deploy run lines, and the front server's 10,000 progress lines ("Long work") | `test_relay_delivery_progress.py`, `test_sentry_rows.py` (`delivery_ended`), `test_sweep_runs.py`, `test_sentry_send.py`, `test_sentry_ceilings.py` (front) | `make -C delivery test`, `make -C front test`, `make -C deploy test` |
| Slow-request lines by type, summaries every five minutes, the early warning when slow, at most 2,000 a day ("Slow requests") | `test_requests_timing.py`, `test_sentry_ceilings.py` (front), J3 | `make -C front test` |
| Early warnings, once while they stand; the Onshape allowance as an error ("Early warnings") | `test_early_warnings.py`, `test_load.py`, `test_sentry_rows.py` in both services, `test_relay_telemetry.py` additions | `make -C front test`, `make -C slice test`, `make -C delivery test` |
| Titles under 100 characters, the code as the fault's name, an incident id on the error and on its log line ("What the owner hears") | `test_sentry_titles.py` in both services, `test_sentry_send.py` (deploy's titles), `test_log.py` additions, `test_sentry_incident.py` | the three fast suites |
| The two reader reports are retired, and raw lines are read by incident and code ("What the owner hears") | `test_log_reading.py`, `test_log_reading_walk.py` | `make -C front test` |
| Each deploy prints the month's use ("What the owner hears") | `test_deploy.py` additions | `make -C deploy test` |
| The failure check every minute; `failing` in the joints report and in the deploy check ("The failure check") | `test_failure_check.py`, `test_joints.py`, `test_deploy_check.py` additions, J5 | `make -C front test` |
| The library's own capture is routed to the gate or off; a thousand exceptions stay within the share ("The gate") | `test_sentry_imports.py`, `test_sentry_hooks.py`, `test_sentry_threads.py`, `test_sentry_envelope.py` | `make -C front test`, `make -C slice test` |
| The never list, by field and in every string; the part name only in free text ("What never goes to Sentry", "Held by test") | `test_sentry_gate.py` and `test_sentry_planted.py` in both services, J1, `test_sentry_send.py` (the deploy command's replacement and its failing step) | the three fast suites |
| A test with the real library holds what it sends to a list of allowed keys ("Held by test") | `test_sentry_envelope.py` in both services | `make -C front test`, `make -C slice test` |
| A refused, dropped or unanswered send changes no answer and holds no work; the gate's own faults are caught; no write while a request waits ("When Sentry fails") | `test_sentry_faults.py` and `test_sentry_record.py` in both services, `test_sentry_real_process.py` | `make -C front test`, `make -C slice test` |
| A hosted service with no DSN does not start, so the running version keeps serving; `setup` never leaves the requirement without the DSN ("When Sentry fails") | `test_settings.py` (front) and `test_limits.py` (slice), unit A; `test_setup.py` (deploy) | `make -C front test`, `make -C slice test`, `make -C deploy test` |
| Off is off, and it survives `setup` and the deploy (ruling 3) | `test_setup.py`, `test_deploy.py` additions; `test_sentry_no_dsn.py` (front), `test_sentry_settings.py` (slice) | `make -C deploy test`, `make -C front test`, `make -C slice test` |
| Sentry's organisation has one member, and agents read it with their token ("What is kept where") | `test_sentry_setup.py` (refuses more than one member) | `make -C deploy test` |
| No shape between components changes but the additions listed, and older readers read the new ones ("Older versions together") | `test_previous_release.py` (slice); `test_newest.py` (the new record's fields read by today's code path); `test_deploy_check.py` (a report with `failing`) | `make -C slice test`, `make -C front test` |
| No deploy test reaches real Sentry (ruling 4) | `test_no_real_sentry.py` | `make -C deploy test` |
| Every required test of the details | Each one is a row of the unit tables above: the 1,000-thread tests, the table of required failures (C2 and J2), the planted-values tests, the envelope tests, the real-process and subprocess tests, the lost slice job tests, the sign-in tests, the restart tests, the order of limits, the profile's name, the memory figures, the interval, `setup` and `deploy` against a refusing FakeSentry | the four fast suites |

"The owner has nothing to do" ("What the owner must do") is a statement of the design, not a
checkable guarantee. The calibration run asks the owner once, only when the alert's fire
history cannot be read.

### The fakes that stand for Sentry

- **The fake sender** stands for the library inside each component's fast tests. It holds
  every event and line exactly as the gate hands it to the library.
- **The fake ingest** stands for Sentry's ingest in the front server's real-process test,
  the slice service's subprocess tests and the two `sentry-test` commands' tests. It is a
  receiver only. That the real Sentry keeps what it receives is believed, and the
  calibration run's read-back settles it.
- **FakeSentry** stands for Sentry's interface and ingest in `deploy/`'s tests. Its answers
  are written by hand from the shapes the calibration run recorded, with invented values.
  Its marks start from the mirror's (seen at the mirror against the real Sentry on
  Mon 2026-12-14 and Tue 2026-12-15):
  - **Seen:**
    - a project created with `default_rules` false gets one key named Default,
      `scrubIPAddresses` false until the setup sets it, and spike protection on;
    - a new project gets an error detector and an issue stream detector;
    - `key["dsn"]["public"]` is the DSN;
    - the workflow's shape is accepted and read back;
    - the errors dataset answers empty when nothing was seen;
    - a log line becomes readable about 61 s after acceptance;
    - only the most accurate search finds a test line among many;
    - the billing month starts on the 14th;
    - usage answers 400 while there is no project;
    - a log line without `trace_id` is accepted with 200 and then dropped.
  - **Believed:**
    - a free organisation takes a third project;
    - an issue is resolved through the interface with the token;
    - an error on a resolved issue mails;
    - a client key is disabled and revoked through the interface;
    - Sentry answers 429 past 5,000 a month;
    - a log attribute takes 8,192 characters;
    - the seven log keys and the `sentry.*` attributes are all a line needs;
    - the usage reading shows a third project's use;
    - spike protection bounds a flood.
  - The stand-in for Railway gains `variableDelete`, marked BELIEVED. It comes from
    Railway's public schema and has never been called in a trial.

### The calibration run

A set of commands outside every suite, run by one agent, counted against the shared 5,000
errors a month. It sends at most 6 errors and about a dozen log lines:

- the deploy command's test error, twice (once in step 1 and once in step 3, which reopens
  the issue resolved in step 1);
- the front server's test error;
- the slice service's test error;
- possibly the slice service's restart error, and one "slice service not answering", during
  step 4.

**What it may record (ruling 1).** It prints and saves only key names, types, status codes
and counts. It never records a DSN, a key, a mail address, a member's name or id, a token,
or the name or id of any organisation or project but the slug `penguinslicer`. The
repository is public. Before any recorded file under `deploy/tests/data/sentry/` is
committed, an agent who did not record it reads every file and the printed output, and
confirms that nothing in them identifies a person, an organisation, a project but
PenguinSlicer's, or a secret. This is the repository's rule for recorded data, and the
owner is not a step.

1. **During unit D's build, and again before the pull request is opened.**
   - `make -C deploy sentry-calibration` makes the read-only calls and saves their shapes.
   - `make -C deploy sentry-setup` creates the project and the workflow, and their shapes
     are read back and saved. FakeSentry's marks are corrected from both.
   - The DSN is read with the token, but not printed or saved.
   - `make -C deploy sentry-test MARK=<mark>` sends the deploy command's test error and
     line and reads both back. Then `make -C deploy sentry-resolve ISSUE=<that issue>`
     proves the token can resolve.

   **If the organisation refuses the project, or the token lacks a scope,** the run stops
   and the owner is told what was refused. The pull request then ships the code in
   [the off state](#the-off-state): `sentry_dsn = false` and `PENGUIN_SENTRY_REQUIRED = "0"`
   on both services.
2. **At shipping, after the merge to `main` and before any deploy.**
   `make -C deploy sentry-setup` (each item `found`), then `make -C deploy setup`. `setup`
   writes each service's DSN, then its requirement. The running release ignores both.
3. **After the deploy, before the deploy is called done.**
   - `make -C deploy sentry-usage` (before).
   - With a throwaway `railway ssh` key held in an `ssh-agent` in the scratch folder, run
     `make -C deploy sentry-hosted-test MARK=<mark>`. It runs each service's `sentry-test`
     in its container. The front server's plants the DSN's key, a documentation-range
     address, and a made-up serial number and access code given to its gate as values in
     hand. The slice service's plants the DSN's key and a documentation-range address.
   - Then `make -C deploy sentry-test MARK=<mark>` sends the deploy command's error and
     line, which reopens the issue resolved in step 1. It reads back the three errors,
     their lines, and the release's first `request_summary` (a line sent from the
     background round after the walk's requests were answered).
   - **It must show:** each error arrived with its title, tags, fingerprint and release;
     each log line was accepted and is readable; no planted value arrived.
   - No command reads the alert's fire history
     ([the backlog's entry](penguin-slicer-plan.md#reading-the-alerts-fire-history)), so the
     owner is asked, once, whether a second mail came for the deploy command's test issue.
4. **The work folder's survival.** `make -C deploy sentry-workfolder-check`, run once.
   While it runs, a slice submitted is refused, as at any restart of the slice service.
   Then `sentry-usage` (after).
5. **The record.** The results, in shapes and counts only, and every mark changed, go in
   `docs/orchestration/sentry/records/<date>-calibration.md`, read by the second agent as
   above. The throwaway key is removed from Railway.

## The off state

The one off state that stops sending and survives the next `setup` and the next deploy:

1. **By pull request,** under both `[services.penguinslicer-front]` and
   `[services.penguinslicer-slice]` of `deploy/settings.toml`: `sentry_dsn = false`, and in
   each `variables` table `PENGUIN_SENTRY_REQUIRED = "0"`.
2. **`make -C deploy setup`** from `main`. It writes the requirement `0` first, then removes
   `PENGUIN_SENTRY_DSN` from each service not marked. A later `setup` finds nothing to
   change.
3. **`make -C deploy deploy COMMIT=<main> ARGS="--every-service"`.** Railway gives a variable
   to a container only at its start, so the running containers keep the DSN until this
   deploy.

Neither service then sends, and both start. The deploy command never writes these
variables, so a later deploy keeps the state. `test_setup.py` and `test_deploy.py` hold
this.

**To stop at once**, before that deploy: `make -C deploy sentry-key-disable`. The senders'
sends are then refused, and they count them as drops; nothing else changes.
`make -C deploy sentry-key-enable` undoes it.

## Decisions this plan makes

Each decision was left to the builder by the details (*proposed*), is a matter the design is
silent on, or is one of the coordinator's rulings.

1. **The contracts are written as built in unit A, not under "To be built".** The feature
   reaches `main` in one pull request. The repository forbids tests reading
   `to-be-built/`, and the design has three suites read the example.
2. **The front server's work is two units, B1 and B2,** split by A's seams. The new lines B2
   writes are tested at the log line, with no Sentry. The event names in this plan are the
   only interface.
3. **The accepted line is written by the thread of a following started by `slices.py`,**
   as a new log line `slice_accepted`. `slices.py` hands the following the plate
   configuration's printer, filament, process and overrides, and whether it is a repeat.
   Followings started by the collector or a page's ask write no accepted line.
   `slice_submitted` is unchanged and routes nowhere. Finding the profile's name needs the
   group's configuration, which is a read of the state bucket. That read happens off the
   submit request. If it fails, the line carries `profile_name` null.
4. **A lost slice job is reported from the following itself** (`slice_job_lost`), never
   inferred from a line. Only `following.py` writes the event `slice_unknown`; `asking.py`
   and `printer.py` write `refused` with that reason. The direct call keeps the mark's
   write on the following's thread, before the line.
5. **Sign-in failing is counted where sign-ins happen**, in `signing_in.py`, across every
   address, and written as `sign_in_failing`. A trip is open when the callback found its
   cookie.
6. **`Newest.claim` reads the record it replaces before writing.** This is one more read of
   the state bucket, once a process, on the claim, which already writes there. A record is
   judged only when it carries `stops_marked`, which only this release writes.
7. **No new route for the test send.** Each service's `sentry-test` runs in its container
   through `sentry-hosted-test`, built by D. The background round's sending is proven by
   reading back the release's first `request_summary`. This keeps the walk's rule that
   nothing is added to the front server for the test identity. The front server's command
   is built by B1 and the slice service's by C1, each with a test.
8. **Settings:** the names and forms in [Fixed settings](#fixed-settings). The slow
   thresholds are one setting in the rate-limits form. Shares, ceilings, `SENTRY_TEXT_CHARS`
   (8,192), `ONCE_ENTRIES` (200), `SIGN_IN_FAILURES_IN_A_ROW` (3), `REPEAT_LINE_S`,
   `RETAIN_S`, `RESEND_S` and `ONSHAPE_LEFT_ALERT` are constants, changed by pull request
   like the settings file.
9. **The DSN's forms:** with the requirement `1`, only the hosted form (`https`, a host that
   is not loopback). With it off, the loopback form too (`http`, a port), for the fake
   ingest. A hosted service is never loosened.
10. **The front server's record of faults sent is read in `build`, before `create_app`.**
    So the reduced form's error is decided against it. If the bucket does not answer, the
    front server starts unread (at most 5 errors).
11. **The mark for a lost slice job is `sliced/sentry/lost/<job>.json`.** This avoids the
    sweep's layout (disagreement 2).
12. **The two lines that bypass `Log.write_as`** (`log_bucket_unwritable`,
    `log_lines_dropped`) are routed where they are printed.
13. **The memory share** of `memory-high` is read from the cgroup's `memory.max` in each
    service, through a new helper beside `load.py` and `service_memory_kb`.
14. **Delivery progress** comes from the relay's tick, at intervals that are relay settings
    (`delivery_transfer_progress_s` 60, `delivery_print_progress_s` 600). The relay holds
    the delivery job's state in `deliveries.py`, and its tick already runs.
15. **The exception fields on the relay's lines** are added by the relay (unit R), since the
    router never parses `trace`.
16. **Rows for events the details' tables miss:**
    - `cookie_key_made`, `relay_key_made`, `dev_identity_reachable` and
      `stop_connector_answers_cut`: line `container`, warning.
    - `sliced_sha256_unwritten` and `configuration_invalid` (a saved configuration that
      cannot be used): error, under the repeating rule.
    - `slices_list_retry` and `sliced_file_retry`: nothing, though their retries count
      toward `store-retrying`.
    - Every other unlisted front event (`cookie_*`, `groups_*`, `panel_page`,
      `panel_user_mismatch`, `pick`, `sign_out`, `slice_followed`, `slice_ended`,
      `slice_progress`, `slice_log_cursor_moved`, `slice_log_resumed`,
      `slice_stream_reopening`, `slices_collected`, `sliced_file_already_stored`,
      `sliced_record_deleted`, `abandoned_writes_removed`, `log_files_removed`,
      `previous_key_connectors_listed`): nothing.
    - `start_refused` is not sent: the sender may not exist yet, and the DSN may be the
      setting refused. Railway's health check reports it.
17. **`printer_report_unread` routes as an error for every model** until
    [other Bambu Lab models](../specs/2026-12-15-sentry-design.md#what-this-design-needs-from-the-others)
    adds the notion of a model not yet seen. The H2S is today's only model.
18. **The two services' `sentry-test` commands write no record,** and use the fingerprints
    `[front, test]` and `[slice, test]`. So the calibration run never moves a day's share
    or a record.
19. **The run id and the test mark** are `secrets.token_hex(6)`, the incident's form.
20. **The fake ingest is each component's own test code** (`front/tests/sentry_ingest.py`,
    `slice/tests/sentry_ingest.py`), since components share only contracts.
21. **The required failures are tested at two levels** (C2 and C1), and from end to end in
    J2, so that C1 and C2 can run at the same time.
22. **A placement failure is the user's situation, not a fault of the service** (the
    orchestrator's decision). A part that does not fit, or parts too close, is never a
    Sentry error. The placement codes are:
    - `slice.part_too_large`, `slice.placement_off_plate`, `slice.placement_too_tall` and
      `slice.placement_too_close`;
    - `slice.orca_too_close`, `slice.crosses_edge`, `slice.left_off_plate` and
      `slice.rests_on_an_edge`.

    Their finish line and their `user_failure` line in Sentry carry the code and the
    figures (counts, distances, sizes), and never the sentence, `error_detail` or
    `orca_reason`, which name the part or the instances. The log bucket keeps the whole
    line. This narrows, for these codes alone, the design's rule that an error's cause text
    goes. The design's known limit (free text naming a part) then holds only for failures
    of other kinds.
23. **`setup` writes the requirement only after the DSN** (ruling 3). A service never holds
    the requirement without the DSN, so a deploy of `main` never fails for want of the DSN.
24. **No test of `deploy/` reaches real Sentry** (ruling 4). The suite's `conftest.py`
    removes the token and blocks the default opener.
25. **The calibration run records shapes only, and a second agent reads them before they
    are committed** (ruling 1).
26. **`sentry-usage` and the deploy's last line give the organisation's other projects as
    one figure,** so no printed line names the mirror's projects.
27. **The cut at 8,192 characters is the one limit on "in full"**, and the hand-off to the
    owner names it. The log bucket keeps every text whole.
28. **The seams' exact shapes are those of [The seams as landed](#the-seams-as-landed-unit-a)**
    (unit A): the smallest that let six units work apart, among them the request types'
    names, the failure check's work names, and `SafeLog`'s hooks each guarded on its own so
    that a failing hook never loses a line.

## Where the design and the code disagree

1. **`sliced_file_lost` and the lost slice job report one fault twice.** The details make
   `slice.file_gone` with no `stored` or `failed` record a trigger of "slice job lost"
   (`_write_lost`). But `_write_lost` already writes `sliced_file_lost` there
   (`following.py` 558-579), and the details make `sliced_file_lost` an error of its own.
   `slice.file_gone` also means the slice service still knows the slice job and that it
   ended `done`, so it did end with a final report. **Recommendation:** a lost slice job
   only on `slice.unknown_job` before any final report. `slice.file_gone` with no record,
   and `slice.unknown_job` after a final `done`, are `sliced_file_lost` alone (B2's tests
   say so).
2. **The proposed mark `sliced/sentry-lost/<job>.json` would be read by the sweep as a
   sliced record of the user key `sentry-lost`.** The sweep takes every
   `sliced/<a>/<b>.json` (`sweep.py` 104-117). Each mark would be read as a malformed
   record, and each sweep would write `sweep_item_failed`, which is itself a Sentry error.
   **Recommendation:** `sliced/sentry/lost/<job>.json`. Its three segments are skipped by
   the sweep's `len(parts) != 2`, and the lifecycle rule on `sliced/` still removes it.
   The design's table "New entities and identifiers" is to be read with this name.
3. **`Newest.claim` writes its record without reading the one it replaces** (`newest.py`
   159-177). The restart report needs that read. Today's record already carries `round`
   and never `stopped_at` (`newest.py` 124-127), so the details' "no `round`" does not mark
   a previous release. **Recommendation:** decision 6, with `stops_marked`.
4. **Two lines never pass `Log.write_as`.** `log_bucket_unwritable` and
   `log_lines_dropped` are printed or written directly (`log.py` 222-250), so routing from
   `write_as` alone misses the log bucket refusing files, which the design names as a
   Sentry error. **Recommendation:** decision 12.
5. **`load.py` reads no cgroup limit.** It reads `VmRSS` only, so "75 percent of the
   container's limit, read as `load.py` reads it" has no source in either service.
   **Recommendation:** decision 13.
6. **Events and documents of the other five specs are not in this worktree.**
   - `printer_unknown_to_relay`, `printer_model_not_yet_seen`, `printer_record_upgraded`,
     `configuration_history_failed`, the printer's id on the relay's lines, and the notion
     of a model "not yet seen" come with PR 164's specs, unbuilt.
   - The details link `docs/orchestration/before-other-teams/sentry-conventions-brief.md`
     and the review of the design, neither of which is in this worktree.

   **Recommendation:** rows only for events that exist. The `once` entries and the
   connector's limit are built and tested through `decide` directly. Each of those specs'
   builds adds its rows, and the `ROUTES` test forces it. See decision 17. The traps are
   written out in this plan.
7. **The relay's failure lines carry text, not an exception.** For example, `tick_failed`
   carries `error` text and `trace` text (`service.py` 571-577). The router must not parse
   trace text. **Recommendation:** decision 15, in unit R.
8. **The proposed test route for the test identity contradicts `walk_identity.py`**, which
   says nothing is added to the front server for the walk. **Recommendation:** decision 7.
9. **Leaving the DSN unset is not an off state while the requirement is `1`.** The service
   then refuses to start. Also, `setup` writes the DSN to every marked service again and
   never writes an empty value (`setup.py` 165-167), and variables reach a container only
   at a deploy (`railway.py` 185-202). **Recommendation:** [the off state](#the-off-state).
10. **The delivery job's finish figures differ.** The details name `fetch_s`, `upload_s` and
    `print_s`. The relay writes `to_printer_s` (from the send to the print's start, which
    covers the fetch and the upload) and `printed_s` on `delivery_ended`, with
    `size_bytes` (`service.py` 1357-1366). **Recommendation:** the finish line carries the
    relay's three figures as they are, and the contract names them. Splitting the fetch
    from the upload would need a new moment in the relay, for no reader that asks for it.

## Shipping

1. **Merges into `feature/sentry`:** A first, then B1, B2, C1, C2, R and D in the order they
   finish, then the join tests J1 to J5, then E. After every merge, the suites of the
   components touched pass on the joined branch.
2. **One review of the whole,** by an agent who built none of it, as the quality bar asks:
   - every suite rerun in random order;
   - the gate's replacement and never fields mutated by hand, with the planted tests seen
     to fail;
   - hostile inputs at the connector's telemetry and the page's reports;
   - `make -C together test` passing;
   - the recorded shapes read by an agent who did not record them.
3. **The calibration run's step 1 passes before the pull request is opened.** If it fails,
   `settings.toml` on the branch is set to the off state before the pull request is opened,
   and the owner is told what Sentry refused.
4. **One pull request** from `feature/sentry` to `main`, opened and merged by the agent
   (the repository's exception for PenguinSlicer). From then on, `main` deploys in every
   state: Railway holds the requirement only where it holds the DSN (decision 23), and a
   service with neither starts and sends nothing.
5. **Before the deploy, from `main`:** `make -C deploy sentry-setup`, then
   `make -C deploy setup`. This needs Railway's tool on the path
   (`export PATH=/repos/popcornpenguins/.tools:$PATH`), the owner's three values and
   `SENTRY_AUTH_TOKEN` in the shell. If `setup` exits 1 naming a service without a DSN, that
   service holds no requirement, and the deploy still goes ahead with Sentry silent there.
   The calibration run's step 3 then fails, and the deploy is not called done.
6. **The deploy:** `make -C deploy deploy COMMIT=<the merge commit of main> ARGS="--every-service"`.
   The slice service is deployed first.
7. **The deploy check and the walk must show:**
   - both services healthy at the new release;
   - `reduced` empty;
   - `failing` empty;
   - the slice service heard by the front server;
   - the walk passing;
   - the deploy's last line giving the month's Sentry use.

   Then the calibration run's step 3 must pass before the deploy is called done. Step 4 runs
   once after it.
8. **A rollback** is the deploy command with the previous commit of `main` and
   `--every-service`. The release before this one never reads `PENGUIN_SENTRY_*`, so it
   starts and runs as before with those variables in place. Its records in the state
   bucket and in `/work` are ignored files. A deploy forward again finds them and goes on.
   To stop sending without a rollback, use [the off state](#the-off-state).

## Risks, riskiest first

1. **The shared organisation may refuse the project, or the token may lack a scope.** That a
   free organisation takes a third project, and that the token can resolve issues and
   disable keys, are all believed. The calibration run's step 1 finds out before the pull
   request is opened. A refusal ships the code in the off state, and only the owner can
   widen the token or the plan.
2. **Log lines may be accepted and then dropped.** That the seven keys and the `sentry.*`
   attributes are all a line needs is believed. The mirror saw a line accepted with 200 and
   then dropped. A mistake here loses the whole long-work stream silently, and only the
   read-back against real Sentry can show it. That is why the deploy is not called done
   without it.
3. **A fault in either gate can spend the 5,000 errors a month shared with the mirror,**
   blinding both projects. The shares, the repeating rule and the source limits are
   PenguinSlicer's own code, and the free plan has no limit for one sender (believed). The
   1,000-thread tests, the order-of-limits tests and the ceilings carry this risk.
4. **A never-list value may reach an outside service, or a recorded answer the public
   repository.** A sent event cannot be taken back, and neither can a commit to a public
   repository. The replacement depends on every path that holds a serial number or an
   address being named, because a serial has no shape a pattern can catch. A new path
   added later passes no test unless it is added to the table. The recorder's test and the
   second agent's reading carry the recorded answers.
5. **The library may run inside a request or past the stop.** A flush or a send on a
   request's thread, or a flush past Railway's draining time, would slow users or cut a
   stop. The real-process test and the stop tests hold it. Whether Railway lets the
   library's thread send between requests is believed until the calibration run.
6. **The seams may not hold.** A's seams let six units work in separate files. If a unit
   finds it must edit a file another owns, it stops and the orchestrator orders the two.
   The routing tests can pass in each worktree yet fail on the join; the fixed event names
   and the join tests carry this.
7. **The calibration run's kill step interrupts the slice service** for a restart's length
   at Railway. A slice submitted then is refused, as at any restart. The step also needs a
   `railway ssh` key held and removed as the gotchas say.
8. **Railway's request budget** (1,000 an hour, shared with other agents) is spent by
   `setup`, the deploy and the `railway ssh` steps together. The deploy command's floor of
   100 requests left stops it short rather than running dry. The kill step asks for the
   state no more often than every 10 s.
9. **The rows of the other five specs come later.** Until they are built, a printer of
   another model is reported as an ordinary unread field, not as a model not yet seen.

## Review folded in

The findings of [the review of this plan](2026-12-16-sentry-plan-review.md), by number:

| Finding | Where it was addressed |
|---|---|
| 1 Recorded answers in a public repository | [The calibration run](#the-calibration-run) ("What it may record"), D's `test_sentry_calibration.py`, decision 25, ruling 1 |
| 2 `penguin_front sentry-test` built by no unit | B1's deliverables, "Works in" (`__main__.py`) and `test_sentry_test_command.py`; decision 7 |
| 3 The off state did not stop sending | [The off state](#the-off-state), D's off-state tests, disagreement 9 |
| 4 Requirement without the DSN, and the merge before the step that could fail | D's `setup` row, decision 23, Shipping steps 3 to 5, calibration step 1 |
| 5 D's suite could reach real Sentry | D's `test_no_real_sentry.py`, decision 24 |
| 6 The deploy check's reading of `failing` | B2 owns `deploy_check.py` and its test; D adds `failing` to `front_standin.py` |
| 7 The DSN's form refused the tests' DSN | [Fixed settings](#fixed-settings), decision 9, the rows in A, B1 and C1 |
| 8 The accepted line's three starts | B2's `test_slice_accepted.py`, decision 3 |
| 9 Shared files not named | [Shared files and their seams](#shared-files-and-their-seams); unit A carries the seams |
| 10 Two seams not fixed (`counts`, `last_tick_at`) | A's `Sweeper(counts=...)` and `ctx["sentry_counts"]`, J3, J5 |
| 11 R's test paths and files | R's table (`delivery/relay/tests/`), R's "Works in" (`deliveries.py`) |
| 12 Guarantees with no named test | C1's slice job limit, `test_sentry_incident.py` and titles; B1's `front.sign_in_unavailable` row; the three contract tests; A's wizard kinds check; disagreement 10; D's replacement row and the member check |
| 13 Tests that could not fail | Contract tests both ways; the text check over `wizard/src/`, `onshape/src/` and `delivery/connector/`; the `test_newest.py` row for older readers; the owner's row made a statement |
| 14 Tests whose length a real interval may set | `PENGUIN_SENTRY_SUMMARY_S` takes fractions, and the real-process test waits on the `request_summary` line; C2's time limit met on the replaced timer |
| 15 Traps citing a review not in the repository | Each trap written out in full under its unit; the introduction |
| 16 Planted values that did not fit two senders | What each `sentry-test` plants, in B1, C1 and calibration step 3; the error count, which no longer needs a second round |
| 17 Checks with no make target | `sentry-setup [ARGS=]`, `sentry-revoke-key`, `sentry-key-disable` and `-enable`, `sentry-hosted-test`, `sentry-workfolder-check`; E's check stated as a reading |
| 18 The record of a previous release | `stops_marked` in [Fixed shapes](#fixed-shapes-kept-in-buckets-and-folders), B2's `test_newest.py`, decision 6, disagreement 3 |
| Note 19 The event `slice_unknown` | Decision 4 corrected |
| Note 20 The kill step's cost | Calibration step 4, risk 7 |
| Note 21 The cut at 8,192 characters | Decision 27, the Verification row |
| Note 22 The secret watch | B1's traps |
| Note 23 No printer id for the ceiling line | The relay contract's addition, R's row |
| Note 24 The thresholds' review | Unit E, the backlog entry |
| Note 25 The gathering's planted test | B1's `test_sentry_gathering.py` |
| Note 26 Other files naming the retired reports | B2's files (`front/Makefile`, `test_log_reading_walk.py`) |
| Note 27 Seven worktrees | "Seven worktrees at once" |
| Lens 1 The mark's name and the test mark's form | [Fixed shapes](#fixed-shapes-kept-in-buckets-and-folders), disagreement 2 |
| Lens 7 "DSN" and "address" | [Terms](#terms-of-this-plan) |
| Ruling 7 Placement failures | Decision 22, C1's row |
