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
15. **The relay run by hand takes a clock.** `together/relay_server.build` gained
    `clock=` (default `time.time`, what the relay used before), handed to `create_app`, so
    that `test_by_hand.py` can give it a fake and pass the guard. By hand nothing changes.
    To overrule: drop the argument and list the relay's default clock as a stamp; but the
    relay's clock decides deadlines, so it is no stamp.

### Decisions of the fixes after review

The reviewer of pull request #60 found two blocking faults and six minor ones. These
decisions answer them.

16. **The guard covers every clock in `time`, and the time of day is checked in the
    source.** The guide promised a check that fails a test that "measured time on the real
    clock or read the time of day", while the guard replaced only `sleep`, `monotonic` and
    `time`. Chosen: extend the guard rather than narrow the guide. `REAL` now holds
    `monotonic_ns`, `time_ns`, `perf_counter` and `perf_counter_ns` as well, with the same
    stand-ins and the same default swapping. datetime's `now`, `utcnow` and `today` are
    methods of a built-in type that no stand-in can replace, and `time.localtime()`,
    `gmtime()`, `ctime()`, `asctime()` and `strftime(format)` read the time of day only
    when given no time; so `wall_clock.time_of_day_reads` parses every `.py` file of
    `delivery/` and a fast-suite test fails on any such call outside `TIME_OF_DAY_STAMPS`
    (three printed stamps for people: the simulated printer's lines, the relay's lines by
    hand, a recordings file's name). A second test fails when an entry's call is gone.
    Reason: a runtime replacement is the stronger check where it is possible, and a source
    check is exact for calls written in printer delivery's files, which is all the guard
    covers anyway. `test_wall_clock_guard.py` no longer reads `perf_counter` itself: it
    sleeps an hour through the stand-in, which pytest-timeout's 30 s limit would fail had
    it slept. To overrule: drop names from `REAL`, or the source test, and narrow the
    guide's sentence to match.
17. **A timed wait used as a sleep stays outside the check, and the guide now says so.**
    `threading.Event().wait(0.3)` on an event nothing sets, and `select.select(..., 0.3)`,
    are waits on the wall clock that end on a duration. They cannot be told by any check
    from the same calls used as ceilings, which every wait on a real thread needs. Chosen:
    the guide and the details file say the check does not see them and the rule is kept by
    review; listed under Targets missed. To overrule: wrap `threading.Event.wait`,
    `Condition.wait` and `select.select` to record any timed wait that runs out in a
    test, and see which ceilings that catches.
18. **What a left-over thread does after its test fails the next test.** The fixture used
    to throw away anything recorded between one test's check and the next one's start.
    Chosen: `Guard.start(nodeid)`, called by the `no_wall_clock` fixture, fails the next
    test with "A thread left running after <the earlier test> ended waited on or read the
    wall clock", and the session's teardown does the same after the last test. Reason: the
    fault belongs to the test that left the thread, which the message names; the test that
    fails is only the one that noticed. To overrule: go back to `take()` at the start, and
    list the gap under Targets missed.
19. **The together run's taking part is pinned.** Nothing failed when a party of the run
    did not `join()` or `leave()` the clock. Chosen: a test with marker `threads`,
    `test_a_job_thread_busy_on_the_printer_holds_the_run_still`, holds the job thread in
    the stand-in printer's upload on a `threading.Event` the test controls, waits for the
    caller and the daemon's loop both to wait on the clock, and checks that three threads
    take part (a new reader, `ThreadClock.taking_part()`) and that the clock has not moved;
    after the run, none takes part. Each of the reviewer's three mutations (no `join()` in
    `TakingPart.submit`, no `leave()` in its job, no `clock.join()` before the daemon's
    thread starts) fails it. A mutant fails at the clock's 10 s ceiling, so a mutated run
    takes 10 s, not a fraction of one. To overrule: delete the test and `taking_part()`.
20. **`Arrivals`' rule is pinned, without waiting.** Chosen: a fast-suite test,
    `simulator/tests/test_network_fakes.py`, gives `Arrivals` a ceiling of nothing and a
    predicate that holds from its second asking with no document arrived: the wait must
    fail. Dropping `self.count > start and` makes it pass. The positive case, a document
    that wakes the wait, needs a callback from another thread and is every step of the
    suite against the simulated printer.
21. **`ReconnectGate` names the paho internal it cannot find.** Chosen:
    `ReconnectGate.check_paho()`, run by `install()`, raises a `RuntimeError` naming each
    of `Client._reconnect_wait`, `loop_stop`, `disconnect`, `_ConnectionState` and its two
    states that this paho lacks, instead of a bare `KeyError`. Tested name by name: a
    test parametrized over `PAHO_METHODS` deletes each method, one over `PAHO_STATES`
    replaces `_ConnectionState` by a class lacking that one state (an enum's member cannot
    be deleted), and a third deletes `_ConnectionState` itself (decision 26).
    `_thread_terminate` and `_state` are a client's own attributes, set in its
    constructor, and are not checked: a rename of those fails at the first reconnect.
22. **The blank line in `printer.py` is put back** (between `_connected` and `_make`);
    the batch had removed it by accident.
23. **Declined: the two stale documents outside `delivery/`.** The plan's phase 5 sentence
    "Six tests run on the wall clock today" and the decision map's link to
    `#first-the-tests-on-a-fake-clock` stay as they are in this pull request. Reason: the
    lane's brief keeps this batch to `delivery/` and printer delivery's two documents, and
    the plan and the decision map are edited by whoever owns them; both are listed under
    Not done for that follow-up.

### Decisions of the second round of fixes

The reviewer's second look found two blocking faults and three minor ones. These
decisions answer them; the third minor one (the stale plan line and decision-map anchor)
is decision 23 again, declined for the same reason.

24. **The guard is installed before any test module is imported.** The session fixture
    used to install it at the first test's setup, after collection had imported every
    test module, so `from time import sleep, monotonic` at the top of a test file bound the
    real functions: the reviewer slept 0.3 s under the guard and passed. Chosen: fix the
    code, not narrow the texts. `conftest.py` calls `GUARD.install()` at its own import,
    before it imports `daemon_fakes` (pytest loads a folder's `conftest.py` before any
    module under it), and `pytest_unconfigure` uninstalls it. The session fixture now
    starts by calling `GUARD.start('the collection of the tests')`, so a clock read while
    the test modules were imported fails the first test, naming the collection. Because a
    module of printer delivery imported after the install binds the stand-ins themselves
    as defaults, `Guard._defaults` now also records a default that already is a stand-in,
    so `uninstall` puts back the real function (`test_the_guard_puts_back_what_it_replaced`
    fails without it). Tested by
    `test_a_clock_imported_by_name_at_the_top_of_a_test_file_is_caught`, whose module
    imports `sleep`, `monotonic` and `clock_gettime_ns` at its top; with the fixture-time
    install it failed (the hour's sleep ran into pytest-timeout). The false docstring of
    `test_a_clock_imported_by_name_is_caught` is corrected. To overrule: move the install
    back into the fixture and say in the guide, the details file and Targets missed that
    a name imported from `time` at a test file's top escapes.
25. **`clock_gettime` and `clock_gettime_ns` are guarded; the CPU clocks are not.** Both
    read the wall clocks `monotonic` and `time` read. Chosen: add them to `REAL`, tested by
    a busy wait on `time.clock_gettime(time.CLOCK_MONOTONIC)`. `process_time` and
    `thread_time` count the processor's work, not the passing of time, and a test cannot
    wait on them in any useful way; they stay out, and the module docstring, the details
    file and the guide say so. To overrule: add them to `REAL`.
26. **Each paho internal the gate relies on has its own test** (blocking finding 2; see
    decision 21). The reviewer's mutation (`for name in cls.PAHO_STATES if False`) now
    fails both cases of `test_the_gate_names_a_missing_state_of_the_connection`.
27. **The positional defaults and the keywords clause are pinned** (minor findings 1 and
    2). `test_a_real_clock_as_a_positional_default_is_caught` checks `PrinterRelay`'s
    `clock=time.time`; `test_a_module_that_bound_the_real_clocks_before_the_guard_is_swapped_and_put_back`,
    positional and keyword-only, builds a module under `delivery/` whose defaults are the
    real functions, and checks the swap and the put-back: replacing the `__defaults__` loop
    with `enumerate(())` fails its positional case. For `and not call.keywords`, the
    conversions `time.gmtime(**given)` and `strftime('%H', **given)` pass a time through a
    mapping and are no read of the time of day; dropping the clause fails both. The clause
    is kept: a call that passes its arguments by `**` is the one way to give these
    functions a time that the count of positional arguments does not see.

### Decisions of the third round of fixes

The reviewer's third look found two blocking faults and seven minor ones. Every one was
real, and none is declined. These decisions answer them.

28. **A client that reaches `ReconnectGate`'s ceiling fails the test** (blocking finding
    1). The gate's own rules had no test, and at the ceiling a client "simply went on", so
    a gate that never let a stopped client leave, or let every reconnect through after
    one release, passed after a 10 s wait. Chosen: `_reconnect_wait` returns at once,
    with no reconnect, for a client being stopped; lets one through per release; and at
    the ceiling raises `AssertionError` on paho's thread and keeps the message in
    `ReconnectGate.failures`, which the `reconnects` fixture of
    `simulator/tests/conftest.py` turns into the test's failure (an exception on paho's
    thread alone would only be a warning). Fast-suite tests on a stand-in for paho's
    client pin each rule: one release gives exactly one reconnect, each of the three
    conditions of being stopped (parametrized) leaves at once without a reconnect and
    without using up a release, a client stopped while it waits leaves, and the ceiling
    fails. The reviewer's mutation (a) now fails five of them, and both tests of
    `TestAccessAndAddress` with the gate's message; mutation (b) fails
    `test_one_release_lets_exactly_one_reconnect_through`. To overrule: let the client go
    on at the ceiling and narrow the details file's sentence about ceilings.
29. **A thread of the together run that does not stop fails the run** (blocking finding
    2). `Serving.stop` and the daemon's loop each joined with a 5 s timeout and carried
    on. Chosen: fix the code, not narrow the texts. `together.__main__.joined(thread,
    what, ceiling=STOP_CEILING)` raises a `RuntimeError` naming the thread when it is
    still running at its ceiling (5 s); `Serving.stop` uses it after its wake, now its own
    method `_wake`, and the run's cleanup uses it for the daemon's loop, with the server's
    socket closed and the scratch folder removed whatever happens.
    `test_the_loopback_server_stops_at_once_when_woken` (marker `threads`, it opens a
    socket) fails when the wake is removed; `test_a_server_that_does_not_stop_fails_the_stop_at_its_ceiling`
    and `test_a_thread_of_the_run_that_does_not_stop_fails_at_its_ceiling`, in the fast
    suite with no socket, reach the two ceilings on purpose. Decision 11 is now pinned.
    To overrule: go back to the bare joins, and say in the guide and the details file
    that these ceilings carry on.
30. **The simulated printer's stop fails at its ceiling too.** Not in the findings, but
    the same fault as finding 2 and the same false sentence: `SimulatedPrinter.stop`
    joined each thread for 5 s and carried on. Chosen: it raises a `RuntimeError` saying
    how many threads did not stop within `stop_ceiling` (5 s), tested in the fast suite
    with one thread held on an event and a ceiling of nothing. The suite against the
    simulated printer passes with it. A test's own ceilings (`thread.join(CEILING)`,
    `assert ready.wait(10)`) were read: each is followed by an assertion of what the event
    should have done, and the texts now say that rule is kept by review. To overrule:
    revert `stop`, and list it under Targets missed.
31. **The together run's separate stop event is gone** (minor finding 7). Removing
    `stop.set()` changed nothing a test sees because it was redundant: `loop.stop()` sets
    the loop's own `stopping` event, and on the clock in turns the daemon, left alone,
    reached its deadline at once. Chosen: the daemon's loop uses its own sleep, a wait on
    its `stopping` event of the run's clock, as the daemon does when run for real; the
    `Stopped` exception and `daemon_sleep` are gone. By hand the run still ends at once on
    the stop. To overrule: put the event back, with a test that the run's clock does not
    move after the caller leaves.
32. **The collection is checked at the first test's start, with its own message** (minor
    findings 1 and 3). The session fixture's `GUARD.start('the collection of the tests')`
    gave the wrong message ("A thread left running after ... ended"), and a `pytest.fail`
    in a session fixture's setup errors every test of the run, which hides the end of the
    session's check. Chosen: the session fixture no longer checks at its setup; the first
    test's `GUARD.start`, with no earlier test, fails with "While the tests were
    collected, a test module or what it imported waited on or read the wall clock". To
    overrule: give the session fixture its own call and accept that every test errors.
33. **The end of the session is checked before the guard is taken out** (minor finding
    2), in a `try`/`finally` that uninstalls it whatever the check does. The window that
    is left, from that check to the end of the process, is listed under Targets missed.
    To overrule: swap the two lines back.
34. **The collection's and the session end's checks are tested in a pytest of their
    own** (minor finding 1). `test_the_collection_and_the_end_of_the_session_are_checked`
    runs `python -m pytest -p no:randomly -p no:xdist -o python_files=case_*.py` on
    `tests/guard_cases/`: `case_1_read_at_collection.py` reads the clock at its import, and
    `case_2_read_at_the_end.py` reads it in its module fixture's teardown, after the last
    test's check. The test checks both messages, the line of each read and the test each
    names. It takes about 0.3 s. A case file's name must match neither `test_*.py` nor
    `*_test.py` (a first name, `case_2_read_after_the_last_test.py`, was collected by the
    suites for its ending). Removing either call fails it. To overrule: delete the cases
    and the test, and list the two paths as untested.
35. **`asyncio.sleep` is guarded** (minor finding 4). Chosen: the guard replaces
    `asyncio.sleep` with a stand-in that records a sleep of more than nothing called from
    printer delivery's files and only yields to the event loop; `asyncio.sleep(0)`, the
    usual way to yield, is no wait and is left alone. asyncio's other timers
    (`loop.call_later`, `asyncio.wait_for`'s timeout) are in the same class as decision
    17's timed waits, and the texts say so. To overrule: drop the stand-in and say in the
    guide that an asyncio sleep is not caught.
36. **The cap on kept calls is pinned** (minor finding 5).
    `test_a_loop_on_the_real_clock_keeps_only_the_first_calls` reads the clock 105 times
    and expects 100 kept and "5 more calls"; removing the cap fails it.
37. **The figures under Targets missed are measured again** (minor finding 6), on this
    branch after the merge of `origin/main`.

### Decisions of the fourth round of fixes

The reviewer's fourth look found two blocking faults and four minor ones. All six were
real; none is declined.

38. **A client found stopped at the ceiling fails; only a wake ends a stopped client's
    wait** (blocking finding 1). `_reconnect_wait` checked "being stopped" before "reached
    the ceiling", and `Condition.wait_for` evaluates its predicate once more at the
    ceiling, so a client whose stop never woke the gate returned quietly after 10 s.
    Decision 28's mutant passed for that reason. The documents say a client still waiting
    at the ceiling fails, and say nothing of how a stop is to be seen. Chosen: a client
    stopped already when it comes leaves at once; a client that is waiting leaves as
    stopped only when a `_wake` (counted in `_wakes`, given by the installed `loop_stop`
    and `disconnect`, and by `uninstall`) has come since it came and it is then stopped;
    otherwise, at the ceiling, it fails whatever its state by then. No clock is read (the
    guard forbids `time.monotonic` in printer delivery's files), so a count of wakes
    stands in for "woken since". `test_a_client_stopped_with_no_wake_fails_at_the_ceiling`
    (a stand-in client that turns stopped once the gate has looked at it, ceiling 0)
    failed before the fix and passes after. The stopped-while-waiting test now joins for
    twice the ceiling, so a wait ended by the ceiling shows as a failure rather than a
    pass. The reviewer's mutation (the stop taken out of the predicate) now fails that
    test and the two new tests of the installed `loop_stop` and `disconnect`, each after
    10 s. The suite against the simulated printer (42 tests with the together run) still
    passes, so no client in it is stopped without its wake. To overrule: go back to
    checking `_ends` first, and say in the details file that a stopped client is let go
    at the ceiling.
39. **The `reconnects` fixture is tested in a pytest of its own** (blocking finding 2).
    Chosen, as `tests/guard_cases/` does: `simulator/tests/gate_cases/case_ceiling_on_pahos_thread.py`
    has one test whose body passes while a client reaches the gate's ceiling of nothing
    on a thread of its own; `test_the_fixture_fails_a_test_whose_client_reached_the_ceiling`
    runs it with `-o python_files=case_*.py` and expects `1 passed, 1 warning, 1 error`
    (the warning is pytest's for the exception on the thread, the error the fixture's),
    the teardown error and the gate's message. Replacing `if gate.failures:` with
    `if False:` fails it (`1 passed, 1 warning`). It takes about 0.25 s. To overrule:
    delete the case and the test, and narrow the details file's "each is reached on
    purpose by a fast-suite test".
40. **The installed `loop_stop` and `disconnect` wakes are tested** (minor finding 1), on
    a real paho client waiting at the suite's gate on a thread of its own:
    `test_the_installed_disconnect_wakes_a_waiting_client` and
    `test_the_installed_loop_stop_wakes_a_waiting_client`. Taking out both wakes fails
    both; each test drives only its own method.
41. **The simulated printer's stop: the plural message tested, and the body's exception
    kept** (minor finding 2). `__exit__` now catches the stop's `RuntimeError` when the
    body raised and adds it to the body's exception as a note (`and then: ...`, Python
    3.11's `add_note`), so the body's exception is the one reported; when the body passed,
    the stop's failure is raised as before. Three fast tests, on threads held on an event
    with a ceiling of nothing. To overrule: let `stop()` raise from `__exit__` and say so
    in the details file.
42. **`asyncio.tasks.sleep` is replaced with `asyncio.sleep`** (minor finding 3), and put
    back with it. `test_an_asyncio_sleep_by_its_module_name_is_caught_too` ran into
    pytest-timeout's 30 s before the fix. `asyncio`'s other private names for its
    functions are not chased: no code of printer delivery uses asyncio.
43. **The fast suite's figures are measured again** (minor finding 4), under Targets
    missed.

## For the other builders

Nothing in the contracts was touched or found unbuildable. For whoever builds items 2 to
17: `daemon_fakes.ThreadClock` and its `event()` are the fakes for anything on real threads
(the held wait, a send during it), `RunLoop(stopping=...)` takes its event, and the guard
fails any test of `delivery/` that sleeps or reads the real clock, so a new relay or daemon
function that takes `clock=time.time` as a default must be given a fake in its tests. A
ceiling of a new fake fails the test when it is reached, as `ReconnectGate`'s and
`together.__main__.joined` do; a test's own ceiling is followed by an assertion of what the
event should have done.

## Targets missed

1. **The guard does not see a wait on an event with a real timeout.** `Event.wait(10)`,
   `Condition.wait_for(..., 10)`, `Thread.join(10)`, socket timeouts and
   `select.select(..., timeout)` are left alone as ceilings. Two kinds pass it unseen: a
   test that relies on such a timeout running out, and a test that uses one as a plain
   sleep (`threading.Event().wait(0.3)` on an event nothing sets, `select.select([], [],
   [], 0.3)`). None in the suites does today, as far as the audit, the review and this
   batch's reading go. The simulated printer's own serving loop waits on `select` with a
   0.2 s timeout (`simulator/printer.py`), a ceiling between its checks for a stop that
   decides no test's outcome.
2. **Reads of the time of day are caught only as written in printer delivery's files.** A
   read made through a name the source check does not know (an alias, `from datetime
   import datetime as D; D.now()`, or `getattr(datetime, 'now')()`), or made by a library
   a test drives, passes. `datetime.now()`, `dt.datetime.now()`, `date.today()` and a bare
   `localtime()` or `strftime(format)` are caught. Reads of `time`'s clocks by libraries are left alone
   by design (decision 4).
3. **A mutant of a fake fails at its ceiling, not at once.** A mutant of the together
   run's taking part fails only after the fake clock's 10 s ceiling of real time, so a
   mutated run of `test-together` takes 10 s to 30 s instead of under one; a mutant of
   `ReconnectGate` that keeps a stopped client, or of the wakes of its `loop_stop` and
   `disconnect`, fails after its 10 s ceiling (decision 38), and one of `Serving`'s wake
   after its 5 s ceiling. Each fails; none passes.
4. **The three suites did not get faster in the simulator.** The suite against the
   simulated printer with the together run (`-m "simulator or threads"`, 42 tests) takes
   14.8 s, most of it the library's MQTT connections and certificate making, as before;
   its slowest test is the TLS 1.3 delivery at 1.3 s. The together run's file
   (`tests/test_together.py`, 28 tests, its five marked `threads` among them) takes 0.4 s.
   The fast suite (1,209 tests) takes 9.8 s to 10.0 s on one worker and 5.0 s to 6.4 s on
   two, measured by the reviewer and again after the fourth round's fixes on Sat
   2026-11-28, with other builders sharing the machine. (An earlier 7.8 s on one worker
   was not reproduced.)
5. **What a thread does after the session's last check is not seen.** The end of the
   session is checked while the guard is still installed (decision 33), but a thread that
   first reaches the wall clock after that check, as the process ends, passes. A thread
   that keeps polling the clock is caught, at its test's own check or the next test's
   start.
6. **The fourth round's fixes (decisions 38 to 43) were merged without a further
   review.** It was the last review round; the fixer checked them by hand mutation and
   the suites alone.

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
