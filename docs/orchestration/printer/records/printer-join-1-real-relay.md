# Batch printer-join-1-real-relay: the real relay inside the front server

Built Sat 2026-11-28 (Pacific time) on the branch `printer/printer-join-1-real-relay`: item
10 of [the front server's phase 5 list](../../../../front/README-details.md#phase-5-the-printer),
the front server made with printer delivery's real relay, the joined suite with the real
daemon and the simulated printer, and the review of the seam,
[seam-front-relay.md](../seam-front-relay.md). Read first:
[the contracts' design record](../../phase-2/records/printer-0-contracts-and-telemetry-design.md),
[the gaps](../contract-gaps.md) and [the phase 2 seam](../../phase-2/seam-front-slice.md).

What was built:

1. **Item 10.** The front server's command passes `penguin_delivery_relay` (a path
   dependency of `front/`); `front/tests/test_real_relay.py` holds the real relay in the
   front server's fast suite: the relay's own `store_tests`, every one, on `RelayStore`; a
   walk through the application from a daemon's offer to a finished print, the fetch being
   the sliced file's bytes; the two exceptions; the watch for secrets; a held sync answered
   at the stop; fifty held syncs beside forty progress streams with short requests
   answered. The stop now answers held syncs before it closes any connection.
2. **The seam reviewed,** call by call: [seam-front-relay.md](../seam-front-relay.md). The
   stand-in corrected where it answered unlike the real relay: it gives reports inside
   `subscribe` and holds a daemon's request until its stop.
3. **The joined suite,** `together/tests/test_printer.py` and `together/joined/printer.py`:
   seventeen tests, every one listed in [The printer on one machine](../../../../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer).
4. **The fixes:** the front server's stop (mismatch 1 of the seam), the contract's words on
   a send while a print is starting (mismatch 3), the fast suite's guard for secrets
   (mismatch 4), the simulated printer's `--keep-files`.
5. **Running it by hand:** the section beside "Running phase 2 on one machine", its commands
   run as written but for the ports (below).

### The review of pull request #73, and what was done

Fixed (decisions 16 to 22): the refusals test holds `delivery.job_in_flight` exactly, and
produces `delivery.printer_unreachable`, `delivery.daemon_never_reported`,
`delivery.printer_state_unrecognised` and `delivery.printer_paused` too; the record and the
seam's record say which refusals are produced; the stop's waits share one deadline of
`PENGUIN_FRONT_STOP_S`, tested with a short one, and what lies outside it is a target
missed; the guide's 107 threads say why, as decision 12 does; the stop waits for daemons'
connections only, queued requests among them; `DAEMON_ANSWERS_S` is in the details' table;
`test_relay_start.py` uses `BACKSTOP_S`; `--keep-files` keeps a file sent again; the
backstop's line leaves out the download's secret; the status not known after a restart and
the real relay's `429` with `Retry-After` are tested. Minor finding 1 is answered by
decision 18 (the wait kept, the large fetch tested, waitress's part said). Declined: minor
finding 10, the commands by hand on their documented ports: the machine's rules keep ports
8600, 8610 and 8640 for other agents, and the run on other ports is recorded below as it
was.

### The second review of pull request #73, and what was done

Fixed (decisions 23 to 26): blocking 1, the joined test of a cancel while sending now holds
exactly `202`, a body of `printer-cancel-marked.json`'s shape saying `cancel_requested`, a
report on the stream saying it before the final `cancelled`, and no `cancel_requested` on the
final; seen failing (`assert 200 == 202`) with the reviewer's mutation of `Relay.cancel`
(`if True:`), passing without it. Blocking 2, the seam's record's mismatch 1 and this
record's mismatch 1 now state the stop as decisions 16 and 17 built it. Minor 1, the
backstop's line hides a download however its target is spelt. Minor 3, the joined tests of
an unrecognised state and of a paused printer compare the message too. Minor 4, a fast test
with the real relay cancels a job its daemon holds (`202`, then `cancelled`), seen failing
under the same mutation. Minor 5, a fast test pipelines a page's request and a daemon's in
one write, which kills the `all()` mutation of the connection's mark. Declined: minor 2
(decision 26 says why).

### The third review of pull request #73, and what was done

Fixed: blocking 1, the seam's record now says the joined suite compares seven of the relay's
codes word for word and names them. Blocking 2, "Targets missed" now lists the second
review's three tests that passed at their first run. Minor 1, `logged_path`'s arm decoding
the target by hand is dropped, since `PATH_INFO` covers it (decision 25). Minor 2, the web
server's large-body `error` line hides a download's secret (decision 27), test first.
Minor 3 asked for no change: decision 23 stands.

## Mismatches between the two sides

Each is told in full in [the seam's record](../seam-front-relay.md#mismatches).

1. **A stop lost the held syncs' answers.** The front server departed from the contract: it
   closed every connection before `relay.stop()`. Fixed in `front/src/penguin_front/server.py`
   (its own loop, the relay stopped first, then the answers on the connections marked
   `daemon`, their queued requests among them, sent for at most 5 s or what is left of the
   stop's one deadline of `PENGUIN_FRONT_STOP_S`, decisions 16 and 17); seen failing
   first as `RemoteProtocolError: Server disconnected without sending a response`.
2. **A listener called inside `subscribe`.** The real relay does it; the stand-in never did,
   so the front server's handling was untested. The stand-in now can; two tests.
3. **`delivery.printer_busy` or `delivery.job_in_flight` while a print is starting.** The
   contract's words allowed two readings; the relay reads "printing" as the printer's own
   report, the wizard's fakes as the printer object's `state`. The contract now states the
   relay's reading; the wizard's fakes are left to the next batch.
4. **The watch for secrets knew only the stand-in's codes and tokens.** Fixed in
   `front/tests/conftest.py`.
5. **The command made no relay.** Item 10 itself; fixed in `front/src/penguin_front/__main__.py`.

## Decisions made

1. **How the front server depends on the relay.** The contract says "a path dependency of
   its own project". Chosen: `penguin-delivery-relay` from `../delivery/relay`, editable,
   in `front/pyproject.toml`, imported only in `__main__`, so the rest of the front server
   still takes the package it is handed. Reason: the stand-in stays usable everywhere else.
   To overrule: a hosted build that copies only `front/` needs the relay vendored or
   published instead; that is phase 3's.
2. **Where the stop answers the held syncs.** The contract: `stop()` "before it stops taking
   requests", answers "without waiting for the answers to be written"; silent on how long
   the front server then waits for them to be sent. Chosen: the front server runs waitress's
   loop itself, so a stop leaves the connections open; `relay.stop()` first, then only the
   listening socket is closed, then the loop runs until no `/printer/` request is in flight
   and no connection that carried a daemon's request has a request queued or an answer in
   its buffer (decision 17), for at most `DAEMON_ANSWERS_S`, 5 s (*proposed*), or what is
   left of the stop's own bound (decision 16); past it the line `stop_daemon_answers_cut`.
   Reason: fifty held syncs were sent in well under a second, and a fetch in flight gets a
   few seconds to finish. To overrule: change the figure, or phase 3's finishing of work in
   flight may replace the wait with its own.
3. **The second user.** The task allowed saying how the development identity gives one, or
   adding what the front server's guide allows for tests; the guide allows nothing and the
   development identity is one user. Chosen: the joined suite has the front server's own code
   seal a cookie for `second-user` of the development group with the cookie key the suite
   gave it (`together/joined/seal_cookie.py`, run with the front server's Python, the key on
   standard input). Nothing was added to the front server. Reason: the front server reads the
   cookie as its own, as its fast suite's cookies are. To overrule: a second development
   identity in the front server, which its guide would have to allow.
4. **An expired sliced file in the joined suite.** The two hours are a real timer across
   processes. Chosen: the sliced file is removed from the state folder while its record says
   `stored`, as the backstop removes one, and the send answers `410`
   `front.sliced_file_expired`, the same answer. To overrule: a setting of the two hours for
   tests, which the front server does not have.
5. **A print gone quiet in the joined suite.** "Gone quiet" is 40 s without fresh word, or
   at once when the daemon reports the printer unreachable during the print. Chosen: the
   simulated printer is stopped mid-print, so the print is stale at once. Reason: no wait of
   40 s. To overrule: a test of the 40 s needs a wait the suite does not make.
6. **The three moments of a delivery job for the front server's restart.** The task names
   three moments without saying which. Chosen: waiting for its daemon (the daemon switched
   off before the send), printing (the stage `printing` on the stream), and after it ended
   (its final report given again). Reason: they are the three rows' cases the relay's
   records must carry: collection from the record, a print going on, the final report.
   `sending`'s short moments on one machine end within a second and cannot be caught by an
   event.
7. **Which reading of "the printer is printing".** See the mismatch above: the relay's, the
   printer's own report, because step 4 of the send names rules 9 and 10 of `state` and the
   busy sentence names the report's file and percent. The contract's words were changed; the
   relay unchanged. To overrule: make the relay refuse `delivery.printer_busy` whenever the
   printer object reads `heating` or `printing`, and change the contract's paragraph back.
8. **The simulated printer keeps what it receives.** To compare the printer's file with the
   sliced file across processes, the simulator needed to show the bytes. Chosen: `python -m
   simulator --keep-files DIR`, a few lines in `delivery/simulator/__main__.py`, tested in its
   own suite. To overrule: compare sizes and the SHA-256 the daemon checks instead.
9. **The relay key in the joined suite.** Chosen: the suite gives the front server
   `PENGUIN_RELAY_SECRET_KEY` as it gives its cookie key, so a restart keeps the daemon's
   token; the test of a replaced key moves it to `PENGUIN_RELAY_SECRET_KEY_PREVIOUS`.
10. **How the daemon is stopped.** It takes Ctrl-C and nothing else on purpose. Chosen:
    `SIGINT`, as a person stops it.
11. **The speed of the simulated printer.** Chosen: a status document every 0.5 s, 2 or 3 s
    in the tests that must catch the print while it runs.
12. **The threads of the test of fifty beside forty.** Chosen: 107, the guide's reasoning
    for the forty (ten followings, seven spare) plus the fifty held syncs. The guide's sum of
    100 assumes three followings, which the slice service allows; the test's ten users make
    ten. The guide now says so.
13. **The stand-in's two new behaviours** (`during_subscribe`, `hold_daemon_requests`) are
    test controls, off by default, so no earlier test changed.
14. **The watch also notes the download addresses** the real relay makes, which the contract
    names as a secret of the log; the stand-in made none.
15. **The joined suite's time limit.** `make -C together test` took 820 s with the printer's
    tests in it (52 passed), close to its limit of 900 s on pytest's process. Chosen:
    `RUN_LIMIT_S` 1800 in `together/Makefile`. To overrule: split the printer's tests into
    a target of their own.

The review's fixes (Sun 2026-11-29) decided these:

16. **One deadline for the whole stop.** The details called `PENGUIN_FRONT_STOP_S` "its own
    bound on the stop", yet each wait was bounded by it on its own, so a stop could take
    the bound twice over plus the relay's stop. Chosen: `server.StopDeadline`, counted from
    the stop's beginning; the daemons' answers' wait gets `DAEMON_ANSWERS_S` or what is
    left, the storings' wait `FINISH_STORING_S` or what is left after that, none once it has
    passed. The relay's `stop()` takes no argument in the contract, so its time comes off the
    waits after it and is never cut; with waitress's own shutdown (up to 5 s for its request
    threads) the stop can still run up to about 15 s past the bound (Targets missed). To
    overrule: give the contract's `stop()` a bound, or cut the relay's thread's join in the
    relay.
17. **Which connections the stop waits for.** The wait looked at every connection's buffer,
    so a page reading its stream slowly held the stop for the full 5 s and then wrote
    `stop_daemon_answers_cut` with `in_flight` 0; and a daemon's request queued in waitress's
    task queue but not yet started was not counted. Chosen: the web server's connection marks
    itself `daemon` when a request under `/printer/` arrives on it, and the stop waits only
    for such connections' queued requests and unsent answers, beside `InFlight.count_apart`
    (`server.daemon_answers_waiting`). The mark reads the path waitress decoded, so a page's
    `/printer%2F…` request (refused by the routing) marks its connection too: that costs only
    a wait, never a cut. To overrule: mark from the routing's own reading of the target.
18. **Whether the daemons' answers' wait is needed.** The review found that removing it fails
    only the cut-line test. Checked: a new test fetches a 41,943,040-byte sliced file whose
    fetch is under way at the stop, and it arrives whole with the wait removed too, because
    waitress's request threads send their own answers and its shutdown waits up to 5 s for
    them. Kept: the wait gives the order (the daemons' answers before the pages' streams end
    and before the shutdown drops queued requests), its own bound inside the stop's deadline
    and its line; the test holds the outcome whichever part gives it, and the details say so.
    To overrule: remove the wait and its line, and rely on waitress's shutdown.
19. **The backstop's line and the download's secret.** `daemon_routes`'s backstop `500`
    wrote the request's path, which for a fetch holds the download's secret. Chosen: a path
    under `/printer/download/` is written as `/printer/download/…` (`logged_path`).
20. **The refusals the joined suite produces.** The review asked for each refusal that can
    be produced. Chosen: `delivery.job_in_flight` deterministically with the daemon switched
    off after its sync (the review's recipe), `delivery.printer_unreachable` with the
    simulated printer switched off while idle, `delivery.daemon_never_reported` with the
    daemon off and the front server restarted, and, found while doing so, the scenarios
    `no_main_state` (`delivery.printer_state_unrecognised`) and `pause_resume`
    (`delivery.printer_paused`, each status document held 12 s so that a sync, 10 s apart
    while a print runs, carries the pause). The two left are in Not done.
21. **The simulated printer's `--keep-files` and a file sent again.** It kept the first
    bytes of a name. Chosen: a name is written again whenever its bytes are a new object
    (`simulator.__main__.newly_received`), so the kept file is the last received.
22. **The row's "status not known until the daemon's next sync" (the review's minor
    finding 8): in the fast suite, not the joined one.** In the joined suite the daemon's
    next sync comes within seconds of the restart and no event comes before it, so a test
    would race it; holding the daemon off would test another row (a restart while the daemon
    is off, which the refusals test now runs). Chosen: the front server with the real relay,
    in its fast suite, a print running at `printing`, the relay stopped and a second front
    server started on the same state folder and relay key: `GET /api/printer` reads
    `not_heard_from` with `current` naming the print, and `printing` again after the daemon's
    next sync (`test_after_a_restart_a_running_prints_status_is_not_known_until_the_daemons_next_sync`).
    To overrule: a daemon command that pauses its syncs, for a joined test.

The second review's fixes (Sun 2026-11-29) decided these:

23. **What the joined cancel holds of the marked report.** The contract gives the `202`'s
    body as `{"progress": <its latest report>}` with `cancel_requested`. Chosen: the body's
    keys are the example's, the report names the delivery job, reads `running` and says
    `cancel_requested` true; the stream carries a report saying so before the final, and the
    final `cancelled` no longer says it. The report's other fields (its stage while the
    printer refuses each upload) are this run's and are not compared. To overrule: a fixed
    stage in the scenario `upload_refused`, compared with the example's `uploading`.
24. **The paused message.** It names the paused print's file, which is this run's. Chosen:
    the example's sentence with its name taken out is matched whole, and the name is checked
    to carry no delivery job's suffix (`-j…`), as the relay strips it. The unrecognised
    state's sentences hold nothing of the run and are compared word for word.
25. **Which spellings of a download the backstop's line hides.** The routing sends a target
    to the relay when it begins `/printer/` as sent, and the relay routes on the decoded
    `PATH_INFO`, so `/printer/%64ownload/…`, `/printer/download%2F…` and
    `/printer//download/…` could all reach its download route. Chosen: `logged_path` hides
    the rest of the path when the target as sent or the decoded `PATH_INFO`, each with its
    runs of slashes made one, begins `/printer/download/`; the three spellings each have a
    test. The third review found a third arm, the target decoded by hand, the same as
    `PATH_INFO` under waitress and the test client (both decode `%2F` too), so it was
    dropped. To overrule: refuse such targets in the routing instead.
26. **A client that never reads a `/printer/` answer can hold the stop (the second review's
    minor 2), declined.** Any client, daemon or not, can send a request under `/printer/` and
    leave its answer unread, and the stop then waits for that connection's buffer for the
    full `DAEMON_ANSWERS_S`, 5 s, or what is left of `PENGUIN_FRONT_STOP_S`, and writes
    `stop_daemon_answers_cut`. Decision 17 names only the `%2F` spelling; the same holds for
    any such request. Not changed: the wait is bounded inside the stop's one deadline, so the
    cost is at most 5 s of one stop and never a lost answer; telling a daemon from another
    client at the connection needs the relay's check of its token, which the web server's
    connection does not make, and the relay answers an unknown token at once, so the only
    held buffer is one the client chose not to read. To overrule: mark a connection a
    daemon's only once the relay has accepted a token on it, which needs a word from the
    relay's answer (a header) that the contract does not have.
27. **The web server's refusal of a large body writes the download's path through the same
    rule (the third review's minor 2).** `RefusingTask.execute` in `server.py` wrote
    `path[:200]`, so a `/printer/download/<id>/<secret>` request stating a body of
    `MAX_BODY_BYTES` or more put the secret in the log; only someone holding the secret could
    cause it, and it was on `main` since 51418f3. The documents say no line holds the
    secret (contracts/relay-caller.md) and are silent on this line. Chosen: the line's path
    is `logged_path({"PATH_INFO": path})`, waitress's decoded path, so it is hidden like the
    backstop's; a test over HTTP, written first and seen failing with the secret in the
    line, holds it for the plain and the `%64ownload` spellings. To overrule: nothing short
    of deciding the secret may be logged.

## Targets missed

- **A test written first and seen to fail:** the simulated printer's `--keep-files` was
  written before its assertion was added; the relay's `store_tests` on the front server's
  store and two other tests of the real relay (the `404` and `503` of its exceptions) passed
  at their first run, since the code they hold was already right. Of the review's fixes:
  the joined tests of `delivery.printer_unreachable`, `delivery.daemon_never_reported`,
  `delivery.printer_state_unrecognised` and `delivery.printer_paused`, the real relay's
  `429` through the front server, the status not known after a restart and the large fetch
  at the stop passed at their first run (the code was right; the `429` test was seen to
  fail with the relay's headers dropped by hand in `printer.py`, then restored); the test of
  `newly_received` was written before the fix but not run between them. Of the second
  review's fixes, three passed at their first run because they guard code that was already
  right, and were seen failing only under a mutation: the fast test of a cancel of a job the
  real relay's daemon holds (`test_a_cancel_of_a_job_the_real_relays_daemon_holds_is_202_then_cancelled`,
  failing under `if True:` in `Relay.cancel`); the pipelined connection's mark
  (`test_a_connection_whose_daemons_request_follows_a_pages_in_one_read_is_marked`, failing
  under `all()` in place of the `any()` the code already used); and the joined comparisons of
  the unrecognised state's message and the paused printer's message in
  `together/tests/test_printer.py`, which hold relay sentences that did not change.
- **The stop's own bound is not the whole stop's.** `PENGUIN_FRONT_STOP_S` now bounds the
  front server's own waits as one deadline, but the relay's `stop()` (no bound in the
  contract; its thread's join up to `STOP_CEILING_S`, 10 s) and waitress's shutdown (up to
  5 s for its request threads) are outside it: a stop can run up to about 15 s past the
  bound. The details say to set the bound at least 15 s below Railway's.
- **The restart row "a daemon had gone silent just before the restart"** is not run in the
  joined suite: its figure is two minutes of the relay's real timer (`online_s`, 120 s), and
  no line marks the moment, so the test would wait a duration. Its front server's half is
  tested against the stand-in and the relay's half in printer delivery's suite.
- **The joined printer tests take 30 to 98 s each,** most of it the daemon's thirty seconds
  between offers of its pairing code; the slowest, the replaced key, 88 s; a daemon
  switched off and on, 98 s on a loaded machine. The whole of `make -C together test` took
  820 s (13 min 40 s), 52 tests, before the review. After it the printer file holds
  seventeen tests and took 883 s (14 min 43 s) on Sun 2026-11-29: the refusals test 93 s,
  the paused printer 51 s (its 12 s status documents, a real timer of the simulated
  printer's), the unrecognised state 32 s. The whole suite was not run again; at about
  1,000 s it stays inside `RUN_LIMIT_S` of 1,800 s.
- **Running it by hand** was done on ports above 20000 (the front server on 23418, the
  simulated printer on 23419 and 23420) rather than the documented defaults, which the
  machine's rules keep for other agents, and without a slice service: pairing and the
  printer's status were run by hand; the slicing, sending and printing are run in the
  joined suite.

## Not done

- **The wizard's two fakes** still answer `delivery.printer_busy` while the printer object
  reads `printing` before the printer's own report shows it (mismatch 3): `wizard/` is the
  next batch's, which joins the wizard in Chromium.
- **Two refusals of a send are not produced across the real processes:**
  `delivery.daemon_silent`, which needs two minutes of the relay's real timer (`online_s`,
  120 s), a wait the suite does not make; and `delivery.no_printer_status`, which needs a
  daemon that syncs without any printer status, which the daemon's `run` never does (before
  it reaches its printer it syncs `unreachable`). The front server's answer to each is held
  against the stand-in's example files, and the relay's own suite produces both. Every
  other refusal of a send is produced in the joined suite (the seam's record, "What only a
  stand-in still exercises"). Of the `429`s, only the status requests' one passes through
  the real relay, in the fast suite.
- **A state bucket that fails mid-walk** under the real relay is tried in the front
  server's fast suite on the first call only.
- **The front server's memory with fifty held syncs on the hosted service** is phase 3's.

## For the owner to look at

The seam's record: [seam-front-relay.md](../seam-front-relay.md).

The joined printer tests (about fifteen minutes), from the repository's root:

```
make -C together install
together/.venv/bin/python -m pytest -c together/pyproject.toml --rootdir=together -p no:randomly together/tests/test_printer.py
```

The printer by hand, as [The printer on one machine](../../../../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer)
gives it, each in its own terminal from the repository's root:

```
make -C delivery install
uv run --project slice python -m penguin_slice serve --work /var/tmp/penguin-slice
make -C wizard build
PENGUIN_DEV_IDENTITY=1 PENGUIN_RELAY_SECRET_KEY=$(openssl rand -hex 32) uv run --project front python -m penguin_front serve
uv run --directory delivery python -m simulator --scenario whole_print
uv run --directory delivery python -m penguin_delivery_daemon pair --home /var/tmp/penguin-daemon --backend http://127.0.0.1:8600 --dev --printer-ports 18883,18990
uv run --directory delivery python -m penguin_delivery_daemon run --home /var/tmp/penguin-daemon
```

Answer `pair` with `127.0.0.1`, `SIM00H2S0001` and `12345678`; type the code it shows in the
wizard's printer details at `http://127.0.0.1:8600/`; within thirty seconds the daemon says
`paired with the relay` and the printer-status icon reads Free; slice a plate and send it.

What was run by hand here, on other ports (the front server without a slice service):

```
PENGUIN_DEV_IDENTITY=1 PENGUIN_RELAY_SECRET_KEY=$(openssl rand -hex 32) PENGUIN_SLICE_URL=http://127.0.0.1:23417 PENGUIN_BASE_URL=http://127.0.0.1:23418 PENGUIN_STATE_DIR=<scratch>/state PENGUIN_LOG_DIR=<scratch>/log uv run --project front python -m penguin_front serve --port 23418
uv run --directory delivery python -m simulator --scenario whole_print --mqtt-port 23419 --ftps-port 23420
printf '127.0.0.1\nSIM00H2S0001\n12345678\n' | uv run --directory delivery python -m penguin_delivery_daemon pair --home <scratch>/daemon --backend http://127.0.0.1:23418 --dev --printer-ports 23419,23420
uv run --directory delivery python -m penguin_delivery_daemon run --home <scratch>/daemon
curl -s -c <scratch>/jar -o /dev/null http://127.0.0.1:23418/signin
curl -s -b <scratch>/jar -H 'X-PenguinSlicer-Group: dev-group' -H 'X-PenguinSlicer-Wizard: 1' -H 'Content-Type: application/json' -d '{"code": "9JCT-55VC"}' http://127.0.0.1:23418/api/printer/pairing
curl -s -b <scratch>/jar -H 'X-PenguinSlicer-Group: dev-group' http://127.0.0.1:23418/api/printer
```

The pairing answered `201` with `not_heard_from` and `awaiting_daemon`; thirty seconds later
the daemon said `paired with the relay` and `GET /api/printer` read `free`, `pairing`
`complete`; each process stopped on Ctrl-C (`SIGTERM` for the front server), the front
server with its `relay_stopped` and `stop` lines.
