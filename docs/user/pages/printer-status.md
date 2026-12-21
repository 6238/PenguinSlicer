# The printer-status icon and the printer details

<!-- covers: states no_printer not_heard_from offline unreachable sending starting preparing printing waiting_for_person not_understood free -->

The [printer-status icon](glossary.md#printer-status-icon) is the small pill at the right end of the
header's first line, on every step: a printer glyph, a coloured dot and a word. It tells you at a
glance whether your [Onshape group](glossary.md#onshape-group)'s printers are free. It is the first
thing you see of anyone else's work, which is why it sits in the header and not only on the Send
step.

The [printer details](glossary.md#printer-details) are a box that opens from the icon, with more about
each printer: who is printing what, how far along it is, how the last print ended, and what to do when
PenguinSlicer cannot reach a printer.

PenguinSlicer reaches your printers through a [printer connector](glossary.md#printer-connector): a
small program your Onshape group runs on a computer on the same network as the printers. The page asks
for the printers' state every ten seconds. When the icon cannot tell you something, it is usually
because the printer connector or the printer cannot be reached.

The icon counts only the printers PenguinSlicer can send to.

## Every state

The word and the dot say only what the printer can do now. How its last print ended is shown apart,
by [the badge](printer-status.md#the-badge).

| The icon shows | The printer's state | What it means |
|---|---|---|
| Free, green | Free | Nothing is printing, whatever the last print did. The icon never says Finished, because the printer cannot tell whether someone has cleared the plate, and never says Failed, because a printer whose last print failed or was stopped takes the next one. |
| Sending and a percentage, blue and pulsing | Sending | A print is on its way to the printer: the file is being fetched and uploaded, or is waiting for the printer connector or the printer. |
| Printing, blue and pulsing | Starting | The printer has been told to start the print and has not yet reported it. |
| Preparing, blue and pulsing | Preparing | The printer prepares the print: homing, changing filament, calibrating, cleaning the nozzle, levelling the bed. |
| Printing and a percentage, blue and pulsing | Printing | The printer prints its layers, whoever started the print. |
| Waiting, amber | Waiting for a person | The print waits for someone at the printer. The printer details say what the printer asks. |
| Not connected, grey | Offline | The printer connector has not been heard from for two minutes. |
| Not connected, grey | Out of reach | The printer connector answers but cannot connect to the printer. |
| A grey dot and ? | Not understood | The printer reports a status PenguinSlicer does not recognise, so nobody can tell whether it is free. |
| A grey dot and … | Not heard from | A printer is set up and nothing has been heard from it yet: for a few seconds after PenguinSlicer restarts or after a printer is added, and while the page cannot ask (for example after a sign-in failed). |
| No printer, grey | No printer | Your Onshape group has no printer PenguinSlicer can send to. |

A printer whose nozzle is not known reads Nozzle not known, grey, and is never counted free: the
parts cannot be checked against its nozzle.

The icon has no tooltip. A screen reader hears one sentence, such as "Shop H2S is getting ready to
print", "Shop H2S is waiting for a person" or "PenguinSlicer is not connected to Shop H2S.", then the
badge's news.

### Not connected

Not connected covers every case in which PenguinSlicer cannot reach the printer: the printer connector
is offline, the printer rejected the [access code](glossary.md#access-code) (the password of its
local network connection), the computer running the printer connector changed
networks, a different device is at the printer's IP address, and more. Each case has its own text in
the printer details: what PenguinSlicer saw, when the printer was last connected, numbered steps of
what to do, and how you will know it worked. Under them, in grey, Troubleshooting details give the
tries and what the printer connector found on the network, for whoever is fixing the problem.

The steps that change the printer's access code or IP address send you to
the printer's screen in the Printers section of the
[configuration area](glossary.md#configuration-area), the view behind the gear in the header
([A printer's screen](printers-section.md#a-printers-screen)).

[Errors and warnings](errors.md#not-connected) gives every case with its text, and
[When something goes wrong](when-something-goes-wrong.md#troubleshooting-the-printer-connector)
walks through fixing them in order.

If the printer's IP address changed and the printer connector found it again by its
[serial number](glossary.md#serial-number), the details say so first, for 24 hours, for example "The
printer's IP address changed from 192.0.2.40 to 192.0.2.57 at 2:16 pm. PenguinSlicer found the printer
by its serial number and reconnected."

The cases of a printer that cannot be connected to are designed and tested against a simulated printer;
they have not yet been seen at a real printer.

## The badge

![The badge on the printer glyph, and the last ending's lines in the printer details](picture:last-ending-note)

How the printer's last print ended is shown by a badge, a small sign on the printer glyph:

- a red ! for a print that failed;
- a green tick for one that finished;
- a grey square for one that was stopped.

It sits on the glyph, never on the word, so red is never read as the printer's state, and it adds no
width to the header.

The badge shows while the ending is news to you. An ending is news when:

- no print is going;
- PenguinSlicer knows exactly when it ended (see [Times](printer-status.md#times));
- it ended less than 12 hours ago;
- you have not yet seen it.

The 12 hours are long enough that an ending in the evening still carries the badge at breakfast, and
nothing from the day before does.

You have seen an ending when its sentence is on the screen while the page is visible and you then do
something on the page: a click, a key, a change of step, or opening the printer details. Seeing it takes
the badge away and nothing else: the printer details and the Send step keep naming the ending for the
rest of the 12 hours, because there it tells you something about the plate.

Your browser keeps which endings you have seen, so the badge goes in every tab of that browser. It is
not stored on a server, so another computer or browser shows the badge until the 12 hours pass.

## The printer details

![The printer details while Shop H2S prints, with who sent the print, percent done, time left and expected finish](picture:printer-details-printing)

Rest the pointer on the icon for a moment, or click it, to open the printer details. They stay open
while the pointer is over the icon or the details, and close a moment after it leaves both. A click
pins them open until you click elsewhere, press Escape, press × or click the icon again. A tap or
Enter is a click.

The details are titled Printer, or Printers with several printers, and list each printer PenguinSlicer
can send to: its name, its dot and word, one line (who sent the print going and the time left, or the
printer connector's name), and its badge. Press a printer's row to open its own details under it. A
second line names its model and nozzle, its printer connector, and the end of its serial number, such
as Bambu Lab H2S with a 0.6 mm [High Flow](glossary.md#high-flow) nozzle · Printer connector: Shop · Serial number ending 7Q2X.

What a printer's details say depends on its state:

| State | The details say |
|---|---|
| Free | "Nothing is printing.", then a message from the printer's screen in amber if there is one, then the last print's ending. |
| Sending | What is being sent, who sent it, the share uploaded and a bar. The time left and the expected finish come once the printer reports them. |
| Preparing or printing | Who sent it (with you for your own), the percent done (preparing while the printer prepares), the time left and the expected finish. For a print started on the printer's screen: "Started at the printer, not from PenguinSlicer.", then the same figures. |
| Waiting for a person | Who sent it, the percent done, and what to do at the printer, in amber. |
| A print gone quiet | The last figures, and when the last news came, for example "No news since 11:02 am." With **Stop following** for the print's sender ([Stop following](send-step.md#stop-following)). |
| Not connected, no print followed | The case's text and steps, as above, then the last print's ending. |
| Not understood | "PenguinSlicer does not recognise the status Shop H2S is reporting, so you cannot send yet. Look at the printer's screen." |
| Not heard from | "Waiting to hear from Shop H2S." |

Users of one Onshape group see each other's names and a one-line description of what is printing.
Nobody outside the Onshape group sees either.

### Lines that may stand under any state

- After a print that is no longer followed, until the next print: "PenguinSlicer stopped following Alex
  Chen's print at 11:40 am. PenguinSlicer does not know how it ended." When PenguinSlicer gave the
  print up after a day without news: "PenguinSlicer stopped following Alex Chen's print after 24 hours
  without news. PenguinSlicer does not know how it ended." Nothing says it failed, because nothing is
  known to have failed.
- When the printer connector was started before PenguinSlicer's last update and cannot do something
  PenguinSlicer can: "The printer connector for Shop H2S is out of date.", with the link **How to
  update it**, which opens
  [Bringing the printer connector up to date](run-the-printer-connector.md#bringing-the-printer-connector-up-to-date).

### No printer

With no printer PenguinSlicer can send to, the details are titled No printer and say "PenguinSlicer
needs to be paired with a printer." with the link **How to pair a printer**. The link opens Add a
printer connector in the configuration area, the first step of setting up a printer
([Set up a printer](set-up-a-printer.md)). When your Onshape group has printers PenguinSlicer cannot
send to, a line above says "PenguinSlicer cannot send to this Onshape group's printers yet."

The details hold no fields to change the access code or the IP address, and no way to remove a printer:
those are on the printer's screen in the configuration area.

### The last print's ending

The details tell every user of the Onshape group the same ending, whoever started the print.

| Case | What the details say |
|---|---|
| The ending is news, or seen within 12 hours | "Nothing is printing.", then the ending's sentence naming whose print and what it was, and when, such as Alex Chen's print of 8 [instances](glossary.md#instance) of Bracket failed at 3:12 pm, at layer 51 of 74. For a failure, what failed in amber (the printer's own sentence, or "The printer gave no reason."). Then "Check the plate before the next print." |
| A print started on the printer's screen | The same, in words such as "A print someone started on the printer's screen failed at 3:12 pm." |
| A stop on the printer's screen | For example "Someone stopped a print on the printer's screen at 3:12 pm." |
| Past the 12 hours, or a time that is a span or a bound | One grey line, such as "Last print failed Sat 3:12 pm (Alex Chen)." (or you, or started on the printer's screen), with what failed under it in grey. |
| Known only from what the printer still reports | "The printer reports that its last print did not finish. PenguinSlicer does not know when it ended." or "The printer reports that its last print was stopped. PenguinSlicer does not know when." |

A printer reports a failed or stopped print until its next print starts, which can be many hours later.
That is why the icon itself says Free, and the ending is told apart from it.

The forms of a last print's ending, and a print that fails by itself, have not yet been seen at a real
printer.

## The printer notice

Sometimes the printer's own screen shows a serious message for a person while no print is going, such
as a problem the printer found with itself. When such a message stands for 30 seconds, the printer
details show it in amber, above any line of the last ending: "The printer's screen shows a message for a
person.", then what the printer says, marked as the printer's, then "Do what the printer's screen asks
before you send a print." The same lines stand above the plate-clear line on the Send step.

This is a caution and nothing more. The icon stays Free and Send stays on, because how PenguinSlicer
reads such messages is still believed, not seen at a real printer, and a wrong reading must not stop
your Onshape group from printing. If the printer then refuses to start, the print card says so in the
printer's words.

## Times

The printer reports no time for a print's end, so PenguinSlicer gives the time it saw:

- Exact: when PenguinSlicer heard the print going at most 40 seconds before it saw the end. It reads
  at 3:12 pm.
- A span: when PenguinSlicer heard nothing for a while before it saw the end, for example while the
  printer connector was offline. It reads between Sat 6:30 pm and 9:00 am.
- A bound: when PenguinSlicer does not know when it last heard the print going. It reads before
  9:00 am.

A span or a bound is never news, so it never carries the badge.

Times are in your browser's time zone: 3:12 pm for today, Sat 3:12 pm for the six days before, and
Nov 28, 3:12 pm for anything older.

## Several printers

![The printer details with two printers, Shop H2S and Lab P1S, each with its dot, word and line](picture:printer-details-several)

When your Onshape group has several printers PenguinSlicer can send to, the icon sums them up. It shows
the first of these that holds:

1. Your own print going on any of them: its word and dot. If one of your prints waits for a person,
   that one; otherwise the one you sent last.
2. Free printers, in green: for example 2 of 3 free.
3. None free, in blue, or in amber when a connected printer waits for a person.
4. Not connected, grey, when none is connected.

The badge is that of the first printer whose last ending is news to you. A screen reader hears, for
example, "2 of 3 printers are free.", then one sentence for each printer that is not free, then the
badge's news.

The printer details are titled Printers, one row for each printer. Press a row to open that printer's
details as described above.

While [advanced settings](glossary.md#advanced-settings) or the configuration area covers the panel,
the icon and its details sit in their header.

[The Send step](send-step.md#the-printer-choice) describes how you choose which printer to send to.
