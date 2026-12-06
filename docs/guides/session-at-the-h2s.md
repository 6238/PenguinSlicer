# The session at the H2S: the owner's checklist

What only the owner can do, at the real H2S, to prove printer delivery and to turn what is
believed of the printer into what is seen. It is the list "Only the owner, at the H2S" of
[the plan for printer delivery after the first prints](../plans/2026-12-04-printer-after-first-prints-plan.md#only-the-owner-at-the-h2s),
brought up to date with the build.

**The written walk is superseded.** This page used to hold a long walk with a command that
saved the printer's status to a file and a sheet to fill in by hand. There is no such
command any more: a paired, running printer connector passes on every message the printer
sends but those that only repeat the last one apart from a temperature (at least one a
minute still passed on, each saying how many were left out before it), and the front server
keeps each in its log folder. So the session is a list of cases
to make at the printer; an agent then reads them from the log folder. The old walk is in the
repository's history.

**The calibration run.** Comparing what the simulated printer plays with what the real
printer sent is the calibration run. Each case below that is marked *calibration* is one:
once it is in the log, an agent compares it with the table that reads it and with the
simulated printer's scenario, and corrects the table's data (never code) where the printer
differs. [The record of what the H2S sends](../orchestration/printer/h2s-messages.md) holds
what each run found.

## Before you start

- [ ] Stop any printer connector installed before the rename and unpair the printer in
      PenguinSlicer. The front server's store of printer records is cleared before the
      first deploy of the renamed connector; pair again after it.
- [ ] Download the printer connector from PenguinSlicer's address into any folder, then
      pair it and run it, as [How to pair a printer](how-to-pair-a-printer.md) says.
      Nothing else is typed (on a Mac, the one line that lets the file run).
- [ ] The printer's state shows in PenguinSlicer within about seven seconds of typing the
      right code.

**Did a restart pick up new code?** The printer connector fetches its code from
PenguinSlicer each time it starts. It has no version number; the first line it prints at
each start names its code instead, for example "The printer connector (code fd9f31483dc2,
built Sat 2026-12-05 14:03 PST) is running for PenguinSlicer at …". The code id, the twelve
letters and digits after "code", changes whenever the code does, and the build time with
it, shown in the time zone of the connector's computer. After PenguinSlicer is updated,
stop the printer connector (Ctrl-C) and start it again: a different code id means it runs
the new code. The same code id means the code it fetched is unchanged, or that the fetch
failed, in which case a dated line above it says it is running the copy on this computer.
To compare with what PenguinSlicer hands out, an agent reads `connector_code_of` on the
front server's first log line after its start. "Build time not known" means the
PenguinSlicer it came from could not tell when its code was committed; the code id alone
still tells one code from another.

## Seen so far

Two prints were sent on Saturday 5 December 2026
([what the H2S sends](../orchestration/printer/h2s-messages.md#the-second-print-read-on-sat-2026-12-05)).
The second was sent with a part still on the plate, and showed:

- a print that waits for a person while the printer prepares (here while it homed): the
  printer paused with a fault whose words said its toolhead camera was dirty, the stage
  unchanged; PenguinSlicer now adds its own note that this can also mean something is still
  on the plate;
- a resume at the printer's screen, then a second pause on another fault (the build plate
  out of place);
- a stop from PenguinSlicer, which the printer refused: it answered that the command was in
  error and went on waiting. The page learned of it only thirty seconds later; it now learns
  at once, and the printer connector sends the stop in another form (the one Orca Slicer
  sends), which is still to be tried;
- a stop at the printer's screen, which the printer took: it reported the print failed at
  once and the code that means "cancelled" about five seconds later. PenguinSlicer called it
  an end while the printer waited; it now waits those seconds and calls it stopped at the
  printer;
- the printed file removed from the printer after the print ended;
- two health reports standing before and through both prints: the front door open, and one
  whose sentence in the printer's tables is empty (the page now says the printer gave no
  description of it).

## Cases to make at the printer (calibration)

Each is made at the printer's own screen or from Bambu's own software, with the printer
connector running. Nothing more needs building for these. Still unseen: a stop from
PenguinSlicer that works, a print that fails by itself (not stopped), and any print with the
AMS.

- [x] One ordinary print sent from PenguinSlicer, after a print that finished. Made on Sat
      2026-12-05 at 12:24 Pacific and read from the log the same day: the main state, the
      stages of the preparation and their order, the figures and how a finished print ends
      are now seen ([what it showed](../orchestration/printer/h2s-messages.md#the-first-real-print-read-on-sat-2026-12-05)).
      The card was wrong in two ways, both put right since: it showed Printing through six
      minutes of preparation, and "not known yet" for the layer and the time while the
      printer was sending them.
- [ ] Ask an agent to summarise the printer messages in the log folder. Read the bytes for
      each hour, idle and printing: at the idle rate, a day must stay well under 1 GB
      before the connector is left running overnight. Nobody needs the access code for
      this: the connector replaces it in every message before passing it on.
- [ ] A print that waits because the plate is not in place (a print that waited with a part
      left on the plate was seen; the plate missing is not).
- [ ] A stop at the printer's screen of a print that is going (one that was waiting was
      seen).
- [ ] A print that fails by itself, not stopped by anyone.
- [ ] A print stopped partway, then a new print: what the first messages of the new print
      hold of the old one's layer and percent.
- [ ] A print from a slot of the AMS; and one from the external spool while the AMS holds
      the loaded filament.
- [ ] With the printer idle and the AMS loaded: take a spool out of one slot, wait a few
      seconds, put it back. This shows which presence field moves.

What no print has shown yet, and so stays believed: a print stopped from PenguinSlicer
(the stop command and the printer's answer), a print that fails, a print stopped at the
printer's screen, a print that waits for a person, the printed file's removal, and
anything of the AMS. Each is a case above or a step of the walk below.

## The walk of what it is for

In the order of the design's "What it is for".

- [ ] **Set up and pair**, as above.
- [ ] **Send**: the card shows no figure of the previous print and ticks no stage that has
      not happened; Preparing is lit while the printer homes, levels and calibrates, with
      the printer's own stage named beneath, and the layer, time left and expected finish
      show from the first of those stages (0 of the layers at first). Seen once before the
      fix of Sat 2026-12-05; to see again with it.
- [ ] **A print that waits for a person** (leave the plate out): the card quotes the
      printer's own message with its code. (Seen with a part left on the plate: the card
      quoted the printer's message. PenguinSlicer's note under it is new since and still to
      be seen.)
- [ ] **Stop print** from PenguinSlicer, once while the printer prepares, once while it
      prints and once while it waits for a person: the print stops; the card reads "Stopped
      by you"; the icon reads Free. If the printer refuses, the card says so at once, in
      amber, and the print can be stopped at the printer's screen; tell an agent, who reads
      the printer's answer in the log. (Seen on Sat 2026-12-05 while the printer printed: it
      stopped within a second and the printed file was removed. Still to be seen: while it
      prepares, and while it waits for a person.)
- [ ] **Files removed**: after a print ends, look at the printer's storage from its screen:
      the printed file is gone within about a minute, and nothing else was removed. Note
      anything the printer said.
- [ ] **The nozzle**: on the Send step, the printer's nozzle is the one fitted. With the
      0.6 mm high-flow nozzle fitted, a plate sliced for the 0.6 mm printer profile (the
      default) is allowed; a plate sliced for a profile of another diameter is refused with
      the sentence naming both; if a standard nozzle is fitted, Send is off for every plate.
- [ ] **The filament source**: the Send step lists the external spool and each AMS slot
      with the material, colour and name the printer shows, an empty slot marked empty.
      Choose a slot of the plate's material and send: the printer draws from that slot.
      Then choose a slot of another material: a warning shows and Send stays on.
- [ ] **A slot emptied before the start**: choose a slot, send, and take that spool out
      before the printer starts: nothing starts, and the card says the slot was empty.
- [ ] **The printer connector's screen** through all of it: dated lines, few, none with a
      route, an id or a file's name.

## On the Windows computer, over Tailscale

The next system to try; not a condition of done.

- [ ] Download the file from the address that computer reaches PenguinSlicer at, then pair
      and run. The file names the address it was downloaded from, so PenguinSlicer needs no
      setting and no restart for it.
- [ ] What the firewall asks, and when; whether pairing hears the printer (over Tailscale
      it will not).
- [ ] What the connection check says with the printer off, and with the route missing.
- [ ] Asking the status beside a running printer connector: whether the line saying it runs
      its own copy appears.
- [ ] The command each sentence prints, copied into `cmd.exe` and into PowerShell, with the
      file saved as `connector (1).py`.
- [ ] Closing the console window: the next start says the last run was cut off.

## Where the findings go

Each finding goes into [the record of what the H2S sends](../orchestration/printer/h2s-messages.md),
or into the connection check's Windows row, and an agent corrects the table of the printer
connector's or the relay's reading it concerns. The list of what is believed and how each
case above turns it into seen is in
[the guide for the owner's review](printer-after-first-prints-review-guide.md#what-the-build-rests-on-seen-or-believed).
