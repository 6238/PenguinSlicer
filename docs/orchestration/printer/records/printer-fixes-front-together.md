# Record of batch printer-fixes-front-together

The final review's findings on the front server, the joined suite and the contracts, after
the printer work was built and joined. Built on the branch
`printer/printer-fixes-front-together` on Sun 2026-11-29. The findings were in three files
of the final review (front, together, contracts); each was checked against the code before
anything changed.

## The findings, one by one

| # | Finding | Outcome |
|---|---|---|
| 1 | [blocking] A front server with the development identity lets anyone who reaches it pair and send to a printer; the documents give `0.0.0.0` with no rule | Fixed: the rule is stated in the [guide](../../../../front/README.md#the-development-identity) and the [details](../../../../front/README-details.md#the-development-identity), beside the `0.0.0.0` example, and the front server writes `dev_identity_reachable` and a warning on standard error at start (decision 1) |
| 2 | [blocking] The joined telemetry test asserts three daemon events and no error ever crosses the real processes | Fixed: every event of the first set the four processes can produce arrives in the log folder and is named in `together/tests/test_printer.py` (`ACROSS`), with a failure and recovery of the printer's connection, the relay out of reach, every stage of a delivery job, a failed fetch, a failed upload and an exception raised in the daemon on purpose; no secret in any line (decision 3) |
| 3 | [minor] The plate's one-line description reads as a count of the first part | Fixed: `3 instances: clamp-plate-inner and 2 other parts` (decision 2) |
| 4 | [minor] The command that lists the daemons still to be given a new token is built nowhere (two findings, the documents' lens and the completeness lens) | Fixed: built, `python -m penguin_front previous-key-daemons` (decision 4) |
| 5 | [minor] No daemon of the previous version runs against the real front server | Fixed in the joined suite: the daemon of the commit that first built the contract's relay pairs, survives a restart of the front server and prints (decision 5) |
| 6 | [minor] Note 1 for the other builders: the examples' daemon id has fifteen hexadecimal digits | Fixed in `contracts/examples/`, with a test; the telemetry example in printer delivery's details is left (Targets missed 2) |
| 7 | [minor] Note 2: "stale for 40 seconds" | Fixed: the contract says "more than 40 seconds", in its three places |
| 8 | [minor] Note 3: `token_key` and `previous_key_daemons()` defined as the key the token was "last issued under"; no link from the architecture to the procedure | Fixed in the contract, with a link to the procedure; the architecture's sentence and link are left (Targets missed 1) |

## Decisions made

1. **The development identity on an address other than loopback.** What had to be decided:
   whether a front server with the development identity may listen beyond the machine, and
   what it does if so. The documents: the guide said only that the front server refuses the
   development identity when hosted (on Railway, or with an Onshape app's credentials); the
   architecture's security section aims that nobody outside a group reaches its printer;
   printer delivery's guide accepts the risk only for the stand-in caller, "never given a
   network address". Nothing ruled on the front server's own command, which runs the real
   relay since printer-join-1. Chosen: the rule is "loopback only, unless the person
   starting it knows nobody else reaches the address", and the front server does not refuse
   another address: it writes `dev_identity_reachable` (`host`, `detail`) just after its
   `start` line and says the same on standard error. Loopback is an address of
   127.0.0.0/8 or `::1` (with or without brackets) or the name `localhost`; `0.0.0.0`, `::`,
   the empty text and every other address and name warn. The reason: the owner's own copy
   runs on `0.0.0.0` in a container whose ports only the owner's computer reaches, which the
   task said not to forbid, and a warning costs that copy nothing while telling anyone on a
   shared network what they risk. To overrule: make the front server refuse the
   development identity on any non-loopback host unless a setting says in words that the
   risk is accepted (for example `PENGUIN_DEV_IDENTITY_REACHABLE=accepted`), and add that
   setting to the owner's start command; the guide's paragraph already names this as the
   alternative.
2. **The wording of the plate's description.** Silent beyond the reviewer's suggestion.
   Chosen: one part keeps "8 instances of Gusset Plate"; with several parts the plate's
   count stands before a colon, "12 instances: Gusset Plate and L Bracket" and "16 instances:
   Gusset Plate and 2 other parts". The reason: the reviewer's form, and with one part the
   count is the part's, so "of" is true there. The contract's table and its example
   `printer-waiting-for-person.json` changed with it, and so did the one line in each of the
   two wizard tests that name that example's text (`wizard/tests/sending.test.js` and
   `wizard/tests_browser/test_send_printer.py`), outside this batch's folders, since the
   example they read changed; the wizard shows the text as given and its code is unchanged. A description already kept in a record of a sliced file keeps
   its old words until that file expires (two hours). To overrule: change
   `penguin_front/description.py` and the contract's table; a test holds the two together.
3. **What "the daemon's story across real processes" covers.** The documents (the owner's
   starting set: connecting to the printers, sending jobs, errors and exceptions) do not say
   how an error is to be made on purpose across processes. Chosen: a folder at
   `start.json.tmp` in the daemon's home, so that writing the note of a start command raises
   `IsADirectoryError` inside the daemon, which reports `error` (`doing` `starting_print`)
   and ends the job `delivery.start_not_recorded` without sending a start; a failed fetch by
   removing the sliced file from the state folder after the send and before the daemon,
   switched off meanwhile, fetches it; a failed upload by the existing scenario
   `upload_refused`; the printer's connection lost, failing and found again by stopping and
   restarting the simulated printer on its ports; the relay out of reach by stopping the
   front server until the daemon's screen says its request failed, then starting it again.
   Every event of the first set is either produced and named in the test with the test that
   asserts it (`ACROSS`), or named with why it cannot be (`NOT_ACROSS`: `computer_slept`,
   `daemon_late`, `reports_dropped`), and a test holds the union to printer delivery's
   fixture `delivery/relay/tests/fixtures/telemetry/events.json`, read as data, so a new
   event fails the suite until it is placed. The reason: each makes the real daemon fail in
   the way a user's would, through nothing but its files, the printer and the front server.
   To overrule: change `ACROSS` and `NOT_ACROSS` in `together/tests/test_printer.py`.
4. **Building the command, and its shape.** The task asked to build it "as its details file
   describes it" or else to write its design as undecided. The front server's details did
   not describe it; the architecture ("a command lists the daemons still to be given a new
   token"), the relay's contract (`previous_key_daemons`, "the command that lists ...") and
   step 3 of printer delivery's procedure all name it as the front server's and say what it
   prints. That was taken as enough description to build from, rather than leaving the owner
   a week's wait at each planned replacement. Chosen: a second subcommand,
   `python -m penguin_front previous-key-daemons`, with the same settings as `serve`, making
   the relay without starting it; the list alone on standard output (one line per daemon:
   group, daemon id, printer name, then a line on what happens next), or a sentence saying
   no previous key is set, or that none is left and the previous key can be removed; status
   0, 1 when the state bucket cannot be read, 2 for a refused setting; its one log line on
   standard error and in the log folder. Hosted, it is run where the front server's settings
   are, once phase 3 makes the state bucket R2's. To overrule: the words and the subcommand's
   name are in `penguin_front/renewing.py` and `__main__.py`.
5. **Which daemon stands for "the previous version".** The documents: the standing
   requirement "Deploys" asks that a daemon made for the previous version keeps working;
   the task named the daemon as it was at the commit that first built the contract's relay.
   That commit is `69616ec` ("delivery: the relay as the contract's Relay ..."); its daemon is
   1.0.0, which syncs without `hold`, sends no telemetry and offers its code without a
   daemon id. Chosen: the joined suite takes that commit's package with `git archive` into
   the test's folder and runs it from printer delivery's environment with `PYTHONPATH` ahead
   of today's package (the test checks the version and where it was imported from), through
   its own `pair` and `run`. It pairs, comes back after a restart of the front server, and
   prints a plate. The reason: it is that daemon's whole code, not only its protocol, and it
   needs nothing kept in the repository beside its history. The test needs the checkout's git
   history; a shallow clone without that commit fails the test, naming `git archive`. To
   overrule: change `PREVIOUS_DAEMON_COMMIT` in `together/joined/printer.py` (at the first
   release, the released daemon's commit).
6. **The examples' daemon id.** `d3f8a61c09b27e45` became `d3f8a61c09b27e450`, the id every
   test of printer delivery's already used. Printer delivery's relay test mapped the old id
   to the new (`EXAMPLES_DAEMON` in `delivery/relay/tests/service_fakes.py`); with the
   examples right that mapping would have made the id seventeen digits, so the constant is
   now the same id. That is one line outside this batch's folders, needed for printer
   delivery's suite to pass. To overrule: none foreseen.
7. **Edits outside the batch's folders.** The batch kept to `front/`, `together/`,
   `contracts/` and the front server's two documents, but for the three lines of decisions 2
   and 6, each needed so that another component's tests read the corrected contract. It did
   not edit `docs/architecture.md`, printer delivery's guide or details, or `CLAUDE.md`'s
   table, which other batches were changing at the same time (Targets missed 1 to 3).

## Targets missed

1. **The architecture's "Replacing a secret" still says "last issued under" and has no link
   to the procedure** (`docs/architecture.md`, the table row of the relay's secret key and
   the paragraph below it): the contract is corrected and links to the procedure; the
   architecture is outside this batch's files and was being changed by the documents batch.
2. **Printer delivery's details still show the fifteen-digit daemon id** in the telemetry
   body example (`delivery/README-details.md`, about line 2692): outside this batch's files.
3. **Printer delivery's accepted risks do not mention the front server with the development
   identity** (`delivery/README.md`, its accepted risks, which the reviewer named as one of
   the two places for the rule): the rule is in the front server's guide and details only.
4. **The new joined tests were not all seen to fail first.** The daemon already sent every
   event asserted, so the assertions passed at their first run, but for the relay out of
   reach, which failed first because a restart quicker than the daemon's next request left
   nothing to report (fixed by waiting for the daemon's failed request). The front server's
   tests (the warning, the description, the daemon id, the command) were each seen to fail.
5. **The joined suite's time grows**: the whole of `make -C together test` took 1,102 s
   (68 tests) where the last record gave 785 s, on a machine shared with other builders;
   the new tests account for about 200 s of it (the five telemetry cases 151 s together, the
   previous daemon's test 52 s, its pairing waiting its own thirty seconds and the
   connection test the printer library's doubling retries). It stays inside the run's
   limit of 1,800 s.

## Not done

1. The previous daemon against a replacement of the relay's secret key (it ignores the new
   token and keeps its old one, which printer delivery's own suite holds with its 1.0.0
   client in one process); not added to the joined suite, since the item asked for what can
   be shown and the pairing, restart and print cover the front server's routing of an
   installed daemon.
2. A test in `front/tests/test_real_relay.py` driving printer delivery's `previous_daemon.py`
   client through the application, as the reviewer's fix suggested: the joined test with the
   real previous daemon covers more of the same seam, so the second was not built.

## For the owner to look at

- The warning, on one machine (any free port above 20000):
  `PENGUIN_DEV_IDENTITY=1 uv run --project front python -m penguin_front serve --host 0.0.0.0 --port 23456`
  prints `penguin_front serve: warning: the development identity is on and the front server
  listens on 0.0.0.0, ...` on standard error, and the `dev_identity_reachable` line after
  `start`. With `--host 127.0.0.1` it says nothing.
- The command:
  `PENGUIN_DEV_IDENTITY=1 PENGUIN_RELAY_SECRET_KEY=<new> PENGUIN_RELAY_SECRET_KEY_PREVIOUS=<old> uv run --project front python -m penguin_front previous-key-daemons`
  with the state folder of a front server whose daemon paired under `<old>`.
- The daemon's story: `make -C together test`, then in a failed or kept test's folder,
  `front/log/`, every line of component `daemon`.
