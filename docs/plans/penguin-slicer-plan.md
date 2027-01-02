# PenguinSlicer: the plan

Written Tue 2026-11-24, Pacific time, from the owner's plan of attack of that evening, and
revised Thu 2026-11-26, to bring it into line with the approved hosted architecture, and
Fri 2026-11-27, with the owner's decisions of that day, Sat 2026-11-28, to the state
at the end of phase 2's building, and Sun 2026-11-29, to the state after phase 5's
building against the simulated printer. It says what PenguinSlicer is,
where each component stands, and the five phases of work that come next, in the owner's
order. It is kept to the present state: when something is decided, the text says the
result. It gives no time estimates. Where something is open, it says so.

## Short answer

- **PenguinSlicer** (https://github.com/6238/PenguinSlicer, public, MIT) takes parts, lays
  them out on a printer's plate, slices them with Orca on a server and sends the sliced
  file to the printer. It holds five components, each its own project, which depend only
  on the shapes in [contracts/](../../contracts/README.md), but for the front server, which
  runs printer delivery's relay in its own process as
  [the relay and its caller](../../contracts/relay-caller.md) says.
- **Built and tested:** the slice service (built and tested for one slice service process)
  and printer delivery (tested against the simulated printer, and first used at the real
  H2S on Sat 2026-12-05, below). **Built for phase 2, reviewed by the owner on Wed 2026-12-02, and the review's
feedback built ([its guide](../phase-2-feedback-review-guide.md)):** the wizard, all five steps,
  and the front server, with the slice service extended for them and the joined suite
  walking the phase's whole path in a browser over the two servers; only the tests that
  run a previous release's page and slice service against the new front server wait, for
  a second release. Whether phase 2 is done is the owner's to say. **Built for phase 5
  and first used at the H2S on Sat 2026-12-05:** the front server running the
  relay, the wizard's printer-status icon, pairing, Send and print card, with the real
  connector on another computer; three real prints were sent, one left to finish, one
  stopped at the printer and one stopped from the page
  ([the record](../orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md),
  which lists what is still unseen: a print that fails by itself, a stop while the printer
  prepares or waits for a person, an AMS). Whether phase 5 is done is the owner's to say.
  **Built for phase 4 and first used in real Onshape on Sun 2026-12-06:** the Onshape
  integration, with the wizard's home in Onshape's right panel and the front server's half,
  joined on one machine against a fake Onshape and then used by the owner in real Onshape
  ([Where things stand](#where-things-stand)); every behaviour of Onshape it rests on that
  the first uses did not show is still believed and recorded at its first use. Adding the
  panel to the Onshape app and trying it is [the owner's guide](../guides/onshape-panel-setup.md).
  **Built for stage 1 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md)
  on Thu 2026-12-17:** the configuration stored as an Onshape group's differences from the
  built-in default, profiles that slice by their Layers, the profile catalog of every
  single-nozzle Bambu Lab printer type, and a profile's filament changes, under the screens;
  shipped the same day. **Built for its stage 2 on Thu 2026-12-17 and shipped Sat
  2026-12-19:** several printers on several printer connectors, set up from the
  configuration area's Printers section, the printer and nozzle chosen on the Settings step
  and changed at the Send step, and sending to other Bambu Lab models as believed models,
  against fakes and the simulated printer. **Built for its stage 3 on Sun 2026-12-20 and shipped
  that day:** the configuration area's filaments with their profiles, Add a filament from the
  catalog, a profile's screen with its own advanced settings, the History with Download and Put
  back, advanced settings' Filament tab and Save as profile, and a sliced plate kept when the
  configuration changes under it. **Built for [the user documentation](2026-12-21-documentation-plan.md)
  on Mon 2026-12-21, shipped that day:** the public documentation site at `/docs`, seven how-to
  pages and seventeen reference pages with pictures of the wizard taken by a command, a help icon
  and help overlay on every screen of the wizard, the old guide pages' addresses redirected,
  and the documentation check holding the pages to the product. **Built for
  [Prusa printers](../specs/2026-12-29-prusa-printers-design.md) on Tue 2026-12-29, shipped that day:** a
  Prusa MK3S+ that runs PrusaLink, added, sliced for in PETG, sent to, followed and stopped as a Bambu
  Lab printer is, joined against a simulated PrusaLink; no real Prusa met; and, the same day, seven
  more models ([their design](../specs/2026-12-29-prusa-filaments-and-models-models.md)). The wizard's mockup,
  version 8, which the owner accepted as the last version on Thu 2026-11-26, is kept as the
  reference for how the wizard looks.
- **How the components fit together when hosted is designed** and approved by the owner
  (Thu 2026-11-26): it is in [the architecture](../architecture.md). Each component's guide
  says what that design asks of it and what of that is built.
- **The phases, in the owner's order:** (1) the wizard's guide, which is written; (2) the
  wizard and the front server outside Onshape, on one machine, with the slice service,
  ending in a downloaded sliced file; (3) the same hosted on Railway, with Onshape
  sign-in; (4) the wizard inside Onshape, with the Onshape integration; (5) the real
  printer, with connector telemetry.
- **Phase 2 is built from the four guides, their details files and the contracts,**
  which are written in full. It opens with the two trials the wizard's guide names. Each
  later phase that builds something starts with a design spec agreed with the owner, for
  what the guides do not yet settle, unless the owner directs otherwise: phase 5 is built
  without one, from the contracts for the printer, on the owner's direction of Sat
  2026-11-28.

## The documents

| Document | Read after | Explains |
|---|---|---|
| This plan | Nothing | What PenguinSlicer is, its terms, the standing requirements, where each component stands, and the phases |
| [The architecture](../architecture.md) | This plan | The hosted design's terms, what runs where when hosted, where each piece of state lives, restarts and deploys, security, the log, what is still to be confirmed, and what is undecided across components |
| A component's guide: [slice](../../slice/README.md), [delivery](../../delivery/README.md), [wizard](../../wizard/README.md), [front](../../front/README.md), [onshape](../../onshape/README.md) | This plan | For the person who decides: what the component must do and why, how it does the hard parts, its limits and its security, what is built and what is to be built, and, in its last part, what is undecided or unmeasured |
| A component's details file: [slice](../../slice/README-details.md), [delivery](../../delivery/README-details.md), [wizard](../../wizard/README-details.md), [front](../../front/README-details.md), [onshape](../../onshape/README-details.md) | Its guide | For the builder: everything someone building or changing the component needs, with the code-level names, every figure, rule, error code and required test |
| [contracts/](../../contracts/README.md) | This plan | The list of the contracts and the rules every contract follows |
| [The part set](../../contracts/part-set.md) | The contracts' list | The parts the Onshape integration or a file upload hands the wizard |
| [The wizard and the front server](../../contracts/wizard-front-server.md) | The architecture | Every request the wizard makes of the front server and every answer |
| [The configuration](../../contracts/configuration.md) | The contracts' list | What a group's configuration holds, with an example for writing one by hand |
| [The table of settings](../../contracts/settings-table.md) | The contracts' list | The settings the slice service accepts, with Orca's labels, groups and explanations, for the wizard's advanced settings |
| [The plate configuration](../../contracts/plate-configuration.md) | The contracts' list | What the wizard, through the front server, asks the slice service to slice |
| [The sliced file](../../contracts/sliced-file.md) | The contracts' list | What the slice service returns, and what printer delivery receives |
| [The slice service's HTTP interface](../../contracts/slice-http-interface.md) | The contracts' list | Every request the front server makes of the slice service and every answer |
| [The error report](../../contracts/error-report.md) and [the progress report](../../contracts/progress-report.md) | The contracts' list | The one shape of a failure and the one shape of progress, for every component |
| [The relay and its caller](../../contracts/relay-caller.md) | The contracts' list | The calls the front server makes of printer delivery's relay inside its process, and what the front server supplies the relay |
| [The Onshape integration and the front server](../../contracts/onshape-front-server.md) | The wizard and the front server | A pick into a part, the page's lines, the small scripts and their pages, the log lines of Onshape's panel, and the browser half's exports to the wizard |
| [Claude and PenguinSlicer](../../contracts/claude.md) and [the front server and the plate engine](../../contracts/plate-engine.md) | The wizard and the front server | What Claude asks of the front server and gets, and the messages with the program that runs the wizard's code for it |
| [The listing in Claude's directory](../listing/README.md) | [The design of Claude printing](../specs/2027-01-01-claude-prints-design.md) | The listing's texts, the answers to its form and the notes for a review, for when everyone is let in |
| [The user documentation's sources](../user/README.md) | This plan | The documentation site and the help texts: their sources, the renderer, the pictures command, the documentation check, and how a page is changed and shipped |
| [The mockup](../mockups/print-wizard/index.html) and [its decisions](../mockups/print-wizard/DECISIONS.md) | This plan | The reference for how the wizard looks, kept in the repository; what the wizard does is in its guide |
| [The hosted architecture design](../specs/2026-11-25-hosted-architecture-design.md) | This plan | The record of what the owner approved on Thu 2026-11-26; not kept current, and needed only to check what was approved: nothing else depends on it |
| [The map of the hosted design's decisions](../orchestration/hosted-architecture/decision-map.md) | The hosted architecture design | Which living document holds each decision of the approved design, and of the owner's decisions since |
| The records of the owner's decisions of Fri 2026-11-27: [the day's decisions](../orchestration/guides/decisions-2026-11-27.md) and the reviews of the guides of [the wizard](../orchestration/guides/owner-review-wizard.md), [the front server](../orchestration/guides/owner-review-front.md), [the slice service](../orchestration/guides/owner-review-slice.md) and [printer delivery](../orchestration/guides/owner-review-delivery.md) | The decision map | Working records of what the owner decided; the guides state each decision as the design, so none is needed to build |

Research, reference material and the build records of each piece of work are under
`docs/research/`, `docs/reference/` and `docs/orchestration/`; none is needed to read the
documents above.

## Terms

Each term means one thing everywhere in this plan, in the components' guides and in the
code.

| Term | Meaning |
|---|---|
| **PenguinSlicer** | The repository and the product in it. |
| **user** | The person using PenguinSlicer to print. |
| **administrator** | Whoever edits the configuration and pairs the printer, which is every user of an Onshape group. |
| **configuration** | The settings one Onshape group shares: its filaments, each with its profiles, each profile with its Layers (Thin, Medium or Thick) and its changes; the printer types for download; and the units of parts uploaded from files. It is stored as the Onshape group's differences from the built-in default, PenguinSlicer's own configuration, and read merged over it ([its contract](../../contracts/configuration.md#format-2-an-onshape-groups-differences)). |
| **component** | One of the five parts of PenguinSlicer, each developed as its own project: the slice service, printer delivery, the wizard, the front server, the Onshape integration. |
| **guide** | A component's `README.md`, written in plain words for the person who decides whether the component is being built correctly. |
| **Orca** | Orca Slicer, the open-source slicer that turns models into printer instructions, run on the server with no window. |
| **H2S** | The Bambu Lab H2S printer of FRC Team 6238, the Popcorn Penguins, which own the repository. |
| **part, instance, plate** | A part is one distinct solid to print. An instance is one placement of a part on the plate; a part printed once has one instance. The plate is the printer's bed and everything on it. |
| **part set** | The parts to print, each with its name, its quantity and its units, as the Onshape integration or a file upload hands them to the wizard. |
| **plate configuration** | What to slice: the parts, where each instance sits on the plate and how it is turned, and the chosen profiles and settings. It is a description, not work. |
| **profile** | One of a filament's named ways to print in a configuration (Structural, Draft): its Layers and its changes to the settings. Orca's own named bundles are Orca's printer profiles, filament profiles and sets of Orca print settings. |
| **profile catalog** | What a plate configuration may name, taken from the version of Orca the slice service uses: Orca's printer profiles of every single-nozzle Bambu Lab printer type with each nozzle and flow, and the filament profiles and sets of Orca print settings that fit them. The offered list names the entries no longer offered to a user. |
| **slice service** | The component that takes a plate configuration, runs Orca and returns a sliced file. |
| **HTTP interface** | The slice service's web routes, its one interface. |
| **slice job** | The work of slicing one plate configuration in the slice service, from its arrival to its end. |
| **slice service process** | One running slice service, which holds its slice jobs in its memory. |
| **memory ceiling** | The most memory the slice service lets Orca use for one slice job. |
| **memory watchdog** | The part of the slice service that measures Orca's memory while it runs and stops Orca past the memory ceiling. |
| **sliced file** | The file Orca writes, which the printer runs. |
| **printer delivery** | The component that sends a sliced file to a printer and reports how the print goes. It has two halves, the relay and the connector. |
| **relay** | The half of printer delivery that runs inside its caller's process, handing delivery jobs to the connector and holding each printer's last status. |
| **connector** | The half of printer delivery that runs on the connector's computer, calling out to the relay and talking to its printers over the network. Called the printer connector in every sentence a user reads. |
| **the connector's computer** | The computer the connector runs on: a computer on the same network as its printers. |
| **caller** | The application that runs the relay and asks it to deliver sliced files: in PenguinSlicer, the front server. |
| **pairing code** | The code the connector shows, which a user types into PenguinSlicer once, under Add a printer connector, to link that connector to the user's Onshape group. Its printers are then added one by one with their serial number, IP address and access code. |
| **delivery job** | One sliced file on its way to one printer, from the moment it is sent until the print ends. |
| **start command** | The message the connector sends the printer to begin printing an uploaded file. |
| **status document** | One message of the printer's own report of its state. |
| **simulated printer** | A program that answers the connector as an H2S would, over real network connections, from scripted status documents. |
| **printer message** | One message the printer sent the connector, passed on whole by a paired connector in its telemetry and kept as one line of the log. |
| **connector telemetry** | Messages the connector sends about its own state to the relay, to be kept in the log. |
| **wizard** | The component that is the step-by-step user interface, the code in the browser: the Parts, Settings, Layout, Preview and Send steps. |
| **front server** | The component, and the one process, that the internet reaches: everything behind the wizard's address, standing between the browser and the slice service, the stores, Onshape and the relay. |
| **Onshape group** | The users who share one configuration and its printers: one Onshape company or classroom, or a user who belongs to none. Written in full, never "group" alone. |
| **advanced settings** | The wizard's view that fills the panel with every slicing setting. |
| **printer-status icon** | The small pill in the wizard's header that shows the state of the Onshape group's printers: one printer's state, or a summary of several, with the printer details behind it. |
| **mockup** | A click-through imitation of the wizard that runs entirely in the browser, with nothing real behind it. |
| **Onshape integration** | The component that makes PenguinSlicer work inside Onshape: the Onshape app and its panel, the exchange with Onshape's page about the document, the element and what is selected, and the export of the selected parts with the document's units, handed to the wizard as a part set. |
| **error report** | The one shape in which every component reports a failure. |
| **progress report** | The one shape in which every component reports how far a long job has got. |
| **upstream** | Open-source code written by others that a component rests on: Orca for the slice service. |
| **upstream check** | A component's suite of tests that pins every behaviour of its upstream code the component relies on. |
| **fast suite** | A component's everyday tests, those that need no real Orca and no real printer. |
| **phase** | One of the five steps of work in [The phases](#the-phases). |

The terms of printing with Claude (Claude connection, connection code, tool, plate engine, Claude plate, Claude
record, part settings, printable size and others) are defined in
[its design](../specs/2027-01-01-claude-prints-design.md).

The terms that belong to the hosted design (the slice container, the state bucket, the log
bucket, the paired-printer record, the part store, the user key, the sync, the held wait
and others) are defined in [the architecture](../architecture.md#terms).

## The repository

One repository, never several, built on PenguinCAM's stack: Python managed with `uv`,
Flask where a component needs HTTP, plain JavaScript in the browser. Returning to
PenguinCAM is a possible direction, not decided, which the design must not close off:
that is why PenguinSlicer keeps PenguinCAM's stack and joins its components only through
contracts.

- **[contracts/](../../contracts/README.md)** defines the shapes that pass between
  components, each with example files: the part set, the requests between the wizard and
  the front server, the configuration, the table of settings, the plate configuration,
  the sliced file, the slice service's HTTP interface, the relay and its caller (phase 5),
  the error report and the progress report. All are written, and each describes the code as
  built unless it says otherwise.
- **The slice service**, in `slice/`, takes a plate configuration and its parts through
  its HTTP interface, runs Orca under the memory watchdog and returns the sliced file and
  its summary ([its guide](../../slice/README.md)).
- **Printer delivery**, in `delivery/`, takes a sliced file from the caller and gets it
  printed: the relay inside the caller's process, the connector on the connector's computer, and
  the simulated printer for tests ([its guide](../../delivery/README.md)).
- **The wizard**, in `wizard/`, is the user interface: the code in the browser. Its five
  steps are built for phase 2, opened directly in a browser with parts from files and the
  Send step with Download as its one button. [Its guide](../../wizard/README.md) is its
  design, every step included, and says what waits for a later phase. The
  wizard looks the same as the mockup, which is kept in
  [docs/mockups/print-wizard](../mockups/print-wizard/index.html), with every design choice
  in its [DECISIONS.md](../mockups/print-wizard/DECISIONS.md), as the reference for the
  look. Its behaviour follows its guide, since the mockup's scripts were faked; and for the
  Layout and Preview steps, where the guide and the mockup are silent, Orca's behaviour is
  the model.
- **The front server**, in `front/`, is everything behind the wizard's address: it serves
  the wizard's pages, signs users in, calls the slice service, keeps sliced files and
  configurations, and runs the relay. It is built for phase 2, on one machine with the
  development identity and a folder for each bucket, and its half of phase 5 is built
  against the simulated printer ([its guide](../../front/README.md)).
- **The Onshape integration** makes PenguinSlicer work inside Onshape's right panel
  (phase 4, [its guide](../../onshape/README.md)). It has two halves. Its browser half, in
  `onshape/`, runs in the wizard's page there: it reads what Onshape tells the page, talks to
  Onshape's page, sends each part a user clicks to the front server, makes a part set of one
  part from the answer, and holds the small scripts of the Connect page and the sign-in
  window; the wizard's build takes it in. Its server half is the front server's: it makes
  every call to Onshape's interface, finds the part a click names and exports its STL in the
  document's units. `onshape/fake/` holds the fake Onshape's page that every test uses.
  Signing in is the front server's.
- **The joined suite**, in `together/`, is not a component: it runs the real front server
  and the real slice service together on one machine, and for the printer the real connector
  and the simulated printer beside them, through their start commands and interfaces
  alone. Both halves are built: the first drives the front server's requests as the wizard
  makes them; the second drives the real wizard in a browser over the servers; three walks
  run with the real Orca ([its README](../../together/README.md)).

```mermaid
flowchart TB
    on["Onshape integration"] -->|"part set"| wz["wizard"]
    up["file upload"] -->|"part set"| wz
    wz <-->|"their contract"| fr["front server"]
    fr -->|"plate configuration"| sl["slice service"]
    sl -->|"sliced file"| fr
    fr -->|"sliced file"| de["printer delivery"]
    de --> pr["printer"]
```

The wizard calls nothing but the front server. The sliced file goes from the slice
service to printer delivery through the front server, which keeps it as the relay's
caller. What runs where when hosted is in [the architecture](../architecture.md#the-shape).
How the Onshape integration divides between the browser and the server is in
[the design of phase 4](../specs/2026-12-06-phase-4-onshape-panel-design.md).

Rules that keep the components separate:

- A component depends on `contracts/`, and on another component's code only where a
  contract says so: the front server runs printer delivery's relay in its own process and
  imports only the names [the relay and its caller](../../contracts/relay-caller.md) lists.
- **One interface per component is the default, not a hard rule.** The slice service has
  one, its HTTP interface; there is no command for slicing by hand, and for testing an
  agent writes throwaway scripts against its routes. The wizard may exist both inside
  Onshape and as a page reached directly from a browser, and the Onshape integration may
  likewise have two homes.
- Each component can be exercised through its interface with the example files in
  `contracts/examples/`.
- Hosted, the front server and the relay run in one process and the slice service in a
  container of its own ([the architecture](../architecture.md#the-shape)); the files in
  `contracts/` are the seams between components wherever they run.

**How changes reach `main`.** Every change goes on a branch and reaches `main` through a
pull request; nothing is committed or pushed to `main` directly. A change is checked once,
as a finished whole before it merges, by someone who did not write it. Notes for agents
are in [CLAUDE.md](../../CLAUDE.md).

## Standing requirements

These hold for every component. A component is not done until each, apart from Words, is
shown by a test.
The owner's reason: the quality of real software is decided by how it handles the unusual
case.

**Errors.** Every failure is an error report
([contracts/error-report.md](../../contracts/error-report.md)) with a stable code, what
happened in a sentence a user understands, where (the part, the instance, the height or
step, when known), what to do next and which single action fixes it when one does, and the
underlying detail (Orca's own words, the printer's status), kept for the server log and
never thrown away. Each component writes the sentences of its own failures, and the wizard
shows them as they are; Orca's own words reach a user in only two failures of a slice,
quoted and marked as Orca's
([Orca's own sentence under Details](../../wizard/README.md#orcas-own-sentence-under-details)).
Each code is listed in its component's details file and has a test
that produces it on purpose. People read errors, so an error says more than a screen
does: what went wrong and whatever is specific to this error and helps to understand or
fix it (which part, what about it, where to look), with no generic troubleshooting and
nothing of PenguinSlicer's internals. PenguinSlicer is a hosted service and speaks as one: a
failure the user can act on says what to change, with no figure of the inside, and every
failure of the service, whatever its cause, shows a user the same two sentences, which name
the PenguinSlicer team, while its own code and full detail go to the log
([Two kinds of failure](../../contracts/error-report.md#two-kinds-of-failure)).

**Words.** No sentence a user sees says "student", "mentor" or "team": PenguinSlicer is
used by people who are not FRC teams. The one exception is "the PenguinSlicer team", the
people who run the service, named in the sentences of a failure of the service
([The service's words](../../contracts/error-report.md#the-services-words)). Where a difference in permissions must be named, the
word is "administrator". Every component's sentences meet this, printer delivery's and
the text its connector prints included, and a test of printer delivery reads its sentences
and every line its connector prints for the three words.

**Progress.** Every job that can take more than a few seconds sends progress reports from
start to finish: the stage, how far through when that can be known (never invented), the
time taken so far and the time expected. A client that connects late gets the current
progress report at once. The time expected of a slice is a rough estimate that is logged and
not shown to a user ([A slice job's reports](../../contracts/progress-report.md#a-slice-jobs-reports)).

**Cancellation.** Every long job can be stopped at any moment by the component that runs
it. Stopping ends the work itself (the Orca process, the upload), not only the reporting
of it, and ends in a state from which the same work can be started again. A slice job is
not cancelled by hand: the wizard offers no way to, and neither it nor the front server
asks the slice service to. The slice service stops a slice job only for its own reasons
(its time limit, its memory ceiling, the same plate's later slice, or being asked to
stop), and a user who no longer wants a slice changes the plate or lets it finish
([the slice service's guide](../../slice/README.md#end-a-slice-job-early)). A delivery job can be
cancelled until the printer is told to start it; from the moment its start is allowed, the
print is stopped instead, from PenguinSlicer by any user of the group or at the printer's
screen, and a stop ends the delivery job as stopped
([printer delivery's guide](../../delivery/README.md#cancelling)).

**Cleanup.** When a client goes away without cancelling, the component notices, waits a
stated time in case the client returns, then stops the work and removes its files.
Nothing is left running and nothing accumulates on disk. A restart leaves no job in an
unknown state. From phase 2, a slice job is the exception: it goes on when its page goes
away, bounded by the slice service's time limit, so that a user who refreshes, loses the
network or closes a laptop lid finds it done; the slice service is built so
([the slice service's guide](../../slice/README.md#go-on-without-the-page)).

**Deploys.** The project is deployed continuously, so a deploy at any moment interrupts no
user: connections drop briefly and come back by themselves, work that was cut off starts
again without the user asking, a print goes on, and a page or a connector made for the
previous version keeps working. How each component meets this is in
[the architecture](../architecture.md#restarts-and-deploys).

**Retrying.** Every part a user or a printer depends on (the page, the front server, the
slice service and the printer connector) retries a failed request by one policy: waits
growing by 1.414 from about one second to a ceiling of 60 seconds, each spread by a tenth
either way; at most 12 attempts in any 60 seconds by one failing request; one wake by
another request's answer in a request's life; at most three tries of a request that spends
a call to Onshape, but five of the bill of materials of an assembly whose definition Onshape
cannot give, each waiting 60 seconds, within the 300 seconds a request to an outside service
has; and, on the page, Try now and Stop while a wait is longer than 15
seconds. A wait Onshape asks for is kept whole, whatever its length, and ends by its time alone. The figures live in one place in each language. Below the policy, a loop guard
stops at the lowest layer any kind of call the page or the front server repeats past a ceiling
far above honest use (the page's requests, its messages to Onshape's page and its lines; the
front server's calls to Onshape), records the trip once and shows it: the page says it
stopped something that was repeating and offers Reload, and the log's reports put a trip first.
A loop in the page's code that never yields cannot be caught from inside the page. The policy, with its reasons, is
[the design of Sun 2026-12-06](../specs/2026-12-06-phase-4-after-first-use-design.md#retrying-one-policy).

**Supportable from the server.** Every transition of a job writes one log line with enough
in it to diagnose a failure without asking the user for anything. So does every error a
user is shown, every exception and every refusal. The line that ends a job carries the
figures needed to size the service, and the log shows who is using it. No secret appears
in a log. The log keeps everything, and Sentry is where faults are heard: the front server and
the slice service send their errors, the lines of long work, slow requests, early warnings
and failures a user could act on to one Sentry project, which mails the owner about each new
fault ([the design](../specs/2026-12-15-sentry-design.md)). What is written and where it goes
is in [the architecture](../architecture.md#reading-what-happened).

**Upstream code.** Taking a new upstream version is routine: each version is pinned in one
place, one command moves the pin and regenerates what is derived from it, and the upstream
check fails, naming the assumption, when a new version breaks one. The strong preference
is not to patch upstream code, and a workaround that avoids a patch is almost always
preferred, because every patch is paid for again at each new upstream version. A small
patch is reasonable when it is needed to reach a goal, whether for an error, for progress
or for a minor feature. Each patch is a file against a named version with a note, applied
by the upgrade command. Patching Orca means building it from source, so each such patch is
the owner's decision. As built there is no patch to Orca.

An implementer may read Orca's source to understand its algorithms and methods, and never
copies its code: Orca is licensed under the AGPL and PenguinSlicer under the MIT licence,
and the licence covers the code as written, not the idea behind it. The table of settings
the slice service accepts, with Orca's own labels, groups and explanations, is taken from
Orca's source each time an Orca version is integrated, so taking a new Orca version needs
that version's source as well as its release
([Taking a new Orca version](../../slice/README.md#taking-a-new-orca-version)).

**Tests.** A test never sleeps and never waits a number of seconds to see whether
something has happened: time passes through a fake clock that the test moves, and a test
waits on an event, never on a duration. Code that talks over a network or depends on the
order of events is tested with fakes that let the test put the events in an exact order.
The fast suite uses no real Orca, no real printer, no network beyond loopback and no fixed
ports, finishes in seconds, and passes in any order, any number of times. A test that
fails once is fixed at its cause, never retried, skipped or given a longer timeout. Every
refusal, limit, timeout and state transition has a test that reaches it and asserts what
the caller sees; branch coverage does not fall. Each test is written first and seen to
fail. No test in any suite waits on real time, across real processes included: an interval
a test would wait through is a setting of its component, its default unchanged, which the
test sets near zero. No test passes or fails by how long it took: a slow test is reported,
and confirmed on a quiet machine before its slowness is treated as a defect. Each behaviour is
tested once, at the lowest level that can show it;
the joined suite is a smoke run of what fakes cannot show (the real parts agree, start, and
survive a stop or a restart), and a test is added there only once what it shows that no fast test can is named. Once, when a change is finished and before it merges, a reviewer who did not write
it reruns the suites in random order, breaks the riskiest changed checks on purpose and
tries hostile inputs wherever the change reads something from outside.

## Where things stand

As of Fri 2026-12-04, with phase 3 brought up to the night of Sat 2026-12-05, phase 4 to
Sun 2026-12-06, the plan before other Onshape groups to Sun 2026-12-20 and the user
documentation to Mon 2026-12-21:

- **[Claude prints with PenguinSlicer](../specs/2027-01-01-claude-prints-design.md) is built (Sat 2027-01-02),
  not yet shipped:** a user who has been let in connects Claude by a code, and Claude takes a design to a finished
  part and looks after filaments, profiles and printers, by the wizard's own code run on the server. It was built
  against stand-ins; no real conversation has met it. Nobody is let in until the setting at the host names them.
- **[Choosing a printer](../specs/2027-01-01-printer-choice-design.md) is built (Fri 2027-01-01,
  [its build plan](2027-01-01-printer-choice-plan.md)), not yet shipped:** the page shows the
  printers of every configuration of the user's in one menu, and the printer chosen decides the
  filaments and profiles; every user has a configuration of their own, Only me; a printer
  connector moves to another configuration with its printers; and Onshape groups are read again
  after 30 days.
- **For the public beta** (built Tue 2026-12-29): the log's record is kept in full for FRC Team
  6238's Onshape group alone and reduced for every other
  ([the front server's guide](../../front/README.md#where-it-goes-and-who-reads-it)); PenguinSlicer
  waits as long as Onshape asks it to, at sign-in too, and says until when
  ([the contract](../../contracts/onshape-front-server.md#onshape-asking-to-wait)); the license
  agreement and the page on what PenguinSlicer keeps are in the user documentation.
- **[The user documentation](../specs/2026-12-21-documentation-design.md) is built
  (Mon 2026-12-21, [its build plan](2026-12-21-documentation-plan.md)), shipped that day:** the
  documentation site at `/docs`, a contents page, seven how-to pages read in order and
  seventeen reference pages, rendered from `docs/user/` ([its README](../user/README.md)) and
  served by the front server to anyone without signing in, under a policy that allows no
  script; 41 pictures of the wizard's screens taken by `make -C wizard docs-pictures` against a
  scene of made-up data; a help icon on the header of every screen, opening the help overlay
  with one of eighteen help texts and a link to its documentation page in a new tab; every link
  of the wizard's to a documentation page in one module; the four old guide pages' addresses
  permanent redirects; and the documentation check, run by the front server's suite, holding
  the pages' quoted sentences, bold names, codes, cases, states, screens and figures to the
  product. The owner's two choices are built as the design recommends: the pages look like
  the wizard, and the landing page and the documentation are open to search engines and AI agents since Fri 2026-12-25 ([the overview](../documentation-overview.md#search-engines)). The help overlay and its new tab
  were first used inside real Onshape's panel on Tue 2026-12-22
  ([the entry](#the-help-overlay-inside-real-onshapes-panel)). The owner's feedback from that
  use was built that day: the site's navigation (every page listed on the left, the page's
  sections on the right, Previous and Next), tables laid out from what their cells hold, one
  quoted style for every message, the help overlay two thirds of a wide panel, and one type
  scale (`wizard/src/css/type.css`) for the panel and the site, which replaces the rule that
  the panel's style sheet equals the mockup's byte for byte.
  After its review of the whole build and a second cold read, the fix pass of Mon 2026-12-21
  ([its record](../orchestration/documentation/build/review-fixes.md)): the pages state the
  nozzle rule as built, the limits page holds twenty limits, the errors page agrees with the
  other pages and the code, the front server's suite runs the render check (a page or the help
  texts' module edited by hand fails), the wizard's pins each of the eighteen screens to its
  help text, the pictures' text check refuses more and is tested as called, and `CHECK=1` names
  a picture only when it shows something else; three slice refusals now offer Back to
  Settings, and the connection check's other login sentence names `status`.
- **Stage 3 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md)
  is built (Sun 2026-12-20), against stand-ins for the front server, the History joined with
  the real front server, shipped Sun 2026-12-20:** in the configuration area, a section for each
  filament with its profiles and its name, Add a filament from PenguinSlicer's catalog (up to 20
  filaments), a profile's screen with its name, purpose, Layers, what it changes and its own
  advanced settings with a value for each flow, Add a profile and Remove this profile, and the
  History with Download, Put back and Put back from a file; on the Settings step, advanced
  settings' Filament tab and Save as profile, and a profile holding a setting PenguinSlicer no
  longer has refused before the slice; a sliced plate keeps its sliced file when the
  configuration changes, with a line and Slice again. Every screen of the configuration area of
  the three stages is held to the area's six rules at four widths. Believed: the file chooser and
  Download inside real Onshape's panel; a line records the chooser's first use, and another
  each press of a History entry's Download. With it the five designs of
  [before other Onshape groups use PenguinSlicer](2026-12-15-before-other-groups.md) are built:
  what each still lacks is in [Known future work](#known-future-work). What the owner must know
  is in that plan's [For the owner when he is back](2026-12-17-before-other-groups-plan.md#for-the-owner-when-he-is-back).
- **Stage 1 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md)
  is built (Thu 2026-12-17), under the screens, and shipped the same day:** an Onshape group's configuration stored as
  its differences from the built-in default, converted once from the document of before and
  kept with its history; profiles that slice by their Layers through the table of layers;
  the profile catalog of every single-nozzle Bambu Lab printer type (9 printer types, 57
  printer types and nozzles, each sliced once with the real Orca); a profile's filament
  changes checked and sliced. Every built-in default profile slices to G-code equal to
  before but for the lines naming profiles. Nothing new was on the screen: the page sliced for
  the H2S's 0.6 mm High Flow nozzle until stage 2.
- **Stage 2 of the same plan is built (Thu 2026-12-17), against fakes and the simulated
  printer, and shipped Sat 2026-12-19:** the configuration area behind the gear with its Printers section
  (printer connectors paired, printers added by serial number, IP address and access code,
  each printer's three values asked from its printer connector, its list of nozzles,
  removals) and For download; up to 20 printer connectors for an Onshape group and 10
  printers for a printer connector; the printer and nozzle chosen on the Settings step, so a
  0.4 mm standard nozzle can be sliced for; the printer choice at the Send step with the wait
  for a nozzle swap; the printer-status icon for several printers; one reading of a printer's
  report for every model, with the family table of the X1, P1, A1, P2S and H2 families, every
  cell but the H2S's believed; getting a Bambu Lab printer ready and first prints on a new
  model, now in the documentation page
  [Printer models and nozzles](../user/pages/printer-models.md). Its one printer
  connector release keeps the token and the printer of a printer connector as released, which
  needs only a restart
  ([After the update: getting your printer back](../user/pages/run-the-printer-connector.md#after-the-update-getting-your-printer-back)).
- **Phase 4 is built and was first used in real Onshape on Sun 2026-12-06**
  ([the design](../specs/2026-12-06-phase-4-onshape-panel-design.md),
  [its plan](2026-12-06-phase-4-onshape-panel-plan.md) and the records of its units under
  `docs/orchestration/phase-4/records/`). The wizard opens in Onshape's right panel with a
  Connect button and a small sign-in window; a click on a part in Onshape becomes a part on
  the Parts step in the document's units. Everything Onshape says is kept in the log, and one command prints
  the story of each load of the panel. That morning the owner clicked parts in a Part Studio
  and in an ordinary Assembly and each arrived, a linked part included, at four calls and one
  download for a first click; the click's shape, the answer to a stop and the user and
  company in the panel's address were seen and are now marked seen in the fake Onshape. Three
  things went wrong: one very large assembly's definition was answered `500` every time,
  Onshape refused to renew the tokens of a cookie made the night before, and a failing click
  was sent again about once a second. The fixes, built from
  [the design of what that use showed](../specs/2026-12-06-phase-4-after-first-use-design.md)
  (its records `after-first-use-*.md` beside the others): one retry policy for every part
  (the standing requirement "Retrying"), at most three tries of a click with Try now and Stop
  on a long wait; a second route through the bill of materials for an assembly whose
  definition Onshape cannot give; the sign-in checked when the panel opens, Connect shown at
  once when Onshape refuses it, and Onshape's reason kept in the log; Connect centred in a
  step; a repeat click of the same part raising its quantity at no call; and a waiting row
  that says so. In real use that afternoon the second route, the renewal at opening in
  PenguinCAM's form and the repeat click at no call each worked. The fixes after that use:
  one selection request open with Onshape at a time, asked again after a request that brought
  no click only on the retry policy's waits; the bill of materials given 60 seconds and five
  tries; an assembly whose definition fails remembered so that later clicks go straight to
  the second route; up to three clicks fetched at once, the list kept in click order; Try
  again on a refused click, the same refusal shown once; instance ids of any characters,
  ids of instances a pattern made followed to their seed, and a path that cannot be followed
  told to the user as such with where the walk stopped in the log; and the panel report
  warning of a page that floods its own log. Still believed: that a renewal is not counted,
  that the microversion changes with the part, that a second selection request cancels the
  open one, and that an id beginning with `I` is an instance a pattern made. Next is the
  owner's: a deploy and a third use, [the owner's guide](../guides/onshape-panel-setup.md).

- **A printer that cannot be connected to was built on Tue 2026-12-08**
  ([the design](../specs/2026-12-07-printer-unreachable-design.md),
  [its reference](../specs/2026-12-07-printer-unreachable-reference.md) and
  [its build plan](2026-12-08-printer-unreachable-plan.md)), and is not yet deployed or seen at
  the H2S. The printer details say which of nine cases holds (the printer rejected the access
  code, it accepted a login and sends nothing, the computer moved, another device answers,
  something on the computer blocks the connection, the printer refuses connections, it does
  not answer, the printer connector is offline, or not known), when the printer was last
  connected and what to do, with grey troubleshooting details; the icon reads Not connected.
  The printer connector looks at the network when it cannot connect, searches its own
  network for the printer by its serial number and follows it to a new IP address, and never
  sends the access code to a device whose certificate names another serial number. Any user
  of the group can enter a new access code or IP address in the printer details; the relay
  holds it in memory only, for up to 10 minutes, and no log line holds it. The documentation
  page for the printer connector (checking it, starting it, restarting it) is served at
  `/docs/run-the-printer-connector`. The fast suites join the two halves on one fake clock, and a
  joined test takes a changed access code from the page to the real printer connector beside
  the simulated printer; its first run found the front server's log withholding every
  result of a change, fixed. Still believed: that the certificate names the serial number on
  every model and whether its issuer and key survive a restart, a firmware update and a new
  access code (`printer_certificate` lines); the H2S's answer to the model question
  (the first sync's model and name); the announcement heard at all (`printer_followed` by
  `discovered`); each system's network tools (a calibration run on Windows, macOS and Linux);
  how long the H2S takes to start (the searches before `printer_connected`); how a managed
  network takes a search (reports from one); the screens' places; which case LAN Only Mode
  or Developer Mode off and a guest network give (`printer_probe`); whether the printer slows
  repeated wrong logins and how often a connector is offline when an access code changes
  (`connection_change`); and a printer rejecting logins while it starts (`printer_case`).
  Each, with what settles it, is in
  [the build plan's list](2026-12-08-printer-unreachable-plan.md#what-stays-believed-after-the-build),
  which [the session at the H2S](../guides/session-at-the-h2s.md#a-printer-that-cannot-be-connected-to)
  turns into cases to make at the printer. Next is the owner's: a deploy, and those cases.

- **The last print's ending was built on Tue 2026-12-08**
  ([the design](../specs/2026-12-07-last-print-and-printer-state-design.md) and
  [its build plan](2026-12-08-last-print-ending-plan.md)), and is not yet deployed or seen at
  the H2S. The printer-status icon says only whether the printer can be used: after any
  ending it reads Free, never Failed. How the last print ended, whoever started it, is kept in
  the paired-printer record and shown as a badge on the icon for 12 hours until the user has
  seen it, in the printer details, and at the head of the plate-clear line on the Send step;
  its time is exact, a span or a bound, and only an exact time is news. A message on the
  printer's screen standing 30 seconds on an idle printer is a caution in amber, and Send
  stays on. The relay's lines `printer_ending` and `printer_notice` and the page's
  `last_ending_badge_shown` and `last_ending_seen` keep what was shown. Still believed, each
  with what real use must record: a print that fails by itself, never seen at the real
  printer (a `printer_ending` line with `failed` and its `print_error` and `fail_reason`);
  whether a failure's health report outlasts the print (a `printer_notice` `came` within a
  minute of such a line); which serious reports an idle printer raises and whether it refuses
  a start under one (`printer_notice` lines and the next delivery job's end); that 30 seconds
  hide short prompts (`printer_notice` lines whose `went` follows soon after `came`); the two
  scenarios written by hand (cut from the log at its next reading); that 12 hours fits how
  long users take to come back (`ended_at` against the page's `last_ending_seen`); two browsers
  of one user (two `last_ending_badge_shown` lines with one `ending_id` and one `user_key`);
  the 40 seconds of an exact time (`ended_at` less `ended_after` across `printer_ending` lines);
  a report cut for size losing `fail_reason` (`printer_ending` beside `printer_report_cut`);
  and a stop while the printer prepares or waits for a person reading `stopped`. Each is in
  [the build plan's list](2026-12-08-last-print-ending-plan.md#what-stays-believed-after-the-build),
  and [the session at the H2S](../guides/session-at-the-h2s.md#the-last-prints-ending-and-the-printers-state)
  turns those a person can provoke into cases to make at the printer. The icon's and the
  details' new screens are drawn in the pictures beside the mockup. Next is the
  owner's: a deploy, and those cases.

- **A first round of work on quality and serviceability was built on Mon 2026-12-07,** after
  the first days of real use: [a regular look for the errors users meet](../error-looks.md),
  with the log's errors grouped and a report of whether slicing queued; a filament source
  whose material was set on the printer's screen counted as known, a source without a tag
  marked as not read from the spool, and a source named by its filament profile; both 3D
  views turning about what the user looks at; millimetres as the built-in default for
  uploaded files; the sentences a user reads when something is wrong reworded to the
  standard now in [the error report's contract](../../contracts/error-report.md); and the
  readings of an AMS marked seen from a calibration run of the real printer's messages. How
  the 3D views feel on a trackpad and by touch, and a print from an AMS, wait for real use.

- **Phase 3 is done,** declared by the owner on Sat 2026-12-05. PenguinSlicer runs whole at
  `https://penguinslicer.popcornpenguins.com`, with Onshape sign-in and both buckets at R2.
  That evening the owner signed in with Onshape, sliced and downloaded, paired a printer
  through a printer connector on another computer, and watched a slice restart by itself and
  finish across a deploy of both services; the stand-in for Onshape and the fake of R2 were
  each compared with the real service
  ([the Onshape record](../orchestration/phase-3/trials/onshape.md),
  [the R2 record](../orchestration/phase-3/trials/r2.md),
  [the deploy under a slice](../orchestration/phase-3/trials/railway.md#g-a-deploy-of-both-services-of-penguinslicer-while-the-owners-slice-ran)).
  Still to see, and planned by the owner for Sun 2026-12-06: a sign-in by a second person's
  Onshape account, and a real print sent through the hosted pairing. Still the owner's to
  decide, each in [the design](../specs/2026-12-05-phase-3-hosting-design.md): what starts a
  deploy (until then an agent or the owner runs the deploy command after a merge), and
  whether to close what the private network lets through.
  [The guide for the owner's review of phase 3](../phase-3-review-guide.md) holds the rest:
  what was never seen on the real services, and the builders' rulings.

- **Phase 2 is built and reviewed.** The owner reviewed it on Wed 2026-12-02 from
  [the guide for the owner](../phase-2-review-guide.md); the feedback, in
  [the owner's review feedback](../phase-2-review-feedback.md), is built, and
  [the guide to the feedback's build](../phase-2-feedback-review-guide.md) says what to look
  at. Its "Done when" is the owner's to declare.
- **The slice service** is brought up to the standing requirements, Deploys included as
  far as one machine can show it: its half of each row of the table of what a restart of
  the slice container does is built and tested, and what hosting adds is phase 3's. It is
  measured on real parts of the Popcorn Penguins' robot. Its state is in
  [its guide](../../slice/README.md). Own filament profiles in the profile catalog, the
  first being the G-Flex filament profile for Polymaker G-Flex PETG, and the built-in
  default's third filament were built on Mon 2026-12-14
  ([the design](../specs/2026-12-13-g-flex-petg-filament-design.md),
  [its plan](2026-12-14-g-flex-petg-filament-plan.md)). G-Flex PETG has not been printed
  yet: the first print of a G-Flex plate at the H2S is the profile's proof, looked at as
  [the research's "What only printing shows"](../research/2026-12-13-g-flex-petg-profile.md#what-only-printing-shows)
  says.
- **Printer delivery** is built for phase 5 but for the session at the H2S (its item 17,
  now [the owner's checklist](../guides/session-at-the-h2s.md)),
  connector telemetry and its words included, and tested against the simulated printer and
  fakes only; from Sat 2026-11-28 the front server runs its relay, joined to the real connector
  and the simulated printer on one machine, and the wizard in Chromium over them. Phase 5 is
  built, joined against the simulated printer, and from Sat 2026-12-05 used at the real H2S
  ([the record of the first prints](../orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md)).
  Its state is in
  [its guide](../../delivery/README.md). The owner's first setup at the H2S
  ([its record](../orchestration/printer/first-setup-at-the-h2s.md)) led to
  [the design of printer delivery after the first prints](../specs/2026-12-03-printer-after-first-prints-design.md),
  approved Fri 2026-12-04, and to
  [its implementation plan](2026-12-04-printer-after-first-prints-plan.md), fifteen pull
  requests. The first renamed the program that runs where the printer can be reached to
  the printer connector. The second fixes the contracts: every name and shape that passes
  between the components, written under "To be built" in each contract with its examples
  under `contracts/examples/to-be-built/`, the words a user reads and a stage's label,
  and a standing check that the connector's old name stays out of the tree. The third is
  built: each side names to the other what it can do, in place of a refusal by version;
  a paired connector passes on every message the printer sends, whole, in its telemetry,
  when the relay says to, and the front server keeps each as a line of its log folder,
  which on one machine is held to ninety days and 5 GB; the connector writes log files on
  its own computer; and the command that saved the printer's status there is gone, so the
  walk written for the session at the H2S is superseded by a list of cases to make at the
  printer with a connector running
  ([its implementation plan](2026-12-04-printer-after-first-prints-plan.md#only-the-owner-at-the-h2s)).
  It is joined against the simulated printer; no real printer's messages have been kept
  yet. The fourth to the seventh are built, as one pull request: the printer connector is
  one file, downloaded from the front server with no sign-in, which asks that front server for a
  newer program at each start and runs as it is when it cannot; any address is taken, plain or secure, and no redirect is
  followed; a pairing is collected within six seconds and the page that paired asks every
  second; the connection check finds the first thing between the connector and the printer
  and says that one thing, its steps reported to the server; the connector's screen holds a
  few dated lines for the person and everything else goes to its log file and the server's
  log; and a stretch of the printer's messages in the log folder is cut into a scenario of
  the simulated printer, which plays whole messages. All of it is joined against the
  simulated printer, the file run on one machine; none of it has met
  Windows or the H2S. The eighth to the eleventh are built, as one pull request: the
  printer's own words for its faults, from tables taken from Orca's repository; the
  connector reading only the printer's main state and passing on the rest of its report,
  and the relay reading stages, faults, the wait for a person and this print's figures from
  it, each reading a table that a reading of the log corrects; the print card for every user
  of the group, and one line for how a print ended, a stop at the printer's screen told as a
  stop; and a print stopped from PenguinSlicer by any user of the group once its start is
  allowed. Every reading of the printer they rest on is believed: the log held no printer
  message when they were built
  ([what the H2S sends](../orchestration/printer/h2s-messages.md)). The twelfth to the
  fifteenth are built, as one pull request, the last of the plan: a printed file is removed
  from the printer once its print has ended; the printer's status holds its nozzle and its
  filament sources, the sliced file says what the plate needs, and a send is refused for
  another nozzle; the user chooses the filament source on the Send step and the printer
  connector starts the print from it; and the closing, with the owner's checklist at the
  H2S, [the session at the H2S](../guides/session-at-the-h2s.md), in place of the written
  walk. These too are believed of the H2S and joined against the simulated printer only.
  What to try and what to look at is in
  [the guide for the owner's review of printer delivery after the first prints](../guides/printer-after-first-prints-review-guide.md).
  The first print from the AMS ran on Sun 2026-12-13
  ([what the H2S sends](../orchestration/printer/h2s-messages.md#the-first-print-from-the-ams-read-on-sun-2026-12-13)),
  and with the same design as the slice service's own filament profiles, the relay's line
  `send` holding what the plate needed, what the printer offered, what was preselected and
  what was sent, the page's line for a source the user picked, and the log's report of
  sends were built on Mon 2026-12-14.
- **The mockup** is at version 8, which the owner accepted as the last version on Thu
  2026-11-26, every step reviewed. It is kept as the reference for the look, with its
  [DECISIONS.md](../mockups/print-wizard/DECISIONS.md); the wizard's guide says where
  the wizard's behaviour departs from it. The build records of each version are under
  `docs/orchestration/`.
- **The hosted architecture** is designed and approved by the owner (Thu 2026-11-26):
  [the architecture](../architecture.md). What of it runs on one machine is built in
  phase 2: the front server and the slice service with a folder for each bucket, the
  browser's storage, coming back, restarts of either server and the log gathered into
  the folder that stands in for the log bucket; and, in phase 5, the printer's part of it
  on one machine against the simulated printer; and, in phase 3, the hosting at Railway and
  Cloudflare, waiting for the owner's Onshape app and R2 credentials, with the sign-in built
  against a stand-in for Onshape. The printer's part has met the H2S only in the first
  prints; each component's guide says what the
  design asks of that component and which phase builds it.
- **The four guides** (the slice service's, printer delivery's, the front server's and
  the wizard's) were reviewed by the owner on Fri 2026-11-27, except printer delivery's,
  which the owner has not yet read; it carries the decisions of the other reviews that
  bear on it. With their details files and the contracts they are enough to build
  phase 2.
- **The wizard** is built for phase 2, but for the test of the previous release's page
  against the new front server, which needs a second release: its project and build, both opening trials, the
  Layout step's geometry in its worker, the module that makes every request with retrying,
  and the panel as a whole (header, step tabs, panel line, plate summary, Back and Next, the
  six ways of telling, tooltips), matched to the mockup at each width; who the user is and
  the configuration, the browser's storage with a plate for each tab, and the worker's
  reading of a part and its picture; the Parts step; the Layout step; the Settings step
  with advanced settings; the Preview step's submitting, following and every slice failure,
  with progress streams; the layer preview, on the first trial's method, with the result
  around it; a sliced plate that expires; the Send step with Download as its one button,
  so that the phase's whole path can be walked against a fake front server; coming back to
  running work; reloading for a new version; and its reports about itself. Of phase 5 every
  item but one is built (the printer-status icon and its details, pairing, Send, the print
  card with the share sent and a failed print's Details, Stop following, the last-print note,
  coming back to the Send step) and joined with the real front server, relay and connector
  against the simulated printer, unproven at the H2S; not built is the paired printer's name
  on the Layout step's line of figures, which still names the printer profile. Of phase 3,
  built against fake front servers and joined with the real front server and a stand-in for
  Onshape (Sat 2026-12-05): signing in with Onshape by the page's own trip, a page that comes
  back from a failed trip, Sign out (which makes no trip while it leaves, a fault the joining
  found), the wizard's mark on every changing request,
  and the measurement of progress through the hosts as a command. Its state is in [its guide](../../wizard/README.md).
- **The front server** is built for phase 2 but for the tests of a previous release (its
  guide says so). Of phase 5, its half of the printer work is built against a stand-in for
  the relay only, all but the last step: the relay's records, keys, start and stop, the
  connector's requests let in, the page's printer requests, the send's checks, the sliced
  file's second rule, a print's progress stream, and the relay's lines and the connectors'
  telemetry in the log; and then printer delivery's real relay joined, which the front
  server's command runs, with the stop answering held syncs before it closes
  ([the seam of the two](../orchestration/printer/seam-front-relay.md)). What needs the H2S
  is not built. Of phase 3, built and joined on one machine (Sat 2026-12-05), not yet hosted:
  signing in with Onshape against a stand-in for Onshape only (its addresses those seen
  working in PenguinCAM), signing out, the second cookie key, the defences against requests
  from other sites and the development identity's refusal on Railway; the R2
  form of the buckets against a fake of R2, its run against a real bucket not yet made; the
  health route, the client's address behind Railway's edge, finishing work in flight at a
  stop, the image, the command that reads the
  log bucket, the deploy check and the hosted measurements as commands; and two
  front servers alive at once on one set of buckets, as at every deploy at Railway, the
  sign-in cookie's `__Host-` prefix when hosted and a new connection to the slice service
  after its stopping answer. Its image was first built at Railway on Sat 2026-12-05 and
  started there, refusing to start, as it must, until the owner's secrets exist. Its state
  is in [its guide](../../front/README.md).
- **The hosting** (`deploy/`, Sat 2026-12-05): the settings file and the setup, deploy and
  check commands, with a fast suite against stand-ins for Railway and Cloudflare
  ([the hosting guide](../guides/hosting.md)). Set up in the Railway project's `production`:
  both buckets, both services with their settings and generated keys, the custom domain and
  its DNS records; the slice service deployed and its container's checks passed there; the
  front service built and waiting for the owner's Onshape app and R2 credentials. The two
  services' empty entries in the Railway project's `staging` environment are for the Railway
  project's owner to remove or leave
  ([the hosting guide](../guides/hosting.md#the-two-empty-entries-in-staging)).
- **The joined suite** is, from Sun 2026-12-20, a smoke run of seventeen tests that wait on no
  real interval ([its README](../../together/README.md)), stage 2 adding a second printer sent
  to while the first prints and stage 3 the History's save, list, Download and Put back from a
  file through the real front server: the front server and the slice
  service together over HTTP (the walk to a download, a slice service killed mid-slice, one
  drained at a stop, a slice collected at start, the last lines gathered at a stop); the
  wizard in Chromium over them (the walk to a download, signing in again across a restart,
  and signing in with a stand-in for Onshape, signing out and a refused trip); the page in
  Onshape's panel inside the fake Onshape's page, from Connect to a clicked part on the Parts
  step and the panel's story in the log; the deploy
  command's walk over them as the test identity;
  and the front server running the real relay beside the real connector and the simulated
  printer (the connector's story in the log folder with no secret, the browser walk from
  pairing to a finished print, a restart of the front server during a print, a printer whose
  access code changed shown on the page and the new code typed there reaching the connector,
  and the printer connector's file downloaded from the front server and run as far
  as a paired connector). Every
  other behaviour it once ran is held by a fast suite. The three walks run with the real Orca
  too, outside the run
  ([the seam of the wizard and the front server for the printer](../orchestration/printer/seam-wizard-front-printer.md)).
- **The Onshape integration** is built for phase 4, its browser half in `onshape/` with its
  own fast suite and the fake Onshape's page, its server half in the front server, joined on
  one machine and first used in real Onshape on Sun 2026-12-06. Its state is in
  [its guide](../../onshape/README.md).

**What is undecided.** The last part of each of the four guides, "What is undecided or
unmeasured", holds what remains open in its component: what only a trial, the real host,
real Onshape or the real printer can show, and the few choices still open, each with
what is known, the options and a recommendation; what is open across two components is
in [What is undecided](../architecture.md#what-is-undecided) of the architecture. Where
such an item touches phase 2, the
guide's recommendation or proposal is what is built until the item is decided.

## The phases

The order is the owner's. Phase 2 is built from the components' guides, their details
files and the contracts; each later phase that builds something starts with a design spec
agreed with the owner, for what the guides do not yet settle. A component's guide is
updated as each phase changes it.

Work outside the five phases has its own plans: the plan before other Onshape groups, built in
three stages and shipped by Sun 2026-12-20, and the user documentation, built Mon 2026-12-21
and shipped Mon 2026-12-21 ([Where things stand](#where-things-stand)).

### Phase 1: the wizard's guide

Written, and reviewed by the owner on Fri 2026-11-27. The owner reviewed every step of
the mockup over versions 6 to 8 and accepted version 8 on Thu 2026-11-26.
[The wizard's guide](../../wizard/README.md) is the wizard's design in full: every step a
user sees, with the screens the mockup never showed designed in words on the mockup's
patterns, and what the architecture asks of the code in the browser. The order of
authority for what the wizard is: its look is the mockup's, which is kept in the
repository as the reference; its behaviour is the guide's; and for the Layout and Preview
steps, where both are silent, Orca's behaviour is the model. The direction for the
wizard stands: keep the conventions of PenguinCAM's CNC wizard and its look unless
additive manufacturing is distinctly different; make the common case short, since most
prints use one filament and one of a few profiles; keep reachable every slicing setting
that is a parameter whose value can be checked, leaving out only those that run a program,
name a file or hold custom G-code, those Orca does not offer, such as text in a form of
Orca's own, and the four free-text settings (notes, extra solid infill layers and the two
infill rotation templates), which the owner left out on Wed 2026-12-02, so that advanced
settings offers 334 settings at the pinned Orca 2.4.2 ([the table of settings](../../contracts/settings-table.md#how-it-is-made));
and bring over what is needed from Orca's Prepare tab (arranging parts on the plate) and
Preview tab (inspecting the sliced file layer by layer).

- **Done:** the owner has reviewed the wizard's guide.
- **Components:** the wizard (its guide). The guide also says what the wizard needs from
  the front server, the slice service and printer delivery.
- **Risk carried into phase 2:** the Layout step's tools on real parts. Placing instances
  by direct manipulation at 320 px, the narrowest width the wizard must work at, is shown
  to work by the mockup. What is unproven is laying a part on a face, orienting and
  arranging on real exported parts: the mockup tried them only on its own generated
  parts, and the wizard's are written fresh, since Orca's code cannot be taken over (see
  [Upstream code](#standing-requirements)). Phase 2 tries them first.

### Phase 2: the wizard and the front server outside Onshape, on one machine

The wizard's real code, opened directly in a browser (not inside Onshape). The user adds
parts from STL files, and the wizard talks to the front server, which calls the slice
service, all three on the same machine. The user downloads the sliced file. No printer,
and no Onshape: the front server signs in a made-up development identity, and a folder
stands in for each bucket.

The phase is built from the four guides, their details files and the contracts, which
are written in full. Printer delivery's guide bears on it only for the Send step's place
in the wizard; the rest of it waits for phase 5.

- **Done when** a user on one machine opens the wizard in a browser, adds parts from STL
  files, lays them out, slices them through the slice service on that machine, inspects
  the preview and downloads the sliced file from the Send step.
- **Components:**
  - The wizard, built for the first time, as [its guide](../../wizard/README.md#what-is-to-be-built-by-phase)
    lists: opened directly, with parts from files; all five steps, the Send step with
    "Download the sliced file" as its one button, so that the steps keep their names when
    the printer arrives; the browser's storage, with a plate for each tab; uploading,
    submitting by hash, the returning page, progress streams, retrying, reloading for a
    new version; the preview; the wizard's reports about itself; and the mark only the
    wizard's own page can add, on every changing request (checked by the front server
    from phase 3).
  - The front server, built for the first time, as [its guide](../../front/README.md#what-is-built-in-which-phase)
    lists: serving the pages; the development identity and the cookie, with one cookie
    key; the user key and the check of the current group; passing parts and slice jobs;
    following slice jobs and storing sliced files; refusing and deleting expired sliced
    files; the configuration, never served invalid, and the table of settings passed on
    from the slice service; a folder for each bucket; the log, gathered into the folder
    that stands in for the log bucket, with the page's reports and the slice service's lines; the version
    on every answer, for the wizard's reloading; the format number on the configuration and
    on every record the front server writes. The development identity and the folders
    exercise all of these on one machine.
  - The slice service, extended as [its guide](../../slice/README.md#what-is-built-and-what-is-not)
    lists for this phase: the user key; the part store, with each part's units; parts
    named by hash; a plate's later slice replacing its earlier one; a repeated submission
    answered with the first attempt's slice job; a slice job that runs to its end whether
    or not anyone follows it; a slice job remembered for a while after it ends; the route
    that lists the slice jobs; a waiting slice job's place in the queue; the table of
    settings and the profile catalog's names; finishing the running slice when asked to
    stop; its log lines given to the front server, each carrying the component's name, the
    time and the user key; an instance laid on any face of its part's convex hull; and,
    first of all, the shared set of plates for the two placement checks. With it, the slice
    container's half of [Restarts and deploys](../architecture.md#what-a-restart-does),
    with the slice service's half of each row of the table "The slice container restarts"
    in its own suite.
  - `contracts/`: what phase 2 needs of each contract.
  - The joined suite, which runs the front server and the slice service together on one
    machine and drives the wizard in a browser, through the phase's "Done when" and each
    row of the table "The slice container restarts"
    ([Keeping it true](../architecture.md#keeping-it-true)). It is built: the two servers
    run together and driven over HTTP as the wizard drives them, through the same walk and
    every row that needs no page; the real wizard driven in Chromium over them, through the
    "Done when", every row that needs a page and five scenarios of common use; and a walk of
    each with the real Orca. What the joining found is in the records of the two seams,
    [the front server and the slice service](../orchestration/phase-2/seam-front-slice.md)
    and [the wizard and the front server](../orchestration/phase-2/seam-wizard-front.md).
- **Run on one machine** as
  [Running phase 2 on one machine](../../front/README-details.md#running-phase-2-on-one-machine)
  says: the start commands, each setting's default and the development identity's values.
- **Needing an answer from the owner,** none of which holds up the building, since each
  guide's recommendation or proposal is built until it is answered:
  - what a quick change's menu shows when the profile's value is not on it
    ([the wizard's guide](../../wizard/README.md#a-quick-change-whose-value-is-not-on-its-menu));
  - for the second trial, round parts exported from Onshape at its coarse and fine settings,
    which only the owner can supply; until they arrive the trial uses the real parts in the
    repository ([how the trials are run](../../wizard/README-details.md#how-the-trials-and-measurements-are-run));
  - each trial's part for the owner: the renders and the Mac's frame rate for the preview,
    and a look at each real part's chosen orientation, neither of which the builder waits
    for.
- **How the building runs.** The builders get as far as they can without stopping to ask.
  Where a trial misses its target, where the built screens cannot be made to match the
  mockup, or where no document decides something, a builder takes the guide's
  recommendation or, failing one, the simplest thing that fits the guides, goes on, and
  writes it down. The phase ends with a short guide for the owner, kept in the repository:
  what to look at and in what order, what is known to fall short of a target, and every
  decision a builder made that the owner may want to overrule. The owner reviews what is
  built from that guide: [the guide for the owner's review of phase 2](../phase-2-review-guide.md),
  with the batches' records, the two records of the seams and the pictures beside the mockup
  in [docs/orchestration/phase-2/](../orchestration/phase-2/README.md).
- **Settled by [the architecture](../architecture.md#where-each-piece-of-state-lives):** how
  parts reach the slice service, where the sliced file is kept, how a page that has lost
  its state comes back to its work, and how the browser reaches the slice service
  (through the front server, at one address, as [the shape](../architecture.md#the-shape)
  says). Everything under that section is built in this phase, except what it says of
  Send and of delivery jobs, which waits for phase 5.
- **Settled by the guides and the contracts,** for what the wizard needs of the slice
  service:
  - Settings: the slice service accepts every setting Orca allows that is a parameter
    with a value it can check, and the wizard's advanced settings offers them all; it refuses
    the settings that run a program, name a file on the server or carry custom G-code, and
    those Orca does not offer, the four that hold text in a form of Orca's own among them
    ([the slice service's guide](../../slice/README.md#accept-settings)). The slice
    service supplies the table of settings, with Orca's own labels, groups and
    explanations, and the front server passes it to the wizard
    ([the table of settings](../../contracts/settings-table.md)).
  - Profiles: the configuration names each filament's profiles, each under the group's
    own name and purpose, and the wizard offers those
    ([the configuration's contract](../../contracts/configuration.md)).
  - Units: a part's units travel beside it as a label, the browser never changes a part's
    bytes, and only the slice service applies the scale
    ([the slice service's guide](../../slice/README.md#units),
    [the plate configuration's contract](../../contracts/plate-configuration.md)).
  - The preview: Orca makes the sliced file, and the user inspects it layer by layer at a
    stated frame rate, in a stated browser, on a stated machine, with the appearance the
    mockup requires
    ([the wizard's guide](../../wizard/README.md#the-layer-preview-as-a-requirement)). How
    it is drawn is found while building.
- **Tried first,** since each could show that part of the design cannot be built as
  written, the two trials the wizard's guide names open the phase
  ([The risks to try first in phase 2](../../wizard/README.md#the-risks-to-try-first-in-phase-2)):
  the layer preview's speed on a machine without a graphics card, on the heaviest real
  plates; and laying on a face, auto-orient and Arrange on real exported parts.
- **Risks:** this is the first time components run joined, and a mismatch between them
  shows first here; feasibility: the two trials above; resources: the wizard is the
  largest piece of building left.

### Phase 3: the same, hosted

The wizard, the front server and the slice service hosted on Railway, behind Cloudflare,
at `https://penguinslicer.popcornpenguins.com/`, with Onshape sign-in. The design is
[the architecture](../architecture.md): two containers, two buckets at Cloudflare R2, and
no database. Railway is the host because it bills only the memory a container holds at
each moment, which keeps the cost to a few dollars a month while few people slice; it has
no operating system to patch; and PenguinCAM already runs there. The buckets are at R2
because it has the three things the design needs of its object store
([the architecture](../architecture.md#the-shape)).

- **Done when** a user on another network opens the wizard at that address, signs in
  with Onshape, uploads parts, slices them and downloads the sliced file; a deploy of
  either container while they work costs them a pause and nothing else; and the owner's
  coding agents can read what happened from the log bucket.
- **Components:**
  - The front server, as [its guide](../../front/README.md) lists: its own container at
    the hosted address; the two buckets at R2, the log bucket among them; Onshape sign-in,
    with groups read from Onshape; the second cookie key; finishing work when asked to
    stop; the checks that matter only when hosted, on requests from other sites and the
    refusal to start with the development identity on Railway.
  - The wizard, as [its guide](../../wizard/README.md#what-is-to-be-built-by-phase) lists:
    signing in with Onshape by the page's own trip, a page that comes back from a trip
    still not signed in, Sign out, and choosing a group for a user in several (the stored
    work tied to its user is built in phase 2).
  - The slice service, as [its guide](../../slice/README.md) lists for this phase: its
    limits as settings; the memory ceiling set for the slice container; the measurements
    below; the comment line on its progress stream; Orca as a Unix user of its own; and
    its three new kinds of log line.
  - The rules of
    [Old and new versions together](../architecture.md#old-and-new-versions-together)
    that phase 2 does not build: the test that a record written by the previous front
    server is read by the new one. (Its rule for an installed connector applies from phase 5.)
  - The command that reads the log bucket, the deploy check, the walk after every deploy
    (a made-up user, the test identity, signs in with the cookie key and slices a tiny
    part, so that every deploy proves the basics work with nobody signing in by hand), and
    the hosting itself, which is new: [the hosting design](../specs/2026-12-05-phase-3-hosting-design.md),
    [its plan](2026-12-05-phase-3-hosting-plan.md) and the commands in `deploy/`
    ([the hosting guide](../guides/hosting.md)). One hosted environment, the Railway
    project's `production`: the owner decided on Sat 2026-12-05 against a staging
    environment, the suites inside the container, kept true by the records of what
    production did, being what stands before it.
  - After each deploy, the deploy check shows that every line the new processes write
    reaches the log bucket; a stopping slice service's last lines stay in Railway's log view
    ([The slice service's lines at a deploy](../architecture.md#the-slice-services-lines-at-a-deploy)).
- **What Railway does at a deploy** is seen (Sat 2026-12-05,
  [the trial](../orchestration/phase-3/trials/railway.md)): each service is deployed alone;
  the new container starts first and takes the name once its health check answers; the old
  one lives on for the draining time.
- **The measurements that set the limits:** eleven plates sliced in the slice container at
  Railway, from 317 to 2,562 MB ([the record](../orchestration/phase-3/records/slice-image.md)).
  Still unmeasured: a plate between 2,600 and 6,000 MB, anywhere
  ([the slice service's guide](../../slice/README.md#unmeasured)).
- **Onshape's allowance of calls.** The owner intends to make the Onshape app public;
  until then its calls count against a yearly allowance, and development and testing
  with users must fit inside it with room to spare. The figures and the count are in
  [the front server's guide](../../front/README.md#onshapes-yearly-allowance-of-calls).
- **Risks:** feasibility: what is listed in the architecture under
  [To confirm before building on it](../architecture.md#to-confirm-before-building-on-it),
  real Onshape first among it (the sign-in is built against a stand-in); resources: the
  PenguinSlicer Onshape app and the two R2 credentials, which the owner makes
  ([the hosting guide](../guides/hosting.md#the-owners-secrets)).

### Phase 4: inside Onshape

The wizard in Onshape's right panel, with the Onshape integration: the Onshape app and its
panel, the exchange with Onshape's page that tells the wizard which document and element
it is in and what is selected, and the export of the selected parts and the document's
units, delivered to the wizard as a part set. Signing in is the front server's and is
already there from phase 3: the panel uses the same sign-in and the same routes as
phase 3, made inside the panel as PenguinCAM does, by a Connect button and a small window
the first time in a browser ([the wizard's guide](../../wizard/README.md#to-be-confirmed-inside-onshape-in-phase-4)
says what only real Onshape can confirm).

**As built (Sun 2026-12-06), and first used in real Onshape the same day**
([Where things stand](#where-things-stand) says what that use showed and what was fixed
after it). Built from
[the design of phase 4](../specs/2026-12-06-phase-4-onshape-panel-design.md) without a probe of
real Onshape first, on the owner's direction, in three units
([the phase's plan](2026-12-06-phase-4-onshape-panel-plan.md)): the front server's half, the
browser half with the wizard's home in the panel, and their joining. The integration's
browser half talks to Onshape's page and sends each click on a whole part to the front
server, which finds the part and exports its STL in the document's units: four calls to
Onshape for the first part of an element, one for each after (five and two if the download
after the export's redirect counts). Sign-in in the panel is the Connect button and a small
window, as in PenguinCAM. Everything Onshape says, every message and every answer but an
STL's bytes, is kept in the log under a page id, and one command prints each load's story.
The fast suites of the three components and one joined test hold it, every test against a
fake Onshape. What only real Onshape shows is each row of the design's
[table of what is believed](../specs/2026-12-06-phase-4-onshape-panel-design.md#what-is-believed-and-what-follows-if-it-is-wrong);
the first use, in the order of [the owner's guide](../guides/onshape-panel-setup.md), showed
them in the log. The extension was added to the Onshape app and the phase deployed for that
first use.

- **Done when** a user opens PenguinSlicer in Onshape's right panel in a real Part Studio
  and a real Assembly, picks parts there, sees them arrive in the Parts step in the
  document's units, and slices and downloads them.
- **Components:** the Onshape integration (built for the first time, in line with
  PenguinCAM's CNC integration), the wizard (its Onshape home), the front server (what of
  the integration the design spec gives it), and `contracts/` (the part set from
  Onshape). The branch `feature/onshape-test-bed` in `6238/PenguinCAM` holds code for
  selecting and exporting parts in Onshape, with a test bed of recorded and replayed
  Onshape sessions, never run against real Onshape, which may be ported.
- **Calls to Onshape.** Reading parts costs several calls for each part against the
  yearly allowance ([the front server's guide](../../front/README.md#onshapes-yearly-allowance-of-calls)). The phase's design
  spec counts them for each part before anything is built.
- **Units from Onshape:** the units of the Assembly or Part Studio; failing that, the
  part's own units or Onshape's default units, whichever Onshape's API gives.
- **Risks:** low in feasibility for the mechanism: PenguinCAM's CNC wizard already runs in
  Onshape's panel in production and gathers several selected parts into one job. What only
  real Onshape can settle: how wide a user can drag the right panel, whether full screen
  works from inside it, matching Onshape's mouse, trackpad and touch gestures inside its
  panel, selecting whole bodies where the CNC wizard selects faces, exporting STL where it
  exports a drawing, picking parts inside an assembly, and the speed of the wizard's
  orienting and arranging in Chrome inside Onshape on real parts. Resources: the Onshape
  app's settings for the right panel.

### Phase 5: the real printer

Printer delivery, built and tested against the simulated printer only, sends to the real
H2S. Connector telemetry is part of this phase, designed in
[printer delivery's guide](../../delivery/README.md#connector-telemetry). On the owner's
direction of Sat 2026-11-28 the phase is built against the simulated printer without a
separate design spec, from the contracts for the printer
([the page's printer requests](../../contracts/wizard-front-server.md#the-printer-from-phase-5),
[the relay and its caller](../../contracts/relay-caller.md)); its build records name its
batches "printer-N".

As of Sun 2026-11-29 the three components' halves of this phase are built and joined on one
machine against the simulated printer: the front server running printer delivery's relay, the
real connector, and the real wizard in Chromium from pairing in the printer details to a finished
print, with the real Orca once
([the seam of the wizard and the front server for the printer](../orchestration/printer/seam-wizard-front-printer.md),
[the seam of the front server and the relay](../orchestration/printer/seam-front-relay.md)).
Two fields the contracts had missed were added then, both shown in the mockup and the wizard's
guide: the share of a plate sent while it is on its way, and a failed print's details for the
user. The phase is not done: its "Done when" needs the H2S, a relay a connector reaches from another
machine, and the session at the H2S. What was built, what falls short and what is the owner's to
decide is in [the guide for the owner's review of the printer work](../printer-review-guide.md),
read after [the phase 2 guide](../phase-2-review-guide.md).

- **Done when** a user sends a sliced file from the wizard's Send step and it prints on the
  H2S through the relay and the connector, the printer-status icon follows it to the end,
  every line of the hardware checklist in printer delivery's details is answered, and
  connector telemetry does what its own design says.
- **Components:** printer delivery (the relay in the front server and the connector on the
  connector's computer, built; the simulated printer's invented sequences replaced from
  the real printer's messages in the log, not yet), the wizard (sending to the printer, the print card, the
  printer-status icon and pairing in the printer details, built beside phase 2's
  Download; the paired printer's name on the Layout step, not built), and the front server (the relay's caller, and the store for the relay's
  records, built).
- **Printer delivery's tests on a fake clock.** Every test of printer delivery runs on a
  fake clock and fakes that put network events in an exact order, and the phase's work is
  built on those fakes; a check fails any test that sleeps or reads the wall clock
  ([No test waits on the wall clock](../../delivery/README.md#no-test-waits-on-the-wall-clock)).
- **The session at the H2S.** One session at the H2S, with the connector saving every status
  document, gives the simulated printer real sequences and measures what the timed rule
  after a start command depends on. Its checklist is in printer delivery's details,
  [Before trusting it at the H2S](../../delivery/README-details.md#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm).
  A print started by the connector needs a relay the connector's computer can reach. The front
  server runs one, and has run it only with the connector on the same computer; a connector on
  another computer reaching it, whether the front server is hosted (phase 3) or started
  by hand on the printer's network, has not been tried. What the owner does at the printer
  is the checklist [The session at the H2S](../guides/session-at-the-h2s.md), which
  supersedes the written walk tried against the simulated printer on Sun 2026-11-29; it has
  never been taken at the H2S.
- **Settled by the architecture:** pairing with a code used once and how often a
  connector talks to the relay ([Printers](../architecture.md#printers)), what a restart of
  the front server does to a print
  ([What a restart does](../architecture.md#what-a-restart-does)), and how the relay's
  secret key is replaced ([Security](../architecture.md#security)). What that asks of the
  relay and the connector is in [printer delivery's guide](../../delivery/README.md). The
  messages of the pairing exchange in detail are printer delivery's own, in
  [its details](../../delivery/README-details.md#pairing), and the page's side of pairing
  is in [the page's printer requests](../../contracts/wizard-front-server.md#the-printer-from-phase-5).
- **Connector telemetry.** A protocol by which the connector sends messages about its own state
  to the relay from the moment it starts, where they are kept. It matters because the
  connector runs on a wide variety of hardware and its problems are hard to foresee: a
  misconfigured network, what the connector's computer can and cannot do, the user interface,
  the connector's computer going to sleep or being overloaded, and the connector timing out
  because its computer runs slowly. It lets an administrator's broken setup be diagnosed
  from the server, and helps development now. It is new behaviour on both halves, designed in
  [printer delivery's guide](../../delivery/README.md#connector-telemetry): short reports of
  named facts, sent in a request of their own beside the sync, proven by the connector's token,
  limited in size and in number for each connector, and written into the log as the connector's.
  It is built on both halves, tested against fakes of the printer and of the
  front server, and in the joined suite the real connector, on one machine with the
  simulated printer, sends its reports through the real front server into the log folder;
  no connector beside a real printer, and none on another computer, has sent a report yet.
- **What the wizard needs from printer delivery:** who sent a delivery job, a one-line
  description of the plate, when it ended and, for a failure, its layer; "stop following"
  accepted from the sender only; the printer's name as the printer itself reports it,
  sent by the connector when it is paired; the sliced file each delivery job used; a page's way to find its user's live delivery job and last
  print; and the time of a connector's last sync before it went offline, written once to the
  paired-printer record and cleared at its next sync (the recommendation of an item still
  open to the owner:
  [printer delivery's item](../../delivery/README.md#clearing-the-recorded-time-of-silence)).
  Each is built and joined against the simulated printer
  ([printer delivery's details](../../delivery/README-details.md#what-the-wizard-needs)).
- **Risks:** feasibility: everything printer delivery knows about the H2S beyond one
  status document is invented; the upload's TLS version, the format of the printer's file
  listing and the first status documents after a start command can each break delivery
  outright, and the timed rule after a start command rests on timings nobody has measured.
  The connector has never run on Windows, where the connector's computer is likely to be. What
  telemetry must report is what is hard to foresee on hardware nobody controls. Resources:
  the owner, the printer and the connector's computer together, and a relay the connector can
  reach from another computer, which has not been tried.

The security questions of this phase are answered in
[the architecture](../architecture.md#security): who may send to a printer, the pairing
code, the relay's secret key and its replacement, and showing who sent a print. What the
connector keeps on its computer is in
[printer delivery's details](../../delivery/README-details.md#a-connector-that-was-off).
The three of connector telemetry are answered in
[its design](../../delivery/README.md#connector-telemetry): the connector's token proves a report
comes from a paired connector, and a report without one is kept marked as unproven and counted
for its address; a report never holds the printer's access code, the token, a pairing code,
a file's contents or a path on the connector's computer; and its limits are a request every ten
seconds of at most fifty reports and 32 kilobytes, with sixty reports a minute and 5,000 a
day kept for each paired connector. (The printer's certificate is not a question: by design
the connector accepts any, as printer delivery's guide says.)

## Known future work

Not part of the phases, and in no order.

| Item | Why it waits, or what it needs |
|---|---|
| <a id="claude-changes-configurations"></a>**Claude changes filaments, profiles and printers** | Left out of the first version by the owner on Fri 2027-01-01: [Claude](../specs/2027-01-01-claude-prints-design.md) reads them all, to decide well, and changes only plates and prints. Later it could save a profile that printed well, add a filament from the catalog, import from Bambu Studio or Orca Slicer, put back an entry of the History, pair a printer connector and rename or move printers. Eight tools for this were built and taken out before the first release; they are in git at commit 27883be5. It needs the first version in use, and a decision on which of these Claude should do |
| <a id="printing-from-chatgpt"></a>**Printing from ChatGPT** | Asked by the owner on Fri 2027-01-01, for some time after [Claude prints with PenguinSlicer](../specs/2027-01-01-claude-prints-design.md), whose sign-in takes only Claude and Claude Code. Connecting by a code told in the chat was seen working in ChatGPT that day, with PenguinConnect. It needs: ChatGPT's sign-in accepted, with its own way of naming itself and its return address; a way for a design to arrive, since 3D Builds is Claude's (whether ChatGPT can make an STL or 3MF and send it to an upload address is not looked into); the words that name Claude, in the tools, the sentences, the screen and the documentation, said for the app in use; what ChatGPT asks the person before a print starts; and a trial of the whole way in the real ChatGPT |
| <a id="several-materials-in-one-part"></a>**One part of several materials, designed and printed by Claude** | Asked by the owner on Fri 2027-01-01, for some time after [Claude prints with PenguinSlicer](../specs/2027-01-01-claude-prints-design.md): a single part of two or more filaments with different mechanical properties (TPU and PETG is one example; a stiff with a tough one, or a wear-resistant face on a light body, are others), where Claude chooses which filament goes where, weighs how well the plastics stick to each other against locking them together by shape, and sees what each region of the design costs in print time, then changes the design. Hard to do where the CAD program and the slicer are apart. It needs: a plate printed with several filaments, where today it has one (the plate configuration, the slice, the choice of a filament source for each, the send and the start at the printer); reading a 3MF whose part has several bodies, each with its filament slot; the slice's time and grams told by region, by filament and for the changes between filaments; which plastics bond and print together (their temperatures included), from sources and then from test prints, with nothing claimed that was not measured; and which printers can feed a soft filament beside another, which is not looked into |
| <a id="use-without-onshape"></a>**Use without Onshape** | [Claude prints](../specs/2027-01-01-claude-prints-design.md) waits for it before everyone is let in and before the listing in Claude's directory: a person must be able to sign in, have a configuration to share with others and manage printers with no Onshape account. It needs a second way of signing in, a way to share a configuration that is no Onshape group, and, for a person who has used both, their two ids joined |
| <a id="adding-a-printer-through-claude"></a>**Adding a printer, and its access code, through Claude** | Left out of [Claude prints](../specs/2027-01-01-claude-prints-design.md): an access code typed in a chat or shown in a photo stays in the conversation at Anthropic, where one typed in the wizard is kept only on the connector's computer. It needs a way for the code to reach the connector without passing through the chat |
| <a id="asking-onshape-more-often"></a>**Asking Onshape more often which Onshape groups a user belongs to** | A user removed from an Onshape group can use its printers for up to 30 days more, in the wizard and through Claude, because each question costs calls of the yearly allowance of 2,500. It needs the app public at Onshape, which lifts that allowance, or another way to hear of it |
| <a id="part-settings-in-the-wizard"></a>**Part settings on the wizard's screens** | Claude can give one part its own infill, walls and other print settings. The wizard's code carries them, and no screen shows or changes them. It needs a design of where they stand on the Settings step and in the layer preview |
| <a id="picking-a-part-through-claude"></a>**Picking a part of an Onshape document through Claude** | A pick is a click in Onshape's page, which Claude does not have open. It needs a way to name a part by its document's address, the user's Onshape sign-in kept on the server, which PenguinSlicer does not do today, and calls of the yearly allowance |
| <a id="what-is-not-known-of-a-printer"></a>**A printer's measured accuracy, and the filament left on a spool** | Claude is told that both are not known. How far a surface prints oversize and the smallest gap that still slides need a test print measured for each printer, nozzle and filament, and a place in the configuration to keep the figures. The filament left is reported by some printers for spools of Bambu Lab's own and has not been looked into |
| <a id="other-prusa-models"></a>**Prusa models and parts not offered** | [The design of the models after the MK3S+](../specs/2026-12-29-prusa-filaments-and-models-models.md) (Tue 2026-12-29) serves the MK3.5, MK4, MK4S, MINI+, XL, CORE One and CORE One L. The INDX versions of the CORE One and CORE One L, the Pro HT90 and the iX need a profile in Orca. An XL's further tools and the multi-material unit need more than one filament on a plate. The seven models rest on Prusa's source alone: a first print on one is read from the log lines `prusa_stated`, `printer_state`, `prusalink_refused` and `prusalink_upload`. A model chosen wrongly is corrected by removing the printer and adding it again; a model that can be changed on the printer's screen may come later |
| <a id="high-flow-nozzles-for-the-mk35-and-mini"></a>**High Flow nozzles for the Prusa MK3.5 and MINI+** | Orca 2.4.2 has "HF" filament profiles and "High Flow" print settings for both and no printer profile, and does not say which nozzle they are for ([the design](../specs/2026-12-29-prusa-filaments-and-models-filaments.md)). It needs that nozzle's flow, from Prusa or from a user who has one. Until then such a nozzle is set as Standard and prints slower |
| <a id="bambu-lab-filaments-on-the-wrong-bases"></a>**26 filaments of Bambu Lab printers built on the wrong bases** | 156 filament profiles (AliZ, COEX and Overture) are Orca's Bambu Lab ones whose parent is in Orca's filament library. Orca finds everything above that parent in the library too; the catalog's build takes a base of the same name from the Bambu Lab tree instead. Found Tue 2026-12-29 while the same fault was corrected for the Prusa printers. The catalog's values against Orca's: plates at 90 °C where Orca has 100 to 105 °C (12 profiles), a flow ratio of 1 where it has 0.98 (10), a lowest speed when slowing down of 20 mm/s where it has 10 (55), air filtration on where it has it off (19), and Bambu Lab's start commands where it has none (156). The correction is the `library` lookup of `flatten_indexed`, already there for the Prusa printers; it changes what these filaments print with today |
| <a id="the-librarys-filaments-on-bambu-lab-printers"></a>**The filaments of Orca's library on Bambu Lab printers** | 155 catalog filaments, such as Prusament PLA and Elegoo's, fit Prusa printers only, though Orca offers its library's for every printer. It needs the same build for Bambu Lab printers, whose start commands, pressure advance and flow limit a library profile does not know, and the page's list of filaments read again at that length |
| <a id="a-prusas-camera"></a>**A Prusa's camera** | A camera attached to the Raspberry Pi is PrusaLink's. Needs its answers read in the connector and the relay's camera calls opened to a Prusa |
| <a id="the-search-for-a-prusa"></a>**The search for a Prusa whose IP address changed** | A Prusa tells its serial number only after signing in, so a search would send a proof of the password to every device of the network. Until there is a better way, the user types the new address, or uses a name such as `prusalink.local` |
| <a id="the-connector-on-a-raspberry-pi"></a>**The printer connector on a Raspberry Pi** | It could run on the Raspberry Pi that runs PrusaLink, so that a group with only a Prusa needs no other computer. The build makes the Linux program for x86-64 only: it needs one for ARM, a place among the downloads, and a way to start with the computer |
| **Taking Orca 2.5.x** | Orca 2.5.x packs the Bambu Lab profiles in a file the script building the profile catalog cannot read yet, so the slice service stays on Orca 2.4.2 until it can; the size of the work is unknown until the format is examined. Taking it includes checking by slicing whether it prints at the High Flow nozzle's speeds (see the next item). Since stage 1 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) (Thu 2026-12-17) the catalog holds every single-nozzle Bambu Lab printer type, so taking a version also means building the catalog, the offered list and the table of layers again from it, classifying its filament settings from its source, running the one-off slice of every printer type and nozzle again ([the record of 2.4.2's](../orchestration/catalog/records/2026-12-17-one-off-slice.md)), and slicing every built-in default profile against the previous version's G-code. |
| <a id="retiring-the-shapes-kept-for-pages-of-before"></a>**Retiring the shapes kept for pages of before** | Stage 1 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) (Thu 2026-12-17) keeps three shapes only so that a page loaded before its deploy goes on working: the configuration's format 1 read (`GET /api/configuration` without `shape=new`), the table of settings' format 1, and G-Flex PETG's own filament profile, which plates sliced before the deploy name. Stage 2 adds `GET /api/printer`. Each is retired only after the log shows 7 days without a request: `make -C front log ARGS="--report kept-routes --since 7d"` counts them (the walk after each deploy asks both kept shapes and is left out of the count, so the walk moves to the new shapes before they go). G-Flex PETG's own filament profile goes in the release after the configuration's format 1 read. |
| <a id="profiles-for-the-real-printer"></a>**Profiles for the real printer** | The built-in default's PETG profiles were made for the robot's kinds of part on Sun 2026-12-06 (Structural, Pulley, Mount, Draft: Orca's stock process profiles with overrides, [the research](../research/2026-12-05-print-profiles-for-robot-parts.md)); they wait for the owner's test prints at the H2S. Generic PETG's flow limit of 12 mm³/s holds the walls and infill to about 65 to 110 mm/s, far below what either nozzle's speeds ask, so the High Flow speeds below do not arise for PETG. What is left: PLA, which still has Orca's stock profile; cooling, a filament setting, which a profile's filament changes can hold since stage 1 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) (Thu 2026-12-17) and which a profile's advanced settings and advanced settings' Filament tab edit since its stage 3 (Sun 2026-12-20; see "Cooling for stronger PETG layers" below); and the H2S's 0.8 mm nozzle, on which Orca 2.4.2 refuses every built-in default profile, since each turns supports on ("Organic support tree tip diameter must not be smaller than support material extrusion width."; each slices with supports off, and on the 0.2 mm nozzle). No setting of Orca's printer profile bounds it, so the slice service's check cannot catch it before Orca does: once a nozzle can be chosen (that plan's stage 2), a user who slices a built-in default profile for the 0.8 mm nozzle is refused at the Preview step with the sentence that the slicer cannot use these print settings together on this printer. The profiles' supports need a form that holds on that nozzle, or the built-in default must say which nozzles each profile is for. That work must settle the High Flow speeds: the printer has High Flow nozzles, and five of the sixteen stock process profiles give some walls and infill a faster speed for the High Flow nozzle that the pinned Orca 2.4.2 does not use, slicing at the standard nozzle's speed instead (outer wall 120 mm/s, not 500, at 0.30 mm), so the real profiles must print at the High Flow speeds. Orca's own release notes for 2.5.0 and 2.5.1, read on Wed 2026-12-02, say that 2.5 brings from Bambu Studio a choice of Standard or High Flow for each nozzle, with speeds and motion limits set for each flow type, and that 2.5.1 keeps Standard and High Flow values apart in the process and printer settings; this is not verified, since nobody has sliced with Orca 2.5 here and the notes do not list which speeds are kept for each nozzle. The speeds are checked by slicing when Orca 2.5 is taken and again when the real profiles are made ([the owner's feedback on the phase 2 review, item 28](../phase-2-review-feedback.md#28-the-high-flow-speeds-orca-does-not-use-to-be-raised-when-the-real-profiles-are-made)). |
| **One profile for Mount and Structural** | Asked by the owner on Sun 2026-12-06. The built-in default's Mount and Structural PETG profiles are so close that a user gains little from choosing between them; they are to be made one. It needs the two compared setting by setting, the name kept, and the built-in default, its examples and tests changed together. |
| **Profiles for the filaments the owner has, and a better PLA profile** | Asked by the owner on Sun 2026-12-06. The built-in default has no profile for Polymaker PA6-CF or for TPU 95A, both of which the owner prints with, and its PLA profile is still Orca's stock one. It needs each filament's settings researched (PA6-CF's drying, nozzle and enclosure needs; TPU 95A's slow, low-retraction printing) and checked by test prints at the H2S, as the PETG profiles were ("Profiles for the real printer" above). The owner's ordinary PETG spools are Polymaker PETG, the new formula that replaces PolyLite PETG (the owner, Mon 2026-12-14), sliced today with Generic PETG; the printer reports them as PolyLite PETG, the entry its screen gives a slot set to PETG. Polymaker's figures for it differ from Generic PETG's most in the fan (30 to 50 percent against 40 to 90) and the flow limit (20 mm³/s against 12; with Polymaker's flow limit, temperature and fan, Orca's estimate for a bearing block falls from 3 h 21 min to 2 h 56 min), [Polymaker's ordinary PETG, for comparison](../research/2026-12-13-g-flex-petg-profile.md#polymakers-ordinary-petg-for-comparison). The owner decided on Mon 2026-12-14 not to add a filament profile for it now; the entry "Cooling for stronger PETG layers" below stands. |
| **Arrange packing shadows** | Arrange packs each instance's footprint, so it never nests one part in another's hollow, while the placement check measures shadows and lets a user nest parts by hand ([The spacing rule: shadows](../../contracts/plate-configuration.md#the-spacing-rule-shadows) defines the two). Packing shadows would let Arrange nest parts too; it is a much larger piece of work than packing footprints. |
| **A better estimate of slicing time** | The slice service's estimate of a slice's seconds is right only to within about a factor of two on the plates it was fitted to and five times over on the 100 spacers, so the wizard shows no time left; the estimate is still logged. Fitted again to the slices logged on the hosted service, a time left could come back if it proves accurate ([A slice job's reports](../../contracts/progress-report.md#a-slice-jobs-reports)). |
| **Changing an uploaded part's units without uploading it again** | An uploaded file is read in inches or millimetres as the Parts step's choice stood when it was uploaded, and a part read in the wrong units is the wrong size, often too large for the plate. Today the fix is to remove the part, change the choice and upload the file again. A user should be able to switch a part already uploaded between inches and millimetres where it sits (asked by the owner, Sat 2026-12-05). It needs design: [a part's units](../../wizard/README.md) are a label that travels with it, so the change touches the part's size on every step, its instances already placed on the plate, and the slice service's check of its size. |
| **What starts a deploy** | Nothing does yet: an agent or the owner runs the deploy command after a merge. The owner is to talk with the co-lead who owns the Railway project and then decide (said Sat 2026-12-05); come back to it then. The options, what each needs and how far a token can be limited are in [the design's section](../specs/2026-12-05-phase-3-hosting-design.md#the-owners-choice-what-starts-a-deploy). |
| **Cooling for stronger PETG layers** (an experiment, then a change to the built-in default to consider) | The part-cooling fan runs at 40 to 90 percent for Generic PETG, and every source agrees a high fan weakens PETG across its layers; the owner kept the fan as the filament profile has it (Sat 2026-12-05) until a print shows what less fan gains. The experiment first: print a Structural bearing block as the profile makes it and a second with the fan lowered at the printer, break both across the layers by hand, and compare. If the second is clearly stronger, the strength profiles of the built-in default take less fan (the fan's least and most speed, the overhang fan) as filament changes. A profile can already hold them: since stage 3 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) (Sun 2026-12-20) any user changes a profile's filament settings in its advanced settings or saves them with Save as profile, so an Onshape group can try less fan without a release; what waits is the experiment and the change to the built-in default it would justify ([Cooling for stronger layers](../research/2026-12-05-print-profiles-for-robot-parts.md#cooling-for-stronger-layers)). |
| **One uptime monitor for PenguinSlicer and the statbotics mirror** | Recorded with the owner's decision of Tue 2026-12-15 that PenguinSlicer shares the owner's Sentry organisation with the statbotics mirror. Sentry's free plan gives the organisation one uptime monitor, which calls the mirror's failure check, so nothing outside PenguinSlicer notices that it is down. It needs one address the monitor calls that answers for both services' failure checks, and a decision on which service serves it; or a Sentry organisation of PenguinSlicer's own. The owner's word: not to worry about it for now. |
| **The regular look for errors, run by itself** | Asked by the owner on Tue 2026-12-15, and not part of the work on Sentry: [the regular look for errors](../error-looks.md) is started by the owner today and is to run on a schedule in Claude Code's cloud (its remote environments), with no session of the owner's open. A look reads Sentry first, with the deploy command's Sentry commands, and the log bucket for the figures of slicing ([the command](../../.claude/commands/error-look.md)). It needs: the credentials that read Sentry and the log there, limited to reading (the agents' Sentry token also creates projects and resolves issues, and a look resolves the issues whose fix has shipped, so either the look keeps that step and the token, or a person resolves them); where a look's ledger entry, its plan entries and its small fixes go when no person is present (a pull request the look opens, and whether it merges it); and what tells the owner that a look found a fault, beside Sentry's own mail for a new issue. |
| **Slow-request thresholds moved** | Set by [the Sentry design](../specs/2026-12-15-sentry-design.md#slow-requests), built Wed 2026-12-16. The front server's thresholds for a slow-request line (a page's ordinary request 1 s, the page's first load and the sign-in trip 2 s, an upload 10 s, a call to Onshape 5 s, and five more types) were chosen before any request was measured at Railway. After two weeks of summary lines in Sentry, each type's threshold is moved to where the summaries show the bulk of its requests (`make -C deploy requests HOURS=336`), so that a slow line marks a request slower than usual rather than every request of a type. It is one setting of the front server, changed in `deploy/settings.toml` by pull request; it needs the two weeks of summaries, which start with the first deploy that carries Sentry. |
| **The relay's rounds judged failing, not only late** | Built Wed 2026-12-16 as a stated limit: the front server's failure check judges the relay's rounds late (no round finished for 60 s) and never failing. A round that keeps failing finishes none, so it turns late after 60 s, and each failed round is already its own Sentry error, under the repeating rule. The joints report's `failing` therefore shows such a relay as late, not failing. Judging it failing needs a seam the relay does not offer: whether its last round failed, beside the moment of its last finished round, which [the relay and its caller](../../contracts/relay-caller.md) would gain as an addition. It waits until a monitor or a person needs to tell the two apart. |
| **The calibration run against the real Sentry** | Built Wed 2026-12-16 and run that day as far as step 3, which sent and read back every sender's test error and line and corrected the deploy command's stand-in ([the record](../orchestration/sentry/records/2026-12-16-calibration.md)); step 4 (the work folder's survival) ran that day at 06:35 PT and showed the slice service's work folder outlives a killed process at Railway; resolving the test issues is still to run. The run is a set of commands outside every suite, run by an agent after the first deploy that carries Sentry ([the plan of the build](2026-12-16-sentry-plan.md#the-calibration-run)): it compares the deploy command's stand-in for Sentry, and what the two services believe of it, with the real one. It settles, among others, that the organisation takes a third project, that a log line as the services build it is kept, that Sentry mails again for an error on a resolved issue, that the organisation token names the organisation and the host, that a service at Railway sends after a request is answered, and whether the slice service's work folder survives Railway restarting its container. It records shapes and counts only, read by a second agent before they are committed; no command reads the alert's history ([the entry below](#reading-the-alerts-fire-history)); the owner's mailbox showed that a reopened issue mails again. |
| <a id="reading-the-alerts-fire-history"></a>**Reading the alert's fire history** | Found missing at the calibration run of Wed 2026-12-16: an error on a resolved issue reopened it (seen), and the owner's mailbox showed afterwards that such a reopened issue (Sentry's "regressed") mails again, and that an issue resolved within a couple of minutes of its error, as a test error's issue was, can get no mail at all ([the hosting guide's "Sentry"](../guides/hosting.md#sentry)). An agent still cannot read either, since no command reads when the mail rule `penguinslicer: mail on a new issue` fired or for which issue. Sentry's public interface documentation (read Wed 2026-12-16) offers no fire history for a workflow or an issue alert: its "Fetch an Alert" (`GET organizations/<org>/workflows/<id>/`) gives a field `lastTriggered`, which it does not define, and "List an Organization's Open Periods" gives an issue's or a detector's open periods, not the mails. The rule's group history (`workflows/<id>/group-history/`), which `sentry-calibration` asks for its shape only, is not documented. Not known: whether `lastTriggered` moves when the rule mails for a reopened issue, and whether the group history answers for this organisation. What it needs: a calibration run that reads `lastTriggered` (and the group history's shape) before and after an issue is resolved and reopened, compared with what the owner's mailbox received, with each test issue resolved only after its mail arrived (an issue resolved within minutes of its error may never mail); then, if one of them follows the mails, a read-only command that prints it. Until then the owner's mailbox is the only record of a mail. |
| <a id="plate-in-the-users-words"></a>**"Plate" refused for the user's work** | Asked by the owner on Wed 2026-12-16. The page does not use the word "plate" for the user's work ([Rules](../../contracts/error-report.md#rules) of the error report's contract), but a few built sentences still say it, such as the count under the Parts step's list ("8 parts, 16 instances on one plate.") and "This plate is too large to slice." The work: reword every built sentence that says it for the user's work, in the words the rule gives (parts, what can be printed together), then make the contracts' word check refuse "plate" in a sentence a user reads, with the planted cases in its self-test and the components' word tests. It waits because it changes built screens: the mockup's wording, the screens' pictures and the tests that quote those sentences change with it. |
| **Returning to PenguinCAM** | A possible direction, not decided, which the design keeps open ([The repository](#the-repository)). |
| **Permissions inside a group** | Every user of a group may edit its configuration, pair its printer and send a print from anywhere. Limits are added if a group needs them. |
| **A group's own label for a filament source** | Asked for on Sun 2026-12-06 after the first use with an AMS: spools without a tag show whatever a person set on the printer's screen, which was wrong for every slot (three black spools and a white one shown as red, white, yellow and grey), and the printer's list has no entry for some filaments (Polymaker G-Flex PETG). A user would type what is really in a slot in the printer details; it is shown beside the printer's own label and kept for the group until the slot's spool changes. It needs design: how PenguinSlicer knows a slot's spool changed, and whether the label takes part in the plate's check of its filament. |
| **The Send step's preselection when two filament profiles of one material are not interchangeable** | Recorded with [the design of Polymaker G-Flex PETG as a filament](../specs/2026-12-13-g-flex-petg-filament-design.md#the-send-step-and-the-g-flex-spool) (the owner, Mon 2026-12-14). The preselection rule takes, among the filament sources of the plate's material, those reporting the plate's own filament profile first, and within either group the loaded one, else the first AMS slot, else the external spool; a source of the plate's material gets no warning. G-Flex PETG beside ordinary PETG is the first case where that is wrong: the printer's list has no entry for G-Flex PETG, so its slot reports some other PETG; the H2S unloads after a print from the AMS (seen Sun 2026-12-13), so nothing stays loaded and every PETG plate, G-Flex or ordinary, preselects the first PETG slot in order, the G-Flex slot only when it comes first or is loaded by hand; and the user checks the preselected source at every send. Two options, neither built. First, no preselection when no filament source reports the plate's own filament profile, so the user always chooses; it costs a choice on every send of a plate whose filament profile no slot reports, which today is every ordinary PETG plate unless a slot is set to Generic PETG. Second, the printer told a spool's real filament: the connector sets a slot's filament profile id (`PMPE20`) with a new command of its own, and the page gains a place to set a slot. It needs a calibration run at the H2S first, to see whether the printer keeps a filament id its own list does not hold and what its screen then shows. Either waits for what the log's report of sends shows of real preselections and of the sources users changed them to. Once G-Flex PETG is a profile of the built-in default over Generic PETG ([profiles an Onshape group makes for itself](../specs/2026-12-15-group-profiles-design.md#g-flex-petg-a-profile-of-the-built-in-default)), its plate still carries Polymaker's id `PMPE20` and preselects as it does today, and the report of sends names it by the configuration's names. |
| **The last print's ending, seen at the real printer** | Built on Tue 2026-12-08 against fakes and the simulated printer ([Where things stand](#where-things-stand)): the icon never reads Failed, and how the last print ended is a badge while it is news and a line in the printer details. What waits is real use: a print that fails by itself, never seen at the printer, and the other readings [its build plan](2026-12-08-last-print-ending-plan.md#what-stays-believed-after-the-build) lists as believed, each with the log line that settles it; [the session at the H2S](../guides/session-at-the-h2s.md#the-last-prints-ending-and-the-printers-state) lists the cases a person can make. The pictures of the icon's and the details' new screens beside the mockup are not drawn yet. |
| **Advanced settings turned off for some users** | Asked by the owner on Sun 2026-12-06, with profiles made and edited from advanced settings, which stage 3 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) built (Sun 2026-12-20: Save as profile, a profile's screen and its advanced settings). What is left: an administrator may want advanced settings hidden from the users of the Onshape group who are not administrators, so that they print with the Onshape group's profiles only. It needs design, with "Permissions inside a group" above: who is an administrator once not every user is, and what a user without advanced settings sees of a profile's settings. |
| **Printers at users' homes, reachable only some of the time** | Asked by the owner on Sun 2026-12-06. [Several printers](../specs/2026-12-15-several-printers-design.md), built in stage 2 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) (Thu 2026-12-17), gives an Onshape group several printers on several printer connectors, each named, chosen on the Settings step and at the Send step, and shown Not connected while its printer connector is offline. What it leaves: who of an Onshape group may send to which printer (a printer at someone's home is not everyone's), and whether a sliced file may be sent to wait for a printer that comes back later. Printers at users' homes are also the chance to try other models and other makers' printers (the owner, Sun 2026-12-06): each is a calibration run of a believed model, as [First prints on a new model](../user/pages/printer-models.md#first-prints-on-a-new-model) says, or of the entry "Printer adapters for other brands" below. |
| **A queue of plates, started one after another at the printer** | Asked by the owner on Sun 2026-12-06. Users should be able to send several plates to a printer to wait in order; when a print ends, a person at the printer takes the finished plate off, puts an empty one on and confirms, and the next plate starts by itself. It needs design: where the queue lives and who may reorder or remove what is in it, how the person at the printer confirms that the plate was changed (at the printer's screen, on the printer connector's computer or in PenguinSlicer on a phone) so that no print ever starts onto a plate still holding parts, what happens to the queue when a print fails or is stopped, and how it sits with several printers (the entry above). |
| **A print from an AMS, seen at the real printer** | An AMS 2 Pro was fitted to the H2S on Sun 2026-12-06 and its status was read from the log in a calibration run: the unit, its four slots, an empty slot, a spool without a tag, the loaded source and the external spool beside it all read as believed, and are now marked seen. The first print from a slot, the AMS's first, ran on Sun 2026-12-13 and is seen too ([what the H2S sends](../orchestration/printer/h2s-messages.md#the-first-print-from-the-ams-read-on-sun-2026-12-13)): the printer drew from the slot named, and unloaded it at the end. Still unseen, each needing real use with a printer connector running: a print from another slot, a filament change during a print, a slot that runs out, a spool with a tag, an AMS HT, a second unit. The printer's messages in the log correct the reading tables and the simulated printer's scenarios. |
| **A test routine for clicks in very complicated assemblies** | Asked by the owner on Sun 2026-12-06. Many teams publish their whole-robot Onshape documents. The owner opens several such documents from different teams and clicks parts of every kind in them: parts deep in sub-assemblies, parts of linked documents at versions, instances a pattern made, configured parts and standard content. The routine shows whether a click reliably becomes the right part. Each failure is read from the panel's story in the log, and it corrects the reading tables and the fake Onshape, as a calibration run does. Every click there spends calls from Onshape's yearly allowance, so the routine is planned against what is left of it. |
| **The fixes after the second use, seen in real Onshape** | Deployed on Sun 2026-12-06 and held only by tests against the fake Onshape. Three things wait for real use in a very large assembly: a click on an instance whose id begins with `I` (believed to be an instance a pattern made; the click's `pick` line shows whether the part arrived or where the walk stopped), a bill of materials slower than a minute (the row should say it is still waiting and the part should arrive with no second export), and three clicks in quick succession (fetched at once, the list in click order). Each is read from the panel's story in the log; a difference corrects the reading tables and the fake Onshape, as a calibration run does. The entry above covers the same ground more widely. |
| **Which calls Onshape counts against the yearly allowance** | Believed, not seen: that a renewal of the tokens is not counted, that the download after an export's redirect is not counted, and that an answer of `500` is not counted (the last has indirect evidence). The owner's reading of the allowance in Onshape's developer portal was 257 of 2,500 on Sun 2026-12-06 about 08:22 PT. It needs the owner's next reading, set against that one and the log's count of calls since (the log's report `onshape`); the result corrects the count in [the front server's guide](../../front/README.md#onshapes-yearly-allowance-of-calls). |
| **A loop guard for the printer connector, the slice service and the buckets** | The loop guard stops a runaway repeat at the page's three primitives that send and at the front server's one call to Onshape (the standing requirement "Retrying"). The printer connector's requests to the relay and to the printer, the front server's requests to the slice service and both components' calls to the buckets have no such guard, because none of them passes through one shared function where a guard could sit. It needs, for each, one place every call passes, a ceiling far above honest use, and the same single `loop_guard_tripped` line; a loop in a page's code that never yields cannot be caught by any guard in the page. |
| **Onshape's wait kept across a restart** | Found by the review of the public beta (Tue 2026-12-29). The front server holds in memory until when Onshape asked it to wait for a user ([Onshape asking to wait](../../contracts/onshape-front-server.md#onshape-asking-to-wait)), so after a restart inside a wait, a page loaded again asks Onshape once before the time; an open page and a sign-in keep their wait. It needs the wait kept in the user's sign-in cookie, as a sign-in's wait is kept in a cookie of its own. |
| **A test with each of the owner's nozzles** | Asked by the owner on Sun 2026-12-06. Stage 2 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) (built Thu 2026-12-17) gives each printer a list of nozzles, kept on its screen in the Printers section, and slices for the nozzle chosen on the Settings step, standard nozzles and other diameters among them, with Send waiting for the nozzle swap; profiles take their Orca print settings from the table of layers for each printer type and nozzle. The owner has about four different nozzles for the printer, among them the 0.4 mm nozzle that came with the H2S (believed standard; the printer's report of its nozzle says which once it is fitted), and PenguinSlicer has printed with one. Every built-in default profile is refused by Orca on the 0.8 mm nozzle ([the entry above](#profiles-for-the-real-printer)). What it needs: a warning for a filament whose vendor advises against a kind of nozzle (Polymaker advises a standard nozzle for G-Flex PETG), which belongs with this feature, when the user can act on it, and not before ([the design of Polymaker G-Flex PETG as a filament](../specs/2026-12-13-g-flex-petg-filament-design.md#the-g-flex-filament-profile), "The standard nozzle"). Each nozzle needs its own test: profiles sliced for that nozzle, a real print with it at the printer, and the nozzle as the printer reports it in its status checked against what the Send step allows (Send waits while the nozzle fitted is not the one the plate was sliced for); [the session at the H2S](../guides/session-at-the-h2s.md#several-printers-and-the-new-nozzles) lists the first two. It is a calibration run: the printer's messages in the log correct the reading tables. |
| **Whether the plate is clear when a print starts** | Asked by a tester on Sun 2026-12-06. The H2S has its own detection of foreign objects at a print's start, a setting of its firmware documented by Bambu Lab (the X1C has none); no field of its status and no option of the start command controls it, and its fault codes are already in the relay's fault table. The requirement: find out at the real printer whether the setting is on and what the printer reports when a print starts on a plate that is not empty; then show that fault plainly, and say in the line about a clear plate whether the printer checks by itself. Since Wed 2026-12-23 a user can look for themselves: [Show the camera](../specs/2026-12-22-printer-camera-design.md) takes one picture of the plate, built against the simulated printer and not yet tried at the H2S. PenguinSlicer judging the picture itself is not built. |
| <a id="the-build-plate-the-printer-detected"></a>**The build plate the printer detected** | The [Build plate menu](../specs/2027-01-01-build-plate-design.md), built Fri 2027-01-01, sets what a slice is for and what the start command tells the printer to expect; PenguinSlicer does not know which build plate is on the printer. The H2S checks the plate after the start and pauses when it differs, and a field of its status (`device.plate.cur_id`) may name the plate it detected (both believed, not documented). What it needs: a print started at a real printer with another build plate on it, and the printer's messages read from the log. Then the Settings or the Send step can say which build plate is on the printer, as they do for the nozzle, and a pause for the wrong one is reported plainly. The same print shows whether the start command takes the words of the build plates other than Textured PEI, which are believed. |
| **Other Bambu Lab models, seen at a real printer** | [Sending to other Bambu Lab models](../specs/2026-12-15-other-bambu-models-design.md) is built in stage 2 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) (Thu 2026-12-17): one reading for every model, the family table of the X1, P1, A1, P2S and H2 families, the standings, and the refusals and warning at Send. Every cell of the table but the H2S's is believed. What waits is the first printer of each model: its messages in the log bucket (the Sentry error "model not yet seen" says when one first reports), [First prints on a new model](../user/pages/printer-models.md#first-prints-on-a-new-model) followed at the printer, and a record made from [the template](../orchestration/printer/model-messages-template.md), from which a calibration run corrects the model's rows and marks the model seen. Two things are left unbuilt there: the fault sentences of the X1, P1 and A1 ([the entry below](#fault-sentences-for-the-x1-p1-and-a1)), and the added step "Check that LAN Only Mode and Developer Mode are on." of the refusals of an upload and of a start the printer did not show, which the design gives and the error table does not hold yet. |
| **A print on a raft, seen at a real printer** | [Bed adhesion](../specs/2026-12-23-bed-adhesion-design.md) offers a raft since Wed 2026-12-23, sliced with the real Orca and never printed. A first print looks at whether a small part holds, how the raft comes off with the gap it is given, and how the face that lay on it looks. The gap and the number of layers are the values to change if it does not. |
| **Making the Onshape app public** | It lifts the yearly allowance of calls to Onshape. |
| **The development copy inside Onshape's panel** | On one machine the front server is plain HTTP and its cookie is not of the kind a browser sends to an embedded page, so the development copy cannot be signed in inside real Onshape's panel; phase 4 is tried on the hosted service. It needs a secure local address and the embedded cookie on one machine, as PenguinCAM's development server has ([the design of phase 4](../specs/2026-12-06-phase-4-onshape-panel-design.md#outside-this-phase)). |
| **A sign-in in Onshape's panel the user never sees** | The panel signs in through the Connect button and a small window, once in a browser. Whether the trip to Onshape can be made inside the panel without the user seeing it is not known and was not tried; the first use's record shows what Chrome allows the embedded page. |
| **Exporting an over-size part again, more coarsely** | A part whose STL passes 7.5 MB is refused with a sentence asking the user to simplify it. A second export with coarser tolerances could bring it under; it costs a second export's calls, and how coarse is acceptable needs a measurement on real parts. |
| **Adding every part of an assembly at once, with its counts** | Phase 4 adds the one part a user clicks. Adding a whole assembly needs its definition read for every part and instance, with the quantities, and a design of what the Parts step shows while many parts arrive. |
| **A part's quantity read from an assembly** | A click adds one part with quantity 1, and a second click raises it. Reading how many instances an assembly holds would set it at once; it waits for the item above. |
| **A keep-alive for the panel's sign-in** | Onshape's access token lasts an hour and the front server renews it when a call needs it. If the log of real use shows sign-ins lost to a renewal token that ran out, a periodic renewal while the panel is open would keep it; nothing is built until the log shows the need. |
| **Reading a Part Studio's configuration when the address gives none** | If Onshape leaves the panel's configuration unfilled, a configured Part Studio is exported in its default configuration, and the pick's line says the configuration was unfilled. Reading the element's configuration costs one more call; it is built if the log shows Onshape leaves it unfilled. |
| **Keeping fewer printer messages** | Asked by the owner on Tue 2026-12-15. A paired printer connector passes on every message of its printer, whole, into the log bucket, up to 1 GB a day for one printer connector, because that record is what a calibration run reads while a printer's behaviour is still being learned. As each model's readings move from believed to seen, less of it is needed, and what is kept is cut back to what a problem reported from real use could still be understood from. It needs: a rule for what is kept of a model whose readings are seen (which messages, which fields, how long), with the whole record kept for a model not yet seen; and the change made in the relay's table of what the printer connector leaves out, so that it is data and not code. |
| **An asynchronous server for the held wait** | The front server spends one thread on each idle connector, which limits how many connectors it serves; one route moves to a small asynchronous server when the number of connectors calls for it ([the front server's guide](../../front/README.md#how-many-users-at-once-and-what-happens-when-the-threads-run-out)). |
| **A pool of slice service processes, sized by how busy slicing is** | Asked by the owner on Sun 2026-12-06. The figures exist since Mon 2026-12-07: the log's report of slicing says how many slice jobs ran, how many waited behind another, the longest wait and the longest slice, and [the regular look for errors](../error-looks.md) reads it. If slice jobs wait often, more than one slice service process, and possibly a pool that grows when slice jobs wait and shrinks when none do, sized for the least cost that keeps the wait short. It needs design: a slice job lives in the memory of the slice service process that accepted it, so the front server must keep sending a slice job's requests to its own process; what starts and stops a process at the host and how fast; and what a user is told while a process starts. The entry below is the same change seen from the design. |
| **More than one slice container** | The design has one. |
| **The documentation page on keeping the printer connector running, tried on each system** | Asked by the owner on Mon 2026-12-07: the documentation page [Keep the printer connector running](../user/pages/run-the-printer-connector.md), which the printer details' steps link to instead of giving a command. What waits: every command on Windows, the starts at sign-in (Task Scheduler, a login item) and whether a new Local Network permission on a Mac needs Terminal quit and opened again are untried; what happens when two copies of the printer connector run at once is not known, and nothing stops a second copy. Each is tried at a real computer and the page corrected. |
| <a id="browsers-other-than-chrome"></a>**Safari, Firefox and Brave, first real use** | Opened to these browsers on Wed 2026-12-23 from their documentation alone. The log shows each first use: `panel_page` names the browser, and `panel_storage_access` says whether it gave the panel its sign-in. Open: whether Brave's panel should be able to sign in, which would need a change to the cookie ([the choice](../research/2026-12-23-other-browsers.md#open-choice-signing-in-inside-onshape-in-brave)). |
| <a id="the-help-overlay-inside-real-onshapes-panel"></a>**The help overlay inside real Onshape's panel** | Done: first used in real Onshape on Tue 2026-12-22 by the owner. The log shows `screen_help_opened` on the Parts step, the Settings step and advanced settings in a panel about 600 px wide, `screen_help_link_followed` twice, and `docs_page` with `from` `help` for `parts-step` (08:49 PT) and `advanced-settings` (08:50 PT), so the overlay opens in Onshape's frame and its link opens the documentation page in a new tab. The owner's feedback from that use (navigation on the site, the overlay wider in a wide panel, one type scale, table layout, one quoted style for messages) was built the same day. |
| <a id="the-documentation-open-to-search-engines"></a>**The site open to the crawlers that train AI models** | The landing page and the documentation are open to search engines and to AI agents that read a page for somebody (Fri 2026-12-25). Crawlers that collect text to train AI models (GPTBot, ClaudeBot, CCBot and others) are answered `403` by Cloudflare, by a setting of the whole `popcornpenguins.com` zone, which also serves the Popcorn Penguins' website and is not PenguinSlicer's to change. It needs the owner's word and a change in Cloudflare's dashboard ([the overview](../documentation-overview.md#search-engines)). |
| <a id="the-documentation-pages-look"></a>**The documentation pages' look** | The other of the owner's two choices of [the design](../specs/2026-12-21-documentation-design.md#the-look-of-the-documentation-pages), built as recommended (Mon 2026-12-21): the pages are light, in the wizard's colours and type, read from its style sheet when the stylesheet is rendered, so the pictures of the panel sit on the panel's own colours; the dark house style would make them look like project documents. Changing it is the renderer's stylesheet alone. Not known: how the pages look to readers outside the project, whom the cold reader of the build stood in for. |
| <a id="a-filaments-21st-profile"></a>**A filament's 21st profile** | Found by the documentation's fix pass (Mon 2026-12-21): the front server refuses a save that gives a filament more than 20 profiles (`configuration.within_limits`, rule 4) as `front.configuration_invalid`, a failure of the service, so the user reads "Something went wrong inside PenguinSlicer."; the page turns Add a filament off at 20 filaments with its own sentence but leaves Add a profile and Save as profile on at 20 profiles. [Filaments and profiles in the configuration area](../user/pages/filaments-section.md#add-a-profile-and-remove-this-profile) says so. What it needs: Add a profile and Save as profile off at 20 with a sentence of their own, as Add a filament is, and the documentation's sentence removed. |
| <a id="the-layer-preview-picture-of-three-instances"></a>**The layer preview's picture of three instances** | The documentation's pictures `preview-result` and `configuration-changed` show the summary's 2 parts and 3 instances over a layer preview of one hex spacer, since the scene's sliced file is the committed `wizard/tests/sliced/spacer-1.gcode.3mf` and a sliced file of the scene's bracket and pulley needs the real Orca, which the documentation's build did not run (the review of the whole build, S4). What it needs: one run of the real Orca, under its lock, slicing the scene's three instances into a sliced file committed beside the spacer's, and the scene serving it. |
| **More pictures in the documentation** | Wished for by the writers of [the user documentation](2026-12-21-documentation-plan.md) (Mon 2026-12-21), none required: the printer connector's window as it runs, for the page [The printer connector](../user/pages/printer-connector.md); the Connect page in Onshape's panel, for the page on signing in; and the view tips' box open, for the page on the Layout step. The pictures command takes only screens of the built wizard against the fake front server, so the first needs a way to picture a terminal window with made-up names and its text checked as the command checks a picture's, and the second a picture of the panel inside the fake Onshape's page. |
| <a id="a-plates-nozzle-chosen-before-the-printers-first-report"></a>**A plate's nozzle chosen before the printer's first report** | Found by the joined suite on Mon 2026-12-21 ([the record](../orchestration/documentation/build/join.md)), in the page's code, the same on `main`: the page takes a plate's printer and nozzle the moment the printer first appears in the printers list (`plate-target.js`, `settleTarget`); when the printer's first report, which names its nozzle, has not yet reached the relay, `defaultNozzle` (`printer-choice.js`) falls back to the printer type's first nozzle, 0.2 mm standard, and the plate keeps it for good, since the type offers it. A user who adds a printer and starts a plate before its first report gets a plate sliced for the smallest nozzle, and Send held for a nozzle swap. On a busy machine the joined suite's two printer walks of `test_browser_printer.py` fail this way (two of three whole runs that day); a wait in the test does not cure it, since the nozzle is chosen before. The fix is the wizard's: a nozzle chosen by default while the printer's was unknown follows the printer's report once it is known. A change of the page's behaviour, for the owner to decide. |
| **A connector that installs itself to start at boot** | Starting the connector is the job of whoever runs its computer. A later version may make it a single file that installs itself. |
| **Printer adapters for other brands, the preview image on the printer's screen, file names that say which part and when** | Each is new design, described in the [first hardware test notes](https://github.com/chondl/PenguinCAM-notes/blob/main/handoffs/2026-10-09-printer-relay-first-hardware-test.md). |
| **Renaming "group" to "Onshape group" everywhere else** | Decided by the owner on Wed 2026-12-16: "group" alone is too generic a name across large files and several documents, so the six specs of [before other Onshape groups use PenguinSlicer](2026-12-15-before-other-groups.md) and that document write "Onshape group" in full. The words a user reads on the page say "Onshape group" too, built sentences included: reworded in stage 1 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) (Thu 2026-12-17), and held by the contracts' words check, which refuses "group" alone in a sentence a user reads. What is left here: the earlier specs, records and guides, CLAUDE.md, the components' guides, the contracts' prose and the code's names (such as `config/<group>.json`, the field `group`, "the current group"). It waits because renaming contract fields and code names touches every component, its examples and its tests at once, and is a change of its own. |
| <a id="one-nozzle-of-a-two-nozzle-printer"></a>**One nozzle of a two-nozzle printer** | Decided by the owner on Wed 2026-12-16, in place of the entry on two-nozzle printers: an H2D (and later the H2D Pro and X2D) used as a single-nozzle printer on its **right** nozzle, the printer's main one, not the first in Orca's numbering. Until then those models are neither sliced for nor sent to, and one added shows as not supported in the configuration area only ([sending to other Bambu Lab models](../specs/2026-12-15-other-bambu-models-design.md#which-models-and-what-each-rests-on)). **What is known** ([the brief](../orchestration/before-other-teams/one-nozzle-of-two-brief.md), read in Orca 2.4.2's files and source on Wed 2026-12-16): nothing recorded forbids it, the earlier omission being a choice of scope; Orca ships the H2D's own profiles (its 0.4 mm machine profile with two nozzles, 32 print settings, 284 filament profiles), none in the catalog; Orca's lists put the left nozzle first and name the right one main (`master_extruder_id` 2), whose reach on the 350 mm bed is x 25 to 350, so 325 mm wide; which nozzle a filament uses is Orca's `filament_map`, but whether Orca's command line takes it was not found; the start command the H2S takes names no nozzle, and the relay reads the printer's current extruder and the first external spool, which on an H2D may be the other nozzle's. **What only a real H2D can show:** which nozzle prints when the start names no nozzle; whether it takes the H2S's start and a sliced file whose filament map names the right nozzle; the shape of its status (each nozzle's report, which external spool is which, which AMS feeds which nozzle); whether the nozzle it calls current before a start is the one that prints; its fault codes. **The work:** the catalog takes the H2D's profiles for the right nozzle's area, the slice maps the one filament to the right nozzle, the list of nozzles and the nozzle check read the right nozzle, the Send step lists the right nozzle's sources, and the start names it if the printer needs that. Every reading would be believed, so it waits for an Onshape group with an H2D in reach for a calibration run. |
| **A profile's changes adjusted for the nozzle** | Recorded with the design of [profiles an Onshape group makes](../specs/2026-12-15-group-profiles-design.md#which-orca-print-settings-a-profile-slices-with) (Wed 2026-12-16): a profile's changes apply as they are on every printer type and nozzle, with no per-nozzle exception, by the owner's decision, so a change tuned on one nozzle (six walls at 0.6 mm) may not suit another. Layer height and line widths are never a profile's changes: they follow the nozzle and the profile's Layers (Thin, Medium or Thick), since a layer height that fits a 0.6 mm nozzle is past what Orca allows on a 0.2 mm one (0.14 mm at most on the H2S's, seen in Orca 2.4.2's files); a change the slice service's check refuses on the chosen nozzle is named at the Settings step. It waits for prints that show a profile failing on a second nozzle; it then needs design: whether a profile may hold a value for one nozzle size, as it holds one for each flow, and what its screen shows. |
| **Moving a printer connector from the page** | Recorded with [several printers](../specs/2026-12-15-several-printers-design.md#removing-and-moving-a-printer-connector) (Wed 2026-12-16): a printer connector moves to another computer by copying its settings file and pairing again, as [its documentation page](../user/pages/run-the-printer-connector.md#moving-the-printer-connector-to-another-computer) says, with no screen. A screen that hands a printer connector's printers to a new one would need the old one's serial numbers, IP addresses and access codes to reach the new one through PenguinSlicer, which today never holds them. It waits until moving by the file proves too hard for the people who do it. |
| <a id="fault-sentences-for-the-x1-p1-and-a1"></a>**Fault sentences for the X1, P1 and A1 families** | **Decided by the owner** (Wed 2026-12-16, [owner feedback, section 7](../orchestration/before-other-teams/owner-feedback.md)): those three families' fault tables are taken from Bambu Lab's server by the command that already takes the other seven tables from Orca's repository, once, when an agent runs it at a release, and committed; no running service ever fetches them ([sending to other Bambu Lab models, "Fault sentences"](../specs/2026-12-15-other-bambu-models-design.md#fault-sentences)). **Not built in the build before other Onshape groups** ([its plan](2026-12-17-before-other-groups-plan.md), decision 7), and no part of the fetch is there. **What is needed before it can be built:** the server's address and the form of its answer, which are in Orca's `HMS.cpp`, a file of Orca's source that is not among the three files kept on the build machine, so it must be read at the pinned tag first, and a recorded answer of the server for the command's test; a reading of Bambu Lab's terms for whether the tables and their sentences may be kept in a public repository under the MIT licence; and, if they may not, where the tables are kept instead and how the relay gets them without a running service fetching them. **What a user of an X1, P1 or A1 sees meanwhile:** a fault from such a printer shows the printer's own code with no sentence from Bambu Lab, in the sentence the code already gives, "The printer reports 0500-8061 and gives no description of it.", whose code a user can search for. |
| <a id="how-to-check-on-the-print-card"></a>**How to check, on the print card** | Recorded by the fixes of stage 2's review (Sat 2026-12-19, its F12). The design of [sending to other Bambu Lab models](../specs/2026-12-15-other-bambu-models-design-details.md) gives a failed upload, a start the printer did not show and a start it refused as unverified the step "Check that LAN Only Mode and Developer Mode are on." with the link "How to check" to the section for the printer's family of the documentation page on printer models. The step is in each code's remedy; the print card draws no link beside it, since the card of a delivery job's end knows no printer model to pick the family's section from. It matters from the first printer of another model: the H2S runs in Developer Mode already. It needs the ended card to read the printer's model from the printers list and draw the link as the signed-commands warning at Send does. |
| **A save while the slice service cannot be reached** | Recorded by stage 2's review (Thu 2026-12-17). A save of the configuration made while the slice service cannot be reached shows "Saving…" for up to 300 s, then the panel line with Try again, where the mockup draws the refusal on the form (unit 2W1's choice 2). The user is told, late; stopping the save's quiet retries early would break the one retry policy. It needs a design of what the form says while the save's retries go on. |
| **The line `printer_model_disagrees`, never written** | Recorded by stage 2's review (Thu 2026-12-17). The relay's code for a printer whose reported model disagrees with the model it was added as cannot be reached today: the connector reports the model the printer answers, which is used, so no printer is harmed. It is dead code until the connector reports no model on a disagreement; it needs that connector change, or the code removed. |
| **A sliced file kept for each printer type, used again** | Recorded by unit 2W4 of stage 2 (Thu 2026-12-17). The design of [the printer choice at the Send step](../specs/2026-12-15-several-printers-design-details.md#the-printer-choice-at-the-send-step) says that choosing an entry whose printer type and nozzle have a live sliced file uses it. The page keeps the map of sliced files in the tab's memory only and never shows a kept one of another printer type, so going back to a printer type sliced for earlier slices again. It needs the slicing step to show a kept slice of another printer type, and the map kept with the stored plate. |
| <a id="a-change-of-plate-size-at-the-send-step"></a>**A change of plate size at the Send step, applied only by Lay out for** | Recorded by unit 2J2 of stage 2 (Thu 2026-12-17). Choosing a printer type of another plate size at the Send step moves the instances at once (the Layout step's centre move follows the plate's size as soon as the target changes), so the sliced file no longer stands and the page can go back to slice again by itself, where the design has Lay out for apply the move and Slice for open the Preview step. Deferring the move changes how the configuration is worked out for each plate. Stage 3's work on an open plate (Sun 2026-12-20) holds back a newer configuration while the plate is sliced, not a change of printer type, so this waits for a piece of work of its own ([the wizard's open item](../../wizard/README.md#choosing-a-printer-type-of-another-plate-size-at-the-send-step)). |
| **The orderings stage 2 did not build** | Recorded by unit 2J1 of stage 2 (Thu 2026-12-17). Three rows of the table of required orderings ([several printers' details](../specs/2026-12-15-several-printers-design-details.md#adding-and-removing-across-a-restart)) have no test: a sync held by the second relay of a deploy's overlap when the first removes its printer connector, on a real held sync; a printer connector removed, paired again and given a printer, then the old token's answer arriving; and a front server stopped between a printer connector's removal and its printers' records. Also untested: a home of before paired into an Onshape group that never had its printer, where an addition of the same serial number answers `already_added`. Each needs its world in `delivery/tests/orderings.py` to hold a sync on a thread of its own, or a store stopped mid-write. |
| <a id="small-leftovers-of-stage-3s-page"></a>**Small leftovers of stage 3's page** | Recorded by units 3W1 to 3W5, 3J and 3D of stage 3 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) (Sun 2026-12-20), each small and none harming a user's work. **Put back asks twice:** it reads the entry and the entry's file, the second only for the built-in default's version; the history's list could carry each save's version and make it one request. **Save again on Add a filament** applies the same filaments to the newer configuration with names worked out there, while the green lines told are those of the press (rare: another user adding a filament of the same name meanwhile). **A setting PenguinSlicer no longer has is named by Orca's own name** ("pressure_advance"), since the table of settings no longer holds its label; keeping the labels of retired settings would let the page say it in words. **A slice just begun may be sliced again:** a configuration read in the instant between a slice's start and the page's mark that it runs is taken at once, and the slice begun is then sliced again, which is right but spends a slice. **A tooltip on a button that is off** is the only place Add a filament says why it is off past 20 filaments; a touch screen shows no tooltip. **The tests:** the rows of advanced settings have no test outside the browser, and the page's stand-ins hold five filament settings of the example table, so the browser tests show its labels. |
| <a id="the-suites-past-a-few-minutes"></a>**The suites past a few minutes** | Measured by the review of stage 3 of [the plan before other Onshape groups](2026-12-17-before-other-groups-plan.md) and its fixes (Sun 2026-12-20, an aarch64 Linux machine whose container has 8 CPUs, each suite once, one at a time, no parallel workers): the whole is about 455 s, against the standard of the whole of a project's tests in a few minutes. The wizard's browser suite alone is about 240 s: 549 tests in 238 s before the fixes, a mean of 0.43 s a test, nearly all of it a new browser context and a load of the page for each test; the ten slowest files are the Layout step's, the layer preview's and coming back (each 5 to 15 s among the 60 slowest tests), and the configuration area's 119 tests take 45 s. The other suites: the front server 53 s, the delivery suite 40 s, the joined suite 39 s, the slice service 38 s, the wizard's fast suite 28 s, the real-Orca walks 12 s, deploy 3 s, the Onshape integration 1 s. The fixes made the cheap change: the navigation test of stage 2's screens reaches each screen once and draws it at the four widths, as stage 3's does (32 page loads to 8, about 10 s to 3 s); after the fixes the browser suite ran 525 tests in 229 s. What remains, in order of what it saves: run the browser suite's tests in parallel processes on the machine's CPUs (each test already has its own context and fake front server on a port the system chose; the Chromium of the session and the fake servers would be per process), which alone should bring it near a minute; share one page load among the checks of a file that only read a screen (the Layout step's and the layer preview's parametrizations by width, which load the page once for each width); and the same look at the front server's and printer delivery's slowest tests. The user documentation's merged branch (Mon 2026-12-21 between 12:30 and 13:30 PT, the same machine, other sessions running at a load of about 2.5; [the join's record](../orchestration/documentation/build/join.md)): the wizard's browser suite 528 tests in 284.1 s, of which the feature's three new tests take about 1.7 s; `main` run right after with the same environment, 525 tests in 402.4 s at a load of about 4.9; neither reproduces the 229 s above, so the machine's load moves the figure by minutes, and a comparison needs a quiet machine. The joined suite, eighteen tests, 85.6 s on its passing run (131.8 s and 201.3 s on the two runs that failed, [the entry above](#a-plates-nozzle-chosen-before-the-printers-first-report)); the front server 58.4 s (5,252 tests, the whole documentation check 0.6 s of it), printer delivery 43.6 s, the slice service 38.9 s, the wizard's fast suite 26.0 s, the documentation project 0.6 s, the Onshape integration 1.8 s, deploy 1.9 s. The documentation's review of the whole build (Mon 2026-12-21, 14:06 to 14:50 PT, at loads of 4.4 to 8 with its own mutation runs beside): about 1,490 s in all, the browser suite 528 tests in 901.4 s, the front server 193 to 213 s, printer delivery 132.3 s, the slice service 84.8 s, the joined suite 88.1 s and 93.4 s, the wizard's fast suite about 62 s. Its fix pass right after ([its record](../orchestration/documentation/build/review-fixes.md), 15:53 to 16:06 PT, at loads of 1.5 to 5): the browser suite 528 tests in 248.0 s, the front server 60.0 s (5,255 tests, the render check 0.6 s of it), printer delivery 41.6 s, the joined suite 37.2 s, the wizard's fast suite about 27 s, the Onshape integration and deploy about 2 s each, the documentation project 0.7 s; about 420 s without the slice service, which it did not run. The same tests, three and a half times faster at a third of the load: the machine's load still decides the figure, and the browser suite is still most of the whole. That pass also removed a cause of false failures under load: the browser suite's page moved its fake clock ten minutes on while a request of the opening was on its way, firing its time limit ([CLAUDE.md, the gotcha of a fake clock's jump](../../CLAUDE.md#gotchas-learned-the-hard-way)). No second, slower tier: the fix is to make the one suite fast. No test passes or fails by its duration |
| **Small leftovers of stage 2's page** | Recorded by units 2W3, 2W4 and 2J2 (Thu 2026-12-17). Every list box's arrow stays version 8's 12 × 8 grey chevron, where the mockup's fourth round draws every dropdown's arrow 16 × 10, as the menus of rows already have it: a change across the whole wizard and its tests, for the owner to decide. Add a printer connector's steps' list sits further in (its inputs are white since stage 3) and the Onshape group's name is not bold, and a printer's screen puts Change right after the value, each unlike the mockup. The look targets `look-settings-step` and `look-panel-feedback` still choose the filament as a list box, which the Settings step no longer has (not run since, so believed to fail until moved to the menu of rows). The sentence `FIGURES` of the Layout step is unused. |
