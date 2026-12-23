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
- [ ] Download the printer connector from PenguinSlicer's address into any folder, run it,
      pair it and add the printer, as the documentation page
      [Set up a printer](../user/pages/set-up-a-printer.md) says.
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

The first print from the AMS was sent on Sunday 13 December 2026 at 08:46 PT
([what it showed](../orchestration/printer/h2s-messages.md#the-first-print-from-the-ams-read-on-sun-2026-12-13)),
from the AMS's first slot (slot 1 on the printer's screen). It showed:

- the printer drew from the slot PenguinSlicer named, loading it while it prepared and
  holding it through every layer;
- parts sliced for Generic PETG printed from a slot set to PolyLite PETG, with no question
  from the printer;
- the printer unloaded the slot during the last layer, so after the print nothing was
  loaded;
- the front door's health report came at the start and went at the end, and the print ran
  with it.

## Cases to make at the printer (calibration)

Each is made at the printer's own screen or from Bambu's own software, with the printer
connector running. Nothing more needs building for these. Still unseen: a stop from
PenguinSlicer while the printer prepares without a pause, a print that fails by itself
(not stopped), and of the AMS everything but a print from its first slot: a print from
another slot, a change of filament during a print, a slot that runs out, a spool with a tag,
an AMS HT, and a print refused because its slot was emptied before the start.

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
- [x] A print from a slot of the AMS. Made on Sun 2026-12-13 at 08:46 PT from the AMS's
      first slot and read from the log ([what it showed](../orchestration/printer/h2s-messages.md#the-first-print-from-the-ams-read-on-sun-2026-12-13)).
- [ ] A print from another slot of the AMS, with a spool loaded from a different slot
      before it.
- [ ] A print from the external spool while a slot of the AMS is loaded. The printer
      unloads the slot at the end of a print, so load a slot from the printer's screen
      first.
- [ ] A print that runs a slot out: the printer's change to another slot of the same
      filament, or its pause.
- [ ] With the printer idle and the AMS loaded: take a spool out of one slot, wait a few
      seconds, put it back. This shows which presence field moves.

What no print has shown yet, and so stays believed: a print stopped from PenguinSlicer
while the printer prepares without a pause, a print that fails, a print stopped at the
printer's screen while it prints, and of the AMS everything but a print from its first
slot, including a spool with a tag and an AMS HT. Each is a case above or a step of the
walk below.

## A warning answered from PenguinSlicer

What this settles: whether the H2S takes `resume` and `ignore` from the network. Use a small print, stay
at the printer, and leave the build plate clear and in place throughout.

- [ ] Restart the printer connector, so that it runs the new code.
- [ ] Cover the Live View camera with a piece of paper and send the small print. The printer pauses
      on "Live View camera is blocked" (0500-8072), and the print card shows **Try again** and
      **Ignore and continue** within about ten seconds.
- [ ] With the camera still covered, press **Try again**. Expected: the same warning again, and the
      card saying so.
- [ ] Uncover the camera and press **Try again**. Expected: the print goes on. If the printer stops on
      a warning about the build plate, answer it on the printer's screen; the next section is for those.
- [ ] Stop the print. Cover the camera, send it again, and at the warning press **Ignore and
      continue**, then the same in the question. Expected: the print goes on, or stops on another check.
- [ ] At another such warning, answer on the printer's screen instead. Expected: the card follows by
      itself, and nothing is sent twice.
- [ ] If the card says that the printer did not accept the answer, or did not act on it, answer on the
      printer's screen and go on. That is a result too.
- [ ] Ask an agent to read the lines `warning_answer_accepted`, `warning_answer_refused`,
      `warning_answer_no_effect`, `warning_answer_closed` and `warning_answer_held`, with the printer's messages around them.

### A build plate warning, with a picture beside it

What this settles: whether the picture shows enough to judge the build plate, and whether the H2S takes the
answers to these warnings too. Stay at the printer. **Never answer from the page while the build plate is
missing.** The buttons are on from the start: the picture is there to help and nothing waits for it. The first
pictures of Wed 2026-12-23 were almost black; those since 13:03 PT show the back two thirds of the build plate. LAN Only
Liveview is on.

- [ ] First look at the lens of the Live View camera: is anything over it, or is it dirty? Note what you find,
      and clear it.
- [ ] With nothing printing, press **Show the camera** in the printer details. Expected: a picture in which you
      can see the build plate. If it is still black, note it and go on: you are at the printer and can look for yourself.
- [ ] Take the build plate out and send the small print. The printer pauses on a warning about the build
      plate, and the print card shows **Take a picture**, **Try again** and **Ignore and continue**, all on.
- [ ] Press **Take a picture**. Expected: the light goes on and off again, and the card shows the printer
      without its build plate. Note whether you could tell from the picture alone.
- [ ] Put the build plate back, clear. Press **Try again**. Expected: a question that asks whether the
      build plate is in place and clear. Press **Try again** in it. Expected: the print goes on. Note whether the printer checks the build plate again first.
- [ ] Do the same once more, and with the build plate back in place press **Ignore and continue**, then the same in the
      question. Expected: the print goes on.
- [ ] At a build plate warning, turn LAN Only Liveview off on the printer's screen. Then press
      **Take a picture**. Expected: the card says that the printer is not sharing its camera, and the two other buttons stay.

### An ignore that names another warning

What this settles: whether the H2S compares the `err` of an `ignore` with the warning it shows. If it does, a
late answer can never pass a later warning.

**Only if the owner allows it, for this session.** PenguinSlicer cannot send such a message: the printer
connector takes the code from the warning shown, and the debug mode can switch only the lights. So an agent
writes a small script for the session, kept out of the repository, and the owner runs it once on the
printer connector's computer. The script:

- reads the printer's address, serial number and access code from the printer connector's settings file, and
  prints none of them;
- waits for a whole report, and goes on only when it shows a pause on 0500-8072;
- publishes one message, at QoS 0:
  `{"print": {"command": "ignore", "err": "83918980", "param": "reserve", "job_id": <the report's>, "sequence_id": "<one of its own>"}}`,
  where 83918980 is 0500-8084, another warning about a camera, so that the worst it can pass is a camera check;
- prints the printer's answer and its state for 15 seconds, and ends.

- [ ] Build plate clear and in place, Live View camera covered, a small print paused on 0500-8072. Press
      nothing on the print card.
- [ ] Run the script. Record whether the printer refuses (`result` other than `SUCCESS`, still paused with the
      same `err`), says `SUCCESS` and stays paused, or goes on printing.
- [ ] Answer or stop the print at the printer's screen, delete the script, and have an agent write the
      result in [what the H2S sends](../orchestration/printer/h2s-messages.md).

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
      0.6 mm High Flow nozzle fitted, parts sliced for it (the default) may be sent; parts
      sliced for another nozzle show the nozzle's line and Send stays off until the nozzle
      chosen is fitted (see [Several printers and the new nozzles](#several-printers-and-the-new-nozzles)).
- [ ] **The filament source**: the Send step lists the external spool and each AMS slot
      with the material, colour and name the printer shows, an empty slot marked empty.
      Choose a slot of the plate's material and send: the printer draws from that slot.
      Then choose a slot of another material: a warning shows and Send stays on. (Seen on
      Sun 2026-12-13: the printer drew from the AMS's first slot, the one chosen. A slot of
      another material is still to be tried.)
- [ ] **A slot emptied before the start**: choose a slot, send, and take that spool out
      before the printer starts: nothing starts, and the card says the slot was empty.
- [ ] **The printer connector's screen** through all of it: dated lines, few, none with a
      route, an id or a file's name.

## A printer that cannot be connected to

Built on Tue 2026-12-08 and tried only against fakes and the simulated printer
([the design](../specs/2026-12-07-printer-unreachable-design.md)). Each case below is made at
the H2S with the printer connector running, and read by an agent from the log folder: the
connector's events `printer_probe`, `printer_certificate`, `printer_followed`,
`printer_follow_refused` and `connection_change`, and the relay's lines `printer_outage`,
`printer_case`, `printer_connected` and `connection_change`. The printer details show each
case's text; note what they said.

- [ ] **The first connection after the update** (no action): the first sync names the
      printer's model as the H2S gives it when asked, and its own name, and each working
      connection writes a `printer_certificate` line whose serial number's end is the
      paired printer's; note the issuer (believed: it is Bambu Lab's own name, "BBL CA").
      An issuer that held the printer's serial number reads `<serial ending XXXX>` with
      "reduced" in the line, as the simulated printer's self-signed certificate does: the
      printer connector never passes a whole serial number on.
- [ ] **A restart of the printer**: the certificate's issuer and key digest before and
      after, and how long the printer takes to start (the time from `printer_outage` to
      `printer_connected`, and the searches before it).
- [ ] **A changed access code**: change it at the printer's screen (Settings, then LAN
      Only). The details say the printer rejected the access code; on the printer's screen in
      the Printers section, press Change beside the access code, type the new one and press
      Save: the line under the field says the printer
      accepted it, and the printer's status turns back. Then once with a wrong code first:
      the line says the printer rejected it, and the printer still works with neither
      changed. Whether the printer slows repeated wrong logins shows in the tries' times.
- [ ] **A changed IP address**: give the printer another address at the router, or let it
      take one at a restart. Within about ten minutes the printer connector finds it again
      by itself, and the details say the IP address changed. Note whether the line says it
      was found by the search or by the printer's announcement. Then enter an address by
      hand with Change beside the IP address on the printer's screen in the Printers
      section: the printer's own, and once a wrong one.
- [ ] **LAN Only Mode off**, then **Developer Mode off**, each in turn: which case the
      details show (believed: the printer refuses connections, or connects with no status).
- [ ] **A guest network that passes pings**, if one is at hand: believed to show that the
      printer is not accepting connections.
- [ ] **On a Mac**, with the Local Network permission off for the terminal: the details say
      something on the computer is blocking the connection; note whether the computer's own
      IP address was read.
- [ ] **On each system the printer connector runs on** (Windows, macOS, Linux), an agent
      records the output of the network tools the probe runs into the connector's test
      fixtures, the addresses replaced by the design's examples: every row there is written
      by hand from the tools' documentation.
- [ ] **The screens marked believed**: that the access code and the IP address are under
      Settings, then LAN Only, as every sentence says; and what the screen shows during a
      firmware update.

## The last print's ending and the printer's state

Built on Tue 2026-12-08 and tried only against fakes and the simulated printer
([the design](../specs/2026-12-07-last-print-and-printer-state-design.md)). The printer-status
icon now says only whether the printer can be used: after any ending it reads Free. How the
last print ended shows as a small badge on the icon for 12 hours, until you have seen it, and
in the printer details. A message on the printer's own screen that stays for 30 seconds shows
as a caution in amber, and Send stays on. An agent reads each case below from the log folder:
the relay's lines `printer_ending` (how an ending was read, with everything the printer
reported then) and `printer_notice` (when a caution came and went), and the page's lines
`last_ending_badge_shown` and `last_ending_seen`.

- [ ] **A print that fails by itself**, not stopped by anyone. It has never been seen at the
      real printer, and the way PenguinSlicer reads it is believed: that the printer clears
      its error code at the end and keeps the code in a second field until the next print,
      as it does after a stop. Watch what the icon and the details say for the next minute;
      an agent reads the `printer_ending` line, which must say `failed` with the printer's
      code. Note also whether the printer's message stays on its screen after the print, and
      whether the caution in amber appeared within a minute of the end.
- [ ] **A stop from PenguinSlicer while the printer prepares**, and **while it waits for a
      person**: the details say who stopped the print, never that it failed.
- [ ] **A message on the printer's screen while it is idle** (a prompt about the filament, or
      the door): after about 30 seconds the details and the Send step show it in amber, with
      Send on. Then try to send a print with the message still there, and note whether the
      printer refuses to start. A message that clears within a few seconds shows nothing.
- [ ] **The badge across two browsers**: after a print ends, open PenguinSlicer in two
      browsers as the same user. Opening the printer details in one removes the badge there
      only; the other keeps it until it is opened there too, or until 12 hours have passed.
- [ ] **Coming back the next morning** after an evening print: note how long after the end
      you first opened PenguinSlicer. The badge is meant to still be there at breakfast and
      gone the day after.
- [ ] **A printer report cut for size**, if the printer connector ever reports one: whether
      the ending was still read as a stop or a failure.

Nothing reports what is on the plate, so the plate-clear line stays a reminder to look.

## Several printers and the new nozzles

Built on Thu 2026-12-17 and tried only against fakes and the simulated printer
([several printers](../specs/2026-12-15-several-printers-design.md),
[sending to other Bambu Lab models](../specs/2026-12-15-other-bambu-models-design.md)). An agent
reads each case from the log folder: the relay's lines `printer_record_upgraded`, `send` and
the delivery job's lines, the connector's notes, and the printer's messages.

- [ ] **The restart after the update** (first, before anything else): restart the printer
      connector as
      [After the update: getting your printer back](../user/pages/run-the-printer-connector.md#after-the-update-getting-your-printer-back)
      says. The H2S is listed in the Printers section under the printer connector with its
      name and its nozzle, without pairing again, and a send goes through. If a print was
      going at the update, note how its card ended. Shown only against the simulated printer
      so far.
- [ ] **A printer's screen**: open the H2S in the Printers section. Its serial number, IP
      address and access code show within a few seconds, and are the printer's own.
- [ ] **A 0.4 mm standard slice and send**: add a 0.4 mm standard nozzle to the H2S's list of
      nozzles on its screen, fit it at the printer, choose it on the Settings step, slice and
      send. The printer prints it, and an agent reads the `send` line of it.
- [ ] **A nozzle swap waited for**: with the 0.6 mm High Flow nozzle fitted, open the Send step
      of parts sliced for the 0.4 mm standard nozzle. The nozzle's line asks for the swap and
      Send is off; swap the nozzle at the printer: Send turns on within about ten seconds,
      without a reload.
- [ ] **The start as the printer connector's own message**: every send above starts. An agent
      compares the start in the connector's log file with the one recorded from Orca Slicer,
      and reads the printer's answer to it on the acknowledgement.
- [ ] **The merge of the printer's reports**: an agent reads whether any of the H2S's messages
      during a whole print carries `msg` 1 (a report of changes only) and whether the
      printer-status icon followed every stage.
- [ ] **A second printer**, if another Bambu Lab printer is at hand: Add a printer under the
      same printer connector, and send to each while the other prints. For a model other than
      the H2S, follow [First prints on a new model](../user/pages/printer-models.md#first-prints-on-a-new-model).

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
