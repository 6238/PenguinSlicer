# How to pair a printer

Pairing joins a printer connector to your Onshape group, once, and adding a printer gives that
printer connector a printer to serve. After that, everyone in your Onshape group can send a
sliced file to that printer from PenguinSlicer. An Onshape group can have up to 20 printer
connectors, and each printer connector up to 10 printers on its network.

If you came here from PenguinSlicer's **Send** step, where it says "This Onshape group has no
printer yet." (or, on a page opened before PenguinSlicer's update for several printers,
"Sliced file cannot be sent directly to printer."), you can still press **Download the sliced file** there and print the file
another way; this page is how to set up the printer so that the next sliced file can be sent
straight to it. The work is done in two places: first at the computer running the printer
connector, then in PenguinSlicer, in the **Printers** section of the configuration, which
opens from the gear beside the configuration's name at the top of the panel.

This page has not yet been tried at a real printer from start to end. A few of its steps are
therefore unconfirmed; they are listed at the end under
[What has not been tried at a real printer](#what-has-not-been-tried-at-a-real-printer).

## What you need

- **A computer for the printer connector**, on the same network as the printer, that can
  be left switched on whenever you want to print. It runs the printer connector, which
  passes your sliced files to the printer. The printer connector runs only while its window
  is open and the computer is on. One printer connector serves every printer on its network.
- **Someone at that computer, and someone signed in to PenguinSlicer.** They can be the
  same person, or two people on the telephone. Anyone in the Onshape group can do either
  part.
- **The printer's serial number, IP address and access code**, read from the printer's own
  screen.
- **About a quarter of an hour.** The pairing code the printer connector shows is good for
  fifteen minutes.

## At the printer

PenguinSlicer reaches a printer only when two settings on the printer's own screen are both
on: **LAN Only Mode** and **Developer Mode**.
[Getting a Bambu Lab printer ready for PenguinSlicer](bambu-lab-printer-ready.md) says, for
each model, where to switch them on, what they change on the printer, and where the printer's
screen shows its serial number, IP address and access code.

1. On the printer's screen, switch on LAN Only Mode and Developer Mode, as that guide says
   for its model.
2. Note the printer's **access code** (the password the printer shows for programs on its
   network), its **IP address** and its **serial number**. You type them into PenguinSlicer
   in a moment.

## At the computer running the printer connector

1. **Install uv.** The printer connector runs with uv, a small free program that runs
   Python programs and fetches what they need; it brings its own Python, so nothing else is
   installed by hand. It must be version 0.8.14 or later. Open a terminal window (on Windows,
   PowerShell) and type the one line for your computer, from uv's maker:

   - Windows:

     ```
     powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
     ```

   - macOS and Linux:

     ```
     curl -LsSf https://astral.sh/uv/install.sh | sh
     ```

   Then close that window and open a new one. If uv is already installed, this line brings
   it up to date:

   ```
   uv self update
   ```

2. **Download the printer connector.** It is one file, `connector.py`, at PenguinSlicer's
   address followed by `/connector.py`: the address you open PenguinSlicer at in your
   browser, such as `https://` followed by its name, then `/connector.py`. No sign-in is
   needed. Put it in a new directory of its own on that computer, made for it, and **not**
   in one that is synced to a cloud (such as OneDrive, iCloud Drive, Dropbox or Google
   Drive): the printer connector keeps its settings beside the file, and they hold the
   printers' access codes.

   - Windows: open that address in the browser and save the file into that directory. Then,
     in the terminal window, go to it (`cd` followed by its path).
   - macOS and Linux: in the terminal window, go to that directory and type this one line,
     with PenguinSlicer's address in place of `ADDRESS`; it downloads the file and lets it
     be run:

     ```
     curl -fLo connector.py ADDRESS/connector.py && chmod +x connector.py
     ```

   The file already knows the PenguinSlicer it came from, so you never type that address
   into the printer connector.
3. **Start the printer connector and leave it running.** In the terminal window, in that
   directory, type:

   - Windows:

     ```
     uv run connector.py run
     ```

   - macOS and Linux:

     ```
     ./connector.py run
     ```

   The first start takes a little longer: it fetches the printer connector and what it needs.
   It asks nothing. It shows a **pairing code**, eight letters and digits in two groups of
   four, such as `B6MQ-DN77`, with the line "Type it into PenguinSlicer, under Add a printer
   connector, within 15 minutes."

   Leave that window open. Until the pairing is finished the printer connector shows the
   pairing code, and a new code when the old one has run out. Each line it shows begins
   with the date and the time. Nothing starts the printer connector again after the
   computer restarts: whoever uses that computer starts it again the same way.

   The printer connector always tells you its next command as your computer takes it, so
   if the browser saved the file under another name, such as `connector (1).py`, follow
   what it says.

## In PenguinSlicer

**Pair the printer connector.**

1. Open PenguinSlicer and sign in. At the top of the panel, press the gear beside the
   configuration's name (its tooltip reads "Configuration"). The configuration opens over
   the panel.
2. Choose **Printers**, then **Add a printer connector**. (While the Onshape group has no
   printer, the printer-status icon at the top right of the panel, there on every step,
   reads **No printer**; its link
   **How to pair a printer** opens the same screen.)
3. Under **Code**, type the code the printer connector shows, in capitals or small letters,
   with or without its hyphen. Under **Name for this printer connector**, give it a name
   people will know, such as the room it is in. Press **Pair**.

| What happened | What you see |
|---|---|
| The code is right | "The printer connector Shop is paired. Add its printers next.", with the name you gave. The printer connector's window says that it is paired with PenguinSlicer, with that name |
| No printer connector is showing that code | "No printer connector is showing that code right now. Check the code and try again in a moment." This is the one answer to every wrong code: mistyped, run out after its fifteen minutes, or already used. So if you are sure of the code, wait ten seconds and type it again |
| The name is taken | "Another printer connector of this Onshape group is named Shop. Choose another name." |
| The Onshape group already has 20 printer connectors | "This Onshape group already has 20 printer connectors. Remove one before pairing another." |

**Add the printer.**

4. In the Printers section, under the printer connector, choose **Add a printer to Shop**.
5. Fill in **Name** (how people will know the printer, such as Shop H2S), **Serial number**,
   **IP address** and **Access code**, as the printer's screen shows them. Press
   **Add printer**.

The button reads "Adding…" and a line says that the printer connector is connecting to the
printer. The printer connector checks, within a minute, that the printer at that IP
address has that serial number and takes that access code. PenguinSlicer passes the access
code to the printer connector and does not keep it: only the printer connector's computer
holds it.

| What happened | What you see |
|---|---|
| The printer is added | "Shop H2S is added. Everyone in Maker Club can now send to it.", with the nozzle it reports, now in its list of nozzles. For a model PenguinSlicer has not printed on yet, a line says to watch the printer's own screen during its first prints, with a link to [First prints on a new model](first-prints-on-a-new-model.md) |
| The access code is wrong | "The printer rejected the access code. Check the access code on the printer's screen, then press Add printer again." |
| Nothing answered at that IP address | "Nothing answered at that IP address within 15 seconds. Check the IP address on the printer's screen, and that the printer is on." |
| Another printer is at that IP address | "The printer at that IP address has another serial number. Check the serial number and the IP address on the printer's screen." |
| The printer answered but would not connect | "The printer answered, but the printer connector could not connect to it. Check that LAN Only Mode and Developer Mode are on." |
| The printer connector is offline | "The printer connector Shop is offline. Start it, then press Add printer again." |

What you typed stays in the form after a failure, so you can correct one field and press
**Add printer** again. When it worked, the printer is listed under its printer connector,
and the printer-status icon at the top right shows its state, such as **Free**.

The printer connector keeps the pairing and its printers: switching that computer off and on
again, or leaving it off for a long time, needs no pairing again, only starting the printer
connector again.

## A printer's screen, and removing

In the Printers section, choose a printer to open its screen. It shows the printer's serial
number, IP address and access code, asked from the printer connector as the screen opens
(they are shown only while the screen is open, and only while the printer connector is
running), its name, and its list of nozzles, where you add the other nozzles you fit. At the
bottom, **Remove this printer** asks first; once you remove it, nobody in the Onshape group
can send to it until it is added again. A print going on it keeps printing.

A printer connector's screen has **Remove this printer connector**, which removes its
printers too. If it will not run again, delete it from its computer, since its files hold the
printers' access codes.

## Pairing again

A printer connector shows a new pairing code by itself when PenguinSlicer no longer accepts
its pairing, or when someone removed it in PenguinSlicer. Type the new code under **Add a
printer connector**, as above. A printer connector paired again into the same Onshape group
keeps the printers PenguinSlicer still knows; add any other with **Add a printer**.

To pair a printer connector again on purpose (for example after moving it to another
computer), stop it, then type at its computer `uv run connector.py pair` on Windows, or
`./connector.py pair` on macOS and Linux. It asks nothing, shows a new code and keeps the
printers it holds; start it again and type the code under **Add a printer connector**.
[The guide page on the printer connector](printer-connector.md#moving-the-printer-connector-to-another-computer)
gives every step of a move.

## Bringing the printer connector up to date

The printer connector brings itself up to date each time it starts: it fetches its latest
code from PenguinSlicer, and what that code needs from the public Python package index.
When PenguinSlicer says that the printer connector is out of date, or that it needs a restart
to take PenguinSlicer's update, stop it
(close its window, or press Ctrl-C in it) and start it again with its run command. It keeps
its pairing and its printers, so no pairing again is needed.

When PenguinSlicer or the package index cannot be reached at a start, the printer connector
says in one line that it could not fetch its latest code and runs the copy already on that
computer, so a printer connector that was working keeps working. Only its very first start
needs both.

## When something is wrong

- **The printer-status icon reads Not connected.** Open the printer details from the icon:
  they say what PenguinSlicer saw, when the printer was last connected and what to do, step
  by step. When the printer connector itself is offline, nothing has been heard from it for
  two minutes: check that the computer is on, that the printer connector's window is still
  open, and that the computer is on the network
  ([the guide page on the printer connector](printer-connector.md) says how to check that it
  is running and how to start it). The printer connector has a command that runs the same
  check and says what it sees (each step for each printer, and whether PenguinSlicer hears
  it) without disturbing it: `uv run connector.py status` on Windows, or
  `./connector.py status` on macOS and Linux.
- **The printer's access code or IP address changed.** No pairing again is needed, and
  nobody has to go to the computer running the printer connector (see below).

## When the access code or the IP address changes

A printer's access code changes when someone changes it on the printer's screen, and its IP
address often changes when the printer restarts. Either one stops PenguinSlicer from
connecting to the printer, and the printer details then say which.

**An IP address that changed** is usually found again without anyone doing anything. While
it cannot connect, the printer connector looks for the printer on its own computer's
network, by the printer's serial number, a few minutes into the outage and then every half
hour, and reconnects when it finds it. The printer details then say that the printer's IP
address changed, for a day.

**To enter a new access code or IP address yourself,** from any browser where PenguinSlicer
is open, by any user of the Onshape group:

1. At the printer, on its screen, read the access code or the IP address, as
   [Getting a Bambu Lab printer ready for PenguinSlicer](bambu-lab-printer-ready.md) says for
   its model.
2. In PenguinSlicer, open the configuration with the gear, choose **Printers**, then the
   printer.
3. Press **Change** beside the access code or the IP address, type the value you read on the
   printer's screen, and press **Save**.

One line under the field then says what happened. When it worked, it reads, for example,
"Shop H2S accepted the new access code." or "Shop H2S is connected at" and the IP address,
and the printer-status icon turns back to the printer's state, such as **Free**. A wrong
value never replaces one that works: the line says so, and the printer connector keeps the
value it had.

The printer connector must be running to take the change. When it is offline, PenguinSlicer
keeps trying to hand the change over for 10 minutes, and the line says so; start the printer
connector on its computer within that time, or enter the change again after starting it.

## What has not been tried at a real printer

The whole chain (PenguinSlicer in a browser, PenguinSlicer itself and the printer connector)
has been tried together on one computer, against simulated printers, as PenguinSlicer stands
on Thu 2026-12-17: pairing a printer connector and adding two printers from the Printers
section, and sending to one while the other prints. The printer connector was first
installed, paired and run on Windows on Sat 2026-12-05, and printed on a Bambu Lab H2S from
there, with the way of pairing of that day: one printer, found and typed at the printer
connector. These steps are still to be confirmed at a real printer
([the checklist for the session at the H2S](session-at-the-h2s.md) says how each will be
confirmed):

- **Adding a printer from the Printers section**, and the printer connector's check of its
  serial number, IP address and access code.
- **A printer's screen** asking the printer connector for the three values.
- **Several printers on one printer connector.**
- **Models other than the H2S.** PenguinSlicer sends to them as believed models; the first
  prints on each are watched as
  [First prints on a new model](first-prints-on-a-new-model.md) says.
- **Windows.** What Windows does to a program reaching the local network when its firewall
  is in the way has not been seen, so the printer connector cannot yet say so when that is
  what is in the way.
- **A changed access code or IP address.** Entering a new access code or IP address on the
  printer's screen in the Printers section, and the printer connector finding the printer
  again at a new IP address by itself, have been tried only against the simulated printer.
