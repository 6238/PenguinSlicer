# Keep the printer connector running

The [printer connector](glossary.md#printer-connector) is the program, set up on page 2, that
links PenguinSlicer to the printer. It runs on a computer on the same network as the printer.
PenguinSlicer hands it each print, and it passes the print to the printer and reports back what
the printer is doing. While it is not running, PenguinSlicer cannot see the printer or send
anything to it: the [printer-status icon](glossary.md#printer-status-icon) reads Not connected,
and the [printer details](glossary.md#printer-details) say the printer connector is offline.

The sections below each cover one task: checking that it runs, starting and restarting it,
keeping it up to date, and moving it. PenguinSlicer's messages link to them when they ask you to
do one of these things. You do every task on the computer running the printer connector, and you
do not need to be the person who set it up.

If the printer connector has never been set up, follow [Set up a printer](set-up-a-printer.md)
instead.

## Before you start: where the printer connector is

It is one program, `penguinslicer-connector`, in the home folder of the person who set it up: the
folder with their name, which also holds Documents and Downloads. Windows may show its name as
`penguinslicer-connector.exe`. To open that folder on Windows, press the Windows key and R
together, type `%USERPROFILE%` and press Enter. On a Mac, click the desktop, choose Go at the top
of the screen, then Home. If the program is not there, search the computer for
`penguinslicer-connector`. In PenguinSlicer, the printer connector's screen in the
[configuration area](glossary.md#configuration-area), under **Printers**, says which kind of
computer it runs on, when PenguinSlicer knows.

Beside the program is a folder named `printer-connector`, which holds its settings and its log.
The settings hold the pairing, the [access codes](glossary.md#access-code) of Bambu Lab printers and
the passwords of Prusa printers. Leave
the folder where it is and do not delete it. Without it, the printer connector would have to be
paired again and every printer added again.

The printer connector runs in a window that shows text: PowerShell or a window of its own on
Windows, Terminal on a Mac. It has no icon. Closing that window stops it.

You control it by pasting a line into such a window. On Windows, press the Windows key, type
`PowerShell` and press Enter to open one. On a Mac, press Command and the space bar together, type
`Terminal` and press Return. Then copy the line, paste it and press Enter:

| What you want | On Windows | On a Mac or Linux |
|---|---|---|
| Start it | `.\penguinslicer-connector.exe` | `./penguinslicer-connector` |
| Check it | `.\penguinslicer-connector.exe status` | `./penguinslicer-connector status` |
| Pair it again | `.\penguinslicer-connector.exe pair` | `./penguinslicer-connector pair` |

A new window starts in your home folder, where the program is. If the program is in another folder
on your computer, go there first: type `cd` and a space, drag that folder from File Explorer or
Finder into the window, and press Enter.

## Check that it is running

Do this first, even when you think the printer connector has stopped. If it is still running,
starting a second copy does not help: two copies would both talk to the printer and to
PenguinSlicer at once, which the printer connector is not built for. The check does not stop or
change a printer connector that is running.

1. If the printer connector's window was closed, or the computer restarted, less than two minutes
   ago, wait until two minutes have passed. Until then PenguinSlicer may still call it online.
2. On the computer running the printer connector, open a new window: PowerShell on Windows,
   Terminal on a Mac.
3. Paste the line for your computer and press Enter. On Windows:

   ```
   .\penguinslicer-connector.exe status
   ```

   On a Mac or Linux:

   ```
   ./penguinslicer-connector status
   ```

The check takes a few seconds, longer when a printer does not answer, because each test waits
several seconds before it gives up. For each printer the printer connector serves, it shows the
printer's IP address and [serial number](glossary.md#serial-number), then six steps that test
whether this computer can connect to that printer. Then it asks PenguinSlicer what it sees.

The last line begins with `PenguinSlicer:` and answers the question:

- `PenguinSlicer: answering; it hears the printer connector and shows the printer as online`
  means it is running and PenguinSlicer hears it. You do not need to start it.
- A line that ends `shows the printer as offline`, or that says PenguinSlicer
  `has not yet heard the printer connector run since it started`, means it is not running, or has
  not reached PenguinSlicer for the last two minutes.
  [Start it](run-the-printer-connector.md#start-it).
- `PenguinSlicer: not reachable` means this computer cannot get to PenguinSlicer at all. Check
  that the computer is connected to the internet, then run the check again.
- A line that says PenguinSlicer `no longer accepts the printer connector's pairing`, that
  `someone removed this printer connector there`, or that the printer connector is `not paired`,
  means it must be paired again. If the printer connector is running, look at its window first:
  it already shows a new pairing code. If it is not running,
  [start it](run-the-printer-connector.md#start-it), and its window then shows one. In
  PenguinSlicer, open the configuration area with the gear, choose in its bar the
  [configuration](glossary.md#configuration) the printer connector was in, choose **Printers**, then
  **Add a printer connector**, and type that pairing code. Then add any printer that is no longer
  listed, as [Add the printer](set-up-a-printer.md#add-the-printer) on page 2 says.
- A line that says PenguinSlicer `did not recognise this printer connector's pairing` means the
  same, but the printer connector does not show a new pairing code by itself. If it is running,
  stop it first: press Ctrl-C in its window. Then paste the line for pairing it again, from
  [the table](run-the-printer-connector.md#before-you-start-where-the-printer-connector-is) at the
  top of this page, and press Enter. Then start it, and type the pairing code its window shows as
  above.
- A line that says it is `waiting for the pairing code` means the pairing code it shows has not
  been typed into PenguinSlicer yet. Type it under **Add a printer connector**, as above.

For each Bambu Lab printer, the line that begins with `printer:` after the six steps says whether this
computer can connect to that printer. It reads
`printer: answering; all six steps of the connection check passed` when it can. When it cannot,
it says what is in the way in one sentence, and what to do. That is about the printer and the
network, not about whether the printer connector runs. The printer details in PenguinSlicer say
the same and give the steps. [The connection check](printer-connector.md#the-connection-check)
explains each step.

When the printer refused the access code, the line says "The printer refused the access code.
Read the access code on the printer's touchscreen. Then, in PenguinSlicer, open the printer's
screen in the configuration area, press Change beside Access code and type it there." On an H2S
the access code is under Settings, then LAN Only. Press **Save** once it is typed.

A Prusa has no six steps, only its `printer:` line. When all is well it reads
`printer: answering; PrusaLink took the username and password`. When it says
`PrusaLink did not accept the username and password`, change them in PenguinSlicer:
[Changing a Prusa's IP address, username or password](printers-section.md#changing-a-prusas-ip-address-username-or-password)
has the steps.

## Start it

Start the printer connector only after [the check](run-the-printer-connector.md#check-that-it-is-running)
said it is not running.

1. Check that the computer is on, awake and connected to the internet.
2. Open a new window: PowerShell on Windows, Terminal on a Mac.
3. Paste the line for your computer and press Enter. On Windows:

   ```
   .\penguinslicer-connector.exe
   ```

   On a Mac or Linux:

   ```
   ./penguinslicer-connector
   ```

4. Leave the window open. You can make it small, but closing it stops the printer connector.

If you would rather not paste a line, open your home folder, as
[Before you start](run-the-printer-connector.md#before-you-start-where-the-printer-connector-is)
says, and double-click `penguinslicer-connector`. A window opens and the printer connector starts in it.

The window shows one line when it starts, beginning with the date and the time and naming its
printer, or how many printers it serves:

```
2026-12-15 08:02:11 The printer connector (code 3f9a1c27b0d4, built Mon 2026-12-14 09:20 PST) is running for PenguinSlicer at https://penguinslicer.popcornpenguins.com, for Shop H2S.
```

The code and build time in brackets identify which version of the printer connector's program is
running, which helps PenguinSlicer developers if something goes wrong. After that first line the
window shows a line only when something a person needs to know happens: the printer or
PenguinSlicer stops answering or comes back, or a print arrives, starts or ends. A quiet window is
normal. Everything else goes to its log, described at the end of this page.

Within a minute, the printer details in PenguinSlicer stop saying the printer connector is
offline and show the printer's state, and the printer-status icon shows a word such as Free.

## Restart it

PenguinSlicer asks you to restart the printer connector when it needs to start afresh: after you
change a setting on the computer, such as the Mac's Local Network permission that page 2
describes, or when this copy is too old for something PenguinSlicer asks of it. A restart
fetches the latest version of the program for that computer, as every start does, and keeps the
pairing, so you do not need a new pairing code.

A new version does not always come out for Windows, Mac and Linux at the same time. While yours is
not out, a restart brings nothing new and does no harm: the printer connector goes on as before.
Where PenguinSlicer knows this, its message says that a restart does not help, and you wait.

1. On the computer running the printer connector, find the window where it runs. Its lines begin
   with the date and the time.
2. Click the bar at the top of that window, then press Ctrl-C (the Control key and C together, on
   a Mac too). The window shows `The printer connector is stopping.` If it does not, press Ctrl-C
   once more.
3. Close the window, if it is still open.
4. Start the printer connector again, as [Start it](run-the-printer-connector.md#start-it) says.
   You do not need to run the check first.

The window shows the line that says the printer connector is running, and within a minute
PenguinSlicer shows the printer's state again.

If you cannot find the window,
[check that it is running](run-the-printer-connector.md#check-that-it-is-running). If the check
says it is not, [start it](run-the-printer-connector.md#start-it): that is the restart. If the
check says it is running and no window is open, the computer starts the printer connector by
itself: see
[A computer that starts it by itself](run-the-printer-connector.md#a-computer-that-starts-it-by-itself).

On a Mac, after you turn on the Local Network permission: macOS gives that permission to the
terminal app. To be sure the printer connector gets it, quit Terminal (the Terminal menu, then
Quit Terminal), open it again, and start the printer connector in the new window. Start it in a
plain Terminal window, not inside a `tmux` or `screen` session started earlier: macOS has been
seen to refuse the local network to a program in such a session even with the permission on.

## After the update: getting your printer back

Now and then an update of PenguinSlicer changes how it and the printer connector talk to each
other. A printer connector that was already running keeps its pairing and its printers, but it
cannot send prints or report the printer's state until it restarts and fetches the new version.
Until then, PenguinSlicer shows the printer as Not connected, and the printer details and the
Send step say that the printer connector needs a restart to take PenguinSlicer's update. Whoever
can use the computer running the printer connector restarts it there. Nobody needs to pair it
again.

A print that was going on the printer during the update goes on printing. The printer connector
sends the printer nothing while it waits for the restart.

1. On the computer running the printer connector, restart it as
   [Restart it](run-the-printer-connector.md#restart-it) says. Its window then shows the line
   that says the printer connector is running.
2. In PenguinSlicer, look at the printer-status icon at the top of the panel. Within a minute it
   shows the printer's state again, such as Free, in place of Not connected.

The printer is then back as it was: you can send to it, and a print that was going during the
update shows how it ended.

If the printer is not listed after the restart, add it again: open the configuration area with
the gear, choose the same configuration in its bar, and choose **Printers**. If the printer connector itself is not listed, choose
**Add a printer connector** and type the pairing code its window shows. Then add the printer, as
[Add the printer](set-up-a-printer.md#add-the-printer) on page 2 says. The **Printers** section
then lists the printer under its printer connector.

## Bringing the printer connector up to date

There is nothing to install: the printer connector brings itself up to date each time it starts,
and while it runs.
It asks PenguinSlicer whether there is a newer version, and if there is, it downloads it, takes it
into use and carries on. So when PenguinSlicer says the printer connector is out of date, or that
it needs a restart to take PenguinSlicer's update,
[restart it](run-the-printer-connector.md#restart-it). It keeps its pairing and its printers.

Three things need a printer connector started since they came to PenguinSlicer: a picture from
[the printer's camera](printer-status.md#the-camera),
[answering a printer's warning](watch-a-print.md#answer-a-warning) from the print card, and
[a Prusa](set-up-a-printer.md#if-the-printer-connector-cannot-add-a-prusa-yet). One restart gives
you all of them that are out for that computer. Until then, an older printer connector sends prints to
Bambu Lab printers as before.

When the new version cannot be downloaded, the printer connector says so in one line that begins
`Could not update the printer connector`, and runs the version already on the computer. So a
printer connector that was working keeps working.

A printer connector that keeps running also takes a new version by itself. It waits until it has nothing
to do and none of its printers is printing, then starts again in the same window. An older printer
connector does this only after you have restarted it once.

## After the computer restarts

Nothing starts the printer connector after the computer restarts, or after the person who
started it signs out, unless someone set the computer up to do it. Until someone starts it again,
PenguinSlicer says the printer connector is offline.
[Start it](run-the-printer-connector.md#start-it), or set the computer to start it by itself, as
the next section says.

Sleep has the same effect while it lasts. A computer that sleeps stops the printer connector
from working, and it carries on when the computer wakes. If PenguinSlicer often says the printer
connector is offline, set the computer not to sleep while it is plugged in:

- On Windows, open Settings, then System, then Power (on a laptop, Power & battery). Under the
  sleep settings, choose Never for when it is plugged in.
- On a Mac, open System Settings, then Energy (on a laptop, Battery, then Options). Turn on the
  switch that prevents automatic sleeping.

A laptop usually sleeps when its lid is closed, whatever these settings say.

## A computer that starts it by itself

You can set the computer to start the printer connector each time you sign in, so that nobody has
to remember. It starts when you sign in, not when the computer is switched on: after a restart,
someone still has to sign in as you.

On Windows:

1. Press the Windows key and R together. A small window named Run opens.
2. Type `shell:startup` and press Enter. A folder named Startup opens. Leave it open.
3. Press the Windows key and R again, type `%USERPROFILE%` and press Enter. Your home folder
   opens.
4. With the right mouse button, drag `penguinslicer-connector` from that folder into the Startup
   folder. In the menu that appears, choose Create shortcuts here. Do not move or copy the
   program itself: its settings must stay beside it.

On a Mac:

1. Open System Settings, then General, then Login Items & Extensions. On an older macOS it is
   called Login Items.
2. Under Open at Login, press the plus button.
3. Press Command, Shift and H together to go to your home folder.
4. Choose `penguinslicer-connector` and press Open.

To see that it works, stop the printer connector, sign out of the computer and sign in again. A
window opens and says that the printer connector is running. Leave that window open.

Someone may have set up your computer in another way, such as a task in Task Scheduler. There may
then be no window to see, and that is fine:
[the check](run-the-printer-connector.md#check-that-it-is-running) works the same way. To restart
the printer connector on such a computer, restart the computer, then run the check. Do not start a
second copy in a window.

## Moving the printer connector to another computer

The printer connector can move to another computer on the same network as its printers without
adding any printer again. Its settings, in the `printer-connector` folder, hold its own identity
and each printer's serial number, IP address and access code. You copy that folder to the new
computer and pair the printer connector there again, and PenguinSlicer keeps every printer it
served.

On the old computer:

1. Stop the printer connector, as steps 1 to 3 of
   [Restart it](run-the-printer-connector.md#restart-it) say. If the computer starts it by itself,
   also delete the shortcut from the Startup folder on Windows, or the entry under Open at Login on
   a Mac.
2. Open the home folder. Copy the folder `printer-connector` that is
   in it to a USB stick, or to a shared folder the new computer can open. You do not need to copy
   the program.

On the new computer:

3. Run the printer connector, as in
   [Run the printer connector the first time](set-up-a-printer.md#run-the-printer-connector-the-first-time)
   on page 2. When its window shows a pairing code, do not use that one: press Ctrl-C to stop it.
4. Open the home folder. Delete the folder `printer-connector` there,
   which is new and holds nothing yet, and put the one you copied in its place.
5. In the PowerShell or Terminal window, paste the line for your computer and press Enter. It
   gives the printer connector a new pairing code and keeps the printers. On Windows:

   ```
   .\penguinslicer-connector.exe pair
   ```

   On a Mac or Linux:

   ```
   ./penguinslicer-connector pair
   ```

6. [Start it](run-the-printer-connector.md#start-it), and leave the window open.
7. In PenguinSlicer, open the configuration area with the gear, choose the same configuration in
   its bar, choose **Printers**, then
   **Add a printer connector**. Type the pairing code the window shows, give the printer
   connector the same name it had, and press **Pair**.

The window then shows that the printer connector is paired with PenguinSlicer, and the
**Printers** section lists it with all its printers, as before.

If the new computer is to start it by itself, set that up there, as
[A computer that starts it by itself](run-the-printer-connector.md#a-computer-that-starts-it-by-itself)
says.

Then, on the old computer, delete `penguinslicer-connector` and the folder `printer-connector`.
Delete the copy of that folder on the USB stick or in the shared folder too. These folders still hold the printers' access codes. Once the printer connector is paired again on
the new computer, PenguinSlicer no longer accepts the old copy, so it can do nothing, but the
access codes should not stay where nobody uses them.

## If a command does not work

- The window says it cannot find the path, or that `penguinslicer-connector` is not recognized or
  that there is no such file. The program is in another folder, or belongs to another person who
  signs in to this computer. Search the computer for `penguinslicer-connector`. Then, in the
  window, type `cd` and a space, drag the folder that holds it from File Explorer or Finder into the
  window, and press Enter. Now paste the line again.
- The program is gone and only the folder `printer-connector` is left. A virus scanner may have
  removed it. Paste the lines from
  [Run the printer connector the first time](set-up-a-printer.md#run-the-printer-connector-the-first-time)
  again. They download the program into the home folder, where that folder is, and it keeps the
  pairing and the printers.
- The computer warns about the program, or refuses to start it. See
  [What your computer may say](printer-connector.md#what-your-computer-may-say).
- It shows a pairing code although it was paired before. Either this is another folder than the one
  it ran in, or someone removed it in PenguinSlicer. Look for another `penguinslicer-connector`
  on the computer first. If there is none, type the pairing code into PenguinSlicer, as
  [Add the printer connector](set-up-a-printer.md#add-the-printer-connector) says.
- `pair` says the printer connector is running in another window. Stop it in that window first,
  as in step 2 of [Restart it](run-the-printer-connector.md#restart-it), then run `pair` again.
  Only one copy runs in a folder at a time, and a second one says so and ends.
- The printer connector is running, but after two minutes PenguinSlicer still says it is offline.
  Check that the computer is connected to the internet. Then run the check and read the line that
  begins with `PenguinSlicer:`.
- The printer connector is running, and PenguinSlicer says it cannot connect to the printer. The
  printer connector is doing its job. Follow the steps PenguinSlicer shows in the printer
  details: they are about the printer and the network. Page 7 walks through them.

## Where its log is

The printer connector writes what it does to the file `connector.log`, in the folder `logs` inside
the `printer-connector` folder beside the program. The window shows only what a person needs;
the log has every try and every step. You do not usually need it: the printer connector also
sends what it reports to PenguinSlicer, so PenguinSlicer developers can usually see what went
wrong without asking you for the file. [The printer connector](printer-connector.md) describes
every line its window can show.

## What comes next

With the printer connector running, the next page turns to what you print with: how to add a
filament your configuration does not have yet, and how to save
settings that worked as a profile everyone can choose.
