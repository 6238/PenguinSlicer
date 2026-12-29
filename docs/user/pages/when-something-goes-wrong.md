# When something goes wrong

Here is how PenguinSlicer tells you about a problem, what it does about it by itself, and what is
left for you to do. After that comes a path to follow, check by check, when the printer cannot be
reached. It builds on everything before it, page 5 most of all.

## How PenguinSlicer handles problems

Two ideas run through every message. First, the part of PenguinSlicer that met the problem
writes the message, so it can be specific: which part, which printer, what about it. Second,
PenguinSlicer tries again by itself wherever trying again can help, and tells you only when you
need to act or to know.

### Message colours

A message is a white box on the step, with one sentence of what happened, one of what to do, and its
buttons. The colour of the bar down its left side says what kind it is:

- Red says something failed or was refused. A red message in the step itself holds you on the
  step until it is fixed: too many instances, two parts too close, a slice that failed. A red
  notification at the top of the step, such as a part that was not added, only tells you: there
  is nothing left on the step to fix.
- Amber is a caution. It does not hold you: a part with holes in its surface, a spool of another
  material, a message on the printer's touchscreen.
- Blue informs, such as a [sliced file](glossary.md#sliced-file) that expired.
- Green says something was done, such as a save.

Some messages fold more under **Details**, for whoever wants to dig. A failed slice can show Orca
Slicer's own sentence there, and a failed print the stages the printer was seen in and its error
code.

### Notifications

A notification is a message at the top of a step, in the same colours, closed with ×. It tells
you of something that happened and belongs to no part's row or control, such as a part that was
not added, sending that was cancelled, or work taken up again after you came back. It belongs to
its step and goes when you leave the step.

### The line under the step tabs

The line under the step tabs is the one line just under them. Besides saying which step holds you, it
is where PenguinSlicer says that it cannot reach its server.

PenguinSlicer is updated many times a day, and its server restarts each time, while people are
working. A request that falls in that gap fails, and is sent again. So PenguinSlicer tries every
request again by itself, waiting a little longer each time, and says nothing at first:

- For the first 20 seconds, nothing is said, except on the thing that waits. A part being added
  says "Taking longer than usual; still trying…" after 4 seconds.
- From 20 seconds, the line says so in amber, counting down to the next try: "The server is
  being slow. Your browser is retrying in 28 s." When the wait is longer than 15 seconds, it
  offers **Try now**, to try at once, and **Stop**, to stop waiting.
- After 5 minutes, or after **Stop**, the line turns red: "The server could not be reached." with
  **Try again**.

![The line under the step tabs while a request is tried again](picture:panel-line-retrying)

When Onshape asks PenguinSlicer to wait, the line says that from the start, in amber: "Onshape asked
PenguinSlicer to wait. PenguinSlicer asks again in 12 s." For a wait of more than a minute it names
the time in your time zone: "Onshape asked PenguinSlicer to wait. PenguinSlicer asks again by itself
at 3:45 pm." Nothing is needed from you.

The reason for the quiet first 20 seconds is that almost every pause is over by then, and a
message for each would teach people to ignore messages. Your work is safe while the line shows:
your parts, layout and settings are in the browser, and everything that needs no server, such as
laying out parts, goes on working. If the line stays red, check your own network first, then
press **Try again**.

A slice or a print you are following carries on while the line shows. Its card greys its figures
or says there is no news, and catches up when the server answers again.

### Two kinds of failure

Every failure is one of two kinds.

- Something you can act on. The message says what is wrong in its own words and what to
  change: a part too large, a printer that rejected the
  [access code](glossary.md#access-code), a part that hangs in the air with nothing under it.
  These are the failures this page and [Errors and warnings](errors.md) are about.
- A fault inside PenguinSlicer, which nothing you change can mend. It always reads the same:
  "Something went wrong inside PenguinSlicer." and "Tell PenguinSlicer developers what you were
  doing when it happened." Where the same request may work a second time, a button offers it.
  [Reporting a problem](when-something-goes-wrong.md#reporting-a-problem), below, says what to
  send and to whom.

### Slice failures

When a slice fails, a red message takes the place of the slicing card on the Preview step. It
says what went wrong with your parts, and its button usually takes you where the fix is.

![A slice that failed, with the button that fixes it](picture:preview-failure)

- When part of a model hangs in the air with nothing under it at some height, and supports are
  off, the message offers **Turn on Supports and slice again**. If supports were already on, the
  part itself needs repairing in CAD, and the message offers **Back to Parts**.
- Instances whose paths would meet, or an instance resting on an edge, offer **Back to Layout**.
- Parts too large to slice in time, or a sliced file over its size limit, offer
  **Back to Parts**, to remove some instances and print the rest later.
- When the same parts may well slice a second time, the message offers **Slice again**.

**Turn on Supports and slice again** checks the layout first, since supports need 12 mm between
instances. If they are closer than that, PenguinSlicer takes you to the Layout step to make room
rather than move your parts behind your back. [A slice that fails](errors.md#a-slice-that-fails)
lists every slice failure.

## Reporting a problem

When a message asks you to tell PenguinSlicer developers, or something behaves in a way these
pages do not describe, write to penguinslicer@popcornpenguins.com. Put in your message:

- what you were doing, step by step, when it happened;
- the time it happened, as closely as you know it, and your time zone;
- the exact message, copied or photographed;
- the name of your [Onshape group](glossary.md#onshape-group), and the printer's name if a printer was involved.

That is all. There is no error code to copy and no file to attach: PenguinSlicer keeps its own
record of what happened, and the time and the message find it.
[What PenguinSlicer keeps about you](privacy.md) says what is in that record.

## Troubleshooting the printer connector

When PenguinSlicer cannot reach the printer, the cause is somewhere between the
[printer connector](glossary.md#printer-connector) and the printer: the computer, its network,
the printer, or a setting on the printer. PenguinSlicer cannot see into that network, but the
printer connector can, and it reports what it found. Work through these checks in order. Each
ends with what you see once it is fixed.

If what you see does not fit this list, follow the steps the
[printer details](glossary.md#printer-details) give, which name your own printer.

1. Read the word on the [printer-status icon](glossary.md#printer-status-icon). Not
   connected means PenguinSlicer cannot reach the printer, which the rest of this list is about.
   A question mark means the printer reports a state PenguinSlicer does not recognise: look at
   the printer's touchscreen. Three dots mean PenguinSlicer has not heard from the printer yet,
   which lasts a few seconds after PenguinSlicer restarts. Once the printer is reachable again,
   the icon shows a word such as Free.

2. Open the printer details by clicking the icon, and choose the printer if there are several.
   They say what PenguinSlicer saw, when the printer was last connected, and under What to do,
   numbered steps for this case, each saying where to do it. Follow those steps first. Their
   last line says how you will know it worked: "When it works, the printer's status appears here
   within 1 minute." for the cases about the printer connector and its computer, and within 2
   minutes for the cases about the printer.

   ![The printer details: Not connected, the access code rejected](picture:printer-not-connected)

3. If the printer connector is offline, PenguinSlicer has not heard from it for two minutes,
   and cannot tell whether the printer is even on. On the computer running the printer
   connector, check that the computer is on, awake and connected to the internet. Then
   [check that it is running](run-the-printer-connector.md#check-that-it-is-running), and
   [start it](run-the-printer-connector.md#start-it) if it is not. The printer's state then
   appears in the printer details within a minute.

4. If the printer does not answer, the details say PenguinSlicer cannot connect to the printer
   and that nothing responds at its IP address. Check that the printer is on: its touchscreen
   lights up when touched. Then check that it is on the same network as the computer running
   the printer connector; on an H2S, open Settings, then WLAN, on the touchscreen. A printer's IP
   address can change when it restarts. The printer connector looks for the printer on its own
   network by its [serial number](glossary.md#serial-number), a few minutes after losing it and
   then every half hour, and reconnects by itself when it finds it. If it cannot, read the IP
   address on the printer's touchscreen, under Settings, then LAN Only on an H2S, and enter it
   yourself:

   1. In PenguinSlicer, open the [configuration area](glossary.md#configuration-area) with the
      gear and choose **Printers**.
   2. Choose the printer, to open the printer's screen in the configuration area.
   3. Press **Change** beside the IP address, type the new one, and press **Save**.

   A line under the field then says the printer is connected at the new address, such as "Shop
   H2S is connected at 192.0.2.41."

   For a Prusa, check that both the printer and its Raspberry Pi are on. The printer connector does
   not look for a Prusa at a new IP address, so compare the one on the printer's own screen with the
   one in the **Printers** section, and change it in the same way.

5. If the printer rejected the access code, someone changed it on the printer's touchscreen.
   Read it there, under Settings, then LAN Only on an H2S. Then, in the **Printers** section,
   choose the printer, press **Change** beside the access code, type it, and press **Save**. A
   line under the field then says "Shop H2S accepted the new access code." This is the only
   place to change the access code: the printer connector's `pair` command does not ask for it.
   The printer connector must be running to take the change; if it is offline, PenguinSlicer
   keeps trying to hand the change over for 10 minutes.

   For a Prusa, the details say "PrusaLink rejected the username or the password." Open the PrusaLink
   page of the printer in a browser to find the ones that work, and change them in the same place.

   If they say "PrusaLink answers, but the printer does not.", the Raspberry Pi is on and the printer is
   not answering it. Check that the printer is on and that its cable to the Raspberry Pi is in place.

6. If the printer connector needs a restart to take PenguinSlicer's update, it was started
   before an update it needs. Restart it as
   [After the update: getting your printer back](run-the-printer-connector.md#after-the-update-getting-your-printer-back)
   says. It keeps its pairing and its printers. The icon then shows the printer's state again.

   If the details say that the printer connector cannot use a Prusa printer yet, they also say whether
   a restart helps. Where the new version is not out yet for that kind of computer, wait and look
   again later.

7. If a print does not start, or the Send step warns in amber that the printer may not take
   commands from PenguinSlicer, check the two modes of a Bambu Lab printer. On its touchscreen, check that
   [LAN Only Mode](glossary.md#lan-only-mode) and [Developer Mode](glossary.md#developer-mode)
   are both on, then send again. A firmware update can turn Developer Mode off. If both are on
   and the print still does not start, the printer may take only commands signed by Bambu Lab,
   which PenguinSlicer cannot send: download the file and print it another way.
   [If a print does not start](printer-models.md#if-a-print-does-not-start) has each family's
   menus.

8. If none of this explains it, ask the printer connector. On its computer, run
   [the check](run-the-printer-connector.md#check-that-it-is-running). For each Bambu Lab printer, it runs
   six steps of a connection check and ends with a line that begins with `printer:`, saying in
   one sentence what is in the way and what to do, or that all six steps passed. On a Mac, one
   answer is that macOS is blocking the printer connector from the local network: turn on the
   Local Network switch for the terminal app in System Settings, as page 2 describes, then
   restart the printer connector. Once all is well, the line reads
   `printer: answering; all six steps of the connection check passed`. For a Prusa there is only that
   last line, and it reads `printer: answering; PrusaLink took the username and password`.

The printer details can show many different texts for Not connected, from a computer that changed
networks to a different device at the printer's address.
[Not connected](errors.md#not-connected) gives each one, with what it means and what to do.

## A print that fails at the printer

If a print fails, the printer-status icon goes back to Free with a red badge. For the person who
sent it, the Send step shows the last-print card first: Print failed, when, the layer reached,
and in amber the printer's own sentence for its fault, with its error code. Under **Details** are
the stages the printer was seen in.

Look at the printer before anything else: its touchscreen and its build plate tell you more than
any message. Clear the build plate and fix what the printer reported. For two hours after the
print ended, the **Send** button on the Send step still sends the same sliced file, so you can
print it again without slicing. If a Bambu Lab printer gave an error code with no sentence, the card says
it gives no description of it. That happens most on the X1, P1 and A1 families, for which
PenguinSlicer does not yet hold Bambu Lab's sentences.

## Another user changed the configuration

The configuration is shared, so someone else may change it while you work. PenguinSlicer never
changes your print behind your back: if you have already sliced, the result keeps the file you
sliced and adds a line with **Slice again**, which you press when you want the new settings.

![The line that the configuration changed, with Slice again](picture:configuration-changed)

[What other users see](filaments-and-profiles.md#what-other-users-see) on page 6 gives the other
cases. If the change itself was a mistake, anyone can put back an earlier save from the History,
as [Put back an earlier save](filaments-and-profiles.md#put-back-an-earlier-save) shows.

## Work kept across a reload

Your parts, layout and settings live in the browser, so a reload, a closed tab or a laptop opened
after lunch finds them where you left them. Work left unused for 12 hours is dropped, unless a tab
that is still open shows it, and a different person signing in on the same browser clears it.

PenguinSlicer reloads itself when a new version is out, but only between steps or after you have
left the page alone for two minutes, and never while you have something not yet saved. It says
nothing when it does, because it happens several times a day and you lose nothing by it.

Two exceptions are worth knowing. A part the browser refused to store says so in amber on its
row: "This part could not be saved in this browser, so a refresh will lose it." And PenguinSlicer
watches for itself sending the same request far more often than it ever should. If that happens
it stops, to protect its server, and says "PenguinSlicer stopped something that was repeating."
with "Reload the page to go on. Your plate is kept." That is a fault inside PenguinSlicer, not
something you did, and your parts are kept: reload, and report it as
[Reporting a problem](when-something-goes-wrong.md#reporting-a-problem) says.

A slice and a print do not live in the browser at all: they carry on whatever happens to the tab.

## Where to look next

For a message you have met, look it up in [Errors and warnings](errors.md), which is organised by
where you see it. For every figure, such as how many instances can be printed together, see
[Limits and figures](limits.md).
