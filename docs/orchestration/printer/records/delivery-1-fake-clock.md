# Record: delivery-1-fake-clock

Batch delivery-1-fake-clock, built on Sat 2026-11-28, branch
`printer/delivery-1-fake-clock`. It builds item 1 of the phase 5 list in
[printer delivery's details](../../../../delivery/README-details.md) ("By phase"): the six
tests that waited on the real clock, rewritten on fakes, with the fake clock and the fakes
that put network events in an exact order, and a check that fails any test that waits on
the wall clock. The source of the six is
[the audit](../../guides/sleep-audit.md). What was built is described in the details file
under [No test waits on the wall clock](../../../../delivery/README-details.md#no-test-waits-on-the-wall-clock)
and [The fakes for threads and the network](../../../../delivery/README-details.md#the-fakes-for-threads-and-the-network),
and in [the guide](../../../../delivery/README.md#no-test-waits-on-the-wall-clock).

## Decisions made

1. **What the check is.** The details file proposed "a check that fails on `time.sleep`,
   `time.monotonic` or `time.time` reached from a test" and said no more. Chosen: a guard
   (`delivery/tests/wall_clock.py`) installed by `delivery/conftest.py` for the whole
   session of every suite and checked after each test, which replaces the three functions
   and swaps every default argument of printer delivery's functions bound to one of them,
   records each call made from a file under `delivery/` (outside `.venv`) on any thread,
   and fails the test naming the call, the line, the test's line that led to it and the
   thread. Reason: most real-clock uses in this code are defaults bound at import
   (`clock=time.monotonic`), which patching the `time` module alone never sees; a
   profiler hook would see everything but slow the suite several times over. To overrule:
   replace the guard with a static scan or a profiler hook in `conftest.py`; nothing else
   depends on it.
2. **Reads of the clock count, not only sleeps.** The batch asks for no sleeping or
   waiting; the proposal names `time.monotonic` and `time.time` too. Chosen: every read
   counts, so the some 35 fast-suite tests it caught reading the real clock without waiting
   (a `PrinterLink`, a `discover`, a relay or a `cmd_run` left on its default clock) now
   pass fake clocks. Reason: a duration measured on the real clock is a wait in waiting,
   and the proposal named the reads. To overrule: drop `time.monotonic` and `time.time`
   from `REAL` in `wall_clock.py`.
3. **Two reads of the time of day are allowed (`STAMPS`).** Documents silent. The token's
   issue time (`issue_token`, whose docstring says "for logging only and is never compared
   with any clock") and the start note's `written_at` (`start_record.save`, read back by
   nothing but the log) decide nothing. Chosen: left alone, named in one table. Reason:
   giving them a clock would touch some 700 call sites in tests for no change in any
   outcome. To overrule: give `issue_token` the relay's clock from the routes and
   `start_record.save` a `wall` from the run loop, and empty `STAMPS`.
4. **Library sleeps.** Documents silent. paho's reconnect delay is a `time.sleep` inside
   paho, which "reached from a test" does not cover by file. Chosen: a `time.sleep` of more
   than zero by a third-party library is recorded (and still slept); the standard
   library's (subprocess polls a child's exit under a timeout, which the simulated
   printer's certificate step reaches) and the test tools' are not. Reason: without it the
   guard could not see the very wait the audit found in the reconnect test. To overrule:
   remove the branch for callers outside `delivery/` in `Guard._stand_in`.
5. **A run loop sleeping on a real `threading.Event` is a wall-clock wait.** The two
   fast-suite tests waited through the loop's default sleep, `stopping.wait`, which is not
   a `time` call. Chosen: `conftest.py` wraps such a sleep so that each call is recorded;
   constructing a loop with its defaults is not. To overrule: remove `_noted_real_wait`
   from `conftest.py`.
6. **The run loop's stop event comes from outside.** The details file proposed "the stop
   event of the run loop becomes a wait the fake clock can end". Chosen: `RunLoop` takes
   `stopping=` (anything with `set`, `is_set`, `wait`), defaulting to a new
   `threading.Event`; the tests pass `ThreadClock.event()`. Reason: the smallest change to
   the daemon, which behaves the same when it is left out. To overrule: build the event
   from an injected clock object instead.
7. **One fake clock for threads, with two modes.** Documents silent on its shape. Chosen:
   `ThreadClock` in `daemon/tests/daemon_fakes.py`, moved by hand (`advance`,
   `wait_for_waiters`) for the fast-suite and simulator tests, and "in turns" for the
   together run, where the threads that `join()` move it to the earliest deadline only
   when every one of them waits. Every wait has a 10 s real ceiling (`FakeClockStuck`).
   Reason: by hand gives the exact order the stop tests need; in turns lets the together
   run keep real threads and loopback sockets, as the details file allowed, without any
   duration deciding the outcome. To overrule: the class is used only by tests and
   `together.run`'s callers.
8. **The network fake is a gate on paho's reconnects, plus a wait on arrivals.** The
   details file asked for "a fake for the network that lets a test put messages, drops and
   reconnects in an exact order, including those of the printer library's MQTT client".
   Chosen: `simulator/tests/network_fakes.py` with `ReconnectGate`, which replaces paho's
   `Client._reconnect_wait` for every test of the simulator suite (its new `conftest.py`)
   so that a client reconnects only on `release()` and leaves at once when stopped, and
   `Arrivals`, the wait on the library's message callback the suite already used, moved
   there. Messages and drops were already in the test's hands (`step()`, `drop_mqtt()`).
   The sockets stay real: replacing them would stop the suite proving what only it proves
   (the TLS 1.3 upload, the log deadlock). It patches paho's private method; the upstream
   check runs this suite, so a paho upgrade that renames it fails there. To overrule:
   replace the gate with paho's `reconnect_delay_set` and a fake time function, or with a
   socket-level fake.
9. **The simulator's played print runs on an injected clock.** Chosen:
   `simulator.__main__.run` takes `clock=` (default `time.monotonic`) and already took
   `stop`; its test passes a `ThreadClock` and that clock's event and moves each round (3 s)
   by hand, waiting for each round's document to arrive. Its round of 0.2 s is now the
   constant `ROUND_SECONDS`. To overrule: nothing else uses it.
10. **The together run takes one clock for all three parties.** Chosen: `together.run`
    takes `clock=` (default `RealTime(speed)`, the old sped-up real time) and `printer=`;
    the relay's wall clock is `EPOCH + clock()`, so relay and daemon move together as in
    the fast suite's bench; the caller polls every `POLL_SECONDS` (0.4 s of the run's
    time, the old 0.02 s of real time at speed 20); the daemon's job thread takes part
    through `TakingPart`. The lines it prints carry the run's seconds, not real seconds.
    `timeout` keeps its meaning in real seconds at `speed` (30 s, so 600 s of the run's
    time). To overrule: the stamps could be divided by `speed` to read as real seconds by
    hand.
11. **The loopback server stops on an event.** socketserver's `serve_forever` looks for a
    stop every half second, which cost each loopback run 0.5 s of wall-clock time in its
    cleanup. Chosen: `Serving` handles one connection at a time and is woken to stop by
    one empty connection of its own. To overrule: go back to `serve_forever` and
    `shutdown()`.
12. **The marker `real_time` is renamed `threads`.** The tests no longer use real time, so
    the old name was false (one name per thing). `make test-together` and the fast
    suite's `FAST` use the new name. The together tests stay out of the fast suite, which
    opens no socket. To overrule: rename back in `pyproject.toml`, the `Makefile` and
    `tests/test_together.py`.
13. **`cmd_run` hands its clock on.** It took a `clock` but gave the run loop and the
    printer link the real one. Chosen: it now passes it to both; by hand both are
    `time.monotonic`, as before. To overrule: revert the two arguments in `_run`.
14. **Item 1 keeps its number.** The rule is to move a built item's text into the body.
    Chosen: the subsection under "To be built" moved into the body under Tests, and item 1
    of "By phase" stays, marked **Built:**, with links, so items 2 to 17 keep the numbers
    other builders and records use. To overrule: delete the line and renumber.

## For the other builders

Nothing in the contracts was touched or found unbuildable. For whoever builds items 2 to
17: `daemon_fakes.ThreadClock` and its `event()` are the fakes for anything on real threads
(the held wait, a send during it), `RunLoop(stopping=...)` takes its event, and the guard
fails any test of `delivery/` that sleeps or reads the real clock, so a new relay or daemon
function that takes `clock=time.time` as a default must be given a fake in its tests.

## Targets missed

1. **The guard does not see a wait on an event with a real timeout.** `Event.wait(10)`,
   `Condition.wait_for(..., 10)`, `Thread.join(10)` and socket timeouts are left alone as
   ceilings. A test that relied on such a timeout running out to pass would not be caught.
   None in the suites does today, as far as the audit and this batch's reading go.
2. **The three suites did not get faster in the simulator.** The suite against the
   simulated printer takes 13.5 s to 14.5 s for 57 tests (with the upstream check), most of
   it the library's MQTT connections and certificate making, as before; the reconnect test
   itself takes 0.5 s and the played print 0.6 s. The together run's three tests take
   0.4 s to 0.6 s; the fast suite 7 s to 10.5 s alone, 4.2 s on two workers.

## Not done

1. **Two links outside `delivery/` now point at a heading that is gone.** The batch keeps
   to `delivery/` and printer delivery's two documents, so these were left:
   [the decision map](../../hosted-architecture/decision-map.md) (item 20, its link to
   `README-details.md#first-the-tests-on-a-fake-clock`, now
   `#no-test-waits-on-the-wall-clock`) and [the plan](../../../plans/penguin-slicer-plan.md)'s
   phase 5 sentence "Six tests run on the wall clock today", which is now past.
2. **[The audit](../../guides/sleep-audit.md) is left as it was**, a record of Fri
   2026-11-27; its line numbers no longer match the code.

## For the owner to look at

- `make -C delivery together` still runs by hand on sped-up real time and prints
  `PASS`; each line now carries the run's seconds (twenty to the real second).
- `make -C delivery test`, `make -C delivery test-sim` and `make -C delivery
  test-together`: each passes; to see the check work, add `time.sleep(1)` to any test and
  run it.
