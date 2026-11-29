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
   fifteen tests, every one listed in [The printer on one machine](../../../../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer).
4. **The fixes:** the front server's stop (mismatch 1 of the seam), the contract's words on
   a send while a print is starting (mismatch 3), the fast suite's guard for secrets
   (mismatch 4), the simulated printer's `--keep-files`.
5. **Running it by hand:** the section beside "Running phase 2 on one machine", its commands
   run as written but for the ports (below).

## Mismatches between the two sides

Each is told in full in [the seam's record](../seam-front-relay.md#mismatches).

1. **A stop lost the held syncs' answers.** The front server departed from the contract: it
   closed every connection before `relay.stop()`. Fixed in `front/src/penguin_front/server.py`
   (its own loop, the relay stopped first, the answers sent for at most 5 s); seen failing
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
   and no answer waits in a buffer, for at most `DAEMON_ANSWERS_S`, 5 s (*proposed*), or the
   stop's own bound when shorter; past it the line `stop_daemon_answers_cut`. Reason: fifty
   held syncs were sent in well under a second, and a fetch in flight gets a few seconds to
   finish. To overrule: change the figure, or phase 3's finishing of work in flight may
   replace the wait with its own.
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

## Targets missed

- **A test written first and seen to fail:** the simulated printer's `--keep-files` was
  written before its assertion was added; the relay's `store_tests` on the front server's
  store and two other tests of the real relay (the `404` and `503` of its exceptions) passed
  at their first run, since the code they hold was already right.
- **The restart row "a daemon had gone silent just before the restart"** is not run in the
  joined suite: its figure is two minutes of the relay's real timer (`online_s`, 120 s), and
  no line marks the moment, so the test would wait a duration. Its front server's half is
  tested against the stand-in and the relay's half in printer delivery's suite.
- **The joined printer tests take 30 to 98 s each, about twelve minutes for the fifteen,**
  most of it the daemon's thirty seconds between offers of its pairing code; the slowest,
  the replaced key, 88 s; a daemon switched off and on, 98 s on a loaded machine. The whole
  of `make -C together test` took 820 s (13 min 40 s), 52 tests.
- **Running it by hand** was done on ports above 20000 (the front server on 23418, the
  simulated printer on 23419 and 23420) rather than the documented defaults, which the
  machine's rules keep for other agents, and without a slice service: pairing and the
  printer's status were run by hand; the slicing, sending and printing are run in the
  joined suite.

## Not done

- **The wizard's two fakes** still answer `delivery.printer_busy` while the printer object
  reads `printing` before the printer's own report shows it (mismatch 3): `wizard/` is the
  next batch's, which joins the wizard in Chromium.
- **The relay's rarer refusals across the real processes** (`delivery.daemon_silent` after
  two minutes, `delivery.no_printer_status`, `delivery.printer_unreachable` and
  `delivery.printer_state_unrecognised` at a send, `delivery.printer_paused`, every `429`)
  are not produced in the joined suite; the fast suites hold each, the front server's
  against the stand-in's example files and the relay's in its own suite. The two-minute
  ones need a real wait; the others need a scenario timed against a send, left for a later
  batch.
- **A state bucket that fails mid-walk** under the real relay is tried in the front
  server's fast suite on the first call only.
- **The front server's memory with fifty held syncs on the hosted service** is phase 3's.

## For the owner to look at

The seam's record: [seam-front-relay.md](../seam-front-relay.md).

The joined printer tests (about twelve minutes), from the repository's root:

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
