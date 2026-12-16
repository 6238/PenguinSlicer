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

### Found while writing the documents

- **A pick still being read** (`onshape.still_reading`, a code of kind user) made a
  `user_failure` line each time a signed-in page asked again. It is an answer to ask again,
  part of ordinary work, and now sends nothing (`sentry.WAIT_CODES`); a row of
  `test_sentry_rows.py` holds it.
- **What `values_in_hand()` holds.** The relay's contract said it holds each paired-printer
  record's entered address; a record holds no address, only `printer_serial`. The contract
  now says what the code holds: the record's serial number, and the serial numbers and
  addresses of the syncs being answered and of the snapshots kept. Every address is also
  replaced by its shape.
- **`deploy/Makefile`'s comment** on `[sentry]` said the org and host must be filled in the
  settings file; it now says where the commands find them.

## The documents

Each describes the code as built, and says nothing has yet been sent to the real Sentry.

- [The front server's guide](../../front/README.md) and
  [details](../../front/README-details.md): "The log" (the sender to Sentry and the lines
  written for it), "Reading" (the retired reports, `--incident`, `--code`), "Two front
  servers at once" (`stops_marked`, `stopped_at`, the restart verdict), "Secrets and
  settings", the joints report's `failing`, the favicon and the file for crawlers, the
  opening paragraph's list and a "By phase" entry.
- [The slice service's guide](../../slice/README.md) and
  [details](../../slice/README-details.md): "Settings", "Progress, cancellation and cleanup"
  (the slice job's lines for Sentry, the slice service's own sender), "Asked to stop" (the
  flush), the modules table. "To be built" held no Sentry item.
- [Printer delivery's guide](../../delivery/README.md) and
  [details](../../delivery/README-details.md): "Connector telemetry" and what the front
  server's sender reads from the relay.
- [The wizard's guide](../../wizard/README.md) and [details](../../wizard/README-details.md):
  "What the wizard reports about itself", with each report's kind and what it becomes.
- [The deploy command's README](../../deploy/README.md): the Sentry commands, how the
  organisation and host are found, the off state and the key commands.
- [The architecture](../architecture.md): "Reading what happened", the state table (both
  records of faults sent, `running.json`, the mark as built), "Security" (the never list,
  the gate, the known limit, the DSN as the sixth secret) and what runs where.
- [The hosting guide](../guides/hosting.md): the shell's variables, the services' settings,
  setting Sentry up, reading it, turning it off, the deploy, putting the previous release
  back, replacing the DSN.
- [The plan](penguin-slicer-plan.md): "Supportable from the server", "The regular look for
  errors, run by itself", the backlog entry "Errors to Sentry" removed, and three entries
  added: "Slow-request thresholds moved", "The relay's rounds judged failing, not only late"
  and "The calibration run against the real Sentry".
- [The ledger of looks](../error-looks.md) (the counts line's new form) and
  `.claude/commands/error-look.md` (the look reads Sentry).
- [CLAUDE.md](../../CLAUDE.md): the component rows of front, slice, delivery and deploy, a
  "Reading Sentry" note, the regular look, the quality bar's `panel`, and the contracts list.
- [The contracts' README](../../contracts/README.md) already listed the new contract.

## The sweep before the merge

Over `git diff origin/main...HEAD` (195 files):

- **Settings and secrets.** Every new variable (`PENGUIN_SENTRY_DSN`, `_REQUIRED`,
  `_LOG_FLUSH_S`, `_SLOW_S`, `_SUMMARY_S`, `PENGUIN_SLICE_SENTRY_PROGRESS_S`, and for the
  commands `SENTRY_AUTH_TOKEN`, `SENTRY_ORG`, `SENTRY_HOST`) is in the hosting guide and the
  components' details. `deploy/settings.toml` holds `PENGUIN_SENTRY_REQUIRED` and
  `sentry_dsn` for both services; the four settings with a default are left out of it, as
  the file leaves out every other default.
- **Copies kept by hand.** The kinds' attributes are typed in the front server's `KINDS`, the
  slice service's `KIND_ATTRIBUTES` and the example; the three contract tests hold them equal.
  The slice service's `PLACEMENT_CODES` is the plan's decision 22 typed once; a new
  placement code would not be added to it by any check (left open below).
- **The old design.** No document or comment of the living set says the front server is the
  only sender or speaks of an allow list for Sentry (the allowlists found are Orca's
  environment's). No living document still points at the retired reports but to say they
  are retired.
- **Nothing identifying.** No Sentry address but made-up ones on `example.test`,
  `example.invalid` and loopback; no mail address but `owner@example.test`; IP addresses only
  in documentation ranges, private ranges and the made-up `1.2.3.4` of an existing test
  stand-in; no serial number but the planted `0938PLANTEDSNQZXW` and the stand-ins' own. No
  shape recorded from Sentry is committed: `deploy/tests/data/sentry/` does not exist yet.

## The final runs

Each fast suite twice, each in its own random order:

| Suite | First run | Second run |
|---|---|---|
| `make -C front test` | 4088 passed in 41.54s | 4088 passed in 41.18s |
| `make -C slice test` | 2568 passed in 30.35s | 2568 passed in 30.28s |
| `make -C delivery test` | 3411 passed, 152 deselected, 3333 subtests passed in 27.90s | 3411 passed, 152 deselected, 3333 subtests passed in 26.17s |
| `make -C deploy test` | 416 passed in 2.79s | 416 passed in 2.74s |
| `make -C onshape test` | ok | ok |
| `make -C wizard test` | 382 passed in 19.70s | 382 passed in 19.57s |

`make -C deploy coverage`: 100 percent. The five contract checks pass, and the three
`--self-test`s. `make -C together test` (with `PLAYWRIGHT_BROWSERS_PATH` at the pinned
Chromium): five runs, four with 15 passed (about 29 s), one with 1 failed, 14 passed (below).

## Left open

- **The calibration run against the real Sentry has not happened.** Nothing has been sent
  to Sentry; every statement about it is BELIEVED, among them how an organisation token
  names its organisation and host, and that log lines are kept. The plan's calibration step
  1 runs before the pull request is opened, and the backlog holds the entry.
- **A joined test failed once in five runs:**
  `together/tests/test_browser_printer.py::test_a_user_pairs_slices_sends_and_follows_the_print_to_the_last_print_note`
  read the paired printer's name as "Bambu Lab printer" where it expects "Bambu Lab H2S".
  The test reads the name as soon as the icon reads Free, which may come before the sync
  carrying the serial number the model is read from; that is a guess, the cause is not
  found. This branch changes nothing under `together/` or in the pairing; it needs fixing at
  its cause on its own.
- **The relay's rounds are judged late only**, never failing (above); backlog entry.
- **`PLACEMENT_CODES`** in the slice service's sender is a list no check ties to the codes a
  placement check can give; a new placement code must be added to it by hand.
- **The restart's title** carries the weekday and date on its first time even on the same
  day, because the front server writes it so; the design's example shows the bare time.
- **The front server drops `state` by name** (with exceptions for a few lines), so the
  `printer_event` kind's `state` reaches Sentry only on the lines it keeps it on.
- **The slice service's passing run prints 99 lines**, at the edge of the hundred the quality
  bar allows.
- **The design's known limit stands:** part names quoted in free text (Orca's reasons, the
  slice service's account of a failure, an exception's message) are sent for every failure
  but the eight placement failures.
