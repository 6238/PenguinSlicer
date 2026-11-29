# Record: delivery-6-telemetry-words-whole

Batch delivery-6-telemetry-words-whole, built on Sat 2026-11-28, branch
`printer/delivery-6-telemetry-words-whole`. It builds items 15 and 16 of the phase 5 list in
[printer delivery's details](../../../../delivery/README-details.md#by-phase), then reads
printer delivery as a whole:

15. daemon telemetry, on both halves;
16. the words of printer delivery's sentences, the daemon's screen and its names, without
    "student", "mentor" or "team".

Their text is now in the body of the details file, under
[Daemon telemetry and the words in phase 5](../../../../delivery/README-details.md#daemon-telemetry-and-the-words-in-phase-5),
and the guide says they are built in
[The log, and daemon telemetry](../../../../delivery/README.md#the-log-and-daemon-telemetry),
[Daemon telemetry](../../../../delivery/README.md#daemon-telemetry) and
[What is built and what is not](../../../../delivery/README.md#what-is-built-and-what-is-not).
Item 17, the session at the H2S, stays unbuilt.

The code: `delivery/relay/penguin_delivery_relay/telemetry.py` (new: the relay's table of
events, `Intake` with its keys and counts), `daemon_app.py` (the route), `contract.py`
(ten fields of `RelaySettings`), `service.py` (`Relay.telemetry`, `log_fields`, the round);
`delivery/daemon/penguin_delivery_daemon/telemetry.py` (new: the daemon's table, `clean`,
`fit`, `Telemetry`, `PrinterWatch`, `RelayWatch`, `LoopWatch`, the marker of a run),
`relay_client.py` (`telemetry`), `printer.py` (the printer library's connection hooks handed
to `on_connection`), `run_loop.py` (each report noted where it happens, the send at each
tick), `__main__.py` (`run` makes the telemetry, notes its start and stop, writes the marker),
`paths.py` (`running`); and for the words, `caller.py`, `routes.py`, `relay.py`,
`deliveries.py`, `app.py`, `errors.py` and the together run. The new tests are
`relay/tests/test_relay_telemetry.py`, `daemon/tests/test_daemon_telemetry.py`,
`tests/test_telemetry_together.py` and `tests/test_words.py`, with tests added to
`daemon/tests/test_daemon_cli.py`, `daemon/tests/upstream/test_upstream_printer_library.py`
and `tests/test_secret_guard.py`; the guard `tests/secret_guard.py` now also searches every
telemetry report and every line on the daemon's screen. The fixture files are in
`delivery/relay/tests/fixtures/telemetry/` (`events.json`, `exchanges.json`,
`scripted-run.json`). `relay/tests/test_relay_two_teams.py` is renamed
`test_relay_two_groups.py`.

## Decisions made

1. **The daemon sends its telemetry from the run loop, at the start of each tick, not from a
   thread of its own.** The details left the choice to the builder ("a thread of its own (or
   is sent by the loop between syncs, the builder's choice)"). The loop already runs once a
   second and the held sync already waits on its own thread, so a report is never delayed by
   a held sync; one thread fewer means no new race with the job thread. The telemetry
   request does not count as the tick's "one network thing": it goes first and the tick goes
   on, so a sync is delayed at most by the telemetry request's ten-second time limit, which
   only a relay that does not answer reaches. To overrule: a thread of its own calling
   `Telemetry.send_due` every second; nothing else changes.
2. **The marker of a run holds `running` or `stopped`, and is never removed.** The details
   said "written at start and removed at a clean stop", which cannot tell `first` from
   `clean`: both find no file. Keeping the file with `stopped` in it gives the three answers
   the table names. To overrule: remove the file at a stop and report `clean` for a missing
   marker, losing `first`.
3. **`reports_dropped` is noted in its turn, after the reports noted before it, and not at
   the head of the next request.** The details said "the next request begins with a
   `reports_dropped`"; a request's reports must be in rising `n`, and the relay forgets
   every `n` up to `accepted_through`, so a report put first with a higher `n` would either
   be refused (`400`) or make the relay skip the reports before it. The daemon notes it when
   it next sends, with the count and the time of the first drop; noting it in a full memory
   drops one more, said in the next. To overrule: reserve an `n` for it at the first drop
   (a report noted out of time), which the relay's rule of rising `n` then has to allow.
4. **A token that verifies but names another daemon than the body's is `401 repair`.** The
   details named the case ("names the body's `daemon`") but not its answer. `401` sends the
   daemon on unproven, which is what a daemon whose own id and token disagree should do; a
   `400` would make it drop its reports. To overrule: answer `400` in `daemon_app.py`.
5. **Telemetry is not refused for a daemon below `oldest_daemon_version`; plain HTTP outside
   `dev` is refused as on every daemon route.** The documents are silent. An outdated daemon
   is exactly the one whose reports say why it fails. To overrule: call `outdated_refused`
   in the route.
6. **The rate limit is counted before the token is proven**, on the daemon id when the token
   verifies and names the body's daemon, else on the address, as the other daemon routes
   count before they check. A request whose token fails is answered `401` or `403` after
   it is counted. To overrule: count after the check, which lets a stranger with forged
   tokens make the relay verify signatures without limit.
7. **The minute's counts are the rate limiter's fixed windows.** The details spoke of "a
   sliding window that counts seven"; the relay's limiter is a fixed window for every limit,
   and twelve a minute leaves the same room (an honest daemon makes at most seven in any
   window). To overrule: a sliding window in `limits.py`, for every limit at once.
8. **An address's day full and the whole relay's day full each write `telemetry_day_full`,
   told apart by a field `scope` (`daemon`, `address`, `relay`), with `daemon` `null` but for
   `daemon`, and `day`.** The details named only the daemon's and the whole relay's lines;
   an address's day drops reports too, and saying so costs one line a day. No address is
   written in a line. The line is written at the relay's next round after midnight UTC or
   its next telemetry request. To overrule: drop the `address` scope, and its drops are
   silent.
9. **The whole relay's 300 unverified reports a minute works as the address's 30 do**: the
   request's `accepted_through` stops before the report past it, and the daemon sends the
   rest later, and the address's count of that report is given back. The details said "the
   whole relay stops at 300 a minute" without saying how. To overrule: take and drop past
   300, as past the day's figure.
10. **An event a daemon with no token may not send is taken and dropped, and not counted in
    `telemetry_unknown`.** The details said it "is dropped"; it is not unknown. The daemon
    sends every report it holds whatever its token, since a daemon with no token holds a
    delivery job's reports only in the moment after it was refused. To overrule: count it
    in `telemetry_unknown`, or keep such reports on the daemon until it has a token.
11. **A word of a field's fixed set that is not in the set is written `other` when the set
    has it, else the field is dropped; a value of the wrong kind is dropped; a number past
    10¹² is dropped.** The details said only "a number kept only when plain and finite". To
    overrule: the field kinds in `relay/telemetry.py`'s `EVENTS`.
12. **The relay writes `<code>` where it removes a pairing code, matching dash or space, in
    either case.** The details said "removes" in the display form. To overrule:
    `PAIRING_CODE_RE` and `REMOVED_CODE`.
13. **The daemon's cleaning also removes its downloads folder and the system's temporary
    folder (as `<folder>`) and any token the relay refused, besides the three secrets and
    the two homes.** "A path on the daemon's computer" is broader than the two homes the
    details named; an exception about the sliced file names its folder. Paths are replaced
    longest first, so a folder inside a home reads `<folder>`. To overrule: `homes` and
    `folders` in `_make_telemetry`.
14. **A trace is cut from its outer end when it is longer than 2,000 characters**, so its
    newest frames stay. The details said traces are cut to 2,000 and fitted outermost-first;
    cutting from the front loses the frame that raised. To overrule: `clean_trace`.
15. **The connection to the printer is read from the MQTT library's own callbacks**
    (`on_pre_connect` for each attempt, `on_connect_fail` inside the handler of the error so
    that the error gives the reason, the connect hook's reason code 4, 5, 134 or 135 for the
    access code, the disconnect hook), reached through `mqtt_client._client` as the link
    already does for `suppress_exceptions`; the wait before the next attempt is read from the
    library's doubling delay. The documents say what to report, not how. The upstream check
    pins each hook. `printer_connection_lost` carries `reason` `other` and the library's
    words in `detail`, since the library gives no cause in a fixed form. To overrule: a
    connection loop of the daemon's own in place of the library's.
16. **`found_by` is `discovered` when the settings hold the printer's name, else `typed`.**
    The settings do not say how the printer was found; only the printer's announcement on
    the network gives its name. To overrule: a field of the settings written by `pair`.
17. **`upload_done` carries no `tls_version`**: the link as built does not read the FTPS
    connection's version, and the field is written only when the link names it. To overrule:
    have `PrinterLink.upload` keep the data connection's `version()` as
    `upload_tls_version`.
18. **`daemon_late` and `computer_slept` are seen around the run loop's one-second wait
    only**, not the job thread's waits, and `doing` is `syncing` or `pairing` there. The
    details said "a wait the daemon asked for". The loop's wait is the one that runs all the
    time. To overrule: wrap the job thread's `_wait` in the same `LoopWatch`.
19. **`job_ended` is noted at the daemon's first acknowledgement of a delivery job's end**,
    with `stage` the stage the job had reached, before the acknowledgement is sent, so a
    queued acknowledgement sent again is not a second report. To overrule: note it when the
    relay answers.
20. **The older relay's `Team` is `Group`, `team_number` is `group_number`, its log field
    `team=` is `group=`, and `on_event` takes `group_number=`**; every comment of printer
    delivery's code says administrator, user or group. Only printer delivery imports
    them. To overrule: other names in `caller.py` and `routes.py`.
21. **The codes' sentences are rewritten to the example files' words**: "the computer beside
    the printer" for the daemon's computer, "PenguinSlicer" for "the printer service" and
    "printer delivery". The test `test_words.py` found nine codes whose example files' sentences
    the contract's `Relay` did not produce (`delivery.daemon_never_reported`,
    `daemon_silent`, `printer_unreachable`, `printer_state_unrecognised`,
    `start_being_sent`, `start_not_shown_yet`, `outcome_unknown` among them); they now
    match. The older relay's one-line refusal texts beside its error reports (`RULES`) are
    kept, since a caller of the older relay may match them. To overrule: the codes in
    `errors.py`, and the example files with them.
22. **A rate limit's sentences are left out of the words test's comparison with the example
    files**, since the contract's `Relay` builds them for each request; each is compared whole
    with its example in `test_relay_service.py`. To overrule: one code for each rate limit.
23. **The scripted run is played on the fake printer library, not the simulated printer**,
    and compared with `scripted-run.json` ignoring the fields that measure time and an
    error's `where` and `trace` (their line numbers move with every change to the code).
    The details said "a scripted run of the simulated printer". The simulated printer is
    played over loopback sockets by the real MQTT library, whose connection attempts a test
    cannot order without waiting; the fake plays each step in order with no time passing.
    To overrule: a test-sim test that drives the same story against the simulated printer.
24. **The plan's printer delivery lines are brought up to date** (where it stands, the
    telemetry paragraph, the words row of known future work removed, the six tests on the
    wall clock now past). To overrule: revert those lines; they are statements of fact.

## Targets missed

1. **The daemon's tests were written after its code, not before.** The relay's tests were
   written first and seen to fail (26 of 27, the route missing). The daemon's half was built
   and then tested; to stand in for seeing them fail, the secret cleaning was disabled by
   hand and five of the daemon's telemetry tests failed, then passed when it was put back.
   No other mutation was run.
2. **The scripted run is not of the simulated printer** (decision 23): it runs the real
   relay, client, run loop, telemetry and printer link against the fake printer library.
3. **`reports_dropped` does not begin the next request** (decision 3); it follows the
   reports noted before it.
4. **The marker is not removed at a clean stop** (decision 2).
5. **No report has been sent by a real daemon to a relay on another machine, nor heard a
   real printer's connection**: the printer library's callbacks are pinned by the upstream
   check against the installed library, but no attempt to a real printer has been reported.
6. **`upload_done` has no `tls_version`** (decision 17), so the upload's TLS version, one of
   the plan's risks, is not gathered by telemetry.
7. **Coverage of the two telemetry modules is 94 %** (relay 250 statements, 11 missed; daemon
   396 statements, 16 missed), below the 98 % of the run loop; the missed lines are
   defensive branches (a field kind that cannot be reached from the table, a platform that
   names no version, a marker that cannot be read).

The figures of the whole, on an aarch64 Linux machine with two workers' share of eight
processors, each run in random order (pytest-randomly):

| Target | Result | Time |
|---|---|---|
| `make test`, run 1 | 1,827 passed, 344 subtests | 13.5 s |
| `make test`, run 2 | 1,827 passed, 344 subtests | 13.0 s |
| `make test`, run 3 | 1,827 passed, 344 subtests | 13.2 s |
| `make test-sim` | 38 passed | 14.5 s |
| `make test-together` | 5 passed | 0.5 s |
| `make test-properties` | 3 passed | 5.1 s |
| `make test-upstream` (the pinned library installed) | 60 passed | 15.0 s |
| `make coverage` | 1,827 passed; 90 % of statements and branches in all, 94 % of each telemetry module | 27.7 s |

The fast suite was 1,697 tests when the batch began. Three tests added after those runs
(a store failing while a token is proven, plain HTTP, an outdated daemon) bring it to 1,830;
the last runs before the pull request are in its description.

## Not done

1. **Item 17, the session at the H2S**, and recordings in place of invented scenarios: it
   needs the owner, the H2S and the daemon's computer together.
2. **`create_app`'s routes for pages are still not rebuilt on the contract's `Relay`**
   ([delivery-2](delivery-2-relay-and-calls.md), Not done 1; [delivery-3](delivery-3-pairing-sending.md),
   Not done 3): the together run, the by-hand steps and the simulated printer's suite still
   drive the older relay, which has no telemetry route (a daemon talking to it is answered
   `404` and keeps its reports). Rebuilding them moves several hundred tests; it fell between
   every batch and is not this one's either.
3. **A whole delivery through the contract's `Relay` against the simulated printer**
   ([delivery-3](delivery-3-pairing-sending.md), Not done 2) is still not built, for the
   reason of decision 23.
4. **The front server's command that lists the daemons still to be given a new token**
   ([delivery-5](delivery-5-keys-limits-stop-log.md), Not done 1) is the front server's.
5. **The two older links of [delivery-1](delivery-1-fake-clock.md)'s Not done 1** in the
   decision map are left: the map is outside `delivery/` and the plan, and other batches are
   editing documents at the same time. The plan's sentence it named is now past tense.

Read against the code, items 1 to 16 are built as the details' body says, with the
differences above; the earlier records' gaps that were telemetry's (the unpaired daemon's
`daemon_unpaired`, a daemon's error reaching the log with its next telemetry request,
`RelaySettings`' fields for telemetry) are built here.

## For the other builders

- **The front server's `log`** receives lines with `null` on purpose: a daemon line's `group`
  for an unproven report, and the `daemon` of a `telemetry_day_full` line for an address or
  the whole relay. The relay's own lines still leave out `None` fields. A writer that drops
  nulls loses the difference between "no group" and a missing field.
- **`RelaySettings` has ten new fields** (`telemetry_*`), each with its default; the front
  server still sets `dev` alone.
- **`POST /printer/daemon/telemetry`** reaches `daemon_app` like every path under
  `/printer/`, with `REMOTE_ADDR` set: the relay counts requests without a token for that
  address, so the address must be the daemon's, not a proxy's, once the front server is
  behind Cloudflare and Railway (the same as for the offers of a pairing code).

## For the owner to look at

- The guide's [Daemon telemetry](../../../../delivery/README.md#daemon-telemetry) and the
  details' [Daemon telemetry and the words in phase 5](../../../../delivery/README-details.md#daemon-telemetry-and-the-words-in-phase-5),
  above all the table of events and what a report never holds.
- One daemon's story as the log tells it: the reports it writes are
  `delivery/relay/tests/fixtures/telemetry/scripted-run.json`, and the test that plays it and
  reads the log is `delivery/tests/test_telemetry_together.py` (run by `make -C delivery test`).
- The codes' sentences as a user now reads them: `delivery/relay/penguin_delivery_relay/errors.py`,
  `CODES`.
- The whole change: `git diff origin/main --stat` on the branch.
