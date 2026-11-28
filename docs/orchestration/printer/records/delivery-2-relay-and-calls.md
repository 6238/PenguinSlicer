# Record: delivery-2-relay-and-calls

Batch delivery-2-relay-and-calls, built on Sat 2026-11-28, branch
`printer/delivery-2-relay-and-calls`. It builds items 2 and 3 of the phase 5 list in
[printer delivery's details](../../../../delivery/README-details.md#by-phase):

2. the relay as the contract's `Relay` of
   [the relay and its caller](../../../../contracts/relay-caller.md), with the store, the
   sliced files, the clock, the log and the secret keys its caller supplies, `daemon_app`,
   `start`, `stop` and `tick`, and the delivery job's record in the store;
3. the calls for the page's printer requests, each answering the bodies of
   [the page's contract](../../../../contracts/wizard-front-server.md#the-printer-from-phase-5),
   checked against its example files.

What was built is described in the details file under
[The contract's Relay](../../../../delivery/README-details.md#the-contracts-relay), and in
plain words in [the guide](../../../../delivery/README.md#in-phase-5-records-in-a-store-the-front-server-supplies).
The code is in `delivery/relay/penguin_delivery_relay/` (`service.py`, `daemon_app.py`,
`records.py`, `contract.py`, `store.py`, `testing.py`) and its tests in
`delivery/relay/tests/test_relay_service.py` on the fakes of
`delivery/relay/tests/service_fakes.py`. The fast suite went from 1,209 tests to 1,380.

## Decisions made

1. **The engine as built is the `Relay`'s working memory.** The documents say what the
   `Relay` must do, not how. Chosen: `PrinterRelay` and `Delivery` keep the snapshots, the
   job slots and the reports as before, keyed by daemon id through a new `key=` argument
   (`create_app` still keys by pairing code), and the `Relay` adds the records, the page's
   answers and the log around them. Reason: the engine's rules (the start gate, the hold,
   staleness, the endings) are tested by some 1,200 tests and the property tests; a rewrite
   would lose that. To overrule: a new engine for the `Relay`, with the tests of the code as
   built moved onto it.
2. **`create_app` and its routes for pages are kept as built, not rebuilt on the new
   calls.** The details' item 3 said they are "kept only for the stand-in caller of Try it
   on one machine, rebuilt on the new calls, and for the tests". Chosen: kept as they are;
   see Not done. Reason: rebuilding them moves several hundred tests, the together run and
   the simulator suite onto a pairing the daemon's side (item 4) does not yet make. To
   overrule: rebuild `create_app` on `Relay` once item 4 gives the daemon its id.
3. **The as-built caller's `SlicedFile` is renamed `CallerFile`.** The contract fixes
   `from penguin_delivery_relay import SlicedFile` as its own six-field object; two
   different things may not share a name. To overrule: another name for the old one.
4. **The relay's half of pairing is built now** (part of item 4), because `pair`'s four
   answers and the printer object's `pairing` cannot be made without it: offers kept in
   memory, the paired-printer record written at the typing, the token collected at the next
   offer, and a record not collected within fifteen minutes removed by `tick`. The daemon's
   half is left to item 4. To overrule: nothing; item 4 builds on it.
5. **An offer counts as made now for 90 seconds** (`RelaySettings.offer_fresh_s`). The
   documents say "a daemon is offering the code now" and that a daemon offers every thirty
   seconds, and are silent on how long one offer lasts. Three rounds lets one lost offer
   pass. To overrule: the field.
6. **A daemon that offers no daemon id gets one made from its code**
   (`d` and the first sixteen hexadecimal digits of a SHA-256 of the code). The daemon as
   built sends only its code; the contract's record needs a daemon id. Its code lasts, so
   the id is the same at every offer. To overrule: refuse offers without a daemon id once
   item 4's daemon is the only one.
7. **A printer that sends no name is named `Bambu Lab <model>`, or `Bambu Lab printer`
   with no model.** The contract says a printer with no name is named by its model ("Bambu
   Lab H2S") and is silent on neither. To overrule: one constant, `UNNAMED_PRINTER`.
8. **A code whose token was collected is remembered as used, in memory, and its offer
   ignored after.** The contract says a used code is wrong; an as-built daemon whose token
   is lost offers its lasting code again, which would make the used code typeable again.
   Memory only, since the documents keep nothing about offers in the store. To overrule:
   drop `_used`; item 4's daemon makes a new code anyway.
9. **The printer object's `daemon` is `null` until the daemon collects its token.** The
   contract says `null` "while the relay has heard nothing from the daemon since the front
   server started", and its example of a fresh pairing (`printer-paired.json`) shows `null`
   although the daemon has offered. Chosen: the offers before collection are a stranger's;
   the collecting offer and every request with the token count. To overrule: count offers,
   and change the example.
10. **The token is `{"daemon", "group"}` signed with salt `penguinslicer-daemon-token`.**
    The details say the token names the daemon and its group, and fix no form. A token of
    the code as built does not verify, so such a daemon is told `repair` and offers its
    code again. To overrule: another payload in `Relay.issue_token` and `read_token`.
11. **`403 {"error": "unpaired"}` is built** for a token that verifies while its group's
    record does not name the daemon, as the details proposed. The daemon as built reads it
    as a failure and tries again after its wait; its own message is item 5's. To overrule:
    answer `401 repair`.
12. **The download address is `/printer/download/<delivery>/<download>`.** The details keep
    "the token in the path" and put its unguessable part in the record. With the delivery
    id in the path, a fetch after a restart finds its record (by listing
    `printer/deliveries/`) before the daemon's next sync loads the group. The id is no
    secret; the 32 digits remain the whole authority. To overrule: `/printer/download/<download>`
    with an index of downloads read from every group's records at start.
13. **A send holds the printer's slot unpublished while its record is written.** The
    contract says a send that raises `StoreUnavailable` creates no delivery job, and the
    relay may hold none of its locks while it calls the store. Chosen: `claim_job(published=False)`
    reserves the slot (so two sends cannot both win), the record is written with
    `if_absent`, then `publish_job` lets the daemon have it; a failed write takes it back
    with `forget_job`. To overrule: hold a lock for each group across the write.
14. **Which moments are written before their answer** (settled again after the review).
    The contract says every moment that must outlast a restart is written before it is
    answered. Chosen: the send, the cancel (`cancel_asked_at`, before the engine is told)
    and the gate's yes are written first and refuse on a failing store; `collected_at`,
    `start_sent_at` and an end that a sync or an ack brings are written before the daemon is
    answered, and a refused write answers it `503 {"error": "store unavailable"}`, which it
    repeats after its wait; the end a `stop_following` makes raises `StoreUnavailable` when
    it is not written. The engine has moved by then and is not rolled back: a repeated sync
    is handed the same job, and settles every delivery job of its daemon whose record has
    not ended (`live_of_daemon`), which writes the moment; a repeated ack, which the engine
    no longer recognises (it holds the job no more), is known by `_acks_unwritten` and is
    answered `200` once its moment is written. `_acks_unwritten` is one process's memory:
    a repeated ack that lands on another front server process is answered `200` there
    too, since that process's engine still holds the job and writes the moment; only a
    process with neither the job nor the note answers `404`. A cancel's end is not made strict: its
    `cancel_asked_at` is written already, and a restart ends the delivery job cancelled from
    it. The ends no request brings (deadlines, the day without word) and the end at a fetch
    that met `SlicedFileGone` are written as they happen. Every refused moment is still
    written again at each `tick`. A strict settle writes every delivery job the engine has
    touched since the last settle, not only the request's own (after the third review): a
    sync, an ack or a stop-following can be answered `503` (or raise) because another
    delivery job's write failed; its repeat is answered, and the round writes the other one
    again. To overrule: roll the engine back on a failed write, which the engine as built
    cannot do; or make the strict settle raise for the request's own delivery jobs only.
15. **Two writers of one record are kept apart by the store's marker.** `_update` writes
    with `if_marker` on the marker last read; on `ConditionFailed` it reads the record
    again and works the change out again, up to three times, then raises
    `StoreUnavailable`. This is what makes two processes at the gate give one yes. To
    overrule: the count of attempts.
16. **A group's id that is not plain is hashed in a record's name.** The contract writes
    `printer/paired/<group>.json` and limits names to letters, digits, `-`, `_`, `.` and
    `/`. Chosen: an id of letters, digits, `-` and `_` (at most 200) is used as it is,
    any other as `g` and its SHA-256, so that no id can name a path outside its folder;
    the record holds the id as given. To overrule: `records.group_part`.
17. **`store_tests` is a dict of name to a function of one new empty store.** The contract
    names `penguin_delivery_relay.testing.store_tests` and not its form. A dict lets a
    caller parametrize pytest over the names. Every name used begins `printer/`. To
    overrule: a class to subclass.
18. **`FolderStore` keeps its conditions with one lock of its own.** The contract says it
    "meets the same rules". Its writes are whole (a file beside it and a rename); its
    conditions hold within one process only. To overrule: a lock file, if a test ever runs
    two processes on one folder.
19. **The words of the limits.** The contract's examples give the sentences of three
    limits; the fourth (sends, cancels, stop-followings and unpairings) has none. Chosen:
    "Too many sends and other changes to the printer.", with the detail "10 sends, cancels,
    stop-followings and unpairings from this user in the last minute, the limit; retry
    after N s". To overrule: one string in `service.py`.
20. **Wrong codes are counted on a wrong answer only, and looked at before each `pair`.**
    The contract's `429` comes "when the user's tenth wrong code this minute has been
    answered". Chosen: `RateLimiter.blocked` (new, counts nothing) is asked first, so that
    once ten wrong codes are answered even the right code waits out the minute. To
    overrule: let a right code through while blocked.
21. **A refusal of a send carries no `where`.** The code as built gives the send's refusals
    `where: {"stage": "send"}`; the contract's busy example has none (its record's decision
    44). Chosen: the `Relay` drops that `where`; the routes as built keep it. To overrule:
    drop the stage from `CODES` and change the tests as built.
22. **A failed print's final report keeps the figures of the report that failed it.** The
    contract's `last_print.layer` is "the last layer the printer reported for it", and its
    example has layer 51 from the failing report; as built the engine kept the figures of
    the report before. Chosen: `print_report` stores the figures of an `error` report
    before it fails the job. To overrule: one line in `deliveries.py`.
23. **The codes' sentences and the stage labels lose "student", "mentor" and "team" now.**
    That is item 16, but this batch's calls hand those sentences to a page, and the rule of
    the work forbids them there. Chosen: "an administrator" for "a mentor", "who" or "this
    group" for "team"; the two stage labels the contract fixes in other words
    (`waiting_for_daemon`, `downloading`) are now the contract's. The rest of each sentence
    is item 16's. To overrule: revert `errors.py` and the two labels.
24. **`stopped_following` and `given_up` are told apart by who ended it.** Both are the
    engine's `delivery.outcome_unknown`. Chosen: an end made by the sender's
    `stop_following` call is `stopped_following`; every other (the day without word, a
    printer's record gone) is `given_up`. To overrule: carry the reason in the engine.
25. **A token under the previous key is accepted.** That is half of item 11; renewing it is
    not built. `previous_key_daemons` reads every paired-printer record at each call. To
    overrule: nothing; item 11 adds the renewal.
26. **A repeated cancel of a marked delivery job makes no new report.** The engine as built
    emitted a new report at each cancel. Chosen: the `Relay` answers `202` with the report
    unchanged, so that the repeat "answers as the first". To overrule: call the engine again.
27. **A final report whose `sliced_file_kept` cannot be reckoned is no report.** The
    contract says every final report carries it. Chosen: when `sliced_files.expiry`
    raises, the listener is told `None` (the stream closes and the page reopens it), with a
    `listener_closed` line. To overrule: send the report with `null`.
28. **`stop()` fails when the relay's thread has not ended within 10 s** (`RuntimeError`).
    The contract says `stop` returns once all is done; the earlier batch's rule is that a
    ceiling fails rather than carries on. To overrule: carry on and write a line.
29. **The relay may be made any number of times in one process.** The contract says "it may
    be made once in a process"; the front server's builder read it as "needs to be made only
    once" and makes one for each application. Chosen: no check. To overrule: refuse a second.
30. **The tests compare answers to the example files whole where the examples' story can be
    played, and by shape elsewhere** (`same_shape`: the same keys at every level, the same
    kind of each value that is not null). Ids are random and several sentences are item
    16's, so a whole comparison is not possible for every file. To overrule: give the relay
    a seeded random source for ids.
31. **The tests use a daemon id of sixteen digits where the examples have fifteen.** The
    examples' `d3f8a61c09b27e45` has fifteen hexadecimal digits; the contract says sixteen,
    and the contract wins. See For the other builders.
32. **A call that raises `StoreUnavailable` takes back its counts toward the limits**
    (after the review). The contract says such a call "has changed nothing". Chosen: each
    page's call that counts (`printer`, `mine`, `send`, `delivery`, `cancel`,
    `stop_following`, `unpair`) runs under `_uncounted_on_store_failure`, which notes the
    counts `_hit` makes on its thread and hands them back (`RateLimiter.give_back`, new)
    when the call raises. A window that closed in between is left alone. Wrong codes are
    counted after every store read of `pair`, so they need nothing. To overrule: count after
    the write, which would move each limit's check below the reads it guards.
33. **A delivery job whose record has gone is forgotten** (after the review). The contract
    says `listener(None)` is called once "when the delivery job's record has gone". Chosen:
    when a write finds the record gone, `_record_gone` drops the delivery job from the
    relay's memory and the engine's (`forget_job`), writes `record_gone` and tells each
    listener `None`; the call raises `StoreUnavailable` (`RecordGone`), and a later call
    naming the delivery job raises `UnknownDelivery`, as for any delivery job not known. A
    daemon then holding it meets `404` at its fetch or ack. That holds for the writes a
    strict `_settle` makes too (after the second review): `stop_following`, a sync and an
    ack whose write finds the record gone raise `RecordGone` once the rest is settled, so
    a stop-following never answers `200` with the report of a forgotten delivery job, and
    the daemon is answered `503`; its repeated sync is handed `{"job": null}` and its
    repeated ack `404`, and the printer takes a new send. The choice between raising
    `RecordGone` and raising `UnknownDelivery` at once was made for the first, because it is
    what the details file already said, and because the page's repeat of a `503` then meets
    `UnknownDelivery` anyway. As in decision 14, the strict settle raises for another
    delivery job's gone record too (after the third review): the request is answered `503`
    once, and its repeat is answered. Reason: a record is gone only
    after another process removed it a day after its end, or by hand; keeping the delivery
    job would have the relay try to write it at every round for ever. To overrule: write
    the record again from memory.
34. **A stop-following repeated after a failed write keeps its sender's end.** The engine
    answers a repeat `final`, and the relay as first built then cleared
    `stopped_by_sender`, which would have recorded the end `given_up`. Chosen: a repeat of
    a stop-following keeps it. To overrule: nothing; it is the fix of a bug the new test
    found.
35. **The sliced file's name in `Content-Disposition` is quoted by Werkzeug** with its
    control characters left out (after the review's minor finding 4). To overrule: one line
    in `daemon_app.py`.
36. **The subscription test against `printer-delivery-events.txt` compares by shape, with
    `fraction` and `expected_s` allowed to be absent.** The example's `starting` report has
    a `fraction` the engine leaves out, since it cannot know it; the progress report's
    contract says such a field is left out, never invented. To overrule: give the
    `starting` stage a fraction in the engine.
37. **The review's minor finding 1 (tests written after the code) is declined as a change.**
    A test cannot be written first after its code exists; what can be done is to find the
    gaps the order left, which the review's mutations did, and close each with a test seen
    to fail under its mutation (findings 2 and 3, and minor finding 2's two guards). It
    stays under Targets missed 1. To overrule: a mutation pass over the rest of
    `service.py` and `daemon_app.py`.
38. **The second review's findings** (Sat 2026-11-28). Blocking finding 1 (the
    `forget_job` of `_record_gone` untested): the test of a gone record now checks that the
    daemon's next sync is handed nothing and that a new send is taken; it fails with the
    `forget_job` line deleted. Blocking finding 2 (a stop-following answered `200` with a
    non-final report when its write found the record gone): fixed as decision 33 now says,
    with a test of the stop-following and one of the ack, each seen to fail before the fix.
    Minor finding 2: the `delivery.ended is None` branch of `_stop_following_ended` was dead
    (every caller has settled strictly, and a failed or gone write has raised), so it was
    removed rather than tested. Declined: minor finding 1, the `continue` after a gone
    write in `_settle`, is kept although deleting it changes nothing a test can see, since
    `_record_gone` has already taken the listeners away; it says what happens without
    relying on that. Minor finding 3 is now written in decision 14. Minor finding 4 is
    declined as in decision 37. Minor finding 5: `origin/main` had moved by this round,
    and was merged into the branch.
39. **The third review's findings** (Sat 2026-11-28). The code was right in each; the
    tests were missing, and each new test was seen to fail under the reviewer's mutation.
    Blocking finding 1: a start that meets a cancel another process wrote is now tested
    (`test_a_start_that_meets_a_cancel_written_by_another_process_is_refused`, which fails
    with the gate's `cancel_asked_at` check made `if False:`), and listed under "Two
    processes at once" in the details file. Blocking finding 2: the test bench's log
    function takes `once(event, action)`, which runs an action as the relay writes that
    event's line; the relay already wrote its `subscribe` line between `first` and joining
    the list, outside its lock, and a comment there now says the tests rely on it. Two
    tests make a report in that window, a running one (downloading) and a final one, whose
    `sliced_file_kept` is checked; both fail with the hand-over's condition made false.
    Minor findings 1 and 2: a test of the same slice sent by another user (`409`
    `delivery.job_in_flight`, no repeat) and one of a record ended `vanished` (refused,
    `record_unreadable`); each fails with its check deleted. Minor finding 3: written in
    decisions 14 and 33 and in the details file, not changed in the code. Minor finding 4:
    the figures of Targets missed 8 measured again. Minor finding 5: declined as in
    decision 37; Targets missed 1 now names this round. Minor finding 6 (`_restore`'s
    cancel without `collected_at is None`) is equivalent today, as the reviewer says, and
    has no test.
40. **The fourth review's findings** (Sat 2026-11-28). The code was right in each; the
    tests were missing, and each new test was seen to fail under the reviewer's mutation.
    Blocking finding 1: a relay outside `dev`, its daemon paired over HTTPS, is sent a valid
    token over plain HTTP on each of sync, ack, start and ping; each is answered `403`
    `{"error": "HTTPS required"}` with one `https_required` line, and the same request over
    HTTPS passes (four cases fail with `refusal = None` in `gate`). Blocking finding 2: a
    start whose `instance` is missing, `null`, a number or a list is answered `400` with
    `delivery.start_without_instance` and gives no yes, and a start of an unknown delivery
    job is `404 {"error": "unknown job"}` (each fails with its branch made `if False:`).
    Blocking finding 3: a ping is answered `{ok, waiting, online}`; a ping with no token or
    a token that does not verify is `401 repair` (fails with the ping's refusal check
    deleted); a ping to a daemon silent 121 s leaves the printer object `offline` and a
    send refused `delivery.daemon_silent`, and a ping, an ack and a start from a daemon
    that never synced leave a send refused `delivery.daemon_never_reported` (both fail with
    `sync=True` in `gate`). Targets missed 8 is corrected and measured again. Minor finding
    1: each `429` of the token routes and of the download, and each `503` of the gate, the
    offer, a fetch whose job must be read from the store and a fetch whose sliced files
    fail, has a test, on settings with a limit of one and on the failing fakes. Minor
    finding 2 is declined: deleting `found[1] != daemon` from `offer` changes nothing a
    caller can see, because `_update_paired` checks the daemon again under the record's
    marker, so no test can tell the two apart; the check is kept because it refuses early,
    without a write, and says what the offer requires.

## For the other builders

- **The examples' daemon id is one digit short.** `d3f8a61c09b27e45`, in
  `contracts/examples/relay-caller/*.json` and `printer-already-paired.json`, has fifteen
  hexadecimal digits; the contract says `d` and sixteen. The real relay refuses fifteen.
  The contract's examples want a sixteen-digit id (this batch kept to `delivery/` and did
  not change them).
- **`relay.daemon_app` is a Flask application**, callable as WSGI; a test can use
  `relay.daemon_app.test_client()`. It answers JSON for every path under `/printer/`,
  including `404 {"error": "not found"}` for an unknown one.
- **`penguin_delivery_relay.testing.store_tests`** is a dict: run
  `store_tests[name](new_empty_store)` for each name. Every name begins `printer/tests/` or
  `printer/elsewhere/`. Two of the tests write from eight threads at once.
- **The `429` of a send, a cancel, a stop-following and an unpairing** has the message "Too
  many sends and other changes to the printer." (no example file holds it yet).
- **A listener may be called during `subscribe`**, before it returns, with a report made
  between the first report and the subscription; and it is called with `None` when the
  relay cannot reckon `sliced_file_kept` for a final report.
- **`pair` normalises a code that is an int** as the code as built does; the front server's
  `400` for a code that is not a string comes first.
- **The printer object's `daemon` is `null` while `pairing` is `awaiting_daemon`.**
- **`stop()` may raise `RuntimeError`** when the relay's thread has not ended within 10 s.
- **A user's tenth wrong code in a minute blocks even the right code** for the rest of
  that minute (decision 20): the wizard shows `429` "Too many wrong codes." to a user who
  then types the right one. That is within the contract; the wizard's builder should
  know it.
- **`stop_following` may raise `StoreUnavailable`** when its end could not be written or
  its record was found gone, and a listener is told `None` when its delivery job's record
  has gone; the page's repeat of either is the usual one (after a gone record it meets
  `UnknownDelivery`).

## Targets missed

1. **The tests were mostly not written first.** The code of this batch was written before
   most of its tests; the tests were then run against it and passed. Each was not seen to
   fail before its code existed. Instead four changed checks were broken by hand and each
   was caught: the start gate's check of another process's yes (two tests fail), the
   `silent_at_least` of a restart (one) and the sender's check in `_own` (one). Nine tests
   did fail at their first run, against the code as it then was (the example's `daemon`
   field, the used code, the body limit, the failed layer), and the code was changed.
   After the review, every test added for a fault (the review's findings 4, 5 and 6 and
   minor findings 4 and 5) was written first and seen to fail for the finding's reason.
   Where the code was already right, the tests of findings 2 and 3 and of minor finding 2
   were seen to fail under the reviewer's mutations; the two of finding 1
   (`printer-free.json` and the events file) and those rewritten for minor findings 6 and 7
   hold code that was right and were not seen to fail. The third review found two more
   gaps of this kind by mutation (a start meeting another process's cancel, and a report
   made inside `subscribe`) and two small ones; their tests were added and each was seen
   to fail under its mutation (decision 39). The rest of `service.py` and `daemon_app.py`
   has had no mutation pass of its own.
2. **A print goes quiet after 20 seconds, not the contract's 40.** `current.stale` and a
   report's `stale` come from the engine's `STALE_AFTER_SECONDS`, which item 7 changes.
3. **Ends that no request brings are written as they happen.** After the
   review, every moment a daemon's request or a page's call brings is written before it is
   answered (decision 14). Still written as they happen, and tried again every 5 s when the
   store refuses: a deadline passed, the day without word, the end at a fetch that met a
   sliced file gone, and the end of a cancelled delivery job (whose `cancel_asked_at`
   is written first, so a restart still ends it cancelled). A restart between the refusal
   and the next round loses that end: the delivery job is followed again from its record
   until the engine ends it again.
4. **Several sentences differ from the example files.** The busy refusal names the file
   with its extension ("…-1625.gcode.3mf" where the example has "…-1625"), and
   `delivery.outcome_unknown` says "the printer service" where the example says
   "PenguinSlicer". Those answers are checked in shape only; the words are item 16's.
5. **What the relay knows of used codes and of other groups' codes is one process's.** A
   used code is remembered in memory only, and the index of the hashes in other groups'
   records is read once and then kept by the relay's own writes. After a restart a daemon
   as built, whose code lasts, can offer its used code again, and a user can type it again
   for an unpaired group. Item 4's daemon, which makes a new code every fifteen minutes,
   closes this.
6. **A code's fifteen minutes are not counted by the relay.** An offer lasts 90 s after its
   last repeat, however long ago the code was first shown.
7. **An idle daemon still syncs every five seconds**, about twelve requests a minute where
   the design wants about one: the held wait is item 7.
8. **Branch coverage of the new modules is below the rest of the relay's**: `service.py`
   92 %, `store.py` and `records.py` 89 % (measured again Sat 2026-11-28 after the fourth
   review, with `make -C delivery coverage`, 1,405 tests), against 97 % to 100 % for
   the modules as built; `relay.py` fell to 97 % with its new methods. `daemon_app.py` is at
   98 %: of its lines only the relay's own `500` (lines 137 to 140) is never run. Before
   the fourth review it was at 86 %, and its untested paths were not only store failures:
   they were also the HTTPS refusal on the routes that carry a token, the start's `400`
   and `404`, the whole ping route, the `429`s of the token routes and of the download, and
   the `503`s of the gate, the offer and the fetch; each now has a test (decision 40). The
   paths left in `service.py`, `store.py` and `records.py` are mostly store failures inside
   a store failure and records refused for a malformed field.
9. **`FolderStore`'s conditions hold within one process only** (decision 18).
10. **The fourth review's fixes were merged without a further review.** That round was the
    last: its new tests (decision 40) were checked by the fixer's own mutations only.

## Not done

1. **`create_app`'s routes for pages are not rebuilt on the new calls** (decision 2). The
   stand-in caller of Try it on one machine, the together run and the suite against the
   simulated printer still drive the relay as built, keyed by pairing code; none of them
   runs the contract's `Relay`. Rebuilding them needs item 4's daemon (its daemon id), and
   moves several hundred tests.
2. **The rest of items 4 to 17**, as
   [What the contract's Relay leaves to the later items](../../../../delivery/README-details.md#what-the-contracts-relay-leaves-to-the-later-items)
   lists: the daemon's half of pairing and its unpaired message; the held wait, the
   rhythms and staleness at 40 s; writing and clearing `silent_since`; renewing a token
   under the previous key and its log line; refusing old daemons; daemon telemetry; the
   rest of the words; the session at the H2S.
3. **No test runs the real relay inside the front server.** That is the front server's own
   item 10.
4. **`RelaySettings` has no fields for daemon telemetry** (item 15 adds them).

## For the owner to look at

- The whole change: `git -C /repos/popcornpenguins/penguin-slicer/.worktrees/delivery diff origin/main --stat`.
- The new section of the details file,
  [The contract's Relay](../../../../delivery/README-details.md#the-contracts-relay), and
  the guide's [In phase 5: records in a store the front server supplies](../../../../delivery/README.md#in-phase-5-records-in-a-store-the-front-server-supplies)
  and [What is built and what is not](../../../../delivery/README.md#what-is-built-and-what-is-not).
- The words changed in the codes' sentences (decision 23):
  `git -C /repos/popcornpenguins/penguin-slicer/.worktrees/delivery diff origin/main -- delivery/relay/penguin_delivery_relay/errors.py`.
- The tests: `make -C delivery test`, and the new file alone with
  `delivery/.venv/bin/pytest -q delivery/relay/tests/test_relay_service.py`.
