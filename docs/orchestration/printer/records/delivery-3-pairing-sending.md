# Record: delivery-3-pairing-sending

Batch delivery-3-pairing-sending, built on Sat 2026-11-28, branch
`printer/delivery-3-pairing-sending`. It builds items 4, 5 and 6 of the phase 5 list in
[printer delivery's details](../../../../delivery/README-details.md#by-phase), on both
halves (the relay and the daemon):

4. pairing with a code used once, the daemon id, the printer's name and the
   paired-printer record;
5. sending, unpairing, and the daemon refused after an unpairing;
6. a daemon that was off reconnecting with no pairing again.

The relay's half of items 4 and 5 was built by
[delivery-2-relay-and-calls](delivery-2-relay-and-calls.md) (its decision 4). This batch
adds what that batch left: the daemon's side of pairing, the code's fifteen minutes
counted by the relay, the daemon's own words when it is unpaired, and the tests of both
halves together. What was built is described in the details file under
[Pairing, sending and unpairing in phase 5](../../../../delivery/README-details.md#pairing-sending-and-unpairing-in-phase-5),
and in plain words in the guide's
[Pairing in phase 5](../../../../delivery/README.md#how-a-group-and-a-daemon-are-paired) and
[A daemon that was switched off](../../../../delivery/README.md#a-daemon-that-was-switched-off).

The code is in `delivery/daemon/penguin_delivery_daemon/` (`pairing.py`, new; `config.py`,
`run_loop.py`, `relay_client.py`, `__main__.py`, `paths.py`) and
`delivery/relay/penguin_delivery_relay/` (`service.py`, `contract.py`). The tests are
`delivery/daemon/tests/test_daemon_pairing.py` (new), `delivery/tests/test_pairing_together.py`
(new, both halves on the contract's `Relay` with the stand-in printer),
`delivery/simulator/tests/test_simulated_pairing.py` (new, against the simulated printer),
and additions to `test_daemon_cli.py` and `relay/tests/test_relay_service.py`. The fast
suite went from 1,405 tests to 1,457 (run twice in random order, and by `make test`, on
Sat 2026-11-28); the simulator and threads suites from 42 to 43; the property tests pass.
After the fixes of the third review the fast suite has 1,476 tests, passed twice in
random order on two workers; the simulator and threads suites pass, 43.

## Decisions made

1. **Where the pairing code lives until its token is collected.** The details say the
   `pair` command makes and shows the code, the daemon offers it every thirty seconds,
   makes a new one after fifteen minutes, and that `config.toml` loses `pairing_code`;
   the guide says the code is kept nowhere once used. They are silent on how `run`, a
   second process, learns the code `pair` made. Chosen: a file of its own,
   `pairing-code.json` in the daemon's home (`{"format": 1, "code"}`, mode 600, written
   whole), written by `pair` and by `run` when a code runs out, read by `run` at each
   round while it has no token, and removed when the token is collected. Reason: it keeps
   the settings file free of any code, lets a `pair` run while `run` is running (after an
   unpairing) be taken up at once, and survives a restart of `run` before the pairing. To
   overrule: have `pair` itself stay running and offer the code, or let `run` make the
   code and show it, with `pair` only finding the printer.
2. **The daemon counts a code's fifteen minutes from its first offer, on the monotonic
   clock, in one process.** The documents say the code is good for fifteen minutes and are
   silent on what a restart of `run` does to the count. Chosen: each `run` process counts
   from its own first offer of the code it found in the file; a restart of `run` gives the
   code a fresh fifteen minutes on the daemon. The relay's own count (decision 3) does not
   restart, so the code still dies at the relay. Reason: the daemon reads no time of day
   (the wall-clock check), and the file's age would need one. To overrule: write the
   time the code was made into its file, and allow that read of the time of day.
3. **The relay counts the code's fifteen minutes too** (`RelaySettings.code_life_s`, 900).
   The previous batch's record listed this as missed (its Targets missed 6). Chosen: each
   offer in the relay's memory keeps the time of the first offer of its code by that
   daemon; a code first offered more than fifteen minutes ago is not on offer however
   often it is repeated; a code typed in time may still be collected later (the record's
   own fifteen minutes apply). An offer is forgotten only once its daemon has been silent
   for fifteen minutes, so that a code repeated past its life stays refused; at sixty
   offers a minute for the relay that is at most some nine hundred offers in memory.
   Reason: a code left on a screen opens nothing, whatever offers it. To overrule: the
   field, or forget offers sooner and accept that a lapsed offer restarts the count.
4. **A daemon as built, offering its lasting code, can pair only within its first fifteen
   minutes of offering to one relay process.** A consequence of decision 3. To overrule:
   exempt offers without a daemon id from the code's life.
5. **A settings file written by the daemon as built is migrated by `run`.** The documents
   say `config.toml` loses `pairing_code` and the daemon gains its id; they are silent on
   an installed daemon. Chosen: `load_config` still reads a `pairing_code` key, into
   memory only; `run` gives such a daemon an id, moves its code to the pairing code's file
   when it has no token, and rewrites the settings without it (`_settle_daemon_id`). A
   daemon as built that already holds a token drops the code and writes no pairing code's
   file, so an unpairing later offers nothing until `pair` writes a new code (the code was
   lasting and widely known; offering it again would let anyone who knew it pair the
   printer). `save_config` never writes a code. To overrule: refuse such a file and ask
   for `pair`.
6. **The printer's name and model come from the printer's announcement on the network
   only.** The details say the daemon reads the name "from the printer's own report". The
   daemon as built reads the name and model only from the printer's SSDP announcement
   (`discover`); the MQTT status document carries neither. Chosen: `pair` keeps what the
   announcement gave in the settings file (`printer_name`, `printer_model`) and sends them
   with each offer; a printer found by its typed address, the usual case on a school's
   network, has neither, and the relay names it "Bambu Lab printer". Nobody types a name.
   To overrule: read the name from another report of the printer, once the session at the
   H2S shows where it is.
7. **"Not the H2S" is a model whose text does not contain `H2S`** (`SUPPORTED_MODEL`,
   ignoring case and spaces); an unknown model says nothing. The text the H2S announces as
   its model is unconfirmed (Bambu printers may announce an internal code). To overrule:
   one constant and `_supported` in `__main__.py`, after the session at the H2S.
8. **`pair` on a paired daemon is decided by its settings holding a token.** The details
   say "`pair` run on a paired daemon"; a daemon that was unpaired has blanked its token,
   so `pair` on it pairs normally. It asks nothing, names the relay and the printer (its
   name, else model, else address) and its serial, and says to unpair in PenguinSlicer
   and use `--fresh`. To overrule: ask the relay whether it is paired.
9. **`pair --fresh` goes through the whole of `pair`**, finding the printer and asking its
   access code again, keeping only the daemon id. The details say it "keeps the daemon id,
   blanks the token and shows a new pairing code". Reason: a fresh start is also how the
   printer behind a daemon is changed. To overrule: skip the printer's questions when the
   settings already hold them.
10. **`--new-code` is removed.** It made a new lasting code; with codes used once, every
    `pair` on an unpaired daemon makes a new code. To overrule: nothing to restore.
11. **A re-run of `pair` on an unpaired daemon makes a new code** and keeps the daemon id;
    the old code's file is overwritten. To overrule: keep a code still in its fifteen
    minutes.
12. **The daemon's answer to `403 {"error": "unpaired"}`.** The details say it says it has
    been unpaired, sends nothing more but its telemetry and waits for `pair`. Chosen: the
    client raises `Unpaired` for that body only, on the sync, the ack, the start gate and
    the ping (another `403`, such as "HTTPS required", stays a plain failure); the loop
    (from the sync, an acknowledgement or the start gate alike, decision 20) blanks the
    token in memory and in the settings file, forgets any code, writes one line
    ("this daemon has been unpaired in PenguinSlicer and sends nothing more to the relay.
    To pair it again, run `python -m penguin_delivery_daemon pair` on this computer and
    type the code it shows into PenguinSlicer, in the printer details"), and then sends
    nothing, queued acknowledgements included, until a code is in its file; every ten
    minutes it repeats that it is not paired and to run `pair`. Blanking the token on disk
    means a restart of `run` waits for `pair` too. To overrule: keep the token on disk and
    ask the relay again at each start.
13. **The daemon's answer to `401 {"error": "repair"}`.** As built it blanked the token and
    traded its lasting code again; with codes used once there is none to trade. The
    documents say only that a daemon off past a key replacement "must be paired again".
    Chosen: it blanks the token, makes a new code at once, writes it to the file, shows
    it, and says that the relay no longer accepts its token and to unpair the printer in
    PenguinSlicer and type the new code. The relay's record still names the daemon, so the
    unpairing is needed before the code can be typed. On one machine, with `create_app`,
    the stand-in caller must present the new code. To overrule: treat `401` like `403`
    and wait for `pair`.
14. **A daemon with neither token nor code says so every ten minutes** (`IDLE_LOG_EVERY`),
    whether the run loop is running or `run` is still waiting before it
    (`wait_for_paired_config`, changed from once a minute after the review: the same state
    is said at the same rhythm), and the first such line after the line that it was
    unpaired comes ten minutes later, not at the next tick. While it waits for a code to be
    typed it says so once a minute (`LOG_EVERY`, as built). The documents fix no rhythm for
    these lines. To overrule: the two constants.
15. **The pairing code is shown as `B6MQ-DN77`**, the as-built display form with a dash;
    the guide's "two groups of four" is met and the relay reads either form. To overrule:
    `format_pairing_code`.
16. **`DaemonConfig.pairing_code` stays, as the code being offered now, in memory only.**
    The details say `config.toml` loses `pairing_code`; the run loop and many tests still
    hand a code in through the configuration object. Chosen: the field stays on the object
    and is never written to the file. To overrule: move it onto the run loop.
17. **A hand edit that puts a number or a list where the settings file wants text is no
    value** (`load_config`). Found while adding the text fields. To overrule: refuse the
    file.
18. **`create_app` and its routes for pages stay keyed by pairing code**, as the previous
    batch left them (its decision 2). Its pairing works with the new daemon unchanged, as
    long as the caller presents the code the daemon shows; the together run and
    [Try it on one machine](../../../../delivery/README-details.md#try-it-on-one-machine)
    still drive it. To overrule: rebuild them on the contract's `Relay`.
19. **The joined tests use the stand-in printer for whole deliveries and the simulated
    printer for pairing, unpairing and a week off.** The batch asks for the simulated
    printer "where a printer is needed". A whole delivery through the contract's `Relay`
    against the simulated printer needs the start and report hand-off of
    `test_simulated_printer.py`'s `run_job`; the whole delivery is tested there against
    a fake relay, and through the contract's `Relay` with the stand-in. To overrule: port
    `run_job`'s hand-off onto the in-process session. The details' tests of "A daemon that
    was off" now say this, where they claimed a send printed against the simulated printer.

The decisions below were made by the fixer of pull request #66, after its review.

20. **`403 unpaired` is answered the same from the sync, an acknowledgement and the start
    gate** (`RunLoop._on_unpaired`). The details say the run loop blanks the token and sends
    no queued acknowledgement; as first built only the sync did, and an acknowledgement or
    a start gate so answered went down the path of a failure of the network (queued again,
    the token kept). Chosen: an acknowledgement so answered is not queued; a delivery job so
    answered at the start gate is never started, its file is removed from the printer and
    the job ends with no acknowledgement (there is nobody to give it to); the start gate
    asked while a start settles takes it as "the relay no longer holds this job". The line
    on the screen is written once, however many of these answer. Reason: the relay's word
    is the same whichever request it answers. To overrule: `_on_unpaired` and its three
    callers.
21. **Acknowledgements queued under one pairing are never sent under the next.** The
    documents say an unpaired daemon sends no queued acknowledgement; they are silent on
    what becomes of them once it is paired again. Chosen: `_on_unpaired` drops them, and so
    does every collection of a token (after a `401 repair` too). Reason: the delivery jobs
    they answer belong to the record that was removed. To overrule: keep them and send
    them, and accept the relay's `404` for each.
22. **A used code is remembered in memory** (`RunLoop.used_code`) and never offered again;
    a file still holding it, because it could not be removed when the token was
    collected, is removed when found. A restart of `run` forgets it, so after a restart
    and an unpairing such a file's code is offered again and refused by the relay: as used
    while that relay process lives, and after a restart of the relay because it matches no
    paired-printer record (the record's code hash is blanked when its token is collected).
    Either way the daemon shows a new code only after fifteen minutes. To overrule: write
    the used code's hash to the settings file.
23. **The relay counts a code's fifteen minutes from the first offer of that code by that
    daemon, kept apart for each code** (`Relay._first_offers`, keyed by daemon id and the
    code's hash, forgotten once not repeated for fifteen minutes). As first built, an offer
    of another code under the same daemon id restarted the count of the first: a code
    offered in turn with a junk code for twenty minutes still paired. Decision 3 holds now
    for any repeats. The memory is still bounded by the offers' rate limits, at most some
    nine hundred entries. To overrule: the dictionary and its sweep in `Relay.tick`.
24. **The relay removes control, format and direction characters from the printer's name
    and model** (Unicode categories starting with `C`: a line break, a tab, a right-to-left
    override, a zero-width space), then trims and cuts to 64; a name with nothing left is
    no name (the model, else "Bambu Lab printer"). The contracts say "as the daemon sent
    it, at most 64 characters" and are silent on such characters. Reason: every page
    shows the name, and a direction override can make the text around it read backwards.
    Only the contract's `Relay` does this; the older relay (`create_app`) keeps no
    printer's name. To overrule: `_printer_text` in `service.py`.
25. **The daemon counts as paired again only when a new code's token is collected**, not
    when it takes up a code `pair` wrote (`RunLoop.unpaired` turns False in `_exchange`
    alone; the reset that `_current_code` also made is removed). The documents say an
    unpaired daemon sends nothing "until a pairing code is in its file" and are silent on
    when the unpairing ends. Reason: between taking up the code and collecting its token
    the daemon holds no token, so a `403 unpaired` arriving then can only answer a request
    of the old pairing (one the job thread made before the token was blanked); with the
    reset in `_current_code` such an answer cleared the new code and wrote the unpaired line
    a second time. A second unpairing after pairing again now rests on the one reset in
    `_exchange`, which three tests hold. To overrule: reset `unpaired` in `_current_code`
    again and change `test_a_late_unpaired_answer_does_not_forget_a_code_pair_wrote_since`.
26. **A late `403 unpaired` that arrives after the new token is collected is not told apart
    from one about the new pairing.** The documents are silent. Such an answer would need a
    request made with the old token to stay in flight across a person running `pair` and
    typing the code, minutes at least, and every request of the daemon is bounded by its
    timeout; the daemon would then say it was unpaired, and a person pairs it again. To
    overrule: carry the token a request was made with in `Unpaired` and have `_on_unpaired`
    ignore one whose token is not the current one.

## For the other builders

- **The daemon now sends `daemon`, `printer_name` and `printer_model` with every offer**,
  and the printer's name is empty for a printer whose address was typed (the relay then
  names it "Bambu Lab printer", or "Bambu Lab <model>"). A page that shows the printer's
  name should expect "Bambu Lab printer" often.
- **A daemon refused `403 unpaired` stops sending at once.** After an unpairing, the
  printer object of that daemon is never heard from again until `pair` is run and the new
  code typed; nothing about a stale `last_sync` of an unpaired daemon will change.
- **A daemon refused `401 repair` shows a new code at once**, but the group's
  paired-printer record still names it: the wizard should let the user unpair and then
  type the new code (`delivery.already_paired` otherwise).
- **`RelaySettings` has a new field, `code_life_s` (900).** The front server passes
  `RelaySettings()` with its defaults and sets only `dev`, so nothing changes for it.
- **A code typed more than fifteen minutes after the daemon first offered it is
  `delivery.pairing_code_unknown`**, even while the daemon still shows it for the few
  seconds before it shows the new one.

## Targets missed

1. **Most new daemon tests were not seen to fail on an assertion before their code
   existed.** `test_daemon_pairing.py` was written first and failed at collection (no
   `pairing` module, no `Unpaired`), not test by test; the CLI tests were written before
   `pair`'s new code and failed (fourteen of them); the relay's tests of the code's
   fifteen minutes were written first and two of the four failed for the missing rule
   (the other two passed against the code as built, being guards). Two mutations were
   made by hand afterwards and each was caught: the fifteen-minute renewal disabled (one
   test fails) and the `Unpaired` answer turned into a plain failure (three fail). The
   relay tests added for item 4's list (nothing in the store obtains a token, a restart
   after a typing, a code typed after a restart, a lost answer, a send to its daemon only)
   and every test of `test_pairing_together.py` and `test_simulated_pairing.py` passed at
   their first run against code that was already right; they were not seen to fail.
2. **A daemon's restart gives its waiting code a new fifteen minutes on the daemon**
   (decision 2). The relay's count does not restart, so the code is dead at the relay at
   fifteen minutes; the daemon may show a dead code for up to fifteen more minutes after
   a restart of `run`, and a user typing it is told it is wrong.
3. **A relay restart gives a code a new fifteen minutes at the relay.** The relay's offers
   are memory only, as the documents require; after a restart of the front server a code
   still offered counts from its first offer to the new process. The daemon's own count
   still replaces it within fifteen minutes of its first offer.
4. **The unpaired daemon sends no telemetry**, where the design lets it send its unproven
   reports, `daemon_unpaired` among them: daemon telemetry is item 15.
5. **The printer's name reaches the relay only for a printer that announced itself on the
   network** (decision 6), where the details say the daemon reads it from the printer's
   own report. On a school's network that blocks the announcement, every printer is named
   "Bambu Lab printer".
6. **An idle daemon still syncs every five seconds** (about twelve requests a minute where
   the design wants about one) and a print goes quiet at 20 s, not 40: the held wait and
   the rhythms are item 7.
7. **Nothing of this batch has run against the real printer or on Windows.** The pairing
   code's file is written with `os.replace` and `os.chmod(0o600)`, which on Windows sets
   no owner-only permission.
8. **The fixes after the review: two tests pass against code that was already right.**
   The tests for the review's two blocking findings (a code `pair` writes while `run`
   offers another; the lasting code moved to its own file and offered by a second `run`)
   passed at their first run, the code being right and only untested. Each was then seen
   to fail under the reviewer's own mutation (two daemon tests fail when `_current_code`
   takes up a file's code only when none is in memory; one CLI test fails when
   `_settle_daemon_id` does not write the code's file). The tests for the minor findings
   were written first and each failed for its finding's reason (ten tests) before the fix.
9. **The fixes after the second review: four tests pass against code that was already
   right.** Its findings were behaviours that were built but untested, so each new or
   strengthened test passed at its first run. Each was then seen to fail under the
   reviewer's own mutation of `run_loop.py`, one test for each: the removal of the file in
   the start gate's answer to `Unpaired`; `_relay_still_holds` without its `Unpaired`
   branch (the wait ran on, ten asks of the gate where two are expected); the clear of
   queued acknowledgements when a token is collected (an old acknowledgement was sent
   after a `401 repair` and a new pairing); the clear in `_on_unpaired` alone.
10. **The fixes after the fourth review: six tests pass against code that was already
    right.** The two tests of a second unpairing (with the code's file, and with the code
    in memory only) and the four tests of the 64-character cut (two in
    `test_daemon_pairing.py`, two in `test_relay_service.py`, one of them run for three
    lengths) passed at their first run. Each was then seen to fail under the reviewer's
    own mutation: the reset of `unpaired` in `_exchange` deleted (both second-unpairing
    tests fail), the daemon's cut removed (both daemon tests fail), the relay's cut at 65
    (all three lengths fail). The test of a late `403 unpaired` was written first and
    failed for its reason (the line written twice) before decision 25's fix.
11. **These last fixes were merged without a further review.** The fourth review was the
    last round; the fixes after it were checked only by their author's mutations above.

## Not done

1. **Daemon telemetry's `daemon_unpaired` report** (item 15).
2. **A whole delivery through the contract's `Relay` against the simulated printer**
   (decision 19): pairing, unpairing and a week off are tested against it; a whole print is
   tested through the contract's `Relay` with the stand-in printer, and against the
   simulated printer with a fake relay.
3. **`create_app`'s routes for pages are still not rebuilt on the contract's `Relay`**
   (decision 18, the previous batch's Not done 1). The together run and the by-hand steps
   still pair through the stand-in caller.
4. **The front server's checks of a send** (`front.slice_unknown`, `front.sliced_file_expired`)
   are the front server's, not tested here.

## The review of pull request #66

Fixed, each with a test first:

- Blocking 1: a code `pair` writes while `run` offers another is the next offer, with
  fifteen minutes of its own, and pairs (two tests in `test_daemon_pairing.py`).
- Blocking 2: `run` on a settings file as built leaves the code in the pairing code's
  file and not in the settings file, and a second `run` offers it (`test_daemon_cli.py`).
- Blocking 3: the guide's "Pairing as built" now speaks of the older relay and says that
  the pair command behaves for it as for the contract's relay.
- Minor 1 and 2: decision 20; `RunLoop.unpaired` is now read, to write the line once.
- Minor 3: the line that the daemon is not paired waits ten minutes after the line that
  it was unpaired (decision 14).
- Minor 4: decision 22. Minor 5: decision 21. Minor 6: decision 23. Minor 7: decision 24.
- Minor 9: the test of a restart of the front server checks that the saved token is
  used with no offer, the first request being a sync, and that the send is printed once.
- Minor 10: the record's command that printed nothing is replaced (below).
- Minor 11: decision 14.

Declined:

- Minor 8 (a send printed against the simulated printer after the week off): it needs
  `run_job`'s start and report hand-off ported onto the in-process session, which is not
  cheap; decision 19 and Not done 2 stand. The details file no longer claims the test.

## The second review of pull request #66

Fixed, each test seen to fail under the reviewer's mutation (Targets missed 9), all in
`delivery/daemon/tests/test_daemon_pairing.py`:

- Blocking 1(a): the test of an unpairing at the start gate now checks that the uploaded
  file is removed from the printer.
- Blocking 1(b): a new test answers `Unpaired` to the gate asked while a start settles and
  checks that the wait ends well inside the settling time, the token is blanked, the line
  is written once, nothing is acknowledged and the file stays on the printer. The details
  file now says this case in its paragraph on the daemon after an unpairing.
- Blocking 1(c): a new test queues an acknowledgement, answers the sync `401 repair`,
  collects the new code's token and checks that the old acknowledgement is never sent.
- Minor 1: a new test checks that `_on_unpaired` itself empties the queued
  acknowledgements, so the two clears are pinned apart.
- Minor 2: decision 22 now says both ways the relay refuses such a code, before and after
  a restart of the relay, and that the daemon shows a new code after fifteen minutes in
  each.

Declined:

- Minor 3 (`Relay._first_offers` forgets a code not offered for fifteen minutes, so a
  client holding the code and the daemon id gets a fresh fifteen minutes for it). The
  fifteen minutes are a rule of freshness for the honest daemon, not a guard against a
  client that holds both: such a client can already collect the token in the first
  fifteen minutes, the moment the code is typed, and gains nothing it could not have had
  by offering at once; and the real daemon shows a new code at fifteen minutes, so an
  administrator reading its screen is not given the old code to type later. Closing it
  would mean keeping every first offer for as long as its code could still be typed into a
  record, which the offers' memory bound does not allow,
  and a relay restart forgets them anyway (Targets missed 3). To overrule: keep a code's
  first offer until the paired-printer record holding its hash is removed or its token
  collected.

## The third review of pull request #66

Fixed, each test seen to fail under the reviewer's mutation before the fix or with the
fix taken out:

- Blocking 1: a new test in `delivery/daemon/tests/test_daemon_cli.py` runs `run` on a
  settings file as built that holds a token and a lasting code, answers the sync
  `Unpaired`, and runs one more tick: no pairing code's file is written, the settings
  file loses the code, and nothing is offered. With `and not config.token` deleted from
  `_settle_daemon_id` it fails (the file is written, and the code offered after the
  unpairing). The details' paragraph "A settings file written by the daemon as built",
  the guide's "Pairing as built" and decision 5 now state the no-token condition.
- Minor 1: `_on_unpaired` now returns early on `already` alone, decided under the lock,
  so a second caller arriving before the first has blanked the token writes nothing.
  Two new tests in `test_daemon_pairing.py`: two answers in a row say it once and blank
  the token once; a second answer arriving inside the first one's blanking of the token
  says nothing (it failed with the old condition, two lines). That a token set with
  `already` true cannot happen rested on the clears of `unpaired`, which no test held
  then; the fourth review's tests hold it now.
- Minor 2: the figure in the opening paragraph is brought up to date.
- Minor 3: the long line in the details' paragraph on the daemon after an unpairing was
  broken in two, which left another overlong line; the fourth review's fixes re-wrap the
  paragraph.
- Minor 4: the Tests paragraph of "Sending and unpairing" lists the test of the start
  gate asked while a start settles.

Declined: none.

## The fourth review of pull request #66

Fixed (Targets missed 10 says how each test was seen to fail):

- Blocking 1: a new class `TestUnpairedAgain` in `test_daemon_pairing.py`. A daemon
  unpaired, paired again with a code `pair` wrote, and unpaired a second time blanks its
  token again (the saved tokens are `''`, `'signed'`, `''`), writes the line again, syncs
  nothing over an hour and pairs a third time with no restart of `run`; the same with the
  code in memory only (no code file). The reset in `_current_code`, checked on its own,
  proved wrong: a test of a `403 unpaired` arriving after the code is taken up and before
  its token is collected failed with it (the new code forgotten, the line written twice),
  so it is removed (decision 25). The details' paragraph on the daemon after an unpairing
  and its Tests paragraph say both.
- Blocking 2: the relay keeps a name and a model of 65, 66 and 264 characters as exactly
  64 in the paired-printer record and the printer object, and names a nameless printer
  with a 64-character model in 64; the daemon's `printer_text` and the offer's body cut a
  longer name and model to 64.
- Minor 1 and 2: the paragraph on the daemon after an unpairing and the Tests paragraph of
  "Sending and unpairing" are re-wrapped, and the third review's section above no longer
  says the line was wrapped.

Declined:

- Minor 3 (two daemon ids offering the same code: the one typed is whichever offered
  last). Not new in this batch, and only a client that already holds the code can make
  the second offer; such a client can already collect the token itself the moment the
  code is typed. Changing it means keeping the first daemon id per code at the relay,
  which belongs with the relay's rules of offers, not this round's fixes. To overrule:
  pair the daemon id that first offered the code still on offer.

## For the owner to look at

- What the daemon prints when paired, when a code runs out and when unpaired: the tests
  keep the daemon's lines in a list, so no test prints them. Read the sentences in
  `delivery/daemon/penguin_delivery_daemon/run_loop.py` (`_show_code`, `_pairing`,
  `_exchange`, `_on_unpaired`, `_sync`) and
  `delivery/daemon/penguin_delivery_daemon/__main__.py` (`cmd_pair`,
  `wait_for_paired_config`), or see them on a screen by running `pair` and `run` against
  the simulated printer as the next item says (that walk shows the pairing lines only:
  the older relay it uses has no unpairing).
- `pair` by hand against the simulated printer, as
  [Try it on one machine](../../../../delivery/README-details.md#try-it-on-one-machine)
  steps 1 and 2 say: it shows "Pairing code:  XXXX-XXXX" and writes `pairing-code.json`
  beside `config.toml`; running it again after `run` has collected the token says the
  daemon is already paired.
- The moved section of the details file,
  [Pairing, sending and unpairing in phase 5](../../../../delivery/README-details.md#pairing-sending-and-unpairing-in-phase-5).
- The whole change: `git -C /repos/popcornpenguins/penguin-slicer/.worktrees/delivery diff origin/main --stat`.
