# Sentry's kinds and attributes

The names of what PenguinSlicer sends to Sentry: the kinds of error and log line, their tags,
and every attribute name the senders write and the deploy command's Sentry commands read.
Three senders write them, each through its own gate: the front server (for itself, the relay,
the page and the printer connector), the slice service, and the deploy command. The page and
the printer connector send nothing themselves. Every send goes to one Sentry project,
`penguinslicer`.

[examples/sentry-events.json](examples/sentry-events.json) holds every name below as data,
for the suites to read. The suites of `front/`, `slice/` and `deploy/` each compare it with
their code both ways: the kinds and attributes a sender's code writes or reads are exactly
those the example gives that sender, no more and no fewer, read from the sender's routing
table and its builders rather than typed again in a test.

A sender may add an attribute here, in the example and in this file in one commit; it never
renames or drops one ([Rules](README.md#rules)).

## What is never sent

This contract names what may be sent; the senders' gates decide what is not, by name and in
every string, before anything reaches Sentry's library: part and instance names as fields,
geometry and file contents, every secret, header, cookie and query string, whole serial
numbers and addresses. Free text (a cause, a reason, an exception's message) is sent after
the gate's replacement, cut at 8,192 characters with `cut` true: the replacement comes first,
so a held value that runs across the cut never leaves in part. The log bucket keeps the line as
the log has it.

**Only an Onshape group whose record is kept in full is named.** An error or a line of any other
Onshape group, or of none that is known, is made from the reduced line
([The record of a group](../front/README-details.md#the-record-of-a-group),
[the slice service's](slice-http-interface.md#the-record-of-a-group)): the names of people, Onshape
groups, printers, printer connectors and profiles are left out, their ids are sent, and a free text
has "part 1", "part 2" for the names of parts.

### Addresses in every string

Every sender replaces each address in every string by `[address]`, by one rule: an IPv4
address is four numbers up to 255 joined by full stops that are not part of a longer run of
numbers and full stops (a letter, a full stop ending a sentence, `.local`, a port or a
bracket beside it does not save it); an IPv6 address is any valid one, with its zone, that
stands apart from words. [examples/sentry-addresses.json](examples/sentry-addresses.json)
holds the cases as data: each text, what may leave and how many addresses were replaced. The
suites of `front/`, `slice/` and `deploy/` each run every case through their own replacement,
so the three cannot drift apart.

### What a test send plants

Each sender's test send (`sentry-test --mark M`) plants values its gate must replace, none of
which may arrive: every sender's DSN's key, and the values listed by sender in
[examples/sentry-test-planted.json](examples/sentry-test-planted.json) (the front server's
documentation-range address, made-up serial number and made-up access code; the slice
service's documentation-range address; nothing more from the deploy command). The deploy
command's `sentry-test` looks for each of them, exactly and with its letter case, in every
item it reads back, and for nothing else: the word "planted" in a test send's own text is no
planted value. The suites of `front/` and `slice/` hold their senders' values to the table,
and the suite of `deploy/` holds the reader's list to it.

## Common attributes and tags

Every error and every log line carries:

| Attribute | Meaning |
|---|---|
| `component` | Who the line is about: `front`, `relay`, `connector`, `page`, `slice` or `deploy`. Never "part", which is the user's word for a part |
| `code_or_event` | The error code from [the error report](error-report.md), or the event name of the sender's routing table |
| `subject` | From a fixed set, never free text: a route's template, a fixed prefix of a path with its method, `other`, a work's name, or a page's step |
| `release` | `PENGUIN_RELEASE_COMMIT`, all 40 characters |
| `version` | The service's version (`PENGUIN_VERSION`), the build moment and seven characters |
| `user_key` | The user key, when the line concerns a user |
| `user_name` | The user's name, when known and the Onshape group's record is kept in full (the front server only) |
| `group` | The Onshape group's id, when known (the front server only) |
| `serial_end` | The last four characters of a printer's serial number, wherever the line has it |
| `cut` | `true` when the gate cut a free-text field at 8,192 characters |

Every log line also carries `kind`, the name of its kind in the table below (`line_only` in
the example); a reader tells one kind from another by it, never by which other attributes a
line happens to carry. An error carries no `kind`.

An error also carries `incident` (12 lowercase hexadecimal digits, the same id as on the log
line, [the error report](error-report.md#the-incident-on-the-log-line)) and `title` (under 100
characters).

The **tags** are `component`, `code_or_event`, `subject`, `release` and, on errors,
`incident`. Sentry's `user.id` is the user key and `user.username` the user's name. An
error's **fingerprint** is `[component, code_or_event, subject]`; an unexpected failure's is
`[component, exception class, top frame's file, function]`.

## The kinds

Each kind's attributes, beyond the common ones:

| Kind | Sent as | Attributes |
|---|---|---|
| `error` | Error | `code`, `error_kind`, `exception_class`, `exception_message`, `frames` (each `file`, `line`, `function`), `detail`, `error_detail`, `why`, `route`, `method`, `status`, `job`, `run`, `work`, `printer`, `printer_name`, `connector`, `connector_name`, `model`, `field`, `held`, `count`, `since`, `reason`, `what`, `step`, `calls_left`, `reduced`, `codes`, `exit_code`, `signal`, `step_name`, `setting`, `previous_process`, `jobs`, `orca_reason`, `failed_stage`, `thread`, `limit_s` (late or failing background work), `stale_boot`, `stale_version`, `refreshed_at`, `seen_at` (a front server restarted without a stop: the times in Pacific, as the title shows them), `marked` (a lost slice job's mark written) |
| `user_failure` | Log line, warning | `code`, `error_kind`, `detail`, `error_detail`, `route`, `method`, `status`, `job`, `what`, `step`, `printer`, `printer_name` |
| `routine` | Log line, info | `code`, `route`, `method`, `status`, `job` |
| `slice_accepted` | Log line, info | `job`, `profile_name`, `profiles_matching`, `override_count`, `plate_id`, `submission_id` |
| `container` | Log line, info or warning | `boot`, `process`, `memory_limit_mb`, `cpus`, `stood_down`, `cut`, `how`, `work`, `since`, `limit_s` (background work recovered) |
| `printer_event` | Log line, info | `printer`, `printer_name`, `connector`, `connector_name`, `delivery`, `state`, `since` |
| `connector` | Log line | `event`, `level`, `doing`, `exception_class`, `frames`, `message`, `detail`, `connector`, `connector_name`, `printer`, `printer_name`, `delivery`, `code` |
| `run` | Log line, info | `event`, `run`, `job`, `work`, `outcome`, `duration_s`, `errors_sent`, `sentry_drops`, `lines_held`, and the work's figures ([Long work](#long-work)) |
| `slow` | Log line, info | `direction` (`in` or `out`), `type`, `route`, `method`, `status`, `duration_s`, `bytes`, `in_flight`, `threads_in_use` |
| `summary` | Log line, info | `type`, `count`, the buckets `b_0_1`, `b_0_25`, `b_0_5`, `b_1`, `b_2`, `b_5`, `b_10`, `b_30`, `b_inf`, then `p50_s`, `p90_s`, `max_s`, `status_5xx`, `status_4xx`, `threads_max` |
| `early_warning` | Log line, warning | `warning`, `share`, `limit`, `model`, `field`, `connector`, `printer`, `event`, `bytes_today`, `count`, `run`, `p90_s`, `memory_bytes`, `duration_s` (the figures of the warning that has them), `reason`, `detail` (of a `connector-warning`, such as `upload_failed`: what the printer connector and the printer said, with no name, address or access code when the log line is reduced) |
| `repeat` | Log line, info | `fingerprint` (the repeated error's fingerprint, its parts joined by `\|`), `count`, `first_sent` |

The attributes above are those a reader may rely on. The two services' senders treat the
other fields of the line an error or a line is made from differently: the front server's
passes every field the gate does not drop, under the line's own name (the design's rule
"every other field goes"), and the slice service's passes only the attributes named here.
A reader never relies on a field this contract does not name.

The kinds each sender writes:

| Sender | Kinds |
|---|---|
| Front server | `error`, `user_failure`, `slice_accepted`, `container`, `printer_event`, `connector`, `run`, `slow`, `summary`, `early_warning`, `repeat` |
| Slice service | `error`, `user_failure`, `routine`, `container`, `run`, `early_warning`, `repeat` |
| Deploy command | `error`, `run` |

A slice job's id is `job` in every event and line of both services that concerns it, as
`POST /slices` answers it; a reader joins the front server's accepted line to the slice
service's lines by it.

## Long work

Every run line is a `run` line: `event` `start`, `progress` or `finish`; `run` the job id or
the run id (12 lowercase hexadecimal digits for a sweep or a deploy); `work` one of
`slice_job`, `delivery_job`, `sweep` and `deploy`; `outcome` on `progress` (`running`) and on
`finish` (`ok`, `failed`, `stopped`, `lost`). A slice job's run lines carry `job`, equal to
`run`.

The work's figures:

| Work | Figures |
|---|---|
| `slice_job` | Start: `part_count`, `instance_count`, `parts_bytes`, `plate_bytes`, `printer_profile`, `nozzle_flow`, `filament`, `process`, `override_count`, `supports`, `ahead`, `time_limit_s`, `memory_ceiling_mb`, `expected_s`, `estimated_peak_mb`. Progress: `stage`, `fraction`, `stage_s`, `elapsed_s`, `memory_kb`, `peak_rss_kb`, `memory_share`. Finish: `cancel_reason`, `error_code`, `error_kind`, `error_detail`, `failed_stage`, `orca_reason`, `orca_sentence`, `exit_code`, `signal`, `waited_s`, `orca_wall_s`, `orca_cpu_s`, `stage_s`, `peak_rss_kb`, `memory_ceiling_mb`, `memory_share`, `time_share`, `memory_note`, `stop_note`, `sliced_bytes`, `file_discarded` |
| `delivery_job` | Start: `delivery`, `printer`, `printer_name`, `connector`, `connector_name`, `bytes`. Progress: `stage_class`, `bytes`, `share`, `layer`, `percent`, `restored`. Finish, as the relay's `delivery_ended` has them: `ended`, `stopped_by`, `error_code`, `detail` (of a failed one, what the printer answered), `printer_codes`, `to_printer_s` (from the send to the print's start), `printed_s`, `size_bytes` |
| `sweep` | Finish: the `sweep` line's counts `checked`, `files_expired`, `records_deleted`, `files_deleted`, `failed`, and since the last sweep `unsigned_errors` (counts by code), `slow_lines_held`, `route_faults`, `values_replaced`; each of these four is left out when it is zero, so a quiet sweep's line is as before |
| `deploy` | Start: `services`, `commits`. Progress: `step`. Finish: `steps` (each step's outcome and time), `check`, `walk`, `month_errors` (the month's Sentry errors) |

## Early warnings

`warning` is one of: `slice-near-limit`, `slice-queue-full`, `memory-high`, `store-retrying`,
`run-slow`, `printer-messages-high`, `requests-slow`, `report-unread-not-yet-seen` and
`connector-warning`.

## Request types

`type` on `slow` and `summary` lines is one of nine, which are also the names
`PENGUIN_SENTRY_SLOW_S` takes (`type=seconds,...`):

| Type | Requests | Threshold by default, seconds |
|---|---|---|
| `page` | The page's ordinary requests | 1.0 |
| `entry` | The sign-in trip and the page's first load | 2.0 |
| `transfer` | A part's upload, a sliced file served | 10.0 |
| `stream_first` | A progress stream, to its first report | 2.0 |
| `connector` | The printer connector's requests but the held sync | 1.0 |
| `connector_fetch` | The printer connector's fetch of a sliced file | 30.0 |
| `call` | Calls to the slice service and R2 records | 2.0 |
| `store` | Storing a sliced file or a log file | 10.0 |
| `onshape` | Each call to Onshape | 5.0 |

## The failure check's work

`work` in the joints report's `failing`
([the wizard and the front server](wizard-front-server.md#get-healthjoints)) and on the
failure check's lines is one of `sweep`, `log_file` (the minute's log file), `slice_log`
(gathering the slice service's lines) and `relay` (the relay's rounds).

## Settings

| Setting | Read by | Values |
|---|---|---|
| `PENGUIN_SENTRY_DSN` | Front server, slice service | Empty or absent: nothing is sent. With `PENGUIN_SENTRY_REQUIRED` `1`, only `https://<32 hex>@<host>/<digits>` with a host that is not loopback. Otherwise also `http://<32 hex>@<loopback host>:<port>/<digits>`, for a test's loopback receiver. Any other value, with the requirement off, sends nothing |
| `PENGUIN_SENTRY_REQUIRED` | Front server, slice service | `1`: a DSN absent or not of the hosted form refuses the start, naming `PENGUIN_SENTRY_DSN`. `0`, empty or absent: not required. Any other value refuses the start, naming itself |
| `PENGUIN_SENTRY_LOG_FLUSH_S` | Front server, slice service | Seconds, more than 0 and at most 60; 5.0 by default |
| `PENGUIN_SENTRY_SLOW_S` | Front server | `type=seconds,...` over the request types above; a type left out keeps its default |
| `PENGUIN_SENTRY_SUMMARY_S` | Front server | Seconds, more than 0 and at most 3,600; 300 by default |
| `PENGUIN_SLICE_SENTRY_PROGRESS_S` | Slice service | A whole number from 1 to 3,600; 5 by default |

The deploy command writes `PENGUIN_SENTRY_DSN` and `PENGUIN_SENTRY_REQUIRED` to each service
marked `sentry_dsn = true` in `deploy/settings.toml`; the DSN is never in the repository.
