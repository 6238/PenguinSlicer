# The first prints at the H2S, Sat 2026-12-05

The record of the owner's first session with the real H2S after
[printer delivery after the first prints](../../../plans/2026-12-04-printer-after-first-prints-plan.md)
was built: what was done at the printer, what the printer was seen to do, what was changed
the same day, and what is left. The row-by-row record of what the H2S sends, seen against
believed, is [what the H2S sends](../h2s-messages.md); the research behind the corrections is
[Bambu printer messages](../../../research/2026-12-05-bambu-printer-messages.md); the
checklist of what is still to be seen is [the session at the H2S](../../../guides/session-at-the-h2s.md).

Times are Pacific. The setup: PenguinSlicer in development on the owner's Mac, the connector
on a Windows computer reaching it over Tailscale, one H2S with no AMS, PETG on the external
spool set by hand at the printer.

## What was done at the printer

| When | What the owner did | What was seen |
|---|---|---|
| 12:11 | Paired the Windows connector | Pairing, the printer free, the printer's messages arriving in the front server's log |
| 12:24 to 12:44 | First print, left to finish | A whole print: about six minutes of preparation inside the running main state, then 74 layers, then finished |
| 12:54 | Second print, the first part left on the plate | A pause during homing with the printer's fault 0500-8086 ("Toolhead Camera is dirty…"), which is what the H2S says when something is on the plate |
| 12:57 | Resumed at the printer's screen | Running again, then a second pause, fault 0500-808C ("Detected build plate offset…") |
| 12:59 | Stop print from the page | The printer refused the stop (`result` FAIL, `reason` ERROR COMMAND): the stop went in the printer library's plain form |
| 13:01 | Resumed, then stopped at the printer's screen | The printer's own stop accepted, the print failed, then "The task was canceled." (0300-400C); the printed file removed from the printer |
| 13:01 | (An agent restarted the front server during the paused print) | The delivery job restored, the page signed in again by itself, the connector silent for four seconds |
| 14:02 | Third print | Preparation and printing as the first |
| 14:07 | Restarted the connector during the print | The connector fetched its code again, found its own print running and went on watching it; the relay missed it for one second |
| 14:21 | Stop print from the page, at layer 71 of 74 | The stop in Orca's form accepted (`result` SUCCESS); the print stopped within a second; the file removed |

## What the printer taught, and what was changed

Each change is one pull request, merged the same day.

| Finding | Change |
|---|---|
| The home network's addresses change, and development is a trusted network | In development `connector.py` is handed out at whatever address it is asked at, with that address written into it; a hosted front server always writes its own `https` address (#112) |
| The H2S sends its whole report, about 7 kB, about once a second; idle reports differ only in a temperature | The connector leaves out a message that equals the last of its kind once the relay's ignored paths are set aside, and passes one on at least every 60 s; the paths and the interval are the relay's data (#114) |
| The owner wants supports on by default | Every profile of the built-in default configuration starts with supports on (#115) |
| After leaving a wide full screen the Layout step showed empty space | The step measures its kept height again when the view's height changes; both 3D views follow the browser's zoom (#116) |
| The Send step had many styles in a small space, a stranded card, and buried the result of the last print | The Send step is one column with one family of message; after a print the card of how it ended comes first and sending again is secondary; a figure the printer has not given is left out, with an estimate from the slice's print time (#117). The owner: better than before and good enough for now, with revisions to come |
| A pause, a refused stop, a stop at the printer's screen, a fault with no sentence, "camera is dirty" meaning something on the plate | Orca's form of the stop; the printer's answer to a stop read at once; a print stopped at the printer read as such; words for a fault with no description; PenguinSlicer's note under the camera fault (#118) |
| The main state is running through the whole preparation; no heating stage; figures withheld while the percent was 0; the external spool misread with no AMS; the printer named only "Bambu Lab printer" | Each stage has a class (preparing, printing, waiting for a person) and the card's step follows it, "Preparing" in place of "Heating"; the figures count from the first preparing stage; the stage table completed; the loaded spool taken from the extruder's own field; the model named from the serial's first characters (#119) |
| A stop from the page in Orca's form stops the H2S | Recorded as seen (#120) |
| Suites failed their time bounds only because other suites were running | No test passes or fails by how long it took; a slow test is reported and followed up on a quiet machine; two tests that counted a request before the server had answered it were fixed at their cause (#122) |
| The scenario tool would not run without the printer's access code | The tool needs no access code: identifying values are replaced by their place in the message, and the owner reads the tool's output (#121) |

Also added to the plan's known future work: changing an uploaded part's units without
uploading it again (#113), and other Bambu Lab models (#119).

## What is left

- **Still unseen at the H2S:** a print that fails by itself; a stop from the page while the
  printer prepares and while it waits for a person; anything with an AMS.
- **A scenario cut from the first real print** for the simulated printer waits for the
  owner's reading of the tool's output before it is committed.
- **The Send step:** the owner expects revisions. Not yet seen on the live page: the card of
  a print that finished (the third print was stopped).
- **Words to look at:** "The printer has not identified this spool" is shown for a spool set
  by hand at the printer, which the printer does name (PETG, with a filament code); the
  sentence means that no tag was read.
- **Standing reports:** the H2S reported "The front door is open." and a code with no
  description (0500-0200-0003-000A) before and through every print. Whether the page should
  show a standing report beside a print, and what the second code means, is open.
- **Not built, by decision that day:** reading heating from temperatures; merging the
  reports of printers that send only changes; keeping the printer's model in the pairing
  record, so the name survives a restart of the front server before the connector's next sync.
