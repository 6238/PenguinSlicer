# The Send step and the print card

<!-- covers: screens step:send -->

The Send step is for one decision: send the sliced parts to a printer now, or download the
[sliced file](glossary.md#sliced-file) and print it yourself. After you send, the same step follows
the print on the [print card](glossary.md#print-card) until it ends, and the
[last-print card](glossary.md#last-print-card) then says how it ended.

PenguinSlicer sends to Bambu Lab printers and to Prusa printers through a
[printer connector](glossary.md#printer-connector), which runs on a computer on the same network as the
printers. Someone sets this up once for everyone in the [Onshape group](glossary.md#onshape-group)
([Set up a printer](set-up-a-printer.md)). Until then, Download is the way to print. The
[printer-status icon](glossary.md#printer-status-icon) at the top right of the panel shows the
printers' state on every step, and opens the [printer details](glossary.md#printer-details)
([The printer-status icon](printer-status.md)).

The step is one column, read from the top, at every width:

1. the last-print card, when your last print has ended;
2. the print card of a print under way;
3. the card that shows what will be printed, with the printer choice and Print from;
4. the step's messages, the plate-clear line last;
5. the Send button at the bottom.

Every message on this step has the same shape: a white box with a coloured bar down its left side.
The bar's colour says what kind it is: amber for a caution, red for a failure, blue for a fact, as
on every step.

## The printer choice

![The Send step with Shop H2S chosen, its nozzle lines, the line asking you to check the plate, and the Send button](picture:send-printer-choice)

The card that shows what will be printed names the printer, the
[instances](glossary.md#instance) of each part, such as 2 × Bracket and 1 × Pulley, the print time and
the grams of filament. Its Printer row is the same menu as on the Settings step: all the printers you
can use that PenguinSlicer can send to, under the name of the [configuration](glossary.md#configuration)
each belongs to ([Printer](settings-step.md#printer)). With one printer the row is plain text.

Each row in the menu gives the printer's name, its state and its
fitted nozzle, by its size and its [nozzle flow](glossary.md#nozzle-flow), standard
or [High Flow](glossary.md#high-flow).

Under the menu are the nozzle chosen on the Settings step, and what the printer reports
fitted now, in amber when it differs. For a printer that is not connected, that line gives what
it last reported, for example "Last reported by Shop H2S: 0.6 mm High Flow". The last line names the
[build plate](settings-step.md#build-plate) the parts were sliced for, for example "Build plate chosen:
Textured PEI". It is not there for a Prusa.

### Choosing another printer

The parts were sliced for one [printer type](glossary.md#printer-type) and nozzle. When you choose
another printer, PenguinSlicer keeps the nozzle and the build plate chosen and works out what the change means:

| The other printer | What you see | Buttons |
|---|---|---|
| Same printer type and nozzle as the sliced parts | Nothing more: the sliced file goes to it as it is, whichever configuration the printer belongs to. | None |
| A printer type without the nozzle chosen | "A Bambu Lab A1 has no High Flow nozzle. Choose a nozzle for Bench A1 on the Settings step." Nothing is sliced. | **Change settings**, and Go back to with the printer before |
| Another printer type, and its configuration lacks the filament or the profile | "Home P1P has no Structural profile for PETG." with "Choose a profile on the Settings step.", or "Home P1P has no PLA set up." with "Choose a filament on the Settings step." | **Change settings**, and Go back to |
| A printer type that does not take the build plate chosen, or whose filament does not support it | "Bench H2S does not take the Cool build plate." or "PETG cannot be printed on the Cool build plate.", with "Choose a build plate on the Settings step." | **Change settings**, and Go back to |
| A printer type that cannot take the profile's settings | The Settings step's amber line, such as one about acceleration. | **Change settings** |
| A printer type whose plate is too small for the layout | "1 of 1 instances do not fit on Bambu Lab X1 Carbon (256 × 256 mm) as they are laid out." | Lay out for and the printer's name, which opens the Layout step; and Go back to |
| Any other printer type | "Lab P1S is a Bambu Lab P1S. The parts are sliced again for it." | Slice for and the printer's name, which opens the Preview step; and Go back to |

![A printer type without the nozzle chosen, held with Change settings and the button to go back](picture:send-nozzle-held)

While a change needs work, the Go back to button stays, so you can change your mind. Your parts keep
their printer until you press Change settings, Lay out for or Slice for.

PenguinSlicer keeps sliced files for other printer types only while the page is open. Once a send is
accepted, PenguinSlicer remembers that printer for you, and your next new parts start on it, in any
document and on any computer.

If another user removed the chosen printer after your parts were sliced, a line says so and names what
was chosen in its place, for example "Alex Chen removed Shop H2S. Lab P1S is chosen in its place."

### When the printer is busy or free

- If the chosen printer is printing: "Shop H2S can take a new print once this one ends." and "PenguinSlicer
  does not queue prints."
- If another of your printers, in any configuration, is free and can print the sliced parts as they are, a line
  offers it, for example "Classroom H2S is free and can print these parts as they are laid out.", with a button
  to choose it. Such a printer is of the same type and has the same nozzle.

Your own print on one printer keeps Send off on that printer only: you can send other parts to another
printer at once.

### What the printer's model changes

On an X1, P1 or A1 printer, an amber
warning may say that the printer may not take commands from PenguinSlicer, with **How to check**,
which opens [Printer models and nozzles](printer-models.md#which-models-penguinslicer-sends-to). Send
stays on. A fault on those printers shows its error code without Bambu Lab's sentence for it.

On a Prusa, the step has fewer rows. There is no Print from, since it prints from one spool, and
nothing about a storage card or a camera. [The print card](send-step.md#the-print-card-of-a-prusa)
differs a little too.

The Bambu Lab P2S is sliced for but not sent to: download its sliced file. Two-nozzle printers are not
offered.

### No printer to send to

With no printer PenguinSlicer can send to, the step says "Sliced file cannot be sent directly to
printer.", then either:

- "You have no printer yet." and "To add one, press No printer at the top of the
  panel.", or
- "PenguinSlicer cannot send to your printers yet." and "Each printer's line in the
  configuration says why."

Download stays. Nothing on the step names a printer.

## The nozzle

Once the parts are sliced for the chosen printer type and nozzle, PenguinSlicer checks the nozzle the
printer reports. A line says one of three things:

- "PenguinSlicer cannot check the nozzle until Shop H2S reports it." and "Send turns on when it does.
  You can download the file now." Send is off.
- "Shop H2S has a 0.4 mm standard nozzle. Fit the 0.6 mm High Flow nozzle." Send is off until the
  printer reports the nozzle chosen. Where PenguinSlicer slices for the fitted nozzle, a button offers
  to slice for that nozzle instead. You see this line only for a nozzle you picked yourself, or one
  PenguinSlicer does not slice for. A nozzle PenguinSlicer chose for you follows the printer's
  report instead, and the parts are sliced again for it
  ([Nozzle](settings-step.md#nozzle) on the Settings step).
- "Shop H2S does not report its nozzle flow. Check that it has a 0.6 mm High Flow nozzle." in grey.
  Send stays on: PenguinSlicer cannot tell, so you check.

A sliced file made for one nozzle would print badly with another, since its flow rates and line widths
are worked out for that nozzle. PenguinSlicer checks only what the printer reports about its nozzle.

## Print from

When the printer reports where it can feed filament from, **Print from** is the card's last row. Each
[filament source](glossary.md#filament-source) has one line: the external spool, or a slot of an AMS
(Bambu Lab's automatic material system). The line gives the spool's colour, its material and its name,
or the word empty for a slot with no spool. An AMS slot reads AMS 1, slot 2, and so on, and an AMS HT
reads AMS HT 1. Where PenguinSlicer knows the name of the filament profile the printer reports for a
spool, the line shows that name in place of the material.

PenguinSlicer chooses a source for you:

1. the spool in the nozzle, if it is the filament's material;
2. otherwise the first AMS slot that holds that material;
3. otherwise the external spool, if it holds it.

When none matches, Send waits for you to choose.

- If you choose a spool the printer reports as another material, or as no material, a warning says what
  the parts were sliced for and what the printer reports. Send stays on: you may know the label is
  wrong.
- A spool whose material someone set on the printer's touchscreen, rather than read from a tag, is
  marked "Not read from the spool". Pointing at it says "The printer could not read this spool. Its
  material and colour are what was set on the printer's screen, or the printer's own default." The
  printer's screen in that message is its touchscreen. PenguinSlicer cannot tell which of the two it
  is: a printer fills in an untagged spool as PLA by itself until someone sets it.
- You cannot choose an empty slot, nor a spool the printer connector cannot start a print from; its
  line says why.

When a Bambu Lab printer reports no filament sources, the print is from the external spool. On a Prusa
it is from the spool loaded in the printer.

## The plate-clear line

Right above the Send button, the plate-clear line asks you to check that the printer's plate is clear
and the filament is loaded, and says that Send starts the print at once. It names the printer, for
example "Check that the plate of Shop H2S is clear", and names the printer connector too when your
printers are on more than one. When Print from names the source, the line leaves the filament out.

The line is there because Send has a result you cannot see from the panel. The printer can report that
a print ended, but not that someone has taken it off the plate, so the check is yours.

When the printer's last print ended in the last 12 hours, the line starts with how it ended, such as
Alex Chen's print failed at 3:12 pm ([The badge](printer-status.md#the-badge)). When the printer's
touchscreen shows a message for a person, its sentences are above the line in amber, and Send stays
on.

If you cannot see the printer from where you are, press **Show the camera** under the line. It takes one
picture of the inside of the printer. The picture helps you find a part someone left there, but the front edge of
the plate may be out of view and thin or clear plastic may not show, so it does not replace a look at the plate. The button is there for a
printer whose camera PenguinSlicer can read, and it never holds Send. When the last-print card has [Take a picture](send-step.md#take-a-picture), use that instead
([The camera](printer-status.md#the-camera)).

## Send and Download

The Send button is a wide blue button labelled with the printer's name, such as Send to Shop H2S. When
the name is too long for the button, it says **Send** alone; the card above still names the printer.
The caret beside it opens a menu with **Download the sliced file**. Choosing from the menu changes what
the button does; press the button to act.

Pressing Send sends at once, with no question asked: the plate-clear line is the question. While the
send waits for its answer, the button is off. Once the send is accepted, the button follows the print's
stage (sending, preparing, printing, waiting for a person) until the printer is free again.

Download saves the sliced file to your computer, for printing from Orca Slicer or Bambu Studio. For a
Prusa the file ends in `.gcode`: copy it to the printer's SD card or USB drive and print it from there, or
upload it on the PrusaLink page of the printer. Download
leaves a notification naming what was downloaded and the file's size, for example "Downloaded the
sliced file of 3 instances (4.2 MB)." Download needs no printer.

Nothing queues: a printer takes one print at a time, and PenguinSlicer refuses a send to a busy printer
rather than holding it, because a queued print would start by itself on a plate nobody has cleared.

### When Send is not offered

| The printer | What the step shows |
|---|---|
| Busy with another user's print | That print's card, as its sender sees it, with who sent it, and the line "Send comes back when the printer is free; nothing queues." Send is off and your sliced file stays ready. |
| Busy with your own print from another tab or browser | The same card, sent by you, and the same line. |
| Busy with a print someone started on the printer's touchscreen | The same card with "Started at the printer, not from PenguinSlicer." and the same line. |
| Not connected | An amber message of four lines, described below the table. |
| Reporting a status PenguinSlicer does not recognise | "PenguinSlicer does not recognise the status Shop H2S is reporting, so you cannot send yet." with "Look at the printer's screen; your sliced plate stays ready. Or download the file." and Download. The printer's screen here is its touchscreen. |
| Not heard from yet | "Waiting to hear from Shop H2S." This lasts a few seconds after PenguinSlicer restarts and after a printer is added. |

When the printer is not connected, the amber message has four lines:

- What is wrong, for example "PenguinSlicer cannot connect to Shop H2S."
- When Send comes back: "Send is off until the printer is connected.", or "Send is off until the
  printer connector is online again.", or "Send is off until the printer connector is restarted on its
  computer."
- "Open the printer details to see what to do.", which opens the printer details.
- How long the sliced file is kept, for example "Your sliced plate is kept until 4:15 pm.", with "You
  can download the file now." and Download.

What to do is in the printer details alone, so the step stays short.
[Errors and warnings](errors.md#not-connected) lists every case.

The printer connector may still refuse a send, for example because the printer became busy just
before you pressed Send. Its sentences then show as a red message under the card.
[Errors and warnings](errors.md#the-send-step-and-a-print) lists them.

When the sliced file expires (two hours after its slice or its last print ended, whichever is later),
the expired message takes the place of Send, with **Slice again**. When the configuration changed after
the slice, the step ends with "The configuration changed after these parts were sliced." and **Slice
again** ([The Preview step](preview-step.md#the-configuration-changed)).

## The print card

![The print card while the printer prints, at 61%](picture:print-card-printing)

After Send, the print card is at the top of the step. It shows the print in words (the number of
instances and the printer), its stage on a track, and its figures: percent done, layer of total, time
left, expected finish, and when it was sent.

The track has five stages: Sending, Starting, Preparing, Printing and Done. Under the track, a line
gives the stage in more detail, followed, while the printer prepares or prints, by the printer's own
step.

- Sending covers the waits for the printer connector, for the printer and for an earlier print, then
  fetching the sliced file and uploading it. When the upload reaches 100%, the printer connector may
  wait a few seconds for the printer before it starts the print; the line then begins "The file is on
  the printer." If the printer connector was restarted less than 5 minutes after an earlier print
  started, the next print may wait until those 5 minutes are over, even when the earlier print has
  already ended. You can cancel it while it waits.
- Starting: the printer connector has told the printer to start, and the printer has not yet reported
  the print.
- Preparing lasts from the start until the printer prints its first layer: homing, changing filament,
  calibrating, cleaning the nozzle, levelling the bed, in whatever order the print needs. There is no
  percentage while it prepares, since the printer's own figure then counts the preparation and would
  already show a share done before the first layer.
- Printing shows the percent, the layer, the time left and the expected finish as the printer gives
  them.
- Waiting for a person: the card's head says "Waiting for a person", and an amber message gives what
  the printer says, marked as the printer's, with the fault's error code. If the printer gives no
  sentence for the code, the message says so, for example "The printer reports 0500-8061 and gives no
  description of it." A grey line marked as PenguinSlicer's note may add a hint under it. Then comes
  what to do at the printer. No expected finish is shown while it waits. This is a stage, not an end:
  once the person acts, the print goes on. A warning about the printer's camera or build plate, or that
  the print seems to be failing, can also be answered on the card ([Try again and Ignore and continue](send-step.md#try-again-and-ignore-and-continue)).
  Whatever the message, [Take a picture](send-step.md#take-a-picture) shows you the printer.

The card leaves out a figure the printer has not given, rather than showing a blank. While the printer
gives no time left, the card estimates it from the sliced file's print time, counted from the send,
and marks it as an estimate, such as about 1 h 40 min, time left, estimated. Once that estimate runs
out, the time left reads "not known yet". The printer's own time left replaces the estimate as soon as
it comes.

### The print card of a Prusa

The print card of a Prusa shows what PrusaLink reports, which is less than a Bambu Lab printer
does:

- The track has no Preparing. The card says Printing from the time the printer starts, heating and
  levelling included.
- The percent and the time left are there. The layer number is not.
- "Waiting for a person" covers a pause, a change of filament and anything else the printer waits for.
  The card says "Look at the printer's screen.", and what the printer asks is on its own screen.
- **Stop print** works while the printer prints and while the print is paused. On an MK3S+ that waits
  for someone, PrusaLink does not take the stop, and the card says "The printer refused to stop the
  print." Stop it on the printer's own screen.

### Cancel sending and Stop print

The card offers one of these at a time:

- **Cancel sending**, while the print is on its way and the printer has not yet been told to start.
  Cancelling leaves a notification: "Sending cancelled. Nothing reached Shop H2S and nothing will
  print." with "Your sliced plate is still here." Once the start is allowed, Cancel sending goes; a
  cancel that arrives just too late says so on the card.
- **Stop print**, from the moment the start is allowed until the print ends. It asks first, naming whose
  print it is, and warns "This cannot be undone.", with **Stop print** and **Keep printing**. While the
  stop is on its way the button reads Stopping… and cannot be pressed again. The card says in amber
  that the stop failed, and Stop print comes back, if the printer connector could not pass the stop on
  within a minute, if the printer refused it, or if the printer still prints thirty seconds after it was
  told. Then stop the print on the printer's touchscreen.

Anyone who can use the printer may cancel or stop any print on it. Pause a print, and resume one you paused, on the printer's touchscreen.

### Try again and Ignore and continue

These stand on the card while the print is paused on one of three kinds of warning. About the printer's
camera: error codes 0500-8072, 0500-8084, 0500-8085, 0500-8086, 0500-8092 and 0C00-8034. About the build
plate: 0500-8051, 0500-8061, 0500-8062, 0500-806E and 0500-808C. That the print seems to be
failing: 0300-8003, which has **Ignore and continue** only. They are offered on an H2S only, and
need a printer connector that is up to date; [restart it](run-the-printer-connector.md#restart-it) to update it.

- **Try again** has the printer make its check once more.
- **Ignore and continue** goes on with the print without the check. It asks first, and names the risk. For a
  camera warning that is "The printer's camera checks may miss a problem with this print." For a
  print that seems to be failing it is "If the print is failing, going on wastes filament, and loose plastic can damage
  the printer."

While the answer is on its way, a line says who pressed what, such as "Sam Rivera pressed Try again.
Waiting for the printer.", and the buttons go. If the same warning comes back, the card says "The same
warning came back after the last answer." and offers them again. If the answer does not reach the printer,
the buttons come back. If the printer refuses the answer, or still shows the same warning thirty seconds
later, they do not. Nor do they when an earlier answer to the same warning may have reached the printer, for
example because the printer connector was restarted. Then answer the warning on the printer's touchscreen.

For a warning about the build plate, both buttons ask first whether the build plate is in place and clear, and
name the risk. Check that before you answer. [Take a picture](send-step.md#take-a-picture)
is there to help you decide, and you can answer without one, for
example when someone at the printer has looked. PenguinSlicer does not judge the picture.

Every warning that is not in the list above is answered on the printer's touchscreen.

### Take a picture

This button stands on the card while the print waits for a person, whatever the reason, and on
[the last-print card](send-step.md#the-last-print) of a print that failed, until the printer begins another print. It needs a
printer whose camera PenguinSlicer can read. It takes one picture of the inside of the printer.

The picture stays on the card, with the time it was taken, when the warning changes, when you answer it and when the print goes
on. **Take a new picture** replaces it once the new one has come. **Close the camera** puts it away. When no picture can
be taken, the card says why. [The camera](printer-status.md#the-camera) says what a picture shows and what it can miss.

### A print that has gone quiet

During a print, the printer connector reports about every ten seconds. If nothing arrives for 40
seconds, the print has gone quiet: the card keeps its last figures, greyed, with a line such as "No news
from Shop H2S since 11:02 am. The print may still be running; these figures are from then." The line
goes by itself when the next report arrives. After two minutes without news, the printer-status icon
reads Not connected.

### Stop following

A print that has gone quiet holds the printer for everyone, since nobody can know that it ended. So once
a started print has gone quiet, its print card offers a **Stop following** link to anyone
who sees the card. It asks: "Stop following this print? PenguinSlicer will no longer show
its progress and cannot say how it ended. The print itself goes on.", with **Stop following** and
**Keep following**.

After it, the card goes, a notification says "Stopped following your print on Shop H2S." with "How it
ended is not known.", and Send comes back once the printer connector answers again and the printer is
free. If the printer starts reporting the print again before you confirm, PenguinSlicer refuses to stop
following and the card shows the fresh figures. If nobody acts, the print holds the printer until the
printer connector reports again, or until PenguinSlicer gives it up after 24 hours without news.

[Watch a print and stop it](watch-a-print.md) walks through a print from start to end.

## The last print

When your own print ends, the print card gives way to the last-print card, first on the step. How the
print went is what you look for first when you come back.

| How it ended | The card's head |
|---|---|
| It finished | Print finished, with a green tick and a full green bar |
| It failed | Print failed, with the printer's own sentence for the fault in amber |
| It ended while the printer waited for a person | Print ended while the printer waited |
| Someone stopped it on the printer's touchscreen | Stopped at the printer |
| You stopped it | Stopped by you |
| Another user stopped it | Stopped by and their name |
| The send failed before the print started | Print not started, with the printer connector's sentences under it |

The card also gives what was printed, when it ended, how long it took from the send (for a print that
started), the layer reached and when it was sent. For an ending other than a finish, folded
**Details** list the stages the printer was seen in and the fault's error code.

Under the card, a small heading leads to sending again: "Print it again" for the same parts, "Send it
again" when the print never started, or Next print for new parts. Send is still one press away. After a
print that finished or failed, you can send the same sliced file again for as long as it is kept, with
no second slice.

When you come back on another step, one line gives the same news until you leave that step, the
last-print note, for example "Your print finished at 11:25 am." or "The print failed at 3:12 pm." The
card and the note go when you send another print, or 12 hours after the print ended.

### When a print ended, and how sure the time is

The printer reports no time for a print's end, so PenguinSlicer gives the time it saw, in one of three
forms:

- at a time, such as "Your print finished at 11:25 am.", when PenguinSlicer heard the print going at
  most 40 seconds before it saw the end;
- between two times, such as between Sat 6:30 pm and 9:00 am, when PenguinSlicer heard nothing for a
  while before it saw the end;
- before a time, such as before 9:00 am, when it does not know when it last heard the print going.

Times are in your browser's time zone: 3:12 pm for today, Sat 3:12 pm for the six days before, and a
date for anything older.

### Coming back during a print

A page that comes back while your print runs (after a refresh, or with Onshape's right panel opened again)
opens on the Send step and says "Back where you were. You had sent your plate to Shop H2S before you
left; its progress is below." Your plate there means your parts. After the print has ended, it opens on the Send step with the last-print
card, while the sliced file is kept.
