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
   32 steps in six parts (31 before the second review added 4.6), each with what to type, what should appear, what to write down, what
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

### Decisions of the review's fixes

The review of pull request #76 found three blocking problems and seven minor ones. All ten
were found true against the code and the documents and fixed; none was declined. The fixes
settled these:

15. **"Partly tried" covers a scenario standing in for the printer.** The walk defined it as
    "the commands ran against the simulated printer", which a step done at the printer's
    screen (6.2, 6.8) can never meet. Chosen: PenguinSlicer's side of the step tried, by its
    own commands or by a named scenario of the simulated printer playing what the printer is
    assumed to do, each step saying what was not tried. Reason: the review asked for those
    steps to be tried and relabelled, and a scenario is the only stand-in. To overrule: a
    fourth label for scenario trials.
16. **The share sent was tried on a 3.8 MB plate, not a 14 MB one.** The documents ask for the
    times of 14 MB and 50 MB at the H2S; the simulated printer's times mean nothing, so what
    the simulated printer can try is that the share is seen rising. A plate of the eight real
    parts sliced to 3,835,440 bytes in 14 s with the real Orca, and at 256 KiB a second the
    share rose in nine steps from 41%. Reason: larger than the kernel's buffers, which is
    what the gotcha asks, at a seventh of the real Orca's time on a shared machine. To
    overrule: a 14 MB plate made of repeated instances.
17. **The scenarios were sent the same 3.8 MB plate, from one page**, and the simulated printer
    restarted for each scenario by the walk's own command. The walk says "the pulley". Reason:
    the delivery job does not depend on the plate past its size, and one sliced plate kept the
    real Orca's lock for 14 s in all. To overrule: nothing depends on it.
18. **The command check reads inline commands too, and tests itself on its own path.** The
    review's mutations survived because the self-test called the parser directly and nothing
    asked that each way of starting the daemon matched a command. Now one function returns the
    commands the parser refuses; the walk must give none; a text with a bad command in a
    fenced block and in an inline span, under each prefix, must give exactly those two; each
    prefix must match at least one command of the walk. Mutated by hand: a prefix removed, the
    refusal not recorded, inline spans skipped, and `--bakend` put in the walk's inline Windows
    run command: each fails the suite. A shortened option still passes (decision 10).
19. **The daemon's screen is quoted on both sides of the renaming change.** The branch
    `printer/printer-fixes-delivery` (read at a45e245, still not on origin) rewrites the idle
    line, "acknowledged: ok" and the status lines. Chosen: the walk defines "the renaming
    change" once, quotes the new words first and the old in brackets, and names the change, not
    a date, where a daemon from before it differs. Reason: the owner may meet either daemon at
    the printer; the date named the wrong one (main's daemon merged that day still has the old
    words). The branch is now on origin at 946e9e0, its daemon package unchanged since a45e245;
    the walk's daemon commands after the second review's fixes pass the guard test with that
    daemon first on the path (11 tests, OK; [the transcript](printer-h2s-session-walk-trial.md#the-daemon-of-branch-printerprinter-fixes-delivery)).
    To overrule: drop the old words once that branch is merged.
20. **Two routes for the daemon on Windows**, the repository copied whole
    (`py -m pip install .\delivery\daemon`) or the archive alone (`tar -xzf`, then
    `py -m pip install .\penguinslicer-daemon`, or `penguincam-printer-daemon` from an archive
    made before the renaming change). Both tried on Linux with `python`. To overrule: one route
    only.
21. **Setup C is the owner's choice, and the documents now say so.** This pull request had
    written into the details that the development front server must listen on 127.0.0.1 only,
    against its own Setup C. Main has since (pull request #75) kept "never a network address"
    for the stand-in relay alone and called the front server started with `--host` on the
    printer's network untried. Merged: the details and the guide say the walk runs Setup A or
    B, and that Setup C, which signs in anyone on that network, is the owner's choice alone and
    not recommended; the walk says the same. Reason: the review found the details and the walk
    at odds. To overrule: removing Setup C.
22. **The printer library's own check's output is brought back** as
    `/var/tmp/h2s-session/hardware-smoke.txt`, and its last raw status document is the one to
    replace `delivery/daemon/tests/fixtures/h2s_status.json`, as the check's own docstring
    says. The walk's step 6.12 and "What to bring back" say so.
23. **What the trial found, folded into the walk**: a stop at the printer gives the card's
    sentence with no Details, and only a fault gives Details (6.8 said every failure did); the
    upload's failure is "The file could not be sent to the printer." with no Details, after
    three attempts and about twenty seconds; a start not shown ends 5 minutes 42 seconds after
    Send, the daemon not counting the time the printer is not answering; the icon may read
    "Printing" while the card says Starting.

### Decisions of the second review's fixes

The second review of pull request #76 found four blocking problems and eight minor ones. All
four blocking ones were found true against the code and fixed, each with a test or a trial
where one could show it; minor findings 1 to 5, 7 and 8 were fixed and minor finding 6 was
declined (decision 30).

24. **One home for every daemon command, written out for Windows** (blocking 1). The walk's
    Windows pair and run commands gave no `--home`, so the settings went to the default folder,
    while its status and record commands, reached by "type py for uv run ...", kept
    `/var/tmp/h2s-session/daemon`, which on Windows is an empty `C:\var\tmp\...`: both then
    refuse, "No config file at" and "No usable config file at". Chosen: every Windows daemon
    command is written out in full beside the Mac and Linux one, every one naming
    `C:\h2s-session\daemon`, with the recordings in `C:\h2s-session\recordings\` and the
    daemon's terminal copy in `C:\h2s-session\daemon-terminal.log`; 1.1 makes the folder and
    "What to bring back" says where each Windows file is found. The guard test now asks that
    every pair, run, status and record command of one way of starting the daemon names the same
    home, and that each way gives all four commands; it failed on the walk as it stood (the
    Windows home `{None}`, status and record missing for Windows) before the walk was changed.
    Reason: a written-out command cannot be carried over wrongly. Not tried on Windows. To
    overrule: a walk that uses the default folder everywhere, with no `--home` in any command.
25. **Documents while paused are measured by the print card, not the recording** (blocking 2).
    The record command writes a line only on a change, so it cannot tell a paused printer that
    repeats itself from one that is silent. The daemon measures the printer's age from every
    document that arrives, changed or not, and the relay marks a followed print stale after 60
    seconds of it, which the card shows as "No news from ... since ...". Chosen: step 6.8 pauses
    the daemon's print for two minutes before stopping it, and the note's appearing or not is the
    answer; 4.2 says the recording cannot tell. The note also appears when the daemon is silent
    for 40 seconds, so the step says to check the daemon's screen. To overrule: a raw mode of the
    record command (decision 4).
26. **The three missing lines** (blocking 3). (a) A main state the table does not list: a new
    step 4.6 reads every `gcode_state` in the recordings with `grep`, names the six PenguinSlicer
    knows, and calls any other a failure; "When a step fails" now covers the refused send, its
    sentence, the status command's "state unrecognised" and what to do; the log's table says
    the refused send is logged with its code but the value only in the recordings. (b) How long
    the answer to a request for a whole report takes: the printer library asks for one on
    connecting, so each recording's first `t` bounds it from above (4.6); exactly only with the
    outside tool. (c) How old a report may be (15 s): during a print, the longest time between
    two lines that both say `RUNNING` (4.6, with `jq`) bounds the printer's silence from above;
    for an idle printer, the daemon's "waiting for a fresh report from the printer (its last is
    N s old)" at a send (6.1) shows an idle report older than 15 s. Each has a row on the sheet.
    The 4.6 commands were run on the first trial's recordings. To overrule: a raw mode of the
    record command, which would answer (b) and (c) exactly.
27. **The log's row for a fault corrected** (blocking 4). `delivery_ended` and `job_ended` carry
    the delivery job's code (`delivery.print_failed`, `delivery.print_stopped`), never the
    printer's; the second trial's log holds no 0700 or 8011 though the card's Details showed
    them. The row now says so and where the printer's code is found: the card's Details, the
    printer's screen, and `print_error` in the recording beside the print. To overrule: the
    relay logging the printer's code with `delivery_ended`, a change to printer delivery.
28. **The access code is read, not typed into a command** (minor 4). 3.3 and 6.12 now start
    with `read -s ACCESS` (tried in bash and zsh, and the curl commands with `"bblp:$ACCESS"`
    against the simulated printer); `mosquitto_sub` in 3.4 uses the same; on Windows
    `$ACCESS = Read-Host 'Access code'`, not tried. To overrule: nothing depends on it.
29. **The guard test reads more than parsing** (minor 2 and 3). It now also refuses an option
    not spelled out in full (so a shortened option, which the daemon's parser accepts, fails:
    this replaces the limit stated in decisions 10 and 18), a pair command without `--backend`,
    and a home that differs within one way of starting; and it finds a daemon command in an
    indented fence, after a `$ ` or `PS C:\>` prompt, with two spaces after `py`, and in the
    plain `python -m` form, each with a self-test. Mutated by hand: the walk's Windows pair
    command with `--back` and no `--home` fails three tests. To overrule: nothing.
30. **Minor finding 6 declined: steps 4.2 to 4.4 and 6.3 are not tried against the simulated
    printer.** The scenarios `pause_resume`, `cover_open`, `filament_runout` and
    `stopped_at_printer` play only after a start command, which the record command never sends,
    so recording them needs the whole stack and a sliced plate; what the record command would
    then save is the simulated printer's invented sequence, the very thing the steps exist to
    replace, and the record command saving any print was already tried (4.1, 4.5, 5.3). The
    PenguinSlicer side of a pause and of a stop at the printer was tried through 6.8 with
    `stopped_at_printer`. Step 6.3 asks for the first documents after a start from power-on,
    which the simulated printer, restarted, only invents; the walk's restart of the simulated
    printer was tried in 4.5. To overrule: a reason to see those scenarios' invented sequences
    in a recording.
31. **Smaller corrections.** 3.4 waits for the printer's home screen after the power cycle
    before the recording starts (minor 7). 6.12 says the hardware check uses the daemon's own
    connection to the printer and its reading of the status documents, without the daemon's
    rules for starting (minor 5). The diagram shows Setup C (minor 8), rendered in Chromium with
    Mermaid 11. Decision 19 and the transcript name 946e9e0 (minor 1).

### Decisions of the third review's fixes

The third review of pull request #76 found one blocking problem and six minor ones. The
blocking one was found true against the code (`paths.default_home()` gives
`%LOCALAPPDATA%\PenguinDelivery`, and no walk command reached it after decision 24) and fixed,
test first; all six minor ones were found true and fixed.

32. **The default folder on Windows is checked by one pair of its own** (blocking 1). The
    checklist's line "`py -m penguin_delivery_daemon pair` writes
    `%LOCALAPPDATA%\PenguinDelivery\config.toml` and prints the run command" checks the folder a
    person pairing at home gets, since [How to pair a printer](../../../guides/how-to-pair-a-printer.md)
    names no folder; decision 24 kept the session away from it. The review offered two fixes: a
    step that settles the line, or listing it as missed. Chosen: the step, at the end of 3.1, on
    Windows only: `Test-Path` shows that no daemon was paired on the computer before (if one was,
    the check is skipped, so its settings are never overwritten), a second pair naming no folder
    with the same answers, the "Settings:" line and the printed run command read, `Test-Path` on
    the file, then `Remove-Item` of the folder at once, since it holds the access code. Its
    pairing code is never typed and its run command never run, so the session keeps one daemon.
    The guard test now counts a pair naming no folder apart from the homes (it must be exactly
    one, on Windows), and asks that each way of starting the daemon has a pair naming the home
    its run, status and record commands name; a run, status or record naming no folder is still
    refused. It failed on the walk as it stood (no such pair) before the step was written. The
    sheet has a row for it. Reason: the line is one of the checklist's and is cheap to settle at
    the printer; a line listed as missed would stay unsettled until someone pairs a Windows
    computer by the guide. Tried in its Linux form against the simulated printer; the Windows
    commands were not tried. To overrule: remove the step, and list the line as missed here and
    at the end of the walk's sheet.
33. **4.6's first line bounds the answer only when it is whole** (minor 1). The record command
    writes its first line for any picture that is not empty, so a part of a document before the
    answer to the request for a whole report would make the first `t` no bound. Chosen: compare
    the number of fields of the first line and of the last (`head -1` and `tail -1` into `jq`);
    the printer library merges each message into its picture, so lines only gain fields, and
    equal counts show the first line was whole. A field the printer adds later (an error) makes
    the check say "a part" though the first line was whole: it errs towards no bound. Tried on a
    new recording of the simulated printer (10 and 10). To overrule: a raw mode of the record
    command (decision 4).
34. **6.1 reads the age the idle line gives** (minor 2). The daemon prints "waiting for a fresh
    report ... (its last is N s old)" also when the picture has not been whole since it
    connected, with an age of 15 s or less. The step and the sheet's row now say that only an
    age over 15 is an idle report too old. To overrule: nothing.
35. **Smaller corrections.** The "Every send is refused" entry now says it was not tried against
    the simulated printer, which has no scenario with an unknown main state (minor 3). 4.6 says
    the daemon reads the main state without regard to capitals, so `running` is no failure
    (minor 4). The guard test finds `py.exe` and `python.exe` as Windows commands (so `--hom` in
    one is caught), drops PowerShell's quotes around a word, and refuses a pair whose
    `--backend` is empty (`--backend=`, `--backend ""`), each with a self-test (minor 5). [How
    to pair a printer](../../../guides/how-to-pair-a-printer.md) now gives `pair --backend
    ADDRESS` and says the address is required the first time and reused afterwards, replacing
    its sentence that the address was not yet settled (minor 6; outside the batch, but on a page
    the walk links and cheap). To overrule: nothing.

### Decisions of the fourth review's fixes

The fourth review of pull request #76 found one blocking problem and three minor ones. All
four were found true against the code and fixed, test first; none was declined.

36. **A self-test of a pair into another home than status and record** (blocking 1). The third
    round's rewrite left no self-test where a pair names one home and status or record names
    another, so leaving pairs out of the homes passed the suite. Chosen: a self-test with a
    Windows pair into `C:\other\daemon` and status and record into `C:\h2s-session\daemon`,
    asking that both homes are counted. With the review's mutation (pairs left out of the
    homes) it fails; restored, it passes. The optional "the pair's home equals the others'" is
    already what the walk's one-home test asks once the pair is counted. To overrule: nothing.
37. **A pair given `--config FILE` counts as naming FILE's folder** (minor 1), as the daemon
    reads it (the home beside the file), split at backslashes for a Windows command; it is no
    longer the default folder's check. A self-test, failing before the change. To overrule:
    nothing; the walk has no such pair.
38. **`pair --home ""` is said, not changed** (minor 2). The daemon reads it as the default
    folder; the guard test counts it as a session command naming no home, which the walk's
    check refuses. The safer reading is kept; the docstrings now say so and a self-test pins
    it. The `is None` to `not` mutation the review found surviving stays equivalent.
39. **How to pair a printer says an `http://` address needs `--dev`** (minor 3), since the
    daemon refuses a plain-HTTP address without it, and its long line is wrapped.

The suites after the fourth review's fixes: printer delivery's fast suite, 1864 passed, twice
in random order on two workers, and once more after merging `origin/main`, which held nothing
new.

The suites after the third review's fixes: printer delivery's fast suite, 1861 passed, twice in
random order on two workers, and once more after merging `origin/main`, which held nothing new.
Hand mutations of the guard test: an empty `--backend` read as given (`is None`) fails the new
self-test; counting the pair that names no folder among the homes fails the walk's one-home
test.

The suites after the second review's fixes: printer delivery's fast suite, 1765 passed, twice
in random order on two workers; then `origin/main` merged at 4e2ad04, which holds the renaming
change (pull request #79), and 1856 passed, twice in random order on two workers. The walk's
paragraph on the renaming change now says it reached `main` that day; the daemon's words the
walk quotes (the status lines, the idle line, "PenguinSlicer has been told it started",
"waiting for a fresh report from the printer") and the relay's codes, its 409 on a refused
send and its 40 and 60 second rules were checked against the merged code.

The suites after the first review's fixes: printer delivery's fast suite, 1758 passed, twice in
random order on two workers, and once more after merging `origin/main` at 4c39e2a. The second trial
started its servers on ports 27416, 27456, 27883 and 27990 and stopped each by its process
id; the real Orca ran once, under the shared lock, for 14 s.

## Targets missed

- **The fourth review's fixes (decisions 36 to 39) were merged without a further review.**
- **The walk has never been taken at the H2S.** Of its 32 steps, 9 were tried against the
  simulated printer as written, 12 only in part (PenguinSlicer's side ran, by the step's
  commands or a scenario standing in for what is done at the printer; the answer exists only
  at the H2S), and 11 can be taken only at the real printer. Of "When a step fails", the
  PenguinSlicer side of the three things that can break delivery was tried with scenarios.
- **Setups B and C were not tried**: no SSH server on the machine, and a development front
  server was not to be offered a network address on a shared machine.
- **Two lines of the checklist rest on a tool the walk does not provide**: whether the H2S
  sends whole documents or changed fields, and how often an idle H2S sends (decision 4).
- **One line is not reached at all**: that the H2S answers a request for a whole status
  document every 10 s for ten minutes without complaint; nothing in a session makes the daemon
  ask for that long.
- **Three lines are answered only as bounds** (decision 26): how long the answer to a request
  for a whole report takes (each recording's first `t`, which includes connecting; 0.53 s and
  0.55 s against the simulated printer); how old a printing H2S's last report may be (the
  longest time between two changed lines while printing, an upper bound on its silence; 3.55 s
  against the simulated printer, against the daemon's 15 s); and how old an idle H2S's may be
  (seen only when it exceeds 15 s at a send). Exact answers need the outside tool of 3.4 or a
  raw mode of the record command.
- **The pause's "No news from" note (6.8) was not tried**, even against the simulated printer
  (decision 25): the step rests on the relay's 60-second rule as its suites test it.
- **Windows was not tried at all**, including the written-out Windows commands with their
  one home (decision 24), PowerShell's `Read-Host` (decision 28) and the check of the default
  folder with `Test-Path` and `Remove-Item` (decision 32, tried only in its Linux form); the
  guard test only checks that they parse against the daemon and name one home.
- **The network cut exactly between the upload and the start** is approximated (decision 6).
- **Not tried against the simulated printer**: the 14 MB and 50 MB plates (the share sent was
  seen rising on a 3.8 MB plate, the simulated printer reading at 256 KiB a second: 41% to 100%
  in 8 s on the card, "Sending 76%" on the icon; `upload_done` `took_ms` 14850); the listing
  after a cancel during the upload (the simulated printer keeps no unfinished upload, so the
  daemon's removal found nothing); fetching Orca into a fresh clone (step 1.1 ran in a copy that
  already held it); the printer library's own check (it reaches only a printer's own ports);
  Windows.
- **The icon disagrees with the card while a start is not shown**: in the trial of `start_ignored`
  the icon read "Printing", with no share, for the 5 minutes 42 seconds the card said Starting
  and then "The printer has the file and has not shown the print yet". The walk tells the reader
  to believe the card (6.2); the wizard was not changed in this batch.
- **The trial was not exactly as written**: other ports and folders, absolute paths, and a
  browser driven by Playwright in place of a person (the transcript lists each substitution).
- **The walk was written before its test**: the test was then seen to fail on a walk with a
  command the daemon refuses. A shortened option, which argparse accepts, now fails it too
  (decision 29).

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
- The review's second trial's pictures, in
  [the transcript's section on it](printer-h2s-session-walk-trial.md#the-reviews-second-trial-62-64-65-68-and-when-a-step-fails):
  the [share sent on the card](printer-h2s-session-walk-trial/fix-6.4-card-sending.png), the
  [failure with Details](printer-h2s-session-walk-trial/fix-6.8-error-mid-print-failed.png) and
  [a start not shown](printer-h2s-session-walk-trial/fix-6.2-start-ignored-failed.png).
- Step 1.2 of the walk, the rehearsal with the simulated printer, taken once on the computer
  that will be at the printer, is the check that the computer is ready.
- Decisions 2, 3 and 9 are the ones most likely to need the owner's word before the day.
