# Record: printer-delivery-second-look

Batch printer-delivery-second-look, built Sun 2026-11-29 on the branch
`printer/printer-delivery-second-look`. A second look at printer delivery's fourth-round
fixes, which merged without a further review ([delivery-1](delivery-1-fake-clock.md) to
[delivery-6](delivery-6-telemetry-words-whole.md)), and what its lane left unbuilt.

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
     a ping, an ack or a start that is no sync. The record's Targets missed 8 now states
     the gap. Nothing to fix.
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
     simulated printer (decision 9).
   - Not built: the marker removed at a clean stop (decision 2), and the removal of the
     older relay with its tests moved (Not done 1).
3. **The whole, again**: every target run, below under Targets missed; the documents brought
   in line with the code in the sections this batch touched.

The code: `delivery/daemon/penguin_delivery_daemon/telemetry.py` (`_say_dropped`,
`_count_dropped`, `_keep`, `_in_flight_through`), `printer.py` (`upload_tls_version`,
`_note_data_tls`), `run_loop.py` (`_sync`); `delivery/together/caller.py` (new),
`relay_server.py` and `__main__.py` (rebuilt), `transport.py` (any WSGI application). The
tests: `tests/test_stand_in_caller.py` (new), `tests/test_together.py` and
`tests/test_by_hand.py` (moved onto the stand-in caller), tests added to
`daemon/tests/test_daemon_telemetry.py`, `test_daemon_printer.py`, `test_daemon_rhythms.py`,
`daemon/tests/upstream/test_upstream_printer_library.py`, `tests/test_telemetry_together.py`
and `simulator/tests/test_simulated_printer.py`, with `daemon_fakes.FakeFTPS`.

## Decisions made

1. **A `reports_dropped` takes the `n` of the first report it counts.** The records asked
   for it to begin the next request; delivery-6's decision 3 said it could not, since `n`
   must rise and the relay skips any `n` it took. The documents are silent on how. Chosen:
   a dropped report's `n` is free, since the relay never took it, and for a full memory or a
   refused request the dropped reports are the oldest, so a report in that `n` stands at the
   head of the next request with `n` still rising. When the relay may have taken that `n`
   (the report was in a request in flight, or an `accepted_through` passed it), the report
   takes a new `n` in its turn, as before. The daemon keeps the highest `n` the relay may
   have taken (`_in_flight_through`: the last `n` of a request in flight or unanswered, the
   `accepted_through` of an answered one, nothing for a refused one or a `429`), and the
   memory of 500 never drops a waiting `reports_dropped`. The relay is unchanged. A test
   against the real relay without a token has the drop as the first line written. To
   overrule: note it in its turn again (`_n=None` in `_say_dropped`).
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
   off after; no library code is changed. An upload refused before its data connection
   opened, or a plain one, names none, and the field is left out. The upstream check pins
   that the library's `storbinary` goes through the object's `ntransfercmd`; the simulated
   printer reads `TLSv1.2` and `TLSv1.3`. To overrule: read the control connection's
   `ftps.sock.version()` after the upload instead.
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
   progress stream follows the contract's events with a comment line every 15 s. To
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
9. **The whole delivery against the simulated printer is one test of `test-sim`.** The
   records asked for pairing, a send, every stage and a finished print. Chosen:
   `TestAWholeDeliveryThroughTheContractsRelay`, the real daemon and library over loopback
   to `whole_print`, the contract's `Relay` behind the stand-in caller through an
   in-process session, a subscription recording every report. The class's simulated
   printer takes the class's access code (`SimTestCase` now passes it), `40917253`, since
   the guard finds `12345678` in the examples' group id. `downloading` and `uploading` are
   not among the stages: on one machine the inline job ends within the second the daemon
   sends its stage in, as "Try it on one machine" says. To overrule: a large file and a job
   on a thread of its own.

## Targets missed

1. **Not every test was written first.** The tests of `reports_dropped`, of the TLS
   version on the printer link, and of the wait after a deploy were written first and seen
   to fail. The stand-in caller (`together/caller.py`) was written before its tests; to
   stand in, two of its checks were broken by hand (the slice's check: one test fails; the
   routing of `/printer/`: two fail). The wire test of pull request 71, the TLS version's
   `upload_done` assertion and the upstream check's new test hold code that was right and
   were seen to fail only under mutation (the first) or not at all (the other two).
2. **The older relay is not removed** (Not done 1): the guide still describes two relays,
   though every runnable application now uses the contract's.
3. **The marker is not removed at a clean stop** (decision 2).
4. **The two documents were not read whole from top to bottom.** Of the guide's 2,027
   lines and the details' 3,600, the sections this batch touched were read and corrected
   (telemetry, the rhythms after a deploy, Try it on one machine, the pairing of the older
   relay, the simulated printer, the H2S checklist and the guide's lists of what is built),
   and every passage naming the older relay's use on one machine was found by search and
   corrected; the rest was not read line by line against the code.
5. **`upgrade-printer-library` and `hardware-smoke` were not run**: the first moves the pin
   and re-locks, the second starts a real print on a real printer.
6. **Coverage of the together run's module is 46 % in the fast suite**: its `run` is run by
   the four tests of `test-together`, outside it.

The figures, on an aarch64 Linux machine with two workers' share of eight processors, Sun
2026-11-29, the branch up to date with `main`; pytest run directly from the project's
environment under a time limit and a 4 GB address-space limit:

| Target | Result | Time |
|---|---|---|
| fast suite, random order, run 1 | 1,890 passed, 344 subtests | 13.7 s |
| fast suite, random order, run 2 | 1,890 passed, 344 subtests | 13.6 s |
| fast suite, random order, run 3 | 1,890 passed, 344 subtests | 13.4 s |
| `test-parallel` | 1,890 passed | 8.6 s |
| `test-repeat` (ten runs, random order, two workers) | 1,892 passed each time | 8.2 s to 9.4 s each |
| `slowest` | slowest test 0.67 s (`test_a_deploy_before_any_request_of_a_delivery_leaves_it_whole[restart]`) | 13.8 s |
| `coverage` | 90 % of statements and branches in all; the daemon's telemetry module 97 %, its run loop 98 %, its printer link 96 %, the stand-in caller 96 % | 27.7 s |
| `test-properties` | 3 passed | 5.1 s |
| `test-sim` | 39 passed | 15.4 s |
| `test-upstream` | 62 passed | 14.9 s |
| `test-together` | 5 passed | 0.4 s |
| `together`, in-process and over loopback | `PASS`, the delivery job ended `done` | about 2 s each |
| `daemon-tarball` | wrote `dist/penguincam-printer-daemon.tar.gz` | under 1 s |

The fast suite was 1,866 tests when the batch began; the last two added (the clock and the
start and stop of the stand-in caller) make the 1,892 of `test-repeat`.

## Not done

1. **Removing the older relay, with its tests moved.** `create_app` and its routes
   (`app.py`, `routes.py`, `caller.py`, `sliced_files.py`, with the spool directory, its
   sweep, the 40-minute rule, its one key and its text log lines) and the parts of
   `relay.py` only it uses still stand, beneath about three hundred tests:
   `relay/tests/test_relay_routes.py` (79), `test_relay_deliveries.py` (96, through the
   older routes), `test_relay_errors.py` (38, 22 through the older application),
   `test_relay_parts.py` (18), `test_relay_two_groups.py` (7), and the shop of faults
   `tests/link_faults.py` beneath `tests/test_link_faults.py` (36, the property tests among
   them) and `tests/test_start_decided.py` (20). Moving the shop of faults means driving it
   through the contract's calls, whose answers differ in shape, and through restarts that
   keep records where the older relay lost them, so each of its tests that restarts the
   relay changes its assertions; it was not done within this batch. What only the older
   relay does is then deleted, and what the contract's `Relay` shares (the engine's progress
   reports and the start path) stays tested through the moved shop.
2. **The session at the H2S** (item 17), which needs the owner, the H2S and the daemon's
   computer.

## For the owner to look at

- The trial on one machine, by hand, as the details' rewritten
  [Try it on one machine](../../../../delivery/README-details.md#try-it-on-one-machine)
  says: `uv run python -m together.relay_server`, `pair` and `run` against the simulated
  printer, then the code typed with `curl` to `/api/printer/pairing`. Its routes were
  asked over real HTTP in this batch (the printer object, a code nobody offered, a send
  before pairing); the four-terminal walk with the simulated printer was not run by hand.
- `make -C delivery together` and `make -C delivery together ARGS=--in-process`: each pairs
  the daemon, sends the sample and prints `PASS` once the delivery job ends `done`.
- The stand-in caller, `delivery/together/caller.py`, and its tests,
  `delivery/tests/test_stand_in_caller.py`.
- The whole delivery against the simulated printer:
  `delivery/.venv/bin/pytest -q -m simulator delivery/simulator/tests/test_simulated_printer.py -k ContractsRelay`.
