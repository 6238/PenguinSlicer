# Record: delivery-4-rhythms-file-wizard-needs

Batch delivery-4-rhythms-file-wizard-needs, built on Sat 2026-11-28, branch
`printer/delivery-4-rhythms-file-wizard-needs`. It builds items 7 to 10 of the phase 5 list
in [printer delivery's details](../../../../delivery/README-details.md#by-phase):

7. the held wait and the rhythms, the printer not yet heard from, the random wait after a
   restart, on both halves;
8. the sliced file read from the store;
9. Stop following from the sender only, and what the printer's status and the user's own
   work carry;
10. how long a printer has been silent, written once to the paired-printer record and
    cleared at the daemon's next sync.

The relay's half of items 8, 9 and of reading `silent_since` (item 10) was built by
[delivery-2-relay-and-calls](delivery-2-relay-and-calls.md) with the contract's `Relay`;
for those this batch adds the tests their lists asked for that no test held, and moves
their text into the body. What was built is described in the details file under
[The rhythms, the sliced file and the printer's status in phase 5](../../../../delivery/README-details.md#the-rhythms-the-sliced-file-and-the-printers-status-in-phase-5),
and in plain words in the guide's
[The rhythms in phase 5](../../../../delivery/README.md#the-rhythms-in-phase-5),
[Stop following](../../../../delivery/README.md#stop-following),
[How long a printer has been silent](../../../../delivery/README.md#how-long-a-printer-has-been-silent) and
[The sliced file](../../../../delivery/README.md#the-sliced-file).

The code is in `delivery/relay/penguin_delivery_relay/` (`daemon_app.py`, `service.py`,
`relay.py`, `deliveries.py`, `contract.py`) and `delivery/daemon/penguin_delivery_daemon/`
(`run_loop.py`, `relay_client.py`, `__main__.py`). The new tests are
`delivery/relay/tests/test_relay_rhythms.py`, `delivery/relay/tests/test_relay_wizard_needs.py`,
`delivery/daemon/tests/test_daemon_rhythms.py`, `delivery/tests/test_rhythms_together.py`
and `delivery/tests/test_sliced_file_together.py`, with one test added to
`test_daemon_cli.py` and the tests of the old 20-second limit moved to 40. The fast suite
went from 1,485 tests to 1,554 (1,550 after the first review's fixes, and four more after
the second's), then 1,561 after the third review's fixes and 1,563 after the fourth's.

## Decisions made

1. **A daemon asks for its sync to be held, with `"hold": true` in the sync's body; the
   relay never holds a sync that does not ask.** The documents say the relay holds an idle
   daemon's sync and that an installed daemon, which may be much older than the relay, must
   keep working; they are silent on how the relay tells the two apart. A daemon as built
   gives every request a 20 s time limit, so a sync held 55 s would fail for it every time.
   Chosen: only `true` asks; anything else, or nothing, is answered at once as before, and
   the field is never kept as part of the printer's status. To overrule: hold every idle
   sync, after every installed daemon's time limit has been raised.
2. **Every answer of the contract's `Relay` to a sync carries `holds: true` and
   `stopping`.** The documents are silent on how a daemon knows it talks to a relay that
   holds, and on how it knows that a held sync was closed by a restart. Without the first,
   a daemon talking to the older relay (`create_app`, kept for trying on one machine) would
   sync again at once after every answer, about once a second; without the second, it
   could not take the random wait the documents ask for "after a restart". Chosen: `holds`
   tells the daemon to follow the rhythms of phase 5; `stopping` is true for every sync
   the relay answers once `stop()` is called. The client reads each as true only when it is
   `true`. To overrule: `make_daemon_app`'s answer and `RelayClient.sync_answer`.
3. **The rhythms of phase 5 (each second while taking a delivery job, every 10 s while
   printing, the held sync when idle) apply only with a relay that says it holds; with the
   older relay the daemon keeps the rhythm as built** (every 5 s, at most once a second
   while progress moves). The documents describe the two rhythms as "phase 5" and "as
   built" and are silent on a daemon of phase 5 talking to the older relay. Reason: the
   older relay answers at once, so the held rhythm has no meaning there, and its suites
   (the together run, the simulated printer) stay as built. To overrule: `RunLoop._sync_due`.
4. **The held sync's runner is given to the run loop; without one an idle daemon keeps a
   sync every 5 s.** The documents say the daemon keeps the held sync on a thread of its
   own. Chosen: `RunLoop(held_executor=...)`, with `HeldThread` (a daemon thread for each
   held sync) given by `run`, and `None` by default, which the fast suite's several hundred
   run loop tests keep, so they stay on one thread. A test of `run` checks that it gives
   `HeldThread`. To overrule: make `HeldThread` the default and give the tests a stand-in.
5. **A held sync waits 75 s for its answer** (`RelayClient.HELD_SYNC_TIMEOUT`: the relay's
   55 s and 20 s more, the client's usual limit); every other request keeps 20 s. The
   documents are silent. To overrule: the constant.
6. **Three things end a held wait at once: a send to that daemon, an unpairing of its
   group, and `stop()`.** The documents name the send and the stop. The unpairing is added
   so that the daemon is told `unpaired` at its next sync rather than up to 55 s later. To
   overrule: the `_wake_holds` call in `Relay.unpair`.
7. **What counts as idle for the held wait.** The documents say "while the printer is idle
   and the daemon has no delivery job" and "nothing is held during a print". Chosen: the
   relay holds a sync that asks when it has no job to hand the daemon, the sync carries no
   `job_progress`, the daemon has no delivery job whose record has not ended, and the
   snapshot's `state` is neither `running` nor `paused`; so an unreachable printer, a
   finished or failed last print and a state the daemon cannot read are held too (none of
   them can take a send, and a change of state is posted at once anyway). The daemon asks
   on the same rule (no job of its own, a state other than `running` and `paused`). To
   overrule: `Relay.may_hold` and `RunLoop._sync_due`.
8. **A held sync's answer hands out the job without storing its snapshot again**
   (`PrinterRelay.hand_out`). The daemon may have posted a newer snapshot during the wait
   (a change of state); storing the held one's again at its end would put the older status
   back. The relay's `heard` time of a held sync is its arrival. To overrule: nothing; the
   alternative is a bug.
9. **The random wait after a restart is up to 10 s, `RESTART_JITTER_SECONDS` times the
   injected `rand()`, taken on the answer `stopping: true`, and during it the daemon sends
   no sync at all, a change of the printer's state included.** The details proposed the
   figure and the random source and were silent on a change of state meanwhile. Reason: the
   old process is going and the new one may not be up; a sync then only meets a failure. A
   sync that fails because the old process has gone keeps the wait as built (5 s doubling,
   shortened by up to a quarter). Acknowledgements are not held back by the wait. To
   overrule: let a change of state through in `RunLoop._sync`.
10. **A report is stale when the daemon has been silent for more than 40 s**, so fresh at
    40 s and stale at 41 s, as the details' tests say; the comparison changed from `>=` to
    `>`. `STALE_AFTER_SECONDS` stays one constant, so the older relay goes stale at 40 s
    too. To overrule: a field of `RelaySettings` for the contract's `Relay` alone.
11. **The time of silence is written by the relay's round, so up to 5 s after the two
    minutes, and a write the store refuses is tried again at each round until it is
    written.** The documents say "one write at that moment", that a failing store leaves the
    printer offline with the failure in the log, and are silent on trying again; the
    general rule of the records is that a refused moment is written again at each round.
    A write is skipped when the record already holds that very time, so a recorded time
    that survives a restart is never written again, and a later outage writes its own time.
    To overrule: `Relay._note_silences`.
12. **The clearing of `silent_since` is made at the daemon's sync, before the sync is
    answered, and its failure never fails the sync**; it is tried again at each following
    sync while the record in memory still holds a time. The documents say the next sync
    clears it and a failed clearing is tried again at each following sync. To overrule:
    `Relay.clear_silence`.
13. **The new log lines and fields** (*proposed*, no contract names them): `daemon_offline`
    with `group`, `daemon` and `silent_since` when the time is written; `record_write_failed`
    with `what` `silent_since` when the store refuses it or its clearing; `held_s`, the
    whole seconds held, on the sync's `daemon_request` line. To overrule: the names in
    `service.py` and `daemon_app.py`.
14. **The older relay (`create_app`) keeps its spool directory, its sweep and its 40-minute
    rule.** The details' item 8 said "the spool directory and its sweep go" and the age limit
    "gives way to the front server's rule". The contract's `Relay` never had any of them;
    `create_app` stays as built beside it for the stand-in caller (the decisions of the two
    batches before), so removing them would break the stand-in, the together run and the
    simulated printer's suite. The details and the guide now say the older relay keeps them.
    To overrule: remove them when `create_app` is rebuilt on the contract's `Relay`.
15. **The tests of items 8 and 9 that the details list "through the front server" are
    written against the contract's `Relay` with the daemon's real client through an
    in-process session.** The front server does not run the relay yet (its own item 10).
    To overrule: nothing; the front server's builder runs them when it joins the relay.
16. **A daemon has one held sync at a time on the relay: a new held sync of the same
    daemon ends the earlier one at once** (`Relay.hold_begin`), answered with the job then
    waiting or none, `held_s` 0. Found by the review: `_holds` kept any number per daemon,
    and 120 syncs a minute are allowed, while the contract and the guide count one thread
    per idle daemon. The documents are silent on a second held sync. Reason: a daemon
    re-posting after a proxy cut its connection, or one token used twice, would otherwise
    hold one request thread per sync for 55 s each. A job handed to the ended (probably
    dead) connection is no loss: a repeated sync is handed the same job. The test of
    `stop()` now holds the syncs of two daemons. To overrule: put the set back in
    `hold_begin`.
17. **From the review, declined: the `or self._stopped` of `Relay.may_hold` stays.** The
    reviewer found that removing it survives every test; the mutant is equivalent, since
    `hold_begin` checks the same flag under the lock and a stopped relay then answers with
    no job, which `may_hold` already required. No test can tell the two apart; the guard
    keeps the rule "no sync is held after a stop" readable in the one place that lists the
    rules. To overrule: delete it; nothing changes.
18. **From the review, declined: no lock around the daemon's backoff state** (`_fail`,
    `_succeeded`, `relay_holds`, `quiet_until`), now written by the loop's thread and the
    held sync's. Each is a single assignment, atomic under the interpreter's lock, so no
    value is torn. What remains is order: a held sync that succeeds after a loop sync failed
    resets the backoff, and that is right, since the relay has just answered. The harm the
    reviewer names is a retry sooner than the backoff, bounded by one sync. To overrule:
    take `_lock` in `_fail`, `_succeeded` and `_post_sync`'s writes.
19. **The fixes of the review's blocking findings changed no code**: each was a missing
    test, now written and seen to fail under the reviewer's mutation (the second
    `hand_out` replaced by storing the held snapshot again: the printer reads `free`, not
    `printing`; the first `hand_out` replaced by `None`: the sync sleeps to the fake clock's
    ceiling; the held branch of `_sync_due` returning `False`: no further sync). A fourth
    test covers the review's first minor finding (the `last_sync_at = None` at the end of
    the random wait: removed, a printing daemon syncs 10 s after the last sync, not at the
    wait's end of 2 s).
20. **The second review's blocking finding changed no code either**: a replaced hold's own
    `hold_end` must leave the new hold registered (decision 16), and no test checked it.
    Three tests now replace a daemon's held sync with its re-post and then end the new one
    by a send, by `stop()` and by an unpairing; under the reviewer's mutant (`hold_end`
    deleting the daemon's whole entry) each sleeps to the fake clock's ceiling ("the held
    sync was never answered"), and each passes on the code as built.
21. **From the second review, the `token_collected_at is None` guard of
    `Relay._note_silences` is not redundant: it now has a test.** The relay's memory of
    when it last heard a daemon (`_heard`) is keyed by daemon and outlives an unpairing. A
    daemon unpaired and paired again under the same id has a new record awaiting its token
    while `_heard` still holds the old pairing's last sync; without the guard, the round
    writes `silent_since` and a `daemon_offline` line for a pairing never heard from. The
    test fails under the guard's removal and passes with it. To overrule: clear `_heard`
    at an unpairing, and the guard may then go.
22. **From the second review, declined: the `self.clock.wake()` in `Relay.hold_begin`
    stays.** The mutant is equivalent today, as the reviewer says: the real clock's sleep
    is the event itself, and the new hold's own sleep wakes the fake clock. It stays so
    that a replaced hold is ended by the same two steps as every other ending
    (`_wake_holds`), which keeps a sleeper on any clock from waiting out its 55 s. To
    overrule: delete it; nothing changes.
23. **From the second review, declined: `RunLoop._post_sync` keeps `if not hold` before
    `_sent_progress = progress`.** Equivalent: a held sync never carries progress
    (decision 7), so the assignment would at most set `_sent_progress` to `None`, and that
    value is compared only with the progress of a later delivery job, which carries its own
    job id and differs from the last progress sent either way. The condition says that
    only an unheld sync reports progress, which is the rule a reader looks for there. To
    overrule: delete it; nothing changes.
24. **From the third review: the rhythm follows the last answer of the relay, not the
    first.** The details file said the daemon follows the table "only while the last answer
    said `holds`", and the code did (`relay_holds` set from every answer), but no test held
    it: making the flag sticky survived. A daemon whose relay is replaced by the older one
    (a deploy rolled back) would then send `hold: true` to a relay that answers at once,
    and re-post at every tick, about once a second. A test now has the relay answer
    `holds: true` and then without it: the daemon is back on a sync every 5 s with no
    `hold`, and the sticky mutant fails it. The code is unchanged. To overrule: nothing to
    overrule; the documents already say so, and the guide now says it in plain words.
25. **From the third review: taking a delivery job outranks printing.** The table has a
    row "taking a delivery job: each second" and a row "printing, whoever started the
    print: every 10 s", and the documents did not say which applies when both hold. They
    both hold while a delivery job waits for a free printer during someone else's print
    (step 3 of `handle_job`) and while it is held after its start waiting for evidence
    (step 7): `running_job_id` is set and the snapshot reads `running`. The code asked
    about the job first; I kept that and wrote it down (README-details.md, "The daemon's
    side"; the guide's "The rhythms in phase 5"). Reason: the job's row promises that a
    cancel reaches the daemon within a second, and the user who sent the job is waiting in
    the Send step; at 10 s a cancel would wait up to ten. The cost is six syncs a minute
    more for the length of that wait, for one daemon. A test now holds a job while
    someone else's print runs and expects a sync each second and a cancel within one; the
    reviewer's mutant (the printing branch first) fails it. To overrule: move the
    `state in _GOING` branch of `RunLoop._sync_due` above the job's, and accept cancels up
    to 10 s late while a job waits.
26. **From the third review (minor 1): a sync carrying `job_progress` is never held, and a
    test now says so.** Removing `progress is not None` from `Relay.may_hold` survived
    because the daemon as built never asks to be held while it holds a job. The new relay
    test posts a held sync with the progress of a job the relay does not know as live;
    under the mutant it is held and the test fails. The code is unchanged.
27. **From the third review (minor 2): the `daemon_offline` line is written only by the
    process whose write stored the time.** The reviewer's mutant (the condition replaced
    by `True`) pointed at a real gap beyond it: during a deploy two front server processes
    may both have heard the daemon, and the one whose conditional write fails, on its
    retry, found the time already written by the other and still wrote a `daemon_offline`
    line, since the record it got back was not the one it started from. The documents say
    one line with the one write. `_note_silences` now notes the change made on the last
    attempt and writes the line only when the record returned is that change; a test
    writes the time behind the relay's back and expects no write and no line (it failed on
    the old condition). To overrule: go back to `written is not paired`, and accept two
    lines for one outage during a deploy.
28. **From the third review (minor 3): the clamp of the random wait has a test.** The
    random source is injected, so a source giving 7.5 or -3 is possible in principle; a
    parametrized test expects waits of 10 s and 0 s. The code is unchanged.
29. **From the third review (minor 4), declined: the early return of
    `Relay.clear_silence` stays.** Equivalent, as the reviewer says: `change()` checks the
    same thing and `_update_paired` then writes nothing. It stays as the cheap answer, under
    the lock and with no deep copy of the record, at every sync of a daemon that was never
    silent, which is nearly every sync. To overrule: delete it; nothing changes.
30. **From the third review (minor 5): a token refused on both threads makes one new
    code.** The loop's sync and a held sync, both sent with the old token, can both be
    answered `repair`; each ran `_forget_token` and `_make_new_code`, so the second made a
    second code and the first one shown was dead. This needs no unlucky interleaving: the
    held sync is simply answered after the loop's sync. The answer to `TokenRejected` now
    runs under the run loop's lock, does nothing when the token is already blank, and makes
    the code before blanking the token, so the loop never sees no token and no code
    between the two. A test refuses both in that order and expects one code (it failed
    with `NEWC0DE2`). To overrule: nothing in the documents asks for two codes.
31. **From the third review (minor 6), declined: two daemon processes sharing one token
    are left as they are.** Each one's held sync ends the other's (decision 16), so each
    syncs about once a second, about 120 a minute together, at the per-daemon limit;
    beyond it the relay answers `429` and both back off. The documents are silent. It
    needs a misconfiguration (one config file copied to a second computer, or `run`
    started twice), the relay's thread count stays at one per daemon, and nothing a user
    sees breaks but the printer's status being posted twice. Detecting it would need the
    daemon to carry an identity of its process, a change to the contract's sync. To
    overrule: add such an identity to the sync in the contract and have the relay refuse
    the second process.
32. **From the fourth review (blocking): the guide's figures table said "Stale after 40
    seconds (phase 5; 20 as built)".** Wrong since decision 10: `STALE_AFTER_SECONDS` is
    40 and the only limit, for both relays. The row now reads "Stale after more than 40
    seconds (built, on both relays)". The record's test count was wrong too (1,554 where
    the suite had 1,561) and is corrected above.
33. **From the fourth review (minor 1): the order of decision 30 has a test.** Making the
    code after blanking the token survived every test.
    `test_a_refused_token_has_its_new_code_before_the_token_is_blanked` records the
    pairing code at the moment the blank token is saved; under the swapped order it is the
    old one and the test fails. The code is unchanged.
34. **From the fourth review (minor 2): a refusal of a token the daemon no longer holds
    does nothing.** The guard asked only whether the token was blank, so a held sync sent
    with the old token and refused after the user had paired again would have blanked the
    new, valid token and made a needless code. `_post_sync` now notes the token before the
    request and, on `TokenRejected`, does nothing unless the daemon still holds that very
    token (and holds one at all). A test has the relay take up the new token during the
    held sync and then refuse it; it failed on the old guard (the token was blanked). The
    token noted is the one in memory just before the request, not the one the client put on
    the wire; the two can differ only if a new token arrives between those two lines,
    which leaves the old, rare outcome. To overrule: go back to the blank check alone.
35. **From the fourth review (minor 3), declined: `body.pop('hold')` stays a pop.** The
    reviewer is right that `get` is equivalent today: `bounded_snapshot` keeps only known
    fields, so `hold` never reaches the stored status either way, and no test can tell them
    apart. The pop says at the point of reading that `hold` is a request, not a part of the
    printer's status, and keeps it out of the body `may_hold` is given. To overrule: use
    `get`; nothing changes.
36. **From the fourth review (minor 4): `written is made[0]` is gone.** Redundant, as the
    reviewer says: `_update_paired` returns only after writing a change (a `None` change
    returns at once, a refused write retries and `change` clears `made`, three refusals
    raise), so a change left in `made` is the one written. The condition is now `if made:`
    and the unused `written` is dropped.

## For the other builders

- **The contract's wording on staleness** (from the review): [the wizard and the front
  server](../../../../contracts/wizard-front-server.md) says stale "for 40 seconds" and
  "from 40 seconds after the restart"; the code, the guide and the details' test make a
  report stale only past 40 s (fresh at 40, stale at 41). Whoever owns that contract
  should say "more than 40 seconds"; this batch keeps to `delivery/`.

- **A sync may now be held up to 55 s on the request's thread.** The front server's
  `/printer/` route must not put a shorter time limit on it, and must call `relay.stop()`
  before it stops taking requests so that every held sync is answered at once (the
  contract already says so). Only a daemon that asks (`"hold": true`) is held; an installed
  daemon as built never is.
- **Every sync answer is now `{"job", "holds", "stopping"}`**, where it was `{"job"}`. These
  are printer delivery's own routes; nothing of the front server reads them.
- **A print goes stale past 40 s, no longer 20.** The wizard's "gone quiet" starts there.
- **`silent_since` is now written and cleared**, so after a restart of the front server a
  printer that went offline before it reads `silent_at_least` false with the time counted
  from its last sync.
- **New log events reach the caller's `log`:** `daemon_offline`, and `record_write_failed`
  with a `what` field; the sync's `daemon_request` line may carry `held_s`.
- `RelaySettings` gains no field; the front server still passes its defaults with `dev`.

## Targets missed

1. **Not every test was seen to fail on an assertion before its code existed.** The relay's
   tests of the held wait and of the time of silence (`test_relay_rhythms.py`) were written
   first and each failed for its reason (the held syncs met the fake clock's ceiling, the
   answers lacked `holds` and `stopping`, nothing was written). The daemon's
   (`test_daemon_rhythms.py`) were written first and failed, all eighteen, at the
   construction of the run loop (no `held_executor`) and of the client's `sync_answer`,
   not one by one on an assertion. The joined tests (`test_rhythms_together.py`, four;
   `test_sliced_file_together.py`, two), the tests of items 8 and 9
   (`test_relay_wizard_needs.py`, nine) and the test of `run`'s runner were written after
   the code and passed at their first run; items 8 and 9 were already built. Mutations made
   by hand afterwards, each caught: the wake of a held sync at a send removed (three tests
   fail, one of them joined), staleness at `>=` 40 (one fails), the clearing of
   `silent_since` removed (two fail), the random wait after `stopping` removed (four fail,
   one joined), the 10 s rhythm while printing made 5 s (two fail).
2. **"An idle daemon makes about one request a minute over an hour" is measured on the
   daemon with a stand-in relay** (60 to 70 requests over an hour of fake time), not
   through the contract's `Relay` for an hour; the joined tests play one held round, a
   send during one and a deploy.
3. **"Again at once" is at the loop's next tick**, within a second (`TICK_SECONDS`), not the
   instant the held sync is answered.
4. **A change of the printer's state during the random wait after a deploy waits up to
   10 s** (decision 9), where the table says a change is synced "at once, whatever else is
   going on".
5. **The spool directory, its sweep and the 40-minute rule are not removed** from the older
   relay (decision 14), where the details' item 8 said they go.
6. **Nothing of this batch has been held through Cloudflare and Railway, measured on the
   hosted front server, run against the real printer or run on Windows.** The figure of about
   fifty idle daemons for 100 threads stays unmeasured.
7. **The tests the details list "through the front server" run against the contract's
   `Relay`** (decision 15); the front server's own checks of a send (the two hours, `410`,
   storing the file afresh) are not tested here.
8. **The fourth review's fixes (decisions 32 to 36) were merged without a further
   review.**

## Not done

1. **The measurements of capacity**: the front server's memory with fifty held syncs, and
   whether a held sync passes Cloudflare and Railway unheld. Both need the hosted front
   server running the relay, which is the front server's item 10 and phase 3's hosting.
2. **Removing the spool directory and the 40-minute rule from the older relay**
   (decision 14): left until `create_app` is rebuilt on the contract's `Relay`.
3. **A held wait in the older relay**: not built, by design (decision 3); a daemon talking
   to it keeps the rhythm as built.

## For the owner to look at

- The moved section of the details file,
  [The rhythms, the sliced file and the printer's status in phase 5](../../../../delivery/README-details.md#the-rhythms-the-sliced-file-and-the-printers-status-in-phase-5),
  and the guide's [The rhythms in phase 5](../../../../delivery/README.md#the-rhythms-in-phase-5)
  with its new "Built" paragraph.
- The daemon's line after a deploy, "the relay is stopping (a new version of PenguinSlicer
  is starting); syncing again in N s": `_post_sync` in
  `delivery/daemon/penguin_delivery_daemon/run_loop.py`.
- The new tests on their own:
  `timeout -s KILL 120 delivery/.venv/bin/python -m pytest -q delivery/relay/tests/test_relay_rhythms.py delivery/relay/tests/test_relay_wizard_needs.py delivery/daemon/tests/test_daemon_rhythms.py delivery/tests/test_rhythms_together.py delivery/tests/test_sliced_file_together.py`
  from the repository's root.
- The whole change: `git -C /repos/popcornpenguins/penguin-slicer/.worktrees/delivery diff origin/main --stat`.
