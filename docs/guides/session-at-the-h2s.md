# The session at the H2S: a walk

**This walk is superseded.** There is no record command any more: a paired, running
connector passes on every message the printer sends, and each is kept in the front
server's log folder. What to do at the printer is the list "After PR-3 is deployed" in
[the plan for printer delivery after the first prints](../plans/2026-12-04-printer-after-first-prints-plan.md#only-the-owner-at-the-h2s).
The steps below name commands and files that no longer exist; the page is kept until that
plan's last pull request (PR-15) replaces it.

**This walk has never been taken at a real printer.** It was written from the documents and
the code on `main` on Sun 2026-11-29 and then tried, step by step, against the simulated
printer on one machine ([the transcript of that trial](../orchestration/printer/records/printer-h2s-session-walk-trial.md)).
Each step says which it is:

- **Tried against the simulated printer**: the commands were typed as written here (with other
  ports and folders, since the machine was shared) and gave what this walk says should appear.
  What the real H2S will say may still differ; finding that out is the point of the session.
- **Only at the real printer**: nothing here can stand in for the step (the printer's screen,
  its menus, its network, a person pulling a cable).
- **Partly tried**: PenguinSlicer's side of the step was tried against the simulated printer,
  by the step's own commands or, where the step is done at the printer's screen, with a
  scenario of the simulated printer playing what the printer is assumed to do (each such step
  names its scenario), and gave what this walk says should appear; but the answer the step
  looks for exists only at the H2S. Each says what of it was not tried.

The session is planned in [the plan's phase 5](../plans/penguin-slicer-plan.md#phase-5-the-real-printer):
one session at the H2S, with the connector saving every status document, gives the simulated
printer real sequences and measures what the rule after a start command depends on. What it
must settle is the checklist [Before trusting it at the H2S](../../delivery/README-details.md#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm)
in printer delivery's details, and the list [What only the session at the H2S can settle](../../delivery/README.md#what-only-the-session-at-the-h2s-can-settle)
in printer delivery's guide. Every line of both is a step below, though a few can be answered
only in part (the end of [The sheet](#the-sheet) names them); the sheet lists them again with a
space for the answer.

## Contents

- [What the session is, in short](#what-the-session-is-in-short)
- [What to bring](#what-to-bring)
- [Choosing where the front server runs](#choosing-where-the-front-server-runs)
- [Part 1: before the day, at home](#part-1-before-the-day-at-home)
- [Part 2: at the printer, before anything runs](#part-2-at-the-printer-before-anything-runs)
- [Part 3: the connector's computer meets the printer](#part-3-the-connectors-computer-meets-the-printer)
- [Part 4: prints started at the printer, recorded](#part-4-prints-started-at-the-printer-recorded)
- [Part 5: the front server, and pairing](#part-5-the-front-server-and-pairing)
- [Part 6: prints started by the connector](#part-6-prints-started-by-the-connector)
- [Reading the log](#reading-the-log)
- [When a step fails](#when-a-step-fails)
- [Stopping safely](#stopping-safely)
- [What to bring back, and where it goes](#what-to-bring-back-and-where-it-goes)
- [The sheet](#the-sheet)

## What the session is, in short

Everything PenguinSlicer knows about the H2S is one recorded status document (the small
message in which the printer reports its state) and two observations from the first hardware
test. Every sequence the simulated printer plays, every error code's meaning and every
timing is invented from those. The session replaces the inventions with what the printer
really does, in two halves:

1. **Prints started at the printer**, from its own screen, while the connector's record command
   saves every status document. This needs no PenguinSlicer server at all.
2. **Prints started by the connector**, sent from the wizard through the front server, with the
   record command running beside it where the printer allows two connections. This is what
   shows the first status documents after PenguinSlicer's own start command, the upload's
   secure connection and the printer's file listing: the plan names those three as the
   things that can stop delivery outright.

Connector telemetry (the short reports the connector sends the front server about itself) writes
most of the measurements into the front server's log as they happen, so most of what is to
be written down is also in the log folder you bring back.

## What to bring

- **The H2S**, switched on, on its usual network, with filament loaded and a clear plate. Know
  which filament is loaded: the plates sliced in the session must be sliced for it.
- **A network cable** for the printer if it can use one, so that its network can be unplugged
  and plugged back by hand (Part 6). If it is on Wi-Fi only, switching its Wi-Fi off at its
  screen does the same.
- **The connector's computer**: the computer that runs the connector, on the printer's network.
  Which computer, and whether it also runs the front server, depends on the setup chosen
  below. For the simplest setup it is a Mac with Apple silicon, or a Linux computer, that can
  run all of PenguinSlicer.
- **A Windows computer, if the connector is to be tried on Windows** (the likely connector's
  computer for real use, where the connector has never run). It runs the connector only.
- **This walk and [the sheet](#the-sheet)**, printed or on another screen.
- **A phone or camera** for pictures of the printer's menus and of its screen when it shows a
  fault: the pairing page needs to say where things are.

The printer's **access code** (the password the printer shows on its own screen for programs
on its network), its **network address** and its **serial number** are read from its screen
in [Part 2](#part-2-at-the-printer-before-anything-runs); nothing needs to be brought for them.

## Choosing where the front server runs

A print started by the connector needs a relay, and the relay runs inside the front server. The
connector only ever calls out: it must be able to reach the front server's address from the
printer's network. The hosted front server does not exist yet (hosting is phase 3 of the plan), and the
connector has no address of its own: its pair command is always given the address of a front
server you started, with `--backend`.

<a id="the-renaming-change"></a>**The renaming change.** The connector was changed while this
walk was written, and the change reached `main` on Sun 2026-11-29 (pull request #79): a connector
installed from `main` since then has it, one installed earlier does not. The change makes the
front server's address required (a connector from before it, given none, falls back to an
address where no PenguinSlicer runs), and has the connector
call itself "PenguinSlicer's printer program" and speak of "PenguinSlicer" on its screen where
it said "penguincam-printer", "backend" and "the relay". This walk calls it the renaming
change. Where the connector's screen differs on the two sides of it, the walk gives the new words
first and the old in brackets. Whichever connector you run, always give the pair command
`--backend`. These are the options.

```mermaid
flowchart TB
    subgraph A["Setup A: one computer"]
        a_connector["connector"] --> a_front["front server<br/>on 127.0.0.1"]
        a_front --- a_slice["slice service"]
        a_browser["browser"] --> a_front
    end
    subgraph B["Setup B: two computers"]
        b_connector["connector on Windows"] --> b_tunnel["SSH tunnel"]
        b_tunnel --> b_front["front server<br/>on 127.0.0.1 of the Mac"]
    end
    subgraph C["Setup C: on the network"]
        c_connector["connector"] --> c_front["front server<br/>on the network address"]
        c_anyone["anyone on that network"] --> c_front
    end
    a_connector --> printer["the H2S"]
    b_connector --> printer
    c_connector --> printer
```

**Setup A: everything on the connector's computer (recommended).** A Mac with Apple silicon or a
Linux computer on the printer's network runs the slice service, the front server, a browser
with the wizard, and the connector, exactly as
[the printer on one machine](../../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer)
runs them against the simulated printer, with the real printer in its place. Nothing listens
anywhere but on the computer itself, so nobody else on the network can reach the front server.
What it needs: the repository, `uv`, Node (for the wizard's tools), about 600 MB for Orca and
the environments, and that computer staying awake. This is the setup the trial followed.

**Setup B: the front server on a Mac, the connector on a Windows computer.** The Mac runs
everything of Setup A but the connector, still listening on its own address 127.0.0.1 only. The
Windows computer runs the connector alone and reaches the Mac's front server through an SSH
tunnel that it opens itself, so the front server is still reachable by nobody else. What it
needs beyond Setup A: Remote Login switched on in the Mac's settings (System Settings,
General, Sharing), the Mac's user name and network address, and Python 3.11 or newer on the
Windows computer (its own `ssh` command is built in). This is the only way in this walk to try
the connector on Windows with prints started by the connector. Not tried: there was no SSH server
where the walk was tried.

**Setup C: the front server listening on the network.** The front server is started with
`--host 0.0.0.0` and the connector is given `http://<the computer's network address>:8600`. It
works without SSH, but the front server runs with the development identity, which signs in
whoever opens its address: anyone on that network could pair the printer, send to it or
unpair it while it runs. Printer delivery's guide and details say the same: this setup is
the owner's choice alone, not a recommendation. Use it only on a network with nobody else on
it, never on a school's or a shop's shared network. Not tried.

**No front server at all.** [Part 3](#part-3-the-connectors-computer-meets-the-printer) and
[Part 4](#part-4-prints-started-at-the-printer-recorded) need none. If neither setup can be
made to work on the day, do those two parts: they give the recordings, the upload's secure
connection, the file listing and every timing of a print started at the printer, and leave the
first status documents after PenguinSlicer's own start command for another day.

## Part 1: before the day, at home

### 1.1 Get the code and install it

*Partly tried: each `make` command below ran without error in a copy of the repository that
already held Orca, so `make -C slice install` only checked the Orca in place; fetching Orca
into a fresh clone was not tried. The Windows routes were tried on Linux only.*

On the computer that will run the front server (Setup A or B), in a terminal, from a fresh
copy of the repository:

```
git clone https://github.com/6238/PenguinSlicer.git
cd PenguinSlicer
make -C slice install
make -C wizard install
make -C front install
make -C delivery install
make -C wizard build
mkdir -p /var/tmp/h2s-session
```

`make -C slice install` fetches Orca (about 506 MB) and checks it; `make -C wizard install`
checks that Node is new enough and fetches a browser used only by the wizard's tests. Every
command after this one is typed from the repository's folder (`PenguinSlicer`).
`/var/tmp/h2s-session` is the session's own folder: everything the session makes goes in it,
so nothing mixes with an earlier trial.

**On the Windows computer** (Setup B only), install Python 3.11 or newer from python.org,
ticking "Add python.exe to PATH". Then bring the connector across by one of two routes, and in a
PowerShell window type the commands of that route.

*Route 1, a copy of the whole repository* (cloned with `git`, or downloaded from GitHub as a
ZIP file and unpacked). In PowerShell, in the repository's folder:

```
py -m pip install .\delivery\connector
py -m penguin_delivery_connector --help
```

*Route 2, the connector's archive alone.* On the Mac, `make -C delivery connector-tarball` writes one
file into `delivery/dist/`: `penguinslicer-connector.tar.gz`, or `penguincam-printer-connector.tar.gz`
from a connector before [the renaming change](#the-renaming-change). Copy that file to the Windows
computer and, in PowerShell, in the folder that holds it (Windows 10 and later have `tar`
built in), unpack it and install the folder it unpacks to, which has the archive's name
without `.tar.gz`:

```
tar -xzf penguinslicer-connector.tar.gz
py -m pip install .\penguinslicer-connector
py -m penguin_delivery_connector --help
```

(From the older archive, type `penguincam-printer-connector` for `penguinslicer-connector` in the
first two lines.)

Then, by either route, make the session's own folder on the Windows computer, which every
Windows command of this walk names:

```
mkdir C:\h2s-session
```

The last command of either route lists the four commands `pair`, `run`, `status` and `record`.
*Route 2 was tried on Linux, with `python` for `py` and a slash for the backslash, into a new
Python environment: it worked and listed the four commands. Route 1 was tried on Linux the
same way. Never tried on Windows.*

**Write down:** whether the Windows install worked, and any message it printed.
**Settles:** "`py -m pip install .\delivery\connector` works in a fresh Python 3.11 or newer" on
the checklist's list for the connector's computer.

### 1.2 Rehearse the whole walk against the simulated printer

*Tried against the simulated printer: this is what the trial did.*

Before the day, take steps [3.1](#31-pair-the-connector-with-the-printer) and
[3.2](#32-ask-the-connector-what-it-sees), then [Part 5](#part-5-the-front-server-and-pairing) and
the first step of [Part 6](#part-6-prints-started-by-the-connector), once, with the simulated
printer in place of the H2S, so that the commands are familiar and the computer is known to
work. Part 5 has no pair command of its own: the connector's run command of 5.2 needs the
settings that the pair command of 3.1 writes, and without them it waits for ever for a
settings file that nothing writes.

Start the simulated printer in a terminal of its own:

```
uv run --directory delivery python -m simulator --scenario whole_print
```

It prints the serial number (`SIM00H2S0001`) and the access code (`12345678`), and the
address `127.0.0.1`. Then, in another terminal, type the pair command of 3.1 with
`--printer-ports 18883,18990` added at its end (the simulated printer's ports; a real printer
uses its own and never needs it):

```
uv run --directory delivery python -m penguin_delivery_connector pair --home /var/tmp/h2s-session/connector --backend http://127.0.0.1:8600 --dev --printer-ports 18883,18990
```

With `--printer-ports` the pair command does not listen for printers: it asks at once for the
printer's address, serial and access code; answer `127.0.0.1`, `SIM00H2S0001` and `12345678`.
Then follow 3.2, Part 5 and 6.1 as written. The simulated printer plays a whole print in
about twenty seconds, one status document every three seconds. Stop everything with Ctrl-C
afterwards and remove the rehearsal's folders, so the session starts clean:

```
rm -rf /var/tmp/h2s-session
mkdir -p /var/tmp/h2s-session
```

### 1.3 Read Bambu's documentation for the printer's mode

*Only at the real printer (reading, not trying).*

The connector needs the printer in its **LAN-only mode** with its **Developer Mode** on; the
connector says so when a printer does not answer it, because Bambu's firmware refuses a print
started by other software in any other mode. Read Bambu's own pages for the H2S on these two
settings before the day.

**Write down:** what Bambu says the printer stops doing in that mode (its cloud services and
its phone app are the likely losses), and anything it says about firmware updates in that
mode. **Settles:** the second half of [the printer's required mode](../../delivery/README.md#the-printers-required-mode)
(what it costs a group), which the guide recommends reading from Bambu's documentation.

### 1.4 Choose the parts to print

*Tried against the simulated printer (the small plate).*

- **A small plate:** the pulley in this repository,
  [contracts/examples/parts/real/pulley-v3.stl](../../contracts/examples/parts/real/pulley-v3.stl),
  in millimetres. It slices in seconds to a file of about 110 kB.
- **A usual plate:** parts that slice to about 14 MB, the usual size measured so far.
- **The largest plate:** parts that slice to close to 50 MB, the largest a plate may be.

The large plates take long to print. They are needed for the times of the fetch and the
upload, not for whole prints: each can be cancelled during its upload, or stopped at the
printer's screen once it starts.

## Part 2: at the printer, before anything runs

### 2.1 The printer's mode

*Only at the real printer.*

On the printer's own screen, find **LAN-only mode** and **Developer Mode** and switch both on.

**Write down:** the menus you went through, step by step (take a picture of each screen), what
the screen says when each is switched on, and the printer's firmware version (in its
settings). **Settles:** where the menus are, for [How to pair a printer](how-to-pair-a-printer.md),
which leaves them unwritten.

### 2.2 The access code, the address and the serial number

*Only at the real printer.*

Find on the printer's screen its **access code** (eight characters), its **network address**
(four numbers with dots, such as `192.168.1.40`) and its **serial number**. Keep the access code
off the sheet you bring back: write it on a separate slip and leave the slip at the printer.

**Write down:** where each is shown (menus, picture), the address and the serial number.
**Settles:** where the printer shows its access code, address and serial number, for the
pairing page.

## Part 3: the connector's computer meets the printer

Every command in this part is typed on the connector's computer. Each connector command is given
twice: first for a Mac or Linux computer, typed in the repository's folder, then for Windows,
typed in PowerShell. The two differ in more than their first words: every command for a Mac or
Linux computer names the connector's folder `/var/tmp/h2s-session/connector`, and every command for
Windows names `C:\h2s-session\connector`. Type each one as written. A connector command given another
folder, or none, finds no settings there: the status command then says "No config file at"
that folder and the record command "No usable config file at" it, each saying to run the
pair command with PenguinSlicer's address first.
The one exception is the second pair command of [3.1](#31-pair-the-connector-with-the-printer) on
Windows, which names no folder on purpose, to see where the connector puts its settings when it is
told nothing; its folder is removed at once and no other command uses it.

### 3.1 Pair the connector with the printer

*Partly tried: the simulated printer cannot announce itself on a network, so the trial typed
its address; listening for printers is only at the real printer.*

The pair command finds the printer and writes the connector's settings. It needs the front
server's address now, even though the front server is not started until Part 5. For Setup A:

```
uv run --directory delivery python -m penguin_delivery_connector pair --home /var/tmp/h2s-session/connector --backend http://127.0.0.1:8600 --dev
```

For Setup B on the Windows computer, after opening the tunnel of [step 5.1](#51-start-the-slice-service-and-the-front-server)
(the address is the same, since the tunnel brings the Mac's front server to the Windows
computer's own 127.0.0.1):

```
py -m penguin_delivery_connector pair --home C:\h2s-session\connector --backend http://127.0.0.1:8600 --dev
```

`--dev` allows a front server reached over plain HTTP; it is right here because the address
is the computer's own. `--home` names the folder where the connector keeps its settings, and
every later connector command of the walk names the same folder.

**What should appear.** For five seconds the connector listens for printers announcing
themselves on the network. If it hears the H2S it lists it with a number, its model and the
name its owner gave it: type the number. If it hears none ("No printers heard"), type the
address and then the serial number. Then it asks for the access code, connects, and waits up
to twenty seconds for the printer's first status document. On success it says
"Connected to" the printer, shows the address it will reach PenguinSlicer at, where it wrote
its settings, and a
**pairing code** of two groups of four letters and digits, and the command to run next. On
failure it says the printer did not answer and to check LAN-only mode, Developer Mode and the
access code, and saves nothing (tried with a wrong access code).

**Write down:** whether the printer was heard or had to be typed; the model and name it
reported if heard; how long from typing the access code to "Connected" (count on a watch);
anything else it printed. On Windows: whether Windows asked about the firewall, and what
was answered. **Settles:** "What name the H2S reports, and whether it announces itself"
(on this network), "how long the printer takes to answer the program the first time" (for the
pairing page), "discovery of the printer (UDP port 2021) under the Windows firewall" and,
with the Windows check below, "`pair` writes `%LOCALAPPDATA%\PenguinDelivery\config.toml` and
prints the run command" on Windows.

If the printer is not heard and it is on the same network, try once with the printer's
Developer Mode switched off and once with it on, and write down which, if either, is heard.

**On Windows only, then: where the settings go when no folder is named.** *Not tried: the
trial's computer was not Windows. The same command with no folder was tried on Linux against
the simulated printer, where the folder is another one; the folder the connector chooses on
Windows is checked by the connector's own tests.* [How to pair a printer](how-to-pair-a-printer.md)
gives the pair and run commands with no folder, so that is what a person pairing at home gets;
the session's commands all name `C:\h2s-session\connector`, so this is checked apart, once, and
then removed. First see that no connector has been paired on this computer before:

```
Test-Path "$env:LOCALAPPDATA\PenguinDelivery"
```

It should say `False`. If it says `True`, a connector was paired here before: leave that folder
alone, skip this check, and write down that it was skipped. Otherwise pair once more, naming
no folder, and answer exactly as in the first pair command (the same printer, the same access
code):

```
py -m penguin_delivery_connector pair --backend http://127.0.0.1:8600 --dev
```

**What should appear:** the same as before, but the line "Settings:" names
`C:\Users\` your Windows user name `\AppData\Local\PenguinDelivery\config.toml`, and the run
command printed at the end names that folder after `--home` (on Linux it was
`.penguin-delivery/config.toml` in the home folder, and the run command named that folder).
Then check that the file is there:

```
Test-Path "$env:LOCALAPPDATA\PenguinDelivery\config.toml"
```

It should say `True`. **Do not type this pair's pairing code anywhere, and do not run the run
command it printed**: the session's connector is the one paired from `C:\h2s-session\connector`.
Remove the folder at once, since it holds the printer's access code:

```
Remove-Item -Recurse -Force "$env:LOCALAPPDATA\PenguinDelivery"
```

**Write down:** the "Settings:" line and the folder in the printed run command, word for word
(with your Windows user name replaced by `USER`), and what each `Test-Path` said.

### 3.2 Ask the connector what it sees

*Tried against the simulated printer.*

```
uv run --directory delivery python -m penguin_delivery_connector status --home /var/tmp/h2s-session/connector
```

On Windows:

```
py -m penguin_delivery_connector status --home C:\h2s-session\connector
```

**What should appear:** the connector's version, PenguinSlicer's address as given to pair, the
printer's address, serial and name, the connector's id, the pairing code it shows, whether it has
a token (not yet), then "printer: answering, state idle" (or the state the printer is in), and
last a line on PenguinSlicer: before pairing, that it is not paired yet and is waiting for the
pairing code to be typed. (A connector from before [the renaming change](#the-renaming-change)
says instead "backend: not reachable" until the front server runs.) Once paired, the same command says that PenguinSlicer
answers and shows the printer online. It never shows the access code.

**Write down:** the state it reports. **Settles:** "`status` runs" on Windows.

### 3.3 The printer's file side, by hand: secure connection, listing, removal

*Partly tried: the commands ran against the simulated printer, whose secure connection is set
by its scenario, with the access code read by `read -s` as below.*

The connector uploads over FTP with TLS on port 990 and judges an upload by the size the
printer lists for the file afterwards. These three commands, with `curl` (built into macOS,
Linux and Windows 10 and later), look at the same things by hand, from a Mac or Linux computer
on the printer's network. Replace `ADDRESS` with the printer's address. Each is safe: the
first two only read, the third removes a file that does not exist.

The access code is not typed into the commands themselves, where it would stay in the
terminal's history. First type this line, press Enter, then type the access code (nothing
shows as you type it) and press Enter again; the terminal keeps it, for as long as it stays
open, under the name `ACCESS`:

```
read -s ACCESS
```

Then, in the same terminal:

```
curl -s -v -k --user "bblp:$ACCESS" ftps://ADDRESS/ 2>&1 | grep -i 'SSL connection using' | head -1
curl -s -k --user "bblp:$ACCESS" ftps://ADDRESS/
curl -s -v -k --user "bblp:$ACCESS" ftps://ADDRESS/ -Q 'DELE no-such-file.gcode.3mf' 2>&1 | grep '^<' | tail -1
```

On Windows, in PowerShell, the first line is `$ACCESS = Read-Host 'Access code'` (the code
shows as it is typed, but only the line itself goes into the history); then type `curl.exe`
for `curl` and leave out everything from `2>&1` on: the whole exchange is printed, and the
same lines are in it. *The Windows form was not tried.*

**What should appear** (against the simulated printer): the first says
`SSL connection using TLSv1.2 / ECDHE-RSA-AES256-GCM-SHA384 / ...`; the second lists the
printer's files, one line each in the form
`-rw-rw-rw- 1 root root 109792 Nov 19 18:00 pulley-v3-20261129-1129-jb3e816c4.gcode.3mf` (nothing
at all on a printer with no files at its top folder); the third prints the printer's answer to
the removal, `< 550 No such file.` from the simulated printer.

**Write down:** the TLS version and the cipher after it; three or four lines of the listing
exactly as printed (a picture is fine); the answer to the removal, word for word. If the
first command shows nothing, run it again without the part from `2>&1` on and keep the whole
output.
**Settles:** "the TLS version on port 990", "the format of the `LIST` lines" and "the H2S's answer
to a delete for a file it does not have". The connector reads a 550 that says the file is not
there ("No such file", "not found", "does not exist") as that answer; any other wording is
logged as a removal it could not confirm, and is to be added.

### 3.4 Record an idle printer

*Tried against the simulated printer.*

In a terminal of its own:

```
uv run --directory delivery python -m penguin_delivery_connector record --home /var/tmp/h2s-session/connector --out /var/tmp/h2s-session/recordings/01-idle.jsonl --seconds 600
```

On Windows:

```
py -m penguin_delivery_connector record --home C:\h2s-session\connector --out C:\h2s-session\recordings\01-idle.jsonl --seconds 600
```

On Windows every recording goes into `C:\h2s-session\recordings\`, the folder of the
Windows `--out`; the record command makes the folder if it is missing.

Before starting it, switch the printer off and on once, and wait until its screen has
finished starting up and shows its home screen, so that the recording begins with the printer
just powered on and ready. Then start the record command. It says it is recording to that
file and stops by itself after ten minutes (Ctrl-C stops it sooner). Leave the printer alone
meanwhile.

**What should appear:** at the end, "saved N status documents to" the file. Each line of the
file is one status document, with `t`, the seconds since the recording started.

**Write down:** the time the recording started (the clock, to the second), N, and whether
the printer reported anything at all while idle. **Settles, in part:** "what an idle H2S
reports for `stg_cur` at power-on" and what the first document after a connect is (both read
from the file afterwards, [4.6](#46-read-the-recordings)), the bound in 4.6 on how long its
answer to a request for a whole report takes, and "how often an idle H2S sends status
documents on its own". The record command saves a document only when what the printer has
said, put together, has changed, and looks twice a second; so it shows every change, but not
whether the printer sent whole documents or only the fields that changed, and not how often it
repeated a document that changed nothing. Those two are measured only if someone brings a tool
that shows the printer's messages as they arrive, such as `mosquitto_sub` (not part of
PenguinSlicer, never tried with the H2S): `mosquitto_sub -h ADDRESS -p 8883 -u bblp -P "$ACCESS"
--insecure --cafile <any certificate file> -t 'device/SERIAL/report' -v`, typed in the terminal
that holds the access code from 3.3. If no such tool is at hand, write "not measured" on the
sheet.

## Part 4: prints started at the printer, recorded

Each print here is started from the printer's own screen (a file already on the printer's
storage, or one printed earlier), never by PenguinSlicer. The record command runs through each,
each into a file of its own, numbered in order. Before each print, write the clock time on the
sheet. Keep the printer's screen in view and write down what it shows at each change.

### 4.1 A whole print

*Partly tried: the record command saved the simulated printer's whole print; the real sequence
is only at the real printer.*

```
uv run --directory delivery python -m penguin_delivery_connector record --home /var/tmp/h2s-session/connector --out /var/tmp/h2s-session/recordings/02-whole-print.jsonl
```

On Windows:

```
py -m penguin_delivery_connector record --home C:\h2s-session\connector --out C:\h2s-session\recordings\02-whole-print.jsonl
```

Start a short print on the printer's screen. When it has finished and the screen says so,
wait one more minute, then press Ctrl-C.

**What should appear:** "saved N status documents to" the file.

**Write down:** the time the print was started; each stage the screen showed, in order (heating
the bed, levelling, cleaning the nozzle, printing, and any other); the minutes left the screen
showed at two moments, with the clock time of each. **Settles:** "a print shows its stages in
order and `remaining_min` is minutes" (compare the screen's minutes with the file's
`mc_remaining_time` at the same moments; a line's `t` added to the clock time at which the
recording was started gives the line's clock time, so write that time down, to the second, as
each recording starts), whether the
printer sets an error code for a moment while it keeps printing (`print_error` other than 0 in a
line of a print that went on), a recording of a whole print, and, from its last lines, what the
H2S reports after a finished print.

### 4.2 A print paused by hand, then resumed

*Only at the real printer.*

```
uv run --directory delivery python -m penguin_delivery_connector record --home /var/tmp/h2s-session/connector --out /var/tmp/h2s-session/recordings/03-paused.jsonl
```

On Windows:

```
py -m penguin_delivery_connector record --home C:\h2s-session\connector --out C:\h2s-session\recordings\03-paused.jsonl
```

Start a print, pause it on the screen once it is printing, wait two full minutes, resume it,
and let it finish or stop it on the screen (then 4.4 is done too). Ctrl-C when it has ended.

**Write down:** the clock time of the pause and of the resume. **Settles:** "whether the H2S
sets `print_error` while a print is paused" and a recording of a paused print.

This recording cannot tell whether a paused H2S keeps sending status documents: the record
command writes a line only when what the printer said has changed, so a paused printer that
goes on sending the same document leaves no line either, just as one that sends nothing. That
question is answered in [6.8](#68-a-print-the-printer-reports-failed), with a print the connector
sent, or by the outside tool of 3.4 if one is at hand.

### 4.3 Waiting for a person: the door, and the filament

*Only at the real printer.*

During a print (recorded as in 4.2, into `04-door-and-filament.jsonl` in the same folder:
the command of 4.2 with the file's name changed), open the front door
or cover for a moment, close it, and resume at the screen if it paused. If the filament can
safely be made to run out (a short end of filament), let it run out; otherwise skip that half.

**Write down:** what the screen said for each, word for word, and any code it showed (it
looks like `0500-400E`). **Settles:** "the codes for an open door (assumed `0500400E`) and for
filament run out (assumed `07008011`)", and whether either sets an error code or ever makes the
printer report the print failed, which would end a delivery job that should have waited.

### 4.4 A print stopped on the screen

*Only at the real printer.*

Record into `05-stopped.jsonl`. Start a print and, once it prints, stop it on the screen. Leave
the screen as it is (do not clear any message) and keep recording for five more minutes.

**Write down:** the clock time of the stop; what the screen says; any code. **Settles:** "the
code for a stop on the screen (assumed `0300400C`)", "how long `gcode_state: FAILED` and
`print_error` stay after a print is stopped on the screen", what an idle H2S reports for
`stg_cur` after a stopped print, and a recording of a print stopped on the screen.

Do not clear the screen yet: [step 6.2](#62-a-send-after-a-print-stopped-on-the-screen) sends
to the printer in this state.

### 4.5 Switched off during a print, and on again

*Partly tried: the record command went on recording across two restarts of the simulated
printer; what the H2S reports is only at the real printer.*

Record into `06-power-cut.jsonl`. Start a print, switch the printer off with its switch while
it prints, wait half a minute, switch it on. The record command keeps trying to reach the
printer meanwhile.

**Write down:** whether the printer offers to resume the print when it comes back, and what
it does if the offer is accepted. **Settles:** "what the H2S reports after it is switched off
mid-print and on again". (When this happens to a print the connector sent, the delivery job has
already ended as "print vanished" after two minutes of idle reports; if the printer then
resumes, the print goes on unfollowed.)

### 4.6 Read the recordings

*Tried against the simulated printer: the three commands ran on the trial's recordings.*

Three things are read from the recordings rather than from the printer's screen. Do it now,
before Part 5, on the Mac or Linux computer (from Windows, copy `C:\h2s-session\recordings\`
across first and give its folder in place of `/var/tmp/h2s-session/recordings`). The third
command needs `jq`; if `jq --version` gives no answer, leave the third for the agent who reads
the recordings afterwards.

**The printer's main states.** Every main state the printer sent, with how many lines held it:

```
grep -oh '"gcode_state": "[^"]*"' /var/tmp/h2s-session/recordings/*.jsonl | sort | uniq -c
```

PenguinSlicer knows six: `IDLE`, `PREPARE`, `RUNNING`, `PAUSE`, `FINISH` and `FAILED`. Against
the simulated printer the command printed `FINISH`, `IDLE`, `PREPARE` and `RUNNING`, each with
its count. The connector reads the value without regard to capitals, so `running` is `RUNNING`:
write down a known state in other capitals, which is no failure. **Any other value is a failure
of the kind in [When a step fails](#when-a-step-fails)**: while the printer reports it, every
send is refused, so write it down at once and see there what to do.

**The first line of each recording.** The `t` of each recording's first line:

```
grep -m1 -o '"t": [0-9.]*' /var/tmp/h2s-session/recordings/*.jsonl
```

The record command writes its first line as soon as the printer has said anything at all. When
the first thing the printer says is its answer to the request for a whole report that the
printer library makes on connecting, that time covers connecting and the answer, and it is the
longest the answer can have taken. When the printer sends a part of a document before that
answer, the first line comes earlier and bounds nothing. Each line holds everything the
printer has said so far, so a recording's lines only gain fields. Count the fields of the first
line and of the last (these need `jq`, like the third command; replace the file's name for
each recording):

```
head -1 /var/tmp/h2s-session/recordings/01-idle.jsonl | jq '.print | length'
tail -1 /var/tmp/h2s-session/recordings/01-idle.jsonl | jq '.print | length'
```

The same number twice means the first line was already whole, and its `t` is the bound. A
smaller first number means the first line was a part, or that the printer added a field later
(an error, for example); either way write down "first line a part" in place of a bound.
(The simulated printer: 0.53 and 0.55 seconds; tried on a new recording of the simulated
printer, its first line had 10 fields, as did its last, and its `t` was 0.52.)

**The longest silence while printing.** For each recording of a print, the longest time
between two lines while the printer reported itself printing (replace the file's name):

```
jq -s '[range(1; length) as $i | select(.[$i].print.gcode_state == "RUNNING" and .[$i-1].print.gcode_state == "RUNNING") | .[$i].t - .[$i-1].t] | max' /var/tmp/h2s-session/recordings/02-whole-print.jsonl
```

A line is written at each change, so the printer spoke at least that often while printing.
The connector takes a report older than 15 seconds as not fresh; a longest silence well under 15
seconds shows that a printing H2S keeps its reports fresh. A longer one does not show the
opposite, since the printer may have sent unchanged documents in between. (The simulated
printer, which sends every three seconds: 3.55.)

**Write down:** each main state and its count; each recording's first `t`; each longest
silence. **Settles:** "any main state the table does not list" (none, or which); "how long
its answer to a request for a whole report takes", as a bound; and "how old its last report may
be (15 s)" for a print under way. For an idle printer see 6.1.

## Part 5: the front server, and pairing

### 5.1 Start the slice service and the front server

*Tried against the simulated printer.*

On the computer of Setup A (for Setup B, the Mac), in two terminals of their own, from the
repository's folder:

```
uv run --project slice python -m penguin_slice serve --work /var/tmp/h2s-session/slice
```

```
export PENGUIN_RELAY_SECRET_KEY=$(openssl rand -hex 32)
PENGUIN_DEV_IDENTITY=1 PENGUIN_STATE_DIR=/var/tmp/h2s-session/state PENGUIN_LOG_DIR=/var/tmp/h2s-session/log uv run --project front python -m penguin_front serve 2>&1 | tee -a /var/tmp/h2s-session/front-terminal.log
```

The first line of the second terminal gives the front server its key for the connector's token
for as long as that terminal stays open: if the front server has to be stopped and started
again, start it again in the same terminal, and the connector stays paired. A front server started
without the key makes one of its own, and the connector must then be paired again after every
restart.

**What should appear:** the slice service writes a line with `slice_service_started` and its
port, 8640. The front server writes lines of JSON, the first with `"event": "start"` and its
port, 8600, then `"relay_started"`. Its terminal keeps showing every line of the front server,
the relay and the connector's telemetry, and the same lines are written once a minute into
`/var/tmp/h2s-session/log` ([Reading the log](#reading-the-log)).

Open `http://127.0.0.1:8600/` in the browser. The wizard opens on its Parts step, signed in as
"Development User" of "Development Group", with the printer-status icon at the top right
reading **No printer**. The page does not open until the slice service answers: if it stays
blank, check the slice service's terminal.

**Setup B, on the Windows computer**, in a PowerShell window of its own that stays open, with
the Mac's user name and address:

```
ssh -N -L 8600:127.0.0.1:8600 USER@MAC-ADDRESS
```

It asks for the Mac's password once and then shows nothing; it holds the tunnel while it runs.
In a second PowerShell window, `curl.exe http://127.0.0.1:8600/` should then answer with the
wizard's page. *Not tried.*

### 5.2 Run the connector and pair

*Tried against the simulated printer.*

In a terminal of its own on the connector's computer:

```
uv run --directory delivery python -m penguin_delivery_connector run --home /var/tmp/h2s-session/connector 2>&1 | tee -a /var/tmp/h2s-session/connector-terminal.log
```

On Windows, in a PowerShell window of its own:

```
py -m penguin_delivery_connector run --home C:\h2s-session\connector 2>&1 | Tee-Object -Append C:\h2s-session\connector-terminal.log
```

**What should appear on the connector's screen:** a first line naming the program and its
version (1.1.0), PenguinSlicer's address and the printer's address; a warning that it is in development mode, talking
over an unverified connection (right here); the pairing code with the instruction to type it
into PenguinSlicer; then, once a minute, that it is waiting for the code.

In the browser, click the printer-status icon (**No printer**). The printer details open with
"PenguinSlicer needs to be paired with a printer.", a **Pairing code** field and a **Pair**
button. Type the code and press Pair.

**What should appear:** in the browser, "Paired with" the printer's name "Everyone in
Development Group can now send to it."; the icon shows a grey dot and "…", then **Free**: up
to about forty seconds in all, since the connector offers its code every thirty seconds and the
page asks for the printer's status every ten (in the trial, 29 seconds to the connector's token and
40 to Free). On the connector's screen, "paired with PenguinSlicer", then the idle line,
"nothing sent to print: waiting for a print from PenguinSlicer (the printer reports idle)"
(before [the renaming change](#the-renaming-change): "idle: the printer is idle, the relay is
answering; waiting for a print"). The printer's name is
"Bambu Lab printer" when its address had to be typed in 3.1.

**Telemetry:** the front server's log now holds, for this connector, `connector_started` (with the
operating system and its version), `printer_connecting`, `printer_connected` with `took_ms` and
`tls_version` (the secure connection of the printer's status channel), and `pairing_offered`;
the relay's own line `token_collected` marks the pairing.

**Write down:** the time from Pair to Free; the `tls_version` of `printer_connected`
([Reading the log](#reading-the-log) shows how to find it). **Settles:** "`run` connects, logs
'paired with PenguinSlicer' and the idle line" on Windows; "both `tls_version` fields" (the status
channel's half); the printer's name as the wizard shows it.

### 5.3 Record and run at the same time

*Partly tried: the simulated printer takes both connections; whether the H2S does is only at
the real printer.*

With the connector running, start the record command in another terminal:

```
uv run --directory delivery python -m penguin_delivery_connector record --home /var/tmp/h2s-session/connector --out /var/tmp/h2s-session/recordings/07-beside-run.jsonl
```

On Windows:

```
py -m penguin_delivery_connector record --home C:\h2s-session\connector --out C:\h2s-session\recordings\07-beside-run.jsonl
```

**What should appear:** both keep working: the record command saves documents, and the connector's
screen shows no "lost the printer" line and the icon stays Free.

**Write down:** whether both stayed connected for a minute. If either lost the printer, stop
the record command (Ctrl-C) and do Part 6 without it: then the connector's telemetry
(`first_status_after_start`) is the only measure of the first status documents after a start,
and the recordings of Part 4 are the only sequences. **Settles:** "whether `record` and `run`
can be connected at once".

Leave the record command running through Part 6 if it can. Start a new file for each step
(Ctrl-C, then the same command with the next number), so that each print has its own file.

## Part 6: prints started by the connector

Before each send, check that the plate is clear. Every send here is made from the wizard: add
the parts on the Parts step (choose **millimetres** beside the upload area for the pulley:
the page reads STL files in inches unless told), go through Settings (choose the filament
that is loaded, where the configuration offers a choice), Layout and Preview, where the plate
is sliced, then press Send on the Send step.

### 6.1 A small plate, after a finished print

*Tried against the simulated printer.*

Slice the pulley and press **Send**. Watch three things at once: the print card on the Send
step, the connector's screen, and the printer's screen.

**What should appear:** the print card goes Sending, Starting, Heating, Printing (with percent,
layer of total layers and minutes left) and Done; the icon follows it, up to ten seconds
behind. The connector's screen says, for the delivery job: downloading the sliced file, uploading
to the printer as `<part>-<date>-<time>-<delivery job>.gcode.3mf`, "uploaded; the printer has
all N bytes", "starting the print", "start accepted; waiting for the printer to report" the
file, and "PenguinSlicer has been told it started" once it sees the print going (before
[the renaming change](#the-renaming-change): "acknowledged: ok"). The printer's screen shows the
print begin.

**Telemetry, in order:** `job_received` (the delivery job and its size), `fetch_done`
(`took_ms`, `bytes`), `upload_done` (`took_ms`, `bytes`, `attempts`, `tls_version`: the upload's
own secure connection), `gate_answered` (`outcome` `start`), `start_sent`,
`first_status_after_start` (`after_ms`: how long after the start command the first whole,
fresh status document came; `shows_print`: whether it already named the print;
`printer_state` and `stage_code`), and `job_ended` with `ok` true. That last line means only
that the connector's own part is done, the print seen going; the print's end is the relay's line
`delivery_ended`, with `to_printer_s`, `printed_s` and `ended`. Between them, the relay writes
`delivery_stage` at each change of stage.

**Write down:** the clock time of Send; the time the printer's screen showed the print
beginning; from the log, `upload_done`'s `tls_version` and `took_ms`, and
`first_status_after_start`'s `after_ms` and `shows_print`; the words under the print card's
track at each stage (what it says while heating, and so on); a picture of the card while it
heats and while it prints. If `shows_print` is false, the recording beside it (07 onwards)
holds the documents that came before the print showed: note the file's name. Whether the
connector's screen said, before "starting the print", that it was "waiting for a fresh report from
the printer (its last is" so many "s old)": the connector says so when the idle printer's last
status document was more than 15 seconds old, and also when the printer has not yet sent its
main state since the connector connected, whatever the age; either way it then asks for a whole
document every ten seconds. Write down the age it gave and how long the wait lasted, and read
the age: only an age over 15 says the idle printer's last report was too old; an age of 15 or
less means the connector was waiting for the printer's first whole report since it connected.
**Settles:** "the
first documents after a start command" after a finished print, "how long the H2S takes to show
the print after the start command" for a small file, the upload's TLS version and "whether a
whole file arrives", the printer's real words while heating, for the wizard, and, for an idle
printer, "how old its last report may be (15 s)": no such line, or one with an age of 15 or
less, means the idle H2S's last report was not too old when the delivery job came.

### 6.2 A send after a print stopped on the screen

*Partly tried: the refusal's half was tried with the simulated printer's scenario
`start_ignored` (the printer takes the file and the start command and does nothing), with
the plate of 6.4: the card, the connector's screen and the log gave what is written below,
`start_not_shown` 60 s after the start command and the end 5 minutes 42 seconds after Send.
Whether the H2S accepts a start from a stopped print is only at the real printer.*

With the printer's screen still showing the stopped print of [4.4](#44-a-print-stopped-on-the-screen)
(nothing cleared), send the pulley again.

**What should appear,** if the H2S accepts a start from that state: as in 6.1. If it refuses
until its screen is cleared, the card says Starting, and after a minute "The printer has the
file and has not shown the print yet" under it; the connector's screen says "the printer has" the
file "and has not shown the print yet" with the seconds since the start command. After five
minutes of watched time (a minute or so more by the clock, since the time the printer is not
answering is not counted) the card's title reads "Print stopped" with "The printer did not show
the print as started within 300 seconds." and "Look at the printer before sending again,
because the part may be printing already.", and the connector's screen says "the printer did not
start the file within 300s". In the log: `first_status_after_start` with `shows_print` false,
the relay's `delivery_stage` with `stage` `start_not_shown`, and `delivery_ended` with code
`delivery.start_timeout`. Meanwhile the icon may read "Printing" with no share while the card
still says Starting (so in the trial): the card is the one to believe.

**Write down:** which happened; `first_status_after_start` as in 6.1; whether the previous
print's error stayed in the first documents. **Settles:** "that the H2S accepts a start from its
finished and failed states without anything being cleared at the printer first", and the
first documents after a start after a stopped print.

### 6.3 A send from power-on

*Only at the real printer.*

Switch the printer off and on, wait until its screen is ready and the icon reads Free again,
then send the pulley. **Write down** and **settles** as in 6.1: the first documents after a
start from power-on.

### 6.4 The usual and the largest plate

*Partly tried: the commands ran against the simulated printer reading the upload at 256 kB a
second (its `--upload-bytes-per-second 262144`), with a plate of the repository's eight real
parts that sliced to 3.8 MB: the card's share rose 41%, 53%, 60%, 68%, 76%, 82%, 89%, 96%,
100%, one step a second, the icon read "Sending 76%" and then "Sending 100%", and the
delivery job ended Done. The 14 MB and 50 MB plates, and the times the H2S takes, are only at
the real printer.*

Slice the usual plate (about 14 MB) and send it. While it uploads, the icon reads "Sending"
with the share sent, such as "Sending 76%", and the card shows the share rising under
"Sending the file to the printer". The page asks the printer's status every ten seconds, so
the icon shows a new share only every ten seconds, and none at all for an upload shorter than
that; the card follows the share each second. After 100% the card says "Waiting for the
printer to answer" for a few seconds, then Starting. Let it start, then stop it at the
printer's screen once it prints (that is a stopped print again; nothing more needs recording).
Do the same with the largest plate (close to 50 MB).

**Write down:** the size of each sliced file (the Preview step shows it), and from the log
`fetch_done`'s and `upload_done`'s `took_ms`, `bytes` and `attempts`; whether the icon showed the
share rising. **Settles:** "fetch and upload times of a 14 MB and a 50 MB sliced file", and
"how long the H2S takes to show the print" for a large file.

### 6.5 Cancel during the upload

*Partly tried: against the simulated printer reading the upload at 256 kB a second, with
the 3.8 MB plate of 6.4, Cancel sending was pressed with the card at 53% and took effect at
60%: the card went within a second and the notice and the connector's lines below appeared as
written. The simulated printer keeps no part of an upload it did not finish, so the connector
found nothing to remove; whether the H2S keeps a partial file, and whether the connector's
removal takes it off the listing, is only at the real printer. The listing was not taken in
the trial.*

Send the largest plate and, while the card still says Sending with a share below 100, press
**Cancel sending**. Then list the printer's files with the second command of
[3.3](#33-the-printers-file-side-by-hand-secure-connection-listing-removal).

**What should appear:** the card goes within a second or two, and a notice says "Sending
cancelled. Nothing reached" the printer's name "and nothing will print."; the icon reads Free
again. The connector's screen says "cancel requested; stopping before the print starts", then
either "removed" the file "from the printer" or that the file "was not on the printer", then
"cancelled; it was never started on the printer". The listing does not hold the file.

**Write down:** what the connector's screen said; whether the file is in the listing.
**Settles:** "a cancel during the upload removes the partial file from the printer's list".

### 6.6 The printer's network cut before the start

*Partly tried: the trial froze the simulated printer (a frozen program keeps its connections
open and says nothing, as a pulled cable does) and then sent; the real cable is only at the
real printer.*

The checklist asks for the printer's network to be cut between the end of the upload and the
start. The connector starts within a second of the upload's end, too quickly to pull a cable in
between, so do the nearest thing: unplug the printer's network cable (or switch its Wi-Fi
off) and **at once** press Send on the pulley, within a few seconds. If you wait, the connector
notices the printer has gone, the icon reads Offline and Send is refused because the printer
does not answer; then plug the network back, wait for Free, and try again more quickly. Leave
the network unplugged for two minutes, then press **Cancel sending**.

**What should appear:** the card shows the delivery job waiting for the printer (in the
trial, first "Waiting for the printer to answer"); the cancel is accepted at once, and within a
second or two the delivery job ends cancelled, the connector's screen saying it was never started
on the printer. Plug the network back in and check that the icon returns to Free.

Then, with the largest plate, unplug the printer's network while the share sent rises past 90
percent, wait two minutes and plug it back. **Write down** what the card and the connector's
screen did in each. **Settles:** the line about the network unplugged before the start, as far
as it can be done by hand.

### 6.7 Without Developer Mode

*Only at the real printer.*

Switch the printer's Developer Mode off (LAN-only mode stays on) and send the pulley. Wait for
the delivery job to end, then switch Developer Mode back on.

**Write down:** whether the printer took the upload; whether the print started; what the card
and the connector's screen said; what the printer's screen said. **Settles:** "whether the H2S in
fact refuses a start from the connector unless it is in LAN-only mode with Developer Mode on".

### 6.8 A print the printer reports failed

*Partly tried: PenguinSlicer's side was tried with the simulated printer's scenarios
`stopped_at_printer` (a print paused, resumed and stopped at the printer, with an invented
code) and `error_mid_print` (a print that fails on an invented filament code), each played
with the plate of 6.4: the card and the icon gave the words below. The printer's real words
and codes are only at the real printer, and so is the two minutes' pause: the "No news from"
note was not tried here.*

Send the pulley and, once it prints, pause it at the printer's screen. Wait two full minutes
with the print card in view, then resume it, and once it prints again stop it at the printer's
screen. The delivery job ends failed.

**While it is paused**, the card reads "Waiting for a person: paused at the printer". This is
the measure of whether a paused H2S keeps sending status documents. The connector measures the
age of the printer's last document from every document that arrives, changed or not, and the
card marks a print stale once the printer has said nothing for 60 seconds. So if, about a
minute after the pause, a note appears under the card, "No news from" the printer "since" a
time, "The print may still be running; these figures are from then.", the paused H2S sent
nothing for that minute; if the card stays without that note for the two minutes, it kept
sending. Check the connector's screen at the same moment: the note also appears when the connector
itself has not reached PenguinSlicer for 40 seconds, and then the connector's screen says so.

**What should appear.** The card's title reads "Print stopped", with the share and the layer
it reached, and the icon reads Failed. For a print stopped at the printer, the card says "The
print was stopped at the printer." and "Send the print again if it should be printed after
all.", with no Details. For a print the printer reports failed on a fault, the card names the
fault where it knows the code, for example "The print failed partway through: the filament
ran out." and "Look at the printer and clear its screen, then send the print again.", with
**Details** folded under it: "The printer reported error 0700 8011. The printer's screen shows
the fault and its own help for it." (the code being the printer's). If the print was paused at
the printer on the way, the card read "Waiting for a person: paused at the printer" meanwhile.
The relay's `delivery_ended` names the code: `delivery.print_stopped` for the stop,
`delivery.print_failed` for a fault.

**Write down:** the card's sentence, and the Details' words if there are any, word for word,
and what the printer's screen showed. If the printer's screen shows a fault code, write it
down too: if the card says the print was stopped where the screen shows a fault, or the
reverse, the printer's codes differ from the invented ones. Whether the "No news from" note
appeared while paused, and how long after the pause (the clock time of the pause, and of the
note). **Settles:** the printer's real words and codes for a failed print, for the wizard's
failure sentences and the codes its Details name, and "whether a paused H2S keeps sending
status documents".

### 6.9 A file name with ":" or "?"

*Partly tried: the trial sliced and sent a part whose file name held both, against the
simulated printer on Linux; the step matters on Windows.*

On the computer of Setup A or B, copy the pulley to a file named `pulley: v3?.stl` (a Mac's
Finder shows the colon as a slash; type the name in the terminal:
`cp contracts/examples/parts/real/pulley-v3.stl '/var/tmp/h2s-session/pulley: v3?.stl'`),
add that file on the Parts step, slice and send it.

**What should appear:** the connector's screen says it uploads as
`pulley__v3_-<date>-<time>-<delivery job>.gcode.3mf`, each of the colon, the space and the
question mark made an underscore (so in the trial), and the print goes on as in 6.1.

**Write down:** the name the connector's screen says it uploads under. **Settles:** "a delivery
job whose file name holds `:` or `?` uploads under a safe name" (on Windows, when the connector
runs there).

### 6.10 Stop the connector, start it again

*Tried against the simulated printer.*

Press Ctrl-C in the connector's terminal while nothing is being sent.

**What should appear:** "stopping", and the terminal's prompt back. Within two minutes the icon
reads Offline. Start it again with the run command of [5.2](#52-run-the-connector-and-pair): after
its first line and the development-mode warning it goes straight to its idle line of 5.2
("nothing sent to print: waiting for a print from PenguinSlicer", or before
[the renaming change](#the-renaming-change) "the relay is answering; waiting for a print"),
asking for no pairing code, and the icon comes back.
If a print it sent earlier has not yet been seen to end, its next send first waits, saying it
is waiting for the printer to show what became of that earlier print: that is the rule that a
print is never started twice, working as it should.

**Telemetry:** `connector_stopping` with `why` `keyboard`, then, at the new start,
`connector_started` with `previous_run` `clean`. **Settles:** "Ctrl-C stops it cleanly" on Windows.

### 6.11 The printer's storage, and removing a printed file

*Only at the real printer.*

The connector never removes a file it has printed, so the files of every print gather on the
printer; whether it should is undecided until this step
([Printed files left on the printer](../../delivery/README.md#printed-files-left-on-the-printer)).
Look on the printer's screen for its storage: how large it is and how much is free. Then, while
the print of a step above is still going, try to remove its file with the third command of
[3.3](#33-the-printers-file-side-by-hand-secure-connection-listing-removal), giving the file's
name as the connector's screen showed it in place of `no-such-file.gcode.3mf`; then list the files
(the second command). Once that print has ended, remove another of the connector's printed files
the same way.

**Write down:** the storage's size and what is free; the printer's answer to each removal, word
for word; whether the file was gone from the listing; whether the print under way was disturbed.
**Settles:** "the H2S's storage and what a removal does".

### 6.12 The printer library's own check

*Only at the real printer.*

This command uses the connector's own connection to the printer and its reading of the status
documents, but none of the connector's rules for when a print may start, and no front server: it
prints the printer's whole status document, uploads a sliced file, starts it, prints each change until the
printer reports it printing, and prints the status document again. It starts a real print.
Download a small sliced file first (the pulley's, from the Send step's **Download**), then, on
the Mac or Linux computer, with the printer idle and the plate clear, in the terminal that
holds the access code from [3.3](#33-the-printers-file-side-by-hand-secure-connection-listing-removal)
(or type `read -s ACCESS` again first):

```
DELIVERY_PRINTER_IP=ADDRESS DELIVERY_PRINTER_SERIAL=SERIAL DELIVERY_PRINTER_ACCESS_CODE="$ACCESS" DELIVERY_SMOKE_FILE=/path/to/pulley.gcode.3mf make -C delivery hardware-smoke
```

**Write down:** the seconds it says the printer took to report the print running; keep its whole
output, with `| tee /var/tmp/h2s-session/hardware-smoke.txt` added at the end of the command.
The last status document it prints, under "raw status while printing (this becomes the
fixture)", is the printer's raw status document, meant to replace
`delivery/connector/tests/fixtures/h2s_status.json`, the recorded document the tests of how the
connector reads the printer's state are pinned to ([What to bring back](#what-to-bring-back-and-where-it-goes)
says where the output goes). **Settles:** the confirmation at the printer that the pinned
version of the printer library works, which taking a new version of it asks for, and a real
status document of the H2S for the tests.

### 6.13 A start command while the printer prints (optional)

*Only at the real printer. It may spoil the print under way: do it only with a print you are
willing to lose.*

The connector never sends a start command while the printer prints, so what the H2S does with one
is known only by sending one another way. While a print started at the printer's screen is
going, run the command of 6.12 again.

**Write down:** whether the printer took the upload, whether it started the new file, stopped
the first, or ignored the command, and what its screen said. **Settles:** "what it does with a
start command while it is printing".

## Reading the log

The front server writes every line of its own, of the relay and of each connector's telemetry in
two places: on its terminal at once (kept in `/var/tmp/h2s-session/front-terminal.log` by the
command of 5.1), and once a minute into files of the log folder,
`/var/tmp/h2s-session/log/<year>/<month>/<day>/<time>-<letters>.jsonl`, named in UTC. Each line is
one JSON object whose first three fields are `time` (UTC, the front server's clock),
`component` (`front`, `slice`, `relay` or `connector`) and `event`. The connector's telemetry lines
also carry `connector_time`, the connector's own clock, beside the front server's. Both are UTC,
eight hours ahead of Pacific time in winter: subtract eight hours to compare them with the
times written on the sheet.

Every line about this connector carries its id, `connector` (it starts with `d`; the connector's `status`
command shows it). Every line about one delivery job carries its id, `delivery` (it starts with
`j`; the connector's screen shows it on every line of the job).

To read what the connector reported, in order:

```
grep -h '"component": "connector"' /var/tmp/h2s-session/log/*/*/*/*.jsonl
```

To read one delivery job from the send to its end, everything the relay and the connector said
of it (replace the id):

```
grep -h '"delivery": "j42f858ff"' /var/tmp/h2s-session/log/*/*/*/*.jsonl
```

To find one measurement, for example the upload's secure connection:

```
grep -h '"event": "upload_done"' /var/tmp/h2s-session/log/*/*/*/*.jsonl
```

With `jq` installed, `jq -c 'select(.component == "connector") | {time, event, after_ms, shows_print, tls_version, took_ms}'`
in place of `grep` shows the fields alone. The lines of the last minute reach the folder only
at the next minute, or when the front server stops; the terminal's copy has them at once.

**Diagnosing from the log.** A failure at the printer shows in the log as follows, so that it
can be read afterwards without the connector's screen:

| What went wrong | What the log shows |
|---|---|
| The connector cannot reach the printer | `printer_connect_failed` with `reason` (`timeout`, `refused`, `tls`, `access_code`, `no_route`) and `detail`; `printer_connection_lost` when a connection drops |
| The connector cannot reach the front server | Nothing while it lasts; then `relay_unreachable` with `for_s`, `failures` and `last_reason` once it is back |
| The upload fails | `upload_failed` for each attempt, with `reason` and `detail`; the relay's `delivery_stage` and `delivery_ended` with the error's `code` |
| The printer does not show the print | `start_sent`, then `first_status_after_start` with `shows_print` false; the relay's `delivery_stage` with `stage` `start_not_shown` after a minute, and `delivery_ended` with code `delivery.start_timeout` after five minutes of watched time |
| The printer reports a fault | The relay's `delivery_stage` with `stage` `waiting_for_person` while the printer waits for a person; when the print ends, `delivery_stage` and `delivery_ended` with the delivery job's code, `delivery.print_failed` for a fault and `delivery.print_stopped` for a stop at the printer. The printer's own code (such as 0700 8011) is not in the log: it is on the print card's Details, on the printer's screen, and as `print_error` in the recording that ran beside the print (5.3) |
| The printer reports a main state PenguinSlicer does not know | The relay's `send` line with `status` 409 and `code` `delivery.printer_state_unrecognised` for each refused send; the value itself is not in the log, only in the recordings ([4.6](#46-read-the-recordings)) |
| The connector itself fails | `error` with `doing`, `kind`, `message` and `where` |
| The connector's computer slept or ran slow | `computer_slept` with `slept_s`; `connector_late` with `asked_s` and `took_s` |

## When a step fails

The plan names three things that can break delivery outright. Each shows itself this way, and
for each the right move is the same: stop sending, keep what shows the failure, and go on with
the parts of the walk that do not depend on it.

*PenguinSlicer's side of the first two was tried against the simulated printer, with its
scenarios `upload_refused` (the printer refuses to store the file) and `upload_cut` (the
printer drops the upload after its first thousand bytes), and of the third with
`start_ignored` (the printer takes the start command and does nothing); each showed what is
written below. What the H2S does is only at the real printer.*

1. **The upload's secure connection.** The upload fails on every attempt: the connector's screen
   says "the upload did not work (" a reason "); trying again in 4s", then "in 8s", and after
   the third attempt the card's title reads "Print stopped" with "The file could not be sent to
   the printer." and "Check that the printer is switched on and on the shop network, then send
   the print again.", with no Details, about twenty seconds after Send. The log holds three
   `upload_failed`, with `attempt` 1, 2 and 3, each with `reason` and `detail` (the printer
   library's own words, such as "550 Could not create file." or "EOF occurred in violation of
   protocol"), and the relay's `delivery_ended` with code `delivery.upload_failed`. Keep the
   output of all three commands of
   [3.3](#33-the-printers-file-side-by-hand-secure-connection-listing-removal), run again
   without `| grep`, and the connector's terminal. Prints started at the printer
   ([Part 4](#part-4-prints-started-at-the-printer-recorded)) still give the recordings.
2. **The printer's file listing.** The upload ends but the printer does not list the file, or
   lists it with another size: the connector's screen gives that as its reason, for example "the
   upload did not work (the printer has 16384 of 3835440 bytes)", tries twice more, removes
   the file ("removed" the file "from the printer"), and the delivery job fails with the same
   card and the same lines in the log as in 1. The listing of 3.3, word for word, is what a
   fix needs; keep it.
3. **The first status documents after a start command.** The printer prints, but the card
   stays at "The printer has the file and has not shown the print yet" and the delivery job
   ends after five minutes of watched time with "The printer did not show the print as started
   within 300 seconds." (the log's `delivery_ended` with code `delivery.start_timeout`; the
   whole sequence is in [6.2](#62-a-send-after-a-print-stopped-on-the-screen)); or the card
   says Done at once for a print that has only begun. Either way, **do not send again while a delivery job is waiting for the
   printer to show a print**: the printer may still start the file, and a second start command
   would follow it. Stop a print that is not wanted at the printer's screen. Keep the recording
   that ran beside it and the delivery job's lines.

Other failures:

- **The pair command says the printer did not answer.** Check LAN-only mode and Developer Mode,
  and type the access code again (it is case-sensitive). If it still fails, run the connector's
  status command and the first command of 3.3: they tell apart a printer that answers on its
  file side but not its status channel.
- **The pairing code is refused in the browser** ("No computer beside a printer is showing that
  code right now"). The connector offers its code every thirty seconds: wait half a minute and type
  it again. Check that the connector's screen shows the same code and the same relay's address.
- **The icon stays at "…" or turns Offline.** The connector's screen says what it waits for. In
  Setup B, check that the tunnel's window is still open.
- **Every send is refused with "The printer reported something this version of PenguinSlicer
  does not know, so it cannot tell whether the printer is free."** *Not tried against the
  simulated printer: none of its scenarios sends a main state outside the six. The sentence
  and the refusal are those of printer delivery's own tests.* The printer sent a main
  state outside the six PenguinSlicer knows, and while it reports that state nothing can be
  sent; the connector's status command says "printer: answering, state unrecognised". Do not try
  to send around it. Run the first command of [4.6](#46-read-the-recordings) on the recording
  running at that moment (start the record command of 5.3 if none is) and write down the new
  value and what the printer's screen showed; it is to be added to PenguinSlicer's table after
  the session. Go on with the steps of Part 4, which need no send, and try a send again once
  the printer's state has changed (after a print at its screen, or after switching it off and
  on). The log holds the refused sends as described in [Reading the log](#reading-the-log).
- **A delivery job never leaves "waiting for the printer".** The connector has no fresh status
  document from the printer: check the printer's network. Cancel sending works in this stage.

## Stopping safely

1. Let any delivery job end (Done, failed or cancelled). A delivery job before its start can be
   cancelled with **Cancel sending**; a running print is stopped only at the printer's screen.
2. Press Ctrl-C in the record command's terminal: it says how many documents it saved.
3. Press Ctrl-C in the connector's terminal: it says "stopping".
4. Press Ctrl-C in the front server's terminal: it writes its last lines into the log folder
   and stops. Then in the slice service's terminal. In Setup B, close the tunnel's window.
5. Put the printer back in the mode it is used in, if that is not LAN-only mode with Developer
   Mode on.

## What to bring back, and where it goes

Everything below goes into the repository through a pull request, in a folder of its own,
`docs/orchestration/printer/h2s-session/` with the date in the name of each file. The repository
is public: before adding a file, search it for the access code and the serial number (for
example `grep -c 'SERIAL' file`), and replace the serial number by `SERIAL` wherever it appears.
The access code is never written by the connector into the recordings, the log or its screen; the
search makes sure.

| What | Where it is | Where it goes |
|---|---|---|
| The recordings, `01-idle.jsonl` onwards | `/var/tmp/h2s-session/recordings/`; those made on Windows in `C:\h2s-session\recordings\` | `docs/orchestration/printer/h2s-session/recordings/` as they are (from Windows, with `-windows` added before `.jsonl` where a name is already taken); an agent then makes scenarios of them (below) |
| The log folder | `/var/tmp/h2s-session/log/` (on the Mac in Setup B) | `docs/orchestration/printer/h2s-session/log/` |
| The terminals' copies | `/var/tmp/h2s-session/front-terminal.log`, `connector-terminal.log`; on Windows `C:\h2s-session\connector-terminal.log` | `docs/orchestration/printer/h2s-session/` (the Windows one as `connector-terminal-windows.log`) |
| The sheet, filled in | paper or a file | `docs/orchestration/printer/h2s-session/notes.md`, typed up |
| The pictures | phone | `docs/orchestration/printer/h2s-session/pictures/` |
| The printer library's own check (6.12) | `/var/tmp/h2s-session/hardware-smoke.txt` | `docs/orchestration/printer/h2s-session/` as it is; an agent then replaces `delivery/connector/tests/fixtures/h2s_status.json` by its last raw status document, with the serial replaced, and runs printer delivery's fast suite |

**From a recording to a scenario of the simulated printer** (for whoever replaces the invented
scenarios, as [the scenarios' README](../../delivery/simulator/scenarios/README.md) says): copy
the recording beside the scenarios and name it in a scenario's `recording`. Two edits are
needed first, which the trial found: remove every line before the first that names the print
(as that README says), and replace the recorded print's name, wherever it stands as the value
of `subtask_name`, by `{subtask}` (and by `{file}` where the whole file name with
`.gcode.3mf` stands), so that the simulated printer reports the name of whatever file is sent to
it. Without the second edit the simulated printer plays a print of the recorded file's name, the
connector never sees its own print, and after five minutes the delivery job fails saying the
printer started a different file. Then run `make -C delivery test-sim`, which checks that every
scenario loads, and play the new scenario once by hand: start the simulated printer with
`--scenario` and its name, as in [1.2](#12-rehearse-the-whole-walk-against-the-simulated-printer),
pair, send, and see the delivery job end Done.

## The sheet

One line for each thing the session settles, with the step that settles it. Write the answer
in the third column; "not measured" is an answer.

| What | Step | Answer |
|---|---|---|
| Connector installs on Windows in a fresh Python | 1.1 | |
| What the printer gives up in LAN-only mode with Developer Mode (Bambu's documentation) | 1.3 | |
| Menus for LAN-only mode and Developer Mode; firmware version | 2.1 | |
| Where the access code, address and serial number are shown | 2.2 | |
| Printer heard on the network (model, name), or typed | 3.1 | |
| Time from access code to "Connected" | 3.1 | |
| Windows firewall and discovery | 3.1 | |
| Windows, no folder named: the "Settings:" line and the run command's folder | 3.1 | |
| `status` runs (and on Windows) | 3.2 | |
| TLS version and cipher on port 990 | 3.3 | |
| The listing's lines, word for word | 3.3 | |
| Answer to removing a file that does not exist | 3.3 | |
| Idle printer: documents in ten minutes; `stg_cur` at power-on | 3.4 | |
| Whole documents or changed fields only; how often while idle | 3.4 | |
| Recording of a whole print; stages in order; minutes left are minutes | 4.1 | |
| `print_error` while paused | 4.2 | |
| Main states in the recordings; any the table does not list | 4.6 | |
| First `t` of each recording (bound on the answer to a whole-report request) | 4.6 | |
| Longest silence while printing (against 15 s) | 4.6 | |
| Door open: screen's words and code | 4.3 | |
| Filament run out: screen's words and code | 4.3 | |
| Stopped on the screen: code; how long FAILED and the error stay | 4.4 | |
| Switched off mid-print and on: what it reports, resume offered | 4.5 | |
| Time from Pair to Free; `printer_connected` `tls_version` | 5.2 | |
| `run` and Ctrl-C on Windows | 5.2, 6.10 | |
| `record` and `run` connected at once | 5.3 | |
| After a finished print: first documents, `after_ms`, `shows_print`, time to show | 6.1 | |
| `upload_done` `tls_version`; whole file arrived | 6.1 | |
| Idle printer's last report older than 15 s at a send ("waiting for a fresh report"; the age it gives, which counts only over 15) | 6.1, 6.3 | |
| The card's words while heating and printing (pictures) | 6.1 | |
| Start accepted from the stopped state without clearing the screen | 6.2 | |
| After a stopped print: first documents | 6.2 | |
| From power-on: first documents | 6.3 | |
| 14 MB plate: fetch and upload `took_ms`; share sent shown | 6.4 | |
| 50 MB plate: fetch and upload `took_ms`; time to show | 6.4 | |
| Cancel during the upload: partial file gone from the listing | 6.5 | |
| Network cut before the start: waiting for the printer, cancel works | 6.6 | |
| Developer Mode off: upload taken? print started? | 6.7 | |
| A failed print's sentence and Details, the screen's words | 6.8 | |
| Documents while paused: "No news from" note after the pause, or none | 6.8 | |
| File name with ":" or "?": the name uploaded under | 6.9 | |
| Storage size and free; removing a file while it prints and after | 6.11 | |
| The printer library's own check: seconds to running | 6.12 | |
| A start command while printing (optional) | 6.13 | |

What this walk does not reach, and why, is in [the record of the batch that wrote it](../orchestration/printer/records/printer-h2s-session-walk.md)
under "Targets missed" and "Not done": among them, whether the H2S answers a request for a
whole status document every ten seconds for ten minutes without complaint (nothing in a session
makes the connector ask for that long); how long its answer to such a request takes, which the
walk bounds from above (4.6) but measures exactly only with the outside tool of 3.4; whether
it sends whole documents or only changed fields, and how often it repeats an unchanged one,
both only with that tool; how old an idle printer's last report may be, seen only when it is
older than 15 seconds at a send (6.1); and everything that needs the hosted front server.
