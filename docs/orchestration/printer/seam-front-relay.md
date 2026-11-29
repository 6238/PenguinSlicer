# The seam between the front server and the relay

The first joining of the front server and printer delivery's relay, batch
printer-join-1-real-relay, Sat 2026-11-28 (Pacific time). Until then the front server had
been tested only against its stand-in relay (`front/tests/relay_fake.py`) and the relay only
through its own fakes of a caller (`delivery/relay/tests/service_fakes.py`). This file
records where the two sides, or a side and its stand-in, read the same words of the
contract differently, which side departs from the contract, the evidence, and what was
done; then what the joining now exercises for real and what only a stand-in still
exercises.

Read beside the code on both sides: [the relay and its caller](../../../contracts/relay-caller.md)
and [the printer's section of the page's contract](../../../contracts/wizard-front-server.md#the-printer-from-phase-5),
with [the 34 gaps the lanes recorded](contract-gaps.md). The code read: the front server's
`relaying.py`, `relay_store.py`, `printer.py`, `daemon_routes.py`, `streams.py`
(`delivery_stream`), `keeping.py`, `server.py` and `__main__.py`; the relay's
`contract.py`, `service.py` (`Relay`, `Subscription`), `daemon_app.py` and `testing.py`;
and the stand-in. The tests that ran them together are `front/tests/test_real_relay.py`
(in the front server's fast suite) and `together/tests/test_printer.py` (the joined suite,
[its README](../../../together/README.md)); the batch's record is
[records/printer-join-1-real-relay.md](records/printer-join-1-real-relay.md).

## Short answer

Every name, argument, result, exception, status and record field that passes between the
two sides is the same on both. The relay's own store tests pass on the front server's
store, every one. Joined, every page's request reached its call with the asker the cookie
gives and came back as the relay answered it, through pairing, a whole print, every refusal
of a send the four processes can produce, two cancels, Stop following, unpairing, restarts
and a replaced key. Five mismatches were found; one of them lost the daemons' answers at
every stop:

| # | What | Which side departs | Done |
|---|---|---|---|
| 1 | A stop closed every connection before `relay.stop()`, so the held syncs' answers never reached a daemon | The front server | Fixed in the front server; the stand-in now holds a request until its stop |
| 2 | The real relay may call the listener inside `subscribe`; the stand-in never did | The stand-in (the contract allows it) | The stand-in can, and two tests hold the front server to it |
| 3 | `delivery.printer_busy` or `delivery.job_in_flight` while a print is starting | The contract's words; the relay as built is one reading, the wizard's fakes another | The contract's words now say the relay's reading; the wizard's fakes are the next batch's |
| 4 | The watch for secrets learned the stand-in's codes and tokens, never the real relay's | The fast suite's guard | The guard learns the real relay's codes, tokens and download addresses |
| 5 | The front server's command made no relay | The front server (item 10 itself) | The command passes `penguin_delivery_relay` |

## Mismatches

### 1. The held syncs' answers at a stop

- **The contract** ("Start, restart and stop"): the front server calls `stop()` "when it is
  asked to stop, before it stops taking requests"; the relay "answers every held sync at
  once with no delivery job", "without waiting for the answers to be written". The
  architecture's "What makes a deploy cheap": the front server "answers its held syncs, so
  that pages and daemons reconnect to its replacement".
- **The front server as it was:** a signal ended waitress's own `run`, which shut the web
  server's threads down (waiting up to five seconds for each busy thread, a held sync among
  them) before `_end` called `relay.stop()`; `stop_server` closed every socket before the
  stop. The front lane's record said so ("the web server's loop has already ended"), and
  the stand-in, which held no request, could not show it.
- **Evidence:** `test_a_held_sync_is_answered_at_a_stop_before_the_front_server_ends`
  failed first with `httpx.RemoteProtocolError: Server disconnected without sending a
  response`.
- **Done:** the front server runs waitress's loop itself (`server._run`), stopped without
  closing anything; its stop calls `relay.stop()` first, closes only the listening socket,
  and runs the loop until no daemon's request is in flight (`InFlight.count_apart`) and no
  connection marked `daemon` (one that has carried a request under `/printer/`) has a
  request queued and not yet started or an answer waiting in its buffer
  (`server.daemon_answers_waiting`; a page's connection is never waited for), for at most
  `DAEMON_ANSWERS_S` (5 s, *proposed*) or what is left of `PENGUIN_FRONT_STOP_S`, the one
  deadline of the whole stop counted from its beginning (`server.StopDeadline`), when that
  is shorter; then it closes every connection at its end (the batch record's decisions 16
  and 17). A held sync now reaches its daemon as `{"job": null, "holds":
  true, "stopping": true}`, and the daemon waits its short random time before it syncs with
  the next start; fifty held syncs beside forty progress streams are all answered at a stop.
  The stand-in holds a daemon's request until its `stop()` (`hold_daemon_requests`), so it
  can no longer hide this.

### 2. A listener called inside `subscribe`

- **The contract** ("Following a delivery job"): the listener "is called on whichever
  thread made the change"; it does not say whether that can be before `subscribe` returns
  (the gaps' entry 16).
- **The relay:** `Relay.subscribe` hands over, before it returns, a report made between its
  `first` and the listener's joining its list, and gives `None` at once when it is already
  stopping.
- **The front server:** its stream is ready for a listener's call before `subscribe`
  returns (front-p2 decision 20), but no test made such a call: the stand-in never did.
- **Done:** the stand-in can (`during_subscribe`), and
  `test_a_report_the_relay_gives_before_subscribe_returns_follows_the_first` and
  `test_a_relay_stopped_before_subscribe_returns_closes_the_stream_at_once` hold the front
  server to both. Both passed once the stand-in could make the call: the front server was
  right, untested.

### 3. `delivery.printer_busy` or `delivery.job_in_flight` while a print is starting

- **The contract** (the send's table): `delivery.printer_busy` when "the printer is printing
  (whoever started it)", before `delivery.job_in_flight`, "another delivery job of the group
  has not ended". It did not say whether "printing" is the printer's own report or the
  printer object's `state`, which rule 5 takes from the delivery job's stage.
- **The relay:** busy only when the printer's own report, as the daemon last brought it,
  shows a print (`PrinterRelay._refusal`); a delivery job of the group whose stage has
  turned `printing` because the daemon said the start command went, before the daemon's
  next sync brings the printer's report, is `delivery.job_in_flight`.
- **The wizard's two fakes** (the gaps' entry 33) answer by the printer object's `state`:
  `sending` and `starting` with `delivery.job_in_flight`, `heating` and `printing` with
  `delivery.printer_busy`. They differ from the relay in that moment only.
- **Evidence:** the relay's code: `Relay._send_refusal` asks `PrinterRelay._refusal`, which
  answers busy only from the printer's report (`state` `running`), before it looks at the
  group's live delivery job. The joined suite's refusals test holds both ends exactly: a
  second user's send while the first user's delivery job waits for its switched-off daemon
  (the printer's report idle) is `delivery.job_in_flight`, "Another print is already on its
  way to the printer"; once the front server's log shows the daemon's sync with `state`
  `running`, `delivery.printer_busy`. The moment between (the stage `printing`, the report
  not yet `running`) lasts about a second on one machine and is marked by no event, so no
  joined test catches it; a first version of the test caught it in some runs and accepted
  either code, which proved nothing, and was replaced by the review.
- **Done:** the reading the guides support is the relay's: step 4 of the send names "the
  printer is free (rules 9 and 10 of `state`)", which are the printer's own report, and the
  busy refusal names "the file and its percent", the report's. The contract now says so in
  a paragraph after the send's order. What a user sees differs only in the sentence, in a
  moment of about a second; the wizard's fakes are left to the batch that joins the wizard,
  which this file names.

### 4. The watch for secrets and the real relay

- **The fast suite's guard** (`front/tests/secret_watch.py`): every pairing code given to
  `pair` and every daemon's token in a request was noted by the stand-in itself, so a line or
  an answer of the front server holding one failed the test. With the real relay nothing
  noted them.
- **Done:** `conftest.py` notes, for the real relay, each code typed (as typed, normalised and
  in both display forms), each token `Relay.issue_token` makes and the unguessable part of
  each download address (`Relay.download_path`);
  `test_the_watch_knows_every_code_token_and_download_address_of_the_real_relay` holds it.
  No line of the joined run held one; the joined telemetry test searches the whole log
  folder for the token, the code, the download address, the access code and both keys.

### 5. The command made no relay

- **The front server as it was:** `python -m penguin_front serve` passed no relay package,
  so the front server started by its command answered `404` on every printer request; this
  was item 10, waiting.
- **Done:** `__main__` passes `penguin_delivery_relay`, a path dependency of the front
  server's project (`../delivery/relay`); `test_the_command_serves_with_printer_deliverys_real_relay`.

## Call by call: the stand-in beside the real relay

| Call or object | The stand-in | The real relay | Same at the seam? |
|---|---|---|---|
| `Relay(...)` | Positional or keyword; refuses a key under 32 bytes | Keyword only; also refuses a key that is not bytes | Yes: the front server passes keywords and bytes |
| `RelaySettings` | `dev`, `held_wait_s` | Every figure, `dev` and `held_wait_s` among them | Yes: the front server sets only `dev` |
| `start()` | Notes the time; no thread, no line | Notes the time, writes `relay_started`, starts its thread sleeping on the clock | Yes; the line is written before the log's minute files start and still reaches them |
| `stop()` | Gives each listener `None` | Answers every held sync, gives each listener `None`, joins its thread within 10 s or raises `RuntimeError`, writes `relay_stopped` | Yes, since mismatch 1; a raise is the front server's `relay_stop_failed` |
| The page's nine calls | Example files, whole | Bodies of the same shape, with this run's ids, sentences equal to the example files' (checked word for word for seven codes in the joined suite, `delivery.not_paired`, `delivery.job_in_flight`, `delivery.printer_unreachable`, `delivery.daemon_never_reported`, `delivery.printer_state_unrecognised`, `delivery.pairing_code_unknown` and `delivery.cancel_too_late`, and for `delivery.printer_paused` but for its print's name) | Yes; the cancel of a job the daemon holds is `202` with `cancel_requested`, then `cancelled`, with the real relay in the fast suite and in the joined one, each seen failing when the relay's `cancel` ends such a job at once |
| `Answer.headers` | `Retry-After` from the examples' README | `Retry-After` as text, on a `429` only | Yes: the real relay's `429` on the 121st status request in a minute reaches the page with its `Retry-After` (`front/tests/test_real_relay.py`) |
| `subscribe` | First report, listener fed by the test | May call the listener before returning; closed at once on a final first | Yes, since mismatch 2 |
| `slice_use` | A dict the test fills | Reads the group's delivery records from the store, once, then memory | Yes; its `StoreUnavailable` is the front server's "not due" |
| `daemon_app` | Records the request; answers one scripted answer | A Flask application with its own `500`; holds an idle sync up to 55 s | Yes; the front server's backstop `500` is never reached, and its line names a download by its route alone however the target spells it |
| The store | — | Calls `get`, `put` (`if_absent`, `if_marker`), `delete`, `list` with names under `printer/` | Yes: `store_tests` pass on `RelayStore` |
| The sliced files | — | Calls `open(sender's user key, slice)` at the fetch and `expiry(...)` for each final report | Yes: the daemon's fetch through the front server was the sliced file's bytes, and every final report carried `sliced_file_kept` |
| The log | Writes what the test hands it | `relay` lines with `None` values left out, `daemon` lines for accepted telemetry | Yes; no field named `time`, `component`, `event`, `component_named` or `withheld` came from the relay |

## Seen while joining, outside this seam

- A daemon started again syncs once before it has reached the printer, reporting
  `unreachable`; `GET /api/printer` reads `unreachable` for that moment, then `free` at the
  next sync. The joined test waits for the sync that reports `idle`.
- A printer found by its typed address, as the simulated printer always is, has neither a
  name nor a model: the relay names it "Bambu Lab printer".
- The pairing takes up to thirty seconds after the code is typed, the daemon's offer
  rhythm (`EXCHANGE_INTERVAL`); the joined suite's tests each take 30 to 90 seconds for it.

## What the joining exercises for real

The front server's store under the relay's own tests; every page's printer request through
the front server to the relay and back; the daemon's requests through the front server's
routing (offer, sync, held sync, start gate, acknowledgement, fetch, telemetry); the relay's
records in the state folder across restarts of the front server at three moments of a
delivery job; a restart of the slice service during a print; the relay's lines and the
daemon's telemetry in the log folder; the stop answering held syncs; and the replacement of
the relay's key, the previous key accepted and a new token given.

## What only a stand-in still exercises

Of the refusals of a send, two across the real processes: `delivery.daemon_silent`, which
needs two minutes of the relay's real timer (`online_s`, 120 s), and
`delivery.no_printer_status`, which needs a daemon that syncs without any status at all,
which the daemon's `run` does not do (before it reaches its printer it reports
`unreachable`); the stand-in gives both from the example files, and the relay's own suite
produces both. The joined suite produces every other: `delivery.not_paired`,
`delivery.job_in_flight`, `delivery.printer_busy`, `delivery.printer_unreachable` (the
simulated printer switched off while idle), `delivery.daemon_never_reported` (the daemon
switched off, then the front server restarted), `delivery.printer_state_unrecognised` (the
scenario `no_main_state`), `delivery.printer_paused` (the scenario `pause_resume`) and
`front.sliced_file_expired`. Of the `429`s, the status requests' one passes through the real
relay in the fast suite; the others only from the stand-in. A printer gone offline two minutes after a restart
(a real timer of 120 s the joined suite does not wait for); and `StoreUnavailable` from a
store that fails mid-walk, which the fast suite gives the real relay only on the first call.
