# Record: delivery-5-keys-limits-stop-log

Batch delivery-5-keys-limits-stop-log, built on Sat 2026-11-28, branch
`printer/delivery-5-keys-limits-stop-log`. It builds items 11 to 14 of the phase 5 list in
[printer delivery's details](../../../../delivery/README-details.md#by-phase):

11. two secret keys, and replacing the relay's secret key;
12. the limits counted for each user and each daemon;
13. stopping for a deploy (the plan's standing requirement "Deploys"), with daemon versions;
14. the log lines in the whole service's form, handed to the caller's `log`, with no secret
    in any line.

Much of the relay's half of each was built by
[delivery-2-relay-and-calls](delivery-2-relay-and-calls.md) with the contract's `Relay` (a
token under the previous key accepted, the per-user and per-daemon counts, listeners told
`None` at a stop, the lines handed to the caller's `log`), and the held syncs answered at a
stop by [delivery-4-rhythms-file-wizard-needs](delivery-4-rhythms-file-wizard-needs.md).
This batch builds what was left of the four, adds the tests their lists asked for, fixes
what those tests found, and moves their text into the body of the details file, under
[Keys, limits, stopping and the log in phase 5](../../../../delivery/README-details.md#keys-limits-stopping-and-the-log-in-phase-5);
the guide says what is built in its sections
[Replacing the relay's secret key](../../../../delivery/README.md#replacing-the-relays-secret-key),
[Limits on the rate of requests](../../../../delivery/README.md#limits-on-the-rate-of-requests),
[When the daemon, the relay or the printer goes away](../../../../delivery/README.md#when-the-daemon-the-relay-or-the-printer-goes-away),
[The log, and daemon telemetry](../../../../delivery/README.md#the-log-and-daemon-telemetry)
and [Daemon versions](../../../../delivery/README.md#daemon-versions).

The code is in `delivery/relay/penguin_delivery_relay/` (`service.py`, `daemon_app.py`,
`contract.py`) and `delivery/daemon/penguin_delivery_daemon/` (`relay_client.py`,
`run_loop.py`). The new tests are `relay/tests/test_relay_keys.py`,
`relay/tests/test_relay_limits.py`, `relay/tests/test_relay_versions.py`,
`relay/tests/test_relay_log.py`, `daemon/tests/test_daemon_keys.py`,
`daemon/tests/test_daemon_versions.py`, `tests/test_keys_together.py`,
`tests/test_deploys_together.py` and `tests/test_secret_guard.py`, with two tests added to
`daemon/tests/test_daemon_job_flow.py`, and the guard `tests/secret_guard.py` installed by
`delivery/conftest.py` around every test, and the client of the previous version
`tests/previous_daemon.py`. The fast suite went from 1,563 tests to 1,664 (and 266
subtests, from 180) as first pushed, to 1,679 tests after the fixes of the second review,
and to 1,686 tests (344 subtests as pytest-subtests counts them in a full run) after the
fixes of the third (decisions 29 to 33).

## Decisions made

1. **The new token is handed out in the sync's answer only, as a field `token`.** The
   documents say the relay "answers a daemon whose token was signed with the previous key
   with a new one, which the daemon saves", and are silent on which answer carries it.
   Chosen: the sync's, since every daemon syncs (at least once a held wait), and an answer
   of the ack, the start gate or the ping that changed shape would risk an installed
   daemon's reading of it; a daemon as built ignores the extra field (tested with the
   client of the previous version, decision 22). To overrule: add it to the other answers
   in `daemon_app.py`.

2. **The record's `token_key` moves when the daemon first uses the new token, not when the
   relay issues it.** The documents say the record "notes which key its daemon's token was
   last issued under" and that the previous key is removed "sooner once every
   paired-printer record shows the current key". Moving it at the issue would let the
   owner remove the previous key while a daemon that was handed a token and failed to save
   it still depends on it. Chosen: a request verified under the current key moves the
   record (`token_key_moved`), so the record shows the key of the token the daemon really
   uses. This departs from the contract's wording of the field, "last issued under"
   ([the relay and its caller](../../../../contracts/relay-caller.md)), between a token's
   issue and its first use; the departure is handed to the contract's owner under "For
   the other builders", and the details file and the guide now state the field's meaning
   as built. To overrule: write the move in `key_used` at the issue.

3. **The daemon uses the new token only once it is saved.** The documents say "which the
   daemon saves" and are silent on a save that fails. Chosen: an `OSError` from
   `save_token`, or a `ValueError` (a settings file that no longer parses, which
   `save_token` reads back through `load_config`; added at review), leaves the old token in use, says so on the screen, and the relay hands the
   token again at the next sync; a daemon never runs on a token that its next start would
   not read. To overrule: `RunLoop._take_new_token`.

4. **A line for each use of the previous key means each request.** The documents say "a
   log line each time a previous key is used". Chosen: one `previous_key_used` line per
   request with a token under the previous key (`daemon`, `group`, `route`); a daemon of
   phase 5 stops using it after one sync, so it is a handful of lines per daemon; a daemon
   as built writes one per request for up to the week. To overrule: write it once per
   daemon in memory.

5. **The command that lists the daemons still to be given a new token is left to the front
   server.** The documents say "a command lists the daemons" and the contract gives the
   front server the call `previous_key_daemons()` "for the command"; neither component's
   documents name the command. A command needs the store and the keys, which are the front
   server's (its bucket hosted). Chosen: printer delivery provides the call, as built; the
   command is under "For the other builders". To overrule: a command in printer delivery
   that opens the front server's store.

6. **The procedure is written in the details file.** The architecture says "the steps are
   written down in the repository as a procedure" and the details said the architecture
   "holds the procedure for both keys", but the architecture holds only the table. Chosen:
   the relay key's steps, planned and emergency, in the details' section
   [Replacing the relay's secret key](../../../../delivery/README-details.md#replacing-the-relays-secret-key)
   (they name settings, so not in the guide), the guide linking to them; the batch keeps to
   `delivery/`'s two documents. To overrule: move them into the architecture.

7. **An offer of a pairing code is counted for its address before the whole relay, and one
   the whole relay refuses is given back to its address.** The documents say offers are
   counted for both, "so that one stranger cannot use up everyone's offers", and are silent
   on the order. The code counted the relay first: one address offering without pause used
   up the sixty a minute of every other address, the opposite of the rule; the new test
   found it. To overrule: the order in `daemon_app.py`'s `pair`.

8. **A token that does not verify is counted, on the daemon's routes, for its address.**
   As built; the documents are silent. It keeps a forger from using a real daemon's count,
   and a paired daemon behind another address is never refused for it. Tested now.

9. **The deploy test deploys before each request the daemon makes, from the send to the
   print's end, in two ways.** The task asks for a stop and a restart "at every stage of a
   delivery job". Chosen: rather than a hand-picked moment per stage, a clean run counts the
   daemon's requests (43, now asserted exactly in `test_a_delivery_with_no_deploy_is_whole`
   before `check_whole`, whose own sync after the end is not a moment of the delivery, with a printer off for 20 s when the job arrives and a fetch and
   an upload of three seconds each, so that every stage lasts long enough to be met), and
   the test deploys before each of them: once with the new process answering that request,
   once with the stopping process answering it and the new one the next. The test asserts
   that the deploys fell in `waiting_for_daemon`, `waiting_for_printer`, `downloading`,
   `uploading`, `starting` and `printing`. Not met: `waiting_for_earlier_print`,
   `start_not_shown` and `waiting_for_person` (see "Targets missed"). To overrule: add
   moments to `DeployShop.every_stage`.

10. **What "whole" means after a deploy.** The standing requirement says a print goes on,
    an older daemon keeps working and nothing is left in an unknown state. Chosen, checked
    after every deploy: one start command, the print run to its end, the record ended
    `done` with all its moments, no record of the group left unended, the paired-printer
    record and the daemon's token unchanged, the page told `None` and following the job
    again to `done` with `sliced_file_kept`, its sequences rising within each stream, and
    the printer free for the next send.

11. **A page's reports may go lower in `sequence` across a restart.** The deploy test first
    asserted rising sequences across every relay the page followed, and failed; the
    contract says the first report of a reopened stream is the job's current report
    "whatever its sequence", which may be lower than one the page saw. Chosen: the test
    holds sequences rising within each stream only, as the contract does.

12. **A fetch that gets no answer from the relay itself waits up to ten minutes and counts
    no attempt.** Found by the deploy test: a relay that did not answer for more than about
    thirteen seconds of a fetch (the waits of 4 and 9 s between the three attempts) failed
    the delivery job `delivery.download_failed`, so a deploy during a fetch interrupted a
    user. The documents say "the daemon waits and tries again when the relay does not
    answer" and give the fetch three attempts. Chosen: a failure with no answer from the
    relay (no connection, a timeout before an answer, a `5xx`: the new `RelayUnreachable`)
    is waited for with the sync's backoff for up to `GATE_WAIT_SECONDS` (ten minutes, the
    start gate's figure) and not counted; only a fetch the relay answered, or one cut off
    mid-way, counts toward the three. To overrule: `_download` in `run_loop.py`.

13. **`RelaySettings.oldest_daemon_version` (`None`) refuses a daemon below it with `403
    {"error": "outdated", "version", "oldest"}` on every route with a token and on the
    offer; the fetch of a sliced file is not refused (decision 23).** The
    details proposed the field; the answer's shape, where the check sits and how versions
    compare were the builder's. Chosen: after the limits and the HTTPS check, before the
    token, so that a refused daemon changes nothing (it is not even heard); versions
    compared as up to four numbers, a missing one counting as 0; a `User-Agent` without a
    readable version never refused, since a proxy may rewrite it; a setting that is not a
    version refuses nothing. A daemon of phase 5 raises `Outdated`, says "outdated: the relay
    accepts this daemon from version Y on, and this one is X: install the new version of
    the daemon on this computer" and backs off, keeping its token; a daemon as built reads
    a plain `403` and backs off (its client's `_check` raises a plain `RelayError` for a
    `403` it does not know; run with the previous version's client on this version's run
    loop: decisions 22 and 27). To overrule: `outdated_refused` in
    `daemon_app.py`.

14. **Every `daemon_request` line carries `daemon_version`.** The details said the version
    is written "on the daemon's log lines", without a name. Chosen: `daemon_version`, the
    name the telemetry line already gives it, `unknown` when unreadable.

15. **A refusal's line carries the user's display name as `user_name`.** The details say
    every error a user is shown is logged "with its code, the user key and name, the group
    and the job"; the contract lists the fields a line carries when it concerns them, and
    is silent on a name. Chosen: `user_name` on every refusal and every `429` of the page's
    calls, beside `user_key`; other lines carry the user key only. To overrule: `_refused`
    and `_limited` in `service.py`.

16. **An exception's line carries its stack trace as `trace`, its last 4,000 characters.**
    The details say "every exception with its stack trace" and give no length. Chosen:
    `traceback.format_exc()`, cut from the front so that the innermost frames and the
    exception stay (`MAX_TRACE_CHARS`), on `daemon_request_failed` and `tick_failed`.

17. **The older relay (`create_app`) keeps its text lines.** Item 14 asks for the lines in
    the whole service's form. `create_app` is kept for trying printer delivery on one
    machine and is not what the front server runs; its lines go through its own caller.
    Chosen: leave it as built; the form is the contract's `Relay`'s. To overrule: rebuild
    `create_app` on the contract's `Relay` (already wanted by delivery-4's "Not done").

18. **"Every line the suite writes" is checked by a guard around every test, not by one
    test.** The task asks for "a test [that] searches every line the suite writes for the
    access code, the token, the pairing code and the secret keys". Chosen: an autouse
    fixture in `delivery/conftest.py` (`no_secret_in_a_line`, `tests/secret_guard.py`) that,
    in every test of every suite, notes each line the contract's `Relay` hands its caller's
    `log` and each secret that passes through printer delivery in that test (the keys given
    to `Relay`, as given and in hexadecimal; each token it issues; each pairing code offered
    or typed, normalised, in display form and in lower case; each download part; each access
    code and token in a daemon's settings), and fails the test when any line holds any. A
    secret shorter than eight characters is not looked for. `tests/test_secret_guard.py`
    plants each kind on purpose. To overrule: a single test over one whole delivery, as
    before.

19. **Two tests change their printer's access code from `12345678`.** The examples' group id
    (`61a9c0d2e4b7f80012345678`) holds those digits, so the guard found the access code in
    every line naming the group. Chosen: `40917253` in `test_pairing_together.py` and in the
    simulated printer's pairing test; the simulated printer's default is left alone.

20. **The guard watches the contract's `Relay` and the daemon's screen, and not the older
    relay.** The older relay's lines are held by their own tests. The daemon's screen shows
    the pairing code on purpose, so its lines are searched for every secret but the pairing
    code (third review, minor 4: decision 32).

21. **A refused send is not `delivery.job_in_flight` while the printer prints another
    user's job.** Seen while writing the log test: the refusals' order gives
    `delivery.printer_busy` first, as the contract orders them; the test was changed, not
    the code.

Decisions made while fixing the review of pull request #70:

22. **"A daemon made for the previous version" is tested with a client that reads the
    relay as the previous version does.** The plan's "Deploys" asks that such a daemon keep
    working; the documents do not say how to test it, and the previous version's code is
    not kept as a package to run. Chosen: `tests/previous_daemon.PreviousVersionClient`,
    the client of this branch with its sync reading only `job` (so `holds`, `stopping` and
    `token` never reach the run loop, which then neither holds, nor waits at a stop, nor
    renews) and naming itself `penguincam-printer/1.0.0`. Every deploy of
    `test_deploys_together.py` is run again with it, both ways (86 subtests, all whole), and
    `test_keys_together.py` runs it through a planned replacement: old token kept, a send
    printed, listed by `previous_key_daemons`, refused `repair` once the previous key is
    removed. The run loop driving it is this version's: the requirement on the relay is that
    it never removes or changes what an installed daemon reads, which a client dropping the
    new fields tests; how the previous run loop itself behaved at a deploy (for instance the
    fetch's three attempts before decision 12) is not reproduced. To overrule: vendor the
    released daemon's code as a test fixture and drive it instead.

23. **The fetch of a sliced file is not refused for the daemon's version.** The review found
    the documents saying "every route" while the fetch had no check. Chosen: keep the code
    and correct the documents. The fetch carries no token and names no daemon; its address
    is its whole authority. A daemon below the oldest version is refused at its sync and so
    is handed no delivery job; one that already holds a delivery job when the setting is
    raised fetches its file instead of failing a print already sent with
    `delivery.download_failed` (its start gate is still refused). A test now holds it
    (`test_the_fetch_of_a_sliced_file_is_not_refused_for_the_daemons_version`). To
    overrule: call `outdated_refused('download')` at the top of `fetch` in `daemon_app.py`,
    and decide what the daemon does with a refused fetch.

24. **The secret guard notes a daemon's settings each time a field is set**, not only at
    their creation (review, minor 4): `DaemonConfig.__setattr__` is wrapped, which the
    dataclass's own `__init__` goes through too. It does not look for a part of a secret:
    no part has a length both safe to show and sure not to be found by chance in an id, and
    no line of the relay is built from a cut secret. To overrule: `tests/secret_guard.py`.

25. **The review's finding that the clean run counts 44 requests, not 43, is declined.**
    The reviewer read `shop.link.counted` in `test_a_delivery_with_no_deploy_is_whole`
    after `check_whole`, which advances the clock and ticks the loop once more to see the
    printer free for the next send: that sync after the delivery's end is the 44th. The
    deploy test reads `clean.link.counted` without `check_whole` and deploys before each of
    43 requests (43 subtests each way). The test now asserts `== 43` before `check_whole`,
    so the documents' figure is held by a test. Every other finding of the review was
    fixed.

Decisions made while fixing the second review of pull request #70:

26. **The daemon built in phase 5 is version 1.1.0.** The second review found the daemon of
    this branch still named itself 1.0.0, the version the documents give the daemon made for
    the previous version, so the relay showed it outdated, no `oldest_daemon_version` could
    refuse the previous daemon without refusing this one, and the test of the previous
    daemon's version could not fail. The documents give 1.1.0 as the current version
    (`RelaySettings.current_daemon_version`, the contract's examples with `outdated` false)
    and 1.0.0 as the previous one, and are silent on the daemon's own number. Chosen: 1.1.0
    in `penguin_delivery_daemon/__init__.py`, `daemon/pyproject.toml` and `uv.lock`, so that
    the daemon built here is the one the relay calls current. `tests/test_versions_together.py`
    holds it: `VERSION` equals the relay's current version and differs from the previous
    one; this `USER_AGENT` is not shown outdated while `penguincam-printer/1.0.0` is; with
    `oldest_daemon_version` set to the current version the previous daemon is refused and
    this one passes. With the versions apart, `test_deploys_together.py`'s check that every
    request names 1.0.0 now fails when `PreviousVersionClient`'s `User-Agent` override is
    removed (tried by hand: both of its cases and the back-off test of decision 27 fail). To overrule: move `current_daemon_version` and the daemon's `VERSION` together
    (the first test fails when they part).
27. **The previous daemon's reading of `outdated` is run (review, minor 1).** Decision 13
    said a daemon as built reads a plain `403` and backs off, which nothing ran.
    `PreviousVersionClient` now turns `Outdated` into the plain `RelayError` ("sync answered
    403") the previous client raised for a `403` it did not know, and
    `test_a_previous_daemon_refused_as_outdated_backs_off_and_goes_on_when_accepted` refuses
    it for ten minutes: it logs `network: ... retrying in`, never `outdated:`, syncs 15 times
    (its backoff doubling to 60 s) instead of 120, keeps its token, and goes on after a
    deploy that lowers the setting. `DeployShop` takes the relay's `settings` for it. This
    still drives this version's run loop (decision 22).
28. **The test of the refusal names its routes (review, minor 2):**
    `test_a_daemon_below_the_oldest_version_is_refused_on_every_route_with_a_token_and_the_offer`,
    since the fetch is left out (decision 23). No finding of the second review was declined.
29. **A `5xx` on the fetch is held by a client test (third review, blocking 1).** The
    finding was real: turning `_check`'s `RelayUnreachable` for a `5xx` back into a plain
    `RelayError` passed every test, while the details (step 4, and Stopping) say such a
    fetch counts no attempt. The code was right; the test was missing.
    `test_a_5xx_on_download_or_sync_is_the_relay_unreachable_never_a_plain_failure` sends
    `download` and `sync` a 500, 502 and 503, each with a JSON body and with a proxy's HTML
    page, and requires `RelayUnreachable` with no file left; the older
    `test_a_server_error_raises_a_plain_relay_error` asked only for the base class and is
    now `test_a_server_error_raises_the_relay_unreachable`. Under the mutation six subtests
    fail (tried by hand).
30. **The fetch's ten minutes are bounded from above (third review, blocking 2).** Real:
    `>= GATE_WAIT_SECONDS * 3` passed. The test of a relay unreachable for ten minutes now
    also requires the failure before `1000 + GATE_WAIT_SECONDS + BACKOFF_CAP` and exactly 14
    fetches (with no jitter the waits are 5, 10, 20, 40 and then 60 s, so the fetch at or
    after ten minutes is the 14th, 615 s after the first). The mutation fails it.
31. **An answered fetch between two outages starts the ten minutes again (third review,
    minor 1).** The documents were silent. Chosen: the behaviour as built (`unreachable_since
    = None` on an answered fetch), because the answer shows the relay was back, so the next
    outage is a new deploy; the three answered attempts still bound the whole wait (at most
    about three times ten minutes and the backoffs). Held by
    `test_a_fetch_the_relay_answers_starts_the_ten_minutes_again` (an outage, an answered
    failure 435 s in, a second outage, the file 855 s in all), which fails when the reset is
    removed, and written in the details' step 4 and the guide. To overrule: one ten minutes
    per fetch, counted from the first unanswered fetch whatever came between; that test is
    then inverted.
32. **The guard searches the daemon's screen lines (third review, minor 4).** Each line a
    `RunLoop` writes through `log` is noted (the guard makes `RunLoop.log` a property while
    it is installed, as the conftest does for `sleep`, so that `__init__` and its defaults
    stay as written for the wall-clock guard), and searched for every secret but the
    pairing code, which the guard now keeps apart from the others. Three tests in
    `tests/test_secret_guard.py` plant a token, an access code and a secret key on the
    daemon's screen, and one shows the pairing code there is not a finding. The whole fast
    suite, the threads and the property tests pass under it: no daemon line of the suite
    held a secret. Lines the daemon's `__main__` prints outside a run loop (its pairing
    screen, `status`) are not watched; `status` is held by its own tests.
33. **The test bench keeps its settings across a restart (third review, minor 2), and the
    back-off test holds 15 syncs exactly (minor 5).** `Bench.restarted(settings=None)` now
    keeps the relay's settings unless a deploy brings others;
    `test_a_restart_keeps_the_relays_settings_unless_the_deploy_brings_others` fails when it
    does not. `DeployShop.start_new_relay(settings)` passes them on, and the back-off test
    lowers the setting by name (`RelaySettings(dev=True)`) and checks it is lowered. The
    refusals are deterministic (`rand` 0.5): `== 15`, where it was `< 20`. Minor 3, the count
    in the opening paragraph, is brought up to date. No finding of the third review was
    declined.
34. **A cancel during the wait for a relay that does not answer (fourth review, blocking
    1).** The finding was real: the `except RelayUnreachable` branch of `_download` acted on
    a cancel during its pause, but no test held it. Added
    `test_a_cancel_in_the_wait_for_a_relay_that_does_not_answer` in
    `daemon/tests/test_daemon_job_flow.py` (three `RelayUnreachable('download answered
    502')`, a cancel in the first pause; `delivery.cancelled` after exactly one fetch). Seen
    to fail under the reviewer's mutation (4 fetches against 1) and pass as built; the code
    was not changed.
35. **The gate's order and four-part versions held by tests (fourth review, minors 1 and
    2).** `test_the_version_is_checked_before_the_token` (sync, ack, start, ping with a token
    that is not one and version 1.0.9) answers `outdated`, not `repair`: an outdated daemon
    told to pair again would be refused once paired. It fails on all four routes when the
    version check is moved after the token and paired checks.
    `test_a_four_part_or_short_version_below_the_oldest_is_refused` covers 1.0.9.9, 1.0.9.0
    and 1.0 against 1.1.0; it passed at its first run, as the padding was already right.
36. **Versions are ASCII digits only (fourth review, minor 3).** `parse_version` matches
    `[0-9]` where it matched `\d`, so a User-Agent in Arabic-Indic or full-width digits reads
    `unknown` (refused by nothing) instead of being read as a version.
    `test_a_version_in_digits_other_than_ascii_is_not_read` failed before the change (three
    cases) and passes after. `version_from_agent` reads through `parse_version`, so its own
    `\S` needed no change. No finding of the fourth review was declined.

## For the other builders

- **The front server's command that lists the daemons still to be given a new token** is
  not built anywhere. It should call `relay.previous_key_daemons()` (each
  `{"group", "daemon", "printer_name"}`) and print them; the procedure in printer
  delivery's details refers to it as "the front server's command". The architecture's
  "the front server writes a log line each time a previous key is used" is met by the
  relay's `previous_key_used` line through the caller's `log`; the front server writes it
  as any other.
- **New fields and events reach the caller's `log`:** `user_name` on every refusal of a
  page's call, `trace` on `daemon_request_failed` and `tick_failed`, `daemon_version` on
  every `daemon_request`, the events `previous_key_used` and `token_key_moved`, a
  `record_write_failed` with `what` `token_key`, and the `daemon_request` code `outdated`.
- **`RelaySettings` gains `oldest_daemon_version`** (default `None`); the front server goes
  on passing the defaults with `dev`.
- **The daemon's sync answer may carry `token`.** Printer delivery's own route; nothing of
  the front server reads it.
- **The contract's `token_key` and `previous_key_daemons()` mean the key of the token the
  daemon uses, not the key it was last issued under** (decision 2).
  [The relay and its caller](../../../../contracts/relay-caller.md) defines the
  paired-printer record's `token_key` as the key the token was "last issued under", and
  `previous_key_daemons()` as the daemons "whose token was last issued under the previous
  secret key". As built, the record moves only when the daemon first sends a request with
  a token under the current key, so a daemon handed a new token that it has not yet used
  (or failed to save) is still listed. The field's name and shape are unchanged. Whoever
  owns the contract should change the two sentences to "the key that signed the token the
  daemon last used", or rule that the move happens at the issue (then `key_used` writes it
  there).
- **The architecture's "Replacing a secret"** says the procedure is written in the
  repository; for the relay's key it is now in printer delivery's details. Whoever owns the
  architecture may link to it, or move it there.

## Targets missed

1. **Not every test was seen to fail before its code existed.** Written first and seen to
   fail: the limits (the offer's order, one failure, the rest passing because the counts
   were built), the keys on the relay (nine of eighteen failing), the daemon's keys (seven
   of eight), the versions on the relay (seven of fourteen), the log (four of ten), the
   fetch's wait (two). Written after their code and passing at their first run: the joined
   key tests (`test_keys_together.py`, four), the daemon's versions
   (`test_daemon_versions.py`; the client and run loop were changed first), the deploy
   tests (passing at once for `restart`, which is item 13's point: the relay was already
   built to survive it; the `stop_first` and down-relay variants failed and led to
   decisions 11 and 12) and the guard's own tests. Mutations made by hand afterwards, each
   caught: the new token not taken by the run loop (five tests fail), the record's
   `token_key` not moved (five fail), `start_sent` not restored from the record (one deploy
   subtest fails). One mutation was not caught: `start_allowed_to` not restored from the
   record, because the gate's write reads the record and refuses a second yes anyway.
2. **Three stages are never met by a deploy:** `waiting_for_earlier_print` (needs an
   unsettled earlier start), `start_not_shown` (needs a printer slow to show the print on
   fresh pictures) and `waiting_for_person` (a paused print). The 43 moments cover
   `waiting_for_daemon`, `waiting_for_printer`, `downloading`, `uploading`, `starting` and
   `printing`, and the property tests' restarts of the older relay cover the hold.
3. **A deploy is tested in one process on fakes**, with the stand-in printer: never through
   the real front server (its item 10), Cloudflare and Railway, the simulated printer or
   the real H2S. "Stopping" here is the relay's `stop()` and a new `Relay` on the same
   store; the front server's own stop (finishing uploads and downloads) is not exercised.
4. **A deploy that lasts more than ten minutes during a fetch or before the start gate
   still fails the delivery job** (`delivery.download_failed`, `delivery.job_failed`), and
   one of more than three minutes before the daemon collects it fails it as
   `delivery.job_not_picked_up`. Railway's deploys are expected to take seconds; nothing
   has measured them.
5. **"Every line parses as JSON and carries the time and the component"** is tested on the
   relay's side only: the fields are plain JSON and the component is given; the time is
   added by the front server's writer, which is not run here.
6. **"A daemon's error reaches the front server's log with its next telemetry request"**
   (item 14's list) is not built: it is daemon telemetry, item 15.
7. **A daemon as built, on the previous key, is never renewed:** it ignores `token`, so the
   record keeps the previous key and `previous_key_daemons` lists it for the whole week;
   after the key's removal it must be paired again. Only daemons of this version renew.
   (Now tested in `test_keys_together.py` with the client of the previous version.)
8. **"A daemon made for the previous version keeps working" is tested on its protocol, not
   on its whole code** (decision 22): the client drops what phase 5 added to the sync's
   answer, but the run loop is this version's, so a behaviour of the previous run loop
   that this branch changed (the fetch that waited only about thirteen seconds for a relay
   that did not answer, before decision 12) is not run against a deploy. A previous daemon
   whose fetch meets a deploy lasting more than about thirteen seconds may still fail the
   delivery job `delivery.download_failed`.
9. **The fixes of the fourth review (decisions 34 to 36) were merged without a further
   review.**

## Not done

1. **The front server's command that lists the daemons still to be given a new token**
   (decision 5): the front server's, outside `delivery/`.
2. **Daemon telemetry (item 15), the words (item 16) and the session at the H2S (item 17)**:
   not this batch's.
3. **The older relay (`create_app`) left as built** (decision 17): its text lines, its one
   key and its counts for each pairing code stay, for trying printer delivery on one
   machine.

## For the owner to look at

- The new section of the details file,
  [Keys, limits, stopping and the log in phase 5](../../../../delivery/README-details.md#keys-limits-stopping-and-the-log-in-phase-5),
  above all the procedure under its first part, and the guide's new "Built" paragraphs in
  [Replacing the relay's secret key](../../../../delivery/README.md#replacing-the-relays-secret-key)
  and [When the daemon, the relay or the printer goes away](../../../../delivery/README.md#when-the-daemon-the-relay-or-the-printer-goes-away).
- The daemon's new screen lines: "the relay's secret key was replaced: saved the new token
  it gave this daemon"; "outdated: the relay accepts this daemon from version Y on, and
  this one is X: install the new version of the daemon on this computer"; "waiting for the
  relay before fetching the sliced file (...); asking again in N s" (`run_loop.py`).
- The new tests on their own, from the repository's root:
  `timeout -s KILL 300 env -C delivery .venv/bin/python -m pytest -q relay/tests/test_relay_keys.py relay/tests/test_relay_limits.py relay/tests/test_relay_versions.py relay/tests/test_relay_log.py daemon/tests/test_daemon_keys.py daemon/tests/test_daemon_versions.py tests/test_keys_together.py tests/test_deploys_together.py tests/test_secret_guard.py`
- The whole change: `git -C /repos/popcornpenguins/penguin-slicer/.worktrees/delivery diff origin/main --stat`.
