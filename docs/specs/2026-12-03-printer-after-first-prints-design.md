# Printer delivery after the first prints at the H2S: design

Written Thu 2026-12-03, Pacific time, from the owner's first setup of the daemon beside the
real H2S, the two prints sent that evening and the design discussion that followed, and
revised the same night after two adversarial reviews. It gives no time estimates.

**Read after:** [the plan](../plans/penguin-slicer-plan.md) and
[printer delivery's guide](../../delivery/README.md), whose terms it uses. What happened at
the printer, with its figures, is in
[the record of the first setup](../orchestration/printer/first-setup-at-the-h2s.md); this
document does not repeat it.

**How to read it.** The first part, up to and including
[Choices that are the owner's](#choices-that-are-the-owners), is for the owner: what a user
sees, what was decided, and two choices still open. The rest is for the builder and the
reviewer. Every section describes the design as it is to be; what that changes in the code
and the documents as built is in one section, [What this changes](#what-this-changes).

## What it is for

After this work a person with only the page
[How to pair a printer](../guides/how-to-pair-a-printer.md) sets the printer connector up
and prints without help, and when something goes wrong PenguinSlicer says what, as
specifically as the printer's own screen does.

It is done when the owner repeats the evening's walk (set up, pair, send, a print that
waits for a person, a stop, a second send) and each fault the record lists is gone, and
when a plate has been printed from a chosen slot of the AMS.

## Terms

Added to the plan's terms.

| Term | Meaning |
|---|---|
| **printer connector** | The name a user reads for the daemon, in every sentence of the wizard, of the page "How to pair a printer" and of the daemon's own screen. "Daemon" stays the term in code and in documents for builders, this one included. |
| **filament source** | One place on the printer a print can draw filament from: the external spool, or one slot of the AMS (the printer's unit that holds several spools and feeds one of them). |
| **fault** | Something the printer reports as wrong, by a code: an error of the print, or one of its health reports. |
| **print stop** | One user's request that one print be stopped. Not the relay's own stopping for a deploy, and not "Stop following". |
| **printer's status** | What the front server gives the page about the printer: its state, the print on it, and from this design its nozzle and its filament sources. |

## The principle: the daemon does as little as possible

Code on a stranger's computer is harder to change than code on the server. So the daemon
does only what must happen where the printer is, and the server does the rest.

**The daemon keeps** talking to the printer; the rules that must hold while the server
cannot be reached (a print is never started twice, a print stop reaches only its own
print, a file is never removed while it prints); the little reading of the printer those
rules need (whether a print is going, waiting, ended or absent, which print it is, and
whether what it knows is whole and fresh); and the connection check.

**The relay owns** everything a user reads: what a stage is called, what a wait or a fault
means, which figures belong to this print, whether a plate suits the printer, and every
sentence about a print. The daemon passes on what the printer reported, as reported, and
the relay reads it.

A change that could be made on either side is made in the relay. A reviewer of a change to
the daemon asks why it could not be the relay's.

```mermaid
flowchart TB
    pr["printer"] -->|"status documents"| dm["daemon"]
    dm -->|"the printer's report, as reported"| rl["relay"]
    rl -->|"meaning, sentences, fault messages"| fr["front server"]
    fr --> wz["wizard"]
    wz -->|"send from a filament source, print stop"| fr
    fr --> rl
    rl -->|"job, filament source, print stop, files to remove"| dm
    dm -->|"upload, start, stop, remove"| pr
```

## Setting up

### One file, short commands

A person downloads one file, `connector.py`, into any folder and types
`./connector.py pair --backend ADDRESS`, then `./connector.py run` (on Windows,
`uv run connector.py` with the same words after it). The file is a launcher of a few lines:
it fetches the daemon and runs it, and the daemon keeps its settings in a folder beside the
file. It needs `uv` and nothing else installed by hand.

Each start fetches the daemon as the repository's main branch has it, so bringing the
daemon up to date is stopping it and starting it again. With no network, a start runs the
daemon it fetched last, so a printer on a network cut off from the internet still prints
from a relay it can reach. The first start needs the network.

An address on the computer itself (`http://127.0.0.1` or `http://localhost`) needs no
further option; any other address that begins `http://` is still refused without the
option for trying PenguinSlicer out. Every sentence that tells a person what to type gives
these commands.

### The connection check

**The connection check** is the series of steps by which the daemon finds the first thing
that keeps it from the printer, and says that one thing. The pair command runs it when the
printer does not answer; the status command runs it always. No step's failure is reported
under another's words.

| Step | A failure says |
|---|---|
| Reach the printer's two ports | This computer cannot reach the printer at that address: the printer is off, the address is wrong or has changed, or this computer is on another network |
| The operating system's permission | On macOS, when the daemon is refused with "no route" and the system's own tool opens the same port: macOS is keeping this program from the local network. Either the terminal app is not allowed under Privacy & Security, Local Network, or this window belongs to a session (tmux, screen) older than the app that started it; run the printer connector from a new window |
| The secure connection | The secure connection failed, with the reason |
| The login | The printer refused the access code |
| The first status document | The printer accepted the access code and sent nothing under this serial number: check the serial number, then that the printer is in LAN-only mode with Developer Mode on |
| The file port | The printer's file port refused the same login: a send would fail at the upload |

The macOS step blames macOS only on that evidence: the system's own tool reaches the port
and the daemon does not. That is what was seen on Thu 2026-12-03. When the pair command
hears no printer announce itself and this step finds the block, it says so before asking
for an address. No sentence of the daemon names a kind of network.

Each step's outcome is a telemetry report, from the pair command and from an unpaired
daemon too, so that a setup that failed on a computer nobody can see is read from the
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
date and time, to a log file in the printer connector's folder, which is kept to a stated
size by dropping its oldest part. The same events go to the server as telemetry, within
telemetry's limits, so that what the log file holds can be read from the server without
asking anyone for the file. While the server cannot be reached the log file has them, and
telemetry sends what it kept when the server answers again, as it does now.

### Pairing

How fast pairing completes is [a choice that is the owner's](#how-pairing-is-made-fast).
Under either option, once a right code is accepted the page asks for the printer's status
every second until the daemon has been heard from, for at most thirty seconds, and the
daemon syncs at once when it has its token.

## Sending

### What the printer has, and what the plate needs

The daemon passes on what the printer reports of its nozzle (diameter, material, standard
or high flow) and of each filament source (whether a spool is there, its material, colour
and name, whether the printer identified it, and which one is loaded in the nozzle). The
printer's status holds them.

What a plate needs travels with the sliced file's summary: the slice service, which knows
the profiles, writes the material of the plate's filament (the filament profile's type) and
the nozzle diameter the plate was sliced for. The front server keeps them with the sliced
file's details and gives them to the relay with each send. Printer delivery still never
opens a sliced file.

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
spool when the daemon is about to start, the send ends with a sentence saying so and
nothing is started.

When the printer has reported no filament sources, the Send step is as it is without them:
the line asking the user to check that the plate's filament is loaded, and a print from
the external spool.

The relay decides which source is preselected, whether a choice is allowed and what the
warning says, and gives them in the printer's status; the wizard shows them.

### The nozzle

When the printer reports a nozzle whose diameter differs from the one the plate was sliced
for, Send is off, with the relay's sentence naming both ("This plate was sliced for a
0.6 mm nozzle; the printer reports a 0.4 mm nozzle."). The relay refuses such a send, and
the page shows the relay's verdict and sentence; the rule is in one place. A nozzle the
printer has not reported is not checked. Whether the nozzle's flow is checked too is
[a choice that is the owner's](#whether-the-nozzles-flow-is-checked).

## While a print is going

### Only this print's figures

The layer, the layer count, the time left and the expected finish are shown only once the
printer has given them for this print; until then the card says each is not known yet. A
stage is ticked only when it has happened. A stage of the printer that the relay's table
does not list shows no words of its own, and its number goes to the log. The relay decides
all of this from the printer's report.

How the relay tells this print's figures from the previous print's is not known until a
recording shows a print's first status documents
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
before it answers, with who asked and when, so that a deploy does not lose it. The daemon
tells the printer to stop only when all of these hold: what it knows of the printer is
whole and fresh; the printer reports that print as going or waiting; and the daemon has
watched that same print without a break since before the print stop was asked. A daemon
that restarted in between cannot know that, and sends nothing. So a print stop cannot reach
a print that began later, even one of the same file.

**What happens to a print stop.**

| Case | What the user sees |
|---|---|
| The daemon tells the printer and the print ends | The card ends as stopped, by that user |
| Pressed before the printer shows the print | The daemon holds the print stop until the printer shows that print, then stops it |
| The printer is still printing thirty seconds after it was told | "The printer did not stop. Stop the print at the printer's screen." |
| The daemon could not act within a minute (silent, restarted, the printer not answering) | "The print could not be stopped from here. Stop it at the printer's screen." |
| The print ended by itself first | The print's own ending; the print stop is dropped |

The daemon tells the printer once for each print stop and says so to the relay; a print
stop that the daemon has acted on or that has lapsed is not given to it again. Each step
(asked, given to the daemon, sent to the printer, lapsed) is a line in the log with the
user, and the daemon's part is in its telemetry.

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

The daemon passes on the printer's error of the print and every health report, as numbers.
The relay looks each up in the table for the printer's model, which the first three
characters of the serial number name; the relay already has the serial number. A code the
table does not hold, or holds with no message (61 of the H2S's 5,222 entries), is shown as
the code alone. A printer whose serial number names no table gets codes alone.

No table of meanings is kept in the daemon, and no sentence that reaches a user is the
daemon's to write, except those of its own screen. Every line of the log that records a
print waiting, stopping or failing holds the printer's codes, and so does the daemon's
telemetry.

## Files on the printer

When a print ends, however it ends, its file is removed from the printer. The relay tells
the daemon which files to remove: those of this pairing's delivery jobs that have ended.
The daemon removes one only when what it knows of the printer is whole and fresh, no print
is going or waiting, no start is unsettled, and the file is not the one its note of a start
names. A file that could not be removed then is removed at the next such moment. The daemon
never removes a file the relay did not name. An upload that fails says that the printer's
storage may be full.

## The words a user reads

Every sentence a user reads, in the wizard, on the page "How to pair a printer" and on the
daemon's own screen and in its help, calls the daemon "the printer connector" and its
computer "the computer that runs the printer connector". None says "daemon", "the
PenguinSlicer program", "PenguinSlicer's printer program" or that the computer is beside
the printer. A test in each of the wizard, the front server and printer delivery reads
every such sentence for those words, as one already reads them for "student", "mentor" and
"team". The page "How to pair a printer" also says where the H2S's screen shows the
address, the access code, the two mode switches and the serial number, and what the
LAN-only mode gives up, as seen on Thu 2026-12-03.

## Recording the real printer

The daemon's record command saves every message the printer sends, as sent and with its
time. It is built first, because the facts in
[What is not yet seen](#what-is-not-yet-seen-from-the-h2s) have been read only in other
people's code.

One session at the printer, with the owner, records these cases:

1. a start after a finished print;
2. a print that waits because the plate is not in place;
3. a stop at the printer's screen, of a print that is going and of one that is waiting;
4. a print stop from PenguinSlicer, while the printer heats and while it prints;
5. a print from a slot of the AMS, and one from the external spool while the AMS holds
   the loaded filament;
6. the removal of a file just after its print.

Each recording becomes a scenario of the simulated printer in place of an invented one,
and the tests of this design run against them. A failure that is not a pause cannot be
made on purpose; the printer's codes in the log are what records the first one.

A recording holds serial numbers (the printer's and those of its units) and may hold the
access code. The record command replaces the printer's serial number and the access code,
which it knows, as it writes, and blanks every field known to carry another serial number.
The owner still reads a recording before it goes into the public repository.

## Choices that are the owner's

### Whether the nozzle's flow is checked

**What it is.** The H2S takes standard and high-flow nozzles, and a plate sliced for one
prints wrongly on the other. On Thu 2026-12-03 the owner chose that a nozzle whose diameter
or flow differs from the plate's blocks Send.

**What the code does today.** Nothing is checked. The stock profile "Bambu Lab H2S 0.6
nozzle" names both flows: its default is "Standard" and its own value is "High Flow". The
pinned Orca 2.4.2 slices that profile at the standard nozzle's speeds (outer wall 120 mm/s,
not 500), which [the plan](../plans/penguin-slicer-plan.md#known-future-work) lists under
"Profiles for the real printer". The owner's H2S has high-flow nozzles.

**The options.**

- **Check the diameter only, until the real profiles exist (recommended).** A user of the
  owner's printer sends as now. A plate sliced for standard flow goes to a high-flow
  nozzle unremarked, which is what happens today and prints well, only slower.
- **Check the flow against the profile's own value** ("High Flow"). The owner's printer
  passes. A group with a standard nozzle is blocked from every send with the stock
  profiles, rightly by the letter and with no way through but another profile.
- **Check the flow against the profile's default** ("Standard"). The owner's printer is
  blocked from every send.

**Recommendation.** The diameter only. The flow joins the check when the real profiles
settle which flow a plate is sliced for.

**Not known.** Whether the H2S reports its nozzle's flow at all; the recording shows it.

### How pairing is made fast

**What it is.** The wait between typing a right pairing code and seeing the printer's
state. The owner asked that it be nearly instantaneous.

**What the code does today.** Two waits. The daemon offers its code every thirty seconds
and collects its token only at the offer after the code is typed (up to thirty seconds;
six on Thu 2026-12-03 with the option that offers every six). The page then waits for its
ten-second ask of the printer's status (seven seconds that evening). The second wait goes
under either option, as [Pairing](#pairing) says.

**The options.**

- **Offer every six seconds (recommended first).** Six is the fastest the relay's limit of
  ten offers a minute for one address allows. A user waits at most about seven seconds,
  three or four as a rule. Nothing new is built: one figure changes.
- **Hold the offer open until the code is typed.** A user waits about two seconds. It
  costs a new kind of held request: only a daemon that asks is held (an installed daemon
  gives up after twenty seconds); a held offer is answered when the code is typed, when
  the relay stops for a deploy, or after fifty-five seconds; and since an offer carries no
  token, held offers are bounded, at most two for one network address and ten for the
  whole relay, past which a daemon falls back to its timer and a line is logged. Ten
  threads are outside the fifty held syncs and forty progress streams the front server's
  hundred threads were sized for, and until phase 3 gives the relay the real address of a
  daemon behind Cloudflare, every hosted daemon shares one address and so two held offers.

**Recommendation.** Six seconds now. Hold the offer later if seven seconds proves too
long in use, when phase 3 has the real address.

**Not known.** Whether a held request survives Cloudflare and Railway for fifty-five
seconds; the same is unknown of the held sync and is phase 3's to measure.

## Security

- **Who may act.** Every user of a group may send, cancel a send, stop a print, pair and
  unpair. There are no permissions inside a group, and a group's users are trusted with
  its printer. Nothing here defends one user of a group against another.
- **The invariant this changes.** The guide says that everything the printer sends reaches
  the user only through the daemon's table of known values. It becomes: everything the
  printer sends reaches the user only through the relay's tables, or as one of a few short
  fields the relay cuts and cleans (a filament source's material, colour and name). A
  fault's words come from the relay's table by code, never from the daemon. The name the
  printer gives a print it was not sent by PenguinSlicer is not shown.
- **A hostile or broken daemon** can no longer put a sentence of its own before a user as
  the printer's. What it passes on of the nozzle and the filament sources is bounded in
  size, inside the limit a sync already has.
- **A print is never started twice.** Nothing here touches the start gate, the note of a
  start or the timed rules: the chosen filament source is one more thing the start command
  carries, and files are removed only when no start is unsettled.
- **The launcher runs the daemon as the repository's main branch has it.** A person who
  runs it trusts the repository, as one who installs the daemon from it does today. A
  daemon may therefore be newer than the relay it talks to for a moment, or older for a
  long time: each side says what it can do, and neither assumes
  ([Old and new together](#old-and-new-together)).
- **No secret in a log or a recording:** no access code, token or pairing code in any
  telemetry report, and the record command's replacement as above.

## New entities and identifiers

| Thing | What it is | Its form | Where it lives |
|---|---|---|---|
| A filament source's place | Which source a send prints from | "external", or the unit and the slot as the printer numbers them | In the send, the delivery job's record and the start command |
| A print stop | One user's request that one print be stopped | The print it names (the delivery job's id; for a print not sent from PenguinSlicer, the print the daemon is watching), who asked and when | The relay's store, until acted on or lapsed after one minute |
| A fault's key | What a fault table is looked up by | Eight hexadecimal digits for an error of a print, sixteen for a health report, in capitals, as Orca's tables key them; shown to a user in groups of four | The relay's tables |
| A model's table | Which fault table serves a printer | The first three characters of its serial number | The relay's tables |
| The ending "stopped" | A way for a delivery job to end, beside done, failed, cancelled, no longer followed and given up | Carries who stopped it: a user, or "at the printer". Its final state in the progress report is "cancelled", which that contract allows only once the work has stopped | The delivery job's record |
| What a plate needs | Written by the slice service, passed by the front server with each send | The filament's material and the nozzle's diameter | The sliced file's summary and details |
| An ability | Something a daemon or a relay can do, named: passing on the nozzle and filament sources, passing on fault codes, taking a print stop, removing named files, a held offer | A short fixed name; each side lists its own in every exchange | Nowhere kept: said each time |

## Old and new together

Each side lists its abilities by name in every exchange and uses a new thing only when the
other side has listed it. A version number decides nothing.

- **A daemon of the version before this work** goes on pairing, sending and reporting. For
  its printer the Send step offers no choice of filament source, the card offers no Stop
  print, faults are shown as that daemon words them, its printed files stay, and the
  printer details say that the printer connector is out of date, as they already do. The
  relay goes on reading that daemon's report until the owner sets the oldest daemon the
  relay accepts, which the relay already allows.
- **A daemon newer than the relay** uses nothing the relay has not listed.
- **A page of the previous version** against the new front server shows the print card as
  it did; it never sees a final state it does not know, since a stopped print's is
  "cancelled".
- **The daemon's files.** Run through the launcher, they are in the folder beside it. Run
  as before, they stay where they were. Nobody but the owner has an installed daemon, so
  nothing is moved.

## What is not yet seen from the H2S

Each of these is read in Orca's source (version 2.4.2 and its main branch) or in the
printer library, and has not been seen from the H2S. The recorded session settles each,
and until it has, the build treats each as believed.

| Believed | From | If it is otherwise |
|---|---|---|
| The status document carries the fault code the printer's screen shows, in its field for an error of the print | Orca's source. The code 0500-8061 was seen on the screen, never in a status document, and the log kept none | The lookup uses whichever field the recording shows |
| The printer reports its nozzle in two plain fields or in a nested list, and its filament sources in a list for the AMS and one for the external spool, with a field for the one that is loaded | Orca's source, which does not say which form the H2S sends | The relay reads both forms; with a third, no check of the nozzle and no choice of source until it is read |
| A stop at the printer's screen sets one of the two codes Orca's table words as a cancelling ("The task was canceled." and one more) | Orca's table. The stop of Thu 2026-12-03 ended as a failure | The ending is described by the fault and the time, as above |
| The printer stops a print on the message the printer library sends, which is plainer than the one Orca sends | The printer library and Orca's source | The session tries Orca's form; sending it means going past the library's own calls, as the daemon already does in one place, and the upstream check pins it |
| A print starts from a chosen slot of the AMS when the start command names it, and from the external spool when it names none, even with an AMS filament loaded | The printer library's start command and Orca's source | Sends go on as now, and the Send step says which source will be used |
| The printer lets a file be removed just after its print, and loses nothing it needs by it | Nothing | The file goes at the next free moment, or stays |
| What tells this print's figures from the previous print's | Nothing | The rule under "Only this print's figures" stays |

**Seen from the H2S on Thu 2026-12-03:** the upload over TLS 1.2; a start command taken in
LAN-only mode with Developer Mode on, from the finished state; a print shown within two
seconds; the status after a start still showing the previous print's layer and time; a
pause when the plate is not in place, with the screen's words matching Orca's table for
0500-8061; and macOS refusing the daemon the local network. The owner says the printer has
an AMS and that the evening's filament came from the external spool; neither is in a log.

**Not tried and not part of done:** Windows, where the firewall may play the part macOS's
permission did; a printer whose address changes after pairing, beyond the connection
check's sentence; and finding a printer again by its serial number.

## Failures a user can see, and their tests

Each is an error report with a stable code, named in the contracts' change, and a test
that produces it on purpose:

- a send refused for the nozzle's diameter;
- a send that names an empty or vanished filament source, or one that cannot be named;
- a print stop refused (nothing is printing; the print has ended);
- a print stop that lapsed, and "the printer did not stop";
- an upload that failed, saying the storage may be full;
- each step of the connection check, on the daemon's screen.

Tests on the fake clock reach: the minute after which a print stop lapses, and the thirty
seconds after which the printer is said not to have stopped; a print stop with the daemon
restarted, with the front server restarted, and with a second print of the same file
begun; a file not removed while a print goes, while a start is unsettled, and when the
relay did not name it; the page's asking every second after a pairing and its end; each
figure withheld until it is this print's; each row of the two tables of endings and of
print stops; the macOS step with the system's tool faked to succeed and to fail; a daemon
and a relay with each ability present and absent; the screen's lines, each dated, with one
line at the start and one at the end of a silence of the server however many tries it
held, and none holding a route, an id or a file's name; the log file kept to its size; and
the words test above. The
contracts' change comes first, after the record command, and fixes every name and shape
that passes between components.

## Adversarial review (folded in)

Two reviewers read the first draft against the code and against the printer, Orca, macOS
and `uv`, with the standing lenses. What they found and where it went:

| Finding | What changed |
|---|---|
| The principle claimed all meaning for the relay, while never starting twice needs the daemon's own reading | The principle now says what the daemon keeps and why |
| The front server holds only profile names and cannot say what a plate needs | The slice service writes it into the sliced file's summary |
| A print stop held for a minute could reach a second print of the same file | The daemon sends only for a print it has watched without a break since before the print stop was asked |
| The print stop across restarts, its acknowledgement and its lapse were not designed | The store, the table of what happens to a print stop, the log lines |
| "Exactly one button, no moment between" failed between the allowed start and the shown print | The change is at the allowed start, and a print stop pressed early is held |
| Only the sender had a way to cancel or stop | Every user of the group gets the card and what the request needs |
| The nozzle's rule and sentence were in two components | The relay decides and words it; the wizard shows it |
| The nozzle's flow is ambiguous in the stock profile | [An owner's choice](#whether-the-nozzles-flow-is-checked) |
| Held offers: threads outside the measured budget, no answer at a deploy, the proxy's address, installed daemons timing out; and a simpler way exists | [An owner's choice](#how-pairing-is-made-fast) |
| "Within two seconds" had no mechanism on the page | The page asks every second after a pairing; the daemon syncs at once |
| The ending "stopped" had no final state, and the icon would read Failed | Final state "cancelled"; the icon reads Free |
| The fault tables came from the slice service's command; the code was listed as seen in a status document | Printer delivery's own command and version; the code moved to "believed" |
| The launcher would run a cached daemon, fail with no network, and has no shebang on Windows | Fetch at each start, the last fetched without a network, the Windows command |
| One version number cannot say what a daemon can do | Abilities, listed by each side |
| Removing files by a name's pattern could take another daemon's upload or a person's file | The relay names the files; the daemon's conditions |
| The macOS step could blame macOS for a printer that is off | It needs the system's own tool to succeed |
| The invariant about the printer's text was changed without being named | Named under Security |
| Five recorded cases were too few, and removing one serial number too little | Six cases with their variants; the record command's replacement and the owner's read |
| "stop", "spool" and "picture" each named two things | print stop, filament source, printer's status |
| No codes or tests were named for the new failures | [Failures a user can see, and their tests](#failures-a-user-can-see-and-their-tests) |

Every lens had a finding or an affirmative pass in the reviewers' reports. This design adds
identifiers (above), changes a stated security invariant (above), and adds one step for the
owner: the recorded session at the printer.

## What this changes

In the documents and the code as built. Each is changed in the pull request that builds the
part it concerns.

| Where | As built | To be |
|---|---|---|
| [The plan, Cancellation](../plans/penguin-slicer-plan.md#standing-requirements) and [the guide, Cancelling](../../delivery/README.md#cancelling) | A delivery job is cancelled until the printer is told to start it and at no point after; stopping is done at the printer's screen | A print can be stopped from PenguinSlicer after its start is allowed |
| [The guide, Security](../../delivery/README.md#security), [the page's printer requests](../../contracts/wizard-front-server.md#the-printer-from-phase-5) and the relay | The guide says every user of a group may act; the contract and the code give a delivery job's id to its sender alone, who alone may cancel | Any user of the group may cancel a send or stop a print, and sees the card |
| The guide's invariant on the printer's text | Through the daemon's table | Through the relay's tables, as under Security |
| [The sliced file's contract](../../contracts/sliced-file.md) | Printer delivery "never needs to know the printer, filament, plate or nozzle"; the summary holds no material and no nozzle | It never opens the sliced file; the summary says what the plate needs |
| [The guide, Printed files left on the printer](../../delivery/README.md#printed-files-left-on-the-printer) | An open item, built as "leave them" | Removed, as above |
| The daemon's table of what the printer's values mean, the relay's eleven fault meanings and one stop code, and the code for a print stopped at the printer | In the daemon and the relay, marked provisional or invented; the daemon passes on only the worst health report | The daemon keeps only the classes its rules need and passes on every code; messages come from Orca's tables; a stop is an ending |
| The print card and the busy card | Show the printer's figures as given; tick every stage before the present one; join the stage's name to the wait; never read the printer's code; one card for the sender only | As above |
| The printer's status and the send request | No nozzle, no filament sources, no source chosen, no verdict | As above |
| The ways a delivery job ends | Done, failed, cancelled, no longer followed, given up | "Stopped" is added |
| The daemon's start command | The AMS always off | The chosen filament source |
| The daemon's screen while it runs | Every step, try and wait as a line with no date or time; a line for each failed try, holding the route; "nothing sent to print" while its own print goes; no log file | A few dated lines for the person, the rest in a log file and in telemetry |
| The pair and status commands | One answer to every failure; a sentence about school networks; no telemetry from pair | The connection check |
| The page after a pairing | Asks once, then every ten seconds | Every second until the daemon is heard |
| How the daemon is installed and named | `python -m pip install` and `python -m penguin_delivery_daemon`; "the PenguinSlicer program", "PenguinSlicer's printer program", "daemon", "the computer beside the printer" | `connector.py`, the only way the page "How to pair a printer" gives; "the printer connector" |
| A stage's label "is never renamed once released" ([the contract](../../contracts/wizard-front-server.md#the-printer-from-phase-5)) | Labels and seven contract examples say "beside" | Renamed now: no version has been released, and the rule holds from the first release |
| What tells the relay what a daemon can do | One version number | Abilities |
| The daemon's record command | Saves a merged picture, sampled twice a second | Saves every message as sent, with the replacement above |
| [The record of the first setup](../orchestration/printer/first-setup-at-the-h2s.md), items 1 to 13 | The list of what to build | Each is built by this design; its "other things found" are in the connection check and the page "How to pair a printer" |
