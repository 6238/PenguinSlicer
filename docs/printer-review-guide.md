# The printer work: the guide for the owner's review

**How this guide and the phase 2 guide relate.** The owner has not yet reviewed phase 2
either. [The guide for the owner's review of phase 2](phase-2-review-guide.md) is read first:
it covers the wizard, the front server and the slice service as built up to `main` at
0df33aa (Sat 11-28 10:39 PT). This guide covers only what was built after it, from 0df33aa
on: the printer work. That work has since changed these statements of the phase 2 guide,
each checked on `main` at 244b576:

- The front server's command now runs printer delivery's relay too, so the header shows the
  printer-status icon reading "No printer" and the Send step says that no printer is paired;
  and with the simulated printer beside it, a printer can now be paired on one machine (its
  1.1 says "there is no Onshape and no printer"). The phase 2 guide marks the first in place,
  right after that sentence of its 1.1, but not the second.
- The header is as tall as the mockup's, and the Send button has its caret and menu when a
  printer is paired. The phase 2 guide marks both in its departures from the mockup.
- The two hours a sliced file is kept (its Part 2 and Part 3) now run from the later of the
  slice's end and the end of the plate's last print, and a sliced file whose print is under
  way is kept until that print ends
  ([the front server's guide, The rule](../front/README.md#the-rule)). The phase 2 guide
  does not mark this.
- Every suite's count and time in its 1.6 and Part 5 is older than the printer work. On the
  final `main`: the front server's fast suite has 1,867 tests and takes 13.7 to 17.3 s (the
  phase 2 guide's figures are 1,121 tests in 7.4 to 9.7 s, which its Part 4 choice "The front
  server's fast suite at 7 to 10 seconds" rests on); the wizard's has 1,271 page tests and
  320 tool tests; its browser suite 304 tests; the joined suite 71 tests in 1,054.7 to
  1,069.3 s (37 tests in 80.7 to 85.5 s before); the joined walks with the real Orca 3 tests
  in 37.7 s (2 in 4.8 s before). The figures are in [Part 5](#the-suites-on-the-final-code).
- What the printer work changed in the wizard's and the front server's guides, both of which
  the phase 2 guide asks the owner to read, is listed in
  [the changes to the reviewed guides](orchestration/printer/changes-to-reviewed-guides.md)
  ([1.5](#15-what-changed-in-the-two-guides-the-owner-had-already-reviewed)).

Nothing else of the phase 2 guide is changed by the printer work.

**What the printer work is.** The plan's phase 5, "the real printer", is a user sending a
sliced plate from the wizard's Send step to the Bambu Lab H2S and watching it print
([the plan, phase 5](plans/penguin-slicer-plan.md#phase-5-the-real-printer)). On Sat 11-28
the owner, in conversation with the orchestrating session, directed that it be built without
a separate design spec: "write the contract based on known requirements from past reviews and
the implementation of the wizard and front server; then implement all known changes to the
print delivery component required to meet the known requirements"; then, "for connector
telemetry design and build a mechanism that allows log to be passed similar to how the wizard
passes log; begin with events for connecting to the printers; sending jobs; errors and
exceptions", and "implement the other two component halves" (the front server's and the
wizard's); and "be sure to update the documents as this work completes to reflect the as
built design".

**Nothing has been tried at the real printer.** Everything below was built and run against
the simulated printer, a program that plays an H2S on one machine from sequences invented
from one recorded status document. The phase's "Done when" needs the H2S, and whether the
phase is done is the owner's to say; this guide never says it is.

The building ran from Sat 11-28 10:39 PT to Sun 11-29 20:26 PT, when the last batch before
this guide merged (`main` at 244b576). Every figure below comes from a batch's record and is
named with it; where two records give different figures, the later is given and the earlier
named.

**Words used here.** A **batch**, a **record**, a **review round**, a **fast suite**, the
**joined suite** ([together/](../together/README.md)), the **stand-in Orca**, the **real
Orca** and the **mockup** mean what they mean in the phase 2 guide. The printer work adds:

- **Printer delivery** is the component that gets a sliced file printed. It has two halves:
  the **relay**, which runs inside the front server, and the **connector**, a program on the
  **connector's computer**, the computer it runs on, anywhere that reaches the printer over
  the network. The connector only ever calls out
  to the relay; its regular request is the **sync**. Each connector has a **connector id**, which
  it chooses itself, keeps for good and is named by in the log. A **held sync** is one the relay keeps
  open while nothing happens, so that it can answer at once when there is something to
  print. The **start gate** is the relay's answer that lets the connector send a print's start
  command, given once for each delivery job, so that a print is never started twice.
- A **send** is a user pressing Send; it makes a **delivery job**, one sliced file on its
  way to one printer, from the send until the print ends.
- A **group** is the users who share one configuration and one printer. An
  **administrator** is whoever pairs the group's printer, which any user of the group may do.
- **Pairing** joins a group to the connector that reaches its printer: the connector shows a **pairing
  code**, a user types it into the **printer details** (the box that opens from the
  **printer-status icon** in the wizard's header), and the connector then collects its
  **token**, which proves its requests from then on.
- The **print card** is the card on which the Send step follows the user's own print; the
  **busy card** stands in its place for a print the user did not send.
- A print has **gone quiet** when no news of it has come for 40 seconds, or at once when the
  printer cannot be reached or no longer shows it (printer delivery's guide calls such a
  progress report stale); **Stop following** is the sender's way to let such a print go.
- **Connector telemetry** is the connector's short reports about itself, written into the front
  server's log.
- The **simulated printer** is printer delivery's stand-in for the H2S; the **stand-in
  relay** is the front server's stand-in for printer delivery's relay, used in its own
  tests; the **stand-in caller** is printer delivery's stand-in for the front server.
- **The session at the H2S** is the one planned session of recording and measuring at the
  real printer, which only the owner can hold.
- A **lane** is one component's line of batches built in parallel with the others.

All other terms are those of [the plan's Terms](plans/penguin-slicer-plan.md#terms).

The guide has five parts:

1. [What to look at, and in what order](#1-what-to-look-at-and-in-what-order)
2. [What falls short of a target](#2-what-falls-short-of-a-target)
3. [Decisions the owner may want to overrule](#3-decisions-the-owner-may-want-to-overrule)
4. [Choices that are the owner's](#4-choices-that-are-the-owners)
5. [How it was built and checked](#5-how-it-was-built-and-checked)

## 1. What to look at, and in what order

### 1.1 See it running

**Inside the agent container.** The orchestrator starts a running copy for the owner on a
published port: open **http://localhost:6238/** in Chrome on the Mac. Beside it run the
connector and the simulated printer, so a printer can be paired and a plate printed.

**To start the same copy by hand** (from the record of batch printer-closing-leftovers,
[For the owner to look at](orchestration/printer/records/printer-closing-leftovers.md#for-the-owner-to-look-at)):
five processes, each in its own terminal or as a background process, started in this order
from the repository's root. They give the front server host 0.0.0.0, port 6238 and the base
address `http://localhost:6238`, the slice service its default port, 8640, the front server's
default folders (`/var/tmp/penguin-front/state` and `/var/tmp/penguin-front/log`), and the
logs in `/var/tmp/penguin-running/`, which must exist first (`mkdir -p
/var/tmp/penguin-running`). That batch ran the same commands on other ports and folders on
Sun 11-29 16:22 PT, to a printer paired and free.

```
cd /repos/popcornpenguins/penguin-slicer
make -C slice install && make -C front install && make -C wizard install && make -C delivery install   # once after a pull
make -C wizard build

uv run --project slice python -m penguin_slice serve --work /var/tmp/penguin-slice 2>&1 | tee /var/tmp/penguin-running/slice.log
PENGUIN_DEV_IDENTITY=1 PENGUIN_RELAY_SECRET_KEY=$(openssl rand -hex 32) PENGUIN_BASE_URL=http://localhost:6238 uv run --project front python -m penguin_front serve --host 0.0.0.0 --port 6238 2>&1 | tee /var/tmp/penguin-running/front.log
uv run --directory delivery python -m simulator --scenario whole_print --mqtt-port 18883 --ftps-port 18990 2>&1 | tee /var/tmp/penguin-running/printer.log
uv run --directory delivery python -m penguin_delivery_connector pair --home /var/tmp/penguin-connector --backend http://127.0.0.1:6238 --dev --printer-ports 18883,18990
uv run --directory delivery python -m penguin_delivery_connector run --home /var/tmp/penguin-connector 2>&1 | tee /var/tmp/penguin-running/connector.log
```

The front server starts with a warning on its screen and a `dev_identity_reachable` line in
its log: with the development identity on and host 0.0.0.0, anyone who reaches the address is
signed in. In the container only the Mac reaches it ([Part 3](#the-front-server-1)).

**To pair the simulated printer in the running copy.**

1. `pair` asks for the printer's address, serial and access code: answer `127.0.0.1`,
   `SIM00H2S0001` and `12345678` (the simulated printer prints them when it starts). It
   prints a pairing code such as `BA99-6HGK`. Start the connector's `run` (the last command)
   before typing the code: the relay learns a code only when `run` offers it, so a code
   typed earlier is refused as unknown.
2. In Chrome at `http://localhost:6238`, the icon at the top right says **No printer**. Click
   it: the printer details open with the field **Pairing code**. Type the code and press
   **Pair**. The details say the pairing is not finished yet, and the icon shows a grey dot
   and "…".
3. Within thirty seconds (the connector offers its code every thirty seconds) the connector's `run`
   says `paired with PenguinSlicer`, and up to ten seconds later (the page asks the printer's
   status every ten seconds) the icon turns to **Free**: about forty seconds in all at most;
   the walk for the session at the H2S took 40 s
   ([printer-h2s-session-walk, decision 12](orchestration/printer/records/printer-h2s-session-walk.md#decisions-made)). The printer is named
   "Bambu Lab printer", the relay's name for a printer whose address was typed
   ([Part 4](#a-printer-found-by-its-typed-address-is-bambu-lab-printer)).

This guide's batch paired a connector this way, by `curl` in place of the browser, on ports of
its own on Sun 11-29 20:31 PT: the code was typed, the connector said `paired with
PenguinSlicer` and the printer's status read `free`.

**Three things to know about the running copy.**

- The relay's secret key is made at each start and kept by nobody, so a restart of the front
  server unpairs the printer. To pair again: wait for the running connector to say it has been
  unpaired, then run `pair` with no `--backend` (it takes the address from the connector's
  settings) and type the new code. A key of 64 hexadecimal digits kept in the Mac's Keychain
  and given as `PENGUIN_RELAY_SECRET_KEY` would keep the pairing across restarts.
- The simulated printer as started above plays each status document for 3 s and takes an
  upload at once, so the print of a small plate is over in about twenty seconds and the share
  sent jumps to 100%. The closing walk started it with `--step-seconds 15
  --upload-bytes-per-second 40000` added, so that the printer details can be seen during a
  print and Cancel sending meets the upload
  ([printer-closing-leftovers, decision 12](orchestration/printer/records/printer-closing-leftovers.md#decisions-made)).
- To stop each, by its process id: `pgrep -f 'penguin_front serve --host 0.0.0.0 --port 6238'`,
  `pgrep -f 'penguin_slice serve --work /var/tmp/penguin-slice'`,
  `pgrep -f 'simulator --scenario whole_print --mqtt-port 18883'` and
  `pgrep -f 'penguin_delivery_connector run --home /var/tmp/penguin-connector'` each name the
  Python process and its `uv` parent; `kill -TERM` the front server's and the slice service's
  Python, `kill -INT` the simulated printer's and the connector's (as Ctrl-C does). The front
  server writes `stop` in its log when it has stopped.

**On any other machine,** the same five commands, with the default host 127.0.0.1 and a port
and folders of one's own, are
[The printer on one machine](../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer)
in the front server's details.

### 1.2 The walk to take as a user

The walk batch printer-closing-leftovers pictured (Sun 11-29 20:00 to 20:04 PT, a script
driving Chromium with the real Orca, walking once and picturing each step at 320 px and at
680 px by widening the window and narrowing it again; nobody walked it by hand), from no
printer paired to a finished print:

1. Pair the printer as in 1.1. Look at the printer details before and after: the pairing
   form, then, with the grey dot, "Pairing is not finished. The printer connector has not connected yet. Check that it is
   still running.", then
   Free.
2. On the Parts step add two real parts from
   [contracts/examples/parts/real/](../contracts/examples/parts/real/); go through Settings and
   Layout as in phase 2; slice on the Preview step.
3. On the Send step read the plate-clear line, then press **Send to Bambu Lab printer**. The
   print card appears with Sending lit and Cancel sending offered.
4. Watch the card go through Sending (the share sent rises while the file is uploaded),
   Starting, Heating and Printing, with the printer's own figures, and open the printer
   details on the way. The icon follows the printer's status, asked every ten seconds, so it
   can be a report behind the card.
5. At the end the card goes, the line "Your print finished at …" takes its place, Send comes
   back, and the printer details show the last print.
6. Press New plate, add one part, slice, send, and press **Cancel sending** while the file
   uploads: the card goes and a notification says nothing reached the printer.
7. Send the same plate again and refresh the tab while it prints: the page opens on the Send
   step with the same print card.
8. When it has finished, press **Unpair this printer** in the printer details, confirm, and
   see No printer and the pairing form again.

**Unusual cases worth trying.** Each is held by a test of the joined suite, over the real
processes, unless it says "not joined". A case marked so is held only by the wizard's own
tests, against its fake front servers, or by printer delivery's own suite, and has never been
seen over the real processes but by hand:

- **A print gone quiet.** Stop the connector (Ctrl-C) during a print. After 40 s the card greys
  its figures with "No news from Bambu Lab printer since …", and **Stop following** appears
  for the sender. Press it and confirm: the card goes and a notification says how the print
  ended is not known. After two minutes the icon says Offline (no joined test waits that
  long). Start `run` again: the connector needs no new pairing.
- **The printer switched off.** Stop the simulated printer (Ctrl-C) while idle: the icon turns
  Offline and Send is off with "Cannot reach Bambu Lab printer, so you cannot send yet. The printer
  connector is running, but the printer is not responding to it."
  Start it again on the same ports. Only the front server's refusal of a send to it is joined;
  the icon and the Send step's sentence are not joined.
- **Other things the printer does.** Restart the simulated printer with another
  `--scenario`: `error_mid_print` (the print fails on filament run-out, with Details folded on
  the card), `filament_runout` or `cover_open` (the print waits for a person, in amber; not
  joined), `lost_mid_print` (the printer comes back idle mid-print: the card shows the print
  gone quiet at once), `no_main_state` (a state PenguinSlicer does not understand: a grey dot
  and "?"; only the front server's refusal of a send is joined, the grey dot and "?" are not
  joined). The scenarios are invented ([Part 2](#2-what-falls-short-of-a-target)).
- **A wrong pairing code**, typed into the printer details: the sentence under the field. Ten
  wrong codes in a minute: "Too many wrong codes. Wait a minute, then try again." Not joined:
  the joined suite checks only the front server's refusal of an unknown code.
- **Unpair during a print**: the link is off, with "Bambu Lab printer is printing; unpair it
  when the print has ended." Not joined.
- **A second tab**: send from one tab, look at the Send step of another plate in a second tab:
  the busy card says "printing your other plate". Not joined: the joined suite shows the busy
  card only for another user's plate.
- **A restart of the front server during a print**, with the same relay key given to both
  starts (otherwise the printer is unpaired, 1.1): the card keeps its last figures and goes on.
- **The connector's own screen and its status command**:
  `uv run --directory delivery python -m penguin_delivery_connector status --home /var/tmp/penguin-connector`
  says what the connector sees and shows its connector id, on the line "the printer connector's id". Not
  joined: printer delivery's own suite holds the status command.

One case is worth a look before the session at the H2S: in one walk after the review of
batch printer-closing-leftovers, a page refreshed during a print sent an empty plate to be
sliced and never came back to the print card; the same steps passed in the walks before and
after, and the cause is not found ([Part 2](#the-wizard)).

### 1.3 The pictures beside the mockup

Look first at [look/closing/](orchestration/printer/look/closing/index.html): the walk of 1.2,
26 steps at 320 px and at 680 px, each beside the mockup's picture of the same step where the
mockup draws one (steps 3, 19, 21 and 25 have none). Then each batch's folder:

| Folder | What it shows | Made again by |
|---|---|---|
| [look/final-fixes/](orchestration/printer/look/final-fixes/index.html) | The screens the final review's fixes changed: the wait after the upload, the card just after a restart, the user's other plate, the Send step after Unpair, a new pairing | `make -C wizard look-final-fixes` (broken: [Part 2](#the-wizard)) |
| [look/final/](orchestration/printer/look/final/index.html) | The first walk over the real front server, relay and connector, with the real Orca, Sun 11-29 00:55 to 01:10 PT | `together/look_printer_walk.py`, by hand |
| [look/wizard-p3-after-send-quiet-last-print-whole/](orchestration/printer/look/wizard-p3-after-send-quiet-last-print-whole/index.html) | The print card in each stage, a print gone quiet, the last-print note, and screens the mockup never drew | `make -C wizard look-print-card` (broken) |
| [look/wizard-p2-pairing-send/](orchestration/printer/look/wizard-p2-pairing-send/index.html) | The Send step with a printer, pairing and unpairing | `make -C wizard look-pairing-send` |
| [look/wizard-p1-fake-following-icon/](orchestration/printer/look/wizard-p1-fake-following-icon/index.html) | The printer-status icon and the printer details in each state | `make -C wizard look-printer` |

Only look/closing/ and look/final/ were made against the real front server, relay and connector;
every folder of the table but look/final/ was made against the wizard's fake front servers. Where the built page differs from the mockup on purpose, Part 3 lists it
([departures from the mockup](#the-wizard-departures-from-the-mockup)).

### 1.4 Printer delivery's guide

[Printer delivery's guide](../delivery/README.md) has never been read by the owner; it was
written before this work and rewritten through it. Read it for:

- [Two halves, and why the connector opens no port](../delivery/README.md#two-halves-and-why-the-connector-opens-no-port)
  and [What the administrator does, once](../delivery/README.md#what-the-administrator-does-once):
  what a group asks of its administrator, at the printer and at the connector's computer.
- [How a start is decided, so that a print is never started twice](../delivery/README.md#how-a-start-is-decided-so-that-a-print-is-never-started-twice):
  the hardest rule, and the one whose timings the session at the H2S must measure.
- [Security](../delivery/README.md#security), with
  [Who may send, and the accepted risk](../delivery/README.md#who-may-send-and-the-accepted-risk):
  what is accepted on purpose, among it the new risks this work found.
- [The log, and connector telemetry](../delivery/README.md#the-log-and-connector-telemetry): the
  owner's direction on telemetry, as built.
- [What is built and what is not](../delivery/README.md#what-is-built-and-what-is-not) and
  [What is undecided or unmeasured](../delivery/README.md#what-is-undecided-or-unmeasured):
  twelve items undecided in the design, each built on its recommendation but one (printed
  files left on the printer, built as "leave them" while the recommendation is to remove
  them), and seven waiting for a measurement ([Part 4](#open-items-of-the-living-guides)).

### 1.5 What changed in the two guides the owner had already reviewed

The owner reviewed the wizard's and the front server's guides on Fri 11-27.
[The changes to the reviewed guides](orchestration/printer/changes-to-reviewed-guides.md)
lists every place the printer work changed what a user sees in the wizard's guide (14
entries) and what something costs in the front server's (10 entries), each with what the
guide said, what it says now, why and the record that decided it. Three entries, all in the
wizard's list, have no record that decides them, and the file says so: 10 (where the
already-paired sentence stands), 11 (how long a returning page waits for the printer's
status) and 13 (the wording of a pairing not finished yet). Its entries are among the decisions of
[Part 3](#3-decisions-the-owner-may-want-to-overrule).

### 1.6 The telemetry: one connector's story in the log

The front server writes every line of its own, of the relay and of each connector's telemetry
into one file a minute in its log folder: for the running copy,
`/var/tmp/penguin-front/log/<year>/<month>/<day>/<time>-<letters>.jsonl`, named in UTC. Each
line is one JSON object; its `component` is `front`, `slice`, `relay` or `connector`. Every line
about one connector carries its id, `connector` (it starts with `d`; the connector's status command
shows it), and every line about one delivery job its id, `delivery` (it starts with `j`). To
read one connector's story in order, everything the connector reported beside everything the relay
saw of it:

```
grep -h '"connector": "d442906b840f3650b"' /var/tmp/penguin-front/log/*/*/*/*.jsonl
```

and one delivery job's, from the send to its end:

```
grep -h '"delivery": "jccb2c62b"' /var/tmp/penguin-front/log/*/*/*/*.jsonl
```

The lines of the last minute reach the folder at the next minute, or when the front server
stops. **A real excerpt**, from the closing walk's log folder
(`/var/tmp/penguin-closing-walk-5/log/`, Sun 11-29 20:00 to 20:04 PT), the first plate's
connector and delivery job, each line shortened to its time in Pacific time, its component, its
event and the fields that tell the story:

| Time (PT) | Component | Event | What it says |
|---|---|---|---|
| 20:00:17 | connector | `connector_started` | Version 1.1.0, Linux on aarch64, CPython 3.11.13; not paired; first run; `verified` false (no token yet) |
| 20:00:17 | connector | `printer_connecting` | Attempt 1, the printer's address typed |
| 20:00:18 | relay | `pair` | 201: the pairing code typed into the group `dev-group` |
| 20:00:27 | connector | `printer_connected` | 4 ms, TLS 1.2; `pairing_offered` follows, the code good for 900 s |
| 20:00:47 | relay | `token_collected` | The connector collected its token, 29 s after the code was typed |
| 20:01:01 | relay | `send`, `delivery_stage` | 202: delivery job `jccb2c62b`, 240,040 bytes; queued, then waiting for the connector |
| 20:01:02 | connector | `job_received` | Now `verified` true, with its group |
| 20:01:02 to 20:01:13 | relay | `delivery_stage` | Waiting for the printer, uploading, starting, printing |
| 20:01:12 to 20:01:22 | connector | `fetch_done`, `upload_done`, `gate_answered`, `start_sent`, `first_status_after_start`, `job_ended` | Fetch 17 ms; upload 6,207 ms over TLS 1.2; the start allowed; the printer's first status 0 ms after the start, showing the print; the connector's part over |
| 20:02:44 | relay | `delivery_ended` | Done: 12 s to the printer, 91 s printing |

The connector's reports reach the front server up to about ten seconds after the connector noted
them (each line carries both clocks, `connector_time` beside `time`), since the connector sends at
most one telemetry request every ten seconds. Two raw lines, as written (times in UTC):

```
{"time": "2026-11-30T04:00:17.352Z", "component": "connector", "event": "connector_started", "connector": "d442906b840f3650b", "group": null, "verified": false, "connector_version": "1.1.0", "os": "Linux", "os_version": "6.8.0-117-generic", "machine": "aarch64", "runtime": "CPython 3.11.13", "boot": "930330d1", "n": 1, "connector_time": "2026-11-30T04:00:17.327Z", "level": "info", "paired": false, "previous_run": "first", "relay_host": "127.0.0.1"}
{"time": "2026-11-30T04:01:22.847Z", "component": "connector", "event": "upload_done", "connector": "d442906b840f3650b", "group": "dev-group", "verified": true, "connector_version": "1.1.0", "os": "Linux", "os_version": "6.8.0-117-generic", "machine": "aarch64", "runtime": "CPython 3.11.13", "boot": "930330d1", "n": 7, "connector_time": "2026-11-30T04:01:13.177Z", "level": "info", "delivery": "jccb2c62b", "took_ms": 6207, "bytes": 240040, "attempts": 1, "tls_version": "TLSv1.2"}
```

The closing walk produced 22 connector lines, none of an error, since nothing failed. The
joined suite makes the connector fail on purpose (the printer lost and found again, the relay out
of reach, a failed fetch, a failed upload, an exception raised in the connector, the connector held
up past its wait) and holds every event of the owner's first set, and of the five events added
to it ([Part 3](#telemetrys-three-security-questions)), to arrive in the log folder with no
secret in any line, but two of the five added it cannot produce across the processes: the
computer having slept, and reports the connector had to drop
([printer-fixes-front-together, decision 3](orchestration/printer/records/printer-fixes-front-together.md#decisions-made)).
What each failure looks like in the log is the table "Diagnosing from the log" in
[the walk for the session at the H2S](guides/session-at-the-h2s.md#reading-the-log).

### 1.7 The walk for the session at the H2S, and the pairing page

[The session at the H2S: a walk](guides/session-at-the-h2s.md) is the session written out step
by step for the owner: what to bring, where the front server runs (three setups, one
recommended), 32 steps in six parts, how to read the log, what to do when a step fails, and a
sheet of every answer the session owes. It was tried against the simulated printer and never
at the H2S: of its 32 steps, 9 were tried as written, 12 in part, and 11 can be taken only at
the real printer
([printer-h2s-session-walk, Targets missed](orchestration/printer/records/printer-h2s-session-walk.md#targets-missed)).
Read it for the choices it leaves to the owner before the day ([Part 4](#the-session-at-the-h2s-where-the-front-server-runs-and-what-comes-back)),
and take its step 1.2, the rehearsal against the simulated printer, on the computer that will
be at the printer.

[How to pair a printer](guides/how-to-pair-a-printer.md) is the page the wizard's "How to pair
a printer" link opens, on GitHub. It is written for an administrator who is not a developer,
from the guides as built; its first section lists the steps unconfirmed until the session at
the H2S.

### 1.8 The joined suite, and how to run it

The joined suite starts the real front server running the real relay, the real slice service
with the stand-in Orca, the real connector and the simulated printer, each from its own command
on a port the system chooses, and drives them over HTTP and with the real wizard in Chromium:
pairing, a plate sent and followed to a finished print, every refusal of a send the processes
can produce, cancels in time and too late, a print gone quiet and Stop following, unpairing, a
connector switched off and on, restarts of the front server during a delivery job, a replaced
relay key, one group per connector, and the connector's story in
the log folder ([the joined suite's README](../together/README.md)). From the repository's
root:

```
make -C together install
make -C together test
make -C together test-orca
```

`test` builds the wizard first: 71 tests, 1,054.7 and 1,069.3 s in two runs, inside its limit
of 1,800 s. `test-orca` is the three walks with the real Orca, one of them the printer's; it
takes the shared lock for the real Orca itself: 3 tests in 37.7 s
([printer-closing-leftovers, Every suite](orchestration/printer/records/printer-closing-leftovers.md#every-suite-on-the-final-main)).
The browser printer tests alone, under the same limits and with the Chromium the install put
in place (the command builds the wizard first):

```
make -C together install
make -C together test TESTS=tests/test_browser_printer.py
```

10 tests in 317.1 s, run between Sun 11-29 20:56 PT (the first review of this guide) and
21:04 PT (the commit that records it); its exact start was not written down
([this guide's record](orchestration/printer/records/printer-owner-review-guide.md#the-first-reviews-findings)).
The command refuses, before the build, a `TESTS` that is empty, absolute, outside `tests/` or
climbs out of it with `..`, since any of these could run the real Orca without its lock; ten
tests added by this guide's batch check that, which makes the joined suite 81 tests where the
figures above count 71.

Each server's output is kept in the test's temporary folder; a failed test's folder holds the
front server's log folder, where the connector's lines are.

### 1.9 Which documents to read, in this order

1. [The phase 2 guide](phase-2-review-guide.md), then this guide.
2. [The plan, phase 5](plans/penguin-slicer-plan.md#phase-5-the-real-printer).
3. [Printer delivery's guide](../delivery/README.md), for what 1.4 names.
4. [The changes to the reviewed guides](orchestration/printer/changes-to-reviewed-guides.md),
   then the sections of [the wizard's guide](../wizard/README.md) they name, above all
   [After Send](../wizard/README.md#after-send) and
   [The printer-status icon](../wizard/README.md#the-printer-status-icon).
5. The two printer contracts: [the page's printer requests](../contracts/wizard-front-server.md#the-printer-from-phase-5)
   and [the relay and its caller](../contracts/relay-caller.md).
6. [The architecture](architecture.md), for [Printers](architecture.md#printers),
   [Security](architecture.md#security) and [What a restart does](architecture.md#what-a-restart-does).
7. The two seams, [the front server and the relay](orchestration/printer/seam-front-relay.md)
   and [the wizard and the front server, for the printer](orchestration/printer/seam-wizard-front-printer.md),
   with [the contracts' gaps](orchestration/printer/contract-gaps.md).
8. [The walk for the session at the H2S](guides/session-at-the-h2s.md) and
   [How to pair a printer](guides/how-to-pair-a-printer.md).
9. The batches' records, listed in [the printer work's index](orchestration/printer/README.md),
   for any decision below.

## 2. What falls short of a target

Each item gives the figure, the target, where it was measured and whether anything a user
does is affected. Every measurement was made on an aarch64 Linux machine of 8 processors and
12 GB, shared with up to three other builders, against the simulated printer, unless the item
says otherwise.

**Above all: nothing has met the real printer.** Every sequence of status documents the
simulated printer plays, the meaning of every printer error code, and every timing the rules
after a start command rest on are invented from one recorded status document and two
observations of an earlier test. The connector has never run on Windows, and no connector has
reached a relay on another computer. [What only the session at the H2S can settle](#what-only-the-session-at-the-h2s-can-settle)
gathers what that leaves open.

### The wizard

| What | Figure | Target | Where measured | A user affected |
|---|---|---|---|---|
| A page refreshed during a print | once sent an empty plate to be sliced, refused "it has no instances", and never came back to the print card; the same steps passed in the walks before and after; not reproduced, cause not found ([printer-closing-leftovers](orchestration/printer/records/printer-closing-leftovers.md#targets-missed)) | coming back to the print card | the closing walk, Sun 11-29 19:52 to 19:59 PT | Possibly, after a refresh; what the page then showed was not pictured |
| The browser suite beside four busy processes | 1, 1 and 2 failures of 303 in three runs ([printer-fixes-wizard](orchestration/printer/records/printer-fixes-wizard.md#the-suites-figures)); 304 of 304 in each of six runs later, three of them beside four busy processes and three alone ([printer-closing-leftovers](orchestration/printer/records/printer-closing-leftovers.md#targets-missed)), cause not found | never fails | `make -C wizard test-browser` | No |
| Three picture targets | `look-preview-step`, `look-print-card` and `look-final-fixes` stop before their last picture; cause not found, older than the closing batch ([printer-closing-leftovers](orchestration/printer/records/printer-closing-leftovers.md#targets-missed)) | they run | by running them | No: outside every suite |
| The icon beside the print card | up to ten seconds behind the card, since the page asks the printer's status every ten seconds; "Sending 100%" or "Heating" beside the card's "Printing 25%" ([printer-join-2](orchestration/printer/records/printer-join-2-wizard-browser.md#targets-missed)) | the guide shows them agreeing | the look | Yes, briefly; see [Part 4](#the-icon-up-to-ten-seconds-behind-the-print-card) |
| The icon while a start is not shown | reads Printing while the card reads Starting; for 5 min 42 s with the scenario `start_ignored` ([printer-h2s-session-walk](orchestration/printer/records/printer-h2s-session-walk.md#targets-missed)) | one state | the walk's trial | Yes; see [Part 4](#the-icon-says-printing-while-the-card-says-starting) |
| While a plate is on its way | no layer, time left or expected finish, which the mockup shows ([printer-join-2, decision 4](orchestration/printer/records/printer-join-2-wizard-browser.md#decisions-made)) | the mockup | the look | Yes; see [Part 4](#time-left-and-expected-finish-while-a-plate-is-on-its-way) |
| Between the upload's end and the start | the icon reads "Sending" with no figure for a second or two on one machine; the card keeps its bar full at 100% ([printer-fixes-wizard, finding 3](orchestration/printer/records/printer-fixes-wizard.md#the-findings-each-with-what-became-of-it)) | the share shown throughout | the joined walk | Slightly |
| A failed print's Details | do not say what to check, as the mockup's do ([printer-join-2, decision 6](orchestration/printer/records/printer-join-2-wizard-browser.md#decisions-made)) | the mockup | the look | Yes; see [Part 4](#what-a-failed-prints-details-say) |
| A page opened between a restart of the front server and the connector's next sync | shows the print card under Starting for a print under way, for at most about twenty seconds ([printer-join-2](orchestration/printer/records/printer-join-2-wizard-browser.md#targets-missed)) | the print's stage | by reading | Briefly |
| The user's other plate after a change of group or a refusal | shown as the greyed button following its stage, not the busy card, until the front server says which plate it is: at most one status (10 s) after it answers again ([printer-fixes-wizard](orchestration/printer/records/printer-fixes-wizard.md#targets-missed)) | the busy card | Node tests | Briefly |
| A page clock off by hours | could hide the last-print note of a new pairing's print, or show an earlier pairing's: the page compares its clock with the front server's ([printer-fixes-wizard](orchestration/printer/records/printer-fixes-wizard.md#targets-missed)) | the pairing's own prints | by reading | Only with a clock that far off |
| The paired printer's name on the Layout step's figures line | not built: the line names the printer profile ("Bambu Lab H2S 0.6 nozzle") with a printer paired or not ([printer-fixes-documents, decision 15](orchestration/printer/records/printer-fixes-documents.md#decisions-made)) | the guide's design | by reading | Slightly |

### Printer delivery

| What | Figure | Target | Where measured | A user affected |
|---|---|---|---|---|
| The first printer status after a delivery job's own deadline | still names the ended delivery job as the print on its way, for one answer, at most ten seconds on the page ([printer-closing-leftovers](orchestration/printer/records/printer-closing-leftovers.md#targets-missed)) | the job ended | a test written for coverage | Briefly |
| Offers of a pairing code | six addresses offering without pause, or thirty unpaired connectors at their own pace, use up the relay's sixty a minute, and pairing waits for the minute to pass for everybody; stated in the guide as accepted ([printer-fixes-delivery](orchestration/printer/records/printer-fixes-delivery.md#targets-missed)) | pairing always possible | by reading | Only under abuse, or with many unpaired connectors |
| A connector id known before its connector is paired | can be taken first by a signed-in user of another group, who then keeps the real connector from pairing until her group unpairs; she gains nothing of the other group's ([printer-fixes-delivery](orchestration/printer/records/printer-fixes-delivery.md#targets-missed)) | a connector pairs with its own group | a test | Only under abuse; an accepted risk in the guide |
| A refused request for a print's progress stream | counts toward no limit: 500 requests write 500 lines of under 200 bytes ([printer-fixes-delivery, decision 15](orchestration/printer/records/printer-fixes-delivery.md#decisions-made)) | every request counted | a test | No |
| After a restart, a print said sent and not yet shown | is refused Stop following as "still reporting" rather than "not shown yet" ([printer-delivery-second-look](orchestration/printer/records/printer-delivery-second-look.md#targets-missed)) | the right refusal | by reading | Rarely; only in that moment |
| The connector's stop | a termination signal (a service manager's stop) is not caught, so it writes no stopping report; only Ctrl-C is ([the details, Connector telemetry](../delivery/README-details.md#connector-telemetry)) | a clean stop | by reading | No; the next start reports the run as cut off |
| Printed files on the printer | never removed, against the plan's "nothing accumulates on disk"; a failed upload does not say the storage may be full ([the guide](../delivery/README.md#printed-files-left-on-the-printer)) | nothing accumulates | by reading | Some day an upload fails; see [Part 4](#open-items-of-the-living-guides) |
| Capacity | 100 threads and about fifty idle connectors' held syncs never measured hosted; the held wait never held through Cloudflare and Railway ([the guide](../delivery/README.md#capacity)) | measured | none | Not on one machine |
| Coverage, statements and branches together, of the relay's and the connector's packages | 99.33% and 98.28%, back above 99.2% and 98.2% at 0df33aa after falling to 97.1% and 97.6% ([printer-closing-leftovers, item 14](orchestration/printer/records/printer-closing-leftovers.md#the-items-one-by-one)) | never falls | `make -C delivery coverage` | No: met |

### The front server

| What | Figure | Target | Where measured | A user affected |
|---|---|---|---|---|
| The fast suite's time | 13.7 to 17.3 s in three runs ([printer-closing-leftovers](orchestration/printer/records/printer-closing-leftovers.md#every-suite-on-the-final-main)), where the phase 2 guide gives 7.4 to 9.7 s | "finishes in seconds" | `make -C front test` | No; the phase 2 guide's Part 4 holds the choice |
| The stop's bound | can run about 15 s past it: the relay's own stop, up to 10 s, and the web server's end, up to 5 s, are outside it ([printer-join-1](orchestration/printer/records/printer-join-1-real-relay.md#targets-missed)) | within the bound | by reading | No, if the bound is set at least 15 s below Railway's |
| No secret in any line | rests partly on the relay: the front server withholds by field name and its own keys only, so a secret in a field of another name is written as given ([front-p3](orchestration/printer/records/front-p3-log-telemetry-whole.md#targets-missed)) | no secret in any line | tests | No; no test found one |
| The client's address the relay counts offers for | the connection's own; the address Cloudflare reports is phase 3's ([front-p1](orchestration/printer/records/front-p1-relay-standin-store-routing.md#targets-missed)) | the real client | by reading | Not on one machine |

### The joined suite

| What | Figure | Target | Where measured | A user affected |
|---|---|---|---|---|
| Not reached across the real processes | Offline at two minutes, a connector silent at a send, a printer with no status ([printer-join-2](orchestration/printer/records/printer-join-2-wizard-browser.md#not-done)); a restart of the front server just after a connector went silent ([printer-join-1](orchestration/printer/records/printer-join-1-real-relay.md#targets-missed)); the computer having slept and reports dropped ([printer-fixes-front-together](orchestration/printer/records/printer-fixes-front-together.md#decisions-made)) | every row | the joined suite | No; each is tested against fakes |
| The suite's time | 1,054.7 and 1,069.3 s for 71 tests ([printer-closing-leftovers](orchestration/printer/records/printer-closing-leftovers.md#every-suite-on-the-final-main)) | inside its 1,800 s limit | `make -C together test` | No |
| The test of a connector held up | not proven free of a rare failure: two windows of microseconds remain ([printer-fixes-front-together](orchestration/printer/records/printer-fixes-front-together.md#targets-missed)) | never fails | five runs | No |

### Tests written after their code, and the documents

Every lane's records say that some tests were written after their code and seen to fail only
under a mutation made by hand, or not at all; the plan asks that each be written first and
seen to fail. The records name each case in their "Targets missed", for example
[printer-join-2](orchestration/printer/records/printer-join-2-wizard-browser.md#targets-missed),
[printer-delivery-second-look](orchestration/printer/records/printer-delivery-second-look.md#targets-missed)
and [printer-fixes-front-together](orchestration/printer/records/printer-fixes-front-together.md#targets-missed).
77 broken links remain in the frozen records of earlier work under `docs/orchestration/`;
the living documents have none
([printer-closing-leftovers, item 13](orchestration/printer/records/printer-closing-leftovers.md#the-items-one-by-one)).

### What was not built, or not measured

- **The session at the H2S, and recordings in place of the invented scenarios.**
- **The paired printer's name on the Layout step** (above).
- **A raw mode of the connector's record command**, without which the session cannot tell
  whether the H2S sends whole status documents or only changes, nor how often it repeats an
  unchanged one ([printer-h2s-session-walk, decision 4](orchestration/printer/records/printer-h2s-session-walk.md#decisions-made)).
- **A joined test that a page opened after a new pairing shows no earlier last print**: the
  relay's test and a check across the real processes stand for it
  ([printer-closing-leftovers, Not done](orchestration/printer/records/printer-closing-leftovers.md#not-done)).
- **Not measured**: a connector on another computer; Windows; the fetch and the upload of a 14 MB
  and a 50 MB plate (the share sent was seen rising on a 3.8 MB plate only); the front server's
  memory with fifty held syncs; Setups B and C of the walk for the session.

### What only the session at the H2S can settle

Gathered from printer delivery's guide and details, the wizard's guide, the pairing page and
the walk. [The sheet](guides/session-at-the-h2s.md#the-sheet) of the walk has every one with
the step that settles it and a space for the answer.

**What the printer reports.**

- A whole print recorded, one stopped on the screen and one paused by hand, to replace the
  invented scenarios.
- Whether the H2S sends whole status documents or only changes; how often an idle or paused
  printer sends; whether it answers a request for a whole report every 10 s for ten minutes;
  how old its last report may be (taken as fresh up to 15 s).
- What an idle H2S reports at power-on, after a finished print and after a stopped one; any
  main state the connector's table does not list, which as built refuses every send.
- Whether a pause, an open door or a filament run-out sets an error code, and whether the
  printer ever reports "failed" for something a person can clear.
- The codes for a stop on the screen, for filament run out and for an open door (assumed
  0300 400C, 0700 8011 and 0500 400E); every error meaning is provisional.
- Whether its stages come in order and its minutes left are minutes.

**What happens after a start command.**

- The first status documents after the connector's start command, one by one: after a finished
  print, after a stopped one, from power-on. They set the two minutes before a left-over end
  can count.
- How long the H2S takes to show a print, for a small and a large file. It sets the minute
  before "start not shown yet" and the five minutes before "did not start"; if the H2S is slow
  or keeps an old end, the timed rule gives way to another ([the guide](../delivery/README.md#the-two-timed-limits-on-a-start)).
- Whether it accepts a start from its finished and failed states with nothing cleared at its
  screen; how long its failed state stays.
- What a start command does while it prints (optional in the walk).
- The network cut between the upload and the start, and the printer switched off during a
  print and on again: whether the rules that a print never starts twice hold.

**The file side.**

- The TLS version on the printer's file port, and whether a whole file arrives.
- The format of the printer's file listing, and its answer to removing a file it does not
  have.
- A cancel during the upload removing the partial file from the listing.
- The printer's storage, and what removing a file while or after it prints does: this decides
  the printed files left on the printer.
- Fetch and upload times of a 14 MB and a 50 MB plate, which decide whether three attempts at
  each and the 15 minutes from collection to the start gate are enough.

**The printer's mode and the administrator's steps.**

- Whether the H2S really refuses a start from the connector unless it is in LAN-only mode with
  Developer Mode on, and what it gives up in that mode.
- Where its menus, access code, address and serial number are; whether it announces itself on
  a school's network; what name it reports.
- How someone who is not a developer installs the connector.

**The connector's computer, on Windows.** Installing in a fresh Python; pair writing its settings
in the default folder; run and Ctrl-C; status and record; finding the printer through the
firewall; a file name with ":" or "?"; whether record and run can be connected at once.

**What the wizard shows.** The printer's real words while heating, waiting and failing; the
failure sentences and the codes the Details name; the share sent on a real upload.

**Telemetry from a real connector about a real printer.** `first_status_after_start` and both
TLS versions, which the connector reports for every printer from then on.

**What needs the hosted front server as well** (phase 3): a relay a connector reaches from another
machine; whether Cloudflare challenges a connector; the held wait and progress streams through
Cloudflare and Railway; the memory with fifty held syncs.

## 3. Decisions the owner may want to overrule

These are the builders' decisions that change a guide the owner reviewed, depart from the
mockup, that a user or an administrator sees, that changed a contract, or that answered a
question the plan left open. Each gives what was decided, why, and what would have to change
to overrule it, with a link to its record. Every other decision is in the records, listed in
[the printer work's index](orchestration/printer/README.md). A record named "printer-0" is
[the first batch's](orchestration/phase-2/records/printer-0-contracts-and-telemetry-design.md),
kept beside phase 2's records.

### Across the components

#### Telemetry's three security questions

The plan names three security questions of connector telemetry. Each was answered by the first
batch and built by printer delivery's sixth
([printer-0, decisions 26 to 28, 40 to 42, 48 to 50 and 54](orchestration/phase-2/records/printer-0-contracts-and-telemetry-design.md);
[delivery-6, decisions 4 to 10](orchestration/printer/records/delivery-6-telemetry-words-whole.md#decisions-made)):

- **What proves a report comes from a paired connector: the connector's token**, the one its syncs
  carry. A report whose token names another connector than the report's is refused. A report with
  no token, before pairing or after an unpairing when telemetry is most needed, is still kept,
  marked unproven, never put with a group, and counted for its address and against a daily
  figure for the whole relay. The rate limit is counted before the token is proven. To
  overrule: refuse reports without a token, and lose the view of a connector that cannot pair.
- **What a report never holds:** the printer's access code, the connector's token, a pairing code,
  the contents of any file, the settings file's text, the connector's environment, or a path on
  the connector's computer, which could name its user. The connector removes the three secrets from
  any message and cuts every text to a fixed length; the relay cuts again, and removes a pairing
  code in its display form too. The guide's recommendation named the first three; the rest are
  the builder's.
- **The limits.** The connector sends at most one request every ten seconds, of at most 50 reports
  and 32 KB; a report is at most 2 KB, and an error's report is shortened to fit, its trace
  first, so that it is never lost for its size. The relay lets a paired connector make 12 requests
  a minute and keeps 60 of its reports a minute and 5,000 a day. Without a token: 60 requests a
  minute from one address, 30 reports a minute and 1,000 a day kept for an address, and 300 a
  minute and 10,000 a day for the whole relay. The connector keeps at most 500 unsent reports in
  its memory, none on its disk; the relay remembers at most 2,000 unproven senders. At the
  most a line is about 2.75 KB, so a broken paired connector adds about 14 MB of log a day, one
  address without a token about 2.75 MB, and every report without a token together about
  27.5 MB ([the guide's Limits](../delivery/README.md#connector-telemetry); printer-0 gave 2.5 KB,
  12.5 MB and 25 MB, before the relay's own cut). The cost of the whole relay's 10,000: a
  stranger with ten or more addresses can use it up, and every unpaired connector's reports are
  then dropped until midnight UTC. To overrule: the figures, each a setting of the relay
  ([Part 4](#the-allowance-for-unproven-telemetry)).

**Telemetry travels in a request of its own,** beside the sync, not inside it. A held sync waits
up to 55 seconds and an unpaired connector has no sync, so only a request of its own covers both.
The older text of printer delivery's guide said a connector's errors arrive with its ordinary
requests; the guide, the architecture and the plan were reworded. To overrule: put the reports
in the sync and accept the delay and the gap before pairing
([printer-0, decision 25](orchestration/phase-2/records/printer-0-contracts-and-telemetry-design.md)).

The owner's first set of events (connecting to the printers, sending jobs, errors and
exceptions) was kept and five events added for what the plan calls hard to foresee: the relay
out of reach, the computer slept, the connector running late, the pairing code offered, reports
dropped (printer-0, decision 30).

#### One group per connector: the security fault the final review found

**What it was.** The relay kept what it held for a printer (the print about to be handed out,
the connector's waiting sync, its last sync, its offers) by the connector's id alone, and nothing
stopped two groups' records from naming the same connector. A connector's id is chosen by the connector
and is no secret: it is in every log line, the status command prints it, and a refusal shown to
every user of a group gave it. Any signed-in user who knew another group's connector id could
offer a pairing code of her own under that id, type it into her own group, and then her sends
printed on the other group's printer, and her forged connector could collect the other group's
plates and fetch their sliced files. An honest case reached the same state: a connector's pair
command run again with its option to start afresh, and the new code typed into a second group.

**How it was found.** By the final review's reviewer who read the code, on the real relay in
printer delivery's own test bench, as an attack and as the honest case; no earlier record or
test had a case of one connector in two groups.

**How it was closed** ([printer-fixes-delivery, decisions 1 to 6 and 18](orchestration/printer/records/printer-fixes-delivery.md#decisions-made)):

- Everything the relay holds for a printer is now kept for the group and the connector together.
- An offer under the id of a connector a group has paired counts only when it carries that
  connector's token of that pairing, so a stranger's code under it pairs nothing. A code ends
  another group's pairing only when its offer was proven against that very pairing; the second
  review of the fix found that an offer made before the group paired still could, and that was
  closed too.
- A token names the pairing it was issued for, so the token of an earlier pairing never works
  again. Tokens issued before are accepted and replaced at the connector's next sync, so no
  installed connector is cut off.
- A code offered by two connectors pairs neither.
- **What happens to the first group when its connector is paired into a second:** the first
  pairing ends at that moment and its users see no printer paired, except while a delivery job
  of the first group has not ended, when the code is refused as a wrong one would be. The
  guides were silent; this is a new undecided item of printer delivery's guide, built on its
  recommendation ([A connector paired into a second group](../delivery/README.md#a-connector-paired-into-a-second-group)).
  To overrule: refuse the typing until the first group unpairs.

Both the attack and the honest case are tests in printer delivery's suite, and the attack is a
test of the joined suite against the real processes.

**The residual risks the record lists:** a connector id known before its connector is paired can be
taken first, keeping the real connector from pairing until the taker's group unpairs (an accepted
risk in the guide; the remedy, the connector making a new id when its offers are refused, is not
built); two pairings of one connector into one group within the same second share a token and a
proof (accepted); a token from before the fix comes back to life at a later pairing until its
connector has synced once; and six addresses offering without pause use up everyone's offers for
the minute.

#### The two fields added to the contracts, and what the mockup shows that cannot be known

The mockup and the wizard's guide show a share sent ("Sending 40%") and a failed print's
Details; the contracts carried neither. The orchestrator treated both as requirements the
contracts missed, not as open choices, and batch printer-join-2 added them to both contracts
([printer-join-2, decisions 1 to 7](orchestration/printer/records/printer-join-2-wizard-browser.md#decisions-made)):

- **The share sent** is the share of the sliced file uploaded to the printer, from the connector's
  own count of bytes, shown on the icon, the printer details, the busy card and the print card
  while the file uploads, and nothing otherwise. The fetch does not count, since nothing has
  reached the printer while the connector fetches. To overrule: another name or form in both
  contracts, or count the fetch.
- **A failed print's details** are a sentence on the final report of a print the printer itself
  failed: the printer's error code as Bambu's wiki writes it, and that its screen shows the
  fault with its own help. To overrule: a field of the error report instead, or Details for a
  printer error at the start too.

What the mockup shows that nothing can know, and so is not shown: the time left, the expected
finish and the layer while a plate is on its way, since nothing reports the print's time before
the printer does and the slice's own estimate says nothing of the upload or the wait
([Part 4](#time-left-and-expected-finish-while-a-plate-is-on-its-way)); and what to check in a
failed print's Details, since printer delivery knows no fault's remedy and the mockup's was
invented ([Part 4](#what-a-failed-prints-details-say)).

#### The contracts written without a design spec

The first batch wrote both printer contracts from the guides and the code as built
([printer-0](orchestration/phase-2/records/printer-0-contracts-and-telemetry-design.md#decisions-made)).
The decisions a user or another component meets:

| What was decided | Why | To overrule | Record |
|---|---|---|---|
| Two printer states beyond the wizard's guide's: the connector answers but cannot reach the printer (the icon's Offline), and a state printer delivery does not understand (a grey dot and "?"), each with a sentence in the printer details and an amber message on the Send step, added to the reviewed guide | Printer delivery refuses a send in both cases, so the page needs a state to show before Send is pressed | Fold both into Offline or into "not heard from" | printer-0, decision 11 |
| "Failed" comes from the printer's own report; a print no longer followed never makes it | The wizard's guide recommends reporting a print no longer followed apart | The group's last failed delivery job also makes it | printer-0, decision 12 |
| A last print ends "stopped following" or "given up" beside done, failed and cancelled, so the wizard says how it ended is not known | The recommendation of the wizard's open item | Both fold into failed | printer-0, decision 13 |
| A send carries only the slice job; the front server writes the plate's one-line description at submission | The recommendation of the open item in both guides | The page writes it | printer-0, decision 14; [the wording](orchestration/printer/records/printer-fixes-front-together.md#decisions-made), decision 2: "12 instances: Gusset Plate and L Bracket" |
| Every refusal of a send is 409, tried in a fixed order; a repeat of a send is checked first and answered with the delivery job already under way | As built; the repeat first is the only order in which a lost answer's resend is answered 202 | The contract's table and printer delivery's together | printer-0, decisions 15, 36 |
| The nine stage labels in new words ("Waiting for the computer beside the printer", "Fetching the file", …) | The plan named printer delivery's words as future work this phase needs | New words in the stage table | printer-0, decision 19 |
| The page asks the printer's status every 10 s | The figure the wizard's details had proposed | One figure | printer-0, decision 20 |
| A printer's name is never empty: one that reports none is named by its model | So the page always has a name to show | Allow none, and say what the wizard shows | printer-0, decision 21 |
| A send of a plate sliced under another group is refused 404, like one not known | Otherwise the sweep could remove a sliced file while another group's printer printed it | Key the relay's delivery jobs by slice across groups | printer-0, decision 35 |
| "The printer is busy" means the printer's own report shows a print; before it does, a send meets "another print is already on its way" | Step 4 of the send names the printer's own report; the wizard's fakes read it otherwise | Refuse as busy whenever the icon reads Heating or Printing | [printer-join-1, decision 7](orchestration/printer/records/printer-join-1-real-relay.md#decisions-made) |
| The relay's start reads every group's records at its first round | Its sweeps need them; the contract said records are read only when first needed | The contract's Start row | [printer-closing-leftovers, decision 5](orchestration/printer/records/printer-closing-leftovers.md#decisions-made) |

#### The mismatches the seam reviews found

[The seam between the front server and the relay](orchestration/printer/seam-front-relay.md#mismatches),
batch printer-join-1, Sat 11-28:

| # | The mismatch | Which side departed | What became of it |
|---|---|---|---|
| 1 | A stop closed every connection before the relay's stop, so the held syncs' answers never reached a connector | The front server | Fixed: the stop answers them first and waits up to 5 s for them to be sent |
| 2 | The real relay may hand a report before its call to follow returns; the stand-in relay never did | The stand-in relay (the contract allows it) | The stand-in relay can now, and two tests hold the front server to it; the front server was right, untested |
| 3 | "The printer is busy" or "another print on its way" while a print is starting | The contract's words | Fixed in the words, the relay's reading (above); the wizard's fakes followed in the next seam |
| 4 | The fast suite's watch for secrets knew the stand-in relay's codes and tokens, never the real relay's | The fast suite's guard | Fixed: it learns the real relay's codes, tokens and download addresses |
| 5 | The front server's command made no relay | The front server | Fixed: the command runs the relay |

[The seam between the wizard and the front server, for the printer](orchestration/printer/seam-wizard-front-printer.md#mismatches),
batch printer-join-2, Sat 11-28 to Sun 11-29:

| # | The mismatch | Which side departed | What became of it |
|---|---|---|---|
| 1 | "The printer is busy" while a print is starting | The wizard's two fakes | Fixed in both fakes |
| 2 | The share of a plate sent | The contract (no field) | Fixed: the share sent added (above) |
| 3 | A failed print's Details | The contract (no field) | Fixed: a failed print's details added (above) |
| 4 | The print card's share counted the fetch as sent | The wizard | Fixed: the upload's alone |
| 5 | Send with a long printer name ran past the panel at 320 px | The wizard | Fixed first with an ellipsis; since printer-fixes-wizard the button says Send alone when the whole label does not fit |
| 6 | No share sent between the upload's end and the start | Neither | Left by the seam; since printer-fixes-wizard the card keeps its bar full at 100% there, and the icon still reads Sending with no figure |
| 7 | The card lit Printing, then went back to Heating, before the printer had reported the print; after a restart of the front server it went back to Starting | The relay, by the stage table's words | Fixed in the wizard: such a report stands under Starting, or where the printer's word last put the card; since printer-fixes-wizard the card also keeps its last figures across a restart |

[The contracts' gaps](orchestration/printer/contract-gaps.md) lists 34 places where the two
printer contracts said nothing or could not tell two cases apart, as the front server's and the
wizard's lanes met them. One mismatch (printer delivery's sentences, in old words) was closed
by printer delivery's batch on its words; two gaps (answers with no example file, and three
requests' rate-limit rows) by batch printer-second-look-and-gaps; two (the share sent and a
failed print's details) by printer-join-2. Every other entry was built alike on both sides, or
concerns one side only.

### Printer delivery

| What was decided | Why | To overrule | Record |
|---|---|---|---|
| **The connector has no default address.** Its pair command must be given PenguinSlicer's address and says so in plain words; pair on a connector paired before reuses the address in its settings | The default was PenguinCAM's production server, where no PenguinSlicer runs; nothing is sent where a person did not name it | Set a default (PenguinSlicer's hosted address, once it exists) | [printer-fixes-delivery, decision 8](orchestration/printer/records/printer-fixes-delivery.md#decisions-made) |
| **The connector's new name: `penguinslicer-connector`**, in what it sends the relay, its command and its archive; on its screen "PenguinSlicer's printer program", and the relay is "PenguinSlicer" in every sentence an administrator reads | One name, PenguinSlicer; the relay still reads the old name from connectors installed before | The strings in the connector | [printer-fixes-delivery, decision 9](orchestration/printer/records/printer-fixes-delivery.md#decisions-made); [printer-closing-leftovers, decision 3](orchestration/printer/records/printer-closing-leftovers.md#decisions-made) |
| **Printer delivery's older relay is removed**, with its error codes and its tests; one relay, the contract's, and a stand-in caller for printer delivery's own runs on one machine | Two relays with two behaviours; the older one's codes appear in no contract | Keep a code the front server would want | [printer-delivery-second-look, decisions 5, 14](orchestration/printer/records/printer-delivery-second-look.md#decisions-made) |
| **A print the printer stops showing has gone quiet at once**, its figures those of the last report that showed it | A printer back idle mid-print showed a fresh "Printing 0%" for about a minute | A field of its own in the progress report | [printer-closing-leftovers, decision 1](orchestration/printer/records/printer-closing-leftovers.md#decisions-made) |
| **A last print belongs to the pairing it was sent under**: after a new pairing, or with none, a page finds no earlier last print | A page opened after a new pairing showed the earlier pairing's "Last print finished" | Name the pairing in the last print and let the page decide | [printer-closing-leftovers, decision 2](orchestration/printer/records/printer-closing-leftovers.md#decisions-made) |
| A pairing code lasts fifteen minutes, counted by both halves; the code waits in a file of its own; the pair command's option for a new lasting code is removed | Codes are used once | Restore nothing; change the figure | [delivery-3, decisions 1 to 3, 10](orchestration/printer/records/delivery-3-pairing-sending.md#decisions-made) |
| The printer's name and model come only from the printer's announcement on the network | The status documents carry neither | Read them elsewhere, if the H2S gives them | [delivery-3, decision 6](orchestration/printer/records/delivery-3-pairing-sending.md#decisions-made) |
| A sync is held only when the connector asks; after a deploy the connector waits a random time up to 10 s; a print has gone quiet after more than 40 s without news | Installed connectors that never ask must keep working; the random wait spreads the connectors over the new front server | The figures | [delivery-4, decisions 1, 9, 10](orchestration/printer/records/delivery-4-rhythms-file-wizard-needs.md#decisions-made) |
| After a replacement of the relay's key, the printer's record moves to the new key only once the connector uses its new token; a fetch the relay does not answer waits up to ten minutes; a connector below a stated version is refused (set to refuse none); the connector built here is version 1.1.0 | So the list of connectors still to be given a token is exact, and a deploy during a fetch interrupts nobody | Each figure or rule | [delivery-5, decisions 2, 12, 13, 26](orchestration/printer/records/delivery-5-keys-limits-stop-log.md#decisions-made) |
| A print taken up after a restart, said sent and not yet shown, has the printer's five minutes before it is taken as vanished | A restart in that moment ended prints the printer then showed | Restore it as "start not shown" | [printer-delivery-second-look, decision 12](orchestration/printer/records/printer-delivery-second-look.md#decisions-made) |
| The marker of a connector's run is never removed at a clean stop | Removing it makes a clean previous run look like a first run | Remove it and lose "first" | [printer-delivery-second-look, decision 2](orchestration/printer/records/printer-delivery-second-look.md#decisions-made) |
| "Sending cancelled. Nothing reached Shop H2S and nothing will print." is kept for a cancel during the upload | True of the end: the cut upload's part is removed from the printer before the delivery job ends | The wizard's sentence | [printer-fixes-delivery, decision 13](orchestration/printer/records/printer-fixes-delivery.md#decisions-made) |
| **The connector's new settings for tests**: `run --pairing-offer-seconds` (default 30; the joined suite gives 6), the simulated printer's `--upload-bytes-per-second` and `--keep-files` | A pairing across real processes waits up to thirty seconds; an upload over loopback is over before anything sees it; a test compares the bytes received | Remove them and wait the thirty | [printer-join-2, decisions 9, 10](orchestration/printer/records/printer-join-2-wizard-browser.md#decisions-made); [printer-join-1, decision 8](orchestration/printer/records/printer-join-1-real-relay.md#decisions-made) |

### The front server

| What was decided | Why | To overrule | Record |
|---|---|---|---|
| **The development identity on an address other than loopback** starts, and warns on its screen and in its log that anyone who reaches it is signed in, can pair and start a print, and that connectors' requests then cross the network unencrypted; the rule "loopback only, unless nobody else reaches the address" is in the guide | The owner's own copy runs on 0.0.0.0 in a container only the Mac reaches; a warning costs it nothing | Refuse it unless a setting says the risk is accepted ([Part 4](#the-development-identity-on-an-open-address-warn-or-refuse)) | [printer-fixes-front-together, decision 1](orchestration/printer/records/printer-fixes-front-together.md#decisions-made) |
| The command that prints the connectors still on the relay's previous key is built, `python -m penguin_front previous-key-connectors`, though printer delivery's guide left whether it is wanted to the owner | Its half in the relay was built; without it the previous key waits a week at each replacement | Remove the subcommand ([Part 4](#the-command-that-lists-connectors-on-the-previous-key)) | [printer-fixes-front-together, decision 4](orchestration/printer/records/printer-fixes-front-together.md#decisions-made) |
| The relay's key is required with the development identity off; a previous key alone stops the start; on one machine with the development identity a key is made at start, so a restart there means pairing again | No front server outside development runs without the key | Another rule for one machine | [front-p1, decisions 6, 8](orchestration/printer/records/front-p1-relay-standin-store-routing.md#decisions-made) |
| The web server's bound on a request's body, about 7.5 MB, holds for the connectors' requests too, where the contract had said the front server adds no limit of its own | Nobody can make it store gigabytes on disk | Lift it for paths under the connector's | [front-p1, decision 24](orchestration/printer/records/front-p1-relay-standin-store-routing.md#decisions-made) |
| A send's checks never ask the slice service; when the state bucket cannot say whether a print uses a sliced file, the file is kept | A send must not fail for the slice service; a moment not known is better not named | Ask, or reckon the file not kept | [front-p2, decisions 11, 12](orchestration/printer/records/front-p2-printer-requests-streams.md#decisions-made) |
| One sentence for an expired sliced file, naming both rules ("after its slice ends, or after its last print ends"); the refusal of a fifth progress stream says "more slices and prints at once" | One sentence for one code; a print's stream counts toward the four | Two sentences | [front-p2, decisions 18, 19](orchestration/printer/records/front-p2-printer-requests-streams.md#decisions-made) |
| The front server withholds fields only a secret could fill, and the relay's keys, from the relay's lines, as a second guard; a relay that fails to start stops the front server's start | Keeping secrets out is the relay's duty; serving pages without the printer would hide the fault | Write the relay's lines as given; start without it | [front-p3, decisions 4, 9](orchestration/printer/records/front-p3-log-telemetry-whole.md#decisions-made) |
| One deadline for the whole stop; the stop waits up to 5 s for the connectors' answers; the test of users at once runs on 107 threads, not 100 | Mismatch 1 of the seam; fifty idle connectors' held syncs beside forty streams | The figures | [printer-join-1, decisions 2, 12, 16](orchestration/printer/records/printer-join-1-real-relay.md#decisions-made) |

### The wizard

#### Behaviour

| What was decided | Why | To overrule | Record |
|---|---|---|---|
| **The wizard's guide gains two printer states** (above), their icon rows and amber messages | The contract's two states | Fold them | printer-0, decision 11 |
| **No time left or finish while a plate is on its way**; the guide's rows changed | Nothing knows them ([Part 4](#time-left-and-expected-finish-while-a-plate-is-on-its-way)) | Show the slice's estimate, marked | [printer-join-2, decision 4](orchestration/printer/records/printer-join-2-wizard-browser.md#decisions-made) |
| A print the relay calls printing before the printer has shown it stands under Starting on the card; the icon may read Printing then | The card never shows Heating as done before the printer heated | Have the relay stay in starting ([Part 4](#the-icon-says-printing-while-the-card-says-starting)) | [printer-join-2, decisions 17, 22](orchestration/printer/records/printer-join-2-wizard-browser.md#decisions-made) |
| After a restart of the front server the card keeps its last figures (percent, layer, time left, finish as of then), not the printer's words | The architecture's restart table; the relay has none of the printer's word until the next sync | Keep the printer's last word in the delivery job's record, a contract change | [printer-fixes-wizard, decisions 1, 2](orchestration/printer/records/printer-fixes-wizard.md#decisions-made) |
| After a whole upload, while the connector waits to start, the bar stays full at 100% with "The file is on the printer." | The card went back to an empty bar | Another sentence | [printer-fixes-wizard, decision 3](orchestration/printer/records/printer-fixes-wizard.md#decisions-made) |
| The user's own other plate, sent from another tab, is shown as the busy card "printing your other plate"; a print the page cannot yet place is never called that | The guide had no row; the other mistake tells a user the plate just sent is another | The three sentences | [printer-fixes-wizard, decisions 5, 8, 11](orchestration/printer/records/printer-fixes-wizard.md#decisions-made) |
| The last-print note goes with the pairing | It survived an unpairing | Drop it at the next send only | [printer-fixes-wizard, decision 7](orchestration/printer/records/printer-fixes-wizard.md#decisions-made) |
| Against a front server with no printer the icon is hidden and not asked again; any other refusal is the grey dot and "…"; "…" from the page's load until the first answer | Such a page is as phase 2 showed it; the icon never shows a state it was not told | Show "…" and keep asking | [wizard-p1, decisions 2, 3, 4](orchestration/printer/records/wizard-p1-fake-following-icon.md#decisions-made) |
| No notification after an unpairing | The guide says only that the icon then says No printer | A sentence ([Part 4](#no-notification-after-an-unpairing)) | [wizard-p2, decision 9](orchestration/printer/records/wizard-p2-pairing-send.md#decisions-made) |
| Unpair is off while PenguinSlicer follows a print, a quiet one too | The relay refuses then | Allow it for a quiet print | [wizard-p2, decision 8](orchestration/printer/records/wizard-p2-pairing-send.md#decisions-made) |
| With no printer status the page can show, the Send step is phase 2's: Download alone; the no-printer message has no Download of its own beside the footer's | Never name a printer the page does not know | "Waiting to hear from the printer." | [wizard-p2, decisions 12, 15](orchestration/printer/records/wizard-p2-pairing-send.md#decisions-made) |
| "Sending…" stays on the button after a send's acceptance until the printer's status next answers; while the send waits, the plate-clear line stays | Nothing is accepted until the answer comes | The button's words | [wizard-p2, decision 20](orchestration/printer/records/wizard-p2-pairing-send.md#decisions-made); [printer-second-look-and-gaps, decision 3](orchestration/printer/records/printer-second-look-and-gaps.md#decisions-made) |
| One delivery job is followed at a time, the user's latest of the current group | The guide names one print card | A list | [wizard-p3, decision 1](orchestration/printer/records/wizard-p3-after-send-quiet-last-print-whole.md#decisions-made) |
| Stop following's refusals show the fresh figures only; a print printer delivery gave up leaves a warning notification | The details' table | Show the refusal's sentence | [wizard-p3, decisions 10, 12](orchestration/printer/records/wizard-p3-after-send-quiet-last-print-whole.md#decisions-made) |

#### The wizard: departures from the mockup

| Where | The difference | Record |
|---|---|---|
| The printer's name | "Bambu Lab printer", the relay's name for a printer whose address was typed, where the mockup has "Shop H2S" | [printer-join-2](orchestration/printer/records/printer-join-2-wizard-browser.md#targets-missed) |
| The printer details | Rows for a figure not yet reported are left out where the mockup draws every row; the pairing form, which the mockup never drew, placed under the line "PenguinSlicer needs to be paired with a printer"; the two new states' rows; "is printing; unpair it when the print has ended" under Unpair | [wizard-p1, decision 7](orchestration/printer/records/wizard-p1-fake-following-icon.md#decisions-made); [wizard-p2, decision 2](orchestration/printer/records/wizard-p2-pairing-send.md#decisions-made) |
| The Send button | "Send" alone when "Send to Bambu Lab printer" does not fit (at 320 px) | [printer-fixes-wizard, decision 6](orchestration/printer/records/printer-fixes-wizard.md#decisions-made) |
| The print card while sending | No layer, time left or finish; a line under the track in printer delivery's words, which the mockup never drew; "0%" and "sent at" only | [printer-join-2](orchestration/printer/records/printer-join-2-wizard-browser.md#targets-missed); [wizard-p3, decision 3](orchestration/printer/records/wizard-p3-after-send-quiet-last-print-whole.md#decisions-made) |
| The failed card | Details give the printer's code and that its screen shows the fault, not what to check | [printer-join-2, decision 6](orchestration/printer/records/printer-join-2-wizard-browser.md#decisions-made) |
| A print gone quiet | Its look was designed here: figures, track and bar at half opacity, a grey still dot, the amber line, Stop following where Cancel sending stands | [wizard-p3, decision 24](orchestration/printer/records/wizard-p3-after-send-quiet-last-print-whole.md#decisions-made) |
| The Layout step | Names the printer profile, also with a printer paired (not built: [Part 2](#the-wizard)) | [printer-fixes-documents, decision 15](orchestration/printer/records/printer-fixes-documents.md#decisions-made) |
| Screens the mockup never drew | The code typed, the grey dot after pairing, a cancel's notification, Unpair's question, the user's other plate | [look/closing/](orchestration/printer/look/closing/index.html) |

### The documents and the orchestration

- **The phase 2 guide was not rewritten**: a paragraph at its top names the commit it describes
  and the changes, each marked where it stands
  ([printer-fixes-documents, decision 6](orchestration/printer/records/printer-fixes-documents.md#decisions-made)).
- **Four headings of printer delivery's guide were renamed** to lose "in phase 5", and every
  link followed ([printer-fixes-documents, decision 1](orchestration/printer/records/printer-fixes-documents.md#decisions-made)).
- **"How to pair a printer" lives in `docs/guides/`**, served by nothing; the wizard's link opens
  it on GitHub in a new tab ([printer-second-look-and-gaps, decision 11](orchestration/printer/records/printer-second-look-and-gaps.md#decisions-made);
  [Part 4](#where-how-to-pair-a-printer-lives)).
- **The orchestrator's own decisions.** The review cap was raised from three rounds to four,
  which the owner then told it to keep (this guide has it from the orchestrating session; no
  record holds it). Two second-look batches looked again at the batches whose last fixes merged
  without a further review ([printer-delivery-second-look](orchestration/printer/records/printer-delivery-second-look.md),
  [printer-second-look-and-gaps](orchestration/printer/records/printer-second-look-and-gaps.md)).
  Pull request 73 (printer-join-1) was merged by the orchestrating session on Sat 11-28 23:26 PT
  after its fourth review round found nothing blocking but did not merge it; the session first
  checked that the branch held `main` and ran the front server's and printer delivery's fast
  suites on it (its comment on the pull request says so). And the two contract fields were
  treated as requirements the contracts missed, not as open choices (above).

## 4. Choices that are the owner's

Each section says what the thing is, what the code on `main` does, the options with their costs
and what a user sees, the recommendation, and what is not known. Where a living document already
carries the choice in full, the section gives one paragraph and the link. Until the owner
decides, what is built stays as it is.

### Time left and expected finish while a plate is on its way

**What it is.** While a sliced file is fetched by the connector, uploaded to the printer and
started, the mockup's print card shows "0 of 134" layers, "47 min" left and an expected finish.
**On `main`:** the card shows the share sent while the file uploads, the stage in printer
delivery's words and when it was sent; time left, finish and layer come once the printer reports
them. On one machine the wait is seconds; on a real link with a 14 MB file it is not measured.
**Options.** (a) As built: nothing a figure cannot back; a user sees the times appear when the
print starts. (b) Show the slice's own estimate of the print's time on the sender's card,
marked as an estimate: the wizard alone; a user sees a time that leaves out the upload and the
wait, and changes when the printer's own arrives. (c) Have the front server put the slice's
print time on the printer's status, so the busy card and the details can show it too: a new
field of both contracts. **Recommendation:** (a), unless the session at the H2S shows the wait
long enough that users want a time; then (b). **Not known:** how long the fetch and the upload
of a real plate take.

### What a failed print's Details say

**What it is.** The mockup's failed card folds under Details "The printer's screen shows the
fault and its own help for it. Check the filament path from the spool to the nozzle, and the
nozzle for a clog." **On `main`:** the Details give the printer's own code ("The printer
reported error 0700 8011.") and that the printer's screen shows the fault with its own help; the
card's sentence above already names the fault where printer delivery's table knows it. **Options.**
(a) As built. (b) A table of checks for each known code in printer delivery: a user is told what
to check; the cost is writing and keeping the table, and the meanings of the codes are
provisional until the session at the H2S. **Recommendation:** (a) until the session has recorded
the real codes, then (b) for the codes the group meets. **Not known:** which codes the H2S
reports for which faults.

### The icon says Printing while the card says Starting

**What it is.** Printer delivery calls a print printing as soon as the connector says the start
command went, before the printer's first report shows it. **On `main`:** the print card waits for
the printer's own word and stands under Starting; the printer-status icon and the printer details
read Printing. On one machine that lasts until the printer's next status document, a few
seconds; when a printer takes the command and never shows the print, it lasted 5 min 42 s in the
walk's trial, the card saying "The printer has the file and has not shown the print yet".
**Options.** (a) As built: the two disagree in that moment, and the walk tells the reader to
believe the card. (b) The relay stays in "starting" until the printer's report shows the print:
the icon and the card agree; it changes the relay's rule, which the cancel and the start gate
also read. (c) The icon too waits for the printer's word: the wizard alone. **Recommendation:**
(c), the cheap side, if the session at the H2S shows a long wait; otherwise (a). **Not known:** how
long the H2S takes to show a print.

### The icon up to ten seconds behind the print card

**What it is.** The print card follows the sender's own print as each report comes; the icon and
the printer details show the page's last ask of the printer's status, every ten seconds. **On
`main`:** for up to ten seconds they disagree ("Heating" beside "Printing 25%"); the closing walk's
captions say so. **Options.** (a) As built. (b) Ask every five seconds: twice the status requests,
against each user's 120 a minute (four tabs then use 48). (c) On the sender's page, draw the icon
from the card's report while a print is followed: no more requests; other users' pages stay ten
seconds behind. **Recommendation:** (c). **Not known:** whether users notice.

### Where "How to pair a printer" lives

**What it is.** The page an administrator reads to pair a printer, linked from the printer
details. **On `main`:** a Markdown file in the repository, served by nothing; the link opens it on
GitHub in a new tab. **Options.** (a) As built: free, but the page is GitHub's, outside
PenguinSlicer's look, and its address names the repository. (b) The front server serves it as a
page of its own: a page to build and keep, inside PenguinSlicer. **Recommendation:** (a) until the
session at the H2S has confirmed its steps, then (b). **Not known:** the confirmed steps.

### A printer found by its typed address is "Bambu Lab printer"

**What it is.** The printer's name ("Shop H2S" in the mockup) reaches the relay only from the
printer's announcement on the network, which the connector hears while pairing. **On `main`:** a
printer whose address was typed is named "Bambu Lab printer" everywhere a user reads its name; an
address is typed when no announcement was heard, usual on a school's network, and always with the
simulated printer. **Options.** (a) As built. (b) The pair command asks for a name when it heard
none: one question more for the administrator; users read the group's own name. (c) A name typed
in the printer details: a field to build on both sides. **Recommendation:** (b). **Not known:**
whether the H2S announces itself on a school's network, and whether its status reports carry a
name.

### The tenth wrong code in a minute holds back the right one

**What it is.** A user may type ten wrong pairing codes a minute. **On `main`:** each typing is
counted before it is looked at, and given back when it was not wrong; after ten wrong ones, every
typing is refused for the rest of the minute, the right code too, with "Too many wrong codes.
Wait a minute, then try again." **Options.** (a) As built: a user who mistyped ten times waits up
to a minute. (b) Look at a code before counting it, so a right code always pairs: the typings sent
together could then pass the ten, which the count before the answer closed. **Recommendation:**
(a). **Not known:** none.

### No notification after an unpairing

**What it is.** After Unpair this printer, the icon says No printer and the pairing form returns.
**On `main`:** no notification. **Options.** (a) As built. (b) A notification, such as "Unpaired
Bambu Lab printer.": one sentence. **Recommendation:** (a): the icon says it where the user is
looking. **Not known:** none.

### The development identity on an open address: warn or refuse

**What it is.** A front server started with the development identity signs every browser in as
one made-up user. **On `main`:** started on an address other than loopback, it starts and warns
on its screen and in its log. **Options.** (a) As built: the owner's copy in the container runs on
0.0.0.0 at no cost; a person on a shared network who ignores the warning exposes the printer to
anyone on it. (b) Refuse unless a setting says in words that the risk is accepted, added to the
owner's start command: one setting more. **Recommendation:** (a) while only the owner runs it. The
whole choice is in [the front server's guide](../front/README.md#the-development-identity).

### The session at the H2S: where the front server runs, and what comes back

The walk recommends Setup A, the whole of PenguinSlicer on the connector's computer (a Mac with Apple
silicon or Linux), the front server listening only on that computer. Setup B, the connector on a
Windows computer reaching a Mac's front server through an SSH tunnel, is the only way in the walk
to try the connector on Windows with prints started by the connector; it was not tried. Setup C, the
front server listening on the printer's network, lets anyone on that network pair, send and
unpair while it runs, and is the owner's alone to choose. Everything brought back goes into the
public repository after a search for the access code and the serial number. The whole choice is
in [the walk, Choosing where the front server runs](guides/session-at-the-h2s.md#choosing-where-the-front-server-runs)
and [What to bring back](guides/session-at-the-h2s.md#what-to-bring-back-and-where-it-goes);
the record calls decisions 2, 3 and 9 the ones most likely to need the owner's word before the
day ([printer-h2s-session-walk](orchestration/printer/records/printer-h2s-session-walk.md#for-the-owner-to-look-at)).

### The command that lists connectors on the previous key

After a planned replacement of the relay's secret key, the previous key is kept for a week so
that connectors syncing within it are given new tokens. The front server's command
`python -m penguin_front previous-key-connectors` prints the connectors still to be given one, so the
previous key can go as soon as the list is empty. Printer delivery's guide left whether the
command is wanted, and in which phase, to the owner; the front server's batch built it. To remove
it costs one subcommand. The whole choice is in
[Replacing the relay's secret key](../delivery/README.md#replacing-the-relays-secret-key).

### The allowance for unproven telemetry

The relay keeps reports without a token, 10,000 a day for the whole relay, about 27.5 MB of log
at the most; past it, every unpaired connector's reports are dropped until midnight UTC, and a
stranger with ten or more addresses can bring that about. Raising the figure lets strangers add
more to the log; dropping the cap leaves it unbounded. The figures and their cost are in
[Connector telemetry, Limits](../delivery/README.md#connector-telemetry).

### Open items of the living guides

Each of these is open to the owner in its guide, with its options. All but two are built as
that guide recommends. Printed files left on the printer are built as "leave them", while the
guide recommends removing each file when its print ends. The fifth progress stream has no
recommendation: the front server's guide says what the fifth tab shows is not designed and
leaves the item to the wizard.

| Item | What is built | Where |
|---|---|---|
| Clearing the recorded time of silence | Cleared at the connector's next sync, retried at each sync after | [Printer delivery](../delivery/README.md#clearing-the-recorded-time-of-silence) |
| Unpairing while a delivery job has not ended | Refused, naming the printer | [Printer delivery](../delivery/README.md#unpairing-while-a-delivery-job-has-not-ended) |
| Pairing again: three cases | A second code refused; pair on a paired connector changes nothing unless asked to start afresh; a token not collected in fifteen minutes removes the pairing | [Printer delivery](../delivery/README.md#pairing-again-three-cases) |
| A connector paired into a second group | The first pairing ends, unless its print has not ended | [Printer delivery](../delivery/README.md#a-connector-paired-into-a-second-group) |
| Printed files left on the printer | None removed, and a failed upload does not yet say the storage may be full; not the recommendation (remove each file when its print ends), which waits for the session at the H2S | [Printer delivery](../delivery/README.md#printed-files-left-on-the-printer) |
| Connector versions | Each connector's version recorded and shown; a refusal of old connectors built, set to refuse none | [Printer delivery](../delivery/README.md#connector-versions) |
| Which printers are supported | The H2S only; pair warns on another model and pairs | [Printer delivery](../delivery/README.md#which-printers-are-supported) |
| The rate limits | 120 status requests, 10 sends, cancels, stop-followings and unpairings, 10 wrong codes a minute for a user; 120 syncs and 60 other requests for a connector | [Printer delivery](../delivery/README.md#the-rate-limits) |
| A send repeated while its delivery job is live | Answered with the delivery job already under way | [Printer delivery](../delivery/README.md#a-send-repeated-while-its-delivery-job-is-live) |
| How the connector's fetch is authorised | The unguessable address, counted for each network address | [Printer delivery](../delivery/README.md#how-the-connectors-fetch-of-the-sliced-file-is-authorised) |
| A delivery job's deadlines across a restart | The 3 and 15 minutes run on; the day starts again | [Printer delivery](../delivery/README.md#a-delivery-jobs-deadlines-across-a-restart) |
| After a print is no longer followed | It ends "stopped following" or "given up", and the wizard says how it ended is not known | [The wizard](../wizard/README.md#after-a-print-is-no-longer-followed) |
| Who writes the one-line description of a plate | The front server, at submission | [The wizard](../wizard/README.md#who-writes-the-one-line-description-of-a-plate), [the front server](../front/README.md#the-one-line-description-of-a-plate) |
| The limit on wrong pairing codes | Ten a minute for each user | [The wizard](../wizard/README.md#the-limit-on-wrong-pairing-codes) |
| The fifth progress stream | No recommendation; refused, and the page asks every two seconds instead and shows nothing | [The front server](../front/README.md#the-fifth-progress-stream) |

Seven items of printer delivery's guide wait for a measurement, at the H2S or hosted: the two
timed limits on a start, the printer's required mode, progress streams through Cloudflare and
Railway, every timing that concerns the printer, whether Cloudflare challenges a connector,
Windows, and capacity
([Waiting for a measurement](../delivery/README.md#waiting-for-a-measurement)).

## 5. How it was built and checked

Twenty-four batches built the printer work: pull requests 58 to 79, then 80 (batch
printer-closing-leftovers) and this guide's, from Sat 11-28 10:39 PT. Each batch was built by
one agent on its own branch, test first where its record does not say otherwise, and reviewed
by an agent that did not write it, in up to four review rounds; the builder fixed each round's
findings, and the fixes of a last round merged without a further reading.

The first batch, printer-0, wrote the two printer contracts and the design of connector telemetry
(merged Sat 11-28 11:49 PT). Then three lanes built at once against the contracts, each with
what stood in for the others: printer delivery (six batches, delivery-1 to delivery-6, merged
by Sat 11-28 20:17 PT), the front server's half against the stand-in relay (front-p1 to
front-p3, by Sat 11-28 14:18 PT) and the wizard's half against its fake front servers
(wizard-p1 to wizard-p3, by Sat 11-28 15:56 PT). The batches whose last fixes had merged
unreviewed were looked at again by two second-look batches (merged Sat 11-28 17:24 and
Sat 11-28 21:54 PT). The halves were joined in two steps, each with a review of its seam: the
real relay inside the front server, with the connector and the simulated printer
(printer-join-1, merged Sat 11-28 23:26 PT); then the wizard in Chromium over them
(printer-join-2, merged Sun 11-29 02:16 PT). Four final reviewers, each reading from its own
angle (running it, the documents, the code, and completeness against the plan), read the whole
of `main` at bfac62a, the merge of printer-join-2, and found 17 blocking findings. Five batches
fixed them at once: the documents, printer delivery, the front server with the joined suite and
the contracts, the wizard, and the walk for the session at the H2S (merged Sun 11-29 04:15 to
15:18 PT). The machine was asleep from about Sun 11-29 05:23 to 12:39 PT, and the work resumed
by itself. Batch printer-closing-leftovers then took what the five left to one another, brought
coverage back above 0df33aa, walked the path as a user and ran every suite (merged Sun 11-29
20:26 PT).

```mermaid
flowchart TB
  A["printer-0: the contracts<br/>and telemetry's design"] --> B["Three lanes at once:<br/>delivery, front, wizard"]
  B --> C["Second looks at<br/>unreviewed last fixes"]
  C --> D["Joining, step 1:<br/>the real relay in the front server"]
  D --> E["Joining, step 2:<br/>the wizard in Chromium"]
  E --> F["Final review: four reviewers"]
  F --> G["Final fixes: five batches"]
  G --> H["Closing leftovers:<br/>walk and every suite"]
  H --> I["This guide"]
```

The diagram simplifies two points: the second look at the front server's and the wizard's
lanes merged before printer delivery's lane had finished, and printer delivery's second look
merged after its lane's last batch.

### The final review's seventeen blocking findings

| # | The finding | What became of it |
|---|---|---|
| 1 | Three documents (the plan's words, the pairing page's opening, the root README) described the state before the printer work | Fixed ([printer-fixes-documents](orchestration/printer/records/printer-fixes-documents.md#the-findings-each-with-what-was-done)) |
| 2 | Printer delivery's guide said the front server did not run the relay and the wizard's printer half was unbuilt | Fixed, in seven places |
| 3 | Printer delivery's details said the same, and its "To be built" held only built items | Fixed: a new "To be built" holds only what is not built |
| 4 | Printer delivery's guide left three built behaviours undecided, one stated falsely | Fixed: each says what is built |
| 5 | The pair command, as the pairing page gave it, pointed the connector at PenguinCAM's address | Fixed: the connector has no default address ([printer-fixes-delivery](orchestration/printer/records/printer-fixes-delivery.md#each-finding-of-the-file)), and the page gives the address |
| 6 | A front server with the development identity let anyone who reached it pair and send to a printer, and the documents gave 0.0.0.0 with no rule | Fixed: the rule, and a warning at start ([printer-fixes-front-together](orchestration/printer/records/printer-fixes-front-together.md#the-findings-one-by-one)); printer delivery's accepted risks name it ([printer-closing-leftovers](orchestration/printer/records/printer-closing-leftovers.md#the-items-one-by-one)) |
| 7 | The wizard's guide opened by saying none of the printer work had met the real front server | Fixed |
| 8 | The pairing page said the whole chain had never been tried together | Fixed |
| 9 | The plan's phase 5 said the wizard's needs were not provided and a design spec would settle the pairing messages | Fixed |
| 10 | The root README, the plan's short answer and the architecture's lead were not updated | Fixed, completed after that batch's second review |
| 11 | The contracts' gaps called a closed mismatch open and telemetry unbuilt | Fixed |
| 12 | Two groups could name the same connector, and each then reached the other's printer and sliced files | Fixed at its cause ([above](#one-group-per-connector-the-security-fault-the-final-review-found)) |
| 13 | Living documents still said built work was not built, and contradicted each other | Fixed, completed after that batch's second review |
| 14 | After a restart of the front server the print card lost its figures, where the architecture and the guide say it keeps them | Fixed in the wizard ([printer-fixes-wizard](orchestration/printer/records/printer-fixes-wizard.md#the-findings-each-with-what-became-of-it)); a joined assertion added by printer-closing-leftovers |
| 15 | The joined telemetry test asserted three connector events and no error crossed the real processes | Fixed: every event of the owner's first set and of the five added that the processes can produce is asserted in the log folder, with failures made on purpose |
| 16 | The written walk for the session at the H2S did not exist | Built: [the walk](guides/session-at-the-h2s.md), tried against the simulated printer ([printer-h2s-session-walk](orchestration/printer/records/printer-h2s-session-walk.md)) |
| 17 | The connector's default address was PenguinCAM's production server, and the pairing page told a user to run pair with no address | Fixed with 5 |

### The suites on the final code

Run by batch printer-closing-leftovers on Sun 11-29 between 16:23 and 19:31 PT, on `main` at
541c93e with that batch's changes, one run at a time with no other agent working, each fast
suite three times in random order
([printer-closing-leftovers, Every suite](orchestration/printer/records/printer-closing-leftovers.md#every-suite-on-the-final-main)).
No test failed in the runs below, and none was retried.

| Suite | Tests | Time |
|---|---|---|
| `make -C front test` | 1,867 | 13.7 to 17.3 s |
| `make -C delivery test` | 1,934, with 348 subtests; 1,933 on the final `main` (see below) | 16.4 to 16.9 s |
| `make -C wizard test` | 1,271 page tests and 320 tool tests | 5.3 to 5.7 s and 15.8 to 16.1 s |
| `make -C slice test` | 1,758 | 17.6 to 19.8 s |
| `make -C wizard test-browser`, after the review | 304 | 114.0 to 114.7 s alone; 187.9 to 194.4 s beside four busy processes |
| `make -C delivery test-sim` (the simulated printer) | 41 | 15.9 s |
| `make -C delivery test-repeat` | 10 runs of 1,934 | 15.8 to 17.1 s each |
| `make -C together test` | 71 | 1,054.7 and 1,069.3 s |
| `make -C delivery test-upstream` (the printer library) | 64 | 17.8 s |
| `make -C slice test-upstream` (the real Orca) | 122 | 181.7 s |
| `make -C together test-orca` (the real Orca) | 3 | 37.7 s |

After these runs the closing batch removed one test of printer delivery's, which tested the
tests' own helper ([printer-closing-leftovers, item 14](orchestration/printer/records/printer-closing-leftovers.md#the-items-one-by-one)):
on the final `main` (244b576) `make -C delivery test` runs 1,933 tests with 348 subtests
([this guide's record](orchestration/printer/records/printer-owner-review-guide.md#the-third-reviews-findings)),
and the rows of 1,934 above count the removed test. The joined suite's 71 do not count the ten
tests of its `TESTS` guard this guide's batch adds ([section 1.8](#18-the-joined-suite-and-how-to-run-it)).
Coverage under the fast suites, after the removal: the front server 100%; the relay's package
99.33% and the connector's 98.28% (98.31% before it). Three earlier runs of the browser suite alone failed one test each, on a first
form of a change to the suite's opening that the review then had removed; the rows above are
the suite with its opening as on `main`. Every other make target `CLAUDE.md` names was run once,
and all ended well but the three picture targets of [Part 2](#the-wizard) and three that refuse
to run without a setting (two take a version to move a pin to, one starts a real print).
