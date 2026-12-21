# The Send step and the print card

<!-- covers: screens step:send -->

The Send step is for one decision: send the sliced parts to a printer now, or download the
[sliced file](glossary.md#sliced-file) (the file the printer runs) to print it yourself. After you
send, the same step follows the print on the print card until it ends.

PenguinSlicer sends to Bambu Lab printers through a [printer connector](glossary.md#printer-connector):
a small program your [Onshape group](glossary.md#onshape-group) runs on a computer on the same network
as its printers. Someone sets this up once for the whole Onshape group
([Set up a printer](set-up-a-printer.md)). Until then, Download is the way to print. The
[printer-status icon](glossary.md#printer-status-icon) at the top right of the panel shows the
printers' state on every step, and opens the [printer details](glossary.md#printer-details), a box
with more about each printer ([The printer-status icon](printer-status.md)).

The step is one column, read from the top, at every width:

1. the card of how your last print ended, when there is one;
2. the print card of a print under way;
3. the card of what will be printed, with the printer choice and Print from;
4. the step's messages, the plate-clear line last;
5. the Send button at the bottom.

Every message on this step has the same shape: a white box with a coloured bar down its left side.
The bar's colour says what kind it is: amber for a caution, red for a failure, blue for a fact.

## The printer choice

![The Send step with Shop H2S chosen, Print from, and the Send button](picture:send-printer-choice)

The card of what will be printed names the printer, the [instances](glossary.md#instance) (copies of
each part) by part, such as 2 × Bracket and 1 × Pulley, the print time and the grams of filament. Its Printer row is a menu of your Onshape
group's printers that PenguinSlicer can send to, the same rows as on the Settings step: each printer's
name, its state, and its fitted nozzle. With one printer the row is plain text.

A nozzle has a size and a [nozzle flow](glossary.md#nozzle-flow), standard or
[High Flow](glossary.md#high-flow), and each needs its own settings. A printer whose fitted nozzle is
not the one chosen says so in its row, for example "Has a 0.4 mm standard nozzle, not the 0.6 mm High
Flow chosen."

Under the menu stand two lines: the nozzle chosen on the Settings step, and what the printer reports
fitted now, in amber when it differs. For a printer that is not connected, the second line says what it
last reported, for example "Last reported by Shop H2S: 0.6 mm High Flow".

### Choosing another printer

The parts were sliced for one [printer type](glossary.md#printer-type): a model with one nozzle size
and flow. Choosing another printer keeps the nozzle chosen, and PenguinSlicer works out what the change
means:

| The other printer | What you see | Buttons |
|---|---|---|
| Same printer type and nozzle as the sliced parts | Nothing more: the sliced file goes to it as it is. | None |
| A printer type without the nozzle chosen | "A Bambu Lab A1 has no High Flow nozzle. Choose a nozzle for Bench A1 on the Settings step." Nothing is sliced. | **Change settings**, and a button to go back to the printer before |
| A printer type that cannot take the profile's settings | The Settings step's amber line, such as one about acceleration. | **Change settings** |
| A printer type whose plate is too small for the layout | "1 of 1 instances do not fit on Bambu Lab X1 Carbon (256 × 256 mm) as they are laid out." | A button to lay out for that printer, which opens the Layout step; and the button to go back |
| Any other printer type | "Lab P1S is a Bambu Lab P1S. The parts are sliced again for it." | A button to slice for that printer, which opens the Preview step; and the button to go back |

![A printer type without the nozzle chosen, held with Change settings and the button to go back](picture:send-nozzle-held)

While a change needs work, a button to go back to the printer before stays, so you can change your
mind. Your parts keep their printer until you press Change settings or the button that lays out or
slices for the new one.

Sliced files for other printer types are kept only while the page is open. A send names the printer,
and once it is accepted, that printer is remembered in your browser as where your next new work
starts.

If another user removed the chosen printer after your parts were sliced, a line says so and names
what was chosen in its place, for example "Alex Chen removed Shop H2S. Lab P1S is chosen in its place."

### When the printer is busy or free

- If the chosen printer is printing: "Shop H2S can take a new print once this one ends. PenguinSlicer
  does not queue prints."
- If another printer is free and can print the parts as they are, a line offers it, for example "Lab
  P1S is free and can print these parts as they are laid out.", with a button to choose it.

Your own print on one printer keeps Send off on that printer only: you can send other parts to another
printer at once.

### A model PenguinSlicer believes it can send to

For the Bambu Lab X1, P1 and A1 families, what PenguinSlicer knows of the printer is believed, not yet
seen at a real printer of that family. An amber warning may say that the printer may not take commands
from PenguinSlicer, with **How to check**, which opens that family's section of
[Printer models and nozzles](printer-models.md#which-models-penguinslicer-sends-to). Send stays on.
On those printers, a printer's fault shows its code without Bambu Lab's sentence for it. The Bambu Lab
P2S is sliced for but not sent to: download its sliced file. Two-nozzle printers are not offered.

### No printer to send to

With no printer PenguinSlicer can send to, the step says "Sliced file cannot be sent directly to
printer.", then either:

- "This Onshape group has no printer yet." and "To add one, press No printer at the top of the
  panel.", or
- "PenguinSlicer cannot send to this Onshape group's printers yet." and "Each printer's line in the
  configuration says why."

Download stays. Nothing on the step names a printer.

## The nozzle

Once the parts are sliced for the chosen printer type and nozzle, PenguinSlicer checks the nozzle the
printer reports. A line says one of three things:

- "PenguinSlicer cannot check the nozzle until Shop H2S reports it." and "Send turns on when it does.
  You can download the file now." Send is off.
- "Shop H2S has a 0.4 mm standard nozzle. Fit the 0.6 mm High Flow nozzle." Send is off until the
  printer reports the nozzle chosen. Where PenguinSlicer slices for the fitted nozzle, a button offers
  to slice for that nozzle instead.
- "Shop H2S does not report its nozzle flow. Check that it has a 0.6 mm High Flow nozzle." in grey.
  Send stays on, since PenguinSlicer cannot tell; you check.

A sliced file made for one nozzle would print badly with another: the flow rates and line widths are
worked out for the nozzle. Whatever the printer does not report about its nozzle is not checked.

## Print from

When the printer reports where it can feed filament from, **Print from** is the card's last row. A
[filament source](glossary.md#filament-source) is where the printer feeds filament from: the external
spool, or a slot of an AMS (Bambu Lab's automatic material system). There is one line for each, with
the spool's colour, its material and its name, and the word empty for a slot with no spool. An AMS slot reads
AMS 1, slot 2, and so on, and an AMS HT reads AMS HT 1. Where PenguinSlicer knows the name of the
filament profile the printer reports for a spool, the line shows that name in place of the material.

One source is chosen already:

1. the spool in the nozzle, if it is the filament's material;
2. otherwise the first AMS slot that holds that material;
3. otherwise the external spool, if it holds it.

When none matches, you choose, and Send waits for you.

- Choosing a spool the printer reports as another material, or as no material, shows a warning that
  says what the parts were sliced for and what the printer reports. Send stays on: you may know the
  label is wrong.
- A spool whose material was set on the printer's screen, not read from a tag, is marked "Not read from
  the spool". Pointing at it says "The printer could not read this spool. Its material and colour are
  what was set on the printer's screen, or the printer's own default." PenguinSlicer cannot tell which:
  a printer fills in an untagged spool as PLA by itself until someone sets it.
- An empty slot cannot be chosen, nor can a spool the printer connector cannot start a print from; its
  line says why.

When the printer reports no filament sources, the print is from the external spool.

Of the AMS, only a print from its first slot has been seen at a real printer. A print from another
slot, a change of filament during a print, a slot that runs out, a tagged spool, an AMS HT, and a slot
emptied before the start have not yet been seen at a real printer. They are designed and tested
against a simulated printer only.

## The plate-clear line

Right above the Send button, the plate-clear line asks you to check that the printer's plate is clear
and the filament is loaded, and says that Send starts the print at once. It names the printer, for
example "Check that the plate of Shop H2S is clear", and names the printer connector too when your
Onshape group has more than one. When Print from names the source, the line leaves the filament out.

The line is there because Send has a result you cannot see from the panel. The printer can report that
a print ended, but not that someone has taken it off the plate, so the check is yours.

When the printer's last print ended in the last 12 hours, the line starts with how it ended, such as
Alex Chen's print failed at 3:12 pm ([The badge](printer-status.md#the-badge)). When the
printer's screen shows a message for a person, its sentences stand above the line in amber, and Send
stays on.

## Send and Download

The Send button is a wide blue button labelled with the printer's name, such as Send to Shop H2S. When
the name is too long for the button, it says **Send** alone; the card above still names the printer.
The caret beside it opens a menu with **Download the sliced file**. Choosing from the menu changes what
the button does; it does not act.

Pressing Send sends at once, with no question asked: the plate-clear line is the question. While the
send waits for its answer, the button is off. Once the send is accepted, the button follows the print's
stage (sending, preparing, printing, waiting for a person) until the printer is free again.

Download saves the sliced file to your computer, for printing from Orca Slicer or Bambu Studio. It
leaves a notification naming what was downloaded and the file's size, for example "Downloaded the
sliced file of 3 instances (4.2 MB)." Download needs no printer.

Nothing queues: a printer takes one print at a time, and a send to a busy printer is refused rather
than held, because a queued print would start by itself on a plate nobody has cleared.

### When Send is not offered

| The printer | What the step shows |
|---|---|
| Busy with another user's print | That print's card, as its sender sees it, with who sent it, and the line "Send comes back when the printer is free; nothing queues." Send is off and your sliced file stays ready. |
| Busy with your own print from another tab or browser | The same card, sent by you, and the same line. |
| Busy with a print started on the printer's screen | The same card with "Started at the printer, not from PenguinSlicer." and the same line. |
| Not connected | An amber message of four lines: what is wrong, for example "PenguinSlicer cannot connect to Shop H2S."; "Send is off until the printer is connected." (or "Send is off until the printer connector is online again.", or "Send is off until the printer connector is restarted on its computer."); "Open the printer details to see what to do.", which opens the [printer details](glossary.md#printer-details); and, for example, "Your sliced plate is kept until 4:15 pm." with "You can download the file now." and Download. |
| Reporting a status PenguinSlicer does not recognise | "PenguinSlicer does not recognise the status Shop H2S is reporting, so you cannot send yet." with "Look at the printer's screen; your sliced plate stays ready. Or download the file." and Download. |
| Not heard from yet | "Waiting to hear from Shop H2S." This lasts a few seconds after PenguinSlicer restarts and after a printer is added. |

What to do about a printer that is not connected is in the printer details alone, so the step stays
short. [Errors and warnings](errors.md#not-connected) lists every case.

A send the printer connector refuses all the same, for example because the printer became busy in the
moment before you pressed Send, shows its sentences as a red message under the card.
[Errors and warnings](errors.md#the-send-step-and-a-print) lists them.

When the sliced file expires (two hours after its slice or its last print ended), the expired message
takes the place of Send, with **Slice again**. When the configuration changed after the slice, the step
ends with "The configuration changed after these parts were sliced." and **Slice again**
([The Preview step](preview-step.md#the-configuration-changed)).

## The print card

![The print card while the printer prints, at 61%](picture:print-card-printing)

After Send, the print card stands at the top of the step. It shows the print in words (the number of
instances and the printer), its stage on a track, and its figures: percent done, layer of total, time
left, expected finish, and when it was sent.

The track has five stages: Sending, Starting, Preparing, Printing and Done. Under the track, a line
gives the stage in more detail, and while the printer prepares or prints, the printer's
own step after it.

- Sending covers the waits for the printer connector, for the printer and for an earlier print, the
  fetch of the sliced file and the upload. When the upload reaches 100%, the printer connector may wait
  a few seconds for the printer before it starts the print; the line then begins "The file is on the
  printer."
- Starting is the moment the print is started.
- Preparing lasts from the start until the printer prints its first layer: homing, changing filament,
  calibrating, cleaning the nozzle, levelling the bed, in whatever order the print needs. There is no
  percentage while it prepares, since the printer's own figure then counts the preparation and would
  already show a share done before the first layer.
- Printing shows the percent, the layer, the time left and the expected finish as the printer gives
  them.
- Waiting for a person: the card's head says "Waiting for a person", and an amber message gives what
  the printer says, marked as the printer's, with the fault's code. If the printer gives no sentence for
  the code, the message says so, for example "The printer reports 0500-8061 and gives no description of
  it." Under it, a grey line marked as PenguinSlicer's note may add a hint of PenguinSlicer's own. Then
  comes what to do at the printer. No expected finish is shown while it waits. This is a stage, not an
  end: once the person acts, the print goes on.

A figure the printer has not given is left out, never shown as a blank. While the printer gives no time
left, the card estimates it from the sliced file's print time, counted from the send, and marks it as an
estimate, such as about 1 h 40 min, time left, estimated. Once that estimate runs out, the time left
reads "not known yet". The printer's own time left replaces the estimate as soon as it comes.

### Cancel sending and Stop print

The card offers exactly one of these at a time:

- **Cancel sending**, while the print is on its way and the printer has not yet been told to start.
  Cancelling leaves a notification: "Sending cancelled. Nothing reached Shop H2S and nothing will
  print." with "Your sliced plate is still here." Once the start is allowed, Cancel sending goes; a
  cancel that arrives just too late says so on the card.
- **Stop print**, from the moment the start is allowed until the print ends. It asks first, naming whose
  print it is, and warns "This cannot be undone.", with **Stop print** and **Keep printing**. While the
  stop is on its way the button reads Stopping… and cannot be pressed again. If the printer connector
  could not pass the stop on within a minute, the printer refused it, or the printer still prints thirty
  seconds after it was told, the card says so in amber and Stop print comes back. Stop it on the
  printer's screen then.

Every user of the Onshape group may cancel or stop any of its prints: there are no permissions inside an
Onshape group. Pausing and resuming are done on the printer's screen.

A stop while the printer prepares or waits for a person has not yet been seen at a real printer.

### A print that has gone quiet

During a print, the printer connector reports about every ten seconds. If nothing arrives for 40
seconds, the print has gone quiet: the card keeps its last figures, greyed, with a line such as "No news
from Shop H2S since 11:02 am. The print may still be running; these figures are from then." It clears
by itself when the next report arrives. After two minutes without news, the
[printer-status icon](glossary.md#printer-status-icon) reads Not connected.

### Stop following

A print that has gone quiet holds the printer for everyone, since nobody can know that it ended. So
once a started print has gone quiet, every user of the Onshape group gets a **Stop following** link, on
the print card and in the printer details. It asks: "Stop following this print? PenguinSlicer will no
longer show its progress and cannot say how it ended. The print itself goes on.", with **Stop
following** and **Keep following**.

After it, the card goes, a notification says "Stopped following your print on Shop H2S." with "How it
ended is not known.", and Send comes back once the printer connector answers again and the printer is
free. If the printer starts reporting the print again before you confirm, stopping is refused and the
card shows the fresh figures. If nobody acts, the print holds the printer until the printer connector
reports again, or until PenguinSlicer gives it up after a day without news.

[Watch a print and stop it](watch-a-print.md) walks through a print from start to end.

## The last print

When your own print ends, the print card gives way to the card of the last print, first on the step.
How the print went is what you look for first when you come back.

| How it ended | The card's head |
|---|---|
| It finished | Print finished, with a green tick and a full green bar |
| It failed | Print failed, with the printer's own sentence for the fault in amber |
| It ended while the printer waited for a person | Print ended while the printer waited |
| Someone stopped it on the printer's screen | Stopped at the printer |
| You stopped it | Stopped by you |
| Another user stopped it | Stopped by and their name |
| The send failed before the print started | Print not started, with the printer connector's sentences under it |

The card also gives what was printed, when it ended, how long it took from the send (for a print that
started), the layer reached and when it was sent. For an ending other than a finish, folded
**Details** list the stages the printer was seen in and the fault's code.

Under the card, a small heading leads to sending again: "Print it again" for the same parts, "Send it
again" when the print never started, or Next print for new parts. The Send button below is drawn white
with blue words, still one press away. After a print that finished or failed, you can send the same
sliced file again for as long as it is kept, with no second slice.

When you come back on another step, one line gives the same news until you leave that step, the
last-print note, for example "Your print finished at 11:25 am." or "The print failed at 3:12 pm." The
card and the note go when you send another print, or 12 hours after the print ended.

### Times

The printer reports no time for a print's end, so PenguinSlicer gives the time it saw, in one of three
forms:

- at a time, such as "Your print finished at 11:25 am.", when PenguinSlicer heard the print going at
  most 40 seconds before it saw the end;
- between two times, such as between Sat 6:30 pm and 9:00 am, when PenguinSlicer heard nothing for a
  while before it saw the end;
- before a time, such as before 9:00 am, when it does not know when it last heard the print going.

Times are in your browser's time zone: 3:12 pm for today, Sat 3:12 pm for the six days before, and a
date for anything older.

A print that fails by itself, and the three forms of an ending's time, have not yet been seen at a
real printer: they are designed and tested against a simulated printer.

### Coming back during a print

A page that comes back while your print runs (a refresh, or the panel opened again) opens on the Send
step and says "Back where you were. You had sent your plate to Shop H2S before you left; its progress
is below." After the print has ended, it opens on the Send step with the card of the last print, while
the sliced file is kept.
