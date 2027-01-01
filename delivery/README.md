# Printer delivery

Printer delivery takes a sliced file and gets it printed on a Bambu Lab printer or a
Prusa, and says at every moment how that is going. An Onshape group may have several printers, reached
through one or more printer connectors, each serving up to ten printers
([Printer connectors and printers](#printer-connectors-and-printers)). One printer has
been seen printing from PenguinSlicer: **the H2S**, the Bambu Lab H2S of FRC Team 6238.
The other single-nozzle Bambu Lab models are sent to on what is believed of them until
their first prints are read ([Which printers are supported](#which-printers-are-supported)),
and so is the Prusa ([A Prusa printer](#a-prusa-printer)). This guide speaks of a Bambu Lab
printer wherever it does not say otherwise.
This guide is for the person who decides whether
printer delivery is being built correctly: what it must do, how it does the hard parts,
its limits, its security, and what is still open. What a builder needs (every setting,
route, error code and required test) is in [README-details.md](README-details.md); this
guide does not depend on it. The terms are those of
[the plan](../docs/plans/penguin-slicer-plan.md) and
[the architecture](../docs/architecture.md), each said again in a sentence where it is
first used.

Printer delivery is built, and so is everything the plan's phase 5 (the phase for the
real printer) asks of it, but for the session at the real printer. The front server runs
the relay inside its own process, and the whole chain (the wizard in a browser, the front
server with the relay, the connector and a simulated printer) has been run together on one
machine. It first met the real H2S on Sat 2026-12-05, with the connector on a Windows
computer reaching a development copy of PenguinSlicer from another machine
([the record of the first prints](../docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md));
since Sun 2026-12-06 the shop's connector reaches the hosted service, and on Sun 2026-12-13
a print was sent from it to the printer's AMS
([what the H2S sends](../docs/orchestration/printer/h2s-messages.md#the-first-print-from-the-ams-read-on-sun-2026-12-13)).
What only the session at the real printer can still settle is listed in
[What only the session at the H2S can settle](#what-only-the-session-at-the-h2s-can-settle),
and what is built and what is not in
[What is built and what is not](#what-is-built-and-what-is-not). The wizard's Send step
offers the download of the sliced file and, with a printer added, sending to a chosen
printer, the print card (the card on which the Send step follows a print) and the
printer-status icon (the small pill in the wizard's header that shows the printer's
state).

## What it is for

A user who has sliced a plate presses Send on the wizard's Send step. From that moment
printer delivery owns the sliced file's way to the printer: it hands the file to the
printer connector, which uploads it to the printer, starts the print and follows it to its
end, and it reports each stage so that the Send step and the printer-status icon can show
it. It also answers, at any time, what the printer is doing, whoever started the print.

It is a component of its own because it is the only one that knows printers. It owns:

- the link between an **Onshape group** (the users who share one configuration and its
  printers) and the printer connectors that reach its printers, and which printer each
  printer connector serves;
- the **delivery job**: one sliced file on its way to one printer, from the moment it is
  sent until the print ends;
- the decision to start a print, and the guarantee that a print is never started twice;
- the reading of the printer's **status documents** (the small messages in which the
  printer reports its state): whether a print is going, waiting for a person, finished
  or failed.

It knows nothing of slicing. The sliced file is opaque to it: the profiles the plate was
sliced with travel inside the file ([the sliced file's contract](../contracts/sliced-file.md)),
and of the plate it knows only five facts the sliced file's summary gives with each send:
the printer type it was sliced for, the filament's material, the nozzle's diameter, the
nozzle's flow and the build plate. It compares the first four with what the printer reports, refusing a send for another
model or another nozzle and warning of another material; tells the printer which build plate to
expect, and holds a plate for another build plate than Textured PEI until the printer connector can
name it in the start; and lets the user choose which
filament source the print is drawn from. It never
signs anyone in and never learns how its caller does. It never holds a sliced file longer
than a delivery needs.

Three shapes cross its boundary, each a contract shared with the other components. It
receives the [sliced file](../contracts/sliced-file.md). It reports how far a delivery job
has got as a [progress report](../contracts/progress-report.md): a state (waiting,
running, done, failed or cancelled), a stage in words, how far through when that can be
known, and a number that rises with every report so that a missed report can be told from
a repeated one. It reports every failure as an [error report](../contracts/error-report.md):
what happened in a sentence a user understands, what to do next, whether sending again
unchanged can succeed, and the evidence for the log.

```mermaid
flowchart TB
    wz["wizard"] --> fr["front server"]
    subgraph pd["printer delivery"]
        rl["relay"]
        dm["connector"]
    end
    fr -->|"send, cancel"| rl
    rl -->|"progress, status"| fr
    st[("state bucket")] --- rl
    dm -->|"sync"| rl
    dm --> pr["printer"]
```

The relay and the connector are the two halves of printer delivery, described next. The
**state bucket** is the object store in which the relay's records outlast a restart of
the front server. The **sync** is the connector's regular request to the relay,
described under [How the relay tells a connector to print](#how-the-relay-tells-a-connector-to-print).

## Two halves, and why the connector opens no port

The printer sits on a private network, usually a shop's or a school's, behind a router
that nobody running PenguinSlicer controls. A server on the internet cannot call it. So
printer delivery has two halves.

**The relay** runs on the server, inside the process of another program, its **caller**:
the application that signs users in, holds the sliced file and asks for it to be
delivered. In PenguinSlicer the caller is the front server (the one process behind the
wizard's address), which runs the relay inside its own process. Printer delivery also has
a **stand-in caller** of its own, which signs every request in as one user, for its own
tests and for trying printer delivery alone on one machine. The relay holds the delivery
jobs and the printer's last status, and answers the caller's pages.

**The connector** runs on **the connector's computer**: the computer the connector runs on,
anywhere that reaches the printer over the network. It is a plain program for Windows, macOS or Linux. It was first
run on Windows, the likely system, on Sat 2026-12-05. It talks to the printer over the local
network and to the relay over the internet.

**The connector opens no port.** It only ever calls out to the relay; nothing calls it. Two
things follow. Nothing on the internet can reach the connector's computer, so
installing the connector exposes that computer and its network to nothing new. And no one
has to configure a router or a firewall to let traffic in, which on a network someone
else runs is often impossible. The cost is that the relay can never tell the connector anything of its
own accord: it can only answer when the connector asks. Everything in
[How the relay tells a connector to print](#how-the-relay-tells-a-connector-to-print) follows
from that.

**How the code is divided.** The two halves are separate projects with separate
dependencies. The connector must install alone on a stranger's computer, through `uv`, with
a handful of libraries (three of its own choosing and two the printer library needs) and
nothing of the server's; the relay needs a web framework and nothing of the connector's.
Tests keep the wall up: one fails if the connector imports anything beyond itself, the
standard library and the three libraries it chose. All of the connector's dealings with the
printer go through one open-source library for Bambu printers, and every call into that
library is in one module of the connector, so that a new version of the library can only
break one place; a separate suite, the upstream check, pins every behaviour of the
library the connector relies on and names the broken assumption when a new version breaks
one. No patch to the library is kept. A third piece, **the simulated printer**, answers
the connector as a printer would and exists only for tests
([The simulated printer](#the-simulated-printer)).

## What the administrator does, once

An **administrator** is whoever sets a group's printer up and pairs it; any user of the
group may be one. Setting up asks things of that person at the printer and at the
connector's computer, and each is a requirement a reader may object to. All of it is as
built, the last step, typing the pairing code into PenguinSlicer, included
([Pairing](#pairing)), and all of it has been tried on one machine against the simulated
printer. Installing, pairing and running the connector were done on Windows at the real
printer on Sat 2026-12-05; what is still unseen there waits for **the session at the H2S**, one planned
session of trying and measuring at the real printer
([What only the session at the H2S can settle](#what-only-the-session-at-the-h2s-can-settle)).

**At the printer.** The printer must be in its LAN Only Mode with its Developer Mode
switched on, both set at the printer's own screen; the firmware refuses a print started by
software other than Bambu's in any other mode
([The printer's required mode](#the-printers-required-mode)). The administrator also reads,
on the printer's screen, its **serial number**, its **IP address** and its **access code**
(the password the printer shows for programs on its network): the three values typed on the
page to add the printer. Where each is on each family's screen is in the documentation page
[Printer models and nozzles](../docs/user/pages/printer-models.md).

**At the connector's computer.** The administrator:

1. copies two or three lines from the documentation page
   [Set up a printer](../docs/user/pages/set-up-a-printer.md#run-the-printer-connector-the-first-time)
   and pastes them into PowerShell or Terminal. They download the printer connector, one program that
   needs nothing else, into the home folder (the settings
   kept beside the program hold the printer's access code) and start it. Nobody signs in to download it,
   and the program knows PenguinSlicer's address, so no address is ever typed;
2. leaves the window open. The connector asks
   nothing: with no pairing yet it shows a **pairing code**, to type into PenguinSlicer
   under Add a printer connector ([Pairing](#pairing)). The connector runs only while that
   window and that computer do; nothing starts it again after a restart
   ([A connector that was switched off](#a-connector-that-was-switched-off));
3. then, on PenguinSlicer's page, adds each printer to that printer connector with its
   serial number, IP address and access code
   ([Printer connectors and printers](#printer-connectors-and-printers)). The printer
   connector checks the printer at once and the page says whether it was added, or the one
   thing in the way.

The commands are given in the form the person's own system takes, with the name the program
was saved under. A browser that saved it under another name
("penguinslicer-connector (1)") is followed, and a name no system can quote is not printed: the
command says to rename the file first.

**Each start brings it up to date.** At every start, the program asks PenguinSlicer for a
newer version of itself, and when there is one downloads it, takes its place and goes on.
Bringing the connector up to date is stopping
it and starting it again. When that fails, the
program says so in one line and runs as it is, so a connector that
was working keeps working.

Two other commands exist. Status runs the connection check for each printer in turn and
says what the connector sees (its settings without its secrets, each step of the check,
whether PenguinSlicer hears it) and disturbs nothing, so it can be run beside a running
connector when the wizard says a printer is offline. Pair shows a new pairing code and keeps
the printers; it refuses to start while the run command runs on that computer, since the
two would write the same settings.

**What the connector's screen shows while it runs.** Only what the person at that computer
needs, each line beginning with the date and the time. Every sentence the connector shows
an administrator, on its screen, in its help and in its failure reasons, calls the relay
"PenguinSlicer", the name the administrator knows it by, and calls itself "the printer
connector". The screen says: that it started, for which PenguinSlicer and which printers;
the pairing code to type into PenguinSlicer, and a new one when the old has run out; that
it is paired, and under which name; that a printer was added or removed; that it was
removed in PenguinSlicer, or that its pairing was not recognised, and what to do; that PenguinSlicer, or
the printer, has stopped answering, said once with the time it began, and once more when it
answers again, with how long it was out; that a print arrived from PenguinSlicer; that the
print could not be sent to the printer, and at which step; for a print it sent, that the
print started, and then that it finished, was ended at the printer, or that the connector
lost sight of it; and that it is stopping. Everything else (each try, each wait, each step
of a delivery job, the line every ten minutes that it is waiting for a print, the reminders
that it is still waiting for its settings or for a pairing, said once on the screen, and the
details of any error) goes to its log file and, as a short report, to PenguinSlicer
([The log, and connector telemetry](#the-log-and-connector-telemetry)), so the screen of a
connector that has run for a week is still readable. No screen line names a web address
inside PenguinSlicer, a delivery job's number or a file's name.

A program installed with a double click, with no terminal, is not built and not designed.

### The connection check

When the printer connector cannot talk to the printer, it finds the first thing in the way
and says that one thing, in place of one paragraph of every possible cause. The status
command runs it for each printer. It takes six steps, in order, and stops at the first that
fails:

1. **The ports.** It opens the printer's two network ports, its status port and its file
   port, each within five seconds. If either fails: this computer cannot reach the printer at
   that address, because the printer is off, the address is wrong or has changed, or this
   computer is on a network other than the printer's.
2. **This computer.** Only when the ports failed: is something on this computer in the way?
   Some systems keep a program from the local network until the person allows it. The
   connector blames the system only on evidence, by trying the same port with the system's
   own tool, which the system lets through. On macOS, seen on Thu 2026-12-03, that is the
   "Local Network" permission of the terminal app, and the sentence says where to allow it
   and to open a new window. What Windows does is not known yet, so on Windows, as on
   Linux, this step finds nothing and the first step's sentence is said; the first run on
   Windows fills it in.
3. **The secure connection** on the status port. If it fails, the sentence names what failed.
4. **The access code.** The printer must accept the access code typed. If it refuses: check
   it against the one on the printer's screen, and enter it again on that printer's screen
   in PenguinSlicer's Printers section. Only a refusal the printer gives for a wrong code is
   said this way; a login the printer does not answer, or turns down for another cause, is
   said as a login that did not complete, with what failed, and the advice, if it goes on,
   to turn the printer off and on.
5. **The first message.** Asked for its whole report under the serial number typed, the
   printer must send one message within ten seconds. If it accepts the code and sends
   nothing: check the serial number, then that the printer is in LAN-only mode with Developer
   Mode on.
6. **The file port.** The same login on the port files are sent through, and one listing of
   the printer's files. If it fails, a send would fail at the upload.

Each step's outcome is also sent to PenguinSlicer as a short report, without the connector's
token and even when the connector is paired, so that support can read from the server's log
alone which step failed, how long it took and on which system, for a pairing that never
succeeded ([Connector telemetry](#connector-telemetry)). The check is the printer
connector's and not PenguinSlicer's, since only that computer can reach the printer.

## Pairing

Pairing links an Onshape group to one **printer connector**: the connector on one
computer, on the same network as the printers it serves. An Onshape group may pair up to
twenty printer connectors, and each serves up to ten printers, added on the page
([Printer connectors and printers](#printer-connectors-and-printers)).

### How a group and a connector are paired

Pairing needs someone at the connector's computer and a signed-in user; they may be the same
person or two people on the telephone.

1. **The connector makes the code.** Someone starts the connector's run command on the
   connector's computer, from the file downloaded from the PenguinSlicer the Onshape group
   uses, which carries that address; nobody types it. A connector paired with one
   PenguinSlicer and started from a file of another says so before it does anything. With
   no pairing, it makes two things: a **pairing code**, eight letters and digits shown as
   two groups of four (forty random bits, with the letters that are easily misread left
   out), and a **connector id**, a random id it keeps for good. It shows the code and keeps
   it in a small file of its own beside the connector's settings, never in the settings
   themselves, until the connector has its token, and every six seconds offers the relay
   the code, its connector id and the pairing it held before, if any. The relay remembers,
   in its memory only, which connector is offering which code. The pair command makes a new
   code in the same way for a connector already paired.
2. **A user types the code into PenguinSlicer, once**, with a name for the printer
   connector: any signed-in user of the Onshape group, from any computer, under Add a
   printer connector in the Printers section of the configuration area. If a connector is
   offering that code, the relay writes the printer connector's **record** (one small
   document for each printer connector, kept in the state bucket) naming it and holding a
   hash of the code. If no connector is offering the code, the user is told at once that no
   printer connector is showing that code and to try again in a moment. A name another
   printer connector of the Onshape group has, or a twenty-first printer connector, is
   refused with its own sentence.
3. **The connector's next offer is answered with its token** and its name. The relay checks
   the offered code against the hash in the record, gives the connector **the connector's
   token**, removes the hash, and the code is dead. The token names the connector, its
   Onshape group and this pairing, is signed with **the relay's secret key** (one of the
   front server's secrets, described under [Security](#security)), and is what the
   connector presents on every request from then on. Its screen says that it is paired with
   PenguinSlicer under its name.

A code is good for fifteen minutes and for one use. A connector still unpaired after the
fifteen minutes makes a new one and shows it, so a code left on a screen overnight opens
nothing; the relay counts the same fifteen minutes from the first offer it hears, so a
code stays dead even if something offers it again. A wrong code gets the same answer whatever was wrong with it (never offered,
expired, already used), so that a guesser learns nothing, and wrong attempts are limited
for each signed-in user ([Limits on the rate of requests](#limits-on-the-rate-of-requests)).

The pairing code is no longer kept anywhere once used: not in the configuration, not in
the connector's settings, and in the state bucket only as a hash, from the moment the code
is typed until the connector collects its token, normally a few seconds: the connector
offers its code every six seconds, the fastest the relay's ten offers a minute from one
address allows.

**What a user sees.** With no printer added, the printer-status icon reads "No printer".
The Send step offers no Send: it says that the sliced file cannot be sent directly to a
printer, links to the instructions for adding a printer, and offers the download of the
sliced file. The Printers section's screens, their words and what they show for a wrong code
are the wizard's ([its guide](../wizard/README.md)).

**Pairing again** keeps the printers wherever it can. The pair command, run at the
connector's computer, asks nothing and clears no printer: it makes a new code and offers it
with the pairing it held. When the code is typed, the answer that gives the token says what
stands: typed into the same Onshape group, every printer stays; if the earlier pairing was
removed in PenguinSlicer, the connector clears that pairing's printers and starts empty;
if PenguinSlicer has no record of the earlier pairing (a lost record, or a pairing into
another Onshape group), the connector keeps those printers but uses none of them until they
are added again, and says so on its screen. A printer PenguinSlicer still lists that the
connector no longer holds (its settings were lost) is taken off the page at the first sync,
so no printer is listed that no printer connector holds. A pairing whose token is never
collected is undone fifteen minutes after the code was typed.

**Moving a printer connector to another computer** is copying its settings to the new
computer and pairing it again there under the same name: its id travels in the settings,
so its printers stay and nothing is typed again
([Keep the printer connector running](../docs/user/pages/run-the-printer-connector.md#moving-the-printer-connector-to-another-computer)).

### A settings file that holds a pairing code

The connector's settings never hold a pairing code. A settings file written by the connector's
first release, which called itself 1.0.0, may hold one, since that version kept its code as a lasting secret
there. The connector drops such a code from its settings when it next starts. If that connector
was never paired, it offers the code once more until someone types it; if it was already
paired, it never offers that code again, so a removal later leaves it waiting for a new
code.

## A Prusa printer

[PrusaLink](https://github.com/prusa3d/Prusa-Link) is Prusa's own program that puts an MK3S+ on
the network; it runs on a small Raspberry Pi attached to the printer. The MK3.5, MK4, MK4S, MINI+, XL, CORE One and
CORE One L have a PrusaLink of their own [in their firmware](https://github.com/prusa3d/Prusa-Firmware-Buddy),
which answers a little differently. The printer connector talks
to it, and everything above it is the same: the same delivery job, the same start gate, the same
states ([the design](../docs/specs/2026-12-29-prusa-printers-design.md), and
[that of the other models](../docs/specs/2026-12-29-prusa-filaments-and-models-models.md)).

- **Adding it** takes its model, a name, the IP address, and the username and password of PrusaLink's own
  page. The printer connector signs in and learns the printer's serial number there. The model
  chosen stands; the page says so when the printer names another. The password is kept only by the printer connector, as an access code is, and
  PrusaLink is sent only a proof of it.
- **Which printer connector can.** Only one that says so among the things it can do: the single
  executable, not the Python program. Another one's Bambu Lab printers go on as before; a user who
  picks a Prusa for it reads what would help, a restart, a wait or another download. The connector
  released on the morning of Tue 2026-12-29 can serve an MK3S+ and none of the others.
- **What is sent** is the plain G-code taken out of the stored sliced file, which stays one file for
  both kinds of printer.
- **What the user sees** is what PrusaLink tells: the percent and the time left, no layer and no
  preparation. A pause, a change of filament and any question on the printer's screen all read
  "Waiting for a person". A print can be stopped while it prints or is paused; while an MK3S+
  waits for a person PrusaLink refuses it, and the page says so.
- **When it cannot be reached,** the printer details tell PrusaLink not answering from PrusaLink
  answering with no printer behind it. A changed IP address is typed by the user: a search would
  send the proof of the password to every device of the network.

Everything PrusaLink does is read in its source or believed.

## Printer connectors and printers

An Onshape group's printers and printer connectors are kept in the Printers section of the
configuration area, which any user of the Onshape group may change; there are no
permissions inside an Onshape group. Each printer belongs to one printer connector. The
relay keeps one small record for each printer connector and one for each printer in the
state bucket, and no record holds a printer's serial number, IP address or access code.

**The limits**, each with its own sentence on the page: twenty printer connectors for an
Onshape group; ten printers for a printer connector; five printers being added to one
printer connector at once. A name is one to forty characters, unique among the Onshape
group's printer connectors, or among its printers, whatever the letters' case. A rename is
taken as the last one typed, never refused because someone else changed the printer
meanwhile. A printer's list of nozzles holds one to eight, each of 0.2, 0.25, 0.3, 0.4, 0.5, 0.6 or 0.8 mm,
standard or High Flow (a 0.2 mm nozzle standard only); two users adding a nozzle at once
both keep theirs.

### Adding a printer

A user types the printer's name, serial number, IP address and access code under Add a
printer, on the printer connector it is reached from. The relay writes the printer's record,
holds the three values in its memory only until the printer connector collects them at its
next sync, and the printer connector checks them at once, one printer at a time, without
holding up its other printers:

1. It reads the printer's certificate at that IP address within fifteen seconds and checks
   that it names the serial number typed. Nothing answering, another serial number, or the
   same printer already added under another name each ends the addition with its own
   sentence.
2. It logs in with the access code and waits up to twenty seconds for the printer's first
   status. A refused access code, or a printer that answers but sends no status (the usual
   sign of LAN Only Mode or Developer Mode off), ends it with its own sentence.
3. Only then does it write the printer, with its access code, into its own settings, and
   report that it was added.

The page shows the result, and every user of the Onshape group sees it in the Printers
section for ten minutes. An addition with no result ten minutes after the press ends "not
added" and the printer connector drops anything it held of it. Every repeat of one press (a
lost answer, a second click, a reload) reaches the same printer, so one press is never two
printers. No answer, sentence or log line holds any part of a typed value.

### Removing a printer or a printer connector

A removal is never refused for what the printer is doing. It is one decision, written once
in the record, and everything that follows it is completed from the record by whichever
front server reads it next, so a restart or a deploy in the middle leaves nothing half done:

- A print not yet started on that printer is ended, and its sender reads that the printer was
  removed before it started, or, for one being started, to check the printer's screen.
- **A print going at the printer goes on printing**, no longer followed by PenguinSlicer; its
  sender reads that, and to look at the printer's screen for how it ends. A stop asked and not
  yet taken by the printer connector is ended with the words to stop it on the printer's
  screen.
- The printer connector is told at its next sync to forget the printer: it drops the printer
  and its access code from its settings, and starts nothing more on it.

Removing a printer connector removes its printers the same way, and the printer connector,
at its next request, forgets the access codes of every printer it served there and shows a
new pairing code. A printer connector that PenguinSlicer merely fails to recognise (a lost
record, or a deploy in progress) keeps its printers and its token and keeps trying; it
forgets nothing unless PenguinSlicer says plainly that its pairing was removed.

### Moving a printer connector

A **configuration** is a set of filaments, profiles, printers and a History. A user has one of
their own, named Only me, and one for each of their Onshape groups. What this document says of an
Onshape group's printers and printer connectors is true of Only me too.

A user moves a printer connector, with all its printers, to another of their configurations
from the page. Nothing is done at its computer: the program goes on running, keeps its
printers and their access codes, and prints what is sent to them in the other configuration.
One that was off during the move finds its way when it is next started, however late.

The move is one decision, written once in the record of the configuration it leaves, and
what follows from it is completed from that record by whichever front server reads it next,
as for a removal:

- The printer connector and its printers are in the other configuration, under the same
  identifiers, with their nozzles and their last prints' endings. A printer that was being added
  is given up, and one that was being removed is still removed.
- A print sent from the configuration left and not finished is ended as a removal ends it:
  one not yet started is not printed, and one going at the printer goes on printing, no
  longer followed. Its sender reads who moved the printer.
- The move is a line in the history of both configurations, each naming the other.

The move is refused when the other configuration has a printer connector of that name, or a
printer of the same name as one that would come along, or twenty printer connectors already, or
this same printer connector paired with it separately. The same request sent twice is one move.

Until the first of this is written, a request of the printer connector is answered that the
service is not available for a moment, never that its pairing is not known. A record of the move
stays in the configuration left for good: it is how a printer connector that was off for months
is found.

Each pairing, rename, addition, removal and move, and each nozzle added or removed, is a line in
the configuration's history, written once whatever restarts in between.

**Restarts and two front servers.** During a deploy two front servers share the state
bucket for a couple of minutes. Every decision about a printer or a printer connector is
read from the state bucket at the moment it is made and written so that of two decisions at
once exactly one wins. A table of required orderings (a deploy, a restart, a lost request or
a lost answer at each moment of an addition and a removal) is held by tests that run the
real printer connector and the relay together on a fake clock.

### The three values

A printer's serial number, IP address and access code are kept only in its printer
connector's settings, on the connector's computer. When a user opens the printer's screen in
the Printers section, PenguinSlicer asks the printer connector for them at its next sync and
passes them to the page: they **pass only through the front server's memory**, and are never
stored, written to a log or sent to Sentry. A printer connector that is offline is said at
once; one that does not answer within fifteen seconds is said with Try again. Neither the
page nor the server asks again by itself. A test plants made-up values and searches the
state bucket, every log line, the printed output and the Sentry stand-in for them.

### Camera pictures

*Built Wed 2026-12-23 against the simulated printer. A trial at the H2S the same day read its
camera and switched its light the same way, and pictures taken from the page in Onshape that day show the build plate
([what they show](../docs/specs/2026-12-22-printer-camera-design.md#what-the-first-pictures-from-the-page-show)).* Any user of the Onshape group can ask for one picture from a printer's camera. The relay
passes the request to the printer connector in the answer to its next sync, which ends at once when it is
being held. The printer connector opens the camera with the access code it already has, keeps the
first complete picture, closes the camera and sends the picture, which the relay holds in memory until
those who asked have it, two minutes at most. No picture is stored, logged or sent to Sentry.

- **The light.** A chamber light the printer reports off is turned on for the picture and off again after
  it. One that is on is left alone. Before it switches a light the printer connector writes a note on
  its own disk, so that after a lost connection, a stop or a crash the light still goes off later. After five
  minutes, or eight tries, it leaves the light as it is, since somebody may have turned it on for themselves. This is
  the only thing the camera adds to what the printer connector sends the printer.
- **A camera failure touches nothing else.** The work is done on a thread of its own: a sync, a print and
  a print stop never wait for it, and a fault there ends as a sentence on the page.
- **When a picture was taken** is counted from the printer connector's capture. The two computers' clocks are never compared, and any
  error makes a picture look older than it is, never newer. The page offers
  a picture whenever a print waits for a person or has failed, and no answer needs one.
- **An earlier printer connector** prints as before; the page says that it needs a restart to
  use the camera. A model whose camera PenguinSlicer cannot read has no button. The P1 and A1 families are
  such models today.
- **The limits.** 20 requests a minute for each user, 15 seconds for the camera, 45 seconds for the
  whole, and 2 MB for a picture.

### Sending to one of several printers

A send names its printer, chosen on the Send step. Each printer holds its own delivery job,
so two printers of one printer connector print at once; a second send to a busy printer is
refused as before. A send to a printer that was removed is refused, naming who removed it.
The printer messages each printer sends are counted against the day's ceiling for that
printer, so one busy printer never silences the others
([Connector telemetry](#connector-telemetry)).

## Which printers are supported

Every single-nozzle Bambu Lab model PenguinSlicer slices for may be sent to, but only one has
been seen doing it. The relay holds one table of the models, grouped by **family** (models
that report, start a print and take files the same way): the X1 family (X1 Carbon, X1,
X1E), the P1 family (P1P, P1S), the A1 family (A1, A1 mini), the P2S, and the H2 family
(H2S). For each family the table says how the printer reports its state, whether it prints
only from a storage card, where a sliced file is put and how the start names it, how often it
may be asked for its whole report, where the two modes are on its screen, and which fault
table its codes are read from. Every fact carries a mark saying where it comes from: seen at
a real printer, read in Orca's files, said by Bambu Lab's blog, said by a third-party guide, or
claimed by a community library or report. **Every fact but the H2S's is believed**, except a few
seen at a P1P. On Thu 2026-12-31 it was connected to and logged in to, its reports were read and its
files listed, and no file sent to a folder named for the card arrived. On Fri 2027-01-01 a print sent to
it finished, and its report then named no file. So on the P1 and A1 the file goes
to the top of the storage card, as three other programs used with these printers do (believed).

Each model has a **standing**, worked out from the model the printer reports, never from a
user's choice:

| Standing | Models | What it means |
|---|---|---|
| Seen | H2S | Printed from PenguinSlicer and read right from its own messages |
| Believed | X1 Carbon, X1, X1E, P1P, P1S, A1, A1 mini | Sent to on the family's believed facts; its first prints are read from the log to move it to seen |
| Believed, of another maker | Prusa MK3S+, MK3.5, MK4, MK4S, MINI+, XL, CORE One, CORE One L | Sent to through PrusaLink ([A Prusa printer](#a-prusa-printer)) |
| Slicing only | P2S | Sliced for and downloaded, never sent to: nothing read says how it reports or starts a print |
| Two nozzles | H2D, H2D Pro, X2D | Neither sliced for nor sent to ([the backlog entry](../docs/plans/penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer)) |
| Not in the catalog | H2C, A2L, and any model no table names | Neither sliced for nor sent to |
| Model not known | A printer that has not said which model it is, or whose answer and serial number disagree | Not sent to until it says |

**How the model is learned.** The printer connector asks each printer which model it is at
each connection (seen answered by the H2S on Sun 2026-12-13); with no answer, it reads the
model from the first three characters of the serial number, by a table PenguinSlicer sends
it. It sends the model to PenguinSlicer, never any part of the serial number.

**At Send**, a printer whose standing is not seen or believed is refused with a sentence that
says why ("PenguinSlicer does not slice for a Bambu Lab A2L yet." and its like). A plate
sliced for another printer type than the printer's model is refused, saying to slice it again
for that printer. A model of a family that prints only from a storage card, whose report says
it has no card or a card in trouble, is refused, saying to put a card in or check it. A start
the printer refuses because it could not verify where the command came from ends the print
with the advice to check the two modes; a printer whose report shows it may take only signed
commands carries a warning, which refuses nothing.

**From believed to seen.** The first time a printer of a believed model reports, the relay
writes one line, which the front server sends to Sentry once a model as "model not yet seen",
so the owner learns that a new model has arrived. Everything the printer sends is already
kept whole in the log, and the printer connector notes, for a believed model only, the
printer's answer to the model question, the start it sent and the printer's answer to it,
and the file it put on the printer. A calibration run reads those and corrects the family's
facts as data, never code; one whole print read right moves the model to seen. A person at
such a printer follows [First prints on a new model](../docs/user/pages/printer-models.md#first-prints-on-a-new-model).
A fault from an X1, P1 or A1 printer shows the printer's own code with no sentence, since
those families' fault tables are not fetched yet
([the backlog entry](../docs/plans/penguin-slicer-plan.md#fault-sentences-for-the-x1-p1-and-a1)).

## One reading for every model

The printer connector reads every model's report the same way. A printer that sends its
whole state each time (the H2S, believed of the X1) and one that sends its whole state once
and then only what changed (believed of the P1 and A1) both end in one picture, merged in
the connector, which PenguinSlicer reads as before. Asking a printer for its whole report
too often can trouble the P1 and A1 families, so every such request passes through one gate
for each printer, kept at the family's least gap (five minutes for the P1 and A1, believed;
three seconds for the H2S); a request the gate holds is sent when the gap ends, never
dropped. Before starting a print on a printer that reports only what changed, the connector
asks for one whole report, at once whatever the gap, and checks the chosen filament source against it, so a slot
emptied meanwhile stops the print before it starts. The start is the connector's own
message, field for field the one the H2S took on Sat 2026-12-05, but for where it names the
file: on the printer's own storage for the H2S, on the storage card for the P1 and A1
(believed). The file is put where the family keeps it. When the printer does not take the file, the
message follows the printer's own answer: that its storage is full, or, for a printer that prints from
a storage card, to check that a card is in it and has room.

Believed and open: what the merge does with a slot emptied while the printer sends only what
changed (it keeps the slot's last material until the next whole report) waits for a slot run
out at the H2S, the checklist's case "a slot run out"; and every fact of the families but
the H2S's.

## A printer connector of before, after the release

The release that brings several printers changes what passes between the printer connector
and PenguinSlicer, all at once, so a printer connector that keeps running the code it had
before the release cannot serve the new shapes. Tested against a copy of the printer
connector as released, from a home paired before the update, with a print going at the
printer and another sent and not yet collected:

- **It keeps its token and its printer.** Nothing is forgotten on either side: PenguinSlicer
  turns the old record into a printer connector named after the person who paired it, with
  its one printer, and the printer connector's settings are untouched.
- **It is given nothing to do, and it does nothing to the printer.** No start, no file, no
  stop. A print not yet started ends with "The print did not start, because the printer
  connector needs a restart to take PenguinSlicer's update.", and the printer reads, on the
  page, that the printer connector needs a restart, with a link to how to restart it. Its own
  screen says nothing of it: the code it runs has no words for this.
- **A print going at the printer goes on printing**, and its delivery job stays open.
- **It must be restarted.** Stopping it and starting it again fetches the new code; it then
  keeps its token, is given its printer's new id at its first sync, and sends work again; a
  print that ended meanwhile shows how it ended. **No pairing again** is needed on this path.

## A connector that was switched off

The connector's computer may be restarted, put to sleep, or switched off for a summer. Once
the connector is started again it reconnects and works, with no pairing again.

- **Its token has no end date.** The relay accepts a token by its signature and by the
  printer connector's record naming that pairing, however long the connector was silent.
  The one exception is a replacement of the relay's secret key while the connector was off
  for more than a week ([Replacing the relay's secret key](#replacing-the-relays-secret-key)):
  the connector is then refused, shows a new pairing code at once and keeps its printers;
  typing the new code under Add a printer connector pairs it again with its printers. Built,
  and tested with a connector off for a week, with and without a restart of the front
  server meanwhile.
- **While the connector is silent** the printer-status icon shows Not connected, the printer
  details say how long the printer connector has been offline
  ([How long a printer has been silent](#how-long-a-printer-has-been-silent)), and Send
  is disabled with a message that Send comes back when the printer connector is online again. The connector's
  first sync (its regular request to the relay, described below) puts all three back.
  Built: the relay already counts a connector not heard for two minutes as silent and
  refuses a send, saying for how many minutes.
- **A print that was running when the computer went off goes on at the printer**, which
  needs no connector to print. The connector keeps a **start note** on its own disk, a record
  of the print it is about to start or has started, so when it is started again it
  follows that print and does not start it a second time
  ([How a start is decided](#how-a-start-is-decided-so-that-a-print-is-never-started-twice)).
  Built.
- **Starting the connector is not PenguinSlicer's job.** At boot or after it stops, whoever
  runs that computer starts it, by hand as built. A connector that installs itself to start
  at boot is possible later work that nothing here depends on.

### What the connector keeps on its computer

Everything the connector keeps is in one folder, made beside the downloaded file and named
for the printer connector:

| What | Why it is there | How long |
|---|---|---|
| A settings file: PenguinSlicer's address, the connector id, the connector's token and its pairing, and for each printer its id, name, IP address, serial number, access code and model. Never a pairing code | Everything needed to reconnect after any time off, and the one place the three values of each printer are kept | A printer until it is removed in PenguinSlicer; the token until the printer connector is removed or paired again |
| The pairing code being offered | So that the run command offers the code it showed, and shows a new one when it runs out | Until the connector collects its token; each code lasts fifteen minutes |
| A lock held while the run command runs | So that the pair command, or a second run command, never writes the settings at the same moment | While the run command runs |
| For each printer, the start note: which print the connector was about to start, or has started, and has not yet seen settle | So that a restart can never lead to a second start | The minutes between a start command and the printer showing what became of it |
| For each printer, where it was last connected and when | So that a printer that moved to another IP address on the network can be followed | Until the printer is removed |
| The sliced file being delivered | It is fetched from the relay, then uploaded to the printer | The length of one delivery; anything left by a connector that stopped is removed when it next starts |
| Log files: every line the running connector shows on its screen and every line it notes beside it, each with its date and time, the pairing code it offers among them; readable only by the connector's own user. Never a printer message | So that what the connector said can be read after its window was closed, on a computer nobody was watching | Five files of two megabytes each, the oldest removed as a new one begins |
| The printer connector's code and the programs it needs, fetched by `uv` at each start, kept in `uv`'s own place on that computer | So that a start whose fetch fails runs the copy already there | Until `uv`'s own cleaning removes it |
| A one-word marker of the last run: running, or stopped on purpose. Never a secret | So that the next start reports whether the previous run was cut off ([Connector telemetry](#connector-telemetry)) | Rewritten at each start and stop |

The settings file is readable only by the connector's own user. It is not protected further:
the token and the printers' access codes are stored as plain text, with no use of the
operating system's keychain. Anyone who can read that file can act as that connector and can
talk to its printers; that is accepted, since such a person is already at a computer on
the printers' network.

## How the relay tells a connector to print

Because the connector opens no port, everything passes through one request, the **sync**.
The connector posts it to the relay, carrying the printer's latest status and the progress
of the delivery job it holds, if any. The relay's answer carries what the connector should
be doing: a delivery job to fetch, a cancel, or nothing. So one request does two things.
It brings the printer's information up, which the printer-status icon and the Send step
show, and it is the only moment at which the relay can hand the connector a delivery job.

The design problem is that these pull in opposite directions. A send should reach the
connector at once, which argues for syncing constantly; an idle printer should cost the
server almost nothing, which argues for syncing rarely.

### The rhythms

The answer is the **held wait**: while the printer is idle, the relay does not answer a
sync straight away. It holds its answer until a delivery job arrives for that connector, and
answers that instant; otherwise it answers after 55 seconds with nothing, and the connector
syncs again at once. 55 seconds is inside the 125 seconds that Cloudflare, and the five
minutes that Railway, allow a request to go without data. An idle connector therefore costs
about one request a minute, and a send still reaches it immediately.

How often the connector syncs depends on what the printer is doing:

| The printer is | The connector syncs | What that gives |
|---|---|---|
| Idle | Once for each held wait, and again at once when it is answered | A send reaches the connector immediately. The idle printer's information is at most about a minute old. About one request a minute |
| Taking a delivery job: fetching the file, uploading it to the printer, starting it | Each second | The Send step moves smoothly, and a cancel reaches the connector within a second |
| Printing, whoever started the print | Every 10 seconds | The percentage and the time left are at most 10 seconds old. Six requests a minute |
| Changing state: idle, printing, paused, failed, finished, offline | At once, whatever else is going on | The printer-status icon never waits to show a change |

The connector keeps the held sync on a thread of its own and goes on watching the printer.
When the printer's state changes while a sync is held, the connector posts a further sync
with the change, without waiting for the held one.

Taking a delivery job comes before printing. A delivery job can wait for a free printer
while someone else's print runs, and waits for proof that its print began after it is
started; in both the printer reads as printing, and the connector still syncs each second, so
a cancel still reaches it within a second.

**Built,** on both halves, tested on fake clocks, and run inside the front server on one
machine; held through Cloudflare and Railway since the shop's connector first reached the
hosted service on Sun 2026-12-06. Each sync says whether the connector wants it held, and only an idle
connector's is: a connector that never asks, as the first connectors built did (none is installed),
is answered at once and keeps its 5-second rhythm. Each answer says whether
the relay holds idle syncs, and the connector follows the rhythms above only with a relay
that says so; otherwise it keeps the 5-second rhythm
([Without the held wait](#without-the-held-wait)). It reads this from every answer, so a
connector whose relay stops saying so goes back to that rhythm at its next sync. A held sync
is answered at once when a
print is sent to one of its printers, when a printer is added to it or removed from it,
when it or its pairing is removed, when someone asks for a printer's three values, and when the relay is asked to
stop. The connector gives a held sync 75 seconds to be answered, the relay's 55 and twenty
more, before it counts it as failed.

**Nothing is held during a print.** The relay refuses a send to a printer that is
printing, whether PenguinSlicer sent the print or someone started it at the printer's own
screen, so it has nothing to tell that connector that cannot wait ten seconds.

**What the relay concludes from silence.** The relay can only notice that a connector has
gone by not hearing from it, and the two limits are set by the rhythms above.

| Rule | Its limit | What happens past it |
|---|---|---|
| A connector is online | Its last sync was within 2 minutes | The connector is offline: the printer-status icon shows Not connected, Send is disabled, and the relay notes the time of the connector's last sync ([How long a printer has been silent](#how-long-a-printer-has-been-silent)) |
| A running delivery job's progress report is fresh | The connector's last sync was within 40 seconds | The progress report is marked **stale**: its figures are shown as old, with the time they are from, and never as current. The wizard's guide says of such a print that it has gone quiet |

A healthy idle connector is never silent for much more than a minute, so two minutes means
it has missed two rounds. A printing connector syncs every 10 seconds, so 40 seconds means
it has missed four, and that is how long a connector that died during a print goes
unnoticed. Silence never ends a delivery job; what a user of the group can do about a
stale one is in [Stop following](#stop-following).

**A printer not yet heard from.** A paired connector from which the relay has had no sync
at all is neither online nor offline: the relay knows nothing of its printer. That is so
for a few seconds after pairing, and for the seconds after a restart of the front
server until each connector syncs again. The printer-status icon then shows a grey dot and
"…", and Send is off with one line saying that PenguinSlicer is waiting to hear from the
printer. If two minutes pass with no sync, the connector is offline.

**After a restart of the front server** every held sync closes at the same moment: the
relay asked to stop answers each one at once, saying that it is stopping. Each connector then
waits a random time of up to 10 seconds before it syncs again, so that they do not all
arrive together. During that wait it sends no sync but one: a change of the printer's
state is synced at once, as at any other time, and ends the wait, since a print that has
just started or ended is worth one early request.

**What it costs.** The front server spends one thread on every idle connector, and never
more than one: a connector has one held sync at a time, and a new one ends the earlier at
once, so a connector that posts again after a proxy cut its connection still holds one
thread. Set to 100
threads, it has room for about fifty idle connectors beside the pages that follow a slice
job or a print and users' short requests; the target for those pages is
[the front server's guide](../front/README.md)'s to state.
The held wait is plain HTTP and keeps nothing on the connection, so a small asynchronous
server can take over that one request later and hold thousands; that is decided when the
number of connectors calls for it.

**How a page follows a print.** A page follows a delivery job on a **progress stream**:
a connection the page opens and the relay keeps open, on which each progress report is
sent as it is made, and on which a page that connects late gets the latest progress
report at once. The relay hands the front server each new report as it is made, and the
front server keeps the page's stream. A stream holds
one of the front server's threads for as long as it is open, which for a print is
hours, so the front server limits how many streams one user may hold at once, slices
and prints together; the figure and what a page beyond it is told are in
[the front server's guide](../front/README.md).

### Without the held wait

A connector whose relay does not say that it holds idle syncs, and a connector that never asks
for it, as the first connectors built did, have no held wait. Such a connector syncs every 5 seconds when
nothing changes, at most once a second while a delivery job's progress is moving, and at
once when the printer changes state; the relay answers every sync immediately. A send
therefore reaches it within 5 seconds, and an idle connector costs twelve requests a minute.
A connector counts as online within 2 minutes, and a running delivery job's progress report
is stale after 40 seconds without the connector, as with the held wait.

### Retrying

Built, whatever the rhythm, and the same for every part of PenguinSlicer
([the design of Sun 2026-12-06](../docs/specs/2026-12-06-phase-4-after-first-use-design.md),
"Retrying: one policy"): when a request fails, the connector waits and tries again. The
first wait is one second; each wait after it is the one before times 1.414, so the waits
double every second failure: 1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16, 23, 32 and 45 seconds, then
a wait of 60 seconds, the ceiling, for as long as the request keeps failing. Each wait is
lengthened or shortened at random by up to a tenth, so that connectors that lost the relay
together do not return in step. A request that succeeds starts the waits again from one
second.

This holds for everything the connector asks of the front server: its syncs, its
acknowledgements of a delivery job's end, and its reports about itself, which never stop
trying while the connector runs, since nobody sits in front of it to try again; and its
fetch of the sliced file, its upload to the printer and its asks of the start gate, which
keep their own ends (three failed fetches or uploads, ten minutes without the front
server). A short wait never brings forward something that runs on its own rhythm: the
pairing offer stays at one every six seconds, and the sync of a relay that does not hold
stays at one every five seconds. Asking a healthy thing for news on a timer is not a
retry and does not change.

One request that keeps failing makes at most ten attempts in any minute, and the
connector's reports about itself, sent every ten seconds while they are taken, at most
eleven: inside every limit the relay sets on one connector, of which the lowest is twelve
requests a minute for those reports.

The connection to the printer is the printer library's own and reconnects by itself, from a
wait of one second doubling to two minutes, without end.

## The life of a delivery job

A delivery job runs from the send to the end of the print. Everything in this section is
built, except where a sentence says otherwise.

```mermaid
sequenceDiagram
    participant U as User's page
    participant R as Relay
    participant D as Connector
    participant P as Printer
    U->>R: send
    R-->>U: accepted, or refused with the reason
    D->>R: sync
    R-->>D: the delivery job
    D->>R: fetch the sliced file
    D->>P: upload the file
    D->>R: may I start?
    R-->>D: yes, once only
    D->>P: start command
    P-->>D: status documents until the print ends
    D->>R: sync with progress, until the end
    R-->>U: progress reports, until the end
```

### When a send is accepted

The relay accepts a send only when it can see that the print could start now. Nothing
queues: one printer takes one delivery job at a time, and a second send is refused, never
held. A send reaches the relay with the signed-in user and the user's **current group**
(the one group, of those the user belongs to, whose printer the user is using now),
both from the relay's caller; a request that is not signed in is answered by the caller
and never reaches the relay ([Security](#security)). Each refusal is an error report
whose sentence says what is in the way:

| What is in the way | What the user is told | Send again unchanged? |
|---|---|---|
| The send names a printer that was removed, or one the current Onshape group does not have, or names none while the Onshape group has several | That the printer was removed (and by whom), or is no longer in the Onshape group, or to reload the page to choose one | No |
| The user's current Onshape group has no printer | That no printer is paired | No |
| The printer's connector runs the code of before the release of several printers | That the printer connector needs a restart to take PenguinSlicer's update | No |
| The printer's model is not sent to, the plate was sliced for another printer type, or a model that prints only from a storage card reports none or a problem with it | Why, in a sentence ([Which printers are supported](#which-printers-are-supported)) | No |
| The sliced file is gone | That the sliced file has expired and the plate must be sliced again, with slicing again offered as the one action (the front server's refusal, before the relay is asked) | No |
| No connector has been heard yet, or none for more than two minutes | That the connector has not been heard from, and for how many minutes when that is known | Yes, once it is back |
| The connector cannot reach the printer | That the printer is off or unreachable | Yes |
| The printer is printing or has a paused print | Which file, and how far through when known | Yes, when it is free |
| The printer reports a state this version does not know | That its state is not understood; the raw value goes to the log | Yes |
| Another delivery job is already on its way | That a print is already being sent | Yes, when it has ended |
| Too many questions or sends in a short time | To wait a moment | Yes |

A printer is **free**, for a send, when it reports no print, or reports that its last
print ended, well or badly. A printer whose print finished is free at once: the printer
cannot tell whether a person has cleared the plate, so that is the user's check, and the
Send step's reminder says so ("Check that the plate is clear ... Send starts the print at
once").

The wizard does not wait for a refusal to say most of these: it reads the printer's
status and shows, in place of Send, that the printer is busy, offline, not heard from
yet or not paired, in its own words
([the wizard's guide](../wizard/README.md#when-send-is-not-offered)). The relay's refusal
is what a user reads when the printer's state changed between the page's last news and
the press.

A repeated send of the same sliced file by the same user, while its delivery job has not
ended, is answered with the delivery job already under way, so that a page that resends
after a lost answer follows the print it started; that answer is the recommendation of an
item still open to the owner
([A send repeated while its delivery job is live](#a-send-repeated-while-its-delivery-job-is-live)).

### The stages, what a user sees, and what can be cancelled

A delivery job passes through ten stages, in three groups. In the first group it
**waits**: for the connector to collect it, for the printer to answer, or for an earlier
start to settle. In the second the connector **takes the file**: it fetches the sliced
file, uploads it to the printer and starts it. In the third **the print** runs, or
waits for a person at the printer. A delivery job can be cancelled in every stage up to
the moment the relay allows the start, and in none after: before it sends the start
command, the connector asks the relay whether it may, and that question and its answer, the
**start gate**, are described under
[How a start is decided](#how-a-start-is-decided-so-that-a-print-is-never-started-twice). The waits have limits, after
which the delivery job ends without having started: 3 minutes for the connector to collect
it, and 10 minutes for the printer or for an earlier start. The fetch and the upload
are each tried three times. These figures are set out with their origins in
[How well it must do it](#how-well-it-must-do-it).

| Stage | What is happening | Cancel |
|---|---|---|
| Waiting for the connector | The delivery job is accepted and the connector has not collected it yet: at once while its idle sync is held, within 5 seconds without the held wait | Cancelled at once |
| Waiting for the printer | The connector has the delivery job but no recent, complete status document from the printer, which is off, unreachable or quiet | Yes |
| Waiting for an earlier print | The printer answers, but a start command sent for an earlier delivery job has not yet shown what became of it (see [How a start is decided](#how-a-start-is-decided-so-that-a-print-is-never-started-twice)) | Yes |
| Fetching the file | The connector fetches the sliced file from the relay and checks its length and checksum | Yes: the fetch stops between blocks |
| Uploading | The connector uploads the file to the printer, then checks the size the printer lists for it | Yes: the upload stops between blocks and the partial file is removed from the printer |
| Starting | The connector asks the relay whether it may start, sends the start command, and waits for the printer to show the print | Refused from the moment the relay says yes |
| Start not shown yet | The start command went a minute ago and the printer has the file but has not shown the print | No |
| Preparing | The printer has started the print and prepares it before its first layer: homing, changing filament, calibrating, cleaning the nozzle, levelling the bed, in whatever order and with whichever steps the print's own instructions ask for. The progress report names the printer's step in its own words, with layer of total layers and minutes left from the first step on | No: as Printing |
| Printing | What the printer's status documents say once it prints the layers: percent, layer of total layers, minutes left, and what it is doing when it stops between layers (a filament change, say) | No: a running print is stopped, from PenguinSlicer or at the printer's screen ([Cancelling](#cancelling)) |
| Waiting for a person | The print is under way but the printer waits for someone: paused, door open, filament run out, a fault. The progress report quotes the printer's own words for the fault with its code, and says to fix the error on the printer's screen and resume the print there, or to stop the print. It shows no expected finish. It is never an end: when the print resumes, the stage is Preparing or Printing again | No: as Printing |

**Preparing or printing comes from the printer's step, never from its main state.** The H2S
reports one main state, "running", from a second after the start to the end, through about
six minutes of preparation and then the layers alike; only the number of the step it is on
tells the two apart. Each step the printer can report has a class in the relay's table:
preparing, printing or waiting for a person. The delivery job is preparing from the start
until the printer reports the step "printing" (or, for a printer that names no steps, its
first layer), and printing from then to the end, even when the printer stops between layers
to change filament. The steps and their order are not fixed: they come from the print file's
own start instructions, so they change with the filament, the printer's profile and the
print, and nothing reads an order from them. The H2S reports no heating step at all: it
heats inside its other steps.

The Send step shows these on the print card's track (Sending, Starting, Preparing, Printing, Done), with
percent, layer of total, time left and the expected finish; the printer-status icon shows
the same state on every step and to every user of the group. Which stage shows under
which word of the track, how the three waits are shown, and how each stage is worded on
the panel are [the wizard's guide](../wizard/README.md)'s to say. The fraction for the whole
delivery job gives the stages before the print its first tenth and the print the rest,
which is a convention and not a measurement; it is left out whenever it cannot be known,
and a figure the printer reports going backwards is passed on as reported, never
smoothed. While the file is uploaded, every user of the group also sees the share of it
that has reached the printer, as the connector counts the bytes it has sent, so that the icon
reads "Sending 40%"; before the upload begins and once it has ended there is no such figure,
and nothing guesses how long the rest of the upload, or the print, will take before the
printer itself says.

**Only this print's figures.** At the start of a print the printer still reports what the
previous print left: its layer, layer count, percent and minutes (seen on the H2S for its
first second, before it moves on). So the relay notes the first figures it reads once the
start is allowed, and shows the figures once the printer reports a step of this print's
preparation, or, failing that, once the percent has risen above zero and changed, or the
layer is at least 1, below the layer count and changed; until then each reads "not known
yet". A step of the preparation is enough because the print file sets its own figures (0
percent and the whole estimated time) at its very head, before the instructions that name
the steps. From then on every figure is shown as the printer sends it, 0 included: on the
H2S's first print, 0 of 74 layers and 18 minutes from the first step, six minutes before the
percent moved. The printer's percent is the slicer's estimate of the time behind it, the
preparation included (27 percent at layer 0 on that print), so it is not shown as the
print's progress while the printer prepares. A stage is ticked only once the printer
has shown this print in it, and a stage the relay's table does not know shows no words and
goes to the log. What the printer's report means (its stages, which of its fields carries the
fault, which levels of a health message are serious, which figures are this print's) is read
from Orca's source and is believed until the printer's own messages in the log have shown it,
so each reading is a table in the relay that a reading of the log corrects, never code in
the connector. These marks are kept with the delivery job, so a restart of the server loses
none.

A delivery job that runs its course ends in one of four ways. **Done**: the printer reported the print
finished. **Stopped**: the print ended with the printer's sign of a stop at its screen
(one of the two codes the printer's own tables word as a cancelling); a stop is told as a
stop, never as a failure, the printer reads free afterwards, and the record of it keeps
the form of a cancel, so a server of the previous version that reads it during a deploy
reads a cancel and refuses no group. A stop at the H2S's screen was seen on Saturday
5 December 2026: the printer first reported the print failed with no code, and the
cancelling code came about five seconds later. So when the printer reports a print ended
badly with no sign yet of a stop, the relay waits up to fifteen seconds for that sign
before it decides how the print ended; meanwhile the print card goes on showing what it
showed. The codes are a table the relay holds, corrected from the log if the printer shows
otherwise. **Failed**: it ended
without a finished print, with an error report that says which of many things happened
(never collected, never started, the printer refused the start, the file could not be
sent, which may mean the printer's storage is full, the print failed, the print ended
while the printer was waiting for someone, or the outcome is unknown). A print that ended
while the printer waited for someone with a fault, and with no sign of a stop, is told so
in words that say neither "stopped" nor "failed". When the printer itself reported the print failed with a fault, the report also
carries that fault: its code, written as the printer's screen writes it, and the printer's
own words for it where the relay's tables hold them. Where experience shows the printer's
words mislead, the relay adds a short note of PenguinSlicer's own beside them, kept apart
from the printer's words and dated when it was seen: the H2S said its toolhead camera was
dirty when in fact a part was still on the plate, so that code carries the note that it
can also mean something is still on the plate. No sentence names a print by the name
the printer gives it unless PenguinSlicer sent it. Printer
delivery says nothing there that it does not know: it has no list of what to check for
each fault, so it never guesses one. **Cancelled**: the user cancelled it and it was never
started. A delivery job nobody can hear any more past the start gate has two endings of
its own, **stopped following** and **given up**, whose outcome is not known; they are
described under [Stop following](#stop-following).

### Cancelling

A delivery job can be cancelled at any point before the printer is told to start it, and
at no point after. Before the connector has collected it, the cancel is immediate. Once the
connector holds it, the cancel is marked and the connector learns of it at its next sync (within
a second), stops the fetch or the upload, removes a partly uploaded file from
the printer, and confirms; only then is the delivery job reported as cancelled, because
the progress report's contract says "cancelled" only after the work has stopped. The user
sees that sending was cancelled, that nothing will print, and that the sliced plate is
still there to send again.

**A cancel always wins against a connector that cannot be reached.** The connector starts a
print only after asking the relay, and the relay says yes only to a delivery job that is
not cancelled. So a connector that has lost the relay cannot start the file, and learns of
the cancel when it returns. A cancel the connector never answers ends as cancelled 15
minutes after the connector collected the delivery job.

From the moment the relay says yes, a cancel is refused, and the refusal is exact about
what is known. Until the connector reports that the start command went, the user is told
that the printer connector may already have told the printer to start it: stop the print, from
PenguinSlicer or on the printer's screen, if it starts, otherwise send it again once PenguinSlicer
shows how the print ended. After that, the
user is told that the start command has already been sent to the printer, so it can no
longer be cancelled from here. Neither sentence claims that the print started.

Any user of the group may cancel a send, whoever sent it, and every user of the group sees
the same print card for it.

**Stopping a print from PenguinSlicer.** Once a print's start has been allowed, a cancel
gives way to a stop: any user of the group may ask to stop the print the printer is
running, whoever sent it and wherever it was started, and the page asks first, since a
stop cannot be undone. Pausing a print is not offered; it is done at the printer's screen,
as a stop still can be. The
relay writes the request down before it answers, with who asked and when, so that a deploy
or a restart loses nothing. Two users pressing at once make one request. The relay hands the
request to the connector at each check-in, and only to a connector that says it can act on
it; the connector tells the printer once, and says so at each check-in after. If the
connector has not said so within a minute of the asking (it was off, it restarted, or the
printer did not answer), the page says the print could not be stopped from here and to stop
it at the printer's screen. The printer answers the message that asks it to stop, and the
connector passes that answer on to the relay at once, judging nothing itself: if the
printer refuses, the page says so straight away, with the printer's reason kept in the log,
and that the print can be stopped on the printer's screen. If the printer neither refuses
nor stops, and is still printing thirty seconds after it was told, the page says the
printer did not stop. Either way the user may ask again. A print
that ends after the printer was told ends as stopped by the user who asked, and the printer
then reads free; once the printer has been found not to stop, the request no longer counts,
so a print that fails later ends as failed with the printer's fault, and one stopped at the
printer's screen ends as stopped at the printer. A print begun again at the printer's screen
from a file PenguinSlicer sent earlier is stopped like any print begun there; a print that finishes first ends as finished, and the request is dropped.
Each step is a line in the log with the user. Whether the H2S ends a stopped print in its
failed state or simply goes idle is not yet seen; both end the print as stopped. The
connector tells the printer only when it is watching the very print the stop was asked
for, so a stop never reaches a print begun after it. One window remains: a print begun at
the printer's screen between the connector's last look and the printer reading the stop
would be stopped, since the printer's stop names no print. The form of the message matters:
on 5 December 2026 the H2S refused the printer library's short form of it, while every
command it took carried a number naming the command. The connector now sends the form
Orca Slicer sends, with such a number. That the H2S stops on it is believed until a stop
from the page is seen to work; it is one message in one place of the connector.

### What the printer's status documents mean

The printer reports its state in status documents, small messages it sends whenever
something changes. **The connector reads one thing in them: the printer's main state**,
for its own rules (whether a print is going when a delivery job arrives, what became of
its start command, and whether the printer is free). One table in the connector sorts
each known main state into one of six classes: going, paused, ended well, ended badly, no
print, and unrecognised. Nothing else moves the class: an idle printer is idle whatever
stage code or fault it still shows, and a paused print is paused whatever paused it. What
the stage is called, whether a print waits for a person, what a fault weighs and every
word about the printer are meaning, and the relay holds the meaning, reading it from the
printer's report below; that way a wrong reading of the printer is corrected on the
server alone, with no connector to change.

The connector also passes on, at each word to the relay, everything the printer has reported
since the connector last connected to it, merged from its messages as the printer sent
them, so that the relay can read in it what the connector does not. The connector keeps
that merge itself, because the printer library's own loses the list of material units
when a message carries only part of it. A report larger than 48 kilobytes, which no
printer is yet known to send, is cut to a fixed list of the fields that matter, and the
cut is reported to the server.

A value the table does not know is never guessed at. An unknown main state refuses every
send and never ends a print that is being followed: the progress report keeps its last
figures, is marked stale, and names the value for the log. No sentence built from the
printer's figures ever shows a figure that is missing.

**Only evidence ends a delivery job; silence never does.** A delivery job reaches its end
on the printer's own status document saying that the print ended (finished, or
failed, which is also how a stop is believed to show), on two minutes of status documents showing the
print no longer under way without a finish (a finish that names no file is the print's own, once it
was seen going and no other print was seen since), on the connector's word that it was never
started, or because the relay never gave permission to start before its deadline. A link
or a printer that seems down and then recovers gives a stale progress report and a
delivery job still in progress, which goes on from the first status document that comes
back. The single exception is in [Stop following](#stop-following).

### What the printer can do now, how its last print ended, and a message on its screen

Built on Tuesday 8 December 2026 from
[the design of the last print and the printer's state](../docs/specs/2026-12-07-last-print-and-printer-state-design.md),
against fakes and the simulated printer, not yet seen at the H2S.

**The printer's state says only what the printer can do now.** With no print going, the
printer is free, however its last print ended. There is no longer a "failed" state for an
idle printer. The reason is what the H2S was seen to do in the hosted log of Saturday 5 to
Sunday 6 December 2026: after a print stopped from the page, the printer reported "failed" for
about 18 hours and 44 minutes, until the next print, which it took straight from that state;
a user took the red word to mean the printer could not be used. After a print that finished,
"finished" stood the same way.

**How the last print ended is kept apart, as the last ending**, the same for every user of
the group, whoever started the print. The relay takes it from the latest of three sources:
a delivery job of PenguinSlicer's that ended as a print (finished, failed, stopped, or no
longer followed; a cancel before the start, and a send that failed before the print, are no
print); a print someone started on the printer's screen, which the relay saw going and saw
end, read by the same rules as a delivery job's, a print no longer followed keeping its
sender; and, when the relay knows neither, the printer's word alone: a "failed" state with a
cancelling code is a stop, with another code a failure with that fault, with none a failure
with no reason. A "finished" state alone tells nothing. The cancelling code and the fault are
looked for in two of the printer's fields, the error of the print and then the reason it
failed, because the first clears after the end while the second keeps the code until the next
print; so a stop is told as a stop even when it is read late or after a restart.

The last ending is written into the printer's record, once for each print, so it
survives a restart of the server and two servers at once during a deploy write it once.
Removing the printer removes it. A record written before this change has none: the printer details then
show nothing of the last print until the next one ends, or the printer's word alone.

**When it ended.** The printer reports no time for a print's end. The relay keeps two
moments: when it first read the end, and the last moment it heard the print still going.
When the two are at most 40 seconds apart the time is exact; further apart it is a span;
with the second not known (the relay restarted while the printer was silent) it is a bound,
"before" a time. The second moment is kept in the relay's memory only, so a restart makes an
ending quieter, never louder: only an exact time can be news to a user, which the page decides.

**A message on the printer's screen.** A serious health report (level 1 or 2) that has stood
for at least 30 seconds while no print is going is a printer notice: the page shows it as a
caution, and Send stays on. The 30 seconds hide short prompts, such as one seen for 10 seconds
during a filament change on Sunday 6 December. A less serious report never counts: one of
level 3 stood all day on the real printer while it printed normally. Nothing of a notice is
written down; after a restart its 30 seconds count again.

**What the log keeps.** A line for each ending written, with how it was read and everything
the printer reported at that moment, and a line when a notice comes and when it goes. So what
a user was shown can be read from the log, and the readings still believed are settled there:
a print that fails by itself has never been seen at the real printer, and every reading of a
notice is believed. Four scenarios of the simulated printer play these cases; two are written
by hand from the hosted log's values and are to be cut from the log at its next reading.

## How a start is decided, so that a print is never started twice

Starting a print is the one thing printer delivery does that cannot be undone, and the
worst thing it could do is start one twice: a second start on top of a running print, or
a print that begins hours later when nobody expects it. Everything that could cause that
is ordinary: a connector that restarts just after sending the start command, a relay that
restarts, a link that drops with the answer in flight, a printer that is slow to show the
print, a user who presses Send again. The design is one set of rules for the moment of
starting. All of it is built.

**The start gate.** Before it sends the start command, the connector asks the relay whether
it may. The relay's answer, the start gate (below, the gate), is yes at most once
for each delivery job, never for a cancelled one, and never after the deadline for
reaching it (15 minutes from collection) has passed. The yes goes to one running copy of
the connector and to no other, so a second connector with a copied settings file cannot also
start the file. The yes is written to the delivery job's
record in the state bucket before it is answered, so that it survives a restart of the
front server; a store that does not take the write gives no yes.

**A whole, fresh picture.** The printer may send only the fields that changed, so the
connector keeps a merged **picture** of the printer. A picture is whole once a status
document carrying the main state has arrived since the connector last connected to the
printer, and fresh while the last status document is at most 15 seconds old, time in which
the computer slept included. A picture
that is not whole and fresh says nothing about whether a print is going on; the connector
asks the printer for a complete status document every 10 seconds and waits.

**Before the gate, the connector waits; after it, it does not.** The connector waits for a free
printer on a whole, fresh picture when the delivery job arrives and again after the
upload. Both waits are before the gate, so a delivery job that is waiting can always be
cancelled. Only then does it ask the gate. On a yes it looks once more, without waiting:
on a free printer it sends the start command, once; otherwise it sends nothing, removes
the file from the printer and reports that the print was not started, which is true. A
start command is never sent on an old or partial picture, on a yes from before the computer
slept, on a picture that shows a print going on, or twice: a start command that fails on its way is not sent again, and the
printer's status documents decide what became of it.

**After the start command, the printer is held.** The connector sends that printer no other
start command until the evidence settles what became of the first:

- the print is **seen going**: a whole, fresh picture names the file under a going or
  paused state. The delivery job is followed to its end;
- or five minutes of whole, fresh pictures show no print of that file. The delivery job
  ends, saying the printer did not show the print as started (or that it is printing
  another file, named), and the remedy says to look at the printer first, because the
  part may be printing;
- or a proven end of that print (below).

Only time during which the connector actually watched the printer is counted. Time the
printer was unreachable or quiet does not count, and neither does time nobody was
looking. A printer slow to show the print gets, after one minute, the stage "start not
shown yet". A delivery job that arrives while an earlier start still holds the printer
waits for it, cancellable, for up to 10 minutes.

**The start note makes the hold outlive the connector.** Before it sends a start command the
connector writes the start note on its own disk (which printer, which delivery job, which
file), and removes it when the evidence settles the hold; a connector that starts and finds
a note, even one it cannot read, holds the printer until the evidence settles it. A note
that cannot be written means no start command, and the delivery job ends unstarted.

**The relay makes the hold outlive the connector's disk.** With every delivery job it hands
out, the relay names the last start it allowed for that printer and how long ago, and a
connector that has no note rebuilds the hold from that. A connector that died between the
gate's yes and the command cannot know whether the command went; it never claims that it
did, and the user goes on being told that the command may have been sent.

**The relay's word that a print ended counts once its start is five minutes old.** When the
relay followed the last print to its end it says so, and a restarted connector then holds
nothing for it. For a younger start that word is not enough: the end may have been left over
from the print before. So when a print ends within five minutes of its start and the
connector was restarted since, the next print waits for the rest of the five minutes, in the
stage "waiting for an earlier print", and can be cancelled.

**An end counts only if it is the end of this print.** A printer that has just been sent
a start command may, for a moment, still show the previous print's "finished" with the
new file's name already on it. Taking that for the new print's end would report a print
done that has not begun. So an end naming the file counts only when the print was seen
going first; or when the command is at least two minutes old and the printer's main state
was seen to change after it; or, for a connector that could not watch continuously (it was
restarted, or lost the printer for two minutes), once the command is five minutes old.
Otherwise it is treated as "not showing the print yet".

**What the user gains and what it costs.** No sequence of restarts, dropped links, slow
printers, repeated sends and cancels that the tests can produce starts a file twice or
starts one over a running print. The cost is that after anything uncertain the printer
may be unavailable to PenguinSlicer for up to five minutes of watched time while the
connector waits for the evidence, and a user who sends during that time waits or is told why
not.

### Two limits that wait for the real printer

Both timed rules decide something the printer's status documents do not show, and each
fails in one case that only the real H2S can rule in or out.

1. **A connector that could not watch may take a left-over end for this print's end.** If
   the printer keeps the previous print's "finished" under the new file's name for longer
   than five minutes and only then starts the file, a connector restarted just after the
   start command reports the delivery job done for a print that has not begun, the
   printer counts as free, and a second send would send a second start command while the
   first is pending.
2. **A printer slower than five minutes to show a print it accepted is taken not to have
   started it.** The delivery job ends saying the print was not shown as started, the
   printer counts as free, and a second send would send a second start command while the
   first is pending.

If the H2S shows a print within seconds and drops the previous end at once, neither can
happen at these settings. Whether it does is to be learned at the session at the H2S,
and what would replace the timed rules if it does not is under
[The two timed limits on a start](#the-two-timed-limits-on-a-start).

## When the connector, the relay or the printer goes away

The rule in every case: a print that has started goes on at the printer, which needs
neither half; nothing is started that the user cannot see; and the user is told what is
known and no more.

A delivery job does not depend on any page. If the user closes the page, the delivery
job and the print go on, and any user of the group sees it on the printer-status icon.
A page that connects late, or comes back, gets the latest progress report at once and
does not wait for the next change. Both are built.

The table says what happens when the printer, the connector or the link between them goes
away, before the start gate and after the start; the relay and the front server follow
it.

| What went away | Before the start gate | After the start |
|---|---|---|
| **The printer** (off, unplugged, off the network) | The delivery job waits, cancellable, showing that it is waiting for the printer; after 10 minutes it ends, never started | The progress report is marked stale at once when the printer is unreachable, or after 60 seconds of a silent printer. The delivery job goes on from the first status document that comes back. If the printer comes back idle, the progress report is marked stale at once, its figures being from before, and two minutes of that end the delivery job saying the print is no longer under way |
| **The connector** (crashed, computer asleep or off) | The delivery job is not started. It fails 3 minutes after the send if never collected, or 15 minutes after collection if the connector never asked to start; a cancel wins | The print goes on. The progress report is stale after 40 seconds, and the printer-status icon reads Not connected after 2 minutes. A restarted connector finds its start note, sees the print in the printer's status documents and follows it; it never starts it again |
| **The link between them** | The same as the connector going away: the connector cannot start without the relay's yes | The same; whatever the connector could not report it sends again until the relay has it |

**The front server restarts.** Before the start gate, the connector's next
sync is accepted and receives the delivery job from its record in the state bucket, and
the connector fetches the sliced file through the front server as before. After the start,
the print goes on; the printer-status icon shows a grey dot and "…", and a print card
that was showing keeps its last figures, until the connector's next sync brings the status
and the progress back, within 10 seconds plus the connector's short random wait. If the
restart fell between the gate's yes and the connector's word that the command went, the
record still says the start was allowed, and it is never allowed again. A print whose
start command the connector had said was sent, and which the printer had not shown yet, is
given the printer's five minutes to show it before the relay takes it as vanished, since
the record cannot say whether the printer had shown it; in those five minutes the previous
print's end, shown with this print's name already on it, is not taken for this print's. Across such a restart the limits
of 3 minutes to be collected and 15 minutes to the start gate run on, from the times in
the delivery job's record, and the day of staleness starts again; that is the
recommendation of an item still open to the owner
([A delivery job's deadlines across a restart](#a-delivery-jobs-deadlines-across-a-restart)).

That restart is the reason for the delivery job's record
([What the relay keeps, and where](#what-the-relay-keeps-and-where)).

**A deploy** is a planned restart of the front server, and the project is deployed
continuously, so it must interrupt no user. The relay, asked to stop, closes
its progress streams and answers its held syncs with nothing, so that pages and connectors
reconnect to the front server that replaces it. The connector waits and tries again whenever
the relay does not answer: its syncs for as long as it takes, the start gate and the fetch
of the sliced file for up to ten minutes. An installed connector may be much older than the
relay, so a change to the relay may add to what it sends a connector and may never remove or
change what an installed connector relies on. What is built is that each side tells the
other, with every request and every answer, which of the newer things it can do, and uses
one only when the other has named it; no connector is refused for the code it runs, and a
connector that names fewer than the relay is called out of date in the printer details
([Connector versions](#connector-versions)).

Built, and tested in two ways. In printer delivery's own tests, with the connector's real
code, a restart of the front server is played by stopping the relay and making a new one
on the same records, as a restart of the front server does: that is done before each of
the forty-odd requests the connector makes during one delivery job, from the moment it is
sent, through the wait for the printer, the fetch, the upload and the start, to the end of
the print; and again with the stopping relay answering one more request before its
replacement takes over; and with a replacement that answers nothing for a minute and a
half. Each time the print is started once and runs to its end, the delivery job ends as
done with every moment in its record, and a page that was following it is told to
reconnect and follows it again to its end. The same deploys are run again with a connector
that lists none of the relay's newer abilities, as a connector started before the relay's
deploy does. The result is the same, and the printer details call that connector out of date
throughout. At a replacement of the relay's secret key, that connector is given a new token
like any other. In the joined suite, on
one machine against the simulated printer, the real front server is stopped and started
again while a print runs, and the print goes on. The faults on the link between
the connector and the relay (a timeout, a reset, a proxy's page, a duplicate, a broken
download and the rest) are run through the same relay, with deploys among them.

**Stopping the connector** on purpose ends its waits at once. A delivery job it was taking
is left unstarted by that run, a partial upload is removed, and the next run takes the
delivery job up from what the relay and the printer say.

### Stop following

A delivery job past the start gate cannot be cancelled and cannot be ended by silence.
If the connector's computer dies during a ten-hour print, the delivery job would otherwise
hold the printer in PenguinSlicer's eyes until someone revived that computer. **Stop
following** is the way out: any user of the group gives up a delivery job that nobody
can hear.

- It is accepted from any user of the group, as cancelling and following a delivery job
  are: a delivery job is its group's, and there are no permissions inside a group. A
  request from a user of another group is answered as one for a print the server does not
  know.
- It is offered only for a delivery job past the start gate whose progress report is
  stale.
- The delivery job ends as **stopped following**, never as failed, with one honest
  sentence: contact was lost after the print was handed over to be started; the print may
  be running, finished or never started; check the printer.
- It frees the printer for the next send, once the connector is back and the printer is
  free.
- It is refused while the printer still reports the print (only the printer can stop it),
  while the printer answers but has not shown the print yet (the connector is still watching
  for it), and before the gate (cancel instead).
- It does not lift the connector's hold on the printer. Within 30 seconds the connector learns
  that the relay has let go and will take the next delivery job, but that delivery job
  still waits, cancellable, until the evidence settles the earlier start.
- The relay does the same by itself after a day (24 hours) of unbroken staleness past
  the gate, so that no delivery job lives for ever. This is the one place where time
  ends a delivery job: it ends as **given up**, and its sentence says that the outcome is
  unknown, never that the print failed. Any fresh progress report in between starts the
  day again.

So a stale print holds the printer for the whole group until the connector reports
again, a user of the group stops following it, or the relay gives the print up after its
day without word.

The relay reports these two endings apart from a failure at the printer, so that the
printer-status icon and the printer details say that how the print ended is not known and
never that it failed. That is the recommendation of an item the wizard's guide holds open
to the owner
([What the wizard's guide asks of printer delivery](#what-the-wizards-guide-asks-of-printer-delivery)).

Built, with the stale limit of 40 seconds and the check of the group: a user of another
group is told, as for a print the server does not know, that there is no such delivery
job.

## A printer that cannot be connected to: the connector's half

[The design](../docs/specs/2026-12-07-printer-unreachable-design.md) says what a user reads
when PenguinSlicer cannot connect to a printer, and
[its reference](../docs/specs/2026-12-07-printer-unreachable-reference.md) how it works. This
section is the connector's half: what it observes, how it decides the case, how it finds a
printer whose IP address changed, and how it takes a new access code or IP address entered on
the page. The relay's half, which keeps the outage's facts and carries a change to the
connector, is described with the relay. Built against fakes and the simulated printer; not yet
seen at the H2S.

**What the connector observes.** When a try to reach the printer fails, the connector looks
at the network on a thread of its own, so that it goes on talking to PenguinSlicer meanwhile.
It opens the printer's two ports, asks the computer's own tools for a ping, for which
hardware address answers at the printer's IP address, for the computer's own IP address and
the size of its network, and for the router, and compares them with what it read the last
time the printer was connected. It looks at the first failed try, when the reason a try fails
changes, and every 10 minutes while the outage lasts. Each computer's tools print differently:
the connector reads them through one table for Windows, macOS and Linux, every row of it
believed until someone records the tools' real output on each system, which then changes the
table and not the program. A stale entry in the computer's table of neighbours, which outlives
a printer that was turned off, is never read as the printer answering.

**The case.** From its last try and its last look, never an earlier one, the connector
decides which of the design's eight cases holds, in the design's order, the first that holds
deciding. A case whose observation could not be read does not hold. A printer that rejected
the access code and then stopped responding is "nothing responds", with the rejection kept,
so that the page can say both.

**The time of the last connection survives a restart.** The connector keeps a small file
beside its settings with the time a message from the printer last arrived and what the
computer read of the network then, written at each working connection and at most once a
minute after. Pairing writes it too, when the printer answers. After a restart during an
outage, the page can still say when the printer was last connected. A connector whose
settings folder was written by an earlier version has no such file until the printer next
connects. The file stays on the computer: hardware addresses never leave it, only a digest
that shows whether one changed.

**Finding a printer whose IP address changed.** While the case is one where the printer may
have moved, the connector searches the network its own computer is on: it opens the printer's
status port at each address, 50 at a time and 1 second each, reads the certificate where one
opens, and compares the serial number in it with the printer's. It sends nothing else,
no login and no access code. A network of 254 addresses takes about 6 seconds; one of more
than 1,022 addresses is not searched, nor a network outside the private ranges that homes,
schools and offices use (a computer given a public IP address would otherwise open a port at
other people's addresses). It searches 1, 2, 5 and 10 minutes into the outage and
then every 30 minutes, because a printer that is still starting has its port closed. A search
that falls due while the case is one where the printer cannot have moved waits, and runs once
as soon as the case becomes one where it may have. It also listens for the printer's
announcement while an outage lasts. An announcement alone moves nothing, since anyone can send
one: the connector checks the serial number at the announced address first. When it finds the
printer elsewhere, it writes the new address to its settings, connects there with the
access code it has, says so on its screen and tells PenguinSlicer, which shows it in the
printer details for 24 hours. A device with another serial number is never followed; it is
noted in the log and shown to nobody.

**The serial check on every connection that sends the access code.** Before the connector
sends the access code, on either of the printer's ports, it reads the serial number in the
device's certificate and goes on only when it is that printer's. A second printer or a
device that took the printer's address never receives the access code. The check demands the
serial number and nothing more, so it cannot lock out a real printer; the issuer and a digest
of the key are logged at every connection so that a stricter check can be designed from the
record, the issuer with any serial number in it cut to its last four characters, since a
printer's whole serial number never leaves the connector in a line of its own. The connection check that pairing and the status command run makes the same check,
and a serial number typed wrong at pairing is now said as such.

**Its model.** The connector asks the printer its model at each connection and passes it on,
with the name the printer announces, so that the printer's name stays the same across a
restart of the server. How the printer answers is believed until it is seen at the H2S.

**A new access code or IP address from the page.** The relay hands the connector a change in
its answer to a sync. The connector takes it at once and, from that moment, replaces the new
access code in everything it writes or sends: its screen, its log file, its reports and the
printer's messages it passes on. It tries an IP address at once, for up to 15 seconds, and
keeps it only when the serial check passes there. It tries an access code at once on a
connection of its own, whether or not the printer is connected; when the printer accepts it,
the connector writes it to its settings and connects again with it, with no restart. When the
printer rejects it, nothing changes. When the printer does not respond, the connector keeps
the new access code in its memory until it stops, and tries it as soon as the printer
responds. A wrong value never replaces one that works. Each value's result goes back to
PenguinSlicer in the next sync, at once. A change for another printer than the connector's is
not tried at all. The connector says on every request that it can take a change and each of
the two values, so that a relay can tell a connector of before, which cannot.

**What is logged.** Each look at the network, each certificate of a working connection, each
following, each address that failed the serial check, and each change taken and each result
are reports in the connector's telemetry, never with the access code in them.

**What is not settled.** Everything the tools print on each system, whether the printer's
certificate names its serial number on every model, how the printer tells its model, whether
its announcement is heard at all, how long it takes to start, and how a managed network takes
a search are believed until seen. A port that is silent cannot be made on one machine's
loopback, so the simulated printer stands for a silent printer with ports that refuse; the
fakes of the fast suite play silence.

## What the relay keeps, and where

### Records in a store the front server supplies

**Built.** The relay is an object the front server runs inside its own process, with
everything below written to and read back from the store it is given, and with an answer
for each of the page's printer requests in the very shape the page's contract gives.
Printer delivery's own tests run it on a store in memory and on a folder, and behind the
stand-in caller, which keeps its records in a folder; the front server runs it on its
state bucket, which on one machine is a folder, and the joined suite runs that front
server against the simulated printer.

The relay does not choose where its records live. Its caller hands it a store: hosted,
the state bucket (an object store at Cloudflare R2, which the front server alone can
write); on one machine, a folder. The relay stays ignorant of buckets and credentials,
and can be tested with a store that is a plain folder or a fake.

**The delivery job's record**, one for each delivery job, holds what must not be lost:

- which group and which connector it is for, and which sliced file it uses (which is how the
  front server knows when a sliced file's last print ended);
- who sent it (the user's Onshape display name) and a one-line description of the plate,
  such as "8 instances of Gusset Plate", since the file's generated name means nothing to
  a user;
- how far it has got in the ways that matter after a restart: waiting, collected, cancel
  asked, **whether the start was allowed**, ended;
- how it ended and when, and for a failed print the layer at which it stopped;
- the number of its format, so that a record written by the previous version of the front
  server is read by the next.

The record is written only when one of these changes, a handful of writes for each
delivery job. It also holds the times at which the delivery job was sent and collected,
and the three minutes to be collected and the fifteen to the start count from them across
a restart; that is the recommendation of an item still open to the owner
([A delivery job's deadlines across a restart](#a-delivery-jobs-deadlines-across-a-restart)).

Each moment is written before the request that brought it is answered. The yes of the
start gate and a cancel are written before anything else happens, so that a store that
cannot be written gives no yes and cancels nothing; a send whose record cannot be written
sends nothing, and the page is told the server's store could not be reached. The moments
a connector's request brings (collected, the start command sent, the end of a print it
reports) and the end a Stop following makes are written before that request is answered:
when the store refuses the write, the connector is told the store is unavailable and asks
again after its wait, and the page is told the store could not be reached and asks again
quietly; the repeat writes the moment and is answered as the first would have been. A
cancel's end follows its cancel mark, which is already written, so a restart ends the
delivery job cancelled from the mark. The moments no request brings (a deadline passed, a
day without word from the printer) are written as they happen; any moment the store
refused is written again every five seconds until it is taken. A request that the store
could not serve has changed nothing, and is not counted toward the user's limits on the
rate of requests. When a delivery job's record has gone from the store (removed by
another front server process a day after it ended), the relay forgets the delivery job
and a page following it is told to reopen its stream, which then finds the delivery job
unknown. The request whose write found the record gone is answered as one the store could
not serve, never as if its write had been made; the printer is then free for a new send.
When the front server is replaced at a deploy, the old process
and the new one may both answer for a moment; each writes a record only over the version
it last read, so only one of them can give the start gate's yes, and neither gives it
once a cancel asked through the other one has been written
([Two relays at once](#two-relays-at-once)).

After a restart the relay reads a group's records the first time it needs them, and its
own first round, within seconds of the start, reads every group's, so that a record past
its day and a pairing whose connector never collected its token are removed even in a group
nobody opens again; a round that cannot read the store tries again at the next. A
delivery job that had not ended goes on: one still waiting is handed to the connector at its
next sync, one printing is followed again from the connector's next report, and its progress
reports go on counting from the last one written. A record written by a newer version, or
one that cannot be read, is refused with a line in the log, and the request that needed
it is answered as when the store cannot be reached, which the page tries again quietly.

The group in the record is what every request that names a delivery job is checked
against ([Stop following](#stop-following)).

Four of these serve the wizard, whose [guide](../wizard/README.md) requires them, and
the relay gives each:

- **Who sent it.** The wizard says who sent a print, with "(you)" for the user's own, in
  the printer details and on the card the Send step shows when the printer is busy; the
  relay's answer about the printer names the sender of the print going on and of the
  last print, and says which is the asking user's own.
- **What it is.** The same places say what is printing in words, from the plate's
  one-line description, which the front server writes from the plate configuration and
  hands the relay with the send. That the front server writes it is the recommendation of
  an item the wizard's guide holds open to the owner
  ([What the wizard's guide asks of printer delivery](#what-the-wizards-guide-asks-of-printer-delivery)).
- **How the last print ended, and when**, and for a failed print at which layer it
  stopped: the relay's answer about the printer carries the last print of the group that
  ended within the day. A last print belongs to the pairing it was sent under: once the
  printer connector is paired again, the relay names no print of the earlier pairing.
- **Finding one's own work after a refresh.** A page that has lost its state asks for
  its user's live delivery job and its user's last print (under the pairing that holds
  now, as above), and reopens on the Send step.

The wizard also shows a print that was started at the printer's own screen, as a busy
printer with no sender and no description. It needs nothing of a record for that: such
a print has no delivery job, and the printer's status, which the relay holds whoever
started the print, gives which file is printing and how far through.

Users of one group do see each other's names and plate descriptions; that is intended.

A record is kept for a day after its delivery job ends, so that the Send step and the
printer-status icon can show how the last print ended to someone who comes back hours
later; the wizard shows the last print for 12 hours or until another plate is sent,
which the day covers. The live figures of a print (percent, layer, minutes left) and the printer's
status are not in the record: they stay in the relay's memory, change every few seconds,
and are back within seconds of a restart from the connector's next sync.

**The printer connector's record**, one for each printer connector of an Onshape group,
holds its id, its name, who paired it and when, which of the relay's secret keys signed the
token the connector is known to use (there are two, the current one and the previous one:
[Replacing the relay's secret key](#replacing-the-relays-secret-key); a connector handed a
new token is counted as using it only once it has sent a request with it), the time of the
connector's last sync, written once when the connector goes offline, and, from the moment a
user types the pairing code until the connector collects its token, a hash of that code. It
says "removed" once a user removes the printer connector, and is kept so; and "moved", with the
configuration it went to, once a user moves it, and is kept so too.

**The printer's record**, one for each printer, holds its name, its printer connector, its
state (being added, added, being removed, removed), its model, the last four characters of
its serial number, its list of nozzles, and what outlasts a restart about it: its last
print's ending, a stop asked, and when it was lost from view. Never its whole serial number,
its IP address or its access code. A removed printer's record is deleted a day later.

**The upgrade.** Before several printers, an Onshape group had one record for its one
printer, which held the printer's whole serial number. At the release, each becomes a
printer connector's record (named after the person who paired it and the computer's system,
"Sam's Windows computer") and a printer's record, and the old record is deleted once the
deploy's overlap is over, so the serial number leaves the state bucket.

**Pairing codes on offer** stay in the relay's memory only. A restart loses them, and
each unpaired connector offers again within six seconds; a user who types a code in those
seconds is told, as for any wrong code, to try again in a moment.

### Two relays at once

Built. Hosted, a deploy of the front server starts the new front server, with its relay,
while the old one still answers, and the old one lives on for 45 seconds after it is told to
stop. So for close to a minute two relays answer requests on one store, and the one a
request reaches is not chosen. A user's send, a pairing or a connector's collection of its
token may go through the old relay after the new one has read the group, and is then in the
store but not in the new relay's memory. So:

- **The relay reads the store before it says it does not know.** For two minutes after its
  start, every request about a group reads that group's records again, and takes what the
  other relay wrote: a send (handed to the connector at its next sync), a pairing (whose
  token the connector then collects through either relay), a pairing undone. A pairing code
  not found in those two minutes is looked for again in the store. At any time, a delivery
  job a page names and the relay does not hold, and a connector's token the relay's memory
  does not show as paired, are looked for in the store before the answer that they are not
  known. The first round after the two minutes reads every group once more; from then on the
  relay is the store's only writer.
- **The old relay stands down.** When the old front server finds the new one, it tells its
  relay, which from then on does none of its own background work on the store (no
  deadline's moment written, no old record removed, no pairing undone): the new relay does
  that work. It still answers every request that reaches it, reading the store for what it
  does not know. Should the new front server stop working (it died just after it began),
  the old one takes the work up again after thirty seconds and tells its relay, which then
  does its background work again, first reading once more what the other relay wrote.
- **A pairing whose token was not collected in time** is undone only after its record is
  read again, since the token may have been collected through the other relay.

The two minutes cover the old front server's 45 seconds with room. They cost a few more
reads of the store for each request in those two minutes, and none after.

### How long a printer has been silent

Built, and tested on fake clocks. The printer details say of an offline printer "The printer connector has been offline for 7 minutes", and
must still be able to say so after a restart of the front server, when the relay's memory
is empty. The rule has three parts.

1. When a connector goes offline (no sync for 2 minutes), the relay writes the time of that
   connector's last sync to the printer connector's record: one write at that moment, not one a
   minute while the connector is healthy, and no further write however long it stays off.
2. A recorded time survives a restart of the front server and is used as it is: the
   wizard says how long the printer connector has been offline, counted from that time.
3. After a restart of the front server, a paired connector not heard from within 2 minutes
   whose record holds no time (it was healthy, or silent for less than 2 minutes, when
   the front server restarted) is shown as silent "for at least" the time since the
   front server started, since nothing more exact is known.

The time is written by the relay's own round, every five seconds, so it is written within
five seconds of the two minutes. When the state bucket refuses the write, the printer
still reads offline (the relay's memory knows the last sync), the failure goes to the log,
and the next round writes it again; after a restart before it was written, the printer
is shown as silent "for at least" the time since the restart.

The connector's next sync clears the recorded time, so that the record never holds the time
of an outage that is over, and a clearing the bucket refuses is tried again at each
following sync. That is the recommendation of an item still open to the owner
([Clearing the recorded time of silence](#clearing-the-recorded-time-of-silence)).

### The sliced file

The state bucket's copy of a sliced file is the only one. The front server
stores it when the slice ends; on a send the relay records which sliced file the delivery
job uses, and when the connector fetches it the relay reads it from the store and passes it
on. The relay keeps no copy of its own. A printer therefore only ever receives a file the
slice service made.

A sliced file is kept until two hours after its slice ended or two hours after its last
print ended, whichever is later, so the same plate can be sent again after a print of
any length. The keeping and the deleting are the front server's
([its guide](../front/README.md)); printer delivery's part is that each delivery job's
record names the sliced file it used and says when the delivery job ended, which is how
the front server knows when a sliced file's last print ended. A send whose sliced file
has gone is answered that the sliced file has expired and that the plate must be sliced
again. A sliced file is at most 50 MB: the slice service ends a slice whose file would
be larger and the front server refuses to store one, so the relay and the connector never
meet a larger file.

**Built:** the relay reads the sliced file
through the front server each time the connector fetches it, keeps no copy and writes no
file of its own, and never asks at the fetch how long the file is kept, so a plate sliced
just under two hours before its send is still fetched after the connector waited for the
printer. A fetch cut off part-way is fetched again from the start and the print goes on;
a sliced file gone when the connector fetches it ends the delivery job unstarted, saying the
download failed. The connector fetches the file from an unguessable address, which is its
whole authority for the fetch; that is the recommendation of an item still open to the
owner
([How the connector's fetch of the sliced file is authorised](#how-the-connectors-fetch-of-the-sliced-file-is-authorised)).

Built: the connector checks the fetched file against the length and checksum sent
with the delivery job, and fetches again from the start a file whose fetch was cut off or
arrived damaged, up to three attempts. A fetch that gets no answer from the relay at all,
as during a deploy of the front server, is not one of the three: the connector waits and asks
again for up to ten minutes, as it does for the start gate. A fetch the relay answers
between two such outages shows it was back, so the next outage is given its own ten
minutes; the three attempts still bound the whole. It uploads the file to the printer under its own
name with the delivery job's id added, which is how it recognises its print in the
printer's status documents; the sliced file's contract guarantees that a sliced file's
name can never be mistaken for one that already carries such an id.

### Printed files are removed

The connector removes a file from the printer when the upload failed or the print was not
started, and also once a printed file's print has ended. The relay chooses which files: the
files of this printer's delivery jobs that have ended, those from before its printer connector
was moved to another configuration among them, as the connector named each when it
uploaded it, at most 20 at a time, oldest first, and never the file of a job still going, of
another pairing, or of a job that ended before its upload. The connector removes one only
when the name is one it writes itself, what it knows of the printer is whole and fresh, the
printer is not printing or waiting, no start of its own is unsettled, it is not sending
another file, and the file is not the one its note of a start names. One file at most is
removed at each look at the printer. A removal the printer does not confirm is tried again
after growing waits, up to a minute, and holds up no other file; a file already gone, by the
printer's answer or by its own listing, counts as removed. The relay keeps a delivery job's record for a
day after its end, so a file not removed within that day is not named again and stays on the
printer. That the printer lets a file be removed just after its print, and loses nothing by
it, is believed and not yet seen.

## A printer that cannot be connected to: the relay's half

Built in the relay and tested on fake clocks, joined with the connector's half on one fake
clock and, for a changed access code, with the real processes beside the simulated printer;
not yet met in a real outage at the H2S. The
printer connector's half (what it observes, the search, following a printer to a new IP
address, the serial check and trying a change) has a section of its own.
[The design](../docs/specs/2026-12-07-printer-unreachable-design.md) says what a user reads
and why; this section says what the relay does with what the connector reports, and what it
keeps where.

### What the relay keeps of an outage, and where

When the connector cannot connect to the printer it tells the relay at each sync what it
observed: which of the design's cases holds, when the printer was last connected, its tries,
the two ports, the ping, the device at the IP address, the computer's own network and the
last search. The relay keeps the latest of these in its memory, every value checked against
the forms the contract allows, so that nothing a connector sends can grow what the relay
holds or reach a page as it was sent. Ages, not times, travel from the connector, so a
wrong clock on that computer changes nothing; the relay moves each age on to the moment it
answers the page.

Two facts must outlast a restart of the front server, and two front servers alive at once
during a deploy, so they are written to the printer's record in the state bucket: the
time the printer was last connected, and who entered from the page the IP address in use.
The time is written once, at the first sync of an outage, and removed at the first sync in
which the printer is connected again; a restart of either half in between leaves it as it
is. It moves later only when the printer connector, in its current run, measured a loss more
than a minute later (the printer was connected again while the printer connector could not
reach PenguinSlicer, then lost again), and a time read from the computer's clock is never put
before the pairing. The record also keeps the printer's serial number, its model, the name it announced and
the system of the computer running the printer connector, so that the printer's name and
the line about the computer stay the same after a restart of the front server. Each is
written only when it differs from what the record holds, so a healthy printer costs no write.
A record with these fields is still read by a front server of the version before, which
ignores them. A followed printer's notice, that its IP address changed, lives in the
connector's reports and in the relay's memory, and is shown for 24 hours.

The time of the last connection is the connector's when it gives one. A connector of the
version before gives none: its time is then taken from its report's age only when the relay
saw that same run of the connector connected earlier; otherwise the relay writes the moment
it learned of the outage and the page says "at least". When the connector itself is offline
(the relay has heard nothing for 2 minutes), the case is the relay's own, and the page sends
the user to the computer running the printer connector.

### A change of the access code or the IP address from the page

Every user of the group may enter a new access code, a new IP address or both, as every user
may add and remove printers. The relay checks that the printer is still one of the Onshape group's printers,
that each value has a possible form (an access code of 4 to 32 printable characters without a
space; an IP address or a host name), and that the printer connector, if it has been heard
since the front server started, says it can take such a change. A printer connector not heard
since the start is waited for. The change is then held in the relay's memory only, for up to
10 minutes, and handed to the printer connector at its next sync; a connector waiting in its
held sync is answered at once. Once the connector says it has the change, the relay forgets
the values and keeps only who entered which kind of value, when, and the results the
connector reports: accepted, rejected, not yet tried because the printer does not respond,
nothing found at the address, another printer at the address, or not this printer. A newer
change replaces an older one at once; the result of a change already ended is kept, without
values, for an hour.

Nothing of a change is written to the state bucket, so a stolen bucket holds no access code;
no line of the log holds one. The price is that a deploy loses a change the connector has not
collected yet. The page's tab keeps the values and sends them again, with the change's own
number and the time the user pressed Save, so the 10 minutes still count from that press. A
second front server that never held the change takes it as it is sent again; one that holds
another user's newer change keeps that one, and the tab learns that its own was replaced.
During a deploy the printer connector's report of a result may reach a front server that does
not hold the change, so the printer connector keeps reporting the results, never the values,
for 10 minutes after the last one, and reports them again when a change it has already tried
is handed to it once more; the change is never tried twice. A
printer connector that stays offline for the 10 minutes never gets the change, and the user
enters it again.

There is no limit of PenguinSlicer's own on rejected access codes: limiting tries is the
printer's job. A change counts toward the limit every change a user makes to the printer
already has (10 a minute), and the log records each try, with who entered it, when, for which
printer, and the result, so a run of rejections is still seen.

A printer connector of the version before lists none of the three abilities a change needs:
it keeps working, its printer shows the case "not known" with the time of loss by the rule
above, and a change entered for it is refused as too old, or, when the connector was not heard
since the front server started, ends too old at its first sync.

## How well it must do it

Each figure says what it bounds and where it comes from. "Built" figures are settings of
the code; none has been timed against the real printer, so every one that concerns the
printer is a considered guess until the session at the H2S.

### Talking to the relay

| Figure | What it bounds | Where it comes from | How it is checked |
|---|---|---|---|
| Held wait, 55 seconds (built) | How long an idle connector's sync goes unanswered; so about one request a minute for each idle connector | Under Cloudflare's 125 seconds and Railway's five minutes for a request without data | A test on a fake clock: answered at 55 seconds with nothing, at once on a send |
| Each second while taking a delivery job (built; without the held wait, at most once a second while progress moves) | How stale the Send step is, and how long a cancel takes to reach the connector | The progress report's contract: at least every second while the fraction moves | A fake-clock test |
| Every 10 seconds while printing (built; 5 seconds without the held wait) | The age of percent and time left on screen; six requests a minute for each printing connector | The design | A fake-clock test |
| Online within 2 minutes (built) | When the icon says Not connected and Send is disabled | Two missed rounds of an idle connector | A fake-clock test |
| Stale after more than 40 seconds (built) | How long a connector that died mid-print goes unnoticed | Four missed syncs | A fake-clock test |
| A pairing code offered every 6 seconds (built), the same for every person: a figure only the tests replace | How long after a code is typed the connector has its token, and how soon after a restart of the front server a code can be typed | The fastest the relay's ten offers a minute from one address allows | A fake-clock test |
| About fifty idle connectors (the design) | How many printers one front server serves | One thread for each held wait, of 100 | On one machine, the front server's test of fifty idle connectors' held syncs beside forty progress streams, on 107 threads; the hosted front server's memory with fifty held syncs is still to be measured |
| A comment line on a quiet progress stream every 15 seconds (built) | Keeps a page's connection open through Cloudflare and Railway | Their limits on a request without data | A test |
| Retry waits from 1 second, each 1.414 times the one before, to 60 seconds, each spread by up to a tenth either way at random (built) | How hard connectors press a relay that is down, how soon they find it back, and that they do not return together | The owner's retrying policy of Sun 2026-12-06 | Tests with a fixed random source: the sequence, at most ten attempts a minute for one failing request, and the relay's own counter refusing none of the reports' requests |

### A delivery job

Each built figure in this table has a test on a fake clock that reaches it; none is
checked against the real printer.

| Figure | What it bounds | Where it comes from |
|---|---|---|
| 3 minutes to be collected (built) | How long a send waits for a connector before failing | A proposal |
| 15 minutes from collection to the start gate (built) | How long a delivery job may hold the printer's one place without starting; also when an unanswered cancel takes effect | A proposal |
| 10 minutes waiting for a free printer, and 10 for an unreachable start gate (built) | How long a delivery job waits, cancellable, before ending unstarted | A proposal |
| A picture is fresh for 15 seconds, and the printer is asked for a complete status document every 10 (built) | How old the printer's last status document may be when a start is decided | A guess until the printer is timed |
| "Start not shown yet" after 60 seconds (built) | When the user is told the printer is slow to show the print | A guess until the printer is timed |
| 5 minutes of watched time without the print (built) | When a start command is taken not to have worked, and when the printer is free for another | A guess until the printer is timed; must stay well above the printer's real time to show a print |
| 2 minutes before an end can count for a print never seen going (built) | Protection against the previous print's end under the new name | A guess until the printer is timed |
| 2 minutes of status documents with the print not under way (built) | When a print that disappeared ends the delivery job | A proposal |
| 5 minutes of the same, for a print taken up from its record after a restart of the front server that the relay has not yet seen under way (built) | That a printer slow to show a print whose start command went just before the restart is not taken to have lost it | The connector's 5 minutes for a printer to show a print |
| 60 seconds of a silent printer (built) | When a printing delivery job's progress report is marked stale for the printer's sake | A guess: whether a paused H2S keeps sending is not known |
| A day (24 hours) of unbroken staleness (built) | The longest a delivery job nobody can hear is kept alive, and so the longest a stale print whose sender is away holds the printer | A proposal: longer than any print |
| Three attempts each at the fetch and the upload (built) | How much a flaky link is tolerated before the delivery job fails | A proposal |

### What is kept, and how big

Each built figure in this table has a test that reaches it, on a fake clock where it is
a time; the front server's figures are tested in the front server, and the sliced file's
size is a measurement.

| Figure | What it bounds | Where it comes from |
|---|---|---|
| A delivery job's record, a day after it ends (built) | How long a returning user can learn how a print ended | The design; the wizard needs 12 hours |
| A sliced file, two hours after its slice ended or after its last print ended, whichever is later (the front server's) | How long Send works for a sliced plate | The front server's rule |
| A sliced file of at most 50 MB (the front server's) | The size of each fetch and upload | The front server's and the slice service's limit; under the 100 MB Cloudflare allows one request |
| The time of a connector's last sync, written once when the connector goes offline and kept in the printer connector's record (built) | That the wizard can say how long a printer has been silent, also after a restart of the front server | The design |
| A pairing code, fifteen minutes, used once (built) | How long a code on a screen is worth anything | The design |
| The previous secret key, one week (the procedure for replacing it) | How long a connector may be off across a planned key replacement | The design |
| 64 kilobytes (65,536 bytes) for any request the relay reads but a sync and telemetry; for a sync, 64 kilobytes and 52 kilobytes (53,248 bytes) for each printer beyond the first, at most 544,768 bytes for ten; for a telemetry request, one megabyte (1,048,576 bytes) from a paired connector and 32 kilobytes (32,768 bytes) from anyone else, decided before the request is read (built) | Memory a single request can take | A proposal; the megabyte is the design of printer delivery after the first prints |
| A printer message of at most 256 kilobytes (262,144 bytes); eight megabytes (8,388,608 bytes) of them waiting in a connector's memory; one gigabyte (1,073,741,824 bytes) of them kept from one printer in one day (built) | What one printer can add to a request, to a connector's memory and to the log | The design of printer delivery after the first prints; the idle H2S's status, measured on Sat 2026-12-05, is about 14 kilobytes as sent and 7 as a line of the log |
| A printer message that only repeats the last of its kind, but for a temperature or the wireless signal, left out; one of each kind passed on at least every minute (built) | How much of the log an idle printer fills | Measured on the idle H2S on Sat 2026-12-05: four in five of its messages repeated the one before, and the rest differed only in a temperature |
| Text from a connector or the printer cut to fixed lengths: an error's evidence to 2,000 characters, a log value to 200 (built) | Nothing in a progress report, an answer or a log line grows with what a connector or a caller sends | A proposal |
| A sliced file of 0.08 to 14.1 MB on the plates measured ([the architecture](../docs/architecture.md#the-sliced-file)) | The usual size of a fetch and an upload | Measured on the slice service's target plates |

Not measured at all: how long a fetch through the hosted front server and an upload to
the H2S take for a file of that size, and so how long a user watches "Sending".

## Security

**Who can reach it.** The relay has two kinds of request. The caller's pages reach it
only through the caller's sign-in: every request of a user must carry the
front server's sign-in cookie and a current group that the cookie lists. The front
server answers a request that is not signed in itself, and the page then makes the
sign-in without the user asking ([the front server's guide](../front/README.md)). A
connector's requests must carry the connector's token. They are taken over a plain
connection as over a secure one: a connector given an address that begins `http://` sends
its token and fetches sliced files unencrypted, which the owner accepts for whoever sets
one up; the hosted service's address is a secure one. Over such a plain address the
printer connector's own code is fetched unencrypted too, at each start, so whoever can see
the connection can change the code the connector runs next; a plain address is for a
network trusted end to end, such as a tailnet. The connector follows no redirect, so
neither its token nor its code is ever asked of another address than the one it was
given. One request carries neither: an unpaired connector's offer
of its pairing code.

**What the relay trusts, and what its caller must do.** The relay trusts its caller for
two things it cannot check. The first is who is asking: the signed-in user and the
current group. Three of the relay's rules rest on it: a send goes to one of the current
Onshape group's printers, pairing, adding and removing act on the current Onshape group, and a request that names a
delivery job is answered only for one of the current group. The second is whose a sliced file is. The relay
cannot tell that, so its caller must refuse a send that names a sliced file the
signed-in user may not use. That check is the front server's, by user key (the signed-in
user's Onshape id) and by the group the plate was sliced under: it is the front server,
not the relay, that keeps one user from sending another user's sliced file, and keeps a
user who belongs to two groups from sending a plate sliced under one group to the other
group's printer, so that a sliced file is never removed while a print of it is under way.
The stand-in caller on one machine has one sliced file of one user, so it has nothing to
refuse.

**The connector's token.** It is what makes a program the connector of a group. It names the
connector id, the group and the pairing it was issued for (the moment the code was typed),
and is signed with the relay's secret key; the relay accepts it when the signature
verifies and the printer connector's record holds that pairing. It has no end date and is
revoked by the printer connector's removal, after which it is answered plainly that the
pairing was removed: pairing the same connector into the same Onshape group again gives it
a new token, and the old one never works again. A token issued before tokens named their
pairing is accepted for the pairing the record holds and replaced at the connector's next
sync.

**One Onshape group's printers are never reached from another.** Everything the relay holds
for a printer (the print it is about to hand out, the printer's status, its stop, its case)
is kept for the Onshape group and the printer together, and what it holds for a printer
connector (its waiting request, its last sync, its limits) for the Onshape group and the
printer connector together. A connector id is chosen by the connector and is not a secret:
it is in the log, and the status command shows it. A token names one Onshape group's
pairing, so a printer connector paired into a second Onshape group (its pair command run,
and the code typed there) stays listed, offline, in the first, with its printers, and the
first Onshape group's sends never reach the second one's token. A stranger offering a code under
a paired connector's id never obtains its Onshape group's token.

**The relay's secret key** signs every connector's token. It is one of the front server's
secrets, an environment setting that is in no file, bucket or log line. Whoever holds it
can forge a connector, and so can receive a group's sliced files and report anything about
its printer; it cannot start a print by itself, because a print starts only from a send,
which needs a sign-in.

**Nothing read from the state bucket can start a print or pose as a connector.** A
printer connector's record holds only a hash of the pairing code, and only until the
connector has its token; no record holds a printer's serial number, IP address or access
code. Writing to the state bucket is another matter: someone who could write to
it could plant a delivery job's record, which is why only the front server's credential
and the owner can.

**What the relay treats as hostile.** Everything a connector sends: the relay keeps only the
fields it uses, cut to fixed lengths, with every control, format and direction character
taken out of the texts a user reads (a line break or a right-to-left mark could rearrange
the sentence around them), and accepts numbers only when plain and finite. An
error code it does not know, from a newer connector, is reported as a general failure with
the code kept for the log. Everything the printer sends reaches the user only through the
relay's tables (its reading of the printer's report and the printer's own words for each
fault code, taken from Orca's tables), or as one of a few short fields the relay cuts and
cleans as above. A name the printer gives a print reaches no sentence unless PenguinSlicer
sent that print.

**No secret in a sentence or a log.** No error report, progress report or log line holds
a pairing code, a token or the printer's access code. The log names a printer by its
connector's id, which opens nothing.

### Replacing the relay's secret key

The relay accepts a token signed with either of two secret keys, the current
one and the previous one, and answers a connector whose token was signed with the previous
key with a new token, which the connector saves. The previous key is kept for one week, so
a planned replacement interrupts nobody whose connector syncs within that week, and a
connector switched off for the whole week must be paired again. In an emergency, when the
key has leaked, it is replaced and not kept as the previous key, and every printer is
paired again; that cost is accepted. The procedure is
[the architecture](../docs/architecture.md#security)'s, under "Replacing a secret"; its
steps for this key are written out in [the builder's document](README-details.md#replacing-the-relays-secret-key).

Built, on both halves. The connector is handed
its new token in the answer to its next sync after the replacement, saves it to its
settings file and uses it from then on; a connector that cannot save it keeps the old one and
is handed the new one again at its next sync, so it never runs on a token it would not
have after a restart. The printer's record moves to the new key only once the connector uses
its new token, so the relay's list of connectors still to be given one names exactly those
that have not saved it, and the previous key could be removed as soon as that list is
empty. Every use of the previous key writes a line in the log. After an emergency
replacement each connector shows a new pairing code and keeps its printers: typing that
code under Add a printer connector pairs it again with its printers.

The relay gives the list to its caller, and a command of the front server prints it
([the front server's guide](../front/README.md#secrets)): run where the front server's settings
are, it names each connector still to be given a new token, with its group and printer, or
says that none is left and the previous key can be removed. It was built beside the front
server's other work for this phase; whether the owner wants it otherwise is the owner's to
say.

### Who may send, and the accepted risk

A print is started only by a signed-in user whose current Onshape group has the printer
added. Inside an Onshape group there is no further limit: any user of it may send, pair,
add, rename and remove printer connectors and printers, see a printer's three values, and follow, cancel, stop or stop following any print of the
group, whoever sent it, and a print started at the printer's screen too. Two consequences are accepted on purpose:

- **Any user of a group can start a print from anywhere.** They need not be near the
  printer, or in the building.
- **A sent print starts by itself.** Nobody at the printer confirms it. The printer cannot
  tell whether the plate is clear of the last print, so a send onto an uncleared plate
  starts and fails, or worse. The only guard is the user's own check, which the Send step
  asks for in words.

That is accepted for the small groups PenguinSlicer is meant for, where everyone who can
send is trusted with the printer. Permissions inside a group, or a confirmation at the
printer, would be added if a group needs them. Who belongs to a group comes from the front
server's sign-in, which reads a user's groups again after 30 days
([the front server's guide](../front/README.md)).

Other risks accepted:

- **The connector does not check the printer's certificate.** The printer presents a
  certificate of its own making, and the connector accepts any. Someone already on the
  printer's network could pose as the printer and collect a sliced file and the access
  code.
- **A copy of the connector's settings file is the connector**, as far as the relay can tell.
  The start gate still lets only one of the two start a given file.
- **A connector id is not a secret.** A signed-in user who knows a connector's id can offer
  a code of her own under it and pair that id into her own Onshape group. She gains nothing
  of another Onshape group's: no token, no print, no sliced file, no printer; the real
  connector still pairs wherever its own code is typed.
- **The stand-in caller signs everyone in.** The stand-in caller, with which printer
  delivery is tried alone on one machine, listens only on that machine, over plain HTTP,
  and treats every request as signed in. It must never be given a network address: anyone who reached it could
  start a print.
- **A front server run with the development identity on an open address signs everyone
  in too.** The development identity is a made-up user in a made-up group that the front
  server signs every browser in as, for work on one machine. Started that way on an
  address other than the machine's own, the front server still starts (a container whose
  ports only its owner's computer reaches is such a case), and says at once on its screen
  and in its log that anyone who can reach that address is signed in without a password and
  can pair a printer and start a print, and that the connectors' requests then cross the
  network unencrypted, a connector's token and the sliced files with them. Anyone on a shared
  network could then start a print. It is never to be done on a network other people use,
  and a hosted front server refuses the development identity outright
  ([the development identity](../front/README.md#the-development-identity)).

### Limits on the rate of requests

Requests are counted for whoever makes them: for the signed-in user on the
pages' requests, and for the connector on a connector's requests, so that two users of a group,
or two connectors, cannot use up each other's allowance. Wrong pairing codes are counted for
each signed-in user. The offer of a pairing code, which has neither a user nor a connector
behind it, is limited to sixty a minute for the whole relay, which at one offer from
each unpaired connector every six seconds is room for six unpaired connectors offering
at once. One unpaired connector uses the whole of its address's ten offers a minute, so a
second one behind the same address waits for the time the relay tells it. Offers are also counted for the address they came from, so that one stranger
cannot use up everyone's offers. On one machine, that address is the one the connection
comes from; hosted, it is the address Railway's edge reports, which the front server works
out and hands the relay. Cloudflare's own header is never believed, since anyone who goes
around Cloudflare to Railway can invent it. The front server's own limits, such
as the progress streams one user may hold, are in
[its guide](../front/README.md).

Built, with the recommended figures (below,
[The rate limits](#the-rate-limits)), each a setting: for each user,
120 requests a minute about the printers, 120 about their own print, 10 sends, cancels,
stop-followings, stops, pairings, additions, renames and removals together, and 10 wrong
pairing codes; for each connector, 120 syncs and
60 other requests a minute; for the offers of a pairing code, 10 a minute from one address
and 60 for the whole relay. An offer is counted for its address first, and only one its
address allows counts toward the sixty, so a stranger offering without pause from one
address is stopped after ten and takes nothing from anyone else. Six addresses offering
without pause, or six unpaired connectors offering at their own pace, do use up the sixty:
pairing then waits for the minute to pass, for everybody; that is accepted for now. A
wrong code is counted before the answer, so that typings sent together cannot pass the
user's ten. Of two connectors offering the same code, neither is paired. A user over a limit reads
what was limited and how long to wait ("Too many wrong codes. Wait a minute, then try
again."); a connector is told how long to wait. Each limit is tested to be reached for one
user or connector while another of the same group keeps its own, and to lift when its minute
has passed. Fetches of a sliced file are limited to 30 a minute for each address.

## The log, and connector telemetry

The owner runs this service alone and cannot look at a user's screen or at the connector's
computer, so a failed print must be diagnosable from the server.

**Built.** The relay writes one line for every request from a page or a connector, for every
refusal with its reason, for every change of a delivery job's state or stage, and for a
print going quiet (the moment the page starts saying it has had no news from the printer)
and for its word coming back, so that the change is readable from the log alone, even
when the connector's computer went to sleep and said nothing. The
connector keeps its own log on its own
computer, in log files in its own folder while it runs
([What the connector keeps on its computer](#what-the-connector-keeps-on-its-computer)),
in plain words and in PenguinSlicer's name: what it is doing and what it is waiting for,
and nothing that looks like an error unless something failed. Its screen holds only what
the person at that computer needs
([What the administrator does, once](#what-the-administrator-does-once)); every line of
the log file that no report of its own names is sent to the server as a short report of
its kind and its few facts, never its text, so the server's log tells a connector's story
without its log file. A log file that cannot be
written never stops the connector. The printer library's own alarming lines are
taken over and turned into one calm line each.

The relay does not keep a log of its own. It hands its lines to the
front server, which writes them with every other component's lines (its own, the slice
service's, the connectors' telemetry and the reports from the browser) into one file each
minute in the **log bucket**, the object store that keeps log lines for ninety days.
Every line carries the component that wrote it, so that printer delivery's lines can be
picked out of the whole when reading. The rules for the whole service's log are
[the architecture](../docs/architecture.md#reading-what-happened)'s, and the writing
and the reading are [the front server's guide](../front/README.md)'s. Printer delivery's
own additions are on two lines. The line that ends a delivery job carries the three
figures that size the service: how long the file took to reach the printer, how long the
print ran, and how it ended. The line of each send, accepted, repeated or refused, says what
the plate needed (its material, its filament profile, its nozzle and its build plate), each filament source
the printer last reported (where it is, its material, its profile, whether a tag was read,
whether it is loaded and whether it can be chosen), the printer's nozzle, the source
PenguinSlicer preselected for that plate at that moment, the source the send named, and
whether the two differ. The preselection is worked out by the relay at the send by the same
rule and from the same report as the printer's status the page shows, so a real print and a
real choice can be understood from the log alone. The line names a slot as the printer
counts it, from 0, so the slot people call slot 2 of the first AMS is written as unit 0,
slot 1. It holds no spool's colour or name and nothing secret, and working it out can never
change the answer to the send. One command of the front server's lists every send this way,
with how many there were and how many were changed
([the front server's guide](../front/README.md)).

Built. The relay opens no file and prints
nothing: every line goes to the front server, as names and values that the front server
writes as one line each, with the time. Every error a user is shown is written with its
code, the user key and the user's name, the group and the delivery job; every unexpected fault
inside the relay with where in the code it happened; every connector's request with the
connector, its group and the code id and build time of the code it runs; every line about a send with the user and the
group. No line holds a pairing code, a token, the address a connector fetches a file from
(not even the line of a request refused for its size or failed inside, which names the
route with that address cut out), a
secret key or a printer's access code: every test of the suite fails if a line the relay
writes during it holds any of those that passed through the test. The connector's lines on
its own screen are held to the same rule but for the pairing code, which the screen shows
on purpose so that an administrator can type it. No line of either half, and no sentence
a user or an administrator reads, says "student", "mentor" or "team"; a test reads every
sentence of printer delivery's code, and every line a connector prints in any test, for them.

**Sentry.** *Built Wed 2026-12-16; nothing has been sent to the real Sentry yet.* The log
bucket keeps everything but mails nobody, so the front server also sends to Sentry, a hosted
service that mails the owner about each new error and keeps log lines that can be searched.
Neither half of printer delivery talks to Sentry or loads anything of it: the relay hands
its lines to the front server as always, and the front server decides what of them goes, so
the connector on a stranger's computer never holds the project's address. What goes: an
unexpected fault inside the relay, or a record it cannot write or read, as an error; a
printer report the relay cannot read, once for each printer model and field; each delivery
job's lines, a start when a send is accepted, progress every minute while the file goes to
the printer and every ten minutes with its layer while it prints, one more after a restart
of the front server, and a finish with how long the file took to reach the printer, how long
the print ran and how it ended; a print gone quiet or a connector gone offline, as quiet
lines; and an early warning when one connector's printer messages pass 80 percent of the
day's ceiling. The relay's own additions are small and serve only that: each line that
carries a failure's code also says whether it is the user's to act on or the service's, so
the front server keeps no table of the relay's codes; a fault's line names the exception's
kind and where in the code it arose, so nothing has to read a stack trace as text; and the
relay can say at any moment which printer serial numbers, addresses and access codes it
holds, so the front server can remove each of them from everything it sends. It can also
say when its last round finished, so the front server notices a relay whose rounds stopped:
a round that keeps failing finishes none, so after a minute it is reported as late, and each
failed round is already its own error. Telling "failing" from "late" for the relay would need
one more fact from it, which waits until someone needs the difference
([the plan's backlog](../docs/plans/penguin-slicer-plan.md#known-future-work)).

**Connector telemetry** is the other half, built on both halves. It is tested against
stand-ins for the printer library and the front server, and in the joined suite the real
connector, on one machine with the simulated printer, sends its reports through the real
front server into the log folder; no connector on another machine, and none beside a real
printer, has sent one yet.

### The debug mode, for the camera's calibration

For a short time the printer connector can be started in a debug mode, in which PenguinSlicer's
developers can send it test scripts for the printer's camera. It is off for everyone who does
not ask for it when starting the printer connector, it ends by itself after a day, and it is
taken out when the calibration ends. What it allows and what guards it are in
[the camera's design](../docs/specs/2026-12-22-printer-camera-design.md#the-debug-mode).

### Connector telemetry

**What it is for.** The connector's own log is on a computer the owner cannot see, and the
connector runs on hardware nobody controls: a network set up wrongly, a computer that goes to
sleep or is overloaded, a connector timing out because its computer is slow. Connector telemetry
is the connector telling the server, in short reports, what happened to it, so that an
administrator's broken setup can be diagnosed from the server, without asking anyone to
read a screen, for ninety days afterwards. It works the way the wizard's reports about
itself work ([the wizard's guide](../wizard/README.md#what-the-wizard-reports-about-itself)):
only named facts are kept, each report is small, and how many one connector may send is
limited.

**What a connector reports, and when.** From the moment it starts, the connector notes a report
for each of these things as it happens, and sends what it has noted in a request of its
own, beside the sync, so that a held wait never delays a report and a connector not yet paired
can send one too:

- **Its start and its stop:** its code id and build time, the operating system and its version, the kind
  of machine and the version of the language the connector runs in; whether it is paired;
  whether its previous run ended cleanly or was cut off (a crash, a power cut, the window
  closed); and, when it stops, why.
- **Connecting to the printer:** each attempt, with which attempt it is; a success, with how
  long it took; a failure, with its reason in a few fixed words (no answer, refused, the
  secure connection failed, the access code refused, no route to the printer) and how long
  until the next try; a connection lost, with how long it had lasted; and the reconnection,
  with how long the printer was out of reach.
- **Sending a delivery job, stage by stage:** the delivery job received; the fetch of the
  sliced file done, with its size and how long it took, or each attempt that failed, with
  its reason; the same for the upload to the printer, with the version of the secure
  connection the upload went over (the plan names that version as one of the three things
  that can stop delivery at the printer outright); the answer of the start gate; the
  start command sent; the first status document after it, with how long it took to come and
  whether it showed the print; and the delivery job's end as the connector reported it. These are the timings the session at the H2S must measure, gathered from
  every printer from then on.
- **Its own health:** the relay out of reach, reported once it is back, with how long and
  the last reason; the computer having slept, with for how long; the connector running late,
  when a wait it asked for took far longer than asked, which is the sign of an overloaded or
  slow computer; and reports it had to drop.
- **Errors and exceptions:** every error and every unexpected failure, with what the connector
  was doing at the time, the kind of failure, its message and where in the connector's code it
  arose, and the delivery job it concerns.
- **The connection check:** each of its six steps, at every pair and status command, with
  its outcome, a word for why it failed, how long it took, the system (macOS, Windows,
  Linux or other) and which command ran it ([The connection check](#the-connection-check)).
- **Everything else it writes in its log file:** each try, each wait and each smaller step,
  as a report of its kind with up to eight short facts, never the line's text. These are
  many more reports than before, still far inside the limits below for a connector at
  work; whether a long outage of PenguinSlicer reaches the day's figure has not been
  measured.
- **Which code it runs:** at its start, whether its fetch of the latest code succeeded, the
  last lines of what went wrong when it did not, and a mark of the code it runs, so that the
  log says whether a connector runs the code the server now hands out.

**What a report never holds.** The printer's access code, the connector's token, a pairing
code, the contents of any file (the sliced file, the settings file, the start note), the
settings file's text, the connector's environment, or a path on the connector's computer, which
could name the person who uses it. The connector removes any of the three secrets from a
message before it notes it, whatever the message is, and cuts every text to a fixed length.

**What proves a report comes from a paired connector.** The connector's token, the same one its
syncs carry. A report sent with a token that the relay accepts, and that names the connector
a printer connector's record names with that pairing, is marked as the paired connector's,
with its Onshape group and, for a report about one printer, that printer.
Without a token, which is the case before pairing and after a removal, when telemetry is
most needed, the connector still sends, and the relay keeps the reports marked as unproven:
nothing shows which connector sent them, so they are never put with a group, and they are
counted against the address they came from, as an unpaired connector's offers of a pairing
code are, and against a daily figure for the whole relay, so that a stranger can at worst
add a limited number of marked lines to the log (the figures are below). A report without a
token never changes what the relay takes from the paired connector whose id it claims: the
relay keeps the two apart.

**Limits.** A connector sends at most one request every ten seconds while its requests are
taken (after a request that failed it tries again by the waits of [Retrying](#retrying),
from one second), each of at most fifty reports
and 32 kilobytes, the printer's own messages apart (below); a report is at most two kilobytes, a message in it at most 300 characters,
the longer description of a failure at most 1,000 and an error's trace at most 2,000. When
an error's report would be over two kilobytes, the connector shortens its trace first, so that
an error is never lost for its size. The relay lets a paired connector make twelve requests a
minute, twice what an honest one makes, so that a connector keeping to its pace is never
refused: one whose requests start failing makes at most eleven in any minute. A paired connector may have 60 reports a minute kept and 5,000 a day; past the
minute's figure the relay keeps the first sixty and the connector sends the rest later, and
past the day's the relay keeps nothing more from that connector until the day is out, saying so
in one line. Requests without a token are taken at most 60 a minute from one address, twice
what five unpaired connectors behind one school's address make, so that none of them is
refused while it keeps to its pace, and their reports kept at most
30 a minute and 1,000 a day for each address, and, for the whole relay, 300 a minute and
10,000 a day, past which the relay keeps no report without a token until the day is out.
That last figure has a cost: a stranger sending from ten or more addresses can use up the
whole relay's day, and then every honest connector not yet paired has its reports dropped until
the day ends (midnight in UTC). Paired connectors are not touched, and the relay's own lines
about an unpaired connector's offers of a pairing code are still written, so the trouble of a
connector that cannot pair is still visible, only with less detail. The cap is kept because it
is what bounds what strangers can add to the log. An honest connector is far inside these: a
delivery job makes about a dozen reports, and a printer that keeps refusing a connection
makes at most one a few seconds.

What the limits let into the log, at the most: the relay itself holds each report to two
kilobytes as the log writes it, shortening its texts the way the connector does, since a
report without a token can come from anyone and the connector's own care cannot be trusted. A
line is then at most about two and three-quarter kilobytes, so a broken paired connector can
add about 14 megabytes a day; one address without a token about 2.75 megabytes a day; and
every report without a token together, from however many addresses, about 27.5 megabytes a
day, which is the most a stranger can add, on top of every paired connector's own share.

**While the relay cannot be reached,** the connector keeps its reports in its memory, at most
500, and sends them once the relay answers, oldest first. Past 500 it drops the oldest and
says how many it dropped, and when the first went, in a report that stands where the first
dropped report stood, so that the next request begins with it and a reader of the log meets
the gap before what follows it. They are not kept on the connector's disk: a connector that is stopped
or crashes loses the reports it had not sent, and its next start reports that the previous
run was cut off.

**Where they end up, and how one connector's story is read.** The relay hands each report it
keeps to the front server, which writes it into the same file each minute as every other
line of every component, marked as the connector's, for the ninety days of the log bucket.
Each line carries the connector's id, and, when proven, its group; the relay's own lines about
that connector's syncs and delivery jobs carry the same id. So a person reading the log picks
one connector by its id, or one group, and reads, in order, what the connector said happened on
its computer beside what the relay saw of it: each line carries the connector's own clock and
the server's, and a number that rises with each report since the connector last started and
gives the reports their order. The one exception is the report that says reports were
dropped: it takes the number of the first report it counts, so that it stands where that
report stood, and so it may carry a later time than the report after it.

**What reaches Sentry from them.** The connector sends nothing to Sentry; the front server
sends for it, from the lines above, and only for a paired connector, whose reports its token
proves. A connector's error is a Sentry error, titled with the kind of failure and the
function of the connector's code where it arose, and only names the connector's own code
defines reach that title, so nothing a connector sends as text becomes a mail's subject. Its
message goes along, with secrets and addresses removed. A connector's warning is an early
warning, sent once while it stands. Everything made from one connector counts toward a limit
of five errors a day, so a broken connector cannot spend the owner's allowance; past it, its
errors become lines. Reports without a token, and the ordinary reports of a connector at
work, send nothing.

**The printer's own messages.** Built, and joined against the simulated printer; the first
real printer's messages were kept on Sat 2026-12-05, half an hour of an idle H2S. Beside its
reports about itself, a paired connector passes on the printer's messages, each whole and
unread: the status documents, and anything else the printer says, but for those that only
repeat the last one (below). They travel in the same request as the reports, in a list
of their own, and the front server writes each as one line of the log, marked with the
connector, its group, the run of the connector and a count that rises with each message of
that run, so that a reader can tell that none is missing and which came first. The purpose
is that what a real printer says is known from the server: the invented sequences of the
simulated printer are replaced from these lines, and a print that went wrong is read
message by message afterwards, with nothing saved by hand on the connector's computer. The
front server keeps them for an Onshape group whose record is kept in full; for any other it keeps only
what the printer does, when that changes
([its guide](../front/README.md#where-it-goes-and-who-reads-it)).

What decides whether they are sent is the relay, not the connector: at every sync the relay
says yes or no, from one setting of the front server's, on unless it is turned off, and a
connector told no keeps none and sends none. The connector decides nothing from a message
and changes nothing in it but one thing, which only it can do because only it knows the
secret: wherever the printer's access code stands in a message, it is replaced by a mark,
and the message says that it was. The relay neither shortens nor cleans a message.

**Leaving out what only repeats.** The H2S sends its whole status, about fourteen kilobytes
as it sends it and seven as a line of the log, almost once a second, idle or not. In the
first half hour kept from an idle H2S, four messages in five were the same as the one
before, and every other differed only in a temperature that had moved by a degree: so nearly all of what reached the log said nothing new. The connector
therefore leaves out a message that is the same as the last one of its kind it passed on,
once a short list of fields is set aside in the comparison: the nozzle's, the bed's and the
chamber's temperatures, seen moving while nothing else did, and the strength of the
printer's wireless signal, which is believed to move the same way. Whatever else changes in
a message, the message is passed on whole, temperatures and all. At least one message of
each kind is still passed on every minute, so that the log shows the printer still talking
and keeps a sample of the temperatures. Each message passed on after some were left out
says how many were, so that the log still tells how often the printer spoke. That list of
fields and the minute are the relay's, sent with its yes: the connector keeps no list of
its own and does what it is told, and with no list it passes on everything, as a connector
or a relay of before this change does. A list the connector cannot read counts as none,
and the connector says so once in its reports. Left-out messages are not lost messages:
they are never counted as dropped. The connector's own reading of the printer's state still
sees every message. On that half hour, the filter would have passed on about one message in
forty, nearly all of them the once-a-minute sample; on the same log with the start of a
print after it, about one in ten (the figures are in
[what the H2S sends](../docs/orchestration/printer/h2s-messages.md)).

A connector holds the messages it has not been told were taken, so that nothing is lost
while the server cannot be reached or restarts: up to eight megabytes, past which the
oldest go first, and it reports how many it dropped. Messages heard before the pairing are
held the same way and sent once the connector is paired; none is written into the log from
a connector that is not the group's paired one. A request with them is at most one megabyte
every ten seconds, of which the reports keep their 32 kilobytes; one message is at most 256
kilobytes, and a larger one is dropped and counted. They count toward none of the limits on
reports, and a busy minute of reports holds no message back. The one bound of their own is
a day's ceiling: one gigabyte from one printer in a day, past which the relay drops that
printer's messages until the day is out and says so in one line. A printer that is not yet
added, or no longer is, counts under its printer connector's own ceiling, so one printer
connector stays bounded however many printers it names. Once an hour the relay writes, for
each printer that sent messages, one line with its count against the ceiling. That count is kept in
the relay's memory, so it starts again at each restart of the front server, which a deploy
is; what bounds the log on a disk is the front server's own limit on the size of its log
folder ([the front server's guide](../front/README.md)). A message the relay took may be
written twice when the front server restarted before its answer reached the connector; the
two lines carry the same run and the same count.

**Carrying it to another language.** The connector is to be rewritten later as a single
program in Rust or Go. Telemetry is built so that the rewrite can keep it unchanged: it is
one request of plain JSON over HTTPS, its reports are named facts of plain numbers, words
and true-or-false, with nothing particular to Python, and the relay checks each report
against its fixed list of events and fields, not against the program that sent it. What the
rewrite must keep is the request and its answer, the list of events with their fields and
their limits, the waiting when the relay says to wait, and the bounded memory of unsent
reports. Printer delivery's tests include example requests that any connector must be able to
send, and the relay's answers to them, so that a connector in another language is checked
against the same files.

## How it is tested

The standing rule: a test never sleeps and never waits a number of seconds to see whether
something has happened. Time passes through a fake clock that the test moves, a test
waits on an event and never on a duration, and anything that depends on the order of
events on a network is tested with fakes that let the test put those events in an exact
order.

**What the fast suite proves.** It opens no network connection and uses no real time
([No test waits on the wall clock](#no-test-waits-on-the-wall-clock)).
The relay and the connector each take their clock, their waiting and their randomness from
outside, so a test can make ten minutes pass in a line. The connector's real code for
talking to the relay is run against the relay's real code inside one process, through a
link that can be made to fail in every way a real one does: timeouts, late and duplicated
answers, dropped connections, failed name lookups, errors from a hosting platform's own
pages, cut-off and misshapen answers, outages from seconds to hours, and a restart of
either half between any two exchanges. Every error report has a test that produces it on
purpose, and every refusal, limit and deadline in this guide has a test that reaches it.

**Random sequences.** Further tests generate random sequences of those faults, together
with a printer that is slow to show a print, shows a left-over end, goes quiet, or has a
print started at its screen while it is off the network. After every step they check
the rules of
[How a start is decided](#how-a-start-is-decided-so-that-a-print-is-never-started-twice)
against the simulated truth: one start command for each file; none while a print is going
or an earlier start is unsettled; no "done" for a print never shown; no sentence claiming
a start that did not happen; no hold longer than its limit; nothing after an end. Nine
known faults each have a hand-written sequence in the fast suite. No test can hang:
every test and every fake wait has a hard limit.

### The simulated printer

The simulated printer is a program that plays a Bambu H2S to the connector over real network
connections on the same machine: the encrypted message channel on which the printer sends
status documents and receives commands, and the encrypted file upload. It is scripted by
scenario files, each a sequence of status documents: a whole print; uploads that are cut
off, come up short or are refused; a start command that is ignored; another file started
instead; an error that ends a print; a pause, a resume and a stop at the printer; an
error that appears and clears; filament running out; the front door opened; the plate not
in place; a printer that shows the print 90 seconds late; the previous print's end under
the new file's name; a print started from a finished one whose first report still carries
that print's figures. The fault codes they carry are believed, taken from Orca's table for
the H2S, and each scenario says what was seen and what is believed; what a code means is
read by the relay, never written into a scenario. It takes a stop, in the printer library's
form or in Orca's, and either ends the print or, as a printer that ignores it, plays on; and
a print can be started at its screen, as someone at the printer would. A
scenario also says whether each status document goes out whole or, as the H2S is believed
to do, whole only once at each connection and as the changed values after that; and a test
can have it send any message at all, one that is not a status document or not readable
among them, so that what the connector passes on is tested with more than it understands. It
can also take an upload slowly, at a pace it is given, so that a person or a test on one
machine sees the share of a plate sent rise as it would over a real network. That changes
nothing a real printer does.

It can also fail each step of the connector's connection check on purpose: one of its two
ports closed, a secure connection that fails, a file port that refuses the login the status
port takes, and, since it speaks only under its own serial number, a connector that asks
under another serial number hears nothing. Its serial number begins as an H2S's does. A
scenario says whether it is invented or cut from the log, and one cut from the log is a list
of the printer's whole messages, those before a start and those after it, each with the
seconds since the message before it, so that it can be played step by step in a test or,
by hand, at the pace the printer sent it. A command cuts such a scenario from a stretch of
one connector's messages in the server's log folder. It replaces, by their place in the
message, what identifies the printer or a print: the printer's serial number, wherever it
stands, found where the printer gives it, each unit's and spool's own number, the print's
name and ids, every network address, mask and Wi-Fi name, any hardware address, e-mail
address or date in a text, and the few values whose meaning nobody knows and that could be
tied to one printer, each by a made-up value of the same form. It prints what it replaced
and every value it left as it was, but known harmless figures such as temperatures, shares
done and states, and small whole numbers, which it only counts. Before a scenario cut from
the log is kept, an agent who did not cut it reads that output and the scenario and
confirms that nothing in it identifies a person, says anything about the network, or
identifies one of the owner's machines; where it is unsure, the value is replaced and the
scenario cut again. The owner is not a step. What it replaces is a table believed from the
messages seen so far, corrected when the H2S shows otherwise. It needs no access code and
looks for none: the access code is the password the connector presents, the printer does
not send it back, and the connector, which alone holds it, replaces it in every message
before passing it on (in the 9,621 messages the H2S sent on its first day of real prints it
found the code in none). The command says when a message carries the connector's mark, so
that the reader can look at where the printer put it.

**What it can prove.** That the real connector, with the real printer library, works over
real connections, which fakes inside the process cannot show. Only this suite can show a
deadlock in the connector's handling of the library's log, or an upload that loses its end
under the newer version of TLS; both are covered.

**What it cannot prove.** Anything about the real printer. Every sequence it plays so far is
invented; none has yet been cut from the H2S's messages. It shows that the connector does the right thing if the H2S behaves as imagined,
and nothing about whether it does.

### No test waits on the wall clock

No test of printer delivery, in any of its suites, sleeps, waits a number of seconds, or
reads the time of day to decide anything: such a test is slower than it need be and can
fail on a loaded machine for no fault of the code.

Code that runs on its own threads is tested on a fake clock made for threads. A thread
that waits on it waits until the test moves the clock past its deadline, or until the
event it waits on happens, so "the connector is waiting for the printer, then it is told to
stop" is an order the test writes down, and the test checks that no time passed. The
**together run** is printer delivery's own run of the whole of it in one program: the
relay behind the stand-in caller, whose small web server listens on the machine's own
address only (below, the loopback server), the connector and a stand-in printer. It keeps
its real threads, and its clock moves only when every one of them is waiting on it,
jumping to the next moment one of them is due; a thread busy talking over the network
holds time still.

Between the connector and the simulated printer, every status document is sent when the test
says, and the test waits for it to arrive. After the connection drops, the printer
library reconnects only when the test lets it, so "the connection drops, five minutes
pass, the library reconnects, the printer says nothing" is a sequence, not a race with
the library's own timer. A library told to stop while it waits to reconnect stops waiting
at once, woken by the stop itself; one that is not woken fails the test at the limit.

A check runs after every test of every suite and fails any test that slept or read any of
the real clocks that tell the passing of time (the clocks that count the computer's own
work are not among them), whether in the test or in printer delivery's code it ran, on
any thread, and however the test's file named the clock,
or that drove a library, such as the printer library, into sleeping. A thread a test left
running that does so after the test has ended fails the next test, which names the test
that left it; after the last test, the end of the run fails instead. A test file that
does so while the tests are being gathered, before any has run, fails the first test,
which says so. One reading of the real clock is allowed, because it only labels
something for a person to read and decides nothing: the time written on the connector's note
of a start command.

Reading the time of day as a date and an hour cannot be caught as it happens, so the
fast suite reads printer delivery's code and tests instead and fails on any place that
does it. Two are allowed, again because they only label something for a person: the
time printed on each line of the simulated printer and of the relay run by hand. (The
date and time on each line of the connector's log file come from the clock the connector
is given, which a test replaces.)

What the check cannot see is a wait for an event, or for a network connection, with a
limit on how long it may take, and what a thread does after the run's last check. Each
such limit in the suites is far above the time the event takes. The limits of the fakes
and of the together run fail the test when they are reached, rather than letting it carry
on as if the event had come: the fake printer library's held reconnect, the loopback
server's and the connector's stop at the end of the together run, and the simulated
printer's stop each have a test that reaches the limit on purpose. A test's own limits
are each followed by a check of what the event should have done, kept so by review. But a
test that waited with one on an event that nothing ever sends would be waiting a number
of seconds, and the check would not catch it: that rule is kept by review, not by the
check.

The held wait, the rhythms, the records, the restarts of the front server and the key
replacement are all built on these fakes, so that "a send arrives
during a held wait" or "the front server restarts between the gate's yes and the connector's
report" is a sequence a test writes down, not a race it hopes to win.

### What only the session at the H2S can settle

What is known about the real H2S is one recorded status document, taken at 0 percent of a
print, and two observations from the one time the earlier code met the printer: that the
H2S names a print by the uploaded file's name without its extension, and that it answers
an upload with an error even when the whole file arrived, which is why an upload is
judged by the size the printer lists afterwards. Everything else is invented from those
and from Bambu's published tables: every sequence of status documents, the meaning of
every error code, and every timing.

The session at the H2S settles it, by keeping what the printer really sends: a paired
connector passes every message of the printer's on to the server but those that only repeat
the last one, where each is a line of the log ([Connector telemetry](#connector-telemetry), "The printer's own messages"), so
nothing is saved by hand at the printer. All of it needs a relay that the connector's
computer can reach:
the hosted front server (the plan's phase 3), or a front server started by hand. No connector
has yet reached a relay on another computer. Until the hosted front server exists, the
session runs the front server on the connector's computer itself, reached by the connector on that
computer's own address, so that nobody else on the printer's network can reach it, or on
another computer reached through a tunnel to its own address. A front server listening on
the printer's network needs no tunnel, but on one machine it signs in whoever opens its
address, so anyone on that network could pair, send and remove while it runs: that choice is
the owner's alone, for a network with nobody else on it, and is not recommended. The cases
to make at the printer are the owner's checklist,
[the session at the H2S](../docs/guides/session-at-the-h2s.md), which supersedes the walk
written earlier around saving the printer's status on the connector's computer. Each
thing to be learned is listed with what depends on it:

- **The first status documents after a start command**, one by one: how long the H2S
  takes to show a print, for a small file and a large one, and whether the previous
  print's end stays under the new name. This decides the
  [two limits that wait for the real printer](#two-limits-that-wait-for-the-real-printer)
  and whether the timed rule can stay.
- **Whether the H2S sends whole status documents or only changes**, how often an idle or
  paused printer sends anything, and whether it tolerates being asked for a complete one
  every 10 seconds. The figures for a fresh picture and for a silent printer are set
  from this.
- **What it reports while waiting for a person**: whether a pause, an open door or a
  filament run-out sets an error code, and whether it ever reports "failed" for something
  a person can clear, which would end a delivery job that should have waited.
- **Whether it accepts a start from its finished and failed states** with nothing cleared
  at its screen. If not, a printer whose print ended is not free until someone clears
  its screen, and the sentence after a failed or stopped print must say so.
- **What an idle H2S reports**, and any main state the table does not list, which as built
  refuses every send until the value is added.
- **Whether the upload and the removal of a file behave as the connector assumes**, since
  an upload is judged by what the printer lists afterwards: the format of the printer's
  file listing, and the version of the secure connection the upload goes over, either of
  which can stop delivery outright. The connector reports that version for every upload, so
  the session's log holds it, and every printer's log after it.
- **What the printer and the connector do when the network is cut** between the upload and
  the start, and when the printer is switched off during a print and on again: whether
  the rules of [How a start is decided](#how-a-start-is-decided-so-that-a-print-is-never-started-twice)
  hold against the real printer.
- **The printer's required mode**: whether the H2S in fact refuses a start from the
  connector unless it is in LAN-only mode with Developer Mode on, as the connector as built
  tells the administrator, and what the printer no longer does in that mode
  ([The printer's required mode](#the-printers-required-mode)).
- **The connector on Windows**, the likely system of the connector's computer: installing,
  pairing and running were done there on Sat 2026-12-05; what Windows does to a program
  reaching the local network when its firewall stands in the way is still unseen.

The printer's messages in the log then replace the invented scenarios, and the simulated
printer starts to prove something about the real one.

## What is built and what is not

**Built and tested, on the main branch.** The relay and the connector; delivery jobs with
progress reports through the delivery and the whole print; cancelling up to the start
gate; the start gate, the hold, the start note and the rule that an end counts only if it
is the end of this print; stop following; restarts of the connector and of the front server;
every error report; the simulated printer and its scenarios, with a whole delivery against
it from the pairing to a finished print; the upstream check and the command that takes a
new version of the printer library; every test on fake clocks and fakes that put the
network's events in order, the faults on the link between the halves and their random
sequences among them, and the check that no test waits on the wall clock
([No test waits on the wall clock](#no-test-waits-on-the-wall-clock)).

**Built, and run inside the front server.** The relay as the object the front server
runs in its own process, with its records in the store the front server gives it
([Records in a store the front server supplies](#records-in-a-store-the-front-server-supplies)),
and an answer for each of the page's printer requests in the page's contract's shapes.
With it, on both halves: pairing with a code typed once, the connector id kept for good, a
new code every fifteen minutes counted by both halves, and a pairing whose connector never
collects its token undone after fifteen minutes; a connector off for any time reconnecting
with its saved token; the held wait
and the three rhythms, with the random wait after a deploy
([The rhythms](#the-rhythms)); a print gone quiet after 40 seconds;
and how long a printer has been silent, written once into its record when the connector goes
offline and cleared at its next sync
([How long a printer has been silent](#how-long-a-printer-has-been-silent)). And the
relay's half of: the delivery job's record with the start gate's answer in it, read back
after a restart; the sliced file read through the front server at the connector's fetch,
with no copy of the relay's own ([The sliced file](#the-sliced-file)); Stop following
accepted from any user of the group; the sender, the plate's description, the end time and the
failed layer; a page finding its user's delivery job. And, on both halves: the
replacement of the relay's secret key, a connector on the previous key given a new token that
it saves, with a line in the log at each use of the previous key
([Replacing the relay's secret key](#replacing-the-relays-secret-key)); limits counted for
each user and each connector, and an offer for its address before the whole relay
([Limits on the rate of requests](#limits-on-the-rate-of-requests)); a deploy at any moment
of a delivery job leaving the print whole, the connector waiting for a relay that does not
answer, its fetch included; each connector's code id and build time on its screen and in the
log, and what each side can do named to the other with every request and answer, no
connector refused for the code it runs ([Connector versions](#connector-versions)); its lines handed to the front server's log,
with no secret in any of them
([The log, and connector telemetry](#the-log-and-connector-telemetry)); connector telemetry, each
connector's short reports about itself proven by its token, kept within their limits and
written in the log as the connector's ([Connector telemetry](#connector-telemetry)); the
printer's own messages passed on whole by a paired connector when the relay says to, but
those that only repeat the last one as the relay's filter says, held
while the server is away, the access code replaced in them, and kept within a size for
each message, for each request and for a day; the log files the running connector writes
on its own computer; no command that saves the printer's status there; and every
sentence, name and line of printer delivery said without the old words for users, the
connector named "the printer connector" and its computer "the computer the printer
connector runs on" in what a user reads, which never says that computer is beside the
printer; and a standing check, run by every component's fast suite, that the connector's
name of before its rename is in no file of the repository but the dated records and the
tests that look for it.

**Built: several printers and other Bambu Lab models, shipped Sat 2026-12-19.** Stage 2 of
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
built Thu 2026-12-17 and joined in printer delivery's own suite against fakes and the
simulated printer: up to twenty printer connectors for an Onshape group and ten printers for
each, paired, added, renamed and removed from the page, each decision holding through a
deploy, a restart and a lost request at any moment
([Printer connectors and printers](#printer-connectors-and-printers)); a printer's three
values passing through memory only; the day's ceiling on printer messages counted per
printer; the family table of the other single-nozzle Bambu Lab models with each model's
standing and the refusals at Send ([Which printers are supported](#which-printers-are-supported));
one reading of the printer's report for every model on the connector's side
([One reading for every model](#one-reading-for-every-model)); and what a printer connector
of before does when it meets this release
([A printer connector of before, after the release](#a-printer-connector-of-before-after-the-release)).
Never run with two real printers, nor at any model but the H2S.

**Built: Prusa printers (Tue 2026-12-29).** A Prusa MK3S+ beside the Bambu Lab printers of a
printer connector ([A Prusa printer](#a-prusa-printer)), joined with the real page and front
server against a simulated PrusaLink. No real Prusa has been met. The
seven models with their own PrusaLink came the same day, on the same terms.

**Built: setting up, the screen, and from the log to a test.** The first part of
[the design of printer delivery after the first prints](../docs/specs/2026-12-03-printer-after-first-prints-design.md)
after the printer's own messages: the printer connector downloaded as one file from
PenguinSlicer with no sign-in, run with `uv`, fetching its code from PenguinSlicer at each
start and running its copy when it cannot; any address, plain or secure, with no redirect
followed; a pairing collected within six seconds, and the page asking every second for the
first report; the connection check with its six steps and its one sentence, its steps
reported to the server; the screen holding only what the person needs, dated, with
everything else in the log file and the server's log; and a stretch of the printer's own
messages from the server's log cut into a scenario of the simulated printer, which plays
whole messages.

**Built: while a print is going.** The next part of the same design: the printer's own
words for its faults, read from tables taken from Orca's repository and kept in this
repository; the connector reading only the printer's main state and passing on everything
else the printer reported, and the relay reading stages, faults, the wait for a person and
this print's figures from it, each reading a table the log can correct; the print card for
every user of the group, and how a print ended, with a stop at the printer's screen told as
a stop; and stopping a print from the page, from any user of the group, after its start is
allowed. Every reading of the printer these rest on is believed and not yet seen from the
H2S: the log of the copy the owner's connector talks to held none of the printer's messages
when they were built.

**Built: files, the nozzle and the filament source.** The last part of the same design. A
printed file is removed from the printer once its print has ended, by the printer connector
alone and only when the printer is free, at the relay's word
([Printed files are removed](#printed-files-are-removed)). The printer's status holds its
nozzle and its filament sources (the external spool and each slot of the AMS, with the
material, colour and name the printer reports); the sliced file says what the plate needs
(the filament's material, the nozzle's diameter and its flow); a send is refused when the
printer's nozzle is not the plate's, the sentence naming both; the user chooses which
source to print from, with one preselected; and the printer connector starts the print from
that source, and starts nothing if the chosen slot is found empty just before. A source
carries a warning when the material the printer reports for it is not the plate's, or the
printer reports none; the warning says what is wrong, then what to do (load the plate's
material, or correct or set the material on the printer's screen), and never stops a send.
A material a person set on the printer's screen counts as much as one read from a spool's
tag, for the external spool and the AMS alike, so a spool without a tag set to the plate's
material carries no warning. Materials are compared by name, ignoring case and nothing
else: PETG and PETG-CF are different materials. The printer also reports, for each spool, the
filament profile it was set to, and the sliced file says which profile the plate was sliced
for. The profile never warns: profiles of one material are taken as interchangeable (the
owner's decision; the real H2S reports its spools set to PETG as PolyLite PETG, while the
built-in default slices for Generic PETG, so a warning would show on every send). Filled
materials stay apart, since every carbon- or glass-filled PETG profile names its own
material (PETG-CF). The profile serves twice: the preselected source is one of the plate's
own profile where there is one, then any of its material; and the printer's status names
each spool's profile where the slice service's table of profile names knows it, so the page
can show "PolyLite PETG" rather than "PETG". No warning stops a send, since a person who
knows a slot's label is wrong may print from it on purpose.

There is one case where two profiles of one material are not interchangeable: Polymaker
G-Flex PETG, whose plates print at 245 °C where Generic PETG's print at 255 °C. The
printer's own list of filaments has no entry for it, so its spool has to be set on the
printer's screen to some other PETG entry, and nothing is built to tell it apart. If the
G-Flex slot were set to Generic PETG, it would be the first choice for every ordinary
Generic PETG plate, being the only spool of that plate's own profile, and such a plate would
print on G-Flex at 255 °C, 15 °C over Polymaker's range. So whoever loads G-Flex PETG sets
its slot, on the printer's screen, to a PETG entry other than Generic PETG. Set that way,
the G-Flex spool is one PETG spool among the others. The printer's first print from the AMS,
on Sun 2026-12-13, showed that the H2S unloads the filament back into the AMS during the last
layer, so nothing stays loaded after a print. So an ordinary PETG plate preselects the first
PETG slot in order, and the G-Flex slot only when it comes first or someone has loaded it by
hand; a G-Flex plate is preselected the same way. While G-Flex PETG is in the AMS, the
user checks the preselected spool at every send and picks the right one. The log records
every send's preselection and the spool actually sent, so how often the preselection is
wrong can be read from it ([The log, and connector telemetry](#the-log-and-connector-telemetry));
whether to change the rule waits for that evidence.
Every reading of the printer these rest on is believed, as above, and is written as a table
the owner's calibration run at the H2S corrects without a change of code.

**Built: the first calibration run, from the H2S's first real print (Sat 2026-12-05).** The
print showed the main state, the steps of the preparation and their order, the figures and
how a finished print ends, now marked seen in the relay's tables
([what the H2S sends](../docs/orchestration/printer/h2s-messages.md)). It also showed two
faults on the card, put right in the same change: the card followed the main state, which
reads "running" through the preparation, so it showed Printing while the printer homed and
never lit Heating; and it said "not known yet" for the layer and the time for six minutes
while the printer sent them. The delivery job now has the stage Preparing, read from the
class of the printer's step, and the figures are this print's from its first step. With
them: the table of steps completed from the sources, the loaded spool read from the
extruder's own field (the H2S with no AMS reported the AMS's first slot in the older one),
an AMS HT slot's presence read from the field Orca reads, and a printer paired by its
address named by its model.

**Built: the last print's ending and the printer's state (Tue 2026-12-08).** The relay's
part, against fakes and four scenarios of the simulated printer: an idle printer is free
whatever its last print did; the last ending, from a delivery job, a print seen at the
printer or the printer's word alone, kept in the printer's record with its two
moments; the printer notice; and their lines in the log
([its section](#what-the-printer-can-do-now-how-its-last-print-ended-and-a-message-on-its-screen)).
Not yet seen at the H2S.

**Built: what the front server needs to send printer delivery to Sentry (Wed 2026-12-16).**
The relay's lines say whether each failure is the user's or the service's, name an
exception's kind and where it arose, report a delivery job's progress every minute while
its file goes to the printer and every ten minutes while it prints, and warn when a
connector's printer messages near their day's ceiling; the relay can say which serial
numbers, addresses and access codes it holds and when its last round finished
([The log, and connector telemetry](#the-log-and-connector-telemetry)). Neither half talks to
Sentry; the front server sends for both. Tested in printer delivery's suite and, joined with
the real front server's sending, in the front server's; nothing has been sent to the real
Sentry yet.

**Joined, on one machine against the simulated printer.** The front server's command runs
the relay; the joined suite starts the real front server, the real slice service, the
real connector and the simulated printer, each by its own command, and drives them over HTTP
and with the real wizard in a browser. It is a short smoke run of only what real processes
show: pairing from the code the connector shows, a plate sliced, sent and followed to a
finished print, a restart of the front server while a print runs, the connector's
reports about itself and the printer's messages in the log folder with no secret in them,
and the printer connector's file downloaded from the real front server and run with this
machine's own tool for running it, as far as a paired connector, with that tool given the
connector's dependencies from a folder on the machine in place of the public package index.
Every other rule (the refusals, cancels, a print gone quiet, removals, restarts, a
replaced key, a pairing that fails at the access code, what the connector's screen holds
across a restart of the front server, the file brought up to date and running its copy when
the server is out of reach) is tested once, in this component's everyday tests on a fake
clock or against the simulated printer. No joined
test waits on real time: the connector's offer of its code, how often it looks at the printer,
its syncs while it sends a print and while a print runs, its look for the print after starting
it, its wait after a restart of the front server and its first wait after a request that failed
are each a setting of the connector's that the joined run shortens to a few hundredths of a
second, the defaults unchanged and none of them shown in the connector's help; the relay's
limits on requests a minute are raised for that run to match. On the wizard's side, the
printer-status icon, pairing in the printer details, Send, the print card and the
last-print note are built and walked over that chain ([the wizard's guide](../wizard/README.md)).

**Not built.**

- The session at the H2S, and the printer's real messages in place of invented scenarios:
  the owner's checklist is [the session at the H2S](../docs/guides/session-at-the-h2s.md).
- Profiles for a printer with a standard nozzle. Every printer in the catalog is sliced for
  a high-flow nozzle today, so a printer that reports a standard nozzle is refused every
  send until such profiles exist.
- If the H2S turns out to ignore the slot the start names, sending on with the Send step
  saying which source will be used is the owner's to ask for; until then the log says when
  a printer drew from another source.

**Done at the real printer.** Run against the H2S, with the connector on a Windows
computer on another machine, on Sat 2026-12-05
([the record](../docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md));
reached through Cloudflare and Railway by the shop's connector since Sun 2026-12-06, its
telemetry and the printer's messages in the hosted log. **Never done.** The hosted front
server's memory with fifty held syncs is unmeasured.

**Not handled, by design.** Pausing a running print, or resuming one, from PenguinSlicer. A
queue of prints. Checking the printer's certificate beyond the serial number it names.
Starting the connector at boot. Printers with two nozzles.

## What is undecided or unmeasured

Each item says what is to be decided or learned, why it matters, the options with what
each costs a user, and a recommendation; an item that waits for a measurement says what
decision depends on the result. How a measurement is made and how a thing is built are
in [README-details.md](README-details.md). The first group is undecided in the design;
the second waits for a measurement. What is built for each item is its recommendation, but
where an item says otherwise; the owner may overrule any of them. Where a recommendation
is a name or a shape that passes between components, the contracts fix it
([the printer's requests](../contracts/wizard-front-server.md#the-printer-from-phase-5)),
and a ruling against it changes the contract with it.

### Undecided in the design

#### Clearing the recorded time of silence

The rule for [how long a printer has been silent](#how-long-a-printer-has-been-silent)
records the time of a connector's last sync when the connector goes offline. To be decided:
whether the relay clears that time when the connector syncs again. It matters because a
time left in the record after the outage is over can be shown wrongly: if the front
server restarts and that connector then goes silent for good, the wizard would say "Not
heard from for 3 weeks" of a connector heard a minute before the restart.

- **Clear it when the connector returns.** A second write to the state bucket for each
  outage; a connector on a computer that sleeps every night costs two writes a day. A
  clearing write that fails leaves the old time behind, so it is tried again on the
  connector's following syncs until it succeeds.
- **Never clear it, and trust a recorded time only if the relay wrote it since it
  started.** No second write. After a restart every silent printer reads "for at least"
  the time since the restart, so the exact "The printer connector has been offline for 3 weeks" is lost at every
  deploy, which defeats the purpose of recording it.

Recommendation: clear on the connector's return, and try a failed clearing again on the
following syncs. The writes are few and tiny, and the sentence a user reads is then
right in every case but a restart inside the seconds of a failing write. What is built is
that recommendation.

#### Unpairing while a delivery job has not ended

Decided by [the design of several printers](../docs/specs/2026-12-15-several-printers-design.md),
which replaces unpairing with the removal of a printer or a printer connector, and built: a
removal is never refused for what the printer is doing. It ends each print not yet started
with a sentence naming who removed the printer, and a print going at the printer goes on
printing, no longer followed, its sender told to look at the printer's screen
([Removing a printer or a printer connector](#removing-a-printer-or-a-printer-connector)).
An Onshape group whose connector's computer died during a print can remove it at once.

#### Pairing again: three cases

Decided by [the design of several printers](../docs/specs/2026-12-15-several-printers-design.md),
and built ([Pairing](#pairing)): an Onshape group may pair a second code, which pairs a
second printer connector; the pair command at a paired connector asks nothing, makes a new
code and keeps the printers, and the answer to the pairing says which of them stand; and a
pairing whose token is never collected is undone after fifteen minutes, the pairing it
replaced put back.

#### A connector paired into a second group

Decided by [the design of several printers](../docs/specs/2026-12-15-several-printers-design.md),
and built: the typing is never refused, and the first Onshape group's pairing is not ended.
Its printer connector stays listed there, offline, with its printers, until a user of that
Onshape group removes it; the connector keeps the printers of the first pairing in its settings but
uses none of them for the second Onshape group until they are added there
([Security](#security)).

#### Connector versions

An installed connector may be much older than the relay, and the design's only rule is that
the relay may add to what it sends a connector and never remove or change what an installed
connector relies on. To be decided: how an installed connector is brought to a new version,
whether the relay can tell which version a connector runs, and what the relay does about a
connector too old to be safe. It matters because a fault found in the connector stays on
every computer it was installed on. Known: the connector names itself and its code with
every request; installing a new version is the
administrator installing again from a terminal
([What the administrator does, once](#what-the-administrator-does-once)); the connector is
to be rewritten later as a single executable, which changes how it is installed.

- **Nothing more.** Every fix to the connector reaches a printer only when its
  administrator happens to install again, and the owner cannot see who has not.
- **The relay records each connector's version** in its log and in the printer's status,
  and the wizard's printer details tell the group when its connector is older than the
  current one, with how to install the new one. One field and one sentence; no connector
  is refused.
- **The relay also refuses a connector below a stated version**, with a line on the
  connector's screen saying to install the new one. This is the only way to withdraw a
  connector with a dangerous fault, and it takes a group's printer offline until someone
  acts.
- **The connector updates itself.** No person involved; it means a program on a stranger's
  computer that fetches and runs new code, which is a security design of its own.

**The single executable is built** since Wed 2026-12-23: the same printer connector rewritten in Rust,
for Mac, Windows and Linux, with nothing to install beside it. It brings itself up to date at each start,
and while it runs once it has nothing to do.
[Its own page](connector-rust/README.md) says how. It printed at the H2S on Mon 2026-12-28.

Recommendation: record and show the version, keep the refusal as a rule that is built
but set to refuse nothing, and leave self-updating to the design of the single
executable.

What is built departs from that recommendation in one thing, by
[the design of printer delivery after the first prints](../docs/specs/2026-12-03-printer-after-first-prints-design.md):
there is no refusal, and since Sat 2026-12-05 there is no version number either. A version
number that a person had to raise by hand stayed the same through a day of fixes, so a
connector started again with new code still showed the old number. In its place the
connector is known by two things that change by themselves when its code does: its code
id, twelve letters and digits worked out from the code itself, the same for the same code
on every computer; and its build time, when the last change to that code was committed, or
"not known" when the server that hands the code out cannot tell. The connector shows both
on the first line it prints at each start ("The printer connector (code fd9f31483dc2,
built Sat 2026-12-05 14:03 PST) is running for PenguinSlicer at …"), and when it is asked
for its status. It sends both with every request; the relay writes them on the lines of
its requests, and the front server writes on its own first line the code id and build time
of the code it hands out, so the two can be compared. Neither decides anything. What decides is what
each side says it can do: with every request the connector names the newer things it can
do, with every answer the relay names its own, and each uses a new thing only when the
other has named it. A connector that names fewer than the relay is called out of date in
the printer details, with how to bring it up to date, and keeps working with what it can
do, with one exception: a connector that cannot serve several printers is given no print
and must be restarted
([A printer connector of before, after the release](#a-printer-connector-of-before-after-the-release));
a connector the relay has not heard from since it started is not called out of date. A connector is
brought up to date without installing again, as built: the downloaded file fetches the
connector's code from the PenguinSlicer it came from at every start, so stopping it and
starting it again is all there is to it, and the code id on its first line says whether
the start picked up the new code. A connector of before code ids keeps working against a
relay of now, which shows its code id and build time as not known; a connector of now
against a relay of before shows there as an unknown version.
The fetch is the self-updating the list above weighs, decided by the owner: the code
comes only from the address the administrator downloaded the file from, never from a
redirect, and over a plain address it is fetched unencrypted
([Security](#security)).

#### The rate limits

The design says for whom requests are counted
([Limits on the rate of requests](#limits-on-the-rate-of-requests)) and gives one
figure, sixty offers of a pairing code a minute for the whole relay. To be decided: the
figures for a user, for a connector and for wrong pairing codes. They matter in two
directions: too loose, and one broken page or connector can load the front server or guess
at pairing codes; too tight, and a user doing nothing wrong is told to wait.

Recommendation: 120 requests about the printer and 10 sends, cancels or stop-followings
a minute for each user, and 120 syncs and 60 other requests a minute for each connector. A connector taking a delivery job syncs sixty times a minute, so 120
leaves a factor of two. For wrong pairing codes, ten a minute for each user: with forty
random bits and a code that lasts fifteen minutes, that is 150 guesses at a code, which
leaves guessing hopeless, and a stricter limit costs a user who mistypes. The sentence a
user over the limit reads is printer delivery's to write, and it names the wait the
figure gives; with ten a minute it is of this kind, which the wizard's guide quotes as
its example: "Too many wrong codes. Wait a minute, then try again."

A send repeated while its print is live (below) starts nothing, so it is not counted among
the ten sends: it is counted with the user's status requests, 120 a minute, since it costs
what a status request costs. The front server stores the sliced file afresh only for a send
that is not a repeat, so a page that resends without pause writes nothing to the state
bucket and is stopped at 120 a minute.

What is built is that recommendation, each figure a setting
([Limits on the rate of requests](#limits-on-the-rate-of-requests)).

#### A send repeated while its delivery job is live

To be decided: what a second send of the same sliced file by the same user is answered
with while its delivery job has not ended. It matters because the wizard retries a
request whose answer it did not receive, and a user may press Send twice: a refusal would
show an error for a send that worked.

- **Refuse it** with "a print is already being sent". The user reads that a print is
  already being sent, of their own print, and the page must work out that the refusal is
  harmless.
- **Answer it with the delivery job already under way.** The page follows that delivery
  job as if its first answer had arrived. The cost is one more rule in the relay; the
  risk it must not create is a second delivery job, which the rule of one delivery job
  at a time already prevents.

Recommendation: answer the repeat with the delivery job already under way.
[The wizard's guide](../wizard/README.md#what-the-wizard-asks-of-the-front-server)
relies on it, since it requires that every request can safely be sent twice. What is
built is that recommendation.

#### How the connector's fetch of the sliced file is authorised

The connector fetches the file from an unguessable address that is its whole authority,
with no token, and fetches are counted for each network address. To be decided: whether,
now that the relay reads the file from the store, the fetch also requires the connector's
token. It matters because the fetch is the one request that
hands out a group's sliced file.

- **Require the token.** Stricter; it costs a change to an exchange that installed
  connectors already use.
- **Keep the unguessable address.** Simpler; whoever learned such an address would get
  one group's sliced file and nothing else.

Recommendation: keep the unguessable address and the count for each network address.
What is built is that recommendation.

#### A delivery job's deadlines across a restart

Three limits run on a delivery job: 3 minutes to be collected, 15 minutes from
collection to the start gate (which is also when an unanswered cancel takes effect), and
a day of unbroken staleness. To be decided: what a restart of the front server does to
each. It matters because the project deploys continuously, so a restart in the middle of
any of them is ordinary.

- **The limits start again at each restart.** Nothing more is written to the record. A
  delivery job nobody collects could outlive several deploys, with Send disabled for the
  group meanwhile.
- **The 3 and the 15 minutes run on.** The delivery job's record holds when the
  delivery job was sent and when it was collected; both moments are already writes, so
  it costs nothing further.
- **The day runs on as well.** It counts staleness, which changes with every sync, so
  the record would need a write each time a delivery job turns stale and each time it
  turns fresh.

Recommendation: the 3 and the 15 minutes run on, from the two times in the record; the
day starts again at a restart, which can only lengthen a limit whose purpose is that no
delivery job lives for ever. What is built is that recommendation.

#### What the wizard's guide asks of printer delivery

Two items are owned by the wizard's guide, with their options there. Each would change
printer delivery, so each is noted here with the same recommendation.

- **A print that is no longer followed.** After Stop following, or after the relay gives
  a delivery job up after a day, nobody knows how the print ended
  ([Stop following](#stop-following)). To be decided: what the printer-status icon and
  the printer details then show. Recommended in the wizard's guide: the relay reports
  that ending apart from a failure at the printer, so that the wizard can say that how
  the print ended is not known and never that it failed
  ([After a print is no longer followed](../wizard/README.md#after-a-print-is-no-longer-followed)).
  What is built is that recommendation: the delivery job ends as stopped following or
  given up, and the wizard says that how the print ended is not known.
- **Who writes the one-line description of a plate.** Recommended in the wizard's
  guide: the front server writes it from the plate configuration and hands it to the
  relay with the send, so that no panel shows text a page made up; the relay only keeps
  it in the delivery job's record
  ([Who writes the one-line description of a plate](../wizard/README.md#who-writes-the-one-line-description-of-a-plate)).
  What is built is that recommendation.

### Waiting for a measurement

#### The two timed limits on a start

To be learned at the session at the H2S: how long the H2S takes to show a print it
accepted, and whether it keeps the previous print's end under the new file's name. Why
it matters: the two cases in which the timed rules could lead to a second start command
are described under
[Two limits that wait for the real printer](#two-limits-that-wait-for-the-real-printer),
and neither can happen if the H2S shows a print within seconds and drops the previous
end at once. The decision that depends on it: whether the timed rule stays, or gives way
to a rule that ends an uncertain delivery job as "outcome unknown" and holds the printer
until a status document or a person shows it is clear, at the cost of a manual step for
users after every uncertain start. Recommendation: keep the timed rule unless the
measurement shows the H2S slow or keeping an old end.

#### The printer's required mode

The requirement as built: every printer is in **LAN Only Mode with Developer Mode on**,
both set at the printer's own screen. The H2S printed from PenguinSlicer in that mode on
Sat 2026-12-05. For the other models the requirement rests on Bambu Lab's blog of Mon
2025-01-20, which names Developer Mode for the X1, P1, A1 and A1 Mini, and on third-party
guides for where each switch is on each family's screen; the P2S ships with Developer
Mode, by a guide. What the modes cost (believed from Bambu Lab's posts and a third-party
guide: the printer no longer reaches Bambu Lab's cloud or the Bambu Handy app, and no longer
updates its firmware by itself) and where to set them on each family's screen is the
documentation page [Printer models and nozzles](../docs/user/pages/printer-models.md),
which Add a printer links to; its section
[If a print does not start](../docs/user/pages/printer-models.md#if-a-print-does-not-start)
covers a printer whose firmware asks for signed commands. Three things on the page say when
the mode is off: an addition whose printer answers but sends no status ("Check that LAN Only
Mode and Developer Mode are on."); a start the printer refuses because it could not verify
where the command came from, which ends the print with the same advice and the link "How to
check"; and a warning on a printer whose report shows it may take only signed commands,
which refuses nothing. To be learned: whether each believed model refuses a start outside
that mode as the H2S is believed to, which its first prints show
([Which printers are supported](#which-printers-are-supported)). The decision that depends
on it: whether the requirement stays for every model. If the cost to an Onshape group is
high, the alternative is a connector that prints through Bambu's own services, which is a
different design. Recommendation: keep the requirement.

#### Progress streams through Cloudflare and Railway

To be learned, with one slice on the hosted service in phase 3: whether Cloudflare and
Railway pass a progress stream on without holding its reports back, which neither
promises. The item is one for every progress stream and is the front server's
([Whether progress arrives as it is sent](../front/README.md#whether-progress-arrives-as-it-is-sent));
what follows is printer delivery's part of it. Why it matters: a page follows a print on
a progress stream, and if either holds the stream back, the page asks for the latest
progress report every second or two instead, which the relay already answers. A user
would see the same progress, a second or two later. The decision that depends on it is
in the limits on the rate of requests: a page asking every second uses 60 of the
recommended 120 status requests a minute for each user, and two pages of one user use
all of it ([The rate limits](#the-rate-limits)). Recommendation:
if asking proves to be needed, count those requests apart from the status requests.

#### Every timing that concerns the printer

To be learned at the session at the H2S: how often the real printer sends its status
documents, idle, printing and paused, and how quickly it shows a change. Why it matters:
five figures are guesses until then, namely the 15 seconds for which a picture is fresh,
the minute before "start not shown yet", the five minutes of watched time without the
print, the two minutes before a left-over end can count, and the minute of a silent
printer. The decision that depends on it is each figure: too short, and good prints are
reported as not started or as stale; too long, and the printer is unavailable for
longer after anything uncertain.

#### Whether Cloudflare challenges a connector

To be learned, as soon as the front server is hosted (the plan's phase 3) and before
the session at the H2S: whether Cloudflare's protection against automated clients ever
answers a connector with a challenge page meant for a browser. The connector already
recognises such a page and says so in its log. Why it matters: a challenged connector
cannot sync, so its printer reads Not connected for no fault of the group's. The decision
that depends on it: whether the connector's requests need an exception at Cloudflare.

#### Windows

To be learned at the session at the H2S: whether the connector installs, pairs, runs and
finds the printer on Windows, where nothing of it has run. Why it matters: Windows is
the likely system of the connector's computer. The known risks are `uv` and the
downloaded file under Windows, the folder the connector keeps its files in, file names
that the printer or Windows will not accept, what Windows does to a program reaching the
local network (the connection check's second step has no evidence for Windows yet, and the
first run there fills it in), and finding the printer through the Windows firewall, for
which a typed address is the fallback. The decision that depends on it: whether Windows can be named as
supported when the first group pairs, and how much of the administrator's setup must
change for it.

#### Capacity

Two things were never measured. The first is the front server's memory with fifty held
syncs, on which the figure of about fifty idle connectors depends; it is the front
server's item ([The front server's memory](../front/README.md#the-front-servers-memory)),
to be learned on the hosted front server before that figure is relied on. The
second is how long the fetch and the upload of a sliced file take on a real link and a
real H2S, for a file of the usual 14 MB and for one of the largest allowed, 50 MB. It
matters because it is how long a user watches "Sending", and it decides whether three
attempts at each and the 15 minutes from collection to the start gate are enough for
the largest file.
