# How to pair a printer

Pairing joins your group to its printer, once. After that, everyone in your group can send
a sliced plate to that printer from PenguinSlicer. A group has one printer.

If you came here from PenguinSlicer's **Send** step, where it says "Sliced file cannot be
sent directly to printer.", your group has no printer paired yet. You can still press
**Download the sliced file** there and print the file another way; this page is how to pair
the printer so that the next plate can be sent straight to it. The pairing itself is done in
two places: first at the computer running the printer connector, then in PenguinSlicer, in
the **printer details**, which open from the printer's status at the top right of the panel
on every step.

This page has not yet been tried at a real printer from start to end. A few of its steps are
therefore unconfirmed; they are marked, and listed at the end under
[What has not been tried at a real printer](#what-has-not-been-tried-at-a-real-printer).

## What you need

- **A computer for the printer connector**, on the same network as the printer, that can
  be left switched on whenever you want to print. It runs the printer connector, which
  passes your plates to the printer. The printer connector runs
  only while its window is open and the computer is on.
- **Someone at that computer, and someone signed in to PenguinSlicer.** They can be the
  same person, or two people on the telephone. Anyone in the group can do either part.
- **About a quarter of an hour.** The pairing code the printer connector shows is good for
  fifteen minutes.

## At the printer

1. On the printer's own screen, open the settings page **LAN Only**. Switch on the
   printer's **LAN-only mode** and its **Developer Mode**, both on that page. The page says
   that the mode ends the printer's connection with Bambu's cloud and its telephone app.
2. On the same page, note the printer's **access code** (the password the printer shows for
   programs on its network) and its **address** on the network. On the page **Device and
   Serial Number**, note its **serial number**. You will type them into the printer connector
   in a moment, the address and serial number only if the printer connector cannot find the
   printer by itself.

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
   printer's access code.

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
3. **Start the pairing.** In the terminal window, in that directory, type:

   - Windows:

     ```
     uv run connector.py pair
     ```

   - macOS and Linux:

     ```
     ./connector.py pair
     ```

   The first start takes a little longer: it fetches the printer connector and what it needs.
   The printer connector listens on the network for five seconds for printers announcing
   themselves, and lists those it hears, each with a number: type the number of yours. If
   it hears none, which is usual on a network that keeps its computers apart, it asks you
   to type the printer's address, checks at once that this computer can reach the printer
   there, and asks for its serial number. It then asks for the access code, connects to the
   printer and waits up to twenty seconds for the printer to answer.

   - If something is in the way, the printer connector says what it found, in one sentence
     for the first thing that is wrong, and saves nothing
     ([When something is wrong](#when-something-is-wrong)). Fix that one thing and start the
     pairing again.
   - If the printer answers, the printer connector shows a **pairing code**: eight letters
     and digits in two groups of four, such as `B6MQ-DN77`.

   The printer connector always tells you its next command as your computer takes it, so
   if the browser saved the file under another name, such as `connector (1).py`, follow
   what it says.
4. **Start the printer connector and leave it running.** In the terminal window, type
   `uv run connector.py run` on Windows, or `./connector.py run` on macOS and Linux.

   Leave that window open. Until the pairing is finished the printer connector shows the
   pairing code, and a new code when the old one has run out. Each line it shows begins
   with the date and the time. Nothing starts the printer connector again after the
   computer restarts: whoever uses that computer starts it again the same way.

If you had to type the printer's address, the printer has not told the printer connector
its name, and PenguinSlicer calls it "Bambu Lab printer". If the printer connector found the
printer by itself, PenguinSlicer uses the name the printer reports, the one its owner gave
it at the printer.

## In PenguinSlicer

1. Open PenguinSlicer and sign in. At the top right of the panel, the printer's status
   reads **No printer**. It is there on every step, so you can pair from whichever step
   you are on, before or after slicing a plate.
2. Rest the pointer on it, or click it, to open the **printer details**. They say
   "PenguinSlicer needs to be paired with a printer." and hold a field, **Pairing code**,
   with a **Pair** button.
3. Type the code the printer connector shows, in capitals or small letters, with or
   without its hyphen, and press **Pair**.

What you see next:

| What happened | What you see |
|---|---|
| The code is right | The form goes, and a message says, for example, "Paired with Shop H2S. Everyone in Maker Club can now send to it.", with your printer's name as the printer itself reports it and your group's name. For a few seconds the printer's status shows a grey dot and "…", while it waits to hear from the printer connector; then it shows the printer's state, such as **Free** |
| No printer connector is showing that code | "No printer connector is showing that code right now. Check the code and try again in a moment." This is the one answer to every wrong code: mistyped, run out after its fifteen minutes, or already used. Now and then, for a few seconds, it is also the answer to a right code; so if you are sure of the code, wait ten seconds and type it again |
| Too many wrong codes | The field and the button are switched off, with a sentence saying how long to wait, such as "Too many wrong codes. Wait a minute, then try again." |
| Your group already has a printer paired | "This group already has a printer paired, Shop H2S. Unpair Shop H2S in the printer details first, then type the new code." |

The printer connector says on its own screen that it is paired. From then on it keeps the
pairing: switching that computer off and on again, or leaving it off for a long time, needs
no pairing again, only starting the printer connector again.

If fifteen minutes pass before anyone types the code, the printer connector makes a new code
and shows it. Type the new one.

## Unpairing, and pairing again

At the bottom of the printer details is a link, **Unpair this printer**. It asks first;
once you unpair, nobody in the group can send to that printer until it is paired again.
While a print sent from PenguinSlicer is going on, the link is switched off and says why:
unpair the printer once the print has ended. After an unpairing, the printer connector says
on its screen that it has been unpaired and how to pair it again.

To pair again after an unpairing, start again from **Start the pairing** at the computer
running the printer connector, and type the new code in PenguinSlicer.

Starting the pairing on a printer connector that is already paired changes nothing: it says
that it is already paired and names the printer. To pair it afresh on purpose, first unpair
the printer in PenguinSlicer, then type at the computer running the printer connector
`uv run connector.py pair --fresh` on Windows, or `./connector.py pair --fresh` on macOS and
Linux. It shows a new code; type it in PenguinSlicer.

If the printer connector says that it must be paired again and shows a new code by itself
(this can happen when it was switched off for more than a week), unpair the printer in
PenguinSlicer and type the new code.

## Bringing the printer connector up to date

The printer connector brings itself up to date each time it starts: it fetches its latest
code from PenguinSlicer, and what that code needs from the public Python package index.
When the printer details say "The printer connector for Shop H2S is out of date.", stop the
printer connector (close its window, or press Ctrl-C in it) and start it again with its
run command. It keeps its pairing, so no pairing again is needed.

When PenguinSlicer or the package index cannot be reached at a start, the printer connector
says in one line that it could not fetch its latest code and runs the copy already on that
computer, so a printer connector that was working keeps working. Only its very first start
needs both.

## When something is wrong

- **The printer connector says what is in the way.** When it cannot talk to the printer,
  the printer connector checks, step by step, whether it can reach the printer's address,
  whether something on this computer is in the way, the secure connection, the access code,
  the serial number, and the port the plates are sent through, and says what it found at the
  first step that fails, in one sentence that says what to do. On a Mac, for example, it
  may say that macOS is keeping it from the printer, and where in System Settings to allow
  it. Do what that sentence says, then start the pairing again.
- **The printer's status reads Offline.** Nothing has been heard from the printer connector
  for two minutes. Check that the computer is on, that the printer connector's window is
  still open, and that the computer is on the network. The printer connector has a third
  command, which runs the same check and says what it sees (each step, and whether
  PenguinSlicer hears it) without disturbing it: `uv run connector.py status` on Windows,
  or `./connector.py status` on macOS and Linux.
- **The printer's status reads Offline and the details say PenguinSlicer cannot reach the
  printer.** The printer connector is running, but the printer is not responding to it, and
  the printer connector's screen says since when. Check that the printer is on and connected
  to the same network as the computer running the printer connector, and that its address
  has not changed: an address that changes needs the pairing started again, with the new
  address.

## What has not been tried at a real printer

The whole chain (PenguinSlicer in a browser, PenguinSlicer itself and the printer connector)
has been tried together on one computer, against a simulated printer, as PenguinSlicer
stands on Fri 2026-12-04, with the printer connector downloaded and run as this page says.
The first setup at a real Bambu Lab H2S, on Thu 2026-12-03, with the printer connector of
before this page's commands, found where the printer shows its values and paired it. These
steps are still to be confirmed at the H2S
([the checklist for that session](session-at-the-h2s.md) says how each will be confirmed):

- **The printer's mode.** PenguinSlicer expects the printer to be in its LAN-only mode
  with Developer Mode switched on, because the printer is believed to refuse a print
  started by other programs in any other mode.
- **Finding the printer on the network.** Whether the printer connector can find the
  printer by itself, or whether you will have to type its address and serial number.
- **Windows.** The printer connector has never been run on Windows, the likely system of the
  computer it runs on. Installing uv, downloading the file, pairing, running it and getting
  past the computer's firewall are all untried there; what Windows does to a program
  reaching the local network is not known, so the printer connector cannot yet say so when
  that is what is in the way. Everything else has been tried on Linux, and on macOS with
  the printer connector of before.
- **How long the printer takes to answer** the printer connector the first time.
