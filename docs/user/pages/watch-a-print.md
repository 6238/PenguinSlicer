# Watch a print and stop it

Once a print is sent, you can follow it, stop it, and see how it ended, even when you come back
hours later or from another computer. This page picks up where the last one ended: Sam Rivera has
just pressed **Send**, and the print is on its way to Shop H2S.

## The print card

As soon as you press **Send**, a card appears at the top of the Send step. It is the print card,
and it follows the print until it ends.

![The print card while the printer prints](picture:print-card-printing)

Its track shows the stages a print goes through:

- **Sending**: PenguinSlicer passes the file to the
  [printer connector](glossary.md#printer-connector), which uploads it to the printer. A bar
  shows how much has gone.
- **Starting**: the printer connector tells the printer to start.
- **Preparing**: the printer homes, heats, levels the bed, cleans the nozzle or changes
  filament, in whatever order the print needs. The card shows the printer's own step after the
  stage's name, such as Preparing: Homing.
- **Printing**: the printer prints its layers.
- **Done**.

Under the track come the figures: how far, the layer and the number of layers, the time left,
the expected finish, and when it was sent. A figure the printer has not given yet is left out
rather than shown as a blank. Until the printer gives its own time left, the card estimates one
from the slice and marks it as an estimate, such as about 1 h 40 min.

A Prusa reports less. Its card goes from Starting to Printing, with no Preparing between them, and
gives the percentage and the time left but no layer.

If the printer stops to wait for someone, for example because its build plate is missing, the
card's head reads Waiting for a person. An amber message quotes the printer's own words, with
the printer's error code. Do what the printer's touchscreen asks, and the print goes on. It is a
pause, not an end. If the message is about the printer's camera or its build plate, you may be able to answer it from
here: see [Answer a warning](watch-a-print.md#answer-a-warning).

On a Prusa the card cannot say what the printer waits for. It says "Look at the printer's screen."
Someone at the printer reads it there and answers with the knob.

If you are in another room, press **Take a picture** on the card. It is there whenever the printer waits for someone,
whatever the message says, on a printer whose camera PenguinSlicer can read. The picture stays on the card, with the time
it was taken, until you press **Close the camera** or take a new one.

While the print is on its way and the printer has not been told to start, the card offers
**Cancel sending**. Cancelling stops everything before the printer begins, and the step says
"Sending cancelled. Nothing reached Shop H2S and nothing will print." The sliced parts stay
ready to send again. [The print card](send-step.md#the-print-card) covers every stage, wait and
message the card can show.

## The printer-status icon and the printer details

Everyone who can use the printer can follow the print: everyone in the
[Onshape group](glossary.md#onshape-group) it belongs to, or only you for a printer of
[Only me](glossary.md#only-me). On their own Send step, other users see the same print card with your name on it. On every step, everyone sees
the [printer-status icon](glossary.md#printer-status-icon) at the top of the panel:

- **Sending** with a percentage while the file goes to the printer;
- **Printing**, with no percentage, while the printer connector starts the print: the icon has no
  word of its own for starting, and the card says Starting;
- **Preparing** while the printer heats, levels and calibrates, then **Printing** with a
  percentage while it prints;
- **Waiting**, in amber, while the printer waits for a person;
- **Free** once nothing is printing, however the last print ended.

Rest the pointer on the icon, or click it, to open the
[printer details](glossary.md#printer-details). While a print is going they show who sent it
(your own print is marked as yours), how far it has got, the time left and the expected finish.

![The printer details while the printer prints](picture:printer-details-printing)

This is how other users know the printer is busy. Their Send step says "Send comes back when the
printer is free; nothing queues." PenguinSlicer never queues prints, because a queued print would
start by itself on a build plate nobody has cleared. With several printers, the icon counts how
many are free, such as 2 of 3 free, and the printer details list each printer.
[The printer-status icon and the printer details](printer-status.md) lists every word the icon
can show.

## Stop a print

Once the printer has been told to start, the print card offers **Stop print** in place of
**Cancel sending**. Anyone who can use the printer can stop any print on it, whoever sent it, so that
whoever notices a print going wrong can stop it.

1. On the Send step, on the print card, press **Stop print**.
2. In the question that opens under the button, press **Stop print** again. The question says
   this cannot be undone. **Keep printing** closes it and changes nothing.

The button reads Stopping… while PenguinSlicer hands the stop to the printer connector, which
tells the printer. Then the print card goes, and in its place comes the last-print card, which
says how your last print ended: here Stopped by you, with the layer reached. The printer ends the print as it does when stopped on its
touchscreen, and the icon reads Free.

If the stop does not reach the printer within a minute, or the printer refuses it, the card says
so in amber, such as "The print could not be stopped from here." with "Stop it on the printer's
screen." That means the printer's touchscreen: stop it there. You also pause a print, and resume one you
paused, on the touchscreen; PenguinSlicer does not offer them.

While a Prusa MK3S+ waits for someone, it does not take a stop from PenguinSlicer. The card then says "The
printer refused to stop the print." Stop it on the printer's own screen.

If a stop does not seem to take, stop the print at the printer.

## Answer a warning

Before and during a print, the printer checks its cameras, its build plate and the print itself, and it pauses
when something looks wrong. Sometimes the check is mistaken. For many of these warnings the print card
offers buttons, so that you can answer without going to the printer.

![The print card while the printer waits on a warning about the build plate, with Take a picture, Try again and Ignore and continue](picture:print-card-warning)

- **Try again** makes the printer check once more. Clean or uncover the camera first, or have someone
  correct the build plate.
- **Ignore and continue** goes on with the print without that check. A question names the risk first.
  **Go back** closes it and changes nothing.

**Take a picture** stands beside them on a printer whose camera PenguinSlicer can read. The
picture is there to help you decide. The buttons work without one, and PenguinSlicer does not judge what it shows.

Anyone who can use the printer can answer, and the card names who did. One press answers one warning. If the
printer then stops on another check, or on the same one again, the card asks again.

For a warning about a camera that is dirty, blocked or not working, **Try again** goes to the printer at once.

A warning about the build plate, such as a plate that is missing or an object left on it, is different: if
it is true, going on can damage the printer. So both buttons first ask "Is the build plate in place and
clear?" To find out, look at the printer, ask someone who is there, or press **Take a picture**. A picture may not
show the front edge of the plate, nor thin or clear plastic. If you cannot tell, someone at the printer can, and **Stop print** ends the print.

The printer also pauses when the print seems to be failing. Its own sentence then speaks of spaghetti: loose, tangled
filament. Then only **Ignore and continue** is there, since the printer has nothing to check again. Look at the print, or
press **Take a picture**. To give the print up, press **Stop print**.

Once you confirm, the buttons go and the card says that it is waiting for the printer. Then the print goes on, or
the card shows what the printer stopped on next. If the card says that the printer did not accept the
answer or did not act on it, answer the warning on the printer's touchscreen.

Some warnings must be answered at the printer, and the card then shows neither of these two buttons:

- every warning whose error code is not under
  [Try again and Ignore and continue](send-step.md#try-again-and-ignore-and-continue), such as one about the
  filament, the nozzle, a temperature or a motor;
- any warning on a printer that is not an H2S.

If an H2S pauses on a warning whose code is listed there and the card shows neither, the printer connector may be older than
these buttons. Restart it once, on the computer it runs on. The print goes on waiting meanwhile.

## When a print ends

When a print ends, the printer-status icon goes back to Free at once, since the printer can take
the next print. A badge on the printer glyph of the icon says how the print ended:

- a green tick for a print that finished;
- a red ! for a print that failed;
- a grey square for a print that was stopped.

![The printer details, with how the last print on Shop H2S ended](picture:last-ending-note)

The badge goes once you have looked at the ending, or 12 hours after the print ended if you never
do. The printer details go on naming the ending for those 12 hours, because it tells the next
person something about the printer's build plate. When PenguinSlicer did not hear the end as it
happened, it gives the time as a range, such as between Sat 6:30 pm and 9:00 am, and shows no
badge. [The badge](printer-status.md#the-badge) has the exact rules.

For your own print, the Send step shows the last-print card first, such as Print finished, with
when it finished and how long it took. When you come back on any other step, one line, the last-print
note, says it, such as "Your print finished at 11:25 am."

## Come back later

You do not need to keep the tab open while the printer works. The print runs on the printer, and
PenguinSlicer follows it on its server, whoever is watching.

- In the same browser, open PenguinSlicer again and it opens on the Send step with the print
  card, saying "Back where you were. You had sent your plate to Shop H2S before you left; its
  progress is below." Your plate there means your parts. If the print has ended, the last-print
  card comes first on the step.
- In another browser or on another computer, your work does not follow you, but the print does:
  the printer-status icon and the printer details show it to you as to everyone, and your Send
  step shows its print card as sent by you.

After a print ends, PenguinSlicer keeps the [sliced file](glossary.md#sliced-file) for another
two hours. In that time **Send** is offered again for the same parts, so you can print them a
second time without slicing again.

## Stop following

The printer connector reports on a print about every ten seconds. If 40 seconds pass with no news,
the print has gone quiet: the print card keeps its last figures, greyed, and says "No news from
Shop H2S since 11:02 am. The print may still be running; these figures are from then." It clears
by itself when news comes back. After two minutes without news the icon reads Not connected.

The print itself may well carry on: perhaps the printer connector's computer went to sleep or
lost its network. Page 5 says how to get the printer connector back. But a print nobody can hear
from holds the printer for everyone, since PenguinSlicer cannot know it ended. So once a print
has gone quiet, the print card offers **Stop following**:

1. On the print card, press **Stop following**.
2. In the question, which says "Stop following this print? PenguinSlicer will no longer show
   its progress and cannot say how it ended. The print itself goes on.", press
   **Stop following**. **Keep following** changes nothing.

The print card goes, and the panel says you stopped following and that how it ended is not
known. **Send** comes back once the printer connector answers again and the printer is free.
Stop following stops nothing on the printer: if the print is still going, stop it on the
printer's touchscreen.

## What comes next

Every print depends on the printer connector staying up. The next page covers looking after it:
checking that it runs, restarting it, keeping it up to date, and moving it to another computer.
