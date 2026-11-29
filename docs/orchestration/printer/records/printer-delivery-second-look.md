# Record: printer-delivery-second-look

Batch printer-delivery-second-look, built on Sat 2026-11-28 (Pacific) on the branch
`printer/printer-delivery-second-look`, pull request 72. A second look at printer
delivery's fourth-round fixes, which merged without a further review
([delivery-1](delivery-1-fake-clock.md) to [delivery-6](delivery-6-telemetry-words-whole.md)),
and what its lane left unbuilt. The first round built items 1 to 3 below but for the
removal of the older relay; the review of pull request 72 found that and two more
blocking faults, and its fixes (the second round) are folded into this record, with what
was declined under [The review of pull request 72](#the-review-of-pull-request-72).

What the batch builds:

1. **The second look.** Each finding's fix was found on `main`, undone by hand, seen to fail
   a test, and restored:
   - Pull request 60. The gate's let-go made to take a stop without its wake
     (`if self._ends(client)`) fails
     `test_a_client_stopped_with_no_wake_fails_at_the_ceiling`; the stop taken out of the
     predicate altogether fails three tests and errors two, after their 10 s ceilings;
     the fixture's `if gate.failures:` made `if False:` fails
     `test_the_fixture_fails_a_test_whose_client_reached_the_ceiling`. The details and the
     record say what is true. Nothing to fix.
   - Pull request 65. The token routes' HTTPS check removed fails the plain-HTTP test (sync
     first) and `test_the_hosted_relay_hands_the_new_token_only_over_https`; the start's
     `no_instance` branch made `if False:` fails
     `test_a_start_with_no_instance_is_the_start_without_instance_report`; its `unknown`
     branch fails `test_a_start_of_an_unknown_delivery_job_is_404`; the ping's refusal
     check removed fails eight tests; `sync=True` for every route fails the two tests of
     a ping, an ack or a start that is no sync. Nothing to fix.
   - Pull request 66. The reset `self.unpaired = False` at pairing again removed fails both
     tests of `TestUnpairedAgain`; both halves' 64-character limits made 65 fail six tests,
     four of the relay's and two of the daemon's. Nothing to fix.
   - Pull request 69. The guide's stale limit reads "Stale after more than 40 seconds";
     the record's 1,563 tests after the fourth review was checked by running the fast
     suite of the merged branch's own sources (1,563 passed). Nothing to fix.
   - Pull request 70. The cancel in the wait for a relay that does not answer ignored
     (`and not isinstance(e, RelayUnreachable)`) fails
     `test_a_cancel_in_the_wait_for_a_relay_that_does_not_answer`. Nothing to fix.
   - Pull request 71. Each of the three mutations of the body's measure (the head not
     counted, the `, ` not counted, `>=` for `>`) fails
     `test_a_body_is_filled_to_32768_bytes_exactly_and_never_one_byte_more`. One gap was
     left: nothing held the daemon's measure to the bytes `requests` puts on the wire. A new
     test, `test_the_body_filled_to_the_limit_is_32768_bytes_on_the_wire`, sends the filled
     body through the real `RelayClient` to a session that prepares it as `requests` does;
     a client mutated to send `data=json.dumps(body, ensure_ascii=False, indent=0)` makes
     the body 32,970 bytes and fails it.
2. **What the lane left unbuilt.**
   - `reports_dropped` begins the next telemetry request (decision 1).
   - The upload's TLS version gathered in telemetry (decision 3).
   - A change of the printer's state during the random wait after a deploy synced at once
     (decision 4).
   - The stand-alone application rebuilt on the contract's `Relay`: a stand-in caller,
     `delivery/together/caller.py`, with the by-hand relay and the together run on it
     (decisions 5 to 8), and the whole delivery through the contract's `Relay` against the
     simulated printer, `downloading` and `uploading` among its stages (decision 9).
   - **One relay.** The older relay is removed (decisions 10 to 14): `app.py`, `routes.py`,
     `caller.py` and `sliced_files.py` of `delivery/relay/penguin_delivery_relay/`, with the
     spool directory and its sweep, the 40-minute rule, the one key, the text log lines,
     and what only they used in the engine (`relay.py`: `note_code`, `seed_code`,
     `begin_exchange`, `status_for`, `last_result`, `wait_for_report`, `held_job_id`,
     `drain_expiry_events`, `know`, the token functions, `printer_tag`, `generate_code`,
     `format_code`) and in the error codes. The shop of faults and the tests of the
     delivery jobs, the error reports, the engine and the two groups run on the contract's
     `Relay` now.
   - Not built: the marker removed at a clean stop (decision 2).
3. **The whole, again**: every target run, below under Targets missed; the guide and the
   details read from top to bottom against the code and brought in line (decision 15).

The code: `delivery/daemon/penguin_delivery_daemon/telemetry.py` (`_say_dropped`,
`_count_dropped`, `_keep`, `_in_flight_through`), `printer.py` (`upload_tls_version`,
`_note_data_tls`), `run_loop.py` (`_sync`); `delivery/together/caller.py` (new),
`relay_server.py` and `__main__.py` (rebuilt), `transport.py` (any WSGI application);
`delivery/relay/penguin_delivery_relay/relay.py` (the older relay's methods removed,
`restore` giving a print said sent `RESTORED_VANISH_SECONDS`), `deliveries.py`
(`vanish_after_s`, `RESTORED_VANISH_SECONDS`), `daemon_app.py` (the sync line's stage cut),
`errors.py` (the older relay's codes and rules removed), `__init__.py`. The tests:
`tests/link_faults.py` (the shop on `service_fakes.Bench`), `tests/test_link_faults.py`,
`tests/test_start_decided.py`, `relay/tests/test_relay_deliveries.py`,
`test_relay_errors.py`, `test_relay_state.py`, `test_relay_two_groups.py` (each rewritten
on the contract's `Relay` or the engine alone), `test_relay_limits.py` (the rate limiter's
tests moved in), `relay_fakes.py` (cut to the engine's fakes); `test_relay_routes.py`,
`test_relay_parts.py` and `relay/tests/conftest.py` removed; `tests/test_stand_in_caller.py`
(new), `tests/test_together.py` and `tests/test_by_hand.py` (moved onto the stand-in
caller), tests added to `daemon/tests/test_daemon_telemetry.py`, `test_daemon_printer.py`,
`test_daemon_rhythms.py`, `daemon/tests/upstream/test_upstream_printer_library.py`,
`tests/test_telemetry_together.py` and `simulator/tests/test_simulated_printer.py`, with
`daemon_fakes.FakeFTPS`.

## Decisions made

1. **A `reports_dropped` takes the `n` of the first report it counts.** The records asked
   for it to begin the next request; delivery-6's decision 3 said it could not, since `n`
   must rise and the relay skips any `n` it took. The documents are silent on how. Chosen:
   a dropped report's `n` is free, since the relay never took it, and for a full memory or a
   refused request the dropped reports are the oldest, so a report in that `n` stands at the
   head of the next request with `n` still rising. When the relay may have taken that `n`
   (the report was in a request in flight, or an `accepted_through` passed it, or reached
   it exactly), the report takes a new `n` in its turn, as before. The daemon keeps the
   highest `n` the relay may have taken (`_in_flight_through`: the last `n` of a request in
   flight or unanswered, the `accepted_through` of an answered one, nothing for a refused
   one or a `429`), and the memory of 500 never drops a waiting `reports_dropped`. The
   relay is unchanged. The details' field table and the guide now say that a
   `reports_dropped` may carry a lower `n` than reports noted before it and a later `at`
   than the report after it. To overrule: note it in its turn again (`_n=None` in
   `_say_dropped`).
2. **The marker of a run is still not removed at a clean stop.** The records list it; the
   details say the marker is written `running` at start and `stopped` at a stop on
   purpose. Removing it at a clean stop makes a clean previous run and a first run look the
   same (no file), which loses `first` from `daemon_started`'s `previous_run`, as
   delivery-6's decision 2 found. Kept as built; the documents say what is built. To
   overrule: remove the file at a stop and report `clean` for a missing marker, losing
   `first`.
3. **The upload's TLS version is read from its own data connection.** The documents name
   the version as a risk and are silent on which connection. Chosen: the data connection's,
   which carries the file, read where ftplib opens it: `PrinterLink.upload` wraps
   `ntransfercmd` on the library's `ftps` object for that one upload and takes the wrapper
   off after; no library code is changed. An `ftps` that already carries an
   `ntransfercmd` of its own is neither wrapped nor stripped of it, and a version that is
   not text is kept as none; both are tested now. An upload refused before its data
   connection opened, or a plain one, names none, and the field is left out. The upstream
   check pins that the library's `storbinary` goes through the object's `ntransfercmd`;
   the simulated printer reads `TLSv1.2` and `TLSv1.3`. To overrule: read the control
   connection's `ftps.sock.version()` after the upload instead.
4. **A change of state during the random wait after a deploy is synced at once and ends
   the wait.** The rhythms' table says a change is synced "at once, whatever else is going
   on"; delivery-4's decision 9 had held it back. Chosen as the table says: the change goes
   at the loop's next tick and clears `quiet_until`. Cost: a daemon whose printer changes
   state in that moment may meet the stopping process and back off as for any failure. To
   overrule: `return` again whenever `quiet_until` is ahead in `RunLoop._sync`.
5. **The stand-alone application is a stand-in caller of the contract's `Relay`.** The
   records asked for one relay with one behaviour, and the documents fix nothing of a
   caller on one machine. Chosen: `StandInCaller` in `together/caller.py`, the front
   server's part cut down to one user of one group (`USER`), one sliced file (`SLICE`,
   `sample`), a `FolderStore` and a given log; its WSGI application answers the page's
   printer requests under `/api/printer` with the relay's calls and hands every path under
   `/printer/` to `relay.daemon_app`. Its own refusals use the front server's codes and
   words from the page's contract's example files (`front.bad_request`,
   `front.slice_unknown`, `front.delivery_unknown`, `front.state_bucket_unreachable`). Its
   progress stream follows the contract's events with a comment line every 15 s, closes
   its subscription when the page closes it (tested now), and leaves out, as its docstring
   says, the front server's four-stream limit and its refusal of a falling sequence. To
   overrule: a different stand-in, or the front server itself once it runs the relay.
6. **The by-hand relay takes no pairing code.** As built it was given `--code`; the
   contract's pairing is a code the daemon offers and a person types, so `--code` is gone
   and "Try it on one machine" types the code with `curl` to `/api/printer/pairing`.
   `--state DIR` keeps the records; by default a scratch folder removed at the stop. To
   overrule: a `--code` that types the code at start.
7. **The together run types the code and follows the print to `done`.** As built it
   stopped at "printing our file"; the contract's flow lets it pair and finish. Its page
   types the code again every 7 s (`RETYPE_SECONDS`) until the daemon's first offer is in,
   inside the ten wrong codes a minute, and asks once a second (`POLL_SECONDS`, was 0.4 s)
   inside the 120 a minute. Its daemon gets no runner for a held sync and the relay starts
   no thread: the page does the relay's round at each poll, so the relay's clock
   (`RunClock`) never sleeps, and a sleep raises. The relay's lines for the page's own
   asking are left out of what it prints (`QUIET_EVENTS`). To overrule: start the relay's
   thread and a `HeldThread`, which needs the run's fake clock to take the relay's waits
   in turns.
8. **The older relay's tests of the together run were rewritten, not kept.** Three of them
   tested behaviour the contract's `Relay` replaces: a restart that loses the job (the
   contract's records survive one; `tests/test_deploys_together.py` holds that), a restart
   with a new key that has the daemon trade its lasting code (`tests/test_keys_together.py`
   holds replacing the key), and a copied configuration refused while the first daemon is
   alive (now a second daemon offering the used code gets no token). The rest moved onto
   the stand-in caller with the page's shapes. To overrule: restore them from `main`.
9. **The whole delivery against the simulated printer gives the fetch and the upload a
   second each.** The batch asked for pairing, a send, every stage and a finished print.
   `TestAWholeDeliveryThroughTheContractsRelay` runs the real daemon and library over
   loopback to `whole_print`, the contract's `Relay` behind the stand-in caller through an
   in-process session, a subscription recording every report. The job runs inside the
   loop's tick (`InlineExecutor`), so with nothing more the fetch and the upload end inside
   one tick and the relay never hears `downloading` or `uploading`. Chosen (the review's
   first remedy): the session's fetch and the link's upload each first run one second of
   both clocks with one tick of the loop, as the loop's own thread would during a real
   fetch and upload; the test asserts `queued`/`waiting_for_daemon`, `running`/
   `waiting_for_daemon`, `downloading`, `uploading`, `starting`, then `printing` with each
   of the scenario's printer stages, to `done`. `waiting_for_printer`,
   `waiting_for_earlier_print`, `start_not_shown` and `waiting_for_person` are stages of a
   busy, slow or waiting printer and are held by the shop of faults, as the docstring and
   the details say. The class's simulated printer takes the class's access code
   (`40917253`), since the guard finds `12345678` in the examples' group id. To overrule: a
   job on a thread of its own, with the clocks in turns.
10. **The shop of faults runs on `service_fakes.Bench`, not on the stand-in caller.** The
    review's remedy named the stand-in caller; the shop needs the relay's round on its own
    fake clock and a restart on the same store, which `Bench` already gives
    (`tests/test_deploys_together.py` uses it the same way), while the stand-in caller
    adds a WSGI page the shop does not use. Both are the contract's `Relay`. `Shop` pairs
    the daemon as the contract says (it offers its code, `online` types it, the daemon
    collects its token), does the relay's round every 5 s of its clock, raises the page's
    three limits out of its way (it asks after the delivery job every second it changes;
    the daemon's limits stay the contract's), and restarts the relay as a deploy
    (`relay.stop()`, then `Bench.restarted()`). A report's `sequence` is checked to rise
    within each relay process, since the contract lets a restarted relay go on from a lower
    one; a final report is compared without `sliced_file_kept`, whose seconds to go fall.
    To overrule: build the shop on `StandInCaller`, calling its relay as `Bench` does.
11. **The tests of a restart that loses everything were turned into the contract's.**
    Under the older relay a relay restart forgot the job, so the gate answered `unknown`,
    the page `delivery.job_unknown`, and a resend was accepted while the first print was
    held. Under the contract's `Relay` the job is taken up from its record. Chosen, for
    each such test, the contract's outcome: the relay restarting at each point of a
    delivery job ends `done`, started once (`test_the_relay_restarting_mid_job_carries_the_delivery_job_to_its_end`);
    a cancel after a restart of the relay alone answers as with no restart
    (`CANCEL_AFTER_RELAY_RESTART`), of both halves as after the daemon's
    (`CANCEL_AFTER_DAEMON_RESTART`), and the resend is `delivery.job_in_flight`;
    `test_both_halves_restarted_inside_the_hold_keep_the_printer_held` asserts the refused
    resend, the refused stop-following and one start command; and
    `test_time_nobody_watched_the_hold_is_not_counted` reaches its second delivery job by
    a stop-following of the stale first one, which ends the daemon's wait as the forgetful
    restart once did, and still asserts the second refused as busy. The nine fixed
    sequences and the three property tests pass unchanged. To overrule: none is possible
    without a relay that forgets.
12. **A print taken up from its record as `printing` has the printer's five minutes before
    it vanishes.** Moving the shop of faults onto the contract's `Relay` found a fault in
    it: a restart after the daemon said the start command went and before the printer
    showed the print restored the delivery job as `printing`, and two minutes of an idle
    printer (`PRINT_VANISH_SECONDS`) then ended it `delivery.print_vanished`, though the
    printer showed the print 200 s after the command, inside the daemon's five minutes
    (`test_a_restart_between_the_gate_and_the_settling_never_sends_a_second_start[held-relay]`
    and `[held-both]` failed so). The record cannot say whether the printer had shown the
    print (`start_sent_at` is written at the daemon's word that the command went), and the
    contract's record fields are not this batch's to change. Chosen: a restored print said
    sent vanishes only after five minutes (`RESTORED_VANISH_SECONDS`, the daemon's
    `START_SETTLE_SECONDS`) of reports without it, and once seen under way the usual two
    (`Delivery.vanish_after_s`). Tested in `relay/tests/test_relay_deliveries.py`
    (`TestAfterARestart`, three tests) and by the two start-path tests; each mutation (the
    five minutes not given at the restore, the two not given back once seen) fails a test.
    A cost left: such a print, refused a stop-following while the printer answers, is
    refused as `delivery.still_reporting` rather than `delivery.start_not_shown_yet`
    (Targets missed 3). To overrule: restore a print said sent as `start_not_shown` with
    its slot held, so the daemon's acknowledgement settles it, which loses the end of a
    print that finished during the restart.
13. **A daemon's stage is cut in the sync's line.** The older relay cut every value in its
    text lines to 200 characters; the contract's `daemon_app` wrote a sync's
    `job_progress.stage` whole, so a daemon could make a line as long as its body (the
    snapshot-cut test, moved, failed at 5,185 characters). Chosen: the stage cut to 80
    characters (`MAX_CODE_CHARS`), as a failure code is. To overrule: a different length.
14. **The older relay's error codes were removed with it.** `delivery.no_session`,
    `identity_unreadable`, `sliced_file_unreadable`, `sliced_file_missing`,
    `sliced_file_too_old`, `relay_failed` and `job_unknown` were made only by the older
    relay's routes; no contract, no page and no example names them (the contract's
    refusals for these are the front server's `front.*` codes). They are gone from
    `CODES`, `RULES` and the details' table, which the guide's test holds to `CODES`. The
    rule for the text "Too Many Requests: …" went too; `delivery.rate_limited` stays, made
    by code. The tests of the older relay's routes (`test_relay_routes.py`, 79 test
    functions), of its sliced-file store and application (`test_relay_parts.py`, 12 of its
    18; the rate limiter's 6 moved to `test_relay_limits.py`), and those of the delivery
    jobs, the error reports and the engine that tested only the older relay's routes,
    status line, spool, sweep of the spool, text lines, caller functions or tokens were
    removed with that behaviour; every other test of them was moved onto the contract's
    `Relay` or the engine (`test_relay_deliveries.py` 96 functions to 78,
    `test_relay_errors.py` 38 to 31, `test_relay_state.py` 85 to 57, the two groups 7 to
    4, plus three new tests of decision 12). Coverage of the shared code after the move:
    `errors.py` 100 %, `deliveries.py` 99 %, `relay.py` 96 %, `limits.py` 98 % (before:
    100, 99, 97, 98). To overrule: keep a code the front server would want to pass on.
15. **The documents keep their anchors where other components link to them.** The guide's
    headings "Pairing in phase 5" and "The rhythms in phase 5" are linked from the
    wizard's and the front server's guides, the architecture and two contracts, so they
    stay, and the guide's opening says that a heading naming phase 5 names the phase that
    brought it; the details' "The interface the relay offers its caller", linked from the
    front server's details and the relay's contract for the routes under `/printer/`, now
    holds the daemon's routes. The guide's "As built: everything in memory" and "The
    rhythms as built" went with the older relay ("Without the held wait" holds the 5-second
    rhythm); "In phase 5: records in a store…" became "Records in a store the front server
    supplies", and every link to it in printer delivery's two files was changed. No file
    outside `delivery/` was edited: another agent works in the front server now. To
    overrule: rename the headings and change the links in the other components.

## Targets missed

1. **Not every test was written first.** The tests of `reports_dropped`, of the TLS
   version on the printer link, of the wait after a deploy, of decision 12 (the two
   start-path tests failed first), of decision 13 (the moved snapshot test failed first),
   of the whole delivery's `downloading` and `uploading`, and the review's minor findings
   were seen to fail before their fix or under the mutation they hold. The stand-in caller
   (`together/caller.py`) was written before its tests; to stand in, two of its checks
   were broken by hand (the slice's check: one test fails; the routing of `/printer/`: two
   fail). The wire test of pull request 71, the TLS version's `upload_done` assertion and
   the upstream check's new test hold code that was right and were seen to fail only under
   mutation (the first) or not at all (the other two). The tests moved onto the contract's
   `Relay` held code that was already there and passed at once, but for the failures
   decisions 11 to 13 name.
2. **The marker is not removed at a clean stop** (decision 2).
3. **After a restart, a print said sent and not yet shown is refused a stop-following as
   still reporting.** Decision 12's cost: the restored stage is `printing`, so the refusal
   says the printer reports the print, which it may not yet do; the record cannot tell.
   Only between a restart and the printer's first showing of the print, while it answers.
4. **Of the nine fixed sequences, only N7's fault was put back after the move**: with the
   relay taking `start_not_shown` as word that the command went, G9-N3-N7 and seven
   start-path tests fail. The other eight were not put back one by one on the new shop.
5. **`upgrade-printer-library` and `hardware-smoke` were not run**: the first moves the pin
   and re-locks, the second starts a real print on a real printer.
6. **Coverage of the together run's module is below the rest**: its `run` is run by the
   tests of `test-together`, outside the fast suite.

The figures, on an aarch64 Linux machine with two workers' share of eight processors, Sat
2026-11-28 (Pacific), at the branch's head after `main` was merged (it had not moved);
pytest run directly from the project's environment under a time limit and a 4 GB
address-space limit:

| Target | Result | Time |
|---|---|---|
| fast suite, random order, run 1 | 1,719 passed, 344 subtests | 13.7 s |
| fast suite, random order, run 2 | 1,719 passed, 344 subtests | 13.8 s |
| fast suite, random order, run 3 | 1,719 passed, 344 subtests | 13.9 s |
| `test-parallel` | 1,719 passed | 8.1 s |
| `test-repeat` (ten runs, random order, two workers) | 1,719 passed each time | 8.3 s to 12.2 s each |
| `slowest` | slowest test 0.66 s (`test_a_deploy_before_any_request_of_a_delivery_leaves_it_whole[restart]`) | 14.4 s |
| `coverage` | 90 % of statements and branches in all; `errors.py` 100 %, `deliveries.py` 99 %, `daemon_app.py` 99 %, the relay's `telemetry.py` 99 %, `relay.py` 96 %, `service.py` 94 %, the daemon's telemetry module 97 %, its run loop 98 %, its printer link 96 %, the stand-in caller 98 % | 30.8 s |
| `test-properties` | 3 passed | 7.5 s |
| `test-sim` | 39 passed | 13.6 s |
| `test-upstream` | 62 passed | 14.7 s |
| `test-together` | 5 passed | 0.5 s |
| `together`, over loopback and in-process | `PASS`, the delivery job ended `done` | about 2 s each |
| `daemon-tarball` | wrote `dist/penguincam-printer-daemon.tar.gz` (70,484 bytes) | under 1 s |

The fast suite was 1,892 tests at the head the review read and is 1,719 now: the older
relay's tests removed with its behaviour (decision 14) and the new ones of the review's
fixes added.

## Not done

1. **The session at the H2S** (item 17), which needs the owner, the H2S and the daemon's
   computer.

## The review of pull request 72

Fixed:

- **Blocking 1, the older relay not removed.** Removed, with its tests moved or removed
  with its behaviour (decisions 10, 11, 14), the guide and the details in line (decision
  15). Two faults found on the way are fixed (decisions 12 and 13).
- **Blocking 2, the whole delivery skipping `downloading` and `uploading`.** Both are now
  asserted (decision 9).
- **Blocking 3, telemetry's `n` misstated and the documents not read whole.** Both
  sentences corrected (decision 1), and both files read from top to bottom against the
  code (decision 15).
- **Minor 1.** `test_a_drop_of_the_very_n_the_relay_took_through_is_said_with_a_new_n`
  fails under `slot >= taken`.
- **Minor 2.** `test_a_429_frees_the_numbers_it_sent_so_a_drop_begins_the_next_request`
  fails with `'rate_limited'` taken out of the reset.
- **Minor 3.** `test_an_ntransfercmd_of_the_objects_own_is_left_as_it_was` fails without
  the `vars(ftps)` guard, and `test_a_version_that_is_not_text_is_kept_as_none` without the
  `isinstance` check.
- **Minor 4.** `test_a_stream_the_page_closes_leaves_no_subscription_on_the_relay` fails
  without `subscription.close()`.
- **Minor 5.** The stand-in's stream says in its docstring what it leaves out.
- **Minor 6.** The figures above were run at the head.

Declined: none. One remedy was taken in another form: the shop of faults runs on
`service_fakes.Bench`, the contract's `Relay` on the fakes the deploy tests use, rather
than through the stand-in caller (decision 10).

## For the owner to look at

- The trial on one machine, by hand, as the details'
  [Try it on one machine](../../../../delivery/README-details.md#try-it-on-one-machine)
  says: `uv run python -m together.relay_server`, `pair` and `run` against the simulated
  printer, then the code typed with `curl` to `/api/printer/pairing`. The four-terminal
  walk with the simulated printer was not run by hand.
- `make -C delivery together` and `make -C delivery together ARGS=--in-process`: each pairs
  the daemon, sends the sample and prints `PASS` once the delivery job ends `done`.
- The guide's passages that changed most: the opening, "Without the held wait", "When the
  daemon, the relay or the printer goes away", "Records in a store the front server
  supplies" and "What is built and what is not", in
  [delivery/README.md](../../../../delivery/README.md).
- The restored print's five minutes (decision 12) and its cost (Targets missed 3).
- The whole delivery against the simulated printer:
  `delivery/.venv/bin/pytest -q -m simulator delivery/simulator/tests/test_simulated_printer.py -k ContractsRelay`.
