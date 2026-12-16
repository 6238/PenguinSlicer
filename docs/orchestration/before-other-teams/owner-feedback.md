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

## 6. Feedback on the six specs (from Wed 2026-12-16; collected, not yet applied)

The owner gives feedback file by file and says when to apply it all as one set, followed by
more review of what was applied.

### Several printers

- **Where the plate's printer is chosen:** also on the Layout step's line of figures (the
  recommended option).
- **Who may send to a printer at someone's home:** option 1, no limit; the place is named at
  the press.
- **"The printer choice at the Send step": what a group is, is not clear.** The sentences
  "group's printers by name, each with its state, then under" and "with one printer and
  with several" read as conflicting; only on a third reading did the owner take "group" to
  mean the group in Onshape. (My reading, to check when applying: "group" must be defined at
  first use in every spec as the Onshape company or classroom whose users share one
  configuration, and this passage reworded so "a group's printers" cannot be read as "a
  group of printers".)
- **The word "group" is too generic** (whole set, not only this spec). The owner knows it is
  defined ("A group shares one configuration and its printers."), but a name used across a
  large file and several documents must be more specific. A definition does not fix it: the
  name itself changes. (Proposed by the agent, not yet confirmed by the owner: "Onshape
  group", written in full every time in documents; text a user reads on the page is a
  separate matter. Open: whether the rename reaches the earlier documents, the plan,
  CLAUDE.md and the code, or only the new specs and the top document.)
- **Rename decided (owner):** rename "group" across the six specs, their details files and
  the top document, and add a backlog entry for the rest (the plan, earlier documents,
  CLAUDE.md, the code). The owner did not object to the proposed name "Onshape group"; the
  agent takes that as the name.
- **A message too long:** "Garage printer has not told PenguinSlicer which Bambu Lab model
  it is. PenguinSlicer asks again each time the printer connector reaches it." Cut the
  second sentence. (Check wherever this message is repeated: other specs and details files.)

### Sending to other Bambu Lab models

- **Two nozzles (the row "Cannot be sent to: two nozzles"):** the owner asked why two
  nozzles cannot be supported. Answered in chat: nothing forbids it; it is the owner's
  choice in the spec, recommended as slicing only because every reading would be believed
  with no such printer in reach. Not yet decided by the owner. (To fix whatever is decided:
  the row's text reads as a limit of PenguinSlicer, not as a choice.)
- **Two-nozzle models decided (owner):** "let's omit two nozzle functionality for now." No
  sending to them; backlog entry. (Agent's reading, to confirm: a two-nozzle printer that is
  added shows as not supported in the configuration area and nowhere else; whether its
  printer profiles stay in the catalog for download is not yet said.)
- **Printers PenguinSlicer does not support do not appear at the Send step** (owner, on the
  row "Model not yet seen ... 'PenguinSlicer has not printed on a Bambu Lab P1S yet. Watch
  the printer's screen during this print.'" and the row "Cannot be sent to"). That a printer
  is not supported is said while pairing and adding the printer, and shown on the
  configuration screen. At the Send step such a printer is simply absent. Reason, the
  owner's earlier point: configuration is done rarely and must not leak into the main
  screens. (Agent's reading, to confirm: a believed model such as the P1S can still be sent
  to, since the owner wants to test on others' printers; its "not yet seen" caution moves
  off the Send step into pairing and the configuration area. Applies to every row of the
  printer states table in several-printers and the standing table in other-models; both
  specs change together.)
- **Confirmed (owner):** a believed model (X1, P1, A1) still appears at the Send step and
  can be sent to; its "has not printed on a ... yet" caution moves off the Send step into
  pairing and the configuration area.
- **Decided (owner): two-nozzle printers are omitted entirely for now.** Their printer
  profiles are not in the catalog (no slicing, no download), and one added as a printer
  shows as not supported in the configuration area only. The owner's choice "two-nozzle
  models" leaves the other-models spec; the catalog spec drops them too; one backlog entry
  says what the work is (the nozzle choice in slicing, the Send step and the start command).

### Every spec: text a user reads

- **No "plate" in text a user reads** (owner). "Garage H2S is free and takes this plate as
  it is." breaks a constraint from the owner's first review of the wizard's screens when it
  first shipped: the page does not call things plates. When applying: find that earlier
  decision and the words the wizard uses instead (the owner's phase 2 review records, the
  wizard's guide), then check every quoted user sentence in all six specs and details files
  against it. "Plate" stays the term in the documents' own prose. A reviewer checks every
  quoted sentence for it; consider whether `check_user_words.py` should hold it (backlog,
  not this change).

### Several printers (continued)

- **"The printer-status icon": agreed (owner).** The section stands as written (the table of
  four rules, the badge, the printer details listing every printer). Any change to it from
  other feedback (the group rename, unsupported printers absent outside configuration) must
  keep its substance.

### Every spec: text a user reads (continued)

- **Never say the computer is "next to the printers"** (owner, on "The printers' screen, in
  the configuration area"; feedback given before). What matters is that the printer
  connector's computer is on the same network and can reach the printer there. Found in
  several-printers line 177 ("On a computer next to the printers, start the printer...") and
  editing-a-groups-configuration line 199 ("on a computer next to the printer"). The owner
  asked where such wording comes from and that it not return in future designs.
- **Where it came from (read Wed 2026-12-16):**
  - The rule exists: the error report's contract, "Rules" (no sentence says the computer is
    beside the printer); the plan's term "the connector's computer" ("nothing says it is
    beside the printer"); the word tests in `wizard/tests/user-words.test.js` and
    `delivery/tests/test_words.py` plant "the computer beside the printer" and require the
    check to refuse it.
  - The spec writers wrote "next to", which the check's phrase "beside" does not match, and
    no check reads a spec's quoted sentences at all. The spec writers' brief pointed at the
    contract's Rules in one line and named neither rule.
  - "Plate" is weaker still: the rule lives only as prose in the wizard's guide ("a word the
    panel does not use broadly for the user's work"; "Remove all parts", "can be printed
    together"), in no contract and no check, and the guide admits a few sentences still say
    it ("8 parts, 16 instances on one plate.", "This plate is too large to slice.").
- **To do at "go" so it does not return** (agent's proposal):
  1. Fix both spec lines and every quoted sentence that says "plate".
  2. Put both rules in the one list every writer is sent to, the error report's contract
     "Rules": the idea, not one phrase (no sentence places the printer connector's computer
     by distance: beside, next to, near, by, at the printer; it says "on the same network as
     the printer"), and "plate" not used for the user's work, with the words used instead.
  3. Widen `check_user_words.py` to the other distance words, and plant them in its
     self-test. Whether it should also hold "plate" (the wizard still has sentences that say
     it) is a backlog entry, since that changes built screens.
  4. In CLAUDE.md, one line: a brief for a document that quotes sentences a user reads
     names these rules outright, and its reviewer checks every quoted sentence against them.

### Several printers (continued 2)

- **Removing a printer while its printer connector is offline** (owner; not clear in the
  spec): it must be possible. The printer leaves the page at once and is removed from the
  printer connector the next time that connector is online.
- **Removing a printer connector, offline or online** (owner): there must be a way.
  (Agent's notes for applying: say what a user sees meanwhile and what happens to the
  connector's printers, their delivery jobs and last endings; the server ends the
  connector's token at once, so a removed connector that comes back is refused and told it
  was removed; the serial, address and access code stay in that computer's settings file
  until the connector next runs or the file is deleted, since the server cannot reach an
  offline computer: the spec says so plainly. Both removals go in History, ruling 13.)
- **Removal must be robust to restarts and to an intermittent network** (owner): beyond the
  restart conditions the spec lists, a connection that comes and goes must be covered, and
  the protocol for removing printers and printer connectors verified as robust. (Agent's
  reading for applying: the spec states the requirement and its verification, not the
  technique: a removal asked once always completes, whatever order of connector restart,
  front server restart (a deploy), lost request, lost answer, repeated request and
  reconnect; no removed printer is ever sent to; a removal never undoes a later add of the
  same printer. The details file lists the orderings as required tests with fakes that put
  events in an exact order. The same holds for adding. The review after applying attacks
  this protocol specifically.)
- **The last four characters of the serial number are kept on the server** (owner), to tell
  printers apart. This changes the owner's earlier rule (no serial number on the server) to:
  no whole serial number; the last four characters may rest in the state bucket and show in
  the printer details and configuration area. Ruling 12 and the table "What is kept where"
  change; whether the last four may go to Sentry is not said (agent's default: no).
- **Never the IP address on the server or the page** (owner): it is a local network's,
  possibly sensitive, and may repeat across home networks.
- **Warn when one printer may be added to two printer connectors** (owner): possible now by
  comparing the last four characters (with the model). It is a warning of a possibility,
  not a refusal, since four characters can collide.
- **Removal is allowed at any time** (owner), printing or not, online or offline: removing
  stops nothing, and it is simpler than a state where Remove is off. The "Remove is off
  while printing" rule and the over-an-hour question leave the spec; say what a user sees of
  a print going on a removed printer (it keeps printing; PenguinSlicer stops following it).
- **No rollback is designed for** (owner): PenguinSlicer is in early development and the
  owner is the only real user. The rollback sentences leave the spec.
- **Whether the H2S answers the question of its model:** the owner asked that it be read
  from the printer messages already kept, not left as "believed". Agent to read the log.
- **The R2 log: checks that the cap on printer messages counts per printer** (owner): tests
  that verify the ceiling holds for each printer, and a way to see it in the hosted log.
