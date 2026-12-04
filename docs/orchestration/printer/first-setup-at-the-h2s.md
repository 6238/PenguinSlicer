# The first setup at the H2S: what it found, and what is to be built from it

Begun Thu 2026-12-03, Pacific time. The owner set the daemon up on a Mac beside the real
H2S for the first time, with the front server running elsewhere and reached at a loopback
address. This file is the list of what that setup found. Each item is to be built in
printer delivery after the first print sent from PenguinSlicer has finished, so that the
daemon does not change during the setup. The file is added to as the setup goes on; no
access code and no serial number is written here.

## The owner's decisions

| Decision | Said | Where the guide holds it |
|---|---|---|
| The daemon removes its own file from the printer when the print ends | Thu 2026-12-03 | [Printed files left on the printer](../../../delivery/README.md#printed-files-left-on-the-printer), which recommends the same and is built as "leave them" |
| Pairing is nearly instantaneous, not up to forty seconds | Thu 2026-12-03 | [How a group and a daemon are paired](../../../delivery/README.md#how-a-group-and-a-daemon-are-paired) |
| The daemon's commands are short and keep their files in the folder they are run from | Thu 2026-12-03 | [What the administrator does, once](../../../delivery/README.md#what-the-administrator-does-once) |
| A user reads "the printer connector", never "daemon", and no sentence says the computer is beside the printer | Thu 2026-12-03 | [The words a user reads](#the-words-a-user-reads-to-be-changed) |
| A print that has started can be stopped from PenguinSlicer | Thu 2026-12-03 | Item 11 below; it changes [Cancelling](../../../delivery/README.md#cancelling), and is a feature of its own, with a design spec |
| The print card says the printer's own fault, as specifically as the printer's screen, without a table written for each printer | Thu 2026-12-03 | Item 13 below |
| Before a send, the plate's filament and nozzle are checked against the printer's | Thu 2026-12-03 | Item 9 below; a feature of its own, with a design spec |
| A time left and a finish are shown only once the printer has given them | Thu 2026-12-03 | Item 8 below |
| A plate's nozzle flow is the printer profile's own value (high flow for the stock H2S profiles), and a nozzle of another flow blocks a send; profiles made for a printer come before any printer with another nozzle | Thu 2026-12-03 | [The design, The nozzle](../../specs/2026-12-03-printer-after-first-prints-design.md#the-nozzle) |
| An unpaired daemon offers its pairing code every six seconds; nothing is held, and it can be made faster later | Thu 2026-12-03 | [The design, Pairing](../../specs/2026-12-03-printer-after-first-prints-design.md#pairing) |
| A way for users to bring the printer connector up to date waits until there are more users | Thu 2026-12-03 | The design, "Not in this design" |
| The daemon is renamed the connector in code, contracts and living documents, in a pull request of its own, first | Fri 2026-12-04 | [The design, The name](../../specs/2026-12-03-printer-after-first-prints-design.md#the-name-connector-everywhere) |
| The server sends the connector data, never behaviour; the connector's code is fetched from the front server at each start, the one moment behaviour arrives | Fri 2026-12-04 | [The design, The principle](../../specs/2026-12-03-printer-after-first-prints-design.md#the-principle-the-connector-does-as-little-as-possible) |
| The connector takes any address, plain or secure, with no option and no warning | Fri 2026-12-04 | [The design, One file, short commands](../../specs/2026-12-03-printer-after-first-prints-design.md#one-file-short-commands) |
| No record command: every message the printer sends goes to the server in telemetry, whose limits are raised, with one high ceiling a day; log files are rotated | Fri 2026-12-04 | [The design, The printer's messages, kept](../../specs/2026-12-03-printer-after-first-prints-design.md#the-printers-messages-kept) |
| The connection check is not written for one system: Windows is next | Fri 2026-12-04 | [The design, The connection check](../../specs/2026-12-03-printer-after-first-prints-design.md#the-connection-check) |
| Everything is built around the owner's one printer for now | Fri 2026-12-04 | The design, "Not in this design" |
| No sentence of the daemon names a school's network | Thu 2026-12-03 | The same section |
| The daemon finds out why a printer does not answer and says so | Thu 2026-12-03 | The same section, and [Daemon telemetry](../../../delivery/README.md#daemon-telemetry) |

## To be built

### 1. The connection check

**The connection check** is a fixed series of steps by which the daemon finds the first
thing that stops it from talking to the printer, and names it. The pair command runs it
when the printer does not answer, and the status command runs it always. As built, the
pair command gives one answer to every failure ("The printer did not answer. Check that it
is in LAN-only mode with Developer Mode ON, and that the access code matches"), which was
wrong in each of the two failures the setup met.

The steps, in order, each with what the daemon says when it is the first to fail:

| Step | What it tries | What a failure means |
|---|---|---|
| Reach the address | Open the printer's status port and its file port | This computer cannot reach the printer: it is on another network, or the address is wrong |
| The operating system's permission | Tell "no route" to an address on this computer's own network, on macOS, from every other failure to reach it | macOS is keeping this program from the local network: either the terminal app is not allowed under Privacy & Security, Local Network, or this window belongs to a session (tmux, screen) older than the app that started it, and the program must be run from a new window outside that session |
| The secure connection | Complete the handshake on the status port, noting its version | The secure connection failed, with the reason |
| The login | Log in with the access code | The printer refused the access code |
| The first status document | Subscribe under the serial number and ask for a whole report | The printer accepted the login and sent nothing under this serial number: the serial number is wrong, or the printer is not in LAN-only mode with Developer Mode on |
| The file port | The secure connection and the login on the file port | A send would fail at the upload |

Each step's result is also a telemetry report, sent by an unpaired daemon too, so that a
failed setup on a computer nobody can see is read from the server.

**What the setup met.**

- **Another network.** The Mac was on a different network from the printer. The pair
  command blamed the printer's mode and the access code.
- **macOS's Local Network permission, lost by a long-lived terminal session.** On the
  printer's network, `ping` and the system's own `nc` reached both of the printer's ports,
  while the daemon, and a short Python program written to try the same steps, were refused
  at once with "No route to host" (error 65). macOS exempts its own tools and charges every
  other program's use of the local network to the app that launched its chain of processes.
  The shell was inside a tmux server started weeks earlier by an app that no longer ran;
  macOS could find no permission for a process that was gone and refused every address on
  the local network, while loopback and the internet still answered. The terminal app's
  own switch under Privacy & Security, Local Network was on and working. The system log
  showed the refusal beside "Failed to get the signing identifier" for the missing
  process. Found Thu 2026-12-03 20:13 PT by a coding agent on the Mac. The cure: run the
  daemon from a terminal window that is not inside the old session. Confirmed there: the
  secure connection, the login, thirteen status documents, the serial number matching the
  printer's certificate, a pairing code from the pair command and its offer by the run
  command. It will happen again to any session (tmux, screen) that outlives the app that
  started it. Ruled out: the Python in use, the terminal app's switch not being honoured,
  a VPN, the firewall, a content filter, routing, the address and the serial number.
- **"No printers heard"** on the first try may have the same cause, since hearing the
  printer announce itself needs the same permission; whether the daemon hears the H2S from
  a window with the permission is still to be seen.
- **Windows** is expected to have a like case in its firewall's prompt. Not tried.

**To test it,** the simulated printer gets a scenario for each step, and the daemon's
tests reach each sentence on purpose. The short Python program of the setup, which makes
the handshake, the login and the request for a whole report and prints the printer's
answer to each, is the model for the steps after the first two.

### 2. Remove a printed file when its print ends

As the guide recommends: the daemon removes its own file when the print ends, and before
each upload removes any of its own files left by a print whose end it did not see. A
failed upload says that the printer's storage may be full. Not known until the first
print: whether the H2S lets a file be removed just after it prints.

### 3. Pairing in seconds

As built, pairing takes up to about forty seconds: an unpaired daemon offers its pairing
code every thirty seconds and collects its token only at the offer after the code is
typed, and the page asks the printer's status every ten seconds. The held wait serves a
paired daemon's sync only. To be built: the relay holds an unpaired daemon's offer until
its code is typed, with a limit on held offers for each address, since an offer carries no
token; and the page asks the printer's status at once when a code is accepted. Until then
the daemon's run command takes an option that offers every six seconds, the fastest the
relay's limit of ten offers a minute for an address allows.

### 4. Short commands

A file `daemon.py` in the repository that a person downloads into any folder and runs as
`./daemon.py pair --backend ADDRESS` and `./daemon.py run`. It fetches the daemon itself
and keeps the daemon's files in a folder beside it. A file of eleven lines that does this
with `uv` was used in the setup and worked on Linux and on the Mac. Whether an address
that begins `http://` on the computer itself still needs the option for trying
PenguinSlicer out is to be settled with it.

### 5. The daemon's words

"School networks usually block the broadcast the printer uses to announce itself" becomes
a sentence that names no kind of network, such as "Many networks do not pass on the
announcement a printer makes, so typing the address is common." The setup was at a home.

## Other things the setup found

- **The printer's address changed** between two looks at its screen, when the network
  changed. The daemon keeps the address typed at pairing; what it does when the printer's
  address changes later is to be checked.
- **Where the values are on the H2S's screen.** The address, the access code, the switch
  for LAN-only mode and the switch for Developer Mode are on one page, "LAN Only", in the
  settings. The serial number and the printer's name are on the page "Device and Serial
  Number". The page of the LAN-only mode says that the mode ends the connection with
  Bambu's cloud and its telephone app. These answer three lines of
  [How to pair a printer](../../guides/how-to-pair-a-printer.md#what-has-not-been-tried-at-a-real-printer),
  which is to be updated with them.

## The first pairing with the real H2S

On Thu 2026-12-03 at 20:17 PT the daemon on the Mac (macOS 15.7.4, arm64), run from a
terminal window outside the old session, was paired with the front server.

- **Telemetry arrived before the pairing.** The front server's log holds the unpaired
  daemon's reports that it had offered its pairing code and that it had connected to the
  printer, marked as unproven, as designed.
- **The pairing took about six seconds** from the code being typed to the token being
  collected, with the run command offering every six seconds, and seven seconds more
  until the page read **Free**.
- **The printer's state reached the page.** The H2S reported the end of its last print
  ("finished"), which the printer-status icon shows as **Free**, and the daemon's sync was
  held 54 seconds, as the held wait is meant to be.
- **The name was "Bambu Lab printer",** since the address was typed; the printer's own
  name is "PopcornPenguins".

## The first print sent from PenguinSlicer to the real H2S

On Thu 2026-12-03 at 20:21:17 PT the owner pressed Send on a small plate, a sliced file
of 185,527 bytes, and the H2S began to print it. From the front server's log and the
daemon's telemetry:

| Step | Figure |
|---|---|
| The daemon's fetch of the sliced file | 10 ms, first attempt |
| The upload to the printer | 866 ms, first attempt, over TLS 1.2 |
| The start gate's answer | 5 ms, "start" |
| The start command sent | 2 ms after the gate's answer |
| The printer showing the print | within about 1.5 s of the start command |
| From Send to the printer printing | about 3 s |

- **The first status document after the start command still showed the previous print's
  end** ("finished", not showing the new print), at 0 ms: it was the document the daemon
  already held. The next showed the new print. This is the case the timed rule after a
  start command was written for, seen once, from the printer's finished state.
- **The H2S took a start command in LAN-only mode with Developer Mode on,** from its
  finished state, with nothing cleared at its screen.
- **The upload's secure connection is TLS 1.2,** which the printer library accepted.

**The print ended well** at 20:42:45 PT, after 1,286 seconds (21 min 26 s) of printing
against the slice's own estimate of 20 minutes. The relay ended the delivery job as done
on the daemon's report of the printer's "finished", the log's closing line carries the
figures (2 seconds to the printer, 1,286 printing, 185,527 bytes), and no warning or
error was written during the print. The page showed "Your print finished at 8:42 pm." and
offered Send again with its warning to check that the plate is clear; the printer-status
icon went to **Free**. The daemon synced every ten seconds throughout.

**A second tab during the print** had its Send switched off, as designed.

**A second send of the same plate,** at 20:47:01 PT, with the first print's parts left on
the plate on purpose to see what the H2S does: uploaded in 618 ms and shown by the printer
within about 2 s, again after a first status document that still showed the previous end.
The page offered Send as soon as the first print finished, with its warning to check that
the plate is clear.

Not yet seen: a cancel, a pause, a file larger than 0.2 MB, a start from any
state but finished, the daemon or the front server restarted during a print, and what
removing the file does.

### 8. Nothing of the previous print shown at the start of the next

Seen by the owner twice, and pictured the second time (the second send of the same
plate, Thu 2026-12-03 20:47 PT). For some seconds after the start command the print card
read: Printing, 0%, "59 of 59" layers, "0 min" time left, an expected finish equal to the
present time, the Heating stage ticked as passed, and under the stages the line
"Printing: Busy (stage -1)".

What happened: the H2S's status documents just after a start command say that a print is
running while their layer, layer count and minutes left are still those of the print that
ended before, and their stage is -1, which the daemon's table does not list. The card
showed each as given. Three faults:

- **The previous print's figures are shown as the new print's.** The layer, the layer
  count, the time left and the expected finish are shown only once the printer has given
  them for this print; until then the card says each is not known yet. How to tell them
  apart is to be read from a recording of a print's first status documents; the percent
  (0) was already right. The standing requirement on progress says how far through is
  "never invented".
- **"Busy (stage -1)" reaches the user.** A stage the daemon's table does not list is
  shown under a made-up name with its number. A user reads the stage in plain words or
  nothing; the number goes to the log and to telemetry.
- **Heating was ticked as passed** before the printer had heated for this print.

### 10. A print waiting for a person says what the printer is waiting for

Seen on the second send (Thu 2026-12-03 20:48:24 PT, 83 seconds after the start command):
the H2S found that its build plate was not in place, paused, and showed the fault on its
own screen. The printer's report became "paused", the relay moved the delivery job to its
stage of waiting for a person, and the print card read "Waiting for a person: the printer
reported a problem", with "Deal with what the printer's screen shows, then resume the
print on the printer's screen." This is the first time the path of a print waiting for a
person ran against the real printer, and it held. What fell short:

- **The card does not say what the problem is.** The printer knows (the plate is not in
  place) and says so on its screen; the card names no fault and no code. Where the
  daemon's table knows the printer's code, the card says the fault in plain words; where
  it does not, it gives the printer's code.
- **The log does not hold the printer's code for the pause.** The line that records the
  stage has none, so the fault cannot be read from the server, against the standing
  requirement "Supportable from the server". The code and the printer's own fields that
  explain a pause are written to the log and sent in telemetry.
- **"The printer is waiting for someone: Homing".** The line under the stages joins the
  wait to the printer's last stage, which reads as if homing were what the person must
  do.
- **Heating was ticked as passed,** though the printer stopped while homing, before it
  heated. The same fault as in item 8.
- **The time left (19 min) and the expected finish (9:07 pm) went on being shown** while
  the print waited; a print that waits for a person has no expected finish until it is
  resumed.

- **The card's sentence, in the owner's words** (Thu 2026-12-03): "fix", not "deal with",
  and it says how to stop instead of going on. In place of "Deal with what the printer's
  screen shows, then resume the print on the printer's screen.", the card says: "Fix the
  error showing on the printer's screen, then resume the print from the printer's screen.
  To stop the print instead, cancel it on the printer's screen." A print is stopped only
  at the printer once it has started, so the sentence sends the user there.

The code the H2S gives for a build plate not in place, and whether it sets it in the
field the daemon reads, is to be read from a recording; the simulated printer gets a
scenario of it.

### 11. Stopping a print from PenguinSlicer

Asked for by the owner on Thu 2026-12-03: a print that has started can be stopped from
PenguinSlicer, not only at the printer's screen. As built it cannot:
[Cancelling](../../../delivery/README.md#cancelling) lets a delivery job be cancelled
until the printer is told to start it and at no point after, and says that stopping or
pausing a running print "is done at the printer's screen, where the person stopping it can
see the printer". This item changes that decision.

What is known: the printer library the daemon uses, at its pinned version, has commands
to stop, to pause and to resume a print, each one message to the printer; none has been
sent to the H2S from here. Orca's own page for a printer is believed to offer Pause and
Stop for a Bambu Lab printer on the local network; that is from memory and was not checked
in Orca's source.

It touches the daemon, the relay, both printer contracts, the front server and the wizard,
so it starts with a design spec. What the spec must settle: whether only Stop is offered
or Pause and Resume too; who may stop a print (its sender, or any user of the group, who
may all send and unpair already); whether a print nobody sent from PenguinSlicer can be
stopped; what the user is asked before a stop, since it cannot be undone; how a stop that
the printer does not act on is shown; and how the stop is kept from starting or stopping
anything twice across a restart, as the start command is.

### 12. A print stopped by a person is not a failure, and the ended card is plain

Seen on the second send: the owner stopped the paused print at the printer's screen at
20:50 PT. The relay ended the delivery job as failed ("the print failed"), 229 seconds
after it began, and the card read "Print stopped", then in red "The print failed partway
through. Look at the printer and clear its screen, then send the print again.", with
Details, the layer reached, the time, every stage but the last ticked, the yellow warning
to check the plate, and the plate's summary. Just before, the printer's report went from
paused to printing to paused within nine seconds.

- **A stop at the printer's screen is taken for a failure.** The daemon's table expects
  one code for a stop on the screen, assumed and never seen; the H2S gave something
  else, which the log does not hold (item 10). A print a person stopped ends as stopped,
  in words that blame nothing: the title and the sentence must agree.
- **The owner could not see how to start over.** The card, the red box, the yellow
  warning and the summary all ask for attention, and nothing says what to do next. After
  a print has ended, well or badly, the step shows one line of how it ended, with the
  rest folded under Details, and one plain way on: send the plate again.
- **Heating was ticked as passed** on a print that stopped while homing (item 8).

### 13. The printer's own words for its fault, from Orca's table

Asked for by the owner on Thu 2026-12-03, with a picture of the H2S's screen at the pause
of item 10. The screen read: "Warning. No print plate detected. Please make sure it is
placed correctly. [0500-8061 045803]", with two buttons, "Ignore this and Resume" and
"Problem Solved and Resume". The print card is to say the same fault as specifically.

**Orca has the table, and it has this code.** Checked on Thu 2026-12-03 in Orca's public
repository, on its main branch: the folder `resources/hms` holds, for each Bambu Lab
model, a file of fault messages in each language and a file of the actions offered with
each fault. The files are named by the first three characters of the printer's serial
number, and this H2S's are "093". The English file for 093 holds 4,592 messages for the
printer's health reports and 630 for the errors of a print, and among the second:

> 05008061: No print plate detected. Please make sure it is placed correctly.

word for word what the screen showed, under the first eight digits of the screen's code.
The actions file gives the same code a picture and two actions, which fit the screen's
two buttons. Orca's own code fetches these files from Bambu's service and keeps the copy
in its repository as the fallback.

**What follows.**

- **No table of faults is written by hand,** for the H2S or for any other Bambu Lab model:
  the daemon's own table of assumed codes (a stop on the screen, filament run out, an open
  door), each a guess, gives way to the lookup. A new Bambu Lab model costs taking its
  file.
- **The table is taken from Orca's source when an Orca version is integrated,** as the
  table of settings is ([Upstream code](../../plans/penguin-slicer-plan.md#standing-requirements)),
  or fetched from Bambu's service as Orca fetches it. Which, and under what licence the
  messages may be shown and kept in an MIT repository (they are Bambu's words, kept in a
  repository under the AGPL), is the owner's to decide before it is built.
- **The printer's code must reach the server** (item 10): the daemon reads the code from
  the status document and sends it, the relay looks the message up for the printer's
  model, and the log holds both.
- **The standing requirement on errors holds:** the printer's sentence is quoted and
  marked as the printer's, as Orca's own sentence is in a failed slice.

**Other brands.** The files in that folder are Bambu Lab's models only (seven sets of
three characters were seen). For printers of other makers Orca is believed to hand the
file to the printer's own web interface and to decode nothing; that is from memory and was
not checked. So the table saves the work for Bambu Lab's printers, and says nothing yet
about the others.

**The same question for items 9 and 11.** Orca reads a Bambu Lab printer's filaments and
nozzle and stops its prints. An implementer may read how, and never copies the code
([Upstream code](../../plans/penguin-slicer-plan.md#standing-requirements)); each design
spec begins by reading what Orca does, so that nothing Orca already knows is worked out
again.

### 9. Checking the plate's settings against what is on the printer

Asked for by the owner on Thu 2026-12-03, after Orca's own button that brings the
printer's filaments and nozzle into the slicer: before a plate is sent, PenguinSlicer
checks that the filament and the nozzle the plate was sliced for are the ones on the
printer, and says so when they are not. As built nothing checks: the sliced file is
opaque to printer delivery, and a plate sliced for a 0.6 mm nozzle is sent to a printer
with any nozzle.

This is a feature of its own, across the daemon, the relay, both printer contracts, the
front server and the wizard, and it starts with a design spec. What the spec must settle:
what the H2S reports of its nozzle and of each loaded filament (to be read from a
recording; believed, from Bambu's other printers, to be the nozzle's diameter and kind and
each spool's material and colour, and not checked for the H2S); whether a mismatch stops
a send or warns; whether the printer's filaments are offered in the Settings step as
Orca offers them, or only checked at Send; and how a filament the printer cannot
identify is treated.

### 14. The printer connector's screen

Seen by the owner on Thu 2026-12-03, with a picture of the daemon's screen after the two
prints and after the front server was stopped: a line for every step of each delivery job
with its id and the file's name, "nothing sent to print: waiting for a print from
PenguinSlicer (the printer reports running)" while the print it had sent was going, and
then a line for each failed try to reach the server, each holding the route, for as long
as the server was down. No line had a date or a time. The owner: a line needs its date and
time to be read at all; most of this is of no use to the person running it and belongs in
a log file; and it is exactly what the server should be told, so that what happens on that
computer is known. Designed in
[the design](../../specs/2026-12-03-printer-after-first-prints-design.md#what-the-printer-connector-shows-while-it-runs).

## The words a user reads: to be changed

The owner, Thu 2026-12-03: the sentences are too specific about where the program runs,
and "daemon" means nothing to a person who is not a programmer. "Daemon" stays the term in
the code and in the documents for builders.

### 6. "The computer beside the printer"

The program may run on any computer that can reach the printer over the network, beside
it or not. Five sentences of the wizard say "the computer beside" the printer (the printer
that does not answer, twice; the pairing not finished; the program out of date; Send
waiting), the answer to a wrong pairing code says "No computer beside a printer is showing
that code", and [How to pair a printer](../../guides/how-to-pair-a-printer.md) uses the
phrase throughout. Each is to say instead "the computer that runs the printer connector".

### 7. "Daemon" where a user reads it

One sentence of the pair command says "Start the daemon", the commands a person types
hold `penguin_delivery_daemon`, and the short command of item 4 is `daemon.py`. Every
other sentence a user reads already says "the PenguinSlicer program" (the wizard and the
pairing page) or "PenguinSlicer's printer program" (the program's own screen): two names
for one thing, which is a fault by itself.

### The name a user reads: "the printer connector"

Decided by the owner on Thu 2026-12-03: the program that passes plates from PenguinSlicer
to the printer is **the printer connector** in every sentence a user reads: in the wizard,
on the pairing page, on the program's own screen and in its help. The computer it runs on
is "the computer that runs the printer connector". The command a person types is
`connector.py`, in place of the `daemon.py` of item 4. "The PenguinSlicer program" and
"PenguinSlicer's printer program" both give way to it. "Daemon" stays the term in the code
and in the documents for builders, and "relay" stays the name of the half of printer
delivery that runs on the server.
