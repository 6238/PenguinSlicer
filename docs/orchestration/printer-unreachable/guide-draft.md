# The printer connector: checking it, starting it and restarting it

The printer connector is a small program that links PenguinSlicer to your printer. It runs on
a computer that is on the same network as the printer, and it must keep running for
PenguinSlicer to see the printer and send prints to it.

PenguinSlicer sends you to this page when it asks you to check that the printer connector is
running, to start it or to restart it. Everything here is done on the computer running the
printer connector. The printer details in PenguinSlicer say which kind of computer that is
and who paired the printer, when PenguinSlicer knows.

If the printer has never been paired, this is the wrong page. Follow
[How to pair a printer](https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md)
first.

## Find the printer connector on the computer

The printer connector is one file, `connector.py`, in a folder of its own. Whoever paired the
printer chose that folder. The printer connector keeps its settings and a `logs` folder beside
the file.

It runs in a terminal window: PowerShell on Windows, Terminal on macOS, a terminal on Linux.
It has no icon and no window of its own.

Some computers are set up to start the printer connector by themselves when someone signs in.
On such a computer there may be no terminal window to see. The check below works either way.

## Check that it is running

1. Open a new terminal window. On Windows, open PowerShell.
2. Go to the folder that holds `connector.py`. Type `cd`, a space, and the folder's path, then
   press Enter.
3. Type the status command and press Enter.

   - Windows:

     ```
     uv run connector.py status
     ```

   - macOS and Linux:

     ```
     ./connector.py status
     ```

The command shows the printer's IP address and serial number, then checks in six steps whether
this computer can connect to the printer, then asks PenguinSlicer what it sees. It changes
nothing and does not disturb a printer connector that is running. Read the last line, which
begins with `PenguinSlicer:`.

- `PenguinSlicer: answering; it hears the printer connector and shows the printer as online`
  means the printer connector is running. You do not need to start it.
- A last line that says the printer is `offline`, or that PenguinSlicer has not yet heard the
  printer connector, means it is not running. Start it as described next.
- `PenguinSlicer: not reachable` means this computer cannot get to PenguinSlicer. Check that
  it is connected to the internet.

The line above it that begins with `printer:` says whether the printer itself is answering,
and if not, what is in the way.

## Start it

1. Check that the computer is on, awake and connected to the internet.
2. Open a terminal window and go to the folder that holds `connector.py`, as above.
3. Type the run command and press Enter.

   - Windows:

     ```
     uv run connector.py run
     ```

   - macOS and Linux:

     ```
     ./connector.py run
     ```

4. Leave the window open. Closing it stops the printer connector.

Each line the printer connector shows begins with the date and the time. Within 1 minute,
the printer's status at the top right of PenguinSlicer stops reading Offline.

Each time it starts, the printer connector fetches its latest version from PenguinSlicer. The
first lines it shows say so. If it cannot fetch it, it says that in one line and runs the
version already on the computer.

## Restart it

Restarting keeps the pairing. You do not need a new pairing code.

1. Find the terminal window where the printer connector is running.
2. Click in that window and press Ctrl-C. The printer connector stops. Closing the window
   also stops it.
3. Start it again with the run command, as under [Start it](#start-it).

If the computer starts the printer connector by itself and there is no window to stop, sign
out of the computer and sign in again, or restart the computer. Then run the status command
to check that it is running.

On a Mac, after you change the Local Network permission in System Settings, close the
terminal window completely and open a new one before you start the printer connector. A
window that was open before the change does not get the new permission.

## After the computer restarts

Unless someone has set the computer up to do it, nothing starts the printer connector after
the computer restarts or after the person who started it signs out. Someone has to start it
again with the run command.

To have it start by itself, set the computer to run the run command, from the folder that
holds `connector.py`, when a person signs in. On Windows that is a task in Task Scheduler or
a shortcut in the Startup folder. On macOS it is a login item. The printer connector needs
the same network as the printer, so a computer that sleeps or changes networks will go
offline in PenguinSlicer until it is back.

## If the commands do not work

- **The terminal says it cannot find `uv`.** The printer connector runs with uv, a free
  program that runs Python programs. Install it as step 1 of
  [How to pair a printer](https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md#at-the-computer-running-the-printer-connector)
  says, open a new terminal window, and try again.
- **The terminal says it cannot find `connector.py`.** The terminal is in the wrong folder.
  Go to the folder that holds `connector.py` and try again. If the file was saved under
  another name, such as `connector (1).py`, use that name in the command.
- **The printer connector says it is not paired.** Follow
  [How to pair a printer](https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md).
- **The printer connector starts, but PenguinSlicer still reads Offline after 2 minutes.**
  Check that the computer is connected to the internet. Then run the status command and read
  what it says about PenguinSlicer.
- **The printer connector is running, but PenguinSlicer says it cannot connect to the
  printer.** The printer connector is fine. Follow the steps PenguinSlicer shows in the
  printer details.

## Where its log is

The printer connector writes what it does to the file `connector.log`, in the `logs` folder
beside `connector.py`. PenguinSlicer also
keeps what the printer connector reports, so whoever looks after PenguinSlicer can usually
see what went wrong without this file.
