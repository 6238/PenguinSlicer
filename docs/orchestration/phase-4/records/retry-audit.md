# Retrying: the cause of the pick loop of Sun 2026-12-06, and every retry loop in the repository

This record has two parts: the cause of the loop seen in Onshape's panel on the morning of
Sun 2026-12-06, and an audit of every loop in the repository that tries something again after
a failure, held to the owner's rule of that day:

> There should never be linear time retries for anything we do. The first couple of retries
> should be fast but then they should back off and then ultimately stop.

No product code was changed. Retrying is to be set as one policy for the whole system in a
spec, and changed after it; this record is that spec's input.

Terms used below: a **retry loop** tries the same thing again after a failure; a **poll**
asks a healthy thing on a timer and is not a retry. **Meets the rule** means: the first waits
short, the waits growing, and an end.

## The cause, confirmed

**What was seen.** A user clicked a part in an Assembly. The front server's call for the
Assembly's definition was answered `500` by Onshape, so the front server answered the page
`503` `onshape.unreachable`. The page then sent `POST /api/onshape/parts` about once every
two seconds for two minutes (17 calls in one minute and 30 in the next in the log), until the
panel was closed.

**The cause.** The retry board wakes every waiting request whenever any request of the page
is answered, and in Onshape's panel some request is answered every two seconds: the page's
own lines.

1. A pick that fails with `onshape.unreachable` is a quiet retry
   ([wizard/src/retry.js](../../../../wizard/src/retry.js), lines 9-15 and 19-22;
   [wizard/src/api.js](../../../../wizard/src/api.js), lines 113-114). It waits on the board
   (`board.waitUntil`, api.js line 296) for 1, 2, 4, 8, 16, then 30 s.
2. Every answer to any request of the page calls `board.answered()` (api.js line 255; line
   230 for a request sent `once`; line 248 for a paused poll), and `answered()` wakes every
   entry on the board at once (retry.js lines 177-182, through `wake`, lines 108-113). The
   comment at retry.js lines 56-57 states the rule: "since the server has then answered,
   every request still waiting is sent again at once".
3. Inside Onshape's panel the page sends its lines (`POST /api/onshape/lines`, sent `once`)
   at most every `PANEL_LINES_S`, 2 s, whenever it holds a line
   ([onshape/src/open/open-lines.js](../../../../onshape/src/open/open-lines.js), lines 12 and
   107-110).
4. The loop feeds itself: each attempt of the pick adds a `pick_sent` line
   ([onshape/src/onshape-panel.js](../../../../onshape/src/onshape-panel.js), line 123), so
   there is always a line to send within 2 s, its answer wakes the pick, and the pick's next
   attempt adds the next line. The pick is sent again about every 2 s plus the time of one
   attempt, whatever its wait says.
5. It never stops. After 300 s the request is parked for Try again (api.js lines 291-294),
   but `answered()` wakes a parked entry too, which counts as Try again (retry.js lines
   157-160): the request leaves the board and starts its count afresh (api.js lines 293-294,
   `index = 0`). The same holds for the Preview step's resubmission of a plate configuration
   while the slice service stops, which parks on the same board
   ([wizard/src/slicing.js](../../../../wizard/src/slicing.js), lines 488-496).
6. Nothing in the front server adds calls: a `5xx` from Onshape on any call of a pick is
   answered `onshape.unreachable` at once, with no second call
   ([front/src/penguin_front/onshape.py](../../../../front/src/penguin_front/onshape.py),
   lines 360-361; [front/src/penguin_front/picks.py](../../../../front/src/penguin_front/picks.py),
   lines 381-388 and 414-415). Only a `401` makes a call again, once, after renewing the
   tokens; and a part missing from a kept list asks for the list again, once. No existing
   test counts the calls of a pick whose call is answered `5xx`. The only bound on the calls
   a failing pick spends is the front server's limit of 30 picks a user in any minute,
   past which the page's retry is `front.too_many_requests`.

**The test that shows it.** Run on the fake clock against the wizard's fake front server,
with the waits as written, a pick answered `onshape.unreachable` every time:

| Over | With the page's lines answered every 2 s | With no other request |
|---|---|---|
| 120 s | 62 attempts | 8 attempts |
| 300 s | 152 attempts | (parked at 300 s) |
| 600 s | 303 attempts | |
| 1,200 s | 605 attempts | |

The test below fails today (62 attempts where the waits as written give 8). It is not
committed: the wizard's quiet reporter prints a test marked `todo` as "1 failed" with its
trace, though the run passes, which would mislead every later reader of the suite's output.
It belongs in `wizard/tests/` when retrying is changed, with its bound set by the spec.

```js
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createApi } from '../src/api.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer, errorReport, steps } from './fakes/front_server.js';

const S = 1000;

test('a pick failing with onshape.unreachable while the page\'s lines are answered every 2 s is not sent again every 2 s', async () => {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  const api = createApi({ transport: server.transport, clock, version: 'v-page', currentGroup: () => 'g', random: () => 0.5 });
  server.script('POST', '/api/onshape/parts', ...Array.from({ length: 500 }, () => steps.report(errorReport('onshape.unreachable'), { status: 503 })));
  api.post('/api/onshape/parts', { json: {}, expect: 'bytes', timeoutS: 90 });
  // the page's lines, as open-lines.js sends them every 2 s
  const sendLines = () => { api.post('/api/onshape/lines', { json: { lines: [] }, once: true, keepalive: true }); clock.after(2 * S, sendLines); };
  clock.after(2 * S, sendLines);
  await clock.advance(120 * S);
  const attempts = server.made('POST', '/api/onshape/parts').length;
  // the waits as written (1, 2, 4, 8, 16, 30 s) give 8 attempts in 120 s
  assert.ok(attempts <= 8, `${attempts} attempts in 120 s`);
});
```

## Retry loops

"Onshape call" says whether one attempt can spend a call to Onshape's interface, which
counts against the yearly cap.

### The page (wizard and the Onshape integration's browser half)

| Loop | Trigger | Waits as built | Stops? | Onshape call | Meets the rule |
|---|---|---|---|---|---|
| Every request's quiet retry ([wizard/src/api.js](../../../../wizard/src/api.js) lines 207-310, [wizard/src/retry.js](../../../../wizard/src/retry.js)) | No answer, an answer without the version header, or a quiet-retry code: `front.slice_unreachable`, `front.state_bucket_unreachable`, `front.onshape_unreachable` (on `/api/`), `front.too_many_requests`, `front.unexpected`, `front.sign_in_renewing`, `onshape.unreachable`, `onshape.asked_too_often` | 1, 2, 4, 8, 16, then every 30 s, each spread by a tenth; a `Retry-After` longer than the wait is honoured; the last wait shortened to land at 300 s. Every waiting request is sent again at once whenever any request of the page is answered | Parks at 300 s for Try again, but any other answer wakes it and its count starts afresh: no end while the page has other answers | Yes: a pick (`POST /api/onshape/parts`, about 1 to 4 calls an attempt) and `GET /api/me` reading groups again (1 call, the front server allowing 4 a user an hour) | No: a fixed 30 s interval from 31 s; the wake on every answer makes it about every 2 s in Onshape's panel; no end |
| Onshape codes on a pick | As above; the same loop | The same; nothing shorter for a request that spends Onshape calls | As above | Yes | No |
| Pick sent again on a hash difference ([onshape/src/onshape-panel.js](../../../../onshape/src/onshape-panel.js) lines 116-142) | The bytes' SHA-256 differs from the header's | At once, once | After two tries: `wizard.bad_answer` | Yes | Yes (one repeat, then an end) |
| A request made again after the trip by Connect ([wizard/src/api.js](../../../../wizard/src/api.js) lines 257-268) | `front.not_signed_in` inside the panel, the trip ending signed in | After the user's trip; counted afresh | Ends with the trip | As the request | Not a retry of a failure on a timer: user-driven |
| Resubmission while the slice service stops ([wizard/src/slicing.js](../../../../wizard/src/slicing.js) lines 480-501) | `slice.stopping` | The waits of retrying (1 … 30 s), to 300 s | Parks at 300 s on the board, and is woken by any other answer, starting afresh | No | No: as the quiet retry |
| Reopening a progress stream that closes with nothing new ([wizard/src/following.js](../../../../wizard/src/following.js) lines 150-177) | A stream that closes before a final report bringing no new report | 1, 2, 4, 8, 16, then every 30 s; a stream with a new report reopens at once and resets the waits | No end of its own: ends with the job's final report, a refusal or `stop()` | No | Not at its tail: every 30 s for as long as the front server keeps closing streams with nothing new |
| Reopening a progress stream that fails to open, or is silent 45 s ([wizard/src/following.js](../../../../wizard/src/following.js) lines 157-170) | The stream's request fails, or 45 s with nothing | The quiet retry's (first row) | As the first row | No | As the first row |
| A paused printer poll ([wizard/src/api.js](../../../../wizard/src/api.js) lines 242-252) | `429` `delivery.rate_limited` to the page's polling of the printer | The answer's `Retry-After`, else 1 s; then asked again | Only when its caller stops | No | The server sets the wait; no end of its own (it is the poll below) |
| Pairing, Send, cancel, stop-following, unpairing held off ([wizard/src/pairing.js](../../../../wizard/src/pairing.js) lines 89-91 and 165-166, [wizard/src/sending.js](../../../../wizard/src/sending.js) 228-229, [wizard/src/printing.js](../../../../wizard/src/printing.js) 771-775, 838-841, 929-932, 955-958) | A refusal with `Retry-After` | The control is off for the `Retry-After`, else 60 s | Nothing is sent by itself | No | Not a retry: the user acts again |
| Connect's question after the small window closes ([onshape/src/open/connect-trip.js](../../../../onshape/src/open/connect-trip.js)) | The window closed | Asked once; a failure shows `onshape.no_answer` and Connect again | Yes | No | Yes |
| The page's lines ([onshape/src/open/open-lines.js](../../../../onshape/src/open/open-lines.js)) | Lines held | A batch at most every 2 s, sent `once`, never retried | n/a | No | Not a retry; but each answer wakes every waiting request (the cause above) |

### The front server

| Loop | Trigger | Waits as built | Stops? | Onshape call | Meets the rule |
|---|---|---|---|---|---|
| Following a slice job's stream ([front/src/penguin_front/following.py](../../../../front/src/penguin_front/following.py) lines 333-356, `_Waits` lines 55-72) | The slice service's stream closes before a final report, or the slice service does not answer | 1, 2, 4, 8, 16, then every 30 s | When the job is final or unknown, or at the front server's stop; else no end | No | No: fixed 30 s tail, no end |
| Storing a done slice's sliced file ([front/src/penguin_front/following.py](../../../../front/src/penguin_front/following.py) lines 425-442) | A step of storing fails (slice service, state bucket) | 1, 2, 4, 8, 16, then every 30 s | When stored, or at stop; else no end | No | No: as above |
| Writing a lost record ([front/src/penguin_front/following.py](../../../../front/src/penguin_front/following.py) lines 575-603) | The record changed while written | At once, 3 tries, then the storing loop's wait | Yes, into the loop above | No | Yes in itself |
| Collecting at start ([front/src/penguin_front/collecting.py](../../../../front/src/penguin_front/collecting.py) lines 97-111) | `GET /slices` fails at start | 1, 2, 4, 8, 16, then every 30 s | When collected, at stop, or when a newer front server collects; else no end | No | No: fixed 30 s tail, no end |
| The slice client's second try ([front/src/penguin_front/slice_client.py](../../../../front/src/penguin_front/slice_client.py) lines 70-84) | A connection fails, or `slice.stopping`, on a request marked safe twice | At once, on new connections, once | Yes | No | Yes |
| A pick's calls ([front/src/penguin_front/picks.py](../../../../front/src/penguin_front/picks.py)) | `401` from Onshape; a part missing from a kept list | At once, once each | Yes, within the pick's 60 s | Yes | Yes. A `5xx` or `429` is never called again |
| Renewing the tokens ([front/src/penguin_front/token_renewal.py](../../../../front/src/penguin_front/token_renewal.py)) | Expiry near, or a `401` | Once per request | Yes | Yes (the renewal) | Yes |
| The log file's name ([front/src/penguin_front/log.py](../../../../front/src/penguin_front/log.py) lines 238-246) | The name was taken | At once, `NAME_ATTEMPTS` tries | Yes; the lines are kept for the next minute's flush | No | Yes |
| The deploy check's joints ([front/src/penguin_front/deploy_check.py](../../../../front/src/penguin_front/deploy_check.py) lines 370-380) | A joint still broken after a deploy | Every 10 s (`--round-s`) | After 150 s (`--wait-s`) | No (its `onshape` step is one request) | Partly: an end, but a fixed interval. A command run by hand after a deploy |

### Printer delivery: the relay, the connector and `connector.py`

The connector's relay requests are meant never to end while it runs; for it the rule becomes
growing waits up to a ceiling, with no end.

| Loop | Trigger | Waits as built | Stops? | Onshape call | Meets the rule |
|---|---|---|---|---|---|
| Every relay request of the run loop: offer, sync, progress ([delivery/connector/penguin_delivery_connector/run_loop.py](../../../../delivery/connector/penguin_delivery_connector/run_loop.py) lines 567-591) | A relay request fails | 5, 10, 20, 40, then every 60 s, each shortened by up to a quarter; reset on the next success | Never, by design | No | Yes as the connector's rule (growing to a ceiling, no end). Its first wait is 5 s, not 1 s |
| Acknowledging a delivery job's end (run_loop.py lines 1262-1280) | The relay does not take the acknowledgement | 5, 10, 20, 40, then every 60 s, jittered; queued | When taken, or the connector unpaired | No | Yes, as above |
| Download of the sliced file (run_loop.py lines 1717-1782) | A failed download | 5, 10, 20, 40, 60 s, jittered; an answered failure counts toward 3 | After 3 answered failures, or 10 minutes of no answer | No | Yes |
| Upload to the printer (run_loop.py lines 1802-1837) | A failed upload | 5, 10 s, jittered | After 3 attempts | No | Yes |
| The start gate (run_loop.py lines 1849-1880) | The relay does not answer the gate | 5, 10, 20, 40, then every 60 s, jittered | After 10 minutes | No | Yes |
| Telemetry's sending ([delivery/connector/penguin_delivery_connector/telemetry.py](../../../../delivery/connector/penguin_delivery_connector/telemetry.py) lines 630-667) | A send fails | 5, 10, 20, 40, then every 60 s, jittered, never under 10 s; a `429` waits its `Retry-After` | Never, by design (reports beyond the queue are dropped and counted) | No | Yes, as the connector's rule |
| The printer's MQTT connection (the printer library's `paho` client, [printer.py](../../../../delivery/connector/penguin_delivery_connector/printer.py) lines 609-616 read its delay) | The printer's connection drops | `paho`'s own reconnect delay, doubling between its minimum and maximum (believed 1 to 120 s, the library's defaults, not set here) | Never, by design | No | Yes, as the connector's rule |
| Waiting for the config file, or for a pairing ([config.py](../../../../delivery/connector/penguin_delivery_connector/config.py) lines 200-224, [\_\_main\_\_.py](../../../../delivery/connector/penguin_delivery_connector/__main__.py) lines 418-441) | No config or no token yet | Reads a local file every 5 s | When there is one | No | A local poll, not a retry |
| `connector.py` ([delivery/connector/connector.py](../../../../delivery/connector/connector.py)) | Fetching the connector's code at start | No retry: one try (`uv sync`); on a failure it runs the copy it already has, or says why and exits when there is none | Yes | No | Yes |
| The relay | No outbound retry: it answers the connector and holds a sync open (`held_wait_s`) | n/a | n/a | No | n/a |

### The slice service and the deploy commands

| Loop | Trigger | Waits as built | Stops? | Onshape call | Meets the rule |
|---|---|---|---|---|---|
| The slice service | No retry loop: its loops are its sweeps, the memory watchdog and the wait for its lines to be gathered at a stop (bounded 10 s) | n/a | n/a | No | n/a |
| The deploy's wait for Railway ([deploy/penguin_deploy/deploy.py](../../../../deploy/penguin_deploy/deploy.py) lines 92-105) | Waiting for a deployment's final state | Every 10 s (`POLL_S`) | After 1,200 s | No | A poll of a job, bounded; kept at 10 s for Railway's 1,000 requests an hour |
| The walk's submission ([deploy/penguin_deploy/walk.py](../../../../deploy/penguin_deploy/walk.py) lines 450-463) | `503` with a waiting code (the slice service busy or stopping) | Every 5 s (`retry_s`) | After 180 s (`turn_s`) | No | Partly: an end, but a fixed interval |
| The walk's stream reopening (walk.py lines 474-482) | The stream closes before a final report | Every 1 s (`reopen_s`) | At the final report, or the walk's bounds | No | Partly: bounded by the walk, fixed interval |

## Plain polls of healthy things (not retries)

| Poll | Interval | Ends |
|---|---|---|
| The printer's status, the page ([wizard/src/printer.js](../../../../wizard/src/printer.js) lines 66-75) | Every 10 s; every 1 s for 30 s after a pairing | With the page |
| Following a job by asking, after `front.too_many_streams` ([wizard/src/following.js](../../../../wizard/src/following.js) lines 179-191) | Every 2 s (`POLL_S`) | At the job's final report |
| The small sign-in window watched ([onshape/src/open/connect-trip.js](../../../../onshape/src/open/connect-trip.js)) | Every 0.5 s; one question at 180 s with it still open | When it closes |
| The page's lines ([onshape/src/open/open-lines.js](../../../../onshape/src/open/open-lines.js)) | At most every 2 s while lines are held | With the page |
| The front server's sweeps, log flush, gathering and newest-server rounds ([every.py](../../../../front/src/penguin_front/every.py), [log.py](../../../../front/src/penguin_front/log.py), [newest.py](../../../../front/src/penguin_front/newest.py)) | Their intervals | At stop |
| The connector's ticks, syncs, pairing offer, start poll and wait for a free printer ([run_loop.py](../../../../delivery/connector/penguin_delivery_connector/run_loop.py)) | Tick 1 s; sync 1 s while taking a job, 10 s while printing; offer every 6 s; start poll 2 s; free printer every 5 s up to 10 minutes | At stop, or their bounds |

## For the spec

What the audit leaves for the owner's retrying spec to settle, each with what the code does
today:

- **Waking waiting requests on another request's answer** (the cause). Today every waiting
  and every parked request is woken by every answer, which makes the page's retry linear
  inside Onshape's panel and endless. Its purpose is a request that fell in the gap of a
  deploy; a request answered with an error report gains nothing from it.
- **The 30 s ceiling.** The page's quiet retry, the page's stream reopening and three loops
  of the front server (following, storing, collecting) all share "1, 2, 4, 8, 16, then every
  30 s", with no end in the front server's three and none in the page's while answers keep
  arriving.
- **Requests that spend Onshape calls.** A pick and `GET /api/me` reading groups are retried
  on the same 300 s as any request; the only bound on a pick's calls today is the front
  server's 30 picks a user a minute.
- **Loops meant never to end:** the connector's relay requests, its telemetry and the
  printer's connection, at 5 s doubling to 60 s (the printer's at the library's defaults).
  The page's own polls (the printer's status, the window watched) are polls, not retries.
- **Fixed intervals with an end** in commands run by hand: the deploy check's joints (10 s
  for 150 s), the walk's submission (5 s for 180 s) and stream reopening (1 s).
