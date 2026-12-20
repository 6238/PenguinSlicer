# The printer connector: starting it, restarting it and checking that it is running

<!--
Bring this page up to date whenever the way the printer connector is started changes: its
commands, the folder it keeps its settings in, or a new way of starting it. PenguinSlicer's
messages link to the headings "Check that it is running" and "Restart it" by their anchors
(#check-that-it-is-running and #restart-it, fixed in contracts/wizard-front-server.md), so
keep those two headings word for word.
-->

The printer connector is the program that links PenguinSlicer to the printer. It runs on a
computer on the same network as the printer. PenguinSlicer sends it each sliced plate, and
it passes the plate to the printer and reports back what the printer is doing. While it is
not running, PenguinSlicer cannot see the printer or send anything to it.

PenguinSlicer sends you to this page when it asks you to check that the printer connector is
running, to start it or to restart it. Everything on this page is done at the computer
running the printer connector. You do not need to be the person who set it up. The printer
connector's screen in PenguinSlicer's Printers section says which kind of computer it runs
on (Windows, macOS or Linux) when PenguinSlicer knows.

If the printer connector has never been paired, this is the wrong page. Follow
[How to pair a printer](https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md)
instead.

## After the update: getting your printer back

PenguinSlicer's update for several printers changes how the printer connector and
PenguinSlicer talk to each other. A printer connector that was running before the update
keeps its pairing and its printer, but it cannot send prints or report the printer's state
until it restarts and fetches the new code. Until then, PenguinSlicer shows the printer as
Not connected and cannot send to it, show its state or stop a print from the page; the
printer details and the Send step say that the printer connector needs a restart to take
PenguinSlicer's update. Whoever can use the computer running the printer connector restarts
it there; nobody needs to pair it again.

A print that was going at the printer when PenguinSlicer was updated goes on printing. The
printer connector sends the printer nothing while it waits for the restart.

1. At the computer running the printer connector, restart it as described in
   [Restart it](#restart-it). When it worked, its window shows the line that says the printer
   connector is running.
2. On PenguinSlicer's page, look at the printer-status icon at the top. Within 1 minute it
   shows the printer's state again, such as Free, in place of Not connected.

When it worked, the printer is back as it was: you can send to it, and a print that was going
during the update shows how it ended.

If the printer is not listed after the restart, add it again as the Printers section adds
any printer: open the configuration with the gear at the top of the page and choose Printers;
if the printer connector itself is not listed, choose Add a printer connector and type the
pairing code its window shows; then choose Add a printer and type the printer's serial
number, IP address and access code, which
[Getting a Bambu Lab printer ready for PenguinSlicer](https://penguinslicer.popcornpenguins.com/guides/bambu-lab-printer-ready)
says where to find on the printer's screen for each model. When it worked, the Printers
section lists the printer under its printer connector.

## Before you start: where the printer connector is

**It is one file, `connector.py`, in a folder of its own.** Whoever paired the printer chose
that folder. Beside the file is a folder named `printer-connector`, which holds the printer
connector's settings and its log. You will not need to open that folder, but it is how you
know you have found the right place. If you do not know where the file is, search the
computer for `connector.py`: in File Explorer on Windows, in Finder on macOS.

The settings in the `printer-connector` folder hold the pairing and the printer's access
code. Leave the folder where it is and do not delete it. Without it, the printer would have
to be paired again.

**It runs in a terminal window.** That is PowerShell on Windows, Terminal on macOS and a
terminal on Linux. The printer connector has no icon and no window of its own: it is the
text in that terminal window. Closing the window stops it.

**You control it with three commands, typed in that folder.** This page uses two of them:
`status` checks it, and `run` starts it. (The third, `pair`, is for pairing.) How you type
them depends on the computer:

| Computer | Check | Start |
|---|---|---|
| Windows | `uv run connector.py status` | `uv run connector.py run` |
| macOS or Linux | `./connector.py status` | `./connector.py run` |

On macOS and Linux, the Windows form (`uv run connector.py status`) works too. It is the one
to use if the short form says "permission denied".

**Each command first fetches the printer connector's latest code from PenguinSlicer.** It
says nothing when that works. When it cannot fetch the code, it says so in one line, "Could
not fetch the printer connector's latest code; running the copy on this computer.", and
carries on with the copy it already has. So a printer connector that worked before still
works while PenguinSlicer cannot be reached.

## Check that it is running

Do this first, even when you think the printer connector has stopped. If it is still
running, starting a second one beside it does not help. Two copies would both talk to the
printer and to PenguinSlicer at once, which the printer connector is not built for.

1. On the computer running the printer connector, open a new terminal window. On Windows,
   open PowerShell from the Start menu. On macOS, open Terminal from Applications, then
   Utilities.
2. In that window, go to the folder that holds `connector.py`: type `cd`, a space and the
   folder's path, then press Enter. If the path has a space in it, put it in quotes, for
   example `cd "C:\Users\Alex\Printer Connector"`.
3. Type the check command for this computer from the table above, such as
   `uv run connector.py status`, and press Enter.

The command takes a few seconds. It takes longer when the printer does not answer, because
each test waits several seconds for an answer before it gives up. It does not stop or change
a printer connector that is running. For each printer the printer connector serves, it shows
the printer's IP address and serial number, then six steps that test whether this computer
can connect to that printer. Then it asks PenguinSlicer what it sees.

The last line begins with `PenguinSlicer:` and answers the question:

- `PenguinSlicer: answering; it hears the printer connector and shows the printer as online`
  means the printer connector is running and PenguinSlicer hears it. You do not need to
  start it.
- `PenguinSlicer: answering; it hears the printer connector and shows the printer as offline`,
  or a line that says PenguinSlicer `has not yet heard the printer connector run`, means it
  is not running, or has not reached PenguinSlicer for the last 2 minutes. Start it as
  described in [Start it](#start-it).
- `PenguinSlicer: not reachable` means this computer cannot get to PenguinSlicer at all.
  Check that the computer is connected to the internet, then run the check again.
- A line that says PenguinSlicer `no longer accepts the printer connector's pairing`, that
  `someone removed this printer connector there`, or that the printer connector is
  `not paired`, means the printer connector needs to be paired again. Start it as described
  in [Start it](#start-it): its window then shows a pairing code. In PenguinSlicer, open the
  configuration with the gear at the top of the page, choose Printers, then Add a printer
  connector, and type that code. When it worked, the Printers section lists the printer
  connector; add any printer it no longer lists with Add a printer.
- A line that says PenguinSlicer `did not recognise this printer connector's pairing` means
  the same, but the printer connector cannot show a code by itself: run the pair command,
  `uv run connector.py pair` on Windows or `./connector.py pair` on macOS and Linux, then
  start it and type the code as above.
- A line that says it is `waiting for the pairing code` means the code it shows has not been
  typed into PenguinSlicer yet. Type it under Add a printer connector, as above.

For each printer, the line that begins with `printer:` after the six steps says whether this
computer can connect to that printer. It reads
`printer: answering; all six steps of the connection check passed` when it can. When it
cannot, it says what is in the way in one sentence, and what to do. That is about the
printer, not about whether the printer connector is running: the printer details in
PenguinSlicer say the same and give the steps.

## Start it

Start the printer connector only after the check above said it is not running.

1. Check that the computer is on, awake and connected to the internet.
2. Open a new terminal window and go to the folder that holds `connector.py`, as in steps 1
   and 2 of [Check that it is running](#check-that-it-is-running).
3. Type the start command for this computer, `uv run connector.py run` on Windows or
   `./connector.py run` on macOS and Linux, and press Enter.
4. Leave the window open. You can make it small, but do not close it: closing it stops the
   printer connector.

The window shows one line when it starts, beginning with the date and the time, such as
`2026-12-08 14:20:05 The printer connector (code …) is running for PenguinSlicer at …, for
Shop H2S.`, naming its printer, or how many printers it serves. After that it shows a line only when something a person needs to know
happens: the printer or PenguinSlicer stops answering or comes back, or a print arrives,
starts or ends. A quiet window is normal.

In PenguinSlicer, within 1 minute, the printer details stop saying that the printer
connector is offline and show the printer's status.

## Restart it

PenguinSlicer asks you to restart the printer connector when the printer connector needs to
start afresh: after you change a setting on the computer, such as macOS's Local Network
permission, or when this copy is too old for something PenguinSlicer asks of it. A restart
fetches the latest code, as every start does. It keeps the pairing, so you do not need a new
pairing code.

1. On the computer running the printer connector, find the terminal window where it is
   running. Its lines begin with the date and the time.
2. Click in that window and press Ctrl-C (the Control key and C together). The window shows
   `The printer connector is stopping.` and then waits for a new command.
3. In the same window, type the start command again, `uv run connector.py run` on Windows or
   `./connector.py run` on macOS and Linux, and press Enter. On many computers the Up arrow
   key brings back the last command.

The window shows the line that says the printer connector is running, and within 1 minute
PenguinSlicer shows the printer's status again.

If you cannot find the window, run the check in
[Check that it is running](#check-that-it-is-running). If it says the printer connector is
not running, start it as in [Start it](#start-it): that is the restart. If it says it is
running and there is no window anywhere, the computer starts the printer connector by
itself; see [A computer that starts it by itself](#a-computer-that-starts-it-by-itself).

**On a Mac, after you turn on the Local Network permission.** macOS gives that permission to
the terminal app. To be sure the printer connector gets it, quit Terminal (Terminal menu,
then Quit Terminal), open it again, and start the printer connector in the new window.
Also start it in a plain Terminal window, not inside a session of `tmux` or `screen` that
was started before. macOS has been seen to refuse the local network to a program in such a
session even with the permission on.

## After the computer restarts

Nothing starts the printer connector by itself after the computer restarts, or after the
person who started it signs out, unless someone set the computer up to do it. Until someone
starts it again, PenguinSlicer says the printer connector is offline. Start it as in
[Start it](#start-it).

Sleep has the same effect while it lasts. A computer that sleeps stops the printer connector
from working, and it carries on when the computer wakes. If PenguinSlicer often says the
printer connector is offline, set the computer not to sleep while it is plugged in.

## A computer that starts it by itself

Some computers are set up to run the start command when a person signs in, so that nobody
has to remember. On Windows that is usually a task in Task Scheduler or a shortcut in the
Startup folder. On macOS it is usually a login item. This page does not give the steps for
each, because they differ from one computer to the next.

On such a computer there may be no terminal window to see, and that is fine. The check in
[Check that it is running](#check-that-it-is-running) works the same way.

To restart the printer connector on such a computer, sign out of the computer and sign in
again, or restart the computer. Then run the check to see that it is running. Do not start a
second one in a terminal window beside it.

## Moving the printer connector to another computer

The printer connector can move to another computer on the same network as its printers
without adding any printer again. Its settings, in the `printer-connector` folder, hold its
own identity and each printer's serial number, IP address and access code. You copy that
folder to the new computer and pair the printer connector there again, and PenguinSlicer
keeps every printer it served.

At the old computer:

1. Stop the printer connector: click in its terminal window and press Ctrl-C (the Control
   key and C together). The window shows `The printer connector is stopping.`
2. Copy `connector.py` and the `printer-connector` folder beside it to a USB stick, or to a
   shared folder the new computer can open. Copy both, side by side.

At the new computer:

3. Install uv if it is not there yet, as step 1 of
   [How to pair a printer, at the computer running the printer connector](https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md#at-the-computer-running-the-printer-connector)
   says.
4. Make a folder for the printer connector and copy `connector.py` and the
   `printer-connector` folder into it, side by side, as they were on the old computer.
5. Open a terminal window in that folder, as in steps 1 and 2 of
   [Check that it is running](#check-that-it-is-running).
6. Type `uv run connector.py pair` on Windows, or `./connector.py pair` on macOS and Linux,
   and press Enter. It asks nothing. It shows a pairing code, and keeps the printers.
7. Type the start command, `uv run connector.py run` on Windows or `./connector.py run` on
   macOS and Linux, and press Enter. Leave the window open.
8. In PenguinSlicer, open the configuration with the gear at the top of the page, choose
   Printers, then Add a printer connector, type the pairing code the window shows, and give
   the printer connector the same name it had.

When it worked, the window shows `The printer connector is paired with PenguinSlicer`, and
the Printers section lists the printer connector with all its printers, as before.

Then, at the old computer, delete the copy of `connector.py` and its `printer-connector`
folder. That copy still holds the access codes of the printers. Once the printer connector
is paired again on the new computer, PenguinSlicer no longer accepts the old copy, so it
can do nothing, but the access codes should not stay where nobody uses them.

## If a command does not work

- **The terminal says `uv` is not recognized or not found.** The printer connector runs
  with uv, a free program that runs Python programs. Either it is not installed for the
  person signed in, or the window was opened before it was installed. Open a new terminal
  window and try again. If that does not help, install uv as step 1 of
  [How to pair a printer, at the computer running the printer connector](https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md#at-the-computer-running-the-printer-connector)
  says, open a new window, and try again.
- **The terminal says it cannot find `connector.py`, or there is no such file.** The window
  is in another folder. Go to the folder that holds `connector.py` with `cd`, as in step 2
  of [Check that it is running](#check-that-it-is-running), and try again. If the file was
  saved under another name, such as `connector (1).py`, use that name in quotes:
  `uv run "connector (1).py" status`.
- **The terminal says "permission denied" (macOS and Linux).** Use the other form of the
  command: `uv run connector.py status` or `uv run connector.py run`.
- **It says "Could not fetch the printer connector's code, and there is no copy of it on
  this computer."** This computer has never run the printer connector from this folder, and
  cannot reach PenguinSlicer now. Connect the computer to the internet and try again. If
  this is not the folder you expected, look for the right one.
- **It says the printer connector is not paired, or that there is no config file.** Either
  this is the wrong folder, or the printer connector must be paired again. Look for another
  `connector.py` first. If there is none, follow
  [How to pair a printer](https://github.com/6238/PenguinSlicer/blob/main/docs/guides/how-to-pair-a-printer.md).
- **`pair` says the printer connector is running in another window.** Stop it in that window
  first, as in step 2 of [Restart it](#restart-it), then run `pair` again. Only one copy runs
  in a folder at a time.
- **The printer connector is running, but after 2 minutes PenguinSlicer still says it is
  offline.** Check that the computer is connected to the internet. Then run the check and
  read the line that begins with `PenguinSlicer:`.
- **The printer connector is running, and PenguinSlicer says it cannot connect to the
  printer.** The printer connector is doing its job. Follow the steps PenguinSlicer shows in
  the printer details: they are about the printer and the network.

## Where its log is

The printer connector writes what it does to the file `connector.log`, in the folder
`logs` inside the `printer-connector` folder beside `connector.py`. The window shows only
what a person needs. The log has every try and every step. You do not usually need it:
the printer connector also sends what it reports to PenguinSlicer, so whoever looks after
PenguinSlicer can usually see what went wrong without asking you for the file.
