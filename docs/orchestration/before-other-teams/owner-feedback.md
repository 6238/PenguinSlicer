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

## 7. After the first applied set (owner, Wed 2026-12-16; collected, not yet applied)

- **"What changed that you should know about": agreed** (the protocol's requirements and
  orderings as the fixed part; a printer connector never clears access codes on a refusal,
  with its stated cost; the catalog's figures without two-nozzle printers; the H2S seen
  answering its model; the word rules merged).
- **"Decisions made while applying": approved**, all eight, except as the next entry changes
  the first: the plate-clear line keeps its built words; "Close configuration"; the Layout
  step's line of figures without "plate"; which printers count as not supported, with
  "Nozzle not known" greyed; sending to a believed model settled; a two-nozzle printer's
  first report sends one Sentry error; renames are last write wins.
- **Text on the page says "Onshape group", not "group"** (owner). Every quoted sentence in
  the specs changes; the built sentences that say "this group" / "the group" change too
  (the backlog entry on the rename takes the page's words in, or this work does: to settle
  when applying).
- **Editing an Onshape group's configuration: database or files?** The owner asked whether a
  database should replace the file store, worried that locking and several users on flat
  files cause problems over time, while noting edits are rare and files could be shared in
  future. Answered in chat; not yet decided by the owner.
- **Files, not a database** (owner agreed): the configuration stays in files with conditional
  writes; reconsider when one change must span several files or a query must span Onshape
  groups. Stated as the design in the configuration spec with its short reason.
- **The configuration area's muted line always reads the same** (owner), something like
  "Shared by everyone in 6238 (Popcorn Penguins)."; no different text before the first save.
- **Put back is in** (owner): the History has the Put back button; History keeps at most 100
  entries. The owner's choice "Put back" leaves the spec. (To check when applying: the spec
  kept the whole document for only the newest 20 entries; with Put back on every entry
  either all 100 keep their document or the spec says which can be put back. Agent's
  default: all 100 keep their document, since a document is small.)
- **A later change to the built-in default does not reach an Onshape group that has saved: a
  concern** (owner): new capabilities must become known and available to existing users. The
  owner asked how Orca handles this and whether inheritance could carry changes to the
  default through. Answered in chat; not yet decided.
- **Decided (owner): the configuration stores differences from the built-in default** (what
  the Onshape group added, removed and changed). An entry added to the built-in default
  appears for every Onshape group that has not removed it; what a group removed stays
  removed; History gets an entry when PenguinSlicer adds something ("PenguinSlicer added
  G-Flex PETG"). An Onshape group that has saved and one that has not behave alike, so no
  cliff at the first save. (For applying: this changes the document's shape, which E owns
  (ruling 7), Put back (what putting back an older entry means once the default has moved),
  the rule for an entry the catalog or the default no longer holds (ruling 9), the upgrade
  of configurations saved as whole documents today, and every spec that reads the
  configuration; the review after applying checks each.)

### The wider profile catalog

- **"The owner's choice: whether process profiles are enabled one by one" is not
  understandable** (owner: "I don't understand what this section means at all"). Explained
  in chat; not yet decided. When applying: rewrite it from the user's side with one concrete
  example, say what a process profile is in a sentence and how it differs from the profile a
  user picks, and call the two by names that cannot be confused ("configuration profile"
  appears here and may be a second name for "profile": check against the one-name rule).
  If the owner takes the recommendation it becomes one sentence of design and the section
  goes.
- **Decided (owner): option A for process profiles.** Every process profile Orca ships for
  an Onshape group's printers can be chosen when editing a profile; none is enabled one by
  one. The choice section goes; one plain sentence of design stays.
- **Decided (owner): "a filament with no High Flow form on a High Flow nozzle": option B,**
  offered with the standard values, as Orca does. The choice section goes. (Read together
  with group-profiles' choice on one value or one for each nozzle flow, still open.)

### Profiles an Onshape group makes for itself

- **"How an Onshape group's filament profile is named and kept" is confusing** (owner): why
  are the filament changes not stored like the other fields of the profile, in the one file
  being edited, instead of as a separately named Onshape group's filament profile? Answered
  in chat: nothing requires the separate thing; agent recommends storing the filament
  changes in the profile itself, with no separately named filament profile, which removes
  this choice, the limit of 40 and the Filaments section's list of them. Not yet confirmed
  by the owner. (It changes ruling 2 and the owner's earlier line "A group should have its
  own filament profiles", read as: an Onshape group has its own filament settings, kept in
  its profiles.)
- **Decided (owner): filament changes are stored in the profile itself** ("go with my
  version"). No separately named Onshape group's filament profile. The choice on naming and
  keeping, the limit of 40 and the Filaments section's list of them leave the specs; ruling
  2 changes.
- **G-Flex PETG works the same way as a profile an Onshape group makes** (owner). It stops
  being a special own filament profile kept as a repository file of its own kind and becomes
  an entry of the same shape as a profile made on the page, in the built-in default.
- **A profile made on the page can easily become one distributed with PenguinSlicer**
  (owner, a requirement for the future): the shape a page-made profile is saved in is the
  shape the built-in default holds, so moving one into the built-in default is a copy, not a
  rewrite. (For applying: say how, as a requirement with its check, for example a command
  that takes a profile from an Onshape group's configuration and writes the built-in
  default's entry; since the configuration stores differences from the built-in default, a
  distributed profile then reaches every Onshape group. To resolve when applying: G-Flex
  PETG today is offered as a filament with its own name, and the Send step matches a spool
  by the filament's material; as a profile over a catalog filament, what name and material
  the Settings step, the Send step and the sends report show; the built G-Flex work
  (`slice/`, the built-in default's third filament, the send log) goes in "Differences from
  the code as built".)
- **Decided (owner): one value for each nozzle flow** (the recommendation), for filament
  settings a profile changes. The choice section goes. Still open as a fact, not a choice:
  whether a fan setting is one Orca keeps per nozzle flow.
- **Decided (owner): the temperature ceiling, with the note** (the recommendation): a value
  past the fixed ceiling is refused; it stops typing mistakes, refuses nothing a Bambu Lab
  profile asks, and uses the bounds the table already has. The choice section goes. With
  this, no owner's choice remains in the group-profiles spec.

### Sending to other Bambu Lab models (continued)

- **The page does not explain how a Bambu Lab product works** (owner). Drop from the page:
  "In that mode the printer does not connect to Bambu Lab's cloud, so the Bambu Handy app
  and printing from Bambu Studio over the internet stop working for it, and the printer no
  longer gets firmware updates by itself. Turning LAN Only Mode off brings them back, and
  PenguinSlicer then cannot reach the printer." It can go in documentation (a guide page,
  linked). A general rule for every spec: the page says what PenguinSlicer needs and what
  to do; how a Bambu Lab product behaves goes in a guide.
- **Shorten** (owner): "PenguinSlicer cannot send to a Bambu Lab P2S yet, because the people
  who run PenguinSlicer have not checked how a P2S reports a print. To slice for it, add a
  Bambu Lab P2S under For download."
- **Shorten** (owner): "Shop P1S is a Bambu Lab P1S, a model PenguinSlicer has not printed
  on yet. You can send to it. Until the people who run PenguinSlicer have checked its first
  prints, what PenguinSlicer shows about a print on it may be wrong, so watch the printer's
  own screen. PenguinSlicer keeps the messages this printer sends, to check them."
- **"PenguinSlicer developers", never "the people who run PenguinSlicer"** (owner), in every
  sentence a user reads, in every spec. (Agent: also a candidate for the contract's Rules.)
- **Decided (owner): fault sentences for the X1, P1 and A1: take those families' tables
  from Bambu Lab's server.** The choice section goes. (For applying: the spec's open
  question of whose terms cover the tables and their sentences stays stated as a risk; say
  what is fetched, when (at a release, by a command, committed; never by a running
  service), and what a user sees when a code has no sentence.)
- **A general reading of the last four entries (agent's, to hold in every spec):** sentences
  a user reads are short; every new sentence is checked for length and for explanation that
  belongs in a guide.

### Sentry (owner, Wed 2026-12-16; collected, not yet applied)

- **Agreed (owner): the page and the printer connector reach Sentry only through the front
  server.** Open (owner's question): what about the slice service, should it send for
  itself? Answered in chat with a recommendation; not yet decided. The choice section must
  be rewritten: the page's and the connector's part is settled, and the slice service's is
  the only question left, with its own options.
- **Decided (owner): keep one sender.** The front server is the only sender to Sentry: the
  page, the printer connector and the slice service all report through it; one Sentry
  project. A slice service process that dies or fails to start shows in Sentry as a slice
  job lost or the slice service not answering, and its cause is read from the slice
  service's own log at Railway. The choice section goes; no owner's choice remains in the
  six specs.
- **"What may go to Sentry, and how that is held to" is much too tight** (owner). Most
  things go to Sentry: once an error is being logged, send pretty much everything except
  truly customer-private data on the internal details of their documents. This widens the
  earlier rule (section 4: withhold part names and printer serial numbers; user name and
  document name allowed) and ruling 11 (which also withheld error free text). (Agent's
  reading, to confirm with the owner: the rule turns from a short allow list into a short
  never list. Never: the internal details of a user's documents (part names, geometry, the
  contents of uploaded and sliced files) and secrets (access codes, tokens, cookies, keys),
  which no log holds anyway. Allowed: everything else an error line carries, including
  error free text, ids, the names an Onshape group gives things, and the printer's fault
  text. Asked of the owner: whole serial numbers and IP addresses, which the owner earlier
  kept off the server's records.)
- **Decided (owner): Sentry may have the last four characters of a printer's serial
  number.** (Agent's reading: the whole serial number and the IP address stay out of Sentry,
  as recommended; this replaces the earlier default that the last four never go to Sentry.
  Error free text is sent, and a part name may occasionally ride inside Orca's text: the
  owner did not object when asked; the spec says so as a known limit.)
- **"Long work: start, progress and finish" is really important for the slicer** (owner).
  (Agent's reading for applying: the section leads with the slice job as its main case and
  says exactly what its start, progress and finish lines carry (the stage Orca reports and
  its share, how long each stage took, the peak memory, the plate's size in instances and
  bytes, the printer profile and profile, how it ended and Orca's own reason), so a slow,
  stuck or lost slice can be understood from Sentry alone; with one sender, the progress
  lines gathered before a slice service process died are what show how far it got, so the
  spec says how fresh they are. Nothing here may be squeezed by the day's ceilings before
  other long work is.)
- **Getting errors in from the slicer is important** (owner). (Agent's reading for applying,
  within "keep one sender": every failure of a slice job reaches Sentry with its cause in
  full: Orca's own reason and warnings as free text, the stage it failed in, the figures of
  the finish line. A failure of the slice service outside a slice job (an exception in its
  own code, a failure at start) reaches Sentry too wherever the process lives long enough to
  say it: the slice service hands such a line to the front server at once, not at the next
  gathering, and a process that starts again reports that the one before it ended without a
  finish. What still cannot arrive, a process killed outright, is stated as the one limit,
  with where its cause is read. Stated as requirements with tests that produce each failure
  on purpose.)
- **Decided (owner), replacing "keep one sender": the slice service sends to Sentry
  directly.** Two senders: the front server (for itself, the relay, the page and the
  printer connector, which still reach Sentry only through it) and the slice service (for
  itself). (Agent's defaults for applying, to list for the owner: one Sentry project for
  both, the address a private setting of each service, never in the page; the component
  where a thing happens reports it, so the slice service sends a slice job's errors with
  Orca's reason and its start, progress and finish lines, and its own crashes and start
  failures, while the front server sends what only it sees (the wait before a slice job
  starts, a slice job lost with its process, the slice service not answering) and no longer
  passes the slice service's lines on to Sentry, though it still gathers them into the log
  bucket; the never list and the day's ceilings are held in each sender by the same
  planted-values test; the shared 5,000 a month is split between them. The earlier entries
  "keep one sender" and the hand-over "at once" to the front server are replaced.)
- **Go (owner): apply all the Sentry changes to the Sentry spec and its details file, then
  begin implementation and ship.** Sentry may go out before the UI design is final, since it
  touches no screen. (The Sentry entries above are approved for building; the other five
  specs still wait for the mockup round.)

## 8. On the first mockup (owner, Wed 2026-12-16 about 11:10 PT; applied to the mockup only)

The owner had not yet read the documents. This feedback is applied to the mockup at once, as
asked ("build me a new mockup"); the specs are not changed by it until the owner says go.

- **Remove the "Printers" link at the foot of the printer choice** (the list that opens at
  the Send step). Configuration does not leak into the main part of the page.
- **"Back to configuration" is confusing** once a section such as the filaments is open,
  because the screen is then two levels deep and the button goes back only one. Going two
  levels deep inside the tab is a problem in general.
- **A printer and its nozzle are grouped too tightly.** Nozzles are easy to swap. The
  owner's H2S uses three: a High Flow nozzle mostly for PETG, another for TPU, and a third
  kept only for PA6-CF, which wears a nozzle faster than PETG.
- **The History panel looks good.**
- **The depth of the configuration area is a concern**: two layers of dialogs. If it stays
  two deep, the user needs more context about where they are, and more visual
  distinctiveness. Alternatively the panel may be designed to be pulled out to 480 or even
  640 px, with navigation on the left side. The owner is not yet willing to commit to the
  wider width only, but it may simply work better there.
- **The mockup must show two more cases across the page**: a person with no printer
  connected, and a person with one printer connector and one printer on it. The simple case
  matters as much as the complex one. Even in the simple case there may be three filaments
  with a couple of profiles each.

(Agent's readings for the new mockup, each for the owner to overrule: the configuration
area becomes one level of sections that are always in view, as a row at 320 px and as a
list down the left side from 480 px, with one line that says where the user is, and an
opened item one step below its section with a button named for the section it returns to;
the configuration area looks different from the wizard at a glance; a nozzle is a thing of
its own, listed for a printer as the nozzles kept for it, each with an optional name, with
the fitted one as the printer reports it, and the nozzle a print is made for is chosen with
the profile, not fixed by the printer.)

## 9. On the second mockup (owner, from Wed 2026-12-16 evening; collected, not yet applied)

Collected until the owner says the feedback is finished, then applied to the mockup all at
once.

- **Uploaded files: do not change how the preferences for uploaded files are handled.** It
  can be the same as what was there before. (Agent's reading: the section "Uploaded files"
  goes back to what the built page and the first mockup did, and is not a section newly
  designed in this round.)
- **The row of pills for the sections takes too much space, and must never be two rows.**
  A dropdown, or another idiom that shows only the current section and lets the user switch,
  is likely to work better than one pill a section.
- **The line that says where the user is: good in theory, but redundant and too large for
  the space.** "Configuration" appears three times in a very small area (the heading, the
  line, the button "Close configuration"). The owner likes breadcrumbs for context and is
  not sure there is room. The line is also inconsistent between screens: on Printers it
  ends with the section; on a profile it wraps to a second line and ends "Pulley of PETG".
  (Agent's reading: one compact header that says "Configuration" once, with the section
  switcher doing the work of the first breadcrumb step, and an opened item named the same
  way on every screen.)
- **The return button "‹ Profiles" is navigation redundant with the breadcrumbs.** On an
  opened profile the screen shows, top to bottom: the heading "Configuration", the
  breadcrumb line ending "Pulley of PETG", the pills with "Profiles" lit, the button
  "‹ Profiles", and the title "Pulley of PETG".
- **The navigation has not been thought through** (owner): it throws several interface
  ideas together and repeats itself. It needs one point of view on how to navigate
  concisely and consistently.

(Agent's proposal for the next mockup, for the owner to overrule. One rule: the
configuration area has exactly one navigation line, every word on it is a control, and
nothing on it is repeated below it.

- At a section: `Configuration · Profiles ▾` on the left, `Close` on the right. "Profiles ▾"
  opens the list of sections. No pills, no separate breadcrumb, no heading under it that
  repeats the section's name.
- At an opened item: `‹ Profiles · Pulley (PETG)` on the left, `Close` on the right. The
  section's name with its arrow is the one way back; the item's name on the line is the
  screen's title, so there is no return button and no title under it.
- An item is always named the same way: its name, then what it belongs to in brackets.
- From 480 px the list of sections stands down the left side in place of "▾"; the line and
  its rules are the same. The line never wraps: a long item name is cut with "…".
- The Onshape group's name is said once, where the wizard already says it, and the button
  reads "Close", since the line already says "Configuration".)
- **Keep all the navigation at the top of the tab** (owner likes this): not some at the top
  and a separate "Close configuration" button at the bottom. (Agent's reading: the way out
  stays on the one navigation line at the top, at every width; nothing that navigates sits
  at the foot of a configuration screen. Buttons that act on the screen's content, such as
  Save, are not navigation and may stay with the content.)
- **Confirmed (owner): Save, revert, add and remove may stay at the bottom, near the
  things they act on.** Only navigation is held to the top.
- **Asked (owner): two or three navigation concepts to react to**, thought through as one
  plan for the whole configuration area, without rebuilding the mockup. Drawn in
  `docs/mockups/before-other-groups/navigation-concepts.html`: A "One line", B "The
  wizard's own shape", C "One level only", each on the rule that every fact is said once by
  the control that changes it. The agent recommends A. The owner's reaction is awaited.
- **On the three concepts (owner):**
  - Should the button be "Close" or "Save"? What is the user's mental model: changes take
    effect at once, or a set of changes is made and then saved or cancelled? (Agent's
    answer, from the configuration spec's "Saving": each form has its own Save, a deed
    happens when pressed, nothing is pending for the area as a whole, so the top control
    only leaves and reads "Close".)
  - Filaments and Profiles as two sections is strange: a filament has few values, and
    Profiles is grouped by filament. Either show a filament's profiles in the filament's
    own context, or, since filaments are few, make each filament a top-level section with
    the list of sections dynamic.
  - Concept B does not set the configuration header off from the "PenguinSlicer" title, so
    the separate mode is less obvious. The interface is modal: the user must know they are
    in the special mode, that it is a place they went to do work, and that they can go
    back to normal operation at any point.
  - Concept A has promise: the dropdown at the narrow width and the list on the left at the
    wider width are liked. Asked to see A at the wide width in more states, and a task
    (adding a printer connector) in A.
  Drawn in `docs/mockups/before-other-groups/navigation-concept-a.html`: each filament a
  section, a dark band with Close always at its right, a task named as an item is. The
  owner's reaction is awaited.
- **On concept A in more states (owner):**
  - **Design target: fewer than 10 filaments, most commonly fewer than 5.**
  - **The way back from a printer or a profile (a lone "‹" before the title) is too
    subtle;** users will not discover it.
  - **Save and Revert on a profile are clear, but the printer's screen is inconsistent
    with it** (buttons that act at once, no Save).
  - **A profile's screen must say which filament it belongs to, on the form itself,** even
    though the list on the left says it too: users will not carry that from the list to the
    form, and two filaments may each have a profile of the same name ("Structural").
  - **Liked: the filaments in the menu, and the darker blue.**
  - **Asked to see "Add a nozzle" and "Change the access code",** since each is another
    level of depth.
  (Agent's reading, drawn in the same file: the way back is a bordered button that names
  where it goes; every item's title has a line under it saying what it is and what it
  belongs to; every item's screen is one form with Save and Revert at its foot and Remove
  at the right, the printer's included; a nozzle is added and the access code changed in
  place on the printer's form, so nothing opens below an item. The last two differ from the
  configuration spec, where the printers' screen has no Save.)
- **Go (owner): "Let's go with what you have designed here"**, the third drawing of
  concept A, and update the prototype to show it all together. Everything in this section
  is applied to the mockup by [the third round's brief](mockup-round-3-brief.md). The specs
  are still not changed.

## 10. On the third mockup (owner, Wed 2026-12-16 evening; collected, not yet applied)

Held until the owner says to act.

- **Moving a printer connector to another computer** must not mean setting up its printers
  again: a new pairing code, the same network, the same printers. (Agent's note: the
  printers' serial numbers, addresses and access codes live only in the printer
  connector's settings file, so either that file moves with it, or the page offers
  "Replace this printer connector" and the printers are handed to the new one; the second
  needs the old one's values to reach the new one, which is a design question.)
- **A printer's edit screen shows the access code, the IP address and the serial number,**
  fetched by a message to the printer connector, which is always connected. (Agent's note:
  this relaxes two earlier rules of the owner's, section 6: only the last four characters
  of a serial on the page, and never an IP address on the page. The values would pass
  through the server without being kept. To confirm with the owner before applying.)
- **Asked: where does each printer's list of nozzle options come from; is it Orca's
  information?**
- **The arrows on the dropdowns are too small and too narrow.**
- **A filament has no colour and no "place in the Filament menu":** filaments are listed
  alphabetically.
- **"Kept nozzle" is not understood.**
- **A profile's screen must lead to an advanced configuration screen where the profile
  itself is edited:** presumably a variation of the wizard's advanced settings with a
  different bar at the top; it may replace the whole screen, since it needs the left side
  for its own groups of settings.
- **History: download any entry to a local file, and upload a file to put the settings
  back to a version saved locally,** as protection against another user's changes.
- **Remove "Uploaded files" from configuration.** It matters only when uploading STL files
  outside Onshape. Leave it as built: a sticky checkbox on that one screen.
- **The Settings step needs to choose the printer and the nozzle.** The user knows which
  nozzles exist (0.2 or 0.6, High Flow or standard) and wants to pick one, and also to see
  what is on the printer now, since often the fitted nozzle is simply what to use. Order:
  material, nozzle, then the profile, then any advanced changes. The Send step also shows
  what is on the printer, and makes it easy to swap the nozzle and then print with the one
  chosen earlier. The Layout and Preview steps show the chosen printer and nozzle.
- **Unsettled (owner): how profiles interact with nozzles.** Worry about combinatorics:
  three printer models, each with two or three nozzles, times filaments, must not leave a
  user maintaining dozens of profiles. Orca must have an answer; how it works is to be
  found out.
- **Confirmed (owner): the whole serial number, the IP address and the access code show
  only on the one printer's edit screen,** fetched from its printer connector when that
  screen is opened. No other screen shows them; elsewhere the rules of section 6 stand
  (the last four characters of the serial, no IP address). They are still not kept on the
  server.
- **Asked (owner): put any questions, then make a new cut of the mockup.** The owner likes
  iterating on the mockup because it firms up what is being built.
- **Answered (owner, to four questions put by the agent):**
  - **A profile is not tied to a nozzle.** It is a filament plus its changes and a quality
    in words; it works on every printer type and nozzle. PenguinSlicer takes Orca's print
    settings for the printer and nozzle chosen at the Settings step and applies the changes.
    No per-nozzle exceptions.
  - **Moving a printer connector: copy its file.** No new screen; the guide says to copy
    the printer connector's settings file to the new computer and pair again.
  - **Nozzles have no names.** Only size and flow, which the printer reports and
    PenguinSlicer can check.
  - **At Send with a different nozzle fitted: wait for the swap.** Send is off with one
    line saying which nozzle to fit, turns on by itself when the printer reports it, and a
    second choice slices for the fitted nozzle instead.
- **What Orca does** is in
  [the brief on Orca's presets and nozzles](orca-presets-and-nozzles-brief.md): one printer
  profile a model and nozzle size; process and filament profiles list the printer profiles
  they fit; High Flow is a second value in the same profile, not a profile of its own; a
  user's preset stores differences from its parent. Orca itself does not remove the
  combinatorics.
- **Asked (owner): could a two-nozzle printer be used on one nozzle only?** An H2D would be
  treated as a single-nozzle printer and only its first nozzle used. Is it possible to
  extend the system to do that? (To be answered from the specs' earlier reasons for
  leaving two-nozzle printers out and from Orca's H2D profiles; not part of the fourth
  mockup.)
  The owner added: the one nozzle used might be the right nozzle rather than the first.
- **Decided (owner): add "one nozzle of a two-nozzle printer" to the backlog when the
  feedback is applied to the documents.** It replaces the backlog's entry on two-nozzle
  printers: an H2D treated as a single-nozzle printer on its right nozzle (the printer's
  main one, not the first in Orca's numbering), with what
  [the brief](one-nozzle-of-two-brief.md) found and what only a real H2D can show.

## 11. On the fourth mockup (owner, from Wed 2026-12-16 late evening; collected, not yet applied)

Accumulated until the owner says to update.

- **The chosen printer and nozzle go at the top of the step, in one consistent place beside
  the filament and the profile** (the line "PA6-CF · Structural" under "5 parts, 16
  instances"), not under the Layout view. (Agent's reading: one summary at the top of every
  step from Settings on, holding the filament, the profile, the printer and the nozzle in
  the same order and place; the line under the Layout view keeps only the sizes.)
- **Confirmed (owner): the filament, profile, printer and nozzle line is on the Preview and
  slicing screens as well,** in the same place.
- **"This is looking solid" (owner). Go:** ask what is needed, then change the specs to
  align with the mockup, then two rounds of review before the owner reviews the specs
  again. Writing and review stay on the owner's role: product manager, UI designer,
  engineering manager and tech lead.
- **Answered (owner, to three questions put by the agent):**
  - **Orca's named print settings are not something a user picks anywhere.** A profile has
    a quality in words; PenguinSlicer maps it to Orca's print settings for the printer type
    and nozzle size and shows which it took; everything else is a change in advanced
    settings. The catalog spec's choice about which process profiles are offered is dropped.
  - **A printer's whole serial number, IP address and access code are fetched and shown
    when its screen opens,** with no extra press.
  - **"Put back from a file" takes any PenguinSlicer configuration file,** another Onshape
    group's included; the question names the Onshape group and time it came from. Printers
    are never in the file.

(Agent's decisions where the owner and the mockup are silent, each stated in the specs for
the owner to overrule: a task asks before leaving once something was typed; a printer's
list of nozzles starts with the one it reports, and the fitted one is always offered; the
nozzle preselected at the Settings step is the fitted one each time a printer is chosen;
the three fetched values are never kept or written to the log or Sentry, only who asked and
when; a configuration saved before this work is converted when first read, with no way
back, as the owner decided for early development; the mockup at its fourth round is the
reference for the look of the new screens, as the print wizard mockup is for the wizard.)
- **Approved (owner): the agent's six decisions above "look fine".** They are the owner's
  decisions now, not open ones.
- **Decided (owner), on the editor's open points:**
  - **No quotation marks around a printer connector's name in the UI,** on any screen.
  - **The quality tables are checked during the build.** The interactions between printers,
    nozzles, filaments and profiles will likely be revised with experience of using the
    system, so the specs need not prove them now.
  - **Download should work inside Onshape,** since sliced files are downloaded there
    already. Upload must be tested during the build; the owner knows no reason it would
    not work.

## 12. Go for building (owner, Thu 2026-12-17 about 00:30 PT)

- **Once the specs are complete (the two review rounds done), implement and ship all of
  it,** without waiting for the owner to read the specs again. Use sub-agents and
  workflows as appropriate, with the usual rule for models (not Fable for implementation
  work). The owner is away overnight; work through the night.

## 13. Whole serial numbers and IP addresses in the log bucket (owner, Sat 2026-12-19 about 22:55 PT)

- **The question**, raised by [the review of stage 2](reviews/stage-2-whole-build-review.md#the-owners-rules):
  may the log bucket keep the printer's own messages whole, with a whole serial number or IP
  address inside them, as the several printers design says, or must no line in the log hold
  either?
- **Decided (owner): "for calibration runs that is ok".** The log bucket keeps the printer's
  own messages whole, and the printer connector's lines about reaching a printer with the IP
  address tried, for calibration runs, which need the messages as the printer sent them; the
  log bucket is PenguinSlicer's own, deleted under its control.
- **What follows.** The rule is stated in [the architecture's security](../../architecture.md),
  [the several printers design's "What is kept where"](../../specs/2026-12-15-several-printers-design.md#what-is-kept-where-and-who-can-see-it)
  and [the front server's details, "The log"](../../../front/README-details.md#the-log). Everything
  else stands: the access code is in no message passed on; nothing whole reaches Sentry, the
  state bucket, a page's line or the printed output; and every line of PenguinSlicer's own
  carries at most a serial number's last four characters, so the printer connector's
  `printer_certificate` line, which is not a printer's message, reduces a serial number in the
  certificate's issuer to its last four characters (the review's F8, fixed in stage 2).
