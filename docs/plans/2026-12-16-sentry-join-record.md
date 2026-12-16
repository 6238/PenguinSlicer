# The Sentry build: the join

The record of joining the seven units of [the Sentry plan](2026-12-16-sentry-plan.md) on
`feature/sentry`, written Wed 2026-12-16: each seam the units reported and how it was
settled, the join tests, the documents, the sweep before the merge, and what is left open.

## The merged whole

The six units merged into `feature/sentry` passed every fast suite and the five contract
checks as they were merged, before any change here. Nothing the merge itself broke needed
fixing.

## The seams and how each was settled

### The slice job's figures and the slice service's sender

- **The progress interval.** The job pool read `PENGUIN_SLICE_SENTRY_PROGRESS_S` from the
  process environment, so an environment handed to `web.create_app` never reached it.
  `create_app` now passes the interval its settings read (`progress_s=`), and the pool reads
  no environment (its default is `limits.DEFAULT_SENTRY_PROGRESS_S`). Held by
  `slice/tests/test_web.py::test_the_progress_interval_reaches_the_pool` and
  `test_jobs.py::test_the_interval_is_its_default_when_none_is_given`.
- **`time_share` and `memory_share`** joined the table of added fields in
  [the HTTP interface](../../contracts/slice-http-interface.md#fields-the-sentry-sender-reads),
  with `orca_sentence`.
- **`error_kind` and `orca_sentence` on the finish line.** `error_kind` stays the sender's
  to work out from the one table of kinds (`errors.SERVICE_CODES`); it is not written on
  the log line, and the contract says so. `orca_sentence` is now written by the pool on a
  failed final line, taken from the error report, so the line, the finish line in Sentry and
  the error carry Orca's own words. Orca's reason (`orca_reason`) and the slice service's
  account (`error_detail`) reach the error and the finish line whole, cut only at 8,192
  characters: J2 holds it for each required failure.
- **The stand-in Orca's two modes** (`reasons_all`, `empty_layers_warned`) are documented in
  `slice/tests/fake_orca.py` and used by C2's tests and by J2.
- **The progress timer.** The suite's tests that made a job pool without a timer ran real
  5-second `threading.Timer`s. An autouse fixture in `slice/tests/conftest.py`
  (`progress_timers`) now replaces `jobs.PROGRESS_TIMER` with timers only a test fires,
  suite-wide.

### The relay and the front server's sender

- **`code`, not `error_code`.** The relay's lines name an error code `code`, with
  `error_kind` beside it; [the relay's contract](../../contracts/relay-caller.md#what-the-front-servers-sentry-sender-reads)
  now says so. A gap behind it: a failure the relay answered reaches the page through
  `printer.PassedReport`, and the front server writes its own `error` line for it, which
  carried no `error_kind`; the row for `delivery.*` codes then sent nothing at all. The row
  now asks the relay's own table (`penguin_delivery_relay.errors.kind_of`) when the line
  carries no kind, so no table of the relay's is typed in the front server. Held by two new
  rows of `test_sentry_rows.py` written without `error_kind`.
- **`values_in_hand()`** is asked by the gate on every event (`Sender.in_hand`), relay
  paths included. J1 proves a whole serial number and an address that the real relay holds
  only in a sync's kept snapshot (the paired-printer record never took them, the state
  bucket refusing the write) never leave on any relay path, including the real relay's own
  `record_write_failed` line whose exception message quotes them; with `values_in_hand()`
  emptied the serial number leaks, so the test can fail.
- **The relay's rounds judged failing.** No seam was added. A tick that keeps failing
  finishes none, so the failure check turns it late after 60 s, and every failed tick is
  already its own Sentry error (`tick_failed`). The limit is stated in
  `front/src/penguin_front/failure_check.py` and in the documents, and the backlog holds an
  entry for the seam that would judge them failing.
- **Found while joining: the delivery job's start line.** The relay's `delivery` line is a
  page asking a delivery job's progress, which the page may do every second while it prints,
  and it was routed as the delivery job's start line. The start line now comes from the
  relay's `send` line (202, not a repeat); `delivery` sends nothing.

### The front server's new lines and its sender

- **Fields beyond the contract.** The front server's sender passes every field the gate does
  not drop (the design's "every other field goes"); the slice service's passes only the
  contract's attributes. Decided per field: the fields of the new lines a reader or a title
  uses joined the contract's kinds (`error`: `limit_s`, `stale_boot`, `stale_version`,
  `refreshed_at`, `seen_at`, `marked`; `container`: `work`, `since`, `limit_s`;
  `early_warning`: `count`, `run`, `p90_s`, `memory_bytes`, `duration_s`), in the example,
  the contract, the front server's `KINDS` and the slice service's `KIND_ATTRIBUTES`, which
  the contract tests hold to the example. The contract now says that a reader relies only on
  its names.
- **`ctx["sentry_counts"]`** gives only the counts that are not zero, which is `{}` on a
  quiet sweep: unit A's `test_seams.py` holds that. The contract's sweep figures now say a
  count left out is zero.
- **Kinds sent once.** `front_server_newest`, `front_server_took_up` and `slice_unknown`
  route nowhere because the new lines `front_server_restarted` and `slice_job_lost` carry
  those faults; checked against the design's rows, every kind it lists is sent by exactly
  one sender (`thread_failed` and `unexpected_exit` are in both services' tables, each for
  its own process).
- **Found by J3: the restart's title.** The front server writes the restart's times already
  in Pacific (`Fri 11-27 11:14`, `14:14`), and the sender parsed them as moments, so the
  title read "not seen from an unknown time to an unknown time". The sender now takes the
  line's own text when it has one of those two forms, and nothing else. Held by
  `test_sentry_titles.py`.

### The deploy command's readers and the senders

- **Telling kinds apart.** The readers told a kind by attributes only it carries; the slice
  service sends a held error as a warning line with its `code`, which `failures` would have
  counted as a failure a user could act on. Every log line of every sender now carries the
  attribute `kind` (`line_only` in the example), and the readers ask by it (`kind:repeat`,
  `kind:run`, `kind:summary`, `kind:slow`, `kind:user_failure`). A repeat line's
  `fingerprint` joins the fingerprint's parts with `|` in both services, as the readers
  assume; the contract says both. Held by the three contract tests and by
  `deploy/tests/test_sentry_read.py`, which plants a held error line that must not count.
- **The organisation and the host.** `deploy/settings.toml` keeps `[sentry] org` and `host`
  empty. The commands now take each from `SENTRY_ORG` and `SENTRY_HOST` when set, else from
  what an organisation token in `SENTRY_AUTH_TOKEN` names (its payload's `org`, and
  `region_url` or `url`), and refuse naming whichever is still missing. Built against
  FakeSentry only; how a real token names its organisation is BELIEVED
  (`config.token_names`), and the calibration run's first step shows it.

### Tokens and cookies in free text

The gate knows a user's cookie, `Authorization` and Onshape tokens only from the request in
hand. Searching the front server for a token or cookie value outside a request: the pick's
read (`picks._read_pick`) runs on its own thread with the user's Onshape tokens and renews
them there. That thread now holds them in hand for the gate (`sentry.holding`), as renewed
too. No other thread of the front server holds a user's token or cookie: the following,
gathering, sweep, newest and failure-check loops hold none, and the connector's token is met
only in its requests. Held by two tests in `test_sentry_gate.py`.

### File contents, part names and geometry

The slice service leaves `error_detail` out of an upload's refusal, and the eight placement
failures carry codes and figures only. Checked in both senders:

- Every field that holds file contents, geometry or part names as a field is a never field
  in both (the front server also drops `name` on `part_uploaded` and `file` on the delivery
  and sliced-file lines, where they name a part). A sliced file's `description` ("3
  instances of Bracket") was not a never field of the front server; it is now, though no
  routed line carries it today.
- The connector's telemetry carries no file name as a field; its free text (`detail`,
  `message`) may quote one, the design's known limit.
- What still reaches Sentry: part names quoted in free text (Orca's warnings in
  `orca_reason`, the slice service's account of a failure about instances, an exception's
  message), for failures other than placement. This is the design's known limit; the
  sliced file's own name is always `plate.gcode.3mf`.

## The join tests

| Test | What it shows that no faster test can |
|---|---|
| J1 `front/tests/test_sentry_planted_relay.py` | The real relay, made by the front server, hands the gate a serial number and an address held only in a kept snapshot, and its real exception line reaches the gate |
| J2 `slice/tests/test_sentry_slicer_failures.py` | The fields the pool writes for six real failures of the stand-in Orca meet the sender's row: one finish line each, an error only for the service's kind, Orca's reason whole |
| J3 `front/tests/test_sentry_front_lines.py` | Each new line, written by the real code with its real fields, meets its real row: the restart, the lost slice job, sign-in failing, late and failing, slow and summary within the ceiling, an early warning once, the sweep's counts |
| J4 | The three contract tests pass on the joined tree, both ways (in each suite) |
| J5 `front/tests/test_sentry_relay_ticks.py` | The front server's failure check reads the `last_tick_at` of the relay it really runs |

None needs the real Orca; none waits on a real interval or reaches outside the container.

## The documents

DOCUMENTS

## The sweep before the merge

SWEEP

## The final runs

RUNS

## Left open

OPEN
