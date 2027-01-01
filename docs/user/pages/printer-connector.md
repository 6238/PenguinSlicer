# The printer connector

The [printer connector](glossary.md#printer-connector) is the small program that links
PenguinSlicer to your printers, Bambu Lab and Prusa alike. It runs on a computer on the same network as the
printers, passes each print from PenguinSlicer to the right printer, and reports back what each
printer is doing. To start, stop or restart it, follow
[Keep the printer connector running](run-the-printer-connector.md); to set one up for the first
time, [Set up a printer](set-up-a-printer.md).

## What it is and why it exists

PenguinSlicer runs on a server on the internet. Your printer sits on your own network. A Bambu Lab
printer with [LAN Only Mode](glossary.md#lan-only-mode) on does not talk to Bambu Lab's cloud at all: it
takes commands only from programs on its own network. A Prusa takes them from its
[PrusaLink](glossary.md#prusalink), which answers on that network too. So PenguinSlicer's server cannot reach the printer directly. The printer connector
closes that gap. It runs on a computer on the printer's network and makes only outgoing
connections: to the printer over the local network, and to PenguinSlicer over the internet. Nothing
on your network has to be opened to the internet for it.

What it does, in order:

1. It asks PenguinSlicer, every few seconds, whether there is anything for its printers.
2. When someone presses Send in PenguinSlicer, it downloads the
   [sliced file](glossary.md#sliced-file), sends it to the printer, and starts the print, but only
   once it has checked that the printer is free.
3. While the printer is on, it passes on what the printer reports: its state, the progress of a
   print, its nozzle, its [filament sources](glossary.md#filament-source) (the external spool or
   the slots of an AMS) and any fault. PenguinSlicer reads those reports to show the
   [printer-status icon](glossary.md#printer-status-icon), the
   [printer details](glossary.md#printer-details) and the print card.
4. When someone presses **Stop print**, it tells the printer to stop.
5. When someone presses **Show the camera**, it takes one picture from the printer's camera and passes
   it on. If the printer's light is off, it turns the light on for the picture and off again
   afterwards. It never reads the camera at any other time and keeps no picture.

### Why the access code never leaves it

A printer's [access code](glossary.md#access-code) is the code on its touchscreen that it asks for
before it takes commands. PenguinSlicer's server never stores it. You type it in PenguinSlicer when
you add the printer, and again only if it changes, on the printer's screen in the
[configuration area](glossary.md#configuration-area). PenguinSlicer passes it straight to the
printer connector, which keeps it in its files on its computer. You never type it into the printer
connector itself. The printer connector removes the
access code from every message it passes on. So nothing PenguinSlicer's server stores
holds the code that opens your printer. The cost is that the access code is shown in
PenguinSlicer only by asking the printer connector, and only while it is online.

The username and password of a Prusa's PrusaLink are treated the same way: PenguinSlicer passes them
to the printer connector, which alone keeps them. When the printer connector signs in to PrusaLink, it
sends proof that it knows the password, never the password itself.

### One or several printers

One printer connector can serve up to 10 printers on its network, Bambu Lab and Prusa together. A
[configuration](glossary.md#configuration) can hold up to 20 printer connectors, for example one per room or per site. Each
printer belongs to exactly one printer connector, and is in the same configuration as it. To let other
people use its printers,
[move the printer connector to another configuration](printers-section.md#moving-a-printer-connector-to-another-configuration).

### When it is not running

PenguinSlicer cannot see its printers or send to them. The
printer-status icon says Not connected, and the printer details say the printer connector is
offline, with the steps to start it. Prints already going on the printer carry on: the printer
does not need the printer connector to finish a print.

## What it needs

- A computer that stays on, with Windows, macOS or Linux, on the same network as the printers,
  and connected to the internet. While the computer sleeps or is off, the printer connector does
  not work. A computer that is on all the time, or set not to sleep while plugged in, works best.
- Windows 10 or 11, or a Mac with macOS 11 or later, with either kind of processor. On Linux, a
  64-bit Intel or AMD processor. There is no version for a Raspberry Pi or another Linux computer
  with an Arm processor. The Raspberry Pi that runs PrusaLink therefore cannot run it.
- A window that shows text: PowerShell or a window of its own on Windows, Terminal on macOS, a
  terminal on Linux. The printer connector has no icon: it is the text in that window.
- A place for its settings that is not synced to a cloud service, since they hold the printers' access
  codes and passwords. The home folder, where the steps on page 2 put it, is normally such a place.

Nothing starts the printer connector by itself when the computer starts, unless someone sets the
computer up to do that. See
[After the computer restarts](run-the-printer-connector.md#after-the-computer-restarts).

## The program

### One file

The printer connector is one program, `penguinslicer-connector`, on Windows
`penguinslicer-connector.exe`. It needs nothing else on the computer. The lines you paste on
[page 2](set-up-a-printer.md#run-the-printer-connector-the-first-time) download it into your home
folder and start it. The program already knows PenguinSlicer's address, so you never type it.

### On Linux

Open a terminal, paste these lines and press Enter:

```
curl -o penguinslicer-connector https://penguinslicer.popcornpenguins.com/connector/linux
chmod +x penguinslicer-connector
./penguinslicer-connector
```

The rest is as on a Mac. It runs on 64-bit Intel and AMD processors.

### Downloading it with a browser

You can also download the program with a browser, without a sign-in:

- For Windows: `https://penguinslicer.popcornpenguins.com/connector/windows`
- For a Mac, as a zip file: `https://penguinslicer.popcornpenguins.com/connector/mac.zip`

Move it into a folder of its own before you start it, since it keeps its settings beside itself.
Then double-click it. A computer is more careful with a program that came from a browser, so you
are more likely to meet one of the warnings below than with the pasted lines.

### What your computer may say

The program does not carry a publisher's name that Windows and macOS know, so they may warn you
about it, or refuse to start it. Your computer may use other words than these.

On Windows:

- Windows may say that it protected your PC. Press More info, then Run anyway.
- A browser may say that the file is not commonly downloaded. Choose to keep it.
- Windows may ask whether the program may be reached from the network. You can press **Cancel**:
  the printer connector works without it.
- Smart App Control, on some computers with Windows 11, blocks the program and offers no way round.
  Use another computer.
- A virus scanner may remove the program or stop it. Allow the program there, then paste the lines
  again.

On a Mac:

- macOS may ask whether Terminal may find devices on your local network. Press Allow. Without
  that, the printer connector cannot reach the printer.
- If you downloaded the program with a browser, macOS refuses to open it the first time. Close that
  message. Open System Settings, then Privacy & Security, and press Open Anyway beside the
  program's name.

On a computer that a school or a company manages, the settings may forbid programs like this one.
Whoever manages the computer can allow it, or you can use another computer on the same network as
the printer.

### It brings itself up to date at each start

Each time it starts, the printer connector asks PenguinSlicer whether there is a newer version. If
there is one for that kind of computer, it downloads it, puts it in its own place and carries on. It does the
same while it runs, once it has nothing to do, and its window says that it starts again. To update it
sooner, stop it and start it again. There is no installer. A new version does not always come out for
Windows, Mac and Linux at the same time.

When that does not work, it says why in one line that begins
`Could not update the printer connector`, and runs the version on the computer. So a printer
connector that worked before keeps working while PenguinSlicer cannot be reached.

### Its three commands

You type them in the folder that holds the program:

| Command | Windows | macOS or Linux | What it does |
|---|---|---|---|
| run | `.\penguinslicer-connector.exe` | `./penguinslicer-connector` | Starts the printer connector. Leave the window open. A double-click on the program does the same. |
| status | `.\penguinslicer-connector.exe status` | `./penguinslicer-connector status` | The connection check of each printer, then what PenguinSlicer sees. Changes nothing. |
| pair | `.\penguinslicer-connector.exe pair` | `./penguinslicer-connector pair` | Shows a new [pairing code](glossary.md#pairing-code), keeping the printers. It asks nothing, and it does not run while the printer connector is running. |

### No version number

Instead of a version number, the program is named by a code id, twelve letters and digits, and by
when it was built. Both appear on its first line, as in `The printer connector (code fd9f31483dc2,
built Sat 2026-12-05 14:03 PST)`. Whoever helps you with a problem may ask for them. An older copy
keeps working for what it knows, and PenguinSlicer says when it needs a restart to take an update.

It does not install itself as a service or start with the computer. You can
[set the computer to start it](run-the-printer-connector.md#a-computer-that-starts-it-by-itself).

## Its window

The printer connector's window on its computer shows only what a person needs to know, each line starting with
the date and the time on that computer. A quiet window is normal: everything else goes to its log file. These are every kind
of line it shows while it runs.

### Starting and stopping

- `The printer connector (code …, built …) is running for PenguinSlicer at …, for Shop H2S.` when it
  starts, naming its printer, or how many printers it serves.
- `The printer connector is stopping.` after Ctrl-C.
- `The printer connector is already running from this folder, in another window. Leave that one
  running, or stop it there first.` Only one copy runs in a folder at a time.

### Pairing

- `Pairing code: ABCD-1234. Type it into PenguinSlicer, under Add a printer connector, within 15
  minutes.` when it is not paired yet. It offers the pairing code to PenguinSlicer itself every 6 seconds,
  and shows a new pairing code if this one runs out.
- `The printer connector is paired with PenguinSlicer as Shop.` once someone typed the pairing code.
- `PenguinSlicer now names this printer connector Shop.` after a rename in the configuration area.
- `PenguinSlicer no longer accepts this printer connector's pairing. Type the new pairing code into
  PenguinSlicer to pair it again. Its printers stay.` followed by a new pairing code.
- `PenguinSlicer did not recognise this printer connector's pairing. It keeps trying. If this goes
  on, run .\penguinslicer-connector.exe pair on this computer to pair it again.`
- `Someone removed this printer connector in PenguinSlicer. It no longer keeps the access codes of
  the printers it served there.`

### Printers

- `Bench H2S is added. This printer connector now sends prints to it.`
- `Bench H2S was removed in PenguinSlicer. This printer connector no longer keeps its access code.`
- `PenguinSlicer has no record of the printer Bench H2S. Add it again on the page, or delete this
  printer connector's folder to remove its access code.`
- `The printer's IP address changed from 192.0.2.40 to 192.0.2.41 at 2:15 pm. PenguinSlicer found
  the printer by its serial number and reconnected.` The printer connector looks for a printer that
  stops answering on its own network, and follows it to a new address when the
  [serial number](glossary.md#serial-number) matches. It does not look for a Prusa.

For a Prusa, the lines about a printer removed or not known say `its username and password` where these
say `its access code`. When a printer connector that served a Prusa is removed, the line says
`usernames and passwords` too.

### Silences

Each silence gets one line when it begins and one when it ends:

- `PenguinSlicer has not answered since 8:51 pm.` then `PenguinSlicer is answering again, after 12
  minutes.`
- `Shop H2S has not answered since 8:51 pm.` then `Shop H2S is answering again, after 40 seconds.`

### Prints

- `A print arrived from PenguinSlicer.`, or with several printers `A print for Shop H2S arrived
  from PenguinSlicer.`
- `The print started.`
- `The print finished.`, `The print ended at the printer.` or `The printer connector lost sight of
  the print.`
- `Stopping the print, as asked in PenguinSlicer.`, or `Stopping the print on Shop H2S, as asked in
  PenguinSlicer.`
- `The print could not be sent to the printer.`, followed by the step that failed:
  - `This computer could not download the file.`
  - `The printer did not take the file.`
  - `The printer was busy.`
  - `The filament source was empty.` or `The filament source cannot be used.`
  - `The printer did not respond.`
  - `The printer did not start the print.`
  - `This computer could not save a file.`
  - `Someone cancelled it in PenguinSlicer.`
  - `Something went wrong on this computer.`

PenguinSlicer shows the same events in its own words on the print card and in the printer details,
with what to do; see [Errors and warnings](errors.md#the-send-step-and-a-print).

## The connection check

`status` runs the connection check for each Bambu Lab printer: six steps that find the first thing keeping
this computer from the printer, and say that one thing. It stops at the first step
that fails and marks the rest not reached. `status` shows each step's outcome, then one line that
begins `printer:`. When every step passed, that line reads
`printer: answering; all six steps of the connection check passed`.

| Step, as `status` names it | What it tests | What it says when it fails |
|---|---|---|
| reach the printer's two ports | Opens the printer's two network ports, each within 5 seconds | `This computer cannot reach the printer at that address: the printer is off, the address is wrong or has changed, or this computer is on a network other than the printer's (…).` |
| nothing on this computer in the way | Asked only when the ports failed: whether the computer's own system is blocking the printer connector | On a Mac, when macOS blocks it: `macOS is keeping the printer connector from reaching the printer. In System Settings, Privacy & Security, Local Network, allow the app this window belongs to (Terminal or the one you use). If this window belongs to a session (tmux, screen) that was started before you allowed it, run the printer connector from a new window.` |
| the secure connection | The printer's encrypted connection, and that the printer there has the serial number expected | `The secure connection to the printer failed: ….`, or `The device at that address is not the printer with that serial number: …. Check the serial number on the printer's screen, under Settings, then Device and Serial Number.` |
| the login | The login with the access code, within 10 seconds | `The printer refused the access code. Read the access code on the printer's touchscreen. Then, in PenguinSlicer, open the printer's screen in the configuration area, press Change beside Access code and type it there.` or, for any other failure, `The printer did not complete the login (…). Run .\penguinslicer-connector.exe status again; if it goes on, turn the printer off and on.` |
| the first printer message | Asks the printer for a report under its serial number; one must come within 10 seconds | `The printer accepted the access code and sent nothing under this serial number: check the serial number, then that the printer is in LAN-only mode with Developer Mode on.` |
| the file port | The same login on the printer's file port, which a send uses to upload | `The printer's file port refused the same login: a send would fail at the upload (…).` |

In the secure connection's line, the printer's screen is its touchscreen. After the access code is
typed, press **Save**: see
[Changing the access code or the IP address](printers-section.md#changing-the-access-code-or-the-ip-address).

The check blames the computer's own system only when it has evidence. On a Mac, it tries the same
connection with a tool macOS always lets reach the local network. If that tool gets through, macOS
is blocking the printer connector. On Windows and Linux there is no such test yet, so a failure
there is always reported as the first step's.

These sentences appear only in the printer connector's window; PenguinSlicer's own screens never
show them. When a printer cannot be connected to while the printer connector runs, the printer
details in PenguinSlicer give the same diagnosis with steps: see
[Errors and warnings](errors.md#not-connected).

### What status says of a Prusa

For a Prusa there are no six steps. The printer connector asks PrusaLink once, and says what came back
in one line:

| The line | What to do |
|---|---|
| `printer: answering; PrusaLink took the username and password` | Nothing. |
| `printer: PrusaLink did not accept the username and password` | In PenguinSlicer, [change them](printers-section.md#changing-a-prusas-ip-address-username-or-password) to the ones that open the PrusaLink page of the printer. |
| `printer: what answers at its IP address is not PrusaLink` | Read the IP address on the printer's own screen, and change it in PenguinSlicer. |
| `printer: PrusaLink at its IP address is another printer's` | The same. |
| `printer: PrusaLink did not answer (…)` | Check that the printer and its Raspberry Pi are on, and that the Raspberry Pi and this computer are on the same network. Then compare the IP address. |

### What status also says

Before the check it lists the printer connector's code id, PenguinSlicer's
address, the printer connector's id, the pairing code waiting (if any), whether it is paired, and
for each printer its IP address, serial number and name. After the check, its last line begins
`PenguinSlicer:` and says what PenguinSlicer sees:

| The line | What it means | What to do |
|---|---|---|
| `PenguinSlicer: answering; it hears the printer connector and shows the printer as online` | It is running and PenguinSlicer hears it. | Nothing. |
| `…shows the printer as offline`, or `…has not yet heard the printer connector run since it started…` | It is not running, or has not reached PenguinSlicer for 2 minutes. | Start it. |
| `PenguinSlicer: not reachable (…)` | This computer cannot reach PenguinSlicer at all. | Check the computer's internet connection, then run `status` again. |
| `…it no longer accepts the printer connector's pairing…`, or `…someone removed this printer connector there…` | It must be paired again. | Start it, and type the pairing code it shows under Add a printer connector. |
| `…it did not recognise this printer connector's pairing…` | It must be paired again, and cannot show a pairing code by itself. | Stop it if it is running, run `pair`, then start it, and type the pairing code. |
| `PenguinSlicer: not paired yet: waiting for the pairing code …` | The pairing code it shows has not been typed yet. | Type it under Add a printer connector. |
| `PenguinSlicer: not paired: run … to show a pairing code` | It has never been paired from this folder. | Start it. |

`status` does not stop or change a printer connector that is running, so it is always safe to run.
It can take several seconds per printer when a printer does not answer, because each step waits
before it gives up.

## Its settings file

Everything the printer connector keeps is in one folder named `printer-connector`, next to
the program. It holds:

- `config.toml`, its settings: PenguinSlicer's address, the printer connector's id and its pairing,
  and for each Bambu Lab printer its id, IP address, serial number, access code, name and model;
- `prusa-printers.toml`, once you add a Prusa: for each one its id, IP address, serial number, username,
  password, name and model;
- the pairing code being offered, until someone types it;
- a lock file while the printer connector is running, so that a second copy in the same folder refuses to start;
- the last connection to each printer, so it knows where to look when a printer stops answering;
- while a print is being started, a note that it sent the start, so that a restart at that moment
  never starts the print twice;
- `logs/`, its log file.

### Why its files hold access codes, and what that means for you

The access codes, and the passwords of Prusa printers, have to live
somewhere the printer connector can read them, and keeping them on the computer on the printers'
network is what keeps them off PenguinSlicer's server. They are plain files: this version of the
printer connector does not use the operating system's protection for secrets. So:

- Keep the folder on a computer only trusted people can use, and not in a folder synced to a cloud.
- Do not delete the folder while the printer connector is in use: without it, it must be paired
  again and every printer added again.
- When a printer connector will not run again, delete its folder. The configuration area's question
  when you remove one says so too.
- To move it to another computer, copy the folder there, then pair it again with `pair`. Its printers stay. See
  [Moving the printer connector to another computer](run-the-printer-connector.md#moving-the-printer-connector-to-another-computer).

Only one command changes the settings at a time: `pair` refuses to run while the printer connector is running in
the same folder, and says so.

## How many printers

- One printer connector serves at most 10 printers. Adding an eleventh is refused with "The printer
  connector Shop already serves 10 printers."
- A configuration holds at most 20 printer connectors: "This Onshape group already has 20 printer
  connectors."
- A printer belongs to one printer connector. To move a printer to another printer connector, remove
  it and add it again there.

The printer connector stays connected to each of its printers all the time, so one computer serving
many printers does more work; pair a second printer connector on another computer if the first
struggles.

## Its log

The printer connector writes every line it shows, and much more, to `connector.log` in the folder
`logs` inside `printer-connector`: each try, each wait and each step of a print, and the details of
any error. The log is at most five files of 2 MB each; the oldest is removed as a new one begins.
`pair` and `status` write no log file.

You do not usually need the log. The printer connector also sends what it reports to PenguinSlicer,
along with the printer's own messages with the access code or the password removed, so PenguinSlicer developers can
usually see what went wrong without asking you for the file. To report a problem, see
[Reporting a problem](when-something-goes-wrong.md#reporting-a-problem).
