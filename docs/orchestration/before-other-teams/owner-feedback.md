# The owner's feedback on "Before other groups", collected

A working file: feedback collected from Tue 2026-12-15 evening on, to be applied to
[the document](../../plans/2026-12-15-before-other-groups.md) as one set of changes when
the owner says go. Not yet applied.

## 1. Several printers (the paragraph "What the design must settle")

- **Adding a printer is typing its serial number, address and access code** on the page:
  the three are easy to read from a Bambu Lab printer's screen. The printer connector's
  search of its own network is not the main way to find a printer.
- **A printer's details stay on its printer connector** (as today: not kept on the
  server). So adding a printer names the printer connector it is added to.
- **Printer connectors are chosen, so they are named:** a group may have several.
- **The case to design for:** FRC Team 6238 with one printer connector at the shop (the
  owner's house) and one or more at the houses of other people of the group.
- **Old and new together is not needed here.** One printer connector exists; the owner
  upgrades it when the change ships. The upgrade is made at once on both sides.
- **For each printer:** its own delivery job, print stop, last ending, error tracking and
  the rest.
- **Changing printer at the Send step.** A user who chose a profile (Structural PETG, for
  example) and added parts can switch to another printer, when one is busy, without doing
  the work again, above all when the plate fits the new printer, which will be common:
  two or three parts usually fit another printer with no rearranging.
- **Printer configuration is rare and out of the way:** reached by a button or a menu
  item; nobody sets up configuration while using the product. Sending a print is where a
  user says which printer.

Readings to confirm when applying (the agent's, not the owner's words):

- "Without redoing the work" is read as: the parts, the layout and the profile are kept,
  and the plate is sliced again for the new printer when its model or nozzle differs.
- "State printers should live on the printer connectors" is read as the printer's serial
  number, address and access code.

The owner confirmed both readings (Tue 2026-12-15), and added:

- **Less security-sensitive information on the server:** a printer's serial number,
  address and access code do not live on the server.
- **A plate is sliced again when the printer changes.** Changing printer at the end comes
  up when one printer is busy and another is free; for a given part the two printers are
  equivalent mechanically.

## 2. The wider profile catalog

- **All of Orca's Bambu Lab printer, process and filament profiles are available,**
  standard flow and High Flow both.
- **An efficient way to search and to enable or disable** the profiles relevant to a
  group: a group needs a dozen or so and searches a much larger set.
- **The design uses an agent to look at how Orca Slicer presents this choice,** for ideas.
- **No very large files.** A tree of files for the profiles, with some grouping of
  profiles into one file at the design's discretion.

## 3. Across every design

- **Uncommon operations:** editing profiles, making new profiles, changing the set of
  profiles PenguinSlicer ships and offers, adding and removing printers, and even
  advanced settings used to change a profile.
- **Least weight on the main screen:** a user uses the product without thinking about
  these options.
- **A round of HTML mockup before implementation,** once the requirements are written:
  printers and printer connectors, printer types, nozzles and filaments, all the
  configuration. Not yet: the descriptions are written to the owner's satisfaction first.
- **LAN Only Mode and Developer Mode stay the target.** Students of FRC Team 6238 have
  other Bambu Lab printers, so some testing on other models is possible.

## 4. Sentry and logging

- **Sentry is for alerts and the log of the running service;** calibration runs and the
  detailed printer messages stay in R2, to be filtered down later (applied, PR 163).
- **Take over the statbotics mirror's newer conventions:** recording slow API and HTTP
  requests, and storing the progress of long-running jobs (slicing is one).
- **The printer connector sends its logs through the server,** as its telemetry does. It
  never talks to Sentry itself.
- **Withheld from Sentry from the start:** part names and printer serial numbers. A user's
  name and a document's name may be sent. Everything may still go to R2 for calibration
  runs, where deletion is under control.
- **Sentry organisation:** shared with the mirror; fit the 5,000 errors a month; no uptime
  monitor for now (applied, PR 161 and after).

## 5. The documents

- The owner's review of this revision of the document is complete (Tue 2026-12-15).
- **Each feature area gets a spec written for a person** acting as product manager, user
  interface designer and tech lead: the right level for that reader, without the detail
  earlier documents carried.
- **A details document beside each spec** holds what future agents need to build it.
- **At least one round of adversarial review on everything** before the owner sees it.
