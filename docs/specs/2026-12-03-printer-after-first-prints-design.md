# Printer delivery after the first prints at the H2S: design

Written Thu 2026-12-03, Pacific time, from the owner's first setup beside the real H2S, the
two prints sent that evening and the design discussion that followed; revised that night
after two adversarial reviews, and on Fri 2026-12-04 with the owner's review of the
document. It gives no time estimates.

**Read after:** [the plan](../plans/penguin-slicer-plan.md) and
[printer delivery's guide](../../delivery/README.md), whose terms it uses, with one change
of name: what they call the daemon is here the **connector**
([The name](#the-name-connector-everywhere)). What happened at the printer, with its
figures, is in
[the record of the first setup](../orchestration/printer/first-setup-at-the-h2s.md); this
document does not repeat it.

**How to read it.** The first part, up to and including
[The printer's messages, kept](#the-printers-messages-kept), is for the owner: what a user
sees and what was decided. The rest is for the builder and the reviewer. Every section
describes the design as it is to be; what that changes in the code and the documents as
built is in one section, [What this changes](#what-this-changes).

## What it is for

After this work a person sets the printer connector up with a download and two short
commands and prints without help, and when something goes wrong PenguinSlicer says what, as
specifically as the printer's own screen does.

It is designed around the one printer the owner has, the H2S with high-flow nozzles and an
AMS. It is done when the owner repeats the evening's walk (set up, pair, send, a print that
waits for a person, a stop, a second send) and each fault the record lists is gone, and
when a plate has been printed from a chosen slot of the AMS.

## Terms

Added to the plan's terms.

| Term | Meaning |
|---|---|
| **connector** | The half of printer delivery that runs on a computer that can reach the printer, calls out to the relay and talks to the printer: what the plan calls the daemon. A user reads "the printer connector". |
| **the connector's computer** | The computer the connector runs on. It may be anywhere that reaches the printer over the network; nothing says it is beside the printer. |
| **filament source** | One place on the printer a print can draw filament from: the external spool, or one slot of the AMS (the printer's unit that holds several spools and feeds one of them). |
| **fault** | Something the printer reports as wrong, by a code: an error of the print, or one of its health reports. |
| **print stop** | One user's request that one print be stopped. Not the relay's own stopping for a deploy, and not "Stop following". |
| **printer's status** | What the front server gives the page about the printer: its state, the print on it, and from this design its nozzle and its filament sources. |
| **printer message** | One message the printer sends the connector, as sent. |

## The name: connector, everywhere

The same thing has one name in the code, the contracts, the documents and what a user
reads. In code and in documents for builders it is the connector; in a sentence a user
reads it is "the printer connector". "Daemon" is used nowhere: not in a folder's or a
package's name, a route, a field, a log event, a test's name or a sentence.

The rename is a pull request of its own that changes nothing else, and it comes first, so
that everything after it is written in the one name. No version has been released and only
the owner has a connector installed, so the names that cross the wire change with no old
form kept. The frozen build records under `docs/orchestration/` stay as written.

## The principle: the connector does as little as possible

Code on a stranger's computer is harder to change than code on the server. So the connector
does only what must happen where the printer can be reached, and the server does the rest.

**The connector keeps** talking to the printer; the rules that must hold while the server
cannot be reached (a print is never started twice, a print stop reaches only its own
print, a file is never removed while it prints); the little reading of the printer those
rules need (whether a print is going, waiting, ended or absent, which print it is, and
whether what it knows is whole and fresh); and the connection check.

**The relay owns** everything a user reads: what a stage is called, what a wait or a fault
means, which figures belong to this print, whether a plate suits the printer, and every
sentence about a print. The connector passes on what the printer reported, as reported,
and the relay reads it.

A change that could be made on either side is made in the relay. A reviewer of a change to
the connector asks why it could not be the relay's.

**The limit: the server sends data, never behaviour.** The connector has a small, fixed set
of things it can do to a printer, each written and reviewed in the connector's own code:
upload a file, start it from a filament source, stop a print, remove named files, pass on
what the printer says. The server chooses among them and supplies what each needs. It
never sends code, a script, a command line, a message to hand to the printer as it is, or a
path outside the connector's folder. Each action checks for itself, from what the connector
sees of the printer, that it is safe. A new thing to do to a printer is a change to the
connector. The one moment behaviour arrives is when the connector's own code is fetched at
a start ([One file, short commands](#one-file-short-commands)); a running connector is
sent none.

```mermaid
flowchart TB
    pr["printer"] -->|"printer messages"| cn["connector"]
    cn -->|"the printer's report, as reported"| rl["relay"]
    rl -->|"meaning, sentences, fault messages"| fr["front server"]
    fr --> wz["wizard"]
    wz -->|"send from a filament source, print stop"| fr
    fr --> rl
    rl -->|"job, filament source, print stop, files to remove"| cn
    cn -->|"upload, start, stop, remove"| pr
```

## Setting up

### One file, short commands

A person downloads one file, `connector.py`, from the address they open PenguinSlicer at,
into any folder, and types `./connector.py pair`, then `./connector.py run` (on Windows,
`uv run connector.py pair` and `uv run connector.py run`). Nothing else is typed. The file
needs `uv` and nothing else installed by hand, and it keeps the connector's settings in a
folder beside itself. Every sentence that tells a person what to type gives the command in
the form their system takes.

The front server serves that file and the connector's code, to anyone, without sign-in.
The file a server hands out names that server, so no address is typed, and the connector
always comes from the same deploy as the relay it talks to. The connector's own code
therefore reaches a user only through PenguinSlicer's address. The libraries it rests on
(the printer library and four others, each at an exact version) still come from the public
Python package index, and `uv` from its maker.

**Each start runs the connector the server then has.** The file fetches the connector's
code again at every start, so bringing the connector up to date is stopping it and starting
it again. If the code cannot be fetched at a start, it runs the copy it has. This is
expedient while the owner is the only one with a connector, and it is expected to change
before others install one ([Not in this design](#not-in-this-design)).

The connector connects to whatever address it was given. An address that begins `http://`
is taken as readily as one that begins `https://`, with no option and no warning: a person
who sets up a plain connection is taken to know it is not private.

### The connection check

**The connection check** is the series of steps by which the connector finds the first
thing that keeps it from the printer, and says that one thing. The pair command runs it
when the printer does not answer; the status command runs it always. No step's failure is
reported under another's words.

| Step | A failure says |
|---|---|
| Reach the printer's two ports | This computer cannot reach the printer at that address: the printer is off, the address is wrong or has changed, or this computer is on another network |
| Nothing on this computer is in the way | That the computer's own system is keeping the printer connector from the local network, and what to do about it on that system |
| The secure connection | The secure connection failed, with the reason |
| The login | The printer refused the access code |
| The first printer message | The printer accepted the access code and sent nothing under this serial number: check the serial number, then that the printer is in LAN-only mode with Developer Mode on |
| The file port | The printer's file port refused the same login: a send would fail at the upload |

The second step is the same question on every system, and each system has its own way of
telling and its own remedy. Each system's part is in one place in the code, behind that one
question, so that a system is added without touching the steps or their sentences.

| System | How the connector tells | What it says to do |
|---|---|---|
| macOS | It is refused with "no route" and the system's own tool opens the same port. Seen on Thu 2026-12-03 | Allow the terminal app under Privacy & Security, Local Network; or, if this window belongs to a session (tmux, screen) older than the app that started it, run the printer connector from a new window |
| Windows | Not known. The firewall is expected to ask when a program first listens, which bears on hearing the printer announce itself, and not to stop a connection going out | Not known |
| Linux | Nothing is known to be in the way | Nothing |

Windows is next: the owner's Windows computer will run the connector soon, and its row is
filled in from what that run meets. The step blames a system only on evidence, as the macOS
row does, and never because a connection merely failed. When the pair command hears no
printer announce itself and this step finds something in the way, it says so before asking
for an address. No sentence of the connector names a kind of network.

Each step's outcome is a telemetry report, from the pair command and from an unpaired
connector too, so that a setup that failed on a computer nobody can see is read from the
server's log.

### What the printer connector shows while it runs

The screen is for the person who started it, and says only what that person needs: that it
started and which PenguinSlicer and printer it serves, the pairing code while one is
waiting, that it is paired, that a print arrived, started and how it ended, and when
something is wrong, what and since when. Each line begins with the date and the time on
that computer's clock. A condition that lasts is one line when it begins and one when it
ends ("PenguinSlicer has not answered since 8:51 pm", then "PenguinSlicer is answering
again, after 12 minutes"), never a line for each try. No line holds a route, a delivery
job's id or a file's name, and while a print the printer connector sent is going, no line
says that nothing was sent to print.

Everything else it does (each try, each wait, each step of a delivery job) goes, with its
date and time, to a log file in the connector's folder, and to the server as telemetry, so
that what the log file holds can be read from the server without asking anyone for the
file. The log file is a few files of a fixed size (proposed: five of 2 MB), the oldest
removed as a new one begins. Printer messages are not written to it; they go to the server
alone ([The printer's messages, kept](#the-printers-messages-kept)).

### Pairing

An unpaired connector offers its pairing code every six seconds, the fastest the relay's
limit of ten offers a minute for one address allows. Once a right code is accepted the page
asks for the printer's status every second until the connector has been heard from, for at
most thirty seconds, and the connector syncs at once when it has its token. So a user waits
at most about seven seconds between typing a right code and seeing the printer's state,
and three or four as a rule.

## Sending

### What the printer has, and what the plate needs

The connector passes on what the printer reports of its nozzle (diameter, material,
standard or high flow) and of each filament source (whether a spool is there, its material,
colour and name, whether the printer identified it, and which one is loaded in the
nozzle). The printer's status holds them.

What a plate needs travels with the sliced file's summary: the slice service, which knows
the profiles, writes the material of the plate's filament (the filament profile's type) and
the nozzle the plate was sliced for: its diameter, and its flow as the printer profile's
own value gives it (high flow, for the stock profile of the H2S with a 0.6 mm nozzle). The
front server keeps them with the sliced file's details and gives them to the relay with
each send. Printer delivery still never opens a sliced file.

### Choosing the filament source

The Send step shows the printer's filament sources under "Print from", one line each with
its material and colour, and "empty" for a slot that holds no spool. One is preselected:
the source loaded in the nozzle if its material is the plate's, since it needs no change of
filament; failing that, the first slot of the AMS whose material is the plate's; failing
that, the external spool if its material is the plate's; failing that, none, and Send waits
for a choice.

A chosen source whose material differs from the plate's, or that the printer has not
identified, shows a warning that names both materials, and the plate can still be sent:
many spools carry nothing a printer can read. Two materials match when their names are the
same; "PETG" and "PETG-CF" do not. An empty slot cannot be chosen, and neither can a
source in a kind of unit the start command cannot name; such a source is listed with the
reason. The print starts from the chosen source. If the chosen slot no longer holds a
spool when the connector is about to start, the send ends with a sentence saying so and
nothing is started.

When the printer has reported no filament sources, the Send step is as it is without them:
the line asking the user to check that the plate's filament is loaded, and a print from
the external spool.

The relay decides which source is preselected, whether a choice is allowed and what the
warning says, and gives them in the printer's status; the wizard shows them.

### The nozzle

When the printer reports a nozzle whose diameter or flow differs from the one the plate was
sliced for, Send is off, with the relay's sentence naming both ("This plate was sliced for
a 0.6 mm high-flow nozzle; the printer reports a 0.6 mm standard nozzle."). The relay
refuses such a send, and the page shows the relay's verdict and sentence; the rule is in
one place. Whatever of the nozzle the printer has not reported is not checked.

The flow a plate was sliced for is the printer profile's own value, which for the stock
profiles is high flow, the nozzle the owner's H2S has. The owner decided this on Thu
2026-12-03: everything is built around that one printer for now, and profiles made for a
printer come before PenguinSlicer serves a printer with another nozzle. Until then a
printer with a standard nozzle is refused every send.

## While a print is going

### Only this print's figures

The layer, the layer count, the time left and the expected finish are shown only once the
printer has given them for this print; until then the card says each is not known yet. A
stage is ticked only when it has happened. A stage of the printer that the relay's table
does not list shows no words of its own, and its number goes to the log. The relay decides
all of this from the printer's report.

How the relay tells this print's figures from the previous print's is not known until the
printer's messages at the start of a print have been read
([What is not yet seen](#what-is-not-yet-seen-from-the-h2s)). Until then it shows figures
only once the printer's percent has risen above zero or its layer has been seen below the
layer count.

### Stopping a print

Any user of the group can stop any print the printer is running, whoever sent it and
wherever it was started. The printer's status gives every user of the group what is needed
to do so, and a user who did not send the print sees its card, with the same one button,
where the busy card is now.

From the moment Send is pressed until the print ends, the card offers exactly one of two
things: **Cancel sending**, until the relay has allowed the start, and **Stop print**
after. Any user of the group may use either. Stop print asks first ("Stop Alex Chen's
print of 2 × Pulley v3? This cannot be undone."; for a print not sent from PenguinSlicer,
"Stop the print that was started at the printer?"). Pause, resume and the printer's own
"ignore and resume" are not offered: a print that is to go on is resumed at the printer,
by someone who can see it.

**A print stop reaches only its own print.** The relay writes the print stop to its store
before it answers, with who asked and when, so that a deploy does not lose it. The
connector tells the printer to stop only when all of these hold: what it knows of the
printer is whole and fresh; the printer reports that print as going or waiting; and the
connector has watched that same print without a break since before the print stop was
asked. A connector that restarted in between cannot know that, and sends nothing. So a
print stop cannot reach a print that began later, even one of the same file.

**What happens to a print stop.**

| Case | What the user sees |
|---|---|
| The connector tells the printer and the print ends | The card ends as stopped, by that user |
| Pressed before the printer shows the print | The connector holds the print stop until the printer shows that print, then stops it |
| The printer is still printing thirty seconds after it was told | "The printer did not stop. Stop the print at the printer's screen." |
| The connector could not act within a minute (silent, restarted, the printer not answering) | "The print could not be stopped from here. Stop it at the printer's screen." |
| The print ended by itself first | The print's own ending; the print stop is dropped |

The connector tells the printer once for each print stop and says so to the relay; a print
stop that the connector has acted on or that has lapsed is not given to it again. Each step
(asked, given to the connector, sent to the printer, lapsed) is a line in the log with the
user, and the connector's part is in its telemetry.

### A print waiting for a person

The card says what the printer says: the printer's own message for its fault, quoted and
marked as the printer's, with the fault's code.

> The printer says: "No print plate detected. Please make sure it is placed correctly."
> (0500-8061)
>
> Fix the error showing on the printer's screen, then resume the print from the printer's
> screen. To stop the print instead, press Stop print.

When the printer reports an error of the print, the card shows its message; when it
reports only health reports, the card shows the most serious one's. While a print waits,
no expected finish is shown. The line under the stages says that the printer is waiting,
and does not join the wait to a stage's name.

### How a print ended

A print ends in one of these ways, and the card's title and its sentence agree:

| Ended | The card's one line |
|---|---|
| Finished | "Your print finished at 8:42 pm." |
| Stopped from PenguinSlicer | "Stopped by Alex Chen at 8:50 pm." ("by you" for the user's own print stop) |
| Stopped at the printer | "Stopped at the printer at 8:50 pm." |
| Failed | "The print failed at 8:50 pm.", then the printer's message for its fault, quoted |

A print the printer ended while it waited for a person with a fault, and for which the
printer gives no sign of a stop, is described by that fault and the time, in words that
say neither "stopped" nor "failed". After a stop the printer-status icon reads Free, as it
does after a print that finished, and the last-print note says the print was stopped.

After a print has ended the Send step shows that one line, with the layer reached, the
stages and the printer's code folded under Details, and one plain way on: the button that
sends the plate again, with the choice of filament source above it.

## The printer's own words for its faults

The relay holds, for each model of Bambu Lab printer, the table of fault messages that Orca
ships: for a code, the printer's own sentence. The tables are data for working with the
printers of another maker, and the owner decided on Thu 2026-12-03 that they are copied
into the repository. Printer delivery has one command that takes them from Orca's
repository at a version named in the one place where printer delivery states its upstream
versions, and keeps, for each model, each code with its English message and nothing else.
Tables are taken for every model Orca ships (seven, about 6 MB as Orca ships them), so that
a new Bambu Lab model costs running the command.

The connector passes on the printer's error of the print and every health report, as
numbers. The relay looks each up in the table for the printer's model, which the first
three characters of the serial number name; the relay already has the serial number. A
code the table does not hold, or holds with no message (61 of the H2S's 5,222 entries), is
shown as the code alone. A printer whose serial number names no table gets codes alone.

No table of meanings is kept in the connector, and no sentence that reaches a user is the
connector's to write, except those of its own screen. Every line of the log that records a
print waiting, stopping or failing holds the printer's codes.

## Files on the printer

When a print ends, however it ends, its file is removed from the printer. The relay tells
the connector which files to remove: those of this pairing's delivery jobs that have ended.
The connector removes one only when what it knows of the printer is whole and fresh, no
print is going or waiting, no start is unsettled, and the file is not the one its note of a
start names. A file that could not be removed then is removed at the next such moment. The
connector never removes a file the relay did not name. An upload that fails says that the
printer's storage may be full.

## The words a user reads

Every sentence a user reads, in the wizard, on the page "How to pair a printer" and on the
connector's own screen and in its help, says "the printer connector" and "the computer the
printer connector runs on". None says "daemon", "the PenguinSlicer program",
"PenguinSlicer's printer program" or that the computer is beside the printer. A test in
each of the wizard, the front server and printer delivery reads every such sentence for
those words, as one already reads them for "student", "mentor" and "team".

The page "How to pair a printer" gets these words and the new commands and no more: it is
to be made much simpler before anyone but the owner installs a connector.

## The printer's messages, kept

There is no command for recording a printer. The owner uses PenguinSlicer as anyone would,
and a paired connector sends every printer message to the server, as sent and with its
time. Telemetry carries them, as one more kind of report beside its others, by the same
request and under the same token; there is one mechanism for what a connector tells the
server about itself and its printer. Everything is kept until there is a reason not to:
thinning the messages out, or leaving parts out for privacy, is added later if it is
needed.

**Telemetry's limits are raised to fit,** for a paired connector: a report may be as large
as a printer message is (proposed: up to 256 kB), printer messages count toward no limit
on reports in a minute, and one high ceiling for each connector's day (proposed: 1 GB)
stops a fault from filling the log overnight. In ordinary use nothing comes near it; an
hour's print is estimated at about 10 MB and has not been measured. The limits on reports
without a token stay as they are, and an unpaired connector sends no printer messages.
Whether a connector sends them at all is something the relay tells it at each sync, so
that it can be turned off or down from the server.

**The log does not fill a disk.** Hosted, the log bucket removes each file after ninety
days. On one machine, where a folder stands in for the bucket, the folder removes files
past the same ninety days and is also held to a size (proposed: 5 GB), the oldest files
going first.

**While the server cannot be reached,** the connector keeps what it can in a bounded part
of its memory and drops the oldest, saying so in a report as it does now. Printer messages
of a long silence are lost; that the silence happened is not.

**What a printer message holds:** the serial numbers of the printer and its units, the
names of the files it prints, temperatures, materials and colours of filament, and perhaps
its address on the network. The access code is not expected in one, and the first messages
kept are read to make sure. All of it stays in the log, which is private.

**From the log to a test.** A command on the server cuts a stretch of one connector's
printer messages out of the log and writes it as a scenario of the simulated printer, in
place of an invented one. That command removes serial numbers and the names of files, and
it is the only step that puts anything of a printer into the public repository; the owner
reads its output first.

**Worth doing at the printer,** in the ordinary way, so that the log holds each: a start
after a finished print; a print that waits because the plate is not in place; a stop at the
printer's screen, of a print that is going and of one that is waiting; a print stop from
PenguinSlicer, while the printer heats and while it prints; a print from a slot of the AMS,
and one from the external spool while the AMS holds the loaded filament; and what the
printer says when a file is removed just after its print.

## Security

- **Who may act.** Every user of a group may send, cancel a send, stop a print, pair and
  unpair. There are no permissions inside a group, and a group's users are trusted with
  its printer. Nothing here defends one user of a group against another.
- **The server sends data, never behaviour,** as [the principle](#the-principle-the-connector-does-as-little-as-possible)
  says. A server that has been taken over could send prints, stop prints and remove
  PenguinSlicer's own files from a printer. Through a running connector it could not run
  anything on the connector's computer, read its files or reach other things on its
  network.
- **Where the connector's code comes from.** From the front server, at each start. Whoever
  can deploy the front server decides what runs on every connector's computer at its next
  start; a user trusts PenguinSlicer's address and nothing else of ours.
- **The invariant this changes.** The guide says that everything the printer sends reaches
  the user only through the connector's table of known values. It becomes: everything the
  printer sends reaches the user only through the relay's tables, or as one of a few short
  fields the relay cuts and cleans (a filament source's material, colour and name). A
  fault's words come from the relay's table by code, never from the connector. The name the
  printer gives a print it was not sent by PenguinSlicer is not shown.
- **A hostile or broken connector** can no longer put a sentence of its own before a user
  as the printer's. What it can add to the log in a day is bounded by the ceiling above.
- **A print is never started twice.** Nothing here touches the start gate, the note of a
  start or the timed rules: the chosen filament source is one more thing the start command
  carries, and files are removed only when no start is unsettled.
- **A plain connection.** A connector given an address that begins `http://` sends its
  token and receives sliced files unencrypted. The owner accepts this for whoever sets one
  up; the hosted service's address begins `https://`.
- **No secret in a log:** no access code, token or pairing code in any telemetry report.
  Printer messages are checked for the access code when first kept, as above.

## New entities and identifiers

| Thing | What it is | Its form | Where it lives |
|---|---|---|---|
| A filament source's place | Which source a send prints from | "external", or the unit and the slot as the printer numbers them | In the send, the delivery job's record and the start command |
| A print stop | One user's request that one print be stopped | The print it names (the delivery job's id; for a print not sent from PenguinSlicer, the print the connector is watching), who asked and when | The relay's store, until acted on or lapsed after one minute |
| A fault's key | What a fault table is looked up by | Eight hexadecimal digits for an error of a print, sixteen for a health report, in capitals, as Orca's tables key them; shown to a user in groups of four | The relay's tables |
| A model's table | Which fault table serves a printer | The first three characters of its serial number | The relay's tables |
| The ending "stopped" | A way for a delivery job to end, beside done, failed, cancelled, no longer followed and given up | Carries who stopped it: a user, or "at the printer". Its final state in the progress report is "cancelled", which that contract allows only once the work has stopped | The delivery job's record |
| What a plate needs | Written by the slice service, passed by the front server with each send | The filament's material, and the nozzle's diameter and flow | The sliced file's summary and details |
| An ability | Something a connector or a relay can do, named: passing on the nozzle and filament sources, passing on fault codes, taking a print stop, removing named files, sending printer messages | A short fixed name; each side lists its own in every exchange | Nowhere kept: said each time |
| A printer message's report | One printer message in telemetry | The message as sent, with its time and the connector's id | The log |
| The connector's code, as served | What `connector.py` fetches | One archive, built at the front server's deploy, at a fixed address of the front server | The front server |

## Old and new together

The connector's code comes from the server it talks to, at each start, so the two are of
one deploy but for a connector left running across a deploy. Each side lists its abilities
by name in every exchange and uses a new thing only when the other side has listed it. A
version number decides nothing.

- **A connector started before a deploy** goes on with the abilities it has until it is
  started again. Where it lacks one, the page offers nothing that needs it (no choice of
  filament source, no Stop print), faults are shown as that connector reports them, and
  the printer details say that the printer connector is out of date, as they already do.
- **A page of the previous version** against the new front server shows the print card as
  it did; it never sees a final state it does not know, since a stopped print's is
  "cancelled".
- **The owner's installed connector,** the only one, is stopped and a new one downloaded
  and paired; nothing of it is carried over.

## What is not yet seen from the H2S

Each of these is read in Orca's source (version 2.4.2 and its main branch) or in the
printer library, and has not been seen from the H2S. The printer messages kept in the log
settle each, and until they have, the build treats each as believed.

| Believed | From | If it is otherwise |
|---|---|---|
| A printer message carries the fault code the printer's screen shows, in its field for an error of the print | Orca's source. The code 0500-8061 was seen on the screen, never in a printer message, and the log kept none | The lookup uses whichever field the messages show |
| The printer reports its nozzle in two plain fields or in a nested list, and its filament sources in a list for the AMS and one for the external spool, with a field for the one that is loaded | Orca's source, which does not say which form the H2S sends | The relay reads both forms; with a third, no check of the nozzle and no choice of source until it is read |
| The printer reports whether its nozzle is a standard or a high-flow one | Orca's source | The flow is not checked, and the diameter still is |
| A stop at the printer's screen sets one of the two codes Orca's table words as a cancelling ("The task was canceled." and one more) | Orca's table. The stop of Thu 2026-12-03 ended as a failure | The ending is described by the fault and the time, as above |
| The printer stops a print on the message the printer library sends, which is plainer than the one Orca sends | The printer library and Orca's source | Orca's form is tried; sending it means going past the library's own calls, as the connector already does in one place, and the upstream check pins it |
| A print starts from a chosen slot of the AMS when the start command names it, and from the external spool when it names none, even with an AMS filament loaded | The printer library's start command and Orca's source | Sends go on as now, and the Send step says which source will be used |
| The printer lets a file be removed just after its print, and loses nothing it needs by it | Nothing | The file goes at the next free moment, or stays |
| What tells this print's figures from the previous print's | Nothing | The rule under "Only this print's figures" stays |
| What Windows does to a program that reaches for the local network | Nothing | The Windows row of the connection check says what was met |

**Seen from the H2S on Thu 2026-12-03:** the upload over TLS 1.2; a start command taken in
LAN-only mode with Developer Mode on, from the finished state; a print shown within two
seconds; the status after a start still showing the previous print's layer and time; a
pause when the plate is not in place, with the screen's words matching Orca's table for
0500-8061; and macOS refusing the connector the local network. The owner says the printer
has an AMS and that the evening's filament came from the external spool; neither is in a
log.

**Seen of `uv`,** version 0.8.14, on Fri 2026-12-04: it goes on using a package it has
fetched from an address however the package there changes, until it is told to install
that package again; told so, it fetches the new one; and told so while the address does
not answer, it fails, after which a start that does not ask runs the copy it has. So
`connector.py` asks at each start and falls back when the fetch fails.

## Not in this design

By the owner's word, on Thu 2026-12-03 and Fri 2026-12-04:

- **A printer other than the owner's.** Profiles for standard and for high-flow nozzles,
  and a way for a user to make profiles, come later.
- **A way for users to bring the printer connector up to date** other than stopping and
  starting it, and a connector whose code stays as it was installed until its user asks.
  Both wait until there are more users. Fetching the code is where behaviour reaches a
  computer, so that design settles when and from whom.
- **Pairing faster than an offer every six seconds,** which can be added if that proves
  slow.
- **Thinning out or cleaning the printer messages** sent to the server, until there is a
  reason.
- **Windows as a condition of done.** It is the next thing tried, not a thing promised.
  Also not tried: a printer whose address changes after pairing, beyond the connection
  check's sentence, and finding a printer again by its serial number.

## Failures a user can see, and their tests

Each is an error report with a stable code, named in the contracts' change, and a test
that produces it on purpose:

- a send refused for the nozzle's diameter or flow;
- a send that names an empty or vanished filament source, or one that cannot be named;
- a print stop refused (nothing is printing; the print has ended);
- a print stop that lapsed, and "the printer did not stop";
- an upload that failed, saying the storage may be full;
- each step of the connection check, on the connector's screen.

Tests on the fake clock reach: the minute after which a print stop lapses, and the thirty
seconds after which the printer is said not to have stopped; a print stop with the
connector restarted, with the front server restarted, and with a second print of the same
file begun; a file not removed while a print goes, while a start is unsettled, and when the
relay did not name it; the page's asking every second after a pairing and its end; each
figure withheld until it is this print's; each row of the two tables of endings and of
print stops; the connection check's second step with each system's evidence faked present
and absent; a connector and a relay with each ability present and absent; the screen's
lines, each dated, with one line at the start and one at the end of a silence of the server
however many tries it held, and none holding a route, an id or a file's name; the
connector's log file and the server's log folder each filled past its size, with the oldest
gone and the newest kept; a printer message of the largest size taken, and the day's
ceiling reached; `connector.py` fetched from the front server, started with the code
changed, and started with the server not answering; and the words test above.

The order of building: the rename; then the contracts' change, which fixes every name and
shape that passes between components; then the printer messages in telemetry, so that
everything built after is checked against what the H2S really sends.

## Adversarial review (folded in)

Two reviewers read the first draft against the code and against the printer, Orca, macOS
and `uv`, with the standing lenses. The owner's review of Fri 2026-12-04 then changed some
of what they had led to; the table gives the design as it now stands.

| Finding | What the design says |
|---|---|
| The principle claimed all meaning for the relay, while never starting twice needs the connector's own reading | The principle says what the connector keeps and why, and where the principle stops |
| The front server holds only profile names and cannot say what a plate needs | The slice service writes it into the sliced file's summary |
| A print stop held for a minute could reach a second print of the same file | The connector sends only for a print it has watched without a break since before the print stop was asked |
| The print stop across restarts, its acknowledgement and its lapse were not designed | The store, the table of what happens to a print stop, the log lines |
| "Exactly one button, no moment between" failed between the allowed start and the shown print | The change is at the allowed start, and a print stop pressed early is held |
| Only the sender had a way to cancel or stop | Every user of the group gets the card and what the request needs |
| The nozzle's rule and sentence were in two components | The relay decides and words it; the wizard shows it |
| The nozzle's flow is ambiguous in the stock profile, which names "Standard" as a default and "High Flow" as its own value | The owner decided: the profile's own value |
| Held offers: threads outside the measured budget, no answer at a deploy, the proxy's address, installed connectors timing out; and a simpler way exists | The owner decided: an offer every six seconds, and nothing held |
| "Within two seconds" had no mechanism on the page | The page asks every second after a pairing; the connector syncs at once |
| The ending "stopped" had no final state, and the icon would read Failed | Final state "cancelled"; the icon reads Free |
| The fault tables came from the slice service's command; the code was listed as seen in a printer message | Printer delivery's own command and version; the code moved to "believed" |
| `uv` would go on running a fetched connector, fail with no network, and has no shebang on Windows; a connector from the repository could be newer than its relay | The front server serves the connector; `connector.py` asks at each start and falls back; the Windows commands |
| One version number cannot say what a connector can do | Abilities, listed by each side |
| Removing files by a name's pattern could take another connector's upload or a person's file | The relay names the files; the connector's conditions |
| The macOS step could blame macOS for a printer that is off | It needs the system's own tool to succeed; each system is blamed only on evidence |
| The invariant about the printer's text was changed without being named | Named under Security |
| Five recorded cases were too few, and removing one serial number too little | No recording command: every printer message goes to the private log, and the server's command cleans what goes public |
| "stop", "spool" and "picture" each named two things | print stop, filament source, printer's status |
| No codes or tests were named for the new failures | [Failures a user can see, and their tests](#failures-a-user-can-see-and-their-tests) |

Every lens had a finding or an affirmative pass in the reviewers' reports. The owner's
review came after them and was not itself reviewed: serving the connector from the front
server, printer messages in telemetry with its limits raised, any address taken, and the
rename. This design adds identifiers (above) and changes a stated security invariant
(above). It asks no special step of the owner.

## What this changes

In the documents and the code as built. Each is changed in the pull request that builds the
part it concerns.

| Where | As built | To be |
|---|---|---|
| The name, in code, contracts and living documents | "daemon": the folder and package `penguin_delivery_daemon`, routes, fields such as the daemon's id, log events, tests, about 5,500 lines outside the frozen records | "connector", in a pull request of its own, first |
| [The plan, Cancellation](../plans/penguin-slicer-plan.md#standing-requirements) and [the guide, Cancelling](../../delivery/README.md#cancelling) | A delivery job is cancelled until the printer is told to start it and at no point after; stopping is done at the printer's screen | A print can be stopped from PenguinSlicer after its start is allowed |
| [The guide, Security](../../delivery/README.md#security), [the page's printer requests](../../contracts/wizard-front-server.md#the-printer-from-phase-5) and the relay | The guide says every user of a group may act; the contract and the code give a delivery job's id to its sender alone, who alone may cancel | Any user of the group may cancel a send or stop a print, and sees the card |
| The guide's invariant on the printer's text | Through the connector's table | Through the relay's tables, as under Security |
| [The sliced file's contract](../../contracts/sliced-file.md) | Printer delivery "never needs to know the printer, filament, plate or nozzle"; the summary holds no material and no nozzle | It never opens the sliced file; the summary says what the plate needs |
| [The guide, Printed files left on the printer](../../delivery/README.md#printed-files-left-on-the-printer) | An open item, built as "leave them" | Removed, as above |
| The connector's table of what the printer's values mean, the relay's eleven fault meanings and one stop code, and the code for a print stopped at the printer | In the connector and the relay, marked provisional or invented; the connector passes on only the worst health report | The connector keeps only the classes its rules need and passes on every code; messages come from Orca's tables; a stop is an ending |
| The print card and the busy card | Show the printer's figures as given; tick every stage before the present one; join the stage's name to the wait; never read the printer's code; one card for the sender only | As above |
| The printer's status and the send request | No nozzle, no filament sources, no source chosen, no verdict | As above |
| The ways a delivery job ends | Done, failed, cancelled, no longer followed, given up | "Stopped" is added |
| The connector's start command | The AMS always off | The chosen filament source |
| The pair and status commands | One answer to every failure; a sentence about school networks; no telemetry from pair; an address typed with `--backend`; a plain address refused without `--dev` | The connection check; no address typed; any address taken |
| The connector's screen while it runs | Every step, try and wait as a line with no date or time; a line for each failed try, holding the route; "nothing sent to print" while its own print goes; no log file | A few dated lines for the person, the rest in a log file and in telemetry |
| The connector's offer of its pairing code | Every thirty seconds, with an option for tests | Every six seconds |
| The page after a pairing | Asks once, then every ten seconds | Every second until the connector is heard |
| How the connector is installed | `python -m pip install` from the repository on GitHub, and `python -m penguin_delivery_daemon` | `connector.py` from the front server, the only way given |
| The front server | Serves nothing of the connector; its container holds none of the connector's code | Serves `connector.py` and the connector's code, packed at its deploy |
| The words a user reads | "the PenguinSlicer program", "PenguinSlicer's printer program", "daemon", "the computer beside the printer" | "the printer connector", "the computer the printer connector runs on" |
| A stage's label "is never renamed once released" ([the contract](../../contracts/wizard-front-server.md#the-printer-from-phase-5)) | Labels and seven contract examples say "beside" | Renamed now: no version has been released, and the rule holds from the first release |
| What tells the relay what a connector can do | One version number | Abilities |
| The record command | Saves a merged picture of the printer's status, sampled twice a second, to a file on the connector's computer | Removed; printer messages go to the server in telemetry |
| Telemetry's limits | 2 kB a report, 60 reports a minute and 5,000 a day for a paired connector | Raised for a paired connector as above; unchanged without a token |
| The log on one machine | A folder, with nothing known to remove old files | Ninety days and a size |
| [The walk for the session at the H2S](../guides/session-at-the-h2s.md) | A written walk with a record command and a sheet to fill | Superseded: ordinary use, with the log keeping the printer's messages |
| [The record of the first setup](../orchestration/printer/first-setup-at-the-h2s.md), items 1 to 14 | The list of what to build | Each is built by this design; its "other things found" are in the connection check and the page "How to pair a printer" |
