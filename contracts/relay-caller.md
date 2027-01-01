# The relay and its caller

How the front server runs the relay of [printer delivery](../delivery/README.md): the calls
the relay offers, what the front server must supply, the records the relay keeps in the
state bucket, and what each side does at a start, a restart and a stop. Built in phase 5;
nothing here exists in phase 2. This file describes the code as built.

The **relay** is the half of printer delivery that runs on the server, inside the process of
its **caller**; in PenguinSlicer the caller is the **front server**
([its guide](../front/README.md#running-the-relay-from-phase-5)). The **connector** is the other
half, on the connector's computer, any computer that reaches the printer over the network,
and only ever calls out to the relay.
Because the relay runs in the front server's process, this seam is a set of Python calls and
objects, not HTTP. The relay is the Python package `penguin_delivery_relay` in
`delivery/relay/`; the front server depends on it as a path dependency of its own project and
imports only the names this file lists. Everything else in the package is printer delivery's
alone.

The page's requests and the front server's answers are fixed by
[the contract between the wizard and the front server](wizard-front-server.md#the-printer-from-phase-5).
The relay hands the front server the bodies of those answers, complete, so the front server
passes them on as they are: each call below names the answer it makes, and the example files
of [examples/wizard-front/](examples/wizard-front/README.md) are those bodies. The connector's
own requests to the relay are fixed by [the connector and the relay](connector-relay.md); this
file says only what the front server must know to route them
([The connector's requests](#the-connectors-requests)).

## Contents

- [Terms](#terms)
- [Making the relay](#making-the-relay)
- [What the front server supplies](#what-the-front-server-supplies)
- [The calls for a page's requests](#the-calls-for-a-pages-requests)
- [Following a delivery job](#following-a-delivery-job)
- [What the front server asks of the relay for itself](#what-the-front-server-asks-of-the-relay-for-itself)
- [The connector's requests](#the-connectors-requests)
- [Threads](#threads)
- [The relay's records](#the-relays-records)
- [The log](#the-log)
- [Start, restart and stop](#start-restart-and-stop)
- [Tests on each side](#tests-on-each-side)
- [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)
- [The last print's ending](#the-last-prints-ending)
- [Several printers and other Bambu Lab models](#several-printers-and-other-bambu-lab-models)
- [Camera pictures](#camera-pictures)
- [Choosing a printer](#choosing-a-printer)

## Terms

| Term | Meaning |
|---|---|
| **asker** | The signed-in user a page's request is made for, and the current group it acts for, already checked against the cookie by the front server |
| **answer** | What a call hands back for a page: the status, the JSON body and any headers the front server puts on the answer to the page |
| **store** | The object store the front server hands the relay for its records: the state bucket hosted, a folder on one machine |
| **record** | One JSON document the relay keeps in the store: a printer connector record, a printer record or a delivery job's record ([several printers](#the-records)); a paired-printer record of before is read only by the upgrade |
| **listener** | A function the front server gives the relay to be told each new progress report of one delivery job |

The other terms (delivery job, send, sync, held wait, paired-printer record, connector id,
pairing code) are the plan's and the architecture's
([the plan](../docs/plans/penguin-slicer-plan.md#terms),
[the architecture](../docs/architecture.md#terms)).

## Making the relay

```python
from penguin_delivery_relay import (
    Relay, RelaySettings, SecretKeys, Asker, SlicedFile, PlateNeeds, Answer, Subscription,
    SliceUse,
    UnknownDelivery, StoreUnavailable, NotFound, ConditionFailed, SlicedFileGone,
    pack_connector, ConnectorFiles, ConnectorUnusable,
    FILAMENT_PROFILE_NAMES, PRUSA_MODELS,
)

relay = Relay(
    store=store,                  # What the front server supplies, below
    sliced_files=sliced_files,
    clock=clock,
    log=log,
    secret_keys=SecretKeys(current=b"...", previous=None),
    settings=RelaySettings(),     # every figure of printer delivery's, with its default
)
relay.start()                     # at the front server's start, before it serves
...
relay.stand_down()                # when the front server finds a newer one on its buckets
relay.take_up()                   # when the front server takes its background work up again
relay.stop()                      # when the front server is asked to stop
```

- `Relay(...)` reads nothing from the store and starts no thread. It may be made once in a
  process. It raises `ValueError` for a secret key shorter than 32 bytes.
- `RelaySettings` is a frozen dataclass of the relay's figures (the limits on the rate of
  requests, the held wait's 55 seconds, the version of the connector printer delivery names as
  current, and the rest). The relay takes the connector's requests over plain HTTP as well
  as HTTPS, always. The front server passes `RelaySettings()` with its defaults, except
  `printer_messages` (`True` by default): whether the relay tells a connector to send
  printer messages and takes those it sends, which the front server sets from its setting
  `PENGUIN_PRINTER_MESSAGES` (`on` or `off`, unset meaning `on`). Two intervals are set only
  when the front server's settings give them, for a joined run on one machine that waits on
  no real time: `held_wait_s` (`PENGUIN_RELAY_HELD_WAIT_S`) and `stale_after_s`, the
  connector's silence before a running print's report is stale, 40 seconds by default
  (`PENGUIN_RELAY_STALE_AFTER_S`). A third, `end_settle_s` (15 seconds by default), how long
  a print the printer's report shows ended other than finished, with no sign yet of a stop,
  is held before the relay decides how it ended, the front server does not set: a joined test
  waits on it only if it ends a print that way. The relay's counts of requests a minute (the fields whose
  names end in `_per_minute`) are set likewise only when its setting
  `PENGUIN_RELAY_RATE_LIMITS` names them, since such a run makes more requests a minute than
  production does; a name the relay's settings do not hold stops the front server's start. It
  sets no other field.
- `SecretKeys(current: bytes, previous: bytes | None)` are the relay's secret keys, the
  current one that signs every new token and the previous one that is still accepted for a
  week after a replacement ([the architecture](../docs/architecture.md#security)). The front
  server reads them from its secrets (`PENGUIN_RELAY_SECRET_KEY`, and
  `PENGUIN_RELAY_SECRET_KEY_PREVIOUS` when set, each 64 hexadecimal digits, decoded to 32
  bytes) and never writes them anywhere. With the development identity on and no key given,
  the front server makes a current key at start, as it does its cookie key; a restart then
  makes every connector's token fail, which on one machine is accepted.
- `pack_connector(folder: Path) -> ConnectorFiles` packs the connector's code from its folder
  (`delivery/connector/`) for the front server to hand out
  ([the connector's code, as served](connector-relay.md#the-connectors-code-as-served)):
  `ConnectorFiles(script_template: str, wheel_name: str, wheel: bytes, code_of: str,
  build_time: str | None)`, the text of `connector.py` before the front server writes its
  address in, the wheel's file name, the wheel's bytes, the code id (the twelve hexadecimal
  digits the wheel's `CODE_OF` holds) and the build time (`2026-12-05T22:03:11Z`, the wheel's
  `BUILD_TIME`, or `None` when not known), which the front server's `start` line names. Two
  packings of one folder at one commit give the same bytes. It raises `ConnectorUnusable`, whose message
  names what is wrong, when the folder cannot be packed; the front server then does not
  start, as with a page folder it cannot use. The front server packs once, at its start,
  and only when it runs the relay.
- `FILAMENT_PROFILE_NAMES` is the relay's copy of
  [the table of filament profile names](sliced-file.md#filament-profile-names), a `dict` from
  a filament profile id (`GFG99`) to its short name (`Generic PETG`). The front server's log
  reader names a plate's filament profile by it in the report of sends
  ([The line of a send](#the-line-of-a-send)); nothing in the front server's serving uses it.
- `PRUSA_MODELS`: the models of Prusa a person can choose, as a printer record names them. The front server
  refuses an addition of another.

## What the front server supplies

Four objects, each used from any of the relay's threads and from the front server's request
threads at once, so each is safe to use from several threads.

### The store

An object with these four methods. The relay names every record it writes with a name
beginning `printer/`, which nothing else in the state bucket uses; a name is at most 1,024
bytes of letters, digits, `-`, `_`, `.` and `/`.

| Method | Does | Raises |
|---|---|---|
| `get(name) -> (bytes, marker)` | The whole of a record and its marker, a string that changes whenever its contents change | `NotFound`, `StoreUnavailable` |
| `put(name, data: bytes, *, if_marker: str \| None = None, if_absent: bool = False) -> marker` | Writes a record whole, so that a reader sees the old one or the new, never half; with `if_marker`, only if the record's marker is still that one; with `if_absent`, only if there is none; gives the new marker | `ConditionFailed` (nothing written), `StoreUnavailable` |
| `delete(name) -> None` | Removes a record; one already gone is not an error | `StoreUnavailable` |
| `list(prefix) -> list[str]` | The names of every record whose name starts with `prefix`, sorted | `StoreUnavailable` |

`NotFound`, `ConditionFailed` and `StoreUnavailable` are the relay's own exceptions, which the
front server's store raises: it wraps its state bucket ([the bucket interface](../front/README-details.md#the-bucket-interface))
and turns the bucket's `NotFound`, `ConditionFailed` and `BucketUnavailable` into these.
Printer delivery provides `penguin_delivery_relay.FolderStore(root)`, a folder that meets the
same rules, for its own tests and its stand-in caller, and a set of tests any store must pass
(`penguin_delivery_relay.testing.store_tests`), which the front server runs against its store.

### The sliced files

An object with two methods. The relay reads a sliced file only through it and keeps no copy.

| Method | Does | Raises |
|---|---|---|
| `open(user_key, slice) -> reader` | Opens the sliced file of that user's slice job: `reader.size_bytes` (int), `reader.chunks()` (its bytes in pieces of at most 1 MB, never held whole), `reader.close()`; usable as a context manager | `SlicedFileGone` (only when the sliced file's record is missing or already `expired`, or the file itself is gone from the state bucket; never from the two-hour rule), `StoreUnavailable` |
| `expiry(user_key, slice, *, print_live: bool, last_print_ended_at: float \| None) -> dict \| None` | The value of the `sliced_file_kept` field of a delivery job's final report: `{"slice", "expires_at", "expires_in_s"}`, reckoned at this moment by the front server's rule for how long a sliced file is kept, given whether a delivery job that uses it has not ended and when the last one that used it ended (seconds since the epoch); `None` when the sliced file is no longer kept | `StoreUnavailable` |

Neither method calls the relay.

`open` never reckons the two-hour rule. The relay calls it only for the fetch of a delivery
job that has not ended, and a sliced file that such a delivery job uses is never due by the
rule, however long ago its slice ended: a plate sliced 1 h 55 min before its send and
fetched at 2 h 05 min, after the connector waited for the printer, is opened. `open` refuses
only a sliced file already removed: its record missing or `expired`, or its file gone (the
backstop at R2, or a removal the front server made before the send). A sliced file the
sweep would find due is removed only by the sweep and by a refused request, each of which
asks `slice_use` first.

### The clock

The front server's own clock, the one the whole front server reads time through: `now()`,
seconds since the epoch; `sleep(seconds, stop) -> bool`, which waits until the time has passed
or the `threading.Event` `stop` is set, and gives whether it is set; and `wake()`, which the
relay calls after it sets an event that a sleeper waits on, so that a fake clock's sleepers
see it. The relay reads time and waits through it alone, so a test moves a fake clock and
every deadline, limit and held wait of the relay moves with it. A clock may also
give `steady()`, seconds from any fixed moment that are never set back: with it the relay sees when `now()` was set back, and moves the moments it holds for camera pictures back
as well. The front server's does; a clock without it is taken as never set back.

### The log

A function `log(component: str, event: str, fields: dict) -> None`. The relay calls it for
each of its own lines, `component` `"relay"`, and for each connector telemetry report it accepts,
`component` `"connector"` ([The log](#the-log)). The front server adds `time` (UTC, RFC 3339, to
the millisecond, from its clock), `component` and `event` first, writes the line to its
standard output and keeps it for the minute's file in the log bucket, as for its own lines, whole
or reduced by the Onshape group the line names
([The record of a group](../front/README-details.md#the-record-of-a-group)): in the reduced record a
`printer_message` is not kept, and a line `printer_state` is written when what the printer does
changed. Of a Prusa it holds `prusalink_status` (the HTTP status PrusaLink answered), `prusalink_state` (its
word for the printer's state, or `null`), `prusalink_job` (whether there is a job) and `percent`. Three more lines are made of a Prusa's messages there
([Prusa printers](#prusa-printers)). The relay does the same for every Onshape group. The function
never raises, never blocks for long and never calls the relay.

## The calls for a page's requests

Each takes the asker first:

```python
Asker(user_key: str, user_name: str, group: str)
```

the signed-in user's user key and display name from the cookie, and the current group's id,
which the front server has checked against the cookie. The relay trusts all three and checks
none of them again.

Each returns an `Answer(status: int, body: dict, headers: dict[str, str])`. The front server
answers the page with that status, that body as JSON and those headers (only `Retry-After`,
on a `429`), adding what it adds to every answer (`X-PenguinSlicer-Version`,
`Cache-Control: no-store`) and its error line when the body is an error report. A call never
answers a status or a body other than those the page's contract lists for its request.

| Call | For the page's request | Its answers |
|---|---|---|
| `printer(asker, plate: PlateNeeds \| None = None)` | `GET /api/printer`; with `slice`, `plate` is what that sliced plate needs | `200` `{"printer": …}`, its `for_plate` the relay's verdict on sending that plate to the printer when `plate` is given and `null` otherwise ([the page's contract](wizard-front-server.md#the-printer-from-phase-5)); `429` `delivery.rate_limited` (counted with `mine`) |
| `pair(asker, code: str)` | `POST /api/printer/pairing`, of a relay of before | Retired on Thu 2026-12-17 with its route, which the front server answers `404` `front.no_such_request`; the relay has no such call. A relay of before answered `201` `{"printer": …}`; `404` `delivery.pairing_code_unknown`; `409` `delivery.already_paired`; `429` `delivery.rate_limited` |
| `unpair(asker)` | `DELETE /api/printer/pairing`, of a relay of before | Retired as `pair`. A relay of before answered `200` `{"printer": …}`; `409` `delivery.unpair_while_printing`; `429` |
| `send(asker, sliced_file: SlicedFile, print_from: dict \| None = None)` | `POST /api/printer/deliveries`, after the front server's own checks; `print_from` is the filament source's place, `{"kind": "external"}` or `{"kind": "ams", "unit": <int>, "slot": <int>}`, as the page sent it, and `None`, the page naming none, is the external spool; the relay's `send` also takes `printer` ([several printers](#the-calls-for-a-pages-requests-1)) | `202` `{"delivery": …}` (a repeat is found first, before the limit of sends and the refusals, and is counted with `printer` and `mine`); `429`; `409` with the refusals of the send, in the contract's order |
| `delivery(asker, delivery_id: str)` | `GET /api/printer/deliveries/<delivery>` | `200` `{"progress": …}`; `429` |
| `cancel(asker, delivery_id: str)` | `POST /api/printer/deliveries/<delivery>/cancel` | `200` or `202` `{"progress": …}`; `409` with its refusals; `429` |
| `stop_following(asker, delivery_id: str)` | `POST /api/printer/deliveries/<delivery>/stop-following` | `200` `{"progress": …}`; `409` with its refusals; `429` |
| `mine(asker)` | `GET /api/printer/mine` | `200` `{"live": …, "last_print": …}`; `429` (counted with `printer`) |
| `subscribe(asker, delivery_id: str, listener)` | `GET /api/printer/deliveries/<delivery>/events` | A `Subscription` ([Following a delivery job](#following-a-delivery-job)) |
| `stop_print(asker, print_id: str)` | `POST /api/printer/print-stop` | `202` `{"printer": …}`; `409`, in this order, `delivery.already_finished`, `delivery.nothing_printing`, `delivery.not_started` (with `action` `cancel`), `delivery.print_stop_unavailable`; `429` `delivery.rate_limited` |
| `answer_warning(asker, print_id: str, warning: str, answer: str)` | `POST /api/printer/warning-answer` | `202` `{"printer": …}`; `409` `delivery.warning_gone`; `429` `delivery.rate_limited` |
| `connection_change(asker, printer: str, values: dict, change=None, entered_age_s=0)` | `POST /api/printer/connection-change` | `202` `{"printer": …}`; `404` `delivery.printer_unknown`; `409` `delivery.connection_change_unavailable`; `422` `delivery.access_code_invalid`, `delivery.address_invalid`; `429` `delivery.rate_limited` ([the call for a connection change](#the-call-for-a-connection-change)) |

**`stop_print`** takes `print_id`, the printer object's `current.print`: a delivery job's id,
or the id of the connector's watch of a print not sent from PenguinSlicer. `409`
`delivery.not_started` when `print_id` names a delivery job of the group whose start the
relay has not yet allowed. A `print_id` that is a watch id (`w` and sixteen hexadecimal
digits) other than the watch the relay holds for the asker's printer is answered `409`
`delivery.nothing_printing`, never `UnknownDelivery`. Its `429` is counted in the user's
limit of changes a minute. The print stop is written to the printer record before the call
answers; a store that fails raises
`StoreUnavailable` and changes nothing.

What each answer holds, field by field, and which refusal comes first, are the page's
contract's ([The printer, from phase 5](wizard-front-server.md#the-printer-from-phase-5)).
The relay applies every limit on the rate of these requests that the contract lists, counted
for `asker.user_key`; the front server applies none of its own to them, except its four
progress streams for each user.

**What a call raises.** Two exceptions, and nothing else in honest use:

- `UnknownDelivery`, from `delivery`, `cancel`, `stop_following`, `subscribe` and
  `stop_print`, only when the delivery job is not known or belongs to another group than
  `asker.group`, the two alike. A delivery job of another user of the same group is answered
  as the asker's own: every user of a group may follow, cancel, stop following and stop any of
  its delivery jobs.
  `mine` stays the asker's own. The front server answers `404` `front.delivery_unknown`.
- `StoreUnavailable`, from any call, when a read or a write of the store failed, or a record
  the call needed is of a format the relay does not read ([The relay's records](#the-relays-records)).
  The front server answers `503` `front.state_bucket_unreachable`, which the page retries
  quietly
  ([printer-state-bucket-unreachable.json](examples/wizard-front/printer-state-bucket-unreachable.json)). A call that raises it has changed nothing: in particular a send that raises it
  created no delivery job.

Any other exception is a fault of the relay, which the front server answers `500`
`front.unexpected` with its trace in the log.

**`pair`** takes the code as the page typed it; the relay normalises it. **`send`** takes:

```python
SlicedFile(slice: str, user_key: str, file: str, size_bytes: int, sha256: str, description: str,
           needs: PlateNeeds | None)
PlateNeeds(material: str | None, nozzle_diameter_mm: float | None, nozzle_flow: str | None,
           filament_id: str | None = None, filament_profile: str | None = None,
           printer_model: str | None = None, build_plate: str | None = None)
```

the slice job's id; the user key under which the front server keeps the sliced file (the
asker's, since the front server has checked it is theirs); the sliced file's name; its size
in bytes, at most 52,428,800; the SHA-256 of its bytes, 64 lowercase hexadecimal digits,
which the connector checks its fetch against; and the one-line description of the plate, at
most 200 characters, which the front server wrote at the submission
([the rule](wizard-front-server.md#the-one-line-description-of-a-plate)); and what the plate
needs of the printer, the seven fields of the sliced file's summary
([the sliced file](sliced-file.md#summary)),
`nozzle_flow` being `"standard"`, `"high_flow"` or `None`, `filament_id`, `filament_profile`
and `printer_model` (the printer type sliced for, which the relay compares with the printer's
model for `delivery.plate_for_another_model`) `None` for a sliced file stored before they were
written, `build_plate` [the build plate's word](plate-configuration.md#the-build-plate) or `None`, which
means Textured PEI, or `None` for a sliced file whose summary carries none of the seven. The front server
passes a field of the wrong type (a material or a filament id that is not a text of at most 16
characters, a diameter that is not a positive number, a flow that is neither word, a filament
profile, a printer type or a build plate that is not a text of at most 64 characters) as `None`, with a line
`plate_needs_unreadable`. For
`printer` with `slice`, a sliced file whose summary carries none of the seven is passed as a
`PlateNeeds` of `None`s, so that the verdict is given; a `slice` not found, not the
asker's, of another group, not finished or past its keeping is passed as no `plate` at all.
`print_from` reaches `send` only in one of its two forms: the front server answers any
other, `null` included, `400` `front.bad_request` before it calls the relay. The front server
has already found the sliced file the asker's and not expired, and has stored it afresh
unless its `slice_use` was `live` (a repeat, which writes nothing), before it calls `send`.
Two races sit in the moment between that check and `send`, and both are accepted, since the
moment is one request long:

- The live delivery job may end. The relay then accepts the send as new, and the sliced
  file's three-day backstop at Cloudflare R2 counts from the earlier send, since this one
  stored nothing.
- The sweep may remove a sliced file that the check found not live and just under its two
  hours. Removed before the fresh store, the store finds it gone and the front server answers
  the send `410` `front.sliced_file_expired`, calling no `send`. Removed after the fresh store
  and before `send` records the delivery job, the relay accepts the send, the connector's fetch
  meets `SlicedFileGone`, and the delivery job fails unstarted with
  `delivery.download_failed`; the user slices the plate again, as after a `410`.

Every final report the relay hands back, by any call or to any
listener, already carries `sliced_file_kept`, from `sliced_files.expiry`, which the relay
calls with `print_live` and `last_print_ended_at` it reckons from its own records; the front
server adds nothing to it.

Two fields the relay makes from what the connector reports, which the front server passes as it
is given them, are defined field by field by the page's contract:

- **`current.sent_percent`** of the printer object (`printer` and `printers`), an integer
  or `null`: while the group's delivery job uploads, the share of the sliced file's bytes the
  connector has uploaded to the printer, rounded down, reckoned from the `bytes_sent` and
  `bytes_total` the connector's sync names for its stage `uploading`; `null` otherwise, and
  always on a print started at the printer
  ([the printer object](wizard-front-server.md#the-printer-object),
  [printer-sending.json](examples/wizard-front/printer-sending.json)). The connector reports the
  bytes of the upload at least once a second while it uploads.
- **`printer_fault`** of `current` and of a delivery job's progress report, an object or
  `null`: the fault the printer waits on, or that the print ended with, read from the
  printer's report through the relay's tables, its `message` the printer's own sentence from
  the relay's table for the printer's model ([a fault](wizard-front-server.md#a-fault)). On a
  final report it is kept in the delivery job's record with the rest of `final_report`
  ([printer-delivery-failed.json](examples/wizard-front/printer-delivery-failed.json)).

The front server finds the sliced file among those the asker submitted under `asker.group`
and refuses one of another group with `404` `front.slice_unknown` before it calls `send`, so a
delivery job is always filed under the group its sliced file was submitted under, and
`slice_use(<the sliced file record's group>, slice)` sees every delivery job that uses it.

## Following a delivery job

```python
subscription = relay.subscribe(asker, delivery_id, listener)
subscription.first     # the delivery job's current progress report
subscription.close()   # the page has gone, or the stream is closed by the front server
```

- `first` is the report the stream sends after its `version` event.
- `listener(report)` is called once for each new report of the delivery job after `first`,
  in rising `sequence`; a report made and replaced before the relay could call the listener
  may be skipped. A report whose only change is a larger `stale_age_s` is not a new report.
- After a final report (`done`, `failed`, `cancelled`, carrying `sliced_file_kept`) the listener
  is not called again and the subscription is closed.
- `listener(None)` is called once when the relay stops ([Start, restart and stop](#start-restart-and-stop)),
  or when the delivery job's record has gone; the front server then closes the stream
  without a final report, and the page reopens it.
- The listener is called on whichever thread made the change (a connector's sync, a page's
  cancel, the relay's own thread), after the relay has released its own locks. It must not
  block and must not call the relay: the front server's listener puts the report on the
  stream's queue and wakes the stream's thread, as its slice streams do.
- `subscribe` raises `UnknownDelivery` and `StoreUnavailable` as the calls do, and counts
  toward no limit of the relay's. A subscription whose first report is already final is
  closed at once; `listener` is never called for it.
- `close()` may be called more than once, from any thread.

## What the front server asks of the relay for itself

| Call | Gives | For |
|---|---|---|
| `slice_use(group, slice) -> SliceUse(live: bool, last_ended_at: float \| None)` | Whether a delivery job of that group that uses the slice job has not ended, and when the latest one that used it ended (seconds since the epoch), `None` when none has; raises `StoreUnavailable` | The front server's rule for how long a sliced file is kept: never while `live`, else two hours after the later of the slice's end and `last_ended_at` ([Two hours, the sweep and the backstop](../front/README-details.md#two-hours-the-sweep-and-the-backstop)) |
| `previous_key_connectors() -> list[dict]` | Each paired connector whose record's `token_key` is the previous secret key's, that is each connector not yet known to use a token under the current key (one handed a new token that has not used it yet is still listed): `{"group", "connector", "name"}` from the printer connector records ([`previous_key_connectors()`](#previous_key_connectors)); an empty list when no previous key is set; raises `StoreUnavailable` | The front server's command that lists the connectors still to be given a new token ([Running the relay](../front/README-details.md#running-the-relay-from-phase-5)) |
| `started_at` | The front server's start, as the relay noted it at `start()` | Nothing of the front server's own; it is the moment `silent_at_least` counts from |

`slice_use` reads only the delivery jobs' records of that group, so the sweep calls it for
each sliced file of a group without reading the whole store.

## The connector's requests

The connector reaches the relay at the front server's address (hosted, the hosted address), under paths that begin
`/printer/`. The relay serves them itself, as a WSGI application, `relay.connector_app`:

- **Routing.** The front server hands every request whose path begins `/printer/` to
  `relay.connector_app`, its method, path, query, headers and body unchanged, and sends back its
  answer unchanged but for the two headers it adds to every answer (`X-PenguinSlicer-Version`,
  `Cache-Control: no-store`) and one it adds to these answers alone, `X-PenguinSlicer-Connector`
  ([the program served](connector-relay.md#the-update-of-a-connector-that-runs)). No other path reaches it. Which routes exist under `/printer/`,
  their bodies and their answers are [the connector and the relay](connector-relay.md#the-routes);
  the front server needs to know none of them.
- **No sign-in.** These requests carry no cookie. The front server applies to them none of its
  rules for a page's requests: no sign-in, no current group, no wizard's mark, no origin
  check, no limit of its own but one: the web server's bound on any request's body, which
  refuses a body of 7,864,321 bytes or more (one more than the limit on a part) before it is
  read (`400` `front.bad_request`), so
  such a request never reaches the relay. The relay checks the connector's token, applies the
  connector's limits and refuses a body over its own sizes itself: on the telemetry route
  1,048,576 bytes from a connector whose token verifies and 32,768 from any other, and
  65,536 on every other route
  ([the connector and the relay](connector-relay.md#post-printerconnectortelemetry)), each
  under the front server's bound.
- **Who sent it.** The front server sets, in the request's WSGI environment, `REMOTE_ADDR` to
  the client's address as the front server reckons it (hosted, the address Railway's edge
  reports, never a header of Cloudflare's, which a caller going around Cloudflare can
  invent; on one machine, the socket's) and `wsgi.url_scheme` to `https` when the request
  reached the hosted address over HTTPS, else `http`. The relay trusts both and applies no
  proxy rule of its own; no answer of the relay depends on the scheme.
- **Its threads.** A connector's idle sync is held for up to 55 seconds on the request's thread
  (the held wait), so each idle connector holds one of the front server's request threads
  ([Threads](#threads)).
- **A failure inside.** The relay answers every request under `/printer/` itself, with JSON;
  an exception that escapes its code is its own `500` answer, never the front server's error
  page.

## Threads

- Every call, `connector_app` and `subscribe` may be used from any number of the front server's
  threads at once. The relay guards its own state with its own locks; it never holds one of
  them while it calls the log or a listener.
- The relay may call the store and the sliced files from inside any call, on the caller's
  thread, and holds none of its locks while it waits for them.
- `start()` starts one thread of the relay's own, which every five seconds on the clock
  applies the relay's deadlines (a delivery job not collected or not started in time, a print
  gone stale, a connector gone offline, whose time it writes to the printer connector record,
  an addition not finished in time, a history entry still to be written), and
  sweeps records past their day. `tick()` does one round of that work at once, for tests that
  start no thread.
- The relay's records are written by one front server process, but for the overlap at a
  deploy, when the new front server's relay starts while the old one still answers, for up
  to the draining time. Then:
  - every write is conditional (`if_marker`, `if_absent`), so the start gate's yes is given by
    only one of two;
  - for `RelaySettings.overlap_s` (120 s) after `start()` or `take_up()`, and all the while
    it is stood down, the
    relay reads a group's records again at each need, and takes what the other relay wrote;
    at any time it reads the store before it answers that it does not know a delivery job
    (`UnknownDelivery`) or a connector's pairing; the first round after the overlap reads
    every group it holds once more;
  - `stand_down()`, which the front server calls when it finds a newer front server on its
    buckets (its record of the newest front server,
    [the front server's details](../front/README-details.md#two-front-servers-at-once)),
    returns at once: from then on the relay's rounds write nothing to the store, the newer
    relay's doing that work, and it goes on answering every call and connector's request.
    It is called before or without `stop()`; a second call before a `take_up()` does
    nothing.
  - `take_up()`, which the front server calls each time it takes its background work up:
    at its claim, and again when the newer front server's record went stale (that one
    died after its claim, or never got its traffic). It returns at once. On a relay stood
    down, its rounds write again, the overlap above starts again from that moment, and the
    first round after it reads every group it holds once more, with the line
    `relay_took_up`; on a relay not stood down it does nothing. It is called before or
    without `stop()`.

## The relay's records

Three kinds of record, in the store under `printer/`: the printer connector record and the
printer record ([the records](#the-records)), and a delivery job's record, below. The
paired-printer record of before, below, is read only by the upgrade, which writes the two
records in its place; the fields this file names on it (`print_stop`, `last_ending`,
`printer_lost_at`, `printer_lost_at_least`, `address_entered`) are the printer record's,
unchanged in meaning, and its connector's fields (`paired_by`, `paired_at`, `code_hash`,
`token_collected_at`, `token_key`, `silent_since`, `connector_os`) the printer connector
record's. Each is one JSON object carrying
`format`, an integer counting from 1 ([the contracts' rules](README.md#rules)): the relay reads
every format up to its own and refuses one it does not know, with a `record_unreadable` line
in the log, raising `StoreUnavailable` from the call that needed it, so that a record written
by a newer front server is never misread by an older one. The front server stores these
records and never reads or writes them otherwise. A time is RFC 3339 in UTC, to the second
except where it says the millisecond.

### The paired-printer record

`printer/paired/<group>.json`, one for each group with a printer paired before several
printers, `format` 1. The relay of now writes none: it reads it only to upgrade it into a
printer connector record and a printer record, and removes it at the end of the overlap
(`RelaySettings.overlap_s`) with the line `paired_printer_record_removed`. See
[examples/relay-caller/paired-printer-record.json](examples/relay-caller/paired-printer-record.json).

| Field | Type | Meaning |
|---|---|---|
| `format` | integer | 1 |
| `group` | string | The group's id |
| `connector` | string | The connector id of the group's connector: `d` and sixteen lowercase hexadecimal digits |
| `printer_name` | string | The printer's name as the connector sent it, at most 64 characters |
| `printer_model` | string or null | The printer's model as the connector sent it ("H2S"), at most 64 characters |
| `paired_by` | object | `{"user_key", "name"}` of the user who typed the code |
| `paired_at` | string | When the code was typed |
| `code_hash` | string or null | The SHA-256 of the normalised pairing code, from the typing until the connector collects its token; then `null` |
| `token_collected_at` | string or null | When the connector collected its token; `null` until then. A record whose token is not collected within fifteen minutes of `paired_at` is removed |
| `token_key` | string or null | Which of the two secret keys signed the token the connector is known to use: the first sixteen hexadecimal digits of the SHA-256 of the key; `null` until the token is collected. It is the key of the token collected at pairing, and moves to the current key at the connector's first request with a token under it, not when that token is issued, so that a connector handed a new token and lost it still shows the previous key ([printer delivery's details](../delivery/README-details.md#replacing-the-relays-secret-key)) |
| `silent_since` | string or null | The time of the connector's last sync, written once when the connector goes offline; cleared to `null` at the connector's next sync, a failed clearing tried again at each following sync |
| `print_stop` | object | The group's print stop, below; left out when the group has none. One print stop for a printer at a time ([paired-printer-print-stop.json](examples/relay-caller/paired-printer-print-stop.json)). `format` stays 1 |

**The paired-printer record's `print_stop`.**

| Field | Type | Meaning |
|---|---|---|
| `id` | string | The print stop's id: `s` and sixteen lowercase hexadecimal digits, the id the connector is given in the sync answer's `print_stop` |
| `print` | string | The `print_id` the page named: the delivery job's id, or the watch's id |
| `watch` | string or null | The id of the watch of that print the relay held when the print stop was asked; `null` when the connector reported none yet (a print stop pressed before the printer showed the print) |
| `job` | string or null | The delivery job's id when the print was sent from PenguinSlicer, else `null` |
| `asked_by` | object | `{"user_key", "name"}` of the user who asked |
| `asked_at` | string | When it was asked; the minute after which it lapses counts from here, across a restart |
| `given_at` | string or null | When it was first given to the connector in a sync answer |
| `sent_at` | string or null | When the connector first said it sent the stop to the printer; the thirty seconds after which the printer did not stop count from here |
| `state` | string | `asked`, `given`, `sent`, `lapsed` or `not_stopped` |
| `refused` | object, optional | Only when the printer answered the stop message with a refusal (a `result` other than `SUCCESS`, the state then `not_stopped` at once): `{"result", "reason", "at"}`, the printer's `result` and `reason` as the connector passed them on (each at most 80 characters, `reason` `null` when it gave none) and when the relay read it. A record of before the field holds none, which means no refusal was heard |
| `accepted_at` | string, optional | When the relay first read the printer's `SUCCESS` to the stop message; left out until then. The print's end still decides how it ended |

**The printer record's `warning_answer`**
([printer-record-warning-answer.json](examples/relay-caller/printer-record-warning-answer.json)): the
printer's latest warning answer, left out until its first, one at a time. It is removed when the printer's
report shows that the printer left its pause, but for one that `worked`, which stays while the same
watch goes on. When the connector's watch changes and the pause does not, as after the connector's restart,
it is removed only if it is certain that no message went for that pause; else it stays, and the
pause takes no other answer.

| Field | Type | Meaning |
|---|---|---|
| `id` | string | `a` and sixteen lowercase hexadecimal digits, the id the connector is given |
| `warning` | string | The pause's id, `q` and sixteen lowercase hexadecimal digits, worked out from the watch, the code and the mark, so that every front server gives one pause the same id |
| `watch`, `job` | string; string or null | The connector's watch of the print, and its delivery job when it has one |
| `code`, `print_error`, `mark` | string; number; string | The warning's key (`05008072`), its number in the printer's report, and the report's `err` at that pause |
| `answer` | string | `try_again` or `ignore`, as the user pressed it; [what the connector is given](connector-relay.md#a-warning-answer) can differ |
| `asked_by` | object | `{"user_key", "name"}` |
| `asked_at`, `given_at`, `sent_at` | string; string or null | When it was asked, first given to the connector, and first said to be sent |
| `reply` | object or null | The printer's reply to the connector's message, `{"result", "reason", "err_code", "sequence_id"}`, those given |
| `state` | string | `asked`, `given`, `sent`, `worked` (the printer left that pause after it), `lapsed`, `closed`, `refused` or `no_effect` |
| `held` | string or null | Why the connector held it, its own word; `null` when it did not say so |
| `earlier` | boolean | `true` when an answer before it to the same pause may have gone to the printer |

### A delivery job's record

`printer/deliveries/<group>/<delivery>.json`, one for each delivery job, `format` 1, kept until
a day after the delivery job ended. It is written when the delivery job is sent and again
only when one of the moments it holds is reached, a handful of writes for each delivery job;
the live figures of a print stay in the relay's memory. See
[examples/relay-caller/delivery-record.json](examples/relay-caller/delivery-record.json) (a
print going on, from a relay before the marks of what was seen of the print),
[examples/relay-caller/delivery-record-printing.json](examples/relay-caller/delivery-record-printing.json)
(a print going on, with the marks),
[examples/relay-caller/delivery-record-ended.json](examples/relay-caller/delivery-record-ended.json)
(one that ended) and
[examples/relay-caller/delivery-record-print-from.json](examples/relay-caller/delivery-record-print-from.json)
(one that ended, sent from an AMS slot, its file removed from the printer).

| Field | Type | Meaning |
|---|---|---|
| `format` | integer | 1 |
| `id` | string | The delivery job's id |
| `group` | string | The group's id |
| `connector` | string | The connector it was sent to |
| `slice` | string | The slice job whose sliced file it uses |
| `file`, `size_bytes`, `sha256` | string, integer, string | The sliced file's name, size and SHA-256, as the send gave them |
| `sender` | object | `{"user_key", "name"}` of the user who sent it |
| `description` | string | The one-line description of the plate |
| `sent_at` | string | When the send was accepted |
| `collected_at` | string or null | When the connector collected it; with `sent_at`, what the 3 and the 15 minutes count from across a restart |
| `cancel_asked_at` | string or null | When a cancel was asked |
| `start_allowed_at` | string or null | When the start gate said yes; once set, the gate never says yes again |
| `start_allowed_to` | string or null | The connector process the yes went to, as it named itself to the gate, at most 64 characters |
| `start_sent_at` | string or null | When the connector said the start command went, or the printer showed the print |
| `download` | string | The unguessable part of the address the connector fetches the sliced file from, 32 lowercase hexadecimal digits |
| `sequence` | integer | The `sequence` of the delivery job's last report when the record was written; after a restart the relay's reports go on from one more |
| `ended_at` | string or null | When it ended |
| `ended` | string or null | How it ended: `done`, `failed`, `cancelled`, `stopped_following` or `given_up`, as `last_print.ended` of the page's contract but for a stopped print, which is `cancelled` with `stopped_by` here and `stopped` there; `null` while it has not |
| `final_report` | object or null | Its final progress report, without `sliced_file_kept`, which is added afresh whenever it is handed out; `null` while it has not ended |
| `printer_stages_seen` | list of strings | The stable names of the printer's stages this print has passed, in the order first seen, never a stage of a wait; left out until the first. One of the class printing (`printing`) among them says the print's layers have begun, so that a relay restarted reports `printing` and not `preparing` |
| `figures_first` | object | `{"percent": <number or null>, "layer": <number or null>}`, the first value of each read after the start was allowed, each taken when it is first read (`null` until then); left out until either is read |
| `figures_given` | `true` | Present once the figures are this print's (a stage of the printer's preparation seen while the printer shows this print, or the figures moved from the first ones read: the rule of [this print's figures](wizard-front-server.md#the-printer-object)), and from then on for the rest of the print; left out before |
| `stopped_by` | object | Who stopped the print: `{"kind": "printer"}` for a stop at the printer's screen, `{"kind": "user", "user_key", "name"}` for a print stop from PenguinSlicer; only with `ended` `"cancelled"`, and left out otherwise. A stopped print's record has `ended` `"cancelled"` with `stopped_by`, never a new value of `ended`, so that a relay of the previous deploy can read it ([delivery-record-stopped.json](examples/relay-caller/delivery-record-stopped.json)) |
| `print_from` | object | The filament source the send named, `{"kind": "external"}` or `{"kind": "ams", "unit", "slot"}`; left out when the send named none, which means the external spool ([delivery-record-print-from.json](examples/relay-caller/delivery-record-print-from.json)) |
| `needs` | object | What the plate needs, as the send gave it: `{"material", "nozzle_diameter_mm", "nozzle_flow"}`, each as `PlateNeeds` has it (a number JSON cannot hold is `null`), and `build_plate` for another build plate than Textured PEI; left out when the sliced file carried no needs |
| `printer_file` | string | The name the connector wrote on the printer, as its acknowledgement gave it; left out until then, and for good when the connector does not say it |
| `file_removed_at` | string | When the connector said the file was removed or not found on the printer; left out until then. A delivery job whose record has a `printer_file`, has ended and has no `file_removed_at` has its file named to the connector to remove ([the connector and the relay](connector-relay.md#post-printerconnectorsync)) |

The marks of what has been seen of the print (`printer_stages_seen`, `figures_first`,
`figures_given`), and `print_from`, `needs`, `printer_file` and `file_removed_at`, are left out
when unset, so that a relay of the previous deploy reads the record; `format` stays 1. They are in the record so that a restart of the relay loses none:
a figure already held to be this print's stays so, and no stage seen is lost.

Nothing in any record is enough to start a print or to pose as a connector: the printer
connector record holds a hash of the pairing code only until the connector has its token, and
no record holds a token, a secret key, a whole serial number, an IP address or an access code. A record could be planted by whoever can write the state
bucket, which is why only the front server's credential and the owner can.

## The log

The relay writes no log of its own: it calls `log` for every line. Every line it hands over
carries, besides its own fields, whichever of these it concerns, under these names:
`group`, `user_key`, `delivery` (a delivery job's id), `connector` (a connector id), `slice`. No
line holds a pairing code, a token, a download address, a secret key or the printer's access
code. A line names a printer by its id (`printer`) beside its connector id and Onshape group
where it concerns one printer.

- **`component` `"relay"`:** one line for each page's call and each connector request, with its
  status; one for each refusal, with its code; one for each change of a delivery job's state
  or stage; and the line that ends a delivery job, event `delivery_ended`, with
  `to_printer_s` (from the send to the start command), `printed_s` (from the start command to
  the end), `ended` and, of a failed one, `detail`, what the printer or the connector answered
  (left out when there is none). See
  [examples/relay-caller/log-line-delivery-ended.json](examples/relay-caller/log-line-delivery-ended.json),
  the `fields` the relay hands over and, beside them, the line the front server writes. A
  line of a connector request carries the connector's `code_of` (code id) and `build_time`
  as its `User-Agent` names them, each left out when not known
  ([the connector and the relay](connector-relay.md#every-request)).
- **`component` `"connector"`:** one line for each connector telemetry report the relay accepts,
  event the report's own, with the fields printer delivery's
  [connector telemetry](../delivery/README-details.md#connector-telemetry) lists, the
  connector's `code_of` and `build_time` among them (each `null` when not known). See
  [examples/relay-caller/log-line-telemetry.json](examples/relay-caller/log-line-telemetry.json).
- **A printer message:** `log("connector", "printer_message", fields)`, one line for each
  printer message the relay takes from a paired connector, with `connector`, `group`,
  `boot`, `seq`, `connector_time` (the entry's `at`), `bytes`, `unchanged_left_out` when
  the entry gives a whole number from 1 to 10¹² (how many messages the connector left out as
  unchanged before it, [the filter](connector-relay.md#the-filter-of-the-printers-messages)),
  `message` (an object) or `raw_base64`, and `access_code_found` when the entry sets it
  ([example](examples/relay-caller/log-line-printer-message.json)). A printer message is
  known by its group, connector, `boot` and `seq`. The relay neither cuts nor cleans it.
  Inside `message` the caller's log withholds only a key named `access_code`, at any depth;
  every other key and value is written as the connector sent it, and no key is renamed.
  Two lines of the relay's own say what it did not write: `printer_messages_refused`
  (`connector`, `count`), once a minute at most for each connector, while the setting is
  off; and `telemetry_day_full` with `scope` `"printer_messages"` (`connector`, `count`,
  `day`), once when a UTC day ends in which a connector's printer messages passed the
  day's ceiling.

### What the front server's Sentry sender reads

The front server sends the relay's failures, delivery jobs and warnings to Sentry
([Sentry's kinds and attributes](sentry-events.md)) from the lines above, with no table of the
relay's typed in the front server. So the relay adds, to its lines and its object:

- **`error_kind`** beside every code of the error report's on a line (the relay's lines name
  it `code`): `"user"` for every `delivery.*` code but `delivery.request_too_large`, which is
  `"service"` ([Printer delivery's codes](error-report.md#printer-deliverys)). A line whose
  `code` is not one of the error report's (a connector request's refusal word such as
  `rate_limited`) carries none. The front server's own `error` line for a report the relay
  answered is routed by the same kind, which the front server asks of the relay's table
  (`penguin_delivery_relay.errors.kind_of`) rather than typing one of its own.
- **The exception's fields** on every line written from an exception (`tick_failed`,
  `connector_request_failed`, `send_choice_failed`, `record_write_failed`, `records_unread`,
  `record_unreadable`, `record_remove_failed`, and any later one), beside its `trace` text:
  `exception_class` (the class's name), `exception_message` (its message) and `frames` (the
  traceback's frames, oldest first, each `{"file", "line", "function"}`). The front server
  never parses `trace`.
- **The event `delivery_progress`,** `delivery`, `connector`, `stage_class`, `bytes`,
  `share`, `layer`, `percent` and `restored`: every `delivery_transfer_progress_s` (60) while
  the sliced file is fetched or uploaded, with `bytes` and `share`; every
  `delivery_print_progress_s` (600) while it prints, with `stage_class`, `layer` and
  `percent`; and once after a restart of the relay, `restored` true. A field that does not
  apply is `null`.
- **The event `printer_messages_near_ceiling`,** `connector`, `bytes_today`, `limit` and
  `share`: once a UTC day for a connector whose printer messages pass 80 percent of the day's
  bytes. The relay counts the day's bytes for each printer `added`, the line then naming
  `printer`, and for each connector's own key ([the line `printer_messages_day`](#the-relays-new-lines)).
- **`values_in_hand()`,** a call the front server makes on the relay object: a frozen set of
  the strings the relay holds at that moment that are serial numbers, addresses or access
  codes: an addition's and a connection change's typed serial number, address and access
  code while they pass through the relay's memory or are held, and a printer's three values
  fetched for a page while they wait for their request
  ([`values_in_hand()`](#values_in_hand)). No record of now holds one. The front server's Sentry gate replaces
  each of them in every string it sends. It reads memory only and never raises.
- **`last_tick_at`,** an attribute of the relay object: the moment, in the caller's
  [clock](#the-clock)'s seconds, at which the relay's last tick finished without an
  exception, or `None` before the first. A failed tick leaves it as it was.

### The line of a send

The line of each call of `send`, event `send`, says what the plate needed, what the printer
offered, which filament source the relay preselected and which the send named, so that a
real print and a real choice can be understood from the log alone, without the printer's
messages. A send accepted (`status` 202), repeated (202 with `repeat` true) or refused (409
with its `code`) carries, besides its other fields, these six, each always named, `null`
where the table says:

| Field | Value |
|---|---|
| `needs` | What the plate needs, from the sliced file's summary: `{"material", "filament_id", "nozzle_diameter_mm", "nozzle_flow"}`, each as `PlateNeeds` has it (a number JSON cannot hold, or a `filament_id` that is not a text, is `null`), and `build_plate` for another build plate than Textured PEI; `null` when the sliced file carries no needs |
| `sources` | Each filament source of the printer's last report, in the printer object's order: `{"place", "material", "profile_id", "identified", "loaded", "can_choose"}`, `profile_id` the filament profile id the printer reports for the spool and `can_choose` whether the source can be chosen (the printer object's `choosable`); `null` when the printer has sent no report, or none that lists its sources |
| `nozzle` | The nozzle the printer reports, `{"diameter_mm", "flow"}` as the printer object's `nozzle`; `null` when not reported |
| `preselected` | The place the relay's rule preselects for this plate from those sources at the moment of the send, the rule the printer object's `for_plate.print_from` is made by; `null` when none |
| `print_from` | The place the send named, in one of its two forms; `null` when it named none (the external spool, as the send reads it) |
| `changed` | `true` when `print_from` is not `preselected`, the two compared as written (both `null` is `false`) |

A place is the contract's own, counting from 0 as the printer does: `{"kind": "ams", "unit": 0,
"slot": 1}` is the slot users call slot 2 of the first AMS. The line holds only places,
materials, Orca's filament profile ids, booleans and figures: never a spool's colour or
name, which the printer's messages hold. Working these fields out never changes the
send's answer: a fault there writes them all `null` and one line `send_choice_failed`
(`group`, `user_key`, `slice`, `error` and `trace`, as `tick_failed`). A send refused for
the rate of requests (`429`) reaches no rule and carries none of the six. See
[examples/relay-caller/log-line-send.json](examples/relay-caller/log-line-send.json): a
Generic PETG plate sent to the first slot of an AMS whose second slot is set to Generic
PETG and the others to PolyLite PETG.

The front server's log reader prints these lines as the report of sends
([the front server's details](../front/README-details.md#the-log)), naming the plate's filament
profile by `FILAMENT_PROFILE_NAMES`.

## Start, restart and stop

| Moment | The front server | The relay |
|---|---|---|
| Start | Makes the relay with the four objects, calls `start()` before it serves its first request, and hands it `/printer/` requests from then on | Notes the start time (`started_at`); starts its thread; reads a group's records when a call or a connector's request first needs them (a group's printer connector records, printer records, paired-printer record of before and delivery jobs' records), and its first round after the start reads every group's records, so that a record past its day and a pairing whose token was not collected in time are removed in a group nobody has asked about since the start; a store that fails that round is written in the log and the next round tries again. It keeps what it read in memory, the store remaining the record of truth |
| After a restart | Nothing more than at a start | Has nothing in memory: no codes on offer, no connector's last sync, no printer's status, no live figures. A connector's first sync brings the printer's status back; a live delivery job's reports go on from its record's `sequence` plus one; its 3 and 15 minutes count from `sent_at` and `collected_at`; its day without word starts again; a connector not heard within two minutes of `started_at` whose record has no `silent_since` is offline "for at least" the time since the start |
| A newer front server found on its buckets (a deploy, before the old one is asked to stop) | Calls `stand_down()` once, and goes on handing the relay its requests | Writes `relay_stood_down`; its rounds write nothing to the store from then on; reads the store for what it does not know |
| The newer front server's record stale (it died after its claim) | Calls `take_up()` as it takes its background work up again | Writes `relay_took_up`; its rounds write again, after reading the store at each need for the overlap and every group held once more after it |
| Asked to stop (a deploy) | Calls `stop()` when it is asked to stop, before it stops taking requests, then finishes as its own stop says | Answers every held sync at once with no delivery job, calls each listener with `None`, ends its thread; from then on answers each new sync at once and holds none. It returns once all of that is done, without waiting for the answers to be written |
| A crash | Nothing | Nothing is lost that a restart does not lose: every moment that must outlast a restart was written before it was answered |

## Tests on each side

- **Printer delivery** tests the relay through these calls alone, with `FolderStore` and a fake
  store, fake sliced files, a fake clock and a list as its log: each call's answers equal the
  example files of the page's contract in shape; `UnknownDelivery` for a delivery job of
  another group and one not known, alike, and a delivery job of another user of the group
  answered as the asker's own; `StoreUnavailable` from every
  call on a failing store, with nothing changed; every final report carrying `sliced_file_kept`;
  the listener's order, its `None` at a stop, and its silence after a final report; a record
  of an unknown `format` refused with its line; the records written equal the example files
  in shape; the line of a send, accepted, repeated and refused, holds exactly its keys and
  the shape of [log-line-send.json](examples/relay-caller/log-line-send.json), with
  `preselected` worked out by the status's rule.
- **The front server** tests its side against a stand-in relay that meets this file (made from
  the example files of the page's contract) and then against the real relay: its store passes
  `store_tests`; each `/api/printer` request reaches the right call with the asker the cookie
  and the checked group give, and a request naming a group the cookie does not list never
  reaches the relay; `UnknownDelivery` and `StoreUnavailable` become their two answers; every
  `/printer/` path reaches `connector_app` with no cookie, with `REMOTE_ADDR` and
  `wsgi.url_scheme` set; `stop()` is called when asked to stop, before the last request is
  answered; `stand_down()` is called when a newer front server is found on the same
  buckets, and the front server goes on answering; `take_up()` is called when it takes the
  work up again; its log reader prints the report of sends from a folder of `send` lines.
- **Printer delivery** also tests two relays on one store: what one wrote is known to the
  other before it answers "not known", a relay stood down writes nothing in its rounds, and
  one taken up again writes again after reading what the other wrote.

## A printer that cannot be connected to

Fixed by [the design of Mon 2026-12-07](../docs/specs/2026-12-07-printer-unreachable-design.md)
and [its reference](../docs/specs/2026-12-07-printer-unreachable-reference.md), and built by
the relay and the front server ([the build plan](../docs/plans/2026-12-08-printer-unreachable-plan.md)).
Its examples are in [examples/relay-caller/](examples/relay-caller/README.md). The printer
object these calls hand back gains the fields of
[the page's contract](wizard-front-server.md#a-printer-that-cannot-be-connected-to); the
connector's keys they are made from are
[the connector's](connector-relay.md#a-printer-that-cannot-be-connected-to).

### The call for a connection change

```python
relay.connection_change(asker, printer: str, values: dict, change: str | None = None,
                        entered_age_s: int = 0) -> Answer
```

For `POST /api/printer/connection-change`. `printer` is the printer object's `id`; `values` is
the request's `values` as the front server read it, a dict with `access_code`, `address` or
both, each a `str`; `change` and `entered_age_s` are the request's `id` and `entered_age_s`
when the tab sends its change again, else `None` and 0. The front server has already refused,
`400` `front.bad_request`, a body of any other shape, and never logs `values`.

The relay, in this order:

1. Counts the request in the user's limit of changes (sends that are not repeats, cancels,
   stop-followings, print stops and unpairings: 10 a minute), `429` `delivery.rate_limited`.
2. `404` `delivery.printer_unknown` when `printer` is not the `id` of the group's paired
   printer (no record, or a record of another pairing).
3. `422` `delivery.access_code_invalid` when `values` holds an access code that is not 4 to 32
   characters, each printable ASCII other than the space (`!` to `~`); then `422`
   `delivery.address_invalid` when it holds an address that is neither an IPv4 address in
   dotted form, nor an IPv6 address without a zone (`%`), nor a host name of 1 to 253 characters of letters,
   digits, dots and hyphens. Neither report's `detail` holds the value or its length: it names
   the rule the value broke.
4. `409` `delivery.connection_change_unavailable` when the group's connector has been heard
   since the relay started and its last request did not list `connection_change` and the
   ability of every value given. A connector not heard since the relay started is waited
   for.
5. With `change` given: when the relay holds that change, or holds none for the printer, it
   holds the change under that id (a change applied twice changes nothing); when it holds
   another, it changes nothing. Without `change`: it makes an id, `c` and sixteen lowercase
   hexadecimal digits, and holds the change, replacing any earlier one for that printer.
6. Answers `202` `{"printer": <the printer object>}`, its `connection_change` the change the
   relay holds for the printer now: the asker's, or, after step 5 changed nothing, the other
   one, by which the tab learns that its change was replaced.

It raises `StoreUnavailable` as every call does. Nothing of it is written to the store.

### A connection change in the relay's memory

The relay holds at most one connection change for a printer, in memory only: never in a
record, never in a line, never in an answer to a page. Its life:

| `state` | When |
|---|---|
| `sending` | From the call until a sync body names its `id`. Given in every sync answer meanwhile, a held one answered at once |
| `collected` | A sync body named the `id`. The relay forgets the values at once, keeping the id, the names of the values, who asked and when |
| `done` | Every value has a final result (`pending` is not final). A result for an `id` the relay does not hold is written in a line and dropped |
| `not_collected` | No sync named the `id` within 10 minutes of `asked_at`; the values are forgotten |
| `forgotten` | The connector's first sync of a new `boot` names no `id` while the change was `collected` with a value still `pending` or without a result: the connector restarted before it tried |
| `too_old` | The connector, waited for in step 4, synced without the abilities; the values are forgotten |

`asked_at` is the relay's time less `entered_age_s`, so a change sent again keeps its first
entry's time, and the 10 minutes count from it. A change that has ended (`done`,
`not_collected`, `forgotten`, `too_old`) is kept, without values, for 1 hour after it ended,
then forgotten; a new change for the printer replaces it at once. Unpairing forgets the
printer's change in any state. Two figures are settings: `RelaySettings.connection_change_hold_s`
(600) and `connection_change_kept_s` (3,600), which the front server does not set; the relay's
suite sets them near zero.

The relay reads which run of the connector a sync comes from by the sync body's new key
`boot`, the eight hexadecimal digits its telemetry names
([the connector's section](connector-relay.md#a-printer-that-cannot-be-connected-to));
from a connector of before, which sends no `boot` in its sync, by the `boot` of its latest
telemetry request whose token verified.

### What the relay keeps of an outage, and the paired-printer record

The relay keeps the connector's last `outage`, `followed` and `connection_change` in memory,
with the relay's time of the sync that brought them, and hands them on in the printer object
with every age moved on to the moment of the answer. The paired-printer record of before held
these fields, each left out while unset
([paired-printer-record-outage.json](examples/relay-caller/paired-printer-record-outage.json));
the printer record holds `printer_lost_at`, `printer_lost_at_least` and `address_entered`
unchanged in meaning, `serial_end`, `model` and `name` in place of `printer_serial`,
`printer_model` and `printer_name`, and the printer connector record holds `connector_os`
([the records](#the-records)):

| Field | Type | Meaning |
|---|---|---|
| `printer_serial` | string | The serial number of the connector's snapshot, written at the first sync that names one and again when it changes |
| `printer_model`, `printer_name` | (as built) | Now also written when a sync names a model or a name that differs from the record's, so that the name stays across a restart of the front server |
| `connector_os` | string | The snapshot's `os`, written when it differs from the record's |
| `printer_lost_at` | string | The time of the last connection, written once at the first sync of an outage (`state` `unreachable`), kept through restarts of either half, and removed at the first sync in which the printer is connected again. It is the relay's time less `outage.last_message_age_s` when that is given. From a connector without `outage` it is the relay's time less `report_age_s` only when the relay saw that connector connected to the printer earlier in the same `boot` of the connector; in every other case it is the relay's time, with `printer_lost_at_least`. It moves later only when `outage.last_message_from` is `run` and gives a time more than 60 seconds after the one written; a time from `file` or `pair` is never written before the record's `paired_at` |
| `printer_lost_at_least` | boolean | `true` when `printer_lost_at` is only the time the relay first learned of the outage; left out otherwise |
| `address_entered` | object | `{"by": {"user_key", "name"}, "at"}`: who entered the address the connector uses now from the page, and when, written when an address's result is `applied`; removed when the snapshot's `printer.found_by` is no longer `entered` |

A removal of the printer ends its record, and all of these with it. A time is RFC 3339 in
UTC, to the second.

**The printer's `id`.** `p` and the first sixteen hexadecimal digits of the SHA-256 of the
Onshape group's id and the addition's id joined by a single space, so that every repeat of
one press names one record; the printer record holds it as `printer`. A printer of the
upgrade keeps the id of before: the SHA-256 of the paired-printer record's `group`,
`connector` and `paired_at` joined by single spaces, which the printer connector record names
as `upgraded_printer`. Two relays give the same id from the same record.

### The log

Every line names the `group` and the `connector`, as every relay line does. A value is named
by its name, so `results` holds `{"access_code": "rejected"}`: the caller's log, which
withholds the value of any field named `access_code`, writes a value there that is a result
word (`applied`, `rejected`, `pending`, `address_silent`, `address_other_serial`,
`not_this_printer`, `taken`) or `null` as it is, so that each try's result reaches the log.
No line holds an access code, in any field, under any name
([log-line-connection-change.json](examples/relay-caller/log-line-connection-change.json),
[log-line-printer-case.json](examples/relay-caller/log-line-printer-case.json)).

| Event | When | Fields |
|---|---|---|
| `printer_outage` | The first sync of an outage | `case`, `lost_at`, `lost_at_least`, `last_message_from` |
| `printer_case` | Each change of the case during an outage, `connector_offline` included when the connector goes offline with an outage held | `case`, `previous`, `tries`, `last_reason`, `rejected_age_s` |
| `printer_connected` | The first sync in which the printer is connected after an outage | `lost_at`, `out_s` (seconds from `lost_at`), `found_by`, `followed` (`true` when the connector followed the printer to a new address) |
| `connection_change` | Each change of a connection change's state, and each result | `change_id`, `user_key`, `values` (the names of the values, `["access_code"]`, never a value), `state`, `results` (as the printer object's), `connector_abilities` (whether the connector listed the three) |
| `connection_change_result_dropped` | A result for an `id` the relay does not hold | `change_id`, `results` |

### Tests on each side, for a printer that cannot be connected to

Printer delivery's suite tests the call, the relay's memory of a change in each state, the
record's fields and the time of loss for each kind of connector, on a fake clock, with a list
as its log: no line, no record and no answer holds the access code the test made up. The
front server's suite tests that `POST /api/printer/connection-change` reaches the call with the
asker, the printer and the values, that a body of another shape is `400` `front.bad_request`
without calling the relay, and that no line it writes, and no error report, holds the access
code. The two halves together, the connector's real run loop and the relay on one fake clock,
carry each result of a change to the printer object and hold the access code out of every
line, record and answer (`delivery/tests/test_connection_change_together.py`).

## The last print's ending

Fixed by [the design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md)
and built by the relay and the front server ([the build plan](../docs/plans/2026-12-08-last-print-ending-plan.md)).
No call is added for it. The printer object the calls hand back never has the state `failed`
and carries `last_ending` and `printer_notice`, as
[the page's contract](wizard-front-server.md#the-last-prints-ending-and-the-printers-state)
fixes them. What it adds here is the paired-printer record's `last_ending`, two settings and
two log lines.

**The printer connector does not change.** Everything the relay reads for an ending is already
in the sync: the snapshot's `state`, and in `printer_report` the printer's `gcode_state`,
`print_error`, `fail_reason`, `hms`, `layer_num` and `total_layer_num`
([the connector and the relay](connector-relay.md#post-printerconnectorsync)). One limit
follows, stated rather than fixed: `fail_reason` is not on the keep list, so in a report cut
for size (`printer_report_cut` `true`, over 49,152 bytes; the H2S's is about 14 kB) it is not
known, and the ending is read from `print_error` alone, as today.

### Where the relay takes the last ending from

The latest ending wins, whichever rule gave it.

| Rule (`rule` in the record) | When | What it gives |
|---|---|---|
| `delivery_job` | A delivery job of the group's current pairing ends `done`; `cancelled` with `stopped_by` (shown `stopped`); `failed` after its start was sent (`start_sent_at` set); `stopped_following`; or `given_up`. A `cancelled` without `stopped_by`, and a `failed` before the start was sent, are no print and change nothing | `id` the delivery job's id; the sender, description and delivery from its record; how it ended, `stopped_by`, `printer_fault`, `layer` and `total_layers` as its final report says them |
| `seen_at_printer` | The relay saw a print go (the snapshot's `state` `running` or `paused`) with no delivery job going, then saw it end, read by a delivery job's rules: `finished` is `done`; `error` is `stopped` with a cancelling code and `failed` without, after the same 15 seconds' wait for a cancelling code (`RelaySettings.end_settle_s`). When the print's name carries the id of a delivery job of the group that ended `stopped_following` or `given_up` (its record's `printer_file`), the ending keeps that job's sender, description and delivery, and `from_penguinslicer` is `true` | `id` a new one, `e` and sixteen lowercase hexadecimal digits; `stopped_by` `{"kind": "printer"}` for a stop read from a cancelling code, or the user of a print stop the record holds for that print |
| `printer_word` | The printer reports `FAILED` (snapshot `state` `error`) and the relay knows no ending under this pairing, or knows one that the printer contradicts: `done`, `stopped_following` or `given_up`. `FAILED` with a cancelling code in `fail_reason` is `stopped`; with another code, `failed` with that fault; with none, `failed` with no fault. `FINISH` alone is no last ending | `id`, `ended_at`, `ended_after`, `from_penguinslicer`, `layer` and `total_layers` `null`; written once for the print, so it stays while the printer connector is offline |

**Reading an ending's code.** The relay looks for the cancelling code and the fault in
`print_error`, then in `fail_reason`. `fail_reason` is a string of decimal digits (`"0"` for
none, `"50348044"` for `0300-400C`), seen to follow `print_error` one message later and to keep
the last code after `print_error` clears, until the next print's first `RUNNING`. It is read
only to read an ending, never for `current.printer_fault` and never for a printer notice: in
the next print's `PREPARE` it still holds the previous print's code. Its row in
`printer_reading.py` is marked seen for a stop (`0300-400C`, Sat 2026-12-05) and believed for a
failure.

**The times.** `ended_at` is the relay's time when it first read the end (for a delivery job,
the start of its wait for a cancelling code, not its end). `ended_after` is the relay's time of
the last sync whose snapshot showed this print going (`running` or `paused`), kept in memory
only; after a restart of the front server it is not known until the relay sees the print going
again, so an ending learned after a restart in a silence has `ended_after` `null`. A restart
makes an ending quieter, never louder.

### The paired-printer record's `last_ending`

Written once for each ending, when it differs from the record's (another `id`, or for
`printer_word` another `ended` or fault), by a conditional write as every change to the record
is, so that two relays write one ending once. Left out until the first ending; `format` stays
1. A relay of before keeps the field when it rewrites the record, since it changes a copy of
the whole record, and never reads it. The field is the printer record's now ([the
records](#the-records)); a removal ends the printer record, which keeps no ending
([paired-printer-record-last-ending.json](examples/relay-caller/paired-printer-record-last-ending.json)).

| Key | Type | Meaning |
|---|---|---|
| `id` | string or null | As `last_ending.id` of the page's contract |
| `rule` | string | `delivery_job`, `seen_at_printer` or `printer_word` |
| `ended` | string | `done`, `failed`, `stopped`, `stopped_following` or `given_up` |
| `from_penguinslicer` | boolean or null | As the page's |
| `sender` | object or null | `{"user_key", "name"}`; the page's `you` is decided from `user_key` at each answer |
| `description`, `delivery` | string or null | As the page's |
| `stopped_by` | object or null | `{"kind": "printer"}`, `{"kind": "user", "user_key", "name"}` or `null` |
| `printer_fault` | object or null | `{"code", "message", "kind"}` as read at the end; the `hint` is added afresh at each answer from the relay's table of hints |
| `layer`, `total_layers` | integer or null | As the page's |
| `ended_at`, `ended_after` | string or null | As the page's, RFC 3339 in UTC to the second |

The relay hands the record's ending to the page as `last_ending`, adding `ended_age_s`, and
turning `sender` and a user's `stopped_by` into `{"name", "you"}`.

### The printer notice, in memory

The relay keeps, for each paired printer, when each health report of level 1 or 2 was first
read in the current stretch with no print going; a report gone from the printer's report, or
a print going, ends its stretch. A report that has stood for `RelaySettings.printer_notice_after_s`
(30) is the printer notice, the most serious first. Nothing of it is written to the store: after
a restart the 30 seconds count again from the first sync. A health report of level 3 or
more is never a notice and never moves `state`.

### Settings

`RelaySettings.printer_notice_after_s` (30.0), and `RelaySettings.end_settle_s` (15), a delivery
job's wait for a cancelling code, also for `seen_at_printer`. The front server sets neither; the relay's suite sets them near
zero.

### The log

Every line names the `group` and the `connector`, as every relay line does.

| Event | When | Fields |
|---|---|---|
| `printer_ending` | Each ending written to the record, once | `ending_id`, `rule`, `ended`, `from_penguinslicer`, `delivery`, `stopped_by` (its `kind`, or `null`), `printer_fault` (its `code`, or `null`), `ended_at`, `ended_after`, and what the printer reported when the relay read it: `main_state` (`gcode_state`), `print_error` and `fail_reason` as the report gave them (`null` when absent), and `health`, every health report standing, `[{"code", "level"}]` ([log-line-printer-ending.json](examples/relay-caller/log-line-printer-ending.json)) |
| `printer_notice` | A notice comes (`notice` `came`, after its 30 seconds) and goes (`went`) | `notice`, `code`, `level`, `stood_s` (whole seconds since the report was first read) ([log-line-printer-notice.json](examples/relay-caller/log-line-printer-notice.json)) |

The page's own lines about an ending (`last_ending_badge_shown`, `last_ending_seen`) are the
front server's, written from `POST /api/reports/failure`
([the page's contract](wizard-front-server.md#the-pages-lines-for-an-ending)).

### The examples, for the last ending

| File | What it is |
|---|---|
| [paired-printer-record-last-ending.json](examples/relay-caller/paired-printer-record-last-ending.json) | A paired-printer record holding the last ending of a delivery job that failed |
| [log-line-printer-ending.json](examples/relay-caller/log-line-printer-ending.json) | The line for the printer's word alone: `FAILED` with `0300-400C` in `fail_reason`, `print_error` cleared, a level-3 health report standing |
| [log-line-printer-notice.json](examples/relay-caller/log-line-printer-notice.json) | The line when a notice comes |

### Tests on each side, for the last ending

Printer delivery's suite tests the three rules, the times, the record and the notice through
the calls, on a fake clock with a store in memory and a list as its log; it plays the simulated
printer's scenarios `stopped_then_idle`, `idle_prompt`, `failed_by_itself` and
`failed_before_pairing` into the relay. The front server's suite tests that the two new `what`s
and their fields are written, and that a printer object with the new fields passes through
unchanged.

## Several printers and other Bambu Lab models

The calls, records, seams and lines of
[several printers' contract changes](../docs/specs/2026-12-15-several-printers-design-details.md#contract-changes)
and [other Bambu Lab models' contracts](../docs/specs/2026-12-15-other-bambu-models-design-details.md#what-a-user-sees-contracts).
The meaning of every record field, state and rule is in
[several printers' details](../docs/specs/2026-12-15-several-printers-design-details.md#adding-and-removing-across-a-restart);
the shapes are fixed here. The examples are in
[examples/relay-caller/](examples/relay-caller/README.md). The connector's side is
[the connector and the relay's](connector-relay.md#several-printers-and-other-bambu-lab-models).

### The calls for a page's requests

Every call takes the asker as the calls above do and answers an error report for a refusal;
`StoreUnavailable` is answered as for every call.

| Call | For | Answers |
|---|---|---|
| `printers(asker, plate=None, configurations=None)` | `GET /api/printers` | `200 {"printers", "connectors", "additions", "removed"}` (the shapes are [the wizard and the front server's](wizard-front-server.md)); each printer's `for_plate` given when `plate` is; `429` |
| `printer(asker, plate=None)` | `GET /api/printer` (pages of before) | As in [the calls above](#the-calls-for-a-pages-requests), for the Onshape group's first printer by name whose `model_standing` is `seen` or `believed` (by standing alone: the catalog's selection lives in the page), or `no_printer` |
| `pair_connector(asker, code, name)` | `POST /api/printer/connectors` | `201 {"connector"}`; `404 delivery.pairing_code_unknown`; `409 delivery.connector_name_taken`, `delivery.too_many_connectors`; `422 delivery.name_invalid`; `429`. Pairing an id whose record is `paired` or `removed` follows rule 9 of the details (`kept`, `earlier_removed`); it is never refused for it |
| `rename_connector(asker, connector, name)` | `PATCH /api/printer/connectors/<id>` | `200 {"connector", "name", "revision", "configuration"}`, last write wins; `404 delivery.connector_unknown`; `409 delivery.connector_name_taken`; `422 delivery.name_invalid`; `429` |
| `move_connector(asker, connector, to, name=None, from_name, to_name)` | `PATCH /api/printer/connectors/<id>` naming another `configuration` | The same body, `configuration` being `to` ([Choosing a printer](#choosing-a-printer)) |
| `remove_connector(asker, connector, pairing)` | `DELETE /api/printer/connectors/<id>?pairing=<paired.at>` | `200 {"removed": true}` when this call made the removal; `200 {"removed": false}` for an unknown or already removed connector, or a `pairing` that is not the record's current one, changing nothing; whatever the connector's printers are doing; `429` |
| `add_printer(asker, connector, name, values, addition, kind, model)` | `POST /api/printer/printers` | `202 {"addition", "printer"}`, with `"result"` once the record holds one; a repeat of one addition id answers with the same ids from the record alone; `404 delivery.connector_unknown`, `delivery.printer_was_removed`; `409 delivery.printer_name_taken`, `delivery.too_many_printers`, `delivery.connector_offline`; `422 delivery.name_invalid`, `delivery.serial_invalid`, `delivery.access_code_invalid`, `delivery.address_invalid`; `429`. An address may be the simulated printer's form `host:mqtt,ftps`, each port 1 to 65535, from any front server ([an addition's address](connector-relay.md#several-printers-and-other-bambu-lab-models)) |
| `update_printer(asker, printer, save, name=None, nozzles_added=None, nozzles_removed=None)` | `PATCH /api/printer/printers/<id>` | `200 {"printer", "name", "revision", "nozzles"}`; `404 delivery.printer_unknown`, `delivery.printer_was_removed`; `409 delivery.printer_name_taken`; `422 delivery.name_invalid`, `delivery.nozzles_invalid`; `429`. A repeated `save` answers as the first and writes nothing; one history entry with a line for each change |
| `printer_values(asker, printer)` | `GET /api/printer/printers/<id>/values` | `200 {"serial", "address", "access_code"}`; `404 delivery.printer_unknown` (unknown or removed); `409 delivery.connector_offline`; `409 delivery.connector_needs_restart` (its variant `values`) at once for a connector without `printer_values`, which cannot be asked; `504 delivery.values_no_answer` after `RelaySettings.values_wait_s` (15 s); `429`. Writes `printer_values_asked` with its `outcome`, never a value. Never retried by the relay or the front server. A connector's answer `missing`, or one not of the contract's form, ends the request at once `504 delivery.values_no_answer` |
| `remove_printer(asker, printer)` | `DELETE /api/printer/printers/<id>` | `200 {"removed": true}` or `{"removed": false}` (unknown or already removed), whatever the printer is doing; `429` |
| `send(asker, sliced_file, print_from=None, printer=None)` | `POST /api/printer/deliveries` | As in [the calls above](#the-calls-for-a-pages-requests), plus `404 delivery.printer_was_removed` and `delivery.printer_unknown`, `409 delivery.printer_not_named` before `delivery.not_paired`, and the refusals of `model_families.send_refusal` (`delivery.model_cannot_be_sent_to`, `delivery.plate_for_another_model`, `delivery.storage_card_missing`, `delivery.storage_card_problem`) before `plate_fit.nozzle_refusal`. Left out, `printer` is the Onshape group's printer when it has exactly one |
| `mine(asker, configurations=None)` | `GET /api/printer/mine` | `lives`, every live delivery job of the user, beside `live`, the latest sent |
| `connection_change(asker, printer, ...)` | `POST /api/printer/connection-change` | As in [the call for a connection change](#the-call-for-a-connection-change), naming a printer id; the relay's memory of changes is keyed by `(group, printer)` |
| `pair`, `unpair` | `POST`, `DELETE /api/printer/pairing` | Retired with their routes, which the front server answers `404 front.no_such_request`; `delivery.already_paired` and `delivery.unpair_while_printing` retire with them |

**The user's changes a minute.** The user's 10 a minute counts pairings with a right code,
renames, removals and additions as well as sends that are not repeats, cancels,
stop-followings, print stops and connection changes; wrong pairing codes keep their own 10.

### The history callable

The relay takes a keyword `history` at construction (default `None`: no history is written),
a callable `history(group, user, entry, lines) -> bool`. `entry` is the identifier stored in
the record's `history_due`, 20 characters of `[a-z0-9]` from a cryptographic generator, the
save identifier's form; `user` is `{"user_key", "name"}`; `lines` are the history's lines
(`{"what": "printer" | "printer_connector" | "nozzle", "how": "added" | "renamed" | "removed",
"name", "old_name"?, "connector_name"?, "nozzle"?}`). It answers whether the entry is written;
a repeat of an entry already written answers `True` and writes nothing. The relay calls it at
the change, again at any repeat of the change and at every tick until it answered `True`, then
clears `history_due`; a second entry due while one is unwritten waits its turn. The front
server passes `configuration_history.record_printers`.

### The records

The paired-printer record (`printer/paired/<group>.json`) is read only by the upgrade, and
removed at the end of the overlap (`RelaySettings.overlap_s`). Two records take its place,
each `format` 1, written by conditional writes (`if_marker`, `if_absent`) on their own
`revision` (an integer from 1, one more at each write). The limits are the relay's constants:
20 printer connectors in an Onshape group, 10 printers for a printer connector, 5 additions
waiting (a sixth `429` `delivery.rate_limited`), an `ended` record kept 24 hours and a result
listed for 10 minutes.

| Record | Path | Fields |
|---|---|---|
| The printer connector record ([connector-record.json](examples/relay-caller/connector-record.json)) | `printer/connectors/<group>/<connector>.json` | `format`, `group`, `connector`, `name`, `state` (`paired`, `removed`), `revision`, `paired_by` `{user_key, name}`, `paired_at`, `code_hash`, `token_collected_at`, `token_key`, `silent_since`, `connector_os`, `upgraded_printer` (the printer id of the upgrade, or `null`), `renamed_by`, `renamed_at`, `history_due`; once removed, `removed_pairing`, `removed_by`, `removed_at`, the pairing fields cleared. The token's claims stay `{connector, group, paired}` |
| The printer record ([printer-record.json](examples/relay-caller/printer-record.json)) | `printer/printers/<group>/<printer>.json` | `format`, `group`, `printer`, `addition`, `connector`, `name`, `state` (`adding`, `added`, `removing`, `ended`), `why`, `result`, `result_at`, `asked_at`, `revision`, `added_by` `{user_key, name}`, `added_at`, `renamed_by`, `renamed_at`, `removed_by`, `removed_at`, `history_due`, `serial_end` (the last 4 characters of the serial number, upper case), `model` ("Bambu Lab " and the model, or `null`), `nozzle` (`{diameter_mm, flow}` or `null`), `nozzles` (the list of nozzles), `changed_by`, `changed_at`, and moved unchanged in meaning from the paired-printer record: `last_ending`, `print_stop`, `printer_lost_at`, `printer_lost_at_least`, `address_entered` (who and when, never the address); and `warning_answer`, left out until the first ([above](#the-paired-printer-record)). An `ended` record keeps only `printer`, `addition`, `name`, `connector`, `removed_by`, `removed_at`, `why` and `result` with `format` and `group` ([printer-record-ended.json](examples/relay-caller/printer-record-ended.json)), and is deleted 24 hours after `removed_at` |

`history_due` is `null` or `{"entry", "user", "lines"}`, the history entry still to be
written. No record holds a whole serial number, an IP address or an access code. A delivery
job's record holds `printer`; one written without it is read as the connector record's
`upgraded_printer`. A delivery job ended by its printer's removal is `ended` `failed` with
`delivery.printer_removed`; a print stop that had not reached the printer then is kept in the
delivery job's record (`print_stop_after_removal`), so that its final report shows it as
`print_stop` in the state `lapsed` with `delivery.stop_after_removal`.

### What the relay asks of its seams

`model_families`: `model_standing(model, serial=None)` (`seen`, `believed`, `slicing_only`,
`two_nozzles`, `not_in_catalog`, `model_not_known`, worked out from the record's model alone,
the serial read only when the record keeps no model), `printer_family(model)` (the sync
answer's `printer_family`, or `None`), `send_refusal(printer, plate, reading=None)` (an error
report or `None`; `reading`, the printer's report as read, for the storage card),
`printer_fields(printer, reading=None)` (`model_standing` and `printer_warnings` for the
printer object), `start_refusal(answer)` (the code `delivery.start_refused_unverified`, or
`None`, from the acknowledgement's `start_answer`), `model_seen(printer_id, model, write_line,
*, group, connector, printer_name, serial)` (writes `printer_model_not_yet_seen` once for each
printer id, `printer_model_disagrees` and `printer_model_unlisted`), `table_key(model, serial)`
(the key of every fault and reading lookup: the family's first fault prefix for a model a
family lists, else the serial's first three characters). `printer_values`:
`asks_for(group, connector, relay=None)` (the sync answer's `values_asked`),
`answer(group, connector, body, write_line, relay=None)` (the connector's route),
`values_in_hand(relay=None)`.

### `values_in_hand()`

`values_in_hand()` ([What the front server's Sentry sender reads](#what-the-front-servers-sentry-sender-reads))
returns the values passing through the relay's memory: an addition's and a connection
change's typed serial number, address and access code, and the three fetched values while
they wait for their page request (`printer_values.values_in_hand()`, joined to what the
service holds). No record's serial is among them, since no record holds one.

### `previous_key_connectors()`

Reads the printer connector records and gives `{"group", "connector", "name"}` for each
paired connector whose `token_key` is the previous secret key's.

### The relay's new lines

Each names `printer` beside `group` and `connector` where it concerns one printer; no line
holds a whole serial number, an IP address, an access code or any of the three values.

| Line | Fields |
|---|---|
| `printer_unknown_to_relay` | `group`, `connector`, `printer` |
| `printer_record_upgraded` | `group`, `connector`, `printer` |
| `paired_printer_record_removed` | `group`, `connector` |
| `printer_listed_by_other_connector` | `group`, `connector`, `printer` |
| `printer_values_asked` | `group`, `printer`, `connector`, `user_key`, `user_name`, `outcome` (`shown`, `not_connected`, `needs_restart`, `no_answer`) |
| `printer_values_dropped` | `group`, `connector`, `printer`, `ask`, `why` (`no_ask`); `printer` and `ask` only when each has its id's form |
| `printer_messages_day` | `group`, `connector`, `printer`, `bytes_today`, `ceiling`, `capped`, `counted_since`; at each new UTC hour for each key that took a message or reached the ceiling in the hour that ended, and once when a key reaches the ceiling, `capped` true ([log-line-printer-messages-day.json](examples/relay-caller/log-line-printer-messages-day.json)). The day's ceiling counts per `(group, printer)` for a record `added`, any other id under the connector's own key, written with `printer` `null`; `counted_since` is the later of this relay's start and the UTC day's start; the log's reader reads this line |
| `printer_model_not_yet_seen` | `group`, `connector`, `printer`, `printer_name`, `model` (the one form, "Bambu Lab P1S", or `unlisted`), `family` (left out for a two-nozzle model); once for each printer id in a relay's life |
| `printer_model_disagrees` | `group`, `connector`, `printer`, `answer`, `prefix_model`; never the serial |
| `printer_model_unlisted` | `group`, `connector`, `printer`, `model` (cut to 40 printable characters) |

`printer_messages_near_ceiling` and `telemetry_day_full` name `printer` when they count an
added printer's messages.

## Camera pictures

A **camera picture** is one picture taken by a printer's camera because a user asked. The relay asks
the printer's connector for it ([the connector and the relay](connector-relay.md#a-camera-picture))
and holds it in its own memory. No picture is in a record, a line, an error report or anything sent
to Sentry.

### The calls for a camera picture

| Call | For | Answers |
|---|---|---|
| `ask_picture(asker, printer)` | `POST /api/printer/printers/<id>/pictures` | `202 {"picture", "printer"}`; `404 delivery.printer_unknown`; `409`, in this order, `delivery.connector_offline`, `delivery.connector_needs_restart` (its variant `camera`), `delivery.camera_none`, `delivery.camera_off`; `429`. While a picture of the printer is being taken, a second ask is given the same id |
| `picture(asker, printer, picture)` | `GET /api/printer/printers/<id>/pictures/<picture>` | `200` with the picture ([its fields](wizard-front-server.md#a-camera-picture)); `202 {"picture", "printer", "state": "taking"}` when it has not come within `RelaySettings.picture_hold_s` (10 s) of this call; `404 delivery.picture_unknown`; `409 delivery.camera_off`; `502 delivery.picture_failed`, `delivery.picture_format`; `429` |

- **Who.** Only a user who asked for a picture is given it: for anyone else it is unknown.
- **The user's limit.** 20 asks a minute, counted apart from the user's 10 changes a minute, so a user
  who looked at the printer can still send, stop a print or answer a warning. No state of the printer refuses an ask while its
  connector is online and its camera is shared: a paused print is no reason.
- **How long.** An ask not answered within `RelaySettings.picture_wait_s` (45 s) ends
  `delivery.picture_failed`. A picture is dropped once every user who asked for it was given it, or
  `RelaySettings.picture_kept_s` (120 s) after it came. The relay holds at most 24; the oldest goes
  first.

### When a picture was taken

The moment comes from the connector's capture, and no two clocks are compared:

> taken at = the moment on the relay's clock at which the relay **first gave the ask out** in a sync
> answer + `taken_s`, the seconds the connector measured from hearing the ask to the picture's first
> byte; never later than the moment the answer arrived.

- The connector's clock is used for a length of time only. A computer whose clock is wrong by hours
  changes nothing.
- The error has one direction. The time the sync answer took to reach the connector is left out, so
  the moment is **early** by that time, normally well under a second, and by more when a sync answer was
  lost or the computer slept. A picture is therefore never said to be newer than it is.
- What is not covered is a delay inside the printer's camera itself, between its lens and its first
  byte. It is believed to be under a second, and the calibration run at the H2S measures it.

### Whether a picture can be asked for

`relay.pictures.can_take(group, printer)` says whether a picture can be asked for now: the printer's
connector is online and lists `camera_picture`, and the printer's last report shares a camera the relay
knows. The printer object's `camera.can_ask` is this, and so is a `picture` of `offered` in
`current.pause_warning`. A picture is an aid to the person who answers a warning; the relay keeps no
account of who has looked, and no answer waits for one. The call reads no store, waits for nothing and
raises nothing.

### The log, for camera pictures

| Line | Fields |
|---|---|
| `picture_asked` | `group`, `printer`, `connector`, `user_key`, `user_name`, `picture`, `shared` (the ask joined a picture already being taken) |
| `picture_ended` | `group`, `printer`, `connector`, `picture`, `outcome` (`taken`, `no_answer`, or the connector's `failed` word), `took_s` (from the first ask), and with a picture `bytes`, `format`, `light` and `taken_s`; without one `detail` |
| `picture_given` | `group`, `printer`, `user_key`, `user_name`, `picture`, `age_s` |
| `picture_dropped` | `group`, `connector`, `printer`, `picture`, `why` (`unknown`, `never_fetched`, `too_many`) |

## Prusa printers

Fixed by [the design of Prusa printers](../docs/specs/2026-12-29-prusa-printers-design.md).

- **The printer record** gains `kind`, `"prusa"`, left out for a Bambu Lab printer, kept in an `ended` record
  too. `model` is the one the person chose (`PRUSA_MODELS`), from the
  addition on: what the printer says of itself never changes it. `nozzle` is 0.4 mm standard for an MK3S+ and
  `null` for another until its first report tells a size; `nozzles` is empty until then and takes that size, of
  standard flow where the flow is not told. `serial_end` is `null` until the addition's result gives it
  ([printer-record-prusa.json](examples/relay-caller/printer-record-prusa.json)). No record holds a username, a
  password or an address. `address_entered` is left out until somebody changes the address from the page.
- **The call that adds a printer** and the one that changes its connection take `kind` and `values` as the page
  sent them. The first takes `model` too, one of `PRUSA_MODELS`; left out, a Prusa is a Prusa MK3S+. The values are held in memory only, as an access code is.
- **`RelaySettings.program_abilities`**: a callable the front server supplies, given a computer's system as the
  connector reports it (`macOS`, `Windows`, `Linux`) and answering the set of abilities a restart would give a
  connector there, or `None` when no connector version is served or the system has none. It answers
  the empty set for a system in `earlier`. Left out, it is `None` for every system. The relay works
  out `adds` from it ([the page's contract](wizard-front-server.md#prusa-printers)).
- **`model_families`**: `printer_family` of a Prusa is that of the sync answer; `model_standing` is `believed`;
  `send_refusal` asks for no storage card.
- **The log.** `kind` is on the lines `printer_addition`, `connection_change` and `send`. Of a Prusa, `printer_addition` has the
  chosen `model`, the fields of `prusa_stated` when PrusaLink told its version, and `detail`, why an address was not
  taken for PrusaLink's. `prusa_stated`, the first time a process hears what a Prusa says of itself and when it
  changes, has `group`, `connector`, `printer`, `model` (the chosen one), `stated_model` (`null`: not told, or none of
  the eight), `stated_as` (its own words, `1.4.1` or `PrusaLink I3MK3S`), `firmware`, `prusalink_version` and `api_version`. A new line
  `connector_lacks_kind` has `group`, `connector`, `printer` (or `null`), `kind`, `model`, `why` (the word of `adds`) and `on` (`add`,
  `send`, `change`, `values`, `stop` or `job`). `printer_kind_unknown`, once a process for a printer whose entry names
  a kind the relay does not know, has `group`, `connector`, `printer` and `kind`. The front server's log withholds `username` and `password` as it does
  `access_code`, but for a result word.
- **The reduced record** of a Prusa's messages, by the front server, beside `printer_state`. Each has `group`, `connector`,
  `printer`, `method`, `path` with a file's name written `[file]`, and `prusalink_status`:

  | Line | When | Also |
  |---|---|---|
  | `prusalink_refused` | PrusaLink refused a request; a question refused again in the same words is one line | `said`: its title and text, without the file's name, quoted texts and addresses |
  | `prusalink_upload` | An upload ended | `bytes`, `bytes_sent`, `took_ms`, `broke` (how the connection ended, else `null`), and `said` of a refusal |
  | `prusalink_storage` | The printer's storage, asked after a refused upload | `storage`: of each its `type`, `available`, `read_only`, `free_space` and `total_space` where told; no `method`, `path` or `prusalink_status` |

  A record kept in full has the messages themselves.

## Choosing a printer

Fixed by [the plan of choosing a printer](../docs/plans/2027-01-01-printer-choice-plan.md);
the words are [the wizard and the front server's](wizard-front-server.md#choosing-a-printer).
The relay goes on knowing each configuration by its id alone, the `group` of every call and record, and
trusts the front server for which ones a user can use.

| Call | What is new |
|---|---|
| `printers(asker, plate=None, configurations=None)` | `configurations`: the ids of every configuration of the user, in the front server's order. The four lists then hold each one's items in that order, each item with `configuration`. One count in the limit. Left out: as now, for `asker.group`, with no `configuration` |
| `mine(asker, configurations=None)` | The same for `live`, `lives` and `last_print` |
| `move_connector(asker, connector, to, name=None, from_name, to_name)` | `to`: the id of the configuration the printer connector goes to, which the front server has checked; `from_name` and `to_name`: the two configurations' names, for the histories. `200` `{"connector", "name", "revision", "configuration"}`. Refusals: `404` `delivery.connector_unknown`; `409` `delivery.connector_name_taken`, `delivery.printer_name_taken`, `delivery.too_many_connectors`; `422` `delivery.name_invalid`; `429`, counted with the user's changes a minute. `delivery.connector_name_taken` also when the configuration it would go to already has this same printer connector `paired`, by a pairing of its own. A repeat is answered from the record |
| `send`, and the sliced file it is given | The sliced file may have been submitted under another configuration than `asker.group`. The delivery job is filed under `asker.group`, the printer's configuration. The front server keeps in the sliced file's record every configuration it was sent in (`sent_under`, a list, left out meaning none), written before the relay is asked: when that write fails the relay is not asked and the send is `503` `front.state_bucket_unreachable`; when the relay then refuses, the entry stays and keeps nothing, since no delivery job is there. The front server asks `slice_use` for the record's `group` and for each of `sent_under`: `live` when any is, `last_ended_at` the latest |
| `history(group, user, entry, lines)` | A line of `what` `printer_connector` may have `how` `moved_in` or `moved_out` with `configuration`, a name |

### Moving a printer connector

**Two fields more,** on the printer connector record and on the printer record, kept in every state of
both, `removed` and `ended` included:

- `moves`, an integer, left out meaning 0: the count of the last move that wrote the record. A move's own
  count is one more than the higher of the `moves` of the two printer connector records, the one it leaves and the
  one that the other configuration holds under that id.
- `moved_from`, left out meaning none: the ids of the other configurations it was moved from, each once, the
  latest last.

**The move.** One conditional write makes the printer connector record of the configuration it leaves
`state` `moved`, with every field it had, `moves` the move's count, and `moved`
([connector-record-moved.json](examples/relay-caller/connector-record-moved.json)): `to`, `name`
(the name it has there), `from_name`, `to_name`, `by`, `at`, `entry_out` and `entry_in` (the history entries' ids
in the configuration it leaves and in the one it goes to) and `finished`. That write is the move. What it leaves due is
completed by the same call, by a repeat and by every tick of any relay, each step safe to repeat, in this order:

1. The printer connector record of the configuration it goes to, `paired`: every field of the record left but
   `group`, `name` (it is `moved.name`), `moved`, `moved_from` (the configuration left added) and the history
   entries due, of which it has none. So `paired_by`, `connector_os`, `silent_since`, `upgraded_printer` and
   `kept_check` go with it, and, for a pairing whose token is not collected yet, `code_hash` and
   `before_pairing`, which carries the same `group`, `moves` and `moved_from` as the record that holds it. It is
   written where there is no record of that id, or one `moved` or `removed` whose `moves` is lower than the move's.
2. Each printer record not `ended`, with the same id and fields, its `group` the new one, `moves` the
   move's count, the configuration left added to its `moved_from`, and no history entry due. One `added` stays `added`
   and one `removing` stays `removing`. One `adding` becomes `removing` with `why` and `result` `not_added`. So
   the printer connector is told to `forget` there what it was to forget, or may have added. A printer record is written
   while the printer connector record there is `paired` with the move's count, and where there is no record of the
   printer, or one `ended` with `why` `moved` whose `moves` is lower than the move's.
3. Each printer record left behind, once its history entries due are written, `ended` with `why` `moved` and
   `moves` the move's count: listed neither in `removed` nor in `additions`, and deleted after 24 hours like
   every `ended` record. One that was `adding` keeps the result `not_added`, for a repeat of its request.
4. Each live delivery job on those printers, ended `failed` with `delivery.printer_moved`.
5. The `moved_out` line, under `entry_out` with the name it had, and the `moved_in` line, under `entry_in` with
   `moved.name`, both by `moved.by`. They are made from `moved` and never stand in `history_due`, which a relay of
   before would hand to a history that does not take them.
6. `finished` set to `true`, `code_hash` and `before_pairing` emptied.

Once step 3 is made, a sync of the printer connector that is being held is woken, as after a removal, and its
answer carries the new token.

**What happens before the last step.** A move, and the pairing of an id whose record is `moved`, first finish any
unfinished move of that printer connector: that of the record they would replace, and that of the configuration last in
`moved_from`. When the store does not take it, they are refused as for any store that fails, and nothing is changed. A
printer connector's request whose token leads to an unfinished move makes steps 1 to 3 first; when the store does
not take them it is answered `503` `{"error": "store unavailable"}`. Only a `paired` record's `code_hash` is on offer.

**A `moved` record** is listed nowhere, counts in no limit and is kept: it is how a printer connector that was
off at the move finds its configuration ([the connector and the relay](connector-relay.md#a-token-of-a-printer-connector-that-was-moved)).
A new pairing of that id in its configuration replaces it as it replaces a `removed` one, `moves` kept.
A relay of before reads `moved` as a printer connector that is not paired.

**The files of a printer that was moved.** The relay names the files to remove (`remove` of the sync's answer)
from the delivery jobs of the printer's own configuration and from those of every configuration in its
`moved_from`, and marks `file_removed_at` in the delivery job's record where that is.
