# Before other groups use PenguinSlicer: what is left

Written Tue 2026-12-15, Pacific time, from a reading of the plan, the specs, the review
guides, the build records and the code. It lists what stands between PenguinSlicer as it
runs for its first group and PenguinSlicer used by other groups: the four features asked
for, what the records leave open, the testing still owed, and the choices that are the
owner's before the specs are written. It gives no order of work and no time estimates.

The evidence is in five briefs, each item there with its file and heading:
[printer delivery](../orchestration/before-other-teams/printer-brief.md),
[slicing, the wizard and profiles](../orchestration/before-other-teams/slicing-brief.md),
[hosting, Onshape and groups](../orchestration/before-other-teams/hosting-brief.md),
[the code behind the four features](../orchestration/before-other-teams/code-brief.md) and
[Sentry in the statbotics mirror](../orchestration/before-other-teams/sentry-brief.md).

## Short answer

- **Nothing in the service stops a second group signing in, and it would get the first
  group's setup;** whether a person outside the owner's Onshape account can approve the
  Onshape app has never been seen. Anyone with an Onshape account may sign in; a group is
  an Onshape company or classroom. Every group gets the built-in default configuration:
  the Bambu Lab H2S with the 0.6 mm High Flow nozzle and three filaments. No screen
  changes it. Every plate is sliced for that nozzle and a send is refused for a nozzle the
  plate was not sliced for, so a printer with any other nozzle is refused every send.
- **What is left is five designs, each its own spec.** The four features asked for are
  three of them: several printers on one printer connector and a printer connector that
  only pairs are one; the wider profile catalog and a profile saved from advanced settings
  are two more. Those two rest on a fourth that does not exist yet: editing a group's
  configuration, and who may. The fifth is errors to Sentry.
- **Other printer models are the largest unknown.** Slicing for them is a matter of the
  profile catalog. Sending to them is not: printer delivery reads the H2S only, every
  other model's behaviour is believed from sources and never seen, and some models'
  firmware needs signed commands the printer connector cannot make.
- **Until the Onshape app is public,** calls to Onshape count against a yearly allowance
  of 2,500 (257 used on Sun 2026-12-06 08:22 PT); which calls count is not yet known.
- **Much that is built has never met the real printer or real Onshape:** at the printer, a
  printer that cannot be connected to, the last print's ending, most AMS cases, the G-Flex
  PETG and PETG profiles as prints; in Onshape, a second person's account and clicks in
  very complicated assemblies.
- **Nobody is told when the service fails.** There is no monitor, no way for a user to
  reach the people who run the service, and the regular look for errors had never been
  run before Tue 2026-12-15. The owner's direction of that day is to move errors to
  Sentry.
- **Five choices are the owner's before the specs can be written;** they are in
  [The owner's choices](#the-owners-choices).

## The four features asked for

### Several printers on one printer connector, and a printer connector that only pairs

A printer connector that only pairs is one whose only step at its own computer is
pairing: every printer's address, serial number and access code is then entered on the
page. Asked for as two features; they are one design, and the plan already holds three
backlog entries for it:
[More than one printer for a group](penguin-slicer-plan.md#known-future-work),
[One printer connector serving several printers, each added and changed from the page](penguin-slicer-plan.md#known-future-work)
and
[Several printers for a group, some reachable only some of the time](penguin-slicer-plan.md#known-future-work).

Today a group has one printer, one printer connector and one paired-printer record; a
second pairing is refused. The printer connector keeps one printer's address, serial number
and access code in its settings file, typed at its own computer by its `pair` command. The
relay keeps everything about a printer by group and connector; the page holds one printer's
status, and a send names no printer. The page can already change the access code and the IP
address of the paired printer, and those values pass through the relay's memory to the
printer connector without being stored on the server: that route is the start of setup on
the web.

What the design must settle: how a printer is named and chosen on the Send step and in the
printer-status icon; how a printer is added from the page before it has ever connected (its
serial number, address and access code, or a list the printer connector found on its
network); whether the access code still never rests on the server; several printer
connectors for one group (printers at different places) as well as several printers on one;
what a plate sliced for one printer means for another; what a printer connector of today
does against the new relay, since both versions run at once during a deploy; and one
delivery job, one print stop and one last ending for each printer where there is one for
each group now.

### More printers, nozzles and filaments, from the profiles Orca ships

The profile catalog holds the four H2S printer profiles, each forced to its High Flow
nozzle, 137 filament profiles and 16 process profiles. The pinned Orca 2.4.2 ships, for
Bambu Lab, 48 printer profiles (12 models, four nozzles each), 198 process profiles and
1,997 filament profiles. The script that builds the catalog takes the H2S alone and leaves
out 27 filaments that have no High Flow form.

What the design must settle:

- **The catalog's reach:** which models, both nozzle kinds (standard and High Flow) and
  the build plate, with the table of settings growing with it: the part holding each
  process profile's values is 366 kB today for 16 process profiles, and its size for a
  wider catalog is not measured.
- **What is enabled, and by whom:** see the owner's choices.
- **Editing a group's configuration.** The configuration names one printer; the route that
  saves one exists and no screen uses it. Choosing a printer, a nozzle and filaments for a
  group needs the backlog entry
  [Edit screens for the configuration](penguin-slicer-plan.md#known-future-work).
- **Orca 2.5.x** ([Taking Orca 2.5.x](penguin-slicer-plan.md#known-future-work)). It packs
  the Bambu Lab profiles in a file the catalog script cannot read, so the pin is 2.4.2.
  Orca's release notes say 2.5 keeps standard and High Flow speeds apart; that is not
  verified here. A wider catalog built on 2.4.2 is rebuilt when 2.5 is taken.
- **A configuration that names a profile the catalog has lost.** Nothing notices today; a
  catalog whose entries can be disabled makes that case ordinary.
- **Sending to another model.** See the owner's choices.

### Saving advanced settings as a new profile

The backlog entry is
[Profiles made and edited from advanced settings, and advanced settings turned off for some users](penguin-slicer-plan.md#known-future-work).
Advanced settings change process settings only (334 of them), for one plate, kept in the
browser until 12 hours after the plate was last used and cleared when the filament or the profile changes. A profile in a
group's configuration is already a name, three Orca profile names and a list of replaced
process settings, so a saved profile fits the configuration as it is. A filament's own
settings (temperature, fan, flow limit) cannot be replaced by a configuration; G-Flex PETG
needed an own filament profile, which is a file in the repository shipped with a release.

What the design must settle: what a saved profile holds and who may save one into the
group's configuration (both among the owner's choices), two people saving at once (the route already
refuses the second), a name that is taken, and a saved profile whose parent the catalog
later loses.

## What the records leave open

Each line says what a group other than the first meets today.

### Signing in, groups and the Onshape app

- **The Onshape app outside the owner's account: never seen.** No record shows a second
  person's Onshape account approving it, or says whether another company must subscribe to
  see the panel.
- **The yearly allowance of 2,500 calls** holds until the app is public. A sign-in spends
  2 calls and a first click in an element 4 or 5. Publishing asks for five active testers
  and a developer agreement; Onshape's API agreement has never been read.
- **Every user of a group is an administrator;** any of them may unpair the printer,
  change its access code or send a print with nobody at the printer
  ([Permissions inside a group](penguin-slicer-plan.md#known-future-work); see the owner's
  choice [Who may edit a group's configuration](#5-who-may-edit-a-groups-configuration)).
- **A user removed from an Onshape company keeps the group until that user next signs
  in:** the service reads a user's companies and classrooms at sign-in, and reads them
  daily only once the app is public.
- **Chrome only.** Safari is refused with a page; whether Edge was ever tested is recorded
  both ways.

### Printers that are not the first group's H2S

- **Any nozzle but the 0.6 mm High Flow is refused every send,** because no plate can be
  sliced for another; slicing for the nozzle fitted is the whole change
  ([Nozzle options, and a test with each of the owner's nozzles](penguin-slicer-plan.md#known-future-work)).
- **The printer must be in LAN Only Mode with Developer Mode on,** which costs its owner
  Bambu Lab's cloud and telephone app. That the H2S refuses a start otherwise is believed,
  not shown, and no document says what other models need.
- **Other models**
  ([Other Bambu Lab models](penguin-slicer-plan.md#known-future-work)): reports that carry
  only what changed (P1, A1) are not merged; the idle stage, the storage folders, the
  loaded-source fields and the AMS kinds differ; some firmware needs signed commands. All
  of it is believed. A printer at another group is the first chance at a calibration run.
- **The printer connector on another person's computer**
  ([The guide page for the printer connector, tried on each system](penguin-slicer-plan.md#known-future-work),
  [A connector that installs itself to start at boot](penguin-slicer-plan.md#known-future-work)):
  the guide's commands on Windows, the starts at sign-in and the macOS network permission
  are untried; nothing stops two copies running at once; it does not start at boot.
- **One filament in a sliced file, one build plate (Textured PEI), no check that the plate
  is clear, no label of a group's own for a spool**
  ([The build plate a slice is for](penguin-slicer-plan.md#known-future-work),
  [Whether the plate is clear when a print starts](penguin-slicer-plan.md#known-future-work),
  [A group's own label for a filament source](penguin-slicer-plan.md#known-future-work)).

### Security and what is kept

- **The slice service has no sign-in** and shares Railway's private network with four
  services that are not PenguinSlicer's. The hosting design recommends a shared secret
  between the front server and the slice service before users outside FRC Team 6238.
- **Configurations and paired-printer records have no second copy.**
- **The log keeps users' names, part names and printer serial numbers for 90 days,** and
  whole answers from Onshape with document and company names; removing one user's lines is
  not designed. The plan says the Onshape answers are cut back at the latest when the app
  is made public
  ([Cutting back what the log keeps of Onshape's answers](penguin-slicer-plan.md#known-future-work)).
- **Terms never examined:** Onshape's API agreement on storing exported geometry, what
  the AGPL asks of a service that runs Orca for others, and Bambu Lab's terms.

### Capacity

- **One slice at a time and four waiting, for every group together;** one user can hold
  all five places. The backlog entry
  [A pool of slice service processes, sized by how busy slicing is](penguin-slicer-plan.md#known-future-work)
  takes its figures from the log's report of slicing.
- **No plate between 2,600 MB and the 6,000 MB memory ceiling has been sliced at Railway.**
- **About fifty idle printer connectors** fit the front server's threads before the held
  wait needs an asynchronous server
  ([An asynchronous server for the held wait](penguin-slicer-plan.md#known-future-work)).

### Errors and running the service

- **No monitor and no alert.** The owner learns that the service is down from a user.
- **A user has no way to reach the people who run the service:** the product's sentence
  for a failure of the service calls them "the PenguinSlicer team" and gives no address.
- **Nothing starts a deploy;** it waits for the owner's talk with the co-lead who owns the
  Railway project ([What starts a deploy](penguin-slicer-plan.md#known-future-work)).
- **The regular look for errors** was first run on Tue 2026-12-15 and found no fault of
  the service in the seven days before it, though the week says nothing yet about
  capacity ([its ledger](../error-looks.md)).
- **Sentry.** The owner's direction of Tue 2026-12-15: PenguinSlicer's errors move to
  Sentry, so that no error system of PenguinSlicer's own is maintained, following the
  statbotics mirror, where Sentry is designed (merged Mon 2026-12-14) and not yet built.
  The patterns there: Sentry's free plan, one project for the server side and one for the
  pages, the DSN (the address Sentry gives a project for sending to it) a plain setting and
  one secret token, the release named by its commit, a standing failure sent once, one
  uptime monitor calling the service's own check, a fake sender in tests, and all of
  Sentry's configuration made by one repeatable command. It needs its own design here:
  what of today's log, its reader and its reports stays. Backlog entries:
  [Errors to Sentry](penguin-slicer-plan.md#known-future-work) and
  [The regular look for errors, run by itself](penguin-slicer-plan.md#known-future-work).

## Testing still owed

- **At the H2S** ([the session's checklist](../guides/session-at-the-h2s.md)): a print
  that fails by itself; a stop from the page while the printer prepares or waits; every
  AMS case but a print from the first slot; every case of a printer that cannot be
  connected to and of the last print's ending, both built against fakes only; a send
  refused for the nozzle; the first prints of G-Flex PETG and of the four PETG profiles.
- **In real Onshape:** a second person's account; clicks in very complicated assemblies;
  the fixes after the second use; which calls count against the allowance
  ([A test routine for clicks in very complicated assemblies](penguin-slicer-plan.md#known-future-work),
  [The fixes after the second use, seen in real Onshape](penguin-slicer-plan.md#known-future-work),
  [Which calls Onshape counts against the yearly allowance](penguin-slicer-plan.md#known-future-work)).
- **Old and new together:** the tests that run the previous release's page and slice
  service against the new front server were to start "with the second release". Releases
  have followed one another since Sat 2026-12-05 and the tests are not built. Every design
  above changes a shape that an older page or printer connector still speaks.
- **Two faults recorded and never closed:** a page refreshed during a print once sent an
  empty plate and did not return to the print card; the first printer status after a
  delivery job's deadline names the ended job as current.
- **Measurements never made:** Chrome on a Mac, the 3D views with a graphics card, the
  front server's memory at its stated load, a real month's bill.
- **Pictures:** two of the commands that draw the wizard's screens beside the mockup's fail
  before they finish, so those screens have no current pictures; the cause is not found.

## Documents that disagree with what happened

The plan's phase 4 text, the architecture and the component table in `CLAUDE.md` say the
panel is "not yet used in real Onshape"; the plan's "Where things stand" and the panel's
setup guide record its first use on Sun 2026-12-06. Printer delivery's guide and the
pairing guide say the printer connector never ran on Windows and nothing is hosted; the
record of Sat 2026-12-05 shows a Windows printer connector printing through the hosted
service. The slice service's guide says the hosted figures are still to be measured. These
are corrected with the first spec's pull request.

## The owner's choices

Each is needed before a spec can be written. None is made here.

### 1. Who enables catalog entries

**What it is.** The request reads "an admin UI to enable/disable configs shipped with
PenguinSlicer". Two readings lead to different designs.

**Today.** There is no role above a group. An administrator is every user of a group, and
the people who run the service act only through the repository, the buckets and the deploy.

| Reading | What it needs | What a user sees |
|---|---|---|
| The people who run the service enable entries for everyone | A new kind of person the service knows (a list of Onshape users in a setting is the smallest form), one page, one list kept for the service | Every group chooses its printer and filaments from one vetted list |
| Each group's administrators enable entries for their group | The configuration's edit screens, with the whole catalog to choose from; no new role | A group sees only what its own administrators chose; an untried profile is one click away for anyone in the group |
| Both: the service's list bounds what a group may choose | Both of the above | As the first, with a group's own narrower choice |
| Both, the service's list being a file in the repository | The configuration's edit screens; no new role and no page for the people who run the service; a change to the list is a pull request and a deploy | As the row above |

**Recommendation.** The fourth row, with a page for the people who run the service only
when changing the file by pull request proves too slow. Every row but the first needs the
configuration's edit screens.

**Not known.** How many of Orca's 1,997 Bambu Lab filament profiles are worth offering;
many are one filament repeated for each printer and nozzle.

### 2. Whether a printer model is offered before PenguinSlicer has sent to one

**What it is.** A model can be added to the catalog, so a group can slice for it and
download the file, long before printer delivery is known to work on it.

**Today.** Printer delivery supports the H2S only. The pair command warns, without
refusing, when it learns from the printer's announcement that the model is another; for a
typed address it cannot warn. A user of an unsupported printer would see sends refused
because its state is not understood, or prints reported wrongly; nothing refuses a send to another model. Printer delivery's
readings of a printer's messages are tables, each row marked
believed until a calibration run on that model shows it, and no other model is at hand.

| Option | Cost | What a user with another model sees |
|---|---|---|
| Offer a model for slicing and download only until a calibration run on it | The catalog work alone; a rule that Send is off for a model not yet seen | Slices and downloads; Send says the model is not yet supported |
| Offer sending on every model in the catalog, believed | The merging of reports and the per-model tables built from sources, with nothing to test them against | Send may work, may be refused for a state not understood, or may report a print wrongly |
| As the first, and a group whose printer is not yet seen may run its printer connector so that its messages reach the log | The first option, and a pairing that records without sending | As the first; that group's printer becomes the calibration run for its model |

**Recommendation.** The third: it turns each new group's printer into the evidence the
tables need, and promises nothing that has not been seen.

**Not known.** Which models the first other groups own; whether a model whose firmware
needs signed commands can be driven at all in LAN Only Mode.

### 3. What a saved profile holds

**What it is.** The request reads "saving the result of the advanced settings on the
filaments to a new profile".

**Today.** Advanced settings hold process settings only, no filament setting. A profile
in a group's configuration is a name, three Orca profile names and a list of replaced
process settings. A filament's own settings change only through an own filament profile,
a file in the repository shipped with a release.

| Option | Cost | What a user sees |
|---|---|---|
| Process settings only | Small: the configuration already holds such a profile; it needs the save, the name and the edit screens | "Save as profile" keeps infill, walls, speeds and the like under a name for the group; temperature, fan and flow stay the filament's |
| Filament settings too | A group's own filament profiles, kept as the group's data and built by the slice service at slice time, where today an own filament profile is a repository file built into a release; filament settings added to the table of settings and to advanced settings | A group can make "our PETG, cooler fan" without a release |

**Recommendation.** Process settings first, as its own spec; filament settings as a second
design once a group asks, because it changes what the profile catalog is.

**Not known.** Whether the experiment of the backlog entry
[Cooling for stronger PETG layers](penguin-slicer-plan.md#known-future-work) shows a gain
that would make a group want a filament's settings changed.

### 4. The catalog on Orca 2.4.2, or Orca 2.5.x first

**What it is.** The wider profile catalog is built from the Orca version the slice service
is pinned to, and the next Orca version packs its profiles differently.

**Today.** The pin is 2.4.2. An attempt at 2.5.1 stopped because the catalog script
cannot read the packed profile file; the size of that work is unknown until the format is
examined. On 2.4.2, five of the sixteen process profiles slice at the standard nozzle's
speeds on a High Flow nozzle (an outer wall at 120 mm/s where the profile asks 500).

| Option | Cost | Consequence |
|---|---|---|
| Widen the catalog on 2.4.2 | The catalog work now; done again in part when 2.5 is taken | High Flow nozzles slice at standard speeds for five process profiles, as today |
| Take 2.5.x first | An examination of the packed file, of unknown size, before any catalog work | Standard and High Flow kept apart, as Orca's release notes say (not verified here); newer models' profiles |
| Examine the packed file first, then choose between the two above | A bounded piece of research before either | Nothing changes for a user until the choice that follows |

**Recommendation.** The third: a selection rule written for one format is cheap to carry
to the other only if the two hold the same things, and the examination says whether they
do.

**Not known.** The packed file's format; whether Orca 2.5 prints at the High Flow nozzle's
speeds.

### 5. Who may edit a group's configuration

**What it is.** The edit screens for a group's configuration, and saving a profile from
advanced settings into it, need a rule for who may use them. The plan's backlog entry
[Profiles made and edited from advanced settings, and advanced settings turned off for some users](penguin-slicer-plan.md#known-future-work)
also asks for advanced settings hidden from some users, which needs users who are not
administrators.

**Today.** Every user of a group is an administrator: any of them may edit its
configuration, pair its printer and send a print. There is no role above a group. The
backlog entry [Permissions inside a group](penguin-slicer-plan.md#known-future-work) says
limits are added if a group needs them.

| Option | Cost | What a user sees |
|---|---|---|
| Every user of a group, as today | The least: no new role | Any user of the group may change its printer, filaments and profiles |
| The first user of a group who claims it, and those that user names | A claim, a list of administrators kept for each group, and a screen to name them | Only the named users change the configuration; the others slice with it |
| Administrators named by the people who run the service | A list kept for the service, changed by the people who run the service on a group's request | As the second, with a group asking the people who run the service for each change of administrator |

**Recommendation.** Every user of a group, as today, for the first spec, with a saved
record of who changed what; roles added when a group asks, as the backlog entry
"Permissions inside a group" says. This leaves advanced settings turned off for some
users unbuilt.

**Not known.** Whether the first other groups want limits inside a group, and which.

## The specs proposed

One spec for each of the five designs, each written, reviewed and approved alone. The list
is in no order:

- **Several printers: added, named and chosen on the page.** The two printer connector
  features and the three backlog entries.
- **Editing a group's configuration, and who may.** The edit screens, who may use them
  (the owner's choice [Who may edit a group's configuration](#5-who-may-edit-a-groups-configuration)).
  The wider profile catalog and a profile
  saved from advanced settings rest on it.
- **The wider profile catalog.** Models, nozzles, filaments, what is enabled, Send for a
  model not yet seen, and a configuration that names a profile the catalog has lost.
- **A profile saved from advanced settings.**
- **Errors to Sentry.** With it, the monitor and alert the service lacks.

Outside the specs, as work of their own: every item above that links a backlog entry,
among them [Making the Onshape app public](penguin-slicer-plan.md#known-future-work) and
sending to other printer models
([Other Bambu Lab models](penguin-slicer-plan.md#known-future-work)), which no spec here
builds beyond the rule for a model not yet seen; and the following, which have no backlog
entry yet:

- **A first use of the Onshape app by a person outside the owner's Onshape account.**
- **The shared secret between the front server and the slice service:** the hosting
  design's recommendation, built before users outside FRC Team 6238.
- **A second copy of the state:** configurations and paired-printer records copied
  somewhere a loss of the state bucket does not reach.
- **The tests of old and new together:** the previous release's page and slice service run
  against the new front server.
- **The session at the H2S:** the cases its checklist lists.
- **A way for a user to reach the people who run the service:** an address in the
  product's sentence for a failure of the service.
- **Removing one user's lines from the log:** a design for taking out one user's names
  from 90 days of log.
- **The terms never examined:** a reading of Onshape's API agreement, the AGPL and Bambu
  Lab's terms against what the service does.
- **A plate near the memory ceiling:** a plate between 2,600 MB and 6,000 MB sliced at
  Railway.
- **One user holding every place in the slice queue:** a limit on one user's slice jobs,
  which needs design.
- **More than one filament in a sliced file:** a design of its own.
- **Browsers other than Chrome:** what Edge and Safari need, tried in each.
- **The two faults never closed:** each reproduced and fixed.
- **The measurements never made:** Chrome on a Mac, the 3D views with a graphics card,
  the front server's memory at its stated load, a real month's bill.
- **The two broken picture commands:** their cause found and the pictures drawn.
- **The documents that disagree with what happened:** corrected with the first spec's
  pull request.
