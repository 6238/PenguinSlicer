# When something goes wrong

This page explains how PenguinSlicer tells you about a problem, what it does about it by itself,
and what is left for you to do. Then it gives a path to follow, check by check, when the printer
cannot be reached. It builds on everything before it, page 5 most of all.

## How PenguinSlicer handles problems

Two ideas run through every message. First, the part of PenguinSlicer that met the problem
writes the message, so it can be specific: which part, which printer, what about it. Second,
PenguinSlicer tries again by itself wherever trying again can help, and tells you only when you
need to act or to know.

### Message colours

A message is a box on the step, with one sentence of what happened, one of what to do, and its
buttons. Its colour says what kind it is:

- Red holds you on the step until it is fixed: too many instances, two parts too close, a slice
  that failed.
- Amber is a caution. It does not hold you: a part with holes in its surface, a spool of another
  material, the printer's own message on its screen.
- Grey informs, such as a [sliced file](glossary.md#sliced-file) that expired.
- Green says something was done, such as a save.

Some messages fold more under **Details**, for whoever wants to dig: a failed slice can show
Orca Slicer's own words there, after Orca Slicer:, and a failed print the stages the printer was
seen in and its fault's code.

### Notifications

A notification is a card at the top of a step, closed with ×. It tells you of something that
happened and has no row of its own, such as a part that was not added, sending that was
cancelled, or work taken up again after you came back. It belongs to its step and goes when you
leave the step.

### The line under the step tabs

PenguinSlicer is updated many times a day, and its server restarts each time, while people are
working. A request that falls in that gap fails, and is simply sent again. So the panel tries
every request again by itself, waiting a little longer each time, and says nothing at first:

- For the first 20 seconds, nothing is said, except on the thing that waits. A part being added
  says "Taking longer than usual; still trying…" after 4 seconds.
- From 20 seconds, a line under the step tabs says so in amber, counting down to the next try:
  "The server is being slow. Your browser is retrying in 28 s." When the wait is longer than 15
  seconds, it offers **Try now**, to try at once, and **Stop**, to stop waiting.
- After 5 minutes, or after Stop, the line turns red: "The server could not be reached." with
  **Try again**.

![The line under the step tabs while a request is tried again](picture:panel-line-retrying)

The reason for the quiet first 20 seconds is that almost every pause is over by then, and a
message for each would teach people to ignore messages. Nothing of your work is lost while the
line shows: your parts, layout and settings are in the browser, and everything that needs no
server, such as laying out parts, goes on working. If the line stays red, check your own network
first, then press Try again.

A slice or a print you are following carries on while the line shows. Its card greys its figures
or says there is no news, and catches up when the server answers again.

### Two kinds of failure

Every failure is one of two kinds.

- Something you can act on. The message says what is wrong in its own words and what to
  change: a part too large, a printer that rejected the
  [access code](glossary.md#access-code), a slice with a gap under a
  part. These are the failures this page and [Errors and warnings](errors.md) are about.
- A fault inside PenguinSlicer, which nothing you change can mend. It always reads the same:
  "Something went wrong inside PenguinSlicer." and "Tell PenguinSlicer developers what you were
  doing when it happened." Where the same request may work a second time, a button offers it.

For the second kind, tell PenguinSlicer developers what you were doing and roughly when. There is
no code to copy and nothing more to collect: PenguinSlicer's own log keeps the details, and the
time finds them.

### Slice failures

When a slice fails, a red message takes the place of the slicing card on the Preview step. It
says what went wrong with your parts, and its button usually takes you where the fix is.

![A slice that failed, with the button that fixes it](picture:preview-failure)

- A part with a gap that has nothing under it, with supports off, offers
  **Turn on Supports and slice again**. If supports were already on, the part itself needs
  repairing in CAD, and the message offers **Back to Parts**.
- Instances whose paths would meet, or an instance resting on an edge, offer **Back to Layout**.
- A layout too large to slice in time, or a sliced file over its size limit, offers
  **Back to Parts**, to remove some instances and print the rest later.
- When the same parts may well slice a second time, the message offers **Slice again**.

Turn on Supports and slice again checks the layout first, since supports need 12 mm between
instances. If they are closer than that, PenguinSlicer takes you to the Layout step to make room
rather than move your parts behind your back. [A slice that fails](errors.md#a-slice-that-fails)
lists every slice failure.

## Troubleshooting the printer connector

When PenguinSlicer cannot reach the printer, the cause is somewhere between the
[printer connector](glossary.md#printer-connector) and the printer: the computer, its network,
the printer, or a setting on the printer. PenguinSlicer cannot see into that network, but the
printer connector can, and it reports what it found. Work through these checks in order. Each
ends with what you see when it worked.

These texts are built from what the printer connector is designed to find. Most of the cases
below have so far been tried only against a simulated printer, so if what you see does not fit,
follow the steps the [printer details](glossary.md#printer-details) give, which name your own
printer.

1. Read the word on the [printer-status icon](glossary.md#printer-status-icon). Not
   connected means PenguinSlicer cannot reach the printer, which the rest of this list is about.
   A question mark means the printer reports a state PenguinSlicer does not recognise: look at
   the printer's screen. Three dots mean PenguinSlicer has not heard from the printer yet, which
   lasts a few seconds after a restart of PenguinSlicer. When the printer is reachable again, the
   icon shows a word such as Free.

2. Open the printer details by clicking the icon, and choose
   the printer if there are several. They say what PenguinSlicer saw, when the printer was last
   connected, and under What to do, numbered steps for this case, each saying where to do it.
   Follow those steps first. Their last line says how you will know it worked, such as "When it
   works, the printer's status appears here within 1 minute."

   ![The printer details: Not connected, the access code rejected](picture:printer-not-connected)

3. If the printer connector is offline, PenguinSlicer has not heard from it for two minutes,
   and cannot tell whether the printer is even on. On the computer running the printer
   connector, check that the computer is on, awake and connected to the internet. Then
   [check that it is running](run-the-printer-connector.md#check-that-it-is-running), and
   [start it](run-the-printer-connector.md#start-it) if it is not. When it worked, the printer's
   state appears in the printer details within a minute.

4. If the printer does not answer, the details say PenguinSlicer cannot connect to the
   printer and that nothing responds at its IP address. Check that the printer is on: its screen
   lights up when touched. On the printer's screen, open Settings, then WLAN, and check that the
   printer is on the same network as the computer running the printer connector. A printer's IP
   address can change when it restarts. The printer connector looks for the printer on its own
   network by its [serial number](glossary.md#serial-number), a few minutes after losing it and
   then every half hour, and reconnects by itself when it finds it. If it cannot, read the IP
   address on the printer's screen, under Settings, then LAN Only, and enter it yourself:

   1. In PenguinSlicer, open the [configuration area](glossary.md#configuration-area) with the
      gear and choose **Printers**.
   2. Choose the printer.
   3. Press **Change** beside the IP address, type the new one, and press **Save**.

   When it worked, a line under the field says the printer is connected at the new address, such
   as "Shop H2S is connected at 192.0.2.41."

5. If the printer rejected the access code, someone changed it on
   the printer's screen. Read it there, under Settings, then LAN Only. Then, in the **Printers**
   section, choose the printer, press **Change** beside the access code, type it, and press
   **Save**. When it worked, a line under the field says "Shop H2S accepted the new access code."
   The printer connector must be running to take the change; if it is offline, PenguinSlicer
   keeps trying to hand the change over for 10 minutes.

6. If the printer connector needs a restart to take PenguinSlicer's update, it was started
   before an update it needs. Restart it as in
   [After the update: getting your printer back](run-the-printer-connector.md#after-the-update-getting-your-printer-back).
   It keeps its pairing and its printers. When it worked, the icon shows the printer's state
   again.

7. If a print does not start, or the Send step warns in amber that the printer may not take
   commands from PenguinSlicer, check the two modes. On the printer's screen, check that
   [LAN Only Mode](glossary.md#lan-only-mode) and [Developer Mode](glossary.md#developer-mode)
   are both on, then send again. A firmware update can turn Developer Mode off. If both are on
   and the print still does not start, the printer may take only commands signed by Bambu Lab,
   which PenguinSlicer cannot send: download the file and print it another way.
   [If a print does not start](printer-models.md#if-a-print-does-not-start) has each family's
   menus.

8. If none of this explains it, ask the printer connector. On its computer, run the check in
   [Check that it is running](run-the-printer-connector.md#check-that-it-is-running). For each
   printer, it runs six steps of a connection check and ends with a line that begins with
   `printer:`, saying in one sentence what is in the way and what to do, or that all six steps
   passed. On a Mac, one answer is that macOS is blocking the printer connector from the local
   network: turn on the Local Network switch for the terminal app in System Settings, then
   restart the printer connector. When it worked, the line reads
   `printer: answering; all six steps of the connection check passed`.

Not connected has nine cases in all, from a computer that changed networks to a different device
at the printer's address. [Not connected](errors.md#not-connected) gives each one, with what it
means and what to do.

## A print that fails at the printer

If a print fails, the printer-status icon goes back to Free with a red badge, and for the person
who sent it, the Send step shows the card of the last print first: Print failed, when, the layer
reached, and in amber the printer's own sentence for its fault, after The printer says:, with its
code. Under Details are the stages the printer was seen in.

Look at the printer before anything else: the printer's screen and the plate tell you more than
any message. Clear the plate and fix what the printer reported. The same sliced file stays
offered for two hours after the print ended, under **Send**, so you can print it again without
slicing. If the printer gave a code with no sentence, the card says it gives no description of
it. That happens most on the X1, P1 and A1 families, for which PenguinSlicer does not yet hold
Bambu Lab's sentences.

A print that fails by itself has not yet been seen on a real printer, so the first such card
anyone meets is worth a second look at the printer.

## Another user changed the configuration

The configuration is shared, so someone else may change it while you work. PenguinSlicer never
changes your print behind your back:

- If you have already sliced, the result keeps the file you sliced and adds a line with
  **Slice again**: "The configuration changed after these parts were sliced." Press it when you
  want the new settings.
- If the filament or profile you chose was removed, a notification says so and names what your
  parts use now.
- If you were editing the same screen of the configuration area, your save is refused and an
  amber message says who saved first and when, with **Save again** and **Revert**.

![The line that the configuration changed, with Slice again](picture:configuration-changed)

If the change itself was a mistake, anyone can put back an earlier save from the History, as
[Put back an earlier save](filaments-and-profiles.md#put-back-an-earlier-save) on page 6 shows.

## Work kept across a reload

Your parts, layout and settings live in the browser, so a reload, a closed tab or a laptop
opened after lunch loses nothing. PenguinSlicer reloads itself when a new version is out, but
only between steps or after you have left the page alone for two minutes, and never while you
have something not yet saved. It says nothing when it does, because it happens several times a
day and you lose nothing.

Two exceptions are worth knowing. A part the browser refused to store says so in amber on its
row: "This part could not be saved in this browser, so a refresh will lose it." And if the panel
ever stops something it kept repeating, it says "PenguinSlicer stopped something that was
repeating." with "Reload the page to go on. Your plate is kept." Reloading is then safe.

A slice and a print do not live in the browser at all: they carry on whatever happens to the tab.

## Where to look next

These seven pages are the whole story. For a message you have met, look it up in
[Errors and warnings](errors.md), which is organised by where you see it. For every figure, such
as how many instances can be printed together, see [Limits and figures](limits.md).
