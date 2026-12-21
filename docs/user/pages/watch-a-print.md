# Watch a print and stop it

This page shows how to follow a print once it is sent, how to stop it, and how PenguinSlicer
tells you how it ended, including when you come back hours later or from another computer. It
follows on from the last page: Sam Rivera has just pressed Send, and the print is on its way to
Shop H2S.

Everything here is what the panel is designed to show. A few of the situations below have not
yet been seen on a real printer, and the page says so where you would meet them.

## The print card

As soon as you press Send, a card appears at the top of the Send step. It is the print card, and
it follows the print until it ends.

![The print card while the printer prints](picture:print-card-printing)

Its track shows the stages a print goes through:

- **Sending**: PenguinSlicer passes the file to the
  [printer connector](glossary.md#printer-connector), which uploads it to the printer. A bar
  shows how much has gone.
- **Starting**: the printer connector tells the printer to start.
- **Preparing**: the printer homes, heats, levels the bed, cleans the nozzle or changes
  filament, in whatever order the print needs. The printer's own step is named after the stage.
- **Printing**: the printer prints its layers.
- **Done**.

Under the track come the figures: how far, the layer and the number of layers, the time left,
the expected finish, and when it was sent. A figure the printer has not given yet is left out
rather than shown as a blank. Until the printer gives its own time left, the card estimates one
from the slice and marks it as an estimate, such as about 1 h 40 min.

If the printer stops to wait for someone, for example because the plate is missing, the card's
head reads Waiting for a person, and a message in amber quotes what the printer says, after The
printer says:, with the fault's code. Do what the printer's screen asks, and the print goes on.
It is a pause, not an end.

While the print is on its way and the printer has not been told to start, the card offers
**Cancel sending**. Cancelling stops everything before the printer begins, and the step says
"Sending cancelled. Nothing reached Shop H2S and nothing will print." The sliced parts stay
ready to send again. [The print card](send-step.md#the-print-card) covers every stage, wait and
message the card can show.

## The printer-status icon and the printer details

The card is on your Send step only. Everyone else in your
[Onshape group](glossary.md#onshape-group) follows the print through the
[printer-status icon](glossary.md#printer-status-icon) at the top of the panel, on every step:

- **Sending** with a percentage while the file goes to the printer;
- **Preparing**, then **Printing** with a percentage, while the printer works;
- **Waiting**, in amber, while the printer waits for a person;
- **Free** once nothing is printing, however the last print ended.

Rest the pointer on the icon, or click it, to open the
[printer details](glossary.md#printer-details). While a print is going they show who sent it
(your own print is marked as yours), how far it has got, the time left and the expected finish.

![The printer details while the printer prints](picture:printer-details-printing)

This is how other users know the printer is busy: their Send step shows your print's card with
your name, and says "Send comes back when the printer is free; nothing queues." PenguinSlicer
never queues prints, because a queued print would start by itself on a plate nobody has
cleared. With several printers, the icon counts how many are free, such as 2 of 3 free, and the
printer details list each printer.
[The printer-status icon and the printer details](printer-status.md) lists every word the icon
can show.

## Stop a print

Once the printer has been told to start, the print card offers **Stop print** in place of Cancel
sending. Anyone in the Onshape group can stop any print, whoever sent it, so that a print going
wrong can be stopped by whoever notices.

1. On the Send step, on the print card, press **Stop print**.
2. In the question that opens under the button, press **Stop print** again. The question says
   this cannot be undone. **Keep printing** closes it and changes nothing.

The button reads Stopping… while the stop is on its way: PenguinSlicer hands it to the printer
connector, which tells the printer. When it worked, the card goes, and in its place the card of
the last print says Stopped by you, with the layer reached. The printer then ends the print as it
does when stopped from its own screen, and the icon reads Free.

If the stop does not reach the printer within a minute, or the printer refuses it, the card says
so in amber, such as "The print could not be stopped from here." with "Stop it on the printer's
screen." Then stop it there. Pausing and resuming are done on the printer's screen too:
PenguinSlicer does not offer them.

A stop while the printer is preparing, or while it waits for a person, has not yet been seen on
a real printer. If one does not seem to take, stop the print on the printer's screen.

## When a print ends

When a print ends, the printer-status icon goes back to Free at once, since the printer can take
the next print. How it ended is shown apart from that word, by a badge on the printer glyph of
the icon:

- a green tick for a print that finished;
- a red ! for a print that failed;
- a grey square for a print that was stopped.

![The badge and the last ending's lines](picture:last-ending-note)

The badge stays while the ending is news to you: for 12 hours after the print ended, until you
have seen it. You have seen it once its sentence is on your screen and you then do something on
the page, such as a click or opening the printer details. Seeing it takes the badge away in
every tab of that browser. The printer details and the Send step go on naming the ending for the
rest of the 12 hours, because it tells the next person something about the printer's plate.

For your own print, the Send step shows the card of the last print first, such as Print finished
with when it finished and how long it took. On any other step, one line says it, such as "Your
print finished at 11:25 am."

The time is what PenguinSlicer saw, and the words say how sure it is:

- At a time, such as at 3:12 pm, when PenguinSlicer heard the print going right up to its end.
- Between two times, such as between Sat 6:30 pm and 9:00 am, when PenguinSlicer heard nothing
  for a while and learned of the end afterwards.
- Before a time, such as before 9:00 am, when it does not know when it last heard the print
  going.

The badge appears only for an exact time. An ending with a span or a bound is shown as one grey
line in the printer details instead.

These forms of an ending, and a print that fails by itself, have not yet been seen on a real
printer. They are built from what Bambu Lab's printers are believed to report, so treat the
first ones you meet with some care, and look at the printer itself.

## Come back later

You do not need to keep the tab open while the printer works. The print runs on the printer, and
PenguinSlicer follows it on its server, whoever is watching.

- In the same browser, open PenguinSlicer again and it opens on the Send step with the print
  card, saying "Back where you were. You had sent your plate to Shop H2S before you left; its
  progress is below." If the print has ended, the card of the last print is first on the step.
- In another browser or on another computer, your work does not follow you, but the print does: the
  printer-status icon and the printer details show it to you as to everyone, and your Send step
  shows its card as sent by you.

After a print ends, the [sliced file](glossary.md#sliced-file) is kept for another two hours.
In that time Send is offered again for the same parts, so you can print them a second time
without slicing again.

## Stop following

The printer connector reports on a print every ten seconds. If 40 seconds pass with no news,
the print has gone quiet: the card keeps its last figures, greyed, and says "No news from Shop
H2S since 11:02 am. The print may still be running; these figures are from then." It clears by
itself when news comes back. After two minutes without news the icon reads Not connected.

Usually that means the printer connector's computer went to sleep or lost its network, and the
print carries on. Page 5 says how to get the printer connector back. But a print nobody can hear
from holds the printer for everyone, since PenguinSlicer cannot know it ended. So once a print
has gone quiet, the card offers **Stop following**:

1. On the print card, press **Stop following**.
2. In the question, which says "Stop following this print? PenguinSlicer will no longer show
   its progress and cannot say how it ended. The print itself goes on.", press
   **Stop following**. **Keep following** changes nothing.

The card goes, and the panel says you stopped following and that how it ended is not known. Send
comes back once the printer connector answers again and the printer is free. Stop following
stops nothing on the printer: if the print is still going, stop it on the printer's screen.

## What comes next

Every print depends on the printer connector staying up. The next page covers looking after it:
checking that it runs, restarting it, keeping it up to date, and moving it to another computer.
