# Batch printer-h2s-session-walk: the written walk for the session at the H2S

Built Sun 2026-11-29 on branch `printer/printer-h2s-session-walk`. The plan's phase 5 says
that an agent prepares the print started by the daemon as a written walk and tries it against
the simulated printer first; the final review found the walk missing. This batch wrote it,
[docs/guides/session-at-the-h2s.md](../../../guides/session-at-the-h2s.md), tried it against
the simulated printer ([the transcript](printer-h2s-session-walk-trial.md), with five pictures in
[printer-h2s-session-walk-trial/](printer-h2s-session-walk-trial/)), and linked it from
[the plan's phase 5](../../../plans/penguin-slicer-plan.md#phase-5-the-real-printer),
[printer delivery's guide](../../../../delivery/README.md#what-only-the-session-at-the-h2s-can-settle),
its details ([item 17 of "By phase"](../../../../delivery/README-details.md#by-phase) and the
checklist's paragraph on what the session needs) and
[How to pair a printer](../../../guides/how-to-pair-a-printer.md).

What was built:

1. The walk: what to bring; where the front server can run (three setups and the case of none);
   31 steps in six parts, each with what to type, what should appear, what to write down, what
   it settles and, where there is one, the telemetry to read; reading the log; the three things
   that can break delivery outright and the other failures; stopping safely; what to bring back
   and where it goes; and a sheet of every answer the session owes.
2. The trial against the simulated printer, with the real Orca, the real front server running
   the real relay, the real daemon and the wizard in Chromium; the walk corrected where a step
   did not work as written (below, decision 12).
3. A test in printer delivery's fast suite that every daemon command the walk tells a person to
   type is one the daemon accepts (`delivery/daemon/tests/test_session_walk_commands.py`).
4. The documents brought into line: the scenarios' README (a recording needs its print's name
   replaced by `{subtask}`), the delivery guide's and details' sentences on the relay the
   session needs, the pairing page's opening, and a gotcha in CLAUDE.md.

## Decisions made

1. **Where the front server runs for the session.** The documents say a print started by the
   daemon needs a relay the daemon reaches from another machine, the hosted front server, and
   that the only local relay is for tests on one machine; they are silent on running the front
   server for the session. Chosen: Setup A, the whole of PenguinSlicer on the daemon's computer
   (a Mac with Apple silicon or Linux), the front server on 127.0.0.1 with the development
   identity, the daemon given `http://127.0.0.1:8600` and `--dev`. Reason: it works today (the
   front server runs the real relay since its item 10), it is the setup the joined suite and
   the trial ran, and nothing on the printer's network can reach a server that signs everyone
   in. To overrule: the hosted front server running the relay, or a front server with a real
   sign-in that may listen on a network address.
2. **Windows with prints started by the daemon: an SSH tunnel (Setup B).** Silent in the
   documents. The slice service's Orca exists for Linux and macOS on Apple silicon only, so a
   Windows computer can run the daemon alone; the front server then stays on the Mac's
   127.0.0.1, reached through `ssh -N -L` opened from the Windows computer. Reason: keeps the
   rule that the development front server never listens on a network address. Not tried (no SSH
   server where the trial ran). To overrule: the owner choosing Setup C on a private network,
   or the hosted front server.
3. **Setup C (the front server on `--host 0.0.0.0`) described, with its cost, and not
   recommended.** The details say the local relay must never be given a network address. The
   walk names the option because it needs nothing more, says that anyone on that network could
   pair, send and unpair while it runs, and limits it to a network with nobody else on it. To
   overrule: the owner ruling it out entirely, or allowing it.
4. **What the record command cannot measure is said, not mended.** The checklist asks whether
   the H2S sends whole status documents or changed fields and how often an idle H2S sends; the
   documents assume `record` answers both. Found while writing: `record` saves the printer
   library's merged picture, sampled twice a second and only when it changed. Chosen: the walk
   says so, offers an outside tool (`mosquitto_sub`, never tried) for whoever has one, and lets
   "not measured" stand on the sheet; the daemon is not changed in this batch. Reason: the
   daemon is being changed at this moment on another branch, and a new mode of `record` is a
   feature with its own tests. To overrule: a raw mode of `record` that saves each message as it
   arrives, built before the session.
5. **The file side of the printer checked by hand with curl** (step 3.3) as well as by
   telemetry. The documents rely on `upload_done`'s and `printer_connected`'s `tls_version`, and
   say nothing of how the `LIST` lines and the answer to a removal are seen. Reason: no line of
   the daemon or the relay shows the listing's text or a removal's answer word for word, and
   curl does, with the TLS version, before any delivery is attempted. To overrule: the daemon
   logging the listing's lines and the removal's answer.
6. **The network cut between the upload and the start is approximated.** The checklist asks
   for it between the end of the upload and the start; the daemon starts within a second of the
   upload's end. Chosen: pull the cable and press Send at once, then pull it again past 90
   percent of the largest plate's upload. The trial found that a send to a printer already
   known unreachable is refused, so "at once" is in the step. To overrule: a setting that
   holds the daemon between the upload and the gate, for the session.
7. **A start command while the printer prints is an optional step** (6.13), through the
   printer library's own check, marked as one that may spoil the print under way. The daemon
   never sends one. Reason: the checklist asks, and only the owner can decide to risk a print.
   To overrule: dropping the step.
8. **The printer library's own check (`make -C delivery hardware-smoke`) is a step of the
   session** (6.12), and taking a new version of the library (`upgrade-printer-library`) is not:
   the completeness review lists both as only at the H2S. Reason: the first starts a print and
   needs the printer; the second runs the upstream check anywhere and needs the printer only for
   its fourth step, which is the first. To overrule: a new library version to be taken at the
   session.
9. **What comes back goes into the public repository**, in
   `docs/orchestration/printer/h2s-session/`, after a search of each file for the access code and
   the serial number, the serial replaced by `SERIAL`. The documents are silent. Reason: the
   recordings become scenarios in the repository anyway, and the log of a development identity
   holds no user's name. To overrule: the owner keeping the log or the notes private.
10. **A test checks the walk's daemon commands** in printer delivery's fast suite. Silent in the
    documents. Reason: the walk is read once, at the printer, with nobody to ask, and the
    daemon's options are changing now. It parses only; argparse accepts a shortened option, so a
    shortened misspelling passes. To overrule: a check of the guides' commands of its own.
11. **The session's own folder, `/var/tmp/h2s-session`, and the terminals' output saved with
    `tee`.** Reason: a session must not mix with an earlier trial's state, and the front server's
    last minute and the daemon's screen are otherwise lost. The relay's key is exported once in
    the front server's terminal so that a restart there keeps the pairing. To overrule: any other
    folder; nothing depends on the name.
12. **The walk corrected where the trial found it wrong.** (a) The page does not open until the
    slice service answers; the walk says so. (b) The curl commands printed several lines where one
    was meant; narrowed. (c) A restarted daemon goes straight to its idle line, not "paired".
    (d) A recording made a scenario as the scenarios' README said fails the next delivery after
    five minutes with `delivery.start_other_file`, since the recorded print's name is played as
    it is: the walk and that README now say to replace it by `{subtask}` and to play the
    scenario once by hand, `make test-sim` only loading it. (e) `job_ended` is the daemon's
    acknowledgement that the print was seen going, not the print's end; the walk says to read
    `delivery_ended` for that. (f) Sending after the printer is known unreachable is refused
    (decision 6). (g) Pair to Free took 40 s, not "half a minute".
13. **The walk was made true of the daemon on branch `printer/printer-fixes-delivery`**, read
    while it was in progress (commit 17dad17, not yet on origin): `--backend` is always given; the
    screen's first line and the status command's lines are described by what they say, not by
    the program's former name; the status command's line on PenguinSlicer is described for the
    new daemon, with the old one's words beside. To overrule: nothing; a later change of the
    daemon's options fails decision 10's test.
14. **Times.** The log's times are UTC; the walk says to subtract eight hours for Pacific time
    in winter. No time estimate is given for the session or its parts.

## Targets missed

- **The walk has never been taken at the H2S.** Of its 31 steps, 9 were tried against the
  simulated printer as written, 9 only in part (the commands ran; the answer exists only at the
  H2S), and 13 can be taken only at the real printer.
- **Setups B and C were not tried**: no SSH server on the machine, and a development front
  server was not to be offered a network address on a shared machine.
- **Two lines of the checklist rest on a tool the walk does not provide**: whether the H2S
  sends whole documents or changed fields, and how often an idle H2S sends (decision 4).
- **One line is not reached at all**: that the H2S answers a request for a whole status
  document every 10 s for ten minutes without complaint; nothing in a session makes the daemon
  ask for that long.
- **The network cut exactly between the upload and the start** is approximated (decision 6).
- **Not tried against the simulated printer**: the share sent rising during an upload, a cancel
  during an upload, the 14 MB and 50 MB plates, the printer library's own check (it reaches
  only a printer's own ports), Windows.
- **The trial was not exactly as written**: other ports and folders, absolute paths, and a
  browser driven by Playwright in place of a person (the transcript lists each substitution).
- **The walk was written before its test**: the test was then seen to fail on a walk with a
  command the daemon refuses, and on its own check of a shortened option, which argparse accepts
  (decision 10).

## Not done

- **The session itself and the recordings in place of the invented scenarios**: they need the
  owner, the H2S and the daemon's computer (item 17 of printer delivery's "By phase").
- **A raw mode of the record command** (decision 4): not built, to keep out of the daemon while
  another branch changes it.
- **What needs the hosted front server**: whether Cloudflare challenges a daemon, the held wait
  and the progress streams through Cloudflare and Railway, the front server's memory with fifty
  held syncs, and a relay a daemon reaches from another machine over the internet. Hosting is
  phase 3.
- **Taking a new version of the printer library** at the session (decision 8).
- **The pairing page's unconfirmed steps** (menus, where the access code shows, Windows, how a
  person who is not a developer installs) stay unconfirmed until the session; the walk's sheet
  collects them.

## For the owner to look at

- The walk itself, [docs/guides/session-at-the-h2s.md](../../../guides/session-at-the-h2s.md):
  `open docs/guides/session-at-the-h2s.md` from the repository.
- The trial's pictures: [the pairing form](printer-h2s-session-walk-trial/02-details-with-pairing-form.png),
  [the paired notification](printer-h2s-session-walk-trial/03-paired-notification.png),
  [Free](printer-h2s-session-walk-trial/04-free.png),
  [the print card heating](printer-h2s-session-walk-trial/08-card-04.png) and
  [printing](printer-h2s-session-walk-trial/08-card-06.png).
- Step 1.2 of the walk, the rehearsal with the simulated printer, taken once on the computer
  that will be at the printer, is the check that the computer is ready.
- Decisions 2, 3 and 9 are the ones most likely to need the owner's word before the day.
