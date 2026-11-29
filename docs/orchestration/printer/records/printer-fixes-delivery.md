# Batch printer-fixes-delivery: the final review's findings on printer delivery

Branch `printer/printer-fixes-delivery`, built Sun 2026-11-29. The findings are those of
the final review's delivery file (four reviewers who built none of the printer work). Each
finding was checked against the code before anything changed; every one was real. What
changed is described as built in [printer delivery's details](../../../../delivery/README-details.md)
and [its guide](../../../../delivery/README.md).

## Each finding of the file

| # | Finding (the file's title, shortened) | Outcome |
|---|---|---|
| 1 | After a daemon restart during a print, the next send waits about three minutes | Fixed: the relay's `previous_start` says `ended: true` when it followed that print to the printer's own end, and the daemon then holds nothing; the held wait keeps one stage while the printer speaks at least once a minute |
| 2 | The status command says the server is not reachable when the daemon is not paired yet | Fixed: `not paired yet: waiting for the pairing code … to be typed into PenguinSlicer`, and what PenguinSlicer sees in plain words when paired |
| 3 | The daemon's screen names internals and the old product, and says nothing when the printer goes away | Fixed for (a) the banner and the archive, (c) the idle line, (d) the printer gone and back, (e) the printer answering after a start without it; (b) fixed for `Relay:`, `backend:`, `daemon id:`, the already-paired sentence, the acknowledgement line and the relay answering again; the rest of (b) left (see Targets missed) |
| 4 | Cancel sending during an upload was not seen to cut the upload, and its sentence says nothing reached the printer | Fixed: the job-flow test now takes the file a block at a time and fails unless the cancel cuts it (seen to fail with the cancel not passed). The sentence declined (Decisions made, 13). The repeat with a padded file of several megabytes against the simulated printer is not done (Not done) |
| 5 | A print going quiet and coming back writes no line of its own | Fixed: `delivery_quiet` and `delivery_heard_again` |
| 6 | Printer delivery's coverage total is 90%, the relay's main modules below 100% | Left: see Targets missed, with the figures |
| 7 | (blocking) The pair command as the pairing guide gives it points the daemon at PenguinCAM's address | Fixed in the daemon: no default address, `pair` says so in plain words; the pairing guide `docs/guides/how-to-pair-a-printer.md` is outside this batch (Not done) |
| 8 | (blocking) Two groups can name the same daemon, and then each reaches the other's printer and sliced files | Fixed at its cause (Decisions made, 1 to 5), with the attack and the honest case as tests in printer delivery's suite and the attack in the joined suite |
| 9 | No test fails when a cancel no longer interrupts the upload | Fixed, for the upload and for the fetch, each seen to fail under the mutation the reviewer made |
| 10 | A download address can be written into the log | Fixed: the `path` of `too_large` and `daemon_request_failed` goes through `errors.redact` |
| 11 | A daemon's token is the same text for good and works again when the same daemon is paired again | Fixed: the token names its pairing; telemetry cuts any bare token. Tokens issued before are accepted and replaced at the next sync (Decisions made, 6) |
| 12 | A sync with a number that is not finite is answered 500 | Fixed: `deliveries._number` takes only finite figures of at most 10⁹ |
| 13 | Control and direction characters of the daemon's snapshot reach a user | Fixed: the snapshot's texts are cleaned as the printer's name is |
| 14 | A progress stream's request counts toward no limit and writes the id uncut | The id is cut to 64 characters (fixed); counting a refused stream request toward a limit left (Decisions made, 15; Targets missed) |
| 15 | After a restart the relay's round reaches only the groups some request has read; a token collected late | Fixed: the first round reads every group; a record past its fifteen minutes is never collected |
| 16 | Pairing: the later of two offers takes the pairing, six addresses can stop every pairing, wrong codes in a burst | (1) fixed: a code two daemons offer pairs neither; (3) fixed: a typing is counted before the answer; (2) left, and stated in the guide (Targets missed) |
| 17 | The daemon still names itself and its default relay after PenguinCAM | Fixed: `penguinslicer-daemon/<version>`, the command, the archive and the banner; the relay still reads the old name from installed daemons |
| 18 | (blocking) The default relay address is PenguinCAM's production server, and the pairing page tells a user to run pair with no address | Fixed in the daemon as for 7; the page is outside this batch (Not done) |
| 19 | Branch coverage of the relay and daemon packages fell against 0df33aa | Left, with the figures (Targets missed); `pairing.py`'s three untested places now tested |
| 20 | Telemetry's `job_ended` is written at the start's acknowledgement, and no daemon event marks a print's end | The table's row reworded to what it is; a daemon report at the print's end declined (Decisions made, 14) |

## The second review's findings

A reviewer who did not write the batch looked at it again (pull request #79) and found one
blocking finding and four minor ones. Each was checked against the code first.

| # | Finding (shortened) | Outcome |
|---|---|---|
| B1 | (blocking) A stranger's offer made before a group types its code still takes the daemon and ends that group's pairing | Real, reproduced as the reviewer's six steps (the stranger's code paired her group with 201). Fixed: each offer keeps its proof (Decisions made, 18); the six steps, the same with the token collected, and an offer proven against an earlier pairing are tests in `relay/tests/test_relay_one_group_per_daemon.py`, the first and third seen to fail before the fix |
| M1 | `Relay.start_gate`'s guard `delivery.printer != printer` survives being removed | Declined: the reviewer is right that the engine's own key already refuses that case. The guard is kept as a second check of the group key on the one call that hands a printer a print, so that a change of the engine's key cannot reopen the hole; it costs one comparison. No test can reach it while the engine refuses first |
| M2 | The bare-token cut of relay telemetry on the trace path survives being removed | Fixed: `test_a_daemons_token_in_its_telemetry_trace_is_cut_out` in `relay/tests/test_relay_review_fixes.py`, seen to fail with the trace path's cut removed |
| M3 | The pairing guide still gives `pair` with no address | Left for the documents' batch (Not done): the guide is outside `delivery/`, which this batch keeps to; it is still so on `origin/main` at this writing |
| M4 | The record's coverage figures are right, and below 0df33aa | Agreed; the figures after this round are in Targets missed |

## Decisions made

1. **What becomes of the first group when its daemon is paired into a second.** The
   architecture and the guides say only that `pair --fresh` is run after unpairing in
   PenguinSlicer; they are silent on a typing into another group without it. Chosen, as
   the batch's instructions give for silence: the first pairing ends (its record removed
   before the new one is written, its held sync answered, a `pairing_ended` line, its users
   see no printer paired), except while a delivery job of the first group has not ended,
   when the code is refused with the wrong-code answer and not counted as a wrong code.
   Reason: a daemon id belongs to one group at any moment, and the exception matches the
   relay's refusal of an unpairing during a print. Written as an undecided item with both
   options in the guide, "A daemon paired into a second group". To overrule: refuse the
   typing in `Relay._end_pairing_elsewhere` and change the guide's item.
2. **How the relay tells a daemon's own offer from a stranger's under its id.** The
   documents are silent. Chosen: an offer under a daemon id that a group's record names is
   on offer only with that daemon's token of that pairing as its bearer, or, before the
   token is collected, with the record's own code. `pair --fresh` keeps the former token in
   the settings file (`former_token`, written only while there is one) and `run` offers it,
   dropping it once the new token is saved. Reason: the token is the one thing only the
   daemon holds; a daemon whose key was replaced while it was off cannot prove itself, and
   the daemon already tells that user to unpair first. To overrule: give `pair --fresh` a
   new daemon id instead (the guide's "keeps the daemon id" changes with it).
3. **Everything the relay holds for a printer is keyed by group and daemon.** The engine
   (`PrinterRelay(key=printer_key)`), the last syncs, the held syncs, the daemon's limits
   (`daemon:<group>/<daemon>`) and verified telemetry. Reason: the review's fix, so that a
   record planted or left over never shares a job slot. Nothing passes between components
   in these keys.
4. **Offers are kept for each daemon id and code.** A new code from the same daemon id and
   the same address replaces the earlier ones; from another address it never does. Reason:
   a stranger offering under a daemon's id must not displace its offer, while the daemon's
   own new code (after its fifteen minutes) must replace its old one. To overrule: key by
   daemon id alone again, which brings back the displacement.
5. **A code offered by two daemons pairs neither**, with the wrong-code answer (the
   finding's first choice). Reason: whoever only saw the code could otherwise offer it.
6. **A token names its pairing by the record's `paired_at`**, not by a new field, since
   the paired-printer record's fields are fixed by contracts/relay-caller.md. Two pairings
   of one daemon into one group within the same second would share a token; accepted. A
   token from before (no pairing in it) is accepted for the record's pairing and replaced at
   the next sync with a `token_reissued` line, so that no installed daemon is cut off (the
   standing requirement "Deploys"); such a token still comes back to life at a later
   pairing until its daemon has synced once. To overrule: refuse tokens without a pairing,
   which unpairs every daemon paired before this batch.
7. **The first round after a start reads every group's records.** contracts/relay-caller.md's
   "Start" row says the relay reads records only when a call or a daemon's request first
   needs them; the round's sweeps are the relay's own need, so the contract's sentence is
   read as allowing it, but its wording should name the round. That is the documents'
   batch's to change; this batch does not edit contracts.
8. **The daemon's address is required; `pair` reuses the address of settings it finds.**
   The finding left the choice between no default and PenguinSlicer's address (the owner's
   list 3, item 7). Chosen: no default, so nothing is sent anywhere a person did not name;
   the message gives `https://penguinslicer.popcornpenguins.com` as an example. `pair`
   on a daemon paired before takes the address in its settings, and `run` with settings
   that hold none stops with a sentence saying so. To overrule: set a default in
   `config.DaemonConfig.backend_url`.
9. **The daemon's name is `penguinslicer-daemon`** in its `User-Agent`, its command and its
   archive; the relay still reads `penguincam-printer/<version>` from daemons installed
   before. Reason: CLAUDE.md's one name, PenguinSlicer, without cutting off an installed
   daemon's version.
10. **The daemon's line `paired with the relay` is kept.** The joined suite (`together/`)
    waits on it, and this batch touches `together/` only for its one security test.
11. **`previous_start` says `ended` only for a delivery job that ended `done`**, the
    printer's own report of the end. Reason: a failure or a give-up says nothing certain
    about the printer, and the daemon's own evidence must settle those.
12. **`HELD_WORD_SECONDS`, 60 s, *proposed*:** a wait held by an earlier start stays in
    `waiting_for_earlier_print` while the printer's last fresh picture is at most that old.
    Reason: three of the simulated printer's twenty-second reports; quieter than that it is
    honestly a wait for the printer, as two joined-in-delivery tests require.
13. **The sentence "Sending cancelled. Nothing reached Shop H2S and nothing will print."
    is kept.** It is the wizard's and the mockup's, which this batch does not edit, and is
    true of the end state: the cut upload's part is removed from the printer before the
    job ends cancelled. To overrule: the wizard's sentence (`CANCELLED_WHAT`).
14. **`job_ended` keeps its name**, its row reworded to "the daemon's own part is over";
    no daemon report is added at a print's end. Reason: installed daemons send the name,
    and the daemon does not follow a print after its start (the relay does, and its
    `delivery_ended` line is the print's end).
15. **A refused progress stream request still counts toward no limit**, because
    contracts/relay-caller.md says `subscribe` counts toward none; only its line is cut.
    Changing it is a contract change for the front server and the documents' batch.
16. **The joined test seals its own cookie for a second group** (inline, with the front
    server's own code) rather than changing `together/joined/seal_cookie.py`, which other
    batches use.
17. **A wrong code is counted before the answer and given back when it was not wrong**, in
    place of the look-then-count the relay had.
18. **An offer ends another group's pairing only when it was proven against that very
    pairing.** The guide's Security says a stranger's code under a paired daemon's id
    pairs nothing; it is silent on an offer stored before the record named the daemon.
    Chosen (the reviewer's first remedy): `_Offer.proof` holds the group and `paired_at`
    of the record `_may_offer` proved the offer against when it was made (none when no
    record named the daemon id), and `_end_pairing_elsewhere` takes the typed code only
    when that proof is the owning group's current record; otherwise the wrong-code answer,
    counted as a wrong code. Reason: it closes the hole whatever the order of offers, also
    for the daemon's own `pair --fresh` offer proven against a pairing that has since
    ended, and keeps the honest case (the daemon's fresh offer carries its token of the
    current pairing). The reviewer's other remedy, dropping every other offer when a record
    comes to name a daemon, was not needed besides. Like the token (Decisions made, 6), a
    pairing is told apart by `paired_at`, so two pairings of one daemon into one group in
    the same second would share a proof; accepted. To overrule: compare a field of the
    record other than `paired_at` in `_end_pairing_elsewhere`.

## Targets missed

- **Branch coverage does not fall** (the plan's standing requirement "Tests"). Statements
  and branches together, under the fast suite: the relay's and the daemon's packages
  98.6% at 0df33aa (4,501 statements and branches, 61 missed or part run) and 97.35% now
  (8,156, 216); the relay's package 99.2% then (1,986, 15) and 97.1% now (4,317, 124); the
  daemon's 98.2% then (2,513, 46) and 97.6% now (3,839, 92). This batch raised the whole
  from 96.4% (291 missed or part run) with tests for the cheaper branches; most of what is
  left is in `service.py` (45 lines missed, 52 branches part run), races between a read
  and a write that need a store fake ordered step by step. After the second review's
  fixes: the two packages 8,169 statements and branches, 216 missed or part run (97.36%;
  `coverage report` rounds partial branches to 97.33%).
- **Daemon lines that still name "the relay":** 25 sentences of the daemon's own screen
  and of its failure reasons (for example `network: POST /printer/daemon/sync failed: the
  relay refused the connection`), and `paired with the relay` (Decisions made, 10).
- **A refused progress stream request counts toward no limit** (Decisions made, 15): 500
  requests now write 500 lines of under 200 bytes each, where the review measured 25 MB.
- **Six addresses offering without pause use up the whole relay's sixty offers a minute**,
  and so do thirty unpaired daemons at their own thirty seconds; stated in the guide as
  accepted.
- **A daemon id known before its daemon is paired can be taken first** by a signed-in user
  of another group, who then keeps the real daemon from pairing until her group unpairs;
  she gains nothing of the other group's. Stated in the guide's accepted risks; the
  remedy (the daemon making a new id when its offers are refused) is not built.

## Not done

- **The pairing guide** `docs/guides/how-to-pair-a-printer.md` still tells the reader to
  run `pair` with no address and says the address is not settled. It is not printer
  delivery's own document, and the documents' batch owns it: it must give
  `pair --backend <PenguinSlicer's address>`, and say that a paired program's `pair
  --fresh` keeps its address. The wizard's link to it is unchanged.
- **contracts/relay-caller.md** is not edited: its "Start" row should say that the first
  round reads every group's records (Decisions made, 7). For the documents' batch.
- **The cancel of a large upload against the simulated printer** (a padded file of several
  megabytes, the review's "to check") is not run; the fast suite's test now proves the run
  loop cuts the transfer, and the printer link's own test proves the link stops.
- **The rest of the daemon's sentences naming "the relay"** (Targets missed).

## For the owner to look at

- Pair a daemon without `--backend` and read what it says:
  `python -m penguin_delivery_daemon pair --home /tmp/pd-try` (it writes nothing).
- The joined attack, against the real front server, relay and daemon:
  `make -C together install`, then run
  `together/tests/test_printer_one_group_per_daemon.py` as `make -C together test` runs
  its tests (it passed with all of `together/tests/test_printer.py`, 18 tests in 496 s).
- The new undecided item "A daemon paired into a second group" in
  [printer delivery's guide](../../../../delivery/README.md#a-daemon-paired-into-a-second-group).
