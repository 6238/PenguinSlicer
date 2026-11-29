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

The review of pull request #71 found four blocking and thirteen minor points. Each blocking
one was real: a test was written for it and seen to fail with the reviewer's mutation in
place (`self._first_status_seen or` removed; `if True:` for the end's check; the
`too_large` count removed; the relay's give-back removed), then to pass without it. The
decisions the fixes made:

25. **A printer that shows the print only after several fresh status documents is the test
    of `first_status_after_start`** (`SlowStarter` in `test_daemon_telemetry.py`, seven
    fresh documents, one report). Blocking finding 1.
26. **An acknowledgement sent again is tested through the queue's own path** (a `503`, then
    `_send_due_ack`), with one `job_ended`. Blocking finding 2.
27. **The memory of jobs whose end was reported keeps the 200 latest, the oldest forgotten
    first**, as the memory of acknowledged jobs does, in place of clearing the whole set at
    201. The details are silent; clearing let a recent job's end be reported twice (minor
    finding 12). To overrule: `_ended_order` in `run_loop.py`.
28. **A report too large is tested through `Telemetry.note`** with an error whose trace is
    one frame of 2,000 quotes (4,000 bytes as JSON, which `fit` cannot shorten), and the
    next request's `reports_dropped` says `too_large`. Blocking finding 4. The first set
    of events cannot make such a report from the daemon's own code, as the details say; the
    test reaches it by noting one directly.
29. **`since` is the daemon's wall clock at the first drop not yet said**, for every reason,
    as the details say, in place of the note time of the oldest report dropped (minor
    finding 4). To overrule: `_count_dropped` in the daemon's `telemetry.py`.
30. **Every 400 of the relay's telemetry route has a test that reaches it**, with and
    without a token, and a number past 10¹² and a missing version or platform field each have
    one (blocking finding 3). Two lines of the relay's module are still not run: a word of a
    fixed set given as something other than a string, and `fields` sent as `null`; both are
    reached only by a body no daemon sends, and both answer as the details say.
31. **An `n` past 10¹² is a `400`**, the bound every other number of a report has, and JSON
    nested deeper than Python's parser reads (a `RecursionError`) is the `400` of a body that
    is not a JSON object, not a `500` (minor finding 9). The details were silent on `n`'s
    size. To overrule: `parse` in the relay's `telemetry.py` and the route in `daemon_app.py`.
32. **An answered status the telemetry request does not expect (the older relay's `404`) is
    the relay within reach**: it calls `RelayWatch.answered`, never `failed`, so it never
    makes a `relay_unreachable`; no answer, a `5xx` and a page in front of the relay still
    count as out of reach (minor finding 3, reproduced by a test before the fix). The
    details' "costs it nothing else" is now true, and they say why. To overrule: `_answered`
    in the daemon's `telemetry.py`.
33. **`clean` finds a secret and a folder in any case**, as the details say, through a
    case-blind search, in place of the given, lower and upper forms only (minor finding 7).
    A folder on Linux found in another case than its own is removed too; removing a little
    more than needed is the safe side. To overrule: `clean`.
34. **The `200` line of an unproven telemetry request keeps the daemon id the body
    claims**, beside `verified` false and `group` `null`, as its report lines do, so that an
    unpaired daemon's story is read by its id; the details now say so (minor finding 5).
    The reviewer's claim that the `429` line carries a claimed id is not so: it writes
    `daemon if named else None` (`daemon_app.py`, the telemetry route). To overrule: write
    `daemon` only when `named` on the `200` too, and change
    `test_every_answer_writes_its_request_line_with_the_daemon_and_its_version`.
35. **`daemon_stopping` is left as built and the details say what it writes** (minor finding
    6): `keyboard`, `error`, and `signal` when the loop returns of itself; a `SIGTERM` is not
    caught, so it sends no stop report and the next start says `cut_off`; `unpaired` is never
    written, since an unpaired daemon waits to be paired again rather than stopping. Catching
    `SIGTERM` changes how the daemon stops under launchd, systemd and the Windows service on
    three systems, which wants the session at the H2S's computer to check; it is not a
    cheap fix. To overrule: a `SIGTERM` handler in `cmd_run` beside `_InterruptOnce`.
36. **The relay's pattern for a pairing code in the display form is kept, though it also
    rewrites ordinary pairs of four-letter words** ("have been" is two groups of four of
    the code's symbols) (minor finding 8, declined). The details ask for exactly this
    pattern, so that a pairing code a daemon's message carries in any form never reaches
    the log; the codes are random over the symbols, so a narrower pattern (one needing a
    digit, say) lets some real codes through. A reader of the log loses a few words of an
    exception's message, never a secret. To overrule: `PAIRING_CODE_RE`, and the details'
    sentence with it.
37. **The `Telemetry` docstring now says the daemon id is not a secret** (minor finding 10),
    and the relay's unused `Answer` class in `telemetry.py` is removed (minor finding 11).
38. **The record's Not done now carries delivery-4's Not done 2 and 3** (minor finding 13).
    Minor finding 1 (the give-back untested) and 2 (`relay_reason`'s `challenge` never run)
    have a test each.

The second review of pull request #71 found five blocking and five minor points. Each
blocking one was real. For finding 1 the new relay test failed on the code as it was (no
fit, no `MAX_REPORT_BYTES`); for findings 2 to 5 the code was right but untested, so each new
test was seen to fail with the reviewer's mutation in place (`MAX_BODY_BYTES * 20` in
`_body`; `if False:` for `spoke_at < hold.sent_at`; `moved > SLEPT_S`; `>= 2` for
`ACK_MEMORY`), together with minor finding 1's (`ChallengeDetected` taken out of
`_answered`), five tests failing and no other, then all passing with the code put back. The
decisions the fixes made:

39. **The relay fits each report's own fields to 2,048 bytes as the log writes them,
    shortening texts, rather than refusing or dropping a report over it** (blocking finding
    1). The details stated a bound on lines that only the daemon kept; the reviewer offered
    refusing or dropping, or correcting the documents. Dropping would lose an honest
    daemon's error whose text is outside ASCII (an operating system's message in another
    language is longer escaped than in UTF-8), and correcting the documents would leave a
    stranger's share of the log at about 122 MB a day. The relay shortens in the daemon's
    order (`fit_fields`: the trace's outermost frames, its newest kept, then `detail`, then
    `message`, then each other text the longest first, then the newest frame), each cut
    marked `…`. It measures the fields with the escaping the front server's log writes
    (`json.dumps` with its defaults), the larger of the two forms, so the bound holds
    whichever form a writer uses. Measured on Sun 2026-11-29: the largest line the relay
    writes for any event, every text in four-byte characters and every field at its longest,
    is 2,748 bytes. The details' figures are corrected to match: about 2,750 bytes a line,
    about 14 MB a day for a paired daemon, 2.75 MB for an address, 27.5 MB for every
    unverified report together (they said 2,550, 12.5, 2.5 and 25, leaving out the front
    server's `time`, `component` and `event`). To overrule: refuse the request (`400`) in
    `Intake.take` when a report is over the bound, and say in the details that a daemon's
    error in another language may be lost.
40. **The relay keeps a trace from its newest end when it cuts it to 2,000 characters**, as
    the details say and the daemon does (decision 14); it kept the oldest end. Found while
    fixing finding 1. To overrule: `clean_text`'s `newest_end`.
41. **The body test uses twenty errors of about two kilobytes, and measures the body as the
    relay client sends it** (`json.dumps` with its defaults, as `requests` does), against
    the relay's 32,768 bytes (blocking finding 2). The 1,024 bytes of room this decision
    first kept were not enough for text outside ASCII; decision 48 replaces them.
42. **The test of a document from before the start command uses a printer whose first fresh
    document after the command is three seconds old and whose next, two seconds later, is
    half a second old**, and asserts `after_ms` 1500 and `shows_print` true (blocking
    finding 3).
43. **The test of the memory of 200 acknowledges `ids[1]` again, the oldest of the latest
    200, and then `ids[0]`, which is forgotten and said again** (blocking finding 5), as the
    reviewer proposed.
44. **`_start_sent_at` is removed** (minor finding 3): `_rebuilt_hold` hands back the
    latest hold, whose `sent_at` is the command's moment, or a hold not sent here, so the
    comparison could never be false where the other checks passed. To overrule: put it back
    with a test of a hold sent here that is not the latest, which the code cannot make
    today.
45. **The words test reads the module docstring of a file that names `__doc__`** (minor
    finding 4), the three commands whose `--help` prints it; the other docstrings are still
    left to review. A planted command's docstring is found.
46. **`telemetry_unknown` keeps counting an unknown field under its event's name, without
    the field's name** (minor finding 5, declined). The details name the line's fields
    (`daemon`, `event`, `count`). Naming each field would let one report write a line for
    each unknown field it carries: a report of 32 kilobytes holds over a thousand, so the 30
    unverified reports an address may have kept in a minute could write tens of thousands
    of lines a minute, past the bound of decision 39. The event's name says where to look.
    To overrule: a `field` in the line, with a cap on the distinct names counted for each
    key in a minute.
47. **The record's figures are from the runs after the second review** (minor finding 2).

The third review of #71 (Sun 2026-11-29) found two blocking problems and two minor ones.

48. **The daemon measures a request's body as the relay client sends it** (third review,
    blocking finding 2). The details said a body stays within 32,768 bytes and were silent
    on how the daemon counts it. `_body` counted each report in compact UTF-8 and kept
    1,024 bytes of room; the client sends `json.dumps` with its defaults, spaces and every
    character outside ASCII escaped, so twenty errors whose message was `'拒否' * 150` made a
    first body of 15 reports and 44,337 bytes, which the relay answers `400` "request too
    large" and the daemon drops as refused. Now `_body` measures the head (`daemon`,
    `boot`, `version`, `platform`, an empty `reports`) and each report with `_sent_size`
    (`json.dumps(report)` with its defaults) plus the two bytes of `, ` between reports,
    and keeps the whole within `MAX_BODY_BYTES` exactly, with no room left over: the count
    is of the bytes sent, so none is needed. The same twenty errors now go eleven and nine
    (the test asserts that each body is within 32,768 bytes as sent, and that the second
    starts where the first stopped and holds the rest). One fitted report is at most about 6 KB escaped (2,048 bytes
    of UTF-8, each 4-byte character 12 bytes escaped), so a body always holds at least one.
    To overrule: send the body as compact UTF-8 JSON in `RelayClient.telemetry` (`data=`
    with a content type) and measure that form instead.
49. **The relay's order of cutting is tested by three cases, and texts of equal length lose
    `kind` last** (third review, blocking finding 1 and minor finding 2). The details gave
    the order; nothing tested the first and fourth steps, and two mutations (frames never
    dropped, other texts shortest first) left the suite passing. The new tests are an ASCII
    error (300-character message, short `kind` and `where`, a 2,000-character trace of
    frames) whose texts come through whole while frames are dropped, which fails when frames
    are never dropped; a trace of one frame with a 100-character `kind` and a 250-character
    `where`, where once `message` is cut away `where` is cut and `kind` kept, which fails
    shortest first; and `kind` and `where` both 300 characters, `kind` kept. Both
    mutations were run again by hand and each failed its test. For equal lengths the
    stable sort cut `kind` first, as the order of the event's row puts it; the sort key now
    puts `kind` after the others of its length, since an exception's class says more than
    part of a frame. `detail` and `message` share no row of the first set, so their order
    cannot be seen; the details and `fit_fields`'s docstring now say so rather than claim
    an order no test can check. To overrule: the sort key in `fit_fields`.
50. **Minor finding 1 needs no change**: the details already say a report the daemon fitted
    can be cut again by the relay only when its text is outside ASCII, and Targets missed 8
    records it. The daemon's own fit still counts UTF-8; making it count the escaped form
    would cut honest non-ASCII messages to a third, which the relay's fit already does
    only when it must.

The fourth and last review of #71 (Sun 2026-11-29) found one blocking problem and two
minor ones.

51. **A test fills a body to 32,768 bytes exactly** (fourth review, blocking finding 1).
    The code was right, the tests weak: the two body tests stopped hundreds of bytes short
    of the limit, so not counting the body's head, or not counting the `, ` between
    reports, left the suite passing. The new test, run at two sizes, notes 49 errors whose
    messages are sized (from a second daemon that notes the same reports with empty
    messages) so the body holding all of them is 32,768 and then 32,769 bytes as
    `json.dumps` sends it. At 32,768 all 49 go in one request; at 32,769 the first request
    holds 48, is within the limit, and the 49th waits. Each of the reviewer's two mutations
    and a third (`>=` for `>`) were made by hand and each failed it. To overrule: nothing
    to overrule; the test pins what decision 48 states.
52. **`fit`'s `if keep == 0: break` is gone** (minor finding 2). It could never change the
    outcome: with `keep` 0 the value becomes `…`, of length 1, and the loop's own
    condition ends it.
53. **`_send`'s empty-body return stays, as a guard** (minor finding 1), marked
    `pragma: no cover` with a comment saying why it is never reached: `due()` needs a
    report or a drop, a drop is said in a report, and one report is at most 2,048 bytes.
    It is kept so that a note that fails silently inside `_say_dropped` never sends an
    empty body.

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
7. **Coverage of the daemon's telemetry module is 96 %** (401 statements, 12 missed, 10
   branches partly run), below the 98 % of the run loop. The record said before the first
   review that the missed lines were defensive branches; that was false for the relay's,
   which were six `400` refusals any client can reach, the drop of a number past 10¹² and a
   missing version written `unknown` (now each tested), and the second review found the
   daemon's limit on a request's body untested though covered by no line count (now tested,
   decision 41). Coverage of a line is not a test of it: the second review's five
   mutations each left the suite passing on lines that were run. The relay's module is at
   99 % (281 statements, 2 missed: a word of a fixed set sent as a non-string, `fields` sent
   as `null`; 4 branches partly run, two of them `fit_fields` meeting a report whose trace
   alone fits it or that has no trace). The daemon's missed lines include a marker that
   cannot be read, a platform that names no version on Windows and macOS's empty version,
   and branches of `PrinterWatch` and `LoopWatch` that catch their own faults.
8. **The relay may shorten an honest daemon's report whose texts are outside ASCII**
   (decision 39): such a report fitted by the daemon to 2,048 bytes in UTF-8 can be longer
   escaped. The texts are cut, marked `…`; nothing is lost but their ends.
9. **The fourth review's fixes (decisions 51 to 53) were merged without a further
   review.**

The figures of the whole, after the second review (Sun 2026-11-29), on an aarch64 Linux
machine with two workers' share of eight processors; the fast suite each time in random
order (pytest-randomly), the fast suite's three runs being one before the branch was found
up to date with `main` and two after:

| Target | Result | Time |
|---|---|---|
| `make test`, run 1 | 1,860 passed, 344 subtests | 13.2 s |
| `make test`, run 2 | 1,860 passed, 344 subtests | 13.7 s |
| `make test`, run 3 | 1,860 passed, 344 subtests | 13.6 s |
| `make test-sim` | 38 passed | 15.2 s |
| `make test-together` | 5 passed | 0.5 s |
| `make test-properties` | 3 passed | 4.9 s |
| `make test-upstream` (the pinned library installed) | 60 passed | 14.8 s |
| `make coverage` | 1,860 passed; 90 % of statements and branches in all, 96 % of the daemon's telemetry module and 99 % of the relay's | 26.7 s |

The fast suite was 1,697 tests when the batch began, 1,853 after the first review; the
second review's fixes add seven. The third review's fixes add four: after them the fast
suite, in random order, passed 1,864 with 344 subtests in 13.4 s and 13.7 s, and again in
13.7 s with the branch up to date with `main`; the other targets were not run again, the
change touching only the body's measure and the relay's order of cutting. The fourth
review's fixes add two (the body filled to the limit at two sizes): the fast suite then
passed 1,866 with 344 subtests, in random order on two workers, in 8.1 s and 9.0 s.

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
6. **Removing the spool directory and the 40-minute rule from the older relay**
   ([delivery-4](delivery-4-rhythms-file-wizard-needs.md), Not done 2): left until
   `create_app` is rebuilt on the contract's `Relay` (Not done 2 above).
7. **A held wait in the older relay** ([delivery-4](delivery-4-rhythms-file-wizard-needs.md),
   Not done 3): not built, by design; a daemon talking to it keeps the rhythm as built.
8. **Catching `SIGTERM` so that a service manager's stop says `daemon_stopping`**
   (decision 35): left for the session at the H2S's computer.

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
