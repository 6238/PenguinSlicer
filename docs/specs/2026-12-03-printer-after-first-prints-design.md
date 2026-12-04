# Printer delivery after the first prints at the H2S: design

Written Thu 2026-12-03, Pacific time, from the owner's first setup of the daemon beside the
real H2S and the two prints sent that evening, and from the design discussion that
followed. It gives no time estimates.

**Read after:** [the plan](../plans/penguin-slicer-plan.md) and
[printer delivery's guide](../../delivery/README.md), whose terms it uses. What happened at
the printer, with its figures, is in
[the record of the first setup](../orchestration/printer/first-setup-at-the-h2s.md); this
document does not repeat it. Every section describes the design as it is to be. What that
changes in the code and the documents as built is in one section near the end,
[What this changes](#what-this-changes).

## What it is for

After this work a person with only the page
[How to pair a printer](../guides/how-to-pair-a-printer.md) sets the printer connector up
and prints without help, and when something goes wrong PenguinSlicer says what, as
specifically as the printer's own screen does.

It is done when the owner repeats the evening's walk (set up, pair, send, a print that
waits for a person, a stop, a second send) and each thing the record lists as a fault is
gone, and when a plate has been printed from a chosen spool of the AMS.

## Terms

Three terms are added to the plan's.

| Term | Meaning |
|---|---|
| **printer connector** | The name a user reads for the daemon, in every sentence of the wizard, the pairing page and the daemon's own screen. "Daemon" stays the term in code and in documents for builders, this one included. |
| **spool** | One source of filament on the printer: the external spool, or one slot of the AMS (the printer's unit that holds several spools and feeds one of them). |
| **fault** | Something the printer reports as wrong, by a code: an error of the print, or one of the printer's health reports. |

## The principle: the daemon does as little as possible

Code on a stranger's computer is harder to change than code on the server. So the daemon
does only what must happen where the printer is: it talks to the printer, it keeps the
rules that hold while the server cannot be reached (a print is never started twice), and
it checks its own connection. Everything else is the server's: what a status document
means, every sentence a user reads about a print, the fault messages, what a plate needs
of the printer. The daemon passes on what the printer reported, as reported, and the relay
reads it.

A change that could be made on either side is made in the relay. A reviewer of any change
to the daemon asks why it could not be the relay's.

```mermaid
flowchart TB
    pr["printer"] -->|"status documents"| dm["daemon"]
    dm -->|"the printer's report, as reported"| rl["relay"]
    rl -->|"meaning, sentences, fault messages"| fr["front server"]
    fr --> wz["wizard"]
    wz -->|"send with a spool, stop"| fr
    fr --> rl
    rl -->|"job, spool, stop"| dm
    dm -->|"upload, start, stop, remove"| pr
```

## Setting up

### One file, short commands

A person downloads one file, `connector.py`, into any folder and types
`./connector.py pair --backend ADDRESS`, then `./connector.py run`. The file is a launcher
of a few lines: it fetches the daemon and runs it, and the daemon keeps its settings in a
folder beside the file. It needs `uv` and nothing else installed by hand. Each start runs
the daemon as the repository then has it, so bringing the daemon up to date is stopping it
and starting it again. An address on the computer itself (`http://127.0.0.1` or
`http://localhost`) needs no further option; any other address that begins `http://` is
still refused without the option for trying PenguinSlicer out.

Every sentence that tells a person what to type gives these commands.

### The connection check

**The connection check** is the series of steps by which the daemon finds the first thing
that keeps it from the printer, and says that one thing. The pair command runs it when the
printer does not answer; the status command runs it always. No step's failure is reported
under another's words.

| Step | A failure says |
|---|---|
| Reach the printer's two ports | This computer cannot reach the printer: it is on another network, or the address is wrong |
| The operating system's permission | On macOS, when addresses on the computer's own network are refused while others answer: macOS is keeping this program from the local network. Either the terminal app is not allowed under Privacy & Security, Local Network, or this window belongs to a session (tmux, screen) older than the app that started it; run the printer connector from a new window |
| The secure connection | The secure connection failed, with the reason |
| The login | The printer refused the access code |
| The first status document | The printer accepted the access code and sent nothing under this serial number: check the serial number, then that the printer is in LAN-only mode with Developer Mode on |
| The file port | The printer's file port refused the same login: a send would fail at the upload |

Each step's outcome is a telemetry report, from an unpaired daemon too, so that a setup
that failed on a computer nobody can see is read from the server's log. No sentence of the
daemon names a kind of network.

### Pairing in seconds

From the moment a right pairing code is accepted, the daemon has its token and the page
shows the printer's state within two seconds. The relay holds an unpaired daemon's offer of
its code open until the code is typed, as it holds a paired daemon's sync. An offer carries
no token, so held offers are bounded: at most two for one network address and twenty for
the whole relay (both proposed figures); an offer past either is answered at once, and
that daemon offers again on its timer. A stranger can therefore hold at most twenty of the
front server's hundred threads.

## Sending

### What the printer has, and what the plate needs

The daemon passes on what the printer reports of its nozzle (its diameter, its material,
and whether it is a standard or a high-flow nozzle) and of each spool (whether one is
there, its material, its colour, its name, whether the printer identified it, and which
one is loaded in the nozzle). The page's picture of the printer holds them.

With each send, the front server tells the relay what the plate needs: the material of its
filament, and the nozzle's diameter and flow that it was sliced for, taken from the
profiles the plate was sliced with. Printer delivery still never opens a sliced file.

### Choosing the spool

The Send step shows the printer's spools under "Print from", one line each with its
material and colour, and "empty" for a slot that holds none. One is preselected: the spool
already loaded in the nozzle if its material is the plate's, since it needs no change of
filament; failing that, the first slot of the AMS whose material is the plate's; failing
that, the external spool if its material is the plate's; failing that, none, and Send waits
for a choice.

A chosen spool whose material differs from the plate's, or that the printer has not
identified, shows a warning that names both materials, and the plate can still be sent:
many spools carry nothing a printer can read. An empty slot cannot be chosen. The print
starts from the chosen spool.

When the printer has reported no spools, the Send step is as it is without them: the line
asking the user to check that the plate's filament is loaded, and a print from the
external spool.

### The nozzle

When the printer reports a nozzle whose diameter or flow differs from what the plate was
sliced for, Send is off, with a sentence naming both ("This plate was sliced for a 0.6 mm
nozzle; the printer has a 0.4 mm nozzle."). The relay refuses such a send too, so that a
page that does not check cannot make it. A nozzle the printer has not reported is not
checked.

## While a print is going

### Only this print's figures

The layer, the layer count, the time left and the expected finish are shown only once the
printer has given them for this print; until then the card says each is not known yet. A
stage is ticked only when it has happened. A stage of the printer that the relay's table
does not list shows no words of its own, and its number goes to the log. The relay decides
all of this from the printer's report; the daemon decides none of it.

### Stopping a print

Any user of the group can stop any print the printer is running, whoever sent it and
wherever it was started. From the moment Send is pressed until the print ends, the card
offers exactly one of two things, with no moment between: **Cancel sending**, until the
printer has been told to start, and **Stop print** after. Any user of the group may use
either. Stop asks first, naming the print and whose it is ("Stop Alex Chen's print of
2 × Pulley v3? This cannot be undone."). Pause, resume and the printer's own "ignore and
resume" are not offered: a print that is to go on is resumed at the printer, by someone
who can see it.

A stop is for one print. The relay names the print in what it tells the daemon, the
daemon tells the printer to stop only while the printer still reports that print, and a
stop that has not been carried out after a minute lapses. So a stop can never reach a
later print. If the printer is still printing after the stop was sent, the card says that
the printer did not stop and to stop it at the printer's screen; the daemon does not send
the stop again by itself.

### A print waiting for a person

The card says what the printer says. It gives the printer's own message for its fault,
quoted and marked as the printer's, with the code as the printer's screen shows it:

> The printer says: "No print plate detected. Please make sure it is placed correctly."
> (0500-8061)
>
> Fix the error showing on the printer's screen, then resume the print from the printer's
> screen. To stop the print instead, press Stop print.

While a print waits, no expected finish is shown. The line under the stages says that the
printer is waiting, and does not join the wait to a stage's name.

### How a print ended

A print ends in one of these ways, and the card's title and its sentence agree:

| Ended | The card's one line |
|---|---|
| Finished | "Your print finished at 8:42 pm." |
| Stopped from PenguinSlicer | "Stopped by Alex Chen at 8:50 pm." ("by you" for the user's own stop) |
| Stopped at the printer | "Stopped at the printer at 8:50 pm." |
| Failed | "The print failed at 8:50 pm.", then the printer's message for its fault, quoted |

A print that the printer ended while it was waiting for a person with a fault, and for
which the printer gives no sign of a stop, is described by that fault and the time, in
words that say neither "stopped" nor "failed".

After a print has ended the Send step shows that one line, with the layer reached, the
stages and the printer's code folded under Details, and one plain way on: the button that
sends the plate again, with the choice of spool above it.

## The printer's own words for its faults

The relay holds, for each model of Bambu Lab printer, the table of fault messages that
Orca ships: for a code, the printer's own sentence. The tables are taken from the pinned
Orca version's source by the command that integrates an Orca version, as the table of
settings is, and are kept in the repository. They are data for working with the printers
of another maker, and the owner decided on Thu 2026-12-03 that they are copied. English
tables are taken for every model Orca ships, so that a new Bambu Lab model costs nothing
here.

The daemon sends the printer's fault codes as numbers, with the first three characters of
the printer's serial number, which name the model's table. The relay looks the message up.
No table of meanings is kept in the daemon, and no sentence that reaches a user is the
daemon's to write, except those of its own screen. A code the table does not hold, or
holds with no message, is shown as the code alone.

Every line of the log that records a print waiting, stopping or failing holds the
printer's codes, and so does the daemon's telemetry.

## Files on the printer

The daemon removes its own file from the printer when its print ends, however it ends,
and before each upload removes any file of its own left by a print whose end it did not
see. It knows its files by the delivery job's id in their names and touches no other. It
never removes the file of a print that is going. An upload that fails says that the
printer's storage may be full.

## The words a user reads

Every sentence a user reads, in the wizard, on the pairing page and on the daemon's own
screen and in its help, calls the daemon "the printer connector" and its computer "the
computer that runs the printer connector". None says "daemon", "the PenguinSlicer
program", "PenguinSlicer's printer program" or that the computer is beside the printer. A
test reads every such sentence of the three components for those words, as one already
reads them for "student", "mentor" and "team".

## Recording the real printer

The daemon's record command saves every message the printer sends, as sent and with its
time, with the serial number and the access code removed. It is built first, because five
facts this design rests on have been read only from other people's code and never seen
from the H2S ([What is not yet seen](#what-is-not-yet-seen-from-the-h2s)).

One session at the printer, with the owner, records five cases: a start after a finished
print; a print that waits because the plate is not in place; a stop at the printer's
screen; a stop from PenguinSlicer; and a print from a slot of the AMS. Each recording
becomes a scenario of the simulated printer, in place of an invented one, and the tests of
this design run against them.

## Security

- **Who may act.** Every user of a group may send, cancel a send, stop a print, pair and
  unpair. There are no permissions inside a group, and a group's users are trusted with
  its printer. Nothing here defends one user of a group against another.
- **A stranger with no token** can hold at most the bounded number of offers above, and
  gains nothing by it.
- **A hostile or broken daemon** can no longer put a sentence of its own before a user as
  the printer's: it sends codes, and the words come from the relay's table. What it sends
  of the nozzle and the spools is kept short, with control characters removed, as its
  other fields are.
- **A print is never started twice,** and a stop never reaches a print other than the one
  it was for. Both rules are the daemon's to keep, since they must hold while the relay
  cannot be reached.
- **The launcher runs the daemon as the repository has it.** A person who runs it trusts
  the repository, as one who installs the daemon from it does today.
- **A recording put in the public repository** holds no serial number and no access code,
  and a check fails if one is found.

## New entities and identifiers

| Thing | What it is | Its form |
|---|---|---|
| A spool's place | Which spool a send prints from | "external", or a unit and a slot of the AMS, each a small number as the printer numbers them |
| A stop | One user's request that one print be stopped | Kept by the relay with the print it names (the delivery job's id, or for a print not sent from PenguinSlicer the name the printer reports for it), who asked and when; it lapses after one minute |
| A fault's key | What the fault table is looked up by | Eight hexadecimal digits for an error of a print, sixteen for a health report, in capitals, as Orca's tables key them |
| A model's table | Which fault table serves a printer | The first three characters of its serial number |
| The ending "stopped" | A way for a delivery job to end, beside done, failed, cancelled, no longer followed and given up | Carries who stopped it: a user, or "at the printer" |
| What a plate needs | Sent by the front server with each send | The filament's material, the nozzle's diameter, the nozzle's flow |

The names of the fields and requests that carry these are fixed by the contracts' change,
which is the first thing built after the record command.

## What is not yet seen from the H2S

Each of these is read from Orca's source at version 2.4.2 and its main branch, or from the
printer library, and has not been seen from the H2S. The recorded session settles each,
and until it has, the build treats each as believed.

| Believed | From | If it is otherwise |
|---|---|---|
| The printer reports its nozzle either in two plain fields or in a nested list, and its spools in a list for the AMS and one for the external spool | Orca's source; it does not say which form the H2S sends | The relay reads both forms; a third form means no check of the nozzle and no choice of spool until it is read |
| A stop at the printer's screen sets the fault code that Orca's table words "The task was canceled." | Orca's table; the stop of Thu 2026-12-03 ended as a failure, and the log did not keep the code | The ending is described by the fault and the time, as above |
| The printer stops a print on the one message the printer library sends | The printer library and Orca's source | Stop is not offered until a message that works is found |
| A print starts from a chosen slot of the AMS when the start command names the slot | The printer library's start command | Sends go on from the external spool, and the Send step says so |
| The printer lets a file be removed just after its print | Nothing | The file goes at the next upload |

Seen from the H2S on Thu 2026-12-03, and so not in this table: the upload over TLS 1.2, a
start command taken in LAN-only mode with Developer Mode on from the finished state, a
print shown within two seconds, the first status document after a start still showing the
previous print's end with its layer and time, a pause when the plate is not in place, and
the fault code 0500-8061 with Orca's message for it word for word.

## An installed daemon of the previous version

A daemon of the version before this work goes on pairing, sending and reporting as it does
now. It sends no nozzle, no spools and no fault codes of the new kind and takes no stop, so
for its printer the Send step offers no choice of spool, the card offers no Stop print,
and the printer details say that the printer connector is out of date, as they already do.

## What this changes

In the documents and the code as built. Each is changed in the pull request that builds
the part it concerns.

| Where | As built | To be |
|---|---|---|
| [The plan, Cancellation](../plans/penguin-slicer-plan.md#standing-requirements) and [the guide, Cancelling](../../delivery/README.md#cancelling) | A delivery job is cancelled until the printer is told to start it and at no point after; stopping is done at the printer's screen | A print can be stopped from PenguinSlicer after it has started |
| [The guide, Security](../../delivery/README.md#security), [the page's printer requests](../../contracts/wizard-front-server.md#the-printer-from-phase-5) and the relay | The guide says every user of a group may act; the contract and the code let only the sender cancel | Any user of the group may cancel a send or stop a print |
| [The sliced file's contract](../../contracts/sliced-file.md) | Printer delivery "never needs to know the printer, filament, plate or nozzle" | It never opens the sliced file; the front server tells it what the plate needs |
| [The guide, Printed files left on the printer](../../delivery/README.md#printed-files-left-on-the-printer) | An open item, built as "leave them" | Removed, as above |
| [The guide, How a group and a daemon are paired](../../delivery/README.md#how-a-group-and-a-daemon-are-paired) | An offer every thirty seconds, answered at once | A held offer, bounded |
| The daemon's table of what the printer's values mean, and the relay's eleven fault meanings and one stop code | In the daemon and the relay, marked provisional or invented | The meanings are the relay's alone; fault messages come from Orca's tables |
| The print card | Shows the printer's figures as given; ticks every stage before the present one; joins the stage's name to the wait; never reads the printer's code | As above |
| The page's printer picture and the send request | No nozzle, no spools, no spool chosen | As above |
| The ways a delivery job ends | Done, failed, cancelled, no longer followed, given up | "Stopped" is added |
| The daemon's start command | The AMS always off | The chosen spool |
| The pair and status commands | One answer to every failure; a sentence about school networks | The connection check |
| How the daemon is installed and named | `python -m pip install` and `python -m penguin_delivery_daemon`; "the PenguinSlicer program", "PenguinSlicer's printer program", "daemon", "the computer beside the printer" | `connector.py`; "the printer connector" |
| A stage's label "is never renamed once released" ([the contract](../../contracts/wizard-front-server.md#the-printer-from-phase-5)) | Holds labels that say "beside" | Renamed now: nothing has been released, and the rule holds from the first release |
| The daemon's record command | Saves a merged picture, sampled twice a second | Saves every message as sent |
| [The record of the first setup](../orchestration/printer/first-setup-at-the-h2s.md), items 1 to 13 | The list of what to build | Each item is built by this design; near-instant pairing's page half was already built |
